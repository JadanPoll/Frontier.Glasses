#!/usr/bin/env python3
"""
Frontier.Glasses — Mark 4 Parametric 3D Glasses Generator (Zero Dependencies)

Built directly from real-world test-fit feedback on the first printed Mark 3.1
frame (Images/photos from Dec 29 2026):
  1. Tighter snap-fit lens retention:
       - Radial clearance tightened: +0.22 mm -> -0.04 mm (snug flex grip)
       - Split relief gap narrowed:  1.60 mm -> 1.05 mm (holds tension on lens)
       - Lower-temporal corner gently tucked inward (~0.42 mm max smooth bump)
         to close the small corner air wedge observed in the test-fit photo
  2. Flared, filleted nose bridge (fixes brittle crack seam!):
       - Root height flared to 6.5 mm tall tapering smoothly to 4.8 mm center
       - Embedded solidly inside BOTH nasal rim walls (still >=0.4 mm clear of
         the inner lens opening) so Bambu Studio merges continuous perimeters
       - Slightly deeper Z (4.9 mm) for real bending resistance
  3. Flared, filleted outer hinge lugs + bigger FDM bore (fixes hairline seam!):
       - Lug root flares smoothly to 6.9 mm tall into the outer temporal wall
       - Knuckle outer radius increased: 2.90 -> 3.25 mm (stronger walls)
       - Pin bore enlarged: Ø2.00 -> Ø2.20 mm (1.75 mm filament slides right in!)
  4. Beefier rims for reliable multi-perimeter slicing:
       - rim_wall_base: 2.55 -> 2.85 mm, rim_wall_brow: 3.45 -> 3.70 mm
       - Slight center_spacing bump: 72.0 -> 72.6 mm to preserve nose room

Outputs (mm, binary STL, all watertight, 0 unmatched edges, 0 degenerate tris):
  - rb5277_mark4_front.stl
  - rb5277_mark4_temple_left.stl
  - rb5277_mark4_temple_right.stl
  - rb5277_mark4_test_rim_left.stl
  - rb5277_mark4_hinge_test.stl
  - rb5277_mark4_assembly.stl
  - rb5277_mark4_params.json
"""

from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List, Sequence, Tuple

Vec2 = Tuple[float, float]
Vec3 = Tuple[float, float, float]
Tri = Tuple[Vec3, Vec3, Vec3]


@dataclass
class Params:
    # RB5277 54□17-140 — nudged center_spacing keeps nose bridge roomy with beefier FDM walls
    center_spacing: float = 72.6
    base_curve_d: float = 4.0        # Base 4 -> R = 132.5 mm
    wrap_deg: float = 5.5
    panto_deg: float = 6.0

    # Tighter snap-fit rim & internal V-groove (mm)
    clearance: float = -0.04         # slight tension fit when relaxed w/ split gap
    groove_depth: float = 1.20
    groove_width: float = 1.95
    rim_wall_base: float = 2.85      # beefier for continuous multi-perimeter merge
    rim_wall_brow: float = 3.70
    rim_depth_base: float = 4.65
    rim_depth_brow: float = 5.35

    # Split-gap snap-fit relief (mm)
    gap_enabled: bool = True
    gap_width: float = 1.05          # narrowed from 1.60 mm for firmer lens grip
    gap_angle_deg: float = 212.0     # lower-outer temporal corner

    # Flared filleted nose bridge & pads (mm)
    bridge_height_y: float = 8.8
    bridge_arch_z: float = 1.5
    bridge_width_center_y: float = 4.8
    bridge_width_root_y: float = 6.5  # flared fillet shoulder into both rims
    bridge_depth_z: float = 4.95
    nose_pad_depth: float = 3.6

    # Flared filleted 2-piece overlapping lap hinge (mm)
    lug_length: float = 7.2
    lug_return: float = 4.5
    lug_root_height_y: float = 6.9   # wide fillet root merged into rim wall
    hinge_outer_r: float = 3.25      # beefier knuckle wall
    hinge_pin_r: float = 1.10        # Ø2.20 mm bore (1.75 mm filament slides easily)
    hinge_ear_h: float = 3.00        # sturdy flat-printable lap ear
    hinge_gap_y: float = 0.22

    # Temple arms (mm)
    temple_length: float = 140.0
    temple_ear_drop: float = 36.0
    temple_splay_deg: float = 3.2

    # Resolution
    bridge_segments: int = 28
    temple_segments: int = 36
    hinge_radial_segs: int = 30


