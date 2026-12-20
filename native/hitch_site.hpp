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
inline Addr poses(Addr machine) {
    const Addr first=read<Addr>(machine+0x12f8),end=read<Addr>(machine+0x1300);
    return first && end>first && end-first==3*0xe0 ? first : 0;
}
inline Frame body(Addr pose) {
    struct Axis {float x,y,z;};
    auto axis=[](Addr a) {
        auto v=read<Axis>(a);
        return Vec{v.x,v.y,v.z};
    };
    return {read<Vec>(pose+0xc0),axis(pose+0x80),axis(pose+0xa0)};
}
inline Guide closest(Addr site,Addr truck) {
    if (!named(truck,"delivered_sc_c600")) return {};
    auto t=poses(truck);
    if (!t) return {};
    auto cab=body(t),saddle=body(t+0xe0);
    size_t count=0;
    auto roster=ml_machines(site,&count);
    Guide best;
    if (!roster || count>4096) return best;
    for (size_t i=0;i<count;i++) {
        if (!named(roster[i],"delivered_sc_b16")) continue;
        auto b=poses(roster[i]);
        if (!b) continue;
        auto g=measure(cab,saddle,body(b));
        if (g.cue!=Cue::hidden && (best.cue==Cue::hidden || g.distance<best.distance)) best=g;
    }
    return best;
}
} // namespace prairie::hitch
