/*
  9V1NE paddle keyer firmware v1.3.4, for board v1.0.0 (RADIO/PC switch; also runs on v0.2.2 to v0.3.0) (RP2040, Arduino-Pico core, Adafruit TinyUSB stack)

  Runs whenever the board has 5 V on USB (PC or power bank). Plugged into the radio with the switch on RADIO, the
  board is passive and this code isn't running.
    - PC:          USB keyboard (dit = Left Ctrl, dah = Right Ctrl: VBand, Vail keyboard mode) and/or USB MIDI
                   (Vail adapter protocol: note 0 = key, 1 = dit, 2 = dah; CC0 mode, CC1 speed, CC2 pitch,
                   Program Change = keyer type). Buzzer sidetone. Settings over USB serial (config.html).
    - Power bank:  no USB host -> practice oscillator. If the keyer is set to passthrough, the built-in
                   "standalone" keyer (iambic B by default) forms the elements so the buzzer plays real Morse.

  Pins: GP0 dit (tip), GP1 dah (ring)  -- active low, internal pull-ups, isolation FETs on board
        GP2 buzzer PWM (AO3400A low side, 2 x 10 ohm 1206 from VBUS; the 25 % duty cap keeps them in rating), GP25 status LED (lights with the sidetone)
        Buzzer drive (fw 1.1.0, hardware-timed from 1.3.3): a 25 % pulse at the sidetone pitch, its "on" quarter chopped
        by a PWM carrier at 128 times the pitch whose duty is the volume. The coil and the buzzer's mass average the carrier, so volume changes loudness and
        keeps the timbre (fw 1.0.0 changed the pulse width, which changed the timbre and barely the loudness).
        Power-bank keep-alive (fw 1.2.0): with no USB host, a short inaudible current pulse through the buzzer coil every
        few seconds ("set keep_alive=5", 0 = off) keeps power banks from switching off at the board's low idle draw.
        Settings drive (fw 1.3.2): the keyer always appears as a read-only drive, KEYER, too, holding CONFIG.HTM (this
        firmware's own settings page) and README.TXT (vdisk.h).
        Mute (fw 1.1.0): "set mute=1" or the config page's "Mute buzzer" checkbox silences the buzzer only; the LED still
        lights with each element, and MCW tone and PTT are unaffected.
        MCW (assembled, off by default): GP3 tone PWM -> 47k/1k divider -> 1uF -> TONE pad (bottom),
        GP4 -> PTT FET gate. Enable with "set mcw=1". GP2/GP3 share PWM slice 1, so tone and sidetone share a pitch.
        Touch key (off by default): the exposed-copper fish on the back -> 2 x 10k -> GP18, 1M to GND. Capacitive:
        charge the pin, let go, time the discharge through the 1M; a finger adds a few pF. "set touch=1" makes the
        fish a straight key in every keyer mode.

  Build: FQBN rp2040:rp2040:generic:flash=4194304_3145728,boot2=boot2_w25q080_2_padded_checksum,usbstack=tinyusb,freq=133
*/
#include <Arduino.h>
#include <Adafruit_TinyUSB.h>
#include <EEPROM.h>
#include "hardware/pwm.h"
#include "hardware/gpio.h"
#include "hardware/sync.h"
#include "hardware/dma.h"
#include "vdisk.h"

// ---------------------------------------------------------------- pins
const uint8_t PIN_DIT = 0, PIN_DAH = 1, PIN_BUZZ = 2, PIN_TONE = 3, PIN_PTT = 4, PIN_TOUCH = 18, PIN_STATUS = 25;

