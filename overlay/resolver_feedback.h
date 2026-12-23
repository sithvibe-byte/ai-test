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
}
