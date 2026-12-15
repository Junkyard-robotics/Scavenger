# Scavenger 05 — Source and license audit

**Status:** pre-PRD input, 15 Dec 2026. **Not legal advice.**
This is the starting position for each source and the audit Claude Code must complete before anything is imported. License notes below come from project pages read at summary level; the audit must read the actual license file or terms.

## 1. Use categories

| Category | Meaning |
|---|---|
| **Import** | Files or data copied into the public repo |
| **Reference** | Read to learn or to test against; nothing copied into the repo |
| **Link** | Only a URL and our own factual description are stored |
| **Identify** | Used at ingest time to recognise an object or check a dimension; never stored or shown |

Import is allowed only under the existing Junkyard allow-list: CC0, MIT, Apache-2.0, BSD, CC BY. Scavenger's own output stays Apache-2.0 for code and CC BY 4.0 for data and text.

## 2. Principles

1. **Dimensions, weights and standards are facts.** We record them in our own structure with a link to where they were read.
2. **Drawings, photos, 3D models and text are someone's work.** We do not copy them. All visuals are rendered from our own CAD or are photos given by contributors under CC BY.
3. **Product and brand names** are used only to say what the object is. No logos, no brand styling, no suggestion of endorsement.
4. **Public record versus private research.** Product pages and standards appear in public records as sources. Where an object or a hack was discovered (hack sites, datasets, forums) is kept in the private `research` repo, as for the mechanism library.
5. **No bulk scraping.** Ingest fetches one product page at a time on request, respects site terms and robots rules, and caches nothing but extracted facts.
6. **Non-commercial sources** may be used as reference while the project is non-commercial research; anything learned from them must not make the public repo depend on them.

## 3. Starting position per source

| Source | Proposed category | To confirm in the audit |
|---|---|---|
| Manufacturer product pages (structured data, spec tables) | Link + facts | Site terms on automated access |
| Assembly manuals (PDF) | Identify | Terms; we extract dimensions, never reproduce drawings |
| IKEA 3D models (GLB from product pages) | Identify | Treated as IKEA's assets: never stored, redistributed or shown |
| Community IKEA API clients | Not used as a dependency | The Python client is archived; unofficial endpoints can break |
| Published standards (bearing sizes, thread designations, footprints) | Facts + citation | Standards documents themselves are copyrighted: cite, do not copy tables |
| Amazon Berkeley Objects | Reference | License text; used to test the spec extractor |
| IKEA-Manual, IKEA Video Manuals | Reference | Dataset terms |
| PartNet-Mobility, GAPartNet, AKB-48 | Reference | GAPartNet is listed as CC BY-NC 4.0 |
| 3D AffordanceNet, PartAfford, CreativityBench | Reference | License per repo |
| bd_warehouse, BOLTS, cadbuildr stdlib, FreeCAD library | Import candidate | License file of each; per-file licenses in the FreeCAD library |
| iFixit API | Link + facts | Content license and API terms |
| Open Repair Data | Reference, maybe import of aggregates | Dataset license |
| Open robot repos (XLeRobot, LeKiwi, hoverboard bases) | Link for transformations | License of each repo; CAD not imported |
| IKEA Hackers, Hackaday.io, Instructables, Printables, Thingiverse | Link | Site terms; per-project license on model sites |
| Research code (FabHacks, AutoConnect, Robiot and similar) | Reference | License; several are research-only |
| Contributor photos and measurements | Import | Contributor agrees to CC BY 4.0 on submission |

## 4. Audit task for Claude Code

For each row above, write `research/scavenger/source_audits/<id>.md` in the private `research` repo with:

- Owner, URL, date read.
- Exact license or terms, quoted briefly, with the file or page it came from.
- What may be imported, referenced, linked or only used to identify.
- Attribution required, if any.
- Restrictions on automated access.
- Decision: one of the four categories, or `blocked`.

Then produce `research/scavenger/source_registry.yaml` listing every source with its decision. Nothing is imported until its audit file exists.

## 5. CI gates in the public repo

- Every imported file is listed in `provenance.imported_files` with source URL and license; license must be on the allow-list.
- No file under `objects/**/photos/` without a contributor and a CC BY statement.
- No GLB, STEP or image whose origin is a retailer or manufacturer.
- Link check on every public source URL; a dead link flags the value, it does not delete it.

## 6. Open points for the PRD

- Confirm principle 4 (public product sources, private discovery sources).
- Whether to ask IKEA, or any other maker, for permission to show their 3D models. Worth doing only after the first demo exists.
