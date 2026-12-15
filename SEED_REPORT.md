# Seed report

Written by `scripts/review_pack.py`. Counts are per object, read from the build.

## Values by basis

| Object | manufacturer | standard | precedent | computed | inferred | unknown |
|---|---:|---:|---:|---:|---:|---:|
| `obj.bearing.ball_608` | 23 | 0 | 0 | 0 | 0 | 4 |
| `obj.enclosure.euro_crate_600x400x220` | 20 | 0 | 0 | 0 | 1 | 6 |
| `obj.enclosure.ikea_samla` | 10 | 0 | 0 | 0 | 0 | 15 |
| `obj.joint.action_camera_mount` | 2 | 0 | 10 | 0 | 0 | 5 |
| `obj.joint.butt_hinge` | 21 | 0 | 0 | 0 | 0 | 5 |
| `obj.joint.drawer_slide_400` | 15 | 0 | 0 | 0 | 0 | 4 |
| `obj.joint.ikea_snudda` | 10 | 0 | 1 | 0 | 0 | 9 |
| `obj.linkage.ikea_tertial` | 10 | 0 | 0 | 0 | 0 | 10 |
| `obj.motor.cordless_drill` | 15 | 0 | 1 | 0 | 1 | 4 |
| `obj.motor.hoverboard_hub_motor` | 0 | 0 | 6 | 0 | 6 | 10 |
| `obj.motor.robot_vacuum_base` | 20 | 0 | 0 | 0 | 0 | 5 |
| `obj.motor.scanner_carriage` | 6 | 0 | 0 | 0 | 0 | 6 |
| `obj.motor.wiper_motor` | 13 | 0 | 0 | 0 | 1 | 3 |
| `obj.shell.bicycle_helmet` | 13 | 3 | 2 | 0 | 0 | 5 |
| `obj.shell.ikea_blanda` | 9 | 0 | 0 | 0 | 0 | 3 |
| `obj.soft.eva_floor_tile` | 17 | 0 | 0 | 0 | 1 | 2 |
| `obj.soft.tape_measure` | 4 | 0 | 3 | 0 | 3 | 3 |
| `obj.structure.bicycle_frame` | 11 | 0 | 0 | 0 | 0 | 11 |
| `obj.structure.camera_tripod` | 7 | 1 | 0 | 0 | 4 | 7 |
| `obj.structure.ikea_lack` | 14 | 0 | 4 | 0 | 0 | 3 |
| `obj.structure.ikea_raskog` | 16 | 0 | 0 | 0 | 5 | 16 |
| `obj.structure.ikea_skadis` | 8 | 0 | 11 | 0 | 0 | 5 |
| `obj.structure.pvc_pipe_32` | 11 | 8 | 0 | 0 | 4 | 2 |
| `obj.structure.skateboard_deck` | 11 | 6 | 0 | 1 | 2 | 6 |
| `obj.transmission.bicycle_brake_cable` | 9 | 0 | 0 | 0 | 2 | 2 |
| `obj.transmission.bicycle_chain_sprocket` | 4 | 7 | 0 | 0 | 0 | 5 |
| `obj.wheel.bicycle_wheel_622` | 11 | 0 | 0 | 0 | 0 | 9 |
| `obj.wheel.ikea_rill` | 9 | 0 | 0 | 0 | 0 | 9 |
| `obj.wheel.inline_84mm` | 15 | 0 | 0 | 0 | 0 | 2 |
| `obj.wheel.skateboard_truck` | 3 | 0 | 0 | 0 | 20 | 4 |
| **Total** | **337** | **25** | **38** | **1** | **50** | **180** |

## Role claims

Passing claims are split by allowed use. A failed claim means a required check said no.

