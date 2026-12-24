#pragma once

#include <cmath>
#include <optional>

namespace prairie::crew {
struct Point { float x, y, z; };
struct Ray { double eye[3], unit[3]; };

// The frame supplies the screen ray. Only sample game terrain in the site tick.
// Take the first ridge along the ray and reject sky, missing tiles and stale poses.
template<class Height>
std::optional<Point> aimGround(const Ray& ray, Height height) {
    double length=0;
    for (int k=0;k<3;++k) {
        if (!std::isfinite(ray.eye[k]) || !std::isfinite(ray.unit[k])) return {};
        length+=ray.unit[k]*ray.unit[k];
    }
    if (std::abs(length-1)>.01) return {};
    auto sample=[&](float d) {
        float x=ray.eye[0]+d*ray.unit[0], z=ray.eye[2]+d*ray.unit[2];
        return Point{x,height(x,z),z};
    };
    float lo=0;
    for (int i=0;i<=384;++i) {
        float hi=i*.5f;
        Point p=sample(hi);
        if (!std::isfinite(p.y)) return {};
        if (ray.eye[1]+hi*ray.unit[1]<=p.y) {
            if (!i) return {};
            for (int n=0;n<8;++n) {
                float mid=(lo+hi)*.5f;
                Point q=sample(mid);
                if (!std::isfinite(q.y)) return {};
                if (ray.eye[1]+mid*ray.unit[1]>q.y) lo=mid;
                else { hi=mid; p=q; }
            }
            return p;
        }
        lo=hi;
    }
    return {};
}

constexpr float radius=4;
constexpr int sides=16;
inline Point edge(Point center,int i) {
    float a=i*6.283185307f/sides;
    return {center.x+radius*std::cos(a),center.y,center.z+radius*std::sin(a)};
}

struct Layout {
    Point pickup{},dump{},pickupCab{},dumpCab{};
    float yaw=0, floor=0;
    const char* error=nullptr;
};

// A clicked target denotes the bed. The backend expects the front body's centre.
// For a pile, offset the loading bay sideways so the hauler stays out of the cut.
template<class Height>
Layout layout(Point source, Point target, bool pile, bool flip, float bedOffset, Height height) {
    Layout r;
    const float dx=target.x-source.x,dz=target.z-source.z,range=std::hypot(dx,dz);
    if (!std::isfinite(range) || range<12) {
        r.error="Pick a dump at least 12 m from the source";
        return r;
    }
    const float ax=dx/range,az=dz/range;
    r.yaw=std::atan2(ax,az);
    r.pickup=source;
    r.dump=target;
    if (pile) {
        float offset=flip ? -14 : 14;
        r.pickup.x+=offset*az;
        r.pickup.z-=offset*ax;
        // Freeze the highest rim as the floor. Never ratchet it down with
        // successive buckets or guess at a hidden impassable layer.
        for (int i=0;i<sides;++i) {
            auto p=edge(source,i);
            const float h=height(p.x,p.z);
            if (!std::isfinite(h)) { r.error="Cannot measure the edge of this pile"; return r; }
            if (!i || h>r.floor) r.floor=h;
        }
        if (source.y<r.floor+.25f) {
            r.error="Pick a raised pile with a clear top and lower edges";
            return r;
        }
    }
    auto bay=[&](Point& bed, Point& cab) {
        bed.y=height(bed.x,bed.z);
        cab={bed.x+bedOffset*ax,0,bed.z+bedOffset*az};
        cab.y=height(cab.x,cab.z);
        if (!std::isfinite(bed.y) || !std::isfinite(cab.y) || std::abs(cab.y-bed.y)>.18f*bedOffset)
            return false;
        for (Point p : {bed,cab}) {
            float left=height(p.x-1.5f*az,p.z+1.5f*ax);
            float right=height(p.x+1.5f*az,p.z-1.5f*ax);
            if (!std::isfinite(left) || !std::isfinite(right) ||
                std::abs(left-p.y)>.27f || std::abs(right-p.y)>.27f) return false;
        }
        return true;
    };
    if (!bay(r.pickup,r.pickupCab)) r.error="Loading bay too uneven or unknown";
    else if (!bay(r.dump,r.dumpCab)) r.error="Dump spot too uneven or unknown";
    return r;
}
} // namespace prairie::crew
