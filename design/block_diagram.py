"""Block diagram for the paddle keyer. Usage: python3 block_diagram.py relay|switch out.svg
The same script serves both boards; only the mode-select block and the mode table differ."""
import os, sys

VARIANT, OUT = sys.argv[1], sys.argv[2]
RELAY = VARIANT == "relay"
VER = "0.2.1a" if RELAY else open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "VERSION")).read().strip()
W, H = 1500, 820
o = []


def box(x, y, w, h, title, sub="", fill="#eef3fb", stroke="#3b5b8c"):
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')
    o.append(f'<text x="{x+w/2}" y="{y+26}" text-anchor="middle" font-size="17" font-weight="700" fill="#1d2b44">{title}</text>')
    for i, line in enumerate(sub.split("\n") if sub else []):
        o.append(f'<text x="{x+w/2}" y="{y+48+i*18}" text-anchor="middle" font-size="13" fill="#3a4658">{line}</text>')


def line(pts, color="#333", w=2.2, label=None, lx=None, ly=None):
    p = " ".join(f"{x},{y}" for x, y in pts)
    o.append(f'<polyline points="{p}" fill="none" stroke="{color}" stroke-width="{w}" marker-end="url(#a)"/>')
    if label:
        o.append(f'<text x="{lx}" y="{ly}" font-size="13" fill="{color}">{label}</text>')


o.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Helvetica, Arial, sans-serif">')
o.append('<defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#333"/></marker></defs>')
o.append(f'<rect width="{W}" height="{H}" fill="white"/>')
o.append(f'<text x="30" y="40" font-size="24" font-weight="700" fill="#1d2b44">9V1NE paddle keyer v{VER} block diagram</text>')
if RELAY:
    sub = "One USB-C port. 5 V present (PC or power bank): the relay pulls in and USB D+/D− go to the RP2040. No 5 V (Quansheng radio): the relay rests and the paddle is wired straight to D+/D−."
else:
    sub = "One USB-C port. Slide switch on PC: USB D+/D− go to the RP2040. Slide switch on RADIO: the paddle reaches D+/D− through ferrite beads, with no power needed."
o.append(f'<text x="30" y="66" font-size="14" fill="#555">{sub}</text>')

box(30, 120, 220, 150, "USB-C (female)", "SHOU HAN 16P C2765186\nCC1/CC2: 5.1 k to GND\nD+ and D− pads bridged")
if RELAY:
    box(360, 120, 260, 150, "DPDT relay K1", "Omron G6K-2F-Y 5 V (C47190)\ncoil from VBUS\nD2 1N4148W clamp")
else:
    box(360, 120, 260, 150, "DPDT slide switch K1", "SHOU HAN MST22D18G2 (C431544)\nset by hand:\nRADIO or PC")
box(760, 90, 330, 210, "RP2040", "W25Q32 flash · 12 MHz crystal\nXC6206 3.3 V LDO\nGP0 dit · GP1 dah\nGP2 buzzer (PWM) · GP3 tone · GP4 PTT\nGP18 fish touch key\nGP25 status LED", fill="#eefaf0", stroke="#3c8c55")
box(360, 420, 260, 140, "Paddle jack (3.5 mm)", "CUI SJ-3524-SMT\ntip = dit · ring = dah\nsleeve → FB3 bead → GND", fill="#fdf3e6", stroke="#b0772a")
box(760, 420, 330, 140, "Isolation (2× 2N7002)", "gates on 3.3 V:\nunpowered → paddle lines isolated,\nradio's lines not loaded", fill="#f5f0fb", stroke="#6b4c9a")
box(1190, 90, 270, 110, "Buzzer (sidetone)", "KLJ-5018 5 × 5 mm\nAO3400A + 2 × 10 Ω from 5 V")
box(1190, 230, 270, 110, "MCW out (bottom pads)", "47 k / 1 k divider + 1 µF → TONE\nAO3400A → PTT · GND\n(off by default)")
box(1190, 370, 270, 110, "LED, BOOT, touch key", "LED on GP25 · BOOT button on QSPI_SS\nfish on the back → 20 k → GP18\n(touch key off by default)")

line([(250, 175), (360, 175)], label="D+ / D− (common)", lx=258, ly=165)
if RELAY:
    line([(250, 235), (300, 235), (300, 300), (490, 300), (490, 270)], color="#a33", label="VBUS → coil", lx=310, ly=318)
line([(620, 165), (760, 165)], color="#33a", label=("NO: PC mode" if RELAY else "PC side") + " → 22 Ω → USB", lx=628, ly=155)
line([(250, 255), (330, 255), (330, 340), (925, 340), (925, 300)], color="#a33", label="VBUS → 3.3 V LDO → RP2040", lx=640, ly=332)
line([(560, 270), (560, 420)], color="#b0772a", label=("NC: radio mode" if RELAY else "RADIO side"), lx=568, ly=380)
o.append('<text x="568" y="398" font-size="13" fill="#b0772a">(FB1/FB2 beads, no capacitors)</text>')
line([(620, 490), (760, 490)], label="tip / ring", lx=650, ly=480)
line([(925, 420), (925, 300)], color="#6b4c9a", label="GP0 / GP1", lx=935, ly=400)
line([(1090, 145), (1190, 145)]); line([(1090, 255), (1190, 285)]); line([(1090, 280), (1190, 425)])

o.append('<text x="30" y="640" font-size="16" font-weight="700" fill="#1d2b44">Modes</text>')
if RELAY:
    rows = [("Plugged into", "Power", "What it does"),
            ("PC (USB-C cable)", "PC 5 V", "Relay in. USB keyboard (Left Ctrl = dit, Right Ctrl = dah) for VBand · MIDI for Vail · buzzer sidetone · config page"),
            ("Quansheng (C-to-C data cable)", "none needed", "Relay at rest. Paddle passed straight to D+/D−, like the v1.0.0 adapter. The radio makes the sidetone"),
            ("USB power bank", "power bank", "Relay in. Practice oscillator: built-in iambic keyer → buzzer (and MCW tone + PTT if turned on)")]
else:
    rows = [("Plugged into", "Switch", "What it does"),
            ("PC (USB-C cable)", "PC", "USB keyboard (Left Ctrl = dit, Right Ctrl = dah) for VBand · MIDI for Vail · buzzer sidetone · config page"),
            ("Quansheng (C-to-C data cable)", "RADIO", "Paddle passed to D+/D− through beads, adding almost no capacitance (see README). The radio makes the sidetone"),
            ("USB power bank", "PC", "Practice oscillator: built-in iambic keyer → buzzer (and MCW tone + PTT if turned on)")]
for i, r in enumerate(rows):
    y = 670 + i * 30
    wgt = "700" if i == 0 else "400"
    for x, t in zip((30, 300, 450), r):
        o.append(f'<text x="{x}" y="{y}" font-size="14" font-weight="{wgt}" fill="#222">{t}</text>')
o.append("</svg>")
open(OUT, "w").write("\n".join(o))
