from pathlib import Path
from ezdxf import recover
from ezdxf.disassemble import recursive_decompose
import math, json

JOB = Path("jobs/495e4e8215b9")

# Find inserts of the named bolt/part blocks in cleaned STR and in superimposed
names = ("Bolt-116860372-116024", "Bolt-116860372-116167", "Part-116860372-115136", "Part-116860372-114890")

for label, path in [
    ("cleaned STR", next((JOB/"cleaned").glob("*STR*_clean.dxf"))),
    ("cleaned MECH", next((JOB/"cleaned").glob("*MECH*_clean.dxf"))),
    ("superimposed", JOB/"out"/"superimposed.dxf"),
]:
    print(f"\n==== {label}: {path.name}")
    doc, _ = recover.readfile(str(path))
    msp = doc.modelspace()
    for e in msp.query("INSERT"):
        n = e.dxf.name or ""
        if any(t in n for t in names) or n in names:
            print(f"  INSERT {n} at ({float(e.dxf.insert.x):.2f},{float(e.dxf.insert.y):.2f}) layer={e.dxf.layer}")
    # also any insert whose name contains the numeric ids
    for e in msp.query("INSERT"):
        n = e.dxf.name or ""
        if any(s in n for s in ("116024","116167","115136","114890")):
            if n not in names:
                print(f"  INSERT(partial) {n} at ({float(e.dxf.insert.x):.2f},{float(e.dxf.insert.y):.2f}) layer={e.dxf.layer}")

# How many PATTERN_OFFSET have mech_ref null?
data = json.loads((JOB/"stages"/"mismatch.json").read_text(encoding="utf-8"))
pats = [f for f in data["findings"] if f.get("kind")=="PATTERN_OFFSET"]
print(f"\nPATTERN_OFFSET count={len(pats)}")
null_mech = sum(1 for f in pats if not f.get("mech_ref"))
same_loc = 0
for f in pats:
    loc = f.get("location"); sl = f.get("str_location")
    if loc and sl and abs(loc[0]-sl[0])<1e-6 and abs(loc[1]-sl[1])<1e-6:
        same_loc += 1
print(f"mech_ref null: {null_mech}/{len(pats)}")
print(f"location==str_location: {same_loc}/{len(pats)}")
uids = {}
for f in pats:
    uids.setdefault(f.get("uid"), []).append(f.get("id"))
dups = {u: ids for u, ids in uids.items() if len(ids)>1}
print(f"duplicate uids among PATTERN_OFFSET: {len(dups)}")
for u, ids in list(dups.items())[:10]:
    print(" ", u, ids)

# Print all PATTERN_OFFSET briefly
for f in pats:
    print(f"{f['id']} mag={f.get('magnitude_mm'):.2f} mech={f.get('mech_ref')} str_block={(f.get('str_ref') or {}).get('block')} loc={[round(x,1) for x in f['location']]}")
