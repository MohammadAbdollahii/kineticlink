"""Chest (0..15) and Back (16..30) 3D exercise loop recipes.
Each function fn(rig, t) with t in [0, 1] returns a FrameData."""
from __future__ import annotations

import numpy as np
from engine import Rig, normalize
from poses import Pose, rot_axis, lerp
import props as P
import common3d as C
import machines as M
from poseutil import base_torso, seat_on_pad, torso_on_pad
from scene_kit import (
    UPW, VOLT, FrameData, sh_pos, arm_lat_out, press_lat_vec, press_pose, draw_press_bench,
    chest_surface_ref, chest_front_dist, draw_chair_fit, draw_bb, bb_at_axis, draw_db, draw_dbs_pair,
    grip_on_line, base_stand, legs_floor, sh_torso, add_mat_thin, ground_shadows, volt_arrow,
    add_flat_pad, side_out_v, torso_lean_vecs, bb_hand_pose, min_foot_y,
)


# ---------------------------------------------------------------------------
# Helpers specific to chest/back
# ---------------------------------------------------------------------------

def _bench_bb(rig: Rig, t: float, incline=0.0, grip_half=0.36, smith=False, close=False):
    pad_pt = np.array([0.0, 0.56 if incline < -1 else (0.48 if incline > 10 else 0.46), 0.0])
    ps, H, Pn, pad_pt = press_pose(rig, incline, t, pad_pt=pad_pt, spine_flex=-3.0 if incline >= 0 else -2.0)
    c_pt, p95 = chest_surface_ref(ps, pad_pt, Pn, H)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    lat_mid = np.array([shm[0], 0.0, shm[2]])
    # Position along bench (s from pad_pt along H) and height above pad plane (h along Pn from pad_pt):
    s_sh = float(np.dot(shm - pad_pt, H))
    h_sh = float(np.dot(shm - pad_pt, Pn))
    s_bot = s_sh - (0.04 if close else (0.07 if incline <= 1 else 0.05))
    h_bot = p95 + (0.024 if not close else 0.026)
    h_top = h_sh + 0.49
    s_top = s_sh + (0.02 if close else 0.0)
    bot_c = pad_pt + H * s_bot + Pn * h_bot
    top_c = pad_pt + H * s_top + Pn * h_top
    if smith:
        # Smith bar travels along fixed vertical track above chest touch point:
        bot_c = np.array([0.0, bot_c[1], bot_c[2]])
        top_c = np.array([0.0, top_c[1], bot_c[2]])
    bar_c = lerp(bot_c, top_c, t)
    b_lat = normalize(np.cross(H, Pn))  # lateral axis along bench (perpendicular to H and Pn)
    lat_use = b_lat if abs(b_lat[1]) < 0.5 else normalize(np.array([-H[2], 0.0, H[0]]))
    # Robust horizontal bar axis perpendicular to H:
    b_lat = normalize(np.array([1.0, 0.0, 0.0]) - np.dot(np.array([1.0, 0.0, 0.0]), H) * H)
    # Orient b_lat to character's left (parallel to shL-shR):
    if np.dot(b_lat, shL - shR) < 0:
        b_lat = -b_lat

    def palm_fn(s, gt):
        # Palms face up out of pad toward bar (+Pn) for overhand barbell press
        return normalize(Pn)

    def hand_fn(s, gt):
        # Wrist slightly below & toward head along bench; knuckles wrap over bar toward feet (verified P3 look)
        frac = t
        return normalize(-(0.86 - 0.30 * frac) * H + (0.52 + 0.30 * frac) * Pn)

    def pole_fn(s, gt):
        out = press_lat_vec(ps, s, H, Pn)
        return normalize(out * (0.40 if close else 0.85) - Pn * (0.65 if close else 0.52) - H * 0.15)

    gL, gR = bb_hand_pose(ps, bar_c, b_lat, grip_half=grip_half, palm_n=palm_fn, hand_h=hand_fn, pole_fn=pole_fn)[:2]

    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    if incline < -1.0:
        # Decline foot support rollers under ankles with steel frame to floor
        lat_f = normalize(np.array([1.0, 0.0, 0.0]))
        ank_pts = [ps.pb.pos("foot.L"), ps.pb.pos("foot.R")]
        for ap in ank_pts:
            rc = ap - Pn * 0.065
            pm.cylinder(rc - lat_f * 0.13, rc + lat_f * 0.13, 0.045, 0.045, segs=18, col=P.COL_PAD, spec=P.SPEC_PAD)
            pm.cylinder(rc - lat_f * 0.11, np.array([rc[0] - lat_f[0]*0.11, 0.03, rc[2]]), 0.018, 0.018, segs=10, col=P.COL_FRAME)
            pm.cylinder(rc + lat_f * 0.11, np.array([rc[0] + lat_f[0]*0.11, 0.03, rc[2]]), 0.018, 0.018, segs=10, col=P.COL_FRAME)
        # Crossbar frame connecting feet rollers
        cL, cR = ank_pts[0] - Pn * 0.08, ank_pts[1] - Pn * 0.08
        pm.cylinder(cL, cR, 0.02, 0.02, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)

    fit_extra = []
    if smith:
        P.add_barbell(pm, bar_c, axis=b_lat, half_len=1.12, plate_r=0.21, plate_t=0.044,
                      plate_offsets=(0.68, 0.73), collar_at=0.61)
        M.add_smith_machine(pm, np.array([bar_c[0], bar_c[1], bar_c[2]]), b_lat)
        fit_extra = [bar_c + b_lat * 0.95, bar_c - b_lat * 0.95]
    else:
        pr = 0.21 if not close else 0.20
        col_at = max(0.58, grip_half + 0.09)
        hL_e, hR_e = bb_at_axis(pm, bar_c, b_lat, half_len=1.08, plate_r=pr, collar_at=col_at)
        # Drawn bar should go through actual grip centers (in case IK moved slightly):
        # bb_at_axis draws at bar_c; since grip_on_line aimed at bar_c +- b_lat*grip_half, they align.
        fit_extra = [bar_c + b_lat * 0.95, bar_c - b_lat * 0.95]

    # Motion arrow next to bar showing vertical push trajectory (offset toward lifter's head side slightly):
    if incline > -1:
        arr_off = np.array([0.0, 0.0, 0.0]) + normalize(shL - shR) * 0.50
        volt_arrow(pm, bot_c + arr_off, top_c + arr_off, strength=0.5)

    prim = ["triceps"] if close else ["pectorals"]
    sec = {"pectorals": 0.55, "front_delts": 0.35} if close else {"triceps": 0.45, "front_delts": 0.40}
    return FrameData(ps, pm, prim, sec, fit_pts=np.array(fit_extra), cam_az=48 if not smith else 55,
                     cam_el=28, glow=0.8 + 0.28 * t)


def _bench_db(rig, t: float, incline=0.0):
    import common3d as C
    pad_pt = np.array([0.0, 0.48 if incline > 10 else 0.46, 0.0])
    ps, H, Pn, pad_pt = press_pose(rig, incline, t, pad_pt=pad_pt, spine_flex=-3.0)
    c_pt, p95 = chest_surface_ref(ps, pad_pt, Pn, H)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    s_sh = float(np.dot(shm - pad_pt, H))
    h_sh = float(np.dot(shm - pad_pt, Pn))
    lvec = normalize(np.array([shL[0] - shR[0], 0.0, shL[2] - shR[2]], dtype=np.float64))

    for s in ("L", "R"):
        out = press_lat_vec(ps, s, H, Pn)  # unit lateral outward for side s
        # Outward from midline (out*0.33 measured relative to chest center laterally, not shp!)
        lat_mid = pad_pt + H * s_sh  # point on pad plane directly under shoulder mid
        bot = pad_pt + H * (s_sh - 0.10) + Pn * (p95 + 0.075) + out * 0.33
        top = pad_pt + H * (s_sh + 0.01) + Pn * (h_sh + 0.46) + out * 0.225
        gt = lerp(bot, top, t)
        hd = normalize(lerp(-0.80 * H + 0.58 * Pn, -0.48 * H + 0.88 * Pn, t))
        pn = normalize(Pn * 0.92 - H * 0.38)
        ep = normalize(out * 0.80 - Pn * 0.52 - H * 0.18)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd, b_ax=None, pole=ep, grip=0.80, wrist_max=0.49)

    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    pts_db = draw_dbs_pair(pm, ps, scale=1.0)
    return FrameData(ps, pm, ["pectorals"], {"triceps": 0.4, "front_delts": 0.4},
                     fit_pts=pts_db, cam_az=42, cam_el=28, glow=0.85 + 0.25 * t)


def ex0(rig, t):
    return _bench_bb(rig, t, incline=0.0)


def ex1(rig, t):
    return _bench_db(rig, t, incline=0.0)


def ex2(rig, t):
    return _bench_bb(rig, t, incline=30.0)


def ex3(rig, t):
    return _bench_db(rig, t, incline=30.0)


def ex4(rig, t):
    return _bench_bb(rig, t, incline=-15.0)


