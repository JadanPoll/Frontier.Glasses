#!/usr/bin/env python3
"""
Frontier.Glasses — Mark 2 Parametric 3D Glasses Generator (Zero Dependencies)

Replaces Mark 1's flat linear extrusion with a genuinely 3D-contoured
Ray-Ban RB5277 (54□17-140) replacement frame featuring:
  - Base 4 spherical lens curvature (R = 530 / base_diopters = 132.5 mm)
  - Horizontal face-form wrap angle (~5.5°) around the bridge
  - True internal V-groove on each rim so the lens bevel locks front & back
  - Variable sculpted cross-section (bolder brow & outer shoulders, slimmer bottom)
  - Parametric split-gap snap-fit relief in EACH lens rim (default 1.6 mm gap at
    the lower-outer corner) so the rim can flex open to accept the lens without
    fighting tight 3D-printing tolerances
  - Sculpted arched saddle nose bridge + integrated contoured nose pads
  - Swept outer endpiece lugs with 3-barrel hinge slot detail
  - Contoured 140 mm curved temple arms (separate STL + combined assembly STL)

Outputs (all in mm, binary STL):
  - rb5277_mark2_front.stl         (printable front frame w/ split-gap rims, bridge, nose pads, lugs)
  - rb5277_mark2_test_rim_left.stl (single-eye split-gap fit-test rim for fast test prints)
  - rb5277_mark2_temples.stl       (left & right curved temple arms, visual/fit reference)
  - rb5277_mark2_assembly.stl      (complete glasses assembly: front + temples)
  - rb5277_mark2_params.json       (exported parameters + stats consumed by the HTML viewer)
"""

from __future__ import annotations

import json
import math
import re
import struct
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Sequence, Tuple

Vec2 = Tuple[float, float]
Vec3 = Tuple[float, float, float]
Tri = Tuple[Vec3, Vec3, Vec3]


@dataclass
class Params:
    # Nominal RB5277 54□17-140 dimensions (mm)
    center_spacing: float = 71.0     # lens center-to-center (54 + 17)
    base_curve_d: float = 4.0        # optical base curve in diopters (Base 4 -> R = 132.5 mm)
    wrap_deg: float = 5.5            # face-form wrap angle per eye around bridge
    panto_deg: float = 6.0           # subtle pantoscopic tilt (top forward)

    # Lens groove & rim cross-section (mm)
    clearance: float = 0.20          # radial clearance around traced lens perimeter
    groove_depth: float = 1.15       # V-groove depth into inner wall
    groove_width: float = 1.85       # V-groove opening width (Z)
    rim_wall_base: float = 2.65      # minimum radial wall thickness (bottom)
    rim_wall_brow: float = 3.55      # bolder radial wall along upper brow
    rim_depth_base: float = 4.30     # front-to-back thickness (bottom)
    rim_depth_brow: float = 5.10     # front-to-back thickness (brow/outer)

    # Split-gap snap-fit relief (mm)
    gap_enabled: bool = True
    gap_width: float = 1.60          # relief gap width in each rim for snap-fit flex
    gap_angle_deg: float = 212.0     # 0=nasal(+X), 90=top(+Y), 180=temporal(-X), 212=lower-outer

    # Bridge & nose pads (mm)
    bridge_height_y: float = 6.2     # bridge arch center Y relative to lens center
    bridge_arch_z: float = 1.8       # slight forward sweep at bridge peak
    bridge_width_y: float = 4.8      # vertical thickness of bridge
    bridge_depth_z: float = 4.6      # front-to-back depth of bridge
    nose_pad_depth: float = 4.4      # rear projection of integrated nose pads

    # Endpiece lugs & temples (mm)
    lug_length: float = 6.8          # outward extension past temporal rim
    lug_return: float = 4.8          # rearward bend for hinge corner
    temple_length: float = 140.0     # nominal temple length (RB5277-140)
    temple_ear_drop: float = 36.0    # vertical ear-hook drop at tail
    temple_splay_deg: float = 3.5    # slight inward bow around head

    # Mesh resolution
    rim_segments: int = 160
    bridge_segments: int = 24
    temple_segments: int = 36


