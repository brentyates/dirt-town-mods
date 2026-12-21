#pragma once
#include <cmath>

namespace prairie::hitch {
struct Vec {
    double x,y,z;
    Vec operator+(Vec b) const { return {x+b.x,y+b.y,z+b.z}; }
    Vec operator-(Vec b) const { return {x-b.x,y-b.y,z-b.z}; }
    Vec operator*(double k) const { return {x*k,y*k,z*k}; }
    double dot(Vec b) const { return x*b.x+y*b.y+z*b.z; }
    Vec cross(Vec b) const { return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x}; }
    bool unit() const { return std::abs(dot(*this)-1)<.01; }
};
struct Frame {
    Vec p,left,forward;
    Vec up() const { return forward.cross(left); }
    bool valid() const {
        return left.unit() && forward.unit() && std::abs(left.dot(forward))<.01 &&
               up().y>.65 && p.dot(p)<1e12;
    }
};
inline Vec world(Frame f,Vec local) {
    return f.p+f.left*local.x+f.up()*local.y+f.forward*local.z;
}
enum class Cue { hidden, straighten, level, centre, reverse, forward, couple };
struct Guide {
    Cue cue=Cue::hidden;
    double side=0,along=0,angle=0,height=0,distance=0;
    Vec tip{},target{};
};

// Suggest alignment only. Dirt Town decides whether the trailer can attach.
inline Guide measure(Frame cab,Frame bed) {
    if (!cab.valid() || !bed.valid()) return {};
    const Vec tip=world(cab,{0,1.65,-2.10}),target=world(bed,{0,1.65,8.49});
    const Vec delta=tip-target;
    const double side=delta.dot(bed.left),along=delta.dot(bed.forward);
    const double yaw=std::atan2(cab.forward.dot(bed.left),cab.forward.dot(bed.forward))*57.295779513;
    if (std::abs(side)>4 || along>10 || along<-2 || std::abs(delta.y)>2 || std::abs(yaw)>90) return {};
    auto cue=Cue::couple;
    if (std::abs(yaw)>24) cue=Cue::straighten;
    else if (along<-.34) cue=Cue::forward;
    else if (std::abs(side)>.32) cue=Cue::centre;
    else if (along>.37) cue=Cue::reverse;
    else if (std::abs(delta.y)>.34) cue=Cue::level;
    return {cue,side,along,yaw,delta.y,delta.dot(delta),tip,target};
}

// Slide distance relative to the trailer, independent of the slope.
inline double legExtension(Frame bed,Frame legs) {
    if (!bed.valid() || !legs.valid()) return -1;
    const auto offset=world(bed,{0,.91,5.99})-legs.p;
    double travel=offset.dot(bed.up());
    return std::abs(offset.dot(bed.forward))<.08 && std::abs(offset.dot(bed.left))<.08 &&
           travel>=-.03 && travel<1.25 ? travel : -1;
}

// Gate rotates about local -X. Cancel the trailer's own bank and pitch.
inline double gateDegrees(Frame bed,Frame gate) {
    if (!bed.valid() || !gate.valid() || gate.left.dot(bed.left)<.99) return -100;
    const double a=std::atan2(gate.forward.dot(bed.up()),gate.forward.dot(bed.forward))*57.295779513;
    return a>=-2 && a<=20 ? a : -100;
}
} // namespace prairie::hitch
