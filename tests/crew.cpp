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
    puts("Crew ownership, takeover and job requirements passed");
}
