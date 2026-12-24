#pragma once

#include "feature_helpers.h"
#include "twist_math.h"
#include <algorithm>
#include <cmath>
#include <cstdint>

// Independent per-player yaw hypotheses. Inputs are network records, not render poses.
namespace adaptive_resolver {
enum context { standing, moving, fakewalking, airborne, context_count };
enum hypothesis { body, network, mirror, left, right, back, last_move, velocity_left, velocity_right, learned,
    start_feet_0, start_feet_1, start_feet_2, start_feet_3, start_feet_4, start_feet_5, start_feet_6, start_feet_7,
    layer_side, layer_opposite, twist_midpoint, twist_positive, twist_negative, twist_moving, previous_air, hypothesis_count };

inline float angle( float value ) {
    value = std::fmod( value, 360.f );
    if ( value > 180.f ) value -= 360.f;
    if ( value < -180.f ) value += 360.f;
    return value;
}
inline float distance( float a, float b ) { return std::fabs( angle( a - b ) ); }
// Shot tickets wrap, skip zero, and are compared only within the small history.
inline bool newer_ticket( std::uint32_t a, std::uint32_t b ) {
    return a != b && a - b < 0x80000000u;
}

// Only the snippet's unambiguous lean branch is available without simulated layers.
struct layer_input {
    float speed{}, movement_weight{}, strafe_weight{}, lean_weight{}, max_yaw{};
    int lag{}, adjust_sequence{};
    float adjust_weight{}, adjust_cycle{};
    bool shot{}, previous_shot{};
};
struct layer_result { float offset{}; bool valid{}; };
inline layer_result layer_offset( const layer_input& in ) {
    layer_result out;
    if ( in.shot || in.previous_shot || !feature_helpers::is_finite( in.speed ) || in.speed < 0.f || in.speed > 2000.f ||
         !feature_helpers::is_finite( in.movement_weight ) || in.movement_weight < 0.f || in.movement_weight > 1.f ||
         !feature_helpers::is_finite( in.strafe_weight ) || std::fabs( in.strafe_weight ) >= .001f ||
         !feature_helpers::is_finite( in.lean_weight ) || std::fabs( in.lean_weight ) <= .001f || std::fabs( in.lean_weight ) > 1.f ||
         !feature_helpers::is_finite( in.adjust_weight ) || !feature_helpers::is_finite( in.adjust_cycle ) ||
         ( in.speed <= 1.f && in.lag <= 1 ) || ( in.speed > 1.f && in.movement_weight == 0.f ) ) return out;
    const float maximum = feature_helpers::is_finite( in.max_yaw ) && in.max_yaw >= 29.f && in.max_yaw <= 180.f ?
        std::min( in.max_yaw, 60.f ) : 58.f;
    const float dynamic_max = maximum - ( maximum - 29.f ) * std::min( in.speed / 260.f, 1.f );
    const float amount = in.movement_weight == 0.f ? maximum :
        std::min( ( 1.f - in.movement_weight ) * 10000.f, in.speed > 1.f ? dynamic_max : maximum );
    if ( amount <= .001f ) return out;
    float side = in.lean_weight < 0.f ? -1.f : 1.f;
    if ( in.adjust_sequence == 979 && in.adjust_weight == 0.f && in.adjust_cycle == 0.f ) side = -side;
    out.offset = side * amount;
    out.valid = true;
    return out;
}

struct sample {
    float time{}, eye{}, body_yaw{}, speed{}, velocity_yaw{}, away{};
    bool grounded{}, fake_walk{}, velocity_valid{};
    float start_feet_yaw[ 8 ]{};
    int start_feet_count{};
    unsigned start_feet_mask{};
    float layer_offset{};
    bool layer_valid{};
    float twist_positive_yaw{}, twist_negative_yaw{}, twist_moving_yaw{};
    bool twist_standing_valid{}, twist_moving_valid{};
    float previous_air_yaw{};
    bool previous_air_valid{};
    bool reliable_move{ true }, position_valid{};
    float position_x{}, position_y{}, position_z{};
};
struct feedback {
    std::uint32_t ticket{}, revision{};
    float time{}, relative_yaw{}, network_relative{}, body_yaw{};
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
        ( !s.velocity_valid || ( feature_helpers::is_finite( s.velocity_yaw ) && std::fabs( s.velocity_yaw ) <= 720.f ) ) &&
        ( !s.position_valid || ( feature_helpers::is_finite( s.position_x ) && feature_helpers::is_finite( s.position_y ) &&
            feature_helpers::is_finite( s.position_z ) && std::fabs( s.position_x ) <= 1000000.f &&
            std::fabs( s.position_y ) <= 1000000.f && std::fabs( s.position_z ) <= 1000000.f ) );
}
inline context classify( const sample& s ) {
    return !s.grounded ? airborne : s.fake_walk ? fakewalking : s.speed > .1f ? moving : standing;
}

// The moving-body anchor is an estimate, not the opponent's hidden feet state.
inline void model_twist( sample& s, const twist_math::sample& input ) {
    s.twist_standing_valid = s.twist_moving_valid = false;
    twist_math::result predicted{};
    if ( !s.grounded || s.fake_walk || !twist_math::simulate( input, predicted ) ) return;
    if ( classify( s ) == standing ) {
        s.twist_standing_valid = twist_math::select_standing_yaw( predicted, 1, 85.f, s.twist_positive_yaw ) &&
            twist_math::select_standing_yaw( predicted, -1, 85.f, s.twist_negative_yaw );
    } else if ( classify( s ) == moving ) {
        s.twist_moving_valid = twist_math::select_yaw( s.eye, input.feet_yaw, predicted, s.twist_moving_yaw );
    }
}

struct state {
    static constexpr int feedback_capacity = 32;
    bool have_previous{}, have_last_move{};
    float last_time{}, previous_body{}, last_move_yaw{}, last_move_time{};
    bool previous_ground{}, last_position_valid{};
    float last_position_x{}, last_position_y{}, last_position_z{};
    float deltas[ 4 ]{}, delta_times[ 4 ]{};
    int delta_contexts[ 4 ]{};
    int delta_count{}, next_feedback{};
    float moving_offsets[ 4 ]{}, moving_times[ 4 ]{};
    int moving_count{};
    std::uint32_t feedback_revision{};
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
        const float delta = angle( s.eye - s.body_yaw );
        const context movement = classify( s );
        // Keep distinct phases rather than letting repeated packets erase the pattern.
        if ( delta_count && delta_contexts[ 0 ] == movement && distance( delta, deltas[ 0 ] ) <= 12.f ) {
            delta_times[ 0 ] = s.time;
        } else {
            for ( int i = 3; i > 0; --i ) {
                deltas[ i ] = deltas[ i - 1 ]; delta_times[ i ] = delta_times[ i - 1 ]; delta_contexts[ i ] = delta_contexts[ i - 1 ];
            }
            deltas[ 0 ] = delta;
            delta_times[ 0 ] = s.time;
            delta_contexts[ 0 ] = movement;
            delta_count = std::min( delta_count + 1, 4 );
        }
        if ( movement == moving && s.speed >= 5.f ) {
            if ( s.reliable_move ) {
                have_last_move = true; last_move_yaw = angle( s.body_yaw ); last_move_time = s.time;
                last_position_valid = s.position_valid;
                last_position_x = s.position_x; last_position_y = s.position_y; last_position_z = s.position_z;
                for ( int i = 3; i > 0; --i ) { moving_offsets[ i ] = moving_offsets[ i - 1 ]; moving_times[ i ] = moving_times[ i - 1 ]; }
                moving_offsets[ 0 ] = angle( s.body_yaw - s.eye ); moving_times[ 0 ] = s.time;
                moving_count = std::min( moving_count + 1, 4 );
            } else {
                // A newer untrusted movement record makes the old moving yaw stale.
                have_last_move = false; last_position_valid = false; moving_count = 0;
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
        if ( ++feedback_revision == 0 ) ++feedback_revision;
        events[ next_feedback ] = { ticket, feedback_revision, time, angle( yaw - body_yaw ), angle( network_yaw - body_yaw ), angle( body_yaw ), movement, candidate, hit };
        next_feedback = ( next_feedback + 1 ) % feedback_capacity;
    }
    void remove_feedback( std::uint32_t ticket ) {
        if ( !ticket ) return;
        for ( auto& event : events ) if ( event.ticket == ticket ) { event = {}; return; }
    }

    // Records reconstructed before this feedback can retain a now-disfavored pose.
    bool missed_record( float time, int movement, int candidate, float yaw, float body_yaw, float network_yaw, std::uint32_t revision ) const {
        if ( !feature_helpers::is_finite( time ) || !feature_helpers::is_finite( yaw ) ||
             !feature_helpers::is_finite( body_yaw ) || !feature_helpers::is_finite( network_yaw ) ||
             time < 0.f || std::fabs( yaw ) > 720.f || std::fabs( body_yaw ) > 720.f || std::fabs( network_yaw ) > 720.f ||
             movement < 0 || movement >= context_count || candidate < 0 || candidate >= hypothesis_count ) return false;
        const float network_relative = angle( network_yaw - body_yaw );
        const bool separate_phase = alternates( ) && delta_contexts[ 0 ] == movement;
        const feedback* latest = nullptr;
        for ( const auto& event : events ) {
            if ( !event.ticket || std::fabs( event.time - time ) > .5f || event.movement != movement ||
                 distance( body_yaw, event.body_yaw ) > 12.f || distance( yaw, event.body_yaw + event.relative_yaw ) > 12.f ||
                 ( separate_phase && distance( network_relative, event.network_relative ) > 20.f ) ) continue;
            if ( !latest || newer_ticket( event.ticket, latest->ticket ) ) latest = &event;
        }
        return latest && newer_ticket( latest->revision, revision ) && !latest->hit;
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

        const float dx = s.position_x - last_position_x, dy = s.position_y - last_position_y, dz = s.position_z - last_position_z;
        const bool position_matches = ( !s.position_valid && !last_position_valid ) ||
            ( s.position_valid && last_position_valid && dx * dx + dy * dy + dz * dz <= 64.f * 64.f );
        const bool last_valid = have_last_move && position_matches && s.time >= last_move_time && s.time - last_move_time <= 1.5f;
        float moving_offset{};
        const bool learned_valid = movement != moving && last_valid && stable_moving_offset( s.time, moving_offset );
        const float twist_center = out.alternating ? angle( s.body_yaw + deltas[ 0 ] + angle( deltas[ 1 ] - deltas[ 0 ] ) * .5f ) : s.body_yaw;
        const float candidates[ hypothesis_count ] = {
            s.body_yaw, s.eye, 2.f * s.body_yaw - s.eye, s.body_yaw + 58.f, s.body_yaw - 58.f,
            s.away + 180.f, last_move_yaw, s.velocity_yaw + 90.f, s.velocity_yaw - 90.f, s.eye + moving_offset,
            s.start_feet_yaw[ 0 ], s.start_feet_yaw[ 1 ], s.start_feet_yaw[ 2 ], s.start_feet_yaw[ 3 ],
            s.start_feet_yaw[ 4 ], s.start_feet_yaw[ 5 ], s.start_feet_yaw[ 6 ], s.start_feet_yaw[ 7 ],
            s.eye + s.layer_offset, s.eye - s.layer_offset, twist_center,
            s.twist_positive_yaw, s.twist_negative_yaw, s.twist_moving_yaw, s.previous_air_yaw
        };
        // Movement, age and phase are shared by every candidate.
        const feedback* eligible[ feedback_capacity ]{};
        int eligible_count = 0;
        const float network_phase = out.alternating ? angle( s.eye - s.body_yaw ) : 0.f;
        for ( const auto& event : events ) {
            if ( !event.ticket || event.movement != movement || s.time < event.time || s.time - event.time > 5.f ) continue;
            if ( out.alternating && distance( event.network_relative, network_phase ) > 20.f ) continue;
            eligible[ eligible_count++ ] = &event;
        }
        float best = -1000.f;
        for ( int i = 0; i < hypothesis_count; ++i ) {
            if ( i >= start_feet_0 && i <= start_feet_7 && ( movement != moving || s.start_feet_count < 1 || s.start_feet_count > 8 ||
                !( s.start_feet_mask & ( 1u << ( i - start_feet_0 ) ) ) || !feature_helpers::is_finite( candidates[ i ] ) ||
                std::fabs( candidates[ i ] ) > 180.f ) ) continue;
            if ( ( i == layer_side || i == layer_opposite ) &&
                 ( !s.layer_valid || !s.grounded || !feature_helpers::is_finite( s.layer_offset ) ||
                   std::fabs( s.layer_offset ) <= .001f || std::fabs( s.layer_offset ) > 60.f ) ) continue;
            if ( i == twist_midpoint && !out.alternating ) continue;
            if ( i == previous_air && ( movement != airborne || !s.previous_air_valid ||
                 !feature_helpers::is_finite( s.previous_air_yaw ) || std::fabs( s.previous_air_yaw ) > 180.f ) ) continue;
            if ( ( ( i == twist_positive || i == twist_negative ) && ( movement != standing || !s.twist_standing_valid ) ) ||
                 ( i == twist_moving && ( movement != moving || !s.twist_moving_valid ) ) ||
                 ( i >= twist_positive && ( !feature_helpers::is_finite( candidates[ i ] ) || std::fabs( candidates[ i ] ) > 180.f ) ) ) continue;
            if ( ( i == last_move && !last_valid ) || ( i == learned && !learned_valid ) ||
                 ( ( i == velocity_left || i == velocity_right ) && ( movement != airborne || !s.velocity_valid ) ) ) continue;
            const float yaw = angle( candidates[ i ] );
            const float relative = angle( yaw - s.body_yaw );
            float score = i == body ? ( movement == moving ? 3.f : .8f ) :
                i == learned ? 1.25f : i == last_move ? 1.1f : i == back ? .7f : .4f;
            if ( i >= start_feet_0 && i <= start_feet_7 ) score = s.start_feet_count == 1 ? 3.25f : 2.75f;
            if ( i == layer_side ) score = movement == moving ? 3.1f : 1.35f;
            if ( i == last_move && !learned_valid && movement == standing && s.time - last_move_time <= .22f ) score = 1.6f;
            if ( i == twist_midpoint ) score = distance( yaw, s.body_yaw ) <= 12.f ? -.1f : ( movement == moving ? 3.05f : 1.5f );
            // Hidden commands and strength are unknown, so prefer existing evidence
            // until feedback makes a modeled candidate more plausible.
            if ( i == twist_positive || i == twist_negative ) score = .75f;
            if ( i == twist_moving ) score = 2.9f;
            if ( i == previous_air ) score = 1.f;
            if ( out.alternating && i == mirror ) score += .5f;
            if ( movement == airborne && ( i == velocity_left || i == velocity_right ) ) score += .5f;
            // Keep the latest relevant outcomes for this yaw. Older hits must not
            // outweigh an indefinitely long run of newer misses (and vice versa).
            const feedback* recent[ 3 ]{};
            for ( int n = 0; n < eligible_count; ++n ) {
                const feedback* event = eligible[ n ];
                const float diff = distance( relative, event->relative_yaw );
                if ( diff > 12.f && i != event->candidate ) continue;
                for ( int slot = 0; slot < 3; ++slot ) {
                    if ( recent[ slot ] && !newer_ticket( event->ticket, recent[ slot ]->ticket ) ) continue;
                    for ( int shift = 2; shift > slot; --shift ) recent[ shift ] = recent[ shift - 1 ];
                    recent[ slot ] = event;
                    break;
                }
            }
            for ( const auto* event : recent ) {
                if ( !event ) break;
                const float diff = distance( relative, event->relative_yaw );
                // Similar yaws share evidence, even if their hypothesis names differ.
                if ( diff <= 12.f ) score += event->hit ? 3.f : -3.f;
                else score += event->hit ? .2f : -.25f;
            }
            if ( score > best ) { best = score; out.valid = true; out.candidate = i; out.yaw = yaw; }
        }
        return out;
    }
};
}
