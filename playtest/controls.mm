// Single callback through the loader's development interface. No keyboard events
// or cursor movement. No callbacks retained after return.
#import <AppKit/AppKit.h>
#include <imgui.h>
#include <imgui_internal.h>
#include <chrono>
#include <macloader.h>
#include "../native/mac_build.hpp"
#include "../native/m800_site.hpp"
#include <unistd.h>
#include <pthread.h>
#include <string>

namespace {
using Addr=uintptr_t;
using Logger=void (*)(const char*,...);
struct Order {
    std::string item,attachment;
    bool deliver=true,tilt=false,recover=false,thumb=true,tailgate=true;
    int existing=-1;
    bool newMachine=false;
};
static_assert(offsetof(Order,deliver)==0x30 && offsetof(Order,existing)==0x38 &&
              offsetof(Order,newMachine)==0x3c && sizeof(Order)==0x40);
template<class T> T get(Addr addr) {
    T value;
    std::memcpy(&value,reinterpret_cast<void*>(addr),sizeof value);
    return value;
}
}

extern "C" void ml_dev(Addr site,const char* args,Logger log,Addr slide) {
    int pid=0;
    unsigned tick=0;
    using namespace std::chrono;
    const auto now=duration_cast<milliseconds>(system_clock::now().time_since_epoch()).count();
    long long deadline=0;
    char cmd[32]={},key[32]={};
    if (sscanf(args,"%d %u %lld %31s %31s",&pid,&tick,&deadline,cmd,key)!=5 ||
        deadline<now || deadline>now+750 || !pthread_main_np() ||
        getpid()!=pid || !getenv("PRAIRIE_PLAYTEST") || NSApp.active || !site ||
        !prairie::findGame(_dyld_image_count(),slide,_dyld_get_image_header,_dyld_get_image_vmaddr_slide) ||
        (tick && get<uint32_t>(site+0x162fc)-tick>45)) return;
    const std::string op(cmd),item(key);
    if (op=="resume") {
        // One fixed, OCR-confirmed button in the inactive game's own UI.
        auto& io=ImGui::GetIO();
        const auto* menu=ImGui::FindWindowByName("start screen");
        const auto* ticket=ImGui::FindWindowByName("start screen/chit_3E57AC41");
        if (item!="flower" || tick || !menu || !menu->Active || !ticket || !ticket->Active ||
            ticket->Pos.x!=1360 || ticket->Pos.y!=811 ||
            io.DisplaySize.x!=1728 || io.DisplaySize.y!=1052 ||
            (io.ConfigFlags & ImGuiConfigFlags_NoMouse) || io.WantTextInput ||
            ImGui::IsAnyMouseDown() || ImGui::IsAnyItemActive() ||
            ImGui::IsPopupOpen(nullptr,ImGuiPopupFlags_AnyPopup)) return;
        io.AddMousePosEvent(988,925);
        io.AddMouseButtonEvent(0,true);
        io.AddMouseButtonEvent(0,false);
        io.AddMousePosEvent(-FLT_MAX,-FLT_MAX);
        log("Playtest requested Continue on the Flower Hill ticket");
        return;
    }
    log("Station check %s tick=%u pending=%u",cmd,tick,unsigned(get<uint8_t>(site+0x10a20)));
    bool supported=false;
    for (const auto* id:{"sc_breaker800","sc_d9","sc_r30","sc_t320","sc_pb600","sc_line14","sc_ps14","sc_c600","sc_b16"})
        if (item==id) supported=true;
    const auto& io=ImGui::GetIO();
    if (!supported || io.WantTextInput || io.WantCaptureKeyboard || ImGui::IsAnyItemActive() ||
        ImGui::IsPopupOpen(nullptr,ImGuiPopupFlags_AnyPopup)) return;
    for (auto name:{"start screen","esc menu","##macmods","settings","controls","register","chit"}) {
        auto w=ImGui::FindWindowByName(name);
        if (w && w->Active) return;
    }
    auto car=ml_controlled(site);
    m800::site::View view([](Addr p,void* buf,size_t n) {
        std::memcpy(buf,reinterpret_cast<const void*>(p),n);
        return true;
    });
    if (!car || !view.soleDriver(site,car)) return;
    const bool foot=ml_is_walker(car);
    if ((bool(tick)==foot) || (op=="deliver" && !foot)) return;
    size_t n=0;
    auto list=ml_machines(site,&n);
    if (!list || !n || n>512) return;
    const auto owners=get<Addr>(site+0x14bd8);
    const auto me=get<int>(site+0x14bd4);
    const std::string name="delivered_"+item;
    size_t index=n,walker=n;
    double origin[3];
    ml_pose(car,origin);
    bool station=false;
    for (size_t i=0;i<n;i++) {
        if (!list[i]) continue;
        if (*reinterpret_cast<const std::string*>(list[i]+8)=="walker" && get<int>(owners+4*i)==me) {
            if (walker!=n) return;
            walker=i;
        }
        const auto& label=*reinterpret_cast<const std::string*>(list[i]+8);
        if (label==name) {
            if (index!=n) return;
            index=i;
            double point[3];
            ml_pose(list[i],point);
            log("Station %s pose %.3f %.3f %.3f yaw %.5f",key,point[0],point[1],point[2],ml_yaw(list[i]));
        }
        if (label=="forward_station" || label=="truck_forward_station") {
            double p[3];
            ml_pose(list[i],p);
            station=station || std::hypot(p[0]-origin[0],p[2]-origin[2])<18;
        }
    }
    log("Station %s %s nearby=%d present=%d",cmd,key,station,index!=n);
    if (op=="close" && !foot && index<n && list[index]==car) {
        // Ask SDL to process its regular window-close event. Do not force quit.
        NSWindow* game=nil;
        for (NSWindow* window in NSApp.windows) {
            if (!window.visible || ![window.title containsString:@"Dirt Town"]) continue;
            if (game) return;
            game=window;
        }
        if (game && !NSApp.active) {
            log("Playtest requesting normal game window close");
            [game performClose:nil];
        }
    } else if (op=="exit" && !foot && station && walker<n && index<n && list[index]==car) {
        const auto localWalker=list[walker];
        // The on-foot action selects the local walker and clears the seat inputs.
        reinterpret_cast<void(*)(Addr)>(slide+0x1008fc268)(site);
        log("Station exit on foot=%d",ml_controlled(site)==localWalker);
    } else if (op=="deliver" && station && index==n && get<uint8_t>(site+0x10a20)!=1) {
        // The same one-item order the station issues. Never buy, recover
        // an existing vehicle, request a stock trailer or send a vehicle back.
        const Order order{item,""};
        reinterpret_cast<void(*)(Addr,const Order*)>(slide+0x100918f34)(site,&order);
    } else if (op=="seat" && index<n && list[index]!=car &&
               get<int>(owners+4*index)==me &&
               reinterpret_cast<int(*)(Addr,size_t)>(slide+0x10091ddb8)(site,index)) {
        reinterpret_cast<void(*)(Addr,size_t)>(slide+0x1008fb608)(site,index);
    }
}
