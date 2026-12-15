# Review pack

> Digital record. Nothing here has been physically tested. Check fit and strength on your own unit before relying on it.

30 objects, catalog `sha256:fbdcc522845b`. Every record is a draft until you mark it.

## How to review

1. Run `uv run scavenger build && cd web && pnpm install && pnpm dev` and open the site, or read the records linked below.
2. In [`docs/review/human.csv`](review/human.csv) answer `yes` or `no` per question and write `reviewed` or `rejected` under `mark`.
3. Run `uv run python scripts/apply_review.py`. It writes the marks into the records and rebuilds `dist/` without rejected objects. When no draft is left, the site drops its preview line.

## Contact sheets

Green pieces fill at least one robot role. Grey pieces do not yet.

### Bearing

![bearing objects](review/sheets/bearing.png)

### Enclosure

![enclosure objects](review/sheets/enclosure.png)

### Joint

![joint objects](review/sheets/joint.png)

### Linkage

![linkage objects](review/sheets/linkage.png)

### Motor

![motor objects](review/sheets/motor.png)

### Shell

![shell objects](review/sheets/shell.png)

### Soft

![soft objects](review/sheets/soft.png)

### Structure

![structure objects](review/sheets/structure.png)

### Transmission

![transmission objects](review/sheets/transmission.png)

### Wheel

![wheel objects](review/sheets/wheel.png)

## Transplants

Green is the reused object, amber the printed adapter, light grey the robot side as a schematic.

![wheel](review/sheets/transplant_wheel.png)

![cart](review/sheets/transplant_cart.png)

![helmet](review/sheets/transplant_helmet.png)

## Needs a human look

- [`obj.bearing.ball_608`](../objects/bearing/ball_608/object.yaml): sources disagree on ratings.basic_dynamic_rating_n, ratings.limiting_speed_rpm.
- [`obj.enclosure.euro_crate_600x400x220`](../objects/enclosure/euro_crate_600x400x220/object.yaml): sources disagree on properties.usable_height_in_stack_mm.
- [`obj.enclosure.ikea_samla`](../objects/enclosure/ikea_samla/object.yaml): at least as many unknown values as known ones.
- [`obj.joint.action_camera_mount`](../objects/joint/action_camera_mount/object.yaml): sources disagree on archetype_params.prong_pitch_mm, ports.prongs.pitch_mm.
- [`obj.linkage.ikea_tertial`](../objects/linkage/ikea_tertial/object.yaml): at least as many unknown values as known ones.
- [`obj.motor.hoverboard_hub_motor`](../objects/motor/hoverboard_hub_motor/object.yaml): sources disagree on ratings.rated_torque_nm, ratings.rated_speed_rpm.
- [`obj.motor.scanner_carriage`](../objects/motor/scanner_carriage/object.yaml): no geometry yet; at least as many unknown values as known ones.
- [`obj.shell.bicycle_helmet`](../objects/shell/bicycle_helmet/object.yaml): sources disagree on archetype_params.width_mm, archetype_params.height_mm, envelope_mm.y, envelope_mm.z.
- [`obj.structure.bicycle_frame`](../objects/structure/bicycle_frame/object.yaml): at least as many unknown values as known ones.
- [`obj.structure.camera_tripod`](../objects/structure/camera_tripod/object.yaml): sources disagree on ports.top_head_stud.designation.
- [`obj.structure.ikea_skadis`](../objects/structure/ikea_skadis/object.yaml): sources disagree on archetype_params.thickness_mm, envelope_mm.z, ports.edge.thickness_mm.
- [`obj.structure.pvc_pipe_32`](../objects/structure/pvc_pipe_32/object.yaml): sources disagree on archetype_params.fitting_od_mm, components.fitting.mass_g.
- [`obj.structure.skateboard_deck`](../objects/structure/skateboard_deck/object.yaml): sources disagree on archetype_params.truck_pitch_x_mm, archetype_params.truck_pitch_y_mm, ports.truck_front.pitch_x_mm, ports.truck_front.pitch_y_mm, ports.truck_rear.pitch_x_mm, ports.truck_rear.pitch_y_mm.
- [`obj.wheel.ikea_rill`](../objects/wheel/ikea_rill/object.yaml): at least as many unknown values as known ones.
- [`obj.wheel.skateboard_truck`](../objects/wheel/skateboard_truck/object.yaml): sources disagree on archetype_params.base_pitch_x_mm, archetype_params.base_pitch_y_mm, ports.baseplate_holes.pitch_x_mm, ports.baseplate_holes.pitch_y_mm; most values are inferred.

