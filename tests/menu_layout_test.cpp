#include "../overlay/menu_layout.h"
#include <cassert>
#include <vector>

int main( ) {
    using namespace menu_layout;
    const std::vector< item > input{
        { 0, 30, true, false }, { 0, 20, true, false }, { 0, 20, true, true },
        { 1, 28, true, false }, { 0, 200, false, false }, { 1, 32, true, false }
    };
    const pages result = paginate( input, 100 );
    assert( result.count == 2 );
    assert( result.items[ 0 ].page == 0 );
    assert( result.items[ 1 ].page == 1 && result.items[ 2 ].page == 1 );
    assert( result.items[ 2 ].y > result.items[ 1 ].y );
    assert( result.items[ 3 ].page == 0 && result.items[ 5 ].page == 1 );
    assert( !result.items[ 4 ].visible );

    std::vector< item > many;
    for( int i = 0; i < 80; ++i ) many.push_back( { i % 2, 22, true, false } );
    const pages multiple = paginate( many, 160 );
    assert( multiple.count > 1 );
    std::vector< int > last_y( static_cast< std::size_t >( multiple.count ) * 2, -1 );
    for( std::size_t i = 0; i < many.size( ); ++i ) {
        const placement& p = multiple.items[ i ];
        assert( p.visible && p.page >= 0 && p.page < multiple.count );
        assert( p.y >= 16 && p.y + many[ i ].height <= 144 );
        int& prior = last_y[ static_cast< std::size_t >( p.page ) * 2 + static_cast< std::size_t >( many[ i ].column ) ];
        assert( p.y > prior );
        prior = p.y;
    }
    const rect below = popup( 100, 100, 20, 180, 160, 640, 480 );
    assert( below.x == 100 && below.y == 122 );
    const rect above = popup( 620, 450, 20, 180, 160, 640, 480 );
    assert( above.x == 460 && above.y == 288 );
    assert( contains( above, 460, 288 ) && !contains( above, 640, 448 ) );
    assert( dropdown_start( 16, 13 ) == 8 && dropdown_rows( 16, 13 ) == 5 );
    assert( dropdown_start( 0, 0 ) == 0 && dropdown_rows( 0, 0 ) == 0 );
    assert( dropdown_rows( 0, 9 ) == 8 && dropdown_rows( 8, 9 ) == 1 );
}
