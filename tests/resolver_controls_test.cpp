#include "../overlay/resolver_controls.h"
#include <cassert>
#include <limits>
int main() {
 assert(resolver_controls::mouse_side(-4, 0) == 1);
 assert(resolver_controls::mouse_side(4, 1) == -1);
 assert(resolver_controls::mouse_side(0, -1) == -1);
 assert(resolver_controls::better_alignment(.9f, .8f));
 assert(!resolver_controls::better_alignment(.5f, .8f));
 assert(!resolver_controls::better_alignment(std::numeric_limits<float>::quiet_NaN(), .8f));
 resolver_controls::yaw_drag drag;
 assert(!drag.valid); assert(drag.begin(179.f)); drag.move(-8); assert(drag.yaw==-179.f);
 drag.move(4); assert(drag.yaw==-180.f); drag.move(0); assert(drag.yaw==-180.f);
 drag.reset(); drag.move(12); assert(!drag.valid); assert(!drag.begin(std::numeric_limits<float>::quiet_NaN()));
 assert(!drag.valid); assert(drag.begin(-90.f)); drag.move(40); assert(drag.yaw==-100.f);
 resolver_controls::key_state first;
 assert(first.update(10,1,true,false));
 resolver_controls::key_state configured;
 assert(!configured.update(10,1,true,true));
 assert(!configured.update(10,1,true,false));
 assert(!configured.update(10,1,false,false));
 assert(configured.update(10,1,true,false));
 resolver_controls::key_state s;
 assert(!s.update(10,0,false,false)); assert(s.update(10,0,true,false)); assert(!s.update(10,0,false,false));
 assert(!s.update(10,1,false,false)); assert(s.update(10,1,true,false)); assert(s.update(10,1,true,false));
 assert(s.update(10,1,false,false)); assert(!s.update(10,1,true,false));
 assert(!s.update(10,1,false,false)); assert(!s.update(10,1,true,true));
 assert(!s.update(-1,1,true,false));
}