No mass could be compared with its geometry: each object lacks a published density, a published mass or a sourced wall. That check is `not_evaluated` everywhere.

## One question for you

The IKEA facts were read once per page although IKEA's terms do not allow automated access (A17). Decide whether to keep those values, or read the pages yourself and confirm them.

## Numbers per object

[`SEED_REPORT.md`](../SEED_REPORT.md): 401 sourced values, 50 inferred, 180 unknown.

## Independent check

A second agent compared each record with its sources: 30 of 30 pass. Eleven failed at first, were corrected and were checked again. Results are in [`docs/review/auto/`](review/auto). An agent's check does not replace yours.

## Choices made without you

[`docs/decisions/auto.md`](decisions/auto.md), with how to undo each. Open blockers: [`docs/BLOCKED.md`](BLOCKED.md).

## Wanted

- **Adapter from a hub motor axle to a bolt pattern.** The axle diameter and flats of these motors are unpublished. One measured unit would settle the clamp.
- **Adapter from a shell rim to a bolt pattern.** A clamp for a curved rim needs the rim thickness and curvature, which are unpublished.
- **Adapter from a strap slot to a bolt pattern.** No maker publishes the size of helmet strap slots, so the printed tab holds the strap instead of the slot.
- **belt_axis.** No geometry generator yet.
- **Screw holes on a circle around a shaft.** The mounting holes of wiper motors sit on a radius at equal angles. A bolt pattern is described by two straight pitches and cannot express this.
- **Part record for the 608 ball bearing in the Junkyard library.** The pinned library commit has no part records, so same_as stays null. The bearing should link to the library part once it exists.
- **Knurled or tapered drive shaft with an end nut.** A wiper motor passes its torque through a knurl or a taper, and the thread above it only holds the arm on. The existing shaft types describe plain and D-shaped shafts, so no hub can be matched to it.
- **linear_axis.** No object in the library passes this role.
- **Grid of upright slots with every second column shifted.** The hole_grid port has one hole diameter and a plain grid. It cannot state a slot's height or the shift between columns, which a clip for this board needs.
- **Curved steel blade held in a clamp or between rollers.** Robots that reuse a tape measure grip its blade, which needs width, thickness and curvature. No port type describes a curved strip.

## Agent benchmark

38 of 40 questions right. Misses:

- camera tripod: first answers ['camera_tripod', 'action_camera_mount', 'pvc_pipe_32']; roles not named ['mast']
- a base to put two arms on: roles ['mobile_base', 'turntable', 'balanced_arm', 'platform_plate', 'mast', 'foot_pad'], got [], open ['ikea_tertial', 'robot_vacuum_base', 'eva_floor_tile']

## Sources

128 distinct pages or documents: 60 product page, 28 datasheet, 17 repository, 12 manual, 7 paper, 4 standard.

Hosts used most: ikea.com (20), github.com (10), iroboteducation.github.io (7), sheldonbrown.com (3), docs.rs-online.com (3), greatmats.com (3), arxiv.org (3), manfrotto.com (2), dtswiss.com (2), bosta.com (2), elesa-ganter.com (2), cdn.shopify.com (2).

## Checklist

- **identity_right**: Identity right: name, brand and number are this product
- **values_match_sources**: Values match their sources
- **ports_right**: Ports right: place, type and direction
- **roles_sensible**: Roles sensible, with the right allowed use
- **hazards_complete**: Hazards complete
- **text_accurate**: Text accurate

