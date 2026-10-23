# Paddle keyer v0.2.1a: relay board

15.0 × 61.7 mm, 2 layers, 46 parts on the top side only, 25 BOM lines (19 Basic, 6 Extended), JLCPCB Economic assembly. The shared circuit, firmware, bring-up and acceptance tests are in the [project README](../README.md).

![Both sides, rendered from the Gerbers](renders/both_sides_from_gerbers.png)

## How the relay picks the mode

K1 is an Omron G6K-2F-Y 5 V DPDT relay with its coil on VBUS.

| Plugged into | Relay | USB D+/D− go to |
|---|---|---|
| PC or USB power bank (5 V present) | Energised (COM → NO) | R3/R4 22 Ω → RP2040 USB |
| Quansheng radio (no 5 V from the radio) | At rest (COM → NC) | Paddle tip and ring, fully passive |

D2 1N4148W clamps the coil on unplug, so VBUS can't swing below GND (the LDO's limit is −0.3 V). Coil current is about 28 mA (178 Ω at 5 V).

## Files

| Path | What |
|---|---|
| `order/paddle-keyer_v0.2.1a_gerbers.zip` | Upload to JLCPCB |
| `order/paddle-keyer_v0.2.1a_BOM.csv`, `order/paddle-keyer_v0.2.1a_CPL.csv` | Assembly files, top side |
| `docs/paddle-keyer_v0.2.1a_schematic.pdf` | Schematic |
| `docs/paddle-keyer_v0.2.1a_assembly.pdf` | Top and bottom drawings with designators, pad-1 marks and the placement table |
| `docs/paddle-keyer_v0.2.1a_BOM_full.csv` | Manufacturer, MPN, LCSC, Basic/Extended, Economic eligibility and stock per line |
| `renders/` | Both sides rendered from the Gerbers; block diagram |
| `source/` | Readable tscircuit source, pad-level netlist, KiCad schematic (see `source/README.md`) |
| `design/` | Scripts that regenerate the order files, the art, and the checks with their results (see `design/README.md`) |
| `../firmware/` | Firmware v0.2.1 and the settings page, shared with board B |

## Ordering from JLCPCB

1. Upload `order/paddle-keyer_v0.2.1a_gerbers.zip`. 2 layers, 1.6 mm, HASL, green, tented vias. Everything else default.
2. PCB Assembly: **Economic, top side**. Upload `order/paddle-keyer_v0.2.1a_BOM.csv` and `order/paddle-keyer_v0.2.1a_CPL.csv`.
3. Re-check stock at order time. Thinnest on 23 Oct 2026: J2 jack 915, BZ1 buzzer 1,469, U2 flash 2,370.
4. Keep **parts-placement confirmation** on and check in the preview:
   - K1 relay: pin 1 = coil +.
   - BZ1 pad 1 = +; D1 and D2 pad 1 = cathode; LED1 pad 1 = anode.
   - J1 opening at the board edge.
5. The CPL rotations were solved against JLCPCB's own footprints (`design/checks/results/cpl.txt`). Don't use tscircuit's pick-and-place file.

Remarks to paste: "Top-side assembly only. The fish and flower on the bottom are intentional exposed copper (mask openings)."

## Verification record (23 Oct 2026)

Results files are in `design/checks/results/`.

| Check | Result |
|---|---|
| JLCPCB DFM (`jlc_dfm.py`) | PASS, 0 errors, 0 warnings. Known: the USB-C peg holes are 0.171 mm from pads, as in JLCPCB's footprint. |
| Gerber connectivity (`conn.py`, `gerber_netcheck2.py`) | 42 nets, each one copper group; no opens, shorts or floating copper. PASS. |
| Clearances (`clear.py`) | Copper gaps ≥0.150 mm, copper to edge ≥0.381 mm, no thin necks, holes of different nets ≥0.534 mm. |
| Mask and paste (`mask.py`) | Only intended openings; RP2040 exposed pad 4 paste windows, 65 %. |
| CPL vs footprints (`cpl.py`) | Every pad lands on its board pad; polarised parts and K1 0.000 mm. |
| 3D bodies (`bodies3d.py`) | 46 bodies, all ≥0.35 mm apart, none over another part's pads. |
| Source vs routed design (`source/compare_netlist.py`) | 42 nets, IDENTICAL. |
| Parts (JLCPCB API) | 25 lines, all Economic-eligible and in stock. |
| Firmware | Builds reproducibly (see `../firmware/README.md`). Not tested on hardware. |

**Review history.** This board is v0.0.2 with the top-silkscreen version changed to `v0.2.1a`; the BOM and CPL are byte-identical and every other Gerber layer is unchanged. v0.0.2 passed two independent reviews (21–22 Oct 2026): a design review (fixed: R11 overload, missing coil clamp, a stuck-Ctrl firmware bug, a PWM pitch bug, 8 parts with no use) and a Gate 2 review of pins, Gerbers and CPL (fixed: solder paste shrunk to 70 % by tscircuit, firmware PTT at power-up, a lost MIDI note-off, added a watchdog). A part-body check then moved the relay end 3 mm and added the BOOT button; a fresh reviewer re-checked that layout.

**Known: JLCPCB online DFM "THT to SMD" flags (accepted).** About 12 items on top, 1 on the bottom, all from J1's four plated shell legs: 0.3–0.4 mm to J1's own GND pins, 1.1 mm to its VBUS pins, 1.13 mm to K1 pins 1 and 8, and 1.45 mm to the PTT pad on the bottom. The leg-to-pin distances are fixed by J1's footprint, which matches JLCPCB's own. J1 is placed by JLCPCB as a surface-mount part, so the rule's concern (hand-soldered through-hole parts after reflow) does not apply.

## Board-specific bring-up

- With 5 V applied, the relay clicks in and the board enumerates. With no 5 V, meter test 1 in the project README passes through the NC contacts.
- In radio mode the radio sees the same passive wiring as the v1.0.0 adapter.
