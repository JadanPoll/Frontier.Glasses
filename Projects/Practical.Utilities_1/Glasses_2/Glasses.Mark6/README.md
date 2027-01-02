# Glasses.Mark6 — Closed 360° Rim, Wayfarer Bridge & Vertical C-Clip Snap Hinge (Z-Up)

**Final Mark 6.4** locks in the winning **`Clip H`** from Sweep 2 and exports every STL in **standard slicer/GitHub Z-up coordinates (`z_min = 0.000`)**.

## Empirical C-Clip Reference Table (`Ø4.50 mm` pin, `6.20 mm` tall, **SnapSpeed PLA on Bambu P1S**)
Saved for posterity from Sweep 1 (`f3cf223`) & Sweep 2 (`506265b`):

| Clip | `r_in` (clr) | Wall | Wrap | Snap defl. | Real-World Result (PLA, `P1S-Cyan`) |
| --- | --- | --- | --- | --- | --- |
| Mark 6.3 | `2.33` (`+0.08`) | `1.20 mm` | `228°` | `0.24 mm` | Too loose — connects, not snappy |
| A | `2.28` (`+0.03`) | `1.30 mm` | `234°` | `0.44 mm` | Mild+ |
| B | `2.25` (`+0.00`) | `1.35 mm` | `238°` | `0.56 mm` | Medium |
| C | `2.22` (`-0.03`) | `1.40 mm` | `242°` | `0.69 mm` | Firm |
| **D / E** | `2.20` (`-0.05`) | `1.65 mm` | `248°` | `0.85 mm` | **Great for smooth rotation** *(note: cracked in damp fan-less PETG on X1C-Yellow!)* |
| **F** | `2.17` (`-0.08`) | `1.75 mm` | `254°` | `1.03 mm` | **Best general-purpose DIY snap hinge** |
| **G** | `2.14` (`-0.11`) | `1.85 mm` | `260°` | `1.22 mm` | Balanced firm hold |
| **H ★ (Locked)** | **`2.10` (`-0.15`)** | **`1.95 mm`** | **`266°`** | **`1.43 mm`** | **Very tight install, rock-solid lock** *(breaks in smoothly with wear)* |

## Mark 6.4 Final Specs (All Watertight, All Z-Up, `z_min = 0.000`)
- **Hinge:** `Clip H` (`R_in = 2.10 mm`, `R_out = 4.05 mm`, `266°` wrap, `5.40 mm` tall) on `Ø4.50 mm` pin with `Ø5.70 mm` retention flanges & continuous solid open-stop shoulder
- **Lens rims:** Continuous **closed 360° rings** (`+0.06 mm` clearance, `1.65 × 1.25 mm` V-groove)
- **Bridge:** Wayfarer-thick **`8.4 → 10.6 mm`**, **`5.80 mm` deep**
- **Compatibility:** Existing Mark 6.1 front frames reuse the exact same `Ø4.50 mm` pins — just print the new **Z-up** temples!

## Files (`unmatched_halfedges = 0`, `degen = 0`)
- `rb5277_mark6_temple_left.stl` & `rb5277_mark6_temple_right.stl` — **winning Clip H snap temples (Z-up)**
- `rb5277_mark6_front.stl` — full front frame with C-clip pins (Z-up)
- `rb5277_mark6_test_rim_left.stl` — single-eye closed 360° fit test (Z-up)
- `rb5277_mark6_cclip_hinge_test.stl` — single Clip H coupon (Z-up)
- `rb5277_mark6_cclip_sweep.stl` & `rb5277_mark6_cclip_sweep2.stl` — saved tolerance sweeps
- `rb5277_mark6_assembly.stl` — complete reference assembly (Z-up)
