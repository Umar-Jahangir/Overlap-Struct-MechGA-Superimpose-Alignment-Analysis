#!/usr/bin/env python3
"""tools/defect_bench.py — plant known misalignments and see what the clash check finds.

Every defect is applied to a *copy* of a MECH or STR drawing (the originals
are never touched), the MECH⇄STR clash check is run on the copy, and the
result is compared with the clean pair.  A defect counts as **detected**
when a finding that was not there before — or whose size changed — involves
the object or part that was moved.

    python3 tools/defect_bench.py MECH.dxf STR.dxf --prefix TP104- \\
        --axes A B C D 1 2 3 [--defects defects.json] [--out DIR] [--save]

``--save`` writes every defected drawing to ``DIR`` so it can be run through
the app (or opened in CAD).  The built-in defect list targets the TP-104
drawings; pass ``--defects`` with your own list for another pair:

    [{"name": "...", "doc": "mech"|"str", "op": "move"|"rotate"|"move_layer"|"copy",
      "handle": "1ADB5E" | "layer": "Chute", "dx": 300, "dy": 0, "deg": 3,
      "expect": true}]

``expect: false`` marks a defect a plan-view clash check *cannot* see (the
moved item touches no steel either before or after) — it is in the list so
the report says so honestly instead of quietly leaving it out.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

#: The TP-104 defects (handles of the converted drawings).
TP104_DEFECTS = [
    {"name": "RTR pulley moved +300 mm X (the reference defect)", "doc": "mech",
     "op": "move", "handle": "1ADB5E", "dx": 300, "dy": 0, "expect": True},
    {"name": "RTR pulley moved -250 mm Y", "doc": "mech",
     "op": "move", "handle": "1ADB5E", "dx": 0, "dy": -250, "expect": True},
    {"name": "RTR pulley rotated 3 degrees", "doc": "mech",
     "op": "rotate", "handle": "1ADB5E", "deg": 3, "expect": True},
    {"name": "RTR pulley moved only 20 mm X (small)", "doc": "mech",
     "op": "move", "handle": "1ADB5E", "dx": 20, "dy": 0, "expect": True},
    {"name": "Conveyor drive moved +200 mm X", "doc": "mech",
     "op": "move", "handle": "2A8B20", "dx": 200, "dy": 0, "expect": True},
    {"name": "Chute moved +400 mm Y", "doc": "mech",
     "op": "move_layer", "layer": "Chute", "dx": 0, "dy": 400, "expect": True},
    {"name": "Motor (bought-out) moved 1.5 m into the building", "doc": "mech",
     "op": "move", "handle": "22FFAC", "dx": -1500, "dy": -300, "expect": True},
    {"name": "Motor moved 300 mm where there is no steel", "doc": "mech",
     "op": "move", "handle": "13A0FD", "dx": 300, "dy": 0, "expect": False},
    {"name": "STR beam 12FE moved -150 mm X (under the pulley drum)", "doc": "str",
     "op": "move", "handle": "12FE", "dx": -150, "dy": 0, "expect": True},
    {"name": "STR beam 124F moved -400 mm X (into the pulley)", "doc": "str",
     "op": "move", "handle": "124F", "dx": -400, "dy": 0, "expect": True},
    {"name": "STR bracing member copied into the chute", "doc": "str",
     "op": "copy", "handle": "8D9", "dx": 0, "dy": 600, "expect": True},
    {"name": "STR column copied onto the conveyor drive", "doc": "str",
     "op": "copy_to", "handle": "B8E", "to": "mech:2A8B20", "expect": True},
]


# ─────────────────────────────────────────────────────────────────────────────
# applying a defect
# ─────────────────────────────────────────────────────────────────────────────

def _centre(entity):
    from ezdxf import bbox
    box = bbox.extents([entity], fast=True)
    c = box.center
    return float(c.x), float(c.y)


def apply(defect: dict, mech, strd) -> str:
    """Apply one defect in place; return the handle of the changed item."""
    from ezdxf.math import Matrix44

    doc = mech if defect["doc"] == "mech" else strd
    op = defect["op"]
    dx, dy = float(defect.get("dx", 0.0)), float(defect.get("dy", 0.0))
    if op == "move":
        e = doc.entitydb[defect["handle"]]
        e.translate(dx, dy, 0)
        return defect["handle"]
    if op == "rotate":
        e = doc.entitydb[defect["handle"]]
        cx, cy = _centre(e)
        m = (Matrix44.translate(-cx, -cy, 0)
             @ Matrix44.z_rotate(math.radians(float(defect["deg"])))
             @ Matrix44.translate(cx, cy, 0))
        e.transform(m)
        return defect["handle"]
    if op == "move_layer":
        moved = [e for e in doc.modelspace() if e.dxf.get("layer") == defect["layer"]]
        for e in moved:
            e.translate(dx, dy, 0)
        return sorted(e.dxf.handle for e in moved)[0] if moved else ""
    if op in ("copy", "copy_to"):
        src = doc.entitydb[defect["handle"]]
        new = src.copy()
        doc.modelspace().add_entity(new)
        if op == "copy_to":
            other_doc, h = defect["to"].split(":")
            target = (mech if other_doc == "mech" else strd).entitydb[h]
            tx, ty = _centre(target)
            sx, sy = _centre(src)
            dx, dy = tx - sx + defect.get("shift_x", 0.0), ty - sy
            if other_doc != defect["doc"]:
                # the target is in the other drawing's frame
                dx -= defect.get("_frame_dx", 0.0)
                dy -= defect.get("_frame_dy", 0.0)
        new.translate(dx, dy, 0)
        return new.dxf.handle
    raise ValueError(f"unknown op {op!r}")


# ─────────────────────────────────────────────────────────────────────────────
# running the check
# ─────────────────────────────────────────────────────────────────────────────

def _policy():
    from core.mismatch.policy import CLASH_ONLY_OVERRIDES
    return dict(CLASH_ONLY_OVERRIDES)


def _key(f):
    return (f.mech_ref.handle if f.mech_ref else "", f.str_ref.handle if f.str_ref else "",
            f.details.get("classification", f.kind))


def run_check(mech, strd, transform):
    from core.mismatch import detect
    return detect(mech, strd, transform, policy=_policy(), fit_ctx=transform,
                  mech_unit="mm", str_unit="mm")


def solve_from_docs(mech, strd, prefix, axes):
    """The STR → MECH grid fit of two documents, as a transform.json dict."""
    import numpy as np

    from core import fit as _fit
    from core import grid as _grid

    mg = _grid.detect_grid(mech, prefix, list(axes))
    sg = _grid.detect_grid(strd, prefix, list(axes))
    mi, si = _grid.intersections(mg), _grid.intersections(sg)
    keys = sorted(set(mi) & set(si))
    if len(keys) < 2:
        raise SystemExit(f"fewer than two shared grid intersections for {prefix!r}")
    sol = _fit.solve(_fit.FitInputs(
        labels=[f"{a}-{b}" for a, b in keys],
        src=np.array([[si[k].x, si[k].y] for k in keys], dtype=float),
        dst=np.array([[mi[k].x, mi[k].y] for k in keys], dtype=float),
        spacing=_fit.median_spacing(mg), extent=float(mg.extent) or 0.0,
        str_units=4, mech_units=4, str_unit_name="mm", mech_unit_name="mm"),
        options=_fit.FitOptions(force=True))
    return {k: v for k, v in sol.items() if k != "affine"}


def bench(mech_path, str_path, prefix, axes, defects, out_dir=None, save=False):
    from core.dxfio import read_internal

    base_mech, base_str = read_internal(str(mech_path)), read_internal(str(str_path))
    transform = solve_from_docs(base_mech, base_str, prefix, axes)
    tx, ty = float(transform["tx"]), float(transform["ty"])
    base = run_check(base_mech, base_str, transform)
    base_by_key = {_key(f): f for f in base.findings}
    print(f"baseline: {len(base.findings)} findings ({base.status})")

    rows = []
    for d in defects:
        d = dict(d, _frame_dx=tx, _frame_dy=ty)
        mech, strd = read_internal(str(mech_path)), read_internal(str(str_path))
        t0 = time.time()
        handle = apply(d, mech, strd)
        if save and out_dir:
            out_dir.mkdir(parents=True, exist_ok=True)
            slug = "".join(c if c.isalnum() else "_" for c in d["name"])[:50]
            (mech if d["doc"] == "mech" else strd).saveas(
                str(out_dir / f"{d['doc'].upper()}_{slug}.dxf"))
        res = run_check(mech, strd, transform)
        new = []
        for f in res.findings:
            k = _key(f)
            old = base_by_key.get(k)
            if old is None or abs((old.magnitude_mm or 0) - (f.magnitude_mm or 0)) > 5.0:
                new.append(f)
        gone = [base_by_key[k] for k in base_by_key.keys() - {_key(f) for f in res.findings}]
        side = "mech_ref" if d["doc"] == "mech" else "str_ref"
        hits = [f for f in new + gone
                if getattr(f, side) is not None and getattr(f, side).handle == handle]
        detected = bool(hits)
        rows.append({"name": d["name"], "expect": d.get("expect", True),
                     "detected": detected, "new": len(new), "gone": len(gone),
                     "evidence": [f"{f.severity} {f.details.get('classification')}: {f.message}"
                                  for f in hits[:3]],
                     "seconds": round(time.time() - t0, 1)})
        mark = "DETECTED" if detected else "missed  "
        print(f"  {mark} {'(expected)' if d.get('expect', True) else '(not expected)'} "
              f"{d['name']}  [+{len(new)} / -{len(gone)}]")
        for line in rows[-1]["evidence"]:
            print(f"           {line}")
    exp = [r for r in rows if r["expect"]]
    print(f"\n{sum(r['detected'] for r in exp)} of {len(exp)} detectable defects detected; "
          f"{sum(r['detected'] for r in rows if not r['expect'])} of "
          f"{len(rows) - len(exp)} undetectable ones flagged")
    return rows


#: Several defects planted in the *same* pair at once (names from TP104_DEFECTS).
TP104_SCENARIOS = [
    {"name": "MECH only: 4 items moved",
     "defects": ["RTR pulley moved only 20 mm X (small)", "Conveyor drive moved +200 mm X",
                 "Chute moved +400 mm Y", "Motor (bought-out) moved 1.5 m into the building"]},
    {"name": "STR only: beam moved, member added, column added",
     "defects": ["STR beam 12FE moved -150 mm X (under the pulley drum)",
                 "STR bracing member copied into the chute",
                 "STR column copied onto the conveyor drive"]},
    {"name": "Both drawings: 6 defects",
     "defects": ["RTR pulley rotated 3 degrees", "Chute moved +400 mm Y",
                 "Motor (bought-out) moved 1.5 m into the building",
                 "STR beam 124F moved -400 mm X (into the pulley)",
                 "STR bracing member copied into the chute",
                 "STR column copied onto the conveyor drive"]},
    {"name": "Interacting: pulley AND the beam under it both moved",
     "defects": ["RTR pulley moved +300 mm X (the reference defect)",
                 "STR beam 12FE moved -150 mm X (under the pulley drum)",
                 "Conveyor drive moved +200 mm X"]},
    {"name": "Everything at once (7 detectable + 1 undetectable)",
     "defects": ["RTR pulley moved -250 mm Y", "Conveyor drive moved +200 mm X",
                 "Chute moved +400 mm Y", "Motor (bought-out) moved 1.5 m into the building",
                 "Motor moved 300 mm where there is no steel",
                 "STR beam 124F moved -400 mm X (into the pulley)",
                 "STR bracing member copied into the chute",
                 "STR column copied onto the conveyor drive"]},
]


def bench_combined(mech_path, str_path, prefix, axes, defects, scenarios,
                   out_dir=None, save=False):
    """Plant every defect of a scenario in one pair; attribute what is found.

    Each finding that is new (or changed size) is attributed to every planted
    defect whose moved item it involves.  A defect is *detected* when at
    least one finding is attributed to it.  A new finding attributed to no
    defect is *unexplained* — noise the combination created.
    """
    from core.dxfio import read_internal

    by_name = {d["name"]: d for d in defects}
    base_mech, base_str = read_internal(str(mech_path)), read_internal(str(str_path))
    transform = solve_from_docs(base_mech, base_str, prefix, axes)
    tx, ty = float(transform["tx"]), float(transform["ty"])
    base = run_check(base_mech, base_str, transform)
    base_by_key = {_key(f): f for f in base.findings}
    print(f"baseline: {len(base.findings)} findings ({base.status})")

    out = []
    for sc in scenarios:
        mech, strd = read_internal(str(mech_path)), read_internal(str(str_path))
        planted = []
        for name in sc["defects"]:
            d = dict(by_name[name], _frame_dx=tx, _frame_dy=ty)
            planted.append((d, apply(d, mech, strd)))
        if save and out_dir:
            sub = out_dir / "".join(c if c.isalnum() else "_" for c in sc["name"])[:60]
            sub.mkdir(parents=True, exist_ok=True)
            mech.saveas(str(sub / "MECH.dxf"))
            strd.saveas(str(sub / "STR.dxf"))
            (sub / "defects.txt").write_text("\n".join(sc["defects"]) + "\n")
        res = run_check(mech, strd, transform)
        new = [f for f in res.findings
               if _key(f) not in base_by_key
               or abs((base_by_key[_key(f)].magnitude_mm or 0) - (f.magnitude_mm or 0)) > 5.0]
        gone = [base_by_key[k] for k in base_by_key.keys() - {_key(f) for f in res.findings}]
        explained = set()
        rows = []
        for d, handle in planted:
            side = "mech_ref" if d["doc"] == "mech" else "str_ref"
            hits = [f for f in new + gone
                    if getattr(f, side) is not None and getattr(f, side).handle == handle]
            explained |= {id(f) for f in hits}
            rows.append({"name": d["name"], "expect": d.get("expect", True),
                         "detected": bool(hits),
                         "evidence": [f"{f.severity} {f.details.get('classification')}: "
                                      f"{f.message}" for f in hits[:2]]})
        unexplained = [f for f in new if id(f) not in explained]
        exp = [r for r in rows if r["expect"]]
        ok = sum(r["detected"] for r in exp)
        print(f"\n== {sc['name']}: {ok}/{len(exp)} detected, "
              f"{len(new)} new/changed findings, {len(unexplained)} unexplained, "
              f"status {res.status} ({res.summary()['by_severity']})")
        for r in rows:
            mark = "DETECTED" if r["detected"] else "missed  "
            note = "" if r["expect"] else "  (not expected: no steel involved)"
            print(f"   {mark} {r['name']}{note}")
            for line in r["evidence"]:
                print(f"              {line}")
        for f in unexplained:
            print(f"   UNEXPLAINED {f.severity} {f.details.get('classification')}: {f.message}")
        out.append({"scenario": sc["name"], "rows": rows,
                    "unexplained": [f.message for f in unexplained],
                    "status": res.status, "by_severity": res.summary()["by_severity"]})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("mech")
    ap.add_argument("str")
    ap.add_argument("--prefix", default="TP104-")
    ap.add_argument("--axes", nargs="+", default=["A", "B", "C", "D", "1", "2", "3"])
    ap.add_argument("--defects", help="JSON list of defects (default: the TP-104 set)")
    ap.add_argument("--out", default="defect_bench_out")
    ap.add_argument("--save", action="store_true", help="write every defected drawing")
    ap.add_argument("--json", help="write the results here")
    ap.add_argument("--combined", action="store_true",
                    help="plant several defects in one pair (the scenarios) instead of one at a time")
    a = ap.parse_args(argv)
    defects = json.loads(Path(a.defects).read_text()) if a.defects else TP104_DEFECTS
    if a.combined:
        rows = bench_combined(Path(a.mech), Path(a.str), a.prefix, a.axes, defects,
                              TP104_SCENARIOS, out_dir=Path(a.out), save=a.save)
    else:
        rows = bench(Path(a.mech), Path(a.str), a.prefix, a.axes, defects,
                     out_dir=Path(a.out), save=a.save)
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
