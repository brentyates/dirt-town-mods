#pragma once
// Included once after the pinned Mac adapter's job and route types.
namespace guidance {
using namespace prairie::nav;
struct Monitor {
    Effort effort{};
    Spin spin{};
    float nextScan=0, speed=100;
    unsigned detours=0,failed=0,misses=0;
    int phase=-1,cooldown=0;
    float traffic=0,tipFrac=0,idle=0,frontier=INFINITY;
    float cycle=0,lowering=0,fullTime=0,releaseTime=0;
    float settling=0;
    Pos tipPosition{};
    int empty=0;
    uintptr_t receiving=0;
    const char* help=nullptr;
};
static Monitor nav[256];
static Motion traffic[256];
static int tracked=0;
static void newDriver(int k) { nav[k]={}; }
static Obstacles obstacles,updating;
static Survey surveyCursor;
static bool surveying;
static Trouble trouble;
static Tracks tracks;
static unsigned clockTick;
static bool mapped;
static bool heavy;
static int tiltIndex=-1;

static void reset() {
    obstacles={};
    updating={};
    surveyCursor={};
    surveying=false;
    trouble={};
    tracks={};
    mapped=false;
    tracked=0;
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
    size_t n=0;
    auto machines=ml_machines(site,&n);
    int count=machines && nd ? int(std::min(n,size_t(256))) : 0;
    for (int i=0;i<count;++i) {
        if (i>=tracked) traffic[i]={};
        auto id=machines[i];
        if (!id || at<uint8_t>(id,0xa1)==1) { traffic[i]={}; continue; }
        auto p=pose(id);
        traffic[i].sample(id,{float(p.x),float(p.z)},float(g_dt));
    }
    tracked=count;
    bool moving=false;
    for (int i=0;i<nd;++i) {
        const Drive& d=drives[i];
        if (!jobs[d.job].paused && (jobs[d.job].type==HAUL || mtype(d.m)==M_LOADER)) moving=true;
    }
    if (!moving) { mapped=surveying=false; surveyCursor={}; return; }
    if (!mapped || clockTick%60==0) surveying=true;
    if (surveying && surveyCursor.advance(site,updating)) {
        std::swap(obstacles,updating);
        mapped=true;
        surveying=false;
    }
}
static float height(float x,float z) {
    return dry(g_site,x,z) ? ml_ground(g_site,x,z) : NAN;
}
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

#include "crew_traffic.hpp"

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

static bool crewPlanDue(int slot) {
    auto& remaining=guidance::nav[slot].cooldown;
    if (remaining>0) { --remaining; return false; }
    remaining=60;
    return true;
}

// Give the closest approaching truck the bay before either crosses the
// backend's 8 m occupancy threshold. Break ties by slot, independent of tick order.
static int taken(const Stick& s,const Drive& self) {
    auto p=pose(self.m);
    float range=dxz(p.x,p.z,s.x,s.z);
    if (range>=CLEAR && ap_taken(s,self)) return 1;
    for (int i=0;i<nd;++i) {
        auto& other=drives[i];
        if (other.m==self.m || jobs[other.job].type!=HAUL) continue;
        auto q=pose(other.m);
        float away=dxz(q.x,q.z,s.x,s.z);
        auto& stop=jobs[other.job].st[0];
        if (other.phase!=TO_LOAD || jobs[other.job].paused || dxz(stop.x,stop.z,s.x,s.z)>4) {
            if (away<CLEAR) return 1;
            continue;
        }
        if (away<30 && (away<range || (away==range && other.idx<self.idx))) return 1;
    }
    return 0;
}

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
    if (blocked(p,2.65f) || !dry(g_site,p.x,p.z)) return ar_cost[c]=INFINITY;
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
        if (guidance::blocked({x,z},2.15f) || !prairie::nav::dry(g_site,x,z)) weight=INFINITY;
        else weight=nearWork ? 1.f : std::max(1.f,guidance::shoulderCost({x,z},soil(x,z)));
    }
    return cost*weight;
}

