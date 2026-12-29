# Glasses.Mark3 — Photo-Traced Contour & Modular Filament-Pin Hinges

Built completely from scratch without ChatGPT's original `front_layout_v2.scad` outline.

## 1. Direct Homography-Verified Vector Lens Contour
Measured directly from [`Images/RayBan.RB5277.Lens.02.LooseOnCard.jpg`](../Images/RayBan.RB5277.Lens.02.LooseOnCard.jpg) against the ID-1 card (`85.60 × 53.98 mm`):
- **Width × Height:** `53.75 × 32.10 mm` (`area = 1,520.9 mm²`, upright brow-on-top)
- Compare vs. ChatGPT's Mark 1 outline: `53.56 × 31.39 mm` (`1,438.1 mm²` — `0.71 mm` shorter vertically and `83 mm²` smaller)
- Verification files:
  - [`rb5277_lens_trace_verified.png`](rb5277_lens_trace_verified.png) — green spline contour overlaid on the real photo inside the cyan rectified card boundary
  - [`rb5277_lens_contour.svg`](rb5277_lens_contour.svg) — clean upright vector outline (`1 unit = 1 mm`)
  - [`rb5277_lens_contour.json`](rb5277_lens_contour.json) — exact 160-point CCW coordinates

## 2. Modular Desktop-FDM 3-Knuckle Barrel Hinge (1.75 mm Filament Pin)
- **Front lug** carries top & bottom vertical knuckles (`2.10 mm` tall each, `3.10 mm` clear slot) with a vertical **Ø2.00 mm bore** and hard open-stop shoulder.
- **Modular temples** carry the mating center knuckle (`2.70 mm` tall, `0.20 mm` clearance top/bottom) with a matching **Ø2.00 mm bore**.
- **Assembly:** Print front + left temple + right temple separately. Slide each temple knuckle into its lug fork, push a short scrap piece of **1.75 mm filament** straight down as the hinge pin, and snip flush (optionally flatten the tip slightly with a warm blade/iron).

## 3. Recommended Print Order (Watertight STLs — 0 unmatched edges, 0 degenerate tris)
1. [`rb5277_mark3_hinge_test.stl`](rb5277_mark3_hinge_test.stl) — fast ~8 min hinge pin & fold-stop coupon (`696` tris, `42.0 × 7.3 × 5.7 mm`)
2. [`rb5277_mark3_test_rim_left.stl`](rb5277_mark3_test_rim_left.stl) — single-eye Base-4 V-groove rim with split-gap snap-fit relief (`3,498` tris)
3. [`rb5277_mark3_front.stl`](rb5277_mark3_front.stl) — full contoured front frame (`9,580` tris, `142.4 × 38.7 × 16.8 mm`)
4. [`rb5277_mark3_temple_left.stl`](rb5277_mark3_temple_left.stl) & [`rb5277_mark3_temple_right.stl`](rb5277_mark3_temple_right.stl) — modular 140 mm curved temples (`1,112` tris each)
5. [`rb5277_mark3_assembly.stl`](rb5277_mark3_assembly.stl) — complete assembled glasses for reference (`11,804` tris)

## Print Tip
Use **PETG** (ideal flex for split-gap snap-fit and hinge toughness) or **PLA+** with `0.12–0.16 mm` layer height, `3–4` perimeters, and `100%` infill on the hinge knuckles.
