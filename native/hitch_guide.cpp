// Read-only C600 reversing aid for macloader 0.12.0 with CF5E3BC2 support on Apple Silicon.
#include "hitch.hpp"
#include "mac_build.hpp"
#include <macloader.h>
#include "hitch_site.hpp"
#include <imgui.h>
#include <algorithm>
#include <dlfcn.h>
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
int pin=0;
using Status=int (*)(Addr,Addr);
Status status=nullptr;
std::string fleetPath;
double now() {
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}
void step(Addr site) {
    const auto truck=site ? ml_controlled(site) : 0;
    // The loader opens each plugin locally and retains it. Never load an
    // extra copy or infer attachment from how far the player has moved.
    static bool looked=false;
    if (!looked && truck && named(truck,"delivered_sc_c600")) {
        looked=true;
        if (void* fleet=dlopen(fleetPath.c_str(),RTLD_NOLOAD|RTLD_NOW)) {
            status=reinterpret_cast<Status>(dlsym(fleet,"prairie_pin_v4"));
            dlclose(fleet);
        }
    }
    int state=status ? status(site,truck) : 0;
    auto g=site && !state ? closest(site,truck) : Guide{};
    const double time=now();
    std::lock_guard<std::mutex> guard(lock);
    if (state!=pin || time-observed>.35) checked=time;
    pin=state;
    latest=g;
    observed=time;
    if (g.cue!=Cue::hidden && time-lastLog>.25) {
        lastLog=time;
        ml_log("C600 guide lateral=%.3f along=%.3f yaw=%.1f lift=%.3f depth=%.3f pickup=%d seated=%d cue=%d",
               g.side,g.along,g.angle,g.height,g.depth,g.pickup,g.seated,int(g.cue));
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
        if (time-observed>.35 || (state ? time-checked>4 : g.cue==Cue::hidden)) return;
    }
    char action[80],detail[96];
    const char* message=nullptr;
    if (state) {
        message=state==3 ? "Engaging fifth wheel" : (state==2 ? "B16 locked" : "Trailer locked");
        std::snprintf(detail,sizeof detail,"Wait for lift / Stop and tap S to release");
    } else {
        switch (g.cue) {
            case Cue::lower: message="Outside socket - tap S to reset"; break;
            case Cue::straighten: message="Straighten with the trailer"; break;
            case Cue::level: message="Reposition on flatter ground"; break;
            case Cue::centre: message="Centre the pin under the neck"; break;
            case Cue::reverse: std::snprintf(action,sizeof action,"W assist  /  Back up %.2f m",g.along); message=action; break;
            case Cue::forward: std::snprintf(action,sizeof action,"Pull forward %.2f m",-g.along); message=action; break;
            case Cue::lift: message="In range - W to start if unarmed"; break;
            case Cue::raising: message="Hold position - S cancels"; break;
            case Cue::check: message="Pin aligned - W to lock if unarmed"; break;
            default: return;
        }
        std::snprintf(detail,sizeof detail,"Pin %.0f cm %s  /  %.0f deg  /  Lift %.0f cm",
                      std::abs(g.side)*100,g.side>0?"left":"right",std::abs(g.angle),g.height*100);
    }
    auto* dl=ImGui::GetForegroundDrawList();
    const auto size=ImGui::GetIO().DisplaySize;
    const float u=ImGui::GetFontSize();
    const float x=size.x*.5f,y=2.0f*u,w=std::max(ImGui::CalcTextSize(message).x,ImGui::CalcTextSize(detail).x)*.5f+u;
    const auto ink=IM_COL32(247,241,220,255);
    const auto accent=(state==1 || state==2 || g.cue==Cue::lift) ? IM_COL32(108,232,161,255) : IM_COL32(255,199,69,255);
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
    fleetPath=folder?folder:"";
    fleetPath=fleetPath.substr(0,fleetPath.rfind('/'))+"/prairie_fleet/prairie_fleet.dylib";
    if (!prairie::findGame(_dyld_image_count(),ml_slide(),_dyld_get_image_header,_dyld_get_image_vmaddr_slide)) {
        ml_log("Prairie hitch disabled on unsupported build");
        return;
    }
    ml_on_site_step(step);
    ml_on_frame(frame);
    ml_log("Prairie hitch ready for C600 v4");
}
ML_MOD_SWITCHED(int) { reset(); }
