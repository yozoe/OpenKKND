"""Salvaged 4x4. Blender steps: outline, preview, render, pack, check."""
import sys, struct, math, subprocess
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT/'art/prototype'))
import kknd_assets as K
D = ROOT/'art/design/pickup'
O = ROOT/'art/prototype/out'
OLD = O/'queue/pickup-v2.hds'
NEW = ROOT/'bin/HD/pickup.hds'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
def frame(d,t=1024,f=0):
    a=L.u(L.tab('MOBD')[47 if t==704 else 54]+t+d*4)
    p=L.u(a+4+4*f)
    i=L.u(p+12)
    w,h,v=K.raw_hash(L,i)
    return (v,w,h,L.u(i+4)&1),np.array(struct.unpack_from('<ii',L.d,p)),i,p

def point(d,t=1024,f=0):
    return np.array(struct.unpack_from('<ii',L.d,L.u(frame(d,t,f)[3]+24)+4))/256

def index(path):
    data=path.read_bytes()
    rows=[struct.unpack_from('<4I4iI',data,20+36*j) for j in range(struct.unpack_from('<I',data,12)[0])]
    return {r[:4]:(r[4:8],data[r[8]:r[8]+5*r[6]*r[7]]) for r in rows}

def jpg(name,a):
    tmp=O/'pickup_proof.png'
    K.png(str(tmp),a.shape[1],a.shape[0],a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(tmp),'--out',str(D/(name+'.jpg'))],check=True,stdout=subprocess.DEVNULL)

def original(d,t=1024,f=0):
    _,o,i,_=frame(d,t,f)
    w,h,b,*_=L.sprite(i)
    return o,np.frombuffer(b,np.uint8).reshape(h,w)

def reference():
    a=np.full((2,1,56,16,60,3),110,np.uint8)
    for f in range(2):
        for d in range(16):
            o,q=original(d,1024,f)
            x,y=(30,28)-o
            a[f,0,y:y+len(q),d,x:x+q.shape[1]]=np.where(q[...,None]>0,PAL[q],110)
    z=a[:,0].reshape(112,960,3).repeat(4,0).repeat(4,1)
    K.png(str(D/'original.png'),3840,448,z.tobytes())

if __name__=='__main__' and sys.argv[-1]=='reference':
    reference()
    sys.exit()

def gun_key(key):
    v,_,_,mirrored=key
    h=0x811c9dc5
    for b in (b'#gun_28_%08x%d' % (v,mirrored)).ljust(32,bytes(1)):
        h=((h^b)*0x01000193)&0xffffffff
    return h,32,1,0

def faded_blue(blob,offset,n):
    # Include faded cobalt at worn panel borders. Reject neutral steel and rubber.
    px=np.frombuffer(blob,np.uint8,4*n,offset).reshape(n,4)
    b,g,r,a=px.T.astype(np.float32)
    mask=np.frombuffer(blob,np.uint8,n,offset+4*n)
    strength=np.minimum((b-r)/np.maximum(b,1)-.267,(b-g)/np.maximum(b,1)-.12)
    coverage=np.clip(.5+strength*6,0,1)*np.clip((b-20)/12,0,1)
    np.maximum(mask,np.rint(255*coverage).astype(np.uint8),out=mask)

def tile(data,d,t=896,f=0,gun=True):
    bg=np.full((212,256,3),[213,180,129],float)
    origin=np.array([116,122])
    def paste(t,d,f,pos):
        key,o,i,_=frame(d,t,f)
        x,y=pos-4*o
        if data:
            if t==704 and gun_key(key) in data: key=gun_key(key)
            (dx,dy,w,h),raw=data[key]
            a=np.frombuffer(raw,np.uint8,4*w*h).reshape(h,w,4)
            x+=dx
            y+=dy
            rgb,alpha=a[...,2::-1],a[...,3:4]/255.
        else:
            _,q=original(d,t,f)
            q=q.repeat(4,0).repeat(4,1)
            rgb,alpha=PAL[q]*(q[...,None]>0),q[...,None]>0
            h,w=q.shape
        assert x>=0 and y>=0 and x+w<=256 and y+h<=212,(d,t,x,y,w,h)
        v=bg[y:y+h,x:x+w]
        v[:]=rgb+v*(1-alpha)
    paste(t,d,f,origin)
    if gun: paste(704,d if gun is True else gun%16,0,origin+(4*point(d,t,f)).astype(int))
    return np.clip(bg,0,255).astype(np.uint8)

def half(a):
    h,w=a.shape[:2]
    return a.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)

