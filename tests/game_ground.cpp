// Feed the retail terrain query into the same sampler as the fleet plugin.
#include "../native/road_profile.hpp"
#include <cassert>
#include <iostream>

int main() {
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