- [ ] [`obj.bearing.ball_608`](../objects/bearing/ball_608/object.yaml) · [independent check](review/auto/obj.bearing.ball_608.json)
- [ ] [`obj.enclosure.euro_crate_600x400x220`](../objects/enclosure/euro_crate_600x400x220/object.yaml) · [independent check](review/auto/obj.enclosure.euro_crate_600x400x220.json)
- [ ] [`obj.enclosure.ikea_samla`](../objects/enclosure/ikea_samla/object.yaml) · [independent check](review/auto/obj.enclosure.ikea_samla.json)
- [ ] [`obj.joint.action_camera_mount`](../objects/joint/action_camera_mount/object.yaml) · [independent check](review/auto/obj.joint.action_camera_mount.json)
- [ ] [`obj.joint.butt_hinge`](../objects/joint/butt_hinge/object.yaml) · [independent check](review/auto/obj.joint.butt_hinge.json)
- [ ] [`obj.joint.drawer_slide_400`](../objects/joint/drawer_slide_400/object.yaml) · [independent check](review/auto/obj.joint.drawer_slide_400.json)
- [ ] [`obj.joint.ikea_snudda`](../objects/joint/ikea_snudda/object.yaml) · [independent check](review/auto/obj.joint.ikea_snudda.json)
- [ ] [`obj.linkage.ikea_tertial`](../objects/linkage/ikea_tertial/object.yaml) · [independent check](review/auto/obj.linkage.ikea_tertial.json)
- [ ] [`obj.motor.cordless_drill`](../objects/motor/cordless_drill/object.yaml) · [independent check](review/auto/obj.motor.cordless_drill.json)
- [ ] [`obj.motor.hoverboard_hub_motor`](../objects/motor/hoverboard_hub_motor/object.yaml) · [independent check](review/auto/obj.motor.hoverboard_hub_motor.json)
- [ ] [`obj.motor.robot_vacuum_base`](../objects/motor/robot_vacuum_base/object.yaml) · [independent check](review/auto/obj.motor.robot_vacuum_base.json)
- [ ] [`obj.motor.scanner_carriage`](../objects/motor/scanner_carriage/object.yaml) · [independent check](review/auto/obj.motor.scanner_carriage.json)
- [ ] [`obj.motor.wiper_motor`](../objects/motor/wiper_motor/object.yaml) · [independent check](review/auto/obj.motor.wiper_motor.json)
- [ ] [`obj.shell.bicycle_helmet`](../objects/shell/bicycle_helmet/object.yaml) · [independent check](review/auto/obj.shell.bicycle_helmet.json)
- [ ] [`obj.shell.ikea_blanda`](../objects/shell/ikea_blanda/object.yaml) · [independent check](review/auto/obj.shell.ikea_blanda.json)
- [ ] [`obj.soft.eva_floor_tile`](../objects/soft/eva_floor_tile/object.yaml) · [independent check](review/auto/obj.soft.eva_floor_tile.json)
- [ ] [`obj.soft.tape_measure`](../objects/soft/tape_measure/object.yaml) · [independent check](review/auto/obj.soft.tape_measure.json)
- [ ] [`obj.structure.bicycle_frame`](../objects/structure/bicycle_frame/object.yaml) · [independent check](review/auto/obj.structure.bicycle_frame.json)
- [ ] [`obj.structure.camera_tripod`](../objects/structure/camera_tripod/object.yaml) · [independent check](review/auto/obj.structure.camera_tripod.json)
- [ ] [`obj.structure.ikea_lack`](../objects/structure/ikea_lack/object.yaml) · [independent check](review/auto/obj.structure.ikea_lack.json)
- [ ] [`obj.structure.ikea_raskog`](../objects/structure/ikea_raskog/object.yaml) · [independent check](review/auto/obj.structure.ikea_raskog.json)
- [ ] [`obj.structure.ikea_skadis`](../objects/structure/ikea_skadis/object.yaml) · [independent check](review/auto/obj.structure.ikea_skadis.json)
- [ ] [`obj.structure.pvc_pipe_32`](../objects/structure/pvc_pipe_32/object.yaml) · [independent check](review/auto/obj.structure.pvc_pipe_32.json)
- [ ] [`obj.structure.skateboard_deck`](../objects/structure/skateboard_deck/object.yaml) · [independent check](review/auto/obj.structure.skateboard_deck.json)
- [ ] [`obj.transmission.bicycle_brake_cable`](../objects/transmission/bicycle_brake_cable/object.yaml) · [independent check](review/auto/obj.transmission.bicycle_brake_cable.json)
- [ ] [`obj.transmission.bicycle_chain_sprocket`](../objects/transmission/bicycle_chain_sprocket/object.yaml) · [independent check](review/auto/obj.transmission.bicycle_chain_sprocket.json)
- [ ] [`obj.wheel.bicycle_wheel_622`](../objects/wheel/bicycle_wheel_622/object.yaml) · [independent check](review/auto/obj.wheel.bicycle_wheel_622.json)
- [ ] [`obj.wheel.ikea_rill`](../objects/wheel/ikea_rill/object.yaml) · [independent check](review/auto/obj.wheel.ikea_rill.json)
- [ ] [`obj.wheel.inline_84mm`](../objects/wheel/inline_84mm/object.yaml) · [independent check](review/auto/obj.wheel.inline_84mm.json)
- [ ] [`obj.wheel.skateboard_truck`](../objects/wheel/skateboard_truck/object.yaml) · [independent check](review/auto/obj.wheel.skateboard_truck.json)
