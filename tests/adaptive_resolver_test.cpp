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

    s = { 30.f, 45.f, 0.f, 100.f, 0.f, 0.f, true, false, true };
    for ( int i = 0; i < 4; ++i ) { s.time = 30.f + static_cast< float >( i ) * .1f; player.observe( s ); }
    s.time += .1f; s.speed = 0.f; s.eye = 90.f;
    decision learned_pick = player.choose( s, false );
    assert( learned_pick.candidate == learned && distance( learned_pick.yaw, 45.f ) < .01f );
    s.time += .1f; s.speed = 100.f; s.eye = -90.f; player.observe( s );
    s.time += .1f; s.speed = 0.f; s.eye = 90.f;
    assert( player.choose( s, false ).candidate != learned ); // inconsistent moving offsets are not reused
    player.clear( );

    s = { 20.f, -179.f, 179.f, 100.f, 0.f, 0.f, true, false, true };
    player.observe( s );
    first = player.choose( s, false );
    player.add_feedback( 17, first.movement, first.candidate, first.yaw, s.body_yaw, s.eye, s.time, false );
    assert( distance( player.choose( s, false ).yaw, first.yaw ) > 12.f );
    player.add_feedback( 17, first.movement, first.candidate, first.yaw, s.body_yaw, s.eye, s.time, true );
    assert( player.choose( s, false ).candidate == body ); // late hurt replaces the same miss
    s.time = 19.f; player.observe( s );
    assert( player.delta_count == 1 ); // reversed time invalidates the pattern
}
