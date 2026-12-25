#pragma once
#include "feature_helpers.h"
#include <cmath>
namespace resolver_controls {
inline int mouse_side(int delta, int previous) {
    return delta < 0 ? 1 : delta > 0 ? -1 : previous;
}
inline bool better_alignment(float dot, float best) {
    return feature_helpers::is_finite(dot) && dot > best;
}
// One mouse count rotates the selected world yaw by a quarter degree.
// Positive horizontal mouse movement turns Source view yaw clockwise.
struct yaw_drag {
    float yaw{};
    bool valid{};
    void reset() { yaw = 0.f; valid = false; }
    bool begin(float initial) {
        if (!feature_helpers::is_finite(initial)) { reset(); return false; }
        yaw = std::remainder(initial, 360.f); valid = true; return true;
    }
    void move(int delta) {
        if (!valid || !delta) return;
        const int bounded = delta < -2048 ? -2048 : delta > 2048 ? 2048 : delta;
        yaw = std::remainder(yaw - static_cast<float>(bounded) * .25f, 360.f);
    }
};
struct key_state {
    int key{-1}, mode{-1};
    bool previous{}, latched{};
    bool update(int binding, int selection, bool down, bool menu_open) {
        if (key != binding || mode != selection) {
            key = binding; mode = selection; previous = menu_open && down; latched = false;
        }
        if (binding <= 0 || binding > 254 || (selection != 0 && selection != 1)) {
            previous = false; latched = false; return false;
        }
        if (selection == 1 && down && !previous && !menu_open) latched = !latched;
        previous = down;
        return selection == 0 ? down && !menu_open : latched;
    }
};
}
