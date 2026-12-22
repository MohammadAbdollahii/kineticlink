"""Parametric 3D gym equipment, cables and studio set meshes (all original code)."""
from __future__ import annotations

import numpy as np

V3 = np.ndarray


def normalize(v, fallback=(0.0, 0.0, 1.0)):
    v = np.asarray(v, dtype=np.float64)
    n = np.linalg.norm(v)
    if n < 1e-9:
        return np.asarray(fallback, dtype=np.float64)
    return v / n


def basis_from_axis(axis: np.ndarray, up_hint=(0.0, 1.0, 0.0)) -> np.ndarray:
    """Returns orthonormal matrix whose column 2 (Z) aligns with `axis`."""
    Z = normalize(axis)
    up = np.asarray(up_hint, dtype=np.float64)
    X = np.cross(up, Z)
    if np.linalg.norm(X) < 1e-5:
        X = np.cross(np.array([1.0, 0.0, 0.0]), Z)
    X = normalize(X)
    Y = np.cross(Z, X)
    return np.column_stack([X, Y, Z])


class SceneMesh:
    def __init__(self):
        self.P = []
        self.N = []
        self.C = []
        self.S = []
        self.E = []
        self.F = []
        self.nv = 0

    def add_mesh(self, verts, normals, faces, col, spec=(0.2, 32.0), emis=None):
        verts = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
        normals = np.asarray(normals, dtype=np.float64).reshape(-1, 3)
        faces = np.asarray(faces, dtype=np.int32).reshape(-1, 3)
        nv = len(verts)
        col = np.asarray(col, dtype=np.float64)
        if col.ndim == 1:
            col = np.tile(col, (nv, 1))
        spec = np.asarray(spec, dtype=np.float64)
        if spec.ndim == 1:
            spec = np.tile(spec, (nv, 1))
        if emis is None:
            emis = np.zeros((nv, 3), dtype=np.float64)
        else:
            emis = np.asarray(emis, dtype=np.float64)
            if emis.ndim == 1:
                emis = np.tile(emis, (nv, 1))
        self.P.append(verts)
        self.N.append(normals)
        self.C.append(col)
        self.S.append(spec)
        self.E.append(emis)
        self.F.append(faces + self.nv)
        self.nv += nv

    def box(self, center, half, col, rot=None, spec=(0.15, 24.0), emis_faces=None):
        hx, hy, hz = half
        # 6 faces with crisp outward normals
        faces_def = [
            ((1, 0, 0), [(hx, -hy, -hz), (hx, -hy, hz), (hx, hy, hz), (hx, hy, -hz)]),
            ((-1, 0, 0), [(-hx, -hy, hz), (-hx, -hy, -hz), (-hx, hy, -hz), (-hx, hy, hz)]),
            ((0, 1, 0), [(-hx, hy, -hz), (hx, hy, -hz), (hx, hy, hz), (-hx, hy, hz)]),
            ((0, -1, 0), [(-hx, -hy, hz), (hx, -hy, hz), (hx, -hy, -hz), (-hx, -hy, -hz)]),
            ((0, 0, 1), [(hx, -hy, hz), (-hx, -hy, hz), (-hx, hy, hz), (hx, hy, hz)]),
            ((0, 0, -1), [(-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz)]),
        ]
        center = np.asarray(center, dtype=np.float64)
        R = np.eye(3) if rot is None else np.asarray(rot, dtype=np.float64)
        V = []
        N = []
        F = []
        for fi, (n, quad) in enumerate(faces_def):
            base = len(V)
            for q in quad:
                p = center + R @ np.asarray(q)
                V.append(p)
                N.append(R @ np.asarray(n))
            F.extend([(base, base + 1, base + 2), (base, base + 2, base + 3)])
        self.add_mesh(V, N, F, col, spec)

    def cylinder(self, p0, p1, r0: float, r1: float | None = None, segs: int = 20,
                 col=(0.5, 0.5, 0.5), spec=(0.4, 48.0), cap_col=None, side_emis=None):
        if r1 is None:
            r1 = r0
        p0 = np.asarray(p0, dtype=np.float64)
        p1 = np.asarray(p1, dtype=np.float64)
        axis = p1 - p0
        L = np.linalg.norm(axis)
        if L < 1e-6:
            return
        B = basis_from_axis(axis)
        # Cylinder axis along local Z of basis B, mapped into world.
        V, N, F = [], [], []
        # Side vertices (2 rings)
        for ring, (center, rad) in enumerate(((p0, r0), (p1, r1))):
            for i in range(segs):
                a = 2.0 * np.pi * i / segs
                nx, ny = np.cos(a), np.sin(a)
                p_local = B[:, 0] * (nx * rad) + B[:, 1] * (ny * rad)
                V.append(center + p_local)
                slope = (r0 - r1) / L
                n_local = B[:, 0] * nx + B[:, 1] * ny + B[:, 2] * slope
                N.append(normalize(n_local))
        for i in range(segs):
            j = (i + 1) % segs
            a0, a1 = i, j
            b0, b1 = segs + i, segs + j
            # Orient outward: p(a0) -> p(b0) etc.; check with radial normal -> two tris each.
            F.append((a0, b0, b1))
            F.append((a0, b1, a1))
        # Caps as center + ring copies with flat normals
        for cap_idx, (center, rad, sign) in enumerate(((p0, r0, -1.0), (p1, r1, 1.0))):
            base = len(V)
            nrm = B[:, 2] * sign
            V.append(center)
            N.append(nrm)
            for i in range(segs):
                a = 2.0 * np.pi * i / segs
                V.append(center + B[:, 0] * (np.cos(a) * rad) + B[:, 1] * (np.sin(a) * rad))
                N.append(nrm)
            for i in range(segs):
                j = (i + 1) % segs
                if sign > 0:
                    F.append((base, base + 1 + i, base + 1 + j))
                else:
                    F.append((base, base + 1 + j, base + 1 + i))
        # Colors (support cap_col distinct)
        if cap_col is not None:
            cols = np.zeros((len(V), 3))
            side_cnt = 2 * segs
            cols[:side_cnt] = np.asarray(col)
            cols[side_cnt:] = np.asarray(cap_col)
        else:
            cols = col
        self.add_mesh(V, N, F, cols, spec, side_emis)

    def tube(self, points, radius: float, col, spec=(0.35, 48.0), segs: int = 10):
        pts = [np.asarray(p, dtype=np.float64) for p in points]
        for i in range(len(pts) - 1):
            self.cylinder(pts[i], pts[i + 1], radius, radius, segs=segs, col=col, spec=spec)

    def sphere(self, center, radius: float, col, spec=(0.2, 28.0), lat: int = 12, lon: int = 20, scale=(1.0, 1.0, 1.0), rot=None):
        center = np.asarray(center, dtype=np.float64)
        R = np.eye(3) if rot is None else np.asarray(rot)
        scale = np.asarray(scale, dtype=np.float64)
        V, N, F = [], [], []
        for i in range(lat + 1):
            th = np.pi * i / lat
            for j in range(lon):
                ph = 2.0 * np.pi * j / lon
                u = np.array([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)])
                V.append(center + R @ (u * scale * radius))
                N.append(normalize(R @ (u / np.maximum(scale, 1e-4))))
        for i in range(lat):
            for j in range(lon):
                j2 = (j + 1) % lon
                a, b = i * lon + j, i * lon + j2
                c, d = (i + 1) * lon + j, (i + 1) * lon + j2
                F.append((a, b, d))
                F.append((a, d, c))
        self.add_mesh(V, N, F, col, spec)

    def torus(self, center, axis, major_r: float, minor_r: float, col, spec=(0.5, 64.0), n_major: int = 32, n_minor: int = 10):
        center = np.asarray(center, dtype=np.float64)
        B = basis_from_axis(axis)
        V, N, F = [], [], []
        for i in range(n_major):
            a = 2.0 * np.pi * i / n_major
            radial = np.cos(a) * B[:, 0] + np.sin(a) * B[:, 1]
            ring_c = center + radial * major_r
            for j in range(n_minor):
                b = 2.0 * np.pi * j / n_minor
                nrm = np.cos(b) * radial + np.sin(b) * B[:, 2]
                V.append(ring_c + nrm * minor_r)
                N.append(nrm)
        for i in range(n_major):
            i2 = (i + 1) % n_major
            for j in range(n_minor):
                j2 = (j + 1) % n_minor
                a, b = i * n_minor + j, i * n_minor + j2
                c, d = i2 * n_minor + j, i2 * n_minor + j2
                F.append((a, c, d))
                F.append((a, d, b))
        self.add_mesh(V, N, F, col, spec)

    def arrays(self):
        if not self.P:
            return (np.zeros((0, 3)), np.zeros((0, 3)), np.zeros((0, 3)),
                    np.zeros((0, 2)), np.zeros((0, 3)), np.zeros((0, 3), dtype=np.int32))
        return (np.concatenate(self.P), np.concatenate(self.N), np.concatenate(self.C),
                np.concatenate(self.S), np.concatenate(self.E), np.concatenate(self.F))


