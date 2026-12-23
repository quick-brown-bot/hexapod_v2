#include "swing_trajectory.h"
#include "gait_scheduler.h"
#include "motion_math.h"
#include <math.h>
#include <stdbool.h>
#include <assert.h>
#include <stddef.h>
#include "robot_config.h"

// A foot this close to neutral counts as being there.
static const float kInPlace = 0.001f;

void swing_trajectory_init(swing_trajectory_t *trajectory, float step_length, float clearance_height) {
    trajectory->step_length = step_length;
    trajectory->clearance_height = clearance_height;
    trajectory->y_range_m = 0.05f; // +/-5 cm lateral
    trajectory->z_min_m = -0.075f;  // min body height
    trajectory->z_max_m = -0.15f;   // 15 cm max body height
    trajectory->max_yaw_per_cycle_rad = 0.4f;
    trajectory->turn_direction = 1.0f;
    trajectory->feet_valid = false;
    trajectory->feet_home = true;
    for (int i = 0; i < NUM_LEGS; ++i) {
        trajectory->desired_positions[i].x = 0.0f;
        trajectory->desired_positions[i].y = 0.0f;
        trajectory->desired_positions[i].z = 0.0f;
    }
}

// Planar body motion over one support phase, as seen by the feet: positive u
// moves a foot forward along the step, support runs u from +1/2 to -1/2.
typedef struct {
    float lx, ly; // step displacement (m)
    float yaw;    // turn about the body centre (rad)
} stride_t;

// Move a point along the stride by u. This integrates the turn and the step
// together, so every foot stays on the same rigid-body motion.
static void stride_move(const stride_t *m, float u, float *x, float *y) {
    float theta = u * m->yaw;
    float ct = cosf(theta), st = sinf(theta);
    float sinc, cosc;
    if (fabsf(theta) > 1e-3f) {
        sinc = st / theta;
        cosc = (1.0f - ct) / theta;
    } else {
        sinc = 1.0f;
        cosc = 0.5f * theta;
    }
    float dx = u * m->lx, dy = u * m->ly;
    float px = *x, py = *y;
    *x = ct * px - st * py + sinc * dx - cosc * dy;
    *y = st * px + ct * py + cosc * dx + sinc * dy;
}

// d(foot)/du of the same motion at a given point.
static void stride_rate(const stride_t *m, float x, float y, float *vx, float *vy) {
    *vx = m->lx - m->yaw * y;
    *vy = m->ly + m->yaw * x;
}

static bool stride_in_reach(const stride_t *m, const float *nx, const float *ny, float body_z) {
    // A steady support phase ends at 0.5, but the first one after a restart or
    // reversal can run almost twice as far.
    const float kStrideEnd = 0.95f;
    const float kMaxStretch = 0.985f; // of a straight leg
    for (int i = 0; i < NUM_LEGS; ++i) {
        float bx, by, bz, yaw;
        robot_config_get_base_pose(i, &bx, &by, &bz, &yaw);
        leg_handle_t leg = robot_config_get_leg(i);
        if (!leg) {
            continue; // whole_body_control reports missing geometry
        }
        float full = kMaxStretch * (leg->len_femur + leg->len_tibia);
        for (int end = -1; end <= 1; end += 2) {
            float x = nx[i], y = ny[i];
            stride_move(m, end * kStrideEnd, &x, &y);
            if (hypotf(hypotf(x - bx, y - by) - leg->len_coxa, body_z) > full) {
                return false;
            }
        }
    }
    return true;
}

