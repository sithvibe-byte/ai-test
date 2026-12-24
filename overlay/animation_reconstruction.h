#pragma once

namespace animation_reconstruction {
// Historical work must not change live bone-processing behavior on this thread.
inline bool& historical_active() { static thread_local bool active{}; return active; }
// Mark temporary historical work without changing nested or prior state.
class scoped_flag {
    bool& flag_;
    bool previous_;
public:
    explicit scoped_flag(bool& flag) : flag_(flag), previous_(flag) { flag_ = true; }
    scoped_flag(const scoped_flag&) = delete;
    scoped_flag& operator=(const scoped_flag&) = delete;
    ~scoped_flag() { flag_ = previous_; }
};
// Keep reconstructed history separate from the engine's live rendering state.
template <typename State>
class scoped_state {
    State& live_;
    State& saved_;
    bool& valid_;
    State original_;
public:
    scoped_state(State& live, State& saved, bool& valid)
        : live_(live), saved_(saved), valid_(valid), original_(live) {
        if (valid_) live_ = saved_;
    }
    scoped_state(const scoped_state&) = delete;
    scoped_state& operator=(const scoped_state&) = delete;
    void save() { saved_ = live_; valid_ = true; }
    ~scoped_state() { live_ = original_; }
};
}
