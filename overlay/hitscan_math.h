#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

namespace hitscan_math {
// A missed head shot requests one body-first scan for the same player.
struct head_miss_fallback {
    std::uint32_t ticket{};
    void miss(std::uint32_t incoming) {
        if (incoming && (!ticket || (incoming != ticket && incoming - ticket < 0x80000000u))) ticket = incoming;
    }
    void hurt(std::uint32_t incoming) { if (ticket == incoming) ticket = 0; }
    bool pending() const { return ticket != 0; }
    void consume() { ticket = 0; }
};
// Spread preference decisions evenly over each 100 targeted shots.
inline bool body_preference(float percent, unsigned shot) {
    return percent > 0.f && (percent >= 100.f || static_cast<float>(((shot % 100u) * 37u) % 100u) < percent);
}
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
