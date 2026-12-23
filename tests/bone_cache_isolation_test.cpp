#include "../overlay/bone_cache_isolation.h"
#include <cassert>
#include <cstdint>

struct Bone { int value; };
int main( ) {
    Bone live[ 3 ] = { { 1 }, { 2 }, { 3 } };
    Bone other[ 3 ] = { { 7 }, { 8 }, { 9 } };
    int readable = 1, writable = 2;
    std::uint32_t counter = 3;
    float time = 4.f;
    bone_cache_isolation::snapshot< Bone, std::uint32_t > saved( live, 3, live, readable, writable, counter, time );
    live[ 0 ].value = 99; readable = 9; writable = 9; counter = 9; time = 9.f;
    assert( saved.restore( live, 3, live, readable, writable, counter, time ) );
    assert( live[ 0 ].value == 1 && live[ 1 ].value == 2 && live[ 2 ].value == 3 );
    assert( readable == 1 && writable == 2 && counter == 3 && time == 4.f );
    assert( !saved.restore( other, 3, other, readable, writable, counter, time ) );
    assert( !saved.restore( live, 2, live, readable, writable, counter, time ) );
    assert( !saved.restore( live, 3, other, readable, writable, counter, time ) );
    bone_cache_isolation::snapshot< Bone, std::uint32_t > invalid( live, 129, live, 0, 0, 0, 0.f );
    assert( !invalid.restore( live, 129, live, readable, writable, counter, time ) );
    bone_cache_isolation::snapshot< Bone, std::uint32_t > missing( nullptr, 0, nullptr, 0, 0, 0, 0.f );
    assert( !missing.restore( nullptr, 0, nullptr, readable, writable, counter, time ) );
    bone_cache_isolation::snapshot< Bone, std::uint32_t > split( live, 3, other, 0, 0, 0, 0.f );
    assert( !split.restore( live, 3, other, readable, writable, counter, time ) );
}
