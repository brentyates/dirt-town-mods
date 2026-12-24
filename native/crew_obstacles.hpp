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
inline void surveyObjects(uintptr_t site,Obstacles& out) {
    out.clear();
    Bodies bodies(site);
    if (!bodies.array) return;
    auto scan=[&](size_t offset,size_t stride,size_t bodyOffset,bool rocks) {
        uintptr_t base=at<uintptr_t>(site,offset);
        size_t n=at<size_t>(site,offset+8);
        if (!base || n>500000 || n>(UINTPTR_MAX-base)/stride) return;
        for (size_t i=0;i<n;++i) {
            uintptr_t record=base+i*stride;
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
    };
    scan(0xffc0,0x2e0,0x2c4,false);
    scan(0x11040,0x480,0,true);
}
} // namespace prairie::nav
