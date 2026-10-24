"""v0.0.2 keyer adapter board: RP2040 USB keyboard/MIDI paddle adapter + practice oscillator.

Straight stick, all parts on top. Board x -6.5..6.5, y 0..L.
y = 0 end: 3.5 mm paddle jack (plug enters from -y).  y = L end: USB-C receptacle (opening +y).
Absolute board mm. Nets are declared as pin lists; routed with Freerouting via Specctra DSN.
Relay K1 (Omron G6K-2F-Y, top view: coil 1+/8-, COM 3/6, NC 2/7, NO 4/5) picks PC mode (USB 5 V present:
USB D+/D- -> RP2040) or radio mode (no 5 V: USB D+/D- -> paddle tip/ring, fully passive).
"""
import json
import math

DY = 3.0     # lengthened by 3 mm: everything from the relay to the USB-C end moves +DY, clear of the MCW / isolation parts
W, L, BR = 15.0, 58.7 + DY, 1.0   # widened from 13 mm: more edge clearance and routing room
BX0, BX1, BY0, BY1 = -W / 2, W / 2, 0.0, L

# name: (component, x, y, rot, extra props, lcsc)
P = {}
def part(name, comp, x, y, rot=0, extra="", lcsc=""):
    P[name] = (comp, x, y, rot, extra, lcsc)

def R(name, val, x, y, rot=0, lcsc="", fp="0402"):
    part(name, "resistor", x, y, rot, f'resistance="{val}" footprint="{fp}"', lcsc)

def C(name, val, x, y, rot=0, lcsc="", fp="0402"):
    part(name, "capacitor", x, y, rot, f'capacitance="{val}" footprint="{fp}"', lcsc)

LC = {"100pF": "C1546", "22": "C25092", "47": "C17714", "5.1k": "C25905", "1k": "C11702", "10k": "C25744", "47k": "C25792", "100k": "C25741",
      "100nF": "C1525", "1uF": "C52923", "4.7uF": "C23733", "10uF": "C19702", "27pF": "C1557", "33pF": "C1562", "1nF": "C1523", "22nF": "C1532"}

UY = 27.9   # RP2040 centre
# ---------------- connectors
part("J1", "TYPE_C_16PIN_2MD_073_", 0.0, L - 5.04, 180, "", "C2765186")      # USB-C, opening +y, front 0.2 mm proud
part("J2", "SJ_3524_SMT_TR", 0.0, 9.2, 90, "", "C20182907")                  # paddle jack, plug enters from y = 0
# ---------------- MCU core
part("U1", "RP2040", 0.0, UY, 0, "", "C2040")
part("U2", "W25Q32JVUUIQ", -3.2, 35.0, 0, "", "C2999380")
part("Y1", "X322512MSB4SI", -3.2, 20.2, 180, 'frequency="12MHz" loadCapacitance="20pF"', "C9002")
part("U3", "XC6206P332MR_G", 5.2, 34.4, 90, "", "C5446")
# ---------------- sidetone / LED
part("BZ1", "KLJ_5018", 2.6, 19.9, 270, "", "C201045")
part("Q1", "AO3400A", 5.2, 14.8, 0, "", "C20917")       # buzzer driver (logic-level: fully on at 3.3 V gate)
part("D1", "A_1N4148W", 6.1, 6.8, 90, "", "C81598")     # buzzer flyback
part("LED1", "KT_0603R", 6.3, 26.4, 90, "", "C2286")
# BOOT button: hold while plugging in -> QSPI_SS pulled low through R7 -> RP2040 USB bootloader (RPI-RP2 drive).
# XKB TS-1088-AR02016 4 x 3 mm (Basic). Beside the jack body (jack body ends at y 14.5, x >= -3.0), long axis along y.
part("SW1", "TS_1088_AR02016", -5.05, 15.1, 90, "", "C720477")
# ---------------- PC / radio relay + paddle-line isolation
# RADIO / PC mode switch in place of the relay: DPDT slide (MST22D18G2, Economic-assembly OK), knob on top,
# sliding across the board. No locating holes, so nothing reaches the back.
# Pole A (row at +y): common pin 2 = USB D+, pin 1 = tip (RADIO, -x side), pin 3 = D+ to the RP2040 (PC, +x side).
# Pole B (row at -y): common pin 5 = USB D-, pin 4 = ring (RADIO), pin 6 = D- to the RP2040 (PC).
part("K1", "MST22D18G2", 0.0, 45.7, 0, "", "C431544")
part("Q3", "A_2N7002", -5.2, 39.3, 0, "", "C8545")    # tip isolation (gate on 3V3)
part("Q4", "A_2N7002", 5.2, 39.3, 0, "", "C8545")     # ring isolation

