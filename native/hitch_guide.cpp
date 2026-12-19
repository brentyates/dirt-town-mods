// Read-only C600 reversing aid for macloader 0.11.0 on Apple Silicon.
#include "hitch.hpp"
#include "mac_build.hpp"
#include <macloader.h>
#include <imgui.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <mutex>
#include <string>

static_assert(IMGUI_VERSION_NUM==19290);
namespace {
using namespace prairie::hitch;
using Addr=uintptr_t;
std::mutex lock;
Guide latest;
double observed=0,checked=0,lastLog=0;
double now() {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}
template<class T> T read(Addr a) {
    T value;
    std::memcpy(&value,reinterpret_cast<const void*>(a),sizeof value);
    return value;
}
bool named(Addr machine,const char* name) {
    return machine && *reinterpret_cast<const std::string*>(machine+8)==name;
}
Addr poses(Addr machine) {
    const Addr first=read<Addr>(machine+0x12f8),end=read<Addr>(machine+0x1300);
    return first && end>first && end-first==3*0xe0 ? first : 0;
}
Frame body(Addr pose) {
    struct Axis {float x,y,z;};
    auto axis=[](Addr a) {
        auto v=read<Axis>(a);
        return Vec{v.x,v.y,v.z};
    };
    return {read<Vec>(pose+0xc0),axis(pose+0x80),axis(pose+0xa0)};
}
Guide closest(Addr site) {
    auto truck=site ? ml_controlled(site) : 0;
    if (!named(truck,"delivered_sc_c600")) return {};
    auto t=poses(truck);
    if (!t) return {};
    auto cab=body(t),saddle=body(t+0xe0);
    size_t count=0;
    auto roster=ml_machines(site,&count);
    Guide best;
    if (!roster || count>4096) return best;
    for (size_t i=0;i<count;i++) {
        if (!named(roster[i],"delivered_sc_b16")) continue;
        auto b=poses(roster[i]);
        if (!b) continue;
        auto g=measure(cab,saddle,body(b));
        if (g.cue!=Cue::hidden && (best.cue==Cue::hidden || g.distance<best.distance)) best=g;
    }
    return best;
}
void step(Addr site) {
    auto g=closest(site);
    const double time=now();
    std::lock_guard<std::mutex> guard(lock);
    if (g.cue==Cue::check && latest.cue!=Cue::check) checked=time;
    latest=g;
    observed=time;
    if (g.cue!=Cue::hidden && time-lastLog>1 && (g.cue!=Cue::check || time-checked<5)) {
        lastLog=time;
        ml_log("C600 guide lateral=%.3f along=%.3f yaw=%.1f lift=%.3f cue=%d",
               g.side,g.along,g.angle,g.height,int(g.cue));
    }
}
void frame() {
    Guide g;
    {
        std::lock_guard<std::mutex> guard(lock);
        const double time=now();
        g=latest;
        if (g.cue==Cue::hidden || time-observed>.35 || (g.cue==Cue::check && time-checked>5)) return;
    }
    char action[80],detail[96];
    const char* message=nullptr;
    switch (g.cue) {
        case Cue::lower: message="Stop and tap S to lower"; break;
        case Cue::straighten: message="Straighten with the trailer"; break;
        case Cue::level: message="Check height - use level ground"; break;
        case Cue::centre: message="Centre the pin under the neck"; break;
        case Cue::reverse: std::snprintf(action,sizeof action,"Back up %.2f m",g.along); message=action; break;
        case Cue::forward: std::snprintf(action,sizeof action,"Pull forward %.2f m",-g.along); message=action; break;
        case Cue::lift: message="Aligned - hold Space and tap W"; break;
        case Cue::raising: message="Hold brake - W up / S down"; break;
        case Cue::check: message="Check feet - pull gently to test"; break;
        default: return;
    }
    std::snprintf(detail,sizeof detail,"Pin %.0f cm %s  /  %.0f deg  /  Lift %.0f cm",
                  std::abs(g.side)*100,g.side>0?"left":"right",std::abs(g.angle),g.height*100);
    auto* dl=ImGui::GetForegroundDrawList();
    const auto size=ImGui::GetIO().DisplaySize;
    const float u=ImGui::GetFontSize();
    const float x=size.x*.5f,y=2.0f*u,w=std::max(ImGui::CalcTextSize(message).x,ImGui::CalcTextSize(detail).x)*.5f+u;
    const auto ink=IM_COL32(247,241,220,255);
    const auto accent=g.cue==Cue::lift ? IM_COL32(108,232,161,255) : IM_COL32(255,199,69,255);
    dl->AddRectFilled({x-w,y},{x+w,y+3.25f*u},IM_COL32(25,25,22,225),.35f*u);
    dl->AddText({x-w+u,y+.45f*u},accent,message);
    dl->AddText({x-w+u,y+1.8f*u},ink,detail);
    // Screen-space marks stay attached to their world points on camera orbit.
    auto project=[&](Vec v,ImVec2& out) {
        double p[]={v.x,v.y,v.z};
        float q[2];
        if (!ml_to_screen(p,q) || !(q[0]>=0 && q[0]<size.x && q[1]>=0 && q[1]<size.y)) return false;
        out={q[0],q[1]};
        return true;
    };
    ImVec2 pin,socket;
    if (project(g.tip,pin) && project(g.target,socket)) {
        dl->AddLine(pin,socket,ink,1.5f);
        dl->AddCircle(socket,.65f*u,ink,24,2.5f);
        dl->AddCircleFilled(pin,.32f*u,accent);
    }
}
void reset() {
    std::lock_guard<std::mutex> guard(lock);
    latest={};
    observed=checked=lastLog=0;
}
} // namespace

ML_MOD_START(const char*) {
    if (!prairie::findGame(_dyld_image_count(),ml_slide(),_dyld_get_image_header,_dyld_get_image_vmaddr_slide)) {
        ml_log("Prairie hitch disabled on unsupported build");
        return;
    }
    ml_on_site_step(step);
    ml_on_frame(frame);
    ml_log("Prairie hitch ready for C600 and B16 v2");
}
ML_MOD_SWITCHED(int) { reset(); }
