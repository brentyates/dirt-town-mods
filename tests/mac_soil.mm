// Isolated Metal calculations on synthetic soil. The Python runner verifies
// the installed libraries before passing their directory to this fixture.
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <algorithm>
#include <initializer_list>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <iostream>
#include <iomanip>

static void check(bool valid, const char *message) {
    if (!valid) {
        fprintf(stderr,"Metal terrain test failed: %s\n",message);
        std::exit(1);
    }
}

struct GPU {
    id<MTLDevice> device=MTLCreateSystemDefaultDevice();
    id<MTLCommandQueue> queue=[device newCommandQueue];
    NSString *root;
    GPU(const char* path):root([NSString stringWithUTF8String:path]) {
        check(queue!=nil,"no Metal device");
    }
    id<MTLComputePipelineState> load(NSString *name) {
        NSError *error=nil;
        auto path=[root stringByAppendingPathComponent:[name stringByAppendingPathExtension:@"metallib"]];
        auto lib=[device newLibraryWithURL:[NSURL fileURLWithPath:path] error:&error];
        check(lib!=nil,error.localizedDescription.UTF8String);
        auto fn=[lib newFunctionWithName:name];
        check(fn!=nil,"unknown kernel");
        auto state=[device newComputePipelineStateWithFunction:fn error:&error];
        check(state!=nil,error.localizedDescription.UTF8String);
        return state;
    }
    using Buffer=id<MTLBuffer>;
    Buffer buffer(size_t n=65536) {
        auto b=[device newBufferWithLength:n options:MTLResourceStorageModeShared];
        check(b!=nil,"allocation");
        memset(b.contents,0,n);
        return b;
    }
    void run(id<MTLComputePipelineState> kernel,MTLSize threads,std::initializer_list<Buffer> args) {
        @autoreleasepool {
            auto job=[queue commandBuffer];
            auto encoder=[job computeCommandEncoder];
            [encoder setComputePipelineState:kernel];
            int i=0;
            for (auto b:args) [encoder setBuffer:b offset:0 atIndex:i++];
            [encoder dispatchThreadgroups:MTLSizeMake(1,1,1) threadsPerThreadgroup:threads];
            [encoder endEncoding];
            [job commit];
            [job waitUntilCompleted];
            check(job.status==MTLCommandBufferStatusCompleted,job.error.localizedDescription.UTF8String);
        }
    }
};

using Buffer=GPU::Buffer;
static float *f(Buffer b) {return static_cast<float*>(b.contents);}
static uint32_t *u(Buffer b) {return static_cast<uint32_t*>(b.contents);}

