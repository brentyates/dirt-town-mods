#include "../native/crew_points.hpp"
#include "../native/crew.hpp"
#include <cassert>
#include <cstdio>

int main() {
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
