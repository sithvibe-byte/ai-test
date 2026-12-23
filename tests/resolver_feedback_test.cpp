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
}