// ---------------------------------------------------------------- settings
enum KeyerType : uint8_t { K_PASSTHROUGH = 0, K_STRAIGHT = 1, K_IAMBIC_A = 7, K_IAMBIC_B = 8 };
struct Settings {
  uint32_t magic;
  uint8_t keyer;        // KeyerType
  uint8_t wpm;          // 5..50
  uint16_t toneHz;      // 300..1500
  uint8_t volume;       // buzzer 0..100: 100 = full, each 25 steps = 10 dB quieter, 0 = silent
  uint8_t output;       // 0 = keyboard, 1 = MIDI, 2 = both
  uint8_t swapPaddles;  // 0/1
  uint8_t standalone;   // keyer used with no USB host when keyer = passthrough (K_IAMBIC_A/B or K_STRAIGHT)
  uint8_t mcw;          // 0/1: tone on GP3 + PTT on GP4 (parts assembled; wire the TONE/GND/PTT pads to the radio)
  uint16_t pttHangMs;   // PTT hold after the last element
  uint8_t ditKey, dahKey;  // HID modifier bits (0x01 LCtrl, 0x10 RCtrl) or 0 for keycodes below
  uint8_t ditCode, dahCode;// HID keycodes used when the modifier is 0 (e.g. 0x2F '[' / 0x30 ']')
  uint8_t touch;        // 0/1: the fish on the back is a straight key
  uint8_t touchSens;    // % rise over the untouched reading that counts as a touch (5..200)
  uint8_t mute;         // 0/1: buzzer silent (config page checkbox); MCW tone and PTT are not affected
  uint8_t keepAlive;    // seconds between power-bank keep-alive pulses with no USB host (0 = off, 2..30)
};
const uint32_t MAGIC = 0x9A1E0006, MAGIC_V5 = 0x9A1E0005;   // V5 = fw 1.0.0 layout: the same fields without mute
Settings S;

void defaults() {
  S = {MAGIC, K_PASSTHROUGH, 18, 650, 75, 0, 0, K_IAMBIC_B, 0, 700, 0x01, 0x10, 0x2F, 0x30, 0, 30, 0, 5};
}
void loadSettings() {
  EEPROM.begin(256);
  EEPROM.get(0, S);
  if (S.magic == MAGIC_V5) { S.magic = MAGIC; S.mute = 0; S.keepAlive = 5; }   // fw 1.0.0 settings carry over
  if (S.magic != MAGIC) { defaults(); return; }
  // a corrupt or hand-edited flash image must not push the buzzer past 25 % duty or select a missing mode
  S.wpm = constrain(S.wpm, 5, 50); S.toneHz = constrain(S.toneHz, 300, 1500); S.volume = min<uint8_t>(S.volume, 100);
  if (S.output > 2) S.output = 0;
  S.swapPaddles = S.swapPaddles ? 1 : 0; S.mcw = S.mcw ? 1 : 0; S.touch = S.touch ? 1 : 0; S.mute = S.mute ? 1 : 0;
  if (S.keepAlive) S.keepAlive = constrain(S.keepAlive, 2, 30);
  if (S.keyer != K_PASSTHROUGH && S.keyer != K_STRAIGHT && S.keyer != K_IAMBIC_A && S.keyer != K_IAMBIC_B) S.keyer = K_PASSTHROUGH;
  if (S.standalone != K_STRAIGHT && S.standalone != K_IAMBIC_A && S.standalone != K_IAMBIC_B) S.standalone = K_IAMBIC_B;
  S.pttHangMs = min<uint16_t>(S.pttHangMs, 3000); S.touchSens = constrain(S.touchSens, 5, 200);
}
void saveSettings() { EEPROM.put(0, S); EEPROM.commit(); }

// ---------------------------------------------------------------- USB
uint8_t const hidDesc[] = { TUD_HID_REPORT_DESC_KEYBOARD() };
Adafruit_USBD_HID hid;
Adafruit_USBD_MIDI midiUsb;
Adafruit_USBD_MSC msc;               // the read-only settings drive
int32_t mscRead(uint32_t lba, void *buf, uint32_t size) {
  for (uint32_t o = 0; o < size; o += vdisk::BLOCK) vdisk::readSector(lba++, (uint8_t *)buf + o);
  return size;
}
int32_t mscWrite(uint32_t, uint8_t *, uint32_t) { return -1; }
void mscFlush() {}
bool mscWritable() { return false; }
bool hostPresent() { return TinyUSBDevice.mounted() && !TinyUSBDevice.suspended(); }

