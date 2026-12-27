"""Missile crab. Run reference/check with Python, preview, body036, turret, pack via the Blender queue."""
import sys, os, struct, math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME='missile_crab'
DESIGN=Path(K.R)/'art/design'/NAME
PACK=Path(K.R)/'bin/HD/missile_crab.hds'
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE=L.tab('MOBD')[16]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
GUN,IDLE,MOVE=1472,1600,1728

def frame(t,d,f=0):
    return L.u(L.u(BASE+t+4*d)+4+4*f)

def xy(p):
    return np.array(struct.unpack_from('<ii',L.d,p))

def mount(p):
    return xy(L.u(p+24)+4)/256

def original(tile,p,at):
    w,h,b,_,_=L.sprite(L.u(p+12))
    x,y=at-xy(p)
    a=np.frombuffer(b,np.uint8).reshape(h,w)
    tile[y:y+h,x:x+w][a!=0]=PAL[a[a!=0]]

if sys.argv[-1]=='reference':
    a=np.full((8*80,4*124,3),162,np.uint8)
    for j in range(32):
        d=j%16
        p=frame(MOVE,d,0 if j<16 else 4)
        at=np.array([j%4*124+62,j//4*80+40])
        original(a,p,at)
        if j<16: original(a,frame(GUN,d),at+mount(p).round().astype(int))
        print(d,mount(p),len(set(frame(MOVE,d,f) for f in range(9))))
    K.png(str(DESIGN/'original.png'),1488,1920,a.repeat(3,0).repeat(3,1).tobytes())
    sys.exit()

STEP=sys.argv[-1]
if STEP!='check':
    from common import *
    from hdpack import Pack,load
    from vehicles import place
    V=Vector

from math import sin,cos,pi
CELL=(140,120)
ANCHOR=(68,63)
SMALL=(46,44)
CENTER=(22,23)
Z=29.5

def palette():
    global shell,black,blue,light,rust,steel,rim,horn,amber,void
    shell=material('obsidian',(.006,.009,.016),.47,.42,.58,5,.21)
    black=material('joint',(.008,.006,.005),.58,.35,.55)
    blue=material('cobalt',(.004,.092,.43),.42,.36,.55,4,.23)
    light=material('scute edge',(.025,.39,.8),.4,.28,.47,7)
    rust=material('hide',(.087,.037,.019),.62,.15,.64,5)
    steel=material('iron',(.109,.099,.096),.52,.58,.5,5)
    rim=material('edge',(.23,.20,.17),.45,.55,.4)
    horn=material('bone',(.37,.28,.18),.63,.1,.38)
    amber=material('eye',(.65,.24,.006),.22,.35)
    void=material('bore',(.002,.001,.001),.95)
    for m in (blue,light,steel):
        ramp=next(n for n in m.node_tree.nodes if n.type=='VALTORGB').color_ramp
        ramp.elements[0].position=.36
        ramp.elements.new(.34).color=(.07,.037,.021,1)
        ramp.elements.new(.31).color=(.19,.16,.12,1)

# Section loft. Keep the texture in each articulated part's generated coordinates.
def loft(mat,rings,smooth=True):
    n=len(rings[0])
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(len(rings)-1) for j in range(n)]
    faces+=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    return mesh_object(mat.name,[V(p)*PX for ring in rings for p in ring],faces,mat,smooth)

def tube(m,pts,rs,k=1,n=12):
    pts=list(map(V,pts))
    rings=[]
    for i,(p,r) in enumerate(zip(pts,rs)):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if not i: a=t.cross(V((0,0,1) if abs(t.z)<.92 else (1,0,0))).normalized()
        b=t.cross(a).normalized()
        a=b.cross(t)
        rings.append([p+r*(cos(j*2*pi/n)*a+k*sin(j*2*pi/n)*b) for j in range(n)])
    return loft(m,rings)

def oval(m,c,r,turn=0):
    x,y,z=c
    u=V((cos(turn)*r[0],sin(turn)*r[0],0))
    v=V((-sin(turn)*r[1],cos(turn)*r[1],0))
    return loft(m,[[V((x,y,z+r[2]*sin(i*pi/10)))+cos(i*pi/10)*(cos(j*pi/10)*u+sin(j*pi/10)*v)
                    for j in range(20)] for i in range(-5,6)])

def disk(m,z,r,h):
    return tube(m,[(0,0,z+i*h) for i in (0,.13,.87,1)],[r*.95,r,r,r*.95],1,32)

def body():
    oval(black,(0,0,16),(14,12,7))
    # Scalloped mantle profile from the side view and pointed front from the plan.
    rings=[]
    for z,r in [(13,.65),(16,.94),(18,1),(19,.94),(22,1.04),(24,.94),(27,.69),(28,.46)]:
        ring=[]
        for j in range(96):
            a=2*pi*j/96
            scallop=cos(8*a)
            q=r*(1+.047*scallop)
            ring.append((15*q*sin(a),-13*q*cos(a),z-.57*scallop))
        rings.append(ring)
    loft(shell,rings)
    for s in (-1,1):
        for a in (.49,1.48,2.56):
            x,y=11.6*s*sin(a),11*cos(a)
            oval(blue,(x,y,19.7),(7.1,4.6,5),-s*a)
            oval(light,(x*1.24,y*1.24,19.3),(5,1.45,2.65),-s*a)
        for y in (-8,0,8):
            x=s*(12-abs(y)*.36)
            tube(horn,[(x,y,22),(x*1.13,y,25),(x*1.22,y-1,28)],[1.65,1,.07])
        for y in (-6,6):
            x=s*5
            tube(rust,[(x,y*.75,28.9),(x*1.75,y,27),(x*2.45,y*1.3,24),(x*2.8,y*1.35,18)],
                 [1.05]*4,.36)
            oval(rim,(x*1.75,y,27.5),(.6,.6,.4))
        oval(shell,(s*8.8,10.4,22),(2.3,2,2))
        oval(amber,(s*9.2,11.45,22.7),(1.33,1.33,1.33))
        oval(black,(s*9.45,12.4,23),(.6,.52,.72))
        tube(horn,[(s*4,12,15),(s*3,14,14),(s,15,12)],[1.6,1,.1])
    disk(black,Z-2.2,8.8,1.6)
    disk(steel,Z-1,8,1)["bearing"]=True
    for i in range(10):
        oval(rim,(7*cos(i*pi/5),7*sin(i*pi/5),Z),(.52,.52,.37))

def legs(f):
    # Two alternating tripods. Hip, knee and tip define the articulated chain.
    for s in (-1,1):
        for i,(x,y) in enumerate([(24,-18),(28,0),(22,16)]):
            phase=2*pi*f/9+pi*(i+(s<0))
            stride=3.6*cos(phase)
            lift=max(0,sin(phase))*4.4
            hip=V((s*10,(i-1)*6,15))
            knee=V((s*(x*.81),y*.71+stride*.56,16+lift*.64))
            toe=V((s*x,y+stride,.18+lift))
            tube(black,[hip,hip.lerp(knee,.6),knee],[2.7,1.6,2])
            oval(rust,knee,(2,2,1.95))
            chain=[knee,knee.lerp(toe,.25)+V((s*1.5,0,1.8)),knee.lerp(toe,.6)+V((s*1.6,0,1.2)),toe]
            tube(shell,chain,[2.1,2.6,1.83,.12],.78)
            tube(blue,[p+V((s*.82,0,1)) for p in chain[:3]],[1.65,1.87,.2],.69)
            tube(light,[chain[0]+V((s,0,1.5)),chain[1]+V((s*1.6,0,1.8)),chain[2]+V((s,0,1))],[.26,.59,.08])

def arms(f):
    t=(1-cos(2*pi*f/9))*.5
    # Small feeding claw.
    elbow=(-15,18,11)
    tip=(-9,24+t*4,9)
    tube(shell,[(-10,7,16),(-16,15,13),elbow,tip],[2.7,2,1.5,1.8])
    tube(blue,[(-12,9,17),(-16,15,14),elbow],[1.2,1.7,.3])
    for s in (-1,1):
        tube(blue,[tip,(-6,25+t*4+s*2,9),(-1,25+t*4+s,8)],[1.65,1.21,.05])
    # Crusher. The wrist swings forward while the movable finger opens inwards.
    wrist=V((15-3*t,32+11*t,7+5*t))
    elbow=V((19-3*t,21+4*t,10))
    tube(shell,[(10,6,16),(17,14,12),elbow,wrist],[3.1,2.6,2.15,3.8])
    tube(blue,[(11,7,18),(17,14,14),elbow+V((0,0,1.6)),wrist+V((0,0,2))],[1.8,2.1,1.55,2.5])
    for q in (.34,.52):
        p=elbow.lerp(wrist,q)
        tube(rust,[p,p+V((0,1.25,0))],[3.2,3.3])
    def P(x,y,z=0): return wrist+V((-x,y+.22*t*x,z))
    pts=[P(-6,2),P(-4,4),P(2,5),P(7,6),P(13,9),P(20,10),P(26,9),P(33,5)]
    tube(shell,pts,[.8,5.4,8.2,7.1,4.5,3.7,2.2,.1],.81,20)
    tube(blue,[p+V((0,1,1.65)) for p in pts[:-1]]+[pts[-1]],[.2,4.8,7.3,6,3.8,2.6,1.37,.08],.77,20)
    for x in (-3,1,5):
        tube(blue,[P(x+6,0,3),P(x+3,3,6),P(x,7,7),P(x-2,11,5),P(x-4,14,3)],[.4,2,2.2,1.65,.07])
        tube(light,[P(x+6,0,3.7),P(x+3,3,7.6),P(x,7,8.65),P(x-2,11,6.3),P(x-4,14,3)],[.08,.82,1,.62,.06])
    tube(light,[P(8,8,5),P(14,10,4.25),P(21,11,3),P(29,8,1.4)],[.25,1.6,1.1,.1])
    for x in (12,15,18,21,24,27):
        y=4+.16*(x-12)
        tube(rim,[P(x,y+2),P(x+1,y-1)],[1.25,.05])
    def jaw(x,y,z=0): return P(x,y-(x-6)*.42*t,z)
    finger=[jaw(4,0),jaw(11,-1),jaw(20,-1),jaw(26,.5),jaw(30,3)]
    tube(shell,finger,[4.3,2.7,2,1.5,.06])
    tube(blue,[p+V((0,0,z)) for p,z in zip(finger,[2,2,1.65,1,0])],[2,1.5,1,.7,.02])
    for x in (13,17,21,25):
        tube(rim,[jaw(x,.2),jaw(x+1,2.6)],[1,.06])

def box(m,x,y,z,w,l,h,b=.22):
    rings=[[(x+i*w/2,y+j*l/2,z+q*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for q in (-1,1)]
    ob=loft(m,rings,False)
    mod=ob.modifiers.new('worn edges','BEVEL')
    mod.width=b*PX
    mod.segments=2
    mod.material=1
    ob.data.materials.append(rim)

def turret():
    disk(black,0,6,1)
    disk(steel,1,5,1.3)
    box(black,0,0,3,11,8,3)
    for s in (-1,1):
        x=s*3.48
        box(steel,x,0,5,6.4,22,6,.45)
        box(void,x,11,5,5,.35,4.7,.1)
        box(black,x,-11,5,4.9,.34,4.3)
        for y in (-6,4):
            box(rust,x,y,5,6.85,1.8,6.55)
            box(steel,x,y,8.4,2.6,1.65,.5,.14)
        for z in (4,5,6): box(steel,x,-11.25,z,4,.36,.42,.06)
        tube(steel,[(s*5,0,3),(s*7.2,0,3)],[2.1,2.1])
        oval(rim,(s*7.2,0,3),(.42,1,1))

def build(f):
    body()
    legs(f)
    arms(f)

def draw(name,dirs,rows,gun=False,preview=False):
    sc=reset()
    palette()
    (w,h),(x,y)=(SMALL,CENTER) if gun else (CELL,ANCHOR)
    for row,f in enumerate(rows):
        spots=[]
        for col,d in enumerate(dirs):
            a=-d*pi/8
            pos=ground(col*w+x,row*h+y)
            if not gun:
                dx,dy=mount(frame(MOVE,d,f))
                pos+=ground(dx,dy+Z*CE)
            spots.append((a,pos))
        place(turret if gun else lambda:build(f),spots)
        if preview:
            place(turret,[(a,p+V((0,0,Z*PX))) for a,p in spots])
    if not gun:
        W,H=len(dirs)*w*PX,len(rows)*h*PX/SE
        mesh_object('ground',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*w,len(rows)*h,4)
    if not gun:
        sc.view_layers[0].update()
        distances={d:[] for d in dirs}
        for ob in sc.objects:
            if not ob.get("bearing"): continue
            # Project the centre of the actual top ring through the orthographic camera.
            center=sum((ob.matrix_world @ v.co for v in list(ob.data.vertices)[-32:]),V())/32
            x,y,z=sc.camera.matrix_world.inverted() @ center
            sx,sy=x/PX+len(dirs)*w/2,-y/PX+len(rows)*h/2
            col,row=int(sx/w),int(sy/h)
            pt=np.array([sx-col*w-ANCHOR[0],sy-row*h-ANCHOR[1]])
            d=dirs[col]
            distances[d].append(np.linalg.norm(pt-mount(frame(MOVE,d,rows[row]))))
        for d,errors in distances.items():
            print(name,d,'bearing distance %.4f'%max(errors),flush=True)
            assert len(errors)==len(rows) and max(errors)<1
    render(sc,NAME+'_'+name+'.png',5 if preview else (14 if gun else 6),transparent=True)

if STEP=='preview':
    draw(STEP,[0,4,6,8],[0,5],preview=True)
if STEP=='turret':
    draw(STEP,range(16),[0],True)
if STEP.startswith('body'):
    for f in map(int,STEP[4:]):
        for i in range(2): draw('body%d_%d'%(f,i),range(8*i,8*i+8),range(f,f+3))

def pack():
    pack=Pack()
    def sheet(name):
        return load(os.path.join(OUT,NAME+'_'+name+'.png'),vivid=1.15,contrast=1.15,blue=1.65)
    gun=sheet('turret')
    for d in range(16):
        pack.add('gun',16,GUN+4*d,d,0,gun,d,0,SMALL,CENTER)
    for j in (0,3,6):
        for i in range(2):
            a=sheet('body%d_%d'%(j,i))
            for f in range(j,j+3):
                for col in range(8):
                    d=i*8+col
                    pack.add(NAME,16,MOVE+4*d,d,f,a,col,f%3,CELL,ANCHOR)
                    if f==0:
                        assert frame(IDLE,d)==frame(MOVE,d)
                        pack.add(NAME,16,IDLE+4*d,d,0,a,col,0,CELL,ANCHOR)
    pack.save(NAME)

if STEP=='pack': pack()
if STEP=='finish':
    for f in (0,3,6):
        for i in range(2):
            name='body%d_%d'%(f,i)
            draw(name,range(8*i,8*i+8),range(f,f+3))
    pack()

def check():
    import subprocess
    b=PACK.read_bytes()
    magic,v,scale,n,team=struct.unpack_from('<4s4I',b)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for j in range(n):
        rec=struct.unpack_from('<4I4iI',b,20+j*36)
        index[rec[:4]]=rec[4:]
    seen=set()
    def layer(p,at,show=True):
        im=L.u(p+12)
        w,h,key=K.raw_hash(L,im)
        key=(key,w,h,L.u(im+4)&1)
        seen.add(key)
        dx,dy,w,h,o=index[key]
        rgba=np.frombuffer(b,np.uint8,4*w*h,o).reshape(h,w,4)
        mask=np.frombuffer(b,np.uint8,w*h,o+4*w*h).reshape(h,w)
        if not show: return np.mean(mask[rgba[:,:,3]>240])/255
        x,y=at*4-xy(p)*4+[dx,dy]
        dst=tile[y:y+h,x:x+w]
        assert dst.shape[:2]==(h,w)
        dst[:]=np.minimum(255,rgba[:,:,2::-1]+dst*(1-rgba[:,:,3:]/255))
    masks=[]
    for d in range(16):

        for f in range(9):
            p=frame(MOVE,d,f)
            masks.append(layer(p,None,False))
            assert np.array_equal(mount(p),mount(frame(IDLE,d)))
    print('team mask',min(masks),max(masks))
    cases=[(d,IDLE,0,d) for d in range(16)]
    cases+=[(d,MOVE,f,d) for d in (4,7) for f in range(9)]
    cases+=[(2,IDLE,0,8),(14,IDLE,0,4)]
    out=np.zeros((9*344,4*2*368,3),np.uint8)
    for j,(d,t,f,g) in enumerate(cases):
        p=frame(t,d,f)
        pos=np.array(ANCHOR)
        gunpos=pos+mount(p).astype(int)
        sand=(203,171,119) if j%2 else (220,188,140)
        old=np.full((120,140,3),sand,np.uint8)
        original(old,p,pos)
        original(old,frame(GUN,g),gunpos)
        tile=np.full((480,560,3),sand,np.uint8)
        layer(p,pos)
        layer(frame(GUN,g),gunpos)
        pair=[old.repeat(4,0).repeat(4,1),tile]
        y,x=np.where(np.any((pair[0]!=sand)|(pair[1]!=sand),axis=2))
        cx,cy=(x.min()+x.max())//2,(y.min()+y.max())//2
        if t==MOVE:
            cx,cy=(363,230) if d==4 else (303,267)
        for k,a in enumerate(pair):
            left=(j%4*2+k)*368
            top=j//4*344
            out[top:top+344,left:left+368]=a[cy-172:cy+172,cx-184:cx+184]
    assert seen==set(index)
    diagonals=np.vstack([np.hstack([out[r*344:(r+1)*344,(2*c+1)*368:(2*c+2)*368] for c in (2,3)]) for r in (0,1)])
    K.png(str(Path(K.R)/'art/prototype/out/missile_crab_diagonal.png'),1472,1376,
          diagonals.repeat(2,0).repeat(2,1).tobytes())
    path=Path(K.R)/'art/prototype/out/missile_crab_check.png'
    K.png(str(path),out.shape[1],out.shape[0],out.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','97',str(path),'--out',str(DESIGN/'check.jpg')],check=True)
if STEP=='check': check()
