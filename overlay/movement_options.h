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
// Leave time for the moving update and a complete standing LBY cycle.
struct fake_last_schedule { int command{}; float next_time{}; };
inline bool schedule_fake_last(fake_last_schedule& state, int command, float now, float predicted_time,
                               float body_update, float anim_frame, float interval, bool body_fake) {
    if (command <= 0 || !feature_helpers::is_finite(now) || !feature_helpers::is_finite(state.next_time) ||
        !feature_helpers::is_finite(predicted_time) || !feature_helpers::is_finite(body_update) ||
        !feature_helpers::is_finite(anim_frame) || anim_frame < 0.f || anim_frame > 1.f ||
        !feature_helpers::is_finite(interval) || interval <= 0.f || interval > .1f) return false;
    // Do not replace the configured LBY update, including its preparation window.
    const float margin = std::max(anim_frame, interval * 3.f);
    if (body_fake && predicted_time >= body_update - margin) return false;
    if (state.command == command) return true;
    if (now < state.next_time) return false;
    const float next = now + 1.5f;
    if (!feature_helpers::is_finite(next)) return false;
    state.command = command;
    state.next_time = next;
    return true;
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