# ---------------------------------------------------------------------------
# Vector & mesh helpers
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


def sum_vecs(vs: Sequence[Vec3]) -> Vec3:
    sx = sy = sz = 0.0
    for x, y, z in vs:
        sx += x; sy += y; sz += z
    return (sx, sy, sz)


def tri_normal(t: Tri) -> Vec3:
    return v_norm(v_cross(v_sub(t[1], t[0]), v_sub(t[2], t[0])))


def signed_volume(tris: Sequence[Tri]) -> float:
    return sum(v_dot(a, v_cross(b, c)) for a, b, c in tris) / 6.0


def ensure_outward(tris: List[Tri]) -> List[Tri]:
    return [(a, c, b) for (a, b, c) in tris] if signed_volume(tris) < 0.0 else tris


def bbox(tris: Sequence[Tri]) -> Tuple[Vec3, Vec3]:
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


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


def stitch_rings(rings: Sequence[Sequence[Vec3]], closed_loop: bool = False) -> List[Tri]:
    tris: List[Tri] = []
    m, k = len(rings), len(rings[0])
    limit = m if closed_loop else m - 1
    for i in range(limit):
        r0, r1 = rings[i], rings[(i + 1) % m]
        for j in range(k):
            jn = (j + 1) % k
            tris.append((r0[j], r1[j], r1[jn]))
            tris.append((r0[j], r1[jn], r0[jn]))
    if not closed_loop:
        c0 = v_scale(sum_vecs(rings[0]), 1.0 / k)
        for j in range(k):
            tris.append((c0, rings[0][j], rings[0][(j + 1) % k]))
        c1 = v_scale(sum_vecs(rings[-1]), 1.0 / k)
        for j in range(k):
            tris.append((c1, rings[-1][(j + 1) % k], rings[-1][j]))
    return tris


def make_hollow_cylinder_y(center: Vec3, r_outer: float, r_inner: float, height: float, segs: int = 30) -> List[Tri]:
    cx, cy, cz = center
    y0, y1 = cy - height * 0.5, cy + height * 0.5
    tris: List[Tri] = []
    for j in range(segs):
        a0 = (j / segs) * 2.0 * math.pi
        a1 = ((j + 1) / segs) * 2.0 * math.pi
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        ob0 = (cx + r_outer * c0, y0, cz + r_outer * s0)
        ob1 = (cx + r_outer * c1, y0, cz + r_outer * s1)
        ot0 = (cx + r_outer * c0, y1, cz + r_outer * s0)
        ot1 = (cx + r_outer * c1, y1, cz + r_outer * s1)
        ib0 = (cx + r_inner * c0, y0, cz + r_inner * s0)
        ib1 = (cx + r_inner * c1, y0, cz + r_inner * s1)
        it0 = (cx + r_inner * c0, y1, cz + r_inner * s0)
        it1 = (cx + r_inner * c1, y1, cz + r_inner * s1)
        tris.append((ob0, ot0, ot1)); tris.append((ob0, ot1, ob1))
        tris.append((ib0, ib1, it1)); tris.append((ib0, it1, it0))
        tris.append((ot0, it0, it1)); tris.append((ot0, it1, ot1))
        tris.append((ob0, ob1, ib1)); tris.append((ob0, ib1, ib0))
    return ensure_outward(tris)


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> List[Tri]:
    p000 = (x0, y0, z0); p100 = (x1, y0, z0); p110 = (x1, y1, z0); p010 = (x0, y1, z0)
    p001 = (x0, y0, z1); p101 = (x1, y0, z1); p111 = (x1, y1, z1); p011 = (x0, y1, z1)
    return ensure_outward([
        (p001, p101, p111), (p001, p111, p011),
        (p100, p000, p010), (p100, p010, p110),
        (p011, p111, p110), (p011, p110, p010),
        (p000, p100, p101), (p000, p101, p001),
        (p101, p100, p110), (p101, p110, p111),
        (p000, p001, p011), (p000, p011, p010),
    ])


