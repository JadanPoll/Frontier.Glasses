# L4 — Component geometry and internals

| Feature | Engineering considerations |
|---|---|
| Gear module, pressure angle, tooth profile | Mesh compatibility, tooth-root strength, contact |
| Backlash and center distance | Binding versus lost motion |
| Snap-fit undercut and ramp | Insertion force versus retention |
| Cantilever length and thickness | Deflection, strain and fatigue |
| Hinge pin clearance | Free motion versus play |
| Bore and shaft fit | Actual printed dimensions versus nominal CAD |
| Thread pitch and engagement | Assembly, stripping and pullout |
| Insert boss geometry | Cracking, pullout and installation |
| Fillet radius | Stress concentration |
| Rib geometry | Stiffness and local buckling |
| Print orientation | Anisotropy relative to load path |
| Perimeters and infill | Load-bearing material distribution |
| Creep and stress relaxation | Loss of preload under sustained load |
| Contact surface finish | Friction and wear |
| Tolerance stack-up | Assembly-level variation |

## Failure investigation

| Observed symptom | Competing causes | Discriminating comparison |
|---|---|---|
| Gear binds | Center distance, tooth interference, shaft misalignment | Rotate unloaded pair while varying center distance |
| Clasp breaks | Excessive strain, root stress concentration, weak layer interface | Compare root geometry and print orientation under equivalent deflection |
| Clasp loosens over time | Creep, wear, permanent deformation | Compare retained force after dwell versus repeated cycling |
| Screw strips | Insufficient engagement, weak boss, excessive torque | Compare printed threads and metal inserts in equivalent bosses |
| Joint wobbles | Clearance, compliance, wear | Measure unloaded play versus deflection under load |
| Frame cracks | Stress concentration, anisotropy, buckling | Compare failure location and load direction |

These are candidate diagnoses, not recorded experimental findings.
