# Accepted decisions

V1 to V19 are the decisions of section 2 of the [PRD](../spec/Scavenger_PRD.md).
They are restated here in one line each; the PRD holds the full wording.

| ID | Decision |
|---|---|
| V1 | The unit is the object, with components, ports, role claims and transformations. |
| V2 | Product pages and standards are public sources in records. Discovery sources stay private. |
| V3 | Powered objects are in, for mechanical parts and motors. Batteries and mains parts are hazard-tagged; no opening instructions. |
| V4 | Dynamic derating ÷ 3 and mass check ±15 %, both provisional, both in `config/policy.yaml`. |
| V5 | `vocab/ports.yaml` is a superset: the 15 Junkyard types unchanged, plus new ones, each marked with its defining library. |
| V6 | No made ports on `kind: class` objects. |
| V7 | A standard part that is already a Junkyard part is a thin record with `same_as`; unresolved ids stay `null` and are logged in `wanted/`. |
| V8 | 26 roles to start with; later changes are recorded in `auto.md`. |
| V9 | `sku` objects are read in Switzerland and Germany. |
| V10 | Geometry comes from parametric archetypes fitted to sourced values. No photo-to-CAD. |
| V11 | A photo only identifies an object. |
| V12 | Python 3.12 stack as listed; other dependencies need a compatible licence and an entry in `auto.md`. |
| V13 | Model use sits behind `scavenger.ingest.llm`; without a key those stages return `not_evaluated`. |
| V14 | YAML in Git is the source of truth; `dist/` is compiled. |
| V15 | Static Astro site with a three.js viewer, preview until the final review. |
| V16 | Code Apache-2.0, data and text CC BY 4.0. |
| V17 | Deterministic search, no embeddings. |
| V18 | Wording and the disclaimer follow document 04 section 6. |
| V19 | No request to makers for asset permissions in v1. |
