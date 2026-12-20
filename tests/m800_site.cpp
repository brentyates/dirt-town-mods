// Synthetic memory layout only. On Apple Silicon also run the loader entry
// points against this process and a stub loader, without opening Dirt Town.
#include "../native/m800_site.hpp"
#include "../native/m800_ground.hpp"
#include "../native/blade_grade.hpp"
#include <cassert>
#include <cstdio>
#include <iostream>
#include <string>
#include <vector>
#if defined(__APPLE__) && defined(__arm64__)
#include "../native/m800_monitor.cpp"
#include <cstdarg>
static void (*callback)(uintptr_t);
static uintptr_t current;
static unsigned char received[0xe4];
static bool fallback(Address,const char*,size_t,double*,uint8_t*) { return false; }
static void seatInput(Address,const void* p) { std::memcpy(received,p,sizeof received); }
extern "C" uintptr_t ml_slide() { return 0; }
extern "C" int ml_hook(uintptr_t target,const uint8_t*,void* handler,void** out) {
    if (target==0x10017c008 && handler==reinterpret_cast<void*>(lever))
        *out=reinterpret_cast<void*>(fallback);
    else if (target==0x10015c660 && handler==reinterpret_cast<void*>(mix))
        *out=reinterpret_cast<void*>(seatInput);
    else return -1;
    return 0;
}
static std::vector<std::string> messages;
static int testTerrain=-1;
extern "C" float ml_ground(uintptr_t,float x,float z) {
#ifdef PRAIRIE_PUSH
    if (testTerrain==8) {
        std::cout<<"ground "<<x<<' '<<z<<std::endl;
        float height;
        if (!(std::cin>>height)) std::abort();
        return height;
    }
#endif
    if (testTerrain==7) {
        // A 10% climb with a short hump, depression and smaller washboard.
        const auto tri=[z](float at,float half){return std::max(0.f,1-std::abs(z-at)/half);};
        return 10+.1f*z+.105f*tri(5,.75f)-.14f*tri(12,.9f)+.060f*tri(18,.55f);
    }
    if (testTerrain<0) return x*.125f+z*.25f;
    if (testTerrain==5 || testTerrain==6) {
        const bool bank=testTerrain==5?x>1:x< -1;
        return bank && z>.5f ? 10.38f : 10.08f;
    }
    if (testTerrain==1) return 10.08f;
    if (testTerrain==2) return 9.88f;
    if (testTerrain==3 && x>1 && z>.5f) return 10.30f;
    if (testTerrain==4 && x< -1 && z>.5f) return 10.30f;
    return 10.f;
}
extern "C" void ml_log(const char* format, ...) {
    char line[1024];
    va_list args;
    va_start(args,format);
    vsnprintf(line,sizeof line,format,args);
    va_end(args);
    messages.emplace_back(line);
}
static std::vector<uintptr_t> roster;
extern "C" uintptr_t* ml_machines(uintptr_t,size_t* n) {
    *n=roster.size();
    return roster.data();
}
extern "C" uintptr_t ml_controlled(uintptr_t) { return current; }
extern "C" void ml_on_site_step(void (*fn)(uintptr_t)) { callback=fn; }
#endif

using namespace m800;
using namespace m800::site;
struct Buffer {
    std::vector<unsigned char> bytes;
    explicit Buffer(size_t n):bytes(n) {}
    Address addr() const { return reinterpret_cast<Address>(bytes.data()); }
    template<class T> void put(size_t i,T v) {
        assert(i+sizeof v<=bytes.size());
        std::memcpy(bytes.data()+i,&v,sizeof v);
    }
    void rows(size_t i,const Buffer& b,size_t stride) {
        assert(b.bytes.size()%stride==0);
        put(i,b.addr());
        put(i+8,b.bytes.size()/stride);
    }
    void name(size_t i,const char* s) {
        const auto len=std::strlen(s);
        if (len<=22) {
            std::memcpy(bytes.data()+i,s,len);
            bytes.at(i+23)=len;
        } else {
            put(i,s);
            put(i+8,len);
            bytes.at(i+23)=0x80;
        }
    }
};

static void surveyTests() {
    using prairie::BladeGrade;
    for (double half:{1.5,1.596,2.135,2.188}) {
        prairie::Edge e{{2,10,-3},{.8f,0,.6f},{0,0,1},half,false};
        BladeGrade result{};
        int n=0;
        auto height=[&](float x,float z,float* h) {
            ++n;
            *h=10+.04f*(x-2)+.1f*(z+3);
            return true;
        };
        assert(prairie::survey(e,0,height,{},result) && n==9);
        assert(std::abs(result.centre()-10)<1e-5 && !result.rough);
        assert(std::abs(result.rise()-2*half*.092)<1e-5);
        e.centre.y+=1;
        auto seam=[&](float x,float z,float* h) {
            height(x,z,h);
            if (x==2) *h+=1.5;
            return true;
        };
        auto previous=result;
        assert(prairie::survey(e,0,seam,previous,result) && result.rough);
        assert(std::abs(result.centre()-10)<.005 && std::abs(result.rise()-previous.rise())<1e-5);
        auto jump=[](float x,float,float* h){*h=x>2?11:10;return true;};
        previous=result;
        assert(prairie::survey(e,0,jump,previous,result));
        assert(std::abs(result.tips[1].y-previous.tips[1].y)<=.01001);
        assert(prairie::survey(e,3,jump,previous,result) && result.tips[1].y>10.97);
        assert(!prairie::survey(e,0,[](float,float,float* h){*h=NAN;return true;},{},result));
        assert(!prairie::survey(e,0,[](float x,float,float*){return x!=2;},{},result));
        assert(!prairie::survey(e,8,height,{},result));
        e.trencher=true;
        assert(!prairie::survey(e,0,height,{},result));
    }
    std::cout<<"Nine-point stick fit, tip steps and invalid surveys passed\n";
}

