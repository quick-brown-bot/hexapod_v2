# hexapod_v2 tibia v3 - closed shank with a shin plate

Replaces the open, two-strap `Tibia_v2` with a closed faceted shank that follows the look of cover v7. Proposal: not printed
or tested on the robot yet.

![before and after](Tibia_v3_compare.png)
![on one leg](Tibia_v3_leg.png)

## What stays the same
- Knee hinge (`HingeA_v3`, fused in as before), horn holes, knee axis and foot point. No change to the firmware or its settings.
- TPU boot (`foot/v2`) fits without changes. Its screw now goes through a round hole instead of the triangular window,
  so the 2 mm of play is gone. The boot sleeve is flush with the shank.
- Knee range: free from -70 to at least +130 deg from the assembly pose, first contact at the same angle as `Tibia_v2` (5 deg steps).

## What is new
- One closed shank instead of two thin straps, with three raked slots at the knee: same width, pitch and rake as in the cover,
  2 mm deep (cutting them through would add 7 g).
- A separate **shin plate** in the pale colour of the scales, with the same shadow line around it and its upper edge flush with the
  knee. Same filament and build sheet as the scales. Printed black it is quieter, but the legs merge into one dark mass.

## Print (6 of each, PETG or ASA)
PrusaSlicer 2.9.8, CORE One HF0.4, 0.20mm SPEED.

| File (`HexapodV2_Tibia_v3_...`) | Pose | Settings | Filament |
|---|---|---|---|
| `Shank` | on its side, like the old leg | 3 perimeters, 10 % infill, **organic supports, everywhere** | 41 g + about 8 g supports, 2 h 4 min |
| `ShinPlate` | seat face down | 3 perimeters, 8 % infill, no supports, 0.10 mm layers for smaller steps on the facets | 9 g, 29 min |

- Do not use "build plate only": the upper hinge ear needs the supports that stand between the ears.
- The side on the bed is rougher where the leg narrows. Print three shanks turned over, so that side can face the rear on every leg.
- Clear any support out of the two screw holes before assembly.
- The old leg (`hexapod_v2-Leg.stl`) is 46 g with 4 perimeters and 15 % infill; the new one is 50 g in total.

## Assembly
Two M3 inserts (4.0 mm holes, insert at most 4 mm long) in the shin plate. Screws from the inside of the leg: M3 x 10 at the knee end, M3 x 8 at the foot end.
Fit the plate before the boot. Use black screws.

**Test the first one:** hold the hinge and pull the foot sideways with a scale to 60 N (6 kg). Expect about 3 mm of bending and no
cracks at the boot step or at the roots of the hinge ears.

## Checked
- 1152 gait poses each in normal and terrain mode: no contact with cover v7. Neighbouring legs stay 51 mm apart, as before.
- No overlap between shank, plate and boot; both meshes are watertight.
- Reviewed by an engineering and an art reviewer. Computed at 60 N on the foot: 7 mm of bending in the leg
  plane (old leg 47), 2.6 mm sideways (old 10), highest stress 17 MPa, at the step above the boot (old 44).
- Not checked: a real part, repeated loading.

## Regenerate
Run `HexapodV2_Tibia_v3.FCMacro` in FreeCAD, or `TIB_OUT=<dir> FreeCADCmd HexapodV2_Tibia_v3.FCMacro`. It reads `HingeA_v3` and
`Tibia_v2` from `hexapod_v2.FCStd` and does not change that file.
