import ezdxf, math
from pathlib import Path

doc = ezdxf.readfile('jobs/af11fff9ce01/out/superimposed.dxf')
msp = doc.modelspace()

print("=== REGION 1 INSPECTION ===")
# Center around X=227521, Y=-163053 and X=225570, Y=-161563
# Let's inspect block A$C34ae56dc and its inserts
for ins in msp:
    if ins.dxftype() == 'INSERT' and '34ae56dc' in ins.dxf.name:
        print(f"Insert {ins.dxf.name} at {ins.dxf.insert}")
        b = doc.blocks.get(ins.dxf.name)
        if b:
            for e in b:
                if e.dxftype() == 'CIRCLE':
                    wx = ins.dxf.insert[0] + e.dxf.center[0]
                    wy = ins.dxf.insert[1] + e.dxf.center[1]
                    print(f"  Circle at world ({wx:.2f}, {wy:.2f}), r={e.dxf.radius}, layer={e.dxf.layer}")
