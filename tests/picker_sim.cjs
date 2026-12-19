const {spawn}=require('child_process'),readline=require('readline'),fs=require('fs');
const opt=Object.assign({seed:1,soil:'drag',rocks:14,depth:0,wave:0,seconds:60,contacts:1,scale:1,log:0,dump:1,speed:.6},
  JSON.parse(process.argv[6]||'{}'));
const [,,rapier,itemFile,step,lua]=process.argv;
const R=require(rapier),item=JSON.parse(fs.readFileSync(itemFile));
const host=__dirname+'/picker_host.lua';
let state=opt.seed*7919+13;
const rnd=()=>{state=(state*1664525+1013904223)%4294967296;return state/4294967296};
for(let i=0;i<8;i++)rnd();
const D=180/Math.PI;
const ground=z=>opt.wave*Math.min(1,Math.max(0,(z-6)/4))*Math.sin(z*2*Math.PI/9);
const rot=(q,v)=>{const[x,y,z]=v,u=[q.y*z-q.z*y,q.z*x-q.x*z,q.x*y-q.y*x],t=u.map(a=>2*a);
  return[x+q.w*t[0]+q.y*t[2]-q.z*t[1],y+q.w*t[1]+q.z*t[0]-q.x*t[2],z+q.w*t[2]+q.x*t[1]-q.y*t[0]]};
