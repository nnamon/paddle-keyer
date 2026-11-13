# Paddle keyer changelog

## Firmware v1.4.0, 1 Nov 2026 (board stays v1.0.0)

- Power-bank keep-alive removed (setting, `set keep_alive` and the page's Power bank group); the owner's bank switched off even while keying at full volume, about 65 mA averaged, so the pulses only added load and heat.

## Firmware v1.3.4, 1 Nov 2026 (board stays v1.0.0)

- Keep-alive pulse lengthened from 0.3 s to a quarter of the interval (1.25 s at 5 s, at most 1.5 s); the owner's power bank still switched off with 0.3 s pulses.

## Firmware v1.3.3, 1 Nov 2026 (board stays v1.0.0)

- Buzzer tone timed in hardware: the carrier runs at 128 times the pitch and DMA paced by its counter steps the 25 % pulse; v1.1.0 to v1.3.2 stepped it from a timer interrupt on a free-running 62.5 kHz carrier, and the touch key, USB interrupts and the carrier beat made it screech (the touch key reads with interrupts off, for longer with more finger on the fish).

## Firmware v1.3.2, 1 Nov 2026 (board stays v1.0.0)

- The KEYER settings drive appears on every plug-in, next to the keyboard; holding dit at plug-in is no longer needed (the owner expects to configure the keyer without a special step).

## Firmware v1.3.1, 1 Nov 2026 (board stays v1.0.0)

- Settings page restyled after Apple's grouped settings lists: switches for on/off settings, segmented controls for Sends and Keys, a group footer for each section's notes; the owner found the v1.3.0 page looked generated.
- Volume shows a true minus sign (−20 dB).

## Firmware v1.3.0, 1 Nov 2026 (board stays v1.0.0)

- Settings drive: hold the dit paddle while plugging in and the keyer also appears as a read-only drive, KEYER, with `CONFIG.HTM` and `README.TXT`; no separate download, and the page always matches the firmware.
- Settings page redesigned and rewritten to `STYLE.md`; long option text shortened so it fits its box.
- `make_page.py` embeds `config.html` in the firmware.

## Firmware v1.2.0, 1 Nov 2026 (board stays v1.0.0)

- Power-bank keep-alive: with no USB host, a 300 ms, about 150 mA pulse through the buzzer coil every 5 s (2–30 s, 0 = off), at the 62.5 kHz carrier and ramped, so it is silent. A power bank switched off a few seconds after the last key press at bring-up.
- Settings saved by v1.0.0 or v1.1.0 carry over with keep-alive 5 s.

## Firmware v1.1.0, 1 Nov 2026 (board stays v1.0.0)

- Volume now changes loudness: the buzzer's 25 % pulse is chopped by a 62.5 kHz carrier whose duty is the volume, logarithmic, 10 dB per 25 slider steps. v1.0.0 changed the pulse width, which changed the timbre more than the loudness (reported at bring-up).
- "Mute buzzer" checkbox on the config page (`set mute=1`), for VBand and Vail, which make their own sound. The LED still shows keying; MCW unaffected.
- Default volume 75 (−10 dB). Settings saved by v1.0.0 carry over with mute off.
- GP2 drive strength 12 mA and fast slew, for clean AO3400A switching at the carrier.

## v1.0.0, 25 Oct 2026 (first spin, ordered from JLCPCB the same day)

- v0.3.0 renumbered as the first fabrication spin: top silkscreen `v0.3.0` → `v1.0.0`, order files renamed. Copper, mask, paste, drills, bottom silkscreen, BOM and CPL unchanged.
- Ordered with standard (ink-jet) silkscreen; the adapter's resolution test showed it is enough.
- Final independent review before ordering (README).

Firmware v1.0.0:
- v0.2.5 with version strings only: `"fw":"1.0.0","hw":"1.0.0"`, USB product "Paddle keyer v1.0.0 fw 1.0.0". Major version follows the board spin.

## v0.3.0, 24 Oct 2026

- FB1/FB2 ferrite beads (Sunlord GZ1608D601TF, C1002, Basic) between the jack and K1's RADIO throws, and FB3 in the jack sleeve. Reason: the v1.0.0 adapter latches the radio's dah input at 5 W; beads cut the paddle cable off from the board at RF without adding capacitance.
- No capacitors on the RADIO lines. The first v0.3.0 circuit had 100 pF C18/C19 to GND on the switch side; they were removed before layout after reading the NR7Y firmware, which discharges D+/D− for 20 µs and samples them while they recharge through the MCU's internal pull-up, so added capacitance holds a released dah pressed.
- Re-routed (run `t1`); a spot was kept clear during routing for the second RP2040 exposed-pad GND via, added after the pour as in v0.2.3. Pours, art area and the hidden fish under BZ1 recomputed.
- Top silkscreen: `v0.3.0`; T=DIT and R=DAH together in the jack-end corner (FB3 took R=DAH's place); version label moved 0.5 mm to clear FB2.
- Placed automatically around the new copper: the flower's mask opening (5.6 mm wide, 14.5 mm², was 5.3 mm and 13.2 mm²), the hidden fish under BZ1 (0.35 mm), the Morse under J2 (0.3 mm) and a few small top marks (Gate 2 finding F3).
- BOM and CPL differ from v0.2.3 only by the FB1–FB3 line, their placements and C10's position.
- README: requirement 4 and acceptance test 6 (5 W tap-dah, hold-dit), "RADIO lines" section with the firmware's read sequence and a capacitance estimate, Gate 1 record, bring-up checks for the beads.
- Gate 1 review: no BLOCKER; findings closed in the README. BOM 26 lines (20 Basic, 6 Extended), 48 parts.
- Gate 2 (two reviewers): no BLOCKER. C10 moved 0.1 mm for a 0.25 mm mask dam to C11 (was 0.150 mm, JLCPCB green needs 0.2 mm); KiCad schematic re-exported; README capacitance estimate and timing budget corrected; J1 described as 0.2 mm past the edge.

Firmware v0.2.5:
- Version strings only: `"fw":"0.2.5","hw":"0.3.0"`, USB product "Paddle keyer v0.3.0 fw 0.2.5", config page subtitle (Gate 2 finding P1).

## Firmware v0.2.4, 24 Oct 2026 (board stays v0.2.3)

- Outputs (keys, MIDI, buzzer, PTT) arm only after both paddle inputs read open for 200 ms after power-up; with the switch on RADIO and a host plugged in, the buzzer and PTT could run for up to 5 s before the both-paddles guard tripped (second review, R1).
- LED blinks while the inputs read held before arming.
- Reports `"fw":"0.2.4","hw":"0.2.3"`.
- README: the RADIO-position behaviour now states both input cases (0.5–1.1 V at the inputs depending on the host's pull-downs) instead of claiming the 5 s guard always trips (R2).

## v0.2.3, 24 Oct 2026

Fixes from the Gate 2 review (two independent reviewers, no BLOCKER):
- Added a GND via at (−1.95, −4.90) mm with a 0.3 mm trace to the RP2040 exposed pad; the pad reached the pours through one via and a 0.22 mm trace.
- Moved the BZ_GATE via 0.12 mm; its hole was 0.501 mm from the DAH via (rule 0.50 mm), now 0.564 mm.
- Pours recomputed; photo art area recomputed around the new via. BOM and CPL unchanged.
- Source: MCW parts renamed R12, R13, C16, C17, Q2 to match the order files; Y1 given its LCSC code C9002; buzzer comment corrected (coil 12 Ω, 156 mA peak).
- Waivers recorded for the crystal, the buzzer resistors, small labels and silkscreen under parts.

Firmware v0.2.3:
- 60 s transmit timeout on sidetone and PTT.
- Both paddles held 5 s with no USB host (switch on RADIO with a PC or power bank plugged in): silent, PTT off, LED blinks.
- Every saved setting clamped on load, so a corrupt volume can't exceed the 25 % buzzer duty.
- Reports `"fw":"0.2.3","hw":"0.2.3"`; stale comments fixed (relay, 47 Ω).

## v0.2.2, 24 Oct 2026

- Promoted v0.2.1b (switch) as the one board and dropped v0.2.1a (relay), because a relay placed 180° or a 5 V source on the radio side would stop passthrough.
- Added "Designed in Singapore" (Inter ExtraBold, 0.5 mm) on the top silkscreen along the edge, centred on C4, C5 and C6; requested by the owner.
- Top silkscreen version `v0.2.1b` → `v0.2.2`. No other change: copper, mask, paste, drills, BOM and CPL identical to v0.2.1b.
- Folder layout flattened: the board's files are now at the project root (no `A_relay/`, `B_switch/`).
- Firmware v0.2.2: version strings only (`"fw":"0.2.2","hw":"0.2.2"`, USB product "Paddle keyer v0.2.2", config page subtitle).

## v0.2.1a (relay) and v0.2.1b (switch), 23 Oct 2026

Renumbered from v0.0.2 as pre-production. Two alternative boards; neither ordered.

v0.2.1a (relay):
- Top silkscreen version text `v0.0.2` → `v0.2.1a`, now printed from `design/VERSION`. No other change: BOM and CPL byte-identical to v0.0.2, every other Gerber layer unchanged.

v0.2.1b (switch):
- K1 Omron G6K-2F-Y relay (C47190) → SHOU HAN MST22D18G2 DPDT slide switch (C431544, Economic, Extended). Reason: a hand-set RADIO/PC mode as a fail-safe, without a relay.
- D2 (relay-coil clamp) removed: no coil.
- K1 nets: commons 2/5 = USB D+/D−; 1/4 = tip/ring (RADIO); 3/6 = to R3/R4 (PC). VBUS and GND no longer go to K1.
- Re-routed (run `w3`) with "no via" zones under every label and pin-1 dot. Flower on the back 6.5 → 5.1 mm.
- Top silkscreen: RADIO and PC labels; hidden "Designed in Singapore" removed (no room under the switch).
- Rejected on the way: MS-22D28 (C963205, Standard assembly only); relay plus switch on one board (redundant, 68.7 mm long).

Both:
- Added the guideline package items: schematic PDF, assembly PDF, full BOM, block diagram per board, CHECKSUMS.txt, verification record, requirements brief and acceptance tests.
- Check scripts moved under `design/checks/` and re-run on the new order files; 3D body check results added.

Firmware v0.2.1:
- Version strings: header, serial `"fw":"0.2.1","hw":"0.2.1"`, USB product "Paddle keyer v0.2.1". Config page subtitle names both boards.
- Fish touch key on GP18 (added in v0.0.2 development): `set touch=`, `touch_sens`, `touch` command; settings magic `0x9A1E0005`.

## v0.0.2, 21–22 Oct 2026 (never ordered)

- RP2040 USB keyer with relay passthrough to the radio, buzzer sidetone, status LED, optional MCW TONE/PTT pads, BOOT button, fish touch key, back art.
- Design review fixes: R11 overload (now 2 × 10 Ω 1206 in series), relay-coil clamp D2 added, firmware stuck-Ctrl and PWM pitch bugs, 8 unneeded parts removed.
- Gate 2 review fixes: solder paste back to 1:1 (tscircuit shrank it to 70 %), RP2040 exposed pad split into 4 windows, firmware PTT at power-up, MIDI note-off timeout, 1 s watchdog.
- Part-body check: relay end moved 3 mm (board 58.7 → 61.7 mm), four parts nudged, BOOT button added.
