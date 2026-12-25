# hexapod_v2 top cover v7 "Carapace"

Two overlapping pale scales over a dark band, a tucked-in head and a hidden fan. Replaces the box look of v5 / v6 and
fixes the faults found in the v6 and v7 reviews. Nothing has been printed yet. Sizes in mm, X forward / Y left / Z up.

![on the robot](Cover_v7_on_robot.png)
![exploded](Cover_v7_exploded.png)

The two pictures above predate the Jetson change; this is the current state (antenna length assumed, 195 mm):

![with antennas](Cover_v7_antennas.png)
![Jetson with plugs (red) on its stands (orange)](Jetson_layout.png)

## Print - no supports
STLs are in print orientation. PrusaSlicer 2.9.8, 0.20mm SPEED, HF0.4, Generic PETG (use PETG or ASA, not PLA; 4 perimeters
are stronger than the profile's default and take longer than shown).

| File (`HexapodV2_v7_...`) | Colour | Filament / time |
|---|---|---|
| `RearScale` | pale | 93 g / 2 h 21 min |
| `FrontScale` | pale | 92 g / 2 h 35 min |
| `Body` | dark | 38 g / 1 h 43 min |
| `Head` | dark | 35 g / 1 h 12 min |
| `Visor` + `EyeRing_x2` | gloss black, accent | 4 g / 11 min |
| `ElectronicsDeck` | black (it shows through the openings) | 111 g / 3 h 16 min |
| `CameraMount`, `AirBaffle`, `JetsonStand_x2` | black | on one plate with `Head`: 78 g / 2 h 37 min |
| `EndPanel_x2`, `SidePanel_FL_RR_x2`, `SidePanel_FR_RL_x2` | dark | 32 g / 1 h 38 min |
| `Deck_Spacer_x10` | any | as v5 |

If the six leg mounts are a bright colour, print or paint them charcoal: they outshine the eyes.
Same for pale chassis plates: blacken at least their edges. Use black screws in the boots. Print both scales on the same
sheet, their tops take its texture.

The underside of the head's chin is a steep overhang (about 73 deg) and may come out rough. Supports from the bed only cost about
1 g and 5 min there. The groove between the scales leaves 1.2 mm of wall: do not sand in it.

The deck is 244 x 201 mm and the body 243 x 212 mm: clean the bed well, there is no room for a wide brim.

## Cooling
- The Jetson's own fan does the work, no second fan. `AirBaffle` screws to the front scale and closes the space round the top of
  that fan (45 mm opening, 2.5 mm play per side; close it with a strip of soft foam). It separates fresh air from warm air.
- Air comes in through the rear-facing slot under the front scale, goes down through the fan and the heatsink and leaves through the
  raked slots in the band. If your fan blows upwards the same path works in reverse.
- 10 mm free above the fan (carrier underside to fan top taken as 40 mm). A slightly taller fan just
  stands higher in the baffle's opening.
- There is no temperature sensing on the ESP32 yet. Airflow was not simulated: run it under load with the fan on and off.

## Layout changes from v5 / v6
- **Jetson Nano on a JETSON-IO-BASE-A carrier, ports towards the head**, on two printed stands (`JetsonStand_x2`), underside at z 74.4.
  20 mm is free for the plugs, inside the head. The **micro-USB** plug does not fit with the cover on; all others do. Fan centre and
  screw holes (86 x 58) were read from photos, +/- 2 mm: hold the board on the stands before you fit the inserts.
- **Antennas:** two 6.8 mm holes for SMA sockets in the rear scale's top, beside the air slot. Nut outside, washer both sides. Their 15 cm
  leads leave the Jetson at the back and have about 5 cm to spare: lift the cover a little and unscrew them (or the sockets)
  before you take it away. They clear the legs while walking; hip angles from 70 deg up by hand commands can reach them.
- Each LegBoard also rests on three posts under its connector edge, clear of the solder pins.
- FL LegBoard moved (+11, -14), RR (0, +6), so the shell can taper.
- **Cameras** on `CameraMount` (deck), 44 mm baseline, M2 slots at 21 mm spacing, height adjustable. Lens centre z = 78.
- RJ25 cables from the MainBoard drop through its window and come up through a notch beside each LegBoard jack.

- **Leg cables:** front legs come in through an 18 mm opening in each front corner of the band, rear legs through the openings at the back (14 mm
  high), middle legs through the notch in the deck edge. Zip-tie slots sit just inside. Plugs go through one at a time, lying flat. The front
  openings were missing in the first v7 (v5 had them); the pictures above do not show them yet. Routing on the legs: `joint/v1`.

## Joints
- Scales to band: 8 x M3 x 8 from inside, inserts in the scales. Head to front scale: 4 x M3 x 8 from inside, inserts in the
  scale's blocks. The head's thinnest section is about 280 mm2, at its rear roof (v6 hung on a 0.5 x 0.4 mm edge).
- Cover to deck: the 4 magnet joints of v5 (epoxy the magnets). The band also rests on the deck's edge ribs (8 pads, 0.25 gap).
- Jetson stands: 8 x M3 x 8 (4 per stand), camera mount: 2 x M3 x 8, both from under the deck - fit them before the deck goes on the robot.
- **Drill the 10 top-plate holes used by the deck to 3.4 mm** (modelled 3.0). Deck screws: M3 x 20 from below with **1.5 mm of washers
  (three standard M3) under each head**. Without them two tips end 1.6 mm under live servo pins of the FL and FR LegBoards.
  Trim solder tails there to 2 mm and check the gap by eye before power-up.
- End / side panels: M3 into the existing plate holes at (+/-119.5, +/-25) and (+/-49, +/-69; +/-74.5). Fit before the deck.
- Jetson to its stands: 4 x M2.5 x 8 with inserts. Baffle to the front scale: 4 x M3 x 8 with inserts, before the head goes on.
- Visor glues into the head from inside; eye rings press into the visor.

## Assembly order
1. Melt the inserts in; drill the top plate; fit the end and side panels.
2. Screw the LegBoards and MainBoard to the deck first, the Jetson's carrier hangs over some of their screws.
3. `CameraMount` and the stands from under the deck, then the Jetson. Deck onto the robot.
4. Head and scales to the band, then the cover onto the magnets.

## Checked on the meshes
- No overlaps between parts, boards, Jetson, plugs (micro-USB apart) and antennas; the cover lifts straight up without contact.
  Tightest: carrier edge to the FL coxa servo plug 0.9 mm, to the FR and MR femur plugs 1.4 mm.
- All six legs, driven by the real gait code with the default config at 75 and 100 mm body height: 1152 swing poses, no contact.
  Terrain mode lifts feet higher only where the body height leaves room for it (firmware from the same change).
- By hand (`pos` / `ik` commands) the **middle legs can still hit the band**: at coxa 40 deg with femur lift 55 deg, and at 45 deg
  with 45 deg. Body heights under 75 mm (`gait z_min_m`) also make them hit it while walking.

## Not checked
- Printed fit, strength of the loose band (flimsy until screwed to the scales), real cables (routes were checked in CAD with a 6 mm sleeve), camera hole pattern (21 x 12.5 assumed), the exact place of the Jetson's fan and holes.

## Regenerate
Needs the v5 macro and helpers in the parent folder. Run `HexapodV2_Cover_v7.FCMacro` in FreeCAD, or with `FreeCADCmd`.
