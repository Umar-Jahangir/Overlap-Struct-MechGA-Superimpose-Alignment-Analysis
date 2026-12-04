import sys
sys.path.insert(0, '.')
import json
from core.transform2d import Affine2D

with open('jobs/147164755609/transform.json') as f:
    tf = json.load(f)

aff = Affine2D.from_json(tf)
inv = aff.inverse()

world_pt = (227620.7, -162680.8)
str_pt = inv.apply(world_pt)
print(f"World {world_pt} -> STR {str_pt}")
