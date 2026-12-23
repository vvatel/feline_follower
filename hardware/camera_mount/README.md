# Camera mount

An adjustable, 3D-printed mount that holds the OV5647 camera on the front of the robot's top plate. The camera tilts from 5° up to 15° down and locks in place with two screws.

![Camera mount assembly](assembly.png)

**Status:** CAD finished, not printed yet.

**Original CAD:** [Onshape document](https://cad.onshape.com/documents/c55ab8c227b6c7b26a5d557d/w/f3f613f7bfa97e18ddcf88f4/e/655fd1bc239bf074a4481491?renderMode=0&uiState=6b2be3ce510253d03db0de03)

## Files

| File | Use |
|---|---|
| `camera_mount.step` | Both parts, assembled, for opening in other CAD programs |
| `mount_base.3mf` | Base, for printing |
| `camera_plate.3mf` | Camera plate, for printing |

## Printing

Both parts use PLA, 3 walls and 40% infill.

| Part | Size | Which way up |
|---|---|---|
| Mount base | 91 × 14 × 35 mm | Bar flat on the bed, ears up |
| Camera plate | 27 × 15 × 24 mm | Back edges of the cheeks on the bed, posts up |

The camera plate has a 21 mm bridge between its cheeks. Turn on supports if your printer struggles with bridges.

## Hardware

| Screw | Nut | Use |
|---|---|---|
| 2 × M3 × 12 mm | 2 × M3 | Base to the robot's top plate |
| 2 × M2 × 10 mm | 2 × M2 | Hinge |
| 2 × M2 × 10 mm | 2 × M2 | Tilt lock |
| 4 × M2 × 6 mm | None | Camera to the posts, threading into the plastic |

## Assembly

1. Screw the camera to the four posts with the M2 × 6 mm screws. Stop when they're snug, so the board doesn't bend.
2. Slide the camera plate between the base's ears, with the camera facing forward.
3. Put an M2 × 10 mm screw through the top hole on each side, from the outside. Add the nuts on the inside.
4. Do the same through each curved slot, leaving these two screws loose.
5. Bolt the base to the robot's top plate with the M3 screws, with the nuts underneath.
6. Tilt the camera to the angle you want, then tighten the slot screws.

## Fitting it to other hardware

These Onshape variables control the main sizes:

| Variable | Part | Value | Sets |
|---|---|---|---|
| `hole_span` | Base | 77 mm | Distance between the holes in the robot's top plate |
| `pivot_h` | Base | 28 mm | Hinge height above the top plate |
| `bar_t` | Base | 4 mm | Bar thickness |
| `ear_gap` | Base | 28 mm | Space between the ears |
| `ear_t` | Base | 4 mm | Ear thickness |
| `board_dx` | Camera plate | 21 mm | Camera hole spacing, side to side |
| `board_dz` | Camera plate | 13.5 mm | Camera hole spacing, up and down |
| `standoff` | Camera plate | 4 mm | Gap behind the camera board |

OV5647 boards vary between sellers, so measure yours before printing.
