#!/usr/bin/env python3
"""Generate labelled synthetic MECH/STR GA DXF pairs for detector training.

The output is CAD-native geometry, not raster screenshots. Each sample has:
  MECH.dxf, STR.dxf, annotation.json

All dimensions are millimetres and the pair is authored in a common coordinate
frame. Defects are planted only after the clean geometry is built, so the
annotation records the exact planted change. The generator is deterministic
for a given seed.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path

import ezdxf


def rect_points(cx, cy, w, h, angle=0.0):
    a = math.radians(angle)
    c, s = math.cos(a), math.sin(a)
    pts = []
    for x, y in [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]:
        pts.append((cx + x*c - y*s, cy + x*s + y*c))
    return pts


def add_rect(space, cx, cy, w, h, layer, angle=0.0, *, block=False):
    pts = rect_points(cx, cy, w, h, angle)
    space.add_lwpolyline(pts, close=True, dxfattribs={"layer": layer})
    return pts


def add_grid(doc, xs, ys, prefix=""):
    msp = doc.modelspace()
    for i, x in enumerate(xs):
        msp.add_line((x, ys[0]-700), (x, ys[-1]+700),
                     dxfattribs={"layer": "GRID"})
        msp.add_text(f"{prefix}{chr(65+i)}", dxfattribs={
            "layer": "GRID-TEXT", "height": 100}).set_placement((x, ys[-1]+800))
    for j, y in enumerate(ys):
        msp.add_line((xs[0]-700, y), (xs[-1]+700, y),
                     dxfattribs={"layer": "GRID"})
        msp.add_text(f"{j+1}", dxfattribs={
            "layer": "GRID-TEXT", "height": 100}).set_placement((xs[0]-900, y))


def new_doc():
    d = ezdxf.new("R2018")
    d.header["$INSUNITS"] = 4  # millimetres
    d.header["$MEASUREMENT"] = 1
    for name, color in [
        ("GRID", 8), ("GRID-TEXT", 8), ("BEAM", 5), ("COLUMN", 1),
        ("PLATE", 3), ("HOLE", 2), ("BOLT", 4), ("MAIN OBJECT", 6),
        ("Chute", 30), ("SADDLE", 2), ("CENTERLINE", 8), ("FOUNDATION", 9),
        ("HANDRAIL", 7), ("DIMENSIONS", 7),
    ]:
        if name not in d.layers:
            d.layers.new(name, dxfattribs={"color": color})
    return d


def equipment_block(doc, name, cx, cy, length, width, angle, support_points):
    blk = doc.blocks.new(name)
    add_rect(blk, 0, 0, length, width, "0", angle=0)
    # Pads are separate nested inserts so their identity survives CAD export.
    for px, py in support_points:
        pad = doc.blocks.new(f"SADDLE_PAD_{name}_{int(px)}_{int(py)}")
        add_rect(pad, 0, 0, 220, 180, "0")
        blk.add_blockref(pad.name, (px, py), dxfattribs={"layer": "0"})
    return blk


def add_bolt_pattern(space, cx, cy, count, radius, bolt_r, layer, phase=0.0):
    for i in range(count):
        a = math.radians(phase + i * 360.0 / count)
        x, y = cx + radius * math.cos(a), cy + radius * math.sin(a)
        space.add_circle((x, y), bolt_r, dxfattribs={"layer": layer})


def build_pair(out: Path, sample_id: int, rng: random.Random):
    out.mkdir(parents=True, exist_ok=True)
    mech, struct = new_doc(), new_doc()
    msp, ssp = mech.modelspace(), struct.modelspace()

    bay_count = rng.randint(2, 5)
    bay = rng.choice([4500, 5000, 5500, 6000, 6500])
    ys = [0, rng.choice([4000, 4500, 5000])]
    xs = [i * bay for i in range(bay_count + 1)]
    add_grid(mech, xs, ys)
    add_grid(struct, xs, ys)

    # Main structural framing: beam bands, columns, and selected connection plates.
    beam_width = rng.choice([150, 180, 200, 230, 250, 300])
    for x in xs:
        add_rect(ssp, x, (ys[0]+ys[1])/2, beam_width,
                 ys[1]-ys[0], "BEAM")
        add_rect(ssp, x, ys[0], 350, 350, "COLUMN")
        add_rect(ssp, x, ys[1], 350, 350, "COLUMN")
    for y in ys:
        for x0, x1 in zip(xs[:-1], xs[1:]):
            add_rect(ssp, (x0+x1)/2, y, x1-x0, beam_width, "BEAM")

    # A supported equipment train in a randomly selected bay.
    bay_i = rng.randrange(bay_count)
    ex = (xs[bay_i] + xs[bay_i+1]) / 2
    ey = (ys[0] + ys[1]) / 2
    eq_len = rng.choice([1800, 2200, 2600, 3000, 3400])
    eq_wid = rng.choice([350, 400, 450, 500, 600])
    angle = 0.0
    supports = [(-bay/2, -eq_len*0.40), (-bay/2, eq_len*0.40),
                (bay/2, -eq_len*0.40), (bay/2, eq_len*0.40)]
    eq = equipment_block(mech, f"EQ_{sample_id:04d}", ex, ey,
                         eq_len, eq_wid, angle, supports)
    msp.add_blockref(eq.name, (ex, ey), dxfattribs={"layer": "MAIN OBJECT"})

    # Chute opening and its corresponding clear structural bay.
    ox = xs[min(bay_i+1, len(xs)-1)] - bay*0.22
    oy = ys[1] + rng.choice([1400, 1600, 1800])
    opening_size = rng.choice([700, 800, 900, 1000])
    add_rect(msp, ox, oy, opening_size, opening_size, "Chute")
    # Foundations/plinths give the pair realistic secondary geometry.
    add_rect(ssp, ex, ey, eq_len+500, eq_wid+500, "FOUNDATION")

    # Bolt patterns on a baseplate; pattern count and pitch vary per sample.
    bolt_count = rng.choice([4, 6, 8])
    bolt_radius = rng.choice([110, 140, 175, 210])
    add_bolt_pattern(msp, ex, ey, bolt_count, bolt_radius, 14, "BOLT")
    add_bolt_pattern(ssp, ex, ey, bolt_count, bolt_radius, 16, "HOLE")

    # A small connection plate / hole pair, independent of the equipment.
    plate_x, plate_y = xs[bay_i] + bay*0.18, ys[0] + 500
    add_rect(ssp, plate_x, plate_y, 500, 400, "PLATE")
    add_rect(msp, plate_x, plate_y, 500, 400, "MECH_PLATE")
    add_bolt_pattern(ssp, plate_x, plate_y, 4, 130, 12, "HOLE")
    add_bolt_pattern(msp, plate_x, plate_y, 4, 130, 12, "BOLT")

    defect_types = [
        "clean", "equipment_shift", "equipment_rotation", "beam_shift",
        "opening_fouling", "column_clash", "bolt_pattern_offset",
        "support_pad_offset", "missing_beam", "plate_offset",
    ]
    defect = defect_types[(sample_id-1) % len(defect_types)]
    severity = {
        "clean": "NONE", "equipment_shift": "WARNING",
        "equipment_rotation": "WARNING", "beam_shift": "WARNING",
        "opening_fouling": "CRITICAL", "column_clash": "CRITICAL",
        "bolt_pattern_offset": "WARNING", "support_pad_offset": "WARNING",
        "missing_beam": "CRITICAL", "plate_offset": "WARNING",
    }[defect]
    expected_kind = {
        "clean": "NONE", "equipment_shift": "SUPPORT_ALIGNMENT",
        "equipment_rotation": "SUPPORT_ALIGNMENT", "beam_shift": "SUPPORT_ALIGNMENT",
        "opening_fouling": "STEEL_IN_OPENING", "column_clash": "COLUMN_IN_EQUIPMENT",
        "bolt_pattern_offset": "BOLT_PATTERN_OFFSET",
        "support_pad_offset": "SUPPORT_ALIGNMENT",
        "missing_beam": "MISSING_STRUCTURAL_SUPPORT", "plate_offset": "PLATE_POSITION",
    }[defect]
    planted = {"type": defect, "expected": defect != "clean",
               "severity": severity, "expected_finding_kind": expected_kind,
               "target_entity_handles": [], "coordinate_units": "mm"}
    # Rebuild changes are explicit and recorded exactly.
    if defect == "equipment_shift":
        dx, dy = rng.choice([(40, 0), (-60, 0), (0, 75), (100, -40)])
        # move the INSERT only; supports and equipment move together.
        ins = next(e for e in msp if e.dxftype() == "INSERT" and e.dxf.name == eq.name)
        ins.dxf.insert = (ex+dx, ey+dy, 0)
        for bolt in msp:
            if bolt.dxftype() == "CIRCLE" and bolt.dxf.layer == "BOLT":
                if math.hypot(bolt.dxf.center.x-ex, bolt.dxf.center.y-ey) < bolt_radius*1.5:
                    bolt.dxf.center = (bolt.dxf.center.x+dx, bolt.dxf.center.y+dy,
                                       bolt.dxf.center.z)
        planted.update(dx_mm=dx, dy_mm=dy, target="equipment INSERT",
                       target_entity_handles=[ins.dxf.handle])
    elif defect == "equipment_rotation":
        # rotate the equipment INSERT around its insertion point.
        ins = next(e for e in msp if e.dxftype() == "INSERT" and e.dxf.name == eq.name)
        rot = rng.choice([2.0, 3.0, -4.0])
        ins.dxf.rotation = rot
        a = math.radians(rot)
        for bolt in msp:
            if bolt.dxftype() == "CIRCLE" and bolt.dxf.layer == "BOLT":
                bx, by = bolt.dxf.center.x-ex, bolt.dxf.center.y-ey
                if math.hypot(bx, by) < bolt_radius*1.5:
                    bolt.dxf.center = (ex+bx*math.cos(a)-by*math.sin(a),
                                       ey+bx*math.sin(a)+by*math.cos(a),
                                       bolt.dxf.center.z)
        planted.update(rotation_deg=rot, target="equipment INSERT",
                       target_entity_handles=[ins.dxf.handle])
    elif defect == "beam_shift":
        # Move one bay's vertical beam away from its gridline.
        target = xs[bay_i]
        candidates = [e for e in ssp if e.dxftype() == "LWPOLYLINE"
                      and e.dxf.layer == "BEAM"]
        # choose a vertical beam nearest the selected gridline
        vertical = [q for q in candidates
                    if (max(v[0] for v in q.get_points("xy")) -
                        min(v[0] for v in q.get_points("xy"))) <
                       (max(v[1] for v in q.get_points("xy")) -
                        min(v[1] for v in q.get_points("xy")))]
        e = min(vertical, key=lambda q: abs(
            sum(v[0] for v in q.get_points("xy"))/4-target))
        dx = rng.choice([80, 120, -150])
        e.translate(dx, 0, 0)
        planted.update(dx_mm=dx, target="structural beam", bay=bay_i,
                       target_entity_handles=[e.dxf.handle])
    elif defect == "opening_fouling":
        # A structural beam is planted through the chute opening.
        _opening_beam = add_rect(ssp, ox, oy, beam_width, opening_size+500, "BEAM", angle=0)
        _target = next(e for e in reversed(list(ssp))
                       if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "BEAM")
        planted.update(target="beam through Chute opening", opening_center=[ox, oy],
                       opening_size_mm=opening_size,
                       target_entity_handles=[_target.dxf.handle])
    elif defect == "column_clash":
        add_rect(ssp, ex, ey, 300, 300, "COLUMN")
        _target = next(e for e in reversed(list(ssp))
                       if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "COLUMN")
        planted.update(target="column inside equipment footprint", center=[ex, ey],
                       target_entity_handles=[_target.dxf.handle])
    elif defect == "bolt_pattern_offset":
        dx, dy = rng.choice([(18, 0), (35, 0), (0, -28), (45, 25)])
        # Shift the whole MECH bolt group; preserve pattern geometry.
        _targets = []
        for e in list(msp):
            if e.dxftype() == "CIRCLE" and e.dxf.layer == "BOLT":
                if math.hypot(e.dxf.center.x-ex, e.dxf.center.y-ey) < bolt_radius*1.5:
                    _targets.append(e.dxf.handle)
                    e.dxf.center = (e.dxf.center.x+dx, e.dxf.center.y+dy, e.dxf.center.z)
        planted.update(dx_mm=dx, dy_mm=dy, target="MECH bolt pattern",
                       target_entity_handles=_targets)
    elif defect == "support_pad_offset":
        # Move one support pad block reference within the equipment block.
        pad_refs = [e for e in eq if e.dxftype() == "INSERT"]
        if pad_refs:
            pad_refs[0].dxf.insert = (pad_refs[0].dxf.insert.x+55,
                                      pad_refs[0].dxf.insert.y, 0)
            _target_handles = [pad_refs[0].dxf.handle]
        else:
            _target_handles = []
        planted.update(dx_mm=55, target="one support pad",
                       target_entity_handles=_target_handles)
    elif defect == "missing_beam":
        target = xs[bay_i]
        candidates = [e for e in ssp if e.dxftype() == "LWPOLYLINE"
                      and e.dxf.layer == "BEAM"]
        vertical = [q for q in candidates
                    if (max(v[0] for v in q.get_points("xy")) -
                        min(v[0] for v in q.get_points("xy"))) <
                       (max(v[1] for v in q.get_points("xy")) -
                        min(v[1] for v in q.get_points("xy")))]
        e = min(vertical, key=lambda q: abs(
            sum(v[0] for v in q.get_points("xy"))/4-target))
        _target_handle = e.dxf.handle
        ssp.delete_entity(e)
        planted.update(target="removed structural beam", bay=bay_i,
                       target_entity_handles=[_target_handle])
    elif defect == "plate_offset":
        dx, dy = 65, -40
        _targets = []
        for e in list(ssp):
            if e.dxftype() == "LWPOLYLINE" and e.dxf.layer == "PLATE":
                e.translate(dx, dy, 0)
                _targets.append(e.dxf.handle)
            elif e.dxftype() == "CIRCLE" and e.dxf.layer == "HOLE":
                if math.hypot(e.dxf.center.x-plate_x, e.dxf.center.y-plate_y) < 250:
                    e.dxf.center = (e.dxf.center.x+dx, e.dxf.center.y+dy,
                                    e.dxf.center.z)
                    _targets.append(e.dxf.handle)
        planted.update(dx_mm=dx, dy_mm=dy, target="structural connection plate",
                       target_entity_handles=_targets)

    mech_path, str_path = out/"MECH.dxf", out/"STR.dxf"
    mech.saveas(mech_path)
    struct.saveas(str_path)
    annotation = {
        "sample_id": f"GA-{sample_id:04d}",
        "split": "train",
        "pair_status": "clean" if defect == "clean" else "defect_planted",
        "defect": planted,
        "drawing": {
            "bay_count": bay_count, "bay_spacing_mm": bay,
            "grid_x_mm": xs, "grid_y_mm": ys,
            "beam_width_mm": beam_width, "equipment_length_mm": eq_len,
            "equipment_width_mm": eq_wid, "equipment_rotation_deg": angle,
            "opening_size_mm": opening_size, "bolt_count": bolt_count,
            "bolt_pitch_radius_mm": bolt_radius,
        },
        "files": {"mechanical": "MECH.dxf", "structural": "STR.dxf"},
        "notes": "Synthetic vector GA for algorithm development; not a construction drawing."
    }
    (out/"annotation.json").write_text(json.dumps(annotation, indent=2)+"\n")
    return annotation


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="training_data/ga_pairs")
    ap.add_argument("--pairs", type=int, default=100)
    ap.add_argument("--seed", type=int, default=1042026)
    args = ap.parse_args()
    root = Path(args.out)
    root.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    items = []
    for i in range(1, args.pairs+1):
        items.append(build_pair(root/f"GA-{i:04d}", i, rng))
    # Stratify by defect family so every split contains each class.
    groups = {}
    for item in items:
        groups.setdefault(item["defect"]["type"], []).append(item)
    for group in groups.values():
        n = len(group)
        n_train = max(1, int(round(n * 0.6)))
        n_val = max(1, int(round(n * 0.2))) if n >= 3 else 0
        for j, item in enumerate(group):
            item["split"] = ("train" if j < n_train else
                             "validation" if j < n_train+n_val else "test")
            ann = root/item["sample_id"]/"annotation.json"
            ann.write_text(json.dumps(item, indent=2)+"\n")
    rows = []
    for item in items:
        rows.append({
            "sample_id": item["sample_id"], "split": item["split"],
            "status": item["pair_status"], "defect_type": item["defect"]["type"],
            "severity": item["defect"]["severity"],
            "expected_finding_kind": item["defect"]["expected_finding_kind"],
            "mech_file": f'{item["sample_id"]}/MECH.dxf',
            "str_file": f'{item["sample_id"]}/STR.dxf',
            "annotation_file": f'{item["sample_id"]}/annotation.json',
        })
    with (root/"manifest.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    summary = {
        "pairs": len(rows), "seed": args.seed,
        "splits": {k: sum(r["split"] == k for r in rows)
                   for k in ("train", "validation", "test")},
        "defects": {d: sum(r["defect_type"] == d for r in rows)
                    for d in sorted({r["defect_type"] for r in rows})},
        "units": "mm", "format": "DXF R2018",
        "warning": "Synthetic examples are for development and pretraining; validate on real labelled GA drawings."
    }
    (root/"dataset_summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
