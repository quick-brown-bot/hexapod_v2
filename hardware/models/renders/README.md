# Cinematic renders

![hexapod v2](hexapod_v2_cinematic.png)

Path-traced stills with [Mitsuba 3](https://github.com/mitsuba-renderer/mitsuba3), no Blender. Needs an NVIDIA GPU (OptiX),
`uv` and FreeCAD. `uv run` fetches the Python packages on first use. Intermediate files go to `cache/` (not committed).

Run from this folder:

1. Export the meshes (again only when the models change):
   `flatpak run --filesystem="$(realpath ..)" --command=FreeCADCmd org.freecad.FreeCAD "$PWD/export_meshes.py" </dev/null`
2. Render: `uv run shot.py shot 1600 128` (preview) or `uv run shot.py shot 3840 512` (4K). Arguments: name, width, samples.
3. Grade: `uv run grade.py shot` writes `cache/shot.png`. The optional second argument is exposure (default 1.15).

## What to change in `shot.py`
- `CAM`, `TGT`, `FOV`: camera position, target (mm, robot frame: X forward, Y left, Z up) and horizontal angle.
- `SUN_AZ`, `SUN_EL`: sun direction; `fill`: the soft front light.
- `GAIT`: per leg coxa yaw (deg), foot reach (mm) and lift (mm); joint angles come from IK. `BODY_LIFT`, `PITCH`: body pose.
- `MAT`: colours and wear.

## Limits
- Poses are not checked for collisions and do not come from the firmware gait code.
- Leg dimensions are copied from `../cover/HexapodV2_Assemble.FCMacro`: update `COXA`, `FEM`, `TIB` and `MOUNT` if they change.
- The eye rings are modelled in `shot.py`. Haze, bloom and grain are added in `grade.py`.
