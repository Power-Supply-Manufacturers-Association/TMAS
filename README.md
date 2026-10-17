# TMAS — Thermal Management Agnostic Structure

JSON Schema (draft 2020-12) data model for thermal-management parts used in power
electronics: **heatsinks, thermal interface materials, fans, and heatsink mounting hardware**.
TMAS is a module of the OpenConverters / PSMA *Agnostic Structure* family and is rooted at
[PEAS](../PEAS): every TMAS document is also a valid PEAS document under the
`thermalManagement` discriminator. `$id` base: `https://psma.com/tmas/`. Licence: MIT.

## Layout

```
schemas/
  TMAS.json                       root document {inputs, thermalManagement, outputs}
  thermalManagement.json          the part: closed oneOf over the families, pinned `family` const, empty seed
  heatsink.json                   family
  thermalInterfaceMaterial.json   family
  fan.json                        family
  heatsinkAccessory.json          family (clips, hooks, push pins, base supports, kits, tools)
  utils.json                      family enum, manufacturerInfoBase, thermalBase, packageFit, hardness, flammabilityRating
  inputs.json                     designRequirements + operating points
  inputs/designRequirements.json  PEAS designRequirementsBase + family + per-family requirement sub-object
  outputs.json                    heatsinkTemperature / interface / fanOperatingPoint (PEAS outputBase)
docs/schema.md                    field-by-field reference
examples/*.json                   whole TMAS documents, real parts
examples/usage/                   how a design names TMAS parts from PEAS cooling conditions
scripts/validate.py               the validation gate
```

## A part

```json
{
    "inputs": {"designRequirements": {"name": "TO-220 board-level heatsink", "family": "heatsink"}},
    "thermalManagement": {
        "family": "heatsink",
        "manufacturerInfo": {
            "name": "Boyd",
            "reference": "577202B00000G",
            "datasheetInfo": {
                "part": {"partNumber": "577202B00000G", "mountingLevel": "boardLevel", "packageFit": ["TO-220"]},
                "thermal": {"naturalConvection": {"thermalResistance": 24.4, "temperatureRise": 75}}
            }
        }
    }
}
```

See `examples/01_heatsink_boyd_aavid_577202B00000G.json` for the full record with curves,
mechanical data and provenance.

## Using a part in a design

PEAS cooling conditions name the part by URI and keep the number the thermal model uses:

```json
"cooling": {
    "thermalResistance": 24.4,
    "part": "TAS/data/thermal_management.ndjson?partNumber=577202B00000G",
    "interfaceThermalResistance": 2.9,
    "interfacePart": "TAS/data/thermal_management.ndjson?partNumber=SP900S-0.009-00-43"
}
```

## Units

SI throughout, except fan speed (rpm), fan life (hours) and acoustic noise (dBA). See
`docs/schema.md`.

## Where the parts live

TMAS holds no catalogue. Orderable parts live in `TAS/data/thermal_management.ndjson`, one file
for every family (the family is inside each record), PEAS-wrapped as
`{"thermalManagement": {...}}`.

## Validate

```bash
pip install jsonschema referencing
python3 scripts/validate.py
```

The gate needs the sibling repos (PEAS, SAS, CIAS, ...) checked out next to this one in the
PSMA workspace layout; it fails, never skips, when it cannot run.
