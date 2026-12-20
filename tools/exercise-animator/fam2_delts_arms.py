"""FAM2: Shoulders / delts (31..44), biceps & forearms (45..54), triceps (55..63).
Convention: fn(rig, t) with t in [0, 1] = rep progress (0 = start/stretch/bottom, 1 = peak/lockout).
Production renders loop_u(i/N) = 0 -> 1 -> 0 seamlessly."""
from __future__ import annotations

import math
import numpy as np
from engine import Rig, normalize
from poses import Pose, rot_axis, lerp
import props as P
import machines as M
from poseutil import base_torso, seat_on_pad
from scene_kit import (
    UPW, VOLT, FrameData, press_pose, draw_press_bench, chest_surface_ref,
    draw_bb, bb_at_axis, draw_db, draw_dbs_pair, legs_floor, sh_torso, add_mat_thin,
    volt_arrow, torso_lean_vecs, bb_hand_pose, min_foot_y, sh_pos,
)
import common3d as C
import fam_util as U


# ---------------------------------------------------------------------------
# Shoulders / delts 31..44
# ---------------------------------------------------------------------------

def ex31_bb_ohp(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=4.0, half_stance=0.17,
                               knee_out=0.16, spine_flex=2.0, chest_flex=2.0, neck_flex=4.0)
    shm = C.sh_mid(ps)
    # Bar starts on upper chest in front of clavicles (well below chin, in front of chest skin) -> overhead lockout:
    bot_c = shm + fr * 0.22 - UPW * 0.04
    top_c = shm + UPW * 0.45 + fr * 0.10
    bc = lerp(bot_c, top_c, t)
    b_lat = C.latL(ps)
    f_h = C.horiz(fr)

    def pn_fn(s, gt):
        return normalize(UPW * 0.9 + f_h * 0.35)

    def hd_fn(s, gt):
        return normalize(f_h * 0.8 - UPW * 0.3)

    def pole_fn(s, gt):
        out = C.out_lat(ps, s)
        return normalize(out * 0.75 - UPW * (0.75 if t < 0.6 else 0.4) + f_h * 0.1)

    C.pair_bar(ps, bc, b_lat, 0.31, pn=pn_fn, hd=hd_fn, pole_fn=pole_fn, grip=0.82)
    pm = P.SceneMesh()
    fit = C.draw_pair_barbell(pm, ps, collar_at=0.52, plate_r=0.19, plate_ext=0.24)
    return U.frame(ps, pm, ["front_delts"], {"triceps": 0.45, "side_delts": 0.35},
                   fit=fit, az=42, el=12, glow=0.85 + 0.25 * t)


def _seated_press_setup(rig, pm, lean_deg=-6.0):
    p0 = C.fixed_chair(pm, rig, seat_y=0.46, F=(0, 0, 1), ref_lean=-9.0, back_h=0.64)
    ps = Pose(rig)
    C.sit_fixed(ps, p0, (0, 0, 1), lean_deg=lean_deg, spine_flex=2.0, neck_flex=2.0)
    C.seated_legs(ps, p0, (0, 0, 1), fwd_foot=0.38, half_stance=0.165)
    return ps, p0


def ex32_seated_db_press(rig, t):
    pm = P.SceneMesh()
    ps, p0 = _seated_press_setup(rig, pm, lean_deg=-7.0)
    shm = C.sh_mid(ps)
    f_h = C.horiz(ps.front_dir)
    for s in ("L", "R"):
        out = C.out_lat(ps, s)
        sh_s = sh_pos(ps, s)
        # Lateral offset of hand from sh_mid ~0.40 at bottom -> ~0.24 overhead, all well clear of skull:
        gt_bot = np.array([sh_s[0] + out[0] * 0.20, sh_s[1] - 0.08, sh_s[2] + 0.12])
        gt_bot = sh_s + out * 0.20 - UPW * 0.08 + f_h * 0.12
        gt_top = sh_s + out * 0.03 + UPW * 0.43 + f_h * 0.04
        gt = lerp(gt_bot, gt_top, t)
        lat_bar = C.latL(ps)
        C.arm_to(ps, s, gt, pn=f_h, hd_hint=UPW, b_ax=lat_bar,
                 pole=normalize(out * 0.85 - UPW * 0.55 + f_h * 0.25), grip=0.8)
    fit = C.draw_dbs_at(ps, pm, scale=0.95)
    return U.frame(ps, pm, ["front_delts"], {"triceps": 0.42, "side_delts": 0.35},
                   fit=fit, az=38, el=14, glow=0.85 + 0.25 * t)


def ex33_arnold_press(rig, t):
    pm = P.SceneMesh()
    ps, p0 = _seated_press_setup(rig, pm, lean_deg=-6.0)
    lat_bar = C.latL(ps)
    f_h = C.horiz(ps.front_dir)
    for s in ("L", "R"):
        out = C.out_lat(ps, s)
        sh_s = sh_pos(ps, s)
        gt_bot = sh_s + out * 0.17 - UPW * 0.16 + f_h * 0.23
        gt_top = sh_s + out * 0.03 + UPW * 0.43 + f_h * 0.04
        gt = lerp(gt_bot, gt_top, t)
        # Palms rotate from facing chest (-front) through UP to forward (+front):
        pn = normalize(-f_h * math.cos(math.pi * t) + UPW * math.sin(math.pi * t))
        hd = normalize(UPW * math.cos(math.pi * t) + f_h * math.sin(math.pi * t))
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, b_ax=lat_bar,
                 pole=normalize(out * 0.75 - UPW * 0.65), grip=0.8)
    fit = C.draw_dbs_at(ps, pm, scale=0.92)
    return U.frame(ps, pm, ["front_delts"], {"side_delts": 0.4, "triceps": 0.3},
                   fit=fit, az=40, el=14, glow=0.85 + 0.25 * t)


