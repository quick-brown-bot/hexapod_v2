#ifndef GAIT_SCHEDULER_H
#define GAIT_SCHEDULER_H

#include <stdbool.h>
#include <stdint.h>
#include "user_command.h"

#define NUM_LEGS 6

typedef enum {
    LEG_SUPPORT,
    LEG_SWING
} leg_state_t;

typedef struct {
    // Scheduled state per leg. What a foot is really doing (e.g. a leg that
    // skips its step because it is already in place) is in swing_trajectory_t.
    leg_state_t leg_states[NUM_LEGS];
    float cycle_time;
    float phase;
    // Bounds of the swing fraction (duty factor), copied from
    // gait_config_t at init; see config_ns_gait_api.h for the derivation.
    float duty_factor_min;
    float duty_factor_max;
    // Outputs, recomputed every gait_scheduler_update():
    float duty_factor;                 // S: current swing fraction, 0 < S < 1
    float leg_phase_offsets[NUM_LEGS]; // per-leg phase offset in [0,1)
    float phase_step;                  // phase advanced by this update
    // Ramped motion command (normalized). Everything that moves the body uses
    // these, not the raw stick, so starts, stops and reversals stay smooth.
    float vx, vy, wz;
    float step_scale;                  // ramped step knob, 0..1
    // > 0 while the legs still have to step: phase left to run after the motion
    // stopped. Ends early once feet_home. 0 = standing still.
    float settle_phase;
    bool allow_new_steps;              // false while disarmed
    bool homing;                       // re-armed: feet go home before the stick counts
    // Input: every foot is down and in its neutral place. Copy it from
    // swing_trajectory_t.feet_home before each update.
    bool feet_home;
    bool wave;                         // wave pattern active (else tripod)
} gait_scheduler_t;

void gait_scheduler_init(gait_scheduler_t *scheduler, float cycle_time);
// Advance the gait by dt: ramp the command, pick pattern and swing fraction,
// update phase and leg states.
void gait_scheduler_update(gait_scheduler_t *scheduler, float dt, const user_command_t *cmd);

#endif // GAIT_SCHEDULER_H
