# Paddle keyer firmware v1.4.0

For board v1.0.0; also runs on v0.2.2 to v0.3.0 (same GPIOs). Its major version follows the board spin. The firmware never sees the RADIO/PC switch; it runs whenever the board has 5 V.

| File | What it is |
|---|---|
| `paddle-keyer_fw_v1.4.0.uf2` | Build of `keyer/keyer.ino`. Drag it onto the RPI-RP2 drive. |
| `keyer/keyer.ino` | Source. USB keyboard (VBand), USB MIDI (Vail), serial settings, built-in iambic A/B keyer, buzzer sidetone, MCW tone and PTT, fish touch key. |
| `config.html` | Settings page. Open it in Chrome or Edge (Web Serial) with the keyer plugged in. The firmware also carries a copy on its settings drive (below). |
| `make_page.py` | Copies `config.html` into `keyer/config_page.h`. Run it after editing the page, then rebuild. |
| `keyer/vdisk.h` | The read-only settings drive. |

## Build

- arduino-cli 1.1.1, Arduino-Pico core (earlephilhower) 6.3.0, Adafruit TinyUSB stack (bundled with the core).
- FQBN: `rp2040:rp2040:generic:flash=4194304_3145728,boot2=boot2_w25q080_2_padded_checksum,usbstack=tinyusb,freq=133`
- `arduino-cli compile --fqbn <FQBN> --output-dir out keyer`, then rename `out/keyer.ino.uf2`.
- Two rebuilds on 1 Nov 2026 gave the same UF2 byte for byte
  (SHA-256 `0d5ba39ee4eb4f528e05884366d629bacecb0e1fe58f351b6d418eae92354601`). It uses 105,852 bytes of flash.

## Versions

- The serial `get` reply reports `"fw":"1.4.0","hw":"1.0.0"`. The USB product string is "Paddle keyer v1.0.0 fw 1.4.0".
- v1.4.0 hasn't been tested on hardware. v1.0.0 ran on the first board on 1 Nov 2026, and v1.1.0 (SHA-256 `ba218e77…35d2`) was handed out for testing the same day.
- `CHANGELOG.md` lists what each version changed. To rebuild an earlier version, check out its commit from `TAGS.tsv`.

## Settings drive

The keyer shows up as a keyboard, a MIDI device, a serial port and a read-only drive named KEYER. Open `CONFIG.HTM` on the drive in Chrome or Edge and click "Connect". The drive holds this firmware's own copy of `config.html` and a `README.TXT`, and it's safe to unplug at any time. macOS may still warn that the disk wasn't ejected; nothing is lost because nothing is ever written. Before v1.3.2 the drive showed only with the dit paddle held at plug-in.

## Defaults

- Passthrough keyer on a PC (VBand or Vail does the timing), iambic B without a PC, 18 WPM.
- Left/Right Ctrl, keyboard output, 650 Hz sidetone, volume 75 (−10 dB), buzzer not muted, MCW off, fish touch key off.
- "Save to keyer" on the config page saves the settings to flash. On load, every field is clamped to its valid range.

## Buzzer drive

- The buzzer gets a 25 % pulse at the sidetone pitch. During the pulse, GP2 runs a PWM carrier at 128 times the pitch (38–192 kHz) whose duty is the volume; the coil and the buzzer's mass average it, so the volume slider changes loudness, not the tone's colour. Each 25 slider steps are 10 dB (100 = full, 50 = −20 dB, 0 = off). From v1.3.3 a DMA channel, paced by the carrier's own counter, loads the level for each carrier cycle from a table holding one tone period, so the CPU plays no part in the timing. The MCW pad still gets a 50 % square at the pitch.
- v1.0.0 set the volume by changing the pulse width (0–25 %), and v1.1.0 to v1.3.2 timed the pulse from an interrupt, which made the buzzer screech; `CHANGELOG.md` (v1.1.0, v1.3.3) has the details.
- "Mute buzzer" (config page, `set mute=1`) silences the buzzer only; the LED still lights with each element, and MCW tone and PTT are unaffected. "Save to keyer" saves it.
- Settings saved by v1.0.0 carry over (mute off), and a saved volume keeps its number, which now means a different level: 60 is −16 dB. Settings saved by v1.2.0 to v1.3.4 load unchanged; the keep-alive interval is ignored.

## Safety limits

- Buzzer average duty ≤ 25 % at any volume (R11/R14 rating), 1 s watchdog.
- MIDI-forced tone ≤ 3 s per note.
- **Transmit timeout:** 60 s of continuous key-down drops sidetone and PTT until every input is released.
- **Arming:** nothing keys (keys, MIDI, buzzer, PTT) until both paddle inputs have read open for 200 ms after power-up. With the switch on RADIO and a host on the socket, the inputs can read held from power-up, so the keyer never arms; the LED blinks while they read held.
- **Both paddles held 5 s with no USB host** (switch on RADIO with a PC or power bank on the socket, or a shorted paddle cable): silent, PTT off, LED blinks twice a second until a paddle is released.
