#!/usr/bin/env python3
"""Explain MM-0048 / MM-0049 PATTERN_OFFSET markers that look empty on screen."""
from __future__ import annotations

import json
import math
from pathlib import Path

from ezdxf import recover
from ezdxf.disassemble import recursive_decompose

ROOT = Path(r"E:\VIT\CSE(IOT, CS & BT)\Third year\Sem5\VIT-GrpProject\EDI\New folder\EDI_sem5")
FINDINGS = ROOT / "jobs" / "495e4e8215b9" / "out" / "findings.json"
DXF = Path(r"C:\Users\Umar\Downloads\superimposed.dxf")
# Prefer job copy with | separators if downloads used $
JOB_DXF = ROOT / "jobs" / "495e4e8215b9" / "out" / "superimposed.dxf"


def show_finding(fid: str, data: dict) -> dict:
    for f in data.get("findings") or []:
        if f.get("id") == fid:
            keep = {
                k: f.get(k)
                for k in (
                    "id", "kind", "severity", "location", "str_location",
                    "offset_mm", "magnitude_mm", "tolerance_mm", "message",
                    "mech_ref", "str_ref", "details",
                )
            }
            print(json.dumps(keep, indent=2, default=str))
            return f
    print(f"{fid} not found")
    return {}


def nearby(msp, x0, y0, r=400.0):
    circles = []
    inserts = []
    texts = []
    segs = 0
    for e in recursive_decompose(msp):
        et = e.dxftype()
        layer = e.dxf.layer or ""
        if et == "CIRCLE":
            cx, cy = float(e.dxf.center.x), float(e.dxf.center.y)
            if abs(cx - x0) <= r and abs(cy - y0) <= r:
                circles.append((cx, cy, float(e.dxf.radius), layer))
        elif et == "TEXT":
            ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
            if abs(ix - x0) <= r and abs(iy - y0) <= r:
                texts.append((ix, iy, e.dxf.text, layer))
        elif et == "LINE":
            x1, y1 = float(e.dxf.start.x), float(e.dxf.start.y)
            x2, y2 = float(e.dxf.end.x), float(e.dxf.end.y)
            if abs((x1 + x2) / 2 - x0) <= r and abs((y1 + y2) / 2 - y0) <= r:
                segs += 1
        elif et == "LWPOLYLINE":
            pts = [(float(p[0]), float(p[1])) for p in e.get_points("xy")]
            if any(abs(x - x0) <= r and abs(y - y0) <= r for x, y in pts):
                segs += 1

    # top-level INSERTs (not decomposed) — visibility clue
    for e in msp.query("INSERT"):
        ix, iy = float(e.dxf.insert.x), float(e.dxf.insert.y)
        if abs(ix - x0) <= r and abs(iy - y0) <= r:
            inserts.append((ix, iy, e.dxf.name, e.dxf.layer))

    print(f"within {r}mm of ({x0:.1f},{y0:.1f}):")
    print(f"  circles={len(circles)}  line/poly segs≈{segs}  texts={len(texts)}  inserts={len(inserts)}")
    for row in sorted(circles, key=lambda t: (t[3], t[0], t[1]))[:30]:
        print(f"  CIRCLE r={row[2]:.2f} at ({row[0]:.1f},{row[1]:.1f}) {row[3]}")
    for row in inserts[:20]:
        print(f"  INSERT {row[2]} at ({row[0]:.1f},{row[1]:.1f}) {row[3]}")
    for row in texts[:15]:
        print(f"  TEXT {row[2]!r} at ({row[0]:.1f},{row[1]:.1f}) {row[3]}")


def main():
    data = json.loads(FINDINGS.read_text(encoding="utf-8"))
    f48 = show_finding("MM-0048", data)
    print("---")
    f49 = show_finding("MM-0049", data)

    path = JOB_DXF if JOB_DXF.exists() else DXF
    print(f"\nDXF: {path}")
    doc, _ = recover.readfile(str(path))
    msp = doc.modelspace()

    for fid, f in (("MM-0048", f48), ("MM-0049", f49)):
        if not f:
            continue
        loc = f.get("location") or [0, 0]
        sloc = f.get("str_location")
        print(f"\n######## {fid} marker at MECH loc {loc}")
        nearby(msp, loc[0], loc[1], 500)
        if sloc:
            d = math.hypot(loc[0] - sloc[0], loc[1] - sloc[1])
            print(f"\nSTR location {sloc}  (marker→str distance = {d:.2f} mm = reported magnitude?)")
            nearby(msp, sloc[0], sloc[1], 500)


if __name__ == "__main__":
    main()
