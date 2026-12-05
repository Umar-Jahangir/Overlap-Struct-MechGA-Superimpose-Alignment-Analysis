#!/usr/bin/env python3
"""Measure bolt / plate geometry near the green-circled regions.

Photo 1: red marks around ~x=220250 (BOLT_OFF_PLATE). Green 4-bolt pad is
to the right of those, on a horizontal dashed centreline.
Photo 2: six bolts in two rows of three, around a centreline cross (P12).
"""
from __future__ import annotations

import math
from pathlib import Path

from ezdxf import recover

DXF = Path(r"C:\Users\Umar\Downloads\superimposed.dxf")


def centres_near(msp, x0, y0, r=800.0):
    """CIRCLE centres from MECH and STR layers near a point."""
    out = {"MECH": [], "STR": [], "QA": []}
    for e in msp.query("CIRCLE"):
        layer = e.dxf.layer or ""
        cx, cy = float(e.dxf.center.x), float(e.dxf.center.y)
        if abs(cx - x0) > r or abs(cy - y0) > r:
            continue
        rad = float(e.dxf.radius)
        if layer.startswith("MECH|"):
            out["MECH"].append((cx, cy, rad, layer))
        elif layer.startswith("STR|"):
            out["STR"].append((cx, cy, rad, layer))
        elif layer.startswith("QA|"):
            out["QA"].append((cx, cy, rad, layer))
    return out


def lines_near(msp, x0, y0, r=800.0, source=None):
    """LINE / LWPOLYLINE segments near a point, optionally filtered by source prefix."""
    segs = []
    for e in msp:
        layer = e.dxf.layer or ""
        if source and not layer.startswith(source):
            continue
        et = e.dxftype()
        pts = []
        if et == "LINE":
            pts = [(float(e.dxf.start.x), float(e.dxf.start.y)),
                   (float(e.dxf.end.x), float(e.dxf.end.y))]
        elif et == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in e.get_points("xy")]
        else:
            continue
        # keep if any vertex is near
        if not any(abs(x - x0) <= r and abs(y - y0) <= r for x, y in pts):
            continue
        for a, b in zip(pts, pts[1:]):
            segs.append((a, b, layer))
        if et == "LWPOLYLINE" and e.closed and len(pts) > 2:
            segs.append((pts[-1], pts[0], layer))
    return segs


def nearest_pair(a_pts, b_pts):
    best = None
    for ax, ay, ar, al in a_pts:
        for bx, by, br, bl in b_pts:
            d = math.hypot(ax - bx, ay - by)
            if best is None or d < best[0]:
                best = (d, (ax, ay, ar, al), (bx, by, br, bl))
    return best


def summarize_region(name, msp, x0, y0, r=600.0):
    print(f"\n===== {name} around ({x0:.1f}, {y0:.1f}) r={r} =====")
    c = centres_near(msp, x0, y0, r)
    print(f"MECH circles: {len(c['MECH'])}  STR circles: {len(c['STR'])}  QA circles: {len(c['QA'])}")
    # bolt-sized circles (r ~ 3..45 mm, same as policy)
    mech_bolts = [p for p in c["MECH"] if 3.0 <= p[2] <= 45.0]
    str_bolts = [p for p in c["STR"] if 3.0 <= p[2] <= 45.0]
    print(f"MECH bolt-sized: {len(mech_bolts)}  STR bolt-sized: {len(str_bolts)}")
    for label, pts in (("MECH", mech_bolts), ("STR", str_bolts)):
        for cx, cy, rad, layer in sorted(pts, key=lambda p: (p[0], p[1])):
            print(f"  {label} r={rad:.2f} at ({cx:.2f},{cy:.2f}) layer={layer}")

    if mech_bolts and str_bolts:
        print("nearest MECH→STR bolt pairs (each MECH once):")
        used = set()
        for m in sorted(mech_bolts, key=lambda p: (p[0], p[1])):
            best = None
            for i, s in enumerate(str_bolts):
                if i in used:
                    continue
                d = math.hypot(m[0] - s[0], m[1] - s[1])
                if best is None or d < best[0]:
                    best = (d, i, s)
            if best is None:
                print(f"  MECH ({m[0]:.1f},{m[1]:.1f}) → no free STR bolt")
                continue
            d, i, s = best
            used.add(i)
            print(f"  MECH ({m[0]:.1f},{m[1]:.1f}) → STR ({s[0]:.1f},{s[1]:.1f})  dist={d:.3f} mm")
    elif mech_bolts and not str_bolts:
        print("MECH bolts present, no STR bolt/hole circles nearby — bolt-hole check cannot pair")
    elif str_bolts and not mech_bolts:
        print("STR bolts present, no MECH bolt circles nearby")

    # QA mismatch circles
    if c["QA"]:
        print("QA circles:")
        for cx, cy, rad, layer in c["QA"]:
            print(f"  {layer} r={rad:.1f} at ({cx:.1f},{cy:.1f})")


