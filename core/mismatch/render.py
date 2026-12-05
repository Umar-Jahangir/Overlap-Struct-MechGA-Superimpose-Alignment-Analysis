#!/usr/bin/env python3
"""core/mismatch/render.py — the ``QA|MISMATCH*`` markers.

PLAN_MISMATCH §4.  Every finding is drawn into the superimposed DXF as a
marker on a per-severity layer, so a reviewer opening the drawing in a CAD
viewer sees *where* the mismatches are without opening the report.

Layers
------
============================ ========= =========================================
layer                        ACI       meaning
============================ ========= =========================================
``QA|MISMATCH_CRITICAL``     1 (red)   a critical mismatch
``QA|MISMATCH_WARNING``      30 (orange) a warning
``QA|MISMATCH_INFO``         8 (grey)  an informational finding
``QA|MISMATCH_REF``          4 (cyan)  ghost outlines of the two items involved
============================ ========= =========================================

The drawing is **idempotent**: every entity on a ``QA|MISMATCH*`` layer is
deleted before the new ones are drawn, so re-running the stage never stacks
markers.

Units.  A finding's ``location`` and ``offset_mm`` are in **MECH world
drawing units** and **millimetres** respectively; the marker radius and the
arrow are specified in millimetres, so everything is converted through
``mm_per_unit`` before it reaches the DXF.
"""
from __future__ import annotations

import math
from pathlib import Path

__all__ = ["draw", "draw_into", "MISMATCH_CRITICAL", "MISMATCH_WARNING",
           "MISMATCH_INFO", "MISMATCH_REF", "XDATA_APPID"]

MISMATCH_CRITICAL = "QA|MISMATCH_CRITICAL"     # ACI 1
MISMATCH_WARNING = "QA|MISMATCH_WARNING"       # ACI 30
MISMATCH_INFO = "QA|MISMATCH_INFO"             # ACI 8
MISMATCH_REF = "QA|MISMATCH_REF"               # ACI 4

#: The XDATA application id the markers carry their id / uid / kind in.
XDATA_APPID = "OVERLAPQA"

_SEVERITY_LAYER = {
    "CRITICAL": MISMATCH_CRITICAL,
    "WARNING": MISMATCH_WARNING,
    "INFO": MISMATCH_INFO,
}

_MIN_RADIUS_MM = 50.0        # the "auto" floor
_RADIUS_REL = 0.03           # × the median grid spacing
_TEXT_REL = 0.18             # text height, × the marker radius (kept small so clustered MM labels stay readable)
_ARROWHEAD_DEG = 25.0
_MAX_ARROW_K = 1000
_CHAR_WIDTH_REL = 0.62       # ≈ width of one TEXT character, × height
_LABEL_PAD_REL = 0.35        # gap between label boxes, × height
_LEADER_MIN_REL = 1.25       # draw a leader once the label is this far from the marker (× r)


def _ensure_layer(doc, name: str, color: int):
    """The layer table entry ``name``, created with ``color`` if needed."""
    layer = doc.layers.get(name) if doc.layers.has_entry(name) else None
    if layer is None:
        layer = doc.layers.new(name)
    layer.dxf.color = int(color)
    if layer.dxf.hasattr("true_color"):
        del layer.dxf.true_color
    return layer


def _clear(doc) -> int:
    """Delete every entity on a ``QA|MISMATCH*`` layer.  Returns the count."""
    removed = 0
    for layout in [doc.modelspace()] + [b for b in doc.blocks
                                        if not b.name.startswith("*")]:
        for e in list(layout):
            try:
                if e.dxf.layer.startswith("QA|MISMATCH"):
                    layout.delete_entity(e)
                    removed += 1
            except Exception:
                continue
    return removed


