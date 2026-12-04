import ezdxf

doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 MECH GA (1).dxf')
msp = doc.modelspace()

print("Searching MECH drawing along Y = -162749.5:")
found = 0
for e in msp:
    pts = []
    if e.dxftype() == 'LINE':
        pts = [(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)]
    elif e.dxftype() == 'LWPOLYLINE':
        pts = [(p[0], p[1]) for p in e.get_points()]
    if any(abs(p[1] - (-162749.5)) < 1500 for p in pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        if any(220000 <= x <= 230000 for x in xs):
            print(f"  MSP {e.dxftype()} layer={e.dxf.layer} col={e.dxf.color} X=[{min(xs):.1f}, {max(xs):.1f}], Y=[{min(ys):.1f}, {max(ys):.1f}]")
            found += 1
            if found > 20: break
print(f"Found: {found}")
