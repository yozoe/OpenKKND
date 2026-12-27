"""Survivor cannon tower. Python: reference/check. Queued Blender: preview/render."""
import os, sys, struct, subprocess, math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='cannon_tower'
D=K.R+'art/design/'+NAME+'/'
OUTFILE=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[12]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
STEP=sys.argv[-1]
# 828 slot 8 finished, 956 slot 8 placement, 892 slots 0..2 building.
# 764 has no pictures. 636 firing frame 2 is also 700 idle.
BASE=[(t,0) for t in (892,896,900,860,988)]
HEAD=[(636+4*d,f) for d in range(16) for f in range(3)]
ALL=BASE+HEAD

def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    x,y=struct.unpack_from('<ii',L.d,p)
    i=L.u(p+12)
    w,h,a,m,_=L.sprite(i)
    return x,y,np.frombuffer(a,np.uint8).reshape(h,w),(*K.raw_hash(L,i),m&1)

def label(pic,x,y,s):
    for c in s:
        v=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,448][int(c) if c!='-' else 10]
        pic[y:y+10,x:x+6][((v>>np.arange(14,-1,-1))&1).reshape(5,3).repeat(2,0).repeat(2,1)>0]=24
        x+=8

if STEP=='reference':
    pic=np.full((370,360,3),170,np.uint8)
    labels=[]
    for j,(t,f) in enumerate(ALL):
        x,y,a,key=frame(t,f)
        cx,cy=(36+j*72,31) if j<5 else (30+(j-5)%6*60,68+(j-5)//6*38+16)
        h,w=a.shape
        dst=pic[cy-h//2:cy-h//2+h,cx-w//2:cx-w//2+w]
        dst[a>0]=PAL[a[a>0]]
        labels.append((cx*6-24,(0 if j<5 else 64+(j-5)//6*38)*6,t,f))
    pic=pic.repeat(6,0).repeat(6,1)
    for x,y,t,f in labels:label(pic,x,y,str(t)+'-'+str(f))
    K.png(D+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

def attachment():
    p=L.u(L.u(B+860)+4)
    a=L.u(p+24)
    while L.u(a)!=0:
        assert L.u(a)!=0xffffffff
        a+=16
    return np.array(struct.unpack_from('<ii',L.d,a+4))/256

def bounds(a):
    y,x=np.nonzero(a)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])

if STEP!='check':
    from common import *
    from hdpack import Pack,load
    from math import sin,cos,pi

W,H,X,Y=88,76,44,37
floor=11
bearing_height=43.5
fx=[]
def paint():
    global blue,trim,edge,metal,black,rust,brass,dust,steel,hot,fire
    blue=material('cobalt',(.009,.055,.227),.54,.32,.49,8)
    trim=material('blue edges',(.035,.19,.56),.5,.28,.4)
    edge=material('rib',(.055,.32,.74),.49,.27)
    metal=material('iron',(.119,.11,.099),.56,.46,.42)
    steel=material('machined',(.235,.212,.19),.5,.48,.35)
    black=material('oil',(.017,.014,.012),.48)
    rust=material('oxide',(.18,.054,.022),.82,.24,.64)
    brass=material('bronze',(.285,.13,.058),.54,.36,.43)
    dust=material('grime',(.172,.102,.056),.87)
    hot=material('core',(1,.8,.25))
    fire=material('flare',(1,.25,.01))
    for m,c in [(hot,(1,.78,.08,1)),(fire,(1,.185,.007,1))]:
        nt=m.node_tree
        emission=nt.nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=c
        nt.links.new(emission.outputs[0],nt.nodes['Material Output'].inputs['Surface'])

def loft(rings,m,b=.14):
    n=len(rings[0])
    vs=[pos+T@Vector(p)*PX for r in rings for p in r]
    faces=[tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))]
    for j in range(0,len(vs)-n,n):
        for i in range(n):
            a=j+i
            c=j+(i+1)%n
            faces.append((a,c,c+n,a+n))
    o=mesh_object(m.name,vs,faces,m,False)
    if b:
        mod=o.modifiers.new('rolled edges','BEVEL')
        mod.width=b*PX
        mod.segments=2
        mod.harden_normals=True
    return o

def slab(levels,m,b=.15):
    rings=[]
    for x,y,z,w,h,c in levels:
        u,v=w/2,h/2
        rings.append([(x+i,y+j,z) for i,j in [(-u+c,-v),(u-c,-v),(u,-v+c),(u,v-c),(u-c,v),(-u+c,v),(-u,v-c),(-u,-v+c)]])
    loft(rings,m,b)

def box(x,y,z,w,h,l,m,b=.1):
    slab([(x,y,z+i*l/2,w,h,min(w,h)*.14) for i in (-1,1)],m,b)

def pipe(x,y,z,r,length,m,axis=2,b=.08,n=16):
    rings=[]
    for side in (-1,1):
        ring=[]
        for i in range(n):
            a=i*2*pi/n
            v=[x,y,z]
            v[axis]+=side*length/2
            v[(axis+1)%3]+=r*cos(a)
            v[(axis+2)%3]+=r*sin(a)
            ring.append(v)
        rings.append(ring)
    loft(rings,m,b)

def base(k):
    rng=np.random.default_rng(12)
    def joint(x,y,z):
        p=T@Vector((x,y,z))
        fx.append((p.x,floor-p.y*SE-p.z*CE,k))
    def level(z,s=0):
        return (0,0,z,23.6-.19*z+s,21-.168*z+s,5-.037*z)
    slab([level(.2),level(3.2)],metal)
    slab([level(3),level(30)],blue,.28)
    slab([level(30),level(30.6)],black)
    slab([level(30.45,.45),level(40.6,.45)],blue,.24)
    for i in (-1,1):
        for z in (5,28,32,39):
            pipe(i*(5.9-z*.05),-10.55+.084*z,z,.42,.45,steel,1,n=8)
    # Forward rib follows the taper of the skirt.
    def rib(z):
        return (-5.5+.048*z,-10.9+.084*z,z,2.1,1.8,.35)
    slab([rib(1),rib(40.5)],trim,.23)
    for z in [4,15,28,38]:
        x,y=rib(z)[:2]
        pipe(x,y-.92,z,.65,.35,rust,1)
        pipe(x,y-1.13,z,.43,.25,steel,1,n=6)
    for i in range(48):
        z=rng.uniform(2,40)
        x=(-6.75+.057*z)*rng.choice([-1,1])
        box(x,-10.52+.084*z,z,rng.uniform(.22,1.05),.19,rng.uniform(.22,1.5),
            rng.choice([metal,rust,steel] if z>6 else [dust,rust]),.02)
    if k:
        pipe(0,0,41,7,1.2,black)
        pipe(0,0,42,6.8,1.6,steel)
        pipe(0,0,43,5.7,1,metal)
        pipe(0,0,bearing_height-.125,4.4,.25,black)
        for j in range(12):
            a=j*pi/6
            pipe(6.13*cos(a),6.13*sin(a),42.86,.39,.32,brass,n=8)
        if k==1:
            joint(0,-6.8,42)
            joint(*rib(15)[:2],15)
            joint(4,-8,30)
    if k>=2:
        for i in [-1,1]:
            y=-3 if i==1 else 2
            foot=-13 if i<0 else 12
            slab([(foot,y,.2,7,8,1.3),(foot,y,3,7,8,1.3)],metal)
            slab([(foot,y,3,7,8,1.3),(12*i,y,10,6,7,1),(10*i,y,15,4,6,.8)],blue)
            pipe(foot,y-3.85,6,.92,.6,black,1)
            pipe(foot,y-4.2,6,.61,.33,brass,1,n=6)
            if k==2:joint(foot,y-4.2,6)
        if k==2:joint(-4,-9,30)
    if k>=3:
        for m,w,y,z in [(black,7.4,-10.95,3),(metal,6.5,-11.28,4)]:
            slab([(2.65,y+.084*q,q,w-d,1.15,.28) for q,d in [(z,0),(22,0),(25,2.7)]],m)
        for x in [.45,4.8]:
            for z in [6,19]:
                pipe(x,-11.93+.084*z,z,.48,.49,steel,1,n=6)
        box(1,-11.3,11,1,1,3,steel)
        for z in [15,16.5,18]:
            box(2.6,-11.94+.084*z,z,3,.35,.58,black)
        box(-5.2,-11.8,9,4,2.4,3.2,edge)

def head(f):
    # Low, bevelled mantlet and paired armoured cheeks.
    pipe(0,0,.2,7,1.6,black)
    slab([(0,-2,.1,17,20,4),(0,-2,1.4,19.6,22,5),(0,-2,4.3,19,21.4,5),
          (0,-2,6.6,15,17.8,4)],blue,.29)
    box(0,-6.2,6.7,9,6,.64,trim,.19)
    box(0,-6.2,7.05,7.8,5,.32,blue)
    box(0,5,4,10.5,10,4.5,black)
    box(0,5,5.9,9.6,9,1,metal)
    box(0,1,6.9,11,4,.85,trim)
    for i in [-1,1]:
        slab([(7*i,4,1,5.7,12,1),(6.9*i,3.7,4,5.6,12,1.4),
              (6*i,1.8,6.65,4,9,1)],blue,.24)
        for y in (-8,-4,1):
            pipe((4.35 if y==1 else 3.3)*i,y,7.27,.41,.31,steel,n=8)
        box(9.44*i,-2,3,1,9,2.8,trim)
        for y in (-5,-3,-1,1):
            box(9.95*i,y,3,.28,.95,1.8,black)
        rng=np.random.default_rng(80+i)
        for j in range(12):
            x,y=(rng.uniform(5,7.3)*i,rng.uniform(-2,5)) if j<6 else (rng.uniform(-4,4),-8.64)
            box(x,y,6.66 if j<6 else 7.22,rng.uniform(.31,1),.46,.13,[rust,metal,steel][j%3],.02)
        x=i*2.65
        for y,r,l,m in [(10,2.62,4,metal),(14,2.36,6,brass),(12,2.5,.6,rust),
                        (16.6,2.5,.87,steel),(18,1.94,3,metal),(22.8,1.58,9,steel),
                        (26.6,1.9,2.1,metal),(27.62,1.94,.42,steel),(27.86,1.34,.16,black)]:
            pipe(x,y,2.5,r,l,m,1)
        if f<2:
            length=[9.5,5][f]
            for j in range(6):
                a=j*pi/3
                r=(2.45 if f==0 else 1.55)
                def ring(y,s,off):
                    return [(x+off*cos(a)+s*sin(k*pi/4),y,2.5+off*sin(a)+s*cos(k*pi/4)) for k in range(8)]
                loft([ring(27.85,.88,0),ring(28+length*.36,r*.61,r*.52),
                      ring(28+length*(1 if j==0 else .67+.14*sin(j)),.04,r*(.2 if j==0 else 1.15))],
                     hot if j==0 else fire,0)

def scene(preview):
    global pos,T
    sc=reset()
    short_shadows()
    paint()
    items=BASE[:4]+(HEAD[6:7]+HEAD[14:15]+HEAD[26:27]+HEAD[32:33] if preview else HEAD)
    for col,(t,f) in enumerate(items):
        pos=ground(col%13*W+X,col//13*H+Y+(floor if col<4 else 0))
        if col<4:
            T=Matrix.Diagonal((.975,.93,.905 if col==0 else 1)) @ Matrix.Rotation(math.radians(12),3,'Z')
            base(col)
            continue
        d=(t-636)//4
        a=d*pi/8
        # The source foreshortens depth more than the standard 50 degree camera.
        dx,dy=[(0,18),(8.1,17),(16.65,15.7),(26.2,9.6),(28,0),
               (26.2,-10.5),(16.65,-15.7),(9,-17),(0,-18.65)][min(d,16-d)]
        T=Matrix(((cos(a),dx*(1 if d<=8 else -1)/28,0),
                  (-sin(a)*.77,dy/(28*SE),0),(0,0,.71 if min(d,16-d) in (3,5) else .92)))
        head(f)
    w=min(13,len(items))*W
    mesh_object('floor',[(-4,-9.8,0),(4*W*PX,-9.8,0),(4*W*PX,15,0),(-4,15,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,H if preview else 4*H,3 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 10,transparent=True)

if STEP=='preview':
    scene(True)

if STEP=='render':
    scene(False)
    with open(HD+'.fx','w') as out:
        for x,y,k in fx:
            print('weld %.2f %.2f %d'%(x,y,k),file=out)

def pack():
    sheet=load(OUTFILE+'render.png',vivid=1.24,contrast=1.19,blue=1.48)
    def cell(j):
        y,x=j//13*4*H,j%13*4*W
        return sheet[y:y+4*H,x:x+4*W]
    y,x=np.mgrid[:4*H,:4*W]/4
    y-=Y
    x-=X
    for j in range(4):
        c=cell(j)
        fade=np.clip(np.minimum.reduce([x+23,27-x,27-y,y+26])/4,0,1)
        # Fade the end of the cast shadow beyond the feet.
        fade[c[:,:,3]<205]*=np.clip((22-np.hypot(x,y-11))/6,0,1)[c[:,:,3]<205]
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
    # Composite the placement ghost before adding ground. Keep alpha uniform.
    ghost=cell(3).copy()
    gun=np.roll(cell(4+3*10+2),tuple(np.rint(attachment()[::-1]*4).astype(int)),axis=(0,1))
    ghost[gun[:,:,3]>120]=gun[gun[:,:,3]>120]
    ghost[ghost[:,:,3]<205]=0
    ghost[:,:,:4]=np.rint(ghost[:,:,:4]*.5)
    c=cell(3)
    rng=np.random.default_rng(12)
    grain=rng.normal(size=x.shape)
    clods=rng.normal(size=(H,W)).repeat(4,0).repeat(4,1)
    r=np.hypot(x/26,(y-16)/15)
    dirt=np.clip((1-r+.06*clods+.04*grain)*3.3,0,.94)
    dirt*=np.clip((1.12-r)*5,0,1)
    earth=np.clip([48,91,139]+(grain*9+clods*11+7*np.sin(x*.7+y*.4))[...,None],0,255)
    a=dirt*(1-c[:,:,3]/255)
    c[:,:,:3]=np.rint(c[:,:,:3]+earth*a[...,None])
    c[:,:,3]=np.rint(c[:,:,3]+a*255)
    p=Pack()
    for j,(t,f) in enumerate(BASE[:4]+HEAD):
        p.add(NAME,12,t,8 if t==860 else (t-892)//4 if t>=892 else (t-636)//4,
              f,sheet,j%13,j//13,(W,H),(X,Y))
    p.add(NAME,12,988,8,0,ghost,0,0,(W,H),(X,Y))
    p.save(NAME)

if STEP in ('pack','render'):
    pack()

def check():
    data=open(HD+'.hds','rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,53)
    rec={}
    for i in range(53):
        h,w,v,m,x,y,c,r,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,r*c*4,o).reshape(r,c,4)
        mask=np.frombuffer(data,np.uint8,r*c,o+r*c*4).reshape(r,c)
        rec[w,v,h,m]=x,y,px,mask
    assert set(rec)=={frame(*q)[3] for q in ALL}
    assert not any(B+764+4*d in L.ptr for d in range(16))
    assert len([i for i,k in L.h.items() if B<i<L.tab('MOBD')[13] and k==b'TRPS'])==53
    for d in range(16):
        assert frame(700+4*d,0)[3]==frame(636+4*d,2)[3]
        delta=np.linalg.norm(attachment()-[0,floor-bearing_height*math.cos(math.radians(50))])
        print('direction',d,'bearing error %.3f'%delta)
        assert delta<1
    welds=[line.split() for line in open(HD+'.fx')]
    def tile(q,old=False,assembled=False,red=False):
        t,f=q
        w,h=(264,312) if assembled else (264,216) if t<764 else (320,320)
        a=np.full((h,w,3),(207,171,118),np.uint8)
        ox,oy=w//2,h//2
        if assembled:oy+=12
        elif t<764:
            x,y,p,_=frame(t,f)
            ox+=4*x-2*p.shape[1]
            oy+=4*y-2*p.shape[0]
        for s in ([(860,0),q] if assembled else [q]):
            x,y,p,key=frame(*s)
            sx,sy=ox-4*x,oy-4*y
            if assembled and s==q:
                dx,dy=attachment()
                sx+=int(dx*4)
                sy+=int(dy*4)
            if old:
                z=p.repeat(4,0).repeat(4,1)
                dst=a[sy:sy+len(z),sx:sx+z.shape[1]]
                dst[z>0]=PAL[z[z>0]]
                continue
            i,j,c,mask=rec[key]
            if not assembled:
                # Omit scattered ochre pixels and the translucent dirt/shadow fringe.
                src=bounds((p>0)&((p<128)|((p>=159)&(p<=167))) if t==860 else p>0)
                dest=(bounds(c[:,:,3]>(100 if t==988 else 253 if t==860 else 243))+[i,j,i,j])/4
                if np.max(abs(src-dest))>2:print('bbox',q,src,dest)
                assert ((mask>128)&(c[:,:,3]>100)).any()
                if t==988:
                    assert 126<=c[:,:,3].max()<=128
            rgb=c[:,:,2::-1].astype(int)
            alpha=c[:,:,3:].astype(int)
            if red:
                weights=[2,3,1]
                target=np.minimum(alpha,(rgb@weights)[:,:,None]*PAL[26]//(PAL[10]@weights))
                rgb+=np.trunc((target-rgb)*mask[:,:,None]/255).astype(int)
            sx+=i
            sy+=j
            dst=a[sy:sy+len(c),sx:sx+c.shape[1]]
            assert dst.shape==rgb.shape,(q,sx,sy,c.shape)
            dst[:]=np.clip(rgb+dst*(1-alpha/255),0,255)
        if not old and not assembled:
            for kind,x,y,k in welds:
                if t!=892+int(k)*4:continue
                u,v=ox+round(float(x)*4),oy+round(float(y)*4)
                a[v-8:v+9,u-1:u+2]=a[v-1:v+2,u-8:u+9]=(255,70,10)
        return a
    def half(im):
        h,w=im.shape[:2]
        return im.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    pic=np.full((1508,1600,3),(207,171,118),np.uint8)
    for j,q in enumerate(ALL):
        x,y=(320*j,0) if j<5 else ((j-5)%6*264,168+(j-5)//6*108)
        pair=half(np.hstack([tile(q,True),tile(q)]))
        pic[y:y+len(pair),x:x+pair.shape[1]]=pair
        label(pic,x+4,y+3,'%d-%d'%q)
    for d in range(16):
        x,y=d%8*200,1032+d//8*238
        im=tile((636+4*d,2),assembled=True,red=d>=8)
        pic[y:y+468//2,x:x+198]=half(np.repeat(np.repeat(im,3,0),3,1).reshape(468,2,396,2,3).mean((1,3)))
    diag=np.hstack([tile((636+4*d,2),assembled=True) for d in (2,6,10,14)])
    diag=diag.repeat(2,0).repeat(2,1)
    K.png(OUTFILE+'diagonals.png',diag.shape[1],len(diag),diag.tobytes())
    K.png(OUTFILE+'check.png',1600,len(pic),pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',OUTFILE+'check.png','--out',D+'check.jpg'],check=True)

if STEP=='check':
    check()
