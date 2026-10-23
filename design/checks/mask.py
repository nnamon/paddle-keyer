import os
import sys, pickle, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gerb import parse_gerber, parse_drill, compose
from load import *
from shapely.geometry import Point
from shapely.ops import unary_union

fcu, bcu, pth, npth = pickle.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cu.pkl'), 'rb'))
P = pads()
# pad geometry from gerber: features of F_Cu items containing pad center that are flashes
def pad_geoms(layerfile):
    it = parse_gerber(G + '/' + layerfile, return_items=True)
    fl = [x for x in it if x[2] == 'flash']
    return it, fl
for side, cuf, mf, pf in (('top', 'F_Cu.gbr', 'F_Mask.gbr', 'F_Paste.gbr'), ('bottom', 'B_Cu.gbr', 'B_Mask.gbr', 'B_Paste.gbr')):
    cu_it, cu_fl = pad_geoms(cuf)
    mask = parse_gerber(G + '/' + mf)
    mask_it = parse_gerber(G + '/' + mf, return_items=True)
    paste_it = parse_gerber(G + '/' + pf, return_items=True) if side == 'top' else []
    paste = compose(paste_it) if paste_it else None
    print('==', side, 'cu flashes', len(cu_fl), 'mask items', len(mask_it), 'paste items', len(paste_it))
    cu = fcu if side == 'top' else bcu
    sp = [p for p in P if p['layer'] in (side, 'both')]
    # each pad: find cu flash at center
    for p in sp:
        c = Point(p['x'], p['y'])
        fl = [g for g in cu_fl if g[1].contains(c) and abs(g[3][2] - p['x']) < 1e-3 and abs(g[3][3] - p['y']) < 0.5]
        if not fl:
            print('no copper flash for pad', p['ref'], p['pin'], p['x'], p['y']); continue
        pg = unary_union([g[1] for g in fl])
        # mask opening containing the pad
        mo = [g[1] for g in mask_it if g[1].intersects(c)]
        if not mo:
            print('NO MASK OPENING', p['ref'], p['pin'])
        else:
            m = unary_union(mo)
            exp = m.exterior.distance(pg) if m.contains(pg) else -pg.difference(m).area
            if not m.contains(pg) or exp > 0.1:
                print('mask', p['ref'], p['pin'], 'expansion', round(exp, 3) if m.contains(pg) else 'pad not fully exposed, uncovered area %.3f' % pg.difference(m).area)
        if paste is not None and p['kind'] == 'smt':
            po = [g[1] for g in paste_it if g[1].intersects(c) or g[1].within(pg)]
            pa = unary_union(po) if po else None
            if pa is None:
                print('NO PASTE', p['ref'], p['pin'], round(p['w'], 2), round(p['h'], 2))
            else:
                r = pa.area / pg.area
                if abs(r - 1) > 0.02 or pa.symmetric_difference(pg).area > 0.01:
                    print('paste', p['ref'], p['pin'], 'paste/pad area %.3f' % r, 'pad %.2fx%.2f' % (p['w'], p['h']), 'n apertures', len(po))
    # mask openings without pads
    padu = unary_union([g[1] for g in cu_fl])
    for g in mask_it:
        if not g[1].intersects(padu):
            print('mask opening without pad at', [round(v, 2) for v in g[1].centroid.coords[0]], 'area %.3f' % g[1].area)
    for g in paste_it:
        if not g[1].within(padu.buffer(0.01)):
            print('paste outside pad at', [round(v, 2) for v in g[1].centroid.coords[0]])
    # vias: mask over vias? and via in pad
    vias = [h for h in pth if h['d'] < 0.4]
    smt = unary_union([g[1] for g in cu_fl if not any(abs(g[3][2] - h['p0'][0]) < 1e-3 and abs(g[3][3] - h['p0'][1]) < 1e-3 for h in vias)])
    for h in vias:
        if h['geom'].buffer(0.3).intersects(mask):
            print('via exposed in mask', h['p0'])
        dd = h['geom'].buffer(0.15).distance(smt)
        if dd < 0.1:
            print('via pad close to/in smt pad', h['p0'], round(dd, 3))
