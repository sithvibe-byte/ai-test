#include "../overlay/gk_options.h"
#include <cassert>
#include <limits>
#include <cmath>
int main() {
    using namespace gk_options;
    assert(cover(80.f, 10.f, 30.f, 10.f) == 1);
    assert(cover(10.f, 80.f, 10.f, 30.f) == -1);
    assert(cover(0.f, 0.f, 0.f, 0.f) == 0);
    assert(cover(20.f, 20.f, 0.f, 0.f) == 0);
    assert(cover(std::numeric_limits<float>::quiet_NaN(), 1.f, 0.f, 0.f) == 0);
    assert(std::fabs(normalize(190.f) + 170.f) < .001f);
    assert(std::fabs(approach(-179.f,179.f,1.f)-180.f) < .001f);
    float yaw=0.f;
    float saved=33.f;
    assert(!capture_last_move(false,true,0,90.f,saved) && saved==33.f);
    assert(!capture_last_move(true,false,0,90.f,saved) && saved==33.f);
    assert(!capture_last_move(true,true,1,90.f,saved) && saved==33.f);
    assert(!capture_last_move(true,true,0,std::numeric_limits<float>::quiet_NaN(),saved));
    assert(capture_last_move(true,true,0,190.f,saved) && saved==-170.f);
    assert(suppression(10.f,10.02f,.01f,20.f,yaw) && std::fabs(yaw-110.f)<.001f);
    assert(suppression(10.f,11.09f,.01f,20.f,yaw) && std::fabs(yaw+70.f)<.001f);
    assert(!suppression(10.f,10.5f,.01f,20.f,yaw));
    assert(!suppression(10.f,10.5f,0.f,20.f,yaw));
    assert(!moving_jitter(0.f,5.f,0.f,58.f,.01f,0.f,yaw));
    assert(moving_jitter(0.f,40.f,0.f,58.f,.01f,0.f,yaw));
    assert(yaw >= -180.f && yaw <= 180.f);
    assert(moving_jitter(179.f,-140.f,140.f,58.f,.01f,.5f,yaw));
    assert(yaw >= -180.f && yaw <= 180.f);
    assert(moving_jitter(0.f,100.f,0.f,58.f,.01f,0.f,yaw));
    assert(std::fabs(yaw + 159.f) < .001f);
    assert(!moving_jitter(0.f,40.f,0.f,58.f,0.f,0.f,yaw));
}
