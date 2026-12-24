// Local only. Exercise the actual adapter and its ImGui panels on a synthetic
// CF5E roster. Neither the Mac loader nor the game is loaded by this host.
#include "../native/crew.cpp"
#include <cassert>

static uintptr_t current, fleet[7];
static size_t rosterCount=6;
static int32_t owners[]={1,1,1,1,1,1,1};
static uint64_t world[0x26000/8], vehicles[6][0x3000/8], categories[4][3];
static int wakes;
struct VehiclePose { double x,z; float yaw; };
static VehiclePose poses[]={{110,30,0},{20,30,0},{20,15,0},{155,30,0},{170,30,0},{185,30,0},{170,35,0}};
static uintptr_t pedestrian;

uint32_t ml_game_build() { return ML_GAME_CF5E3BC2; }
void ml_log(const char*,...) {}
uintptr_t* ml_machines(uintptr_t,size_t* n) { *n=rosterCount; return fleet; }
uintptr_t ml_controlled(uintptr_t) { return current; }
static bool pilePresent=false;
static int course=0;
static bool sand=false;
static float water(uintptr_t map,uint32_t cell) {
    assert(map==g_site+G_MAP && cell<256*256);
    int x=int(cell%256)-64,z=int(cell/256)-32;
    if (course==6 && z>=55 && z<=64 && abs(x-20)<8) return 1;
    if (course==7 && z>=52 && z<60) return .4f;
    if (course==8 && z==33 && x==21) return .24f;
    if (course==9) return NAN;
    return .0f;
}
float ml_ground(uintptr_t,float x,float z) {
    if ((course==1 || course==5) && z>54 && z<(course==5 ? 83 : 73) && fabsf(x-20)<9) return .18f*sinf(z*2.5f);
    if (course==2 && z>54 && z<73 && fabsf(x-21.8f)<.33f) return -2;
    if (course==3 && z>66 && z<71) return NAN;
    if (course==4 && z>31.5f && z<35) return -3;
    return pilePresent && hypotf(x-40,z-40)<3 ? 2.f : 0.f;
}
void ml_pose(uintptr_t m,double* p) {
    int index=0;
    while (index<6 && m!=fleet[index]) ++index;
    p[0]=poses[index].x;
    p[1]=1;
    p[2]=poses[index].z;
}
float ml_yaw(uintptr_t m) {
    for(int i=0;i<6;++i) if (m==fleet[i]) return poses[i].yaw;
    return poses[6].yaw;
}
void ml_forward(uintptr_t m,float* p) { p[0]=sinf(ml_yaw(m)); p[1]=0; p[2]=cosf(ml_yaw(m)); }
int ml_is_walker(uintptr_t m) { return m==pedestrian; }
const char* ml_tr(const char* s) { return s; }
int ml_to_screen(const double*,float*) { return 0; }
int ml_screen_ray(const float*,double*,double*) { return 0; }
void ml_on_site_step(void (*)(uintptr_t)) {}
void ml_on_frame(void (*)()) {}
int ml_hook(uintptr_t,const uint8_t*,void*,void**) { abort(); }
// Supply two synthetic terrain columns to the backend's real soil reader.
// A strip of loose sand lies across the middle of the straight line.
static ApColRef column(uintptr_t,uint32_t cell,float) {
    int x=int(cell%256)-64,z=int(cell/256)-32;
    return {cell,uint32_t(sand && abs(x-20)<8 && z>44 && z<72)};
}
uintptr_t ml_slide() { return uintptr_t(column)-COL_FIND; }

static void materialSite() {
    static char materials[2][0x168]{};
    static ApCol surface[2]{};
    static uint32_t firstPage=0;
    static uintptr_t pages[8*8][3]{};
    for (auto& page:pages) page[0]=(uintptr_t)&firstPage;
    strcpy(materials[0],"dirt");
    strcpy(materials[1],"sand");
    materials[0][23]=materials[1][23]=4;
    surface[0].loose=65535;
    surface[1].materials=1;
    auto put=[](size_t off,auto value) { memcpy((void*)(g_site+off),&value,sizeof value); };
    prairie::nav::queryWater=water;
    put(G_MAP+0x800,2);
    put(G_MAP+0x7e8,uintptr_t(surface));
    put(G_MAP+0x1b0,uintptr_t(surface));
    put(G_MAP+0x110,uintptr_t(surface));
    put(G_CELL,1.f);
    put(G_W,256);
    put(G_X0,-64);
    put(G_Z0,-32);
    put(G_H,256);
    put(G_STRIDE,8);
    put(G_PTAB,uintptr_t(pages));
    put(G_PAGES,uintptr_t(surface));
    put(G_MATS,uintptr_t(materials));
    put(G_MATS+8,uintptr_t(2));
    guidance::reset();
}
void ml_free_mouse() {}
void ml_tool_away() {}
int ml_belt(MlBelt*) { return 0; }
void ml_belt_slot(const char*,void*,int) {}
void ml_hint(const char*,const char*) {}
void* ml_icon(const char*) { return nullptr; }

