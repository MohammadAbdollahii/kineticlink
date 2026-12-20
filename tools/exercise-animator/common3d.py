"""Shared clean, verified biomechanical & fixed-prop helpers for KineticLink 3D exercise loops.

Ground rules enforced by helpers here:
1. Torso orientation: `up` = hips->head axis, `front` = chest/belly anterior direction (orthogonalized to `up`).
   Character anatomical LEFT is `cross(up, front)` (never assume +X; on supine bench L is -X!).
2. `grip_center(s)` is handle tunnel in fist; `knuckle_axis(s) = cross(hd, pn_pose)` is its axis.
   `arm_to` measures wrist->grip_center offset once then solves `arm_ik(wrist=...)` so `grip_center` lands
   on reachable target while keeping `|wrist - shoulder| <= wrist_max` (no stretched/floating hands!).
3. Always draw bars/cables through MEASURED grip centers (`ps.grip_center`), and draw ALL fixed machine
   frames/rails/posts/seats/pulleys from t-INDEPENDENT points (cached `fixed_chair`, fixed benches, fixed towers).
"""
from __future__ import annotations

import math
import numpy as np

from engine import Rig, normalize, make_basis
from poses import Pose, rot_axis
from poseutil import base_torso, seat_on_pad, torso_on_pad
import props as P
import machines as M
from scene_kit import (
    UPW, VOLT, FrameData, press_pose, draw_press_bench, chest_surface_ref,
    draw_chair_fit, draw_bb, bb_at_axis, draw_db, draw_dbs_pair, legs_floor,
    sh_torso, add_mat_thin, volt_arrow, torso_lean_vecs, arm_lat_out, side_out_v,
    chest_front_dist, hip_latL, add_flat_pad,
)

# Convenience re-exports so family modules only need common3d (+ scene_kit/poseutil if ever needed)
from poseutil import torso_lean_dir
from scene_kit import sh_pos, side_out_v as _sov


def V(x, y, z) -> np.ndarray:
    return np.array([float(x), float(y), float(z)], dtype=np.float64)


def lin(a, b, u) -> np.ndarray:
    return np.asarray(a, dtype=np.float64) * (1.0 - float(u)) + np.asarray(b, dtype=np.float64) * float(u)


def linv(a, b, u) -> np.ndarray:
    """Linear blend followed by normalize."""
    return normalize(lin(a, b, u))


def rotv(v, axis, deg: float) -> np.ndarray:
    return rot_axis(axis, deg) @ np.asarray(v, dtype=np.float64)


def horiz(v, fallback=(0.0, 0.0, 1.0)) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    h = np.array([v[0], 0.0, v[2]], dtype=np.float64)
    return normalize(h, fallback)


def sh_mid(ps: Pose) -> np.ndarray:
    return 0.5 * (ps.pb.pos("upper_arm.L") + ps.pb.pos("upper_arm.R"))


def hip_mid(ps: Pose) -> np.ndarray:
    return 0.5 * (ps.pb.pos("thigh.L") + ps.pb.pos("thigh.R"))


def latL(ps: Pose) -> np.ndarray:
    """Unit lateral axis pointing from right shoulder to left shoulder (R -> L)."""
    return normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))


def out_lat(ps: Pose, s: str) -> np.ndarray:
    """Unit lateral outward direction for side s perpendicular to torso up."""
    return arm_lat_out(ps, s)


def side_sign(ps: Pose, s: str) -> float:
    """+1 if lateral coordinate along `latL` of side s is positive, else -1."""
    lm = ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")
    v = ps.pb.pos(f"upper_arm.{s}") - sh_mid(ps)
    return 1.0 if float(np.dot(v, lm)) >= 0 else -1.0


def b_side_lat(ps: Pose, s: str) -> np.ndarray:
    """Unit body lateral pointing outward toward side s (left or right arm), orthogonal to ps.up_dir."""
    lvec = ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R")
    u = normalize(lvec - np.dot(lvec, ps.up_dir) * ps.up_dir)
    out = out_lat(ps, s)
    # Match whichever of thigh lateral basis aligns with arm side:
    shv = ps.pb.pos(f"upper_arm.{s}") - sh_mid(ps)
    return u if np.dot(u, shv) >= 0 else -u


# ---------------------------------------------------------------------------
# Torso & legs setups (all reset limbs via base_torso before limb posing!)
# ---------------------------------------------------------------------------

