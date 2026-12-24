#include "../native/crew_motion.hpp"
#include "../native/crew_points.hpp"
#include "../native/crew.hpp"
#include <cassert>
#include <cstdio>

static void navigation() {
    using namespace prairie::nav;
    auto no=[](Pos,float) { return false; };
    auto slope=[](float x,float) { return x*.22f; };
    auto crest=[](float x,float) { return std::abs(x)<.8f ? .55f : 0.f; };
    auto level=[](float,float) { return 0.f; };
    Pos a{0,0},b{0,20};
    assert(inspect(a,b,limits(true),slope,no).risk==Danger::bank);
    auto empty=inspect(a,b,limits(false),slope,no);
    assert(empty.risk==Danger::none && empty.speed<4);
    assert(inspect(a,b,limits(true),crest,no).risk==Danger::rut);
    auto edge=[](float x,float z) { return z>12 && x>1.5f ? NAN : 0.f; };
    assert(inspect(a,b,limits(false),edge,no).risk==Danger::missing);
    assert(inspect(a,b,limits(true),level,no).risk==Danger::none);
    Trouble history;
    history.mark(b,40);
    assert(history.contains(b,100) && !history.contains(b,5500));
    Tracks trails;
    trails.sample(11,a,1);
    trails.sample(12,{0,8},31);
    assert(!trails.used({0,4},31));
    trails.sample(12,{0,14},61);
    assert(trails.used({0,11},62) && !trails.used({0,11},37000));
    trails.sample(12,{0,72},91);
    assert(!trails.used({0,40},91));
    Effort effort;
    for (int i=0;i<240;++i) {
        assert(!effort.stalled(a,1,1,1.f/60));
        assert(!effort.stalled({0,i*.05f},.99f,0,1.f/60));
    }
    for (float yaw : {0.f,1.4f,-2.3f}) for (int hz : {30,60,120}) for (int dir : {-1,1}) {
        for (float motion : {-1.f,0.f,1.f}) {
            Effort demand;
            bool flagged=false;
            for (int tick=0;tick<3*hz;++tick) {
                float metres=motion*dir*tick/hz;
                Pos p{metres*std::sin(yaw),metres*std::cos(yaw)};
                flagged|=demand.stalled(p,dir,0,1.f/hz,yaw);
            }
            assert(flagged==(motion<=0));
        }
    }
    // Move a wheel-sized washout along both sides and vary its alignment
    // relative to the sampling grid, including near the final marker.
    for (int angle=0;angle<64;++angle) {
        float yaw=angle*.1f;
        Pos f{std::sin(yaw),std::cos(yaw)};
        for (int side : {-1,1}) for (int k=0;k<32;++k) {
            float where=1+k*.6f;
            Pos hole{where*f.x+side*1.8f*f.z,where*f.z-side*1.8f*f.x};
            auto rut=[&](float x,float z) { return distance({x,z},hole)<.38f ? -1.f : 0.f; };
            Pos end{20*f.x,20*f.z};
            assert(inspect(a,end,limits(true),rut,no).risk!=Danger::none);
            assert(inspect(end,a,limits(true),rut,no).risk!=Danger::none);
        }
    }
    // Simulate the CF5E body handle table with one rock and a standing tree.
    static uintptr_t site[0x12000/8],world[8],system[64],manager[3],table[2];
    static uint64_t tree[0x2e0/8],rock[0x480/8],bodies[2][32];
    site[(0x47c0+0x28)/8]=(uintptr_t)world;
    world[7]=(uintptr_t)system;
    system[0x1a8/8]=(uintptr_t)manager;
    manager[0]=manager[1]=2;
    manager[2]=(uintptr_t)table;
    for (int k=0;k<2;++k) {
        table[k]=(uintptr_t)bodies[k];
        bodies[k][16]=k;
        double x=k ? -7 : 12,z=k ? 4 : 25;
        memcpy(&bodies[k][0],&x,8);
        memcpy(&bodies[k][2],&z,8);
    }
    site[0xffc0/8]=(uintptr_t)tree;
    site[0xffc0/8+1]=1;
    tree[0xe0/8]=1;
    site[0x11040/8]=(uintptr_t)rock;
    site[0x11040/8+1]=1;
    rock[0]=1;
    double volume=1;
    memcpy(&rock[4],&volume,8);
    Obstacles objects;
    surveyObjects((uintptr_t)site,objects);
    assert(objects.near({12,25},2) && objects.near({-9,4},2));
    assert(!objects.near(a,2));
    Obstacles next;
    Survey cursor;
    assert(!cursor.advance((uintptr_t)site,next,1));
    assert(next.near({12,25},2) && !next.near({-9,4},2));
    assert(objects.near({-9,4},2));
    // The rock list may be reallocated while the next snapshot is building.
    uint64_t moved[0x480/8]={};
    memcpy(moved,rock,sizeof moved);
    site[0x11040/8]=uintptr_t(moved);
    rock[0]=0xffffffff;
    assert(cursor.advance((uintptr_t)site,next,1) && next.near({-9,4},2));
    for (int i=0;i<100000;++i) next.insert({float(i%400)*3,float(i/400)*3},.65f);
    assert(next.near({1197,747},1));
    next.clear();
    assert(!next.near({1197,747},1));
    next.insert({1199,747},.65f);
    assert(!next.near({1197,747},1) && next.near({1199,747},1));
    bodies[0][16]=0x1000000;
    table[1]=1;
    surveyObjects((uintptr_t)site,objects);
    assert(!objects.near({12,25},2) && !objects.near({-9,4},2));
    Motion motion;
    auto hits=[](Pos p,float r) { return std::abs(p.x)<r; };
    motion.sample(1,{-6,0},.05f);
    motion.sample(1,{-5.5f,0},.05f);
    assert(motion.crosses(1,{-5.5f,0},.8f,hits));
    assert(!motion.crosses(2,{-5.5f,0},.8f,hits));
    motion.sample(1,{5,0},.05f);
    assert(!motion.crosses(1,{5,0},.8f,hits));
    for (int hz : {30,60,120}) {
        Spin wheel;
        for (int i=0;i<hz;++i) assert(!wheel.excessive({4,1},1,0,1.f/hz));
        for (int i=0;i<hz;++i) assert(!wheel.excessive({4,3},1,1,1.f/hz));
        for (int i=0;i<hz;++i) wheel.excessive({4,3},-1,0,1.f/hz);
        assert(wheel.seconds>.9f);
        for (int i=0;i<hz;++i) wheel.excessive({4,0},-1,0,1.f/hz);
        assert(!wheel.seconds);
    }
    puts("Crew wheel clearance, loaded limits, traffic memory and obstacle handles passed");
}

