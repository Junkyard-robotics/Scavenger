# Scavenger — PRD v1.0

**Date:** 15 December 2026 · **Owner:** Noémie · **Implementer:** Claude Code
**Repository:** https://github.com/Junkyard-robotics/Scavenger (public)
**Companions (read all before step 0):**
`Scavenger_01_Record_Schema.md`, `Scavenger_02_Robot_Role_Vocabulary.md`, `Scavenger_03_Port_Alignment.md`, `Scavenger_04_Confidence_and_Gating_Policy.md`, `Scavenger_05_Source_and_License_Audit.md`, `Scavenger_06_Seed_Ingest_Brief.md`, and `Junkyard_Donor_Literature_Learnings.md` (background; "Donors" there is the old working name for Scavenger).
**Precedence:** this PRD overrides the companions where they differ. Section 2 closes every "open point" listed at the end of documents 01 to 06.

---

## 0. How to work (read first, Claude Code)

1. Build the steps of section 10 in order. Each has acceptance criteria a script can check. When they pass, go to the next step **without waiting for a human**.
2. **Never stop to ask.** When a choice is open, take the default in this PRD; if there is none, take the simplest option that keeps the invariants (section 11), record it in `docs/decisions/auto.md` (what, why, how to undo), and continue.
3. **Stop only if** an invariant would be broken, credentials or permissions are missing, or CI cannot be made green after three distinct attempts. Then write `docs/BLOCKED.md` and continue with any step that does not depend on the blocker.
4. Human validation happens **once, at the end** (section 12). Until then everything goes to a preview site and records stay `review_status: draft`.
5. One branch and pull request per step or per batch of objects. Merge your own pull request when CI is green.
6. **Never write a number from memory.** Every dimension, mass, rating or standard value is read from a source during the session and stored with its basis and source. A value with no source stays `null`.
7. Copy nothing: no third-party text, image, drawing, 3D model or CAD file. All visuals are rendered from Scavenger's own geometry.
8. Where an object or hack was discovered goes to the private `research` repository only. Product pages and standards are public sources and belong in the record.

---

## 1. Product

Scavenger is an open-source Junkyard library and engine that turns everyday objects into robot parts.

Give it a product link or photos. It identifies the object, pulls its published dimensions, weight and materials, rebuilds it as parametric CAD, marks where it can be mounted or modified, and works out which robot roles each part can fill and which printed adapter connects it. It also works in reverse: ask for a role with constraints and it returns matching objects with cost band and confidence. Every value states where it came from; unknown stays unknown. AI agents can query all of it.

**Scope of v1:** robot roles only. General creative repurposing is out. Nothing is physically tested.

**Done for v1** = 30 seed objects recorded; three hero objects complete end to end (inline skate wheel, IKEA RÅSKOG, bicycle helmet) with geometry, ports, role claims, a generated adapter each and a transplant view on the site; URL ingest produces a draft record; reverse query works through CLI, Python and MCP.

### 1.1 What later Junkyard stages need from Scavenger

| # | Requirement | Where | In v1? |
|---|---|---|---|
| R1 | Objects expose the same typed ports and frames as bricks and parts | 5, doc 03 | Yes |
| R2 | A reverse query by role and constraints with deterministic ordering | 8, doc 02 | Yes |
| R3 | Every claim carries an allowed-use level derived from evidence | 6.4, doc 04 | Yes |
| R4 | `realizes` and `same_as` links into the Junkyard library | 5 | Field always; filled when the id resolves |
| R5 | An adapter generator returning a part with two ports | 6.5, doc 03 | Yes, for the hero pairs only |
| R6 | A sourcing ranker across existing hardware, objects, bricks and bespoke parts | — | No. Later, in the pipeline |
| R7 | Physical test records | doc 04 §8 | Field reserved only |

---

## 2. Decisions