def stand(rig: Rig, pel=(0.0, 0.935, 0.0), lean=0.0, fwd=(0.0, 0.0, 1.0), **kw):
    """Standing/hinged pose with limbs initialized cleanly. Returns (ps, up, fr, fh)."""
    ps = Pose(rig)
    fh = horiz(fwd, (0.0, 0.0, 1.0))
    up, fr, fh = torso_lean_vecs(lean, fh)
    base_torso(ps, np.asarray(pel, dtype=np.float64), up, fr, **kw)
    return ps, up, fr, fh


def stand_sh(rig: Rig, sh_mid_pt, up, front, **kw):
    """Torso positioned by midpoint of shoulder joints (limbs initialized cleanly first)."""
    ps = Pose(rig)
    sh_torso(ps, np.asarray(sh_mid_pt, dtype=np.float64), np.asarray(up, dtype=np.float64),
             np.asarray(front, dtype=np.float64), **kw)
    return ps


def legs_on_floor(ps: Pose, half_stance=0.15, fwd_L=0.0, fwd_R=0.0, cxz=None, floor_y=0.0,
                  fh=(0.0, 0.0, 1.0), knee_out=0.16, toe_out=10.0):
    """Both shoe soles planted on `floor_y` via iterative foot_floor alignment."""
    legs_floor(ps, half_stance=half_stance, fwd_L=fwd_L, fwd_R=fwd_R, floor_y=floor_y,
               toe_out=toe_out, fwd_hint=fh, knee_out=knee_out,
               center_xz=(None if cxz is None else (float(cxz[0]), float(cxz[1]))))
    return ps


def foot_at(ps: Pose, s: str, x: float, z: float, floor_y=0.0, toe=None, sole=None, kp=None):
    """Single foot sole flat on floor_y with explicit knee pole direction."""
    if toe is None:
        toe = horiz(ps.front_dir, (0.0, 0.0, 1.0))
    if sole is None:
        sole = -UPW
    if kp is None:
        kp = horiz(toe, (0.0, 0.0, 1.0))
    ps.foot_floor(s, ankle_xz=(float(x), float(z)), toe_dir=toe, sole_dir=sole,
                  floor_y=float(floor_y), knee_pole=kp)
    return ps


# ---------------------------------------------------------------------------
# Arms: exact grip-center placement & natural FK curls
# ---------------------------------------------------------------------------

def arm_to(ps: Pose, s: str, gt, pn=None, hd_hint=None, b_ax=None, pole=None,
           grip=0.78, wrist_max=0.492):
    """Places `grip_center(s)` on `gt` (clamped to reachable wrist sphere so hand never over-stretches).

    - If `b_ax` is given, hand wraps a bar running along `b_ax` (`knuckle_axis` parallel to `b_ax`).
    - Otherwise `hd_hint` = desired wrist->knuckles direction and `pn` = desired palm normal.
    Returns actual `grip_center(s)` AFTER posing this arm.
    """
    gt = np.asarray(gt, dtype=np.float64)
    sh = ps.pb.pos(f"upper_arm.{s}")
    if pn is None:
        pn = ps.front_dir
    pn = np.asarray(pn, dtype=np.float64)
    if b_ax is not None:
        hh = hd_hint if hd_hint is not None else (gt - sh)
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=pn, hand_hint=hh)
    else:
        hd = normalize(hd_hint if hd_hint is not None else (gt - sh), fallback=pd_fallback(pn))
        # Ensure hd and pn not parallel (arm_ik projects pn perp to hd anyway):
        pd = normalize(pn - np.dot(pn, hd) * hd) if np.linalg.norm(pn - np.dot(pn, hd) * hd) > 1e-4 else pn
    if pole is None:
        out = out_lat(ps, s)
        pole = normalize(out * 0.35 - UPW * 0.6 - normalize(horiz(ps.front_dir, (0, 0, 1))) * 0.25)
    pole = np.asarray(pole, dtype=np.float64)

    # Pass 1: pose once at gt to measure exact wrist->grip_center offset `off` for this fixed hand orientation.
    ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd, elbow_pole=pole, grip=grip)
    wr1 = ps.pb.pos(f"hand.{s}")
    off = ps.grip_center(s) - wr1

    # Desired wrist position so wrist + off == gt; clamp wrist inside shoulder reach sphere.
    w_des = gt - off
    v = w_des - sh
    nv = float(np.linalg.norm(v))
    if nv > float(wrist_max):
        w_des = sh + v * (float(wrist_max) / max(nv, 1e-9))

    # Pass 2: place wrist directly at w_des (distance from sh <= wrist_max < L_uarm+L_farm => exact).
    ps.arm_ik(s, wrist=w_des, hand_dir=hd, palm_dir=pd, elbow_pole=pole, grip=grip)
    return ps.grip_center(s)


