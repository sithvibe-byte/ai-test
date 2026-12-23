#pragma once
#include "feature_helpers.h"
#include <cmath>
namespace chams_rotation {
template <typename Matrix>
bool rotate(Matrix& bone, float x, float y, float angle) {
    if (!feature_helpers::is_finite(x) || !feature_helpers::is_finite(y) ||
        !feature_helpers::is_finite(angle) || std::fabs(angle) > 720.f) return false;
    const float radians = angle * 0.0174532925199433f;
    const float c = std::cos(radians), s = std::sin(radians);
    for (int col = 0; col < 4; ++col) {
        float bx = bone[0][col], by = bone[1][col];
        if (!feature_helpers::is_finite(bx) || !feature_helpers::is_finite(by)) return false;
        if (col == 3) { bx -= x; by -= y; }
        bone[0][col] = c * bx - s * by + (col == 3 ? x : 0.f);
        bone[1][col] = s * bx + c * by + (col == 3 ? y : 0.f);
    }
    return true;
}
}
