#!/usr/bin/env python3
"""Render all 136 KineticLink 3D exercise loops into `public/exercises/` as seamless looping animated WebP.

Usage:
  PYTHONPATH=/tmp/klanim-py python3 tools/exercise-animator/render_all.py
  PYTHONPATH=/tmp/klanim-py python3 tools/exercise-animator/render_all.py --only 64-96,120

Outputs:
  - `public/exercises/<slug>.webp`         (exactly one animated WebP per exercise, loop=0, N_FRAMES frames
                                            driven by `loop_u(i, N_FRAMES)` -> smooth 0 -> 1 -> 0 rep loop)
  - `assets/exercise-keyframes/<slug>-start.png` and `<slug>-peak.png` (t=0 and t=1 keyframes)
  - `tools/exercise-animator/build/render-manifest.json` (index/name/slug/file metadata for integration)
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parents[1]
sys.path.insert(0, str(ROOT))

from engine import Rig
from character import Athlete
from renderer import StudioRenderer
from render_lib import compute_camera_for_exercise, render_one, loop_u, N_FRAMES

REN_W, REN_H, REN_SS = 480, 384, 2
FRAME_DURATION_MS = 90  # 16 frames * 90ms = 1.44s per rep cycle (matches 8 * 180ms reference loop pace)

_EX_LIST = None
_MAP = None


def build_map():
    global _MAP, _EX_LIST
    import fam1_chest_back as m1
    import fam2_delts_arms as m2
    import fam3_legs as m3
    import fam4_core_cardio_mob as m4
    _EX_LIST = json.loads((ROOT / "build" / "exercises.json").read_text(encoding="utf-8"))
    _MAP = {}
    for fam in (m1.FAM1, m2.FAM2, m3.FAM3, m4.FAM4):
        for k, v in fam.items():
            if k in _MAP:
                raise RuntimeError(f"Duplicate exercise index {k}")
            _MAP[k] = v
    expected = set(range(len(_EX_LIST)))
    if set(_MAP.keys()) != expected:
        missing = sorted(expected - set(_MAP.keys()))
        extra = sorted(set(_MAP.keys()) - expected)
        raise RuntimeError(f"Exercise family keys incomplete: missing={missing}, extra={extra}")
    return _MAP, _EX_LIST


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    if not s:
        raise ValueError(f"Empty slug for {text!r}")
    return s


_R, _ATH, _REN = None, None, None
_OUT_DIR = None
_KF_DIR = None


def _init_worker(out_dir: str, kf_dir: str):
    global _R, _ATH, _REN, _OUT_DIR, _KF_DIR, _MAP, _EX_LIST
    build_map()
    _R = Rig()
    _ATH = Athlete(_R)
    _REN = StudioRenderer(REN_W, REN_H, ss=REN_SS, fov_deg=30.0)
    _OUT_DIR = Path(out_dir)
    _KF_DIR = Path(kf_dir)


def _work(idx: int):
    t0 = time.time()
    e = _EX_LIST[idx]
    fn = _MAP[idx]
    slug = slugify(e["englishName"])
    cam_pos, cam_target = compute_camera_for_exercise(_R, fn, ren=_REN, margin=1.12)
    frames = []
    for fi in range(N_FRAMES):
        u = loop_u(fi, N_FRAMES)
        im = render_one(_R, _ATH, _REN, fn(_R, u), cam_pos, cam_target).convert("RGB")
        frames.append(im)
    # Sanity: first frame at t=0 and middle frame at t=1 in loop_u:
    kf_mid_idx = N_FRAMES // 2
    assert abs(loop_u(0, N_FRAMES) - 0.0) < 1e-9 and abs(loop_u(kf_mid_idx, N_FRAMES) - 1.0) < 1e-9

    webp_path = _OUT_DIR / f"{slug}.webp"
    tmp_path = _OUT_DIR / f".tmp-{idx:03d}-{slug}.webp"
    frames[0].save(
        tmp_path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_DURATION_MS,
        loop=0,
        quality=85,
        method=4,
    )
    os.replace(tmp_path, webp_path)

    kf_start = _KF_DIR / f"{slug}-start.png"
    kf_peak = _KF_DIR / f"{slug}-peak.png"
    frames[0].save(kf_start, format="PNG", optimize=True)
    frames[kf_mid_idx].save(kf_peak, format="PNG", optimize=True)

    sz = webp_path.stat().st_size
    if sz <= 0 or not kf_start.exists() or not kf_peak.exists():
        raise RuntimeError(f"Output files missing/empty for index {idx}")
    return idx, slug, sz, time.time() - t0


def parse_indices(spec: str, max_index: int) -> list[int]:
    inds = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-")
            inds.extend(range(int(a), int(b) + 1))
        else:
            inds.append(int(part))
    inds = sorted(set(inds))
    for i in inds:
        if i < 0 or i > max_index:
            raise ValueError(f"Exercise index {i} outside 0..{max_index}")
    return inds


def main():
    ap = argparse.ArgumentParser(description="Render 136 3D exercise loops to public/exercises/")
    ap.add_argument("--only", default="all", help="'all' or comma/range spec like 0-63,70,120")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--out", default=str(REPO_ROOT / "public" / "exercises"))
    ap.add_argument("--keyframes", default=str(REPO_ROOT / "assets" / "exercise-keyframes"))
    args = ap.parse_args()

    _, ex_list = build_map()
    n_total = len(ex_list)
    slugs = [slugify(e["englishName"]) for e in ex_list]
    assert len(set(slugs)) == n_total, "English-name slugs must be unique!"
    inds = list(range(n_total)) if args.only == "all" else parse_indices(args.only, n_total - 1)

    out_dir = Path(args.out)
    kf_dir = Path(args.keyframes)
    out_dir.mkdir(parents=True, exist_ok=True)
    kf_dir.mkdir(parents=True, exist_ok=True)

    t_start = time.time()
    print(f"Rendering {len(inds)} exercises ({REN_W}x{REN_H}, ss={REN_SS}, {N_FRAMES} frames loop 0->1->0, "
          f"{FRAME_DURATION_MS}ms/frame) with {args.workers} workers...", flush=True)
    ctx = mp.get_context("fork")
    results = {}
    done = 0
    with ctx.Pool(args.workers, initializer=_init_worker, initargs=(str(out_dir), str(kf_dir))) as pool:
        for idx, slug, sz, dt in pool.imap_unordered(_work, inds):
            results[idx] = (slug, sz)
            done += 1
            print(f"[{done:3d}/{len(inds):3d}] idx={idx:3d} {slug}.webp {sz/1024:5.1f} KB ({dt:.1f}s)", flush=True)

    # Verify rendered outputs on disk:
    for idx in inds:
        slug, sz = results[idx]
        fp = out_dir / f"{slug}.webp"
        assert fp.exists() and fp.stat().st_size == sz and sz > 0, f"Bad webp {fp}"
        with Image.open(fp) as im:
            assert getattr(im, "n_frames", 1) == N_FRAMES, f"Frame count mismatch in {fp}"

    # Manifest covering all 136 catalogue entries (plus which files were rendered in this run):
    manifest = []
    for idx, e in enumerate(ex_list):
        slug = slugify(e["englishName"])
        fp = out_dir / f"{slug}.webp"
        manifest.append({
            "index": idx,
            "name": e["name"],
            "englishName": e["englishName"],
            "muscle": e.get("muscle", ""),
            "equipment": e.get("equipment", ""),
            "slug": slug,
            "webp": f"exercises/{slug}.webp",
            "webpRendered": fp.exists() and fp.stat().st_size > 0,
            "keyframeStart": f"{slug}-start.png",
            "keyframePeak": f"{slug}-peak.png",
            "frames": N_FRAMES,
            "frameDurationMs": FRAME_DURATION_MS,
            "loop": True,
        })
    manifest_path = ROOT / "build" / "render-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    rendered_files = [f for f in out_dir.iterdir() if f.is_file() and not f.name.startswith(".")]
    dt_total = time.time() - t_start
    print(f"Manifest: {manifest_path}", flush=True)
    print(f"public/exercises files on disk: {len(rendered_files)} (expected {n_total if args.only=='all' else len(inds)} rendered)", flush=True)
    if args.only == "all":
        assert len(rendered_files) == n_total, f"Expected exactly {n_total} files in {out_dir}, found {len(rendered_files)}"
    print(f"ALL_DONE_OK in {dt_total:.1f}s", flush=True)


if __name__ == "__main__":
    main()
