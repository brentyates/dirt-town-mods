#pragma once
#include <array>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstring>

namespace playtest {
using Inputs=std::array<float,32>;
// The scripted input hook runs after keyboard edge detection. A route can
// span many ticks, but a press action should fire once until released.
inline void pulse(Inputs& v,uint32_t buttons,uint32_t& held) {
    uint32_t down=0;
    for (unsigned i=3;i<v.size();++i) {
        const uint32_t bit=1u<<i;
        if ((buttons&bit) && v[i]!=0) {
            down|=bit;
            if (held&bit) v[i]=0;
        }
    }
    held=down;
}
enum Op:uint32_t { Observe, ArmAway, ArmHere, Drive, Stop };
struct Request {
    uint32_t magic,op,epoch,tick;
    uint64_t timeMs,client,sequence;
    Inputs values;
};
static_assert(sizeof(Request)==168);
constexpr uint32_t magic=0x50544231;
constexpr uint64_t timeout=250;
struct Seat {
    unsigned count=0;
    uint32_t toggles=0,buttons=0;
    bool valid(const Inputs& v) const {
        if (count<3 || count>32 || (v[2] && v[0])) return false;
        for (unsigned i=0;i<32;i++) {
            if (!std::isfinite(v[i]) || std::abs(v[i])>1 || (i>=count && v[i])) return false;
            if (((toggles|buttons)>>i&1) && v[i]!=0 && v[i]!=1) return false;
        }
        return true;
    }
    bool manual(const Inputs& raw,const Inputs& previous) const {
        for (unsigned i=0;i<count;i++) {
            if (!std::isfinite(raw[i])) return true;
            if (toggles>>i&1) {
                if (raw[i]!=previous[i]) return true;
            } else if (std::abs(raw[i])>.025f) return true;
        }
        return false;
    }
};

// The consumer checks the lease again at the actual vehicle step. Queued
// packets never extend it beyond their originating wall clock deadline.
struct Gate {
    uint32_t epoch=1,tick=0;
    uint64_t owner=0,seq=0,until=0,brakeUntil=0;
    bool away=false;
    Inputs desired{};
    const char* reason="idle";
    void cancel(const char* why,uint64_t now,bool brake=false) {
        if (owner || brakeUntil) {
            if (owner && brake) brakeUntil=now+1800;
            if (!brake) brakeUntil=0;
            owner=until=seq=0;
            desired={};
            ++epoch;
            reason=why;
        }
    }
    void reset(const char* why) {
        *this=Gate{epoch+1};
        reason=why;
    }
    void check(uint64_t now,bool background,bool safe,bool human) {
        if (human) cancel("manual",now);
        else if (owner && !safe) cancel("blocked",now,true);
        else if (owner && background!=away) cancel("focus_change",now,true);
        else if (owner && now>=until) cancel("timeout",now,true);
        if (now>=brakeUntil) brakeUntil=0;
    }
    bool receive(const Request& r,const Seat& seat,uint64_t now,bool background,bool ready) {
        if (r.magic!=magic || r.op>Stop || r.timeMs>now || now-r.timeMs>=timeout) return false;
        if (r.op==Observe) return true;
        if (r.op==Stop) { cancel("stop",now,true); return true; }
        if (!ready || !r.client || r.epoch!=epoch || tick-r.tick>12 ||
            !seat.valid(r.values) || !r.sequence) return false;
        if (r.op==Drive) {
            if (r.client!=owner || r.sequence<=seq || now>=until || away!=background) return false;
            desired=r.values;
        } else {
            if (owner || brakeUntil || (r.op==ArmAway)!=background) return false;
            away=background;
            owner=r.client;
            desired={};
            desired[2]=1;
            reason="armed";
        }
        seq=r.sequence;
        until=r.timeMs+timeout;
        return true;
    }
    bool apply(const Seat& seat,const void* input,void* output) const {
        if ((!owner && !brakeUntil) || !input || seat.count<3 || seat.count>32) return false;
        Inputs v=owner?desired:Inputs{};
        if (!owner) v[2]=1;
        std::memcpy(output,input,0xe4);
        std::memcpy(static_cast<unsigned char*>(output)+0x50,v.data(),seat.count*sizeof(float));
        return true;
    }
};
} // namespace playtest
