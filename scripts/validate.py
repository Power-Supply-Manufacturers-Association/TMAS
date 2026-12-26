#!/usr/bin/env python3
"""Validate TMAS schemas + examples against the PSMA cross-repo registry.

Gates (a gate that cannot run is a FAILURE, never a skip):
  1. every TMAS schema meta-validates (Draft 2020-12) AND every $ref it contains resolves
     against the cross-repo registry (catches dangling refs);
  2. module rule: TMAS schemas $ref only TMAS and PEAS, never another module;
  3. each examples/*.json validates against TMAS.json, and together they cover every family
     of the TMAS family enum (a deleted example cannot turn this gate into "no cases");
  4. PEAS citizenship: each example, as {inputs, thermalManagement}, is a valid PEAS document
     (PEAS carries the `thermalManagement` branch and pins inputs.designRequirements to TMAS);
  5. usage: examples/usage/tas-design-snippet-heatsink.json -- a MOSFET SAS document whose PEAS
     heatsinkCooling names a TMAS heatsink and interface pad by URI (`part` / `interfacePart`)
     validates against SAS.json, and the same component inside a CIAS brick validates against
     CIAS.json.

    pip install jsonschema referencing
    python3 scripts/validate.py
"""
import glob
import json
import os
import sys

from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.exceptions import Unresolvable

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PSMA = os.path.dirname(HERE)
REPOS = ("PEAS", "MAS", "CAS", "SAS", "RAS", "CONAS", "CTAS", "AAS", "TDAS", "EMAS", "TMAS", "FAS", "RFAS", "TAS", "CIAS", "COAS")
TMAS_ID = "https://psma.com/tmas/TMAS.json"
PEAS_ID = "https://psma.com/peas/peas.json"


def load_all():
    resources, seen = [], {}
    for repo in REPOS:
        pat = os.path.join(PSMA, repo, "schemas", "**", "*.json")
        for f in glob.glob(pat, recursive=True):
            with open(f) as fh:
                doc = json.load(fh)
            if "$id" in doc:
                if doc["$id"] in seen:
                    raise SystemExit(f"duplicate $id {doc['$id']}: {seen[doc['$id']]} and {f}")
                seen[doc["$id"]] = f
                resources.append((doc["$id"], Resource.from_contents(doc)))
    return Registry().with_resources(resources)


def iter_refs(node):
    """Yield every $ref string anywhere in a schema document (enum/const values skipped)."""
    if isinstance(node, dict):
        for k, v in node.items():
            if k == "$ref" and isinstance(v, str):
                yield v
            elif k not in ("enum", "const", "examples", "default"):
                yield from iter_refs(v)
    elif isinstance(node, list):
        for item in node:
            yield from iter_refs(item)


def report(label, validator, inst):
    errs = sorted(validator.iter_errors(inst), key=lambda e: list(e.path))
    if errs:
        print(f"\nFAIL {label}:")
        for e in errs[:20]:
            print("   ", list(e.path), "->", e.message[:300])
    else:
        print(f"  OK: {label}")
    return len(errs)


# (family schema, the part keys that family requires beyond partNumber)
FAMILY_SCHEMAS = (
    ("https://psma.com/tmas/heatsink.json", {}),
    ("https://psma.com/tmas/thermalInterfaceMaterial.json", {}),
    ("https://psma.com/tmas/fan.json", {}),
    ("https://psma.com/tmas/heatsinkAccessory.json", {"kind": "clip"}),
)


def check_shared_bases(registry):
    """The PEAS bases every family composes: their keys are accepted, unknown and forbidden keys are not."""
    errors = 0
    for schema_id, disc in FAMILY_SCHEMAS:
        v = Draft202012Validator({"$ref": schema_id + "#/$defs/manufacturerInfo"}, registry=registry)
        part = {"partNumber": "X1", **disc}

        def doc(mi=None, **blocks):
            return {"name": "Maker", **(mi or {}), "datasheetInfo": {"part": part, **blocks}}

        name = schema_id.rsplit("/", 1)[1]
        rng = {"minimum": -40, "maximum": 85}
        good = [
            ("bare part", doc()),
            ("manufacturerInfo keys", doc({"reference": "X1", "family": "F", "series": "S", "status": "production"})),
            ("storage temperature", doc(thermal={"operatingTemperature": rng, "storageTemperature": rng})),
            ("AEC qualification", {"name": "Maker", "datasheetInfo": {
                "part": {**part, "aecQualification": {"standard": "Q200", "grade": 1}}}}),
        ]
        bad = [
            ("unknown manufacturerInfo key", doc({"notAKey": 1})),
            ("manufacturerInfo.provenance", doc({"provenance": [{"source": "datasheet"}]})),
            ("manufacturerInfo.spiceModel", doc({"spiceModel": {}})),
            ("unknown part key", {"name": "Maker", "datasheetInfo": {"part": {**part, "notAKey": 1}}}),
            ("AEC without its standard", {"name": "Maker", "datasheetInfo": {
                "part": {**part, "aecQualification": {"grade": 1}}}}),
            ("unknown thermal key", doc(thermal={"notAKey": 1})),
            ("unknown mechanical key", doc(mechanical={"notAKey": 1})),
        ]
        for label, inst in good:
            errors += report(f"{name}: {label}", v, inst)
        for label, inst in bad:
            if v.is_valid(inst):
                errors += 1
                print(f"\nFAIL {name}: {label}: accepted, must be rejected")
            else:
                print(f"  OK (rejected): {name}: {label}")
    return errors