# Palette of equipment materials (sRGB 0..1)
COL_BAR = (0.56, 0.60, 0.66)
COL_BAR_DARK = (0.30, 0.34, 0.40)
COL_PLATE = (0.095, 0.11, 0.135)
COL_PLATE_RIM = (0.26, 0.29, 0.34)
COL_RUBBER = (0.075, 0.085, 0.105)
COL_PAD = (0.11, 0.13, 0.165)
COL_FRAME = (0.17, 0.20, 0.25)
COL_CABLE = (0.45, 0.49, 0.55)
COL_BAND = (0.16, 0.32, 0.28)
VOLT = np.array([0.76, 1.0, 0.22])
SPEC_METAL = (0.65, 70.0)
SPEC_RUBBER = (0.12, 18.0)
SPEC_PAD = (0.14, 20.0)


def add_barbell(mesh: SceneMesh, center, axis, half_len=1.1, plate_r=0.215, plate_t=0.045,
               plate_offsets=(0.68, 0.735, 0.79), collar_at=0.64, plates=True):
    axis = normalize(axis)
    center = np.asarray(center, dtype=np.float64)
    # Shaft slightly thicker sleeves at ends
    mesh.cylinder(center - axis * half_len, center + axis * half_len, 0.010, 0.010, segs=20, col=COL_BAR, spec=SPEC_METAL)
    # Inner collars (metal hubs), always inside shaft ends
    collar_at = min(float(collar_at), float(half_len) - 0.035)
    collar_at = max(0.12, collar_at)
    plate_offsets = tuple(o for o in plate_offsets if 0.0 < o < float(half_len) - 0.035)
    for sgn in (-1.0, 1.0):
        c0 = center + axis * (sgn * collar_at)
        c1 = center + axis * (sgn * (collar_at + 0.025))
        mesh.cylinder(c0, c1, 0.027, 0.027, segs=20, col=COL_BAR_DARK, spec=SPEC_METAL)
    if plates:
        for sgn in (-1.0, 1.0):
            for i, off in enumerate(plate_offsets):
                mid = center + axis * (sgn * off)
                p0 = mid - axis * (plate_t * 0.5)
                p1 = mid + axis * (plate_t * 0.5)
                mesh.cylinder(p0, p1, plate_r, plate_r, segs=28, col=COL_PLATE, spec=SPEC_RUBBER, cap_col=COL_PLATE)
                # Metallic hub ring on outer side & subtle volt accent ring for modern studio plates
                h0 = mid + axis * (sgn * plate_t * 0.5) - axis * (sgn * 0.002)
                h1 = mid + axis * (sgn * plate_t * 0.5) + axis * (sgn * 0.006)
                mesh.cylinder(h0, h1, 0.045, 0.045, segs=20, col=COL_PLATE_RIM, spec=SPEC_METAL)
                # Thin rim groove ring slightly inset on outer face
                tor_c = mid + axis * (sgn * (plate_t * 0.5 + 0.001))
                mesh.torus(tor_c, axis, major_r=plate_r * 0.86, minor_r=0.0035, col=VOLT * 0.55, spec=(0.4, 60.0), n_major=28, n_minor=6)


