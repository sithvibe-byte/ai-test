#pragma once

#include <cstring>

namespace bone_cache_isolation {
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