def pd_fallback(pn):
    v = np.asarray(pn, dtype=np.float64)
    return normalize(v if np.linalg.norm(v) > 1e-6 else (0.0, -1.0, 0.0))


def pair_bar(ps: Pose, center, line_axis, gh, pn, hd, pole_fn=None, grip=0.78, wrist_max=0.492):
    """Two-hand symmetric grip on a bar along `line_axis` centered at `center` at +-gh.

    Handles 'L' and 'R' are assigned to the ends matching their shoulder lateral side (never cross).
    Returns `(gL_actual, gR_actual, bL_unit)` and guarantees handle positions are `ps.grip_center`.
    """
    b = normalize(line_axis)
    shv = ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")
    bL = b if float(np.dot(b, shv)) >= 0 else -b
    c = np.asarray(center, dtype=np.float64)
    gout = {}
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        gt = c + bL * (sgn * float(gh))
        pn_s = pn(s, gt) if callable(pn) else pn
        hd_s = hd(s, gt) if callable(hd) else hd
        pole = pole_fn(s, gt) if pole_fn is not None else None
        gout[s] = arm_to(ps, s, gt, pn=pn_s, hd_hint=hd_s, b_ax=bL, pole=pole, grip=grip, wrist_max=wrist_max)
    gL, gR = gout["L"], gout["R"]
    # Actual bar axis through both fists (exact through both grip_centers):
    b_act = normalize(gL - gR, fallback=bL)
    c_act = 0.5 * (gL + gR)
    return gL, gR, bL, b_act, c_act


def draw_pair_barbell(pm: P.SceneMesh, ps: Pose, collar_at=0.56, plate_r=0.19, plate_ext=0.25):
    """Draws barbell passing exactly through both measured grip centers with compact realistic sleeves."""
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    c = 0.5 * (gL + gR)
    ax = normalize(gL - gR)
    gh = 0.5 * float(np.linalg.norm(gL - gR))
    col = max(float(collar_at), gh + 0.075)
    half_len = col + float(plate_ext)
    bb_at_axis(pm, c, ax, half_len=half_len, plate_r=plate_r, collar_at=col, plates=True)
    return np.array([c + ax * (half_len - 0.02), c - ax * (half_len - 0.02)])


def curl_fk(ps: Pose, s: str, elbow_flex=90.0, shoulder_flex=0.0, shoulder_abd=8.0,
            shoulder_rot=0.0, palm_mode="supinated", grip=0.78, twist_deg=0.0):
    """Natural anatomical FK curl/extension using ps.arm_angles (zero IK elbow inversion).

    `palm_mode`:
      - "supinated": palm faces biceps/front-of-forearm (`fa_front`), hand_dir along forearm.
      - "neutral": hammer grip — palm faces inward toward body midline (`-out_lat`), hand_dir along forearm.
      - "prone": overhand — palm faces down/back (`-fa_front`).
    Returns (grip_center, knuckle_axis).
    """
    pm = None
    hd = None
    pd = None
    # Let arm_angles compute ua_dir/fa_dir first via a two-step: call arm_angles once to set forearm,
    # then read forearm direction and re-orient hand cleanly with chosen palm normal so hand wraps naturally!
    ps.arm_angles(s, shoulder_flex=shoulder_flex, shoulder_abd=shoulder_abd,
                  shoulder_rot=shoulder_rot, elbow_flex=elbow_flex, grip=grip)
    el = ps.pb.pos(f"forearm.{s}")   # elbow joint position
    wr = ps.pb.pos(f"hand.{s}")      # wrist joint position
    fa_dir = normalize(wr - el)
    # Current hand basis gives palm normal:
    mih = ps.rig.midx[f"hand.{s}"]
    Rwh = ps.pb.Rw[mih]
    cur_pn = normalize(Rwh @ ps.rig.B0[mih][:, 2])
    out = out_lat(ps, s)
    if palm_mode == "supinated":
        # Palm faces toward inside/up along fa_front rotated slightly toward biceps:
        pn = normalize(cur_pn)
        hd = normalize(fa_dir)
    elif palm_mode == "hammer":
        pn = normalize(-out + cur_pn * 0.15)
        hd = normalize(fa_dir)
    else:  # pronated
        pn = normalize(-cur_pn)
        hd = normalize(fa_dir)
    if abs(twist_deg) > 1e-6:
        # Rotate palm normal around forearm axis by twist_deg (degrees from neutral position):
        from engine import axis_angle_rot
        R = axis_angle_rot(hd, math.radians(twist_deg))
        pn = normalize(R @ normalize(pn))
    ps.hand(s, hd, pn, grip=grip, u_lean=2.0)
    return ps.grip_center(s), ps.knuckle_axis(s)


