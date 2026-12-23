#pragma once

#include <cstddef>
#include <cstdint>

namespace visual_options {
enum feature : std::size_t { skeleton, box, name, health, weapon_text, weapon_icon, count };
constexpr std::size_t index(feature item, bool friendly) { return 2 * static_cast<std::size_t>(item) + (friendly ? 1u : 0u); }
constexpr std::uint32_t bit(feature item, bool friendly) { return 1u << index(item, friendly); }

// Legacy values use bit zero for enemies and bit one for teammates.
inline std::uint32_t legacy_mask(unsigned skeletons, unsigned boxes, unsigned names,
                                 unsigned healths, unsigned weapons, unsigned weapon_mode) {
    std::uint32_t result = 0;
    for (unsigned team = 0; team < 2; ++team) {
        const unsigned old_bit = 1u << team;
        const bool friendly = team != 0;
        if (skeletons & old_bit) result |= bit(skeleton, friendly);
        if (boxes & old_bit) result |= bit(box, friendly);
        if (names & old_bit) result |= bit(name, friendly);
        if (healths & old_bit) result |= bit(health, friendly);
        if (weapons & old_bit) {
            if (weapon_mode == 0) result |= bit(weapon_text, friendly);
            else if (weapon_mode == 1) result |= bit(weapon_icon, friendly);
        }
    }
    return result;
}
}
