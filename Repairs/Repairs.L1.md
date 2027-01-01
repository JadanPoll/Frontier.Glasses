# L1 — Functional subsystems

| Subsystem | Constituent mechanisms | Function | Observable failures |
|---|---|---|---|
| Filament management | Spool, holder, dry box, feeders, PTFE tubes, sensors, hub, buffer | Store, select, deliver and retract filament | Tangling, binding, load/unload faults |
| Motion and positioning | XY rails, belts, pulleys, motors, Z mechanism | Position nozzle relative to bed | Layer shifts, binding, scraping |
| Material deposition | Extruder, drive gears, idler, heatbreak, heater, thermistor, nozzle | Meter, melt and deposit filament | Clicking, ground filament, gaps, clogs, leakage |
| Build platform | Plate, coating, heater, leveling sensor | Establish an adherent construction surface | Poor adhesion, curled corners |
| Thermal management | Part cooling fan, heatsink fan, ducts, chamber ventilation | Control material solidification and prevent heat creep | Poor overhangs, heat creep, temperature errors |
| Electrical and power | Power supply, drivers, wiring, switching circuitry | Supply and switch electrical power | Power loss, actuator faults |
| Computational control | Firmware, sensors, G-code | Coordinate motion, extrusion and temperature | Homing, sensor, communication errors |
| Automated servicing | Cutter, wiper, purge system, calibration mechanisms | Prepare and maintain the printing system | Failed changes, contamination, calibration faults |
