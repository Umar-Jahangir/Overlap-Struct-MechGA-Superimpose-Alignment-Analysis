import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

# Look for MECH entities near (cx, cy)
print(f"MECH entities near ({cx}, {cy}):")
found = 0
for ins in msp:
    if ins.dxftype() == 'INSERT' and ins.dxf.layer.startswith('MECH'):
        bname = ins.dxf.name
        if bname in doc.blocks:
            b = doc.blocks[bname]
            for be in b:
                # get coords
                if be.dxftype() == 'CIRCLE':
                    x = be.dxf.center.x + ins.dxf.insert.x
                    y = be.dxf.center.y + ins.dxf.insert.y
                    if abs(x - cx) < 1000 and abs(y - cy) < 1000:
                        print(f"  MECH circle in {bname} at ({x:.1f}, {y:.1f}) r={be.dxf.radius} layer={be.dxf.layer}")
                        found += 1
                elif be.dxftype() in ('LINE', 'LWPOLYLINE'):
                    pass

for e in msp:
    if e.dxf.layer.startswith('MECH'):
        if e.dxftype() == 'CIRCLE':
            x, y = e.dxf.center.x, e.dxf.center.y
            if abs(x - cx) < 1000 and abs(y - cy) < 1000:
                print(f"  MECH circle at ({x:.1f}, {y:.1f}) r={e.dxf.radius} layer={e.dxf.layer}")
                found += 1

print(f"Total MECH circles near pad: {found}")
