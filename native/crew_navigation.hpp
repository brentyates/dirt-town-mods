#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <unordered_map>
#include <vector>

namespace prairie::nav {
struct Pos { float x,z; };
inline float distance(Pos a,Pos b) { return std::hypot(a.x-b.x,a.z-b.z); }

struct Limits {
    float width,side,grade,step,crest,brake;
};
inline Limits limits(bool loaded,bool loader=false) {
    if (loader) return {1.65f,.18f,.32f,.4f,.36f,1.4f};
    if (loaded) return {1.8f,.19f,.27f,.35f,.32f,1.15f};
    return {1.8f,.25f,.36f,.44f,.42f,1.6f};
}

enum class Danger { none, missing, bank, grade, rut, obstacle, failed };
inline const char* reason(Danger d) {
    switch(d) {
    case Danger::missing: return "unknown ground";
    case Danger::bank: return "side slope";
    case Danger::grade: return "steep grade";
    case Danger::rut: return "rut or crest";
    case Danger::obstacle: return "rock or timber";
    case Danger::failed: return "recent stall";
    default: return "clear";
    }
}

// Approximate fixed objects with circles. A lookup only visits obstacles
// overlapping this 8 m bin. Keep world sampling out of the search loop.
class Obstacles {
    struct Circle { Pos p; float r; };
    struct Bin { uint64_t epoch=0; std::vector<Circle> objects; };
    std::unordered_map<uint64_t,Bin> bins;
    uint64_t epoch=1;
    static int cell(float v) { return int(std::floor(v/8)); }
    static uint64_t key(int x,int z) { return (uint64_t(uint32_t(x))<<32)|uint32_t(z); }
public:
    void clear() { ++epoch; }
    void insert(Pos p,float radius) {
        if (!(std::abs(p.x)<1e6f && std::abs(p.z)<1e6f && radius>0 && radius<=20)) return;
        float reach=radius+4;
        for (int i=cell(p.x-reach);i<=cell(p.x+reach);++i)
            for (int j=cell(p.z-reach);j<=cell(p.z+reach);++j) {
                auto& bin=bins[key(i,j)];
                if (bin.epoch!=epoch) {
                    bin.epoch=epoch;
                    bin.objects.clear();
                }
                bin.objects.push_back({p,radius});
            }
    }
    bool near(Pos p,float width) const {
        if (!(std::abs(p.x)<1e6f && std::abs(p.z)<1e6f)) return true;
        auto it=bins.find(key(cell(p.x),cell(p.z)));
        if (it!=bins.end() && it->second.epoch==epoch) for (auto o:it->second.objects) {
            float x=o.p.x-p.x,z=o.p.z-p.z,r=width+o.r;
            if (x*x+z*z<r*r) return true;
        }
        return false;
    }
};

// One site, all drivers. Terrain is editable, so give observations a lifetime.
struct Trouble {
    struct Spot { Pos p; unsigned until; };
    Spot spots[24]{};
    unsigned next=0;
    void mark(Pos p,unsigned tick) { spots[next++%24]={p,tick+60*90}; }
    bool contains(Pos p,unsigned tick) const {
        for (const auto& spot:spots) if (tick<spot.until && distance(p,spot.p)<3.5f) return true;
        return false;
    }
};

// A short-lived preference for places the player actually crossed. A seat
// switch, teleport, walker or a stationary vehicle leaves no connecting trail.
struct Tracks {
    std::unordered_map<uint64_t,unsigned> until;
    uintptr_t previous=0;
    Pos last{};
    static uint64_t key(Pos p) {
        return (uint64_t(uint32_t(int(std::floor(p.x/3))))<<32)|
               uint32_t(int(std::floor(p.z/3)));
    }
    void sample(uintptr_t machine,Pos p,unsigned tick) {
        if (!machine || !(std::abs(p.x)<1e6f && std::abs(p.z)<1e6f)) { previous=0; return; }
        float metres=distance(p,last);
        if (machine==previous && metres>.5f && metres<9) {
            if (until.size()>8192) until.clear();
            for (int i=0;i<=4;++i) {
                Pos q{last.x+(p.x-last.x)*i/4,last.z+(p.z-last.z)*i/4};
                until[key(q)]=tick+60*600;
            }
        }
        previous=machine;
        last=p;
    }
    bool used(Pos p,unsigned tick) const {
        auto it=until.find(key(p));
        return it!=until.end() && tick<it->second;
    }
};

struct Section {
    float left,mid,right;
    float average() const { return .25f*(left+right+2*mid); }
};
template<class Height>
Section wheels(Pos p,Pos f,float w,Height height) {
    return {height(p.x-w*f.z,p.z+w*f.x),height(p.x,p.z),height(p.x+w*f.z,p.z-w*f.x)};
}

struct Verdict {
    Danger risk=Danger::none;
    Pos spot{};
    float metres=0;
    float speed=100;
};

// Sample both wheel lines between planner vertices, including their endpoints.
// The two opposite wheels may be level even with a high ridge under the belly.
template<class Height,class Obstacle>
Verdict inspect(Pos a,Pos b,Limits lim,Height height,Obstacle obstacle) {
    Verdict v;
    const float len=distance(a,b);
    if (!std::isfinite(len) || len>3000) return {Danger::missing,a};
    if (len<.01f) return v;
    const Pos f{(b.x-a.x)/len,(b.z-a.z)/len};
    const int count=int(std::ceil(len/.6f));
    const float step=len/count;
    Section prev{};
    float lastSlope=0;
    for (int i=0;i<=count;++i) {
        v.metres=i*step;
        Pos p{a.x+f.x*v.metres,a.z+f.z*v.metres};
        v.spot=p;
        if (obstacle(p,lim.width+.25f)) { v.risk=Danger::obstacle; break; }
        Section s=wheels(p,f,lim.width,height);
        if (!std::isfinite(s.left+s.mid+s.right)) { v.risk=Danger::missing; break; }
        // Tread interiors matter when a narrow flood or washout fits
        // between the centre sample and the outside edge of the tyre.
        float half=lim.width*.5f;
        float innerL=height(p.x-half*f.z,p.z+half*f.x);
        float innerR=height(p.x+half*f.z,p.z-half*f.x);
        if (!std::isfinite(innerL+innerR)) { v.risk=Danger::missing; break; }
        if (std::abs(innerL-.5f*(s.left+s.mid))>lim.crest ||
            std::abs(innerR-.5f*(s.right+s.mid))>lim.crest) { v.risk=Danger::rut; break; }
        float side=std::abs(s.left-s.right)/(2*lim.width);
        float crown=std::abs(s.mid-(s.left+s.right)*.5f);
        if (side>lim.side) { v.risk=Danger::bank; break; }
        if (crown>lim.crest) { v.risk=Danger::rut; break; }
        float slope=0;
        if (i) {
            slope=(s.average()-prev.average())/step;
            float bump=std::max({std::abs(s.left-prev.left),std::abs(s.mid-prev.mid),
                                 std::abs(s.right-prev.right)});
            if (bump>lim.step || (i>1 && std::abs(slope-lastSlope)>.42f)) { v.risk=Danger::rut; break; }
            if (std::abs(slope)>lim.grade) { v.risk=Danger::grade; break; }
        }
        float strain=std::max({side/lim.side,crown/lim.crest,std::abs(slope)/lim.grade});
        if (strain>.3f) v.speed=std::min(v.speed,8.f-5.8f*strain);
        prev=s;
        lastSlope=slope;
    }
    return v;
}

// Only count sustained drive demand. Waiting for a machine, steering to lock
// and intentional stops are not evidence against this patch of ground.
struct Effort {
    Pos start{};
    float elapsed=0,sign=0;
    bool stalled(Pos here,float throttle,float brake,float dt,float yaw=0) {
        if (std::abs(throttle)<.55f || brake>.1f || !(dt>0 && dt<=.1f)) { elapsed=0; return false; }
        float direction=throttle>0 ? 1.f : -1.f;
        float advance=(here.x-start.x)*std::sin(yaw)+(here.z-start.z)*std::cos(yaw);
        if (!elapsed || sign!=direction || direction*advance>.65f) {
            start=here;
            sign=direction;
            elapsed=0;
        }
        elapsed+=dt;
        if (elapsed<2.5f) return false;
        elapsed=0;
        return true;
    }
};
} // namespace prairie::nav