const V=a=>({x:a[0],y:a[1],z:a[2]});
(async()=>{
 await R.init();
 const world=new R.World(V([0,-9.81,0]));const SUB=4,dt=1/60,h=dt/SUB;
 world.timestep=h;world.numSolverIterations=8;
 const GND=1,MACH=2,ROCK=4,g=(m,f)=>(m<<16)|f;
 const n=700,verts=[],tris=[];
 for(let i=0;i<=n;i++){const z=-20+i*.15;for(const x of[-12,12])verts.push(x,ground(z),z)}
 for(let i=0;i<n;i++){const a=2*i;tris.push(a,a+2,a+1,a+1,a+2,a+3)}
 world.createCollider(R.ColliderDesc.trimesh(new Float32Array(verts),new Uint32Array(tris)).setFriction(.8)
  .setCollisionGroups(g(GND,ROCK|MACH)));
 const bodies={},def={};
 for(const b of item.body){def[b.name]=b;b.origin??=[0,0,0];
  const body=world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(...b.origin).setCanSleep(false));
  const c=b.center_of_mass??b.origin,ib=b.inertia_box;
  if(ib){const[k,l,m]=ib,q=b.mass/3;
   body.setAdditionalMassProperties(b.mass,V(c.map((v,i)=>v-b.origin[i])),V([q*(l*l+m*m),q*(k*k+m*m),q*(k*k+l*l)]),{x:0,y:0,z:0,w:1},true)}
  const vol=b.shape.reduce((t,s)=>t+8*s.box[0]*s.box[1]*s.box[2],0);
  for(const s of b.shape){const a=-0||(s.rot_deg?s.rot_deg[0]/D:0);
   const solid=b.name==='carrier';
   const d=R.ColliderDesc.cuboid(...s.box).setTranslation(...s.at.map((v,i)=>v-b.origin[i]))
    .setRotation({x:Math.sin(a/2),y:0,z:0,w:Math.cos(a/2)}).setFriction(b.friction??.6)
    .setDensity(ib?0:b.mass/vol).setCollisionGroups(g(MACH,solid?ROCK|GND:ROCK));
   if(solid)d.setFriction(.0);
   world.createCollider(d,body).owner=b.name}
  if(b.name==='carrier'){const k=item.track_pair[0],l=k.spacing*(k.stations-1)/2;
   for(const s of[1,-1])world.createCollider(R.ColliderDesc.cuboid(k.width/2,.2,l).setTranslation(s*k.x,.2,0).setFriction(0)
    .setDensity(0).setCollisionGroups(g(MACH,ROCK|GND)),body).owner='carrier'}
  bodies[b.name]=body}
 const joints=item.joint.map(j=>{const p=bodies[j.parent],c=bodies[j.child];
  const l=(b,a)=>V(a.map((v,i)=>v-def[b].origin[i]));
  const d=R.JointData.revolute(l(j.parent,j.at),l(j.child,j.at),V(j.axis));
  d.limitsEnabled=true;d.limits=[j.min_deg/D,j.max_deg/D];
  world.createImpulseJoint(d,p,c,true);
  return{...j,p,c,ram:item.ram.find(r=>r.joint===j.name),set:0}});
 const angle=j=>{const a=j.p.rotation(),b=j.c.rotation();
  const f=rot(a,[0,0,1]),k=rot(b,[0,0,1]);
  return(Math.atan2(k[1],k[2])-Math.atan2(f[1],f[2]))};
 const wrap=a=>Math.atan2(Math.sin(a),Math.cos(a));
 const rocks=[];
 const bell=()=>Math.sqrt(-2*Math.log(rnd()+1e-9))*Math.cos(2*Math.PI*rnd());
 const sizes=opt.sizes?JSON.parse(fs.readFileSync(opt.sizes)):Array.from({length:400},()=>{
  const a=Math.min(1.2,Math.max(.15,.39*Math.exp(.42*bell())));return[a,a*(.6+.3*rnd()),a*(.7+.3*rnd())]});
 for(let i=0;i<opt.rocks;i++){
  const q=sizes[Math.floor(rnd()*sizes.length)].map(v=>v*opt.scale);
  if(opt.max&&2*Math.max(...q)>opt.max){i--;continue}
  const half=opt.only?[opt.only/2,opt.only/2*.9,opt.only/2*.95]:q.slice(0,3);
  const pts=[];
  for(let k=0;k<18;k++){const y=1-2*(k+.5)/18,r=Math.sqrt(1-y*y),a=k*2.39996+rnd()*.5,m=.98+.10*rnd();
   pts.push(half[0]*r*Math.cos(a)*m,half[1]*y*m,half[2]*r*Math.sin(a)*m)}
  const z=opt.rocks===1?9:8+i*(opt.lane??34)/opt.rocks+rnd(),x=(rnd()-.5)*(opt.width??2.3);
  const buried=Math.min(.85,opt.buried??(.15+.6*rnd()));
  const y=ground(z)+half[1]*(1-2*buried);
  const yaw=rnd()*6.28;
  const body=world.createRigidBody(R.RigidBodyDesc.fixed().setTranslation(x,y,z).setRotation({x:0,y:Math.sin(yaw/2),z:0,w:Math.cos(yaw/2)})
   .setAngularDamping(.4).setCcdEnabled(false));
  const c=world.createCollider(R.ColliderDesc.convexHull(new Float32Array(pts)).setDensity(1350).setFriction(.6)
   .setCollisionGroups(g(ROCK,MACH|ROCK)),body);
  const mass=1350*c.volume();
  const hold=12e3*Math.pow(mass/300,.6)*(buried/.5)*(.3+1.7*rnd());
  rocks.push({body,c,mass,half,buried,hold,x,z,push:0,free:false,sunk:true,low:y-half[1],pts})}
 const proc=spawn(lua,[host,step]);
 let err='';proc.stderr.on('data',d=>{err+=d;if(opt.log)process.stderr.write(d)});
 const rl=readline.createInterface({input:proc.stdout});const wait=[];rl.on('line',l=>wait.shift()(l));
 proc.on('exit',c=>{if(wait.length){console.error(err.slice(-1500));process.exit(2)}});
 const ask=l=>new Promise(r=>{wait.push(r);proc.stdin.write(l+'\n')});
 const box=bodies.box,car=bodies.carrier;
 const cutKN=()=>Math.round((stats.cut||0)/1e3);
 const inBox=(r,front=.35)=>{const p=r.body.translation(),b=box.translation(),q=box.rotation();
  const l=rot({x:-q.x,y:-q.y,z:-q.z,w:q.w},[p.x-b.x,p.y-b.y,p.z-b.z]);
  return Math.abs(l[0])<1.5&&l[2]>-1.65&&l[2]<front&&l[1]>-.05&&l[1]<2.4};
 let total=item.body.reduce((t,b)=>t+b.mass,0),phase='pick',clock=0,v=0,stats={peak:0,drag:0,stall:0,tilt:0},travel=0;
 let press='-',deeper=Math.round(opt.depth/.05);
 const frames=[];
 for(let tick=0;tick<opt.seconds*60;tick++){
  clock+=dt;
  const q=car.rotation(),fwd=rot(q,[0,0,1]),lv=car.linvel();v=lv.x*fwd[0]+lv.y*fwd[1]+lv.z*fwd[2];
  const p=box.translation(),f=rot(box.rotation(),[0,0,1]),c=car.translation();
  const rows=[];
  world.forEachCollider(k=>{if(k.owner!=='box')return;
   world.contactPairsWith(k,o=>{const r=rocks.find(r=>r.c.handle===o.handle);if(!r)return;
    world.contactPair(k,o,(m,flip)=>{const s=flip?o:k,tr=s.translation(),ro=s.rotation();
     for(let i=0;i<m.numContacts();i++){if(m.contactDist(i)>.01)continue;const l=m.localContactPoint1(i);if(!l)continue;
      const w=rot(ro,[l.x,l.y,l.z]);rows.push(tr.x+w[0],tr.y+w[1],tr.z+w[2])}})})});
  const last=rocks.every(r=>inBox(r)||r.body.translation().z<p.z-1);
  if(phase==='pick'&&(c.z>(opt.finish??40)||clock>opt.seconds-(opt.dump?22:0))){phase=opt.dump?'lift':'done';stats.pickTime=clock;
   stats.held=rocks.filter(r=>inBox(r)).length;stats.heldMass=rocks.filter(r=>inBox(r)).reduce((t,r)=>t+r.mass,0);stats.caught=rocks.map(r=>inBox(r));stats.reached=rocks.map(r=>r.z<p.z);stats.where=rocks.map(r=>{const t=r.body.translation();return[+(t.z-p.z).toFixed(1),+(t.x-p.x).toFixed(1),+(t.y-ground(t.z)).toFixed(1)]})}
  if(phase==='done')break;
  let lever={travel:0,pick:0,lift:0,curl:0,rake:0};
  const a=joints.map(j=>wrap(angle(j))*D);
  if(phase==='pick'){lever.travel=clock>2?1:0;lever.pick=1}
  if(phase==='lift'){stats.lt??=clock;const t=clock-stats.lt;
   if(t<3.5)lever.lift=0;else if(a[0]<49&&t<13)lever.lift=1;
   else{stats.raised??=rocks.filter(r=>inBox(r,.95)).length;stats.up??=rocks.map(r=>inBox(r,.95));stats.height??=p.y-ground(p.z);
    stats.dt??=clock;lever.curl=-1;if(clock-stats.dt>7){stats.left=rocks.filter(r=>inBox(r,.95)).length;break}}}
  press='-';if(tick%2===0&&deeper!==0&&tick>4){press=deeper>0?'deeper':'shallower';deeper-=Math.sign(deeper)}
  const line=[dt,v,p.y-ground(p.z),1,1,opt.contacts?0:1,p.x,p.y,p.z,...f,c.x,c.y,c.z,...a,lever.travel,lever.pick,lever.lift,lever.curl,lever.rake,press,
   rows.length/3,...rows].map(x=>typeof x==='number'?+x.toFixed(5):x).join(' ');
  const out=(await ask(line)).split(' ').map(Number);
  if(opt.trace&&tick%opt.trace===0){const r=rocks[0],b=r.body.translation();
   console.error(`t=${clock.toFixed(2)} v=${v.toFixed(2)} car=${c.z.toFixed(2)},${c.y.toFixed(2)} O=${p.z.toFixed(2)},${p.y.toFixed(2)} a=${a.map(x=>x.toFixed(1))} out=${out.map(x=>x.toFixed(2))} rock=${b.z.toFixed(2)},${b.y.toFixed(2)} free=${r.free?1:0}${r.sunk?1:0} rows=${rows.length/3} cut=${(stats.cut/1e3).toFixed(0)} held=${rocks.filter(r=>inBox(r)).length} near=${rocks.map((r,i)=>{const t=r.body.translation();return[i,(t.z-p.z).toFixed(1),(t.y-p.y).toFixed(1)]}).filter(q=>Math.abs(q[1])<2.2).map(q=>q.join(':'))}`)}
  let flow=0;joints.forEach((j,i)=>flow+=Math.abs(out[i])*j.ram.rate_deg/D*j.ram.relief);
  const supply=Math.min(1,1.15*item.engine[0].power/Math.max(1,flow*.75));
  for(let s=0;s<SUB;s++){
   for(const b of Object.values(bodies)){b.resetForces(true);b.resetTorques(true)}
   joints.forEach((j,i)=>{const th=wrap(angle(j)),rate=out[i]*supply*j.ram.rate_deg/D;
    j.set+=rate*h;const lead=.05;j.set=Math.max(th-lead,Math.min(th+lead,j.set));
    const ax=rot(j.p.rotation(),j.axis),wp=j.p.angvel(),wc=j.c.angvel();
    const w=(wc.x-wp.x)*ax[0]+(wc.y-wp.y)*ax[1]+(wc.z-wp.z)*ax[2];
    const k=j.ram.relief/.02;let T=k*(j.set-th)+k*.06*(rate-w);
    T=Math.max(-j.ram.relief,Math.min(j.ram.relief,T));
    const t=ax.map(v=>v*T);j.c.addTorque(V(t),true);j.p.addTorque(V(t.map(v=>-v)),true)});
   const drv=item.hydrostatic_drive[0],want=lever.travel*drv.top_speed*opt.speed;
   const cap=Math.min(.95*total*9.81,drv.rimpull,drv.power??.8*item.engine[0].power/Math.max(.3,Math.abs(v)));
   const thrust=Math.max(-cap,Math.min(cap,9e5*(want-v)));
   const cp=car.translation(),cl=car.linvel();
   car.addForceAtPoint(V(fwd.map(x=>x*thrust)),V([cp.x,cp.y+.02,cp.z]),true);
   car.addForceAtPoint(V([-4e5*cl.x,0,0]),V([cp.x,cp.y,cp.z]),true);
   const yaw=Math.atan2(fwd[0],fwd[2]),aim=Math.max(-.2,Math.min(.2,-.35*cp.x));
   car.addTorque(V([0,Math.max(-4.5e5,Math.min(4.5e5,4e6*(aim-yaw)-2.5e6*car.angvel().y)),0]),true);
   let cut=0;const bq=box.rotation(),bv=box.linvel();
   for(const s of def.box.shape){if(s.box[0]>.05)continue;
    const tipz=s.at[2]+s.box[2]-def.box.origin[2],drop=s.rot_deg?Math.sin(s.rot_deg[0]/D)*s.box[2]:0;
    const w=rot(bq,[s.at[0],s.at[1]-drop-s.box[1]-def.box.origin[1],tipz]);const b=box.translation();
    const pt=[b.x+w[0],b.y+w[1],b.z+w[2]],d=ground(pt[2])-pt[1];if(d<=0)continue;
    const F=110e3*d*d+(s.rot_deg?0:4e4*d);cut+=F;
    box.addForceAtPoint(V([0,.35*F,-F*Math.tanh(bv.z/.05)]),V(pt),true)}
   stats.cut=cut;stats.drag=Math.max(stats.drag,cut);
   for(const r of rocks){
    if(!r.free){
     let push=0;
     world.contactPairsWith(r.c,o=>{if(!o.owner)return;world.contactPair(r.c,o,m=>{for(let i=0;i<m.numContacts();i++)push+=Math.abs(m.contactImpulse(i))/h;
       if(m.numContacts()&&total*Math.abs(v)/.5>r.hold)r.ahead=true})});
     r.push+=(push-r.push)*h/.25;
     if(r.push>r.hold||r.ahead){r.free=true;r.body.setBodyType(R.RigidBodyType.Dynamic,true)}
     continue}
    if(!r.sunk)continue;
    if(opt.soil==='pop')r.low+=.7*h;
    const q=r.body.rotation(),t=r.body.translation();let low=1e9;
    for(let i=0;i<r.pts.length;i+=3){const w=rot(q,[r.pts[i],r.pts[i+1],r.pts[i+2]]);low=Math.min(low,t.y+w[1])}
    const pen=ground(t.z)-low;
    if(pen<.03){r.sunk=false;r.c.setCollisionGroups(g(ROCK,MACH|ROCK|GND));r.body.resetForces(true);continue}
    const u=r.body.linvel(),m=r.mass,full=Math.max(.05,2*r.half[1]*r.buried),share=Math.min(1,pen/full);
    const sp=Math.hypot(u.x,u.z)+1e-6,drag=Math.min(opt.soil==='pop'?.5*m*9.81:.6*r.hold*share+.5*m*9.81,m*sp/h*.5);
    const up=Math.max(0,m*9.81*1.0*Math.min(3,1+(r.low-low)/.05)-m*4*Math.min(0,0)-m*6*u.y);
    r.body.resetForces(true);r.body.addForce(V([-drag*u.x/sp,low<=r.low+.02?up:0,-drag*u.z/sp]),true);
    const w=r.body.angvel();r.body.resetTorques(true);const kt=m*r.half[0]*r.half[0]*3*share;r.body.addTorque(V([-kt*w.x,-kt*w.y,-kt*w.z]),true)}
   world.step()}
  if(phase==='pick'&&clock>6&&v<.1)stats.stall+=dt;
  const up=rot(car.rotation(),[0,1,0]);stats.tilt=Math.max(stats.tilt,Math.acos(Math.min(1,up[1]))*D);
  if(up[1]<.985&&!stats.tipped)stats.tipped=`${phase}@${clock.toFixed(1)} a=${a.map(x=>x.toFixed(0))} v=${v.toFixed(1)} held=${rocks.filter(r=>inBox(r)).length} over=${cutKN()}`;
  if(opt.frames&&tick%opt.frames===0)frames.push({t:clock,b:Object.fromEntries(Object.entries(bodies).map(([k,b])=>[k,[b.translation(),b.rotation()]])),
   r:rocks.map(r=>[r.body.translation(),r.body.rotation()])});
 }
 proc.kill();
 if(opt.frames)fs.writeFileSync(opt.out,JSON.stringify({frames,rocks:rocks.map(r=>({pts:r.pts}))}));
 const fit=r=>2*Math.max(...r.half)<=1.5&&Math.abs(r.x)+Math.min(r.half[0],r.half[2])*.5<1.45;
 console.log(JSON.stringify({seed:opt.seed,soil:opt.soil,total:rocks.length,fit:rocks.filter(fit).length,held:stats.held,
  fitHeld:rocks.filter((r,i)=>fit(r)&&stats.caught?.[i]).length,t:Math.round(stats.heldMass)/1000,raised:stats.raised,fitReached:rocks.filter((r,i)=>fit(r)&&stats.reached?.[i]).length,fitUp:rocks.filter((r,i)=>fit(r)&&stats.up?.[i]).length,left:stats.left,
  lip:+(stats.height??0).toFixed(2),stall:+stats.stall.toFixed(1),tilt:+stats.tilt.toFixed(1),drag:Math.round(stats.drag/1000),time:+(stats.pickTime??0).toFixed(0),
  rocks:opt.verbose?rocks.map((r,i)=>[+(2*Math.max(...r.half)).toFixed(2),Math.round(r.mass),+r.x.toFixed(2),+r.buried.toFixed(2),r.free?1:0,stats.caught?.[i]?1:0,...(stats.where?.[i]??[0])].join('/')):undefined,
  tipped:stats.tipped,toast:[...new Set(err.match(/TOAST.*/g)||[])]}));
 process.exit(0)})();
