# 3D Printer Repairs

| Level | Example |
|---|---|
| [L0 — Entire machine](Repairs.L0.md) | FDM printer |
| [L1 — Functional subsystem](Repairs.L1.md) | Filament management |
| [L2 — Alternative architectures](Repairs.L2.md) | AMS, MMU, independent extruders, tool changers |
| [L3 — Constituent mechanisms](Repairs.L3.md) | Feeder, cutter, buffer, multiplexer |
| [L4 — Component internals](Repairs.L4.md) | Gear geometry, motor windings, sensor circuitry |

[Readings](readings.md)

## Fault isolation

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

## Repair case notes

| Machine and symptom | Observation | Hypotheses | Discriminating experiment | Outcome / repair |
|---|---|---|---|---|
| _Machine / exact error_ | _What happened and where_ | _What could cause it_ | _Cheapest useful comparison_ | _Evidence, intervention, result_ |

## Glossary

FDM - Fused Deposition Material                      abcd          gxfvcch  
Resin - A light based kind of 3D printer
