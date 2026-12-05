#!/usr/bin/env python3
"""Inspect findings and nearby geometry for the green-circled regions."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import ezdxf
from ezdxf import recover

ROOT = Path(r"E:\VIT\CSE(IOT, CS & BT)\Third year\Sem5\VIT-GrpProject\EDI\New folder\EDI_sem5")
JOB = ROOT / "jobs" / "495e4e8215b9"
FINDINGS = JOB / "out" / "findings.json"
DXF = Path(r"C:\Users\Umar\Downloads\superimposed.dxf")


def main() -> None:
    data = json.loads(FINDINGS.read_text(encoding="utf-8"))
    print("status:", data.get("status"))
    print("summary:", json.dumps(data.get("summary"), indent=2))
    print("reason:", data.get("reason"))
    print("coverage:", json.dumps(data.get("coverage"), indent=2))
    print("family_coverage keys with eligible>0:")
    for name, c in (data.get("family_coverage") or {}).items():
        if (c.get("extracted") or 0) > 0:
            print(f"  {name}: extracted={c.get('extracted')} eligible={c.get('eligible')} matched={c.get('matched')}")

    findings = data.get("findings") or []
    print("kinds:", Counter(f["kind"] for f in findings))

    boltish = [
        f for f in findings
        if f.get("kind") in {
            "BOLT_OFF_PLATE", "BOLT_HOLE_OFFSET", "PATTERN_OFFSET",
            "PATTERN_MISFIT", "PATTERN_ROTATED", "MISSING_HOLE",
        }
    ]
    print(f"\nbolt-related findings: {len(boltish)}")
    for f in boltish:
        loc = f.get("location") or [None, None]
        mag = f.get("magnitude_mm")
        msg = (f.get("message") or "")[:140]
        print(
            f"{f.get('id')} {f.get('kind')} {f.get('severity')} "
            f"xy=({loc[0]:.1f},{loc[1]:.1f}) mag={mag} | {msg}"
        )

    print("\n--- open DXF ---")
    try:
        doc, auditor = recover.readfile(str(DXF))
    except Exception:
        doc = ezdxf.readfile(str(DXF))
        auditor = None
    msp = doc.modelspace()

    # Collect QA mismatch markers and nearby CIRCLEs / INSERTs
    qa = []
    for e in msp:
        layer = (e.dxf.layer or "").upper()
        if not layer.startswith("QA|MISMATCH"):
            continue
        et = e.dxftype()
        if et == "CIRCLE":
            qa.append(("circle", layer, float(e.dxf.center.x), float(e.dxf.center.y), float(e.dxf.radius)))
        elif et == "TEXT":
            qa.append(("text", layer, float(e.dxf.insert.x), float(e.dxf.insert.y), e.dxf.text))
        elif et == "MTEXT":
            qa.append(("mtext", layer, float(e.dxf.insert.x), float(e.dxf.insert.y), e.text))

    print(f"QA markers: {len(qa)}")
    texts = [q for q in qa if q[0] in ("text", "mtext")]
    for t in texts[:40]:
        print(" ", t[1], f"({t[2]:.1f},{t[3]:.1f})", t[4][:80] if isinstance(t[4], str) else t[4])

    # Look for MM-0021 specifically
    print("\nMM-0021 finding:")
    for f in findings:
        if f.get("id") == "MM-0021":
            print(json.dumps({k: f.get(k) for k in (
                "id", "kind", "severity", "location", "magnitude_mm",
                "tolerance_mm", "message", "mech_ref", "str_ref", "details"
            )}, indent=2, default=str))


if __name__ == "__main__":
    main()
