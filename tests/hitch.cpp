#include "../native/hitch.hpp"
#include <initializer_list>
#include <cassert>
#include <cstdio>

using namespace prairie::hitch;
int main() {
    int cases=0;
    for (int i=0;i<12;++i) for (int j=-2;j<=2;++j) {
        double yaw=i*.5235987756, pitch=j*.07;
        Vec left{cos(yaw),0,-sin(yaw)};
        Vec f{sin(yaw)*cos(pitch),sin(pitch),cos(yaw)*cos(pitch)};
        Frame b{{230,47,144},left,f};
        auto up=b.up();
        for (int k=0;k<=18;++k) {
            double a=k*.01745329252;
            Frame gate{b.p,left,f*cos(a)+up*sin(a)};
            assert(std::abs(gateDegrees(b,gate)-k)<1e-6);
            ++cases;
        }
        for (double extension : {0.,.12,.85,1.20}) {
            Frame legs{world(b,{0,.91-extension,5.99}),left,f};
            assert(std::abs(legExtension(b,legs)-extension)<1e-6);
            ++cases;
        }
        for (auto x : {-.55,0.,.55}) for (auto z : {-1.,0.,1.}) {
            Frame cab{b.p+f*(10.59+z)+left*x,left,f};
            auto g=measure(cab,b);
            assert(std::abs(g.side-x)<1e-6 && std::abs(g.along-z)<1e-6);
            assert(g.cue==(z<0?Cue::forward:x!=0?Cue::centre:z>0?Cue::reverse:Cue::couple));
            ++cases;
        }
        Frame cab{b.p+f*10.59+up*.46,left,f};
        assert(measure(cab,b).cue==Cue::level);
        assert(measure({},b).cue==Cue::hidden);
        assert(gateDegrees(b,{})==-100);
    }
    std::printf("C600 alignment and B16 relative gate angle passed %d pose cases\n",cases);
}
