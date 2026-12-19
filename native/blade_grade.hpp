#pragma once
#include "road_profile.hpp"

namespace prairie {
// Design elevations in world space, before the driver's vertical offset.
// End 0 is right, end 1 is left (+X). Never filter the moving blade itself.
struct BladeGrade {
    Point tips[2]{};
    int group=-1;
    bool rough=false;
    double centre() const { return .5*(tips[0].y+tips[1].y); }
    double rise() const { return tips[1].y-tips[0].y; }
};

template<class Height>
bool survey(const Edge& e,int group,Height height,const BladeGrade& prior,BladeGrade& result) {
    const auto p=e.centre;
    const auto a=e.left;
    if (group<0 || group>=8 || e.trencher || !m800::finite(p) ||
        !(e.half>0 && e.half<3) || !(std::abs(a.x*a.x+a.y*a.y+a.z*a.z-1)<.005) ||
        !(std::abs(a.y)<.8)) return false;
    double y[9];
    BladeGrade line{};
    line.group=group;
    for (int i=0;i<9;++i) {
        const double shift=e.half*(i-4)/4;
        const double x=p.x+shift*a.x,z=p.z+shift*a.z;
        float sample=0;
        if (!height(float(x),float(z),&sample) || !std::isfinite(sample) ||
            std::abs(sample-p.y)>20) return false;
        y[i]=sample;
        if (i==0 || i==8) line.tips[i/8]={x,sample,z};
    }

    // Least squares at stations -4..4 (sum of squared indices = 60).
    // A sharp interior seam must not pivot the whole blade. Bound each
    // residual relative to the measured chord, then protect both tips.
    double sum=0,moment=0;
    for (int k=-4;k<=4;++k) {
        const double chord=line.centre()+line.rise()*k/8;
        const double delta=y[k+4]-chord;
        line.rough|=std::abs(delta)>.04;
        const double h=chord+std::clamp(delta,-.04,.04);
        sum+=h;
        moment+=k*h;
    }
    for (int i=0;i<2;++i) {
        double& h=line.tips[i].y;
        h=std::clamp(sum/9+(i?4:-4)*moment/60,h-.025,h+.025);
    }
    // When the joint passes under a tip, spread a height step over
    // several solves. Reacquire immediately on a new group or teleport.
    if (group==prior.group && (line.rough || prior.rough)) {
        double travel=0;
        for (int i=0;i<2;++i) {
            const auto& u=line.tips[i];
            const auto& v=prior.tips[i];
            travel=std::max(travel,std::hypot(u.x-v.x,u.z-v.z));
        }
        if (travel<.5) {
            const double limit=.010+.30*travel;
            for (int i=0;i<2;++i) {
                auto& h=line.tips[i].y;
                const double old=prior.tips[i].y;
                const double next=std::clamp(h,old-limit,old+limit);
                line.rough|=h!=next;
                h=next;
            }
        }
    }
    result=line;
    return true;
}
} // namespace prairie
