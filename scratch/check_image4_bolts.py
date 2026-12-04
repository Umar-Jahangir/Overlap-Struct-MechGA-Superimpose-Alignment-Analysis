import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

print("All bolt circles near Image 4:")
for ins in msp:
    if ins.dxftype() == 'INSERT' and 'Bolt' in ins.dxf.name:
        b = doc.blocks[ins.dxf.name]
        for be in b:
            if be.dxftype() == 'CIRCLE':
                cx = be.dxf.center.x + ins.dxf.insert.x
                cy = be.dxf.center.y + ins.dxf.insert.y
                if 224500 <= cx <= 226500 and -163500 <= cy <= -161000:
                    print(f"  {ins.dxf.name}: ({cx:.1f}, {cy:.1f})")
