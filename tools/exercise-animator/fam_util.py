"""Shared fixed-prop & exact-contact helpers for FAM2, FAM3 and FAM4 (built on common3d)."""
from __future__ import annotations

import math
import numpy as np

from engine import Rig, normalize
from poses import Pose, rot_axis, lerp
import props as P
import machines as M
from poseutil import base_torso, seat_on_pad, torso_on_pad
from scene_kit import (
    UPW, VOLT, FrameData, press_pose, draw_press_bench, chest_surface_ref,
    draw_bb, bb_at_axis, draw_db, draw_dbs_pair, legs_floor, sh_torso, add_mat_thin,
    volt_arrow, torso_lean_vecs, bb_hand_pose, min_foot_y, sh_pos,
)
import common3d as C

EULER_FWD = (0.0, 0.0, 1.0)


def stand_f(rig: Rig, pel=(0.0, 0.935, 0.0), lean=0.0, fwd=(0.0, 0.0, 1.0),
            half_stance=0.155, fwd_L=0.0, fwd_R=0.0, cxz=None, floor_y=0.0,
            knee_out=0.20, toe_out=12.0, fh_fixed=None, **tkw):
    """Standing/hinged torso via C.stand followed by fixed-stance legs on `floor_y`."""
    ps, up, fr, fh = C.stand(rig, pel=pel, lean=lean, fwd=fwd, **tkw)
    f_use = fh if fh_fixed is None else fh_fixed
    C.legs_on_floor(ps, half_stance=half_stance, fwd_L=fwd_L, fwd_R=fwd_R, cxz=cxz,
                    floor_y=floor_y, fh=f_use, knee_out=knee_out, toe_out=toe_out)
    return ps, up, fr, fh


def ez_bar_at(pm: P.SceneMesh, gL, gR, plates=True, half_len=0.62, fit_half=0.70):
    """P.add_ez_bar positioned so its W-bent shaft passes right through measured grip centers gL & gR."""
    gL = np.asarray(gL, dtype=np.float64)
    gR = np.asarray(gR, dtype=np.float64)
    ax = normalize(gL - gR)
    c_mid = 0.5 * (gL + gR)
    gh = 0.5 * float(np.linalg.norm(gL - gR))
    up = UPW - np.dot(UPW, ax) * ax
    perp = normalize(up if np.linalg.norm(up) > 1e-4 else np.array([0.0, 0.0, 1.0]) - ax[2] * ax)
    xg = float(np.clip(gh, 0.12, 0.46))
    yoff = 0.028 * math.sin(2.0 * math.pi * (xg - 0.12) / 0.34) if 0.12 < gh < 0.46 else 0.0
    center = c_mid - perp * yoff
    P.add_ez_bar(pm, center, axis=ax, half_len=half_len, plates=plates)
    return np.array([c_mid + ax * fit_half, c_mid - ax * fit_half])


