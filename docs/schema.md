# TMAS Schema Reference

Field-by-field documentation for the Thermal Management Agnostic Structure: heatsinks,
thermal interface materials (TIMs), fans, and heatsink mounting hardware.

## Units

Everything is SI (m, kg, W, K/W, Pa, m^3/s, W/(m K), K m^2/W, V, A, Ohm m), temperatures in
degrees Celsius and temperature rises in K, with three documented exceptions:

| quantity | unit | why |
|---|---|---|
| fan `performance.speed` | rpm | no fan datasheet states rad/s |
| fan `reliability.lifeExpectancy` | hours | the PEAS `datasheetInfoLifetime` convention for lifetimes |
| fan `performance.acousticNoise` | dBA | the workspace-wide acoustic exception |

Conversions on the way in: airflow CFM x 4.719474e-4 = m^3/s; pressure inH2O x 249.0889 = Pa,
mmH2O x 9.80665 = Pa, psi x 6894.757 = Pa; TIM impedance C in^2/W x 6.4516e-4 = K m^2/W;
air velocity ft/min x 0.00508 = m/s.

## Structure

A TMAS document is `{inputs, thermalManagement, outputs}` plus the optional PEAS `schemaVersion` (`TMAS.json`). The part sits in
`thermalManagement` (`thermalManagement.json`), one object for every family, discriminated by a
pinned `family` const inside it:

| `family` | schema | what it is |
|---|---|---|
| `heatsink` | `heatsink.json` | passive fin body: extruded, stamped, bonded / folded / skived fin, pin fin, cast, machined, heat-pipe-assisted, vapour chamber; board, IC, power-module, pluggable-cage, LED and chassis level |
| `thermalInterfaceMaterial` | `thermalInterfaceMaterial.json` | insulator pads, gap pads, gap fillers, grease, phase change, adhesives and tapes, graphite sheets, metal foils |
| `fan` | `fan.json` | axial fans, centrifugal blowers, crossflow fans, piezo micro blowers |
| `heatsinkAccessory` | `heatsinkAccessory.json` | heatsink mounting hardware: clips, hooks, push pins, screws, base supports, mounting kits, installation tools |

`thermalManagement.json` is a closed `oneOf`:

- `{}` (no properties) is the pre-sourcing seed; the requirements live in
  `inputs.designRequirements`.
- `{family: X}` is a seed that already names the kind of part.
- `{family: X, manufacturerInfo: {...}}` is a sourced part; `manufacturerInfo` is the family's
  own (`<family>.json#/$defs/manufacturerInfo`), so a TIM's datasheet under `family: heatsink`
  is rejected.
- `distributorsInfo` / `substitutesInfo` require `manufacturerInfo`.

The whole object is sealed with top-level `unevaluatedProperties: false`. A new family is a new
file plus one enum value and one `oneOf` branch here; PEAS needs no edit, because PEAS has ONE
discriminator, `thermalManagement`, for the whole module.

Each family's `manufacturerInfo` = the PEAS `manufacturerInfo` fields (by JSON pointer, in
`utils.json#manufacturerInfoBase`) + `datasheetInfo` = `{part, <family blocks>, provenance}`.
Only `part` is required, so a partially sourced record validates; within `part` the heatsink
accessory requires `kind`. Provenance is the PEAS `provenance` array.

## Linking a design to a part

The PEAS cooling conditions (`utils.json#/$defs/heatsinkCooling`, `coldPlateCooling`,
`forcedConvectionCooling`) describe the cooling a component sees in a design. They name the TMAS
part that provides it by URI, in the PEAS `partUri` grammar
`'<catalogue>.ndjson?<key>=<value>'`:

- `heatsinkCooling.part` (a heatsink) and `heatsinkCooling.interfacePart` (the TIM under it);
- `coldPlateCooling.part` / `interfacePart` (TMAS has no cold-plate family yet);
- `forcedConvectionCooling.part` (the fan).

