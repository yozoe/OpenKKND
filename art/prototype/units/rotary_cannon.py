"""Evolved rotary cannon, MOBD 0x3D.

Run reference with Blender Python. Queue preview, base, render and pack in that order,
then run check with Blender Python. Only base writes construction effect coordinates.
UnitStat uses 956 for construction, 1020 for placement and 892 for both idle and
damage. Slot 8 resolves to 1052 and 924 for the latter lookups. Towers.cpp selects
construction slots 0..2. Attachment idle is 764 and attack is 700.
"""
import os, sys, struct, math
sys.dont_write_bytecode=True
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='rotary_cannon'
D=K.R+'art/design/'+NAME+'/'
PATH=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[61]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
step=sys.argv[-1]
# Construction 0..2, completed (also 956), placement. Idle 764+4*d aliases attack frame zero.
bases=[956,960,964,924,1052]
items=[(t,0) for t in bases]+[(700+4*d,f) for d in range(16) for f in range(4)]
def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    im=L.u(p+12)
    w,h,px,m,_=L.sprite(im)
    return (*struct.unpack_from('<ii',L.d,p),np.frombuffer(px,np.uint8).reshape(h,w),im)
def old(t,f):
    x,y,a,im=frame(t,f)
    c=np.full((90,94,3),171,np.uint8)
    dst=c[38-y:38-y+len(a),46-x:46-x+a.shape[1]]
    dst[a>0]=PAL[a[a>0]]
    return c
