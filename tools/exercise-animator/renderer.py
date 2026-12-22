"""
Numba-accelerated perspective-correct software rasterizer with studio lighting,
per-vertex volt muscle glow, analytic studio floor + soft contact shadows,
and smooth supersampled output.
"""
from __future__ import annotations

from pathlib import Path
import math
import numpy as np
from PIL import Image, ImageDraw
from numba import njit

VOLT = np.array([0.843137, 1.0, 0.243137], dtype=np.float64)  # #D7FF3E


# Globals used by njit — pass them explicitly instead to avoid global state confusion.
# Rewrite wrapper cleanly below with explicit arrays.


@njit(cache=False, fastmath=True)
def _shade_floor_pass(img, zbuf, width, height, cam_pos, right, upc, fwd, tan_half, aspect,
                      shadow_blobs, floor_y, floor_tint):
    for py in range(height):
        pyf = py + 0.5
        ndc_y = (1.0 - pyf / height * 2.0) * tan_half
        for px in range(width):
            if zbuf[py, px] > 0.0:
                continue
            pxf = px + 0.5
            ndc_x = (pxf / width * 2.0 - 1.0) * tan_half * aspect
            dx = fwd[0] + right[0] * ndc_x + upc[0] * ndc_y
            dy = fwd[1] + right[1] * ndc_x + upc[1] * ndc_y
            dz = fwd[2] + right[2] * ndc_x + upc[2] * ndc_y
            if dy >= -1e-5:
                continue
            t = (floor_y - cam_pos[1]) / dy
            if t < 0.0:
                continue
            fx = cam_pos[0] + dx * t
            fz = cam_pos[2] + dz * t
            r2 = fx * fx + fz * fz
            spot = math.exp(-r2 / 3.2)
            base = 0.050 + 0.095 * spot
            sh = 1.0
            for bi in range(shadow_blobs.shape[0]):
                bx = shadow_blobs[bi, 0]
                bz = shadow_blobs[bi, 1]
                br = shadow_blobs[bi, 2]
                bs = shadow_blobs[bi, 3]
                d2 = (fx - bx) * (fx - bx) + (fz - bz) * (fz - bz)
                s = math.exp(-d2 / max(br * br, 1e-5)) * bs
                sh *= (1.0 - s)
            fval = base * (0.25 + 0.75 * sh)
            blend = math.exp(-r2 / 13.0)
            img[py, px, 0] = img[py, px, 0] * (1.0 - blend) + (fval * 0.98 + 0.03 * spot * floor_tint[0]) * blend
            img[py, px, 1] = img[py, px, 1] * (1.0 - blend) + (fval * 1.03 + 0.03 * spot * floor_tint[1]) * blend
            img[py, px, 2] = img[py, px, 2] * (1.0 - blend) + (fval * 1.18 + 0.03 * spot * floor_tint[2]) * blend
    return img


@njit(cache=False, fastmath=True)
def _postprocess(img):
    h, w, _ = img.shape
    out = np.empty((h, w, 3), dtype=np.uint8)
    for py in range(h):
        for px in range(w):
            for c in range(3):
                v = img[py, px, c]
                if v < 0.0:
                    v = 0.0
                if v > 0.88:
                    v = 0.88 + 0.20 * (1.0 - math.exp(-(v - 0.88) * 2.8))
                # gamma ~ 1/2.0 on linear-ish values (our shading mixes linear)
                g = math.sqrt(min(v, 1.0))
                val = int(g * 255.0 + 0.5)
                if val > 255:
                    val = 255
                out[py, px, c] = val
    return out


