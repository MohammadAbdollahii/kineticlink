"""Shared fixed-prop & pose helpers for FAM3 (legs/glutes/calves 64..96) and FAM4 (core/cardio/mobility 97..135).

Design rules used across all 72 generators:
- Rep parameter `t` in [0, 1]: t=0 is start/stretch/bottom, t=1 is peak/contraction/lockout.
- Every frame builds fresh `Pose` & `SceneMesh` objects. Machines, rails, walls, benches, stools,
  boxes, pulleys, stacks, fixed bars and fixed lever pivots depend ONLY on fixed constants
  (or cached ref geometry independent of t), never on `t`. Only intentional levers, pedals,
  sliders/carriages and cables move with the body.
- Muscle keys are restricted to Rig.muscle_names.
"""
from __future__ import annotations

import math
import numpy as np

from engine import Rig, normalize
from poses import Pose, rot_axis
from poseutil import base_torso, torso_on_pad, seat_on_pad, sh_pos
from scene_kit import UPW, VOLT, FrameData, sh_torso, min_foot_y, add_mat_thin
import props as P
import machines as M
import common3d as C

FLOOR_COL = (0.085, 0.098, 0.12)


def sgn_side(s: str) -> float:
    return 1.0 if s == "L" else -1.0


def mat_slab(pm: P.SceneMesh, cxz=(0.0, 0.0), length=2.05, width=0.85, along=(0.0, 0.0, 1.0),
             top_y=0.02, col=(0.08, 0.095, 0.12)):
    """Flat floor mat from floor y=0 up to exact top surface y=top_y."""
    fh = np.array([float(along[0]), 0.0, float(along[2])], dtype=np.float64)
    if np.linalg.norm(fh) < 1e-4:
        fh = np.array([0.0, 0.0, 1.0])
    fh = normalize(fh)
    Y = np.array([0.0, 1.0, 0.0])
    lat = normalize(np.cross(Y, fh))
    B = np.column_stack([lat, Y, fh])
    pm.box((float(cxz[0]), top_y * 0.5, float(cxz[1])), (width * 0.5, top_y * 0.5, length * 0.5),
           col=col, rot=B, spec=(0.15, 22.0))
    return float(top_y)