# ---------------------------------------------------------------------------
# Vector helpers
# ---------------------------------------------------------------------------

def v_add(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def v_sub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def v_scale(a: Vec3, s: float) -> Vec3:
    return (a[0] * s, a[1] * s, a[2] * s)


def v_dot(a: Vec3, b: Vec3) -> float:
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def v_cross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def v_len(a: Vec3) -> float:
    return math.sqrt(v_dot(a, a))


def v_norm(a: Vec3) -> Vec3:
    l = v_len(a)
    return (a[0] / l, a[1] / l, a[2] / l) if l > 1e-12 else (0.0, 0.0, 1.0)


def tri_normal(t: Tri) -> Vec3:
    return v_norm(v_cross(v_sub(t[1], t[0]), v_sub(t[2], t[0])))


def signed_volume(tris: Sequence[Tri]) -> float:
    vol = 0.0
    for a, b, c in tris:
        vol += v_dot(a, v_cross(b, c)) / 6.0
    return vol


def bbox(tris: Sequence[Tri]) -> Tuple[Vec3, Vec3]:
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def ensure_outward(tris: List[Tri]) -> List[Tri]:
    if signed_volume(tris) < 0.0:
        return [(a, c, b) for (a, b, c) in tris]
    return tris


def write_binary_stl(path: Path, tris: Sequence[Tri], header_text: str) -> None:
    hdr = header_text.encode("ascii", errors="replace")[:80].ljust(80, b" ")
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            n = tri_normal((a, b, c))
            f.write(struct.pack("<12fH", n[0], n[1], n[2],
                                a[0], a[1], a[2],
                                b[0], b[1], b[2],
                                c[0], c[1], c[2], 0))


# ---------------------------------------------------------------------------
# Load & resample traced RB5277 lens outline from Mark 1
# ---------------------------------------------------------------------------

def load_mark1_outline(scad_path: Path) -> List[Vec2]:
    txt = scad_path.read_text(encoding="utf-8")
    m = re.search(r"outline\s*=\s*\[(.*?)\];", txt, flags=re.DOTALL)
    if not m:
        raise RuntimeError(f"Could not locate outline = [...] block in {scad_path}")
    pts = [(float(a), float(b)) for a, b in re.findall(r"\[(-?[\d.]+),(-?[\d.]+)\]", m.group(1))]
    if len(pts) < 20:
        raise RuntimeError(f"Could not parse outline from {scad_path}")
    # Ensure CCW winding in (u, v)
    area = sum(
        pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1]
        for i in range(len(pts))
    ) * 0.5
    if area < 0:
        pts.reverse()
    return pts


def resample_closed(pts: Sequence[Vec2], n_out: int) -> List[Vec2]:
    n = len(pts)
    cum = [0.0]
    for i in range(n):
        p0, p1 = pts[i], pts[(i + 1) % n]
        cum.append(cum[-1] + math.hypot(p1[0] - p0[0], p1[1] - p0[1]))
    total = cum[-1]
    out: List[Vec2] = []
    j = 0
    for k in range(n_out):
        s = (k / n_out) * total
        while j + 1 < len(cum) - 1 and cum[j + 1] < s:
            j += 1
        seg = cum[j + 1] - cum[j]
        t = (s - cum[j]) / seg if seg > 1e-12 else 0.0
        p0, p1 = pts[j % n], pts[(j + 1) % n]
        out.append((p0[0] + t * (p1[0] - p0[0]), p0[1] + t * (p1[1] - p0[1])))
    return out


def smooth_closed(pts: Sequence[Vec2], passes: int = 2) -> List[Vec2]:
    cur = list(pts)
    n = len(cur)
    for _ in range(passes):
        nxt = []
        for i in range(n):
            p_prev = cur[(i - 1) % n]
            p_curr = cur[i]
            p_next = cur[(i + 1) % n]
            nxt.append((
                0.22 * p_prev[0] + 0.56 * p_curr[0] + 0.22 * p_next[0],
                0.22 * p_prev[1] + 0.56 * p_curr[1] + 0.22 * p_next[1],
            ))
        cur = nxt
    return cur