| ID | Decision |
|---|---|
| V1 | The unit is the **object**, with components, ports, role claims and transformations as in document 01. |
| V2 | **Sources are public in records** when they are product pages or standards. Discovery sources stay in the private `research` repository. (Closes doc 01 §7 and doc 05 §6.) |
| V3 | **Powered objects are in v1** for their mechanical parts and motors. Batteries and mains parts are hazard-tagged; no instructions for opening them. `mobile_base` and `hub_motor_wheel` stay in the role list. (Closes doc 02 §7, doc 04 §9, doc 06 §6.) |
| V4 | **Provisional numbers adopted:** dynamic derating ÷ 3; mass cross-check ±15%. Both are constants in one config file and shown wherever they are applied. |
| V5 | **Port vocabulary:** Scavenger holds a superset copy of `vocab/ports.yaml` (the 15 existing Junkyard types unchanged, plus the new ones), each type marked with the library that defined it. (Closes doc 03 §6–7.) |
| V6 | Made ports are **not** allowed on `kind: class` objects in v1. |
| V7 | A `standard_part` that already exists as a Junkyard part is stored as a thin object record with `same_as`; it is not mirrored. If the Junkyard id cannot be resolved, leave `same_as: null` and log it in `wanted/`. |
| V8 | Role list starts at the 26 roles of document 02. Changes after the seed run are allowed and recorded in `docs/decisions/auto.md`. |
| V9 | `sku` objects are read in two regions: Switzerland and Germany. |
| V10 | **Geometry comes from archetypes**: parametric build123d generators fitted to sourced values. Photo-to-CAD is not built. A mesh track for shells is optional (step 9) and never supplies ports. |
| V11 | A photo is used only to **identify** an object. `identify` returns candidate products; a record is only created from a confirmed product page or standard. |
| V12 | Stack: Python 3.12; `pydantic`, `pyyaml`, `typer`, `numpy`, `build123d`, `trimesh`, `httpx`, an HTML parser, `extruct` or equivalent for JSON-LD, MCP Python SDK. Any other dependency needs an Apache-2.0-compatible licence, recorded in `docs/decisions/auto.md`. Package name `junkyard-scavenger`, import name `scavenger`. |
| V13 | **Language-model use is behind one interface** (`scavenger.ingest.llm`), configured by environment variable, with no model name hard-coded. Without a key, model-dependent stages return `not_evaluated` and name what is missing; everything else still runs. During seeding, Claude Code itself reads the sources and writes the records. |
| V14 | Source of truth: YAML in Git. Compiled outputs: `catalog.json`, per-object JSON and Markdown, `catalog.sqlite` (FTS5), `llms.txt`, glTF, SVG, STEP for adapters. |
| V15 | Website: Astro, static, three.js viewer, deployed from `main` to a preview URL until final validation. No public upload or compute on the site. |
| V16 | Licences: code Apache-2.0, data and text CC BY 4.0. Import allow-list as in document 05. |
| V17 | Deterministic search; byte-identical output for the same query and catalog. No embeddings. |
| V18 | Wording and the disclaimer line follow document 04 §6 exactly. |
| V19 | No request to IKEA or any maker for asset permissions in v1. |

---

## 3. Repositories

| Repository | Use |
|---|---|
| `Junkyard-robotics/Scavenger` (public) | Everything in section 4 |
| `Junkyard-robotics/research` (private) | `scavenger/source_audits/`, `scavenger/source_registry.yaml`, `scavenger/discovery/` (where objects and hacks were found) |
| `Junkyard-robotics/Junkyard-library` (public) | Read only: mechanism ids for `realizes`, part ids for `same_as`. Pin a release or a `catalog.json` snapshot; do not modify that repository |

Two checks keep discovery sources out of the public repository. The `Scavenger` CI fails if any file references a path under `research/`. The `research` CI, which can see both repositories, fails if a public file contains a URL on `research/scavenger/discovery/denylist.txt`.

---

## 4. Layout

As document 01 §5, plus:

```text
Scavenger/
  docs/   spec/ (this PRD and the seven companions, copied in at step 0)
          decisions/auto.md  agents.md  contributing-an-object.md  REVIEW_PACK.md
  config/ policy.yaml        # derating factor, mass tolerance, regions
  src/scavenger/
    models/      # Pydantic for every entity in doc 01
    ingest/      # fetch, structured data, tables, manuals, llm interface, identify
    archetypes/  # one build123d generator per archetype; each declares its ports
    features/    # computed features of doc 02 §3
    roles/       # predicates, evaluation, gating (docs 02, 04)
    adapters/    # port features and the adapter generator (doc 03 §5)
    query/       # search, find_for_role, check_fit
    build/       # pipeline (section 7)
    cli.py  mcp_server.py
```

---

## 5. Data model

Exactly as document 01, with the decisions of section 2 applied. Schemas are generated from the Pydantic models into `schemas/`; CI fails if regeneration produces a diff.

---

## 6. Engine

### 6.1 Ingest (`scavenger ingest <url>`)
1. Fetch one page. Respect robots rules and site terms; one request at a time; no crawling.
2. Extract structured data (JSON-LD, microdata), then spec tables, then linked manuals. Each value gets `basis: manufacturer` and its source.
3. Normalise units to SI with millimetres and grams. Keep the original string in the source `location`.
4. Model stage (V13), only for values still missing: read unstructured text, propose archetype and components. Its values are `inferred` unless it only relocated a manufacturer statement, in which case the statement and location are stored.
5. Write a draft `object.yaml` with `review_status: draft` and a list of missing values. Never overwrite a non-null value of stronger basis.
6. `--pr` opens a pull request with the draft.

`scavenger identify <photos...>` returns up to five candidate products with the cues that led to each. It creates nothing.

