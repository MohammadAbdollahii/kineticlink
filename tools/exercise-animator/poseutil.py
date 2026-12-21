"""Reusable biomechanical pose & framing utilities for KineticLink exercise loops.
All helpers operate on a fresh Pose(rig) per frame so frames are deterministic and parallel-safe."""
from __future__ import annotations

import numpy as np
from engine import Rig, normalize, make_basis, axis_angle_rot
from poses import Pose
import props as P

UPW = np.array([0.0, 1.0, 0.0])


def V(x, y, z):
    return normalize(np.array([x, y, z], dtype=np.float64))


_CACHE = {}


def get_ref(rig: Rig):
    if "trunk_idx" in _CACHE and _CACHE.get("rig") is rig:
        return _CACHE
    pr = rig.pos_rest
    si, sw = rig.skin_idx, rig.skin_w

    def gw(names):
        mids = [rig.midx[n] for n in names]
        w = np.zeros(len(pr), dtype=np.float64)
        for k in range(si.shape[1]):
            w += np.where(np.isin(si[:, k], mids), sw[:, k], 0.0)
        return w

    w_tr = gw(["hips", "spine", "chest"])
    trunk_idx = np.where(w_tr > 0.55)[0]
    w_hips = gw(["hips"])
    hips_idx = np.where(w_hips > 0.50)[0]
    # Chest reference skin point on anterior sternum/nipple line (body front = +Z at rest):
    w_ch = gw(["chest"])
    cj = rig.P_rest[rig.midx["chest"]]
    ch_mask = (w_ch > 0.5) & (np.abs(pr[:, 0]) < 0.045) & (np.abs(pr[:, 1] - (cj[1] + 0.05)) < 0.08)
    ch_pts = pr[ch_mask]
    # front-most ~5% along +Z:
    cz = ch_pts[:, 2]
    ch_front = ch_pts[cz >= np.percentile(cz, 95)].mean(axis=0)

    # Thigh/knee front point for machines rollers (patella region):
    toe_pts = {}
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        w_ft = gw([f"foot.{s}"])
        sh_mask = (w_ft > 0.5) & (pr[:, 0] * sgn > 0.0)
        fpts = pr[sh_mask]
        tidx_all = np.where(sh_mask)[0]
        # Toe box = forward-most 15% along +Z of foot-weighted verts:
        tz = fpts[:, 2]
        sel_t = tidx_all[tz >= np.percentile(tz, 88)]
        toe_pts[s] = pr[sel_t].copy()

    _CACHE.clear()
    _CACHE.update({"rig": rig, "trunk_idx": trunk_idx, "hips_idx": hips_idx,
                   "chest_front_rest": ch_front, "toe_rest_pts": toe_pts})
    return _CACHE


def sh_pos(ps: Pose, s: str) -> np.ndarray:
    return ps.pb.pos(f"upper_arm.{s}")


def hip_pos(ps: Pose, s: str) -> np.ndarray:
    return ps.pb.pos(f"thigh.{s}")


def el_pos(ps: Pose, s: str) -> np.ndarray:
    return ps.pb.pos(f"forearm.{s}")


def wr_pos(ps: Pose, s: str) -> np.ndarray:
    return ps.pb.pos(f"hand.{s}")


def side_out(ps: Pose, s: str) -> np.ndarray:
    """Unit vector pointing laterally outward toward side `s` (away from opposite hip)."""
    v = hip_pos(ps, "L") - hip_pos(ps, "R")
    return normalize(v) if s == "L" else normalize(-v)


def lat_axisL(ps: Pose) -> np.ndarray:
    """Unit bar/lateral axis pointing from character's right toward left (parallel to shoulder line)."""
    v = ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")
    return normalize(v)


def orient_bar(ps: Pose, bar_axis) -> np.ndarray:
    """Orient given bar direction unit vector so its positive end points to lifter's left."""
    b = normalize(bar_axis)
    lvec = ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")
    if np.dot(b, lvec) < 0:
        b = -b
    return b


