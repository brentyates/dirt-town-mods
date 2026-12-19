"""Guided straight-line pull over a measured ramp, without a game world."""
from math import copysign,hypot,isfinite,pi
from mac_dynamics import RigidBody
from mac_fleet import road
from mac_game import CELLS
from mac_tracks import Tracks

DT=1/60
ZERO=(0.,0.,0.)
FORWARD=(0.,0.,1.)


def pull(g,item,loose):
    # Each vehicle starts on the same 8% climb. The guide holds it
    # upright and distributes weight evenly. Jolt advances distance.
    g.seat(item)
    mass=sum(b['mass'] for b in item['body'])
    # Constrain all rotation for a translational drawbar measurement.
    inertia=(1.e12,)*3
    body=RigidBody(g,mass,inertia,DT,gravity=ZERO)
    tracked='track_pair' in item
    share=g.ranges[0]
    if tracked:
        tracks=Tracks(g,item)
        offset=tracks.shoe['x']
        rolling=tracks.shoe['rolling_resistance']
    else:
        w=item['wheels']
        radius=w['radius']
        rolling=w['rolling_resistance']
        offsets=[s*axle['track']/2 for axle in item['axle'] for s in (1,-1)]
        n=len(offsets)
        gearbox=(item.get('road_drive') or item['wheel_drive'])[0]
        first=gearbox['gear_ratios'][0]
        ratio=first*gearbox['differential_ratio']
        target=item['engine'][0]['rated_rpm']*2*pi*radius/(60*ratio)
        if 'road_drive' in item:
            inertias=g.road_inertia(item,first)
            torque=gearbox['engine_torque']*ratio/n
        else:
            inertias=[.5*w['mass']*(w['rim_radius']**2+radius**2)]*n
            torque=gearbox['rimpull']*radius/n
        spins=[0.]*n
    pos=(4.,0.,1.)
    v=0.
    rows=[]
    for tick in range(300):
        # The soil patch is time-based so the slow trencher gets the
        # same duration of low grip in its normal working range.
        mu=.075 if loose and 90<=tick<180 else .65
        z=pos[2]
        slope=g.ground(4,z+.5)-g.ground(4,z-.5)
        assert abs(slope-.08)<1e-4
        normal=mass*9.81/hypot(1,slope)
        # Apply a resistive drawbar load. No assist at rest.
        drag=normal*(.10 if 60<=tick<240 else 0)
        force=-normal*slope-copysign(min(abs(v)*mass/DT,normal*rolling+drag),v)
        free,_=body.forces((0,0,0,1),(0,0,v),ZERO,(0,0,force),ZERO)
        demand=g.drive(share,{'travel':1})
        if tracked:
            tracks.demand(share,demand[2:],(v,v),dt=DT)
            contacts=[(i,(4+offset*(1-2*i),0,z),free[2],normal*.5) for i in (0,1)]
            traction=sum(tracks.stations(DT,pos,FORWARD,contacts,(mu,mu)))
            velocity,_=tracks.apply(DT,(1,0,0),[0,1])
            slip=sum(tracks.belts)/2-velocity[2]
        else:
            # Equal torque per driven tyre with a fixture governor over
            # the last 20% of first gear. The gearbox is not simulated.
            shaft=sum(spins)*radius/n
            effort=g.lever('travel')[0]*torque*min(1,max(0,(1-shaft/target)*5))
            traction=0.
            for i,x in enumerate(offsets):
                point=(4+x,0,z)
                applied=min(effort,max(0,target/radius-spins[i])*inertias[i]/DT)
                cap,f,spins[i],_=g.wheel(w,normal/n,mu,free[2],spins[i],applied,0,DT,pos,point,inertias[i])
                assert abs(f)<=cap+.1
                traction+=f
                velocity,_=body.impulse(pos,point,FORWARD,f*DT)
            slip=sum(spins)*radius/n-velocity[2]
        v=velocity[2]
        assert abs(v-free[2]-traction*DT/mass)<1e-5
        before=pos
        pos,_=body.integrate(pos)
        assert abs(pos[2]-before[2]-v*DT)<1e-5 and isfinite(slip)
        rows.append((pos[2]-1,v,slip,traction))
    return rows


def compare(g,machines):
    road(g,0,0)
    g.put(CELLS,'4096f',*(10+.08*(j-15.5)*.25 for j in range(128) for _ in range(32)))
    for name,(item,_) in machines.items():
        firm,patch=(pull(g,item,m) for m in (False,True))
        assert firm[:90]==patch[:90]
        assert firm[-1][0]>0 and patch[-1][0]<firm[-1][0] and patch[-1][1]>0
        assert patch[179][1]<.8*firm[179][1] and patch[-1][1]>.9*firm[-1][1]
        assert max(abs(x[2]) for x in patch[90:180])>.04
        print(name,'5 s ramp, firm and low-grip patch (m), peak slip (m/s)',
              round(firm[-1][0],3),round(patch[-1][0],3),round(max(abs(x[2]) for x in patch[90:180]),3))
