#pragma once
#include "road_profile.hpp"

namespace m800 {
struct GroundGap {
    double teeth, shoes, ahead;
};

// All heights relative to the physical head origin. A single rigid boom
// must clear both shoes, even when one track runs in a rut.
template<class Ground>
bool measureHead(Point p,Axis left,Axis forward,Axis travel,
                 const prairie::TerrainBounds& b,float cell,Ground ground,GroundGap& out) {
    auto unit=[](Axis a){return std::abs(a.x*a.x+a.y*a.y+a.z*a.z-1)<.005;};
    if (!finite(p) || !unit(left) || !unit(forward) || !unit(travel) ||
        !(cell>0 && cell<=10 && b.width>0 && b.depth>0) ||
        std::abs(left.x*forward.x+left.y*forward.y+left.z*forward.z)>.01) return false;
    const Axis up{forward.y*left.z-forward.z*left.y,forward.z*left.x-forward.x*left.z,
                  forward.x*left.y-forward.y*left.x};
    if (up.y<.4 || std::abs(travel.y)>.8) return false;
    auto test=[&](double x,double y,double z,double& low) {
        if (!(x>=cell*b.x && x<cell*(double(b.x)+b.width) &&
              z>=cell*b.z && z<cell*(double(b.z)+b.depth))) return false;
        const double gap=y-ground(x,z);
        if (!(gap>=-2 && gap<=5)) return false;
        low=std::min(low,gap);
        return true;
    };
    GroundGap g{6,6,6};
    for (int i=-2;i<=2;i++) {
        const double side=i*.54;
        const double x=p.x+left.x*side,y=p.y+left.y*side-.45,z=p.z+left.z*side;
        if (!test(x,y,z,g.teeth)) return false;
        // Project along the carrier slope. A steady uphill grade alone
        // should not lift the drum, only a rise relative to that grade.
        if (i%2==0 && !test(x+.7*travel.x,y+.7*travel.y,z+.7*travel.z,g.ahead)) return false;
    }
    // Both edges of each sole, including the middle over a narrow ridge.
    // The bevels rise beyond the flat part and can slide over a step.
    for (double side:{-1.402,-1.168,1.168,1.402}) for (double end:{-.464,-.05,.364}) {
        if (!test(p.x+left.x*side-.461*up.x+end*forward.x,
                  p.y+left.y*side-.461*up.y+end*forward.y,
                  p.z+left.z*side-.461*up.z+end*forward.z,g.shoes)) return false;
    }
    out=g;
    return true;
}
}
