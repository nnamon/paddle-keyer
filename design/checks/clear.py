import os
import sys, pickle, itertools, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerb import parse_gerber, parse_drill
from load import *
from shapely.geometry import Point, Polygon, LineString
from shapely.ops import unary_union, nearest_points

fcu, bcu, pth, npth = pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cu.pkl'), 'rb'))
polys = lambda g: list(g.geoms) if hasattr(g, 'geoms') else [g]
F, Bp = polys(fcu), polys(bcu)
# board outline from Edge_Cuts
import re
pts = [(int(a) / 1e6, int(b) / 1e6) for a, b in re.findall(r'X(-?\d+)Y(-?\d+)D0[12]', open(G + '/Edge_Cuts.gbr').read())]
board = Polygon(pts)
print('board bounds', board.bounds, 'area', round(board.area, 2))
edge = board.exterior

def report(name, L):
    # pairwise island distances (islands are already disjoint unions); groups via conn
    ds = []
    for (i, a), (j, b) in itertools.combinations(enumerate(L), 2):
        dd = a.distance(b)
        if dd < 0.2:
            p, q = nearest_points(a, b)
            ds.append((round(dd, 4), i, j, (round(p.x, 2), round(p.y, 2))))
    ds.sort()
    print(name, 'island pairs closer than 0.2 mm:', ds[:15])
    e = sorted((round(edge.distance(p), 3), i, tuple(round(v, 2) for v in nearest_points(edge, p)[1].coords[0])) for i, p in enumerate(L))
    print(name, 'closest to edge:', e[:6])
    out = [i for i, p in enumerate(L) if not board.contains(p)]
    print(name, 'islands not inside board:', out)
    # min feature width: opening with 0.1 mm
    for w in (0.1, 0.127):
        op = unary_union(L).buffer(-w / 2 + 1e-4).buffer(w / 2 - 1e-4)
        n0 = len(L); n1 = len(polys(op))
        print(name, f'islands {n0}, after opening {w}: {n1}')
report('F_Cu', F)
report('B_Cu', Bp)

# holes
holes = [dict(h, plated=True) for h in pth] + [dict(h, plated=False) for h in npth]
def hgeom(h):
    return h['geom']
hd = []
for a, b in itertools.combinations(holes, 2):
    dd = a['geom'].distance(b['geom'])
    if dd < 0.6:
        hd.append((round(dd, 3), a['p0'], a['d'], b['p0'], b['d']))
hd.sort()
print('hole pairs edge-edge < 0.6:', *hd, sep='\n  ')
print('hole -> board edge min:', sorted((round(edge.distance(h['geom']), 3), h['p0'], h['d']) for h in holes)[:4])
# holes vs copper of other islands (annular rings and hole-to-copper clearance)
for h in pth:
    g = h['geom']
    for nm, L in (('F', F), ('B', Bp)):
        host = [i for i, p in enumerate(L) if p.intersects(g.centroid)]
        ring = min((L[i].exterior.distance(g.centroid) if L[i].contains(g.centroid) else 0) for i in host) - h['d'] / 2 if host else None
        # annular ring: distance from hole edge to host island boundary (exterior and interiors)
        if host:
            p = L[host[0]]
            bnd = p.boundary
            ar = bnd.distance(g) if p.contains(g) else -1
        else:
            ar = None
        other = min((L[i].distance(g) for i in range(len(L)) if i not in host), default=9)
        if (ar is not None and ar < 0.13) or other < 0.25 or ar is None:
            print(f'PTH {h["p0"]} d{h["d"]} {nm}: annular {ar if ar is None else round(ar,3)}, to other copper {round(other,3)}')
for h in npth:
    for nm, L in (('F', F), ('B', Bp)):
        dmin = min(p.distance(h['geom']) for p in L)
        print(f'NPTH {h["p0"]} d{h["d"]} {nm}: nearest copper {round(dmin,3)}')