def ex5_machine_chest_press(rig, t):
    ps = Pose(rig)
    F = np.array([0.0, 0.0, 1.0])
    seat_y = 0.47
    seat_on_pad(ps, [0, seat_y, 0], F, lean_deg=-6.0, neck_flex=5.0)
    shL0, shR0 = sh_pos(ps, "L"), sh_pos(ps, "R")
    legs_floor(ps, half_stance=0.16, fwd_L=0.36, fwd_R=0.36, fwd_hint=F)
    c_pt, d_fr = chest_front_dist(ps)
    shm = 0.5 * (sh_pos(ps, "L") + sh_pos(ps, "R"))
    # Handle start beside lower chest, press forward along F:
    mid_push_low = np.array([0.0, shm[1] - 0.08, 0.0]) + F * (d_fr + 0.02)
    push_dist = 0.36
    lat_l = latL_v(ps)
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        gt = mid_push_low + lat_l * (sgn * 0.27) + F * (push_dist * t)
        # Vertical/angled handle grip: knuckles along UPW-ish, palm pushes along F
        hd = normalize(UPW * 0.9 - F * 0.2)
        pn = normalize(F)
        out = lat_l * sgn
        ep = normalize(out * 0.75 - UPW * 0.55)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pn, elbow_pole=ep, grip=1.0)

    pm = P.SceneMesh()
    draw_chair_fit(pm, ps, seat_y=seat_y, F=F, seat_w=0.38, seat_d=0.38, back_h=0.74)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    for s in ("L", "R"):
        gc = ps.grip_center(s)
        ka = ps.knuckle_axis(s)
        M.add_knuckle_handle(pm, gc, ka, half_len=0.075, r=0.016)
        # Lever arm from handle out toward side pivot tower behind chair sides
        sgn = 1.0 if s == "L" else -1.0
        piv = np.array([sgn * 0.48, shm[1] - 0.10, -0.36])
        outer = gc + normalize(gc - np.array([0.0, gc[1], gc[2]])) * 0.11
        pm.cylinder(piv, outer, 0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Rear machine frame & weight stack:
    for sgn in (-1.0, 1.0):
        pm.box((sgn * 0.48, 0.72, -0.38), (0.03, 0.72, 0.03), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sgn * 0.48, 0.025, -0.18), (0.05, 0.025, 0.25), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((-0.48, 1.44, -0.38), (0.48, 1.44, -0.38), 0.028, 0.028, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([-0.56, 0.06, -0.48]), n_plates=8)
    volt_arrow(pm, mid_push_low + lat_l * 0.55, mid_push_low + F * push_dist + lat_l * 0.55, strength=0.5)
    return FrameData(ps, pm, ["pectorals"], {"triceps": 0.45, "front_delts": 0.38},
                     fit_pts=np.array([gL, gR]), cam_az=-38, cam_el=14, glow=0.8 + 0.28 * t)


def latL_v(ps):
    return normalize(sh_pos(ps, "L") - sh_pos(ps, "R"))


def ex6_db_fly(rig, t):
    import common3d as C
    ps, H, Pn, pad_pt = press_pose(rig, 0.0, t, pad_pt=[0, 0.46, 0], spine_flex=-3.0)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    for s in ("L", "R"):
        out = press_lat_vec(ps, s, H, Pn)  # unit outward lateral on this side of sh_mid
        # Fly opens wide at t=0 (bottom) and squeezes over mid-chest at t=1 with ~28cm spacing (DBs never collide):
        bot = shm + out * 0.56 + Pn * 0.17 - H * 0.03
        top = shm + out * 0.145 + Pn * 0.43 - H * 0.01
        gt = lerp(bot, top, t) + Pn * (0.045 * float(np.sin(np.pi * t)))
        # Palms face inward toward midline (-out), knuckles/hand_dir along Pn -> handle axis along H (body length):
        pn = normalize(-out)
        hd_hint = normalize(Pn * 0.94 + H * 0.10)
        ep = normalize(out * 0.72 - Pn * 0.50 - H * 0.12)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd_hint, b_ax=None, pole=ep, grip=0.80, wrist_max=0.49)

    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    fit_pts = draw_dbs_pair(pm, ps, scale=1.0)
    return FrameData(ps, pm, ["pectorals"], {"front_delts": 0.35}, fit_pts=fit_pts,
                     cam_az=50, cam_el=32, glow=0.85 + 0.25 * t)


def sh_mid_pt(ps):
    return 0.5 * (sh_pos(ps, "L") + sh_pos(ps, "R"))


def _cable_cross(rig, t, high=True):
    ps, fh = base_stand(rig, pelvis=[0, 0.935, -0.06], lean=12 if high else 8, fwd=[0, 0, 1],
                        spine_flex=4.0, neck_flex=5.0)
    legs_floor(ps, half_stance=0.16, fwd_L=0.20, fwd_R=-0.14)
    shm = sh_mid_pt(ps)
    lat = normalize(np.cross(UPW, fh))  # lateral horizontal perpendicular to body facing
    lvec = sh_pos(ps, "L") - sh_pos(ps, "R")
    latL = lat if np.dot(lat, lvec) > 0 else -lat

    if high:
        pL_pul = np.array([-0.90, 2.02, -0.22])
        pR_pul = np.array([0.90, 2.02, -0.22])
        # Bottom stretch hands wide at shoulder/upper chest height forward:
        start_L = shm - UPW * 0.05 + fh * 0.24 + latL * 0.60
        start_R = shm - UPW * 0.05 + fh * 0.24 - latL * 0.60
        # Peak crossed in front of waist/chest (slightly staggered so hands don't overlap!)
        end_L = shm - UPW * 0.26 + fh * 0.50 + latL * 0.03
        end_R = shm - UPW * 0.29 + fh * 0.46 - latL * 0.04
        hdn = normalize(fh * 0.55 - UPW * 0.6)
    else:
        # Low cable fly: pull from low wide up and forward to meet in front at chest height
        pL_pul = np.array([-0.90, 0.42, -0.25])
        pR_pul = np.array([0.90, 0.42, -0.25])
        start_L = shm - UPW * 0.34 + fh * 0.14 + latL * 0.44
        start_R = shm - UPW * 0.34 + fh * 0.14 - latL * 0.44
        end_L = shm + UPW * 0.03 + fh * 0.44 + latL * 0.08
        end_R = shm + UPW * 0.03 + fh * 0.44 - latL * 0.08
        hdn = normalize(fh * 0.8 + UPW * 0.3)

    for s, st, en in (("L", start_L, end_L), ("R", start_R, end_R)):
        gt = lerp(st, en, t)
        pn = normalize(UPW * (0.65 if high else 0.8) + fh * 0.6) if high else normalize(UPW * 0.7 + fh * 0.5)
        ep = normalize((latL if s == "L" else -latL) * 0.65 - UPW * 0.5)
        ps.arm_ik(s, grip_target=gt, hand_dir=hdn, palm_dir=pn, elbow_pole=ep, grip=1.0)

    pm = P.SceneMesh()
    # Cable crossover frame: 2 uprights connected by top crossbar & base feet:
    col_h = 2.10 if high else 0.95
    for sgn, pul in ((1.0, pR_pul), (-1.0, pL_pul)):
        # Place column behind pulley in Z by 0.22 so cable pulls cleanly down-forward from pulley:
        cx, cz = sgn * 0.90, pul[2] - 0.22
        top_y = pul[1] + (0.08 if not high else 0.12)
        pm.box((cx, top_y * 0.5, cz), (0.032, top_y * 0.5, 0.032), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((cx, 0.025, cz + 0.10), (0.06, 0.025, 0.32), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Pulley bracket from column to pulley disc:
        pm.cylinder((cx, top_y, cz), (pul[0], pul[1] + 0.04, pul[2]), 0.02, 0.02, segs=10, col=P.COL_FRAME)
        pm.cylinder(pul + np.array([-0.025, 0, 0]), pul + np.array([0.025, 0, 0]), 0.042, 0.042, segs=16, col=(0.2, 0.22, 0.26))
        M.add_weight_stack(pm, np.array([cx + sgn * 0.12, 0.05, cz]), n_plates=8)
    if high:
        pm.cylinder((-0.90, 2.22, -0.44), (0.90, 2.22, -0.44), 0.026, 0.026, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)

    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    P.cable_line(pm, pL_pul, gcL, col=(0.55, 0.58, 0.64))
    P.cable_line(pm, pR_pul, gcR, col=(0.55, 0.58, 0.64))
    # Handles (knuckle handles along each hand's handle axis)
    for s in ("L", "R"):
        M.add_knuckle_handle(pm, ps.grip_center(s), ps.knuckle_axis(s), half_len=0.065, r=0.015)
    fit_pts = np.array([gcL, gcR])
    # Show chest face to camera (front-quarter ~ az=28):
    return FrameData(ps, pm, ["pectorals"], {"front_delts": 0.35}, fit_pts=fit_pts,
                     cam_az=26 if high else -28, cam_el=12, glow=0.8 + 0.28 * t)


def ex7(rig, t):
    return _cable_cross(rig, t, high=True)


def ex8(rig, t):
    return _cable_cross(rig, t, high=False)


def ex9_pec_deck(rig, t):
    ps = Pose(rig)
    F = np.array([0.0, 0.0, 1.0])
    seat_y = 0.46
    seat_on_pad(ps, [0, seat_y, 0], F, lean_deg=-4.0, neck_flex=5.0)
    legs_floor(ps, half_stance=0.16, fwd_L=0.36, fwd_R=0.36, fwd_hint=F)
    shm = sh_mid_pt(ps)
    latL = latL_v(ps)
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        out = latL * sgn
        # Start: hands wide at chest height, elbows ~90 deg; Peak: handles brought together in front of chest
        bot = np.array([0.0, shm[1] - 0.02, shm[2]]) + out * 0.48 + F * 0.24
        top = np.array([0.0, shm[1] - 0.02, shm[2]]) + out * 0.12 + F * 0.43
        gt = lerp(bot, top, t)
        # Hand grips vertical pegs on moving lever arms (knuckles point UP, palm faces inward/forward)
        hd = UPW
        pn = normalize(F * 0.45 - out * 0.75)
        ep = normalize(out * 0.9 - UPW * 0.45)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pn, elbow_pole=ep, grip=1.0)

    pm = P.SceneMesh()
    draw_chair_fit(pm, ps, seat_y=seat_y, F=F, seat_w=0.38, seat_d=0.38, back_h=0.74)
    # Central rear column + overhead horizontal lever support & two moving lever arms from rear pivots to handles:
    pm.box((0.0, 0.72, shm[2] - 0.62), (0.04, 0.72, 0.04), col=P.COL_FRAME, spec=P.SPEC_METAL)
    piv_y = shm[1] + 0.22
    piv_z = shm[2] - 0.45
    pm.box((0.0, piv_y * 0.5, piv_z), (0.035, piv_y * 0.5, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((-0.25, piv_y, piv_z), (0.25, piv_y, piv_z), 0.022, 0.022, segs=10, col=P.COL_BAR, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([0.38, 0.06, piv_z]), n_plates=9)
    for s in ("L", "R"):
        gc = ps.grip_center(s)
        sgn = 1.0 if s == "L" else -1.0
        # Vertical grip peg inside fist along UPW:
        pm.cylinder(gc - UPW * 0.11, gc + UPW * 0.11, 0.015, 0.015, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
        # Horizontal/curved lever arm from side pivot to handle peg bottom:
        piv_s = np.array([sgn * 0.20, piv_y, piv_z])
        elbow_arm = np.array([gc[0] + sgn * 0.05, piv_y - 0.04, gc[2] - 0.08])
        pm.cylinder(piv_s, elbow_arm, 0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder(elbow_arm, gc - UPW * 0.11, 0.02, 0.02, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    volt_arrow(pm, np.array([-0.48, shm[1] - 0.02, shm[2] + 0.24]), np.array([-0.14, shm[1] - 0.02, shm[2] + 0.44]), strength=0.5)
    return FrameData(ps, pm, ["pectorals"], {"front_delts": 0.3}, fit_pts=None,
                     cam_az=38, cam_el=18, glow=0.8 + 0.28 * t)


def _pushup_pose(rig, t, close=False, kneeling=False):
    ps = Pose(rig)
    add_floor_y = 0.0
    if not kneeling:
        sh_y = 0.60 - 0.41 * t
        sh_z = 0.02
        ank_z = -1.02
        body_up = normalize(np.array([0.0, sh_y - 0.08, 0.0 - ank_z]))
        body_front = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), body_up) * body_up)
        from poseutil import get_ref
        sh_target = np.array([0.0, sh_y, sh_z])
        # Keep body straight from shoulders through ankles:
        for _ in range(3):
            sh_torso(ps, sh_target, body_up, body_front, spine_flex=0, chest_flex=0, neck_flex=10, head_flex=8)
            for s in ("L", "R"):
                ps.leg_fk(s, hip_flex=-4, knee_flex=4, toe_dir=np.array([0, -0.92, 0.38]), sole_dir=np.array([0, -0.4, -0.92]))
            # Measure lowest foot contact point (sole & toe tips):
            fy = min_foot_y(ps)
            sh_target = sh_target + np.array([0.0, -fy, 0.0])
        # Hands flat on floor below shoulders (slightly wider or narrow):
        shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
        shcxz_mid = 0.5 * (shL[2] + shR[2])
        lat_x_dir = np.sign(shL[0] - shR[0]) or 1.0
        half_px = 0.14 if close else 0.27
        for s in ("L", "R"):
            sgn = lat_x_dir if s == "L" else -lat_x_dir
            px = sgn * half_px
            pz = shcxz_mid + (0.06 if close else 0.05)
            ep = normalize(np.array([sgn * (0.22 if close else 0.6), -0.1, -0.85]))
            ps.palm_floor(s, palm_xz=(px, pz), hand_dir=np.array([0, 0.0, 1.0]), floor_y=0.0,
                          grip=0.05 if close else 0.03, elbow_pole=ep)
        # Draw thin mat aligned along body Z under push-up area (top at y=0.002 so floor_y=0 works):
        pm = P.SceneMesh()
        add_mat_thin(pm, (0.0, -0.45), dir_vec=np.array([0, 0, 1.0]), length=2.15, width=0.78)
        prim = ["triceps"] if close else ["pectorals"]
        sec = {"pectorals": 0.45 if close else 0.0, "front_delts": 0.32}
        sec = {k: v for k, v in sec.items() if v > 0}
        return FrameData(ps, pm, prim, sec, cam_az=80, cam_el=14, floor_y=0.0, glow=0.8 + 0.28 * t)
    else:
        # Kneeling push-up: knees on floor at y~0.06, z = -0.15; ankles behind knees on floor (z=-0.55);
        # shoulders hinge above knees from (z=+0.42, y=0.50) down to y=0.23, palms on floor under shoulders.
        sh_y = 0.50 - 0.27 * t
        sh_z = 0.40
        body_up = normalize(np.array([0.0, sh_y - 0.09, sh_z - (-0.14)]))
        body_front = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), body_up) * body_up)
        sh_target = np.array([0.0, sh_y, sh_z])
        for _ in range(2):
            sh_torso(ps, sh_target, body_up, body_front, spine_flex=0, chest_flex=0, neck_flex=12, head_flex=8)
            for s in ("L", "R"):
                shx = sh_pos(ps, s)[0]
                ps.leg_ik(s, ankle=np.array([shx * 0.85, 0.075, -0.56]), toe_dir=np.array([0, -0.2, -1.0]),
                          sole_dir=np.array([0, -0.95, -0.3]), knee_pole=UPW)
            pos, _ = ps.pb.skin()
            # Knee joint pivot height ~0.065 -> shift whole torso target so knees sit on floor:
            ky = 0.5 * (ps.pb.pos("shin.L")[1] + ps.pb.pos("shin.R")[1])
            sh_target = np.array([0.0, sh_y + (0.068 - ky), sh_z])
        sh_torso(ps, sh_target, body_up, body_front, spine_flex=0, chest_flex=0, neck_flex=12, head_flex=8)
        for s in ("L", "R"):
            shx = sh_pos(ps, s)[0]
            ps.leg_ik(s, ankle=np.array([shx * 0.85, 0.075, -0.56]), toe_dir=np.array([0, -0.2, -1.0]),
                      sole_dir=np.array([0, -0.95, -0.3]), knee_pole=UPW)
        shcxz_mid = sh_torso_z = sh_target[2]
        lat_x_dir = np.sign(sh_pos(ps, "L")[0] - sh_pos(ps, "R")[0]) or 1.0
        for s in ("L", "R"):
            sgn = lat_x_dir if s == "L" else -lat_x_dir
            ps.palm_floor(s, palm_xz=(sgn * 0.27, shcxz_mid + 0.05), hand_dir=np.array([0, 0, 1.0]),
                          floor_y=0.0, grip=0.03, elbow_pole=np.array([sgn * 0.55, -0.1, -0.8]))
        pm = P.SceneMesh()
        add_mat_thin(pm, (0.0, -0.15), dir_vec=np.array([0, 0, 1.0]), length=1.75, width=0.76)
        return FrameData(ps, pm, ["pectorals"], {"triceps": 0.4, "front_delts": 0.32}, cam_az=80, cam_el=16, glow=0.8 + 0.28 * t)


