# Paddle keyer firmware v1.0.0

For board v1.0.0; also runs on v0.2.2 to v0.3.0 (same GPIOs). Its major version follows the board spin. The firmware never sees the RADIO/PC switch; it runs whenever the board has 5 V.

| File | What it is |
|---|---|
| `paddle-keyer_fw_v1.0.0.uf2` | Build of `keyer/keyer.ino`. Drag it onto the RPI-RP2 drive. |
| `keyer/keyer.ino` | Source. USB keyboard (VBand), USB MIDI (Vail), serial settings, built-in iambic A/B keyer, buzzer sidetone, MCW tone and PTT, fish touch key. |
| `config.html` | Settings page. Open it in Chrome or Edge (Web Serial) with the keyer plugged in. |

## Build

- arduino-cli 1.1.1, Arduino-Pico core (earlephilhower) 6.3.0, Adafruit TinyUSB stack (bundled with the core).
- FQBN: `rp2040:rp2040:generic:flash=4194304_3145728,boot2=boot2_w25q080_2_padded_checksum,usbstack=tinyusb,freq=133`
- `arduino-cli compile --fqbn <FQBN> --output-dir out keyer`, then rename `out/keyer.ino.uf2`.
- The build is reproducible: rebuilt twice on 25 Oct 2026, the UF2 matched byte for byte
  (SHA-256 `604cb1a3b20b9cb7af691ccc87333498901f8c5497f37a827a823118932b88ad`). It uses 89,092 bytes of flash.

## Versions

- The serial `get` reply reports `"fw":"1.0.0","hw":"1.0.0"`. The USB product string is "Paddle keyer v1.0.0 fw 1.0.0".
- Same code as v0.2.5 apart from the version strings. Not yet tested on hardware. Recorded as `paddle-keyer-fw-v1.0.0` in `TAGS.tsv`.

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