static void soil(GPU& g,int scene) {
    auto out=g.load(@"flow_out"), apply=g.load(@"flow_apply");
    auto p=g.buffer(),active=g.buffer(),cells=g.buffer(),water=g.buffer(),sim=g.buffer();
    auto mat=g.buffer(),roll=g.buffer(),sheets=g.buffer(),head=g.buffer(),list=g.buffer();
    auto ceiling=g.buffer(),rest=g.buffer(),cover=g.buffer(),flow=g.buffer(),material=g.buffer();
    auto level=g.buffer(),dirty=g.buffer(),sheetFlow=g.buffer(),surface=g.buffer();
    constexpr int N=16, mid=N*(N/2)+N/2;
    // One active block. All distances are metres. Offsets are 32-bit
    // words from this build's Metal argument metadata, including padding.
    u(p)[0]=u(p)[10]=u(p)[4]=N;
    u(p)[5]=u(p)[11]=u(p)[12]=1;
    f(p)[2]=.25f;
    f(p)[3]=.3f;
    u(p)[19]=15;
    f(p)[20]=.001f;
    u(p)[28]=1; f(p)[17]=1; f(p)[32]=.03f; f(p)[34]=1; f(p)[35]=.5f;
    u(sim)[0]=5;
    for(int i=0;i<16;i++){
        f(mat)[80*i]=.55f;
        f(mat)[80*i+2]=1;
    }
    for(int i=0;i<N*N;i++){
        f(cells)[8*i]=10;
        u(cells)[8*i+3]=0x01010101;
        // Bedrock, metadata and four layer thicknesses. One loose material.
        int x=i%N-8,z=i/N-8;
        bool mound=scene==1 ? i==mid : scene==2 && abs(x)<=1 && abs(z)<=3;
        if(scene==3) {
            float layer=0;
            std::cin>>layer;
            check(bool(std::cin)&&std::isfinite(layer)&&layer>=0&&layer<10,"invalid settlement input");
            f(cells)[8*i+4]=layer;
        } else f(cells)[8*i+4]=mound?.8f:.1f;
        f(ceiling)[i]=1.e35f;
    }
    auto size=MTLSizeMake(N,N,1);
    double initial=0;
    for(int tick=0;tick<=24;tick++){
        if(tick){
            u(p)[23]=tick;
            g.run(out,size,{p,active,mat,cells,cover,sim,water,head,list,flow,material,level,sheets,dirty,ceiling,roll,rest});
            g.run(apply,size,{p,active,flow,material,sim,head,list,mat,cells,surface,dirty,sheetFlow,level,roll});
        }
        double volume=0;
        printf("soil %d %d",scene,tick);
        for(int i=0;i<N*N;i++){
            double depth=0;
            for(int j=4;j<8;j++){
                float layer=f(cells)[8*i+j];
                check(std::isfinite(layer)&&layer>=0,"invalid soil layer");
                depth+=layer;
            }
            check(f(cells)[8*i]==10,"bedrock changed");
            if(!scene)check(std::abs(depth-.1)<1e-5,"flat soil drift");
            volume+=depth*.25*.25;
            printf(" %.8g",depth);
        }
        printf("\n");
        if(!tick) initial=volume;
        check(std::abs(volume-initial)<.00001,"soil volume drift");
    }
    if(scene==1||scene==2)check(f(cells)[mid*8+4]<.79f,"mound did not settle");
}

