#pragma once
#include "b16.hpp"
#include <cstdint>
#include <cstring>

// Current loader callback only. Do not retain pointers into the roster.
namespace prairie::b16 {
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
    const Addr first=read<Addr>(machine+0x1d80),count=read<Addr>(machine+0x1d88);
    return first && count==4 ? first : 0;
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
inline Addr gatePoses(Addr site,Addr truck) {
    const auto link=truck ? tow(truck) : 0;
    if (!link) return 0;
    size_t count=0;
    auto* list=ml_machines(site,&count);
    if (!list || count>4096) return 0;
    for (size_t i=0;i<count;++i) {
        auto bed=list[i];
        if (bed && link==bed+0x1a60 && named(bed,"delivered_sc_b16") &&
            carrier(bed)==truck)
            return poses(bed);
    }
    return 0;
}
} // namespace prairie::b16