def add_ez_bar(mesh: SceneMesh, center, axis, half_len=0.62, plates=True):
    axis = normalize(axis)
    center = np.asarray(center, dtype=np.float64)
    # Local basis: u along bar axis, v = vertical-ish orthogonal offset for W bends
    up = np.array([0.0, 1.0, 0.0])
    perp = up - np.dot(up, axis) * axis
    if np.linalg.norm(perp) < 1e-4:
        perp = np.array([0.0, 0.0, 1.0]) - np.dot([0, 0, 1], axis) * axis
    perp = normalize(perp)
    xs = np.linspace(-half_len, half_len, 61)
    pts = []
    for x in xs:
        # Smooth W bends near grip zones (|x| between 0.15 and 0.42)
        y = 0.028 * np.sin(2.0 * np.pi * (abs(x) - 0.12) / 0.34) if 0.12 < abs(x) < 0.46 else 0.0
        pts.append(center + axis * x + perp * y)
    mesh.tube(pts, 0.013, COL_BAR, SPEC_METAL, segs=12)
    for sgn in (-1.0, 1.0):
        c0 = center + axis * (sgn * 0.50)
        c1 = center + axis * (sgn * 0.52)
        mesh.cylinder(c0, c1, 0.025, 0.025, segs=16, col=COL_BAR_DARK, spec=SPEC_METAL)
        if plates:
            for off in (0.57, 0.615):
                m = center + axis * (sgn * off)
                mesh.cylinder(m - axis * 0.02, m + axis * 0.02, 0.115, 0.115, segs=24, col=COL_PLATE, spec=SPEC_RUBBER)