// One spatial bin for tool geometry, separate hash bins for the grains.
// Keep all grains alive and in one workgroup. No containers or bonds.
struct Bed {
    GPU& g;
    id<MTLComputePipelineState> predict=g.load(@"g_predict"), scatter=g.load(@"g_scatter"),
        build=g.load(@"g_build"), solve=g.load(@"g_solve"), velocity=g.load(@"g_velocity");
    static constexpr int bins=32768;
    static constexpr float dt=1.f/60, radius=.05f;
    Buffer p=g.buffer(),before=g.buffer(),pred=g.buffer(),spin=g.buffer(),starts=g.buffer(bins*4),sums=g.buffer();
    Buffer sorted=g.buffer(),ground=g.buffer(),tools=g.buffer(),contacts=g.buffer(),frics=g.buffer();
    Buffer pos=g.buffer(),av=g.buffer(),grains=g.buffer(),forces=g.buffer(),couple=g.buffer();
    Buffer result=g.buffer(),omega=g.buffer(),bonds=g.buffer(),aux=g.buffer(),sleep=g.buffer(),rise=g.buffer();
    Buffer members=g.buffer(),forecast=g.buffer(),key=g.buffer(),counts=g.buffer(bins*4);
    MTLSize size=MTLSizeMake(256,1,1);
    explicit Bed(GPU& device,float mu):g(device) {
        // Grain count, hash mask, timestep, radius, relaxation and field size.
        u(p)[0]=u(p)[10]=1;
        u(p)[3]=bins/2-1;
        f(p)[4]=dt; f(p)[5]=radius; f(p)[6]=1;
        f(p)[7]=f(p)[22]=8; f(p)[8]=.25f; u(p)[9]=32+32*65536;
        f(p)[14]=.005f; f(p)[15]=.1f; f(p)[16]=1;
        u(p)[19]=12<<8; f(p)[20]=1;
        // Static and dynamic friction and inverse mass of material zero.
        f(p)[24]=f(p)[40]=mu; f(p)[104]=1;
        u(p)[121]=7;
        f(p)[122]=10; f(p)[123]=dt;
        for(int i=0;i<12*256;i++) u(contacts)[i*2]=0xffffffff;
    }
    void plate(float x,float y,float z,float w,float h,float d,float vx,float vz) {
        u(p)[2]=1;
        // One oriented box with an identity basis, half-extents and velocity.
        auto bin=u(tools)+1376*4;
        f(tools)[1376*4]=.125f;
        bin[1]=65537; bin[2]=6000; bin[3]=6001;
        u(tools)[6000]=1;
        auto box=f(tools)+1377*4;
        box[0]=x; box[1]=y; box[2]=z;
        box[4]=box[9]=box[14]=1;
        box[16]=w/2; box[17]=h/2; box[18]=d/2;
        box[20]=vx; box[22]=vz;
    }
    void step(int n){
        memset(forces.contents,0,forces.length);
        memset(counts.contents,0,counts.length);
        g.run(predict,size,{p,tools,grains,forecast,sleep,counts,key,aux,members});
        // CPU exclusive scan over actual g_predict counts. Global offsets
        // let us keep the separate per-block offsets (sums) at zero.
        unsigned total=0;
        for(int i=0;i<bins;i++){
            u(starts)[i]=total;
            total+=u(counts)[i];
        }
        check(total==unsigned(n),"live grain count");
        g.run(scatter,size,{p,grains,forecast,key,starts,sums,counts,pred,before,spin,sorted});
        for(int i=0;i<n;i++)check(u(sorted)[i]<total,"grain index");
        collide(5);
    }
    void collide(int iterations=1){
        g.run(build,size,{p,pred,before,spin,starts,sums,sorted,ground,tools,contacts,frics,pos,av,grains,forces,couple});
        // Alternate buffers for successive constraint projections. An odd
        // count always leaves the final pair in result and omega.
        for(int i=0;i<iterations;i++){
            bool even=i%2==0;
            g.run(solve,size,{p,even?pos:result,even?av:omega,before,sorted,ground,tools,couple,
                              pred,contacts,frics,even?result:pos,even?omega:av,forces,bonds,aux});
        }
        g.run(velocity,size,{p,pred,result,omega,before,sorted,ground,tools,sleep,contacts,frics,grains,forces,rise,bonds,couple});
    }
    float impulse(int axis){
        return static_cast<int32_t>(u(forces)[axis])/4096.f;
    }
};

static void pass(GPU& g,const char *name,float width,float height,float depth,float clearance){
    Bed b(g,.45f);
    constexpr int columns=49, rows=4, count=columns*rows;
    u(b.p)[0]=u(b.p)[10]=count;
    f(b.p)[6]=.65f;
    for(int i=0;i<count;i++){
        auto a=f(b.grains)+12*i;
        a[0]=4+(i%columns-columns/2)*.106f;
        a[1]=Bed::radius;
        a[2]=3.2f+(i/columns)*.103f;
        u(b.grains)[i*12+7]=1;
        u(b.grains)[i*12+11]=10<<8;
    }
    for(int tick=0;tick<=54;tick++){
        float z=3+tick*Bed::dt;
        if(tick){
            b.plate(4,clearance+height/2,z-depth/2,width,height,depth,0,1);
            b.step(count);
        }
        printf("pass %s %d %.6f %.6f %.6f",name,tick,width,z,b.impulse(2));
        for(int i=0;i<count;i++){
            auto a=f(b.grains)+12*i;
            for(int j=0;j<3;j++)check(std::isfinite(a[j])&&std::abs(a[j])<8,"invalid position");
            check(a[1]>0 && u(b.grains)[12*i+7]!=0,"lost grain");
            printf(" %.6f %.6f %.6f",a[0],a[1],a[2]);
        }
        printf("\n");
    }
}