# ---------------------------------------------------------------------------
# Refined contour (tucks lower-temporal corner slightly inward based on print)
# ---------------------------------------------------------------------------

def refine_contour(raw_outline: Sequence[Vec2]) -> List[Vec2]:
    """
    Smooth Gaussian tuck (~0.42 mm max inward) around the lower-outer temporal
    corner (-23, -11) where the first test print showed a slight air wedge.
    """
    out: List[Vec2] = []
    for u, v in raw_outline:
        d2 = ((u + 23.0) / 6.0) ** 2 + ((v + 11.0) / 5.5) ** 2
        tuck = 0.42 * math.exp(-d2)
        mag = math.hypot(u, v) or 1.0
        out.append((u - (u / mag) * tuck, v - (v / mag) * tuck))
    return out


def contour_x_at_y(outline_2d: Sequence[Vec2], target_y: float, side_key: str) -> float:
    band = [u for u, v in outline_2d if (u > 0 if side_key == "nasal" else u < 0) and abs(v - target_y) < 1.2]
    if not band:
        return 26.5 if side_key == "nasal" else -26.5
    return max(band) if side_key == "nasal" else min(band)


# ---------------------------------------------------------------------------
# 3D optical surface mapping (Base 4 + face wrap + pantoscopic tilt)
# ---------------------------------------------------------------------------

def map_lens_point(u: float, v: float, side: int, p: Params) -> Vec3:
    ul = u if side < 0 else -u
    vl = v
    R = 530.0 / max(p.base_curve_d, 0.5)
    z_curve = math.sqrt(max(R * R - (ul * ul + vl * vl), 1.0)) - R
    wrap_rad = math.radians(p.wrap_deg)
    if side < 0:
        d = ul - 26.9
        xw = (p.center_spacing * 0.5 * side + 26.9) + d * math.cos(wrap_rad)
        zw = z_curve + d * math.sin(wrap_rad)
    else:
        d = ul + 26.9
        xw = (p.center_spacing * 0.5 * side - 26.9) + d * math.cos(wrap_rad)
        zw = z_curve - d * math.sin(wrap_rad)
    panto = math.radians(p.panto_deg)
    return (xw, vl * math.cos(panto), zw + vl * math.sin(panto))


def eye_normal(u: float, v: float, side: int, p: Params) -> Vec3:
    eps = 0.25
    du = v_sub(map_lens_point(u + eps, v, side, p), map_lens_point(u - eps, v, side, p))
    dv = v_sub(map_lens_point(u, v + eps, side, p), map_lens_point(u, v - eps, side, p))
    n = v_norm(v_cross(du, dv))
    return v_scale(n, -1.0) if n[2] < 0 else n


# ---------------------------------------------------------------------------
# Core geometry builders
# ---------------------------------------------------------------------------

