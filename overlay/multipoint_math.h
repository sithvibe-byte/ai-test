#pragma once
#include "feature_helpers.h"
#include <algorithm>
#include <cmath>

namespace multipoint_math {
struct vector { float x, y, z; };
inline vector cross(vector a, vector b) {
    return {a.y*b.z-a.z*b.y, a.z*b.x-a.x*b.z, a.x*b.y-a.y*b.x};
}
inline bool normalize(vector& v) {
    const double length = std::sqrt(double(v.x)*v.x + double(v.y)*v.y + double(v.z)*v.z);
    if (!(length > 1e-6) || length > 1e12) return false;
    v.x = static_cast<float>(v.x / length); v.y = static_cast<float>(v.y / length); v.z = static_cast<float>(v.z / length);
    return true;
}
// The offset is perpendicular to the capsule axis, keeping both side points inside it.
inline bool lateral(vector axis, vector to_shooter, float radius, float scale, vector& out) {
    const float values[] = {axis.x,axis.y,axis.z,to_shooter.x,to_shooter.y,to_shooter.z,radius,scale};
    for (float v : values) if (!feature_helpers::is_finite(v) || std::fabs(v) > 1000000.f) return false;
    if (radius <= 0.f || scale <= 0.f) return false;
    const float distance = radius * std::clamp(scale, 0.f, 1.f);
    bool has_axis = normalize(axis);
    if (!normalize(to_shooter)) to_shooter = {0.f, 0.f, 1.f};
    vector side = has_axis ? cross(axis, to_shooter) : cross(to_shooter, {0.f,0.f,1.f});
    if (!normalize(side)) {
        const vector base = has_axis ? axis : to_shooter;
        side = cross(base, std::fabs(base.z) < .9f ? vector{0.f,0.f,1.f} : vector{1.f,0.f,0.f});
        if (!normalize(side)) return false;
    }
    out = {side.x*distance,side.y*distance,side.z*distance};
    return true;
}
}
