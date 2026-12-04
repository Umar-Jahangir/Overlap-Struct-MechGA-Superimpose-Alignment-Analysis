import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        if bname in doc.blocks:
            b = doc.blocks[bname]
            for be in b:
                # check if this is near the top-left bolt (227620.7, -162680.8)
                pts = []
                if be.dxftype() == 'LINE':
                    pts = [(be.dxf.start.x + ins.dxf.insert.x, be.dxf.start.y + ins.dxf.insert.y),
                           (be.dxf.end.x + ins.dxf.insert.x, be.dxf.end.y + ins.dxf.insert.y)]
                elif be.dxftype() == 'CIRCLE':
                    pts = [(be.dxf.center.x + ins.dxf.insert.x, be.dxf.center.y + ins.dxf.insert.y)]
                elif be.dxftype() == 'ARC':
                    pts = [(be.dxf.center.x + ins.dxf.insert.x, be.dxf.center.y + ins.dxf.insert.y)]
                elif be.dxftype() == 'LWPOLYLINE':
                    pts = [(p[0] + ins.dxf.insert.x, p[1] + ins.dxf.insert.y) for p in be.get_points()]
                
                # if within 80mm of top-left bolt (227620.7, -162680.8)
                if any(abs(p[0] - 227620.7) < 80 and abs(p[1] - (-162680.8)) < 80 for p in pts):
                    print(f"[{bname}] {be.dxftype()} layer={be.dxf.layer} col={be.dxf.color} lt={be.dxf.get('linetype','')} pts={pts}")