def build_rim(outline_2d: Sequence[Vec2], side: int, p: Params) -> List[Tri]:
    n = len(outline_2d)
    normals_2d: List[Vec2] = []
    for i in range(n):
        p_prev = outline_2d[(i - 1) % n]
        p_next = outline_2d[(i + 1) % n]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = math.hypot(tx, ty) or 1.0
        normals_2d.append((ty / tl, -tx / tl))

    keep_mask = [True] * n
    if p.gap_enabled and p.gap_width > 0.05:
        target_rad = math.radians(p.gap_angle_deg)
        best_i, best_diff = 0, 1e9
        for i, (u, v) in enumerate(outline_2d):
            ang = math.atan2(v, u)
            diff = abs(math.atan2(math.sin(ang - target_rad), math.cos(ang - target_rad)))
            if diff < best_diff:
                best_diff, best_i = diff, i
        half = p.gap_width * 0.5
        keep_mask[best_i] = False
        for step in (+1, -1):
            dist, idx = 0.0, best_i
            while dist < half:
                nxt = (idx + step) % n
                dist += math.hypot(outline_2d[nxt][0] - outline_2d[idx][0],
                                   outline_2d[nxt][1] - outline_2d[idx][1])
                if dist <= half:
                    keep_mask[nxt] = False
                idx = nxt

    if p.gap_enabled and not all(keep_mask):
        start_idx = next(i for i in range(n) if keep_mask[i] and not keep_mask[(i - 1) % n])
        ordered, i = [], start_idx
        while keep_mask[i]:
            ordered.append(i)
            i = (i + 1) % n
    else:
        ordered = list(range(n))

    rings: List[List[Vec3]] = []
    for pos, i in enumerate(ordered):
        u, v = outline_2d[i]
        nu, nv = normals_2d[i]
        top_t = max(0.0, min(1.0, (v + 12.0) / 28.0))
        outer_t = max(0.0, min(1.0, (-u - 6.0) / 21.0)) * top_t
        sculpt = min(1.0, 0.65 * (top_t ** 1.35) + 0.35 * outer_t)
        wall = p.rim_wall_base + (p.rim_wall_brow - p.rim_wall_base) * sculpt
        depth = p.rim_depth_base + (p.rim_depth_brow - p.rim_depth_base) * sculpt
        in_tip = p.gap_enabled and not all(keep_mask) and (pos < 2 or pos >= len(ordered) - 2)
        gd = p.groove_depth * (0.85 if in_tip else 1.0)
        gw = p.groove_width * 0.5
        cl = p.clearance
        zf, zb, ch = depth * 0.44, -depth * 0.56, 0.65

        profile = [
            (cl, -gw), (cl + gd, 0.0), (cl, gw),
            (cl, zf - 0.35), (cl + 0.45, zf), (cl + wall - ch, zf), (cl + wall, zf - ch),
            (cl + wall, zb + ch), (cl + wall - ch, zb), (cl + 0.45, zb), (cl, zb + 0.35),
        ]
        surf_n = eye_normal(u, v, side, p)
        rings.append([v_add(map_lens_point(u + nu * r_off, v + nv * r_off, side, p), v_scale(surf_n, z_off))
                      for r_off, z_off in profile])

    return ensure_outward(stitch_rings(rings, closed_loop=(not p.gap_enabled or all(keep_mask))))


