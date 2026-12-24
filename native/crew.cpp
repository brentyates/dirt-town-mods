// Optional single-player Mac extension. The external Autopilot checkout is
// adapted in a temporary directory by build_crew.py, never in this tree.
#include "crew.hpp"
#include "crew_points.hpp"
#include "crew_motion.hpp"
#include "mac_build.hpp"
#include <macloader.h>
#include <imgui.h>
#include <imgui_internal.h>
static_assert(IMGUI_VERSION_NUM==19290);

#undef ML_MOD_START
static bool crewPlanDue(int);
static bool crewIgnore(uintptr_t,uintptr_t);
static void crewCheckSeat(uintptr_t);
static float crewLoaderCost(int,float,float,bool,float);
#undef ML_MOD_SWITCHED
#define ML_MOD_START static void unused_start
#define ML_MOD_SWITCHED static void backend_switched
#define ml_place(...) (-1)
#include "crew_backend.inc"
#undef ml_place
#include "crew_ground.hpp"

// The roster includes stored walkers and a wheel loader's own bucket.
// Do not exempt other tools, detached buckets or the current player.
static bool crewIgnore(uintptr_t self,uintptr_t other) {
    if (!other || other==self) return true;
    if (other==g_cur) return false;
    if (prairie::nav::at<uint8_t>(other,0xa1)==1) return true;
    return self && carried(self)==other;
}

static bool loaderBucket(uintptr_t tool) {
    if (!tool) return false;
    // Both stock class names fit the short string at machine + 8. The
    // backend's 15-character display label truncates them.
    auto name=reinterpret_cast<const char*>(tool+8);
    return !memcmp(name,"large_loader_bucket",sizeof "large_loader_bucket") ||
           !memcmp(name,"large_loader_2_bucket",sizeof "large_loader_2_bucket");
}
namespace guidance { static void newDriver(int); }

namespace {
using prairie::crew::Roster;
using prairie::crew::Task;
using prairie::crew::Plan;
bool ready=false, active=false, present[256]={};
int dropped=0;

Roster roster(uintptr_t site) {
    size_t n=0;
    auto* list=ml_machines(site,&n);
    return {list,n,*reinterpret_cast<const int32_t**>(site+0x14bd8),
            *reinterpret_cast<const size_t*>(site+0x14be0),
            *reinterpret_cast<const int32_t*>(site+0x14bd4),ml_controlled(site)};
}

bool fits(int task,int kind) {
    switch(task) {
    case HAUL: return kind==M_HAULER;
    case LOAD: return kind==M_LOADER || kind==M_EXCAVATOR;
    case GRADE: return kind==M_DOZER;
    default: return false;
    }
}

int driver(uintptr_t m) {
    for (int i=0;i<nd;++i) if (drives[i].m==m) return i;
    return -1;
}

void clearOrders();
bool isQuick(int k);

const char* needs(const Job& j) {
    const auto& a=g_ga[j.garea & 7];
    return Plan{j.type==HAUL ? Task::Haul : j.type==LOAD ? Task::Load : Task::Grade,
                bool(j.st[0].set),bool(j.st[1].set),bool(a.road),a.n,
                j.target>=0 && j.target<nj && jobs[j.target].type==HAUL && !isQuick(j.target)}.missing();
}

void standDown() {
    nd=g_nheld=0;
    clearOrders();
    for (int i=0;i<nj;++i) jobs[i].paused=STOPPED;
}

void pauseAll() {
    g_nheld=0;
    for (int i=0;i<nj;++i)
        if (jobs[i].paused==RUNNING) jobs[i].paused=PAUSED;
}

void release(int i) {
    const int job=drives[i].job;
    del_drive(i);
    g_nheld=0;
    for (int k=0;k<nd;++k) if (drives[k].job==job) return;
    if (job>=0 && job<nj) jobs[job].paused=STOPPED;
}

bool assign(int slot,int job) {
    if (!active || slot<0 || slot>=g_nmach || !present[slot] ||
        job<0 || job>=nj || nd>=MAX_DRIVES) return false;
    const auto& mc=g_mach[slot];
    if (!mc.m || mc.m==g_cur || driver(mc.m)>=0 || !fits(jobs[job].type,mc.type)) return false;
    Drive& d=drives[nd++];
    guidance::newDriver(slot);
    memset(&d,0,sizeof d);
    d.idx=slot;
    d.job=job;
    d.m=mc.m;
    snprintf(d.kind,sizeof d.kind,"%s",mc.kind);
    return true;
}

#include "crew_orders.hpp"
bool isQuick(int k) { return orders[k].quick; }
} // namespace

