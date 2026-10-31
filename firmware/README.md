# Paddle keyer firmware v1.4.0

For board v1.0.0; also runs on v0.2.2 to v0.3.0 (same GPIOs). Its major version follows the board spin. The firmware never sees the RADIO/PC switch; it runs whenever the board has 5 V.

| File | What it is |
|---|---|
| `paddle-keyer_fw_v1.4.0.uf2` | Build of `keyer/keyer.ino`. Drag it onto the RPI-RP2 drive. |
| `keyer/keyer.ino` | Source. USB keyboard (VBand), USB MIDI (Vail), serial settings, built-in iambic A/B keyer, buzzer sidetone, MCW tone and PTT, fish touch key. |
| `config.html` | Settings page. Open it in Chrome or Edge (Web Serial) with the keyer plugged in. From v1.3.0 the firmware also carries it (below). |
| `make_page.py` | Copies `config.html` into `keyer/config_page.h`. Run it after editing the page, then rebuild. |
| `keyer/vdisk.h` | The read-only settings drive. |

## Build

- arduino-cli 1.1.1, Arduino-Pico core (earlephilhower) 6.3.0, Adafruit TinyUSB stack (bundled with the core).
- FQBN: `rp2040:rp2040:generic:flash=4194304_3145728,boot2=boot2_w25q080_2_padded_checksum,usbstack=tinyusb,freq=133`
- `arduino-cli compile --fqbn <FQBN> --output-dir out keyer`, then rename `out/keyer.ino.uf2`.
- The build is reproducible: rebuilt twice on 1 Nov 2026, the UF2 matched byte for byte
  (SHA-256 `0d5ba39ee4eb4f528e05884366d629bacecb0e1fe58f351b6d418eae92354601`). It uses 105,852 bytes of flash.

## Versions

- The serial `get` reply reports `"fw":"1.4.0","hw":"1.0.0"`. The USB product string is "Paddle keyer v1.0.0 fw 1.4.0".
- v1.0.0 ran on the first board (1 Nov 2026). v1.1.0 (volume and mute, SHA-256 `ba218e77…35d2`) was handed out for testing the same day and is in git at its `TAGS.tsv` commit. v1.2.0 added the power-bank keep-alive, v1.3.0 the settings drive, v1.3.1 the restyled settings page, v1.3.2 the drive on every plug-in, v1.3.3 the hardware-timed tone and v1.3.4 a longer keep-alive pulse. v1.4.0 removes the keep-alive: the owner's bank switched off even while keying at full volume. v1.4.0 is not tested on hardware yet. Each is recorded in `TAGS.tsv`.

## Settings drive (from v1.3.2: every plug-in)

The keyer shows up as a keyboard, a MIDI device, a serial port and a read-only drive named KEYER. Open `CONFIG.HTM` on the drive in Chrome or Edge and click **Connect**. The drive holds this firmware's own copy of `config.html` and a `README.TXT`, and it's safe to unplug at any time. macOS may still warn that the disk wasn't ejected; nothing is lost because nothing is ever written. (v1.3.0 and v1.3.1 showed the drive only with the dit paddle held at plug-in.)

## Defaults

- Passthrough keyer on a PC (VBand or Vail does the timing), iambic B without a PC, 18 WPM.
- Left/Right Ctrl, keyboard output, 650 Hz sidetone, volume 75 (−10 dB), buzzer not muted, MCW off, fish touch key off.
- Settings are saved to flash with **Save to keyer** on the config page. On load, every field is clamped to its valid range.

## Safety limits

- Buzzer average duty ≤ 25 % at any volume (R11/R14 rating), 1 s watchdog.

## Buzzer drive (v1.1.0 and later)

- The buzzer gets a 25 % pulse at the sidetone pitch. During the pulse, GP2 runs a PWM carrier at 128 times the pitch (38–192 kHz) whose duty is the volume; the coil and the buzzer's mass average it, so the volume slider changes loudness, not the tone's colour. Each 25 slider steps are 10 dB (100 = full, 50 = −20 dB, 0 = off). From v1.3.3 a DMA channel, paced by the carrier's own counter, loads the level for each carrier cycle from a table holding one tone period, so the CPU plays no part in the timing. The MCW pad still gets a 50 % square at the pitch.
- v1.1.0 to v1.3.2 stepped the pulse from a timer interrupt on a free-running 62.5 kHz carrier. The touch key reads with interrupts off, and a bigger finger takes longer to read, so the steps landed late; USB interrupts and the beat against the carrier added more. The buzzer screeched, worst with a full finger on the fish.
- v1.0.0 set the volume by changing the pulse width (0–25 %). That mostly changed the harmonics, so the slider changed the sound more than the loudness.
- **Mute buzzer** (config page, `set mute=1`) silences the buzzer only; the LED still lights with each element, MCW tone and PTT are unaffected. Saved with **Save to keyer**.
- Settings saved by v1.0.0 carry over (mute off). Settings saved by v1.2.0 to v1.3.4 load unchanged; the keep-alive interval is ignored. A saved volume keeps its number, which now means a different level: 60 is −16 dB.
- MIDI-forced tone ≤ 3 s per note.
- **Transmit timeout:** 60 s of continuous key-down drops sidetone and PTT until every input is released.
- **Arming:** nothing keys (keys, MIDI, buzzer, PTT) until both paddle inputs have read open for 200 ms after power-up. With the switch on RADIO and a host on the socket, the inputs can read held from power-up, so the keyer never arms; the LED blinks while they read held.
- **Both paddles held 5 s with no USB host** (switch on RADIO with a PC or power bank on the socket, or a shorted paddle cable): silent, PTT off, LED blinks twice a second until a paddle is released.
