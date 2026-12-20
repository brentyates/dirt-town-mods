#pragma once

#include "m800_fracture.hpp"
#include "road_profile.hpp"
#include <cstring>
#include <vector>

// Build-specific view of the D2C66119 arm64 build. Only use inside the loader's
// current callback. Do not keep game object addresses between observations.
namespace m800::site {
using Address = std::uintptr_t;
static_assert(sizeof(Address)==8);

enum class Stage { idle, clear, standing, felled, log, ambiguous, unavailable };
struct Observation {
    Stage stage=Stage::unavailable;
    std::uint32_t tick=0;
    Body drum=invalid, target=invalid;
    std::size_t index=0;
    bool scriptHit=false;
    bool running=false, engaged=false;
    double speed=0;
    float torn=0;
    Load hit{};
    float additional=0;
    bool powered() const { return running && engaged && std::abs(speed)>90; }
};

// A rotating cutter shears fibres even on a horizontal hit. Model this
// for the wood damage calculation alone. 48 kNm / 450 mm tip radius,
// limited by the measured speed and by the actual contact. No chassis force.
inline float cuttingImpulse(const Observation& o) {
    if ((o.stage!=Stage::log && o.stage!=Stage::felled) || !o.powered() ||
        !std::isfinite(o.speed) || std::abs(o.speed)>720 || o.target==invalid ||
        o.drum==invalid || o.hit.source!=o.drum || o.hit.target!=o.target ||
        !(o.hit.impulse>0 && std::isfinite(o.hit.impulse))) return 0;
    const double duty=std::min(1.,std::abs(o.speed)/330.);
    const double chip=std::min(48000./.45*duty/60.,double(o.hit.impulse)+o.additional);
    return float(chip);
}

// Script contacts keep the impulse vector at +0x50. The game divides
// it by the time step to report force to Luau. A contact need not have
// a corresponding bearing row in the wood collector.
struct Contact {
    Body source, target;
    std::byte unused[24];
    Point at;
    std::byte pad[8];
    Axis normal;
    float w;
    Axis impulse;
    std::byte tail[68];
};
static_assert(sizeof(Contact)==160 && offsetof(Contact,impulse)==0x50);

// D2C66119 consumes the owner's supplemental loads in the normal wood
// pass, then clears the list. Units here are N, not impulse or pressure.
struct alignas(32) WoodLoad {
    Body target;
    std::byte pad[28];
    Point at;
    double w;
    float force;
};
static_assert(sizeof(WoodLoad)==0x60 && offsetof(WoodLoad,force)==0x40);
using WoodQueue=std::vector<WoodLoad>;
static_assert(sizeof(WoodQueue)==3*sizeof(Address));

struct Rows {
    Address first=0;
    std::size_t count=0;
};
struct TrackLoads {
    float normal[2]{}, pull[2]{};
};

template<class Read> class View {
    Read read;

    template<class T> bool get(Address object, std::size_t off, T& value) const {
        return object && off<=UINTPTR_MAX-object && read(object+off,&value,sizeof value);
    }

    bool vector_at(Address base, std::size_t off, std::size_t stride,
                   std::size_t limit, Rows& result) const {
        Address pair[2];
        if (!get(base,off,pair) || pair[1]<pair[0] || (!pair[0] && pair[1])) return false;
        const auto size=pair[1]-pair[0];
        if (size%stride || size/stride>limit) return false;
        result={pair[0],size/stride};
        return true;
    }

    // 24-byte Apple libc++ strings. The delivered name is long, part names short.
    bool matches(Address base, std::size_t off, std::string_view wanted, bool& same) const {
        unsigned char name[24];
        if (!get(base,off,name)) return false;
        if (!(name[23]&0x80)) {
            same=name[23]==wanted.size() && !std::memcmp(name,wanted.data(),wanted.size());
            return name[23]<=22;
        }
        Address data,length;
        std::memcpy(&data,name,8);
        std::memcpy(&length,name+8,8);
        same=false;
        if (length!=wanted.size()) return true;
        char text[32];
        if (!data || length>sizeof text || !read(data,text,length)) return false;
        same=!std::memcmp(text,wanted.data(),length);
        return true;
    }

    bool lookup(Rows rows, std::size_t stride, std::string_view name, std::size_t& slot) const {
        bool found=false;
        for (std::size_t i=0; i<rows.count; ++i) {
            bool same=false;
            if (!matches(rows.first,i*stride,name,same)) return false;
            if (same) {
                if (found) return false;
                found=true;
                slot=i;
            }
        }
        return found;
    }

    bool drive(Address m, Observation& o) const {
        Address def,values;
        Rows bodies,ids,joints,rates,controls;
        std::size_t body=0,joint=0,control=0;
        if (!get(m,0x12e8,def) ||
            !vector_at(def,0x18,0x180,64,bodies) || !vector_at(m,0x12f8,0xe0,64,ids) ||
            bodies.count!=ids.count || !lookup(bodies,0x180,"drum",body) ||
            !get(ids.first,body*0xe0,o.drum) || o.drum==invalid ||
            !vector_at(def,0x30,0xd0,64,joints) || !vector_at(m,0x1ce0,8,64,rates) ||
            joints.count!=rates.count || !lookup(joints,0xd0,"shaft.flex",joint) ||
            !get(rates.first,joint*8,o.speed) || !std::isfinite(o.speed) ||
            !vector_at(def,0x7c0,0xa0,64,controls) || !lookup(controls,0xa0,"mulch",control))
            return false;
        std::uint8_t engine,angular;
        std::int32_t channel;
        float toggle;
        if (!get(joints.first,joint*0xd0+0x18,angular) || angular!=0 ||
            !get(m,0xca4,engine) || !get(controls.first,control*0xa0+0x98,channel) ||
            channel<0 || channel>=32 || !get(m,0x13a8,values) ||
            !get(values,4*channel,toggle) || !std::isfinite(toggle)) return false;
        o.running=engine==2;
        o.engaged=toggle>.5f;
        return true;
    }

public:
    explicit View(Read copy):read(copy) {}

    bool tractor(Address machine) const {
        bool match=false;
        return matches(machine,8,"delivered_sc_c600",match) && match;
    }

    bool soleDriver(Address site,Address machine) const {
        Rows roster,owners;
        int me,slot,owner;
        Address car;
        if (!vector_at(site,0x14140,8,512,roster) || !vector_at(site,0x14598,4,512,owners) ||
            !get(site,0x14594,me) || me<0 || !get(site,0x144e4,slot) || slot<0 ||
            roster.count!=owners.count || size_t(slot)>=roster.count ||
            !get(roster.first,8*slot,car) || car!=machine) return false;
        for (size_t i=0;i<owners.count;++i) {
            if (!get(owners.first,i*4,owner) || ((i==size_t(slot) || owner>=0) && owner!=me))
                return false;
        }
        return true;
    }

    // Only the Apple adapter calls this on the live, matching libc++ ABI.
    // The game owns the queue and its allocation. Never replace another
    // load or retain the queue, a wood index or a pointer across callbacks.
    float feed(Address site,Address car,const Observation& o) const {
        const float force=60.f*cuttingImpulse(o);
        if (!o.scriptHit || !force || !soleDriver(site,car)) return 0;
        Address span[3];
        uint32_t tick;
        if (!get(car,0xec8,span) || span[0]!=span[1] || span[2]<span[0] ||
            (span[0]==0)!=(span[2]==0) || span[0]%alignof(WoodLoad) ||
            (span[2]-span[0])%sizeof(WoodLoad) || span[2]-span[0]>4096*sizeof(WoodLoad) ||
            !get(site,0x15bd4,tick) || tick!=o.tick) return 0;
        WoodLoad cut{};
        cut.target=o.target;
        cut.at=o.hit.at;
        cut.force=force;
        auto& queue=*reinterpret_cast<WoodQueue*>(car+0xec8);
        queue.push_back(cut);
        return force;
    }

    bool stickGroup(Address site,Address machine,int& group) const {
        uint8_t held,level;
        Rows marks;
        return get(machine,0x5b4,held) && held==1 && get(machine,0x5bc,level) && !level &&
            get(machine,0x5c0,group) && group>=0 && group<8 &&
            vector_at(site,0x14d0+32*group,24,1024,marks) && marks.count>0;
    }

    // These two manifests put travel first. The select is stored separately.
    bool hasRanges(Address machine) const {
        Address def;
        Rows controls;
        bool travel=false,speed=false;
        std::uint8_t select, running;
        return get(machine,0x12e8,def) && get(machine,0xca4,running) && running==2 &&
            vector_at(def,0x7c0,0xa0,32,controls) && controls.count &&
            matches(controls.first,0,"travel",travel) && travel &&
            get(def,0x8a8,select) && select==1 &&
            matches(def,0x888,"speed",speed) && speed;
    }

    // Only soften a G14 steering key when the three seat axes are
    // still in manifest order. The range selector lives separately.
    bool graderSeat(Address machine) const {
        Address def;
        Rows controls;
        bool grader=false,steer=false,brake=false;
        return matches(machine,8,"delivered_sc_line14",grader) && grader &&
            get(machine,0x12e8,def) && vector_at(def,0x7c0,0xa0,32,controls) &&
            controls.count>=3 && matches(controls.first,0xa0,"steering",steer) && steer &&
            matches(controls.first,0x140,"brake",brake) && brake;
    }

    // D9 seat axes in manifest order. Reject a reordered seat, another
    // filter or unsupported dead zones before allowing differential trim.
    bool trackMixer(Address machine, float& lock, float& dead) const {
        Address def;
        Rows controls,filters;
        bool travel=false,steer=false,brake=false,mixer=false;
        int32_t throttleChannel,steerChannel,t,s;
        return hasRanges(machine) && get(machine,0x12e8,def) &&
            vector_at(def,0x7c0,0xa0,32,controls) && controls.count>=3 &&
            matches(controls.first,0,"travel",travel) && travel &&
            matches(controls.first,0xa0,"steering",steer) && steer &&
            matches(controls.first,0x140,"brake",brake) && brake &&
            vector_at(def,0x8b0,0x30,1,filters) && filters.count==1 &&
            matches(filters.first,0,"mixer",mixer) && mixer &&
            get(controls.first,0x98,throttleChannel) && get(controls.first,0x138,steerChannel) &&
            get(filters.first,0x18,t) && get(filters.first,0x20,s) &&
            t>=0 && s>=0 && t!=s && t==throttleChannel && s==steerChannel &&
            get(machine,0x13c0,lock) && lock>=0 && lock<=.4f &&
            get(machine,0x13c4,dead) && dead>=0 && dead<=.35f;
    }

    // Last completed solve. +0x54 is signed longitudinal impulse / dt,
    // +0x64 is the normal load used to average the ground speed per belt.
    bool trackLoads(Address machine,TrackLoads& loads) const {
        Rows tracks;
        if (!vector_at(machine,0xf30,0x78,2,tracks) || tracks.count!=2) return false;
        for (size_t i=0;i<2;++i) {
            if (!get(tracks.first,i*0x78+0x54,loads.pull[i]) ||
                !get(tracks.first,i*0x78+0x64,loads.normal[i]) ||
                !(loads.normal[i]>=0 && loads.normal[i]<1e7f && std::abs(loads.pull[i])<1e7f))
                return false;
        }
        return true;
    }

    bool mulcherSeat(Address machine) const {
        Address def;
        Rows keys;
        float lock,dead;
        bool match=false;
        return trackMixer(machine,lock,dead) && get(machine,0x12e8,def) &&
            vector_at(def,0x7c0,0xa0,32,keys) && keys.count==7 &&
            matches(keys.first,3*0xa0,"mulch",match) && match &&
            matches(keys.first,4*0xa0,"lift",match) && match;
    }

    // The boom frame shares the drum centre but does not spin with it.
    bool headPose(Address machine, Point& centre, Axis& left, Axis& forward, Axis& travel) const {
        Address def;
        Rows bodies,poses;
        std::size_t head=0,chassis=0;
        return get(machine,0x12e8,def) && vector_at(def,0x18,0x180,64,bodies) &&
            vector_at(machine,0x12f8,0xe0,64,poses) && bodies.count==poses.count &&
            lookup(bodies,0x180,"head",head) && lookup(bodies,0x180,"carrier",chassis) &&
            get(poses.first,head*0xe0+0xc0,centre) && get(poses.first,head*0xe0+0x80,left) &&
            get(poses.first,head*0xe0+0xa0,forward) && get(poses.first,chassis*0xe0+0xa0,travel);
    }

    // The physics origin is at the authored cut face on these vehicles.
    // The script frame at +0x60 instead subtracts the rotated body offset.
    bool edge(Address machine, prairie::Edge& result) const {
        bool ps=false,g14=false,d9=false,t320=false,pb=false;
        if (!matches(machine,8,"delivered_sc_ps14",ps) ||
            !matches(machine,8,"delivered_sc_line14",g14) ||
            !matches(machine,8,"delivered_sc_d9",d9) ||
            !matches(machine,8,"delivered_sc_pb600",pb) ||
            !matches(machine,8,"delivered_sc_t320",t320) || !(ps || g14 || d9 || t320 || pb)) return false;
        Address def;
        Rows bodies,poses;
        std::size_t blade=0, chassis=0;
        if (!get(machine,0x12e8,def) || !vector_at(def,0x18,0x180,64,bodies) ||
            !vector_at(machine,0x12f8,0xe0,64,poses) || bodies.count!=poses.count ||
            !lookup(bodies,0x180,ps?"bowl":(d9 || pb)?"blade":t320?"bar":"board",blade) ||
            !lookup(bodies,0x180,(ps || d9)?"tractor":(t320 || pb)?"carrier":"spine",chassis)) return false;
        prairie::Edge e{};
        e.scraper=ps;
        e.dozer=d9;
        e.trencher=t320;
        e.groomer=pb;
        // Stay inside the 1 m trench instead of measuring its shoulders.
        e.half=ps?1.5:d9?2.188:t320?.25:pb?1.596:2.135;
        if (t320 && (!get(poses.first,chassis*0xe0+0xc0,e.carrier) ||
                     !get(poses.first,chassis*0xe0+0x80,e.side))) return false;
        if (!get(poses.first,blade*0xe0+0xc0,e.centre) ||
            !get(poses.first,blade*0xe0+0x80,e.left) ||
            !get(poses.first,chassis*0xe0+0xa0,e.forward)) return false;
        result=e;
        return true;
    }

    Observation observe(Address world, Address controlled) const {
        Observation o;
        bool match=false;
        if (controlled && !matches(controlled,8,"delivered_sc_breaker800",match)) return o;
        if (!world || !controlled || !match) {
            o.stage=Stage::idle;
            return o;
        }
        if (!get(world,0x15bd4,o.tick) || !drive(controlled,o)) return o;
        Rows loads,wood,contacts;
        if (!vector_at(world,0x5668,sizeof(Load),65536,loads) ||
            !vector_at(world,0x5710,sizeof(Contact),65536,contacts) ||
            !vector_at(world,0xfac0,0x2e0,500000,wood)) return o;

        // Collect just the drum's targets before scanning the tree list.
        // Several teeth can bite one log. Keep the strongest point for
        // cutting, and at most one impulse per distinct patch. Never add
        // a bearing-table row to the same solve's script contacts.
        Load hits[16]{};
        struct Patch { Point at; float impulse; };
        Patch patches[16][8]{};
        unsigned used[16]{};
        bool script[16]{};
        std::size_t count=0;
        for (std::size_t i=0; i<loads.count+contacts.count; ++i) {
            Load r{};
            const bool scripted=i>=loads.count;
            if (scripted) {
                Contact c;
                if (!get(contacts.first,(i-loads.count)*sizeof c,c)) return o;
                if (c.source!=o.drum) continue;
                r.source=c.source;
                r.target=c.target;
                r.at=c.at;
                r.normal_y=c.normal.y;
                r.impulse=std::hypot(c.impulse.x,c.impulse.y,c.impulse.z);
            } else if (!get(loads.first,i*sizeof r,r)) return o;
            if (r.source!=o.drum || r.target==invalid || r.target==o.drum) continue;
            if (!finite(r.at) || !std::isfinite(r.normal_y) || std::abs(r.normal_y)>1.001f ||
                !std::isfinite(r.impulse)) return o;
            if (r.impulse<=0) continue;
            std::size_t k=0;
            while (k<count && hits[k].target!=r.target) ++k;
            if (k==count) {
                if (count==16) return o;
                script[count]=scripted;
                hits[count++]=r;
            } else if (scripted ? (!script[k] || r.impulse>hits[k].impulse) :
                       (bearing(r)>bearing(hits[k]) ||
                       (bearing(r)==bearing(hits[k]) && r.impulse>hits[k].impulse))) {
                script[k]=scripted;
                hits[k]=r;
            }
            if (scripted) {
                unsigned j=0;
                for (;j<used[k];++j) {
                    const auto p=patches[k][j].at;
                    if (std::hypot(p.x-r.at.x,p.y-r.at.y,p.z-r.at.z)<.12) break;
                }
                if (j<8) {
                    if (j==used[k]) ++used[k];
                    if (r.impulse>patches[k][j].impulse) patches[k][j]={r.at,r.impulse};
                }
            }
        }
        Stage result=Stage::clear;
        for (std::size_t j=0; count && j<wood.count; ++j) {
            Body id;
            if (!get(wood.first,j*0x2e0+0x2c4,id)) return o;
            for (std::size_t k=0; k<count; ++k) {
                if (id!=hits[k].target) continue;
                if (result!=Stage::clear) {
                    o.target=invalid;
                    o.stage=Stage::ambiguous;
                    return o;
                }
                std::uint8_t flags[2];
                if (!get(wood.first,j*0x2e0+0xe0,flags) || flags[0]>1 || flags[1]>1 ||
                    (flags[0] && flags[1])) return o;
                result=flags[0] ? Stage::standing : flags[1] ? Stage::log : Stage::felled;
                if (result==Stage::standing &&
                    (!get(wood.first,j*0x2e0+0xf4,o.torn) || !std::isfinite(o.torn) ||
                     o.torn<0 || o.torn>1)) return Observation{};
                o.index=j;
                o.target=id;
                o.hit=hits[k];
                o.scriptHit=script[k];
                for (unsigned i=0;i<used[k];++i) {
                    const auto p=patches[k][i].at;
                    const auto q=o.hit.at;
                    // Only combine teeth in the same 1.5 m cutting interval.
                    const double d=std::hypot(p.x-q.x,p.y-q.y,p.z-q.z);
                    if (d>=.12 && d<.75) o.additional+=patches[k][i].impulse;
                }
            }
        }
        std::uint32_t end;
        if (!get(world,0x15bd4,end) || end!=o.tick) return Observation{};
        o.stage=result;
        return o;
    }
};
} // namespace m800::site
