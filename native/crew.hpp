#pragma once
#include <cstddef>
#include <cstdint>

namespace prairie::crew {
struct Roster {
    const uintptr_t* machines;
    size_t count;
    const int32_t* owners;
    size_t ownerCount;
    int32_t player;
    uintptr_t occupied;

    bool local() const {
        if (!machines || !owners || !occupied || !count || count>4096 ||
            count!=ownerCount || player<0) return false;
        bool found=false;
        for (size_t i=0;i<count;++i) {
            if (owners[i]>=0 && owners[i]!=player) return false;
            if (machines[i]==occupied) {
                if (owners[i]!=player || found) return false;
                found=true;
            }
        }
        return found;
    }

    // Call after local(). Release the assignment even on slot churn. A matching
    // class is insufficient evidence that this is still the player's truck.
    bool available(int slot, uintptr_t machine) const {
        return slot>=0 && size_t(slot)<count && machine && machine!=occupied &&
               machines[slot]==machine && owners[slot]==player;
    }
};

enum class Task { Haul, Load, Grade };
struct Plan {
    Task task;
    bool pickup, dump;
    bool road;
    int marks;
    bool linked;
    const char* missing() const {
        switch (task) {
        case Task::Haul:
            if (!pickup) return "Mark the pickup position";
            if (!dump) return "Mark the dump position";
            return nullptr;
        case Task::Load:
            if (!linked) return "Choose the haul job to load";
            if (road) return "Select a plane for digging";
            break;
        case Task::Grade:
            if (road) return marks<2 ? "Set two road sticks" : nullptr;
            break;
        }
        return marks<3 ? "Set three sticks around the area" : nullptr;
    }
};
} // namespace prairie::crew
