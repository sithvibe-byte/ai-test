#pragma once

#include <algorithm>
#include <cmath>

namespace hitscan_math {
// Preserve the existing 100 HP cap for percentage thresholds.
inline float minimum_damage(float configured, bool scale_on_hp, int health, bool allow_lethal) {
    const int actual_health = std::max(1, health);
    const int scaled_health = std::min(100, actual_health);
    float threshold = scale_on_hp ? std::ceil(configured * static_cast<float>(scaled_health) / 100.f) : configured;
    return allow_lethal ? std::min(threshold, static_cast<float>(actual_health)) : threshold;
}
inline bool prefer_immediately(float damage, int health) {
    return damage >= static_cast<float>(std::max(1, health)) * 0.5f;
}
}