# ---------------- RF filter on the RADIO path (v0.3.0). The radio's own transmission couples into the paddle and USB-C
# cables and can hold its dah input low (seen on the v1.0.0 adapter). Each RADIO throw gets a 600 ohm @ 100 MHz bead
# in series (Sunlord GZ1608D601TF, Basic C1002) and 100 pF C0G to GND on the switch side (Basic C1546), so RF on the
# paddle cable meets an L-section and RF on the radio cable is shunted at the keyer end. PC mode does not pass through
# them, so USB data is untouched. One row in the free strip between R11/R14 and K1 (board y 13.05 mm centred).
FY = 43.9
part("FB2", "resistor", -5.8, FY, 0, 'resistance="600" footprint="0603"', "C1002")   # ring bead: pin1 jack side, pin2 switch side
C("C19", "100pF", -3.6, FY, 0, "C1546")                                              # ring: pin1 RING_K, pin2 GND
part("FB1", "resistor", -0.9, FY, 0, 'resistance="600" footprint="0603"', "C1002")   # tip bead
C("C18", "100pF", 1.4, FY, 0, "C1546")                                               # tip: pin1 TIP_K, pin2 GND
# third bead in the jack sleeve: with all three paddle conductors behind beads, common-mode RF on the paddle cable
# can't flow onto the board's GND and out along the USB-C cable. In the corner right of the jack's sleeve pad.
part("FB3", "resistor", 6.1, 2.65, 90, 'resistance="600" footprint="0603"', "C1002")   # pin1 sleeve, pin2 GND

# ---------------- passives (0402 unless noted)
R("R1", "5.1k", 6.1, 47.0, 90, LC["5.1k"])    # CC1
R("R2", "5.1k", -6.1, 47.0, 90, LC["5.1k"])   # CC2
R("R3", "22", 0.95, 34.0, 90, LC["22"])        # USB D+ series
R("R4", "22", 2.05, 34.0, 90, LC["22"])        # USB D- series
C("C2", "4.7uF", 6.1, 44.0, 90, LC["4.7uF"])   # VBUS / LDO in
C("C3", "10uF", 3.2, 37.4, 0, LC["10uF"], "0603")   # 3V3 bulk / LDO out
C("C4", "100nF", -5.2, 30.5, 90, LC["100nF"])   # IOVDD6 (pin1)
C("C5", "100nF", -5.2, 26.9, 90, LC["100nF"])   # IOVDD5
C("C6", "100nF", -5.2, 23.9, 90, LC["100nF"])    # IOVDD4
C("C7", "1uF", 5.2, 23.9, 90, LC["1uF"])        # DVDD2
C("C8", "100nF", 5.2, 26.9, 90, LC["100nF"])    # IOVDD3
C("C9", "100nF", 5.2, 30.5, 90, LC["100nF"])    # IOVDD2
C("C10", "100nF", 3.9, 32.4, 90, LC["100nF"])  # IOVDD1 / USB_VDD
C("C11", "1uF", 2.65, 32.4, 0, LC["1uF"])       # VREG_VOUT / DVDD1
C("C12", "1uF", 3.0, 34.0, 90, LC["1uF"])       # VREG_IN / ADC_AVDD
C("C13", "100nF", -6.1, 36.8, 90, LC["100nF"])   # flash VCC
C("C14", "33pF", -3.4, 23.0, 90, LC["33pF"])    # crystal XIN side: 33 pF each -> 16.5 pF + ~3-5 pF stray = ~20 pF (Y1 CL)
C("C15", "33pF", -5.6, 19.4, 90, LC["33pF"])    # crystal XOUT side
R("R5", "1k", -2.4, 23.0, 90, LC["1k"])         # XOUT series
R("R7", "1k", -6.3, 33.7, 90, LC["1k"])          # BOOTSEL pad series (QSPI_SS)
R("R8", "1k", 6.3, 28.6, 90, LC["1k"])          # LED
# buzzer series resistor: 47 ohm 0805 (peak ~85 mA into the 12 ohm coil; <= 25 % duty in firmware -> <= ~85 mW)
# buzzer series resistance: 2 x 10 R 1206 1/4 W in series (Basic C17903) = 20 R. KLJ-5018: 3 V rated, 2-4 V, 100 mA
# (~30 R coil): 5 V / 50 R = 100 mA, 3.0 V across the buzzer = its rated point. Held fully on, each resistor dissipates
# ~0.1 W (0.24 W worst case if the coil were only ~12 R), inside its 0.25 W rating; the firmware caps the duty at 25 %.
# They sit in the free strip between the MCW parts and the relay, fed from VBUS there.
R("R11", "10", -2.6, 42.2, 0, "C17903", "1206")
R("R14", "10", 2.6, 42.2, 0, "C17903", "1206")

