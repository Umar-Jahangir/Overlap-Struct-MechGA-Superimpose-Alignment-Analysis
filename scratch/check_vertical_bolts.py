import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

print("Searching for 4 bolts on vertical support:")
for ins in msp:
    if ins.dxftype() == 'INSERT' and 'Bolt' in ins.dxf.name:
        b = doc.blocks[ins.dxf.name]
        for be in b:
            if be.dxftype() == 'CIRCLE':
                cx = be.dxf.center.x + ins.dxf.insert.x
                cy = be.dxf.center.y + ins.dxf.insert.y
                if 225300 <= cx <= 226000 and -162400 <= cy <= -161900:
                    print(f"  {ins.dxf.name}: Circle at ({cx:.1f}, {cy:.1f})")
