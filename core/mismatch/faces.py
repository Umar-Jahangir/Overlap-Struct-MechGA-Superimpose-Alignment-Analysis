"""core/mismatch/faces.py — the enclosed regions of a drawing's linework.

A MECH equipment outline is rarely one closed polyline: it is lines with
T-junctions, internal stiffeners and dangling centre marks.  To know *what
area an object covers* the linework is turned into a planar arrangement —
every segment split where it crosses another — and every bounded face of it
is traced (the "next edge clockwise" rule).  The faces tile the covered area
without overlapping, so the area an STR part shares with an object is the
sum over its faces.  Pure numpy: no shapely needed.
"""
import math
from collections import defaultdict
import numpy as np


def _split(segs, snap):
    """Split every segment at every crossing with another; snapped integer keys."""
    n = len(segs)
    A = np.array([s[0] for s in segs], float); B = np.array([s[1] for s in segs], float)
    lo = np.minimum(A, B); hi = np.maximum(A, B)
    cuts = [[0.0, 1.0] for _ in range(n)]
    # bucket by a coarse grid to avoid n^2
    cell = max(float(np.median(np.hypot(*(B - A).T))) if n else 1.0, snap * 50)
    grid = defaultdict(list)
    for i in range(n):
        for gx in range(int(lo[i, 0] // cell), int(hi[i, 0] // cell) + 1):
            for gy in range(int(lo[i, 1] // cell), int(hi[i, 1] // cell) + 1):
                grid[(gx, gy)].append(i)
    done = set()
    for bucket in grid.values():
        for x in range(len(bucket)):
            i = bucket[x]
            for y in range(x + 1, len(bucket)):
                j = bucket[y]
                if (i, j) in done: continue
                done.add((i, j))
                if hi[i, 0] < lo[j, 0] - snap or hi[j, 0] < lo[i, 0] - snap or \
                   hi[i, 1] < lo[j, 1] - snap or hi[j, 1] < lo[i, 1] - snap: continue
                p, r = A[i], B[i] - A[i]; q, s = A[j], B[j] - A[j]
                den = r[0] * s[1] - r[1] * s[0]
                if abs(den) < 1e-12: continue
                t = ((q[0] - p[0]) * s[1] - (q[1] - p[1]) * s[0]) / den
                u = ((q[0] - p[0]) * r[1] - (q[1] - p[1]) * r[0]) / den
                ei = snap / max(np.hypot(*r), 1e-12); ej = snap / max(np.hypot(*s), 1e-12)
                if -ei <= t <= 1 + ei and -ej <= u <= 1 + ej:
                    cuts[i].append(min(max(t, 0.0), 1.0)); cuts[j].append(min(max(u, 0.0), 1.0))
    edges = set(); pos = {}
    for i in range(n):
        ts = sorted(set(round(t, 9) for t in cuts[i]))
        pts = [A[i] + t * (B[i] - A[i]) for t in ts]
        keys = [(round(p[0] / snap), round(p[1] / snap)) for p in pts]
        for kk, p in zip(keys, pts): pos.setdefault(kk, (float(p[0]), float(p[1])))
        for a, b in zip(keys, keys[1:]):
            if a != b: edges.add((a, b) if a < b else (b, a))
    return edges, pos


def faces(segs, *, snap=1.0, min_area=0.0):
    """Every bounded face of the arrangement, as counter-clockwise (N, 2) arrays.

    ``segs`` is ``[((x1, y1), (x2, y2)), …]``; ``snap`` merges endpoints closer
    than that (drawing units); faces smaller than ``min_area`` are dropped.
    The unbounded outer face has a negative area and is never returned.
    """
    if len(segs) < 3: return []
    edges, pos = _split(segs, snap)
    out_e = defaultdict(list)
    for a, b in edges:
        out_e[a].append(b); out_e[b].append(a)
    ang = {}
    for v, nbrs in out_e.items():
        pv = pos[v]
        nbrs.sort(key=lambda w: math.atan2(pos[w][1] - pv[1], pos[w][0] - pv[0]))
        for idx, w in enumerate(nbrs): ang[(v, w)] = idx
    used = set(); res = []
    for a, b in edges:
        for he in ((a, b), (b, a)):
            if he in used: continue
            ring = []; cur = he; guard = 0
            while cur not in used and guard < 100000:
                used.add(cur); ring.append(cur[0]); u, v = cur
                nb = out_e[v]; i = ang[(v, u)]
                cur = (v, nb[(i - 1) % len(nb)])      # next clockwise from the way back → CCW faces
                guard += 1
            if len(ring) >= 3:
                P = np.array([pos[k] for k in ring])
                x, y = P[:, 0], P[:, 1]
                area = 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))
                if area > min_area: res.append(P)
    return res