# ---------------- touch straight key: the exposed-copper fish on the back is a capacitive touch pad on GPIO18
# fish -> R15 10k -> R16 10k -> GPIO18 (pin 29), R17 1M to GND at the pin. Two 10k in series limit static from a finger
# into the pin's own ESD diodes (~20k + the body's 1.5k); R17 sets the discharge time the firmware measures. All Basic.
# They sit in the free strip right of the jack (x 3.4..5.1), above the fish; R17 beside Q1.
R("R15", "10k", 4.1, 8.85, 90, LC["10k"])      # centred y -22.0
R("R16", "10k", 4.1, 6.65, 90, LC["10k"])      # centred y -24.2
R("R17", "1M", 6.05, 11.15, 90, "C26083")       # centred y -19.7

# ---------------- MCW out (assembled, top side; Basic parts): only the TONE / GND / PTT pads are on the bottom
# tone: GP3 PWM -> R_A 47k -> R_B 1k to GND (~70 mV, mic level) -> C_DC 1uF DC block -> TONE pad; C_F 100n softens edges
# PTT:  GP4 -> Q_PTT AO3400A gate, source GND, drain -> PTT pad (open drain, pulls the radio's PTT line to ground)
R("R_A", "47k", -2.5, 38.4, 90, LC["47k"])
R("R_B", "1k", -1.3, 38.4, 90, LC["1k"])
C("C_DC", "1uF", -1.9, 40.2, 0, LC["1uF"])
C("C_F", "100nF", -0.3, 36.6, 0, LC["100nF"])
part("Q_PTT", "AO3400A", 1.3, 39.6, 90, "", "C20917")

