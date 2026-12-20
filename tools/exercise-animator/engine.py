"""
Procedural forward kinematics, two-bone inverse kinematics and linear-blend
skinning on a rig built from CC0 MakeHuman geometry & weights.
Original implementation written for KineticLink's exercise animation studio.
"""
from __future__ import annotations

import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
DEFAULT_MODEL = HERE / "build" / "model.npz"


def normalize(v: np.ndarray, fallback=(0.0, 0.0, 1.0)) -> np.ndarray:
    v = np.asarray(v, dtype=np.float64)
    n = float(np.linalg.norm(v))
    if n < 1e-9:
        return np.asarray(fallback, dtype=np.float64)
    return v / n


def make_basis(y_axis: np.ndarray, z_hint: np.ndarray) -> np.ndarray:
    Y = normalize(y_axis)
    z = np.asarray(z_hint, dtype=np.float64)
    Z = z - np.dot(z, Y) * Y
    if np.linalg.norm(Z) < 1e-5:
        alt = np.array([0.0, 0.0, 1.0]) if abs(Y[2]) < 0.85 else np.array([1.0, 0.0, 0.0])
        Z = alt - np.dot(alt, Y) * Y
    Z = Z / np.linalg.norm(Z)
    X = np.cross(Y, Z)
    return np.column_stack([X, Y, Z])


def axis_angle_rot(axis: np.ndarray, angle: float) -> np.ndarray:
    k = normalize(axis)
    c, s = np.cos(angle), np.sin(angle)
    K = np.array([[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]])
    return np.eye(3) * c + (1.0 - c) * np.outer(k, k) + s * K