void sendKeys(bool dit, bool dah) {
  // remember what the PC was last *told*; a report that can't go out now is retried on the next loop
  static int8_t sentDit = -1, sentDah = -1;
  if (S.output == 1 || !TinyUSBDevice.mounted()) { sentDit = sentDah = -1; return; }
  if (dit == sentDit && dah == sentDah) return;
  if (!hid.ready()) return;
  uint8_t mods = 0, codes[6] = {0};
  int n = 0;
  if (dit) { if (S.ditKey) mods |= S.ditKey; else codes[n++] = S.ditCode; }
  if (dah) { if (S.dahKey) mods |= S.dahKey; else codes[n++] = S.dahCode; }
  if (hid.keyboardReport(0, mods, codes)) { sentDit = dit; sentDah = dah; }
}
void midiNote(uint8_t note, bool on) {
  if (S.output == 0 || !TinyUSBDevice.mounted()) return;
  uint8_t pkt[4] = { (uint8_t)(on ? 0x09 : 0x08), (uint8_t)(on ? 0x90 : 0x80), note, (uint8_t)(on ? 0x7F : 0x00) };
  tud_midi_packet_write(pkt);
}

// ---------------------------------------------------------------- audio (GP2 buzzer = slice 1 A, GP3 MCW tone = slice 1 B)
// Slice 1 runs a carrier at exactly 128 times the pitch (38.4-192 kHz). A DMA channel, paced by slice 1's own wrap,
// loads one CC word per carrier cycle from a 128-word table that holds one period of the tone:
//   entries 0-31: buzzer at the volume duty, MCW high | 32-63: buzzer off, MCW high | 64-127: both off.
// The buzzer gets a 25 % pulse at the pitch (as in fw 1.0.0 at full volume) scaled in amplitude by the carrier duty;
// the MCW pad gets a 50 % square (the board's RC filter removes the carrier). Carrier and tone come from one counter,
// so there is no beat between them and no CPU in the timing. fw 1.1.0 to 1.3.2 stepped the tone from a timer interrupt
// on a free-running 62.5 kHz carrier: the touch key (which reads with interrupts off), USB interrupts and the beat
// against the carrier made it screech. Average buzzer duty <= 25 % at any volume: R11/R14 stay in rating.
const uint SLICE = 1;
const uint STEPS = 128;                  // carrier cycles per tone period; a power of two for the DMA ring
uint16_t wrapVal = 2127;
uint16_t buzzDuty = 0;                   // carrier level during the buzzer's on-quarter
bool buzzOn = false, toneOn = false, audioRunning = false;
int dmaCh = -1;
uint32_t wave[STEPS] __attribute__((aligned(STEPS * 4)));   // slice 1 CC words (A low half, B high half)
uint16_t volumeLevel() {                 // 0..wrapVal+1, logarithmic: 25 slider steps = 10 dB
  if (S.volume == 0) return 0;
  return (uint16_t)((wrapVal + 1) * powf(10.0f, (S.volume - 100) / 50.0f));
}
void waveFill() {                        // the DMA reads these live, so a change lands within one tone period
  uint32_t b = toneOn ? (uint32_t)(wrapVal + 1) << 16 : 0, a = buzzOn ? buzzDuty : 0;
  for (uint k = 0; k < STEPS; k++) wave[k] = k < STEPS / 4 ? (a | b) : k < STEPS / 2 ? b : 0;
}
void audioUpdate() {                     // start or stop the DMA to match buzzOn / toneOn
  bool need = buzzOn || toneOn;
  waveFill();
  if (need && !audioRunning) {
    dma_channel_config c = dma_channel_get_default_config(dmaCh);
    channel_config_set_transfer_data_size(&c, DMA_SIZE_32);
    channel_config_set_read_increment(&c, true);
    channel_config_set_write_increment(&c, false);
    channel_config_set_ring(&c, false, 9);                      // wrap the read address every 512 bytes (128 words)
    channel_config_set_dreq(&c, DREQ_PWM_WRAP0 + SLICE);
    dma_channel_configure(dmaCh, &c, &pwm_hw->slice[SLICE].cc, wave, 0xFFFFFFFF, true);
    audioRunning = true;
  } else if (!need && audioRunning) {
    dma_channel_abort(dmaCh); audioRunning = false;
    pwm_set_chan_level(SLICE, PWM_CHAN_A, 0); pwm_set_chan_level(SLICE, PWM_CHAN_B, 0);
  }
}
void audioInit() {
  gpio_set_function(PIN_BUZZ, GPIO_FUNC_PWM);
  gpio_set_function(PIN_TONE, GPIO_FUNC_PWM);
  gpio_set_drive_strength(PIN_BUZZ, GPIO_DRIVE_STRENGTH_12MA);   // AO3400A gate: ~0.3 us edges at up to 192 kHz
  gpio_set_slew_rate(PIN_BUZZ, GPIO_SLEW_RATE_FAST);
  pwm_set_clkdiv(SLICE, 1.0f);
  pwm_set_wrap(SLICE, wrapVal);
  pwm_set_chan_level(SLICE, PWM_CHAN_A, 0);
  pwm_set_chan_level(SLICE, PWM_CHAN_B, 0);
  pwm_set_enabled(SLICE, true);
  dmaCh = dma_claim_unused_channel(true);
}
void audioPitch(uint16_t hz) {           // 300-1500 Hz -> wrap 3463-692; pitch error < 0.1 %
  S.toneHz = constrain(hz, 300, 1500);
  wrapVal = (uint16_t)(clock_get_hz(clk_sys) / (STEPS * S.toneHz)) - 1;
  pwm_set_wrap(SLICE, wrapVal);
  buzzDuty = volumeLevel(); waveFill();
}
void audioVolume() { buzzDuty = volumeLevel(); waveFill(); }
void buzz(bool on) {
  if (on == buzzOn) return;
  buzzOn = on;
  audioUpdate();
}
void mcwTone(bool on) {
  if (on == toneOn) return;
  toneOn = on;
  audioUpdate();
}

