#pragma once

#include <cstring>

namespace bone_cache_isolation {
// Set the pose first, refresh the engine's cache metadata, then replace its
// matrices. A trace must not rebuild live bones over the historical record.
template <typename Player, typename Bone, typename Vector, typename Angles>
bool install_record( Player* player, bool setup, const Bone* bones, const Vector& origin,
                     const Vector& mins, const Vector& maxs, const Angles& angles,
                     float now, int hitbox_mask ) {
    if ( !player || !setup || !bones ) return false;
    player->m_vecOrigin( ) = origin;
    player->m_vecMins( ) = mins;
    player->m_vecMaxs( ) = maxs;
    player->SetAbsAngles( angles );
    player->SetAbsOrigin( origin );
    if ( !player->SetupBones( nullptr, -1, hitbox_mask, now ) ) return false;
    auto& cache = player->m_BoneCache( );
    auto& accessor = player->m_BoneAccessor( );
    if ( !cache.m_pCachedBones || cache.m_pCachedBones != accessor.m_pBones ||
         cache.m_CachedBoneCount < 1 || cache.m_CachedBoneCount > 128 ) return false;
    std::memcpy( cache.m_pCachedBones, bones, sizeof( Bone ) * static_cast< unsigned >( cache.m_CachedBoneCount ) );
    return true;
}

// Preserve the engine's render cache while historical matrices are generated.
template <typename Bone, typename Counter, int Capacity = 128>
class snapshot {
    Bone bones_[ Capacity ];
    Bone* pointer_{};
    int count_{}, readable_{}, writable_{};
    Counter counter_{};
    float setup_time_{};
    bool valid_{};
public:
    snapshot( Bone* cached, int count, Bone* accessor, int readable, int writable,
        Counter counter, float setup_time )
        : pointer_( cached ), count_( count ), readable_( readable ), writable_( writable ),
          counter_( counter ), setup_time_( setup_time ) {
        if ( cached && cached == accessor && count > 0 && count <= Capacity ) {
            std::memcpy( bones_, cached, sizeof( Bone ) * static_cast< unsigned >( count ) );
            valid_ = true;
        }
    }

    bool restore( Bone* cached, int count, Bone* accessor, int& readable, int& writable,
        Counter& counter, float& setup_time ) const {
        if ( !valid_ || cached != pointer_ || accessor != pointer_ || count != count_ ) return false;
        std::memcpy( cached, bones_, sizeof( Bone ) * static_cast< unsigned >( count_ ) );
        readable = readable_;
        writable = writable_;
        counter = counter_;
        setup_time = setup_time_;
        return true;
    }
};
}
