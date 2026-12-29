# Glasses.Mark2 — Contoured RB5277 54□17-140 Frame (Split-Gap Snap-Fit)

Replaces `Glasses.Mark1`'s flat linear extrusion with a genuinely 3D-contoured replacement frame built by [`build_glasses_mark2.py`](build_glasses_mark2.py) (pure Python 3, zero external dependencies).

## What changed vs. Mark 1 (ChatGPT)
| Feature | Mark 1 (`front_layout_v2.scad`) | Mark 2 (`build_glasses_mark2.py`) |
| --- | --- | --- |
| Front curvature | Flat (`0 D`) | **Base 4 spherical** (`R = 132.5 mm`, ~`2.8 mm` sag) |
| Face-form wrap | Flat (`0°`) | **`5.5°`** wrap around bridge |
| Pantoscopic tilt | None (`0°`) | **`6.0°`** subtle tilt |
| Lens retention | Flat shelf lip (`0.8 mm`) | **True internal V-groove** (`1.15 mm` deep × `1.85 mm` wide) |
| Lens snap-fit relief | Closed rigid ring | **Split gap (`1.6 mm` default)** at lower-outer corner (`212°`) |
| Rim sculpting | Uniform `2.5 mm` block | Tapered browline (`2.65–3.55 mm` wall, `4.3–5.1 mm` depth) |
| Bridge & pads | Flat extruded bar | Sculpted arch bridge + integrated contoured nose pads |
| Endpieces & temples | None | Swept outer lugs + curved 140 mm reference temple arms |

## Generated STLs (all watertight, 0 unmatched edges, 0 degenerate triangles)
- `rb5277_mark2_test_rim_left.stl` — fast single-eye split-gap fit test print (`3,498` tris)
- `rb5277_mark2_front.stl` — full printable front frame with both split-gap rims, bridge, pads, and lugs (`8,660` tris)
- `rb5277_mark2_temples.stl` — contoured 140 mm temple arms (`1,776` tris)
- `rb5277_mark2_assembly.stl` — complete glasses assembly (`10,436` tris)
- `rb5277_mark2_params.json` — exported parameters and resampled lens outline

## Live 3D Viewer (GitHack)
Open `viewer/index.html` through GitHack — `viewer/version.js` automatically checks `commits/main` on GitHub and redirects to the latest commit SHA on `rawcdn.githack.com` to avoid stale caches (same pattern as `Frontier.3DMotionSuperSmashBros2/ui/js/version.js`).

> **Note:** Base 4 curvature, wrap, V-groove depth, and bridge/pad dimensions are starting estimates derived from the RB5277 54□17-140 markings and reference photos. Print `rb5277_mark2_test_rim_left.stl` first to verify lens snap-fit and bevel seating before printing the full front.
