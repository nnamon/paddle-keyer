"""Minimal independent Gerber/Excellon reader -> shapely geometry (handles LPD/LPC, G36 regions, C/R/VERTPILL/HORZPILL)."""
import re
from shapely.geometry import Point, Polygon, LineString, box, MultiPolygon
from shapely.ops import unary_union
from shapely import affinity

def ap_shape(ap):
    kind, p = ap
    if kind == 'C':
        return Point(0, 0).buffer(p[0] / 2, 64)
    if kind == 'R':
        return box(-p[0] / 2, -p[1] / 2, p[0] / 2, p[1] / 2)
    if kind == 'O':
        w, h = p[0], p[1]
        if w >= h:
            return LineString([(-(w - h) / 2, 0), ((w - h) / 2, 0)]).buffer(h / 2, 64) if w > h else Point(0, 0).buffer(w / 2, 64)
        return LineString([(0, -(h - w) / 2), (0, (h - w) / 2)]).buffer(w / 2, 64)
    if kind == 'VERTPILL':
        w, h, d, off = p
        return unary_union([box(-w / 2, -(h - d) / 2, w / 2, (h - d) / 2), Point(0, -off).buffer(d / 2, 64), Point(0, off).buffer(d / 2, 64)])
    if kind == 'HORZPILL':
        w, h, d, off = p
        return unary_union([box(-(w - d) / 2, -h / 2, (w - d) / 2, h / 2), Point(-off, 0).buffer(d / 2, 64), Point(off, 0).buffer(d / 2, 64)])
    raise ValueError(kind)


def parse_gerber(path, return_items=False):
    txt = open(path).read()
    # split into statements; extended commands %...%
    toks = re.findall(r'%[^%]*%|[^*%]+\*', txt)
    aps = {}
    cur = None
    x = y = 0.0
    pol = 'D'
    region = False
    rpts = []
    items = []  # (polarity, geom, kind, aperture)
    fx = (4, 6)
    def num(s):
        return int(s) / 10 ** fx[1]
    for t in toks:
        t = t.strip()
        if t.startswith('%'):
            body = t.strip('%')
            for c in body.split('*'):
                c = c.strip()
                if c.startswith('FSLA'):
                    m = re.match(r'FSLAX(\d)(\d)Y(\d)(\d)', c); fx = (int(m.group(1)), int(m.group(2)))
                elif c.startswith('MO'):
                    assert c == 'MOMM', c
                elif c.startswith('AD'):
                    m = re.match(r'ADD(\d+)([A-Za-z_]+),?(.*)', c)
                    code, kind, ps = int(m.group(1)), m.group(2), m.group(3)
                    aps[code] = (kind, [float(v) for v in ps.split('X')] if ps else [])
                elif c.startswith('LP'):
                    pol = c[2]
            continue
        c = t.rstrip('*').strip()
        if not c or c.startswith('G04') or c.startswith('0 ') or c == 'M02':
            continue
        if c in ('G01', 'G75'):
            continue
        if c == 'G36':
            region = True; rpts = []; continue
        if c == 'G37':
            if len(rpts) >= 3:
                items.append((pol, Polygon(rpts).buffer(0), 'region', None))
            region = False; rpts = []; continue
        m = re.match(r'^(?:G01)?D(\d+)$', c)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1)); continue
        m = re.match(r'^(?:G01)?(?:X(-?\d+))?(?:Y(-?\d+))?D0([123])$', c)
        if m:
            nx = num(m.group(1)) if m.group(1) is not None else x
            ny = num(m.group(2)) if m.group(2) is not None else y
            op = m.group(3)
            if region:
                if op == '2':
                    if len(rpts) >= 3:
                        items.append((pol, Polygon(rpts).buffer(0), 'region', None))
                    rpts = [(nx, ny)]
                elif op == '1':
                    if not rpts: rpts = [(x, y)]
                    rpts.append((nx, ny))
            else:
                if op == '3':
                    items.append((pol, affinity.translate(ap_shape(aps[cur]), nx, ny), 'flash', (cur, aps[cur], nx, ny)))
                elif op == '1':
                    kind, p = aps[cur]
                    if kind == 'C':
                        g = LineString([(x, y), (nx, ny)]).buffer(p[0] / 2, 32) if (x, y) != (nx, ny) else Point(x, y).buffer(p[0] / 2, 32)
                    else:  # rectangular stroke: minkowski approx via convex hull of the two placements
                        s = ap_shape(aps[cur])
                        g = unary_union([affinity.translate(s, x, y), affinity.translate(s, nx, ny)]).convex_hull
                    items.append((pol, g, 'draw', (cur, aps[cur], x, y, nx, ny)))
            x, y = nx, ny
            continue
        raise ValueError(f'{path}: unhandled {c!r}')
    if return_items:
        return items
    return compose(items)


def compose(items):
    geom = Polygon()
    batch = []
    bpol = None
    def flush():
        nonlocal geom
        if not batch: return
        u = unary_union(batch)
        geom = geom.union(u) if bpol == 'D' else geom.difference(u)
    for pol, g, *_ in items:
        if pol != bpol:
            flush(); batch = []; bpol = pol
        batch.append(g)
    flush()
    return geom


def parse_drill(path):
    holes = []
    tools = {}
    cur = None
    last = None
    for line in open(path):
        line = line.strip()
        if not line or line.startswith(';'):
            continue
        m = re.match(r'^T(\d+)C([\d.]+)$', line)
        if m:
            tools[int(m.group(1))] = float(m.group(2)); continue
        m = re.match(r'^T(\d+)$', line)
        if m:
            cur = int(m.group(1)); continue
        m = re.match(r'^G85X(-?[\d.]+)Y(-?[\d.]+)$', line)
        if m:
            hx, hy, d = holes.pop()
            holes.append(((hx, hy), (float(m.group(1)), float(m.group(2))), d)); continue
        m = re.match(r'^X(-?[\d.]+)Y(-?[\d.]+)$', line)
        if m:
            holes.append((float(m.group(1)), float(m.group(2)), tools[cur])); continue
    out = []
    for h in holes:
        if isinstance(h[0], tuple):
            (a, b, d) = h
            out.append(dict(kind='slot', p0=a, p1=b, d=d, geom=LineString([a, b]).buffer(d / 2, 64)))
        else:
            out.append(dict(kind='hole', p0=(h[0], h[1]), d=h[2], geom=Point(h[0], h[1]).buffer(h[2] / 2, 64)))
    return out
