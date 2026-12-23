#pragma once

#include "feature_helpers.h"

namespace network_history {
// Sequences are ordered newest first. Never cross a reliable-state transition:
// doing so could acknowledge event data using an inconsistent state.
template <typename Range>
const typename Range::value_type* sequence_for_delay(const Range& sequences, float now,
                                                       float delay, int reliable_state,
                                                       int current_sequence) {
    if (!feature_helpers::is_finite(now) || !feature_helpers::is_finite(delay) || delay <= 0.f)
        return nullptr;
    for (const auto& item : sequences) {
        if (item.m_state != reliable_state || !feature_helpers::is_finite(item.m_time) ||
            item.m_time > now || item.m_seq > current_sequence)
            break;
        if (now - item.m_time >= delay)
            return &item;
    }
    return nullptr;
}

// A dormancy or broken-lag-compensation record separates independent histories.
template <typename Range, typename Predicate>
auto oldest_contiguous(const Range& records, Predicate usable)
    -> typename Range::value_type::element_type* {
    typename Range::value_type::element_type* selected = nullptr;
    for (const auto& entry : records) {
        auto* record = entry.get();
        if (!record || record->dormant() || record->m_broke_lc)
            break;
        if (usable(*record))
            selected = record;
    }
    return selected;
}
}