def label(a,s):
    for j,k in enumerate(s):
        for i,b in enumerate(bin(65536+[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,4772][int(k) if k!='/' else 10])[-15:]):
            if b=='1':a[2+i//3,2+4*j+i%3]=20
if step=='reference':
    pic=np.full((90+8*57,544,3),171,np.uint8)
    for j,(t,f) in enumerate(items):
        c=old(t,f)
        if j<5:
            x,y=j*94,0
            p=L.u(L.u(B+t)+4)
            print(t,struct.unpack_from('<9i',L.d,L.u(p+24)))
        else:
            x,y=(j-5)%8*68,90+57*((j-5)//8)
            c=c[:57,12:80]
        label(c,str(t)+'/'+str(f))
        pic[y:y+len(c),x:x+c.shape[1]]=c
    K.png(D+'original.png',pic.shape[1]*6,len(pic)*6,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

from math import sin,cos,pi
S=sin(math.radians(50))
C=cos(math.radians(50))
Y=13.5
def project(pt):
    x,y,z=pt
    return np.array([x,Y-y*S-z*C])
if step!='check':
    from common import *
    from hdpack import load,Pack
    from vehicles import place
    V=Vector
CW,CH,AX,AY=104,104,50,48
joints={1:[],2:[]}

def model(base=False,stage=3,phase=0,d=8):
    rng=np.random.default_rng(61)
    blue=material('chipped cobalt',(.01,.059,.245),.59,.29,.54,8)
    trim=material('enamel',(.024,.143,.49),.5,.26,.41,7)
    iron=material('blackened steel',(.072,.067,.062),.55,.42,.46,9)
    grey=material('cast steel',(.144,.137,.13),.55,.38,.38,9)
    edge=material('machined',(.26,.248,.23),.52,.49,.36)
    hole=material('bore',(.009,.007,.006))
    skin=material('hide',(.12,.047,.019),.81,0,.68)
    cord=material('sinew',(.39,.206,.08))
    tooth=material('bone',(.46,.335,.2))
    copper=material('copper',(.355,.136,.061),.49,.48,.34,5)
    rust=material('flaking',(.235,.075,.023),.79,.23,.65)
    batch={}
    T=Matrix.Identity(3)
    def loft(loops,m,b=.12):
        verts,faces=batch.setdefault((m,b),([],[]))
        n=len(loops[0])
        k=len(verts)
        for ring in loops:
            for p in ring:
                v=T @ V(p)
                if v.z>34.5:
                    if v.y<0: v.y*=.95
                    else:
                        # Foreshorten only along camera depth after yaw.
                        depth=v.x*sin(-pi*d/8)+v.y*cos(-pi*d/8)
                        v.x-=.195*depth*sin(-pi*d/8)
                        v.y-=.195*depth*cos(-pi*d/8)
                if base and v.y<0: v.y*=.80
                verts.append(v*PX)
        faces.append(tuple(reversed(range(k,k+n))))
        for _ in loops[1:]:
            for i in range(n):
                a,c=k+i,k+(i+1)%n
                faces.append((a,c,c+n,a+n))
            k+=n
        faces.append(tuple(range(k,k+n)))
    def box(x,y,z,w,l,h,m,b=.2):
        loft([[(x+i*w/2,y+j*l/2,t) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for t in (z,z+h)],m,b)
    def rod(a,c,r,m,n=12,b=.08):
        a,c=V(a),V(c)
        R=(c-a).to_track_quat('Z','Y').to_matrix()
        dirs=[R @ V((cos(i*2*pi/n),sin(i*2*pi/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)
    def drum(z,h,r,m):
        rod((0,0,z),(0,0,z+h),r,m,48)
    def chip(x,y,z,m,r):
        rod((x,y,z-.15),(x+.2,y,z+.09),r,m,5,0)
    def finish():
        for (m,b),(v,f) in batch.items():
            o=mesh_object(m.name,v,f,m,False)
            if b:
                mod=o.modifiers.new('rounded corners','BEVEL')
                mod.width,mod.segments,mod.harden_normals=b*PX,2,True

    if base:
        stretch=Matrix.Diagonal((1,.95,1))
        T=stretch
        drum(0,2.6,23,iron)
        drum(2.5,11.6,(23,16),iron)
        # Segmented skirt, with alternating stitched hide splints.
        for j in range(16):
            T=stretch @ Matrix.Rotation(j*pi/8,3,'Z')
            def panel(r,z,a):
                return [(s*q*sin(a),-q*cos(a),z) for s,q in ((-1,r),(1,r),(1,r-2),(-1,r-2))]
            loft([panel(24,2,.191),panel(17.2,14,.191)],blue if j%4 else trim,.23)
            for i in range(9):
                z=rng.choice([2.8,12.8])+rng.normal(0,.55)
                x=rng.uniform(-3,3)
                y=-(24-(z-2)*.566)*.982
                rod((x,y+.4,z),(x,y-.12,z+.1),rng.uniform(.23,.73),[iron,rust,grey][i%3],5,0)
            if j%4==2:
                loft([panel(24.7,1.5,.078),panel(17.9,14,.093)],skin)
                for s in [-1,1]:
                    rod((-s,-22.7,5.7),(s,-20.4,9.9),.24,cord)
            for z in [3.4,12.3]:
                y=-24.6+(z-2)*.566
                rod((0,y+1.6,z-.5),(0,y,z+.2),.61,grey,6)
            if j%4==0:
                loft([[(-4,-32,0),(4,-32,0),(6,-19,0),(-6,-19,0)],
                      [(-3.4,-30,3.2),(3.4,-30,3.2),(4.6,-17,12),(-4.6,-17,12)]],trim,.4)
                for s in (-1,1):
                    rod((s*2.5,-28,4.1),(s*2.5,-28.4,5),.58,iron,6)
                    for i in range(6):
                        y=rng.uniform(-29,-21)
                        chip(s*rng.uniform(2.4,3.4),y,3.2+(y+30)*.677,rust if i%3 else grey,.52)
        T=stretch
        drum(13.7,2.3,17.1,grey)
        drum(15.9,.1,15,iron)
        drum(15.95,.05,11,hole)
        drum(16,.08,14.6,blue)
        drum(16.08,.35,3.8,iron)
        for i in range(24):
            x,y=16*cos(i*pi/12),16*sin(i*pi/12)
            rod((x,y,15.8),(x,y,16.4),.55,edge,6)
        rod((-6,-18,13),(6,-18,13),.35,cord)
        for x in [-3,0,3]:
            rod((x,-18,13),(x,-20,11.2),(1,1.38),tooth)
            rod((x,-20,11.2),(x*.87,-23,8-.8*(x==0)),(1.38,.12),tooth)
            rod((x,-19,12.3),(x,-19.6,11.8),1.42,skin)
        finish()
        return

    # Foreshortening of the original rotating disc and barrel assembly.
    drum(16,1.8,17.65,skin)
    drum(17.7,3.5,(17.4,16.7),blue)
    drum(21,.54,16.75,iron)
    drum(21.45,.4,16.1,blue)
    for i in range(24):
        T=Matrix.Rotation(i*pi/12,3,'Z')
        rod((0,-15.2,21.6),(0,-15.2,22.1),.5,grey,6)
        for j in range(2):
            chip(rng.uniform(-1.5,1.5),-rng.uniform(13,16),21.86,rust if j else iron,rng.uniform(.23,.62))
    T=Matrix.Identity(3)
    for s in [-1,1]:
        box(s*16.5,0,17,3.2,13,5,iron)
        for y in [-4,0,4]:
            p=[(s*x,y,z) for x,z in [(16,19),(19.6,20),(20.5,23),(20,26),(17.8,28),(11,29)]]
            for a,c in zip(p,p[1:]):
                v=(V(c)-V(a)).normalized()*.22
                rod(V(a)-v,V(c)+v,1.01,copper)
            rod((s*16,y,19),(s*18.8,y,19.7),1.45,grey,8)
            rod((s*10,y,29),(s*13,y,28.8),1.4,edge,8)
            if stage in (1,2) and y==-4:
                joints[stage].append(p[2 if s==1 else 4])
    if stage==1:
        finish()
        return
    drum(21.8,5,10,iron)
    drum(23,1,10.6,grey)
    box(0,-4,25,15,29,9,grey,.85)
    for s in [-1,1]:
        box(s*9,0,25,4.6,14,8,grey,.55)
        box(s*9,0,32.8,4.3,12,.7,iron)
        for y in range(-4,6,2):
            box(s*9,y,33.4,3.6,.94,.65,grey)
        rod((s*6,-7,30),(s*8,-7,30),2.8,iron)
        rod((s*7.8,-7,30),(s*8.6,-7,30),1.5,edge,6)
    box(0,-16,27,12,20,12,iron,1)
    box(0,-22,36,10,11.4,4,grey,.65)
    box(0,-22,40,7.4,10,2,trim,.45)
    for s in [-1,1]:
        box(s*4,-22,39.5,2,10,3,copper,.4)
        for y in [-25,-19]:
            chip(s*4,y,42.55,iron,.56)
    for y in [-13,-11,-9]:
        box(0,y,38.8,8,1,1,grey)
    for y,l,r,m in [(-8,11,8.8,grey),(-6,1.4,9.2,iron),(2,4.5,7,trim),(6,1,6.6,iron)]:
        rod((0,y,42),(0,y+l,42),r,m,28,.21)
    if stage==2:
        joints[2].append((0,-4,50.8))
        rod((0,6,42),(0,11,42),5.9,grey,18)
        finish()
        return
    # Five tubes, one pitch in four frames. Cuffs and studs spin with the cluster.
    angle=phase*pi/10
    rod((0,6,42),(0,26,42),1.9,iron)
    for i in range(5):
        a=i*2*pi/5+angle
        x,z=3.91*cos(a),42+3.91*sin(a)
        for y,l,r,m in [(6,21.6,2.04,grey),(25.9,1.75,2.17,edge),(27.64,.13,1.58,hole)]:
            rod((x,y,z),(x,y+l,z),r,m,16)
        for y in [13,23]:
            rod((6*cos(a),y,42+6*sin(a)),(7*cos(a),y,42+7*sin(a)),.5,edge,6)
    for y in [13,23]:
        rod((0,y-1.25,42),(0,y+1.25,42),6.72,blue,32,.18)
        rod((0,y-1.25,42),(0,y-.84,42),6.79,trim,32)
    finish()

def run():
    sc=reset()
    short_shadows()
    preview=step=='preview'
    def put(fn,d,col,row=0):
        place(fn,[(-pi*d/8,ground(CW*col+AX,CH*row+AY+Y))])
    if step in ('base','preview'):
        put(lambda:model(True),0,0)
        for k in [1,2]:
            put(lambda:model(stage=k),8,k)
        if preview:
            for i,d in enumerate([0,2,4,6,8]):
                put(lambda:model(True),0,i+3)
                put(lambda:model(d=d),d,i+3)
        w,h=(8 if preview else 3)*CW,CH
        # Catch shadows on the foundation only.
        mesh_object('sand',[(-5,-20,0),(9,-20,0),(9,5,0),(-5,5,0)],[(0,1,2,3)]).is_shadow_catcher=True
        if not preview:
            with open(HD+'.fx','w') as file:
                for stage,points in joints.items():
                    for x,y,z in points:
                        X,Q=project((-x,-y*(.95 if z>34.5 else 1),z))
                        print('weld',round(X),round(Q),stage,file=file)
    else:
        for f in range(4):
            for d in range(16):
                place(lambda:model(phase=f,d=d),[(-pi*d/8,ground(68*d+34,64*f+40+Y))])
        w,h=16*68,4*64
    camera(sc,w,h,4)
    render(sc,NAME+'_'+step+'.png',5 if preview else (9 if step=="render" else 12),True)
if step in ('preview','render','base'):
    run()
    sys.exit()

def pack():
    def read(n):
        return load(PATH+n+'.png',vivid=1.14,contrast=1.13,blue=1.35)
    gun=read("render").reshape(4,256,16,272,5)
    gun=np.pad(gun,((0,0),(32,128),(0,0),(64,80),(0,0))).reshape(4*416,16*416,5)
    building=read('base')
    def cell(a,i,j=0):
        return a[j*4*CH:(j+1)*4*CH,i*4*CW:(i+1)*4*CW].copy()
    def over(dst,src):
        q=src[...,3:4]/255
        dst[...,:4]=np.minimum(255,np.rint(dst[...,:4]*(1-q)+src[...,:4]))
        dst[...,4:]=np.rint(dst[...,4:]*(1-q)+src[...,4:]*q)
    y,x=np.mgrid[:4*CH,:4*CW]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(61)
    grain=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    grit=rng.normal(size=x.shape)
    r=np.hypot((x-2)/41,(y-21)/25)
    dirt=np.clip((1-r+.047*grain+.041*grit)*5,0,.92)*np.clip((1.1-r)*10,0,1)
    soil=np.clip(np.array([44,91,145])+(grit*9+grain*10+7*np.sin(.47*x+.37*y))[...,None],0,255)
    floor=cell(building,0)
    floor[floor[...,3]<12]=0
    floor[(x>42)|(x<-37)|(y>39)|(y<-14)]=0
    p=Pack()
    for t,f in items:
        if t==1052:
            a=floor.copy()
            a[a[...,3]<200]=0
            over(a,cell(gun,8))
            a[...,:4]=np.rint(a[...,:4]*.5)
        elif t in bases:
            a=floor.copy()
            if t in (960,964):
                over(a,cell(building,bases.index(t)))
            q=dirt*(1-a[...,3]/255)
            a[...,:3]=np.rint(a[...,:3]+q[...,None]*soil)
            a[...,3]=np.rint(a[...,3]+255*q)
        else:
            a=cell(gun,(t-700)//4,f)
        p.add(NAME,61,t,(t-700)//4 if t<764 else 8,f,a,0,0,(CW,CH),(AX,AY))
    assert len(p.found)==68
    p.save(NAME)
if step=='pack':
    pack()

def check():
    import subprocess
    data=open(HD+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,68)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    sprites={frame(t,f)[3] for t,f in items}
    assert sprites=={i for i,k in L.h.items() if k==b'TRPS' and B<i<L.tab('MOBD')[62]}
    assert frame(956,0)[3]==frame(924,0)[3]
    for t in bases+list(range(700,828,4)):
        count=4 if 700<=t<764 else 1
        a=L.u(B+t)+4
        assert all(a+4*f in L.ptr for f in range(count))
        assert a+4*count not in L.ptr
    for d in range(16):
        assert frame(764+4*d,0)[3]==frame(700+4*d,0)[3]
    p=L.u(L.u(B+924)+4)
    a=L.u(p+24)
    offset=np.zeros(2)
    while L.u(a)!=0xffffffff:
        if L.u(a)==0: offset=np.array(struct.unpack_from('<ii',L.d,a+4))/256
        a+=16
    for d in range(16):
        rot=-d*pi/8
        # Project the centres of the mating circular rims in the common camera.
        def centre(r,angle):
            angles=angle+np.arange(48)*pi/24
            return np.mean([project((r*cos(a),r*sin(a),16)) for a in angles],axis=0)
        hub=centre(17.1,0)
        seat=centre(17.65,rot)+offset
        print("bearing",d,"error",round(float(np.linalg.norm(seat-hub)),4))
        assert np.linalg.norm(seat-hub)<1
    used=set()
    def bbox(mask):
        y,x=np.nonzero(mask)
        return np.array([min(x),min(y),max(x)+1,max(y)+1])
    def get(t,f):
        ox,oy,raw,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        key=v,w,h,L.u(im+4)&1
        x,y,px,m=records[key]
        if key not in used:
            a=raw>0
            if t in bases and t!=1052:
                # Omit the ochre dirt palette and sparse brown flecks below the foot.
                a &= (raw<=180)&(np.arange(h)[:,None]-oy<32)
            b=bbox(a)
            q=bbox(px[...,3]>(64 if t==1052 else 244))/4+[x/4,y/4]*2
            diff=q-b
            if max(abs(diff))>2: print('bbox',t,f,diff)
            if t==1052:
                assert px[...,3].max()==128
            assert m.max()==255
            used.add(key)
        return x-ox*4,y-oy*4,px,m
    def tile(layers,orig=False,red=False):
        out=np.full((360,376,3),(214,177,122),np.uint8)
        for t,f in layers:
            if orig:
                ox,oy,a,_=frame(t,f)
                a=a.repeat(4,0).repeat(4,1)
                dst=out[152-oy*4:152-oy*4+len(a),184-ox*4:184-ox*4+a.shape[1]]
                dst[a>0]=PAL[a[a>0]]
                continue
            x,y,px,m=get(t,f)
            rgb=px[...,2::-1].astype(int)
            alpha=px[...,3:].astype(int)
            if red:
                lum=rgb@np.array([2,3,1])
                target=np.minimum(alpha,lum[...,None]*PAL[26]//(PAL[10].astype(int)@[2,3,1]))
                rgb+=np.trunc((target-rgb)*m/255).astype(int)
            x+=184
            y+=152
            dst=out[y:y+len(px),x:x+px.shape[1]]
            h,w=dst.shape[:2]
            dst[:]=np.minimum(255,rgb[:h,:w]+dst*(1-alpha[:h,:w]/255))
            if t in (960,964):
                for l in open(HD+'.fx'):
                    _,u,v,s=l.split()
                    if int(s)==bases.index(t):
                        X,Q=184+int(u)*4,152+int(v)*4
                        out[Q-2:Q+2,X-9:X+10]=(255,251,0)
                        out[Q-9:Q+10,X-2:X+2]=(255,251,0)
        return out
    def size(img,w,h):
        # Area resampling of the 4x contact sheet.
        def axis(a,n):
            x=np.arange(n+1)*len(a)/n
            i=np.minimum(x.astype(int),len(a)-1)
            s=np.concatenate([np.zeros_like(a[:1]),a.cumsum(0)])
            return np.diff(s[i]+a[i]*(x-i)[:,None,None],axis=0)*n/len(a)
        return axis(axis(img,h).transpose(1,0,2),w).transpose(1,0,2).clip(0,255).astype(np.uint8)
    canvas=np.full((1570,1584,3),(200,156,104),np.uint8)
    for j,t in enumerate([956,960,964,1052]):
        for side in range(2):
            x=(2*j+side)*198
            canvas[:180,x:x+188]=size(tile([(t,0)],not side),188,180)
    for j,k in enumerate(items[5:]):
        for side in range(2):
            x,y=(j%8*2+side)*99,186+j//8*89
            canvas[y:y+84,x:x+96]=size(tile([k],not side)[8:232,56:312],96,84)
    for j,d in enumerate(list(range(16))+[6,6]):
        x,y=j%6*264,900+j//6*222
        canvas[y:y+216,x:x+252]=size(tile([(924,0),(700+4*d,0)],red=j==17)[:344],252,216)
    assert used==set(records)
    print(len(used),"unique images checked, including all mirrored directions")
    K.png(PATH+'check.png',1584,1570,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',D+'check.jpg'],check=True)
if step=='check':
    check()
