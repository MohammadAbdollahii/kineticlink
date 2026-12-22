"""Shared pose, prop and framing helpers for KineticLink 3D exercise loops.
Everything is procedurally generated from our CC0 MakeHuman base rig and parametric primitives."""
from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

from engine import Rig, normalize, axis_angle_rot
from poses import Pose, rot_axis
from character import default_shadows
from renderer import add_motion_arrow
import props as P
import machines as M

UPW = np.array([0.0, 1.0, 0.0])
VOLT = np.array([0.843, 1.0, 0.243])


@dataclass
class FrameData:
    ps: Pose
    pm: P.SceneMesh
    primary: list
    secondary: dict = field(default_factory=dict)
    fit_pts: np.ndarray | None = None   # extra world points (e.g. barbell ends, DB heads) to include in camera fit
    cam_az: float = 35.0                # deg: 0 = from +Z, +90 = from +X, -90 = from -X, +-180 = from -Z
    cam_el: float = 14.0                # deg above horizon
    floor_y: float = 0.0                # studio floor plane height
    glow: float = 1.0                   # muscle glow multiplier
    up_hint: tuple = (0.0, 1.0, 0.0)
    target_fixed: np.ndarray | None = None  # optional fixed target point overriding auto center


def cam_dir_vec(az_deg: float, el_deg: float) -> np.ndarray:
    az, el = np.deg2rad(az_deg), np.deg2rad(el_deg)
    return normalize(np.array([np.sin(az) * np.cos(el), np.sin(el), np.cos(az) * np.cos(el)]))


def fit_view(pts: np.ndarray, az_deg: float, el_deg: float, ren_w: int, ren_h: int,
             tan_half: float, margin: float = 1.13, up_hint=(0.0, 1.0, 0.0),
             target_fixed=None, min_d=1.25):
    cd = cam_dir_vec(az_deg, el_deg)
    fwd = -cd
    up_h = np.asarray(up_hint, dtype=np.float64)
    right = np.cross(fwd, up_h)
    if np.linalg.norm(right) < 1e-5:
        right = np.cross(fwd, np.array([1.0, 0.0, 0.0]))
    right = normalize(right)
    upc = normalize(np.cross(right, fwd))

    ref = np.asarray(pts, dtype=np.float64).mean(axis=0)
    rel0 = pts - ref
    xr = rel0 @ right
    yr = rel0 @ upc
    xc = 0.5 * (float(xr.min()) + float(xr.max()))
    yc = 0.5 * (float(yr.min()) + float(yr.max()))
    ctr = ref + right * xc + upc * yc if target_fixed is None else np.asarray(target_fixed, dtype=np.float64)

    aspect = ren_w / ren_h
    mhw = (tan_half * aspect) / margin
    mhh = tan_half / margin
    rel = pts - ctr
    px = np.abs(rel @ right)
    py = np.abs(rel @ upc)
    dz = rel @ cd
    D = float(np.max(np.maximum(px / mhw + dz, py / mhh + dz))) + 0.06
    D = max(float(min_d), D)
    return ctr + cd * D, ctr


# ---------------------------------------------------------------------------
# Torso & leg setup helpers
# ---------------------------------------------------------------------------

def torso_lean_vecs(lean_deg: float, fwd_h):
    """up & front vectors for torso leaning forward from vertical by lean_deg toward horizontal fwd_h."""
    f = normalize(np.array([fwd_h[0], 0.0, fwd_h[2]], dtype=np.float64))
    a = np.deg2rad(lean_deg)
    up = normalize(np.cos(a) * UPW + np.sin(a) * f)
    fr = normalize(np.cos(a) * f - np.sin(a) * UPW)
    return up, fr, f


def latL(ps: Pose) -> np.ndarray:
    v = ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")
    return normalize(v)


def hip_latL(ps: Pose) -> np.ndarray:
    v = ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R")
    return normalize(v)


def base_stand(rig: Rig, pelvis=(0.0, 0.935, 0.0), lean=0.0, fwd=(0, 0, 1),
              spine_flex=0.0, chest_flex=0.0, pelvis_tilt=0.0, twist=0.0, side_bend=0.0,
              neck_flex=0.0, head_flex=0.0, head_turn=0.0):
    from poseutil import base_torso
    ps = Pose(rig)
    up, fr, fh = torso_lean_vecs(lean, fwd)
    base_torso(ps, np.asarray(pelvis, dtype=np.float64), up, fr,
               spine_flex=spine_flex, chest_flex=chest_flex, pelvis_tilt=pelvis_tilt,
               twist=twist, side_bend=side_bend, neck_flex=neck_flex, head_flex=head_flex, head_turn=head_turn)
    return ps, fh


