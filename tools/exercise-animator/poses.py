"""
High-level biomechanical pose builder for KineticLink exercise animations.
Supports body-frame trunk orientation, 2-bone leg/arm IK, anatomical FK angles,
and 3-segment finger flexion (fist closure around bars/dumbbells).
"""
from __future__ import annotations

import numpy as np
from engine import Rig, PoseBuilder, make_basis, axis_angle_rot, solve_ik2, normalize


def rot_axis(axis, deg):
    return axis_angle_rot(normalize(axis), float(np.deg2rad(deg)))


def lerp(a, b, t):
    return np.asarray(a, dtype=np.float64) * (1.0 - t) + np.asarray(b, dtype=np.float64) * t


def smooth(t: float) -> float:
    t = float(np.clip(t, 0.0, 1.0))
    return t * t * (3.0 - 2.0 * t)


class Pose:
    GRIP_DU = -0.014
    GRIP_DP = 0.034

    def bar_knuckle_ref(self, side) -> np.ndarray:
        r = self.rig
        pb = self.pb
        mi_h = r.midx[f"hand.{side}"]
        # Knuckle pivot as transformed by hand master Mskin (consistent with finger skin root):
        Mh = pb.Mskin[mi_h]
        rp = np.asarray(r.P_rest[r.midx[f"fingers.{side}"]], dtype=np.float64)
        return Mh[:3, :3] @ rp + Mh[:3, 3]

    def __init__(self, rig: Rig):
        self.rig = rig
        self.pb = PoseBuilder(rig)
        self.L_dir = np.array([1.0, 0.0, 0.0])  # character anatomical left in world
        self.up_dir = np.array([0.0, 1.0, 0.0])
        self.front_dir = np.array([0.0, 0.0, 1.0])
        self.pelvis_pos = rig.P_rest[rig.midx["hips"]].copy()

        # Precompute foot sole contact anchor in rest coordinates (midpoint of lowest sole verts).
        mat = rig.mat_id
        f = rig.faces
        pr = rig.pos_rest
        piv = rig.P_rest
        self.foot_off_rest = {}
        self.ball_off_rest = {}
        self.sole_bot_verts = {}
        self.sole_bot_rest = {}
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            sole_vs = np.unique(f[mat == 3])
            sole_vs = sole_vs[(pr[sole_vs, 0] * sgn) > 0]
            if len(sole_vs) < 4:
                sole_vs = np.unique(f[mat == 2])
                sole_vs = sole_vs[(pr[sole_vs, 0] * sgn) > 0]
            p = pr[sole_vs]
            ymin = p[:, 1].min()
            bot = p[p[:, 1] < ymin + 0.007]
            # Weight slightly toward ball/mid-foot rather than heel tip:
            c = bot.mean(axis=0)
            c[1] = ymin
            self.foot_off_rest[s] = c - piv[rig.midx[f"foot.{s}"]]
            ball_lm = np.asarray(rig.lm[f"ball_{s}"], dtype=np.float64)
            bc = np.array([ball_lm[0], ymin, ball_lm[2]])
            self.ball_off_rest[s] = bc - piv[rig.midx[f"foot.{s}"]]
            # All sole verts near bottom plane for exact floor placement:
            self.sole_bot_verts[s] = sole_vs[p[:, 1] < ymin + 0.012]
            self.sole_bot_rest[s] = pr[self.sole_bot_verts[s]].copy()

        # Grip offset relative to hand pivot in REST world coords.
        self.palm_off_rest = {}
        self.palm_bot_verts = {}
        self.palm_bot_rest = {}
        self.grip_off_rest = {}
        self.hand_rest_frame = {}
        for s, sgn in (("L", 1.0), ("R", -1.0)):
            m_h = rig.midx[f"hand.{s}"]
            w = piv[m_h]
            kn = piv[rig.midx[f"fingers.{s}"]]
            pn = np.array(rig.palm_normal_rest[0 if s == "L" else 1], dtype=np.float64)
            pn = normalize(pn)
            # Finger direction from hand basis Z? Use finger prox dir from basis of fingers.L:
            u_f = rig.B0[rig.midx[f"fingers.{s}"]][:, 1].copy()
            u_f = normalize(u_f)
            # Orthogonalize palm normal to u_f for clean frame:
            pn_o = normalize(pn - np.dot(pn, u_f) * u_f)
            gp = kn + u_f * 0.003 + pn_o * 0.020
            self.grip_off_rest[s] = gp - w
            # True metacarpal palm pad (exclude thumb group and finger groups so thumb doesn't skew offset):
            def group_w(gname):
                mi_g = rig.midx[gname]
                return sum(np.where(rig.skin_idx[:, k] == mi_g, rig.skin_w[:, k], 0.0) for k in range(rig.skin_idx.shape[1]))
            w_hand = group_w(f"hand.{s}")
            w_th = group_w(f"thumb.{s}") if f"thumb.{s}" in rig.midx else np.zeros(len(pr))
            w_fg = (group_w(f"fingers.{s}") + group_w(f"fingers_mid.{s}") + group_w(f"fingers_tip.{s}"))
            u_hu = normalize(kn - w)
            lat_ax = normalize(np.cross(u_hu, pn_o))
            rel_w = pr - w
            t_uh = rel_w @ u_hu
            t_lat = np.abs(rel_w @ lat_ax)
            pad_mask = (w_hand > 0.35) & (w_th < 0.25) & (w_fg < 0.30) & (t_uh >= 0.025) & (t_uh <= 0.095) & (t_lat < 0.042)
            if pad_mask.sum() < 15:
                pad_mask = (pr[:, 0] * sgn > 0.49) & (pr[:, 0] * sgn < 0.53)
            p_idx = np.where(pad_mask)[0]
            p_pts = pr[p_idx]
            proj_pn = (p_pts - w) @ pn_o
            cut = np.percentile(proj_pn, 75)
            bot_idx = p_idx[proj_pn >= cut]
            self.palm_bot_verts[s] = bot_idx
            self.palm_bot_rest[s] = pr[bot_idx]
            pc_rest = pr[bot_idx].mean(axis=0)
            self.palm_off_rest[s] = pc_rest - w
            self.hand_rest_frame[s] = (w, kn, u_f, pn_o)

        # Initialize everything to neutral standing (rest positions) to be safe.
        pb = self.pb
        for mi in range(len(rig.mnames)):
            p = int(rig.parents[mi])
            pb.Jt[mi] = piv[mi] if p < 0 else pb.Jt[p] + (piv[mi] - piv[p])
            pb.Rw[mi] = np.eye(3)
            pb._finish(mi)

    # ------------------------------------------------------------------
    # Torso
    # ------------------------------------------------------------------
    def torso(self, pelvis, up, front, spine_flex=0.0, chest_flex=0.0, pelvis_tilt=0.0,
              twist=0.0, side_bend=0.0, neck_flex=0.0, head_flex=0.0, head_turn=0.0):
        """
        pelvis: world position of hips master pivot.
        up: body longitudinal vector hips -> shoulders (world).
        front: anterior chest direction (world, will be orthogonalized).
        spine_flex: forward trunk flexion (deg, + bends trunk toward chest/front).
        twist: rotation of chest around spine (deg, + turns chest toward character's left).
        side_bend: lateral bend of upper trunk around front axis (deg).
        neck_flex / head_flex: chin tuck (+) vs looking up (-).
        """
        pb = self.pb
        r = self.rig
        up0 = normalize(up)
        fr0 = normalize(np.asarray(front, dtype=np.float64) - np.dot(front, up0) * up0)
        lat0 = normalize(np.cross(up0, fr0))  # character's anatomical LEFT direction

        self.pelvis_pos = np.asarray(pelvis, dtype=np.float64).copy()
        self.up_dir = up0
        self.front_dir = fr0
        self.L_dir = lat0

        # Pelvis orientation (hips basis Y along u0_hips = hips->spine, Z near front).
        R_pelv = rot_axis(lat0, pelvis_tilt)
        hips_u = R_pelv @ up0
        hips_f = R_pelv @ fr0
        pb.set_root(self.pelvis_pos, hips_u, hips_f)
        pb.orient("hips", hips_u, hips_f)

        # Spine & chest cumulative flexion + lateral bend.
        # side_bend rotates up toward lateral (+side_bend bends trunk to character's left):
        R_latbend = rot_axis(fr0, -side_bend)  # verify sign: rot about +Z by -a moves +Y toward +X (left).
        sp_flex1 = pelvis_tilt + spine_flex * 0.45
        R_sp = R_latbend @ rot_axis(lat0, sp_flex1)
        sp_u = R_sp @ up0
        sp_f = R_sp @ fr0
        pb.orient("spine", sp_u, sp_f)

        ch_flex2 = pelvis_tilt + spine_flex + chest_flex
        R_ch = R_latbend @ rot_axis(lat0, ch_flex2)
        ch_u = R_ch @ up0
        ch_f = R_ch @ fr0
        # Twist around chest up axis:
        Rt = rot_axis(ch_u, twist)
        ch_f_tw = Rt @ ch_f
        pb.orient("chest", ch_u, ch_f_tw)

        # Neck & head follow chest orientation with neck_flex / head_flex.
        nk_u = axis_angle_rot(ch_u, 0.0) @ ch_u
        # Use chest flexion axis (lateral axis of chest after twist):
        lat_ch = normalize(np.cross(ch_u, ch_f_tw))
        nk_u = rot_axis(lat_ch, neck_flex) @ ch_u
        nk_f = rot_axis(lat_ch, neck_flex) @ ch_f_tw
        pb.orient("neck", nk_u, nk_f)

        hd_u = rot_axis(lat_ch, neck_flex + head_flex) @ ch_u
        hd_f = rot_axis(lat_ch, neck_flex + head_flex) @ ch_f_tw
        if abs(head_turn) > 1e-6:
            Rt_h = rot_axis(hd_u, head_turn)
            hd_f = Rt_h @ hd_f
        pb.orient("head", hd_u, hd_f)
        return self

    def torso_to_shoulders(self, sh_mid, up, front, **kw):
        """Places torso so midpoint of L/R shoulder joints lands at world `sh_mid`."""
        tmp = np.array([0.0, 1.0, 0.0])
        self.torso(tmp, up, front, **kw)
        shL = self.pb.pos("upper_arm.L")
        shR = self.pb.pos("upper_arm.R")
        cur_mid = 0.5 * (shL + shR)
        pel_exact = np.asarray(sh_mid, dtype=np.float64) + (tmp - cur_mid)
        self.torso(pel_exact, up, front, **kw)
        return self

    # ------------------------------------------------------------------
    # Legs
    # ------------------------------------------------------------------
    def leg_ik(self, side, ankle=None, sole_pt=None, ball_pt=None, toe_dir=None, sole_dir=None,
               knee_pole=None, shin_front=None):
        r = self.rig
        pb = self.pb
        sgn = 1.0 if side == "L" else -1.0
        if toe_dir is None:
            # Default horizontal projection of front_dir:
            fh = self.front_dir - np.dot(self.front_dir, np.array([0, 1, 0])) * np.array([0, 1, 0])
            toe_dir = normalize(fh) if np.linalg.norm(fh) > 1e-4 else np.array([0.0, 0.0, 1.0])
        else:
            toe_dir = normalize(toe_dir)
        if sole_dir is None:
            # Default down or negative body front (when lying): choose perpendicular to toe_dir close to -Y.
            cand = np.array([0.0, -1.0, 0.0])
            if abs(np.dot(cand, toe_dir)) > 0.95:
                cand = -self.front_dir
            sole_dir = normalize(cand - np.dot(cand, toe_dir) * toe_dir)
        else:
            sole_dir = normalize(np.asarray(sole_dir, dtype=np.float64) - np.dot(sole_dir, toe_dir) * toe_dir)

        B_foot = make_basis(toe_dir, sole_dir)
        Rw_foot = B_foot @ r.B0[r.midx[f"foot.{side}"]].T

        if sole_pt is not None:
            ank_target = np.asarray(sole_pt, dtype=np.float64) - Rw_foot @ self.foot_off_rest[side]
        elif ball_pt is not None:
            ank_target = np.asarray(ball_pt, dtype=np.float64) - Rw_foot @ self.ball_off_rest[side]
        elif ankle is not None:
            ank_target = np.asarray(ankle, dtype=np.float64)
        else:
            raise ValueError("leg_ik requires ankle or sole_pt")

        if knee_pole is None:
            # Default knee direction = front of body (projected perpendicular to hip->ankle line happens in IK):
            knee_pole = self.front_dir
        knee_pole = np.asarray(knee_pole, dtype=np.float64)
        sf = shin_front if shin_front is not None else toe_dir
        pb.ik_leg(side, ank_target, knee_pole, toe_dir, sole_dir, knee_front=toe_dir, shin_front=sf)
        return self

    def leg_fk(self, side, hip_flex=0.0, hip_abd=0.0, hip_rot=0.0, knee_flex=0.0,
               toe_dir=None, sole_dir=None):
        """
        Anatomical FK in pelvis frame: hip_flex (+ lifts thigh forward relative to pelvis),
        hip_abd (+ moves leg outward away from body midline), knee_flex (+ bends knee, heel toward glute).
        """
        pb = self.pb
        # Pelvis basis from current Rw of hips:
        mih = self.rig.midx["hips"]
        B0h = self.rig.B0[mih]
        Rh = pb.Rw[mih]
        Bh = Rh @ B0h  # columns [X, Y, Z] in current hips frame relative to rest
        # Use self.up_dir / front_dir / L_dir for clean predictable axes:
        up = self.up_dir
        fr = self.front_dir
        lat = self.L_dir  # +X side of body (left leg side)
        sgn = 1.0 if side == "L" else -1.0

        d0 = -up  # hanging thigh direction
        # Abduction: rotate d0 around fr by +hip_abd moves -Y toward +X (cross(Z, -Y) = +X)!
        # So angle = hip_abd * sgn moves toward sgn*lat (outward for both L and R).
        R_abd = rot_axis(fr, hip_abd * sgn)
        th_dir = R_abd @ d0
        th_ant = R_abd @ fr  # patella / anterior direction

        # Hip flexion: negative angle around lat moves hanging -up toward fr.
        R_hf = rot_axis(lat, -hip_flex)
        th_dir = R_hf @ th_dir
        th_ant = R_hf @ th_ant

        if abs(hip_rot) > 1e-6:
            R_hr = rot_axis(th_dir, hip_rot * sgn)
            th_ant = R_hr @ th_ant

        # Knee flexion: positive knee_flex bends shin toward back of thigh (away from th_ant).
        # Rotate th_dir around lat by +knee_flex: check at standing (th_dir=-Y, lat=+X) +90 around +X -> -Z (back)! Correct.
        R_kf = rot_axis(lat, knee_flex)
        sh_dir = R_kf @ th_dir
        sh_ant = R_kf @ th_ant

        pb.orient(f"thigh.{side}", th_dir, th_ant)
        pb.orient(f"shin.{side}", sh_dir, sh_ant)
        if toe_dir is None:
            # Foot continues at ~90 deg to shin pointing along sh_ant:
            td = normalize(sh_ant)
            sd = normalize(-sh_dir)  # sole faces toward direction shin points (down foot)? At standing sh_dir=(0,-1,0) -> -sh_dir = (0,1,0) UP! Wrong.
            # For standing shin pointing down (-Y), sole faces DOWN (-Y) = along sh_dir; toes point along th_ant (+Z).
            # Better default: toe_dir along sh_ant (anterior direction), sole_dir along sh_dir projected.
            toe_dir = normalize(sh_ant - np.dot(sh_ant, sh_dir) * sh_dir)
            if np.linalg.norm(toe_dir) < 1e-3:
                toe_dir = np.array([0.0, 0.0, 1.0])
            sd = normalize(sh_dir - np.dot(sh_dir, toe_dir) * toe_dir)
        else:
            toe_dir = normalize(toe_dir)
            if sole_dir is None:
                cand = -up
                sole_dir = normalize(cand - np.dot(cand, toe_dir) * toe_dir)
            else:
                sole_dir = normalize(np.asarray(sole_dir) - np.dot(sole_dir, toe_dir) * toe_dir)
        if sole_dir is None:
            cand = -up
            sole_dir = normalize(cand - np.dot(cand, toe_dir) * toe_dir)
        pb.orient(f"foot.{side}", toe_dir, sole_dir)
        return self

    def foot_floor(self, side, ankle_xz, toe_dir=None, sole_dir=None, floor_y=0.0, knee_pole=None, start_height=0.10):
        """Places foot so its shoe bottom ring sits flush on floor_y while ankle stays above ankle_xz=(x,z)."""
        ax, az = float(ankle_xz[0]), float(ankle_xz[1])
        ank = np.array([ax, float(floor_y) + start_height, az])
        # Fast iterative floor alignment using foot master matrix on sole bottom points (exact FK transform):
        m_ft = self.rig.midx[f"foot.{side}"]
        b_rest = self.sole_bot_rest[side]
        for _ in range(4):
            self.leg_ik(side, ankle=ank, toe_dir=toe_dir, sole_dir=sole_dir, knee_pole=knee_pole)
            M = self.pb.Mskin[m_ft]
            pts_y = (b_rest @ M[:3, :3].T + M[:3, 3])[:, 1]
            min_y = float(pts_y.min())
            ank = ank + np.array([0.0, float(floor_y) - min_y, 0.0])
        self.leg_ik(side, ankle=ank, toe_dir=toe_dir, sole_dir=sole_dir, knee_pole=knee_pole)
        return self

    def sole_pos(self, side) -> np.ndarray:
        return self.pb.point_on(f"foot.{side}", self.rig.P_rest[self.rig.midx[f"foot.{side}"]] + self.foot_off_rest[side])

    def ankle_pos(self, side) -> np.ndarray:
        return self.pb.pos(f"foot.{side}")

    # ------------------------------------------------------------------
    # Arms & Hands
    # ------------------------------------------------------------------
    def hand(self, side, hand_dir, palm_dir, grip=0.0, u_lean=0.0):
        """
        Orient hand + 3-segment fingers curling toward palm_dir.
        hand_dir: direction wrist -> knuckles (along back of hand).
        palm_dir: direction the palm faces (palmar normal).
        grip: 0 = open relaxed hand, 1 = closed tight fist wrapping a bar.
        """
        r = self.rig
        pb = self.pb
        si = 0 if side == "L" else 1
        # Hand segment: B0 Y = hand Y (wrist -> knuckles), B0 Z = palm normal.
        u_hand = normalize(hand_dir)
        pn = normalize(np.asarray(palm_dir, dtype=np.float64) - np.dot(palm_dir, u_hand) * u_hand)
        pb.orient(f"hand.{side}", u_hand, pn)
        Rw_hand = pb.Rw[r.midx[f"hand.{side}"]]
        R_base_hand = Rw_hand  # maps rest world vectors of hand to posed

        # Finger chain: exact 3-segment FK from posed knuckle position using each master's own B0 & explicit pivots.
        m_h = r.midx[f"hand.{side}"]
        Rw_h = pb.Rw[m_h]
        Jt_h = pb.Jt[m_h]
        w_rest = r.P_rest[m_h]
        mf, mm, mt = (r.midx[f"fingers.{side}"], r.midx[f"fingers_mid.{side}"], r.midx[f"fingers_tip.{side}"])
        mth = r.midx[f"thumb.{side}"]
        L1 = float(np.linalg.norm(np.asarray(r.P_rest[mm] - r.P_rest[mf], dtype=np.float64)))
        L2 = float(np.linalg.norm(np.asarray(r.P_rest[mt] - r.P_rest[mm], dtype=np.float64)))
        L3 = 0.80 * L2
        K_p = Jt_h + Rw_h @ (np.asarray(r.P_rest[mf] - w_rest, dtype=np.float64))
        ax_flex = normalize(np.cross(u_hand, pn))

        def u_rot(ang_rad):
            return normalize(axis_angle_rot(ax_flex, ang_rad) @ u_hand)

        def z_rot(ang_rad):
            return normalize(axis_angle_rot(ax_flex, ang_rad) @ pn)

        a1 = grip * 0.86 + 0.06 * (1.0 - grip)            # MCP flexion ~49 deg at grip=1
        a2_tot = grip * 2.20 + 0.22 * (1.0 - grip)        # total middle seg angle from u_hand ~126 deg
        a3_tot = grip * 3.05 + 0.34 * (1.0 - grip)        # total distal seg angle from u_hand ~175 deg

        d1, z1 = u_rot(a1), z_rot(a1)
        pb.orient(f"fingers.{side}", d1, z1, target_pos=K_p)
        P1_p = K_p + d1 * L1

        d2, z2 = u_rot(a2_tot), z_rot(a2_tot)
        pb.orient(f"fingers_mid.{side}", d2, z2, target_pos=P1_p)
        P2_p = P1_p + d2 * L2

        d3, z3 = u_rot(a3_tot), z_rot(a3_tot)
        pb.orient(f"fingers_tip.{side}", d3, z3, target_pos=P2_p)

        # Thumb lies along u_hand angled inward toward fingers, gently flexing across palmar side to hug bar/index side:
        th_b0y = normalize(np.asarray(r.B0[mth][:, 1], dtype=np.float64))
        th_th0 = normalize(Rw_h @ th_b0y)
        th_lean = normalize(u_hand * 0.78 + pn * 0.42 - ax_flex * (0.45 if side == "L" else -0.45))
        th_dir = normalize((1.0 - 0.75 * grip) * th_th0 + (0.75 * grip) * th_lean)
        # Make th_dir perpendicular-ish blend keep `front_dir` = pn so thumb pad faces palm/bar:
        th_front = normalize(pn - np.dot(pn, th_dir) * th_dir) if np.linalg.norm(pn - np.dot(pn, th_dir) * th_dir) > 1e-3 else pn
        th_piv = Jt_h + Rw_h @ (np.asarray(r.P_rest[mth] - w_rest, dtype=np.float64))
        pb.orient(f"thumb.{side}", th_dir, th_front, target_pos=th_piv)
        self._last_palm_dir = pn
        self._last_u_hand = u_hand
        return self

    def grip_point(self, side) -> np.ndarray:
        pb = self.pb
        r = self.rig
        mi = r.midx[f"hand.{side}"]
        # Compute grip point inside fist from current knuckle position & posed hand palm normal when gripping:
        # We store offset in hand's REST basis coordinates so it maps via Rw[hand] cleanly:
        return self.grip_center(side)

    def grip_center(self, side) -> np.ndarray:
        """World point of the handle tunnel inside the curled fingers, derived from posed finger chain."""
        r = self.rig
        pb = self.pb
        mi_h = r.midx[f"hand.{side}"]
        Rwh = pb.Rw[mi_h]
        uh = normalize(Rwh @ r.B0[mi_h][:, 1])
        pn = normalize(Rwh @ r.B0[mi_h][:, 2])
        kn = self.bar_knuckle_ref(side)
        # Inner pocket relative to knuckle joint: slightly wrist-side (du) and on palmar side (dp along palm normal):
        du, dp = self.GRIP_DU, self.GRIP_DP
        return kn + uh * du + pn * dp

    def grip_axis_point(self, side) -> np.ndarray:
        return self.grip_center(side)

    def arm_fk(self, side, ua_dir, ua_front=None, fa_dir=None, fa_front=None,
               hand_dir=None, palm_dir=None, grip=0.0, u_lean=8.0):
        """
        Forward kinematics arm from shoulder (current FK shoulder pos).
        ua_dir: upper arm direction (shoulder -> elbow).
        ua_front: anterior (biceps) direction of humerus.
        fa_dir: forearm direction (elbow -> wrist). If None, continues ua_dir.
        palm_dir: direction palm faces on hand/fingers.
        """
        pb = self.pb
        r = self.rig
        ua_dir = normalize(ua_dir)
        if ua_front is None:
            ua_front = self.front_dir
        pb.orient(f"upper_arm.{side}", ua_dir, ua_front)

        # Biceps direction of posed upper arm = its basis Z (B1 Z = ua_front orthogonalized to ua_dir):
        mi_u = r.midx[f"upper_arm.{side}"]
        ub_z = pb.Rw[mi_u] @ r.B0[mi_u][:, 2]
        if fa_dir is None:
            fa_dir = ua_dir
        fa_dir = normalize(fa_dir)
        if fa_front is None:
            fa_front = ub_z
        pb.orient(f"forearm.{side}", fa_dir, fa_front)
        mi_f = r.midx[f"forearm.{side}"]
        fb_z = pb.Rw[mi_f] @ r.B0[mi_f][:, 2]

        if hand_dir is None:
            hand_dir = fa_dir
        hand_dir = normalize(hand_dir)
        if palm_dir is None:
            # Default palm faces along forearm front hint:
            palm_dir = fa_front
        self.hand(side, hand_dir, palm_dir, grip=grip, u_lean=u_lean)
        return self

    def arm_ik(self, side, wrist=None, grip_target=None, palm_pt=None, hand_dir=None, palm_dir=None,
               elbow_pole=None, grip=0.0, u_lean=6.0):
        """
        2-bone IK placing wrist or the grip tunnel point at target.
        """
        r = self.rig
        pb = self.pb
        # Compute shoulder position first via parent chain so elbow_pole default relative to body is accurate:
        miu = r.midx[f"upper_arm.{side}"]
        pb.Jt[miu] = pb._j_from_parent(miu)
        S = pb.Jt[miu].copy()

        if hand_dir is None:
            hand_dir = self.up_dir
        hand_dir = normalize(hand_dir)
        if palm_dir is None:
            palm_dir = -self.front_dir
        u_h = hand_dir
        pn = normalize(np.asarray(palm_dir, dtype=np.float64) - np.dot(palm_dir, u_h) * u_h)

        if palm_pt is not None:
            Rw_h = make_basis(u_h, pn) @ r.B0[r.midx[f"hand.{side}"]].T
            wrist_target = np.asarray(palm_pt, dtype=np.float64) - Rw_h @ self.palm_off_rest[side]
        elif grip_target is not None:
            # Two-pass placement so measured grip_center() (inner pocket of posed finger chain) hits grip_target exactly:
            gt_req = np.asarray(grip_target, dtype=np.float64)
            Rwh0 = make_basis(u_h, pn) @ r.B0[r.midx[f"hand.{side}"]].T
            # Estimate wrist offset in local basis (1.08 along u_h to knuckle plus du, plus dp along pn):
            off_est = (0.1079 + self.GRIP_DU) * u_h + self.GRIP_DP * pn
            wrist_target = gt_req - off_est
        else:
            wrist_target = np.asarray(wrist, dtype=np.float64)

        if elbow_pole is None:
            # Elbow goes behind upper arm away from biceps: default elbow pole toward -front_dir + slightly down/lateral:
            sgn = 1.0 if side == "L" else -1.0
            elbow_pole = -self.front_dir + 0.25 * sgn * self.L_dir - 0.2 * self.up_dir
        elbow_pole = np.asarray(elbow_pole, dtype=np.float64)

        # Pole for solve_ik2 is direction from shoulder-wrist chord toward ELBOW.
        # Our hand orientation uses palm normal; forearm 'front' hint = pb basis Z of forearm B0:
        # In ik_arm (engine.py) we called self.orient(fa, W-E, ff) where ff defaults to biceps_front.
        # Use biceps_front = -palm normal? Keep forearm rotated smoothly toward palm_dir:
        pb.ik_arm(side, wrist_target, elbow_pole, u_h, pn,
                  biceps_front=pn, forearm_front=pn, curl_angle=grip * 1.08)
        # Override finger groups with our 3-segment curl aligned to actual posed hand basis:
        Rwh = pb.Rw[r.midx[f"hand.{side}"]]
        hd_pose = Rwh @ r.B0[r.midx[f"hand.{side}"]][:, 1]
        pn_pose = Rwh @ r.B0[r.midx[f"hand.{side}"]][:, 2]
        self.hand(side, hd_pose, pn_pose, grip=grip, u_lean=u_lean)
        if grip_target is not None:
            # Refine wrist target by measured error so grip_center() lands on gt (hand orientation u_h, pn fixed):
            gc_now = self.grip_center(side)
            wr_now = pb.pos(f"hand.{side}")
            wrist_target2 = wrist_target + (np.asarray(grip_target, dtype=np.float64) - gc_now)
            pb.ik_arm(side, wrist_target2, elbow_pole, u_h, pn,
                      biceps_front=pn, forearm_front=pn, curl_angle=grip * 1.08)
            Rwh2 = pb.Rw[r.midx[f"hand.{side}"]]
            hd2 = normalize(Rwh2 @ r.B0[r.midx[f"hand.{side}"]][:, 1])
            pn2 = normalize(Rwh2 @ r.B0[r.midx[f"hand.{side}"]][:, 2])
            self.hand(side, hd2, pn2, grip=grip, u_lean=u_lean)
        return self

    def arm_angles(self, side, shoulder_flex=0.0, shoulder_abd=0.0, shoulder_rot=0.0,
                   elbow_flex=20.0, hand_dir=None, palm_dir=None, grip=0.0, wrist_ext=0.0):
        """
        Anatomical FK arm angles in body frame (self.up_dir, self.front_dir, self.L_dir).
        shoulder_flex (+): lifts humerus forward toward chest front (180 = overhead).
        shoulder_abd (+): lifts humerus out to the side away from body midline (90 = side horizontal).
        shoulder_rot: internal/external rotation hint around humerus.
        elbow_flex (+): bends elbow flexing forearm toward humerus front (0 = straight down along humerus).
        hand_dir: direction wrist->knuckles (defaults along forearm rotated slightly by wrist_ext toward palm).
        palm_dir: direction the palm faces (defaults to rotated ua_front so palm faces naturally with curl).
        """
        up = self.up_dir
        fr = self.front_dir
        lat = self.L_dir
        sgn = 1.0 if side == "L" else -1.0

        # Hanging humerus direction:
        d0 = -up
        R_abd = rot_axis(fr, shoulder_abd * sgn)   # abducts outward to side
        R_flex = rot_axis(lat, -shoulder_flex)     # flexes forward
        R_sh = R_flex @ R_abd

        ua_dir = normalize(R_sh @ d0)
        ua_front = R_sh @ fr  # anterior humerus / biceps direction

        # Apply shoulder internal/external rotation around humerus (positive rotates front toward side*L):
        # Check standing (ua_dir=-Y, ua_front=+Z, lat=+X): rotating ua_front around ua_dir by -rot moves it toward lat?
        # cross(ua_dir=-Y, ua_front=+Z) = cross(-Y, Z) = -X (lateral inward for L? For L lateral is +X, -X is medial!).
        # Keep rotation straightforward around shoulder_rot along ua_dir:
        if abs(shoulder_rot) > 1e-6:
            R_sr = rot_axis(ua_dir, shoulder_rot * sgn)
            ua_front = R_sr @ ua_front

        ua_front_o = ua_front - np.dot(ua_front, ua_dir) * ua_dir
        if np.linalg.norm(ua_front_o) < 1e-4:
            ua_front_o = fr - np.dot(fr, ua_dir) * ua_dir
        ua_front = normalize(ua_front_o)

        ax_el = normalize(np.cross(ua_dir, ua_front))
        fa_dir = normalize(axis_angle_rot(ax_el, np.deg2rad(elbow_flex)) @ ua_dir)
        fa_front = normalize(axis_angle_rot(ax_el, np.deg2rad(elbow_flex)) @ ua_front)

        if palm_dir is None:
            # Default palm faces inward toward body midline-up along humerus (natural for supinated curls palm_dir toward biceps):
            palm_dir = fa_front
        if hand_dir is None:
            if abs(wrist_ext) > 1e-6:
                ax_w = normalize(np.cross(fa_dir, fa_front))
                hand_dir = axis_angle_rot(ax_w, np.deg2rad(wrist_ext)) @ fa_dir
            else:
                hand_dir = fa_dir
        self.arm_fk(side, ua_dir, ua_front, fa_dir, fa_front, hand_dir=hand_dir, palm_dir=palm_dir, grip=grip, u_lean=4.0)
        return self

    def knuckle_axis(self, side) -> np.ndarray:
        """World axis along the curled fingers' handle tunnel (barbell/dumbbell handle direction)."""
        pb = self.pb
        r = self.rig
        mi = r.midx[f"hand.{side}"]
        Rw = pb.Rw[mi]
        hd = normalize(Rw @ r.B0[mi][:, 1])
        pn = normalize(Rw @ r.B0[mi][:, 2])
        # Bar axis along knuckles = cross(finger_axis, palm_normal)? Check standing fist palm down: fingers +Z, palm -Y -> cross(Z,-Y) = +X!
        ax = normalize(np.cross(hd, pn))
        return ax

    def grip_dirs_for_bar(self, bar_axis, palm_normal, hand_hint):
        """
        Returns (hand_dir, palm_dir) such that hand wraps a bar running along `bar_axis`:
        both hand_dir and palm_dir are orthogonal to bar_axis (fingers curl around bar cross-section),
        palm_dir is aligned with `palm_normal` (palmar side facing bar), and hand_dir's sign is chosen
        along `hand_hint` (e.g., desired direction from wrist toward knuckles / forearm continuation).
        """
        b = normalize(bar_axis)
        pn = normalize(np.asarray(palm_normal, dtype=np.float64) - np.dot(palm_normal, b) * b)
        uh = normalize(np.cross(b, pn))
        hh = np.asarray(hand_hint, dtype=np.float64)
        hh_o = hh - np.dot(hh, b) * b - np.dot(hh, pn) * pn
        if np.dot(uh, hh_o) < 0:
            uh = -uh
        return uh, pn

    def palm_floor(self, side, palm_xz, hand_dir=None, elbow_pole=None, floor_y=0.0, grip=0.05, spread_lat=None):
        """Places flat palm of `side` on floor at floor_y around palm_xz=(x,z) with palm facing straight down."""
        px, pz = float(palm_xz[0]), float(palm_xz[1])
        if hand_dir is None:
            fh = self.front_dir - np.dot(self.front_dir, np.array([0.0, 1.0, 0.0])) * np.array([0.0, 1.0, 0.0])
            hand_dir = normalize(fh) if np.linalg.norm(fh) > 1e-3 else np.array([0.0, 0.0, 1.0])
        hand_dir = normalize(np.asarray(hand_dir, dtype=np.float64) - np.dot(hand_dir, [0, 1, 0]) * np.array([0, 1, 0]))
        pd = np.array([0.0, -1.0, 0.0])
        if elbow_pole is None:
            sgn = 1.0 if side == "L" else -1.0
            elbow_pole = np.array([sgn * 0.55, 0.2, -0.4])
        ty = float(floor_y)
        m_sk = self.rig.midx[f"hand.{side}"]
        pbr = self.palm_bot_rest[side]
        for _ in range(4):
            self.arm_ik(side, palm_pt=np.array([px, ty, pz]), hand_dir=hand_dir, palm_dir=pd,
                        elbow_pole=np.asarray(elbow_pole, dtype=np.float64), grip=grip, u_lean=2.0)
            M = self.pb.Mskin[m_sk]
            pts_y = (pbr @ M[:3, :3].T + M[:3, 3])[:, 1]
            min_y = float(pts_y.min())
            ty += (float(floor_y) - min_y)
        self.arm_ik(side, palm_pt=np.array([px, ty, pz]), hand_dir=hand_dir, palm_dir=pd,
                    elbow_pole=np.asarray(elbow_pole, dtype=np.float64), grip=grip, u_lean=2.0)
        return self

    def relax_arms(self, grip=0.0):
        """Fallback simple relaxed arms down along body (useful to initialize unset groups cleanly)."""
        for s in ("L", "R"):
            sgn = 1.0 if s == "L" else -1.0
            d = -self.up_dir * 0.85 + sgn * self.L_dir * 0.35 + self.front_dir * 0.12
            self.arm_fk(s, d, self.front_dir, d, self.front_dir, grip=grip)
        return self
