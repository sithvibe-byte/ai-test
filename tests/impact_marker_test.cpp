#include "../overlay/impact_marker.h"
#include <cassert>
#include <limits>

int main() {
    using namespace impact_marker;
    state markers;
    markers.impact({10, 0, 0}, 1.f);
    assert(markers.markers().empty());
    markers.hurt({12, 0, 0}, 1.1f);
    assert(markers.markers().size() == 1 && markers.markers()[0].position.x == 10.f);
    markers.clear();
    markers.hurt({12, 0, 0}, 2.f);
    markers.impact({10, 0, 0}, 2.1f);
    assert(markers.markers().size() == 1);
    markers.clear();
    markers.impact({10, 0, 0}, 3.f);
    markers.hurt({12, 0, 0}, 3.3f);
    assert(markers.markers().empty());
    markers.clear();
    markers.impact({10, 0, 0}, 4.f);
    markers.hurt({500, 0, 0}, 4.1f);
    assert(markers.markers().empty());
    markers.clear();
    markers.impact({std::numeric_limits<float>::quiet_NaN(), 0, 0}, 5.f);
    markers.hurt({0, 0, 0}, 5.f);
    assert(markers.markers().empty());
    markers.impact({0, 0, 0}, 5.1f);
    assert(markers.markers().size() == 1);
    markers.update(6.4f);
    assert(markers.markers().empty());
    markers.hurt({0, 0, 0}, 10.f);
    markers.impact({0, 0, 0}, 9.f);
    assert(markers.markers().empty());
    for (int i = 0; i < 80; ++i) {
        const float t = 20.f + static_cast<float>(i) * .01f;
        markers.impact({1, 0, 0}, t);
        markers.hurt({1, 0, 0}, t);
    }
    assert(markers.markers().size() == 64);
}
