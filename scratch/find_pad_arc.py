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
    for e in msp:
        if e.dxftype() in ('CIRCLE', 'ARC'):
            c = e.dxf.center
            d = ((c.x - px)**2 + (c.y - py)**2)**0.5
            if d < 1000:
                print(f"  MSP {e.dxftype()} layer={e.dxf.layer} col={e.dxf.color} r={e.dxf.radius:.1f} at ({c.x:.1f}, {c.y:.1f})")
