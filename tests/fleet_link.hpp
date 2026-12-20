// Optional test-only link between the simulated loader and the shipped Lua.
// Use the same machine, seat, tick and callback path as the snapshot tests.
#include <lua.hpp>

static Buffer *siteFixture, *seatFixture, *scriptFixture;
static unsigned testTick=200;
static Buffer *edgePose,*testMachine;

static int readLever(lua_State* L) {
    size_t length;
    const char* key=luaL_checklstring(L,1,&length);
    double v=0;
    uint8_t toggle=0;
    if (!lever(scriptFixture->addr(),key,length,&v,&toggle))
        return luaL_error(L,"unavailable lever");
    lua_pushnumber(L,v);
    return 1;
}

static int advance(lua_State* L) {
    testTerrain=int(luaL_checkinteger(L,1));
    seatFixture->put(0x50,float(luaL_checknumber(L,2)));
    seatFixture->put(0x54,float(luaL_optnumber(L,3,0)));
    seatFixture->put(0x58,float(luaL_optnumber(L,4,0)));
    if (lua_gettop(L)>=6) {
        edgePose->put(0xc0,Point{0,luaL_checknumber(L,5),luaL_checknumber(L,6)});
    }
    if (lua_gettop(L)>=7) {
        static Buffer marks(3*24);
        siteFixture->rows(0x1510,marks,24);
        testMachine->put(0x5f0,0);
        testMachine->put(0x600,float(luaL_checknumber(L,7)));
        testMachine->bytes[0x5e4]=1;
        surveyHeight=[](Address,int,float x,float,float* h,float*,float*) {
            *h=10.08f+.015f*x+(x==0 ? -1.f:0.f);
            return true;
        };
    } else {
        testMachine->bytes[0x5e4]=0;
        surveyHeight=nullptr;
    }
    siteFixture->put(0x162fc,++testTick);
    callback(siteFixture->addr());
    mix(current,seatFixture->bytes.data());
    float pedal;
    std::memcpy(&pedal,received+0x50,sizeof pedal);
    lua_pushnumber(L,pedal);
    float steer;
    std::memcpy(&steer,received+0x54,sizeof steer);
    lua_pushnumber(L,steer);
    return 2;
}

static void testLink(Buffer& site,Buffer& seat,Buffer& context,const char* model,
                     const char* script,const char* fixture) {
    siteFixture=&site;
    seatFixture=&seat;
    scriptFixture=&context;
    testTick+=10;
    auto* L=luaL_newstate();
    assert(L);
    luaL_openlibs(L);
    lua_register(L,"nativeAdvance",advance);
    lua_register(L,"nativeLever",readLever);
    lua_newtable(L);
    lua_pushstring(L,model);
    lua_rawseti(L,-2,1);
    lua_pushstring(L,script);
    lua_rawseti(L,-2,2);
    lua_setglobal(L,"arg");
    if (luaL_dofile(L,fixture)!=LUA_OK) {
        std::cerr<<lua_tostring(L,-1)<<"\n";
        std::abort();
    }
    lua_close(L);
}
