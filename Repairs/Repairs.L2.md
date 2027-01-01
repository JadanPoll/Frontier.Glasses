# L2 — Alternative architectures

## Filament management

| Architecture | Implementation |
|---|---|
| Single-spool feed | One filament path |
| Filament multiplexer | Multiple spools share a toolhead (AMS, MMU) |
| Independent extruders | Separate extrusion paths |
| Tool changer | Interchangeable toolheads |

### Bambu Lab AMS — filament flow

![Bambu Lab AMS Filament Flow Diagram](Images/Bambu%20Lab%20AMS%20Filament%20Flow%20Diagram.png)

| Stage | What to inspect | Useful contrast |
|---|---|---|
| Spool and inlet | Tangling, friction, size/material compatibility | Does a different spool in the same slot work? |
| First-stage feeder | Drive grip, inlet, local detection | Does only one slot fail? |
| Internal routing / hub | Fragments, blockages, tube bends | Do several slots fail at the shared segment? |
| Rear PTFE / buffer | Sharp bends, friction, seated connectors | Does failure occur at the same travel distance? |
| Toolhead inlet / extruder | Sensor, cutter, drive gears | Does the supported external spool path work? |
| Hotend | Melt / retraction conditions | Is extrusion itself normal without AMS? |

**Failure localization:** all slots failing → inspect shared PTFE, buffer, hub and toolhead; one slot failing → inspect its spool, inlet and feeder.

#### AMS isolation sequence

1. Record exact printer/AMS model, error code, slot, material, and whether failure happens on **feed** or **retract**.
2. Observe where the filament stops without pulling on a motor-driven path.
3. Compare a second slot with compatible filament, then a second spool in the suspect slot.
4. If supported by the printer, compare with the external-spool path to separate AMS transport from toolhead/hotend failures.
5. Only after localization, follow the manufacturer's instructions for unloading, powering down, removing PTFE or opening a feeder.

Do not force stuck filament or defeat safety interlocks. Let heater/nozzle cool before handling; unplug before electrical/mechanical disassembly. Use manufacturer-prescribed hot operations only when explicitly required.
