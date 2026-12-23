#include "../overlay/movement_options.h"
#include <cassert>
#include <cmath>
#include <limits>
int main() {
 using namespace movement_options;
 manual_state s;
 assert(!s.tap(left, 1.f) && s.active == left && s.last_move == none);
 assert(s.tap(left, 1.2f) && s.active == left && s.last_move == left);
 assert(!s.tap(right, 2.f) && s.active == right && s.last_move == left);
 assert(!s.tap(right, 3.f) && s.active == none);
 assert(!s.tap(back, std::numeric_limits<float>::quiet_NaN()));
 assert(direction_offset(forward) == 0.f && direction_offset(back) == 180.f);
 assert(std::fabs(input_yaw_offset(450.f, 0.f)) < .01f);
 assert(std::fabs(input_yaw_offset(0.f, 450.f) + 90.f) < .01f);
 assert(std::fabs(input_yaw_offset(-450.f, 0.f) + 180.f) < .01f);
 auto m = return_move(100.f, 0.f, 0.f); assert(std::fabs(m.forward - 450.f) < .01f && std::fabs(m.side) < .01f);
 m = return_move(0.f, 100.f, 0.f); assert(std::fabs(m.side + 450.f) < .01f);
 m = return_move(1.f, 1.f, 90.f); assert(m.forward == 0.f && m.side == 0.f);
 m = return_move(std::numeric_limits<float>::infinity(), 0.f, 0.f); assert(m.forward == 0.f && m.side == 0.f);
}