### 6.2 Archetypes
Each archetype is a build123d function `build(params) -> {solids by component, ports, features}`. It raises `MissingParam` on a null required parameter; the build reports the object as `geometry: pending`, it does not guess. Every generator runs in CI at reference parameters and at range edges and must return valid, non-empty solids.

Build order as document 06 §3.

### 6.3 Cross-checks
Mass check, envelope check, two-source rule, revision check and conflict handling as document 04 §4, with constants from `config/policy.yaml`.

### 6.4 Roles and gating
Features (doc 02 §3) → predicates → role status → allowed-use level (doc 04 §2–3). Predicates are plain functions returning `{status, inputs, missing}`. No model output can set a predicate to `pass`.

### 6.5 Adapters
`scavenger adapter <port_a> <port_b>` as document 03 §5. v1 supports the hero pairs of doc 03 §4. Output: STEP, glTF, a record with two ports and print hints labelled as hints. Unsupported pairs return `no_adapter` and write a `wanted/` entry.

### 6.6 Optional mesh track (step 9)
For `protective_shell` only. Default geometry for the helmet is a parametric shell archetype fitted to sourced dimensions. If an openly licensed image-to-3D tool passes the audit of document 05, a mesh may be attached as `mesh_ref` for display, scaled by one sourced dimension. A mesh never supplies ports or values.

---

## 7. Build pipeline (`scavenger build`)

Load and validate → resolve library links → generate archetype geometry → compute features → cross-checks → evaluate roles and gating → generate hero adapters → render (glTF with one node per component, exploded offsets from port frames, SVG plate, PNG thumbnail) → emit `dist/` (`catalog.json`, `api/v1/objects/{id}.json`, `md/{id}.md`, `roles.json`, `transformations.json`, `wanted.json`, `catalog.sqlite`, `llms.txt`, `build-report.json`). Cached by content hash. An object failing schema or an invariant is excluded from `dist/` and listed in `build-report.json`; an object with `geometry: pending` is included without 3D views.

---

## 8. Website and agent access

**Routes**
- `/` promise, counts by role and by basis, agent install snippet, the three transplants.
- `/objects` wall of rendered objects; filters by family, role, allowed-use level, kind, hazard.
- `/objects/[id]` 3D view, **teardown** (exploded components, harvestable ones marked), **ports** (gizmos and labels), **role chips** with their checks, values table with a basis badge and source link on every value, modifiable zones, hazards, precedents, unknowns, links to `.json` and `.md`.
- `/transplant/[id]` the hero view: object on the left, robot role on the right, the reused component moving across, the printed adapter appearing between two ports.
- `/find` reverse query: pick a role and constraints, get the wall of candidates with cost band, level, adapters needed and unknowns; a second list for "not evaluated, missing X".
- `/roles`, `/graph` (objects ↔ roles ↔ mechanisms), `/wanted`, `/docs/*`.

**Design.** Same visual language and tokens as the Junkyard library site. Colour roles: reused object in one colour; printed adapter amber; anything `inferred` or `not_evaluated` with a dashed outline. Light and dark themes, reduced motion respected, keyboard navigation. Every rendered view carries a caption with object id, catalog hash and "rendered from Scavenger geometry". Lighthouse performance ≥ 90 on the wall and an object page.

**Agent tools** (MCP, CLI with `--json`, Python)

| Tool | Purpose |
|---|---|
| `search_objects` | Text and filters; returns how the query was resolved |
| `find_for_role` | Role plus constraints → ranked objects with level, checks, adapters needed, unknowns |
| `get_object` | Full record with computed blocks |
| `check_fit` | Two ports → match, mating transform, or the adapter pair needed |
| `make_adapter` | Two ports and an offset → adapter files and record, or `no_adapter` |
| `ingest_url` | Product page → draft record and missing-value list |
| `identify_photo` | Photos → candidate products |
| `log_gap` | Record an unfilled role or query in `wanted/` |
| `list_vocabulary` | Roles, ports, archetypes, hazards, materials |

Every response carries `scavenger_version`, `catalog_hash` and the disclaimer. When nothing passes, the response says so and proposes `log_gap`; it never returns a weak match as if it fitted.

---

## 9. Autonomy protocol

**Authoring an object:** follow document 06 §1. Batches of 5 to 10 per pull request, each with a contact sheet.

**When an object cannot be completed:** after three attempts, keep what is sourced, set the rest `null`, list the gap in `SEED_REPORT.md`, continue. Never fill a gap from memory.

**Independent check.** A separate agent that has not seen the authoring session receives only the record, README and computed outputs, plus the cited source pages, and answers: does each sampled value match its source; are the ports plausible for this object; do role claims follow from the checks; is the text accurate and original; are hazards complete. It samples at least five values per object. Result in `docs/review/auto/<id>.json`. A failed check sends the object back.

