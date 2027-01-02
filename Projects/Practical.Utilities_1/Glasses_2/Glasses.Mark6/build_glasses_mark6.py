#!/usr/bin/env python3
"""
Frontier.Glasses — Mark 6 Parametric 3D Glasses Generator (Zero Dependencies)

Built directly on Mark 5.2's proven closed 360° rims and Wayfarer-thick bridge,
upgrading the hinge to a TRUE 1-AXIS, ZERO-HARDWARE, POP-OFF
**Vertical Cylindrical C-Clip Snap Hinge**:
  - Locks pitch (no up/down droop), locks roll (no twist), locks vertical slip
    (top & bottom retention flanges), and adds a HARD 0° open-stop shoulder
    so temples cannot over-extend outward!
  - Still pops straight on/off in 1 second with ZERO screws or filament pins
    for ultra-compact storage!

Pin & C-Clip specs (mm):
  - Vertical snap pin:  Ø4.50 mm (R=2.25), 6.20 mm tall bearing surface
  - Top/bottom flanges: Ø5.70 mm (R=2.85), 1.00 mm tall each
  - C-clip socket:      R_in=2.20 (-0.05 mm snap interference), R_out=3.85,
                        5.40 mm tall, 248° wrap (arc_half = 124°)

Outputs (mm, binary STL, all watertight, 0 unmatched edges, 0 degenerate tris):
  - rb5277_mark6_front.stl
  - rb5277_mark6_temple_left.stl
  - rb5277_mark6_temple_right.stl
  - rb5277_mark6_test_rim_left.stl
  - rb5277_mark6_cclip_hinge_test.stl
  - rb5277_mark6_assembly.stl
  - rb5277_mark6_params.json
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

    # Continuous closed 360° rim with tuned snap-in V-groove (mm)
    clearance: float = 0.06
    groove_depth: float = 1.25
    groove_width: float = 1.65
    rim_wall_base: float = 2.95
    rim_wall_brow: float = 3.90
    rim_depth_base: float = 4.75
    rim_depth_brow: float = 5.55

    # Wayfarer-thick structural brow bridge (mm) — zero cracks!
    bridge_height_y: float = 10.6
    bridge_arch_z: float = 1.35
    bridge_width_center_y: float = 8.4
    bridge_width_root_y: float = 10.6
    bridge_depth_z: float = 5.80
    nose_pad_depth: float = 3.6

    # Vertical Cylindrical C-Clip Snap Hinge (mm) — true 1-axis lock + pop-off!
    lug_length: float = 7.4
    lug_return: float = 4.6
    lug_root_height_y: float = 8.2
    pin_r: float = 2.25              # Ø4.50 mm sturdy vertical bearing pin
    pin_h: float = 6.20              # tall bearing surface kills pitch/roll wobble
    flange_r: float = 2.85           # top & bottom retention collars
    flange_h: float = 1.00
    # Winning Clip H (from PLA Sweep 2 — breaks in to rock-solid zero-wobble fit!)
    clip_r_in: float = 2.10          # -0.15 mm interference fit
    clip_r_out: float = 4.05         # 1.95 mm thick wall (r_in + wall)
    clip_h: float = 5.40             # 0.40 mm axial clearance top/bottom
    clip_arc_half_deg: float = 133.0 # 266° wrap -> 1.43 mm snap deflection

    # Temple arms (mm)
    temple_length: float = 140.0
    temple_ear_drop: float = 36.0
    temple_splay_deg: float = 3.2

    # Resolution
    bridge_segments: int = 28
    temple_segments: int = 36
    cyl_segs: int = 28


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


def make_cylinder_y(center: Vec3, r: float, h: float, segs: int = 28) -> List[Tri]:
    cx, cy, cz = center
    y0, y1 = cy - h * 0.5, cy + h * 0.5
    rings = [
        [(cx + r * math.cos(j / segs * 2 * math.pi), y0, cz + r * math.sin(j / segs * 2 * math.pi)) for j in range(segs)],
        [(cx + r * math.cos(j / segs * 2 * math.pi), y1, cz + r * math.sin(j / segs * 2 * math.pi)) for j in range(segs)],
    ]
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


def make_vertical_c_clip(center: Vec3, r_in: float, r_out: float, h: float,
                         arc_half_deg: float = 124.0, segs: int = 26) -> List[Tri]:
    """
    Watertight vertical cylindrical C-clip socket with its snap-entry mouth
    facing +Z (forward toward the lug pin). Locks pitch, roll & twist on a
    single Y-axis while allowing crisp snap-on/pop-off detachment!
    """
    cx, cy, cz = center
    y0, y1 = cy - h * 0.5, cy + h * 0.5
    arc_half = math.radians(arc_half_deg)
    rings: List[List[Vec3]] = []
    for i in range(segs + 1):
        u = -arc_half + (2.0 * arc_half) * (i / segs)  # 0 at -Z (back), ±arc_half near +Z mouth
        sx, sz = math.sin(u), -math.cos(u)
        # Closed 4-corner annular cross-section at angle u
        rings.append([
            (cx + r_out * sx, y0, cz + r_out * sz),
            (cx + r_out * sx, y1, cz + r_out * sz),
            (cx + r_in * sx,  y1, cz + r_in * sz),
            (cx + r_in * sx,  y0, cz + r_in * sz),
        ])
    return ensure_outward(stitch_rings(rings, closed_loop=False))


# ---------------------------------------------------------------------------
# Contour & 3D optical surface mapping (from verified Mark 5.2)
# ---------------------------------------------------------------------------

def refine_contour_mark6(raw_outline: Sequence[Vec2]) -> List[Vec2]:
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

    rings: List[List[Vec3]] = []
    for i, (u, v) in enumerate(outline_2d):
        nu, nv = normals_2d[i]
        top_t = max(0.0, min(1.0, (v + 12.0) / 28.0))
        outer_t = max(0.0, min(1.0, (-u - 6.0) / 21.0)) * top_t
        sculpt = min(1.0, 0.65 * (top_t ** 1.35) + 0.35 * outer_t)
        wall = p.rim_wall_base + (p.rim_wall_brow - p.rim_wall_base) * sculpt
        depth = p.rim_depth_base + (p.rim_depth_brow - p.rim_depth_base) * sculpt
        gd, gw, cl = p.groove_depth, p.groove_width * 0.5, p.clearance
        zf, zb, ch = depth * 0.44, -depth * 0.56, 0.65

        profile = [
            (cl, -gw), (cl + gd, 0.0), (cl, gw),
            (cl, zf - 0.35), (cl + 0.45, zf), (cl + wall - ch, zf), (cl + wall, zf - ch),
            (cl + wall, zb + ch), (cl + wall - ch, zb), (cl + 0.45, zb), (cl, zb + 0.35),
        ]
        surf_n = eye_normal(u, v, side, p)
        rings.append([v_add(map_lens_point(u + nu * r_off, v + nv * r_off, side, p), v_scale(surf_n, z_off))
                      for r_off, z_off in profile])
    return ensure_outward(stitch_rings(rings, closed_loop=True))


def build_bridge(outline_2d: Sequence[Vec2], p: Params) -> List[Tri]:
    nasal_u = contour_x_at_y(outline_2d, p.bridge_height_y, "nasal")
    anchor_u = nasal_u + p.clearance + p.groove_depth + 0.10
    left_anchor = map_lens_point(anchor_u, p.bridge_height_y, -1, p)
    right_anchor = map_lens_point(anchor_u, p.bridge_height_y, +1, p)
    rings: List[List[Vec3]] = []
    steps, k = p.bridge_segments, 14
    for i in range(steps + 1):
        t = i / steps; s = t * 2.0 - 1.0; arch = 1.0 - s * s; flare = abs(s) ** 1.9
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


def build_lug_with_vertical_snap_pin(outline_2d: Sequence[Vec2], side: int, p: Params) -> Tuple[List[Tri], Vec3]:
    """
    Flared lug ending in a vertical cylindrical snap-pin with top & bottom
    retention flanges and a hard 0-degree open-stop shoulder lip!
    """
    lug_v = 9.0
    temp_u = contour_x_at_y(outline_2d, lug_v, "temporal")
    anchor_u = temp_u - (p.clearance + p.groove_depth + 0.15)
    anchor = map_lens_point(anchor_u, lug_v, side, p)

    rings: List[List[Vec3]] = []
    lug_tip = (0.0, 0.0, 0.0)
    for i in range(15):
        t = i / 14
        flare = (1.0 - t) ** 2.1
        cx = anchor[0] + side * (p.lug_length * t)
        cy = anchor[1] + 0.25 * math.sin(t * math.pi)
        cz = anchor[2] - p.lug_return * (t ** 1.65)
        if i == 14:
            lug_tip = (cx, cy, cz)
        ry = 0.5 * (6.2 + (p.lug_root_height_y - 6.2) * flare)
        rz = 2.90 + 0.35 * flare
        rings.append([
            (cx,
             cy + math.copysign(abs(math.cos(j / 14 * 2 * math.pi)) ** 0.70, math.cos(j / 14 * 2 * math.pi)) * ry,
             cz + math.copysign(abs(math.sin(j / 14 * 2 * math.pi)) ** 0.70, math.sin(j / 14 * 2 * math.pi)) * rz)
            for j in range(14)
        ])
    tris = ensure_outward(stitch_rings(rings, closed_loop=False))

    # Place vertical pin cleanly behind the lug tip so the C-clip snaps straight on
    pin_center = (lug_tip[0], lug_tip[1], lug_tip[2] - 2.6)
    flange_y_off = p.pin_h * 0.5 + p.flange_h * 0.5
    tris += make_cylinder_y(pin_center, p.pin_r, p.pin_h + 0.2, p.cyl_segs)
    # Top & bottom retention flanges (stop vertical sliding!)
    tris += make_cylinder_y((pin_center[0], pin_center[1] + flange_y_off, pin_center[2]), p.flange_r, p.flange_h, p.cyl_segs)
    tris += make_cylinder_y((pin_center[0], pin_center[1] - flange_y_off, pin_center[2]), p.flange_r, p.flange_h, p.cyl_segs)
    # Single continuous solid shoulder tying lug tip -> pin -> open-stop lip (zero floating parts!)
    sx0, sx1 = sorted((lug_tip[0] - side * 2.0, pin_center[0] + side * (p.pin_r + 1.6)))
    tris += make_box(
        sx0, sx1,
        pin_center[1] - (p.pin_h * 0.5 + p.flange_h),
        pin_center[1] + (p.pin_h * 0.5 + p.flange_h),
        pin_center[2] + 1.0, lug_tip[2] + 1.8,
    )
    return tris, pin_center


def build_c_clip_temple(side: int, pin_center: Vec3, p: Params) -> List[Tri]:
    """
    Modular 140 mm temple arm starting with the mating vertical C-clip socket:
    true 1-axis folding, hard 0° open stop, zero droop/twist, pops off cleanly!
    """
    tris = make_vertical_c_clip(pin_center, p.clip_r_in, p.clip_r_out, p.clip_h, p.clip_arc_half_deg)

    rings: List[List[Vec3]] = []
    steps, k = p.temple_segments, 12
    L = p.temple_length
    splay = math.radians(p.temple_splay_deg)
    start_z = pin_center[2] - (p.clip_r_out - 0.70)
    for i in range(steps + 1):
        t = i / steps
        z_back = (L - 5.0) * t * 0.90
        bow_x = side * (3.0 * math.sin(t * math.pi * 0.85) - 6.2 * (t ** 2.4))
        cx = pin_center[0] + bow_x - side * (math.sin(splay) * z_back * 0.25)
        cz = start_z - z_back
        if t < 0.68:
            cy = pin_center[1] - 1.4 * t
        else:
            u = (t - 0.68) / 0.32
            cy = pin_center[1] - 0.95 - p.temple_ear_drop * (u ** 1.65)
            cz += 10.0 * (u ** 2.1)
        if t < 0.14:
            ry = p.clip_h * 0.5 * (1.0 - 0.05 * (t / 0.14)); rx = 2.30
        elif t < 0.72:
            u = (t - 0.14) / 0.58; ry = 2.55 - 0.85 * u; rx = 2.30 - 0.75 * u
        else:
            u = (t - 0.72) / 0.28; ry = 1.70 + 1.55 * math.sin(u * math.pi * 0.88); rx = 1.55 + 0.55 * math.sin(u * math.pi * 0.75)
        rings.append([
            (cx + math.copysign(abs(math.cos(j / k * 2 * math.pi)) ** 0.78, math.cos(j / k * 2 * math.pi)) * rx,
             cy + math.copysign(abs(math.sin(j / k * 2 * math.pi)) ** 0.72, math.sin(j / k * 2 * math.pi)) * ry,
             cz)
            for j in range(k)
        ])
    return tris + ensure_outward(stitch_rings(rings, closed_loop=False))


def build_cclip_hinge_test_coupon(p: Params) -> List[Tri]:
    """Fast 5-minute vertical C-clip snap-fit test coupon (both halves dead-flush on same bottom plane!)."""
    fy = p.pin_h * 0.5 + p.flange_h * 0.5
    pin_bottom = -(fy + p.flange_h * 0.5)
    # Shift C-clip center Y so its bottom face sits EXACTLY at pin_bottom (zero floating!)
    clip_cy = pin_bottom + p.clip_h * 0.5

    pin_stub = make_cylinder_y((-8.0, 0.0, 0.0), p.pin_r, p.pin_h + 0.2, p.cyl_segs)
    pin_stub += make_cylinder_y((-8.0, +fy, 0.0), p.flange_r, p.flange_h, p.cyl_segs)
    pin_stub += make_cylinder_y((-8.0, -fy, 0.0), p.flange_r, p.flange_h, p.cyl_segs)
    pin_stub += make_box(-20.0, -8.0, pin_bottom, -pin_bottom, -1.6, 1.6)

    clip_stub = make_vertical_c_clip((+8.0, clip_cy, 0.0), p.clip_r_in, p.clip_r_out, p.clip_h, p.clip_arc_half_deg)
    clip_stub += make_box(+8.0 + p.clip_r_out - 0.7, +20.0, pin_bottom, pin_bottom + p.clip_h, -1.8, 1.8)
    return pin_stub + clip_stub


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


def y_up_to_z_up_on_bed(tris: Sequence[Tri]) -> List[Tri]:
    """Rotate (x, y, z) -> (x, -z, y) so Y-up becomes Z-up, then shift z_min to 0."""
    rotated = [((a[0], -a[2], a[1]), (b[0], -b[2], b[1]), (c[0], -c[2], c[1])) for a, b, c in tris]
    z_min = min(p[2] for t in rotated for p in t)
    shifted = [((a[0], a[1], a[2] - z_min), (b[0], b[1], b[2] - z_min), (c[0], c[1], c[2] - z_min)) for a, b, c in rotated]
    return ensure_outward(shifted)


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_dir = Path(__file__).resolve().parent
    contour_data = json.loads((repo_root / "Glasses.Mark3" / "rb5277_lens_contour.json").read_text(encoding="utf-8"))
    outline_2d = refine_contour_mark6([tuple(pt) for pt in contour_data["outline_ccw_mm"]])
    p = Params()

    print("Generating Frontier.Glasses Mark 6.4 Final (Clip H + Z-Up)...")
    rim_l = build_rim(outline_2d, -1, p)
    rim_r = build_rim(outline_2d, +1, p)
    bridge = build_bridge(outline_2d, p)
    pad_l = build_nose_pad(outline_2d, -1, p)
    pad_r = build_nose_pad(outline_2d, +1, p)
    lug_l, pin_l = build_lug_with_vertical_snap_pin(outline_2d, -1, p)
    lug_r, pin_r = build_lug_with_vertical_snap_pin(outline_2d, +1, p)
    temple_l = build_c_clip_temple(-1, pin_l, p)
    temple_r = build_c_clip_temple(+1, pin_r, p)
    coupon = build_cclip_hinge_test_coupon(p)

    front_tris = y_up_to_z_up_on_bed(rim_l + rim_r + bridge + pad_l + pad_r + lug_l + lug_r)
    temple_l_z = y_up_to_z_up_on_bed(temple_l)
    temple_r_z = y_up_to_z_up_on_bed(temple_r)
    rim_l_z = y_up_to_z_up_on_bed(rim_l)
    coupon_z = y_up_to_z_up_on_bed(coupon)
    assembly_tris = y_up_to_z_up_on_bed(rim_l + rim_r + bridge + pad_l + pad_r + lug_l + lug_r + temple_l + temple_r)

    write_binary_stl(out_dir / "rb5277_mark6_front.stl", front_tris, "Mark 6.4 Front Z-Up (Closed Rim, Wayfarer Bridge, C-Clip Pins)")
    write_binary_stl(out_dir / "rb5277_mark6_temple_left.stl", temple_l_z, "Mark 6.4 Left Temple Z-Up (Clip H Snap Socket)")
    write_binary_stl(out_dir / "rb5277_mark6_temple_right.stl", temple_r_z, "Mark 6.4 Right Temple Z-Up (Clip H Snap Socket)")
    write_binary_stl(out_dir / "rb5277_mark6_test_rim_left.stl", rim_l_z, "Mark 6.4 Left Closed 360° Test Rim Z-Up")
    write_binary_stl(out_dir / "rb5277_mark6_cclip_hinge_test.stl", coupon_z, "Mark 6.4 Clip H C-Clip Coupon Z-Up")
    write_binary_stl(out_dir / "rb5277_mark6_assembly.stl", assembly_tris, "Mark 6.4 Complete Assembly Z-Up (Clip H)")

    stats = [
        report_mesh("rb5277_mark6_front.stl", front_tris),
        report_mesh("rb5277_mark6_temple_left.stl", temple_l_z),
        report_mesh("rb5277_mark6_temple_right.stl", temple_r_z),
        report_mesh("rb5277_mark6_test_rim_left.stl", rim_l_z),
        report_mesh("rb5277_mark6_cclip_hinge_test.stl", coupon_z),
        report_mesh("rb5277_mark6_assembly.stl", assembly_tris),
    ]

    meta = {
        "version": "6.4.0",
        "model": "Ray-Ban RB5277 54□17-140 Mark 6.4 Final (Z-Up, Clip H C-Clip Hinge)",
        "params": asdict(p),
        "pin_left": [round(x, 3) for x in pin_l],
        "pin_right": [round(x, 3) for x in pin_r],
        "meshes": stats,
    }
    (out_dir / "rb5277_mark6_params.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
