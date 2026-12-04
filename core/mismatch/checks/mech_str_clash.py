#!/usr/bin/env python3
"""core/mismatch/checks/mech_str_clash.py — does the MECH equipment clash with the steel?

The old ``clash`` check only compared closed MECH outlines against STR
*columns*.  On a real pair (a Tekla STR export, a MECH GA made of anonymous
``A$C…`` blocks and loose lines) that compares nothing: the export has no
columns, and most equipment is not one closed polyline.  Turning beams on
instead reports every beam under every piece of equipment — in plan view a
conveyor *always* overlaps the steel that carries it.

This check works on the real geometry and says **what kind** of overlap it is:

``steel_in_opening``      CRITICAL  a member or plate inside a chute / hopper /
                                    opening / hoist footprint.  Nothing may
                                    pass through those, at any level.
``column_in_equipment``   CRITICAL  a column (or a column-like plate on a grid
                                    intersection) inside an equipment footprint.
``edge_overlap``          WARNING   the equipment's outline runs *inside* a
                                    member's width along its length: the item
                                    is sitting partly on top of, or into, the
                                    member — the signature of an item drawn in
                                    the wrong place.
``support_off_centre``    WARNING   a support pad of the item (a bearing
                                    block, a foot) lies across a member but is
                                    not centred on it — the item is
                                    misaligned even though nothing clashes.
``member_ends_inside``    WARNING   a member stops inside the equipment
                                    footprint.
``steel_in_footprint``    REVIEW    a column-sized square plate inside the
                                    item's outer envelope (a base plate — or a
                                    column the export drew as a plate).
``passes_under``          REVIEW    a member crosses the whole footprint — what
                                    a supporting beam does.  Only reported when
                                    ``report_supports`` is set.
(same element)            —         the MECH drawing's own copy of a beam lying
                                    on the STR beam is never a clash.

**MECH objects.**  Every modelspace INSERT is one object; loose lines on one
layer that touch are one object.  Only physical layers count (no centre /
hidden / phantom lines, dimensions, text or revision clouds), and light items
(handrails, sheeting) are skipped.  The area an object covers is the set of
enclosed faces of its linework (:mod:`core.mismatch.faces`), so an outline
drawn as lines with T-junctions still has an area.

**STR parts.**  The engine's own features, already mapped into the MECH
frame: members are bands with their real flange width, plates and columns
are rectangles.

Everything is plan view: there are no elevations in either drawing, so the
classification is about the *shape* of the overlap, and the REVIEW class is
there because a plan cannot tell "under" from "through".
"""

from __future__ import annotations

import math
import re
from collections import defaultdict

import numpy as np

from core.spatial import GridIndex

from .. import geom
from ..faces import faces as _faces
from ..model import EntityRef, Finding

__all__ = ["run", "mech_objects", "CLASSES"]

CLASSES = ("steel_in_opening", "column_in_equipment", "edge_overlap",
           "support_off_centre", "member_ends_inside", "steel_in_footprint",
           "passes_under")

_SKIP_TYPES = {"TEXT", "MTEXT", "DIMENSION", "HATCH", "ATTRIB", "ATTDEF", "POINT",
               "LEADER", "MULTILEADER", "SOLID", "WIPEOUT", "IMAGE", "TOLERANCE",
               "LARGE_RADIAL_DIMENSION", "ARC_DIMENSION", "RTEXT", "MESH",
               "3DSOLID", "REGION", "BODY", "SURFACE", "VIEWPORT"}

#: STR families that are physical steel, and what they are.
_MEMBER_FAMILIES = ("str_member",)
_PLATE_FAMILIES = ("str_plate",)
_COLUMN_FAMILIES = ("str_column", "str_circle_section")


# ─────────────────────────────────────────────────────────────────────────────
# MECH objects
# ─────────────────────────────────────────────────────────────────────────────

class MechObject:
    """One MECH item: its linework, the faces it encloses, what it is."""

    __slots__ = ("handle", "layer", "block", "category", "segs", "loops",
                 "faces", "bbox", "verts")

    def __init__(self, handle, layer, block, category, segs, loops):
        self.handle, self.layer, self.block = handle, layer, block
        self.category = category
        self.segs, self.loops = segs, loops
        self.faces: list = []
        self.bbox = None
        self.verts = None

    def ref(self) -> EntityRef:
        return EntityRef(source="MECH", handle=str(self.handle), block=self.block,
                         root_block=self.block, layer=self.layer,
                         family="mech_object", feature="polygon")