int main() {
    navigation();
    using namespace prairie::crew;
    uintptr_t machines[]={101,102,103,104,105};
    int32_t owners[]={7,7,7,7,-1};
    Roster site{machines,5,owners,5,7,101};
    assert(site.local() && !site.available(0,101));
    for (int i=1;i<=3;++i) assert(site.available(i,101+i));
    assert(!site.available(4,105) && !site.available(-1,101) && !site.available(5,106));
    site.occupied=102;
    assert(site.local() && !site.available(1,102) && site.available(2,103));
    machines[2]=108;
    assert(!site.available(2,103));
    owners[4]=9;
    assert(!site.local());
    owners[4]=-1;
    site.ownerCount=4;
    assert(!site.local());
    site.ownerCount=5;
    site.occupied=999;
    assert(!site.local());
    site.occupied=105;
    assert(!site.local());
    Plan p{Task::Haul,false,false,false,0,false};
    assert(p.missing());
    p.pickup=true;
    assert(p.missing());
    p.dump=true;
    assert(!p.missing());
    p.task=Task::Grade;
    p.marks=2;
    assert(p.missing());
    p.road=true;
    assert(!p.missing());
    p.task=Task::Load;
    p.marks=3;
    assert(p.missing());
    p.linked=true;
    assert(p.missing());
    p.road=false;
    assert(!p.missing());
    auto level=[](float,float){return 0.f;};
    auto hit=aimGround(Ray{{2,6,0},{0,-.6,.8}},level);
    assert(hit && hit->x==2 && std::abs(hit->z-8)<.003);
    assert(!aimGround(Ray{{2,6,0},{0,1,0}},level));
    assert(!aimGround(Ray{{2,6,0},{0,-.6,.8}},[](float,float){return NAN;}));
    auto ridge=aimGround(Ray{{2,6,0},{0,-.6,.8}},[](float,float z){return z>=4 && z<5 ? 4.f : 0.f;});
    assert(ridge && std::abs(ridge->z-4)<.003);
    Point from{0,2,0},to{0,0,50};
    auto heap=[](float x,float z){return std::hypot(x,z)<3 ? 2.f : 0.f;};
    auto left=layout(from,to,true,true,5,heap),right=layout(from,to,true,false,5,heap);
    assert(!left.error && !right.error && left.pickup.x==-14 && right.pickup.x==14);
    assert(right.dumpCab.z==55 && right.pickupCab.z==5 && right.floor==0);
    assert(layout(to,from,true,true,5,heap).error);
    assert(layout(from,from,false,false,5,level).error);
    auto slope=[](float x,float){return x*.3f;};
    assert(layout(from,to,false,false,5,slope).error);
    auto east=layout({0,0,0},{50,0,0},false,false,5,level);
    assert(!east.error && east.pickupCab.x==5 && east.dumpCab.x==55);
    puts("Crew ownership, takeover and job requirements passed");
}
