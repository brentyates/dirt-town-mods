// Apple Silicon fleet plugin.
#include "m800_site.hpp"
#include "m800_ground.hpp"
#include "blade_grade.hpp"
#include "mac_build.hpp"
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <atomic>

using namespace m800::site;

extern "C" {
void ml_log(const char*, ...) __attribute__((format(printf,1,2)));
void ml_on_site_step(void (*)(uintptr_t));
uintptr_t ml_controlled(uintptr_t);
uintptr_t* ml_machines(uintptr_t,size_t*);
float ml_ground(uintptr_t,float,float);
uintptr_t ml_slide();
int ml_hook(uintptr_t,const uint8_t*,void*,void**);
}

#include "fifth_wheel.hpp"
namespace hitch=prairie::hitch;

namespace {
using prairie::supported;
using prairie::findGame;

// Copy only from this process. Bound work on large maps and reuse a page
// within one table scan. Always fetch the tick directly, outside the cache.
struct Reader {
    unsigned char page[16384];
    Address cached=0;
    unsigned budget=1024;
    bool copy(Address from,void* out,size_t n) {
        if (!budget || !from || from>UINTPTR_MAX-n) return false;
        --budget;
        mach_vm_size_t actual=0;
        return mach_vm_read_overwrite(mach_task_self(),from,n,
            reinterpret_cast<Address>(out),&actual)==KERN_SUCCESS && actual==n;
    }
    bool operator()(Address from,void* out,size_t n) {
        const Address base=from & ~(sizeof page-1);
        if (!base || n>sizeof page-(from-base))
            return copy(from,out,n);
        if (base!=cached) {
            cached=0;
            if (!copy(base,page,sizeof page)) return copy(from,out,n);
            cached=base;
        }
        std::memcpy(out,page+(from-base),n);
        return true;
    }
};

std::atomic<bool> enabled{true}, reset{true};
// SDK callbacks for this build's named lever reader and seat input mixer.
// The original callbacks own all game state. Only pass a local copy of
// the driver's input when reducing a pedal or a single D9 belt request.
using Lever=bool (*)(Address,const char*,size_t,double*,uint8_t*);
using Mix=void (*)(Address,const void*);
Lever originalLever=nullptr;
Mix originalMix=nullptr;
// Same read-only group query as the game's hold update. Pass null for
// both derivatives so each call only measures one elevation.
using SurveyHeight=bool (*)(Address,int,float,float,float*,float*,float*);
SurveyHeight surveyHeight=nullptr;
thread_local Address lastSystem=0;
uint32_t updatePhysics(Address system,float dt,int steps,Address allocator,Address jobs) {
    lastSystem=system;
    if (!enabled || reset || !(dt>0 && dt<=.12f)) {
        if (!enabled || reset) hitch::maintain(0,true);
        return hitch::physics.update(system,dt,steps,allocator,jobs);
    }
    return hitch::solve(system,dt,steps,allocator,jobs);
}
bool installFifth(Address base) {
    constexpr uint8_t update[]={0xe9,0x23,0xb9,0x6d,0xfc,0x6f,1,0xa9,0xfa,0x67,2,0xa9,0xf8,0x5f,3,0xa9};
    constexpr uint8_t create[]={0xf6,0x57,0xbd,0xa9,0xf4,0x4f,1,0xa9,0xfd,0x7b,2,0xa9,0xfd,0x83,0,0x91};
    constexpr uint8_t add[]={0xfc,0x6f,0xba,0xa9,0xfa,0x67,1,0xa9,0xf8,0x5f,2,0xa9,0xf6,0x57,3,0xa9};
    constexpr uint8_t remove[]={0xfa,0x67,0xbb,0xa9,0xf8,0x5f,1,0xa9,0xf6,0x57,2,0xa9,0xf4,0x4f,3,0xa9};
    auto match=[base](Address offset,const uint8_t* expected) {
        uint8_t bytes[16];
        return Reader{}.copy(base+offset,bytes,16) && !std::memcmp(bytes,expected,16);
    };
    void* original=nullptr;
    if (!match(0xf92350,create) || !match(0xf6bb14,add) || !match(0xf6be44,remove) ||
        ml_hook(base+0xfa7d18,update,reinterpret_cast<void*>(updatePhysics),&original)) return false;
    hitch::physics={reinterpret_cast<hitch::Update>(original),
                    reinterpret_cast<hitch::Create>(base+0xf92350),
                    reinterpret_cast<hitch::Manage>(base+0xf6bb14),
                    reinterpret_cast<hitch::Manage>(base+0xf6be44)};
    return true;
}
struct RoadFrame {
    Address site=0,machine=0;
    uint32_t tick=0;
    prairie::hitch::Guide receiver{};
    hitch::Candidate candidate{};
    bool localDriver=false,secure=false,nextSecure=false;
    bool tractor=false,approach=false,hold=false,nextApproach=false,nextHold=false,nextSlow=false,slow=false;
    prairie::Profile profile{};
    prairie::Surface surface{};
    prairie::BladeGrade design{};
    double gradeLift=0,gradeCross=0;
    bool requested=false,ready=false,eligible=false;
    double lift=0,cross=0;
    double lip=0;
    bool trencher=false;
    bool sampled=false, ranges=false, mixed=false;
    float raw=0, cap=1;
    bool grader=false;
    float steerStep=0, previousTurn=0, turn=0;
    bool tracks=false;
    float steer=0, brake=0, lock=0, dead=0, previousPedal=0;
    int pending=0, applied=0; // left positive, right negative, 5% steps
    TrackLoads loads{};
    bool measured=false;
    bool mulcher=false;
    m800::GroundGap head{};
    double bank=0;
    unsigned feeding=0;
};
thread_local RoadFrame road;

// The selected group and the live offset may change between the early
// site callback and the vehicle step. Never return the previous group's line.
bool currentGrade(Address machine,float& offset) {
    if (road.design.group<0) return false;
    const auto* p=reinterpret_cast<const unsigned char*>(machine);
    int group;
    std::memcpy(&group,p+0x5f0,sizeof group);
    std::memcpy(&offset,p+0x600,sizeof offset);
    return p[0x5e4]==1 && !p[0x5ec] && group==road.design.group && std::isfinite(offset);
}

// The game's track mixer uses input magnitude for the outside track and
// a linear ramp over the live steering angle for the inside track. Invert
// that ramp on straight input only. Never raise either belt's requested
// magnitude, reverse a track, or interfere with an operator turn.
bool straight(const RoadFrame& r) {
    return r.tracks && r.steer==0 && r.brake==0 &&
        std::abs(r.raw)>=.6f && std::abs(r.raw)<=1;
}

void trimTracks(unsigned char* local) {
    std::memcpy(&road.steer,local+0x54,4);
    std::memcpy(&road.brake,local+0x58,4);
    const int steps=road.pending;
    road.pending=0;
    if (!steps || !straight(road) || road.previousPedal*road.raw<=0) return;
    const float reduction=.05f*std::abs(steps);
    if (reduction>.55f || 1-reduction<=road.lock) return;
    const float angle=(road.dead+(1-2*road.dead)*reduction*.5f)*1.570796327f;
    const float throttle=road.raw*std::cos(angle);
    const float steer=(steps>0 ? -road.raw : road.raw)*std::sin(angle);
    std::memcpy(local+0x50,&throttle,4);
    std::memcpy(local+0x54,&steer,4);
    road.applied=steps;
}

void mix(Address machine,const void* input) {
    if (!enabled || reset || !machine || machine!=road.machine || (!road.ranges && !road.tracks && !road.feeding && !road.tractor) ||
        !input || road.mixed) {
        originalMix(machine,input);
        return;
    }
    road.mixed=true;
    constexpr size_t pedal=0x50;
    alignas(16) unsigned char local[0xe4];
    std::memcpy(local,input,sizeof local);
    std::memcpy(&road.raw,local+pedal,sizeof(float));
    if (road.tractor) {
        // Only the next input after an explicit script request. Never add
        // throttle, steer, hold forward outside the lift or release the brake.
        const bool creep=road.approach && road.receiver.cue!=prairie::hitch::Cue::hidden &&
                         road.receiver.along<2 && std::abs(road.receiver.side)<1.2;
        const bool stop=road.hold || (road.approach && road.receiver.pickup) ||
                        (creep && road.slow);
        if (road.secure || (road.raw<=0 && road.raw>=-1 && (stop || (creep && road.raw<-.22f)))) {
            const float reverse=(road.secure || stop) ? 0.f : -.22f, brake=1.f;
            std::memcpy(local+pedal,&reverse,4);
            if (stop || road.secure) std::memcpy(local+0x58,&brake,4);
            originalMix(machine,local);
        } else originalMix(machine,input);
    } else if (road.feeding) {
        // Slow straight travel briefly while chewing loose wood. Never
        // start motion or change a turn, brake, manual lift or reverse.
        float steer,brake,lift;
        std::memcpy(&steer,local+0x54,4);
        std::memcpy(&brake,local+0x58,4);
        std::memcpy(&lift,local+0x60,4);
        const float cap=.28f;
        if (road.raw>cap && road.raw<=1 && std::abs(steer)<.1f && brake==0 && lift==0) {
            std::memcpy(local+pedal,&cap,4);
            static thread_local uint32_t reported=0;
            if (!reported || road.tick-reported>=60) {
                ml_log("M800 feed tick=%u travel=%.2f capped=%.2f",road.tick,road.raw,cap);
                reported=road.tick;
            }
        }
        originalMix(machine,local);
    } else if (road.tracks) {
        trimTracks(local);
        originalMix(machine,road.applied ? local : input);
    } else {
        bool changed=road.raw>road.cap && road.raw<=1;
        if (changed) std::memcpy(local+pedal,&road.cap,sizeof(float));
        if (road.grader && road.steerStep>0 && road.raw>0 && road.raw<=1) {
            float steer,brake;
            std::memcpy(&steer,local+0x54,4);
            std::memcpy(&brake,local+0x58,4);
            // Rebuild from the current key every frame. Never synthesize
            // steering in neutral, carry an old sign or delay release.
            if (std::abs(steer)==1 && brake==0) {
                const float prior=road.previousTurn*steer;
                road.turn=steer*std::min(1.f,std::max(.28f,prior)+road.steerStep);
                std::memcpy(local+0x54,&road.turn,4);
                changed=true;
            }
        }
        originalMix(machine,changed ? local : input);
    }
    road.cap=1;
}

bool lever(Address context,const char* key,size_t n,double* out,uint8_t* toggle) {
    if (!enabled || reset || !road.machine || !context || !key || !out || !toggle ||
        n!=7 || std::memcmp(key,"pf_",3))
        return originalLever(context,key,n,out,toggle);
    Address caller;
    std::memcpy(&caller,reinterpret_cast<const void*>(context+8),sizeof caller);
    if (caller!=road.machine) return originalLever(context,key,n,out,toggle);
    const std::string_view name(key,n);
    double value=0;
    float offset=0;
    if (road.tractor) {
        const auto& guide=road.receiver;
        if (name=="pf_hreg") {
            // 30 empty, 31 approaching, 32 in range, 33 inserted. Only pf_link confirms a lock.
            value=guide.seated ? 33 : guide.pickup ? 32 :
                  guide.cue==prairie::hitch::Cue::hidden ? 30 : 31;
        } else if (name=="pf_link") {
            auto* p=hitch::findPin(caller);
            value=p ? (p->ready() ? int(p->socket.circuit) : 3) :
                  (hitch::physics.update && road.localDriver ? 0 : -1);
        } else if (name=="pf_lock") {
            if (road.localDriver && guide.seated && lastSystem) {
                const auto world=hitch::read<Address>(context+0x10);
                Address engine=0,system=0;
                Reader r;
                if (world && r.copy(world+0x28,&engine,8) && engine &&
                    r.copy(engine+0x38,&system,8) && system==lastSystem)
                    value=hitch::capture(road.site,system,caller,road.candidate,road.tick);
            }
        } else if (name=="pf_free") {
            if (auto* p=hitch::findPin(caller)) p->clear("driver");
        } else if (name=="pf_park") road.nextSecure=true;
        else if (name=="pf_harm") road.nextApproach=true;
        else if (name=="pf_slow") road.nextSlow=true;
        else if (name=="pf_halt") road.nextHold=true;
        else if (name=="pf_hraw") value=road.raw;
        else return originalLever(context,key,n,out,toggle);
    } else if (name=="pf_live") value=road.sampled?23:0;
    else if (name=="pf_m800") value=road.mulcher?13:0;
    else if (name=="pf_mtip" && road.mulcher) value=road.head.teeth;
    else if (name=="pf_mski" && road.mulcher) value=road.head.shoes;
    else if (name=="pf_mfwd" && road.mulcher) value=road.head.ahead;
    else if (name=="pf_mrol" && road.mulcher) value=road.bank;
    else if (name=="pf_mped" && road.mulcher && road.feeding && road.mixed) value=road.raw;
    else if (name=="pf_gdon") value=currentGrade(caller,offset)?31:0;
    else if (name=="pf_gdel" && currentGrade(caller,offset)) value=road.gradeLift+offset;
    else if (name=="pf_gdbk" && currentGrade(caller,offset)) value=road.gradeCross;
    else if (name=="pf_smon" && road.eligible) {
        road.requested=true;
        value=road.ready ? 30 : 29;
    } else if (name=="pf_smel" && road.ready) value=road.lift;
    else if (name=="pf_smbk" && road.ready) value=road.cross;
    else if (name=="pf_tlip" && road.trencher && road.sampled) value=road.lip;
    else if (name=="pf_seat") value=(road.ranges && road.mixed)?23:0;
    else if (name=="pf_d9on") value=(road.tracks && road.mixed)?4:0;
    else if (name=="pf_d9th" && road.tracks && road.mixed) value=road.raw;
    else if (name=="pf_d9st" && road.tracks && road.mixed) value=road.steer;
    else if (name=="pf_d9tc" && road.tracks && road.mixed) value=road.applied*5;
    else if (road.measured && (name=="pf_d9nl" || name=="pf_d9nr"))
        value=road.loads.normal[key[6]=='r']/1000.f;
    else if (road.measured && (name=="pf_d9fl" || name=="pf_d9fr"))
        value=road.loads.pull[key[6]=='r']/1000.f;
    else if ((name.substr(0,5)=="pf_dl" || name.substr(0,5)=="pf_dr") &&
             road.mixed && straight(road) && !road.pending &&
             key[5]>='0' && key[5]<='1' && key[6]>='0' && key[6]<='9') {
        const int steps=(key[5]-'0')*10+key[6]-'0';
        if (steps<1 || steps>11) return false;
        road.pending=key[4]=='l'?steps:-steps;
        value=steps;
    } else if (name.substr(0,5)=="pf_sw" && road.grader && road.mixed &&
               key[5]>='0' && key[5]<='5' && key[6]>='0' && key[6]<='9') {
        const int level=(key[5]-'0')*10+key[6]-'0';
        if (level<1 || level>50) return false;
        road.steerStep=level*.01f;
        value=level;
    } else if (name=="pf_foot" && road.ranges && road.mixed) value=road.raw;
    else if (name.substr(0,6)=="pf_map" && key[6]>='1' && key[6]<='9' && road.sampled) {
        const int i=key[6]-'1';
        value=i<3 ? road.profile.clearance[i] :
              i<6 ? road.profile.ahead[i-3] : road.profile.behind[i-6];
    } else if (name.substr(0,5)=="pf_go" && road.ranges && road.mixed &&
               key[5]>='0' && key[5]<='2' && key[6]>='0' && key[6]<='9') {
        const int level=(key[5]-'0')*10+key[6]-'0';
        if (level>20) return false;
        road.cap=level*.05f;
        value=level;
    } else return originalLever(context,key,n,out,toggle);
    *out=value;
    *toggle=0;
    return true;
}

void step(Address site) {
    const RoadFrame prior=road;
    road={};
    if (!enabled || !site) return;
    static thread_local Observation last;
    const bool changed=reset.exchange(false);
    if (changed) last={};
    hitch::maintain(site,changed);
    Reader reader;
    const Address machine=ml_controlled(site);
    const Address tick=site+0x162fc;
    View view([&](Address from,void* out,size_t n) {
        return from==tick ? reader.copy(from,out,n) : reader(from,out,n);
    });
    uint32_t hitchTick;
    if (machine && view.tractor(machine) && reader.copy(tick,&hitchTick,sizeof hitchTick)) {
        last={};
        last.stage=Stage::idle;
        road.machine=machine;
        road.site=site;
        road.tractor=true;
        road.tick=hitchTick;
        road.localDriver=view.soleDriver(site,machine);
        if (!hitch::findPin(machine)) road.receiver=hitch::closest(site,machine,&road.candidate);
        if (!changed && prior.tractor && prior.site==site && prior.machine==machine &&
            hitchTick-prior.tick==1) {
            road.secure=prior.nextSecure;
            road.slow=prior.nextSlow;
            road.hold=prior.nextHold;
            road.approach=prior.nextApproach;
        }
        return;
    }
    const auto o=view.observe(site,machine);
    static thread_local uint32_t priorTick=0;
    static thread_local m800::Body priorDrum=m800::invalid;
    static thread_local Address priorSite=0,priorMachine=0;
    const bool continuous=!changed && o.tick-priorTick==1 && o.drum==priorDrum &&
                          site==priorSite && machine==priorMachine;
    priorSite=site;
    priorMachine=machine;
    priorTick=o.tick;
    priorDrum=o.drum;
    if (continuous && o.scriptHit) {
        if (const auto force=view.feed(site,machine,o)) {
            static thread_local uint32_t reported=0;
            if (!reported || o.tick-reported>=30 || last.target!=o.target) {
                ml_log("M800 wood tick=%u body=%08x tooth_Ns=%.2f cutting_N=%.2f other_Ns=%.2f",
                       o.tick,o.target,o.hit.impulse,force,o.additional);
                reported=o.tick;
            }
        }
    }
    if (o.stage==Stage::idle) {
        last=o;
        static thread_local std::uint32_t previous=0;
        std::uint32_t now,end;
        prairie::Edge edge{};
        if (!machine || !view.edge(machine,edge) || !reader.copy(tick,&now,sizeof now)) return;
        prairie::Profile data{};
        const bool same=!changed && prior.machine==machine && prior.site==site && now-prior.tick==1;
        const bool requested=same && prior.requested && !edge.trencher;
        const auto ground=[site](double x,double z){ return ml_ground(site,x,z); };
        const bool sampled=(!edge.groomer || requested) && prairie::profile(edge,ground,data);
        prairie::Surface surface=prior.ready ? prior.surface : prairie::Surface{};
        double lift=0,cross=0;
        prairie::TerrainBounds bounds{};
        float cell=0;
        const bool ready=requested && sampled &&
            reader.copy(site+0x2a10,&bounds,sizeof bounds) && reader.copy(site+0x37a4,&cell,sizeof cell) &&
            bounds.covers(edge,cell) && prairie::smooth(edge,data,ground,surface,lift,cross);
        prairie::BladeGrade design{};
        int group;
        if (surveyHeight && !edge.trencher && view.stickGroup(site,machine,group)) {
            auto target=[&](float x,float z,float* h) {
                return surveyHeight(site,group,x,z,h,nullptr,nullptr);
            };
            prairie::survey(edge,group,target,same ? prior.design : prairie::BladeGrade{},design);
        }
        if (!reader.copy(tick,&end,sizeof end) || now!=end) return;
        road.machine=machine;
        road.site=site;
        road.tick=now;
        road.sampled=sampled;
        road.profile=data;
        road.eligible=!edge.trencher;
        if (design.group>=0) {
            road.design=design;
            road.gradeLift=design.centre()-edge.centre.y;
            road.gradeCross=2*edge.half*edge.left.y-design.rise();
            if (!same || prior.design.group!=design.group || now%60==0)
                ml_log("Grade9 tick=%u group=%d centre=%.3f rise=%.3f rough=%d",
                       now,design.group,design.centre(),design.rise(),design.rough);
        }
        road.ready=ready;
        if (ready) {
            road.surface=surface;
            road.lift=lift;
            road.cross=cross;
        }
        // D9 uses the native tracked selector, separate from wheeled ranges.
        road.trencher=edge.trencher;
        road.lip=edge.centre.y;
        road.ranges=!edge.dozer && !edge.trencher && !edge.groomer && originalMix && view.hasRanges(machine);
        road.grader=road.ranges && !edge.scraper && view.graderSeat(machine);
        road.tracks=edge.dozer && originalMix && view.trackMixer(machine,road.lock,road.dead);
        road.measured=road.tracks && view.trackLoads(machine,road.loads);
        if (same) {
            if (road.ranges && prior.ranges) road.cap=prior.cap;
            if (road.grader && prior.grader && prior.mixed) {
                road.steerStep=prior.steerStep;
                road.previousTurn=prior.turn;
            }
            if (road.tracks && prior.tracks && prior.mixed) {
                road.pending=prior.pending;
                road.previousPedal=prior.raw;
            }
        }
        if (!sampled || now-previous<30) return;
        previous=now;
        if (ready) ml_log("Smooth tick=%u lift=%.3f cross=%.3f grade=%.3f",now,lift,cross,surface.slope);
        if (edge.trencher) {
            // Compare the windrow behind the open left end of the pan with
            // undisturbed terrain ahead. A slope can mimic spoil buildup.
            const auto p=edge.carrier;
            const auto a=edge.side, f=edge.forward;
            const double x=p.x+3.25*a.x, z=p.z+3.25*a.z;
            if (m800::finite(p) && std::abs(a.x*a.x+a.y*a.y+a.z*a.z-1)<.005) {
                const auto behind=ml_ground(site,x-3.8*f.x,z-3.8*f.z);
                const auto ahead=ml_ground(site,x-.8*f.x,z-.8*f.z);
                ml_log("T320 tick=%u lip_xz=%.2f,%.2f bed_1m_back=%.3f left_behind=%.3f left_ahead=%.3f",
                       now,edge.centre.x,edge.centre.z,
                       road.lip-data.clearance[1]+data.behind[1],behind,ahead);
            }
            return;
        }
        ml_log("%s tick=%u clearance_LCR=%.3f,%.3f,%.3f ahead_delta=%.3f,%.3f,%.3f "
               "behind_delta=%.3f,%.3f,%.3f",
               edge.scraper?"PS14":edge.dozer?"D9":edge.groomer?"PB600":"G14",now,
               data.clearance[0],data.clearance[1],data.clearance[2],
               data.ahead[0],data.ahead[1],data.ahead[2],
               data.behind[0],data.behind[1],data.behind[2]);
        return;
    }
    if (o.stage==Stage::unavailable) {
        if (last.stage!=o.stage) ml_log("M800 observation unavailable");
        last=o;
        return;
    }
    if (o.running && o.engaged) {
        m800::Point p;
        m800::Axis side,fwd,travel;
        prairie::TerrainBounds bounds;
        float cell;
        uint32_t end;
        const auto ground=[site](double x,double z){ return ml_ground(site,x,z); };
        if (view.headPose(machine,p,side,fwd,travel) &&
            reader.copy(site+0x2a10,&bounds,sizeof bounds) && reader.copy(site+0x37a4,&cell,sizeof cell) &&
            m800::measureHead(p,side,fwd,travel,bounds,cell,ground,road.head) &&
            reader.copy(tick,&end,sizeof end) && o.tick==end) {
            road.machine=machine;
            road.mulcher=true;
            road.bank=side.y;
            road.site=site;
            road.tick=o.tick;
            const bool bite=continuous && o.stage==Stage::log && o.scriptHit && o.powered() &&
                            o.hit.impulse>=20;
            if ((bite || (continuous && prior.feeding>1 && o.stage==Stage::clear)) &&
                view.mulcherSeat(machine) && view.soleDriver(site,machine))
                road.feeding=bite ? 12 : prior.feeding-1;
        }
    }
    if (o.stage==last.stage && o.target==last.target && o.drum==last.drum &&
        o.running==last.running && o.engaged==last.engaged && o.powered()==last.powered() &&
        (m800::bearing(o.hit)>0)==(m800::bearing(last.hit)>0) &&
        std::abs(o.torn-last.torn)<.1f && o.tick-last.tick<120) return;
    last=o;
    last.index=0; // slot numbers have no meaning on the next callback
    const char* status="clear";
    switch (o.stage) {
        case Stage::standing: status="standing"; break;
        case Stage::felled: status="fallen-with-crown"; break;
        case Stage::log: status="log"; break;
        case Stage::ambiguous: status="ambiguous"; break;
        default: break;
    }
    ml_log("M800 tick=%u drum=%08x engine=%d mulch=%d deg/s=%.1f moving_under_power=%d "
           "stage=%s target=%08x torn=%.3f impulse=%.3f bearing=%.3f hit=(%.3f,%.3f,%.3f)",
           o.tick,o.drum,o.running,o.engaged,o.speed,o.powered(),status,o.target,o.torn,
           o.hit.impulse,m800::bearing(o.hit),o.hit.at.x,o.hit.at.y,o.hit.at.z);
}

void start(const mach_header* header) {
    if (!supported(header)) { ml_log("Prairie fleet disabled: no matching arm64 game UUID and slide"); return; }
    // ml_hook checks both entry signatures. No custom patching or disk edits.
    constexpr uint8_t named[16]={250,103,187,169,248,95,1,169,246,87,2,169,244,79,3,169};
    constexpr uint8_t seat[16]={239,59,183,109,237,51,1,109,235,43,2,109,233,35,3,109};
    void* previous=nullptr;
    if (ml_hook(ml_slide()+0x10017c008,named,reinterpret_cast<void*>(lever),&previous)==0) {
        originalLever=reinterpret_cast<Lever>(previous);
        constexpr uint8_t query[]={0x3f,0x1c,0,0x71,0x69,0,0,0x54,0,0,0x80,0x52,0xc0,3,0x5f,0xd6};
        const Address entry=ml_slide()+0x1008e3aa0;
        uint8_t signature[sizeof query];
        if (reinterpret_cast<Address>(header)==ml_slide()+0x100000000 &&
            Reader{}.copy(entry,signature,sizeof query) && !std::memcmp(query,signature,sizeof query))
            surveyHeight=reinterpret_cast<SurveyHeight>(entry);
        previous=nullptr;
        if (ml_hook(ml_slide()+0x10015c660,seat,reinterpret_cast<void*>(mix),&previous)==0)
            originalMix=reinterpret_cast<Mix>(previous);
    }
    if (originalLever && originalMix && reinterpret_cast<Address>(header)==ml_slide()+0x100000000)
        ml_log("C600 fifth wheel physics=%d",installFifth(reinterpret_cast<Address>(header)));
    constexpr uint8_t append[]={0xf6,0x57,0xbd,0xa9,0xf4,0x4f,0x1,0xa9,0xfd,0x7b,0x2,0xa9,0xfd,0x83,0x0,0x91};
    uint8_t actual[sizeof append];
    const Address addLoad=ml_slide()+0x1002cc788;
    if (reinterpret_cast<Address>(header)==ml_slide()+0x100000000 &&
        Reader{}.copy(addLoad,actual,sizeof actual) && !std::memcmp(append,actual,sizeof append))
        appendWood=reinterpret_cast<AppendWood>(addLoad);
    ml_log("M800 retail wood queue=%d",appendWood!=nullptr);
    ml_on_site_step(step);
    ml_log("Prairie fleet terrain=%d ranges=%d grade9=%d M800 observer active",
           originalLever!=nullptr,originalMix!=nullptr,surveyHeight!=nullptr);
}
} // namespace

extern "C" __attribute__((visibility("default"))) void ml_mod_start(const char*) {
    const auto* game=findGame(_dyld_image_count(),ml_slide(),_dyld_get_image_header,
                              _dyld_get_image_vmaddr_slide);
    if (game && game!=_dyld_get_image_header(0))
        ml_log("Prairie fleet found the game after a loader library");
    start(game);
}
extern "C" __attribute__((visibility("default"))) void ml_mod_switched(int on) {
    reset=true;
    enabled=on!=0;
}

// Queried by the optional guide on the same site thread.
extern "C" __attribute__((visibility("default"))) int prairie_pin_v4(Address site,Address truck) {
    auto* p=hitch::findPin(truck);
    return enabled && !reset && p && p->site==site ? (p->ready()?int(p->socket.circuit):3) : 0;
}
