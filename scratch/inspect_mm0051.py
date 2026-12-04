import json

with open('jobs/147164755609/out/findings.json') as f:
    data = json.load(f)

for f in data['findings']:
    if f['id'] == 'MM-0051':
        print("Finding MM-0051:")
        print(json.dumps(f, indent=2))
