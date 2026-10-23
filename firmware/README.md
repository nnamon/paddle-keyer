# Paddle keyer firmware v0.2.2

For board v0.2.2. The firmware never sees the RADIO/PC switch; it runs whenever the board has 5 V.

| File | What it is |
|---|---|
| `paddle-keyer_fw_v0.2.2.uf2` | Build of `keyer/keyer.ino`. Drag it onto the RPI-RP2 drive. |
| `keyer/keyer.ino` | Source. USB keyboard (VBand), USB MIDI (Vail), serial settings, built-in iambic A/B keyer, buzzer sidetone, MCW tone and PTT, fish touch key. |
| `config.html` | Settings page. Open it in Chrome or Edge (Web Serial) with the keyer plugged in. |

## Build

- arduino-cli 1.1.1, Arduino-Pico core (earlephilhower) 6.3.0, Adafruit TinyUSB stack (bundled with the core).
- FQBN: `rp2040:rp2040:generic:flash=4194304_3145728,boot2=boot2_w25q080_2_padded_checksum,usbstack=tinyusb,freq=133`
- `arduino-cli compile --fqbn <FQBN> --output-dir out keyer`, then rename `out/keyer.ino.uf2`.
- The build is reproducible: rebuilt twice on 24 Oct 2026, the UF2 matched byte for byte
  (SHA-256 `ad93314e6607516e8d7f3c15912c7ea99262a03139937f1061665bc71963d86f`). It uses 88,540 bytes of flash.

## Versions

- The serial `get` reply reports `"fw":"0.2.2","hw":"0.2.2"`. The USB product string is "Paddle keyer v0.2.2".
- Not yet tested on hardware. It will be tagged `paddle-keyer-fw-v<x.y.z>` once it has run on a board.

## Defaults

- Passthrough keyer on a PC (VBand or Vail does the timing), iambic B without a PC, 18 WPM.
- Left/Right Ctrl, keyboard output, 650 Hz sidetone, volume 60, MCW off, fish touch key off.
- Settings are saved to flash with **Save to keyer** on the config page.
