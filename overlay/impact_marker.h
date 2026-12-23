#pragma once
#include "feature_helpers.h"
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <vector>

// Match local bullet impacts and hurt events in either order without storing entity pointers.
namespace impact_marker {
struct point { float x{}, y{}, z{}; };
struct event { point position{}; float time{}; };
struct marker { point position{}; float time{}; };
inline bool valid(point p) {
    return feature_helpers::is_finite(p.x) && feature_helpers::is_finite(p.y) && feature_helpers::is_finite(p.z);
}
class state {
    std::vector<event> impacts_, hurts_;
    std::vector<marker> markers_;
    float last_time_{};
    bool initialized_{};
    static constexpr float match_time = .25f;
    static constexpr float max_distance_sqr = 256.f * 256.f;
    void pair(float now) {
        for (std::size_t h = 0; h < hurts_.size();) {
            std::size_t best = impacts_.size();
            float best_distance = max_distance_sqr;
            for (std::size_t i = 0; i < impacts_.size(); ++i) {
                if (std::fabs(impacts_[i].time - hurts_[h].time) > match_time) continue;
                const auto a = impacts_[i].position; const auto b = hurts_[h].position;
                const float x = a.x-b.x, y = a.y-b.y, z = a.z-b.z;
                const float distance = x*x + y*y + z*z;
                if (feature_helpers::is_finite(distance) && distance <= best_distance) { best=i; best_distance=distance; }
            }
            if (best == impacts_.size()) { ++h; continue; }
            markers_.push_back({impacts_[best].position, now});
            impacts_.erase(impacts_.begin() + static_cast<std::ptrdiff_t>(best));
            hurts_.erase(hurts_.begin() + static_cast<std::ptrdiff_t>(h));
        }
        if (markers_.size() > 64) markers_.erase(markers_.begin(), markers_.end()-64);
    }
public:
    void clear() { impacts_.clear(); hurts_.clear(); markers_.clear(); initialized_=false; }
    void update(float now) {
        if (!feature_helpers::is_finite(now)) { clear(); return; }
        if (initialized_ && now < last_time_) clear();
        initialized_=true; last_time_=now;
        auto expired_event = [now](const event& e) { return now-e.time > match_time; };
        impacts_.erase(std::remove_if(impacts_.begin(),impacts_.end(),expired_event),impacts_.end());
        hurts_.erase(std::remove_if(hurts_.begin(),hurts_.end(),expired_event),hurts_.end());
        markers_.erase(std::remove_if(markers_.begin(),markers_.end(),[now](const marker& m) { return now-m.time > 1.2f; }),markers_.end());
    }
    void impact(point position,float now) {
        if (!valid(position) || !feature_helpers::is_finite(now)) return;
        update(now); impacts_.push_back({position,now});
        if (impacts_.size()>64) impacts_.erase(impacts_.begin());
        pair(now);
    }
    void hurt(point position,float now) {
        if (!valid(position) || !feature_helpers::is_finite(now)) return;
        update(now); hurts_.push_back({position,now});
        if (hurts_.size()>64) hurts_.erase(hurts_.begin());
        pair(now);
    }
    const std::vector<marker>& markers() const { return markers_; }
};
}
