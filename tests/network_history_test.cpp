#include "../overlay/network_history.h"
#include <cassert>
#include <deque>
#include <limits>
#include <memory>

struct Sequence { float m_time; int m_state; int m_seq; };
struct Record {
    bool dead, m_broke_lc, ready;
    bool dormant() const { return dead; }
};
int main() {
    using namespace network_history;
    std::deque<Sequence> seq{{10.f, 1, 50}, {9.9f, 1, 49}, {9.8f, 0, 48}, {9.7f, 1, 47}};
    assert(sequence_for_delay(seq, 10.f, 0.05f, 1, 50)->m_seq == 49);
    assert(!sequence_for_delay(seq, 10.f, 0.15f, 1, 50));
    assert(!sequence_for_delay(seq, 10.f, 0.f, 1, 50));
    assert(!sequence_for_delay(seq, 10.f, 0.05f, 1, 49));
    assert(!sequence_for_delay(seq, std::numeric_limits<float>::quiet_NaN(), 0.1f, 1, 50));
    assert(!sequence_for_delay(seq, 9.9f, 0.1f, 1, 50));
    std::deque<std::shared_ptr<Record>> records;
    auto recent = std::make_shared<Record>(Record{false, false, true});
    auto older = std::make_shared<Record>(Record{false, false, true});
    auto stale = std::make_shared<Record>(Record{false, false, true});
    records.push_back(recent); records.push_back(older);
    records.push_back(std::make_shared<Record>(Record{true, false, true}));
    records.push_back(stale);
    auto usable = [](const Record& r) { return r.ready; };
    assert(oldest_contiguous(records, usable) == older.get());
    older->ready = false;
    assert(oldest_contiguous(records, usable) == recent.get());
    recent->m_broke_lc = true;
    assert(!oldest_contiguous(records, usable));
    records.clear();
    assert(!oldest_contiguous(records, usable));
}