static void smoothTests() {
    for (double half:{1.5,1.596,2.135,2.188}) {
        for (double slope:{-.25,0.,.25}) {
            prairie::Edge edge{{0,10,0},{.8f,0,.6f},{0,0,1},half,false};
            int calls=0;
            double bump=0,dist=0,ditch=0;
            auto soil=[&](double x,double z) {
                ++calls;
                const double d=z-.75*x;
                return 10+slope*z+.04*x+(std::abs(d-dist)<.02?bump:0)+(x>1?ditch:0);
            };
            prairie::Surface surface{};
            double lift=0,cross=0;
            auto sample=[&] {
                prairie::Profile p{};
                return prairie::profile(edge,soil,p) && prairie::smooth(edge,p,soil,surface,lift,cross);
            };
            const double want=-2*half*(.8*.04+.6*slope);
            assert(sample() && calls==21 && std::abs(lift)<1e-6 && std::abs(cross-want)<1e-6);
            // Hydraulic movement changes clearance, not the anchored goal.
            bump=-.4;
            edge.centre.y+=.12;
            assert(sample() && calls==30 && std::abs(lift+.12)<1e-6);
            edge.centre.y=10;
            for (int i=-3;i<=3;++i) {
                surface={};
                dist=i;
                bump=.30;
                assert(sample() && std::abs(lift-(i==0?.22:0))<1e-6 && std::abs(cross-want)<1e-6);
                surface={};
                bump=-.35;
                assert(sample() && std::abs(lift-(i==0?-.17:0))<1e-6);
            }
            surface={};
            bump=0;
            ditch=-1.5;
            assert(sample() && std::abs(lift)<1e-6 && std::abs(cross+2*half*.6*slope)<1e-6);
            surface={};
            ditch=0;
            dist=2;
            bump=NAN;
            assert(!sample());
            bump=0;
            assert(sample());
            edge.centre.z=2;
            assert(!sample());
        }
    }
    std::cout<<"Terrain straightedge, angled banks, humps, dips and sample loss passed\n";
}

