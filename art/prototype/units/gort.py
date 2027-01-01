"""GORT, a robot from the tech bunkers. Run preview/body/pack in Blender and check in Python with numpy.
The poses are in art/design/gort/walk.json, see trace_walk.py."""
import json, math, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
from robot import *
from trace_walk import Gort, frames

NAME, MOBD, STEP = 'gort', 0x1C, sys.argv[-1]
IDLE, FIRE, WALK, BEAM = 2620, 2684, 2748, 2364
CELL, ANCHOR = (100,124), (44,72)
SE, CE = math.sin(math.radians(50)), math.cos(math.radians(50))
WALKED = json.load(open(K.R+f'art/design/{NAME}/walk.json'))
BODY, POSES, BOW = WALKED['body'], WALKED['poses'], WALKED['attack']
HX,HZ,THIGH,SHIN,FOOT,SX,SZ,ARM,FORE,TOP,LOW = BODY
POSES = [*POSES[:]]
STAND = [0]*6+[0,.06]*2+[0,0,0]

ROOT=Path(K.R)
DES=ROOT/'art/design/gort'
OUT=ROOT/'art/prototype/out'
OLD=OUT/'queue/gort-v2.hds'
NEW=ROOT/'bin/HD/gort.hds'
PRE=(8,6,4,14)
def turn(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])

def block():
    p=Part()
    def box(x,y,z,w,d,h):
        p.box((x-w,y-d,z),(x+w,y+d,h),bare,1)
    box(0,0,38,8.8,6.7,71)
    box(0,0,70,9.3,7.5,75)
    box(0,0,74,4.3,4.3,85)
    for s in (-1,1):
        x=s*SX
        box(x,0,62,7.34,7.3,74)
        box(x,0,43,4.78,4.85,68)
        box(x,-1,31,3.42,4.18,44)
        x=s*HX
        box(x,0,19,3.6,3.5,41)
        box(x,0,4,4.7,4.4,20)
        box(x,-3.3,0,4.6,8,6)
    finish(p,'block',.8,.05)

def draw(step):
    grey=step=='block'
    dirs=(0,4,8,6,12) if grey else PRE if step=='preview' else range(16)
    poses=[STAND] if grey or step=='preview' else [STAND,BOW,*POSES]
    builds=[(block if grey else lambda q=q: robot(q),i,heading(d),(0,LOW),0 if grey else -sole(q))
            for i,q in enumerate(poses) for d in dirs]
    sheet('gort_'+step,builds[:int(os.getenv('GORT_ROWS','13'))*len(dirs)],CELL,ANCHOR,len(dirs),4,8 if grey else (16 if step=='body' else 12),shadow=not grey,tall=True)
    if step!='body':
        a=sheets('gort_'+step,vivid=1.1,contrast=1.15)
        np.save(OUT/f'gort_{step}.npy',a)

if STEP=='block': draw(STEP)

def save(name,a,size=None):
    path=OUT/f'gort_{name}.png'
    K.png(str(path),a.shape[1],a.shape[0],np.uint8(a).tobytes())
    dest=DES/(name+'.jpg') if name in ('walk','check','outline','wasteland') else OUT/f'gort_{name}.jpg'
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',*(['-Z',str(size)] if size else []),str(path),'--out',str(dest)],check=True,capture_output=True)

def read(path,args):
    dst=OUT/'gort_view.bmp'
    subprocess.run(['sips',*args,'-s','format','bmp',str(path),'--out',str(dst)],check=True,capture_output=True)
    data=dst.read_bytes()
    w,h=struct.unpack_from('<ii',data,18)
    n=struct.unpack_from('<H',data,28)[0]//8
    a=np.frombuffer(data,np.uint8,offset=struct.unpack_from('<I',data,10)[0]).reshape(abs(h),-1)
    return a[::1 if h<0 else -1,:w*n].reshape(abs(h),w,n)[...,2::-1]

def archive(path):
    data=path.read_bytes()
    rows=[struct.unpack_from('<4I4iI',data,20+36*i) for i in range(struct.unpack_from('<I',data,12)[0])]
    return data,{r[:4]:r[4:] for r in rows}

def record(l,m,t,d,f):
    frame=l.u(l.u(l.tab('MOBD')[m]+t+4*d)+4+4*f)
    im=l.u(frame+12)
    w,h,v=K.raw_hash(l,im)
    return im,struct.unpack_from('<ii',l.d,frame),(v,w,h,l.u(im+4)&1)

