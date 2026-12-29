"""Approximate planar lens outline gauge from overhead photo.
Requires CadQuery 2.x. Run: python lens_gauge_v2.py
The card is assumed to be ID-1 (85.60 x 53.98 mm). Trace is hand-estimated.
No lens groove or frame hinge geometry is included. Do not force the lens.
"""
from pathlib import Path
import numpy as np
import cadquery as cq

# Estimated intersections of the card's straight edges, in photo pixels.
CARD_CORNERS = [(154,332),(1769,277),(1800,1304),(191,1353)]
# Outer lens silhouette in the same photograph, clockwise in image coordinates.
TRACE = [(600,754),(770,760),(910,777),(1000,807),(1064,862),
 (1113,940),(1148,1030),(1174,1120),(1182,1195),(1172,1250),
 (1142,1290),(1080,1314),(970,1328),(820,1337),(650,1340),
 (480,1330),(350,1310),(264,1281),(211,1240),(183,1180),
 (172,1100),(190,996),(214,904),(245,837),(292,795),(360,768),(450,755)]
CLEARANCE = 0.15  # radial clearance in mm; adjust for your printer
WALL = 2.5        # mm
DEPTH = 2.0       # mm

def profile():
    dst = [(0,0),(85.6,0),(85.6,53.98),(0,53.98)]
    a, b = [], []
    for (x,y),(u,v) in zip(CARD_CORNERS,dst):
        a.extend([[x,y,1,0,0,0,-u*x,-u*y],
                  [0,0,0,x,y,1,-v*x,-v*y]])
        b.extend([u,v])
    h = np.r_[np.linalg.solve(a,b),1].reshape(3,3)
    points = []
    for x,y in TRACE:
        p = h @ [x,y,1]
        points.append((p[0]/p[2],-p[1]/p[2]))
    points = np.array(points)
    points -= (points.min(axis=0)+points.max(axis=0))/2
    return [tuple(p) for p in points]

def gauge():
    edge = cq.Workplane("XY").spline(profile(), periodic=True).val()
    wire = cq.Wire.assembleEdges([edge])
    inner = wire.offset2D(CLEARANCE, kind="intersection")[0]
    outer = wire.offset2D(CLEARANCE+WALL, kind="intersection")[0]
    return cq.Workplane("XY").add(cq.Face.makeFromWires(outer,[inner])).extrude(DEPTH)

if __name__ == "__main__":
    shape = gauge()
    if not shape.val().isValid():
        raise RuntimeError("Invalid CAD solid")
    out = Path(__file__).resolve().parent / "lens_gauge_v2.stl"
    cq.exporters.export(shape,str(out),tolerance=0.02,angularTolerance=0.1)
    print(out.name)
