#pragma once
#include "m800_fracture.hpp"
#include <array>
#include <cstdint>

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
    bool groomer=false;
};
struct Profile {
    // Left, centre, right. Positive clearance means air under the edge.
    std::array<double,3> clearance, ahead, behind;
};

// This build's ground query clamps out-of-bounds coordinates to the last
// cell. Check the four corners of the 6 m sample strip before fitting it.
struct TerrainBounds {
    int32_t x,z,width,depth;
    bool covers(const Edge& e,float cell) const {
        if (!(cell>0 && cell<=10 && width>0 && depth>0)) return false;
        const auto f=e.forward;
        const double reach=3/std::hypot(f.x,f.z);
        const double dx=e.half*std::abs(e.left.x)+reach*std::abs(f.x);
        const double dz=e.half*std::abs(e.left.z)+reach*std::abs(f.z);
        return float(e.centre.x-dx)>=x*cell && float(e.centre.x+dx)<(float(x)+width)*cell &&
               float(e.centre.z-dz)>=z*cell && float(e.centre.z+dz)<(float(z)+depth)*cell;
    }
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

// A virtual straightedge along each end of the blade and its centre.
// Anchor in world space so moving the hydraulics or spinning in place
// cannot keep ratcheting the reference down into the same patch of soil.
struct Surface {
    Point anchor{};
    Axis across{}, forward{};
    double height=0, rise=0, slope=0;
    bool valid=false;
};

inline double middle(double a,double b,double c) {
    return std::clamp(c,std::min(a,b),std::max(a,b));
}

// Requires a valid nine-point profile for this edge on this tick.
template<class Ground> bool smooth(const Edge& e,const Profile& p,Ground ground,
                                   Surface& s,double& lift,double& cross) {
    const auto a=e.left, f=e.forward;
    const double length=std::hypot(f.x,f.z);
    const double fx=f.x/length, fz=f.z/length;
    const double dx=e.centre.x-s.anchor.x, dz=e.centre.z-s.anchor.z;
    const double move=std::hypot(dx,dz);
    const double turn=e.half*std::hypot(a.x-s.across.x,a.z-s.across.z);
    if (std::abs(a.y)>.45 || std::abs(a.x*fz-a.z*fx)<.4) return false;
    if (s.valid && (move>1.5 || turn>.75)) return false;
    if (!s.valid || move+turn>=.12 || std::hypot(f.x-s.forward.x,f.z-s.forward.z)>.06) {
        double h[3],soil[3],slope[3];
        for (int i=0;i<3;++i) {
            const double side=(1-i)*e.half;
            const double x=e.centre.x+side*a.x,z=e.centre.z+side*a.z;
            soil[i]=e.centre.y+side*a.y-p.clearance[i];
            double mean[3],grade[3];
            for (int d=1;d<=3;++d) {
                const double front=d==1 ? soil[i]+p.ahead[i] : ground(x+d*fx,z+d*fz);
                const double rear=d==1 ? soil[i]+p.behind[i] : ground(x-d*fx,z-d*fz);
                if (!std::isfinite(front) || !std::isfinite(rear)) return false;
                mean[d-1]=(front+rear)*.5;
                grade[d-1]=(front-rear)/(2*d);
            }
            // Every pair reproduces a constant slope. Reject an isolated
            // clod or hole at any one distance, including under the edge.
            h[i]=middle(mean[0],mean[1],mean[2]);
            slope[i]=middle(grade[0],grade[1],grade[2]);
        }
        const double trend=middle(slope[0],slope[1],slope[2]);
        if (std::abs(trend)>.55) return false;
        // Remove the rise due to blade yaw before limiting crossfall.
        const double along=e.half*(a.x*fx+a.z*fz)*trend;
        const double span=e.half*std::abs(a.x*fz-a.z*fx);
        const double bank=(h[0]-h[2])*.5-along;
        const double mismatch=std::abs((h[0]+h[2])*.5-h[1]);
        const double halfRise=along+std::clamp(bank,-.15*span,.15*span)
                              *std::clamp((.25-mismatch)/.20,0.,1.);
        // One edge over a ditch must not steer the whole blade into it.
        const double target=mismatch>.25 ? h[1] : middle(h[0]-halfRise,h[1],h[2]+halfRise);
        const double bed=middle(soil[0]-halfRise,soil[1],soil[2]+halfRise);
        if (std::abs(target-bed)>.85) return false;
        const double height=std::clamp(target,bed-.08,bed+.18);
        s={e.centre,a,f,height,2*halfRise,trend,true};
    }
    const double run=(e.centre.x-s.anchor.x)*fx+(e.centre.z-s.anchor.z)*fz;
    lift=s.height+run*s.slope-e.centre.y;
    cross=2*e.half*a.y-s.rise;
    return std::abs(lift)<1.5 && std::abs(cross)<2;
}
} // namespace prairie
