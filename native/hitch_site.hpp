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
    const Addr first=read<Addr>(machine+0x12f8),end=read<Addr>(machine+0x1300);
    return first && end>first && end-first<=64*0xe0 && (end-first)%0xe0==0 && (end-first)/0xe0>index ? first : 0;
}
inline Frame body(Addr pose) {
    struct Axis {float x,y,z;};
    auto axis=[](Addr a) {
        auto v=read<Axis>(a);
        return Vec{v.x,v.y,v.z};
    };
    return {read<Vec>(pose+0xc0),axis(pose+0x80),axis(pose+0xa0)};
}
inline bool receiver(Addr machine,Socket& socket) {
    if (named(machine,"delivered_sc_b16")) {
        socket={{0,1.52,5},.21,Circuit::belly,0};
        return true;
    }
    // Opt in with sc_fw_<1..6 chars> for the standard neck. Register
    // different bearing offsets/body indices explicitly above.
    constexpr char prefix[]="delivered_sc_fw_";
    if (!machine) return false;
    const auto n=read<unsigned char>(machine+8+23);
    if (n<sizeof prefix || n>22 ||
        std::memcmp(reinterpret_cast<const void*>(machine+8),prefix,sizeof prefix-1)) return false;
    socket={};
    return true;
}
struct Candidate {
    Addr trailer=0;
    Socket socket{};
};
inline Guide closest(Addr site,Addr truck,Candidate* selected=nullptr) {
    if (selected) *selected={};
    if (!named(truck,"delivered_sc_c600")) return {};
    auto t=poses(truck,2);
    if (!t) return {};
    auto cab=body(t),saddle=body(t+0xe0);
    size_t count=0;
    auto roster=ml_machines(site,&count);
    Guide best;
    if (!roster || count>4096) return best;
    for (size_t i=0;i<count;i++) {
        Socket socket;
        if (!receiver(roster[i],socket)) continue;
        auto b=poses(roster[i],socket.index);
        if (!b) continue;
        auto g=measure(cab,saddle,body(b+socket.index*0xe0),socket);
        if (g.cue!=Cue::hidden && (best.cue==Cue::hidden || g.distance<best.distance)) {
            best=g;
            if (selected) *selected={roster[i],socket};
        }
    }
    return best;
}
} // namespace prairie::hitch
