#pragma once
// Included by the adapter in its private namespace, after the backend types.
using prairie::crew::Point;
using prairie::crew::Ray;
using prairie::crew::Layout;

struct Candidate { int slot=-1; uintptr_t machine=0; };
struct Draft {
    bool pile=false,flip=false,repeat=false,clicked=false,replan=false;
    int count=0;
    Ray ray{};
    Point source{},target{};
    Layout plan{};
    Candidate truck{},loader{};
    const char* warning=nullptr;
};
Draft draft;
struct Order {
    bool quick=false,repeat=false,finish=false;
    const char* stopped=nullptr;
};
Order orders[MAX_JOBS];
Point positions[256];
uintptr_t inspected[256];

int partner(int haul) {
    for (int i=0;i<nj;++i)
        if (orders[i].quick && jobs[i].type==LOAD && jobs[i].target==haul) return i;
    return -1;
}

Drive* assignedTo(int k) {
    for (int i=0;i<nd;++i) if (drives[i].job==k) return &drives[i];
    return nullptr;
}

void setOrder(int k,int state) {
    jobs[k].paused=state;
    int l=partner(k);
    if (l>=0) jobs[l].paused=state;
    g_nheld=0;
}

void removeOrder(int k) {
    int l=partner(k);
    if (l>=0) del_job(l);
    del_job(k);
    g_nheld=0;
    ++g_ver;
}

void clearOrders() {
    draft={};
    for (int k=nj-1;k>=0;--k) if (orders[k].quick) del_job(k);
}

bool eligible(Candidate c,int type) {
    int i=c.slot;
    return i>=0 && i<g_nmach && c.machine && c.machine==inspected[i] && c.machine==g_mach[i].m && present[i] &&
           c.machine!=g_cur && g_mach[i].type==type && driver(c.machine)<0;
}

Candidate nearestWorker(int type,Point p) {
    Candidate best;
    float shortest=INFINITY;
    for (int i=0;i<g_nmach;++i) {
        Candidate c{i,g_mach[i].m};
        if (!eligible(c,type)) continue;
        float d=dxz(p.x,p.z,positions[i].x,positions[i].z);
        if (d<shortest) { shortest=d; best=c; }
    }
    return best;
}

// Consume clicks at a physics boundary. The render callback never reads a site.
void survey() {
    auto height=[](float x,float z) { return ml_ground(g_site,x,z); };
    if (draft.clicked) {
        draft.clicked=false;
        auto point=prairie::crew::aimGround(draft.ray,height);
        if (!point) {
            draft.warning="No ground hit. Point closer or lower.";
            return;
        }
        draft.warning=nullptr;
        if (draft.count==0) {
            draft.source=*point;
            draft.count=1;
            return;
        }
        draft.target=*point;
        draft.count=2;
        draft.replan=true;
    }
    if (draft.count!=2) return;
    for (int i=0;i<g_nmach;++i) {
        const Mach& m=g_mach[i];
        inspected[i]=0;
        if (present[i] && (m.type==M_HAULER || m.type==M_LOADER)) {
            if (m.type==M_HAULER) {
                float tonnes=payload_t(m.m);
                if (!(tonnes>=0 && tonnes<=.05f)) continue;
            } else if (!loaderBucket(carried(m.m))) continue;
            inspected[i]=m.m;
            if (!draft.replan) continue;
            auto p=pose(m.m);
            positions[i]={float(p.x),float(p.y),float(p.z)};
        }
    }
    if (!draft.replan) return;
    draft.replan=false;
    draft.plan=prairie::crew::layout(draft.source,draft.target,draft.pile,draft.flip,
                                    HINGE_F+BED_BACK,height);
    for (Point p : {draft.source,draft.plan.pickup,draft.plan.pickupCab,draft.plan.dump,draft.plan.dumpCab})
        if (!draft.plan.error && !prairie::nav::dry(g_site,p.x,p.z))
            draft.plan.error="Water or unknown ground at a work point";
    draft.truck=nearestWorker(M_HAULER,draft.plan.pickup);
    if (draft.pile) draft.loader=nearestWorker(M_LOADER,draft.source);
}

const char* pending() {
    if (draft.count!=2 || draft.replan || draft.clicked) return "Select two points";
    if (draft.plan.error) return draft.plan.error;
    if (nj+1+draft.pile>MAX_JOBS || nd+1+draft.pile>MAX_DRIVES) return "No free job or operator slots";
    if (!eligible(draft.truck,M_HAULER)) return "Select an empty, idle stock hauler";
    if (draft.pile && !eligible(draft.loader,M_LOADER)) return "Select an idle stock wheel loader with a bucket";
    return nullptr;
}

bool sendOrder() {
    if (pending()) return false;
    int k=add_job(HAUL);
    if (k<0) return false;
    auto& plan=draft.plan;
    auto& j=jobs[k];
    j.fill_t=8;
    snprintf(j.name,sizeof j.name,"%s #%d",draft.pile ? "Move pile" : "Haul for me",draft.truck.slot);
    orders[k].quick=true;
    orders[k].repeat=draft.repeat;
    for (int w=0;w<2;++w) {
        Point p=w ? plan.dumpCab : plan.pickupCab;
        auto& st=j.st[w];
        st.x=p.x; st.y=p.y; st.z=p.z;
        st.yaw=plan.yaw; st.set=1;
    }
    if (!assign(draft.truck.slot,k)) { removeOrder(k); return false; }
    if (draft.pile) {
        int l=add_job(LOAD);
        if (l<0) { removeOrder(k); return false; }
        orders[l].quick=true;
        Job& cut=jobs[l];
        snprintf(cut.name,sizeof cut.name,"Pile #%d",draft.loader.slot);
        cut.target=k;
        if (!assign(draft.loader.slot,l)) { removeOrder(k); return false; }
        cut.na=prairie::crew::sides;
        static_assert(prairie::crew::sides<=MAX_AREA);
        for (int i=0;i<cut.na;++i) {
            Point p=prairie::crew::edge(draft.source,i);
            auto* q=cut.area[i];
            q[0]=p.x; q[1]=plan.floor; q[2]=p.z; q[3]=plan.floor;
        }
        fit_plane(cut);
    }
    setOrder(k,RUNNING);
    ++g_ver;
    draft={};
    g_view=0;
    return true;
}

void checkOrders() {
    for (int k=0;k<nj;++k) {
        Order& o=orders[k];
        if (!o.quick || jobs[k].type!=HAUL || o.stopped) continue;
        Drive* truck=assignedTo(k);
        int l=partner(k);
        Drive* loader=assignedTo(l);
        if (!truck || (l>=0 && !loader)) o.stopped="Operator released";
        else if (truck->fell) o.stopped="Recover truck manually";
        else if (jobs[k].paused) continue;
        else if (loader && loader->wl.step==W_DONE) {
            o.finish=true;
            if (truck->phase==LOADING) {
                if (truck->load>.01f) truck->go=1;
                else o.stopped="No more material above the cut";
            }
        }
        if (o.stopped) setOrder(k,PAUSED);
        else if (loader && !o.repeat && (truck->leave || truck->phase==TO_UNLOAD || truck->phase==TIPPING) &&
                 (loader->wl.step==W_PICK || loader->wl.step==W_DONE))
            jobs[l].paused=PAUSED;
    }
}
