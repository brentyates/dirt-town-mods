// Optional read-only diagnostic for the Apple Silicon loader. No private engine calls.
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
void step(Address site) {
    if (!enabled || !site) return;
    static thread_local Observation last;
    if (reset.exchange(false)) last={};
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
        if (!machine || !reader.copy(tick,&now,sizeof now) || now-previous<30) return;
        previous=now;
        prairie::Edge edge{};
        prairie::Profile data{};
        if (!view.edge(machine,edge) ||
            !prairie::profile(edge,[site](double x,double z){ return ml_ground(site,x,z); },data) ||
            !reader.copy(tick,&end,sizeof end) || now!=end) return;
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

void start(const mach_header* header) {
    if (!supported(header)) { ml_log("M800 observer disabled for this build"); return; }
    ml_on_site_step(step);
    ml_log("M800 read-only observer active");
}
} // namespace

extern "C" __attribute__((visibility("default"))) void ml_mod_start(const char*) {
    start(_dyld_get_image_header(0));
}
extern "C" __attribute__((visibility("default"))) void ml_mod_switched(int on) {
    reset=true;
    enabled=on!=0;
}