def legs_floor(ps: Pose, half_stance=0.135, fwd_L=0.0, fwd_R=0.0, floor_y=0.0,
               toe_out=10.0, fwd_hint=None, knee_out=0.18, center_xz=None):
    """Places both shoe soles on `floor_y` at symmetric/offset positions relative to hip center.
    Uses actual posed hip positions projected horizontally (shifted slightly outward by half_stance)
    unless center_xz is supplied."""
    hL, hR = ps.pb.pos("thigh.L"), ps.pb.pos("thigh.R")
    if fwd_hint is None:
        fh = np.array([ps.front_dir[0], 0.0, ps.front_dir[2]], dtype=np.float64)
        if np.linalg.norm(fh) < 1e-3:
            fh = np.array([0.0, 0.0, 1.0])
        fh = normalize(fh)
    else:
        fh = normalize(np.array([fwd_hint[0], 0.0, fwd_hint[2]], dtype=np.float64))
    lax = hip_latL(ps)
    lax_h = normalize(np.array([lax[0], 0.0, lax[2]]))
    if center_xz is None:
        # Use midpoint of hip joints in XZ:
        mid_xz = np.array([0.5 * (hL[0] + hR[0]), 0.5 * (hL[2] + hR[2])])
    else:
        mid_xz = np.asarray(center_xz, dtype=np.float64)
    for s, fwd_off in (("L", fwd_L), ("R", fwd_R)):
        sgn = 1.0 if s == "L" else -1.0
        pxz = mid_xz + np.array([lax_h[0], lax_h[2]]) * (sgn * half_stance) + np.array([fh[0], fh[2]]) * fwd_off
        td = normalize(fh * np.cos(np.deg2rad(toe_out)) + lax_h * (sgn * np.sin(np.deg2rad(toe_out))))
        sd = np.array([0.0, -1.0, 0.0])
        kp = normalize(fh + lax_h * (sgn * knee_out))
        ps.foot_floor(s, ankle_xz=(float(pxz[0]), float(pxz[1])), toe_dir=td, sole_dir=sd,
                      floor_y=float(floor_y), knee_pole=kp)


def feet_on_platform(ps: Pose, l_xz, r_xz, platform_y, toe_dir=None, sole_dir=None,
                     pole_L=None, pole_R=None):
    if toe_dir is None:
        fh = np.array([ps.front_dir[0], 0.0, ps.front_dir[2]])
        toe_dir = normalize(fh) if np.linalg.norm(fh) > 1e-3 else np.array([0, 0, 1.0])
    for s, xz in (("L", l_xz), ("R", r_xz)):
        kp = (pole_L if s == "L" else pole_R)
        if kp is None:
            kp = normalize(toe_dir + 0.15 * hip_latL(ps) * (1 if s == "L" else -1))
        ps.foot_floor(s, ankle_xz=xz, toe_dir=toe_dir, sole_dir=sole_dir, floor_y=platform_y, knee_pole=kp)


# ---------------------------------------------------------------------------
# Bench / chair / pad geometry fitted to posed body
# ---------------------------------------------------------------------------

def supine_bench_fit(rig: Rig, incline_deg: float, t_or_args, pose_fn=None):
    """Not used directly — see press_bench_pose."""
    pass


