#include "../overlay/bone_cache_isolation.h"
#include <cassert>
#include <cstdint>

struct Bone { int value; };
struct MockCache { Bone* m_pCachedBones; int m_CachedBoneCount; };
struct MockAccessor { Bone* m_pBones; int m_ReadableBones, m_WritableBones; };
struct MockPlayer {
    Bone live[3]{{1},{2},{3}};
    MockCache cache{live,3};
    MockAccessor accessor{live,0,0};
    int origin{}, mins{}, maxs{}, abs_origin{}, abs_angles{}, setups{};
    bool valid{}, succeeds{true};
    int& m_vecOrigin() { return origin; }
    int& m_vecMins() { return mins; }
    int& m_vecMaxs() { return maxs; }
    void SetAbsAngles(int a) { abs_angles=a; valid=false; }
    void SetAbsOrigin(int a) { abs_origin=a; valid=false; }
    bool SetupBones(void*, int, int, float) {
        ++setups;
        if (!succeeds) return false;
        live[0].value=origin; valid=true; return true;
    }
    MockCache& m_BoneCache() { return cache; }
    MockAccessor& m_BoneAccessor() { return accessor; }
    int trace() { if (!valid) SetupBones(nullptr,-1,1,0.f); return live[0].value; }
};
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
    MockPlayer player;
    const Bone historical[3]{{42},{43},{44}};
    assert( bone_cache_isolation::install_record( &player, true, historical, 9, 1, 2, 3, 10.f, 1 ) );
    assert( player.trace() == 42 && player.live[1].value == 43 && player.live[2].value == 44 );
    assert( player.setups == 1 && player.origin == 9 && player.abs_origin == 9 && player.abs_angles == 3 );
    player.succeeds = false;
    assert( !bone_cache_isolation::install_record( &player, true, historical, 9, 1, 2, 3, 10.f, 1 ) );
    player.succeeds = true;
    player.accessor.m_pBones = other;
    assert( !bone_cache_isolation::install_record( &player, true, historical, 9, 1, 2, 3, 10.f, 1 ) );
    player.accessor.m_pBones = player.live;
    player.cache.m_CachedBoneCount = 129;
    assert( !bone_cache_isolation::install_record( &player, true, historical, 9, 1, 2, 3, 10.f, 1 ) );
    assert( !bone_cache_isolation::install_record( &player, false, historical, 9, 1, 2, 3, 10.f, 1 ) );
}