def r_mat(ps):
    return ps.rig.mat_id


def ex10(rig, t):
    return _pushup_pose(rig, t)


def ex11(rig, t):
    return _pushup_pose(rig, t, kneeling=True)


def ex12(rig, t):
    return _pushup_pose(rig, t, close=True)


def ex13_chest_dip(rig, t):
    # Parallel bars along Z at x=+-0.28; lifter faces +Z (body along +Z front), bars length along Z.
    bar_y = 1.26
    cx_z = 0.0
    # t=0 bottom dip (chest low), t=1 top lockout
    sh_y = lerp(bar_y + 0.20, bar_y + 0.52, t)
    sh_z = lerp(0.03, -0.01, t)
    up_b = normalize(np.array([0.0, 0.94, -0.34]))  # hips forward relative to shoulders -> chest leans forward
    fr_b = normalize(np.array([0.0, 0.34, 0.94]))
    ps = Pose(rig)
    sh_torso(ps, np.array([0.0, sh_y, sh_z]), up_b, fr_b, spine_flex=10.0, neck_flex=6.0)
    # Legs tucked back/bent so shoes stay well above floor:
    for s in ("L", "R"):
        ps.leg_fk(s, hip_flex=18, hip_abd=3, knee_flex=92, toe_dir=np.array([0, -0.7, -0.7]), sole_dir=np.array([0, -0.7, 0.7]))
    # Ensure lowest shoe > 0.28m:
    fy_min = min_foot_y(ps)
    if fy_min < 0.28:
        ps.torso_to_shoulders(np.array([0.0, sh_y + (0.28 - fy_min), sh_z]), up_b, fr_b, spine_flex=10.0, neck_flex=6.0)
        for s in ("L", "R"):
            ps.leg_fk(s, hip_flex=18, hip_abd=3, knee_flex=92, toe_dir=np.array([0, -0.7, -0.7]), sole_dir=np.array([0, -0.7, 0.7]))
    # Grip parallel bars from above:
    # Bars run along Z; knuckles point down along body side wrapping bar (hand_dir = -UPWish, palm faces inward toward body midline)
    b_ax = np.array([0.0, 0.0, 1.0])
    for s in ("L", "R"):
        # Determine bar x for this shoulder side:
        sgn_bar = 1.0 if sh_pos(ps, s)[0] > 0 else -1.0
        # Match add_dip_station x positions exactly: bars at +half_spacing and -half_spacing:
        gt = np.array([sgn_bar * 0.28, bar_y + 0.032, sh_pos(ps, s)[2] * 0.35])
        inward = np.array([-sgn_bar, 0.0, 0.0])  # palm faces inward toward body midline? For neutral parallel bar grip palm faces inward
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=normalize(np.array([-sgn_bar*0.6, 0.8, 0.0])), hand_hint=np.array([0.0, -1.0, 0.0]))
        # Simpler natural dip grip: palm faces inward (-x for right side, +x for left? inward = -sgn_bar in X):
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=np.array([-sgn_bar, -0.35, 0.0]), hand_hint=np.array([0.0, 1.0, 0.0]))
        # Choose elbow pole out to sides & slightly back:
        ep = normalize(np.array([sgn_bar * 0.85, -0.25, -0.45]))
        # Use wrist on outer side? Try arm_ik with grip_target gt and hand orientation wrapping from above:
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd, elbow_pole=ep, grip=1.0)

    pm = P.SceneMesh()
    P.add_dip_station(pm, (0.0, 0.0, cx_z), bar_y, half_spacing=0.28, length=1.25)
    volt_arrow(pm, np.array([-0.42, bar_y + 0.20, -0.35]), np.array([-0.42, bar_y + 0.52, -0.35]), strength=0.5)
    return FrameData(ps, pm, ["pectorals"], {"triceps": 0.5, "front_delts": 0.35},
                     cam_az=62, cam_el=12, glow=0.8 + 0.28 * t)


def ex14(rig, t):
    import common3d as C
    pad_pt = np.array([0.0, 0.46, 0.0])
    ps, H, Pn, pad_pt = press_pose(rig, 0.0, t, pad_pt=pad_pt, spine_flex=-3.0)
    c_pt, p95 = chest_surface_ref(ps, pad_pt, Pn, H)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    s_sh = float(np.dot(shm - pad_pt, H))
    b_h = normalize(np.array([1.0, 0.0, 0.0]))
    track_z = float((pad_pt + H * (s_sh - 0.05))[2])
    bot_y = float((pad_pt + Pn * (p95 + 0.035))[1])
    top_y = float((shm + Pn * 0.44)[1])
    y_bar = float(lerp(bot_y, top_y, t))
    gh = 0.33
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        sgn = 1.0 if float(sh_s[0] - shm[0]) >= 0 else -1.0
        gt = np.array([sgn * gh, y_bar, track_z])
        hd_hint = normalize(-0.78 * H + 0.62 * Pn)
        ep = normalize(press_lat_vec(ps, s, H, Pn) * 0.78 - Pn * 0.50 - H * 0.2)
        C.arm_to(ps, s, gt, pn=normalize(Pn), hd_hint=hd_hint, b_ax=b_h, pole=ep, grip=0.8, wrist_max=0.49)
    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    bc = np.array([0.0, y_bar, track_z])
    e1, e2 = C.draw_smith_fixed(pm, bc, b_h, track_xz=(0.0, track_z), half_w=0.72, collar_at=0.78, plate_r=0.20)
    return FrameData(ps, pm, ["pectorals"], {"triceps": 0.45, "front_delts": 0.4},
                     fit_pts=np.array([e1, e2]), cam_az=38, cam_el=26, glow=0.85 + 0.25 * t)