SAND=(205,173,126)
def tile(src,d,t=IDLE,f=0,w=56,h=80,bg=SAND):
    from trace_walk import level
    l,pal=level()
    a=np.full((h*4,w*4,3),bg,np.uint8)
    def paste(px,x,y):
        i,j=max(0,-y),max(0,-x)
        px=px[i:h*4-y,j:w*4-x]
        dst=a[y+i:y+i+len(px),x+j:x+j+px.shape[1]]
        dst[:]=np.minimum(255,px[...,2::-1]+dst*(1-px[...,3:4]/255))
    x,y=(42,64) if w==96 else (24,59) if w==68 else (w/2,h-18)
    x,y=int(4*x),int(4*y)
    if isinstance(src,np.ndarray):
        paste(src,x-176,y-288)
    else:
        tank=src is not None and src is tankpack
        for table in ((1048,920) if tank else (t,)):
            im,(ox,oy),key=record(l,36 if tank else MOBD,table,d,f)
            if src is None:
                u,v,b,*_=l.sprite(im)
                k=np.frombuffer(b,np.uint8).reshape(v,u)
                if STEP=='outline': k=np.where(k==17,0,k)
                px=np.dstack([pal[k][...,::-1],(k>0)*255]).repeat(4,0).repeat(4,1)
                dx=dy=0
            else:
                data,index=src
                dx,dy,u,v,o=index[key]
                px=np.frombuffer(data,np.uint8,u*v*4,o).reshape(v,u,4)
            if tank: dy-=52
            if table==920:
                frame=l.u(l.u(l.tab('MOBD')[36]+1048+4*d)+4)
                ax,ay=struct.unpack_from('<ii',l.d,l.u(frame+24)+4)
                dx+=round(ax/64);dy+=round(ay/64)
            paste(px,x-4*ox+dx,y-4*oy+dy)
    return a

tankpack=None
def outline():
    pics=[]
    for d,px in zip((0,4,8,6,12),np.split(np.load(OUT/'gort_block.npy'),5,1)):
        a=tile(None,d,w=68,h=84,bg=(184,160,128))
        b=tile(px,d,w=68,h=84,bg=(184,160,128))
        pics.append(a*.5+b*.5)
    layers=[np.hstack(pics)]
    if NEW.exists():
        src=archive(NEW)
        layers.append(np.hstack([.5*tile(None,d,w=68,h=84)+.5*tile(src,d,w=68,h=84) for d in (0,4,8,6,12)]))
    save('outline',np.vstack(layers))

if STEP=='outline': outline()

def compare(name,src):
    global tankpack
    tankpack=archive(ROOT/'bin/HD/plasma_tank.hds')
    a=read(DES/'gameview.png',['-Z','960'])
    b=np.vstack([np.hstack([tile(px,d) for d,px in row]) for row in
                 (list(zip(PRE,src))[:2],list(zip(PRE,src))[2:])])
    c=np.vstack([tile(tankpack,d,h=80) for d in (6,0)])
    save(name,np.hstack([a[:640],b,c]))
    if name.startswith('round'):
        detail=read(DES/'gameview.png',['-Z','1440'])[:960,:570]
        models=b.repeat(3,0).repeat(3,1).reshape(960,2,672,2,3).mean((1,3))
        small=np.hstack([np.hstack([tile(px,d) for d,px in zip(PRE,src)]),tile(tankpack,6)]).reshape(160,2,560,2,3).mean((1,3))
        save(name+'detail',np.hstack([np.vstack([detail[:798],np.pad(small,((1,1),(5,5),(0,0)))]),models]))
    for px in src:
        if isinstance(px,np.ndarray):
            rgb=px[...,2::-1].astype(float)
            body=px[...,3]>242
            mask=body&(px[...,4]>128)
            print('blue',rgb[mask].mean(0).round(),round(mask.sum()/body.sum(),2),'mean',rgb[body].mean().round(),'bright',(rgb[body].mean(1)>180).mean().round(3))

if STEP.startswith('round'):
    compare(STEP,np.split(np.load(OUT/'gort_preview.npy'),4,1))

# Part-local wear. The wide scrapes have individually placed centres and
# ragged margins. The finer chips follow the folds of the sheet metal.
cobalt=np.array((.007,.055,.25))
slate=np.array((.039,.038,.041))
nickel=np.array((.159,.147,.136))
ivory=np.array((.254,.24,.221))
soil=np.array((.091,.058,.035))
bronze=np.array((.213,.084,.031))

