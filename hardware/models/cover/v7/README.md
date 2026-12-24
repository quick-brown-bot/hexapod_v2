# hexapod_v2 top cover v7 "Carapace"

Two overlapping pale scales over a dark band, a tucked-in head and a hidden fan. Replaces the box look of v5 / v6 and
fixes the faults found in the v6 and v7 reviews. Nothing has been printed yet. Sizes in mm, X forward / Y left / Z up.

![on the robot](Cover_v7_on_robot.png)
![exploded](Cover_v7_exploded.png)

## Print - no supports
STLs are in print orientation. PrusaSlicer 2.9.8, 0.20mm SPEED, HF0.4, Generic PETG (use PETG or ASA, not PLA; 4 perimeters
are stronger than the profile's default and take longer than shown).

| File (`HexapodV2_v7_...`) | Colour | Filament / time |
|---|---|---|
| `RearScale` | pale | 93 g / 2 h 21 min |
| `FrontScale` | pale | 90 g / 2 h 29 min |
| `Body` | dark | 38 g / 1 h 43 min |
| `Head` | dark | 35 g / 1 h 12 min |
| `Visor` + `EyeRing_x2` | gloss black, accent | 4 g / 11 min |
| `ElectronicsDeck` | black (it shows through the openings) | 114 g / 3 h 25 min |
| `FanMount`, `CameraMount` | black | 38 g / 1 h 41 min |
| `EndPanel_x2`, `SidePanel_FL_RR_x2`, `SidePanel_FR_RL_x2` | dark | 32 g / 1 h 38 min |
| `Deck_Spacer_x10` | any | as v5 |

If the six leg mounts are a bright colour, print or paint them charcoal: they outshine the eyes.
Same for pale chassis plates: blacken at least their edges. Use black screws in the boots. Print both scales on the same
sheet, their tops take its texture.

The underside of the head's chin is a steep overhang (about 73 deg) and may come out rough. Supports from the bed only cost about
1 g and 5 min there. The groove between the scales leaves 1.2 mm of wall: do not sand in it.

The deck is 244 x 201 mm and the body 243 x 212 mm: clean the bed well, there is no room for a wide brim.

## Cooling
- 40 x 40 x 10 mm 5 V fan (4-pin PWM) under the `FanMount` plate, above the Jetson. It is on the deck, so nothing is
  wired to the cover. Plug it into the Jetson's fan header so the Jetson sets the speed. Seal the plate to the front
  scale's ribs with 1 mm foam (ribs stop 1 mm above the plate).
- Air enters through the raked slots in the band (about 2000 mm2), crosses the boards and leaves through the rear-facing
  slot under the front scale (1071 mm2 clear; the fan bore is 1134 mm2).
- There is no temperature sensing on the ESP32 yet. Airflow was not simulated: run it under load with the fan on and off.

## Layout changes from v5 / v6
- **Jetson raised 13.8 mm:** plugs in its USB / HDMI / power edge can pass over the FR LegBoard with the cover off. Tall plugs
  may still meet the servo plugs of that board: use right-angle ones or try yours first. The FL RJ25 plug passes under the Jetson.
- **Measure your Jetson** before printing `FanMount`, `Head` and `FrontScale`: carrier underside to heatsink top may be at most
  31 mm (about 29 mm expected). Change `PLATE_Z0` and the head roof if it is taller.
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
- Fan mount: 4 x M3 x 8, camera mount: 2 x M3 x 8, both from under the deck - fit them before the deck goes on the robot.
- **Drill the 10 top-plate holes used by the deck to 3.4 mm** (modelled 3.0). Deck screws: M3 x 20 from below with **1.5 mm of washers
  (three standard M3) under each head**. Without them two tips end 1.6 mm under live servo pins of the FL and FR LegBoards.
  Trim solder tails there to 2 mm and check the gap by eye before power-up.
- End / side panels: M3 into the existing plate holes at (+/-119.5, +/-25) and (+/-49, +/-69; +/-74.5). Fit before the deck.
- Visor glues into the head from inside; eye rings press into the visor.

## Assembly order
1. Melt the inserts in; drill the top plate; fit the end and side panels.
2. Screw the boards to the deck first (`FanMount` later blocks two Jetson screws and one screw each on ML, FL, MR and FR).
3. `CameraMount`, then `FanMount`, from under the deck. Deck onto the robot.
4. Head and scales to the band, then the cover onto the magnets.

## Checked on the meshes
- No overlaps between parts, boards, plugs, fan and camera placeholders; the cover lifts straight up without contact.
- All six legs, driven by the real gait code with the default config at 75 and 100 mm body height: 1152 swing poses, no contact.
  Terrain mode lifts feet higher only where the body height leaves room for it (firmware from the same change).
- By hand (`pos` / `ik` commands) the **middle legs can still hit the band**: at coxa 40 deg with femur lift 55 deg, and at 45 deg
  with 45 deg. Body heights under 75 mm (`gait z_min_m`) also make them hit it while walking.

## Not checked
- Printed fit, strength of the loose band (flimsy until screwed to the scales), real cables (routes were checked in CAD with a 6 mm sleeve), Jetson / camera hole patterns (86 x 58 and 21 x 12.5 assumed).

## Regenerate
Needs the v5 macro and helpers in the parent folder. Run `HexapodV2_Cover_v7.FCMacro` in FreeCAD, or with `FreeCADCmd`.
