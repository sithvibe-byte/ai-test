#pragma once

#include "feature_helpers.h"
#include <algorithm>
#include <array>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <cstring>

namespace foot_yaw {
constexpr std::size_t direction_count = 8;
constexpr std::size_t sequence_size = 212;
struct tags { std::array< float, direction_count > cycle{}; unsigned present{}; };
struct candidates { std::array< float, direction_count > yaw{}; unsigned present{}; int count{}; };

inline bool range( std::size_t offset, std::size_t length, std::size_t size ) {
    return offset <= size && length <= size - offset;
}
template< typename T >
inline bool read( const std::uint8_t* data, std::size_t size, std::size_t offset, T& out ) {
    if( !data || !range( offset, sizeof( T ), size ) ) return false;
    std::memcpy( &out, data + offset, sizeof( T ) );
    return true;
}

inline bool movement_start( bool current_ground, bool previous_ground, bool previous_dormant,
    bool current_fake_walk, bool previous_fake_walk, float current_speed, float previous_speed,
    float previous_weight, int lag, float elapsed, float interval ) {
    return current_ground && previous_ground && !previous_dormant && !current_fake_walk && !previous_fake_walk &&
        feature_helpers::is_finite( current_speed ) && current_speed > .1f && current_speed <= 2000.f &&
        feature_helpers::is_finite( previous_speed ) && previous_speed >= 0.f && previous_speed <= .1f &&
        feature_helpers::is_finite( previous_weight ) && previous_weight <= 0.f && previous_weight >= -0.001f &&
        lag == 1 && feature_helpers::is_finite( elapsed ) && feature_helpers::is_finite( interval ) &&
        interval >= .005f && interval <= .1f && elapsed >= interval * .5f && elapsed <= interval * 1.5f;
}

// The 2018 model format uses a 212-byte sequence descriptor and 12-byte tags.
// Reject invalid ranges and unknown model versions before inspecting any tag.
inline bool read_tags( const std::uint8_t* model, std::size_t size, std::size_t sequence, tags& out ) {
    out = {};
    std::uint32_t magic{}; std::int32_t version{}, length{}, base_delta{}, tag_offset{}, count{};
    if( !read( model, size, 0, magic ) || magic != 0x54534449u ||
        !read( model, size, 4, version ) || version != 49 || !read( model, size, 0x4c, length ) ||
        length < 0 || static_cast< std::size_t >( length ) > size ||
        !range( sequence, sequence_size, static_cast< std::size_t >( length ) ) ||
        !read( model, size, sequence, base_delta ) ||
        static_cast< std::int64_t >( sequence ) + base_delta != 0 ||
        !read( model, size, sequence + 0xc0, tag_offset ) ||
        !read( model, size, sequence + 0xc4, count ) || count <= 0 || count > 256 ) return false;
    const std::int64_t first = static_cast< std::int64_t >( sequence ) + tag_offset;
    if( first < 0 || !range( static_cast< std::size_t >( first ), static_cast< std::size_t >( count ) * 12,
        static_cast< std::size_t >( length ) ) ) return false;
    static const char* const names[ direction_count ] = {
        "ANIMTAG_STARTCYCLE_N", "ANIMTAG_STARTCYCLE_NE", "ANIMTAG_STARTCYCLE_E", "ANIMTAG_STARTCYCLE_SE",
        "ANIMTAG_STARTCYCLE_S", "ANIMTAG_STARTCYCLE_SW", "ANIMTAG_STARTCYCLE_W", "ANIMTAG_STARTCYCLE_NW"
    };
    for( int i = 0; i < count; ++i ) {
        const std::size_t at = static_cast< std::size_t >( first ) + static_cast< std::size_t >( i ) * 12;
        std::int32_t id{}, name_offset{}; float cycle{};
        if( !read( model, size, at, id ) || !read( model, size, at + 4, cycle ) ||
            !read( model, size, at + 8, name_offset ) || !feature_helpers::is_finite( cycle ) ||
            cycle < 0.f || cycle >= 1.f ) continue;
        int direction = id >= 1 && id <= 8 ? id - 1 : -1;
        if( id == 0 ) {
            const std::int64_t name_at = static_cast< std::int64_t >( at ) + name_offset;
            if( name_at < 0 || static_cast< std::size_t >( name_at ) >= static_cast< std::size_t >( length ) ) continue;
            const std::size_t available = static_cast< std::size_t >( length ) - static_cast< std::size_t >( name_at );
            const char* text = reinterpret_cast< const char* >( model + static_cast< std::size_t >( name_at ) );
            for( std::size_t j = 0; j < direction_count; ++j ) {
                const std::size_t n = std::strlen( names[ j ] );
                if( n < available && std::memcmp( text, names[ j ], n ) == 0 && text[ n ] == '\0' ) {
                    direction = static_cast< int >( j );
                    break;
                }
            }
        }
        if( direction < 0 || ( out.present & ( 1u << direction ) ) ) continue;
        out.cycle[ static_cast< std::size_t >( direction ) ] = cycle;
        out.present |= 1u << direction;
    }
    return out.present != 0;
}

inline float normalized_yaw( float yaw ) {
    yaw = std::fmod( yaw, 360.f );
    if( yaw > 180.f ) yaw -= 360.f;
    if( yaw < -180.f ) yaw += 360.f;
    return yaw;
}
inline candidates estimate( const tags& tags, float vx, float vy, float increment, float observed_cycle ) {
    candidates out;
    if( !feature_helpers::is_finite( vx ) || !feature_helpers::is_finite( vy ) ||
        !feature_helpers::is_finite( increment ) || !feature_helpers::is_finite( observed_cycle ) ||
        std::fabs( vx ) > 2000.f || std::fabs( vy ) > 2000.f || ( vx == 0.f && vy == 0.f ) ||
        increment < 0.f || increment > 1.f || observed_cycle < 0.f || observed_cycle > 1.f ) return out;
    static const float movement_yaw[ direction_count ] = { 180.f, 135.f, 90.f, 45.f, 0.f, -45.f, -90.f, -135.f };
    const float raw = std::atan2( -vy, -vx ) * 57.29577951308232f;
    const float cycle = observed_cycle == 1.f ? 0.f : observed_cycle;
    for( std::size_t i = 0; i < direction_count; ++i ) {
        if( !( tags.present & ( 1u << i ) ) || !feature_helpers::is_finite( tags.cycle[ i ] ) ||
            tags.cycle[ i ] < 0.f || tags.cycle[ i ] >= 1.f ) continue;
        const float expected = std::fmod( tags.cycle[ i ] + increment, 1.f );
        const float difference = std::fabs( expected - cycle );
        if( std::min( difference, 1.f - difference ) <= .0015f ) {
            out.yaw[ i ] = normalized_yaw( raw - movement_yaw[ i ] );
            out.present |= 1u << i;
            ++out.count;
        }
    }
    return out;
}
}
