#include "../overlay/gk_options.h"
#include <cassert>
#include <cmath>
int main() {
    int player = 0;
    twist_math::sample input{140.f,10.f,-40.f,0.f,0.f,0.f,0.f,-58.f,58.f,100.f,.01f,true};
    twist_math::tracker server{}, ordinary{};
    assert(gk_options::predict_server_feet(server,1,&player,1.f,input));
    assert(twist_math::advance(ordinary,1,&player,1.f,input));
    assert(std::fabs(server.prediction.feet_yaw - (-39.7f)) < .001f);
    assert(std::fabs(server.prediction.feet_yaw - ordinary.prediction.feet_yaw) > 20.f);
    const float prior = server.prediction.feet_yaw;
    input.body_yaw = -90.f;
    assert(gk_options::predict_server_feet(server,1,&player,1.f,input));
    assert(server.prediction.feet_yaw == prior);
    assert(gk_options::predict_server_feet(server,2,&player,1.f,input));
    assert(server.prediction.feet_yaw < prior);
    input.on_ground = false;
    assert(!gk_options::predict_server_feet(server,3,&player,1.f,input));
    assert(!server.valid && !server.choice_valid);
    input.on_ground = true;
    assert(!gk_options::predict_server_feet(server,4,nullptr,1.f,input));
}