def ex15_pullover(rig, t):
    ps, H, Pn, pad_pt = press_pose(rig, 0.0, t, pad_pt=[0, 0.46, 0], spine_flex=-2.0)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    lat_b = normalize(shR - shL)  # lateral axis for dumbbell shaft (hands side-by-side on shaft)
    # Both hands hold one dumbbell laterally: center of dumbbell handle moves on an arc from behind head (along +H) to above chest (+Pn):
    # Bottom (t=0) stretch over head end; Top (t=1) above mid-chest:
    bot_c = sh_mid_pt(ps) + H * 0.38 + Pn * 0.04
    top_c = sh_mid_pt(ps) + H * 0.06 + Pn * 0.47
    gc_mid = lerp(bot_c, top_c, t)
    # Hands grip side by side along lat_b at +-0.065m from handle center (13cm apart — close together holding shaft!)
    half_h = 0.065
    lat_axis = normalize(b_lat_perp(H, Pn))
    bL = orient_lateral(ps, lat_axis)
    # Left hand on left side: gtL = gc_mid + bL*half_h, gtR = gc_mid - bL*half_h? Let's keep L on its own shoulder side:
    for s in ("L", "R"):
        sgn = 1.0 if np.dot(sh_pos(ps, s) - shm, bL) > 0 else -1.0
        gt = gc_mid + bL * (sgn * half_h)
        pn = normalize(lerp(Pn * 0.7 - H * 0.6, Pn, t))
        hd = normalize(lerp(H * 0.95 + Pn * 0.3, H * 0.2 + Pn * 0.95, t))
        ep = normalize(press_lat_vec(ps, s, H, Pn) * 0.35 - Pn * 0.65 - H * 0.2)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pn, elbow_pole=ep, grip=1.0)
    pm = P.SceneMesh()
    draw_press_bench(pm, pad_pt, H, Pn)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    mc = 0.5 * (gL + gR)
    dax = normalize(gL - gR)
    P.add_dumbbell(pm, mc, handle_axis=dax, handle_half=0.13, head_r=0.088, head_t=0.062)
    fit_pts = np.array([mc - dax * 0.22, mc + dax * 0.22])
    return FrameData(ps, pm, ["pectorals", "lats"], {"triceps": 0.3}, fit_pts=fit_pts,
                     cam_az=78, cam_el=34, glow=0.8 + 0.28 * t)


def b_lat_perp(H, Pn):
    return np.cross(normalize(H), normalize(Pn))


def orient_lateral(ps, v):
    b = normalize(v)
    if np.dot(b, sh_pos(ps, "L") - sh_pos(ps, "R")) < 0:
        b = -b
    return b


# ---------------------------------------------------------------------------
# 16..30 Back
# ---------------------------------------------------------------------------

def _pullup(rig, t, wide=True):
    bar_y = 2.32
    bar_c_z = 0.0
    sh_y = bar_y - (0.57 if wide else 0.55) + (0.43 if wide else 0.41) * t
    sh_z = -0.06
    up = np.array([0.0, 1.0, 0.0])
    fr = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    sh_torso(ps, np.array([0.0, sh_y, sh_z]), up, fr, neck_flex=-4 if t > 0.7 else 2, head_flex=-4 if t > 0.7 else 2)
    for s in ("L", "R"):
        sgn = 1.0 if sh_pos(ps, s)[0] > 0 else -1.0
        ps.leg_fk(s, hip_flex=8 + 6 * t, hip_abd=4, knee_flex=18 + 8 * (1 - t),
                  toe_dir=np.array([0, -0.4, 0.9]) * sgn**2, sole_dir=np.array([0, -0.9, -0.4]))
    b_ax = np.array([1.0, 0.0, 0.0])
    gh = 0.45 if wide else 0.22
    # Grip: pullup overhand palms face away from lifter (+Z), chin-up palms face lifter (-Z -> use pn=[0,0.1,-1] if chinup)
    palm_n = np.array([0.0, 0.2, 1.0]) if wide else np.array([0.0, 0.25, -1.0])
    # Use symmetric world X bars centered at bar center (x=0):
    # L should be on its own side: sh_pos L x ~ +0.2 (standing front=+Z -> L at +X!). Check dynamically:
    shLx, shRx = sh_pos(ps, "L")[0], sh_pos(ps, "R")[0]
    gtL_x = gh if shLx > shRx else -gh
    gtR_x = -gtL_x
    for s, gtx in (("L", gtL_x), ("R", gtR_x)):
        gt = np.array([gtx, bar_y, bar_c_z])
        hh = gt - sh_pos(ps, s)
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=palm_n, hand_hint=hh)
        sgn_out = 1.0 if gtx > 0 else -1.0
        ep = np.array([sgn_out * 0.9, -0.35 if t > 0.3 else -0.1, -0.2])
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd, elbow_pole=ep, grip=1.0)
    pm = P.SceneMesh()
    P.add_pullup_rig(pm, (0.0, bar_y, bar_c_z), width=1.15)
    prim = ["lats"]
    sec = {"biceps": 0.5 if wide else 0.75, "forearms": 0.35, "upper_back": 0.4}
    # Camera from front-3/4 slightly below/up to see lats & chin (az=28):
    return FrameData(ps, pm, prim, sec, fit_pts=np.array([[0, bar_y, 0], [0, bar_y, 0]]),
                     cam_az=28 if wide else -24, cam_el=4, glow=0.8 + 0.28 * t)


def ex16(rig, t):
    return _pullup(rig, t, wide=True)


def ex17(rig, t):
    return _pullup(rig, t, wide=False)


def _lat_pulldown(rig, t, grip_type="wide"):
    import common3d as C
    ps = Pose(rig)
    F = np.array([0.0, 0.0, 1.0])
    # 1) FIXED seat & torso (identical every frame) so back stays on backrest:
    pm_tmp = P.SceneMesh()
    p0_seat = C.fixed_chair(pm_tmp, rig, seat_y=0.44, F=F, cx=0.0, cz=0.0, ref_lean=-6.0, back_h=0.50)
    C.sit_fixed(ps, p0_seat, F, lean_deg=-6.0, spine_flex=3.0, chest_flex=2.0, neck_flex=8.0)
    # Legs planted at fixed ankle XZ on floor (torso is constant over t so legs are constant too):
    C.seated_legs(ps, p0_seat, F, fwd_foot=0.35, half_stance=0.165)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    b_h = normalize(np.array([shL[0] - shR[0], 0.0, shL[2] - shR[2]]))
    bh_h = np.array([b_h[0], 0.0, b_h[2]])
    bh_h = normalize(bh_h)  # horizontal bar lateral direction

    # 2) Bar / handle positions along fixed vertical path relative to fixed shoulder line:
    y0 = float(shm[1] + 0.50)   # overhead arms extended
    y1 = float(shm[1] - 0.10)   # pulled down to upper chest below collarbones
    y_bar = float(lerp(y0, y1, t))
    z_bar = float(shm[2] + lerp(0.14, 0.31, t))
    z_top_ref = float(shm[2] + 0.22)  # fixed overhead pulley Z midway over bar path
    pulley_pt = np.array([0.0, 2.24, z_top_ref])
    col_xz = (0.0, float(z_top_ref + 0.85))  # fixed machine column far in front of lifter's feet

    gh = 0.40 if grip_type == "wide" else (0.13 if grip_type == "close" else 0.175)
    for s in ("L", "R"):
        sh_s = sh_pos(ps, s)
        # Determine sign along bh_h toward this shoulder so L and R never cross:
        sgn = 1.0 if float(np.dot(sh_s - shm, bh_h)) >= 0 else -1.0
        gt = np.array([0.0, y_bar, z_bar]) + bh_h * (sgn * gh)
        out = normalize(np.array([sh_s[0] - shm[0], 0.0, sh_s[2] - shm[2]]))
        out = normalize(np.array([sgn * bh_h[0], 0.0, sgn * bh_h[2]]))
        if grip_type == "neutral":
            pn = -out  # palms face each other (inward)
            hd_hint = normalize(UPW * 0.96 - F * 0.12)
            ep = normalize(out * 0.42 - UPW * 0.62 - F * 0.22)
            C.arm_to(ps, s, gt, pn=pn, hd_hint=hd_hint, b_ax=F, pole=ep, grip=0.8, wrist_max=0.49)
        else:
            pn = normalize(UPW * 0.25 + F * 0.95)  # overhand pull: palms away from lifter (+F)
            hd_hint = normalize(UPW * 0.85 - F * 0.30)
            ep = normalize(out * 0.62 - UPW * 0.42 - F * 0.32)
            C.arm_to(ps, s, gt, pn=pn, hd_hint=hd_hint, b_ax=bh_h, pole=ep, grip=0.8, wrist_max=0.49)

    pm = P.SceneMesh()
    p0_draw = C.fixed_chair(pm, rig, seat_y=0.44, F=F, cx=0.0, cz=0.0, ref_lean=-6.0, back_h=0.50)
    # Thigh hold-down roller fixed above front of thighs (legs are fixed so thigh joints are constant!):
    hpL, hpR = ps.pb.pos("thigh.L"), ps.pb.pos("thigh.R")
    kpL, kpR = ps.pb.pos("shin.L"), ps.pb.pos("shin.R")
    rmid = 0.5 * (lerp(hpL, kpL, 0.30) + lerp(hpR, kpR, 0.30)) + UPW * 0.105 + F * 0.01
    lat_fix = np.array([1.0, 0.0, 0.0]) if bh_h[0] >= 0 else np.array([-1.0, 0.0, 0.0])
    pm.cylinder(rmid - lat_fix * 0.30, rmid + lat_fix * 0.30, 0.035, 0.035, segs=18, col=P.COL_PAD, spec=P.SPEC_PAD)
    # Fixed roller support post down to floor behind roller (away from shins):
    post_p = rmid - F * 0.07
    pm.cylinder((post_p[0], 0.03, post_p[2]), (post_p[0], post_p[1], post_p[2]), 0.016, 0.016, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)

    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    if grip_type in ("wide", "close"):
        half_bar = 0.50 if grip_type == "wide" else 0.28
        cbar, bax, hl, _ = C.straight_bar(pm, gL, gR, half=half_bar, r=0.014)
        # Add center attachment ring slightly above bar midpoint:
        cable_end = np.array([cbar[0], cbar[1] + 0.025, cbar[2]])
        fit = np.array([cbar + bax * (half_bar - 0.02), cbar - bax * (half_bar - 0.02)]) if grip_type == "wide" else np.array([gL, gR])
    else:
        # Neutral handles along measured knuckle axis (aligned with F horizontally), yoke above hands:
        hp = []
        for s in ("L", "R"):
            gc = ps.grip_center(s)
            ka = ps.knuckle_axis(s)
            ka_f = ka if float(np.dot(ka, F)) >= 0 else -ka
            M.add_knuckle_handle(pm, gc, ka_f, half_len=0.085, r=0.015)
            hp.append(gc + ka_f * 0.085 + UPW * 0.01)  # front handle tip outside fist
        yoke_pt = np.array([0.5 * (gL[0] + gR[0]), 0.5 * (gL[1] + gR[1]) + 0.14, 0.5 * (gL[2] + gR[2])])
        pm.tube([hp[0], yoke_pt, hp[1]], 0.011, P.COL_BAR, P.SPEC_METAL, segs=12)
        cable_end = yoke_pt
        fit = np.array([gL, gR])

    # Fixed tower column in front (away from lifter); weight stack placed on far side of column (+F side):
    C.draw_cable_tower_fixed(pm, col_xz, pulley_pt, [cable_end], stack_back_dir=F)
    # Note: tower boom goes from col_xz (fixed) to pulley_pt (fixed), cable from pulley_pt down to cable_end.
    return FrameData(ps, pm, ["lats"], {"biceps": 0.45, "upper_back": 0.38, "forearms": 0.25},
                     fit_pts=fit, cam_az=-80, cam_el=16, glow=0.85 + 0.25 * t)


