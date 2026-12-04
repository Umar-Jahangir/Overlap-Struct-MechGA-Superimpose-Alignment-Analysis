import json

with open('jobs/147164755609/out/findings.json') as f:
    data = json.load(f)

target_ids = ['MM-0042', 'MM-0050', 'MM-0054', 'MM-0064']
for f in data['findings']:
    if f['id'] in target_ids:
        print(f"=== {f['id']} ({f['kind']} - {f['severity']}) ===")
        print(f"Message: {f['message']}")
        print(f"Location: {f['location']}")
        print(f"Details: {json.dumps(f.get('details'), indent=2)}")
