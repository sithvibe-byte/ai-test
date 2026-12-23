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
 fake_last_schedule schedule{};
 assert(schedule_fake_last(schedule, 1, 10.f, 10.f, 11.f, .015625f, .015625f, true));
 assert(schedule.command == 1 && schedule.next_time == 11.5f);
 assert(schedule_fake_last(schedule, 1, 10.01f, 10.01f, 11.f, .015625f, .015625f, true));
 assert(!schedule_fake_last(schedule, 2, 11.f, 10.5f, 11.f, .015625f, .015625f, true));
 assert(!schedule_fake_last(schedule, 2, 11.5f, 10.97f, 11.f, .015625f, .015625f, true));
 assert(schedule_fake_last(schedule, 2, 11.5f, 11.1f, 12.2f, .015625f, .015625f, true));
 assert(!schedule_fake_last(schedule, 3, 13.f, 12.f, 12.15f, .2f, .015625f, true));
 assert(schedule_fake_last(schedule, 3, 13.f, 12.f, 12.15f, .2f, .015625f, false));
 schedule = {};
 assert(!schedule_fake_last(schedule, 0, 1.f, 1.f, 2.f, .01f, .015f, true));
 assert(!schedule_fake_last(schedule, 1, 1.f, 1.f, 2.f, .01f, 0.f, true));
 assert(!schedule_fake_last(schedule, 1, 1.f, 1.f, std::numeric_limits<float>::quiet_NaN(), .01f, .015f, true));
 // A simplified predicted LBY clock should get updates between periodic pulses.
 for (float tick : {1.f / 64.f, 1.f / 128.f}) {
  fake_last_schedule cycle{}; float next_body = .5f; int pulses = 0, updates = 0;
  for (int command = 1; command <= static_cast<int>(5.f / tick); ++command) {
   const float now = static_cast<float>(command) * tick;
   if (schedule_fake_last(cycle, command, now, now, next_body, tick, tick, true)) {
    ++pulses; next_body = now + .22f;
   } else if (now >= next_body) { ++updates; next_body = now + 1.1f; }
  }
  assert(pulses >= 3 && updates >= 3);
 }
}
