#!/usr/bin/env python3
"""
Sweep 2 — Bounding the upper failure point of the Mark 6 vertical C-clip in PLA.

Outputs directly in standard slicer/GitHub **Z-up** coordinates with every
single piece sitting dead-flat on Z = 0.000 (no floating, no rotation needed!).

Starts from Sweep 1's winning Clip D (now the SHORT handle) and steps tightly upward:
  - Short      (10 mm) = Clip E (Base = D): r_in=2.20, wall=1.65, 248°, defl=0.85 mm
  - Medium     (15 mm) = Clip F (+1):       r_in=2.17, wall=1.75, 254°, defl=1.03 mm
  - Long       (20 mm) = Clip G (+2):       r_in=2.14, wall=1.85, 260°, defl=1.22 mm
  - Extra-long (26 mm) = Clip H (+3):       r_in=2.10, wall=1.95, 266°, defl=1.43 mm
"""

from pathlib import Path
from build_glasses_mark6 import (
    Params,
    ensure_outward,
    make_box,
    make_cylinder_y,
    make_vertical_c_clip,
    write_binary_stl,
    report_mesh,
)


def y_up_to_z_up_on_bed(tris):
    rotated = [((a[0], -a[2], a[1]), (b[0], -b[2], b[1]), (c[0], -c[2], c[1])) for a, b, c in tris]
    z_min = min(p[2] for t in rotated for p in t)
    shifted = [((a[0], a[1], a[2] - z_min), (b[0], b[1], b[2] - z_min), (c[0], c[1], c[2] - z_min)) for a, b, c in rotated]
    return ensure_outward(shifted)


def main() -> None:
    p = Params()
    fy = p.pin_h * 0.5 + p.flange_h * 0.5
    y_bot = -(fy + p.flange_h * 0.5)
    clip_cy = y_bot + p.clip_h * 0.5

    # Shared pin stub at x = -18, z = 0
    tris = []
    tris += make_cylinder_y((-18.0, 0.0, 0.0), p.pin_r, p.pin_h + 0.2, p.cyl_segs)
    tris += make_cylinder_y((-18.0, +fy, 0.0), p.flange_r, p.flange_h, p.cyl_segs)
    tris += make_cylinder_y((-18.0, -fy, 0.0), p.flange_r, p.flange_h, p.cyl_segs)
    tris += make_box(-30.0, -18.0, y_bot, -y_bot, -1.6, 1.6)

    specs = [
        # (z_offset, handle_len, r_in, wall, arc_half_deg)
        (-19.5, 10.0, 2.20, 1.65, 124.0),  # Clip E (Short  = Sweep 1 D baseline)
        ( -6.5, 15.0, 2.17, 1.75, 127.0),  # Clip F (Medium = +1 tighter)
        ( +6.5, 20.0, 2.14, 1.85, 130.0),  # Clip G (Long   = +2 tighter)
        (+19.5, 26.0, 2.10, 1.95, 133.0),  # Clip H (X-Long = +3 tighter)
    ]

    for z_off, h_len, r_in, wall, arc_half in specs:
        r_out = r_in + wall
        cx = 2.0
        tris += make_vertical_c_clip((cx, clip_cy, z_off), r_in, r_out, p.clip_h, arc_half)
        tris += make_box(cx + r_out - 0.7, cx + r_out + h_len, y_bot, y_bot + p.clip_h, z_off - 1.8, z_off + 1.8)

    tris_z_up = y_up_to_z_up_on_bed(tris)
    out_path = Path(__file__).resolve().parent / "rb5277_mark6_cclip_sweep2.stl"
    write_binary_stl(out_path, tris_z_up, "Mark 6 C-Clip Sweep 2 Z-Up (E=D / F / G / H)")
    report_mesh(out_path.name, tris_z_up)


if __name__ == "__main__":
    main()
