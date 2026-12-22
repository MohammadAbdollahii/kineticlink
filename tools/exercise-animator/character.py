"""Character material palette & LBS bridge between PoseBuilder and StudioRenderer."""
from __future__ import annotations

import numpy as np
from engine import Rig, PoseBuilder
from renderer import StudioRenderer, VOLT


class Athlete:
    def __init__(self, rig: Rig | None = None):
        self.rig = rig if rig is not None else Rig()
        r = self.rig
        nv = len(r.pos_rest)
        mat_f = r.mat_id
        vmat = np.full(nv, 0, dtype=np.int32)
        for m in (1, 2, 3, 4):
            vs = np.unique(r.faces[mat_f == m])
            vmat[vs] = m

        self.col = np.zeros((nv, 3), dtype=np.float64)
        self.spec = np.zeros((nv, 2), dtype=np.float64)
        self.emis = np.zeros((nv, 3), dtype=np.float64)
        # Muscle glow shows on bare skin AND through compression shorts (so quads/glutes/hams glow visibly).
        self.is_skin = ((vmat == 0) | (vmat == 1)).astype(np.float32)
        self.vmat = vmat

        # Skin: warm athletic tan.
        self.col[vmat == 0] = np.array([0.56, 0.355, 0.25])
        self.spec[vmat == 0] = (0.17, 34.0)

        # Shorts (vmat 1): charcoal compression shorts with subtle volt waistband & side pip.
        s_idx = vmat == 1
        self.col[s_idx] = np.array([0.032, 0.037, 0.050])
        self.spec[s_idx] = (0.24, 34.0)
        if np.any(s_idx):
            ys = r.pos_rest[s_idx, 1]
            max_sy, min_sy = float(ys.max()), float(ys.min())
            xs = np.abs(r.pos_rest[:, 0])
            zs = r.pos_rest[:, 2]
            waist = s_idx & (r.pos_rest[:, 1] > max_sy - 0.011)
            self.col[waist] = np.array([0.30, 0.42, 0.08])
            # Subtle volt side stripe on outer thigh of shorts
            seam = s_idx & (xs > 0.212) & (r.pos_rest[:, 1] > min_sy + 0.04) & (r.pos_rest[:, 1] < max_sy - 0.03) & (np.abs(zs - 0.01) < 0.022)
            self.col[seam] = np.array([0.28, 0.38, 0.08])

        # Shoe upper (vmat 2): dark sneaker upper.
        self.col[vmat == 2] = np.array([0.030, 0.035, 0.048])
        self.spec[vmat == 2] = (0.26, 40.0)

        # Shoe sole / lower shell (vmat 3): off-white sneaker sole.
        self.col[vmat == 3] = np.array([0.45, 0.47, 0.50])
        self.spec[vmat == 3] = (0.14, 22.0)

        # Per-muscle glow boost so muscle channels with naturally lower peak vertex weights
        # (delts ~0.5, abductors ~0.35, obliques/abs concentrated) still light up clearly in volt.
        boost_map = {
            "pectorals": 1.15, "triceps": 1.5, "biceps": 1.7,
            "front_delts": 2.4, "side_delts": 2.7, "rear_delts": 2.6,
            "lats": 1.35, "traps": 1.6, "upper_back": 1.35,
            "abs": 2.2, "obliques": 2.6, "lower_back": 1.45,
            "glutes": 1.55, "quads": 1.12, "hamstrings": 1.25, "calves": 1.35, "tibialis": 1.6,
            "forearms": 1.05, "adductors": 1.2, "abductors": 2.8,
        }
        self.muscle_boost = np.array([boost_map.get(n, 1.2) for n in r.muscle_names], dtype=np.float32)

        # Hair (vmat 4): rich matte espresso.
        self.col[vmat == 4] = np.array([0.018, 0.014, 0.012])
        self.spec[vmat == 4] = (0.06, 14.0)

    def render_pose(self, pb: PoseBuilder, ren: StudioRenderer, cam_pos, cam_target,
                    primary_muscles=(), secondary_muscles=None, glow_strength=1.0,
                    prop_mesh=None, shadow_blobs=None, floor_y=0.0, floor_tint=None,
                    up_hint=(0.0, 1.0, 0.0)):
        r = self.rig
        pos, norm = pb.skin()
        act = primary_muscles if isinstance(primary_muscles, np.ndarray) else r.muscle_vector(primary_muscles, secondary_muscles)
        glow = np.zeros(len(pos), dtype=np.float32)
        raw = r.muscle_w @ (act * self.muscle_boost)
        glow[:] = np.clip(raw, 0.0, 1.25).astype(np.float32) * self.is_skin * float(glow_strength)

        if prop_mesh is not None:
            pp, pn, pc, ps, pe, pf = prop_mesh.arrays()
        else:
            pp = np.zeros((0, 3))
            pn = np.zeros((0, 3))
            pc = np.zeros((0, 3))
            ps = np.zeros((0, 2))
            pe = np.zeros((0, 3))
            pf = np.zeros((0, 3), dtype=np.int32)

        if shadow_blobs is None:
            shadow_blobs = default_shadows(pb)

        im = ren.render(cam_pos, cam_target,
                        pos, norm, self.col, self.spec, self.emis, r.faces, self.is_skin, glow,
                        pp, pn, pc, ps, pe, pf,
                        shadow_blobs, floor_y=floor_y, floor_tint=floor_tint, up_hint=up_hint)
        return im


def default_shadows(pb: PoseBuilder):
    blobs = []
    for grp, rad, st in [("hips", 0.28, 0.55), ("foot.L", 0.13, 0.65), ("foot.R", 0.13, 0.65),
                         ("chest", 0.26, 0.32), ("hand.L", 0.10, 0.35), ("hand.R", 0.10, 0.35)]:
        p = pb.pos(grp)
        blobs.append((p[0], p[2], rad, st))
    return blobs