def press_pose(rig: Rig, incline_deg: float, t: float, pad_pt=None,
               spine_flex=-3.0):
    """Supine on bench top plane through `pad_pt`, lifter's head along `H` (`[0,sin(a),cos(a)]`), chest along `Pn`.
    For flat/incline feet rest on floor y=0; for decline (`incline_deg<0`) ankles rest on raised foot support
    (caller draws roller pads at returned ankle positions)."""
    a = np.deg2rad(incline_deg)
    H = np.array([0.0, np.sin(a), np.cos(a)], dtype=np.float64)
    Pn = np.array([0.0, np.cos(a), -np.sin(a)], dtype=np.float64)
    pad_pt = np.array([0.0, 0.46, 0.0]) if pad_pt is None else np.asarray(pad_pt, dtype=np.float64).copy()
    from poseutil import torso_on_pad
    ps = Pose(rig)
    torso_on_pad(ps, pad_pt, H, Pn, mode="supine", spine_flex=spine_flex, chest_flex=-2.0,
                 neck_flex=5.0, head_flex=3.0)
    pel = ps.pelvis_pos
    hL = ps.pb.pos("thigh.L")
    hR = ps.pb.pos("thigh.R")
    hxs = (hL[0], hR[0])
    if incline_deg >= -1.0:
        foot_z = pel[2] - (0.50 if incline_deg < 10 else 0.47)
        for s, hx in (("L", hxs[0]), ("R", hxs[1])):
            sgn_lat = 1.0 if hx > 0.5 * (hL[0] + hR[0]) else -1.0
            ps.foot_floor(s, ankle_xz=(hx, foot_z), toe_dir=np.array([0.0, 0.05, -1.0]), sole_dir=np.array([0.0, -1.0, 0.0]),
                          floor_y=0.0, knee_pole=normalize(Pn + np.array([sgn_lat * 0.12, 0, 0])))
    else:
        # Decline: ankles hooked along -H from hips (feet direction goes up along -H), knees flexed toward +Pn:
        lat_b = normalize(np.cross(H, Pn))
        for s, shp in (("L", hL), ("R", hR)):
            # Lateral outward direction of this hip from pelvis center:
            off = (shp - pel) - np.dot(shp - pel, H) * H - np.dot(shp - pel, Pn) * Pn
            out = normalize(off, lat_b)
            ank = hL*0 + shp + (-H) * 0.78 - Pn * 0.05 + out * 0.04
            ps.leg_ik(s, ankle=ank, toe_dir=normalize(-H*0.6 + Pn*0.5), sole_dir=normalize(Pn - 0.6*H),
                      knee_pole=normalize(Pn*1.0 - H*0.25))
    return ps, H, Pn, pad_pt


def draw_press_bench(pm: P.SceneMesh, pad_pt, H, Pn, width=0.31):
    M.add_press_bench(pm, pad_pt, H, Pn, floor_y=0.0, width=width)


def chest_surface_ref(ps: Pose, pad_pt, Pn, H, dx_from_sh=0.0):
    """Measures anterior chest skin position near the sternum/nipple line (using high chest-bone weight
    so arms never pollute it!) and returns (chest_skin_midpoint_world, max_projection_along_Pn_from_pad_pt)."""
    r = ps.rig
    # Compute chest weight once per rig:
    if not hasattr(r, "_w_chest_arr"):
        mi = r.midx["chest"]
        wc = np.zeros(len(r.pos_rest))
        for k in range(r.skin_idx.shape[1]):
            wc += np.where(r.skin_idx[:, k] == mi, r.skin_w[:, k], 0.0)
        r._w_chest_arr = wc
    pos, _ = ps.pb.skin()
    shL, shR = ps.pb.pos("upper_arm.L"), ps.pb.pos("upper_arm.R")
    mid_sh = 0.5 * (shL + shR)
    lax = normalize(shL - shR)
    # Region along H: between shoulder line and 0.16m toward feet from shoulder line (mid-chest):
    s_ref = (pos - mid_sh) @ H
    band = (s_ref > (-0.19 + dx_from_sh)) & (s_ref < (0.03 + dx_from_sh)) & (r._w_chest_arr > 0.88)
    if band.sum() < 10:
        band = r._w_chest_arr > 0.7
    # Center chest skin laterally (|along lax| small relative to mid_sh):
    lat_d = np.abs((pos - mid_sh) @ lax)
    mask = band & (lat_d < 0.13)
    proj = (pos[mask] - pad_pt) @ Pn
    p95 = float(np.percentile(proj, 95))
    # Representative chest touch point at (lateral center, s along H):
    pts_in = pos[mask][proj > p95 - 0.02]
    c_pt = pts_in.mean(axis=0)
    # Project c_pt cleanly so along H it sits ~0.07m toward feet from shoulders:
    c_pt = mid_sh + H * (-0.08 + dx_from_sh) + lax * 0.0
    # Keep world component along Pn of measured skin:
    c_pt = (c_pt - pad_pt) - np.dot(c_pt - pad_pt, Pn) * Pn + pad_pt + Pn * p95
    return c_pt, p95


