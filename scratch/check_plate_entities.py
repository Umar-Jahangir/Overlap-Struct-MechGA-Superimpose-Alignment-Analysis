import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

print(f"Entities near ({cx}, {cy}):")
for e in msp:
    if e.dxftype() in ('LINE', 'LWPOLYLINE'):
        if e.dxftype() == 'LINE':
            pts = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]
        else:
            pts = [(p[0], p[1]) for p in e.get_points()]
        if any(abs(p[0] - cx) < 600 and abs(p[1] - cy) < 600 for p in pts):
            print(f"  {e.dxftype()} layer={e.dxf.layer} color={e.dxf.color} pts={pts}")

# Also check block references near here
for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        if bname in doc.blocks:
            b = doc.blocks[bname]
            for be in b:
                if be.dxftype() in ('LINE', 'LWPOLYLINE'):
                    if be.dxftype() == 'LINE':
                        pts = [(be.dxf.start.x + ins.dxf.insert.x, be.dxf.start.y + ins.dxf.insert.y),
                               (be.dxf.end.x + ins.dxf.insert.x, be.dxf.end.y + ins.dxf.insert.y)]
                    else:
                        pts = [(p[0] + ins.dxf.insert.x, p[1] + ins.dxf.insert.y) for p in be.get_points()]
                    if any(abs(p[0] - cx) < 600 and abs(p[1] - cy) < 600 for p in pts):
                        print(f"  [Inside {bname}] {be.dxftype()} layer={be.dxf.layer} color={be.dxf.color} pts={pts}")
