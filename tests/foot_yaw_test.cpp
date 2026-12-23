#include "../overlay/foot_yaw.h"
#include "../overlay/adaptive_resolver.h"
#include <cassert>
#include <cstring>
#include <fstream>
#include <iterator>
#include <limits>
#include <vector>

template< typename T >
void write_value( std::vector< std::uint8_t >& data, std::size_t offset, const T& value ) {
    assert( offset + sizeof( value ) <= data.size( ) );
    std::memcpy( data.data( ) + offset, &value, sizeof( value ) );
}

int main( int argc, char** argv ) {
    using namespace foot_yaw;
    std::vector< std::uint8_t > model( 2048 );
    const std::uint32_t magic = 0x54534449u;
    const std::int32_t version = 49, length = static_cast< std::int32_t >( model.size( ) );
    const std::size_t sequence = 256, first = 512;
    const std::int32_t base = -256, offset = 256, count = 8;
    write_value( model, 0, magic ); write_value( model, 4, version ); write_value( model, 0x4c, length );
    write_value( model, sequence, base ); write_value( model, sequence + 0xc0, offset ); write_value( model, sequence + 0xc4, count );
    const char* names[] = { "ANIMTAG_STARTCYCLE_N", "ANIMTAG_STARTCYCLE_NE", "ANIMTAG_STARTCYCLE_E", "ANIMTAG_STARTCYCLE_SE",
        "ANIMTAG_STARTCYCLE_S", "ANIMTAG_STARTCYCLE_SW", "ANIMTAG_STARTCYCLE_W", "ANIMTAG_STARTCYCLE_NW" };
    const float cycles[] = { .35f, .50f, .47f, .25f, .59f, .59f, .43f, .50f };
    for( int i = 0; i < 8; ++i ) {
        const std::size_t at = first + static_cast< std::size_t >( i ) * 12;
        const std::size_t text_at = 800 + static_cast< std::size_t >( i ) * 32;
        const std::int32_t uninitialized = 0, text_offset = static_cast< std::int32_t >( text_at - at );
        write_value( model, at, uninitialized ); write_value( model, at + 4, cycles[ i ] ); write_value( model, at + 8, text_offset );
        std::memcpy( model.data( ) + text_at, names[ i ], std::strlen( names[ i ] ) + 1 );
    }
    tags found{};
    assert( read_tags( model.data( ), model.size( ), sequence, found ) && found.present == 0xffu );
    candidates unique = estimate( found, 100.f, 0.f, .02f, .37f );
    assert( unique.count == 1 && std::fabs( unique.yaw[ 0 ] ) < .01f );
    candidates ambiguous = estimate( found, 100.f, 0.f, .02f, .52f );
    assert( ambiguous.count == 2 );
    assert( std::fabs( ambiguous.yaw[ 1 ] - 45.f ) < .01f && std::fabs( ambiguous.yaw[ 7 ] + 45.f ) < .01f );
    tags wrap{}; wrap.present = 1u; wrap.cycle[ 0 ] = .99f;
    assert( estimate( wrap, 100.f, 0.f, .02f, .01f ).count == 1 );
    assert( estimate( found, 0.f, 0.f, .02f, .37f ).count == 0 );
    assert( estimate( found, 100.f, 0.f, std::numeric_limits< float >::quiet_NaN( ), .37f ).count == 0 );
    assert( movement_start( true, true, false, false, false, 100.f, 0.f, 0.f, 1, 1.f / 64.f, 1.f / 64.f ) );
    assert( !movement_start( false, true, false, false, false, 100.f, 0.f, 0.f, 1, 1.f / 64.f, 1.f / 64.f ) );
    assert( !movement_start( true, true, true, false, false, 100.f, 0.f, 0.f, 1, 1.f / 64.f, 1.f / 64.f ) );
    assert( !movement_start( true, true, false, false, false, 100.f, 10.f, 0.f, 1, 1.f / 64.f, 1.f / 64.f ) );
    assert( !movement_start( true, true, false, false, false, 100.f, 0.f, .1f, 1, 1.f / 64.f, 1.f / 64.f ) );
    assert( !movement_start( true, true, false, false, false, 100.f, 0.f, 0.f, 2, 2.f / 64.f, 1.f / 64.f ) );
    assert( !movement_start( true, true, false, false, false, 100.f, 0.f, 0.f, 1, 0.f, 1.f / 64.f ) );

    adaptive_resolver::sample sample{ 1.f, 90.f, 0.f, 100.f, 0.f, 0.f, true, false, true };
    adaptive_resolver::state state;
    sample.start_feet_count = unique.count; sample.start_feet_mask = unique.present; sample.start_feet_yaw[ 0 ] = 45.f;
    auto decision = state.choose( sample, false );
    assert( decision.candidate == adaptive_resolver::start_feet_0 && decision.yaw == 45.f );
    state.add_feedback( 1, decision.movement, decision.candidate, decision.yaw, sample.body_yaw, sample.eye, sample.time, false );
    assert( state.choose( sample, false ).candidate != adaptive_resolver::start_feet_0 );
    state.clear( ); sample.start_feet_count = ambiguous.count; sample.start_feet_mask = ambiguous.present;
    sample.start_feet_yaw[ 1 ] = 45.f; sample.start_feet_yaw[ 7 ] = -45.f;
    assert( state.choose( sample, false ).candidate == adaptive_resolver::body );
    sample.start_feet_count = 9; assert( state.choose( sample, false ).candidate == adaptive_resolver::body );
    sample.start_feet_count = 1; sample.start_feet_mask = 1; sample.start_feet_yaw[ 0 ] = std::numeric_limits< float >::quiet_NaN( );
    assert( state.choose( sample, false ).candidate == adaptive_resolver::body );

    auto broken = model;
    const std::int32_t bad_count = 257; write_value( broken, sequence + 0xc4, bad_count );
    assert( !read_tags( broken.data( ), broken.size( ), sequence, found ) );
    const std::int32_t bad_offset = std::numeric_limits< std::int32_t >::max( );
    broken = model; write_value( broken, sequence + 0xc0, bad_offset );
    assert( !read_tags( broken.data( ), broken.size( ), sequence, found ) );
    const std::int32_t bad_base = 0; broken = model; write_value( broken, sequence, bad_base );
    assert( !read_tags( broken.data( ), broken.size( ), sequence, found ) );
    assert( !read_tags( model.data( ), 50, sequence, found ) );

    // Optional local check against an extracted 2018 model; the game asset is not part of CI.
    if( argc > 1 ) {
        std::ifstream input( argv[ 1 ], std::ios::binary );
        assert( input );
        std::vector< std::uint8_t > actual( ( std::istreambuf_iterator< char >( input ) ), std::istreambuf_iterator< char >( ) );
        std::int32_t sequences{}, sequence_offset{};
        assert( read( actual.data( ), actual.size( ), 0xbc, sequences ) && sequences > 24 );
        assert( read( actual.data( ), actual.size( ), 0xc0, sequence_offset ) && sequence_offset > 0 );
        const std::size_t move = static_cast< std::size_t >( sequence_offset ) + 24 * sequence_size;
        assert( read_tags( actual.data( ), actual.size( ), move, found ) && found.present == 0xffu );
        assert( std::fabs( found.cycle[ 0 ] - .35f ) < .0001f );
        assert( estimate( found, 100.f, 0.f, .02f, .52f ).count == 2 );
    }
}
