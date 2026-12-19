#include "../native/playtest.hpp"
#include <cassert>
#include <limits>
#include <cstdio>
using namespace playtest;
int main() {
    uint32_t held=0;
    for (int i=0;i<12;i++) {
        Inputs v{};
        v[2]=v[3]=1;
        v[7]=i!=6;
        pulse(v,1u<<7,held);
        assert(v[7]==(i==0 || i==7) && v[2]==1 && v[3]==1);
    }
    Seat seat{8,8,4};
    Gate g;
    g.tick=60;
    Request q{magic,ArmAway,g.epoch,60,1000,7,1,{}};
    assert(!g.receive(q,seat,1010,false,true));
    assert(!g.receive(q,seat,1010,true,false));
    assert(g.receive(q,seat,1010,true,true));
    q.op=Drive;
    q.values[0]=.7;
    q.values[1]=-.3;
    q.values[3]=1;
    assert(!g.receive(q,seat,1010,true,true));
    ++q.sequence;
    for (auto index:{0,2,3,8}) {
        auto bad=q;
        bad.values[index]=.5f;
        if (!index) bad.values[index]=std::numeric_limits<float>::quiet_NaN();
        assert(!g.receive(bad,seat,1010,true,true));
    }
    for (int i=0;i<5;i++) {
        auto bad=q;
        if (!i) bad.client++;
        if (i==1) bad.epoch++;
        if (i==2) bad.tick-=13;
        if (i==3) bad.timeMs=1;
        if (i==4) bad.magic=0;
        assert(!g.receive(bad,seat,1010,true,true));
    }
    assert(g.receive(q,seat,1010,true,true));
    unsigned char input[0xe4],out[0xe4];
    std::memset(input,0x67,sizeof input);
    assert(g.apply(seat,input,out));
    assert(!std::memcmp(out,input,0x50) && !std::memcmp(out+0x50,q.values.data(),32));
    assert(!std::memcmp(out+0x70,input+0x70,sizeof out-0x70));
    auto f=g;
    f.check(1020,true,true,true);
    assert(!f.apply(seat,input,out));
    Inputs idle{};
    assert(seat.manual(q.values,idle));
    idle[3]=1;
    assert(seat.manual(idle,{}));
    for (int i=0;i<4;i++) {
        auto stop=g;
        if (!i) stop.check(1250,true,true,false);
        if (i==1) stop.check(1060,false,true,false);
        if (i==2) stop.check(1060,true,false,false);
        if (i==3) { auto r=q; r.op=Stop; assert(stop.receive(r,seat,1060,true,true)); }
        assert(!stop.owner && stop.epoch!=q.epoch && stop.apply(seat,input,out));
        Inputs brake{};
        brake[2]=1;
        assert(!std::memcmp(out+0x50,brake.data(),32));
        stop.check(3200,true,true,false);
        assert(!stop.apply(seat,input,out));
        assert(!stop.receive(q,seat,3200,true,true));
    }
    std::puts("Playtest lease, seat bounds, stale input, focus, takeover and brake passed");
}
