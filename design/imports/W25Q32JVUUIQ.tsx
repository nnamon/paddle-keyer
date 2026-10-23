import type { ChipProps } from "@tscircuit/props"

const pinLabels = {
  pin1: ["N_CS"],
  pin2: ["DO_IO1"],
  pin3: ["WP__IO2"],
  pin4: ["GND"],
  pin5: ["DI_IO0"],
  pin6: ["CLK"],
  pin7: ["HOLD__or_RESET__IO3"],
  pin8: ["VCC"],
  pin9: ["EP1"],
  pin10: ["EP2"]
} as const

const pinAttributes = {
  pin4: {requiresGround: true},
  pin8: {requiresPower: true}
} as const

export const W25Q32JVUUIQ = (props: ChipProps<typeof pinLabels>) => {
  return (
    <chip
      pinLabels={pinLabels}
      pinAttributes={pinAttributes}
      supplierPartNumbers={{
  "jlcpcb": [
    "C2999380"
  ]
}}
      manufacturerPartNumber="W25Q32JVUUIQ"
      footprint={<footprint>
        <smtpad portHints={["pin1"]} pcbX="-1.199896mm" pcbY="-1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin2"]} pcbX="-0.40005mm" pcbY="-1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin3"]} pcbX="0.40005mm" pcbY="-1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin4"]} pcbX="1.199896mm" pcbY="-1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin5"]} pcbX="1.199896mm" pcbY="1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin6"]} pcbX="0.40005mm" pcbY="1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin7"]} pcbX="-0.40005mm" pcbY="1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin8"]} pcbX="-1.199896mm" pcbY="1.299972mm" width="0.3999992mm" height="0.7999984mm" shape="rect" />
<smtpad portHints={["pin9"]} pcbX="-0.802132mm" pcbY="0mm" width="0.7999984mm" height="0.350012mm" shape="rect" />
<smtpad portHints={["pin10"]} pcbX="0.798068mm" pcbY="0mm" width="0.7999984mm" height="0.350012mm" shape="rect" />
<silkscreenpath route={[{"x":-2.001037399999973,"y":1.6003270000001066},{"x":-2.001037399999973,"y":-1.600047600000039}]} />
<silkscreenpath route={[{"x":-2.0021041999999625,"y":1.6001238000000058},{"x":-1.602054199999884,"y":1.6001238000000058}]} />
<silkscreenpath route={[{"x":-2.0021041999999625,"y":-1.5998698000000786},{"x":-1.602054199999884,"y":-1.5998698000000786}]} />
<silkscreenpath route={[{"x":1.996922599999948,"y":1.6003270000001066},{"x":1.5981171999999333,"y":1.6003270000001066}]} />
<silkscreenpath route={[{"x":1.996922599999948,"y":-1.600047600000039},{"x":1.5981171999999333,"y":-1.600047600000039}]} />
<silkscreenpath route={[{"x":1.996922599999948,"y":-1.600047600000039},{"x":1.996922599999948,"y":1.6003270000001066}]} />
<silkscreencircle pcbX="-1.18999mm" pcbY="-2.080006mm" radius="0.130048mm" />
<silkscreentext text="{NAME}" pcbX="-0.022606mm" pcbY="2.705102mm" anchorAlignment="center" fontSize="1mm" />
<courtyardoutline outline={[{"x":-2.260003599999891,"y":1.9499712000001637},{"x":2.2600036000000046,"y":1.9499712000001637},{"x":2.2600036000000046,"y":-1.94997120000005},{"x":-2.260003599999891,"y":-1.94997120000005},{"x":-2.260003599999891,"y":1.9499712000001637}]} />
      </footprint>}
      cadModel={{
        objUrl: "https://modelcdn.tscircuit.com/easyeda_models/assets/C2999380.obj?uuid=9166fe3ff01344209f5f67a7ad3973b5",
        stepUrl: "https://modelcdn.tscircuit.com/easyeda_models/assets/C2999380.step?uuid=9166fe3ff01344209f5f67a7ad3973b5",
        pcbRotationOffset: 90,
        modelOriginPosition: { x: 0.000012699999956566899, y: 0, z: 0 },
      }}
      {...props}
    />
  )
}