#include "../overlay/hitscan_math.h"
#include <cassert>

int main() {
    using hitscan_math::minimum_damage;
    for (int percent : {0, 1, 25, 50, 99, 100}) {
        int preferred = 0;
        for (unsigned shot = 0; shot < 100; ++shot)
            preferred += hitscan_math::body_preference(static_cast<float>(percent), shot);
        assert(preferred == percent);
    }
    hitscan_math::head_miss_fallback fallback;
    assert(!fallback.pending());
    fallback.miss(10); fallback.miss(9); assert(fallback.ticket == 10);
    fallback.hurt(9); assert(fallback.pending());
    fallback.hurt(10); assert(!fallback.pending());
    fallback.miss(0xffffffffu); fallback.miss(1); assert(fallback.ticket == 1);
    fallback.consume(); assert(!fallback.pending());
    assert(!hitscan_math::body_preference(-1.f, 0));
    assert(hitscan_math::body_preference(101.f, 99));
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