def skin(c,seed,scars=(),mud=None,edges=()):
    def colour(p):
        macro=noise(p,3.1,seed)
        grit=noise(p,.71,seed+13)
        q=c*(.105+.94*macro+.81*grit)[:,None]
        if scars or edges:
            k=np.zeros(len(p))
            for x,y,z,r in scars:
                k=np.maximum(k,r-np.linalg.norm(p-(x,y,z),axis=1)+1.85*(grit-.48)+macro-.5)
            for axis,pos in edges:
                k=np.maximum(k,(macro+grit*.7-1.02)*1.9-abs(p[:,axis]-pos))
            wear=np.clip(k*5,0,1)[:,None]
            q=q*(1-wear)+wear*(nickel*(.48+.7*grit[:,None])+soil*np.clip(.8-k[:,None],0,.7))
        if mud:
            i,d,t=mud
            m=np.clip((p[:,i]*d-t+3*macro+1.9*grit-2)/3,0,.9)[:,None]
            q=q*(1-m)+m*soil*(.5+grit[:,None])
        return q
    return colour

def shell(p,rings,c,cut=.37):
    v=[]
    for z,w,d,*shift in rings:
        x,y=shift or (0,0)
        k=1-cut
        v.extend((x+w*u,y+d*t,z) for u,t in ((-1,-k),(-k,-1),(k,-1),(1,-k),(1,k),(k,1),(-k,1),(-1,k)))
    # A return of exposed metal and an adjacent recessed line on the rolled edges.
    for idx,face in enumerate(faces(len(rings),8)):
        if len(face)==8 and callable(c):
            pts=np.array(v)[list(face)]
            centre=pts.mean(0)
            for a,b in zip(pts,np.roll(pts,-1,axis=0)):
                p.flat([a,b,centre,centre],[(0,1,2,3)],c,.42)
            continue
        if len(face)!=4 or not callable(c):
            p.add(v,[face],c)
            continue
        a,b,d,e=np.array(v)[list(face)]
        w,h=np.linalg.norm(b-a),np.linalg.norm(e-a)
        def knots(t):
            return np.unique(np.clip(np.r_[np.linspace(0,t,2+int(t/.49)),.24,.49,.74,t-.24,t-.49,t-.74],0,t))
        u,t=knots(w)[None,:],knots(h)[:,None]
        x,y=u[...,None]/w,t[...,None]/h
        xyz=((a*(1-x)+b*x)*(1-y)+(e*(1-x)+d*x)*y).reshape(-1,3)
        vertical=np.minimum(u,w-u)
        horizontal=np.minimum(t if idx<8 else h+1.,h-t if idx>=8*(len(rings)-2) else h+1.)
        dist=np.broadcast_to(np.minimum(vertical,horizontal),(len(t),u.size)).reshape(-1,1)
        base=c(xyz)
        wear=np.clip(1.46-dist*3.2,0,1)*np.clip(2.1*noise(xyz,1.26,51)[:,None]-.64,.015,.94)
        shade=1-.37*np.maximum(0,1-abs(dist-.53)*4)
        col=base*shade*(1-wear)+nickel*wear
        p.grid(xyz,(len(t),u.size),col)

def plate(p,centre,half,c,b=.38):
    p.box(np.subtract(centre,half),np.add(centre,half),c,b)

def axle(p,z,w,r):
    p.rod((-w,0,z),(w,0,z),r,bare,16)
    for s in (-1,1):
        p.rod((s*(w-.72),0,z),(s*(w+.18),0,z),[(0,r*1.05),(.73,r*1.05),(1,r*.88)],nickel,14)
        p.bolt((s*(w+.2),0,z),(s,0,0),r*.69,slate)
        p.bolt((s*(w+.5),0,z),(s,0,0),r*.33,iron)