def basis_from_normal_normal(normal_dir, along_hint) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Return (B, X, Y, Z) right-handed basis with Y = pad normal and Z = along on pad."""
    Y = normalize(normal_dir)
    Z = np.asarray(along_hint, dtype=np.float64)
    Z = Z - np.dot(Z, Y) * Y
    if np.linalg.norm(Z) < 1e-5:
        Z = np.array([0.0, 0.0, 1.0]) - np.dot(np.array([0.0, 0.0, 1.0]), Y) * Y
    Z = normalize(Z)
    X = normalize(np.cross(Y, Z))
    B = np.column_stack([X, Y, Z])
    return B, X, Y, Z


def pad_between(pm: P.SceneMesh, top_a, top_b, width=0.32, thick=0.065, normal_dir=None,
                leg_floor_y=None, col=P.COL_PAD):
    """Draws a rectangular gym pad whose TOP surface center-line runs from top_a to top_b.
    The segment `top_b - top_a` lies IN the pad top plane (`normal_dir` overrides plane normal).
    If `leg_floor_y` is not None, draws two steel vertical legs + floor skids down to floor_y.
    Returns (top_mid, normal_unit, dir_along_unit).
    """
    a = np.asarray(top_a, dtype=np.float64)
    b = np.asarray(top_b, dtype=np.float64)
    seg = b - a
    length = max(0.05, float(np.linalg.norm(seg)))
    dir_v = seg / length
    if normal_dir is None:
        # Default normal upward (or along X? use UPW orthogonalized to segment):
        nd = UPW.copy()
    else:
        nd = np.asarray(normal_dir, dtype=np.float64)
    B, X, Y, Z = basis_from_normal_normal(nd, dir_v)
    c_top = 0.5 * (a + b)
    c_box = c_top - Y * (thick * 0.5)
    pm.box(c_box, (width * 0.5, thick * 0.5, length * 0.5), col=col, rot=B, spec=P.SPEC_PAD)
    # Subtle accent piping along top edges:
    for sgn in (-1.0, 1.0):
        ec = c_box + X * (sgn * (width * 0.5 - 0.005)) + Y * (thick * 0.5 - 0.004)
        pm.box(ec, (0.004, 0.004, length * 0.48), col=(0.28, 0.38, 0.12), rot=B, spec=(0.2, 30.0))
    if leg_floor_y is not None:
        fl = float(leg_floor_y)
        for frac in (0.14, 0.86):
            pt = a + seg * frac
            under_y = (pt - Y * (thick + 0.02))[1]
            h = max(0.04, under_y - fl)
            lx, lz = float(pt[0]), float(pt[2])
            pm.box((lx, fl + h * 0.5, lz), (0.028, h * 0.5, 0.028), col=P.COL_FRAME, spec=P.SPEC_METAL)
            pm.box((lx, fl + 0.015, lz), (width * 0.52, 0.015, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Under-pad central steel spine beam:
        bc = c_top - Y * (thick + 0.03)
        pm.box(bc, (0.028, 0.025, length * 0.42), col=P.COL_FRAME, rot=B, spec=P.SPEC_METAL)
    return c_top, Y, Z


def flat_wall(pm: P.SceneMesh, center_xz, width=1.6, height=2.4, thickness=0.10, face_normal=(0.0, 0.0, 1.0)):
    """Fixed wall slab standing on floor y=0 whose front face lies on plane at center_xz facing face_normal.
    center_xz gives (x, z) of the FRONT face center; returns front-face normal."""
    fn = normalize(np.array([face_normal[0], 0.0, face_normal[2]]))
    Y = np.array([0.0, 1.0, 0.0])
    X = normalize(np.cross(Y, fn))
    B = np.column_stack([X, Y, fn])
    cx = float(center_xz[0]) - fn[0] * (thickness * 0.5)
    cz = float(center_xz[1]) - fn[2] * (thickness * 0.5)
    pm.box((cx, height * 0.5, cz), (width * 0.5, height * 0.5, thickness * 0.5), col=(0.13, 0.15, 0.19), rot=B, spec=(0.12, 24.0))
    # Baseboard strip & volt accent stripe fixed on wall:
    pm.box((cx + fn[0] * (thickness * 0.5 + 0.002), 0.05, cz + fn[2] * (thickness * 0.5 + 0.002)),
           (width * 0.48, 0.025, 0.004), col=(0.22, 0.25, 0.31), rot=B, spec=(0.2, 24.0))
    return fn


def foot_on_plane(ps: Pose, s: str, plane_point_on_surface, normal_into_sole, toe_dir, knee_pole):
    """Places shoe sole bottom flush on plane passing through `plane_point_on_surface` with normal
    `normal_into_sole` pointing from plate into sole; positions sole along plane near `plane_point`."""
    n_up = normalize(normal_into_sole)
    p0 = np.asarray(plane_point_on_surface, dtype=np.float64)
    want_p = float(p0 @ n_up)
    # Start ankle slightly inward along n_up from plane point:
    ank = p0 + n_up * 0.105
    m_ft = ps.rig.midx[f"foot.{s}"]
    b_rest = ps.sole_bot_rest[s]
    for _ in range(4):
        ps.leg_ik(s, ankle=ank, toe_dir=toe_dir, sole_dir=-n_up, knee_pole=knee_pole)
        Msk = ps.pb.Mskin[m_ft]
        pts = b_rest @ Msk[:3, :3].T + Msk[:3, 3]
        pr = pts @ n_up
        ank = ank + n_up * (want_p - float(pr.min()))
    ps.leg_ik(s, ankle=ank, toe_dir=toe_dir, sole_dir=-n_up, knee_pole=knee_pole)
    return ank


def leg_dirs(ps: Pose, s: str, th_d, sh_d, toe_d=None, sole_d=None, pole=None):
    """Poses leg from hip joint with exact thigh unit dir `th_d` (hip->knee) and shin unit dir
    `sh_d` (knee->ankle). `dot(th_d, sh_d)` ~ cos(knee flexion from straight). Never overreaches."""
    r = ps.rig
    th_d = normalize(th_d)
    sh_d = normalize(sh_d)
    hip_s = ps.pb.pos(f"thigh.{s}")
    ank = hip_s + th_d * r.L_thigh + sh_d * r.L_shin
    chord = ank - hip_s
    nc = float(np.linalg.norm(chord))
    if pole is None:
        c_unit = chord / max(nc, 1e-6)
        cand = th_d - np.dot(th_d, c_unit) * c_unit
        pole = cand if np.linalg.norm(cand) > 1e-3 else (sh_d - np.dot(sh_d, c_unit) * c_unit)
    if toe_d is None:
        # Toes continue slightly forward/up along shin anterior side:
        cand_t = sh_d + normalize(pole, (0.0, 0.0, 1.0)) * 0.25
        # Keep toes pointing somewhat away from hip joint:
        toe_d = cand_t
    toe_d = normalize(toe_d)
    if sole_d is None:
        # Sole normal perpendicular to shin pointing generally "down" relative to foot sole:
        cand_s = -th_d
        if abs(np.dot(cand_s, toe_d)) > 0.88:
            cand_s = -UPW
        sole_d = cand_s - np.dot(cand_s, toe_d) * toe_d
    ps.leg_ik(s, ankle=ank, toe_dir=toe_d, sole_dir=sole_d, knee_pole=pole)
    return ps.pb.pos(f"foot.{s}")


def planar_arm_fk(ps: Pose, s: str, ua_dir, fa_dir=None, ua_front=None, fa_front=None,
                  palm_dir=None, grip=0.5, hand_dir=None, u_lean=2.0):
    """FK arm with safe orthogonalized biceps/front hints (no degenerate forearm twists)."""
    ua_d = normalize(ua_dir)
    fa_d = normalize(fa_dir) if fa_dir is not None else ua_d
    uaf = np.asarray(ua_front if ua_front is not None else ps.front_dir, dtype=np.float64)
    uaf = uaf - np.dot(uaf, ua_d) * ua_d
    if np.linalg.norm(uaf) < 1e-4:
        uaf = ps.up_dir - np.dot(ps.up_dir, ua_d) * ua_d
    uaf = normalize(uaf)
    faf = np.asarray(fa_front if fa_front is not None else uaf, dtype=np.float64)
    faf = faf - np.dot(faf, fa_d) * fa_d
    if np.linalg.norm(faf) < 1e-4:
        faf = uaf - np.dot(uaf, fa_d) * fa_d
    faf = normalize(faf)
    pd = np.asarray(palm_dir if palm_dir is not None else faf, dtype=np.float64)
    hd = hand_dir if hand_dir is not None else fa_d
    ps.arm_fk(s, ua_dir=ua_d, ua_front=uaf, fa_dir=fa_d, fa_front=faf,
              hand_dir=hd, palm_dir=pd, grip=grip, u_lean=u_lean)
    return ps.grip_center(s)


def hinge_thigh_shin(fwd_dir, flex_deg_from_down: float, knee_flex_deg: float, up_vec=UPW, lat_vec=None):
    """Convenience pair (th_d, sh_d) for upright body with legs extending along -up_vec.
    flex_deg_from_down rotates leg forward toward `fwd_dir` (`+` forward lift from hanging);
    knee_flex_deg bends heel back so shin net angle from -up_vec is (flex - knee_flex)."""
    up_v = normalize(up_vec)
    fh = np.asarray(fwd_dir, dtype=np.float64)
    fh = normalize(fh - np.dot(fh, up_v) * up_v, (0.0, 0.0, 1.0))
    hf = math.radians(float(flex_deg_from_down))
    sa = math.radians(float(flex_deg_from_down - knee_flex_deg))
    th_d = normalize(-up_v * math.cos(hf) + fh * math.sin(hf))
    sh_d = normalize(-up_v * math.cos(sa) + fh * math.sin(sa))
    return th_d, sh_d


def hang_bar_pose(rig: Rig, hip_flex_deg, knee_flex_deg, torso_lean_back=3.0, spine_flex=6.0):
    """Hanging from fixed pull-up bar at y=2.25, z=0.0, bar along X. Shoulders pinned at fixed spot
    under bar so grip on bar is exact and fixed across t."""
    bar_c = np.array([0.0, 2.25, 0.0])
    ps = Pose(rig)
    sh_m = np.array([0.0, bar_c[1] - 0.595, -0.05])
    up_b = normalize(np.array([0.0, 1.0, -float(torso_lean_back) * 0.012]))
    fr_b = normalize(np.array([0.0, -up_b[2], up_b[1]]))
    sh_torso(ps, sh_m, up_b, fr_b, spine_flex=spine_flex, chest_flex=spine_flex * 0.35,
             neck_flex=10.0, head_flex=8.0)
    b_ax = np.array([1.0, 0.0, 0.0])
    palm_n = np.array([0.0, 0.2, 1.0])
    gh = 0.26
    shLx, shRx = sh_pos(ps, "L")[0], sh_pos(ps, "R")[0]
    gtL_x = gh if shLx > shRx else -gh
    gtR_x = -gtL_x
    for s, gtx in (("L", gtL_x), ("R", gtR_x)):
        gt = np.array([gtx, bar_c[1], bar_c[2]])
        hh = gt - sh_pos(ps, s)
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=palm_n, hand_hint=hh)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd,
                  elbow_pole=np.array([np.sign(gtx) * 0.8, -0.2, -0.35]), grip=1.0)
    hl = normalize(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"))
    for s in ("L", "R"):
        lat_s = hl if s == "L" else -hl
        th_d, sh_d = hinge_thigh_shin(np.array([0.0, 0.0, 1.0]), hip_flex_deg, knee_flex_deg, UPW)
        leg_dirs(ps, s, th_d + lat_s * 0.06, sh_d + lat_s * 0.08,
                 toe_d=normalize(np.array([0.0, -0.30, 1.0]) + sh_d * 0.25),
                 sole_d=np.array([0.0, -1.0, -0.2]))
    return ps, bar_c


def draw_bb_along_grips(pm: P.SceneMesh, ps: Pose, plate_r=0.215, half_wanted=1.05,
                        plate_offsets=(0.62, 0.675), collar_at=0.57):
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    ax = normalize(gL - gR)
    c = 0.5 * (gL + gR)
    gh = 0.5 * float(np.linalg.norm(gL - gR))
    col = max(float(collar_at), gh + 0.08)
    hl = max(col + 0.20, half_wanted * (col / 0.57))
    offs = tuple(min(max(col + 0.05 + i * (off - plate_offsets[0]), col + 0.05), hl - 0.06)
                 for i, off in enumerate(plate_offsets)) if plate_offsets else ()
    offs = tuple(round(col + 0.045 + i * 0.055, 4) for i in range(len(plate_offsets)))
    P.add_barbell(pm, c, axis=ax, half_len=hl, plate_r=plate_r, plate_t=0.048,
                  plate_offsets=offs, collar_at=col)
    fit = np.array([c + ax * (hl + 0.03), c - ax * (hl + 0.03)])
    return fit, c


def fd(ps, pm, primary, secondary=None, fit=None, az=38.0, el=14.0, glow=1.0, floor_y=0.0, target_fixed=None):
    d = C.make_fd(ps, pm, primary, secondary, fit=fit, az=az, el=el, glow=glow, floor_y=floor_y)
    if target_fixed is not None:
        d.target_fixed = np.asarray(target_fixed, dtype=np.float64)
    return d


def arms_down_relaxed(ps: Pose, elbow_flex=14.0, abd=12.0, grip=0.4):
    C.curl_fk(ps, "L", elbow_flex=elbow_flex, shoulder_flex=4.0, shoulder_abd=abd,
              palm_mode="pronated", grip=grip)
    C.curl_fk(ps, "R", elbow_flex=elbow_flex, shoulder_flex=4.0, shoulder_abd=abd,
              palm_mode="pronated", grip=grip)


def squat_pose(rig: Rig, t, bottom_pel_y=0.615, top_pel_y=0.935, lean_low=30.0, lean_high=6.0,
               pel_z_low=-0.10, pel_z_high=-0.02, half_stance=0.20, floor_y=0.0, cxz=(0.0, 0.0)):
    pel = np.array([0.0, lerp_num(bottom_pel_y, top_pel_y, t), lerp_num(pel_z_low, pel_z_high, t)])
    lean = lerp_num(lean_low, lean_high, t)
    ps, up, fr, fh = C.stand(rig, pel=pel, lean=lean, fwd=(0.0, 0.0, 1.0),
                             spine_flex=0.0, chest_flex=0.0, neck_flex=lerp_num(8.0, 2.0, t))
    C.legs_on_floor(ps, half_stance=half_stance, fwd_L=0.0, fwd_R=0.0, cxz=cxz,
                    floor_y=floor_y, fh=np.array([0.0, 0.0, 1.0]), knee_out=0.24, toe_out=13.0)
    return ps


def lerp_num(a, b, u):
    return float(a) + (float(b) - float(a)) * float(u)


def get_fixed_cache(rig: Rig):
    c = getattr(rig, "_fam34_fixed_cache", None)
    if c is None:
        c = {}
        setattr(rig, "_fam34_fixed_cache", c)
    return c