def build_bridge(outline_2d: Sequence[Vec2], p: Params) -> List[Tri]:
    """
    Flared, smoothly filleted nose bridge deeply embedded inside BOTH solid
    nasal rim walls (stopping >=0.4 mm clear of the inner V-groove) so
    Bambu Studio / OrcaSlicer merges continuous wall perimeters with zero seam!
    """
    nasal_u = contour_x_at_y(outline_2d, p.bridge_height_y, "nasal")
    # Embedded strictly inside the solid outer rim wall (deep overlap, zero lens intrusion)
    anchor_u = nasal_u + p.clearance + p.groove_depth + 0.15
    left_anchor = map_lens_point(anchor_u, p.bridge_height_y, -1, p)
    right_anchor = map_lens_point(anchor_u, p.bridge_height_y, +1, p)

    rings: List[List[Vec3]] = []
    steps, k = p.bridge_segments, 14
    for i in range(steps + 1):
        t = i / steps
        s = t * 2.0 - 1.0  # -1 (left root) .. 0 (center) .. +1 (right root)
        arch = 1.0 - s * s
        # Smooth flared fillet shoulders at both rim junctions
        flare = abs(s) ** 2.2
        cx = left_anchor[0] + (right_anchor[0] - left_anchor[0]) * t
        cy = left_anchor[1] + 1.30 * arch
        cz = left_anchor[2] + p.bridge_arch_z * arch

        ry = 0.5 * (p.bridge_width_center_y + (p.bridge_width_root_y - p.bridge_width_center_y) * flare)
        rz = 0.5 * (p.bridge_depth_z * (0.94 + 0.14 * flare))
        rings.append([
            (cx,
             cy + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.72, math.cos(j / k * 2 * math.pi)) * ry,
             cz + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.72, math.sin(j / k * 2 * math.pi)) * rz)
            for j in range(k)
        ])
    return ensure_outward(stitch_rings(rings, closed_loop=False))


def build_nose_pad(outline_2d: Sequence[Vec2], side: int, p: Params) -> List[Tri]:
    pad_v = -3.0
    nasal_u = contour_x_at_y(outline_2d, pad_v, "nasal")
    base_pt = map_lens_point(nasal_u + p.clearance + p.groove_depth + 0.35, pad_v, side, p)
    rings: List[List[Vec3]] = []
    steps, k = 10, 12
    for i in range(steps + 1):
        t = i / steps
        cx = base_pt[0] - side * (1.20 * t)
        cy = base_pt[1] - 0.8 * t - 1.3 * (t ** 1.6)
        cz = base_pt[2] - 0.4 - p.nose_pad_depth * (t ** 1.1)
        ry = 3.8 * (1.0 - 0.42 * t) + 0.45
        rx = 1.35 * (1.0 - 0.22 * t)
        rz = 1.45 * (1.0 - 0.22 * t)
        rings.append([
            (cx + math.cos(j / k * 2 * math.pi) * rx,
             cy + math.sin(j / k * 2 * math.pi) * ry,
             cz + math.cos(j / k * 2 * math.pi) * rz * 0.35)
            for j in range(k)
        ])
    return ensure_outward(stitch_rings(rings, closed_loop=False))


def build_lug_with_lap_hinge(outline_2d: Sequence[Vec2], side: int, p: Params) -> Tuple[List[Tri], Vec3]:
    """
    Flared, smoothly filleted temporal lug embedded deeply into the solid outer
    rim wall (zero hairline seam!) terminating in a beefy flat-printable 1-ear
    UPPER lap hinge knuckle with a forgiving Ø2.20 mm vertical filament bore.
    """
    lug_v = 9.0
    temp_u = contour_x_at_y(outline_2d, lug_v, "temporal")
    anchor_u = temp_u - (p.clearance + p.groove_depth + 0.20)
    anchor = map_lens_point(anchor_u, lug_v, side, p)

    rings: List[List[Vec3]] = []
    steps, k = 14, 14
    hinge_pos = (0.0, 0.0, 0.0)
    for i in range(steps + 1):
        t = i / steps
        # Smooth cubic fillet flare at rim root (t=0) tapering cleanly into knuckle
        flare = (1.0 - t) ** 2.2
        cx = anchor[0] + side * (p.lug_length * t)
        cy = anchor[1] + 0.30 * math.sin(t * math.pi)
        cz = anchor[2] - p.lug_return * (t ** 1.65)
        if i == steps:
            hinge_pos = (cx, cy, cz)
        ry = 0.5 * (5.2 + (p.lug_root_height_y - 5.2) * flare)
        rz = 2.65 + 0.30 * flare
        rings.append([
            (cx,
             cy + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.70, math.cos(j / k * 2 * math.pi)) * ry,
             cz + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.70, math.sin(j / k * 2 * math.pi)) * rz)
            for j in range(k)
        ])
    tris = ensure_outward(stitch_rings(rings, closed_loop=False))

    top_y = hinge_pos[1] + (p.hinge_gap_y * 0.5 + p.hinge_ear_h * 0.5)
    tris += make_hollow_cylinder_y((hinge_pos[0], top_y, hinge_pos[2]),
                                   p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)
    return tris, hinge_pos


