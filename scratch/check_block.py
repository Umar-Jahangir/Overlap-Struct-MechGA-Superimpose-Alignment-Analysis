import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
for b in doc.blocks:
    if '1db7' in b.name:
        print(f"Block: {b.name}, entities: {len(b)}")
        circles = [e for e in b if e.dxftype() == 'CIRCLE']
        print(f"Circles inside block: {len(circles)}")
        for c in circles:
            print(f"  circle layer={c.dxf.layer} r={c.dxf.radius} center=({c.dxf.center.x:.1f}, {c.dxf.center.y:.1f})")
        # Also check lines/layers inside block
        layers = set(e.dxf.layer for e in b)
        print("Layers inside block:", layers)
