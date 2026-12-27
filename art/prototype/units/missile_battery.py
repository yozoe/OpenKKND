"""Missile battery, MOBD 44. Python reference/check, queued Blender preview/render/pack."""
import sys,os,struct,subprocess,math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='missile_battery'
D=K.R+'art/design/'+NAME+'/'
OUTFILE=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[44]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
# UnitStat idle, damage, placement and construction. Singletons in slot 8.
BASE=[(596,0),(532,0),(724,0),(628,0),(632,0),(636,0)]
# RocketTower 0x174 slot 8 cycles through 0 1 2 3 4 3 2 5 0.
LOOP=[(404,i) for i in (0,1,2,3,4,7)]
AIM=[(436+4*i,0) for i in range(16)]
ALL=BASE+LOOP+AIM
def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    x,y=struct.unpack_from('<ii',L.d,p)
    im=L.u(p+12)
    w,h,a,m,_=L.sprite(im)
    return x,y,np.frombuffer(a,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,m&1)

def attachment():
    # kknd.cpp assigns the default zero offset when slot 0 is absent.
    p=L.u(L.u(L.u(B+596)+4)+24)
    while L.u(p)!=0xffffffff:
        if L.u(p)==0:
            return np.array(struct.unpack_from('<ii',L.d,p+4))/256
        p+=16
    return np.zeros(2)

def reference():
    a=np.full((4*380,7*336,3),172,np.uint8)
    for i,k in enumerate(ALL):
        x,y,q,_=frame(*k)
        u=i%7*336+6;v=i//7*380+26
        s=q.repeat(6,0).repeat(6,1)
        a[v:v+len(s),u:u+s.shape[1]][s>0]=PAL[s[s>0]]
        for j,c in enumerate('%d %d'%k):
            if c==' ': continue
            n=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695][int(c)]
            for z in range(15):
                if n&(16384>>z):
                    r=v-22+z//3*4;l=u+j*16+z%3*4
                    a[r:r+4,l:l+4]=25
    K.png(D+'original.png',a.shape[1],len(a),a.tobytes())
if sys.argv[-1]=='reference':
    reference()
    print(struct.unpack_from('<20i',L.d,B+1684))
    sys.exit()

from math import pi,sin,cos,radians
STEP=sys.argv[-1]
W,H,X,Y=72,92,36,55
def bounds(a):
    j,i=np.where(a)
    return np.array([i.min(),j.min(),i.max()+1,j.max()+1])

def original_box(k):
    x,y,a,_=frame(*k)
    m=a>0
    if k in BASE[:2]:
        m &= (a<180)&(np.indices(a.shape)[0]<y+19)
    return bounds(m)-[x,y,x,y]

