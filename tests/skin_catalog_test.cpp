#include "../overlay/skin_catalog.h"
#include <cassert>
#include <set>
#include <utility>
#include <string>

bool has(int weapon, int paint) {
    for (const auto& skin : skin_catalog::skins)
        if (skin.weapon == weapon && skin.id == paint) return true;
    return false;
}
int main() {
    std::set<int> weapons, ids;
    std::set<std::pair<int, int>> pairs;
    for (const auto& weapon : skin_catalog::weapons) {
        assert(weapon.group >= 0 && weapon.group < 5);
        assert(weapons.insert(weapon.id).second);
        assert(skin_catalog::count(weapon.id) > 0);
    }
    for (const auto& skin : skin_catalog::skins) {
        assert(weapons.count(skin.weapon));
        assert(skin.name && *skin.name);
        assert(pairs.emplace(skin.weapon, skin.id).second);
        ids.insert(skin.id);
    }
    assert(weapons.size() == 50 && ids.size() == 669 && pairs.size() == 1016);
    assert(has(7, 180) && !has(9, 180));
    assert(has(4, 2) && has(30, 2) && !has(7, 2));
    assert(has(515, 617) && has(516, 617) && !has(500, 617));
    assert(has(5035, 10057) && !has(5027, 10057));
    assert(has(5027, 10006) && !has(5035, 10006));
    const auto count = skin_catalog::count(7);
    for (std::size_t i = 0; i < count; ++i) {
        const auto* entry = skin_catalog::at(7, i);
        assert(entry && entry->weapon == 7 && has(7, entry->id));
    }
    assert(skin_catalog::at(7, count) == nullptr);
    assert(skin_catalog::count(-1) == 0 && skin_catalog::at(-1, 0) == nullptr);
}