def solve_ik2(root: np.ndarray, target: np.ndarray, l1: float, l2: float,
              pole: np.ndarray, margin: float = 0.006):
    """Analytic 2-bone IK. Returns (middle_joint, end_joint, eff_dir, bend_dir)."""
    D = np.asarray(target, dtype=np.float64) - np.asarray(root, dtype=np.float64)
    dist = float(np.linalg.norm(D))
    if dist < 1e-7:
        u = np.array([0.0, -1.0, 0.0])
        dist = 1e-6
    else:
        u = D / dist
    d_max = (l1 + l2) - margin
    d_min = abs(l1 - l2) + 0.01
    d_eff = float(np.clip(dist, d_min, d_max))
    end_pos = np.asarray(root, dtype=np.float64) + u * d_eff
    a = (l1 * l1 + d_eff * d_eff - l2 * l2) / (2.0 * max(d_eff, 1e-5))
    a = float(np.clip(a, 0.0, l1))
    h = float(np.sqrt(max(l1 * l1 - a * a, 0.0)))
    p = np.asarray(pole, dtype=np.float64)
    perp = p - np.dot(p, u) * u
    if np.linalg.norm(perp) < 1e-5:
        alt = np.array([0.0, 0.0, 1.0]) if abs(u[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
        perp = alt - np.dot(alt, u) * u
    perp /= np.linalg.norm(perp)
    mid_pos = np.asarray(root, dtype=np.float64) + u * a + perp * h
    return mid_pos, end_pos, u, perp


class Rig:
    def __init__(self, path: Path | str = DEFAULT_MODEL):
        d = np.load(path, allow_pickle=False)
        self.pos_rest = d["pos_rest"].astype(np.float64)
        self.norm_rest = d["norm_rest"].astype(np.float64)
        self.skin_idx = d["skin_idx"].astype(np.int32)
        self.skin_w = d["skin_w"].astype(np.float64)
        self.faces = d["faces"].astype(np.int32)
        self.mat_id = d["mat_id"].astype(np.int32)
        self.B0 = d["rest_basis"].astype(np.float64)  # (M,3,3) columns X,Y,Z
        self.P_rest = d["pivot_rest"].astype(np.float64)  # (M,3)
        self.parents = d["parents"].astype(np.int32)
        self.muscle_w = d["muscle_weights"].astype(np.float32)  # (N_verts, N_muscles)
        self.muscle_names = [str(x) for x in d["muscle_names"]]
        self.muscle_idx = {m: i for i, m in enumerate(self.muscle_names)}
        self.mnames = [str(x) for x in d["master_names"]]
        self.midx = {m: i for i, m in enumerate(self.mnames)}
        self.lm = {k: np.asarray(v, dtype=np.float64) if isinstance(v, list) else v
                   for k, v in json.loads(str(d["landmarks_json"])).items()}
        self.grip_rest = d["grip_rest"].astype(np.float64)  # (2,3) L, R
        self.grip_offset_rest = d["grip_offset_rest"].astype(np.float64)
        self.palm_normal_rest = d["palm_normal_rest"].astype(np.float64)
        self.knuckle_rest = d["knuckle_rest"].astype(np.float64)

        # Topological order of master groups.
        self.order: list[int] = []
        visited = set()

        def visit(i: int):
            if i in visited:
                return
            p = int(self.parents[i])
            if p >= 0:
                visit(p)
            visited.add(i)
            self.order.append(i)

        for i in range(len(self.mnames)):
            visit(i)

        # Convenient segment lengths from rest pivots.
        self.L_thigh = float(np.linalg.norm(self.P_rest[self.midx["shin.L"]] - self.P_rest[self.midx["thigh.L"]]))
        self.L_shin = float(np.linalg.norm(self.P_rest[self.midx["foot.L"]] - self.P_rest[self.midx["shin.L"]]))
        self.L_uarm = float(np.linalg.norm(self.P_rest[self.midx["forearm.L"]] - self.P_rest[self.midx["upper_arm.L"]]))
        self.L_farm = float(np.linalg.norm(self.P_rest[self.midx["hand.L"]] - self.P_rest[self.midx["forearm.L"]]))
        # Grip distance along hand (vector from wrist pivot to bar handle center in rest).
        self.grip_off = [self.grip_offset_rest[0], self.grip_offset_rest[1]]

    def muscle_vector(self, primary: list[str] | dict[str, float], secondary: dict[str, float] | None = None):
        vec = np.zeros(len(self.muscle_names), dtype=np.float32)
        if isinstance(primary, dict):
            for k, w in primary.items():
                vec[self.muscle_idx[k]] = float(w)
        else:
            for k in primary:
                vec[self.muscle_idx[k]] = 1.0
        if secondary:
            for k, w in secondary.items():
                vec[self.muscle_idx[k]] = max(float(vec[self.muscle_idx[k]]), float(w))
        return vec


class PoseBuilder:
    """Sequential FK builder: parents' frames and matrices are computed before children."""

    def __init__(self, rig: Rig):
        self.rig = rig
        m = len(rig.mnames)
        self.Jt = np.zeros((m, 3), dtype=np.float64)  # posed joint pivot positions
        self.Rw = np.tile(np.eye(3), (m, 1, 1)).astype(np.float64)  # rotation rel. to rest
        self.Mskin = np.tile(np.eye(4), (m, 1, 1)).astype(np.float64)  # 4x4 transforms
        self._done = np.zeros(m, dtype=bool)

    def pos(self, name: str) -> np.ndarray:
        mi = self.rig.midx[name]
        p = int(self.rig.parents[mi])
        if p >= 0:
            M = self.Mskin[p]
            rp = self.rig.P_rest[mi]
            return M[:3, :3] @ rp + M[:3, 3]
        return self.Jt[mi].copy()

    def mat(self, name: str) -> np.ndarray:
        return self.Mskin[self.rig.midx[name]].copy()

    def basis(self, name: str) -> np.ndarray:
        mi = self.rig.midx[name]
        return self.Rw[mi] @ self.rig.B0[mi]

    def point_on(self, group: str, rest_pt: np.ndarray) -> np.ndarray:
        mi = self.rig.midx[group]
        M = self.Mskin[mi]
        return M[:3, :3] @ rest_pt + M[:3, 3]

    def vec_rot(self, group: str, v: np.ndarray) -> np.ndarray:
        mi = self.rig.midx[group]
        return self.Mskin[mi, :3, :3] @ v

    def _j_from_parent(self, mi: int) -> np.ndarray:
        p = int(self.rig.parents[mi])
        if p < 0:
            return self.Jt[mi].copy()
        # Compute parent chain transform for offset P_rest[mi] - P_rest[p].
        Rp = self.Rw[p]
        return self.Jt[p] + Rp @ (self.rig.P_rest[mi] - self.rig.P_rest[p])

    def _finish(self, mi: int):
        Rm = self.Rw[mi]
        t = self.Jt[mi] - Rm @ self.rig.P_rest[mi]
        M = np.eye(4)
        M[:3, :3] = Rm
        M[:3, 3] = t
        self.Mskin[mi] = M
        self._done[mi] = True

    def set_root(self, pos: np.ndarray, up_dir: np.ndarray, front_dir: np.ndarray):
        mi = self.rig.midx["hips"]
        self.Jt[mi] = np.asarray(pos, dtype=np.float64)
        B1 = make_basis(up_dir, front_dir)
        self.Rw[mi] = B1 @ self.rig.B0[mi].T
        self._finish(mi)
        return self

    def orient(self, name: str, seg_dir: np.ndarray, front_dir: np.ndarray,
               target_pos: np.ndarray | None = None, extra_world_rot: np.ndarray | None = None):
        mi = self.rig.midx[name]
        # Compute joint position from parent before setting orientation.
        self.Jt[mi] = self._j_from_parent(mi) if target_pos is None else np.asarray(target_pos, dtype=np.float64)
        B1 = make_basis(seg_dir, front_dir)
        Rw = B1 @ self.rig.B0[mi].T
        if extra_world_rot is not None:
            Rw = extra_world_rot @ Rw
        self.Rw[mi] = Rw
        self._finish(mi)
        return self

    def orient_to_point(self, name: str, target_pt: np.ndarray, front_dir: np.ndarray):
        mi = self.rig.midx[name]
        # First compute Jt from parent (so target direction measured from actual pivot).
        jt = self._j_from_parent(mi)
        self.Jt[mi] = jt
        u = normalize(np.asarray(target_pt, dtype=np.float64) - jt, self.rig.B0[mi][:, 1])
        return self.orient(name, u, front_dir)

    def chain_up(self, name: str, up_dir: np.ndarray, front_dir: np.ndarray):
        """Orient trunk/head segment whose local Y points up along body."""
        return self.orient(name, up_dir, front_dir)

    def ik_leg(self, side: str, ankle_target: np.ndarray, knee_pole: np.ndarray,
               foot_toe_dir: np.ndarray, foot_sole_dir: np.ndarray,
               knee_front: np.ndarray | None = None, shin_front: np.ndarray | None = None):
        th, sh, ft = f"thigh.{side}", f"shin.{side}", f"foot.{side}"
        mit = self.rig.midx[th]
        self.Jt[mit] = self._j_from_parent(mit)
        H = self.Jt[mit].copy()
        K, A_actual, _, _ = solve_ik2(H, np.asarray(ankle_target, dtype=np.float64),
                                      self.rig.L_thigh, self.rig.L_shin, knee_pole)
        # Direction of shin forward (kneecap / shin crest):
        kf = knee_front if knee_front is not None else foot_toe_dir
        sf = shin_front if shin_front is not None else foot_toe_dir
        self.orient(th, K - H, kf)
        self.orient(sh, A_actual - K, sf)
        self.orient(ft, foot_toe_dir, foot_sole_dir)
        return self.pos(ft), self.pos(sh)

    def fk_leg_angles(self, side: str, thigh_dir: np.ndarray, thigh_front: np.ndarray,
                      shin_dir: np.ndarray, shin_front: np.ndarray,
                      foot_toe_dir: np.ndarray, foot_sole_dir: np.ndarray):
        th, sh, ft = f"thigh.{side}", f"shin.{side}", f"foot.{side}"
        self.orient(th, thigh_dir, thigh_front)
        self.orient(sh, shin_dir, shin_front)
        self.orient(ft, foot_toe_dir, foot_sole_dir)
        return self.pos(ft)

    def ik_arm(self, side: str, wrist_target: np.ndarray, elbow_pole: np.ndarray,
               hand_dir: np.ndarray, palm_normal_dir: np.ndarray,
               biceps_front: np.ndarray | None = None, forearm_front: np.ndarray | None = None,
               curl_angle: float = 0.85):
        ua, fa, ha, fi = f"upper_arm.{side}", f"forearm.{side}", f"hand.{side}", f"fingers.{side}"
        miu = self.rig.midx[ua]
        self.Jt[miu] = self._j_from_parent(miu)
        S = self.Jt[miu].copy()
        E, W_actual, _, _ = solve_ik2(S, np.asarray(wrist_target, dtype=np.float64),
                                      self.rig.L_uarm, self.rig.L_farm, elbow_pole)
        bf = biceps_front if biceps_front is not None else palm_normal_dir
        ff = forearm_front if forearm_front is not None else biceps_front if biceps_front is not None else (0.0, 0.0, 1.0)
        self.orient(ua, E - S, bf)
        self.orient(fa, W_actual - E, ff)
        self.orient(ha, hand_dir, palm_normal_dir)
        # Curl fingers around their knuckle pivot toward palm normal (local Z of finger basis).
        mif = self.rig.midx[fi]
        self.Jt[mif] = self._j_from_parent(mif)
        # Base orientation of fingers follows palm orientation (same basis as hand).
        B1 = make_basis(hand_dir, palm_normal_dir)
        R_base = B1 @ self.rig.B0[mif].T
        ax = B1[:, 0]  # local X = cross(Y, Z); rotation around X curls Y -> Z (palm side)
        self.Rw[mif] = axis_angle_rot(ax, curl_angle) @ R_base
        self._finish(mif)
        return self.pos(ha), self.pos(fa), self.pos(ua)

    def finish_unset(self):
        """Ensure every master group in topological order has computed transforms (defaults to parent orientation)."""
        for mi in self.rig.order:
            if self._done[mi]:
                continue
            self.Jt[mi] = self._j_from_parent(mi)
            p = int(self.rig.parents[mi])
            if p >= 0:
                self.Rw[mi] = self.Rw[p].copy()
            else:
                self.Rw[mi] = np.eye(3)
            self._finish(mi)

    def skin(self):
        self.finish_unset()
        # Gather 4x3 affine parts per master group: A (M,3,3), t (M,3).
        A = self.Mskin[:, :3, :3]
        t = self.Mskin[:, :3, 3]
        P = self.rig.pos_rest
        N = self.rig.norm_rest
        out_p = np.zeros_like(P)
        out_n = np.zeros_like(N)
        for k in range(self.rig.skin_idx.shape[1]):
            idx = self.rig.skin_idx[:, k]
            w = self.rig.skin_w[:, k][:, None]
            rp = np.einsum("nij,nj->ni", A[idx], P)
            rn = np.einsum("nij,nj->ni", A[idx], N)
            out_p += w * (rp + t[idx])
            out_n += w * rn
        out_n /= (np.linalg.norm(out_n, axis=1, keepdims=True) + 1e-12)
        return out_p, out_n