// Give a single unit-mass grain a known approach to the plane or shoe.
// Separating the contact solve from prediction fixes the normal impulse
// while varying just friction and tangential velocity.
static float slide(GPU& g,float mu,float speed,float compression,float width) {
    Bed b(g,mu);
    bool shoe=width>0;
    float y=shoe?.20f:.05f;
    u(b.spin)[3]=10<<16;
    f(b.before)[0]=f(b.before)[2]=f(b.pred)[0]=f(b.pred)[2]=2;
    f(b.before)[1]=y;
    f(b.pred)[1]=y+(shoe?compression:-compression);
    if(shoe)b.plate(2,.35f,2,width,.2f,.5f,speed,0);
    else f(b.pred)[0]+=speed*Bed::dt;
    f(b.grains)[4]=shoe?0:speed;
    f(b.grains)[5]=(shoe?compression:-compression)/Bed::dt;
    b.collide();
    bool hit=u(b.contacts)[0]!=0xffffffff;
    check(hit==(compression>0),"contact detection");
    float vx=f(b.grains)[4], normal=b.impulse(1), tangent=b.impulse(4);
    if(hit)check(std::abs(f(b.result)[1]-y)<1e-4,"penetration correction");
    if(shoe){
        check(std::abs(normal-std::max(0.f,compression)/Bed::dt)<.001f,"normal impulse");
        check(std::abs(tangent+vx)<.001f,"tangential momentum");
        check(std::abs(tangent)<=mu*normal+.002f,"friction limit");
        check(speed*vx>=0,"reversed entrainment");
    } else if(hit){
        check(std::abs(vx)<=std::abs(speed)+.001f,"sliding acceleration");
    }
    printf("slide %d %.4f %.4f %.4f %.6f %.6f %.6f %.6f\n",shoe,mu,speed,compression,
           vx,f(b.grains)[10],normal,tangent);
    return vx;
}

// The D9 driver owns the cut ledger. This process keeps the same live
// loose bed from one tick to the next, appending new material at the lip.
static int push(GPU& g) {
    Bed b(g,.48f);
    float radius,mass,width,height,depth;
    check(bool(std::cin>>radius>>mass>>width>>height>>depth),"missing blade");
    check(radius>0 && mass>0 && width>0 && height>0 && depth>0,"invalid dimensions");
    f(b.p)[5]=radius;
    f(b.p)[6]=.65f;
    f(b.p)[104]=1/mass;
    // Keep the 8 m cutting lane inside a 16 m collision field. Ejected
    // grains may spill over its side edges during a long push.
    constexpr int margin=16;
    constexpr float offset=.25f*margin;
    f(b.p)[7]=f(b.p)[22]=16;
    u(b.p)[9]=64+64*65536;
    int count=0,added;
    std::cout<<std::setprecision(9);
    while(std::cin>>added){
        check(added>=0 && added<=256-count,"one workgroup exceeded");
        float pose[15];
        for(auto& v:pose) std::cin>>v;
        b.plate(pose[0]+offset,pose[1],pose[2]+offset,width,height,depth,pose[3],pose[5]);
        f(b.tools)[1376*4]=1.f/16;
        auto box=f(b.tools)+1377*4;
        box[21]=pose[4];
        for(int i=0;i<9;i++) box[4+i+i/3]=pose[6+i];
        float lane[1024];
        for(float& v:lane) std::cin>>v;
        for(int z=0;z<64;z++) for(int x=0;x<64;x++){
            int col=std::clamp(x-margin,0,31),row=std::clamp(z-margin,0,31);
            f(b.ground)[64*z+x]=lane[32*row+col];
        }
        for(int i=count;i<count+added;i++){
            for(int j=0;j<3;j++) std::cin>>f(b.grains)[12*i+j];
            f(b.grains)[12*i]+=offset;
            f(b.grains)[12*i+2]+=offset;
            u(b.grains)[12*i+7]=1;
            u(b.grains)[12*i+11]=10<<8;
        }
        check(bool(std::cin),"incomplete push tick");
        count+=added;
        u(b.p)[0]=u(b.p)[10]=count;
        if(count) b.step(count);
        for(int i=0;i<3;i++) std::cout<<b.impulse(i)+b.impulse(i+4)<<' ';
        for(int i=0;i<count;i++){
            auto a=f(b.grains)+12*i;
            check(u(b.grains)[12*i+7] && a[0]>=0 && a[0]<16 && a[2]>=0 && a[2]<16 &&
                  a[1]>-1 && a[1]<5,"grain left test patch");
            std::cout<<a[0]-offset<<' '<<a[1]<<' '<<a[2]-offset<<' ';
        }
        std::cout<<std::endl;
    }
    return 0;
}

