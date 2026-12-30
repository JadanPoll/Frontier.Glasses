#!/usr/bin/env python3
"""
One-plate tolerance sweep for the Mark 6 vertical C-clip snap hinge.
Prints 1 shared pin stub + 3 C-clips (A/B/C) spanning the exact untouched
sweet spot between Mark 6.3 (0.24 mm, too loose) and Mark 6.1 (0.85 mm, cracked).

All 4 pieces sit dead-flush on the exact same bottom bed plane (y_min).
Handle lengths identify each clip after printing:
  - Short handle  (10 mm) = Clip A (Mild+): r_in=2.28, wall=1.30, 234°, defl=0.44 mm
  - Medium handle (15 mm) = Clip B (Med):   r_in=2.25, wall=1.35, 238°, defl=0.56 mm
  - Long handle   (20 mm) = Clip C (Firm):  r_in=2.22, wall=1.40, 242°, defl=0.69 mm
"""

from pathlib import Path
from build_glasses_mark6 import (
    Params,
    make_box,
    make_cylinder_y,
    make_vertical_c_clip,
    write_binary_stl,
    report_mesh,
)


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
        (-13.0, 10.0, 2.28, 1.30, 117.0),  # Clip A (Mild+ / short)
        (  0.0, 15.0, 2.25, 1.35, 119.0),  # Clip B (Med   / medium)
        (+13.0, 20.0, 2.22, 1.40, 121.0),  # Clip C (Firm  / long)
    ]

    for z_off, h_len, r_in, wall, arc_half in specs:
        r_out = r_in + wall
        cx = 2.0
        tris += make_vertical_c_clip((cx, clip_cy, z_off), r_in, r_out, p.clip_h, arc_half)
        tris += make_box(cx + r_out - 0.7, cx + r_out + h_len, y_bot, y_bot + p.clip_h, z_off - 1.8, z_off + 1.8)

    out_path = Path(__file__).resolve().parent / "rb5277_mark6_cclip_sweep.stl"
    write_binary_stl(out_path, tris, "Mark 6 C-Clip 3-Step Tolerance Sweep (A/B/C)")
    report_mesh(out_path.name, tris)


if __name__ == "__main__":
    main()
