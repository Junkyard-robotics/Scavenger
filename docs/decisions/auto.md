# Decisions taken without asking

Defaults taken during the build (PRD section 0.2): what, why, how to undo.

## A1 — The literature study is not in this repository
**What.** The PRD lists `Junkyard_Donor_Literature_Learnings.md` as a companion to copy into `docs/spec/`. The file supplied was a literature study under another name. It is kept in the private research repository instead.
**Why.** It links to the places where hacks were discovered, which invariant S10 keeps out of this repository. It is background only.
**Undo.** Remove those links and add the file to `docs/spec/`.

## A2 — Object 1 is an 84 mm skate wheel
**What.** The inline wheel record describes one sold 84 x 24 mm wheel (Pololu item 3275) instead of a generic 80 mm one.
**Why.** Its seller publishes diameter, width and mass together. No 80 mm wheel page did.
**Undo.** Add a second record for an 80 mm wheel.

## A3 — Materials are listed once, per component
**What.** A component's material lives only in `materials[]`. A component may name the archetype part it is with `part`.
**Why.** Two places for one fact drift apart.
**Undo.** Add a `material` field to components and a check that both agree.

## A4 — Every role is tried on every component
**What.** Shape facts (a wheel has a tread) are traits of the archetype. Roles are evaluated for every component, and a role its shape rules out is left out of the list.
**Why.** Nothing about a single object is coded, so the recall test of document 06 means something.
**Undo.** Show the dropped claims by removing `_worth_keeping` in `roles/evaluate.py`.

## A5 — Predicates about a published number never say no
**What.** Where a fact is only unpublished, the answer is `not_evaluated`. 21 of the predicates therefore have two reachable states and not three. Without an archetype, missing shapes, ports and hazards also count as unknown.
**Why.** A missing number is a gap in the record, not evidence against the part.
**Undo.** Change `_numbers` in `roles/predicates.py`.

## A6 — Two predicates were added or tightened
**What.** `platform_plate` needs `rigid_material`, so a foam tile is no plate. `output_port_present` judges the best documented output. A role on a component with no mounting port stays at `envelope`.
**Why.** The first seeding run showed wrong passes and wrong reasons.
**Undo.** Edit `vocab/roles.yaml` and the two functions.

## A7 — Unknown mounting dimensions cap a claim at light_structural
**What.** A port with an unpublished size keeps a claim from `structural`. An unknown material keeps it at `envelope`.
**Why.** Document 04 asks for sourced interfaces at the top level.
**Undo.** `gate` in `roles/evaluate.py`.

## A8 — Drawn proportions are named, never used
**What.** Where no source gives a detail (vents, ribs, fork shape), the generator draws it in proportion and lists it under `geometry.illustrative`. No port size and no adapter uses it. Classes are drawn at the middle of their range. Long pipes and cables are cut short in the drawing.
**Why.** The page needs a picture, and the picture must not look like data.
**Undo.** Raise `MissingParam` in place of `Params.draw`; most objects then lose their 3D view.

## A9 — A shop repeating a maker's figure is `inferred`
**What.** Only the maker's own page or sheet gives `manufacturer`. A shop's statement about someone else's product is `inferred`.
**Why.** A shop can copy a figure wrongly, and nobody can tell.
**Undo.** Add a `retailer` basis to the model and the gating.

## A10 — Builds found on discovery sites carry no link
**What.** Such a transformation has `source_private: true` and no URL; the link is in the private research repository.
**Why.** Invariant S10.
**Undo.** Replace the flag by a public source when one is found.

## A11 — The helmet adapter holds the strap
**What.** The printed tab threads the strap and bolts to a plate. The RÅSKOG jaw is adjustable and clamps the basket rim. Adapters that would need an unpublished size ask for a measurement.
**Why.** Strap slots, rim thickness and upright wall are unpublished. The two-source rule forbids a guess.
**Undo.** Add the pairs listed in `wanted/adapter_*.yaml`.

## A12 — Adapters take no load class
**What.** The `load_class` parameter of document 03 is not implemented.
**Why.** Nothing in v1 computes strength, so the parameter would promise something.
**Undo.** Add it to `make_adapter` with the stage that computes strength.

## A13 — Envelope tolerance is 2 %
**What.** A constant for the outline check was added to `config/policy.yaml`, marked provisional.
**Why.** Document 04 gives a tolerance for mass only.
**Undo.** Change it there.

## A14 — All archetypes but one have a generator
**What.** The 16 archetypes of the third group are drawn from their few published sizes. `belt_axis` stays pending because no source gives any of its sizes.
**Why.** A page with a named, partly drawn shape is more useful than none.
**Undo.** Set `generator: pending` in `vocab/archetypes.yaml` and remove the function.

## A15 — Ingest writes to `drafts/`
**What.** A draft from a product page goes to `drafts/<slug>/`, outside the library, until it has components, ports and a README.
**Why.** Validation would reject an unfinished record under `objects/`, or the rules would need an exception.
**Undo.** Pass another folder to `ingest`.

## A16 — A model may only point at words on the page
**What.** A value proposed by the model stage is kept only when its quotation is on the page and reads as one quantity. Anything else is dropped and listed. No `inferred` value comes from a model.
**Why.** Stricter than PRD 6.1, and in line with the rule that no number comes from memory.
**Undo.** `_model_stage` in `ingest/run.py`.

## A17 — Ingest does not read ikea.com or skf.com
**What.** These hosts are refused by name in `config/ingest.yaml`; a person can save the page and pass the file with `--saved`.
**Why.** Their terms do not allow automated access. The IKEA facts in this library were read once per page from the Swiss and German sites (V9). **The owner should decide whether that is acceptable.**
**Undo.** Edit the file.

## A18 — 608 bearing has no `same_as` yet
**What.** The link is null and a `wanted/` entry asks for it.
**Why.** The pinned Junkyard library commit has no part records (V7 says the link must resolve).
**Undo.** Set `same_as` once the library has the part.

## A19 — Steps were merged in four pull requests
**What.** The core, then one with steps 3, 4, 5, 7, 8 and 9, then the site, then the review pack.
**Why.** The 27 further objects and the agent tools shaped the engine while it was written; splitting them afterwards would have produced states that never ran.
**Undo.** None needed.

## A20 — No mesh track
**What.** The optional image-to-mesh stage of step 9 is left out.
**Why.** It is optional, needs a GPU model download, and no role or port may use its output.
**Undo.** Start from the audit in the research repository.

## A21 — No GitHub Pages yet
**What.** The workflow that publishes the site exists and stays off until the repository variable `SCAVENGER_PAGES` is `on`.
**Why.** PRD 12.1 reserves turning Pages on for a person.
**Undo.** See `docs/BLOCKED.md`.

## A22 — What "promote to production" means
**What.** The site shows a preview line while any record is a draft. `scripts/apply_review.py` writes the marks of `docs/review/human.csv`; once none is a draft, the line is gone. There is no second address.
**Why.** One deployment is simpler than two, and a reader still sees what has not been reviewed.
**Undo.** Remove the line in `web/src/layouts/Base.astro`.
