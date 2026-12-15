# Scavenger 03 — Port alignment with the Junkyard libraries

**Status:** pre-PRD input, 15 Dec 2026.
Scavenger objects must connect to bricks, parts and mechanisms without translation. This note lists the port types that already exist, the ones everyday objects add, and the adapter generator that joins them.

## 1. What exists

The brick and parts specification declares ports once in `vocab/ports.yaml`, each with typed params, a match rule, a gender and a `frame` (origin, z axis, x axis). Types already defined:

`servo_horn_spline`, `servo_body_mount`, `nema17_face`, `nema14_face`, `n20_face`, `shaft_round`, `shaft_d`, `bearing_seat`, `bolt_pattern`, `finger_mount_m3_pair`, `pin_bore`, `gt2_belt_clamp`, `extrusion_2020_slot`, `rod_8mm`, `leadscrew_t8_nut`.

Mechanism records declare `interfaces` (input, mount, output) with frames; a physical port attaches to an interface by name.

## 2. Rules

1. Reuse an existing type whenever the geometry matches.
2. New types are additive. No existing type changes meaning.
3. Every Scavenger port carries three extra keys: `component`, `basis` and `access`.
4. A port may be **native** (exists on the object as sold) or **made** (created by an allowed operation in a modifiable zone, for example four drilled holes in a flat face). Made ports carry `requires_operation`.

## 3. New port types proposed

| Type | Params | Mates with | Seen on |
|---|---|---|---|
| `tube_round` | `od_mm`, `wall_mm`, `length_mm` | `tube_clamp`, `tube_socket` | Cart uprights, bike frame, PVC pipe, tripod legs |
| `tube_socket` | `id_mm`, `depth_mm` | `tube_round` | PVC fittings |
| `tube_clamp` | `od_range_mm` | `tube_round` | Printed adapters |
| `thread` | `designation` (for example M8, 1/4-20), `length_mm` | `thread`, opposite gender | Tripod, caster stem, axles |
| `hole_grid` | `pitch_x_mm`, `pitch_y_mm`, `hole_d_mm`, `rows`, `cols` | `bolt_pattern` when pitch divides | Pegboard, perforated shelves |
| `flat_face` | `w_mm`, `h_mm`, `thickness_mm`, `material` | Anything through a made port | Table tops, box walls, decks |
| `edge_lip` | `thickness_mm`, `depth_mm`, `length_mm` | `edge_clamp` | Basket rims, tray edges, box rims |
| `edge_clamp` | `thickness_range_mm` | `edge_lip` | Printed adapters, table clamps |
| `wire_mesh` | `wire_d_mm`, `pitch_mm` | `mesh_clip` | Cart baskets |
| `mesh_clip` | `wire_d_range_mm`, `pitch_mm` | `wire_mesh` | Printed adapters |
| `axle_through` | `axle_d_mm`, `hub_width_mm` | `shaft_round`, `thread` | Skate wheels, bike hubs |
| `dropout_slot` | `slot_w_mm`, `spacing_mm` | `axle_through` | Bike frames and forks |
| `prong_mount_3` | `pitch_mm`, `bolt_d_mm` | same, opposite gender | Action-camera mounts |
| `plate_slotted` | `slot_l_mm`, `slot_w_mm`, `pitch_mm` | `bolt_pattern` | Drawer slides, brackets |
| `shell_rim` | `perimeter_path`, `thickness_mm` | `rim_clip` | Helmets, bowls, crates |
| `strap_slot` | `slot_w_mm`, `slot_l_mm` | `strap` | Helmets, cases |
| `cable_end` | `cable_d_mm`, `housing_d_mm`, `nipple_type` | `cable_anchor` | Bike brake cable |
| `chain_engage` | `pitch_mm`, `teeth` | `chain_engage` | Sprockets |

`bolt_pattern` needs its `screw` enum extended (M6, M8, wood screw sizes) for hardware-store parts.

## 4. Mapping the first three objects

| Object | Native ports | Made ports | Adapter needed for the hero run |
|---|---|---|---|
| Inline skate wheel | `bearing_seat` ×2 (608), `axle_through` | none | `bearing_seat` → `shaft_d` (motor shaft hub) |
| IKEA RÅSKOG | `tube_round` uprights, `wire_mesh` baskets, `edge_lip` basket rims, caster `thread` | `bolt_pattern` in basket floor if drilling is allowed | `edge_lip` → `bolt_pattern` plate; `tube_round` → `bolt_pattern` clamp |
| Bicycle helmet | `shell_rim`, `strap_slot` | none (no drilling in an impact shell) | `strap_slot` → `bolt_pattern` tab; `shell_rim` → `rim_clip` |

The remaining 27 objects are mapped during ingest (document 06); any object that needs a type not listed here is logged, not improvised.

## 5. Adapter generator

One generator: `adapter(port_a, port_b, offset, load_class)` returns a printable part with two ports and a body between them.

- Input ports come from the two records, with their frames.
- Each port type contributes a **port feature** function (the geometry that grips it: clamp halves for `tube_round`, a clip for `wire_mesh`, a boss with holes for `bolt_pattern`).
- The body joins the two features along the requested offset.
- Output is a Junkyard brick-style record with its own two ports, so `check_interface` works on both sides.
- v0 supports only the pairs in section 4. Unsupported pairs return `no_adapter` and are logged to `wanted/`.

Adapters are printed parts. They carry the same wording limits as bricks: computed geometry, not checked for strength.

## 6. Where the vocabulary lives

The port vocabulary was specified with the bricks, which move to the future `embodiment` repository. Until that exists, Scavenger holds `vocab/ports.yaml` as a superset: the 15 existing types copied unchanged, plus the new ones, with a note on each saying which library defined it. When `embodiment` is created, one of the two becomes the source and the other imports it.

## 7. Open points for the PRD

- Confirm the superset approach in section 6, or decide now which repository owns ports.
- Whether made ports are allowed on `kind: class` objects, where the instance is unknown.