def torso_angle_vecs(lean_deg: float = 0.0, side_yaw_deg: float = 0.0):
    """
    Body longitudinal axis `up` and anterior `front` for torso leaning forward by lean_deg
    (0 = standing straight up, 90 = horizontal leaning forward along +Z).
    """
    a = np.deg2rad(lean_deg)
    up = np.array([0.0, np.cos(a), np.sin(a)], dtype=np.float64)
    fr = np.array([0.0, -np.sin(a), np.cos(a)], dtype=np.float64)
    if side_yaw_deg != 0.0:
        R = axis_angle_rot(UPW, np.deg2rad(side_yaw_deg))
        up = R @ up
        fr = R @ fr
    return normalize(up), normalize(fr)


def base_torso(ps: Pose, pelvis, up, front, **kw) -> Pose:
    """
    Poses torso AND resets all limb master matrices (thigh/shin/foot & arm/hand/fingers/thumb)
    in a clean parent-aligned default relative to the new body frame so full-body `pb.skin()` never
    references stale rest-pose limb Mskin matrices. Call specific limb FK/IK afterwards as needed.
    """
    ps.torso(pelvis, up, front, **kw)
    pb = ps.pb
    u_b = ps.up_dir
    f_b = ps.front_dir
    lat_b = normalize(np.cross(u_b, f_b))
    # Verify lat_b points to L hip side:
    lvec = hip_pos(ps, "L") - hip_pos(ps, "R")
    if np.dot(lat_b, lvec) < 0:
        lat_b = -lat_b
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        lat_s = sgn * lat_b
        th_d = normalize(-u_b * 1.0 + lat_s * 0.06)
        pb.orient(f"thigh.{s}", th_d, f_b)
        pb.orient(f"shin.{s}", th_d, f_b)
        # Foot default toes along f_b if f_b not near parallel to th_d, else along u_b perpendicular to th_d:
        td = f_b - np.dot(f_b, th_d) * th_d
        if np.linalg.norm(td) < 1e-3:
            td = u_b - np.dot(u_b, th_d) * th_d
        td = normalize(td)
        sd = normalize(th_d - np.dot(th_d, td) * td)
        pb.orient(f"foot.{s}", td, sd)

        # Arms hanging along -u_b slightly outward, forearms continuing:
        ua_d = normalize(-u_b + lat_s * 0.22)
        fa_d = normalize(-u_b + lat_s * 0.22 + f_b * 0.08)
        pb.orient(f"upper_arm.{s}", ua_d, f_b)
        pb.orient(f"forearm.{s}", fa_d, f_b)
        ps.hand(s, fa_d, f_b, grip=0.0)
    return ps


def torso_lean_dir(lean_deg: float, dir_fwd) -> tuple[np.ndarray, np.ndarray]:
    """Body up & chest front in plane spanned by world UPW and horizontal `dir_fwd` when leaning forward by lean_deg."""
    f = np.asarray(dir_fwd, dtype=np.float64).copy()
    f[1] = 0.0
    f = normalize(f)
    a = np.deg2rad(lean_deg)
    up = normalize(np.cos(a) * UPW + np.sin(a) * f)
    fr = normalize(np.cos(a) * f - np.sin(a) * UPW)
    return up, fr


def feet_on_floor(ps: Pose, l_xz, r_xz, floor_y: float = 0.0, toe_L=None, toe_R=None,
                  toe_out_deg: float = 10.0, sole_L=None, sole_R=None,
                  knee_L=None, knee_R=None, body_front_h=None):
    """Places left and right shoe soles flush on floor/platform at given (x,z) positions."""
    if body_front_h is None:
        fh = np.array([ps.front_dir[0], 0.0, ps.front_dir[2]])
        body_front_h = normalize(fh) if np.linalg.norm(fh) > 1e-3 else np.array([0.0, 0.0, 1.0])
    fh = normalize(body_front_h)
    lat = normalize(np.cross(UPW, fh))  # cross(+Y, +Z) = +X for standing front=+Z
    # Verify `lat` points toward character left:
    hv = hip_pos(ps, "L") - hip_pos(ps, "R")
    if np.dot(lat, hv) < 0:
        lat = -lat

    for s, xz in (("L", l_xz), ("R", r_xz)):
        if s == "L":
            td = toe_L if toe_L is not None else normalize(fh + np.deg2rad(toe_out_deg) * lat)
            sd = sole_L
            kp = knee_L if knee_L is not None else normalize(fh + 0.12 * lat)
        else:
            td = toe_R if toe_R is not None else normalize(fh - np.deg2rad(toe_out_deg) * lat)
            sd = sole_R
            kp = knee_R if knee_R is not None else normalize(fh - 0.12 * lat)
        ps.foot_floor(s, ankle_xz=xz, toe_dir=td, sole_dir=sd, floor_y=floor_y, knee_pole=kp)