// Drop a layer into a picker or belly dump. One spatial bin indexes the
// actual boxes, with the same packed offsets as Bed::plate above.
static int sieve(GPU& g, bool belly=false) {
    float radius;
    int n;
    while(std::cin>>radius>>n){
        check(radius>=.04f && radius<=.14f && n>0 && n<=32,"invalid screen");
        Bed b(g,.45f);
        f(b.p)[5]=radius;
        f(b.p)[6]=.65f;
        u(b.p)[2]=n;
        auto bin=u(b.tools)+1376*4;
        f(b.tools)[1376*4]=.125f;
        bin[1]=65537; bin[2]=7000; bin[3]=7001;
        u(b.tools)[7000]=n;
        for(int i=0;i<n;i++){
            u(b.tools)[7001+i]=i;
            auto box=f(b.tools)+1377*4+28*i;
            for(int j=0;j<3;j++) std::cin>>box[j];
            for(int j=0;j<3;j++) std::cin>>box[16+j];
            float a=0;
            check(bool(std::cin>>a),"missing hopper geometry");
            box[4]=1;
            box[9]=box[14]=std::cos(a);
            box[10]=std::sin(a);
            box[13]=-box[10];
            box[0]+=4;
            box[1]+=1;
        }
        // For the picker, alternate rows on and offset from the slots.
        constexpr int count=11*6;
        u(b.p)[0]=u(b.p)[10]=count;
        for(int i=0;i<count;i++){
            auto a=f(b.grains)+12*i;
            a[0]=belly?4+(i%11-5)*.20f:4+(i%11-5)*.26f+((i/11)%2)*.085f;
            a[1]=belly?3.45f:1.52f;
            a[2]=belly?4+(i/11-2.5f)*.74f:3.22f+(i/11)*.31f;
            u(b.grains)[12*i+7]=1;
            u(b.grains)[12*i+11]=10<<8;
        }
        // Measure partial flow before the discharged grains roll off the bed.
        for(int tick=0;tick<(belly?123:60);tick++) b.step(count);
        int through=0;
        for(int i=0;i<count;i++){
            auto a=f(b.grains)+12*i;
            if(belly){
                check(u(b.grains)[12*i+7] && a[1]>0 && a[1]<4 &&
                      a[0]>0 && a[0]<8 && a[2]>0 && a[2]<8,"grain left belly test bed");
                if(a[1]<1.38f) through++;
                continue;
            }
            check(u(b.grains)[12*i+7] && a[1]>0 && a[1]<3 &&
                  std::abs(a[0]-4)<1.51f && a[2]>2.8f && a[2]<5.25f,"grain left sieve");
            if(a[1]<.8f) through++;
        }
        printf("%d %d\n",through,count);
    }
    return 0;
}