#include "crew_route.hpp"

namespace {

// Called before the game consumes held inputs and again after the simulation.
// Never look up a replacement by class, and discard buffered levers on handoff.
bool guard(uintptr_t site) {
    if (!site || g_off || site!=g_site || !g_named || !strcmp(g_site_name,"start")) {
        standDown();
        return false;
    }
    static uintptr_t lastSite;
    static uint32_t previous;
    uint32_t now=prairie::nav::at<uint32_t>(site,0x162fc);
    bool rewind=site==lastSite && now<previous && previous-now<0x80000000u;
    lastSite=site;
    previous=now;
    if (rewind) {
        standDown();
        guidance::reset();
        put_away();
        g_named=0;
        g_site_name[0]=0;
        return false;
    }
    const auto r=roster(site);
    // 0x162fc advances with physics ticks. Only the ownership roster
    // tells us whether another player owns equipment here.
    if (!r.local()) {
        standDown();
        return false;
    }
    g_cur=r.occupied;
    for (int i=nd-1;i>=0;--i) {
        const auto& d=drives[i];
        if (!r.available(d.idx,d.m) || prairie::nav::at<uint8_t>(d.m,0xa1)==1 || d.job<0 || d.job>=nj ||
            !fits(jobs[d.job].type,mtype(d.m)) || strcmp(kind_of(d.m),d.kind)) {
            release(i);
            ++dropped;
        }
    }
    checkOrders();
    return true;
}

void crewWake(uintptr_t site) {
    if (!nd && !g_nheld) { real_wake(site); return; }
    if (!guard(site)) { real_wake(site); return; }
    // Job deletion and manual handoff can occur between step and wake.
    for (int h=g_nheld-1;h>=0;--h) {
        int i=driver(g_held[h].m);
        if (i<0) g_held[h]=g_held[--g_nheld];
        else if (jobs[drives[i].job].paused) guidance::halt(g_held[h].in);
    }
    my_wake(site);
}

void crewStep(uintptr_t site) {
    if (!site || g_off) return;
    if (site!=g_site) {
        guidance::reset();
        standDown();
        put_away();
        g_site_name[0]=0;
        g_nmach=0;
        dropped=0;
    }
    bool local=guard(site);
    if (local) guidance::rememberPlayer(g_cur);
    if (active && !nd && !g_on && !g_nheld && site==g_site && local) {
        // With no jobs and the board closed, skip all route previews,
        // type scans, grade samples and machine hooks.
        if (guidance::clockTick%60==0) poll_site();
        g_foot=ml_is_walker(g_cur);
        return;
    }
    guidance::observe(site);
    step(site);
    active=guard(site);
    if (!active) { put_away(); return; }
    const auto r=roster(site);
    for (int i=0;i<g_nmach;++i) present[i]=r.available(i,g_mach[i].m) && !prairie::nav::at<uint8_t>(g_mach[i].m,0xa1);
    if (g_on && g_view==3) survey();
}

void crewFrame() {
    if (!active || g_off) return;
    for (const auto name: {"start screen","esc menu","##macmods","settings"}) {
        auto* w=ImGui::FindWindowByName(name);
        if (w && w->Active) { put_away(); return; }
    }
    if (!g_on) { g_view=0; draft={}; }
    const bool opening=!g_on && ImGui::IsKeyPressed(ImGuiKey_0,false);
    if (opening) g_free=1;
    frame();
    if (!g_on) g_free=0;
}
} // namespace

static void crewCheckSeat(uintptr_t m) {
    if (driver(m)>=0 && !g_off) guard(g_site);
}

