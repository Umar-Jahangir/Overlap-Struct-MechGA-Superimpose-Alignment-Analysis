import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
b = doc.blocks.get('STR$0$Part-116860372-114927 - 114867')
print(f"Block has {len(b)} entities")
for e in b:
    print(f"  {e.dxftype()} layer={e.dxf.layer} col={e.dxf.color} lt={e.dxf.get('linetype','')}")
    if e.dxftype() == 'LINE':
        print(f"     ({e.dxf.start.x:.1f}, {e.dxf.start.y:.1f}) -> ({e.dxf.end.x:.1f}, {e.dxf.end.y:.1f})")
    elif e.dxftype() in ('CIRCLE', 'ARC'):
        print(f"     center=({e.dxf.center.x:.1f}, {e.dxf.center.y:.1f}) r={e.dxf.radius:.1f}")
