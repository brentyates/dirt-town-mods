#pragma once
#include <cstdint>
#include <cstddef>

namespace prairie {
using Address = std::uintptr_t;

// Pass only a direction between callbacks. Re-read the roster when applying it.
struct SwitchRequest {
    Address site=0, controlled=0;
    double seen=0;
    int direction=0;

    void key(int dir, double now) {
        direction = site && controlled && now>=seen && now-seen<.15 ? dir : 0;
    }
    int step(Address world, Address current, double now) {
        int take = world && current && world==site && current==controlled &&
                   now>=seen && now-seen<.15 ? direction : 0;
        *this = {world,current,now,0};
        return take;
    }
};

// Arm only after a successful local seat change. The next chase transition
// consumes the ticket, even if another action took the camera first.
struct CameraCut {
    int slot=-1;
    double pressed=0;

    bool take(int destination, double now) {
        const bool match=slot>=0 && destination==slot && now>=pressed && now-pressed<.35;
        *this={};
        return match;
    }
};

template<class Eligible, class Enter>
bool cycle(const Address* machines, std::size_t count, Address current, int dir,
           Eligible eligible, Enter enter) {
    if (!machines || !current || count<2 || count>65536 || (dir!=1 && dir!=-1)) return false;
    std::size_t index=0;
    while (index<count && machines[index]!=current) ++index;
    if (index==count) return false;
    for (std::size_t i=1; i<count; ++i) {
        index = dir>0 ? (index+1)%count : (index+count-1)%count;
        if (!machines[index] || machines[index]==current || !eligible(index)) continue;
        enter(index);
        return true;
    }
    return false;
}
} // namespace prairie
