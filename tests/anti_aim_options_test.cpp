#include "../overlay/anti_aim_options.h"
#include "../overlay/onetap_antiaim.h"
#include <cassert>
#include <limits>

int main() {
    using namespace anti_aim_options;
    air_sweep_state sweep{}; int player{}, other{};
    assert(air_sweep(sweep,&player,1.f,1,true)==115.f);
    assert(air_sweep(sweep,&player,1.f,1,true)==115.f);
    assert(air_sweep(sweep,&player,1.f,2,true)==120.f);
    for(int command=3;command<=50;++command) air_sweep(sweep,&player,1.f,command,true);
    assert(sweep.offset==250.f);
    assert(air_sweep(sweep,&player,1.f,52,true)==115.f);
    assert(air_sweep(sweep,&other,1.f,53,true)==115.f);
    assert(air_sweep(sweep,&other,2.f,54,true)==115.f);
    assert(air_sweep(sweep,&other,2.f,55,false)==0.f);
    assert(air_sweep(sweep,&other,2.f,56,true)==115.f);
    assert(air_sweep(sweep,&other,std::numeric_limits<float>::quiet_NaN(),57,true)==0.f);
    assert(alternating_offset(4, 30.f, 4.f, 90.f) == -30.f);
    assert(alternating_offset(8, 30.f, 4.f, 90.f) == 30.f);
    assert(alternating_offset(8, 400.f, 4.f, 90.f) == 90.f);
    assert(alternating_offset(0, 30.f, 0.f, 90.f) == 0.f);
    assert(alternating_offset(1, std::numeric_limits<float>::infinity(), 2.f, 90.f) == 0.f);
    assert(alternating_offset(1, 30.f, std::numeric_limits<float>::quiet_NaN(), 90.f) == 0.f);
    assert(rotate(30.f, 0.f, 5.f, 1.f) == 30.f);
    assert(rotate(std::numeric_limits<float>::quiet_NaN(), 10.f, 5.f, 1.f) == 0.f);
    assert(rotate(30.f, 10.f, 1e30f, 1e30f) == 30.f);
    assert(rotate(30.f, 100.f, 5.f, 1.f) == -20.f);
    assert(rotate(30.f, std::numeric_limits<float>::quiet_NaN(), 5.f, 1.f) == 30.f);
    assert(custom_offset(-300.f) == -180.f && custom_offset(30.f) == 30.f);
    assert(custom_offset(std::numeric_limits<float>::quiet_NaN()) == 0.f);

    assert(onetap_math::pitch_of(1, 0.f, false) == 89.f);
    assert(onetap_math::pitch_of(4, 0.f, false) == -89.f);
    assert(onetap_math::away_yaw(90.f, true, 0.f) == -90.f);
    assert(onetap_math::random_yaw(0) == -180.f);
    onetap_math::BreakerState breaker{};
    onetap_math::set_break(breaker, 10.f, 110, false, false, false);
    assert(breaker.real == 10.f && breaker.yaw == 120.f);
    auto probe = [](float, int) { return std::make_pair(30.f, 10.f); };
    auto safe = [] { return true; };
    onetap_math::BreakerIn in{};
    in.enable = true; in.delta = 110; in.ground_delayed = true; in.ground_prev = true;
    in.sent_last = true; in.due_a = true; in.lby = 0.f; in.cmd_yaw = 10.f;
    in.feet = 10.f; in.min_delta = -58.f; in.max_delta = 58.f; in.dt = .015625f; in.ticks = 1;
    auto out = onetap_math::breaker_step(breaker, in, probe, safe);
    assert(out.set_yaw && out.yaw == 120.f && !out.flick);
    in.due_a = false; in.due_b = true;
    out = onetap_math::breaker_step(breaker, in, probe, safe);
    assert(out.set_yaw && out.flick && breaker.counter == 1);
    onetap_math::LocalLby lby{};
    onetap_math::local_lby_step(lby, true, 20.f, 0.f, false, 1.f, 0.f, 0.f);
    assert(lby.next > 1.21f && lby.next < 1.23f && !lby.due);
    assert(!onetap_math::lby_due(true, false, 3.f, lby.next));
    assert(onetap_math::lby_due(true, true, 3.f, lby.next));
    onetap_math::Distortion distortion{};
    onetap_math::DistortionIn d{}; d.base_yaw = 20.f; d.speed = 50; d.factor = 25;
    assert(onetap_math::distortion_yaw(distortion, d) == 20.f);
    d.curtime = 1.f; assert(feature_helpers::is_finite(onetap_math::distortion_yaw(distortion, d)));
}