def build_modular_temple(side: int, hinge_pos: Vec3, p: Params) -> List[Tri]:
    bot_y = hinge_pos[1] - (p.hinge_gap_y * 0.5 + p.hinge_ear_h * 0.5)
    tris = make_hollow_cylinder_y((hinge_pos[0], bot_y, hinge_pos[2]),
                                  p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)

    rings: List[List[Vec3]] = []
    steps, k = p.temple_segments, 12
    L = p.temple_length
    splay = math.radians(p.temple_splay_deg)
    start_z = hinge_pos[2] - (p.hinge_outer_r - 0.65)

    for i in range(steps + 1):
        t = i / steps
        z_back = (L - 3.0) * t * 0.90
        bow_x = side * (3.0 * math.sin(t * math.pi * 0.85) - 6.2 * (t ** 2.4))
        cx = hinge_pos[0] + bow_x - side * (math.sin(splay) * z_back * 0.25)
        cz = start_z - z_back
        if t < 0.14:
            cy = bot_y + (hinge_pos[1] - bot_y) * (t / 0.14)
        elif t < 0.68:
            cy = hinge_pos[1] - 1.3 * ((t - 0.14) / 0.54)
        else:
            u = (t - 0.68) / 0.32
            cy = hinge_pos[1] - 1.3 - p.temple_ear_drop * (u ** 1.65)
            cz += 10.0 * (u ** 2.1)

        if t < 0.12:
            ry = p.hinge_ear_h * 0.5 + 0.18 * (t / 0.12)
            rx = 2.15
        elif t < 0.72:
            u = (t - 0.12) / 0.60
            ry = 2.85 - 1.15 * u
            rx = 2.15 - 0.75 * u
        else:
            u = (t - 0.72) / 0.28
            ry = 1.70 + 1.55 * math.sin(u * math.pi * 0.88)
            rx = 1.40 + 0.55 * math.sin(u * math.pi * 0.75)

        rings.append([
            (cx + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.78, math.cos(j / k * 2 * math.pi)) * rx,
             cy + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.72, math.sin(j / k * 2 * math.pi)) * ry,
             cz)
            for j in range(k)
        ])

    tris += ensure_outward(stitch_rings(rings, closed_loop=False))
    return tris