from functools import lru_cache
@lru_cache(None)
def body():
    p=Part()
    shell(p,[(-4,5,4),(-1,7,5),(5,6.45,5.1),(21,8.7,6.1),(27,9,6),(30,7,5)],slate*.61)
    axle(p,0,8.6,3.25)
    for s in (-1,1):
        # Recessed heat exchanger and its two cheek guards.
        plate(p,(0,s*6,15.8),(3,.54,12.5),black)
        for k in range(10):
            z=5.25+2.29*k
            plate(p,(0,s*6.83,z),(2.54,.56,.83),skin(bronze*(.82+.28*(k%3)/2),130+k),.28)
            plate(p,(0,s*7.38,z+.36),(2.45,.14,.18),(.30,.147,.069),.09)
        for a in (-1,1):
            q=Part()
            # Two interlocking cuirass plates over the recessed ribs.
            for z,t,u,v in [(3,16,6.6,8.25),(16.55,27.9,8.25,9.94)]:
                def rib(h,r,d):
                    return (h,(r-2.91)/2,d,(r+2.91)/2,5.73)
                shell(q,[rib(z,u,1.14),rib(z+.6,u+.22,1.62),
                         rib(t-.9,v,1.93),rib(t,v-.24,1.38)],
                      skin(slate*(.92+.13*a+.025*z),31+a+int(z),[(3.3,7,6,1.5)],edges=[(0,3),(2,t)]),.23)
                q.rod((u-.63,7.43,z+.55),(v-.84,7.73,t-.78),.21,bare,6)
                for h in (z+1.65,t-1.78): q.bolt((4.38,7.55,h),(0,1,0),.48,nickel)
            plate(q,(2.93,6.72,15.7),(.31,.67,11.9),iron)
            p.put(q if a*s==1 else q.mirrored(),turn=np.diag([s,s,1]))
        shell(p,[(-4,2,1,0,s*4.6),(1,4.3,1.4,0,s*5.35),(2,3.7,1,0,s*5.25)],skin(slate*1.6,110+s))
        plate(p,(0,s*6.44,1.9),(3.81,.42,.47),bare)
        plate(p,(s*6.43,0,3.5),(.98,4.36,1.28),bare)
        shell(p,[(15,1,4,7.7*s,0),(25,1.32,4.62,s*8.61,0),(27,1,4,s*8.5,0)],skin(slate*1.22,91+s))
        if s<0:
            plate(p,(-7.2,0,10),(1,4,3.65),slate)
        else:
            for y in (-2.5,0,2.5):
                hose(p,[(8,y,16),(9.45,y-1,13),(9.24,y,10),(7,y+.5,4)],.81,bronze*.53 if y==0 else iron)
        p.rod((s*7,0,27),(s*15,0,27),3.05,bare,12)
        hose(p,[(s*8,-4,29),(s*10,-5,28),(s*12,-4,26)],.72,iron)
        cap=Part()
        # Slanted eaves. Outer ridge descends over the upper arm.
        def mantle(rows,c):
            part=Part()
            shell(part,rows,c,.31)
            v=np.concatenate(part.v)
            v[:,2]-=.38*v[:,0]+.42*np.maximum(0,v[:,0]-4)
            part.v=[v]
            cap.put(part)
        mantle([(-7.15,7.54,6.7),(-6.62,7.74,6.96),(-1.1,6.85,5.96)],
               skin(cobalt*.41,50+s,edges=[(2,-6.2)]))
        mantle([(-4.19,7.74,7.23),(-2.3,7.61,6.9)],black)
        mantle([(-2.92,7.92,7.45),(-2.51,8.03,7.61),
                (2.76,7.11,6.29),(5.08,4.83,4.05)],
               skin(cobalt*(.79+s*.17),62+s,[(7,-5,-2,2.62),(6,5,2,2.31),(-2,-4,4,1.72),(4,3,5,1.22)],edges=[(2,-2.9),(2,4.8)]))
        for y in (-1,1):
            for x in (-3.8,0,3.8):
                cap.bolt((x,y*7.38,-1.59-.38*x),(0,y,.2),.48,iron)
            cap.rod((-5.45,y*7.52,-.62),(5.45,y*7.52,-4.76),.18,nickel,6)
        # Scuffed ridge along each outer corner.
        for y in (-1,1):
            cap.rod((7.94,y*5.12,-6.54),(4.73,y*2.69,3.03),.16,bare,7)
        if s<0:
            patch=Part()
            plate(patch,(.4,0,5.06),(3.41,2.86,.38),skin(iron,301,edges=[(0,3.7)]))
            for x in (-2.3,3):
                for y in (-2,2): patch.bolt((x,y,5.48),r=.46,c=steel)
            patch.v=[v@np.array([[1,0,-.38],[0,1,0],[0,0,1]]) for v in patch.v]
            cap.put(patch)
        cap.v=[v*(.915,.968,1) for v in cap.v]
        p.put(cap if s>0 else cap.mirrored(),(s*SX,0,27.1))
    # Separate cast segments around a sloped steel seat.
    ring=Part()
    ring.lathe([(-2,8.8),(-1,9.6),(1.6,8.7),(2,6)],slate,16,flat=(1,.86))
    for i in range(12):
        a=i*math.pi/6
        v=[(r*math.cos(t),.87*r*math.sin(t),z) for r,z in
           ((10.6,-1.25),(10.7,-.7),(9.6,3.1),(9.2,3.6),(5.65,3.6),(5.35,2.4),(5.35,-1.25))
           for t in (a-.246,a+.246)]
        ring.flat(v,[(2*k,2*k+1,2*k+3,2*k+2) for k in range(6)],skin(ivory*(.89+.1*(i%3)),130+i,edges=[(2,-1),(2,2.8)]),.37)
        ring.bolt((10.05*math.cos(a),8.76*math.sin(a),1.62),(math.cos(a),math.sin(a),.35),.49,iron)
    p.put(ring,(0,0,30.65),turn(.25))
    return p

