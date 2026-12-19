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
enum class Cue { hidden, lower, straighten, level, centre, reverse, forward, lift, raising, check };
struct Guide {
    Cue cue=Cue::hidden;
    double side=0,along=0,angle=0,height=0,distance=0;
    Vec tip{},target{};
};

// Use the live saddle frame. Project the tip into trailer coordinates so that
// the offset includes the pitch and roll of the neck, even on a graded pad.
inline Guide measure(Frame cab,Frame saddle,Frame bed) {
    if (!cab.valid() || !saddle.valid() || !bed.valid()) return {};
    auto relative=saddle.p-cab.p;
    double h=relative.dot(cab.up())-1.22;
    if (!(h>=-.06 && h<=.76 && std::abs(relative.dot(cab.forward)+2.10)<.09 &&
          std::abs(relative.dot(cab.left))<.09)) return {};
    Vec tip=saddle.p+saddle.up()*.42;
    Vec target=bed.p+bed.forward*5+bed.up()*1.77;
    Vec delta=tip-target;
    double side=delta.dot(bed.left), along=delta.dot(bed.forward), vertical=delta.dot(bed.up());
    double angle=std::atan2(cab.forward.dot(bed.left),cab.forward.dot(bed.forward))*57.295779513;
    if (std::abs(side)>4 || along>10 || along<-2 || std::abs(vertical)>2) return {};
    Cue cue;
    bool near=std::abs(side)<=.22 && along>=-.16 && along<=.10 && std::abs(angle)<=12;
    if (h>.62 && std::abs(side)<.3 && std::abs(along)<.21 && vertical>.02)
        cue=Cue::check;
    else if (h>.04) cue=near && h<.62 ? Cue::raising : Cue::lower;
    else if (std::abs(angle)>12) cue=Cue::straighten;
    else if (along<-.16) cue=Cue::forward;
    else if (std::abs(side)>.22) cue=Cue::centre;
    else if (along<.65 && (vertical>-.03 || vertical<-.28)) cue=Cue::level;
    else cue=near ? Cue::lift : Cue::reverse;
    return {cue,side,along,angle,h,delta.dot(delta),tip,target};
}
} // namespace prairie::hitch
