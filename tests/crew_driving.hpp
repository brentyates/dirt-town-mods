// Synthetic dynamics only. Feed actual lever outputs back into the controller
// through an articulated vehicle with rolling resistance and limited steering.
static void putFloat(uintptr_t base,int off,float value) {
    memcpy(reinterpret_cast<void*>(base+off),&value,sizeof value);
}

struct TruckRig {
    float speed=0, angle=0, kg=0, lift=0;
    void advance(float* inputs,float dt,bool jam) {
        for (int field : {IN_THROTTLE,IN_BRAKE,IN_STEER,IN_LIFT,IN_HANDBRAKE})
            assert(fabsf(inputs[field/4])<=1.001f);
        auto& p=poses[1];
        const float power=inputs[IN_THROTTLE/4], brake=std::max(inputs[IN_BRAKE/4],inputs[IN_HANDBRAKE/4]);
        speed+=dt*(power*(kg>0 ? 2.2f : 3.4f)-.24f*speed);
        speed-=std::clamp(speed,-6*brake*dt,6*brake*dt);
        const float turn=std::clamp(.7854f*inputs[IN_STEER/4]-angle,-.53f*dt,.53f*dt);
        // Integrate a front axle constrained by the rear axle's rolling direction.
        const float change=-(speed*dt*sinf(angle)+turn*BOGIE)/(BOGIE+(JOINT-FRONT_AXLE)*cosf(angle));
        p.x+=speed*dt*sinf(p.yaw)+FRONT_AXLE*(sinf(p.yaw+change)-sinf(p.yaw));
        p.z+=speed*dt*cosf(p.yaw)+FRONT_AXLE*(cosf(p.yaw+change)-cosf(p.yaw));
        p.yaw=wrap(p.yaw+change);
        angle+=turn;
        putFloat(vehicles[1][STEER_STATE/8],0x28,angle);
        lift=std::clamp(lift+dt*.3f*inputs[IN_LIFT/4],0.f,1.f);
        putFloat(fleet[1],0x13f4,lift*.8f);
        if (!jam && lift>.7f) kg=std::max(0.f,kg-dt*4000);
        putFloat(fleet[1],HAULER_PAYLOAD,kg);
    }
};
static void drivingTests() {
    static uint64_t steering[16], config[512];
    vehicles[1][STEER_STATE/8]=uintptr_t(steering);
    vehicles[1][STEER_CFG/8]=uintptr_t(config);
    putFloat(uintptr_t(config),STEER_MAX,45);
    pilePresent=false;
    g_cur=current=fleet[0];
    float inputs[IN_SIZE/4]={},raw[IN_SIZE/4]={};
    auto start=[&](float x,float length=42,float heading=0) -> Drive& {
        orders[0]={}; standDown();
        guidance::reset();
        poses[1]={20,30,heading};
        putFloat(fleet[1],HAULER_PAYLOAD,0);
        putFloat(fleet[1],0x13f4,0);
        putFloat(uintptr_t(steering),0x28,0);
        assert(assign(1,0));
        auto& j=jobs[0];
        j.st[1].x=x;
        j.st[1].z=48+length;
        j.fill_t=8;
        j.paused=RUNNING;
        orders[0]={true,true};
        work(drives[0]);
        return drives[0];
    };
    auto stepTruck=[&](double dt) {
        assert(step_hook(vehicles[1],inputs,raw,dt)==77);
        work(drives[0]);
    };
    int passed=0;
    auto shuttle=[&](float x,int hz,float length,float heading) {
        auto& d=start(x,length,heading);
        TruckRig rig;
        int trips=0;
        for (int t=0;t<hz*210 && trips<2 && !jobs[0].paused;++t) {
            int phase=d.phase;
            stepTruck(1./hz);
            checkOrders();
            if (d.phase==LOADING) rig.kg=8200;
            rig.advance(inputs,1.f/hz,false);
            if (d.phase==TO_LOAD && phase==TIPPING) {
                assert(!rig.kg && !rig.lift);
                ++trips;
            }
        }
        if (trips==2) { ++passed; return; }
        printf("%d Hz length %.1f yaw %.2f ",hz,length,heading);
        auto& p=poses[1];
        printf("Rig x=%g, %d trips, phase %d at %.2f %.2f: %s (%s)\n",x,trips,d.phase,p.x,p.z,d.status,
               guidance::nav[1].help ? guidance::nav[1].help : "ok");
    };
    for (int hz : {30,60,120}) for (float x : {20.f,36.f,10.f,22.f,18.f,40.f,0.f,8.f,32.f,6.f,34.f})
        shuttle(x,hz,42,0);
    for (float length : {12.f,15.f,20.f,25.f,30.f,40.f,50.f,75.f,100.f,150.f})
        for (float x : {6.f,20.f,34.f}) for (float heading : {0.f,1.57f,-1.57f,3.14f})
            shuttle(x,60,length,heading);
    assert(passed==153);
    puts("153 two-load shuttles completed, including 30, 60 and 120 Hz");
    auto held=[&]() {
        assert(inputs[IN_BRAKE/4]==1 && !inputs[0] && !inputs[IN_STEER/4] && !inputs[IN_LIFT/4]);
    };
    auto tick=[&]() { stepTruck(1./60); };
    auto& d=start(20);
    auto& j=jobs[0];
    pedestrian=fleet[0];
    auto park=poses[0];
    // A walker approaching the centre line is clear right now but will
    // be across the nose soon. Prediction must reset on a teleport.
    poses[0]={15,33,0};
    guidance::observe(g_site);
    poses[0].x+=.1;
    guidance::observe(g_site);
    tick(); held();
    assert(guidance::nav[1].traffic>0);
    poses[0]=park;
    guidance::observe(g_site);
    tick();
    assert(inputs[0]>0);
    poses[0]={20,33,0};
    for (int k=0;k<90;++k) { tick(); held(); }
    assert(!j.paused && guidance::nav[1].traffic>1);
    poses[0]=park;
    tick();
    assert(inputs[0]>0);
    poses[0]={20,33,0};
    for (int k=0;k<1300 && !j.paused;++k) { tick(); held(); }
    assert(j.paused && guidance::nav[1].help);
    poses[0]=park;
    start(20);
    poses[1]={20,48,0};
    d.phase=LOADING;
    d.go=1;
    tick();
    held();
    assert(d.phase==LOADING && !d.go);
    putFloat(fleet[1],HAULER_PAYLOAD,1200);
    d.go=1;
    poses[0]={20,43,0};
    tick();
    held();
    assert(d.phase==LOADING && d.go);
    poses[0]=park;
    tick();
    assert(d.phase==TO_UNLOAD);
    putFloat(fleet[1],HAULER_PAYLOAD,30);
    tick(); held();
    assert(j.paused && !orders[0].stopped);
    putFloat(fleet[1],HAULER_PAYLOAD,1200);
    setOrder(0,RUNNING);
    poses[1]={20,90,1.5f};
    arrived(d);
    assert(d.phase==TO_UNLOAD && !d.np && d.replan);
    poses[1].yaw=0;
    arrived(d);
    assert(d.phase==TIPPING);
    poses[0]={20,82,0};
    for (int k=0;k<50;++k) { tick(); held(); }
    assert(d.wait==TIP_TICKS);
    poses[0]=park;
    orders[0].repeat=false;
    TruckRig jam;
    jam.kg=1200;
    for (int k=0;k<900 && !j.paused;++k) {
        tick();
        assert(!inputs[0] && inputs[IN_BRAKE/4]);
        jam.advance(inputs,1.f/60,true);
        checkOrders();
    }
    assert(j.paused && !orders[0].stopped && guidance::nav[1].help && d.phase==TIPPING);
    setOrder(0,RUNNING);
    for (int k=0;k<900 && !j.paused;++k) {
        tick();
        jam.advance(inputs,1.f/60,false);
        checkOrders();
    }
    assert(!jam.kg && !jam.lift && j.paused && orders[0].stopped);
    start(20);
    d.phase=TIPPING;
    d.wait=60;
    d.load0=8;
    putFloat(fleet[1],0x13f4,.41f);
    for (int i=0;i<340 && !j.paused;++i) {
        tick();
        assert(!inputs[0] && inputs[IN_LIFT/4]<=0);
    }
    assert(j.paused && d.phase==TIPPING && !orders[0].stopped);
    start(20);
    poses[1].yaw=INFINITY;
    tick(); held();
    assert(j.paused);
    start(20);
    putFloat(fleet[1],HAULER_PAYLOAD,NAN);
    tick(); held();
    assert(j.paused);
    start(20);
    putFloat(uintptr_t(steering),0x28,INFINITY);
    tick(); held();
    assert(j.paused);
    start(20);
    j.st[1].yaw=INFINITY;
    tick(); held();
    assert(j.paused);
    j.st[1].yaw=0;
    start(20);
    assert(crewPlanDue(1) && crewPlanDue(2) && !crewPlanDue(1) && !crewPlanDue(2));
    uint8_t contacts[]={1,1,1,1,0,0};
    float slip[]={.85,.9,.75,0,0,0},delta[]={3,3,3,0,0,0};
    auto field=[](int off,uintptr_t address) {
        vehicles[1][off/8]=address;
        vehicles[1][off/8+1]=6;
    };
    vehicles[1][0xf88/8]=6;
    field(0x448,uintptr_t(contacts));
    field(0x2d8,uintptr_t(slip));
    field(0x2f0,uintptr_t(delta));
    auto grip=prairie::nav::grip(d.m);
    assert(grip.contacts==4 && grip.spinning==3);
    uint8_t levers[IN_SIZE]={};
    for (int i=0;i<300 && !j.paused;++i) {
        float demand=-1;
        memcpy(levers+IN_THROTTLE,&demand,4);
        guidance::traction(d,levers);
        if (i==40) assert(guidance::lever(levers,IN_THROTTLE)==-.6f);
    }
    assert(j.paused && guidance::nav[1].help);
    vehicles[1][0xf88/8]=0;
    start(20);
    puts("Truck traffic, partial dispatch, misalignment, failed tip, retry, raised bed and invalid sensors passed");
    assert(assign(4,1));
    auto& loader=drives[1];
    vehicles[4][0]=vehicles[1][0];
    jobs[1].target=0;
    orders[1].quick=true;
    auto loadStep=[&]() { assert(step_hook(vehicles[4],inputs,raw,1./60)==77); };
    auto stage=[&](int step) {
        setOrder(0,RUNNING);
        loader.phase=DIGGING;
        loader.wl={};
        loader.wl.step=step;
        loader.px=poses[4].x;
        loader.pz=poses[4].z;
        guidance::newDriver(4);
    };
    for (int step : {W_BACK,W_RETRY,W_AWAY,W_WAIT,W_GO,W_FILL,W_CURL,W_HAUL}) {
        stage(step);
        loader.wl.bx=170;
        bool reverse=step==W_BACK || step==W_RETRY || step==W_AWAY || step==W_WAIT;
        poses[0]={170,reverse ? 26. : 35.,0};
        loadStep();
        held();
        assert(!j.paused && loader.wl.step==step && !loader.wl.t);
    }
    poses[0]=park;
    // Real dumps include both the carrier and bucket in ml_machines.
    stage(W_GO);
    fleet[6]=carried(fleet[4]);
    rosterCount=world[0x14be0/8]=7;
    assert(guard(g_site));
    assert(!guidance::occupied(loader,{170,30},{170,37},1.9f));
    Obst circles[96];
    auto countTraffic=[&](){ return machines_around(loader.m,0,0,0,circles,96); };
    int traffic=countTraffic();
    poses[0]={170,34,0};
    assert(guidance::occupied(loader,{170,30},{170,37},1.9f));
    poses[0]=park;
    auto stowed=(uint8_t*)(fleet[2]+0xa1);
    *stowed=1;
    assert(countTraffic()==traffic-3);
    *stowed=0;
    memcpy((void*)(fleet[6]+CARRIER),&current,8);
    assert(guidance::occupied(loader,{170,30},{170,37},1.9f));
    assert(countTraffic()==traffic+1);
    memcpy((void*)(fleet[6]+CARRIER),&fleet[4],8);
    rosterCount=world[0x14be0/8]=6;
    puts("Carried bucket, detached tool, stored roster and active player passed");
    stage(W_BACK);
    guidance::obstacles.insert({170,26},1);
    loadStep(); held();
    assert(j.paused && jobs[1].paused);
    guidance::obstacles.clear();
    stage(W_BACK);
    auto bucket=carried(fleet[4]);
    assert(bucket);
    memcpy((void*)(bucket+CARRIER),&current,8);
    loadStep(); held();
    assert(j.paused && jobs[1].paused);
    memcpy((void*)(bucket+CARRIER),&fleet[4],8);
    stage(W_DUMP);
    guidance::nav[4].receiving=d.m;
    loadStep(); held();
    assert(j.paused && jobs[1].paused);
    stage(W_DUMP);
    d.phase=LOADING;
    poses[1]={20,48,0};
    guidance::nav[4].receiving=d.m;
    loader.wl.t=306;
    loadStep(); held();
    assert(j.paused && jobs[1].paused && guidance::nav[4].help);
    stage(W_CURL);
    putFloat(fleet[4],WL_TILT,.78f);
    // The real backend counts live grains in the bucket's local frame.
    // Alternate live, dead and spilled grains across several orientations.
    static uint8_t grains[900][0x30];
    world[SITE_GRAINS/8]=uintptr_t(grains);
    world[SITE_GRAINS/8+1]=900;
    for (float yaw : {0.f,1.57f,-2.f}) {
        stage(W_CURL);
        poses[6].yaw=yaw;
        for (int i=0;i<900;++i) {
            float reach=i%3==0 ? 3.f : .6f;
            float pt[]={170+reach*sinf(yaw),1.4f,35+reach*cosf(yaw)};
            memcpy(grains[i],pt,sizeof pt);
            grains[i][0x1c]=i%3!=1;
        }
        loadStep();
        assert(loader.wl.n==300 && loader.wl.step==W_BACK && !j.paused);
    }
    world[SITE_GRAINS/8]=world[SITE_GRAINS/8+1]=0;
    poses[6].yaw=0;
    stage(W_CURL);
    for (int i=0;i<3;++i) {
        loader.wl.step=W_CURL;
        loadStep();
    }
    assert(j.paused && jobs[1].paused);
    orders[1]={};
    orders[0]={};
    start(20);
    // Exercise pre-control guards without executing native dozer geometry
    // or simulating excavator joint physics in the host.
    vehicles[3][0]=vehicles[5][0]=vehicles[1][0];
    assert(assign(3,1) && assign(5,2));
    auto& excavator=drives[1];
    auto& dozer=drives[2];
    excavator.phase=DIGGING;
    dozer.phase=GRADING;
    jobs[1].paused=jobs[2].paused=RUNNING;
    d.phase=LOADING;
    poses[1]={20,48,0};
    excavator.dg.step=D_SWING;
    assert(step_hook(vehicles[3],inputs,raw,1./60)==77);
    held();
    assert(jobs[1].paused && guidance::nav[3].help);
    jobs[1].paused=RUNNING;
    guidance::newDriver(3);
    excavator.dg.step=D_DUMP;
    guidance::nav[3].receiving=d.m;
    d.phase=TO_UNLOAD;
    assert(step_hook(vehicles[3],inputs,raw,1./60)==77);
    held();
    assert(jobs[1].paused && guidance::nav[3].help);
    for (float z : {27.f,35.f}) {
        poses[0]={185,z,0};
        assert(step_hook(vehicles[5],inputs,raw,1./60)==77);
        held();
        assert(!inputs[IN_TRACK_L/4] && !inputs[IN_TRACK_R/4] && guidance::nav[5].traffic>0);
    }
    poses[0]=park;
    course=8;
    auto parked=poses[5];
    poses[5]={20,30,0};
    assert(step_hook(vehicles[5],inputs,raw,1./60)==77);
    assert(jobs[2].paused && guidance::nav[5].help);
    held();
    course=0;
    poses[5]=parked;
    puts("Dozer front and rear traffic, excavator reach and interrupted transfer passed");
    start(20);
    assert(assign(2,0));
    auto& second=drives[1];
    second.phase=TO_LOAD;
    poses[1]={15,36,0};
    poses[2]={25,36,0};
    assert(!taken(j.st[0],d) && taken(j.st[0],second));
    poses[1].z=poses[2].z=46;
    assert(!taken(j.st[0],d) && taken(j.st[0],second));
    second.phase=LOADING;
    assert(taken(j.st[0],d));
    second.phase=TO_UNLOAD;
    poses[2].z=65;
    assert(!taken(j.st[0],d));
    poses[2]={20,15,0};
    start(20);
    poses[1]={20,90,0};
    leg(d,TO_LOAD);
    assert(d.np>=2 && d.path[1].rev);
    poses[0]={20,83,0};
    tick(); held();
    assert(guidance::nav[1].traffic>0);
    poses[0]=park;
    start(20);
    raw[0]=-.52f;
    raw[1]=.27f;
    tick();
    assert(g_nheld && inputs[0]>0);
    current=fleet[1];
    // Change seats after wake, before the next vehicle input callback.
    assert(step_hook(vehicles[1],inputs,raw,1./60)==77);
    assert(!nd && !g_nheld && !memcmp(inputs,raw,IN_SIZE));
    current=g_cur=fleet[0];
    start(20);
    tick();
    assert(nd && g_nheld);
    uint32_t zero=0;
    memcpy((void*)(g_site+0x162fc),&zero,4);
    assert(!guard(g_site) && !nd && !g_nheld && !g_named);
    puts("Tied queue, occupied pickup, reversing, late seat change and site rewind passed");
    pedestrian=0;
    puts("All loader driving stages, traffic, reverse obstruction, lost bucket, lost receiver, spillage and empty scoops passed");
}