# ---------------------------------------------------------------------------
# 3D mapping: Base 4 spherical surface + face wrap + pantoscopic tilt
# ---------------------------------------------------------------------------

def map_lens_point(u: float, v: float, side: int, p: Params) -> Vec3:
    """
    Map a 2D lens-local point (u, v) onto the 3D frame coordinate system.
    side = -1: wearer's right eye (viewer's left, -X)
    side = +1: wearer's left eye  (viewer's right, +X)
    """
    # Mirror X for right-on-screen eye so temporal is always outward
    ul = u if side < 0 else -u
    vl = v

    # Spherical Base-curve sag (centered on lens)
    R = 530.0 / max(p.base_curve_d, 0.5)
    r2 = ul * ul + vl * vl
    z_curve = math.sqrt(max(R * R - r2, 1.0)) - R

    # Face-form wrap around bridge pivot (approximate nasal edge at x ≈ ±8.5)
    wrap_rad = math.radians(p.wrap_deg)
    dx_pivot = ul - side * (-26.8)  # distance from nasal pivot toward outer edge
    if side < 0:
        # for side=-1: ul=-26.8 is temporal (far from pivot ul=+26.8)
        d = ul - 26.8
        xw = (p.center_spacing * 0.5 * side + 26.8) + d * math.cos(wrap_rad)
        zw = z_curve + d * math.sin(wrap_rad)
    else:
        d = ul + 26.8
        xw = (p.center_spacing * 0.5 * side - 26.8) + d * math.cos(wrap_rad)
        zw = z_curve - d * math.sin(wrap_rad)

    # Subtle pantoscopic tilt (top slightly forward +Z, bottom slightly back -Z)
    panto = math.radians(p.panto_deg)
    yw = vl * math.cos(panto)
    zw += vl * math.sin(panto)

    return (xw, yw, zw)


def eye_normal(u: float, v: float, side: int, p: Params) -> Vec3:
    eps = 0.25
    du = v_sub(map_lens_point(u + eps, v, side, p), map_lens_point(u - eps, v, side, p))
    dv = v_sub(map_lens_point(u, v + eps, side, p), map_lens_point(u, v - eps, side, p))
    n = v_norm(v_cross(du, dv))
    # Guarantee outward (+Z) front normal
    if n[2] < 0:
        n = v_scale(n, -1.0)
    return n


# ---------------------------------------------------------------------------
# Swept tube helper (closed or open with flat end-caps)
# ---------------------------------------------------------------------------

def stitch_rings(rings: Sequence[Sequence[Vec3]], closed_loop: bool = False) -> List[Tri]:
    tris: List[Tri] = []
    m = len(rings)
    k = len(rings[0])
    limit = m if closed_loop else m - 1
    for i in range(limit):
        r0 = rings[i]
        r1 = rings[(i + 1) % m]
        for j in range(k):
            jn = (j + 1) % k
            a, b, c, d = r0[j], r1[j], r1[jn], r0[jn]
            tris.append((a, b, c))
            tris.append((a, c, d))
    if not closed_loop:
        # Cap start ring to pair with side-wall edge r0[jn] -> r0[j]
        c0 = v_scale(sum_vecs(rings[0]), 1.0 / k)
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c0, rings[0][j], rings[0][jn]))
        # Cap end ring to pair with side-wall edge r1[j] -> r1[jn]
        c1 = v_scale(sum_vecs(rings[-1]), 1.0 / k)
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c1, rings[-1][jn], rings[-1][j]))
    return tris


def sum_vecs(vs: Sequence[Vec3]) -> Vec3:
    sx = sy = sz = 0.0
    for x, y, z in vs:
        sx += x
        sy += y
        sz += z
    return (sx, sy, sz)


# ---------------------------------------------------------------------------
# Build a single contoured rim with internal V-groove & optional split gap
# ---------------------------------------------------------------------------

