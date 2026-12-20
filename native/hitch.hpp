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
// Bearing in the authored body frame, lip height above it, and an
// independent auxiliary circuit. The point joint never actuates a gate.
enum class Circuit { tow=1, belly=2 };
struct Socket {
    Vec bearing{0,1.52,5};
    double lip=.21;
    Circuit circuit=Circuit::tow;
    unsigned index=0;
};
inline Vec world(Frame f,Vec local) {
    return f.p+f.left*local.x+f.up()*local.y+f.forward*local.z;
}
inline Vec project(Frame f,Vec v) {
    return {v.dot(f.left),v.dot(f.up()),v.dot(f.forward)};
}
enum class Cue { hidden, lower, straighten, level, centre, reverse, forward, lift, raising, check };
struct Guide {
    Cue cue=Cue::hidden;
    double side=0,along=0,angle=0,height=0,distance=0;
    double depth=0;
    bool pickup=false,seated=false;
    Vec tip{},target{};
};

// Use the live saddle frame. Project the tip into trailer coordinates so that
// the offset includes the pitch and roll of the neck, even on a graded pad.
inline Guide measure(Frame cab,Frame saddle,Frame bed,Socket socket={}) {
    if (!cab.valid() || !saddle.valid() || !bed.valid()) return {};
    auto relative=saddle.p-cab.p;
    double h=relative.dot(cab.up())-1.22;
    if (!(h>=-.06 && h<=.98 && std::abs(relative.dot(cab.forward)+2.10)<.09 &&
          std::abs(relative.dot(cab.left))<.09)) return {};
    Vec tip=saddle.p+saddle.up()*.42;
    Vec target=world(bed,socket.bearing)+bed.up()*socket.lip;
    Vec delta=tip-target;
    double side=delta.dot(bed.left), along=delta.dot(bed.forward), vertical=delta.dot(bed.up());
    double angle=std::atan2(cab.forward.dot(bed.left),cab.forward.dot(bed.forward))*57.295779513;
    if (std::abs(side)>4 || along>10 || along<-2 || std::abs(vertical)>2) return {};
    // Compare both the pin cap and the shaft at the retaining lip. The
    // tip may move substantially along the bed while lifting on a slope.
    const Vec axis=saddle.up();
    const double normal=axis.dot(bed.up());
    if (!(normal>.90)) return {};
    auto inOpening=[&](double depth,double width,double rear,double front) {
        const auto p=delta-axis*((vertical-depth)/normal);
        const auto x=p.dot(bed.left), z=p.dot(bed.forward);
        return std::abs(x)<=width && z>=rear && z<=front;
    };
    const double yaw=std::abs(angle);
    const bool pickup=yaw<=22 && vertical>=-.77 && vertical<=.30 &&
        inOpening(0,.235,-.16,.15) && inOpening(.18,.235,-.16,.15);
    // A named receiver, enough insertion and a saddle bearing at the
    // underhung rails. Allow articulation and drawbar take-up in tow.
    const bool seated=h>.56 && vertical>=.095 && vertical<=.34 && yaw<80 &&
        inOpening(0,.305,-.205,.26) && inOpening(vertical,.31,-.22,.27);
    Cue cue;
    if (seated) cue=Cue::check;
    else if (pickup) cue=h<.05 ? Cue::lift : Cue::raising;
    else if (h>.05 && vertical>-.04) cue=Cue::lower;
    else if (yaw>22) cue=Cue::straighten;
    else if (along<-.16) cue=Cue::forward;
    else if (std::abs(side)>.235) cue=Cue::centre;
    else if (along<=.15) cue=Cue::level;
    else cue=Cue::reverse;
    return {cue,side,along,angle,h,delta.dot(delta),vertical,pickup,seated,tip,target};
}
} // namespace prairie::hitch