class StudioRenderer:
    def __init__(self, width=420, height=520, ss=2, fov_deg=34.0):
        self.w = int(width)
        self.h = int(height)
        self.ss = int(ss)
        self.fov_deg = float(fov_deg)
        self.tan_half = math.tan(math.radians(self.fov_deg) * 0.5)

    def render(self, cam_pos, target, char_pos, char_norm, char_col, char_spec,
               char_emis, char_faces, char_is_skin, char_glow,
               prop_pos, prop_norm, prop_col, prop_spec, prop_emis, prop_faces,
               shadow_blobs, floor_y=0.0, up_hint=(0.0, 1.0, 0.0), floor_tint=None):
        W, H = self.w * self.ss, self.h * self.ss
        cam_pos = np.asarray(cam_pos, dtype=np.float64)
        target = np.asarray(target, dtype=np.float64)
        up_v = np.asarray(up_hint, dtype=np.float64)
        fwd = target - cam_pos
        fwd /= np.linalg.norm(fwd)
        right = np.cross(fwd, up_v)
        if np.linalg.norm(right) < 1e-6:
            right = np.cross(fwd, np.array([0.0, 0.0, 1.0]))
        right /= np.linalg.norm(right)
        upc = np.cross(right, fwd)
        upc /= np.linalg.norm(upc)
        aspect = W / H

        # Pack meshes into one flat array set (prop faces offset by char vertex count)
        ncp = len(char_pos)
        pos = np.concatenate([char_pos, prop_pos], axis=0) if len(prop_pos) else char_pos
        nrm = np.concatenate([char_norm, prop_norm], axis=0) if len(prop_norm) else char_norm
        col = np.concatenate([char_col, prop_col], axis=0) if len(prop_col) else char_col
        spec = np.concatenate([char_spec, prop_spec], axis=0) if len(prop_spec) else char_spec
        emis = np.concatenate([char_emis, prop_emis], axis=0) if len(prop_emis) else char_emis
        if len(prop_faces):
            faces = np.concatenate([char_faces, prop_faces + ncp], axis=0)
        else:
            faces = char_faces

        is_skin = np.concatenate([char_is_skin, np.zeros(len(prop_pos), dtype=np.float32)]) if len(prop_pos) else char_is_skin
        glow = np.concatenate([char_glow, np.zeros(len(prop_pos), dtype=np.float32)]) if len(prop_pos) else char_glow
        vtype = is_skin.astype(np.float32)

        # Fill background gradient quickly on a 2D array using numpy then hand to raster (or let njit overwrite)
        # Use an initial black image; we fill bg in a tiny helper before raster? Instead pass bg into raster.
        img = np.zeros((H, W, 3), dtype=np.float32)
        # Pre-fill sky gradient
        t = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
        band = np.exp(-(((t - 0.36) / 0.38) ** 2)).astype(np.float32)
        img[:, :, 0] = 0.014 + 0.028 * band
        img[:, :, 1] = 0.019 + 0.036 * band
        img[:, :, 2] = 0.030 + 0.052 * band

        # Call a raster function that only writes into zbuf-covered pixels & keeps pre-filled img!
        # Reuse `_raster_scene` replaced by `_raster_only` below.
        zbuf = _raster_only(W, H, cam_pos, right, upc, fwd, self.tan_half, aspect,
                            pos, nrm, col, spec, emis, faces, vtype, glow, img)
        shadow_arr = np.asarray(shadow_blobs, dtype=np.float64).reshape(-1, 4)
        ft = np.asarray(floor_tint if floor_tint is not None else VOLT, dtype=np.float64)
        _shade_floor_pass(img, zbuf, W, H, cam_pos, right, upc, fwd, self.tan_half, aspect,
                          shadow_arr, float(floor_y), ft)
        rgb = _postprocess(img)
        im = Image.fromarray(rgb, mode="RGB")
        if self.ss != 1:
            im = im.resize((self.w, self.h), Image.Resampling.LANCZOS)
        return im


