// Apple Silicon code mod. Build against the external macloader 0.12.0 with CF5E3BC2 support SDK.
#include "mac_build.hpp"
#include "quick_switch.hpp"
#include <macloader.h>
#include <imgui.h>
#include <imgui_internal.h>
#include <chrono>
#include <mutex>

static_assert(IMGUI_VERSION_NUM==19290, "Use the loader's matching ImGui headers");
namespace {
using prairie::Address;
using Available = int (*)(Address, size_t);
using Request = void (*)(Address, size_t);
using Glide = void (*)(void*,const void*,const void*,float,float,float,float,float);
Available available=nullptr;
Request request=nullptr;
void* originalGlide=nullptr;
std::mutex lock;
prairie::SwitchRequest pending;
prairie::CameraCut cut;
double keyTime=0;

double now() {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}

void frame() {
    const bool previous=ImGui::IsKeyPressed(ImGuiKey_LeftBracket,false);
    const bool next=ImGui::IsKeyPressed(ImGuiKey_RightBracket,false);
    if (previous==next) return;
    const auto& io=ImGui::GetIO();
    if (io.AppFocusLost || io.WantTextInput || io.WantCaptureKeyboard ||
        io.KeyShift || io.KeyCtrl || io.KeySuper || io.KeyAlt || ImGui::IsAnyItemActive() ||
        ImGui::IsPopupOpen(nullptr,ImGuiPopupFlags_AnyPopup)) return;
    for (const char* name : {"start screen","esc menu","##macmods","settings"}) {
        auto* w=ImGui::FindWindowByName(name);
        if (w && w->Active) return;
    }
    std::lock_guard<std::mutex> guard(lock);
    keyTime=now();
    pending.key(previous ? -1 : 1,keyTime);
}

template<class T> T read(Address at) {
    T value;
    std::memcpy(&value,reinterpret_cast<const void*>(at),sizeof value);
    return value;
}

// The chase controller stores the destination slot at +8 and passes its
// glide member at +0x240. Speed zero selects the game's no-glide path.
// Let the original routine initialize all its state and keep the new pose.
void beginGlide(void* glide,const void* eye,const void* aim,float yaw,float pitch,
                float distance,float speed,float minimum) {
    double elapsed=-1;
    int slot=-1;
    {
        std::lock_guard<std::mutex> guard(lock);
        if (cut.slot>=0) {
            slot=read<int32_t>(reinterpret_cast<Address>(glide)-0x240+8);
            const double when=now(), pressed=cut.pressed;
            if (cut.take(slot,when)) elapsed=when-pressed;
        }
    }
    const bool snap=elapsed>=0;
    reinterpret_cast<Glide>(originalGlide)(glide,eye,aim,yaw,pitch,distance,
                                           snap ? 0.f : speed,snap ? 0.f : minimum);
    if (snap) ml_log("Prairie switch: slot %d camera cut %.1f ms after input",slot,elapsed*1000);
}

void step(Address site) {
    const Address current=site ? ml_controlled(site) : 0;
    int dir;
    double pressed;
    {
        std::lock_guard<std::mutex> guard(lock);
        if (pending.site!=site || pending.controlled!=current) cut={};
        pressed=keyTime;
        dir=pending.step(site,current,now());
    }
    if (!dir) return;
    // The player on foot occupies a roster slot too. Use it as the
    // starting point only. Walkers are never valid destinations.
    const bool onFoot=ml_is_walker(current);
    size_t count=0;
    auto* roster=ml_machines(site,&count);
    // The game's seat command can request ownership over the network.
    // Only consider machines already assigned to this player.
    const auto owner=read<int32_t>(site+0x14bd4);
    const auto begin=read<Address>(site+0x14bd8), owners=read<Address>(site+0x14be0);
    if (owner<0 || !begin || count>4096 || owners!=count) {
        ml_log("Prairie switch: ownership roster unavailable");
        return;
    }
    bool found=prairie::cycle(roster,count,current,dir,[&](size_t i) {
        return read<int32_t>(begin+i*sizeof(int32_t))==owner &&
               !ml_is_walker(roster[i]) && available(site,i);
    },[&](size_t i) {
        auto target=roster[i];
        request(site,i);
        const bool entered=ml_controlled(site)==target;
        if (entered) {
            std::lock_guard<std::mutex> guard(lock);
            if (pending.site==site && pending.controlled==current) {
                // Accept another bracket on the very next frame, even if
                // there has been no intervening simulation step.
                pending.controlled=target;
                pending.seen=now();
                if (originalGlide) cut={static_cast<int>(i),pressed};
            }
        }
        ml_log("Prairie switch: slot %zu %s %.1f ms after input%s",i,
               entered?"entered":"requested",(now()-pressed)*1000,onFoot?" from foot":"");
    });
    if (!found) ml_log("Prairie switch: no other available driver seat");
}

bool matches(Address entry,uint32_t expected,unsigned length=32) {
    uint32_t h=2166136261u;
    for (unsigned i=0;i<length;i++) h=(h^read<uint8_t>(entry+i))*16777619u;
    return h==expected;
}

bool installCameraCut(Address slide) {
    // Check the slot store, both camera calls, glide initializer and
    // interpolation branch before asking the loader for the hook.
    static constexpr uint8_t entry[]={0xff,0x83,0x01,0xd1,0xed,0x33,0x01,0x6d,
                                      0xeb,0x2b,0x02,0x6d,0xe9,0x23,0x03,0x6d};
    return matches(slide+0x10065043c,0x772491d9,16) &&
           matches(slide+0x100651a4c,0xaea7139d,84) &&
           matches(slide+0x10004e030,0x316918d6,280) &&
           matches(slide+0x10004e148,0x2cefd7c4,128) &&
           ml_hook(slide+0x10004e030,entry,reinterpret_cast<void*>(beginGlide),&originalGlide)==0;
}
} // namespace

ML_MOD_START(const char*) {
    const auto slide=ml_slide();
    // Same eligibility predicate and seat request as the game's machine cycle.
    // Check the local entry routine too. Never write the controlled index.
    if (!prairie::findGame(_dyld_image_count(),slide,_dyld_get_image_header,_dyld_get_image_vmaddr_slide) ||
        !matches(slide+0x10091ddb8,0x799092b3) || !matches(slide+0x1008fb608,0x604ffd8e) ||
        !matches(slide+0x1008b8e30,0x7dad6988)) {
        ml_log("Prairie switch disabled: unsupported game build");
        return;
    }
    available=reinterpret_cast<Available>(slide+0x10091ddb8);
    request=reinterpret_cast<Request>(slide+0x1008fb608);
    if (!installCameraCut(slide)) {
        originalGlide=nullptr;
        ml_log("Prairie switch: camera hook unavailable, keeping standard glide");
    }
    ml_on_site_step(step);
    ml_on_frame(frame);
    ml_log("Prairie switch ready: [ previous, ] next, %s, on foot or seated",originalGlide?"instant camera":"standard camera");
}
ML_MOD_SWITCHED(int) {
    std::lock_guard<std::mutex> guard(lock);
    pending={};
    cut={};
}
