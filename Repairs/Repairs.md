# 3D Printer Repairs

A practical map from **observed failure → mechanism → discriminating check → intervention**. Start with reversible checks before disassembling a printer or replacing parts.

## Structures of 3D printers

| Subsystem | Components | Contract | Observable failure |
|---|---|---|---|
| Material supply | Spool, holder, dry box, optional AMS | Supply filament without tangles or excess drag | Spool stops, unwinds, or binds |
| Filament transport | PTFE tubes, feeders, sensors, hub, buffer | Deliver/retract filament reliably | Load/unload faults, repeated retries |
| Extruder | Drive gears, idler, motor | Grip and meter filament | Clicking, ground filament, gaps |
| Hotend | Heatbreak, heater, thermistor, nozzle, hotend fan | Melt material at a stable rate without heat creep | Clogs, temperature errors, leakage |
| Motion | XY rails, belts, pulleys, motors, Z mechanism | Position tool and bed accurately | Layer shifts, binding, scraping |
| Build surface | Plate, coating, heater, leveling sensor | Establish a level and adherent first layer | Poor adhesion, curled corners |
| Cooling | Part cooling fan, heatsink fan, duct | Solidify print while keeping heatbreak cool | Poor overhangs, heat creep |
| Control | Firmware, sensors, wiring, G-code | Execute intended motion and thermal commands | Homing, sensor, or communication errors |

These components vary by printer architecture (Cartesian, CoreXY, bedslinger, delta) and by material system (direct feed, Bowden, AMS/MMU).

### Sketch 1 — material and control paths

```mermaid
flowchart LR
  A[Spool] --> B[Optional AMS feeder]
  B --> C[PTFE and buffer]
  C --> D[Toolhead extruder]
  D --> E[Hotend and nozzle]
  E --> F[Print on bed]
  G[Slicer and G-code] --> H[Controller]
  H --> D
  H --> E
  H --> I[XY and Z motion]
  H --> J[Bed heating and fans]
```

The AMS is optional; when bypassed, filament is fed into the toolhead through the supported external path. Buffer and hub architecture differs by model.

### Sketch 2 — isolate the first failing boundary

```mermaid
flowchart TD
  A[Observe failure] --> B{Is filament delivered to toolhead?}
  B -->|No| C[Check spool, feeder, PTFE, sensors, buffer]
  B -->|Yes| D{Does hotend extrude normally?}
  D -->|No| E[Check drive grip, temperatures, cooling, nozzle]
  D -->|Yes| F{Is material placed correctly?}
  F -->|No| G[Check axes, calibration, bed, slicer]
  F -->|Yes| H[Check material behavior and part geometry]
```

## Taxonomy of problems

| Symptom | Competing hypotheses | First discriminating check | Next action |
|---|---|---|---|
| Filament will not load | Tangled spool, PTFE resistance, feeder issue, sensor fault | Identify the last location reached; try another slot or supported external feed | Inspect the failed segment and error code |
| Filament will not retract | Swollen tip, cutter problem, high PTFE drag, stuck spool | Check whether filament moves after commanded unload | Follow model-specific unload/recovery procedure |
| Clicking / ground filament | Nozzle clog, too-low temperature, overly aggressive flow, idler issue | Check temperature, inspect filament at gear, observe manual extrusion | Isolate nozzle vs drive and correct underlying resistance |
| Material missing between lines | Under-extrusion, nozzle obstruction, slicer flow, wet/variable filament | Compare normal extrusion with print extrusion using stock profile | Clean or correct only the implicated subsystem |
| First layer will not stick | Dirty/incorrect plate, leveling error, wrong material profile, Z offset | Clean correct plate; inspect line shape | Recalibrate or adjust material/plate settings |
| Elephant foot / first layer too thin | Excessive first-layer compression or flow | Inspect first layer and compare calibrated height | Correct first-layer setting; avoid forcing nozzle into plate |
| Strings between parts | Moisture, excess temperature, retraction, travel path | Use known-dry material and stock profile | Change one factor at a time |
| Corners lift | Cooling gradient, weak adhesion, high shrinkage | Compare plate prep and enclosure/material guidance | Fix adhesion and thermal environment |
| Shifted layers | Belt/pulley slip, collision, obstruction | Inspect direction of shift, belt path and obstructions with machine cool/off | Correct interference and motion hardware |
| Weak layer bonding | Low temperature, fast print, excessive cooling, moist material | Compare against known-good material profile | Adjust thermal/flow parameters cautiously |
| Blob around nozzle | Failed bed adhesion or hotend leak | Stop print; identify whether material accumulated from print or heater block | Cool and follow official safe removal instructions |
| Temperature fault | Sensor connection, heater failure, cooling/airflow, firmware | Read exact code and sensor readings | Stop operation; inspect only while cooled and powered off |

