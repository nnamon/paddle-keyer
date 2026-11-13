# Paddle keyer notes

## Status per version

| Version | Date | Status |
|---|---|---|
| v0.0.2 | 21–22 Oct 2026 | Designed, two independent reviews passed. Never ordered. Predates the versioning scheme. |
| v0.2.1a (relay) | 23 Oct 2026 | v0.0.2 with the version text changed on the top silkscreen. Checks re-run, PASS. Not ordered. |
| v0.2.1b (switch) | 23 Oct 2026 | Relay replaced by a RADIO/PC slide switch, re-routed. Checks PASS. Taken forward as v0.2.2. Not ordered. |
| v0.2.2 | 24 Oct 2026 | v0.2.1b chosen as the board to take forward, with "Designed in Singapore" added to the top silkscreen. Checks PASS. Gate 2 review by two independent reviewers; its fixes are v0.2.3. Not ordered. |
| v0.2.3 | 24 Oct 2026 | Fixes from the Gate 2 review of v0.2.2: no BLOCKER; 9 SHOULD-FIX and 13 NOTEs closed (README). Second GND via at the RP2040 pad, BZ_GATE via moved. Not ordered. |
| v0.3.0 | 24 Oct 2026 | Beads on the RADIO path (tip, ring, sleeve), no capacitors there; re-routed. Gate 1 and Gate 2 passed (no BLOCKER; findings closed in the README), checks PASS. Not ordered. |
| v1.0.0 | 25 Oct 2026 | v0.3.0 with the version text changed; first spin. Ordered 25 Oct 2026 (W2026102506498740). |
| Firmware v0.2.1 | 23 Oct 2026 | Builds; not tested on hardware. |
| Firmware v0.2.2 | 24 Oct 2026 | Version strings only. Builds; not tested on hardware. |
| Firmware v0.2.3 | 24 Oct 2026 | Transmit timeout, RADIO-position detection, settings clamp. Builds; not tested on hardware. |
| Firmware v0.2.4 | 24 Oct 2026 | Outputs arm only after the paddle inputs read open (second review). Builds; not tested on hardware. |
| Firmware v0.2.5 | 24 Oct 2026 | Version strings for board v0.3.0. Builds; not tested on hardware. |
| Firmware v1.0.0 | 25 Oct 2026 | Version strings for board v1.0.0. Ran on the first board 1 Nov 2026. |
| Firmware v1.1.0 | 1 Nov 2026 | Volume changes loudness (carrier-chopped pulse), mute checkbox. Handed out for testing. |
| Firmware v1.2.0 | 1 Nov 2026 | v1.1.0 plus power-bank keep-alive. Handed out for testing. |
| Firmware v1.3.0 | 1 Nov 2026 | v1.2.0 plus the settings drive and a redesigned settings page. Handed out. |
| Firmware v1.3.1 | 1 Nov 2026 | Settings page restyled in Apple's settings style. Handed out; the drive didn't show without holding dit. |
| Firmware v1.3.2 | 1 Nov 2026 | Settings drive on every plug-in. Handed out; buzzer screeched, worse with more finger on the fish. |
| Firmware v1.3.3 | 1 Nov 2026 | Buzzer tone timed by DMA from the carrier counter. Handed out; keep-alive (0.3 s every 5 s) still let the power bank switch off. |
| Firmware v1.3.4 | 1 Nov 2026 | Keep-alive pulse a quarter of the interval (1.25 s at 5 s). Handed out; the bank switched off even while keying at full volume. |
| Firmware v1.4.0 | 1 Nov 2026 | Keep-alive removed. Builds; not tested on hardware. |

Versions before v1.0.0 were pre-production (MAJOR 0). The relay board v0.2.1a was dropped on 24 Oct 2026, because the switch removes the risks of a relay placed 180° (its coil has a polarity) and of a radio or cable that supplies 5 V. Its files are in the folder `A_relay/` at commit `6de9870`, the `v0.2.1a` line in `TAGS.tsv` (commit `4f3f602` in claude-pcb).

## Orders

| Version | Placed | Received | Options |
|---|---|---|---|
| v1.0.0 | 25 Oct 2026, order W2026102506498740 | | 5 boards; FR-4, 2 layers, 1.6 mm, HASL, green, white standard (ink-jet) silkscreen, tented vias, Remove Mark; Economic assembly, top side, 5 boards, placement confirmation on; LED1 matched from the parts library (C2286) |

## Bring-up logs