def ex34_db_lat_raise(rig, t):
    # Pure frontal-plane hinge FK around fixed horizontal shoulder axis -> straight wide T raise, zero chicken-wing.
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=3.0, half_stance=0.16, spine_flex=3.0)
    latL_u = normalize(C.horiz(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"), (1, 0, 0)))
    f_h = C.horiz(ps.front_dir, (0, 0, 1))
    deg_b = lerp(10.0, 86.0, t)
    for s in ("L", "R"):
        out_s = latL_u if s == "L" else -latL_u
        ax_rot = normalize(np.cross(out_s, UPW))
        Rm = rot_axis(ax_rot, deg_b)
        ua_d = Rm @ normalize(-UPW + out_s * 0.08)
        fa_d = Rm @ normalize(-UPW + out_s * 0.16)
        pn_d = Rm @ normalize(-out_s)
        pn_d = normalize(pn_d - np.dot(pn_d, fa_d) * fa_d)
        uaf = normalize(f_h - np.dot(f_h, ua_d) * ua_d)
        ps.arm_fk(s, ua_dir=ua_d, ua_front=uaf, fa_dir=fa_d, fa_front=pn_d,
                  hand_dir=fa_d, palm_dir=pn_d, grip=0.85, u_lean=2.0)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=1.0)
    return U.frame(ps, pm, ["side_delts"], {"front_delts": 0.25}, fit=fit,
                   az=28, el=12, glow=0.85 + 0.25 * t)


def ex35_cable_lat_raise(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=4.0, half_stance=0.15, spine_flex=3.0)
    # Tower on lifter's L side (L shoulder x>0 for fwd=+Z); compute fixed anchor from reference side:
    s_work = "L"
    out_L = C.out_lat(ps, s_work)  # outward unit for L (approx world +X)
    col_xz = (float(out_L[0]) * 1.15, float(out_L[2]) * 1.15 + 0.05)
    pw = np.array([float(out_L[0]) * 0.98, 0.40, float(out_L[2]) * 0.98 + 0.05])
    shL = sh_pos(ps, s_work)
    # Hand moves from in front of left outer thigh out & up to shoulder height, all on L side (never crosses midline):
    gt_bot = shL - out_L * 0.03 - UPW * 0.36 + fr * 0.15
    gt_top = shL + out_L * 0.43 - UPW * 0.02 + fr * 0.10
    gt = lerp(gt_bot, gt_top, t)
    pn = C.linv(-UPW * 0.7 - out_L * 0.4, fr * 0.5 - UPW * 0.5, t)
    hd = C.linv(-UPW * 0.8 + out_L * 0.2, out_L * 0.8 + fr * 0.2, t)
    C.arm_to(ps, s_work, gt, pn=pn, hd_hint=hd, pole=normalize(out_L * 0.5 - UPW * 0.8), grip=0.82)
    U.relaxed_arm_fk(ps, "R", side_flex=14.0, shoulder_flex=-2.0, elbow_flex=12.0)
    pm = P.SceneMesh()
    U.cable_station_fixed(pm, col_xz=col_xz, pulley_pt=pw, cable_ends=[ps.grip_center(s_work)])
    M.add_knuckle_handle(pm, ps.grip_center(s_work), ps.knuckle_axis(s_work), half_len=0.075, r=0.012)
    fit = np.array([ps.grip_center("L"), ps.grip_center("R")])
    return U.frame(ps, pm, ["side_delts"], {"front_delts": 0.25}, fit=fit,
                   az=22, el=12, glow=0.85 + 0.25 * t)


def ex36_machine_lat_raise(rig, t):
    pm = P.SceneMesh()
    p0 = C.fixed_chair(pm, rig, seat_y=0.46, F=(0, 0, 1), ref_lean=-6.0, back_h=0.62)
    ps = Pose(rig)
    C.sit_fixed(ps, p0, (0, 0, 1), lean_deg=-6.0, spine_flex=2.0)
    C.seated_legs(ps, p0, (0, 0, 1), fwd_foot=0.37, half_stance=0.165)
    shm = C.sh_mid(ps)
    latL_u = normalize(C.horiz(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"), (1, 0, 0)))
    f_h = C.horiz(ps.front_dir, (0, 0, 1))

    # Fixed machine base frame & rear stack (independent of t):
    z0 = float(shm[2]) - 0.04
    x_frame = 0.62
    for sx in (-1.0, 1.0):
        pm.cylinder((sx * x_frame, 0.03, z0 + 0.06), (sx * x_frame, 0.03, float(shm[2]) - 0.48),
                    0.02, 0.02, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx * x_frame, 0.03, z0), (sx * x_frame, 0.26, z0),
                    0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sx * x_frame, 0.015, (z0 + float(shm[2]) - 0.48) * 0.5),
               (0.03, 0.015, abs(z0 - (float(shm[2]) - 0.48)) * 0.5 + 0.04), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((0.0, 0.05, float(shm[2]) - 0.48), (0.0, 1.50, float(shm[2]) - 0.48),
                0.024, 0.024, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    for sx in (-1.0, 1.0):
        pm.cylinder((sx * x_frame, 0.03, float(shm[2]) - 0.48), (0.0, 0.03, float(shm[2]) - 0.48),
                    0.018, 0.018, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([-0.52, 0.06, float(shm[2]) - 0.50]), n_plates=8)

    deg_b = lerp(12.0, 85.0, t)
    for s in ("L", "R"):
        out_s = latL_u if s == "L" else -latL_u
        ax_rot = normalize(np.cross(out_s, UPW))
        Rm = rot_axis(ax_rot, deg_b)
        ua_d = Rm @ normalize(-UPW + out_s * 0.12)
        fa_d = Rm @ normalize(-UPW + out_s * 0.22)
        pn_d = Rm @ normalize(-out_s)
        pn_d = normalize(pn_d - np.dot(pn_d, fa_d) * fa_d)
        uaf = normalize(f_h - np.dot(f_h, ua_d) * ua_d)
        ps.arm_fk(s, ua_dir=ua_d, ua_front=uaf, fa_dir=fa_d, fa_front=pn_d,
                  hand_dir=fa_d, palm_dir=pn_d, grip=0.82, u_lean=2.0)
        gc = ps.grip_center(s)
        M.add_knuckle_handle(pm, gc, ps.knuckle_axis(s), half_len=0.08, r=0.012)
        piv_s = np.array([float(shm[0]) + out_s[0] * x_frame, 0.26, z0])
        pm.cylinder(piv_s, gc, 0.015, 0.015, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.sphere(piv_s, 0.028, P.COL_FRAME, spec=P.SPEC_METAL)
    fit = np.array([ps.grip_center("L"), ps.grip_center("R")])
    return U.frame(ps, pm, ["side_delts"], {"front_delts": 0.25}, fit=fit,
                   az=40, el=14, glow=0.85 + 0.25 * t)


def ex37_db_front_raise(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.16, spine_flex=2.0)
    for s in ("L", "R"):
        C.curl_fk(ps, s, elbow_flex=lerp(18.0, 13.0, t), shoulder_flex=lerp(20.0, 92.0, t),
                  shoulder_abd=8.0, palm_mode="pronated", grip=0.8)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=1.0)
    return U.frame(ps, pm, ["front_delts"], {"side_delts": 0.28}, fit=fit,
                   az=44, el=12, glow=0.85 + 0.25 * t)


def ex38_plate_front_raise(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.16, spine_flex=2.0)
    for s in ("L", "R"):
        C.curl_fk(ps, s, elbow_flex=lerp(48.0, 36.0, t), shoulder_flex=lerp(18.0, 58.0, t),
                  shoulder_abd=2.2, palm_mode="hammer", grip=0.85)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    gm = 0.5 * (gL + gR)
    disc_ax = normalize(np.cross(gL - gR, UPW))
    f_h = C.horiz(fr, (0, 0, 1))
    if float(np.dot(disc_ax, f_h)) < 0.0:
        disc_ax = -disc_ax
    pm = P.SceneMesh()
    r_pl = 0.185
    pm.cylinder(gm - disc_ax * 0.022, gm + disc_ax * 0.022, r_pl, r_pl, segs=32,
                col=P.COL_PLATE, spec=P.SPEC_RUBBER)
    pm.torus(gm + disc_ax * 0.024, disc_ax, r_pl - 0.022, 0.004, col=VOLT * 0.55, n_major=32, n_minor=6)
    fit = np.array([gL, gR, gm + UPW * r_pl, gm - UPW * r_pl])
    return U.frame(ps, pm, ["front_delts"], {"pectorals": 0.2}, fit=fit,
                   az=44, el=14, glow=0.85 + 0.25 * t)


def ex39_db_reverse_fly(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.90, -0.08], lean=58.0, fwd=(0, 0, 1),
                               half_stance=0.17, cxz=(0, -0.08), knee_out=0.25,
                               spine_flex=6.0, neck_flex=8.0)
    for s in ("L", "R"):
        out = C.out_lat(ps, s)
        sh_s = sh_pos(ps, s)
        gt_bot = sh_s - UPW * 0.40 + out * 0.13
        gt_top = sh_s + out * 0.45 - UPW * 0.05
        gt = lerp(gt_bot, gt_top, t)
        hd = C.linv(-UPW, out * 0.85 - UPW * 0.2, t)
        pn = normalize(-UPW * 0.7 - out * 0.35)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, pole=normalize(out * 0.35 - UPW * 0.8), grip=0.8)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=0.95)
    return U.frame(ps, pm, ["rear_delts"], {"upper_back": 0.4, "traps": 0.35}, fit=fit,
                   az=142, el=22, glow=0.85 + 0.25 * t)


