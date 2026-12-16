#include "../native/quick_switch.hpp"
#include <cassert>
#include <cstdio>

#ifdef PRAIRIE_SWITCH_SDK
#include "../native/quick_switch.cpp"
#include <cstdarg>

// Drive both callbacks against a synthetic site. No game or loader is started.
namespace {
Address machines[]={10,0,20,30,40,50,60};
int32_t owners[]={0,0,0,1,0,0,0};
Address seat=10;
int entries=0;
ImGuiKey pressed=ImGuiKey_RightBracket;
bool both=false, menu=false;
ImGuiIO input;
}
extern "C" {
void ml_log(const char*,...) {}
void ml_on_frame(void (*)()) {}
void ml_on_site_step(void (*)(Address)) {}
Address ml_slide() { return 0; }
Address ml_controlled(Address) { return seat; }
Address* ml_machines(Address,size_t* n) { *n=7; return machines; }
int ml_is_walker(Address m) { return m==20; }
}
namespace ImGui {
void MemFree(void* p) { assert(!p); }
bool IsKeyPressed(ImGuiKey k,bool repeat) {
    assert((k==ImGuiKey_LeftBracket || k==ImGuiKey_RightBracket) && !repeat);
    return both || pressed==k;
}
ImGuiIO& GetIO() { return input; }
bool IsAnyItemActive() { return false; }
bool IsPopupOpen(const char*,ImGuiPopupFlags) { return menu; }
ImGuiWindow* FindWindowByName(const char*) { return nullptr; }
}
// Only use the plain input fields of the stub. The loader provides ImGui in game.
ImGuiIO::ImGuiIO() {}

void callbacks() {
    static unsigned char world[0x14600]{};
    const Address site=reinterpret_cast<Address>(world);
    Address begin=reinterpret_cast<Address>(owners),end=begin+sizeof owners;
    std::memcpy(world+0x14598,&begin,sizeof begin);
    std::memcpy(world+0x145a0,&end,sizeof end);
    available=[](Address,size_t i) -> int {
        assert(i!=1 && i!=2 && i!=3);
        return i!=4;
    };
    request=[](Address,size_t i) { ++entries; seat=machines[i]; };
    step(site);
    frame();step(site);step(site);
    assert(seat==50 && entries==1);
    step(site);
    pressed=ImGuiKey_LeftBracket;
    frame();step(site);assert(seat==10);
    step(site);
    input.ConfigMacOSXBehaviors=true;
    frame();step(site);assert(seat==60);
    step(site);
    pressed=ImGuiKey_RightBracket;
    frame();step(site);assert(seat==10 && entries==4);
    step(site);
    for (auto flag : {&input.WantTextInput,&input.KeyCtrl,&input.WantCaptureKeyboard,
                      &input.AppFocusLost,&input.KeyAlt,&input.KeyShift,&input.KeySuper,&both,&menu}) {
        *flag=true;frame();step(site);*flag=false;
    }
    for (auto key : {ImGuiKey_None,ImGuiKey_Tab}) {
        pressed=key;frame();step(site);
        input.KeyShift=true;frame();step(site);input.KeyShift=false;
        input.KeySuper=true;frame();step(site);input.KeySuper=false;
    }
    assert(entries==4 && seat==10);
    pressed=ImGuiKey_RightBracket;
    frame();ml_mod_switched(0);ml_mod_switched(1);step(site);
    frame();seat=50;step(site);
    seat=20;step(site);frame();step(site);
    seat=10;step(site);frame();std::memset(world+0x145a0,0,sizeof end);step(site);
    assert(entries==4);
    std::puts("Mac switch frame, site, ownership, on-foot and menu checks passed");
}
#endif

int main() {
    using namespace prairie;
    SwitchRequest q;
    q.key(1,0);
    assert(!q.step(1,10,1));
    q.key(1,1.01);
    assert(q.step(1,10,1.02)==1 && !q.step(1,10,1.03));
    q.key(-1,1.04);
    assert(!q.step(2,10,1.05));
    q.key(-1,1.06);
    assert(!q.step(2,10,2));
    q.key(-1,2.01);
    assert(q.step(2,10,2.02)==-1);
    Address list[]={10,0,20,30,40};
    auto ok=[](size_t i) { assert(i!=1);return i!=2; };
    size_t chosen=99;
    auto take=[&](size_t i) { chosen=i; };
    assert(cycle(list,5,10,1,ok,take) && chosen==3);
    assert(cycle(list,5,10,-1,ok,take) && chosen==4);
    assert(cycle(list,5,40,1,ok,take) && chosen==0);
    assert(!cycle(list,5,11,1,ok,take));
    assert(!cycle(list,3,10,-1,ok,take));
    assert(!cycle(nullptr,4,10,1,ok,take));
    assert(!cycle(list,5,10,0,ok,take));
    assert(!cycle(list,65537,10,1,ok,take));
    std::puts("Vehicle cycling, wraparound, empty roster and stale request checks passed");
#ifdef PRAIRIE_SWITCH_SDK
    callbacks();
#endif
}
