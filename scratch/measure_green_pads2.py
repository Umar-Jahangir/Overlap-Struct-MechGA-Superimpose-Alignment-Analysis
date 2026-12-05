#!/usr/bin/env python3
from __future__ import annotations

import math
from collections import Counter
from pathlib import Path

from ezdxf import recover

DXF = Path(r"C:\Users\Umar\Downloads\superimposed.dxf")
JOB_DXF = Path(
    r"E:\VIT\CSE(IOT, CS & BT)\Third year\Sem5\VIT-GrpProject\EDI\New folder\EDI_sem5"
    r"\jobs\495e4e8215b9\out\superimposed.dxf"
)


def inspect(path: Path) -> None:
    print(f"\n######## {path} size={path.stat().st_size}")
    doc, _ = recover.readfile(str(path))
    msp = doc.modelspace()
    layers = Counter(e.dxf.layer for e in msp)
    print("top layers:")
    for name, n in layers.most_common(25):
        print(f"  {n:5d}  {name}")

    types = Counter(e.dxftype() for e in msp)
    print("entity types:", dict(types))

    # sample CIRCLE layers / radii
    circ_layers = Counter()
    radii = []
    for e in msp.query("CIRCLE"):
        circ_layers[e.dxf.layer] += 1
        radii.append(float(e.dxf.radius))
    print("circle layers:", circ_layers.most_common(15))
    if radii:
        radii.sort()
        print(f"circle radii: n={len(radii)} min={radii[0]:.3f} med={radii[len(radii)//2]:.3f} max={radii[-1]:.3f}")

    # extents
    try:
        ext = doc.modelspace().bbox() if hasattr(msp, "bbox") else None
    except Exception:
        ext = None
    xs, ys = [], []
    for e in msp.query("CIRCLE"):
        xs.append(float(e.dxf.center.x))
        ys.append(float(e.dxf.center.y))
    if xs:
        print(f"circle XY range: x[{min(xs):.1f},{max(xs):.1f}] y[{min(ys):.1f},{max(ys):.1f}]")

    # Look near known finding location
    x0, y0 = 220251.9, -162983.7
    near = []
    for e in msp.query("CIRCLE"):
        cx, cy = float(e.dxf.center.x), float(e.dxf.center.y)
        d = math.hypot(cx - x0, cy - y0)
        if d < 500:
            near.append((d, cx, cy, float(e.dxf.radius), e.dxf.layer))
    print(f"circles within 500 of finding MM-0001: {len(near)}")
    for row in sorted(near)[:20]:
        print(" ", row)

    # INSERT blocks near there?
    inserts = []
    for e in msp.query("INSERT"):
        ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
        if abs(ix - x0) < 800 and abs(iy - y0) < 800:
            inserts.append((ix, iy, e.dxf.name, e.dxf.layer))
    print(f"INSERTs within 800: {len(inserts)}")
    for row in inserts[:20]:
        print(" ", row)

    # TEXT near MM labels
    for e in msp.query("TEXT"):
        t = e.dxf.text or ""
        if t.startswith("MM-"):
            print("QA text", t, "at", float(e.dxf.insert.x), float(e.dxf.insert.y), e.dxf.layer)


def main() -> None:
    inspect(DXF)
    if JOB_DXF.exists() and JOB_DXF.resolve() != DXF.resolve():
        inspect(JOB_DXF)


if __name__ == "__main__":
    main()
