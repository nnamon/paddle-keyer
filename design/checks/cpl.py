import glob
import os
import sys, json, csv, math, os, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from load import *
REN = {'R12': 'R_A', 'R13': 'R_B', 'C16': 'C_F', 'C17': 'C_DC', 'Q2': 'Q_PTT'}
bom = {}
for r in csv.DictReader(open(glob.glob(B + '/../order/*_BOM.csv')[0])):
    for dsg in r['Designator'].split(','):
        bom[dsg.strip()] = (r['LCSC Part #'], r['Comment'], r['Footprint'])
cpl = list(csv.DictReader(open(glob.glob(B + '/../order/*_CPL.csv')[0])))
d = design()
P = pads()
bypart = collections.defaultdict(list)
for p in P: bypart[p['ref']].append(p)

def eda(lcsc):
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'eda_cache', lcsc + '.json')
    if not os.path.exists(f): return None
    j = json.load(open(f))['result']
    pk = j['packageDetail']
    ds = pk['dataStr']
    hx, hy = float(ds['head']['x']), float(ds['head']['y'])
    out = []
    for s in ds['shape']:
        if s.startswith('PAD~'):
            f_ = s.split('~')
            x, y, w, h = (float(v) for v in f_[2:6])
            rot = float(f_[11]) if len(f_) > 11 and f_[11] else 0.0
            out.append(dict(num=f_[8], shape=f_[1], x=(x - hx) * 0.254, y=-(y - hy) * 0.254, w=w * 0.254, h=h * 0.254, rot=rot, layer=f_[6], hole=float(f_[9] or 0) * 0.254 * 2))
    return dict(pads=out, pkg=pk.get('title'), stock=j.get('lcsc', {}).get('stock'), cls=ds['head'].get('c_para', {}).get('JLCPCB Part Class'), mpn=ds['head'].get('c_para', {}).get('Manufacturer Part'))

gen_lcsc = {k: v[5] for k, v in d['parts'].items()}
print('designators in CPL', len(cpl), 'in BOM', len(bom), 'parts in design', len(d['parts']))
cpl_names = set()
for row in cpl:
    dsg = row['Designator']; ref = REN.get(dsg, dsg); cpl_names.add(ref)
    X = float(row['Mid X'].rstrip('mm')); Y = float(row['Mid Y'].rstrip('mm')); rot = float(row['Rotation'])
    lc = bom.get(dsg, ('?',))[0]
    if gen_lcsc.get(ref) != lc:
        print('LCSC MISMATCH', dsg, ref, 'BOM', lc, 'gen', gen_lcsc.get(ref))
    part = d['parts'][ref]
    dx, dy = X - part[1], Y - (part[2] - YC)
    rd = (rot - part[3]) % 360
    e = eda(lc)
    bp = bypart[ref]
    if e is None:
        cx = sum(p['x'] for p in bp) / len(bp); cy = sum(p['y'] for p in bp) / len(bp)
        print(f'{dsg:5s} {ref:6s} {lc:10s} NO EDA DATA; board pad centroid offset from CPL ({cx - X:+.3f},{cy - Y:+.3f}); pads', [(p['pin'], round(p['x'], 3), round(p['y'], 3), round(p['w'], 2), round(p['h'], 2)) for p in bp])
        continue
    a = math.radians(rot)
    worst = 0; bad = []
    used = set()
    for ep in e['pads']:
        ex = X + ep['x'] * math.cos(a) - ep['y'] * math.sin(a)
        ey = Y + ep['x'] * math.sin(a) + ep['y'] * math.cos(a)
        cands = [p for p in bp if p['pin'] == 'pin' + ep['num']]
        if not cands:
            bad.append(f"eda pad {ep['num']} has no board pad"); continue
        p = min(cands, key=lambda p: math.hypot(p['x'] - ex, p['y'] - ey))
        err = math.hypot(p['x'] - ex, p['y'] - ey)
        # size check: eda w/h rotated by pad rot + placement rot
        tr = (rot + ep['rot']) % 180
        ew, eh = (ep['w'], ep['h']) if abs(tr) < 1 or abs(tr - 180) < 1 else (ep['h'], ep['w'])
        bw, bh = (p['w'], p['h']) if p['rot'] in (0, 180) else (p['h'], p['w'])
        if err > 0.05:
            bad.append(f"pad {ep['num']} off by {err:.3f} (eda->({ex:.3f},{ey:.3f}) board ({p['x']:.3f},{p['y']:.3f}))")
        if ep['shape'] != 'POLYGON' and (abs(ew - bw) > 0.05 or abs(eh - bh) > 0.05):
            bad.append(f"pad {ep['num']} size eda {ew:.2f}x{eh:.2f} board {bw:.2f}x{bh:.2f}")
        worst = max(worst, err); used.add(p['pin'])
    extra = sorted({p['pin'] for p in bp} - {'pin' + ep['num'] for ep in e['pads']})
    print(f'{dsg:5s} {ref:6s} {lc:10s} rot {rot:5.0f} dXY({dx:+.2f},{dy:+.2f}) drot {rd:3.0f} edapads {len(e["pads"]):2d} boardpads {len(bp):2d} worst {worst:.3f} pkg {e["pkg"]} stock {e["stock"]} {e["cls"]}', ('EXTRA board pads ' + str(extra)) if extra else '')
    for b in bad[:6]: print('      ', b)
missing = set(d['parts']) - cpl_names
print('design parts missing from CPL:', missing)
print('BOM designators not in CPL:', set(bom) - {r['Designator'] for r in cpl})
