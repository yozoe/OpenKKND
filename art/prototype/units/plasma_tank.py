"""Plasma Tank, a robot from the tech bunkers. Run preview/hull/gun/pack in Blender and check in Python with numpy."""
import math, os, struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'plasma_tank'
DESIGN = Path(K.R)/'art/design'/NAME
PACK = Path(K.R)/'bin/HD'/f'{NAME}.hds'
STEP = sys.argv[-1]
MOBD = 0x24
IDLE, MOVE, GUN, BALL, STAR = 1048, 1176, 920, 792, 768     # STAR is one animation, not a table of directions
CELL, ANCHOR = (92,84), (46,40)
AFT, RING = 5.9, 17.6       # bearing of the turret: behind the middle of the hull, above the ground

if STEP != 'check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

# Game pixels: X across, Y along with the front negative, Z up.
blue=np.array((.011,.078,.31))
deep=np.array((.007,.037,.14))
bare=np.array((.088,.082,.076))
rusty=np.array((.17,.066,.026))
dust=np.array((.2,.142,.09))
black=(.013,.013,.014)
iron=(.10,.093,.087)
steel=(.235,.222,.207)
pipe=(.245,.233,.217)

def noise(p,size,seed):
    """Smooth noise from 0 to 1 at the points p."""
    q=np.asarray(p)/size
    i=np.floor(q).astype(np.int64)
    f=q-i
    f=f*f*(3-2*f)
    total=0
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                a=(i+(dx,dy,dz)).astype(np.uint64)
                h=(a[:,0]*np.uint64(73856093)^a[:,1]*np.uint64(19349663)^a[:,2]*np.uint64(83492791)^np.uint64(seed*2654435761%2**32))&np.uint64(0xffffffff)
                h=(h*np.uint64(1597334677)^(h>>np.uint64(15)))&np.uint64(0xffffffff)
                h=(h*np.uint64(3812015801)&np.uint64(0xffffffff))/2**32
                total=total+h*np.abs(1-dx-f[:,0])*np.abs(1-dy-f[:,1])*np.abs(1-dz-f[:,2])
    return total

def paint(p,seed,edge=0,low=-99):
    """Blue paint with a few large chips, more of them where edge is near 1, and dust below low."""
    c=blue*(.82+.36*noise(p,5,seed))[:,None]
    n=.62*noise(p,3.1,seed+1)+.38*noise(p,1.1,seed+2)+.13*np.asarray(edge)
    m=np.clip((n-.665)*26,0,1)[:,None]
    r=np.clip((n-.725)*30,0,1)[:,None]
    c=c*(1-m)+bare*1.25*m
    c=c*(1-r)+rusty*r
    d=np.clip((low-p[:,2]+2.4*(noise(p,2.2,seed+3)-.5))/2.6,0,.8)[:,None]
    return c*(1-d)+dust*d

def metal(p,seed,c=pipe):
    c=np.array(c)*(.8+.4*noise(p,2.4,seed))[:,None]
    r=np.clip((noise(p,1.7,seed+5)-.76)*9,0,.75)[:,None]
    return c*(1-r)+rusty*r

def finish(m,name,rough=.55,bevel=0,shine=.15):
    m.out(name,Matrix.Scale(PX,4),rough,shine,True,bevel*PX)

def bolt(m,x,y,z,r=.34,c=steel):
    m.tube([(x,y,z-.2),(x,y,z+.22)],[r,r*.8],c,8)

def plate(m,x,y,w,h,z,top,c,cut=1,slope=0):
    v=[]
    for a,b,t in [(w/2,h/2,z),(w/2-slope,h/2-slope,top)]:
        k=min(cut,a*.8,b*.8)
        v.extend((x+i,y+j,t) for i,j in [(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)])
    v=np.array(v)
    m.add(v,grid_faces(2,8),c(v) if callable(c) else c)