static void save() {
    // Only regular jobs persist. A temporary pile must never reload as
    // permission to excavate a grade-stick group that happens to be nearby.
    const int count=nd,total=nj;
    static Job original[MAX_JOBS];
    int map[MAX_JOBS];
    memcpy(original,jobs,sizeof(Job)*total);
    nj=0;
    for (int k=0;k<total;++k) {
        map[k]=-1;
        if (!orders[k].quick) { map[k]=nj; jobs[nj++]=original[k]; }
    }
    for (int k=0;k<nj;++k) {
        int& t=jobs[k].target;
        if (jobs[k].type==LOAD) t=t>=0 && t<total ? map[t] : -1;
    }
    nd=g_nheld=0;
    ap_save();
    memcpy(jobs,original,sizeof(Job)*total);
    nj=total;
    nd=count;
}

static void del_job(int k) {
    ap_del_job(k);
    for (int i=k;i<nj;++i) orders[i]=orders[i+1];
    orders[nj]={};
}

static void read_sticks(Job& j) {
    if (!orders[&j-jobs].quick) ap_read_sticks(j);
}

static void switch_site(const char* name) {
    if (!strcmp(name,g_site_name)) return;
    guidance::reset();
    standDown();
    put_away();
    ap_switch_site(name);
    standDown();
    g_view=0;
}

static void hook_vtable(void** table,uintptr_t m) {
    int i=driver(m);
    if (i<0) return;
    ap_hook_vtable(table,m);
    for (int k=0;k<g_nvt;++k) if (g_vts[k].vt==table && table[SLOT_STEP]==(void*)step_hook) return;
    if (!jobs[drives[i].job].paused)
        guidance::ask(drives[i],nullptr,"Machine controls unavailable");
}

static void work(Drive& d) {
    Job& j=jobs[d.job];
    if (!j.paused && !guidance::readyToWork(d,nullptr)) return;
    if (orders[d.job].quick && j.type==LOAD) {
        // The loader uses the private polygon captured at dispatch.
        d.phase=j.paused ? SPAWN : DIGGING;
        return;
    }
    if (j.paused==RUNNING && needs(j)) j.paused=PAUSED;
    if (j.type==HAUL && j.paused==RUNNING && d.phase==SPAWN) {
        if (d.fell) {
            j.paused=PAUSED;
            snprintf(d.status,sizeof d.status,"Recover truck manually");
            return;
        }
        // Plan from the actual bogie position. Never use the game's summon.
        d.phase=TO_LOAD;
        d.replan=1;
    }
    ap_work(d);
    if (d.fell && !j.paused) guidance::ask(d,nullptr,"Recover truck manually");
}

static void use(const float point[3],int hit,int index) {
    if (!g_free && (g_place || g_view==1)) ap_use(point,hit,index);
    else g_click=g_tab=g_f_down=0;
}

extern "C" __attribute__((visibility("default"))) void ml_mod_switched(int on) {
    if (!ready) return;
    standDown();
    active=false;
    backend_switched(on);
}

extern "C" __attribute__((visibility("default"))) void ml_mod_start(const char* path) {
    if (ml_game_build()!=ML_GAME_CF5E3BC2 ||
        !prairie::findGame(_dyld_image_count(),ml_slide(),_dyld_get_image_header,_dyld_get_image_vmaddr_slide) ||
        !prairie::nav::bindWater(ml_slide()) ||
        getenv("AP_CLEAR_WOOD") || getenv("AP_ON") || getenv("AP_GO")) {
        ml_log("Prairie Crew disabled: unexpected build or test settings");
        return;
    }
    if (ml_hook(WAKE+ml_slide(),WAKE_CF5E,(void*)crewWake,(void**)&real_wake)) {
        ml_log("Prairie Crew disabled: wake unavailable");
        return;
    }
    snprintf(g_dir,sizeof g_dir,"%s",path);
    load_settings();
    g_show=0;
    ready=true;
    ml_on_site_step(crewStep);
    ml_on_frame(crewFrame);
    ml_log("Prairie Crew ready: 0 dispatch, Option pointer");
}

