import json
from pathlib import Path
jobs = sorted(Path("jobs").glob("*/out/findings.json"), key=lambda p: p.stat().st_mtime, reverse=True)
data = json.loads(jobs[0].read_text(encoding="utf-8"))
f = next(x for x in data["findings"] if x.get("id") == "MM-0055")
keys = ["id","kind","severity","location","magnitude_mm","tolerance_mm","message","details","mech_ref","str_ref"]
print(json.dumps({k: f.get(k) for k in keys}, indent=2, default=str))
