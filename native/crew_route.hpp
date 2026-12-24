#pragma once
// Included once after the pinned Mac adapter's job and route types.
namespace guidance {
using namespace prairie::nav;
struct Monitor {
    Effort effort{};
    float nextScan=0, speed=100;
    unsigned detours=0,failed=0,misses=0;
    int phase=-1;
    const char* help=nullptr;
};
static Monitor nav[256];
static void newDriver(int k) { nav[k]={}; }
static Obstacles obstacles;
static Trouble trouble;
static Tracks tracks;
static unsigned clockTick;
static bool mapped;
static bool heavy;
static int tiltIndex=-1;

static void reset() {
    obstacles.clear();
    trouble={};
    tracks={};
    mapped=false;
    clockTick=0;
    g_mat_site=0;
}
static void rememberPlayer(uintptr_t m) {
    if (++clockTick%30) return;
    if (!m || ml_is_walker(m)) { tracks.previous=0; return; }
    auto p=pose(m);
    tracks.sample(m,{float(p.x),float(p.z)},clockTick);
}
static void observe(uintptr_t site) {
    bool moving=false;
    for (int i=0;i<nd;++i) {
        const Drive& d=drives[i];
        if (!jobs[d.job].paused && (jobs[d.job].type==HAUL || mtype(d.m)==M_LOADER)) moving=true;
    }
    if (!moving) { mapped=false; return; }
    if (!mapped || clockTick%60==0) {
        surveyObjects(site,obstacles);
        mapped=true;
    }
}
static float height(float x,float z) { return ml_ground(g_site,x,z); }
static bool solid(Pos p,float margin) { return obstacles.near(p,margin); }
static bool blocked(Pos p,float margin) {
    return solid(p,margin) || trouble.contains(p,clockTick);
}
// A firm centre strip is less useful if the wheels run on loose shoulders.
// Never discount the centre for a better surface beside it.
static float shoulderCost(Pos p,float centre) {
    float worst=centre;
    for (Pos q : {Pos{1.8f,0},Pos{-1.8f,0},Pos{0,1.8f},Pos{0,-1.8f}})
        worst=std::max(worst,soil(p.x+q.x,p.z+q.z));
    return centre+.6f*(worst-centre);
}

static void halt(uint8_t* in) {
    neutral(in);
    float brake=1;
    memcpy(in+IN_BRAKE,&brake,4);
    memcpy(in+IN_HANDBRAKE,&brake,4);
}
static float lever(uint8_t* in,int offset) {
    float v;
    memcpy(&v,in+offset,4);
    return v;
}

static void ask(Drive& d,uint8_t* in,const char* why) {
    if (in) halt(in);
    nav[d.idx].help=why;
    int k=orders[d.job].quick && jobs[d.job].type==LOAD ? jobs[d.job].target : d.job;
    setOrder(k,PAUSED);
    ml_log("Prairie Crew: %s #%d paused: %s",d.kind,d.idx,why);
}

static void divert(Drive& d,uint8_t* in,Pos p,const char* why) {
    auto& m=nav[d.idx];
    halt(in);
    d.travel=0;
    d.np=0;
    d.replan=1;
    m.nextScan=0;
    m.effort={};
    trouble.mark(p,clockTick);
    snprintf(d.status,sizeof d.status,"Finding another way around %s",why);
    ml_log("Prairie Crew: truck #%d avoiding %s at %.1f %.1f",d.idx,why,p.x,p.z);
    if (++m.detours>2) ask(d,in,"Check the blocked route and resume");
}

// Inspect the smoothed path as well as the search grid. The steering solver can
// leave the grid path on a curve or while lining up at the last marker.
static Verdict check(const Drive& d,Pos from,int index,float horizon,Limits lim) {
    Verdict result;
    for (int k=index;k<d.np && horizon>0;++k) {
        Pos to{d.path[k].x,d.path[k].z};
        float length=distance(from,to);
        if (length>horizon) {
            to.x=from.x+(to.x-from.x)*horizon/length;
            to.z=from.z+(to.z-from.z)*horizon/length;
        }
        Verdict section=inspect(from,to,lim,height,blocked);
        if (section.risk!=Danger::none) return section;
        result.speed=std::min(result.speed,section.speed);
        from=to;
        horizon-=length;
    }
    return result;
}

static void limitSpeed(uint8_t* in,float speed,float cap) {
    if (!(speed>cap)) return;
    float brake=std::max(lever(in,IN_BRAKE),std::min(1.f,.3f*(speed-cap)));
    float zero=0;
    memcpy(in+IN_THROTTLE,&zero,4);
    memcpy(in+IN_BRAKE,&brake,4);
}
} // namespace guidance

