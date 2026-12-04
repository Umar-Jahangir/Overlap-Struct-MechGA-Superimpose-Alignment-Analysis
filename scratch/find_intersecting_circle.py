import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

for e in msp:
    if e.dxftype() == 'CIRCLE':
        c = e.dxf.center
        r = e.dxf.radius
        # Check distance from center to Pad 4 (227677, -162749.5)
        d = ((c.x - 227677)**2 + (c.y - (-162749.5))**2)**0.5
        if abs(d - r) < 200 or d < r:
            print(f"Circle at ({c.x:.1f}, {c.y:.1f}) r={r:.1f} layer={e.dxf.layer} col={e.dxf.color} d={d:.1f}")
