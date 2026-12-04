import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

print(f"Entities within 400mm of ({cx}, {cy}):")

# Check modelspace
for e in msp:
    pts = []
    if e.dxftype() == 'LINE':
        pts = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]
    elif e.dxftype() == 'LWPOLYLINE':
        pts = [(p[0], p[1]) for p in e.get_points()]
    elif e.dxftype() == 'CIRCLE':
        pts = [(e.dxf.center.x, e.dxf.center.y)]
    if any(abs(p[0] - cx) < 300 and abs(p[1] - cy) < 300 for p in pts):
        print(f"MSP {e.dxftype()} layer={e.dxf.layer} color={e.dxf.color} pts={pts}")

# Check blocks and inserts
for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        if bname in doc.blocks:
            b = doc.blocks[bname]
            for be in b:
                pts = []
                if be.dxftype() == 'LINE':
                    pts = [(be.dxf.start.x + ins.dxf.insert.x, be.dxf.start.y + ins.dxf.insert.y),
                           (be.dxf.end.x + ins.dxf.insert.x, be.dxf.end.y + ins.dxf.insert.y)]
                elif be.dxftype() == 'LWPOLYLINE':
                    pts = [(p[0] + ins.dxf.insert.x, p[1] + ins.dxf.insert.y) for p in be.get_points()]
                elif be.dxftype() == 'CIRCLE':
                    pts = [(be.dxf.center.x + ins.dxf.insert.x, be.dxf.center.y + ins.dxf.insert.y)]
                if any(abs(p[0] - cx) < 300 and abs(p[1] - cy) < 300 for p in pts):
                    print(f"[{bname} layer={ins.dxf.layer}] {be.dxftype()} layer={be.dxf.layer} color={be.dxf.color} lt={be.dxf.get('linetype','BYLAYER')}")