// Never blanket-exempt the start or destination from the ground checks.
static bool free_at(float,float) { return false; }

static int way_tips(const Way* path,int n) {
    return guidance::tiltIndex=ap_way_tips(path,n);
}

static float cell_cost(int c) {
    using namespace guidance;
    if (c<0 || !isnan(ar_cost[c])) return ap_cell_cost(c);
    float cost=ap_cell_cost(c);
    if (!std::isfinite(cost)) return cost;
    Pos p{vx(c),vz(c)};
    if (blocked(p,2.65f)) return ar_cost[c]=INFINITY;
    // Prefer a broad continuous bench over a skinny line of low-cost dirt.
    // This is a preference only. The directional test decides passability.
    float grade=std::hypot(ar_gx[c],ar_gz[c]);
    float width=2;
    float worst=0;
    for (Pos arm : {Pos{width,0},Pos{0,width}}) {
        float a=height(p.x+arm.x,p.z+arm.z),b=height(p.x-arm.x,p.z-arm.z);
        if (!isfinite(a+b)) return ar_cost[c]=INFINITY;
        worst=std::max(worst,std::abs(.5f*(a+b)-ar_y[c]));
    }
    if (worst>.65f) return ar_cost[c]=INFINITY;
    float slope=std::max(0.f,grade-.08f);
    cost=shoulderCost(p,cost);
    if (worst<.12f && grade<.18f && tracks.used(p,clockTick)) cost=std::max(.9f,cost*.8f);
    return ar_cost[c]=cost*(1+worst*5+slope*(heavy ? 5 : 2));
}

static float loaderSurface[LW_N*LW_N];
static int level_way(uintptr_t m,float x,float z,float tx,float tz,float radius,Way* out,int max,float* cost) {
    std::fill_n(loaderSurface,LW_N*LW_N,0.f);
    return ap_level_way(m,x,z,tx,tz,radius,out,max,cost);
}
static float crewLoaderCost(int cell,float x,float z,bool nearWork,float cost) {
    float& weight=loaderSurface[cell];
    if (!weight) {
        if (guidance::blocked({x,z},2.15f)) weight=INFINITY;
        else weight=nearWork ? 1.f : std::max(1.f,guidance::shoulderCost({x,z},soil(x,z)));
    }
    return cost*weight;
}

static int plan(Drive& d,float x,float z,float yaw,const Stick& to,float facing,float offset) {
    using namespace guidance;
    const bool real=d.m && driver(d.m)>=0;
    heavy=real && (d.phase==TO_UNLOAD || d.load>1);
    if (real) g_nobst=machines_around(d.m,to.x,to.z,9,g_obst,96);
    int ok=0;
    for (int attempt=0;attempt<3;++attempt) {
        tiltIndex=-1;
        if (!ap_plan(d,x,z,yaw,to,facing,offset)) {
            if (!real || tiltIndex<0) break;
            trouble.mark({d.path[tiltIndex].x,d.path[tiltIndex].z},clockTick);
            continue;
        }
        Verdict v=check(d,{x,z},1,INFINITY,limits(heavy));
        if (v.risk==Danger::none) { ok=1; break; }
        if (!real) break;
        trouble.mark(v.spot,clockTick);
        ml_log("Prairie Crew: rejected %s at %.1f %.1f",reason(v.risk),v.spot.x,v.spot.z);
    }
    if (real) {
        auto& monitor=nav[d.idx];
        monitor.nextScan=0;
        if (ok) monitor.failed=0;
        else if (++monitor.failed>=3)
            ask(d,nullptr,"No clear route. Check terrain and both stops.");
        g_nobst=0;
    }
    if (!ok) d.np=0;
    return ok;
}

