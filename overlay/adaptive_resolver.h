#pragma once

#include "feature_helpers.h"
#include <algorithm>
#include <cmath>
#include <cstdint>

// Independent per-player yaw hypotheses. Inputs are network records, not render poses.
namespace adaptive_resolver {
enum context { standing, moving, fakewalking, airborne, context_count };
enum hypothesis { body, network, mirror, left, right, back, last_move, velocity_left, velocity_right, learned,
    start_feet_0, start_feet_1, start_feet_2, start_feet_3, start_feet_4, start_feet_5, start_feet_6, start_feet_7, hypothesis_count };

inline float angle( float value ) {
    value = std::fmod( value, 360.f );
    if ( value > 180.f ) value -= 360.f;
    if ( value < -180.f ) value += 360.f;
    return value;
}
inline float distance( float a, float b ) { return std::fabs( angle( a - b ) ); }

struct sample {
    float time{}, eye{}, body_yaw{}, speed{}, velocity_yaw{}, away{};
    bool grounded{}, fake_walk{}, velocity_valid{};
    float start_feet_yaw[ 8 ]{};
    int start_feet_count{};
    unsigned start_feet_mask{};
};
struct feedback {
    std::uint32_t ticket{};
    float time{}, relative_yaw{}, network_relative{};
    int movement{}, candidate{};
    bool hit{};
};
struct decision {
    float yaw{};
    int movement{ -1 }, candidate{ -1 };
    bool valid{}, body_update{}, alternating{};
};

inline bool valid( const sample& s ) {
    return feature_helpers::is_finite( s.time ) && s.time >= 0.f &&
        feature_helpers::is_finite( s.eye ) && std::fabs( s.eye ) <= 720.f &&
        feature_helpers::is_finite( s.body_yaw ) && std::fabs( s.body_yaw ) <= 720.f &&
        feature_helpers::is_finite( s.speed ) && s.speed >= 0.f && s.speed <= 2000.f &&
        feature_helpers::is_finite( s.away ) && std::fabs( s.away ) <= 720.f &&
        ( !s.velocity_valid || ( feature_helpers::is_finite( s.velocity_yaw ) && std::fabs( s.velocity_yaw ) <= 720.f ) );
}
inline context classify( const sample& s ) {
    return !s.grounded ? airborne : s.fake_walk ? fakewalking : s.speed > .1f ? moving : standing;
}

struct state {
    static constexpr int feedback_capacity = 32;
    bool have_previous{}, have_last_move{};
    float last_time{}, previous_body{}, last_move_yaw{}, last_move_time{};
    bool previous_ground{};
    float deltas[ 4 ]{}, delta_times[ 4 ]{};
    int delta_contexts[ 4 ]{};
    int delta_count{}, next_feedback{};
    float moving_offsets[ 4 ]{}, moving_times[ 4 ]{};
    int moving_count{};
    feedback events[ feedback_capacity ]{};

    void clear( ) { *this = state{}; }

    // Ignore duplicate records and discard pattern history across long or reversed gaps.
    void observe( const sample& s ) {
        if ( !valid( s ) || ( have_previous && s.time == last_time ) ) return;
        if ( have_previous && ( s.time < last_time || s.time - last_time > .5f ) ) {
            delta_count = 0;
            have_last_move = false;
            moving_count = 0;
        }
        for ( int i = 3; i > 0; --i ) {
            deltas[ i ] = deltas[ i - 1 ]; delta_times[ i ] = delta_times[ i - 1 ]; delta_contexts[ i ] = delta_contexts[ i - 1 ];
        }
        deltas[ 0 ] = angle( s.eye - s.body_yaw );
        delta_times[ 0 ] = s.time;
        delta_contexts[ 0 ] = classify( s );
        delta_count = std::min( delta_count + 1, 4 );
        if ( classify( s ) == moving ) {
            have_last_move = true; last_move_yaw = angle( s.body_yaw ); last_move_time = s.time;
            if ( s.speed >= 5.f ) {
                for ( int i = 3; i > 0; --i ) { moving_offsets[ i ] = moving_offsets[ i - 1 ]; moving_times[ i ] = moving_times[ i - 1 ]; }
                moving_offsets[ 0 ] = angle( s.body_yaw - s.eye ); moving_times[ 0 ] = s.time;
                moving_count = std::min( moving_count + 1, 4 );
            }
        }
        previous_ground = s.grounded;
        previous_body = s.body_yaw;
        last_time = s.time;
        have_previous = true;
    }

    bool alternates( ) const {
        return delta_count == 4 && delta_times[ 0 ] > delta_times[ 3 ] &&
            delta_contexts[ 0 ] == delta_contexts[ 1 ] && delta_contexts[ 0 ] == delta_contexts[ 2 ] && delta_contexts[ 0 ] == delta_contexts[ 3 ] &&
            delta_times[ 0 ] - delta_times[ 3 ] <= .5f && distance( deltas[ 0 ], deltas[ 2 ] ) <= 12.f &&
            distance( deltas[ 1 ], deltas[ 3 ] ) <= 12.f && distance( deltas[ 0 ], deltas[ 1 ] ) >= 30.f;
    }

