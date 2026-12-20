#pragma once
#include "hitch_site.hpp"
#include <algorithm>
#include <array>
#include <cstddef>

// CF5E3BC2 only. The physics thread owns all pins. The manager owns each
// PointConstraint from AddConstraints to RemoveConstraints, exactly one
// Update. Nothing in the game or its save can outlive a body via this joint.
namespace prairie::hitch {
struct alignas(32) PointSettings {
    Addr unused=0;
    uint32_t refs=0,enabled=1,priority=0,velocity=48,position=10;
    float size=1;
    uint64_t user=0;
    uint32_t space=0; // local to each body's centre of mass
    alignas(32) Vec a{},b{};
};
static_assert(sizeof(PointSettings)==128 && offsetof(PointSettings,a)==64 &&
              offsetof(PointSettings,b)==96);
using Update=uint32_t (*)(Addr,float,int,Addr,Addr);
using Create=Addr (*)(const PointSettings*,Addr,Addr);
using Manage=void (*)(Addr,Addr*,int);
struct Physics {
    Update update=nullptr;
    Create create=nullptr;
    Manage add=nullptr,remove=nullptr;
};
inline Physics physics;

inline Addr dynamicBody(Addr system,uint32_t id) {
    // Mirror the BodyInterface lookup. An unused entry can be an odd
    // freelist link. Compare the full ID including its generation.
    const auto access=read<Addr>(system+0x1a0);
    if (!access || id==UINT32_MAX) return 0;
    const auto pool=read<Addr>(access+8);
    const size_t index=id&0x7fffff;
    if (!pool || index>=read<size_t>(pool)) return 0;
    const auto table=read<Addr>(pool+16);
    if (!table) return 0;
    const auto b=read<Addr>(table+8*index);
    return b && !(b&1) && read<uint32_t>(b+0x80)==id &&
           read<uint8_t>(b+0x88)==2 && read<Addr>(b+0x58) ? b : 0;
}

inline Vec anchor(Addr b,Vec local) {
    struct Rotation { float x,y,z,w; };
    auto q=read<Rotation>(b+0x20);
    const Vec axis{q.x,q.y,q.z};
    const Vec twice=axis.cross(local)*2;
    return read<Vec>(b)+local+twice*q.w+axis.cross(twice);
}
struct Pin {
    Addr site=0,system=0,truck=0,trailer=0;
    uint32_t a=0,b=0,tick=0;
    Socket socket{};
    Vec saddle{},neck{},takeup{};
    bool solved=false;
    double elapsed=0;
    bool ready() const { return solved && takeup.dot(takeup)<1e-10; }
    void clear(const char* why) {
        if (truck) ml_log("C600 fifth released %s bodies=%08x/%08x tick=%u",why,a,b,tick);
        *this={};
    }
    // Only use fresh roster addresses. A driver can switch seats, leave
    // the engine off or park without releasing this pair.
    bool refresh(Addr current,uint32_t now,const Addr* roster,size_t n) {
        if (current!=site || now-tick>1 || !roster || n>4096) return false;
        Addr t=0,bp=0;
        for (size_t i=0;i<n;++i) {
            if (roster[i]==truck && named(roster[i],"delivered_sc_c600")) {
                if (auto p=poses(roster[i],2)) t=p+0x100;
            }
            Socket s;
            if (roster[i]==trailer && receiver(roster[i],s) && s.circuit==socket.circuit &&
                s.index==socket.index) {
                if (auto p=poses(roster[i],s.index)) bp=p+0x100*s.index;
            }
        }
        if (!t || !bp || read<uint32_t>(t)!=a || read<uint32_t>(bp)!=b) return false;
        tick=now;
        return true;
    }
};
inline thread_local std::array<Pin,16> pins{};
inline Pin* findPin(Addr truck) {
    for (auto& p:pins) if (p.truck==truck && truck) return &p;
    return nullptr;
}
inline void maintain(Addr site,bool reset) {
    size_t n=0;
    const Addr* roster=nullptr;
    for (auto& p:pins) if (p.truck) {
        if (!reset && !roster) roster=ml_machines(site,&n);
        if (reset || !p.refresh(site,read<uint32_t>(site+0x162fc),roster,n))
            p.clear("site or body changed");
    }
}
inline bool capture(Addr site,Addr system,Addr truck,Candidate candidate,uint32_t tick) {
    if (!physics.update || !system || !truck || !candidate.trailer) return false;
    Pin* slot=nullptr;
    for (auto& p:pins) {
        if (p.truck==truck || p.trailer==candidate.trailer) return false;
        if (!p.truck && !slot) slot=&p;
    }
    if (!slot) return false;
    // A station removal may have happened since the last guide sample.
    Candidate fresh;
    if (!closest(site,truck,&fresh).seated || fresh.trailer!=candidate.trailer ||
        fresh.socket.circuit!=candidate.socket.circuit) return false;
    candidate=fresh;
    auto t=poses(truck,2),bp=poses(candidate.trailer,candidate.socket.index);
    if (!t || !bp) return false;
    bp+=candidate.socket.index*0x100;
    auto a=read<uint32_t>(t+0x100),b=read<uint32_t>(bp);
    if (a==b) return false;
    auto sa=dynamicBody(system,a),sb=dynamicBody(system,b);
    if (!sa || !sb) return false;
    auto fifth=body(t+0x100),bed=body(bp);
    auto g=measure(body(t),fifth,bed,candidate.socket);
    if (!g.seated || (std::abs(g.angle)>25 && (std::abs(g.side)>.12 || std::abs(g.along)>.12))) return false;
    // The pose row is at the authored origin, Jolt is at the COM.
    Vec x=world(fifth,{0,-.04,0}),y=world(bed,candidate.socket.bearing);
    Vec left=project(fifth,x-read<Vec>(sa)),right=project(bed,y-read<Vec>(sb));
    Vec delta=project(bed,x-y);
    if (!(left.dot(left)<2 && right.dot(right)<400 && delta.dot(delta)<.45*.45)) return false;
    // Guard against a stale pose row or a different origin convention.
    auto da=anchor(sa,left)-x,db=anchor(sb,right)-y;
    if (!(da.dot(da)<.01 && db.dot(db)<.01)) return false;
    *slot={site,system,truck,candidate.trailer,a,b,tick,candidate.socket,left,right,delta,false};
    ml_log("C600 fifth captured bodies=%08x/%08x yaw=%.1f takeup=%.3f",a,b,g.angle,std::sqrt(delta.dot(delta)));
    return true;
}
inline uint32_t solve(Addr system,float dt,int steps,Addr allocator,Addr jobs) {
    std::array<Addr,pins.size()> joints{};
    std::array<Pin*,pins.size()> mounted{};
    int count=0;
    for (auto& p:pins) {
        if (!p.truck || p.system!=system) continue;
        auto a=dynamicBody(system,p.a),b=dynamicBody(system,p.b);
        if (!a || !b) { p.clear("body gone"); continue; }
        // Reject a respawn before introducing a long-distance constraint.
        Vec gap=anchor(a,p.saddle)-anchor(b,p.neck+p.takeup);
        if (!(gap.dot(gap)<.8*.8)) { p.clear("relocated"); continue; }
        if (!p.solved && (p.elapsed+=dt)>2.) { p.clear("closure timeout"); continue; }
        double length=std::sqrt(p.takeup.dot(p.takeup));
        if (length>0) p.takeup=p.takeup*std::max(0.,1.-.65*std::min(double(dt),.04)/length);
        PointSettings settings{};
        settings.a=p.saddle;
        settings.b=p.neck+p.takeup;
        Addr joint=physics.create(&settings,a,b);
        if (!joint) { p.clear("creation failed"); continue; }
        mounted[count]=&p;
        joints[count++]=joint;
    }
    // Append after the game's joints. The solver completes its jobs before
    // returning. Removal drops the manager's sole reference, including on
    // an update reporting capacity errors.
    if (count) physics.add(system+0x350,joints.data(),count);
    auto result=physics.update(system,dt,steps,allocator,jobs);
    if (count) physics.remove(system+0x350,joints.data(),count);
    for (int i=0;i<count;++i) {
        auto& p=*mounted[i];
        auto a=dynamicBody(system,p.a),b=dynamicBody(system,p.b);
        if (!a || !b) { p.clear("body gone"); continue; }
        const Vec gap=anchor(a,p.saddle)-anchor(b,p.neck);
        // Confirm closure from the solved bodies once. Neither the approach
        // window nor transient solver error is a release command.
        if (!p.solved && !result && p.takeup.dot(p.takeup)<1e-10 && gap.dot(gap)<.05*.05) {
            p.solved=true;
            ml_log("C600 fifth locked bodies=%08x/%08x tick=%u gap=%.3f",p.a,p.b,p.tick,std::sqrt(gap.dot(gap)));
        } else if (result || (p.tick%60==0 && gap.dot(gap)>.05*.05)) {
            ml_log("C600 fifth tick=%u gap=%.3f update=%u",p.tick,std::sqrt(gap.dot(gap)),result);
        }
    }
    return result;
}
} // namespace prairie::hitch
