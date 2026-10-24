/**
 * 9V1NE paddle keyer v0.3.0, readable tscircuit source.
 *
 * RP2040 USB keyer for a morse paddle: VBand (USB keyboard, L/R Ctrl) and Vail (USB MIDI),
 * buzzer sidetone, standalone iambic practice oscillator on a USB power bank, optional MCW tone + PTT out.
 *
 * One USB-C receptacle (J1). A DPDT slide switch (K1, SHOU HAN MST22D18G2) picks the mode by hand:
 *   - PC: USB D+/D- go to the RP2040 (keyboard / MIDI keyer, or standalone on a power bank).
 *   - RADIO: USB D+/D- reach the paddle jack tip/ring through an RF filter (bead + 100 pF per line, a bead in the
 *     sleeve too), fully passive.
 *   v0.2.1a, kept in git history, did the same job with a 5 V relay that switched on USB power.
 *
 * Board: 15.0 x 61.7 mm, 2 layers, all assembled parts on top. Coordinates are centred on the board
 * (y = +30.85 is the USB-C end, y = -30.85 is the paddle-jack end).
 *
 * Pin names below are the datasheet pin functions. Each part's pad NUMBER (what JLCPCB places by) is in
 * parts/*.tsx; the footprints there are JLCPCB/EasyEDA's own.
 *
 * NOTE: this file carries parts, placement and connectivity. The copper on the ordered board was routed
 * outside tscircuit (Freerouting + hand fixes + GND pour); the Gerbers are the record of the copper, and
 * check_netlist.py proves the Gerber copper connects exactly the nets declared here.
 */
import { AO3400A } from "./parts/AO3400A"
import { A_1N4148W } from "./parts/A_1N4148W"
import { A_2N7002 } from "./parts/A_2N7002"
import { MST22D18G2 } from "./parts/MST22D18G2"
import { KLJ_5018 } from "./parts/KLJ_5018"
import { KT_0603R } from "./parts/KT_0603R"
import { RP2040 } from "./parts/RP2040"
import { SJ_3524_SMT_TR } from "./parts/SJ_3524_SMT_TR"
import { TYPE_C_16PIN_2MD_073_ } from "./parts/TYPE_C_16PIN_2MD_073_"
import { W25Q32JVUUIQ } from "./parts/W25Q32JVUUIQ"
import { X322512MSB4SI } from "./parts/X322512MSB4SI"
import { XC6206P332MR_G } from "./parts/XC6206P332MR_G"
import { TS_1088_AR02016 } from "./parts/TS_1088_AR02016"

const lcsc = (code: string) => ({ jlcpcb: [code] })

// 15 x 61.7 mm, 1 mm corner radius
const W = 15
const L = 61.7
const R = 1
const corner = (cx: number, cy: number, a0: number) =>
  Array.from({ length: 7 }, (_, k) => {
    const a = ((a0 + k * 15) * Math.PI) / 180
    return { x: +(cx + R * Math.cos(a)).toFixed(4), y: +(cy + R * Math.sin(a)).toFixed(4) }
  })
const outline = [
  ...corner(W / 2 - R, -L / 2 + R, -90),
  ...corner(W / 2 - R, L / 2 - R, 0),
  ...corner(-W / 2 + R, L / 2 - R, 90),
  ...corner(-W / 2 + R, -L / 2 + R, 180),
]