def hose(p,path,r,c):
    for a,b in zip(path,path[1:]):
        p.rod(a,b,[(0,r),(.72,r),(.74,r*1.14),(.91,r*1.14),(1,r)],c,10)
    for a in path[1:-1]: p.ball(a,r,c,10)

@lru_cache(None)
def hood():
    p=Part(); glass=Part()
    z=TOP-SZ-10
    p.lathe([(-2,4.3),(z+1,4.48),(z+2,4.35)],slate*.47,16,2.5)
    p.lathe([(z+1.67,4.58),(z+2.12,4.97),(z+2.66,4.93),(z+4.3,4.25),
             (z+5.6,3.12),(z+6.35,1.95),(z+6.5,.6)],skin(ivory,82,edges=[(2,z+2.2)]),24)
    for i in range(12):
        a=i*math.pi/6
        x,y=math.cos(a),math.sin(a)
        p.bolt((4.71*x,4.71*y,z+2.96),(x,y,.32),.38,iron)
        if i%2:
            hose(p,[(4.86*x,4.86*y,z+2.6),(4.2*x,4.2*y,z+4.3),(3.05*x,3.05*y,z+5.63),(1.8*x,1.8*y,z+6.32)],.105,bare)
    for s in (-1,1):
        x=s*1.55
        p.rod((x,-3,z),(x,-6.34,z),[(0,1.6),(.68,1.64),(.8,1.72),(1,1.51)],bare,16)
        p.rod((x,-6.32,z),(x,-6.42,z),1.39,black)
        def lens(v):
            r=np.hypot(v[:,0]-x,v[:,2]-z)
            return np.array((.004,.50,.79))*(1 if s<0 else .54)*np.clip(1.45-r*.81,.18,1.3)[:,None]
        glass.rod((x,-6.41,z),(x,-6.61,z),[(0,1.21),(.4,1.14),(.85,.83),(1,.46)],lens,20)
        if s>0:
            for u,v in ((-.8,.8),(.38,1),(.5,-1)):
                p.rod((x-.2,-6.64,z+.12),(x+u,-6.56,z+v),.097,slate,6)
    return p,glass