// Power-bank keep-alive. The board idles at ~25-30 mA, below the 50-100 mA many power banks need to stay on. With no
// USB host and nothing sounding, the buzzer coil draws ~156 mA (full on, no carrier switching heard) for a quarter of
// every S.keepAlive seconds, at most 1.5 s, ramped over 40 ms each way so the diaphragm moves too slowly to click.
// fw 1.2.0 to 1.3.3 pulsed for 0.3 s, too short for banks that average their load current. A quarter is the most the
// board takes: R11/R14 see the same 25 % average duty as full-volume sidetone (60-80 mW each, 1206 1/4 W).
void keepAliveStep(bool allowed) {
  static uint32_t idleSince = 0, pulseAt = 0;
  static bool pulsing = false;
  uint32_t now = millis();
  if (!allowed || audioRunning || !S.keepAlive) {
    if (pulsing && !audioRunning) pwm_set_chan_level(SLICE, PWM_CHAN_A, 0);
    pulsing = false; idleSince = now; return;
  }
  uint32_t period = (uint32_t)S.keepAlive * 1000, on = min(period / 4, (uint32_t)1500);
  if (!pulsing) {
    if (now - idleSince < period - on) return;
    pulsing = true; pulseAt = now;
  }
  uint32_t t = now - pulseAt;
  if (t >= on) { pwm_set_chan_level(SLICE, PWM_CHAN_A, 0); pulsing = false; idleSince = now; return; }
  uint32_t ramp = t < 40 ? t : (t > on - 40 ? on - t : 40);
  pwm_set_chan_level(SLICE, PWM_CHAN_A, (uint16_t)((wrapVal + 1) * ramp / 40));
}