def build_rim(outline_2d: Sequence[Vec2], side: int, p: Params) -> List[Tri]:
    """
    Sweeps a sculpted 11-point cross-section (chamfered outer profile +
    internal V-groove for lens bevel retention) along the 3D curved eye path.
    If p.gap_enabled is True, opens a clean capped split relief gap centered
    at p.gap_angle_deg for easy snap-fit lens insertion.
    """
    n = len(outline_2d)

    # Precompute arc-length & outward 2D normals
    normals_2d: List[Vec2] = []
    for i in range(n):
        p_prev = outline_2d[(i - 1) % n]
        p_next = outline_2d[(i + 1) % n]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = math.hypot(tx, ty) or 1.0
        # CCW winding => outward normal is (ty, -tx)
        normals_2d.append((ty / tl, -tx / tl))

    # Determine which indices fall inside the split relief gap
    keep_mask = [True] * n
    if p.gap_enabled and p.gap_width > 0.05:
        # Find rim index closest to gap_angle_deg in local lens coords (temporal = -X = 180°)
        target_rad = math.radians(p.gap_angle_deg)
        best_i = 0
        best_diff = 1e9
        for i, (u, v) in enumerate(outline_2d):
            ang = math.atan2(v, u)
            diff = abs(math.atan2(math.sin(ang - target_rad), math.cos(ang - target_rad)))
            if diff < best_diff:
                best_diff = diff
                best_i = i

        # Remove points within gap_width/2 arc length along both directions
        half = p.gap_width * 0.5
        keep_mask[best_i] = False
        # Walk forward
        dist = 0.0
        idx = best_i
        while dist < half:
            nxt = (idx + 1) % n
            dist += math.hypot(outline_2d[nxt][0] - outline_2d[idx][0],
                               outline_2d[nxt][1] - outline_2d[idx][1])
            if dist <= half:
                keep_mask[nxt] = False
            idx = nxt
        # Walk backward
        dist = 0.0
        idx = best_i
        while dist < half:
            prv = (idx - 1) % n
            dist += math.hypot(outline_2d[prv][0] - outline_2d[idx][0],
                               outline_2d[prv][1] - outline_2d[idx][1])
            if dist <= half:
                keep_mask[prv] = False
            idx = prv

    # Order the kept indices sequentially starting just after the gap
    if p.gap_enabled and not all(keep_mask):
        start_idx = next(
            i for i in range(n) if keep_mask[i] and not keep_mask[(i - 1) % n]
        )
        ordered = []
        i = start_idx
        while keep_mask[i]:
            ordered.append(i)
            i = (i + 1) % n
    else:
        ordered = list(range(n))

    rings: List[List[Vec3]] = []
    for pos, i in enumerate(ordered):
        u, v = outline_2d[i]
        nu, nv = normals_2d[i]

        # Brow emphasis: smoothly thicken upper rim and upper-temporal corner
        top_t = max(0.0, min(1.0, (v + 12.0) / 28.0))
        outer_t = max(0.0, min(1.0, (-u - 6.0) / 21.0)) * top_t
        sculpt = 0.65 * (top_t ** 1.35) + 0.35 * outer_t
        sculpt = min(1.0, sculpt)

        wall = p.rim_wall_base + (p.rim_wall_brow - p.rim_wall_base) * sculpt
        depth = p.rim_depth_base + (p.rim_depth_brow - p.rim_depth_base) * sculpt

        # Subtle extra lead-in relief right at split-gap lips so lens enters smoothly
        in_gap_tip = False
        if p.gap_enabled and not all(keep_mask):
            if pos < 2 or pos >= len(ordered) - 2:
                in_gap_tip = True

        gd = p.groove_depth * (0.85 if in_gap_tip else 1.0)
        gw = p.groove_width * 0.5
        cl = p.clearance
        zf = depth * 0.44   # front face slightly proud of optical bevel plane
        zb = -depth * 0.56  # rear face deeper for lens thickness clearance
        ch = 0.65           # outer chamfer

        # Cross-section profile in (radial_offset, z_offset) ordered CCW
        # Inner wall (r = cl) features a true V-groove peaking at r = cl + gd, z = 0
        profile = [
            (cl,        -gw),          # groove rear lip
            (cl + gd,    0.0),         # groove V-apex (locks lens bevel)
            (cl,         gw),          # groove front lip
            (cl,         zf - 0.35),   # inner front bevel start
            (cl + 0.45,  zf),          # inner front chamfer
            (cl + wall - ch, zf),      # outer front face
            (cl + wall,  zf - ch),     # outer front chamfer
            (cl + wall,  zb + ch),     # outer side wall
            (cl + wall - ch, zb),      # outer rear chamfer
            (cl + 0.45,  zb),          # inner rear face
            (cl,         zb + 0.35),   # inner rear bevel
        ]

        surf_n = eye_normal(u, v, side, p)
        ring: List[Vec3] = []
        for r_off, z_off in profile:
            pt3 = map_lens_point(u + nu * r_off, v + nv * r_off, side, p)
            pt3 = v_add(pt3, v_scale(surf_n, z_off))
            ring.append(pt3)
        rings.append(ring)

    tris = stitch_rings(rings, closed_loop=(not p.gap_enabled or all(keep_mask)))
    return ensure_outward(tris)