@lru_cache(None)
def segment(kind,s):
    p=Part()
    if kind in ('arm','thigh'):
        leg=kind=='thigh'
        l=THIGH if leg else ARM
        w=3.53 if leg else 2.57
        shell(p,[(.1,w-.4,3),(3,w,3.4),(l-5,w-.3,3.1),(l-3.3,w-1.4,2.4)],skin(slate,180+s))
        plate(p,(0,3,l*.45),(w-1.32,.9,l*.245),skin(slate*1.4,24+s,edges=[(1,3.8)]),.51)
        plate(p,(0,3.75,l*.45),(1.46,.32,l*.19),slate*.78)
        for z in (l*.31,l*.58): p.bolt((0,4.07,z),(0,1,0),.42,iron)
        if leg:
            for a in (-1,1):
                shell(p,[(2,2.54,.88,0,a*3.31),(4,2.89,1,0,a*3.46),
                         (l-4,2.17,.92,0,a*3.24)],skin(slate*.94,45+a+s),.26)
        axle(p,l,3.61,3.11 if leg else 2.48)
        p.rod((0,0,l-5),(0,0,l),1.86,bare)
        for y in (-2.24,2.24):
            p.rod((s*3.25,y,3),(s*2.94,y*1.18,l),[(0,.97),(.48,.97),(.52,1.16),(.6,1.16),(.61,.81),(1,.81)],steel,12)
    elif kind=='fist':
        e=FORE*.5
        # The inside face clears the belt. Extra width goes to the outside.
        shell(p,[(1.32,3.06,3.34,.65*s,0),(3,4.03,3.88,.65*s,0),
                 (e,4.12,4.04,.65*s,0)],slate*.58)
        for i,(z,h,w,d) in enumerate(((3.36,7.04,5.04,4.95),(7.43,11.37,4.66,4.56))):
            shell(p,[(z,w-.28,d-.27,.72*s,0),(z+.55,w,d,.72*s,0),
                     (h,w-.18,d-.24,.72*s,0)],
                  skin(slate*(1.47-.42*i),314+s+i,[(5*s,2,3,1.53)]),.29)
            for y in (-1,1):
                for x in (-2.04,3.49):
                    p.bolt((s*x,y*(d-.14),z+1.3),(0,y,0),.46,nickel)
        plate(p,(5.63*s,0,5.1),(.33,2.42,1.56),slate*.69)
        p.lathe([(e-.5,2.56),(e+1.48,2.56)],iron,12)
        shell(p,[(e+1,2.89,3.78),(e+2,3.56,4.19),(e+5.8,3.24,4.01)],skin(cobalt*1.13,82+s,edges=[(2,e+5.6)]))
        for i,y in enumerate((-2.85,0,2.85)):
            plate(p,(s*1.48,y,e+7.45),(1.58,1.13,2.24),skin(cobalt*(1.01+.13*i),107+i,edges=[(2,e+8.93)]),.48)
            plate(p,(-s*.56,y,e+9.53),(1.84,1.04,1.41),cobalt*.68,.55)
            plate(p,(-s*2.61,y,e+8.4),(.96,1.02,1.38),cobalt,.39)
            p.bolt((s*3.04,y,e+7.3),(s,0,0),.51,bare)
        plate(p,(0,0,e+5.91),(3.02,3.91,.37),black)
        for y in (-1.42,1.42):
            plate(p,(s*3.35,y,e+4.02),(.18,.19,1.63),slate,.1)
        for y in (-2.85,0,2.85):
            plate(p,(s*1.51,y,e+9.41),(1.37,.96,.26),iron,.18)
        plate(p,(-s*2.18,4.06,e+4.65),(1.28,1.14,2.12),cobalt,.6)
        plate(p,(-s*2.42,3.79,e+7),(1,.91,1.23),cobalt*.71,.4)
    elif kind=='shin':
        l=SHIN
        p.lathe([(0,2.11),(6,2.6),(l,2.55)],iron,12)
        axle(p,l,4,2.62)
        axle(p,0,4.13,2.67)
        shell(p,[(3.48,3.74,3.34),(4.29,3.78,3.52),(l-3.13,4.83,4.55)],
              skin(cobalt*.82,91+s,[(s*4,2,5,1.67)],(2,1,13),[(2,4)]))
        for a in (-1,1):
            shell(p,[(3.92,2.43,.87,0,a*3.45),(10.7,2.86,1,0,a*3.84),
                     (11.43,3.12,1.43,0,a*4.24),(16.6,3.4,1.37,0,a*4.49)],
                 skin(cobalt*(.94+a*.17),70+s+a,[(2*s,5*a,15,1.47)],(2,1,13)),.22)
            for x in (-1.79,1.79): p.bolt((x,4.55*a,6),(0,a,0),.48,bare)
        shell(p,[(4.5,.62,2.13,s*3.74,0),(15.66,.68,2.99,s*4.59,0)],
              skin(cobalt*.76,42+s,[],(2,1,12)),.28)
        for a in (-1,1):
            plate(p,(0,5.59*a,11.76),(2.67,.21,.29),black,.13)
            plate(p,(0,5.63*a,12.19),(2.59,.21,.15),bare,.1)
        for z in (6,14): p.bolt((s*(4.05+.078*z),0,z),(s,0,0),.62,iron)
    else:
        plate(p,(0,-3.07,3.1),(4.6,.78,8.13),skin(soil*.34,14),.48)
        plate(p,(0,-.3,-1.28),(4.51,2.61,3.74),skin(cobalt*.48,207+s,[],(1,-1,-.5)),.78)
        plate(p,(0,-.84,5.52),(4.11,1.86,4.8),slate,.67)
        for a in (-1,1):
            x=2.34*a
            plate(p,(x,-1.78,10.94),(1.88,.61,.19),skin(soil,234+s+a),.14)
            shell(p,[(2.7,2.04,2.5,x,.07),(8.92,2.08,2.6,x,.12),
                     (10.98,1.93,2.09,x,-.43)],
                 skin(cobalt*(.94+.17*a),322+a+s,[(x+.7,1.3,10.5,2.29 if a*s>0 else 1.31)],(1,-1,.25),[(2,10)]),.23)
    return p