**Flags for the human:** anything uncertain is published as draft and listed in `docs/REVIEW_PACK.md` with the reason.

---

## 10. Steps

**Step 0 — Setup.** Inspect what the repository already contains and keep anything useful. Add licences, CI (`ruff`, `pytest`, schema regeneration, link check), `docs/spec/` with this PRD and the companions, `config/policy.yaml`, decisions V1–V19 in `docs/decisions/`.
*Accept:* CI green on `main`.

**Step 1 — Source audit.** As document 05 §4, in the private `research` repository.
*Accept:* one audit file per row of doc 05 §3; `source_registry.yaml` complete; nothing imported yet.

**Step 2 — Core.** Models, vocabularies (roles, ports superset, archetypes, materials, hazards), generated schemas, invariants S1–S8 of document 01 as tests, `scavenger validate`.
*Accept:* invariants fail on planted fixtures and pass on a hand-written fixture object.

**Step 3 — Hero archetypes and build.** `wheel`, `tube_cart`, parametric shell; features; cross-checks; pipeline to `dist/`.
*Accept:* generators pass at reference and edge parameters; mass check runs and reports; determinism test passes.

**Step 4 — Roles, gating, query.** Predicates, evaluation, gating, `find_for_role`, `check_fit`.
*Accept:* unit tests for every predicate in all three states; a role never passes with a required check not evaluated; an `inferred` value never yields more than `envelope`.

**Step 5 — Three hero objects end to end.** Objects 1, 20 and 26 of document 06, with sourced values, ports, role claims, transformations and one generated adapter each.
*Accept:* doc 06 §5 criteria that apply to the hero objects; independent check passed or flagged.

**Step 6 — Site.** All routes of section 8 for the hero objects, preview deployment.
*Accept:* preview URL serves the three objects with teardown, ports and transplant views; Lighthouse ≥ 90; screenshots at 375 and 1440 px in both themes attached to the pull request.

**Step 7 — Ingest.** `ingest` and `identify` as 6.1.
*Accept:* on five product pages not used in authoring, ingest produces drafts where every non-null value has a basis and a source; with no model key the command still completes and lists what was skipped; a planted page with conflicting values produces a recorded conflict.

**Step 8 — Seed the other 27.** As document 06, archetypes in the stated order.
*Accept:* doc 06 §5 in full; `SEED_REPORT.md` written.

**Step 9 — Agent surfaces, optional mesh track.** MCP server, CLI, Python API, `llms.txt`, `docs/agents.md`, golden-file contract tests, a 40-question benchmark in CI (half "what can this become", half "what can fill this role"). Mesh track only if a tool passed the audit.
*Accept:* scripted MCP session passes including one reverse query, one adapter and one logged gap; MCP response equals the static JSON for shared fields.

**Step 10 — Review pack.** Generate `docs/REVIEW_PACK.md` (section 12.2) and stop.

Steps 6 and 7 may interleave with step 8.

---

## 11. Invariants

S1–S8 of document 01, plus:

| ID | Invariant |
|---|---|
| S9 | No value without a source was written by an authoring session (checked by S1 and by the independent check). |
| S10 | No discovery source in the public repository. |
| S11 | Every rendered view is generated from archetype geometry of the same build and carries its caption. |
| S12 | The disclaimer is present on every page and tool response; banned words absent from `dist/`. |
| S13 | A reverse query with nothing passing returns an empty result and a `log_gap` hint, never a fallback. |
| S14 | Policy constants are read from `config/policy.yaml` only; no literal derating factor or tolerance in code. |
| S15 | IDs never change; renames add aliases. |
| S16 | `scavenger.roles` and `scavenger.features` import nothing from `ingest`, `build`, `web` or the MCP server. |

---

## 12. Human involvement

### 12.1 Before step 0 (cannot be delegated)
1. Give Claude Code write access to `Scavenger` and `research`, read access to `Junkyard-library`; allow it to merge its own pull requests on green CI.
2. Enable the preview deployment (GitHub Pages) for `Scavenger`.
3. Optional: provide a model API key as a repository secret for the ingest model stage.
4. Put this PRD and the seven companions where Claude Code can read them.

### 12.2 At the end: one validation session
`docs/REVIEW_PACK.md` contains: contact sheets of all objects; the three transplant views; `SEED_REPORT.md`; the "needs a human look" list; `docs/decisions/auto.md`; `wanted/` entries; benchmark results; the source registry summary; a checklist per object (identity right, values match sources, ports right, roles sensible, hazards complete, text accurate).

The human marks each object `reviewed` or `rejected` in `docs/review/human.csv`. A script applies the marks, removes rejected objects from `dist/`, and promotes the preview site to production.