def add_dumbbell(mesh: SceneMesh, center, handle_axis, handle_half=0.10, head_r=0.062, head_t=0.052):
    """Handle passes through fist; axis points along knuckle line."""
    a = normalize(handle_axis)
    c = np.asarray(center, dtype=np.float64)
    # Metallic knurled handle
    mesh.cylinder(c - a * handle_half, c + a * handle_half, 0.0095, 0.0095, segs=14, col=COL_BAR, spec=SPEC_METAL)
    for sgn in (-1.0, 1.0):
        hc = c + a * (sgn * (handle_half + head_t * 0.5))
        mesh.cylinder(hc - a * (head_t * 0.5), hc + a * (head_t * 0.5), head_r, head_r, segs=6, col=COL_RUBBER, spec=SPEC_RUBBER, cap_col=(0.14, 0.16, 0.19))
        # Small volt collar accent
        ac = hc + a * (-sgn * (head_t * 0.5 + 0.004))
        mesh.cylinder(ac - a * 0.003, ac + a * 0.003, head_r * 0.55, head_r * 0.55, segs=12, col=VOLT * 0.7, spec=(0.4, 50.0))


def add_bench(mesh: SceneMesh, pad_under_pelvis, spine_dir=(0.0, 0.0, -1.0), pad_normal=(0.0, 1.0, 0.0),
              back_len=0.70, width=0.29, pad_col=COL_PAD, leg_floor_y=0.0):
    """
    Clean flat/incline/decline bench. `pad_under_pelvis` is the point on the TOP surface of the pad
    directly underneath the athlete's pelvis/hips. `spine_dir` points along bench from hips toward head.
    `pad_normal` points out of the top surface of the pad.
    Returns (spine_dir, pad_normal) actual unit vectors used.
    """
    p0 = np.asarray(pad_under_pelvis, dtype=np.float64)
    Y = normalize(pad_normal)
    Z = normalize(np.asarray(spine_dir, dtype=np.float64) - np.dot(spine_dir, Y) * Y)
    X = np.cross(Y, Z)
    X = normalize(X)
    B = np.column_stack([X, Y, Z])
    # Seat pad: from s = -0.18 to s = +0.20 along spine_dir from p0 (length 0.38, half 0.19 centered at s=+0.01):
    seat_c = p0 + Z * 0.01 - Y * 0.032
    mesh.box(seat_c, (width * 0.5, 0.032, 0.19), col=pad_col, rot=B, spec=SPEC_PAD)
    # Backrest pad: from s = +0.21 to s = +0.21 + back_len along spine_dir:
    back_c = p0 + Z * (0.21 + back_len * 0.5) - Y * 0.032
    mesh.box(back_c, (width * 0.5, 0.032, back_len * 0.5), col=pad_col, rot=B, spec=SPEC_PAD)
    # Undercarriage steel legs down to floor:
    for s_off in (-0.06, min(back_len * 0.65, 0.58) + 0.2):
        top_pt = p0 + Z * s_off - Y * 0.064
        h = max(0.08, top_pt[1] - leg_floor_y)
        leg_c = np.array([top_pt[0], leg_floor_y + h * 0.5, top_pt[2]])
        # Vertical square post
        mesh.box(leg_c, (0.03, h * 0.5, 0.03), col=COL_FRAME, spec=SPEC_METAL)
        mesh.box((top_pt[0], leg_floor_y + 0.02, top_pt[2]), (width * 0.62, 0.02, 0.04), col=COL_FRAME, spec=SPEC_METAL)
    # Spine beam along backrest underside:
    beam_c = p0 + Z * 0.25 - Y * 0.085
    mesh.box(beam_c, (0.03, 0.025, max(back_len * 0.48, 0.25)), col=COL_FRAME, rot=B, spec=SPEC_METAL)
    return Z, Y