### v1.0.0, from 1 Nov 2026

- Bring-up step 1 meter checks done (the owner ticked them in the bring-up plan).
- Flashed firmware v1.0.0 through the RPI-RP2 drive.
- Keys the Quansheng in RADIO mode (acceptance test 4): works.
- No light on a blank board: LED1 is on a GPIO. Logged as an erratum and a v2.0.0 candidate.
- Not yet recorded: the crystal start-up count (step 4), VBand/Vail (acceptance test 2), power bank (test 3), buzzer loudness and heat (step 5), and the 5 W dah-latch test (test 6). What the buzzer and the owner's power bank did with firmware v1.0.0 to v1.3.4 is in the firmware rows above and in `CHANGELOG.md`.

## Decisions

- **Radio gives no 5 V** (tested 2026-10: the Quansheng did not power a USB power meter or a phone as a sink; with a power bank as input only the bank turned on). That made the relay's rest state a safe default for radio mode in v0.0.2, and it means the RP2040 is unpowered in radio mode.
- **Relay vs switch.** v0.0.2 used a 5 V relay so the mode is picked by whether 5 V is present. A manual switch was asked for as a fail-safe. Relay plus switch was tried (68.7 mm board) and rejected as redundant. The relay-only (A) and switch-only (B) boards were both kept until 24 Oct 2026, when the switch board was chosen.
- **Switch part.** No slide or DIP switch at JLCPCB is Basic. MS-22D28 (C963205) is Standard-assembly only. MST22D18G2 (C431544) is Economic, Extended, 41k in stock, with no locating holes, so nothing reaches the back art.
- **Fish touch key.** fish → 2 × 10 k → GP18, 1 M to GND, off by default. No extra ESD part: it's an easter egg.
- **Flower petals** are not wired to GPIOs (static and resistor cost for no real use). Spare GPIOs are not brought out.
- **JLCPCB online DFM "THT to SMD"** flags from J1's shell legs are accepted (README, "Waivers").

## Back art

- Band photo: crop 3, Atkinson dither, 0.15 mm dots. Top-right corner erased (`art/art_erase.json`), left foliage cut along the person outline (`art/trim_bg.py`), the boy on the right added back with only head and face, moved 1.5 mm down, add-only (`art/person_right_down2.png`). Ink mask: `art/band_a3_right_down2.png`.
- Fish and flower in exposed copper. Flower 6.5 mm on v0.2.1a (relay), 5.1 mm on v0.2.1b (switch).
- "9V1NE" and "cwfren" at the USB-C end; Morse "9V1NE" (rows 9V / 1NE) and "BLUSH" (BL / USH) between them; "MCW" by the MCW pads.
- All silkscreen text thickened 0.02–0.03 mm so thin strokes reach 0.15 mm.

## Lessons

### Ordering and parts
- Check Economic eligibility at part selection. The parts API's `componentProductType`: 0 = Economic OK, 2 = Standard only.
- JLCPCB hole-to-hole clearance between different nets is 0.5 mm edge to edge. With 0.3/0.6 mm vias that is 0.2 mm copper between via pads, more than the 0.15 mm trace clearance.
- Not every common value is Basic: 27 Ω 0402 (C25100) is Extended, so 22 Ω (C25092) is used for the USB series resistors. Basic 1206 resistors exist only in some values; use two in series for odd values.
- JLCPCB's DFM tool runs only on their site. `jlc_dfm.py` reproduces its main checks from the Gerbers.
- The EasyEDA footprint API returns 403 at times; the scripts cache footprints in `eda_cache/`.

### Design review
- An independent reviewer found an overloaded 0402 buzzer resistor, a missing relay-coil clamp diode, a firmware stuck-key bug and 8 parts that did nothing. A second, split review (datasheet pins / Gerber copper and CPL) found the paste and firmware issues.
- Check I²R × duty in series resistors that drive coils or buzzers, cap duty in firmware, and add a watchdog.
- Every relay coil needs a clamp diode; bulk capacitance does not stand in for one.
- Host-driven outputs (a MIDI note-on) need a timeout.

