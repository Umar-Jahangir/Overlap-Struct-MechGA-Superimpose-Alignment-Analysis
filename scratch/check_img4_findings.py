import json

with open('jobs/147164755609/out/findings.json') as f:
    data = json.load(f)

for f in data['findings']:
    loc = f.get('location') or []
    if len(loc) >= 2:
        x, y = loc[0], loc[1]
        if abs(x - 225447.3) < 100 or abs(x - 225500) < 200:
            if -162600 <= y <= -161400:
                print(f"Finding {f['id']} ({f['kind']}): {f['message']} at ({x:.1f}, {y:.1f})")
                print("  Details:", f.get('details'))