def add_chair_bench(mesh: SceneMesh, seat_under_hips, front_dir=(0.0, 0.0, 1.0),
                    seat_w=0.36, seat_d=0.38, back_h=0.72, pad_col=COL_PAD, floor_y=0.0):
    """
    Seated gym bench/chair. `seat_under_hips` is point on TOP surface of horizontal seat pad beneath hips.
    Athlete faces `front_dir` (horizontal chest direction). Backrest sits behind back on -front_dir side.
    """
    p0 = np.asarray(seat_under_hips, dtype=np.float64)
    F = np.asarray(front_dir, dtype=np.float64).copy()
    F[1] = 0.0
    F = normalize(F)
    U = np.array([0.0, 1.0, 0.0])
    L = normalize(np.cross(U, F))  # character left lateral
    # Seat pad: top surface at p0[1], extends from -seat_d*0.45 to +seat_d*0.55 along F around p0:
    seat_c = p0 - F * 0.01 - U * 0.03
    # Build basis [L, U, F] (check right-handed: L x U = cross(L,U) =? For F=+Z,U=+Y,L=+X: X x Y = Z = F -> good!)
    B = np.column_stack([L, U, F])
    if np.linalg.det(B) < 0:
        B[:, 0] = -B[:, 0]
    mesh.box(seat_c, (seat_w * 0.5, 0.03, seat_d * 0.5), col=pad_col, rot=B, spec=SPEC_PAD)
    # Backrest: front face of pad (thickness 0.06) should sit ~0.145m behind hips along -F (lifter's back is ~0.12m behind hips pivot):
    # So backrest center plane is at p0 - F * (0.145 + 0.03) = p0 - F*0.175, and vertical from y = seat_y + 0.12 up by back_h.
    back_top_y = seat_c[1] + back_h
    bh = max(0.45, back_top_y - (seat_c[1] + 0.10))
    bc_mid_y = seat_c[1] + 0.10 + bh * 0.5
    b_center = np.array([p0[0], bc_mid_y, p0[2]]) - F * 0.175
    mesh.box(b_center, (seat_w * 0.48, bh * 0.5, 0.03), col=pad_col, rot=B, spec=SPEC_PAD)
    # Frame legs to floor:
    for so in (-seat_d * 0.32, seat_d * 0.32):
        lp = p0 + F * so
        h = max(0.05, (p0[1] - 0.06) - floor_y)
        mesh.box((lp[0], floor_y + h * 0.5, lp[2]), (0.03, h * 0.5, 0.03), col=COL_FRAME, spec=SPEC_METAL)
        mesh.box((lp[0], floor_y + 0.02, lp[2]), (seat_w * 0.55, 0.02, 0.04), col=COL_FRAME, spec=SPEC_METAL)
    # Backrest rear support post from floor to mid backrest behind pad:
    bp = b_center - F * 0.05
    hb = max(0.05, bc_mid_y - floor_y)
    mesh.box((bp[0], floor_y + hb * 0.5, bp[2]), (0.025, hb * 0.5, 0.03), col=COL_FRAME, spec=SPEC_METAL)
    return U, F


