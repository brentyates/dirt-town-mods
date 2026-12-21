import struct
import sys
from collections import defaultdict
from itertools import product
from pathlib import Path

LIFT=.0025
NEAR=.0008
SPECK=1e-5
LIMIT=.015

def dot(a,b): return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def sub(a,b): return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def add(a,b): return (a[0]+b[0],a[1]+b[1],a[2]+b[2])
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def turn(q,v):
    x,y,z,w=q
    t=cross((x,y,z),v)
    t=(2*t[0],2*t[1],2*t[2])
    u=cross((x,y,z),t)
    return (v[0]+w*t[0]+u[0],v[1]+w*t[1]+u[1],v[2]+w*t[2]+u[2])

def join(a,b):
    x,y,z=cross(a[:3],b[:3])
    return (a[3]*b[0]+b[3]*a[0]+x,a[3]*b[1]+b[3]*a[1]+y,a[3]*b[2]+b[3]*a[2]+z,
            a[3]*b[3]-dot(a[:3],b[:3]))

def clip(ring,side):
    kept=[]
    values=[side(p) for p in ring]
    for j in range(len(ring)):
        u,v=values[j-1],values[j]
        if (u<0)!=(v<0):
            k=u/(u-v)
            kept.append(tuple(p+(q-p)*k for p,q in zip(ring[j-1],ring[j])))
        if v>=0: kept.append(ring[j])
    return kept

def shared(a,b):
    for i in range(3):
        (px,py),(qx,qy)=b[i-1],b[i]
        a=clip(a,lambda p:(qx-px)*(p[1]-py)-(qy-py)*(p[0]-px))
        if len(a)<3: return []
    return a

def size_of(a):
    return abs(sum(a[i-1][0]*a[i][1]-a[i][0]*a[i-1][1] for i in range(len(a))))/2

def conflict(face,other):
    _,n,p,_,flat,_,_,_,scale,_=face
    _,m,q,_,tris,_,_,_,_,_=other
    axis=max(range(3),key=lambda k:abs(n[k]))
    u,v=[k for k in range(3) if k!=axis]
    def gap(at):
        x=[0,0,0]
        x[u],x[v]=at
        x[axis]=p[axis]-(n[u]*(at[0]-p[u])+n[v]*(at[1]-p[v]))/n[axis]
        return dot(sub(x,q),m)
    close,low=0,0
    for s in flat:
        for t in tris:
            ring=shared(s,t)
            if len(ring)<3: continue
            near=clip(clip(ring,lambda x:NEAR-gap(x)),lambda x:NEAR+gap(x))
            if len(near)<3: continue
            close+=size_of(near)/scale
            low=min(low,*map(gap,ring))
    return LIFT-low if close>SPECK else 0

def patches(raw):
    parts,groups,count,_=struct.unpack_from('<4I',raw,8)
    table=24+64*parts
    vertices=table+20*groups
    indices=vertices+28*count
    frames=[]
    for i in range(parts):
        _,parent,*xyz,x,y,z,w=struct.unpack_from('<32si7f',raw,24+64*i)
        at,spin=tuple(xyz),(x,y,z,w)
        if parent>=0:
            base,q=frames[parent]
            at,spin=add(base,turn(q,at)),join(q,spin)
        frames.append((at,spin))
    result=[]
    floor=defaultdict(lambda:9)
    for g in range(groups):
        part,_,start,size,base=struct.unpack_from('<5I',raw,table+20*g)
        at,spin=frames[part]
        ids=[base+i for i in struct.unpack_from(f'<{size}I',raw,indices+4*start)]
        points,normals={},{}
        for i in set(ids):
            *p,a,b,c=struct.unpack_from('<6f',raw,vertices+28*i)
            points[i]=add(at,turn(spin,p))
            normals[i]=turn(spin,(a,b,c))
        floor[part]=min(floor[part],*(p[1] for p in points.values()))
        root={i:i for i in points}
        def find(i):
            while root[i]!=i:
                root[i]=root[root[i]]
                i=root[i]
            return i
        for j in range(0,size,3):
            a,b,c=map(find,ids[j:j+3])
            root[b]=a
            root[find(c)]=a
        sets=defaultdict(list)
        for j in range(0,size,3): sets[find(ids[j])].append(ids[j:j+3])
        for tris in sets.values():
            n=normals[tris[0][0]]
            p=points[tris[0][0]]
            members={i for tri in tris for i in tri}
            if any(dot(normals[i],n)<.99999 or abs(dot(sub(points[i],p),n))>.0002 for i in members): continue
            axis=max(range(3),key=lambda k:abs(n[k]))
            u,v=[k for k in range(3) if k!=axis]
            flat=[]
            for tri in tris:
                ring=[(points[i][u],points[i][v]) for i in tri]
                (ax,ay),(bx,by),(cx,cy)=ring
                area=(bx-ax)*(cy-ay)-(by-ay)*(cx-ax)
                if abs(area)<1e-9: continue
                flat.append(ring if area>0 else ring[::-1])
            if not flat: continue
            area=sum((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]) for a,b,c in flat)/2/abs(n[axis])
            colour=raw[vertices+28*tris[0][0]+24:][:3]
            lo=[min(points[i][k] for i in members) for k in range(3)]
            hi=[max(points[i][k] for i in members) for k in range(3)]
            result.append((area,n,p,colour,flat,lo,hi,members,abs(n[axis]),part))
    result=[(*r[:9],r[1][1]<-.5 and r[5][1]<floor[r[9]]+LIMIT) for r in result]
    result.sort(key=lambda r:-r[0])
    return result,vertices

def overlaps(raw):
    faces,vertices=patches(raw)
    buckets=defaultdict(list)
    pairs=[]
    for i,(area,n,p,colour,_,lo,hi,_,_,_) in enumerate(faces):
        key=[round(20*x) for x in n]
        for a,b,c in product((-1,0,1),repeat=3):
            for j in buckets.get((key[0]+a,key[1]+b,key[2]+c),()):
                _,m,_,other,_,low,high,_,_,_=faces[j]
                if other==colour or dot(m,n)<.9995: continue
                if any(lo[k]>high[k]+NEAR or hi[k]<low[k]-NEAR for k in range(3)): continue
                lift=conflict(faces[i],faces[j])
                if lift: pairs.append((i,j,lift))
        buckets[tuple(key)].append(i)
    return faces,vertices,pairs

def separate(path):
    raw=bytearray(Path(path).read_bytes())
    moved=0
    for _ in range(12):
        faces,vertices,pairs=overlaps(raw)
        if not pairs: break
        rank=defaultdict(float)
        for i,j,lift in pairs:
            if not faces[i][9]: rank[i]=max(rank[i],rank[j]+lift)
        for i,j,lift in sorted(pairs,reverse=True):
            if faces[i][9]: rank[j]=min(rank[j],rank[i]-lift)
        for i,lift in rank.items():
            if abs(lift)>LIMIT: raise ValueError(f'{path}: a face needs {1000*lift:.0f} mm of lift, fix the model')
            for v in faces[i][7]:
                at=vertices+28*v
                *p,a,b,c=struct.unpack_from('<6f',raw,at)
                struct.pack_into('<3f',raw,at,*(x+n*lift for x,n in zip(p,(a,b,c))))
        moved+=len(rank)
    else:
        raise ValueError(f'{path}: overlapping faces remain')
    Path(path).write_bytes(raw)
    print(Path(path).name,'separated',moved,'overlapping faces',flush=True)

if __name__=='__main__':
    for name in sys.argv[1:]: separate(name)
