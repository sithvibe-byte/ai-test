#include "../overlay/resolver_feedback.h"
#include <cassert>
#include <limits>
int main() {
    using namespace resolver_feedback;
    shot_state a;
    assert(a.note_impact(10.f)); assert(!a.note_impact(10.1f));
    assert(!a.ready(10.24f)); assert(a.note_hurt()); assert(!a.note_hurt());
    assert(a.ready(10.26f)); a.processed=true; assert(!a.ready(11.f));
    shot_state b; assert(b.note_hurt()); assert(b.note_impact(5.f));
    assert(b.ready(5.3f) && b.hurt);
    shot_state late; assert(late.note_impact(1.f)); assert(late.ready(1.3f));
    late.processed=true; late.counted=true; assert(late.note_hurt() && late.counted);
    shot_state c; assert(!c.note_impact(std::numeric_limits<float>::quiet_NaN()));
    assert(c.note_impact(5.f)); assert(!c.ready(4.f));
    assert(plausible_impact(100.f,100.f)); assert(plausible_impact(104.f,100.f));
    assert(!plausible_impact(105.f,100.f)); assert(!plausible_impact(1.f,0.f));
    assert(!plausible_impact(std::numeric_limits<float>::quiet_NaN(),100.f));
    assert(reliable_shot(true,1,false,90.f)); assert(!reliable_shot(true,2,false,90.f));
    assert(!reliable_shot(true,1,true,90.f)); assert(!reliable_shot(true,1,false,std::numeric_limits<float>::quiet_NaN()));
    assert(observed_body_update(-179.f,179.f,10.1f,10.f,true,true,false));
    assert(!observed_body_update(-179.5f,179.5f,10.1f,10.f,true,true,false));
    assert(!observed_body_update(90.f,0.f,10.36f,10.f,true,true,false));
    assert(!observed_body_update(90.f,0.f,10.f,10.f,true,true,false));
    assert(!observed_body_update(90.f,0.f,10.1f,10.f,false,true,false));
    assert(!observed_body_update(90.f,0.f,10.1f,10.f,true,false,false));
    assert(!observed_body_update(90.f,0.f,10.1f,10.f,true,true,true));
    assert(!observed_body_update(std::numeric_limits<float>::quiet_NaN(),0.f,10.1f,10.f,true,true,false));
    assert(!observed_body_update(90.f,0.f,std::numeric_limits<float>::infinity(),10.f,true,true,false));
    angle_memory memory; float learned=0.f;
    memory.remember(190.f,175.f,10.f);
    assert(memory.recall(-175.f,12.f,learned) && learned==-170.f);
    memory.remember(50.f,175.f,9.f); assert(memory.recall(-175.f,12.f,learned) && learned==-170.f);
    assert(!memory.recall(-120.f,12.f,learned));
    assert(!memory.recall(175.f,13.1f,learned));
    assert(!memory.recall(175.f,9.9f,learned));
    memory.clear(); assert(!memory.recall(175.f,10.f,learned));
    assert(movement_mode(true,false,.2f)); assert(!movement_mode(true,true,.2f));
    assert(!movement_mode(false,false,10.f)); assert(!movement_mode(true,false,.1f));
}