The numbers stay required and stay what the thermal model uses: `thermalResistance` is read off
the named heatsink's curve at the design condition, `interfaceThermalResistance` off the TIM's
package curve at the mounting pressure, `velocity` from the fan's P-Q curve against the system's
pressure drop. `examples/usage/tas-design-snippet-heatsink.json` shows a MOSFET SAS document and
the same component in a CIAS brick doing this.

## Family notes

**heatsink.** `thermal.naturalConvection` carries the headline resistance WITH its condition
(`temperatureRise` or `powerDissipation`, `orientation`): natural convection improves as the rise
grows, so a bare number cannot be compared. Curves (PEAS `curve`, fixed SI axes):
`temperatureRiseVsPower` (K vs W), `thermalResistanceVsAirVelocity` (K/W vs m/s; x is the
magnitude of PEAS `forcedConvectionCooling.velocity`), `pressureDropVsAirVelocity` (Pa vs m/s).
A power class printed in a part description (e.g. TE's "10 W / 15 W / 5 W" pluggable heatsinks)
is the module class, not a heatsink rating; it is not thermal data.

**thermalInterfaceMaterial.** `thermalConductivity` carries its test method (ASTM D5470,
ASTM E1461, ISO 22007-2). `thermalImpedanceVsPressure` is K m^2/W against Pa;
`packageThermalResistance[]` gives the case-to-sink resistance of a die-cut part per package,
against pressure. `breakdownVoltageType` (ac/dc) requires `breakdownVoltage`; `hardness` is
`{value, scale}` and the scale is required.

**fan.** `electrical.voltage` is `{minimum, nominal, maximum}` = operating range low / rated /
range high; `current` and `power` use `nominal` = typical and `maximum` = maximum. The P-Q
curve's ends should equal `maximumStaticPressure` and `maximumAirflow`. `pwmFrequency` requires
`pwmControl`; `lifeExpectancy` carries its temperature and criterion (L10 / L50 / MTTF / MTBF /
notStated).

**heatsinkAccessory.** Mounting hardware carries no thermal rating. Selection is by what it
fits: `part.packageFit` (package or pluggable form factor, e.g. `XFP`), `part.mountingLevel`
(same vocabulary as the heatsink), and `part.compatibleParts` (heatsinks named by `partUri`,
only those the source names). `toolAction` (pressIn / extraction / pressInAndExtraction) is
allowed only on `kind: installationTool`; `kitContents[]` (`{item, quantity, material}`) only on
`kind: mountingKit`. The family was designed from the rows that exist: Molex 46548-0001
(heatsink hook), 62100-6900 (press-in tool for it), 74736-0230 (XFP heatsink clip); TE 1367646-1
(stamped-and-formed heatsink clip), 3-1542002-5 (heatsink assembly clip), 145308-1 (heatsink base
support), 8-1542009-6 (heatsink kit: two screws, foam insulator).

## Requirements, operating points, outputs

- `inputs/designRequirements.json`: PEAS `designRequirementsBase` + `family` (required) + `role`
  (what the part cools) + a sub-object named after the family (`heatsink`,
  `thermalInterfaceMaterial`, `fan`, `heatsinkAccessory`). A sub-object for another family is
  rejected, and `allowedTechnologies` is narrowed per family to construction / form / fanType /
  accessory kind. Sealed with `unevaluatedProperties: false`.
- `inputs.json` operating point: `{name, conditions (PEAS operatingConditions: ambient + PEAS
  cooling), powerDissipation (W), mountingPressure (Pa), supplyVoltage (V), pwmDutyCycle (0..1)}`.
  A cooling part has no electrical ports, so the PEAS port templates do not apply.
- `outputs.json`: `heatsinkTemperature`, `interface`, `fanOperatingPoint`, each on PEAS
  `outputBase`; `outputs[i]` aligns with `inputs.operatingPoints[i]`.

## Field reference

Generated from the schema files on 2026-10-18; the schema files are authoritative. `PEAS x`
means `https://psma.com/peas/utils.json#/$defs/x`.

### `thermalManagement.json`


**(root)**

| field | req | type | meaning |
|---|---|---|---|
| `family` |  | `utils.json#family` |  |
| `distributorsInfo` |  | array of `PEAS distributorInfo` | Where to buy this part. |
| `substitutesInfo` |  | array of `PEAS substituteInfo` | Parts that can replace this one. |

### `heatsink.json`


**manufacturerInfo** (extends `utils.json#manufacturerInfoBase`)

| field | req | type | meaning |
|---|---|---|---|
| `datasheetInfo` | yes | `datasheetInfo` |  |

**datasheetInfo**

| field | req | type | meaning |
|---|---|---|---|
| `part` | yes | `part` |  |
| `thermal` |  | `thermal` |  |
| `mechanical` |  | `mechanical` |  |
| `provenance` |  | `PEAS provenance` |  |

**part** (extends `PEAS datasheetInfoPartBase`)

| field | req | type | meaning |
|---|---|---|---|
| `construction` |  | `construction` |  |
| `mountingLevel` |  | `mountingLevel` |  |
| `packageFit` |  | `utils.json#packageFit` |  |
| `devicesPerHeatsink` |  | integer | Number of packages the heatsink is designed to carry at once. |

**naturalConvectionRating**

| field | req | type | meaning |
|---|---|---|---|
| `thermalResistance` | yes | number | Sink-to-ambient (mounting surface to ambient) thermal resistance, in K/W. |
| `temperatureRise` |  | number | Mounting-surface temperature rise above ambient at which `thermalResistance` is stated, in K. |
| `powerDissipation` |  | number | Heat dissipated at which `thermalResistance` is stated, in W (when the datasheet gives a power rather than a rise). |
| `orientation` |  | string: `vertical`, `horizontal`, `any` | Fin orientation the rating applies to. |

**thermal** (extends `utils.json#thermalBase`)

| field | req | type | meaning |
|---|---|---|---|
| `naturalConvection` |  | `naturalConvectionRating` |  |
| `temperatureRiseVsPower` |  | `PEAS curve` | Natural convection: mounting-surface temperature rise above ambient (y, K) against heat dissipated (x, W). |
| `thermalResistanceVsAirVelocity` |  | `PEAS curve` | Forced convection: sink-to-ambient thermal resistance (y, K/W) against approach air velocity (x, m/s). The x axis is the magnitude of PEAS forcedConvectionCooling.velocity, so a design reads its thermalResistance straight off this curve. |
| `pressureDropVsAirVelocity` |  | `PEAS curve` | Forced convection: air-side pressure drop across the fins (y, Pa) against approach air velocity (x, m/s). Matched against a fan's pressureVsAirflow to find the operating point. |

**mechanical** (extends `PEAS datasheetInfoMechanical`)

| field | req | type | meaning |
|---|---|---|---|
| `material` |  | string: `aluminium`, `aluminium1050`, `aluminium3003`, `aluminium5052`, `aluminium6061`, `aluminium6063`, `aluminiumDieCast`, `copper`, `copperAluminium`, `steel` | Body material. Use the plain metal when the datasheet does not name the alloy. |
| `materialThickness` |  | number | Sheet or base thickness of the body, in m. |
| `finish` |  | string: `unfinished`, `blackAnodized`, `clearAnodized`, `colourAnodized`, `chromateConversion`, `nickelPlated`, `tinPlated`, `powderCoated`, `painted` | Surface finish. |
| `finCount` |  | integer | Number of fins or pins. |
| `attachment` |  | `attachment` |  |
| `solderTabCount` |  | integer | Number of solderable board-mounting tabs or pins (0 when the part has none). |
| `mountingHoleDiameter` |  | number | Diameter of the device mounting hole, in m. |

**construction**
: `extruded`, `stamped`, `bondedFin`, `foldedFin`, `skivedFin`, `pinFin`, `castOrForged`, `machined`, `heatPipeAssisted`, `vaporChamber`

**mountingLevel**
: `boardLevel`, `icOrBga`, `powerModule`, `pluggableModule`, `led`, `chassis`

### `thermalInterfaceMaterial.json`


**manufacturerInfo** (extends `utils.json#manufacturerInfoBase`)

| field | req | type | meaning |
|---|---|---|---|
| `datasheetInfo` | yes | `datasheetInfo` |  |

**datasheetInfo**

| field | req | type | meaning |
|---|---|---|---|
| `part` | yes | `part` |  |
| `thermal` |  | `thermal` |  |
| `electrical` |  | `electrical` |  |
| `mechanical` |  | `mechanical` |  |
| `provenance` |  | `PEAS provenance` |  |

**part** (extends `PEAS datasheetInfoPartBase`)

| field | req | type | meaning |
|---|---|---|---|
| `form` |  | `form` |  |
| `technology` |  | string: `silicone`, `nonSilicone`, `acrylic`, `epoxy`, `polyimide`, `graphite`, `metal`, `ceramic` | Base material system. |
| `carrier` |  | string: `none`, `fiberglass`, `polyimide`, `polyester`, `aluminiumFoil` | Reinforcing carrier inside the layer. |
| `configuration` |  | string: `sheet`, `roll`, `dieCut`, `syringe`, `cartridge`, `jar`, `tube` | How this orderable part is supplied. |
| `packageFit` |  | `utils.json#packageFit` | For a die-cut part: the package outline it is cut to. |
| `adhesive` |  | string: `none`, `oneSide`, `bothSides` | Pressure-sensitive adhesive coating. |
| `electricallyInsulating` |  | boolean | True when the manufacturer states the material is electrically insulating. |

**packageThermalResistance**

| field | req | type | meaning |
|---|---|---|---|
| `package` | yes | string | Package the figure is measured on, as the datasheet names it (e.g. 'TO-220'). |
| `thermalResistanceVsPressure` | yes | `PEAS curve` | Thermal resistance (y, K/W) against mounting pressure (x, Pa). |

**thermal** (extends `utils.json#thermalBase`)

| field | req | type | meaning |
|---|---|---|---|
| `thermalConductivity` |  | number | Bulk thermal conductivity, in W/(m K). |
| `thermalConductivityTestMethod` |  | string: `astmD5470`, `astmE1461`, `iso22007-2` | Standard the conductivity is measured to: ASTM D5470 (steady-state, the usual TIM method), ASTM E1461 (laser flash) or ISO 22007-2 (transient plane source / hot disk). |
| `thermalImpedanceVsPressure` |  | `PEAS curve` | Area-normalised thermal impedance including interfacial resistance (y, K m^2/W) against mounting pressure (x, Pa). Datasheets print degC in^2/W at psi: multiply by 6.4516e-4 and 6894.757 respectively. |
| `packageThermalResistance` |  | array of `packageThermalResistance` | Per-package case-to-sink thermal resistance curves, one entry per package the datasheet reports. |
| `phaseChangeTemperature` |  | number | Temperature at which a phase-change material softens and flows, in degrees Celsius. |

**electrical**

| field | req | type | meaning |
|---|---|---|---|
| `breakdownVoltage` |  | number | Dielectric breakdown voltage through the stated thickness, in V (AC RMS unless `breakdownVoltageType` says DC). |
| `breakdownVoltageType` |  | string: `ac`, `dc` |  |
| `dielectricConstant` |  | number | Relative permittivity, dimensionless. |
| `dielectricConstantFrequency` |  | number | Frequency at which `dielectricConstant` is stated, in Hz. |
| `volumeResistivity` |  | number | Volume resistivity, in ohm m. |

**mechanical** (extends `PEAS datasheetInfoMechanical`)

| field | req | type | meaning |
|---|---|---|---|
| `thickness` |  | `PEAS dimensionWithTolerance` | Layer thickness, in m. For a paste or liquid, the minimum bond-line thickness the datasheet states. |
| `hardness` |  | `utils.json#hardness` |  |
| `density` |  | number | Density, in kg/m^3. |
| `tensileStrength` |  | number | Tensile strength, in Pa. |
| `flammabilityRating` |  | `utils.json#flammabilityRating` |  |
| `colour` |  | string | Colour as the datasheet names it. |

**form**
: `insulatorPad`, `gapPad`, `liquidGapFiller`, `grease`, `phaseChange`, `adhesive`, `adhesiveTape`, `graphiteSheet`, `metalFoil`

### `fan.json`


**manufacturerInfo** (extends `utils.json#manufacturerInfoBase`)

| field | req | type | meaning |
|---|---|---|---|
| `datasheetInfo` | yes | `datasheetInfo` |  |

**datasheetInfo**

| field | req | type | meaning |
|---|---|---|---|
| `part` | yes | `part` |  |
| `electrical` |  | `electrical` |  |
| `performance` |  | `performance` |  |
| `signals` |  | `signals` |  |
| `reliability` |  | `reliability` |  |
| `thermal` |  | `thermal` |  |
| `mechanical` |  | `mechanical` |  |
| `provenance` |  | `PEAS provenance` |  |

**fanType**
: `axial`, `centrifugalBlower`, `crossflow`, `piezoBlower`

**part** (extends `PEAS datasheetInfoPartBase`)

| field | req | type | meaning |
|---|---|---|---|
| `fanType` |  | `fanType` |  |
| `bearing` |  | string: `sleeve`, `ball`, `dualBall`, `fluidDynamic`, `hydraulic`, `magneticLevitation`, `none` | Bearing system. 'ball' when the datasheet says only ball bearing; 'dualBall' only when it states two ball bearings. |
| `motor` |  | string: `brushlessDc`, `acShadedPole`, `ec`, `piezoelectric` | Motor type: brushless DC (with its pole count in `motorPoles`), AC shaded-pole, or EC (electronically commutated, AC mains-fed). |
| `motorPoles` |  | integer | Number of motor poles, dimensionless. |
| `rotation` |  | string: `clockwise`, `counterClockwise` | Impeller rotation viewed from the front (inlet side) of the fan blade. |

**electrical**

| field | req | type | meaning |
|---|---|---|---|
| `supplyType` |  | string: `dc`, `ac` |  |
| `voltage` |  | `PEAS dimensionWithTolerance` | Supply voltage, in V (RMS for AC). |
| `supplyFrequency` |  | number | AC supply frequency, in Hz. |
| `startingVoltage` |  | number | Lowest supply voltage at which the fan starts from rest, in V. |
| `current` |  | `PEAS dimensionWithTolerance` | Input current at rated voltage, in A. |
| `power` |  | `PEAS dimensionWithTolerance` | Input power at rated voltage, in W. |
| `insulationResistance` |  | number | Insulation resistance between frame and supply terminal, in ohm (minimum unless stated). |
| `dielectricWithstandVoltage` |  | number | Test voltage the frame-to-terminal insulation withstands, in V (RMS when AC). Test duration and leakage limit go in provenance verificationMethod. |

**performance**

| field | req | type | meaning |
|---|---|---|---|
| `speed` |  | `PEAS dimensionWithTolerance` | Rotational speed at rated voltage, in rpm. |
| `maximumAirflow` |  | number | Free-air airflow (at zero static pressure), in m^3/s. |
| `maximumStaticPressure` |  | number | Static pressure at zero airflow (shut-off), in Pa. |
| `pressureVsAirflow` |  | `PEAS curve` | P-Q curve: static pressure (y, Pa) against airflow (x, m^3/s) at rated voltage. Its endpoints should match maximumStaticPressure and maximumAirflow. |
| `acousticNoise` |  | `PEAS dimensionWithTolerance` | Sound pressure level, in dBA (nominal = typical, maximum = maximum). |
| `acousticNoiseDistance` |  | number | Microphone distance at which `acousticNoise` is stated, in m. |

**signals**

| field | req | type | meaning |
|---|---|---|---|
| `tachometer` |  | boolean | True when a speed (tach / frequency-generator) output is provided. |
| `pulsesPerRevolution` |  | integer | Tachometer pulses per revolution, dimensionless. |
| `pwmControl` |  | boolean | True when a PWM speed-control input is provided. |
| `pwmFrequency` |  | `PEAS dimensionWithTolerance` | Recommended PWM control frequency, in Hz. |
| `lockedRotorAlarm` |  | boolean | True when a locked-rotor / alarm output is provided. |
| `lockedRotorProtection` |  | string: `none`, `autoRestart`, `latch` | What the drive does when the rotor locks. |
| `reversePolarityProtection` |  | boolean |  |

**reliability**

| field | req | type | meaning |
|---|---|---|---|
| `lifeExpectancy` |  | number | Rated life, in hours. |
| `lifeTemperature` |  | number | Ambient temperature at which `lifeExpectancy` is stated, in degrees Celsius. |
| `lifeCriterion` |  | string: `L10`, `L50`, `MTTF`, `MTBF`, `notStated` | Survival definition of `lifeExpectancy`: L10 (90 % survive), L50 / MTTF (50 %), MTBF, or notStated when the datasheet gives a life figure without one. |

**mechanical** (extends `PEAS datasheetInfoMechanical`)

| field | req | type | meaning |
|---|---|---|---|
| `frameMaterial` |  | string | Frame / housing material as the datasheet names it (e.g. 'PBT', 'PBT + 30% glass', 'aluminium die-cast'). |
| `flammabilityRating` |  | `utils.json#flammabilityRating` |  |
| `connection` |  | string: `leadWires`, `connector`, `terminals`, `pcbPins` | How the fan is wired. |
| `leadWireGauge` |  | integer | Lead wire size, in AWG (dimensionless gauge number). |

### `heatsinkAccessory.json`


**manufacturerInfo** (extends `utils.json#manufacturerInfoBase`)

| field | req | type | meaning |
|---|---|---|---|
| `datasheetInfo` | yes | `datasheetInfo` |  |

**datasheetInfo**

| field | req | type | meaning |
|---|---|---|---|
| `part` | yes | `part` |  |
| `thermal` |  | `thermal` |  |
| `mechanical` |  | `mechanical` |  |
| `provenance` |  | `PEAS provenance` |  |

**part** (extends `PEAS datasheetInfoPartBase`)

| field | req | type | meaning |
|---|---|---|---|
| `kind` | yes | `kind` |  |
| `construction` |  | `construction` |  |
| `mountingLevel` |  | `heatsink.json#mountingLevel` | What the heatsink this accessory serves sits on (same vocabulary as heatsink part.mountingLevel), e.g. pluggableModule for an XFP cage heatsink clip. |
| `packageFit` |  | `utils.json#packageFit` | Package, case or pluggable form-factor codes the accessory is made for, as the source names them (e.g. 'XFP', 'TO-220'). |
| `compatibleParts` |  | array of `PEAS partUri` | The heatsinks (or, for a tool, the accessories) this part is made to fit, each named by URI in the PEAS partUri grammar '<catalogue>.ndjson?<key>=<value>' (e.g. 'TAS/data/thermal_management.ndjson?partNumber=1542706-3'). Only parts the source names belong here. |
| `toolAction` |  | string: `pressIn`, `extraction`, `pressInAndExtraction` | What an installation tool does. Only an installationTool has one. |
| `kitContents` |  | array of `kitItem` | What a mounting kit contains, item by item, as the source lists it. Only a mountingKit has contents. |

**kind**
: `clip`, `hook`, `pushPin`, `screwOrBolt`, `baseSupport`, `mountingKit`, `installationTool`

**construction**
: `stampedAndFormed`, `wireFormed`, `moulded`, `machined`

**kitItem**

| field | req | type | meaning |
|---|---|---|---|
| `item` | yes | string: `screw`, `nut`, `washer`, `clip`, `pushPin`, `spring`, `standoff`, `insulator`, `thermalPad`, `bracket` | What the item is. |
| `quantity` |  | integer | How many of this item the kit holds, when the source states it. |
| `material` |  | string | The item's material as the source names it (e.g. 'foam' for a foam insulator), free text because kit listings use trade names. |

**mechanical** (extends `PEAS datasheetInfoMechanical`)

| field | req | type | meaning |
|---|---|---|---|
| `material` |  | string: `steel`, `springSteel`, `stainlessSteel`, `berylliumCopper`, `phosphorBronze`, `aluminium`, `brass`, `plastic` | Body material. Use the plain class when the source does not name the alloy or grade. |
| `finish` |  | string: `unfinished`, `tinPlated`, `nickelPlated`, `zincPlated`, `blackOxide`, `passivated`, `painted` | Surface finish. |

### `utils.json`


**family**
: `heatsink`, `thermalInterfaceMaterial`, `fan`, `heatsinkAccessory`

**manufacturerInfoBase**

| field | req | type | meaning |
|---|---|---|---|
| `name` | yes | `PEAS manufacturerInfo/properties/name` |  |
| `reference` |  | `PEAS manufacturerInfo/properties/reference` |  |
| `status` |  | `PEAS manufacturerInfo/properties/status` |  |
| `description` |  | `PEAS manufacturerInfo/properties/description` |  |
| `orderCode` |  | `PEAS manufacturerInfo/properties/orderCode` |  |
| `datasheetUrl` |  | `PEAS manufacturerInfo/properties/datasheetUrl` |  |
| `family` |  | `PEAS manufacturerInfo/properties/family` |  |
| `series` |  | `PEAS manufacturerInfo/properties/series` |  |

**thermalBase** (extends `PEAS datasheetInfoThermal`)

| field | req | type | meaning |
|---|---|---|---|
| `storageTemperature` |  | `PEAS dimensionWithTolerance` | Non-operating storage temperature range, in degrees Celsius. |

**hardness**

| field | req | type | meaning |
|---|---|---|---|
| `value` | yes | number | Hardness reading on `scale`, dimensionless. |
| `scale` | yes | string: `shoreA`, `shoreOO`, `shoreD`, `askerC` | Durometer scale: ASTM D2240 Shore A / Shore OO / Shore D, or Asker C (JIS K 7312 / SRIS 0101, common for soft gap pads). |

**flammabilityRating**
: `HB`, `V-2`, `V-1`, `V-0`, `5VB`, `5VA`, `VTM-2`, `VTM-1`, `VTM-0`, `HBF`, `HF-2`, `HF-1`

### `inputs.json`


**(root)**

| field | req | type | meaning |
|---|---|---|---|
| `operatingPoints` |  | array of `operatingPoint` | Operating points the part must satisfy. |
| `designRequirements` | yes | `inputs/designRequirements.json` | Data describing the design requirements. |

**operatingPoint**

| field | req | type | meaning |
|---|---|---|---|
| `name` |  | string | Label of this operating point. |
| `conditions` | yes | `PEAS inputs/operatingConditions.json` | Ambient temperature, humidity and cooling (natural / forced convection / heatsink / cold plate). |
| `powerDissipation` |  | number | Heat the part must move at this point (heatsink, interface material), in W. |
| `mountingPressure` |  | number | Clamping pressure across an interface material, in Pa. |
| `supplyVoltage` |  | number | Fan supply voltage at this point, in V. |
| `pwmDutyCycle` |  | number | Fan PWM speed-control duty cycle, as a fraction (0..1). |

### `inputs/designRequirements.json`


**(root)** (extends `PEAS designRequirementsBase`)

| field | req | type | meaning |
|---|---|---|---|
| `family` | yes | `.utils.json#family` | The kind of thermal-management part required. Aligns with thermalManagement.family. |
| `role` |  | string: `discreteSemiconductor`, `powerModule`, `magnetic`, `integratedCircuit`, `pluggableModule`, `enclosure`, `board` | What the part cools. |
| `heatsink` |  | `heatsinkRequirements` |  |
| `thermalInterfaceMaterial` |  | `thermalInterfaceMaterialRequirements` |  |
| `fan` |  | `fanRequirements` |  |
| `heatsinkAccessory` |  | `heatsinkAccessoryRequirements` |  |

**heatsinkRequirements**

| field | req | type | meaning |
|---|---|---|---|
| `maximumThermalResistance` |  | number | Largest acceptable sink-to-ambient thermal resistance at the design air velocity, in K/W. |
| `airVelocity` |  | number | Approach air velocity the resistance requirement applies at, in m/s (0 = natural convection). |
| `packageFit` |  | `.utils.json#packageFit` | Package(s) the heatsink must accept. |
| `mountingLevel` |  | `.heatsink.json#mountingLevel` |  |
| `allowedAttachments` |  | `.heatsink.json#attachment` | Acceptable attachment methods. If absent, all are allowed. |

**thermalInterfaceMaterialRequirements**

| field | req | type | meaning |
|---|---|---|---|
| `maximumThermalImpedance` |  | number | Largest acceptable area-normalised thermal impedance at `mountingPressure`, in K m^2/W. |
| `mountingPressure` |  | number | Clamping pressure available, in Pa. |
| `electricallyInsulating` |  | boolean | True when the interface must insulate the device tab from the heatsink. |
| `minimumBreakdownVoltage` |  | number | Smallest acceptable dielectric breakdown voltage, in V (AC RMS). |
| `maximumThickness` |  | number | Largest acceptable layer thickness, in m. |
| `packageFit` |  | `.utils.json#packageFit` | Package outline a die-cut part must match. |

**fanRequirements**

| field | req | type | meaning |
|---|---|---|---|
| `supplyVoltage` |  | `PEAS dimensionWithTolerance` | Supply available to the fan, in V. |
| `minimumAirflow` |  | number | Airflow the fan must deliver at `systemPressureDrop`, in m^3/s. |
| `systemPressureDrop` |  | number | Static pressure the system presents at `minimumAirflow`, in Pa. |
| `maximumAcousticNoise` |  | number | Loudest acceptable sound pressure level, in dBA. |
| `minimumLifeExpectancy` |  | number | Shortest acceptable rated life, in hours. |
| `tachometerRequired` |  | boolean |  |
| `pwmControlRequired` |  | boolean |  |
| `maximumFrameSize` |  | number | Largest acceptable frame face edge, in m. |

**heatsinkAccessoryRequirements**

| field | req | type | meaning |
|---|---|---|---|
| `kind` |  | `.heatsinkAccessory.json#kind` | The kind of mounting hardware required. |
| `packageFit` |  | `.utils.json#packageFit` | Package(s) or pluggable form factor(s) the hardware must fit. |
| `mountingLevel` |  | `.heatsink.json#mountingLevel` |  |
| `compatibleWith` |  | array of `PEAS partUri` | The heatsink(s) the hardware must fit, by URI in the PEAS partUri grammar. |

### `outputs.json`


**(root)**

| field | req | type | meaning |
|---|---|---|---|
| `heatsinkTemperature` |  | `heatsinkTemperatureOutput` | Heatsink mounting-surface temperature under the operating point's heat load and cooling. |
| `interface` |  | `interfaceOutput` | Temperature drop across a thermal interface material at the operating point's pressure and heat load. |
| `fanOperatingPoint` |  | `fanOperatingPointOutput` | Where the fan's pressure-airflow curve meets the system's pressure drop. |

**heatsinkTemperatureOutput** (extends `https://psma.com/peas/outputs/outputBase.json`)

| field | req | type | meaning |
|---|---|---|---|
| `mountingSurfaceTemperature` | yes | number | Mounting-surface temperature, in degrees Celsius. |
| `temperatureRise` |  | number | Mounting-surface rise above ambient, in K. |
| `thermalResistance` |  | number | Sink-to-ambient thermal resistance used, in K/W. |
| `airVelocity` |  | number | Approach air velocity used, in m/s (0 = natural convection). |

**interfaceOutput** (extends `https://psma.com/peas/outputs/outputBase.json`)

| field | req | type | meaning |
|---|---|---|---|
| `thermalResistance` | yes | number | Case-to-sink resistance through the interface, in K/W. |
| `temperatureDrop` |  | number | Temperature difference across the interface, in K. |
| `bondLineThickness` |  | number | Compressed layer thickness used, in m. |

**fanOperatingPointOutput** (extends `https://psma.com/peas/outputs/outputBase.json`)

| field | req | type | meaning |
|---|---|---|---|
| `airflow` | yes | number | Airflow delivered, in m^3/s. |
| `staticPressure` | yes | number | Static pressure at the operating point, in Pa. |
| `speed` |  | number | Rotational speed, in rpm. |
| `inputPower` |  | number | Electrical input power, in W. |
| `acousticNoise` |  | number | Sound pressure level, in dBA. |
