# Paddle keyer: RP2040 USB keyer with radio passthrough

A 15.0 × 61.7 mm board with a USB-C socket at one end and a 3.5 mm paddle jack at the other. On a PC it is a VBand keyboard and a Vail MIDI keyer. On a power bank it is a practice oscillator. Plugged into a Quansheng UV-K5/K1 it passes the paddle straight through to the radio, like the [`quansheng-paddle-adapter`](../quansheng-paddle-adapter/).

There are two boards. They differ only in how the USB data lines are switched between the RP2040 and the paddle:

| Board | Version | Mode select | Folder |
|---|---|---|---|
| A, relay | **v0.2.1a** | Omron G6K-2F-Y 5 V relay. Picks PC mode by itself when the USB-C port has 5 V. | [`A_relay/`](A_relay/) |
| B, switch | **v0.2.1b** | SHOU HAN MST22D18G2 slide switch, set by hand to RADIO or PC. | [`B_switch/`](B_switch/) |

Status: designed and checked, **not ordered**, no Gate 2 review on this version yet (see "Verification" below). Firmware v0.2.1 is shared by both boards and is in [`firmware/`](firmware/).

## Requirements brief

1. **PC:** the paddle works with VBand (Left Ctrl = dit, Right Ctrl = dah) and Vail (USB MIDI), with buzzer sidetone and a settings page.
2. **Power bank:** a practice oscillator with a built-in iambic keyer and the buzzer.
3. **Quansheng radio (C-to-C data cable):** the paddle's tip and ring reach the radio's USB D+ and D− with no power, as on the v1.0.0 adapter. The radio gives no 5 V on its USB-C port (tested with a phone and a USB power meter as sinks).
4. **Optional MCW out:** a mic-level tone and a PTT switch on bottom pads, for an FM radio's mic input. Off by default.
5. **JLCPCB Economic assembly,** all parts on the top, no hand-soldered parts needed for 1–3.

Acceptance tests (run at bring-up):

| # | Test | Pass |
|---|---|---|
| 1 | Meter, no USB-C cable, paddle in (B: switch on RADIO): dit held → D+ to GND, dah held → D− to GND, D+ to D− open | All three |
| 2 | PC: enumerates as keyboard + MIDI + serial; VBand and Vail key from the paddle | Both sites key |
| 3 | Power bank (B: switch on PC): iambic keying in the buzzer | Clean dits and dahs |
| 4 | Quansheng with NR7Y CW firmware (B: switch on RADIO): radio keys from the paddle | Radio sends CW |
| 5 | Config page: change speed, save, unplug, replug | Setting kept |

## Circuit (both boards)

| Block | Parts | Notes |
|---|---|---|
| USB-C socket | J1, R1/R2 5.1 k | The CC pull-downs make a C-to-C cable deliver 5 V. Both D+ pads and both D− pads are bridged, so the cable goes in either way up. |
| Mode select | K1 (+ D2 on board A) | See each board's README. |
| Paddle isolation | Q3/Q4 2N7002 (gates on 3V3) | Powered: they pass a closed contact to GP0/GP1, which have internal pull-ups. Unpowered: they disconnect the MCU, so the radio's pull-ups don't see an unpowered RP2040's protection diodes as a stuck key. |
| MCU | U1 RP2040, U2 W25Q32 4 MB flash, Y1 12 MHz (CL 20 pF) + C14/C15 33 pF + R5 1 k | Minimum design from the RP2040 hardware guide. RUN uses its internal pull-up, as on the Raspberry Pi Pico. |
| Power | U3 XC6206 3.3 V (pad 3 VIN, pad 2 VOUT, per the Torex datasheet), C2 4.7 µF, C3 10 µF | |
| Decoupling | C4–C6, C8–C10 100 nF (one per IOVDD), C13 100 nF (flash), C7/C11 1 µF (DVDD, VREG_VOUT), C12 1 µF (VREG_IN) | As the hardware guide asks. |
| Buzzer | BZ1 KLJ-5018, Q1 AO3400A, R11 + R14 2 × 10 Ω 1206 ¼ W in series, D1 1N4148W | 20 Ω total: about 100 mA and 3 V across the buzzer, its rated point. Held fully on, each resistor dissipates about 0.1 W. The firmware caps the duty at 25 % and a 1 s watchdog drops the gate if it hangs. |
| MCW out | R12 47 k, R13 1 k, C17 1 µF, C16 100 nF, Q2 AO3400A | See "MCW output". |
| Status LED | LED1 + R8 1 k on GP25 | Blinks 3 times at power-up, then lights with the sidetone. |
| Touch key | Exposed-copper fish on the back, R15 + R16 2 × 10 k in series, R17 1 M to GND, GP18 | See "Fish touch key". |
| BOOT button | SW1 XKB TS-1088 4 × 3 mm, beside the jack | Hold while plugging in: QSPI_SS is pulled low through R7 1 k and the RP2040 starts its USB bootloader. |

