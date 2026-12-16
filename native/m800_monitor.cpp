// Apple Silicon fleet plugin. M800 observation stays read-only.
#include "m800_site.hpp"
#include <mach-o/dyld.h>
#include <mach-o/loader.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <atomic>

using namespace m800::site;

extern "C" {
void ml_log(const char*, ...) __attribute__((format(printf,1,2)));
void ml_on_site_step(void (*)(uintptr_t));
uintptr_t ml_controlled(uintptr_t);
float ml_ground(uintptr_t,float,float);
uintptr_t ml_slide();
int ml_hook(uintptr_t,const uint8_t*,void*,void**);
}

namespace {
bool supported(const mach_header* header) {
    if (!header || header->magic!=MH_MAGIC_64 || header->cputype!=CPU_TYPE_ARM64 ||
        header->filetype!=MH_EXECUTE) return false;
    const auto* p=reinterpret_cast<const unsigned char*>(header)+sizeof(mach_header_64);
    auto left=header->sizeofcmds;
    for (unsigned i=0; i<header->ncmds; ++i) {
        load_command cmd;
        if (left<sizeof cmd) return false;
        std::memcpy(&cmd,p,sizeof cmd);
        if (cmd.cmdsize<sizeof cmd || cmd.cmdsize>left) return false;
        if (cmd.cmd==LC_UUID) {
            constexpr unsigned char uuid[]={0xd2,0xc6,0x61,0x19,0x98,0x35,0x38,0x51,
                                           0x8e,0xde,0x4b,0xca,0x93,0x54,0xc1,0xc6};
            return cmd.cmdsize==sizeof(uuid_command) &&
                   !std::memcmp(p+offsetof(uuid_command,uuid),uuid,sizeof uuid);
        }
        left-=cmd.cmdsize;
        p+=cmd.cmdsize;
    }
    return false;
}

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
// the driver's input when reducing a positive travel request.
using Lever=bool (*)(Address,const char*,size_t,double*,uint8_t*);
using Mix=void (*)(Address,const void*);
Lever originalLever=nullptr;
Mix originalMix=nullptr;
struct RoadFrame {
    Address site=0,machine=0;
    uint32_t tick=0;
    prairie::Profile profile{};
    bool sampled=false, ranges=false, mixed=false;
    float raw=0, cap=1;
};
thread_local RoadFrame road;

void mix(Address machine,const void* input) {
    if (!enabled || reset || !machine || machine!=road.machine || !road.ranges ||
        !input || road.mixed) {
        originalMix(machine,input);
        return;
    }
    road.mixed=true;
    constexpr size_t pedal=0x50;
    alignas(16) unsigned char local[0xe4];
    std::memcpy(local,input,sizeof local);
    std::memcpy(&road.raw,local+pedal,sizeof(float));
    if (road.raw>road.cap && road.raw<=1) {
        std::memcpy(local+pedal,&road.cap,sizeof(float));
        originalMix(machine,local);
    } else originalMix(machine,input);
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
    if (name=="pf_live") value=road.sampled?23:0;
    else if (name=="pf_seat") value=(road.ranges && road.mixed)?23:0;
    else if (name=="pf_foot" && road.ranges && road.mixed) value=road.raw;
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
    Reader reader;
    const Address machine=ml_controlled(site);
    const Address tick=site+0x15bd4;
    View view([&](Address from,void* out,size_t n) {
        return from==tick ? reader.copy(from,out,n) : reader(from,out,n);
    });
    const auto o=view.observe(site,machine);
    if (o.stage==Stage::idle) {
        last=o;
        static thread_local std::uint32_t previous=0;
        std::uint32_t now,end;
        prairie::Edge edge{};
        if (!machine || !view.edge(machine,edge) || !reader.copy(tick,&now,sizeof now)) return;
        prairie::Profile data{};
        const bool sampled=prairie::profile(edge,[site](double x,double z){ return ml_ground(site,x,z); },data);
        if (!reader.copy(tick,&end,sizeof end) || now!=end) return;
        road.machine=machine;
        road.site=site;
        road.tick=now;
        road.sampled=sampled;
        road.profile=data;
        road.ranges=originalMix && view.hasRanges(machine);
        if (!changed && road.ranges && prior.ranges && prior.machine==machine &&
            prior.site==site && now-prior.tick==1) road.cap=prior.cap;
        if (!sampled || now-previous<30) return;
        previous=now;
        ml_log("%s tick=%u clearance_LCR=%.3f,%.3f,%.3f ahead_delta=%.3f,%.3f,%.3f "
               "behind_delta=%.3f,%.3f,%.3f",
               edge.scraper?"PS14":"G14",now,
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

// dyld's first entry can be a library during loader initialization.
// Match the actual executable, the loader's slide and the full build UUID.
template<class Header, class Slide>
const mach_header* findGame(uint32_t count, uintptr_t expected, Header header, Slide slide) {
    for (uint32_t i=0; i<count; ++i) {
        const auto* candidate=header(i);
        if (supported(candidate) && uintptr_t(slide(i))==expected) return candidate;
    }
    return nullptr;
}

void start(const mach_header* header) {
    if (!supported(header)) { ml_log("Prairie fleet disabled: no matching arm64 game UUID and slide"); return; }
    // ml_hook checks both entry signatures. No custom patching or disk edits.
    constexpr uint8_t named[16]={250,103,187,169,248,95,1,169,246,87,2,169,244,79,3,169};
    constexpr uint8_t seat[16]={239,59,183,109,237,51,1,109,235,43,2,109,233,35,3,109};
    void* previous=nullptr;
    if (ml_hook(ml_slide()+0x100162f70,named,reinterpret_cast<void*>(lever),&previous)==0) {
        originalLever=reinterpret_cast<Lever>(previous);
        previous=nullptr;
        if (ml_hook(ml_slide()+0x10014bac8,seat,reinterpret_cast<void*>(mix),&previous)==0)
            originalMix=reinterpret_cast<Mix>(previous);
    }
    ml_on_site_step(step);
    ml_log("Prairie fleet terrain=%d ranges=%d M800 observer active",originalLever!=nullptr,originalMix!=nullptr);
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
