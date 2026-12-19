// Tiny fake seat with a kinematic stand-in. No game process, UI, or game assets.
#include "../native/playtest.mm"
#include <cassert>
#include <fstream>
namespace {
alignas(16) unsigned char siteBytes[0x16000]{},machineBytes[0x1600]{},defBytes[0xa00]{},
    axes[8*0xa0]{},poses[0xe0]{},bodies[0x180]{},input[0xe4]{};
Addr site=reinterpret_cast<Addr>(siteBytes),machine=reinterpret_cast<Addr>(machineBytes);
Addr roster[]={machine};
int owners[]={0};
double x=100,z=100,yaw=0,height=.5;
template<class T> void put(Addr dest,T value) { std::memcpy(reinterpret_cast<void*>(dest),&value,sizeof value); }
void text(Addr dest,const char* name) {
    std::memcpy(reinterpret_cast<void*>(dest),name,std::strlen(name));
    put<uint8_t>(dest+23,std::strlen(name));
}
void span(Addr dest,void* first,size_t n) {
    put(dest,reinterpret_cast<Addr>(first));
    put(dest+8,reinterpret_cast<Addr>(first)+n);
}
void move(Addr,Addr,const void* p,float dt) {
    Inputs a;
    std::memcpy(a.data(),static_cast<const unsigned char*>(p)+0x50,sizeof a);
    static unsigned presses=0;
    if (a[7]) assert(++presses==1);
    yaw-=a[1]*dt;
    x+=sin(yaw)*dt*a[0];
    z+=cos(yaw)*dt*a[0];
    height+=a[4]*dt;
    put(reinterpret_cast<Addr>(poses)+0xc0,m800::Point{x,height,z});
}
}
uintptr_t* ml_machines(uintptr_t,size_t* n) { *n=1; return roster; }
uintptr_t ml_controlled(uintptr_t) { return machine; }
int ml_is_walker(uintptr_t) { return 0; }
float ml_ground(uintptr_t,float,float) { return 0; }
void ml_pose(uintptr_t,double out[3]) { out[0]=x; out[1]=1; out[2]=z; }
float ml_yaw(uintptr_t) { return yaw; }

ImGuiIO& ImGui::GetIO() { std::abort(); }
int ml_screen_ray(const float*,double*,double*) { return 0; }

int main(int argc,char** argv) {
    assert(argc==2 && openChannel(argv[1]));
    std::ofstream(std::string(argv[1])+"/pid")<<getpid();
    auto def=reinterpret_cast<Addr>(defBytes);

    put(site+0x2a28,prairie::TerrainBounds{0,0,1024,1024});
    put(site+0x37b4,.25f);
    span(site+0x14598,owners,sizeof owners);
    for (auto id:{"sc_r30","sc_breaker800","sc_pb600","sc_d9","sc_line14","sc_t320","sc_ps14"}) {
        std::string name=std::string("delivered_")+id;
        static_assert(sizeof name==24);
        std::memcpy(machineBytes+8,&name,sizeof name);
        assert(identify(site,machine) && s.vehicle==id);
    }
    text(machine+8,"delivered_sc_r30");
    owners[0]=1;
    assert(!identify(site,machine));
    owners[0]=0;
    put(machine+0x12e8,def);
    put<uint8_t>(machine+0xca4,2);
    put<float>(machine+0xab4,.34f);
    span(machine+0x12f8,poses,sizeof poses);
    span(def+0x18,bodies,sizeof bodies);
    text(reinterpret_cast<Addr>(bodies),"box");
    span(def+0x7c0,axes,sizeof axes);
    const char* labels[]={"travel","steering","brake","test_toggle","lift","curl","rake","test_press"};
    for (int i=0;i<8;i++) text(reinterpret_cast<Addr>(axes)+i*0xa0,labels[i]);
    axes[2*0xa0+0x30]=axes[3*0xa0+0x9c]=axes[7*0xa0+0x31]=1;
    enabled=true;
    original=move;
    for (int i=0;i<1600;i++) {
        vehicle(machine,0,input,1.f/60);
        put(site+0x15bd4,i+1);
        siteStep(site);
        service(true,true,false);
        usleep(16667);
    }
}