def rounded(centre,half,power,n=(150,120)):
    """A box with round edges: superellipsoid with its faces."""
    u=np.linspace(-math.pi/2,math.pi/2,n[0])
    w=np.arange(n[1])*2*math.pi/n[1]
    s=lambda q: np.sign(q)*np.abs(q)**(2/power)
    a,b=np.meshgrid(u,w,indexing='ij')
    unit=np.stack([s(np.cos(a))*s(np.cos(b)),s(np.sin(a)),s(np.cos(a))*s(np.sin(b))],-1).reshape(-1,3)
    return unit*half+centre,unit,grid_faces(n[0],n[1])

POD=(13.4,8.2,6.7)      # across, height of the middle, radius

def pod(m,extra,s):
    """A long blue float with round ends, a strap, seams and a plate; below it a strip of track."""
    x0,z0,r=POD
    straight=16.2
    e=np.linspace(0,math.pi/2,34)
    along=np.concatenate([-straight-r*np.cos(e),np.linspace(-straight,straight,150)[1:-1],straight+r*np.sin(e)])
    size=np.concatenate([r*np.sin(e),np.full(148,r),r*np.cos(e)]).clip(.02)
    a=np.arange(170)*2*math.pi/170
    ring=np.stack([np.sign(np.cos(a))*np.abs(np.cos(a))**.86,np.sign(np.sin(a))*np.abs(np.sin(a))**.9],-1)
    v=np.empty((len(along),170,3))
    v[...,0]=x0*s+size[:,None]*ring[:,0]
    v[...,1]=along[:,None]
    v[...,2]=z0+size[:,None]*ring[:,1]
    p=v.reshape(-1,3)
    y=p[:,1]
    seams=np.minimum.reduce([np.abs(y+8.6),np.abs(y-14.8),np.abs(y+17.2)])
    c=paint(p,11+s,np.exp(-(seams/.9)**2)*.8,z0-2.6)
    line=np.clip(1-seams/.28,0,1)[:,None]*.75
    c=c*(1-line)+deep*.5*line
    m.add(p,grid_faces(len(along),170),c)
    # strap round the rear third
    a=np.arange(60)*2*math.pi/60
    for y0,y1,k,c in ((6.6,8.8,.28,None),(6.4,6.62,.1,black),(8.78,9,.1,black)):
        v=np.array([(x0*s+(r+q)*np.sign(np.cos(t))*abs(np.cos(t))**.86,y_,z0+(r+q)*np.sign(np.sin(t))*abs(np.sin(t))**.9) for y_,q in ((y0,-.3),(y0,k),(y1,k),(y1,-.3)) for t in a])
        extra.add(v,grid_faces(4,60),paint(v,31+s,.5,z0-2.6)*.72 if c is None else c)
    for t in (60,95,128): bolt(extra,x0*s+(r+.1)*math.cos(math.radians(t)),7.7,z0+(r+.12)*math.sin(math.radians(t)),.4)
    # service plate on top of the front, slightly raised
    plate(extra,x0*s,-12.9,5.6,5.6,z0+5.6,z0+r+.34,lambda v:np.tile(blue*.82,(len(v),1)),.7,.15)
    for i in (-1,1):
        for j in (-1,1): bolt(extra,x0*s+i*2,-12.9+j*2,z0+r+.34,.33)
    # track and wheels
    plate(extra,x0*s,0,8.4,39,.3,5.4,black,3)
    for j in range(24):
        y=-19+38*(j+.5)/24
        extra.box((x0*s-4.7,y-.52,0),(x0*s+4.7,y+.52,1.05),np.array(iron)*(.8 if j%2 else 1.15))
        if j%3==1:
            for q in (-1,1): extra.box((x0*s+q*4.75-.12,y-.4,.2),(x0*s+q*4.75+.12,y+.4,.8),dust)
    for y in np.linspace(-15.6,15.6,7):
        extra.tube([(x0*s-4.75,y,2.7),(x0*s+4.75,y,2.7)],2.05,(.12,.113,.106),18)
        extra.tube([(x0*s-5,y,2.7),(x0*s+5,y,2.7)],.8,steel,10)