def _radius_units(marker_radius_mm, median_spacing_units, mm_per_unit) -> float:
    """The marker radius, in drawing units."""
    if marker_radius_mm not in (None, "", "auto"):
        return float(marker_radius_mm) / max(mm_per_unit, 1e-9)
    floor = _MIN_RADIUS_MM / max(mm_per_unit, 1e-9)
    return max(floor, _RADIUS_REL * float(median_spacing_units or 0.0))


def _arrow_k(offset_len: float, r: float) -> int:
    """How far to stretch the offset arrow so it is visible."""
    if offset_len <= 0.0:
        return 1
    half = 0.5 * r
    if offset_len >= half:
        return 1
    return min(_MAX_ARROW_K, max(1, int(math.ceil(half / offset_len))))


def _arrow(msp, layer, x, y, ux, uy, length, r):
    """A shaft from (x, y) along (ux, uy) plus two arrowhead lines."""
    ex, ey = x + ux * length, y + uy * length
    msp.add_line((x, y), (ex, ey), dxfattribs={"layer": layer})
    ang = math.atan2(uy, ux)
    for sign in (1.0, -1.0):
        a = ang + sign * math.radians(_ARROWHEAD_DEG)
        hx, hy = ex - math.cos(a) * r * 0.5, ey - math.sin(a) * r * 0.5
        msp.add_line((ex, ey), (hx, hy), dxfattribs={"layer": layer})
    return 3


def _ghost(msp, layer, x, y, size_mm, mm_per_unit):
    """A ghost rectangle for one of the two items involved."""
    w = float((size_mm or {}).get("w", 0.0)) / max(mm_per_unit, 1e-9)
    h = float((size_mm or {}).get("h", 0.0)) / max(mm_per_unit, 1e-9)
    if w <= 0.0 or h <= 0.0:
        return
    hw, hh = w / 2.0, h / 2.0
    pts = [(x - hw, y - hh), (x + hw, y - hh), (x + hw, y + hh), (x - hw, y + hh)]
    for i in range(4):
        msp.add_line(pts[i], pts[(i + 1) % 4], dxfattribs={"layer": layer})


def _label_box(tx, ty, text: str, height: float):
    """Axis-aligned box for a left-baseline TEXT insert at ``(tx, ty)``."""
    pad = _LABEL_PAD_REL * height
    w = max(len(text), 1) * _CHAR_WIDTH_REL * height
    return (tx - pad, ty - pad, tx + w + pad, ty + height + pad)


