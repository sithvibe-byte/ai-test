#pragma once

#include "feature_helpers.h"
#include <algorithm>
#include <cmath>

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
}