def ex40_reverse_pec_deck(rig, t):
    pm = P.SceneMesh()
    seat_top = np.array([0.0, 0.46, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    U.seat_stool(ps, pm, seat_top=seat_top, F=F, lean_deg=10.0, spine_flex=4.0)
    for s in ("L", "R"):
        shx = ps.pb.pos(f"thigh.{s}")[0]
        ps.foot_floor(s, ankle_xz=(float(shx * 1.3), 0.40), toe_dir=F, sole_dir=-UPW,
                      floor_y=0.0, knee_pole=F)
    shm = C.sh_mid(ps)
    shL, shR = ps.pb.pos("upper_arm.L"), ps.pb.pos("upper_arm.R")
    c_chest, pfwd = C.chest_front_dist(ps)
    pad_z = float(shm[2]) + float(pfwd) + 0.06
    pad_y = float(shm[1]) - 0.07
    pm.box((0.0, pad_y, pad_z), (0.10, 0.17, 0.03), col=P.COL_PAD, spec=P.SPEC_PAD)
    col_h_top = pad_y - 0.05
    pm.box((0.0, col_h_top * 0.5, pad_z + 0.045), (0.024, col_h_top * 0.5, 0.024),
           col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 0.015, pad_z + 0.06), (0.22, 0.015, 0.22), col=P.COL_FRAME, spec=P.SPEC_METAL)

    lat_h = normalize(np.array([C.horiz(shL - shR)[0], 0.0, C.horiz(shL - shR)[2]]))
    for s in ("L", "R"):
        out_h = C.horiz(C.out_lat(ps, s))
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sx = 1.0 if float(sh_s[0]) >= float(shm[0]) else -1.0
        gt_b = np.array([float(shm[0]) + sx * 0.18, float(shm[1]) - 0.04, pad_z + 0.15])
        gt_t = np.array([float(shm[0]) + sx * 0.50, float(shm[1]) - 0.02, float(shm[2]) - 0.05])
        gt = lerp(gt_b, gt_t, t)
        C.arm_to(ps, s, gt, pn=UPW, b_ax=lat_h, hd_hint=normalize(gt - sh_s),
                 pole=normalize(out_h * 0.9 + UPW * 0.2 - F * 0.2), grip=0.8)
        gc = ps.grip_center(s)
        M.add_knuckle_handle(pm, gc, ps.knuckle_axis(s), half_len=0.085, r=0.011)
        piv_s = np.array([float(shm[0]) + sx * 0.62, float(shm[1]) + 0.16, float(shm[2]) - 0.06])
        ph = float(piv_s[1])
        pm.cylinder((piv_s[0], 0.02, piv_s[2]), (piv_s[0], ph, piv_s[2]),
                    0.018, 0.018, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder(piv_s, gc, 0.015, 0.015, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.sphere(piv_s, 0.028, P.COL_FRAME, spec=P.SPEC_METAL)
    fit = np.array([ps.grip_center("L"), ps.grip_center("R")])
    return U.frame(ps, pm, ["rear_delts"], {"upper_back": 0.45, "traps": 0.3}, fit=fit,
                   az=142, el=22, glow=0.85 + 0.25 * t)


def ex41_cable_face_pull(rig, t):
    # Lifter faces +Z; cable column in front at fixed z=+1.62, fixed high pulley at (0, 1.78, 1.40).
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, -0.05], lean=-2.0, half_stance=0.16,
                               fwd_L=0.14, fwd_R=-0.14, cxz=(0, -0.05), spine_flex=2.0)
    pw = np.array([0.0, 1.80, 1.40])
    shm = C.sh_mid(ps)
    f_h = C.horiz(ps.front_dir)
    for s in ("L", "R"):
        lat_s = C.horiz(C.out_lat(ps, s))  # unit horizontal outward on side s
        sh_s = sh_pos(ps, s)
        gt_start = sh_s + lat_s * (-0.12) + UPW * 0.11 + f_h * 0.40
        gt_end = sh_s + lat_s * 0.14 + UPW * 0.11 + f_h * 0.11
        gt = lerp(gt_start, gt_end, t)
        pn = normalize(-f_h * 0.5 - UPW * 0.5)
        hd = normalize(lerp(f_h, lat_s * 0.6 + UPW * 0.2, t))
        pole = normalize(lat_s * 0.85 + UPW * 0.45 - f_h * 0.3)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, pole=pole, grip=0.82)
    pm = P.SceneMesh()
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    U.cable_station_fixed(pm, col_xz=(0.0, 1.62), pulley_pt=pw, cable_ends=[gcL, gcR],
                          stack_dir=(0, 0, 1))
    for s in ("L", "R"):
        gc = ps.grip_center(s)
        M.add_knuckle_handle(pm, gc, ps.knuckle_axis(s), half_len=0.05, r=0.012, col=(0.12, 0.14, 0.18))
    fit = np.array([gcL, gcR])
    return U.frame(ps, pm, ["rear_delts"], {"traps": 0.45, "upper_back": 0.4}, fit=fit,
                   az=85, el=12, glow=0.85 + 0.25 * t)


