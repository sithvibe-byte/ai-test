#include "../overlay/hitscan_math.h"
#include <cassert>

int main() {
    using hitscan_math::minimum_damage;
    assert(minimum_damage(70.f, false, 30, false) == 70.f);
    assert(minimum_damage(70.f, false, 30, true) == 30.f);
    assert(minimum_damage(20.f, false, 30, true) == 20.f);
    assert(minimum_damage(70.f, true, 31, false) == 22.f);
    assert(minimum_damage(70.f, true, 200, true) == 70.f);
    assert(minimum_damage(100.f, false, 200, true) == 100.f);
    assert(minimum_damage(20.f, false, 0, true) == 1.f);
    assert(!hitscan_math::prefer_immediately(49.f, 100));
    assert(hitscan_math::prefer_immediately(50.f, 100));
    assert(!hitscan_math::prefer_immediately(50.f, 120));
    assert(hitscan_math::prefer_immediately(60.f, 120));
}
