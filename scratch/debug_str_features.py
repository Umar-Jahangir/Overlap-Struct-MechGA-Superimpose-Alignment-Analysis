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

print(f"Total MECH features: {len(mf)}")
print(f"Total STR features: {len(sf)}")

# Print some STR features
for feat in list(sf)[:10]:
    loc = getattr(feat, 'center', None) or getattr(feat, 'pt', None) or getattr(feat, 'location', None)
    print(f"  STR kind={feat.kind} loc={loc} id={feat.id} props={feat.props}")
