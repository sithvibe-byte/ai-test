#include "../overlay/animation_reconstruction.h"
#include <cassert>
struct State { int frame; float yaw; };
int main() {
    bool reconstructing=false;
    {
        animation_reconstruction::scoped_flag outer(reconstructing);
        assert(reconstructing);
        { animation_reconstruction::scoped_flag inner(reconstructing); assert(reconstructing); }
        assert(reconstructing);
    }
    assert(!reconstructing);
    State live{10,30.f}, saved{}; bool valid=false;
    {
        animation_reconstruction::scoped_state<State> guard(live,saved,valid);
        assert(live.frame==10 && live.yaw==30.f);
        live.frame=11;live.yaw=60.f;guard.save();
    }
    assert(live.frame==10 && live.yaw==30.f && valid);
    assert(saved.frame==11 && saved.yaw==60.f);
    live={20,-20.f};
    {
        animation_reconstruction::scoped_state<State> guard(live,saved,valid);
        assert(live.frame==11 && live.yaw==60.f);
        live.frame=12;live.yaw=80.f;guard.save();
    }
    assert(live.frame==20 && live.yaw==-20.f && saved.frame==12 && saved.yaw==80.f);
    {
        animation_reconstruction::scoped_state<State> guard(live,saved,valid);
        live.frame=99;
    }
    assert(live.frame==20 && saved.frame==12);
    valid=false;
    {
        animation_reconstruction::scoped_state<State> guard(live,saved,valid);
        assert(live.frame==20 && live.yaw==-20.f);
    }
    assert(!valid && live.frame==20);
}