def draw_latbar_clean(pm, bar_c, latL, half=0.56):
    b = normalize(latL)
    c = np.asarray(bar_c)
    # Straight middle grip bar with swept-down outer handles:
    pts = [c - b * half - np.array([0, 0.05, 0]), c - b * (half * 0.78), c, c + b * (half * 0.78),
           c + b * half - np.array([0, 0.05, 0])]
    pm.tube(pts, 0.014, P.COL_BAR, P.SPEC_METAL, segs=14)


def ex18(rig, t):
    return _lat_pulldown(rig, t, "wide")


def ex19(rig, t):
    return _lat_pulldown(rig, t, "close")


def ex20(rig, t):
    return _lat_pulldown(rig, t, "neutral")


def _bb_row(rig, t, pendlay=False):
    lean = 68.0 if pendlay else 52.0
    ps, fh = base_stand(rig, pelvis=[0, 0.84 if pendlay else 0.89, -0.18], lean=lean, fwd=[0, 0, 1],
                        spine_flex=6.0, neck_flex=16.0, head_flex=8.0)
    legs_floor(ps, half_stance=0.17, fwd_L=0.06, fwd_R=-0.06, fwd_hint=fh, knee_out=0.16)
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    shm = 0.5 * (shL + shR)
    latL = latL_v(ps)
    b_ax = normalize(latL)
    b_ax = np.array([b_ax[0], 0.0, b_ax[2]])
    b_ax = normalize(b_ax)

    c_front, d_fr = chest_front_dist(ps)  # chest/belly underside skin facing floor when bent over
    if pendlay:
        # Bar returns to floor at t=0 (bar center y=plate_r), pulled to belly at t=1 and back to floor at loop end!
        # Here t=0 -> bar on floor, t=1 -> bar on belly (smooth cosine loop)
        plate_r = 0.21
        bar_z_floor = float(ps.pb.pos("foot.L")[2] * 0.5 + ps.pb.pos("foot.R")[2] * 0.5 + 0.16)
        bar_bot = np.array([0.0, plate_r, bar_z_floor])
        bar_top = c_front + UPW * 0.035
        # Use c_front position for bar center at belly: c_front is skin point on chest underside; put bar center just touching skin along c_front direction:
        # c_front is already on chest skin; bar along horizontal line through c_front shifted slightly forward along belly normal? Use bar_top slightly toward lifter's front so bar touches belly:
        bar_top = c_front.copy()
    else:
        bar_bot = np.array([0.0, max(0.42, c_front[1] - 0.33), float(c_front[2]) - 0.02])
        bar_top = c_front + UPW * 0.015
    bar_c = lerp(bar_bot, bar_top, t)
    gh = 0.32
    for s in ("L", "R"):
        out = arm_lat_out(ps, s)
        out_h = normalize(np.array([out[0], 0.0, out[2]]))
        # Determine gt side from shoulder:
        gt = np.array([0.0, bar_c[1], bar_c[2]])
        b_use = orient_b_lat(b_ax, shL - shR)
        sgn_b = 1.0 if s == "L" else -1.0
        # Use b_use aligned with shL-shR so +b_use*gh is L side:
        gt = bar_c + b_use * (gh if s == "L" else -gh)
        # Overhand grip: palms face toward lifter legs/back (-fh) or up toward belly:
        pn = normalize(UPW * 0.45 - fh * 0.85) if pendlay else normalize(UPW * 0.65 - fh * 0.75)
        hd_hint = normalize(lerp(np.array([0, -1, 0.2]), -fh * 0.7 + UPW * 0.7, t))
        hd, pd = ps.grip_dirs_for_bar(b_use, palm_normal=pn, hand_hint=hd_hint)
        ep = normalize(-fh * 0.55 + up_vec(ps) * (-0.4) + out_h * 0.4)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd, elbow_pole=ep, grip=1.0)

    pm = P.SceneMesh()
    pr = 0.21
    bb_at_axis(pm, bar_c, b_use, half_len=1.08, plate_r=pr, collar_at=0.58)
    if pendlay:
        # Thin lifting platform pad on floor under lifter/bar:
        pm.box((0.0, 0.01, bar_z_floor - 0.15), (0.85, 0.01, 0.85), col=(0.09, 0.10, 0.12), spec=(0.15, 20.0))
        # Note floor plate bottom = bar_c[1]-0.21; at t=0 bar_c[1]=0.21 so plates sit on y=0 (platform box top at y=0.02 tiny overlap? Set pad half y=0.008 -> top=0.016; keep floor_y=0 and bar_bot y=pr+0.0).
        volt_arrow(pm, bar_bot + b_use * 0.5, bar_top + b_use * 0.5, strength=0.5)
    else:
        volt_arrow(pm, bar_bot + b_use * 0.5, bar_top + b_use * 0.5, strength=0.5)
    prim = ["lats", "upper_back"] if not pendlay else ["upper_back", "lats"]
    return FrameData(ps, pm, prim, {"biceps": 0.38, "lower_back": 0.35, "rear_delts": 0.35},
                     cam_az=-112 if pendlay else -102, cam_el=20, glow=0.8 + 0.28 * t)


def up_vec(ps):
    return ps.up_dir


def orient_b_lat(b_ax, shdiff):
    b = normalize(b_ax)
    return b if np.dot(b, shdiff) >= 0 else -b


def ex21(rig, t):
    return _bb_row(rig, t, pendlay=False)


def ex22(rig, t):
    # Pendlay row: torso & hips & feet held FIXED (strict dead-stop row from floor to lower ribs, no torso bounce).
    pr = 0.205
    up_b, fr_b, fh = torso_lean_vecs(78.0, [0.0, 0.0, 1.0])
    pel = np.array([0.0, 0.70, -0.34])
    ps = Pose(rig)
    base_torso(ps, pel, up_b, fr_b, spine_flex=8.0, chest_flex=4.0, neck_flex=-8.0, head_flex=-8.0)
    legs_floor(ps, half_stance=0.18, fwd_L=0.0, fwd_R=0.0, floor_y=0.0, fwd_hint=np.array([0, 0, 1.0]),
               center_xz=(0.0, -0.12), knee_out=0.18)

    # Fixed belly/chest skin reference for top position (torso fixed -> fixed bar_top):
    ps_ref = Pose(rig)
    base_torso(ps_ref, pel, up_b, fr_b, spine_flex=8.0, chest_flex=4.0, neck_flex=-8.0, head_flex=-8.0)
    legs_floor(ps_ref, half_stance=0.18, fwd_L=0.0, fwd_R=0.0, floor_y=0.0, fwd_hint=np.array([0, 0, 1.0]),
               center_xz=(0.0, -0.12), knee_out=0.18)
    cf, _ = chest_front_dist(ps_ref)
    fr_out = normalize(ps_ref.front_dir)
    bar_bot = np.array([0.0, pr, 0.08])
    bar_top = np.array([0.0, float(cf[1]) + 0.02, float(cf[2])]) + fr_out * 0.015
    bar_top[0] = 0.0

    shm = C.sh_mid(ps)
    b_use = np.array([1.0, 0.0, 0.0])
    bc_t = lerp(bar_bot, bar_top, t)
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sgn = 1.0 if float(sh_s[0] - shm[0]) >= 0.0 else -1.0
        gt = np.array([sgn * 0.30, float(bc_t[1]), float(bc_t[2])])
        pn = normalize(np.array([0.0, 0.25, -0.95]))
        hd_hint = np.array([0.0, -1.0, 0.35])
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd_hint, b_ax=b_use,
                 pole=normalize(np.array([sgn * 0.3, -0.2, -1.0])), grip=0.95)

    pm = P.SceneMesh()
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    bc = 0.5 * (gL + gR)
    P.add_barbell(pm, bc, axis=np.array([1.0, 0.0, 0.0]), half_len=1.05, plate_r=pr, plate_t=0.05,
                  plate_offsets=(0.62, 0.675), collar_at=0.57)
    pm.box((0.0, -0.008, -0.06), (0.85, 0.008, 0.75), col=(0.085, 0.098, 0.12), spec=(0.15, 20.0))
    volt_arrow(pm, np.array([-0.92, pr + 0.02, float(bar_bot[2])]),
               np.array([-0.92, float(bar_top[1]), float(bar_top[2])]), strength=0.42)
    return FrameData(ps, pm, ["upper_back", "lats"], {"biceps": 0.38, "lower_back": 0.35, "rear_delts": 0.35},
                     fit_pts=np.array([bc + np.array([0.80, 0, 0]), bc - np.array([0.80, 0, 0])]),
                     cam_az=52, cam_el=18, glow=0.85 + 0.25 * t)