def hull():
    m,extra=Mesh(),Mesh()
    for s in (-1,1): pod(m,extra,s)
    # Between the floats: a lower hull with sloping front and rear.
    outline=[(-15.8,4,8.4),(-13.6,4,11.2),(-9.2,3.4,12.7),(12.4,3.4,12.9),(15.2,4,11),(16.4,4,7.4)]
    ys=np.concatenate([np.linspace(a[0],b[0],int(6*(b[0]-a[0])),endpoint=False) for a,b in zip(outline,outline[1:])]+[[16.4]])
    top=np.interp(ys,[q[0] for q in outline],[q[2] for q in outline])
    xs=np.linspace(-9,9,100)
    v=np.array([(x,y,t) for y,t in zip(ys,top) for x in xs])
    folds=np.min([np.abs(v[:,1]-q) for q in (-13.6,-9.2,12.4,15.2)]+[np.abs(np.abs(v[:,0])-7.4)],0)
    c=paint(v,41,np.exp(-(folds/.7)**2)*.7,0)*.92
    line=np.clip(1-np.minimum(np.abs(v[:,1]+9.2),np.abs(v[:,1]-12.4))/.26,0,1)[:,None]*.75
    c=c*(1-line)+deep*.5*line
    n=len(xs)
    m.add(v,[(i*n+j,i*n+j+1,i*n+n+j+1,i*n+n+j) for i in range(len(ys)-1) for j in range(n-1)],c)
    for y,z,k in ((-15.8,8.4,-1),(16.4,7.4,1)):
        w=np.array([(x,y-k*(1-q)*1.8,2.6+q*(z-2.6)) for q in np.linspace(0,1,20) for x in xs])
        m.add(w,[(i*n+j,i*n+j+1,i*n+n+j+1,i*n+n+j) for i in range(19) for j in range(n-1)],paint(w,51,.2,5.4)*.8)
    for x in (-5.4,5.4):
        bolt(extra,x,-11.3,12,.36); bolt(extra,x,13.8,12.05,.36); bolt(extra,x,-6.6,12.75,.32)
    extra.tube([(0,AFT,12.3),(0,AFT,13.3)],[7.3,7.1],black,40)
    extra.tube([(0,AFT,13),(0,AFT,13.55)],[6.6,6.4],iron,40)
    extra.add([(6.4*math.cos(a),AFT+6.4*math.sin(a),13.55) for a in np.arange(40)*math.pi/20],[tuple(range(40))],iron)
    finish(m,'paint',.5)
    finish(extra,'fittings',.62,.08)