def torso_on_pad(ps: Pose, pad_pt, along_up, pad_normal, mode: str = "supine", **kw) -> Pose:
    """
    Places lifter's trunk lying on a flat/incline/decline bench whose top surface passes through `pad_pt`
    (the point directly under the lifter's pelvis/back along `along_up`).
    `along_up` = direction hips -> shoulders along bench.
    `pad_normal` = unit normal pointing OUT of the bench pad surface (away from bench material).
    mode='supine' -> lifter on back (chest faces along +pad_normal).
    mode='prone'  -> lifter face-down (chest/belly presses into pad, facing -pad_normal).
    """
    r = ps.rig
    ref = get_ref(r)
    tv = ref["trunk_idx"]
    aup = normalize(along_up)
    pn = normalize(pad_normal)
    body_front = pn if mode == "supine" else -pn
    pad_pt = np.asarray(pad_pt, dtype=np.float64)

    pel = pad_pt + pn * 0.13
    for _ in range(2):
        base_torso(ps, pel, aup, body_front, **kw)
        pos, _ = ps.pb.skin()
        proj = (pos[tv] - pad_pt) @ pn
        pmin = float(np.percentile(proj, 0.5))
        pel = pel + (0.004 - pmin) * pn
    base_torso(ps, pel, aup, body_front, **kw)
    return ps


def seat_on_pad(ps: Pose, seat_top_pt, front_dir, lean_deg: float = 0.0, seat_normal=None, **kw) -> Pose:
    """
    Places lifter seated on horizontal seat pad whose top face passes through `seat_top_pt`
    (pad point directly beneath buttocks). `front_dir` is horizontal direction lifter faces.
    """
    pn = UPW if seat_normal is None else normalize(seat_normal)
    f = np.asarray(front_dir, dtype=np.float64).copy()
    f = normalize(f - np.dot(f, pn) * pn)
    a = np.deg2rad(lean_deg)
    up = normalize(np.cos(a) * pn + np.sin(a) * f)
    base_torso(ps, np.asarray(seat_top_pt, dtype=np.float64) + pn * 0.11, up, f, **kw)

    ref = get_ref(ps.rig)
    hv = ref["hips_idx"]
    pad_pt = np.asarray(seat_top_pt, dtype=np.float64)
    for _ in range(2):
        pos, _ = ps.pb.skin()
        proj = (pos[hv] - pad_pt) @ pn
        pmin = float(np.percentile(proj, 1))
        pel = np.asarray(ps.pelvis_pos) + (0.005 - pmin) * pn
        base_torso(ps, pel, up, f, **kw)
    return ps


def overhand_bar_grip(ps: Pose, bar_c, bar_dir, grip_half=0.36, palm_hint=None,
                      hand_hint=None, elbow_pole_fn=None, grip=1.0):
    """
    Symmetric two-hand grip on a barbell/bar at center `bar_c` running along `bar_dir`.
    Left hand grips on lifter-left side (`bar_c + bL*grip_half`), right on `bar_c - bL*grip_half`.
    """
    b = normalize(bar_dir)
    lvec = sh_pos(ps, "L") - sh_pos(ps, "R")
    bL = b if np.dot(b, lvec) >= 0 else -b  # unit bar direction pointing toward character's left
    bc = np.asarray(bar_c, dtype=np.float64)
    for s, sgn_side in (("L", 1.0), ("R", -1.0)):
        gt = bc + bL * (sgn_side * grip_half)
        if hand_hint is None:
            hh = gt - sh_pos(ps, s)
        elif callable(hand_hint):
            hh = hand_hint(s, gt)
        else:
            hh = np.asarray(hand_hint, dtype=np.float64)
        if palm_hint is None:
            ph = ps.front_dir
        elif callable(palm_hint):
            ph = palm_hint(s)
        else:
            ph = np.asarray(palm_hint, dtype=np.float64)
        hd, pd = ps.grip_dirs_for_bar(b, palm_normal=ph, hand_hint=hh)
        if elbow_pole_fn is not None:
            ep = elbow_pole_fn(s, gt, hd, pd)
        else:
            sv = side_out(ps, s)
            ep = normalize(-pd * 0.6 - ps.up_dir * 0.6 + sv * 0.35)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd, elbow_pole=ep, grip=grip)


