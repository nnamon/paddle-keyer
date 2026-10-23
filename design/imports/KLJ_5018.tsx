import type { ChipProps } from "@tscircuit/props"

const pinLabels = {
  pin1: ["_POS"],
  pin2: ["_NEG"],
  pin3: ["pin3"]
} as const

export const KLJ_5018 = (props: ChipProps<typeof pinLabels>) => {
  return (
    <chip
      pinLabels={pinLabels}
      symbol={
        <symbol>
          <schematicpath points={[{"x":-0.12,"y":0.06},{"x":-0.12,"y":-0.06}]} strokeColor="#880000" />
          <schematicpath points={[{"x":-0.18,"y":0},{"x":-0.06,"y":0}]} strokeColor="#880000" />
          <port name="pin3" pinNumber={3} aliases={["3"]} direction="right" schX={0.4} schY={0.4} schStemLength={0.4} />
          <port name="pin2" pinNumber={2} aliases={["_NEG"]} direction="right" schX={0.4} schY={0.2} schStemLength={0.4} />
          <port name="pin1" pinNumber={1} aliases={["_POS"]} direction="right" schX={0.4} schY={0} schStemLength={0.4} />
          <schematicpath points={[{"x":-0.32,"y":0.32},{"x":0,"y":0.32},{"x":0,"y":-0.12},{"x":-0.32,"y":-0.12},{"x":-0.6,"y":-0.4},{"x":-0.6,"y":0.6},{"x":-0.32,"y":0.32}]} strokeColor="#880000" />
          <schematictext schX={-0.089} schY={0.806} text="{NAME}" fontSize={0.2} anchor="bottom_center" />
        </symbol>
      }
      supplierPartNumbers={{
  "jlcpcb": [
    "C201045"
  ]
}}
      manufacturerPartNumber="KLJ-5018"
      footprint={<footprint>
        <smtpad portHints={["pin1"]} pcbX="1.700022mm" pcbY="-2.499995mm" width="0.999998mm" height="1.999996mm" shape="rect" />
<smtpad portHints={["pin2"]} pcbX="1.700022mm" pcbY="2.499995mm" width="0.999998mm" height="1.999996mm" shape="rect" />
<smtpad portHints={["pin3"]} pcbX="-1.700022mm" pcbY="-2.499995mm" width="0.999998mm" height="1.999996mm" shape="rect" />
<silkscreenpath route={[{"x":1.4249653999999055,"y":-0.8998458000000937},{"x":2.1500083999999333,"y":-0.8998458000000937}]} />
<silkscreenpath route={[{"x":1.7750281999999515,"y":-1.1998706000001675},{"x":1.7750281999999515,"y":-0.4998720000000958}]} />
<silkscreenpath route={[{"x":-1.30050540000002,"y":2.601087000000007},{"x":-1.3995400000001155,"y":2.601087000000007},{"x":-2.5999693999999636,"y":2.6000963999998703},{"x":-2.6009599999999864,"y":1.3996670000000222}]} />
<silkscreenpath route={[{"x":-2.5999693999999636,"y":-2.5998424000001705},{"x":-2.4000460000000885,"y":-2.5998424000001705}]} />
<silkscreenpath route={[{"x":2.5999693999999636,"y":2.6000963999998703},{"x":2.400045999999975,"y":2.6000963999998703}]} />
<silkscreenpath route={[{"x":2.5999693999999636,"y":-2.5998424000001705},{"x":2.400045999999975,"y":-2.5998424000001705}]} />
<silkscreenpath route={[{"x":-1.299946600000112,"y":2.6000963999998703},{"x":0.9999979999998914,"y":2.6000963999998703}]} />
<silkscreenpath route={[{"x":2.5999693999999636,"y":-2.5998424000001705},{"x":2.5999693999999636,"y":2.6000963999998703}]} />
<silkscreenpath route={[{"x":-2.5999693999999636,"y":-2.5998424000001705},{"x":-2.5999693999999636,"y":1.4001749999999902}]} />
<silkscreenpath route={[{"x":1.7750281999999515,"y":0.5001259999999093},{"x":1.7750281999999515,"y":1.0001249999999118}]} />
<silkscreenpath route={[{"x":-0.999998000000005,"y":-2.6008330000000797},{"x":0.9999979999998914,"y":-2.5998424000001705}]} />
<silkscreentext text="{NAME}" pcbX="0.0127mm" pcbY="4.500247mm" anchorAlignment="center" fontSize="1mm" />
<fabricationnotepath route={[{"x":1.5000223999999207,"y":-0.7999984000000495},{"x":2.000021400000037,"y":-0.7999984000000495},{"x":2.200021000000106,"y":-0.7999984000000495},{"x":2.200021000000106,"y":-0.9999980000001187},{"x":1.400022599999943,"y":-0.9999980000001187},{"x":1.400022599999943,"y":-0.7999984000000495},{"x":1.5000223999999207,"y":-0.7999984000000495}]} strokeWidth="0mm" isFilled hasStroke={false} />
<fabricationnotepath route={[{"x":1.6999966000000768,"y":-1.199997600000188},{"x":1.6999966000000768,"y":-0.6999986000000717},{"x":1.6999966000000768,"y":-0.4999990000001162},{"x":1.8999961999999186,"y":-0.4999990000001162},{"x":1.8999961999999186,"y":-1.299997400000052},{"x":1.6999966000000768,"y":-1.299997400000052},{"x":1.6999966000000768,"y":-1.199997600000188}]} strokeWidth="0mm" isFilled hasStroke={false} />
<fabricationnotepath route={[{"x":1.6999458000000232,"y":0.49992279999992206},{"x":1.6999458000000232,"y":0.9999471999998377},{"x":1.6999458000000232,"y":1.199946799999907},{"x":1.8999453999999787,"y":1.199946799999907},{"x":1.8999453999999787,"y":0.39994839999985743},{"x":1.6999458000000232,"y":0.39994839999985743},{"x":1.6999458000000232,"y":0.49992279999992206}]} strokeWidth="0mm" isFilled hasStroke={false} />
<courtyardoutline outline={[{"x":-2.7499950000001263,"y":3.7499930000000177},{"x":2.749994999999899,"y":3.7499930000000177},{"x":2.749994999999899,"y":-3.7499930000001314},{"x":-2.7499950000001263,"y":-3.7499930000001314},{"x":-2.7499950000001263,"y":3.7499930000000177}]} />
      </footprint>}
      cadModel={{
        objUrl: "https://modelcdn.tscircuit.com/easyeda_models/assets/C201045.obj?uuid=7ff478ff37dd4a1da85b3b8e7be5240e",
        stepUrl: "https://modelcdn.tscircuit.com/easyeda_models/assets/C201045.step?uuid=7ff478ff37dd4a1da85b3b8e7be5240e",
        pcbRotationOffset: 0,
        modelOriginPosition: { x: 0, y: -0.0001269999999067295, z: 0 },
      }}
      {...props}
    />
  )
}