#include "crew_driving.hpp"

int main() {
    static const char* kinds[]={"sc_d9","hauler","hauler","excavator","loader","dozer"};
    int types[]={M_OTHER,M_HAULER,M_HAULER,M_EXCAVATOR,M_LOADER,M_DOZER};
    int offsets[]={SITE_HAULERS,SITE_EXCAVATORS,SITE_LOADERS,SITE_DOZERS};
    g_site=(uintptr_t)world;
    materialSite();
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
    jobs[haul].paused=RUNNING;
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
    {
        using namespace prairie::nav;
        auto& d=drives[0];
        auto approach=[&]() { return plan(d,20,30,0,j.st[1],0,0); };
        auto deviation=[&]() {
            float peak=0;
            for (int i=0;i<d.np;++i) peak=fmaxf(peak,fabsf(d.path[i].x-20));
            return peak;
        };
        assert(!nn && approach() && deviation()<1);
        // On level ground a slightly longer route the player traversed
        // recently should beat an equally firm and untested straight line.
        for (int z=30;z<=90;z+=2)
            guidance::tracks.sample(fleet[0],{20+std::min({6.f,(z-30)*.4f,(90-z)*.4f}),float(z)},z);
        assert(approach() && deviation()>3);
        guidance::reset();
        course=1;
        assert(approach());
        printf("Rough shortcut detour %.2f m\n",deviation());
        assert(deviation()>8);
        guidance::reset();
        course=6;
        assert(approach() && deviation()>=8);
        Way around[256];
        int wayCount=level_way(fleet[4],20,39,20,90,0,around,256,nullptr);
        assert(wayCount>1);
        for (int k=1;k<wayCount;++k) {
            auto& a=around[k-1];
            auto& b=around[k];
            for (int q=0;q<=100;++q)
                assert(dry(g_site,a.x+(b.x-a.x)*q/100,a.z+(b.z-a.z)*q/100));
        }
        course=7;
        assert(!approach() && !d.np);
        guidance::reset();
        course=0;
        assert(approach());
        course=8;
        tick(1);
        assert(!d.np && !received[0] && received[IN_BRAKE/4]);
        course=9;
        tick(1);
        assert(j.paused && !received[0]);
        course=0;
        j.paused=RUNNING;
        guidance::newDriver(1);
        guidance::reset();
        assert(!dry(g_site,-65,20) && !dry(g_site,20,224));
        assert(dry(g_site,-64,-32) && dry(g_site,191.9f,223.9f));
        puts("Water detours, flooded barrier, changing shoulder and map edges passed");
        // Extending the same ruts into the required final line-up must
        // refuse the stop, even if the rest of the journey is easy.
        course=5;
        assert(!approach() && !d.np);
        guidance::reset();
        course=2;
        bool ok=approach();
        printf("Washed shoulder %s\n",ok ? "detoured" : "refused");
        assert(ok && deviation()>2);
        course=3;
        assert(!approach() && !d.np);
        assert(!approach() && !approach() && j.paused && guidance::nav[d.idx].help);
        guidance::newDriver(d.idx);
        j.paused=RUNNING;
        course=0;
        guidance::reset();
        guidance::obstacles.insert({20,60},2);
        assert(approach() && deviation()>4);
        guidance::reset();
        assert(approach());
        course=4;
        tick(1);
        assert(d.replan && !d.np && received[IN_BRAKE/4]>0 && !received[0]);
        course=0;
        guidance::reset();
        d.phase=TO_UNLOAD;
        arrived(d);
        assert(d.phase==TO_UNLOAD && d.replan && !d.np);
        d.phase=TO_LOAD;
        d.replan=0;
        assert(approach());
        guidance::nav[d.idx]={};
        for (int i=0;i<190 && d.np;++i) tick(1);
        assert(d.replan && !d.np && received[IN_BRAKE/4]>0);
        assert(guidance::trouble.contains({20,37},guidance::clockTick));
        guidance::reset();
        assert(approach());
        sand=true;
        materialSite();
        assert(soil(20,60)>2*soil(32,60));
        assert(approach() && deviation()>=7);
        printf("Unmarked firm dirt detour around loose sand %.2f m\n",deviation());
        Way route[256];
        const int count=level_way(fleet[4],20,39,20,90,0,route,256,nullptr);
        float lateral=0;
        for (int k=0;k<count;++k) lateral=fmaxf(lateral,fabsf(route[k].x-20));
        printf("Loader passed sand at %.2f m offset\n",lateral);
        assert(count>=3 && lateral>7);
        sand=false;
        guidance::reset();
        puts("Driver checks passed: reroute, live washout, no short dump, stall memory");
    }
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
    for (uint32_t tick=1;tick<=120;++tick) {
        memcpy((void*)(g_site+0x162fc),&tick,4);
        assert(guard(g_site) && nd==1);
    }
    switch_site("Other");
    switch_site("Test");
    assert(nj==3 && !nd && jobs[0].paused==STOPPED && jobs[0].st[1].set);
    current=g_cur=fleet[0];
    assert(guard(g_site));
    pilePresent=true;
    auto panel=[](int view) {
        g_view=view;
        ImGui::NewFrame();
        window();
        ImGui::Render();
        assert(ImGui::GetDrawData()->TotalVtxCount>0);
    };
    auto click=[](double x,double z) {
        draft.clicked=true;
        draft.ray={{x,10,z},{0,-1,0}};
        survey();
    };
    draft.pile=true;
    panel(3);
    click(40,40);
    assert(!sendOrder() && nj==3);
    click(40,42);
    assert(pending() && !sendOrder() && !nd);
    draft.count=1;
    click(40,90);
    assert(pending() && !sendOrder());
    static uint64_t bucket[0x2000/8];
    uintptr_t tool=(uintptr_t)bucket;
    strcpy((char*)tool+8,"large_loader_bucket");
    bucket[CARRIER/8]=fleet[4];
    world[SITE_TOOLS/8]=(uintptr_t)&tool;
    world[SITE_TOOLS/8+1]=1;
    strcpy((char*)tool+8,"rock_claw");
    draft.replan=true;
    survey();
    assert(pending() && !sendOrder());
    strcpy((char*)tool+8,"large_loader_2_bucket");
    draft.replan=true;
    survey();
    panel(3);
    assert(!pending() && draft.loader.slot==4);
    auto candidate=draft.truck;
    float load=500;
    memcpy((void*)(candidate.machine+HAULER_PAYLOAD),&load,4);
    survey();
    assert(pending() && !sendOrder());
    load=0;
    memcpy((void*)(candidate.machine+HAULER_PAYLOAD),&load,4);
    survey();
    draft.truck.machine=999;
    assert(!sendOrder() && nj==3 && !nd);
    draft.truck=candidate;
    draft.repeat=true;
    assert(sendOrder() && nj==5 && nd==2);
    assert(partner(3)==4 && jobs[4].target==3);
    assert(jobs[3].st[0].x==54 && fabs(jobs[3].st[0].z-45.16)<.01);
    read_sticks(jobs[4]);
    assert(in_area(jobs[4],40,40) && !in_area(jobs[4],46,40));
    float ax,az;
    assert(wl_pick(jobs[4],20,20,0,&ax,&az));
    work(*assignedTo(4));
    assert(assignedTo(4)->phase==DIGGING);
    // Simulate a second simultaneous dispatch while the first pair works.
    click(15,15);
    click(15,65);
    assert(!pending() && !draft.pile && sendOrder());
    assert(nd==3 && nj==6);
    panel(0);
    auto finishTip=[&](Drive& h) {
        h.phase=TIPPING;
        h.wait=1;
        h.load0=1.2f;
        drive(h,levers);
        checkOrders();
    };
    finishTip(*assignedTo(5));
    assert(orders[5].stopped && jobs[5].paused==PAUSED && !jobs[3].paused);
    auto* truck=assignedTo(3);
    finishTip(*truck);
    assert(!orders[3].stopped && jobs[3].paused==RUNNING);
    pilePresent=false;
    assert(!wl_pick(jobs[4],20,20,0,&ax,&az));
    assignedTo(4)->wl.step=W_DONE;
    truck->load=1.2f;
    truck->phase=LOADING;
    checkOrders();
    assert(truck->go && orders[3].finish);
    finishTip(*truck);
    assert(orders[3].stopped && jobs[4].paused==PAUSED);
    int saved=add_job(HAUL),linked=add_job(LOAD);
    assert(jobs[linked].target==saved);
    save();
    assert(nj==8 && nd==3 && jobs[linked].target==saved);
    removeOrder(3);
    assert(nj==6 && nd==1 && orders[3].quick && jobs[5].target==4);
    removeOrder(3);
    assert(nj==5 && !nd && jobs[4].target==3);
    pilePresent=true;
    draft.pile=true;
    click(40,40);
    click(40,80);
    assert(sendOrder());
    current=fleet[4];
    assert(guard(g_site) && nd==1 && jobs[5].paused==PAUSED && orders[5].stopped);
    switch_site("Other");
    switch_site("Test");
    assert(!nd && nj==5 && jobs[4].target==3 && !orders[3].quick);
    ImGui::DestroyContext();
    drivingTests();
    puts("Quick orders passed: point selection, pairing, loader targets, trips, partial load, handoff, save isolation");
    puts("Crew host passed: 5 operators, first approach, 4 panels, handoff, owner change, cold reload");
}
