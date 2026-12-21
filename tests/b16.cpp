#include "../native/b16.hpp"
#include <cassert>
#include <cstdio>

using namespace prairie::b16;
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
        assert(gateDegrees(b,{})==-100);
    }
    std::printf("B16 relative gate angle passed %d pose cases\n",cases);
}
