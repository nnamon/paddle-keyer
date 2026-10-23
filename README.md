# Paddle keyer

v0.2.2. A 15.0 × 61.7 mm board, 2 layers, 45 parts on the top side only, 25 BOM lines (19 Basic, 6 Extended), JLCPCB Economic assembly. A USB-C socket at one end and a 3.5 mm paddle jack at the other. On a PC it is a VBand keyboard and a Vail MIDI keyer. On a power bank it is a practice oscillator. With the switch on RADIO and a cable to a Quansheng UV-K5/K1, it passes the paddle straight through to the radio, like the [`quansheng-paddle-adapter`](../quansheng-paddle-adapter/).

Status: designed and checked, **not ordered**. Needs a Gate 2 review before ordering (see "Verification"). Firmware v0.2.2 is in [`firmware/`](firmware/).

![Both sides, rendered from the Gerbers](renders/both_sides_from_gerbers.png)

## Requirements brief

1. **PC:** the paddle works with VBand (Left Ctrl = dit, Right Ctrl = dah) and Vail (USB MIDI), with buzzer sidetone and a settings page.
2. **Power bank:** a practice oscillator with a built-in iambic keyer and the buzzer.
3. **Quansheng radio (C-to-C data cable):** the paddle's tip and ring reach the radio's USB D+ and D− with no power, as on the v1.0.0 adapter. The radio gives no 5 V on its USB-C port (tested with a phone and a USB power meter as sinks).
4. **Optional MCW out:** a mic-level tone and a PTT switch on bottom pads, for an FM radio's mic input. Off by default.
5. **JLCPCB Economic assembly,** all parts on the top, no hand-soldered parts needed for 1–3.

Acceptance tests (run at bring-up):

| # | Test | Pass |
|---|---|---|
| 1 | Meter, no USB-C cable, paddle in (switch on RADIO): dit held → D+ to GND, dah held → D− to GND, D+ to D− open | All three |
| 2 | PC: enumerates as keyboard + MIDI + serial; VBand and Vail key from the paddle | Both sites key |
| 3 | Power bank (switch on PC): iambic keying in the buzzer | Clean dits and dahs |
| 4 | Quansheng with NR7Y CW firmware (switch on RADIO): radio keys from the paddle | Radio sends CW |
| 5 | Config page: change speed, save, unplug, replug | Setting kept |

## Circuit

| Block | Parts | Notes |
|---|---|---|
| USB-C socket | J1, R1/R2 5.1 k | The CC pull-downs make a C-to-C cable deliver 5 V. Both D+ pads and both D− pads are bridged, so the cable goes in either way up. |
| Mode select | K1 SHOU HAN MST22D18G2 DPDT slide switch | See "RADIO/PC switch". |
| Paddle isolation | Q3/Q4 2N7002 (gates on 3V3) | Powered: they pass a closed contact to GP0/GP1, which have internal pull-ups. Unpowered: they disconnect the MCU, so the radio's pull-ups don't see an unpowered RP2040's protection diodes as a stuck key. |
| MCU | U1 RP2040, U2 W25Q32 4 MB flash, Y1 12 MHz (CL 20 pF) + C14/C15 33 pF + R5 1 k | Minimum design from the RP2040 hardware guide. RUN uses its internal pull-up, as on the Raspberry Pi Pico. |
| Power | U3 XC6206 3.3 V (pad 3 VIN, pad 2 VOUT, per the Torex datasheet), C2 4.7 µF, C3 10 µF | |
| Decoupling | C4–C6, C8–C10 100 nF (one per IOVDD), C13 100 nF (flash), C7/C11 1 µF (DVDD, VREG_VOUT), C12 1 µF (VREG_IN) | As the hardware guide asks. |
| Buzzer | BZ1 KLJ-5018, Q1 AO3400A, R11 + R14 2 × 10 Ω 1206 ¼ W in series, D1 1N4148W | 20 Ω total: about 100 mA and 3 V across the buzzer, its rated point. Held fully on, each resistor dissipates about 0.1 W. The firmware caps the duty at 25 % and a 1 s watchdog drops the gate if it hangs. |
| MCW out | R12 47 k, R13 1 k, C17 1 µF, C16 100 nF, Q2 AO3400A | See "MCW output". |
| Status LED | LED1 + R8 1 k on GP25 | Blinks 3 times at power-up, then lights with the sidetone. |
| Touch key | Exposed-copper fish on the back, R15 + R16 2 × 10 k in series, R17 1 M to GND, GP18 | See "Fish touch key". |
| BOOT button | SW1 XKB TS-1088 4 × 3 mm, beside the jack | Hold while plugging in: QSPI_SS is pulled low through R7 1 k and the RP2040 starts its USB bootloader. |