// ---------------------------------------------------------------- inputs
bool readDit() { return !digitalRead(S.swapPaddles ? PIN_DAH : PIN_DIT); }
bool readDah() { return !digitalRead(S.swapPaddles ? PIN_DIT : PIN_DAH); }
struct Deb { bool state = false; bool raw = false; uint32_t t = 0; bool update(bool r) {
  if (r != raw) { raw = r; t = millis(); }
  if (state != raw && millis() - t >= 4) state = raw;
  return state; } } dDit, dDah;

// ---------------------------------------------------------------- touch key (fish)
// One reading: drive the fish high (charges in ~1 us through the 20k), release, count loop passes until the pin
// reads low again (~20 us through the 1M untouched; a finger adds several pF and stretches it). Four of those summed,
// interrupts off only for each ~50 us count. The pin is parked driven low between readings.
uint32_t touchRaw() {
  uint32_t total = 0;
  for (int i = 0; i < 4; i++) {
    gpio_put(PIN_TOUCH, 1); gpio_set_dir(PIN_TOUCH, GPIO_OUT);
    busy_wait_us_32(6);
    uint32_t irq = save_and_disable_interrupts();
    gpio_set_dir(PIN_TOUCH, GPIO_IN);
    uint32_t n = 0;
    while (gpio_get(PIN_TOUCH) && n < 30000) n++;
    restore_interrupts(irq);
    total += n;
  }
  gpio_put(PIN_TOUCH, 0); gpio_set_dir(PIN_TOUCH, GPIO_OUT);
  return total;
}
struct Touch {
  float base = 0; bool on = false; uint32_t raw = 0, t = 0, onSince = 0; uint8_t agree = 0;
  bool update() {
    if (!S.touch) { on = false; base = 0; return false; }
    if (millis() == t) return on;               // ~1 kHz: far faster than any Morse element
    t = millis();
    raw = touchRaw();
    if (base <= 0) base = raw;
    float rel = (raw - base) / base, onTh = S.touchSens / 100.0f, offTh = onTh * 0.6f;
    bool want = on ? rel > offTh : rel > onTh;  // hysteresis
    if (want != on) { if (++agree >= 2) { on = want; agree = 0; if (on) onSince = t; } } else agree = 0;
    if (!on) base += (raw - base) * (raw < base ? 0.05f : 0.002f);   // follow drift; fall fast, rise slowly
    if (on && t - onSince > 10000) { on = false; base = raw; }        // held 10 s: treat as the new untouched level
    return on;
  }
} touchKey;

// ---------------------------------------------------------------- keyer
enum Phase { IDLE, MARK, SPACE };
Phase phase = IDLE;
bool curIsDah = false, memDit = false, memDah = false, lastWasDah = false;
uint32_t phaseEnd = 0;
uint16_t ditMs() { return 1200 / max<uint8_t>(5, S.wpm); }

bool keyerStep(uint8_t type, bool dit, bool dah) {   // returns true while an element is sounding
  uint32_t now = millis();
  if (phase == MARK || phase == SPACE) {   // paddle memory
    if (dit && curIsDah) memDit = true;
    if (dah && !curIsDah) memDah = true;
  }
  if (phase == MARK && (int32_t)(now - phaseEnd) >= 0) { phase = SPACE; phaseEnd = now + ditMs(); }
  if (phase == SPACE && (int32_t)(now - phaseEnd) >= 0) phase = IDLE;
  if (phase == IDLE) {
    bool nextDah;
    if (memDit || memDah) {
      nextDah = memDah && (!memDit || !lastWasDah);
      if (type == K_IAMBIC_A && !(dit || dah)) { memDit = memDah = false; return false; }
    } else if (dit && dah) nextDah = !lastWasDah;
    else if (dit) nextDah = false;
    else if (dah) nextDah = true;
    else return false;
    memDit = memDah = false;
    curIsDah = lastWasDah = nextDah;
    phase = MARK;
    phaseEnd = now + (nextDah ? 3 : 1) * ditMs();
  }
  return phase == MARK;
}