def ex42_landmine_press(rig, t):
    # Standing facing +Z, working left arm (L), bar pivoting on fixed floor base behind L side.
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=8.0, half_stance=0.15,
                               fwd_L=0.22, fwd_R=-0.20, cxz=(0, -0.04), knee_out=0.2,
                               spine_flex=3.0)
    shL = sh_pos(ps, "L")
    # Fixed landmine sleeve floor hinge:
    piv_f = np.array([0.42, 0.05, -0.88])
    # Reference middle hand point to define fixed handle radius D along fixed sphere around piv_f:
    p_mid_ref = shL + np.array([0.04, 0.18, 0.28])
    D = float(np.linalg.norm(p_mid_ref - piv_f))
    # Desired direction of arm from shoulder at t=0 (forward chest press) to t=1 (up-forward 45-deg press):
    d_bot = normalize(np.array([-0.12, -0.05, 0.99]))
    d_top = normalize(np.array([-0.10, 0.88, 0.46]))
    d_arm = C.linv(d_bot, d_top, t)
    # Intersect ray shL + lam*d_arm with sphere |X - piv_f|^2 = D^2 (positive root near lam~0.35):
    w0 = shL - piv_f
    bq = float(np.dot(d_arm, w0))
    cq = float(np.dot(w0, w0)) - D * D
    disc = max(0.0, bq * bq - cq)
    roots = [-bq - math.sqrt(disc), -bq + math.sqrt(disc)]
    cand = [r for r in roots if r > 0.05]
    lam = float(min(cand, key=lambda r: abs(r - 0.36))) if cand else 0.36
    lam = float(np.clip(lam, 0.28, 0.455))
    gt = shL + d_arm * lam
    # Direction of bar from fixed floor pivot through hand -> constant-radius sphere & welded plates:
    b_ray = normalize(gt - piv_f)
    out_s = C.out_lat(ps, "L")
    C.arm_to(ps, "L", gt, pn=normalize(fr * 0.5 - UPW * 0.5), hd_hint=d_arm, b_ax=b_ray,
             pole=normalize(out_s * 0.5 - UPW * 0.7), grip=0.85, wrist_max=0.49)
    U.relaxed_arm_fk(ps, "R", side_flex=14.0, shoulder_flex=0.0, elbow_flex=18.0)

    pm = P.SceneMesh()
    # Fixed landmine base plate & hinge at piv_f (y & xz fixed!):
    pm.box((piv_f[0], 0.012, piv_f[2]), (0.16, 0.012, 0.16), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((piv_f[0] - 0.05, piv_f[1], piv_f[2]), (piv_f[0] + 0.05, piv_f[1], piv_f[2]),
                0.026, 0.026, segs=14, col=P.COL_BAR_DARK, spec=P.SPEC_METAL)
    # Bar shaft from fixed hinge along b_ray (length welded relative to bar -> fixed radius d_end = D + 0.38):
    d_end = D + 0.38
    p_start = piv_f
    p_end = piv_f + b_ray * d_end
    pm.cylinder(p_start, p_end, 0.015, 0.015, segs=18, col=P.COL_BAR, spec=P.SPEC_METAL)
    # Collar & plates welded on far end at fixed distances from piv_f (always > D + 0.16, outside fists):
    c_dist = D + 0.16
    pm.cylinder(piv_f + b_ray * (c_dist - 0.015), piv_f + b_ray * (c_dist + 0.015),
                0.032, 0.032, segs=18, col=P.COL_BAR_DARK, spec=P.SPEC_METAL)
    for off in (c_dist + 0.04, c_dist + 0.086):
        pc = piv_f + b_ray * off
        pm.cylinder(pc - b_ray * 0.022, pc + b_ray * 0.022, 0.19, 0.19, segs=28,
                    col=P.COL_PLATE, spec=P.SPEC_RUBBER)
    fit = np.array([piv_f + b_ray * (c_dist + 0.10), piv_f, gt])
    return U.frame(ps, pm, ["front_delts"], {"triceps": 0.4, "pectorals": 0.32}, fit=fit,
                   az=48, el=18, glow=0.85 + 0.25 * t)


def ex43_band_ext_rot(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=0.0, half_stance=0.16, spine_flex=1.0)
    f_h = C.horiz(fr)
    shm = C.sh_mid(ps)
    # Fixed resistance-band stand in front of lifter (anchor A at waist/rib height, 1.35m in front):
    A = np.array([0.0, float(shm[1]) - 0.38, float(shm[2]) + 1.35])
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        out_s = C.out_lat(ps, s)
        # Elbows tucked near sides pointing down, forearm rotates from forward-inward to outward:
        ua_dir = normalize(-UPW + out_s * 0.12 - f_h * 0.02)
        fa_dir = normalize(out_s * lerp(-0.24, 0.95, t) + f_h * lerp(0.97, 0.31, t))
        fa_front = normalize(UPW - np.dot(UPW, fa_dir) * fa_dir)
        ps.arm_fk(s, ua_dir=ua_dir, ua_front=normalize(f_h - np.dot(f_h, ua_dir) * ua_dir),
                  fa_dir=fa_dir, fa_front=fa_front, hand_dir=fa_dir, palm_dir=fa_front, grip=0.8, u_lean=2.0)
    pm = P.SceneMesh()
    # Fixed band post on floor at (0, z=A_z+0.06) with top loop at A:
    post_z = float(A[2]) + 0.06
    post_h = float(A[1]) + 0.06
    pm.cylinder((0.0, 0.03, post_z), (0.0, post_h, post_z), 0.024, 0.024, segs=14,
                col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 0.015, post_z), (0.20, 0.015, 0.22), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.sphere(A, 0.018, P.COL_BAND, spec=(0.2, 30.0))
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    C.band_tube(pm, A, gcL, col=P.COL_BAND, r=0.012)
    C.band_tube(pm, A, gcR, col=P.COL_BAND, r=0.012)
    for s in ("L", "R"):
        M.add_knuckle_handle(pm, ps.grip_center(s), ps.knuckle_axis(s), half_len=0.055, r=0.0115)
    return U.frame(ps, pm, ["rear_delts"], {"upper_back": 0.4, "side_delts": 0.3},
                   fit=np.array([gcL, gcR]), az=42, el=14, glow=0.8 + 0.25 * t)


def ex44_db_shrug(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=0.0, half_stance=0.15,
                               spine_flex=0.0, neck_flex=lerp(4.0, 14.0, t))
    for s in ("L", "R"):
        C.curl_fk(ps, s, elbow_flex=lerp(24.0, 2.0, t), shoulder_flex=lerp(8.0, 0.0, t),
                  shoulder_abd=lerp(12.0, 10.0, t), palm_mode="hammer", grip=0.85)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=1.0)
    return U.frame(ps, pm, ["traps"], {"forearms": 0.3, "upper_back": 0.25}, fit=fit,
                   az=42, el=10, glow=0.85 + 0.25 * t)


# ---------------------------------------------------------------------------
# Biceps & forearms 45..54
# ---------------------------------------------------------------------------

def ex45_bb_curl(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.16, spine_flex=1.0)
    ef = lerp(20.0, 120.0, t)
    for s in ("L", "R"):
        ps.arm_angles(s, shoulder_flex=lerp(4.0, 10.0, t), shoulder_abd=3.0,
                      elbow_flex=ef, grip=0.85)
    pm = P.SceneMesh()
    fit = C.draw_pair_barbell(pm, ps, collar_at=0.44, plate_r=0.175, plate_ext=0.20)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.28}, fit=fit,
                   az=44, el=12, glow=0.85 + 0.25 * t)


def ex46_ez_curl(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.16, spine_flex=1.0)
    ef = lerp(22.0, 118.0, t)
    for s in ("L", "R"):
        ps.arm_angles(s, shoulder_flex=lerp(5.0, 10.0, t), shoulder_abd=3.0,
                      elbow_flex=ef, grip=0.85)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    pm = P.SceneMesh()
    fit = U.ez_bar_at(pm, gL, gR, plates=True)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.3}, fit=fit,
                   az=44, el=12, glow=0.85 + 0.25 * t)


