// Offline call recorders. No game or mod loader is linked.
#include "../native/m800_fracture.hpp"
#include <cassert>
#include <cstring>
#include <iostream>
#include <vector>

using namespace m800;
struct Recorder {
    int calls=0;
    std::size_t index=0;
    float lo=0, hi=0;
    bool whole=false;
    std::vector<Stem> slots;
};

static void record(void* site, std::size_t i, float lo, float hi) {
    auto& r=*static_cast<Recorder*>(site);
    ++r.calls;
    r.index=i;
    r.lo=lo;
    r.hi=hi;
    r.whole=lo==hi;
    // Force the invalidation that a native split can cause.
    std::vector<Stem>().swap(r.slots);
}
static void retire(void* site, std::size_t i) { record(site,i,0,0); }

struct Trial {
    Recorder r;
    Load rows[3]{};
    Sample s;
    Cutter cutter;
    Trial() {
        s.site=&r;
        s.tick=s.solved_tick=42;
        s.single_player=s.powered=true;
        s.controlled="delivered_sc_breaker800";
        s.part="drum";
        s.drum=72;
        s.shaft_deg_per_sec=320;
        s.whole_below_m=2; // Synthetic threshold for exercising both branches.
        s.loads=rows;
        s.load_count=3;
        r.slots={{}, {81,true,true,{10,30,40},{1,0,0},-3,5}};
        rows[0].source=72;
        rows[0].target=81;
        rows[0].at={11,30,40};
        rows[0].normal_y=.9f;
        rows[0].impulse=20;
        rows[1]=rows[0];
        rows[1].at.x=13;
        rows[1].impulse=24;
        rows[1].normal_y=.6f; // Higher impulse, lower downward component.
        rows[2]=rows[0];
        rows[2].source=71; // Head contact.
        rows[2].impulse=100;
        rows[2].at.x=9;
    }
    bool run() {
        s.slots=r.slots.data();
        s.slot_count=r.slots.size();
        return cutter.step(s,record,retire);
    }
    void next() { s.solved_tick=++s.tick; }
};
template<class F> void reject(F change) {
    Trial t;
    change(t);
    assert(!t.run() && t.r.calls==0);
}

int main() {
    // Build one contact from its byte positions independently of Load.
    Trial packed;
    unsigned char bytes[128]{};
    const Body pair[]={72,81};
    const double xyz[]={10.25,30,40};
    const float normal=1, impulse=85;
    std::memcpy(bytes,pair,sizeof pair);
    std::memcpy(bytes+32,xyz,sizeof xyz);
    std::memcpy(bytes+68,&normal,sizeof normal);
    std::memcpy(bytes+80,&impulse,sizeof impulse);
    std::memcpy(packed.rows,bytes,sizeof bytes);
    packed.s.load_count=1;
    assert(packed.run() && packed.r.lo==-.5f && packed.r.hi==1);
    Trial t;
    auto saved=t.r.slots;
    assert(t.run() && t.r.calls==1 && t.r.index==1 && !t.r.whole);
    assert(t.r.lo==.25f && t.r.hi==1.75f);
    std::swap(saved[0],saved[1]);
    t.r.slots=saved;
    assert(!t.run()); // same tick, reordered slots
    t.next();
    assert(!t.run()); // continuous contact
    t.next(); t.s.load_count=0;
    assert(!t.run());
    t.next(); t.s.load_count=3;
    t.rows[0].at.x=15;
    assert(t.run() && t.r.index==0 && t.r.lo==4.25f && t.r.hi==5);
    assert(t.r.calls==2);
    Trial small;
    small.r.slots[1].upper=-1.5f;
    small.rows[0].at.x=8;
    assert(small.run() && small.r.whole && small.r.index==1);
    Trial edge;
    edge.r.slots[1].upper=-1;
    edge.rows[0].at.x=7;
    assert(edge.run() && !edge.r.whole && edge.r.lo==-3 && edge.r.hi==-2.25f);
    Trial tilted;
    tilted.r.slots[1].local_y={0,-.6f,.8f};
    tilted.rows[0].at={10,28.8,41.6}; // Exactly 2 m up this inclined stem.
    tilted.rows[1].normal_y=.3f;
    tilted.rows[1].impulse=1000;
    assert(tilted.run() && std::abs(tilted.r.lo-1.25f)<1e-5f &&
           std::abs(tilted.r.hi-2.75f)<1e-5f);
    Trial missing;
    missing.s.slots=missing.r.slots.data();
    missing.s.slot_count=missing.r.slots.size();
    assert(!missing.cutter.step(missing.s,nullptr,retire) && missing.r.calls==0);
    reject([](Trial& v){v.s.powered=false;});
    reject([](Trial& v){v.s.single_player=false;});
    reject([](Trial& v){v.s.controlled="other";});
    reject([](Trial& v){v.s.part="head";});
    reject([](Trial& v){v.s.shaft_deg_per_sec=0;});
    reject([](Trial& v){v.s.shaft_deg_per_sec=NAN;});
    reject([](Trial& v){v.s.drum=70;});
    reject([](Trial& v){
        for (auto& hit : v.rows) std::swap(hit.source, hit.target);
    });
    reject([](Trial& v){v.rows[0].target=v.rows[1].target=invalid;});
    reject([](Trial& v){--v.s.solved_tick;});
    reject([](Trial& v){v.r.slots[1].body+=0x800000;}); // same low bits, new ID
    reject([](Trial& v){v.r.slots[1].confirmed_log=false;});
    reject([](Trial& v){v.r.slots[1].unprotected=false;});
    reject([](Trial& v){v.r.slots[0]=v.r.slots[1];});
    reject([](Trial& v){
        v.r.slots[0]=v.r.slots[1]; v.r.slots[0].body=82; v.rows[1].target=82;
    });
    reject([](Trial& v){v.rows[0].normal_y=v.rows[1].normal_y=.1f;});
    reject([](Trial& v){v.rows[0].impulse=v.rows[1].impulse=0;});
    reject([](Trial& v){v.rows[0].at.y=NAN;});
    reject([](Trial& v){v.r.slots[1].local_y={0,0,0};});
    reject([](Trial& v){v.r.slots[1].lower=6;});
    reject([](Trial& v){v.s.whole_below_m=0;});
    std::cout<<"M800 offline native argument and contact tests passed\n";
}
