import json

with open('jobs/147164755609/out/findings.json') as f:
    data = json.load(f)

cx, cy = 225529.1, -161742.8
print(f"All findings within 600mm of ({cx}, {cy}):")
for f in data['findings']:
    loc = f.get('location') or []
    if len(loc) >= 2:
        d = ((loc[0] - cx)**2 + (loc[1] - cy)**2)**0.5
        if d < 600:
            print(f"  {f['id']} ({f['kind']} - {f['severity']}): {f['message']}")
            print(f"     loc=({loc[0]:.1f}, {loc[1]:.1f}) dist={d:.1f}")
