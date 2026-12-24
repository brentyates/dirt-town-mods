#pragma once
// Included after the backend's CF5E map definitions. Read only during a
// simulation callback, never from the dispatch UI or an asynchronous worker.
namespace prairie::nav {
using WaterQuery=float(*)(uintptr_t,uint32_t);
static WaterQuery queryWater=nullptr;

static bool bindWater(uintptr_t slide) {
    constexpr uint32_t signature[]={0xf940f008,0xb4000688,0xf940e80a,0xb400064a};
    uintptr_t pc=slide+0x100626f44ull;
    if (memcmp(reinterpret_cast<void*>(pc),signature,sizeof signature)) return false;
    queryWater=reinterpret_cast<WaterQuery>(pc);
    return true;
}

static float depth(uintptr_t site,float x,float z) {
    if (!site || !queryWater || !(std::abs(x)<1e6f && std::abs(z)<1e6f)) return NAN;
    const uintptr_t map=site+G_MAP;
    float size=at<float>(site,G_CELL);
    int w=at<int>(site,G_W),h=at<int>(site,G_H);
    int texel=at<int>(map,0x800);
    if (!(size>.05f && size<4) || w<=0 || h<=0 || w>65535 || h>65535 ||
        texel<1 || texel>32 || 32%texel || w%texel || h%texel ||
        at<int>(site,G_STRIDE)<(w+31)/32 ||
        !at<uintptr_t>(map,0x7e8) || !at<uintptr_t>(map,0x1b0) || !at<uintptr_t>(map,0x110))
        return NAN;
    int64_t col=int64_t(std::floor(x/size))-at<int>(site,G_X0);
    int64_t row=int64_t(std::floor(z/size))-at<int>(site,G_Z0);
    if (col<0 || row<0 || col>=w || row>=h) return NAN;
    float metres=queryWater(map,uint32_t(row*w+col));
    return metres>=0 && std::isfinite(metres) ? metres : NAN;
}

// A conservative worksite policy, not a vehicle's rated fording depth.
// The bed of a river can be smooth, and a crossing may hide a void.
constexpr float maxWater=.12f;
static bool dry(uintptr_t site,float x,float z) { return depth(site,x,z)<=maxWater; }
} // namespace prairie::nav