# ---------------- nets: lists of "REF.pinN" (pad numbers of the JLCPCB/EasyEDA footprint)
# U3 XC6206 SOT-23: pad 1 VSS, pad 2 VOUT, pad 3 VIN (Torex datasheet; the imported symbol names pads 2/3 the other way round)
N = {
    "VBUS": ["J1.pin16", "J1.pin25", "U3.pin3", "C2.pin1", "R14.pin2", "D1.pin1"],
    "BZ_R": ["R14.pin1", "R11.pin2"],
    "V3V3": ["U3.pin2", "C3.pin1", "U1.pin1", "U1.pin10", "U1.pin22", "U1.pin33", "U1.pin42", "U1.pin49",
             "U1.pin48", "U1.pin43", "U1.pin44", "U2.pin8", "C4.pin1", "C5.pin1", "C6.pin1", "C8.pin1", "C9.pin1",
             "C10.pin1", "C12.pin1", "C13.pin1", "Q3.pin1", "Q4.pin1"],
    "DVDD": ["U1.pin45", "U1.pin23", "U1.pin50", "C7.pin1", "C11.pin1"],
    "USB_DP_C": ["J1.pin20", "J1.pin22", "K1.pin2"],
    "USB_DM_C": ["J1.pin21", "J1.pin19", "K1.pin5"],
    "DP_NO": ["K1.pin3", "R3.pin2"],
    "DM_NO": ["K1.pin6", "R4.pin2"],
    "USB_DP": ["R3.pin1", "U1.pin47"],
    "USB_DM": ["R4.pin1", "U1.pin46"],
    "CC1": ["J1.pin18", "R1.pin1"],
    "CC2": ["J1.pin24", "R2.pin1"],
    "QSPI_SS": ["U1.pin56", "U2.pin1", "R7.pin2"],
    "QSPI_SD0": ["U1.pin53", "U2.pin5"],
    "QSPI_SD1": ["U1.pin55", "U2.pin2"],
    "QSPI_SD2": ["U1.pin54", "U2.pin3"],
    "QSPI_SD3": ["U1.pin51", "U2.pin7"],
    "QSPI_SCLK": ["U1.pin52", "U2.pin6"],
    "XIN": ["U1.pin20", "Y1.pin1", "C14.pin1"],
    "XOUT_R": ["U1.pin21", "R5.pin1"],
    "XOUT": ["R5.pin2", "Y1.pin3", "C15.pin1"],
    "TIP": ["J2.pin2", "FB1.pin1", "Q3.pin3"],
    "SLEEVE": ["J2.pin1", "FB3.pin1"],
    "TIP_K": ["FB1.pin2", "C18.pin1", "K1.pin1"],
    "DIT": ["Q3.pin2", "U1.pin2"],
    "RING": ["J2.pin3", "FB2.pin1", "Q4.pin3"],
    "RING_K": ["FB2.pin2", "C19.pin1", "K1.pin4"],
    "DAH": ["Q4.pin2", "U1.pin3"],
    "BZ_GATE": ["U1.pin4", "Q1.pin1"],
    "TONE_PWM": ["U1.pin5", "R_A.pin1"],
    "TONE_D": ["R_A.pin2", "R_B.pin1", "C_F.pin1", "C_DC.pin1"],
    "PTT_GATE": ["U1.pin6", "Q_PTT.pin1"],
    "BZ_POS": ["R11.pin1", "BZ1.pin1", "D1.pin1x"],
    "BZ_NEG": ["BZ1.pin2", "Q1.pin3", "D1.pin2"],
    "LED_A": ["U1.pin37", "R8.pin2"],
    "BOOT": ["SW1.pin1", "R7.pin1"],
    "LED_R": ["R8.pin1", "LED1.pin1"],
    "GND": ["J1.pin15", "J1.pin26", "J1.pin13", "J1.pin14", "U3.pin1", "C2.pin2", "C3.pin2",
            "U1.pin57", "U1.pin19", "U2.pin4", "Y1.pin2", "Y1.pin4", "C4.pin2", "C5.pin2", "C6.pin2", "C7.pin2",
            "C8.pin2", "C9.pin2", "C10.pin2", "C11.pin2", "C12.pin2", "C13.pin2", "C14.pin2", "C15.pin2",
            "R1.pin2", "R2.pin2", "FB3.pin2", "Q1.pin2", "LED1.pin2", 
            "R_B.pin2", "C_F.pin2", "Q_PTT.pin2", "SW1.pin2", "C18.pin2", "C19.pin2"],
}
# flyback diode: cathode (pin1) to VBUS side of the buzzer (BZ_POS), anode (pin2) to BZ_NEG
N["VBUS"].remove("D1.pin1")
N["BZ_POS"] = ["R11.pin1", "BZ1.pin1", "D1.pin1"]
N["FISH"] = ["R15.pin1"]                          # + the fish pad (PADS) and the fish copper itself
N["TOUCH_A"] = ["R15.pin2", "R16.pin1"]
N["TOUCH"] = ["R16.pin2", "R17.pin1", "U1.pin29"]  # GPIO18
N["GND"].append("R17.pin2")

