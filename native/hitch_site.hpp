#pragma once
#include "hitch.hpp"
#include <cstdint>
#include <cstring>

// Current loader callback only. Do not retain pointers into the roster.
namespace prairie::hitch {
using Addr=uintptr_t;
template<class T> T read(Addr a) {
    T value;
    std::memcpy(&value,reinterpret_cast<const void*>(a),sizeof value);
    return value;
}
inline bool named(Addr machine,const char* name) {
    // Both delivered names fit the supported build's short libc++ string.
    const size_t n=std::strlen(name);
    return machine && n<=22 && read<unsigned char>(machine+8+23)==n &&
           !std::memcmp(reinterpret_cast<const void*>(machine+8),name,n);
}
inline Addr poses(Addr machine,unsigned index=0) {
    const Addr first=read<Addr>(machine+0x1d80),count=read<Addr>(machine+0x1d88);
    return first && count<=64 && count>index ? first : 0;
}
inline Frame body(Addr pose) {
    struct Axis {float x,y,z;};
    auto axis=[](Addr a) {
        auto v=read<Axis>(a);
        return Vec{v.x,v.y,v.z};
    };
    return {read<Vec>(pose+0xc0),axis(pose+0x80),axis(pose+0xa0)};
}
// CF5E3BC2 machine.towing() tests the truck's link. The game records
// the carrier on the trailer when coupling and clears it on release.
inline Addr tow(Addr truck) { return read<Addr>(truck+0x1158); }
inline Addr carrier(Addr bed) { return read<Addr>(bed+0x1050); }
inline Addr belly(Addr site,Addr truck) {
    if (!truck || !tow(truck)) return 0;
    size_t count=0;
    auto* list=ml_machines(site,&count);
    if (!list || count>4096) return 0;
    for (size_t i=0;i<count;++i) {
        auto bed=list[i];
        if (bed && tow(truck)==bed+0x1a60 && named(bed,"delivered_sc_b16") &&
            carrier(bed)==truck && poses(bed,3))
            return bed;
    }
    return 0;
}
inline Guide closest(Addr site,Addr truck) {
    if (!named(truck,"delivered_sc_c600") || tow(truck)) return {};
    auto t=poses(truck);
    if (!t) return {};
    size_t n=0;
    auto* list=ml_machines(site,&n);
    Guide best;
    if (!list || n>4096) return best;
    for (size_t i=0;i<n;++i) {
        if (!named(list[i],"delivered_sc_b16") || carrier(list[i])) continue;
        auto p=poses(list[i],3);
        if (!p) continue;
        auto g=measure(body(t),body(p));
        if (g.cue!=Cue::hidden && (best.cue==Cue::hidden || g.distance<best.distance)) best=g;
    }
    return best;
}
} // namespace prairie::hitch
