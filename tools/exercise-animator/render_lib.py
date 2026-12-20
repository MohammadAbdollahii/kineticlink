"""Two-pass fixed-camera frame rendering shared by previews and production loops."""
from __future__ import annotations

import numpy as np
from engine import Rig
from character import Athlete
from renderer import StudioRenderer
from scene_kit import fit_view, ground_shadows

N_FRAMES = 16


def loop_u(i: int, n: int = N_FRAMES) -> float:
    """Smooth eased parameter in [0,1] tracing 0 -> 1 -> 0 seamlessly over n frames."""
    return float(0.5 - 0.5 * np.cos(2.0 * np.pi * i / n))


def compute_camera_for_exercise(rig: Rig, fn, cam_az=None, cam_el=None, ren: StudioRenderer | None = None,
                                margin: float = 1.12):
    ren_w = ren.w if ren is not None else 400
    ren_h = ren.h if ren is not None else 320
    tan_half = ren.tan_half if ren is not None else 0.2679
    sample_ts = (0.0, 0.28, 0.55, 0.82, 1.0)
    pts_list = []
    az, el, uy, fl, tfix = cam_az, cam_el, (0.0, 1.0, 0.0), 0.0, None
    for k, st in enumerate(sample_ts):
        fs = fn(rig, st)
        if az is None:
            az, el, uy, fl, tfix = fs.cam_az, fs.cam_el, fs.up_hint, fs.floor_y, fs.target_fixed
        pos, _ = fs.ps.pb.skin()
        # Subsample body skin vertices so whole figure bounds are represented:
        pts_list.append(pos[::4])
        if fs.fit_pts is not None and len(fs.fit_pts):
            pts_list.append(np.asarray(fs.fit_pts, dtype=np.float64))
        del fs  # free prop mesh promptly
    Pall = np.concatenate(pts_list, axis=0)
    return fit_view(Pall, az, el, ren_w, ren_h, tan_half, margin=margin, up_hint=uy, target_fixed=tfix)


def render_one(rig: Rig, ath: Athlete, ren: StudioRenderer, fs, cam_pos, cam_target):
    return ath.render_pose(
        fs.ps.pb, ren, cam_pos, cam_target,
        primary_muscles=fs.primary, secondary_muscles=fs.secondary,
        glow_strength=fs.glow, prop_mesh=fs.pm,
        shadow_blobs=ground_shadows(fs.ps, fs.floor_y),
        floor_y=fs.floor_y, up_hint=fs.up_hint,
    )
