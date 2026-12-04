import json

with open('jobs/147164755609/out/findings.json') as f:
    data = json.load(f)

for finding in data['findings']:
    loc = finding.get('location') or []
    if len(loc) >= 2:
        x, y = loc[0], loc[1]
        if abs(x - 227812) < 1000 and abs(y - (-163053)) < 1000:
            print(f"Finding {finding['id']} ({finding['kind']}): {finding['message']} at ({x:.1f}, {y:.1f})")
            print("  Details:", finding.get('details'))
