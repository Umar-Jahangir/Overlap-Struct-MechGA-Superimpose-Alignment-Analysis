#!/usr/bin/env python3
from __future__ import annotations
import json, math
from pathlib import Path
from ezdxf import recover
from ezdxf.disassemble import recursive_decompose

ROOT = Path(".").resolve()
JOB = ROOT / "jobs" / "495e4e8215b9"
MISMATCH = JOB / "stages" / "mismatch.json"
FINDINGS = JOB / "out" / "findings.json"

def main():
    findings = json.loads(FINDINGS.read_text(encoding="utf-8"))
    targets = {f["id"]: f for f in findings["findings"] if f["id"] in ("MM-0048", "MM-0049")}
    raw = json.loads(MISMATCH.read_text(encoding="utf-8"))
    print("mismatch top keys:", list(raw.keys()))

    def walk(obj, path=""):
        if isinstance(obj, dict):
            if obj.get("kind") == "PATTERN_OFFSET" and (
                abs(float(obj.get("magnitude_mm") or 0) - 76.37) < 0.1
                or abs(float(obj.get("magnitude_mm") or 0) - 99.75) < 0.1
                or "116024" in str(obj) or "116167" in str(obj)
            ):
                print("FOUND at", path)
                print(json.dumps(obj, indent=2, default=str)[:2500])
            for k, v in obj.items():
                walk(v, path + "/" + str(k))
        elif isinstance(obj, list):
            for i, v in enumerate(obj):
                walk(v, path + f"[{i}]")
    walk(raw)

    for dxf in (JOB / "cleaned").glob("*.dxf"):
        print(f"\n## cleaned {dxf.name}")
        doc, _ = recover.readfile(str(dxf))
        for name in doc.blocks.keys():
            if any(s in name for s in ("116024", "116167", "115136", "114890")):
                print(" block:", name)
        for e in doc.modelspace().query("INSERT"):
            n = e.dxf.name or ""
            if any(s in n for s in ("116024", "116167", "115136", "114890")):
                print(f" INSERT {n} at ({float(e.dxf.insert.x):.1f},{float(e.dxf.insert.y):.1f}) layer={e.dxf.layer}")

    print("\n## nearest bolt-sized circles in superimposed")
    doc, _ = recover.readfile(str(JOB / "out" / "superimposed.dxf"))
    msp = doc.modelspace()
    bolts = []
    for e in recursive_decompose(msp):
        if e.dxftype() != "CIRCLE":
            continue
        r = float(e.dxf.radius)
        if 3.0 <= r <= 45.0:
            bolts.append((float(e.dxf.center.x), float(e.dxf.center.y), r, e.dxf.layer or ""))
    print(f"bolt-sized circles total: {len(bolts)}")
    for fid, f in targets.items():
        x0, y0 = f["location"]
        ranked = sorted(bolts, key=lambda b: math.hypot(b[0]-x0, b[1]-y0))[:12]
        print(f"\n{fid} marker ({x0:.1f},{y0:.1f}):")
        for b in ranked:
            d = math.hypot(b[0]-x0, b[1]-y0)
            print(f"  d={d:.1f} mm  r={b[2]:.2f} at ({b[0]:.1f},{b[1]:.1f}) {b[3]}")

    inserts = []
    for e in msp.query("INSERT"):
        n = e.dxf.name or ""
        if n.startswith(("Bolt-", "Part-")) or any(s in n for s in ("116024","116167","115136","114890")):
            inserts.append((float(e.dxf.insert.x), float(e.dxf.insert.y), n, e.dxf.layer or ""))
    print(f"\ncandidate inserts: {len(inserts)}")
    for fid, f in targets.items():
        x0, y0 = f["location"]
        ranked = sorted(inserts, key=lambda b: math.hypot(b[0]-x0, b[1]-y0))[:10]
        print(f"\n{fid} nearest Bolt/Part inserts:")
        for b in ranked:
            d = math.hypot(b[0]-x0, b[1]-y0)
            print(f"  d={d:.1f} mm  {b[2]} at ({b[0]:.1f},{b[1]:.1f}) {b[3]}")

if __name__ == "__main__":
    main()
