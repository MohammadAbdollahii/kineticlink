#!/usr/bin/env python3
"""
Build a compact runtime rig pack (.npz) from CC0 MakeHuman assets.

Geometry assets (base mesh, morph targets, skeleton definition, skin weights)
are bundled MakeHuman CC0 1.0 assets (see assets/makehuman/LICENSE.CC0.txt).
All fitting, muscle masks and garment/footwear extraction below are computed
analytically by this script.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets" / "makehuman"
BUILD = HERE / "build"

MUSCLE_GROUPS = [
    "pectorals",
    "triceps",
    "biceps",
    "front_delts",
    "side_delts",
    "rear_delts",
    "lats",
    "traps",
    "upper_back",
    "abs",
    "obliques",
    "lower_back",
    "glutes",
    "quads",
    "hamstrings",
    "calves",
    "tibialis",
    "forearms",
    "adductors",
    "abductors",
]

# Master group -> detailed bones whose weights are merged into that group.
MASTER_PARENTS: dict[str, str | None] = {
    "hips": None,
    "spine": "hips",
    "chest": "spine",
    "neck": "chest",
    "head": "neck",
    "upper_arm.L": "chest",
    "forearm.L": "upper_arm.L",
    "hand.L": "forearm.L",
    "fingers.L": "hand.L",
    "upper_arm.R": "chest",
    "forearm.R": "upper_arm.R",
    "hand.R": "forearm.R",
    "fingers.R": "hand.R",
    "thigh.L": "hips",
    "shin.L": "thigh.L",
    "foot.L": "shin.L",
    "thigh.R": "hips",
    "shin.R": "thigh.R",
    "foot.R": "shin.R",
    "fingers_mid.L": "fingers.L",
    "fingers_tip.L": "fingers_mid.L",
    "fingers_mid.R": "fingers.R",
    "fingers_tip.R": "fingers_mid.R",
    "thumb.L": "hand.L",
    "thumb.R": "hand.R",
}


def master_for_bone(b: str) -> str | None:
    if b in ("root", "pelvis.L", "pelvis.R"):
        return "hips"
    if b in ("spine05", "spine04"):
        return "spine"
    if b in ("spine03", "spine02", "spine01", "breast.L", "breast.R", "clavicle.L", "clavicle.R"):
        return "chest"
    if b in ("neck01", "neck02", "neck03"):
        return "neck"
    if b in ("shoulder01.L", "upperarm01.L", "upperarm02.L"):
        return "upper_arm.L"
    if b in ("shoulder01.R", "upperarm01.R", "upperarm02.R"):
        return "upper_arm.R"
    if b in ("lowerarm01.L", "lowerarm02.L"):
        return "forearm.L"
    if b in ("lowerarm01.R", "lowerarm02.R"):
        return "forearm.R"
    if b.startswith("finger"):
        side = b.split(".")[-1]
        seg_name = b.split(".")[0]
        # Thumb (finger1) gets its own master group so it wraps the bar naturally.
        if seg_name.startswith("finger1"):
            return f"thumb.{side}"
        ph = seg_name.split("-")[-1]
        if ph == "1":
            return f"fingers.{side}"
        if ph == "2":
            return f"fingers_mid.{side}"
        return f"fingers_tip.{side}"
    if b.startswith("wrist.") or b.startswith("metacarpal"):
        side = b.split(".")[-1]
        return f"hand.{side}"
    if b in ("upperleg01.L", "upperleg02.L"):
        return "thigh.L"
    if b in ("upperleg01.R", "upperleg02.R"):
        return "thigh.R"
    if b in ("lowerleg01.L", "lowerleg02.L"):
        return "shin.L"
    if b in ("lowerleg01.R", "lowerleg02.R"):
        return "shin.R"
    if b.startswith("foot."):
        side = b.split(".")[-1]
        return f"foot.{side}"
    if b.startswith("toe"):
        side = b.split(".")[-1]
        return f"foot.{side}"
    # All remaining bones belong to the skull/face/eyes/jaw/tongue.
    return "head"


def load_obj():
    verts = []
    tris = []
    group_verts: dict[str, list[int]] = {}
    cur = ""
    for line in open(ASSETS / "base.obj", encoding="utf-8"):
        if line.startswith("v "):
            verts.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("g "):
            cur = line[2:].strip()
            group_verts.setdefault(cur, [])
        elif line.startswith("f "):
            idx = [int(tok.split("/")[0]) - 1 for tok in line.split()[1:]]
            for vi in idx:
                if vi not in group_verts[cur]:
                    group_verts[cur].append(vi)
            if cur == "body":
                for i in range(1, len(idx) - 1):
                    tris.append((idx[0], idx[i], idx[i + 1]))
    V = np.asarray(verts, dtype=np.float64)
    F = np.asarray(tris, dtype=np.int32)
    # Ensure counter-clockwise outward winding.
    v0, v1, v2 = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    vol = np.sum(np.einsum("ij,ij->i", np.cross(v1 - v0, v2 - v0), v0))
    if vol < 0:
        F = F[:, [0, 2, 1]]
    return V, F, group_verts


def load_target(path: Path, n: int) -> np.ndarray:
    out = np.zeros((n, 3), dtype=np.float64)
    for line in open(path, encoding="utf-8"):
        if not line or line.startswith("#") or not line.strip():
            continue
        p = line.split()
        out[int(p[0])] = (float(p[1]), float(p[2]), float(p[3]))
    return out


def mesh_normals(V: np.ndarray, F: np.ndarray) -> np.ndarray:
    n = np.zeros_like(V)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(n, F[:, k], fn)
    return n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def make_basis(y_axis: np.ndarray, z_hint: np.ndarray) -> np.ndarray:
    """Columns [X, Y, Z] orthonormal right-handed, Y along bone, Z near z_hint."""
    Y = y_axis / (np.linalg.norm(y_axis) + 1e-12)
    Z = z_hint - np.dot(z_hint, Y) * Y
    if np.linalg.norm(Z) < 1e-6:
        alt = np.array([0.0, 0.0, 1.0]) if abs(Y[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        Z = alt - np.dot(alt, Y) * Y
    Z = Z / np.linalg.norm(Z)
    X = np.cross(Y, Z)
    return np.stack([X, Y, Z], axis=1)


def main() -> None:
    V_raw, F_body, gv = load_obj()
    n_raw = len(V_raw)
    skel = json.loads((ASSETS / "default.mhskel").read_text())
    weights_json = json.loads((ASSETS / "default_weights.mhw").read_text())

    # Muscular athletic male morph recipe (CC0 target data).
    morph_spec = [
        ("cauc_male_young.target", 1.0),
        ("muscle_macro.target", 1.0),
        ("pec.target", 1.15),
        ("lats.target", 0.9),
        ("vshape.target", 0.35),
        ("abs.target", 0.9),
        ("glute_vol.target", 0.55),
        ("hip_depth.target", 0.35),
        ("pelvis_tone.target", 0.5),
        ("bulge_decr.target", 0.85),
        ("neck_circ.target", 0.35),
    ]
    for side in ("l", "r"):
        morph_spec += [
            (f"uarm_m_{side}.target", 1.0),
            (f"delt_m_{side}.target", 1.0),
            (f"uarm_f_{side}.target", 0.7),
            (f"larm_m_{side}.target", 0.9),
            (f"larm_f_{side}.target", 0.5),
            (f"uleg_m_{side}.target", 1.0),
            (f"uleg_f_{side}.target", 0.7),
            (f"lleg_m_{side}.target", 0.9),
            (f"lleg_f_{side}.target", 0.5),
        ]
    Vm = V_raw.copy()
    for fname, w in morph_spec:
        Vm += w * load_target(ASSETS / fname, n_raw)

    # Convert from MakeHuman decimeters to meters with floor at y = 0.
    ground_raw = float(Vm[gv["joint-ground"], 1].mean())
    scale_m = 0.1
    Vm = (Vm - np.array([0.0, ground_raw, 0.0])) * scale_m

    def gpos(gname: str) -> np.ndarray:
        return Vm[gv[gname]].mean(axis=0)

    # Helper coordinates in meters (character faces +Z, up is +Y, left side is +X).
    gp = {name: gpos(name) for name in gv if name.startswith("joint-")}

    # Use body-vertex skinning positions.
    body_rest = Vm[:13380].copy()
    body_norm = mesh_normals(body_rest, F_body)

    # Master group rest pivots.
    P: dict[str, np.ndarray] = {
        "hips": gp["joint-pelvis"],
        "spine": gpos("joint-spine-4"),
        "chest": gp["joint-spine-3"],
        "neck": gp["joint-neck"],
        "head": gp["joint-head"],
        "upper_arm.L": gp["joint-l-shoulder"],
        "forearm.L": gp["joint-l-elbow"],
        "hand.L": gp["joint-l-hand"],
        "upper_arm.R": gp["joint-r-shoulder"],
        "forearm.R": gp["joint-r-elbow"],
        "hand.R": gp["joint-r-hand"],
        "thigh.L": gp["joint-l-upper-leg"],
        "shin.L": gp["joint-l-knee"],
        "foot.L": gp["joint-l-ankle"],
        "thigh.R": gp["joint-r-upper-leg"],
        "shin.R": gp["joint-r-knee"],
        "foot.R": gp["joint-r-ankle"],
    }

    # Hand & finger kinematics: symmetric 4-finger average flexion direction gives true palm normal.
    hand_end = {}
    palm_normal: dict[str, np.ndarray] = {}
    knuckle_mcp: dict[str, np.ndarray] = {}
    pip_mean: dict[str, np.ndarray] = {}
    dip_mean: dict[str, np.ndarray] = {}
    finger_prox_dir: dict[str, np.ndarray] = {}
    finger_mid_dir: dict[str, np.ndarray] = {}
    finger_tip_dir: dict[str, np.ndarray] = {}
    for s in ("L", "R"):
        mcps, pips, dips, tips = [], [], [], []
        u_proxs, u_mids, u_dists = [], [], []
        bends = []
        for k in (2, 3, 4, 5):
            b1 = skel["bones"][f"finger{k}-1.{s}"]
            b2 = skel["bones"][f"finger{k}-2.{s}"]
            b3 = skel["bones"][f"finger{k}-3.{s}"]
            P0 = Vm[skel["joints"][b1["head"]]].mean(axis=0)
            P1 = Vm[skel["joints"][b2["head"]]].mean(axis=0)
            P2 = Vm[skel["joints"][b3["head"]]].mean(axis=0)
            P3 = Vm[skel["joints"][b3["tail"]]].mean(axis=0)
            mcps.append(P0); pips.append(P1); dips.append(P2); tips.append(P3)
            u1 = (P1 - P0) / (np.linalg.norm(P1 - P0) + 1e-9)
            u2 = (P2 - P1) / (np.linalg.norm(P2 - P1) + 1e-9)
            u3 = (P3 - P2) / (np.linalg.norm(P3 - P2) + 1e-9)
            u_proxs.append(u1); u_mids.append(u2); u_dists.append(u3)
            bends.append((u2 - u1) * 0.75 + (u3 - u2) * 0.45)
        u_mean = np.mean(u_proxs, axis=0)
        u_mean /= (np.linalg.norm(u_mean) + 1e-12)
        finger_prox_dir[s] = u_mean
        finger_mid_dir[s] = np.mean(u_mids, axis=0)
        finger_mid_dir[s] /= np.linalg.norm(finger_mid_dir[s])
        finger_tip_dir[s] = np.mean(u_dists, axis=0)
        finger_tip_dir[s] /= np.linalg.norm(finger_tip_dir[s])
        b_avg = np.mean(bends, axis=0)
        b_perp = b_avg - np.dot(b_avg, u_mean) * u_mean
        palm_normal[s] = b_perp / (np.linalg.norm(b_perp) + 1e-12)

        mcp_arr = np.array(mcps)
        knuckle_mcp[s] = mcp_arr.mean(axis=0)
        hand_end[s] = mcp_arr[1]  # middle finger MCP (index 1 corresponds to k=3)
        pip_mean[s] = np.mean(pips, axis=0)
        dip_mean[s] = np.mean(dips, axis=0)

    distal_vec: dict[str, np.ndarray] = {
        "hips": (P["spine"] - P["hips"]) * 4.0,
        "spine": P["chest"] - P["spine"],
        "chest": P["neck"] - P["chest"],
        "neck": P["head"] - P["neck"],
        "head": gp["joint-head-2"] - gp["joint-head"],
        "upper_arm.L": P["forearm.L"] - P["upper_arm.L"],
        "forearm.L": P["hand.L"] - P["forearm.L"],
        "hand.L": knuckle_mcp["L"] - P["hand.L"],
        "upper_arm.R": P["forearm.R"] - P["upper_arm.R"],
        "forearm.R": P["hand.R"] - P["forearm.R"],
        "hand.R": knuckle_mcp["R"] - P["hand.R"],
        "thigh.L": P["shin.L"] - P["thigh.L"],
        "shin.L": P["foot.L"] - P["shin.L"],
        "thigh.R": P["shin.R"] - P["thigh.R"],
        "shin.R": P["foot.R"] - P["shin.R"],
        # Foot: orientation reference along toes horizontally, sole-down as front ref.
        "foot.L": np.array([0.0, 0.0, 1.0]),
        "foot.R": np.array([0.0, 0.0, 1.0]),
    }

    K_pivots: dict[str, np.ndarray] = knuckle_mcp
    K_axes: dict[str, np.ndarray] = palm_normal
    for s in ("L", "R"):
        P[f"fingers.{s}"] = knuckle_mcp[s]
        distal_vec[f"fingers.{s}"] = finger_prox_dir[s]
        P[f"fingers_mid.{s}"] = pip_mean[s]
        distal_vec[f"fingers_mid.{s}"] = finger_mid_dir[s]
        P[f"fingers_tip.{s}"] = dip_mean[s]
        distal_vec[f"fingers_tip.{s}"] = finger_tip_dir[s]
        # Thumb master group: pivot at thumb MCP (finger1-2 head), shaft along thumb toward tip.
        bth = skel["bones"][f"finger1-2.{s}"]
        bth2 = skel["bones"][f"finger1-3.{s}"]
        th_piv = Vm[skel["joints"][bth["head"]]].mean(axis=0)
        th_tip = Vm[skel["joints"][bth2["tail"]]].mean(axis=0)
        P[f"thumb.{s}"] = th_piv
        distal_vec[f"thumb.{s}"] = th_tip - th_piv

    # Build per-vertex master weights on the 13,380 body vertices.
    mnames = list(MASTER_PARENTS.keys())
    m_index = {m: i for i, m in enumerate(mnames)}
    W_body = np.zeros((13380, len(mnames)), dtype=np.float64)
    for d_bone, pairs in weights_json["weights"].items():
        m = master_for_bone(d_bone)
        if m is None:
            continue
        mi = m_index[m]
        for vi, w in pairs:
            if vi < 13380:
                W_body[vi, mi] += float(w)
    wsum = W_body.sum(axis=1, keepdims=True)
    W_body = np.where(wsum > 1e-6, W_body / np.maximum(wsum, 1e-6), 0.0)
    # Any vertex with zero weight sticks to hips.
    zero_rows = W_body.sum(axis=1) < 1e-6
    W_body[zero_rows, m_index["hips"]] = 1.0

    # Bases at rest for every master group: Y along segment, Z near anatomical front reference.
    rest_basis: dict[str, np.ndarray] = {}
    for m in mnames:
        u0 = distal_vec[m]
        if m.startswith("foot."):
            f0 = np.array([0.0, -1.0, 0.0])  # sole normal pointing down at rest
        elif m.startswith("fingers") or m.startswith("thumb.") or m.startswith("hand."):
            s = m.split(".")[-1]
            f0 = K_axes[s]
        else:
            f0 = np.array([0.0, 0.0, 1.0])  # body forward
        rest_basis[m] = make_basis(u0, f0)

    # Anatomical muscle weights computed on rest body vertices.
    mw = compute_muscle_weights(body_rest, body_norm, P, rest_basis, mnames, W_body, m_index)

    # ---------------------------------------------------------------
    # Build combined mesh = skin body + compression shorts + shoes + hair.
    # Each garment/footwear/hair shell duplicates a subset of body faces and
    # offsets rest vertices along smooth body normals, keeping identical weights.
    # ---------------------------------------------------------------
    comb_pos = [body_rest]
    comb_norm = [body_norm]
    comb_w = [W_body]
    extra_faces = []
    extra_mat = []
    F_all = [F_body]
    mat_all = [np.zeros(len(F_body), dtype=np.uint8)]  # 0 = skin
    n_cur = 13380

    def append_shell(face_mask: np.ndarray, offset: float, mat_id: int,
                     normal_shift: float = 0.0, sole_mat: bool = False,
                     pos_full: np.ndarray | None = None, norm_full: np.ndarray | None = None):
        nonlocal n_cur
        faces = F_body[face_mask]
        verts_idx = np.unique(faces)
        pf = body_rest if pos_full is None else pos_full
        nf = body_norm if norm_full is None else norm_full
        shell_pos = pf[verts_idx] + nf[verts_idx] * offset
        if normal_shift != 0.0:
            shell_pos = shell_pos + np.array([0.0, normal_shift, 0.0])
        # Remap face indices into new shell subset positions; also need boundary vertices that have partial offset?
        remap = {int(vi): i for i, vi in enumerate(verts_idx)}
        local_faces = np.array([[remap[int(v)] for v in f] for f in faces], dtype=np.int32)
        n_s = len(verts_idx)
        shell_w = W_body[verts_idx].copy()
        shell_norm = nf[verts_idx].copy()
        mw_rows = mw[verts_idx].copy()
        # For clean material regions (sole vs upper shoe), we allow per-face mat assignment.
        comb_pos.append(shell_pos)
        comb_norm.append(shell_norm)
        comb_w.append(shell_w)
        F_all.append(local_faces + n_cur)
        if sole_mat:
            # Sole faces = centroid below ankle by > 0.055m in rest coordinates (bottom of foot sole).
            ankle_y = np.array([P["foot.L"][1], P["foot.R"][1]])
            # Sole uses bottom 1.8cm of shoe shell in rest height (crisp sneaker outsole line).
            sh_y0 = float(shell_pos[:, 1].min())
            f_shell_y = shell_pos[local_faces, 1].mean(axis=1)
            sole_flags = f_shell_y < (sh_y0 + 0.018)
            mats = np.where(sole_flags, 3, 2).astype(np.uint8)  # 2=shoe upper, 3=sole
            extra_mat.extend(mats.tolist())
        else:
            extra_mat.extend([mat_id] * len(faces))
        n_cur += n_s

    # Muscle weights matrix for body is prepended below.

    # Clean fitted compression shorts: smooth waist slice to mid-thigh with exact planar boundary snapping.
    y_hip_joint = (P["thigh.L"][1] + P["thigh.R"][1]) * 0.5
    waist_y = float(y_hip_joint + 0.105)
    y_hem = float(y_hip_joint - 0.200)  # mid-thigh (~20 cm below hip joint, below crotch ~0.84, well above knee 0.51)
    arm_cols = ["upper_arm.L", "forearm.L", "hand.L", "fingers.L",
                "fingers_mid.L", "fingers_tip.L", "thumb.L",
                "upper_arm.R", "forearm.R", "hand.R", "fingers.R",
                "fingers_mid.R", "fingers_tip.R", "thumb.R"]
    arm_w_vert = W_body[:, [m_index[c] for c in arm_cols]].sum(axis=1)
    # Also require thigh/hip/spine region (never feet, never hands).
    v_ok = (body_rest[:, 1] >= y_hem) & (body_rest[:, 1] <= waist_y) & (np.abs(body_rest[:, 0]) < 0.285) & (arm_w_vert < 0.10)
    # Keep faces fully inside OR straddling boundary (>=2 ok verts) so boundary loop can be snapped cleanly:
    vc = v_ok[F_body].sum(axis=1)
    shorts_mask = vc >= 2
    F_sel = F_body[shorts_mask]
    # Boundary edges of selected submesh (edges appearing in exactly one selected triangle).
    e01 = np.sort(F_sel[:, [0, 1]], axis=1)
    e12 = np.sort(F_sel[:, [1, 2]], axis=1)
    e20 = np.sort(F_sel[:, [2, 0]], axis=1)
    all_e = np.concatenate([e01, e12, e20], axis=0)
    # Encode pair into unique int64 key:
    keys = all_e[:, 0].astype(np.int64) * 100000 + all_e[:, 1].astype(np.int64)
    uniq, counts = np.unique(keys, return_counts=True)
    bkeys = uniq[counts == 1]
    b_u = (bkeys // 100000).astype(np.int64)
    b_v = (bkeys % 100000).astype(np.int64)
    b_verts = np.unique(np.concatenate([b_u, b_v]))
    # Only snap vertices that lie near horizontal cut heights (protect crotch internal points):
    shorts_full_pos = body_rest.copy()
    for bv in b_verts:
        yy = body_rest[bv, 1]
        if abs(yy - y_hem) < 0.055:
            shorts_full_pos[bv, 1] = y_hem
        elif abs(yy - waist_y) < 0.055:
            shorts_full_pos[bv, 1] = waist_y
    shorts_full_norm = mesh_normals(shorts_full_pos, F_body)
    append_shell(shorts_mask, offset=0.0115, mat_id=1, pos_full=shorts_full_pos, norm_full=shorts_full_norm)
    # Sanity assertion: shorts shell must never include hands (|x| <= 0.28 and low arm weight).
    s_verts = np.unique(F_body[shorts_mask])
    assert np.max(np.abs(body_rest[s_verts, 0])) < 0.29, "shorts shell leaked onto hands/arms!"

    # Shoes: select faces belonging to foot master group (foot weight dominant).
    foot_w_total = W_body[:, m_index["foot.L"]] + W_body[:, m_index["foot.R"]]
    shoe_mask = (foot_w_total[F_body].mean(axis=1) > 0.55)
    append_shell(shoe_mask, offset=0.009, mat_id=2, sole_mat=True)

    # Hair cap: tilted scalp plane above eyebrows and wrapping occiput down to nape.
    head_c = gp["joint-head"]
    hc_z = head_c[2]
    hx, hy, hz = body_rest[:, 0], body_rest[:, 1], body_rest[:, 2]
    # Forehead front has larger z; make hairline higher at forehead (z ~ +0.10), lower at back (z ~ -0.08).
    hair_score = (hy - (head_c[1] + 0.016)) - 0.50 * (hz - (hc_z - 0.01))
    tri_hs = hair_score[F_body].mean(axis=1)
    hair_mask = tri_hs > 0.002
    # Only above head bone weights to avoid neck bits:
    head_w = W_body[:, m_index["head"]][F_body].mean(axis=1)
    hair_mask = hair_mask & (head_w > 0.55)
    # Snap hairline boundary vertices for clean hair edge.
    hb_v = np.where((np.abs(hair_score - 0.008) < 0.022) & (W_body[:, m_index["head"]] > 0.5))[0]
    hair_rest = body_rest.copy()
    # Move boundary points slightly to contour line along head normal projection (gentle): keep natural scalloped crop.
    append_shell(hair_mask, offset=0.010, mat_id=4)

    # Fix skin faces hidden inside shoes? Keep skin faces but give skin material 0 there? Skin under offset shoe is hidden by depth buffer.
    comb_pos_arr = np.concatenate(comb_pos, axis=0).astype(np.float32)
    comb_norm_arr = np.concatenate(comb_norm, axis=0).astype(np.float32)
    comb_w_arr = np.concatenate(comb_w, axis=0).astype(np.float32)
    faces_arr = np.concatenate(F_all, axis=0).astype(np.int32)
    mat_arr = np.concatenate([np.zeros(len(F_body), dtype=np.uint8), np.array(extra_mat, dtype=np.uint8)], axis=0)
    # Recompute normals for garment/hair shells? Using body smooth normals works well on shells (offset along same normals).

    # Muscle matrix for ALL combined vertices (body rows + shell rows).
    muscle_full = np.zeros((len(comb_pos_arr), len(MUSCLE_GROUPS)), dtype=np.float32)
    # Track body + shells muscle rows in the exact append order.
    m_blocks = [mw]
    # Reconstruct shell muscle rows from face selection in the same order as append_shell calls:
    for mask in (shorts_mask, shoe_mask, hair_mask):
        vids = np.unique(F_body[mask])
        m_blocks.append(mw[vids])
    muscle_full = np.concatenate(m_blocks, axis=0).astype(np.float32)
    assert muscle_full.shape[0] == comb_pos_arr.shape[0], (muscle_full.shape, comb_pos_arr.shape)

    # Rest frame basis array aligned with mnames.
    basis_arr = np.stack([rest_basis[m] for m in mnames], axis=0).astype(np.float32)
    pivot_arr = np.stack([P[m] for m in mnames], axis=0).astype(np.float32)
    parents_arr = np.array([-1 if MASTER_PARENTS[m] is None else m_index[MASTER_PARENTS[m]] for m in mnames], dtype=np.int32)

    # Rest segment vector used to build posed basis (Y0 direction):
    seg_vec_rest = np.array([distal_vec[m] / (np.linalg.norm(distal_vec[m]) + 1e-12) for m in mnames], dtype=np.float32)

    # Detailed landmarks for kinematics (meters, standing A-pose with ground y=0).
    palm_grip_local = {}
    grip_offsets_rest = {}
    for s in ("L", "R"):
        # Bar/dumbbell handle anchor inside cupped palm: partway from wrist toward knuckles,
        # offset slightly toward the palmar side where bar sits in the grip.
        w = P[f"hand.{s}"]
        k = K_pivots[s]
        u_h = (k - w) / np.linalg.norm(k - w)
        pn = palm_normal[s] - np.dot(palm_normal[s], u_h) * u_h
        pn /= np.linalg.norm(pn) + 1e-12
        grip_pt = w + (k - w) * 0.64 + pn * 0.024
        palm_grip_local[s] = grip_pt
        grip_offsets_rest[s] = grip_pt - w

    landmarks = {
        "pelvis_center": P["hips"],
        "shoulder_L": P["upper_arm.L"],
        "shoulder_R": P["upper_arm.R"],
        "elbow_L": P["forearm.L"],
        "elbow_R": P["forearm.R"],
        "wrist_L": P["hand.L"],
        "wrist_R": P["hand.R"],
        "hip_L": P["thigh.L"],
        "hip_R": P["thigh.R"],
        "knee_L": P["shin.L"],
        "knee_R": P["shin.R"],
        "ankle_L": P["foot.L"],
        "ankle_R": P["foot.R"],
        "ball_L": gp["joint-l-foot-1"],
        "ball_R": gp["joint-r-foot-1"],
        "toe_L": gp["joint-l-foot-2"],
        "toe_R": gp["joint-r-foot-2"],
        "neck_base": gp["joint-neck"],
        "head_joint": gp["joint-head"],
        "crown": gp["joint-head-2"],
        "grip_L": palm_grip_local["L"],
        "grip_R": palm_grip_local["R"],
        "knuckle_L": K_pivots["L"],
        "knuckle_R": K_pivots["R"],
        "sole_min_y": float(body_rest[foot_w_total > 0.5, 1].min()),
        "pelvis_z_front": float(np.percentile(body_rest[(np.abs(body_rest[:,0])<0.12) & (np.abs(body_rest[:,1]-P["hips"][1])<0.05), 2], 90)),
        "chest_front_z": float(np.percentile(body_rest[(np.abs(body_rest[:,0])<0.08) & (np.abs(body_rest[:,1]-(P["chest"][1]+0.25))<0.08), 2], 90)),
    }

    BUILD.mkdir(parents=True, exist_ok=True)
    lm_serializable = {k: (np.asarray(v).tolist() if isinstance(v, np.ndarray) else v) for k, v in landmarks.items()}
    order = np.argsort(-comb_w_arr, axis=1)[:, :4]
    sidx = order.astype(np.int32)
    sw = np.take_along_axis(comb_w_arr, sidx, axis=1)
    sw = sw / np.maximum(sw.sum(axis=1, keepdims=True), 1e-8)
    np.savez_compressed(
        BUILD / "model.npz",
        pos_rest=comb_pos_arr,
        norm_rest=comb_norm_arr,
        skin_idx=sidx,
        skin_w=sw.astype(np.float32),
        faces=faces_arr,
        mat_id=mat_arr,
        rest_basis=basis_arr,
        pivot_rest=pivot_arr,
        parents=parents_arr,
        seg_rest_dir=seg_vec_rest,
        muscle_weights=muscle_full,
        muscle_names=np.array(MUSCLE_GROUPS),
        master_names=np.array(mnames),
        landmarks_json=json.dumps(lm_serializable),
        grip_rest=np.stack([palm_grip_local["L"], palm_grip_local["R"]], axis=0).astype(np.float32),
        grip_offset_rest=np.stack([grip_offsets_rest["L"], grip_offsets_rest["R"]], axis=0).astype(np.float32),
        palm_normal_rest=np.stack([palm_normal["L"], palm_normal["R"]], axis=0).astype(np.float32),
        knuckle_rest=np.stack([K_pivots["L"], K_pivots["R"]], axis=0).astype(np.float32),
    )
    print(f"Saved {BUILD/'model.npz'}")
    print("Combined verts:", len(comb_pos_arr), "faces:", len(faces_arr))
    print("Shorts faces:", int(shorts_mask.sum()), "shoe faces:", int(shoe_mask.sum()), "hair faces:", int(hair_mask.sum()))
    for k, v in landmarks.items():
        if isinstance(v, (list, np.ndarray)) and len(v) == 3:
            print(f"  {k:16s}: ({v[0]:.3f}, {v[1]:.3f}, {v[2]:.3f}) m")
        else:
            print(f"  {k:16s}: {v}")
    for name, a, b in [
        ("thigh", "thigh.L", "shin.L"),
        ("shin", "shin.L", "foot.L"),
        ("upper_arm", "upper_arm.L", "forearm.L"),
        ("forearm", "forearm.L", "hand.L"),
        ("torso_pelvis_neck", "hips", "neck"),
    ]:
        print(f"Length {name:16s}: {np.linalg.norm(P[b]-P[a]):.3f} m")


def compute_muscle_weights(X, N, P, B, mnames, W, mi):
    """Anatomical target-muscle fields on rest skin, smooth 0..1 per muscle group."""
    n = len(X)
    out = np.zeros((n, len(MUSCLE_GROUPS)), dtype=np.float32)
    col = {name: i for i, name in enumerate(MUSCLE_GROUPS)}

    # Helper: muscle field on one limb or left+right symmetric pair.
    uacc = {k: np.zeros(n) for k in ("biceps", "triceps", "front_delts", "side_delts", "rear_delts")}
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        ua = W[:, mi[f"upper_arm.{s}"]]
        fa = W[:, mi[f"forearm.{s}"]]
        th = W[:, mi[f"thigh.{s}"]]
        sh = W[:, mi[f"shin.{s}"]]

        # Upper arm local coordinates in rest basis: X=lateral, Y=along arm, Z=front side.
        u0 = B[f"upper_arm.{s}"][:, 1]
        f0 = B[f"upper_arm.{s}"][:, 2]  # anterior/front direction perpendicular to bone
        # Ensure f0 has upward/anterior biceps character: rest front of body is +z.
        if np.dot(f0, np.array([0, 0, 1.0])) < 0:
            f0 = -f0
            # keep right-handed basis consistent: recompute signed axis
        Sh = P[f"upper_arm.{s}"]
        El = P[f"forearm.{s}"]
        L_ua = np.linalg.norm(El - Sh)
        rel_u = X - Sh
        t_u = rel_u @ u0  # 0 at shoulder, L_ua at elbow
        side_u = rel_u @ f0  # positive on biceps/anterior side, negative on triceps side
        # Along-fraction
        tf = t_u / (L_ua + 1e-6)
        # Biceps: front of upper arm, between deltoid cap and elbow crease.
        biceps_zone = ua * smoothstep(0.12, 0.26, tf) * (1.0 - smoothstep(0.86, 0.98, tf)) * smoothstep(0.002, 0.022, side_u)
        # Triceps: back of upper arm, slightly fuller middle region.
        tri_zone = ua * smoothstep(0.08, 0.22, tf) * (1.0 - smoothstep(0.85, 0.98, tf)) * smoothstep(0.002, -0.022, side_u)

        # Deltoid cap around shoulder joint (first ~10cm of upper arm & surrounding cap).
        d_sh = np.linalg.norm(X - Sh, axis=1)
        delt_zone = np.exp(-((d_sh / 0.075) ** 2.2)) * (ua + W[:, mi["chest"]] * 0.25)
        # Split deltoid cap by direction relative to shoulder center along body front (+z) and lateral.
        rels = (X - Sh)
        out_x = rels[:, 0] * sgn  # outward away from midline
        fwd_z = rels[:, 2] - 0.012
        front_d = smoothstep(-0.005, 0.05, fwd_z) * smoothstep(0.02, 0.06, np.abs(out_x) + 0.04)
        rear_d = smoothstep(0.005, 0.05, -fwd_z)
        side_d = smoothstep(0.025, 0.075, out_x) * (1.0 - smoothstep(0.015, 0.06, np.abs(fwd_z)))
        # Combine relative magnitudes cleanly:
        front_delt = delt_zone * np.clip((fwd_z + 0.025) / 0.09, 0, 1) * np.clip(1.0 - out_x / 0.11, 0.25, 1.0)
        rear_delt = delt_zone * np.clip((0.025 - fwd_z) / 0.09, 0, 1) * np.clip(1.0 - out_x / 0.11, 0.25, 1.0)
        side_delt = delt_zone * np.clip(out_x / 0.08, 0, 1) * (1.0 - 0.45 * np.abs(fwd_z) / 0.06)
        # Simpler crisp partition by angle in (out_x, fwd_z) plane around shoulder:
        ang = np.arctan2(fwd_z, np.maximum(out_x, 0.0))  # 0 lateral, +pi/2 front, -pi/2 back
        front_delt = delt_zone * np.exp(-((ang - 1.05) / 0.95) ** 2) + delt_zone * smoothstep(0.03, 0.08, fwd_z) * 0.6
        side_delt = delt_zone * np.exp(-((ang) / 0.95) ** 2)
        rear_delt = delt_zone * np.exp(-((ang + 1.05) / 0.95) ** 2)

        for k, arr in (("biceps", biceps_zone), ("triceps", tri_zone),
                       ("front_delts", front_delt), ("side_delts", side_delt), ("rear_delts", rear_delt)):
            uacc[k] += np.clip(arr, 0, 1.3)

    for k in ("biceps", "triceps", "front_delts", "side_delts", "rear_delts"):
        out[:, col[k]] = np.clip(uacc[k], 0, 1.0)

    # Forearms: whole forearm musculature (flexors/extensors visible on forearm).
    fa_total = W[:, mi["forearm.L"]] + W[:, mi["forearm.R"]]
    out[:, col["forearms"]] = np.clip(fa_total, 0, 1)

    # Legs: local basis around thigh and shin bones (Y along segment downward, Z = front of thigh/shin).
    acc = {"quads": np.zeros(n), "hamstrings": np.zeros(n), "calves": np.zeros(n),
           "tibialis": np.zeros(n), "adductors": np.zeros(n), "abductors": np.zeros(n)}
    for s, sgn in (("L", 1.0), ("R", -1.0)):
        hp, kn, ank = P[f"thigh.{s}"], P[f"shin.{s}"], P[f"foot.{s}"]
        u_th = kn - hp
        L_th = np.linalg.norm(u_th)
        u_th /= L_th
        # Front direction of thigh: kneecap faces +Z at standing (project +Z perpendicular to thigh axis).
        front_th = np.array([0.0, 0.0, 1.0]) - np.dot([0, 0, 1], u_th) * u_th
        front_th /= np.linalg.norm(front_th)
        rel = X - hp
        t_al = (rel @ u_th) / L_th
        fwd_off = rel @ front_th  # positive on quadriceps (front of thigh), negative on hamstrings (back)
        lat_off = (rel[:, 0] - hp[0])  # relative to leg hip x

        th_w = W[:, mi[f"thigh.{s}"]]
        # Allow shorts above thigh to glow slightly via thigh weights of hip region too:
        thigh_zone = th_w * smoothstep(-0.04, 0.06, t_al) * (1.0 - smoothstep(0.76, 0.90, t_al))
        quads = thigh_zone * smoothstep(0.012, 0.055, fwd_off)
        hams = thigh_zone * smoothstep(-0.012, -0.055, fwd_off)
        # Inner thigh (adductors): points closer to midline than hip center by ~2-7cm on inner side.
        inner_off = -(X[:, 0] - hp[0]) * sgn  # positive toward body centerline
        add_zone = th_w * smoothstep(-0.05, 0.02, t_al) * (1.0 - smoothstep(0.75, 0.95, t_al)) * smoothstep(0.01, 0.055, inner_off)
        # Outer hip / glute medius (abductors): lateral outer hip above thigh
        ab_zone = (W[:, mi["hips"]] * 0.6 + th_w * 0.4) * smoothstep(0.03, 0.11, X[:, 0] * sgn) * \
            np.exp(-(((X[:, 1] - (hp[1] + 0.04)) / 0.11) ** 2))

        u_sh = ank - kn
        L_sh = np.linalg.norm(u_sh)
        u_sh /= L_sh
        front_sh = np.array([0.0, 0.0, 1.0]) - np.dot([0, 0, 1], u_sh) * u_sh
        front_sh /= np.linalg.norm(front_sh)
        rels2 = X - kn
        t_sh = (rels2 @ u_sh) / L_sh
        fwd_sh = rels2 @ front_sh
        sh_w = W[:, mi[f"shin.{s}"]]
        calf_zone = sh_w * smoothstep(0.05, 0.2, t_sh) * (1.0 - smoothstep(0.78, 0.96, t_sh)) * smoothstep(-0.008, -0.042, fwd_sh)
        tib_zone = sh_w * smoothstep(0.1, 0.25, t_sh) * (1.0 - smoothstep(0.82, 0.98, t_sh)) * smoothstep(0.015, 0.05, fwd_sh)

        for k, arr in (("quads", quads), ("hamstrings", hams), ("adductors", add_zone), ("abductors", ab_zone),
                       ("calves", calf_zone), ("tibialis", tib_zone)):
            acc[k] += np.clip(arr, 0, 1.2)
    for k, v in acc.items():
        out[:, col[k]] = np.clip(v, 0, 1.0)

    # Torso & hip muscles in rest coordinates (standing upright facing +Z).
    cx = np.abs(X[:, 0])
    y = X[:, 1]
    z = X[:, 2]
    nx, ny, nz = N[:, 0], N[:, 1], N[:, 2]
    y_hip = (P["thigh.L"][1] + P["thigh.R"][1]) * 0.5
    y_neck = P["neck"][1]
    y_chest_piv = P["chest"][1]
    # Measure sternum front z & chest vertical span from chest/neck landmarks:
    z_sp = P["spine"][2]
    y_pec_top = y_neck - 0.115
    y_pec_bot = y_hip + 0.30  # roughly lower chest above ribs bottom (refined below)
    # Compute lower chest from shoulder height minus ~0.27m:
    y_sh = P["upper_arm.L"][1]
    y_pec_top = y_sh + 0.045
    y_pec_bot = y_sh - 0.255

    # Pectorals: front chest left & right lobes between sternum and armpit.
    pec_y_mid = (y_pec_top + y_pec_bot) * 0.5
    pec_y_half = max((y_pec_top - y_pec_bot) * 0.5, 0.09)
    dy_pec = np.abs(y - pec_y_mid) / pec_y_half
    dx_pec = np.abs(cx - 0.088) / 0.095
    pec_shape = np.clip(1.0 - (dx_pec ** 2.4) * 0.55 - (dy_pec ** 2.4) * 0.75, 0.0, 1.0)
    front_gate = smoothstep(0.0, 0.35, nz) * smoothstep(z_sp - 0.03, z_sp + 0.05, z)
    chest_w = W[:, mi["chest"]]
    pec = smoothstep(0.12, 0.55, pec_shape) * front_gate * np.clip(chest_w * 2.0, 0, 1)
    # Exclude deltoid cap from pec overlap slightly (smooth blend).
    out[:, col["pectorals"]] = np.clip(pec * (1.0 - 0.45 * out[:, col["front_delts"]]), 0, 1.0)

    # Abs (rectus abdominis central front below pecs down to pelvis) & obliques on side waist.
    waist_top = y_pec_bot + 0.015
    waist_bot = P["hips"][1] + 0.05
    w_mid = (waist_top + waist_bot) * 0.5
    w_half = max((waist_top - waist_bot) * 0.5, 0.08)
    w_gate_y = np.exp(-(((y - w_mid) / w_half) ** 4.0))
    ab_gate_front = smoothstep(0.15, 0.55, nz)
    abs_mask = w_gate_y * smoothstep(0.095, 0.05, cx) * ab_gate_front * np.clip((W[:, mi["spine"]] + chest_w * 0.5) * 2.0, 0, 1)
    obliq_mask = w_gate_y * smoothstep(0.07, 0.13, cx) * (1.0 - smoothstep(0.16, 0.23, cx)) * \
        smoothstep(-0.25, 0.25, nz) * np.clip((W[:, mi["spine"]] + W[:, mi["hips"]]*0.3) * 2.0, 0, 1)
    out[:, col["abs"]] = np.clip(abs_mask, 0, 1)
    out[:, col["obliques"]] = np.clip(obliq_mask, 0, 1)

    # Lower back / erectors: back of waist/lower ribs along spine on both sides.
    lb_y_mid = y_hip + 0.21
    lb_band = np.exp(-(((y - lb_y_mid) / 0.16) ** 4.0))
    back_gate = smoothstep(-0.1, -0.55, nz)
    lb_mask = lb_band * smoothstep(0.02, 0.05, cx) * (1.0 - smoothstep(0.13, 0.19, cx)) * back_gate * \
        np.clip((W[:, mi["spine"]] + W[:, mi["hips"]] * 0.5) * 2.0, 0, 1)
    out[:, col["lower_back"]] = np.clip(lb_mask, 0, 1)

    # Lats: broad back from waist up to armpit wrapping sides toward rib cage.
    lat_mid_y = y_hip + 0.40
    lat_band = np.exp(-(((y - lat_mid_y) / 0.21) ** 4.0))
    lat_x = smoothstep(0.05, 0.13, cx) * (1.0 - smoothstep(0.22, 0.29, cx))
    lat_side_back = smoothstep(-0.05, -0.6, nz) + 0.6 * smoothstep(0.05, 0.6, np.abs(nx))
    lats = lat_band * lat_x * np.clip(lat_side_back, 0, 1) * np.clip(chest_w + W[:, mi["spine"]] * 0.5, 0, 1.2)
    out[:, col["lats"]] = np.clip(lats, 0, 1)

    # Traps (upper trapezius) and upper back (mid trapezius/rhomboids between shoulder blades).
    trap_y = y_neck - 0.055
    trap_band = np.exp(-((np.abs(y - trap_y) / 0.105) ** 2.4))
    trap_x = (1.0 - smoothstep(0.16, 0.24, cx)) * smoothstep(0.015, 0.06, cx + 0.03)
    traps = trap_band * trap_x * smoothstep(0.15, -0.35, nz) * np.clip(chest_w * 2.0, 0, 1)
    ub_mid_y = y_sh - 0.14
    ub_band = np.exp(-(((y - ub_mid_y) / 0.15) ** 4.0))
    ub_mask = ub_band * smoothstep(0.025, 0.07, cx) * (1.0 - smoothstep(0.16, 0.24, cx)) * smoothstep(0.0, -0.5, nz) * np.clip(chest_w * 2, 0, 1)
    out[:, col["traps"]] = np.clip(traps, 0, 1)
    out[:, col["upper_back"]] = np.clip(ub_mask, 0, 1)

    # Glutes: rounded posterior hip above upper thigh, sitting on hips master weights.
    gl_y_mid = y_hip - 0.02
    gl_band = np.exp(-((np.abs(y - gl_y_mid) / 0.13) ** 2.6))
    gl_x = smoothstep(0.02, 0.09, cx) * (1.0 - smoothstep(0.20, 0.28, cx))
    gl_back = smoothstep(0.0, -0.45, nz) + 0.35 * smoothstep(0.0, -0.5, z - (P["hips"][2] - 0.05))
    hips_w = np.clip(W[:, mi["hips"]] * 1.6 + W[:, mi["thigh.L"]] * 0.2, 0, 1)
    # Restrict posterior by relative z to pelvis joint center (buttocks protrude toward -Z).
    z_rel_hip = z - P["hips"][2]
    glute_pos_gate = smoothstep(0.015, -0.035, z_rel_hip) + 0.25 * smoothstep(0.0, -0.4, nz)
    glutes = gl_band * gl_x * np.clip(glute_pos_gate, 0, 1) * hips_w
    out[:, col["glutes"]] = np.clip(glutes, 0, 1)

    return out


if __name__ == "__main__":
    main()
