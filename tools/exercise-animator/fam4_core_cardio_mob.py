"""FAM4 — Core, Cardio & Mobility exercises (indices 97..135 of exercises.json).

Convention: fn(rig, t) with t in [0, 1] (t=0 start/stretch, t=1 peak/lockout), looping seamlessly via loop_u.
Fixed equipment is computed ONLY from fixed constants (or cached ref geometry independent of t).
"""
from __future__ import annotations

import math
import numpy as np

from engine import Rig, normalize, axis_angle_rot
from poses import Pose, rot_axis
from poseutil import base_torso, torso_on_pad, seat_on_pad
from scene_kit import UPW, VOLT, sh_torso, min_foot_y, torso_lean_vecs
import props as P
import machines as M
import common3d as C
import fam_util as U
from fam34_util import (
    sgn_side, mat_slab, basis_from_normal_normal, pad_between, flat_wall, foot_on_plane,
    leg_dirs, planar_arm_fk, hinge_thigh_shin, draw_bb_along_grips, fd, arms_down_relaxed,
    lerp_num, get_fixed_cache,
)


# ---------------------------------------------------------------------------
# Small shared pose helpers (pure functions of explicit arguments)
# ---------------------------------------------------------------------------

def _mat(pm, cxz=(0.0, 0.0), length=2.25, width=0.90):
    return mat_slab(pm, cxz, length=length, width=width, top_y=0.02)




def _set_hip_mid(ps, hm_des, up, fr, **kw):
    pel = np.asarray(hm_des, dtype=float).copy()
    for _ in range(2):
        base_torso(ps, pel, up, fr, **kw)
        hm = 0.5 * (ps.pb.pos("thigh.L") + ps.pb.pos("thigh.R"))
        pel = pel + (np.asarray(hm_des) - hm)
    base_torso(ps, pel, up, fr, **kw)
    return ps


def _plank_straight(rig, mat_y, hm_y, slope=0.10, spine_flex=0.0):
    """Explicit straight high-plank torso with fixed ground contact points on mat (sole on mat, palms on mat).
    Returns (ps, fixed_ank_xz_dict, fixed_palm_xz_dict) — caller may adjust via foot/palm IK."""
    up_b = normalize(np.array([0.0, float(slope), 1.0]))
    fr_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_b) * up_b)
    ps = Pose(rig)
    _set_hip_mid(ps, np.array([0.0, float(hm_y), -0.05]), up_b, fr_b,
                 spine_flex=spine_flex, neck_flex=14.0, head_flex=8.0)
    return ps

def _supine(ps, mat_y, z_pel=0.0, spine_flex=0.0, chest_flex=0.0, neck_flex=12.0, twist=0.0, elev=0.0, head_flex=4.0):
    e = math.radians(float(elev))
    H = normalize(np.array([0.0, math.sin(e), -math.cos(e)]))
    Pn = normalize(UPW - np.dot(UPW, H) * H)
    torso_on_pad(ps, np.array([0.0, mat_y + 0.012, float(z_pel)]), H, Pn, mode="supine",
                 spine_flex=spine_flex, chest_flex=chest_flex, neck_flex=neck_flex,
                 head_flex=head_flex, twist=twist)
    return H, Pn


def _supine_leg(ps, s, th_d, sh_d):
    """Leg on supine body: th_d (hip->knee) and sh_d (knee->ankle) explicit world unit vectors,
    toes pointing up toward ceiling (+Y) and sole facing forward along leg."""
    th_d = normalize(th_d)
    sh_d = normalize(sh_d)
    td = normalize(UPW + np.array([0.0, 0.0, 0.15]))
    sd = normalize(sh_d - np.dot(sh_d, td) * td) if np.linalg.norm(sh_d - np.dot(sh_d, td) * td) > 1e-4 else np.array([0.0, 0.0, 1.0])
    return leg_dirs(ps, s, th_d, sh_d, toe_d=td, sole_d=sd)


def _pushup_line(ps, mat_y, sh_z=0.20, slope=0.18, hip_flex=-4.0, knee_flex=4.0,
                 spine_flex=0.0, chest_flex=0.0, neck_flex=12.0, head_flex=8.0):
    """Straight-body pushup-line position (shoulders toward +Z, feet toward -Z) with toe bottom aligned on mat_y."""
    up_b = normalize(np.array([0.0, float(slope), 1.0]))
    fr_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_b) * up_b)
    sh_t = np.array([0.0, mat_y + 0.58, float(sh_z)])
    for _ in range(5):
        sh_torso(ps, sh_t, up_b, fr_b, spine_flex=spine_flex, chest_flex=chest_flex, neck_flex=neck_flex, head_flex=head_flex)
        for s in ("L", "R"):
            ps.leg_fk(s, hip_flex=hip_flex, knee_flex=knee_flex,
                      toe_dir=np.array([0.0, -0.92, 0.38]), sole_dir=np.array([0.0, -0.4, -0.92]))
        fy = min_foot_y(ps)
        sh_t = sh_t + np.array([0.0, float(mat_y) - float(fy), 0.0])
    sh_torso(ps, sh_t, up_b, fr_b, spine_flex=spine_flex, chest_flex=chest_flex, neck_flex=neck_flex, head_flex=head_flex)
    for s in ("L", "R"):
        ps.leg_fk(s, hip_flex=hip_flex, knee_flex=knee_flex,
                  toe_dir=np.array([0.0, -0.92, 0.38]), sole_dir=np.array([0.0, -0.4, -0.92]))
    return ps


def _forearm_plank(rig, mat_y, sflex=0.0, slope=0.16):
    """Verified forearm plank with straight legs, body minimum on mat via rigid height loop."""
    up_b = normalize(np.array([0.0, float(slope), 1.0]))
    fr_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_b) * up_b)

    def once(ps, sh_y):
        sh_t = np.array([0.0, float(sh_y), 0.20])
        sh_torso(ps, sh_t, up_b, fr_b, spine_flex=sflex, chest_flex=sflex * 0.5, neck_flex=14.0, head_flex=10.0)
        for s in ("L", "R"):
            ps.leg_fk(s, hip_flex=-4.0, knee_flex=4.0,
                      toe_dir=np.array([0.0, -0.85, 0.52]), sole_dir=np.array([0.0, -0.52, -0.85]))
        for s in ("L", "R"):
            sh_s = ps.pb.pos(f"upper_arm.{s}")
            sx = 1.0 if sh_s[0] >= 0 else -1.0
            E_des = np.array([float(sh_s[0]) * 0.95, float(sh_t[1]) - 0.28, float(sh_s[2]) - 0.02])
            hd = normalize(np.array([sx * 0.08, 0.0, 1.0]))
            pn = normalize(np.array([-sx * 0.9, -0.2, 0.0]))
            pole = normalize(np.array([sx * 0.2, -0.6, -0.8]))
            wt = E_des + np.array([0.0, 0.0, 0.23])
            for _ in range(3):
                ps.arm_ik(s, wrist=wt, hand_dir=hd, palm_dir=pn, elbow_pole=pole, grip=0.45)
                wt = wt + (E_des - ps.pb.pos(f"forearm.{s}"))
        return ps

    ps = Pose(rig)
    sy = 0.42
    for _ in range(5):
        once(ps, sy)
        sy += (mat_y + 0.004) - float(ps.pb.skin()[0][:, 1].min())
    once(ps, sy)
    return ps


def _quad_f(ps, mat_y, pel_y, sflex, neckf, chestf=0.0, hand_z=0.23):
    """Quadruped all-fours: shoulders along +Z, knees & shins resting along -Z on mat, palms on mat."""
    up_q = np.array([0.0, 0.0, 1.0]); fr_q = np.array([0.0, -1.0, 0.0])
    base_torso(ps, np.array([0.0, float(pel_y), -0.24]), up_q, fr_q,
               spine_flex=sflex, chest_flex=chestf, neck_flex=neckf, head_flex=8.0)
    for s in ("L", "R"):
        th_d = np.array([0.0, -1.0, 0.0]); sh_d = np.array([0.0, 0.0, -1.0])
        leg_dirs(ps, s, th_d, sh_d, toe_d=np.array([0.0, -0.05, -1.0]), sole_d=np.array([0.0, -1.0, 0.0]))
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.palm_floor(s, palm_xz=(sx * 0.21, float(hand_z)), hand_dir=np.array([0.0, 0.0, 1.0]),
                      floor_y=mat_y + 0.024, elbow_pole=np.array([sx * 0.55, 0.3, -0.45]), grip=0.04)
    return ps


def _quad_base(rig, mat_y, sflex=0.0, neckf=12.0, chestf=0.0):
    ps = Pose(rig)
    py = mat_y + 0.54
    for _ in range(4):
        _quad_f(ps, mat_y, py, sflex, neckf, chestf)
        ky = 0.5 * (ps.pb.pos("shin.L")[1] + ps.pb.pos("shin.R")[1])
        py += (mat_y + 0.065) - ky
    # Compute exact once (no post-align needed since pel position doesn't move limbs relative mat beyond loop convergence):
    _quad_f(ps, mat_y, py, sflex, neckf, chestf)
    return ps


def _side_lying_left(rig, mat_y=0.02, hip_flex_l=40.0, knee_flex_l=100.0, spine_flex=2.0):
    """Side-lying on LEFT side on mat (L side down -Y, head toward -Z, belly toward +X)."""
    ps = Pose(rig)
    up = np.array([0.0, 0.0, -1.0]); fr = np.array([1.0, 0.0, 0.0])
    pel = np.array([0.0, mat_y + 0.24, 0.0])

    def legs_and_torso(pel_now, p):
        base_torso(p, pel_now, up, fr, spine_flex=spine_flex, neck_flex=16.0, head_flex=10.0)
        p.leg_fk("L", hip_flex=hip_flex_l, hip_abd=0.0, knee_flex=knee_flex_l,
                 toe_dir=np.array([0.35, 0.0, 1.0]), sole_dir=np.array([0.9, -0.3, -0.3]))
        p.leg_fk("R", hip_flex=hip_flex_l, hip_abd=-10.0, knee_flex=knee_flex_l,
                 toe_dir=np.array([0.35, 0.0, 1.0]), sole_dir=np.array([0.9, 0.3, -0.3]))
        # Bottom arm L extended along mat toward head (-Z):
        p.arm_fk("L", ua_dir=normalize(np.array([-0.12, 0.0, -1.0])), ua_front=np.array([1.0, 0, 0]),
                 fa_dir=normalize(np.array([-0.05, 0.04, -1.0])), fa_front=np.array([1.0, 0, 0]),
                 hand_dir=normalize(np.array([0.0, 0.05, -1.0])), palm_dir=np.array([-1.0, 0, 0]), grip=0.2, u_lean=2.0)

    for _ in range(4):
        legs_and_torso(pel, ps)
        pel = pel + np.array([0.0, (mat_y + 0.005) - float(ps.pb.skin()[0][:, 1].min()), 0.0])
    legs_and_torso(pel, ps)
    return ps


def _side_plank_pose(rig, mat_y, hip_lift_off_mat=0.32):
    """Side plank on LEFT bottom foot on mat (via foot_floor fixed ankle XZ on mat), bottom forearm on mat,
    top arm reaching straight UP to ceiling. `hip_lift_off_mat` shifts body into straight side-plank line."""
    ps = Pose(rig)
    up_s = normalize(np.array([0.0, 0.18, -1.0]))
    fr_s = np.array([1.0, 0.0, 0.0])
    pel = np.array([0.0, mat_y + 0.36 + float(hip_lift_off_mat) * 0.25, -0.05])
    base_torso(ps, pel, up_s, fr_s, spine_flex=0.0, neck_flex=6.0, head_flex=4.0)
    # Identify bottom leg (hip with lower world Y):
    bot = "L" if ps.pb.pos("thigh.L")[1] <= ps.pb.pos("thigh.R")[1] else "R"
    top = "R" if bot == "L" else "L"
    # Legs straight from posed hips to bottom foot on mat: bottom ankle on fixed XZ at hip_bot x/z + Z offset:
    hb = ps.pb.pos(f"thigh.{bot}")
    z_foot = float(hb[2]) + 0.78
    x_foot = float(hb[0])
    # Bottom foot sole flat on mat via foot_floor at fixed XZ relative body? To keep fixed XZ across t compute from fixed pel guess:
    z_foot_fixed = 0.66
    x_foot_fixed = -0.02
    ps.foot_floor(bot, ankle_xz=(x_foot_fixed, z_foot_fixed), toe_dir=normalize(np.array([0.35, 0.0, 0.94])),
                  sole_dir=-UPW, floor_y=mat_y, knee_pole=normalize(np.array([0.6, 0.4, 1.0])))
    ank_b = ps.pb.pos(f"foot.{bot}")
    # Top foot stacked just above bottom foot (leg_ik to point above bottom ankle):
    ps.leg_ik(top, ankle=np.array([float(ank_b[0]) + 0.01, float(ank_b[1]) + 0.105, float(ank_b[2]) - 0.03]),
              toe_dir=normalize(np.array([0.35, 0.0, 0.94])), sole_dir=-UPW, knee_pole=normalize(np.array([0.6, 0.5, 1.0])))
    # Bottom forearm on mat using bottom arm matching bottom leg side:
    sh_b = ps.pb.pos(f"upper_arm.{bot}")
    E_t = np.array([float(sh_b[0]) + 0.03, mat_y + 0.058, float(sh_b[2]) + 0.03])
    wt = E_t + np.array([0.22, 0.0, 0.0])
    for _ in range(4):
        ps.arm_ik(bot, wrist=wt, hand_dir=np.array([1.0, 0.0, 0.0]), palm_dir=normalize(np.array([0.0, -0.85, 0.5])),
                  elbow_pole=np.array([0.0, -1.0, -0.2]), grip=0.35)
        wt = wt + (E_t - ps.pb.pos(f"forearm.{bot}"))
    # Top arm straight UP:
    ps.arm_fk(top, ua_dir=UPW, ua_front=fr_s, fa_dir=UPW, fa_front=fr_s, hand_dir=UPW,
              palm_dir=np.array([1.0, 0.0, 0.0]), grip=0.2)
    return ps


# ---------------------------------------------------------------------------
# 97..110 Core
# ---------------------------------------------------------------------------

def ex97(rig, t):
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, -0.40), length=2.35, width=0.95)
    ps = _forearm_plank(rig, mat_y, sflex=lerp_num(4.0, -3.0, t), slope=0.16)
    return fd(ps, pm, ["abs"], {"obliques": 0.35, "glutes": 0.25},
              floor_y=0.0, az=74, el=14, glow=0.95 + 0.25 * t)


def ex98(rig, t):
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.10), length=2.35, width=1.10)
    # t=0 hips slightly dipped toward mat (lower), t=1 hips lifted into straight side-plank line:
    ps = _side_plank_pose(rig, mat_y, hip_lift_off_mat=lerp_num(-0.35, 0.45, t))
    return fd(ps, pm, ["obliques"], {"abs": 0.35, "glutes": 0.25},
              floor_y=0.0, az=60, el=16, glow=0.95 + 0.25 * t)


def ex99(rig, t):
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.05), length=2.05, width=0.90)
    ps = Pose(rig)
    _supine(ps, mat_y, z_pel=0.0, spine_flex=lerp_num(8.0, 42.0, t), chest_flex=lerp_num(4.0, 12.0, t),
            neck_flex=lerp_num(10.0, 20.0, t), head_flex=lerp_num(6.0, 10.0, t))
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.19, 0.52), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                      floor_y=mat_y, knee_pole=np.array([sx * 0.1, 1.0, 0.2]))
    # Hands crossed on chest (chest normal front_dir points up-ish, so place hands right above chest skin):
    sh_m = C.sh_mid(ps)
    fr_o = normalize(ps.front_dir)
    lat_l = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    for s in ("L", "R"):
        sdir = lat_l if s == "L" else -lat_l
        # Match L to its shoulder side:
        if np.dot(ps.pb.pos(f"upper_arm.{s}") - sh_m, lat_l) < 0:
            sdir = -sdir
        gt = sh_m + fr_o * 0.17 - ps.up_dir * 0.04 + sdir * (-0.05)  # cross slightly opposite side on chest
        C.arm_to(ps, s, gt, pn=-fr_o, hd_hint=normalize(-sdir + ps.up_dir * 0.25),
                 pole=normalize(sdir * 0.9 + ps.up_dir * 0.35 - fr_o * 0.2), grip=0.45)
    return fd(ps, pm, ["abs"], None, floor_y=0.0, az=62, el=22, glow=1.0 + 0.25 * t)


