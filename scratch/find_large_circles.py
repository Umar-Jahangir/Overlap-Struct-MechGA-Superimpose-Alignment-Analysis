import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

pads = [
    ('Pad 1', 222177, -162749.5),
    ('Pad 2', 223177, -162749.5),
    ('Pad 3', 224239, -162749.5),
    ('Pad 4', 227677, -162749.5),
]

for name, px, py in pads:
    print(f"=== {name} at ({px}, {py}) ===")
    for ins in msp:
        if ins.dxftype() == 'INSERT':
            bname = ins.dxf.name
            b = doc.blocks.get(bname)
            if b:
                for be in b:
                    if be.dxftype() in ('CIRCLE', 'ARC'):
                        cx = be.dxf.center.x + ins.dxf.insert.x
                        cy = be.dxf.center.y + ins.dxf.insert.y
                        d = ((cx - px)**2 + (cy - py)**2)**0.5
                        if d < 1000 and be.dxf.radius > 30:
                            print(f"  [{bname}] {be.dxftype()} r={be.dxf.radius:.1f} at ({cx:.1f}, {cy:.1f}) layer={be.dxf.layer} col={be.dxf.color}")