def _boxes_overlap(a, b) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def _label_candidates(x, y, r, height, text: str, index: int):
    """Preferred TEXT inserts around marker ``(x, y)``, nearest first."""
    w = max(len(text), 1) * _CHAR_WIDTH_REL * height
    # Cardinal / corner slots around the marker (default was +r,+r).
    slots = [
        (x + r, y + r),
        (x + r, y - r - height),
        (x - r - w, y + r),
        (x - r - w, y - r - height),
        (x + r, y + 2.2 * r),
        (x + r, y - 2.2 * r - height),
        (x - r - w, y + 2.2 * r),
        (x - r - w, y - 2.2 * r - height),
        (x + 2.2 * r, y),
        (x - 2.2 * r - w, y),
    ]
    # Spiral extras so dense clusters (many findings at one pad) still fan out.
    # Seed by ``index`` so neighbours prefer different first rings.
    for k in range(36):
        ang = (index * 0.7 + k) * (math.pi / 5.0)
        ring = 1.6 + 0.55 * (k // 5)
        dist = r * ring + height * (0.4 + 0.35 * (k // 8))
        cx = x + dist * math.cos(ang)
        cy = y + dist * math.sin(ang) - 0.35 * height
        # Keep text mostly to the right of the leader tip when possible.
        slots.append((cx, cy))
        slots.append((cx - w, cy))
    return slots


def _place_labels(anchors, texts, r, height):
    """Greedy non-overlapping label inserts for each ``(x, y)`` anchor.

    Returns a list of ``(tx, ty)`` aligned with ``anchors`` / ``texts``.
    """
    placed_boxes: list[tuple[float, float, float, float]] = []
    positions: list[tuple[float, float]] = []
    for i, ((x, y), text) in enumerate(zip(anchors, texts)):
        chosen = None
        for tx, ty in _label_candidates(x, y, r, height, text, i):
            box = _label_box(tx, ty, text, height)
            if any(_boxes_overlap(box, prev) for prev in placed_boxes):
                continue
            chosen = (tx, ty)
            placed_boxes.append(box)
            break
        if chosen is None:
            # Last resort: stack above the default slot by index.
            tx = x + r
            ty = y + r + (i + 1) * (height * (1.0 + _LABEL_PAD_REL) * 1.15)
            chosen = (tx, ty)
            placed_boxes.append(_label_box(tx, ty, text, height))
        positions.append(chosen)
    return positions


def _finding_label(f, *, mm_per_unit: float, r: float) -> str:
    """The TEXT string drawn next to one finding marker."""
    fid = getattr(f, "id", "") or ""
    kind = getattr(f, "kind", "") or ""
    text = f"{fid} {kind}".strip()
    mag = getattr(f, "magnitude_mm", None)
    if mag is not None:
        text += f" {float(mag):.1f}mm"
    off = getattr(f, "offset_mm", None)
    if off:
        olen = math.hypot(float(off[0]), float(off[1])) / max(mm_per_unit, 1e-9)
        k = _arrow_k(olen, r)
        if k > 1:
            text += f" (x{k})"
    return text


def draw(doc, findings, *, mm_per_unit: float = 1.0,
         marker_radius_mm="auto", median_spacing_units=None,
         draw_info: bool = False, draw_refs: bool = True) -> dict:
    """Draw every finding into ``doc``.  Returns a small summary dict."""
    mm_per_unit = float(mm_per_unit) or 1.0
    _ensure_layer(doc, MISMATCH_CRITICAL, 1)
    _ensure_layer(doc, MISMATCH_WARNING, 30)
    _ensure_layer(doc, MISMATCH_INFO, 8)
    _ensure_layer(doc, MISMATCH_REF, 4)
    try:
        if not doc.appids.has_entry(XDATA_APPID):
            doc.appids.add(XDATA_APPID)
    except Exception:
        pass

    removed = _clear(doc)
    msp = doc.modelspace()
    r = _radius_units(marker_radius_mm, median_spacing_units, mm_per_unit)
    h = _TEXT_REL * r

    # Collect drawable findings first so labels can be deconflicted as a set.
    items = []
    for f in findings:
        sev = getattr(f, "severity", "INFO")
        if sev in ("INFO", "REVIEW") and not draw_info:
            continue
        loc = getattr(f, "location", None)
        if not loc or len(loc) < 2:
            continue
        items.append(f)

    anchors = [(float(f.location[0]), float(f.location[1])) for f in items]
    texts = [_finding_label(f, mm_per_unit=mm_per_unit, r=r) for f in items]
    label_xy = _place_labels(anchors, texts, r, h)

    drawn = 0
    for f, (x, y), text, (tx, ty) in zip(items, anchors, texts, label_xy):
        sev = getattr(f, "severity", "INFO")
        layer = _SEVERITY_LAYER.get(sev, MISMATCH_INFO)
        kind = getattr(f, "kind", "")
        fid = getattr(f, "id", "") or ""
        fuid = getattr(f, "uid", "") or ""

        # the marker itself
        circle = msp.add_circle((x, y), r, dxfattribs={"layer": layer})
        try:
            circle.set_xdata(XDATA_APPID, [(1000, fid), (1000, fuid),
                                           (1000, kind)])
        except Exception:
            pass

        # the offset arrow
        off = getattr(f, "offset_mm", None)
        if off:
            ox, oy = float(off[0]) / mm_per_unit, float(off[1]) / mm_per_unit
            olen = math.hypot(ox, oy)
            if olen > 0.0:
                ux, uy = ox / olen, oy / olen
                k = _arrow_k(olen, r)
                _arrow(msp, layer, x, y, ux, uy, olen * k, r)

        # leader when the label was pushed away from the default corner
        tip_x = tx + 0.15 * h
        tip_y = ty + 0.35 * h
        if math.hypot(tip_x - (x + r), tip_y - (y + r)) > _LEADER_MIN_REL * r:
            # Attach near the marker rim, toward the label.
            dx, dy = tip_x - x, tip_y - y
            dist = math.hypot(dx, dy) or 1.0
            ax = x + r * dx / dist
            ay = y + r * dy / dist
            msp.add_line((ax, ay), (tip_x, tip_y), dxfattribs={"layer": layer})

        msp.add_text(text, dxfattribs={"insert": (tx, ty),
                                       "height": h, "layer": layer})

        # a rotation arc (PATTERN_ROTATED)
        rot = getattr(f, "rotation_deg", None)
        if kind == "PATTERN_ROTATED" and rot:
            arc_r = r * 2.0
            start = 0.0
            end = float(rot) % 360.0
            if end < start:
                end += 360.0
            msp.add_arc((x, y), arc_r, start, end, dxfattribs={"layer": layer})

        # the cluster circle (SYSTEMATIC_OFFSET)
        if kind == "SYSTEMATIC_OFFSET":
            bbox = (getattr(f, "details", None) or {}).get("bbox")
            if bbox and len(bbox) == 4:
                x0, y0, x1, y1 = (float(v) for v in bbox)
                cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
                rad = math.hypot(x1 - x0, y1 - y0) / 2.0
                if rad > 0.0:
                    msp.add_circle((cx, cy), rad, dxfattribs={"layer": layer})

        # ghost outlines of the two items involved
        if draw_refs:
            ref = getattr(f, "mech_ref", None)
            if ref is not None:
                _ghost(msp, MISMATCH_REF, x, y,
                       getattr(ref, "size_mm", None) or {}, mm_per_unit)
            sref = getattr(f, "str_ref", None)
            if sref is not None:
                loc = getattr(f, "str_location", None)
                if loc:
                    _ghost(msp, MISMATCH_REF, float(loc[0]), float(loc[1]),
                           getattr(sref, "size_mm", None) or {}, mm_per_unit)

        drawn += 1

    return {"drawn": drawn, "removed": removed, "radius_units": r}


def draw_into(root: Path, result, *, policy=None) -> dict:
    """Draw ``result``'s findings into ``<root>/out/superimposed.dxf`` in place.

    The DXF is re-read and re-saved; the drawing itself is untouched apart
    from the added ``QA|MISMATCH*`` entities.
    """
    from core import dxfio

    dxf_path = Path(root) / "out" / "superimposed.dxf"
    if not dxf_path.exists():
        return {"drawn": 0, "removed": 0, "skipped": "no superimposed.dxf"}

    render_cfg = getattr(policy, "render", None) if policy is not None else None
    marker_radius = getattr(render_cfg, "marker_radius_mm", "auto") \
        if render_cfg is not None else "auto"
    draw_info = bool(getattr(render_cfg, "draw_info", False)) \
        if render_cfg is not None else False
    draw_refs = bool(getattr(render_cfg, "draw_refs", True)) \
        if render_cfg is not None else True

    median_spacing = None
    transform_path = Path(root) / "transform.json"
    if transform_path.exists():
        import json
        try:
            median_spacing = json.loads(transform_path.read_text()).get(
                "median_spacing")
        except Exception:
            median_spacing = None

    doc = dxfio.read_internal(str(dxf_path))
    summary = draw(doc, list(getattr(result, "findings", []) or []),
                   mm_per_unit=float(getattr(result, "mm_per_unit", 1.0) or 1.0),
                   marker_radius_mm=marker_radius,
                   median_spacing_units=median_spacing,
                   draw_info=draw_info, draw_refs=draw_refs)
    dxfio.save(doc, str(dxf_path))
    return summary