def add_pullup_rig(mesh: SceneMesh, bar_center, width=1.15, floor_height=None):
    c = np.asarray(bar_center, dtype=np.float64)
    half = width * 0.5
    # Horizontal bar along X (athlete hangs with bar along lateral axis).
    mesh.cylinder(c + np.array([-half - 0.22, 0, 0]), c + np.array([half + 0.22, 0, 0]), 0.018, 0.018, segs=20, col=COL_BAR, spec=SPEC_METAL)
    # Two rack uprights behind the bar slightly (offset in Z so they don't collide with athlete).
    upright_z = c[2] - 0.42
    for sgn in (-1.0, 1.0):
        x = c[0] + sgn * (half + 0.16)
        top_y = c[1] + 0.02
        mesh.cylinder((x, 0.03, upright_z), (x, top_y, upright_z), 0.03, 0.03, segs=16, col=COL_FRAME, spec=SPEC_METAL)
        # Support arm from upright to bar
        mesh.cylinder((x, top_y, upright_z), (x, c[1], c[2]), 0.02, 0.02, segs=14, col=COL_FRAME, spec=SPEC_METAL)
        mesh.box((x, 0.025, upright_z + 0.12), (0.05, 0.025, 0.38), col=COL_FRAME, spec=SPEC_METAL)


def add_dip_station(mesh: SceneMesh, center_xy_z, bar_y: float, half_spacing=0.29, length=1.25):
    cx, cz = center_xy_z[0], center_xy_z[2]
    for sgn in (-1.0, 1.0):
        x = cx + sgn * half_spacing
        # Horizontal bar along Z at height bar_y
        mesh.cylinder((x, bar_y, cz - length * 0.5), (x, bar_y, cz + length * 0.5), 0.019, 0.019, segs=18, col=COL_BAR, spec=SPEC_METAL)
        for z_off in (-length * 0.38, length * 0.38):
            mesh.cylinder((x, 0.04, cz + z_off), (x, bar_y - 0.01, cz + z_off), 0.026, 0.026, segs=14, col=COL_FRAME, spec=SPEC_METAL)
        mesh.box((x, 0.025, cz), (0.045, 0.025, length * 0.52), col=COL_FRAME, spec=SPEC_METAL)


def add_box_platform(mesh: SceneMesh, center_xz, height=0.48, size=(0.65, 0.65)):
    cx, cz = center_xz
    mesh.box((cx, height * 0.5, cz), (size[0] * 0.5, height * 0.5, size[1] * 0.5), col=(0.13, 0.15, 0.19), spec=(0.12, 20.0))
    # Top volt accent stripe around platform edge
    mesh.box((cx, height + 0.002, cz), (size[0] * 0.5 - 0.01, 0.002, size[1] * 0.5 - 0.01), col=(0.2, 0.25, 0.14), spec=(0.2, 30.0))


def add_mat(mesh: SceneMesh, center_xz, size=(0.72, 1.85), col=(0.08, 0.095, 0.12)):
    cx, cz = center_xz
    mesh.box((cx, 0.012, cz), (size[0] * 0.5, 0.012, size[1] * 0.5), col=col, spec=(0.15, 24.0))


def cable_line(mesh: SceneMesh, anchor, end, sag=0.0, col=COL_CABLE, radius=0.004):
    a = np.asarray(anchor, dtype=np.float64)
    b = np.asarray(end, dtype=np.float64)
    if sag > 0.001:
        mid = 0.5 * (a + b) - np.array([0.0, sag, 0.0])
        pts = []
        for i in range(13):
            t = i / 12.0
            p = (1 - t) ** 2 * a + 2 * (1 - t) * t * mid + t ** 2 * b
            pts.append(p)
        mesh.tube(pts, radius, col, (0.4, 50.0), segs=6)
    else:
        mesh.cylinder(a, b, radius, radius, segs=8, col=col, spec=(0.4, 50.0))
