# Scavenger 06 — Seed ingest brief (30 objects)

**Status:** pre-PRD input, 15 Dec 2026. For Claude Code, to run after the PRD's ingest and schema milestones exist.
**Goal:** produce 30 draft object records, with ports, role claims and at least one transformation each where a precedent exists. No value is written from memory: every number is read from a source at ingest and carries its basis.

## 1. Procedure per object

1. **Resolve identity.** For `sku`: current product page in two regions (CH and one other), product number, revision cues. For `standard_part`: the standard or the de facto specification. For `class`: three representative products to establish ranges.
2. **Fetch values** in this order: structured data on the product page, spec table, assembly manual, standard, documented build. Record basis and source on each value.
3. **Choose the archetype** and fill its parameters. If no archetype fits, log it and stop; do not improvise geometry.
4. **Declare components, ports and modifiable zones** (documents 01 and 03).
5. **Tag hazards** (document 04).
6. **Run the build:** cross-checks, role evaluation, gating.
7. **Record precedents** as transformation records, with links.
8. **Write the README** (what it is, where it comes from, what it can become, what is unknown) in plain English, 100 to 200 words, own text.

Do the three hero objects first, end to end, before the other 27: **1** inline wheel, **20** RÅSKOG, **26** bicycle helmet.

## 2. The 30 objects

Kinds: S = `sku`, P = `standard_part`, C = `class`. "Std" = interface standard to confirm and cite at ingest.

| # | Object | Kind | Archetype | Ports to capture | Candidate roles | Precedent to record | Hazards |
|---|---|---|---|---|---|---|---|
| 1 | Inline skate wheel | P | wheel | bearing seats, axle (Std) | drive_wheel, idler_wheel | Skate-wheel robot builds | none |
| 2 | Skateboard truck with wheels | P | truck | baseplate bolt pattern, axle (Std) | idler_wheel | Skateboard-based rovers | none |
| 3 | Swivel caster (IKEA RILL) | S | caster | mount plate or stem | caster | XLeRobot keeps the cart's casters | none |
| 4 | Hoverboard hub-motor wheel | P | hub_motor | axle flats, phase and hall leads | hub_motor_wheel | Hoverboard robot bases with ODrive | battery_lithium (pack, not motor) |
| 5 | Bicycle wheel with hub | P | spoked_wheel | axle, dropout spacing (Std) | drive_wheel, idler_wheel | Bike-wheel rovers | none |
| 6 | Robot vacuum base | C | disc_base | payload mounts, serial interface | mobile_base | iRobot Create line | battery_lithium |
| 7 | 608 skate bearing | P | ball_bearing | bore, outer seat (Std) | revolute_bearing | Already a Junkyard part: set `same_as` | none |
| 8 | Lazy Susan (IKEA SNUDDA) | S | turntable | top and base faces | turntable | Camera and scanner turntables | none |
| 9 | Ball-bearing drawer slide | P | slide | slotted plates on both members | prismatic_guide | Slide-based lifts | none |
| 10 | Butt or piano hinge | P | hinge | hole rows on both leaves | hinge_joint | Common | none |
| 11 | Action-camera mount | P | prong_pivot | three-prong joint, base | lockable_pivot | Sensor mounts | none |
| 12 | Camera tripod with ball head | C | tripod | thread (Std), leg tubes | mast, lockable_pivot | Sensor masts | none |
| 13 | IKEA TERTIAL lamp | S | balanced_arm | arm tubes, clamp base, pivots | balanced_arm | Tertiarm | mains_voltage (lamp wiring, removed) |
| 14 | Bicycle chain and sprocket | P | chain_set | pitch (Std), sprocket bore | chain_drive | Chain-driven robots | none |
| 15 | Bicycle brake cable and housing | P | bowden | cable ends, housing ends (Std) | tendon_drive | Tendon-driven hands and arms | none |
| 16 | Steel tape measure | C | tape_spring | case mount, blade end | spring_element | Tape-spring extenders | stored_spring_energy |
| 17 | Cordless drill | C | drill_gearmotor | chuck or output shaft, body clamp | gearmotor | Combat-robot drives | battery_lithium |
| 18 | Car wiper motor | C | worm_gearmotor | output shaft, body mount holes | gearmotor | Many salvage builds | none |
| 19 | Flatbed scanner or inkjet carriage | C | belt_axis | rod, belt, carriage plate | linear_axis | Scanner and printer plotters | mains_voltage (supply, removed) |
| 20 | IKEA RÅSKOG cart | S | tube_cart | uprights, basket mesh, basket rims, caster threads | chassis_frame | XLeRobot | none |
| 21 | IKEA LACK side table | S | table | top face, leg screws | platform_plate | IKEA hacks; printer enclosures | none |
| 22 | Bicycle frame | C | tube_frame | dropouts, head tube, seat tube (Std) | chassis_frame, frame_member | Bike-frame builds | none |
| 23 | Skateboard deck | P | deck | truck hole patterns (Std) | platform_plate | Skateboard rovers | none |
| 24 | PVC pipe and fittings | P | pipe_set | tube and socket sizes (Std) | frame_member, mast | PVC robot frames | unknown_plastic_fumes (if heated) |
| 25 | IKEA SKÅDIS pegboard | S | grid_plate | hole grid, edge | mounting_grid | Printed accessory ecosystem | none |
| 26 | Bicycle helmet | C | shell_mesh | rim, strap slots | protective_shell | to find at ingest | none |
| 27 | IKEA SAMLA box | S | box | rim lip, walls as flat faces | enclosure | Electronics and printer enclosures | none |
| 28 | Euro stacking crate | P | crate | footprint (Std), rim, handles | enclosure, chassis_frame (light) | Crate robots | none |
| 29 | Stainless mixing bowl (IKEA BLANDA) | S | dome | rim | dome_cover | Droid dome builds | sharp_edge_after_cut |
| 30 | EVA foam floor tile | P | sheet | flat face | bumper, foot_pad | Costume and bumper use | none |

