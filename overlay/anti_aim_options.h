#pragma once

#include "feature_helpers.h"
#include <algorithm>
#include <cmath>

namespace anti_aim_options {
// Airborne sweep advances once per command and resets across discontinuities.
struct air_sweep_state { const void* player{}; float spawn{}, offset{}; int command{}; };
inline float air_sweep(air_sweep_state& state, const void* player, float spawn, int command, bool active) {
    if (!active || !player || command <= 0 || !feature_helpers::is_finite(spawn)) { state = {}; return 0.f; }
    if (state.player == player && state.spawn == spawn && state.command == command) return state.offset;
    const bool consecutive = state.player == player && state.spawn == spawn &&
        static_cast<long long>(command) == static_cast<long long>(state.command) + 1;
    state.offset = consecutive ? std::min(state.offset + 5.f, 250.f) : 115.f;
    state.player = player; state.spawn = spawn; state.command = command;
    return state.offset;
}

// Command-number-based phase keeps replayed commands deterministic.
inline float alternating_offset(int command, float magnitude, float period, float limit) {
    if (command <= 0 || !feature_helpers::is_finite(magnitude) ||
        !feature_helpers::is_finite(period) || !feature_helpers::is_finite(limit) || limit <= 0.f)
        return 0.f;
    magnitude = std::clamp(magnitude, 0.f, limit);
    const int ticks = static_cast<int>(std::clamp(period, 1.f, 32.f));
    return ((command / ticks) & 1) ? -magnitude : magnitude;
}
inline float rotate(float direction, float range, float speed, float time) {
    if (!feature_helpers::is_finite(direction)) return 0.f;
    if (!feature_helpers::is_finite(range) || !feature_helpers::is_finite(speed) ||
        !feature_helpers::is_finite(time) || range <= 0.f) return direction;
    const float phase = time * (speed * 20.f);
    if (!feature_helpers::is_finite(phase)) return direction;
    const float result = direction - range * .5f + std::fmod(phase, range);
    return feature_helpers::is_finite(result) ? result : direction;
}
inline float custom_offset(float value) {
    return feature_helpers::is_finite(value) ? std::clamp(value, -180.f, 180.f) : 0.f;
}
}
