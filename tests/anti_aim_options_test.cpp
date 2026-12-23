#include "../overlay/anti_aim_options.h"
#include <cassert>
#include <limits>

int main() {
    using namespace anti_aim_options;
    assert(alternating_offset(4, 30.f, 4.f, 90.f) == -30.f);
    assert(alternating_offset(8, 30.f, 4.f, 90.f) == 30.f);
    assert(alternating_offset(8, 400.f, 4.f, 90.f) == 90.f);
    assert(alternating_offset(0, 30.f, 0.f, 90.f) == 0.f);
    assert(alternating_offset(1, std::numeric_limits<float>::infinity(), 2.f, 90.f) == 0.f);
    assert(alternating_offset(1, 30.f, std::numeric_limits<float>::quiet_NaN(), 90.f) == 0.f);
    assert(rotate(30.f, 0.f, 5.f, 1.f) == 30.f);
    assert(rotate(std::numeric_limits<float>::quiet_NaN(), 10.f, 5.f, 1.f) == 0.f);
    assert(rotate(30.f, 10.f, 1e30f, 1e30f) == 30.f);
    assert(rotate(30.f, 100.f, 5.f, 1.f) == -20.f);
    assert(rotate(30.f, std::numeric_limits<float>::quiet_NaN(), 5.f, 1.f) == 30.f);
    assert(custom_offset(-300.f) == -180.f && custom_offset(30.f) == 30.f);
    assert(custom_offset(std::numeric_limits<float>::quiet_NaN()) == 0.f);
}