def _closed(e) -> bool:
    t = e.dxftype()
    try:
        if t == "CIRCLE":
            return True
        if t == "LWPOLYLINE":
            return bool(e.closed)
        if t == "POLYLINE":
            return bool(e.is_closed)
        if t == "ELLIPSE":
            return abs((e.dxf.end_param - e.dxf.start_param) - 2 * math.pi) < 1e-6
        if t == "SPLINE":
            return bool(e.closed)
    except Exception:
        return False
    return False


def _layer(e, parent):
    try:
        lay = e.dxf.get("layer", "0") if e.dxf.is_supported("layer") else "0"
    except Exception:
        lay = "0"
    return parent if (lay == "0" and parent) else lay


def _walk(e, parent, exclude, flat, segs, loops, lens, depth=0):
    """Flatten one entity (recursing into blocks) into segments and closed loops."""
    from ezdxf import path as ezpath

    t = e.dxftype()
    lay = _layer(e, parent)
    if t == "INSERT":
        if depth > 12:
            return
        try:
            for v in e.virtual_entities():
                _walk(v, lay, exclude, flat, segs, loops, lens, depth + 1)
        except Exception:
            pass
        return
    if t in _SKIP_TYPES or exclude.search(lay):
        return
    try:
        p = ezpath.make_path(e)
        pts = [(float(v.x), float(v.y)) for v in p.flattening(flat)]
    except Exception:
        return
    if len(pts) < 2:
        return
    if _closed(e) and len(pts) >= 3:
        loops.append(np.asarray(pts, dtype=float))
        lens[lay] += sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        return
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        if d > 1e-9:
            segs.append((a, b))
            lens[lay] += d


def mech_objects(doc, cfg, *, unit_mm: float = 1.0) -> list[MechObject]:
    """Every physical MECH object of ``doc``, with the faces it encloses."""
    exclude = re.compile(cfg.exclude_layers, re.IGNORECASE)
    opening = re.compile(cfg.opening_layers, re.IGNORECASE)
    skip = re.compile(cfg.skip_layers, re.IGNORECASE)
    flat = max(1.0 / unit_mm, 1e-9) * 5.0           # 5 mm chord error
    snap = max(1.0 / unit_mm, 1e-9) * 1.0           # 1 mm
    join = max(1.0 / unit_mm, 1e-9) * 2.0           # 2 mm: loose lines that touch
    min_area = float(cfg.min_object_area_mm2) / (unit_mm * unit_mm)

    def category(top_layer, lens):
        total = sum(lens.values()) or 1.0
        open_len = sum(v for k, v in lens.items() if opening.search(k))
        if opening.search(top_layer) or open_len / total >= 0.5:
            return "opening"
        if skip.search(top_layer):
            return "skip"
        return "equipment"

    objs: list[MechObject] = []
    loose: dict[str, list] = defaultdict(list)
    for e in doc.modelspace():
        t = e.dxftype()
        lay = _layer(e, None)
        if exclude.search(lay) and not (t == "INSERT" and lay == "0"):
            continue
        segs, loops, lens = [], [], defaultdict(float)
        _walk(e, lay if t == "INSERT" else None, exclude, flat, segs, loops, lens)
        if not segs and not loops:
            continue
        if t == "INSERT":
            cat = category(lay, lens)
            if cat != "skip":
                objs.append(MechObject(e.dxf.handle, lay, str(e.dxf.name), cat,
                                       segs, loops))
        else:
            loose[lay].append((e.dxf.handle, segs, loops, lens))

    # loose primitives on one layer that touch are one object
    for lay, items in loose.items():
        parent = list(range(len(items)))

        def find(i):
            while parent[i] != i:
                parent[i] = parent[parent[i]]
                i = parent[i]
            return i

        ends = defaultdict(list)
        for i, (_h, segs, loops, _l) in enumerate(items):
            pts = [p for s in segs for p in s] + [tuple(lp[0]) for lp in loops]
            for p in pts:
                ends[(round(p[0] / join), round(p[1] / join))].append(i)
        for lst in ends.values():
            for j in lst[1:]:
                parent[find(j)] = find(lst[0])
        groups = defaultdict(list)
        for i in range(len(items)):
            groups[find(i)].append(i)
        for g in groups.values():
            lens = defaultdict(float)
            for i in g:
                for k, v in items[i][3].items():
                    lens[k] += v
            cat = category(lay, lens)
            if cat == "skip":
                continue
            objs.append(MechObject(items[g[0]][0], lay, "", cat,
                                   [s for i in g for s in items[i][1]],
                                   [lp for i in g for lp in items[i][2]]))

    out = []
    for o in objs:
        segs = list(o.segs)
        for lp in o.loops:
            segs += [(tuple(lp[i]), tuple(lp[(i + 1) % len(lp)])) for i in range(len(lp))]
        try:
            o.faces = _faces(segs, snap=snap, min_area=min_area)
        except Exception:
            o.faces = []
        if not o.faces:
            continue
        v = np.vstack(o.faces)
        o.verts = v
        o.bbox = (float(v[:, 0].min()), float(v[:, 1].min()),
                  float(v[:, 0].max()), float(v[:, 1].max()))
        out.append(o)
    return out


