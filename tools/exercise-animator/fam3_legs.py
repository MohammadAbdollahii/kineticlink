"""FAM3 — Legs, Glutes & Calves exercises (indices 64..96 of exercises.json).

Convention: fn(rig, t) with t in [0, 1], t=0 = start/stretch/bottom, t=1 = peak/lockout.
Production loops via loop_u (0 -> 1 -> 0), so motion and props must be smooth & periodic in t.
"""
from __future__ import annotations

import math
import numpy as np

from engine import normalize
from poses import Pose, rot_axis
from poseutil import base_torso, torso_on_pad, seat_on_pad, overhand_bar_grip
from scene_kit import UPW, VOLT, sh_torso, hip_latL
import props as P
import machines as M
import common3d as C
import fam_util as U
from fam34_util import (
    sgn_side, mat_slab, basis_from_normal_normal, pad_between, flat_wall, foot_on_plane,
    leg_dirs, planar_arm_fk, hinge_thigh_shin, draw_bb_along_grips, fd, arms_down_relaxed,
    squat_pose, lerp_num, get_fixed_cache,
)




def _connect_stack_base(pm, x, z, target_z, y=0.06):
    """Fixed low steel chassis bar connecting a freestanding weight stack to the machine frame."""
    pm.cylinder((x, y, z), (x, y, target_z), 0.028, 0.028, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((x, 0.016, (z + target_z) * 0.5), (0.05, 0.016, abs(target_z - z) * 0.52), col=P.COL_FRAME, spec=P.SPEC_METAL)

def _lat_vec_for(ps, F_h):
    """Unit horizontal vector pointing toward lifter's character-left side."""
    lat = normalize(np.cross(UPW, normalize(F_h)))
    hl = hip_latL(ps)
    if np.dot(lat, hl) < 0:
        lat = -lat
    return lat


def _trap_bar_hands(ps, gh=0.34):
    bc, latL, up_s, fr_s = U.back_squat_bar(ps)
    # Keep bar shelf slightly higher on upper traps:
    bc = bc + up_s * 0.012
    overhand_bar_grip(ps, bc, latL, grip_half=gh,
                      palm_hint=normalize(fr_s * 0.25 - up_s * 0.9),
                      hand_hint=normalize(fr_s * 0.4 + up_s * 0.7),
                      elbow_pole_fn=lambda s, gt, hd, pd: normalize(C.out_lat(ps, s) * 0.85 - up_s * 0.45 + fr_s * 0.15))
    return bc, latL


def _draw_fixed_rack(pm, z_bar=-0.14, x_up=0.86, h_up=1.95):
    """Fixed open squat/power rack uprights & floor runners well clear of lifter."""
    for sgn in (-1.0, 1.0):
        x = sgn * x_up
        pm.box((x, h_up * 0.5, z_bar), (0.035, h_up * 0.5, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((x, 0.02, z_bar + 0.22), (0.055, 0.02, 0.52), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # J-cup shelf fixed partway up (unused parking hook visual):
        pm.box((x * 0.86, 1.32, z_bar), (0.06, 0.035, 0.04), col=P.COL_BAR_DARK, spec=P.SPEC_METAL)


# ---------------------------------------------------------------------------
# 64..67 Squat variations
# ---------------------------------------------------------------------------

def ex64(rig, t):
    ps = squat_pose(rig, t, bottom_pel_y=0.625, top_pel_y=0.935, lean_low=28.0, lean_high=6.0,
                    pel_z_low=-0.09, pel_z_high=-0.02, half_stance=0.21)
    _trap_bar_hands(ps, gh=0.34)
    pm = P.SceneMesh()
    fit, _ = draw_bb_along_grips(pm, ps, plate_r=0.21, half_wanted=1.05)
    _draw_fixed_rack(pm, z_bar=-0.22)
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.35, "adductors": 0.3, "lower_back": 0.3},
              fit=fit, az=36, el=13, glow=0.88 + 0.22 * t)


def ex65(rig, t):
    ps = squat_pose(rig, t, bottom_pel_y=0.635, top_pel_y=0.935, lean_low=18.0, lean_high=4.0,
                    pel_z_low=-0.05, pel_z_high=-0.02, half_stance=0.20)
    up_s = ps.up_dir
    fr_h = normalize(np.array([ps.front_dir[0], 0.0, ps.front_dir[2]]), (0.0, 0.0, 1.0))
    shL, shR = ps.pb.pos("upper_arm.L"), ps.pb.pos("upper_arm.R")
    shm = 0.5 * (shL + shR)
    # Bar resting right on front delt shelf (close to chest/clavicles, not out in space):
    bar_c = shm + fr_h * 0.105 + up_s * 0.01
    b_lat = normalize(shL - shR)
    for s in ("L", "R"):
        shs = ps.pb.pos(f"upper_arm.{s}")
        sgn_lat = 1.0 if np.dot(shs - shm, b_lat) >= 0 else -1.0
        gt = bar_c + b_lat * (sgn_lat * 0.27)
        # Fingers point UP along torso up_s wrapping bar on delts -> wrist stays BELOW bar so elbows bend ~90 deg:
        hd = normalize(up_s * 0.95 + fr_h * 0.25)
        pn = normalize(-fr_h * 0.85 + up_s * 0.25)  # palms facing chest/bar
        # Use arm_ik with explicit hand_dir & palm_dir so wrist sits naturally under bar:
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pn,
                  elbow_pole=normalize(fr_h * 1.1 + up_s * 0.35 + b_lat * (sgn_lat * 0.2)), grip=0.9)
    pm = P.SceneMesh()
    fit, _ = draw_bb_along_grips(pm, ps, plate_r=0.205, half_wanted=1.0)
    _draw_fixed_rack(pm, z_bar=-0.35)
    return fd(ps, pm, ["quads"], {"glutes": 0.5, "abs": 0.35},
              fit=fit, az=36, el=14, glow=0.88 + 0.22 * t)


def ex66(rig, t):
    ps = squat_pose(rig, t, bottom_pel_y=0.625, top_pel_y=0.935, lean_low=22.0, lean_high=6.0,
                    pel_z_low=-0.07, pel_z_high=-0.02, half_stance=0.215)
    up_s = ps.up_dir
    fr_h = normalize(np.array([ps.front_dir[0], 0.0, ps.front_dir[2]]), (0.0, 0.0, 1.0))
    latL = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    shm = C.sh_mid(ps)
    # Kettlebell handle held at UPPER CHEST level (~sternum height), bell hanging just in front of chest (not groin):
    handle_c = shm - up_s * 0.05 + fr_h * 0.21
    for s in ("L", "R"):
        shs = ps.pb.pos(f"upper_arm.{s}")
        sgn_lat = 1.0 if np.dot(shs - shm, latL) >= 0 else -1.0
        gt = handle_c + latL * (sgn_lat * 0.068)
        # Cup the handle sides with palms facing inward toward handle, thumbs on top:
        out = C.out_lat(ps, s)
        pn = normalize(-out * 0.85 + fr_h * 0.25)
        hd_h = normalize(up_s * 0.9 - out * 0.2)
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd_h, b_ax=latL,
                 pole=normalize(out * 0.75 - UPW * 0.65 + fr_h * 0.15), grip=0.85)
    pm = P.SceneMesh()
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    # Bell hangs straight down from handle (use world -UPW for gravity so bell doesn't swing sideways on hinge):
    bell_dir = normalize(-UPW * 0.92 - fr_h * 0.15)
    C.goblet_kb(pm, gL, gR, bell_dir=bell_dir, handle_half=0.10)
    return fd(ps, pm, ["quads", "glutes"], {"adductors": 0.25, "abs": 0.3},
              az=32, el=12, glow=0.88 + 0.22 * t)


def ex67(rig, t):
    # Fixed plyo box behind lifter (top at y=0.50, spans z in [-0.62, -0.10]).
    box_h = 0.50
    box_cz = -0.36
    ps = squat_pose(rig, t, bottom_pel_y=0.63, top_pel_y=0.935, lean_low=24.0, lean_high=5.0,
                    pel_z_low=-0.14, pel_z_high=0.06, half_stance=0.215, cxz=(0.0, 0.10))
    _trap_bar_hands(ps, gh=0.34)
    pm = P.SceneMesh()
    P.add_box_platform(pm, (0.0, box_cz), height=box_h, size=(0.68, 0.52))
    fit, _ = draw_bb_along_grips(pm, ps, plate_r=0.205, half_wanted=1.0)
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.4, "adductors": 0.25},
              fit=fit, az=38, el=13, glow=0.88 + 0.22 * t)


# ---------------------------------------------------------------------------
# 68 Hack Squat & 69 Leg Press & 95 Leg Press Calf Raise
# ---------------------------------------------------------------------------

def _sled_basis():
    ang = math.radians(42.0)
    H = np.array([0.0, math.sin(ang), -math.cos(ang)])   # hips -> shoulders along sled rails (-Z, +Y)
    Pn = np.array([0.0, math.cos(ang), math.sin(ang)])   # normal out of back pad toward chest
    Bn, Xn, _, _ = basis_from_normal_normal(Pn, H)
    # Ensure Xn points toward character left consistent with lifter on back:
    # torso_on_pad sets L_dir = cross(up=H, front=Pn):
    lat_left = normalize(np.cross(H, Pn))
    lat_sled = lat_left if np.dot(Xn, lat_left) >= 0 else -lat_left
    return H, Pn, lat_sled


