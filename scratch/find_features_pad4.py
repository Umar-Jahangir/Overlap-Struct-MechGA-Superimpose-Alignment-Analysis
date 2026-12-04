import sys
sys.path.insert(0, '.')
import json
import ezdxf
from core.mismatch.policy import load_policy, apply_profile
from core.mismatch.features import extract_pair
from core.transform2d import Affine2D

pol = load_policy('profiles/tp104.json')
mech_doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 MECH GA (1).dxf')
str_doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 STR GA (1).dxf')

pol = apply_profile(pol, str_doc)

with open('jobs/147164755609/transform.json') as f:
    tf = json.load(f)

aff = Affine2D.from_json(tf)
mf, sf = extract_pair(mech_doc, str_doc, affine=aff, policy=pol)

cx, cy = 227677, -162749.5
print(f"STR features near Pad 4 ({cx}, {cy}):")
for feat in sf:
    loc = getattr(feat, 'center', None) or getattr(feat, 'pt', None) or getattr(feat, 'location', None)
    if loc and abs(loc[0] - cx) < 300 and abs(loc[1] - cy) < 300:
        print(f"  STR kind={feat.kind} loc=({loc[0]:.1f}, {loc[1]:.1f}) layer={feat.layer} props={feat.props}")

print(f"\nMECH features near Pad 4 ({cx}, {cy}):")
for feat in mf:
    loc = getattr(feat, 'center', None) or getattr(feat, 'pt', None) or getattr(feat, 'location', None)
    if loc and abs(loc[0] - cx) < 500 and abs(loc[1] - cy) < 500:
        print(f"  MECH kind={feat.kind} loc=({loc[0]:.1f}, {loc[1]:.1f}) layer={feat.layer} props={feat.props}")
