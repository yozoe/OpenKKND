"""Survivors guard tower. Run outline, preview, render via queue/blender.py.
After rendering, run ground_check.py on out/guard_tower_{old,new}.hds:0,1
to out/guard_tower_ground.png, then run the queued gallery step.
"""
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
basis=Matrix(((20/22,12/21,0,0),(-7/22/SE,13.6/21/SE,0,0),(0,0,1,0),(0,0,0,1)))
def project(p):
    x,y,z=basis@V(p)
    return -.5+x,14.55-y*SE-z*CE

POST_TURN=Matrix.Rotation(.36,4,'Z')

def build(stage):
    blue=material('blue',(.037,.119,.466),.59,.23,.62,29)
    band=material('cobalt',(.036,.171,.585),.46,.32)
    steel=material('steel',(.156,.145,.137),.52,.45,.38,8)
    iron=material('iron',(.083,.077,.073),.6,.45)
    dark=material('rubber',(.019,.017,.016))
    bag=material('canvas',(.257,.232,.197),.95,0,.19,12,.12)
    seam=material('welt',(.29,.264,.213))
    skin=material('skin',(.413,.195,.094))
    brass=material('brass',(.66,.366,.055),.4,.5)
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
    if STEP=='outline':
        for x in (-11,11):
            for y in (-10.5,10.5):
                box(x,y,0,3.15,3,68.8,steel)
        box(0,0,54.3,23,22,3.5,steel)
        box(0,0,29.3,22,21,3.5,iron)
        box(0,0,32.3,12,11,22,iron)
        for y in (-4,3):
            box(12.8,y,6,1,1,51,iron)
        for i in range(4):
            group=basis@Matrix.Rotation(i*pi/2,4,'Z')
            box(0,-10,57.8,18,3.3,8.8,bag)
    elif stage>=0:
        rng=np.random.default_rng(671)
        faded=material('faded',(.054,.138,.451),.64,.24,.55,17)
        edge=material('lip',(.27,.235,.19),.58,.46,.6,23)
        stone=material('slab',(.272,.254,.234),.85,0,.43,22,.26)
        cloth=material('sacking',(.288,.262,.225),.93,0,.18,18,.11)
        def chip(x,y,z,w,h,m):
            # Broken paint on a vertical face, torn downwards.
            loop=[(x+w*u,y,z+h*v) for u,v in
                  [(-.5,.35),(.14,.5),(.5,.13),(.15,-.12),(.09,-.63),(-.23,-.27)]]
            mesh(loop,[(0,1,2,3,4,5)],m,0)
        def bolt(x,y,z,r=.45):
            tube((x,y,z),(x,y-.16,z),r*1.38,dark,12,.035)
            tube((x,y-.15,z),(x,y-.38,z),r,edge,6,.04)
        for x in (-11,11):
            for y in (-10.5,10.5):
                group=basis@Matrix.Translation((x,y,0))
                # Turn the channel towards the viewer so both flange returns read.
                group=group@POST_TURN
                web=material('recess',(.061,.147,.446),.68,.24,.32,9)
                paint=material('old enamel',(.139,.286,.679),.67,.19,.37,8)
                lip=material("rolled blue",(.071,.227,.746),.52,.18,.32,10)
                box(0,0,0,2.92,.48,68.4,web,.045)
                for side in (-1,1):
                    u=side*1.45
                    box(u,0,0,.59,2.86,68.5,lip if side<0 else faded,.06)
                    box(u,-1.39,0,.64,.19,68.53,paint if side<0 else lip,.045)
                    box(u+side*.26,-1.49,.1,.115,.08,68.4,edge,.02)
                    box(u,0,68.46,.69,2.98,.34,edge,.04)
                    for z in (3.8,7.3,17,20,28,38,48,56,61,64):
                        chip(u,-1.5,min(66,max(2.1,z+rng.uniform(-4,4))),.59,3.21,edge if z>8 else dust)
                box(0,0,68.39,2.34,.54,.35,steel,.035)
                for z in (31,55.8):
                    bolt(0,-.25,z,.56)
                    tube((1.72,0,z),(1.91,0,z),.54,steel,6)
                for j in range(27):
                    z=rng.uniform(3.2,66)
                    u=rng.choice([-1,1])*rng.uniform(1.24,1.61)
                    chip(u,-1.5,z,rng.uniform(.26,.5),rng.uniform(1,5),
                         dust if z<8 else (steel,paint,edge,faded)[j%4])
                for z in (2.4,3,5,32,56):
                    chip(0,-.25,z,1.85,3.65,rust if z>8 else dust)
                group=group@Matrix.Rotation(pi/2,4,'Z')
                for j in range(15):
                    chip(rng.uniform(-1.1,1.1),-1.76,rng.uniform(2.4,66),.67,3.4,(paint,edge)[j%2])
        group=basis
        box(0,0,54.3,22.8,22,3.18,stone,.29)
        for j in range(5):
            box(0,(j-2)*4.23,57.4,21.9,4.18,.4,steel,.07)
        for i in range(4):
            group=basis@Matrix.Rotation(i*pi/2,4,'Z')
            box(-2,-11.47,54.34,5.8,.46,2.91,rust)
            for x in (-4.2,.2):
                for z in (54.93,56.59):
                    bolt(x,-11.7,z,.25)
            for j in range(11):
                chip(rng.uniform(-9,9),-11.41,rng.uniform(54.7,57.2),.88,.86,iron if j%3 else rust)
            if stage>=2 or (stage==1 and i%2):
                box(0,-10.5,29.8,21,.71,2.84,blue)
                for z in (29.2,32.1):
                    box(0,-10.5,z,21,2.35,.68,band,.09)
                    for j in range(9):
                        chip(rng.uniform(-9,9),-11.69,z+.34,1.73,.48,(edge,rust)[j%2])
                bolt(0,-10.87,31.1,.54)
            for row in range(stage):
                n=3+(row+i)%2
                for j in range(n):
                    x=18.8*((j+.5)/n-.5)
                    y=-9.75+rng.uniform(-.22,.22)
                    z=59.15+row*2.76+rng.uniform(-.14,.14)
                    w=9.4/n
                    # An overfilled belly sinks at midspan, the tied corners curl up.
                    loops=[]
                    phase=2*j+i+row
                    for a,r in [(-1,.12),(-.85,.56),(-.55,.88),(-.17,1),(.22,.99),(.63,.86),(.92,.51),(1,.055)]:
                        ring=[]
                        for k in range(32):
                            t=k*pi/16
                            def soft(u):
                                return math.copysign(abs(u)**.62,u)
                            u,v=soft(cos(t)),soft(sin(t))
                            sag=.43*u*u+.23*u*sin(phase)+.15*sin(4*u+phase)*v
                            ring.append((x+w*u*(.52+.51*r),y+2.04*r*v+.21*u*cos(phase),
                                         z+1.65*a+sag-.18))
                        loops.append(ring)
                    loft(loops,cloth if phase%3 else bag,0)
                    # Raised turned seam, with short transverse stitches near the end.
                    ring=loops[3]
                    for k in range(32):
                        tube(ring[k],ring[(k+1)%32],.094,seam,6,0)
                        if k in (18,20,28,30):
                            u,v,h=ring[k]
                            tube((u-.07,v-.09,h-.16),(u+.08,v-.09,h+.18),.068,iron,6,0)
                    if (i+j+row)%4==1:
                        chip(x+.6,y-2.09,z+.36,.75,.42,seam)
        group=basis
        if stage:
            for y in (-4,3):
                box(12.8,y,8,1,1,49.4,iron)
                for z in (8,31,56):
                    tube((13.25,y,z),(13.55,y,z),.39,edge,6)
            for j in range(11):
                tube((12.8,-4,8.5+j*4.65),(12.8,3,8.5+j*4.65),.42,steel)
        if stage==3:
            box(0,0,30,20.5,20,1.6,faded)
            for j in range(3):
                box((j-1)*6.55,-8.34,31.58,6.44,3.11,.35,band if j!=1 else faded,.06)
            for j in range(10):
                oval((rng.uniform(-9,8),rng.uniform(-9.6,-7),31.94),(.69,.42,.05),rust if j%3 else steel)
            box(0,0,31.5,11.7,11.65,22.4,dark)
            for i in range(4):
                group=basis@Matrix.Rotation(i*pi/2,4,'Z')
                for row in range(3):
                    cut=(1,-2,2)[row]
                    for j,(l,r) in enumerate([(-6,cut),(cut,6)]):
                        z=32.3+row*7.28
                        box((l+r)/2,-5.97,z,r-l-.12,.54,7.09,iron if (j+row+i)%3 else steel,.09)
                        for u in (l+.55,r-.55):
                            bolt(u,-6.25,z+6.4,.27)
                            chip(u,-6.26,z+5.33,.71,2.3,rust)
                if i==0:
                    for j in range(8):
                        z=36+rng.uniform(-1.5,1.1)
                        box(j*.8-3,-6.54,z,.84,.66 if j%2 else 1.1,12+36-z,steel if j%2 else iron)
                        chip(j*.8-3,-7.11,z+.7,.82,2.62,rust)
                    for u in (-3,2.6):
                        bolt(u,-7.14,47,.33)
            group=basis
            for r in (1.62,2.08):
                def cable(t):
                    return (7+r*cos(t),-11.96,50+6*sin(t))
                for j in range(30):
                    tube(cable(pi*j/15),cable(pi*(j+1)/15),.22,rust if j%3 else steel,8,0)
    else:
        # Shared idle/attack frame: no baked flash. Target the shot socket
        # including the asymmetric south and southeast offsets.
        d=-stage-1
        t=416+4*d
        pt=L.u(L.u(L.u(BASE+t)+4)+24)
        while L.u(pt)!=0:
            assert L.u(pt)!=0xffffffff
            pt+=16
        mx,my=np.array(struct.unpack_from('<ii',L.d,pt+4))/256
        rot=Matrix.Rotation(-d*pi/8,4,'Z')
        group=Matrix.Translation((0,0,57.8))@rot
        for z,t,r,m in [(0,.7,2.65,iron),(.7,14.9,.81,steel),(2,3,1.04,iron),(12,13,1.02,dark),(14,16,1.43,iron)]:
            drum(z,t,r,m)
        # Aim in the camera plane; choose depth close to a horizontal barrel.
        root=V((0,0,17.6))
        depth=13.7*cos(d*pi/8)
        target=rot.inverted()@V((mx+.5,depth,(14.55-my-SE*depth)/CE-57.8))
        delta=target-root
        end=group@target
        print('bearing',d,'delta',(group@V((0,0,0))-V((0,0,57.8))).length,
              'muzzle',math.hypot(end.x-.5-mx,14.55-SE*end.y-CE*end.z-my))
        gun=group
        group=group@Matrix.Translation(root)@delta.to_track_quat('Y','Z').to_matrix().to_4x4()
        box(0,-.4,-1.42,2.6,6.4,2.72,iron,.25)
        box(0,-.5,1.26,2.2,5.7,.37,iron)
        box(0,-4.25,-.65,1.7,2.4,1.28,dark)
        length=delta.length
        for a,b,r,m in [(2.7,3.6,1.13,dark),(3.6,length-2.8,.87,steel),
                        (length-2.8,length-1,.57,dark),(length-1,length,.76,iron),
                        (length,length+.025,.49,dark)]:
            tube((0,a,0),(0,b,0),r,m)
        for j in range(6):
            y=4.13+(length-7.54)*j/5
            for i in range(6):
                a=i*pi/3
                tube((0,y,0),(.926*sin(a),y,.926*cos(a)),.364,dark,8,0)
        for j in range(10):
            x=1.75+.66*sin(.32*j)
            tube((x,-1,.75-j*.62),(x,.84,.75-j*.62),.256,brass,9)
            tube((x,-.56,.75-j*.62),(x,-.08,.75-j*.62),.315,dark)
        group=gun
        pants=material('denim',(.047,.06,.083))
        for s in (-1,1):
            hip=(s*1.56,-7.1,11.6)
            knee=(s*2,-4.8+s*.79,6.25)
            heel=(s*2,-6.45+s,1.47)
            tube(hip,knee,(1.82,1.43),pants)
            oval(knee,(1.46,1.48,1.46),pants)
            tube(knee,heel,(1.42,1.05),pants)
            oval((s*2,heel[1]+.6,1.07),(1.27,2.02,1.12),dark)
            a,b,c=(s*3.14,-5.6,19.5),(s*4.39,-4.56,15.55),(s*1.68,-2.56,17.38)
            tube(a,b,(1.52,1.16),skin)
            oval(a,(1.52,1.44,1.58),skin)
            oval(b,(1.2,1.2,1.19),skin)
            tube(b,c,(1.2,.83),skin)
            oval(c,(1.02,1.12,.99),dark)
        for z,y,w,h in [(11,-7.1,2.9,2.26),(13,-6.9,2.93,2.41),(16,-6.36,3.2,2.38),(19,-5.94,3.46,2.5),(20,-5.53,3.23,2.1)]:
            oval((0,y,z),(w,h,2.19),band if z>11 else pants)
        drum(11,12,2.97,dark,20,0,-7)
        for z in (14,16.2,18.4):
            tube((-2.15,-8.1,z),(1.8,-8.35,z+.73),.31,blue)
        oval((0,-4.93,22.5),(1.79,1.86,2.18),skin)
        oval((0,-5.68,21.71),(1.12,1.23,1.31),skin)
        # Cut back above the ears. Short overlapping locks follow the skull.
        hair=material('umber',(.027,.016,.009),.83)
        tips=material('sunlit locks',(.066,.036,.019),.79)
        rng=np.random.default_rng(430)
        oval((0,-5.11,23.82),(1.79,1.85,1.19),hair)
        for j in range(51):
            a=j*2.4
            r=math.sqrt((j+.5)/51)
            x,y=r*cos(a),r*sin(a)
            h=24.56-.97*r*r
            tube((1.26*x,-5.12+1.26*y,h-.49),
                 (1.96*x+rng.uniform(-.38,.33),-5.35+1.89*y,
                  h+rng.uniform(.27,.98)-.79*r**4),(.57,.16),
                 (hair,dark,hair,tips)[j%4],7,0)
        for x,y,h in [(-1.96,.56,24.5),(-1.54,1.62,23.72),(-.57,2.01,23.84),
                      (.55,1.94,23.29),(1.73,1.18,24.09),(2.07,-.57,24.18),
                      (1.18,-1.92,24.28),(-.87,-1.98,23.96),(-1.92,-1.13,23.84)]:
            tube((.59*x,-5.11+.59*y,23.94),(x,-5.11+y,h),(.62,.075),hair,7,0)
        oval((0,-3.11,22.52),(.4,.46,.51),skin)
        for s in (-1,1):
            oval((s*.74,-3.27,22.95),(.58,.28,.22),dark)
            oval((s*1.74,-4.94,22.52),(.42,.49,.61),skin)
    for (mat,b), (verts,faces) in pieces.items():
        obj = mesh_object(mat.name,verts,faces,mat,mat.name in ('canvas','sacking'))
        if b:
            mod = obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals = b*PX,2,True

