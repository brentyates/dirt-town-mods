#pragma once
#include "crew_obstacles.hpp"

namespace prairie::nav {
// CF5E per-wheel diagnostic fields. Missing vectors are common on inactive
// machinery. Never infer traction from a wheel that isn't grounded.
struct Grip {
    int contacts=0,spinning=0;
};
inline Grip grip(uintptr_t machine) {
    Grip g;
    size_t n=at<size_t>(machine,0xf88);
    if (n<2 || n>32) return g;
    auto values=[&](size_t offset) {
        return at<size_t>(machine,offset+8)==n ? at<uintptr_t>(machine,offset) : uintptr_t(0);
    };
    auto contact=values(0x448),ratio=values(0x2d8),speed=values(0x2f0);
    if (!contact || !ratio || !speed) return g;
    for (size_t i=0;i<n;++i) {
        if (at<uint8_t>(contact,i)!=1) continue;
        float slip=at<float>(ratio,4*i),difference=at<float>(speed,4*i);
        if (!std::isfinite(slip+difference)) return {};
        ++g.contacts;
        if (std::abs(slip)>.50f && std::abs(difference)>1.5f) ++g.spinning;
    }
    return g;
}

struct Spin {
    float seconds=0;
    bool excessive(Grip wheels,float demand,float brake,float dt) {
        if (wheels.spinning>=2 && 2*wheels.spinning>=wheels.contacts &&
            std::abs(demand)>.5f && brake<.1f)
            seconds+=dt;
        else seconds=std::max(0.f,seconds-2*dt);
        return seconds>.45f;
    }
};

// Only keep one tick of displacement. A slot change, missing sample or
// implausible jump invalidates the prediction immediately.
struct Motion {
    uintptr_t machine=0;
    Pos previous{},velocity{};
    void sample(uintptr_t id,Pos p,float dt) {
        if (!id || !std::isfinite(p.x+p.z)) { *this={}; return; }
        if (machine==id && dt>.001f && dt<.1f && distance(p,previous)<dt*32) {
            velocity={(p.x-previous.x)/dt,(p.z-previous.z)/dt};
        } else velocity={};
        previous=p;
        machine=id;
    }

    template<class Hit>
    bool crosses(uintptr_t id,Pos start,float radius,Hit hit) const {
        if (machine!=id) return false;
        float travel=std::hypot(velocity.x,velocity.z);
        if (travel<.5f || !(travel<32)) return false;
        int count=int(std::ceil(travel));
        for (int i=1;i<=count;++i) {
            float t=float(i)/count;
            if (hit({start.x+t*velocity.x,start.z+t*velocity.z},radius)) return true;
        }
        return false;
    }
};
} // namespace prairie::nav
