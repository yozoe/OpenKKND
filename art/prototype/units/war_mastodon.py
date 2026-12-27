"""War mastodon. Steps: reference, preview, body0..body9, gun, pack, check."""
import os, sys, struct, math, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
root=Path(K.R)
name='war_mastodon'
design=root/'art/design'/name
out=root/'art/prototype/out'
packfile=root/'bin/HD'/f'{name}.hds'
step=sys.argv[-1]
L=K.L(str(root/'bin/LEVELS/640/SPRITES.LVL'))
pal=np.array(K.mapitem(K.L(str(root/'bin/LEVELS/640/SURV_01.LVL')))[1],np.uint8)
base=L.tab('MOBD')[38]
gun,idle,walk=1472,1600,1728

def frame(t,d,f=0):
    return L.u(L.u(base+t+d*4)+4+4*f)

def mount(d):
    return np.array(struct.unpack_from('<ii',L.d,L.u(frame(idle,d)+24)+4))/256

def layer(tile,t,d,f,at,index=None):
    p=frame(t,d,f)
    x,y=np.rint(at-4*np.array(struct.unpack_from('<ii',L.d,p))).astype(int)
    i=L.u(p+12)
    if index is None:
        w,h,b,_,_=L.sprite(i)
        a=np.frombuffer(b,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        rgb=pal[a]
        alpha=(a[...,None]!=0)*255
    else:
        w,h,v=K.raw_hash(L,i)
        dx,dy,w,h,o=index[v,w,h,L.u(i+4)&1]
        x+=dx
        y+=dy
        a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        rgb,alpha=a[...,2::-1],a[...,3:]
        assert np.frombuffer(data,np.uint8,w*h,o+w*h*4).max()>200
    h,w=rgb.shape[:2]
    H,W=tile.shape[:2]
    s=np.s_[max(0,-y):min(h,H-y),max(0,-x):min(w,W-x)]
    dst=tile[max(0,y):min(H,y+h),max(0,x):min(W,x+w)]
    dst[:]=np.minimum(255,rgb[s]+dst*(1-alpha[s]/255))

if step=='reference':
    img=np.full((6*344,4*384,3),165,np.uint8)
    for j in range(24):
        d=j if j<16 else 4
        tile=img[j//4*344:][:344,j%4*384:][:,:384]
        if j<22:
            layer(tile,idle if j<16 else walk,d,0 if j<16 else j-16,(192,184))
        if j<16 or j>=22:
            layer(tile,gun,6 if j==23 else d,0,(192,184)+mount(d)*4)
        if j<16: print(d,mount(d))
    K.png(str(design/'original.png'),img.shape[1],img.shape[0],img.tobytes())
    sys.exit()

rows=[(walk,f) for f in range(10)]+[(idle,0),(gun,0)]
for t,f in rows:
    for d in range(16):
        seq=L.u(base+t+d*4)
        assert seq+4+4*f in L.ptr and seq+(44 if t==walk else 8) not in L.ptr
        if t!=gun:
            assert L.u(frame(t,d,f)+24)==L.u(frame(idle,d)+24)

if step=='check':
    data=packfile.read_bytes()
    magic,v,s,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,s,count)==(b'KHDS',1,4,176)
    index={}
    for j in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+j*36)
        index[rec[:4]]=rec[4:]
    cases=[(idle,d,0) for d in range(16)]+[(walk,d,f) for d in (4,7) for f in range(10)]
    # Keep full 4x pairs in the inspection sheets. Reduce only the final overview.
    img=np.empty((6*424,6*2*488,3),np.uint8)
    for j,(t,d,f) in enumerate(cases):
        for hd in range(2):
            tile=img[j//6*424:][:424,(j%6*2+hd)*488:][:,:488]
            tile[:]=(207,175,125) if j%2 else (218,188,139)
            at=np.array([232,218])
            layer(tile,t,d,f,at,index if hd else None)
            layer(tile,gun,d,0,at+4*mount(d),index if hd else None)
    for t,f in rows:
        for d in range(16):
            layer(np.zeros((488,488,3),np.uint8),t,d,f,(244,244),index)
    def save(a,n):
        K.png(str(out/(name+'_'+n+'.png')),a.shape[1],a.shape[0],a.tobytes())
    # Four pairs per line, nine lines.
    img=img.reshape(6,424,6,976,3).transpose(0,2,1,3,4).reshape(9,4,424,976,3).transpose(0,2,1,3,4).reshape(3816,3904,3)
    save(img,'pairs')
    save(img[:848,1952:],'diagonal')
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',str(out/(name+'_pairs.png')),'--out',str(design/'check.jpg')],check=True)
    sys.exit()

from common import *
from hdpack import Pack,load
from vehicles import place
from math import sin,cos,pi
import random
V=Vector
bodycell=(112,104)
bodyanchor=(54,56)
gcell=(72,68)
ganchor=(36,34)
def sheet(tag):
    return str(out/(name+'_'+tag+'.png'))

if step=='pack':
    pack=Pack()
    for f in range(10):
        pixels=load(sheet('body'+str(f)),vivid=1.15,contrast=1.15)
        # Find clear seams between projections, including long tusk shadows.
        peak=pixels[:,:,3].max(axis=0).reshape(-1,4).max(axis=1)
        seams=[0]
        for d in range(1,16):
            mid=d*bodycell[0]
            seam=min(range(mid-7,mid+13),key=lambda x:(max(peak[x-1],peak[x]),abs(mid-x)))
            seams.append(seam)
        seams.append(16*bodycell[0])
        for d in range(16):
            left,right=seams[d:d+2]
            tile=pixels[:,4*left:4*right]
            cell=(right-left,bodycell[1])
            anchor=(bodyanchor[0]+d*bodycell[0]-left,bodyanchor[1])
            pack.add(name,38,walk+4*d,d,f,tile,0,0,cell,anchor)
            if L.u(L.u(frame(idle,d)+12)+8)==L.u(L.u(frame(walk,d,f)+12)+8):
                pack.add(name,38,idle+4*d,d,0,tile,0,0,cell,anchor)
    pixels=load(sheet('gun'),vivid=1.15,contrast=1.15)
    for d in range(16):
        pack.add('twin',38,gun+4*d,d,0,pixels,d,0,gcell,ganchor)
    assert len(pack.found)==176
    pack.save(name)
    sys.exit()

# Coordinates are original pixels. +Y points towards the trunk.
colors=dict(fur=(.087,.076,.074),mane=(.15,.13,.122),deep=(.052,.044,.042),
    skin=(.084,.072,.069),dust=(.12,.091,.068),nail=(.24,.195,.145),
    bone=(.39,.34,.26),hide=(.048,.025,.016),rope=(.24,.148,.072),
    blue=(.012,.087,.316),edge=(.022,.166,.48),navy=(.006,.029,.093),
    iron=(.088,.082,.079),steel=(.196,.181,.16),rust=(.16,.061,.022),
    black=(.009,.006,.004),eye=(.56,.21,.029))
parts={}
def add(c,v,f):
    vs,fs=parts.setdefault(c,([],[]))
    start=len(vs)
    vs.extend(V(p)*PX for p in v)
    fs.extend(tuple(start+i for i in face) for face in f)

def finish():
    for c,(v,f) in parts.items():
        hard=c in ('blue','edge','navy','iron','steel','rust')
        m=material(c,colors[c],.53 if hard else .83,.38 if hard else 0,.52,13,.22 if not hard else .09)
        o=mesh_object(c,v,f,m,c not in ('blue','navy','edge'))
        if c in ('blue','navy','edge'):
            mod=o.modifiers.new('rolled edges','BEVEL')
            mod.width=.036
            mod.segments=2
    parts.clear()

def rings(c,rs):
    n=len(rs[0])
    f=[]
    for j in range(len(rs)-1):
        for i in range(n):
            k=j*n+i
            l=j*n+(i+1)%n
            f.append((k,l,l+n,k+n))
    f.extend([tuple(reversed(range(n))),tuple(range((len(rs)-1)*n,len(rs)*n))])
    add(c,[p for r in rs for p in r],f)

def tube(c,pts,r,n=12):
    pts=list(map(V,pts))
    rs=[]
    if isinstance(r,(float,int)):r=[r]*len(pts)
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if not i: a=V((1,0,0)) if abs(tangent.x)<.9 else V((0,1,0))
        b=tangent.cross(a).normalized()
        a=b.cross(tangent)
        rs.append([p+float(r[i])*(a*cos(2*pi*k/n)+b*sin(2*pi*k/n)) for k in range(n)])
    rings(c,rs)

def ball(c,p,r,n=14):
    x,y,z=p
    a,b,h=r
    rings(c,[[(x+a*cos(t)*cos(u),y+b*cos(t)*sin(u),z+h*sin(t))
             for u in [k*2*pi/n for k in range(n)]]
             for t in np.linspace(-1.56,1.56,n//2+2)])

def box(c,p,r):
    x,y,z=p
    a,b,h=r
    rings(c,[[(x+i*a,y+j*b,z+k*h) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in (-1,1)])

def coat(c,p,r,count):
    ball(c,p,r,22)
    # Tapered overlapping locks combed back from the crown.
    for j in range(count):
        u=random.uniform(0,2*pi)
        z=random.uniform(-.75,1)
        a=math.sqrt(1-z*z)
        normal=V((a*cos(u),a*sin(u),z))
        q=V(p)+V([normal[k]*r[k] for k in range(3)])
        tip=V((normal.x*.8,-1.9,-2.6))+normal*1.1
        col=random.choice([c,c,'fur','mane' if z>.25 else 'deep'])
        tube(col,[q-normal*1.1,q+tip*.25,q+tip*random.uniform(.8,1.45)],[1.16,1,.045],5)

def saddle():
    for s in (-1,1):
        for y in (-13,0):
            for dy in (-.65,0,.65):
                tube('hide',[(0,y+dy,41),(s*9,y+dy,37),(s*12.9,y+dy,29),(s*13,y+dy,22),(s*9,y+dy,14),(0,y+dy,11)],.79)
            box('steel',(s*13.5,y,26),(.55,1.65,1.5))
            box('hide',(s*14,y,26),(.3,1.08,.88))
        for k in (0,1):
            tube('rope',[(s*11,-13,34),(s*13.8,-9,29-k),(s*14,-5,28-k),(s*12,0,35)],.36,7)
        # Upswept, swept-back cheek plates.
        rings('navy',[[(s*x,y,z+dz) for x,y,z in [(8,-8,36),(11,-19,37),(16,-24,43),(16,-15,42),(11,-7,38)]] for dz in (0,2.4)])
        tube('blue',[(s*16,-24,45.4),(s*16,-15,44.4),(s*11,-7,40.4)],.54,7)
        for k in range(5):
            ball('steel',(s*(11+.85*k),-8-k*1.8,40.4+k*.62),(.34,)*3,8)
    box('hide',(0,-6,39),(10,8,1.45))
    box('blue',(0,-6,41),(10.2,7.5,1))
    for s in (-1,1):
        box('navy',(s*10,-6,37),(1.15,7.45,4.2))
        for y in (-12,0):
            ball('steel',(s*9,y,42),(.6,)*3,8)
    tube('iron',[(0,-6,41.8),(0,-6,43.6)],6.8,28)
    tube('steel',[(0,-6,43.6),(0,-6,44)],6.25,28)
    tube('black',[(0,-6,44),(0,-6,45)],5.2,28)
    for k in range(32):
        x=random.choice([-1,1])*random.uniform(8.7,10.1)
        ball(random.choice(['rust','steel','navy']),(x,random.uniform(-13,1),42),(.26,.64,.08),6)

def beast(f):
    random.seed(38)
    phase=2*pi*f/10
    bob=.85*cos(2*phase)
    coat('fur',(0,-7,26),(12.7,20,13.6),350)
    coat('mane',(0,7,28+bob*.4),(13,12,15),280)
    for s in (-1,1):
        for front in (False,True):
            # Hip, flexed knee, ankle and toe. Opposite pairs swing half a cycle apart.
            a=phase+(pi if s<0 else 0)+(0 if front else pi*.88)
            reach=6.8*cos(a)
            lift=4.1*max(0,-sin(a))**2
            hip=V((s*8,8 if front else -17,26+bob))
            foot=V((s*11.3,(6 if front else -23)+reach,3.3+lift))
            knee=hip.lerp(foot,.49)+V((s*3,-4 if front else 2,1+lift*.5))
            ankle=foot+V((0,-1,4))
            tube('deep',[hip,knee,ankle,foot],[6.6,5.6,4,4.5])
            coat('fur',hip.lerp(knee,.42),(5.8,7.3,8.9),66)
            coat('skin',knee,(5.2,5.4,5.5),32)
            ball('skin',ankle,(4.4,4.35,4.8))
            ball('dust',foot,(4.7,5,3.4))
            for k in (-1,0,1):
                ball('nail',foot+V((k*2.4,4-abs(k)*.8,-1.6)),(1.22,1.5,1.52),10)
    coat('fur',(0,15,29+bob),(9.6,9,10.3),145)
    ball('skin',(0,20,27+bob),(6.8,6.4,8))
    for s in (-1,1):
        ball('deep',(s*8,17,27+bob),(2.7,4,5))
        ball('skin',(s*9,18,27+bob),(1.6,3,4.3))
        ball('black',(s*5,24,28+bob),(1.35,1.23,1))
        ball('eye',(s*5.5,24.8,28+bob),(.57,)*3,10)
        tube('mane',[(s*3,25,30+bob),(s*6,24,30+bob),(s*8,20,28+bob)],[1.5,1.3,.5])
        ball('skin',(s*5,22,23+bob),(3.2,4,4))
        points=[]
        for t in np.linspace(0,1,23):
            points.append((s*(5+6*sin(t*2.55)),22+25*sin(t*1.73),23+bob-14*sin(2.63*t)))
        tube('bone',points,np.linspace(1.82,.09,len(points)),12)
    trunk=[(2*sin(phase)*t*t,22+6*sin(2.6*t),29+bob-23*t) for t in np.linspace(0,1,21)]
    tube('skin',trunk,[4.6-2.9*i/20+(.27 if i%2 else 0) for i in range(21)])
    tube('deep',[(0,-23,30),(0,-29,23),(sin(phase)*2,-30,14)],[1.7,1,.6])
    ball('deep',(sin(phase)*2,-30,14),(1.4,1.3,3))
    saddle()
    finish()

def cannon():
    random.seed(1472)
    tube('iron',[(0,0,-.4),(0,0,2)],5.1,24)
    box('navy',(0,1,3),(6.65,7.3,1.5))
    box('blue',(0,1,6),(6.9,7.6,3))
    box('edge',(0,2,9),(5.6,5.8,.46))
    box('blue',(0,1,9.45),(4,3.8,.28))
    rings('navy',[[(-x,y,z),(x,y,z),(x,y,9.1),(-x,y,9.1)] for x,y,z in [(5.8,-5,3),(4,-9,5),(2.5,-11,8)]])
    for s in (-1,1):
        x=s*2.98
        for c,y0,y1,r in [('iron',8,14,2.12),('rust',11,12,2.2),('steel',13,15,1.7),('steel',15,28,1.04),('iron',26,28.6,1.23),('black',28.6,28.7,.87)]:
            tube(c,[(x,y0,5),(x,y1,5)],r)
        for y in (-5,7):
            ball('steel',(s*5.8,y,9),(.51,)*3,8)
        for k in range(18):
            ball(random.choice(['rust','steel','navy']),(s*random.uniform(5.35,6.75),random.uniform(-6,8),9),(.34,.58,.13),7)
    for y in (-5.5,-4.6):
        tube('rope',[(-6.9,y,3),(-6.9,y,9),(0,y,9.7),(6.9,y,9),(6.9,y,3)],.42)
    finish()

sc=reset()
preview=step=='preview'
weapon=step=='gun'
dirs=[0,2,4,6,8,11] if preview else list(range(16))
cw,ch=gcell if weapon else bodycell
ax,ay=ganchor if weapon else bodyanchor
spots=[]
guns=[]
for col,d in enumerate(dirs):
    angle=-d*pi/8
    origin=np.array((col*cw+ax,ay))
    target=origin+mount(d)
    bearing=Matrix.Rotation(angle,3,'Z')@V((0,-6,45))
    pos=ground(*target)-PX*bearing
    pos.z=0
    pos.y-=45*PX*CE/SE
    pt=pos/PX+bearing
    error=np.linalg.norm(np.array([pt.x,-pt.y*SE-pt.z*CE])-target)
    print('bearing',d,round(error,4),flush=True)
    assert error<.01
    spots.append((angle,pos))
    guns.append((angle,ground(*(origin if weapon else target),0 if weapon else 45*PX)))
nr=1
if not weapon:
    for row in range(nr):
        place(lambda:beast(1 if preview else int(step[4:])+row),[(a,p+ground(0,row*ch)) for a,p in spots])
    mesh_object('sand',[(-30,-100,0),(220,-100,0),(220,20,0),(-30,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
if preview or weapon:
    place(cannon,guns)
camera(sc,cw*len(dirs),ch*nr,4)
render(sc,os.path.basename(sheet(step)),5 if preview else (12 if weapon else 6),transparent=True)