# ─────────────────────────────────────────────────────────────────────────────
# STR parts
# ─────────────────────────────────────────────────────────────────────────────

class StrPart:
    __slots__ = ("feature", "family", "kind", "poly", "a", "b", "width", "bbox")

    def __init__(self, feature, family, kind, poly, a=None, b=None, width=0.0):
        self.feature, self.family, self.kind = feature, family, kind
        self.poly = np.asarray(poly, dtype=float)
        self.a, self.b, self.width = a, b, float(width)
        p = self.poly
        self.bbox = (float(p[:, 0].min()), float(p[:, 1].min()),
                     float(p[:, 0].max()), float(p[:, 1].max()))


def _band_poly(a, b, hw):
    ax, ay = a
    bx, by = b
    L = math.hypot(bx - ax, by - ay) or 1.0
    nx, ny = -(by - ay) / L * hw, (bx - ax) / L * hw
    return [(ax + nx, ay + ny), (bx + nx, by + ny), (bx - nx, by - ny), (ax - nx, ay - ny)]


def _str_parts(env, unit_mm: float) -> list[StrPart]:
    parts: list[StrPart] = []
    pts = getattr(getattr(env, "fit", None), "points", None)
    grid = (np.asarray(pts, dtype=float).reshape(-1, 2) if pts is not None
            else np.zeros((0, 2)))

    def on_grid(cx, cy, size):
        if not len(grid):
            return False
        d = np.hypot(grid[:, 0] - cx, grid[:, 1] - cy).min()
        return d <= size / 2.0 + 150.0 / unit_mm

    seen = set()
    for fam in _MEMBER_FAMILIES + _PLATE_FAMILIES + _COLUMN_FAMILIES:
        for f in env.str_by_family.get(fam, ()):
            if id(f) in seen:
                continue
            seen.add(id(f))
            try:
                if f.kind == "band":
                    if f.hw <= 0:
                        continue
                    parts.append(StrPart(f, fam, "member", _band_poly(f.a, f.b, f.hw),
                                         tuple(f.a), tuple(f.b), 2.0 * f.hw))
                elif f.kind == "rect":
                    kind = "column" if fam in _COLUMN_FAMILIES else "plate"
                    w_mm, h_mm = f.w * unit_mm, f.h * unit_mm
                    if (kind == "plate" and 150.0 <= min(w_mm, h_mm)
                            and max(w_mm, h_mm) <= 1200.0
                            and max(w_mm, h_mm) / max(min(w_mm, h_mm), 1e-9) <= 1.5
                            and on_grid(f.cx, f.cy, max(f.w, f.h))):
                        kind = "column"                  # a column / base plate on the grid
                    parts.append(StrPart(f, fam, kind, f.corners()))
                elif f.kind == "circle" and f.r:
                    ang = np.linspace(0, 2 * math.pi, 17)[:-1]
                    parts.append(StrPart(f, fam, "column" if fam in _COLUMN_FAMILIES
                                         else "plate",
                                         np.c_[f.cx + f.r * np.cos(ang),
                                               f.cy + f.r * np.sin(ang)]))
                elif f.kind == "polygon":
                    ring = geom.as_points(f.points)
                    if len(ring) >= 3:
                        parts.append(StrPart(f, fam, "plate", geom.convex_hull(ring)))
            except Exception:
                continue
    return parts