def add_dbs_for_hands(mesh: P.SceneMesh, ps: Pose, sides=("L", "R"), scale=1.0):
    """Draws one dumbbell centered at each hand's grip tunnel with handle along knuckle axis."""
    for s in sides:
        gc = ps.grip_center(s)
        ka = ps.knuckle_axis(s)
        P.add_dumbbell(mesh, gc, ka,
                       handle_half=0.095 * scale, head_r=0.060 * scale, head_t=0.050 * scale)


def add_barbell_from_grips(ps: Pose, mesh: P.SceneMesh, bar_axis, half_len=1.05, plate_r=0.21, n_plates=3,
                          plate_spacing=0.052, inner_gap=0.08, plates=True, plate_t=0.042):
    """Draws a barbell along `bar_axis` centered midway between hand grips so bar goes through both fists."""
    b = normalize(bar_axis)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    c = 0.5 * (gL + gR)
    po = tuple(inner_gap + 0.48 + i * plate_spacing for i in range(n_plates)) if False else None
    # Use standard prop defaults unless custom offsets passed:
    P.add_barbell(mesh, c, axis=b, half_len=half_len, plate_r=plate_r, plate_t=plate_t, plates=plates)


def cam_basis(az: float, el: float):
    azr, elr = np.deg2rad(az), np.deg2rad(el)
    cd = np.array([np.sin(azr) * np.cos(elr), np.sin(elr), np.cos(azr) * np.cos(elr)], dtype=np.float64)
    return normalize(cd)


def compute_auto_camera(pos_world: np.ndarray, prop_pts_list, az: float, el: float,
                        ren_w: int, ren_h: int, tan_half: float,
                        margin_x: float = 1.15, margin_y: float = 1.15,
                        target_override=None, extra_pad: float = 0.08):
    """
    Computes (cam_pos, target) so that posed body skin + props fit comfortably inside the frame.
    `prop_pts_list`: list of (N,3) arrays (e.g., bounding box corners or full vertex arrays of props).
    When props contain large items like tall pull-up rig posts going down to floor, those still frame fine.
    """
    pts = [np.asarray(pos_world, dtype=np.float64)]
    for arr in prop_pts_list:
        if arr is not None and len(arr):
            pts.append(np.asarray(arr, dtype=np.float64))
    Pall = np.concatenate(pts, axis=0)
    cd = cam_basis(az, el)  # unit vector target -> camera
    fwd = -cd
    up_h = UPW
    right = normalize(np.cross(fwd, up_h))
    upc = normalize(np.cross(right, fwd))

    # Project onto view basis:
    xs = Pall @ right
    ys = Pall @ upc
    zs = Pall @ (-cd)
    x_lo, x_hi = np.percentile(xs, 0.5), np.percentile(xs, 99.5)
    y_lo, y_hi = np.percentile(ys, 0.5), np.percentile(ys, 99.5)
    # Always include true extrema unless extreme prop tails; blending lo percentiles with min/max is balanced:
    x_min, x_max = min(x_lo, float(xs.min())), max(x_hi, float(xs.max()))
    y_min, y_max = min(y_lo, float(ys.min())), max(y_hi, float(ys.max()))
    xc = 0.5 * (x_min + x_max)
    yc = 0.5 * (y_min + y_max)
    zc = float(np.median(zs))
    basis = np.column_stack([right, upc, -cd])
    ctr = basis @ np.array([xc, yc, zc]) if target_override is None else np.asarray(target_override, dtype=np.float64)

    rel = Pall - ctr
    xr = rel @ right
    yr = rel @ upc
    dz = rel @ cd  # positive = closer to camera
    thx = tan_half * (ren_w / ren_h)
    # Ensure point at distance (D - dz) along view axis has projected coordinate within half-extent:
    req_x = np.abs(xr) / (thx * (1.0 / margin_x)) + dz
    req_y = np.abs(yr) / (tan_half * (1.0 / margin_y)) + dz
    D = float(np.max(np.maximum(req_x, req_y))) + extra_pad
    D = max(D, 1.4)
    return ctr + cd * D, ctr
