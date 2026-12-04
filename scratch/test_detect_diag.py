import sys
sys.path.insert(0, '.')
import json
import ezdxf
from core.mismatch import detect
from core.mismatch.policy import load_policy

pol = load_policy('profiles/tp104.json')

mech_doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 MECH GA (1).dxf')
str_doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 STR GA (1).dxf')
with open('jobs/147164755609/transform.json') as f:
    tf = json.load(f)

print("Policy mech_str_clash:", pol.mech_str_clash)

res = detect(mech_doc, str_doc, tf, policy=pol, mech_unit='mm', str_unit='mm')
print(f"Total findings: {len(res.findings)}")

# Check for MM-0051 / MM-0052 location
diag_findings = [f for f in res.findings if abs(f.location[0] - 225658.4) < 10 or abs(f.location[0] - 225455.0) < 10]
print(f"Findings near diagonal: {len(diag_findings)}")
for f in diag_findings:
    print(f"  {f.id} ({f.kind}): {f.message} at ({f.location[0]:.1f}, {f.location[1]:.1f})")