# ---------------------------------------------------------------------------
# Sculpted arched saddle bridge
# ---------------------------------------------------------------------------

def build_bridge(p: Params) -> List[Tri]:
    """
    Smooth 3D arched saddle bridge linking the nasal upper rims of both eyes.
    Uses a rounded octagonal cross-section with a subtle forward brow arch.
    """
    rings: List[List[Vec3]] = []
    # Nasal rim overlap into both eyes so bridge merges cleanly with rim walls
    x_span = p.center_spacing * 0.5 - 23.0  # overlaps ~3.8 mm inside each nasal rim
    steps = p.bridge_segments
    k = 12
    for i in range(steps + 1):
        t = i / steps  # 0 (left) -> 1 (right)
        s = t * 2.0 - 1.0  # -1 -> +1
        arch = 1.0 - s * s  # 1 at center, 0 at ends

        cx = s * x_span
        cy = p.bridge_height_y + 1.35 * arch
        # Anchor endpoints to the warped rim Z plane
        edge_pt = map_lens_point(25.2, p.bridge_height_y, -1, p)
        cz = edge_pt[2] + p.bridge_arch_z * arch

        # Taper slightly thinner right at the nose saddle center
        ry = (p.bridge_width_y * 0.5) * (0.86 + 0.24 * (1.0 - arch))
        rz = (p.bridge_depth_z * 0.5) * (0.95 + 0.12 * (1.0 - arch))

        ring: List[Vec3] = []
        for j in range(k):
            ang = (j / k) * 2.0 * math.pi
            # Superellipse rounded-rect cross-section
            ca, sa = math.cos(ang), math.sin(ang)
            y_off = math.copysign(abs(ca) ** 0.72, ca) * ry
            z_off = math.copysign(abs(sa) ** 0.72, sa) * rz
            ring.append((cx, cy + y_off, cz + z_off))
        rings.append(ring)

    return ensure_outward(stitch_rings(rings, closed_loop=False))


# ---------------------------------------------------------------------------
# Integrated contoured nose pads
# ---------------------------------------------------------------------------

def build_nose_pad(side: int, p: Params) -> List[Tri]:
    """
    Integrated Ray-Ban style sculpted nose pad attached to the lower-nasal
    inner face of each rim, angled comfortably toward the nose bridge.
    """
    rings: List[List[Vec3]] = []
    # Anchor near nasal-mid-low edge
    base_pt = map_lens_point(26.6, -2.5, side, p)
    k = 10
    steps = 10
    for i in range(steps + 1):
        t = i / steps
        # Sweep inward toward nose and backward toward face
        cx = base_pt[0] - side * (0.6 + 2.1 * t)
        cy = base_pt[1] - 1.2 * t - 2.0 * (t ** 1.6)
        cz = base_pt[2] - 0.8 - p.nose_pad_depth * (t ** 1.15)
        # Teardrop taper
        ry = 3.8 * (1.0 - 0.48 * t) + 0.5
        rx = 1.45 * (1.0 - 0.25 * t)
        rz = 1.55 * (1.0 - 0.30 * t)
        ring: List[Vec3] = []
        for j in range(k):
            ang = (j / k) * 2.0 * math.pi
            ring.append((
                cx + math.cos(ang) * rx,
                cy + math.sin(ang) * ry,
                cz + math.cos(ang) * rz * 0.4,
            ))
        rings.append(ring)
    return ensure_outward(stitch_rings(rings, closed_loop=False))


