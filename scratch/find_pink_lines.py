import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        b = doc.blocks.get(bname)
        if b:
            for be in b:
                if be.dxftype() == 'LINE' and be.dxf.color == 6:
                    p1 = (be.dxf.start.x + ins.dxf.insert.x, be.dxf.start.y + ins.dxf.insert.y)
                    p2 = (be.dxf.end.x + ins.dxf.insert.x, be.dxf.end.y + ins.dxf.insert.y)
                    if abs(p1[0] - cx) < 300 and abs(p1[1] - cy) < 300:
                        print(f"[{bname}] LINE col=6: ({p1[0]:.2f}, {p1[1]:.2f}) -> ({p2[0]:.2f}, {p2[1]:.2f}) lt={be.dxf.get('linetype','')}")
                elif be.dxftype() in ('ARC', 'CIRCLE') and be.dxf.color == 6:
                    c = (be.dxf.center.x + ins.dxf.insert.x, be.dxf.center.y + ins.dxf.insert.y)
                    if abs(c[0] - cx) < 300 and abs(c[1] - cy) < 300:
                        print(f"[{bname}] {be.dxftype()} col=6: center=({c[0]:.2f}, {c[1]:.2f}) r={be.dxf.radius:.2f}")