def ex47_alt_db_curl(rig, t):
    # t=0: Left curled up, Right down; t=1: Right curled up, Left down (smooth loop_u crossfade in render).
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.17, spine_flex=1.0)
    # Smooth S-curve crossfade with minimal dwell in middle:
    uL = 1.0 - float(t * t * (3.0 - 2.0 * t))
    uR = float(t * t * (3.0 - 2.0 * t))
    C.curl_fk(ps, "L", elbow_flex=lerp(20.0, 122.0, uL), shoulder_flex=lerp(2.0, 14.0, uL),
              shoulder_abd=9.0, palm_mode="supinated", grip=0.8)
    C.curl_fk(ps, "R", elbow_flex=lerp(20.0, 122.0, uR), shoulder_flex=lerp(2.0, 14.0, uR),
              shoulder_abd=9.0, palm_mode="supinated", grip=0.8)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=0.95)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.25}, fit=fit,
                   az=36, el=12, glow=0.85 + 0.25 * max(uL, uR))


def ex48_incline_db_curl(rig, t):
    # Fixed 40-deg incline bench; torso & legs fixed over t (press_pose ignores t internally!).
    ps, H, Pn, pad_pt = press_pose(rig, 40.0, 0.0, pad_pt=[0, 0.46, 0], spine_flex=2.0)
    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    for s in ("L", "R"):
        out = C.out_lat(ps, s)
        sh_s = sh_pos(ps, s)
        # Bottom: hands hang down beside outer backrest (laterally outside pad half-width 0.155m).
        # Top: hands curl up-forward in front of shoulders (chest normal Pn points UP and toward -Z).
        # Bottom: lateral position +-0.35 at bottom (outside pad half-width 0.155), curling up at top:
        gt_bot = np.array([(0.35 if sh_s[0] > 0 else -0.35), float(sh_s[1] - 0.34), float(sh_s[2] - 0.04)])
        # Top position in front of chest (along +Pn out of chest by ~0.30 from shoulder):
        gt_top = sh_s + Pn * 0.30 + C.horiz(np.array([sh_s[0], 0, 0])) * 0.10 - H * 0.04
        gt = lerp(gt_bot, gt_top, t)
        pn = normalize(Pn * 0.65 - out * 0.4)
        hd = normalize(gt - sh_s)
        pole = normalize(out * 0.5 - Pn * 0.5)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, pole=pole, grip=0.82)
    fit = C.draw_dbs_at(ps, pm, scale=0.95)
    return U.frame(ps, pm, ["biceps"], {"front_delts": 0.15}, fit=fit,
                   az=-52, el=20, glow=0.85 + 0.25 * t)


def ex49_hammer_curl(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.16, spine_flex=1.0)
    ef = lerp(16.0, 120.0, t)
    for s in ("L", "R"):
        C.curl_fk(ps, s, elbow_flex=ef, shoulder_flex=lerp(4.0, 10.0, t),
                  shoulder_abd=9.0, palm_mode="hammer", grip=0.8)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=0.95)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.5}, fit=fit,
                   az=42, el=12, glow=0.85 + 0.25 * t)


def ex50_crossbody_hammer(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=4.0, half_stance=0.17, spine_flex=2.0)
    shm = C.sh_mid(ps)
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        out = C.out_lat(ps, s)
        # Forearm crosses inward toward front of waist (hand stops on its side of midline at lat ~0.13 -> 26cm apart):
        lat_dir_s = out  # points outward on side s
        gt_bot = sh_s + lat_dir_s * 0.07 - UPW * 0.43 + fr * 0.12
        gt_top = shm + lat_dir_s * 0.13 - UPW * 0.13 + fr * 0.35
        gt = lerp(gt_bot, gt_top, t)
        pn = normalize(UPW * 0.75 - lat_dir_s * 0.35)  # palm faces up-inward
        hd = normalize(C.linv(-UPW * 0.9, lat_dir_s * (-0.45) + fr * 0.85 + UPW * 0.2, t))
        pole = C.linv(out * 0.4 - UPW * 0.7 - fr * 0.3, out * 0.85 - UPW * 0.35, t)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, pole=pole, grip=0.8)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=0.92)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.5}, fit=fit,
                   az=36, el=12, glow=0.85 + 0.25 * t)


def ex51_preacher_curl(rig, t):
    pm = P.SceneMesh()
    seat_top = np.array([0.0, 0.48, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=16.0, spine_flex=6.0, neck_flex=4.0)
    M.add_stool(pm, seat_top, seat_w=0.34, seat_d=0.32)
    C.seated_legs(ps, seat_top, F, fwd_foot=0.33, half_stance=0.17, knee_out=0.18)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    # Fixed humerus direction (shoulder -> elbow forward & down onto pad):
    ua_dir = normalize(F * 0.74 - UPW * 0.67)
    # Compute reference elbows once from fixed humerus to position fixed pad:
    el_ref_L = shL + ua_dir * rig.L_uarm
    el_ref_R = shR + ua_dir * rig.L_uarm
    hm_ref = 0.5 * (0.5 * (shL + el_ref_L) + 0.5 * (shR + el_ref_R))
    pad_n = normalize(UPW - np.dot(UPW, ua_dir) * ua_dir)  # perpendicular to humerus, pointing UP
    pad_c = hm_ref - pad_n * 0.075
    M.add_box_rot(pm, pad_c, (0.21, 0.035, 0.125), axis_z=ua_dir, normal_y=pad_n,
                  col=P.COL_PAD, spec=P.SPEC_PAD)
    # Fixed base frame legs from pad down to floor (independent of t):
    for off in (-0.10, 0.08):
        fp = pad_c + ua_dir * off - pad_n * 0.04
        hh = max(0.08, float(fp[1]) - 0.02)
        pm.box((float(fp[0]), 0.02 + hh * 0.5, float(fp[2])), (0.035, hh * 0.5, 0.03), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Forearms rotate around elbow in sagittal plane (both arms symmetric):
    fa0 = normalize(F * 0.22 - UPW * 0.975)
    fa1 = normalize(F * 0.30 + UPW * 0.95)
    fa_dir = C.linv(fa0, fa1, t)
    fa_front = normalize(UPW - np.dot(UPW, fa_dir) * fa_dir)
    ua_front = normalize(F - np.dot(F, ua_dir) * ua_dir)
    for s in ("L", "R"):
        ps.arm_fk(s, ua_dir=ua_dir, ua_front=ua_front, fa_dir=fa_dir, fa_front=fa_front,
                  hand_dir=fa_dir, palm_dir=fa_front, grip=0.85, u_lean=2.0)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    fit = U.ez_bar_at(pm, gL, gR, plates=True)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.25}, fit=fit,
                   az=48, el=16, glow=0.85 + 0.25 * t)