// ---------------------------------------------------------------- MIDI input (Vail adapter control)
bool midiForcedTone = false;
uint32_t midiToneSince = 0;          // a lost note-off (host app crash, suspend) must not leave the buzzer / PTT on
void midiPoll() {
  uint8_t p[4];
  while (tud_midi_available() && tud_midi_packet_read(p)) {
    uint8_t st = p[1] & 0xF0, a = p[2], b = p[3];
    if (st == 0xB0 && a == 0) S.output = b >= 0x40 ? 0 : 1;               // CC0: <64 MIDI, >=64 keyboard
    else if (st == 0xB0 && a == 1 && b) S.wpm = constrain(1200 / (b * 2), 5, 50);   // CC1: dit = b*2 ms
    else if (st == 0xB0 && a == 2) audioPitch((int)(440.0f * powf(2.0f, (b - 69) / 12.0f)));
    else if (st == 0xC0) S.keyer = (a == 0 || a == 1 || a == 7 || a == 8) ? a : (a <= 9 ? K_IAMBIC_B : K_PASSTHROUGH);
    else if (st == 0x90) { midiForcedTone = b > 0; midiToneSince = millis(); }
    else if (st == 0x80) midiForcedTone = false;
  }
}

// ---------------------------------------------------------------- serial config
const char *keyerName(uint8_t k) { return k == K_PASSTHROUGH ? "passthrough" : k == K_STRAIGHT ? "straight" : k == K_IAMBIC_A ? "iambicA" : "iambicB"; }
uint8_t keyerFromName(const String &v) { return v == "straight" ? K_STRAIGHT : v == "iambicA" ? K_IAMBIC_A : v == "iambicB" ? K_IAMBIC_B : K_PASSTHROUGH; }
void printSettings() {
  Serial.printf("{\"fw\":\"1.3.4\",\"hw\":\"1.0.0\",\"keyer\":\"%s\",\"standalone\":\"%s\",\"wpm\":%u,\"tone\":%u,\"volume\":%u,\"output\":%u,"
                "\"swap\":%u,\"mcw\":%u,\"ptt_hang\":%u,\"dit_mod\":%u,\"dah_mod\":%u,\"dit_code\":%u,\"dah_code\":%u,"
                "\"touch\":%u,\"touch_sens\":%u,\"mute\":%u,\"keep_alive\":%u}\n",
                keyerName(S.keyer), keyerName(S.standalone), S.wpm, S.toneHz, S.volume, S.output, S.swapPaddles, S.mcw, S.pttHangMs,
                S.ditKey, S.dahKey, S.ditCode, S.dahCode, S.touch, S.touchSens, S.mute, S.keepAlive);
}
void handleLine(String l) {
  l.trim();
  if (l == "get") { printSettings(); return; }
  if (l == "save") { saveSettings(); Serial.println("{\"ok\":\"saved\"}"); return; }
  if (l == "defaults") { defaults(); audioPitch(S.toneHz); audioVolume(); printSettings(); return; }
  if (l == "touch") {   // live reading for tuning: raw count, untouched baseline, rise in %, touched?
    uint32_t r = touchRaw();
    float b = touchKey.base > 0 ? touchKey.base : r;
    Serial.printf("{\"touch_raw\":%lu,\"touch_base\":%lu,\"touch_rise\":%d,\"touched\":%u}\n", (unsigned long)r, (unsigned long)b,
                  (int)((r - b) * 100 / b), touchKey.on);
    return;
  }
  if (l == "bootloader") { Serial.println("{\"ok\":\"rebooting to USB drive\"}"); delay(100); rp2040.rebootToBootloader(); }
  if (l.startsWith("set ")) {
    int eq = l.indexOf('='); if (eq < 0) { Serial.println("{\"error\":\"use set name=value\"}"); return; }
    String k = l.substring(4, eq), v = l.substring(eq + 1); long n = v.toInt();
    if (k == "keyer") S.keyer = keyerFromName(v);
    else if (k == "standalone") { uint8_t t = keyerFromName(v); S.standalone = t == K_PASSTHROUGH ? K_IAMBIC_B : t; }
    else if (k == "wpm") S.wpm = constrain(n, 5, 50);
    else if (k == "tone") audioPitch(n);
    else if (k == "volume") { S.volume = constrain(n, 0, 100); audioVolume(); }
    else if (k == "output") S.output = constrain(n, 0, 2);
    else if (k == "swap") S.swapPaddles = n ? 1 : 0;
    else if (k == "mcw") S.mcw = n ? 1 : 0;
    else if (k == "ptt_hang") S.pttHangMs = constrain(n, 0, 5000);
    else if (k == "dit_mod") S.ditKey = n; else if (k == "dah_mod") S.dahKey = n;
    else if (k == "dit_code") S.ditCode = n; else if (k == "dah_code") S.dahCode = n;
    else if (k == "touch") S.touch = n ? 1 : 0;
    else if (k == "touch_sens") S.touchSens = constrain(n, 5, 200);
    else if (k == "mute") S.mute = n ? 1 : 0;
    else if (k == "keep_alive") S.keepAlive = n <= 0 ? 0 : constrain(n, 2, 30);
    else { Serial.println("{\"error\":\"unknown setting\"}"); return; }
    printSettings(); return;
  }
  Serial.println("{\"error\":\"commands: get | set name=value | save | defaults | touch | bootloader\"}");
}