Precedents written generically above must be replaced by specific, linked builds found at ingest, or left empty. Do not invent a precedent.

## 3. Archetypes this list needs

`wheel`, `truck`, `caster`, `hub_motor`, `spoked_wheel`, `disc_base`, `ball_bearing`, `turntable`, `slide`, `hinge`, `prong_pivot`, `tripod`, `balanced_arm`, `chain_set`, `bowden`, `tape_spring`, `drill_gearmotor`, `worm_gearmotor`, `belt_axis`, `tube_cart`, `table`, `tube_frame`, `deck`, `pipe_set`, `grid_plate`, `shell_mesh`, `box`, `crate`, `dome`, `sheet`.

Thirty objects, thirty archetypes is too many to build at once. Build order: the three hero archetypes (`wheel`, `tube_cart`, `shell_mesh`), then the simple revolved and prismatic ones (`ball_bearing`, `dome`, `box`, `crate`, `sheet`, `grid_plate`, `deck`, `table`, `pipe_set`, `hinge`), then the rest. An object whose archetype is not built yet still gets a record with identity, values, ports and hazards, and `archetype: pending`.

## 4. Outputs

- `objects/<family>/<slug>/object.yaml` and `README.md` for each of the 30.
- `transformations/*.yaml` for each specific precedent found.
- `wanted/*.yaml` for every missing archetype, port type or adapter pair.
- `SEED_REPORT.md`: per object, counts of values by basis, role claims by status and level, unknowns, conflicts, and anything that blocked.
- Discovery sources go to the private `research` repo, not here.

## 5. Acceptance

- 30 records pass schema validation and all invariants in document 01.
- Every non-null value has a basis and, unless computed, a source.
- The three hero objects have built archetypes, rendered views, at least one `pass` role claim and a generated adapter.
- RÅSKOG resolves to `chassis_frame` and TERTIAL to `balanced_arm` without those answers being hard-coded: this is the recall test from known hacks.
- Object 7 links to the existing Junkyard 608 part through `same_as`.
- No hazard-tagged component appears in a role claim that needs it opened.
- If a source cannot be found for a value, the value stays `null` and the report says so. Reporting real gaps is a pass; filling them from memory is a fail.

## 6. Open points for the PRD

- Regions to check for `sku` objects (proposed: Switzerland plus one of DE, FR, US).
- Whether objects 4, 6, 17, 18 and 19 run in the first batch or wait for the powered-object decision.
