"""Survivors power station. Python reference, queued Blender preview/render/pack."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + 'art/design/power_station/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[74]
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(table, f):
    p = L.u(L.u(BASE + table) + 4 + 4*f)
    ox, oy = struct.unpack_from('<ii', L.d, p)
    im = L.u(p+12)
    w, h, px, flags, _ = L.sprite(im)
    return ox, oy, np.frombuffer(px, np.uint8).reshape(h,w), im

# Effective lookup slots, including south (+32) for the one-direction tables.
# Foundation held ten ticks, machinery, crown, placement, idle, damage, discharge.
TABLES = {452:[0]*10,456:[1],460:[2],548:[3],420:[4],356:[5],292:[6,7,8,9]}
KEYS = [(t,f) for t,seq in TABLES.items() for f,k in enumerate(seq) if seq.index(k)==f]

def label(pic,x,y,s):
    for c in s:
        bits = ['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','11244','00700']['0123456789/-'.index(c)]
        for j,b in enumerate(bits):
            for i in range(3):
                if int(b)&(4>>i):
                    pic[y+j*4:y+j*4+4,x+i*4:x+i*4+4]=25
        x+=16

if STEP=='reference':
    pic=np.full((2060,2160,3),173,np.uint8)
    for k,(t,f) in enumerate(KEYS):
        ox,oy,a,im=frame(t,f)
        x,y=(k%3*720,k//3*885) if k<6 else ((k-6)*540,1770)
        label(pic,x+20,y+10,str(t)+'/'+('0-9' if k==0 else str(f)))
        b=PAL[a].copy()
        b[a==0]=173
        b=b.repeat(6,0).repeat(6,1)
        pic[y+40:y+40+len(b),x:x+b.shape[1]]=b
        if k==4: K.png(DESIGN+'station.png',b.shape[1],len(b),b.tobytes())
    K.png(DESIGN+'original.png',2160,2060,pic.tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi
NAME='power_station'
CW,CH,AX,AY=144,164,70,82
PATH=OUT+'/'+NAME+'_'
V=Vector
# Subpixel registration against the original top electrode and ramp toe.
DX,DY=1,2  # HD pixels
fx=[]
slab=[(-49,-11),(-13,-23),(-31,-43),(-30,-46),(-4,-56),(0,-54),
          (45,-9),(44,-6),(27,10),(-7,26),(-37,17)]

def build(k,col):
    # Plan coordinates in projected pixels, north positive. Heights in world pixels.
    rng=np.random.default_rng(74)
    group=Matrix.Diagonal((1,1/SE,1,1))
    origin=ground(AX+col*CW,AY)
    broken=k==5
    def point(kind,p):
        x,y,z=group@V(p)
        fx.append((kind,x+DX/4,-y*SE-z*CE+DY/4,k))
    def paint(n,c,metal=.27,rough=.62,var=.38):
        return material(n,c,rough,metal,var,8,.11)
    grey=paint('concrete',(.171,.165,.159),.04,.8,.3)
    wall=paint('cast',(.239,.231,.222))
    plate=paint('plate',(.201,.192,.181),.38)
    trim=paint('edge',(.267,.252,.233),.48)
    iron=paint('iron',(.095,.089,.084),.48)
    dark=paint('rubber',(.026,.021,.02))
    blue=paint('cobalt',(.009,.094,.413))
    rim=paint('enamel',(.02,.16,.52))
    brass=paint('brass',(.55,.218,.057))
    cu=paint('copper',(.31,.117,.042),.48)
    rust=paint('oxide',(.19,.065,.02))
    dust=paint('dust',(.335,.222,.126),0)
    oil=paint('oil',(.049,.037,.028),.3,.34)
    red=paint('red',(.78,.012,.005),.07)
    ceramic=paint('porcelain',(.331,.318,.298),.06,.43,.12)
    yellow=paint('safety',(.79,.39,.012))
    def glow(n,c,power):
        m=paint(n,c)
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(*c,1)
        bs.inputs['Emission Strength'].default_value=power
        return m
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

    def post(x,y,z,h,r,m):
        tube((x,y,z),(x,y,z+h),r,m,20)
    def line(a,c,r,m):
        tube(a,c,r,m,10,.035)
    def flake(p,u,v,m):
        pts=[]
        for j in range(11):
            a=j*2*pi/11
            pts.append(V(p)+(V(u)*cos(a)+V(v)*sin(a))*rng.uniform(.4,1))
        mesh(pts,[tuple(range(11))],m,0)
    def seam(a,c,z,r=.17,m=iron):
        line((*a,z),(*c,z),r,m)
    def panel(a,c,z,h,m,d=.45):
        x,y=a
        u,v=c
        l=math.hypot(u-x,v-y)
        i,j=(v-y)*d/l,(x-u)*d/l
        prism([(x+i,y+j),(u+i,v+j),(u,v),(x,y)],z,h,m,.12)
    def lerp(a,c,t):
        return tuple(x+(y-x)*t for x,y in zip(a,c))
    def vent(a,c,z,h):
        panel(a,c,z,h,trim,.62)
        a,c=lerp(a,c,.06),lerp(a,c,.94)
        panel(a,c,z+.45,h-.9,dark,.8)
        for t in np.arange(1,h-.6,1.35):
            panel(a,c,z+t,.52,plate,1.08)
    # Cast apron and loading lane. The three chevrons share the ramp's skew.
    prism(slab,.05,2.1,iron,.44)
    prism(slab,.93,1.64,grey,.35)
    for a,c in zip(slab,slab[1:]+slab[:1]):
        a1,c1=[(x*.966,y*.966) for x,y in (a,c)]
        seam(a1,c1,2.58,.24,plate)
        for t in (.1,.5,.9):
            post(*lerp(a1,c1,t),2.57,.27,.42,iron)
    for i in range(5):
        x,y=-28+9*i,-43+9*i
        seam((x,y),(x+26,y-9),2.56,.115)
        for dx,dy in [(1,-.5),(24,-8)]:
            post(x+dx,y+dy,2.55,.25,.42,iron)
    seam((-29,-44),(19,4),2.58,.36,trim)
    seam((-2,-53),(42,-9),2.58,.34,trim)
    seam((-31,-16),(-16,18),2.55)
    for i in range(47):
        a=int(rng.choice([0,1,3,5]))
        x,y=lerp(slab[a],slab[a+1],rng.random())
        flake((x*.946,y*.946,2.61),(1.6,0,0),(0,1,0),dust if i%4 else rust)
    if k>=3:
        for i in range(3):
            x,y=-10+8*i,-40+8*i
            pts=[(0,0),(3,0),(6,-9),(4,-10),(1,-3),(-11,-6),(-13,-5)]
            prism([(x+u,y+v) for u,v in reversed(pts)],2.71,.19,red,.04)
    # Generator housing and segmented armour.
    outline=[(-42,-4),(-14,-12),(6,5),(-2,19),(-34,16)]
    prism(outline,2.57,24.1,wall,.85)
    prism(outline,2.57,2,plate)
    prism(outline,25.4,1.8,trim,.35)
    for i,(a,c) in enumerate(zip(outline,outline[1:]+outline[:1])):
        for j in range(3):
            l,r=lerp(a,c,j/3+.008),lerp(a,c,(j+1)/3-.008)
            panel(l,r,5,19.8,grey if i==1 else wall)
            for p in (lerp(l,r,.12),lerp(l,r,.88)):
                for z in (6,23.5):
                    post(*p,z,1,.69,iron)
        panel(a,c,13,.23,iron,.5)
    vent((-40,-4.57),(-35,-6),6,5)
    vent((-12,-10.3),(-6,-5.2),6,5)
    # Roll-up door. Local x follows the facade.
    plan=group
    group=plan@Matrix.Translation((-28,-8.8,0))@Matrix(((1,.35,0,0),(-.286,1,0,0),(0,0,1,0),(0,0,0,1)))
    box(0,0,2.6,16,1.6,18,dark)
    for j in range(8):
        box(0,-.83,3+j*1.76,13,.65,1.5,plate,.19)
        box(0,-1.18,3.14+j*1.76,12.8,.19,.23,trim,.05)
    for x in (-7.3,7.3):
        box(x,-.65,2.6,1.6,2.3,17,cu)
        for z in (4,12,18):
            line((x,-1.8,z),(x,-2.2,z),.47,trim)
    box(0,-.7,16.6,16.6,2.7,5.6,brass,.45)
    for x in (-6,6):
        line((x,-2,19),(x,-2.5,19),.66,iron)
    for j in range(14):
        flake((rng.uniform(-8,8),-2.07,rng.choice([17,21.8])),(1.2,0,0),(0,0,.74),rust)
    group=plan
    roof=[(-40,-3),(-14,-10),(5,6),(-4,19),(-33,16)]
    prism(roof,27,1,plate)
    if k>=1:
        for a,c in zip(roof,roof[1:]+roof[:1]):
            for j in range(3):
                l,r=[lerp(a,c,t) for t in (j/3+.006,(j+1)/3-.006)]
                inset=lambda p:lerp(p,(-17,4),.32)
                quad=[l,r,inset(r),inset(l)]
                prism(quad,28,9,blue,.32)
                prism(quad,36.8,.62,rim,.1)
                for t in (.16,.84):
                    x,y=lerp(l,r,t)
                    post(*lerp((x,y),inset((x,y)),.42),37.4,.28,.46,iron)
                    for _ in range(2):
                        p=lerp((x,y),inset((x,y)),rng.uniform(.19,.33))
                        flake((*p,37.46),(1.1,0,0),(0,.78,0),plate)
        for z,h,r,m in [(2.6,2,10,iron),(4,11,8.4,blue),(14,2,9,rim)]:
            post(22,0,z,h,r,m)
        for x in (18,22,26):
            box(x,-7.6,5,2.1,1,7,iron)
    if k>=2:
        high=[(-30,-2),(-12,-7),(5,7),(-10,18),(-28,12)]
        prism(high,28,24,wall,.67)
        prism(high,51.6,1,trim)
        vent((-10,-5.35),(1,3.72),40,8)
        vent((-26,-3.1),(-19,-5),40,8)
        for x,y in [(-19,6),(-13,2)]:
            box(x,y,52.5,7,5,1.4,plate)
            for dx in (-2.5,2.5):
                post(x+dx,y,53.9,.46,.49,iron)
        for i,(x,y,z) in enumerate([(-27,1,75),(-15,-5,65)]):
            a,c=(x,y,z),(x+15,y+15,z)
            for j,(u,v,w) in enumerate((a,c)):
                top=w+(9.25 if j else 1)
                post(u,v,36,top-36,1.68,cu)
                post(u,v,49,6,2.55,plate)
                post(u,v,54,1,2.63,trim)
                post(u,v,top-5,5,2.36,cu)
                post(u,v,top-.5,.52,2,brass)
                post(u,v,top,.12,1.45,cu)
                for t in range(5):
                    flake((u,v-1.69,55+rng.random()*(top-60)),(1,0,0),(0,0,1.7),rust)
            tube(lerp(a,c,-.11),lerp(a,c,.06),2.63,trim)
            if k>=3:
                tube(a,c,2.43,plate)
                for j in range(9):
                    t=.108+j*.09
                    tube(lerp(a,c,t),lerp(a,c,t+.077),4,ceramic,28,.57)
                tube(lerp(a,c,-.16),lerp(a,c,-.107),1.5,brass)
                if k>=6:
                    # The two discharges travel in opposite phases along the porcelain.
                    t=([.76,.24,.4,.59],[.24,.39,.59,.76])[i][k-6]
                    arc=glow('arc',(.003,.12,1),2.8)
                    core=glow('plasma',(.16,.86,1),3.3)
                    for d,r,m in [(-.055,5.25,arc),(0,5.46,core),(.055,5.25,arc)]:
                        tube(lerp(a,c,t+d-.027),lerp(a,c,t+d+.027),r,m,32,.22)
        # Pressurised accumulator with orthogonal retaining bands.
        center=V((22.5,0,32))
        group=Matrix.Translation(center)
        shell=paint('sphere',(.216,.21,.206),.55,.49,.23)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=15.1*PX,location=origin+center*PX)
        ball=bpy.context.object
        ball.data.materials.append(shell)
        ball.data.polygons.foreach_set('use_smooth',[True]*len(ball.data.polygons))
        if k>=3:
            for i in range(3):
                group=Matrix.Translation(center)@Matrix.Rotation(-.4,4,'Z')@Matrix.Rotation([0,pi/2,pi/2][i],4,['X','Y','X'][i])
                for j in range(32):
                    a,b=j*pi/16,(j+1)*pi/16
                    p=lambda t,r:(r*cos(t),r*sin(t))
                    prism([p(a,14.8),p(a,16.2),p(b,16.2),p(b,14.8)],-1.29,2.58,blue,.096)
                    if j%2==0:
                        line((*p(a,16),0),(*p(a,16.47),0),.39,trim)
                    for z in (-6,6):
                        line((*p(a,13.95),z),(*p(b,13.95),z),.13,iron)
                    if j%3==0:
                        line((*p(a,16.21),1),(*p(a+.091,16.21),1),.21,plate)
            group=plan
            panel((-14,-12),(-3,-2.65),10,13,red,1.3)
            panel((-13,-11.15),(-4,-3.5),11,11,dark,1.48)
            for z in (15,20):
                a,c=(-9,-9,z),(13,-14,z)
                tube(a,c,1.92,trim)
                for t in (.05,.14,.82):
                    tube(lerp(a,c,t),lerp(a,c,t+.064),2.22,iron)
                tube((-42,2,z),(-47,2,z),1.77,trim)
                tube((-46,2,z),(-45,2,z),1.9,plate)
            tube((10,-13,17.6),(16,-10,17.6),4.8,brass,10)
            tube((12,-12,17.6),(13,-11.5,17.6),5,cu,12)
        group=plan
    if broken:
        for x,y in [(20,-9),(32,-7),(6,-14),(-5,-49),(-34,-10)]:
            for j in range(14):
                flake((x+rng.normal()*2,y+rng.normal(),2.78),(4,0,0),(0,2,0),oil if j%3 else dark)
        for path in [[(-14,-12),(-8,-17),(2,-17),(6,-21),(19,-24),(27,-23)],
                     [(30,0),(25,-8),(26,-13),(18,-17),(12,-16),(6,-21)],
                     [(-13,-49),(-9,-49),(-4,-50),(2,-46),(6,-46)]]:
            for a,c in zip(path,path[1:]):
                seam(a,c,2.8,.55,dark)
                seam(a,lerp(c,a,.4),2.87,.25,oil)
                seam(a,(a[0]-3,a[1]-4),2.76,.25,dark)
        for a,c in [((-.1,-.88,.47),(.58,-.7,.41)),((.55,-.71,.44),(.58,-.81,-.12)),
                    ((.5,-.77,.38),(.7,-.4,.65)),((.44,-.86,.24),(.07,-.97,.18))]:
            for t in np.arange(0,1,.1):
                p=center+V(lerp(a,c,t)).normalized()*15.1
                line(p,p+V((0,-.3,.3)),rng.uniform(.7,1.6),dark)
        for x,y,z in [(-8,-2,43),(-33,-5,33),(-21,-4,46)]:
            for j in range(28):
                p=V((x+rng.normal()*2,y-1,z+rng.normal()*2))
                line(p,p+V((0,-1,.4)),rng.uniform(.5,2),dark if j%2 else oil)
    if k in (1,2):
        # Coupled steel tubes, grating, amber beacon and a lattice jib.
        length=23 if k==1 else 13
        base=(-12,-16)
        def rail(t,z):return (base[0]+t,base[1]+t*.84,z)
        for t in (0,length/2,length):
            x,y,_=rail(t,0)
            post(x,y,2.6,25,.74,yellow)
            for z in (3,12,22,26):
                post(x,y,z,1.3,1.05,iron)
        for z in (12,22,27):
            line(rail(0,z),rail(length,z),.62,yellow)
            if z!=27:
                a,c=rail(0,0)[:2],rail(length,0)[:2]
                panel(a,c,z-1,1,plate,3)
                line(rail(0,z-1),rail(length,z-1),.58,yellow)
        for j in (0,1):
            line(rail(j*length/2,4+j*16),rail((j+1)*length/2,20-j*16),.58,yellow)
        x,y,_=rail(0,0)
        post(x,y,27,3,.83,iron)
        post(x,y,30,2.7,1.33,glow('amber',(1,.27,.005),1.2))
        post(x,y,32.7,.48,1.35,iron)
        point('lamp',(x,y,31.35))
        point('weld',(-25,-7,36.9))
        point('weld',(-18,-11,15))
        if k==2:
            point('weld',(-15,-5,54))
        else:
            point('weld',(22,-7.6,14))
            for x in (26,30):
                post(x,5,2.6,50,.8,yellow)
            for i in range(10):
                z=3+i*5
                line((26,5,z),(30,5,z),.54,iron)
                line((26,5,z),(30,5,z+5),.57,yellow)
            for z in (48,53):
                line((6,5,z),(35,5,z),.82,yellow)
            for j in range(7):
                line((6+j*4,5,48+j%2*5),(10+j*4,5,53-j%2*5),.6,yellow)
            box(33,5,44,5,4,5,iron)
            line((8,5,48),(8,5,33),.34,dark)
            for a,b in zip([(8,5,33),(7,5,31),(8,5,29)],[(7,5,31),(8,5,29),(10,5,31)]):
                line(a,b,.6,iron)
    for (mat,b),(verts,faces) in pieces.items():
        obj=mesh_object(mat.name,verts,faces,mat,False)
        obj.location=origin
        if b:
            mod=obj.modifiers.new('edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    stages=[4,1,2] if preview else [0,1,2,4,5,6,7,8,9]
    for col,k in enumerate(stages):
        build(k,col)
    w=CW*len(stages)
    if preview: mesh_object('ground',[(-10,-38,0),(w*PX+12,-38,0),(w*PX+12,20,0),(-10,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 12,transparent=True)
    if not preview:
        with open(K.R+'bin/HD/'+NAME+'.fx','w') as out:
            for pt in fx:out.write('%s %.3f %.3f %d\n'%pt)
    sys.exit()

def pack():
    sheet=load(PATH+'render.png',vivid=1.13,contrast=1.12,blue=1.5)
    cells=dict(zip([0,1,2,4,5,6,7,8,9],np.hsplit(sheet,9)))
    y,x=np.mgrid[:CH*4,:CW*4]/4
    y-=AY
    x-=AX
    fade=np.clip(np.minimum.reduce([x+54,54-x,y+76,61-y])/4,0,1)
    for k,c in cells.items():
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        c[c[...,3]<24]=0
        c[c[...,3]<150,4]=0
    ghost=cells[4].copy()
    ghost[ghost[...,3]<180]=0
    ghost[...,:4]//=2
    cells[3]=ghost
    # Keep the idle roof behind the moving rings, including the perimeter pixels.
    for k in range(6,10):
        c=cells[k]
        t=([.76,.24,.4,.59][k-6],[.24,.39,.59,.76][k-6])
        moving=np.zeros_like(x,bool)
        for i,(u,v) in enumerate([(-27,-1-75*CE),(-15,5-65*CE)]):
            moving|=np.hypot(x-u-15*t[i],y-v+15*t[i])<6.35
        c[~moving]=cells[4][~moving]
        c[moving,4]=0
        cells[k]=np.roll(c,(DY,DX),axis=(0,1))
        cells[k][(x< -34)|(x>=6)|(y< -72)|(y>=-34)]=0
    rng=np.random.default_rng(740)
    grit=rng.normal(size=x.shape)
    clump=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    radius=np.hypot((x+1)/58,(y-30)/38)
    earth=np.clip((1-radius+.033*clump+.028*grit)*4,0,.96)
    soil=np.clip(np.array([48,96,152])+(grit*10+clump*9+7*np.sin(.51*x+.27*y))[...,None],0,255)
    # Soft contact shadow on the ground only. Cycles casts the shadows on the model.
    # Project the slab edge and accumulator toward the lower right.
    u,v=x-1.3,y-1.7
    inside=np.zeros(x.shape,bool)
    dist=np.full(x.shape,1e6)
    for (ax,ay),(bx,by) in zip(slab,slab[1:]+slab[:1]):
        dx,dy=bx-ax,ay-by
        t=np.clip(((u-ax)*dx+(v+ay)*dy)/(dx*dx+dy*dy),0,1)
        dist=np.minimum(dist,np.hypot(u-ax-t*dx,v+ay-t*dy))
        if dy:
            inside^=((v>-ay)!=(v>-by))&(u<ax+dx*(v+ay)/dy)
    apron=np.clip(.5+np.where(inside,dist,-dist)/2.4,0,1)*.56
    sphere=np.clip((1-np.hypot((x-30)/16.6,(y-5)/12.8))*6+.5,0,1)*.48
    for k in (0,1,2,4,5):
        c=cells[k]
        shadow=np.maximum(apron,sphere) if k>=2 else apron
        a=shadow*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+np.array([21,23,29])*a[...,None])
        c[...,3]=np.rint(c[...,3]+255*a)
    for k in (4,5):
        c=cells[k]
        a=earth*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
        c[...,3]=np.rint(c[...,3]+255*a)
    for k in range(6):
        cells[k]=np.roll(cells[k],(DY,DX),axis=(0,1))
    p=Pack()
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            p.add(NAME,74,t,0 if k<3 else 8,f,cells[k],0,0,(CW,CH),(AX,AY))
    images={frame(t,f)[3] for t,f in KEYS}
    assert images=={p for p,h in L.h.items() if h==b'TRPS' and BASE<=p<L.tab('MOBD')[75]}
    assert len(p.found)==10
    p.save(NAME)

def bounds(mask,scale,ox,oy):
    v,u=np.nonzero(mask)
    return np.array([u.min(),v.min(),u.max()+1,v.max()+1])/scale-[ox,oy,ox,oy]

def check():
    import subprocess
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,10)
    records={}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*j)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=(x,y,px,mask)
    pads=[]
    sand=(207,169,116)
    points=[s.split() for s in open(K.R+'bin/HD/'+NAME+'.fx')]
    for k,(t,f) in enumerate(KEYS):
        ox,oy,a,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        x,y,px,mask=records.pop((v,w,h,L.u(im+4)&1))
        x+=(AX-ox)*4
        y+=(AY-oy)*4
        pad=np.zeros((CH*4,CW*4,5),np.uint8)
        dst=pad[y:y+len(px),x:x+px.shape[1]]
        dst[:,:,:4]=px
        dst[:,:,4]=mask
        pads.append(pad)
        old=(a>0)&(a<188) if k in (4,5) else a>0
        # Test the shared bare slab with its placement sprite to exclude soil.
        solid=pad[:,:,3]>(93 if k==3 else 196)
        if k in (4,5):solid&=pads[3][:,:,3]>93
        before=bounds(old,1,ox,oy)
        after=bounds(solid,4,AX,AY)
        print('bounds',t,f,before,after,'OVER TWO' if max(abs(before-after))>2 else 'ok')
    assert not records
    def tile(k,old=False,red=False,combined=False):
        canvas=np.full((CH,CW,3),sand,np.uint8)
        if old:
            ox,oy,a,im=frame(*KEYS[k])
            dest=canvas[AY-oy:AY-oy+len(a),AX-ox:AX-ox+a.shape[1]]
            dest[a>0]=PAL[a[a>0]]
        canvas=canvas.repeat(4,0).repeat(4,1)
        if old:return canvas
        for j in ([4,k] if combined else [k]):
            c=pads[j].astype(np.int32)
            rgb=c[...,2::-1]
            alpha=c[...,3:4]
            if red:
                light=rgb@[2,3,1]
                target=np.minimum(alpha,light[...,None]*PAL[26]//(PAL[10]@[2,3,1]))
                rgb=rgb+np.trunc((target-rgb)*c[...,4:]/255)
            canvas[:]=np.rint(rgb+canvas*(1-alpha/255)).clip(0,255)
        for kind,x,y,stage in points:
            if k!=int(stage): continue
            x,y=round((AX+float(x))*4),round((AY+float(y))*4)
            color=(255,75,14) if kind=='lamp' else (40,255,223)
            for r,w,col in [(12,4,(20,25,30)),(10,2,color)]:
                canvas[y-w:y+w,x-r:x+r]=col
                canvas[y-r:y+r,x-w:x+w]=col
        return canvas
    def half(a):
        h,w=a.shape[:2]
        return a.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    def pair(k):
        return np.hstack([half(tile(k,old)[:,24:552]) for old in (True,False)])
    rows=[np.hstack([pair(k+i) for i in range(3)]) for k in (0,3)]
    rings=np.vstack([np.hstack([tile(k,old)[36:200,128:344] for old in (True,False)]) for k in range(6,10)])
    rows.append(np.hstack([tile(6,combined=True),tile(8,red=True,combined=True),rings]))
    result=np.vstack(rows)
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
