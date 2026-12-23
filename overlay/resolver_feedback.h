#pragma once
#include "feature_helpers.h"
#include <cmath>

namespace resolver_feedback {
struct shot_state {
    bool impact{}, hurt{}, processed{}, counted{};
    float impact_time{};
    bool note_impact(float now) {
        if (impact || !feature_helpers::is_finite(now)) return false;
        impact = true; impact_time = now; return true;
    }
    bool note_hurt() {
        if (hurt) return false;
        hurt = true; return true;
    }
    bool ready(float now) const {
        return impact && !processed && feature_helpers::is_finite(now) && now >= impact_time && now - impact_time >= .25f;
    }
};
inline bool plausible_impact(float trace_distance, float impact_distance) {
    return feature_helpers::is_finite(trace_distance) && feature_helpers::is_finite(impact_distance) &&
        trace_distance >= 0.f && impact_distance > .001f && trace_distance <= impact_distance + 4.f;
}
inline bool reliable_shot(bool shot, int lag, bool overridden, float yaw) {
    return shot && lag >= 0 && lag <= 1 && !overridden && feature_helpers::is_finite(yaw) && std::fabs(yaw) <= 720.f;
}
inline float angle_delta(float angle) {
    angle = std::fmod(angle, 360.f);
    if (angle > 180.f) angle -= 360.f;
    if (angle < -180.f) angle += 360.f;
    return angle;
}
// A recent, observed body-yaw change is stronger evidence than a predicted timer.
inline bool observed_body_update(float current_body, float previous_body, float current_time,
    float previous_time, bool current_ground, bool previous_ground, bool previous_dormant) {
    if (previous_dormant || !current_ground || !previous_ground ||
        !feature_helpers::is_finite(current_body) || !feature_helpers::is_finite(previous_body) ||
        !feature_helpers::is_finite(current_time) || !feature_helpers::is_finite(previous_time) ||
        std::fabs(current_body) > 720.f || std::fabs(previous_body) > 720.f) return false;
    const float gap = current_time - previous_time;
    return gap > 0.f && gap <= .35f && std::fabs(angle_delta(current_body - previous_body)) > 1.5f;
}
struct angle_memory {
    bool valid{};
    float yaw{}, body{}, sim_time{};
    void clear() { valid = false; }
    void remember(float resolved, float body_yaw, float time) {
        if (!feature_helpers::is_finite(resolved) || !feature_helpers::is_finite(body_yaw) ||
            !feature_helpers::is_finite(time) || std::fabs(resolved)>720.f || std::fabs(body_yaw)>720.f || time<0.f ||
            (valid && time < sim_time)) return;
        yaw=angle_delta(resolved); body=angle_delta(body_yaw); sim_time=time; valid=true;
    }
    bool recall(float body_yaw, float time, float& out) const {
        if (!valid || !feature_helpers::is_finite(body_yaw) || !feature_helpers::is_finite(time) ||
            std::fabs(body_yaw)>720.f || time<sim_time || time-sim_time>3.f ||
            std::fabs(angle_delta(body_yaw-body))>30.f) return false;
        out=yaw; return true;
    }
};
inline bool movement_mode(bool grounded, bool fakewalk, float horizontal_speed) {
    return grounded && !fakewalk && feature_helpers::is_finite(horizontal_speed) && horizontal_speed > .1f;
}
}
