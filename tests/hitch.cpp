#include "../native/hitch.hpp"
#include <cassert>
#include <cstdio>

using namespace prairie::hitch;
int main() {
    int cases=0;
    for (int i=0;i<12;++i) for (int j=-2;j<=2;++j) {
        // Rotate the whole pad. Each result must stay in trailer coordinates.
        double yaw=i*.5235987756, pitch=j*.07;
        Vec left{cos(yaw),0,-sin(yaw)};
        Vec f{sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch)};
        Frame b{{230,47,144},left,f};
        Vec up=b.up();
        auto check=[&](double x,double z,double h,double y,double turn,Cue cue) {
            auto side=left*cos(turn)-f*sin(turn);
            auto ahead=left*sin(turn)+f*cos(turn);
            auto s=b.p+f*(5+z)+left*x+up*(1.22+y+h);
            Frame cab{s+ahead*2.10-up*(1.22+h),side,ahead},pin{s,side,ahead};
            auto g=measure(cab,pin,b);
            assert(g.cue==cue);
            if (cue!=Cue::hidden) {
                assert(std::abs(g.side-x)<1e-6 && std::abs(g.along-z)<1e-6);
                assert(std::abs(g.height-h)<1e-6);
            }
            ++cases;
        };
        check(0,11,0,0,0,Cue::hidden);
        check(0,3,0,0,0,Cue::reverse);
        check(-.4,.3,0,0,0,Cue::centre);
        check(.4,.3,0,0,0,Cue::centre);
        check(0,-.3,0,0,0,Cue::forward);
        check(0,0,0,0,.5,Cue::straighten);
        check(0,0,0,.12,0,Cue::lift);
        check(0,0,0,-.2,0,Cue::lift);
        check(.2,-.105,0,0,.15,Cue::lift);
        check(0,0,.4,-.1,0,Cue::raising);
        check(0,0,.92,-.58,0,Cue::check);
        check(0,.5,.68,0,0,Cue::lower);
        check(0,0,.68,-.6,0,Cue::raising);
        check(0,0,1,0,0,Cue::hidden);
        // Replay the three close approaches with bracketed vertical errors.
        check(.074,-.027,.001,0,.344,Cue::lift);
        check(.047,-.146,.001,-.32,-.037,Cue::lift);
        check(-.101,-.029,.679,-.595,.021,Cue::raising);
        check(-.101,-.029,.92,-.595,.021,Cue::check);
        check(.1,.2,.92,-.58,.47,Cue::check);
        check(.55,.0,.92,-.58,0,Cue::lower);
        check(.01,.0,0,-.86,0,Cue::level);
        assert(measure(b,{},b).cue==Cue::hidden);
    }
    std::printf("C600 guide passed %d synthetic pose cases\n",cases);
}
