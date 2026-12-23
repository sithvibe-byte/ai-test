#include "../overlay/visual_options.h"
#include <cassert>

int main() {
    using namespace visual_options;
    static_assert(index(skeleton, false) == 0 && index(weapon_icon, true) == 11, "ESP item mapping");
    assert(legacy_mask(0, 0, 0, 0, 0, 0) == 0);
    const auto text = legacy_mask(1, 2, 3, 1, 3, 0);
    assert(text & bit(skeleton, false));
    assert(!(text & bit(skeleton, true)));
    assert(text & bit(box, true));
    assert((text & bit(name, false)) && (text & bit(name, true)));
    assert((text & bit(weapon_text, false)) && (text & bit(weapon_text, true)));
    assert(!(text & (bit(weapon_icon, false) | bit(weapon_icon, true))));
    const auto icon = legacy_mask(0, 0, 0, 2, 1, 1);
    assert((icon & bit(health, true)) && (icon & bit(weapon_icon, false)));
    assert(!(icon & bit(weapon_text, false)));
    assert(legacy_mask(0, 0, 0, 0, 3, 2) == 0);
}
