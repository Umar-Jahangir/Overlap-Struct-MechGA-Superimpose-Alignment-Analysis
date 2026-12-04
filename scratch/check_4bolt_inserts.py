import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
inserts = [e for e in msp if e.dxftype() == 'INSERT' and any(k in e.dxf.name for k in ['116864', '116867', '116870', '116873'])]
for ins in inserts:
    b = doc.blocks[ins.dxf.name]
    print(f"Insert {ins.dxf.name} at ({ins.dxf.insert.x:.1f}, {ins.dxf.insert.y:.1f}):")
    for e in b:
        if e.dxftype() == 'CIRCLE':
            cx = e.dxf.center.x + ins.dxf.insert.x
            cy = e.dxf.center.y + ins.dxf.insert.y
            print(f"   Circle r={e.dxf.radius:.1f} at ({cx:.1f}, {cy:.1f})")
