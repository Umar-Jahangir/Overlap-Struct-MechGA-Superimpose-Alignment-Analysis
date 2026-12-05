#!/usr/bin/env python3
"""Decompose INSERTs and measure the green-circled regions."""
from __future__ import annotations

import math
from pathlib import Path

from ezdxf import recover
from ezdxf.disassemble import recursive_decompose

DXF = Path(
    r"E:\VIT\CSE(IOT, CS & BT)\Third year\Sem5\VIT-GrpProject\EDI\New folder\EDI_sem5"
    r"\jobs\495e4e8215b9\out\superimposed.dxf"
)


def collect_circles(msp, x0, y0, r=700.0):
    mech, str_ = [], []
    for e in recursive_decompose(msp):
        if e.dxftype() != "CIRCLE":
            continue
        layer = e.dxf.layer or ""
        cx, cy = float(e.dxf.center.x), float(e.dxf.center.y)
        if abs(cx - x0) > r or abs(cy - y0) > r:
            continue
        rad = float(e.dxf.radius)
        row = (cx, cy, rad, layer)
        if layer.startswith("MECH|"):
            mech.append(row)
        elif layer.startswith("STR|"):
            str_.append(row)
    return mech, str_


def collect_segments(msp, x0, y0, r=700.0):
    mech, str_ = [], []
    for e in recursive_decompose(msp):
        layer = e.dxf.layer or ""
        et = e.dxftype()
        pts = []
        if et == "LINE":
            pts = [(float(e.dxf.start.x), float(e.dxf.start.y)),
                   (float(e.dxf.end.x), float(e.dxf.end.y))]
        elif et == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in e.get_points("xy")]
        else:
            continue
        if not any(abs(x - x0) <= r and abs(y - y0) <= r for x, y in pts):
            continue
        target = mech if layer.startswith("MECH|") else str_ if layer.startswith("STR|") else None
        if target is None:
            continue
        for a, b in zip(pts, pts[1:]):
            target.append((a, b, layer))
        if et == "LWPOLYLINE" and getattr(e, "closed", False) and len(pts) > 2:
            target.append((pts[-1], pts[0], layer))
    return mech, str_


def boltish(rows):
    return [r for r in rows if 3.0 <= r[2] <= 45.0]


def report(name, msp, x0, y0, r=500.0):
    print(f"\n===== {name} ({x0:.1f},{y0:.1f}) =====")
    mech, strc = collect_circles(msp, x0, y0, r)
    mb, sb = boltish(mech), boltish(strc)
    print(f"circles MECH={len(mech)} (bolts {len(mb)})  STR={len(strc)} (bolts {len(sb)})")
    for label, rows in (("MECH", mb), ("STR", sb)):
        for cx, cy, rad, layer in sorted(rows):
            print(f"  {label} r={rad:.2f} ({cx:.2f},{cy:.2f}) {layer}")

    # pair each MECH bolt to nearest STR bolt
    if mb and sb:
        print("MECH→nearest STR bolt:")
        for m in sorted(mb):
            best = min(sb, key=lambda s: math.hypot(m[0] - s[0], m[1] - s[1]))
            d = math.hypot(m[0] - best[0], m[1] - best[1])
            print(f"  ({m[0]:.1f},{m[1]:.1f}) → ({best[0]:.1f},{best[1]:.1f}) dist={d:.3f} mm")
    elif mb and not sb:
        print("MECH bolts exist, NO STR bolt/hole circles in radius — hole pairing impossible here")
    elif sb and not mb:
        print("STR bolts exist, no MECH bolt circles in radius")

    # How far are MECH bolts from nearest STR line (crude plate-edge check)
    msegs, ssegs = collect_segments(msp, x0, y0, r)
    print(f"segments MECH={len(msegs)} STR={len(ssegs)}")

    def dist_point_seg(px, py, a, b):
        ax, ay = a
        bx, by = b
        vx, vy = bx - ax, by - ay
        L2 = vx * vx + vy * vy
        if L2 < 1e-12:
            return math.hypot(px - ax, py - ay)
        t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
        qx, qy = ax + t * vx, ay + t * vy
        return math.hypot(px - qx, py - qy)

    if mb and ssegs:
        print("each MECH bolt → nearest STR segment:")
        for m in sorted(mb):
            best = min(dist_point_seg(m[0], m[1], a, b) for a, b, _ in ssegs)
            print(f"  ({m[0]:.1f},{m[1]:.1f}) dist_to_STR_geom={best:.3f} mm")


def main():
    doc, _ = recover.readfile(str(DXF))
    msp = doc.modelspace()

    # Photo 1 reds (known flagged)
    report("RED MM-0001 BOLT_OFF_PLATE", msp, 220251.9, -162983.7, 300)
    report("RED MM-0002 BOLT_OFF_PLATE", msp, 220251.9, -160143.7, 300)

    # Photo 1 green candidate: east of red pads, 4-bolt box on horizontal centreline.
    # Also check PATTERN_OFFSET sites that ARE flagged, in case green is one of them.
    report("PATTERN MM-0050 (71.6mm flagged)", msp, 222327.0, -162599.5, 400)
    report("PATTERN MM-0051 (71.6mm flagged)", msp, 223327.0, -162599.5, 400)

    # Scan band east of red for MECH bolt clusters that have NO nearby QA text
    print("\n===== scan MECH bolt clusters x=221000..224000 y=-163500..-161500 =====")
    bolts = []
    for e in recursive_decompose(msp):
        if e.dxftype() != "CIRCLE":
            continue
        layer = e.dxf.layer or ""
        if not layer.startswith("MECH|"):
            continue
        cx, cy = float(e.dxf.center.x), float(e.dxf.center.y)
        rad = float(e.dxf.radius)
        if 3 <= rad <= 45 and 221000 <= cx <= 224000 and -163500 <= cy <= -161500:
            bolts.append((cx, cy, rad, layer))
    print(f"MECH bolts in band: {len(bolts)}")
    for b in sorted(bolts):
        print(" ", b)

    # Photo 2: around P12 (222256, -166705) — look ABOVE the label for the 6-bolt group
    report("near P12 label", msp, 222256.0, -166705.0, 900)
    report("six-bolt candidate above P12", msp, 222256.0, -165200.0, 900)
    report("MM-0037/38 6-bolt-ish", msp, 221106.5, -164600.0, 700)


if __name__ == "__main__":
    main()
