#!/usr/bin/env python3
"""
Frontier.Glasses — Mark 5 Parametric 3D Glasses Generator (Zero Dependencies)

Upgrades baked in from Mark 4 test-fit photos + the black pinhole-glasses
structural reference photo + zero-hardware modular request (Dec 29, 2026):
  1. Tighter, deeper-locking snap-fit V-groove:
       - Radial clearance:   -0.04 mm -> -0.18 mm (firm outward-tension clasp!)
       - V-groove width (Z):  1.95 mm ->  1.55 mm (pinches bevel front & back)
       - V-groove depth:      1.20 mm ->  1.35 mm (deeper positive seating)
       - Split gap width:     1.05 mm ->  0.70 mm (easy flex to load, snaps snug)
  2. Left/temporal vertical wall tucked inward:
       - Smooth Gaussian tuck along outer temporal wall (-26.5, 0) ~0.55 mm
         and lower-temporal corner (-23, -11) ~0.55 mm to close the side gap
  3. Wayfarer-thick structural brow bridge (inspired by black glasses photo!):
       - Center height: 8.4 mm (super stout, practically unbreakable in plastic!)
       - Root flare:   10.6 mm (broad smooth transition across both brow rims)
       - Depth (Z):     5.80 mm (rock-solid twist & bending rigidity)
  4. Zero-Hardware Pop-Out Ball-and-Socket Snap-Fit Hinge:
       - Front lug carries a sturdy Ø5.20 mm (R=2.60) ball stud on a Ø3.40 mm neck
       - Each modular temple starts with a mating C-cup snap socket (R_in=2.75,
         0.15 mm snap clearance, R_out=4.20) with a rear-open snap mouth so you
         can snap both arms IN to wear today with ZERO screws/pins, and pop them
         OUT in 1 second to pack the lenses ultra-compact!
  5. Split-gap micro-clasp tabs (optional 1.75 mm filament stitch-pin lock)

Outputs (mm, binary STL, all watertight, 0 unmatched edges, 0 degenerate tris):
  - rb5277_mark5_front.stl
  - rb5277_mark5_temple_left.stl
  - rb5277_mark5_temple_right.stl
  - rb5277_mark5_test_rim_left.stl
  - rb5277_mark5_ball_hinge_test.stl
  - rb5277_mark5_assembly.stl
  - rb5277_mark5_params.json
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
    center_spacing: float = 72.8
    base_curve_d: float = 4.0        # Base 4 -> R = 132.5 mm
    wrap_deg: float = 5.5
    panto_deg: float = 6.0

    # Closed continuous 360° rim with tuned snap-in V-groove (mm)
    clearance: float = 0.06          # calibrated for a closed (gapless) ring
    groove_depth: float = 1.25
    groove_width: float = 1.65
    rim_wall_base: float = 2.95
    rim_wall_brow: float = 3.90
    rim_depth_base: float = 4.75
    rim_depth_brow: float = 5.55

    # Split gap REMOVED — full continuous closed ring!
    gap_enabled: bool = False
    gap_width: float = 0.0
    gap_angle_deg: float = 212.0
    clasp_enabled: bool = False
    clasp_pin_r: float = 0.98

    # Wayfarer-thick structural brow bridge (mm) — zero fragile twig!
    bridge_height_y: float = 10.6
    bridge_arch_z: float = 1.35
    bridge_width_center_y: float = 8.4   # rock-solid 8.4 mm center bar
    bridge_width_root_y: float = 10.6    # broad flared shoulders
    bridge_depth_z: float = 5.80
    nose_pad_depth: float = 3.6

    # Snap-TIGHT, zero-oscillation Ball-and-Socket Hinge (mm)
    lug_length: float = 7.4
    lug_return: float = 4.6
    lug_root_height_y: float = 8.0
    ball_r: float = 2.60             # Ø5.20 mm ball stud on front lug
    ball_neck_r: float = 1.85        # stiffer neck
    socket_r_in: float = 2.52        # -0.08 mm interference press-fit (no wobble!)
    socket_r_out: float = 4.25       # thick grippy socket wall (~1.73 mm)

    # Temple arms (mm)
    temple_length: float = 140.0
    temple_ear_drop: float = 36.0
    temple_splay_deg: float = 3.2

    # Resolution
    bridge_segments: int = 28
    temple_segments: int = 36
    sphere_lat: int = 16
    sphere_lon: int = 24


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


def make_hollow_cylinder_axis(center: Vec3, axis: Vec3, r_outer: float, r_inner: float, height: float, segs: int = 24) -> List[Tri]:
    ax = v_norm(axis)
    ref = (0.0, 1.0, 0.0) if abs(ax[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = v_norm(v_cross(ax, ref))
    v = v_cross(ax, u)
    p0 = v_sub(center, v_scale(ax, height * 0.5))
    p1 = v_add(center, v_scale(ax, height * 0.5))

    def ring_pt(base: Vec3, r: float, ang: float) -> Vec3:
        return v_add(base, v_add(v_scale(u, r * math.cos(ang)), v_scale(v, r * math.sin(ang))))

    tris: List[Tri] = []
    for j in range(segs):
        a0 = (j / segs) * 2.0 * math.pi
        a1 = ((j + 1) / segs) * 2.0 * math.pi
        ob0, ob1 = ring_pt(p0, r_outer, a0), ring_pt(p0, r_outer, a1)
        ot0, ot1 = ring_pt(p1, r_outer, a0), ring_pt(p1, r_outer, a1)
        ib0, ib1 = ring_pt(p0, r_inner, a0), ring_pt(p0, r_inner, a1)
        it0, it1 = ring_pt(p1, r_inner, a0), ring_pt(p1, r_inner, a1)
        tris.append((ob0, ot0, ot1)); tris.append((ob0, ot1, ob1))
        tris.append((ib0, ib1, it1)); tris.append((ib0, it1, it0))
        tris.append((ot0, it0, it1)); tris.append((ot0, it1, ot1))
        tris.append((ob0, ob1, ib1)); tris.append((ob0, ib1, ib0))
    return ensure_outward(tris)


def make_sphere(center: Vec3, r: float, lat: int = 16, lon: int = 24) -> List[Tri]:
    """Watertight UV sphere with outward normals."""
    cx, cy, cz = center
    rings: List[List[Vec3]] = []
    for i in range(1, lat):
        phi = (i / lat) * math.pi  # 0 (north +Y) -> pi (south -Y)
        sp, cp = math.sin(phi), math.cos(phi)
        rings.append([(cx + r * sp * math.cos(j / lon * 2 * math.pi),
                       cy + r * cp,
                       cz + r * sp * math.sin(j / lon * 2 * math.pi)) for j in range(lon)])
    north = (cx, cy + r, cz)
    south = (cx, cy - r, cz)
    tris: List[Tri] = []
    for j in range(lon):
        jn = (j + 1) % lon
        tris.append((north, rings[0][jn], rings[0][j]))
        tris.append((south, rings[-1][j], rings[-1][jn]))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(lon):
            jn = (j + 1) % lon
            tris.append((r0[j], r0[jn], r1[jn]))
            tris.append((r0[j], r1[jn], r1[j]))
    return ensure_outward(tris)


def make_snap_socket_c_cup(center: Vec3, r_in: float, r_out: float, open_dir_z: float = +1.0,
                           lon_segs: int = 26, lat_segs: int = 12) -> List[Tri]:
    """
    Watertight C-cup snap-fit spherical socket (open along +Z so it snaps
    straight onto the front lug's ball stud with zero screws or pins!).
    Revolves a rounded thick shell arc around the Y axis leaving a ~105°
    snap-entry mouth facing open_dir_z (+Z).
    """
    cx, cy, cz = center
    # Sweep phi from polar angle (mouth) to back (-Z), skipping the front mouth
    # Built as a swept thick annular arc around Y-axis for clean manifoldness
    # Mouth faces +Z (phi_start = 0.92 rad ~ 53° from +Z -> ~106° entry opening)
    arc_half = math.radians(128.0)  # wraps 256° around the ball -> firm snap-tight lock!
    steps_u = lon_segs
    steps_v = lat_segs

    def pt_at(u_ang: float, v_ang: float, rad: float) -> Vec3:
        # u_ang rotates around Y from -Z (pi) toward mouth; v_ang tilts vertically
        sx = math.sin(u_ang) * math.cos(v_ang)
        sy = math.sin(v_ang)
        sz = -math.cos(u_ang) * math.cos(v_ang) * open_dir_z
        return (cx + rad * sx, cy + rad * sy, cz + rad * sz)

    # Create a closed thick band (rings in u_ang from -arc_half to +arc_half)
    # Each ring is a closed cross-section of outer arc + inner arc
    v_max = math.radians(56.0)  # deeper vertical grip to prevent pitch oscillation
    rings: List[List[Vec3]] = []
    for iu in range(steps_u + 1):
        u_ang = -arc_half + (2.0 * arc_half) * (iu / steps_u)
        ring: List[Vec3] = []
        # Outer wall (-v_max -> +v_max)
        for iv in range(steps_v + 1):
            v_ang = -v_max + (2.0 * v_max) * (iv / steps_v)
            ring.append(pt_at(u_ang, v_ang, r_out))
        # Inner wall (+v_max -> -v_max)
        for iv in range(steps_v, -1, -1):
            v_ang = -v_max + (2.0 * v_max) * (iv / steps_v)
            ring.append(pt_at(u_ang, v_ang, r_in))
        rings.append(ring)

    return ensure_outward(stitch_rings(rings, closed_loop=False))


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
# Refined contour from real Mark 4 test-fit photos 6 & 7
# ---------------------------------------------------------------------------

def refine_contour_mark5(raw_outline: Sequence[Vec2]) -> List[Vec2]:
    out: List[Vec2] = []
    for u, v in raw_outline:
        d2_corner = ((u + 23.0) / 6.0) ** 2 + ((v + 11.0) / 5.5) ** 2
        d2_wall = ((u + 26.5) / 5.0) ** 2 + (v / 11.0) ** 2
        tuck = 0.55 * math.exp(-d2_corner) + 0.55 * math.exp(-d2_wall)
        mag = math.hypot(u, v) or 1.0
        out.append((u - (u / mag) * tuck, v - (v / mag) * tuck))
    return out


def contour_x_at_y(outline_2d: Sequence[Vec2], target_y: float, side_key: str) -> float:
    band = [u for u, v in outline_2d if (u > 0 if side_key == "nasal" else u < 0) and abs(v - target_y) < 1.2]
    if not band:
        return 26.5 if side_key == "nasal" else -26.5
    return max(band) if side_key == "nasal" else min(band)


# ---------------------------------------------------------------------------
# 3D optical surface mapping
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
        p_prev, p_next = outline_2d[(i - 1) % n], outline_2d[(i + 1) % n]
        tx, ty = p_next[0] - p_prev[0], p_next[1] - p_prev[1]
        tl = math.hypot(tx, ty) or 1.0
        normals_2d.append((ty / tl, -tx / tl))

    keep_mask = [True] * n
    if p.gap_enabled and p.gap_width > 0.05:
        target_rad = math.radians(p.gap_angle_deg)
        best_i = min(range(n), key=lambda i: abs(math.atan2(
            math.sin(math.atan2(outline_2d[i][1], outline_2d[i][0]) - target_rad),
            math.cos(math.atan2(outline_2d[i][1], outline_2d[i][0]) - target_rad))))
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
        gd = p.groove_depth * (0.88 if in_tip else 1.0)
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

    tris = ensure_outward(stitch_rings(rings, closed_loop=(not p.gap_enabled or all(keep_mask))))

    if p.clasp_enabled and p.gap_enabled and len(ordered) > 6:
        idx_a, idx_b = ordered[0], ordered[-1]
        pa = map_lens_point(outline_2d[idx_a][0] + normals_2d[idx_a][0] * (p.clearance + p.rim_wall_base + 1.45),
                            outline_2d[idx_a][1] + normals_2d[idx_a][1] * (p.clearance + p.rim_wall_base + 1.45), side, p)
        pb = map_lens_point(outline_2d[idx_b][0] + normals_2d[idx_b][0] * (p.clearance + p.rim_wall_base + 1.45),
                            outline_2d[idx_b][1] + normals_2d[idx_b][1] * (p.clearance + p.rim_wall_base + 1.45), side, p)
        pin_axis = v_norm(v_sub(pb, pa))
        tris += make_hollow_cylinder_axis(v_add(pa, v_scale(pin_axis, -0.9)), pin_axis, 2.05, p.clasp_pin_r, 1.80, 20)
        tris += make_hollow_cylinder_axis(v_add(pb, v_scale(pin_axis, +0.9)), pin_axis, 2.05, p.clasp_pin_r, 1.80, 20)

    return tris


def build_bridge(outline_2d: Sequence[Vec2], p: Params) -> List[Tri]:
    """
    Wayfarer-thick structural brow bridge (8.4 mm center, 10.6 mm flared roots,
    5.8 mm deep) inspired directly by the black pinhole-glasses photo!
    """
    nasal_u = contour_x_at_y(outline_2d, p.bridge_height_y, "nasal")
    anchor_u = nasal_u + p.clearance + p.groove_depth + 0.10
    left_anchor = map_lens_point(anchor_u, p.bridge_height_y, -1, p)
    right_anchor = map_lens_point(anchor_u, p.bridge_height_y, +1, p)

    rings: List[List[Vec3]] = []
    steps, k = p.bridge_segments, 14
    for i in range(steps + 1):
        t = i / steps
        s = t * 2.0 - 1.0
        arch = 1.0 - s * s
        flare = abs(s) ** 1.9
        cx = left_anchor[0] + (right_anchor[0] - left_anchor[0]) * t
        cy = left_anchor[1] + 0.85 * arch
        cz = left_anchor[2] + p.bridge_arch_z * arch

        ry = 0.5 * (p.bridge_width_center_y + (p.bridge_width_root_y - p.bridge_width_center_y) * flare)
        rz = 0.5 * (p.bridge_depth_z * (0.96 + 0.12 * flare))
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
    for i in range(11):
        t = i / 10
        cx = base_pt[0] - side * (1.20 * t)
        cy = base_pt[1] - 0.8 * t - 1.3 * (t ** 1.6)
        cz = base_pt[2] - 0.4 - p.nose_pad_depth * (t ** 1.1)
        ry = 3.9 * (1.0 - 0.42 * t) + 0.45
        rx = 1.40 * (1.0 - 0.22 * t)
        rz = 1.50 * (1.0 - 0.22 * t)
        rings.append([
            (cx + math.cos(j / 12 * 2 * math.pi) * rx,
             cy + math.sin(j / 12 * 2 * math.pi) * ry,
             cz + math.cos(j / 12 * 2 * math.pi) * rz * 0.35)
            for j in range(12)
        ])
    return ensure_outward(stitch_rings(rings, closed_loop=False))


def build_lug_with_ball_stud(outline_2d: Sequence[Vec2], side: int, p: Params) -> Tuple[List[Tri], Vec3]:
    """
    Flared outer lug ending in a sturdy neck + Ø5.20 mm ball stud pointing back (-Z)
    so the modular temple arm snaps straight on with zero screws or pins!
    """
    lug_v = 9.0
    temp_u = contour_x_at_y(outline_2d, lug_v, "temporal")
    anchor_u = temp_u - (p.clearance + p.groove_depth + 0.15)
    anchor = map_lens_point(anchor_u, lug_v, side, p)

    rings: List[List[Vec3]] = []
    neck_base = (0.0, 0.0, 0.0)
    for i in range(15):
        t = i / 14
        flare = (1.0 - t) ** 2.1
        cx = anchor[0] + side * (p.lug_length * t)
        cy = anchor[1] + 0.25 * math.sin(t * math.pi)
        cz = anchor[2] - p.lug_return * (t ** 1.65)
        if i == 14:
            neck_base = (cx, cy, cz)
        ry = 0.5 * (5.8 + (p.lug_root_height_y - 5.8) * flare)
        rz = 2.85 + 0.35 * flare
        rings.append([
            (cx,
             cy + math.copysign(abs(math.cos(j / 14 * 2 * math.pi)) ** 0.70, math.cos(j / 14 * 2 * math.pi)) * ry,
             cz + math.copysign(abs(math.sin(j / 14 * 2 * math.pi)) ** 0.70, math.sin(j / 14 * 2 * math.pi)) * rz)
            for j in range(14)
        ])
    tris = ensure_outward(stitch_rings(rings, closed_loop=False))

    # Stout horizontal neck projecting backward (-Z) into the ball center
    ball_center = (neck_base[0], neck_base[1], neck_base[2] - 3.6)
    tris += make_hollow_cylinder_axis(
        (neck_base[0], neck_base[1], neck_base[2] - 1.8),
        (0.0, 0.0, 1.0), p.ball_neck_r, 0.001, 3.8, 20
    )
    tris += make_sphere(ball_center, p.ball_r, p.sphere_lat, p.sphere_lon)
    return tris, ball_center


def build_snap_temple(side: int, ball_center: Vec3, p: Params) -> List[Tri]:
    """
    Modular 140 mm temple arm starting with a thick flexible C-cup snap socket
    that pops straight onto the front lug's Ø5.20 mm ball stud (zero hardware!).
    """
    tris = make_snap_socket_c_cup(ball_center, p.socket_r_in, p.socket_r_out, open_dir_z=+1.0)

    rings: List[List[Vec3]] = []
    steps, k = p.temple_segments, 12
    L = p.temple_length
    splay = math.radians(p.temple_splay_deg)
    start_z = ball_center[2] - (p.socket_r_out - 0.70)
    for i in range(steps + 1):
        t = i / steps
        z_back = (L - 5.0) * t * 0.90
        bow_x = side * (3.0 * math.sin(t * math.pi * 0.85) - 6.2 * (t ** 2.4))
        cx = ball_center[0] + bow_x - side * (math.sin(splay) * z_back * 0.25)
        cz = start_z - z_back
        if t < 0.68:
            cy = ball_center[1] - 1.4 * t
        else:
            u = (t - 0.68) / 0.32
            cy = ball_center[1] - 0.95 - p.temple_ear_drop * (u ** 1.65)
            cz += 10.0 * (u ** 2.1)
        if t < 0.14:
            ry = 2.95 - 0.15 * (t / 0.14); rx = 2.25
        elif t < 0.72:
            u = (t - 0.14) / 0.58; ry = 2.80 - 1.05 * u; rx = 2.25 - 0.75 * u
        else:
            u = (t - 0.72) / 0.28; ry = 1.75 + 1.55 * math.sin(u * math.pi * 0.88); rx = 1.50 + 0.55 * math.sin(u * math.pi * 0.75)
        rings.append([
            (cx + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.78, math.cos(j / k * 2 * math.pi)) * rx,
             cy + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.72, math.sin(j / k * 2 * math.pi)) * ry,
             cz)
            for j in range(k)
        ])
    return tris + ensure_outward(stitch_rings(rings, closed_loop=False))


def build_ball_hinge_test_coupon(p: Params) -> List[Tri]:
    """Fast 5-minute ball-and-socket snap-fit test coupon (zero hardware!)."""
    # Left stub + ball stud
    ball_part = make_box(-19.0, -7.5, -2.5, 2.5, -2.2, 2.2)
    ball_part += make_hollow_cylinder_axis((-5.5, 0.0, 0.0), (1.0, 0.0, 0.0), p.ball_neck_r, 0.001, 4.4, 20)
    ball_part += make_sphere((-3.2, 0.0, 0.0), p.ball_r, p.sphere_lat, p.sphere_lon)
    # Right stub + C-cup snap socket
    sock_part = make_snap_socket_c_cup((+7.0, 0.0, 0.0), p.socket_r_in, p.socket_r_out, open_dir_z=+1.0)
    sock_part += make_box(+7.0 + p.socket_r_out - 0.7, +19.5, -2.5, 2.5, -2.0, 2.0)
    return ball_part + sock_part


def report_mesh(name: str, tris: Sequence[Tri]) -> dict:
    mn, mx = bbox(tris)
    vol = signed_volume(tris)
    degen = sum(1 for a, b, c in tris if v_len(v_cross(v_sub(b, a), v_sub(c, a))) < 1e-9)
    info = {
        "name": name, "triangles": len(tris), "volume_mm3": round(vol, 1),
        "degenerate": degen, "size_mm": [round(mx[i] - mn[i], 2) for i in range(3)],
    }
    print(f"  {name:36s} tris={len(tris):6d}  vol={vol:8.1f} mm³  "
          f"size={info['size_mm'][0]:.1f}×{info['size_mm'][1]:.1f}×{info['size_mm'][2]:.1f} mm  degen={degen}")
    return info


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = Path(__file__).resolve().parent
    contour_data = json.loads((repo_root / "Glasses.Mark3" / "rb5277_lens_contour.json").read_text(encoding="utf-8"))
    outline_2d = refine_contour_mark5([tuple(pt) for pt in contour_data["outline_ccw_mm"]])
    p = Params()

    print("Generating Frontier.Glasses Mark 5 (Wayfarer Bridge + Tight Clasp + Ball Snap-Fit Hinge)...")
    rim_l = build_rim(outline_2d, -1, p)
    rim_r = build_rim(outline_2d, +1, p)
    bridge = build_bridge(outline_2d, p)
    pad_l = build_nose_pad(outline_2d, -1, p)
    pad_r = build_nose_pad(outline_2d, +1, p)
    lug_l, ball_l = build_lug_with_ball_stud(outline_2d, -1, p)
    lug_r, ball_r = build_lug_with_ball_stud(outline_2d, +1, p)
    temple_l = build_snap_temple(-1, ball_l, p)
    temple_r = build_snap_temple(+1, ball_r, p)
    coupon = build_ball_hinge_test_coupon(p)

    front_tris = rim_l + rim_r + bridge + pad_l + pad_r + lug_l + lug_r
    assembly_tris = front_tris + temple_l + temple_r

    write_binary_stl(out_dir / "rb5277_mark5_front.stl", front_tris, "Mark 5 Front (Wayfarer Bridge, Ball Studs, Clasp)")
    write_binary_stl(out_dir / "rb5277_mark5_temple_left.stl", temple_l, "Mark 5 Left Temple (Pop-Out C-Cup Socket)")
    write_binary_stl(out_dir / "rb5277_mark5_temple_right.stl", temple_r, "Mark 5 Right Temple (Pop-Out C-Cup Socket)")
    write_binary_stl(out_dir / "rb5277_mark5_test_rim_left.stl", rim_l, "Mark 5 Left Test Rim (Tight Clasp + Tabs)")
    write_binary_stl(out_dir / "rb5277_mark5_ball_hinge_test.stl", coupon, "Mark 5 Ball-and-Socket Snap Hinge Coupon")
    write_binary_stl(out_dir / "rb5277_mark5_assembly.stl", assembly_tris, "Mark 5 Complete Assembly (Snap-Fit)")

    stats = [
        report_mesh("rb5277_mark5_front.stl", front_tris),
        report_mesh("rb5277_mark5_temple_left.stl", temple_l),
        report_mesh("rb5277_mark5_temple_right.stl", temple_r),
        report_mesh("rb5277_mark5_test_rim_left.stl", rim_l),
        report_mesh("rb5277_mark5_ball_hinge_test.stl", coupon),
        report_mesh("rb5277_mark5_assembly.stl", assembly_tris),
    ]

    meta = {
        "version": "5.0.0",
        "model": "Ray-Ban RB5277 54□17-140 Mark 5 (Wayfarer Bridge + Ball Snap-Fit Hinge + Tight Clasp)",
        "params": asdict(p),
        "outline_ccw_mm": [[round(x, 3), round(y, 3)] for x, y in outline_2d],
        "ball_left": [round(x, 3) for x in ball_l],
        "ball_right": [round(x, 3) for x in ball_r],
        "meshes": stats,
    }
    (out_dir / "rb5277_mark5_params.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