def ex68(rig, t):
    """Hack squat: FIXED footplate sled at bottom-front, lifter + back pad SLIDES along fixed inclined rails H.
    At t=1 (lockout) lifter at p_s_top with legs nearly straight; at t=0 sled slid down toward fixed footplate."""
    H, Pn, _ = _sled_basis()
    cache = get_fixed_cache(rig)
    key = "hack68_fixed_v2"
    if key not in cache:
        p_s_top = np.array([0.0, 0.78, -0.36])  # sled backrest anchor point at lockout (same as ex69 pad_pt)
        # Fixed footplate plane top center (on plane normal H at offset d=0.88 along -H from p_s_top):
        fp_c_top = p_s_top - H * 0.88 + Pn * 0.13
        # Reference lifter hips at top to match each side's lateral direction:
        ps_ref = Pose(rig)
        torso_on_pad(ps_ref, p_s_top, H, Pn, mode="supine", spine_flex=0.0, neck_flex=7.0, head_flex=4.0)
        hip_m = C.hip_mid(ps_ref)
        anc_map = {}
        for s in ("L", "R"):
            sv = ps_ref.pb.pos(f"thigh.{s}") - hip_m
            lat_ref = np.array([1.0, 0.0, 0.0])  # horizontal world X lateral for this 42-deg plane
            sdir = lat_ref if np.dot(sv, lat_ref) >= 0 else -lat_ref
            anc_map[s] = fp_c_top + sdir * 0.155  # point ON fixed footplate plane (lat_ref is perp to H)
        cache[key] = (p_s_top, fp_c_top, anc_map["L"], anc_map["R"])
    p_s_top, fp_c_top, ancL, ancR = cache[key]
    p_s = p_s_top - H * (0.26 * (1.0 - float(t)))  # lifter slides along rails -H to bottom at t=0, back up to p_s_top at t=1

    ps = Pose(rig)
    torso_on_pad(ps, p_s, H, Pn, mode="supine", spine_flex=0.0, chest_flex=0.0, neck_flex=7.0, head_flex=4.0)
    foot_on_plane(ps, "L", ancL, H, toe_dir=Pn, knee_pole=Pn)
    foot_on_plane(ps, "R", ancR, H, toe_dir=Pn, knee_pole=Pn)

    pm = P.SceneMesh()
    lat_abs = np.array([1.0, 0.0, 0.0])
    Bsh, _, _, _ = basis_from_normal_normal(Pn, H)
    Bfp, _, _, _ = basis_from_normal_normal(H, Pn)

    # FIXED footplate box (top surface on plane through fp_c_top normal H):
    pm.box(fp_c_top - H * 0.03, (0.37, 0.03, 0.31), col=(0.14, 0.16, 0.20), rot=Bfp, spec=(0.3, 40.0))
    # Fixed inclined rails along H (sled slides along them): offset lateral +-0.38 and slightly behind pad plane (-Pn*0.15):
    for sgn in (-1.0, 1.0):
        r_a = p_s_top - H * 0.72 + lat_abs * (sgn * 0.39) - Pn * 0.15
        r_b = p_s_top + H * 0.96 + lat_abs * (sgn * 0.39) - Pn * 0.15
        pm.cylinder(r_a, r_b, 0.028, 0.028, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
        for rp in (r_a, r_b):
            rx, ry, rz = float(rp[0]), float(rp[1]), float(rp[2])
            hh = max(0.06, ry - 0.02)
            pm.box((rx, hh * 0.5, rz), (0.03, hh * 0.5, 0.03), col=P.COL_FRAME, spec=P.SPEC_METAL)
            pm.box((rx, 0.015, rz), (0.08, 0.015, 0.20), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Footplate fixed struts connecting footplate to fixed rails (all fixed points!):
        pm.cylinder(fp_c_top + lat_abs * (sgn * 0.31) - H * 0.03,
                    p_s_top - H * 0.68 + lat_abs * (sgn * 0.39) - Pn * 0.14,
                    0.026, 0.026, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)

    # MOVING sled backrest pad (top plane = plane through p_s normal Pn so lifter back rests on it!):
    pad_between(pm, p_s - H * 0.12, p_s + H * 0.96, width=0.35, thick=0.08, normal_dir=Pn, leg_floor_y=None)
    # Shoulder pads & handles riding on moving sled (offsets along H from p_s):
    for s in ("L", "R"):
        sv = ps.pb.pos(f"upper_arm.{s}") - C.sh_mid(ps)
        sdir = np.array([1.0, 0.0, 0.0]) if sv[0] >= 0 else np.array([-1.0, 0.0, 0.0])
        sh_pad_c = p_s + H * 0.50 + Pn * 0.05 + sdir * 0.235
        pm.box(sh_pad_c, (0.058, 0.038, 0.085), col=P.COL_PAD, rot=Bsh, spec=P.SPEC_PAD)
        # Grab handle on sled near shoulder pad:
        h0 = p_s + H * 0.30 + Pn * 0.06 + sdir * 0.24
        h1 = h0 + Pn * 0.12 + H * 0.05
        pm.cylinder(h0, h1, 0.013, 0.013, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(h0 - Pn * 0.11 - H * 0.05, h0, 0.016, 0.016, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        gt = 0.5 * (h0 + h1) + Pn * 0.012
        C.arm_to(ps, s, gt, pn=normalize(Pn * 0.4 - H * 0.5), hd_hint=sdir, b_ax=H,
                 pole=normalize(sdir * 0.85 - Pn * 0.15), grip=0.85)
        # Slide shoes on fixed rails at +-0.39 connected rigidly to sled back:
        rail_c = np.array([sdir[0] * 0.39, 0.0, 0.0]) + np.array([p_s[0], p_s[1], p_s[2]]) - Pn * 0.15 + H * 0.42
        pm.box(rail_c, (0.033, 0.04, 0.065), col=P.COL_FRAME, rot=Bsh, spec=P.SPEC_METAL)
        pm.cylinder(rail_c, p_s + H * 0.42 - Pn * 0.08 + sdir * 0.19, 0.02, 0.02, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Under-pad sled spine beam:
    pm.box(p_s + H * 0.42 - Pn * 0.11, (0.06, 0.03, 0.45), col=P.COL_FRAME, rot=Bsh, spec=P.SPEC_METAL)

    fit = np.array([fp_c_top + np.array([0.37, 0, 0]), fp_c_top - np.array([0.37, 0, 0])])
    return fd(ps, pm, ["quads"], {"glutes": 0.45, "adductors": 0.2}, fit=fit, az=54, el=16, glow=0.88 + 0.22 * t)




def _legpress_fixed_refs(rig):
    cache = get_fixed_cache(rig)
    key = "legpress69_refs"
    if key not in cache:
        H, Pn, latL_f = _sled_basis()
        pad_pt = np.array([0.0, 0.78, -0.36])   # fixed backrest pad point right under lifter's pelvis
        ps_ref = Pose(rig)
        torso_on_pad(ps_ref, pad_pt, H, Pn, mode="supine", spine_flex=0.0, neck_flex=6.0)
        hip_ref = C.hip_mid(ps_ref)
        # Fixed handles on backrest frame near shoulders:
        sh_mid_ref = C.sh_mid(ps_ref)
        cache[key] = (H, Pn, latL_f, pad_pt, hip_ref, sh_mid_ref)
    return cache[key]


def ex69(rig, t):
    """45-degree Leg Press: lifter & seat/backrest FIXED, footplate sled slides along fixed rails H."""
    H, Pn, latL_f, pad_pt, hip_ref, sh_mid_ref = _legpress_fixed_refs(rig)
    ps = Pose(rig)
    torso_on_pad(ps, pad_pt, H, Pn, mode="supine", spine_flex=0.0, chest_flex=0.0, neck_flex=7.0, head_flex=4.0)
    # Footplate plane offset along -H from pad_pt (t=0 close -> deep knees, t=1 extended -> straightish legs):
    d_fp = lerp_num(0.62, 0.88, t)
    fp_c_top = pad_pt - H * d_fp + Pn * 0.13  # point on footplate top surface (offset +Pn*0.13 tangent to plane!)
    # Ankle anchors along lateral X relative to center (plane point for each side):
    lat_plate = latL_f  # unit lateral perpendicular to H
    for s in ("L", "R"):
        sv = ps.pb.pos(f"thigh.{s}") - hip_ref
        sdir = lat_plate if np.dot(sv, lat_plate) >= 0 else -lat_plate
        anc_s = fp_c_top + sdir * 0.155
        foot_on_plane(ps, s, anc_s, H, toe_dir=Pn, knee_pole=normalize(Pn + sdir * 0.12))

    # Hands grip FIXED side handles mounted on the fixed backrest assembly:
    pm = P.SceneMesh()
    pad_between(pm, pad_pt - H * 0.12, pad_pt + H * 0.96, width=0.35, thick=0.08, normal_dir=Pn, leg_floor_y=None)
    B_pad, Xp, Yp, Zp = basis_from_normal_normal(Pn, H)
    # Fixed steel frame for backrest + seat support to floor (all fixed):
    for sgn in (-1.0, 1.0):
        bx = pad_pt + np.array([sgn * 0.25, 0, 0])
        pm.cylinder(bx - H * 0.10 - Pn * 0.09, bx + H * 0.88 - Pn * 0.09, 0.028, 0.028, segs=12,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        for so in (0.08, 0.78):
            foot_p = bx + H * so - Pn * 0.10
            hx, hy, hz = float(foot_p[0]), float(foot_p[1]), float(foot_p[2])
            hh = max(0.06, hy)
            pm.box((hx, hy - hh * 0.5, hz), (0.026, hh * 0.5, 0.026), col=P.COL_FRAME, spec=P.SPEC_METAL)
            pm.box((hx, 0.015, hz), (0.06, 0.015, 0.18), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Fixed grab handles on backrest frame:
        h_base = pad_pt + H * 0.30 + Pn * 0.05 + np.array([sgn * 0.23, 0, 0])
        h_tip = h_base + Pn * 0.13 + H * 0.06
        pm.cylinder(h_base, h_tip, 0.012, 0.012, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(bx + H * 0.28 - Pn * 0.04, h_base, 0.016, 0.016, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    for s in ("L", "R"):
        sx_dir = np.array([1.0 if s == ("L" if ps.pb.pos("thigh.L")[0] > ps.pb.pos("thigh.R")[0] else "R") else -1.0, 0.0, 0.0])
        h_base = pad_pt + H * 0.30 + Pn * 0.05 + sx_dir * 0.23
        h_tip = h_base + Pn * 0.13 + H * 0.06
        gt = 0.5 * (h_base + h_tip)
        C.arm_to(ps, s, gt, pn=normalize(Pn * 0.5 + H * 0.3), hd_hint=normalize(Pn * 0.7 - H * 0.4),
                 b_ax=H, pole=normalize(sx_dir * 0.8 + Pn * 0.1), grip=0.85)

    # FIXED parallel sled rails along H outside lifter & below footplate range:
    for sgn in (-1.0, 1.0):
        r_a = pad_pt - H * 0.38 + np.array([sgn * 0.40, 0, 0]) - Pn * 0.06
        r_b = pad_pt - H * 1.22 + np.array([sgn * 0.40, 0, 0]) - Pn * 0.06
        pm.cylinder(r_a, r_b, 0.028, 0.028, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
        for rp in (r_a, r_b):
            rx, ry, rz = float(rp[0]), float(rp[1]), float(rp[2])
            hh = max(0.05, ry - 0.02)
            pm.box((rx, hh * 0.5, rz), (0.03, hh * 0.5, 0.03), col=P.COL_FRAME, spec=P.SPEC_METAL)
            pm.box((rx, 0.015, rz), (0.08, 0.015, 0.22), col=P.COL_FRAME, spec=P.SPEC_METAL)

    # MOVING footplate carriage (top surface passes through fp_c_top with normal H):
    Bfp, Xf, Yf, Zf = basis_from_normal_normal(H, Pn)
    thick_fp = 0.06
    pm.box(fp_c_top - H * (thick_fp * 0.5), (0.38, thick_fp * 0.5, 0.30), col=(0.14, 0.16, 0.20), rot=Bfp, spec=(0.3, 40.0))
    # Plate horns with weight plates riding on back of footplate (offset from fp_c_top along -H):
    for sgn in (-1.0, 1.0):
        horn0 = fp_c_top + np.array([sgn * 0.33, 0, 0]) - H * 0.05
        horn1 = fp_c_top + np.array([sgn * 0.68, 0, 0]) - H * 0.05
        pm.cylinder(horn0, horn1, 0.017, 0.017, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        for po in (0.52, 0.58):
            pc = fp_c_top + np.array([sgn * po, 0, 0]) - H * 0.05
            pm.cylinder(pc - np.array([sgn * 0.025, 0, 0]), pc + np.array([sgn * 0.025, 0, 0]), 0.20, 0.20,
                        segs=26, col=P.COL_PLATE, spec=P.SPEC_RUBBER, cap_col=P.COL_PLATE)
    # Slide carriages connecting footplate to fixed rails (rails at +-0.40 in X, -Pn*0.06 offset):
    for sgn in (-1.0, 1.0):
        car_c = fp_c_top + np.array([sgn * 0.40, 0, 0]) - Pn * 0.06 - H * 0.02
        pm.box(car_c, (0.032, 0.035, 0.05), col=P.COL_FRAME, spec=P.SPEC_METAL)

    fit = np.array([fp_c_top + np.array([0.64, 0, 0]), fp_c_top - np.array([0.64, 0, 0])])
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.25, "adductors": 0.25},
              fit=fit, az=50, el=15, glow=0.88 + 0.22 * t)


# ---------------------------------------------------------------------------
# 70 Bulgarian Split Squat, 71 Walking Lunge, 72 Reverse Lunge
# ---------------------------------------------------------------------------

def ex70(rig, t):
    bench_y = 0.42
    pm = P.SceneMesh()
    # Bench pad from z=-0.62 to z=-0.20 (under rear foot at z=-0.40 and slightly forward):
    pad_between(pm, np.array([0.0, bench_y, -0.64]), np.array([0.0, bench_y, -0.22]),
                width=0.32, thick=0.065, normal_dir=UPW, leg_floor_y=0.0)
    ps = Pose(rig)
    pel = np.array([0.0, lerp_num(0.69, 0.95, t), lerp_num(0.06, 0.10, t)])
    lean = lerp_num(18.0, 8.0, t)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=2.0, neck_flex=lerp_num(-4.0, 0.0, t))
    ps.foot_floor("L", ankle_xz=(0.16, 0.28), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.0, knee_pole=np.array([0.20, 0.5, 1.0]))
    # Rear foot R resting on bench with instep/laces on bench pad (sole tilted back-down onto bench at bench_y):
    # Use leg_ik with explicit rear ankle target just above bench pad and foot dorsum resting on y=bench_y:
    hipR = ps.pb.pos("thigh.R")
    rear_ank = np.array([float(hipR[0]), bench_y + 0.085, -0.40])
    ps.leg_ik("R", ankle=rear_ank, toe_dir=normalize(np.array([0.0, -0.55, 0.83])),
              sole_dir=normalize(np.array([0.0, 0.83, 0.55])), knee_pole=normalize(np.array([0.0, -0.3, 1.0])))
    # Measure rear foot sole skin min Y on bench & lower ankle target along Y so rear foot dorsum touches bench (lifts top of foot? sole vs dorsum):
    # Using foot_floor on bench with toes pointing forward-down toward lifter keeps shoe bottom ON bench cleanly:
    ps.foot_floor("R", ankle_xz=(-0.15, -0.38), toe_dir=normalize(np.array([0.0, -0.3, 1.0])),
                  sole_dir=normalize(np.array([0.0, -1.0, 0.3])), floor_y=bench_y,
                  knee_pole=normalize(np.array([-0.1, 0.2, 1.0])))
    C.curl_fk(ps, "L", elbow_flex=8.0, shoulder_flex=5.0, shoulder_abd=12.0, palm_mode="hammer", grip=0.85)
    C.curl_fk(ps, "R", elbow_flex=8.0, shoulder_flex=5.0, shoulder_abd=12.0, palm_mode="hammer", grip=0.85)
    C.draw_dbs_at(ps, pm, scale=1.0)
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.2, "adductors": 0.2},
              az=68, el=14, glow=0.9 + 0.2 * t)


def ex71(rig, t):
    pm = P.SceneMesh()
    mat_slab(pm, (0.0, -0.02), length=1.8, width=0.85, top_y=0.02)
    ps = Pose(rig)
    pel = np.array([0.0, lerp_num(0.71, 0.945, t), lerp_num(0.07, 0.0, t)])
    lean = lerp_num(14.0, 4.0, t)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=0.0, neck_flex=lerp_num(4.0, 0.0, t))
    ps.foot_floor("L", ankle_xz=(0.15, 0.34), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.02, knee_pole=np.array([0.17, 0.35, 1.0]))
    Rf = rot_axis(np.array([1.0, 0.0, 0.0]), 26.0)  # toes down slightly onto floor, heel lifted behind along -Z
    ps.foot_floor("R", ankle_xz=(-0.15, -0.36), toe_dir=normalize(Rf @ np.array([0.0, 0.0, 1.0])),
                  sole_dir=normalize(Rf @ np.array([0.0, -1.0, 0.0])), floor_y=0.02,
                  knee_pole=np.array([-0.13, 0.35, 1.0]))
    C.curl_fk(ps, "L", elbow_flex=8.0, shoulder_flex=3.0, shoulder_abd=13.0, palm_mode="hammer", grip=0.85)
    C.curl_fk(ps, "R", elbow_flex=8.0, shoulder_flex=3.0, shoulder_abd=13.0, palm_mode="hammer", grip=0.85)
    C.draw_dbs_at(ps, pm, scale=1.0)
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.25, "adductors": 0.2, "calves": 0.2},
              floor_y=0.0, az=58, el=14, glow=0.88 + 0.22 * t)


def ex72(rig, t):
    ps = Pose(rig)
    pel = np.array([0.0, lerp_num(0.68, 0.95, t), lerp_num(-0.04, 0.0, t)])
    lean = lerp_num(10.0, 2.0, t)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=0.0, neck_flex=0.0)
    ps.foot_floor("L", ankle_xz=(0.16, 0.26), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.02, knee_pole=np.array([0.18, 0.4, 1.0]))
    Rf = rot_axis(np.array([1.0, 0.0, 0.0]), 30.0)
    ps.foot_floor("R", ankle_xz=(-0.15, -0.50), toe_dir=normalize(Rf @ np.array([0.0, 0.0, 1.0])),
                  sole_dir=normalize(Rf @ np.array([0.0, -1.0, 0.0])), floor_y=0.02,
                  knee_pole=np.array([-0.14, 0.35, 1.0]))
    # Hands akimbo on iliac crests (hands slightly on front-side of hip bone with elbows flaring OUT):
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        gt = ps.pelvis_pos + out_s * 0.175 + ps.front_dir * 0.06 + UPW * 0.03
        C.arm_to(ps, s, gt, pn=-out_s, hd_hint=normalize(out_s * 0.3 - UPW * 0.5), b_ax=None,
                 pole=normalize(out_s * 1.2 + UPW * 0.1 - ps.front_dir * 0.3), grip=0.5)
    pm = P.SceneMesh()
    mat_slab(pm, (0.0, -0.10), length=1.8, width=0.85, top_y=0.02)
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.25, "adductors": 0.2},
              floor_y=0.0, az=58, el=14, glow=0.88 + 0.22 * t)


