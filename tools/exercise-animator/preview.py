"""Render side-by-side (t=0, t=1) contact sheets for batches of exercise recipes.
Usage:
  PYTHONPATH=/tmp/klanim-py python3 tools/exercise-animator/preview.py FAM1 0-30 out_prefix
"""
from __future__ import annotations

import sys
import time
from pathlib import Path
import multiprocessing as mp
import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from engine import Rig
from character import Athlete
from renderer import StudioRenderer
from render_lib import compute_camera_for_exercise, render_one

_MOD_MAPS = {}


def _maps():
    global _MOD_MAPS
    if not _MOD_MAPS:
        import fam1_chest_back as m1
        _MOD_MAPS.update(m1.FAM1)
        try:
            import fam2_delts_arms as m2
            _MOD_MAPS.update(m2.FAM2)
        except ImportError:
            pass
        try:
            import fam3_legs as m3
            _MOD_MAPS.update(m3.FAM3)
        except ImportError:
            pass
        try:
            import fam4_core_cardio_mob as m4
            _MOD_MAPS.update(m4.FAM4)
        except ImportError:
            pass
    return _MOD_MAPS


_EX = None
_MAP = None
TW, TH = 320, 256


def _init_worker():
    global _EX, _MAP
    r = Rig()
    _EX = (r, Athlete(r), StudioRenderer(TW, TH, ss=2, fov_deg=30.0))
    _MAP = _maps()


def _render_pair(idx):
    r, ath, ren = _EX
    fn = _MAP[idx]
    t0 = time.time()
    try:
        cam_pos, cam_target = compute_camera_for_exercise(r, fn, ren=ren, margin=1.12)
        im0 = render_one(rig=r, ath=ath, ren=ren, fs=fn(r, 0.0), cam_pos=cam_pos, cam_target=cam_target)
        im1 = render_one(rig=r, ath=ath, ren=ren, fs=fn(r, 1.0), cam_pos=cam_pos, cam_target=cam_target)
        # Also check IK/mesh sanity at 0.5:
        fs_mid = fn(r, 0.5)
        pos_mid, _ = fs_mid.ps.pb.skin()
        n_nan = int(np.isnan(pos_mid).sum())
        return idx, im0, im1, time.time() - t0, ""
    except Exception as e:
        import traceback
        return idx, None, None, time.time() - t0, traceback.format_exc(limit=4)


def main():
    spec = sys.argv[1]  # e.g. 0-30 or 0,1,5
    out_prefix = sys.argv[2] if len(sys.argv) > 2 else "/tmp/kl-anim/prev"
    inds = []
    for part in spec.split(","):
        if "-" in part:
            a, b = part.split("-")
            inds.extend(range(int(a), int(b) + 1))
        else:
            inds.append(int(part))
    _maps()
    t0 = time.time()
    ctx = mp.get_context("fork")
    res = {}
    with ctx.Pool(2, initializer=_init_worker) as pool:
        for idx, im0, im1, dt, err in pool.imap_unordered(_render_pair, inds):
            res[idx] = (im0, im1, err)
            print(f"[{idx:3d}] {dt:.2f}s {'ERR' if err else 'ok'}", flush=True)
            if err:
                print(err, flush=True)
    # Pack sheets of up to 18 exercises each: 18 * 2 = 36 tiles (6 cols x 6 rows) at 320x256 -> 1920x1632
    labels = json_labels()
    chunk = 18
    for ci in range(0, len(inds), chunk):
        sub = inds[ci:ci + chunk]
        cols = 6
        rows = int(np.ceil(len(sub) * 2 / cols))
        sheet = Image.new("RGB", (cols * TW, rows * (TH + 20)), (12, 15, 22))
        d = ImageDraw.Draw(sheet)
        slot = 0
        for idx in sub:
            im0, im1, err = res[idx]
            lab = labels.get(idx, str(idx))
            for k, (im, tag) in enumerate(((im0, "t0"), (im1, "t1"))):
                x = (slot % cols) * TW
                y = (slot // cols) * (TH + 20)
                if im is not None:
                    sheet.paste(im, (x, y + 20))
                else:
                    d.rectangle([x, y + 20, x + TW - 1, y + TH - 1], fill=(80, 20, 20))
                d.text((x + 4, y + 4), f"{idx} {lab[:20]} {tag}", fill=(215, 255, 62))
                slot += 1
        outp = f"{out_prefix}_{ci//chunk}.png"
        sheet.save(outp)
        print("saved", outp, flush=True)
    print(f"Total elapsed {time.time() - t0:.1f}s", flush=True)


def json_labels():
    import json
    ex = json.load(open(ROOT / "build" / "exercises.json"))
    return {i: e["englishName"] for i, e in enumerate(ex)}


if __name__ == "__main__":
    main()
