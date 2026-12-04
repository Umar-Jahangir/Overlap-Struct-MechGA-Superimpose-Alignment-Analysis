import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()
cx, cy = 227677, -162749.5

print(f"Detailed inspection of Pad at ({cx}, {cy}):")

# Let's inspect all entities that draw within this pad: X in [227550, 227800], Y in [-162900, -162600]
drawn_entities = []

# 1. Modelspace entities
for e in msp:
    if e.dxftype() in ('LINE', 'LWPOLYLINE', 'CIRCLE', 'ARC'):
        pass

# 2. Inserts
for ins in msp:
    if ins.dxftype() == 'INSERT':
        bname = ins.dxf.name
        b = doc.blocks.get(bname)
        if b:
            for be in b:
                # compute world coords
                if be.dxftype() == 'LINE':
                    p1 = (be.dxf.start.x + ins.dxf.insert.x, be.dxf.start.y + ins.dxf.insert.y)
                    p2 = (be.dxf.end.x + ins.dxf.insert.x, be.dxf.end.y + ins.dxf.insert.y)
                    if 227550 <= p1[0] <= 227800 and -162900 <= p1[1] <= -162600:
                        drawn_entities.append((ins.dxf.layer, bname, be.dxftype(), be.dxf.layer, be.dxf.color, be.dxf.get('linetype',''), (p1, p2)))
                elif be.dxftype() in ('CIRCLE', 'ARC'):
                    c = (be.dxf.center.x + ins.dxf.insert.x, be.dxf.center.y + ins.dxf.insert.y)
                    if 227550 <= c[0] <= 227800 and -162900 <= c[1] <= -162600:
                        drawn_entities.append((ins.dxf.layer, bname, be.dxftype(), be.dxf.layer, be.dxf.color, be.dxf.get('linetype',''), c, be.dxf.radius))

print(f"Total entities inside pad bbox: {len(drawn_entities)}")
by_source = {}
for item in drawn_entities:
    ins_layer = item[0]
    src = 'MECH' if ins_layer.startswith('MECH') else ('STR' if ins_layer.startswith('STR') else 'OTHER')
    by_source[src] = by_source.get(src, 0) + 1

print("Counts by source:", by_source)
for item in drawn_entities[:20]:
    print(" ", item[0], item[1], item[2], "col=", item[4], "lt=", item[5])
