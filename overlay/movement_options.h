#pragma once
#include "feature_helpers.h"
#include <algorithm>
#include <cmath>

namespace movement_options {
enum direction { none, left, right, back, forward };
struct manual_state {
    direction active{none}, last_tap{none}, last_move{none};
    float last_time{-1.f};
    bool tap(direction input, float now) {
        if (input == none || !feature_helpers::is_finite(now)) return false;
        const bool twice = last_tap == input && last_time >= 0.f && now >= last_time && now - last_time <= .35f;
        active = twice ? input : (active == input ? none : input);
        last_tap = twice ? none : input;
        last_time = twice ? -1.f : now;
        if (twice) last_move = input;
        return twice;
    }
};
inline float direction_offset(direction d) {
    return d == left ? 90.f : d == right ? -90.f : d == back ? 180.f : 0.f;
}
inline float input_yaw_offset(float forward, float side) {
    if (!feature_helpers::is_finite(forward) || !feature_helpers::is_finite(side) ||
        (forward == 0.f && side == 0.f)) return 0.f;
    return -std::atan2(side, forward) * 57.29577951308232f;
}
struct move {float forward, side;};
inline move return_move(float dx, float dy, float view_yaw) {
    if (!feature_helpers::is_finite(dx) || !feature_helpers::is_finite(dy) ||
        !feature_helpers::is_finite(view_yaw) || std::fabs(dx) > 32768.f || std::fabs(dy) > 32768.f)
        return {0.f, 0.f};
    const float distance = std::sqrt(dx * dx + dy * dy);
    if (distance < 2.f) return {0.f, 0.f};
    const float angle = view_yaw * 0.0174532925199433f - std::atan2(dy, dx);
    const float speed = std::min(distance * 20.f, 450.f);
    return {std::cos(angle) * speed, std::sin(angle) * speed};
}
}
