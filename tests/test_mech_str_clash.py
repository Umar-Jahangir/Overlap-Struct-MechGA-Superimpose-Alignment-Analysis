#!/usr/bin/env python3
"""tests/test_mech_str_clash.py — the MECH⇄STR clash check on drawings with a known answer.

The scene, in millimetres:

* two STR beams (layer ``BEAM``, 130 mm wide, 3 m long) on x = 0 and x = 1000;
* a MECH pulley (one INSERT on ``MAIN OBJECT``): a 400 mm drum between the
  beams and four 200 mm bearing pads centred on them — how a pulley is
  carried;
* a chute (loose lines on ``Chute``) at x = 2500 with a beam through it;
* optional extras per test: a column, the MECH drawing's own copy of a
  beam, a handrail, a centre line.

Every geometric defect the check is meant to catch is planted by moving the
pulley or a beam by a known amount.
"""
from __future__ import annotations

import sys
from pathlib import Path

import ezdxf
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from core.mismatch import detect                                   # noqa: E402
from core.mismatch.faces import faces                              # noqa: E402
from core.mismatch.policy import (CLASH_ONLY_OVERRIDES, MechStrClash,  # noqa: E402
                                  MismatchPolicy, DEFAULT_POLICY, is_clash_only)
from core.mismatch.checks.mech_str_clash import mech_objects       # noqa: E402


def _doc():
    doc = ezdxf.new("R2018")
    doc.header["$INSUNITS"] = 4
    return doc


def _rect(space, cx, cy, w, h, layer):
    x0, y0 = cx - w / 2, cy - h / 2
    space.add_lwpolyline([(x0, y0), (x0 + w, y0), (x0 + w, y0 + h), (x0, y0 + h)],
                         close=True, dxfattribs={"layer": layer})