void swing_trajectory_generate(swing_trajectory_t *trajectory, const gait_scheduler_t *scheduler, const user_command_t *cmd) {
    assert(trajectory != NULL);
    assert(scheduler != NULL);
    assert(cmd != NULL);

    float scale = scheduler->step_scale;
    // Map normalized pose to meters (Z UP): z_target in [-1,1] -> [z_min_m, z_max_m]
    float z_n = clampf(cmd->z_target, -1.0f, 1.0f);
    float body_z = trajectory->z_min_m + 0.5f * (z_n + 1.0f) * (trajectory->z_max_m - trajectory->z_min_m);
    // Terrain mode lifts higher, but not closer to the body than a normal step at
    // the minimum height does: the middle legs would fold into the cover.
    float clr = trajectory->clearance_height;
    if (cmd->terrain_climb) {
        clr += clampf(trajectory->z_min_m - body_z, 0.0f, 0.5f * clr);
    }
    float body_y = clampf(cmd->y_offset, -1.0f, 1.0f) * trajectory->y_range_m; // meters

    // Neutral feet: the leg-local stance point (X_outward, Y_forward) rotated
    // by the mount yaw.
    float nx[NUM_LEGS], ny[NUM_LEGS], nz[NUM_LEGS];
    float reach = 0.0f;
    for (int i = 0; i < NUM_LEGS; ++i) {
        float yaw;
        robot_config_get_base_pose(i, &nx[i], &ny[i], &nz[i], &yaw);
        float out_m = robot_config_get_stance_out_m(i);
        float fwd_m = robot_config_get_stance_fwd_m(i);
        nx[i] += cosf(yaw) * out_m - sinf(yaw) * fwd_m;
        ny[i] += sinf(yaw) * out_m + cosf(yaw) * fwd_m;
        reach = fmaxf(reach, hypotf(nx[i], ny[i]));
    }

    // Stride from the ramped command. The planar part is clamped to the unit
    // disc so a diagonal command doesn't get sqrt(2)x the step length.
    float planar = hypotf(scheduler->vx, scheduler->vy);
    float disc = (planar > 1.0f) ? 1.0f / planar : 1.0f;
    float max_step = trajectory->step_length * scale;
    float max_yaw = trajectory->max_yaw_per_cycle_rad * scale;
    stride_t stride = {
        .lx = scheduler->vx * disc * max_step,
        .ly = scheduler->vy * disc * max_step,
        .yaw = scheduler->wz * max_yaw * trajectory->turn_direction,
    };
    // Walking and turning add up on the outer legs. Shorten both together
    // (same curve, slower) so no foot steps further than in a pure full-stick
    // walk or turn; otherwise the legs run out of reach.
    float longest = 0.0f;
    for (int i = 0; i < NUM_LEGS; ++i) {
        float vx, vy;
        stride_rate(&stride, nx[i], ny[i], &vx, &vy);
        longest = fmaxf(longest, hypotf(vx, vy));
    }
    float longest_allowed = fmaxf(max_step, max_yaw * reach);
    if (longest > longest_allowed && longest > 1e-6f) {
        float k = longest_allowed / longest;
        stride.lx *= k;
        stride.ly *= k;
        stride.yaw *= k;
    }
    // Standing tall leaves the legs little room to stretch: shorten the stride
    // until its ends are within reach, also for the longer first steps.
    if (!stride_in_reach(&stride, nx, ny, body_z)) {
        const stride_t full = stride;
        float ok = 0.0f, too_long = 1.0f;
        for (int n = 0; n < 6; ++n) { // to within 2 %
            float k = 0.5f * (ok + too_long);
            stride = (stride_t){ .lx = k * full.lx, .ly = k * full.ly, .yaw = k * full.yaw };
            if (stride_in_reach(&stride, nx, ny, body_z)) {
                ok = k;
            } else {
                too_long = k;
            }
        }
        stride = (stride_t){ .lx = ok * full.lx, .ly = ok * full.ly, .yaw = ok * full.yaw };
    }
    bool moving = fabsf(stride.yaw) > 1e-6f || hypotf(stride.lx, stride.ly) > 1e-6f;

    float S = scheduler->duty_factor;
    assert(S > 0.0f && S < 1.0f);
    float dphase = scheduler->phase_step;
    float support_rate = 1.0f / (1.0f - S); // |du| per unit of phase

    bool home = true;
    for (int i = 0; i < NUM_LEGS; ++i) {
        if (!trajectory->feet_valid) {
            trajectory->feet[i].x = nx[i];
            trajectory->feet[i].y = ny[i];
            trajectory->feet[i].swinging = false;
            trajectory->feet[i].armed = true;
        }
        float *x = &trajectory->feet[i].x, *y = &trajectory->feet[i].y;
        float p_i = fracf(scheduler->phase + scheduler->leg_phase_offsets[i]);
        if (p_i >= S || dphase <= 0.0f) {
            trajectory->feet[i].armed = true;
        }

        // A late step is a rushed one. While the body stands still it can wait
        // for the next window; while it moves, waiting would overstretch the leg.
        // The first update inside the window always counts, however slow the loop.
        float latest = moving ? 0.5f : 0.15f;
        // Lift off early in the swing window. A leg that is already in place
        // while the robot stands does not step.
        if (!trajectory->feet[i].swinging && trajectory->feet[i].armed && dphase > 0.0f &&
            scheduler->allow_new_steps && (p_i < latest * S || p_i < dphase)) {
            // Staying down does not use up the leg's step: it may be needed a
            // moment later if the stick is pushed again.
            if (moving || hypotf(*x - nx[i], *y - ny[i]) >= kInPlace) {
                trajectory->feet[i].armed = false;
                trajectory->feet[i].lift = clr;
                float vx, vy;
                stride_rate(&stride, *x, *y, &vx, &vy);
                float span = S - p_i;
                trajectory->feet[i].swinging = true;
                trajectory->feet[i].land_fixed = false;
                trajectory->feet[i].tau = 0.0f;
                trajectory->feet[i].span = span;
                trajectory->feet[i].phase = p_i;
                trajectory->feet[i].x0 = *x;
                trajectory->feet[i].y0 = *y;
                trajectory->feet[i].vx0 = -vx * support_rate * span;
                trajectory->feet[i].vy0 = -vy * support_rate * span;
            }
        }

        float z_rel = 0.0f; // Z up: 0 on the ground, positive during lift
        if (trajectory->feet[i].swinging) {
            // Spread what is left of the path over what is left of the swing
            // window, so the foot is down when the next legs lift even if S or
            // the pace changed meanwhile.
            float span = trajectory->feet[i].span;
            float left = S - p_i;
            float tau = 1.0f;
            if (p_i < S && p_i >= trajectory->feet[i].phase) {
                float dp = p_i - trajectory->feet[i].phase;
                tau = 1.0f - (1.0f - trajectory->feet[i].tau) * left / (left + dp);
            }
            trajectory->feet[i].phase = p_i;
            // Land half a stride ahead of neutral, moving with the ground.
            // A disarm stops the body at once; the foot then finishes the step it
            // was on instead of jumping to a new landing point.
            if (!scheduler->allow_new_steps && trajectory->feet[i].tau > 0.0f) {
                trajectory->feet[i].land_fixed = true;
            }
            if (!trajectory->feet[i].land_fixed) {
                float lx = nx[i], ly = ny[i], rx, ry;
                stride_move(&stride, 0.5f, &lx, &ly);
                stride_rate(&stride, lx, ly, &rx, &ry);
                trajectory->feet[i].x1 = lx;
                trajectory->feet[i].y1 = ly;
                trajectory->feet[i].dx1 = -rx * support_rate;
                trajectory->feet[i].dy1 = -ry * support_rate;
            }
            float x1 = trajectory->feet[i].x1, y1 = trajectory->feet[i].y1;
            if (tau >= 1.0f) {
                trajectory->feet[i].swinging = false;
                *x = x1;
                *y = y1;
                stride_move(&stride, -support_rate * fminf(fracf(p_i - S), dphase), x, y);
            } else {
                float vx1 = trajectory->feet[i].dx1 * span;
                float vy1 = trajectory->feet[i].dy1 * span;
                // Cubic Hermite between lift-off and landing.
                float h01 = cubic_smoothstep(tau), h00 = 1.0f - h01;
                float h10 = tau * (1.0f - tau) * (1.0f - tau);
                float h11 = -tau * tau * (1.0f - tau);
                *x = h00 * trajectory->feet[i].x0 + h10 * trajectory->feet[i].vx0 + h01 * x1 + h11 * vx1;
                *y = h00 * trajectory->feet[i].y0 + h10 * trajectory->feet[i].vy0 + h01 * y1 + h11 * vy1;
                z_rel = trajectory->feet[i].lift * sinf((float)M_PI * tau); // peak at mid
            }
            trajectory->feet[i].tau = tau;
        } else {
            stride_move(&stride, -support_rate * dphase, x, y);
        }

        home = home && !trajectory->feet[i].swinging && hypotf(*x - nx[i], *y - ny[i]) < kInPlace;

        foot_position_t *p = &trajectory->desired_positions[i];
        p->x = *x;
        p->y = *y + body_y;
        p->z = nz[i] + body_z + z_rel; // Z up absolute
        // TODO: Add simple body roll/pitch offsets when pose_mode is active
    }
    trajectory->feet_valid = true;
    trajectory->feet_home = home;
}