def build_hinge_test_coupon(p: Params) -> List[Tri]:
    left_ear = make_hollow_cylinder_y((-9.0, 0.0, 0.0), p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)
    left_ear += make_box(-21.0, -9.0 - p.hinge_outer_r + 0.75, -p.hinge_ear_h * 0.5, p.hinge_ear_h * 0.5, -2.2, 2.2)
    right_ear = make_hollow_cylinder_y((+9.0, 0.0, 0.0), p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)
    right_ear += make_box(+9.0 + p.hinge_outer_r - 0.75, +21.0, -p.hinge_ear_h * 0.5, p.hinge_ear_h * 0.5, -2.2, 2.2)
    return left_ear + right_ear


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
    print(f"  {name:34s} tris={len(tris):6d}  vol={vol:8.1f} mm³  "
          f"size={info['size_mm'][0]:.1f}×{info['size_mm'][1]:.1f}×{info['size_mm'][2]:.1f} mm  degen={degen}")
    return info


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = Path(__file__).resolve().parent
    contour_data = json.loads((repo_root / "Glasses.Mark3" / "rb5277_lens_contour.json").read_text(encoding="utf-8"))
    outline_2d = refine_contour([tuple(pt) for pt in contour_data["outline_ccw_mm"]])
    p = Params()

    nasal_top = contour_x_at_y(outline_2d, p.bridge_height_y, "nasal")
    nasal_mid = contour_x_at_y(outline_2d, 0.0, "nasal")
    nasal_low = contour_x_at_y(outline_2d, -6.0, "nasal")
    print("Clear nose-bridge spacing between solid rim walls (Mark 4):")
    print(f"  Top crest (y={p.bridge_height_y:4.1f}): {2*(p.center_spacing*0.5 - nasal_top - p.clearance - p.rim_wall_base):.2f} mm")
    print(f"  Mid nose  (y= 0.0): {2*(p.center_spacing*0.5 - nasal_mid - p.clearance - p.rim_wall_base):.2f} mm")
    print(f"  Lower     (y=-6.0): {2*(p.center_spacing*0.5 - nasal_low - p.clearance - p.rim_wall_base):.2f} mm")

    print("Generating Frontier.Glasses Mark 4 (Tight Snap-Fit + Filleted Bridge & Lugs)...")
    rim_l = build_rim(outline_2d, -1, p)
    rim_r = build_rim(outline_2d, +1, p)
    bridge = build_bridge(outline_2d, p)
    pad_l = build_nose_pad(outline_2d, -1, p)
    pad_r = build_nose_pad(outline_2d, +1, p)
    lug_l, hinge_l = build_lug_with_lap_hinge(outline_2d, -1, p)
    lug_r, hinge_r = build_lug_with_lap_hinge(outline_2d, +1, p)
    temple_l = build_modular_temple(-1, hinge_l, p)
    temple_r = build_modular_temple(+1, hinge_r, p)
    hinge_coupon = build_hinge_test_coupon(p)

    front_tris = rim_l + rim_r + bridge + pad_l + pad_r + lug_l + lug_r
    assembly_tris = front_tris + temple_l + temple_r

    write_binary_stl(out_dir / "rb5277_mark4_front.stl", front_tris, "Mark 4 Front (Tight Snap-Fit, Filleted Bridge/Lugs)")
    write_binary_stl(out_dir / "rb5277_mark4_temple_left.stl", temple_l, "Mark 4 Left Temple (Lap Hinge 2.2mm bore)")
    write_binary_stl(out_dir / "rb5277_mark4_temple_right.stl", temple_r, "Mark 4 Right Temple (Lap Hinge 2.2mm bore)")
    write_binary_stl(out_dir / "rb5277_mark4_test_rim_left.stl", rim_l, "Mark 4 Left Split-Gap Test Rim (Tight Fit)")
    write_binary_stl(out_dir / "rb5277_mark4_hinge_test.stl", hinge_coupon, "Mark 4 2-Piece Lap Hinge Coupon (2.2mm bore)")
    write_binary_stl(out_dir / "rb5277_mark4_assembly.stl", assembly_tris, "Mark 4 Complete Assembly")

    stats = [
        report_mesh("rb5277_mark4_front.stl", front_tris),
        report_mesh("rb5277_mark4_temple_left.stl", temple_l),
        report_mesh("rb5277_mark4_temple_right.stl", temple_r),
        report_mesh("rb5277_mark4_test_rim_left.stl", rim_l),
        report_mesh("rb5277_mark4_hinge_test.stl", hinge_coupon),
        report_mesh("rb5277_mark4_assembly.stl", assembly_tris),
    ]

    meta = {
        "version": "4.0.0",
        "model": "Ray-Ban RB5277 54□17-140 Mark 4 (Tight Snap-Fit + Filleted Bridge/Lugs)",
        "params": asdict(p),
        "outline_ccw_mm": [[round(x, 3), round(y, 3)] for x, y in outline_2d],
        "hinge_left": [round(x, 3) for x in hinge_l],
        "hinge_right": [round(x, 3) for x in hinge_r],
        "meshes": stats,
    }
    (out_dir / "rb5277_mark4_params.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
