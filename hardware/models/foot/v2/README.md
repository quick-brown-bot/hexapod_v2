# hexapod_v2 foot v2 - TPU boot

Fits the legs as they are now (`Tibia_v2`): no drilling, no reprinting. Not printed or tested on the robot yet.

![boot on the leg, and a section with the floor](Foot_v2.png)

## Why the feet slipped
- The first boot in `hexapod_v2.FCStd` (`TheBoots`) is a 10 mm cap with about 1 mm of TPU under the tip. The blade tapers
  towards the floor, so nothing stops the cap from sliding off.
- The floor meets the blade 0 to 40 deg off its axis, so the leg stood on a hard, narrow edge.
- The gait dragged planted feet when turning, starting and stopping, and the hip positions in the firmware did not match the
  robot. Fixed in `firmware/mainboard`, see the settings below.

## Design
- 18 mm TPU ball, tapering into the sleeve. About 4.5 to 8 mm of TPU between the blade and the floor,
  depending on how the leg leans.
- 45 mm sleeve, held by one **M3 x 30 screw with a nyloc nut** through the triangular window already in the leg. If the boot is
  pulled 2 mm the screw jams in the narrowing window. Put an **M3 washer (7 mm) on each side** and
  tighten only until the TPU starts to bulge. Expect up to 2 mm of play before the screw takes the pull.

## Print (6 pieces)
TPU 95A or softer, `Generic FLEX @COREONE`, 0.20 mm, 3 perimeters, 15 % gyroid, 4 mm brim, no supports, opening on the bed.
About 6.8 g and 46 min each. PrusaSlicer has no CORE One FLEX profile for the HF0.4 nozzle: these figures are for the plain
0.4 nozzle. Print one first and check the fit; change `FIT` (0.10) in the macro if needed. Dry the TPU.

## Settings on the robot
New firmware defaults do **not** replace values already stored on the robot. Check with `get`, then `setpersist`, then reboot.

| Namespace | Values |
|---|---|
| `leg_geom` | `leg0_mount_x 0.1087`, `leg0_mount_y 0.0637`; `leg1` 0, 0.067; `leg2` -0.1087, 0.0637; `leg3` 0.1087, -0.0637; `leg4` 0, -0.067; `leg5` -0.1087, -0.0637 |
| `leg_geom`, **only with the boots on** | `leg0_len_tibia 0.131` ... `leg5_len_tibia 0.131` (0.127 without) |
| `gait` | `cycle_time_s 0.5`, `duty_factor_min 0.25`, `z_min_m -0.075` |

The contact point moves from 127 to 131 mm below the knee. With the old value the ball creeps about 1.7 mm over a 50 mm outward
sweep, with 0.131 about 0.1 mm.

If it still slips on a smooth floor, pull one loaded foot sideways with a scale and compare with softer TPU (85A).

## Regenerate
Run `HexapodV2_Foot_v2.FCMacro` in FreeCAD, or `FOOT_OUT=<dir> FreeCADCmd HexapodV2_Foot_v2.FCMacro`.