def ex52_cable_biceps_curl(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=3.0, half_stance=0.16,
                               cxz=(0, -0.04), spine_flex=2.0)
    for s in ("L", "R"):
        ps.arm_angles(s, shoulder_flex=lerp(8.0, 12.0, t), shoulder_abd=4.0,
                      elbow_flex=lerp(24.0, 116.0, t), grip=0.85)
    pm = P.SceneMesh()
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    c_bar, ax_b, hl, _ = C.straight_bar(pm, gL, gR, half=0.32, r=0.014)
    # Fixed low pulley in front of lifter & fixed cable column behind pulley (z fixed):
    pw = np.array([0.0, 0.36, 1.02])
    U.cable_station_fixed(pm, col_xz=(0.0, 1.30), pulley_pt=pw, cable_ends=[c_bar], stack_dir=(0, 0, 1))
    fit = np.array([gL, gR, c_bar + ax_b * hl])
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.25}, fit=fit,
                   az=48, el=14, glow=0.85 + 0.25 * t)


def ex53_concentration_curl(rig, t):
    pm = P.SceneMesh()
    seat_top = np.array([0.0, 0.44, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=30.0, spine_flex=14.0, neck_flex=6.0)
    M.add_stool(pm, seat_top, seat_w=0.34, seat_d=0.32)
    C.seated_legs(ps, seat_top, F, fwd_foot=0.42, half_stance=0.23, knee_out=0.22)
    # Legs fixed over t -> thigh landmarks fixed over t:
    hipL = ps.pb.pos("thigh.L")
    kneeL = ps.pb.pos("shin.L")
    shL = sh_pos(ps, "L")
    # Upper arm of L reaches down & slightly inward toward inner left thigh (fixed ua_dir over t):
    th_target_L = 0.55 * hipL + 0.45 * kneeL
    outL = C.out_lat(ps, "L")
    inner_top_L = th_target_L - outL * 0.035 + UPW * 0.035
    ua_dir_L = normalize(inner_top_L - shL)
    # Forearm curls from hanging down beside inner shin/thigh up toward chest/shoulder:
    fa0 = normalize(-UPW * 0.92 - outL * 0.10 + F * 0.38)
    fa1 = normalize(UPW * 0.30 + F * 0.92 - outL * 0.12)
    fa_dir = C.linv(fa0, fa1, t)
    pn_palm = normalize(UPW * 0.35 + outL * (-0.65) + F * 0.4)  # palm faces inward toward midline
    ps.arm_fk("L", ua_dir=ua_dir_L, ua_front=normalize(F - np.dot(F, ua_dir_L) * ua_dir_L),
              fa_dir=fa_dir, fa_front=normalize(pn_palm), hand_dir=fa_dir, palm_dir=pn_palm, grip=0.85)
    # Other arm (R) resting hand on right thigh (fixed target on fixed right thigh):
    kneeR = ps.pb.pos("shin.R")
    thighR_pt = 0.45 * ps.pb.pos("thigh.R") + 0.55 * kneeR + UPW * 0.055
    C.arm_to(ps, "R", thighR_pt, pn=-UPW, hd_hint=F, pole=C.out_lat(ps, "R") * 0.6 - UPW * 0.6, grip=0.5)
    pm_fit = draw_db(pm, ps, "L", scale=1.0)
    return U.frame(ps, pm, ["biceps"], {"forearms": 0.25},
                   fit=np.array([ps.grip_center("L"), thighR_pt]), az=40, el=22,
                   glow=0.85 + 0.25 * t)


def ex54_wrist_curl(rig, t):
    pm = P.SceneMesh()
    seat_top = np.array([0.0, 0.45, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=22.0, spine_flex=10.0, neck_flex=6.0)
    M.add_stool(pm, seat_top, seat_w=0.36, seat_d=0.34)
    C.seated_legs(ps, seat_top, F, fwd_foot=0.40, half_stance=0.19, knee_out=0.16)
    # Fixed legs -> fixed thigh landmarks & fixed forearm pose over t; ONLY wrist/hand rotates!
    ang = math.radians(lerp(-40.0, 52.0, t))
    for s in ("L", "R"):
        hip_s = ps.pb.pos(f"thigh.{s}")
        knee_s = ps.pb.pos(f"shin.{s}")
        sh_s = sh_pos(ps, s)
        out_s = C.out_lat(ps, s)
        mid_thigh = 0.52 * hip_s + 0.48 * knee_s
        # Aim upper arm down-forward along thigh outer surface so elbow lands near mid-thigh:
        el_hint = mid_thigh + out_s * 0.035 + UPW * 0.04
        ua_dir = normalize(el_hint - sh_s)
        ua_front = normalize(UPW - np.dot(UPW, ua_dir) * ua_dir)
        # First pose arm to know forearm direction along thigh toward knee:
        ps.arm_fk(s, ua_dir=ua_dir, ua_front=ua_front, grip=0.85)
        el_now = ps.pb.pos(f"forearm.{s}")
        fa_dir = normalize(knee_s - el_now + UPW * 0.03 + F * 0.05)
        fa_front = normalize(UPW - np.dot(UPW, fa_dir) * fa_dir)
        hd_t = fa_dir * math.cos(ang) + fa_front * math.sin(ang)
        pn_t = fa_front * math.cos(ang) - fa_dir * math.sin(ang)
        ps.arm_fk(s, ua_dir=ua_dir, ua_front=ua_front, fa_dir=fa_dir, fa_front=fa_front,
                  hand_dir=hd_t, palm_dir=pn_t, grip=0.85)
    fit = C.draw_dbs_at(ps, pm, scale=0.85)
    return U.frame(ps, pm, ["forearms"], {"biceps": 0.15}, fit=fit,
                   az=48, el=26, glow=0.85 + 0.25 * t)


# ---------------------------------------------------------------------------
# Triceps 55..63
# ---------------------------------------------------------------------------

def ex55_rope_pushdown(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, -0.02], lean=6.0, half_stance=0.16, spine_flex=2.0)
    shm = C.sh_mid(ps)
    pw = np.array([0.0, 1.94, 0.85])
    f_h = C.horiz(fr)
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        out = C.out_lat(ps, s)
        gt_bot = sh_s - out * 0.11 - UPW * 0.22 + f_h * 0.33
        gt_top = sh_s + out * 0.06 - UPW * 0.43 + f_h * 0.16
        gt = lerp(gt_bot, gt_top, t)
        pn = normalize(-f_h * 0.6 - UPW * 0.4)
        hd = normalize(gt - sh_s)
        pole = normalize(out * 0.2 - UPW * 0.4 - f_h * 0.85)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, pole=pole, grip=0.85)
    pm = P.SceneMesh()
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    U.cable_station_fixed(pm, col_xz=(0.0, 1.16), pulley_pt=pw, cable_ends=[gcL, gcR],
                          stack_dir=(0, 0, 1))
    for s in ("L", "R"):
        M.add_knuckle_handle(pm, ps.grip_center(s), ps.knuckle_axis(s), half_len=0.05, r=0.0125,
                            col=(0.12, 0.14, 0.17))
    return U.frame(ps, pm, ["triceps"], {"forearms": 0.2}, fit=np.array([gcL, gcR]),
                   az=48, el=14, glow=0.85 + 0.25 * t)