def main() -> None:
    doc, _ = recover.readfile(str(DXF))
    msp = doc.modelspace()

    # Known red-marked BOLT_OFF_PLATE locations from findings
    summarize_region("RED pad MM-0001", msp, 220251.9, -162983.7, r=250)
    summarize_region("RED pad MM-0002", msp, 220251.9, -160143.7, r=250)

    # Photo 1 green: 4-bolt pad to the right of those red pads.
    # Scan for 4-bolt MECH clusters around x=221000..224000, y=-163500..-159500
    print("\n===== scan for 4-bolt MECH clusters east of red pads =====")
    mech = []
    for e in msp.query("CIRCLE"):
        layer = e.dxf.layer or ""
        if not layer.startswith("MECH|"):
            continue
        cx, cy = float(e.dxf.center.x), float(e.dxf.center.y)
        rad = float(e.dxf.radius)
        if not (3.0 <= rad <= 45.0):
            continue
        if 220800 <= cx <= 224500 and -163800 <= cy <= -159500:
            mech.append((cx, cy, rad, layer))
    print(f"candidate MECH bolts in band: {len(mech)}")
    # crude clustering by proximity 400 mm
    unused = set(range(len(mech)))
    clusters = []
    while unused:
        i = min(unused)
        unused.remove(i)
        cluster = [mech[i]]
        changed = True
        while changed:
            changed = False
            for j in list(unused):
                x, y, _, _ = mech[j]
                if any(math.hypot(x - c[0], y - c[1]) <= 400 for c in cluster):
                    cluster.append(mech[j])
                    unused.remove(j)
                    changed = True
        if len(cluster) >= 3:
            clusters.append(cluster)
    for k, cluster in enumerate(clusters):
        xs = [c[0] for c in cluster]
        ys = [c[1] for c in cluster]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        print(f"\ncluster {k}: n={len(cluster)} centre=({cx:.1f},{cy:.1f})")
        summarize_region(f"cluster {k}", msp, cx, cy, r=350)

    # Photo 2: six bolts, label P12. Search TEXT "P12"
    print("\n===== search P12 label =====")
    for e in msp.query("TEXT"):
        t = (e.dxf.text or "").strip()
        if "P12" in t.upper() or t.upper() == "P12":
            print("TEXT", t, "at", float(e.dxf.insert.x), float(e.dxf.insert.y), "layer", e.dxf.layer)
    for e in msp.query("MTEXT"):
        t = (e.text or "").strip()
        if "P12" in t.upper():
            print("MTEXT", t[:40], "at", float(e.dxf.insert.x), float(e.dxf.insert.y), "layer", e.dxf.layer)

    # Also: findings with 6 nearby bolts — look at BOLT_HOLE around 227xxx / 226xxx
    summarize_region("possible 6-bolt zone A", msp, 227500, -163050, r=900)
    summarize_region("possible 6-bolt zone B", msp, 226400, -159160, r=900)


if __name__ == "__main__":
    main()
