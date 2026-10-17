# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository nature

TMAS (Thermal Management Agnostic Structure) is a **schema repository**: JSON Schema 2020-12
files under `schemas/`, the reference `docs/schema.md`, worked `examples/`. It models
thermal-management parts: heatsinks, thermal interface materials, fans, and heatsink mounting
hardware (`heatsinkAccessory`). Cold plates, heat pipes and Peltier modules are deferred
families; batteries are out of scope (they are not cooling parts).

The only executable is `scripts/validate.py`. Run it after every change:

```bash
pip install jsonschema referencing
python3 scripts/validate.py
```

## Layout: one PEAS discriminator, families pinned INSIDE the object

- `schemas/thermalManagement.json` is the part: a closed `oneOf` whose branches pin
  `family` as a const (`heatsink` | `thermalInterfaceMaterial` | `fan` | `heatsinkAccessory`)
  and `$ref` that family's `manufacturerInfo`; `{}` is the seed. Sealed with top-level
  `unevaluatedProperties: false`.
- PEAS has ONE discriminator for the whole module, `thermalManagement`, pinned to
  `https://psma.com/tmas/thermalManagement.json`, and pins `inputs.designRequirements` to
  `https://psma.com/tmas/inputs/designRequirements.json`.
- **Adding a family needs no PEAS edit**: add `schemas/<family>.json`, the value to
  `utils.json#/$defs/family`, a `oneOf` branch in `thermalManagement.json`, a requirement
  sub-object + if/then in `inputs/designRequirements.json`, docs, an example (the gate demands
  one example per family).

## Rules

- **Module rule.** TMAS `$ref`s only TMAS and PEAS (`https://psma.com/peas/...`), never another
  module; `validate.py` enforces it. A type another module also needs belongs in PEAS (ask first).
- **Closed objects.** `additionalProperties: false` on plain objects; allOf compositions over
  PEAS bases are sealed once with `unevaluatedProperties: false`.
- **Units.** SI except fan speed (rpm), fan life (hours), noise (dBA). Never store CFM, inH2O,
  psi, C in^2/W or ft/min; convert (factors in `docs/schema.md`).
- **Condition-qualified numbers keep their condition** (a natural-convection resistance carries
  its rise or power; a conductivity its test method; a life its temperature and criterion).
- **Docs and examples change in the same edit as the schema**; `docs/schema.md` field tables
  must match the schema files.
- **Never change a schema without the user's explicit approval** (workspace rule).

## Data

TMAS has no `data/`. Orderable parts live in `TAS/data/thermal_management.ndjson`
(`{"thermalManagement": {...}}`), validated by `TAS/tests/test_data.py`.
