"""Silkscreen dithering bench.

Takes a photo, crops it to a W x H mm panel, renders it with several halftoning methods, runs each through a
silkscreen print model (white ink on green mask: features thinner than MIN_FEAT vanish, ink spreads by SPREAD),
and lays the printed results side by side. Error = mean absolute difference between the printed result and the
source, both blurred to viewing scale (BLUR mm), so methods that survive printing score better.
Usage: python3 bench.py photo.jpg out.png [crop x0 y0 x1 y1]
"""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy import ndimage

import os as _os
W_MM, H_MM = float(_os.environ.get("W_MM", 14.4)), float(_os.environ.get("H_MM", 20.0))
PX = 40                      # render resolution, px per mm
MIN_FEAT, SPREAD, BLUR = 0.15, 0.03, 0.25

src_path, out_path = sys.argv[1:3]
img = Image.open(src_path).convert("L")
if len(sys.argv) >= 7:
    img = img.crop(tuple(int(v) for v in sys.argv[3:7]))
# crop to panel aspect (centred)
w, h = img.size
target = W_MM / H_MM
if w / h > target:
    nw = int(h * target); img = img.crop(((w - nw) // 2, 0, (w - nw) // 2 + nw, h))
else:
    nh = int(w / target); img = img.crop((0, (h - nh) // 2, w, (h - nh) // 2 + nh))
ORIG = img.copy()                     # untouched crop: shown as the reference and scored against
img = ImageOps.autocontrast(img, cutoff=1)
import os
CLAHE = float(os.environ.get("CLAHE", "0"))
if CLAHE:
    from skimage import exposure
    a = np.asarray(img, dtype=float) / 255.0
    a = exposure.equalize_adapthist(a, kernel_size=max(8, a.shape[1] // 4), clip_limit=CLAHE)
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
EDGE = float(os.environ.get("EDGE", "0"))
if EDGE:
    a = np.asarray(img, dtype=float) / 255.0
    s = a.shape[1] / (W_MM / 0.3)          # ~0.3 mm in source pixels
    dog = ndimage.gaussian_filter(a, s) - ndimage.gaussian_filter(a, 3 * s)
    a = np.clip(a + EDGE * np.minimum(dog, 0) * 2.5 + 0.3 * EDGE * np.maximum(dog, 0), 0, 1)
    img = Image.fromarray((a * 255).astype(np.uint8))


def grey_at(pitch):
    n_w, n_h = int(round(W_MM / pitch)), int(round(H_MM / pitch))
    return np.asarray(img.resize((n_w, n_h), Image.LANCZOS), dtype=float) / 255.0


def unsharp(a, sigma_px, amt):
    return np.clip(a + amt * (a - ndimage.gaussian_filter(a, sigma_px)), 0, 1)


REF = np.asarray(img.resize((int(W_MM * PX), int(H_MM * PX)), Image.LANCZOS), dtype=float) / 255.0   # processed: drives the screens
TRUE = np.asarray(ORIG.resize((int(W_MM * PX), int(H_MM * PX)), Image.LANCZOS), dtype=float) / 255.0  # untouched


# ------------------------------------------------------------------ error diffusion family
KERNELS = {
    "floyd": [(1, 0, 7), (-1, 1, 3), (0, 1, 5), (1, 1, 1)],
    "atkinson": [(1, 0, 1), (2, 0, 1), (-1, 1, 1), (0, 1, 1), (1, 1, 1), (0, 2, 1)],
    "sierra_lite": [(1, 0, 2), (-1, 1, 1), (0, 1, 1)],
    "stucki": [(1, 0, 8), (2, 0, 4), (-2, 1, 2), (-1, 1, 4), (0, 1, 8), (1, 1, 4), (2, 1, 2), (-2, 2, 1), (-1, 2, 2), (0, 2, 4), (1, 2, 2), (2, 2, 1)],
    "jjn": [(1, 0, 7), (2, 0, 5), (-2, 1, 3), (-1, 1, 5), (0, 1, 7), (1, 1, 5), (2, 1, 3), (-2, 2, 1), (-1, 2, 3), (0, 2, 5), (1, 2, 3), (2, 2, 1)],
}
DIV = {"floyd": 16, "atkinson": 8, "jjn": 48, "sierra_lite": 4, "stucki": 42}


def error_diffuse(a, kernel, strength=1.0, serpentine=True, hysteresis=0.0, jitter=0.0):
    """hysteresis > 0 = Levien output-dependent feedback (green noise): pixels lean towards their already-set
    neighbours, so dots clump into clusters that print reliably."""
    a = a.copy(); h, w = a.shape; out = np.zeros_like(a)
    thr = 0.5 + jitter * (np.random.default_rng(1).random((h, w)) - 0.5)
    K, D = KERNELS[kernel], DIV[kernel]
    for y in range(h):
        rev = serpentine and (y % 2 == 1)
        xs = range(w - 1, -1, -1) if rev else range(w)
        for x in xs:
            v = a[y, x]
            if hysteresis:
                nb = 0.0
                for dx, dy, wgt in ((-1, 0, 1), (0, -1, 2), (-1, -1, 1), (1, -1, 1), (-2, 0, 1)):
                    xx, yy = (x - dx if rev else x + dx), y + dy
                    if 0 <= xx < w and 0 <= yy < h and (dy < 0 or True):
                        nb += wgt * (out[yy, xx] - 0.5)
                v_t = v + hysteresis * nb / 6.0
            else:
                v_t = v
            o = 1.0 if v_t >= thr[y, x] else 0.0
            out[y, x] = o
            e = (v - o) * strength / D
            for dx, dy, wgt in K:
                xx = x - dx if rev else x + dx
                yy = y + dy
                if 0 <= xx < w and yy < h:
                    a[yy, xx] += e * wgt
    return out


def bits_to_ink(bits, pitch):
    k = int(round(pitch * PX))
    ink = np.kron(bits, np.ones((k, k))) > 0.5
    out = np.zeros(REF.shape, bool)
    hh, ww = min(out.shape[0], ink.shape[0]), min(out.shape[1], ink.shape[1])
    out[:hh, :ww] = ink[:hh, :ww]
    return out


# ------------------------------------------------------------------ screens drawn directly at render resolution
def coords():
    yy, xx = np.mgrid[0:int(H_MM * PX), 0:int(W_MM * PX)]
    return xx / PX, yy / PX


def am_screen(period=0.42, angle=45):
    """clustered round dots on a rotated grid, dot area = tone (min dot MIN_FEAT, merges in highlights)"""
    x, y = coords(); t = np.radians(angle)
    u = (x * np.cos(t) + y * np.sin(t)) / period; v = (-x * np.sin(t) + y * np.cos(t)) / period
    du, dv = (u - np.round(u)) * period, (v - np.round(v)) * period
    d = np.hypot(du, dv)
    tone = REF
    r = period * np.sqrt(np.clip(tone, 0, 1) / np.pi) * 1.13
    r = np.where(r < MIN_FEAT / 2, 0, r)
    return d <= r


def line_screen(period=0.34, angle=-30, wave=0.0):
    """engraving-style lines whose width follows the tone (min width MIN_FEAT)"""
    x, y = coords(); t = np.radians(angle)
    v = (-x * np.sin(t) + y * np.cos(t))
    if wave:
        v = v + wave * np.sin(2 * np.pi * (x * np.cos(t) + y * np.sin(t)) / 3.0)
    dv = np.abs((v / period - np.round(v / period)) * period)
    width = np.clip(REF, 0, 1) * period
    width = np.where(width < MIN_FEAT, 0, width)
    return dv <= width / 2


def wavy2(period=0.36, angle=0, wave=0.10, wavelen=3.0, bend=0.0, dash=0.6, detail=0.6):
    """Wavy line screen with an extended tone range:
    - line width follows the tone; where it would print thinner than MIN_FEAT the line stays MIN_FEAT wide but is
      broken into dashes (dash length = tone), so dark tones still shade instead of vanishing;
    - where the gap between lines would be narrower than MIN_FEAT the lines merge into solid ink (light tones);
    - bend: lines are pushed sideways by the local brightness, so they swerve around features (engraving look);
    - detail: unsharp mask on the tone before screening."""
    x, y = coords(); t = np.radians(angle)
    u = x * np.cos(t) + y * np.sin(t)
    tone = np.clip(REF, 0, 1)
    if detail:
        tone = np.clip(tone + detail * (tone - ndimage.gaussian_filter(tone, 0.5 * PX)), 0, 1)
    v = (-x * np.sin(t) + y * np.cos(t)) + wave * np.sin(2 * np.pi * u / wavelen) + bend * period * (ndimage.gaussian_filter(tone, 0.15 * PX) - 0.5)
    n = np.round(v / period)
    dv = np.abs(v - n * period)
    width = tone * period
    gap = period - width
    phase = ((u / dash) + 0.618 * n) % 1.0
    # dark tones: line would be thinner than printable -> MIN_FEAT-wide dashes, dash length carries the tone
    duty = np.clip(width / MIN_FEAT, 0, 1)
    line_w = np.clip(width, MIN_FEAT, period - MIN_FEAT)
    on = (dv <= line_w / 2) & ((duty >= 1) | (phase < duty)) & (width >= 0.02)
    # light tones: the gap would be thinner than printable -> keep MIN_FEAT-wide gaps but break them into dashes,
    # so the face keeps its shading instead of going solid
    gduty = np.clip(gap / MIN_FEAT, 0, 1)
    light = gap < MIN_FEAT
    gphase = ((u / dash) + 0.618 * n + 0.5) % 1.0
    in_gap = dv > (period - MIN_FEAT) / 2
    on = np.where(light, ~(in_gap & (gphase < gduty)) | (gap < 0.02), on)
    return on


def contour_lines(levels=7):
    """posterised flat tones, like cel shading: solid regions only (prints cleanest)"""
    q = np.floor(ndimage.gaussian_filter(REF, 3) * levels) / (levels - 1)
    x, y = coords()
    # mid tones as fine line hatching, light = solid ink, dark = bare
    hatch = (np.abs(((x + y) / 0.36) % 1 - 0.5) < 0.5 * q)
    return np.where(q > 0.8, True, np.where(q < 0.2, False, hatch))


# ------------------------------------------------------------------ print model
def disk(r):
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    return xx ** 2 + yy ** 2 <= r * r


def printed(ink):
    ink = ndimage.binary_opening(ink, structure=disk(max(1, int((MIN_FEAT * PX - 1) // 2))))   # removes anything narrower than ~MIN_FEAT
    ink = ndimage.binary_dilation(ink, structure=disk(max(1, int(round(SPREAD * PX)))))
    return ink


def score(ink):
    s = BLUR * PX
    return float(np.mean(np.abs(ndimage.gaussian_filter(ink.astype(float), s) - ndimage.gaussian_filter(TRUE, s))))


BOARD = None
if os.environ.get("BOARD"):
    import json as _json
    from shapely.geometry import shape as _shape, Point as _Pt
    from matplotlib.path import Path as _Path
    _bd = os.environ["BOARD"]                      # board dir; box = landscape image box, viewer frame
    _area = _shape(_json.load(open(_bd + "/art/art_area.json")))
    _cj = _json.load(open(_bd + "/out/final.circuit.json"))
    Y0, X_TOP = float(os.environ.get("BOX_U0", -19.75)), float(os.environ.get("BOX_VTOP", 7.2))
    hh, ww = int(H_MM * PX), int(W_MM * PX)
    yy, xx = np.mgrid[0:hh, 0:ww]
    by = Y0 + (xx + 0.5) / PX; bx = X_TOP - (yy + 0.5) / PX     # panel pixel -> board (x, y)
    pts = np.stack([bx.ravel(), by.ravel()], 1)
    allowed = np.zeros(hh * ww, bool)
    for poly in getattr(_area, "geoms", [_area]):
        m = _Path(np.asarray(poly.exterior.coords)).contains_points(pts)
        for ring in poly.interiors:
            m &= ~_Path(np.asarray(ring.coords)).contains_points(pts)
        allowed |= m
    allowed = allowed.reshape(hh, ww)
    holes, rings = np.zeros((hh, ww), bool), np.zeros((hh, ww), bool)
    for e in _cj:
        if e["type"] == "pcb_via":
            d2 = (bx - e["x"]) ** 2 + (by - e["y"]) ** 2
            rings |= d2 <= (e["outer_diameter"] / 2) ** 2; holes |= d2 <= (e["hole_diameter"] / 2) ** 2
    BOARD = (allowed, rings, holes)

def to_rgb(ink):
    g = np.zeros(ink.shape + (3,), np.uint8); g[:] = (40, 92, 52)
    if BOARD is not None:
        allowed, rings, holes = BOARD
        ink = ink & allowed
        g[ink] = (236, 236, 226); g[rings] = (52, 110, 62); g[holes] = (30, 30, 30)
        return Image.fromarray(g)
    g[ink] = (236, 236, 226)
    return Image.fromarray(g)


def tone(a, gamma):
    return np.clip(a, 0, 1) ** gamma

def screen_ref(gamma):
    global REF
    return tone(REF0, gamma)

REF0 = REF.copy()
g15 = unsharp(grey_at(0.15), 1.0, 0.6)
g075 = unsharp(grey_at(0.075), 2.0, 0.6)
METHODS = [
    ("Atkinson 24% (your PixelSynth look), 0.15 mm", lambda gm: bits_to_ink(error_diffuse(tone(g15, gm), "atkinson", 0.24), 0.15)),
    ("Atkinson 100%, 0.15 mm", lambda gm: bits_to_ink(error_diffuse(tone(g15, gm), "atkinson", 1.0), 0.15)),
    ("Floyd-Steinberg serpentine, 0.15 mm", lambda gm: bits_to_ink(error_diffuse(tone(g15, gm), "floyd"), 0.15)),
    ("Green-noise ED (clustered dots), 0.075 mm grid", lambda gm: bits_to_ink(error_diffuse(tone(g075, gm), "jjn", 1.0, hysteresis=0.8), 0.075)),
]
def with_ref(fn):
    def run(gm):
        global REF
        saved = REF; REF = tone(REF0, gm)
        try:
            return fn()
        finally:
            REF = saved
    return run
METHODS += [
    ("AM round-dot screen 0.42 mm, 45 deg", with_ref(lambda: am_screen())),
    ("Engraving line screen 0.34 mm", with_ref(lambda: line_screen())),
    ("Wavy line screen 0.34 mm", with_ref(lambda: line_screen(wave=0.12))),
    ("Wavy v3 0.36 mm, -30 deg, dashes + merge", with_ref(lambda: wavy2(angle=-30, wave=0.12, dash=0.9))),
    ("Wavy v3 0.36 mm, -30 deg + bend", with_ref(lambda: wavy2(angle=-30, wave=0.12, dash=0.9, bend=1.2))),
    ("Wavy v3 0.42 mm, -30 deg + bend", with_ref(lambda: wavy2(period=0.42, angle=-30, wave=0.14, dash=0.9, bend=1.2))),
    ("Wavy v3 0.42 mm, -30 deg + strong bend", with_ref(lambda: wavy2(period=0.42, angle=-30, wave=0.14, dash=0.9, bend=2.5))),
]
def ed(kernel, pitch=0.15, sharp=0.6, strength=1.0, serp=True, jitter=0.0):
    g = unsharp(grey_at(pitch), 0.15 / pitch, sharp) if sharp else grey_at(pitch)
    return lambda gm: bits_to_ink(error_diffuse(tone(g, gm), kernel, strength, serp, jitter=jitter), pitch)
if os.environ.get("VARS"):
    METHODS = [
        ("A1 Atkinson 0.15 mm (previous)", ed("atkinson")),
        ("A2 Atkinson 0.15, no sharpening", ed("atkinson", sharp=0)),
        ("A3 Atkinson 0.15, strong sharpening", ed("atkinson", sharp=1.5)),
        ("A4 Atkinson 0.15, 75% diffusion", ed("atkinson", strength=0.75)),
        ("A5 Atkinson 0.15, 50% diffusion", ed("atkinson", strength=0.5)),
        ("A6 Atkinson 0.20 mm pixels", ed("atkinson", pitch=0.2)),
        ("A7 Atkinson 0.25 mm pixels", ed("atkinson", pitch=0.25)),
        ("F1 Floyd-Steinberg 0.15 mm (previous)", ed("floyd")),
        ("F2 F-S 0.15, no sharpening", ed("floyd", sharp=0)),
        ("F3 F-S 0.15, strong sharpening", ed("floyd", sharp=1.5)),
        ("F4 F-S 0.15, one direction (classic)", ed("floyd", serp=False)),
        ("F5 F-S 0.15, threshold jitter", ed("floyd", jitter=0.3)),
        ("F6 F-S 0.20 mm pixels", ed("floyd", pitch=0.2)),
        ("F7 F-S 0.25 mm pixels", ed("floyd", pitch=0.25)),
        ("S1 Stucki 0.15 (smoother F-S)", ed("stucki")),
    ]
if os.environ.get("ONLY"):
    METHODS = [m for m in METHODS if m[0].startswith(tuple(os.environ["ONLY"].split("|")))]
methods = []
for name, fn in METHODS:
    best = None
    for gm in (0.55, 0.7, 0.85, 1.0, 1.25, 1.5, 1.8, 2.2):
        p = printed(fn(gm)); s = score(p)
        if best is None or s < best[0]:
            best = (s, gm, p)
    methods.append((f"{name}, tone gamma {best[1]}", best[2], best[0]))
tiles = [("Original photo (untouched crop)", ORIG.convert("RGB").resize((int(W_MM * PX), int(H_MM * PX)), Image.LANCZOS), None)]
for name, p, s in methods:
    tiles.append((name, to_rgb(p), s))

tw, th = tiles[0][1].size
cols = 4
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (tw + 24) + 24, rows * (th + 70) + 20), "white")
d = ImageDraw.Draw(sheet)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
except Exception:
    f = None
for i, (name, im, sc) in enumerate(tiles):
    cx, cy = 24 + (i % cols) * (tw + 24), 20 + (i // cols) * (th + 70)
    sheet.paste(im, (cx, cy + 46))
    d.text((cx, cy), name, fill="black", font=f)
    if sc is not None:
        d.text((cx, cy + 22), f"tone error after printing: {sc:.3f}", fill="#444", font=f)
if os.environ.get("ZOOM"):
    zx0, zy0, zx1, zy1 = [float(v) for v in os.environ["ZOOM"].split(",")]   # fractions of the panel
    zs = []
    for name, im, sc in tiles:
        c = im.crop((int(zx0 * tw), int(zy0 * th), int(zx1 * tw), int(zy1 * th)))
        zs.append(c.resize((tw, int(c.height * tw / c.width)), Image.NEAREST))
    zh = zs[0].height
    s2 = Image.new("RGB", (sheet.width, sheet.height + rows * (zh + 20)), "white"); s2.paste(sheet, (0, 0))
    for i, z in enumerate(zs):
        s2.paste(z, (24 + (i % cols) * (tw + 24), sheet.height + (i // cols) * (zh + 20)))
    sheet = s2
sheet.save(out_path)
print(sheet.size, [(n, round(s, 3)) for n, _, s in tiles if s is not None])
