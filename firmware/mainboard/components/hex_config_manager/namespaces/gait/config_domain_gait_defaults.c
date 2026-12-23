#include "config_domain_defaults.h"

#include <string.h>

void config_load_gait_defaults(gait_config_t* config) {
    if (!config) {
        return;
    }

    memset(config, 0, sizeof(gait_config_t));

    // 0.5 s cycle -> 2 steps/s per leg at full speed. At 0.25 s the swing
    // asked the femur and tibia for about 14 rad/s, far above motion_lim, so
    // the feet neither lifted nor landed where they should.
    config->cycle_time_s = 0.5f;
    config->step_length_m = 0.09f;
    config->clearance_height_m = 0.04f;
    config->y_range_m = 0.05f;
    // Lower than 75 mm the middle legs fold into the cover while walking.
    config->z_min_m = -0.075f;
    config->z_max_m = -0.15f;
    config->max_yaw_per_cycle_rad = 0.4f;
    config->turn_direction = 1.0f;
    // Wilson gait continuum bounds; see config_ns_gait_api.h. 0.25 keeps at
    // least four feet down at low speed and still leaves time to lift a foot;
    // 0.5 is the tripod.
    config->duty_factor_min = 0.25f;
    config->duty_factor_max = 0.5f;
}
