# L0 — Entire machine

## FDM printer

### Material and control paths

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
