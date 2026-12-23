# hex_locomotion

## Role
Locomotion command and trajectory pipeline.

## Contents
- user_command.c
- gait_scheduler.c/.h
- swing_trajectory.c/.h
- whole_body_control.c/.h
- motion_math.h (shared clampf/fracf/quintic_smoothstep/cubic_smoothstep helpers)

## Responsibilities
- Poll and map controller input into user commands.
- Compute gait phase and leg support/swing states (`gait_scheduler.c`). Two
  patterns with fixed phase offsets: tripod (normal driving) and wave
  (`GAIT_WAVE`, diagonal pairs). The swing fraction S grows with commanded
  speed between `duty_factor_min` and `duty_factor_max` of the `gait`
  namespace. The pattern only changes while standing.
- Ramp the command and the step knob (stick: up in one cycle, down in half) and, after a stop, keep
  stepping until every foot is back in place. When disarmed, the body stops at
  once: feet in the air finish their step, planted feet stay. After arming
  again, every foot first steps back in place; only then does the stick count.
- The scheduler has to know when the feet are back: copy
  `swing_trajectory_t.feet_home` into `gait_scheduler_t.feet_home` before every
  `gait_scheduler_update()`, as `main.c` does.
- Generate foot trajectories (`swing_trajectory.c`), which keeps the state of
  each foot. Planted feet only follow one rigid-body motion about the body
  centre, so they do not drag, including on start, stop and reversal. A swing
  is a cubic from where the foot left the ground to its landing point, moving
  with the ground at both ends. Strides that would overstretch a leg are
  shortened. Terrain mode lifts feet up to 1.5x higher, less when the body is
  so low that the middle legs would reach the cover.
- Host test (no robot needed), from `firmware/mainboard`:
  `python -m pytest -q -p no:embedded --noconftest test/test_gait_ground_contact.py`
- Convert trajectories into per-leg joint commands.
