#pragma once
#include "crew_navigation.hpp"
#include <cstring>

namespace prairie::nav {
// Only inside a CF5E3BC2 site step. Follow the same size, free-slot and
// generation checks as the game's body transform lookup. Store only positions.
template<class T> T at(uintptr_t from,size_t off) {
    T v;
    std::memcpy(&v,reinterpret_cast<void*>(from+off),sizeof v);
    return v;
}
struct Bodies {
    uintptr_t array=0;
    size_t size=0;
    explicit Bodies(uintptr_t site) {
        auto world=at<uintptr_t>(site,0x47c0+0x28);
        auto system=world ? at<uintptr_t>(world,0x38) : 0;
        auto manager=system ? at<uintptr_t>(system,0x1a8) : 0;
        if (manager) {
            size=at<size_t>(manager,0);
            if (size<=0x800000) array=at<uintptr_t>(manager,16);
        }
    }
    bool centre(uint32_t id,Pos& p) const {
        size_t index=id&0x7fffff;
        if (!array || id==UINT32_MAX || index>=size) return false;
        auto body=at<uintptr_t>(array,index*8);
        if (!body || (body&7) || at<uint32_t>(body,0x80)!=id) return false;
        p={float(at<double>(body,0)),float(at<double>(body,16))};
        return std::abs(p.x)<1e6f && std::abs(p.z)<1e6f;
    }
};

// Obstacle extents are clearance estimates. A log is longer than a trunk
// is wide. A buried rock and a loose one can share a body size.
// Reacquire every pointer on each site tick. Keep the previous complete
// survey until the next one is finished, including during vector relocation.
struct Survey {
    size_t index=0;
    bool rocks=false;
    bool advance(uintptr_t site,Obstacles& out,size_t budget=4096) {
        if (!index && !rocks) out.clear();
        Bodies bodies(site);
        if (!bodies.array) { out.clear(); *this={}; return true; }
        while (budget) {
            size_t offset=rocks ? 0x11040 : 0xffc0;
            size_t stride=rocks ? 0x480 : 0x2e0;
            size_t bodyOffset=rocks ? 0 : 0x2c4;
            uintptr_t base=at<uintptr_t>(site,offset);
            size_t n=at<size_t>(site,offset+8);
            if (!base || n>500000 || n>(UINTPTR_MAX-base)/stride) n=0;
            size_t end=std::min(n,index+budget);
            for (;index<end;++index,--budget) {
                uintptr_t record=base+index*stride;
                Pos p;
                float radius;
                if (rocks) {
                    double volume=at<double>(record,0x20);
                    if (!(volume>.025 && volume<10000)) continue;
                    // Cover the half-diagonal of observed rock bounding boxes,
                    // including oblique approaches and a small rounding allowance.
                    radius=std::min(20.f,1.1f*float(std::cbrt(volume)));
                } else radius=at<uint8_t>(record,0xe0)==1 ? .65f : 2.5f;
                if (bodies.centre(at<uint32_t>(record,bodyOffset),p)) out.insert(p,radius);
            }
            if (index<n) return false;
            index=0;
            if (rocks) { rocks=false; return true; }
            rocks=true;
        }
        return false;
    }
};
inline void surveyObjects(uintptr_t site,Obstacles& out) {
    Survey cursor;
    while (!cursor.advance(site,out)) {}
}
} // namespace prairie::nav
