# Paddle keyer v0.2.1b: switch board

15.0 × 61.7 mm, 2 layers, 45 parts on the top side only, 25 BOM lines (19 Basic, 6 Extended), JLCPCB Economic assembly. The shared circuit, firmware, bring-up and acceptance tests are in the [project README](../README.md).

![Both sides, rendered from the Gerbers](renders/both_sides_from_gerbers.png)

## How the switch picks the mode

K1 is a SHOU HAN MST22D18G2 DPDT slide switch (C431544, Economic-eligible, Extended), in the relay's place on board A. The knob is on top and slides across the board. The silkscreen says **RADIO** on one side and **PC** on the other.

| Switch | USB D+/D− go to | Use for |
|---|---|---|
| PC | R3/R4 22 Ω → RP2040 USB | PC (VBand, Vail, config page) and USB power banks |
| RADIO | Paddle tip and ring, fully passive | Quansheng radio |

- The relay and its clamp diode D2 are gone. Nothing else in the circuit changed, and the placement of every other part is the same as board A.
- **Use PC on a power bank.** In RADIO the bank's D+/D− sit on the paddle lines; some banks short or bias them to signal their charge mode.
- In RADIO on a PC, the RP2040 still runs from the PC's 5 V but has no USB data, so it acts as the standalone practice keyer and the PC sees the paddle on its D+/D− lines (harmless, nothing enumerates).
- No JLCPCB slide or DIP switch is Basic (checked on the parts API, 22 Oct 2026). The MS-22D28 (C963205) was rejected as Standard-assembly only.

## Files

| Path | What |
|---|---|
| `order/paddle-keyer_v0.2.1b_gerbers.zip` | Upload to JLCPCB |
| `order/paddle-keyer_v0.2.1b_BOM.csv`, `order/paddle-keyer_v0.2.1b_CPL.csv` | Assembly files, top side |
| `docs/paddle-keyer_v0.2.1b_schematic.pdf` | Schematic |
| `docs/paddle-keyer_v0.2.1b_assembly.pdf` | Top and bottom drawings with designators, pad-1 marks and the placement table |
| `docs/paddle-keyer_v0.2.1b_BOM_full.csv` | Manufacturer, MPN, LCSC, Basic/Extended, Economic eligibility and stock per line |
| `renders/` | Both sides rendered from the Gerbers; block diagram |
| `source/` | Readable tscircuit source, pad-level netlist, KiCad schematic (see `source/README.md`) |
| `design/` | Scripts that regenerate the order files, the art, and the checks with their results (see `design/README.md`) |
| `../firmware/` | Firmware v0.2.1 and the settings page, shared with board A |

## Ordering from JLCPCB

1. Upload `order/paddle-keyer_v0.2.1b_gerbers.zip`. 2 layers, 1.6 mm, HASL, green, tented vias. Everything else default.
2. PCB Assembly: **Economic, top side**. Upload `order/paddle-keyer_v0.2.1b_BOM.csv` and `order/paddle-keyer_v0.2.1b_CPL.csv`.
3. Re-check stock at order time. Thinnest on 23 Oct 2026: J2 jack 915, BZ1 buzzer 1,469, U2 flash 2,370. K1 switch 41,335.
4. Keep **parts-placement confirmation** on and check in the preview:
   - K1 switch: pad 1 (tip, RADIO side) towards the RADIO label. The part is symmetric in shape, so a 180° turn would swap RADIO and PC.
   - BZ1 pad 1 = +; D1 pad 1 = cathode; LED1 pad 1 = anode.
   - J1 opening at the board edge.
5. The CPL rotations were solved against JLCPCB's own footprints (`design/checks/results/cpl.txt`). Don't use tscircuit's pick-and-place file.

Remarks to paste: "Top-side assembly only. The fish and flower on the bottom are intentional exposed copper (mask openings). K1 slide switch: pin 1 on the side marked RADIO."

## What changed from board A

- K1 relay → slide switch; D2 removed (45 parts instead of 46; the 1N4148W line now covers D1 only).
- Re-routed (run `w3`), with "no via" zones under every silkscreen label and pin-1 dot, so stitching vias no longer land in text.
- The flower on the back is 5.1 mm across (6.5 mm on A): the new routing left less room.
- Top silkscreen: RADIO and PC beside the switch. The hidden "Designed in Singapore" is gone: the switch body has no free space under it.
- One GND stitching via sits inside the bottom debug GND pad (same net). It shows as a 0.3 mm hole in that pad and takes some solder when a wire is soldered there.

## Verification record (23 Oct 2026)

Results files are in `design/checks/results/`.

| Check | Result |
|---|---|
| JLCPCB DFM (`jlc_dfm.py`) | PASS, 0 errors, 0 warnings. Known: the USB-C peg holes are 0.171 mm from pads, as in JLCPCB's footprint. |
| Gerber connectivity (`conn.py`, `gerber_netcheck2.py`) | 42 nets, each one copper group; no opens, shorts or floating copper. PASS. |
| Clearances (`clear.py`) | Copper gaps ≥0.150 mm, copper to edge ≥0.40 mm, no thin necks. Holes of different nets ≥0.501 mm: inside JLCPCB's 0.50 mm rule with 0.001 mm to spare (DAH and BZ_GATE vias beside U1). |
| Mask and paste (`mask.py`) | Only intended openings plus the via in the debug GND pad (above); RP2040 exposed pad 4 paste windows, 65 %. |
| CPL vs footprints (`cpl.py`) | Every pad lands on its board pad; polarised parts and K1 0.000 mm. |
| 3D bodies (`bodies3d.py`) | 45 bodies, all ≥0.35 mm apart, none over another part's pads. |
| Source vs routed design (`source/compare_netlist.py`) | 42 nets, IDENTICAL. |
| Parts (JLCPCB API) | 25 lines, all Economic-eligible and in stock. |
| Firmware | Builds reproducibly (see `../firmware/README.md`). Not tested on hardware. |

**Not yet done: Gate 2 independent review.** The switch block, the re-route and the new pin map have only been checked by the scripts above, written by the v0.0.2 reviewer. Run a fresh independent review before ordering.

**Known: JLCPCB online DFM "THT to SMD" flags (expected, not run on this board).** J1's four plated shell legs are 0.3–0.4 mm from J1's own GND pins and 1.1 mm from its VBUS pins (fixed by the footprint, same as JLCPCB's own), 1.72 mm from K1 pads 1 and 3, and 1.45 mm from the PTT pad on the bottom. Board A showed the same J1 flags. J1 is placed by JLCPCB as a surface-mount part.

## Board-specific bring-up

1. **Confirm the switch sides before plugging into anything.** With no cable, set the switch to RADIO and measure: K1 pad 2 to pad 1 (D+ to tip) and pad 5 to pad 4 (D− to ring) should read 0 Ω. If they read open and pads 2–3 / 5–6 read 0 Ω instead, the labels are swapped: note it in the errata and use the switch the other way.
2. Then run the meter test in the project README with the switch on RADIO, and the PC tests with it on PC.