    bool stable_moving_offset( float now, float& out ) const {
        if ( moving_count < 4 || now < moving_times[ 0 ] || now - moving_times[ 0 ] > 1.5f ||
            moving_times[ 0 ] - moving_times[ 3 ] > .5f ) return false;
        float x = 0.f, y = 0.f;
        for ( float value : moving_offsets ) {
            const float radians = value * .017453292519943295f;
            x += std::cos( radians ); y += std::sin( radians );
        }
        if ( x * x + y * y < 1.f ) return false;
        const float mean = angle( std::atan2( y, x ) * 57.29577951308232f );
        for ( float value : moving_offsets ) if ( distance( value, mean ) > 15.f ) return false;
        out = mean;
        return true;
    }

    void add_feedback( std::uint32_t ticket, int movement, int candidate, float yaw, float body_yaw, float network_yaw, float time, bool hit ) {
        if ( !ticket || movement < 0 || movement >= context_count || candidate < 0 || candidate >= hypothesis_count ||
            !feature_helpers::is_finite( yaw ) || !feature_helpers::is_finite( body_yaw ) || !feature_helpers::is_finite( network_yaw ) ||
            !feature_helpers::is_finite( time ) || std::fabs( yaw ) > 720.f || std::fabs( body_yaw ) > 720.f ||
            std::fabs( network_yaw ) > 720.f || time < 0.f ) return;
        for ( auto& event : events ) if ( event.ticket == ticket ) { event = {}; break; }
        events[ next_feedback ] = { ticket, time, angle( yaw - body_yaw ), angle( network_yaw - body_yaw ), movement, candidate, hit };
        next_feedback = ( next_feedback + 1 ) % feedback_capacity;
    }
    void remove_feedback( std::uint32_t ticket ) {
        if ( !ticket ) return;
        for ( auto& event : events ) if ( event.ticket == ticket ) { event = {}; return; }
    }

    decision choose( const sample& s, bool observed_body_change ) const {
        decision out;
        if ( !valid( s ) ) return out;
        const context movement = classify( s );
        out.movement = movement;
        out.body_update = observed_body_change && s.grounded && movement != moving;
        out.alternating = alternates( ) && delta_contexts[ 0 ] == movement;
        if ( out.body_update ) {
            out.valid = true; out.candidate = body; out.yaw = angle( s.body_yaw ); return out;
        }

        const bool last_valid = have_last_move && s.time >= last_move_time && s.time - last_move_time <= 1.5f;
        float moving_offset{};
        const bool learned_valid = movement != moving && stable_moving_offset( s.time, moving_offset );
        const float candidates[ hypothesis_count ] = {
            s.body_yaw, s.eye, 2.f * s.body_yaw - s.eye, s.body_yaw + 58.f, s.body_yaw - 58.f,
            s.away + 180.f, last_move_yaw, s.velocity_yaw + 90.f, s.velocity_yaw - 90.f, s.eye + moving_offset,
            s.start_feet_yaw[ 0 ], s.start_feet_yaw[ 1 ], s.start_feet_yaw[ 2 ], s.start_feet_yaw[ 3 ],
            s.start_feet_yaw[ 4 ], s.start_feet_yaw[ 5 ], s.start_feet_yaw[ 6 ], s.start_feet_yaw[ 7 ]
        };
        float best = -1000.f;
        for ( int i = 0; i < hypothesis_count; ++i ) {
            if ( i >= start_feet_0 && ( movement != moving || s.start_feet_count < 1 || s.start_feet_count > 8 ||
                !( s.start_feet_mask & ( 1u << ( i - start_feet_0 ) ) ) || !feature_helpers::is_finite( candidates[ i ] ) ||
                std::fabs( candidates[ i ] ) > 180.f ) ) continue;
            if ( ( i == last_move && !last_valid ) || ( i == learned && !learned_valid ) ||
                 ( ( i == velocity_left || i == velocity_right ) && ( movement != airborne || !s.velocity_valid ) ) ) continue;
            const float yaw = angle( candidates[ i ] );
            const float relative = angle( yaw - s.body_yaw );
            float score = i == body ? ( movement == moving ? 3.f : .8f ) :
                i == learned ? 1.25f : i == last_move ? 1.1f : i == back ? .7f : .4f;
            if ( i >= start_feet_0 ) score = s.start_feet_count == 1 ? 3.25f : 2.75f;
            if ( out.alternating && i == mirror ) score += .5f;
            if ( movement == airborne && ( i == velocity_left || i == velocity_right ) ) score += .5f;
            for ( const auto& event : events ) {
                if ( !event.ticket || event.movement != movement || s.time < event.time || s.time - event.time > 5.f ) continue;
                // Keep opposite phases of an observed alternating pattern separate.
                if ( out.alternating && distance( event.network_relative, angle( s.eye - s.body_yaw ) ) > 20.f ) continue;
                const float diff = distance( relative, event.relative_yaw );
                // Similar yaws share evidence, even if their hypothesis names differ.
                if ( diff <= 12.f ) score += event.hit ? 3.f : -3.f;
                else if ( i == event.candidate ) score += event.hit ? .2f : -.25f;
            }
            if ( score > best ) { best = score; out.valid = true; out.candidate = i; out.yaw = yaw; }
        }
        return out;
    }
};
}
