// Feed the retail terrain query into the same sampler as the fleet plugin.
#include "../native/road_profile.hpp"
#include <cassert>
#include <iomanip>
#include <iostream>
#include <string>

// Drive the actual sampler repeatedly, asking the isolated retail build
// for every height. Keep one world anchor per forward pass.
static int passes() {
    prairie::Surface surface{};
    prairie::Edge e{};
    e.forward={0,0,1};
    const prairie::TerrainBounds bounds{0,-16,32,128};
    std::cout<<std::setprecision(14);
    int start;
    while (std::cin>>start>>e.half>>e.centre.x>>e.centre.y>>e.centre.z
                  >>e.left.x>>e.left.y>>e.left.z) {
        if (start) surface={};
        auto query=[](double x,double z) {
            std::cout<<"ground "<<x<<' '<<z<<std::endl;
            double value;
            if (!(std::cin>>value)) std::abort();
            return value;
        };
        double h=0,b=0;
        prairie::Profile p{};
        if (!bounds.covers(e,.25f) || !prairie::profile(e,query,p) ||
            !prairie::smooth(e,p,query,surface,h,b)) return 2;
        std::cout<<"target "<<h<<' '<<b;
        for (const auto& row:{p.clearance,p.ahead,p.behind})
            for (double v:row) std::cout<<' '<<v;
        std::cout<<std::endl;
    }
    return 0;
}

int main(int argc,char** argv) {
    if (argc==2 && std::string(argv[1])=="--passes") return passes();
    for (double half:{1.5,1.596,2.135,2.188}) {
        prairie::Edge e{{4,10.48,4},{1,0,0},{0,0,1},half,false};
        prairie::Profile p{};
        prairie::Surface s{};
        double lift=0,cross=0;
        auto ground=[](double x,double z) {
            std::cout<<x<<' '<<z<<std::endl;
            double y;
            if (!(std::cin>>y)) std::abort();
            return y;
        };
        assert(prairie::profile(e,ground,p));
        assert(prairie::smooth(e,p,ground,s,lift,cross));
        // The extra soil at the centre must not become the grade target.
        assert(std::abs(p.clearance[1]+.645)<1e-5);
        assert(std::abs(lift)<.011 && std::abs(cross+.08*half)<.011);
        assert(std::abs(s.slope-.08)<1e-5);
    }
}