# ---------------------------------------------------------------------------
# Swept outer endpiece lugs (hinge mounts)
# ---------------------------------------------------------------------------

def build_lug(side: int, p: Params) -> Tuple[List[Tri], Vec3]:
    """
    Swept temporal lug extending smoothly outward and curving backward
    into the 3-barrel hinge pocket. Returns (tris, hinge_pivot_world).
    """
    rings: List[List[Vec3]] = []
    # Anchor on upper-temporal outer rim shoulder
    anchor = map_lens_point(-26.2, 8.8, side, p)
    k = 12
    steps = 12
    hinge_pos = (0.0, 0.0, 0.0)
    for i in range(steps + 1):
        t = i / steps
        cx = anchor[0] + side * (p.lug_length * t)
        cy = anchor[1] + 0.6 * math.sin(t * math.pi)
        cz = anchor[2] - p.lug_return * (t ** 1.7)
        if i == steps:
            hinge_pos = (cx, cy, cz)
        ry = 3.05 * (1.0 - 0.14 * t)
        rz = 2.55 * (1.0 + 0.10 * t)
        ring: List[Vec3] = []
        for j in range(k):
            ang = (j / k) * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            y_off = math.copysign(abs(ca) ** 0.70, ca) * ry
            z_off = math.copysign(abs(sa) ** 0.70, sa) * rz
            ring.append((cx, cy + y_off, cz + z_off))
        rings.append(ring)
    return ensure_outward(stitch_rings(rings, closed_loop=False)), hinge_pos


# ---------------------------------------------------------------------------
# Curved 140 mm temple arm (for complete 3D visualization & reference)
# ---------------------------------------------------------------------------

def build_temple(side: int, hinge_pos: Vec3, p: Params) -> List[Tri]:
    """
    Contoured Ray-Ban RB5277-style temple arm with gentle skull-hugging bow
    and curved ear tip drop.
    """
    rings: List[List[Vec3]] = []
    steps = p.temple_segments
    k = 12
    L = p.temple_length
    splay = math.radians(p.temple_splay_deg)

    for i in range(steps + 1):
        t = i / steps
        # First ~70% runs nearly straight back with slight outward-then-inward skull bow
        z_back = L * t * 0.90
        bow_x = side * (3.2 * math.sin(t * math.pi * 0.85) - 6.5 * (t ** 2.4))
        cx = hinge_pos[0] + bow_x - side * (math.sin(splay) * z_back * 0.25)
        cz = hinge_pos[2] - z_back

        # Ear hook drop starts smoothly around t = 0.68
        if t < 0.68:
            cy = hinge_pos[1] - 1.5 * t
        else:
            u = (t - 0.68) / 0.32
            cy = hinge_pos[1] - 1.02 - p.temple_ear_drop * (u ** 1.65)
            cz += 10.0 * (u ** 2.1)

        # Classic RB5277 taper: bolder at hinge, slim through mid-shaft, rounded paddle at ear tip
        if t < 0.15:
            ry = 3.1 - 2.0 * t
            rx = 1.85
        elif t < 0.72:
            ry = 2.8 - 1.15 * ((t - 0.15) / 0.57)
            rx = 1.85 - 0.55 * ((t - 0.15) / 0.57)
        else:
            u = (t - 0.72) / 0.28
            ry = 1.65 + 1.55 * math.sin(u * math.pi * 0.88)
            rx = 1.30 + 0.55 * math.sin(u * math.pi * 0.75)

        ring: List[Vec3] = []
        for j in range(k):
            ang = (j / k) * 2.0 * math.pi
            ca, sa = math.cos(ang), math.sin(ang)
            x_off = math.copysign(abs(ca) ** 0.78, ca) * rx
            y_off = math.copysign(abs(sa) ** 0.72, sa) * ry
            ring.append((cx + x_off, cy + y_off, cz))
        rings.append(ring)

    return ensure_outward(stitch_rings(rings, closed_loop=False))


