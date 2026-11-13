# Paddle keyer

A USB Morse keyer for an iambic paddle: an RP2040 on a 15.0 × 61.7 mm board, with a USB-C socket at one end and a 3.5 mm paddle jack at the other. Plugged into a PC it is a VBand keyboard and a Vail MIDI keyer, and on a power bank it is a practice oscillator with a buzzer. With its switch on RADIO and a USB-C data cable to a Quansheng UV-K5/K1, it passes the paddle through ferrite beads to the radio with no power, as the [quansheng-paddle-adapter](https://github.com/nnamon/quansheng-paddle-adapter) does.

v1.0.0, the first spin, was ordered from JLCPCB on 25 Oct 2026 (W2026102506498740) after Gate 1, Gate 2 and a final review. It is frozen, so any change starts v2.0.0. The first board has been in bring-up since 1 Nov 2026: it keys the Quansheng in RADIO mode (acceptance test 4), and most of the other tests haven't been recorded yet (`NOTES.md`). Firmware v1.4.0 in [`firmware/`](firmware/) is the current build and hasn't been tested on hardware; v1.0.0 ran on the first board. Bring-up has found two errata, listed under "Known issues": the board shows no light until the firmware is flashed, and many power banks switch off with it.

The board has 2 layers and 48 parts, all on the top side, from 26 BOM lines (20 Basic, 6 Extended), for JLCPCB Economic assembly.

![Both sides, rendered from the Gerbers](renders/both_sides_from_gerbers.png)

## Requirements brief

1. **PC:** the paddle works with VBand (Left Ctrl = dit, Right Ctrl = dah) and Vail (USB MIDI), with buzzer sidetone and a settings page.
2. **Power bank:** a practice oscillator with a built-in iambic keyer and the buzzer.
3. **Quansheng radio (C-to-C data cable):** the paddle's tip and ring reach the radio's USB D+ and D− with no power, as on the v1.0.0 adapter. The radio gives no 5 V on its USB-C port (tested with a phone and a USB power meter as sinks).
4. **RADIO path:** tolerates the radio's own transmission. The v1.0.0 adapter latches the radio's dah input at 5 W ("RADIO path" in this project's `NOTES.md`; the adapter's own record is in its [`NOTES.md`](https://github.com/nnamon/quansheng-paddle-adapter/blob/main/NOTES.md)). On the RADIO lines: series ferrite beads on tip, ring and sleeve, as little capacitance as possible (no capacitors), and nothing that leaks (no ESD diodes). See "RADIO lines".
5. **Optional MCW out:** a mic-level tone and a PTT switch on bottom pads, for an FM radio's mic input. Off by default.
6. **JLCPCB Economic assembly,** all parts on the top, no hand-soldered parts needed for 1–4.

Acceptance tests (run at bring-up):

| # | Test | Pass |
|---|---|---|
| 1 | Meter, no USB-C cable, paddle in (switch on RADIO): dit held → D+ to GND, dah held → D− to GND, D+ to D− open | All three |
| 2 | PC: enumerates as keyboard + MIDI + serial; VBand and Vail key from the paddle | Both sites key |
| 3 | Power bank (switch on PC): iambic keying in the buzzer | Clean dits and dahs |
| 4 | Quansheng with NR7Y CW firmware (switch on RADIO): radio keys from the paddle | Radio sends CW |
| 5 | Config page: change speed, save, unplug, replug | Setting kept |
| 6 | Quansheng at 5 W, NR7Y iambic A, about 18 WPM (switch on RADIO): tap dah, release, hold dit; 50 tries, radio warm | No dah/dit loop. Record the count against the v1.0.0 adapter on the same radio and cables. |

## Circuit

| Block | Parts | Notes |
|---|---|---|
| USB-C socket | J1, R1/R2 5.1 k | The CC pull-downs make a C-to-C cable deliver 5 V. Both D+ pads and both D− pads are bridged, so the cable goes in either way up. |
| Mode select | K1 SHOU HAN MST22D18G2 DPDT slide switch | See "RADIO/PC switch". |
| RF beads (RADIO path) | FB1/FB2 in tip/ring between the jack and K1, FB3 in the sleeve: Sunlord GZ1608D601TF 0603 (600 Ω at 100 MHz, about 690 Ω at 145 MHz and 330 Ω at 435 MHz, 0.45 Ω DC) | See "RADIO lines". |
| Paddle isolation | Q3/Q4 2N7002 (gates on 3V3) | Powered: they pass a closed contact to GP0/GP1, which have internal pull-ups. Unpowered: they disconnect the MCU, so the radio's pull-ups don't see an unpowered RP2040's protection diodes as a stuck key. |
| MCU | U1 RP2040, U2 W25Q32 4 MB flash, Y1 12 MHz YXC X322512MSB4SI (CL 20 pF, ESR ≤ 80 Ω) + C14/C15 33 pF + R5 1 k | Minimum design from the RP2040 hardware guide, except the crystal: the guide's ABM8-272-T3 (CL 10 pF, ESR 50 Ω) is not a Basic part, and this one gives the oscillator less gain margin. The Arduino-Pico core builds with `PICO_XOSC_STARTUP_DELAY_MULTIPLIER=64`, the guide's mitigation; bring-up step 4 tests start-up. RUN uses its internal pull-up, as on the Raspberry Pi Pico. |
| Power | U3 XC6206 3.3 V (pad 3 VIN, pad 2 VOUT, per the Torex datasheet), C2 4.7 µF, C3 10 µF | |
| Decoupling | C4–C6, C8–C10 100 nF (one per IOVDD), C13 100 nF (flash), C7/C11 1 µF (DVDD, VREG_VOUT), C12 1 µF (VREG_IN) | As the hardware guide asks. |
| Buzzer | BZ1 KLJ-5018 (coil 12 ± 3 Ω, rated 3 Vp-p at ½ duty), Q1 AO3400A, R11 + R14 2 × 10 Ω 1206 ¼ W in series, D1 1N4148W | About 156 mA peak, 1.9 V across the coil. The firmware caps the duty at 25 %, so each resistor averages 60–80 mW (≤ 33 % of rating). Held fully on they would dissipate 0.24–0.33 W each, at or over rating: only the duty cap, the settings clamp and the 1 s watchdog prevent that. |
| MCW out | R12 47 k, R13 1 k, C17 1 µF, C16 100 nF, Q2 AO3400A | See "MCW output". |
| Status LED | LED1 + R8 1 k on GP25 | Blinks 3 times at power-up, then lights with the sidetone. |
| Touch key | Exposed-copper fish on the back, R15 + R16 2 × 10 k in series, R17 1 M to GND, GP18 | See "Fish touch key". |
| BOOT button | SW1 XKB TS-1088 4 × 3 mm, beside the jack | Hold while plugging in: QSPI_SS is pulled low through R7 1 k and the RP2040 starts its USB bootloader. |

Block diagram: `renders/block_diagram.png`.

### RADIO/PC switch

K1 is a SHOU HAN MST22D18G2 DPDT slide switch (C431544, Economic-eligible, Extended). The knob is on top and slides across the board, with RADIO printed on one side and PC on the other.

| Switch | USB D+/D− go to | Use for |
|---|---|---|
| PC | R3/R4 22 Ω → RP2040 USB | PC (VBand, Vail, config page) and USB power banks |
| RADIO | Paddle tip and ring through FB1/FB2, fully passive | Quansheng radio |

- It replaces the 5 V relay of v0.2.1a, which picked the mode from USB power. That relay stops passthrough in two cases the switch does not have: placed 180° its polarised coil never pulls in, and a radio or cable that supplies 5 V pulls it in and cuts the paddle off from the radio.
- Use PC on a power bank. In RADIO the bank's D+/D− sit on the paddle lines; some banks short or bias them to signal their charge mode.
- **Wrong position, RADIO on a PC or power bank:** the RP2040 runs from the 5 V but gets no USB data, and the host's D+/D− pull-downs (14.25–24.8 kΩ in the USB spec) sit on the paddle lines. Against the RP2040's 50–80 kΩ pull-ups that gives 0.5–1.1 V at the inputs, either side of the 0.8 V low threshold, so depending on the host the paddles read open or held. Read open: nothing keys. Read held: from firmware 0.2.4 nothing keys either, because no output (keys, MIDI, buzzer, PTT) arms until both paddle inputs have read open for 200 ms after power-up; the LED blinks instead. If the lines start open and later read held, the 5 s both-paddles guard silences the buzzer and PTT. Nothing is damaged.
- **Wrong position, PC on the radio:** the paddle is disconnected from the radio, so nothing keys. The radio's D+/D− see the unpowered RP2040 through R3/R4 (µA-level at most).
- No JLCPCB slide or DIP switch is Basic (checked on the parts API, 22 Oct 2026). The MS-22D28 (C963205) was rejected as Standard-assembly only.

### RADIO lines

The RADIO path is designed against the v1.0.0 adapter's dah latch. On the Quansheng at 5 W, tapping dah then holding dit makes the radio alternate dah and dit for as long as dit is held; it happens less at 20 mW and more with the radio warm.

**How the radio reads the paddle.** NR7Y firmware for the UV-K1/K5 V3 (`App/app/cwhardware.c`, `CW_ReadUSBPaddleRaw`, briand/uv-k1-k5v3-firmware-custom at commit bd01465):
1. D+ (PA12, dit) and D− (PA11, dah) are driven low as outputs for 20 µs.
2. Both become inputs with the MCU's internal pull-up.
3. With no settle delay, D− is sampled 64 times, then D+.
4. A window counts as open only if nearly every sample reads high and as closed only if most read low. Anything in between is "indeterminate", and the pin then keeps its last state.

After every discharge the line has to charge back through a pull-up of tens of kΩ fast enough for the sampling window. Capacitance on the line, a weaker pull-up when warm, or RF on the line all push a released paddle into "indeterminate", where it stays pressed. With dah stuck and dit held, iambic keying alternates until dit is released. Only D− is affected, because it is sampled first; D+ gets D−'s window as settle time. The adapter has 1 nF and an ESD diode (32 pF) on each line, a time constant of about 40 µs against the pull-up.

These rules apply to the board's RADIO path.
- **As little capacitance as possible.** No capacitors on TIP, TIP_K, RING or RING_K. Estimate per line on the board: the Q3/Q4 2N7002 drain is the largest part, typically about 25–30 pF near 0 V (the datasheet gives Coss ≤ 25 pF at 25 V and no curve; junction capacitance rises at low voltage, up to 2–3 times that as a worst case); traces about 5 pF over the ground pours (measured from the copper: 24 mm² per line); K1, J2 and the bead pads a few pF. Typical total about 35–40 pF, worst case about 80 pF. The KI6CR "NR7Y USB" adapter, which has only the two connectors, adds close to nothing; our v1.0.0 adapter adds about 1030 pF. The cables add 50–100 pF per metre in every case. Q3/Q4 are the one difference from the reference; removing them from the RADIO path would need a 4-pole switch.
- **No leakage.** No ESD diodes. The Q3/Q4 drains are switched off with the board unpowered (nanoamps).
- **Beads on all three paddle conductors.** FB1 (tip) and FB2 (ring) sit between the jack and K1's RADIO throws; FB3 sits between the jack sleeve and GND. At about 700 Ω at 145 MHz they cut the paddle cable off from the board at RF, common-mode as well as differential, without adding capacitance. Keying is DC; each bead adds 0.45 Ω.
- **PC mode** does not pass through FB1/FB2: USB runs from K1's commons through pads 3/6 to R3/R4.

**Timing budget (estimate).** The sampling loop has no delay between samples; compiled for the radio's Cortex-M0+ at 48 MHz it takes roughly 1 µs per sample (Gate 2 reviewer's build, clang, not the radio's own GCC build). To read open, D− must be above the input-high threshold by about the 8th sample, so within about 8 µs of the pull-up turning on. With a 40 kΩ pull-up that allows about 170–290 pF in total on the line. The board's 35–40 pF is 10–25 % of that; the USB-C and paddle cables are likely larger.

**What this doesn't explain.** The same estimate says the v1.0.0 adapter (about 1.06 nF) would leave dah indeterminate on nearly every read, not only now and then. The radio's pull-up, threshold or loop speed must therefore differ from these figures, and the mechanism stays unproven until acceptance test 6 runs on hardware. The design choice holds either way, because less capacitance on the line leaves more margin.

RF picked up by the USB-C cable itself still reaches the radio. A short USB-C cable helps.

### Bottom pads

All bottom pads are 2.8 × 1.2 mm bars across the board on a 2.54 mm pitch, labelled beside each one. A header pin or wire laid flat along a bar gets a long joint.

- **MCW (USB-C end):** TONE / GND / PTT. Fits a 1×3 2.54 mm header soldered flat, a JST XH lead or three wires. 1.4 mm from the USB-C shell's soldered slots.
- **Debug and recovery (jack end):** BOOT, then CLK / GND / DIO in the Raspberry Pi Pico's debug header order. Bridging BOOT to GND while plugging in does the same as the BOOT button. CLK/DIO is the SWD port.

### Fish touch key

The silver fish on the back is a capacitive touch pad: fish → R15 10 k → R16 10 k → GP18, with R17 1 M from GP18 to GND.

- **Reading:** the firmware drives GP18 high, releases it and times the discharge through R17 (about 20 µs untouched). A finger adds a few pF. About 1000 samples a second, with a tracked baseline and hysteresis.
- **Use:** with "Fish touch key" on (config page or `set touch=1`), touching the fish keys like a straight key in every mode: keyboard, MIDI (note 0), buzzer and MCW/PTT. Off by default so holding the board doesn't key the radio. A touch held for 10 s becomes the new baseline, so a resting hand can't hold PTT on.
- **Tuning:** threshold slider (default +30 %) and a live reading on the config page; the serial command `touch` prints the raw value.
- **Static:** the fish is bare copper. The 20 k in series limits the current from a spark into the pin's own protection diodes. The fish is an easter egg, so it has no separate clamp diode.

### MCW output

Assembled by JLCPCB (all Basic parts), off by default. Turn it on and pick a built-in keyer on the config page.

- **Tone:** GP3 PWM → R12 47 k → R13 1 k to GND, about 70 mV peak (mic level) → C17 1 µF DC block → TONE pad. C16 100 nF across R13 rolls off above about 1.6 kHz.
- **PTT:** GP4 → Q2 gate, source on GND, drain on the PTT pad (open drain).
- **Transmit timeout:** 60 s of continuous key-down drops the tone and PTT until every input is released.
- **Sequence:** PTT first, tone 60 ms later, PTT held for the "PTT hang" time after the last element.
- **Level:** too loud at the other station → raise R12 (68–100 k). Too quiet → raise R13 (2.2 k).
- **Kenwood two-pin radios (e.g. AnyTone AT-D878UV II Plus),** per Miklor's pinout: TONE → 3.5 mm ring (mic +), PTT → 3.5 mm sleeve (mic − / PTT), GND → 2.5 mm sleeve. Confirm with a meter first: touching the two sleeves together should key the radio (low power, dummy load).

### Back art and markings

- **Back:** the band photo as an Atkinson dither in the bottom silkscreen (0.15 mm dots), the fish (touch key) and flower (ground) in exposed copper, "9V1NE" and "cwfren" at the USB-C end with "9V1NE" and "BLUSH" in Morse between them, and "MCW" beside the MCW pads.
- **Top:** 9V1NE, `v1.0.0` and "CW NR7Y" at the USB-C end; PC and RADIO beside the switch; "Designed in Singapore" (0.5 mm) along the edge, centred on C4, C5 and C6; BOOT at the jack and T=DIT, R=DAH together in the jack-end corner; pin-1 dots at U1 and U2.
- **Hidden under parts:** "9V1NE" and "73" in Morse under the jack, a fish under the buzzer, and "HI" under the BOOT button.

## Files

| Path | What |
|---|---|
| `order/paddle-keyer_v1.0.0_gerbers.zip` | Upload to JLCPCB |
| `order/paddle-keyer_v1.0.0_BOM.csv`, `order/paddle-keyer_v1.0.0_CPL.csv` | Assembly files, top side |
| `docs/paddle-keyer_v1.0.0_schematic.pdf` | Schematic |
| `docs/paddle-keyer_v1.0.0_assembly.pdf` | Top and bottom drawings with designators, pad-1 marks and the placement table |
| `docs/paddle-keyer_v1.0.0_BOM_full.csv` | Manufacturer, MPN, LCSC, Basic/Extended, Economic eligibility and stock per line |
| `renders/` | Both sides rendered from the Gerbers; block diagram |
| `source/` | Readable tscircuit source, pad-level netlist, KiCad schematic (see `source/README.md`) |
| `design/` | Scripts that regenerate the order files, the art, and the checks with their results (see `design/README.md`) |
| `firmware/` | Firmware v1.4.0 and the settings page |

## Fabrication notes

FR-4 TG135, 2 layers, 1.6 mm, 1 oz outer copper, HASL, green mask, white silkscreen, IPC-A-610 Class 2. Tented vias, 0.3/0.6 mm vias, 0.15/0.15 mm trace and gap, copper ≥0.38 mm from the edge: all standard. The fish and flower on the back are deliberate mask openings (exposed copper). Assembly: Economic, top side only.

## Ordering from JLCPCB

1. Upload `order/paddle-keyer_v1.0.0_gerbers.zip` on its own. JLCPCB should detect 2 layers and 15.0 × 61.7 mm. Settings: FR-4, 1.6 mm, 5 pcs, single PCB, HASL, green, tented vias, standard (ink-jet) silkscreen, "Remove Mark". Everything else default. High-precision silkscreen isn't needed: on the v1.0.0 adapter, ink-jet printed separate dots from 0.12 mm, and this board's finest silk is the photo's 0.15 mm dots and 0.5–0.6 mm text (silkscreen resolution in the adapter's [`NOTES.md`](https://github.com/nnamon/quansheng-paddle-adapter/blob/main/NOTES.md)).
2. PCB remark: "The fish and flower on the bottom are intentional exposed copper (mask openings), and the bottom silkscreen photo is intentional artwork; please keep as designed. Please do not add tooling holes, order numbers or marks inside the board outline."
3. PCB Assembly: Economic, top side, 5 boards. Upload `order/paddle-keyer_v1.0.0_BOM.csv` and `order/paddle-keyer_v1.0.0_CPL.csv`. Assembly remark: "Top-side assembly only. K1 slide switch: pin 1 on the side marked RADIO. FB1–FB3 are ferrite beads. J2 (audio jack) overhangs the board end by 2.5 mm and J1's front sits about 0.2 mm past the other end, both by design. If edge rails are needed, please add them outside the board outline; no tooling holes or marks inside it."
4. Re-check stock at order time. Thinnest on 25 Oct 2026: J2 jack 895, BZ1 buzzer 1,469, U2 flash 2,256. K1 switch 41,085.
5. Keep parts-placement confirmation on, and check these in the preview.
   - K1 switch: pad 1 (tip) on the RADIO-label side. K1 is symmetric, so a 180° turn would still work electrically; which slider position is RADIO is set by the part itself and measured at bring-up step 1.
   - BZ1 pad 1 = +; D1 pad 1 = cathode; LED1 pad 1 = anode.
   - FB1–FB3 are ferrite beads (C1002), not resistors; they have no polarity.
   - J1 opening at the board edge.
6. The CPL rotations were solved against JLCPCB's own footprints (`design/checks/results/cpl.txt`). Don't use tscircuit's pick-and-place file.
7. Record the order (date, options) in `NOTES.md`.

## Expected costs

- **Extended parts:** 6 (J1, J2, U1, U2, BZ1, K1), about $3 each in loading fees. All other lines are Basic.
- **Edge rails:** JLCPCB may ask to add them for assembly on a 15 mm wide board (small fee).
- **"Remove Mark":** a small fee; "Specify location" is free if you keep the mark.

## First use

1. Set the switch to PC and plug into a PC. A blank RP2040 shows up as the RPI-RP2 drive. Drag `firmware/paddle-keyer_fw_v1.4.0.uf2` onto it.
2. It comes back as keyboard + MIDI + serial, plus a KEYER drive (firmware v1.3.2 or later). Open `CONFIG.HTM` on the KEYER drive, or `firmware/config.html`, in Chrome or Edge and click "Connect".
3. Set the keyer, the standalone keyer, speed, swap, output, keys, sidetone, MCW and touch key, then click "Save to keyer".
4. To update later, click "Update firmware…" on the page, or hold BOOT while plugging in.

Many power banks switch off with this board on them; "Known issues" says which kinds work.

Cables: a stereo TRS plug for the paddle (a mono plug grounds the ring, which reads as a stuck dah); a USB-C to USB-C cable that carries data for the radio.

## Verification

Record for v1.0.0, 25 Oct 2026, re-run on the v1.0.0 order files. Results files are in `design/checks/results/`. v1.0.0 differs from v0.3.0 only in the top silkscreen version text (and every file's creation timestamp); BOM and CPL are identical.

| Check | Result |
|---|---|
| JLCPCB DFM (`jlc_dfm.py`) | PASS, 0 errors, 0 warnings. Known: the USB-C peg holes are 0.171 mm from pads, as in JLCPCB's footprint. |
| Gerber connectivity (`conn.py`, `gerber_netcheck2.py`) | 45 nets, each one copper group; no opens, shorts or floating copper. PASS. |
| Clearances (`clear.py`) | Copper gaps ≥0.150 mm, copper to edge ≥0.40 mm, no thin necks. Holes of different nets ≥0.563 mm (rule 0.50 mm, project target 0.56 mm). |
| Mask and paste (`mask.py`) | Only intended openings (fish, flower, bottom pads). One DIT via sits 0.13 mm from Q3 pad 2, its own net; tented. RP2040 exposed pad 4 paste windows, 65 %. |
| Mask dams | Every dam between pads of different nets ≥ 0.20 mm (JLCPCB green: 0.2 mm), except 0.1998 mm between the 0.4 mm-pitch RP2040 and USB-C pins, set by JLCPCB's own footprints. |
| CPL vs footprints (`cpl.py`) | Every pad lands on its board pad; polarised parts and K1 0.000 mm; FB1–FB3 (JLCPCB's L0603 footprint) within 0.125 mm, like the other passives. |
| 3D bodies (`bodies3d.py`) | 48 bodies, all ≥0.35 mm apart, none over another part's pads. |
| Source vs routed design (`source/compare_netlist.py`) | 45 nets, IDENTICAL. |
| Parts (JLCPCB API) | 26 lines, all Economic-eligible and in stock. |
| RP2040 ground | Exposed pad joins the bottom pour through two GND vias: (−0.87, −5.41) from the router and (−1.95, −4.90) with a 0.3 mm trace, on a spot kept clear during routing (`RESERVE` in `dsn_fix.py`). |
| Firmware | Builds reproducibly (see `firmware/README.md`). Not tested on hardware at the time (firmware v1.0.0 first ran on a board on 1 Nov 2026, `NOTES.md`). |

`CHANGELOG.md` lists what changed from v0.2.3 to v0.3.0 under v0.3.0; the Gate 1 and Gate 2 reviews of v0.3.0 below cover those changes.

### Final review of v1.0.0, 25 Oct 2026

A fresh reviewer with its own scripts checked the order files end to end before ordering: checksums, connectivity from the Gerbers (45 nets, 0 opens, 0 shorts), DFM, every CPL placement against JLCPCB's live footprints, all 26 BOM lines against the parts API, the circuit against datasheets, the firmware against the netlist, and the difference from v0.3.0 (top silkscreen version text only). Verdict: send the order files as they are.

| # | Severity | Finding | Closed by |
|---|---|---|---|
| V1 | SHOULD-FIX | Ordering steps didn't select Remove Mark or carry the no-marks remark | Steps 1–3 rewritten: Remove Mark, a PCB remark and an assembly remark |
| V2 | SHOULD-FIX | No v1.0.0 lines in `TAGS.tsv` | Added |
| V3 | NOTE | "A 180° turn would swap RADIO and PC" is wrong: K1 is symmetric | Step 5 corrected |
| V4 | NOTE | Every file's timestamp changed, not only the drill files' | Verification corrected |
| V5 | NOTE | Tightest mask dams 0.1998 mm (fine-pitch footprints) | Verification corrected |
| V6 | NOTE | EasyEDA's XC6206 symbol names pins 2/3 the other way; the board follows Torex's SOT-23 table | No change; JLCPCB places by pad |
| V7 | NOTE | J2 peg hole 0.285 mm from SWCLK copper on the bottom | Accepted |
| V8 | NOTE | Buzzer peak about 156 mA against 100 mA rated (about 40 mA average at the 25 % duty cap) | Bring-up step 5 checks it for heat |

### Gate 2 review of v0.3.0, 24 Oct 2026

Two fresh reviewers with their own scripts: one checked the circuit, datasheets, JLCPCB data, the radio's firmware and this firmware; the other rebuilt connectivity from the Gerbers and drills, checked DFM, mask, paste and bodies, and placed JLCPCB's own footprint at each CPL position. No BLOCKER.

Confirmed by the reviewers: netlist chain source → design → Gerbers identical (45 nets, 0 opens, 0 shorts, no floating copper); FB1–FB3 each between separate copper islands, the sleeve its own island; nothing of C18/C19 left anywhere; no capacitor or diode on the RADIO lines; 2N7002 I<sub>DSS</sub> ≤ 80 nA; all 26 BOM lines Economic-eligible and in stock; K1 pad 1 on the RADIO side; polarised parts 0.000 mm; RP2040 exposed pad on two working GND vias; PC-mode USB path unchanged; the README's account of the radio's read sequence matches `cwhardware.c`.

| # | Severity | Finding | Closed by |
|---|---|---|---|
| P1 | SHOULD-FIX | Firmware reported `"hw":"0.2.3"` | Firmware 0.2.5: version strings only (`"hw":"0.3.0"`) |
| P2 | SHOULD-FIX | `source/kicad/` schematic stale (no FB1–FB3) | Re-exported from the v0.3.0 source |
| P3 | NOTE | 2N7002 capacitance estimate double-counted Crss and isn't bounded at 0–3.3 V | "RADIO lines" corrected: typical and worst case |
| P4 | NOTE | The firmware account leaves out the timing; a simple model predicts the v1.0.0 adapter would fail every read, so the mechanism is unproven | Timing budget and "What this doesn't explain" added; acceptance test 6 decides |
| P5 | NOTE | README pointed to the adapter's `NOTES.md`, which on `main` has no record of the latch | Points to this project's `NOTES.md`; the adapter's record was on nnamon/claude-pcb#3 and is now in the adapter's [`NOTES.md`](https://github.com/nnamon/quansheng-paddle-adapter/blob/main/NOTES.md) |
| P6 | NOTE | Unused `100pF` entry left in `gen.py` | Removed |
| F1 | SHOULD-FIX | Mask dam between C10 pad 1 (3V3) and C11 pad 2 (GND) 0.150 mm; JLCPCB green needs 0.2 mm | C10 moved 0.1 mm: 0.25 mm. Re-poured, all checks re-run |
| F2 | SHOULD-FIX | v0.3.0 missing from CHANGELOG, NOTES and TAGS.tsv at the reviewed commit | Added |
| F3 | NOTE | Changes since v0.2.3 incomplete (flower opening, hidden fish, Morse, small marks moved) | Listed under "Verification"; now in `CHANGELOG.md`, v0.3.0 |
| F4 | NOTE | J1's front sits 0.2 mm past the board edge, not flush | Assembly remark and README corrected (true of v0.2.3 too) |
| F5 | NOTE | Exposed pad joins only the bottom pour; the v0.2.2 closure note said it also joins the top pour | Verification row states the v0.3.0 copper |
| F6 | NOTE | 0.12 mm copper sliver on the fish outline at (1.03, −26.02) | Cosmetic, exposed copper; accepted |
| F7 | NOTE | 2.1 % of the bottom photo's silk is under 0.15 mm (README said about 1.8 %) | Cosmetic; noted here |

### Gate 1 review of v0.3.0, 24 Oct 2026

A fresh reviewer checked the first v0.3.0 circuit (beads FB1/FB2 plus 100 pF C18/C19 on the switch side) against checks 1–6, with its own scripts. No BLOCKER. Reading the NR7Y firmware afterwards showed the capacitors would slow the radio's dah read, so C18/C19 were removed before layout, and the Gate 2 pins reviewer checked the final circuit.

| # | Severity | Finding | Closed by |
|---|---|---|---|
| G1 | SHOULD-FIX | Nothing shows the filter cures the latch: the adapter already had 1 nF and an ESD diode at the radio's port and still latched | Requirement 4, acceptance test 6 and an assumption added; the firmware reading changed the design to low capacitance (see "RADIO lines") |
| G2 | SHOULD-FIX | README still described v0.2.3 | Updated |
| G3 | NOTE | Common-mode current on the paddle cable not blocked; a bead in the sleeve would | FB3 added |
| G4 | NOTE | The shunt 100 pF can resonate with the radio cable at 145 MHz | Moot: capacitors removed |
| G5 | NOTE | A kV discharge could crack a 50 V 0402 capacitor | Moot: capacitors removed |
| G6 | NOTE | Beads are drawn as 600 Ω resistors; a BOM reader could substitute a resistor | BOM comment "600R@100MHz bead", full BOM and ordering notes name the part |
| G7 | NOTE | Bring-up should check the new parts with a meter | Bring-up step 1 |

### Gate 2 review of v0.2.2, 24 Oct 2026

Two fresh reviewers who had not seen the design reasoning, each with their own scripts: one checked every pin and block against the datasheets and the firmware against the netlist; the other rebuilt connectivity from the Gerbers and drills, checked DFM, paste and mechanical clearances, and placed JLCPCB's own footprint at each CPL position. No BLOCKER. Their scripts are not in this repo.

Confirmed by the reviewers: every pad-to-function mapping against its datasheet; Gerber copper matches `source/netlist.csv` (38 multi-pad nets, no opens, shorts or floating copper); every CPL part lands pad n on pad n with 0.000 mm error on ICs, transistors, diodes, connectors and K1; K1 rotation puts pad 1 (RADIO, tip) on the RADIO side, and the datasheet drawing shows the slider joining the common to the throw on its side; all 25 BOM lines Economic-eligible and in stock.

| # | Severity | Finding | Closed by |
|---|---|---|---|
| 1 | SHOULD-FIX | RP2040 ground (exposed pad only) reached the bottom pour through one 0.22 mm trace and one via | Added a second GND via at (−1.95, −4.90) mm, inside both pours, with a 0.3 mm trace to the pad. Vias inside the pad were not used: that area on the back is a face in the photo, and vias there would also sit under the paste windows. The top pour now also joins the pad through the new trace. |
| 2 | SHOULD-FIX | DAH and BZ_GATE vias 0.501 mm apart (rule 0.50 mm) | BZ_GATE via moved 0.12 mm; 0.564 mm now |
| 3 | SHOULD-FIX | Crystal (CL 20 pF, ESR 80 Ω) outside the RP2040 guide's reference | Waiver below; start-up tested at bring-up |
| 4 | SHOULD-FIX | Buzzer drive numbers wrong in the docs; R11/R14 only safe because of the firmware duty cap | Docs and source comment corrected; firmware 0.2.3 clamps every saved setting on load; waiver below |
| 5 | SHOULD-FIX | Switch on RADIO with a PC or power bank reads as both paddles held: endless squeeze, PTT keyed if MCW is on | Firmware 0.2.3: silent, PTT off, LED blinking after 5 s of both paddles with no host |
| 6 | SHOULD-FIX | No transmit timeout on PTT | Firmware 0.2.3: 60 s limit, reset when every input is released |
| 7 | SHOULD-FIX | Source and schematic used R_A, R_B, C_F, C_DC, Q_PTT; order files use R12, R13, C16, C17, Q2; Y1 had no LCSC code in the source | Source renamed, Y1 given C9002; `compare_netlist.py` maps the routed design's names |
| 8 | SHOULD-FIX | Labels below JLCPCB's character height | Waiver below |
| 9 | SHOULD-FIX | Silkscreen under part bodies: fish and +/− under BZ1, Morse under J2, "HI" under SW1, K1's own outline | Waiver below |
| 10 | NOTE | R3/R4 are 22 Ω; the guide uses 27 Ω | Kept: 22 Ω is Basic, 27 Ω (C25100) is Extended; full-speed USB works with either |
| 11 | NOTE | RUN floats on the internal pull-up | Kept: the datasheet allows it; the Pico does the same |
| 12 | NOTE | Default sidetone (650 Hz) is far below the buzzer's 4 kHz peak | Bring-up checks loudness; pitch goes to 1500 Hz on the config page |
| 13 | NOTE | No external gate pull-downs on Q1 and Q2 | Kept: RP2040 GPIOs reset with pull-downs |
| 14 | NOTE | No ESD parts on VBUS, D+/D−, tip/ring, TONE, PTT or the fish | Accepted for a hobby device; the 2N7002s and 20 kΩ protect the GPIOs |
| 15 | NOTE | XC6206 is rated 6 V in, 7 V absolute | No PD negotiation; QC entry is blocked by the D+/D− levels in both positions |
| 16 | NOTE | K1 land pattern (1.2 × 2.0 mm pads) differs from the datasheet's (1.0 mm wide) | Kept: JLCPCB's own footprint, placed with 0.000 mm error |
| 17 | NOTE | Mask openings have zero expansion | Accepted: smallest dam 0.150 mm |
| 18 | NOTE | Vias open on the bottom inside the debug GND pad and the fish | Accepted: same net; the GND one takes some solder when that pad is soldered |
| 19 | NOTE | Traces, gaps and top silk lines at exactly 0.150 mm; J1 peg holes 0.171 mm from pads | Accepted: inside JLCPCB limits; the peg holes match JLCPCB's footprint |
| 20 | NOTE | About 1.8 % of the bottom photo's silk is thinner than 0.15 mm | Cosmetic |
| 21 | NOTE | J2 overhangs the board end by 2.5 mm | Added to the assembly remark |
| 22 | NOTE | `design/final.circuit.json` says 1.4 mm thick | Not in the Gerbers; order 1.6 mm |

### Second review of v0.2.3, 24 Oct 2026

An outside reviewer audited the v0.2.3 package (source, footprints, firmware, archived check outputs; they could not run the Gerber geometry checks themselves). No wiring defect found.

| # | Severity | Finding | Closed by |
|---|---|---|---|
| R1 | SHOULD-FIX | Switch on RADIO with a host plugged in: up to 5 s of buzzer and PTT before the both-paddles guard trips | Firmware 0.2.4: outputs arm only after both paddle inputs read open for 200 ms after power-up |
| R2 | SHOULD-FIX | The both-paddles guard assumes the host's pull-downs read as held; with 14.25–24.8 kΩ against 50–80 kΩ pull-ups the inputs sit at 0.5–1.1 V, either side of the 0.8 V threshold | Firmware 0.2.4 covers both cases (open: nothing keys; held: never arms); README no longer says the guard always trips |
| R3 | SHOULD-FIX | Buzzer resistors are not protected against a stuck-on Q1 or firmware without the duty cap | Already waived (below); single-fault risk accepted for the prototype |
| R4 | SHOULD-FIX | Which switch contacts close in each position is not provable from the footprint | Bring-up step 1 measures it before first use |
| R5 | NOTE | USB-C peg holes 0.171–0.213 mm from copper | JLCPCB's own footprint; already listed |

### Waivers

- **Crystal.** The YXC X322512MSB4SI (C9002, Basic) has ESR ≤ 80 Ω and CL 20 pF; the RP2040 guide is tuned for CL 10 pF, ESR 50 Ω. Acceptable because the core waits 64 ms for the oscillator (the guide's mitigation) and bring-up step 4 tests start-up over 20 power cycles, cold and warm. It would be unacceptable if any of those starts fail; then change to a CL 10–12 pF, ESR ≤ 50 Ω crystal with 15 pF caps.
- **Buzzer resistors.** R11/R14 are in rating only at the firmware's 25 % duty cap. Acceptable because the cap is in `buzzLevel()`, every saved setting is clamped on load, and the 1 s watchdog drops the gate if the firmware hangs. It would be unacceptable for firmware that drives GP2 without the cap.
- **Small text.** "Designed in Singapore" is 0.5 mm tall and BOOT, PC, RADIO, T=DIT and R=DAH are 0.6 mm, below JLCPCB's 0.8 mm minimum character height (1.0 mm recommended, [JLCPCB character design specifications](https://jlcpcb.com/blog/character-design-specifications)). Strokes meet the 0.15 mm minimum. The owner allows text this small because JLCPCB's ink-jet print has proved finer than its stated minimum in practice: on the adapter it printed separate dots from 0.12 mm. None of these labels is needed to assemble the board, so if letters print soft or merge, building and using it are unchanged. It would be unacceptable for a polarity or assembly mark.
- **Silkscreen under parts.** The fish under BZ1, the Morse under J2 and "HI" under SW1 are hidden on purpose; K1's outline is part of its footprint. BZ1's +/− marks are hidden too; its orientation is checked by the CPL (0.000 mm) and the placement preview instead. It would be unacceptable for a mark someone needs after assembly.
- **JLCPCB online DFM "THT to SMD" flags.** Expected; the online DFM has not been run on this board. J1's four plated shell legs are 0.3–0.4 mm from J1's own GND pins and 1.1 mm from its VBUS pins (fixed by the footprint, same as JLCPCB's own), 1.72 mm from K1 pads 1 and 3, and 1.45 mm from the PTT pad on the bottom. v0.2.1a showed the same J1 flags. JLCPCB places J1 as a surface-mount part.

## Assumptions only the board can confirm

- Which end of the slide is RADIO comes from the datasheet drawing, which shows the knob and the closed contacts together; it has no written switching table. Bring-up step 1 confirms it.
- The buzzer is loud enough at 20 Ω and up to 1500 Hz.
- The fish touch key threshold works through HASL and a dry finger.
- The MCW level suits the target radio.
- The USB-C plug's overmould clears the switch knob.
- The low-capacitance RADIO path and the beads remove or greatly reduce the dah latch (acceptance test 6). The mechanism above comes from reading the firmware and has not been measured on the radio, whose own capacitance on D+/D− and pull-up value are unknown.

## Bring-up

1. **Switch sides,** before plugging into anything. With no cable, set the switch to RADIO and measure: K1 pad 2 to pad 1 (D+ to tip) and pad 5 to pad 4 (D− to ring) read 0 Ω. If they read open and pads 2–3 / 5–6 read 0 Ω instead, the labels are swapped: record it in the errata and use the switch the other way.
   **Filter parts:** jack tip to K1 pad 1, ring to pad 4 and sleeve to GND each read under 1 Ω (FB1, FB2, FB3 fitted; open = missing bead).
2. Before power: acceptance test 1, and VBUS to GND > 1 kΩ, 3V3 to GND > 1 kΩ.
3. First power from a current-limited 5 V supply at 200 mA, switch on PC. Idle current about 25–40 mA. 3V3 = 3.3 V ± 3 %.
4. **Crystal start-up.** Flash the firmware. Power-cycle 20 times from the PC and check it enumerates every time; repeat with the board cold (from a fridge) and warm (about 50 °C). Any failure: see the crystal waiver.
5. Run acceptance tests 2 to 5. Check the buzzer is loud enough at 650 Hz and at 1500 Hz, and that it and R11/R14 are only warm after a minute of continuous sidetone at full volume.
6. **Misuse.** Switch on RADIO, plug into a PC: no sound and no PTT at any time, LED blinking if the paddles read held. Set MCW on, hold a straight key 60 s: PTT drops.
7. Record results and any errata in `NOTES.md` and below.

## Known issues (errata)

- **v1.0.0: no power indicator.** LED1 is driven by GP25, so a blank board shows no light; the only sign of power before flashing is the RPI-RP2 drive on the PC. Not a fault. v2.0.0 candidate: a power LED on 3V3 through about 4.7 k (well under 1 mA).
- **v1.0.0: power banks switch off when idle.** The board draws about 25–30 mA between elements and averages about 65 mA while keying at full volume, and many banks treat that as nothing connected. Firmware v1.2.0 to v1.3.4 drew keep-alive pulses (v1.3.4: about 65 mA averaged); v1.4.0 removes them. The owner's bank switches off even while keying at full volume, so its threshold is above what the buzzer circuit can draw within rating. The USB data lines can't help: banks switch off on output current, and the CC pins have only R1/R2 (no PD controller). Use a bank with a low-current or always-on mode (often a double press of its button), a USB keep-alive dongle, or a wall charger. v2.0.0 candidate: a dedicated load of about 150 mA, or a PD sink controller.
