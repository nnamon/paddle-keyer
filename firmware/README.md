# Paddle keyer firmware v0.2.4

For board v0.2.3; also runs on v0.2.2 (same circuit and GPIOs). The firmware never sees the RADIO/PC switch; it runs whenever the board has 5 V.

| File | What it is |
|---|---|
| `paddle-keyer_fw_v0.2.4.uf2` | Build of `keyer/keyer.ino`. Drag it onto the RPI-RP2 drive. |
| `keyer/keyer.ino` | Source. USB keyboard (VBand), USB MIDI (Vail), serial settings, built-in iambic A/B keyer, buzzer sidetone, MCW tone and PTT, fish touch key. |
| `config.html` | Settings page. Open it in Chrome or Edge (Web Serial) with the keyer plugged in. |

## Build

- arduino-cli 1.1.1, Arduino-Pico core (earlephilhower) 6.3.0, Adafruit TinyUSB stack (bundled with the core).
- FQBN: `rp2040:rp2040:generic:flash=4194304_3145728,boot2=boot2_w25q080_2_padded_checksum,usbstack=tinyusb,freq=133`
- `arduino-cli compile --fqbn <FQBN> --output-dir out keyer`, then rename `out/keyer.ino.uf2`.
- The build is reproducible: rebuilt twice on 24 Oct 2026, the UF2 matched byte for byte
  (SHA-256 `31a3e50e34647feab07d30fd7307eb3aa60e13661b868fb18c6bed126561e761`). It uses 89,092 bytes of flash.

## Versions

- The serial `get` reply reports `"fw":"0.2.4","hw":"0.2.3"`. The USB product string is "Paddle keyer v0.2.3 fw 0.2.4".
- Not yet tested on hardware. Recorded as `paddle-keyer-fw-v0.2.4` in `TAGS.tsv`.

## Defaults

- Passthrough keyer on a PC (VBand or Vail does the timing), iambic B without a PC, 18 WPM.
- Left/Right Ctrl, keyboard output, 650 Hz sidetone, volume 60, MCW off, fish touch key off.
- Settings are saved to flash with **Save to keyer** on the config page. On load, every field is clamped to its valid range.

## Safety limits

- Buzzer duty ≤ 25 % (R11/R14 rating), 1 s watchdog.
- MIDI-forced tone ≤ 3 s per note.
- **Transmit timeout:** 60 s of continuous key-down drops sidetone and PTT until every input is released.
- **Arming:** nothing keys (keys, MIDI, buzzer, PTT) until both paddle inputs have read open for 200 ms after power-up. With the switch on RADIO and a host on the socket, the inputs can read held from power-up, so the keyer never arms; the LED blinks while they read held.
- **Both paddles held 5 s with no USB host** (switch on RADIO with a PC or power bank on the socket, or a shorted paddle cable): silent, PTT off, LED blinks twice a second until a paddle is released.
