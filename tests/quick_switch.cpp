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
unsigned char camera[0x300]{};
float glideSpeed,glideMinimum;
int glides=0;
bool refuse=false;
void fakeGlide(void* state,const void* eye,const void* aim,float yaw,float pitch,
               float distance,float speed,float minimum) {
    assert(state==camera+0x240 && eye==camera && aim==camera+32);
    assert(yaw==.1f && pitch==.2f && distance==9.f);
    ++glides;
    glideSpeed=speed;
    glideMinimum=minimum;
}
void checkGlide(int32_t slot,bool instant) {
    const int before=glides;
    std::memcpy(camera+8,&slot,sizeof slot);
    beginGlide(camera+0x240,camera,camera+32,.1f,.2f,9.f,25.f,.6f);
    assert(glides==before+1);
    assert(glideSpeed==(instant?0.f:25.f) && glideMinimum==(instant?0.f:.6f));
}
}
extern "C" {
int ml_hook(Address,const uint8_t*,void*,void**) { return -1; }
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
    static unsigned char world[0x14c00]{};
    const Address site=reinterpret_cast<Address>(world);
    Address begin=reinterpret_cast<Address>(owners),end=sizeof owners/sizeof owners[0];
    std::memcpy(world+0x14bd8,&begin,sizeof begin);
    std::memcpy(world+0x14be0,&end,sizeof end);
    available=[](Address,size_t i) -> int {
        assert(i!=1 && i!=2 && i!=3);
        return i!=4;
    };
    request=[](Address,size_t i) { ++entries; if (!refuse) seat=machines[i]; };
    originalGlide=reinterpret_cast<void*>(fakeGlide);
    checkGlide(0,false);
    step(site);
    frame();step(site);
    assert(seat==50 && entries==1);
    checkGlide(5,true);
    checkGlide(5,false);
    // Consecutive frame taps in both directions, one step per frame.
    pressed=ImGuiKey_LeftBracket;
    frame();step(site);assert(seat==10);
    checkGlide(0,true);
    input.ConfigMacOSXBehaviors=true;
    frame();step(site);assert(seat==60);
    step(site);
    checkGlide(6,true);
    pressed=ImGuiKey_RightBracket;
    frame();step(site);assert(seat==10 && entries==4);
    checkGlide(6,false);
    checkGlide(0,false);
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
    seat=20;step(site);
    menu=true;frame();step(site);menu=false;
    assert(seat==20 && entries==4);
    // A request made while walking expires if normal boarding wins.
    frame();seat=10;step(site);
    frame();std::memset(world+0x14be0,0,sizeof end);step(site);
    assert(entries==4);
    std::memcpy(world+0x14be0,&end,sizeof end);
    refuse=true;
    frame();step(site);assert(entries==5 && seat==10);
    checkGlide(5,false);
    refuse=false;
    frame();step(site);assert(seat==50);
    ml_mod_switched(0);
    checkGlide(5,false);
    ml_mod_switched(1);
    step(site);frame();step(site);assert(seat==60);
    seat=10;step(site);
    checkGlide(6,false);
    frame();step(site);assert(seat==50);
    step(0);
    checkGlide(5,false);
    // Walker at slot 2. Skip another owner's seat and an unavailable
    // vehicle. The next frame can switch again from the new seat.
    const int before=entries;
    seat=20;step(site);frame();step(site);
    assert(seat==50 && entries==before+1);
    checkGlide(5,true);
    frame();step(site);
    assert(seat==60 && entries==before+2);
    checkGlide(6,true);
    pressed=ImGuiKey_LeftBracket;
    seat=20;step(site);frame();step(site);
    assert(seat==10 && entries==before+3);
    checkGlide(0,true);
    // No eligible vehicles, then just one across the end of the list.
    seat=20;step(site);
    owners[0]=owners[5]=owners[6]=1;
    frame();step(site);
    assert(seat==20 && entries==before+3);
    owners[6]=0;
    refuse=true;
    frame();step(site);
    assert(seat==20 && entries==before+4);
    checkGlide(6,false);
    refuse=false;
    frame();step(site);
    assert(seat==60 && entries==before+5);
    checkGlide(6,true);
    owners[0]=owners[5]=0;
    pressed=ImGuiKey_RightBracket;
    originalGlide=nullptr;
    seat=50;
    step(site);frame();step(site);assert(seat==60 && cut.slot==-1);
    std::puts("Mac switch consecutive taps, instant camera, fallback, ownership, on-foot and menu checks passed");
}
#endif

int main() {
    using namespace prairie;
    CameraCut ticket{3,1.0};
    assert(ticket.take(3,1.01) && !ticket.take(3,1.02));
    ticket={3,1.0};
    assert(!ticket.take(4,1.02) && !ticket.take(3,1.03));
    ticket={3,1.0};
    assert(!ticket.take(3,1.4));
    ticket={3,1.0};
    assert(!ticket.take(3,.9));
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
    assert(cycle(list,5,20,1,ok,take) && chosen==3);
    assert(cycle(list,5,20,-1,ok,take) && chosen==0);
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
