#pragma once

#include "feature_helpers.h"
#include <algorithm>

namespace anti_aim_options {
// Command-number-based phase keeps replayed commands deterministic.
inline float alternating_offset(int command, float magnitude, float period, float limit) {
    if (command <= 0 || !feature_helpers::is_finite(magnitude) ||
        !feature_helpers::is_finite(period) || !feature_helpers::is_finite(limit) || limit <= 0.f)
        return 0.f;
    magnitude = std::clamp(magnitude, 0.f, limit);
    const int ticks = static_cast<int>(std::clamp(period, 1.f, 32.f));
    return ((command / ticks) & 1) ? -magnitude : magnitude;
}
inline float custom_offset(float value) {
    return feature_helpers::is_finite(value) ? std::clamp(value, -180.f, 180.f) : 0.f;
}
}