def ex100(rig, t):
    """Cable crunch: kneeling on mat facing +Z away from fixed cable tower behind (-Z); rope from high fixed
    pulley overhead behind down to hands at chest/clavicle height pulling torso into crunch at t=1."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, -0.15), length=1.9, width=1.0)
    # Fixed high pulley & tower BEHIND lifter (lifters face +Z, column behind at z=-1.30):
    col_xz = (0.0, -1.35)
    pw = np.array([0.0, 1.88, -0.55])

    ps = Pose(rig)
    # Kneeling on mat: knees fixed on mat at z = -0.18 via fixed legs, torso hinges forward as `t` goes 0 -> 1:
    lean_fwd = lerp_num(10.0, 48.0, t)  # forward lean of hips->shoulders from vertical toward +Z
    pel = np.array([0.0, lerp_num(mat_y + 0.53, mat_y + 0.42, t), lerp_num(-0.14, -0.20, t)])
    up_b, fr_b, fh = torso_lean_vecs(lean_fwd, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(6.0, 30.0, t), chest_flex=lerp_num(2.0, 12.0, t),
               neck_flex=lerp_num(8.0, 16.0, t), head_flex=4.0)
    # Kneeling legs via leg_dirs: thigh goes DOWN from hip toward knee on mat (slightly back as crunch increases), shin along mat back (-Z):
    for s in ("L", "R"):
        hx = ps.pb.pos(f"thigh.{s}")[0]
        # Knee sits directly below/slightly behind hip on mat; set leg via leg_ik ankle fixed on mat behind hip:
        # Use leg_dirs with thigh pointing mostly down & slightly back toward mat and shin horizontal back along -Z:
        th_d = normalize(np.array([0.0, -1.0, lerp_num(0.08, -0.12, t)]))
        sh_d = normalize(np.array([0.0, -0.06, -1.0]))
        leg_dirs(ps, s, th_d, sh_d, toe_d=np.array([0.0, -0.2, -1.0]), sole_d=np.array([0.0, -1.0, 0.0]))
    # Lift/shift whole body along Y (relative to legs? leg_dirs relative hip so legs move with pel!) -> align knees onto mat via pel y shift:
    # Do 2 quick corrections on torso+legs keeping hands later:
    for _ in range(2):
        ky_min = min(ps.pb.pos("shin.L")[1], ps.pb.pos("shin.R")[1])
        dy = (mat_y + 0.075) - float(ky_min)
        pel = pel + np.array([0.0, dy, 0.0])
        base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(6.0, 30.0, t), chest_flex=lerp_num(2.0, 12.0, t),
                   neck_flex=lerp_num(8.0, 16.0, t), head_flex=4.0)
        for s in ("L", "R"):
            th_d = normalize(np.array([0.0, -1.0, lerp_num(0.08, -0.12, t)]))
            sh_d = normalize(np.array([0.0, -0.06, -1.0]))
            leg_dirs(ps, s, th_d, sh_d, toe_d=np.array([0.0, -0.2, -1.0]), sole_d=np.array([0.0, -1.0, 0.0]))

    # Hands hold rope handles close in front of upper chest/shoulders (never behind skull!):
    sh_m = C.sh_mid(ps)
    up_s = normalize(ps.up_dir)
    fr_s = normalize(ps.front_dir)  # chest normal
    hc = sh_m + fr_s * 0.23 + up_s * 0.06
    lat_l = normalize(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"))
    for s in ("L", "R"):
        sdir = lat_l if (np.dot(lat_l, ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R")) >= 0) == (s == "L") else -lat_l
        gt = hc + sdir * 0.085
        C.arm_to(ps, s, gt, pn=-sdir * 0.6 + up_s * 0.5, hd_hint=normalize(up_s * 0.8 + fr_s * 0.2),
                 b_ax=None, pole=normalize(sdir * 0.9 - up_s * 0.4), grip=0.85)
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    C.draw_cable_tower_fixed(pm, col_xz, pw, [gcL, gcR], stack_back_dir=np.array([0.0, 0.0, -1.0]),
                             floor_y=0.0, top_pad=0.12)
    for gc in (gcL, gcR):
        M.add_knuckle_handle(pm, gc, ps.knuckle_axis("L"), half_len=0.05, r=0.012, col=(0.14, 0.15, 0.18))
    fit = np.array([[pw[0], pw[1], pw[2]], [0.0, 0.0, 0.4]])
    return fd(ps, pm, ["abs"], None, fit=fit, floor_y=0.0, az=52, el=12, glow=1.0 + 0.25 * t)


def ex101(rig, t):
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.1), length=2.3, width=0.95)
    ps = Pose(rig)
    torso_on_pad(ps, np.array([0.0, mat_y + 0.023, 0.0]), np.array([0.0, 0.0, -1.0]), UPW, mode="supine",
                 spine_flex=lerp_num(0.0, 8.0, t), chest_flex=0.0, neck_flex=8.0)
    hf = math.radians(lerp_num(6.0, 102.0, t))
    kf = math.radians(lerp_num(8.0, 92.0, t))
    th_d = normalize(np.array([0.0, math.sin(hf), math.cos(hf)]))
    sa = hf - kf
    sh_d = normalize(np.array([0.0, math.sin(sa), math.cos(sa)]))
    for s in ("L", "R"):
        lat_off = np.array([(0.06 if s == "L" else -0.06), 0.0, 0.0])
        _supine_leg(ps, s, th_d + lat_off * 0.4, sh_d + lat_off * 0.3)
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.palm_floor(s, palm_xz=(sx * 0.33, -0.06), hand_dir=np.array([0.0, 0.0, 1.0]),
                      floor_y=mat_y + 0.028, grip=0.12, elbow_pole=np.array([sx * 0.9, 0.35, 0.2]))
    return fd(ps, pm, ["abs"], None, floor_y=0.0, az=68, el=22, glow=1.0 + 0.25 * t)


def ex102(rig, t):
    from fam34_util import hang_bar_pose
    # t=0 legs hanging nearly straight down (stretch), t=1 knees raised to chest:
    ps, bar_c = hang_bar_pose(rig, hip_flex_deg=lerp_num(14.0, 96.0, t), knee_flex_deg=lerp_num(14.0, 112.0, t),
                             torso_lean_back=2.0, spine_flex=lerp_num(4.0, 14.0, t))
    pm = P.SceneMesh()
    P.add_pullup_rig(pm, bar_c, width=1.15)
    fit = np.array([bar_c + np.array([-0.62, 0, 0]), bar_c + np.array([0.62, 0, 0])])
    return fd(ps, pm, ["abs"], {"obliques": 0.3, "lats": 0.2, "forearms": 0.12},
              fit=fit, floor_y=0.0, az=26, el=6, glow=1.0 + 0.25 * t)


def ex103(rig, t):
    from fam34_util import hang_bar_pose
    # t=0 hanging stretch legs straight down, t=1 straight legs lifted to horizontal in front:
    ps, bar_c = hang_bar_pose(rig, hip_flex_deg=lerp_num(8.0, 88.0, t), knee_flex_deg=lerp_num(6.0, 8.0, t),
                             torso_lean_back=2.0, spine_flex=lerp_num(2.0, 8.0, t))
    pm = P.SceneMesh()
    P.add_pullup_rig(pm, bar_c, width=1.15)
    fit = np.array([bar_c + np.array([-0.62, 0, 0]), bar_c + np.array([0.62, 0, 0])])
    return fd(ps, pm, ["abs"], {"obliques": 0.2, "lats": 0.2, "forearms": 0.12},
              fit=fit, floor_y=0.0, az=32, el=6, glow=1.0 + 0.25 * t)


def ex104(rig, t):
    """Ab wheel rollout: lifter kneels on mat (knees & toes on mat via foot_floor) and rolls hips + shoulders forward
    along mat (`t` drives ~35cm forward extension of body over ab wheel rolling on mat, hands on axle)."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.15), length=2.8, width=1.05)
    R_w = 0.095
    wy = mat_y + R_w

    ps = Pose(rig)
    lean = lerp_num(46.0, 68.0, t)
    a = math.radians(lean)
    up_t = np.array([0.0, math.cos(a), math.sin(a)])
    fr_t = normalize(np.array([0.0, -math.sin(a), math.cos(a)]))
    pel = np.array([0.0, mat_y + lerp_num(0.52, 0.45, t), lerp_num(-0.22, 0.10, t)])
    base_torso(ps, pel, up_t, fr_t, spine_flex=lerp_num(4.0, 12.0, t), neck_flex=14.0, head_flex=8.0)
    for s in ("L", "R"):
        sx_h = 1.0 if ps.pb.pos(f"thigh.{s}")[0] >= ps.pelvis_pos[0] else -1.0
        ps.foot_floor(s, ankle_xz=(sx_h * 0.14, -0.62), toe_dir=np.array([0.0, 0.0, -1.0]), sole_dir=-UPW,
                      floor_y=mat_y, knee_pole=np.array([0.0, -0.5, 1.0]))

    sh_m = C.sh_mid(ps)
    gts = {}
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sx_sh = 1.0 if sh_s[0] >= sh_m[0] else -1.0
        dy = float(sh_s[1] - wy)
        D_arm = lerp_num(0.46, 0.52, t)  # arms extend further out along wheel axle at t=1!
        dx_t = sx_sh * 0.155 - float(sh_s[0])
        dz_h = math.sqrt(max(0.02, D_arm * D_arm - dy * dy - dx_t * dx_t))
        gts[s] = np.array([float(sh_m[0]) + sx_sh * 0.155, wy, float(sh_s[2]) + dz_h])
    b_ax = np.array([1.0, 0.0, 0.0])
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sx_sh = 1.0 if sh_s[0] >= sh_m[0] else -1.0
        pn = normalize(np.array([0.0, -0.6, -0.8]))
        hd, pd = ps.grip_dirs_for_bar(b_ax, palm_normal=pn, hand_hint=normalize(np.array([0.0, -0.6, 0.8])))
        ps.arm_ik(s, grip_target=gts[s], hand_dir=hd, palm_dir=pd,
                  elbow_pole=np.array([sx_sh * 0.4, -0.2, -0.6]), grip=0.85)

    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    h_c = 0.5 * (gcL + gcR)
    # Wheel rolls on mat below axle bar (`wheel` center at `wy` above mat so bottom touches `mat_y`; centered horizontally at actual handle z!):
    wc = np.array([0.0, wy, float(h_c[2])])
    pm.cylinder(wc - np.array([0.036, 0, 0]), wc + np.array([0.036, 0, 0]), R_w, R_w, segs=30,
                col=P.COL_RUBBER, spec=P.SPEC_RUBBER, cap_col=(0.14, 0.16, 0.20))
    pm.torus(wc, b_ax, R_w * 0.86, 0.006, col=VOLT * 0.85, spec=(0.4, 60.0), n_major=28, n_minor=8)
    # Axle handle bar through actual fists (at `wy` where hands are -> passes through both fists & wheel center!):
    pm.cylinder(np.array([-0.23, wy, wc[2]]), np.array([0.23, wy, wc[2]]), 0.012, 0.012, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
    for gc in (gcL, gcR):
        pm.cylinder(np.array([float(gc[0]) - 0.045, wy, wc[2]]), np.array([float(gc[0]) + 0.045, wy, wc[2]]),
                    0.018, 0.018, segs=12, col=P.COL_RUBBER, spec=P.SPEC_RUBBER)
    return fd(ps, pm, ["abs"], {"lats": 0.25, "lower_back": 0.2, "obliques": 0.2},
              floor_y=0.0, az=66, el=14, glow=0.95 + 0.25 * t)


def ex105(rig, t):
    """Russian twist: V-sit on mat with feet slightly lifted, twisting torso & holding medicine ball side to side."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.12), length=2.1, width=1.05)
    ps = Pose(rig)
    # Reclined V-sit: pelvis on mat (`pel_y = mat_y + 0.14`), hips->shoulders pointing UP and toward -Z (reclined ~46 deg above floor):
    up_v = normalize(np.array([0.0, 0.72, -0.69]))
    fr_v = normalize(np.array([0.0, 0.69, 0.72]))  # chest facing forward/up toward feet (+Z) & ceiling
    pel = np.array([0.0, mat_y + 0.135, 0.0])
    tw = lerp_num(-28.0, 28.0, t)
    base_torso(ps, pel, up_v, fr_v, spine_flex=lerp_num(6.0, 6.0, t), twist=tw, neck_flex=8.0, head_flex=4.0)
    # V-sit legs held off mat (shins lifted so heels hover ~0.12m above mat via leg_ik to suspended ankle points!):
    for s in ("L", "R"):
        hx = float(ps.pb.pos(f"thigh.{s}")[0])
        sx = 1.0 if hx >= 0 else -1.0
        ank = np.array([sx * 0.14, mat_y + lerp_num(0.14, 0.16, t), 0.52])
        ps.leg_ik(s, ankle=ank, toe_dir=normalize(np.array([0.0, 0.85, 0.52])),
                  sole_dir=normalize(np.array([0.0, -0.52, 0.85])), knee_pole=normalize(np.array([sx * 0.1, 0.8, 0.4])))
    # Twisted chest forward direction: apply twist rotation on base `fr_v` around `up_v` (same as torso Rt = rot_axis(ch_u, twist)):
    fr_tw = normalize(rot_axis(up_v, float(tw)) @ fr_v)
    sh_m = C.sh_mid(ps)
    # Ball/hand position held close in front of abdomen/hips on rotated side:
    ball_c = sh_m - up_v * 0.24 + fr_tw * 0.27
    lat_tw = normalize(rot_axis(up_v, float(tw)) @ np.cross(up_v, fr_v))
    # Ensure lateral vector sign consistent with L side:
    hl = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    # Place hands on opposite sides of ball along a direction perpendicular to front (`hand_ax`):
    hand_ax = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    # Use pair_bar around ball_c along hand_ax at small half grip 0.08 so hands flank the ball!
    # Draw medicine ball sphere at ball_c between hands (hands grip ball sides!):
    for s in ("L", "R"):
        gt = ball_c  # target both hands slightly offset via small lateral offset computed from arm_ik:
    C.pair_bar(ps, ball_c, normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")), 0.115,
               pn=normalize(-fr_tw * 0.3 - UPW * 0.6), hd=normalize(fr_tw),
               pole_fn=lambda s, gt: normalize(C.out_lat(ps, s) * 0.7 - up_v * 0.5), grip=0.55)
    pm.sphere(ball_c, 0.098, (0.16, 0.18, 0.22), spec=(0.25, 30.0), lat=14, lon=24)
    pm.torus(ball_c, normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R")), 0.098, 0.005,
             col=VOLT * 0.8, spec=(0.4, 60.0), n_major=24, n_minor=8)
    return fd(ps, pm, ["obliques"], {"abs": 0.45}, floor_y=0.0, az=38, el=22, glow=1.0 + 0.25 * t)


def ex106(rig, t):
    """Pallof press: fixed cable tower on lifter's right (-X) side; hands press straight out from sternum along
    forward axis (+Z) (`t=0` hands close at chest, `t=1` arms extended straight out in front) resisting side pull."""
    pm = P.SceneMesh()
    ps, up_b, fr_b, fh = U.stand_f(rig, pel=(0.0, 0.89, 0.0), lean=8.0, fwd=(0.0, 0.0, 1.0),
                                   half_stance=0.22, floor_y=0.0, knee_out=0.22, spine_flex=2.0)
    col_xz = (-1.25, -0.35)
    pw = np.array([-1.18, 1.30, -0.25])
    sh_m = C.sh_mid(ps)
    # Push wrist positions along pure `+Z` line in front of chest (`wrist` extends by ~0.42m from shoulder on +Z):
    u = float(t)
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        w_start = np.array([sh_m[0] + (sh_s[0] - sh_m[0]) * 0.35, float(sh_m[1]) - 0.08, float(sh_s[2]) + 0.15])
        w_end = np.array([sh_m[0] + (sh_s[0] - sh_m[0]) * 0.25, float(sh_m[1]) - 0.06, float(sh_s[2]) + 0.43])
        wt = w_start * (1.0 - u) + w_end * u
        ps.arm_ik(s, wrist=wt, hand_dir=normalize(np.array([0.0, 0.1, 1.0])), palm_dir=normalize(np.array([0.0, 1.0, -0.1])),
                  elbow_pole=np.array([np.sign(sh_s[0]) * 0.6, -0.6, -0.4]), grip=0.85)
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    gm = 0.5 * (gcL + gcR)
    M.add_knuckle_handle(pm, gm, ps.knuckle_axis("L"), half_len=0.055, r=0.013)
    C.draw_cable_tower_fixed(pm, col_xz, pw, [gm], stack_back_dir=np.array([-1.0, 0.0, -0.2]),
                             floor_y=0.0, top_pad=0.14)
    # Side-ish view (camera near +X side so forward push along +Z is horizontal on screen!) while keeping tower visible behind:
    return fd(ps, pm, ["abs"], {"obliques": 0.4}, fit=None, floor_y=0.0, az=62, el=12, glow=1.0 + 0.2 * t)


def ex107(rig, t):
    """Dead bug: supine on mat (back flat on mat). t=0 all four limbs in tabletop; t=1 extend left arm overhead
    & right leg low along mat (opposite pair extension while opposite limbs hold tabletop)."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.0), length=2.35, width=1.05)
    ps = Pose(rig)
    _supine(ps, mat_y, z_pel=0.0, spine_flex=lerp_num(2.0, 4.0, t), chest_flex=0.0, neck_flex=10.0)
    # L leg stays tabletop OR extends? Keep R leg extending & L leg tabletop (one clean opposite pair + L arm extending, R arm tabletop):
    # Legs: tabletop thigh vertical UP (+Y), shin forward along +Z (`th_d=[0,1,0], sh_d=[0,0,1]`).
    # Extend leg `L` or `R` by u = t for R leg (keep L tabletop):
    for s in ("L", "R"):
        u = float(t) if s == "R" else 0.0
        # Interpolate th_d between vertical up [0,1,0] and low extended along +Z [0, 0.18, 0.98]:
        th_d = normalize(np.array([0.0, lerp_num(1.0, 0.20, u), lerp_num(0.0, 0.98, u)]))
        sh_d = normalize(np.array([0.0, lerp_num(0.0, 0.16, u), lerp_num(1.0, 0.98, u)]))
        _supine_leg(ps, s, th_d, sh_d)
    # Arms: R arm stays vertical tabletop above chest; L arm extends overhead toward -Z hovering above mat:
    for s in ("L", "R"):
        u = float(t) if s == "L" else 0.0
        sx = 1.0 if s == "L" else -1.0
        ua_top = normalize(np.array([sx * 0.08, 1.0, 0.0]))      # pointing straight up to ceiling (arm vertical above chest!)
        ua_ext = normalize(np.array([sx * 0.16, 0.34, -0.92]))   # extended overhead up & back toward head (-Z) clear of mat!
        ua_d = normalize(ua_top * (1.0 - u) + ua_ext * u)
        fa_d = ua_d
        # Keep palm facing inward / toward feet:
        planar_arm_fk(ps, s, ua_d, fa_dir=fa_d, ua_front=np.array([0.0, 0.0, 1.0]), palm_dir=np.array([0.0, 0.0, 1.0]),
                      grip=0.15)
    return fd(ps, pm, ["abs"], {"obliques": 0.3}, floor_y=0.0, az=58, el=28, glow=1.0 + 0.2 * t)


def ex108(rig, t):
    """Bird Dog: all fours on mat (L knee & R hand supporting on mat at t=1 while opposite L arm & R leg extend).
    At t=0 all four limbs on mat in tabletop start."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.0), length=2.6, width=1.1)
    ps = _quad_base(rig, mat_y, sflex=0.0, neckf=12.0, chestf=0.0)
    # Identify L/R sides from quad_base (L is at +X on mat: `_quad_f` uses up=[0,0,1], front=[0,-1,0] -> L at +X):
    # Record base positions of L wrist & R ankle before moving them:
    wrL0 = ps.pb.pos("hand.L").copy()
    knL0 = ps.pb.pos("shin.L").copy()
    ankR0 = ps.pb.pos("foot.R").copy()
    # Keep L knee on mat via fixed supporting ankle behind (ank_L already on mat from quad_base -> re-fix it after R leg change!):
    ankL_sup = ps.pb.pos("foot.L").copy()
    hipR = ps.pb.pos("thigh.R")
    shL = ps.pb.pos("upper_arm.L")
    u = float(t)

    # Supporting L leg stays on mat: use foot_floor at its fixed XZ on mat so L sole/shin stays on mat:
    lx = float(ps.pb.pos("thigh.L")[0])
    # Keep L leg via leg_ik at its original ankle position (`ankL_sup`):
    ps.leg_ik("L", ankle=ankL_sup, toe_dir=np.array([0.0, 0.0, -1.0]), sole_dir=-UPW,
              knee_pole=np.array([0.0, -0.5, 1.0]))

    # Extending arm L (`wrist` target from on-mat support position forward & up to shoulder height):
    w_ext = shL + np.array([0.03, 0.04, 0.46])
    w_L = np.array([lerp_num(wrL0[i], w_ext[i], u) for i in range(3)])
    # Blend palm-facing-down to side palm as arm raises:
    ps.arm_ik("L", wrist=w_L, hand_dir=normalize(np.array([0.0, lerp_num(-0.15, 0.08, u), 1.0])),
              palm_dir=normalize(np.array([0.0, -0.85, 0.3])), elbow_pole=np.array([0.45, 0.35, -0.3]), grip=0.1)

    # Extending leg R (`ankle` from on-mat `ankR0` back & slightly up to hip height extended straight behind):
    dir_back = normalize(np.array([0.0, 0.06, -1.0]))
    a_ext = hipR + dir_back * 0.81
    a_R = np.array([lerp_num(ankR0[i], a_ext[i], u) for i in range(3)])
    ps.leg_ik("R", ankle=a_R, toe_dir=normalize(np.array([0.0, lerp_num(-0.1, 0.15, u), -1.0])),
              sole_dir=normalize(np.array([0.0, -0.9, 0.1])), knee_pole=UPW)

    # Supporting R hand flat on mat at fixed XZ:
    rx = float(ps.pb.pos("thigh.R")[0])
    ps.palm_floor("R", palm_xz=(rx if abs(rx) > 0.08 else -0.21, 0.23), hand_dir=np.array([0.0, 0.0, 1.0]),
                  floor_y=mat_y, elbow_pole=np.array([-0.5, 0.2, -0.6]), grip=0.04)
    return fd(ps, pm, ["abs", "lower_back"], {"glutes": 0.3, "rear_delts": 0.12},
              floor_y=0.0, az=68, el=18, glow=0.95 + 0.25 * t)


def ex109(rig, t):
    """Bicycle crunch: supine crunch on mat, torso twisting opposite elbow toward opposite knee while legs pedal."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.0), length=2.2, width=1.0)
    ps = Pose(rig)
    ph = float(t)  # 0 -> 1 -> 0 in loop traces both pedal directions smoothly
    tw = lerp_num(26.0, -26.0, ph)
    _supine(ps, mat_y, z_pel=0.0, spine_flex=lerp_num(22.0, 30.0, 0.5 + 0.5 * math.sin(2.0 * math.pi * ph)),
            chest_flex=10.0, neck_flex=18.0, twist=tw, elev=4.0, head_flex=8.0)
    # Legs pedaling with opposite phase (`u` from cos(pi*ph) retraces cleanly with loop_u!):
    uL = 0.5 + 0.5 * math.cos(math.pi * float(t))
    uR = 1.0 - uL
    for s, u in (("L", uL), ("R", uR)):
        # u=1 knee tucked toward chest, u=0 leg extended lower forward:
        hf = math.radians(lerp_num(22.0, 92.0, u))
        kf = math.radians(lerp_num(28.0, 95.0, u))
        th_d = normalize(np.array([0.0, math.sin(hf), math.cos(hf)]))
        sa = hf - kf
        sh_d = normalize(np.array([0.0, math.sin(sa), math.cos(sa)]))
        _supine_leg(ps, s, th_d, sh_d)
    # Hands beside temples (wrist targets just lateral to head position — never behind occiput!):
    head_p = ps.pb.pos("head")
    hl = normalize(ps.pb.pos("upper_arm.L") - ps.pb.pos("upper_arm.R"))
    lat_s = hl if np.dot(hl, np.cross(ps.up_dir, ps.front_dir)) >= 0 else -hl
    for s in ("L", "R"):
        sdir = lat_s if s == "L" else -lat_s
        gt = np.array([head_p[0], head_p[1], head_p[2]]) + sdir * 0.125 + np.array([0.0, -0.01, 0.0])
        C.arm_to(ps, s, gt, pn=-sdir * 0.8, hd_hint=normalize(ps.up_dir * 0.4 - sdir * 0.4),
                 pole=normalize(sdir * 1.3 - ps.up_dir * 0.15), grip=0.55)
    return fd(ps, pm, ["abs", "obliques"], None, floor_y=0.0, az=62, el=24, glow=1.0 + 0.2 * t)


def ex110(rig, t):
    """Cable wood chop: fixed high pulley on lifter's side; hands pull rope handle diagonally from high right shoulder
    down across body to left hip (t=0 high -> t=1 low), torso rotating slightly."""
    ps = Pose(rig)
    tw = lerp_num(20.0, -22.0, t)
    ps, up, fr, fh = U.stand_f(rig, pel=(0.0, lerp_num(0.91, 0.85, t), 0.0), lean=lerp_num(6.0, 14.0, t),
                               fwd=(0.0, 0.0, 1.0), half_stance=0.24, floor_y=0.0, knee_out=0.22,
                               spine_flex=lerp_num(2.0, 8.0, t), twist=tw)
    # Fixed high tower on lifter's right-rear side (`col` at x=-0.85, z=-0.55, pulley pw at y=1.90):
    col_xz = (-0.95, -0.65)
    pw = np.array([-0.80, 1.90, -0.42])
    hip_m = C.hip_mid(ps); sh_m = C.sh_mid(ps)
    # Path from HIGH on -X shoulder side to LOW across on +X hip side (smooth diagonal):
    p_high = sh_m + np.array([-0.30, 0.06, 0.20])
    p_low = hip_m + np.array([0.26, -0.12, 0.26])
    u = float(t)
    # Smooth Bezier mid bow slightly outward so cable tension line arcs naturally:
    hc = C.linv(p_high, p_low, u) if hasattr(C, "linv") else (p_high * (1.0 - u) + p_low * u)
    hc = p_high * (1.0 - u) + p_low * u
    bar_ax = normalize(np.array([0.7, 0.7, 0.0]))
    # Hands close together along short handle (`gh` = 0.055):
    gL, gR, bL, b_act, c_act = C.pair_bar(ps, hc, bar_ax, 0.052,
                                          pn=normalize(np.array([0.0, 0.2, 1.0])),
                                          hd=normalize(np.array([0.3, -1.0, 0.2])),
                                          pole_fn=lambda s, gt: normalize(C.out_lat(ps, s) * 0.6 - UPW * 0.6 - np.array([0, 0, 0.4])),
                                          grip=0.85)
    pm = P.SceneMesh()
    gm = 0.5 * (gL + gR)
    h_ax = normalize(gL - gR)
    pm.cylinder(gL - h_ax * 0.05, gR + h_ax * 0.05, 0.012, 0.012, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
    C.draw_cable_tower_fixed(pm, col_xz, pw, [gm], stack_back_dir=np.array([-0.6, 0.0, -0.8]),
                             floor_y=0.0, top_pad=0.12)
    fit = np.array([[pw[0], pw[1], pw[2]], [gm[0], gm[1], gm[2]]])
    return fd(ps, pm, ["obliques"], {"abs": 0.4, "front_delts": 0.06}, fit=fit, floor_y=0.0,
              az=28, el=12, glow=1.0 + 0.25 * t)


# ---------------------------------------------------------------------------
# 111..121 Cardio & Power
# ---------------------------------------------------------------------------

def ex111(rig, t):
    """Treadmill walk/run: fixed treadmill frame/belt/console on floor y=0 (belt top at belt_y=0.13), lifter
    jogging in place on fixed belt with opposite arm swing."""
    pm = P.SceneMesh()
    belt_y = 0.13
    # Fixed treadmill base & belt box from y=0.02 up to y=belt_y:
    pm.box((0.0, (belt_y + 0.02) * 0.5, 0.0), (0.32, (belt_y - 0.02) * 0.5, 0.88), col=(0.09, 0.10, 0.12), spec=P.SPEC_RUBBER)
    # Side rails fixed along belt sides:
    for sx in (-0.33, 0.33):
        pm.box((sx, belt_y * 0.55, 0.0), (0.028, belt_y * 0.45, 0.88), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Front motor hood at z=+0.92 and console posts & handlebars & display panel (all fixed!):
    pm.box((0.0, 0.13, 0.94), (0.32, 0.11, 0.14), col=(0.16, 0.19, 0.24), spec=P.SPEC_METAL)
    for sx in (-0.36, 0.36):
        pm.cylinder((sx, 0.14, 0.92), (sx, 1.08, 0.70), 0.022, 0.022, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Side handrails running along Z at y=1.02 from z=0.20 to z=0.70:
        pm.cylinder((sx * 0.88, 1.04, 0.16), (sx * 0.88, 1.08, 0.70), 0.018, 0.018, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
    pm.cylinder((-0.32, 1.09, 0.70), (0.32, 1.09, 0.70), 0.02, 0.02, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
    # Console display box at y=1.18, z=0.73 facing lifter (-Z):
    pm.box((0.0, 1.19, 0.74), (0.23, 0.09, 0.025), col=(0.14, 0.16, 0.22), spec=P.SPEC_METAL)
    pm.box((0.0, 1.19, 0.712), (0.17, 0.06, 0.003), col=(0.35, 0.65, 0.35), spec=(0.2, 20.0))

    # Lifter jogging on belt (`floor_y` for shoes = belt_y):
    ps = Pose(rig)
    # Leg phase: over loop_u t retraces 0->1->0 so use `s = sin(pi*t)` or `t` for stride shift:
    ph = float(t)
    s_step = math.sin(math.pi * ph)  # smooth back-and-forth stride component
    pel = np.array([0.0, belt_y + 0.88 + 0.025 * math.cos(2.0 * math.pi * ph), 0.0])
    up_b, fr_b, fh = torso_lean_vecs(9.0, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=2.0, neck_flex=-4.0)
    # Alternating legs: `uL` from 0..1 -> feet alternate forward on belt vs lifted slightly back:
    uL = 0.5 + 0.5 * math.cos(math.pi * ph)
    for s, u in (("L", uL), ("R", 1.0 - uL)):
        sx = 1.0 if s == "L" else -1.0
        # z offset along belt from pelvis: foot swings between z=-0.22 (back) and z=+0.24 (forward):
        fz = lerp_num(-0.24, 0.26, u)
        lift = 0.075 * math.sin(math.pi * u)  # shoe lifts cleanly off belt during mid swing!
        # Use foot_floor so sole sits on `belt_y + lift` when lifted and on `belt_y` when stance (`lift` 0 at u=0 and u=1!):
        # Make lift 0 at stance ends: at u around 0.5 foot swings through air? Simpler keep stance foot sole at belt_y always via smooth blend of lift on forward foot only:
        h_sole = belt_y + (0.07 * math.sin(2.0 * math.pi * u) if u < 0.5 else 0.0)
        h_sole = max(float(belt_y), float(h_sole))
        ps.foot_floor(s, ankle_xz=(sx * 0.12, fz), toe_dir=normalize(np.array([0.0, 0.05, 1.0])),
                      sole_dir=-UPW, floor_y=h_sole, knee_pole=np.array([sx * 0.1, 0.4, 1.0]))
    # Opposite arm swing with elbows bent ~85 deg (`arm_fk` in body frame):
    for s, swing in (("L", lerp_num(-1.0, 1.0, uL)), ("R", lerp_num(1.0, -1.0, uL))):
        out_s = C.out_lat(ps, s)
        # Humerus swings forward/back around body lateral axis:
        ang = math.radians(swing * 32.0)
        ua_d = normalize(np.array([0.0, -math.cos(ang), math.sin(ang)])) + np.array([out_s[0], 0, 0]) * 0.16
        ua_d = normalize(ua_d)
        # Forearm angled forward-up (bent elbow):
        fa_d = normalize(np.array([0.0, -0.25, 1.0]) + np.array([0.0, swing * 0.3, 0.0]))
        planar_arm_fk(ps, s, ua_d, fa_dir=fa_d, palm_dir=np.array([0.0, 0.0, -1.0]), grip=0.6)
    return fd(ps, pm, ["quads", "calves"], {"hamstrings": 0.35, "glutes": 0.25},
              floor_y=0.0, az=56, el=14, glow=0.85 + 0.2 * t)


def _bike_pose_and_frame(rig, t, air_bike=False):
    """Shared fixed bike frame with fixed seat, fixed handlebars (or moving levers for air bike), fixed bottom bracket
    computed from fixed seat constant -> fixed crank hub `C_c` and pedals; returns ps & fixed coords & moving pedal info."""
    cache = get_fixed_cache(rig)
    seat_y = 0.86
    seat_pt = np.array([0.0, seat_y, -0.30])
    lean_seat = 22.0  # slight forward lean toward handlebars (fixed!)
    lean_t = float(lean_seat)

    ps = Pose(rig)
    seat_on_pad(ps, seat_pt, np.array([0.0, 0.0, 1.0]), lean_deg=lean_seat, spine_flex=2.0, neck_flex=-6.0)

    if "bike_frame" not in cache:
        # Reference pose fixed from seat constants ONLY -> compute fixed crank center & fixed handlebar grip targets!
        p_ref = Pose(rig)
        seat_on_pad(p_ref, seat_pt, np.array([0.0, 0.0, 1.0]), lean_deg=lean_seat, spine_flex=2.0, neck_flex=-6.0)
        hip_m = C.hip_mid(p_ref)
        # Fixed bottom-bracket/crank center below & slightly forward of hip (`hip` fixed since seat & lean fixed):
        C_c = np.array([0.0, float(hip_m[1]) - 0.58, float(hip_m[2]) + 0.21])
        # Handlebar fixed grip positions relative shoulder midpoint (reachable & fixed):
        sh_m_ref = C.sh_mid(p_ref)
        # Place grips ~0.34m forward and slightly below shoulder joints so elbows comfortably bent:
        hb_c = np.array([0.0, float(sh_m_ref[1]) - 0.12, float(sh_m_ref[2]) + 0.34])
        gt_hb = {"L": np.array([0.23, hb_c[1], hb_c[2]]), "R": np.array([-0.23, hb_c[1], hb_c[2]])}
        # Check which sign matches L shoulder:
        if p_ref.pb.pos("upper_arm.L")[0] < 0:
            gt_hb["L"][0] = -0.23; gt_hb["R"][0] = 0.23
        cache["bike_frame"] = (C_c, hb_c, gt_hb)
    C_c, hb_c, gt_hb = cache["bike_frame"]

    # Pedals on circle around fixed C_c in Y-Z plane (`R_c` = crank arm length):
    R_c = 0.125
    th_L = math.radians(lerp_num(35.0, 145.0, t))  # left pedal crank angle from +Y UP? Use [y,z] coords:
    # Position on circle: offset = [0, R_c*cos(th), R_c*sin(th)] -> th=0 is UP (+Y), th=90 is forward (+Z)!
    off_L = np.array([0.0, R_c * math.cos(th_L), R_c * math.sin(th_L)])
    off_R = -off_L  # opposite crank arm!
    lat_x = np.array([1.0, 0.0, 0.0])  # L hip at +X? Compute lateral sign from posed thighs for pedal side:
    hl_lat = normalize(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"))
    lat_x = np.array([1.0, 0.0, 0.0]) if hl_lat[0] >= 0 else np.array([-1.0, 0.0, 0.0])

    ped_pos = {}
    for s, off in (("L", off_L), ("R", off_R)):
        # Pedal lateral x offset outside crank:
        pc = C_c + off + lat_x * (0.13 if s == "L" else -0.13)
        ped_pos[s] = pc
        # Ankle target above pedal platform by ~0.08m (foot flat-ish on pedal, toes pointing +Z along bike!):
        ank_t = pc + np.array([0.0, 0.075, 0.0])
        # Keep knee pole forward-up along bike F:
        ps.leg_ik(s, ankle=ank_t, toe_dir=normalize(np.array([0.0, 0.05, 1.0])), sole_dir=-UPW,
                  knee_pole=normalize(np.array([0.0, 0.35, 1.0])))

    # Draw fixed bike frame (100% fixed over t!):
    pm = P.SceneMesh()
    # Saddle via M.add_stool at fixed seat_pt? Saddle on seat post -> draw custom saddle pad whose top is seat_pt.y:
    pm.box(np.array([seat_pt[0], seat_pt[1] - 0.03, seat_pt[2]]), (0.13, 0.03, 0.15), col=P.COL_PAD, spec=P.SPEC_PAD)
    # Seat post from fixed saddle underside down to fixed crank/seat tube junction on frame:
    seat_post_bot = np.array([0.0, seat_pt[1] - 0.42, seat_pt[2] + 0.03])
    pm.cylinder(seat_post_bot, np.array([0.0, seat_pt[1] - 0.06, seat_pt[2]]), 0.024, 0.024, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
    # Main diagonal & down frame tubes (fixed points connecting seat junction, C_c and front head tube):
    head_bot = np.array([0.0, C_c[1] + 0.22, float(hb_c[2]) - 0.16])
    head_top = np.array([0.0, float(hb_c[1]) - 0.06, float(hb_c[2]) - 0.06])
    pm.cylinder(seat_post_bot, C_c, 0.03, 0.03, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)          # seat tube down to bottom bracket
    pm.cylinder(C_c, head_bot, 0.032, 0.032, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)              # down tube
    pm.cylinder(seat_post_bot, head_bot, 0.028, 0.028, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)    # top tube
    pm.cylinder(head_bot, head_top, 0.034, 0.034, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)         # head tube
    # Crank housing sphere/boss at fixed C_c:
    pm.cylinder(C_c - lat_x * 0.08, C_c + lat_x * 0.08, 0.07, 0.07, segs=20, col=P.COL_BAR_DARK, spec=P.SPEC_METAL)
    # Stabilizer floor feet at front & back on studio floor y=0:
    for fz in (float(C_c[2]) - 0.42, float(C_c[2]) + 0.56):
        pm.box((0.0, 0.025, fz), (0.28, 0.025, 0.05), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Vertical struts from base feet up to bottom bracket/frame:
        pm.cylinder((0.0, 0.05, fz), (0.0, max(0.12, C_c[1] * (0.9 if fz < C_c[2] else 0.75)), fz * 0.45 + C_c[2] * 0.55), 0.024, 0.024,
                    segs=10, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Bottom bracket to floor base struts fixed:
    for sx in (-0.20, 0.20):
        pm.cylinder(C_c + lat_x * (0.05 if sx > 0 else -0.05), (sx, 0.03, float(C_c[2])), 0.022, 0.022, segs=10,
                    col=P.COL_FRAME, spec=P.SPEC_METAL)

    if not air_bike:
        # Fixed handlebar stem & fixed handlebar grips at `gt_hb` (fixed positions!):
        pm.cylinder(head_top, np.array([0.0, hb_c[1] + 0.02, hb_c[2]]), 0.022, 0.022, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
        gx_l = gt_hb["L"]; gx_r = gt_hb["R"]
        # Cross handlebar bar along line connecting gt_hb L & R (centered at midpoint):
        hb_mid = 0.5 * (gx_l + gx_r)
        hb_ax = normalize(gx_l - gx_r)
        pm.cylinder(hb_mid - hb_ax * 0.28, hb_mid + hb_ax * 0.28, 0.015, 0.015, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
        for s, gx in (("L", gx_l), ("R", gx_r)):
            # Grips extend slightly toward center; hands grip at fixed gx positions:
            C.arm_to(ps, s, gx, pn=np.array([0.0, -1.0, 0.0]), hd_hint=np.array([0.0, -0.4, 1.0]),
                     b_ax=hb_ax, pole=normalize(C.out_lat(ps, s) * 0.5 - UPW * 0.6 - np.array([0, 0, 0.3])), grip=0.85)
            # Rubber grip sleeves at handlebar ends:
    return ps, pm, C_c, C_c, ped_pos, lat_x, R_c, hb_c, gt_hb


def ex112(rig, t):
    """Stationary bike: fixed saddle, fixed handlebars & fixed frame; pedals rotate on fixed crank circle and feet on pedals."""
    ps, pm, C_c, _, ped_pos, lat_x, R_c, hb_c, gt_hb = _bike_pose_and_frame(rig, t, air_bike=False)
    # Draw crank arms & pedals moving with crank angle from fixed C_c to each `ped_pos` (plus pedal platforms under actual feet):
    for s in ("L", "R"):
        pc = ped_pos[s]
        # Crank side from C_c toward pedal's side (outside housing):
        side_c = C_c + np.array([(0.06 if pc[0] > C_c[0] else -0.06), 0.0, 0.0])
        # Draw crank arm from fixed C_c at fixed lateral offset to crank-pin on same circle (`ped_pos` at x ~ 0.13*sign):
        pin = pc + np.array([(0.06 if pc[0] > 0 else -0.06), 0.0, 0.0])
        pm.cylinder(C_c + np.array([(0.08 if pc[0] > 0 else -0.08), 0.0, 0.0]), pin, 0.016, 0.016, segs=10,
                    col=P.COL_BAR, spec=P.SPEC_METAL)
        # Pedal platform directly under actual posed shoe sole so shoe always sits on pedal:
        sole_p = ps.sole_pos(s)
        p_bot = np.array([float(pc[0]), float(sole_p[1]) - 0.014, float(sole_p[2])])
        # Draw pedal small platform oriented horizontal (top face touches sole):
        pm.box((float(sole_p[0]), float(sole_p[1]) - 0.012, float(sole_p[2])), (0.065, 0.012, 0.075),
               col=P.COL_RUBBER, spec=P.SPEC_RUBBER)
        # Short link from crank pin to pedal box:
        pm.cylinder(pin, (float(sole_p[0]), float(sole_p[1]) - 0.012, float(sole_p[2])), 0.012, 0.012, segs=8,
                    col=P.COL_BAR, spec=P.SPEC_METAL)
    # Fixed central floor stabilizer bar connecting front & rear feet:
    pm.box((0.0, 0.02, float(C_c[2]) + 0.07), (0.04, 0.02, 0.56), col=P.COL_FRAME, spec=P.SPEC_METAL)
    return fd(ps, pm, ["quads"], {"hamstrings": 0.35, "calves": 0.3, "glutes": 0.25},
              floor_y=0.0, az=64, el=14, glow=0.9 + 0.2 * t)


def ex113(rig, t):
    """Elliptical trainer: fixed guide rails along Z, fixed console mast & one fixed wide horizontal handlebar
    along X; pedals slide staggered along fixed rails with lifter's soles on pedals."""
    pm = P.SceneMesh()
    ped_y = 0.30
    zL = lerp_num(-0.22, 0.22, float(t))
    zR = -zL

    ps = Pose(rig)
    base_torso(ps, np.array([0.0, 1.04, lerp_num(0.02, -0.02, float(t))]), UPW, np.array([0.0, 0.0, 1.0]),
               spine_flex=6.0, chest_flex=2.0, neck_flex=0.0)
    sxL = 1.0 if ps.pb.pos("thigh.L")[0] >= ps.pb.pos("thigh.R")[0] else -1.0
    lane_x = {"L": sxL * 0.15, "R": -sxL * 0.15}
    for s in ("L", "R"):
        px = lane_x[s]
        pz = zL if s == "L" else zR
        ps.foot_floor(s, ankle_xz=(px, pz), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                      floor_y=ped_y, knee_pole=np.array([sxL * (0.08 if s == "L" else -0.08), 0.4, 1.0]))
        pm.box((px, ped_y - 0.012, pz), (0.075, 0.012, 0.15), col=P.COL_RUBBER, spec=P.SPEC_RUBBER)
        pm.box((px, ped_y - 0.001, pz), (0.07, 0.001, 0.14), col=(0.18, 0.21, 0.24), spec=P.SPEC_METAL)
    # Fixed parallel rails under the two pedal lanes (`lane_x["L"]` and `lane_x["R"]`):
    for s in ("L", "R"):
        rx = lane_x[s]
        pm.box((rx, ped_y - 0.04, 0.0), (0.018, 0.018, 0.58), col=P.COL_BAR, spec=P.SPEC_METAL)
        for lz in (-0.54, 0.54):
            hh = max(0.03, (ped_y - 0.058) * 0.5)
            pm.box((rx, hh, lz), (0.02, hh, 0.025), col=P.COL_FRAME, spec=P.SPEC_METAL)
            pm.box((rx, 0.015, lz), (0.055, 0.015, 0.11), col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Fixed front mast & handlebar crossbar along X at fixed (y=1.28, z=0.50):
    z_bar = 0.50
    y_bar = 1.28
    pm.box((0.0, 0.025, 0.64), (0.30, 0.025, 0.05), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((0.0, 0.03, 0.64), (0.0, y_bar - 0.02, z_bar), 0.032, 0.032, segs=14, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder((0.0, ped_y - 0.05, 0.52), (0.0, 0.05, 0.64), 0.03, 0.03, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder(np.array([-0.34, y_bar, z_bar]), np.array([0.34, y_bar, z_bar]), 0.015, 0.015, segs=16,
                col=P.COL_BAR, spec=P.SPEC_METAL)
    # Hands grip crossbar at points ON the bar (same Y & Z as drawn bar `y_bar`, `z_bar`, and X on each shoulder's own side!):
    for s in ("L", "R"):
        shx = float(ps.pb.pos(f"upper_arm.{s}")[0])
        gx = np.clip(shx * 0.95, -0.29, 0.29)
        gt = np.array([gx, y_bar, z_bar])
        C.arm_to(ps, s, gt, pn=np.array([0.0, 1.0, 0.0]), hd_hint=np.array([0.0, -0.5, -0.5]),
                 b_ax=np.array([1.0, 0.0, 0.0]), pole=normalize(C.out_lat(ps, s) * 0.5 - UPW * 0.7), grip=0.85)
    return fd(ps, pm, ["quads"], {"glutes": 0.35, "hamstrings": 0.3, "calves": 0.25},
              floor_y=0.0, az=64, el=14, glow=0.88 + 0.2 * t)


def ex114(rig, t):
    """Indoor rowing machine: fixed rail along Z, sliding seat (intentional mover) carrying lifter's hips, feet fixed on
    footplate box at front (+Z) toward fixed flywheel; handle pulled to ribs at t=1."""
    pm = P.SceneMesh()
    rail_top = 0.26
    z_catch, z_finish = 0.04, -0.34
    zs = lerp_num(z_catch, z_finish, t)
    rail_cz = (-0.82 + 0.36) * 0.5
    pm.box((0.0, rail_top - 0.025, rail_cz), (0.045, 0.025, 0.59), col=P.COL_BAR, spec=P.SPEC_METAL)
    for rz in (-0.78, 0.28):
        pm.box((0.0, (rail_top - 0.05) * 0.5, rz), (0.035, (rail_top - 0.05) * 0.5, 0.035), col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((0.0, 0.018, rz), (0.30, 0.018, 0.05), col=P.COL_FRAME, spec=P.SPEC_METAL)
    fp_top = 0.12
    pm.box((0.0, (fp_top + 0.04) * 0.5, 0.48), (0.24, (fp_top - 0.04) * 0.5, 0.18), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, fp_top - 0.004, 0.48), (0.23, 0.006, 0.17), col=(0.12, 0.13, 0.15), spec=P.SPEC_RUBBER)
    fly_c = np.array([0.0, 0.42, 1.08])
    pm.box((0.0, 0.06, 0.78), (0.20, 0.05, 0.34), col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder(fly_c - np.array([0.06, 0, 0]), fly_c + np.array([0.06, 0, 0]), 0.24, 0.24, segs=28,
                col=(0.14, 0.16, 0.20), spec=P.SPEC_METAL)
    pm.cylinder(fly_c - np.array([0.065, 0, 0]), fly_c + np.array([0.065, 0, 0]), 0.06, 0.06, segs=16, col=P.COL_BAR, spec=P.SPEC_METAL)
    chain_exit = np.array([0.0, 0.54, 0.92])

    seat_surface_y = rail_top + 0.024
    # Seat pad moving with lifter at exact top surface `seat_surface_y`:
    pm.box((0.0, rail_top + 0.012, float(zs)), (0.17, 0.012, 0.15), col=P.COL_PAD, spec=P.SPEC_PAD)
    lean_deg = lerp_num(24.0, -12.0, t)
    ps = Pose(rig)
    seat_on_pad(ps, np.array([0.0, seat_surface_y, float(zs)]), np.array([0.0, 0.0, 1.0]),
                lean_deg=lean_deg, spine_flex=lerp_num(4.0, -4.0, t), neck_flex=0.0)
    for s in ("L", "R"):
        sx_h = 1.0 if ps.pb.pos(f"thigh.{s}")[0] >= ps.pelvis_pos[0] else -1.0
        ps.foot_floor(s, ankle_xz=(sx_h * 0.15, 0.44), toe_dir=normalize(np.array([0.0, 0.1, 1.0])), sole_dir=-UPW,
                      floor_y=fp_top, knee_pole=np.array([sx_h * 0.1, 0.6, 1.0]))

    sh_m = C.sh_mid(ps); hip_m = C.hip_mid(ps)
    p_catch = np.array([0.0, float(hip_m[1]) + 0.26, float(hip_m[2]) + 0.56])
    p_finish = sh_m * 0.35 + hip_m * 0.65 + np.array([0.0, 0.12, 0.0]) + np.array([0.0, 0.0, 0.22])
    hc = p_catch * (1.0 - float(t)) + p_finish * float(t)
    b_ax = np.array([1.0, 0.0, 0.0])
    C.pair_bar(ps, hc, b_ax, 0.20, pn=normalize(np.array([0.0, 0.5, -1.0])), hd=normalize(np.array([0.0, 0.6, -0.4])),
               pole_fn=lambda s, gt: normalize(np.array([sgn_side(s) * 0.3, -0.6, -0.8])), grip=0.9)
    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    c_bar = 0.5 * (gL + gR)
    b_ln = normalize(gL - gR) if np.linalg.norm(gL - gR) > 0.05 else b_ax
    pm.cylinder(c_bar - b_ln * 0.26, c_bar + b_ln * 0.26, 0.013, 0.013, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
    P.cable_line(pm, chain_exit, c_bar, sag=0.0, col=P.COL_CABLE, radius=0.004)
    fit = np.array([fly_c + np.array([0.0, 0.25, 0.0]), np.array([0.0, 0.0, -0.8])])
    return fd(ps, pm, ["quads", "upper_back"], {"hamstrings": 0.25, "glutes": 0.3, "biceps": 0.2, "lats": 0.25},
              fit=fit, floor_y=0.0, az=58, el=14, glow=0.85 + 0.2 * t)


def ex115(rig, t):
    """Jump rope: light bounce on studio floor (floor y=0), rope swung by handles held at sides."""
    pm = P.SceneMesh()
    ps = Pose(rig)
    # Hop height: t=0 feet on ground (rope passes low), t=1 feet lifted slightly off floor:
    hop_h = lerp_num(0.0, 0.095, t)
    pel = np.array([0.0, 0.92 + hop_h, 0.0])
    base_torso(ps, pel, UPW, np.array([0.0, 0.0, 1.0]), spine_flex=2.0, neck_flex=0.0)
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.11, 0.0), toe_dir=np.array([0.0, 0.12, 1.0]), sole_dir=-UPW,
                      floor_y=hop_h, knee_pole=np.array([sx * 0.06, 0.3, 1.0]))
    # Elbows tucked holding handles slightly in front of hips (`arm_fk` elbows bent ~75 deg, hands beside waist at z~+0.18):
    shL = ps.pb.pos("upper_arm.L")
    # Pose via planar_arm_fk so hands land predictably near hip height to sides:
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        ua_d = normalize(np.array([-out_s[0] * (-0.05), -1.0, 0.05]) + out_s * 0.14)
        fa_d = normalize(np.array([out_s[0], 0.0, 0.0]) * 0.18 + np.array([0.0, 0.12, 1.0]))  # forearm forward horizontal-ish
        # Simpler reliable C.arm_to to hand targets at hip sides slightly forward so fists hold handles pointing forward:
        gt = ps.pelvis_pos + out_s * 0.24 + np.array([0.0, -0.04, 0.18])
        C.arm_to(ps, s, gt, pn=-out_s, hd_hint=normalize(np.array([0.0, 0.0, 1.0])),
                 b_ax=None, pole=normalize(out_s * 0.6 - UPW * 0.8 - np.array([0, 0, 0.2])), grip=0.85)

    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    # Handles at fists (`knuckle_axis`):
    M.add_knuckle_handle(pm, gcL, ps.knuckle_axis("L"), half_len=0.065, r=0.012, col=P.COL_BAR_DARK)
    M.add_knuckle_handle(pm, gcR, ps.knuckle_axis("R"), half_len=0.065, r=0.012, col=P.COL_BAR_DARK)
    # Rope arc from gcL to gcR rotating in vertical plane perpendicular to hand line:
    # At t=0 rope down touching floor under/in front of feet; at t=1 rope arched high over head!
    alpha = math.radians(lerp_num(12.0, 172.0, t))  # angle from straight down toward forward & up
    u_arc = normalize(np.array([0.0, -math.cos(alpha), math.sin(alpha)]))
    pts = []
    bow_r = 0.86  # radius of rope bow from hands
    for k in range(19):
        s = k / 18.0
        base = gcL * (1.0 - s) + gcR * s
        pt = base + u_arc * (bow_r * math.sin(math.pi * s))
        # Rope cannot penetrate floor (studio floor y=0): clamp lowest point to y >= 0.012:
        pt = np.array([pt[0], max(0.012, float(pt[1])), pt[2]])
        pts.append(pt)
    pm.tube(pts, 0.006, (0.62, 0.86, 0.18), (0.3, 40.0), segs=8)
    return fd(ps, pm, ["calves"], {"quads": 0.2}, floor_y=0.0, az=38, el=14, glow=0.95 + 0.2 * t)


def ex116(rig, t):
    """Stair climber: fixed frame with side handrails along Z close enough for both hands (`x = +-0.29`), pedals moving."""
    pm = P.SceneMesh()
    u = 0.5 + 0.5 * math.cos(math.pi * float(t))
    hL = lerp_num(0.16, 0.44, u)
    hR = lerp_num(0.44, 0.16, u)
    hmid = 0.5 * (hL + hR)

    rx_rail = 0.29
    for sgn in (-1.0, 1.0):
        hx = sgn * rx_rail
        # Side rail along Z at height around 1.04 (`x` outside knees which reach at most |x| ~ 0.23):
        pm.cylinder((hx, 1.04, -0.20), (hx, 1.08, 0.22), 0.017, 0.017, segs=14, col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.cylinder((hx, 0.05, -0.20), (hx, 1.04, -0.20), 0.025, 0.025, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.cylinder((hx, 0.05, 0.22), (hx, 1.08, 0.22), 0.024, 0.024, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        pm.box((hx, 0.02, 0.01), (0.04, 0.02, 0.28), col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Chrome vertical step guide post behind rail:
        pm.cylinder((sgn * 0.26, 0.12, -0.25), (sgn * 0.26, 0.78, -0.25), 0.018, 0.018, segs=12, col=P.COL_BAR, spec=P.SPEC_METAL)
    # Front console mounted on fixed mast at z = 0.44 (clear of hands & legs):
    pm.cylinder((0.0, 0.08, 0.44), (0.0, 1.26, 0.42), 0.028, 0.028, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.box((0.0, 1.28, 0.41), (0.15, 0.075, 0.03), col=(0.15, 0.18, 0.24), spec=P.SPEC_METAL)
    pm.box((0.0, 0.04, -0.24), (0.28, 0.04, 0.16), col=(0.14, 0.16, 0.20), spec=P.SPEC_METAL)

    ps = Pose(rig)
    pel = np.array([0.0, hmid + 0.78, -0.04])
    up_b, fr_b, fh = torso_lean_vecs(10.0, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=2.0, neck_flex=-4.0)
    hmap = {"L": float(hL), "R": float(hR)}
    for s in ("L", "R"):
        mid_x = 0.5 * (ps.pb.pos("thigh.L")[0] + ps.pb.pos("thigh.R")[0])
        sx = 1.0 if ps.pb.pos(f"thigh.{s}")[0] >= mid_x else -1.0
        x_step_s = sx * 0.15
        hh = hmap[s]
        ps.foot_floor(s, ankle_xz=(x_step_s, 0.02), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                      floor_y=hh, knee_pole=np.array([sx * 0.06, 0.4, 1.0]))
        pm.box((x_step_s, hh - 0.03, 0.02), (0.13, 0.03, 0.20), col=(0.12, 0.13, 0.16), spec=P.SPEC_RUBBER)
        pm.box((x_step_s, hh - 0.003, 0.02), (0.125, 0.003, 0.19), col=(0.20, 0.22, 0.14), spec=P.SPEC_METAL)
        rail_x = 0.26 if sx > 0 else -0.26
        pm.cylinder((x_step_s, hh - 0.04, -0.16), (rail_x, hh - 0.04, -0.25), 0.018, 0.018, segs=10, col=P.COL_BAR, spec=P.SPEC_METAL)

    # Hands placed on side rails (`gt` computed relative shoulder side so within easy reach and ON drawn rail line!):
    for s in ("L", "R"):
        shx = ps.pb.pos(f"upper_arm.{s}")[0]
        sgn_x = 1.0 if shx > 0 else -1.0
        # Pick point ON side rail segment closest in Z to reachable hand position (`z` around 0.05):
        # Side rail endpoints: (sgn_x*0.29, 1.04, -0.20) and (sgn_x*0.29, 1.08, 0.22); at frac 0.6 -> y=1.064, z=0.052:
        gt = np.array([sgn_x * rx_rail, lerp_num(1.04, 1.08, 0.6), lerp_num(-0.20, 0.22, 0.6)])
        C.arm_to(ps, s, gt, pn=normalize(np.array([-sgn_x, 0.2, 0.0])), hd_hint=np.array([0.0, 0.0, 1.0]),
                 b_ax=np.array([0.0, 0.0, 1.0]), pole=normalize(np.array([sgn_x * 0.4, -0.8, -0.3])), grip=0.85)
    return fd(ps, pm, ["quads", "glutes"], {"calves": 0.25}, floor_y=0.0, az=58, el=14, glow=0.9 + 0.2 * t)


def ex117(rig, t):
    """Air bike: fixed frame, saddle, open fan cage wheel on front hub; feet pedal on fixed crank circle and hands
    push/pull moving dual-action handle levers that swing on fixed front pivots."""
    ps, pm, C_c, _, ped_pos, lat_x, R_c, hb_c, gt_hb = _bike_pose_and_frame(rig, t, air_bike=True)
    for s in ("L", "R"):
        sole_p = ps.sole_pos(s)
        pc = ped_pos[s]
        pm.cylinder(C_c + np.array([(0.08 if pc[0] > 0 else -0.08), 0.0, 0.0]),
                    (float(sole_p[0]), float(sole_p[1]) - 0.025, float(sole_p[2])), 0.016, 0.016, segs=10,
                    col=P.COL_BAR, spec=P.SPEC_METAL)
        pm.box((float(sole_p[0]), float(sole_p[1]) - 0.012, float(sole_p[2])), (0.065, 0.012, 0.075),
               col=P.COL_RUBBER, spec=P.SPEC_RUBBER)

    # Fixed fan wheel on fixed position derived from fixed `C_c` & fixed `hb_c` (both from fixed cache -> fixed over t!):
    fan_c = np.array([C_c[0], C_c[1] + 0.30, float(hb_c[2]) + 0.10])
    ax_f = np.array([1.0, 0.0, 0.0])  # fan disc axis along lateral X
    # Frame struts holding fan hub fixed:
    pm.cylinder(C_c, fan_c, 0.028, 0.028, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    # Open cage ring (two outer rings + inner cage spokes so it reads like a real air-bike fan, not solid disc):
    for off_x in (-0.05, 0.05):
        pm.torus(fan_c + ax_f * off_x, ax_f, 0.24, 0.012, col=(0.20, 0.23, 0.28), spec=P.SPEC_METAL, n_major=32, n_minor=10)
    pm.torus(fan_c, ax_f, 0.235, 0.008, col=VOLT * 0.6, spec=(0.4, 50.0), n_major=28, n_minor=8)
    for k in range(10):
        ang = 2.0 * math.pi * k / 10.0
        rim_p = fan_c + np.array([0.0, 0.235 * math.cos(ang), 0.235 * math.sin(ang)])
        pm.cylinder(fan_c, rim_p, 0.009, 0.009, segs=8, col=P.COL_BAR_DARK, spec=P.SPEC_METAL)
    pm.cylinder(fan_c - ax_f * 0.07, fan_c + ax_f * 0.07, 0.05, 0.05, segs=16, col=P.COL_BAR_DARK, spec=P.SPEC_METAL)
    # Fixed front mast top bar connecting fixed handlebar lever pivot positions:
    # Fixed lever pivots derived from FIXED `gt_hb` & `fan_c` (constant over t!):
    # Arm handles swing fore-aft comfortably in front of shoulders (`gt` always reachable -> hands on handles!):
    sh_m = C.sh_mid(ps)
    hl = ps.pb.pos("thigh.L")[0] - ps.pb.pos("thigh.R")[0]
    lat_lx = 1.0 if hl > 0 else -1.0
    for s in ("L", "R"):
        sx_s = 1.0 if s == "L" else -1.0
        # L shoulder side sign:
        hsx = ps.pb.pos(f"upper_arm.{s}")[0] - sh_m[0]
        s_side = 1.0 if hsx >= 0 else -1.0
        # Fixed handle grip base position ~0.28m in front of shoulders at chest height, swinging fore-aft by +-0.10m:
        s_off = lerp_num(-0.10, 0.10, t) * (1.0 if s == "L" else -1.0)
        gt = np.array([float(sh_m[0]) + s_side * 0.22, float(sh_m[1]) - 0.08, float(sh_m[2]) + 0.28 + s_off])
        # Fixed pivot on frame below handle rest position (`piv` uses FIXED `hb_c`/`C_c` so 100% fixed over t!):
        piv = np.array([float(gt_hb["L"][0]) * s_side / (0.23 if abs(gt_hb["L"][0]) > 0.01 else 1.0) * 0.18,
                        float(C_c[1]) + 0.55, float(fan_c[2])])
        # Cleaner fixed piv x directly from s_side times fixed constant (no dependency on moving gt!):
        piv = np.array([s_side * 0.20, float(C_c[1]) + 0.58, float(fan_c[2])])
        # Lever bar from fixed `piv` through measured hand `gt` (compute AFTER `arm_ik` below? Draw after posing so exact!):
        C.arm_to(ps, s, gt, pn=np.array([0.0, 1.0, 0.0]), hd_hint=normalize(np.array([0.0, 0.4, 1.0])),
                 b_ax=None, pole=normalize(np.array([s_side * 0.7, -0.6, 0.1])), grip=0.85)
        gc_s = ps.grip_center(s)
        # Lever rod from fixed `piv` through actual hand `gc_s` and slightly above so hands wrap the lever:
        lev_dir = normalize(gc_s - piv)
        lev_end = piv + lev_dir * (float(np.linalg.norm(gc_s - piv)) + 0.035)
        pm.cylinder(piv, lev_end, 0.018, 0.018, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
        # Horizontal grip sleeve at `gc_s` along hand knuckle axis so handle looks like handlebar:
        ka = ps.knuckle_axis(s)
        M.add_knuckle_handle(pm, gc_s, ka, half_len=0.055, r=0.016, col=P.COL_RUBBER)

    # Fixed mast struts connecting fixed pivots (`s_side` +-0.20, fixed height) down to fan frame -> draw fixed mast bar:
    pm.cylinder(np.array([-0.20, float(C_c[1]) + 0.58, float(fan_c[2])]),
                np.array([0.20, float(C_c[1]) + 0.58, float(fan_c[2])]), 0.02, 0.02, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    pm.cylinder(fan_c, np.array([0.0, float(C_c[1]) + 0.58, float(fan_c[2])]), 0.026, 0.026, segs=12, col=P.COL_FRAME, spec=P.SPEC_METAL)
    return fd(ps, pm, ["quads", "front_delts"], {"pectorals": 0.3, "lats": 0.25, "triceps": 0.2},
              floor_y=0.0, az=58, el=14, glow=0.85 + 0.2 * t)


def ex118(rig, t):
    """Mountain climber: straight high plank with hands on mat (fixed `palm_floor` spots on mat) and hips fixed so
    only legs alternate (`t=0` L knee driven up under chest, R leg straight back on toes; `t=1` legs swapped)."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, -0.20), length=2.75, width=1.1)
    cache = get_fixed_cache(rig)
    key = "mc_v3_fixed"
    if key not in cache:
        up_b = normalize(np.array([0.0, 0.10, 1.0]))
        fr_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_b) * up_b)
        ref = Pose(rig)
        base_torso(ref, np.array([0.0, mat_y + 0.28, -0.05]), up_b, fr_b, neck_flex=14.0)
        # Compute exact extended foot ankle JOINT positions via foot_floor on ref so extended sole is flush on mat:
        fxz = {}
        hip_mid = C.hip_mid(ref)
        for s in ("L", "R"):
            hs = ref.pb.pos(f"thigh.{s}")
            sx = 1.0 if hs[0] >= hip_mid[0] else -1.0
            # Fixed extended foot XZ behind hip by ~0.80m along -Z:
            ax_x = float(hs[0]) + sx * 0.02
            ax_z = float(hip_mid[2]) - 0.80
            fxz[s] = (ax_x, ax_z)
            ref.foot_floor(s, ankle_xz=fxz[s], toe_dir=np.array([0.0, 0.0, -1.0]), sole_dir=-UPW,
                           floor_y=mat_y, knee_pole=np.array([0.0, 1.0, 0.2]))
        ank_ext = {"L": ref.pb.pos("foot.L").copy(), "R": ref.pb.pos("foot.R").copy()}
        # Fixed palm positions on mat under shoulders (shoulders fixed since pelvis & torso orientation fixed!):
        pxz = {}
        for s in ("L", "R"):
            sh_s = ref.pb.pos(f"upper_arm.{s}")
            pxz[s] = (float(sh_s[0]) * 1.12, float(sh_s[2]) + 0.04)
        # Fixed hip targets per leg so legs placed relative fixed torso (even with `t` no change!):
        cache[key] = (up_b, fr_b, fxz, pxz, ank_ext)
    up_b, fr_b, fxz, pxz, ank_ext = cache[key]
    ps = Pose(rig)
    base_torso(ps, np.array([0.0, mat_y + 0.28, -0.05]), up_b, fr_b, neck_flex=14.0)
    # Legs via `leg_ik` first so hands placed AFTER (hands always on fixed mat spots!):
    u = float(t)
    m_fs_map = {}
    for s in ("L", "R"):
        # Tucked ankle target chosen from verified config `dz = +0.36, dy = -0.22` relative hip with knee_pole `(0,0.3,1)`:
        hip_s = ps.pb.pos(f"thigh.{s}")
        ank_tuck = np.array([float(hip_s[0]), float(hip_s[1]) - 0.20, float(hip_s[2]) + 0.34])
        ank_ext_p = ank_ext[s]
        drive = (1.0 - u) if s == "L" else u  # t=0 L tucked, R extended; t=1 R tucked, L extended
        ank = np.array([lerp_num(ank_ext_p[i], ank_tuck[i], drive) for i in range(3)])
        # Smooth foot direction lerp from flat toe point [0,0,-1] to tucked toe angle:
        td = normalize(np.array([0.0, lerp_num(0.0, -0.40, drive), lerp_num(-1.0, -0.90, drive)]))
        sd = normalize(np.array([0.0, -1.0, lerp_num(0.0, 0.35, drive)]))
        # Ensure sole bottom does not sink into mat when lerping ankle (shift ank up slightly if needed):
        m_fs = rig.midx[f"foot.{s}"]
        b_rest = ps.sole_bot_rest[s]
        for _ in range(3):
            ps.leg_ik(s, ankle=ank, toe_dir=td, sole_dir=sd,
                      knee_pole=normalize(np.array([0.0, 0.5, 1.0])) if drive > 0.3 else np.array([0.0, 1.0, 0.2]))
            Msk = ps.pb.Mskin[m_fs]
            pts = b_rest @ Msk[:3, :3].T + Msk[:3, 3]
            mn_s = float(pts[:, 1].min())
            if mn_s < float(mat_y):
                ank = ank + np.array([0.0, float(mat_y) - mn_s, 0.0])
            else:
                break
        ps.leg_ik(s, ankle=ank, toe_dir=td, sole_dir=sd,
                  knee_pole=normalize(np.array([0.0, 0.5, 1.0])) if drive > 0.3 else np.array([0.0, 1.0, 0.2]))
    for s in ("L", "R"):
        sx = 1.0 if pxz[s][0] >= 0 else -1.0
        ps.palm_floor(s, palm_xz=pxz[s], hand_dir=np.array([0.0, 0.0, 1.0]), floor_y=mat_y + 0.012,
                      elbow_pole=np.array([sx * 0.25, -0.1, -0.85]), grip=0.04)
    return fd(ps, pm, ["abs"], {"obliques": 0.35, "quads": 0.25, "front_delts": 0.2},
              floor_y=0.0, az=72, el=16, glow=0.9 + 0.2 * t)


def ex119(rig, t):
    """Burpee: smooth loop between high/low plank on mat (`t=0`) and standing tall jump with arms overhead (`t=1`).
    Uses continuous `lean` from 80 deg (horizontal plank hips->shoulders along +Z) to 0 deg (upright standing)."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, -0.35), length=2.7, width=1.15)
    ps = Pose(rig)
    lean = lerp_num(82.0, 2.0, t)
    pel = np.array([0.0, lerp_num(mat_y + 0.30, 0.93, t), lerp_num(-0.32, -0.05, t)])
    up_b, fr_b, fh = torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=0.0, chest_flex=0.0, neck_flex=lerp_num(8.0, 0.0, t), head_flex=4.0)
    # Feet interpolated from plank staggered toes on mat behind (-Z) to standing stance under hips (`0`):
    z_L = lerp_num(-0.92, -0.05, t)
    z_R = lerp_num(-0.98, -0.05, t)
    ps.foot_floor("L", ankle_xz=(0.21, z_L), toe_dir=normalize(np.array([0.0, lerp_num(0.1, 0.0, t), 1.0])),
                  sole_dir=normalize(np.array([0.0, -1.0, lerp_num(0.25, 0.0, t)])),
                  floor_y=mat_y, knee_pole=np.array([0.18, 0.3, 1.0]))
    ps.foot_floor("R", ankle_xz=(-0.21, z_R), toe_dir=normalize(np.array([0.0, 0.0, 1.0])), sole_dir=-UPW,
                  floor_y=mat_y, knee_pole=np.array([-0.18, 0.3, 1.0]))
    # Arms interpolate from hands on mat in front of shoulders at t=0 to overhead raised hands at t=1:
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sx = 1.0 if sh_s[0] >= 0 else -1.0
        wr_mat = np.array([sx * 0.25, mat_y + 0.06, float(sh_s[2]) + 0.22])
        wr_top = sh_s + np.array([sx * 0.12, 0.47, 0.04])
        wt = wr_mat * (1.0 - float(t)) + wr_top * float(t)
        # At t=1 hands can be slightly wider overhead; at t=0 palm down on mat, at t=1 palm forward:
        ps.arm_ik(s, wrist=wt, hand_dir=normalize(np.array([0.0, lerp_num(0.2, 1.0, t), lerp_num(1.0, 0.05, t)])),
                  palm_dir=normalize(np.array([0.0, lerp_num(-1.0, 0.1, t), 0.25])), elbow_pole=np.array([sx * 0.6, 0.0, -0.4]), grip=0.1)
    # Ensure nothing sinks below mat at t=0 -> t=1 in clean manner: legs foot_floor and wrists IK clamped to shoulder reach so body above mat. Check not needed.
    return fd(ps, pm, ["quads", "pectorals"], {"abs": 0.3, "front_delts": 0.3, "glutes": 0.25},
              floor_y=0.0, az=62, el=14, glow=0.85 + 0.25 * t)


def ex120(rig, t):
    """Jumping jack: feet jumping from together to wide on thin mat while arms swing from sides overhead."""
    pm = P.SceneMesh()
    mat_y = mat_slab(pm, (0.0, 0.0), length=1.5, width=1.4, top_y=0.02)
    ps = Pose(rig)
    w_half = lerp_num(0.085, 0.40, t)
    hop = math.sin(math.pi * float(t)) * 0.03
    base_torso(ps, np.array([0.0, mat_y + 0.935 + hop, 0.0]), UPW, np.array([0.0, 0.0, 1.0]), spine_flex=0.0, neck_flex=0.0)
    for s in ("L", "R"):
        sx_h = 1.0 if ps.pb.pos(f"thigh.{s}")[0] >= 0 else -1.0
        ps.foot_floor(s, ankle_xz=(sx_h * w_half, 0.0), toe_dir=normalize(np.array([sx_h * (w_half - 0.08) * 0.7, 0.0, 1.0])),
                      sole_dir=-UPW, floor_y=mat_y + hop, knee_pole=np.array([sx_h * 0.2, 0.2, 1.0]))
    ang = math.radians(lerp_num(6.0, 152.0, t))
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        u_up = ps.up_dir
        out_p = normalize(out_s - np.dot(out_s, u_up) * u_up)
        ua_d = normalize(-u_up * math.cos(ang) + out_p * math.sin(ang))
        pd = np.array([0.0, 0.0, 1.0])
        planar_arm_fk(ps, s, ua_d, fa_dir=ua_d, ua_front=pd, palm_dir=pd, grip=0.1)
    return fd(ps, pm, ["calves", "side_delts"], {"quads": 0.25, "front_delts": 0.25},
              floor_y=0.0, az=34, el=12, glow=0.9 + 0.2 * t)


def ex121(rig, t):
    """Box jump: lifter jumps from studio floor in front of fixed box onto its top (t=0 on floor in front,
    t=1 standing locked out on top of box at y=0.45), feet trace clean Bezier arc clearing box edge."""
    box_h = 0.45
    box_cz = 0.32  # box spans z in [0.05, 0.59] with size_z = 0.54
    pm = P.SceneMesh()
    P.add_box_platform(pm, (0.0, box_cz), height=box_h, size=(0.72, 0.54))

    ps = Pose(rig)
    # Pelvis moves smoothly from floor stance (z=-0.22) over box to standing on box top (z=+0.28):
    u = float(t)
    pel = np.array([0.0, lerp_num(0.91, box_h + 0.91, u) + math.sin(math.pi * u) * 0.12, lerp_num(-0.24, 0.28, u)])
    lean = lerp_num(20.0, 4.0, u)
    up_b, fr_b, fh = torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(6.0, 0.0, u), neck_flex=0.0)

    # Quadratic Bezier trajectory for sole bottom Y and foot Z (clears box top 0.45 easily at box front edge z=0.05):
    A = np.array([0.0, -0.24])  # (y, z) at t=0 on floor
    B = np.array([0.95, 0.16])  # high control point above box edge
    Cc = np.array([box_h, 0.28])  # landing on box top
    Pz_y = (1.0 - u) ** 2 * A[0] + 2.0 * (1.0 - u) * u * B[0] + u ** 2 * Cc[0]
    Pz_z = (1.0 - u) ** 2 * A[1] + 2.0 * (1.0 - u) * u * B[1] + u ** 2 * Cc[1]
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.17, float(Pz_z)), toe_dir=normalize(np.array([0.0, 0.05, 1.0])),
                      sole_dir=-UPW, floor_y=float(Pz_y), knee_pole=np.array([sx * 0.1, 0.5, 1.0]))
    # Arms swing up-forward then balance out in front on box:
    ang = math.radians(lerp_num(10.0, 75.0, math.sin(math.pi * u * 0.85)))
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        ua_d = normalize(np.array([0.0, -math.cos(ang), math.sin(ang)]) + out_s * 0.10)
        planar_arm_fk(ps, s, ua_d, fa_dir=normalize(ua_d + np.array([0.0, 0.15, 0.2])),
                      ua_front=np.array([0.0, 0.3, 1.0]), palm_dir=np.array([0.0, 0.0, -1.0]), grip=0.2)
    return fd(ps, pm, ["quads", "glutes"], {"calves": 0.35, "hamstrings": 0.2},
              floor_y=0.0, az=62, el=14, glow=0.9 + 0.2 * t)


# ---------------------------------------------------------------------------
# 122..135 Mobility & Stability
# ---------------------------------------------------------------------------

def ex122(rig, t):
    """Half-kneeling hip flexor stretch: back knee resting on mat (`knee` low on mat via `leg_ik` knee pole down),
    front foot flat on mat at fixed XZ; hips glide forward into hip-flexor stretch at t=1."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.05), length=2.3, width=1.05)
    ps = Pose(rig)
    u = float(t)
    up_hk = normalize(np.array([0.0, 0.995, 0.10]))
    fr_hk = normalize(np.array([0.0, -0.10, 0.995]))
    hm = np.array([0.0, lerp_num(mat_y + 0.49, mat_y + 0.465, u), lerp_num(-0.06, 0.08, u)])
    _set_hip_mid(ps, hm, up_hk, fr_hk, spine_flex=lerp_num(0.0, -4.0, u), neck_flex=0.0)
    # Determine character L side (`L` hip x) so front leg is on +X? Use fixed legs: front leg = L on its own side:
    # Put front foot L forward (`+Z` along facing dir) at fixed `ankle_xz` relative hip lateral side:
    hl_x = float(ps.pb.pos("thigh.L")[0])
    front_s = "L"
    back_s = "R"
    fxL = hl_x  # front foot ankle x directly under L hip's lateral line
    ps.foot_floor(front_s, ankle_xz=(float(fxL), 0.36), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=mat_y, knee_pole=np.array([0.0, 0.3, 1.0]))
    hb_x = float(ps.pb.pos(f"thigh.{back_s}")[0])
    # Back ankle fixed on mat behind on back-leg X lane:
    ps.leg_ik(back_s, ankle=np.array([hb_x, mat_y + 0.085, -0.52]), toe_dir=np.array([0.0, -0.1, -1.0]),
              sole_dir=UPW, knee_pole=normalize(np.array([0.0, -1.0, 0.4])))
    # Hands resting lightly on front knee (`knL` position):
    knF = ps.pb.pos(f"shin.{front_s}")
    gt_base = np.array([float(knF[0]), float(knF[1]) + 0.07, float(knF[2]) - 0.05])
    for s in ("L", "R"):
        off = np.array([0.06 if s == front_s else -0.06, 0.0, 0.0])
        C.arm_to(ps, s, gt_base + off, pn=np.array([0.0, -1.0, 0.0]), hd_hint=np.array([0.0, -0.2, 1.0]),
                 pole=normalize(np.array([gt_base[0], 0.4, -0.5])), grip=0.25)
    return fd(ps, pm, ["quads"], {"adductors": 0.25, "glutes": 0.2},
              floor_y=0.0, az=62, el=13, glow=0.9 + 0.2 * t)


def ex123(rig, t):
    """Seated hamstring stretch on mat: legs extended straight forward along +Z with heels on mat, torso folds forward
    over thighs at t=1 and hands reach toward ankles/shins."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.3), length=2.3, width=1.0)
    ps = Pose(rig)
    pel = np.array([0.0, mat_y + 0.105, 0.0])
    # Torso `up` (hips->shoulders): t=0 tall seated upright-ish `[0, 0.95, 0.30]`? Legs extend along `+Z` so folding forward
    # rotates `up` from `[0, 0.96, -0.28]` (slightly back) toward `[0, 0.38, 0.92]` (leaning forward over `+Z` legs!).
    up_t = normalize(np.array([0.0, lerp_num(0.96, 0.36, t), lerp_num(-0.25, 0.93, t)]))
    fr_t = normalize(np.array([0.0, 1.0, 0.0]) - np.dot(np.array([0.0, 1.0, 0.0]), up_t) * up_t)
    # For up_t=[0, 0.96, -0.25] `front` perpendicular is [0, 0.25, 0.96] (+Z along legs & slightly up) -> check dot:
    fr_t = normalize(np.array([0.0, -up_t[2], up_t[1]]))  # [0, -up_z, up_y] orthogonal to up_t (`up_z*(-up_z)? dot = up_y*(-up_z) + up_z*up_y = 0`!)
    # Choose sign of fr_t so chest faces up/+Z direction (toward legs side +Z & sky):
    if fr_t[2] < 0 and t < 0.7:
        fr_t = -fr_t
    # Simpler explicit front vector: rotate UPW around X so perpendicular to up_t with positive Y component (chest facing up/forward):
    fr_t = normalize(np.array([0.0, up_t[2] if False else 1.0, 0.0]) - np.dot(np.array([0.0, 1.0, 0.0]), up_t) * up_t)
    # `UPW` projected perpendicular to `up_t` is always +Y-ish (`front` = direction chest faces = UP perpendicular to spine)!
    base_torso(ps, pel, up_t, fr_t, spine_flex=lerp_num(2.0, 22.0, t), chest_flex=lerp_num(0.0, 12.0, t),
               neck_flex=lerp_num(4.0, 16.0, t), head_flex=4.0)
    # Extended legs via leg_ik to fixed ankle positions on mat (heels on mat, toes pointing UP!):
    anks = {}
    for s in ("L", "R"):
        sx = 1.0 if s == "L" else -1.0  # verify hip L x sign below using actual:
        sx_h = 1.0 if ps.pb.pos(f"thigh.{s}")[0] >= C.hip_mid(ps)[0] else -1.0
        ank = np.array([sx_h * 0.13, mat_y + 0.085, 0.86])
        ps.leg_ik(s, ankle=ank, toe_dir=np.array([0.0, 1.0, 0.0]), sole_dir=np.array([0.0, 0.0, 1.0]),
                  knee_pole=normalize(np.array([0.0, 1.0, 0.05])))
        anks[s] = (ps.pb.pos(f"shin.{s}"), ps.pb.pos(f"foot.{s}"))  # shin = knee joint, foot = ankle joint
    # Hands reaching to shins: at t=0 hands around mid-shin, at t=1 hands closer to ankles:
    for s in ("L", "R"):
        kn_s, ank_s = anks[s]
        f_u = lerp_num(0.25, 0.85, t)  # fraction from knee toward ankle along lower leg
        p_on_leg = kn_s * (1.0 - f_u) + ank_s * f_u
        # Compute tibia/shin direction so hand sits ON TOP of shin skin:
        gt = np.array([float(p_on_leg[0]), float(p_on_leg[1]) + 0.055, float(p_on_leg[2])])
        C.arm_to(ps, s, gt, pn=np.array([0.0, -1.0, 0.0]), hd_hint=normalize(np.array([0.0, 0.1, 1.0])),
                 b_ax=None, pole=normalize(np.array([p_on_leg[0] * 2.0, 0.4, -0.3])), grip=0.65)
    return fd(ps, pm, ["hamstrings"], {"calves": 0.2, "lower_back": 0.15},
              floor_y=0.0, az=68, el=18, glow=0.95 + 0.2 * t)


def ex124(rig, t):
    """Standing quadriceps stretch: standing on L leg, R leg pulled back via `leg_ik` (knee pointing down, heel up at
    glute) held by R hand gripping ankle (`cam_az` on R side so stretched quad clearly visible!)."""
    pm = P.SceneMesh()
    ps = Pose(rig)
    base_torso(ps, np.array([0.0, 0.92, 0.0]), UPW, np.array([0.0, 0.0, 1.0]), spine_flex=0.0, neck_flex=0.0)
    # L on `+X` for UPW, front=+Z; verify with thigh X:
    stand_s = "L" if ps.pb.pos("thigh.L")[0] > ps.pb.pos("thigh.R")[0] else "R"
    hold_s = "R" if stand_s == "L" else "L"
    ps.foot_floor(stand_s, ankle_xz=(float(ps.pb.pos(f"thigh.{stand_s}")[0]), 0.0), toe_dir=np.array([0.0, 0.0, 1.0]),
                  sole_dir=-UPW, floor_y=0.0, knee_pole=np.array([0.0, 0.2, 1.0]))
    hip_h = ps.pb.pos(f"thigh.{hold_s}")
    # At t=0 ankle slightly further/lower (less stretch) -> t=1 ankle tucked closer to hip/glute (`dz` smaller, `dy` slightly up):
    dy_t = lerp_num(-0.06, 0.03, t)
    dz_t = lerp_num(-0.31, -0.24, t)
    ank_t = np.array([float(hip_h[0]), float(hip_h[1]) + dy_t, float(hip_h[2]) + dz_t])
    ps.leg_ik(hold_s, ankle=ank_t, toe_dir=normalize(np.array([0.0, -0.45, -0.9])),
              sole_dir=normalize(np.array([0.0, -0.9, 0.45])), knee_pole=normalize(np.array([0.0, -1.0, -0.2])))
    ank_act = ps.pb.pos(f"foot.{hold_s}")
    # Hand on `hold_s` grips ankle (slightly offset outward so hand doesn't bury inside ankle):
    out_h = C.out_lat(ps, hold_s)
    gt_h = ank_act + out_h * 0.03
    sh_h = ps.pb.pos(f"upper_arm.{hold_s}")
    hd = normalize(gt_h - sh_h)
    pn = normalize(out_h - np.dot(out_h, hd) * hd)
    ps.arm_ik(hold_s, grip_target=gt_h, hand_dir=hd, palm_dir=pn,
              elbow_pole=normalize(out_h * 0.6 + np.array([0.0, -0.6, -0.4])), grip=0.75)
    # Free arm out to side slightly for balance:
    out_f = C.out_lat(ps, stand_s)
    planar_arm_fk(ps, stand_s, normalize(out_f * 0.8 - UPW * 0.4), fa_dir=normalize(out_f * 0.85 + np.array([0.0, 0.1, 0.0])),
                  palm_dir=np.array([0.0, -1.0, 0.0]), grip=0.2)
    return fd(ps, pm, ["quads"], None, floor_y=0.0, az=-64, el=13, glow=1.0)


def ex125(rig, t):
    """Wall calf stretch: fixed wall in front (+Z side, front face at z=wall_front facing -Z toward lifter);
    hands pressing wall at fixed points, back foot heel planted on floor, hips leaning forward at t=1."""
    pm = P.SceneMesh()
    wall_z = 0.52  # front face plane at z=0.52 facing -Z toward lifter
    flat_wall(pm, (0.0, wall_z), width=1.6, height=2.4, thickness=0.10, face_normal=(0.0, 0.0, -1.0))
    mat_slab(pm, (0.0, -0.1), length=1.8, width=1.0, top_y=0.003)

    ps = Pose(rig)
    # t=0 hips slightly further back from wall; t=1 hips pressed forward toward wall (`pel.z` moves +Z):
    u = float(t)
    pel = np.array([0.0, lerp_num(0.80, 0.78, u), lerp_num(-0.22, -0.10, u)])
    up_b, fr_b, fh = torso_lean_vecs(10.0, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=0.0, neck_flex=0.0)
    # Front leg L foot closer to wall (`z = 0.06`) bent knee; back leg R foot further back (`z = -0.38`) heel flat on floor!
    ps.foot_floor("L", ankle_xz=(0.15, 0.06), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.0, knee_pole=np.array([0.15, 0.3, 1.0]))
    ps.foot_floor("R", ankle_xz=(-0.15, -0.36), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.0, knee_pole=np.array([-0.13, 0.15, 1.0]))
    # Hands pressed flat on fixed wall face (`z = wall_z` front face -> wrist/hand center slightly toward lifter):
    for s in ("L", "R"):
        sx_sh = ps.pb.pos(f"upper_arm.{s}")[0]
        sgx = 1.0 if sx_sh >= 0 else -1.0
        gt = np.array([sgx * 0.25, 1.04, wall_z - 0.04])  # fixed on wall face!
        C.arm_to(ps, s, gt, pn=normalize(np.array([0.0, 0.0, 1.0])), hd_hint=np.array([0.0, 1.0, 0.0]),
                 b_ax=None, pole=normalize(np.array([sgx * 0.35, -0.9, -0.3])), grip=0.25)
    fit = np.array([[0.0, 1.04, wall_z], [0.0, 0.1, wall_z]])
    return fd(ps, pm, ["calves"], None, fit=fit, floor_y=0.0, az=74, el=12, glow=1.0 + 0.1 * t)


def ex126(rig, t):
    """Doorway chest stretch: fixed doorframe jambs at x=+-0.48 along X plane z=0; hands gripping jambs at fixed points
    while lifter steps/lunges forward through doorway at t=1 opening pecs."""
    pm = P.SceneMesh()
    zf = 0.0
    # Fixed doorframe jambs (square posts at x = +-0.50, thickness 0.10 so inner faces at x = +-0.45), height to 2.08 + header lintel:
    for sgn in (-1.0, 1.0):
        pm.box((sgn * 0.51, 1.04, zf), (0.06, 1.04, 0.065), col=(0.24, 0.26, 0.30), spec=P.SPEC_PAD)
    pm.box((0.0, 2.12, zf), (0.64, 0.045, 0.065), col=(0.24, 0.26, 0.30), spec=P.SPEC_PAD)
    # Small threshold floor strip fixed on ground:
    pm.box((0.0, 0.004, zf), (0.55, 0.004, 0.08), col=(0.15, 0.17, 0.20), spec=P.SPEC_METAL)

    ps = Pose(rig)
    # Lifter lunges forward (+Z, through doorway): t=0 pelvis slightly behind plane (-0.10), t=1 pelvis forward past plane (+0.08) leaning into stretch:
    u = float(t)
    pel = np.array([0.0, lerp_num(0.90, 0.86, u), lerp_num(-0.16, 0.06, u)])
    lean = lerp_num(4.0, 16.0, u)
    up_b, fr_b, fh = torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(0.0, -4.0, u), chest_flex=0.0, neck_flex=0.0)
    # Front leg L stepping through doorway (`+Z`), rear leg R back on toes:
    ps.foot_floor("L", ankle_xz=(0.17, lerp_num(0.12, 0.34, u)), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=0.0, knee_pole=np.array([0.18, 0.4, 1.0]))
    ps.foot_floor("R", ankle_xz=(-0.16, lerp_num(-0.28, -0.34, u)), toe_dir=normalize(np.array([0.0, 0.12, 1.0])),
                  sole_dir=normalize(rot_axis(np.array([1.0, 0.0, 0.0]), 22.0) @ np.array([0.0, -1.0, 0.0])),
                  floor_y=0.0, knee_pole=np.array([-0.14, 0.3, 1.0]))
    # Hands gripping fixed inner faces of doorframe jambs at fixed (x=+-0.43, y=1.36, z=zf):
    # Match sides by shoulder x relative center:
    shLx = float(ps.pb.pos("upper_arm.L")[0])
    for s in ("L", "R"):
        s_x = 0.43 if (s == "L" and shLx > 0) or (s != "L" and shLx <= 0) else -0.43
        gt = np.array([s_x, 1.36, zf])
        # Forearms vertical up jambs (`hd` pointing UP along jamb), palms gripping jamb side facing door center:
        to_center = np.array([-np.sign(s_x), 0.0, 0.0])
        C.arm_to(ps, s, gt, pn=to_center, hd_hint=np.array([0.0, 1.0, 0.0]),
                 b_ax=None, pole=normalize(np.array([np.sign(s_x) * 0.9, -0.3, -0.4])), grip=0.8)
    # Draw vertical handle/jamb grip highlight bars at hands? Jambs already drawn — arms extend behind plane opening pecs!
    return fd(ps, pm, ["pectorals"], {"front_delts": 0.35}, floor_y=0.0, az=34, el=12, glow=1.0 + 0.2 * t)


def ex127(rig, t):
    """Cat-Cow: quadruped with hands on mat (fixed `palm_floor` spots) & knees/shins on mat (`leg_dirs` on mat).
    t=0 arched rounded Cat (back rounded UP, chin tucked); t=1 extended Cow (spine extended, chest lifted)."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.0), length=2.1, width=1.05)
    # `_quad_f` poses legs via `leg_dirs` relative hip so aligning knee joint height places knees & shins along mat cleanly:
    ps = Pose(rig)
    u = float(t)
    sflex = lerp_num(-24.0, 20.0, u)
    chestf = lerp_num(-8.0, 12.0, u)
    neckf = lerp_num(26.0, -14.0, u)
    py = mat_y + 0.54
    for _ in range(4):
        _quad_f(ps, mat_y, py, sflex, neckf, chestf, hand_z=0.23)
        ky = 0.5 * (ps.pb.pos("shin.L")[1] + ps.pb.pos("shin.R")[1])
        py += (mat_y + 0.065) - ky
    _quad_f(ps, mat_y, py, sflex, neckf, chestf, hand_z=0.23)
    return fd(ps, pm, ["lower_back"], {"abs": 0.4}, floor_y=0.0, az=72, el=16, glow=0.95 + 0.2 * t)


def ex128(rig, t):
    """Open Book thoracic rotation: side-lying on left side on mat, knees bent stacked on mat; arms start extended
    together on front side (`+X`) on mat and top arm R opens wide onto mat on back side (`-X`) at t=1."""
    mat_y = 0.02
    pm = P.SceneMesh()
    mat_slab(pm, (0.0, 0.1), length=2.4, width=1.35, top_y=mat_y)
    ps = _side_lying_left(rig, mat_y=mat_y, hip_flex_l=42.0, knee_flex_l=96.0)
    knL = ps.pb.pos("shin.L"); ankL = ps.pb.pos("foot.L")
    ps.leg_ik("R", ankle=ankL + np.array([0.0, 0.10, 0.0]), toe_dir=normalize(np.array([0.35, 0.0, 1.0])),
              sole_dir=normalize(np.array([0.88, -0.2, -0.2])), knee_pole=normalize(np.array([0.6, 0.35, -0.5])))
    # Bottom arm L resting on mat extended along `+X` (in front on mat):
    shL = ps.pb.pos("upper_arm.L")
    # Place bottom hand on mat via palm_floor at `x` in front of chest on mat (`y` kept on mat):
    ua_b = normalize(np.array([1.0, 0.0, 0.05]))
    ps.arm_fk("L", ua_dir=ua_b, ua_front=np.array([0.0, 1.0, 0.0]), fa_dir=ua_b, fa_front=np.array([0.0, 1.0, 0.0]),
              hand_dir=ua_b, palm_dir=np.array([0.0, 0.0, 1.0]), grip=0.15, u_lean=2.0)

    shR = ps.pb.pos("upper_arm.R")
    # Start & end `grip` positions on mat at front (`+X`) and back (`-X`) relative shoulder x (`shR[0]` ~0.03):
    gt0 = np.array([float(shR[0]) + 0.35, mat_y + 0.09, float(shR[2])])
    gt1 = np.array([float(shR[0]) - 0.35, mat_y + 0.09, float(shR[2])])
    # Quadratic Bezier control point high up above shoulder so arc swings cleanly over without dipping through mat:
    ctrl = np.array([float(shR[0]) - 0.04, float(shR[1]) + 0.24, float(shR[2])])
    u = float(t)
    gt_mid = gt0 * ((1.0 - u) ** 2) + ctrl * (2.0 * (1.0 - u) * u) + gt1 * (u ** 2)
    ps.arm_ik("R", grip_target=gt_mid, hand_dir=normalize(np.array([np.sign(gt_mid[0] - shR[0]) if abs(gt_mid[0] - shR[0]) > 0.05 else 0.1, 0.25, 0.0])),
              palm_dir=normalize(np.array([0.0, -1.0, 0.1])), elbow_pole=normalize(np.array([0.0, 0.5, 0.8])), grip=0.25)
    return fd(ps, pm, ["upper_back"], {"pectorals": 0.35, "rear_delts": 0.2},
              floor_y=0.0, az=166, el=36, glow=1.0 + 0.2 * t)


def ex129(rig, t):
    """World's greatest stretch: deep lunge on mat with hands on mat inside front foot, then one arm rotates up to ceiling."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, 0.0), length=2.5, width=1.1)
    ps = Pose(rig)
    # Lunge pelvis low forward (`L` front foot at x=+0.20, z=+0.30):
    pel = np.array([0.0, lerp_num(0.66, 0.68, t), lerp_num(0.08, 0.06, t)])
    lean = lerp_num(58.0, 42.0, t)  # hinged forward at start reaching to mat, lifting slightly as arm rotates open
    up_b, fr_b, fh = torso_lean_vecs(lean, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(12.0, 6.0, t), twist=lerp_num(0.0, -18.0, t), neck_flex=8.0)
    # Front foot L flat on mat at fixed position; rear leg R extended back on ball of foot on mat:
    ps.foot_floor("L", ankle_xz=(0.20, 0.32), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=mat_y, knee_pole=np.array([0.2, 0.4, 1.0]))
    Rf = rot_axis(np.array([1.0, 0.0, 0.0]), 28.0)
    ps.foot_floor("R", ankle_xz=(-0.15, -0.58), toe_dir=normalize(Rf @ np.array([0.0, 0.0, 1.0])),
                  sole_dir=normalize(Rf @ np.array([0.0, -1.0, 0.0])), floor_y=mat_y,
                  knee_pole=np.array([-0.14, 0.35, 1.0]))
    # Determine side of front foot L in world X (front foot placed at +0.20 so L at +X):
    # Supporting hand on mat inside front foot (`R` hand on mat via `palm_floor` fixed XZ on mat at x=+0.03, z=0.34 inside front foot!):
    R_hand_s = "L" if ps.pb.pos("thigh.L")[0] < 0 else "R"
    # Keep the hand whose palm target is nearer torso reachable on mat: place fixed palm on mat at `(x=0.0, z=0.36)` between legs slightly inside front foot:
    palm_fixed = (-0.02 if ps.pb.pos("thigh.R")[0] < 0 else 0.02, 0.38)
    # Assign supporting hand = leg R's side? Simpler choose one arm explicitly ("R" hand on mat fixed XZ):
    ps.palm_floor("R", palm_xz=(0.02, 0.36), hand_dir=np.array([0.0, 0.0, 1.0]), floor_y=mat_y + 0.022,
                  elbow_pole=np.array([-0.2, -0.6, -0.5]), grip=0.05)
    # Rotating arm `L` sweeps from down near mat next to front foot at t=0 up to straight overhead at t=1:
    shL = ps.pb.pos("upper_arm.L")
    w0 = np.array([float(shL[0]) * 0.45, mat_y + 0.075, float(shL[2]) + 0.28])
    w1 = np.array([float(shL[0]) + 0.12, float(shL[1]) + 0.45, float(shL[2]) + 0.08])
    u = float(t)
    wt = w0 * (1.0 - u) + w1 * u
    hd = normalize(np.array([0.0, lerp_num(0.2, 1.0, u), lerp_num(1.0, 0.05, u)]))
    ps.arm_ik("L", wrist=wt, hand_dir=hd, palm_dir=normalize(np.array([1.0, 0.2, 0.0])),
              elbow_pole=np.array([0.4, 0.0, -0.5]), grip=0.2)
    return fd(ps, pm, ["hamstrings", "glutes"], {"quads": 0.3, "adductors": 0.25, "upper_back": 0.25},
              floor_y=0.0, az=62, el=16, glow=0.95 + 0.15 * t)


def ex130(rig, t):
    """Knee-to-wall ankle mobility: front facing fixed wall at `wall_z`; back foot? Front foot FLAT on mat at fixed XZ
    while knee glides forward to touch the wall (`t=1`) — sole never leaves floor."""
    pm = P.SceneMesh()
    wall_z = 0.46
    flat_wall(pm, (0.0, wall_z), width=1.5, height=2.3, thickness=0.10, face_normal=(0.0, 0.0, -1.0))
    mat_slab(pm, (0.0, 0.0), length=1.6, width=1.0, top_y=0.02)
    mat_y = 0.02

    ps = Pose(rig)
    # Both feet flat on mat at fixed positions (front testing foot near wall at z_foot, back foot further behind supporting!):
    u = float(t)
    # Front foot (`L`) sole stays 100% flat on mat at fixed ankle_xz (`x=0.0` center or slightly offset from wall to touch knee):
    # Use one foot forward close to wall (`foot L` at z=0.06 so toes ~z=0.22 vs wall face z=0.46? Put foot slightly closer: ankle x z=(0.0, 0.12) with toes near z=0.26; knee reaches z=wall_z on stretch!).
    # Let's place front foot at fixed `(x=0.0, z=0.16)` and rear foot at fixed `(x=+0.30 or -0.30, z=-0.24)` outside for support:
    pel = np.array([0.0, l(0.88, 0.87, u) if False else lerp_num(0.88, 0.86, u), lerp_num(-0.12, 0.03, u)])
    up_b, fr_b, fh = torso_lean_vecs(8.0, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=lerp_num(0.0, 4.0, u), neck_flex=0.0)
    # Working foot (`L` centered in front at x=0.08 so visible & knee tracks straight into wall!):
    ps.foot_floor("L", ankle_xz=(0.06, 0.14), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=mat_y, knee_pole=np.array([0.05, 0.15, 1.0]))
    # Supporting back foot behind at z=-0.38:
    ps.foot_floor("R", ankle_xz=(-0.22, -0.36), toe_dir=np.array([0.0, 0.0, 1.0]), sole_dir=-UPW,
                  floor_y=mat_y, knee_pole=np.array([-0.2, 0.3, 1.0]))
    # Hands resting on wall lightly (fixed wall face points — help balance):
    for s in ("L", "R"):
        gt = np.array([0.18 if s == "L" else -0.18, 1.12, wall_z - 0.03])
        C.arm_to(ps, s, gt, pn=np.array([0.0, 0.0, 1.0]), hd_hint=np.array([0.0, 1.0, 0.0]),
                 b_ax=None, pole=normalize(np.array([(0.3 if s == "L" else -0.3), -0.8, -0.3])), grip=0.2)
    return fd(ps, pm, ["calves"], {"tibialis": 0.2}, floor_y=0.0, az=86, el=12, glow=0.95 + 0.2 * t)


def ex131(rig, t):
    """Deep squat hold: lifter holds bottom deep squat position (`pel.y` ~0.55) with small breathing pulse,
    wide stance soles flat on floor."""
    ps = Pose(rig)
    # t in [0,1] `loop_u` retraces so gentle breathing pulse `0.5 - 0.5*cos(pi*t)`:
    b = 0.5 - 0.5 * math.cos(math.pi * float(t))
    pel = np.array([0.0, lerp_num(0.535, 0.575, b), lerp_num(-0.05, -0.04, b)])
    up_b, fr_b, fh = torso_lean_vecs(32.0, (0.0, 0.0, 1.0))
    base_torso(ps, pel, up_b, fr_b, spine_flex=6.0, neck_flex=12.0, head_flex=4.0)
    C.legs_on_floor(ps, half_stance=0.25, fwd_L=0.0, fwd_R=0.0, cxz=(0.0, 0.0), floor_y=0.0,
                    fh=np.array([0.0, 0.0, 1.0]), knee_out=0.38, toe_out=24.0)
    # Arms relaxed forward between thighs with elbows gently pressing inner knees out (hands clasped low in front):
    hip_m = C.hip_mid(ps)
    gt_mid = np.array([0.0, float(hip_m[1]) + 0.14, float(hip_m[2]) + 0.40])
    for s in ("L", "R"):
        sdir_x = 1.0 if (s == "L") == (ps.pb.pos("thigh.L")[0] > ps.pb.pos("thigh.R")[0]) else -1.0
        gt = gt_mid + np.array([sdir_x * 0.045, 0.0, 0.0])
        C.arm_to(ps, s, gt, pn=-np.array([sdir_x, 0.0, 0.0]) * 0.6 + np.array([0.0, 0.4, 0.0]),
                 hd_hint=np.array([0.0, 0.0, 1.0]), b_ax=None,
                 pole=normalize(np.array([sdir_x * 0.7, -0.3, -0.2])), grip=0.75)
    pm = P.SceneMesh()
    mat_slab(pm, (0.0, 0.0), length=1.4, width=1.25, top_y=0.004)
    return fd(ps, pm, ["adductors", "glutes"], {"quads": 0.3, "calves": 0.25},
              floor_y=0.0, az=38, el=14, glow=0.95)


def ex132(rig, t):
    """Wall slide: lifter's back against fixed wall behind (-Z), arms sliding on wall from W position to Y overhead."""
    pm = P.SceneMesh()
    wall_z = -0.26  # front face of wall at z=-0.26 facing +Z toward lifter's back!
    flat_wall(pm, (0.0, wall_z), width=1.6, height=2.85, thickness=0.12, face_normal=(0.0, 0.0, 1.0))

    ps = Pose(rig)
    # Torso upright with back slightly away from wall (`pel` at z so back skin touches `z_wall`? Place `pel` z = wall_z + 0.19):
    pel = np.array([0.0, 0.935, wall_z + 0.19])
    base_torso(ps, pel, UPW, np.array([0.0, 0.0, 1.0]), spine_flex=0.0, chest_flex=0.0, neck_flex=0.0)
    C.legs_on_floor(ps, half_stance=0.15, fwd_L=0.0, fwd_R=0.0, cxz=(0.0, wall_z + 0.33), floor_y=0.0,
                    fh=np.array([0.0, 0.0, 1.0]), knee_out=0.08, toe_out=6.0)

    sh_m = C.sh_mid(ps)
    # Wrist positions constrained to slide on wall plane (`z = wall_z + 0.07` fixed plane parallel to wall!):
    # t=0 W position (elbows out bent ~90 deg hands beside shoulders); t=1 Y position overhead:
    hl = normalize(ps.pb.pos("thigh.L") - ps.pb.pos("thigh.R"))
    side_l_x = 1.0 if hl[0] > 0 else -1.0
    # Arm wrist path in world (`side sign` matched to arm's own shoulder X so no crossing!):
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sx_s = 1.0 if sh_s[0] >= sh_m[0] else -1.0
        w_W = np.array([float(sh_m[0]) + sx_s * 0.44, float(sh_m[1]) + 0.14, wall_z + 0.07])
        w_Y = np.array([float(sh_m[0]) + sx_s * 0.21, float(sh_m[1]) + 0.44, wall_z + 0.07])
        wt = w_W * (1.0 - float(t)) + w_Y * float(t)
        # Hand pointing up along wall (`hd` toward overhead), palm facing wall (`-Z` direction into wall):
        hd = normalize(np.array([sx_s * lerp_num(0.15, -0.05, t), 1.0, 0.0]))
        pn = np.array([0.0, 0.0, -1.0])  # palm faces wall on -Z!
        ps.arm_ik(s, wrist=wt, hand_dir=hd, palm_dir=pn,
                  elbow_pole=normalize(np.array([sx_s * 1.0, lerp_num(-0.4, -0.1, t), 0.2])), grip=0.15)
    return fd(ps, pm, ["front_delts", "side_delts"], {"pectorals": 0.2, "upper_back": 0.25},
              floor_y=0.0, az=32, el=12, glow=0.95 + 0.15 * t)


def ex133(rig, t):
    """Band shoulder pass-through: wide straight-arm arc rotating symmetrically around lateral axis from in front
    of thighs (`t=0`) overhead to behind hips (`t=1`), with band stretched between hands and clear of head."""
    ps, up, fr, fh = U.stand_f(rig, pel=(0.0, 0.935, 0.0), lean=0.0, fwd=(0.0, 0.0, 1.0),
                               half_stance=0.17, floor_y=0.0, knee_out=0.12)
    phi = lerp_num(5.0, 295.0, float(t))
    Rm = rot_axis(np.array([1.0, 0.0, 0.0]), -phi)  # rotation in sagittal YZ plane: phi=0 down -> 90 forward -> 180 up -> 295 behind hips
    for s in ("L", "R"):
        sh = ps.pb.pos(f"upper_arm.{s}")
        sx_s = 1.0 if sh[0] >= ps.pelvis_pos[0] else -1.0
        # Direction rotated down-vector `(0,-1,0)` -> rotated in YZ -> slight outward lateral splay for wide grip:
        ua_d = normalize((Rm @ np.array([0.0, -1.0, 0.0])) + np.array([sx_s * 0.34, 0.0, 0.0]))
        fa_d = ua_d  # straight arms throughout!
        # `fa_front` perpendicular to `fa_d` via cross with horizontal X axis (`hand_dir` along `fa_d`? Keep `knuckle_axis` lateral along X by choosing fa_front cleanly):
        uaf = normalize(np.cross(np.array([1.0, 0.0, 0.0]), fa_d))
        ps.arm_fk(s, ua_dir=ua_d, ua_front=uaf, fa_dir=fa_d, fa_front=uaf,
                  hand_dir=fa_d, palm_dir=uaf, grip=0.88, u_lean=2.0)

    gL, gR = ps.grip_center("L"), ps.grip_center("R")
    pm = P.SceneMesh()
    # Band curve between hands with smooth outward bow if segment passes near head center (`head` + up*0.05):
    head_c = ps.pb.pos("head") + np.array([0.0, 0.05, 0.0])
    seg = gR - gL
    tt = float(np.clip(np.dot(head_c - gL, seg) / max(float(np.dot(seg, seg)), 1e-6), 0.0, 1.0))
    cp = gL + seg * tt
    av = cp - head_c
    dh = float(np.linalg.norm(av))
    bend = max(0.0, 0.25 - dh)
    pts_band = [gL]
    # Use 5-point smooth curve with mid offset along `av` (or upward) when bending so never crosses skull:
    dir_b = normalize(av) if dh > 1e-4 else normalize(UPW - np.dot(UPW, normalize(seg)) * normalize(seg))
    for s_k in (0.0, 0.25, 0.5, 0.75, 1.0):
        base = gL * (1.0 - s_k) + gR * s_k
        bow = bend * 4.0 * s_k * (1.0 - s_k)
        pts_band.append(base + dir_b * bow)
    pm.tube(pts_band, 0.012, (0.22, 0.72, 0.52), (0.35, 40.0), segs=10)
    for s in ("L", "R"):
        M.add_knuckle_handle(pm, ps.grip_center(s), ps.knuckle_axis(s), half_len=0.045, r=0.012, col=(0.14, 0.15, 0.18))
    # Fit moderate lateral & body; body skin across 5 t's covers overhead reach:
    fit = np.array([[-0.55, 1.35, 0.0], [0.55, 1.35, 0.0]])
    return fd(ps, pm, ["front_delts"], {"pectorals": 0.25, "side_delts": 0.25},
              fit=fit, floor_y=0.0, az=38, el=12, glow=0.9)


def ex134(rig, t):
    """Scapular push-up: straight-arm push-up position with palms & soles fixed on mat at constant spots while
    torso protracts up (`t=1`) and retracts slightly down (`t=0`) (`hm` y small shift, arms stay long)."""
    pm = P.SceneMesh()
    mat_y = _mat(pm, (0.0, -0.25), length=2.6, width=1.05)
    ps = Pose(rig)
    up_b = normalize(np.array([0.0, 0.08, 1.0]))
    fr_b = normalize(np.array([0.0, -1.0, 0.0]) - np.dot(np.array([0.0, -1.0, 0.0]), up_b) * up_b)
    u = float(t)
    # Hip height slightly higher at t=1 (protraction lift) vs t=0 (retraction slightly lower):
    _set_hip_mid(ps, np.array([0.0, mat_y + lerp_num(0.27, 0.30, u), -0.05]), up_b, fr_b, neck_flex=14.0, head_flex=8.0)
    # Legs fixed soles on mat via foot_floor at constant ankle XZ (fixed behind hips -> legs straight!):
    for s in ("L", "R"):
        hs = ps.pb.pos(f"thigh.{s}")
        sx = 1.0 if hs[0] >= 0 else -1.0
        ps.foot_floor(s, ankle_xz=(sx * 0.12, -0.88), toe_dir=np.array([0.0, 0.0, -1.0]), sole_dir=-UPW,
                      floor_y=mat_y, knee_pole=np.array([0.0, 1.0, 0.2]))
    # Hands flat on mat at constant world XZ (`palm_floor` IK straightens arms as shoulders rise):
    for s in ("L", "R"):
        sh_s = ps.pb.pos(f"upper_arm.{s}")
        sx = 1.0 if sh_s[0] >= 0 else -1.0
        ps.palm_floor(s, palm_xz=(sx * 0.21, 0.43), hand_dir=np.array([0.0, 0.0, 1.0]), floor_y=mat_y,
                      elbow_pole=np.array([sx * 0.15, -0.2, -0.95]), grip=0.03)
    return fd(ps, pm, ["upper_back"], {"pectorals": 0.3, "front_delts": 0.2},
              floor_y=0.0, az=72, el=16, glow=1.0 + 0.2 * t)


def ex135(rig, t):
    """Light band shoulder external rotation (same proven FK formula as verified FAM2 `43`):
    elbows tucked by sides, forearms rotate outward from belly; band held in fists."""
    ps, up, fr, fh = U.stand_f(rig, pel=[0.0, 0.935, 0.0], lean=0.0, half_stance=0.16, spine_flex=1.0)
    f_h = C.horiz(fr)
    for s in ("L", "R"):
        out_s = C.out_lat(ps, s)
        ua_dir = normalize(-UPW + out_s * 0.12 - f_h * 0.02)
        fa_dir = normalize(out_s * lerp_num(-0.24, 0.95, t) + f_h * lerp_num(0.97, 0.31, t))
        fa_front = normalize(UPW - np.dot(UPW, fa_dir) * fa_dir)
        ps.arm_fk(s, ua_dir=ua_dir, ua_front=normalize(f_h - np.dot(f_h, ua_dir) * ua_dir),
                  fa_dir=fa_dir, fa_front=fa_front, hand_dir=fa_dir, palm_dir=fa_front, grip=0.8, u_lean=2.0)
    gcL, gcR = ps.grip_center("L"), ps.grip_center("R")
    pm = P.SceneMesh()
    # Draw light band loop connecting the two hands with gentle sag/stretch around fists (`C.band_tube` between hands and fixed anchor or direct loop):
    # Draw closed band loop around/behind wrists and hands: band loop goes from gL behind waist? Hands hold band loop in fists: draw two straight segments connecting `gL` & `gR` through slightly forward point so band loop sits in front of belly without touching chest:
    mid_fwd = 0.5 * (gcL + gcR) + f_h * 0.06
    C.band_tube(pm, gcL, gcR, col=P.COL_BAND, r=0.011, via_pt=mid_fwd)
    for s in ("L", "R"):
        M.add_knuckle_handle(pm, ps.grip_center(s), ps.knuckle_axis(s), half_len=0.05, r=0.011)
    fit = np.array([gcL, gcR])
    return fd(ps, pm, ["rear_delts"], {"upper_back": 0.35, "side_delts": 0.25},
              fit=fit, floor_y=0.0, az=42, el=14, glow=0.95 + 0.25 * t)


FAM4 = {
    97: ex97, 98: ex98, 99: ex99, 100: ex100, 101: ex101, 102: ex102, 103: ex103, 104: ex104,
    105: ex105, 106: ex106, 107: ex107, 108: ex108, 109: ex109, 110: ex110, 111: ex111, 112: ex112,
    113: ex113, 114: ex114, 115: ex115, 116: ex116, 117: ex117, 118: ex118, 119: ex119, 120: ex120,
    121: ex121, 122: ex122, 123: ex123, 124: ex124, 125: ex125, 126: ex126, 127: ex127, 128: ex128,
    129: ex129, 130: ex130, 131: ex131, 132: ex132, 133: ex133, 134: ex134, 135: ex135,
}