if STEP=='outline':
    sc=reset()
    short_shadows()
    place(lambda:build(3),[(0,ground(A-.5,B+14.55))])
    camera(sc,W,H,4)
    render(sc,NAME+'_grey.png',4,True)
    a=load(path+'grey.png',1,1)
    bg=np.full((H,W,3),176,np.uint8)
    original(bg,A,B,576,0)
    bg=bg.repeat(4,0).repeat(4,1)
    grey=a[:,:,2::-1]+176*(1-a[:,:,3:4]/255)
    mix=bg*(1-a[:,:,3:4]/510)+a[:,:,2::-1]*.5
    q=np.hstack([q[32:336,72:280] for q in (bg,mix,grey)]).repeat(2,0).repeat(2,1)
    K.png(path+'outline.png',q.shape[1],len(q),q.astype(np.uint8).tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg',path+'outline.png','--out',DESIGN+'outline.jpg'],check=True)

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    dirs=[0,5,8,11] if preview else range(16)
    def pos(i):
        return ground(i*W+A-.5,B+14.55)
    for k in range(3):
        place(lambda:build(k),[(0,pos(k))])
    place(lambda:build(3),[(0,pos(i+3)) for i in range(len(dirs)+1)])
    for i,d in enumerate(dirs):
        place(lambda:build(-1-d),[(0,pos(i+4))])
    camera(sc,W*(4+len(dirs)),H,4)
    render(sc,NAME+'_'+STEP+'.png',3 if preview else 14,True)
    if preview:
        from subprocess import run
        cells=np.split(load(path+'preview.png',1.08,1.09,1.42),8,axis=1)
        bg=np.full((H,W,3),165,np.uint8)
        original(bg,A,B,576,0)
        original(bg,A,B,436,0)
        def show(c):
            return (c[:,:,2::-1]+165*(1-c[:,:,3:4]/255)).astype(np.uint8)
        q=np.hstack([q[14:330,90:262] for q in [bg.repeat(4,0).repeat(4,1)]+[show(c) for c in cells[4:]]])
        run(['sips','-z','348','522','-s','format','png',DESIGN+'gameview.png','--out',path+'goal.png'],check=True)
        goal=load(path+'goal.png',1,1)[:316,:272,2::-1]
        q=np.hstack([goal,q])
        base=np.full((500,q.shape[1],3),165,np.uint8)
        for unit,index,x in [('cannon_tower',3,0),('drillrig',3,222),('mobile_outpost',12,720)]:
            d=open(K.R+'bin/HD/'+unit+'.hds','rb').read()
            w,h,o=struct.unpack_from('<iiI',d,44+36*index)
            c=np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4)
            base[500-h:,x:x+w]=show(c)
        detail=q[12:174,444:788].repeat(4,0).repeat(4,1)
        K.png(path+'zoom.png',detail.shape[1],len(detail),detail.tobytes())
        q=np.vstack([q,base])
        K.png(path+'compare.png',q.shape[1],len(q),q.tobytes())
        sys.exit()

