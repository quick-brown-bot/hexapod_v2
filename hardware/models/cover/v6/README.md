# hexapod_v2 top cover v6

v6 is v5 with its print and fit faults fixed. Board layout, magnets, cable routing and spacers are unchanged, so
[`../README.md`](../README.md) still applies except where this file differs. Sizes in mm, body frame X forward / Y left / Z up.

![v6 views](Cover_v6_views.png)

## Print (Prusa CORE One) - no supports, no filament change
STLs are already in print orientation. Figures: PrusaSlicer 2.9.8, 0.20mm SPEED, HF0.4 nozzle, Generic PLA.

| File | Size | Filament / time | On the bed |
|---|---|---|---|
| `HexapodV2_v6_Body.stl` (dark) | 244 x 211 x 53 | 118 g / 3 h 42 min | pod roofs |
| `HexapodV2_v6_Roof.stl` (light) | 226 x 131 x 24 | 82 g / 2 h 14 min | roof top |
| `HexapodV2_v6_Head.stl` (dark) | 69 x 89 x 63 | 35 g / 1 h 16 min | face; the 22 mm visor recess bridges |
| `HexapodV2_v6_ElectronicsDeck.stl` | 234 x 203 x 18 | 102 g / 2 h 43 min | underside |
| `HexapodV2_v6_Deck_Spacer_x10.stl` | 9 x 9 x 11.4 | print 10 | same part as v5 |

PETG is a better choice than PLA near the Jetson.

## Changes from v5
- **Split shell:** body and roof meet at z = 93 (pod roof height). The roof has a locating lip (0.3 clearance) and
  6 x M3 heat-set inserts; 6 x M3 x 8 screws go in from inside the body. The two colours are now separate parts.
- **Head:** nose widened to 88 mm, camera baseline 52 (was 64). The v5 camera pockets cut through both cheeks and the
  front. The seats are vertical, so the cameras look level; lens holes are flared.
- **Deck feet:** 1 mm bosses give the M3 x 3 inserts 3.2 mm of material (v5 had 2.2, so they hit the spacer keys).
  Still M3 x 18 from below.
- **Rear corners:** closed two see-through gaps beside the pods.
- **Roof:** slopes near 45 deg for printing, louvers moved into them, dorsal fin removed (it prevented flat printing).

## Jetson: header power only
The Jetson could not be moved: its USB / HDMI / power edge stays 3 mm from the FR LegBoard, so nothing plugs in there
once that board is fitted. Plan for:
- 5 V through the 40-pin header; a 12 x 5 mm deck slot at (45..57, 43..48) brings the feed up. Use a separate 5 V
  supply sized for the Jetson, not the logic SBEC.
- Wi-Fi and CSI cameras. Do first-time setup on the bench, or remove the FR LegBoard (4 screws).

## Checked (on the meshes)
- No overlap between the parts, or with the v5 board / plug / wire keep-out volumes.
- Legs clear at coxa -35 / 0 / +35 deg with femur lift 0 / 45 / 55 deg. The middle legs touch the pods at 60 deg, as in v5.

## Not checked - dry-fit first
- Nothing has been printed. Print the head and roof first: they are the quickest test of the new joints.
- Front-leg cable risers: the hull's front corners are 1-2 mm tighter than v5 near the top, and cables were not modelled.
- Jetson hole pattern (86 x 58) and connector positions are assumed, as in v5.

## Regenerate
Needs the v5 macro and its two helpers in the parent folder. Run `HexapodV2_Cover_v6.FCMacro` in FreeCAD to view the parts,
or with `FreeCADCmd` to rewrite the STLs and `hexapod_v2_cover_v6.FCStd` here (`COVER_OUT` changes the output folder).
