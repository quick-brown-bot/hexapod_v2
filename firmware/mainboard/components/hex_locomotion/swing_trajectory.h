#ifndef SWING_TRAJECTORY_H
#define SWING_TRAJECTORY_H

#include <stdbool.h>
#include <stdint.h>
#include "gait_scheduler.h" // for leg_state_t and NUM_LEGS

typedef struct {
    // Body frame (right-handed): X forward, Y left, Z up.
    // z is absolute height above reference plane (e.g., ground). Lower foot = smaller z.
    float x;
    float y;
    float z; // Z up
} foot_position_t;

typedef struct {
    foot_position_t desired_positions[NUM_LEGS];
    float step_length;
    float clearance_height;
    // Scaling from normalized pose commands (-1..+1) to meters
    // TODO: Consider exposing these via config or a calibration struct
    //       so they can be tuned without recompiling.
    float y_range_m;   // maps y_offset: -1..+1 -> +/- y_range_m
    // Absolute body height limits (meters) for safe mapping of z_target
    // For Z up convention: z_min_m < z_max_m, both positive heights.
    // Foot target heights should stay within [z_min_m, z_max_m].
    float z_min_m;     // minimum allowed foot height (closest to ground)
    float z_max_m;     // maximum allowed foot height (lift limit)
    float max_yaw_per_cycle_rad;
    float turn_direction;
    // Where each foot really is, in the body frame without the static y_offset
    // shift. Planted feet are only ever moved by the motion of the body.
    struct {
        float x, y;
        bool swinging;
        bool armed;           // has left its last swing window, may step again
        float tau;            // swing progress 0..1
        float span;           // gait phase this swing takes
        float phase;          // leg phase at the last update
        float x1, y1;         // landing point
        float dx1, dy1;       // ground motion there, per unit of phase
        bool land_fixed;      // disarmed during this swing: keep the landing point
        float lift;           // height of this swing
        float x0, y0;         // lift-off point
        float vx0, vy0;       // velocity at lift-off, per unit of tau
    } feet[NUM_LEGS];
    bool feet_valid;          // false until the first update places the feet
    bool feet_home;           // output: every foot is down and in its neutral place
} swing_trajectory_t;

void swing_trajectory_init(swing_trajectory_t *trajectory, float step_length, float clearance_height);
// Advance the feet by one scheduler step and write desired_positions. Call once
// after every gait_scheduler_update().
// - Planted feet follow one rigid-body motion shared by all legs, so none is
//   dragged, whatever the command does (start, stop, reversal, gait change).
// - A swinging foot goes from where it lifted to where it will be needed. Its
//   end velocities match the ground, on a cubic path with a sine lift.
// TODO: Add terrain-dependent clearance shaping.
void swing_trajectory_generate(swing_trajectory_t *trajectory, const gait_scheduler_t *scheduler, const user_command_t *cmd);

#endif // SWING_TRAJECTORY_H