def ex56_bar_pushdown(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, -0.02], lean=6.0, half_stance=0.16, spine_flex=2.0)
    shm = C.sh_mid(ps)
    f_h = C.horiz(fr)
    lat = C.latL(ps)
    bc_bot = shm - UPW * 0.22 + f_h * 0.33
    bc_top = shm - UPW * 0.44 + f_h * 0.15
    bc = lerp(bc_bot, bc_top, t)
    pn = normalize(-UPW * 0.65 - f_h * 0.75)
    hd = normalize(-UPW * 0.3 + f_h * 0.6)

    def pole_fn(s, gt):
        return normalize(C.out_lat(ps, s) * 0.2 - UPW * 0.45 - f_h * 0.8)

    C.pair_bar(ps, bc, lat, 0.21, pn=pn, hd=hd, pole_fn=pole_fn, grip=0.85)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    pm = P.SceneMesh()
    c_b, ax_b, hl_b, ends = C.straight_bar(pm, gL, gR, half=0.35, r=0.014)
    pw = np.array([0.0, 1.94, 0.85])
    U.cable_station_fixed(pm, col_xz=(0.0, 1.16), pulley_pt=pw, cable_ends=[c_b], stack_dir=(0, 0, 1))
    fit = np.array([c_b - ax_b * hl_b, c_b + ax_b * hl_b])
    return U.frame(ps, pm, ["triceps"], {"forearms": 0.2}, fit=fit,
                   az=48, el=14, glow=0.85 + 0.25 * t)


def ex57_overhead_cable_ext(rig, t):
    # Lifter faces +Z with back toward fixed overhead cable column behind (-Z); hands extend overhead
    # staying laterally outside skull (|x|>=0.20) so cables from high rear pulley clear head completely.
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0.04], lean=4.0, half_stance=0.16, spine_flex=2.0)
    pw = np.array([0.0, 2.18, -1.05])
    for s in ("L", "R"):
        out = C.out_lat(ps, s)
        sh_s = sh_pos(ps, s)
        gt_flex = sh_s + out * 0.04 + UPW * 0.29 + fr * 0.12
        gt_ext = sh_s + out * 0.01 + UPW * 0.45 + fr * 0.06
        gt = lerp(gt_flex, gt_ext, t)
        pn = UPW
        hd = normalize(gt - sh_s)
        pole = normalize(out * 0.4 + UPW * 0.8 + fr * 0.25)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, pole=pole, grip=0.85)
    pm = P.SceneMesh()
    U.rope_ends_with_cables(pm, pw, ps, sides=("L", "R"), half=0.05)
    # Fixed tall column behind lifter at (0, z=-1.38), stack further back:
    col_xz = (0.0, -1.38)
    U.cable_station_fixed(pm, col_xz=col_xz, pulley_pt=pw, cable_ends=[],
                          stack_dir=(0, 0, -1))
    # Connect fixed column boom to fixed pw along fixed line: cable_station already draws boom from (0, py, gz) to pw!
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    return U.frame(ps, pm, ["triceps"], {"front_delts": 0.15}, fit=np.array([gcL, gcR]),
                   az=64, el=14, glow=0.85 + 0.25 * t)


def ex58_skullcrusher(rig, t):
    ps, H, Pn, pad_pt = press_pose(rig, 0.0, t, pad_pt=[0, 0.46, 0], spine_flex=-3.0)
    for s in ("L", "R"):
        ps.arm_angles(s, shoulder_flex=lerp(86.0, 92.0, t), shoulder_abd=4.0,
                      elbow_flex=lerp(98.0, 6.0, t), grip=0.85)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    fit = U.ez_bar_at(pm, gL, gR, plates=True)
    return U.frame(ps, pm, ["triceps"], {}, fit=fit,
                   az=42, el=28, glow=0.85 + 0.25 * t)


def ex59_overhead_db_ext(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=2.0, half_stance=0.16, spine_flex=2.0, neck_flex=-4.0)
    shm = C.sh_mid(ps)
    bL = C.latL(ps)  # unit from R shoulder to L shoulder (hands separated along this lateral bar axis)
    # Targets for the two hands lie ON the same horizontal bar line separated by ~0.13m:
    gt_c_bot = shm + UPW * 0.25 + C.horiz(fr) * 0.25
    gt_c_top = shm + UPW * 0.43 + C.horiz(fr) * 0.06
    gt_c = lerp(gt_c_bot, gt_c_top, t)
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        out = C.out_lat(ps, s)
        sign_b = 1.0 if np.dot(bL, out) >= 0 else -1.0
        gt = gt_c + bL * (sign_b * 0.065)
        C.arm_to(ps, s, gt, pn=UPW, hd_hint=UPW, b_ax=bL,
                 pole=normalize(out * 0.45 + UPW * 0.75), grip=0.85, wrist_max=0.49)
    pm = P.SceneMesh()
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    fit = U.two_hand_db(pm, gL, gR)
    return U.frame(ps, pm, ["triceps"], {"front_delts": 0.15}, fit=fit,
                   az=56, el=14, glow=0.85 + 0.25 * t)


def ex60_db_kickback(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.90, -0.08], lean=50.0, fwd=(0, 0, 1),
                               half_stance=0.17, fwd_L=0.06, fwd_R=-0.06, cxz=(0, -0.06),
                               knee_out=0.2, spine_flex=6.0, neck_flex=10.0)
    f_h = C.horiz(ps.front_dir, (0, 0, 1))
    # Upper arm held parallel to torso back pointing backward (-f_h) & slightly down:
    ua_dir = normalize(f_h * (-0.96) - UPW * 0.28)
    fa0 = normalize(-UPW - np.dot(-UPW, ua_dir) * ua_dir)  # perp to humerus pointing down (elbow ~90deg)
    fa1 = normalize(ua_dir * 0.98 + UPW * 0.08)            # extended straight back behind body
    fa_dir = C.linv(fa0, fa1, t)
    pn = normalize(UPW - np.dot(UPW, fa_dir) * fa_dir)     # palms facing up
    for s in ("L", "R"):
        ua_front = normalize(f_h - np.dot(f_h, ua_dir) * ua_dir)
        ps.arm_fk(s, ua_dir=ua_dir, ua_front=ua_front, fa_dir=fa_dir, fa_front=pn,
                  hand_dir=fa_dir, palm_dir=pn, grip=0.85, u_lean=2.0)
    pm = P.SceneMesh()
    fit = C.draw_dbs_at(ps, pm, scale=0.9)
    return U.frame(ps, pm, ["triceps"], {"rear_delts": 0.12},
                   fit=fit, az=-76, el=18, glow=0.85 + 0.25 * t)