def draw_chair_fit(pm: P.SceneMesh, ps: Pose, seat_y: float, F, seat_w=0.38, seat_d=0.40,
                   back_h=0.66, floor_y=0.0, seat_tilt_deg=0.0):
    """Places P.add_chair_bench so its seat top is at seat_y under lifter's buttocks and backrest front
    face touches measured back skin of ps. Returns seat_ref point."""
    fc = np.array([F[0], 0.0, F[2]], dtype=np.float64)
    fc = normalize(fc)
    r = ps.rig
    if not hasattr(r, "_w_trunk_arr"):
        ids = [r.midx["hips"], r.midx["spine"], r.midx["chest"]]
        wt = np.zeros(len(r.pos_rest))
        for k in range(r.skin_idx.shape[1]):
            wt += np.where(np.isin(r.skin_idx[:, k], ids), r.skin_w[:, k], 0.0)
        r._w_trunk_arr = wt
    pos, _ = ps.pb.skin()
    tv = np.where(r._w_trunk_arr > 0.55)[0]
    pel = ps.pelvis_pos
    # Back skin points above seat_y+0.12 and below seat_y+0.62:
    pts = pos[tv]
    m = (pts[:, 1] > seat_y + 0.13) & (pts[:, 1] < seat_y + 0.62)
    if m.sum() < 10:
        m = pts[:, 1] > seat_y + 0.10
    pF = (pts[m] - np.array([pel[0], seat_y, pel[2]])) @ fc
    b_min = float(np.percentile(pF, 2))
    # Also buttock rearmost point near seat level:
    mb = (pts[:, 1] > seat_y - 0.02) & (pts[:, 1] < seat_y + 0.16)
    butt_min = float(np.min((pts[mb] - np.array([pel[0], seat_y, pel[2]])) @ fc)) if mb.any() else -0.11
    # Backrest front face lies at p0 - fc*0.175 + fc*0.03 = p0 - fc*0.145 (see props.add_chair_bench).
    # We want that plane at pel_proj_F + b_min - 0.004 (4mm behind back skin):
    # p0_along_F = pel_along_F + b_min - 0.004 + 0.145.
    lat_h = normalize(np.cross(UPW, fc))
    # Lateral position centered on trunk:
    mid_lat = np.array([pel[0], 0.0, pel[2]])
    p0 = mid_lat + fc * (b_min - 0.004 + 0.145)
    p0[1] = seat_y
    P.add_chair_bench(pm, p0, front_dir=fc, seat_w=seat_w, seat_d=seat_d, back_h=back_h, floor_y=floor_y)
    return p0


