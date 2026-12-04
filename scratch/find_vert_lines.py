import ezdxf

doc = ezdxf.readfile('jobs/147164755609/out/superimposed.dxf')
b = doc.blocks.get('STR$0$Part-116860372-114927 - 114867')
ins_x = 209351.4
ins_y = -175320.4

print("Vertical lines in Part-114927:")
for e in b:
    if e.dxftype() == 'LINE':
        p1 = (e.dxf.start.x + ins_x, e.dxf.start.y + ins_y)
        p2 = (e.dxf.end.x + ins_x, e.dxf.end.y + ins_y)
        if abs(p1[0] - p2[0]) < 1.0: # vertical
            print(f"  Vertical line at X={p1[0]:.2f}, Y=[{min(p1[1], p2[1]):.2f}, {max(p1[1], p2[1]):.2f}] col={e.dxf.color} lt={e.dxf.get('linetype','')}")
