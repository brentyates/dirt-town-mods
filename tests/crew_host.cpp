// Local only. Exercise the actual adapter and its ImGui panels on a synthetic
// CF5E roster. Neither the Mac loader nor the game is loaded by this host.
#include "../native/crew.cpp"
#include <cassert>

static uintptr_t current, fleet[6];
static int32_t owners[]={1,1,1,1,1,1};
static uint64_t world[0x26000/8], vehicles[6][0x3000/8], categories[4][3];
static int wakes;

uint32_t ml_game_build() { return ML_GAME_CF5E3BC2; }
void ml_log(const char*,...) {}
uintptr_t* ml_machines(uintptr_t,size_t* n) { *n=6; return fleet; }
uintptr_t ml_controlled(uintptr_t) { return current; }
float ml_ground(uintptr_t,float,float) { return 0; }
void ml_pose(uintptr_t m,double* p) {
    p[0]=20;
    p[1]=1;
    p[2]=m==fleet[2] ? 15 : 30;
}
void ml_forward(uintptr_t,float* p) { p[0]=p[1]=0; p[2]=1; }
float ml_yaw(uintptr_t) { return 0; }
int ml_is_walker(uintptr_t) { return 0; }
const char* ml_tr(const char* s) { return s; }
int ml_to_screen(const double*,float*) { return 0; }
int ml_screen_ray(const float*,double*,double*) { return 0; }
void ml_on_site_step(void (*)(uintptr_t)) {}
void ml_on_frame(void (*)()) {}
int ml_hook(uintptr_t,const uint8_t*,void*,void**) { abort(); }
uintptr_t ml_slide() { return 0; }
void ml_free_mouse() {}
void ml_tool_away() {}
int ml_belt(MlBelt*) { return 0; }
void ml_belt_slot(const char*,void*,int) {}
void ml_hint(const char*,const char*) {}
void* ml_icon(const char*) { return nullptr; }

int main() {
    static const char* kinds[]={"sc_d9","hauler","hauler","excavator","loader","dozer"};
    int types[]={M_OTHER,M_HAULER,M_HAULER,M_EXCAVATOR,M_LOADER,M_DOZER};
    int offsets[]={SITE_HAULERS,SITE_EXCAVATORS,SITE_LOADERS,SITE_DOZERS};
    g_site=(uintptr_t)world;
    for (int i=0;i<6;++i) {
        fleet[i]=(uintptr_t)vehicles[i];
        strcpy((char*)fleet[i]+8,kinds[i]);
        auto& m=g_mach[i];
        m.m=fleet[i];
        m.type=types[i];
        kind(m.m,m.kind);
        present[i]=true;
    }
    for (int a=0;a<4;++a) {
        categories[a][0]=(uintptr_t)&fleet[a ? a+2 : 1];
        categories[a][1]=categories[a][2]=a ? 1 : 2;
        world[offsets[a]/8]=(uintptr_t)categories[a];
    }
    memcpy((void*)(g_site+0x14bd4),owners,4);
    world[0x14bd8/8]=(uintptr_t)owners;
    world[0x14be0/8]=6;
    g_nmach=6;
    g_named=active=true;
    real_wake=[](uintptr_t) { ++wakes; };
    current=g_cur=fleet[0];
    strcpy(g_site_name,"Test");
    strcpy(g_dir,".");
    int haul=add_job(HAUL), dig=add_job(LOAD), gradeJob=add_job(GRADE);
    assert(!assign(0,gradeJob) && !assign(1,dig));
    assert(assign(1,haul) && assign(2,haul) && !assign(1,haul));
    assert(assign(3,dig) && assign(4,dig) && assign(5,gradeJob));
    assert(guard(g_site) && nd==5);
    static uint8_t records[6][IN_SIZE];
    world[SITE_INPUTS/8]=(uintptr_t)records;
    uint8_t levers[IN_SIZE]={};
    levers[0]=33;
    hold(current,levers);
    hold(fleet[1],levers);
    levers[0]=91;
    hold(fleet[2],levers);
    crewWake(g_site);
    assert(wakes==1 && !records[0][0] && records[1][0]==33 && records[2][0]==91);
    assert(!records[3][0] && !records[4][0] && !records[5][0]);
    memset(records,0,sizeof records);
    auto& j=jobs[haul];
    j.paused=RUNNING;
    work(drives[0]);
    assert(j.paused==PAUSED);
    j.st[0].set=j.st[1].set=1;
    j.st[0].x=j.st[1].x=20;
    j.st[0].z=48;
    j.st[1].z=90;
    j.st[0].yaw=j.st[1].yaw=0;
    j.paused=RUNNING;
    work(drives[0]);
    assert(drives[0].phase==TO_LOAD && drives[0].np>1);
    // A stand-in for the final game call records the levers the driver sends.
    // Share the fake class to check that a manual seat of that class is untouched.
    void* table[4]={};
    vehicles[0][0]=vehicles[1][0]=(uintptr_t)table;
    g_vts[g_nvt++]={table,[](void*,void* capture,void* in,double)->uint64_t {
        memcpy(capture,in,IN_SIZE);
        return 77;
    }};
    float manual[IN_SIZE/4]={-.35f,.25f}, received[IN_SIZE/4]={};
    auto tick=[&](int index) {
        assert(step_hook(vehicles[index],received,manual,1./60)==77);
        assert(!*((uint8_t*)vehicles[index]+MODE));
    };
    tick(0);
    assert(!memcmp(received,manual,IN_SIZE));
    for (int i=0;i<5;++i) tick(1);
    assert(received[IN_THROTTLE/4]>0 && !received[IN_BRAKE/4]);
    jobs[dig].paused=RUNNING;
    pauseAll();
    assert(j.paused==PAUSED && jobs[dig].paused==PAUSED && jobs[gradeJob].paused==STOPPED);
    tick(1);
    assert(!received[IN_THROTTLE/4] && received[IN_BRAKE/4]>0);

    ImGui::CreateContext();
    auto& io=ImGui::GetIO();
    io.DisplaySize={1280,800};
    io.IniFilename=nullptr;
    unsigned char* pixels;
    int width,height;
    io.Fonts->GetTexDataAsRGBA32(&pixels,&width,&height);
    for (int k=-1;k<nj;++k) {
        g_view=k<0 ? 0 : 2;
        g_job=k;
        ImGui::NewFrame();
        window();
        ImGui::Render();
        assert(ImGui::GetDrawData()->TotalVtxCount>0);
    }
    ImGui::DestroyContext();

    j.paused=RUNNING;
    current=fleet[1];
    g_nheld=1;
    g_held[0].m=current;
    crewWake(g_site);
    assert(wakes==2 && nd==4 && !g_nheld && driver(current)<0 && j.paused==RUNNING);
    assert(!records[1][0]);
    tick(1);
    assert(!memcmp(received,manual,IN_SIZE));
    save();
    assert(nd==4);
    owners[3]=2;
    crewWake(g_site);
    assert(wakes==3 && !nd && j.paused==STOPPED);
    owners[3]=1;
    assert(assign(2,haul));
    uint32_t guest=1;
    memcpy((void*)(g_site+WOOD_PEER),&guest,4);
    assert(!guard(g_site) && !nd);
    switch_site("Other");
    switch_site("Test");
    assert(nj==3 && !nd && jobs[0].paused==STOPPED && jobs[0].st[1].set);
    puts("Crew host passed: 5 operators, first approach, 4 panels, handoff, owner change, cold reload");
}