def gun():
    """Origin on the axis, at half the height of the turret."""
    body,parts=Mesh(),Mesh()
    p,unit,f=rounded(np.array((0,4.8,-.1)),np.array((7.5,8.3,5.4)),3.6)
    p[:,0]*=1-.1*np.clip(unit[:,2],0,1)-.13*np.clip(-unit[:,1],0,1)
    edge=np.clip((np.sort(np.abs(unit),1)[:,1]-.72)*4,0,1)
    seams=np.minimum(np.abs(p[:,1]-.6),np.abs(p[:,2]+2.5))
    c=paint(p,71,np.maximum(edge*.7,np.exp(-(seams/.6)**2)*.6),-4.6)
    line=np.clip(1-seams/.24,0,1)[:,None]*.75
    c=c*(1-line)+deep*.5*line
    body.add(p,f,c)
    def curve(points,n=26):
        """Smooth curve through the points."""
        q=np.array(points,float); q=np.concatenate([2*q[:1]-q[1:2],q,2*q[-1:]-q[-2:-1]]); o=[]
        for i in range(1,len(q)-2):
            for t in np.linspace(0,1,n,endpoint=i==len(q)-3):
                a,b,d,e=q[i-1:i+3]; o.append(.5*(2*b+(d-a)*t+(2*a-5*b+4*d-e)*t*t+(3*b-a-3*d+e)*t**3))
        return o
    def tube(points,r,seed,c=pipe):
        t=Mesh(); t.tube(points,r,c,18)
        v=np.concatenate(t.v); parts.add(v,t.f,metal(v,seed,c))
    for i,x in enumerate((-4.4,0,4.4)):       # three hoops over the rear
        tube(curve([(x,5.2,4),(x,6.6,6.8),(x,10.2,7.2),(x,13.8,4.2),(x,14.8,-.2),(x,12.6,-3)]),1.22,81+i)
        plate(parts,x,5,3.4,2.4,4.6,5.7,iron,.5)
        parts.box((x-1.9,12.2,-3.4),(x+1.9,15.1,-1.6),iron)
        bolt(parts,x,4.2,5.7,.3)
    for s in (-1,1):                          # one bent pipe on each side
        tube(curve([(s*5.8,1.6,.4),(s*8.7,.7,.4),(s*9.75,-2.4,.3),(s*8.2,-5.6,.1),(s*3.6,-7.3,0)]),1.12,91+s)
        parts.tube([(s*6,1.5,.4),(s*7.7,1.15,.4)],1.75,iron,16)
        parts.tube([(s*5.4,-6.8,0),(s*3.4,-7.35,0)],1.7,iron,16)
    # fork: two prongs, open in the middle, joined before and behind
    q=lambda v:metal(v,101,steel)
    for s in (-1,1): plate(parts,s*2.75,-8.6,2.2,11.6,-2.3,2.3,q,.4,.2)
    plate(parts,0,-4.4,5,3.6,-2.2,2.2,q,.3,.1)
    plate(parts,0,-13.3,7,4.4,-2.5,2.5,q,1.1,.3)
    parts.box((-1.7,-11.2,-2.1),(1.7,-6.1,-1.6),black)
    for s in (-1,1):
        for y in (-4.4,-13.2): bolt(parts,s*2.6,y,2.35,.42,iron)
    # smooth barrel with a deep bore
    tube([(0,-15,0),(0,-20,0),(0,-26,0),(0,-32.6,0)],2.15,111)
    tube([(0,-15.2,0),(0,-16.8,0)],2.75,113,iron)
    tube([(0,-31,0),(0,-32.9,0)],2.27,115)
    parts.tube([(0,-32.5,0),(0,-32.96,0)],1.5,black,18)
    parts.add([(1.55*math.cos(a),-32.97,1.55*math.sin(a)) for a in np.arange(18)*math.pi/9],[tuple(range(18))],black)
    parts.add([(2.27*math.cos(a),-32.9,2.27*math.sin(a)) for a in np.arange(18)*math.pi/9],[tuple(range(18))],steel)
    finish(body,'turret',.5)
    finish(parts,'pipes',.42,.06,.35)

def path(name):
    return os.path.join(OUT,NAME+'_'+name+'.png')

def attachments():
    """Where the game puts the turret on the hull of each direction, in original pixels."""
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    base=l.tab('MOBD')[MOBD]
    return [np.array(struct.unpack_from('<ii',l.d,l.u(l.u(l.u(base+IDLE+4*d)+4)+24)+4))/256 for d in range(16)]

def standing(d):
    """Foot of the hull on the screen, from the origin: the bearing lies exactly under the turret."""
    a=d*math.pi/8
    x,y=attachments()[d]
    return x+AFT*math.sin(a),y-AFT*math.cos(a)*SE+RING*CE

