#include "../native/crew_obstacles.hpp"
#include <chrono>
#include <cstdio>
#include <cassert>
using namespace prairie::nav;
int main() {
    static uintptr_t site[0x12000/8],world[8],system[64],manager[3];
    constexpr size_t n=100000;
    std::vector<uintptr_t> table(n),tree(n*0x2e0/8),body(n*32);
    site[(0x47c0+0x28)/8]=(uintptr_t)world;
    world[7]=(uintptr_t)system;
    system[0x1a8/8]=(uintptr_t)manager;
    manager[0]=manager[1]=n;
    manager[2]=(uintptr_t)table.data();
    for (size_t i=0;i<n;++i) {
        auto b=&body[i*32];
        table[i]=uintptr_t(b);
        b[16]=i;
        double x=i%400*3,z=i/400*3;
        memcpy(&b[0],&x,8); memcpy(&b[2],&z,8);
        auto t=&tree[i*0x2e0/8];
        t[0xe0/8]=1;
        memcpy((char*)t+0x2c4,&i,4);
    }
    site[0xffc0/8]=uintptr_t(tree.data()); site[0xffc0/8+1]=n;
    Obstacles o;
    for (int repetition=0;repetition<4;++repetition) {
        Survey cursor;
        std::vector<double> elapsed;
        bool done=false;
        while (!done) {
            auto begin=std::chrono::steady_clock::now();
            done=cursor.advance((uintptr_t)site,o);
            elapsed.push_back(std::chrono::duration<double,std::milli>(std::chrono::steady_clock::now()-begin).count());
        }
        assert(o.near({1197,747},1)&&elapsed.size()==25);
        std::sort(elapsed.begin(),elapsed.end());
        printf("100k tree pass %d median %.3fms max %.3fms over %zu batches\n",repetition,elapsed[12],elapsed.back(),elapsed.size());
    }
}