# ---------------------------------------------------------------------------
# 73 Dumbbell Step-Up, 74 Leg Extension, 75 Assisted Sissy Squat
# ---------------------------------------------------------------------------

def ex73(rig, t):
    """Dumbbell step-up: fixed plyo box in front (z center +0.46, height 0.42 -> spans z in [0.19, 0.73]).
    L foot stays on box top at fixed (x, z); R foot steps from floor in front up onto box top (clean sole height arc)."""
    box_h = 0.42
    box_cz = 0.46
    pm = P.SceneMesh()
    P.add_box_platform(pm, (0.0, box_cz), height=box_h, size=(0.78, 0.54))

    ps = Pose(rig)
    # Pelvis interpolates from partially-weighted position (hips lower, still somewhat loaded) to standing tall on box:
    # Use pelvis driven by weighted midpoint of feet or explicit pel curve:
    pel = np.array([0.0, lerp_num(0.92, box_h + 0.90, t), lerp_num(0.08, 0.42, t)])
    lean = lerp_num(14.0, 4.0, t)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(4.0, 0.0, t), neck_flex=0.0)

    # L lead foot fixed on box top:
    ps.foot_floor("L", ankle_xz=(0.15, 0.42), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=box_h, knee_pole=np.array([0.18, 0.4, 1.0]))
    # R trailing foot sole bottom height h_r rises from floor 0 to box_h with smooth arc over box front edge (z from 0.06 -> 0.46):
    # Ensure foot rises over edge (box edge z=0.19) only after sole bottom is near box_h:
    u = float(t)
    r_x = lerp_num(-0.16, -0.15, u)
    # z path: linger low until u=0.25 then cross over box edge at high sole height:
    z_u = float(np.clip((u - 0.18) / 0.72, 0.0, 1.0))
    z_u = z_u * z_u * (3.0 - 2.0 * z_u)
    r_z = lerp_num(0.02, 0.50, z_u)
    h_r = box_h * (u ** 0.85) + math.sin(math.pi * u) * 0.10
    ps.foot_floor("R", ankle_xz=(r_x, r_z), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=h_r, knee_pole=np.array([-0.15, 0.4, 1.0]))

    C.curl_fk(ps, "L", elbow_flex=10.0, shoulder_flex=4.0, shoulder_abd=12.0, palm_mode="hammer", grip=0.85)
    C.curl_fk(ps, "R", elbow_flex=10.0, shoulder_flex=4.0, shoulder_abd=12.0, palm_mode="hammer", grip=0.85)
    C.draw_dbs_at(ps, pm, scale=1.0)
    return fd(ps, pm, ["quads", "glutes"], {"calves": 0.25, "hamstrings": 0.25},
              floor_y=0.0, az=52, el=14, glow=0.88 + 0.22 * t)


