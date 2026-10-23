"""Move one via (and the trace vertices that end on it) to the nearest spot that keeps >=0.15 mm copper clearance to
other nets on both layers and >=0.50 mm drill-to-drill. Usage: viafix.py in.json out.json x y"""
import json, sys, itertools, math
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
src, dst, vx, vy = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
d = json.load(open(src))
via = next(e for e in d if e['type'] == 'pcb_via' and abs(e['x'] - vx) < 0.02 and abs(e['y'] - vy) < 0.02)
net = via['net_name']
nets = {e['source_net_id']: e['name'] for e in d if e['type'] == 'source_net'}
spn = {}
for t in d:
    if t['type'] == 'source_trace':
        for sp in t.get('connected_source_port_ids', []):
            for sn in t.get('connected_source_net_ids', []): spn.setdefault(sp, nets.get(sn))
pp = {e['pcb_port_id']: e['source_port_id'] for e in d if e['type'] == 'pcb_port'}
obs = {'top': [], 'bottom': []}; holes = []
for e in d:
    t = e['type']
    if t == 'pcb_trace':
        if e.get('net_name') == net: continue
        for p, q in zip(e['route'], e['route'][1:]):
            if p.get('layer') == q.get('layer') and p.get('layer') in obs:
                obs[p['layer']].append(LineString([(p['x'], p['y']), (q['x'], q['y'])]).buffer(p['width'] / 2))
    elif t == 'pcb_via' and e is not via:
        holes.append((e['x'], e['y'], e['hole_diameter'] / 2))
        if e.get('net_name') != net:
            for l in obs: obs[l].append(Point(e['x'], e['y']).buffer(e['outer_diameter'] / 2))
    elif t == 'pcb_smtpad':
        if spn.get(pp.get(e.get('pcb_port_id'))) == net: continue
        g = Point(e['x'], e['y']).buffer(e['radius']) if e['shape'] == 'circle' else box(e['x'] - e['width'] / 2, e['y'] - e['height'] / 2, e['x'] + e['width'] / 2, e['y'] + e['height'] / 2)
        obs[e['layer']].append(g)
    elif t in ('pcb_plated_hole', 'pcb_hole'):
        r = (e.get('hole_diameter') or min(e.get('hole_width', 1), e.get('hole_height', 1))) / 2
        holes.append((e['x'], e['y'], r))
O = {l: unary_union(v) for l, v in obs.items()}
# own-net trace segments that end on the via move with it
ends = []
for e in d:
    if e['type'] == 'pcb_trace' and e.get('net_name') == net:
        for i in (0, len(e['route']) - 1):
            p = e['route'][i]
            if abs(p['x'] - via['x']) < 0.02 and abs(p['y'] - via['y']) < 0.02: ends.append((e, i))
def ok(x, y):
    pad = Point(x, y).buffer(0.3)
    if any(pad.distance(O[l]) < 0.15 for l in O): return False
    for e, i in ends:   # moved segment must also clear other nets
        r = e['route']; j = 1 if i == 0 else len(r) - 2
        seg = LineString([(x, y), (r[j]['x'], r[j]['y'])]).buffer(r[i]['width'] / 2)
        if seg.distance(O[r[i]['layer']]) < 0.15: return False
    return all(math.hypot(x - hx, y - hy) - hr - 0.15 >= 0.5 for hx, hy, hr in holes)
best = None
for dx, dy in itertools.product([k * 0.02 for k in range(-15, 16)], repeat=2):
    x, y = via['x'] + dx, via['y'] + dy
    if ok(x, y):
        dd = math.hypot(dx, dy)
        if best is None or dd < best[0]: best = (dd, x, y)
assert best, "no legal spot within 0.3 mm"
_, x, y = best
for e, i in ends: e['route'][i]['x'], e['route'][i]['y'] = round(x, 4), round(y, 4)
via['x'], via['y'] = round(x, 4), round(y, 4)
json.dump(d, open(dst, 'w'))
print(f"moved {net} via by {best[0]:.3f} mm to ({x:.3f}, {y:.3f}); {len(ends)} trace ends followed")
