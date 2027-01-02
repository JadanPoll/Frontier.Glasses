# Glasses.Mark4 — Post-Print Tuned (Tight Snap-Fit + Filleted Bridge & Lugs)

Updated directly from the first real-world print test of Mark 3.1 (Dec 29, 2026).

## What changed vs. Mark 3.1 (from the actual printed test-fit photos)
| Area | Mark 3.1 (First Print) | Mark 4 (Tuned) |
| --- | --- | --- |
| Lens snap-fit | `+0.22 mm` clearance, `1.60 mm` gap (slightly loose) | **`-0.04 mm`** tension clearance, **`1.05 mm`** gap |
| Lower-temporal corner | Slight air wedge next to gap | Smooth **`0.42 mm`** inward Gaussian tuck |
| Nose bridge | `4.4 mm` narrow bar, butt-joint crack seam | **Flared filleted shoulders (`6.5 mm` root → `4.8 mm` center, `4.95 mm` deep)** deeply embedded inside both rims |
| Outer hinge lugs | Hairline split seam at rim root | **Flared filleted root (`6.9 mm` tall)** deeply merged into outer rim wall |
| Hinge knuckle & bore | `R=2.90 mm`, `Ø2.00 mm` bore | **`R=3.25 mm`**, **`Ø2.20 mm`** bore (easier `1.75 mm` filament pin) |
| Rim walls | `2.55–3.45 mm` | **`2.85–3.70 mm`** (stronger continuous wall loops) |
| Clear nose spacing | `12.91 / 14.61 / 19.17 mm` | **`13.43 / 15.13 / 19.69 mm`** (`center_spacing = 72.6 mm`) |

## Better Bambu Studio / OrcaSlicer Support Settings (cleaner print!)
The first print put dense support teeth inside the V-groove and split gap. Change these in the **`Support`** tab:
- **Type:** `Tree (auto)` (`Tree Slim`)
- **On build plate only:** **ON** (prevents supports growing inside the lens groove!)
- **Top Z distance:** `0.24 mm` (makes PETG/ABS supports peel off cleanly)
- **Layer height:** `0.12 mm` (smoother curves & groove)
- **Wall loops:** `4` · **Infill:** `100%`
- **Optional (OrcaSlicer):** `X-Y hole compensation = +0.05 mm` if the hinge pin feels snug

## Watertight STLs (`unmatched_halfedges = 0`, `degen = 0`)
- `rb5277_mark4_front.stl` (`9,656` tris, `147.9 × 38.4 × 16.7 mm`)
- `rb5277_mark4_temple_left.stl` & `rb5277_mark4_temple_right.stl` (`1,128` tris each)
- `rb5277_mark4_test_rim_left.stl` (`3,498` tris)
- `rb5277_mark4_hinge_test.stl` (`504` tris, `42.0 × 3.0 × 6.5 mm`)
- `rb5277_mark4_assembly.stl` (`11,912` tris, reference only)
