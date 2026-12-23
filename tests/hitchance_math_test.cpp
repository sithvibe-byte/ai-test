#include "../overlay/hitchance_math.h"
#include <cassert>
#include <limits>

int main() {
    using namespace hitchance_math;
    assert(accepts_hitgroup(1, 1, 1));
    assert(!accepts_hitgroup(1, 2, 1));
    assert(accepts_hitgroup(2, 1, 1));
    assert(required_hits(0.f) == 0);
    assert(required_hits(50.f) == 128);
    assert(required_hits(99.f) == 254);
    assert(required_hits(100.f) == 256);
    assert(required_hits(120.f) == 256);
    assert(required_hits(std::numeric_limits<float>::quiet_NaN()) == 257);
    assert(can_still_pass(255, 255, 256));
    assert(!can_still_pass(254, 255, 256));
    assert(!can_still_pass(255, 256, 256));
    assert(can_still_pass(256, 256, 256));
}