def ex23_db_row(rig, t):
    # One-hand dumbbell row supported with other knee & hand on flat bench:
    # Lifter sideways along bench (facing +Z forward along bench length, body leaning over bench with left hand & left knee on bench? Standard: facing along bench length +Z, left knee & left hand on bench at z left, right arm rowing).
    # Simpler iconic setup facing perpendicular to bench (+Z), right knee & right hand on bench top at side (x=0), bench runs along X!
    pad_y = 0.46
    # Pose body bent over side of bench (bench along X from x=-0.6..+0.6 at z=-0.32 behind lifter):
    # Let's orient lifter facing +X (parallel to bench length), left knee & left hand on bench, right leg on floor, right hand rows dumbbell.
    # Keep orientation simple: lifter faces +Z (forward), bench horizontal along Z from z=-0.75 to z=+0.55 at y=0.46:
    # Use prone-style support: left knee & left shin resting along bench top (knee at x=-0.13,z=-0.22,y=pad_y, foot at z=-0.55), left hand flat on bench front (x=-0.15,z=+0.38,y=pad_y), right foot on floor at (x=+0.28,z=-0.25).
    # Place pelvis & chest via sh_torso with spine leaning forward ~50deg from vertical so left hand reaches bench:
    ps = Pose(rig)
    # Lifter faces +Z along bench, body leaning forward ~62deg from vertical so left hand & left knee rest on bench pad_y=0.46:
    # Hip height above bench ~0.45m so pelvis around (0.06, pad_y+0.48, -0.10)
    lean = 58.0
    up_b, fr_b, fh = torso_lean_vecs(lean, [0.0, 0.0, 1.0])
    pel = np.array([0.06, pad_y + 0.50, -0.16])
    base_torso(ps, pel, up_b, fr_b, spine_flex=4.0, neck_flex=18.0, head_flex=10.0)
    # Left knee on bench pad at x=-0.13, z=-0.16 (on top of pad_y), left shin backward along pad; right foot on floor:
    # Use foot_floor/leg_ik: left knee on pad_y (knee pivot ~0.065 above pad -> knee_y = pad_y + 0.065)
    # Explicit leg IK with knee at target height? leg_ik takes ankle target; place left shin along pad from knee toward -Z (knee at x=-0.14, y=pad_y+0.07, z=-0.18 -> ankle at z=-0.55, y=pad_y+0.06):
    ps.leg_ik("L", ankle=np.array([-0.14, pad_y + 0.075, -0.58]), toe_dir=np.array([0, -0.1, -1.0]),
              sole_dir=np.array([0, -1.0, 0]), knee_pole=np.array([0, 1.0, -0.4]))
    # Right foot on floor out to the right (+X side) for stability:
    ps.foot_floor("R", ankle_xz=(0.42, -0.12), toe_dir=normalize(np.array([0.3, 0, 1.0])), sole_dir=UPW * -1,
                  floor_y=0.0, knee_pole=normalize(np.array([0.25, 0.2, 1.0])))
    # Left hand flat on bench front pad (palm on y=pad_y): find position reachable from left shoulder:
    shL = sh_pos(ps, "L")
    # Bench top left hand target near (x=shL[0], z=shL[2]+0.18) on pad_y using custom palm on pad (like palm_floor but floor_y=pad_y):
    ps.palm_floor("L", palm_xz=(shL[0], float(shL[2]) + 0.14), hand_dir=normalize(np.array([0, 0, 1.0])),
                  floor_y=pad_y, grip=0.04, elbow_pole=np.array([-0.4, 0.1, -0.8]))

    # Rowing right arm: t=0 dumbbell hanging straight down toward floor, t=1 pulled up to right hip/lat!
    # Since t=1 at end? Use convention t=0 start (bottom stretched) -> t=1 peak (rowed up):
    shR = sh_pos(ps, "R")
    # Bottom db position ~ straight below shoulder down toward floor (y~0.65 when shR_y~1.0):
    low = np.array([shR[0] + 0.05, shR[1] - 0.53, shR[2] + 0.03])
    high = np.array([shR[0] + 0.03, shR[1] - 0.08, shR[2] - 0.18])  # pulled back toward right hip
    gt = lerp(low, high, t)
    pn = normalize(np.array([-1.0, 0.2, 0.0]))  # palm faces inward toward bench/left (-X? check arm_lat_out)
    outR = arm_lat_out(ps, "R")
    pn = normalize(-outR)  # palm faces inward toward ribs (hammer-style neutral DB row — classic!)
    hd = normalize(lerp(np.array([0.0, -1.0, 0.1]), np.array([0.0, -0.25, -1.0]), t))
    ps.arm_ik("R", grip_target=gt, hand_dir=hd, palm_dir=pn, elbow_pole=np.array([0.5, 0.4, -0.85]), grip=1.0)

    pm = P.SceneMesh()
    # Bench along Z centered at x=-0.14? Should cover left knee/shin (z=-0.58) and left hand (z=shL_z+0.14) and right knee? Center pad at x=-0.08:
    # Draw a flat bench pad along Z spanning z from -0.85 to +0.60, centered laterally at x = -0.05:
    p_mid = np.array([-0.08, pad_y, -0.10])
    add_flat_pad(pm, p_mid, along_z=np.array([0.0, 0.0, 1.0]), normal_y=UPW, half_len=0.72, half_w=0.15, thick=0.065)
    # Re-center left knee slightly laterally on pad: left leg knee x is around hip x? Check left knee z lies on pad:
    dbs_pts = np.array(draw_db(pm, ps, "R", scale=1.05))
    volt_arrow(pm, low + np.array([0.22, 0.0, 0.0]), high + np.array([0.22, 0.0, 0.0]), strength=0.5)
    # Camera from right-side quarter so rowing arm, back & bench all visible:
    return FrameData(ps, pm, ["lats"], {"upper_back": 0.55, "biceps": 0.4}, fit_pts=dbs_pts,
                     cam_az=82, cam_el=20, glow=0.8 + 0.28 * t)


