import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
# Let's inspect all blocks in the drawing and see what layers and entities they contain
for b in doc.blocks:
    if b.is_any_layout: continue
    if b.name.startswith('*'): continue
    # check for circles in blocks
    circles = [e for e in b if e.dxftype() == 'CIRCLE']
    if len(circles) >= 2:
        print(f"Block {b.name}: {len(b)} entities, {len(circles)} circles")
        for c in circles[:6]:
            print(f"   circle r={c.dxf.radius:.1f} ({c.dxf.center.x:.1f}, {c.dxf.center.y:.1f}) layer={c.dxf.layer}")
