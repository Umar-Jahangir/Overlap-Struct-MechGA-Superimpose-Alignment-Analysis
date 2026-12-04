"""A runaway Z in a source drawing must not wreck the output's extents."""
import ezdxf
from ezdxf import bbox

from core.overlay import RUNAWAY_Z, flatten_runaway_z


def _doc():
    doc = ezdxf.new("R2018")
    msp = doc.modelspace()
    msp.add_line((0, 0, 7.05e9), (1000, 0, 7.05e9))            # runaway
    msp.add_line((0, 10, 3.0), (1000, 10, 3.0))                # a real elevation
    msp.add_lwpolyline([(0, 0), (5, 5)], dxfattribs={"elevation": -5.2e6})
    blk = doc.blocks.new("B")
    blk.add_circle((1, 1, 9.0e8), 2)                           # bad Z inside a block
    msp.add_blockref("B", (50, 50))
    return doc


def test_runaway_z_is_flattened_everywhere():
    doc = _doc()
    done = flatten_runaway_z(doc)
    assert done == {"LINE": 1, "LWPOLYLINE": 1, "CIRCLE": 1}
    ext = bbox.extents(doc.modelspace(), fast=True)
    assert abs(ext.extmin.z) < RUNAWAY_Z and abs(ext.extmax.z) < RUNAWAY_Z
    assert not doc.audit().errors


def test_a_real_elevation_is_left_alone():
    doc = _doc()
    flatten_runaway_z(doc)
    real = [e for e in doc.modelspace()
            if e.dxftype() == "LINE" and e.dxf.start.y == 10][0]
    assert real.dxf.start.z == 3.0 and real.dxf.end.z == 3.0
    assert flatten_runaway_z(doc) == {}          # idempotent: nothing left to do


def test_xy_is_never_touched():
    doc = _doc()
    flatten_runaway_z(doc)
    bad = [e for e in doc.modelspace()
           if e.dxftype() == "LINE" and e.dxf.start.y == 0][0]
    assert (bad.dxf.start.x, bad.dxf.start.y) == (0, 0)
    assert (bad.dxf.end.x, bad.dxf.end.y) == (1000, 0)