# ---------------------------------------------------------------------------
# Fixed equipment drawing helpers (never depend on t!)
# ---------------------------------------------------------------------------

_CHAIR_CACHE: dict = {}


def fixed_chair(pm: P.SceneMesh, rig: Rig, seat_y=0.45, F=(0.0, 0.0, 1.0), cx=0.0, cz=0.0,
                ref_lean=-6.0, ref_spine_flex=0.0, back_h=0.64, seat_w=0.38, seat_d=0.40,
                floor_y=0.0):
    """Draws a fixed seated bench/chair and returns its fixed seat-top point `p0` under buttocks.

    Seat position is computed once from a REFERENCE pose at `ref_lean` (most leaned-back posture of the
    exercise so lifter's back stays on or ahead of backrest at all t), then reused for all frames.
    Use `sit_on_fixed(ps, p0, F, lean_deg=...)` to seat lifter on the returned `p0`.
    """
    fh = horiz(F)
    key = (round(float(seat_y), 4), round(float(fh[0]), 4), round(float(fh[2]), 4),
           round(float(cx), 4), round(float(cz), 4), round(float(ref_lean), 3),
           round(float(ref_spine_flex), 3), round(float(back_h), 3), round(float(seat_w), 3),
           round(float(seat_d), 3), round(float(floor_y), 4))
    p0 = _CHAIR_CACHE.get(key)
    if p0 is None:
        rps = Pose(rig)
        seat_on_pad(rps, np.array([cx, seat_y, cz]), fh, lean_deg=ref_lean,
                    spine_flex=ref_spine_flex, neck_flex=4.0)
        tmp = P.SceneMesh()
        p0 = draw_chair_fit(tmp, rps, seat_y=seat_y, F=fh, seat_w=seat_w, seat_d=seat_d,
                            back_h=back_h, floor_y=floor_y)
        p0 = np.asarray(p0, dtype=np.float64).copy()
        _CHAIR_CACHE[key] = p0
    P.add_chair_bench(pm, p0, front_dir=fh, seat_w=seat_w, seat_d=seat_d, back_h=back_h, floor_y=floor_y)
    return p0.copy()


def sit_fixed(ps: Pose, p0, F=(0.0, 0.0, 1.0), lean_deg=0.0, **kw) -> Pose:
    """Seat lifter on fixed seat-top point `p0` (from fixed_chair) facing F."""
    seat_on_pad(ps, np.asarray(p0, dtype=np.float64), horiz(F), lean_deg=lean_deg, **kw)
    return ps


