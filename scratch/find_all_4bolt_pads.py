import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
msp = doc.modelspace()

# Let's find all red bolt inserts (STR$0$Bolt-*) and inspect what lines/arcs are around them!
inserts = [e for e in msp if e.dxftype() == 'INSERT' and 'Bolt' in e.dxf.name]
print(f"Total bolt inserts: {len(inserts)}")

# Let's inspect where red crosshairs have nearby magenta lines that don't match
# Let's find all bolt groups
bolt_centers = []
for ins in inserts:
    b = doc.blocks.get(ins.dxf.name)
    if b:
        for be in b:
            if be.dxftype() == 'CIRCLE':
                cx = be.dxf.center.x + ins.dxf.insert.x
                cy = be.dxf.center.y + ins.dxf.insert.y
                bolt_centers.append((cx, cy, ins.dxf.name))

# For each bolt, let's find lines near it (within 100mm) with color=6 (magenta) or layer containing 'STR|1' or 'MECH'
for cx, cy, bname in bolt_centers:
    # check if there are 4 bolts near each other
    nearby_bolts = [bc for bc in bolt_centers if abs(bc[0] - cx) < 300 and abs(bc[1] - cy) < 300]
    if len(nearby_bolts) == 4:
        # Check entities near (cx, cy)
        print(f"Candidate 4-bolt group at ({cx:.1f}, {cy:.1f}): {bname}")