# ---------------------------------------------------------------------------
# Main build pipeline
# ---------------------------------------------------------------------------

def report_mesh(name: str, tris: Sequence[Tri]) -> dict:
    mn, mx = bbox(tris)
    vol = signed_volume(tris)
    degen = sum(1 for a, b, c in tris if v_len(v_cross(v_sub(b, a), v_sub(c, a))) < 1e-9)
    info = {
        "name": name,
        "triangles": len(tris),
        "volume_mm3": round(vol, 1),
        "degenerate": degen,
        "bbox_min": [round(x, 2) for x in mn],
        "bbox_max": [round(x, 2) for x in mx],
        "size_mm": [round(mx[i] - mn[i], 2) for i in range(3)],
    }
    print(f"  {name:30s}  tris={len(tris):6d}  vol={vol:8.1f} mm³  "
          f"size={info['size_mm'][0]:.1f}×{info['size_mm'][1]:.1f}×{info['size_mm'][2]:.1f} mm  degen={degen}")
    return info


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = Path(__file__).resolve().parent
    scad_path = repo_root / "Glasses.Mark1" / "front_layout_v2.scad"

    p = Params()
    raw_outline = load_mark1_outline(scad_path)
    outline_2d = smooth_closed(resample_closed(raw_outline, p.rim_segments), passes=2)

    print("Generating Frontier.Glasses Mark 2 (Ray-Ban RB5277 54□17-140)...")
    rim_l = build_rim(outline_2d, -1, p)
    rim_r = build_rim(outline_2d, +1, p)
    bridge = build_bridge(p)
    pad_l = build_nose_pad(-1, p)
    pad_r = build_nose_pad(+1, p)
    lug_l, hinge_l = build_lug(-1, p)
    lug_r, hinge_r = build_lug(+1, p)
    temple_l = build_temple(-1, hinge_l, p)
    temple_r = build_temple(+1, hinge_r, p)

    front_tris = rim_l + rim_r + bridge + pad_l + pad_r + lug_l + lug_r
    temples_tris = temple_l + temple_r
    assembly_tris = front_tris + temples_tris

    write_binary_stl(out_dir / "rb5277_mark2_front.stl", front_tris,
                     "Frontier.Glasses Mark 2 - Front Frame (Base 4, V-Groove, Split-Gap)")
    write_binary_stl(out_dir / "rb5277_mark2_test_rim_left.stl", rim_l,
                     "Frontier.Glasses Mark 2 - Left Test Rim (Split-Gap Snap-Fit)")
    write_binary_stl(out_dir / "rb5277_mark2_temples.stl", temples_tris,
                     "Frontier.Glasses Mark 2 - Curved 140mm Temple Arms")
    write_binary_stl(out_dir / "rb5277_mark2_assembly.stl", assembly_tris,
                     "Frontier.Glasses Mark 2 - Complete Glasses Assembly")

    stats = [
        report_mesh("rb5277_mark2_front.stl", front_tris),
        report_mesh("rb5277_mark2_test_rim_left.stl", rim_l),
        report_mesh("rb5277_mark2_temples.stl", temples_tris),
        report_mesh("rb5277_mark2_assembly.stl", assembly_tris),
    ]

    meta = {
        "version": "2.0.0",
        "model": "Ray-Ban RB5277 54□17-140 Mark 2",
        "params": asdict(p),
        "lens_outline_2d": [[round(x, 3), round(y, 3)] for x, y in outline_2d],
        "hinge_left": [round(x, 3) for x in hinge_l],
        "hinge_right": [round(x, 3) for x in hinge_r],
        "meshes": stats,
    }
    (out_dir / "rb5277_mark2_params.json").write_text(
        json.dumps(meta, indent=2), encoding="utf-8"
    )
    print(f"Done! Wrote STLs and rb5277_mark2_params.json to {out_dir}")


if __name__ == "__main__":
    main()