@njit(cache=False, fastmath=True)
def _raster_only(width, height, cam_pos, right, upc, fwd, tan_half, aspect,
                 pos, normals, vcols, vspec, vemis, faces, vtype, glow_colors, img):
    zbuf = np.zeros((height, width), dtype=np.float32)
    l1x, l1y, l1z = -0.39, 0.73, 0.57
    l2x, l2y, l2z = 0.89, 0.33, 0.31
    lrx, lry, lrz = 0.2, 0.75, -0.63

    nfaces = faces.shape[0]
    for fi in range(nfaces):
        i0 = faces[fi, 0]
        i1 = faces[fi, 1]
        i2 = faces[fi, 2]
        vx0 = pos[i0, 0] - cam_pos[0]
        vy0 = pos[i0, 1] - cam_pos[1]
        vz0 = pos[i0, 2] - cam_pos[2]
        z0 = vx0 * fwd[0] + vy0 * fwd[1] + vz0 * fwd[2]
        if z0 < 0.08:
            continue
        vx1 = pos[i1, 0] - cam_pos[0]
        vy1 = pos[i1, 1] - cam_pos[1]
        vz1 = pos[i1, 2] - cam_pos[2]
        z1 = vx1 * fwd[0] + vy1 * fwd[1] + vz1 * fwd[2]
        if z1 < 0.08:
            continue
        vx2 = pos[i2, 0] - cam_pos[0]
        vy2 = pos[i2, 1] - cam_pos[1]
        vz2 = pos[i2, 2] - cam_pos[2]
        z2 = vx2 * fwd[0] + vy2 * fwd[1] + vz2 * fwd[2]
        if z2 < 0.08:
            continue

        sx0 = ((vx0 * right[0] + vy0 * right[1] + vz0 * right[2]) / (z0 * tan_half * aspect) + 1.0) * 0.5 * width
        sy0 = (1.0 - (vx0 * upc[0] + vy0 * upc[1] + vz0 * upc[2]) / (z0 * tan_half)) * 0.5 * height
        sx1 = ((vx1 * right[0] + vy1 * right[1] + vz1 * right[2]) / (z1 * tan_half * aspect) + 1.0) * 0.5 * width
        sy1 = (1.0 - (vx1 * upc[0] + vy1 * upc[1] + vz1 * upc[2]) / (z1 * tan_half)) * 0.5 * height
        sx2 = ((vx2 * right[0] + vy2 * right[1] + vz2 * right[2]) / (z2 * tan_half * aspect) + 1.0) * 0.5 * width
        sy2 = (1.0 - (vx2 * upc[0] + vy2 * upc[1] + vz2 * upc[2]) / (z2 * tan_half)) * 0.5 * height

        minx = max(0, int(math.floor(min(sx0, min(sx1, sx2)))))
        maxx = min(width - 1, int(math.ceil(max(sx0, max(sx1, sx2)))))
        miny = max(0, int(math.floor(min(sy0, min(sy1, sy2)))))
        maxy = min(height - 1, int(math.ceil(max(sy0, max(sy1, sy2)))))
        if minx > maxx or miny > maxy:
            continue
        area = (sx1 - sx0) * (sy2 - sy0) - (sy1 - sy0) * (sx2 - sx0)
        if abs(area) < 1e-8:
            continue
        inv_area = 1.0 / area
        iz0, iz1, iz2 = 1.0 / z0, 1.0 / z1, 1.0 / z2

        c0r, c0g, c0b = vcols[i0, 0], vcols[i0, 1], vcols[i0, 2]
        c1r, c1g, c1b = vcols[i1, 0], vcols[i1, 1], vcols[i1, 2]
        c2r, c2g, c2b = vcols[i2, 0], vcols[i2, 1], vcols[i2, 2]
        n0x, n0y, n0z = normals[i0, 0], normals[i0, 1], normals[i0, 2]
        n1x, n1y, n1z = normals[i1, 0], normals[i1, 1], normals[i1, 2]
        n2x, n2y, n2z = normals[i2, 0], normals[i2, 1], normals[i2, 2]
        sp0x, sp0y = vspec[i0, 0], vspec[i0, 1]
        sp1x, sp1y = vspec[i1, 0], vspec[i1, 1]
        sp2x, sp2y = vspec[i2, 0], vspec[i2, 1]
        e0x, e0y, e0z = vemis[i0, 0], vemis[i0, 1], vemis[i0, 2]
        e1x, e1y, e1z = vemis[i1, 0], vemis[i1, 1], vemis[i1, 2]
        e2x, e2y, e2z = vemis[i2, 0], vemis[i2, 1], vemis[i2, 2]
        t0, t1, t2 = vtype[i0], vtype[i1], vtype[i2]
        g0, g1, g2 = glow_colors[i0], glow_colors[i1], glow_colors[i2]

        for py in range(miny, maxy + 1):
            pyf = py + 0.5
            for px in range(minx, maxx + 1):
                pxf = px + 0.5
                w0 = ((sx1 - pxf) * (sy2 - pyf) - (sy1 - pyf) * (sx2 - pxf)) * inv_area
                w1 = ((sx2 - pxf) * (sy0 - pyf) - (sy2 - pyf) * (sx0 - pxf)) * inv_area
                w2 = 1.0 - w0 - w1
                if w0 < -1e-4 or w1 < -1e-4 or w2 < -1e-4:
                    continue
                if w0 < 0.0:
                    w0 = 0.0
                if w1 < 0.0:
                    w1 = 0.0
                if w2 < 0.0:
                    w2 = 0.0
                iz = w0 * iz0 + w1 * iz1 + w2 * iz2
                if iz <= zbuf[py, px]:
                    continue
                l0 = w0 * iz0 / iz
                l1 = w1 * iz1 / iz
                l2 = w2 * iz2 / iz
                z_view = 1.0 / iz

                ndc_x = (pxf / width * 2.0 - 1.0) * tan_half * aspect
                ndc_y = (1.0 - pyf / height * 2.0) * tan_half
                dirx = fwd[0] + right[0] * ndc_x + upc[0] * ndc_y
                diry = fwd[1] + right[1] * ndc_x + upc[1] * ndc_y
                dirz = fwd[2] + right[2] * ndc_x + upc[2] * ndc_y
                ray_dot_fwd = fwd[0] * dirx + fwd[1] * diry + fwd[2] * dirz
                tt = z_view / (ray_dot_fwd if ray_dot_fwd > 1e-6 else 1e-6)
                pwx = cam_pos[0] + dirx * tt
                pwy = cam_pos[1] + diry * tt
                pwz = cam_pos[2] + dirz * tt

                nx = n0x * l0 + n1x * l1 + n2x * l2
                ny = n0y * l0 + n1y * l1 + n2y * l2
                nz = n0z * l0 + n1z * l1 + n2z * l2
                nl = math.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
                nx /= nl
                ny /= nl
                nz /= nl

                vvx = cam_pos[0] - pwx
                vvy = cam_pos[1] - pwy
                vvz = cam_pos[2] - pwz
                vl = math.sqrt(vvx * vvx + vvy * vvy + vvz * vvz) + 1e-12
                vvx /= vl
                vvy /= vl
                vvz /= vl
                if nx * vvx + ny * vvy + nz * vvz < 0.0:
                    nx = -nx
                    ny = -ny
                    nz = -nz

                nl1 = nx * l1x + ny * l1y + nz * l1z
                if nl1 < 0.0:
                    nl1 = 0.0
                nl2 = nx * l2x + ny * l2y + nz * l2z
                if nl2 < 0.0:
                    nl2 = 0.0
                nlr = nx * lrx + ny * lry + nz * lrz
                if nlr < 0.0:
                    nlr = 0.0

                amb = 0.16 + 0.12 * (0.5 + 0.5 * ny)
                diff_r = amb * 0.95 + nl1 * 0.95 + nl2 * 0.26 + nlr * 0.28
                diff_g = amb * 1.00 + nl1 * 0.98 + nl2 * 0.32 + nlr * 0.30
                diff_b = amb * 1.12 + nl1 * 1.00 + nl2 * 0.44 + nlr * 0.38

                spec_s = l0 * sp0x + l1 * sp1x + l2 * sp2x
                spec_p = l0 * sp0y + l1 * sp1y + l2 * sp2y
                h1x, h1y, h1z = l1x + vvx, l1y + vvy, l1z + vvz
                hl = math.sqrt(h1x * h1x + h1y * h1y + h1z * h1z) + 1e-12
                nh = (nx * h1x + ny * h1y + nz * h1z) / hl
                spec = 0.0
                if nh > 0.0 and spec_s > 0.001:
                    spec = (nh ** spec_p) * spec_s

                cr = c0r * l0 + c1r * l1 + c2r * l2
                cg = c0g * l0 + c1g * l1 + c2g * l2
                cb = c0b * l0 + c1b * l1 + c2b * l2

                or_ = cr * diff_r + spec + e0x * l0 + e1x * l1 + e2x * l2
                og = cg * diff_g + spec + e0y * l0 + e1y * l1 + e2y * l2
                ob = cb * diff_b + spec + e0z * l0 + e1z * l1 + e2z * l2

                gv = t0 * g0 * l0 + t1 * g1 * l1 + t2 * g2 * l2
                if gv > 0.0:
                    gcl = gv if gv < 1.0 else 1.0
                    blend = 0.78 * (gcl ** 0.85)
                    k = 1.0 - blend
                    diff_avg = (diff_r + diff_g + diff_b) * 0.333333
                    lit = 0.42 + 0.95 * diff_avg
                    # Volt target lit by muscle's own surface normal so striations & shading show through:
                    vr = (0.80 + 0.10 * gcl) * lit
                    vg = (1.02 + 0.16 * gcl) * lit
                    vb = 0.08 * lit
                    or_ = or_ * k + vr * blend + 0.035 * gcl
                    og = og * k + vg * blend + 0.055 * gcl
                    ob = ob * k + vb * blend

                zbuf[py, px] = iz
                img[py, px, 0] = or_
                img[py, px, 1] = og
                img[py, px, 2] = ob
    return zbuf


def add_motion_arrow(sm, points, radius=0.009, color=None, emis_strength=0.95):
    """Adds a smooth emissive volt motion arrow through `points` to SceneMesh `sm`."""
    import props as P
    if color is None:
        color = np.array([0.843, 1.0, 0.243]) * emis_strength
    pts = [np.asarray(p, dtype=np.float64) for p in points]
    if len(pts) < 2:
        return
    dense = []
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        for k in range(8):
            t = k / 8.0
            t2, t3 = t * t, t * t * t
            pt = 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
            dense.append(pt)
    dense.append(pts[-1])
    for i in range(len(dense) - 1):
        sm.cylinder(dense[i], dense[i + 1], radius, radius, segs=10, col=color, spec=(0.0, 1.0), side_emis=color * 0.85)
    # Cone head along tangent at end
    tip = dense[-1]
    tangent = P.normalize(dense[-1] - dense[-3] if len(dense) >= 3 else pts[-1] - pts[0])
    base_c = tip - tangent * 0.065
    # Cone via frustum cylinder from radius 0 to head_r reversed so wide base is back
    sm.cylinder(tip, base_c, 0.004, 0.028, segs=16, col=color, spec=(0.0, 1.0), side_emis=color * 0.85)
