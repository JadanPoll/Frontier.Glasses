#!/usr/bin/env python3
"""
Frontier.Glasses — Mark 3 Parametric 3D Glasses Generator (Zero Dependencies)

Built directly from the homography-rectified Ray-Ban RB5277 photo contour
(Glasses.Mark3/rb5277_lens_contour.json — 53.75 x 32.10 mm, 1520.9 mm^2)
measured from Images/RayBan.RB5277.Lens.02.LooseOnCard.jpg.

Upgrades over Mark 2:
  1. Direct photo-traced vector lens contour (visually verified overlay PNG/SVG)
  2. True modular desktop-FDM 3-knuckle barrel hinge using raw 1.75 mm filament
     as the hinge pin (zero tiny screws required!):
       - Front lug carries top & bottom vertical knuckles (2.1 mm each, 3.1 mm slot)
         with a vertical 2.00 mm bore + integrated hard 90-degree open stop
       - Each modular temple arm carries the mating center knuckle (2.7 mm tall,
         0.20 mm axial clearance top/bottom) with a matching 2.00 mm pin bore
  3. Retains Base 4 spherical lens curve (R = 132.5 mm), 5.5 deg face-form wrap,
     6.0 deg pantoscopic tilt, true internal V-groove, sculpted browline, arch
     bridge, integrated nose pads, and parametric split-gap snap-fit rims
  4. Emits fast test-print STLs (single-eye split-gap rim + 8-min hinge coupon)
     alongside separate modular temple STLs and the full front frame STL

Outputs (mm, binary STL, all watertight):
  - rb5277_mark3_front.stl
  - rb5277_mark3_temple_left.stl
  - rb5277_mark3_temple_right.stl
  - rb5277_mark3_test_rim_left.stl
  - rb5277_mark3_hinge_test.stl
  - rb5277_mark3_assembly.stl
  - rb5277_mark3_params.json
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
    # Nominal RB5277 54□17-140 dimensions (mm)
    center_spacing: float = 71.0     # 54 + 17
    base_curve_d: float = 4.0        # Base 4 -> R = 132.5 mm
    wrap_deg: float = 5.5
    panto_deg: float = 6.0

    # Rim & internal V-groove (mm)
    clearance: float = 0.22          # forgiving first-print radial clearance
    groove_depth: float = 1.15
    groove_width: float = 1.90
    rim_wall_base: float = 2.75
    rim_wall_brow: float = 3.65
    rim_depth_base: float = 4.40
    rim_depth_brow: float = 5.20

    # Split-gap snap-fit relief (mm)
    gap_enabled: bool = True
    gap_width: float = 1.60
    gap_angle_deg: float = 212.0     # lower-outer temporal corner

    # Bridge & nose pads (mm)
    bridge_height_y: float = 6.4
    bridge_arch_z: float = 1.8
    bridge_width_y: float = 4.9
    bridge_depth_z: float = 4.7
    nose_pad_depth: float = 4.4

    # Modular 1.75 mm Filament-Pin Barrel Hinge (mm)
    lug_length: float = 6.6
    lug_return: float = 4.8
    hinge_outer_r: float = 2.85      # knuckle outer radius (thick enough for FDM walls)
    hinge_pin_r: float = 1.00        # Ø2.00 mm hole for raw 1.75 mm filament pin
    hinge_ear_h: float = 2.10        # top & bottom lug ear height
    hinge_slot_h: float = 3.10       # clear slot height between lug ears
    hinge_center_h: float = 2.70     # mating temple center knuckle height (0.20 mm clearance/side)

    # Temple arms (mm)
    temple_length: float = 140.0
    temple_ear_drop: float = 36.0
    temple_splay_deg: float = 3.2

    # Resolution
    bridge_segments: int = 24
    temple_segments: int = 36
    hinge_radial_segs: int = 28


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
    if signed_volume(tris) < 0.0:
        return [(a, c, b) for (a, b, c) in tris]
    return tris


def translate_tris(tris: Sequence[Tri], offset: Vec3) -> List[Tri]:
    ox, oy, oz = offset
    return [((a[0]+ox, a[1]+oy, a[2]+oz), (b[0]+ox, b[1]+oy, b[2]+oz), (c[0]+ox, c[1]+oy, c[2]+oz)) for a, b, c in tris]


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
    m = len(rings)
    k = len(rings[0])
    limit = m if closed_loop else m - 1
    for i in range(limit):
        r0 = rings[i]
        r1 = rings[(i + 1) % m]
        for j in range(k):
            jn = (j + 1) % k
            tris.append((r0[j], r1[j], r1[jn]))
            tris.append((r0[j], r1[jn], r0[jn]))
    if not closed_loop:
        c0 = v_scale(sum_vecs(rings[0]), 1.0 / k)
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c0, rings[0][j], rings[0][jn]))
        c1 = v_scale(sum_vecs(rings[-1]), 1.0 / k)
        for j in range(k):
            jn = (j + 1) % k
            tris.append((c1, rings[-1][jn], rings[-1][j]))
    return tris


def make_hollow_cylinder_y(center: Vec3, r_outer: float, r_inner: float, height: float, segs: int = 28) -> List[Tri]:
    """
    Watertight vertical hollow cylinder (knuckle barrel) aligned with Y axis,
    so a vertical 1.75 mm filament pin passes straight down through the bore.
    """
    cx, cy, cz = center
    y0, y1 = cy - height * 0.5, cy + height * 0.5
    tris: List[Tri] = []
    for j in range(segs):
        a0 = (j / segs) * 2.0 * math.pi
        a1 = ((j + 1) / segs) * 2.0 * math.pi
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)

        ob0 = (cx + r_outer * c0, y0, cz + r_outer * s0)
        ob1 = (cx + r_outer * c1, y0, cz + r_outer * s1)
        ot0 = (cx + r_outer * c0, y1, cz + r_outer * s0)
        ot1 = (cx + r_outer * c1, y1, cz + r_outer * s1)

        ib0 = (cx + r_inner * c0, y0, cz + r_inner * s0)
        ib1 = (cx + r_inner * c1, y0, cz + r_inner * s1)
        it0 = (cx + r_inner * c0, y1, cz + r_inner * s0)
        it1 = (cx + r_inner * c1, y1, cz + r_inner * s1)

        # Outer wall
        tris.append((ob0, ot0, ot1))
        tris.append((ob0, ot1, ob1))
        # Inner wall (bore)
        tris.append((ib0, ib1, it1))
        tris.append((ib0, it1, it0))
        # Top ring face (+Y)
        tris.append((ot0, it0, it1))
        tris.append((ot0, it1, ot1))
        # Bottom ring face (-Y)
        tris.append((ob0, ob1, ib1))
        tris.append((ob0, ib1, ib0))
    return ensure_outward(tris)


def make_box(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> List[Tri]:
    p000 = (x0, y0, z0); p100 = (x1, y0, z0); p110 = (x1, y1, z0); p010 = (x0, y1, z0)
    p001 = (x0, y0, z1); p101 = (x1, y0, z1); p111 = (x1, y1, z1); p011 = (x0, y1, z1)
    tris = [
        (p001, p101, p111), (p001, p111, p011),  # +Z
        (p100, p000, p010), (p100, p010, p110),  # -Z
        (p011, p111, p110), (p011, p110, p010),  # +Y
        (p000, p100, p101), (p000, p101, p001),  # -Y
        (p101, p100, p110), (p101, p110, p111),  # +X
        (p000, p001, p011), (p000, p011, p010),  # -X
    ]
    return ensure_outward(tris)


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
    yw = vl * math.cos(panto)
    zw += vl * math.sin(panto)
    return (xw, yw, zw)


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
            (cl, -gw),
            (cl + gd, 0.0),
            (cl, gw),
            (cl, zf - 0.35),
            (cl + 0.45, zf),
            (cl + wall - ch, zf),
            (cl + wall, zf - ch),
            (cl + wall, zb + ch),
            (cl + wall - ch, zb),
            (cl + 0.45, zb),
            (cl, zb + 0.35),
        ]
        surf_n = eye_normal(u, v, side, p)
        rings.append([v_add(map_lens_point(u + nu * r_off, v + nv * r_off, side, p), v_scale(surf_n, z_off))
                      for r_off, z_off in profile])

    return ensure_outward(stitch_rings(rings, closed_loop=(not p.gap_enabled or all(keep_mask))))


def build_bridge(p: Params) -> List[Tri]:
    rings: List[List[Vec3]] = []
    x_span = p.center_spacing * 0.5 - 23.0
    steps, k = p.bridge_segments, 12
    for i in range(steps + 1):
        s = (i / steps) * 2.0 - 1.0
        arch = 1.0 - s * s
        cx = s * x_span
        cy = p.bridge_height_y + 1.35 * arch
        edge_pt = map_lens_point(25.2, p.bridge_height_y, -1, p)
        cz = edge_pt[2] + p.bridge_arch_z * arch
        ry = (p.bridge_width_y * 0.5) * (0.86 + 0.24 * (1.0 - arch))
        rz = (p.bridge_depth_z * 0.5) * (0.95 + 0.12 * (1.0 - arch))
        rings.append([
            (cx,
             cy + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.72, math.cos(j / k * 2 * math.pi)) * ry,
             cz + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.72, math.sin(j / k * 2 * math.pi)) * rz)
            for j in range(k)
        ])
    return ensure_outward(stitch_rings(rings, closed_loop=False))


def build_nose_pad(side: int, p: Params) -> List[Tri]:
    base_pt = map_lens_point(26.6, -2.5, side, p)
    rings: List[List[Vec3]] = []
    steps, k = 10, 10
    for i in range(steps + 1):
        t = i / steps
        cx = base_pt[0] - side * (0.6 + 2.1 * t)
        cy = base_pt[1] - 1.2 * t - 2.0 * (t ** 1.6)
        cz = base_pt[2] - 0.8 - p.nose_pad_depth * (t ** 1.15)
        ry = 3.8 * (1.0 - 0.48 * t) + 0.5
        rx = 1.45 * (1.0 - 0.25 * t)
        rz = 1.55 * (1.0 - 0.30 * t)
        rings.append([
            (cx + math.cos(j / k * 2 * math.pi) * rx,
             cy + math.sin(j / k * 2 * math.pi) * ry,
             cz + math.cos(j / k * 2 * math.pi) * rz * 0.4)
            for j in range(k)
        ])
    return ensure_outward(stitch_rings(rings, closed_loop=False))


def build_lug_with_hinge_fork(side: int, p: Params) -> Tuple[List[Tri], Vec3]:
    """
    Swept temporal lug terminating in a vertical 2-knuckle FDM filament-pin
    hinge fork (top & bottom barrels + hard 90-degree open stop lip).
    """
    anchor = map_lens_point(-26.4, 9.0, side, p)
    rings: List[List[Vec3]] = []
    steps, k = 12, 12
    hinge_pos = (0.0, 0.0, 0.0)
    for i in range(steps + 1):
        t = i / steps
        cx = anchor[0] + side * (p.lug_length * t)
        cy = anchor[1] + 0.5 * math.sin(t * math.pi)
        cz = anchor[2] - p.lug_return * (t ** 1.65)
        if i == steps:
            hinge_pos = (cx, cy, cz)
        ry = 3.45 * (1.0 - 0.08 * t)
        rz = 2.55 * (1.0 + 0.10 * t)
        rings.append([
            (cx,
             cy + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.70, math.cos(j / k * 2 * math.pi)) * ry,
             cz + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.70, math.sin(j / k * 2 * math.pi)) * rz)
            for j in range(k)
        ])
    tris = ensure_outward(stitch_rings(rings, closed_loop=False))

    # Add vertical 2-knuckle filament-pin fork centered at hinge_pos
    ear_off_y = p.hinge_slot_h * 0.5 + p.hinge_ear_h * 0.5
    top_center = (hinge_pos[0], hinge_pos[1] + ear_off_y, hinge_pos[2])
    bot_center = (hinge_pos[0], hinge_pos[1] - ear_off_y, hinge_pos[2])
    tris += make_hollow_cylinder_y(top_center, p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)
    tris += make_hollow_cylinder_y(bot_center, p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)

    # Hard open-stop shoulder on the outer-front corner of the lug
    sx = hinge_pos[0] + side * (p.hinge_outer_r * 0.72)
    stop_x0, stop_x1 = sorted((hinge_pos[0] + side * 0.8, sx + side * 0.9))
    tris += make_box(
        stop_x0, stop_x1,
        hinge_pos[1] - (p.hinge_slot_h * 0.5 + p.hinge_ear_h),
        hinge_pos[1] + (p.hinge_slot_h * 0.5 + p.hinge_ear_h),
        hinge_pos[2] + 0.5, hinge_pos[2] + p.hinge_outer_r + 0.4,
    )
    return tris, hinge_pos


def build_modular_temple(side: int, hinge_pos: Vec3, p: Params) -> List[Tri]:
    """
    Modular 140 mm temple arm starting with the mating single center knuckle
    (2.70 mm tall, Ø2.00 mm vertical pin bore) that slides right between the
    front lug's 2-knuckle fork.
    """
    tris = make_hollow_cylinder_y(hinge_pos, p.hinge_outer_r, p.hinge_pin_r, p.hinge_center_h, p.hinge_radial_segs)

    rings: List[List[Vec3]] = []
    steps, k = p.temple_segments, 12
    L = p.temple_length
    splay = math.radians(p.temple_splay_deg)
    # Start arm shaft cleanly tangent to rear of center knuckle
    start_z = hinge_pos[2] - (p.hinge_outer_r - 0.55)

    for i in range(steps + 1):
        t = i / steps
        z_back = (L - 3.0) * t * 0.90
        bow_x = side * (3.0 * math.sin(t * math.pi * 0.85) - 6.2 * (t ** 2.4))
        cx = hinge_pos[0] + bow_x - side * (math.sin(splay) * z_back * 0.25)
        cz = start_z - z_back

        if t < 0.68:
            cy = hinge_pos[1] - 1.4 * t
        else:
            u = (t - 0.68) / 0.32
            cy = hinge_pos[1] - 0.95 - p.temple_ear_drop * (u ** 1.65)
            cz += 10.0 * (u ** 2.1)

        if t < 0.10:
            # Match center knuckle height right at the hinge joint
            ry = p.hinge_center_h * 0.5 + 0.3 * (t / 0.10)
            rx = 2.05
        elif t < 0.72:
            u = (t - 0.10) / 0.62
            ry = 2.85 - 1.20 * u
            rx = 2.05 - 0.70 * u
        else:
            u = (t - 0.72) / 0.28
            ry = 1.65 + 1.55 * math.sin(u * math.pi * 0.88)
            rx = 1.35 + 0.55 * math.sin(u * math.pi * 0.75)

        rings.append([
            (cx + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.78, math.cos(j / k * 2 * math.pi)) * rx,
             cy + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.72, math.sin(j / k * 2 * math.pi)) * ry,
             cz)
            for j in range(k)
        ])

    tris += ensure_outward(stitch_rings(rings, closed_loop=False))
    return tris


def build_hinge_test_coupon(p: Params) -> List[Tri]:
    """
    Fast 8-minute FDM tolerance test coupon:
      - Left: short lug block + 2-knuckle fork (Ø2.00 mm filament pin hole)
      - Right: short temple stub + center knuckle (2.70 mm tall, Ø2.00 mm bore)
    Printed side-by-side so you can verify filament-pin fit & 90° fold stop immediately.
    """
    ear_off_y = p.hinge_slot_h * 0.5 + p.hinge_ear_h * 0.5
    # Fork stub centered at (-9, 0, 0)
    fork = make_hollow_cylinder_y((-9.0, +ear_off_y, 0.0), p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)
    fork += make_hollow_cylinder_y((-9.0, -ear_off_y, 0.0), p.hinge_outer_r, p.hinge_pin_r, p.hinge_ear_h, p.hinge_radial_segs)
    fork += make_box(-21.0, -9.0 - p.hinge_outer_r + 0.7, -ear_off_y - p.hinge_ear_h * 0.5, ear_off_y + p.hinge_ear_h * 0.5, -2.0, 2.0)
    # Center knuckle stub centered at (+9, 0, 0)
    stub = make_hollow_cylinder_y((+9.0, 0.0, 0.0), p.hinge_outer_r, p.hinge_pin_r, p.hinge_center_h, p.hinge_radial_segs)
    stub += make_box(+9.0 + p.hinge_outer_r - 0.7, +21.0, -p.hinge_center_h * 0.5, p.hinge_center_h * 0.5, -1.9, 1.9)
    return fork + stub


# ---------------------------------------------------------------------------
# Main pipeline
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
    print(f"  {name:34s} tris={len(tris):6d}  vol={vol:8.1f} mm³  "
          f"size={info['size_mm'][0]:.1f}×{info['size_mm'][1]:.1f}×{info['size_mm'][2]:.1f} mm  degen={degen}")
    return info


def main() -> None:
    out_dir = Path(__file__).resolve().parent
    contour_data = json.loads((out_dir / "rb5277_lens_contour.json").read_text(encoding="utf-8"))
    outline_2d: List[Vec2] = [tuple(pt) for pt in contour_data["outline_ccw_mm"]]
    p = Params()

    print("Generating Frontier.Glasses Mark 3 (Photo-Traced + Modular 1.75mm Filament-Pin Hinges)...")
    rim_l = build_rim(outline_2d, -1, p)
    rim_r = build_rim(outline_2d, +1, p)
    bridge = build_bridge(p)
    pad_l = build_nose_pad(-1, p)
    pad_r = build_nose_pad(+1, p)
    lug_l, hinge_l = build_lug_with_hinge_fork(-1, p)
    lug_r, hinge_r = build_lug_with_hinge_fork(+1, p)
    temple_l = build_modular_temple(-1, hinge_l, p)
    temple_r = build_modular_temple(+1, hinge_r, p)
    hinge_coupon = build_hinge_test_coupon(p)

    front_tris = rim_l + rim_r + bridge + pad_l + pad_r + lug_l + lug_r
    assembly_tris = front_tris + temple_l + temple_r

    write_binary_stl(out_dir / "rb5277_mark3_front.stl", front_tris,
                     "Frontier.Glasses Mark 3 - Front Frame (Base 4, V-Groove, Split-Gap, Hinge Fork)")
    write_binary_stl(out_dir / "rb5277_mark3_temple_left.stl", temple_l,
                     "Frontier.Glasses Mark 3 - Modular Left Temple (1.75mm Filament Pin)")
    write_binary_stl(out_dir / "rb5277_mark3_temple_right.stl", temple_r,
                     "Frontier.Glasses Mark 3 - Modular Right Temple (1.75mm Filament Pin)")
    write_binary_stl(out_dir / "rb5277_mark3_test_rim_left.stl", rim_l,
                     "Frontier.Glasses Mark 3 - Left Test Rim (Photo-Traced Split-Gap)")
    write_binary_stl(out_dir / "rb5277_mark3_hinge_test.stl", hinge_coupon,
                     "Frontier.Glasses Mark 3 - 8-Min Modular Filament-Pin Hinge Test Coupon")
    write_binary_stl(out_dir / "rb5277_mark3_assembly.stl", assembly_tris,
                     "Frontier.Glasses Mark 3 - Complete Modular Glasses Assembly")

    stats = [
        report_mesh("rb5277_mark3_front.stl", front_tris),
        report_mesh("rb5277_mark3_temple_left.stl", temple_l),
        report_mesh("rb5277_mark3_temple_right.stl", temple_r),
        report_mesh("rb5277_mark3_test_rim_left.stl", rim_l),
        report_mesh("rb5277_mark3_hinge_test.stl", hinge_coupon),
        report_mesh("rb5277_mark3_assembly.stl", assembly_tris),
    ]

    meta = {
        "version": "3.0.0",
        "model": "Ray-Ban RB5277 54□17-140 Mark 3 (Modular Filament-Pin Hinge)",
        "contour_source": contour_data["source_image"],
        "contour_mm": [contour_data["width_mm"], contour_data["height_mm"]],
        "params": asdict(p),
        "hinge_left": [round(x, 3) for x in hinge_l],
        "hinge_right": [round(x, 3) for x in hinge_r],
        "meshes": stats,
    }
    (out_dir / "rb5277_mark3_params.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Done! Wrote Mark 3 STLs and params to {out_dir}")


if __name__ == "__main__":
    main()