static void arrived(Drive& d) {
    // The truck stopping short of a heap is not permission to tip elsewhere.
    if (d.phase==TO_UNLOAD || d.phase==TO_LOAD) {
        const auto& target=jobs[d.job].st[d.phase==TO_UNLOAD];
        Pose p=pose(d.m);
        if (!(dxz(p.x,p.z,target.x,target.z)<2.f)) {
            d.np=0;
            d.replan=1;
            d.travel=0;
            snprintf(d.status,sizeof d.status,"Short of marker, replanning");
            if (++guidance::nav[d.idx].misses>=3)
                guidance::ask(d,nullptr,"Cannot line up at the marker");
            return;
        }
    }
    ap_arrived(d);
}

static void drive(Drive& d,uint8_t* in) {
    using namespace guidance;
    auto& m=nav[d.idx];
    if (!jobs[d.job].paused && (m.phase!=d.phase || m.help)) { m={}; m.phase=d.phase; }
    bool driving=d.phase==TO_LOAD || d.phase==TO_UNLOAD;
    ap_drive(d,in);
    if (m.help && jobs[d.job].paused) { halt(in); return; }
    if (jobs[d.job].paused || !driving || d.phase!=m.phase || d.np<2) {
        m.effort={};
        m.nextScan=0;
        return;
    }
    float x,z,yaw;
    ref(d.m,&x,&z,&yaw);
    Pos here{x,z};
    float dt=float(g_dt);
    float v=std::hypot(d.vx,d.vz);
    if ((m.nextScan-=dt)<=0) {
        m.nextScan=.15f;
        auto lim=limits(d.phase==TO_UNLOAD || d.load>1);
        float horizon=9+v*.5f+v*v/(2*lim.brake);
        Verdict vcheck=check(d,here,d.i,horizon,lim);
        if (vcheck.risk!=Danger::none) {
            divert(d,in,vcheck.spot,reason(vcheck.risk));
            return;
        }
        m.speed=vcheck.speed;
    }
    limitSpeed(in,v,m.speed);
    float power=lever(in,IN_THROTTLE);
    if (m.effort.stalled(here,power,lever(in,IN_BRAKE),dt)) {
        float ahead=power>0 ? 7.f : -5.f;
        divert(d,in,{x+ahead*sinf(yaw),z+ahead*cosf(yaw)},"a stall");
    }
}

static void wload(Drive& d,uint8_t* in) {
    using namespace guidance;
    auto& m=nav[d.idx];
    if (m.help) {
        if (jobs[d.job].paused) { halt(in); return; }
        if (d.wl.step==W_GO) d.wl.step=W_PICK;
        if (d.wl.step==W_HAUL) d.wl.step=W_WAIT;
        d.wl.t=0;
        m={};
    }
    ap_wload(d,in);
    const auto& w=d.wl;
    if (m.phase!=w.step) { m={}; m.phase=w.step; }
    if (jobs[d.job].paused || d.phase!=DIGGING) return;
    // Approaching a heap or a waiting truck. A failed path must not degrade
    // into a straight charge. Leave the actual bucket bite to its controller.
    if (w.step!=W_GO && w.step!=W_HAUL) return;
    if (d.np<2 && (w.step==W_GO || w.t>1)) {
        ask(d,in,"No clear loader approach");
        return;
    }
    auto p=pose(d.m);
    Pos here{float(p.x),float(p.z)};
    if (m.effort.stalled(here,lever(in,IN_THROTTLE),lever(in,IN_BRAKE),float(g_dt))) {
        ask(d,in,"Loader stalled on approach");
        return;
    }
    if ((m.nextScan-=float(g_dt))>0) return;
    m.nextScan=.15f;
    float yaw=ml_yaw(d.m);
    for (float i=1;i<=6;i+=1) {
        Pos q{here.x+i*sinf(yaw),here.z+i*cosf(yaw)};
        if (solid(q,1.95f)) { ask(d,in,"Loader approach obstructed"); return; }
        if (w.step==W_GO && dxz(q.x,q.z,w.ax,w.az)<4) break;
        auto v=inspect(here,q,limits(true,true),height,solid);
        if (v.risk!=Danger::none) { ask(d,in,reason(v.risk)); return; }
    }
}
