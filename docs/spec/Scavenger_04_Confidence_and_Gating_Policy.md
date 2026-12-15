# Scavenger 04 — Confidence and gating policy

**Status:** pre-PRD input, 15 Dec 2026.
Scavenger is fully digital for now: nothing is physically tested. This policy says what can be claimed from digital evidence alone, which uses each level of evidence unlocks, and what is excluded. Numbers marked *provisional* are project defaults to revisit, not findings.

## 1. What digital evidence can and cannot support

| Property | Digital confidence | Why |
|---|---|---|
| Overall dimensions, mass | Good | Published by makers; cross-checkable |
| Interfaces fixed by a standard | Good | The standard defines them |
| Interfaces specific to a product | Medium | Often only in assembly drawings; needs a second source or a contributor measurement |
| Material class | Medium | Usually stated; grade rarely stated |
| Static load rating | As published only | Applies to the intended use, not to robot loads |
| Stiffness, joint play, fatigue, dynamic load | None | No digital source; stays `not_evaluated` |

## 2. Allowed-use levels

| Level | Meaning |
|---|---|
| `envelope` | Covers, enclosures, bumpers, cosmetic parts. Failure is harmless. |
| `light_structural` | Carries its own subsystem at low speed. Failure stops the robot but endangers nobody. |
| `structural` | Carries the robot or a payload, or takes drive loads. |
| `not_allowed` | Excluded by section 5. |

## 3. Gating: evidence needed per level

A role claim gets the **lowest** level justified by the values its predicates used.

| Level | Geometry and interfaces | Material | Load |
|---|---|---|---|
| `envelope` | any basis, including `inferred` | any basis | not required |
| `light_structural` | `manufacturer`, `standard` or `precedent` | `manufacturer` or `standard` | not required, but mass of what it carries must be stated |
| `structural` | `manufacturer` or `standard` | `manufacturer` or `standard` | published rating (`manufacturer` or `standard`) **and** a `precedent` of use in a robot, **and** the derating rule below |

Rules across levels:
- `inferred` values never unlock more than `envelope`.
- A `precedent` raises confidence that something can be built. It does not replace a rating.
- `kind: class` objects are capped at `light_structural` until the user supplies instance values.
- Unknown never counts as pass.

## 4. Derating and cross-checks

- **Dynamic derating (*provisional*):** usable load in a moving robot = published static rating ÷ 3. The factor and its basis are shown with every structural claim.
- **Mass cross-check (*provisional*):** computed mass (archetype volume × material density) must be within ±15% of the published mass. Outside that band, geometry values drop one gating level and the record shows the mismatch.
- **Two-source rule:** a product-specific interface dimension used by an adapter needs two agreeing sources, or one source plus a contributor measurement with a photo and scale.
- **Revision check:** a `sku` record stores the date and page it was read from. If the product page later differs on any stored value, the record is flagged `revision_suspected` and its claims drop to `envelope` until reviewed.
- **Conflicts:** when sources disagree, both are kept, the stricter value is used for checks, and the record shows the conflict.

## 5. Exclusions

Never proposed, whatever the evidence:

| Excluded | Reason |
|---|---|
| Pressurised parts (gas springs, aerosol, CO₂) | Stored energy; no safe home modification |
| Opening or reusing lithium battery packs | Fire risk |
| Anything requiring mains-voltage teardown (CRT, microwave, power supplies) | Shock risk |
| Containers that held unknown chemicals | Contamination |
| Certified safety equipment reused **as** safety equipment (a helmet as a person's helmet after modification) | Certification is void once modified |
| Precision roles (accuracy-setting joints, bearings beyond their standard rating) | Found objects are not characterised for this |
| Drilling or cutting impact shells and pressure-formed parts | Destroys the property that made them useful |

**Powered objects** (hoverboard motor, drill, wiper motor, vacuum base, scanner carriage) are in scope for their mechanical parts and motors. Records tag the battery and mains components with hazards, and the engine gives no instructions for opening them. Final scope decision is for the PRD.

## 6. Wording

Allowed: "published by the maker", "defined by the standard", "computed from the record", "built by others (link)", "estimated".
Banned in any generated page or tool output: "tested", "proven", "validated", "verified", "safe", "certified" as descriptions of an object or role.

Every page and tool response carries one line:

> Digital record. Nothing here has been physically tested. Check fit and strength on your own unit before relying on it.

## 7. What the user is asked to do

When a claim depends on something only the owner can know, the response says so and asks for it: weigh the part, measure one named dimension, confirm the revision cue, or check for damage on a used item. These answers are stored as contributor measurements with a photo, not as manufacturer data.

## 8. Later: physical tests

When tests become possible, a new basis `measured` is added above `manufacturer` for the property tested, with the test conditions. Gating rules then allow `structural` from `measured` alone. Nothing in the schema needs to change.

## 9. Open points for the PRD

- Confirm or change the two provisional numbers (÷3, ±15%).
- Confirm powered objects in v0.