def ex24_chest_supported_db_row(rig, t):
    # Incline bench ~50 deg from vertical: lifter leans forward 50deg with belly/chest supported on inclined pad
    # tilted parallel to torso, head toward +Z uphill, feet on floor behind (-Z).
    ps = Pose(rig)
    lean = 50.0
    up_b, fr_b, fh = torso_lean_vecs(lean, [0.0, 0.0, 1.0])  # up=[0,0.64,0.77] up-forward, front=[0,-0.77,0.64] down-forward
    pel = np.array([0.0, 0.80, -0.32])
    base_torso(ps, pel, up_b, fr_b, spine_flex=-2.0, neck_flex=20.0, head_flex=12.0)
    legs_floor(ps, half_stance=0.16, fwd_L=-0.46, fwd_R=-0.46, fwd_hint=np.array([0, 0, 1.0]), center_xz=(0.0, float(pel[2])))
    shL, shR = sh_pos(ps, "L"), sh_pos(ps, "R")
    c_front_pt, d_front = chest_front_dist(ps)
    n_pad = normalize(-fr_b)  # normal out of incline pad top pointing up into lifter's belly/chest
    sh_mid = sh_mid_pt(ps)
    # Dumbbells hang outside lateral edges of pad below chest (x=+-0.30 lateral so clear of pad half-width 0.17):
    for s in ("L", "R"):
        out = arm_lat_out(ps, s)
        shp = sh_pos(ps, s)
        bot = shp + normalize(-UPW * 0.95 + out * 0.28) * 0.52
        top = shp + normalize(-up_b * 0.72 - UPW * 0.55 + out * 0.26) * 0.37
        gt = lerp(bot, top, t)
        pn = normalize(-out * 0.8 + n_pad * 0.45)
        hd = normalize(lerp(-UPW, normalize(-up_b - UPW * 0.4), t))
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pn, elbow_pole=normalize(out * 0.5 - up_b * 0.75), grip=1.0)

    pm = P.SceneMesh()
    up_pad_dir = normalize(up_b - np.dot(up_b, n_pad) * n_pad)
    x_pc = float(sh_mid[0])
    z_pc = float(0.5 * (pel[2] + sh_mid[2]) + 0.05)
    y_pc = float((np.dot(c_front_pt, n_pad) - x_pc * n_pad[0] - z_pc * n_pad[2]) / n_pad[1])
    pad_top_pt = np.array([x_pc, y_pc, z_pc])
    M.add_box_rot(pm, pad_top_pt - n_pad * 0.032, (0.16, 0.032, 0.48), axis_z=up_pad_dir, normal_y=n_pad, col=P.COL_PAD, spec=P.SPEC_PAD)
    for s_off in (-0.30, 0.28):
        pt = pad_top_pt + up_pad_dir * s_off - n_pad * 0.07
        h = max(0.1, pt[1])
        pm.box((pt[0], h * 0.5, pt[2]), (0.028, h * 0.5, 0.028), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((pt[0], 0.02, pt[2]), (0.30, 0.02, 0.05), col=P.COL_FRAME, spec=P.SPEC_METAL)
    fit_pts = draw_dbs_pair(pm, ps, scale=1.0)
    return FrameData(ps, pm, ["upper_back", "lats"], {"rear_delts": 0.45, "biceps": 0.38}, fit_pts=fit_pts,
                     cam_az=102, cam_el=22, glow=0.8 + 0.28 * t)


def ex25_seated_cable_row(rig, t):
    ps = Pose(rig)
    F = np.array([0.0, 0.0, 1.0])  # lifter faces +Z toward cable tower in front of them (pulley at z=+1.05, height 0.65m)
    # Sit on low platform/floor mat on gym floor (seated cable row lifter sits on low padded seat on floor frame, feet braced on angled footplates):
    floor_y = 0.0
    # Pose sitting on seat at seat_y=0.26 above floor:
    seat_y = 0.26
    seat_on_pad(ps, [0, seat_y, 0], F, lean_deg=4.0, neck_flex=6.0)
    # Legs extended forward along cable row rail with slight knee bend, feet braced on vertical footplates at z=+0.78:
    # Put ankles at z=+0.70 on low footrests (y=0.16) so feet soles face +F toward footplates!
    # Simpler: use legs_floor on low footrest platform top_y=0.12 at z=+0.62 with knees slightly bent: use leg_ik to ankle positions (+-0.15, 0.15, 0.66) and draw angled footplates at z=+0.80 in front of soles!
    for s in ("L", "R"):
        out = side_out_v(ps, s)
        ank = np.array([out[0] * 0.14, 0.15, 0.64])
        ps.leg_ik(s, ankle=ank, toe_dir=normalize(np.array([0, 0.55, 0.83])), sole_dir=normalize(np.array([0, 0.83, -0.55])),
                  knee_pole=normalize(UPW * 1.0 + F * 0.5))
    shm = sh_mid_pt(ps)
    # T=0 stretch forward (lean spine forward slightly via trunk? Torso already posed; move handles toward ankles for stretch and toward belly for pull!)
    gt_far = np.array([0.0, shm[1] - 0.14, shm[2] + 0.72])
    gt_close = np.array([0.0, shm[1] - 0.20, shm[2] + 0.22])
    gc_mid = lerp(gt_far, gt_close, t)
    # Hands grip a close-grip V bar centered at gc_mid along lateral latL:
    latL = latL_v(ps)
    gh = 0.13
    grip_on_line(ps, gc_mid, latL, gh, palm_n=normalize(UPW * 0.9 + F * 0.2),
                 hand_h=lambda s, gt: normalize(gc_mid - sh_pos(ps, s)),
                 pole_fn=lambda s, gt: normalize(arm_lat_out(ps, s) * 0.4 + UPW * 0.5 + ps.up_dir * (-0.4)), grip=1.0)
    # Make bar center match actual grips:
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    bar_center = 0.5 * (gL + gR)

    pm = P.SceneMesh()
    # Seated low platform rail along Z from z=-0.35 to z=+0.95 (low seat pad + footplates):
    # Seat box on ground frame (top at seat_y=0.26? lifter butt on seat_y -> draw seat box top at seat_y):
    # Lifters butt is around pelvis z=0 -> draw low seat pad top at seat_y centered under measured hips:
    hpel = ps.pelvis_pos
    seat_c = np.array([hpel[0], seat_y, hpel[2] + 0.02])
    pm.box((seat_c[0], seat_y * 0.5, seat_c[2]), (0.20, seat_y * 0.5 - 0.03, 0.18), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((seat_c[0], seat_y - 0.02, seat_c[2]), (0.18, 0.02, 0.17), col=P.COL_PAD, spec=P.SPEC_PAD)
    # Footplates (angled boxes) in front of soles around ankles:
    for s in ("L", "R"):
        ank = ps.pb.pos(f"foot.{s}")
        # Footplate plane ~0.14m forward along +F of ankle:
        fp_c = np.array([ank[0], 0.12, ank[2] + 0.13])
        M.add_box_rot(pm, fp_c, (0.09, 0.10, 0.012), axis_z=np.array([0, 0.45, 0.89]), normal_y=F, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Low rail beam to front footplate crossbeam and cable tower 1.25m ahead (z=+1.30, behind bar in +Z so lifter faces tower!):
    # Note tower behind bar along +F (+Z is direction lifter faces -> tower in front of lifter at z=+1.25!):
    tz = 1.28
    pm.box((0.0, 0.06, 0.45), (0.05, 0.03, 0.85), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 0.65, tz), (0.04, 0.65, 0.04), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 0.025, tz - 0.12), (0.22, 0.025, 0.32), col=P.COL_FRAME, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([0.0, 0.05, tz + 0.16]), n_plates=9)
    pulley = np.array([0.0, 0.74, tz - 0.06])
    pm.cylinder(pulley + np.array([-0.03, 0, 0]), pulley + np.array([0.03, 0, 0]), 0.045, 0.045, segs=16, col=(0.2, 0.22, 0.26))
    # Handle bar along lateral line between gL and gR:
    bline = normalize(gL - gR)
    pm.cylinder(gL - bline * 0.10, gR + bline * 0.10, 0.014, 0.014, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
    P.cable_line(pm, pulley, bar_center, col=(0.55, 0.58, 0.64), radius=0.0042)
    volt_arrow(pm, np.array([-0.38, shm[1] - 0.16, gt_far[2]]), np.array([-0.38, shm[1] - 0.18, gt_close[2]]), strength=0.5)
    return FrameData(ps, pm, ["upper_back", "lats"], {"biceps": 0.45, "lower_back": 0.3},
                     fit_pts=np.array([bar_center]), cam_az=126, cam_el=20, glow=0.8 + 0.28 * t)


def ex26_tbar_row(rig, t):
    # T-bar row: bar hinged on floor behind lifter at pivot on floor (z=-0.95, y=0.12), free end with plates rises up toward lifter's chest!
    # Lifter straddles bar facing +Z (pivot behind at -Z, free plate end in front of chest along +Z? Standard T-bar row lifter faces free end (+Z), pivot behind hips at z=-0.85):
    piv = np.array([0.0, 0.10, -0.85])
    ps, fh = base_stand(rig, pelvis=[0, 0.88, -0.06], lean=52.0, fwd=[0, 0, 1],
                        spine_flex=4.0, neck_flex=18.0, head_flex=10.0)
    legs_floor(ps, half_stance=0.20, fwd_L=0.02, fwd_R=-0.02, fwd_hint=fh, knee_out=0.14)
    c_front, _ = chest_front_dist(ps)
    shm = sh_mid_pt(ps)
    # Bar axis runs from floor pivot behind lifter (-Z) up-forward toward chest underside:
    # Choose handle grip point on bar along segment from pivot toward chest-front point:
    # Bar end position (handle center at chest bottom or chest top) along line from pivot through target grip midpoint:
    # At t=0 bar lowered away from chest by 0.28m along direction away from chest (down & slightly back along -front), at t=1 bar touches belly!
    gc_mid_bot = c_front - UPW * 0.31 + fh * 0.04
    gc_mid_top = c_front + fh * 0.03 + UPW * 0.01
    gc_mid = lerp(gc_mid_bot, gc_mid_top, t)
    # Bar axis = from pivot to gc_mid (pointing forward-up along bar toward handle attachment ahead of hands):
    # Handles extend slightly PAST gc_mid along bar direction (toward front plates further along bar!):
    # In T-bar row, plates sit at END of bar and handles are just behind plates (closer to lifter). So draw plates further along (end_dir = normalize(gc_mid - piv)) at gc_mid + end_dir*0.22!
    end_dir = normalize(gc_mid - piv)
    latL = latL_v(ps)
    lat_h = normalize(np.array([latL[0], 0.0, latL[2]]))
    gh = 0.25
    # Neutral/parallel T-grip handles: palms face inward toward each other (-out) with knuckles along bar axis end_dir? Use grip_dirs_for_bar on perpendicular cross handle bars at gc_mid:
    # Simplest clean: two short parallel vertical/inward handles at gtL = gc_mid + lat_out_L*gh, gtR = ... with bar shaft passing through handle crossbar!
    gt_c = gc_mid + end_dir * 0.04
    # Grip handles along crossbar axis (parallel to bar end lateral handles): use overhand grip on crossbar along lat_h:
    grip_on_line(ps, gt_c, lat_h, gh, palm_n=normalize(ps.up_dir * -0.6 - UPW * 0.4),
                 hand_h=lambda s, gt: normalize(gt - sh_pos(ps, s)),
                 pole_fn=lambda s, gt: normalize(arm_lat_out(ps, s) * 0.4 - UPW * 0.2 + ps.up_dir * (-0.6)), grip=1.0)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    gcm = 0.5 * (gL + gR)
    end_dir = normalize(gcm - piv)

    pm = P.SceneMesh()
    # Bar shaft from pivot (floor hinge) through handle crossbar center to end sleeve with plates beyond hands:
    plate_c = gcm + end_dir * 0.34  # plates out in front of chest along bar (away from chest so plates don't hit lifter!)
    pm.cylinder(piv, gcm + end_dir * 0.88, 0.015, 0.015, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
    # Cross handle bar through hands at gcm (perpendicular to end_dir):
    h_ax = normalize(gL - gR)
    pm.cylinder(gL - h_ax * 0.12, gR + h_ax * 0.12, 0.014, 0.014, segs=14, col=P.COL_BAR_DARK, spec=P.SPEC_METAL)
    # Load plates on bar end (cylinders along end_dir):
    for off in (0.26, 0.305, 0.35):
        cc = gcm + end_dir * off
        pm.cylinder(cc - end_dir * 0.022, cc + end_dir * 0.022, 0.205, 0.205, segs=28, col=P.COL_PLATE, spec=P.SPEC_RUBBER)
        pm.torus(cc + end_dir * 0.023, end_dir, 0.175, 0.0035, col=VOLT * 0.5, n_major=26, n_minor=6)
    # Floor hinge pivot block & post at pivot (fixed in world):
    pm.box((piv[0], 0.06, piv[2] - 0.12), (0.08, 0.06, 0.22), col=P.COL_FRAME, spec=P.SPEC_METAL)
    volt_arrow(pm, gc_mid_bot + np.array([-0.48, 0, 0]), gc_mid_top + np.array([-0.48, 0, 0]), strength=0.5)
    fit_pts = np.array([gL, gR, plate_c + np.array([0, 0.2, 0]), plate_c - np.array([0, 0.2, 0])])
    return FrameData(ps, pm, ["upper_back", "lats"], {"biceps": 0.35, "lower_back": 0.35},
                     fit_pts=fit_pts, cam_az=-105, cam_el=20, glow=0.8 + 0.28 * t)


def ex27_machine_row(rig, t):
    # Seated chest-supported machine row: lifter sits facing +Z toward machine chest pad in front at z = chest_front + small gap; levers pull handles back toward ribs.
    ps = Pose(rig)
    F = np.array([0.0, 0.0, 1.0])
    seat_y = 0.46
    seat_on_pad(ps, [0, seat_y, 0], F, lean_deg=0.0, neck_flex=5.0)
    legs_floor(ps, half_stance=0.16, fwd_L=0.38, fwd_R=0.38, fwd_hint=F)
    shm = sh_mid_pt(ps)
    c_front, d_fr = chest_front_dist(ps)
    # Chest pad sits 3cm in front of chest skin along F (vertical pad plate supported from machine base):
    chest_pad_z = float(shm[2]) + d_fr + 0.03
    # Handles: t=0 extended forward toward machine (near chest pad forward by 0.30m), t=1 pulled back to beside lower ribs (slightly behind chest front):
    for s in ("L", "R"):
        out = arm_lat_out(ps, s)
        lat_off = out * 0.25
        gt_far = np.array([lat_off[0], shm[1] - 0.06, chest_pad_z + 0.30])
        gt_near = np.array([lat_off[0] + (c_front[0] - shm[0]), shm[1] - 0.14, float(shm[2]) + 0.08])
        gt = lerp(gt_far, gt_near, t)
        hd, pd = ps.grip_dirs_for_bar(UPW, palm_normal=normalize(-out * 0.8 + F * 0.6), hand_hint=normalize(ps.up_dir))
        # Simpler clean overhand/neutral grip on vertical handles: hand_dir along UPW (forearm vertical when pulling back), palm facing inward toward chest:
        ep = normalize(out * 0.55 - ps.up_dir * 0.6)
        ps.arm_ik(s, grip_target=gt, hand_dir=normalize(UPW - F * 0.25), palm_dir=normalize(-out), elbow_pole=ep, grip=1.0)

    pm = P.SceneMesh()
    # Machine seat (chair facing +Z toward chest pad — so backrest is NOT behind lifter on machine side? Machine chest-supported row lifter faces chest pad and backrest is the chest pad in front of them! Seat without rear backrest -> draw simple stool seat!)
    M.add_stool(pm, [float(shm[0]), seat_y, float(ps.pelvis_pos[2])], seat_w=0.38, seat_d=0.36)
    # Chest pad vertical cushion right in front of chest at chest_pad_z:
    pm.box((float(shm[0]), shm[1] - 0.02, chest_pad_z), (0.17, 0.20, 0.03), col=P.COL_PAD, spec=P.SPEC_PAD)
    pm.box((float(shm[0]), (shm[1] - 0.02) * 0.5, chest_pad_z + 0.12), (0.03, (shm[1] - 0.02) * 0.5, 0.03), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Lever arms & side pivots at front of machine on both sides (lever arms track from front pivot near (+-0.42, shm_y-0.05, chest_pad_z+0.22) to handles!):
    for s in ("L", "R"):
        out = arm_lat_out(ps, s)
        sgnx = out[0]
        gc = ps.grip_center(s)
        piv = np.array([float(shm[0]) + sgnx * 0.42, shm[1] - 0.16, chest_pad_z + 0.34])
        pm.box((piv[0], piv[1] * 0.5, piv[2]), (0.028, piv[1] * 0.5, 0.028), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder(piv, gc, 0.02, 0.02, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Handle grip rod along UPW inside hand:
        pm.cylinder(gc - UPW * 0.09, gc + UPW * 0.09, 0.014, 0.014, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([float(shm[0]) + 0.56, 0.05, chest_pad_z + 0.42]), n_plates=8)
    return FrameData(ps, pm, ["upper_back", "lats"], {"biceps": 0.4, "rear_delts": 0.35},
                     cam_az=-62, cam_el=18, glow=0.8 + 0.28 * t)


def ex28_straight_arm_pulldown(rig, t):
    # Standing facing cable tower (+Z); arms straight-ish pull bar from overhead-front down to thighs in arc:
    ps, fh = base_stand(rig, pelvis=[0, 0.935, -0.10], lean=10.0, fwd=[0, 0, 1], spine_flex=5.0, neck_flex=6.0)
    legs_floor(ps, half_stance=0.15, fwd_L=0.06, fwd_R=-0.08)
    shm = sh_mid_pt(ps)
    # Bar arc around shoulder pivot (radius R = 0.50m from shoulder along arm line):
    # t=0 bar out in front overhead-ish (angle theta=115deg forward from straight down: sin/cos in (UPW, fh) plane), t=1 bar down at thighs (theta ~ 22deg in front of hips):
    th = np.deg2rad(lerp(112.0, 20.0, t))  # angle from -UPW toward +fh? At th=112 -> dir = cos(112)*(-UPW)+sin(112)*fh -> slightly UP & forward! At th=20 -> mostly -UPW (down) and forward sin20:
    # Define arm direction from shoulder: dir = -cos(th_from_horiz)*? Use elevation angle alpha above straight-down:
    # At start bar is above shoulder height out in front (alpha=115deg from straight down: -UPW*cos115 = +0.42 UPW, fh*sin115 = +0.91 forward!). At end alpha=15deg (hanging near thighs slightly forward).
    al = np.deg2rad(lerp(112.0, 16.0, t))
    dir_s2g = normalize(-UPW * np.cos(al) + fh * np.sin(al))
    gt_c = shm + dir_s2g * 0.52
    # Bar along lateral axis perpendicular to fh:
    latL = latL_v(ps)
    bL = normalize(np.array([latL[0], 0.0, latL[2]]))
    gh = 0.28
    grip_on_line(ps, gt_c, bL, gh, palm_n=lambda s, gt: normalize(ps.front_dir * 0.6 - UPW * 0.6),
                 hand_h=lambda s, gt: normalize(gt - sh_pos(ps, s)),
                 pole_fn=lambda s, gt: normalize(arm_lat_out(ps, s) * 0.2 - UPW * 0.3 - fh * 0.4), grip=1.0)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    bc = 0.5 * (gL + gR)

    pm = P.SceneMesh()
    draw_latbar_clean(pm, bc, bL, half=0.42)
    # Cable tower in front of lifter along +fh (+Z): pulley high at (0, 2.30, z_sh + 0.95), column at z_sh + 1.18:
    tz = float(shm[2]) + 1.15
    pm.box((0.0, 1.16, tz), (0.035, 1.16, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 0.025, tz - 0.12), (0.22, 0.025, 0.36), col=P.COL_FRAME, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([0.0, 0.05, tz + 0.15]), n_plates=9)
    pulley = np.array([0.0, 2.28, tz - 0.12])
    pm.cylinder((0.0, 2.28, tz), pulley, 0.026, 0.026, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    P.cable_line(pm, pulley, bc, col=(0.55, 0.58, 0.64), radius=0.0042)
    # Motion arc arrow beside bar:
    volt_arrow(pm, shm + np.array([-0.52, 0.25, 0.42]), np.array([-0.52, float(shm[1] - 0.35), float(shm[2] + 0.38)]), strength=0.5)
    return FrameData(ps, pm, ["lats"], {"triceps": 0.3, "upper_back": 0.3},
                     fit_pts=np.array([bc + bL * 0.5, bc - bL * 0.5, pulley]), cam_az=72, cam_el=14,
                     glow=0.8 + 0.28 * t)


def ex29_deadlift(rig, t):
    ps = Pose(rig)
    plate_r = 0.215
    lean = lerp(78.0, 3.0, t)
    pel = lerp(np.array([0.0, 0.70, -0.34]), np.array([0.0, 0.935, -0.06]), t)
    up_b, fr_b, fh = torso_lean_vecs(lean, [0.0, 0.0, 1.0])
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp(8.0, 0.0, t), chest_flex=lerp(4.0, 0.0, t),
               neck_flex=lerp(-8.0, 0.0, t), head_flex=lerp(-8.0, 0.0, t))
    legs_floor(ps, half_stance=0.17, fwd_L=0.0, fwd_R=0.0, floor_y=0.0, fwd_hint=np.array([0, 0, 1.0]),
               center_xz=(0.0, -0.12), knee_out=0.18)
    # Bar center: on floor at y=plate_r at t=0 (over mid-foot z=0.0), to front of thighs at t=1:
    bar_bot = np.array([0.0, plate_r, 0.02])
    bar_top = np.array([0.0, 0.865, 0.10])
    bar_c = lerp(bar_bot, bar_top, t)
    b_ax = np.array([1.0, 0.0, 0.0])
    gh = 0.31
    for s in ("L", "R"):
        # Pick side on bar matching shoulder x sign relative to bar center:
        shx = sh_pos(ps, s)[0]
        sgn = 1.0 if shx > 0 else -1.0
        gt = np.array([sgn * gh, bar_c[1], bar_c[2]])
        # Overhand pronated DL grip: palms face toward legs/body (-Z is toward lifter? lifter faces +Z, thighs are in -Z? Lifter's front is +Z (+fh), thighs front at +Z; hands hang in front of shins/thighs so palms face lifter's legs along -fh (-Z)!):
        pn = normalize(np.array([0.0, 0.0, -1.0]) + UPW * 0.15)
        hd = normalize(np.array([0.0, -1.0, 0.35]) if t < 0.5 else np.array([0.0, -1.0, 0.12]))
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=pn, hand_hint=hd)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd,
                  elbow_pole=np.array([sgn * 0.25, 0.0, -1.0]), grip=1.0)

    pm = P.SceneMesh()
    # Draw bar centered on actual grips along their line so hands wrap exact bar, with standard DL plates:
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    bc = 0.5 * (gL + gR)
    # Keep bar strictly along world X horizontal:
    P.add_barbell(pm, bc, axis=b_ax, half_len=1.0, plate_r=plate_r, plate_t=0.05,
                  plate_offsets=(0.64, 0.695), collar_at=0.58)
    volt_arrow(pm, np.array([-0.88, plate_r, 0.02]), np.array([-0.88, 0.87, 0.08]), strength=0.42)
    return FrameData(ps, pm, ["hamstrings", "glutes", "lower_back"],
                     {"quads": 0.45, "traps": 0.4, "forearms": 0.4},
                     fit_pts=np.array([bc + b_ax * 0.82, bc - b_ax * 0.82]), cam_az=46, cam_el=16,
                     glow=0.85 + 0.25 * t)


def ex30_back_ext(rig, t):
    import common3d as C
    pad_y = 0.86
    ps = Pose(rig)
    up_pel = np.array([0.0, np.sin(np.deg2rad(6.0)), np.cos(np.deg2rad(6.0))])
    front_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_pel) * up_pel)
    pel = np.array([0.0, pad_y + 0.11, -0.07])
    sflex = lerp(64.0, -4.0, t)
    base_torso(ps, pel, up_pel, front_b, spine_flex=sflex, chest_flex=lerp(10.0, 0.0, t),
               neck_flex=lerp(12.0, 6.0, t), head_flex=lerp(10.0, 4.0, t))
    # Fixed ankle positions on roman chair rollers behind hip pad (legs constant relative to fixed ankles):
    for s in ("L", "R"):
        hx = ps.pb.pos(f"thigh.{s}")[0]
        ps.leg_ik(s, ankle=np.array([hx, pad_y + 0.02, -0.76]), toe_dir=np.array([0, -0.35, -1.0]),
                  sole_dir=np.array([0, -0.95, 0.3]), knee_pole=UPW)

    # Hands resting on lower back/sacrum on dorsal side of hinged torso (classic Roman chair hold):
    hip_m = 0.5 * (ps.pb.pos("thigh.L") + ps.pb.pos("thigh.R"))
    sh_m = C.sh_mid(ps)
    spine_u = normalize(sh_m - hip_m)
    dorsal = normalize(-ps.front_dir)
    lm = hip_m + spine_u * 0.14
    skin_pos = ps.pb.skin()[0]
    lat_l = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    rel = skin_pos - lm
    near = skin_pos[(np.abs(rel @ spine_u) < 0.08) & (np.abs(rel @ lat_l) < 0.08)]
    sd = float(np.percentile((near - lm) @ dorsal, 90)) if len(near) > 5 else 0.11
    gt_c = lm + dorsal * (sd + 0.028)
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        lat_sgn = float(np.dot(out_s, lat_l))
        gt = gt_c + lat_l * (lat_sgn * 0.055)
        hd_h = normalize(spine_u * 0.65 + out_s * 0.25)
        C.arm_to(ps, s, gt, pn=-dorsal, hd_hint=hd_h, b_ax=None,
                 pole=normalize(out_s * 0.9 + dorsal * 0.3), grip=0.4, wrist_max=0.49)

    pm = P.SceneMesh()
    # Fixed Roman chair frame: hip pad at pad_y (fixed) + steel support legs & base rails to floor y=0!
    pad_c_top = np.array([0.0, pad_y, -0.12])
    add_flat_pad(pm, pad_c_top, along_z=np.array([0.0, 0.0, 1.0]), normal_y=UPW, half_len=0.15, half_w=0.19, thick=0.065)
    # Steel frame under hip pad and angled main beam to ankle frame (fixed points -> fixed over t):
    pm.cylinder((0.0, pad_y - 0.10, 0.02), (0.0, 0.12, -0.86), 0.035, 0.035, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    for sx in (-0.17, 0.17):
        pm.cylinder((sx, 0.02, -0.04), (sx, pad_y - 0.09, -0.04), 0.024, 0.024, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx, pad_y - 0.08, -0.12), (sx * 1.7, 0.35, -0.76), 0.022, 0.022, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx * 1.7, 0.02, -0.86), (sx * 1.7, pad_y + 0.13, -0.76), 0.024, 0.024, segs=12,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sx * 1.7, 0.02, -0.44), (0.035, 0.02, 0.42), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((-0.30, pad_y - 0.09, 0.0), (0.30, pad_y - 0.09, 0.0), 0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Fixed ankle rollers clamping ankles (ankles are fixed at z=-0.76, y=pad_y+0.02 because hip is fixed & ankle fixed):
    lat_c = np.array([1.0, 0.0, 0.0])
    for s in ("L", "R"):
        ank_p = ps.pb.pos(f"foot.{s}")  # fixed joint pos (ankle target fixed & reachable)
        ank_x, ank_y, ank_z = float(ank_p[0]), float(pad_y + 0.02), float(ank_p[2])
        for dy in (-0.065, 0.075):
            rc = np.array([ank_x, ank_y + dy, ank_z - 0.01])
            pm.cylinder(rc - lat_c * 0.075, rc + lat_c * 0.075, 0.035, 0.035, segs=16, col=P.COL_PAD, spec=P.SPEC_PAD)
    # Measure real fixed ankle mid so rollers sit right on ankles (legs fixed? torso flex changes hip->ankle slightly via leg_ik, ankle is FIXED target so ankle joint stays fixed!):
    return FrameData(ps, pm, ["lower_back"], {"glutes": 0.35, "hamstrings": 0.3},
                     cam_az=68, cam_el=38, glow=0.85 + 0.25 * t)


FAM1 = {
    0: ex0, 1: ex1, 2: ex2, 3: ex3, 4: ex4, 5: ex5_machine_chest_press,
    6: ex6_db_fly, 7: ex7, 8: ex8, 9: ex9_pec_deck, 10: ex10, 11: ex11,
    12: ex12, 13: ex13_chest_dip, 14: ex14, 15: ex15_pullover,
    16: ex16, 17: ex17, 18: ex18, 19: ex19, 20: ex20,
    21: ex21, 22: ex22, 23: ex23_db_row, 24: ex24_chest_supported_db_row,
    25: ex25_seated_cable_row, 26: ex26_tbar_row, 27: ex27_machine_row,
    28: ex28_straight_arm_pulldown, 29: ex29_deadlift, 30: ex30_back_ext,
}

if __name__ == "__main__":
    print("FAM1 count:", len(FAM1))
