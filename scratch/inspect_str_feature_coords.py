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

# Let's inspect features in sf
print("STR feature kinds:")
kinds = {}
for feat in sf:
    kinds[feat.kind] = kinds.get(feat.kind, 0) + 1
print(kinds)

# Check coordinates of STR features
locs = []
for f in sf:
    loc = getattr(f, 'center', None) or getattr(f, 'pt', None) or getattr(f, 'location', None)
    if loc:
        locs.append(loc)
    elif hasattr(f, 'bbox'):
        locs.append(((f.bbox[0] + f.bbox[2])/2, (f.bbox[1] + f.bbox[3])/2))

xs = [l[0] for l in locs]
ys = [l[1] for l in locs]
print(f"STR features X range: [{min(xs):.1f}, {max(xs):.1f}], Y range: [{min(ys):.1f}, {max(ys):.1f}]")

# Let's search for bolts in sf
bolts_sf = [f for f in sf if 'bolt' in f.kind.lower() or f.kind == 'circle']
print(f"Total bolt/circle features in STR: {len(bolts_sf)}")
for b in bolts_sf[:10]:
    loc = getattr(b, 'center', None) or getattr(b, 'pt', None)
    print(f"  STR {b.kind} layer={b.layer} loc={loc} props={b.props}")
