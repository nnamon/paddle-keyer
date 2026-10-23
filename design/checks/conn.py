import os
import sys, collections, pickle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerb import parse_gerber, parse_drill
from load import *
from shapely.geometry import Point
from shapely.strtree import STRtree

fcu = parse_gerber(G + '/F_Cu.gbr')
bcu = parse_gerber(G + '/B_Cu.gbr')
pth = parse_drill(G + '/drill-L1-L2.drl')
npth = parse_drill(G + '/drill_npth.drl')
pickle.dump((fcu, bcu, pth, npth), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cu.pkl'), 'wb'))

def polys(g):
    return list(g.geoms) if hasattr(g, 'geoms') else [g]
F = polys(fcu); Bp = polys(bcu)
print('F islands', len(F), 'B islands', len(Bp), 'PTH', len(pth), 'NPTH', len(npth))
nodes = [('F', i) for i in range(len(F))] + [('B', i) for i in range(len(Bp))]
parent = {n: n for n in nodes}
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
def union(a, b):
    parent[find(a)] = find(b)
def which(layer, pt):
    L = F if layer == 'F' else Bp
    r = [i for i, p in enumerate(L) if p.intersects(pt)]
    return r
for h in pth:
    c = h['geom'].centroid
    f = which('F', c); b = which('B', c)
    ring = h['geom'].buffer(0.02)
    f = [i for i in range(len(F)) if F[i].intersects(ring)]
    b = [i for i in range(len(Bp)) if Bp[i].intersects(ring)]
    if len(f) != 1 or len(b) != 1:
        print('drill', h['p0'], h['d'], 'F', f, 'B', b)
    for i in f:
        for j in b:
            union(('F', i), ('B', j))
    if len(f) > 1:
        for i in f[1:]: union(('F', f[0]), ('F', i))
    if len(b) > 1:
        for i in b[1:]: union(('B', b[0]), ('B', i))
    h['isl'] = (f, b)

P = pads()
d = design()
padnet = {}
for p in P:
    L = 'B' if p['layer'] == 'bottom' else 'F'
    pt = Point(p['x'], p['y'])
    isl = which(L, pt)
    if len(isl) != 1:
        print('pad not on single island', p['ref'], p['pin'], p['layer'], isl, (p['x'], p['y']))
        continue
    padnet[(p['ref'], p['pin'])] = find((L, isl[0]))

# intended nets
want = {}
for net, pins in d['nets'].items():
    for s in pins:
        r, pn = s.split('.')
        want[(r, pn)] = net
for name, x, y, net in d['pads']:
    ref = 'TP_' + name
    if '.' in net:
        r, pn = net.split('.')
        net = next(n for n, pins in d['nets'].items() if net in pins) if any(net in pins for pins in d['nets'].values()) else 'TPNET_' + net
    want[(ref, 'pin1')] = net
# nets that are only "C_DC.pin2" etc. -> merge
for name, x, y, net in d['pads']:
    if '.' in net and not any(net in pins for pins in d['nets'].values()):
        r, pn = net.split('.')
        want[(r, pn)] = 'TPNET_' + net

# compare: each intended net -> set of copper groups
grp_by_net = collections.defaultdict(set)
for k, n in want.items():
    if k in padnet:
        grp_by_net[n].add(padnet[k])
    else:
        print('intended pad missing on board:', k, n)
for n, gs in grp_by_net.items():
    if len(gs) > 1:
        sub = collections.defaultdict(list)
        for k, nn in want.items():
            if nn == n and k in padnet: sub[padnet[k]].append(k)
        print('OPEN', n, [v for v in sub.values()])
net_by_grp = collections.defaultdict(set)
for k, g in padnet.items():
    net_by_grp[g].add(want.get(k, 'NC:' + k[0] + '.' + k[1]))
for g, ns in net_by_grp.items():
    real = {n for n in ns if not n.startswith('NC:')}
    if len(real) > 1:
        print('SHORT', sorted(ns))
    nc = [n for n in ns if n.startswith('NC:')]
    if nc and (real or len(nc) > 1):
        print('unintended pad on net', sorted(ns))
# pads with no design net
for k in padnet:
    if k not in want:
        cnt = sum(1 for kk, g in padnet.items() if g == padnet[k])
        print('pad without design net', k, 'group size', cnt)
# floating islands: groups with no pads
used = set(padnet.values())
allg = collections.defaultdict(list)
for n in nodes: allg[find(n)].append(n)
for g, members in allg.items():
    if g not in used:
        area = sum((F if L == 'F' else Bp)[i].area for L, i in members)
        bb = [(F if L == 'F' else Bp)[i].bounds for L, i in members]
        print('FLOATING copper group', members, 'area %.3f' % area, [tuple(round(v, 2) for v in b) for b in bb])
print('pads checked', len(padnet), 'intended pins', len(want))
pickle.dump((padnet, want), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'padnet.pkl'), 'wb'))
