"""Survivors guard tower. Python reference, queued Blender preview/render/pack."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'guard_tower'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[67]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im


def original(canvas,x,y,t,f):
    ox,oy,a,_ = frame(t,f)
    dst = canvas[y-oy:y-oy+len(a),x-ox:x-ox+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]

# Construction 608 repeats its first picture ten times. 612,616 are stages 1,2.
# 576 and 704 are slot 8 of 544 and 672. Turret idle and attack both use 416.
tables = [576,704,608,612,616]+[416+4*d for d in range(16)]
# Verify every TRPS in this MOBD and the actual frame counts, including repeats.
pictures=set()
for table in tables:
    seq=L.u(BASE+table)+4
    frames=[]
    while seq in L.ptr:
        frames.append(L.u(seq))
        seq+=4
    assert len(frames)==(10 if table==608 else 1) and len(set(frames))==1
    pictures.add(L.u(frames[0]+12))
assert pictures=={p for p,k in L.h.items() if k==b'TRPS' and BASE<=p<L.tab('MOBD')[68]}

# Towers lack the vehicle type-0 turret offset. The upper deck is repeated
# in every overlay, relative to the very same sprite origin.
point=L.u(L.u(L.u(BASE+576)+4)+24)
while L.u(point)!=0xffffffff:
    assert L.u(point)!=0
    point+=16

if STEP=='reference':
    pic=np.full((228,260,3),164,np.uint8)
    for i,t in enumerate(tables):
        x,y=(36+49*i,48) if i<5 else (23+65*((i-5)%4),138+32*((i-5)//4))
        original(pic,x,y,t,0)
        ox,oy,a,im=frame(t,0)
        yy,xx=np.where(a)
        print(t,(xx.min()-ox,yy.min()-oy,xx.max()+1-ox,yy.max()+1-oy),L.u(im+4)&1)
    pic=pic.repeat(6,0).repeat(6,1)
    for i,t in enumerate(tables):
        x,y=(52*i+16,91) if i<5 else (65*((i-5)%4)+44,112+32*((i-5)//4))
        for j,c in enumerate(str(t)+('/0' if t!=608 else '/0-9')):
            glyph=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','11244','00700']['0123456789/-'.index(c)]
            for a,v in enumerate(glyph):
                for b in range(3):
                    if int(v)&(4>>b):
                        u,w=y*6+a*3,x*6+j*12+b*3
                        pic[u:u+3,w:w+3]=25
    K.png(DESIGN+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

from common import *
from vehicles import place
from hdpack import Pack,load
from math import pi,sin,cos
V=Vector
W,H,A,B=96,104,44,52
path=OUT+'/guard_tower_'
# Project the four corner lines through the original feet.
basis=Matrix(((20/22,12/21,0,0),(-8/22/SE,15/21/SE,0,0),(0,0,1,0),(0,0,0,1)))
def project(p):
    x,y,z=basis@V(p)
    return -.5+x,12.6-y*SE-z*CE

def build(stage):
    blue=material('blue',(.008,.113,.39),.52,.26,.43,8)
    band=material('cobalt',(.017,.19,.58),.46,.32)
    steel=material('steel',(.156,.145,.137),.52,.45,.38,8)
    iron=material('iron',(.083,.077,.073),.6,.45)
    dark=material('rubber',(.019,.017,.016))
    bag=material('canvas',(.191,.174,.155),.95,0,.32,14,.23)
    seam=material('welt',(.24,.218,.19))
    skin=material('skin',(.48,.168,.068))
    brass=material('brass',(.53,.29,.055),.4,.5)
    rust=material('rust',(.21,.068,.025))
    dust=material('dust',(.27,.158,.08))
    group=basis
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

    def oval(p,r,m):
        loops=[]
        for j in range(13):
            a=pi*(j-6)/12
            loops.append([(p[0]+r[0]*cos(a)*cos(i*pi/10),p[1]+r[1]*cos(a)*sin(i*pi/10),p[2]+r[2]*sin(a)) for i in range(20)])
        loft(loops,m,0)
    if stage>=0:
        rng=np.random.default_rng(67)
        for x in (-11,11):
            for y in (-10.5,10.5):
                box(x,y,0,3,3,63.25,blue,.25)
                for z in (0,26,51,59.5):
                    box(x,y,z-.08,3.38,3.38,4.12,band if z>58 else blue,.18)
                    for i in range(4):
                        group=basis@Matrix.Translation((x,y,z))@Matrix.Rotation(i*pi/2,4,'Z')
                        tube((0,-1.68,2),(0,-2,2),.58,steel,6)
                    group=basis
                for j in range(34):
                    z=rng.uniform(.5,63)
                    off=1.71 if any(a<z<a+4 for a in (0,26,51,59.5)) else 1.51
                    mat=dust if z<6 else (iron,steel,rust)[j%3]
                    u=rng.choice([-1,1])*rng.uniform(.94,1.32)
                    oval((x+u,y-off,z),(.24,.05,rng.uniform(.2,1)),mat)
                    oval((x+off,y+u,z),(.04,.22,.57),mat)
        box(0,0,51,23,22,3,iron,.32)
        box(0,0,53.5,22,21,.56,steel)
        for j in range(-6,7):
            box(0,j*1.48,54,21,.11,.13,iron,.03)
        if stage>=1:
            for y in (-4,3):
                box(12.8,y,0,1,1,54,iron)
            for j in range(11):
                tube((12.8,-4,3+j*4.8),(12.8,3,3+j*4.8),.49,steel)
            for i in range(4):
                group=basis@Matrix.Rotation(i*pi/2,4,'Z')
                if stage>=2 or i%2:
                    box(0,-10.4,26,21,2.6,3.5,blue)
                    box(0,-11.6,29,20,.5,.6,band)
                    for x in (-8,0,8):
                        tube((x,-11.6,27.6),(x,-12,27.6),.4,steel,6)
                for row in range(stage):
                    n=3+row%2
                    for j in range(n):
                        x=18*((j+.5)/n-.5)
                        y=-9.95+rng.uniform(-.25,.25)
                        z=54.1+row*2.55
                        box(x,y,z,18/n-.06,3.45,2.83,bag,.94)
                        box(x,y,z+1.3,18/n,3.55,.24,seam,.11)
            group=basis
        if stage==3:
            box(0,0,27,22,21,2.5,blue)
            box(0,0,29.5,20,19,.42,steel)
            box(0,0,30,13,12,21,iron,.7)
            box(-1,-6,31,9,1,18,steel)
            box(-1,-6.57,36,7,.3,10,dark)
            for i in range(6):
                box(-1,-6.8,36.4+i*1.6,6.8,.64,.76,iron)
            box(5,-6,39,3,2,7,iron)
            for i in range(3):
                tube((4+i,-6.6,39),(6+i,-7,30),.42,dark)
            for i in range(9):
                oval((rng.uniform(-8,6),-8,29.94),(1,.75,.04),rust if i%3 else dark)
    else:
        # Rotating gun, local forward +Y. Knees rest on the deck.
        group=Matrix.Translation((0,0,54.1))
        for z,t,r,m in [(0,.8,3,iron),(.8,9,1.25,steel),(8,9,1.7,dark),(9,14,.92,iron)]:
            drum(z,t,r,m)
        box(0,0,13,2.8,7,3,dark,.32)
        box(0,0,15.9,2.2,6,.52,iron)
        for a,c,r,m in [(3,10,1.12,iron),(10,14,.74,dark),(14,15.1,.91,iron),(15.1,15.2,.58,dark)]:
            tube((0,a,14.6),(0,c,14.6),r,m)
        for j in range(5):
            drum(15.52,15.76,.32,dark,10,0,4+j*1.2)
            tube((1.35+j*.32,0,15-j*.58),(1.35+j*.32,1.5,15-j*.58),.31,brass)
        box(2.4,1,10,2.6,3,3,iron)
        for s in (-1,1):
            tube((s*1.7,-7,10),(s*2,-4,1.4),1.52,blue)
            tube((s*2,-4,1.4),(s*2,-8,1.4),1.35,blue)
            oval((s*2,-8,1.5),(1.4,1.3,1.5),dark)
            a,b,c=(s*3,-6,17.4),(s*4.4,-4,13),(s*1.6,-2.5,14.7)
            tube(a,b,1.41,skin)
            oval(b,(1.36,1.36,1.36),skin)
            tube(b,c,(1.35,.91),skin)
            oval(c,(1,1,1),dark)
            oval(a,(1.6,1.6,1.72),band)
        group=group@Matrix.Translation((0,0,4.65))
        tube((0,-7,5),(0,-6,14),(2.55,3.48),band)
        drum(6,7,2.96,dark,20,0,-7)
        box(0,-8.6,8,5,1.6,6,blue,.55)
        for z in (9,11,13):
            box(0,-9.43,z,4,.4,.37,band)
        oval((0,-5.9,16),(2,2,2.6),skin)
        box(0,-4.12,16,3.4,.61,.85,dark)
        oval((0,-6.3,17.75),(2.45,2.52,2.25),band)
        drum(17,17.65,2.6,blue,24,0,-6.2)
    for (mat,b), (verts,faces) in pieces.items():
        obj = mesh_object(mat.name,verts,faces,mat,False)
        if b:
            mod = obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals = b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    dirs=[0,5,8,11] if preview else range(16)
    def pos(i):
        return ground(i*W+A-.5,B+12.6)
    for k in range(3):
        place(lambda:build(k),[(0,pos(k))])
    place(lambda:build(3),[(0,pos(i+3)) for i in range(len(dirs)+1)])
    place(lambda:build(-1),[(-d*pi/8,pos(i+4)) for i,d in enumerate(dirs)])
    camera(sc,W*(4+len(dirs)),H,4)
    render(sc,NAME+'_'+STEP+'.png',3 if preview else 12,True)
    if preview:
        sys.exit()

def pack():
    sheet=load(path+'render.png',vivid=1.2,contrast=1.15,blue=1.35)
    cells=np.split(sheet,20,axis=1)
    y,x=np.mgrid[:H*4,:W*4]/4+.125
    x-=A
    y-=B
    rng=np.random.default_rng(670)
    grit=rng.normal(size=x.shape)
    mottled=sum(np.sin(x*i+y*j)*np.cos(y*i-x*j) for i,j in ((.24,.11),(.87,.19),(1.6,.72)))
    earth=np.clip((1-np.hypot((x+1)/32,(y-17)/21)+.047*grit+.056*mottled)*3,0,.82)
    soil=np.clip([40,85,139]+(grit*12+mottled*13)[:,:,None],0,255)
    # Short, diffuse deck shadow and contact shadows at the posts.
    u,v=np.linalg.inv(np.array([[20/22,12/21],[8/22,-15/21]]))@np.stack([(x-4).ravel(),(y-14).ravel()])
    shadow=.53*np.clip((13.6-np.maximum(abs(u),abs(v)).reshape(x.shape))/3,0,1)
    for i in (-11,11):
        for j in (-10.5,10.5):
            a,b=project((i,j,0))
            shadow=np.maximum(shadow,.72*np.exp(-((x-a-1)**2+(y-b-.4)**2)/10))
    def grounded(src,dirt=False):
        c=src.copy()
        e=earth if dirt else np.zeros_like(x)
        a=1-c[:,:,3]/255
        c[:,:,:3]=np.rint(c[:,:,:3]+soil*(a*e*(1-shadow))[...,None])
        c[:,:,3]=np.rint(c[:,:,3]+255*a*(shadow+e*(1-shadow)))
        return c
    preview=cells[10].copy()
    preview[:,:,:4]=np.rint(preview[:,:,:4]*.5)
    sprites=[grounded(cells[3],True),preview]+[grounded(c) for c in cells[:3]]
    for d,c in enumerate(cells[4:]):
        # Same framing and background as the stationary tower. Reuse its
        # exact pixels outside the sweep of the barrel and gunner.
        h=c.copy()
        static=(abs(x+.5)>16.2)|((y>-27)&(abs(x+.5)>13))
        h[static]=cells[3][static]
        h[y>=-19]=0
        sprites.append(h)
        axis=Matrix.Rotation(-d*pi/8,4,'Z')@V((0,0,54.1))
        print('bearing',d,'delta',math.dist(project(axis),project((0,0,54.1))))
    p=Pack()
    for t,c in zip(tables,sprites):
        for f in range(10 if t==608 else 1):
            p.add(NAME,67,t,(t-416)//4 if t<480 else 8 if t in (576,704) else (t-608)//4,f,c,0,0,(W,H),(A,B))
    assert len(p.found)==21
    p.save(NAME)
    with open(K.R+'bin/HD/'+NAME+'.fx','w') as fp:
        for stage,points in [(1,[(-11,-12,53),(12.8,3,31.8),(11,-12,28)]),
                             (2,[(-8,-12,27.6),(11,-12,53),(12.8,-4,17.4)])]:
            for point in points:
                print('weld','%.2f %.2f'%project(point),stage,file=fp)

def check():
    import subprocess
    b=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,count,color=struct.unpack_from('<4s4I',b)
    assert (magic,ver,scale,count)==(b'KHDS',1,4,21)
    records={}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',b,20+36*j)
        pixels=np.frombuffer(b,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(b,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=x,y,pixels,mask
    fx=[line.split() for line in open(K.R+'bin/HD/'+NAME+'.fx')]
    def bounds(a):
        y,x=np.where(a)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1],float)
    used=set()
    def tile(seq,old=False,red=False):
        pic=np.full((H,W,3),(206,169,116),np.uint8)
        if old:
            for t in seq:
                original(pic,A,B,t,0)
        pic=pic.repeat(4,0).repeat(4,1)
        if old:
            return pic
        for t in seq:
            ox,oy,src,im=frame(t,0)
            w,h,v=K.raw_hash(L,im)
            key=v,w,h,L.u(im+4)&1
            x,y,c,mask=records[key]
            if key not in used:
                orig=bounds((src>0)&(src!=17)&(src<150))
                new=(bounds(c[:,:,3]>(64 if t==704 else 245))+[x,y,x,y])/4
                print('bbox',t,new-orig,'OUT' if abs(new-orig).max()>2 else '')
                used.add(key)
            x+=(A-ox)*4
            y+=(B-oy)*4
            dst=pic[y:y+len(c),x:x+c.shape[1]]
            rgb=c[:,:,2::-1].astype(float)
            a=c[:,:,3:]
            if red:
                l=np.array([2,3,1])
                light=(rgb@l)/(PAL[10]@l)
                rgb+= (np.minimum(a,light[...,None]*PAL[26])-rgb)*(mask[...,None]/255)
            dst[:]=np.clip(rgb+dst*(1-a/255),0,255)
            for kind,sx,sy,k in fx:
                if t==608+4*int(k):
                    u,v=round((A+float(sx))*4),round((B+float(sy))*4)
                    assert c[v-y,u-x,3]>190
                    pic[v-2:v+2,u-9:u+10]=pic[v-9:v+10,u-2:u+2]=(255,62,10)
        return pic
    def pair(t):
        return [tile([t],True),tile([t])]
    def row(tiles,w,top,bot,half=False):
        a=np.hstack([q[4*(B+top):4*(B+bot),4*A-w//2:4*A+w//2] for q in tiles])
        if half:
            a=a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
        return np.pad(a,((0,0),((1600-a.shape[1])//2,)*2,(0,0)),mode='edge')
    rows=[row(pair(576)+pair(704)+[tile([576,460],red=True)],320,-48,44),
          row(sum([pair(t) for t in tables[2:5]],[]),264,-46,32)]
    for i in range(5,21,4):
        rows.append(row(sum([pair(t) for t in tables[i:i+4]],[]),200,-47,-17))
    for i in (5,13):
        rows.append(row([tile([576,t]) for t in tables[i:i+8]],344,-48,44,True))
    result=np.vstack(rows)
    assert used==set(records) and max(result.shape)<=1600
    K.png(path+'check.png',1600,len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',path+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP in ('pack','render'):
    pack()
    check()
