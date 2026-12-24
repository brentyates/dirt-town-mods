#pragma once
// Included inside guidance. These tests complement the path search, especially
// inside the pickup and dump bays and while a loader is backing away.
static bool valid(Pose p) {
    return std::abs(p.x)<1e6 && std::abs(p.z)<1e6 && std::abs(p.y)<1e5;
}

// Cross-section at the two tracks or tyres and the centre of the machine.
// Kept separate from the grade limits so tools can still enter a dry pile.
static bool wetAcross(Pos centre,float yaw,float halfWidth) {
    float x=halfWidth*cosf(yaw),z=-halfWidth*sinf(yaw);
    for (float offset : {-1.f,-.5f,0.f,.5f,1.f})
        if (!dry(g_site,centre.x+offset*x,centre.z+offset*z)) return true;
    return false;
}

// CF5E's diagnostic converts the bed angle from radians to degrees. The
// isolated retail fixture checks the field next to gate and payload.
static float tipAngle(uintptr_t m) { return at<float>(m,0x13f4); }

static bool readyToWork(Drive& d,uint8_t* in) {
    if (jobs[d.job].paused) { if (in) halt(in); return false; }
    if (surveying && !mapped) {
        if (in) halt(in);
        snprintf(d.status,sizeof d.status,"Checking timber and rocks");
        return false;
    }
    auto p=pose(d.m);
    float ground=valid(p) ? ml_ground(g_site,p.x,p.z) : NAN;
    if (!std::isfinite(ground) || !(fabsf(ml_yaw(d.m))<100) || p.y<ground-5 || p.y<-100) {
        ask(d,in,"Check machine position and ground");
        return false;
    }
    if (!dry(g_site,p.x,p.z)) {
        ask(d,in,"Water or unverified ground under machine");
        return false;
    }
    if (jobs[d.job].type==HAUL) {
        for (auto& stop:jobs[d.job].st) {
            if (stop.set && (!(fabsf(stop.x)<1e6f && fabsf(stop.z)<1e6f) ||
                (!std::isnan(stop.yaw) && !(fabsf(stop.yaw)<100)))) {
                ask(d,in,"Check pickup and dump coordinates");
                return false;
            }
        }
        float lock;
        float art=steer_now(d.m,&lock);
        if (!(fabsf(tipAngle(d.m))<2 && payload_t(d.m)>=0 && fabsf(art)<2 && lock>=0 && lock<2)) {
            ask(d,in,"Check truck bed, payload and steering");
            return false;
        }
    }
    return true;
}

static bool traction(Drive& d,uint8_t* in) {
    float power=lever(in,IN_THROTTLE);
    auto& spin=nav[d.idx].spin;
    if (!spin.excessive(grip(d.m),power,lever(in,IN_BRAKE),float(g_dt))) return true;
    if (spin.seconds>4) {
        ask(d,in,"Persistent wheelspin. Check soil and slope");
        return false;
    }
    power=std::clamp(power,-.6f,.6f);
    memcpy(in+IN_THROTTLE,&power,4);
    d.travel=0;
    d.wl.ti=0;
    return true;
}

static Pos along(Pos p,float yaw,float metres) {
    return {p.x+metres*sinf(yaw),p.z+metres*cosf(yaw)};
}

static Pos bedCentre(uintptr_t machine) {
    auto p=pose(machine);
    float yaw=ml_yaw(machine),lock;
    Pos hinge=along({float(p.x),float(p.z)},yaw,-HINGE_F);
    return along(hinge,yaw+steer_now(machine,&lock),-BED_BACK);
}

// Check a swept capsule, including traffic the planner omits at both
// endpoints. Test the articulated rear separately from the cab.
static bool occupied(Drive& d,Pos a,Pos b,float width,uintptr_t receiver=0) {
    float dx=b.x-a.x,dz=b.z-a.z;
    auto hits=[&](Pos p,float r) {
        float u=std::clamp(((p.x-a.x)*dx+(p.z-a.z)*dz)/std::max(.001f,dx*dx+dz*dz),0.f,1.f);
        return distance(p,{a.x+dx*u,a.z+dz*u})<width+r;
    };
    size_t n=0;
    auto list=ml_machines(g_site,&n);
    if (!list || !n || n>4096) return true;
    for (size_t i=0;i<n;++i) {
        auto m=list[i];
        if (m==receiver || crewIgnore(d.m,m)) continue;
        auto p=pose(m);
        if (!valid(p)) return true;
        Pos at{float(p.x),float(p.z)};
        bool walker=ml_is_walker(m);
        float radius=walker ? .8f : 2.6f;
        if (hits(at,radius) || (i<size_t(tracked) && traffic[i].crosses(m,at,radius,hits))) return true;
        if (walker) continue;
        if (distance(at,a)>distance(a,b)+14) continue;
        if (mtype(m)==M_HAULER) {
            Pos rear=bedCentre(m);
            if (!std::isfinite(rear.x+rear.z) || hits(rear,2.65f) ||
                (i<size_t(tracked) && traffic[i].crosses(m,rear,2.65f,hits)) ||
                hits({(at.x+rear.x)*.5f,(at.z+rear.z)*.5f},2.1f)) return true;
        } else if (mtype(m)==M_LOADER) {
            uintptr_t tool=carried(m);
            if (tool) {
                auto q=pose(tool);
                if (!valid(q) || hits({float(q.x),float(q.z)},1.9f)) return true;
            }
        }
    }
    return false;
}

static bool yieldToTraffic(Drive& d,uint8_t* in,bool busy) {
    auto& state=nav[d.idx];
    if (!busy) { state.traffic=0; return false; }
    halt(in);
    d.travel=d.wl.ti=0;
    snprintf(d.status,sizeof d.status,"Waiting for clearance");
    state.traffic+=float(g_dt);
    if (state.traffic>=20) ask(d,in,"Traffic blocked for 20 s. Clear the way and resume");
    return true;
}

static bool aligned(Drive& d,const Stick& target) {
    Pose p=pose(d.m);
    if (!(dxz(p.x,p.z,target.x,target.z)<2.f)) return false;
    if (!std::isfinite(target.yaw)) return true;
    Pos aim=along({target.x,target.z},target.yaw,-(HINGE_F+BED_BACK));
    return distance(bedCentre(d.m),aim)<1.8f;
}

static bool bayClear(Drive& d) {
    Pos rear=bedCentre(d.m);
    Pose p=pose(d.m);
    Pos cab{float(p.x),float(p.z)};
    auto lim=limits(true);
    return inspect(rear,cab,lim,height,solid).risk==Danger::none &&
           inspect(cab,along(cab,ml_yaw(d.m),2),lim,height,solid).risk==Danger::none;
}
