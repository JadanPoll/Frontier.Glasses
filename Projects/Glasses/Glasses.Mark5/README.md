# Glasses.Mark5 — Closed 360° Rim, Wayfarer Bridge & Snap-Tight Ball Hinge

Latest Mark 5 revision (Dec 30, 2026): **removed the split gap** for a continuous 360° closed rim and **tightened the ball-and-socket hinge** to a firm interference press-fit so there is no wobble or oscillation.

## Current Mark 5 Specs
- **Lens rim:** Continuous **closed 360° ring** (`gap_enabled = False`) — no C-ring splaying!
  - `clearance = +0.06 mm` (calibrated for popping a lens into a closed PETG/ABS ring)
  - `groove_width = 1.65 mm` × `groove_depth = 1.25 mm`
- **Nose bridge:** Wayfarer-thick **`8.4 mm` center → `10.6 mm` flared roots**, **`5.80 mm` deep** (rock-solid, zero cracks)
- **Ball-and-socket hinge (snap-tight):**
  - Ball stud: `Ø5.20 mm` (`R = 2.60 mm`) on stiffer `Ø3.70 mm` neck (`R = 1.85 mm`)
  - C-cup socket: `R_in = 2.52 mm` (**`-0.08 mm` interference press-fit!**), `R_out = 4.25 mm` thick grippy wall, **`256°` wrap** (`arc_half = 128°`, `v_max = 56°`) to resist pitch/yaw/roll oscillation
- **Split-gap clasp tabs:** Removed (`clasp_enabled = False`)

## Watertight STLs (`unmatched_halfedges = 0`, `degen = 0`)
- `rb5277_mark5_ball_hinge_test.stl` — fast 5-min tight snap-fit coupon (`2,308` tris, `38.5 × 7.0 × 6.9 mm`)
- `rb5277_mark5_test_rim_left.stl` — closed 360° single-eye lens fit test (`3,520` tris)
- `rb5277_mark5_front.stl` — full closed-rim front frame (`10,980` tris, `146.9 × 38.9 × 20.1 mm`)
- `rb5277_mark5_temple_left.stl` & `rb5277_mark5_temple_right.stl` — snap-tight C-cup temples (`2,292` tris each)
- `rb5277_mark5_assembly.stl` — complete reference assembly (`15,564` tris)

## Print Tip (Avoid Support Crust!)
Print the **final frame on `P1S-Cyan`** (working part-cooling fan) instead of `X1C-Yellow` if using PETG — huge drop in stringing & fused support tips. Keep `Support → Tree Slim`, `On build plate only = ON`, `Top Z distance = 0.24 mm`.