def draw(step):
    sc=reset()
    test=step=='preview'
    dirs=[0,1,2,4,6,7,8,12] if test else range(16)
    (cw,ch),(ax,ay)=CELL,ANCHOR
    cols=4 if test else 16
    w,h=cols*cw,(len(dirs)+cols-1)//cols*ch
    at=attachments()
    feet,axes=[],[]
    for i,d in enumerate(dirs):
        x,y=i%cols*cw+ax,i//cols*ch+ay
        dx,dy=standing(d)
        feet.append((math.pi-d*math.pi/8,ground(x+dx,y+dy)))
        axes.append((math.pi-d*math.pi/8,ground(x+at[d][0],y+at[d][1]+RING*CE)+Vector((0,0,RING*PX)) if test else ground(x,y)))
    if step!='gun': place(hull,feet)
    if step!='hull': place(gun,axes)
    if step!='gun':
        mesh_object('g',[(-20,-60,0),(w*PX+20,-60,0),(w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(path(step)),8 if test else 32,transparent=True)

def energy(shape,size,anchor):
    """White core, cyan rim and a faint glow as B, G, R (premultiplied), A, mask. shape: distance to the edge in original pixels, positive inside."""
    y,x=np.mgrid[:size[1]*16,:size[0]*16]/16+1/32
    d=shape(x-anchor[0],y-anchor[1])
    core,body=np.clip((d-.75)*2.2,0,1),np.clip(d*3+.5,0,1)
    glow=np.exp(-np.clip(-d,0,None)/.75)*.42*(d>-3)
    alpha=np.maximum(body,glow)
    rgb=np.array((1.,.80,.06))*(1-core[...,None])+np.array((1.,1.,.96))*core[...,None]
    q=np.concatenate([rgb*alpha[...,None],alpha[...,None],alpha[...,None]*0],-1)
    q=q.reshape(size[1]*4,4,size[0]*4,4,5).mean((1,3))
    q[q[...,3]<.03]=0
    return np.round(q*255).astype(np.uint8)

def bolt_shape(d):
    a=d*math.pi/8
    def f(x,y):
        t,s=x*math.sin(a)-y*math.cos(a),np.abs(x*math.cos(a)+y*math.sin(a))
        half=np.interp(t,[-1,0,3,8,13,17.5,19.6,21.4,22.4],[0,.7,1.1,1.6,2.75,3.1,2.7,1.3,0])
        return np.where((t<-1)|(t>22.4),-np.hypot(s,np.maximum(-1-t,t-22.4)),half-s)
    return f

def star_shape(f):
    long,wide,round_={0:(2.4,2.4,2.2),1:(9.6,8.6,2.3),2:(5,5,1.5),3:(2.4,2.4,2.2)}[f]
    def g(x,y):
        ray=lambda u,v,l: np.where(np.abs(u)<l,round_*.95*(1-np.abs(u)/l)**1.3-np.abs(v),-9)
        return np.maximum.reduce([round_-np.hypot(x,y),ray(x,y,wide),ray(y,x,long)])
    return g

def pack():
    p=Pack()
    for name,tables in (('hull',(IDLE,MOVE)),('gun',(GUN,))):
        sheet=load(path(name),vivid=1.1,contrast=1.15)
        for t in tables:
            for d in range(16): p.add(name,MOBD,t+d*4,d,0,sheet,d,0,CELL,ANCHOR)
    for d in range(16): p.add('ball',MOBD,BALL+d*4,d,0,energy(bolt_shape(d),(60,60),(30,30)),0,0,(60,60),(30,30))
    # the star: a list of frames without a table, given to Pack as if there were one
    real,base=p.L.u,p.L.tab('MOBD')[MOBD]
    def one(o): return base+STAR if o==base+STAR else real(o)
    n=0
    while base+STAR+4+4*n in p.L.ptr and n<4: n+=1
    p.L.u=one
    for f in range(n):
        frame=real(base+STAR+4+4*f); ox,oy=struct.unpack_from('<ii',p.L.d,frame); w,h,data,_,_=p.L.sprite(real(frame+12))
        ys,xs=np.nonzero(np.frombuffer(data,np.uint8).reshape(h,w)); kind=1 if len(xs) and np.ptp(ys)>12 else 0 if np.ptp(ys)<7 else 2
        cx,cy=(xs.min()+xs.max()+1)/2-ox,(ys.min()+ys.max()+1)/2-oy
        p.add('star%d'%f,MOBD,STAR,0,f,energy(star_shape(kind),(60,60),(10+cx,10+cy)),0,0,(60,60),(10,10))      # drawn beside the origin
    p.L.u=real
    p.save(NAME)

if STEP in ('preview','hull','gun'): draw(STEP)
if STEP=='pack': pack()

def check():
    """check.jpg: original and HD side by side, put together from the finished pack as the game does it."""
    import subprocess
    data=PACK.read_bytes()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=l.tab('MOBD')[MOBD]
    seen=set()
    W,H=284,248
    def layer(tile,frame,x,y,hd):
        ox,oy=struct.unpack_from('<ii',l.d,frame)
        x,y=x-4*ox,y-4*oy
        image=l.u(frame+12)
        if hd:
            w,h,v=K.raw_hash(l,image)
            key=(v,w,h,l.u(image+4)&1); seen.add(key)
            dx,dy,w,h,o=index[key]
            x,y=x+dx,y+dy
            a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            rgb,alpha=a[...,2::-1],a[...,3:]
        else:
            w,h,buf,_,_=l.sprite(image)
            a=np.frombuffer(buf,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            rgb,alpha=pal[a]*(a[...,None]>0),(a[...,None]!=0)*255
        h,w=rgb.shape[:2]
        a,b,c,e=max(-y,0),max(-x,0),min(h,H-y),min(w,W-x)
        rgb,alpha=rgb[a:c,b:e],alpha[a:c,b:e]
        dst=tile[y+a:y+c,x+b:x+e]
        dst[:]=np.minimum(255,rgb+dst*(1-alpha/255))
    first=lambda t,d: l.u(l.u(base+t+4*d)+4)
    cases=[(d,d) for d in range(16)]+[(4,8),(8,4),(2,14),(10,0),(6,11)]
    tiles=[]
    def add(draw,ground):
        for hd in (0,1):
            t=np.empty((H,W,3),np.uint8); t[:]=ground; draw(t,hd); tiles.append(t)
    for i,(d,g) in enumerate(cases):
        def tank(t,hd):
            f=first(IDLE,d); layer(t,f,136,122,hd)
            x,y=(q//64 for q in struct.unpack_from('<ii',l.d,l.u(f+24)+4))
            layer(t,first(GUN,g),136+x,122+y,hd)
        add(tank,(207,175,125) if i%2 else (128,126,72))
    for q in range(0,16,4):
        def balls(t,hd):
            for k in range(4): layer(t,first(BALL,q+k),(66,198)[k%2],(56,150)[k//2],hd)
        add(balls,(150,128,96))
    stars=[l.u(base+STAR+4+4*f) for f in range(3)]
    def star(t,hd):
        for k,f in enumerate(stars): layer(t,f,80*k-60,-10,hd)
    add(star,(150,128,96))
    while len(tiles)%6: tiles.append(np.full((H,W,3),90,np.uint8))
    pic=np.concatenate([np.concatenate(tiles[i:i+6],1) for i in range(0,len(tiles),6)])
    for d in range(16): seen.add(next(k for k in [tuple([K.raw_hash(l,l.u(first(MOVE,d)+12))[2],*K.raw_hash(l,l.u(first(MOVE,d)+12))[:2],l.u(l.u(first(MOVE,d)+12)+4)&1])]))
    print('sprites',count,'shown',len(seen),'missing',len(set(index)-seen),'not in the pack',len(seen-set(index)))
    out=Path(K.R)/'art/prototype/out'/f'{NAME}_check.png'
    K.png(str(out),pic.shape[1],pic.shape[0],pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','92',str(out),'--out',str(DESIGN/'check.jpg')],check=True,capture_output=True)

if STEP=='check': check()
