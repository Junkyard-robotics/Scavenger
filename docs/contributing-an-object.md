# Adding an object

An object is a folder `objects/<family>/<slug>/` with two files: `object.yaml` and `README.md`. The three to copy from are `objects/wheel/inline_84mm`, `objects/structure/ikea_raskog` and `objects/shell/bicycle_helmet`.

Run `uv run scavenger validate` until it reports no problem, and `uv run scavenger show <id>` to see which roles your record supports.

## Values

- Every number, material and port carries a `basis` and a `source`. No source: `value: null`, with a `note` on what is missing. Never fill a gap from memory.
- `manufacturer` is for the maker's own page, manual or datasheet. A shop repeating a maker's figure is `inferred`, with a note.
- `standard` is for an interface a published or de facto standard fixes. `precedent` is for a figure from someone else's build or paper.
- When sources disagree, keep the stricter value and put the other under `conflicts`.
- An interface dimension an adapter will use needs a `second_source` that is independent of the first.
- `kind: class` takes ranges only, and no made ports. A single number is allowed there only for an interface fixed by a standard.
- Units: mm, g, kg. Put the original wording in `location`, briefly.

## Components

List the pieces, using the component names of the archetype in `vocab/archetypes.yaml` as ids, or set `part:` to that name. Include the assembly component (the one with `includes`), since most roles attach to it. Pieces the archetype does not know are welcome; they simply get no role.

## Ports

Types come from `vocab/ports.yaml`. If none fits, do not improvise: add a file to `wanted/`. For archetypes with a generator, use its port names so that the build can place them:

| Archetype | Port names |
|---|---|
| ball_bearing | bore, outer_race |
| dome | rim |
| box, crate | rim, wall_long, wall_short, floor |
| sheet | face_top, face_bottom |
| grid_plate | grid, edge |
| deck | truck_front, truck_rear, face_top |
| table | face_top, face_under, leg_screw |
| pipe_set | pipe_base, pipe_top, socket_base, socket_side |
| hinge | leaf_a_holes, leaf_b_holes |

For the others, `frame` gives the place in words and the directions of z (out of the object) and x; leave `origin_mm` out.

Three name prefixes carry meaning: `output…` for a driven shaft, `base…` and `top…` for the two ends of an upright member. A `flat_face` counts as a mount only where a modifiable zone on the same component is `allowed: "yes"`.

`properties` holds other sourced facts that role checks read: `motor_class` (for example "brushless hub motor, 350 W"), `spring_type`, `control_interface`, `swivel_stated`. Load ratings have keys starting with `load_` and end in `_kg`; `load_total_kg` is the one for the whole object.

## Hazards and limits

Tag batteries, mains parts and stored springs on the component that holds them. Give no instruction for opening them. Never allow drilling or cutting of an impact shell.

## Precedents

One file in `transformations/` per specific build, with a link you opened. If the build was found on a hack or model-sharing site, set `source_private: true` and leave `source` out. No build found: write none.

## README

100 to 200 words, your own, in plain English: what it is, "What it can become", "Unknown". Never call an object or role tested, proven, validated, verified, safe or certified.