def ex61_triceps_dip(rig, t):
    # Parallel bars along Z at x = +-0.28, bar_y = 1.26 (P.add_dip_station).
    bar_y = 1.26
    bar_half_sp = 0.28
    gt_z = 0.08  # hands FIXED in world on bars at z=0.08 for all t (never sliding along bars!)
    # Upright-ish body (triceps emphasis); t=0 bottom, t=1 lockout:
    sh_y = lerp(bar_y + 0.15, bar_y + 0.44, t)
    sh_z = lerp(0.03, 0.05, t)
    up_b = normalize(np.array([0.0, 0.985, -0.17]))
    fr_b = normalize(np.array([0.0, 0.17, 0.985]))
    ps = Pose(rig)
    sh_target = np.array([0.0, sh_y, sh_z])
    for _ in range(2):
        sh_torso(ps, sh_target, up_b, fr_b, spine_flex=0.0, neck_flex=5.0, head_flex=3.0)
        for s in ("L", "R"):
            ps.leg_fk(s, hip_flex=18.0, hip_abd=3.0, knee_flex=95.0,
                      toe_dir=np.array([0.0, -0.72, -0.68]), sole_dir=np.array([0.0, -0.68, 0.72]))
        fy = min_foot_y(ps)
        if fy < 0.24:
            sh_target = sh_target + np.array([0.0, 0.24 - fy, 0.0])
    sh_torso(ps, sh_target, up_b, fr_b, spine_flex=0.0, neck_flex=5.0, head_flex=3.0)
    for s in ("L", "R"):
        ps.leg_fk(s, hip_flex=18.0, hip_abd=3.0, knee_flex=95.0,
                  toe_dir=np.array([0.0, -0.72, -0.68]), sole_dir=np.array([0.0, -0.68, 0.72]))
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        sgn_x = 1.0 if sh_s[0] >= 0 else -1.0
        gt = np.array([sgn_x * bar_half_sp, bar_y + 0.030, gt_z])
        pn = normalize(np.array([-sgn_x * 0.85, -0.35, 0.0]))  # palms inward wrapping parallel bars
        hd, pd = ps.grip_dirs_for_bar(np.array([0, 0, 1.0]), palm_normal=pn, hand_hint=np.array([0, 1.0, 0]))
        C.arm_to(ps, s, gt, pn=pd, hd_hint=hd, b_ax=np.array([0, 0, 1.0]),
                 pole=normalize(np.array([sgn_x * 0.30, -0.35, -0.90])), grip=0.85, wrist_max=0.495)
    pm = P.SceneMesh()
    P.add_dip_station(pm, (0.0, 0.0, 0.0), bar_y, half_spacing=bar_half_sp, length=1.25)
    fit = np.array([ps.grip_center("L"), ps.grip_center("R")])
    return U.frame(ps, pm, ["triceps"], {"pectorals": 0.28, "front_delts": 0.25}, fit=fit,
                   az=60, el=12, glow=0.85 + 0.25 * t)


def ex62_close_bench(rig, t):
    pad_pt = np.array([0.0, 0.46, 0.0])
    ps, H, Pn, pad_pt = press_pose(rig, 0.0, t, pad_pt=pad_pt, spine_flex=-3.0)
    c_pt, p95 = chest_surface_ref(ps, pad_pt, Pn, H)
    shm = C.sh_mid(ps)
    s_sh = float(np.dot(shm - pad_pt, H))
    h_sh = float(np.dot(shm - pad_pt, Pn))
    s_bot = s_sh - 0.02
    bot_c = pad_pt + H * s_bot + Pn * (p95 + 0.026)
    top_c = pad_pt + H * s_sh + Pn * (h_sh + 0.48)
    bar_c = lerp(bot_c, top_c, t)
    b_lat = normalize(np.array([1.0, 0.0, 0.0]))
    if np.dot(b_lat, sh_pos(ps, "L") - sh_pos(ps, "R")) < 0:
        b_lat = -b_lat
    C.pair_bar(ps, bar_c, b_lat, 0.17, pn=normalize(Pn), hd=normalize(-0.8 * H + 0.5 * Pn),
               pole_fn=lambda s, gt: normalize(C.out_lat(ps, s) * 0.38 - Pn * 0.6 - H * 0.1),
               grip=0.85, wrist_max=0.49)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    fit = C.draw_pair_barbell(pm, ps, collar_at=0.40, plate_r=0.19, plate_ext=0.20)
    return U.frame(ps, pm, ["triceps"], {"pectorals": 0.5, "front_delts": 0.35}, fit=fit,
                   az=38, el=30, glow=0.85 + 0.25 * t)


def ex63_single_cable_pushdown(rig, t):
    ps, up, fr, fh = U.stand_f(rig, pel=[0, 0.935, 0], lean=4.0, half_stance=0.15, spine_flex=2.0)
    f_h = C.horiz(fr)
    s = "L"
    out_L = C.out_lat(ps, s)  # outward lateral on L side
    shL = sh_pos(ps, s)
    gt_bot = shL - out_L * 0.03 - UPW * 0.20 + f_h * 0.28
    gt_top = shL + out_L * 0.04 - UPW * 0.43 + f_h * 0.12
    gt = lerp(gt_bot, gt_top, t)
    C.arm_to(ps, s, gt, pn=normalize(-f_h * 0.6 + UPW * 0.2), hd_hint=normalize(gt - shL),
             pole=normalize(-UPW * 0.3 - f_h * 0.8), grip=0.85)
    U.relaxed_arm_fk(ps, "R", side_flex=14.0, shoulder_flex=0.0, elbow_flex=20.0)
    pw = shL + out_L * 0.62 + UPW * 0.55 + f_h * 0.12  # FIXED (shL & out_L fixed over t since torso fixed!)
    pw = np.array([float(pw[0]), 1.96, float(pw[2])])
    col_pos = pw + out_L * 0.32
    col_xz = (float(col_pos[0]), float(col_pos[2]))
    pm = P.SceneMesh()
    gcL = ps.grip_center(s)
    U.cable_station_fixed(pm, col_xz=col_xz, pulley_pt=pw, cable_ends=[gcL],
                          stack_dir=tuple(out_L))
    M.add_knuckle_handle(pm, gcL, ps.knuckle_axis(s), half_len=0.065, r=0.0125)
    return U.frame(ps, pm, ["triceps"], {}, fit=np.array([gcL]), az=30, el=14,
                   glow=0.85 + 0.25 * t)


FAM2 = {
    31: ex31_bb_ohp,
    32: ex32_seated_db_press,
    33: ex33_arnold_press,
    34: ex34_db_lat_raise,
    35: ex35_cable_lat_raise,
    36: ex36_machine_lat_raise,
    37: ex37_db_front_raise,
    38: ex38_plate_front_raise,
    39: ex39_db_reverse_fly,
    40: ex40_reverse_pec_deck,
    41: ex41_cable_face_pull,
    42: ex42_landmine_press,
    43: ex43_band_ext_rot,
    44: ex44_db_shrug,
    45: ex45_bb_curl,
    46: ex46_ez_curl,
    47: ex47_alt_db_curl,
    48: ex48_incline_db_curl,
    49: ex49_hammer_curl,
    50: ex50_crossbody_hammer,
    51: ex51_preacher_curl,
    52: ex52_cable_biceps_curl,
    53: ex53_concentration_curl,
    54: ex54_wrist_curl,
    55: ex55_rope_pushdown,
    56: ex56_bar_pushdown,
    57: ex57_overhead_cable_ext,
    58: ex58_skullcrusher,
    59: ex59_overhead_db_ext,
    60: ex60_db_kickback,
    61: ex61_triceps_dip,
    62: ex62_close_bench,
    63: ex63_single_cable_pushdown,
}
