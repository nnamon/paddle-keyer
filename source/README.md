# Electrical source for paddle keyer v0.3.0

This folder is for checking the circuit. The ordered board is in `../order/`. The copper was routed outside tscircuit,
so the Gerbers are the record of the copper. The source here carries the parts, placement and connectivity.

## Files

| File | What it is |
|---|---|
| `paddle-keyer.tsx` | tscircuit source, written by hand and split into sections (USB-C, RADIO/PC switch, jack + isolation, 3.3 V, RP2040, crystal, flash, buzzer, LED, MCW, fish touch key, BOOT button, bottom pads). Every connection uses the datasheet pin name, e.g. `.K1 > .COM_A`, `.U3 > .VIN`. |
| `parts/*.tsx` | Footprints and symbols, imported from JLCPCB/EasyEDA. The pad number is what JLCPCB places by. Pin labels were renamed from the datasheets where the import was wrong or blank: XC6206 (the import had VIN and VOUT swapped), SJ-3524 jack, KLJ-5018 buzzer, and the MST22D18G2 switch (COM_A/COM_B for the commons, A_RADIO/B_RADIO and A_PC/B_PC for the throws). |
| `netlist.csv` | One row per pad: net, ref, **pad number**, pin function, part. Pads that are deliberately unconnected are listed as `(not connected)`. |
| `schematic.svg` / `.png` | Schematic auto-drawn by tscircuit from the source. It is grouped by section, but tscircuit draws some long wires, so read it alongside `netlist.csv`. |
| `kicad/` | KiCad schematic exported by tscircuit, if you'd rather review in KiCad. Schematic only: tscircuit's KiCad PCB export has no routed copper. It has not been opened in KiCad here. |
| `compare_netlist.py` | Proves this source connects exactly the pads the board was routed from (`../design/design.json`). The routed design names the MCW parts R_A, R_B, C_F, C_DC and Q_PTT; the script maps them to R12, R13, C16, C17 and Q2, the names used here and in the order files. Result: **45 nets, IDENTICAL**. |

## How the source is tied to the board being ordered

1. **Source = routed design.** `compare_netlist.py` compares connectivity pad by pad. Result: identical, 45 nets.
2. **Routed design = Gerber copper.** A separate reviewer wrote their own extraction from the Gerber copper and drill
   files, with clear-polarity pour holes handled. Re-run on the final routing: all 45 nets each one copper group,
   0 opens, 0 shorts, no floating copper.
3. **CPL = footprints.** Each EasyEDA footprint was placed at the CPL X/Y and rotation, and every numbered pad landed
   on the same-numbered board pad. All polarised parts matched with 0.000 mm error.

To rebuild: `npm i tscircuit @tscircuit/cli`, then `npx tsci build paddle-keyer.tsx` and
`python3 compare_netlist.py dist/paddle-keyer/circuit.json ../design/design.json`. The schematic PDF is in `../docs/`.

## Pin maps worth checking (both reviewers verified these against datasheets)

- **K1 SHOU HAN MST22D18G2 DPDT slide switch.** Six SMD pads, no locating holes.
  - Pole A (pads 1-2-3): 2 = common (USB D+), 1 = tip (RADIO), 3 = D+ to the RP2040 (PC).
  - Pole B (pads 4-5-6): 5 = common (USB D−), 4 = ring (RADIO), 6 = D− to the RP2040 (PC).
  - Pads 1/4 are on the −x side, labelled RADIO; pads 3/6 on the +x side, labelled PC. This assumes the slider joins
    the common to the throw on the side it is pushed towards. Confirm with a meter on the first board (see the README).
- **J2 CUI SJ-3524-SMT.** 1 sleeve, 2 tip, 3 ring, 4 tip switch (unused).
- **J1 USB-C 16P.**
  - VBUS on pads 16 and 25; GND on 15 and 26, with shell pads 13 and 14.
  - CC1 = 18 (A5), CC2 = 24 (B5), each with its own 5.1 k to GND.
  - D+ = 20 + 22, D− = 21 + 19.
- **U3 XC6206 SOT-23 "MR".** 1 VSS, 2 VOUT, 3 VIN.
- **Q1–Q4 (2N7002 / AO3400A).** 1 G, 2 S, 3 D.
- **D1 1N4148W.** Pad 1 is the cathode. **LED1.** Pad 1 is the anode.
- **RP2040 GPIOs.** GPIO0–4 are pins 2–6 (dit, dah, buzzer, MCW tone, PTT). GPIO25 is pin 37 (LED).

## Deliberately unconnected, and open points

- **RP2040 RUN (pin 26).** Left floating on the internal pull-up. The datasheet allows this, and the Raspberry Pi Pico
  does the same. One reviewer suggested tying it to 3V3 so RF pickup near a transmitter cannot pull it low and reset the chip.
- **W25Q32 exposed pads (U2 pads 9/10).** Left floating. Not confirmed against Winbond's datasheet; tying them to GND
  would be the conservative choice.
- **Unused pins.** USB-C SBU1/SBU2, the jack's tip switch, buzzer pad 3 and the unused GPIOs are not connected.
- **No ESD protection on tip/ring or USB.** In radio mode, tip/ring connect straight to the radio's USB D+/D−.
- **USB series resistors are 22 Ω.** The datasheet suggests 27 Ω; 22 Ω is a JLCPCB Basic part and works in practice.