# bottom-side bare pads (no assembly): MCW out + BOOTSEL + SWD
# MCW pads: 1.6 mm round on a 2.54 mm pitch row toward the USB-C end, >= 1 mm clear of the socket's shell slots (header soldered flat, JST XH lead or wires)
PADS = [  # all 2.8 x 1.2 mm bars running across the board (rect_pads.py), in rows along the -x edge, 2.54 mm pitch
        # MCW: TONE / GND / PTT, kept >= 1.7 mm from the USB-C shell slots
        ("TONE", -5.0, 44.0, "C_DC.pin2"), ("GNDP", -5.0, 46.54, "GND"), ("PTT", -5.0, 49.08, "Q_PTT.pin3"),
        # debug / recovery at the jack end: BOOT beside CLK, then CLK GND DIO in the Pico debug-header order
        ("BOOT", -5.0, 2.2, "BOOT"), ("SWCLK", -5.0, 4.74, "U1.pin24"), ("GNDB", -5.0, 7.28, "GND"),
        ("SWDIO", -5.0, 9.82, "U1.pin25"),
        # touch key: 1.0 mm round pad inside the fish's body (bottom), the fish copper is merged onto it in the Gerbers
        ("FISH", 3.6, 6.85, "FISH")]


# the relay end moves +DY (J1 already follows L): relay, CC resistors, VBUS cap, and the MCW pads on the bottom
for k, v in list(P.items()):
    if k in ("K1", "R1", "R2", "C2"):
        P[k] = (v[0], v[1], round(v[2] + DY, 4)) + tuple(v[3:])
PADS = [(n, x, round(y + DY, 4) if y > 40.0 else y, net) for n, x, y, net in PADS]
YOFF = -L / 2   # emit the design centred on the origin (Specctra export assumes a centred board)


def outline():
    pts = []
    for cx, cy, a0 in [(BX1 - BR, BY0 + BR, -90), (BX1 - BR, BY1 - BR, 0), (BX0 + BR, BY1 - BR, 90), (BX0 + BR, BY0 + BR, 180)]:
        for k in range(7):
            a = math.radians(a0 + k * 15)
            pts.append({"x": round(cx + BR * math.cos(a), 4), "y": round(cy + BR * math.sin(a) + YOFF, 4)})
    return pts


imports = sorted({v[0] for v in P.values() if v[0] not in ("resistor", "capacitor")})
out = [f'import {{ {c} }} from "./imports/{c}"' for c in imports]
out += ["", "export default () => (", "  <board",
        f"    outline={{{json.dumps(outline())}}}",
        '    pcbStyle={{ viaHoleDiameter: "0.3mm", viaPadDiameter: "0.6mm" }}',
        '    minTraceWidth="0.15mm"', '    traceClearance="0.15mm"', "    routingDisabled", "    placementDrcChecksDisabled", "  >"]
for name, (comp, x, y, rot, extra, lcsc) in P.items():
    spn = f' supplierPartNumbers={{{{ jlcpcb: ["{lcsc}"] }}}}' if lcsc else ""
    out.append(f'    <{comp} name="{name}" pcbX="{x}mm" pcbY="{round(y + YOFF, 4)}mm" pcbRotation={{{rot}}} {extra}{spn} />')
for i, (pname, x, y, net) in enumerate(PADS):
    dia = 1.0 if pname == "FISH" else 1.6
    out.append(f'    <testpoint name="TP_{pname}" pcbX="{x}mm" pcbY="{round(y + YOFF, 4)}mm" layer="bottom" footprintVariant="pad" padDiameter="{dia}mm" doNotPlace />')
for net, pins in N.items():
    for p in pins:
        ref, pin = p.split(".")
        out.append(f'    <trace from=".{ref} > .{pin}" to="net.{net}" />')
for pname, x, y, net in PADS:
    if "." in net:
        ref, pin = net.split(".")
        out.append(f'    <trace from=".TP_{pname} > .pin1" to=".{ref} > .{pin}" />')
    else:
        out.append(f'    <trace from=".TP_{pname} > .pin1" to="net.{net}" />')
out += ["  </board>", ")", ""]
open("board.circuit.tsx", "w").write("\n".join(out))
json.dump({"parts": {k: list(v) for k, v in P.items()}, "nets": N, "pads": PADS, "board": [BX0, BX1, BY0, BY1, BR]}, open("design.json", "w"), indent=1)
print(f"wrote board.circuit.tsx: {len(P)} parts, {sum(len(v) for v in N.values())} net pins, {len(PADS)} pads")