# ─────────────────────────────────────────────────────────────────────────────
# the measurement
# ─────────────────────────────────────────────────────────────────────────────

def _area(P) -> float:
    x, y = P[:, 0], P[:, 1]
    return 0.5 * float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def _inside(pt, obj, margin) -> bool:
    """Point inside a face of ``obj`` and at least ``margin`` from its boundary."""
    for f in obj.faces:
        if geom.point_in_polygon(pt, f):
            n = len(f)
            d = min(geom.point_segment_distance(pt, f[i], f[(i + 1) % n])
                    for i in range(n))
            if d >= margin:
                return True
    return False


def _measure(obj: MechObject, part: StrPart):
    """The overlap pieces, their area, and their extent along/across a member."""
    pieces = []
    bx = part.bbox
    for f in obj.faces:
        fb = (f[:, 0].min(), f[:, 1].min(), f[:, 0].max(), f[:, 1].max())
        if fb[2] < bx[0] or fb[0] > bx[2] or fb[3] < bx[1] or fb[1] > bx[3]:
            continue
        clip = geom.convex_clip(f, part.poly)
        if clip is not None and len(clip) >= 3 and abs(_area(np.asarray(clip))) > 0:
            pieces.append(np.asarray(clip, dtype=float))
    area = sum(abs(_area(p)) for p in pieces)
    return pieces, area


def _axes(part: StrPart):
    ax, ay = part.a
    bx, by = part.b
    L = math.hypot(bx - ax, by - ay) or 1.0
    u = np.array([(bx - ax) / L, (by - ay) / L])
    return np.array([ax, ay]), u, np.array([-u[1], u[0]]), L


# ─────────────────────────────────────────────────────────────────────────────
# the check
# ─────────────────────────────────────────────────────────────────────────────