def sole(q):
    # Displace along the viewing ray using sheet's height parameter.
    # This puts the planted sole on the catcher without changing its image.
    return min((np.concatenate(segment('foot',s).v)@limb(*np.array(j[2:4])).T+j[2])[:,2].min()
               for s,j in zip((1,-1),Gort.pose(BODY,q)[1]))

def robot(q):
    p=Part(); lights=Part()
    lean,up,dy=q[10:]
    base=np.array((0,dy,HZ+up))
    p.put(body(),base,turn(lean))
    neck=base+turn(lean)@np.array((0,-.3,SZ-HZ+2.2))
    for dest,part in zip((p,lights),hood()): dest.put(part,neck,turn(.45*lean))
    for s,j in zip((1,-1),Gort.pose(BODY,q)[1]):
        for kind,i in zip(('thigh','shin','foot','arm','fist'),(0,1,2,4,5)):
            a,b=np.array(j[i:i+2])
            p.put(segment(kind,s),a,limb(a,b))
        # Sleeve on the upper arm and plunger on the wrist side of the hinge.
        shoulder,elbow,wrist=np.array(j[4:7])
        u,v=limb(shoulder,elbow),limb(elbow,wrist)
        for sign in (-1,1):
            for x in (-1.92,1.92):
                start=shoulder+u@(x,sign*3.19,6)
                end=elbow+v@(x+.46*s,sign*3.75,3.7)
                axis=end-start
                joint=start+.48*axis
                p.rod(start,joint,[(0,1.13),(.72,1.13),(.76,1.33),(.97,1.33),(1,1.08)],bare,12)
                p.rod(joint,end,.78,nickel,12)
                p.rod(end-.19*axis,end,1.08,iron,12)
                p.bolt(end,v[:,1]*sign,.72,steel)
    finish(p,'cast',.86,.08).data.set_sharp_from_angle(angle=math.radians(24))
    nt=finish(lights,'glass',.8,0).data.materials[0].node_tree
    glow=nt.nodes.new('ShaderNodeEmission')
    nt.links.new(next(n for n in nt.nodes if n.type=='ATTRIBUTE').outputs['Color'],glow.inputs['Color'])
    nt.links.new(glow.outputs[0],next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])

if STEP in ('preview','body'): draw(STEP)

def enamel(a):
    b,g,r,alpha=a[...,:4].astype(np.int16).transpose(2,0,1)
    a[...,4][(g-r>.59*(b-r))|(b-r<21)]=0
    a[alpha<16]=0

def pack():
    from hdpack import Pack, load
    p=Pack()
    data,idx=archive(OLD if OLD.exists() else NEW)
    for i in range(13):
        row=load(str(OUT/f'gort_body_{i}.png'),vivid=1.1,contrast=1.15)
        enamel(row)
        for d in range(16):
            t=IDLE if i==0 else FIRE if i==1 else WALK
            f=max(0,i-2)
            if f<frames(MOBD,t,d):
                p.add(str(t),MOBD,t+4*d,d,f,row,d,0,CELL,ANCHOR)
    for d in range(16):
        for f in range(12):
            im,_,key=record(p.L,MOBD,BEAM,d,f)
            x,y,w,h,o=idx[key]
            p.mine.add(p.L.u(im+8))
            p.found[key]=(x,y,w,h,len(p.blob),('beam',d,f))
            p.blob.extend(data[o:o+w*h*5])
    size=20+36*len(p.found)+len(p.blob)
    print('size',size)
    assert size<90000000 and len(p.found)==399
    p.save(NAME)

if STEP=='pack' or STEP=='body' and os.getenv('GORT_ROWS','13')=='13': pack()

