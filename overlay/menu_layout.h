#pragma once

#include <algorithm>
#include <array>
#include <cstddef>
#include <vector>

namespace menu_layout {
struct item { int column, height; bool visible, attached; };
struct placement { int page{}, y{}; bool visible{}; };
struct pages { std::vector< placement > items; int count{ 1 }; };

// Keep attached, unlabelled controls with their preceding labelled control when possible.
inline pages paginate( const std::vector< item >& input, int height ) {
    constexpr int top = 16, gap = 9, attached_reduction = 3;
    const int bottom = std::max( top + 1, height - 16 );
    pages out;
    out.items.resize( input.size( ) );
    std::array< int, 2 > cursor{ top, top }, page{ 0, 0 };
    for( std::size_t i = 0; i < input.size( ); ++i ) {
        const item& current = input[ i ];
        if( !current.visible || current.column < 0 || current.column >= 2 ) continue;
        const int col = current.column;
        int group_height = std::max( 0, current.height );
        if( !current.attached ) {
            for( std::size_t j = i + 1; j < input.size( ); ++j ) {
                const item& next = input[ j ];
                if( !next.visible || next.column != col ) continue;
                if( !next.attached ) break;
                group_height += gap - attached_reduction + std::max( 0, next.height );
            }
        }
        int y = cursor[ col ] - ( current.attached && cursor[ col ] > top ? attached_reduction : 0 );
        if( y > top && y + group_height > bottom ) {
            ++page[ col ];
            cursor[ col ] = y = top;
        }
        out.items[ i ] = { page[ col ], y, true };
        cursor[ col ] = y + std::max( 0, current.height ) + gap;
        out.count = std::max( out.count, page[ col ] + 1 );
    }
    return out;
}

struct rect { int x, y, w, h; };
inline rect popup( int anchor_x, int anchor_y, int anchor_h, int width, int height, int screen_w, int screen_h ) {
    const int max_x = std::max( 0, screen_w - width );
    const int max_y = std::max( 0, screen_h - height );
    int x = std::max( 0, std::min( anchor_x, max_x ) );
    int y = anchor_y + anchor_h + 2;
    if( y + height > screen_h ) y = anchor_y - height - 2;
    y = std::max( 0, std::min( y, max_y ) );
    return { x, y, width, height };
}

inline bool contains( const rect& r, int x, int y ) {
    return x >= r.x && y >= r.y && x < r.x + r.w && y < r.y + r.h;
}

constexpr std::size_t dropdown_page_size = 8;
inline std::size_t dropdown_start( std::size_t start, std::size_t total ) {
    return total ? std::min( start, ( ( total - 1 ) / dropdown_page_size ) * dropdown_page_size ) : 0;
}
inline std::size_t dropdown_rows( std::size_t start, std::size_t total ) {
    start = dropdown_start( start, total );
    return std::min( dropdown_page_size, total - start );
}
}
