#!/usr/bin/env python3
"""Measure outline/centreline offsets at the green-circled pads."""
from __future__ import annotations

import math
from pathlib import Path

from ezdxf import recover
from ezdxf.disassemble import recursive_decompose

DXF = Path(
    r"E:\VIT\CSE(IOT, CS & BT)\Third year\Sem5\VIT-GrpProject\EDI\New folder\EDI_sem5"
    r"\jobs\495e4e8215b9\out\superimposed.dxf"
)


def segs_in(msp, x0, y0, r, prefix):
    out = []
    for e in recursive_decompose(msp):
        layer = e.dxf.layer or ""
        if not layer.startswith(prefix):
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
        if not any(abs(x - x0) <= r and abs(y - y0) <= r for x, y in pts):
            continue
        for a, b in zip(pts, pts[1:] + ([pts[0]] if et == "LWPOLYLINE" and getattr(e, "closed", False) else [])):
            out.append((a, b, layer))
    return out


def dist_point_seg(px, py, a, b):
    ax, ay = a
    bx, by = b
    vx, vy = bx - ax, by - ay
    L2 = vx * vx + vy * vy
    if L2 < 1e-12:
        return math.hypot(px - ax, py - ay), (ax, ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / L2))
    q = (ax + t * vx, ay + t * vy)
    return math.hypot(px - q[0], py - q[1]), q


def seg_mid(a, b):
    return ((a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5)


def length(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def edge_offsets(name, msp, x0, y0, r=450.0):
    print(f"\n===== {name} =====")
    mech = segs_in(msp, x0, y0, r, "MECH|")
    strs = segs_in(msp, x0, y0, r, "STR|")
    # Prefer MAIN OBJECT / equipment-ish MECH edges
    mech_main = [s for s in mech if "MAIN OBJECT" in s[2] or "All Bought" in s[2] or s[2].endswith("|0")]
    if not mech_main:
        mech_main = mech
    print(f"MECH segs={len(mech)} (mainish {len(mech_main)})  STR segs={len(strs)}")

    # For every MECH segment longer than 50mm, distance from its midpoint to nearest STR seg
    scored = []
    for a, b, layer in mech_main:
        if length(a, b) < 50:
            continue
        mx, my = seg_mid(a, b)
        best = None
        for sa, sb, sl in strs:
            d, q = dist_point_seg(mx, my, sa, sb)
            if best is None or d < best[0]:
                best = (d, q, sl, length(a, b))
        if best:
            scored.append((best[0], best[3], layer, best[2], (mx, my)))
    scored.sort()
    print("MECH edge midpoints → nearest STR geom (smallest distances first):")
    for d, L, ml, sl, mid in scored[:12]:
        print(f"  offset={d:.3f} mm  mech_len={L:.1f}  mid=({mid[0]:.1f},{mid[1]:.1f})  {ml} → {sl}")
    if scored:
        within_5 = sum(1 for d, *_ in scored if d <= 5)
        between = sum(1 for d, *_ in scored if 5 < d <= 25)
        beyond = sum(1 for d, *_ in scored if d > 25)
        print(f"summary of {len(scored)} edges: ≤5mm={within_5}  5–25mm={between}  >25mm={beyond}")
        print(f"median offset={scored[len(scored)//2][0]:.3f} mm  max={scored[-1][0]:.3f} mm")


def centreline_jitter(name, msp, x0, y0, r=400.0):
    print(f"\n===== centreline check {name} =====")
    # Collect near-vertical and near-horizontal lines from MECH and STR
    groups = {"MECH_H": [], "MECH_V": [], "STR_H": [], "STR_V": []}
    for e in recursive_decompose(msp):
        layer = e.dxf.layer or ""
        src = "MECH" if layer.startswith("MECH|") else "STR" if layer.startswith("STR|") else None
        if src is None:
            continue
        if e.dxftype() != "LINE":
            continue
        x1, y1 = float(e.dxf.start.x), float(e.dxf.start.y)
        x2, y2 = float(e.dxf.end.x), float(e.dxf.end.y)
        if not (abs((x1 + x2) / 2 - x0) <= r and abs((y1 + y2) / 2 - y0) <= r):
            continue
        dx, dy = abs(x2 - x1), abs(y2 - y1)
        if dy < 1.0 and dx > 40:  # horizontal
            groups[f"{src}_H"].append(((y1 + y2) / 2, layer, dx))
        elif dx < 1.0 and dy > 40:  # vertical
            groups[f"{src}_V"].append(((x1 + x2) / 2, layer, dy))

    for key, rows in groups.items():
        vals = sorted(r[0] for r in rows)
        print(f"  {key}: n={len(rows)}", end="")
        if len(vals) >= 2:
            # unique-ish positions within 1mm
            uniq = []
            for v in vals:
                if not uniq or abs(v - uniq[-1]) > 1.0:
                    uniq.append(v)
            print(f" unique≈{len(uniq)} positions: " + ", ".join(f"{v:.2f}" for v in uniq[:8]))
            if len(uniq) >= 2:
                gaps = [uniq[i + 1] - uniq[i] for i in range(len(uniq) - 1)]
                print(f"    gaps(mm): " + ", ".join(f"{g:.2f}" for g in gaps[:8]))
        else:
            print()


def main():
    doc, _ = recover.readfile(str(DXF))
    msp = doc.modelspace()

    # Green 4-bolt pad centre ≈ average of the 4 MECH bolts
    edge_offsets("green 4-bolt pad (photo 1)", msp, 223214.6, -162913.7, 450)
    centreline_jitter("green 4-bolt pad", msp, 223214.6, -162913.7, 400)

    # Compare to a RED flagged pad for contrast
    edge_offsets("RED MM-0001 region", msp, 220251.9, -162983.7, 350)

    # Photo 2 assembly around the 6 flagged bolts MM-0037/38 and centre cross
    edge_offsets("photo2 around MM-0037", msp, 221106.5, -164623.0, 500)
    centreline_jitter("photo2 centre cross", msp, 221106.5, -164623.0, 350)

    # Also the PATTERN_OFFSET 71mm site — already flagged, for comparison
    edge_offsets("already-flagged PATTERN MM-0051", msp, 223327.0, -162750.0, 450)


if __name__ == "__main__":
    main()