def proof():
    global tankpack
    old,new=archive(OLD),archive(NEW)
    assert old[1].keys()==new[1].keys()
    assert not missing(NAME,MOBD,(IDLE,FIRE,WALK,BEAM))
    from trace_walk import level
    l,_=level()
    for t in (IDLE,FIRE,WALK,BEAM):
        counts=[frames(MOBD,t,d) for d in range(16)]
        print(t,counts)
        for d,n in enumerate(counts):
            for f in range(n):
                key=record(l,MOBD,t,d,f)[-1]
                x,y,w,h,o=new[1][key]
                if t==BEAM:
                    xx,yy,ww,hh,oo=old[1][key]
                    assert (xx,yy,ww,hh)==(x,y,w,h)
                    assert old[0][oo:oo+5*w*h]==new[0][o:o+5*w*h]
                else:
                    a=np.frombuffer(new[0],np.uint8,5*w*h,o)
                    b,g,r,alpha=a[:4*w*h].reshape(-1,4).T.astype(float)
                    assert not a[4*w*h:][(g-r>.60*(b-r))&(g-r>40)&(b>90)].any()
    compare('finished',[new]*4)
    # Keep uncropped originals and pack sprites registered to the same point.
    for i in range(4):
        rows=[]
        for f in range(11):
            row=[]
            for d in range(4*i,4*i+4):
                if d==0 and f==10:
                    row.append(np.full((304,264,3),SAND,np.uint8))
                    continue
                a=tile(new,d,WALK,f,w=96,h=100)
                row.append(a[2:306,36:300])
            rows.append(np.hstack(row))
        save('stride'+str(i),np.vstack(rows))
    # Old and revised armour in the same map locations.
    terrain=[]
    for m,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),
                  ('surv_20',1900,1500),('mlti_18',2700,2900)]:
        bg=read(ROOT/f'art/design/maps/{m}/map.jpg',['-c','168','272','--cropOffset',str(y),str(x)])
        terrain.append(np.vstack([np.hstack([tile(src,d,w=68,h=84,bg=b.repeat(2,0).repeat(2,1))
                         for d,b in zip((8,6),np.split(bg,2,1))]) for src in (old,new)]))
    save('terrain',np.hstack(terrain).reshape(336,2,1360,2,3).mean((1,3)))
    def grid(rows):
        return np.vstack([np.hstack(r) for r in rows])
    def pair(t,d,f):
        return np.hstack([tile(src,d,t,f,w=96,h=100) for src in (None,new)])
    cases=[pair(t,d,0) for t in (IDLE,FIRE) for d in range(16)]
    cases.extend(pair(WALK,d,f) for d in (4,8) for f in range(11))
    save('check',grid([cases[i:i+6] for i in range(0,54,6)]),1600)
    save('walk',grid([[tile(src,d,WALK,f,w=96,h=100) for f in range(11)]
                       for d in (4,8) for src in (None,new)]))
    for i in range(4):
        save('steps'+str(i),grid([[tile(new,d,WALK,f,w=96,h=100) if d or f<10 else np.full((400,384,3),SAND,np.uint8) for d in range(4*i,4*i+4)]
            for f in range(11)]))
    save('fire',grid([[tile(new,d,FIRE,w=96,h=100) for d in range(i,i+4)] for i in range(0,16,4)]))
    save('standing',grid([[tile(src,d) for d in range(i,i+8)] for i in (0,8) for src in (None,old,new)]))
    # Map tiles are 2x. Downsample the 4x composites to their in-game size.
    rows=[]
    for m,x,y in [('mute_12',700,1560),('surv_25',1800,1100)]:
        bg=read(ROOT/f'art/design/maps/{m}/map.jpg',['-c','504','1088','--cropOffset',str(y),str(x)])
        for i,src in enumerate((None,old,new)):
            row=np.hstack([tile(src,2*j,w=68,h=84,bg=b.repeat(2,0).repeat(2,1)) for j,b in enumerate(np.split(bg[i*168:(i+1)*168],8,1))])
            rows.append(row.reshape(168,2,1088,2,3).mean((1,3)))
    drawing=read(DES/'gameview.png',['-Z','1920'])
    # Four full figures, twice the size of a raw sprite / four times in game.
    models=grid([[tile(new,d,w=68,h=84) for d in ds] for ds in ((8,6),(4,14))]).repeat(2,0).repeat(2,1)
    top=np.full((1344,3264,3),SAND,np.uint8)
    top[32:32+len(drawing),:1920]=drawing
    top[:,2060:2060+models.shape[1]]=models
    save('wasteland',np.vstack([top,np.hstack([np.vstack(rows[:3]),np.vstack(rows[3:]),grid([[tile(src,d,w=68,h=84) for d in range(0,16,2)] for src in (old,new,tankpack)]).reshape(504,2,1088,2,3).mean((1,3))])]))
if STEP=='check': proof()