def pack():
    sheet=load(path+'render.png',vivid=1.08,contrast=1.09,blue=1.42)
    cells=np.split(sheet,20,axis=1)
    y,x=np.mgrid[:H*4,:W*4]/4+.125
    x-=A
    y-=B
    rng=np.random.default_rng(670)
    grit=rng.normal(size=x.shape)
    def clumps(n):
        a=rng.normal(size=x.shape)
        for _ in range(n):
            for axis in (0,1):
                a=(np.roll(a,1,axis)+2*a+np.roll(a,-1,axis))*.25
        return a/a.std()
    fine,coarse=clumps(3),clumps(36)
    earth=np.clip((1-np.hypot((x+1)/32,(y-17)/21)+.034*grit+.03*fine+.034*coarse)*3,0,.82)
    soil=np.clip([40,85,139]+(grit*11+fine*9+coarse*8)[:,:,None],0,255)
    for _ in range(185):
        u,v=rng.uniform((-31,-3),(30,37))
        r=rng.uniform(.22,.86)
        dx,dy=(x-u)/r,(y-v)/(.63*r)
        stone=dx*dx+dy*dy+.18*grit<1
        soil[(dx-.36)**2+(dy-.62)**2<1]*=.57
        soil[stone]=np.clip([74,101,133]+(rng.uniform(-29,28)-28*dy[stone]-15*dx[stone])[:,None],0,255)
    # Short, diffuse deck shadow and contact shadows at the posts.
    u,v=np.linalg.inv(np.array([[20/22,12/21],[7/22,-13.6/21]]))@np.stack([(x-4).ravel(),(y-16).ravel()])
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
    p=Pack()
    for t,c in zip(tables,sprites):
        for f in range(10 if t==608 else 1):
            p.add(NAME,67,t,(t-416)//4 if t<480 else 8 if t in (576,704) else (t-608)//4,f,c,0,0,(W,H),(A,B))
    assert len(p.found)==21
    assert 20+36*21+len(p.blob)<=1.3*2555676
    p.save(NAME)
    def joint(x,z):
        return V((x,-10.5,z))+POST_TURN@V((0,-.41,0))
    with open(K.R+'bin/HD/'+NAME+'.fx','w') as fp:
        for stage,points in [(1,[joint(-11,55.8),(13.3,3,31),joint(11,31)]),
                             (2,[(0,-10.97,31.1),joint(11,55.8),(12.8,-4,17.8)])]:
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

    old=open(OUT+'/queue/guard_tower-v2.hds','rb').read()
    assert len(b)<=len(old)*1.3
    def record(data,i):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        ox,oy,_,im=frame(tables[i],0)
        assert (w,h,v)==K.raw_hash(L,im) and m==L.u(im+4)&1
        return x-4*ox,y-4*oy,np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
    for i,t in enumerate(tables):
        assert not np.array_equal(record(b,i)[2],record(old,i)[2]),t
    def montage(data):
        # Compose before ground_check: deck and head share their origin,
        # but ground_check centres separate records independently.
        cells=[]
        for d in [0,5,8,11]:
            canvas=np.zeros((360,288,4),np.uint8)
            for i in (0,5+d):
                x,y,c=record(data,i)
                x+=148
                y+=192
                dst=canvas[y:y+len(c),x:x+c.shape[1]]
                dst[:]=np.clip(c+dst*(1-c[:,:,3:]/255),0,255)
            cells.append(canvas)
        return cells
    before,after=montage(old),montage(b)
    for label,cells in [('old',before),('new',after)]:
        with open(path+label+'.hds','wb') as f:
            f.write(struct.pack('<4s4I',magic,ver,scale,2,color))
            for i in range(2):
                f.write(struct.pack('<4I4iI',i,72,90,0,0,0,288,360,92+i*288*360*5))
            for c in cells[1::2]:
                f.write(c.tobytes()+bytes(288*360))
    def save(name,q):
        K.png(path+name+'.png',q.shape[1],len(q),q.astype(np.uint8).tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path+name+'.png','--out',DESIGN+name+'.jpg'],check=True)
    state=[row(sum([pair(t) for t in tables[:2]],[]),328,-47,41),
           row(sum([pair(t) for t in tables[2:5]],[]),264,-46,32)]
    for k in range(4):
        state.append(row([tile([576,t],old) for t in tables[5+4*k:9+4*k] for old in (True,False)],200,-47,36))
    save('states',np.vstack(state))
    if STEP=='gallery':
        groundshot=load(path+'ground.png',1,1)[:,:,2::-1]
        goal=load(DESIGN+'gameview.png',1,1)[:,:780,2::-1]
        def sand(c):
            return np.clip(c[:,:,2::-1]+(1-c[:,:,3:]/255)*[207,167,115],0,255).astype(np.uint8)
        image=np.full((2010,2130,3),[207,167,115],np.uint8)
        image[:1024,:780]=goal
        for j,c in enumerate(after):
            x,y=795+664*(j%2),664*(j//2)
            image[y:y+656,x:x+656]=sand(c)[4:168,62:226].repeat(4,0).repeat(4,1)
        # Full model below the approved view, alongside the enlarged gun crews.
        for j,c in enumerate(after):
            image[1024:1330,8+194*j:198+194*j]=sand(c)[6:312,51:241]
        for j,cs in enumerate([before,after]):
            for i,c in enumerate(cs):
                x,y=700+i*192,1340+j*180
                image[y:y+180,x:x+144]=sand(c).reshape(180,2,144,2,3).mean((1,3))
        image[-300:,230:1900]=groundshot
        save('wasteland',image)

if STEP in ('pack','render'):
    pack()
if STEP in ('pack','render','check','gallery'):
    check()
