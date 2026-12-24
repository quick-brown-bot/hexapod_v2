# hexapod_v2 joint v1: ball bearing on the free side of every leg joint

Fixes the hinge screws that work loose. **Not printed or tested yet.** The servo-horn side is unchanged.

![cut, one leg, test piece](Joint_v1.png)

## Why the old joint came apart
On the free side an M3 screw was the hinge pin and went into a 2.5 mm plastic wall with a 3.0 mm hole. The servo touches the back of
that wall, so there is no room for a nut. The turning joint worked the screw loose.

## How the new one works
From the servo outwards: brass insert (in the femur wall or the top plate) - 2 washers - inner ring of the bearing - screw head.
Tightening the screw clamps only metal, so it can be tight and the joint still turns freely. The arm turns on the outer ring.
A 0.8 mm lip on the inside of the arm stops the arm from coming off over the bearing.

## Parts for 6 legs (18 joints)
| Part | Need | Notes |
|---|---|---|
| Bearing 693ZZ, 3 x 8 x 4 | 18 | |
| Washer M3, 6 mm outside, 0.5 mm thick (DIN 433) | 36 | two per joint. Not the common 7 mm ones: they rub on the arm |
| Socket head screw M3 x 8 (DIN 912) | 18 | not longer: the tip would reach the servo |
| Heat-set insert M3, **3 mm long** | 18 | not 4 mm: the wall is 3.5 mm |
| Loctite 243 | a drop each | keep it off the plastic |

| Print | Need | Replaces |
|---|---|---|
| `HingeA_v4` | 12 | `HingeA_v3` at coxa and femur |
| `Femur_v3` | 6 | `Femur_v2` (wall 1 mm thicker at the two pivots, cable channel on top) |
| `FemurCover` | 6 | new, hides the servo leads. Pale, like the shin plate |
| `Tibia_v3_Shank_bearing` | 6 | the shank in `tibia/v3` |
| `TestPiece` | 1 | print first |

The body top plate stays: drill its six coxa pivot holes from 3 to 4 mm.

## Servo leads
![cover on, cover off, front opening](Cable_cover.png)

- **Knee lead:** out of the slot at the knee end, through the channel on top of the femur (2 mm deep), out at the hip.
- **Femur lead:** out of the slot at the hip end, up behind the cover. Both leave through the same window in the cover.
- **From there to the shell:** the only loose part, both leads in one soft black braided sleeve, 6 mm at most. The way changes by
  30 to 37 mm while the leg moves. Zip-tie it to the deck, just inside the opening, **with the leg raised as far as it goes and turned to
  the side**, plus about 10 mm. Then try the whole travel by hand: the sleeve must not pull tight or get caught in the hinge.
- Put a small zip tie round both leads just inside the window of the cover, so that a pull does not reach the servos.
- **Coxa lead:** does not move. Up along the edge of the top plate and through the same opening.
- Leads of 300 mm are long enough for every leg; the front right knee has about 25 mm to spare. 270 mm is too short there.

`FemurCover`: print on its side (as in the STL), no supports, PETG, 3 perimeters, 8 g, 23 min. Lay the lead in, hook the cover under the slot at
one end, press it over the other end, then one M3 x 6 countersunk screw (DIN 7991) into an M3 insert, at most 4 mm long, on top of the femur.
The lead goes in from above, so its plug never has to pass through a hole.

## Test piece
Print it in the same material and the same way up as the arm. Bores are 7.95 / 8.05 / 8.15 mm (1 / 2 / 3 notches). The bearing should need
firm thumb pressure or a vice and must still spin freely. The parts use 8.05: if another one fits better, change `FIT` in the macro.
The shank prints lying on its side and the hinge may not, so the best bore can differ. The fourth hole is for trying an insert.

## Assembly
1. Melt the insert in from the servo side until it is level with the **outer** face of the wall. Nothing may stick out on either side.
2. Press the bearing into the arm from outside, down to the lip. Push on the outer ring only.
3. Fit the servo and the horn side as before.
4. Put the two washers between wall and arm (a dab of grease holds them), then the screw with Loctite. Tighten until snug.
5. Turn the joint by hand. It should move freely with no side play. If it binds, a washer is off centre.

## Checked in CAD
- Bearing, washers, insert and screw touch nothing they should not. The coxa screw heads stay 2.6 mm below the electronics deck.
- Joint travel is the same as with the old parts (10 deg steps, middle left leg).
- Cable cover: no contact with the leg over the travel used in gait (knee free to +120 deg, hip to +100 deg from the assembly pose), 2304 gait
  poses against cover v7 without contact. 2.5 mm of wall stays under the channel, as much as the back wall has.
- Not checked: how the loose loop bends, the snap fit of the cover, strength, print quality, the real servo case (modelled as a box).

## Regenerate
`JOINT_OUT=<dir> FreeCADCmd HexapodV2_Joint_v1.FCMacro`. Reads `hexapod_v2.FCStd` and `tibia/v3`, changes neither.
