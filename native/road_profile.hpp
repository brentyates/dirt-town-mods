#pragma once
#include "m800_fracture.hpp"
#include <array>

namespace prairie {
using m800::Point;
using m800::Axis;
struct Edge {
    Point centre;
    Axis left,forward;
    double half;
    bool scraper;
    bool dozer=false;
    bool trencher=false;
    Point carrier{};
    Axis side{};
};
struct Profile {
    // Left, centre, right. Positive clearance means air under the edge.
    std::array<double,3> clearance, ahead, behind;
};

template<class Ground> bool profile(const Edge& edge,Ground ground,Profile& result) {
    const auto& p=edge.centre;
    const auto a=edge.left, f=edge.forward;
    const double length=std::hypot(f.x,f.z);
    const double norm=a.x*a.x+a.y*a.y+a.z*a.z;
    if (!m800::finite(p) || !(std::abs(norm-1)<.005) || !(length>.65 && length<1.005)
        || !(edge.half>0 && edge.half<3)) return false;
    Profile readings{};
    for (int k=0;k<3;++k) {
        const double shift=(1-k)*edge.half;
        const double x=p.x+shift*a.x, y=p.y+shift*a.y, z=p.z+shift*a.z;
        const double dx=f.x/length,dz=f.z/length;
        const double at=ground(x,z),front=ground(x+dx,z+dz),rear=ground(x-dx,z-dz);
        if (!std::isfinite(at) || !std::isfinite(front) || !std::isfinite(rear)) return false;
        readings.clearance[k]=y-at;
        readings.ahead[k]=front-at;
        readings.behind[k]=rear-at;
    }
    result=readings;
    return true;
}
} // namespace prairie