#ifdef PRAIRIE_LUA
#include "fleet_link.hpp"
int main(int argc,char** argv) {
    assert(argc==8);
#else
int main() {
#endif
    surveyTests();
    smoothTests();
    {
        GroundGap gaps{};
        Axis side{1,0,0},fwd{0,0,1};
        int samples=0;
        auto sample=[&](auto ground,Point p=Point{0,.5,0}) {
            return measureHead(p,side,fwd,fwd,{-20,-20,40,40},.5f,ground,gaps);
        };
        assert(sample([&](double x,double z) {
            ++samples;
            return z>.6 ? .4 : x< -1.2 && z<0 ? .18 : 0.;
        }));
        assert(samples==20 && std::abs(gaps.teeth-.05)<1e-6 &&
               std::abs(gaps.shoes+.141)<1e-6 && std::abs(gaps.ahead+.35)<1e-6);
        assert(sample([](double x,double z){return x>1.39 && std::abs(z)<.1 ? .16 : 0.;}));
        assert(std::abs(gaps.shoes+.121)<1e-6);
        assert(!sample([](double,double){return NAN;}));
        assert(!sample([](double,double){return 0.;},{9,.5,0}));
        fwd={0,.28f,.96f};
        assert(sample([](double,double z){return z*.28/.96;}));
        assert(std::abs(gaps.teeth-gaps.ahead)<1e-6);
        side=fwd;
        assert(!sample([](double,double){return 0.;}));
    }
    Buffer world(0x17000), machine(0x3000), def(0x1000), bodies(0x360), ids(0x200);
    Buffer joints(0x1e0), rates(16), controls(0x1c0), levers(128), loads(3*128), wood(2*0x2e0);
    constexpr Body drum=0x81000017, trunk=0x2200000a;
    machine.name(8,"delivered_sc_breaker800");
    machine.put(0x1d70,def.addr());
    machine.bytes[0xcd4]=2;
    def.rows(0x18,bodies,0x1b0);
    def.rows(0x30,joints,0xf0);
    def.rows(0xc90,controls,0xe0);
    bodies.name(0,"drum");
    bodies.name(0x1b0,"carrier");
    joints.name(0,"lift");
    joints.name(0xf0,"shaft.flex");
    controls.name(0,"mulch");
    controls.name(0xe0,"lift");
    controls.put(0xb0,7);
    machine.rows(0x1d80,ids,0x100);
    ids.put(0,drum);
    machine.rows(0x2900,rates,8);
    rates.put(8,-330.);
    machine.put(0x1e50,levers.addr());
    levers.put(28,1.f);
    world.put(0x162fc,17u);
    world.rows(0x56c0,loads,128);
    world.rows(0xffc0,wood,0x2e0);
    wood.put(0x2c4,trunk+1);
    wood.put(0x2e0+0x2c4,trunk);
    wood.bytes[0x2e0+0xe0]=1;
    wood.put(0x2e0+0xf4,.625f);
    Load row{};
    row.source=drum+1;
    row.target=trunk;
    row.at={2.,3.,4.};
    row.impulse=900;
    row.normal_y=1;
    loads.put(0,row); // frame
    row.source=drum;
    row.target=trunk-0x1000000; // old generation
    loads.put(128,row);
    row.target=trunk;
    row.impulse=12;
    row.normal_y=.2f;
    loads.put(256,row);
    unsigned reads=0;
    bool rollover=false;
    View view([&](Address a,void* out,size_t n) {
        std::memcpy(out,reinterpret_cast<void*>(a),n);
        if (rollover && a==world.addr()+0x162fc && ++reads==1) world.put(0x162fc,18u);
        return true;
    });
    auto sample=[&] { return view.observe(world.addr(),machine.addr()); };
    // The moving edge may be angled relative to travel. Use its physical
    // origin and orientation, with the chassis supplying the advance axis.
    for (bool ps : {true,false}) {
        machine.name(8,ps?"delivered_sc_ps14":"delivered_sc_line14");
        bodies.name(0,ps?"bowl":"board");
        bodies.name(0x1b0,ps?"tractor":"spine");
        ids.put(0xc0,Point{4,5,6});
        ids.put(0x80,Axis{.8f,0,.6f});
        ids.put(0x100+0xa0,Axis{0,0,1});
        prairie::Edge edge{};
        prairie::Profile data{};
        assert(view.edge(machine.addr(),edge) && edge.scraper==ps);
        assert(prairie::profile(edge,[](double x,double z){return x*.125+z*.25;},data));
        assert(data.clearance[1]==3.);
        const double delta=(ps?1.5:2.135)*.25;
        assert(std::abs(data.clearance[0]-(3-delta))<1e-5);
        assert(std::abs(data.clearance[2]-(3+delta))<1e-5);
        assert(std::abs(data.ahead[0]-.25)<1e-6 && std::abs(data.behind[2]+.25)<1e-6);
        assert(!prairie::profile(edge,[](double,double){return NAN;},data));
        edge.left={};
        assert(!prairie::profile(edge,[](double,double){return 1;},data));
    }
    machine.name(8,"delivered_sc_breaker800");
    bodies.name(0,"drum");
    bodies.name(0x1b0,"carrier");
    std::cout<<"PS14 and G14 native terrain profile checks passed\n";
    auto s=sample();
    assert(s.stage==Stage::standing && s.index==1 && s.target==trunk && s.torn==.625f);
    assert(!cuttingImpulse(s));
    assert(s.powered() && s.speed==-330 && s.drum==drum && !bearing(s.hit));
    assert(view.observe(world.addr(),0).stage==Stage::idle);
    machine.name(8,"delivered_sc_g14");
    assert(sample().stage==Stage::idle);
    machine.name(8,"delivered_sc_breaker800");
    rates.put(8,90.);
    assert(!sample().powered());
    rates.put(8,330.);
    levers.put(28,0.f);
    assert(!sample().powered());
    levers.put(28,1.f);
    machine.bytes[0xcd4]=0;
    assert(!sample().powered());
    machine.bytes[0xcd4]=2;
    controls.put(0xb0,-1);
    assert(sample().stage==Stage::unavailable);
    controls.put(0xb0,7);
    joints.name(0,"shaft.flex");
    assert(sample().stage==Stage::unavailable);
    joints.name(0,"lift");
    wood.bytes[0x2e0+0xe0]=0;
    assert(sample().stage==Stage::felled);
    assert(cuttingImpulse(sample())==12.f);
    wood.bytes[0x2e0+0xe1]=1;
    assert(sample().stage==Stage::log);
    row.impulse=0;
    loads.put(256,row);
    assert(sample().stage==Stage::clear);
    row.impulse=10;
    row.normal_y=.75f;
    loads.put(256,row);
    row.normal_y=.1f;
    row.impulse=500;
    loads.put(128,row);
    assert(bearing(sample().hit)==7.5f);
    // Carry the resolved load through the fracture calculation. Only this
    // fixture supplies authority, a known solve, permission and piece pose.
    const auto observed=sample();
    Stem slots[2]{};
    slots[observed.index]={observed.target,observed.stage==Stage::log,true,
                           {2,0,4},{0,1,0},0,8};
    bool split=false;
    Sample solved{&split,17,17,true,observed.powered(),"delivered_sc_breaker800","drum",
                  observed.drum,float(observed.speed),1.f,&observed.hit,1,slots,2};
    Cutter cutter;
    assert(cutter.step(solved,[](void* context,size_t index,float lo,float hi) {
        assert(index==1 && lo==2.25f && hi==3.75f);
        *static_cast<bool*>(context)=true;
    },nullptr));
    assert(split);
    row.target=trunk+1;
    loads.put(128,row);
    assert(sample().stage==Stage::ambiguous);
    assert(!cuttingImpulse(sample()));
    row.target=invalid;
    loads.put(128,row);
    world.put(0x56c8,size_t(65537));
    assert(sample().stage==Stage::unavailable);
    world.rows(0x56c0,loads,128);
    rollover=true;
    assert(sample().stage==Stage::unavailable);
    rollover=false;
    assert(sample().stage==Stage::log);
#if defined(__APPLE__) && defined(__arm64__)
    ml_mod_start(nullptr);
    assert(!callback); // the test executable has a different UUID
    struct { mach_header_64 h; uuid_command u; } image{};
    image.h.magic=MH_MAGIC_64;
    image.h.cputype=CPU_TYPE_ARM64;
    image.h.filetype=MH_EXECUTE;
    image.h.ncmds=1;
    image.h.sizeofcmds=sizeof image.u;
    image.u={LC_UUID,sizeof image.u,{0xcf,0x5e,0x3b,0xc2,0xda,0x54,0x39,0xd5,
                                           0x80,0x1c,0x3f,0xd6,0xc0,0x6c,0x0f,0xcb}};
    const auto* game=reinterpret_cast<const mach_header*>(&image.h);
    auto library=image.h;
    library.filetype=MH_DYLIB;
    auto headers=[&](unsigned i) {
        return i==0 ? reinterpret_cast<const mach_header*>(&library) : game;
    };
    auto slides=[](unsigned i) { return i*0x1000u; };
    assert(!findGame(1,0,headers,slides));
    assert(!findGame(2,0,headers,slides));
    assert(findGame(2,0x1000,headers,slides)==game);
    image.u.uuid[15]^=1;
    assert(!findGame(2,0x1000,headers,slides));
    image.u.uuid[15]^=1;
    start(findGame(2,0x1000,headers,slides));
    assert(callback);
    current=machine.addr();
    {
        Buffer parts(3*0x1b0),poses(3*0x100),ctx(16);
        parts.name(0,"drum");
        parts.name(0x1b0,"carrier");
        parts.name(0x360,"head");
        poses.put(0,drum);
        poses.put(0x100+0xa0,Axis{0,0,1});
        poses.put(0x200+0xc0,Point{0,10.5,0});
        poses.put(0x200+0x80,Axis{1,0,0});
        poses.put(0x200+0xa0,Axis{0,0,1});
        def.rows(0x18,parts,0x1b0);
        machine.rows(0x1d80,poses,0x100);
        ctx.put(8,machine.addr());
        world.put(0x2a10,prairie::TerrainBounds{-128,-128,256,256});
        world.put(0x37a4,.25f);
        testTerrain=3;
        callback(world.addr());
        auto read=[&](const char* key) {
            double d;
            uint8_t toggle;
            return lever(ctx.addr(),key,7,&d,&toggle) ? d : -999.;
        };
        assert(read("pf_m800")==13 && read("pf_live")==0 && read("pf_seat")==0);
        assert(std::abs(read("pf_mtip")-.05)<1e-5 && std::abs(read("pf_mski")-.039)<1e-5);
        assert(std::abs(read("pf_mfwd")+.25)<1e-5);
        levers.put(28,0.f);
        callback(world.addr());
        assert(read("pf_m800")==-999 && read("pf_mtip")==-999);
        levers.put(28,1.f);
        def.rows(0x18,bodies,0x1b0);
        machine.rows(0x1d80,ids,0x100);
        testTerrain=-1;
    }
    callback(world.addr());
    assert(messages.back().find("stage=log")!=std::string::npos);
    assert(messages.back().find("bearing=7.500")!=std::string::npos);
    Buffer roster(16),owners(8);
    roster.put(0,machine.addr());
    world.rows(0x14760,roster,8);
    world.rows(0x14bd8,owners,4);
    assert(view.soleDriver(world.addr(),machine.addr()));
    // Flower Hill had script contacts but no corresponding wood load.
    Buffer contacts(2*sizeof(Contact));
    Contact hit{};
    hit.source=drum;
    hit.target=trunk;
    hit.at={38.84,9.65,158.5};
    hit.normal.y=.631f;
    hit.impulse={-3,4,0};
    contacts.put(0,hit);
    world.rows(0x5768,contacts,sizeof(Contact));
    world.put(0x56c8,size_t(0));
    struct FakeQueue {
        WoodLoad* data;
        size_t n,cap;
        size_t size() const {return n;}
        bool empty() const {return !n;}
        void clear() { n=0; }
        WoodLoad& front() { return data[0]; }
    };
    WoodLoad storage{};
    auto* queue=new(machine.bytes.data()+0xf30) FakeQueue{&storage,0,1};
    appendWood=[](Address a,const WoodLoad* row) {
        auto& q=*reinterpret_cast<FakeQueue*>(a);
        assert(q.n<q.cap);
        q.data[q.n++]=*row;
    };
    auto next=[&] {
        static uint32_t t=18;
        world.put(0x162fc,++t);
        callback(world.addr());
    };
    next();
    assert(queue->size()==1 && queue->front().target==trunk &&
           queue->front().force==300 && queue->front().at.x==38.84);
    next();
    assert(queue->size()==1);
    queue->clear();
    callback(world.addr()); // repeat of the same tick
    assert(queue->empty());
    contacts.put(sizeof(Contact),hit);
    next();
    assert(queue->size()==1 && queue->front().force==300);
    queue->clear();
    hit.at.x+=.18;
    contacts.put(sizeof(Contact),hit);
    next();
    assert(queue->size()==1 && queue->front().force==600);
    queue->clear();
    hit.at.x+=1;
    contacts.put(sizeof(Contact),hit);
    next();
    assert(queue->size()==1 && queue->front().force==300);
    queue->clear();
    {
        Buffer input(0xe4);
        auto chew=[&](float travel,float steer,float brake,float lift) {
            road={};
            road.machine=machine.addr();
            road.feeding=12;
            input.put(0x50,travel);
            input.put(0x54,steer);
            input.put(0x58,brake);
            input.put(0x60,lift);
            mix(machine.addr(),input.bytes.data());
            float sent;
            std::memcpy(&sent,received+0x50,4);
            assert(!std::memcmp(received+0x54,input.bytes.data()+0x54,0x90));
            return sent;
        };
        assert(chew(1,0,0,0)==.28f && chew(.15f,0,0,0)==.15f);
        assert(chew(-1,0,0,0)==-1 && chew(1,1,0,0)==1 && chew(1,0,1,0)==1 && chew(1,0,0,1)==1);
        road={};
    }
    hit.target=trunk+1;
    contacts.put(sizeof(Contact),hit);
    next();
    assert(queue->empty() && sample().stage==Stage::ambiguous);
    hit.target=trunk;
    hit.impulse.z=NAN;
    contacts.put(sizeof(Contact),hit);
    next();
    assert(queue->empty() && sample().stage==Stage::unavailable);
    contacts.put(sizeof(Contact),Contact{});
    owners.put(4,1);
    next();
    assert(queue->empty());
    owners.put(4,0);
    hit.impulse={-3000,0,0};
    contacts.put(0,hit);
    next();
    assert(queue->size()==1 && std::abs(queue->front().force-106666.67f)<.1f);
    appendWood=nullptr;
    world.put(0x5770,size_t(0));
    world.rows(0x56c0,loads,128);
    world.put(0x162fc,17u);
    callback(world.addr());
    owners.put(4,1);
    assert(!view.soleDriver(world.addr(),machine.addr()));
    owners.put(4,0);
    auto count=messages.size();
    callback(world.addr());
    ml_mod_switched(0);
    wood.bytes[0x2e0+0xe1]=0;
    callback(world.addr());
    assert(messages.size()==count);
    ml_mod_switched(1);
    callback(world.addr());
    assert(messages.back().find("fallen-with-crown")!=std::string::npos);
    wood.bytes[0x2e0+0xe0]=1;
    callback(world.addr());
    assert(messages.back().find("stage=standing")!=std::string::npos);
    assert(messages.back().find("torn=0.625")!=std::string::npos);
    machine.name(8,"delivered_sc_ps14");
    bodies.name(0,"bowl");
    bodies.name(0x1b0,"tractor");
    world.put(0x162fc,60u);
    callback(world.addr());
    assert(messages.back().find("PS14 tick=60 clearance_LCR=2.625,3.000,3.375")!=std::string::npos);
    Buffer context(24),seat(0xe4);
    context.put(8,machine.addr());
    controls.name(0,"travel");
    def.name(0xd90,"speed");
    def.bytes[0xdb0]=1;
    seat.put(0x50,1.f);
    seat.put(0x54,-.7f);
    auto request=[&](const char* key) {
        double d=0;
        uint8_t toggle=1;
        if (!lever(context.addr(),key,std::strlen(key),&d,&toggle)) return -999.;
        assert(toggle==0);
        return d;
    };
    auto run=[&](unsigned tick) {
        world.put(0x162fc,tick);
        callback(world.addr());
        mix(machine.addr(),seat.bytes.data());
        float v,w;
        std::memcpy(&v,received+0x50,4);
        std::memcpy(&w,received+0x54,4);
        assert(w==-.7f);
        return v;
    };
    // Keep the measurement inside the selected site callback. A change
    // to the group or Level before the script reads it invalidates the pair.
    {
        static int queries=0;
        Buffer marks(3*24);
        world.rows(0x1510+32*3,marks,24);
        machine.bytes[0x5e4]=1;
        machine.put(0x5f0,3);
        surveyHeight=[](Address,int group,float x,float z,float* h,float* dx,float* dz) {
            assert(group==3 && !dx && !dz);
            ++queries;
            *h=5.125f+.125f*(x-4)+.25f*(z-6);
            return true;
        };
        callback(world.addr());
        assert(queries==9 && request("pf_gdon")==31);
        assert(std::abs(request("pf_gdel")-.125)<1e-6);
        assert(std::abs(request("pf_gdbk")+.75)<1e-6);
        machine.put(0x600,-.02f);
        assert(std::abs(request("pf_gdel")-.105)<1e-6);
        machine.put(0x5f0,4);
        assert(request("pf_gdon")==0 && request("pf_gdel")==-999);
        callback(world.addr());
        assert(queries==9);
        machine.put(0x5f0,3);
        machine.bytes[0x5ec]=1;
        callback(world.addr());
        assert(queries==9 && request("pf_gdon")==0);
        machine.bytes[0x5ec]=machine.bytes[0x5e4]=0;
        machine.put(0x600,0.f);
        surveyHeight=nullptr;
    }
    for (bool ps : {true,false}) {
        machine.name(8,ps?"delivered_sc_ps14":"delivered_sc_line14");
        bodies.name(0,ps?"bowl":"board");
        bodies.name(0x1b0,ps?"tractor":"spine");
        assert(run(80)==1 && request("pf_live")==23 && request("pf_seat")==23);
        assert(request("pf_d9on")==0 && request("pf_dr05")==-999);
        assert(request("pf_map2")==3 && request("pf_map4")==.25 && request("pf_map9")==-.25);
        assert(request("pf_go05")==5 && run(81)==.25f && request("pf_foot")==1);
        assert(run(82)==1); // consumed once
        assert(request("pf_go00")==0);
        seat.put(0x50,-1.f);
        assert(run(83)==-1);
        seat.put(0x50,1.f);
        assert(request("pf_go00")==0 && run(86)==1); // stale cap
        context.put(8,Address(1));
        assert(request("pf_live")==-999);
        context.put(8,machine.addr());
        assert(request("pf_go21")==-999 && request("unknown")==-999);
        assert(request("pf_go00")==0);
        ml_mod_switched(0);
        assert(run(87)==1 && request("pf_live")==-999);
        ml_mod_switched(1);
        assert(run(88)==1);
    }
    // G14 work range. No steering change on analogue input, after
    // release, across skipped ticks, in reverse or under braking.
    Buffer wheelAxes(0x2a0);
    wheelAxes.name(0,"travel");
    wheelAxes.name(0xe0,"steering");
    wheelAxes.name(0x1c0,"brake");
    def.rows(0xc90,wheelAxes,0xe0);
    assert(run(89)==1 && request("pf_sw00")==-999 && request("pf_sw51")==-999);
    unsigned turnTick=89;
    auto turn=[&](float x,float gas=1,float brake=0) {
        assert(request("pf_sw08")==8);
        seat.put(0x50,gas);
        seat.put(0x54,x);
        seat.put(0x58,brake);
        world.put(0x162fc,++turnTick);
        callback(world.addr());
        mix(machine.addr(),seat.bytes.data());
        float sent;
        std::memcpy(&sent,received+0x54,4);
        return sent;
    };
    assert(turn(1)<.4f);
    assert(turn(1)>.4f);
    assert(turn(-1)<0);
    assert(turn(0)==0 && turn(.7f)==.7f);
    assert(turn(1,-1)==1 && turn(1,1,1)==1);
    for (int i=0;i<10;++i) turn(1);
    assert(turn(1)==1);
    ++turnTick;
    assert(turn(-1)==-1);
    wheelAxes.name(0xe0,"lift");
    assert(turn(1)==1 && request("pf_sw08")==-999);
    seat.put(0x54,-.7f);
    def.rows(0xc90,controls,0xe0);
    world.put(0x2a10,prairie::TerrainBounds{-128,-128,256,256});
    world.put(0x37a4,.25f);
    machine.name(8,"delivered_sc_pb600");
    bodies.name(0,"blade");
    bodies.name(0x1b0,"carrier");
    ids.put(0xc0,Point{4,2.05,6});
    assert(run(94)==1 && request("pf_live")==0 && request("pf_smon")==29);
    assert(run(95)==1 && request("pf_smon")==30 && request("pf_seat")==0);
    assert(std::abs(request("pf_smel")+.05)<1e-5);
    assert(std::abs(request("pf_smbk")+2*1.596*.25)<1e-5);
    world.put(0x2a10,prairie::TerrainBounds{0,0,32,32});
    assert(run(96)==1 && request("pf_smon")==29 && request("pf_smel")==-999);
    world.put(0x2a10,prairie::TerrainBounds{-128,-128,256,256});
    assert(run(98)==1 && request("pf_smel")==-999 && request("pf_smon")==29);
    ids.put(0xc0,Point{4,5,6});
    machine.name(8,"delivered_sc_t320");
    bodies.name(0,"bar");
    bodies.name(0x1b0,"carrier");
    ids.put(0x100+0xc0,Point{0,0,0});
    ids.put(0x100+0x80,Axis{1,0,0});
    assert(run(99)==1 && request("pf_live")==23 && request("pf_tlip")==5);
    assert(request("pf_smon")==-999);
    assert(request("pf_seat")==0 && request("pf_d9on")==0 && request("pf_go00")==-999);
    assert(std::abs(request("pf_map1")-2.9375)<1e-5);
    assert(request("pf_map5")==.25 && request("pf_map8")==-.25);
    seat.put(0x50,-1.f);
    assert(run(100)==-1);
    seat.put(0x50,1.f);
    machine.name(8,"delivered_sc_d9");
    bodies.name(0,"blade");
    bodies.name(0x1b0,"tractor");
    assert(run(101)==1 && request("pf_live")==23 && request("pf_seat")==0);
    assert(request("pf_tlip")==-999);
    assert(request("pf_go00")==-999 && run(102)==1);
    assert(std::abs(request("pf_map1")-(3-2.188*.25))<.00001);
    assert(std::abs(request("pf_map3")-(3+2.188*.25))<.00001);
    std::cout<<"Fleet terrain bridge and throttle pass-through checks passed\n";
    assert(request("pf_d9on")==0);
    Buffer axes(0x2a0), filter(0x30);
    axes.name(0,"travel");
    axes.name(0xe0,"steering");
    axes.name(0x1c0,"brake");
    axes.put(0x190,1);
    filter.name(0,"mixer");
    filter.put(0x20,1);
    def.rows(0xc90,axes,0xe0);
    def.rows(0xdb8,filter,0x30);
    unsigned seq=102;
    auto drive=[&](float gas,float steer=0,float brake=0) {
        seat.put(0x50,gas);
        seat.put(0x54,steer);
        seat.put(0x58,brake);
        world.put(0x162fc,++seq);
        callback(world.addr());
        mix(machine.addr(),seat.bytes.data());
    };
    auto untouched=[&]() { return !std::memcmp(received,seat.bytes.data(),sizeof received); };
#ifdef PRAIRIE_PUSH
    // Use the plugin's site callback, one-tick trim and sampled lever values
    // on the moving blade. The parent supplies each retail height query.
    machine.put(0x1e68,.1f);
    machine.put(0x1e6c,.08f);
    testTerrain=8;
    std::cout.precision(17);
    std::cout<<"ready"<<std::endl;
    int steps;
    Point lip;
    Axis left,forward;
    while (std::cin>>steps>>lip.x>>lip.y>>lip.z>>left.x>>left.y>>left.z
                   >>forward.x>>forward.y>>forward.z) {
        if (steps) {
            assert(steps>=-11 && steps<=11);
            char key[8];
            std::snprintf(key,sizeof key,"pf_d%c%02d",steps>0?'l':'r',std::abs(steps));
            assert(request(key)==std::abs(steps));
        }
        ids.put(0xc0,lip);
        ids.put(0x80,left);
        ids.put(0x100+0xa0,forward);
        drive(1);
        assert(request("pf_live")==23 && request("pf_d9on")==4);
        float throttle,steer;
        std::memcpy(&throttle,received+0x50,4);
        std::memcpy(&steer,received+0x54,4);
        std::cout<<"seat "<<throttle<<' '<<steer<<' '<<request("pf_d9th")<<' '<<request("pf_d9tc");
        for (char i='1';i<='9';++i) {
            char key[]="pf_map1";
            key[6]=i;
            std::cout<<' '<<request(key);
        }
        std::cout<<std::endl;
    }
    return std::cin.eof()?0:1;
#endif
    for (float dead:{0.f,.08f,.25f}) {
        machine.put(0x1e6c,dead);
        machine.put(0x1e68,.1f);
        for (float gas:{1.f,.65f,-1.f,-.8f}) for (int side:{1,-1}) {
            drive(gas);
            assert(untouched() && request("pf_d9on")==4);
            for (int level=1;level<=11;++level) {
                char key[8];
                std::snprintf(key,sizeof key,"pf_d%c%02d",side==1?'l':'r',level);
                assert(request(key)==level && request(key)==-999);
                drive(gas);
                assert(request("pf_d9th")==gas && request("pf_d9st")==0);
                assert(request("pf_d9tc")==side*level*5);
                // Forward model of the game mixer on the delivered seat copy.
                float p,q;
                std::memcpy(&p,received+0x50,4);
                std::memcpy(&q,received+0x54,4);
#ifdef PRAIRIE_RETAIL
                std::printf("trim %.9g %.9g %.9g %.9g %.9g\n",dead,p,q,
                            gas*(side>0?1-.05f*level:1),gas*(side<0?1-.05f*level:1));
#endif
                float outside=std::copysign(std::min(1.f,std::hypot(p,q)),p);
                float angle=std::atan2(std::abs(q),std::abs(p))*.636619772f;
                float inside=outside*(1-2*std::clamp((angle-dead)/(1-2*dead),0.f,1.f));
                if (std::abs(inside/outside)<.1f) inside=0;
                float l=p*q<0?inside:outside, r=p*q<0?outside:inside;
                assert(std::abs(l-gas*(side>0?1-.05f*level:1))<.00001f);
                assert(std::abs(r-gas*(side<0?1-.05f*level:1))<.00001f);
                assert(!std::memcmp(received+0x58,seat.bytes.data()+0x58,sizeof received-0x58));
            }
            drive(gas);
            assert(untouched() && request("pf_d9tc")==0);
        }
    }
    machine.put(0x1e6c,0.f);
    for (int cancel=0;cancel<10;++cancel) {
        drive(1);
        assert(request("pf_dl00")==-999 && request("pf_dr12")==-999);
        assert(request("pf_dr10")==10);
        if (cancel==0) drive(1,.01f);
        if (cancel==1) drive(1,-1);
        if (cancel==2) drive(1,0,1);
        if (cancel==3) drive(-1);
        if (cancel==4) drive(0);
        if (cancel==5) { ++seq; drive(1); }
        if (cancel==6) { ml_mod_switched(0); drive(1); ml_mod_switched(1); }
        if (cancel==7) { axes.name(0xe0,"lift"); drive(1); axes.name(0xe0,"steering"); }
        if (cancel==8) { machine.bytes[0xcd4]=0; drive(1); machine.bytes[0xcd4]=2; }
        if (cancel==9) { machine.put(0x1e6c,.5f); drive(1); machine.put(0x1e6c,0.f); }
        assert(untouched());
        drive(1);
        assert(untouched());
    }
    std::cout<<"D9 independent mixer outputs, driver priority and stale input checks passed\n";
    {
        Buffer belts(0xf0);
        machine.rows(0xf98,belts,0x78);
        belts.put(0x64,240000.f);
        belts.put(0xdc,258000.f);
        belts.put(0x54,-195000.f);
        belts.put(0xcc,193000.f);
        ++seq;
        drive(0,-1);
        assert(untouched());
        assert(request("pf_d9nl")==240 && request("pf_d9nr")==258);
        assert(request("pf_d9fl")==-195 && request("pf_d9fr")==193);
        assert(request("pf_d9pv")==-999 && request("pf_pb19")==-999);
        machine.put(0xf98,Address{});
        machine.put(0xfa0,Address{});
        drive(0);
        assert(request("pf_d9nl")==-999);
        std::cout<<"D9 track load readings passed\n";
    }
#ifdef PRAIRIE_LUA
    edgePose=&ids;
    testMachine=&machine;
    ids.put(0xc0,Point{0,10,0});
    ids.put(0x80,Axis{1,0,0});
    testLink(world,seat,context,"D9",argv[4],argv[5]);
    testLink(world,seat,context,"sc_d9",argv[4],argv[7]);
    ids.put(0xc0,Point{0,10,0});
    machine.name(8,"delivered_sc_pb600");
    bodies.name(0x1b0,"carrier");
    testLink(world,seat,context,"sc_pb600",argv[6],argv[7]);
    for (bool ps : {true,false}) {
        machine.name(8,ps?"delivered_sc_ps14":"delivered_sc_line14");
        bodies.name(0,ps?"bowl":"board");
        bodies.name(0x1b0,ps?"tractor":"spine");
        ids.put(0xc0,Point{0,10,0});
        testLink(world,seat,context,ps?"PS14":"G14",argv[ps?1:2],argv[3]);
        testLink(world,seat,context,ps?"sc_prairie":"sc_g14",argv[ps?1:2],argv[7]);
    }
#endif
    {
        // Feed the real callback a nearby receiver, then a seated B16.
        Buffer truck(0x2000),bed(0x2000),t(3*0x100),b(3*0x100);
        truck.name(8,"delivered_sc_c600");
        bed.name(8,"delivered_sc_b16");
        truck.rows(0x1d80,t,0x100);
        bed.rows(0x1d80,b,0x100);
        auto pose=[](Buffer& rows,int index,Point p) {
            rows.put(index*0x100+0x80,Axis{1,0,0});
            rows.put(index*0x100+0xa0,Axis{0,0,1});
            rows.put(index*0x100+0xc0,p);
        };
        current=truck.addr();
        context.put(8,current);
        ::roster={current,bed.addr()};
        pose(t,0,{0,0,7.10});
        pose(t,1,{0,1.22,5});
        pose(b,0,{0,0,-1});
        auto pedal=[&](uint32_t tick,float travel,float want,float brake) {
            world.put(0x162fc,tick);
            callback(world.addr());
            seat.put(0x50,travel);
            seat.put(0x54,.4f);
            seat.put(0x58,0.f);
            mix(current,seat.bytes.data());
            float values[3];
            std::memcpy(values,received+0x50,sizeof values);
            assert(values[0]==want && values[1]==.4f && values[2]==brake);
        };
        pedal(1,-1,-1,0);
        assert(request("pf_hreg")==31 && request("pf_harm")==0);
        pedal(2,-1,-.22f,0);
        assert(request("pf_harm")==0);
        pose(b,0,{0,.2,0});
        pedal(3,-1,0,1);
        assert(request("pf_hreg")==32 && request("pf_halt")==0);
        pedal(4,1,1,0);
        assert(request("pf_halt")==0);
        pedal(6,-1,-1,0); // stale request
        pose(t,1,{0,2.14,5});
        pose(b,0,{0,.58,0});
        pedal(7,0,0,0);
        assert(request("pf_hreg")==33);
        // Walk the actual lever / site / update adapter, using local
        // allocations for the live roster and a spy for Jolt. mac_fifth.py
        // separately runs the four retail routines against isolated bodies.
        assert(request("pf_link")==-1);
        Buffer worldRef(48),engine(64),sys(0x480),access(16),pool(24),table(16);
        Buffer saddle(160),chassis(160);
        context.put(16,worldRef.addr());
        worldRef.put(0x28,engine.addr());
        engine.put(0x38,sys.addr());
        sys.put(0x1a0,access.addr());
        access.put(8,pool.addr());
        pool.put(0,size_t(2));
        pool.put(16,table.addr());
        table.put(0,saddle.addr());
        table.put(8,chassis.addr());
        roster.put(0,current);
        roster.put(8,bed.addr());
        t.put(0x100,0x1000000u);
        b.put(0,0x1000001u);
        saddle.put(0x80,0x1000000u);
        chassis.put(0x80,0x1000001u);
        saddle.put(0,Point{0,2.14,5});
        chassis.put(0,Point{0,1.85,-.58});
        for (auto* item:{&saddle,&chassis}) {
            item->put(0x2c,1.f);
            item->put(0x88,uint8_t(2));
            item->put(0x58,item->addr());
        }
        static int active=0,calls=0;
        static Address system=0;
        system=sys.addr();
        hitch::physics={
            [](Address s,float dt,int n,Address alloc,Address jobs) -> uint32_t {
                assert(s==system && dt>0 && n==1 && alloc==4 && jobs==7);
                calls+=active;
                return 0;
            },
            [](const hitch::PointSettings* settings,Address a,Address b) -> Address {
                assert(a!=b && !active && settings->enabled==1 && !settings->space);
                assert(std::abs(settings->a.y+.04)<.0001 && std::abs(settings->b.z-5.58)<.001);
                return 123;
            },
            [](Address m,Address* joint,int count) {
                assert(m==system+0x350 && *joint==123 && count==1 && !active);
                ++active;
            },
            [](Address m,Address* joint,int count) {
                assert(m==system+0x350 && *joint==123 && count==1 && active==1);
                --active;
            }
        };
        auto advance=[&]() {
            assert(updatePhysics(system,1.f/60,1,4,7)==0 && !active);
        };
        owners.put(4,1);
        pedal(8,0,0,0);
        advance();
        assert(request("pf_link")==-1 && request("pf_lock")==0);
        owners.put(4,0);
        pedal(9,0,0,0);
        assert(request("pf_link")==0 && request("pf_lock")==1 && request("pf_link")==3);
        assert(request("pf_park")==0);
        advance();
        pedal(10,1,0,1);
        assert(calls==1 && request("pf_link")==2 && prairie_pin_v4(world.addr(),current)==2);
        // The old optical test now fails. No S, no release.
        pose(b,0,{0,1.1,-1.63});
        pedal(11,1,1,0);
        advance();
        assert(request("pf_link")==2 && calls==2);
        current=0;
        world.put(0x162fc,12u);
        callback(world.addr());
        advance();
        assert(calls==3);
        current=truck.addr();
        pedal(13,0,0,0);
        assert(request("pf_link")==2 && request("pf_free")==0);
        advance();
        assert(calls==3 && request("pf_link")==0);
        pose(b,0,{0,.58,0});
        bed.name(8,"delivered_sc_fw_deck");
        b.bytes.resize(0x100);
        bed.rows(0x1d80,b,0x100);
        pedal(14,0,0,0);
        assert(request("pf_lock")==1);
        advance();
        assert(request("pf_link")==1 && calls==4);
        chassis.put(0x80,0x2000001u);
        advance();
        assert(request("pf_link")==0 && calls==4);
        hitch::physics={};
        bed.name(8,"delivered_sc_g14");
        pedal(15,0,0,0);
        assert(request("pf_hreg")==30);
        ::roster.clear();
        std::cout<<"C600 Mac receiver recognition, reverse assist and manual escape passed\n";
    }
    current=1;
    callback(world.addr()); // inaccessible data must not crash or reuse a target
    assert(messages.back().find("unavailable")!=std::string::npos);
    std::cout<<"Mac observer registration, local reads and switch checks passed\n";
#endif
    std::cout<<"M800 drum, drive, tree stage and target checks passed\n";
}
