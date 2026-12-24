#pragma once
#include "feature_helpers.h"
#include "twist_math.h"
#include <algorithm>
#include <cmath>

namespace gk_options {
inline float normalize(float a) { a = std::fmod(a, 360.f); if (a > 180.f) a -= 360.f; if (a < -180.f) a += 360.f; return a; }
inline float approach(float target, float value, float limit) {
    return normalize(value + std::clamp(normalize(target-value), -limit, limit));
}
// The supplied server code advances fake feet using body yaw for both yaw inputs.
inline bool predict_server_feet(twist_math::tracker& tracker, int command, const void* player, float spawn, twist_math::sample input) {
    if (!input.on_ground) { tracker.valid = false; tracker.choice_valid = false; return false; }
    input.eye_yaw = input.body_yaw;
    return twist_math::advance(tracker, command, player, spawn, input);
}
// Store the final moving command only on the first command of a choke cycle.
inline bool capture_last_move(bool walking, bool grounded, int lag, float yaw, float& saved) {
    if (!walking || !grounded || lag != 0 || !feature_helpers::is_finite(yaw) || std::fabs(yaw) > 720.f) return false;
    saved = normalize(yaw);
    return true;
}
// Source-inspired near/far cover decision: +1 left, -1 right, 0 back.
inline int cover(float left, float right, float left_close, float right_close) {
    const float values[] = {left,right,left_close,right_close};
    for (float v : values) if (!feature_helpers::is_finite(v) || v < 0.f || v > 100000.f) return 0;
    const float threshold = (left + right) * .75f;
    if (left > threshold && right_close < threshold) return 1;
    if (right > threshold && left_close < threshold) return -1;
    return 0;
}
inline bool moving_jitter(float view, float local, float remote, float yaw_width, float interval, float walk_run, float& result) {
    const float values[] = {view,local,remote,yaw_width,interval,walk_run};
    for (float v : values) if (!feature_helpers::is_finite(v)) return false;
    if (std::fabs(view)>720.f || std::fabs(local)>720.f || std::fabs(remote)>720.f || yaw_width<=1.f || yaw_width>180.f || interval<=0.f || interval>.1f || walk_run<0.f || walk_run>1.f) return false;
    const float delta = normalize(local-remote);
    if (std::fabs(delta)<10.f) return false;
    const float width = std::clamp(yaw_width/58.f, 0.f, 1.f);
    const float step = interval * (30.f + 20.f*walk_run);
    const float adjusted = std::max(0.f, std::min(std::fabs(delta),116.f*width)-step*2.f);
    const float target = normalize(view+180.f);
    if (adjusted <= 58.f) result = normalize(approach(local,remote,adjusted/1.5f)+180.f);
    else {
        float middle = approach(local,remote,std::fabs(delta)/2.f);
        if (std::fabs(normalize(target-middle))>90.f) middle=normalize(middle-180.f);
        result = approach(target,middle,29.f*width);
    }
    return true;
}
inline bool suppression(float now, float next, float interval, float last_move, float& yaw) {
    if (!feature_helpers::is_finite(now) || !feature_helpers::is_finite(next) || !feature_helpers::is_finite(interval) || !feature_helpers::is_finite(last_move) || interval<=0.f || interval>.1f || std::fabs(last_move)>720.f) return false;
    const float after = now - (next-1.1f), before = next-now;
    if (after >= 0.f && after <= interval*2.5f) { yaw = normalize(last_move-90.f); return true; }
    if (before >= 0.f && before <= interval*2.5f) { yaw = normalize(last_move+90.f); return true; }
    return false;
}
}