// ---------------------------------------------------------------- main
void setup() {
  loadSettings();
  pinMode(PIN_DIT, INPUT_PULLUP);
  pinMode(PIN_DAH, INPUT_PULLUP);
  pinMode(PIN_STATUS, OUTPUT);
  pinMode(PIN_PTT, OUTPUT); digitalWrite(PIN_PTT, LOW);
  gpio_init(PIN_TOUCH); gpio_disable_pulls(PIN_TOUCH); gpio_put(PIN_TOUCH, 0); gpio_set_dir(PIN_TOUCH, GPIO_OUT);
  audioInit(); audioPitch(S.toneHz);
  TinyUSBDevice.setManufacturerDescriptor("9V1NE");
  TinyUSBDevice.setProductDescriptor("Paddle keyer v1.0.0 fw 1.3.4");
  TinyUSBDevice.setConfigurationMaxPower(150);   // RP2040 ~25 mA + buzzer <= ~40 mA average (25 % of ~160 mA peak)
  hid.setReportDescriptor(hidDesc, sizeof(hidDesc));
  hid.setPollInterval(1);
  hid.begin();
  midiUsb.begin();
  // Settings drive: always offered next to the keyboard, MIDI and serial interfaces.
  if (vdisk::fits()) {
    msc.setID("9V1NE", "Paddle keyer", "1.34");
    msc.setCapacity(vdisk::BLOCKS, vdisk::BLOCK);
    msc.setReadWriteCallback(mscRead, mscWrite, mscFlush);
    msc.setWritableCallback(mscWritable);
    msc.setUnitReady(true);
    msc.begin();
  }
  Serial.begin(115200);
  if (TinyUSBDevice.mounted()) { TinyUSBDevice.detach(); delay(10); TinyUSBDevice.attach(); }   // re-enumerate with HID + MIDI
  for (int i = 0; i < 3; i++) { digitalWrite(PIN_STATUS, HIGH); delay(60); digitalWrite(PIN_STATUS, LOW); delay(60); }
  rp2040.wdt_begin(1000);   // a hang resets the chip: GPIOs go back to pull-down, so buzzer and PTT drop
}

