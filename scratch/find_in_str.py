import ezdxf

doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 STR GA (1).dxf')
msp = doc.modelspace()
sx, sy = 19240.8, 16903.7

print(f"Entities in STR near ({sx:.1f}, {sy:.1f}):")
for b in doc.blocks:
    if not b.is_any_layout:
        for be in b:
            pts = []
            if be.dxftype() == 'LINE':
                pts = [(be.dxf.start.x, be.dxf.start.y), (be.dxf.end.x, be.dxf.end.y)]
            elif be.dxftype() in ('CIRCLE', 'ARC'):
                pts = [(be.dxf.center.x, be.dxf.center.y)]
            elif be.dxftype() == 'LWPOLYLINE':
                pts = [(p[0], p[1]) for p in be.get_points()]
            if any(abs(p[0] - sx) < 150 and abs(p[1] - sy) < 150 for p in pts):
                print(f"  [{b.name}] {be.dxftype()} layer={be.dxf.layer} col={be.dxf.color} pts={pts}")