def _lines_square(space, cx, cy, s, layer):
    h = s / 2
    pts = [(cx - h, cy - h), (cx + h, cy - h), (cx + h, cy + h), (cx - h, cy + h)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        space.add_line(a, b, dxfattribs={"layer": layer})


def _str_doc(beam_dx=0.0, column=None, chute_beam=True):
    doc = _doc()
    msp = doc.modelspace()
    for x in (0.0, 1000.0):
        _rect(msp, x + (beam_dx if x == 1000.0 else 0.0), 0, 130, 3000, "BEAM")
    if chute_beam:
        _rect(msp, 2500, 0, 130, 3000, "BEAM")
    if column is not None:
        _rect(msp, column[0], column[1], 300, 300, "COLUMN")
    return doc


def _mech_doc(dx=0.0, dy=0.0, *, chute=True, beam_copy=False, handrail=False,
              centre_line=False):
    doc = _doc()
    blk = doc.blocks.new("PULLEY")
    _rect(blk, 500, 0, 400, 2000, "0")                       # the drum
    for x in (0, 1000):
        for y in (-1000, 1000):
            _rect(blk, x, y, 200, 200, "0")                  # bearing pads on the beams
    msp = doc.modelspace()
    msp.add_blockref("PULLEY", (dx, dy), dxfattribs={"layer": "MAIN OBJECT"})
    if chute:
        _lines_square(msp, 2500, 0, 800, "Chute")
    if beam_copy:
        _rect(msp, 0, 0, 130, 3000, "MAIN OBJECT")            # the MECH GA's own beam
    if handrail:
        _rect(msp, 500, 1400, 1600, 50, "handrail")
    if centre_line:
        msp.add_line((-500, 0), (3000, 0), dxfattribs={"layer": "CEN"})
    return doc


def _run(mech, strd, policy=None):
    return detect(mech, strd, None, policy=policy or CLASH_ONLY_OVERRIDES,
                  mech_unit="mm", str_unit="mm")


def _classes(result):
    return sorted((f.details["classification"], f.severity) for f in result.findings)


# ── faces ───────────────────────────────────────────────────────────────────

def test_faces_of_a_box_with_a_t_junction_and_a_dangling_line():
    segs = [((0, 0), (10, 0)), ((10, 0), (10, 10)), ((10, 10), (0, 10)),
            ((0, 10), (0, 0)), ((5, 0), (5, 10)), ((5, 5), (8, 5)), ((10, 5), (15, 5))]
    got = faces(segs)
    assert len(got) == 2
    import numpy as np

    def area(p):
        x, y = p[:, 0], p[:, 1]
        return 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
    assert sorted(round(area(f), 6) for f in got) == [50.0, 50.0]


def test_open_linework_has_no_faces():
    assert faces([((0, 0), (10, 0)), ((10, 0), (10, 10))]) == []


# ── the MECH objects ────────────────────────────────────────────────────────

def test_loose_lines_that_touch_are_one_object_and_light_items_are_skipped():
    doc = _mech_doc(handrail=True, centre_line=True)
    objs = mech_objects(doc, MechStrClash(enabled=True))
    cats = sorted((o.layer, o.category) for o in objs)
    assert cats == [("Chute", "opening"), ("MAIN OBJECT", "equipment")]


# ── the scene, correct and defective ────────────────────────────────────────

def test_the_correct_scene_has_only_the_chute_clash():
    """Pads centred on the beams, drum clear of them: a support, not a clash."""
    res = _run(_mech_doc(), _str_doc())
    assert _classes(res) == [("steel_in_opening", "CRITICAL")]
    assert res.status == "discrepancies_found", res.reason


def test_a_clean_scene_passes():
    res = _run(_mech_doc(chute=False), _str_doc(chute_beam=False))
    assert res.findings == []
    assert res.status == "passed", res.reason


@pytest.mark.parametrize("dx", [20.0, -35.0])
def test_a_small_shift_moves_the_pads_off_the_beam_centreline(dx):
    res = _run(_mech_doc(dx=dx, chute=False), _str_doc(chute_beam=False))
    offs = [f for f in res.findings if f.details["classification"] == "support_off_centre"]
    assert offs, _classes(res)
    assert all(f.severity == "WARNING" for f in offs)
    assert max(f.magnitude_mm for f in offs) == pytest.approx(abs(dx), abs=0.5)


def test_a_beam_moved_under_the_pads_is_found_from_the_str_side():
    res = _run(_mech_doc(chute=False), _str_doc(beam_dx=25.0, chute_beam=False))
    offs = [f for f in res.findings if f.details["classification"] == "support_off_centre"]
    assert offs and offs[0].magnitude_mm == pytest.approx(25.0, abs=0.5)


def test_a_large_shift_puts_the_drum_on_the_beam():
    """300 mm: the drum's edge runs 65 mm into the right-hand beam along 2 m."""
    res = _run(_mech_doc(dx=300.0, chute=False), _str_doc(chute_beam=False))
    edge = [f for f in res.findings if f.details["classification"] == "edge_overlap"]
    assert edge, _classes(res)
    assert edge[0].details["penetration_mm"] == pytest.approx(65.0, abs=1.0)
    assert edge[0].details["overlap_length_mm"] == pytest.approx(2000.0, abs=1.0)


def test_steel_through_a_chute_is_critical_and_says_how_much():
    res = _run(_mech_doc(), _str_doc())
    f = [f for f in res.findings if f.details["classification"] == "steel_in_opening"][0]
    assert f.severity == "CRITICAL"
    assert f.magnitude_mm == pytest.approx(800.0, abs=1.0)        # the chute is 800 mm
    assert f.details["mech_layer"] == "Chute"


def test_a_column_inside_the_equipment_is_critical():
    res = _run(_mech_doc(chute=False), _str_doc(column=(500, 0), chute_beam=False))
    assert ("column_in_equipment", "CRITICAL") in _classes(res)


def test_the_mech_drawings_own_beam_is_never_a_clash():
    res = _run(_mech_doc(chute=False, beam_copy=True), _str_doc(chute_beam=False))
    assert res.findings == []


def test_handrails_and_centre_lines_are_never_clashes():
    res = _run(_mech_doc(chute=False, handrail=True, centre_line=True),
               _str_doc(chute_beam=False))
    assert res.findings == []


def test_the_check_is_off_unless_asked_for():
    res = detect(_mech_doc(), _str_doc(), None, policy=None,
                 mech_unit="mm", str_unit="mm")
    assert not [f for f in res.findings if f.details.get("classification")]


# ── the policy ──────────────────────────────────────────────────────────────

def test_clash_only_overrides_parse_and_round_trip():
    pol = MismatchPolicy.from_dict({**DEFAULT_POLICY.to_dict(), **CLASH_ONLY_OVERRIDES})
    assert pol.mech_str_clash.enabled
    assert not any(pol.checks.to_dict().values())
    assert pol.offset_rules == ()
    assert MismatchPolicy.from_dict(pol.to_dict()) == pol


def test_a_bad_regex_is_a_policy_error():
    from core.mismatch.policy import PolicyError
    with pytest.raises(PolicyError):
        MechStrClash.from_dict({"opening_layers": "("})


def test_clash_only_mode_is_read_from_enabled_checks():
    assert is_clash_only(["MECH_STR_CLASH"])
    assert not is_clash_only(["EQUIPMENT_OVERLAP"])
    assert not is_clash_only(None)


def test_reference_and_annotation_layers_are_not_physical_objects():
    """Grid/centre/dimension/view/revision geometry must not create clashes."""
    doc = _doc()
    msp = doc.modelspace()
    for layer in ("CEN", "DIM", "AM_VIEWS", "REV-C", "$AUDIT_BAD_LAYER1"):
        _rect(msp, 0, 0, 1200, 800, layer)
    objs = mech_objects(doc, MechStrClash(enabled=True))
    assert objs == []