def cable_station_fixed(pm: P.SceneMesh, col_xz, pulley_pt, cable_ends,
                        stack_dir=None, floor_y=0.0, column_h=None):
    """Fixed tall cable column + fixed boom to fixed pulley_pt + fixed weight stack.
    Draws ONE straight taut cable from pulley_pt to each point in `cable_ends` (list of 3-vectors).
    Frame, boom, pulley and stack are 100% independent of `t` when col_xz & pulley_pt are fixed constants.
    """
    gx, gz = float(col_xz[0]), float(col_xz[1])
    pw = np.asarray(pulley_pt, dtype=np.float64)
    py = float(pw[1])
    ch = float(column_h) if column_h is not None else max(2.08, py + 0.16)
    # Column post & sturdy base:
    pm.box((gx, floor_y + ch * 0.5, gz), (0.034, ch * 0.5, 0.034), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((gx, floor_y + 0.02, gz), (0.22, 0.02, 0.42), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Stack position (fixed relative to fixed column & fixed pulley horizontal direction):
    if stack_dir is not None:
        bd = C.horiz(np.asarray(stack_dir, dtype=np.float64), (0.0, 0.0, -1.0))
    else:
        bd = C.horiz(np.array([gx - pw[0], 0.0, gz - pw[2]]), (0.0, 0.0, -1.0))
    sbx, sbz = gx + bd[0] * 0.25, gz + bd[2] * 0.25
    M.add_weight_stack(pm, np.array([sbx, floor_y + 0.055, sbz]), n_plates=10)
    pm.cylinder((gx, floor_y + 0.035, gz), (sbx, floor_y + 0.035, sbz), 0.025, 0.025,
                segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Fixed horizontal boom from column at pulley height to pulley center:
    col_top_joint = np.array([gx, py, gz])
    if np.linalg.norm(pw - col_top_joint) > 0.03:
        pm.cylinder(col_top_joint, pw, 0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Pulley wheel axis perpendicular to boom horizontal direction (fixed):
    cd = C.horiz(np.array([pw[0] - gx, 0.0, pw[2] - gz]), (0.0, 0.0, -1.0))
    ax_p = normalize(np.cross(UPW, cd))
    pm.cylinder(pw - ax_p * 0.018, pw + ax_p * 0.018, 0.048, 0.048, segs=20,
                col=(0.21, 0.23, 0.28), spec=P.SPEC_METAL)
    # Taut cables to given handle attach points:
    for p in cable_ends:
        P.cable_line(pm, pw, np.asarray(p, dtype=np.float64), sag=0.0, col=(0.56, 0.60, 0.68), radius=0.0043)


def rope_ends_with_cables(pm: P.SceneMesh, pulley_pt, ps: Pose, sides=("L", "R"), half=0.05):
    """Draws knurled rope-end handles in each fist along knuckle_axis and straight rope cables
    from fixed pulley_pt to each grip center."""
    pw = np.asarray(pulley_pt, dtype=np.float64)
    for s in sides:
        gc = ps.grip_center(s)
        ka = ps.knuckle_axis(s)
        M.add_knuckle_handle(pm, gc, ka, half_len=half, r=0.0135, col=(0.12, 0.14, 0.17))
        P.cable_line(pm, pw, gc, sag=0.0, col=(0.16, 0.17, 0.20), radius=0.0058)


def back_squat_bar(ps: Pose):
    """Bar position resting on upper-trap shelf (computed from posed shoulder & hip joints)."""
    shL, shR = ps.pb.pos("upper_arm.L"), ps.pb.pos("upper_arm.R")
    shm = 0.5 * (shL + shR)
    latL = normalize(shL - shR)
    up_s = normalize(shm - C.hip_mid(ps))
    fr_s = normalize(ps.front_dir - np.dot(ps.front_dir, up_s) * up_s)
    latL = normalize(latL - np.dot(latL, up_s) * up_s)
    bar_c = shm - up_s * 0.030 - fr_s * 0.126
    return bar_c, latL, up_s, fr_s


def hold_bar_on_traps(ps: Pose, bar_c, latL, gh=0.35, up_s=None, fr_s=None):
    """Overhand grip on a barbell resting on lifter's upper back (`bar_c` on trap shelf)."""
    if up_s is None:
        up_s = ps.up_dir
    if fr_s is None:
        fr_s = ps.front_dir
    def pole_fn(s, gt):
        out = C.out_lat(ps, s)
        return normalize(out * 0.45 - UPW * 0.80 - fr_s * 0.30)
    pn = normalize(fr_s * 0.72 - UPW * 0.68)
    hd = normalize(-UPW * 0.7 + fr_s * 0.5)
    return C.pair_bar(ps, bar_c, latL, gh, pn=pn, hd=hd, pole_fn=pole_fn, grip=0.85, wrist_max=0.49)


def two_hand_db(pm: P.SceneMesh, gL, gR, head_r=0.084):
    """One large dumbbell held by both hands: shaft line passes through measured gL & gR."""
    gL = np.asarray(gL, dtype=np.float64)
    gR = np.asarray(gR, dtype=np.float64)
    ax = normalize(gL - gR)
    c = 0.5 * (gL + gR)
    half_sep = 0.5 * float(np.linalg.norm(gL - gR))
    hl = half_sep + 0.055
    pm.cylinder(c - ax * hl, c + ax * hl, 0.016, 0.016, segs=18, col=P.COL_BAR, spec=P.SPEC_METAL)
    h_c = hl + 0.034
    for sgn in (-1.0, 1.0):
        hc = c + ax * (sgn * h_c)
        pm.cylinder(hc - ax * 0.031, hc + ax * 0.031, head_r, head_r, segs=8,
                    col=P.COL_RUBBER, spec=P.SPEC_RUBBER)
    e1 = c + ax * (h_c + 0.04)
    e2 = c - ax * (h_c + 0.04)
    return np.array([e1, e2])


def seat_stool(ps: Pose, pm: P.SceneMesh, seat_top=(0.0, 0.46, 0.0), F=(0.0, 0.0, 1.0),
               lean_deg=0.0, stool_w=0.36, stool_d=0.34, floor_y=0.0, **kw):
    """Seat lifter on a fixed backless stool (pad top at seat_top, legs to floor) — fixed over t when args fixed."""
    p0 = np.asarray(seat_top, dtype=np.float64)
    seat_on_pad(ps, p0, C.horiz(F, (0.0, 0.0, 1.0)), lean_deg=lean_deg, **kw)
    M.add_stool(pm, p0, seat_w=stool_w, seat_d=stool_d, floor_y=floor_y)
    return p0


def relaxed_arm_fk(ps: Pose, s: str, side_flex=6.0, shoulder_flex=4.0, elbow_flex=14.0, palm_inward=True):
    """Natural relaxed arm hanging beside body via anatomical FK (no IK flips)."""
    ps.arm_angles(s, shoulder_flex=shoulder_flex, shoulder_abd=side_flex, shoulder_rot=0.0,
                  elbow_flex=elbow_flex, grip=0.45)
    fa = normalize(ps.pb.pos(f"hand.{s}") - ps.pb.pos(f"forearm.{s}"))
    out = C.out_lat(ps, s)
    pn = normalize(-out + ps.front_dir * 0.35) if palm_inward else normalize(ps.front_dir)
    hd = fa
    ps.hand(s, hd, pn, grip=0.45, u_lean=2.0)


def frame(ps, pm, primary, secondary=None, fit=None, az=40.0, el=14.0, glow=1.0, floor_y=0.0, up=UPW):
    return C.make_fd(ps, pm, primary, secondary=secondary, fit=fit, az=az, el=el,
                     glow=glow, floor_y=floor_y, up_hint=up)
