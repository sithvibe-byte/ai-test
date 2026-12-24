#pragma once

namespace animation_reconstruction {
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