### Bring-up (v1.0.0)
- A board whose only LED is on a GPIO looks dead until it is flashed. Put a power LED on the rail (now part of check 6 in [`GUIDELINES.md`](https://github.com/nnamon/pcb/blob/main/GUIDELINES.md)).

### Firmware (v1.1.0 to v1.4.0)
- A feature gated behind a hidden gesture (hold dit at plug-in) reads as broken to the person using it. Settings access has to work with nothing special done.
- Two builds handed out under one number (v1.1.0 twice, the second with the keep-alive) can't be told apart. Every build handed out gets its own version (now in `GUIDELINES.md`, nnamon/pcb).
- PWM duty on a magnetic buzzer is not a volume control: narrow pulses keep their harmonics near the buzzer's resonance, so the sound changes colour more than level. Scale the amplitude with a carrier instead.
- Don't time audio from an interrupt on the RP2040 when other code disables interrupts (the touch key's capacitance read does). Generate it in hardware: PWM plus DMA paced by the same PWM counter, so carrier and tone can't beat.
- A 0.3 s load pulse every 5 s (about 9 mA averaged) doesn't keep a power bank on. Size a keep-alive by its average current, and check it against the bank as well as the meter. The owner's bank switched off even while keying at full volume (about 65 mA averaged), so some banks need more than this board can draw; a v2.0.0 keep-alive needs its own load sized to about 150 mA.

### Layout and tooling
- Check imported pin names against the datasheet. tscircuit's JLCPCB import swapped the XC6206's VIN and VOUT.
- tscircuit shrinks paste apertures to 70 % × 70 %. `paste_fix.py` rewrites F_Paste 1:1 and windows the RP2040 exposed pad.
- Check part bodies with the real 3D models (`bodies3d.py`), not pads: it found the relay body on a transistor pad.
- When placing text automatically, treat part bodies as obstacles; otherwise text hides under parts.
- Keep a readable hand-written source; `compare_netlist.py` proves it matches the routed board.
- Freerouting 1.9 (under xvfb) works far better than 2.1. It ignored via-to-via clearance, so hole spacing is fixed afterwards by nudging vias. Put "no via" keepouts under labels, faces in the art and logos before routing (done for every label from v0.2.1b).
- tscircuit's silkscreen font is too thin. Labels are filled regions from Inter ExtraBold: 0.6 mm cap height, and 0.5 mm for "Designed in Singapore". The owner allows text below JLCPCB's 0.8 mm minimum because JLCPCB's ink-jet print has proved finer than that minimum in practice.
- The board version comes from `design/VERSION`, so the silkscreen always matches the file names.
- Changing the board length moves the USB-C peg holes; update `--known-npth` for `jlc_dfm.py`.

### Art
- Off-grid stippling looked more natural than grid dithering on the adapter; on this board the owner picked an Atkinson dither of the band photo.
- A global stretch with clipped shadows works better than local contrast boosts.
- Edits to the photo are add-only where possible, so neighbouring faces are not changed.

### Gate 2 review (v0.2.2 → v0.2.3)
- The RP2040's only ground is its exposed pad. Check how many vias join it to the ground pours; the router gave it one 0.22 mm trace and one via.
- The photo on the back limits where vias can go: faces have via keepouts, so a pad under a face cannot take vias inside it. Decide via spots before placing art, or keep art away from the MCU.
- Check the misuse cases of every mode switch (each position with each thing that can be plugged in), and give every keying output a timeout.
- Read the buzzer's coil resistance from its datasheet before sizing the series resistor (12 Ω, not the 30 Ω assumed earlier).
- A timeout guard against a wrong switch position still lets the outputs run until it trips. Arm keying outputs only after every input has read idle since power-up.
- Don't assume a host's USB pull-downs read as a logic low through a pass FET: 14.25–24.8 kΩ against 50–80 kΩ internal pull-ups lands either side of VIL.

### RADIO path (v0.3.0)
- The v1.0.0 adapter's dah latch looked like RFI (worse at 5 W, rarer at 20 mW, worse warm). A ferrite on the paddle cable did not cure it. Reading the radio's firmware explained it: NR7Y discharges D+/D− for 20 µs, then samples them while they charge through the MCU's internal pull-up, dah first and with no settle delay, and an ambiguous read keeps the last state. Capacitance on the line, a warm (weaker) pull-up and RF all push a released dah into that state.
- When another device's input misbehaves, read its firmware first. RF capacitors, the textbook fix, would have made this one worse.
- The KI6CR adapter silkscreened "NR7Y USB" has only the two connectors: a useful reference for what the radio expects.
- A multimeter on its 200 µA range across D− didn't key the radio and read 0.0 µA, while the fuse tested good. Either that range is damaged or the radio reads the pin in a way a meter shunt doesn't disturb; unresolved.