def run(env) -> list[Finding]:
    cfg = getattr(env.policy, "mech_str_clash", None)
    if cfg is None or not cfg.enabled or getattr(env, "mech_doc", None) is None:
        return []
    mm = float(env.mm or 1.0)
    tol_u = float(cfg.tolerance_mm) / mm

    objs = mech_objects(env.mech_doc, cfg, unit_mm=mm)
    parts = _str_parts(env, mm)
    env.total_pairs += 1
    if objs and parts:
        env.covered_pairs += 1
    if hasattr(env, "track"):
        env.track("mech_str_clash", len(objs), 0)
    notes = {"mech_objects": len(objs), "str_parts": len(parts),
             "by_category": {}, "by_class": {c: 0 for c in CLASSES},
             "same_element": 0, "supports_not_reported": 0}
    for o in objs:
        notes["by_category"][o.category] = notes["by_category"].get(o.category, 0) + 1
    try:
        env.rule_notes = {**(getattr(env, "rule_notes", None) or {}),
                          "mech_str_clash": notes}
    except Exception:
        pass
    if not objs or not parts:
        return []

    index = GridIndex(np.asarray([p.bbox for p in parts], dtype=float))
    findings: list[Finding] = []
    for obj in sorted(objs, key=lambda o: (o.bbox[0], o.bbox[1], str(o.handle))):
        hits = sorted(int(j) for j in index.query_bbox(obj.bbox))
        measured = []
        for j in hits:
            pieces, area = _measure(obj, parts[j])
            if area > tol_u * tol_u:
                measured.append((parts[j], pieces, area))
        if obj.category == "equipment" and _is_structure_copy(obj, measured, mm):
            # the MECH drawing's own outline of a beam (it lies on the STR
            # beam it depicts): a reference, never a clash
            notes["structure_copies"] = notes.get("structure_copies", 0) + 1
            continue
        flagged = set()

        def emit(cls, severity, magnitude, extra, part, loc, area):
            notes["by_class"][cls] = notes["by_class"].get(cls, 0) + 1
            flagged.add(id(part))
            details = {"classification": cls, "mech_layer": obj.layer,
                       "mech_category": obj.category, "mech_object": str(obj.handle),
                       "str_kind": part.kind, "str_family": part.family,
                       "overlap_area_mm2": round(area * mm * mm, 1), **extra}
            try:
                from .offset import _grid_bay
                details["grid_bay"] = _grid_bay(env, loc[0], loc[1])
            except Exception:
                details["grid_bay"] = None
            findings.append(Finding(
                kind="CLASH", severity=severity, origin="mismatch",
                mech_ref=obj.ref(), str_ref=part.feature.entity_ref(part.family),
                location=loc, magnitude_mm=float(magnitude),
                tolerance_mm=float(cfg.tolerance_mm), details=details,
                message=_message(cls, obj, part, magnitude, extra)))

        for part, pieces, area in measured:
            got = _classify(obj, part, pieces, area, tol_u, mm, cfg, notes)
            if got is None:
                continue
            cls, severity, magnitude, extra = got
            pts = np.vstack(pieces)
            emit(cls, severity, magnitude, extra, part,
                 (float(pts[:, 0].mean()), float(pts[:, 1].mean())), area)

        # Columns run through every level, so one anywhere inside the item's
        # outer envelope is a clash even where the item is drawn as open
        # outline (no enclosed face to overlap).  A square plate there is
        # reported for review: it may be a base plate, or a column the
        # export drew as a plate.
        if obj.category == "equipment":
            hull = _envelope(obj)
            if hull is not None:
                hb = (float(hull[:, 0].min()), float(hull[:, 1].min()),
                      float(hull[:, 0].max()), float(hull[:, 1].max()))
                for j in sorted(int(k) for k in index.query_bbox(hb)):
                    part = parts[j]
                    if id(part) in flagged or not _column_like(part, mm):
                        continue
                    c = ((part.bbox[0] + part.bbox[2]) / 2.0,
                         (part.bbox[1] + part.bbox[3]) / 2.0)
                    if not geom.point_in_polygon(c, hull):
                        continue
                    size = max(part.bbox[2] - part.bbox[0], part.bbox[3] - part.bbox[1])
                    extra = {"steel": part.kind, "envelope": True,
                             "steel_size_mm": round(size * mm, 1)}
                    if part.kind == "column":
                        emit("column_in_equipment", "CRITICAL", size * mm, extra,
                             part, c, abs(_area(part.poly)))
                    else:
                        emit("steel_in_footprint", "REVIEW", size * mm, extra,
                             part, c, abs(_area(part.poly)))
    if hasattr(env, "coverage"):
        c = env.coverage.get("mech_str_clash")
        if c is not None:
            hit = len({f.details["mech_object"] for f in findings})
            c["matched"] = hit
            c["unmatched"] = c["items"] - hit
    return findings


def _envelope(obj):
    """The convex hull of all of an item's linework (its outer envelope)."""
    pts = [obj.verts]
    if obj.segs:
        pts.append(np.asarray([p for sg in obj.segs for p in sg], dtype=float))
    pts += [np.asarray(lp, dtype=float) for lp in obj.loops]
    allp = np.vstack(pts)
    if len(allp) < 3:
        return None
    try:
        hull = geom.convex_hull(allp)
    except Exception:
        return None
    return hull if len(hull) >= 3 else None


def _column_like(part, mm) -> bool:
    """A column, or a square plate the size of one (150 mm or more a side)."""
    if part.kind == "column":
        return True
    if part.kind != "plate":
        return False
    w = part.bbox[2] - part.bbox[0]
    h = part.bbox[3] - part.bbox[1]
    return (min(w, h) * mm >= 150.0
            and max(w, h) / max(min(w, h), 1e-9) <= 1.5)


def _principal_extents(pts):
    """Length and width of a point cloud along its principal axes."""
    c = pts - pts.mean(axis=0)
    if len(c) < 3:
        return 0.0, 0.0
    _w, v = np.linalg.eigh(c.T @ c)
    a = c @ v[:, 1]
    b = c @ v[:, 0]
    return float(a.max() - a.min()), float(b.max() - b.min())