def proof(data):
    cases=[(d,896,0) for d in range(16)]+[(d,1024,f) for d in (4,6) for f in (0,1)]+[(10,896,0)]
    return np.vstack([np.hstack([tile(b,*c) for c in cases[j:j+3] for b in (None,data)]) for j in range(0,21,3)])

def check():
    old,new=index(OLD if OLD.exists() else NEW),index(NEW)    # OLD is not in Git
    assert new.keys()==old.keys()|{gun_key(frame(d,704)[0]) for d in range(16)}
    assert len(new)==64
    cover=[]
    for d in range(16):
        key=frame(d,704)[0]
        assert new[key]==old[key] and key==frame(d,768)[0]
        assert frame(d,896)[0]==frame(d)[0]
        assert np.array_equal(point(d,896),point(d))
        assert np.array_equal(point(d,1024,1),point(d)+[0,-1])
        for f in (0,1):
            (x,y,w,h),raw=new[frame(d,1024,f)[0]]
            a=np.frombuffer(raw,np.uint8)
            cover.append((a[4*w*h:][a[3:4*w*h:4]>242]>128).mean())
    print('mask range',min(cover),max(cover))
    # Reproduce the HdSprites.cpp colour mix on an independent gun traverse.
    red={}
    for key,(bounds,raw) in new.items():
        n=len(raw)//5
        v=np.frombuffer(raw,np.uint8).copy()
        px=v[:4*n].reshape(-1,4)
        rgb=px[:,2::-1].astype(int)
        light=(rgb@[2,3,1])[:,None]
        target=np.minimum(px[:,3:],np.array([228,46,32])*light//(PAL[10]@[2,3,1]))
        px[:,2::-1]=rgb+np.trunc((target-rgb)*v[4*n:,None]/255)
        red[key]=(bounds,v.tobytes())
    jpg('traverse',np.vstack([np.hstack([tile(red,d,1024,f,d+turn)
        for d in (2,6,10,14)]) for turn in (4,8,12) for f in (0,1)]))
    # Exercise every independently selected gun bearing on two diagonals.
    jpg('gun-turn',np.vstack([np.hstack([tile(new,d,1024,0,16+g)
        for g in range(start,start+4)]) for d in (6,14) for start in range(0,16,4)]))
    a,b=proof(old),proof(new)
    jpg('check',b)
    jpg('comparison',np.hstack([half(a),half(b)]))
    strip=np.vstack([np.hstack([half(tile(data,d)) for d in range(0,16,2)]) for data in [None,old,new]])
    jpg('eight',strip)
    ds=[0,4,6,10]
    panel=np.vstack([np.hstack([tile(new,d)[:,12:244] for d in ds[j:j+2]]) for j in (0,2)]).repeat(4,0).repeat(4,1)
    left=np.full((1696,2112,3),[213,180,129],np.uint8)
    tmp=O/'pickup_goal.bmp'
    subprocess.run(['sips','-s','format','bmp','-z','1408','2112',str(D/'gameview.png'),'--out',str(tmp)],check=True,stdout=subprocess.DEVNULL)
    buf=tmp.read_bytes()
    left[:1408]=np.frombuffer(buf,np.uint8,offset=struct.unpack_from('<I',buf,10)[0]).reshape(1408,2112,-1)[:,:,2::-1]
    for j,data in enumerate([old,new]):
        left[1436+j*114:1542+j*114,32:2080]=np.hstack([half(tile(data,d)) for d in range(16)])
    jpg('wasteland',np.hstack([left,panel]))

if __name__=='__main__' and sys.argv[-1]=='check':
    check()
    sys.exit()

from common import *
from vehicles import Mesh,V
from hdpack import Pack,load
CELL=(84,72)
ANCH=(34,38)
STEP=sys.argv[-1]
GRAY=STEP=='outline'
def box(m,x,y,z,w,l,h,c):
    a=np.array([x,y,z])
    b=np.array([w,l,h])/2
    m.box(a-b,a+b,c)

def model(f):
    m=Mesh()
    c=(.26,)*3
    box(m,0,-8,6,15.6,24,4,c)
    box(m,0,-3,10,13,9,4,c)
    box(m,0,12,5,15.6,16,2,c)
    box(m,0,-14,9,5.6,6,2,c)
    box(m,0,-20.5,5,15.6,1,3,c)
    for s in [-1,1]:
        box(m,7.2*s,12,7,1.2,16,2,c)
        m.tube([(8*s,1,5),(9*s,5,14)],1,c)
        for y in [-13,7]:
            m.tube([(5*s,y,4.13),(9*s,y,4.13)],3.8,c,24)
    m.out('blocks',Matrix.Scale(PX,4),smooth_=False)

from rifleman import grid_faces
blue=(.010,.049,.232)
bright=(.020,.071,.285)
navy=(.012,.027,.09)
iron=(.125,.117,.108)
steel=(.257,.249,.23)
black=(.012,.011,.011)
rust=(.146,.046,.017)
def shell(m,rings,c):
    m.add(np.vstack(rings),grid_faces(len(rings),len(rings[0])),c)

def rect(w,y0,y1,z):
    return [(-w,y0,z),(w,y0,z),(w,y1,z),(-w,y1,z)]

def top(m,x1,x2,y1,y2,z,u1,u2,v1,v2,tint=1):
    # Project the plan view, keeping the cobalt enamel and exposed chips distinct.
    p,q=math.ceil((x2-x1)*6),math.ceil((y2-y1)*6)
    x,y=np.meshgrid(np.linspace(x1,x2,p),np.linspace(y1,y2,q))
    u=np.interp(y,[y1,y2],[u1,u2])
    v=np.interp(x,[x1,x2],[v1,v2])
    rgb=sheet[(v*1.92).astype(int),(u*1.92).astype(int)]
    lum=np.clip(rgb.mean(2)/.32,.5,1.5)
    c=np.where((rgb[:,:,2]-rgb[:,:,0]>.035)[...,None],
               (lum**1.65*tint)[...,None]*blue,(rgb**2.2)*.53)
    # Local coordinates keep chipped seams and oil stains fixed as the body turns.
    height=np.full_like(x,z)
    hood=y1 < -10
    if hood or z>12:
        cuts=(-3.34,3.25) if hood else (-1.1,)
        for j,cut in enumerate(cuts):
            right=x>cut
            c[right]*=(.64 if j==0 else 2.16)
            height[right]+=.10
        if hood:
            c[x<cuts[0]]=c[x<cuts[0]]*.85+(.032,.043,.042)
            leak=((x+2.4)/1.7)**2+((y+12.8)/3.3)**2<1+.24*np.sin(5*y)
            c[leak]*=.29
        else:
            c[x<-1.1]*=1.26
        edge=np.minimum.reduce([x-x1,x2-x,y-y1,y2-y]+[abs(x-k) for k in cuts])
        # Torn enamel along seams, with larger exposed shoulders at access points.
        wave=np.sin(1.8*x+y)+np.sin(2.6*y-x)+.65*np.sin(7*x+5*y)+.42*np.cos(11*y-3*x)
        wear=.09+.26*wave
        for xx,yy in ([(-5,-18),(3.5,-10),(1,-19.8)] if hood else [(-4,-5),(5,2),(-1,.3)]):
            wear+=1.35*np.exp(-((x-xx)**2+(y-yy)**2)/2.9)
        c[edge<wear]=np.array([.208,.159,.111])*(1+.16*wave[edge<wear,None])
        for cut in cuts:
            c[abs(x-cut)<.21]=(.006,.008,.012)
    else:
        c[np.mod(y,1.6)<.21]*=.26
    verts=np.stack([x,y,height],2).reshape(-1,3)
    m.add(verts,[(i,i+1,i+p+1,i+p) for i in range(p*(q-1)) if i%p!=p-1],c.reshape(-1,3))

def stack(m,x):
    # Continuous rolled rim, dark inner wall and a recessed bore.
    a=np.linspace(0,2*np.pi,24,endpoint=False)
    rings=[]
    for y,z,r in [(1,4,.77),(1,8,.87),(4.9,13.8,.91),(5,14,.99),(5,14,.70),(3,10.8,.62)]:
        rings.append(np.stack([x+r*np.cos(a),y+r*np.sin(a),z+np.zeros_like(a)],1))
    shell(m,rings,np.repeat([iron,steel,steel,(.44,.41,.35),black,black],24,axis=0))

def tyre(m,s,y,f):
    a=(np.arange(120)+f*3)*np.pi/60
    lug=np.where(np.arange(120)%6<4,1,.89)
    v=[]
    for dx,r in [(-1.85,3.54),(-1.55,4.13),(-.05,4.13),(.05,4.13),(1.55,4.13),(1.85,3.54)]:
        r=r*(np.roll(lug,3 if dx>0 else 0) if r>3.6 else 1)
        v.append(np.stack([s*7+dx+np.zeros_like(a),y+r*np.cos(a),4.13+r*np.sin(a)],1))
    shade=np.tile(np.where(lug==1,1,.52),6)
    shell(m,v,shade[:,None]*(.042,.034,.026))
    for k,(r,c) in enumerate([(3.24,black),(2.16,rust if y>0 else iron),(1.8,(.062,.048,.039)),(.94,iron),(.55,steel)]):
        m.tube([(s*8.8,y,4.13),(s*(8.92+.09*k),y,4.13)],r,c,20)
    for a in np.arange(6)*np.pi/3+f*np.pi/10:
        yy,zz=y+1.39*np.cos(a),4.13+1.39*np.sin(a)
        m.tube([(s*9,yy,zz),(s*9.23,yy,zz)],.21,steel,7)

def truck(f):
    rng=np.random.default_rng(54)
    body,m,paint,wheels=Mesh(),Mesh(),Mesh(),Mesh()
    def b(x,y,z,w,l,h,c): box(body,x,y,z,w,l,h,c)
    # Frame, shallow bed, and inset arches. Leave air below the rocker panels.
    b(0,0,4.81,9.6,38,.94,black)
    b(0,-8,6.39,10.6,24,3.12,navy)
    b(0,11.5,5.1,11,16.9,1.5,navy)
    b(0,-13.9,7.94,15.7,12.2,.54,blue)
    b(0,-2.1,6.4,15.5,11.3,3.58,blue)
    b(0,19.45,6.13,15.8,1.15,4.2,blue)
    for i in range(9):
        b((i-4)*1.51,11,5.95,1.45,16,.38,navy)
    top(paint,-6.72,6.72,3,18.8,6.17,241,130,345,452,1.45)
    top(paint,-6.35,6.35,-19.88,-7.85,8.23,523,397,334,455,1.05)
    for y in (-13,7.7):
        m.tube([(-7,y,4.13),(7,y,4.13)],.8,black)
        for s in (-1,1):
            tyre(wheels,s,y,f)
            for i in range(3):
                b(4.6*s,y,3.7+.36*i,.63,8+i,.36,(.16,.155,.15))
    for s in (-1,1):
        b(7.35*s,11.5,7.98,1.25,16,.7,blue)
        b(7.12*s,-14,8.18,1.41,12,.32,bright)
        b(7.52*s,15.7,6,1,8.4,4,blue)
        b(7.43*s,-18.98,6,1.1,2.1,4,blue)
        for y in (-13,7.7):
            # Segmented arch with a chipped lower lip.
            for j in range(14):
                v=[]
                for dy in (-4.8+j*9.6/14,-4.8+(j+1)*9.6/14):
                    z=4.35+4.05*math.sqrt(max(0,1-(dy/4.8)**2))
                    v.append([(x,y+dy,h) for x,h in [(s*5,z),(s*5,8.59),(s*8,8.59),(s*(8.4+rng.uniform(0,.54)),z+rng.uniform(-.39,.23))]])
                shell(body,v if s>0 else v[::-1],blue)
                m.tube([v[0][-1],v[1][-1]],rng.uniform(.26,.47),rng.choice([rust,iron,steel]),6)
        b(7.87*s,-3.85,6.4,.38,6.95,3.78,(.315,.078,.024) if s<0 else bright)
        b(8.11*s,-5.8,6.54,.23,2.93,3.05,(.60,.54,.45) if s<0 else navy)
        b(8.23*s,-1.85,7.42,.31,1.7,.35,iron)
        b(7.85*s,-3.6,4.51,.49,8,.46,iron)
        for y in (-6.92,-4.73,12.48,18.9):
            for z in (5.1,7.55):
                m.tube([(s*7.98,y,z),(s*8.31,y,z)],.18,steel,7)
        for y in (13.25,17.9):
            b(8.09*s,y,6.16,.25,.45,4.26,navy)
        stack(m,8.48*s)
        m.tube([(8.48*s,1,7.28),(8.48*s,1,8.24)],1.04,rust if s<0 else iron)
        if s<0:
            m.tube([(-8.48,2.23,9.87),(-8.48,2.69,10.56)],1.02,iron)
            for j in range(9):
                b(-8.26,12.46+j*.71,6.49,.6,.42,3.83,steel if j%3 else iron)
        # Rust runs from rail fasteners and chipped paint at the sill.
        for y in rng.uniform(-19,19,25):
            if -7.8<y<3.6: continue
            b(s*7.97,y,8.06,.25,rng.uniform(.25,1.25),rng.uniform(.26,.66),rng.choice([rust,iron,navy]))
    # Crumpled overlaps with broken lower edges and folded steel exposed.
    for s in (-1,1):
        for start,end in [(-19.9,-8.1),(3.3,12.3),(12.35,19.8)]:
            lip=[]
            for y in np.linspace(start,end,round(end-start)*3):
                z=8.65 if start<12.3 else 8.39
                dip=.16+.38*math.sin(y*1.52+s)+rng.uniform(-.29,.28)
                if start<12.3: dip=max(-.1,dip)
                lip.append([(s*x,y,h) for x,h in [(6.5,z-.22),(6.5,z),(8.1,z+.08),(8.28,z-.25-dip)]])
            shell(m,lip,blue if start<0 else bright)
            for i in range(len(lip)-1):
                if i%11 in (0,1,2,3,8):
                    m.tube([lip[i][-1],lip[i+1][-1]],.21,iron if i%11<3 else rust,6)
        for y in (-6.9,-4.26,-1.2,12.64,18.32):
            m.tube([(s*8.36,y,7.62),(s*8.37,y+.12,6.49),(s*8.38,y+.1,5.39)],
                   [.33,.17,.03],rust,7)
            m.tube([(s*8.31,y,7.61),(s*8.53,y,7.61)],.19,steel,7)
    # Exposed metal spreads inward from torn fenders and the loading edge.
    chips=np.random.default_rng(280)
    def flake(x,y,z,rx,ry,col,vertical=False):
        angles=np.arange(22)*math.pi/11
        r=chips.uniform(.5,1.22,len(angles))
        u,v=rx*r*np.cos(angles),ry*r*np.sin(angles)
        edge=[(x+a,y,z+b) if vertical else (x+a,y+b,z) for a,b in zip(u,v)]
        m.add([(x,y,z)]+edge,[(0,i+1,(i+1)%len(edge)+1) for i in range(len(edge))],col)
    scuff=(.198,.143,.105)
    for s in (-1,1):
        for y,long in [(-18.3,1.59),(-12.21,1.2),(-9,.68),(4.45,.91),(9,1.69),(14,1.2),(18.77,.69)]:
            z=8.75 if y<12 else 8.49
            if (s<0 and y in (-12.21,4.45)) or (s>0 and y in (-18.3,14,18.77)):
                continue
            yy=y+chips.uniform(-.76,.76)
            if y==9 and s>0: long=2.48
            flake(s*7.48,yy,z,.71,long,scuff)
            flake(s*7.31,yy+.17,z+.02,.42,long*.68,iron if y<0 else steel)
        for y in (-16,-11.5,6.1,11.5,16.7):
            z=8.77 if y<12 else 8.51
            b(s*7.37,y,z,1.61,.39,.06,black)
            m.tube([(s*7.28,y,z),(s*7.28,y,z+.21)],.22,iron,7)
        for x,y,z in [(5.91,-15.71,8.49),(4.1,-18.96,8.48),(5.67,-.25,12.79)]:
            if x==4.1 and s<0: continue
            flake(s*x,y+.58*s,z,.64,1.41,scuff)
        for y in (6.85,12.65,14.39):
            flake(s*5.32,y,6.21,.62,1.41,(.017,.019,.025))
    for x,z in [(-4,7.79),(3.73,6.11),(-1.8,5.41),(5.2,4.96)]:
        flake(x,20.24,z,1.51,.55,scuff,True)
    for x in (-6.9,6.9):
        b(x,20.1,6.31,1.27,.28,1.14,(.28,.021,.006))
        b(x,20.25,4.4,1.3,.6,.61,iron)
    b(0,20.15,4,13.8,.56,.62,iron)
    b(0,20.13,7.32,2.22,.28,.53,black)
    # Salvaged plates sit proud of the fenders and bed rails.
    for s in (-1,1):
        b(s*6.97,9,8.42,1.91,6,.29,bright)
        b(s*6.22,8.2,7.07,.45,6.8,2.1,blue)
        for y in (3.95,6.1,11.7,16.8,19.2,-8.4,-15.3,-19.45):
            x=s*7.31
            z=8.32 if y<0 else 8.61 if 6<=y<=12 else 8.35
            b(x,y,z,1.25,.17,.11,navy)
            m.tube([(x,y,z),(x,y,z+.11)],.26,rust,7)
            m.tube([(x,y,z+.09),(x,y,z+.2)],.15,iron,6)
        for i in range(17):
            y=rng.choice([-18,-12,14,4])+rng.uniform(-1.9,1.9)
            b(s*rng.uniform(6.65,7.9),y,8.36,.41,rng.uniform(.3,1.24),.11,rng.choice([rust,navy,iron]))
        b(6.1*s,-13.8,8.26,.12,11.7,.11,navy)
        b(5.55*s,-11.4,8.26,1.14,.88,.15,navy)
        for y in (-9,-18.83):
            m.tube([(s*5.4,y,8.23),(s*5.4,y,8.45)],.19,iron,7)
    for x in (-5.74,1.25,5.74):
        for y in (-4.91,1.84):
            m.tube([(x,y,12.63),(x,y,12.8)],.2,iron,7)
    # Tailgate hinges and a folded, bolted reinforcement on the rear lip.
    b(0,19.5,8.33,15.83,.64,.24,bright)
    b(0,20.06,5.88,10.4,.14,1.79,navy)
    b(0,20.15,5.86,9.83,.13,1.38,blue)
    for x in (-6,-3.2,3.2,6):
        b(x,19.5,8.49,.56,.67,.13,rust)
        b(x,20.23,4.57,1.27,.39,.51,iron)
    for x in (-4.7,4.7):
        m.tube([(x,3.62,8.21),(x,2.41,12.35)],.24,blue)
        m.tube([(x,-8.39,8.29),(x,-8.23,8.46)],.35,iron)
    m.tube([(-6.33,2.49,12.29),(6.33,2.49,12.29)],.24,bright)
    m.tube([(-6.33,-5.38,12.29),(6.33,-5.38,12.29)],.23,blue)
    # Glazing with battered pillars and a welded half-screen.
    shell(body,[rect(7.21,-8.26,3.6,8.23),rect(6.22,-5.32,2.38,12.31)],(.014,.017,.022))
    b(0,-1.48,12.42,12.79,8.23,.43,blue)
    top(paint,-6.24,6.24,-5.46,2.5,12.65,345,267,343,451,1.03)
    for s in (-1,1):
        for y,t in ((-8.26,-5.32),(3.6,2.38)):
            m.tube([(7.21*s,y,8.23),(6.22*s,t,12.31)],.43,blue,8)
        m.tube([(7.24*s,-8.23,8.32),(7.24*s,3.51,8.32)],.21,iron)
    for i in (-1,1):
        for j in range(-4,11):
            lo,hi=sorted([(-6.4-j)/(i*3.9),-j/(i*3.9)])
            if max(0,lo)<min(1,hi):
                m.tube([(j+i*3.9*t,-8.45+2.94*t,8.36+4*t) for t in (max(0,lo),min(1,hi))],.067,steel,5)
    m.tube([(0,-8.44,8.22),(0,-5.42,12.4)],.21,iron)
    # Split grille, uneven steel comb and Roots blower.
    b(0,-19.53,6.06,15.75,1.12,4.12,blue)
    for s in (-1,1):
        b(s*3.79,-20.17,6.76,7.07,.35,1.99,black)
        b(s*3.79,-20.36,6.7,6.87,.15,.22,iron)
    b(0,-20.28,5,15.78,.69,.71,iron)
    for x in np.linspace(-7.5,7.5,14):
        b(x,rng.uniform(-20.81,-20.56),4.49,.54,.72,rng.uniform(1.73,3.07),rng.choice([steel,iron]))
    b(0,-13.91,8.44,5.62,6.39,.42,black)
    for i in range(7):
        b(0,-11.4-i*.75,9.12,4.86,.66,1.54,iron if i%2 else steel)
    b(0,-12.86,9.93,3.76,3.83,.73,steel)
    b(0,-16.12,9.53,4.85,2.49,2.17,steel)
    b(0,-17.38,9.46,4.1,.2,1.41,black)
    b(0,-17.52,9.46,.31,.23,1.46,iron)
    for x in (-1.66,1.66):
        b(x,-12.89,10.36,.19,3.53,.17,iron)
    for y in (-15.18,-17.07):
        b(0,y,10.62,4.55,.24,.17,iron)
    for y in (-11,-12,-13,-14):
        b(0,y,10.33,2.25,.28,.13,iron)
    # Rolled tarp, two leather straps and pressed fuel can.
    m.tube([(x,17,7.64) for x in (-6.4,-6,-5,-3,-2,-.4,.2,1.2)],
           [1.17,1.58,1.68,1.58,1.76,1.54,1.68,1.4],(.199,.127,.066),14)
    for x in (-5,-.6):
        m.tube([(x,17,7.64),(x+.48,17,7.64)],1.76,(.069,.032,.014),14)
        b(x+.24,17,9.4,.66,.57,.19,iron)
    b(4.06,17.25,7.84,3.68,2.44,3.78,(.097,.092,.038))
    b(4.1,17.22,9.97,2.15,.52,.46,iron)
    for s in (-1,1):
        m.tube([(2.65,15.94,7.9+s*1.31),(5.47,15.94,7.9-s*1.31)],.15,iron)
    m.tube([(-6.9,15,7.47),(1.2,15.33,7.54),(6.98,15.26,8.04)],.18,(.19,.121,.057))
    W=Matrix.Scale(PX,4)
    lift=Matrix.Translation((0,0,PX*f/CE)) @ W
    for mesh in (body,paint,m): wheel_wells(mesh,f)
    body.out('plates',lift,.66,.16,False,.011)
    paint.out('enamel',lift,.67,.12,False)
    m.out('fittings',lift,.57,.26,False)
    for name in ('plates','enamel'):
        bpy.data.materials[name].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.145
    wheels.out('rubber',W,.86,.03,False)

def bearing(d,f,W,j):
    dx,dy=point(d,1024,f)
    origin=ground(84*j+34,72*f+38)
    # Fit the vertical pintle to the rounded game socket, keeping the foot
    # in the clear space between the front wall and the tie-down rope.
    options=[]
    for h in np.arange(8.6,12.31,.1):
        p=ground(dx,dy,(h+f/CE)*PX)+origin
        x,y,z=W.inverted() @ p / PX
        options.append((x*x+(y-11)**2+.12*(h-9)**2,x,y,z))
    _,x,y,z=min(options)
    v=W @ (V((x,y,z))*PX)-origin
    err=math.hypot(v.x/PX-dx,(-v.y*SE-v.z*CE)/PX-dy)
    print('socket',d,f,round(x,2),round(y,2),round(err,5))
    assert err<.01 and y+1.42<15
    # The rotating receiver clears the cargo vertically even at full rear traverse.
    assert z-f/CE+5.57-1.39>10.21
    m=Mesh()
    for start,end,r,c in [(6,6.62,1.42,iron),(6.5,z+2.6,.44,(.079,.072,.067)),(z+1.7,z+2.35,.61,iron)]:
        m.tube([(x,y,start+f/CE),(x,y,end+(f/CE if end<7 else 0))],r,c,12)
    m.out('pintle',W @ Matrix.Scale(PX,4),.61,.3,False)

def gun():
    m=Mesh()
    dark=(.076,.073,.07)
    h=5.57
    box(m,0,.24,h,1.44,4.96,1.49,dark)
    box(m,0,.13,h+.82,1.18,3.43,.26,iron)
    box(m,1.18,.47,h-.35,1.18,2.12,1.52,(.104,.093,.065))
    box(m,0,3.03,h,.88,.89,.79,black)
    box(m,0,3.52,h,2.02,.39,.51,iron)
    m.tube([(0,0,2),(0,0,h-.5)],.46,iron)
    m.tube([(0,0,h-1.39),(0,0,h-.56)],.79,dark)
    m.tube([(0,-2,h),(0,-5,h)],.56,dark)
    for y in (-2.62,-4.64):
        m.tube([(0,y,h),(0,y-.28,h)],.61,iron)
    m.tube([(0,-4.9,h),(0,-8.15,h)],.36,(.16,.155,.15))
    a=np.arange(16)*math.pi/8
    shell(m,[np.stack([r*np.cos(a),np.full_like(a,y),h+r*np.sin(a)],1)
             for y,r in [(-7.96,.45),(-8.93,.45),(-8.93,.29),(-8.21,.29)]],
          np.repeat([dark,iron,black,black],16,axis=0))
    m.out('gun',Matrix.Scale(PX,4),.55,.31,False)

def guns(ds):
    from vehicles import place
    sc=reset()
    place(gun,[(math.pi-d*math.pi/8,ground(j*44+22,32)) for j,d in enumerate(ds)])
    camera(sc,len(ds)*44,48,4)
    render(sc,'pickup_gun_preview.png' if STEP=='preview' else 'pickup_gun.png',16,True)

def draw():
    global sheet
    im=bpy.data.images.load(str(D/'sheet.png'))
    sheet=np.array(im.pixels[:]).reshape(im.size[1],im.size[0],4)[::-1,:,:3].copy()
    sc=reset()
    ds=[0,4,8,6,12] if GRAY else [0,4,10,12] if STEP=='preview' else range(16)
    rows=2 if STEP=='render' else 1
    for f in range(rows):
        before=set(sc.objects)
        model(f) if GRAY else truck(f)
        obs=set(sc.objects)-before
        for j,d in enumerate(ds):
            a=math.pi-d*math.pi/8
            a-=.10*math.sin(2*a)**3
            at=ground(84*j+34,72*f+38+1+.85*math.sin(2*a)**2)
            W=Matrix.Translation(at) @ Matrix.Rotation(a,4,'Z') @ Matrix.Diagonal((1,.88+.12*math.sin(a)**4-.065*math.sin(2*a)**2,1,1))
            W=W @ Matrix.Translation((0,PX*.8*math.sin(2*a)**2,0))
            if not GRAY: bearing(d,f,W,j)
            for ob in obs:
                q=ob.copy()
                sc.collection.objects.link(q)
                q.matrix_world=W @ ob.matrix_world
        for ob in obs: sc.collection.objects.unlink(ob)
    if not GRAY:
        mesh_object('ground',[(-20,-60,0),(165,-60,0),(165,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(ds)*84,rows*72,4)
    name='pickup_'+STEP+'.png'
    render(sc,name,4 if GRAY else 10 if STEP=='preview' else 18,True)
    if not GRAY: guns(ds)
    if STEP!='render':
        img=load(str(O/name),vivid=1,contrast=1)
        cells=[]
        for j,d in enumerate(ds):
            a=img[48:240,336*j+24:336*j+248]
            bg=np.full((*a.shape[:2],3),[215,183,133],float)
            if GRAY:
                o,q=original(d)
                x,y=(28,26)-o
                dst=bg[4*y:4*(y+len(q)),4*x:4*(x+q.shape[1])]
                dst[:]=np.where(q[...,None]>0,PAL[q],dst[::4,::4]).repeat(4,0).repeat(4,1)
            t=.52 if GRAY else 1
            cells.append(bg*(1-t*a[...,3:4]/255)+a[...,2::-1]*t)
        jpg(STEP,np.hstack(cells))

def wheel_wells(m,frame):
    for y in (-13,7.7):
        cut_arch(m,frame,y)


def cut_arch(m,frame,y):
    # Clip only the faces entering a tyre's swept cylinder. Interpolate the
    # sheet colours at the cut so the worn edges of the arches stay in place.
    vertices=np.hstack([np.vstack(m.v),np.vstack(m.c)])
    angles=np.arange(32)*math.tau/32
    faces=[]
    extras=[]
    for face in m.f:
        p=vertices[list(face)]
        if abs(p[:,0]).max()<5.1 or p[:,2].min()+frame/CE>8.32:
            faces.append(face)
            continue
        center=np.array([0,y,4.13-frame/CE])
        if p[:,1].min()>y+4.2 or p[:,1].max()<y-4.2:
            faces.append(face)
            continue
        outside=[p]
        for side in (-1,1):
            if (side*p[:,0]).max()<5.1: continue
            polygons,outside=outside,[]
            for q in polygons:
                normals=[(-side,0,0)]+[(0,math.cos(a),math.sin(a)) for a in angles]
                for i,normal in enumerate(normals):
                    d=(q[:,:3]-center)@normal-(-5.1 if i==0 else 4.17)
                    if d.max()<=0: continue
                    if d.min()>=0:
                        outside.append(q)
                        break
                    inner,outer=[],[]
                    for a,b in zip(range(-1,len(q)-1),range(len(q))):
                        if (d[a]>0)!=(d[b]>0):
                            point=q[a]+(q[b]-q[a])*d[a]/(d[a]-d[b])
                            inner.append(point)
                            outer.append(point)
                        (outer if d[b]>0 else inner).append(q[b])
                    outside.append(np.array(outer))
                    q=np.array(inner)
        extras.extend(outside)
    m.f=faces
    for q in extras:
        m.add(q[:,:3],[tuple(range(len(q)))],q[:,3:])


if STEP=='finish':
    STEP='render'
    draw()
    STEP='finish'
elif STEP in ['outline','preview','render']:
    draw()

def add_guns(p,ds):
    pixels=load(str(O/'pickup_gun.png'),vivid=1,contrast=1,blue=1.35)
    for j,d in enumerate(ds):
        key=frame(d,704)[0]
        shared=p.found.pop(key,None)
        p.add('pickup_gun',47,704+4*d,d,0,pixels,j,0,(44,48),(22,32))
        p.found[gun_key(key)]=p.found.pop(key)
        if shared: p.found[key]=shared

def pack():
    p=Pack()
    a=load(str(O/'pickup_render.png'),vivid=1.04,contrast=1.0,blue=1.35)
    for t,f in ((1024,0),(1024,1),(896,0)):
        for d in range(16):
            p.add('pickup',54,t+4*d,d,f,a,d,f,CELL,ANCH)
    for _,_,w,h,offset,_ in p.found.values():
        faded_blue(p.blob,offset,w*h)
    old=index(OLD if OLD.exists() else NEW)
    for d in range(16):
        key,_,i,_=frame(d,704)
        (x,y,w,h),raw=old[key]
        p.mine.add(L.u(i+8))
        p.found[key]=(x,y,w,h,len(p.blob),('turret',d,0))
        p.blob.extend(raw)
    assert p.found.keys()=={k for k in old if k[1:3]!=(32,1)}
    add_guns(p,range(16))
    p.save('pickup',also=[(54,768)])

if STEP in ('pack','finish'): pack()