void loop() {
  rp2040.wdt_reset();
  static String line;
  while (Serial.available()) { char c = Serial.read(); if (c == '\n' || c == '\r') { if (line.length()) handleLine(line); line = ""; } else if (line.length() < 80) line += c; }
  midiPoll();
  if (midiForcedTone && (!hostPresent() || millis() - midiToneSince > 3000)) midiForcedTone = false;   // max 3 s per note

  // no USB host for 2 s (power bank) -> passthrough makes no sense, use the standalone keyer
  static uint32_t lastHost = 0;
  if (hostPresent()) lastHost = millis();
  bool standalone = millis() - lastHost > 2000;
  uint8_t type = (standalone && S.keyer == K_PASSTHROUGH) ? S.standalone : S.keyer;

  bool rawDit = readDit(), rawDah = readDah();
  bool dit = dDit.update(rawDit), dah = dDah.update(rawDah);
  bool touch = touchKey.update();    // the fish: a straight key in every mode (S.touch, off by default)

  // Nothing keys (keys, MIDI, buzzer, PTT) until both paddle inputs have read open for 200 ms since power-up. With
  // the switch on RADIO and a PC or charger on the socket, the host's pull-downs can hold the inputs low from the
  // moment the board powers up, so the keyer never arms. A paddle held while plugging in arms once released.
  static bool armed = false;
  static uint32_t openSince = millis();
  if (!armed) {
    if (rawDit || rawDah) openSince = millis();
    else if (millis() - openSince > 200) armed = true;
    if (!armed) { dit = dah = touch = false; }
  }
  bool keyDown;                      // the sounding element (sidetone)
  static bool lastDit = false, lastDah = false, lastKey = false;

  static bool lastTouch = false;
  if (type == K_PASSTHROUGH) {
    keyDown = dit || dah || touch;
    sendKeys(dit || touch, dah);     // touch goes out on the dit key (straight key = one key)
    if (dit != lastDit) midiNote(1, dit);
    if (dah != lastDah) midiNote(2, dah);
    if (touch != lastTouch) midiNote(0, touch);   // Vail: note 0 = straight key
  } else if (type == K_STRAIGHT) {
    keyDown = dit || touch;          // straight key on the tip, or the fish
    sendKeys(keyDown, false);
    if (keyDown != lastKey) midiNote(0, keyDown);
  } else {
    keyDown = keyerStep(type, dit, dah) || touch;
    sendKeys(keyDown, false);        // keyed output as a single key (Left Ctrl by default)
    if (keyDown != lastKey) midiNote(0, keyDown);
  }
  lastDit = dit; lastDah = dah; lastKey = keyDown; lastTouch = touch;

  // Both paddles held for 5 s with no USB host: the switch is on RADIO with a PC or power bank on the socket (the
  // host's 15k pull-downs or a charger's D+/D- short read as both paddles), or the paddle cable is shorted.
  // Stay silent and keep PTT off until a paddle is released; blink the LED twice a second as the hint.
  static uint32_t bothSince = 0;
  static bool jammed = false;
  if (!armed) jammed = rawDit || rawDah;   // blink while held before arming
  else if (!(dit && dah)) { bothSince = millis(); jammed = false; }
  else if (standalone && millis() - bothSince > 5000) jammed = true;

  // Transmit timeout: 60 s of continuous key-down (stuck input, held straight key) drops the sidetone and PTT until
  // every input is released, so the radio can't be left transmitting.
  static uint32_t soundSince = 0;
  static bool txLocked = false;
  bool want = (keyDown || midiForcedTone) && !jammed;
  if (!want) { soundSince = millis(); if (!(dit || dah || touch || midiForcedTone)) txLocked = false; }
  else if (millis() - soundSince > 60000) txLocked = true;
  bool sound = want && !txLocked;
  buzz(sound && S.volume > 0 && !S.mute);
  keepAliveStep(standalone && !sound && !jammed);
  digitalWrite(PIN_STATUS, jammed ? (millis() / 250) & 1 : sound);   // the LED shows keying even when muted

  // optional MCW: PTT first, tone 60 ms later (radio key-up time), PTT held for pttHangMs after the last element
  static uint32_t lastMark = 0, pttOnAt = 0;
  static bool pttWas = false, marked = false;   // no hang before the first element: PTT must not key at power-up
  if (sound) { lastMark = millis(); marked = true; }
  bool ptt = S.mcw && (sound || (marked && S.pttHangMs && millis() - lastMark < S.pttHangMs));
  if (ptt && !pttWas) pttOnAt = millis();
  pttWas = ptt;
  digitalWrite(PIN_PTT, ptt);
  mcwTone(S.mcw && sound && millis() - pttOnAt > 60);
}