def seated_legs(ps: Pose, seat_p0, F=(0.0, 0.0, 1.0), fwd_foot=0.37, half_stance=0.165,
                floor_y=0.0, knee_out=0.14):
    """Plant feet on floor forward of fixed seat center p0 (fixed ankle XZ independent of t!)."""
    fh = horiz(F)
    # Seat point -> ankle ground position shifted forward along F by fwd_foot from p0 (slightly behind hip crease +0.06):
    base_x = float(seat_p0[0]) + fh[0] * (fwd_foot - 0.05)
    base_z = float(seat_p0[2]) + fh[2] * (fwd_foot - 0.05)
    hl = horiz(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"), (1, 0, 0))
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        # Ensure sgn points toward L hip:
        s_sgn = sgn if np.dot(hl, ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")) >= 0 else -sgn
        px = base_x + hl[0] * (s_sgn * half_stance)
        pz = base_z + hl[2] * (s_sgn * half_stance)
        td = horiz(fh)
        ps.foot_floor(s, ankle_xz=(float(px), float(pz)), toe_dir=td, sole_dir=-UPW,
                      floor_y=floor_y, knee_pole=normalize(fh + hl * (s_sgn * knee_out)))
    return ps


def straight_bar(pm: P.SceneMesh, gL, gR, half=None, r=0.014):
    """Straight knurled bar passing exactly through actual left/right grip centers."""
    gL, gR = np.asarray(gL, dtype=np.float64), np.asarray(gR, dtype=np.float64)
    c = 0.5 * (gL + gR)
    ax = normalize(gL - gR)
    dist = float(np.linalg.norm(gL - gR))
    hl = float(half) if half is not None else max(0.36, dist * 0.5 + 0.22)
    pm.cylinder(c - ax * hl, c + ax * hl, r, r, segs=18, col=P.COL_BAR, spec=P.SPEC_METAL)
    # Thin collar rings just outside grips:
    return c, ax, hl, [c - ax * (hl - 0.03), c + ax * (hl - 0.03)]


def knurled_handles(pm: P.SceneMesh, ps: Pose, sides=("L", "R"), half=0.075, r=0.0125):
    pts = []
    for s in sides:
        gc = ps.grip_center(s)
        ka = ps.knuckle_axis(s)
        M.add_knuckle_handle(pm, gc, ka, half_len=half, r=r)
        pts.append(gc - ka * half)
        pts.append(gc + ka * half)
    return np.array(pts) if pts else None


def draw_dbs_at(ps: Pose, pm: P.SceneMesh, scale=1.0, sides=("L", "R")):
    pts = []
    for s in sides:
        gc = ps.grip_center(s)
        ka = ps.knuckle_axis(s)
        P.add_dumbbell(pm, gc, handle_axis=ka, handle_half=0.080 * scale,
                      head_r=0.058 * scale, head_t=0.048 * scale)
        pts.extend([gc - ka * 0.13 * scale, gc + ka * 0.13 * scale])
    return np.array(pts)


def draw_cable_tower_fixed(pm: P.SceneMesh, col_xz, pulley_pt, cable_targets, stack_back_dir=None,
                           floor_y=0.0, top_pad=0.12):
    """Fixed cable tower on floor at `col_xz=(x,z)` with FIXED pulley at `pulley_pt` and straight cables
    from pulley to `cable_targets` (list of moving attachment points). Frame/stack/pulley never move.
    Draw handles/bars yourself at measured grip centers (or use `knurled_handles`/`straight_bar`).
    """
    gx, gz = float(col_xz[0]), float(col_xz[1])
    pw = np.asarray(pulley_pt, dtype=np.float64)
    py = float(pw[1])
    # Column vertical steel post from floor to above pulley:
    top_y = py + float(top_pad)
    pm.box((gx, floor_y + top_y * 0.5, gz), (0.036, top_y * 0.5, 0.036), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((gx, floor_y + 0.02, gz), (0.20, 0.02, 0.38), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Stack position offset horizontally away from cable targets (behind tower from lifter's viewpoint):
    if stack_back_dir is None:
        # Away from midpoint of cable targets:
        mt = np.mean(np.asarray(cable_targets, dtype=np.float64), axis=0)
        bd = horiz(np.array([gx - mt[0], 0.0, gz - mt[2]]), (0.0, 0.0, -1.0))
    else:
        bd = horiz(stack_back_dir, (0.0, 0.0, -1.0))
    sbx, sbz = gx + bd[0] * 0.24, gz + bd[2] * 0.24
    M.add_weight_stack(pm, np.array([sbx, floor_y + 0.06, sbz]), n_plates=9)
    # Base rail connecting column to stack base:
    pm.cylinder((gx, floor_y + 0.03, gz), (sbx, floor_y + 0.03, sbz), 0.025, 0.025, segs=10,
                col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Boom from column top to pulley level and pulley wheel at fixed pw:
    pm.cylinder((gx, top_y - 0.02, gz), (pw[0], top_y - 0.02, pw[2]), 0.022, 0.022, segs=12,
                col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((gx, py, gz), (gx, top_y - 0.02, gz), 0.03, 0.03, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((pw[0], py, pw[2]), (pw[0], top_y - 0.02, pw[2]), 0.016, 0.016, segs=10,
                col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Pulley disc oriented horizontal axis perpendicular to cable direction (use world X unless along X):
    ax_d = np.array([1.0, 0.0, 0.0])
    if abs(np.dot(ax_d, np.array([pw[0] - gx, 0.0, pw[2] - gz]))) < 1e-3 and abs(pw[0] - gx) > abs(pw[2] - gz):
        ax_d = np.array([0.0, 0.0, 1.0])
    # Orient pulley wheel axis perpendicular to direction to first target so cable runs in disc plane:
    t0 = np.asarray(cable_targets[0], dtype=np.float64)
    cd = normalize(np.array([t0[0] - pw[0], 0.0, t0[2] - pw[2]]), (0.0, 0.0, -1.0))
    ax_p = normalize(np.cross(UPW, cd), (1.0, 0.0, 0.0))
    pm.cylinder(pw - ax_p * 0.018, pw + ax_p * 0.018, 0.048, 0.048, segs=20,
                col=(0.21, 0.23, 0.28), spec=P.SPEC_METAL)
    # Cables (straight taut lines from fixed pulley down/out to moving targets):
    for tgt in cable_targets:
        P.cable_line(pm, pw, np.asarray(tgt, dtype=np.float64), sag=0.0, col=(0.56, 0.60, 0.68), radius=0.0042)


def draw_smith_fixed(pm: P.SceneMesh, bc, b_lat, track_xz, half_w=0.72, collar_at=0.78, plate_r=0.20):
    """Minimal clean Smith machine: 2 slim fixed chrome guide rails on fixed vertical line `track_xz`,
    carriages on rails, bar along `b_lat` at fixed `bc` (on track line) passing through carriages,
    plates OUTSIDE rails so nothing touches carriages or lifter."""
    bc = np.asarray(bc, dtype=np.float64)
    bh = horiz(b_lat, (1.0, 0.0, 0.0))
    tx, tz = float(track_xz[0]), float(track_xz[1])
    fwd_h = normalize(np.cross(UPW, bh), (0.0, 0.0, 1.0))
    rail_h = 2.15
    for sgn in (-1.0, 1.0):
        rx = tx + bh[0] * (sgn * half_w)
        rz = tz + bh[2] * (sgn * half_w)
        pm.cylinder((rx, 0.05, rz), (rx, rail_h, rz), 0.016, 0.016, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
        M.add_box_rot(pm, np.array([rx, 0.012, rz]), (0.05, 0.012, 0.22), axis_z=fwd_h, normal_y=UPW,
                      col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Bar along horizontal bh at moving bar height bc[1] and fixed track Z `tz` (since lifter on fixed bench):
    bar_y = float(bc[1])
    # Compute bc along line bc_orig? Caller passes bc on track line (z=tz) so draw through bc:
    bcenter = np.array([float(bc[0]), bar_y, tz]) if abs(bh[0]) > 0.9 else np.array([bc[0], bar_y, bc[2]])
    # Use actual bc y, keep along track line at y=bc[1] and fixed track XZ laterally:
    half_len = float(collar_at) + 0.16
    P.add_barbell(pm, bc, axis=bh, half_len=half_len, plate_r=plate_r, plate_t=0.04,
                  plate_offsets=(float(collar_at) + 0.04, float(collar_at) + 0.084), collar_at=collar_at, plates=True)
    for sgn in (-1.0, 1.0):
        car_c = np.array([tx + bh[0] * (sgn * half_w), bar_y, tz + bh[2] * (sgn * half_w)])
        pm.box((car_c[0], car_c[1], car_c[2]), (0.025, 0.038, 0.025), col=P.COL_FRAME, spec=P.SPEC_METAL)
    return bc + bh * (half_len - 0.04), bc - bh * (half_len - 0.04)


def band_tube(pm: P.SceneMesh, p0, p1, col=P.COL_BAND, r=0.011, via_pt=None):
    a, b = np.asarray(p0, dtype=np.float64), np.asarray(p1, dtype=np.float64)
    if via_pt is not None:
        m = np.asarray(via_pt, dtype=np.float64)
        pm.tube([a, m, b], r, col, (0.25, 30.0), segs=8)
    else:
        pm.cylinder(a, b, r, r, segs=10, col=col, spec=(0.25, 30.0))


def make_fd(ps: Pose, pm: P.SceneMesh, primary, secondary=None, fit=None, az=35.0, el=14.0,
            glow=1.0, floor_y=0.0, up_hint=UPW):
    return FrameData(
        ps, pm, list(primary), dict(secondary or {}),
        fit_pts=(None if fit is None else np.asarray(fit, dtype=np.float64)),
        cam_az=float(az), cam_el=float(el), floor_y=float(floor_y), glow=float(glow),
        up_hint=tuple(float(x) for x in up_hint),
    )


def floor_mat(pm: P.SceneMesh, center_xz=(0.0, 0.0), length=2.0, width=0.80, top_y=0.003, dir_vec=(0, 0, 1)):
    add_mat_thin(pm, center_xz, dir_vec=dir_vec, length=length, width=width, top_y=top_y)


def curl_axis_fk(ps: Pose, s: str, ua_dir, flex_dir, flex_deg, grip=0.8, overhand=False, wrist_tilt_deg=0.0):
    """Exact anatomical elbow flexion around hinge axis from humerus direction `ua_dir` toward `flex_dir`.

    - Upper arm posed along `ua_dir` (unit shoulder->elbow direction).
    - Forearm direction `fa = R_el @ u` rotates toward `flex_dir` by `flex_deg` (0 = straight along upper arm).
    - Palm normal `pn` points along inner forearm (supinated curl default), flipped when `overhand=True`.
    - Resulting `knuckle_axis` is parallel to elbow hinge axis `cross(u, n)` for symmetric pairs!
    Returns (grip_center, knuckle_axis).
    """
    from engine import axis_angle_rot
    u = normalize(np.asarray(ua_dir, dtype=np.float64))
    fx = np.asarray(flex_dir, dtype=np.float64)
    n = normalize(fx - np.dot(fx, u) * u, fallback=(0.0, 0.0, 1.0))
    ax = normalize(np.cross(u, n), fallback=(1.0, 0.0, 0.0))
    R = axis_angle_rot(ax, math.radians(float(flex_deg)))
    fa = normalize(R @ u)
    pn_base = normalize(R @ n)
    pn = -pn_base if overhand else pn_base
    hd = fa
    if abs(wrist_tilt_deg) > 1e-6:
        # Rotate hand around knuckle axis relative to forearm to keep knuckles aligned with forearm:
        Rk = axis_angle_rot(ax, math.radians(float(wrist_tilt_deg)))
        hd = normalize(Rk @ fa)
    ps.arm_fk(s, ua_dir=u, ua_front=n, fa_dir=fa, fa_front=pn_base,
              hand_dir=hd, palm_dir=pn, grip=grip, u_lean=2.0)
    return ps.grip_center(s), ps.knuckle_axis(s)


def goblet_kb(pm: P.SceneMesh, gL, gR, bell_dir, handle_half=0.105):
    """Draws a goblet kettlebell whose metal handle passes through both fists at gcL/gR.
    bell_dir = direction from handle center down into bell body (usually -UPW)."""
    gL, gR = np.asarray(gL, dtype=np.float64), np.asarray(gR, dtype=np.float64)
    c = 0.5 * (gL + gR)
    ax = normalize(gL - gR)
    bd = normalize(np.asarray(bell_dir, dtype=np.float64))
    # Metal handle straight through both grip centers:
    pm.cylinder(c - ax * (handle_half + 0.04), c + ax * (handle_half + 0.04), 0.014, 0.014,
                segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
    bell_c = c + bd * 0.17
    # Two curved horn connectors from handle ends outside fists down to bell shoulders:
    for sgn in (-1.0, 1.0):
        h_end = c + ax * (sgn * (handle_half + 0.03))
        h_mid = c + ax * (sgn * (handle_half + 0.06)) + bd * 0.06
        horn_end = bell_c + ax * (sgn * 0.055) - bd * 0.055
        pm.tube([h_end, h_mid, horn_end], 0.014, P.COL_BAR_DARK, P.SPEC_METAL, segs=10)
    # Bell body sphere + flat-ish base ring:
    pm.sphere(bell_c, 0.095, (0.11, 0.125, 0.15), spec=(0.35, 44.0), lat=12, lon=20, scale=(1.05, 1.0, 1.0))
    return bell_c