Block diagram: `renders/block_diagram.png`.

### RADIO/PC switch

K1 is a SHOU HAN MST22D18G2 DPDT slide switch (C431544, Economic-eligible, Extended). The knob is on top and slides across the board. The silkscreen says **RADIO** on one side and **PC** on the other.

| Switch | USB D+/D− go to | Use for |
|---|---|---|
| PC | R3/R4 22 Ω → RP2040 USB | PC (VBand, Vail, config page) and USB power banks |
| RADIO | Paddle tip and ring, fully passive | Quansheng radio |

- It replaces the 5 V relay of v0.2.1a, which picked the mode from USB power. That relay stops passthrough in two cases the switch does not have: placed 180° its polarised coil never pulls in, and a radio or cable that supplies 5 V pulls it in and cuts the paddle off from the radio.
- **Use PC on a power bank.** In RADIO the bank's D+/D− sit on the paddle lines; some banks short or bias them to signal their charge mode.
- In RADIO on a PC, the RP2040 still runs from the PC's 5 V but has no USB data, so it acts as the standalone practice keyer and the PC sees the paddle on its D+/D− lines (harmless, nothing enumerates).
- No JLCPCB slide or DIP switch is Basic (checked on the parts API, 22 Oct 2026). The MS-22D28 (C963205) was rejected as Standard-assembly only.

### Bottom pads

All bottom pads are 2.8 × 1.2 mm bars across the board on a 2.54 mm pitch, labelled beside each one. A header pin or wire laid flat along a bar gets a long joint.

- **MCW (USB-C end):** TONE / GND / PTT. Fits a 1×3 2.54 mm header soldered flat, a JST XH lead or three wires. 1.4 mm from the USB-C shell's soldered slots.
- **Debug and recovery (jack end):** BOOT, then CLK / GND / DIO in the Raspberry Pi Pico's debug header order. Bridging BOOT to GND while plugging in does the same as the BOOT button. CLK/DIO is the SWD port.

### Fish touch key

The silver fish on the back is a capacitive touch pad: fish → R15 10 k → R16 10 k → GP18, with R17 1 M from GP18 to GND.

- **Reading:** the firmware drives GP18 high, releases it and times the discharge through R17 (about 20 µs untouched). A finger adds a few pF. About 1000 samples a second, with a tracked baseline and hysteresis.
- **Use:** with **Fish touch key** on (config page or `set touch=1`), touching the fish keys like a straight key in every mode: keyboard, MIDI (note 0), buzzer and MCW/PTT. Off by default so holding the board doesn't key the radio. A touch held for 10 s becomes the new baseline, so a resting hand can't hold PTT on.
- **Tuning:** threshold slider (default +30 %) and a live reading on the config page; the serial command `touch` prints the raw value.
- **Static:** the fish is bare copper. The 20 k in series limits the current from a spark into the pin's own protection diodes. There is no separate clamp diode; it is an easter egg, not a protected input.

### MCW output

Assembled by JLCPCB (all Basic parts), off by default. Turn it on and pick a built-in keyer on the config page.

- **Tone:** GP3 PWM → R12 47 k → R13 1 k to GND, about 70 mV peak (mic level) → C17 1 µF DC block → TONE pad. C16 100 nF across R13 rolls off above about 1.6 kHz.
- **PTT:** GP4 → Q2 gate, source on GND, drain on the PTT pad (open drain).
- **Sequence:** PTT first, tone 60 ms later, PTT held for the "PTT hang" time after the last element.
- **Level:** too loud at the other station → raise R12 (68–100 k). Too quiet → raise R13 (2.2 k).
- **Kenwood two-pin radios (e.g. AnyTone AT-D878UV II Plus),** per Miklor's pinout: TONE → 3.5 mm ring (mic +), PTT → 3.5 mm sleeve (mic − / PTT), GND → 2.5 mm sleeve. Confirm with a meter first: touching the two sleeves together should key the radio (low power, dummy load).

