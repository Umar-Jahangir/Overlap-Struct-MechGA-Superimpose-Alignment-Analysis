import json

with open('jobs/147164755609/out/findings.json') as f:
    data = json.load(f)

for f in data['findings']:
    if f.get('details', {}).get('classification') == 'member_ends_inside':
        print(f"{f['id']}: {f['message']} at ({f['location'][0]:.1f}, {f['location'][1]:.1f})")