| Object | structural | light structural | envelope | not allowed | not evaluated | failed |
|---|---:|---:|---:|---:|---:|---:|
| `obj.bearing.ball_608` | 0 | 0 | 1 | 0 | 1 | 0 |
| `obj.enclosure.euro_crate_600x400x220` | 0 | 1 | 0 | 0 | 0 | 1 |
| `obj.enclosure.ikea_samla` | 0 | 0 | 0 | 0 | 1 | 0 |
| `obj.joint.action_camera_mount` | 0 | 0 | 1 | 0 | 0 | 1 |
| `obj.joint.butt_hinge` | 0 | 1 | 0 | 0 | 0 | 0 |
| `obj.joint.drawer_slide_400` | 0 | 0 | 1 | 0 | 3 | 0 |
| `obj.joint.ikea_snudda` | 0 | 1 | 0 | 0 | 4 | 0 |
| `obj.linkage.ikea_tertial` | 0 | 1 | 0 | 0 | 4 | 2 |
| `obj.motor.cordless_drill` | 0 | 0 | 2 | 0 | 0 | 0 |
| `obj.motor.hoverboard_hub_motor` | 0 | 0 | 2 | 0 | 2 | 1 |
| `obj.motor.robot_vacuum_base` | 0 | 0 | 1 | 0 | 0 | 1 |
| `obj.motor.scanner_carriage` | 0 | 0 | 0 | 0 | 2 | 1 |
| `obj.motor.wiper_motor` | 0 | 0 | 1 | 0 | 0 | 0 |
| `obj.shell.bicycle_helmet` | 0 | 1 | 0 | 0 | 0 | 0 |
| `obj.shell.ikea_blanda` | 0 | 1 | 0 | 0 | 1 | 1 |
| `obj.soft.eva_floor_tile` | 0 | 2 | 0 | 0 | 0 | 0 |
| `obj.soft.tape_measure` | 0 | 1 | 0 | 0 | 0 | 0 |
| `obj.structure.bicycle_frame` | 0 | 0 | 0 | 0 | 2 | 0 |
| `obj.structure.camera_tripod` | 0 | 1 | 1 | 0 | 0 | 2 |
| `obj.structure.ikea_lack` | 0 | 2 | 0 | 0 | 0 | 1 |
| `obj.structure.ikea_raskog` | 0 | 1 | 1 | 0 | 1 | 3 |
| `obj.structure.ikea_skadis` | 0 | 2 | 0 | 0 | 0 | 0 |
| `obj.structure.pvc_pipe_32` | 0 | 1 | 1 | 0 | 0 | 0 |
| `obj.structure.skateboard_deck` | 0 | 0 | 0 | 0 | 1 | 0 |
| `obj.transmission.bicycle_brake_cable` | 0 | 0 | 1 | 0 | 0 | 0 |
| `obj.transmission.bicycle_chain_sprocket` | 0 | 0 | 1 | 0 | 0 | 0 |
| `obj.wheel.bicycle_wheel_622` | 0 | 1 | 0 | 0 | 1 | 0 |
| `obj.wheel.ikea_rill` | 0 | 0 | 0 | 0 | 1 | 2 |
| `obj.wheel.inline_84mm` | 0 | 2 | 0 | 0 | 2 | 0 |
| `obj.wheel.skateboard_truck` | 0 | 0 | 2 | 0 | 2 | 1 |

## Unknowns, conflicts and blockers

### `obj.bearing.ball_608`

- Unknown: price, materials.inner_ring, materials.outer_ring, materials.balls.
- Conflict: ratings.basic_dynamic_rating_n uses 3297.0, another source says [3650.0].
- Conflict: ratings.limiting_speed_rpm uses 34000.0, another source says [47000.0].

### `obj.enclosure.euro_crate_600x400x220`

- Unknown: archetype_params.wall_mm, ports.rim.thickness_mm, ports.rim.depth_mm, ports.wall_long.thickness_mm, ports.wall_short.thickness_mm, ports.floor.thickness_mm.
- Conflict: properties.usable_height_in_stack_mm uses 203.0, another source says [204.0].

### `obj.enclosure.ikea_samla`

- Unknown: mass_g, archetype_params.base_length_mm, archetype_params.base_width_mm, archetype_params.inner_length_mm, archetype_params.inner_width_mm, archetype_params.inner_height_mm, archetype_params.wall_mm, ports.rim.thickness_mm, ports.rim.depth_mm, ports.wall_long.w_mm, ports.wall_long.h_mm, ports.wall_long.thickness_mm, ports.wall_short.w_mm, ports.wall_short.h_mm, ports.wall_short.thickness_mm.