namespace {
constexpr ImVec4 gold(1.f,.79f,.34f,1.f), green(.55f,.9f,.7f,1.f);

const char* employee(int slot) {
    static const char* names[]={"Lee","Drew","Jess","Sam","Alex","Jo","Casey","Blake",
                                "Jamie","Charlie","Avery","Pat","Quinn","Robin","Ash","Eli"};
    return names[slot % 16];
}

void workerLine(Drive& d) {
    ImGui::PushID(d.idx);
    ImGui::TextColored(gold,"%s   /   %s #%d",employee(d.idx),d.kind,d.idx);
    if (!jobs[d.job].paused && d.phase==LOADING) {
        ImGui::SameLine();
        ImGui::Text("%.1f t",d.load);
        ImGui::SameLine();
        if (ImGui::SmallButton("Send now")) d.go=1;
    }
    auto why=guidance::nav[d.idx].help;
    ImGui::TextWrapped("%s",jobs[d.job].paused ? (why ? why : "Standing by") :
                       d.status[0] ? d.status : "Starting");
    ImGui::PopID();
}

void newTask(int type,const char* label) {
    if (ImGui::Button(label)) {
        const int index=add_job(type);
        if (index<0) return;
        g_job=index;
        g_place=0;
        g_view=2;
        save();
    }
}

#include "crew_order_ui.hpp"

void dispatch() {
    ImGui::TextColored(green,"%s    /    %d assigned",g_site_name,nd);
    ImGui::SameLine();
    if (ImGui::Button("Pause all")) pauseAll();
    if (dropped) {
        ImGui::TextDisabled("%d handoff(s) or machine changes. Reassign to resume.",dropped);
        ImGui::SameLine();
        if (ImGui::SmallButton("OK")) dropped=0;
    }
    ImGui::SeparatorText("Quick orders");
    auto start=[](bool pile) {
        draft={};
        draft.pile=pile;
        g_place=0;
        g_view=3;
        g_free=1;
    };
    if (ImGui::Button("Haul for me")) start(false);
    ImGui::SameLine();
    if (ImGui::Button("Move this pile")) start(true);
    ImGui::TextDisabled("You load the truck, or a wheel loader does.");
    for (int k=nj-1;k>=0;--k) if (orders[k].quick && jobs[k].type==HAUL) {
        ImGui::PushID(k);
        orderRow(k);
        ImGui::PopID();
    }
    ImGui::SeparatorText("Saved jobs");
    ImGui::BeginDisabled(nj>=MAX_JOBS);
    newTask(HAUL,"Haul material");
    ImGui::SameLine();
    newTask(LOAD,"Dig and load");
    ImGui::SameLine();
    newTask(GRADE,"Grade road or pad");
    ImGui::EndDisabled();
    if (nj==0) {
        ImGui::TextWrapped("Running the excavator? Create a haul job. Mark pickup and dump with Here, as I stand from a cab, or Place on foot. Assign a truck and press Start.");
        ImGui::TextWrapped("Running the dozer? Link a dig job to a haul job and let the crew deliver fill.");
    }
    for (int k=0;k<nj;++k) {
        if (orders[k].quick) continue;
        ImGui::PushID(k);
        Job& j=jobs[k];
        ImGui::Separator();
        ImGui::TextColored(gold,"%s",j.name);
        ImGui::SameLine();
        if (ImGui::SmallButton("Edit / assign")) {
            g_job=k;
            g_view=2;
            g_place=0;
        }
        bool assigned=false;
        for (int i=0;i<nd;++i) if (drives[i].job==k) assigned=true;
        const char* missing=needs(j);
        ImGui::SameLine();
        ImGui::BeginDisabled(j.paused && (!assigned || missing));
        if (ImGui::SmallButton(j.paused==RUNNING ? "Pause" : j.paused==PAUSED ? "Resume" : "Start")) {
            j.paused=j.paused==RUNNING ? PAUSED : RUNNING;
            g_nheld=0;
        }
        ImGui::EndDisabled();
        if (missing) ImGui::TextDisabled("%s",missing);
        if (!assigned) ImGui::TextDisabled("No operator assigned");
        for (int i=0;i<nd;++i) if (drives[i].job==k) workerLine(drives[i]);
        ImGui::PopID();
    }
    ImGui::SeparatorText("Optional haul routes");
    for (int i=0;i<nnet;++i) {
        ImGui::PushID(i);
        if (ImGui::Selectable(nets[i].name)) {
            g_view=1;
            g_net=i;
            g_sel=-1;
        }
        ImGui::PopID();
    }
    if (ImGui::Button("Add route")) {
        const int index=add_net();
        if (index>=0) {
            g_net=index;
            g_view=1;
            g_sel=-1;
            save();
        }
    }
}
} // namespace

