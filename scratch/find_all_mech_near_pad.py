import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

print(f"ALL MECH entities within 1000mm of ({cx}, {cy}):")
found = 0

for e in msp:
    if e.dxf.layer.startswith('MECH'):
        # get any pt
        pts = []
        if e.dxftype() == 'LINE':
            pts = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]
        elif e.dxftype() == 'LWPOLYLINE':
            pts = [(p[0], p[1]) for p in e.get_points()]
        elif e.dxftype() in ('CIRCLE', 'ARC'):
            pts = [(e.dxf.center.x, e.dxf.center.y)]
        elif e.dxftype() == 'INSERT':
            pts = [(e.dxf.insert.x, e.dxf.insert.y)]
        if any(abs(p[0] - cx) < 1000 and abs(p[1] - cy) < 1000 for p in pts):
            print(f"  MSP {e.dxftype()} layer={e.dxf.layer} color={e.dxf.color} pts={pts[:2]}")
            found += 1

# Check inside all MECH inserts
for ins in msp:
    if ins.dxftype() == 'INSERT' and ins.dxf.layer.startswith('MECH'):
        b = doc.blocks.get(ins.dxf.name)
        if b:
            for be in b:
                pts = []
                if be.dxftype() == 'LINE':
                    pts = [(be.dxf.start.x + ins.dxf.insert.x, be.dxf.start.y + ins.dxf.insert.y),
                           (be.dxf.end.x + ins.dxf.insert.x, be.dxf.end.y + ins.dxf.insert.y)]
                elif be.dxftype() == 'LWPOLYLINE':
                    pts = [(p[0] + ins.dxf.insert.x, p[1] + ins.dxf.insert.y) for p in be.get_points()]
                elif be.dxftype() in ('CIRCLE', 'ARC'):
                    pts = [(be.dxf.center.x + ins.dxf.insert.x, be.dxf.center.y + ins.dxf.insert.y)]
                if any(abs(p[0] - cx) < 1000 and abs(p[1] - cy) < 1000 for p in pts):
                    print(f"  [Inside {ins.dxf.name} layer={ins.dxf.layer}] {be.dxftype()} layer={be.dxf.layer} col={be.dxf.color} pts={pts[:2]}")
                    found += 1

print(f"Total MECH entities near pad: {found}")
