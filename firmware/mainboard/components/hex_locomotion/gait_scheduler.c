#include "gait_scheduler.h"
#include "robot_config.h"
#include "motion_math.h"
#include <assert.h>
#include <math.h>
#include <stddef.h>

// Two stepping patterns, as per-leg phase offsets. A leg swings while its phase
// is below the swing fraction S (duty_factor), so a smaller S only keeps feet
// down for longer; it never puts other legs in the air together. Indexed by
// leg_index (robot_config.h): LF, LM, LR, RF, RM, RR.
//  - Tripod {LF, LR, RM} / {LM, RF, RR}, half a cycle apart. For S < 0.5 all six
//    feet are down in between.
//  - Wave: diagonal pairs, a quarter cycle apart, so at least four feet carry
//    the robot. Needs S <= 0.25.
// Both keep the body centre well inside the support polygon. (Offsets that
// follow S, as used before, lifted both front or both rear legs together for
// S = 0.35..0.5 and the body could tip.)
static const float kTripodOffsets[NUM_LEGS] = { 0.0f, 0.5f, 0.0f, 0.5f, 0.0f, 0.5f };
static const float kWaveOffsets[NUM_LEGS]   = { 0.0f, 0.25f, 0.5f, 0.5f, 0.75f, 0.0f };
static const float kTripodMaxDuty = 0.5f;
static const float kWaveMaxDuty   = 0.25f;

// Ramps, per gait cycle rather than per second so they scale with cycle_time.
static const float kSpeedUpPerCycle  = 1.0f; // standstill -> full speed in one cycle
static const float kSlowDownPerCycle = 2.0f;
static const float kDutyUpPerCycle   = 0.5f;
// Slow on purpose: a shrinking S takes landing time from feet in the air.
static const float kDutyDownPerCycle = 0.1f;
static const float kKnobPerCycle     = 0.5f;
static const float kStillCommand     = 1e-3f;

void gait_scheduler_init(gait_scheduler_t *scheduler, float cycle_time) {
    assert(scheduler != NULL);
    *scheduler = (gait_scheduler_t){0};
    scheduler->cycle_time = cycle_time;
    scheduler->duty_factor_min = 0.1f;
    scheduler->duty_factor_max = 0.5f;
    scheduler->duty_factor = scheduler->duty_factor_min;
    scheduler->feet_home = true;
    for (int i = 0; i < NUM_LEGS; ++i) {
        scheduler->leg_states[i] = LEG_SUPPORT;
        scheduler->leg_phase_offsets[i] = kTripodOffsets[i];
    }
}

static float approach(float v, float target, float step) {
    return (target > v) ? fminf(v + step, target) : fmaxf(v - step, target);
}

// Move the ramped command towards the stick along a straight line, so its
// direction does not wobble while the magnitude changes.
static void ramp_command(gait_scheduler_t *s, float vx, float vy, float wz, float cycles) {
    float dx = vx - s->vx, dy = vy - s->vy, dw = wz - s->wz;
    float dist = sqrtf(dx * dx + dy * dy + dw * dw);
    bool faster = (vx * vx + vy * vy + wz * wz) >
                  (s->vx * s->vx + s->vy * s->vy + s->wz * s->wz);
    float step = (faster ? kSpeedUpPerCycle : kSlowDownPerCycle) * cycles;
    if (dist <= step || dist < 1e-6f) {
        s->vx = vx;
        s->vy = vy;
        s->wz = wz;
        return;
    }
    s->vx += dx * step / dist;
    s->vy += dy * step / dist;
    s->wz += dw * step / dist;
}