def build(k,col,row):
    V=Vector
    blue=material('enamel',(.012,.059,.20),.54,.32,.43,7)
    rim=material('rim',(.024,.116,.36),.5,.32)
    iron=material('iron',(.074,.071,.069),.55,.45)
    bare=material('edges',(.183,.175,.16),.45,.55)
    dark=material('grease',(.013,.011,.01),.64,.3)
    rust=material('rust',(.175,.055,.018),.85,.2,.65)
    copper=material('bands',(.246,.108,.061),.53,.43,.43)
    stone=material('cement',(.19,.174,.157),.92,0,.55,9,.34)
    dust=material('dust',(.145,.087,.045),.92)
    red=material('red',(.65,.016,.004))
    rng=np.random.default_rng(44)
    rot=lambda a:Matrix.Rotation(radians(a),4,'Z')
    tr=lambda *p:Matrix.Translation(p)
    weld=[]
    group = Matrix.Identity(4)
    pieces = {}

    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((m,b),([],[]))
        start = len(verts)
        verts.extend((group @ V(p))*PX for p in v)
        faces.extend(tuple(start+i for i in face) for face in f)

    def loft(loops,m,b=.13):
        n = len(loops[0])
        end = n*(len(loops)-1)
        faces = [tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c = j+i,j+(i+1)%n
                faces.append((a,c,c+n,a+n))
        mesh(sum(loops,[]),faces,m,b)

    def prism(p,z,h,m,b=.13):
        loft([[(x,y,t) for x,y in p] for t in (z,z+h)],m,b)

    def box(x,y,z,w,l,h,m,b=.13):
        prism([(x+i*w/2,y+j*l/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],z,h,m,b)

    def tube(a,c,r,m,n=14,b=.09):
        a,c = V(a),V(c)
        rot = (c-a).to_track_quat('Z','Y').to_matrix()
        dirs = [rot @ V((cos(2*pi*i/n),sin(2*pi*i/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)

    def drum(z,t,r,m,n=28,x=0,y=0):
        tube((x,y,z),(x,y,t),r,m,n)

    def pivot(p,degrees,axis):
        return Matrix.Translation(p) @ Matrix.Rotation(radians(degrees),4,axis) @ Matrix.Translation(-V(p))

    def mark(x,y,z,w,h,m,top=False):
        pts=[]
        for i in range(10):
            a=i*pi/5
            r=rng.uniform(.26,.66)
            u,v=w*r*cos(a),h*r*sin(a)
            pts.append((x+u,y+v,z) if top else (x+u,y,z+v))
        mesh(pts,[tuple(range(10))],m,0)

    def foot(stage):
        nonlocal group
        axis=tr(-1.5,0,0)@rot(-24)
        group=axis
        box(0,0,.4,13,12,6,dark)
        for i in range(4):
            group=axis@rot(90*i)
            for z in (1.7,5):
                box(0,-6.7,z,3,1,1,rust)
            def block(z,r):
                return [(x,y,z) for x,y in ((.68,-r),(r+.3,-r),(r+.3,-.7),(.68,-.7))]
            loft([block(0,7.9),block(1,7.9),block(7.1,6.2)],stone,.28)
            for j in range(6):
                x=1.2+j*1.21
                mark(x,-7.93,.56,1.9,.96,dust)
            drum(7,7.35,.52,iron,6,5.3,-5.35)
            mark(5.25,-5.62,7.13,1.4,1,rust,True)
            if stage==1:
                for a,c in [((2,-7.93,.45),(3.4,-7.36,3.2)),((3.4,-7.36,3.2),(4.9,-7.2,3.8)),
                            ((4.9,-7.2,3.8),(5.6,-6.26,7.1)),((3.4,-7.36,3.2),(.8,-6.8,5.4))]:
                    tube(a,c,.32,dark,6)
        group=rot(-24)
        box(0,0,7,9,8,1,iron)
        for s in (-1,1):
            for j in (-1,1):
                drum(7.8,9,.43,bare,6,3.7*s,3*j)
        if stage==3:return
        box(0,0,7.9,8.8,7.7,1.6,blue,.32)
        box(0,0,9.5,7.4,7,2.1,rim)
        if stage==4:
            box(0,0,11.5,7,6,3.8,dark)
            box(0,0,15.2,6.7,5.7,.6,blue)
            weld.extend([group@V(p) for p in ((-3,-3.7,9),(2,1,15.8))])
            return
        tilt=Matrix.Translation((0,0,10))@Matrix.Rotation(radians(-17),4,'Y')@tr(0,0,-10) if stage==5 else Matrix.Identity(4)
        for lo,hi,w in [(11,22,6.55),(22,29,5.25),(29,49,8.15)]:
            if stage==5 and lo==29:hi=39
            group=tilt@rot(-24)
            box(0,0,lo-.3,w,w-.5,hi-lo+.3,blue,.43)
            box(0,0,lo,w+.26,w-.24,.72,iron)
            for i in (0,1):
                group=tilt@rot(-24+i*90)
                y=-w/2+(.25 if i==0 else 0)
                h=hi-lo-1.3
                box(0,y,lo+.95,w-1,.42,h,rim if i==0 else blue)
                for s in (-1,1):
                    for z in (lo+1.8,hi-1.25):
                        tube((s*(w/2-1.18),y,z),(s*(w/2-1.18),y-.44,z),.33,bare,6)
                    for j in range(3):
                        mark(s*(w/2-.92),y-.222,lo+1.6+rng.random()*(h-1),1.12,2.2,(iron,rust,bare)[j])
                if stage==1:
                    for j in range(4):
                        mark(-1+j*.65,y-.235,lo+2+h*.26+j*.68,3.5,3,dark)
                        mark(-1+j*.65,y-.245,lo+2+h*.26+j*.68,.9,1.25,bare)
            if stage==5:
                weld.append(tilt@rot(-24)@V((1,-w/2,hi-1.25)))
        group=rot(-24)
        if stage!=5:
            box(0,0,48,8.6,7.8,1.5,rim)
            drum(49.5,51,4,iron)
            drum(50.9,51.75,3.6,iron)

    def project(v):
        return np.array((v.x,9.35-SE*v.y-CE*v.z))
    def head(index):
        nonlocal group
        # Sleeve on the attack strip hides the top of the fixed post.
        if index<0:
            f=-index-1
            yaw,pitch,lift=[(135,0,0),(135,56,5),(135,87,7),(135,87,-6),
                            (135,87,-9),(135,23,0)][f]
            group=rot(-24)
            box(0,0,40.6,8.4,8,9,blue,.38)
            box(0,0,48,8.5,8.1,1.3,iron)
            drum(48,52+max(lift,0),3.7,iron)
        else:
            yaw,pitch,lift=-22.5*index,0,0
        axis=tr(0,0,51)@rot(yaw)
        group=axis
        drum(.75,2,2.65,blue)
        box(0,0,1.6,5,5,2.4,iron,.4)
        group=axis@tr(0,0,8+lift)@Matrix.Rotation(radians(pitch),4,'X')
        box(0,1,-3.7,6.5,9,2,iron)
        for x,z in ((-2.57,1.9),(2.57,1.9),(0,-2.28)):
            def barrel(a,b,r,m):
                tube((x,a,z),(x,b,z),r,m,20)
            barrel(-5.8,10.8,2.52,blue)
            # Extended rear lip visible on the west profile.
            if index==12:barrel(-7.7,-6.2,2.43,iron)
            barrel(-6.3,-5.45,2.56,iron)
            barrel(-6.44,-6.26,2.12,bare)
            barrel(-6.5,-6.41,1.72,dark)
            barrel(10.1,11,2.55,iron)
            barrel(11,12,2,bare)
            barrel(12,15.3,(2,.28),bare)
            for y in (-3.6,4.7):
                barrel(y,y+3.9,2.76,copper)
                for dy in (.1,3.7):barrel(y+dy,y+dy+.16,2.81,rust)
                if z>0:drum(z+2.62,z+3.11,.48,iron,6,x,y+2)
            for j in range(7):
                mark(x+rng.uniform(-.55,.55),rng.uniform(-5.4,9.8),z+2.54,.98,2,iron if j%2 else bare,True)
        for y in (-1.7,6.6):
            box(0,y,1,5,3.7,6.7,copper,.55)
            tube((4.9,y,2),(5.65,y,2),.57,bare,6)
        # Bring the sight in against its bracket on the oblique profiles.
        if index in (3,11):
            group=group@tr(-1.75,0,0)
        box(6.4,4,-2.9,7.7,2.4,1.5,iron)
        box(9,5,-2,4.1,6,4,dark,.54)
        box(9,5,2,3.55,5,.44,iron)
        tube((9,7.9,.35),(9,8.5,.35),1.35,bare)
        tube((9,8.5,.35),(9,8.7,.35),.97,red)
        # Long side-on whisker and reflected sky on the shiny tube edges.
        reach={3:20.4,4:20.5,11:19.2,12:19.6}.get(index,16.4)
        tube((9,7,-1.5),(9,reach-.6,-1.5),.64,iron)
        tube((9,reach-1.4,-1.5),(9,reach,-1.5),.66,red)
        if index in (3,4,5,11,12,13,-2,-6):
            glint=material('reflection',(.10,.39,.67),.33,.2)
            side=1 if index in (3,4,5) else -1
            for y,e in ((-5.4,-3.6),(.4,4.65),(8.65,10.2)):
                tube((side*4.26,y,3.77),(side*4.26,e,3.77),.33,glint)
        if index>=0:
            bearing=project(V((0,0,51.75)))
            socket=project(axis@V((0,0,.75)))+attachment()
            print('bearing',index,'distance',np.linalg.norm(socket-bearing))
    if k<6:
        foot(0 if k==2 else k)
    if k>=6 or k==2:
        head(-1 if k==2 else 5-k if k<12 else k-12)
    origin=ground(W*col+X,H*row+Y+9.35)
    if weld:
        with open(OUTFILE+'weld.txt','a') as file:
            for v in weld: print('weld',*np.rint(project(v)).astype(int),k-3,file=file)
    for (m,b),(verts,faces) in pieces.items():
        ob=mesh_object(m.name,verts,faces,m,False)
        ob.location=origin
        if b:
            mod=ob.modifiers.new('bevel','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True

if STEP in ('preview','render','pack'):
    from common import *
    from hdpack import Pack,load
if STEP in ('preview','render'):
    sc=reset()
    pre=STEP=='preview'
    keys=[0,2,5,8,12,15,20,22] if pre else range(28)
    cols=4 if pre else 7
    rows=len(keys)//cols
    open(OUTFILE+'weld.txt','w').close()
    for i,k in enumerate(keys):build(k,i%cols,i//cols)
    camera(sc,W*cols,H*rows,3 if pre else 4)
    render(sc,NAME+'_'+STEP+'.png',3 if pre else 14,True)

if STEP=='pack':
    sheet=load(OUTFILE+'render.png',vivid=1.19,contrast=1.16,blue=1.36)
    p=Pack()
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=X
    y-=Y
    rng=np.random.default_rng(44)
    rough=rng.normal(size=x.shape)
    dist=np.hypot(x/26,(y-15)/16)
    earth=np.clip((1-dist+.055*rough+.04*np.sin(x*.72+y*.35))*3.1,0,.87)
    soil=np.clip(np.array([46,88,140])+rough[...,None]*14,0,255)
    for i,k in enumerate(ALL):
        c=sheet[(i//7)*H*4:(i//7+1)*H*4,(i%7)*W*4:(i%7+1)*W*4].copy()
        if i==2:
            c[:,:,:4]//=2
        elif i in (0,1,3,4,5):
            # Short contact shadow, fading down and right over the soil.
            foot=np.hypot((x-1)/12,(y-11-.25*x)/7.5)
            shadow=.42*np.clip((1.22-foot)*4,0,1)
            if i<2:
                shadow=np.maximum(shadow,.33*np.clip(4*(1-np.hypot((x-8)/9,(y-13-.36*(x-8))/5)),0,1))
            dirt=earth if i<2 else 0
            a=(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+(a*dirt*(1-shadow))[...,None]*soil)
            c[...,3]=np.rint(c[...,3]+255*a*(shadow+dirt*(1-shadow)))
        p.add(NAME,44,k[0],i, k[1],c,0,0,(W,H),(X,Y))
    p.save(NAME)
    open(HD+'.fx','w').write(open(OUTFILE+'weld.txt').read())

def check():
    data=open(HD+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,28)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        a=np.frombuffer(data,np.uint8,cw*ch*5,o)
        records[v,w,h,m]=(x,y,a[:4*cw*ch].reshape(ch,cw,4),a[4*cw*ch:].reshape(ch,cw))
    assert len([o for o,h in L.h.items() if B<=o<B+2536 and h==b"TRPS"])==count
    assert set(records)=={frame(*k)[3] for k in ALL+[(404,j) for j in range(9)]}
    for i,k in enumerate(ALL):
        ox,oy,q,key=frame(*k)
        x,y,a,mask=records[key]
        box=bounds(a[:,:,3]>(62 if i==2 else 250))/4+np.tile([x/4-ox,y/4-oy],2)
        diff=box-original_box(k)
        if max(abs(diff))>2: print(k,box,'delta',diff)
    print("Checked",count,"unique sprites, bounds above 2 px listed above")
    canvas=np.full((1596,1596,3),(205,168,116),np.uint8)
    welds=[line.split() for line in open(HD+'.fx')]
    def draw(i,x,y,old=False,red=False,cross=False):
        ox,oy,q,key=frame(*ALL[i])
        if old:
            q=q.repeat(4,0).repeat(4,1)
            x-=ox*4
            y-=oy*4
            dst=canvas[y:y+len(q),x:x+q.shape[1]]
            dst[q>0]=PAL[q[q>0]]
            return
        dx,dy,a,m=records[key]
        l=x+dx-ox*4
        t=y+dy-oy*4
        start=max(0,-l)
        dst=canvas[t:t+len(a),max(0,l):l+a.shape[1]]
        a=a[:,start:start+dst.shape[1]]
        m=m[:,start:start+dst.shape[1]]
        rgb=a[:,:,2::-1].astype(int)
        alpha=a[:,:,3:].astype(int)
        if red:
            weights=np.array([2,3,1])
            light=(rgb@weights)[...,None]
            target=np.minimum(alpha,light*PAL[27]//(PAL[10]@weights))
            rgb+=np.trunc((target-rgb)*m[...,None]/255).astype(int)
        dst[:]=np.minimum(255,rgb+dst*(255-alpha)//255)
        if cross:
            for _,u,v,s in welds:
                if int(s)==i-3:
                    r=x+4*int(u)
                    j=y+4*int(v)
                    canvas[j-1:j+2,r-5:r+6]=(255,239,0)
                    canvas[j-5:j+6,r-1:r+2]=(255,239,0)
    for i in range(6):
        for j in range(2):
            draw(i,133+532*(i%3)+j*266,118+182*(i//3)+(38 if i==2 else 0),not j,cross=True)
    for i in range(6):
        for j in range(2):
            draw(6+i,85+266*i+133*j,570,not j)
    for i in range(16):
        for j in range(2):
            draw(12+i,100+399*(i%4)+198*j,700+120*(i//4),not j)
        x=99+199*(i%8)
        y=1180+280*(i//8)
        draw(0,x,y,red=i>=8)
        draw(12+i,x,y,red=i>=8)
    diagonal=np.hstack([canvas[y-166:y-44,x-90:x+90] for y in (1180,1460) for x in (497,1293)])
    K.png(OUTFILE+"diagonal.png",1440,244,diagonal.repeat(2,0).repeat(2,1).tobytes())
    K.png(OUTFILE+'check.png',canvas.shape[1],len(canvas),canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',OUTFILE+'check.png','--out',D+'check.jpg'],check=True)
    canvas=np.full((340,1512,3),(205,168,116),np.uint8)
    for i in range(6):
        draw(0,126+252*i,194)
        draw(i+6,126+252*i,194)
    K.png(OUTFILE+'reload.png',1512,340,canvas.tobytes())
if STEP=='check':check()