Sources: [Prusa print-quality troubleshooting](https://help.prusa3d.com/category/print-quality-troubleshooting_225), [under-extrusion](https://help.prusa3d.com/article/under-extrusion_2007), [layer shifting](https://help.prusa3d.com/article/layer-shifting_2020), [first-layer issues](https://help.prusa3d.com/article/first-layer-issues_1804).

## Bambu Lab AMS — filament flow

![Bambu Lab AMS Filament Flow Diagram](Images/Bambu%20Lab%20AMS%20Filament%20Flow%20Diagram.png)

Use this image as a **flow reference**, not evidence that every AMS model has identical components or paths.

| Stage | What to inspect | Useful contrast |
|---|---|---|
| Spool and inlet | Tangling, friction, size/material compatibility | Does a different spool in the same slot work? |
| First-stage feeder | Drive grip, inlet, local detection | Does only one slot fail? |
| Internal routing / hub | Fragments, blockages, tube bends | Do several slots fail at the shared segment? |
| Rear PTFE / buffer | Sharp bends, friction, seated connectors | Does failure occur at the same travel distance? |
| Toolhead inlet / extruder | Sensor, cutter, drive gears | Does the supported external spool path work? |
| Hotend | Melt / retraction conditions | Is extrusion itself normal without AMS? |

**Inference rule:** a failure shared by all slots points more strongly toward shared downstream components; a single-slot failure points more strongly toward that slot's spool or feeder. Neither pattern is proof.

### AMS isolation sequence

1. Record exact printer/AMS model, error code, slot, material, and whether failure happens on **feed** or **retract**.
2. Observe where the filament stops without pulling on a motor-driven path.
3. Compare a second slot with compatible filament, then a second spool in the suspect slot.
4. If supported by the printer, compare with the external-spool path to separate AMS transport from toolhead/hotend failures.
5. Only after localization, follow the manufacturer's instructions for unloading, powering down, removing PTFE or opening a feeder.

Do not force stuck filament or defeat safety interlocks. Let heater/nozzle cool before handling; unplug before electrical/mechanical disassembly. Use manufacturer-prescribed hot operations only when explicitly required.

## Repair case notes

When a real failure occurs, append a short table entry rather than writing a long troubleshooting diary:

| Machine and symptom | Observation | Hypotheses | Discriminating experiment | Outcome / repair |
|---|---|---|---|---|
| _Machine / exact error_ | _What happened and where_ | _What could cause it_ | _Cheapest useful comparison_ | _Evidence, intervention, result_ |

Distinguish **fixed symptom** from **verified cause**: a successful retry may reflect a transient issue.

## References

- [Prusa Knowledge Base — print-quality troubleshooting](https://help.prusa3d.com/category/print-quality-troubleshooting_225)
- [Prusa — under-extrusion](https://help.prusa3d.com/article/under-extrusion_2007)
- [Prusa — layer shifting](https://help.prusa3d.com/article/layer-shifting_2020)
- [Prusa — first-layer issues](https://help.prusa3d.com/article/first-layer-issues_1804)
- [Bambu Lab Wiki](https://wiki.bambulab.com/) — select the **exact AMS and printer model** before repair/disassembly.