def add_flat_pad(mesh: P.SceneMesh, pad_center_top, along_z, normal_y, half_len, half_w=0.15, thick=0.06):
    M.add_box_rot(mesh, np.asarray(pad_center_top) - normalize(normal_y) * (thick * 0.5),
                  (half_w, thick * 0.5, half_len), axis_z=along_z, normal_y=normal_y,
                  col=P.COL_PAD, spec=P.SPEC_PAD)
    # Simple support legs from pad underside down to floor y=0:
    N = normalize(normal_y)
    Z = normalize(np.asarray(along_z, dtype=np.float64) - np.dot(along_z, N) * N)
    for s in (-half_len * 0.72, half_len * 0.72):
        pt = np.asarray(pad_center_top) + Z * s - N * (thick + 0.01)
        h = max(0.06, pt[1])
        mesh.box((pt[0], h * 0.5, pt[2]), (0.025, h * 0.5, 0.025), col=P.COL_FRAME, spec=P.SPEC_METAL)
        mesh.box((pt[0], 0.015, pt[2]), (half_w * 0.8, 0.015, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)


def add_mat_thin(pm: P.SceneMesh, center_xz, dir_vec=None, length=1.95, width=0.76, top_y=0.002):
    d = np.array([1.0, 0.0, 0.0], dtype=np.float64) if dir_vec is None else np.asarray(dir_vec, dtype=np.float64).copy()
    d[1] = 0.0
    d = normalize(d, (1.0, 0.0, 0.0))
    up = np.array([0.0, 1.0, 0.0])
    lat = normalize(np.cross(up, d))
    B = np.column_stack([lat, up, d])
    M.add_box_rot(pm, np.array([center_xz[0], top_y * 0.5, center_xz[1]]), (width * 0.5, top_y * 0.5, length * 0.5),
                  axis_z=d, normal_y=up, col=(0.075, 0.095, 0.12), spec=(0.15, 22.0))


# ---------------------------------------------------------------------------
# Barbell / dumbbell / cable helpers
# ---------------------------------------------------------------------------

def draw_bb(pm: P.SceneMesh, gcL, gcR, plate_r=0.195, collar_at=0.46, half_len=0.90,
            plate_offsets=None, plates=True):
    """Draws barbell centered midway between left/right grip centers along their connecting axis."""
    gL, gR = np.asarray(gcL, dtype=np.float64), np.asarray(gcR, dtype=np.float64)
    ax = normalize(gL - gR)
    c = 0.5 * (gL + gR)
    gh = 0.5 * float(np.linalg.norm(gL - gR))
    col_at = max(float(collar_at), gh + 0.085)
    if plate_offsets is None:
        base_o = col_at + 0.046
        plate_offsets = (base_o, base_o + 0.048)
        plate_offsets = tuple(o for o in plate_offsets if o < half_len - 0.06)
    hl_eff = max(half_len, (plate_offsets[-1] + 0.12 if plate_offsets else col_at + 0.18))
    P.add_barbell(pm, c, axis=ax, half_len=hl_eff, plate_r=plate_r, plate_t=0.042,
                  plate_offsets=plate_offsets if plates else (), collar_at=col_at, plates=plates)
    return c + ax * (hl_eff * 0.95), c - ax * (hl_eff * 0.95)


def draw_db(pm: P.SceneMesh, ps: Pose, s: str, scale=1.0):
    gc = ps.grip_center(s)
    ka = ps.knuckle_axis(s)
    P.add_dumbbell(pm, gc, handle_axis=ka, handle_half=0.080 * scale, head_r=0.058 * scale, head_t=0.048 * scale)
    return gc - ka * 0.15, gc + ka * 0.15


def draw_dbs_pair(pm: P.SceneMesh, ps: Pose, scale=1.0):
    p1, p2 = draw_db(pm, ps, "L", scale)
    p3, p4 = draw_db(pm, ps, "R", scale)
    return np.array([p1, p2, p3, p4])


def bb_at_axis(pm: P.SceneMesh, center, axis, half_len=0.90, plate_r=0.195, collar_at=0.46, plates=True):
    c = np.asarray(center, dtype=np.float64)
    a = normalize(axis)
    hl = max(float(half_len), float(collar_at) + 0.24)
    P.add_barbell(pm, c, axis=a, half_len=hl, plate_r=plate_r, plate_t=0.042,
                  plate_offsets=(collar_at + 0.046, collar_at + 0.094) if plates else (),
                  collar_at=collar_at, plates=plates)
    return c + a * hl * 0.92, c - a * hl * 0.92


def grip_on_line(ps: Pose, c_center, line_axis, grip_half, palm_n, hand_h, pole_fn=None, grip=1.0):
    """Two-hand grip symmetric around `c_center` along `line_axis`, at distance grip_half each side.
    Uses lifter-left direction to decide which target goes to 'L' so hands NEVER cross.
    palm_n, hand_h: constant vectors or callables fn(s, gt) -> vec.
    pole_fn: fn(s, gt) -> elbow pole direction vector.
    Returns (gtL_actual, gtR_actual, bL_unit)."""
    b = normalize(line_axis)
    shv = ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")
    bL = b if np.dot(b, shv) >= 0 else -b
    c = np.asarray(c_center, dtype=np.float64)
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        gt = c + bL * (sgn * grip_half)
        pn = palm_n(s, gt) if callable(palm_n) else palm_n
        hd = hand_h(s, gt) if callable(hand_h) else hand_h
        hd_o, pd_o = ps.grip_dirs_for_bar(bL, palm_normal=pn, hand_hint=hd)
        ep = pole_fn(s, gt) if pole_fn is not None else normalize(-pd_o * 0.5 - ps.up_dir * 0.5 + ps.L_dir * (0.3 if s == "L" else -0.3))
        ps.arm_ik(s, grip_target=gt, hand_dir=hd_o, palm_dir=pd_o, elbow_pole=ep, grip=grip)
    return ps.grip_center("L"), ps.grip_center("R"), bL


def side_lat_vec(ps: Pose, s: str) -> np.ndarray:
    return side_out_v(ps, s)


def side_out_v(ps: Pose, s: str) -> np.ndarray:
    v = ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R")
    u = normalize(v)
    return u if s == "L" else -u


def cable_to_bar(pm: P.SceneMesh, pulley_pt, bar_c, bar_axis, is_rope=False):
    pulley_pt = np.asarray(pulley_pt, dtype=np.float64)
    bc = np.asarray(bar_c, dtype=np.float64)
    ba = normalize(bar_axis)
    mesh_c = pm
    # Pulley housing + vertical support column behind (caller usually adds tower or we draw minimal overhead pulley):
    if is_rope:
        # Two rope tails from pulley to hands/grips given separately -> here just cable
        P.cable_line(mesh_c, pulley_pt, bc, col=(0.55, 0.58, 0.64))
    else:
        P.cable_line(mesh_c, pulley_pt, bc, col=(0.55, 0.58, 0.64))


def simple_cable_column(pm: P.SceneMesh, base_xz, top_pt, pull_to_pts, bar_axis=None, add_stack=True):
    """Clean single-column cable station at base_xz=(x,z) rising to top_pt, with cable(s) to handle(s)."""
    gx, gz = float(base_xz[0]), float(base_xz[1])
    tp = np.asarray(top_pt, dtype=np.float64)
    top_y = max(tp[1], 1.2)
    mesh_col = P.COL_FRAME
    pm.box((gx, top_y * 0.5, gz), (0.032, top_y * 0.5, 0.032), col=mesh_col, spec=P.SPEC_METAL)
    pm.box((gx, 0.02, gz), (0.17, 0.02, 0.38), col=mesh_col, spec=P.SPEC_METAL)
    # Overhead boom from (gx, top_y, gz) to tp (pulley):
    pm.cylinder((gx, top_y, gz), tp, 0.024, 0.024, segs=12, col=mesh_col, spec=P.SPEC_METAL)
    pm.cylinder(tp + np.array([-0.025, 0, 0]), tp + np.array([0.025, 0, 0]), 0.042, 0.042, segs=16,
                col=(0.22, 0.25, 0.30), spec=P.SPEC_METAL)
    if add_stack:
        # Weight stack inside frame slightly behind column:
        M.add_weight_stack(pm, np.array([gx, 0.06, gz - 0.12]), n_plates=8)
    for gc, hax, halflen in pull_to_pts:
        gc = np.asarray(gc, dtype=np.float64)
        P.cable_line(pm, tp, gc, col=(0.55, 0.58, 0.64), radius=0.0042)
        if hax is not None:
            M.add_knuckle_handle(pm, gc, hax, half_len=halflen, r=0.014)


# ---------------------------------------------------------------------------
# Shadows & motion arrows
# ---------------------------------------------------------------------------

def ground_shadows(ps: Pose, floor_y=0.0):
    blobs = []
    cands = [
        ("hips", 0.30, 0.55), ("chest", 0.28, 0.32),
        ("foot.L", 0.14, 0.65), ("foot.R", 0.14, 0.65),
        ("hand.L", 0.12, 0.42), ("hand.R", 0.12, 0.42),
        ("shin.L", 0.13, 0.40), ("shin.R", 0.13, 0.40),
        ("forearm.L", 0.12, 0.32), ("forearm.R", 0.12, 0.32),
        ("head", 0.16, 0.28),
    ]
    for grp, r0, s0 in cands:
        p = ps.pb.pos(grp)
        # Lift origin slightly along bone center for shin/hand where pos is joint:
        h = max(0.0, float(p[1]) - float(floor_y))
        rad = r0 * (1.0 + 1.4 * h)
        st = s0 * float(np.exp(-2.4 * h))
        if st > 0.02:
            blobs.append((float(p[0]), float(p[2]), rad, st))
    return blobs


def volt_arrow(pm: P.SceneMesh, p0, p1, via=None, strength=0.62):
    a = np.asarray(p0, dtype=np.float64)
    b = np.asarray(p1, dtype=np.float64)
    if np.linalg.norm(b - a) < 0.06:
        return
    if via is not None:
        pts = [a, np.asarray(via, dtype=np.float64), b]
    else:
        pts = [a, b]
    add_motion_arrow(pm, pts, radius=0.0075, emis_strength=strength)


def sh_pos(ps: Pose, s: str) -> np.ndarray:
    return ps.pb.pos(f"upper_arm.{s}")


def arm_lat_out(ps: Pose, s: str) -> np.ndarray:
    """Horizontal/body lateral unit vector pointing outward from midline toward arm `s`'s shoulder."""
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    v = sh_pos(ps, s) - 0.5 * (shL + shR)
    # Project perpendicular to body up_dir so 'out' doesn't point toward head/feet:
    u = ps.up_dir
    v = v - np.dot(v, u) * u
    if np.linalg.norm(v) < 1e-4:
        v = side_out_v(ps, s)
    return normalize(v)



def press_lat_vec(ps: Pose, s: str, H, Pn) -> np.ndarray:
    """Unit lateral vector pointing from body midline toward this arm's side, perpendicular to bench H."""
    H = normalize(H)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    v = sh_pos(ps, s) - 0.5 * (shL + shR)
    v = v - np.dot(v, H) * H
    return normalize(v)


def chest_front_dist(ps: Pose):
    """Returns (point on anterior chest skin, forward distance of chest skin ahead of mid-shoulder along body front).
    Uses high chest-bone weight vertices so arms never distort it."""
    r = ps.rig
    if not hasattr(r, "_w_chest_arr"):
        mi = r.midx["chest"]
        wc = np.zeros(len(r.pos_rest))
        for k in range(r.skin_idx.shape[1]):
            wc += np.where(r.skin_idx[:, k] == mi, r.skin_w[:, k], 0.0)
        r._w_chest_arr = wc
    pos, _ = ps.pb.skin()
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    fwd = ps.front_dir
    up = ps.up_dir
    lat = normalize(shL - shR)
    mask = (r._w_chest_arr > 0.85)
    pts = pos[mask]
    lat_d = np.abs((pts - shm) @ lat)
    up_d = (pts - shm) @ up
    m2 = (lat_d < 0.11) & (up_d > -0.12) & (up_d < 0.14)
    if m2.sum() >= 8:
        pts = pts[m2]
    fp = (pts - shm) @ fwd
    p95 = float(np.percentile(fp, 95))
    # Average lateral & vertical center of those front points:
    c = np.mean(pts[fp >= p95 - 0.02], axis=0)
    return c, p95


def sh_torso(ps: Pose, sh_mid, up, front, **kw) -> Pose:
    """Initializes all limbs cleanly on torso then positions torso so mid-shoulder point lands at sh_mid."""
    from poseutil import base_torso
    pel_guess = np.asarray(sh_mid, dtype=np.float64) - normalize(up) * 0.46
    base_torso(ps, pel_guess, up, front, **kw)
    ps.torso_to_shoulders(sh_mid, up, front, **kw)
    return ps


def bb_hand_pose(ps: Pose, bar_c, bar_axis, grip_half=0.35, palm_n=None, hand_h=None, pole_fn=None, grip=1.0):
    """Symmetric grip on bar centered at bar_c along bar_axis; returns (gcL, gcR)."""
    if palm_n is None:
        palm_n = ps.front_dir
    if hand_h is None:
        hand_h = lambda s, gt: normalize(gt - sh_pos(ps, s))
    return grip_on_line(ps, bar_c, bar_axis, grip_half, palm_n, hand_h, pole_fn=pole_fn, grip=grip)[:2]


def single_cable_to_pm(pm: P.SceneMesh, pulley_pt, gc_pts):
    for gc in gc_pts:
        P.cable_line(pm, np.asarray(pulley_pt, dtype=np.float64), np.asarray(gc, dtype=np.float64),
                     col=(0.55, 0.58, 0.64), radius=0.004)



def foot_verts(rig: Rig):
    if not hasattr(rig, "_foot_vs_arr"):
        ids = [rig.midx["foot.L"], rig.midx["foot.R"]]
        wf = np.zeros(len(rig.pos_rest))
        for k in range(rig.skin_idx.shape[1]):
            wf += np.where(np.isin(rig.skin_idx[:, k], ids), rig.skin_w[:, k], 0.0)
        rig._foot_vs_arr = np.where(wf > 0.5)[0]
    return rig._foot_vs_arr


def min_foot_y(ps: Pose, pos=None) -> float:
    if pos is None:
        pos, _ = ps.pb.skin()
    fv = foot_verts(ps.rig)
    return float(pos[fv][:, 1].min())