def ex74(rig, t):
    """Leg extension machine: fixed chair seat top at y=0.56 so hanging shins clear floor by ~6cm."""
    seat_top = np.array([0.0, 0.56, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=-8.0, spine_flex=2.0, neck_flex=0.0)
    # Thigh roughly horizontal along +F slightly down; shin flexed at start (hanging down), extended at t=1:
    sh_ang = lerp_num(14.0, 94.0, t)  # angle from straight down toward forward F
    a = math.radians(sh_ang)
    r_points = {}
    anks = {}
    for s in ("L", "R"):
        th_s = ps.pb.pos(f"thigh.{s}")
        hip_m = C.hip_mid(ps)
        sx = 1.0 if th_s[0] >= hip_m[0] else -1.0
        th_d = normalize(F + np.array([sx * 0.12, -0.14, 0.0]))
        sh_d = normalize(F * math.sin(a) - UPW * math.cos(a))
        ank_t = leg_dirs(ps, s, th_d, sh_d, toe_d=normalize(F * 0.9 + UPW * 0.35),
                         sole_d=normalize(-UPW * 0.9 + F * 0.3))
        anks[s] = ank_t
    # Re-align thigh angles so knees symmetric & feet aligned nicely along hip lateral:
    for s in ("L", "R"):
        pass
    r_points = {}
    for s in ("L", "R"):
        kn = ps.pb.pos(f"shin.{s}")
        ank = anks[s]
        sh_ds = normalize(ank - kn)
        # Front of shin direction = +F (forward away from backrest) perpendicular to sh_d:
        fp = F - np.dot(F, sh_ds) * sh_ds
        fp = normalize(fp) if np.linalg.norm(fp) > 1e-3 else normalize(UPW + F)
        rp = kn + (ank - kn) * 0.74 + fp * 0.085
        r_points[s] = rp

    pm = P.SceneMesh()
    P.add_chair_bench(pm, seat_top, front_dir=F, seat_w=0.40, seat_d=0.40, back_h=0.66, floor_y=0.0)
    M.add_weight_stack(pm, np.array([0.0, 0.05, -0.78]), n_plates=9)
    _connect_stack_base(pm, 0.0, -0.78, float(seat_top[2] - 0.12))

    rc = np.array([0.0, 0.5 * (r_points["L"][1] + r_points["R"][1]), 0.5 * (r_points["L"][2] + r_points["R"][2])])
    half_r = max(0.16, 0.5 * abs(float(r_points["L"][0] - r_points["R"][0])))
    pm.cylinder(np.array([-half_r - 0.13, rc[1], rc[2]]), np.array([half_r + 0.13, rc[1], rc[2]]),
                0.045, 0.045, segs=22, col=P.COL_PAD, spec=P.SPEC_PAD)
    # FIXED pivots beside seat frame (all coordinates from fixed seat_top -> fixed over t):
    piv = np.array([0.0, float(seat_top[1]) - 0.06, float(seat_top[2]) + 0.34])
    for sgn in (-1.0, 1.0):
        p_off = piv + np.array([sgn * 0.26, 0.0, 0.0])
        end_off = np.array([sgn * (half_r + 0.12), rc[1], rc[2]])
        pm.cylinder(p_off, end_off, 0.018, 0.018, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(p_off - np.array([sgn * 0.015, 0, 0]), p_off + np.array([sgn * 0.03, 0, 0]), 0.04, 0.04,
                    segs=16, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder(p_off, (p_off[0], 0.04, p_off[2]), 0.026, 0.026, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((p_off[0], 0.02, p_off[2] - 0.10), (0.04, 0.02, 0.22), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Fixed handle on chair side for hands:
        hp = np.array([sgn * 0.26, seat_top[1] + 0.05, seat_top[2] + 0.04])
        pm.cylinder((sgn * 0.20, seat_top[1] - 0.02, seat_top[2] - 0.06), hp, 0.016, 0.016, segs=10,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        s_match = "L" if (ps.pb.pos("thigh.L")[0] > 0) == (sgn > 0) else "R"
        C.arm_to(ps, s_match, hp, pn=-np.array([sgn, 0.0, 0.0]), hd_hint=np.array([sgn, 0.0, 0.0]),
                 b_ax=np.array([0.0, 1.0, 0.0]), pole=normalize(np.array([sgn * 0.9, -0.35, -0.2])), grip=0.85)

    return fd(ps, pm, ["quads"], None, az=52, el=14, glow=0.88 + 0.25 * t)


def ex75(rig, t):
    """Assisted sissy squat on fixed support machine: feet on fixed footplate (top y=0.06), shins braced against
    fixed knee/calf rollers, hands holding FIXED suspension handles (positioned at reachable midpoint of ref shoulders)."""
    plat_y = 0.06
    pm = P.SceneMesh()

    def sissy_torso_leg_pose(t_val):
        p = Pose(rig)
        # t=0 sissy bottom (hips dropped back & down, torso leaned back -22 deg, knees driven far forward +Z):
        pel = np.array([0.0, lerp_num(0.66, 1.00, t_val), lerp_num(-0.16, 0.02, t_val)])
        lean = lerp_num(-24.0, -2.0, t_val)
        up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
        base_torso(p, pel, up_b, fr_b, spine_flex=lerp_num(4.0, 0.0, t_val), neck_flex=0.0)
        for s in ("L", "R"):
            sx = 1.0 if s == "L" else -1.0
            p.foot_floor(s, ankle_xz=(sx * 0.16, 0.05), toe_dir=normalize(np.array([0.0, 0.10, 1.0])),
                         sole_dir=-UPW, floor_y=plat_y,
                         knee_pole=normalize(np.array([sx * 0.05, 0.22, 1.0])))
        return p

    cache = get_fixed_cache(rig)
    key = "sissy75_handles_v2"
    if key not in cache:
        p0_ref = sissy_torso_leg_pose(0.0)
        p1_ref = sissy_torso_leg_pose(1.0)
        # Fixed handle grip points halfway between shoulders at t=0 and t=1, pushed slightly forward (+Z):
        sh0 = C.sh_mid(p0_ref); sh1 = C.sh_mid(p1_ref)
        hp_c_mid = 0.5 * (sh0 + sh1) + np.array([0.0, -0.08, 0.24])
        cache[key] = (np.array([0.22, hp_c_mid[1], hp_c_mid[2]]), np.array([-0.22, hp_c_mid[1], hp_c_mid[2]]))
    hp_pos, hp_neg = cache[key]

    ps = sissy_torso_leg_pose(t)

    # Fixed footplate (top at plat_y=0.06) and fixed overhead gantry + fixed suspension straps down to handles:
    pm.box((0.0, plat_y * 0.5, 0.05), (0.28, plat_y * 0.5, 0.24), col=(0.12, 0.14, 0.18), spec=P.SPEC_RUBBER)
    # Gantry uprights well outside lifter at x = +-0.62 so never block knees or body:
    top_y = max(float(hp_pos[1]) + 0.52, 1.72)
    for sx in (-0.62, 0.62):
        pm.box((sx, top_y * 0.5, 0.10), (0.03, top_y * 0.5, 0.03), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sx, 0.02, 0.10), (0.05, 0.02, 0.42), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((-0.62, top_y, 0.10), (0.62, top_y, 0.10), 0.024, 0.024, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Fixed handles (two knurled grips) with fixed straps down from gantry crossbar (all 100% fixed over t!):
    for hp in (hp_pos, hp_neg):
        strap_top = np.array([float(hp[0]), top_y, 0.10])
        strap_bot = np.array([hp[0], hp[1] + 0.055, hp[2]])
        pm.cylinder(strap_top, strap_bot, 0.007, 0.007, segs=8, col=P.COL_CABLE, spec=P.SPEC_METAL)
        # Short handle bar along Z (front-back) so fist wraps it naturally pointing along Z:
        pm.cylinder(np.array([hp[0], hp[1], hp[2] - 0.055]), np.array([hp[0], hp[1], hp[2] + 0.055]), 0.014, 0.014,
                    segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        s_match = "L" if hp[0] > 0 and ps.pb.pos("thigh.L")[0] > 0 else ("R" if hp[0] < 0 and ps.pb.pos("thigh.R")[0] < 0 else None)
    # Assign handles to hands by side relative to shoulder x:
    hp_list = sorted([hp_pos, hp_neg], key=lambda v: float(v[0]))  # left-most (min x) first
    # Match hand s whose shoulder x is closer:
    sh_xs = {s: float(ps.pb.pos(f"upper_arm.{s}")[0]) for s in ("L", "R")}
    s_for_min_x = "L" if sh_xs["L"] < sh_xs["R"] else "R"
    s_for_max_x = "R" if s_for_min_x == "L" else "L"
    for s, hp in ((s_for_min_x, hp_list[0]), (s_for_max_x, hp_list[1])):
        # Handle runs along Z -> knuckle_axis along Z -> b_ax=[0,0,1], palms facing inward toward midline:
        C.arm_to(ps, s, hp, pn=normalize(np.array([0.0, -0.25, 1.0])), hd_hint=np.array([0.0, 1.0, 0.0]),
                 b_ax=np.array([0.0, 0.0, 1.0]), pole=normalize(C.out_lat(ps, s) * 0.4 - UPW * 0.8 - np.array([0, 0, 0.3])), grip=0.85)

    # Fixed calf/ankle support rollers BEHIND ankles (in front? In sissy feet hook under rear rollers behind Achilles at z ~ -0.06):
    # Draw small fixed ankle pad behind shins on low rail connected to footplate base:
    for sx in (-0.16, 0.16):
        rc = np.array([sx, plat_y + 0.15, -0.06])
        pm.cylinder(rc - np.array([0.06, 0, 0]), rc + np.array([0.06, 0, 0]), 0.038, 0.038, segs=16,
                    col=P.COL_PAD, spec=P.SPEC_PAD)
        pm.cylinder((sx, plat_y, -0.16), (rc[0], rc[1], rc[2] - 0.03), 0.016, 0.016, segs=8, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Draw footplate LAST so lifter soles sit cleanly on top of plat_y (already set floor_y=plat_y above — foot_bottom aligns to plat_y):
    return fd(ps, pm, ["quads"], {"abs": 0.25}, az=58, el=12, glow=0.88 + 0.25 * t)


# ---------------------------------------------------------------------------
# 76 Bodyweight Squat, 77 Smith Machine Squat
# ---------------------------------------------------------------------------

def ex76(rig, t):
    ps = squat_pose(rig, t, bottom_pel_y=0.615, top_pel_y=0.935, lean_low=30.0, lean_high=5.0,
                    pel_z_low=-0.10, pel_z_high=-0.01, half_stance=0.20)
    # Arms swing forward parallel to floor at bottom (balance), relaxed down-forward at lockout:
    ext = lerp_num(88.0, 24.0, t)  # angle forward from straight down (-Y -> +Z)
    a = math.radians(ext)
    ua_d = normalize(UPW * (-math.cos(a)) + np.array([0.0, 0.0, 1.0]) * math.sin(a))
    fa_d = normalize(ua_d + np.array([0.0, -0.12 * (1.0 - t), 0.0]))
    for s in ("L", "R"):
        out = C.out_lat(ps, s)
        planar_arm_fk(ps, s, ua_d + out * 0.06, fa_dir=fa_d, ua_front=UPW * 0.3 + np.array([0, 0, 1.0]),
                      palm_dir=np.array([0.0, -1.0, 0.2]), grip=0.25)
    pm = P.SceneMesh()
    return fd(ps, pm, ["quads", "glutes"], {"adductors": 0.3, "abs": 0.25},
              az=38, el=13, glow=0.88 + 0.22 * t)


def ex77(rig, t):
    """Smith machine squat: bar moves strictly vertically along fixed Smith rails track_z."""
    ps = Pose(rig)
    track_z = -0.13
    pel = np.array([0.0, lerp_num(0.625, 0.935, t), lerp_num(-0.07, -0.03, t)])
    lean = lerp_num(24.0, 5.0, t)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=0.0, neck_flex=lerp_num(8.0, 2.0, t))
    C.legs_on_floor(ps, half_stance=0.19, fwd_L=0.0, fwd_R=0.0, cxz=(0.0, 0.05), floor_y=0.0,
                    fh=np.array([0.0, 0.0, 1.0]), knee_out=0.22, toe_out=12.0)
    # Bar on Smith rails at fixed (x=0, z=track_z), y matching upper-trap shelf:
    bc_trap, latL, up_s, fr_s = U.back_squat_bar(ps)
    bc = np.array([0.0, float(bc_trap[1]) + 0.015, track_z])
    # Hands grip bar AT bc +- b_lat*gh so hands on bar & bar on track:
    b_lat = np.array([1.0, 0.0, 0.0])
    if np.dot(b_lat, ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")) < 0:
        pass
    gh = 0.33
    for s in ("L", "R"):
        shx = ps.pb.pos(f"upper_arm.{s}")[0]
        sgnx = 1.0 if shx >= 0 else -1.0
        gt = np.array([sgnx * gh, bc[1], track_z])
        pn = normalize(np.array([0.0, -0.85, 0.4]))
        hd_h = normalize(np.array([0.0, 0.4, 0.9]))
        C.arm_to(ps, s, gt, pn=pn, hd_hint=hd_h, b_ax=b_lat,
                 pole=normalize(np.array([sgnx * 0.85, -0.4, -0.3])), grip=0.9)
    pm = P.SceneMesh()
    C.draw_smith_fixed(pm, bc, b_lat, (0.0, track_z), half_w=0.72, collar_at=0.78, plate_r=0.205)
    fit = np.array([[0.0, bc[1], track_z], [0.95, bc[1], track_z], [-0.95, bc[1], track_z]])
    return fd(ps, pm, ["quads", "glutes"], {"hamstrings": 0.25, "lower_back": 0.25},
              fit=fit, az=40, el=14, glow=0.88 + 0.22 * t)


# ---------------------------------------------------------------------------
# 78 Romanian Deadlift & 79 Stiff-Leg Deadlift
# ---------------------------------------------------------------------------

def _rdl_like(rig, t, rdl=True):
    ps = Pose(rig)
    lean = lerp_num(68.0 if rdl else 80.0, 3.0, t)
    pel_y = lerp_num(0.81 if rdl else 0.80, 0.935, t)
    pel_z = lerp_num(-0.22 if rdl else -0.30, -0.04, t)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, np.array([0.0, pel_y, pel_z]), up_b, fr_b,
               spine_flex=lerp_num(3.0, 0.0, t), chest_flex=0.0, neck_flex=lerp_num(4.0, 0.0, t), head_flex=0.0)
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.17, 0.0), toe_dir=normalize(np.array([0.0, 0.0, 1.0])),
                      sole_dir=-UPW, floor_y=0.0,
                      knee_pole=normalize(np.array([sx * 0.12, 0.30 if rdl else 0.12, 1.0])))
    bar_bot_y = 0.34 if rdl else 0.245
    bar_bot = np.array([0.0, bar_bot_y, 0.13])
    bar_top = np.array([0.0, 0.86 if rdl else 0.88, 0.12])
    bc_t = np.array([lerp_num(bar_bot[i], bar_top[i], t) for i in range(3)])
    b_ax = np.array([1.0, 0.0, 0.0])
    gh = 0.30
    for s in ("L", "R"):
        shx = ps.pb.pos(f"upper_arm.{s}")[0]
        sgnx = 1.0 if shx >= 0 else -1.0
        gt = np.array([sgnx * gh, bc_t[1], bc_t[2]])
        pn = normalize(np.array([0.0, -0.1, -1.0]))
        hd_h = normalize(np.array([0.0, -1.0, 0.2]))
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=pn, hand_hint=hd_h)
        ps.arm_ik(s, grip_target=gt, hand_dir=hd, palm_dir=pd,
                  elbow_pole=np.array([sgnx * 0.18, 0.0, -1.0]), grip=1.0)
    pm = P.SceneMesh()
    fit, bc_dr = draw_bb_along_grips(pm, ps, plate_r=0.21, half_wanted=1.02)
    return pm, ps, fit, bc_dr


def ex78(rig, t):
    pm, ps, fit, bc = _rdl_like(rig, t, rdl=True)
    return fd(ps, pm, ["hamstrings", "glutes"], {"lower_back": 0.28, "adductors": 0.2, "forearms": 0.12},
              fit=fit, az=122, el=15, glow=0.95 + 0.2 * t)


def ex79(rig, t):
    pm, ps, fit, bc = _rdl_like(rig, t, rdl=False)
    return fd(ps, pm, ["hamstrings"], {"glutes": 0.22, "lower_back": 0.25, "forearms": 0.1},
              fit=fit, az=126, el=15, glow=0.95 + 0.2 * t)


# ---------------------------------------------------------------------------
# 80 Lying Leg Curl & 82 Single-Leg Leg Curl & 81 Seated Leg Curl
# ---------------------------------------------------------------------------

def ex80(rig, t):
    pad_y = 0.64
    pad_pz = -0.10
    H_head = np.array([0.0, 0.0, -1.0])  # hips -> head toward -Z, feet toward +Z
    ps = Pose(rig)
    torso_on_pad(ps, np.array([0.0, pad_y, pad_pz]), H_head, UPW, mode="prone",
                 spine_flex=0.0, chest_flex=0.0, neck_flex=20.0, head_flex=8.0)
    # Hip joints fixed around y ~ 0.835, z ~ pad_pz; knees extend +Z along bench top by ~0.43:
    # t=0 legs extended (stretch, knee flex ~8 deg), t=1 peak curl (knee flex ~114 deg, heel to glute):
    kf = math.radians(lerp_num(8.0, 114.0, t))
    th_d = normalize(np.array([0.0, -0.02, 1.0]))
    sh_d = np.array([0.0, math.sin(kf), math.cos(kf)])
    anks = {}
    for s in ("L", "R"):
        anks[s] = leg_dirs(ps, s, th_d + (np.array([0.04, 0, 0]) if s == "L" else np.array([-0.04, 0, 0])), sh_d,
                           toe_d=normalize(sh_d + np.array([0.0, -0.2, 0.2])),
                           sole_d=normalize(np.array([0.0, -0.8, 0.5]) if t < 0.5 else np.array([0.0, -0.2, -1.0])))
    # Fix consistent toe/sole hint smoothly in t rather than branching:
    # (Override below with smooth interpolation of foot direction so no frame jump in loop!)
    toe_smooth = normalize(sh_d * 0.8 + np.array([0.0, -0.15, 0.45]) * (1.0 - float(t)))
    for s in ("L", "R"):
        kn_s = ps.pb.pos(f"shin.{s}")
        ank_s = anks[s]
        # Re-pose foot gently aligned with shin without changing ankle position much via leg_ik at same ankle:
        sh_dir = normalize(ank_s - kn_s)
        ps.leg_ik(s, ankle=ank_s, toe_dir=normalize(sh_dir + np.array([0.0, 0.2, 0.0])),
                  sole_dir=normalize(np.array([0.0, -0.6, 0.8])), knee_pole=np.array([0.0, 1.0, 0.0]))

    # Compute knee height & lateral positions for fixed curl axle (independent of t since torso fixed):
    lat_l = normalize(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"))
    hip_m = C.hip_mid(ps)
    knee_z_fixed = float(hip_m[2]) + 0.43
    axle_y_fixed = float(hip_m[1])
    axle_x_half = 0.29

    pm = P.SceneMesh()
    # Fixed bench pad stopping BEFORE knees (z from -1.06 to +0.22 so shins z>0.33 swing freely above/outside pad):
    pad_between(pm, np.array([0.0, pad_y, pad_pz + 0.33]), np.array([0.0, pad_y, pad_pz - 0.90]),
                width=0.34, thick=0.07, normal_dir=UPW, leg_floor_y=0.0)
    # Fixed machine base beam & handles on side of bench (fixed positions):
    for sgn in (-1.0, 1.0):
        # Fixed side frame columns supporting the leg-curl axle at (x = sgn*axle_x_half, y = axle_y_fixed, z = knee_z_fixed):
        ax_pt = np.array([sgn * axle_x_half, axle_y_fixed, knee_z_fixed])
        pm.cylinder(ax_pt + np.array([-sgn * 0.0, -axle_y_fixed + 0.03, 0.0]), ax_pt, 0.03, 0.03, segs=12,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sgn * axle_x_half, 0.02, knee_z_fixed - 0.10), (0.04, 0.02, 0.24), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Connecting strut from bench underside to axle frame:
        pm.cylinder((sgn * 0.22, pad_y - 0.09, pad_pz + 0.12), (sgn * axle_x_half, axle_y_fixed - 0.06, knee_z_fixed),
                    0.022, 0.022, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)

    # Moving curl roller assembly: two padded roller drums on back of lower calves (Achilles side) + levers to fixed axle:
    posterior = normalize(-ps.front_dir)  # torso front faces -Y (belly down), so back of legs = -front = UP!
    lat_fixed = normalize(lat_l)
    r_centers = []
    for s in ("L", "R"):
        kn_s = ps.pb.pos(f"shin.{s}")  # knee joint
        ank_s = anks[s]
        sh_d_s = normalize(ank_s - kn_s)
        # Calf roller placed ~82% from knee toward ankle, offset from bone toward back-of-calf (-ps.front_dir perp to sh):
        pb = normalize(posterior - np.dot(posterior, sh_d_s) * sh_d_s)
        if float(pb[1]) < 0:
            pb = -pb
        rc_s = kn_s + (ank_s - kn_s) * 0.80 + pb * 0.075
        r_centers.append(rc_s)
        # Pad drum half-width along lateral:
        pm.cylinder(rc_s - lat_fixed * 0.075, rc_s + lat_fixed * 0.075, 0.044, 0.044, segs=18,
                    col=P.COL_PAD, spec=P.SPEC_PAD)
        # Side lever arm from FIXED axle point on outside (x = sgn*axle_x_half) to outer end of roller:
        sgn = 1.0 if (s == "L") == (float(hip_m[0]) < float(ank_s[0]) or abs(float(ank_s[0])) > 0) else 1.0
    # Explicit left/right side levers using each side's sign of hip relative to hip_m:
    for s in ("L", "R"):
        kn_s = ps.pb.pos(f"shin.{s}")
        ank_s = anks[s]
        sh_d_s = normalize(ank_s - kn_s)
        pb = normalize(posterior - np.dot(posterior, sh_d_s) * sh_d_s)
        if float(pb[1]) < 0:
            pb = -pb
        rc_s = kn_s + (ank_s - kn_s) * 0.80 + pb * 0.075
        sgn_x = 1.0 if kn_s[0] > float(hip_m[0]) else -1.0
        pivot = np.array([sgn_x * axle_x_half, axle_y_fixed, knee_z_fixed])
        lever_top = np.array([sgn_x * (axle_x_half - 0.02), rc_s[1], rc_s[2]])
        pm.cylinder(pivot, lever_top, 0.018, 0.018, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(pivot - np.array([sgn_x * 0.03, 0, 0]), pivot + np.array([sgn_x * 0.03, 0, 0]), 0.038, 0.038,
                    segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Short axle pin connecting lever to roller drum:
        drum_out = np.array([sgn_x * (abs(float(hip_m[0] - kn_s[0])) + 0.075), rc_s[1], rc_s[2]])
        pm.cylinder(lever_top, drum_out, 0.011, 0.011, segs=8, col=P.COL_BAR, spec=P.SPEC_METAL)
        # Rear handle held by hands (fixed positions under front of bench):
        hp = np.array([sgn_x * 0.24, pad_y - 0.04, pad_pz - 0.50])
        pm.cylinder(hp - np.array([0.05, 0, 0]), hp + np.array([0.05, 0, 0]), 0.012, 0.012, segs=10,
                    col=P.COL_BAR, spec=P.SPEC_METAL)
        C.arm_to(ps, s, hp, pn=np.array([0.0, 1.0, 0.0]), hd_hint=np.array([sgn_x, 0.0, 0.0]),
                 b_ax=None, pole=normalize(np.array([sgn_x * 0.8, 0.5, -0.4])), grip=0.85)

    return fd(ps, pm, ["hamstrings"], {"glutes": 0.2, "calves": 0.2},
              az=62, el=24, glow=0.88 + 0.28 * t)


def ex81(rig, t):
    """Seated leg curl machine: fixed seat y=0.56 so curled shins stay above floor; rollers behind lower calves."""
    seat_top = np.array([0.0, 0.56, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=-8.0, spine_flex=2.0, neck_flex=0.0)
    # t=0 shin forward at ~36 deg ahead of vertical (stretch), t=1 curled ~62 deg behind vertical (heel under butt):
    sh_ang_deg = lerp_num(36.0, -62.0, t)
    a = math.radians(sh_ang_deg)
    sh_d = normalize(F * math.sin(a) - UPW * math.cos(a))
    hip_m = C.hip_mid(ps)
    anks = {}
    for s in ("L", "R"):
        hs = ps.pb.pos(f"thigh.{s}")
        sx = 1.0 if hs[0] >= hip_m[0] else -1.0
        th_d = normalize(F + np.array([sx * 0.10, -0.12, 0.0]))
        anks[s] = leg_dirs(ps, s, th_d, sh_d + np.array([sx * 0.02, 0.0, 0.0]),
                           toe_d=normalize(F * 0.9 + np.array([0.0, 0.25, 0.0])), sole_d=np.array([0.0, -1.0, 0.0]))

    pm = P.SceneMesh()
    P.add_chair_bench(pm, seat_top, front_dir=F, seat_w=0.42, seat_d=0.42, back_h=0.66, floor_y=0.0)
    M.add_weight_stack(pm, np.array([0.0, 0.05, -0.82]), n_plates=9)
    _connect_stack_base(pm, 0.0, -0.82, float(seat_top[2] - 0.12))
    # Fixed thigh hold-down roller pad over lap (fixed position):
    lap_c = np.array([0.0, seat_top[1] + 0.16, seat_top[2] + 0.24])
    pm.cylinder(lap_c - np.array([0.20, 0, 0]), lap_c + np.array([0.20, 0, 0]), 0.045, 0.045, segs=18,
                col=P.COL_PAD, spec=P.SPEC_PAD)
    for sgn in (-1.0, 1.0):
        pm.cylinder(np.array([sgn * 0.26, seat_top[1] - 0.04, lap_c[2]]), np.array([sgn * 0.19, lap_c[1], lap_c[2]]),
                    0.018, 0.018, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)

    # Fixed axle position near knee joint mid (computed from torso seat which is fixed -> fixed over t):
    kn_mid_y = float(seat_top[1] + 0.035)
    kn_mid_z = float(seat_top[2]) + 0.36
    ax_y, ax_z = kn_mid_y - 0.04, kn_mid_z - 0.04
    rc_list = []
    for s in ("L", "R"):
        kn_s = ps.pb.pos(f"shin.{s}")
        ank_s = anks[s]
        sh_d_s = normalize(ank_s - kn_s)
        # Achilles/calf side faces toward seat/back (-F); roller rides with lever on arc and stays on back side of shin:
        # Actually on seated leg curl pad is on BACK of lower leg pushing toward front? Use pad directly below/behind calf cleanly:
        # Compute vector from knee to ankle -> perpendicular pointing toward floor-front side away from thigh:
        b_dir = -F * 1.0 + np.array([0.0, -0.2, 0.0])
        b_perp = b_dir - np.dot(b_dir, sh_d_s) * sh_d_s
        b_perp = normalize(b_perp) if np.linalg.norm(b_perp) > 1e-3 else np.array([0.0, 0.0, -1.0])
        rc = kn_s + sh_d_s * 0.28 + b_perp * 0.068
        rc_list.append(rc)
    rc_mid_y = 0.5 * (rc_list[0][1] + rc_list[1][1])
    rc_mid_z = 0.5 * (rc_list[0][2] + rc_list[1][2])
    pm.cylinder(np.array([-0.27, rc_mid_y, rc_mid_z]), np.array([0.27, rc_mid_y, rc_mid_z]), 0.016, 0.016, segs=12,
                col=P.COL_BAR, spec=P.SPEC_METAL)
    for rc in rc_list:
        pm.cylinder(np.array([rc[0] - 0.065, rc[1], rc[2]]), np.array([rc[0] + 0.065, rc[1], rc[2]]),
                    0.044, 0.044, segs=18, col=P.COL_PAD, spec=P.SPEC_PAD)
    for sgn in (-1.0, 1.0):
        p_ax = np.array([sgn * 0.29, ax_y, ax_z])
        end_l = np.array([sgn * 0.27, rc_mid_y, rc_mid_z])
        pm.cylinder(p_ax, end_l, 0.019, 0.019, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(p_ax - np.array([sgn * 0.025, 0, 0]), p_ax + np.array([sgn * 0.025, 0, 0]), 0.042, 0.042,
                    segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder(p_ax, (sgn * 0.29, 0.04, ax_z), 0.026, 0.026, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sgn * 0.29, 0.02, ax_z - 0.08), (0.04, 0.02, 0.24), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Hands on fixed chair handles:
        hp = np.array([sgn * 0.26, seat_top[1] + 0.05, seat_top[2] + 0.04])
        pm.cylinder((sgn * 0.20, seat_top[1] - 0.02, seat_top[2]), hp, 0.016, 0.016, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        s_match = "L" if (ps.pb.pos("thigh.L")[0] > 0) == (sgn > 0) else "R"
        C.arm_to(ps, s_match, hp, pn=-np.array([sgn, 0.0, 0.0]), hd_hint=np.array([sgn, 0.0, 0.0]),
                 b_ax=np.array([0.0, 1.0, 0.0]), pole=normalize(np.array([sgn * 0.9, -0.3, -0.2])), grip=0.85)

    return fd(ps, pm, ["hamstrings"], {"calves": 0.2, "glutes": 0.15}, az=58, el=14, glow=0.88 + 0.28 * t)


def ex82(rig, t):
    """Standing single-leg leg curl: L foot on floor (y=0), R leg curls heel up behind; viewed from R (-X) side."""
    pm = P.SceneMesh()
    for sx in (-0.34, 0.34):
        pm.box((sx, 0.016, 0.08), (0.035, 0.016, 0.45), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 0.016, -0.34), (0.38, 0.016, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)
    for sx in (-0.36, 0.36):
        pm.box((sx, 0.56, 0.62), (0.028, 0.56, 0.028), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx, 0.03, 0.05), (sx, 0.03, 0.66), 0.022, 0.022, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    hp_neg, hp_pos = np.array([-0.26, 1.12, 0.50]), np.array([0.26, 1.12, 0.50])
    pm.cylinder(hp_neg, hp_pos, 0.017, 0.017, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
    for sx in (-0.26, 0.26):
        pm.cylinder((sx, 1.12, 0.50), (sx * 1.38, 1.14, 0.62), 0.016, 0.016, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 1.16, 0.56), (0.20, 0.04, 0.06), col=P.COL_PAD, spec=P.SPEC_PAD)

    ps = Pose(rig)
    base_torso(ps, np.array([0.0, 0.915, 0.0]), *(__import__("scene_kit").torso_lean_vecs(8.0, (0.0, 0.0, 1.0))[:2]),
               spine_flex=0.0, neck_flex=-4.0)
    hxL = ps.pb.pos("thigh.L")[0]
    ps.foot_floor("L", ankle_xz=(float(hxL) + (0.03 if hxL >= 0 else -0.03), 0.02), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.0, knee_pole=np.array([0.14, 0.2, 1.0]))
    # Curling leg R: hip flexion slightly forward (~18 deg at t0 so knee bends forward) then relaxes, knee flexion kf large enough
    # so ankle never touches floor: kf from 62 deg (t=0 extended-ish ready) -> 124 deg (t=1 peak heel-to-glute)!
    # Thigh dir th_d from hip at angle hf forward from straight down:
    hf_deg = lerp_num(22.0, 14.0, t)
    kf_deg = lerp_num(68.0, 124.0, t)
    # Shin net angle from straight down measured FORWARD (+Z) = hf_deg - kf_deg (negative = pointing back toward glute -Z!):
    sa_deg = hf_deg - kf_deg  # at t=0: 22 - 68 = -46 deg (shin angled 46 deg BACKWARD from vertical -> ankle lifted well off floor!)
    hf = math.radians(hf_deg); sa = math.radians(sa_deg)
    th_d = normalize(np.array([0.0, -math.cos(hf), math.sin(hf)]))
    sh_d = normalize(np.array([0.0, -math.cos(sa), math.sin(sa)]))
    # Sole faces up toward buttock: use sole_d pointing UP (+Y) projected perp to toe_d; toes point along sh_d extension:
    toe_d = normalize(sh_d * 0.9 + np.array([0.0, 0.1, -0.2]))
    sole_d = normalize(np.array([0.0, 1.0, 0.0]) - np.dot(np.array([0.0, 1.0, 0.0]), toe_d) * toe_d)
    leg_dirs(ps, "R", th_d, sh_d, toe_d=toe_d, sole_d=sole_d, pole=th_d)

    hipR = ps.pb.pos("thigh.R"); knR = ps.pb.pos("shin.R"); ankR_j = ps.pb.pos("foot.R")
    # Fixed side lever pivot near hip on -X side:
    piv = np.array([float(hipR[0]) + (0.18 if hipR[0] > 0 else -0.19), float(hipR[1]) - 0.22, float(hipR[2]) - 0.05])
    pm.cylinder((piv[0], 0.04, piv[2]), piv, 0.028, 0.028, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((piv[0] + 0.06, piv[1], piv[2]), (piv[0] - 0.02, piv[1], piv[2]), 0.035, 0.035, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Roller pad on calf/Achilles side (back of shin):
    sh_dir = normalize(ankR_j - knR)
    back_v = np.array([0.0, 0.0, -1.0])
    bp = back_v - np.dot(back_v, sh_dir) * sh_dir
    bp = normalize(bp) if np.linalg.norm(bp) > 1e-3 else np.array([0.0, 1.0, 0.0])
    rc = knR + (ankR_j - knR) * 0.84 + bp * 0.07
    pm.cylinder(rc - np.array([0.06, 0, 0]), rc + np.array([0.06, 0, 0]), 0.042, 0.042, segs=18, col=P.COL_PAD, spec=P.SPEC_PAD)
    pm.cylinder(piv, np.array([piv[0], rc[1], rc[2]]), 0.018, 0.018, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
    pm.cylinder(np.array([piv[0], rc[1], rc[2]]), rc, 0.012, 0.012, segs=10, col=P.COL_BAR, spec=P.SPEC_METAL)

    for s in ("L", "R"):
        sx_sh = ps.pb.pos(f"upper_arm.{s}")[0]
        hp = hp_pos if sx_sh > 0 else hp_neg
        out_s = C.out_lat(ps, s)
        C.arm_to(ps, s, hp, pn=-ps.front_dir, hd_hint=UPW, b_ax=None,
                 pole=normalize(out_s * 0.5 - UPW * 0.7), grip=0.85)
    return fd(ps, pm, ["hamstrings"], {"glutes": 0.15, "calves": 0.15}, az=-66, el=14, glow=0.95 + 0.25 * t)


def ps_dummy_L_neg():
    return True


# ---------------------------------------------------------------------------
# 83 Good Morning, 84 Barbell Hip Thrust, 85 Glute Bridge, 86 Pull-Through, 87 Kickback
# ---------------------------------------------------------------------------

def ex83(rig, t):
    ps = Pose(rig)
    # t=0 bottom hinge (stretch of hamstrings/lower back, torso ~68 deg forward), t=1 upright standing lockout:
    lean = lerp_num(68.0, 4.0, t)
    pel = np.array([0.0, lerp_num(0.82, 0.935, t), lerp_num(-0.22, -0.04, t)])
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(2.0, 0.0, t), neck_flex=lerp_num(6.0, 0.0, t), head_flex=4.0)
    C.legs_on_floor(ps, half_stance=0.18, fwd_L=0.0, fwd_R=0.0, cxz=(0.0, 0.0), floor_y=0.0,
                    fh=np.array([0.0, 0.0, 1.0]), knee_out=0.15, toe_out=10.0)
    _trap_bar_hands(ps, gh=0.34)
    pm = P.SceneMesh()
    fit, _ = draw_bb_along_grips(pm, ps, plate_r=0.205, half_wanted=1.0)
    return fd(ps, pm, ["hamstrings", "lower_back"], {"glutes": 0.45, "adductors": 0.25},
              fit=fit, az=114, el=13, glow=0.88 + 0.22 * t)


def _hip_thrust_base(rig, t, hip_height_top=0.50, bench_y=0.40, on_mat=False):
    ps = Pose(rig)
    if on_mat:
        S_fix = np.array([0.0, 0.02 + 0.19, -0.46])
        elev = lerp_num(10.0, -31.0, t)
    else:
        S_fix = np.array([0.0, bench_y + 0.15, -0.62])
        elev = lerp_num(30.0, 4.0, t)
    e = math.radians(elev)
    up_t = normalize(np.array([0.0, math.sin(e), -math.cos(e)]))
    fr_t = normalize(UPW - np.dot(UPW, up_t) * up_t)
    sh_torso(ps, S_fix, up_t, fr_t, spine_flex=lerp_num(0.0, 8.0, t), chest_flex=lerp_num(0.0, 6.0, t),
             neck_flex=lerp_num(14.0, 22.0, t), head_flex=lerp_num(8.0, 10.0, t))
    return ps, S_fix, up_t, fr_t


def ex84(rig, t):
    bench_y = 0.40
    pm = P.SceneMesh()
    pad_between(pm, np.array([0.0, bench_y, -0.36]), np.array([0.0, bench_y, -0.98]),
                width=0.32, thick=0.07, normal_dir=UPW, leg_floor_y=0.0)
    ps, S_fix, up_t, fr_t = _hip_thrust_base(rig, t, bench_y=bench_y, on_mat=False)
    for s in ("L", "R"):
        ps.foot_floor(s, ankle_xz=(0.19 if s == "L" else -0.19, 0.24), toe_dir=np.array([0.0, 0.0, 1.0]),
                      sole_dir=-UPW, floor_y=0.0, knee_pole=normalize(np.array([(0.1 if s == "L" else -0.1), 0.6, 1.0])))
    hip_m = C.hip_mid(ps)
    fr_h = normalize(ps.front_dir)
    hip_lat = normalize(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"))
    # Bar on hip crease slightly toward pelvis front:
    bar_c = hip_m + fr_h * 0.125 + np.array([0.0, -0.01, 0.0])
    gh = 0.32
    # Use pair_bar with bar_c & hip_lat so hands grip bar ON hip crease:
    C.pair_bar(ps, bar_c, hip_lat, gh,
               pn=normalize(-fr_h * 0.8 - UPW * 0.4),
               hd=normalize(fr_h * 0.5 + up_t * 0.5),
               pole_fn=lambda s, gt: normalize(C.out_lat(ps, s) * 0.85 - fr_h * 0.35),
               grip=0.9)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    c_mid = 0.5 * (gL + gR)
    b_ax = normalize(np.array([hip_lat[0], 0.0, hip_lat[2]]))
    out_pm = P.SceneMesh()
    pad_between(out_pm, np.array([0.0, bench_y, -0.36]), np.array([0.0, bench_y, -0.98]),
                width=0.32, thick=0.07, normal_dir=UPW, leg_floor_y=0.0)
    P.add_barbell(out_pm, c_mid, axis=b_ax, half_len=0.88, plate_r=0.205, plate_t=0.045,
                  plate_offsets=(0.60, 0.655), collar_at=0.54)
    out_pm.cylinder(c_mid - b_ax * 0.20, c_mid + b_ax * 0.20, 0.058, 0.058, segs=20, col=P.COL_PAD, spec=P.SPEC_PAD)
    fit = np.array([c_mid + b_ax * 0.85, c_mid - b_ax * 0.85])
    return fd(ps, out_pm, ["glutes"], {"hamstrings": 0.3, "quads": 0.18},
              fit=fit, az=62, el=15, glow=0.95 + 0.25 * t)


def ex85(rig, t):
    pm = P.SceneMesh()
    mat_top = mat_slab(pm, (0.0, -0.05), length=2.05, width=0.90, top_y=0.02)
    ps, S_fix, up_t, fr_t = _hip_thrust_base(rig, t, on_mat=True)
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.19, 0.40), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                      floor_y=mat_top, knee_pole=normalize(np.array([sx * 0.08, 0.5, 1.0])))
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.palm_floor(s, palm_xz=(sx * 0.32, -0.02), hand_dir=np.array([0.0, 0.0, 1.0]),
                      floor_y=mat_top + 0.035, grip=0.12, elbow_pole=np.array([sx * 0.9, 0.5, 0.0]))
    return fd(ps, pm, ["glutes"], {"hamstrings": 0.35, "lower_back": 0.18},
              floor_y=0.0, az=60, el=18, glow=0.95 + 0.25 * t)


def ex86(rig, t):
    pm = P.SceneMesh()
    col_xz = (0.0, -1.42)
    pw = np.array([0.0, 0.92, -1.30])
    lean = lerp_num(64.0, 4.0, t)
    pel = np.array([0.0, lerp_num(0.83, 0.935, t), lerp_num(-0.10, -0.02, t)])
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps := Pose(rig), pel, up_b, fr_b, spine_flex=lerp_num(4.0, 0.0, t), neck_flex=lerp_num(6.0, 0.0, t))
    C.legs_on_floor(ps, half_stance=0.17, fwd_L=0.0, fwd_R=0.0, cxz=(0.0, 0.05), floor_y=0.0,
                    fh=np.array([0.0, 0.0, 1.0]), knee_out=0.18, toe_out=12.0)
    hip_m = C.hip_mid(ps)
    # Hands slightly in front of pubic/thigh line at t1 and pulled slightly back at t0 (rope passes cleanly beside inner thighs, not through pelvis):
    hc = np.array([0.0, float(hip_m[1]) - lerp_num(0.10, 0.02, t), float(hip_m[2]) + lerp_num(0.13, 0.25, t)])
    hx_l, hx_r = ps.pb.pos("thigh.L")[0], ps.pb.pos("thigh.R")[0]
    lat_x = np.array([1.0 if hx_l > hx_r else -1.0, 0.0, 0.0])
    for s in ("L", "R"):
        sdir = lat_x if s == "L" else -lat_x
        gt = hc + sdir * 0.06
        C.arm_to(ps, s, gt, pn=-sdir * 0.85, hd_hint=normalize(np.array([0.0, -0.5, 0.8])),
                 b_ax=None, pole=normalize(sdir * 0.35 + np.array([0.0, -0.2, -0.9])), grip=0.85)
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    U.cable_station_fixed(pm, col_xz, pw, [gcL, gcR], stack_dir=np.array([0.0, 0.0, -1.0]), floor_y=0.0, column_h=1.35)
    for gc in (gcL, gcR):
        M.add_knuckle_handle(pm, gc, ps.knuckle_axis("L"), half_len=0.048, r=0.013, col=(0.12, 0.14, 0.17))
    fit = np.array([np.array([0.0, pw[1], col_xz[1] - 0.2]), np.array([0.0, pw[1], 0.0])])
    return fd(ps, pm, ["glutes", "hamstrings"], {"lower_back": 0.3, "adductors": 0.2},
              fit=fit, az=58, el=13, glow=0.92 + 0.22 * t)


def ex87(rig, t):
    pm = P.SceneMesh()
    pw = np.array([0.0, 0.20, 0.72])
    for sx in (-0.40, 0.40):
        pm.box((sx, 0.75, 0.92), (0.034, 0.75, 0.034), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sx, 0.02, 0.76), (0.05, 0.02, 0.42), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx, 1.05, 0.52), (sx, 1.05, 0.92), 0.02, 0.02, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    M.add_weight_stack(pm, np.array([0.48, 0.06, 0.92]), n_plates=9)
    pm.cylinder((-0.40, 1.05, 0.52), (0.40, 1.05, 0.52), 0.016, 0.016, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
    pm.cylinder((0.0, pw[1], 0.92), pw, 0.022, 0.022, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder(pw - np.array([0.025, 0, 0]), pw + np.array([0.025, 0, 0]), 0.045, 0.045, segs=18,
                col=(0.21, 0.23, 0.28), spec=P.SPEC_METAL)

    ps = Pose(rig)
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(16.0, (0.0, 0.0, 1.0))
    base_torso(ps, np.array([0.0, 0.92, 0.0]), up_b, fr_b, spine_flex=4.0, neck_flex=10.0)
    ps.foot_floor("L", ankle_xz=(0.15, 0.04), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.0, knee_pole=np.array([0.14, 0.3, 1.0]))
    # Kicking leg R: thigh hip flexion slightly forward at t0 so foot dangles comfortably high off floor, then extends straight back:
    kick = math.radians(lerp_num(34.0, 80.0, t))   # thigh angle behind vertical from down direction
    knee_fl = math.radians(lerp_num(48.0, 10.0, t)) # knee flexion at start keeps ankle high off ground
    th_d = normalize(np.array([0.0, -math.cos(kick), -math.sin(kick)]))
    sa = kick - knee_fl  # shin angle behind vertical (t0: 34-48 = -14 deg -> shin points slightly FORWARD down from knee -> ankle high!)
    sh_d = normalize(np.array([0.0, -math.cos(sa), -math.sin(sa)]))
    # Toes point BACKWARD along foot sole extension (-Z) not straight down: use constant comfortable pointed foot orientation:
    toe_d = normalize(np.array([0.0, -0.38, -0.92]))
    sole_d = normalize(np.array([0.0, 0.92, -0.38]))  # sole faces UP toward ceiling (perp to toe_d: -0.38*0.92 + (-0.92)*(-0.38) = 0!)
    leg_dirs(ps, "R", th_d, sh_d, toe_d=toe_d, sole_d=sole_d, pole=np.array([0.0, 0.5, 1.0]))
    knR = ps.pb.pos("shin.R"); ank_joint = ps.pb.pos("foot.R")

    for s in ("L", "R"):
        sx_sh = ps.pb.pos(f"upper_arm.{s}")[0]
        sgnx = 1.0 if sx_sh >= 0 else -1.0
        gt = np.array([sgnx * 0.23, 1.05, 0.52])
        C.arm_to(ps, s, gt, pn=normalize(np.array([0.0, -0.3, -1.0])), hd_hint=normalize(np.array([0.0, -1.0, -0.3])),
                 b_ax=np.array([1.0, 0.0, 0.0]), pole=normalize(np.array([sgnx * 0.25, -0.8, -0.5])), grip=0.85)

    cuff_c = ank_joint * 0.8 + knR * 0.2 + np.array([0.0, 0.0, -0.02])
    pm.torus(cuff_c, normalize(ank_joint - knR), 0.055, 0.015, col=VOLT * 0.85, spec=(0.4, 50.0), n_major=20, n_minor=8)
    P.cable_line(pm, pw, cuff_c, sag=0.0, col=P.COL_CABLE, radius=0.0045)
    return fd(ps, pm, ["glutes"], {"hamstrings": 0.25}, az=72, el=13, glow=0.95 + 0.25 * t)


# ---------------------------------------------------------------------------
# 88 Abduction & 89 Adduction & 91 Clamshell & 90 Frog Pump
# ---------------------------------------------------------------------------

def _draw_hip_machine_fixed(pm, seat_top, F, pad_L, pad_R):
    P.add_chair_bench(pm, seat_top, front_dir=F, seat_w=0.40, seat_d=0.40, back_h=0.64, floor_y=0.0)
    M.add_weight_stack(pm, np.array([seat_top[0], 0.06, seat_top[2] - 0.85]), n_plates=9)
    _connect_stack_base(pm, float(seat_top[0]), float(seat_top[2] - 0.85), float(seat_top[2] - 0.12))
    # Fixed pivot shaft on low steel column under seat-front (fixed position):
    px0, pz0 = float(seat_top[0]), float(seat_top[2]) + 0.18
    py_piv = 0.28
    pm.box((px0, py_piv * 0.5, pz0), (0.09, py_piv * 0.5, 0.08), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Fixed horizontal shaft along X (axle for both swing levers):
    pm.cylinder(np.array([px0 - 0.24, py_piv, pz0]), np.array([px0 + 0.24, py_piv, pz0]), 0.022, 0.022,
                segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
    for s, pack in (("L", pad_L), ("R", pad_R)):
        p, out_u = pack
        p = np.asarray(p, dtype=float)
        # Padded cylinder on inner/outer side of thigh (`p` is already the pad center):
        pm.cylinder(p - np.array([0.0, 0.08, 0.0]), p + np.array([0.0, 0.08, 0.0]), 0.04, 0.04,
                    segs=16, col=P.COL_PAD, spec=P.SPEC_PAD)
        sgn_x = 1.0 if out_u[0] >= 0 else -1.0
        # Clean single straight lever arm from fixed shaft end to bottom of pad + vertical bracket:
        piv_end = np.array([px0 + sgn_x * 0.20, py_piv, pz0])
        bot_pad = np.array([float(p[0]), float(p[1]) - 0.065, float(p[2])])
        pm.cylinder(piv_end, bot_pad, 0.017, 0.017, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(piv_end - np.array([sgn_x * 0.015, 0, 0]), piv_end + np.array([sgn_x * 0.015, 0, 0]), 0.036, 0.036,
                    segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)


def _seated_spread_legs(ps, spread_deg, seat_top):
    F = np.array([0.0, 0.0, 1.0])
    for s in ("L", "R"):
        hp = ps.pb.pos(f"thigh.{s}")
        # side sign along X relative to midline of hips:
        hLx, hRx = ps.pb.pos("thigh.L")[0], ps.pb.pos("thigh.R")[0]
        mid_x = 0.5 * (hLx + hRx)
        sx = 1.0 if float(hp[0]) >= mid_x else -1.0
        a_rad = math.radians(spread_deg)
        ax_x = float(hp[0]) + sx * math.sin(a_rad) * 0.55
        ax_z = float(hp[2]) + math.cos(a_rad) * 0.50
        toe_d = normalize(np.array([sx * math.sin(a_rad), 0.0, math.cos(a_rad)]))
        kp = normalize(np.array([sx * math.sin(a_rad) * 1.3, 0.35, math.cos(a_rad)]))
        ps.foot_floor(s, ankle_xz=(ax_x, ax_z), toe_dir=toe_d, sole_dir=-UPW, floor_y=0.0, knee_pole=kp)
    packs = {}
    for s in ("L", "R"):
        kn = ps.pb.pos(f"shin.{s}"); hip = ps.pb.pos(f"thigh.{s}")
        p_th = hip * 0.28 + kn * 0.72
        out_u = np.array([1.0 if p_th[0] >= float(ps.pelvis_pos[0]) else -1.0, 0.0, 0.0])
        packs[s] = (p_th, out_u)
    return packs


def ex88(rig, t):
    seat_top = np.array([0.0, 0.46, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=-8.0, spine_flex=0.0)
    spread = lerp_num(4.0, 32.0, t)
    packs = _seated_spread_legs(ps, spread, seat_top)
    pad_dict = {}
    for s in ("L", "R"):
        p_th, out_u = packs[s]
        # out_u is +X for leg on +X side, -X for leg on -X side.
        # For abduction (sign=+1) outer side is along out_u (+X side for +X leg); for adduction inner side is along out_u if out_u is side dir?
        # Make sure direction OUTWARD from body midline is outward_s:
        hsx = float(ps.pb.pos(f"thigh.{s}")[0]) - float(ps.pelvis_pos[0])
        outward_s = np.array([1.0 if hsx >= 0 else -1.0, 0.0, 0.0])
        pad_dict[s] = (p_th + outward_s * (0.098), outward_s)
    pm = P.SceneMesh()
    _draw_hip_machine_fixed(pm, seat_top, F, pad_dict["L"], pad_dict["R"])
    for s in ("L", "R"):
        hsx = float(ps.pb.pos(f"thigh.{s}")[0]) - float(ps.pelvis_pos[0])
        s_out = np.array([1.0 if hsx >= 0 else -1.0, 0.0, 0.0])
        hp = s_out * 0.27 + np.array([0.0, seat_top[1] + 0.05, seat_top[2] + 0.10])
        pm.cylinder(hp, (s_out[0] * 0.22, seat_top[1] - 0.04, seat_top[2] - 0.05), 0.014, 0.014, segs=10,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        C.arm_to(ps, s, hp, pn=-s_out, hd_hint=s_out, b_ax=None,
                 pole=s_out * 0.85 - UPW * 0.35, grip=0.75)
    return fd(ps, pm, ['abductors'], {'glutes': 0.25}, az=26, el=15, glow=0.95 + 0.25 * t)


def ex89(rig, t):
    seat_top = np.array([0.0, 0.46, 0.0])
    F = np.array([0.0, 0.0, 1.0])
    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=-8.0, spine_flex=0.0)
    spread = lerp_num(30.0, 3.0, t)
    packs = _seated_spread_legs(ps, spread, seat_top)
    pad_dict = {}
    for s in ("L", "R"):
        p_th, out_u = packs[s]
        # out_u is +X for leg on +X side, -X for leg on -X side.
        # For abduction (sign=+1) outer side is along out_u (+X side for +X leg); for adduction inner side is along out_u if out_u is side dir?
        # Make sure direction OUTWARD from body midline is outward_s:
        hsx = float(ps.pb.pos(f"thigh.{s}")[0]) - float(ps.pelvis_pos[0])
        outward_s = np.array([1.0 if hsx >= 0 else -1.0, 0.0, 0.0])
        pad_dict[s] = (p_th + outward_s * (-0.098), outward_s)
    pm = P.SceneMesh()
    _draw_hip_machine_fixed(pm, seat_top, F, pad_dict["L"], pad_dict["R"])
    for s in ("L", "R"):
        hsx = float(ps.pb.pos(f"thigh.{s}")[0]) - float(ps.pelvis_pos[0])
        s_out = np.array([1.0 if hsx >= 0 else -1.0, 0.0, 0.0])
        hp = s_out * 0.27 + np.array([0.0, seat_top[1] + 0.05, seat_top[2] + 0.10])
        pm.cylinder(hp, (s_out[0] * 0.22, seat_top[1] - 0.04, seat_top[2] - 0.05), 0.014, 0.014, segs=10,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        C.arm_to(ps, s, hp, pn=-s_out, hd_hint=s_out, b_ax=None,
                 pole=s_out * 0.85 - UPW * 0.35, grip=0.75)
    return fd(ps, pm, ['adductors'], {'glutes': 0.15}, az=26, el=15, glow=0.95 + 0.25 * t)


def ex90(rig, t):
    pm = P.SceneMesh()
    mat_top = mat_slab(pm, (0.0, 0.0), length=2.15, width=1.30, top_y=0.02)
    ps = Pose(rig)
    S_fix = np.array([0.0, mat_top + 0.195, -0.46])
    e = math.radians(lerp_num(9.0, -28.0, t))
    up_t = normalize(np.array([0.0, math.sin(e), -math.cos(e)]))
    fr_t = normalize(UPW - np.dot(UPW, up_t) * up_t)
    sh_torso(ps, S_fix, up_t, fr_t, spine_flex=0.0, neck_flex=lerp_num(12.0, 16.0, t), head_flex=8.0)
    hL = ps.pb.pos("thigh.L"); hR = ps.pb.pos("thigh.R")
    hip_m = 0.5 * (hL + hR)
    # Fixed foot sole positions on mat near midline (computed once from fixed S_fix hips so independent of t!):
    # Hip mid XZ stays very close at bottom; use fixed world Z for feet = S_fix.z + 0.94 (comfortable frog sole position):
    z_sole_fixed = float(S_fix[2]) + 0.95  # soles ~0.49m forward of bottom hips
    for s in ("L", "R"):
        sx_s = 1.0 if ps.pb.pos(f"thigh.{s}")[0] >= hip_m[0] else -1.0
        ank_t = np.array([sx_s * 0.075, mat_top + 0.075, z_sole_fixed])
        # Toes point inward/up so soles face each other across midline (sole normal along -sx_s):
        td = normalize(np.array([-sx_s * 0.55, 0.45, 0.70]))
        sd = normalize(np.array([-sx_s * 0.8, 0.3, 0.0]))
        ps.leg_ik(s, ankle=ank_t, toe_dir=td, sole_dir=sd,
                  knee_pole=normalize(np.array([sx_s * 2.0, 0.15, 0.15])))
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.palm_floor(s, palm_xz=(sx * 0.42, -0.10), hand_dir=np.array([0.0, 0.0, 1.0]),
                      floor_y=mat_top + 0.03, grip=0.15, elbow_pole=np.array([sx * 0.9, 0.35, 0.2]))
    return fd(ps, pm, ["glutes"], {"abductors": 0.3, "hamstrings": 0.15},
              floor_y=0.0, az=46, el=30, glow=0.95 + 0.25 * t)


def _side_lying_clam_base(rig, mat_y=0.02, knee_flex=98.0):
    """Side-lying on LEFT side on mat (top surface y=mat_y). Body aligned so hips->shoulders is -Z (head at -Z,
    legs extend toward +Z), belly/chest faces +X, left side lies on mat (-Y). Shifts pelvis vertically until
    whole posed body minimum Y sits at mat_y + 0.005. Also used for 128 Open Book."""
    ps = Pose(rig)
    up = np.array([0.0, 0.0, -1.0])
    fr = np.array([1.0, 0.0, 0.0])
    pel = np.array([0.0, mat_y + 0.24, 0.0])
    for _ in range(4):
        base_torso(ps, pel, up, fr, spine_flex=2.0, neck_flex=16.0, head_flex=10.0)
        ps.leg_fk("L", hip_flex=46.0, hip_abd=0.0, knee_flex=knee_flex,
                  toe_dir=np.array([0.35, 0.0, 1.0]), sole_dir=np.array([0.9, -0.3, -0.3]))
        ps.leg_fk("R", hip_flex=46.0, hip_abd=-10.0, knee_flex=knee_flex,
                  toe_dir=np.array([0.35, 0.0, 1.0]), sole_dir=np.array([0.9, 0.3, -0.3]))
        ps.arm_fk("L", ua_dir=normalize(np.array([-0.15, 0.0, -1.0])), ua_front=np.array([1.0, 0, 0]),
                  fa_dir=normalize(np.array([-0.05, 0.05, -1.0])), fa_front=np.array([1.0, 0, 0]),
                  hand_dir=normalize(np.array([0.0, 0.1, -1.0])), palm_dir=np.array([-1.0, 0, 0]), grip=0.2, u_lean=2.0)
        pos, _ = ps.pb.skin()
        pel = pel + np.array([0.0, (mat_y + 0.005) - float(pos[:, 1].min()), 0.0])
    base_torso(ps, pel, up, fr, spine_flex=2.0, neck_flex=16.0, head_flex=10.0)
    ps.leg_fk("L", hip_flex=46.0, hip_abd=0.0, knee_flex=knee_flex,
              toe_dir=np.array([0.35, 0.0, 1.0]), sole_dir=np.array([0.9, -0.3, -0.3]))
    ps.arm_fk("L", ua_dir=normalize(np.array([-0.15, 0.0, -1.0])), ua_front=np.array([1.0, 0, 0]),
              fa_dir=normalize(np.array([-0.05, 0.05, -1.0])), fa_front=np.array([1.0, 0, 0]),
              hand_dir=normalize(np.array([0.0, 0.1, -1.0])), palm_dir=np.array([-1.0, 0, 0]), grip=0.2, u_lean=2.0)
    return ps


def ex91(rig, t):
    mat_y = 0.02
    pm = P.SceneMesh()
    mat_slab(pm, (0.0, 0.28), length=2.4, width=1.2, top_y=mat_y)
    ps = _side_lying_clam_base(rig, mat_y, knee_flex=98.0)
    hipL = ps.pb.pos("thigh.L"); knL = ps.pb.pos("shin.L"); ankL = ps.pb.pos("foot.L")
    ankR_t = np.array([float(ankL[0]) + 0.01, float(ankL[1]) + 0.08, float(ankL[2]) - 0.03])
    hipR = ps.pb.pos("thigh.R")
    c_mid = 0.5 * (hipR + ankR_t)
    pole0 = normalize(knL - c_mid)
    op = math.radians(lerp_num(4.0, 48.0, t))
    up_p = normalize(UPW - np.dot(UPW, pole0) * pole0)
    pole_t = normalize(pole0 * math.cos(op) + up_p * math.sin(op))
    ps.leg_ik("R", ankle=ankR_t, toe_dir=normalize(np.array([0.35, 0.0, 1.0])),
              sole_dir=normalize(np.array([0.88, -0.25, -0.2])), knee_pole=pole_t)
    planar_arm_fk(ps, "R", ua_dir=normalize(np.array([0.08, -0.18, 1.0])),
                  fa_dir=normalize(np.array([0.08, -0.22, 1.0])), palm_dir=np.array([-1.0, -0.2, 0.0]), grip=0.25)

    # Tight resistance band ring encircling BOTH thighs right above knees in plane perpendicular to thigh axis:
    knR = ps.pb.pos("shin.R")
    thL_c = hipL * 0.22 + knL * 0.78
    thR_c = hipR * 0.22 + knR * 0.78
    c_loop = 0.5 * (thL_c + thR_c)
    avg_th = normalize(0.5 * ((knL - hipL) + (knR - hipR)))
    sep = thR_c - thL_c
    sep = sep - np.dot(sep, avg_th) * avg_th
    span_half = float(np.linalg.norm(sep)) * 0.5
    ax1 = normalize(sep) if span_half > 0.015 else normalize(UPW - np.dot(UPW, avg_th) * avg_th)
    ax2 = normalize(np.cross(avg_th, ax1))
    pts = []
    for k in range(25):
        a = 2.0 * math.pi * k / 24.0
        pts.append(c_loop + ax1 * (math.cos(a) * (span_half + 0.066)) + ax2 * (math.sin(a) * 0.068))
    pm.tube(pts, 0.010, P.COL_BAND, (0.25, 30.0), segs=8)
    # Back-side view (-X side = az~-82) with slight elevation so lifter's knees bend toward depth and abduction lifts up in screen Y:
    return fd(ps, pm, ["abductors"], {"glutes": 0.25}, az=-86, el=24, glow=0.95 + 0.25 * t)


# ---------------------------------------------------------------------------
# 92 Glute-Focused Back Extension & 93 Standing Calf Raise & 94 Seated Calf Raise
# ---------------------------------------------------------------------------

def ex92(rig, t):
    pad_y = 0.86
    pm = P.SceneMesh()
    top_c = np.array([0.0, pad_y, -0.12])
    pm.box((top_c[0], top_c[1] - 0.033, top_c[2]), (0.19, 0.033, 0.16), col=P.COL_PAD, spec=P.SPEC_PAD)
    pm.cylinder((0.0, pad_y - 0.10, 0.02), (0.0, 0.12, -0.86), 0.035, 0.035, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    for sx in (-0.17, 0.17):
        pm.cylinder((sx, 0.02, -0.04), (sx, pad_y - 0.09, -0.04), 0.024, 0.024, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx, pad_y - 0.08, -0.12), (sx * 1.95, 0.35, -0.80), 0.022, 0.022, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((sx * 1.95, 0.02, -0.88), (sx * 1.95, pad_y + 0.13, -0.80), 0.024, 0.024, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sx * 1.95, 0.02, -0.46), (0.035, 0.02, 0.46), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((-0.30, pad_y - 0.09, 0.0), (0.30, pad_y - 0.09, 0.0), 0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)

    ps = Pose(rig)
    up_pel = np.array([0.0, math.sin(math.radians(5.0)), math.cos(math.radians(5.0))])
    front_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_pel) * up_pel)
    pel = np.array([0.0, pad_y + 0.11, -0.07])
    sflex = lerp_num(42.0, 0.0, t)
    base_torso(ps, pel, up_pel, front_b, spine_flex=sflex, chest_flex=lerp_num(16.0, 4.0, t),
               neck_flex=lerp_num(14.0, 8.0, t), head_flex=8.0)
    for s in ("L", "R"):
        hx = ps.pb.pos(f"thigh.{s}")[0]
        sgn = 1.0 if hx >= 0 else -1.0
        td = normalize(np.array([sgn * 0.45, -0.35, -0.85]))
        ps.leg_ik(s, ankle=np.array([hx, pad_y + 0.02, -0.78]), toe_dir=td,
                  sole_dir=np.array([0.0, -0.95, 0.3]), knee_pole=UPW)
    lat_c = np.array([1.0, 0.0, 0.0])
    for s in ("L", "R"):
        ank_p = ps.pb.pos(f"foot.{s}")
        ax, az = float(ank_p[0]), float(ank_p[2])
        for dy in (-0.065, 0.075):
            rc = np.array([ax, pad_y + 0.02 + dy, az - 0.01])
            pm.cylinder(rc - lat_c * 0.075, rc + lat_c * 0.075, 0.035, 0.035, segs=16, col=P.COL_PAD, spec=P.SPEC_PAD)

    # Hands crossed firmly on upper chest via clean FK in body basis (upper arms down along sides, forearms across chest):
    sh_m = C.sh_mid(ps)
    lat_l = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    fr_o = normalize(ps.front_dir - np.dot(ps.front_dir, ps.up_dir) * ps.up_dir)
    # Humerus pointing from shoulder down along trunk slightly back; forearm across chest:
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        ua_d = normalize(-ps.up_dir * 0.78 + fr_o * 0.42 - out_s * 0.25)
        fa_d = normalize(-out_s * 0.85 + ps.up_dir * 0.22 + fr_o * 0.30)
        # Place forearm slightly higher on chest by setting wrist target via arm_ik from wrist on chest skin (front skin + 0.06):
        gt = sh_m + ps.up_dir * (-0.05) + fr_o * 0.19 - out_s * 0.08
        C.arm_to(ps, s, gt, pn=normalize(-fr_o), hd_hint=normalize(-out_s * 0.8 + ps.up_dir * 0.2),
                 b_ax=None, pole=normalize(out_s * 0.9 - ps.up_dir * 0.5), grip=0.6)
    return fd(ps, pm, ["glutes", "hamstrings"], {"lower_back": 0.25}, az=68, el=26, glow=0.95 + 0.25 * t)


def ex93(rig, t):
    plat_y = 0.14
    pm = P.SceneMesh()
    plat_cz = 0.06
    pm.box((0.0, plat_y * 0.5, plat_cz), (0.36, plat_y * 0.5, 0.24), col=(0.12, 0.14, 0.18), spec=(0.2, 30.0))
    pm.box((0.0, plat_y + 0.001, plat_cz), (0.35, 0.001, 0.23), col=(0.16, 0.18, 0.12), spec=(0.2, 30.0))
    # Fixed guide rods at x = +-0.36, z = -0.06 up to y=2.0:
    for sx in (-0.36, 0.36):
        pm.cylinder((sx, 0.02, -0.06), (sx, 2.0, -0.06), 0.022, 0.022, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.box((sx, plat_y * 0.45, -0.02), (0.024, plat_y * 0.45, 0.12), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((-0.36, 2.0, -0.06), (0.36, 2.0, -0.06), 0.024, 0.024, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)

    ps = Pose(rig)
    # Pelvis rises by ~0.055 as heels lift so knees extend comfortably:
    pel = np.array([0.0, plat_y + 0.87 + 0.055 * float(t), 0.0])
    base_torso(ps, pel, UPW, np.array([0.0, 0.0, 1.0]), spine_flex=0.0, neck_flex=0.0)
    # Verified heel raise: pf 0 -> 32 deg rotates foot so sole lowest point (ball/toes) stays EXACTLY on plat_y while heel lifts 13cm!
    pf = lerp_num(0.0, 32.0, t)
    Rf = rot_axis(np.array([1.0, 0.0, 0.0]), pf)
    td = normalize(Rf @ np.array([0.0, 0.0, 1.0]))
    sd = normalize(Rf @ np.array([0.0, -1.0, 0.0]))
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0  # L at +X for front=+Z
        ps.foot_floor(s, ankle_xz=(sx * 0.15, -0.02), toe_dir=td, sole_dir=sd,
                      floor_y=plat_y, knee_pole=np.array([sx * 0.08, 0.25, 1.0]))

    # Shoulder pads sit right ON shoulders (measured shoulder skin approx via sh joint y + 0.085) with handles below/front:
    shL = ps.pb.pos("upper_arm.L"); shR = ps.pb.pos("upper_arm.R")
    for sh in (shL, shR):
        sgn = 1.0 if sh[0] > 0 else -1.0
        pad_c = np.array([float(sh[0]), float(sh[1]) + 0.088, float(sh[2]) - 0.02])
        pm.box(pad_c, (0.075, 0.03, 0.10), col=P.COL_PAD, spec=P.SPEC_PAD)
        rod_p = np.array([sgn * 0.36, float(sh[1]) + 0.088, -0.06])
        pm.cylinder(pad_c, rod_p, 0.018, 0.018, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sgn * 0.36, float(sh[1]) + 0.088, -0.06), (0.032, 0.045, 0.032), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Handle bar fixed relative to shoulder pad extending forward for grip:
        hp = np.array([sgn * 0.21, float(sh[1]) + 0.02, float(sh[2]) + 0.15])
        pm.cylinder(pad_c + np.array([sgn * 0.04, 0, 0.05]), hp, 0.014, 0.014, segs=8, col=P.COL_FRAME, spec=P.SPEC_METAL)
    for s in ("L", "R"):
        sh = ps.pb.pos(f"upper_arm.{s}")
        sgn = 1.0 if sh[0] >= 0 else -1.0
        hp = np.array([sgn * 0.21, float(sh[1]) + 0.02, float(sh[2]) + 0.15])
        C.arm_to(ps, s, hp, pn=np.array([0.0, -1.0, 0.0]), hd_hint=normalize(np.array([0.0, -0.4, 1.0])),
                 b_ax=None, pole=normalize(np.array([sgn * 0.7, -0.8, 0.0])), grip=0.85)
    return fd(ps, pm, ["calves"], None, az=46, el=14, glow=1.0 + 0.2 * t)


def ex94(rig, t):
    seat_top = np.array([0.0, 0.46, -0.05])
    F = np.array([0.0, 0.0, 1.0])
    pm = P.SceneMesh()
    M.add_stool(pm, seat_top, seat_w=0.36, seat_d=0.34, floor_y=0.0)
    plat_y = 0.10
    pm.box((0.0, plat_y * 0.5, 0.32), (0.30, plat_y * 0.5, 0.24), col=(0.12, 0.14, 0.18), spec=(0.2, 30.0))

    ps = Pose(rig)
    seat_on_pad(ps, seat_top, F, lean_deg=-4.0, spine_flex=0.0, neck_flex=0.0)
    # Verified heel raise via foot_floor on fixed platform plat_y (sole lowest point stays on plat_y, heel rises!):
    pf = lerp_num(0.0, 34.0, t)
    Rf = rot_axis(np.array([1.0, 0.0, 0.0]), pf)
    td = normalize(Rf @ np.array([0.0, 0.0, 1.0]))
    sd = normalize(Rf @ np.array([0.0, -1.0, 0.0]))
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.155, 0.27), toe_dir=td, sole_dir=sd,
                      floor_y=plat_y, knee_pole=np.array([sx * 0.1, 0.5, 1.0]))

    # Quad pad bar resting on top of thighs (measured from thigh joints so sits on quads cleanly):
    pad_pts = []
    for s in ("L", "R"):
        h_s = ps.pb.pos(f"thigh.{s}"); k_s = ps.pb.pos(f"shin.{s}")
        pad_pts.append(h_s * 0.35 + k_s * 0.65 + np.array([0.0, 0.078, 0.0]))
    pc_mid = 0.5 * (pad_pts[0] + pad_pts[1]); pc_mid[0] = 0.0
    bar_y, bar_z = float(pc_mid[1]), float(pc_mid[2])
    hip_m_y = float(0.5 * (ps.pb.pos("thigh.L")[1] + ps.pb.pos("thigh.R")[1]))
    piv_y, piv_z = hip_m_y - 0.03, float(seat_top[2]) + 0.02
    for sgn in (-1.0, 1.0):
        pm.cylinder((sgn * 0.31, 0.04, piv_z - 0.08), (sgn * 0.31, piv_y, piv_z), 0.028, 0.028, segs=12,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((sgn * 0.31, 0.02, piv_z - 0.08), (0.04, 0.02, 0.22), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder(np.array([-0.33, bar_y, bar_z]), np.array([0.33, bar_y, bar_z]), 0.022, 0.022, segs=14,
                col=P.COL_BAR, spec=P.SPEC_METAL)
    for sgn in (-1.0, 1.0):
        rp = np.array([sgn * 0.115, bar_y, bar_z])
        pm.cylinder(rp - np.array([0.075, 0, 0]), rp + np.array([0.075, 0, 0]), 0.046, 0.046, segs=18,
                    col=P.COL_PAD, spec=P.SPEC_PAD)
        p0 = np.array([sgn * 0.31, piv_y, piv_z]); p1 = np.array([sgn * 0.31, bar_y, bar_z])
        pm.cylinder(p0, p1, 0.018, 0.018, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        # Weight plates on lever arm outside (moving with lever):
        mid_lp = p0 * 0.35 + p1 * 0.65
        pm.cylinder(mid_lp - np.array([sgn * 0.025, 0, 0]), mid_lp + np.array([sgn * 0.025, 0, 0]), 0.13, 0.13, segs=24,
                    col=P.COL_PLATE, spec=P.SPEC_RUBBER)
    for s in ("L", "R"):
        sgn = 1.0 if s == "L" else -1.0
        C.arm_to(ps, s, np.array([sgn * 0.20, bar_y + 0.035, bar_z]), pn=-np.array([sgn, 0.0, 0.0]),
                 hd_hint=np.array([sgn, 0.0, 0.0]), b_ax=None, pole=normalize(np.array([sgn * 0.9, 0.3, -0.3])), grip=0.7)
    return fd(ps, pm, ["calves"], None, az=52, el=18, glow=1.0 + 0.2 * t)


# ---------------------------------------------------------------------------
# 95 Leg Press Calf Raise & 96 Tibialis Raise
# ---------------------------------------------------------------------------

def ex95(rig, t):
    """Leg press calf raise on locked leg press footplate: soles stay on fixed footplate plane while heels press & lift."""
    H, Pn, latL_f, pad_pt, hip_ref, sh_mid_ref = _legpress_fixed_refs(rig)
    ps = Pose(rig)
    torso_on_pad(ps, pad_pt, H, Pn, mode="supine", spine_flex=0.0, neck_flex=7.0, head_flex=4.0)
    d_fp = 0.83  # fixed footplate distance from pad_pt along -H
    fp_c_top = pad_pt - H * d_fp + Pn * 0.13  # fixed point on footplate plane (normal H)

    # Foot rotation on footplate: neutral sole faces -H (into plate), toes point along Pn (up chest normal).
    # Rotation axis cross(toe0=Pn, sole0=-H) -> +pf tilts toes toward plate & lifts heel toward lifter (+H) for pf>0!
    toe0 = normalize(Pn)
    sole0 = normalize(-H)
    ax_lat = normalize(np.cross(toe0, sole0))
    pf = math.radians(lerp_num(-12.0, 34.0, t))
    Rf = rot_axis(ax_lat, float(pf))
    td = normalize(Rf @ toe0)
    sd = normalize(Rf @ sole0)
    # Compute ankle positions so ball/toe anchor stays near plate & sole bottom touches footplate plane:
    hip_m = C.hip_mid(ps)
    m_ft = rig.midx["foot.L"]
    for s in ("L", "R"):
        sdir = np.array([1.0 if s == "L" else -1.0, 0.0, 0.0])
        # L hip in this supine orientation is +X (verified hipL x=+0.11 earlier):
        sdir = np.array([1.0, 0.0, 0.0]) if ps.pb.pos(f"thigh.{s}")[0] >= hip_m[0] else np.array([-1.0, 0.0, 0.0])
        # Initial ankle point above plate along +H by 0.09:
        anc_plate = fp_c_top + sdir * 0.15
        ank = anc_plate + H * 0.09 + td * 0.03
        b_rest = ps.sole_bot_rest[s]
        m_fs = rig.midx[f"foot.{s}"]
        for _ in range(4):
            ps.leg_ik(s, ankle=ank, toe_dir=td, sole_dir=sd, knee_pole=normalize(Pn + sdir * 0.1))
            Msk = ps.pb.Mskin[m_fs]
            pts = b_rest @ Msk[:3, :3].T + Msk[:3, 3]
            off_min = float(((pts - fp_c_top) @ H).min())  # signed distance from footplate plane along +H (into lifter)
            ank = ank + H * (-off_min)
        ps.leg_ik(s, ankle=ank, toe_dir=td, sole_dir=sd, knee_pole=normalize(Pn + sdir * 0.1))

    pm = P.SceneMesh()
    pad_between(pm, pad_pt - H * 0.12, pad_pt + H * 0.96, width=0.35, thick=0.08, normal_dir=Pn, leg_floor_y=None)
    for sgn in (-1.0, 1.0):
        bx = pad_pt + np.array([sgn * 0.25, 0, 0])
        pm.cylinder(bx - H * 0.10 - Pn * 0.09, bx + H * 0.88 - Pn * 0.09, 0.028, 0.028, segs=12,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)
        for so in (0.08, 0.78):
            foot_p = bx + H * so - Pn * 0.10
            hx, hy, hz = float(foot_p[0]), float(foot_p[1]), float(foot_p[2])
            hh = max(0.06, hy)
            pm.box((hx, hy - hh * 0.5, hz), (0.026, hh * 0.5, 0.026), col=P.COL_FRAME, spec=P.SPEC_METAL)
            pm.box((hx, 0.015, hz), (0.06, 0.015, 0.18), col=P.COL_FRAME, spec=P.SPEC_METAL)
        h_base = pad_pt + H * 0.30 + Pn * 0.05 + np.array([sgn * 0.23, 0, 0])
        h_tip = h_base + Pn * 0.13 + H * 0.06
        pm.cylinder(h_base, h_tip, 0.012, 0.012, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder(bx + H * 0.28 - Pn * 0.04, h_base, 0.016, 0.016, segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
        r_a = pad_pt - H * 0.38 + np.array([sgn * 0.40, 0, 0]) - Pn * 0.06
        r_b = pad_pt - H * 1.22 + np.array([sgn * 0.40, 0, 0]) - Pn * 0.06
        pm.cylinder(r_a, r_b, 0.028, 0.028, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
    Bfp, _, _, _ = basis_from_normal_normal(H, Pn)
    pm.box(fp_c_top - H * 0.03, (0.38, 0.03, 0.33), col=(0.14, 0.16, 0.20), rot=Bfp, spec=(0.3, 40.0))

    for s in ("L", "R"):
        sx_dir = np.array([1.0 if s == "L" else -1.0, 0.0, 0.0])
        # Match side sign of handle to shoulder x:
        if ps.pb.pos(f"upper_arm.{s}")[0] < pad_pt[0]:
            sx_dir = -sx_dir
        h_base = pad_pt + H * 0.30 + Pn * 0.05 + sx_dir * 0.23
        h_tip = h_base + Pn * 0.13 + H * 0.06
        gt = 0.5 * (h_base + h_tip)
        C.arm_to(ps, s, gt, pn=normalize(Pn * 0.5 + H * 0.3), hd_hint=normalize(Pn * 0.7 - H * 0.4),
                 b_ax=H, pole=normalize(sx_dir * 0.8 + Pn * 0.1), grip=0.85)
    fit = np.array([fp_c_top + np.array([0.38, 0, 0]), fp_c_top - np.array([0.38, 0, 0])])
    return fd(ps, pm, ["calves"], None, fit=fit, az=52, el=16, glow=1.0 + 0.2 * t)


def ex96(rig, t):
    pm = P.SceneMesh()
    mat_top = 0.004
    flat_wall(pm, (0.0, -0.30), width=1.5, height=2.25, thickness=0.10, face_normal=(0.0, 0.0, 1.0))
    mat_slab(pm, (0.0, 0.06), length=1.5, width=1.0, top_y=mat_top)
    ps = Pose(rig)
    pel = np.array([0.0, 0.89, -0.10])
    up_b, fr_b, fh = __import__("scene_kit").torso_lean_vecs(-3.0, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=0.0, neck_flex=0.0)
    dors = lerp_num(2.0, 45.0, t)
    Rf = rot_axis(np.array([1.0, 0.0, 0.0]), -dors)
    td = normalize(Rf @ np.array([0.0, 0.0, 1.0]))
    sd = normalize(Rf @ np.array([0.0, -1.0, 0.0]))
    for s in ("L", "R"):
        ps.foot_floor(s, ankle_xz=(0.16 if s == "L" else -0.16, 0.12), toe_dir=td, sole_dir=sd,
                      floor_y=mat_top, knee_pole=np.array([0.0, 0.2, 1.0]))
    arms_down_relaxed(ps, elbow_flex=12.0, abd=10.0, grip=0.2)
    return fd(ps, pm, ["tibialis"], None, az=86, el=12, glow=1.05)


# ---------------------------------------------------------------------------
# Dictionary export
# ---------------------------------------------------------------------------

FAM3 = {
    64: ex64, 65: ex65, 66: ex66, 67: ex67, 68: ex68, 69: ex69, 70: ex70, 71: ex71,
    72: ex72, 73: ex73, 74: ex74, 75: ex75, 76: ex76, 77: ex77, 78: ex78, 79: ex79,
    80: ex80, 81: ex81, 82: ex82, 83: ex83, 84: ex84, 85: ex85, 86: ex86, 87: ex87,
    88: ex88, 89: ex89, 90: ex90, 91: ex91, 92: ex92, 93: ex93, 94: ex94, 95: ex95, 96: ex96,
}
