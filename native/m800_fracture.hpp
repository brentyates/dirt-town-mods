#pragma once

// Shared arithmetic for the Mac observer and the offline dispatch tests.
#include <algorithm>
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string_view>

namespace m800 {
using Body = std::uint32_t;
constexpr Body invalid = UINT32_MAX;
struct Point { double x, y, z; };
struct Axis { float x, y, z; };

// Subset of a load row from the physics pass. Read the two IDs in order.
// The point is in world coordinates. Ignore the padded fourth component.
struct Load {
    Body source, target;
    std::byte unused[24];
    Point at;
    std::byte padding[8];
    float normal_x, normal_y, normal_z, padding_w, impulse;
    std::byte tail[44];
};
static_assert(sizeof(Load)==0x80 && offsetof(Load, at)==0x20 &&
              offsetof(Load, normal_y)==0x44 && offsetof(Load, impulse)==0x50);

// Keep one entry per native slot, including ineligible entries. Resolve
// bounds and pose from the same current piece, never the original tree.
struct Stem {
    Body body = invalid;
    bool confirmed_log = false, unprotected = false;
    Point origin{};
    Axis local_y{};
    float lower = 0, upper = 0;
};

struct Sample {
    void* site = nullptr;
    // Both identify the completed solve, even if read at the next tick.
    std::uint64_t tick = 0, solved_tick = 0;
    bool single_player = false, powered = false;
    std::string_view controlled, part;
    Body drum = invalid;
    float shaft_deg_per_sec = 0, whole_below_m = 0;
    const Load* loads = nullptr;
    std::size_t load_count = 0;
    const Stem* slots = nullptr;
    std::size_t slot_count = 0;
};

// Inferred arm64 argument shapes. Only test recorders are supplied here.
using Split = void (*)(void*, std::size_t, float, float);
using Whole = void (*)(void*, std::size_t);

inline bool finite(Point p) {
    return std::isfinite(p.x) && std::isfinite(p.y) && std::isfinite(p.z);
}

// Input pose must refer to the current piece and the same solve as the hit.
inline bool cut_limits(const Stem& stem, Point at, float& lo, float& hi) {
    const auto a=stem.local_y;
    const auto p=at, o=stem.origin;
    const float norm2=a.x*a.x+a.y*a.y+a.z*a.z;
    if (!finite(o) || !std::isfinite(norm2) || std::abs(norm2-1)>.003f ||
        !std::isfinite(stem.lower) || !std::isfinite(stem.upper) ||
        !(stem.lower<stem.upper)) return false;
    const double base=(o.x*a.x+o.y*a.y)+o.z*a.z;
    const float along=static_cast<float>(((p.x*a.x-base)+p.y*a.y)+p.z*a.z);
    if (!std::isfinite(along)) return false;
    const float center=std::clamp(along,stem.lower,stem.upper);
    lo=std::max(stem.lower,center-.75f);
    hi=std::min(stem.upper,center+.75f);
    return lo<hi;
}

inline float bearing(const Load& row) {
    return row.normal_y>=.5f && row.impulse>0 ? row.impulse*row.normal_y : 0;
}

class Cutter {
    // One instance per site session. Never hold a pointer or index to a piece
    // across a callback. A new contact requires an observed gap.
    std::uint64_t last_tick = 0;
    bool latched = false;
public:
    bool step(const Sample& s, Split split, Whole whole) {
        if (!s.site || !s.single_player || s.tick<=last_tick || s.solved_tick!=s.tick ||
            s.controlled!="delivered_sc_breaker800" || s.part!="drum" || s.drum==invalid ||
            (!s.loads && s.load_count) || (!s.slots && s.slot_count)) return false;
        last_tick=s.tick;
        const Load* hit=nullptr;
        std::size_t index=0;
        float strongest=0;
        for (std::size_t i=0; i<s.load_count; ++i) {
            const auto& row=s.loads[i];
            if (row.source!=s.drum || row.target==invalid || row.target==s.drum) continue;
            for (std::size_t j=0; j<s.slot_count; ++j) {
                const auto& stem=s.slots[j];
                if (stem.body!=row.target) continue;
                // Two different logs or a duplicated ID are ambiguous.
                if (hit && index!=j) return false;
                if (!stem.confirmed_log || !stem.unprotected || !finite(row.at) ||
                    !std::isfinite(row.impulse) || !std::isfinite(row.normal_y) ||
                    std::abs(row.normal_y)>1.001f) return false;
                // A strong sideways or separating contact must not mask
                // another tooth bearing down on this same piece.
                float score=bearing(row);
                if (!hit || score>strongest) {
                    index=j;
                    hit=&row;
                    strongest=score;
                }
            }
        }
        if (!hit) { latched=false; return false; }
        // Limit the prototype to the ordinary downward-bearing branch.
        // A side pinch, a stalled shaft or a stationary tooth is insufficient.
        if (latched || !s.powered || !std::isfinite(s.shaft_deg_per_sec) ||
            std::abs(s.shaft_deg_per_sec)<=90 || strongest<=0 || !std::isfinite(strongest) ||
            !std::isfinite(s.whole_below_m) || s.whole_below_m<=0) return false;
        const auto& stem=s.slots[index];
        float lo,hi;
        if (!cut_limits(stem,hit->at,lo,hi)) return false;
        const bool short_log=stem.upper-stem.lower<s.whole_below_m;
        if (short_log ? !whole : !split) return false;
        latched=true;
        // Either operation may reorder or invalidate every slot.
        if (short_log) whole(s.site,index);
        else split(s.site,index,lo,hi);
        return true;
    }
};
} // namespace m800
