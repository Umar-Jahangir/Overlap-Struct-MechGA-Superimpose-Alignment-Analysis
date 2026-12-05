import json
from pathlib import Path
jobs = sorted(Path("jobs").glob("*/out/findings.json"), key=lambda p: p.stat().st_mtime, reverse=True)
data = json.loads(jobs[0].read_text(encoding="utf-8"))
print("job", jobs[0].parent.parent.name)
ids = ["MM-0023", "MM-0024", "MM-0025", "MM-0026", "MM-0027", "MM-0058", "MM-0059"]
for fid in ids:
    f = next((x for x in data["findings"] if x.get("id") == fid), None)
    if not f:
        print(fid, "missing")
        continue
    d = f.get("details") or {}
    print(fid, f["kind"], f["severity"], "mag=", f.get("magnitude_mm"))
    print(" ", f.get("message"))
    print(" ", {k: d.get(k) for k in ("classification", "mech_layer", "mech_category", "mech_object", "str_kind", "grid_bay", "overlap_length_mm")})
