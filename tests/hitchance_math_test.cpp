#include "../overlay/hitchance_math.h"
#include <cassert>
#include <limits>
#include <cmath>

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

    spread_parameters p{};
    p.inaccuracy = 0.2f; p.spread = 0.4f; p.recoil_index = 0.f; p.pellets = 1;
    spread_sample out[max_pellets]{};
    int last_seed = 0, cursor = 0;
    float values[] = {0.25f, 0.f, 0.5f, 0.f, 0.2f, 0.f, 0.3f, 0.f};
    auto seed = [&](int v) { last_seed = v; cursor = 0; };
    auto random = [&](float, float) { assert(cursor < 8); return values[cursor++]; };
    auto no_pattern = [](int, float&, float&) { assert(false); return false; };
    assert(generate_spread(0, p, out, seed, random, no_pattern));
    assert(last_seed == 1 && cursor == 4 && std::fabs(out[0].x - 0.25f) < 0.00001f);
    assert(generate_spread(255, p, out, seed, random, no_pattern) && last_seed == 256);
    assert(generate_spread(256, p, out, seed, random, no_pattern) && last_seed == 1);

    p.pellets = 3;
    assert(generate_spread(1, p, out, seed, random, no_pattern));
    assert(cursor == 8);
    assert(std::fabs(out[0].x - 0.25f) < 0.00001f);
    assert(std::fabs(out[1].x - 0.13f) < 0.00001f);
    assert(std::fabs(out[2].x - 0.17f) < 0.00001f);

    p.pellets = 2; p.patterned = true; p.recoil_index = 3.75f;
    int pattern_calls = 0;
    auto pattern = [&](int index, float& angle, float& radius) {
        assert(index == 6 + pattern_calls); ++pattern_calls;
        angle = 0.f; radius = 0.5f; return true;
    };
    assert(generate_spread(5, p, out, seed, random, pattern));
    assert(pattern_calls == 2 && cursor == 4);
    assert(std::fabs(out[0].x - 0.25f) < 0.00001f);
    assert(std::fabs(out[1].x - 0.30f) < 0.00001f);

    p.patterned = false; p.pellets = 1; p.recoil_index = 0.f; p.negev = true;
    values[0] = 0.5f; values[2] = 0.5f;
    assert(generate_spread(0, p, out, seed, random, no_pattern));
    assert(std::fabs(out[0].x - 0.59765625f) < 0.00001f);
    p.recoil_index = 2.5f;
    assert(generate_spread(0, p, out, seed, random, no_pattern));
    assert(std::fabs(out[0].x - 0.45f) < 0.00001f);
    p.recoil_index = 3.f;
    assert(generate_spread(0, p, out, seed, random, no_pattern));
    assert(std::fabs(out[0].x - 0.3f) < 0.00001f);
    p.patterned = true;
    auto missing_pattern = [](int, float&, float&) { return false; };
    assert(!generate_spread(0, p, out, seed, random, missing_pattern));
    p.patterned = false;
    p.pellets = 0;
    assert(!generate_spread(0, p, out, seed, random, no_pattern));
    p.pellets = max_pellets + 1;
    assert(!generate_spread(0, p, out, seed, random, no_pattern));
    p.pellets = 1; p.inaccuracy = std::numeric_limits<float>::quiet_NaN();
    assert(!generate_spread(0, p, out, seed, random, no_pattern));
    p.inaccuracy = 0.2f; p.recoil_index = -1.f;
    assert(!generate_spread(0, p, out, seed, random, no_pattern));
    p.recoil_index = 1.e20f; p.patterned = true;
    assert(!generate_spread(0, p, out, seed, random, pattern));
}