### `obj.joint.action_camera_mount`

- Unknown: mass_g, ports.base_thread.length_mm, materials.prongs, materials.base, materials.screw.
- Conflict: archetype_params.prong_pitch_mm uses 6.2, another source says [6.5].
- Conflict: ports.prongs.pitch_mm uses 6.2, another source says [6.5].

### `obj.joint.butt_hinge`

- Unknown: price, ports.leaf_a_holes.screw, ports.leaf_a_holes.pitch_y_mm, ports.leaf_b_holes.screw, ports.leaf_b_holes.pitch_y_mm.

### `obj.joint.drawer_slide_400`

- Unknown: price, mass_g, ports.outer_slots.pitch_mm, materials.slide.

### `obj.joint.ikea_snudda`

- Unknown: mass_g, archetype_params.height_mm, ports.top_face.thickness_mm, ports.top_swivel_screws.screw, ports.top_swivel_screws.pitch_x_mm, ports.top_swivel_screws.pitch_y_mm, ports.base_bolt.designation, ports.base_bolt.length_mm, materials.base.

### `obj.linkage.ikea_tertial`

- Unknown: mass_g, archetype_params.arm_length_mm, archetype_params.bar_section_mm, ports.arm_pin.diameter_mm, ports.block_socket.diameter_mm, ports.wall_screws.screw, ports.wall_screws.pitch_x_mm, ports.wall_screws.pitch_y_mm, materials.springs, materials.base_pin.

### `obj.motor.cordless_drill`

- Unknown: price, ports.output_chuck.length_mm, ports.output_spindle.length_mm, materials.drill.

### `obj.motor.hoverboard_hub_motor`

- Unknown: mass_g, archetype_params.wheel_w_mm, archetype_params.axle_d_mm, archetype_params.axle_flat_mm, archetype_params.axle_length_mm, ports.axle.diameter_mm, ports.axle.length_mm, materials.hub_motor, materials.motor, materials.axle.
- Conflict: ratings.rated_torque_nm uses 2.5, another source says [8.0].
- Conflict: ratings.rated_speed_rpm uses 550.0, another source says [500.0].

### `obj.motor.robot_vacuum_base`

- Unknown: price, ports.faceplate_grid.rows, ports.faceplate_grid.cols, materials.base, materials.body.

### `obj.motor.scanner_carriage`

- Unknown: price, archetype_params.travel_mm, archetype_params.rod_d_mm, archetype_params.belt_w_mm, properties.motor_class, materials.axis.
- Blocker: geometry pending.

### `obj.motor.wiper_motor`

- Unknown: price, ports.mount_holes.length_mm, materials.motor.

### `obj.shell.bicycle_helmet`

- Unknown: ports.strap_left.thickness_mm, ports.strap_right.thickness_mm, ports.rim.perimeter_path, ports.rim.thickness_mm, materials.helmet.
- Conflict: archetype_params.width_mm uses [200.2, 228.5], another source says [165.0].
- Conflict: archetype_params.height_mm uses [150.1, 165.0], another source says [228.5].
- Conflict: envelope_mm.y uses [200.2, 228.5], another source says [165.0].
- Conflict: envelope_mm.z uses [150.1, 165.0], another source says [228.5].

### `obj.shell.ikea_blanda`

- Unknown: mass_g, archetype_params.thickness_mm, ports.rim.thickness_mm.

### `obj.soft.eva_floor_tile`

- Unknown: price, materials.border_strip.

### `obj.soft.tape_measure`

- Unknown: price, materials.tape, materials.case.

### `obj.structure.bicycle_frame`

- Unknown: price, archetype_params.top_tube_od_mm, archetype_params.down_tube_od_mm, ports.rear_dropouts.slot_w_mm, ports.seatpost_socket.depth_mm, ports.seat_tube_outside.wall_mm, ports.seat_tube_outside.length_mm, ports.down_tube.od_mm, ports.down_tube.wall_mm, ports.down_tube.length_mm, ports.bottom_bracket_thread.length_mm.

### `obj.structure.camera_tripod`

