import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

print("Inspecting around X=225500, Y=-161800 (below diagonal):")
for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        if bname in doc.blocks:
            b = doc.blocks[bname]
            for be in b:
                if be.dxftype() == 'CIRCLE':
                    cx = be.dxf.center.x + ins.dxf.insert.x
                    cy = be.dxf.center.y + ins.dxf.insert.y
                    if 225000 <= cx <= 226200 and -163500 <= cy <= -161000:
                        print(f"  Circle r={be.dxf.radius:.1f} at ({cx:.1f}, {cy:.1f}) in {bname} (layer={be.dxf.layer})")
