#include "../overlay/adaptive_resolver.h"
#include <cassert>
#include <limits>

int main( ) {
    using namespace adaptive_resolver;
    sample s{ 1.f, 45.f, 0.f, 100.f, 0.f, 0.f, true, false, true };
    state player;
    player.observe( s );
    decision first = player.choose( s, false );
    assert( first.valid && first.movement == moving && first.candidate == body && first.yaw == 0.f );
    player.add_feedback( 1, first.movement, first.candidate, first.yaw, s.body_yaw, s.eye, s.time, false );
    decision after_miss = player.choose( s, false );
    assert( after_miss.valid && distance( after_miss.yaw, first.yaw ) > 12.f );
    player.remove_feedback( 1 );
    assert( player.choose( s, false ).candidate == body );
    player.add_feedback( 2, after_miss.movement, after_miss.candidate, after_miss.yaw, s.body_yaw, s.eye, s.time, true );
    assert( player.choose( s, false ).candidate == after_miss.candidate );
    // Contexts do not share feedback, and entries expire instead of contaminating new records.
    s.speed = 0.f;
    assert( player.choose( s, false ).movement == standing );
    s.speed = 100.f; s.time = 7.f;
    assert( player.choose( s, false ).candidate == body );

    player.clear( );
    s.time = 10.f; s.speed = 100.f; s.body_yaw = 0.f;
    for ( int i = 0; i < 4; ++i ) {
        s.time = 10.f + static_cast< float >( i ) * .1f; s.eye = i % 2 ? -60.f : 60.f;
        player.observe( s );
    }
    assert( player.alternates( ) );
    player.observe( s );
    assert( player.alternates( ) ); // repeated record does not advance history
    decision phase = player.choose( s, false );
    player.add_feedback( 3, phase.movement, phase.candidate, phase.yaw, s.body_yaw, s.eye, s.time, false );
    assert( player.choose( s, false ).candidate != body );
    s.time += .1f; s.eye = 60.f; player.observe( s );
    assert( player.alternates( ) && player.choose( s, false ).candidate == body );
    s.speed = 0.f;
    assert( !player.choose( s, false ).alternating ); // different movement state
    s.speed = 100.f;
    s.time += 1.f; player.observe( s );
    assert( !player.alternates( ) );
    s.speed = 0.f;
    decision update = player.choose( s, true );
    assert( update.valid && update.body_update && update.yaw == 0.f );
    s.grounded = false;
    assert( player.choose( s, false ).movement == airborne );
    s.grounded = true; s.fake_walk = true;
    assert( player.choose( s, false ).movement == fakewalking );
    s.eye = std::numeric_limits<float>::quiet_NaN( );
    assert( !player.choose( s, false ).valid );
    player.clear( );
    assert( !player.have_previous && !player.have_last_move );

    layer_input layer{};
    layer.speed = 130.f; layer.movement_weight = .5f; layer.lean_weight = .4f; layer.max_yaw = 58.f; layer.lag = 2;
    auto estimate = layer_offset( layer );
    assert( estimate.valid && std::fabs( estimate.offset - 43.5f ) < .01f );
    layer.adjust_sequence = 979; layer.adjust_weight = layer.adjust_cycle = 0.f;
    assert( layer_offset( layer ).offset < 0.f );
    layer.adjust_sequence = 1; layer.movement_weight = 0.f; assert( !layer_offset( layer ).valid );
    layer.speed = 0.f;
    assert( layer_offset( layer ).offset == 58.f );
    layer.lag = 1; assert( !layer_offset( layer ).valid ); layer.lag = 2;
    layer.shot = true; assert( !layer_offset( layer ).valid ); layer.shot = false;
    layer.previous_shot = true; assert( !layer_offset( layer ).valid ); layer.previous_shot = false;
    layer.strafe_weight = .01f; assert( !layer_offset( layer ).valid ); layer.strafe_weight = 0.f;
    layer.lean_weight = 0.f; assert( !layer_offset( layer ).valid ); layer.lean_weight = -.2f;
    layer.movement_weight = std::numeric_limits<float>::quiet_NaN(); assert( !layer_offset( layer ).valid );
    layer.movement_weight = 0.f; layer.max_yaw = 75.f; assert( layer_offset( layer ).offset == -60.f );

    sample layered{ 15.f, 20.f, 0.f, 100.f, 0.f, 0.f, true, false, true };
    layered.layer_valid = true; layered.layer_offset = 45.f;
    decision layer_pick = player.choose( layered, false );
    assert( layer_pick.candidate == layer_side && layer_pick.yaw == 65.f );
    player.add_feedback( 55, layer_pick.movement, layer_pick.candidate, layer_pick.yaw, layered.body_yaw, layered.eye, layered.time, false );
    assert( player.choose( layered, false ).candidate != layer_side );
    player.clear( );
    layered.speed = 0.f;
    assert( player.choose( layered, true ).candidate == body );


    s = { 30.f, 45.f, 0.f, 100.f, 0.f, 0.f, true, false, true };
    for ( int i = 0; i < 4; ++i ) { s.time = 30.f + static_cast< float >( i ) * .1f; player.observe( s ); }
    s.time += .1f; s.speed = 0.f; s.eye = 90.f;
    decision learned_pick = player.choose( s, false );
    assert( learned_pick.candidate == learned && distance( learned_pick.yaw, 45.f ) < .01f );
    s.time += .1f; s.speed = 100.f; s.eye = -90.f; player.observe( s );
    s.time += .1f; s.speed = 0.f; s.eye = 90.f;
    assert( player.choose( s, false ).candidate != learned ); // inconsistent moving offsets are not reused
    player.clear( );

    // Trust the latest unchoked movement and reject stale, distant, or untrusted records.
    sample move{ 40.f, 10.f, 30.f, 100.f, 0.f, 0.f, true, false, true };
    move.position_valid = true; move.position_x = 10.f; player.observe( move );
    move.time = 40.1f; move.body_yaw = 50.f; move.position_x = 20.f; player.observe( move );
    assert( player.have_last_move && player.last_move_yaw == 50.f );
    sample stopped = move; stopped.time = 40.5f; stopped.speed = 0.f; stopped.body_yaw = 90.f; stopped.position_x = 21.f;
    decision last = player.choose( stopped, false );
    assert( last.candidate == last_move && last.yaw == 50.f );
    stopped.position_x = 200.f; assert( player.choose( stopped, false ).candidate != last_move );
    stopped.position_x = 21.f; stopped.time = 41.7f; assert( player.choose( stopped, false ).candidate != last_move );
    move.time = 40.2f; move.reliable_move = false; player.observe( move );
    assert( !player.have_last_move && player.moving_count == 0 );
    player.clear( );
    move.time = 50.f; move.reliable_move = true; player.observe( move );
    move.time = 50.1f; move.speed = 2.f; move.body_yaw = 120.f; player.observe( move );
    assert( player.have_last_move && player.last_move_yaw == 50.f );
    player.clear( );

    // Alternating phases can each persist for more than one network record.
    sample twist{ 60.f, 40.f, 0.f, 0.f, 0.f, 0.f, true, false, false };
    const float phases[] = { 40.f, 41.f, 100.f, 101.f, 40.f, 42.f, 100.f, 99.f };
    for ( float yaw : phases ) { twist.eye = yaw; player.observe( twist ); twist.time += .05f; }
    assert( player.alternates() );
    twist.time -= .05f;
    decision middle = player.choose( twist, false );
    assert( middle.candidate == twist_midpoint && distance( middle.yaw, 70.f ) < .01f );
    player.add_feedback( 63, middle.movement, middle.candidate, middle.yaw, twist.body_yaw, twist.eye, twist.time, false );
    assert( distance( player.choose( twist, false ).yaw, middle.yaw ) > 12.f );
    twist.time += .05f; twist.eye = 40.f; player.observe( twist );
    assert( player.alternates() && player.choose( twist, false ).candidate == twist_midpoint );
    twist.time += 1.f; player.observe( twist ); assert( !player.alternates() );
    player.clear( );
    twist.time = 65.f; const float small[] = {10.f, 25.f, 10.f, 25.f};
    for ( float yaw : small ) { twist.eye = yaw; player.observe( twist ); twist.time += .05f; }
    assert( !player.alternates() );
    player.clear( );
    twist.time = 66.f; const float incomplete[] = {40.f, 100.f, 40.f};
    for ( float yaw : incomplete ) { twist.eye = yaw; player.observe( twist ); twist.time += .05f; }
    assert( !player.alternates() );
    twist.eye = 100.f; twist.speed = 100.f; player.observe( twist ); assert( !player.alternates() );
    player.clear( );
    twist.speed = 0.f;
    twist.time = 70.f; const float wrapped[] = {170.f, -130.f, 170.f, -130.f};
    for ( float yaw : wrapped ) { twist.eye = yaw; player.observe( twist ); twist.time += .05f; }
    twist.time -= .05f; assert( player.alternates() && distance( player.choose( twist, false ).yaw, -160.f ) < .01f );
    player.clear( );

    // Standing twist uses the same 85% edge and dynamic width as the local anti-aim.
    sample modeled{ 90.f, 0.f, 0.f, 0.f, 0.f, 0.f, true, false, false };
    twist_math::sample model{ 0.f, 0.f, 0.f, .5f, .5f, .5f, .4f, -58.f, 58.f, 0.f, 1.f / 64.f, true };
    model_twist( modeled, model );
    assert( modeled.twist_standing_valid && !modeled.twist_moving_valid );
    assert( distance( modeled.twist_positive_yaw, 36.618f ) < .01f );
    assert( distance( modeled.twist_negative_yaw, -36.618f ) < .01f );
    auto modeled_pick = player.choose( modeled, false );
    assert( modeled_pick.candidate == body );
    player.add_feedback( 70, modeled_pick.movement, modeled_pick.candidate, modeled_pick.yaw, modeled.body_yaw, modeled.eye, modeled.time, false );
    modeled_pick = player.choose( modeled, false );
    assert( modeled_pick.candidate == twist_positive );
    player.add_feedback( 71, modeled_pick.movement, modeled_pick.candidate, modeled_pick.yaw, modeled.body_yaw, modeled.eye, modeled.time, false );
    assert( player.choose( modeled, false ).candidate == twist_negative );
    assert( player.choose( modeled, true ).candidate == body );
    player.clear( );

    // The moving branch reproduces select_yaw when the estimated feet differ.
    modeled.speed = model.speed = 100.f; modeled.eye = model.eye_yaw = 80.f;
    model.walk_fraction = model.crouch_fraction = model.walk_run = model.duck = 0.f;
    model_twist( modeled, model );
    assert( modeled.twist_moving_valid && !modeled.twist_standing_valid );
    assert( distance( modeled.twist_moving_yaw, 57.f ) < .01f );
    assert( player.choose( modeled, false ).candidate == body );
    player.add_feedback( 73, moving, body, modeled.body_yaw, modeled.body_yaw, modeled.eye, modeled.time, false );
    assert( player.choose( modeled, false ).candidate == twist_moving );
    modeled.grounded = false; model_twist( modeled, model );
    assert( !modeled.twist_moving_valid && player.choose( modeled, false ).candidate != twist_moving );
    modeled.grounded = true; modeled.fake_walk = true; model_twist( modeled, model );
    assert( !modeled.twist_moving_valid );
    modeled.fake_walk = false; model.interval = std::numeric_limits<float>::quiet_NaN();
    model_twist( modeled, model ); assert( !modeled.twist_moving_valid );

    s = { 20.f, -179.f, 179.f, 100.f, 0.f, 0.f, true, false, true };
    player.observe( s );
    first = player.choose( s, false );
    player.add_feedback( 17, first.movement, first.candidate, first.yaw, s.body_yaw, s.eye, s.time, false );
    assert( distance( player.choose( s, false ).yaw, first.yaw ) > 12.f );
    player.add_feedback( 17, first.movement, first.candidate, first.yaw, s.body_yaw, s.eye, s.time, true );
    assert( player.choose( s, false ).candidate == body ); // late hurt replaces the same miss
    s.time = 19.f; player.observe( s );
    assert( player.delta_count == 1 ); // reversed time invalidates the pattern

    // Old successes cannot pin a yaw after a target's pose changes.
    player.clear( );
    sample changing{ 100.f, 70.f, 0.f, 0.f, 0.f, 0.f, true, false, false };
    for ( std::uint32_t ticket = 1; ticket <= 10; ++ticket )
        player.add_feedback( ticket, standing, body, 0.f, 0.f, 70.f, 100.f, true );
    player.add_feedback( 11, standing, body, 0.f, 0.f, 70.f, 100.f, false );
    assert( player.choose( changing, false ).candidate == body ); // one possible false miss
    player.add_feedback( 12, standing, body, 0.f, 0.f, 70.f, 100.f, false );
    assert( distance( player.choose( changing, false ).yaw, 0.f ) > 12.f );
    assert( player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, 0u ) );
    assert( player.missed_record( 99.9f, standing, network, 0.f, 0.f, 70.f, 0u ) );
    assert( player.missed_record( 100.1f, standing, body, 0.f, 0.f, 70.f, 0u ) );
    assert( !player.missed_record( 100.1f, standing, body, 0.f, 0.f, 70.f, player.feedback_revision ) );
    assert( !player.missed_record( 100.f, standing, body, 20.f, 0.f, 70.f, 0u ) );
    assert( !player.missed_record( 100.f, standing, body, 0.f, 30.f, 70.f, 0u ) );
    assert( !player.missed_record( 100.f, standing, -1, 0.f, 0.f, 70.f, 0u ) );
    player.add_feedback( 12, standing, body, 0.f, 0.f, 70.f, 100.f, true );
    assert( !player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, 0u ) );
    assert( player.choose( changing, false ).candidate == body ); // late hurt replaces that miss
    player.clear( );

    // Late events are ordered by shot ticket, including wraparound, not arrival time.
    player.add_feedback( 0xfffffffeu, standing, body, 0.f, 0.f, 70.f, 100.f, true );
    player.add_feedback( 0xffffffffu, standing, body, 0.f, 0.f, 70.f, 100.f, true );
    player.add_feedback( 1u, standing, body, 0.f, 0.f, 70.f, 100.f, false );
    player.add_feedback( 2u, standing, body, 0.f, 0.f, 70.f, 100.f, false );
    player.add_feedback( 0xfffffffeu, standing, body, 0.f, 0.f, 70.f, 100.f, true );
    assert( distance( player.choose( changing, false ).yaw, 0.f ) > 12.f );
    assert( player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, 0u ) );
    player.remove_feedback( 2u );
    assert( player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, 0u ) );
    player.remove_feedback( 1u );
    assert( !player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, 0u ) );

    // A late result for an older shot must not outweigh a newer confirmed hit.
    player.clear( );
    player.add_feedback( 10, standing, body, 0.f, 0.f, 70.f, 100.f, true );
    const auto built_after_hit = player.feedback_revision;
    player.add_feedback( 9, standing, body, 0.f, 0.f, 70.f, 100.f, false );
    assert( !player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, built_after_hit ) );
    player.add_feedback( 11, standing, body, 0.f, 0.f, 70.f, 100.f, false );
    assert( player.missed_record( 100.f, standing, body, 0.f, 0.f, 70.f, built_after_hit ) );

    // Do not carry a miss over to the opposite observed alternating phase.
    player.clear( );
    sample alternating{ 120.f, 60.f, 0.f, 0.f, 0.f, 0.f, true, false, false };
    for ( int i=0; i<4; ++i ) { alternating.time=120.f+i*.05f; alternating.eye=i%2?-60.f:60.f; player.observe( alternating ); }
    assert( player.alternates( ) );
    player.add_feedback( 21, standing, body, 0.f, 0.f, -60.f, 120.15f, false );
    assert( player.missed_record( 120.15f, standing, body, 0.f, 0.f, -60.f, 0u ) );
    assert( !player.missed_record( 120.15f, standing, body, 0.f, 0.f, 60.f, 0u ) );
}
