#!/usr/bin/env python3
"""
One-plate Z-UP tolerance sweep for the Mark 6 vertical C-clip snap hinge.

Outputs directly in standard slicer/GitHub **Z-up** coordinates with every
single piece sitting dead-flat on Z = 0.000 (no floating, no rotation needed!).

Includes 1 shared pin stub + 4 C-clips (ordered by handle length):
  - Short      (10 mm) = Clip A (Mild+):   r_in=2.28, wall=1.30, 234°, defl=0.44 mm
  - Medium     (15 mm) = Clip B (Med):     r_in=2.25, wall=1.35, 238°, defl=0.56 mm
  - Long       (20 mm) = Clip C (Firm):    r_in=2.22, wall=1.40, 242°, defl=0.69 mm
  - Extra-long (26 mm) = Clip D (Control): r_in=2.20, wall=1.65, 248°, defl=0.85 mm (cracked in PETG)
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
    """Rotate (x, y, z) -> (x, -z, y) so Y-up becomes Z-up, then shift z_min to 0."""
    rotated = [((a[0], -a[2], a[1]), (b[0], -b[2], b[1]), (c[0], -c[2], c[1])) for a, b, c in tris]
    z_min = min(p[2] for t in rotated for p in t)
    shifted = [((a[0], a[1], a[2] - z_min), (b[0], b[1], b[2] - z_min), (c[0], c[1], c[2] - z_min)) for a, b, c in rotated]
    return ensure_outward(shifted)


def main() -> None:
    p = Params()
    fy = p.pin_h * 0.5 + p.flange_h * 0.5
    y_bot = -(fy + p.flange_h * 0.5)
    clip_cy = y_bot + p.clip_h * 0.5

    # Shared pin stub at x = -18, z = 0 (Y-up local, rotated to Z-up below)
    tris = []
    tris += make_cylinder_y((-18.0, 0.0, 0.0), p.pin_r, p.pin_h + 0.2, p.cyl_segs)
    tris += make_cylinder_y((-18.0, +fy, 0.0), p.flange_r, p.flange_h, p.cyl_segs)
    tris += make_cylinder_y((-18.0, -fy, 0.0), p.flange_r, p.flange_h, p.cyl_segs)
    tris += make_box(-30.0, -18.0, y_bot, -y_bot, -1.6, 1.6)

    # 4 clips spread side-by-side along the horizontal plane (becomes Y in Z-up!)
    specs = [
        # (z_offset, handle_len, r_in, wall, arc_half_deg)
        (-19.5, 10.0, 2.28, 1.30, 117.0),  # Clip A (Mild+   / short)
        ( -6.5, 15.0, 2.25, 1.35, 119.0),  # Clip B (Med     / medium)
        ( +6.5, 20.0, 2.22, 1.40, 121.0),  # Clip C (Firm    / long)
        (+19.5, 26.0, 2.20, 1.65, 124.0),  # Clip D (Control / extra-long — Mark 6.1)
    ]

    for z_off, h_len, r_in, wall, arc_half in specs:
        r_out = r_in + wall
        cx = 2.0
        tris += make_vertical_c_clip((cx, clip_cy, z_off), r_in, r_out, p.clip_h, arc_half)
        tris += make_box(cx + r_out - 0.7, cx + r_out + h_len, y_bot, y_bot + p.clip_h, z_off - 1.8, z_off + 1.8)

    tris_z_up = y_up_to_z_up_on_bed(tris)
    out_path = Path(__file__).resolve().parent / "rb5277_mark6_cclip_sweep.stl"
    write_binary_stl(out_path, tris_z_up, "Mark 6 C-Clip 4-Step Z-Up Sweep (A/B/C/D-Control)")
    report_mesh(out_path.name, tris_z_up)


if __name__ == "__main__":
    main()