export default () => (
  <board
    outline={outline}
    pcbStyle={{ viaHoleDiameter: "0.3mm", viaPadDiameter: "0.6mm" }}
    minTraceWidth="0.15mm"
    traceClearance="0.15mm"
    routingDisabled
    placementDrcChecksDisabled // tight 0402 placement: real pad-to-pad clearance is checked on the Gerbers (DRC + DFM)
  >
    {/* ======================= USB-C receptacle ======================= */}
    {/* SHOU HAN TYPE-C 16PIN 2MD(073). Both D+ pads and both D- pads are joined (either plug orientation). */}
    <TYPE_C_16PIN_2MD_073_ name="J1" schX={-22} schY={8} pcbX="0mm" pcbY="25.81mm" pcbRotation={180} supplierPartNumbers={lcsc("C2765186")} />
    <trace from=".J1 > .VBUS1" to="net.VBUS" />
    <trace from=".J1 > .VBUS2" to="net.VBUS" />
    <trace from=".J1 > .GND1" to="net.GND" />
    <trace from=".J1 > .GND2" to="net.GND" />
    <trace from=".J1 > .EH1" to="net.GND" /> {/* shell tabs */}
    <trace from=".J1 > .EH2" to="net.GND" />
    <trace from=".J1 > .Dp1" to="net.USB_DP_C" />
    <trace from=".J1 > .Dp2" to="net.USB_DP_C" />
    <trace from=".J1 > .Dn1" to="net.USB_DM_C" />
    <trace from=".J1 > .Dn2" to="net.USB_DM_C" />
    {/* CC1/CC2: 5.1k Rd to GND each = USB sink, so a PC/charger supplies 5 V. SBU1/SBU2 unused. */}
    <resistor name="R1" schX={-18} schY={4.5} resistance="5.1k" footprint="0402" pcbX="6.1mm" pcbY="19.15mm" pcbRotation={90} supplierPartNumbers={lcsc("C25905")} />
    <resistor name="R2" schX={-16.5} schY={4.5} resistance="5.1k" footprint="0402" pcbX="-6.1mm" pcbY="19.15mm" pcbRotation={90} supplierPartNumbers={lcsc("C25905")} />
    <trace from=".J1 > .CC1" to="net.CC1" />
    <trace from=".R1 > .pin1" to="net.CC1" />
    <trace from=".R1 > .pin2" to="net.GND" />
    <trace from=".J1 > .CC2" to="net.CC2" />
    <trace from=".R2 > .pin1" to="net.CC2" />
    <trace from=".R2 > .pin2" to="net.GND" />

    {/* ======================= PC / RADIO switch ======================= */}
    {/* SHOU HAN MST22D18G2 DPDT slide switch, 6 SMD pads, no locating holes. Pads 2 and 5 are the commons.
        Pole A: 1 - 2 - 3 switches D+. Pole B: 4 - 5 - 6 switches D-.
        The slider joins the common to the pad on the side it is pushed towards (to be confirmed on the first board),
        so the -x side (pads 1/4) is labelled RADIO and the +x side (pads 3/6) PC on the silkscreen. */}
    <MST22D18G2 name="K1" schX={-11} schY={8} pcbX="0mm" pcbY="17.85mm" pcbRotation={0} supplierPartNumbers={lcsc("C431544")} />
    <trace from=".K1 > .COM_A" to="net.USB_DP_C" /> {/* common A = USB D+ */}
    <trace from=".K1 > .COM_B" to="net.USB_DM_C" /> {/* common B = USB D- */}
    <trace from=".K1 > .A_RADIO" to="net.TIP_K" /> {/* RADIO: D+ = paddle tip, through FB1 */}
    <trace from=".K1 > .B_RADIO" to="net.RING_K" /> {/* RADIO: D- = paddle ring, through FB2 */}

    {/* ======================= RF filter on the RADIO path (v0.3.0) ======================= */}
    {/* The radio's own transmission couples into the paddle and USB-C cables; on the v1.0.0 adapter it held the
        radio's dah input low. Per line: a ferrite bead in series (Sunlord GZ1608D601TF, 600 ohm at 100 MHz, 0.45 ohm DC,
        Basic) and 100 pF C0G to GND on the switch side (Basic). Paddle-cable RF meets an L-section; radio-cable RF is
        shunted at the keyer end. Keying is DC, so neither part affects it. PC mode bypasses both. */}
    <resistor name="FB1" schX={-16} schY={14} resistance="600" footprint="0603" pcbX="-0.9mm" pcbY="13.05mm" pcbRotation={0} supplierPartNumbers={lcsc("C1002")} />
    <trace from=".FB1 > .pin1" to="net.TIP" /> {/* jack side */}
    <trace from=".FB1 > .pin2" to="net.TIP_K" /> {/* switch side */}
    <capacitor name="C18" schX={-13} schY={13} capacitance="100pF" footprint="0402" pcbX="1.4mm" pcbY="13.05mm" pcbRotation={0} supplierPartNumbers={lcsc("C1546")} />
    <trace from=".C18 > .pin1" to="net.TIP_K" />
    <trace from=".C18 > .pin2" to="net.GND" />
    <resistor name="FB2" schX={-16} schY={11} resistance="600" footprint="0603" pcbX="-5.8mm" pcbY="13.05mm" pcbRotation={0} supplierPartNumbers={lcsc("C1002")} />
    <trace from=".FB2 > .pin1" to="net.RING" /> {/* jack side */}
    <trace from=".FB2 > .pin2" to="net.RING_K" /> {/* switch side */}
    <capacitor name="C19" schX={-13} schY={10} capacitance="100pF" footprint="0402" pcbX="-3.6mm" pcbY="13.05mm" pcbRotation={0} supplierPartNumbers={lcsc("C1546")} />
    <trace from=".C19 > .pin1" to="net.RING_K" />
    <trace from=".C19 > .pin2" to="net.GND" />
    <trace from=".K1 > .A_PC" to="net.DP_NO" /> {/* PC: to the RP2040 via R3 */}
    <trace from=".K1 > .B_PC" to="net.DM_NO" /> {/* PC: to the RP2040 via R4 */}

    {/* ======================= paddle jack + isolation ======================= */}
    {/* CUI SJ-3524-SMT 3.5 mm: tip = dit, ring = dah, sleeve = GND. */}
    <SJ_3524_SMT_TR name="J2" schX={-22} schY={-9} pcbX="0mm" pcbY="-21.65mm" pcbRotation={90} supplierPartNumbers={lcsc("C20182907")} />
    <trace from=".J2 > .TIP" to="net.TIP" />
    <trace from=".J2 > .RING" to="net.RING" />
    <trace from=".J2 > .SLEEVE" to="net.SLEEVE" /> {/* to GND through FB3 */}
    {/* FB3: a third bead in the sleeve, so all three paddle conductors are behind beads and common-mode RF on the
        paddle cable can't flow onto the board's GND and out along the USB-C cable (v0.3.0, Gate 1 finding 3). */}
    <resistor name="FB3" schX={-19} schY={-12} resistance="600" footprint="0603" pcbX="6.1mm" pcbY="-28.2mm" pcbRotation={90} supplierPartNumbers={lcsc("C1002")} />
    <trace from=".FB3 > .pin1" to="net.SLEEVE" />
    <trace from=".FB3 > .pin2" to="net.GND" />
    {/* 2N7002 pass FETs, gate on 3V3 (bidirectional level-shifter connection):
        powered: paddle pulls the drain low -> FET conducts -> GPIO (internal pull-up) reads low.
        unpowered (radio mode): gate at 0 V -> FET off, the GPIOs don't load the radio's tip/ring lines. */}
    <A_2N7002 name="Q3" schX={-15} schY={-7} pcbX="-5.2mm" pcbY="8.45mm" pcbRotation={0} supplierPartNumbers={lcsc("C8545")} />
    <trace from=".Q3 > .G" to="net.V3V3" />
    <trace from=".Q3 > .D" to="net.TIP" />
    <trace from=".Q3 > .S" to="net.DIT" />
    <A_2N7002 name="Q4" schX={-15} schY={-11} pcbX="5.2mm" pcbY="8.45mm" pcbRotation={0} supplierPartNumbers={lcsc("C8545")} />
    <trace from=".Q4 > .G" to="net.V3V3" />
    <trace from=".Q4 > .D" to="net.RING" />
    <trace from=".Q4 > .S" to="net.DAH" />

    {/* ======================= 3.3 V supply ======================= */}
    {/* Torex XC6206P332MR (SOT-23 "MR": pad 1 VSS, pad 2 VOUT, pad 3 VIN). */}
    <XC6206P332MR_G name="U3" schX={-22} schY={-1} pcbX="5.2mm" pcbY="3.55mm" pcbRotation={90} supplierPartNumbers={lcsc("C5446")} />
    <trace from=".U3 > .VIN" to="net.VBUS" />
    <trace from=".U3 > .VOUT" to="net.V3V3" />
    <trace from=".U3 > .VSS" to="net.GND" />
    <capacitor name="C2" schX={-25} schY={-2} capacitance="4.7uF" footprint="0402" pcbX="6.1mm" pcbY="16.15mm" pcbRotation={90} supplierPartNumbers={lcsc("C23733")} />
    <trace from=".C2 > .pin1" to="net.VBUS" />
    <trace from=".C2 > .pin2" to="net.GND" />
    <capacitor name="C3" schX={-19} schY={-2} capacitance="10uF" footprint="0603" pcbX="3.2mm" pcbY="6.55mm" pcbRotation={0} supplierPartNumbers={lcsc("C19702")} />
    <trace from=".C3 > .pin1" to="net.V3V3" />
    <trace from=".C3 > .pin2" to="net.GND" />

    {/* ======================= RP2040 ======================= */}
    <RP2040 name="U1" schX={0} schY={0} pcbX="0mm" pcbY="-2.95mm" pcbRotation={0} supplierPartNumbers={lcsc("C2040")} />
    {/* power: IOVDD x6, USB_VDD, ADC_AVDD and VREG_IN all on 3V3; internal regulator VREG_VOUT -> DVDD x2 */}
    <trace from=".U1 > .IOVDD1" to="net.V3V3" />
    <trace from=".U1 > .IOVDD2" to="net.V3V3" />
    <trace from=".U1 > .IOVDD3" to="net.V3V3" />
    <trace from=".U1 > .IOVDD4" to="net.V3V3" />
    <trace from=".U1 > .IOVDD5" to="net.V3V3" />
    <trace from=".U1 > .IOVDD6" to="net.V3V3" />
    <trace from=".U1 > .USB_VDD" to="net.V3V3" />
    <trace from=".U1 > .ADC_AVDD" to="net.V3V3" />
    <trace from=".U1 > .VREG_IN" to="net.V3V3" />
    <trace from=".U1 > .VREG_VOUT" to="net.DVDD" />
    <trace from=".U1 > .DVDD1" to="net.DVDD" />
    <trace from=".U1 > .DVDD2" to="net.DVDD" />
    <trace from=".U1 > .GND" to="net.GND" /> {/* exposed pad */}
    <trace from=".U1 > .TESTEN" to="net.GND" />
    {/* RUN (pad 26) is left unconnected: it has an internal pull-up. */}
    {/* decoupling: one 100 nF per IOVDD pin, 1 uF on VREG_IN and VREG_VOUT/DVDD */}
    <capacitor name="C4" schX={-4} schY={-10} capacitance="100nF" footprint="0402" pcbX="-5.2mm" pcbY="-0.35mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C5" schX={-2.5} schY={-10} capacitance="100nF" footprint="0402" pcbX="-5.2mm" pcbY="-3.95mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C6" schX={-1} schY={-10} capacitance="100nF" footprint="0402" pcbX="-5.2mm" pcbY="-6.95mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C8" schX={0.5} schY={-10} capacitance="100nF" footprint="0402" pcbX="5.2mm" pcbY="-3.95mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C9" schX={2} schY={-10} capacitance="100nF" footprint="0402" pcbX="5.2mm" pcbY="-0.35mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C10" schX={3.5} schY={-10} capacitance="100nF" footprint="0402" pcbX="3.9mm" pcbY="1.55mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C12" schX={5} schY={-10} capacitance="1uF" footprint="0402" pcbX="3mm" pcbY="3.15mm" pcbRotation={90} supplierPartNumbers={lcsc("C52923")} />
    <trace from=".C4 > .pin1" to="net.V3V3" /> {/* IOVDD6 */}
    <trace from=".C5 > .pin1" to="net.V3V3" /> {/* IOVDD5 */}
    <trace from=".C6 > .pin1" to="net.V3V3" /> {/* IOVDD4 */}
    <trace from=".C8 > .pin1" to="net.V3V3" /> {/* IOVDD3 */}
    <trace from=".C9 > .pin1" to="net.V3V3" /> {/* IOVDD2 */}
    <trace from=".C10 > .pin1" to="net.V3V3" /> {/* IOVDD1 / USB_VDD */}
    <trace from=".C12 > .pin1" to="net.V3V3" /> {/* VREG_IN / ADC_AVDD */}
    <capacitor name="C7" schX={7} schY={-10} capacitance="1uF" footprint="0402" pcbX="5.2mm" pcbY="-6.95mm" pcbRotation={90} supplierPartNumbers={lcsc("C52923")} />
    <capacitor name="C11" schX={8.5} schY={-10} capacitance="1uF" footprint="0402" pcbX="2.65mm" pcbY="1.55mm" pcbRotation={0} supplierPartNumbers={lcsc("C52923")} />
    <trace from=".C7 > .pin1" to="net.DVDD" /> {/* DVDD2 */}
    <trace from=".C11 > .pin1" to="net.DVDD" /> {/* VREG_VOUT / DVDD1 */}
    {[4, 5, 6, 7, 8, 9, 10, 11, 12].map((n) => (
      <trace key={n} from={`.C${n} > .pin2`} to="net.GND" />
    ))}

    {/* USB (PC mode): switch PC contacts -> 22 R series -> USB_DP / USB_DM */}
    <resistor name="R3" schX={-6} schY={7.5} resistance="22" footprint="0402" pcbX="0.95mm" pcbY="3.15mm" pcbRotation={90} supplierPartNumbers={lcsc("C25092")} />
    <resistor name="R4" schX={-6} schY={6.5} resistance="22" footprint="0402" pcbX="2.05mm" pcbY="3.15mm" pcbRotation={90} supplierPartNumbers={lcsc("C25092")} />
    <trace from=".R3 > .pin2" to="net.DP_NO" />
    <trace from=".R3 > .pin1" to="net.USB_DP" />
    <trace from=".U1 > .USB_DP" to="net.USB_DP" />
    <trace from=".R4 > .pin2" to="net.DM_NO" />
    <trace from=".R4 > .pin1" to="net.USB_DM" />
    <trace from=".U1 > .USB_DM" to="net.USB_DM" />

    {/* 12 MHz crystal: 33 pF load caps (~20 pF with stray, the crystal's CL), 1k series on XOUT (RP2040 hardware design guide) */}
    <X322512MSB4SI name="Y1" schX={-7} schY={-4} loadCapacitance="20pF" pcbX="-3.2mm" pcbY="-10.65mm" pcbRotation={180} supplierPartNumbers={lcsc("C9002")} />
    <capacitor name="C14" schX={-9} schY={-6} capacitance="33pF" footprint="0402" pcbX="-3.4mm" pcbY="-7.85mm" pcbRotation={90} supplierPartNumbers={lcsc("C1562")} />
    <capacitor name="C15" schX={-5} schY={-6} capacitance="33pF" footprint="0402" pcbX="-5.6mm" pcbY="-11.45mm" pcbRotation={90} supplierPartNumbers={lcsc("C1562")} />
    <resistor name="R5" schX={-5} schY={-2} resistance="1k" footprint="0402" pcbX="-2.4mm" pcbY="-7.85mm" pcbRotation={90} supplierPartNumbers={lcsc("C11702")} />
    <trace from=".U1 > .XIN" to="net.XIN" />
    <trace from=".Y1 > .pin1" to="net.XIN" />
    <trace from=".C14 > .pin1" to="net.XIN" />
    <trace from=".U1 > .XOUT" to="net.XOUT_R" />
    <trace from=".R5 > .pin1" to="net.XOUT_R" />
    <trace from=".R5 > .pin2" to="net.XOUT" />
    <trace from=".Y1 > .pin3" to="net.XOUT" />
    <trace from=".C15 > .pin1" to="net.XOUT" />
    <trace from=".Y1 > .pin2" to="net.GND" /> {/* case pads */}
    <trace from=".Y1 > .pin4" to="net.GND" />
    <trace from=".C14 > .pin2" to="net.GND" />
    <trace from=".C15 > .pin2" to="net.GND" />

    {/* QSPI flash (Winbond W25Q32JV, USON-8 3x4) */}
    <W25Q32JVUUIQ name="U2" schX={10} schY={5} pcbX="-3.2mm" pcbY="4.15mm" pcbRotation={0} supplierPartNumbers={lcsc("C2999380")} />
    <trace from=".U2 > .N_CS" to="net.QSPI_SS" />
    <trace from=".U1 > .QSPI_SS" to="net.QSPI_SS" />
    <trace from=".U2 > .CLK" to="net.QSPI_SCLK" />
    <trace from=".U1 > .QSPI_SCLK" to="net.QSPI_SCLK" />
    <trace from=".U2 > .DI_IO0" to="net.QSPI_SD0" />
    <trace from=".U1 > .QSPI_SD0" to="net.QSPI_SD0" />
    <trace from=".U2 > .DO_IO1" to="net.QSPI_SD1" />
    <trace from=".U1 > .QSPI_SD1" to="net.QSPI_SD1" />
    <trace from=".U2 > .WP__IO2" to="net.QSPI_SD2" />
    <trace from=".U1 > .QSPI_SD2" to="net.QSPI_SD2" />
    <trace from=".U2 > .HOLD__or_RESET__IO3" to="net.QSPI_SD3" />
    <trace from=".U1 > .QSPI_SD3" to="net.QSPI_SD3" />
    <trace from=".U2 > .VCC" to="net.V3V3" />
    <trace from=".U2 > .GND" to="net.GND" />
    <capacitor name="C13" schX={14} schY={5} capacitance="100nF" footprint="0402" pcbX="-6.1mm" pcbY="5.95mm" pcbRotation={90} supplierPartNumbers={lcsc("C1525")} />
    <trace from=".C13 > .pin1" to="net.V3V3" />
    <trace from=".C13 > .pin2" to="net.GND" />

    {/* paddle inputs (internal pull-ups in firmware) */}
    <trace from=".U1 > .GPIO0" to="net.DIT" />
    <trace from=".U1 > .GPIO1" to="net.DAH" />

    {/* ======================= sidetone buzzer ======================= */}
    {/* KLJ-5018 magnetic buzzer (coil 12 +/- 3 R, rated 3 Vp-p at 1/2 duty) from VBUS via 2 x 10 R 1206 1/4 W in series:
        about 156 mA peak, 1.9 V across the coil. Low-side AO3400A on GPIO2, PWM duty capped at 25 % in firmware, so each
        resistor averages 60-80 mW. Held fully on they would dissipate 0.24-0.33 W each, at or over rating: only the
        firmware cap and its 1 s watchdog protect them. The resistors sit between the MCW parts and the switch. */}
    <KLJ_5018 name="BZ1" schX={12} schY={-4} pcbX="2.6mm" pcbY="-10.95mm" pcbRotation={270} supplierPartNumbers={lcsc("C201045")} />
    <resistor name="R14" schX={10.5} schY={-1} resistance="10" footprint="1206" pcbX="2.6mm" pcbY="11.35mm" pcbRotation={0} supplierPartNumbers={lcsc("C17903")} />
    <resistor name="R11" schX={12} schY={-1} resistance="10" footprint="1206" pcbX="-2.6mm" pcbY="11.35mm" pcbRotation={0} supplierPartNumbers={lcsc("C17903")} />
    <AO3400A name="Q1" schX={12} schY={-7} pcbX="5.2mm" pcbY="-16.05mm" pcbRotation={0} supplierPartNumbers={lcsc("C20917")} />
    <A_1N4148W name="D1" schX={15} schY={-4} pcbX="6.1mm" pcbY="-24.05mm" pcbRotation={90} supplierPartNumbers={lcsc("C81598")} />
    <trace from=".R14 > .pin2" to="net.VBUS" />
    <trace from=".R14 > .pin1" to="net.BZ_R" />
    <trace from=".R11 > .pin2" to="net.BZ_R" />
    <trace from=".R11 > .pin1" to="net.BZ_POS" />
    <trace from=".BZ1 > .POS" to="net.BZ_POS" />
    <trace from=".BZ1 > .NEG" to="net.BZ_NEG" />
    <trace from=".Q1 > .D" to="net.BZ_NEG" />
    <trace from=".Q1 > .S" to="net.GND" />
    <trace from=".Q1 > .G" to="net.BZ_GATE" />
    <trace from=".U1 > .GPIO2" to="net.BZ_GATE" />
    <trace from=".D1 > .cathode" to="net.BZ_POS" /> {/* flyback across the buzzer coil */}
    <trace from=".D1 > .anode" to="net.BZ_NEG" />

    {/* ======================= status LED ======================= */}
    <KT_0603R name="LED1" schX={19} schY={-6} pcbX="6.3mm" pcbY="-4.45mm" pcbRotation={90} supplierPartNumbers={lcsc("C2286")} />
    <resistor name="R8" schX={19} schY={-3} resistance="1k" footprint="0402" pcbX="6.3mm" pcbY="-2.25mm" pcbRotation={90} supplierPartNumbers={lcsc("C11702")} />
    <trace from=".U1 > .GPIO25" to="net.LED_A" />
    <trace from=".R8 > .pin2" to="net.LED_A" />
    <trace from=".R8 > .pin1" to="net.LED_R" />
    <trace from=".LED1 > .anode" to="net.LED_R" />
    <trace from=".LED1 > .cathode" to="net.GND" />

    {/* ======================= MCW out (tone + PTT, off by default) ======================= */}
    {/* tone: GPIO3 PWM -> 47k / 1k divider (~70 mV, mic level) -> 1 uF DC block -> TONE pad; 100 nF softens the edges */}
    <resistor name="R12" schX={18} schY={3} resistance="47k" footprint="0402" pcbX="-2.5mm" pcbY="7.55mm" pcbRotation={90} supplierPartNumbers={lcsc("C25792")} />
    <resistor name="R13" schX={20} schY={1} resistance="1k" footprint="0402" pcbX="-1.3mm" pcbY="7.55mm" pcbRotation={90} supplierPartNumbers={lcsc("C11702")} />
    <capacitor name="C16" schX={21.5} schY={1} capacitance="100nF" footprint="0402" pcbX="-0.3mm" pcbY="5.75mm" pcbRotation={0} supplierPartNumbers={lcsc("C1525")} />
    <capacitor name="C17" schX={22} schY={3} capacitance="1uF" footprint="0402" pcbX="-1.9mm" pcbY="9.35mm" pcbRotation={0} supplierPartNumbers={lcsc("C52923")} />
    <trace from=".U1 > .GPIO3" to="net.TONE_PWM" />
    <trace from=".R12 > .pin1" to="net.TONE_PWM" />
    <trace from=".R12 > .pin2" to="net.TONE_D" />
    <trace from=".R13 > .pin1" to="net.TONE_D" />
    <trace from=".C16 > .pin1" to="net.TONE_D" />
    <trace from=".C17 > .pin1" to="net.TONE_D" />
    <trace from=".R13 > .pin2" to="net.GND" />
    <trace from=".C16 > .pin2" to="net.GND" />
    {/* PTT: GPIO4 -> AO3400A, open drain to the PTT pad (pulls the radio's PTT line to ground) */}
    <AO3400A name="Q2" schX={18} schY={7} pcbX="1.3mm" pcbY="8.75mm" pcbRotation={90} supplierPartNumbers={lcsc("C20917")} />
    <trace from=".U1 > .GPIO4" to="net.PTT_GATE" />
    <trace from=".Q2 > .G" to="net.PTT_GATE" />
    <trace from=".Q2 > .S" to="net.GND" />

    {/* ======================= fish touch key (off by default in firmware) ======================= */}
    {/* the exposed-copper fish on the back is a capacitive touch pad: fish -> 2 x 10k (static limiting) -> GPIO18; */}
    {/* 1M to GND sets the discharge time the firmware measures. The fish copper is merged onto TP_FISH in the Gerbers. */}
    <resistor name="R15" schX={22} schY={-16} resistance="10k" footprint="0402" pcbX="4.1mm" pcbY="-22mm" pcbRotation={90} supplierPartNumbers={lcsc("C25744")} />
    <resistor name="R16" schX={20} schY={-16} resistance="10k" footprint="0402" pcbX="4.1mm" pcbY="-24.2mm" pcbRotation={90} supplierPartNumbers={lcsc("C25744")} />
    <resistor name="R17" schX={18} schY={-18} resistance="1M" footprint="0402" pcbX="6.05mm" pcbY="-19.7mm" pcbRotation={90} supplierPartNumbers={lcsc("C26083")} />
    <testpoint name="TP_FISH" schX={26} schY={-16} layer="bottom" footprintVariant="pad" padDiameter="1mm" pcbX="3.6mm" pcbY="-24mm" doNotPlace />
    <trace from=".TP_FISH > .pin1" to="net.FISH" />
    <trace from=".R15 > .pin1" to="net.FISH" />
    <trace from=".R15 > .pin2" to="net.TOUCH_A" />
    <trace from=".R16 > .pin1" to="net.TOUCH_A" />
    <trace from=".R16 > .pin2" to="net.TOUCH" />
    <trace from=".R17 > .pin1" to="net.TOUCH" />
    <trace from=".R17 > .pin2" to="net.GND" />
    <trace from=".U1 > .GPIO18" to="net.TOUCH" />

    {/* ======================= bottom bare pads (not assembled) ======================= */}
    {/* 2.8 x 1.2 mm bars in production (the build script reshapes these round test pads) */}
    <testpoint name="TP_TONE" schX={26} schY={3} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="16.15mm" doNotPlace />
    <testpoint name="TP_GNDP" schX={26} schY={1.5} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="18.69mm" doNotPlace />
    <testpoint name="TP_PTT" schX={26} schY={7} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="21.23mm" doNotPlace />
    <trace from=".TP_TONE > .pin1" to="net.TONE" />
    <trace from=".C17 > .pin2" to="net.TONE" />
    <trace from=".TP_GNDP > .pin1" to="net.GND" />
    <trace from=".TP_PTT > .pin1" to="net.PTT" />
    <trace from=".Q2 > .D" to="net.PTT" />
    {/* BOOT: bridge to GND while plugging in -> QSPI_SS low -> RP2040 USB bootloader. 1k so a bridge can't fight the flash CS. */}
    <resistor name="R7" schX={22} schY={-9} resistance="1k" footprint="0402" pcbX="-6.3mm" pcbY="2.85mm" pcbRotation={90} supplierPartNumbers={lcsc("C11702")} />
    <trace from=".R7 > .pin2" to="net.QSPI_SS" />
    <testpoint name="TP_BOOT" schX={26} schY={-9} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="-28.65mm" doNotPlace />
    <testpoint name="TP_SWCLK" schX={26} schY={-10.5} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="-26.11mm" doNotPlace />
    <testpoint name="TP_GNDB" schX={26} schY={-12} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="-23.57mm" doNotPlace />
    <testpoint name="TP_SWDIO" schX={26} schY={-13.5} layer="bottom" footprintVariant="pad" padDiameter="1.6mm" pcbX="-5mm" pcbY="-21.03mm" doNotPlace />
    <trace from=".TP_BOOT > .pin1" to="net.BOOT" />
    {/* BOOT button on top beside the jack: hold while plugging in = same as bridging the BOOT pad to GND */}
    <TS_1088_AR02016 name="SW1" schX={22} schY={-12} pcbX="-5.05mm" pcbY="-15.75mm" pcbRotation={90} supplierPartNumbers={lcsc("C720477")} />
    <trace from=".SW1 > .pin1" to="net.BOOT" />
    <trace from=".SW1 > .pin2" to="net.GND" />
    <trace from=".R7 > .pin1" to="net.BOOT" />
    <trace from=".TP_SWCLK > .pin1" to="net.SWCLK" />
    <trace from=".U1 > .SWCLK" to="net.SWCLK" />
    <trace from=".TP_GNDB > .pin1" to="net.GND" />
    <trace from=".TP_SWDIO > .pin1" to="net.SWDIO" />
    <trace from=".U1 > .SWD" to="net.SWDIO" />
  </board>
)