def _is_structure_copy(obj, measured, mm) -> bool:
    """Is this MECH "object" really a piece of steel drawn in the MECH GA?

    MECH GAs re-draw the main steel on the equipment layer so the equipment
    can be placed against it — sometimes steel the STR drawing does not even
    model (a walkway in the next bay).  Such an outline is one long, narrow
    rectangle (a beam in plan), or a narrow outline that the STR members it
    depicts mostly cover.  It is a reference, never a clash.
    """
    length, width = _principal_extents(obj.verts)
    if width <= 0 or width * mm > 400.0:
        return False                                 # wider than any beam flange
    total = sum(abs(_area(f)) for f in obj.faces) or 1.0
    if (len(obj.faces) == 1 and length >= 4.0 * width
            and total >= 0.9 * length * width):
        return True                                  # a single beam-shaped rectangle
    steel = sum(area for _part, _p, area in measured)
    return steel / total >= 0.5                      # narrow, and mostly steel


def _worst_pad(obj, part, o, u, n, L, tol_u):
    """The support pad of ``obj`` on ``part`` furthest off the centreline.

    A pad is one enclosed region no longer than 4 member widths along the
    member and no wider than 3.5 widths across it, lying within the member's
    length and overlapping its width.  Returns ``(offset, pad_width)`` in
    drawing units (offset signed across the member), or ``None``.
    """
    w = part.width
    worst = None
    for f in obj.faces:
        q = f - o
        s, t = q @ u, q @ n
        s0, s1, t0, t1 = float(s.min()), float(s.max()), float(t.min()), float(t.max())
        if s1 - s0 > 4.0 * w or t1 - t0 > 3.5 * w or t1 - t0 < 0.5 * w:
            continue
        if s1 < 0 or s0 > L:
            continue                                   # beyond the member's ends
        overlap = min(t1, w / 2) - max(t0, -w / 2)
        if overlap < 0.25 * w:
            continue                                   # not bearing on it
        off = (t0 + t1) / 2.0
        if worst is None or abs(off) > abs(worst[0]):
            worst = (off, t1 - t0)
    return worst