### Back art and markings

- **Back:** the band photo as an Atkinson dither in the bottom silkscreen (0.15 mm dots), the fish (touch key) and flower (ground) in exposed copper, "9V1NE" and "cwfren" at the USB-C end with "9V1NE" and "BLUSH" in Morse between them, and "MCW" beside the MCW pads.
- **Top:** 9V1NE, `v0.2.2` and "CW NR7Y" at the USB-C end; PC and RADIO beside the switch; "Designed in Singapore" (0.5 mm) along the edge, centred on C4, C5 and C6; BOOT, T=DIT and R=DAH at the jack; pin-1 dots at U1 and U2.
- **Hidden under parts:** "9V1NE" and "73" in Morse under the jack, a fish under the buzzer, and "HI" under the BOOT button.

## Files

| Path | What |
|---|---|
| `order/paddle-keyer_v0.2.2_gerbers.zip` | Upload to JLCPCB |
| `order/paddle-keyer_v0.2.2_BOM.csv`, `order/paddle-keyer_v0.2.2_CPL.csv` | Assembly files, top side |
| `docs/paddle-keyer_v0.2.2_schematic.pdf` | Schematic |
| `docs/paddle-keyer_v0.2.2_assembly.pdf` | Top and bottom drawings with designators, pad-1 marks and the placement table |
| `docs/paddle-keyer_v0.2.2_BOM_full.csv` | Manufacturer, MPN, LCSC, Basic/Extended, Economic eligibility and stock per line |
| `renders/` | Both sides rendered from the Gerbers; block diagram |
| `source/` | Readable tscircuit source, pad-level netlist, KiCad schematic (see `source/README.md`) |
| `design/` | Scripts that regenerate the order files, the art, and the checks with their results (see `design/README.md`) |
| `firmware/` | Firmware v0.2.2 and the settings page |

## Ordering from JLCPCB

1. Upload `order/paddle-keyer_v0.2.2_gerbers.zip`. 2 layers, 1.6 mm, HASL, green, tented vias. Everything else default.
2. PCB Assembly: **Economic, top side**. Upload `order/paddle-keyer_v0.2.2_BOM.csv` and `order/paddle-keyer_v0.2.2_CPL.csv`.
3. Re-check stock at order time. Thinnest on 24 Oct 2026: J2 jack 915, BZ1 buzzer 1,469, U2 flash 2,366. K1 switch 41,334.
4. Keep **parts-placement confirmation** on and check in the preview:
   - K1 switch: pad 1 (tip, RADIO side) towards the RADIO label. The part is symmetric in shape, so a 180° turn would swap RADIO and PC.
   - BZ1 pad 1 = +; D1 pad 1 = cathode; LED1 pad 1 = anode.
   - J1 opening at the board edge.
5. The CPL rotations were solved against JLCPCB's own footprints (`design/checks/results/cpl.txt`). Don't use tscircuit's pick-and-place file.

Remarks to paste: "Top-side assembly only. The fish and flower on the bottom are intentional exposed copper (mask openings). K1 slide switch: pin 1 on the side marked RADIO."

## Fabrication notes

FR-4 TG135, 2 layers, 1.6 mm, 1 oz outer copper, HASL, green mask, white silkscreen, IPC-A-610 Class 2. Tented vias, 0.3/0.6 mm vias, 0.15/0.15 mm trace and gap, copper ≥0.38 mm from the edge: all standard. The fish and flower on the back are deliberate mask openings (exposed copper). Assembly: Economic, top side only.

## Expected costs

- **Extended parts:** 6 (J1, J2, U1, U2, BZ1, K1), about $3 each in loading fees. All other lines are Basic.
- **Edge rails:** JLCPCB may ask to add them for assembly on a 15 mm wide board (small fee).
- **"Remove Mark":** a small fee; "Specify location" is free if you keep the mark.

