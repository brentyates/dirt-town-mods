// Optional local driver for a dedicated test launch. Never post system events.
#import <AppKit/AppKit.h>
#include "mac_build.hpp"
#include "playtest.hpp"
#include "m800_site.hpp"
#include <macloader.h>
#include <imgui.h>
#include <imgui_internal.h>
#include <sys/un.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <unistd.h>
#include <string>
#include <cstdio>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <sys/ioctl.h>
#include <pthread.h>

namespace {
using namespace playtest;
using Addr=uintptr_t;
using Step=void (*)(Addr,Addr,const void*,float);
Step original=nullptr;
int channel=-1;
bool enabled=false;
// Ask macOS to keep a live test responsive while another app has focus.
// Allow normal sleep and end the activity when the observer disconnects.
id activity=nil;
void testing(bool busy) {
    NSProcessInfo* process=NSProcessInfo.processInfo;
    if (busy && !activity)
        activity=[process beginActivityWithOptions:NSActivityUserInitiatedAllowingIdleSystemSleep
                                           reason:@"Dirt Town live vehicle test"];
    else if (!busy && activity) {
        [process endActivity:activity];
        activity=nil;
    }
}
struct State {
    Gate gate{};
    Seat seat{};
    Addr site=0,car=0,definition=0;
    uint64_t frame=0,observed=0,lastInput=0,stable=0;
    bool allowed=false,background=false,neutral=false;
    std::string vehicle,controls,observation;
    Inputs raw{},sent{};
    uint32_t impulses=0,held=0;
    uint32_t inputTick=0;
} s;

uint64_t now() { return clock_gettime_nsec_np(CLOCK_REALTIME)/1000000; }
template<class T> T get(Addr p) {
    T value;
    std::memcpy(&value,reinterpret_cast<void*>(p),sizeof value);
    return value;
}
bool copy(Addr p,void* dest,size_t n) {
    mach_vm_size_t used=0;
    return p && mach_vm_read_overwrite(mach_task_self(),p,n,reinterpret_cast<Addr>(dest),&used)==KERN_SUCCESS && used==n;
}
std::string label(Addr p) {
    auto n=get<uint8_t>(p+23);
    std::string out;
    if (n&128) {
        auto length=get<size_t>(p+8);
        if (!length || length>48) return {};
        out.resize(length);
        if (!copy(get<Addr>(p),out.data(),length)) return {};
    } else {
        if (!n || n>22) return {};
        out.assign(reinterpret_cast<const char*>(p),n);
    }
    return out.find_first_not_of("abcdefghijklmnopqrstuvwxyz_.0123456789")==std::string::npos?out:"";
}
int rows(Addr p,size_t stride,int limit,Addr& first) {
    first=get<Addr>(p);
    auto count=get<Addr>(p+8);
    if (!first || count>size_t(limit) || count>(UINTPTR_MAX-first)/stride) return -1;
    return int(count);
}
bool identify(Addr site,Addr car) {
    if (!car || ml_is_walker(car)) return false;
    auto name=label(car+8);
    bool match=false;
    for (auto id:{"sc_d9","sc_r30","sc_line14","sc_ps14","sc_t320","sc_breaker800","sc_pb600","sc_c600"})
        if (name==std::string("delivered_")+id) match=true;
    if (!match) return false;
    Addr owners;
    size_t n=0;
    auto list=ml_machines(site,&n);
    int me=get<int>(site+0x14bd4),slot=get<int>(site+0x14b24);
    if (!list || !n || n>512 || me<0 || slot<0 || size_t(slot)>=n || list[slot]!=car ||
        rows(site+0x14bd8,4,512,owners)!=int(n) || get<int>(owners+4*slot)!=me) return false;
    for (size_t i=0;i<n;i++) {
        int player=get<int>(owners+4*i);
        if (player>=0 && player!=me) return false;
    }
    s.vehicle=name.substr(10);
    return true;
}
bool layout(Addr car) {
    Addr def=get<Addr>(car+0x1d70),a;
    if (!def) return false;
    int n=rows(def+0xc90,0xe0,32,a);
    if (n<3 || label(a)!="travel" || label(a+0xe0)!="steering" ||
        (label(a+0x1c0)!="brake" && label(a+0x1c0)!="stop")) return false;
    Seat seat{unsigned(n)};
    std::string names;
    for (int i=0;i<n;i++) {
        Addr c=a+i*0xe0;
        auto name=label(c);
        if (name.empty()) return false;
        names+=(i?",\"":"\"")+name+"\"";
        // Live M800 layout: brake at bit 2 (hold), mulch at bit 3
        // (toggle), clearance at bits 5 and 6 (one-shot).
        if (get<uint8_t>(c+0xb4)) seat.toggles|=1u<<i;
        if (get<uint8_t>(c+0x30)) seat.buttons|=1u<<i;
        if (get<uint8_t>(c+0x31)) s.impulses|=1u<<i;
    }
    if ((seat.toggles&7) || (seat.buttons&7)!=4 || (s.impulses&7) ||
        (s.impulses&seat.toggles)) return false;
    seat.buttons|=s.impulses;
    s.seat=seat;
    s.controls=names;
    s.definition=def;
    return true;
}

bool fresh(uint64_t t,uint64_t last) { return last && t>=last && t-last<timeout; }
bool active() { return NSApp.active; }
void vehicle(Addr car,Addr context,const void* input,float dt) {
    if (!enabled || !pthread_main_np() || !input || car!=s.car || !s.site ||
        ml_controlled(s.site)!=car || get<Addr>(car+0x1d70)!=s.definition) {
        original(car,context,input,dt);
        return;
    }
    uint64_t t=now();
    Inputs raw{};
    std::memcpy(raw.data(),static_cast<const unsigned char*>(input)+0x50,s.seat.count*4);
    bool manual=s.seat.manual(raw,s.raw);
    s.raw=raw;
    s.neutral=!manual;
    for (unsigned i=0;i<s.seat.count;i++) if (raw[i]!=0 && (s.seat.toggles>>i&1)) s.neutral=false;
    s.lastInput=t;
    s.inputTick=s.gate.tick;
    bool safe=s.allowed && fresh(t,s.frame) && fresh(t,s.observed) &&
              get<uint8_t>(car+0xcd4)==2 && dt>0 && dt<.12f;
    s.gate.check(t,!active(),safe,manual);
    alignas(16) unsigned char local[0xe4];
    if (s.gate.apply(s.seat,input,local)) {
        std::memcpy(s.sent.data(),local+0x50,s.seat.count*4);
        if (s.impulses) {
            pulse(s.sent,s.impulses,s.held);
            std::memcpy(local+0x50,s.sent.data(),s.seat.count*4);
        }
        original(car,context,local,dt);
    } else {
        s.held=0;
        s.sent=raw;
        original(car,context,input,dt);
    }
}

// Accumulate JSON on the game thread only when a driver asks for a sample.
struct Report {
    char data[16384]{};
    size_t used=0;
    void add(const char* text) { add("%s",text); }
    template<class... T> void add(const char* fmt,T... args) {
        if (used>=sizeof data) return;
        int n=std::snprintf(data+used,sizeof data-used,fmt,args...);
        used=n<0?sizeof data:used+size_t(n);
    }
    void values(const Inputs& in) {
        for (unsigned i=0;i<s.seat.count;i++)
            add("%s%.5g",i?",":"",std::isfinite(in[i])?in[i]:0.f);
    }
};
bool point(m800::Point p) {
    return std::abs(p.x)<1e6 && std::abs(p.y)<1e6 && std::abs(p.z)<1e6;
}
bool inBounds(Addr site,double x,double z) {
    auto b=get<prairie::TerrainBounds>(site+0x2a10);
    double cell=get<float>(site+0x37a4);
    return cell>0 && cell<=10 && x>=cell*b.x && x<cell*(double(b.x)+b.width) &&
           z>=cell*b.z && z<cell*(double(b.z)+b.depth);
}

// Read the game's camera ray. Only the terrain is intersected, so a click
// on a tree or the cab means the ground behind that object.
void aim(Report& r,float x,float y) {
    if (!(x>=0 && x<=1 && y>=0 && y<=1)) return;
    auto size=ImGui::GetIO().DisplaySize;
    float pixel[2]={size.x*x,size.y*y};
    double eye[3],ray[3];
    if (!ml_screen_ray(pixel,eye,ray)) return;
    double last=0;
    for (double d=0;d<=100;d+=.5) {
        double a=eye[0]+ray[0]*d,b=eye[2]+ray[2]*d;
        if (!inBounds(s.site,a,b)) return;
        double height=ml_ground(s.site,a,b);
        if (!std::isfinite(height)) return;
        double gap=eye[1]+ray[1]*d-height;
        if (gap<=0) {
            if (!d) return;
            double t=d-.5+.5*last/(last-gap);
            r.add(",\"target\":[%.4f,%.4f]",eye[0]+ray[0]*t,eye[2]+ray[2]*t);
            return;
        }
        last=gap;
    }
}

bool observe(Addr site,Addr car) {
    Report r;
    double pos[3];
    ml_pose(car,pos);
    double yaw=ml_yaw(car);
    double range=get<float>(car+0xae4);
    if (!point({pos[0],pos[1],pos[2]}) || !std::isfinite(yaw) || !std::isfinite(range)) return false;
    r.add(",\"position\":[%.5f,%.5f,%.5f],\"yaw\":%.7f,\"range\":%.5f,\"engine\":%d",
          pos[0],pos[1],pos[2],yaw,range,int(get<uint8_t>(car+0xcd4)));
    r.add(",\"grade\":%d,\"ground\":[",int(get<uint8_t>(car+0x5e4)));
    int count=0;
    unsigned outside=0;
    for (double z:{-9.,-5.,0.,4.,8.,13.}) for (double x:{-2.,0.,2.}) {
        double gx=pos[0]+z*sin(yaw)+x*cos(yaw),gz=pos[2]+z*cos(yaw)-x*sin(yaw);
        if (!inBounds(site,gx,gz)) outside|=1u<<count;
        double h=ml_ground(site,gx,gz);
        if (!(std::abs(h)<1e6)) return false;
        r.add("%s%.4f",count++?",":"",h);
    }
    r.add("],\"outside\":%u,\"near\":[",outside);
    size_t n=0;
    auto list=ml_machines(site,&n);
    count=0;
    for (size_t i=0;i<n && count<48;i++) {
        // A seated player's hidden walker stays at the old boarding point.
        if (!list[i] || list[i]==car || ml_is_walker(list[i])) continue;
        double p[3];
        ml_pose(list[i],p);
        if (!point({p[0],p[1],p[2]})) return false;
        double dx=p[0]-pos[0],dz=p[2]-pos[2];
        if (std::hypot(dx,dz)>35) continue;
        r.add("%s[%zu,%.3f,%.3f]",count++?",":"",i,dx*cos(yaw)-dz*sin(yaw),dx*sin(yaw)+dz*cos(yaw));
    }
    r.add("],\"bodies\":{");
    Addr poses,bodies;
    int b=rows(s.definition+0x18,0x1b0,64,bodies);
    if (b<1 || b!=rows(car+0x1d80,0x100,64,poses)) return false;
    count=0;
    for (int i=0;i<b;i++) {
        auto key=label(bodies+i*0x1b0);
        if (key.empty()) continue;
        Addr base=poses+i*0x100;
        auto p=get<m800::Point>(base+0xc0);
        auto f=get<m800::Axis>(base+0xa0),l=get<m800::Axis>(base+0x80);
        if (!point(p) || !(std::abs(f.x)<=1.01 && std::abs(f.y)<=1.01 && std::abs(f.z)<=1.01 && std::abs(l.y)<=1.01)) continue;
        double ground=ml_ground(site,p.x,p.z);
        if (!inBounds(site,p.x,p.z) || !std::isfinite(ground)) continue;
        r.add("%s\"%s\":[%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f,%.4f]",
              count++?",":"",key.c_str(),p.x,p.y,p.z,f.x,f.y,f.z,l.y,p.y-ground);
    }
    r.add("},\"rates\":{");
    Addr joints,rates;
    int j=rows(s.definition+0x30,0xf0,64,joints);
    if (j>0 && rows(car+0x2900,8,64,rates)==j) {
        count=0;
        for (int i=0;i<j;i++) {
            auto key=label(joints+0xf0*i);
            double rate=get<double>(rates+8*i);
            if (!key.empty() && std::isfinite(rate))
                r.add("%s\"%s\":%.5g",count++?",":"",key.c_str(),rate);
        }
    }
    r.add("}");
    m800::site::View view(copy);
    m800::site::TrackLoads tracks{};
    if (view.trackLoads(car,tracks))
        r.add(",\"pull\":[%.1f,%.1f],\"normal\":[%.1f,%.1f]",tracks.pull[0],tracks.pull[1],tracks.normal[0],tracks.normal[1]);
    if (r.used>=sizeof r.data) return false;
    s.observation.assign(r.data,r.used);
    return true;
}
void reset() {
    auto next=s.gate.epoch+1;
    s=State{};
    s.gate.epoch=next;
}
uint64_t demand=0;
void siteStep(Addr site) {
    if (!enabled || !pthread_main_np()) return;
    uint64_t t=now();
    if (!site || (t>demand && !s.gate.owner && !s.gate.brakeUntil)) {
        if (s.site) reset();
        return;
    }
    Addr car=ml_controlled(site);
    uint32_t tick=get<uint32_t>(site+0x162fc);
    if (site!=s.site || car!=s.car || tick-s.gate.tick>1 ||
        (car && s.definition && get<Addr>(car+0x1d70)!=s.definition)) reset();
    if (!identify(site,car) || (!s.car && !layout(car))) {
        if (s.site) reset();
        return;
    }
    s.site=site;
    s.car=car;
    s.gate.tick=tick;
    if (s.observation.empty() || t-s.observed>=25) {
        if (!observe(site,car)) { reset(); return; }
        s.observed=t;
    }
}
bool clearUI() {
    auto& io=ImGui::GetIO();
    if (io.WantTextInput || io.WantCaptureKeyboard || ImGui::IsAnyItemActive() ||
        ImGui::IsPopupOpen(nullptr,ImGuiPopupFlags_AnyPopup)) return false;
    for (auto name:{"start screen","esc menu","##macmods","settings","controls","register","chit"}) {
        auto w=ImGui::FindWindowByName(name);
        if (w && w->Active) return false;
    }
    return true;
}
void service(bool bg,bool allowed,bool escape) {
    auto t=now();
    if (bg!=s.background || !fresh(t,s.frame)) s.stable=t;
    s.background=bg;
    s.frame=t;
    s.allowed=allowed;
    auto& g=s.gate;
    bool live=s.allowed && s.car && fresh(t,s.observed) && fresh(t,s.lastInput);
    g.check(t,bg,live,escape);
    for (int i=0;i<8;i++) {
        sockaddr_un addr{};
        socklen_t len=sizeof addr;
        unsigned char data[sizeof(Request)+1];
        auto n=recvfrom(channel,data,sizeof data,0,reinterpret_cast<sockaddr*>(&addr),&len);
        if (n<0) break;
        if (size_t(n)!=sizeof(Request) || addr.sun_family!=AF_UNIX) continue;
        Request q;
        std::memcpy(&q,data,sizeof q);
        if (q.magic!=magic) continue;
        demand=t+2000;
        bool ready=live && s.neutral && t-s.stable>400 && !g.brakeUntil;
        bool accepted=g.receive(q,s.seat,now(),bg,ready);
        Report r;
        r.add("{\"ok\":%d,\"ready\":%d,\"pid\":%d,\"epoch\":%u,\"tick\":%u,\"ms\":%llu,\"sample_ms\":%llu,"
              "\"input_tick\":%u,\"vehicle\":\"%s\",\"background\":%d,\"active\":%d,\"state\":\"%s\",\"braking\":%d,"
              "\"controls\":[%s],\"raw\":[",accepted,ready,getpid(),g.epoch,g.tick,t,s.observed,
              s.inputTick,s.vehicle.c_str(),bg,g.owner!=0,g.reason,g.brakeUntil!=0,s.controls.c_str());
        r.values(s.raw);
        r.add("],\"sent\":[");
        r.values(s.sent);
        r.add("]%s",s.observation.c_str());
        if (live && q.op==Observe && q.values[31]==1) aim(r,q.values[0],q.values[1]);
        r.add("}");
        if (r.used<sizeof r.data) sendto(channel,r.data,r.used,0,reinterpret_cast<sockaddr*>(&addr),len);
    }
}
void frame() {
    if (!enabled || !pthread_main_np()) return;
    bool bg=!active();
    service(bg,clearUI() && (bg || NSApp.keyWindow!=nil),ImGui::IsKeyDown(ImGuiKey_Escape));
    testing(now()<=demand || s.gate.owner || s.gate.brakeUntil);
    const auto& g=s.gate;
    if (g.owner || g.brakeUntil) {
        ImGui::GetForegroundDrawList()->AddText(ImVec2(18,16),IM_COL32(255,200,35,255),
            g.owner?"PLAYTEST  |  Escape to stop":"PLAYTEST  |  braking");
    }
}
bool openChannel(const char* dir) {
    struct stat attr{};
    std::string path=std::string(dir)+"/vehicle";
    sockaddr_un addr{};
    if (path.rfind("/tmp/prairie-test-",0)!=0 || path.size()>=sizeof addr.sun_path ||
        lstat(dir,&attr) || !S_ISDIR(attr.st_mode) || attr.st_uid!=getuid() || (attr.st_mode&077)) return false;
    addr.sun_family=AF_UNIX;
    addr.sun_len=sizeof addr;
    std::memcpy(addr.sun_path,path.c_str(),path.size()+1);
    channel=socket(AF_UNIX,SOCK_DGRAM,0);
    int yes=1;
    if (channel<0 || ioctl(channel,FIONBIO,&yes) ||
        bind(channel,reinterpret_cast<sockaddr*>(&addr),sizeof addr)) {
        if (channel>=0) close(channel);
        channel=-1;
        return false;
    }
    return true;
}
} // namespace

ML_MOD_START(const char*) {
    const char* dir=getenv("PRAIRIE_PLAYTEST");
    if (!dir || !*dir) return;
    auto slide=ml_slide();
    if (!prairie::findGame(_dyld_image_count(),slide,_dyld_get_image_header,_dyld_get_image_vmaddr_slide) ||
        !openChannel(dir)) return;
    // Scripted vehicle step, upstream of Prairie Fleet's range and mixer hook.
    constexpr uint8_t entry[]={0xe9,0x23,0xb9,0x6d,0xfc,0x6f,1,0xa9,0xfa,0x67,2,0xa9,0xf8,0x5f,3,0xa9};
    void* prev=nullptr;
    if (ml_hook(slide+0x100159524,entry,reinterpret_cast<void*>(vehicle),&prev)!=0) {
        close(channel);
        channel=-1;
        return;
    }
    original=reinterpret_cast<Step>(prev);
    enabled=true;
    ml_on_site_step(siteStep);
    ml_on_frame(frame);
    ml_log("Prairie playtest observer ready, controls disarmed");
}
ML_MOD_SWITCHED(int on) {
    testing(false);
    enabled=false;
    reset();
    demand=0;
    enabled=on && channel>=0 && original;
}
