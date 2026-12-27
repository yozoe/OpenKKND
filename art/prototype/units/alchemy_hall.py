"""Evolved alchemy hall. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'alchemy_hall'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[0]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# UnitStat offsets 416 (construction slots 0..2), 480 (placement),
# 352 (idle), 288 (damage). DockPoint uses 224, same origin.
# All except construction use slot 8. Values index the model states:
# 0..2 building, 3 complete, 4 damaged, 5 ghost, 6..9 smoke and bubbles.
TABLES={384:[3],320:[4],512:[5],416:[0],420:[1],424:[2],256:[6,7,8,9]}
entries=[(t,f,k) for t,ks in TABLES.items() for f,k in enumerate(ks)]
if STEP=='reference':
    a=np.full((2*780,5*600,3),167,np.uint8)
    digits=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717']
    for i,(t,f,k) in enumerate(entries):
        ox,oy,p,im=frame(t,f)
        print(t,f,ox,oy,p.shape)
        x=i%5*600+12
        y=i//5*780+42
        p=p.repeat(6,0).repeat(6,1)
        b=a[y:y+len(p),x:x+p.shape[1]]
        b[p>0]=PAL[p[p>0]]
        for j,c in enumerate(str(t)+' / '+str(f)):
            for r,v in enumerate(digits[int(c)] if c.isdigit() else '11244' if c=='/' else ''):
                for h in range(3):
                    if int(v)&(4>>h):
                        a[y-36+r*5:y-31+r*5,x+j*22+h*5:x+j*22+h*5+5]=24
    K.png(DESIGN+'original.png',3000,1560,a.tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import pi,sin,cos,sqrt
import random
W,H,X,Y=128,160,56,98
prefix=OUT+'/'+NAME+'_'
fx=[]
def project(p):
    return p.x/PX-X,-(p.y*SE+p.z*CE)/PX-Y

def build(k):
    # Coordinates are footprint projections and vertical rise in screen pixels.
    def P(x,y,z):
        return ground(X+x,Y+y,z=0)+Vector((0,0,z*PX/CE))
    def mark(kind,p):
        x,y=project(P(*p))
        fx.append((kind,round(x),round(y),k))
    rng=random.Random(34)
    def mat(n,c,m=0,v=.48,s=11):
        return material(n,c,.63,m,v,s,.24)
    stones=[mat('basalt'+str(i),(v,v*.92,v*.91)) for i,v in enumerate([.085,.103,.12,.15,.134])]
    def stone():return rng.choice(stones)
    dark=mat('soot',(.021,.016,.015))
    grey=mat('mortar',(.066,.061,.06))
    dust=mat('dust',(.146,.094,.058))
    wood=mat('trunks',(.117,.045,.015),0,.74)
    rope=mat('lashings',(.35,.21,.092))
    bone=mat('horn',(.42,.323,.202))
    iron=mat('forged',(.101,.093,.083),.48)
    copper=mat('copper',(.32,.114,.051),.58,.53)
    rim=mat('rim',(.55,.256,.111),.53,.27)
    blue=mat('hide',(.005,.055,.24),.09,.46)
    rib=mat('cobalt',(.013,.17,.67),.22,.39)
    lime=mat('potion',(.009,.32,.001),.05,.26)
    bs=lime.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(.004,.22,.001,1)
    bs.inputs['Emission Strength'].default_value=.85
    def loft(a,b,m,bev=.14,smooth=False):
        n=len(a)
        faces=[list(reversed(range(n))),list(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        if (a[1]-a[0]).cross(a[2]-a[0]).dot(b[0]-a[0])<0: faces=[tuple(reversed(f)) for f in faces]
        ob=mesh_object(m.name,a+b,faces,m,smooth)
        if bev:
            mod=ob.modifiers.new('worn edges','BEVEL')
            mod.width=bev*PX
            mod.segments=2
            mod.harden_normals=True
        return ob
    def bar(a,b,r,m,t=None,n=10):
        a,b=P(*a),P(*b)
        d=(b-a).normalized()
        u=d.orthogonal().normalized()*PX
        v=d.cross(u)
        dirs=[u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)]
        loft([a+r*h for h in dirs],[b+(r if t is None else t)*h for h in dirs],m,min(.08,r*.18))
    def block(x,y,z,w,d,h,m,b=.19):
        def level(t):return [P(x+i*w/2,y+j*d/2,t) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        loft(level(z),level(z+h),m,b)
    def ball(x,y,z,r,m):
        center=P(x,y,z)
        verts=[center+Vector((cos(a)*sin(b),sin(a)*sin(b),cos(b)))*r*PX
               for b in np.linspace(.02,pi-.02,8) for a in np.arange(12)*pi/6]
        faces=[(j+i,j+12+i,j+12+(i+1)%12,j+(i+1)%12)
               for j in range(0,84,12) for i in range(12)]
        mesh_object(m.name,verts,faces+[(tuple(range(12))),tuple(range(95,83,-1))],m)
    if k>=6:
        f=k-6
        smoke=mat('smoke',(.114,.107,.102),0,.68)
        for i in range(31):
            t=(i+.25*f)/31
            x=15.3+(21.3 if f!=1 else 18.8)*t**1.65+.85*sin(11*t+f*pi/2)
            y=-59-26.5*t
            r=(1+3.2*sin(pi*t*.75))*(.55+rng.random()*.66)*(1-.46*t**3)
            ball(x+rng.uniform(-1,1),y+5+rng.uniform(-1,1),5,r,smoke)
            if i%3==0:
                ball(x+sin(i),y+3.5,5,.52*r,smoke)
        for i in range(6):
            a=i*.81+f*1.57
            ball((34,32,35,35)[f]+3.8*cos(a),-78+3.2*sin(a),5,.52+.11*i,smoke)
        for i in range(7):
            a=i*2.4
            t=(i/7+f/4)%1
            ball(22+4.5*sin(a),24+1.6*cos(a),20+14*t,1.18-.66*t,lime)
        return
    done=k>=3
    broken=k==4
    # Build the arch from separate courses and wedge-shaped voussoirs.
    def arch(x,y,u,v,r,h,peak,thick,depth,fill=False,door=False):
        def Q(a,d,z):return (x+u[0]*a+v[0]*d,y+u[1]*a+v[1]*d,z)
        def piece(points,d,e,m,b=.17):
            loft(*[[P(*Q(a,l,z)) for a,z in points] for l in (d,e)],m,b)
        def rect(a,b,z,w,d,e,m):
            piece([(a,z),(b,z),(b,w),(a,w)],d,e,m)
        for side in (-1,1):
            for j in range(6):
                z=h*j/6
                rect(side*(r-thick),side*(r+(.65 if j<2 else 0)),z,z+h/6,0,depth,dust if not j else stone())
            def curve(i,inset):
                t=i*pi/12
                return (side*(r-inset)*cos(t),h+(peak-h-inset)*sin(t)*(.98-.13*cos(t)))
            for i in range(6):
                piece([curve(i,0),curve(i+1,0),curve(i+1,thick),curve(i,thick)],0,depth,stone(),.23)
            if fill or (x==-24 and k>=1):
                if fill:rect(0,side*(r-thick+.4),0,h,depth*.53,depth,grey)
                for i in range(6):
                    a,b=curve(i,0),curve(i+1,0)
                    piece([(a[0],h-.2),(b[0],h-.2),b,a],depth*.51,depth,grey)
            if door:
                rect(0,side*7.6,0,h+1,2.3,3,dark)
                for i in range(4):
                    a=side*i*1.88
                    b=a+side*1.84
                    def top(w):return h+14*sqrt(max(.005,1-(w/7.6)**2))-.52*abs(w)
                    piece([(a,.1),(b,.1),(b,top(b)),(a,top(a))],1.45,2.2,wood,.085)
                for z in (6,20,29):
                    rect(side*.6,side*7.6,z,z+1.65,1,1.5,iron)
                    for a in (1.6,5.9):ball(*Q(a*side,.92,z+.8),.45,rim)
            if fill or door:
                for j in range(5):
                    rect(side*(r-thick-1.35),side*(r-thick+.16),j*h/5,(j+1)*h/5,.84,depth*.6,stone())
                for j in range(6):
                    piece([curve(j,thick),curve(j+1,thick),curve(j+1,thick+1.45),curve(j,thick+1.45)],.84,depth*.6,stone())
    U=(.94,.30)
    V=(.69,-.55)
    arch(-24,24.6,U,V,13,30,53,4.4,7,done,done)
    if k==0:
        for i,(x,y,h) in enumerate([(-17,-17,15),(-2,13,20),(5,7,14),(19,0,12),(33,-6,11)]):
            for j in range(3):block(x,y,j*h/3,6.5,5,h/3,stone())
        for x,y,h in [(-8,20,21),(4,8,16),(19,0,12.65),(33,-6,10)]:
            loft(*[[P(x+d,y+b,z) for d,b in [(-2,-3),(2,-3),(2,3),(-2,3)]] for z in (0,h)],stone())
            loft(*[[P(x+d,y+b,z) for d,b,z in [(-2,-3,0),(-2,2,h),(-2,7,0)]] for x in (x,x+4)],stone())
        return
    arch(-26,-2,(.52,-.58),U,10,33,49.8,4,9,True)
    arch(29,10,V,(-.94,-.22),10.6,29,44,4,8,True)
    # Nave walls and two small blind lancets.
    for side in (-1,1):
        for j in range(6):
            for i in range(5):
                def wall(z):
                    return [P(-24+side*u*.94+l*.69,24+side*u*.30-l*.55,z) for u,l in [(8,7+i*8),(11,7+i*8),(11,15+i*8),(8,15+i*8)]]
                loft(wall(5*j),wall(5*j+5),stone())
    for i in range(2):
        arch(-3+i*9,21-i*7,V,(-.94,-.3),6.45,17+i*5,27+i*6,2.2,4,True)
    if k==1:
        for j in range(7):
            x=-18+j*4.6
            y=19-j*3.66
            loft(*[[P(x+a*.94+b*.69,y+a*.30-b*.55,z) for a,b in [(-11.9,0),(11.9,0),(11.9,6.7),(-11.9,6.7)]] for z in (26,30.6)],stone())
    if k>=2:
        def roof(x,y,u,v,r,h,rise,length,n):
            for j in range(n):
                for trim in (False,True):
                    def section(d):
                        return [P(x+u[0]*(r+trim*.67)*cos(a)+v[0]*d,y+u[1]*(r+trim*.67)*cos(a)+v[1]*d,h+(rise+trim*.74)*sin(a)) for a in np.linspace(0,pi,25)]
                    a=j*length/n
                    loft(section(a),section(a+(1.26 if trim else length/n+.04)),rib if trim else blue,.12)
                for i in range(2,15,2):
                    a=i*pi/16
                    s=(r+.67)*cos(a)
                    ball(x+u[0]*s+v[0]*(a0:=j*length/n+.62),y+u[1]*s+v[1]*a0,h+(rise+.74)*sin(a),.24,iron)
        roof(-21,-1,V,(.94,.22),9.4,28,11,46,12)
        roof(-18,19.2,U,V,11.5,29,19,35,10)
        for j,(r,z,n) in enumerate([(21,0,18),(17.6,2.5,15),(14,5,12)]):
            for i in range(n):
                start=(i+j*.44)*2*pi/n
                if broken and i==int(n*.36):continue
                def slab(h):
                    return [P(22+rad*cos(a),25+.75*rad*sin(a),h) for rad,a in [(r,start),(r,start+pi/n),(r,start+2*pi/n),(.6,start+2*pi/n),(.6,start)]]
                loft(slab(z),slab(z+2.55),stone(),.17)
        bar((22,25,6),(22,25,7.55),1,grey)
    if done:
        # Tapered chimney, open flue and three bound horn points.
        for j in range(10):
            r=max(4.8,9-j*.53)
            z=j*4.9
            for side in (-1,1):
                block(12+side*(r-1),-8,z,2,r*1.14,4.92,stone())
                if not (broken and j==8 and side==1):
                    block(12,-8+side*r*.62,z,2*r,2,4.92,dark if broken and j>=7 else stone())
        block(12,-8,44,7,5,1,dark)
        for a,b in [((-29,-1,43),(-38,0,46)),((-27,-3,46),(-32,-4,50)),((-22,-2,47),(-22,-2,56))]:
            bar(a,b,1.45,bone,.08)
            for t in (.17,.26,.35):
                bar(np.add(a,np.subtract(b,a)*t),np.add(a,np.subtract(b,a)*(t+.08)),1.56,wood)
        for i in range(3):
            a=i*2*pi/3-pi/2
            def leg(r,z):return (22+r*cos(a),25+.73*r*sin(a),z)
            bar(leg(11,8),leg(5,14),1.12,copper,1.55)
            bar(leg(11,7.5),leg(11,8.45),1.84,rim)
        for z,t,r,s,m in [(11,12,4,5,rim),(12,15,5,7.8,copper),(15,18,7.8,7,copper),(18,19,7,6.6,rim),(19,20.7,6.6,6.6,copper)]:
            bar((22,25,z),(22,25,t),r,m,s,36)
        bar((22,25,20.7),(22,25,20.85),4.95,lime,None,36)
        for i in range(32):
            def lip(a):return (22+6.06*cos(a),25+4.63*sin(a),20.95)
            bar(lip(i*pi/16),lip((i+1)*pi/16),.89,rim)
            if i%2==0:
                a=i*pi/16
                ball(22+6.65*cos(a),25+5.1*sin(a),19.6,.39,rim)
        # Hammered rim, oxide chips and worn stone at the foot of the gate.
        wear=random.Random(66)
        for side in (-1,1):
            for i in range(30):
                u=side*wear.uniform(8.8,12.7)
                z=wear.uniform(.3,5.5)
                ball(-24+u*.94,24.6+u*.30,z,wear.uniform(.12,.38),rope if i%4 else grey)
        for i in range(18):
            a=i*pi/9
            ball(22+7.77*cos(a),25+5.95*sin(a),15,.36,iron if i%3 else rim)
        if broken:
            for x,y,z in [(-34,21.4,26),(-14,27.8,31),(34,6.8,29),(12,-4,41),(23,15.5,30)]:
                start=x
                for j in range(8):
                    q=(start+rng.uniform(-1.45,1.45),y+.055,z-1.45)
                    if j in (2,5):
                        bar((x,y,z),(x-1.55,y+.25,z-2.4),.24,dark,.06)
                    bar((x,y,z),q,.53,dark,.26)
                    x,y,z=q
                ball(x,y-.6,z,1.12,dark)
            for i in range(12):
                ball(21+rng.uniform(-2,2),33+rng.uniform(-1,1),7.55,.58,lime)
            for j in range(5):ball(22,30,10+j*1.4,.52,lime)
        return
    # Temporary lashed work platforms.
    def scaffold(x,y,length):
        for i in (0,1):
            for j in (0,1):
                a=x+i*length
                b=y+j*4
                bar((a,b,0),(a+.65-i,b,24),.82,wood,.67)
                for h in (7,17,22):
                    for dz in (-.36,.1,.56):
                        bar((a,b,h+dz),(a,b,h+dz+.38),1.13,rope)
        for z in (7,17):
            for j in range(3):block(x+length/2,y+j*1.8,z,length+2,1.76,.92,wood)
        for i in (0,1):
            bar((x+i*length,y+4,2),(x+(1-i)*length,y+4,17),.58,bone if i else wood)
        bar((x,y+4,22),(x+length,y+4,22),.66,wood)
    scaffold(-10,19,13)
    if k==1:
        scaffold(6,12,15)
        bar((20,17,0),(19,17,43),1.15,wood)
        bar((19,17,32),(10,17,41),.72,wood)
        bar((21,17,41),(3,17,42),1,wood)
        bar((5,17,42),(5,17,32),.32,rope)
        block(5,17,28,5,3.5,4,stone())
        for s in (-1,1):bar((5,17,33),(5+2*s,19,28),.28,rope)
        for x in (5,19):
            for j in range(4):
                bar((x+j*.55-1,17,41.9 if x==5 else 41),(x+j*.55-.5,17,41.9 if x==5 else 41),1.36,rope)
    x,y=(-34,24) if k==1 else (-12,28)
    bar((x,y,0),(x,y,26),.85,wood)
    for h in range(20,25):bar((x,y,h),(x,y,h+.7),1.09,blue if h<23 else rope)
    bar((x,y,25),(x,y,29),1.32,iron,2.33)
    bar((x,y,29),(x,y,29.8),2.48,iron)
    bar((x,y,29.8),(x,y,29.9),1.95,dark)
    mark('fire',(x,y,30))
    for p in [(-24,24,52),(-3,20,27),(29,10,44) if k==1 else (22,34,7.5)]:mark('weld',p)

if STEP in ('preview','render'):
    preview=STEP=='preview'
    for k in ([0,1,2,3] if preview else [3,0,1,2,4,6,7,8,9]):
        sc=reset()
        short_shadows()
        build(k)
        if k<6:
            catcher=mesh_object('ground',[(-10,-40,0),(40,-40,0),(40,20,0),(-10,20,0)],[(0,1,2,3)])
            catcher.is_shadow_catcher=True
        camera(sc,W,H,2 if preview else 4)
        render(sc,NAME+'_'+STEP+str(k)+'.png',3 if preview else 12,transparent=True)
        if k<6 and not preview:
            catcher.hide_render=True
            render(sc,NAME+'_matte'+str(k)+'.png',2,transparent=True)
    if not preview:
        with open(K.R+'bin/HD/'+NAME+'.fx','w') as out:
            for row in fx:print(*row,file=out)

def pack():
    p=Pack()
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=X
    y-=Y
    rng=np.random.default_rng(66)
    noise=rng.standard_normal(x.shape)
    grit=rng.standard_normal((H,W)).repeat(4,0).repeat(4,1)
    rad=np.hypot((x-4)/48,(y-26)/35)
    edge=.022*np.sin(x*.43+y*.31)+.024*np.sin(y*.8-x*.2)+.029*grit+.025*noise
    earth=.89*np.clip((1-rad+edge)*4.5,0,1)
    soil=np.clip(np.array([48,93,148])+(noise*8+grit*8+6*np.sin(.21*x+.3*y))[...,None],0,255)
    def cell(k):return load(prefix+'render%d.png'%k,vivid=1.15,contrast=1.15,blue=1.5)
    full=cell(3)
    for t,f,k in entries:
        c=full.copy() if k in (3,5) else cell(k)
        if k<6:
            matte=load(prefix+'matte%d.png'%min(k,3 if k==5 else 4))[...,3]/255
            # Restrict ground shadows to a narrow penumbra outside the masonry.
            near=matte.copy()
            for d in (1,2,4,8,8):
                near=np.maximum.reduce([near,np.roll(near,d,1),np.roll(near,d//2,0)])*.91
            weight=matte if k==5 else np.maximum(matte,near*.66)
            c[...,:4]=np.rint(c[...,:4]*weight[...,None])
            fade=np.clip(np.minimum.reduce([x+50,63-x,y+81,58-y])/5,0,1)
            c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
            if k in (3,4):
                a=earth*np.clip((61-y)/6,0,1)*(1-c[...,3]/255)
                c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
                c[...,3]=np.rint(c[...,3]+255*a)
            if k==5:
                c[c[...,3]<160]=0
                c[...,:4]=np.rint(c[...,:4]*.5)
        else:
            smoke=y<-40
            c[smoke,:4]=np.rint(c[smoke,:4]*np.clip(.76+.019*(y[smoke]+63)+noise[smoke]*.023+.12*np.sin(x[smoke]*1.2-y[smoke]*.5),0,1)[:,None])
            c[smoke,:4]=np.rint(c[smoke,:4]*np.clip((x[smoke]-12.75)/1.85,0,1)[:,None])
            window=(x>=15)&(x<29)&(y>=-12)&(y<10)
            a=1-c[window,3:4]/255
            c[window,:4]=np.rint(c[window,:4]+full[window,:4]*a)
            c[window,4]=np.rint(full[window,4]*a[:,0])
        assert L.u(BASE+t)+4+len(TABLES[t])*4 not in L.ptr
        p.add(NAME,0,t,8 if t not in (416,420,424) else k,f,c,0,0,(W,H),(X,Y))
    assert len(p.found)==10
    assert {o for o,v in L.h.items() if v==b'TRPS' and BASE<=o<L.tab('MOBD')[1]}=={frame(t,f)[3] for t,f,_ in entries}
    p.save(NAME)

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,n,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale,n)==(b'KHDS',1,4,10)
    records={}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        records[v,w,h,m]=x,y,np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4),np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
    def blank():return np.full((H*4,W*4,3),(209,169,113),np.uint8)
    tiles={}
    def paint(img,k,red=False):
        x,y,c,mask=tiles[k]
        dst=img[y:y+len(c),x:x+c.shape[1]]
        rgb=c[...,2::-1].astype(int)
        a=c[...,3:].astype(int)
        if red:
            light=rgb@[2,3,1]
            target=np.minimum(a,light[...,None]*PAL[26].astype(int)//int(PAL[10]@[2,3,1]))
            rgb+=np.trunc((target-rgb)*mask[...,None]/255).astype(int)
        dst[:]=np.clip(np.rint(rgb+dst*(1-a/255)),0,255)
    def bounds(a,x,y,s):
        j,i=np.where(a)
        return (np.array([i.min(),j.min(),i.max()+1,j.max()+1])+[x,y,x,y])/s
    out=np.full((1560,1584,3),(209,169,113),np.uint8)
    for t,f,k in entries:
        ox,oy,a,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        x,y,c,mask=records.pop((v,w,h,L.u(im+4)&1))
        x-=4*ox
        y-=4*oy
        tiles[k]=x+X*4,y+Y*4,c,mask
        old=blank()
        new=blank()
        q=a.repeat(4,0).repeat(4,1)
        dst=old[4*(Y-oy):4*(Y-oy+h),4*(X-ox):4*(X-ox+w)]
        dst[q>0]=PAL[q[q>0]]
        paint(new,k)
        if k in (3,4):
            u,b,a,_=frame(512,0)
            ox,oy=u,b
        ob=bounds(a>0,-ox,-oy,1)
        hb=bounds(c[...,3]>(75 if k>=5 else 235),x,y,4)
        print('bbox',t,f,ob,hb,'delta',hb-ob,'CHECK' if max(abs(hb-ob))>2 else '')
        if k<3:
            for line in open(K.R+'bin/HD/'+NAME+'.fx'):
                kind,u,b,stage=line.split()
                if int(stage)!=k:continue
                i,j=4*(X+int(u)),4*(Y+int(b))
                color=(255,65,12) if kind=='fire' else (0,255,225)
                new[j-2:j+2,i-10:i+11]=new[j-10:j+11,i-2:i+2]=color
        if k<6:
            i=(k%3)*528
            j=(k//3)*264
            pair=np.hstack([old,new]).reshape(H*2,2,W*4,2,3).mean((1,3))
            out[j:j+264,i:i+512]=pair[56:320]
        else:
            i=(k-6)*390
            out[534:950,i:i+384]=np.hstack([a[28:444,240:432] for a in (old,new)])
    assert not records
    for j,(k,f,red) in enumerate([(3,6,False),(3,8,True),(4,9,False)]):
        a=blank()
        paint(a,k,red)
        paint(a,f,red)
        out[952:,528*j:528*j+512]=a[32:640]
    K.png(prefix+'check.png',1584,1560,out.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',prefix+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP in ('render','pack'):
    pack()
    check()
