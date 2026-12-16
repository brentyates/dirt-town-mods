// Apple Silicon code mod. Build against the external macloader 0.11.0 SDK.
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
Available available=nullptr;
Request request=nullptr;
std::mutex lock;
prairie::SwitchRequest pending;

double now() {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}

void frame() {
    if (!ImGui::IsKeyPressed(ImGuiKey_Tab,false)) return;
    const auto& io=ImGui::GetIO();
    // Steam may reserve Shift+Tab. Accept physical Control as well.
    const bool control=io.ConfigMacOSXBehaviors ? io.KeySuper : io.KeyCtrl;
    const bool command=io.ConfigMacOSXBehaviors ? io.KeyCtrl : io.KeySuper;
    if (io.AppFocusLost || io.WantTextInput || io.WantCaptureKeyboard ||
        io.KeyAlt || command || ImGui::IsAnyItemActive() ||
        ImGui::IsPopupOpen(nullptr,ImGuiPopupFlags_AnyPopup)) return;
    for (const char* name : {"start screen","esc menu","##macmods","settings"}) {
        auto* w=ImGui::FindWindowByName(name);
        if (w && w->Active) return;
    }
    std::lock_guard<std::mutex> guard(lock);
    pending.key(io.KeyShift || control ? -1 : 1,now());
}

template<class T> T read(Address at) {
    T value;
    std::memcpy(&value,reinterpret_cast<const void*>(at),sizeof value);
    return value;
}

void step(Address site) {
    const Address current=site ? ml_controlled(site) : 0;
    int dir;
    {
        std::lock_guard<std::mutex> guard(lock);
        dir=pending.step(site,current,now());
    }
    // On foot, the game reserves Tab for tools and grade stick groups.
    if (!dir || ml_is_walker(current)) return;
    size_t count=0;
    auto* roster=ml_machines(site,&count);
    // The game's seat command can request ownership over the network.
    // Only consider machines already assigned to this player.
    const auto owner=read<int32_t>(site+0x14594);
    const auto begin=read<Address>(site+0x14598), end=read<Address>(site+0x145a0);
    if (owner<0 || !begin || end<begin || count>65536 || end-begin!=count*sizeof(int32_t)) {
        ml_log("Prairie switch: ownership roster unavailable");
        return;
    }
    bool found=prairie::cycle(roster,count,current,dir,[&](size_t i) {
        return read<int32_t>(begin+i*sizeof(int32_t))==owner &&
               !ml_is_walker(roster[i]) && available(site,i);
    },[&](size_t i) {
        auto target=roster[i];
        request(site,i);
        ml_log("Prairie switch: slot %zu %s",i,ml_controlled(site)==target?"entered":"requested");
    });
    if (!found) ml_log("Prairie switch: no other available driver seat");
}

bool matches(Address entry,uint32_t expected) {
    uint32_t h=2166136261u;
    for (unsigned i=0;i<32;i++) h=(h^read<uint8_t>(entry+i))*16777619u;
    return h==expected;
}
} // namespace

ML_MOD_START(const char*) {
    const auto slide=ml_slide();
    // Same eligibility predicate and seat request as the game's machine cycle.
    // Check the local entry routine too. Never write the controlled index.
    if (!prairie::findGame(_dyld_image_count(),slide,_dyld_get_image_header,_dyld_get_image_vmaddr_slide) ||
        !matches(slide+0x1008eb988,0x01b9793f) || !matches(slide+0x1008cd440,0x95400406) ||
        !matches(slide+0x10088ad08,0xeaa2a7ae)) {
        ml_log("Prairie switch disabled: unsupported game build");
        return;
    }
    available=reinterpret_cast<Available>(slide+0x1008eb988);
    request=reinterpret_cast<Request>(slide+0x1008cd440);
    ml_on_site_step(step);
    ml_on_frame(frame);
    ml_log("Prairie switch ready: Tab next, Shift+Tab or Control+Tab previous");
}
ML_MOD_SWITCHED(int) {
    std::lock_guard<std::mutex> guard(lock);
    pending={};
}