- Unknown: price, ports.top_camera_screw.length_mm, ports.top_head_stud.length_mm, ports.leg_tube.wall_mm, ports.leg_tube.length_mm, materials.column, materials.head.
- Conflict: ports.top_head_stud.designation uses 3/8-16 UNC, another source says ['1/4 inch'].

### `obj.structure.ikea_lack`

- Unknown: mass_g, ports.leg_screw.designation, ports.leg_screw.length_mm.

### `obj.structure.ikea_raskog`

- Unknown: mass_g, ports.rim_top_front.thickness_mm, ports.rim_top_front.depth_mm, ports.rim_top_back.thickness_mm, ports.rim_top_back.depth_mm, ports.mesh_top.wire_d_mm, ports.mesh_top.pitch_mm, ports.mesh_bottom.wire_d_mm, ports.mesh_bottom.pitch_mm, ports.upright_left.wall_mm, ports.upright_left.length_mm, ports.upright_right.wall_mm, ports.upright_right.length_mm, ports.caster_thread.designation, ports.caster_thread.length_mm, materials.casters.

### `obj.structure.ikea_skadis`

- Unknown: mass_g, ports.grid.rows, ports.grid.cols, ports.edge.depth_mm, materials.wall_rail.
- Conflict: archetype_params.thickness_mm uses 5.0, another source says [5.2, 3.0].
- Conflict: envelope_mm.z uses 5.0, another source says [5.2, 3.0].
- Conflict: ports.edge.thickness_mm uses 5.0, another source says [5.2, 3.0].

### `obj.structure.pvc_pipe_32`

- Unknown: price, mass_g.
- Conflict: archetype_params.fitting_od_mm uses 38.0, another source says [41.0].
- Conflict: components.fitting.mass_g uses 38.0, another source says [50.0].

### `obj.structure.skateboard_deck`

- Unknown: mass_g, archetype_params.thickness_mm, archetype_params.truck_hole_d_mm, ports.truck_front.screw, ports.truck_rear.screw, ports.face_top.thickness_mm.
- Conflict: archetype_params.truck_pitch_x_mm uses 53.5, another source says [53.98, 55.0].
- Conflict: archetype_params.truck_pitch_y_mm uses 41.3, another source says [42.0].
- Conflict: ports.truck_front.pitch_x_mm uses 53.5, another source says [53.98, 55.0].
- Conflict: ports.truck_front.pitch_y_mm uses 41.3, another source says [42.0].
- Conflict: ports.truck_rear.pitch_x_mm uses 53.5, another source says [53.98, 55.0].
- Conflict: ports.truck_rear.pitch_y_mm uses 41.3, another source says [42.0].

### `obj.transmission.bicycle_brake_cable`

- Unknown: price, mass_g.

### `obj.transmission.bicycle_chain_sprocket`

- Unknown: mass_g, ports.sprocket_bore.designation, ports.sprocket_bore.length_mm, materials.chain, materials.sprocket.

### `obj.wheel.bicycle_wheel_622`

- Unknown: price, mass_g, archetype_params.tyre_w_mm, archetype_params.outer_diameter_mm, archetype_params.axle_d_mm, ports.axle.axle_d_mm, materials.tire, materials.hub, materials.spokes.

### `obj.wheel.ikea_rill`

- Unknown: mass_g, archetype_params.wheel_w_mm, archetype_params.swivel_offset_mm, properties.swivel_stated, ports.plate.screw, ports.plate.count, ports.plate.pitch_x_mm, ports.plate.pitch_y_mm, materials.mount.

### `obj.wheel.inline_84mm`

- Unknown: ports.axle.hub_width_mm, materials.core.

### `obj.wheel.skateboard_truck`

- Unknown: mass_g, ports.baseplate_holes.screw, materials.baseplate, materials.hanger.
- Conflict: archetype_params.base_pitch_x_mm uses 53.5, another source says [53.98, 53.0, 55.0].
- Conflict: archetype_params.base_pitch_y_mm uses 41.3, another source says [43.0, 42.0].
- Conflict: ports.baseplate_holes.pitch_x_mm uses 53.5, another source says [53.98, 53.0, 55.0].
- Conflict: ports.baseplate_holes.pitch_y_mm uses 41.3, another source says [43.0, 42.0].
