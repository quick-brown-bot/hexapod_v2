# hexapod_v2 top cover (v5) + electronics deck

Generated in FreeCAD from the parts in `../hexapod_v2.FCStd`. All sizes in mm, body frame X forward / Y left / Z up,
top-plate surface at Z = 40.

## Print (Prusa CORE One, 250 x 220 x 270)
| File | Size | Notes |
|---|---|---|
| `HexapodV2_Cover_Shell.stl` | 244 x 211 x 83 | prints open side down (small supports under the 4 magnet bosses); filament change at **55.5 mm** for the two-tone look (dark below, white above) |
| `HexapodV2_Cover_Head.stl` | 80 x 88 x 57 | prints open side down (roof is an 80 mm bridge); filament change at **44.3 mm** |
| `HexapodV2_ElectronicsDeck.stl` | 234 x 203 x 18 | flat underside down, no supports; all board standoffs are part of it |
| `HexapodV2_Deck_Spacer_x10.stl` | 9 x 9 x 11.4 | print 10 |

The LegBoard trays are gone (boards screw straight onto deck standoffs) - delete any old `HexapodV2_LegBoard_Tray_*.stl`.

## Layout
Board geometry (outline, holes, connectors) is taken from `hardware/mainboard` and `hardware/legboard` `.kicad_pcb`.
- Centre corridor: Jetson Nano (front, ~30 mm inside the head), MainBoard lengthwise behind it, ESP32 up, on 4 x 15 mm
  standoffs under 4 of its 10 edge holes (rear corners + the two front holes at 13.2 / -6.8 mm, clear of the deck screws).
  Its 4 end RJ25 jacks face inward under the board - those cables drop through the deck window under it; J3/J4 face the left pod.
- Side pods: 6 LegBoards flat on 4 mm standoffs (2 corner + 2 middle holes; the hole by the coxa header is left free -
  a screw head there would foul the coxa plug). Each board is above its own leg.
  - Rear boards: headers to the rear (rear culverts). Middle + front boards: headers forward (next to the leg / front culverts).
  - RJ25 faces the corridor on RR, ML, FL; the pod wall on RL, MR, FR (those boards sit 12 mm inboard to leave plug room).
  - PCB gaps: 6.0 mm rear-middle, 5.1 mm middle-front - the power wires leave the screw terminal towards the gap and turn
    down into a deck slot within ~5 mm. Use flexible (silicone) wire.
- Cameras: 2 ports in the head, 64 mm baseline, pockets for 25 x 24 mm modules (RPi-cam style).

## Quick release
The deck bolts to the top plate through 10 separate spacers (10.6 mm tube + 0.8 mm key into a recess under the deck): an
M3 x 18 from **under** the 4 mm top slab, through the spacer, into an M3 x 3 heat-set insert pressed flush into the deck top.
Nothing sticks up, so four of these points sit under LegBoards (RL, MR, FR x2) - fit the deck before the boards.
Nothing mounts to the cover; it lifts straight off.
The cover itself is fully tool-free: **4 magnet joints** (2 front, 2 rear), each one 10 x 4 x 3 mm block magnet in a deck
tower + one in the matching shell boss.
- Rear: bosses grow out of the rear wall at (-112, +25 / -23). Front: pillars from the hull roof at (100, +/-50.5), beside
  the head and inboard of the front-leg cable risers (bundle passes >= 1.5 mm away).
- Locating: the shell boss has a 13 x 7 x 1.2 mm chamfered nub (magnet flush in it) that drops into a 13.5 x 7.5 x 1.0 mm
  lead-in recess in the tower (magnet flush in its floor) - 0.25 mm side play, magnets end up 0.3 mm apart.
- Pockets are 10.3 x 4.3 x 3.2 mm, 10 x 4 face = pole face. Glue in with CA / epoxy and **check polarity**: fit all deck
  magnets first, then let each shell magnet snap onto its partner (with a scrap of tape between), glue and seat the cover.
- If your magnets are magnetised through the 4 mm side instead, set `MAG_W, MAG_T = 3.0, 4.0` in the macro and regenerate.
- The shell bosses' undersides are overhangs when printing open side down - add a small support under each (4).
- Head: screwed to the shell from inside (2 x M3 into inserts), top tongue locates it.

## Cable management
- Culverts: front legs come up through the front leg notches into the cover's front corners; middle legs through a
  9 x 20 mm notch in the pod-floor edge right beside the femur/tibia headers; rear legs through openings (octagon
  bezel) in the pod rear ends. Flat zip-tie slot pairs in the deck at the rear and front culverts (nothing sticks up into the cable path).
- Power-wire drop slots at every LegBoard power terminal (wires leave sideways, then drop to the power board).
- Checked: vertical plugs + cable bend clear the pod roof; power wires clear the neighbouring board's plugs;
  RJ25 plugs clear the Jetson / MainBoard / walls.
- Servo cable (270 mm from the servo case, 45 mm slack for joint motion included) - worst case front-left tibia
  255 mm (15 mm spare); all others 22-73 mm spare. Route the front-left tibia lead tight.

## Cooling
Intake grilles low in the pod walls, exhaust high (roof grilles, side louvers, head top) + **40x40x10 5 V exhaust fan**
in the roof above the Jetson (M3, 32 mm pattern). Estimated internal rise at 15 W: ~26 K passive, ~5-11 K with the fan.

## Hardware
8 x 10x4x3 mm block magnet; M3 heat-set inserts: 24 LegBoard + 4 MainBoard standoffs, 10 short (M3 x 3) in the deck feet, 2 head;
28 x M3 x 6 (boards), 4 x M2.5 inserts
(Jetson), 10 x M3 x 18 deck screws (from below), 4 x M3 fan screws, 1 x 40 mm 5 V fan + connector.

## Checked (FreeCAD, against the full assembly)
- Legs clear for coxa +/-35 deg and femur lift up to 45 deg (60 deg touches the pods on the middle legs - keep gait lift <= ~55 deg).
- All boards fit with clearance; cover lift-off path clear.

## To verify before printing
- Jetson mounting-hole pattern assumed 86 x 58 (dev kit) - measure your board.
- FL's RJ25 plug points at the Jetson's rear-left corner and reaches ~1.5 mm over the carrier's edge, just above the PCB - check against your Jetson's connectors there.

## Regenerate / edit
Keep the four macros together and run in FreeCAD:
- `HexapodV2_Cover_v5.FCMacro` - cover, head, deck with board standoffs (parameters at the top).
- `HexapodV2_Carapace.FCMacro`, `HexapodV2_Shells.FCMacro` - detail helpers it loads.
- `HexapodV2_Assemble.FCMacro` - full robot assembly from `../hexapod_v2.FCStd` with the legs of `../joint/v1`, `../tibia/v3` and
  `../foot/v2` (writes `../hexapod_v2_assembly.FCStd`). Run it in the GUI, or the colours are lost.

Note: `hexapod_v2_assembly.FCStd` / `hexapod_v2_cover_v5.FCStd` were saved with a newer FreeCAD than 1.1 - if they
don't open cleanly, run the macros instead.

`HexapodV2_LegBoard_Tray_x6.stl` and `HexapodV2_Cover_v4.FCMacro` / `hexapod_v2_cover_v4.FCStd` are superseded by v5.
