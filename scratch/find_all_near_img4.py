import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

print("All circles in drawing near (225500, -161800):")
for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        if bname in doc.blocks:
            b = doc.blocks[bname]
            for be in b:
                if be.dxftype() == 'CIRCLE':
                    cx = be.dxf.center.x + ins.dxf.insert.x
                    cy = be.dxf.center.y + ins.dxf.insert.y
                    if 225200 <= cx <= 226200 and -162500 <= cy <= -161500:
                        print(f"  In {bname} (layer {be.dxf.layer}): ({cx:.1f}, {cy:.1f}) r={be.dxf.radius:.1f}")

for e in msp:
    if e.dxftype() == 'CIRCLE':
        cx = e.dxf.center.x
        cy = e.dxf.center.y
        if 225200 <= cx <= 226200 and -162500 <= cy <= -161500:
            print(f"  In MSP (layer {e.dxf.layer}): ({cx:.1f}, {cy:.1f}) r={e.dxf.radius:.1f}")
