import ezdxf

for tag, path in [('MECH', 'jobs/147164755609/converted/TP-104 MECH GA (1).dxf'),
                  ('STR', 'jobs/147164755609/converted/TP-104 STR GA (1).dxf')]:
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    print(f"=== Searching {tag} ===")
    
    # search all blocks and modelspace
    all_ents = list(msp)
    for b in doc.blocks:
        if not b.is_any_layout:
            for be in b:
                all_ents.append(be)
                
    found = 0
    for e in all_ents:
        # Check if coordinates match or transform
        # For MECH, coordinates are roughly around 227620, -162680
        # or if in block, let's search for entities near there or near origin
        if tag == 'MECH':
            if e.dxftype() in ('ARC', 'LWPOLYLINE', 'CIRCLE', 'LINE'):
                if e.dxftype() == 'ARC':
                    c = e.dxf.center
                    if abs(c.x - 227620) < 500 and abs(c.y - (-162680)) < 500:
                        print(f"  MECH ARC at ({c.x:.1f}, {c.y:.1f}) r={e.dxf.radius} layer={e.dxf.layer}")
                        found += 1
                elif e.dxftype() == 'LINE':
                    p1, p2 = e.dxf.start, e.dxf.end
                    if (abs(p1.x - 227620) < 500 and abs(p1.y - (-162680)) < 500) or \
                       (abs(p2.x - 227620) < 500 and abs(p2.y - (-162680)) < 500):
                        print(f"  MECH LINE from ({p1.x:.1f}, {p1.y:.1f}) to ({p2.x:.1f}, {p2.y:.1f}) layer={e.dxf.layer} color={e.dxf.color} lt={e.dxf.get('linetype','')}")
                        found += 1
    print(f"Found {found} entities in {tag}")