static int plan(Drive& d,float x,float z,float yaw,const Stick& to,float facing,float offset) {
    using namespace guidance;
    const bool real=d.m && driver(d.m)>=0;
    heavy=real && (d.phase==TO_UNLOAD || d.load>1);
    Stick stop=to;
    if (real && orders[d.job].quick && d.phase==TO_LOAD &&
        (to.x-x)*sinf(facing)+(to.z-z)*cosf(facing)<-6) stop.back=1;
    if (real) g_nobst=machines_around(d.m,to.x,to.z,9,g_obst,96);
    int ok=0;
    for (int attempt=0;attempt<3;++attempt) {
        tiltIndex=-1;
        if (!ap_plan(d,x,z,yaw,stop,facing,offset)) {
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
        if (ok) { monitor.failed=0; monitor.cooldown=0; }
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
        if (!guidance::aligned(d,target)) {
            d.np=0;
            d.replan=1;
            d.travel=0;
            snprintf(d.status,sizeof d.status,"Short of marker, replanning");
            if (++guidance::nav[d.idx].misses>=3)
                guidance::ask(d,nullptr,"Cannot line up at the marker");
            return;
        }
    }
    if (!guidance::bayClear(d)) {
        d.np=0;
        d.replan=1;
        guidance::ask(d,nullptr,"Unsafe ground under the truck at the stop");
        return;
    }
    ap_arrived(d);
}

// Keep the brakes set while tipping. A blind forward/reverse jolt near
// the drop edge or another operator is a bad way to free a stuck load.
static void tipTruck(Drive& d,uint8_t* in) {
    using namespace guidance;
    halt(in);
    auto& m=nav[d.idx];
    d.load=payload_t(d.m);
    if (d.wait>300) {
        if (!aligned(d,jobs[d.job].st[1]) || (d.wait==TIP_TICKS && !bayClear(d))) {
            ask(d,in,"Check dump alignment and ground");
            return;
        }
        Pos rear=bedCentre(d.m);
        if (d.wait==TIP_TICKS && m.settling<.5f) {
            if (!m.settling || distance(m.tipPosition,rear)>.05f) {
                m.tipPosition=rear;
                m.settling=0;
            }
            m.settling+=float(g_dt);
            if ((m.idle+=float(g_dt))>8) ask(d,in,"Truck still rolling at dump");
            return;
        }
        float lock;
        float yaw=ml_yaw(d.m)+steer_now(d.m,&lock);
        if (yieldToTraffic(d,in,occupied(d,along(rear,yaw,2),along(rear,yaw,-5),2.3f))) return;
    }
    float lift=d.wait>300 ? 1.f : -1.f;
    memcpy(in+IN_LIFT,&lift,4);
    snprintf(d.status,sizeof d.status,"%s, %.2f t left",lift>0 ? "Tipping" : "Lowering bed",d.load);
    m.tipFrac+=60*float(g_dt);
    int elapsed=int(m.tipFrac);
    m.tipFrac-=elapsed;
    d.wait-=elapsed;
    if (d.wait>0) return;
    if (fabsf(tipAngle(d.m))>.07f) {
        d.wait=1;
        if ((m.lowering+=float(g_dt))>4) ask(d,in,"Bed still raised. Check hydraulics and resume");
        return;
    }
    if (d.load>std::min(.05f,.05f*d.load0)) {
        d.wait=TIP_TICKS;
        ask(d,in,"Material still in bed. Check and resume to retry");
        return;
    }
    auto& order=orders[d.job];
    if (order.quick && (!order.repeat || order.finish)) {
        order.stopped="Dump cycle finished";
        setOrder(d.job,PAUSED);
        return;
    }
    leg(d,TO_LOAD);
}

static void drive(Drive& d,uint8_t* in) {
    using namespace guidance;
    if (!readyToWork(d,in)) return;
    auto& m=nav[d.idx];
    if (m.phase!=d.phase || m.help) { m={}; m.phase=d.phase; }
    if (d.phase==TIPPING) { tipTruck(d,in); return; }
    if (fabsf(tipAngle(d.m))>.07f) {
        halt(in);
        float down=-1;
        memcpy(in+IN_LIFT,&down,4);
        if ((m.lowering+=float(g_dt))>9) ask(d,in,"Cannot lower truck bed");
        return;
    }
    m.lowering=0;
    if (d.phase==LOADING) {
        halt(in);
        d.load=payload_t(d.m);
        auto& job=jobs[d.job];
        m.fullTime=job.fill_t>0 && d.load>=job.fill_t ? m.fullTime+float(g_dt) : 0;
        if (m.fullTime>=2 && !d.leave) d.leave=LEAVE_TICKS;
        if (d.leave) {
            m.releaseTime+=float(g_dt);
            d.leave=std::max(1,LEAVE_TICKS-int(m.releaseTime*60));
        }
        snprintf(d.status,sizeof d.status,"%s",d.leave ? "Full, clearing bucket" : "Waiting for material");
        if (!d.go && d.leave!=1) return;
        Pos rear=bedCentre(d.m);
        bool transfer=false;
        for (int i=0;i<nd;++i) {
            auto& op=drives[i];
            if (nav[op.idx].receiving==d.m && (op.wl.step==W_DUMP || op.dg.step==D_DUMP))
                transfer=true;
        }
        if (yieldToTraffic(d,in,transfer || occupied(d,rear,along(rear,ml_yaw(d.m),6),2))) return;
        d.go=d.leave=0;
        m.releaseTime=0;
        if (orders[d.job].quick && d.load<=.01f) return;
        d.load0=d.load;
        leg(d,TO_UNLOAD);
        return;
    }
    if (d.phase==TO_UNLOAD && (payload_t(d.m)<.5f*d.load0 ||
                              (orders[d.job].quick && payload_t(d.m)<=.01f))) {
        ask(d,in,"Load lost on route. Check truck and recover manually");
        return;
    }
    bool driving=d.phase==TO_LOAD || d.phase==TO_UNLOAD;
    ap_drive(d,in);
    if (jobs[d.job].paused || d.phase!=m.phase) { halt(in); return; }
    if (!driving || d.np<2) { halt(in); return; }
    float x,z,yaw;
    ref(d.m,&x,&z,&yaw);
    Pos here{x,z};
    float dt=float(g_dt);
    float v=std::hypot(d.vx,d.vz);
    auto lim=limits(d.phase==TO_UNLOAD || d.load>1);
    float stop=v*.5f+v*v/(2*lim.brake);
    auto p=pose(d.m);
    if (d.phase==TO_LOAD && dxz(x,z,jobs[d.job].st[0].x,jobs[d.job].st[0].z)<30 &&
        taken(jobs[d.job].st[0],d)) {
        halt(in);
        d.travel=0;
        if ((m.idle+=dt)>120) ask(d,in,"Pickup still occupied. Check truck queue");
        return;
    }
    float power=lever(in,IN_THROTTLE);
    bool reverse=power<0 || (power==0 && d.path[d.i].rev);
    Pos lead=reverse ? here : Pos{float(p.x),float(p.z)};
    Pos nose=along(lead,reverse ? yaw : ml_yaw(d.m),(reverse ? -1:1)*(3.4f+stop));
    if (yieldToTraffic(d,in,occupied(d,lead,nose,2.f))) return;
    if ((m.nextScan-=dt)<=0) {
        m.nextScan=.15f;
        Verdict vcheck=check(d,here,d.i,9+stop,lim);
        if (vcheck.risk==Danger::none) {
            // Include the real leading axle on curves, shunts and reversals.
            auto swept=inspect(lead,along(lead,reverse ? yaw : ml_yaw(d.m),reverse ? -2.5f : 2.5f),
                               lim,height,solid);
            if (swept.risk!=Danger::none) vcheck=swept;
            else vcheck.speed=std::min(vcheck.speed,swept.speed);
        }
        if (vcheck.risk!=Danger::none) {
            divert(d,in,vcheck.spot,reason(vcheck.risk));
            return;
        }
        m.speed=vcheck.speed;
    }
    limitSpeed(in,v,m.speed);
    if (!traction(d,in)) return;
    // Bound gear hunting, rollback and repeated near-stop replans even
    // when the wheels move enough to fool the short stall detector.
    const auto& goal=jobs[d.job].st[d.phase==TO_UNLOAD];
    float remaining=dxz(p.x,p.z,goal.x,goal.z);
    if (remaining<m.frontier-.75f) { m.frontier=remaining; m.idle=0; }
    else if ((m.idle+=dt)>45) {
        ask(d,in,"No progress toward stop. Check queue or turn space");
        return;
    }
    if (m.effort.stalled(here,lever(in,IN_THROTTLE),lever(in,IN_BRAKE),dt,yaw)) {
        divert(d,in,along(here,yaw,power>0 ? 7.f : -5.f),"a stall");
    }
}

// Stay with the truck that accepted the bucket. A different truck at the
// same marker is not a continuation of the same transfer.
static uintptr_t receivingTruck(const Drive& d,bool leaving=false) {
    int target=jobs[d.job].target;
    if (target<0 || target>=nj || jobs[target].paused || jobs[target].type!=HAUL) return 0;
    for (int i=0;i<nd;++i) {
        const auto& h=drives[i];
        if (h.job==target && h.phase==LOADING && (!h.leave || leaving) &&
            payload_t(h.m)>=0 && guidance::aligned(drives[i],jobs[target].st[0])) return h.m;
    }
    return 0;
}

static bool transferSafe(Drive& d,uint8_t* in,uintptr_t truck) {
    using namespace guidance;
    auto& m=nav[d.idx];
    if (!truck || truck!=m.receiving) {
        ask(d,in,"Truck moved during transfer. Check bucket and bed");
        return false;
    }
    Pos bed=bedCentre(truck);
    return !yieldToTraffic(d,in,occupied(d,bed,bed,2.1f,truck));
}

static void wload(Drive& d,uint8_t* in) {
    using namespace guidance;
    if (!readyToWork(d,in) || d.phase!=DIGGING) { halt(in); return; }
    auto& m=nav[d.idx];
    auto& w=d.wl;
    uintptr_t bucket=carried(d.m);
    if (!loaderBucket(bucket) || (w.bk && bucket!=w.bk) || !valid(pose(bucket)) ||
        !std::isfinite(at<float>(d.m,WL_LIFT)+at<float>(d.m,WL_TILT))) {
        ask(d,in,"Check loader bucket and arms before resuming");
        return;
    }
    if (m.help) {
        if (w.step==W_GO) w.step=W_PICK;
        if (w.step==W_HAUL || w.step==W_DUMP) w.step=W_WAIT;
        w.t=0;
        m={};
    }
    int before=w.step;
    auto p=pose(d.m);
    Pos here{float(p.x),float(p.z)};
    float yaw=ml_yaw(d.m);
    const bool backing=before==W_BACK || before==W_AWAY || before==W_RETRY ||
                       (before==W_WAIT && (w.bx || w.bz) && w.t*g_dt<15);
    const bool forward=before==W_GO || before==W_HAUL || before==W_FILL || before==W_CURL;
    auto truck=receivingTruck(d,before==W_DUMP);
    if (before==W_DUMP && !transferSafe(d,in,truck)) return;
    if (backing || forward) {
        float f[3]={};
        ml_forward(bucket,f);
        if (!std::isfinite(f[0]+f[2])) { ask(d,in,"Check loader steering"); return; }
        float heading=backing ? yaw : atan2f(f[0],f[2]);
        Pos start=backing ? here : along(here,yaw,WL_REAR);
        Pos end=along(start,heading,backing ? -5.f : 7.f);
        if (yieldToTraffic(d,in,occupied(d,start,end,1.9f,before==W_HAUL ? truck : 0))) return;
        if ((m.nextScan-=float(g_dt))<=0) {
            m.nextScan=.12f;
            for (int k=1;k<=(backing ? 5 : 7);++k) {
                Pos q=along(start,heading,backing ? -k : k);
                if (wetAcross(q,heading,1.65f)) { ask(d,in,"Water or unknown loader path"); return; }
                if (solid(q,1.95f)) { ask(d,in,"Loader path obstructed"); return; }
                // Allow the teeth to enter the selected pile, never a tree.
                if (before==W_FILL || before==W_CURL || (before==W_GO && dxz(q.x,q.z,w.ax,w.az)<4)) continue;
                auto v=inspect(start,q,limits(true,true),height,solid);
                if (v.risk!=Danger::none) { ask(d,in,reason(v.risk)); return; }
            }
        }
    }
    ap_wload(d,in);
    if (m.phase!=w.step) {
        m.phase=w.step;
        m.effort={};
        m.nextScan=0;
        m.traffic=0;
    }
    if (w.step==W_DUMP && before!=W_DUMP) m.receiving=truck;
    if (before==W_DUMP && w.step!=W_DUMP) {
        if (payload_t(truck)<=w.t0+.01f) {
            ask(d,in,"Bucket tipped without a load gain. Check bed reach");
            return;
        }
        m.cycle=0;
    }
    if (before==W_CURL && w.step!=W_CURL) {
        if (w.n>=100) m.empty=0;
        else if (++m.empty>=3) { ask(d,in,"Three empty scoops. Check cut and bucket"); return; }
    }
    if (w.step!=W_WAIT && w.step!=W_DONE && (m.cycle+=float(g_dt))>180) {
        ask(d,in,"Loader has not completed a bucket. Check approach");
        return;
    }
    if (d.np<2 && (w.step==W_GO || (w.step==W_HAUL && w.t>1))) {
        ask(d,in,"No clear loader approach");
        return;
    }
    if ((backing || before==W_GO || before==W_HAUL) && !traction(d,in)) return;
    if ((backing || before==W_GO || before==W_HAUL) &&
        m.effort.stalled(here,lever(in,IN_THROTTLE),lever(in,IN_BRAKE),float(g_dt),yaw))
        ask(d,in,"Loader stalled. Check clearance");
}

static void grade(Drive& d,uint8_t* in) {
    using namespace guidance;
    if (!readyToWork(d,in) || d.phase!=GRADING) { halt(in); return; }
    auto& m=nav[d.idx];
    if (m.help) m={};
    auto p=pose(d.m);
    Pos here{float(p.x),float(p.z)};
    float yaw=ml_yaw(d.m);
    if (yieldToTraffic(d,in,occupied(d,along(here,yaw,-4),along(here,yaw,6),2.3f))) return;
    if ((m.nextScan-=float(g_dt))<=0) {
        m.nextScan=.12f;
        for (int k=-6;k<=6;++k) {
            if (wetAcross(along(here,yaw,k*.5f),yaw,1.6f)) {
                ask(d,in,"Water or unknown ground near tracks");
                return;
            }
        }
    }
    float blade[3];
    if (!blade_edge(d.m,blade) || !std::isfinite(blade[0]+blade[1]+blade[2])) {
        ask(d,in,"Cannot locate dozer blade");
        return;
    }
    ap_grade(d,in);
}

static void dig(Drive& d,uint8_t* in) {
    using namespace guidance;
    if (!readyToWork(d,in) || d.phase!=DIGGING) { halt(in); return; }
    auto& m=nav[d.idx];
    if (m.help) {
        if (d.dg.step==D_DUMP || d.dg.step==D_SWING) {
            d.dg.step=D_WAIT;
            d.dg.t=0;
        }
        m={};
    }
    int before=d.dg.step;
    auto truck=receivingTruck(d,before==D_DUMP);
    if (before==D_SWING && truck) {
        auto p=pose(d.m);
        float reach=distance({float(p.x),float(p.z)},bedCentre(truck))+BED_PAST;
        if (reach<4.5f || reach>8.3f || d.dg.t*g_dt>19) {
            ask(d,in,"Cannot reach the bed. Check excavator placement");
            return;
        }
    }
    if (before==D_DUMP && !transferSafe(d,in,truck)) return;
    auto p=pose(d.m);
    Pos here{float(p.x),float(p.z)};
    Pos lip{float(at<double>(d.m,EXC_LIP)),float(at<double>(d.m,EXC_LIP+16))};
    if (!(distance(here,lip)<15)) { ask(d,in,"Check excavator bucket position"); return; }
    if (before!=D_DUMP && yieldToTraffic(d,in,occupied(d,here,lip,1.4f,truck))) return;
    ap_dig(d,in);
    if (before!=D_DUMP && d.dg.step==D_DUMP) m.receiving=truck;
    if (before==D_DUMP && d.dg.step!=D_DUMP && payload_t(truck)<=d.dg.t0+.01f)
        ask(d,in,"Excavator tipped without a load gain. Check reach");
}
