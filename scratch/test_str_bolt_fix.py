import sys
sys.path.insert(0, '.')
import json
import ezdxf
from core.mismatch.policy import load_policy, apply_profile, Family
from core.mismatch.features import extract_pair
from core.transform2d import Affine2D

pol = load_policy('profiles/tp104.json')
str_doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 STR GA (1).dxf')
mech_doc = ezdxf.readfile('jobs/147164755609/converted/TP-104 MECH GA (1).dxf')

# Let's add block_prefixes=("Bolt",) or block_regex="bolt" to str_bolt and str_hole
new_families = []
for f in pol.families:
    if f.name in ('str_bolt', 'str_hole'):
        new_families.append(Family(
            name=f.name,
            src=f.src,
            features=f.features,
            layer_regex=r"hole|bolt|plate|^2$|^str\|2$",
            block_regex=r"bolt",
            size_min_mm=f.size_min_mm,
            size_max_mm=f.size_max_mm,
            size_key=f.size_key,
            block_prefixes=("Bolt-", "Bolt"),
        ))
    else:
        new_families.append(f)

import dataclasses
pol = dataclasses.replace(pol, families=tuple(new_families))
pol = apply_profile(pol, str_doc)

with open('jobs/147164755609/transform.json') as f:
    tf = json.load(f)

aff = Affine2D.from_json(tf)
mf, sf = extract_pair(mech_doc, str_doc, affine=aff, policy=pol)

str_bolts = [feat for feat in sf if 'str_bolt' in feat.families]
print(f"Total str_bolts extracted: {len(str_bolts)}")
cx, cy = 227677, -162749.5
pad4_bolts = [b for b in str_bolts if abs(b.center[0] - cx) < 300 and abs(b.center[1] - cy) < 300]
print(f"Pad 4 str_bolts: {len(pad4_bolts)}")
for b in pad4_bolts:
    print(f"  bolt at ({b.center[0]:.1f}, {b.center[1]:.1f}) r={b.props.get('r')} block={b.entity.block}")