def main():
    registry = load_all()
    errors = 0

    # 1 + 2. meta-validate, resolve every $ref, module rule
    schemas = sorted(glob.glob(os.path.join(HERE, "schemas", "**", "*.json"), recursive=True))
    if not schemas:
        print("FAIL: no TMAS schemas found")
        sys.exit(1)
    for f in schemas:
        with open(f) as fh:
            doc = json.load(fh)
        rel = os.path.relpath(f, HERE)
        try:
            Draft202012Validator.check_schema(doc)
        except Exception as exc:  # noqa: BLE001 - reported as a failure
            errors += 1
            print(f"\nMETA-SCHEMA FAIL {rel}: {exc}")
            continue
        resolver = registry.resolver(base_uri=doc.get("$id", ""))
        bad = []
        for ref in sorted(set(iter_refs(doc))):
            try:
                resolver.lookup(ref)
            except Unresolvable as exc:
                bad.append((ref, str(exc)))
            if ref.startswith("https://psma.com/") and ref.split("/")[3] not in ("tmas", "peas"):
                bad.append((ref, "module rule: TMAS may $ref only TMAS and PEAS"))
        if bad:
            errors += len(bad)
            print(f"\nBAD $ref in {rel}:")
            for ref, msg in bad:
                print(f"    {ref}  ({msg[:200]})")
        else:
            print(f"  schema OK: {rel}")

    # 3. examples against TMAS.json + family coverage
    tmas = Draft202012Validator(registry.get_or_retrieve(TMAS_ID).value.contents, registry=registry)
    families = set(registry.get_or_retrieve("https://psma.com/tmas/utils.json").value.contents
                   ["$defs"]["family"]["enum"])
    examples = sorted(glob.glob(os.path.join(HERE, "examples", "*.json")))
    covered = set()
    for f in examples:
        with open(f) as fh:
            inst = json.load(fh)
        errors += report(f"example {os.path.basename(f)}", tmas, inst)
        fam = inst.get("thermalManagement", {}).get("family")
        if fam:
            covered.add(fam)
    if families - covered:
        errors += 1
        print(f"\nFAIL: no example for famil(ies) {sorted(families - covered)}")

    # 4. PEAS citizenship
    try:
        peas = Draft202012Validator(registry.get_or_retrieve(PEAS_ID).value.contents, registry=registry)
    except Exception as exc:  # noqa: BLE001 - the gate cannot run: failure
        errors += 1
        print(f"\nFAIL: citizenship gate cannot run (PEAS not resolvable): {exc}")
    else:
        for f in examples:
            with open(f) as fh:
                inst = json.load(fh)
            wrapped = {"inputs": inst["inputs"], "thermalManagement": inst["thermalManagement"]}
            errors += report(f"citizenship (valid PEAS under 'thermalManagement') {os.path.basename(f)}",
                             peas, wrapped)

    # 5. usage: a cooling condition naming TMAS parts by URI
    usage = os.path.join(HERE, "examples", "usage", "tas-design-snippet-heatsink.json")
    try:
        with open(usage) as fh:
            snip = json.load(fh)
        sas = Draft202012Validator(registry.get_or_retrieve("https://psma.com/sas/SAS.json").value.contents,
                                   registry=registry)
        cias = Draft202012Validator(registry.get_or_retrieve("https://psma.com/cias/CIAS.json").value.contents,
                                    registry=registry)
    except Exception as exc:  # noqa: BLE001 - the gate cannot run: failure
        errors += 1
        print(f"\nFAIL: usage gate cannot run: {exc}")
    else:
        errors += report("usage: SAS document whose heatsinkCooling names TMAS parts", sas, snip["sasDocument"])
        errors += report("usage: the same component in a CIAS brick", cias, snip["ciasBrick"])

    # shared PEAS bases
    errors += check_shared_bases(registry)

    print("\n" + ("PASS" if errors == 0 else f"FAIL ({errors} errors)"))
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