// Fill a bucket at a modest carry angle, settle, then rotate about the
// actual pin at a specified rate. Geometry comes from the packaged item.
static int buckets(GPU& g) {
    float py,pz,rate;
    int n,columns;
    while(std::cin>>py>>pz>>rate>>n>>columns){
        check(n>0 && n<=32 && columns>0 && columns<=20 && rate>10 && rate<90,"bucket dimensions");
        Bed b(g,.45f);
        f(b.p)[6]=.65f;
        u(b.p)[2]=n;
        auto bin=u(b.tools)+1376*4;
        f(b.tools)[1376*4]=.125f;
        bin[1]=65537; bin[2]=7000; bin[3]=7001;
        u(b.tools)[7000]=n;
        float local[32][7];
        for(int i=0;i<n;i++){
            u(b.tools)[7001+i]=i;
            for(auto &v:local[i])check(bool(std::cin>>v),"bucket plate");
        }
        int count=columns*6;
        u(b.p)[0]=u(b.p)[10]=count;
        const auto& floor=local[0];
        for(int i=0;i<count;i++){
            auto a=f(b.grains)+12*i;
            a[0]=4+(i%columns-(columns-1)*.5f)*.105f;
            a[1]=2.55f;
            a[2]=4+floor[2]-pz+(i/columns-2.5f)*.106f;
            u(b.grains)[12*i+7]=1;
            u(b.grains)[12*i+11]=10<<8;
        }
        // The pin stands 2 m over a flat bed. No synthetic retaining plane.
        int retained=0,released=0;
        bool discharged[120]={};
        for(int tick=0;tick<282;tick++){
            float angle=std::min(68.f,-9.f+std::max(0,tick-90)*rate/60)*.01745329252f;
            for(int i=0;i<n;i++){
                const auto& row=local[i];
                auto b0=f(b.tools)+1377*4+i*28;
                float y=row[1]-py,z=row[2]-pz;
                b0[0]=4+row[0];
                b0[1]=2+y*std::cos(angle)-z*std::sin(angle);
                b0[2]=4+z*std::cos(angle)+y*std::sin(angle);
                b0[4]=1;
                b0[9]=b0[14]=std::cos(angle+row[6]);
                b0[10]=std::sin(angle+row[6]);
                b0[13]=-b0[10];
                for(int j=0;j<3;j++) b0[j+16]=row[j+3];
            }
            b.step(count);
            for(int i=0;i<count;i++){
                if(discharged[i])continue;
                auto a=f(b.grains)+12*i;
                if(!(u(b.grains)[12*i+7] && a[1]>0 && a[1]<4))
                    fprintf(stderr,"tick %d grain %d at %f,%f,%f\n",tick,i,a[0],a[1],a[2]);
                check(u(b.grains)[12*i+7] && a[1]>0 && a[1]<4,"bucket grain inactive");
                if(tick==89 && a[1]>1.4f && std::abs(a[0]-4)<floor[3] &&
                   a[2]>4+floor[2]-pz-floor[5] && a[2]<4+floor[2]-pz+floor[5]+.10f) retained++;
                // Record the first crossing before a loose grain can roll
                // beyond the fixture. A pre-dump loss is never a release.
                if(a[1]<.6f){
                    discharged[i]=true;
                    if(tick>=90)released++;
                }
            }
        }
        printf("%d %d %d\n",count,retained,released);
    }
    return 0;
}

int main(int argc,char** argv) {
    @autoreleasepool {
        check(argc>=3,"expected shader directory and shoe width");
        GPU g(argv[1]);
        if(std::string(argv[2])=="--settle") { soil(g,3); return 0; }
        if(std::string(argv[2])=="--buckets") return buckets(g);
        if(std::string(argv[2])=="--belly") return sieve(g,true);
        if(std::string(argv[2])=="--sieve") return sieve(g);
        if(std::string(argv[2])=="--push") return push(g);
        for(int scene=0;scene<3;scene++)soil(g,scene);
        float width=std::stof(argv[2]);
        for(float speed:{-.6f,.6f}){
            for(float mu:{0.f,.1f,.8f}){
                slide(g,mu,speed,.01f,0);
                slide(g,mu,speed,-.06f,0);
                slide(g,mu,speed,-.06f,width);
            }
            for(float depth:{.005f,.01f}){
                float none=slide(g,0,speed,depth,width);
                float low=slide(g,.1f,speed,depth,width);
                float high=slide(g,.8f,speed,depth,width);
                check(std::abs(none)<1e-5 && std::abs(low)>.02 && std::abs(low)<std::abs(high),"grip response");
            }
        }
        for(int i=3;i+4<argc;i+=5){
            pass(g,argv[i],std::stof(argv[i+1]),std::stof(argv[i+2]),std::stof(argv[i+3]),std::stof(argv[i+4]));
        }
    }
}
