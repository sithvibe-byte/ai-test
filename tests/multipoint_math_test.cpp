#include "../overlay/multipoint_math.h"
#include <cassert>
#include <cmath>
#include <limits>
int main() {
    using namespace multipoint_math;
    vector out{};
    assert(lateral({0,0,10}, {10,0,0}, 4.f, .75f, out));
    assert(std::fabs(out.z)<.0001f && std::fabs(out.y-3.f)<.0001f);
    assert(lateral({0,0,10}, {0,0,20}, 4.f, 2.f, out));
    assert(std::fabs(out.z)<.0001f && std::fabs(std::sqrt(out.x*out.x+out.y*out.y)-4.f)<.0001f);
    assert(lateral({0,0,0}, {0,0,0}, 2.f, .5f, out));
    assert(std::fabs(std::sqrt(out.x*out.x+out.y*out.y+out.z*out.z)-1.f)<.0001f);
    assert(!lateral({1,0,0},{0,1,0},1.f,0.f,out));
    assert(!lateral({1,0,0},{0,1,0},-1.f,1.f,out));
    assert(!lateral({1,0,0},{0,1,0},std::numeric_limits<float>::quiet_NaN(),1.f,out));
    for (int i=-10;i<=10;++i) {
        vector axis{float(i),2.f,3.f};
        assert(lateral(axis,{5.f,-4.f,1.f},3.f,.8f,out));
        assert(std::fabs(axis.x*out.x+axis.y*out.y+axis.z*out.z)<.001f);
        assert(std::fabs(std::sqrt(out.x*out.x+out.y*out.y+out.z*out.z)-2.4f)<.001f);
    }
}
