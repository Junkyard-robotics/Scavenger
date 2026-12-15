# Scavenger 02 — Robot-role vocabulary

**Status:** pre-PRD input, 15 Dec 2026.
A **role** is a job a component can do in a robot. Roles attach to components, not to whole objects, because the literature shows models choose a plausible object but the wrong part. Each role has feature tests (predicates). A vision or language model may propose a role; only the predicates decide.

## 1. How a role is evaluated

1. The build computes **features** from the record (section 3).
2. Each role lists **required** and **supporting** predicates over those features.
3. Each predicate returns `pass`, `fail` or `not_evaluated` with the missing inputs named.
4. Role status: `fail` if any required predicate fails; `not_evaluated` if none fails but one is not evaluated; `pass` otherwise.
5. The gating policy (document 04) then sets `allowed_use` from the basis of the values the predicates used.

## 2. Roles (v0: 26)

`mech` links are mechanism families or records in the Junkyard library that the role realizes; exact ids are resolved at build time.

### Mechanical

| Role id | Definition | Required predicates | Realizes |
|---|---|---|---|
| `drive_wheel` | Wheel turned by a motor | rotational symmetry; hub port present; tread material known; diameter known | wheel |
| `idler_wheel` | Free-rolling wheel on a fixed axle | rotational symmetry; bearing or bore port present | wheel |
| `caster` | Self-steering support wheel | swivel axis offset from wheel axis; mount port present | caster |
| `hub_motor_wheel` | Wheel with its motor inside | motor class known; axle port present; hazard check passed | wheel, motor |
| `mobile_base` | Complete driving platform kept intact | two or more driven wheels; documented control interface | locomotion |
| `revolute_bearing` | Supports a rotating shaft | inner and outer diameters known; rating published or standard | pin joint |
| `turntable` | Large-diameter rotation under axial load | two coaxial rings; mount ports on both | turntable |
| `prismatic_guide` | Straight-line sliding | travel known; mount ports on both members | prismatic joint |
| `hinge_joint` | Rotation about one axis, limited range | single axis; mount ports on both leaves | revolute joint |
| `lockable_pivot` | Pivot that can be clamped at an angle | pivot axis; clamp mechanism present | revolute joint, lock |
| `balanced_arm` | Linkage that carries its own weight by springs | closed linkage identified; spring element present | parallelogram linkage |
| `chain_drive` | Power by chain and sprockets | pitch known; sprocket tooth counts known | chain and sprocket |
| `tendon_drive` | Pull force through a sheathed cable | cable and housing diameters known; end fittings identified | cable drive |
| `gearmotor` | Motor with reduction, output shaft accessible | output port present; motor class known; hazard check passed | gear reducer |
| `linear_axis` | Powered straight-line carriage | guide, drive element and motor identified; travel known | belt or screw axis |
| `spring_element` | Stores and returns energy | spring type identified; stroke known | elastic element |

### Structural

| Role id | Definition | Required predicates |
|---|---|---|
| `chassis_frame` | Main load-carrying body | closed frame or shell; footprint known; published load rating; three or more mount ports |
| `platform_plate` | Flat surface carrying parts | flat face of known size; thickness and material known |
| `frame_member` | Straight beam or tube | constant section; section dimensions and material known |
| `mast` | Vertical member holding a sensor or arm | length known; base mount port; top mount port |
| `mounting_grid` | Plate with a regular hole pattern | hole pitch and diameter known; grid extent known |

### Envelope

| Role id | Definition | Required predicates |
|---|---|---|
| `protective_shell` | Curved cover that takes impacts | thin-walled; interior volume known; impact standard or material known |
| `enclosure` | Closed box for electronics | interior dimensions known; opening identified; material known |
| `dome_cover` | Revolved cover for sensors or joints | rotational symmetry; diameter and depth known |
| `bumper` | Soft edge that absorbs contact | compliant material; thickness known |
| `foot_pad` | Contact pad under a leg or base | compliant material; contact area known |

**Never a role for a found object:** anything that sets the accuracy of an arm or the alignment of moving joints beyond the play the object already has. Those stay catalog parts.

## 3. Features the build must compute

From archetype parameters and ports, with the basis of each input carried through:

- Shape: rotational symmetry, constant section, thin wall, flat faces and their sizes, closed frame, interior volume, footprint.
- Interfaces: count and types of ports, coaxial port pairs, port spacing.
- Material: class (steel, aluminium, engineering plastic, elastomer, foam, wood composite), compliant yes or no.
- Mechanism: axes of motion, travel, presence of spring, clamp, motor, reduction.
- Ratings: published load, speed, impact standard, with their conditions.
- Mass and centre of mass (centre of mass is `computed`).

## 4. Role claim output

```yaml
- role: drive_wheel
  component: obj.wheel.inline_80mm#wheel
  status: pass
  checks:
    - { predicate: rotational_symmetry, status: pass, inputs: [archetype] }
    - { predicate: hub_port_present,    status: pass, inputs: [ports.hub] }
    - { predicate: tread_material_known, status: pass, inputs: [materials.tread] }
  allowed_use: light_structural        # from document 04
  needs_adapter: { from: bearing_seat, to: shaft_d }
  unknowns: [grip_on_wet_floor, wear_life]
```

## 5. Natural-language aliases

Each role carries aliases so an agent's words resolve to it, and the response shows the interpretation. Examples: "something that rolls" → `drive_wheel`, `idler_wheel`, `caster`, `mobile_base`; "cover", "skin", "body" → `protective_shell`, `dome_cover`; "slide up and down" → `prismatic_guide`, `linear_axis`.

## 6. Reverse query shape

```yaml
role: chassis_frame
constraints: { footprint_min_mm: [300, 400], payload_kg_min: 5, mount: bolt_pattern }
prefer: [lowest_cost, fewest_adapters]
```

Result ordering is deterministic and stated: roles passed, then allowed-use level, then fewest unknowns, then id. Objects that fail only on `not_evaluated` are returned in a separate list with what is missing.

## 7. Open points for the PRD

- Final list size: 26 is a starting point; merge or split after the 30 seeds are run.
- Whether `mobile_base` and `hub_motor_wheel` stay in v0 (they depend on the powered-object decision in document 04).
