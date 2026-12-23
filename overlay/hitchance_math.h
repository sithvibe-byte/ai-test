#pragma once

#include "feature_helpers.h"
#include <algorithm>
#include <cmath>
#include <limits>

namespace hitchance_math {
constexpr unsigned seed_count = 256;
inline unsigned required_hits(float percent) {
    if (!feature_helpers::is_finite(percent)) return seed_count + 1;
    percent = std::clamp(percent, 0.f, 100.f);
    return static_cast<unsigned>(std::ceil(percent * seed_count / 100.f));
}
inline bool accepts_hitgroup(int aimed, int hit, int head) {
    return aimed != head || hit == head;
}
inline bool can_still_pass(unsigned hits, unsigned tested, unsigned required) {
    return tested <= seed_count && hits <= tested && hits + (seed_count - tested) >= required;
}

constexpr unsigned max_pellets = 16;
struct spread_sample { float x{}, y{}; };
struct spread_parameters {
    float inaccuracy{}, spread{}, recoil_index{};
    unsigned pellets{};
    bool negev{}, patterned{};
};

inline float spread_radius(float value, bool negev, float recoil_index) {
    if (negev && recoil_index < 3.f) {
        for (int i = 3; static_cast<float>(i) > recoil_index; --i) value *= value;
        return 1.f - value;
    }
    return value;
}

// Draw the complete shot before tracing: all pellets share one inaccuracy
// sample in the original model. Patterned shotguns draw it per pellet.
template <typename Seed, typename Random, typename Pattern>
inline bool generate_spread(unsigned sample, const spread_parameters& p, spread_sample* out,
                            Seed seed, Random random, Pattern pattern) {
    if (!out || !p.pellets || p.pellets > max_pellets ||
        !feature_helpers::is_finite(p.inaccuracy) || p.inaccuracy < 0.f ||
        !feature_helpers::is_finite(p.spread) || p.spread < 0.f ||
        !feature_helpers::is_finite(p.recoil_index) || p.recoil_index < 0.f)
        return false;
    const double pattern_base = std::floor(static_cast<double>(p.recoil_index)) * p.pellets;
    if (p.patterned && pattern_base + p.pellets - 1 > std::numeric_limits<int>::max())
        return false;
    constexpr float pi_2 = 6.2831853071795864769f;
    seed(static_cast<int>((sample & 255u) + 1u));
    float radius0{}, theta0{};
    for (unsigned i = 0; i < p.pellets; ++i) {
        if (i == 0 || p.patterned) {
            radius0 = spread_radius(random(0.f, 1.f), p.negev, p.recoil_index) * p.inaccuracy;
            theta0 = random(0.f, pi_2);
        }
        float density{}, theta1{};
        if (p.patterned) {
            if (!pattern(static_cast<int>(pattern_base) + static_cast<int>(i), theta1, density))
                return false;
        } else {
            density = random(0.f, 1.f);
            theta1 = random(0.f, pi_2);
        }
        const float radius1 = spread_radius(density, p.negev, p.recoil_index) * p.spread;
        out[i] = {radius0 * std::cos(theta0) + radius1 * std::cos(theta1),
                  radius0 * std::sin(theta0) + radius1 * std::sin(theta1)};
        if (!feature_helpers::is_finite(out[i].x) || !feature_helpers::is_finite(out[i].y))
            return false;
    }
    return true;
}

}