void gait_scheduler_update(gait_scheduler_t *scheduler, float dt, const user_command_t *cmd) {
    assert(scheduler != NULL);
    assert(cmd != NULL);

    float duty_max = fminf(scheduler->duty_factor_max, kTripodMaxDuty);
    float duty_min = fminf(scheduler->duty_factor_min, duty_max);
    // Back in place and nothing asked for: standing still. The next start then
    // begins with a fresh cycle instead of somewhere in the middle of one.
    if (scheduler->feet_home && scheduler->vx == 0.0f && scheduler->vy == 0.0f && scheduler->wz == 0.0f) {
        scheduler->settle_phase = 0.0f;
        scheduler->homing = false;
    }
    // Patterns only change while standing: bring the robot to rest first.
    bool wave = cmd->gait == GAIT_WAVE;
    if (scheduler->settle_phase <= 0.0f) {
        scheduler->wave = wave;
    }
    bool hold = wave != scheduler->wave;

    float cycles = dt / ((scheduler->cycle_time > 0.0f) ? scheduler->cycle_time : 1.0f);
    // After a disarm the feet may stand anywhere. Walking on from there could
    // overstretch a leg or tip the body, so they step home first.
    if (cmd->enable && !scheduler->allow_new_steps && !scheduler->feet_home) {
        scheduler->homing = true;
    }
    hold = hold || scheduler->homing;
    scheduler->allow_new_steps = cmd->enable;
    if (cmd->enable) {
        float on = hold ? 0.0f : 1.0f;
        ramp_command(scheduler, on * clampf(cmd->vx, -1.0f, 1.0f), on * clampf(cmd->vy, -1.0f, 1.0f),
                     on * clampf(cmd->wz, -1.0f, 1.0f), cycles);
    } else {
        // Disarmed: the body stops at once. Feet in the air still land, planted
        // feet stay where they are and nothing new lifts off.
        scheduler->vx = scheduler->vy = scheduler->wz = 0.0f;
    }

    float speed_mag = clampf(sqrtf(scheduler->vx * scheduler->vx + scheduler->vy * scheduler->vy), 0.0f, 1.0f);
    float turn_mag = fabsf(scheduler->wz);
    bool was_still = scheduler->settle_phase <= 0.0f;
    bool moving = speed_mag > kStillCommand || turn_mag > kStillCommand;
    if (moving || (cmd->enable && !scheduler->feet_home)) {
        scheduler->settle_phase = 1.0f + duty_max;
    } else if (was_still) {
        scheduler->phase = 0.0f;
        scheduler->phase_step = 0.0f;
    }

    // The step knob ramps too: a jump would move the landing point of a foot
    // that is already on its way.
    float knob = clampf(cmd->step_scale, 0.0f, 1.0f);
    scheduler->step_scale = was_still ? knob : approach(scheduler->step_scale, knob, kKnobPerCycle * cycles);

    // Swing fraction from the operator's gait switch and the commanded speed:
    //   - GAIT_WAVE:   the wave pattern, most feet on the ground.
    //   - GAIT_TRIPOD: tripod with the longest swing at any speed.
    //   - GAIT_RIPPLE: "normal" driving mode: tripod whose feet stay down
    //                  longer the slower it goes.
    // Turning moves the feet as far as walking does, so it counts as speed.
    float duty_target;
    if (scheduler->wave) {
        duty_target = fminf(duty_min, kWaveMaxDuty);
    } else if (cmd->gait == GAIT_TRIPOD) {
        duty_target = duty_max;
    } else {
        float motion_mag = fmaxf(speed_mag, turn_mag);
        duty_target = duty_min + (duty_max - duty_min) * quintic_smoothstep(motion_mag);
    }
    // Drift, don't jump: feet may be in the air.
    if (was_still) {
        scheduler->duty_factor = duty_target;
    } else {
        float rate = (duty_target > scheduler->duty_factor) ? kDutyUpPerCycle : kDutyDownPerCycle;
        scheduler->duty_factor = approach(scheduler->duty_factor, duty_target, rate * cycles);
    }
    float S = scheduler->duty_factor;

    if (scheduler->settle_phase > 0.0f) {
        // base 1/cycle_time Hz, scaled by step_scale and planar speed (0.5..1x)
        float scale = (scheduler->step_scale > 0.0f) ? scheduler->step_scale : 0.5f;
        if (!moving) {
            scale = 1.0f; // stepping home does not wait for a slow step knob
        }
        float step = cycles * (0.5f + 0.5f * speed_mag) * scale;
        // A swing never gets less time than in the full-speed tripod: a short
        // one is too fast for the servos and the foot scrapes the ground.
        step = fminf(step, cycles * S / duty_max);
        scheduler->phase_step = step;
        scheduler->phase = fracf(scheduler->phase + step);
        scheduler->settle_phase = fmaxf(scheduler->settle_phase - step, 0.0f);
    }

    for (int i = 0; i < NUM_LEGS; ++i) {
        float offset = scheduler->wave ? kWaveOffsets[i] : kTripodOffsets[i];
        scheduler->leg_phase_offsets[i] = offset;
        bool swing = scheduler->settle_phase > 0.0f && fracf(scheduler->phase + offset) < S;
        scheduler->leg_states[i] = swing ? LEG_SWING : LEG_SUPPORT;
    }
}