static void machines(Job& j) {
    ImGui::SeparatorText("Assign operators");
    if (const char* missing=needs(j)) ImGui::TextColored(gold,"%s",missing);
    bool found=false,assigned=false;
    for (int i=0;i<g_nmach;++i) {
        const auto& mc=g_mach[i];
        if (!mc.m || !fits(j.type,mc.type)) continue;
        found=true;
        const int k=driver(mc.m);
        bool mine=k>=0 && drives[k].job==g_job;
        const bool busy=k>=0 && !mine;
        ImGui::PushID(i);
        ImGui::BeginDisabled(!present[i] || busy || (!mine && nd>=MAX_DRIVES));
        char label[128];
        snprintf(label,sizeof label,"%s    %s #%d",employee(i),mc.kind,i);
        if (ImGui::Checkbox(label,&mine)) {
            if (mine) mine=assign(i,g_job);
            else release(k);
        }
        ImGui::EndDisabled();
        if (busy || !present[i]) {
            ImGui::SameLine();
            ImGui::TextDisabled("%s",busy ? jobs[drives[k].job].name : mc.m==g_cur ? "You" : "Unavailable");
        }
        assigned|=mine;
        ImGui::PopID();
    }
    if (!found) ImGui::TextDisabled("Requires a stock %s",j.type==GRADE ? "dozer" :
                                     j.type==HAUL ? "hauler" : "excavator or wheel loader");
    if (!assigned) j.paused=STOPPED;
    if (j.paused==RUNNING && needs(j)) j.paused=PAUSED;
}

static void window() {
    const auto screen=ImGui::GetIO().DisplaySize;
    ImGui::SetNextWindowPos(ImVec2(24,80),ImGuiCond_FirstUseEver);
    ImGui::SetNextWindowSize(ImVec2(fminf(600,screen.x*.88f),fminf(610,screen.y*.74f)),ImGuiCond_FirstUseEver);
    ImGui::PushStyleColor(ImGuiCol_WindowBg,ImVec4(.085f,.109f,.12f,.98f));
    ImGui::PushStyleColor(ImGuiCol_Text,ImVec4(.97f,.96f,.91f,1.f));
    ImGui::PushStyleColor(ImGuiCol_TextDisabled,ImVec4(.69f,.74f,.76f,1.f));
    ImGui::PushStyleColor(ImGuiCol_FrameBg,ImVec4(.2f,.25f,.27f,1.f));
    ImGui::PushStyleColor(ImGuiCol_Button,ImVec4(.16f,.30f,.34f,1.f));
    ImGui::PushStyleColor(ImGuiCol_CheckMark,gold);
    bool open=true;
    if (ImGui::Begin("Prairie Crew",&open,ImGuiWindowFlags_NoCollapse)) {
        ImGui::TextDisabled("0   Close     /     Option   %s",g_free ? "Aim in world" : "Use pointer");
        if (g_view!=0 && ImGui::Button("Pause all jobs")) pauseAll();
        if (g_view==3) quickPanel();
        else if (g_view==1 && g_net>=0 && g_net<nnet) net_view();
        else if (g_view==2 && g_job>=0 && g_job<nj) job_view();
        else { g_view=0; dispatch(); }
    }
    ImGui::End();
    ImGui::PopStyleColor(6);
    if (!open) put_away();
}
