# Scavenger 01 — Record schema

**Status:** pre-PRD input, 15 Dec 2026. Read with documents 02 to 06.
**Scavenger** is the Junkyard library and engine that turns everyday objects into robot parts. This document defines what a record contains. It follows the conventions of the existing Junkyard part records (`specs` with a source on each value, `null` for unknown, typed ports with a frame).

## 1. Entities

| Entity | What it is | File |
|---|---|---|
| **Object** | One everyday product, standard part or generic class | `objects/<family>/<slug>/object.yaml` |
| **Component** | A separable piece of an object (wheel, basket, upright) | inside `object.yaml` |
| **Port** | A place where something can attach, with a coordinate frame | inside `object.yaml` |
| **Role claim** | "This component can serve as robot role X", with the checks behind it | inside `object.yaml`, filled by the build |
| **Transformation** | A recorded reuse: object, role, joints, adapters, outcome | `transformations/<id>.yaml` |
| **Wanted** | A role or query nobody could fill | `wanted/<id>.yaml` |

Object `kind`:
- `sku`: one specific product (IKEA RÅSKOG).
- `standard_part`: defined by a standard, many brands (608 bearing, inline wheel).
- `class`: a generic category whose instances vary (bicycle helmet). Geometry values are ranges; the user supplies the instance.

IDs: `obj.<family>.<slug>`, stable forever, renames add aliases. Components: `obj.<family>.<slug>#<component>`.

## 2. The value object

Every measurable value uses the same shape. Unknown is `null`, never `0` or `""`.

```yaml
mass_g:
  value: null            # number, or [min, max] for kind: class
  unit: g
  basis: null            # manufacturer | standard | computed | precedent | inferred
  source: null           # { url, title, kind, retrieved, location } ; required unless basis is computed
  tolerance: null        # optional, same unit
  note: null
```

`basis` meanings:

| Basis | Meaning |
|---|---|
| `manufacturer` | Stated by the maker (product page, manual, datasheet, structured data) |
| `standard` | Fixed by a published or de facto standard |
| `computed` | Derived by the build from other values in the record (volume, mass check) |
| `precedent` | Taken from a documented build by someone else |
| `inferred` | Estimated by a model or from a category prior |

## 3. `object.yaml` fields

**Identity:** `id`, `schema_version`, `kind`, `name`, `aliases[]`, `brand`, `sku`, `gtin`, `revision` (with `revision_cues[]`: visible signs that tell revisions apart), `regions[]`, `passport_id` (empty for now), `availability` (`current | discontinued | unknown`, with date checked), `price_band`, `updated_at`, `review_status` (`draft | reviewed`).

**Geometry:** `archetype` (id from `vocab/archetypes.yaml`), `archetype_params{}` (each a value object), `envelope_mm`, `mesh_ref` (optional, shells only, with the scale reference used).

**Physical:** `mass_g`, `materials[]` (per component, from `vocab/materials.yaml`), `ratings{}` (published load, speed, temperature, impact standard; each a value object with the condition it applies to).

**Components:** `id`, `name`, `separable` (`yes | with_tools | destructive | no`), `count`, `mass_g`, `material`, `archetype` and params if it has its own geometry.

**Ports:** as in the brick manifest (`name`, `type`, `gender`, `params`, `frame`), plus `component`, `basis` and `access` (`open | after_disassembly`). Types are defined in document 03.

**Modifiable zones:** per component: `operation` (`drill | cut | clamp | glue | tap`), `region` (frame and extent), `allowed` (`yes | no | unknown`), `basis`, `note`.

**Hazards:** ids from `vocab/hazards.yaml` (`battery_lithium`, `mains_voltage`, `pressurised`, `sharp_edge_after_cut`, `stored_spring_energy`, `unknown_plastic_fumes`). Rules in document 04.

**Roles:** filled by the build from document 02. Each claim: `role`, `component`, `status` (`pass | fail | not_evaluated`), `checks[]` (predicate, status, inputs used, missing inputs), `allowed_use` (from the gating policy), `needs_adapter` (port pair), `unknowns[]`.

**Relations:** `realizes[]` (mechanism ids from the Junkyard library), `same_as` (a Junkyard part id when the object already exists there, such as the 608 bearing), `precedents[]` (transformation ids), `alternatives[]`.

**Computed by the build, never authored:** `cross_checks` (mass against volume and material; envelope against archetype), `confidence_summary` (count of values per basis), `catalog_hash`.

## 4. `transformations/<id>.yaml`

`id`, `object`, `component`, `role`, `built_by` (`project | community | literature`), `summary` (own words), `joints[]` (port pairs and method), `added_parts[]`, `operations[]`, `outcome` (`reported_working | reported_failed | unknown`), `evidence` (`photo | video | paper | repo | none`), `source` (public link), `rights` (what may be shown).

A transformation is evidence that someone built it. It is not a test result.

## 5. Repository layout

```text
scavenger/
  objects/<family>/<slug>/   object.yaml  README.md  photos/ (own or contributor photos only)
  transformations/
  wanted/
  vocab/    roles.yaml  ports.yaml  archetypes.yaml  materials.yaml  hazards.yaml
  src/scavenger/   models/  ingest/  archetypes/  roles/  query/  build/  cli.py  mcp_server.py
  schemas/   (generated)
  web/
  tests/  invariants/
```

Families for `objects/`: `wheel`, `bearing`, `joint`, `linkage`, `transmission`, `motor`, `structure`, `shell`, `enclosure`, `soft`.

## 6. Invariants (to become tests)

| ID | Invariant |
|---|---|
| S1 | Every non-null value has a `basis`; every basis except `computed` has a `source`. |
| S2 | No role claim has status `pass` when any required check is `not_evaluated`. |
| S3 | `kind: class` objects never carry single-number geometry; ranges only. |
| S4 | A port always has a frame and a component. |
| S5 | Hazard-tagged components never appear in a role claim that requires opening them (document 04). |
| S6 | Same query and same catalog give byte-identical output. |
| S7 | No image, text or CAD file from a third party without an allow-listed license (document 05). |
| S8 | The words "tested", "proven", "validated", "verified" never describe an object or role in generated output. |

## 7. Open points for the PRD

- **Public sources.** The mechanism library keeps sources out of the public repo. Scavenger cannot: a value's source is what makes it usable. Proposal: product pages and standards are public in the record; how an object was discovered (hack sites, datasets) stays in the private `research` repo.
- Whether `standard_part` objects that already exist as Junkyard parts are stored once and referenced, or mirrored.