def _classify(obj, part, pieces, area, tol_u, mm, cfg, notes):
    """``(class, severity, magnitude_mm, extra)`` or ``None`` (not a clash)."""
    if part.kind in ("plate", "column"):
        if obj.category == "opening":
            return ("steel_in_opening", "CRITICAL", math.sqrt(area) * mm,
                    {"steel": part.kind})
        if part.kind == "column":
            return ("column_in_equipment", "CRITICAL", math.sqrt(area) * mm,
                    {"steel": "column"})
        return None                                      # base plates, gussets: normal

    # a member
    o, u, n, L = _axes(part)
    pts = np.vstack(pieces) - o
    s = pts @ u
    t = pts @ n
    along = float(s.max() - s.min())                     # length of member covered
    across = float(t.max() - t.min())                    # width of member covered
    if along <= tol_u or across <= tol_u:
        return None                                      # a touch, not an overlap
    extra = {"overlap_length_mm": round(along * mm, 1),
             "overlap_width_mm": round(across * mm, 1),
             "member_width_mm": round(part.width * mm, 1)}

    if obj.category == "opening":
        return ("steel_in_opening", "CRITICAL", along * mm, extra)

    # the MECH drawing's own copy of this member: a thin object lying on it
    ov = obj.verts - o
    obj_across = float((ov @ n).max() - (ov @ n).min())
    obj_along = float((ov @ u).max() - (ov @ u).min())
    if (obj_across <= 1.5 * part.width + 2 * tol_u
            and across >= 0.6 * part.width and along >= 0.5 * obj_along):
        notes["same_element"] += 1
        return None

    ends_in = [_inside(p, obj, tol_u) for p in (part.a, part.b)]
    full_width = across >= part.width - tol_u

    # Support pads: a small region of the item (a bearing block, a foot)
    # lying across the member is how the item bears on it, and it is placed
    # centred on the member.  On a correct drawing the pads sit within a
    # fraction of a millimetre of the centreline; an item moved by 20 mm, or
    # turned by a few degrees, moves every pad off it.  That is a
    # misalignment even where nothing clashes.
    pad = _worst_pad(obj, part, o, u, n, L, tol_u)
    if pad is not None and abs(pad[0]) * mm > float(cfg.support_centre_mm):
        off, pad_w = pad
        extra["pad_offset_mm"] = round(off * mm, 1)
        extra["pad_width_mm"] = round(pad_w * mm, 1)
        # Centre still over the member: it bears on it, off-centre — a
        # misalignment.  Centre beyond the member's edge: the pad overhangs
        # it — often just neighbouring geometry, so a human decides.
        bearing = abs(off) < part.width / 2.0
        if not bearing:
            # Centre beyond the member's edge: neighbouring geometry, not a bearing issue
            return None
        extra["pad_bearing"] = bearing
        return ("support_off_centre", "WARNING", abs(off) * mm, extra)

    if getattr(cfg, "check_member_ends", False) and full_width and any(ends_in):
        # how far the member runs into the equipment from where it stops
        return ("member_ends_inside", "WARNING", along * mm, extra)
    # Each enclosed region is judged on its own: a bearing block that spans
    # the beam (a support) must not hide the drum next to it lying along
    # the beam.  A region that covers only part of the member's width over
    # a long run means the item's outline runs *inside* the member — it
    # sits partly on top of / into it.
    min_run = max(4.0 * part.width, 100.0 / mm)
    worst = None
    for piece in pieces:
        q = piece - o
        ps, pt = q @ u, q @ n
        p_along = float(ps.max() - ps.min())
        p_across = float(pt.max() - pt.min())
        if tol_u < p_across < part.width - tol_u and p_along >= min_run:
            if worst is None or p_across * p_along > worst[0] * worst[1]:
                worst = (p_across, p_along)
    if worst is not None:
        extra["penetration_mm"] = round(worst[0] * mm, 1)
        extra["overlap_length_mm"] = round(worst[1] * mm, 1)
        return ("edge_overlap", "WARNING", worst[0] * mm, extra)
    if not full_width:
        return None
    # the member crosses the whole footprint: what a supporting beam does
    if cfg.report_supports:
        return ("passes_under", "REVIEW", along * mm, extra)
    notes["supports_not_reported"] += 1
    return None


def _message(cls, obj, part, magnitude, extra) -> str:
    what = f"{obj.layer} object {obj.handle}" + (f" ({obj.block})" if obj.block else "")
    steel = {"member": "STR member", "plate": "STR plate", "column": "STR column"}[part.kind]
    if cls == "steel_in_opening":
        if part.kind == "member":
            return (f"{steel} runs {magnitude:.0f} mm through the {obj.layer.lower()} "
                    f"opening {obj.handle} — nothing may pass through it")
        return f"{steel} lies inside the {obj.layer.lower()} opening {obj.handle}"
    if cls == "column_in_equipment":
        return f"{steel} stands inside {what}"
    if cls == "steel_in_footprint":
        return (f"a {extra.get('steel_size_mm', 0):.0f} mm square STR plate lies inside "
                f"the outline of {what} — base plate, or a column in the way?")
    if cls == "edge_overlap":
        return (f"{what} overlaps {steel} by {extra.get('penetration_mm', 0):.0f} mm "
                f"of its {extra.get('member_width_mm', 0):.0f} mm width along "
                f"{extra.get('overlap_length_mm', 0):.0f} mm")
    if cls == "support_off_centre":
        if not extra.get("pad_bearing", True):
            return (f"{what}: a {extra.get('pad_width_mm', 0):.0f} mm pad overhangs the "
                    f"edge of {steel} ({magnitude:.0f} mm off its centreline, member "
                    f"{extra.get('member_width_mm', 0):.0f} mm) — check the support")
        return (f"{what} bears on {steel} {magnitude:.0f} mm off its centreline "
                f"(support pad {extra.get('pad_width_mm', 0):.0f} mm wide on a "
                f"{extra.get('member_width_mm', 0):.0f} mm member) — misaligned")
    if cls == "member_ends_inside":
        return f"{steel} stops {magnitude:.0f} mm inside {what}"
    return f"{steel} passes under {what} for {magnitude:.0f} mm (check it is a support)"
