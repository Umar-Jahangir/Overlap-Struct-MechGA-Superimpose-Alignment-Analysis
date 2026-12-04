import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

# Get all circles in modelspace
qa_circles = [e for e in msp if e.dxftype() == 'CIRCLE' and 'QA' in e.dxf.layer]

# Get all bolts
inserts = [e for e in msp if e.dxftype() == 'INSERT' and 'Bolt' in e.dxf.name]
bolts = []
for ins in inserts:
    b = doc.blocks.get(ins.dxf.name)
    if b:
        for be in b:
            if be.dxftype() == 'CIRCLE':
                cx = be.dxf.center.x + ins.dxf.insert.x
                cy = be.dxf.center.y + ins.dxf.insert.y
                bolts.append((cx, cy, ins.dxf.name))

for c in qa_circles:
    ccx, ccy = c.dxf.center.x, c.dxf.center.y
    cr = c.dxf.radius
    # Find bolts near this circle edge (within 500mm of center)
    nearby_b = [b for b in bolts if ((b[0]-ccx)**2 + (b[1]-ccy)**2)**0.5 < 600]
    if len(nearby_b) >= 2:
        print(f"QA Circle at ({ccx:.1f}, {ccy:.1f}) layer={c.dxf.layer} has {len(nearby_b)} bolts nearby:")
        for b in nearby_b[:4]:
            print(f"   Bolt at ({b[0]:.1f}, {b[1]:.1f}) {b[2]}")