Block diagrams: `A_relay/renders/block_diagram.png`, `B_switch/renders/block_diagram.png`.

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
- **Top:** 9V1NE, the version (`v0.2.1a` or `v0.2.1b`) and "CW NR7Y" at the USB-C end, BOOT, T=DIT and R=DAH at the jack, pin-1 dots at U1 and U2.
- **Hidden under parts:** "9V1NE" and "73" in Morse under the jack, a fish under the buzzer, "HI" under the BOOT button, and on board A "Designed in Singapore" under the relay.

## Fabrication notes (both boards)

FR-4 TG135, 2 layers, 1.6 mm, 1 oz outer copper, HASL, green mask, white silkscreen, IPC-A-610 Class 2. Tented vias, 0.3/0.6 mm vias, 0.15/0.15 mm trace and gap, copper ≥0.38 mm from the edge: all standard. The fish and flower on the back are deliberate mask openings (exposed copper). Assembly: Economic, top side only.

## Expected costs

- **Extended parts:** 6 per board (J1, J2, U1, U2, BZ1, K1), about $3 each in loading fees. All other lines are Basic.
- **Edge rails:** JLCPCB may ask to add them for assembly on a 15 mm wide board (small fee).
- **"Remove Mark":** a small fee; "Specify location" is free if you keep the mark.

## First use

1. Plug into a PC (board B: switch on PC). A blank RP2040 shows up as the **RPI-RP2** drive. Drag `firmware/paddle-keyer_fw_v0.2.1.uf2` onto it.
2. It comes back as keyboard + MIDI + serial. Open `firmware/config.html` in Chrome or Edge and click **Connect**.
3. Set the keyer, the standalone keyer, speed, swap, output, keys, sidetone, MCW and touch key, then **Save to keyer**.
4. To update later: **Update firmware…** on the page, or hold BOOT while plugging in.

The board asks the PC for 150 mA. Some power banks switch off at this load (50–70 mA); use one with a low-current mode.

Cables: a stereo TRS plug for the paddle (a mono plug grounds the ring, which reads as a stuck dah); a USB-C to USB-C cable **that carries data** for the radio.

## Verification

Each board's README has its own record. Summary for v0.2.1a and v0.2.1b (23 Oct 2026), on the final order files:

| Check | Script | A relay | B switch |
|---|---|---|---|
| JLCPCB DFM (2-layer rules) | `design/checks/jlc_dfm.py` | PASS 0/0 | PASS 0/0 |
| Gerber connectivity vs netlist (two separate scripts) | `conn.py`, `gerber_netcheck2.py` | PASS, 42 nets | PASS, 42 nets |
| Copper gaps, necks, hole spacing | `clear.py` | ≥0.150 mm; holes ≥0.534 mm | ≥0.150 mm; holes ≥0.501 mm |
| Mask and paste | `mask.py` | OK, known items listed | OK, known items listed |
| CPL vs JLCPCB footprints | `cpl.py` | 0.000 mm on polarised parts | 0.000 mm on polarised parts |
| 3D part bodies | `bodies3d.py` | 46 bodies, ≥0.35 mm | 45 bodies, ≥0.35 mm |
| Source vs routed design | `source/compare_netlist.py` | IDENTICAL | IDENTICAL |
| BOM lines on JLCPCB parts API | `docs/*_BOM_full.csv` | 25 lines, all Economic OK, 19 Basic | 25 lines, all Economic OK, 19 Basic |

- The check scripts were written by an independent reviewer during the v0.0.2 Gate 2 review and were re-run here; no new independent reviewer has looked at v0.2.1a/b. Board A's only change from the reviewed v0.0.2 is the top-silkscreen version text. **Board B is a new circuit block and needs a Gate 2 review before it is ordered.**
- Both boards carry the known JLCPCB online "THT to SMD" flags from the USB-C shell legs (see each board's README).

## Assumptions only the board can confirm

- The relay (A) and switch (B) contacts behave as their datasheets say. On B, which end of the slide is RADIO is inferred from the part's usual action and must be confirmed with a meter (see `B_switch/README.md`).
- The buzzer is loud enough at 20 Ω and up to 1500 Hz.
- The fish touch key threshold works through HASL and a dry finger.
- The MCW level suits the target radio.
- The USB-C plug clears the switch knob (B) and the relay body (A) on a typical cable overmould.

## Bring-up

1. Before power: meter test 1 above, and VBUS to GND > 1 kΩ, 3V3 to GND > 1 kΩ.
2. First power from a current-limited 5 V supply at 200 mA. Idle current about 25–40 mA (A: plus about 30 mA for the relay coil in PC mode). 3V3 = 3.3 V ± 3 %.
3. Flash the firmware, then run acceptance tests 2 to 5.
4. Record results and any errata in `NOTES.md` and below.

## Known issues (errata)

None yet; no board has been built.