## First use

1. Set the switch to PC and plug into a PC. A blank RP2040 shows up as the **RPI-RP2** drive. Drag `firmware/paddle-keyer_fw_v0.2.2.uf2` onto it.
2. It comes back as keyboard + MIDI + serial. Open `firmware/config.html` in Chrome or Edge and click **Connect**.
3. Set the keyer, the standalone keyer, speed, swap, output, keys, sidetone, MCW and touch key, then **Save to keyer**.
4. To update later: **Update firmware…** on the page, or hold BOOT while plugging in.

The board asks the PC for 150 mA. Some power banks switch off at this load (50–70 mA); use one with a low-current mode.

Cables: a stereo TRS plug for the paddle (a mono plug grounds the ring, which reads as a stuck dah); a USB-C to USB-C cable **that carries data** for the radio.

## Verification

Record for v0.2.2, 24 Oct 2026. Results files are in `design/checks/results/`.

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
| Firmware | Builds reproducibly (see `firmware/README.md`). Not tested on hardware. |

- **Changes since v0.2.1b:** top silkscreen only ("Designed in Singapore" and the version). Every other Gerber layer, the BOM and the CPL are identical. The new text survives a 0.15 mm erosion (JLCPCB's minimum stroke) and sits clear of pads, vias, holes and part bodies.
- **Waiver: small text.** "Designed in Singapore" is 0.5 mm tall and BOOT, PC, RADIO, T=DIT and R=DAH are 0.6 mm, below JLCPCB's 0.8 mm minimum character height (1.0 mm recommended, [JLCPCB character design specifications](https://jlcpcb.com/blog/character-design-specifications)). Strokes meet the 0.15 mm minimum. Acceptable because none of them is needed to assemble the board: if letters print soft or merge, building and using it are unchanged. It would be unacceptable for a polarity or assembly mark.
- **Since v0.0.2:** the relay became a slide switch, D2 was removed, and the board was re-routed (run `w3`) with "no via" zones under every label and pin-1 dot. The flower on the back is 5.1 mm across (6.5 mm before). One GND stitching via sits inside the bottom debug GND pad (same net); it takes some solder when a wire is soldered there.

**Not yet done: Gate 2 independent review.** The switch block, the re-route and the pin map have only been checked by the scripts above, written by the v0.0.2 reviewer. Run a fresh independent review before ordering.

**Known: JLCPCB online DFM "THT to SMD" flags (expected, not run on this board).** J1's four plated shell legs are 0.3–0.4 mm from J1's own GND pins and 1.1 mm from its VBUS pins (fixed by the footprint, same as JLCPCB's own), 1.72 mm from K1 pads 1 and 3, and 1.45 mm from the PTT pad on the bottom. v0.2.1a showed the same J1 flags. J1 is placed by JLCPCB as a surface-mount part.

## Assumptions only the board can confirm

- Which end of the slide is RADIO is inferred from the part's usual action (the slider joins the common to the throw on the side it is pushed towards). Bring-up step 1 confirms it.
- The buzzer is loud enough at 20 Ω and up to 1500 Hz.
- The fish touch key threshold works through HASL and a dry finger.
- The MCW level suits the target radio.
- The USB-C plug's overmould clears the switch knob.

## Bring-up

1. **Switch sides,** before plugging into anything. With no cable, set the switch to RADIO and measure: K1 pad 2 to pad 1 (D+ to tip) and pad 5 to pad 4 (D− to ring) read 0 Ω. If they read open and pads 2–3 / 5–6 read 0 Ω instead, the labels are swapped: record it in the errata and use the switch the other way.
2. Before power: acceptance test 1, and VBUS to GND > 1 kΩ, 3V3 to GND > 1 kΩ.
3. First power from a current-limited 5 V supply at 200 mA, switch on PC. Idle current about 25–40 mA. 3V3 = 3.3 V ± 3 %.
4. Flash the firmware, then run acceptance tests 2 to 5.
5. Record results and any errata in `NOTES.md` and below.

## Known issues (errata)

None yet; no board has been built.
