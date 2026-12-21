#pragma once
#include <cmath>

namespace prairie::b16 {
struct Vec {
    double x,y,z;
    Vec operator+(Vec b) const { return {x+b.x,y+b.y,z+b.z}; }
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
// Gate rotates about local -X. Cancel the trailer's own bank and pitch.
inline double gateDegrees(Frame bed,Frame gate) {
    if (!bed.valid() || !gate.valid() || gate.left.dot(bed.left)<.99) return -100;
    const double a=std::atan2(gate.forward.dot(bed.up()),gate.forward.dot(bed.forward))*57.295779513;
    return a>=-2 && a<=20 ? a : -100;
}
} // namespace prairie::b16
