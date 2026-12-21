// Read-only C600 reversing aid for macloader 0.12.0 with CF5E3BC2 support on Apple Silicon.
#include "hitch.hpp"
#include "mac_build.hpp"
#include <macloader.h>
#include "hitch_site.hpp"
#include <imgui.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <mutex>

static_assert(IMGUI_VERSION_NUM==19290);
namespace {
using namespace prairie::hitch;
using Addr=uintptr_t;
std::mutex lock;
Guide latest;
double observed=0,checked=0,lastLog=0;
int pin=0;
double now() {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}
void step(Addr site) {
    const auto truck=site ? ml_controlled(site) : 0;
    int state=0;
    if (named(truck,"delivered_sc_c600") && tow(truck)) {
        state=1;
        if (auto bed=belly(site,truck)) {
            auto p=poses(bed,3);
            const auto extension=legExtension(body(p),body(p+3*0x100));
            state=extension>.12 ? 3 : (extension>=-.03 ? 2 : 1);
        }
    }
    auto g=site && !state ? closest(site,truck) : Guide{};
    const double time=now();
    std::lock_guard<std::mutex> guard(lock);
    if (state!=pin || time-observed>.35) checked=time;
    pin=state;
    latest=g;
    observed=time;
    if (g.cue!=Cue::hidden && time-lastLog>.25) {
        lastLog=time;
        ml_log("C600 alignment lateral=%.3f along=%.3f yaw=%.1f height=%.3f cue=%d",
               g.side,g.along,g.angle,g.height,int(g.cue));
    }
}
void frame() {
    Guide g;
    int state;
    {
        std::lock_guard<std::mutex> guard(lock);
        const double time=now();
        g=latest;
        state=pin;
        if (time-observed>.35 || (state ? state!=3 && time-checked>4 : g.cue==Cue::hidden)) return;
    }
    char action[80],detail[96];
    const char* message=nullptr;
    if (state) {
        message=state==3 ? "B16 legs down" : (state==2 ? "B16 coupled" : "Trailer coupled");
        std::snprintf(detail,sizeof detail,"%s",state==3 ? "Retract at the left crank before hauling" : "Native hitch engaged");
    } else {
        switch (g.cue) {
            case Cue::straighten: message="Straighten with the trailer"; break;
            case Cue::level: message=g.height>0 ? "Raise trailer nose" : "Lower trailer nose"; break;
            case Cue::centre: message="Centre the fifth wheel"; break;
            case Cue::reverse: std::snprintf(action,sizeof action,"Back up %.2f m",g.along); message=action; break;
            case Cue::forward: std::snprintf(action,sizeof action,"Pull forward %.2f m",-g.along); message=action; break;
            case Cue::couple: message="Stop and press Hitch (T)"; break;
            default: return;
        }
        std::snprintf(detail,sizeof detail,"Plate %.0f cm %s  /  %.0f deg  /  %.0f cm %s",
                      std::abs(g.side)*100,g.side>0?"left":"right",std::abs(g.angle),
                      std::abs(g.height)*100,g.height>0?"high":"low");
    }
    auto* dl=ImGui::GetForegroundDrawList();
    const auto size=ImGui::GetIO().DisplaySize;
    const float u=ImGui::GetFontSize();
    const float x=size.x*.5f,y=2.0f*u,w=std::max(ImGui::CalcTextSize(message).x,ImGui::CalcTextSize(detail).x)*.5f+u;
    const auto ink=IM_COL32(247,241,220,255);
    const auto accent=(state==1 || state==2 || g.cue==Cue::couple) ? IM_COL32(108,232,161,255) : IM_COL32(255,199,69,255);
    dl->AddRectFilled({x-w,y},{x+w,y+3.25f*u},IM_COL32(25,25,22,225),.35f*u);
    dl->AddText({x-w+u,y+.45f*u},accent,message);
    dl->AddText({x-w+u,y+1.8f*u},ink,detail);
    if (state) return;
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
    pin=0;
    observed=checked=lastLog=0;
}
} // namespace

ML_MOD_START(const char* folder) {
    (void)folder;
    if (!prairie::findGame(_dyld_image_count(),ml_slide(),_dyld_get_image_header,_dyld_get_image_vmaddr_slide)) {
        ml_log("Prairie hitch disabled on unsupported build");
        return;
    }
    ml_on_site_step(step);
    ml_on_frame(frame);
    ml_log("Prairie hitch ready for C600 v5 native hitch");
}
ML_MOD_SWITCHED(int) { reset(); }
