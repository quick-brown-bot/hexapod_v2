# Cinematic renders

![hexapod v2](hexapod_v2_cinematic.png)

Path-traced stills and a short film with [Mitsuba 3](https://github.com/mitsuba-renderer/mitsuba3), no Blender. Needs an NVIDIA GPU (OptiX),
`uv` and FreeCAD. `uv run` fetches the Python packages on first use. Intermediate files go to `cache/` (not committed).

Run from this folder:

1. Export the meshes (again only when the models change):
   `flatpak run --filesystem="$(realpath ..)" --command=FreeCADCmd org.freecad.FreeCAD "$PWD/export_meshes.py" </dev/null`
2. Render: `uv run shot.py shot 1600 128` (preview) or `uv run shot.py shot 3840 512` (4K). Arguments: name, width, samples.
3. Grade: `uv run grade.py shot` writes `cache/shot.png`. The optional second argument is exposure (default 1.15).

## Film
`./film.sh` renders the film "Kiełek" (The Sprout) to `kielek.mp4`: 1920 x 804, 24 fps, about 39 s. Needs step 1 above, ffmpeg and
the Lato font. Expect about 20 minutes on an RTX 4090 and up to 21 GB of GPU memory (lower `-P3` in `film.sh` to use less).
Finished frames in `cache/film/` are kept: delete a shot's folder after changing it. One test frame:
`uv run film.py s4 960 50 60 61` (shot, width, samples, first frame, end frame).

| Shot | What happens |
|---|---|
| s1 | The robot walks alone past ruined towers and puddles |
| s2 | Close on the legs stepping through water |
| s3 | From the front: it stops, blinks and looks down |
| s4 | A sprout in focus, the robot coming closer behind it |
| s5 | It stands over the sprout and crouches |
| s6 | A dust storm rises, the robot stays as a shelter; title |

- `filmplan.py`: storyboard - gait, poses, cameras, eyes, haze over time, ruins and puddles.
- `film.py`: builds the world and renders one shot. Haze is computed per camera ray here, not in `grade.py`.
- `soundtrack.py`: synthesised wind, servos, steps and music, timed from `filmplan.py`.
- `scene.py`: materials, robot meshes, leg IK, terrain and sky, shared with `shot.py`.

## What to change in `shot.py`
- `CAM`, `TGT`, `FOV`: camera position, target (mm, robot frame: X forward, Y left, Z up) and horizontal angle.
- `SUN_AZ`, `SUN_EL`: sun direction; `fill`: the soft front light.
- `GAIT`: per leg coxa yaw (deg), foot reach (mm) and lift (mm); joint angles come from IK. `BODY_LIFT`, `PITCH`: body pose.
- `MAT` (in `scene.py`): colours and wear.

## Limits
- Poses are not checked for collisions and do not come from the firmware gait code.
- Leg dimensions are copied from `../cover/HexapodV2_Assemble.FCMacro`: update `COXA`, `FEM`, `TIB` and `MOUNT` in `scene.py`
  (and `MOUNT` in `filmplan.py`) if they change.
- The eye rings are modelled in `scene.py`. For stills, haze is added in `grade.py`; bloom and grain always are.
