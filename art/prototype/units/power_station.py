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

if STEP=='check':
    OUT=K.R+'art/prototype/out'
    Vector=tuple
else:
    from common import *
    from hdpack import Pack, load
from math import sin,cos,pi
NAME='power_station'
CW,CH,AX,AY=144,164,70,82
PATH=OUT+'/'+NAME+'_'
V=Vector
# Subpixel registration against the original top electrode and ramp toe.
DX,DY=1,2  # HD pixels
# Original pixel survey (screen x,y from the sprite anchor).
# Apron -49..45, toe (-31,46)..(-4,56), lane NE, chevron tips (-9,38),(-1,30),(7,22).
# Lower block -42..7 by -36..11, shutter -37..-21 by -10..9.
# Parapet -41..7 by -42..-10, upper block -30..5 by -48..-19.
# Copper posts at (-27,-49),(-12,-64),(-15,-37),(0,-52), caps up to -71.
# Accumulator centre (22,-17), radius 16, foot 17 wide to y=12.
# West pipes x=-48..-40 y=-24..-17, east pair x=-11..14 y=-8..0.
fx=[]
slab=[(-49,-11),(-13,-23),(-31,-43),(-31,-46),(-4,-56),(0,-54),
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
        mat=material(n,c,rough,metal,var,8,.11)
        if n in ('safety','amber','arc','plasma','rubber','oil') or mat.get('weathered'):
            return mat
        mat['weathered']=True
        # Local coordinates keep mineral streaks and chipped paint fixed across
        # instances, including when the geometry grows during construction.
        nt=mat.node_tree
        nodes=nt.nodes
        coord=nodes.new('ShaderNodeTexCoord').outputs['Object']
        grain=nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value=3.1
        grain.inputs['Detail'].default_value=4
        grain.inputs['Roughness'].default_value=.62
        nt.links.new(coord,grain.inputs[0])
        ramp=nodes.new('ShaderNodeValToRGB')
        nt.links.new(grain.outputs[0],ramp.inputs[0])
        colours=ramp.color_ramp.elements
        colours[0].position=.29
        colours[0].color=(.28,.19,.12,1)
        colours[1].position=.65
        colours[1].color=(1.14,1.14,1.14,1)
        colours.new(.39).color=(.78,.73,.68,1)
        colours.new(.52).color=(1,1,1,1)
        base=nodes['Principled BSDF'].inputs['Base Color']
        mult=nodes.new('ShaderNodeVectorMath')
        mult.operation='MULTIPLY'
        nt.links.new(base.links[0].from_socket,mult.inputs[0])
        nt.links.new(ramp.outputs[0],mult.inputs[1])
        nt.links.new(mult.outputs[0],base)
        return mat
    grey=paint('concrete',(.197,.189,.179),.04,.8,.3)
    wall=paint('cast',(.31,.298,.279))
    plate=paint('plate',(.201,.192,.181),.38)
    trim=paint('edge',(.267,.252,.233),.48)
    iron=paint('iron',(.095,.089,.084),.48)
    dark=paint('rubber',(.026,.021,.02))
    blue=paint('cobalt',(.032,.095,.344),.28,.66,.49)
    faded=paint('salvage',(.052,.119,.337))
    navy=paint('old paint',(.022,.072,.278))
    sack=paint('hessian',(.245,.161,.086),0,.94,.45)
    rim=paint('enamel',(.037,.114,.389))
    brass=paint('brass',(.36,.179,.064))
    cu=paint('copper',(.236,.083,.03),.48)
    rust=paint('oxide',(.19,.065,.02))
    dust=paint('dust',(.335,.222,.126),0)
    oil=paint('oil',(.049,.037,.028),.3,.34)
    red=paint('red',(.322,.028,.015),.07)
    ceramic=paint('porcelain',(.435,.407,.356),.06,.43,.12)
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
            post(x+dx,y+dy,2.55,.25,.42,plate)
    seam((-29,-44),(19,4),2.58,.36,trim)
    seam((-2,-53),(42,-9),2.58,.34,trim)
    seam((-31,-16),(-16,18),2.55)
    for i in range(47):
        a=int(rng.choice([0,1,3,5]))
        x,y=lerp(slab[a],slab[a+1],rng.random())
        flake((x*.946,y*.946,2.61),(1.6,0,0),(0,1,0),dust if i%4 else rust)
    if k>=3:
        for i in range(3):
            x,y=-9.35+8*i,-39.8+8*i
            pts=[(0,0),(3,0),(6,-9),(4,-10),(1,-3),(-11,-6),(-13,-5)]
            prism([(x+u,y+v) for u,v in reversed(pts)],2.63,.095,red,.023)
            for j in range(17):
                u,v=lerp(pts[j%7],pts[(j+1)%7],rng.random())
                flake((x+u,y+v,2.74),(.81,0,0),(0,.43,0),grey if j%3 else wall)
    # Spalled concrete, old rebar, repaired ramp edge and drainage cracks.
    def crack(path,z=2.64,width=.16):
        for a,c in zip(path,path[1:]):
            seam(a,c,z,width,iron)
            seam((a[0],a[1]-.22),(c[0],c[1]-.22),z,.082,trim)
    for path in [[(-30,-41),(-26,-42),(-24,-41),(-22,-42),(-19,-41)],
                 [(-9,-54),(-10,-51),(-8,-49),(-10,-47)],
                 [(32,-22),(27,-20),(26,-17),(21,-16),(19,-12),(16,-11)],
                 [(-14,-22),(-11,-19),(-8,-20),(-5,-16),(-1,-16)],
                 [(2,-16),(7,-17),(11,-15),(15,-18),(18,-17)],
                 [(26,-17),(27,-12),(24,-11)]]:
        crack(path)
    prism([(-10,-53),(-4,-55),(-1,-52),(-7,-50)],2.64,.24,cu)
    for x,y in [(-9,-52.8),(-4,-54),(-3,-52),(-7,-51)]:
        post(x,y,2.88,.19,.34,iron)
    for x in (-28,-26):
        y=-46-(x+30)*.38
        line((x,y-1,.35),(x,y,2.9),.33,rust)
        line((x,y,2.9),(x+1,y+2,2.75),.33,iron)
    for x,y in [(-41,-9),(-36,-10),(-40,-10)]:
        z=2.65+(2.05 if x==-40 else 0)
        loft([[(x+3.7*cos(i*pi/5)+.38*sin(i*pi/5),y+1.95*sin(i*pi/5)-cos(i*pi/5),z+h)
                for i in range(10)] for h in (0,2.4)],sack,.75)
        line((x-2.8,y,z+1.65),(x+2.7,y-1.6,z+1.65),.15,dust)
    rng=np.random.default_rng(742)
    # Generator housing and segmented armour.
    outline=[(-42,-4),(-14,-12),(6,5),(-2,19),(-34,16)]
    loft([[(x,y,2.57) for x,y in [(-46,-7),(-14,-13),(7,5),(-2,19),(-34,16)]],
          [(x,y,26.67) for x,y in outline]],wall,.55)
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
    # Exposed metal bracing at the chipped western corner.
    for dx in (0,1.1):
        line((-45+dx,-8.6,3),(-41+dx,-5.7,26),.48,plate)
    vent((-44,-8),(-39,-9.4),5,4.6)
    vent((-11,-9.8),(-3,-3.1),4.3,5)
    # Roll-up door. Local x follows the facade.
    plan=group
    group=plan@Matrix.Translation((-28,-10.2,0))@Matrix(((1,.35,0,0),(-.286,1,0,0),(0,0,1,0),(0,0,0,1)))
    box(0,0,2.6,16,1.6,18,dark)
    for j in range(8):
        box(0,-.83,3+j*1.76,13,.65,1.5,plate,.19)
        box(0,-1.18,3.14+j*1.76,12.8,.19,.23,trim,.05)
    for x in (-7.3,7.3):
        box(x,-.65,2.6,1.6,2.3,17,cu)
        for z in (4,12,18):
            line((x,-1.8,z),(x,-2.2,z),.47,trim)
    box(0,-.7,16.6,16.6,2.7,7.6,brass,.45)
    for x in (-6,6):
        line((x,-2,19),(x,-2.5,19),.66,iron)
    for j in range(16):
        flake((rng.uniform(-8,8),-2.07,rng.choice([17,21.8])),(1.2,0,0),(0,0,.74),rust)
    group=plan
    # Cable slung from an eye on the sloping western buttress.
    for dx in (0,.62):
        loop=[(-40+dx+2.25*sin(t),-10-.54*sin(t)+.72*cos(t),15.6+5.1*cos(t))
              for t in np.linspace(0,2*pi,23)]
        for a,c in zip(loop,loop[1:]):line(a,c,.30,dark)
    line((-40,-5,21),(-40,-10,21),.68,cu)
    roof=[(-40,-3),(-14,-10),(5,6),(-4,19),(-33,16)]
    prism(roof,27,1,plate)
    if k>=1:
        for i,(a,c) in enumerate(zip(roof,roof[1:]+roof[:1])):
            for j in range(3):
                l,r=[lerp(a,c,t) for t in (j/3+.006,(j+1)/3-.006)]
                inset=lambda p:lerp(p,(-17,4),.32)
                quad=[l,r,inset(r),inset(l)]
                tint=(blue,faded,navy,blue,rim)[(j+i*2)%5]
                # Steel cores show through the open joints of the armour.
                if broken and (i,j)==(0,0):
                    prism(quad,28,3,navy,.2)
                    prism([lerp(l,inset(l),.66),lerp(r,inset(r),.66),inset(r),inset(l)],31,6,iron)
                    for t in (.08,.44,.77):
                        x,y=lerp(l,r,t)
                        line((x,y,30),(x+.84,y+.3,34+t*3),.41,rust)
                    continue
                prism(quad,28,9.18,tint,.19)
                for t,z in ((.12,29.2),(.84,36.1)):
                    x,y=lerp(l,r,t)
                    post(x,y,z,.68,.42,iron)
                    u=V((*l,0))-V((*r,0))
                    u.normalize()
                    normal=V((-u.y,u.x,0))
                    for dz in (0,.24):
                        p=V((x,y,z))+normal*(.06+dz*.16)
                        flake(p,u*(1.25-dz),V((0,0,1.35-dz)),rust if not dz else plate)
                # The main splice overlaps the joint between two roof plates.
                if (i,j)==(0,1):
                    panel((-35,-4.35),(-28,-6.24),29.5,7.6,plate,.61)
                    for x in (-34,-29):
                        y=-4.35-(x+35)*.27
                        for z in (30.5,36):
                            line((x,y-.54,z),(x,y-1,z),.41,iron)
                    for x in (-34,-33,-29):
                        y=-4.35-(x+35)*.27
                        flake((x,y-.71,34),(1.4,-.378,0),(0,0,2.7),rust)
                if (i,j)==(1,1):
                    panel(lerp(l,r,.09),lerp(l,r,.94),30,6.65,plate,.44)
                    for t in (.19,.8):
                        x,y=lerp(l,r,t)
                        for z in (31,35.5):
                            post(x,y-.45,z,.57,.38,iron)
                for t in (.28,.76):
                    p=V((*lerp(l,r,t),0))
                    for j2 in range(4):
                        q=p+u*rng.uniform(-1.25,1.25)+normal*.055
                        q.z=rng.choice([28.8,36.61])
                        flake(q,u*rng.uniform(.72,1.74),(0,0,rng.uniform(.56,1.06)),plate if j2 else rust)
                for t in (.16,.84):
                    x,y=lerp(l,r,t)
                    post(*lerp((x,y),inset((x,y)),.42),37.18,.28,.46,iron)
                    for _ in range(1):
                        p=lerp((x,y),inset((x,y)),rng.uniform(.19,.33))
                        flake((*p,37.24),(1.57,0,0),(0,1.03,0),trim)
        for z,h,r,m in [(2.6,2,10,iron),(4,11,8.4,blue),(14,2,9,rim)]:
            post(22,0,z,h,r,m)
        for j in range(10):
            t=j*pi/5
            u,v=cos(t),sin(t)
            line((22+9.5*u,9.5*v,4),(22+8.4*u,8.4*v,13),.88,navy if j%2 else rim)
            post(22+9.3*u,9.3*v,4,.55,.53,trim)
        vent((19,-8.1),(24,-8.1),5,7)
    if k>=2:
        high=[(-30,-2),(-12,-7),(5,7),(-10,18),(-28,12)]
        prism(high,28,24,wall,.67)
        prism(high,51.6,1,trim)
        vent((-10,-5.35),(1,3.72),40,8)
        vent((-26,-3.1),(-19,-5),40,8)
        for x in (-28,-18,-13):
            y=-2-(x+30)*.278
            line((x,y-.14,37),(x,y-.14,52),.16,plate)
            for dx in (-.7,.7):
                line((x+dx,y-.31-.278*dx,49),(x+dx,y-.51-.278*dx,49),.37,iron)
        for x,y in [(-19,6),(-13,2)]:
            box(x,y,52.5,7,5,1.4,plate)
            for dx in (-2.5,2.5):
                post(x+dx,y,53.9,.46,.49,iron)
        for i,(x,y,z) in enumerate([(-27,1,74),(-15,-5,63)]):
            a,c=(x,y,z),(x+15,y+15,z)
            for j,(u,v,w) in enumerate((a,c)):
                top=w+(8.2 if j else 1)
                post(u,v,36,top-36,1.68,cu)
                post(u,v,49,6,2.55,plate)
                post(u,v,54,1,2.63,trim)
                post(u,v,top-5,5,2.36,cu)
                post(u,v,top-.5,.52,2,brass)
                post(u,v,top,.12,1.45,cu)
                for t in range(5):
                    flake((u,v-1.69,55+rng.random()*(top-60)),(1,0,0),(0,0,1.7),rust)
            for u,v,w in (a,c):
                for z in (56,w-5):
                    post(u,v,z,.72,1.93,brass)
                if (u,v)==a[:2]:
                    box(u,v,w-2.1,4.85,4.5,4.85,iron,.42)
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
        center=V((22.5,0,26.7))
        # Salvaged shell plates on a dark inner vessel. Local pole faces the camera.
        group=Matrix.Translation(center)@Matrix.Rotation(pi/2-ELEV,4,'X')
        def skin(a,b,r=15.18):
            return (r*sin(b)*cos(a),r*sin(b)*sin(a),r*cos(b))
        shell=paint('sphere',(.262,.256,.248),.42,.40,.37)
        steel=[shell,plate,paint('tin',(.29,.28,.266),.49,.52),trim,shell]
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=14.78*PX,location=origin+center*PX)
        ball=bpy.context.object
        ball.data.materials.append(dark if broken else iron)
        ball.data.polygons.foreach_set('use_smooth',[True]*len(ball.data.polygons))
        for row,(bottom,top,n) in enumerate([(0,.49,3),(.49,.96,8),(.96,1.4,10),(1.4,2,10)]):
            for j in range(n):
                a0=(j+.3*row)*2*pi/n
                a1=a0+2*pi/n
                r=15.15+.07*((j+row)%3)
                damage=broken and ((row==0 and j!=1) or (row==1 and j in (0,7)))
                if damage:
                    for t in np.arange(0,1,.125):
                        a=a0+(a1-a0)*t
                        mesh([skin(a,top,r),skin(a+.125*(a1-a0),top,r),
                              skin(a+.05,top-rng.uniform(.05,.25),rng.uniform(14.8,16.5))],[(0,1,2)],iron,0)
                    continue
                verts=[skin(a,b,r) for b in np.linspace(bottom+.008,top-.008,7)
                       for a in np.linspace(a0+.012,a1-.012,13)]
                faces=[(i,i+13,i+14,i+1) for i in range(78) if i%13!=12]
                mesh(verts,faces,steel[(j*3+row)%5],0)
                for a in (a0+.072,a1-.072):
                    for b in (bottom+.085,top-.07):
                        if b<.15:continue
                        line(skin(a,b,r),skin(a,b,r+.2),.26,iron)
                        if (j+row)%2:
                            line(skin(a,b,r+.03),skin(a-.033,b+.055,r+.04),.19,rust)
        # Riveted patch bent across the old shell.
        for j in range(6):
            a=-1.18+.092*j
            patch=[skin(u,v,15.42) for u,v in ((a,.35),(a,.79),(a+.094,.79),(a+.094,.35))]
            mesh(patch,[(0,1,2,3)],plate,0)
            if j in (0,5):
                for b in (.42,.72):line(skin(a,b,15.44),skin(a,b,15.75),.34,iron)
        if broken:
            for a,c in [((-4,-3,14.4),(3,-5,15)),((3,-5,15),(6,-3,15.8)),((4,7,13),(2,3,16))]:
                line(a,c,.39,iron)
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
            panel((-13,-11.15),(-4,-3.5),11,11,rust,1.48)
            for z in (16.4,22.8):
                a,c=(-9,-9,z),(13,-14,z)
                tube(a,c,1.74,trim)
                for t in (.05,.14,.82):
                    tube(lerp(a,c,t),lerp(a,c,t+.064),2.22,iron)
                h=15.5 if z==17 else 22.5
                tube((-35,7,h),(-48,10,h),1.58,trim)
                tube((-46,9.54,h),(-45,9.3,h),1.78,iron)
                tube((-48,10,h),(-47.4,9.86,h),1.72,plate)
            for j in range(2):
                for z in (11,22):
                    post(-14+9*j,-13.35+7.65*j,z,.72,.55,trim)
            tube((10,-13,19.6),(16,-10,19.6),4.8,brass,10)
            tube((12,-12,19.6),(13,-11.5,19.6),5,cu,12)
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
        for x,y,z in [(-8,-2,43),(-38,-4,31),(-21,-4,46)]:
            for j in range(16):
                p=V((x+rng.normal()*2,y-1,z+rng.normal()*2))
                line(p,p+V((0,-1,.4)),rng.uniform(.36,1.26),dark if j%2 else oil)
        for a,c in [((-38,-7,35),(-35,-7,31)),((-35,-7,31),(-33,-6,36)),
                    ((-9,-6,40),(-7,-6,46)),((-7,-6,46),(-3,-2,45))]:
            line(a,c,.46,iron)
        for j in range(18):
            flake((-41+rng.normal(),-9.4,14+rng.normal()*2),(2,-.57,0),(0,0,2.3),dark)
    if k in (1,2):
        # Coupled steel tubes, grating, amber beacon and a lattice jib.
        length=23 if k==1 else 13
        base=(-10,-19)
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
        point('lamp',(x,y-1.33,31.35))  # centre of the visible glass face
        point('weld',(-29,-5,37.25))
        point('weld',(-21,-13,19))
        if k==2:
            point('weld',(-10,-6,46))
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

def jpg(name,a):
    import subprocess
    K.png(PATH+name+'.png',a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+name+'.png','--out',DESIGN+name+'.jpg'],check=True)

def read_rgb(path):
    if STEP=='check':
        import subprocess
        out=PATH+'rgb.bmp'
        subprocess.run(['sips','-s','format','bmp',path,'--out',out],check=True,stdout=subprocess.DEVNULL)
        b=open(out,'rb').read()
        w,h=struct.unpack_from('<ii',b,18)
        size=struct.unpack_from('<H',b,28)[0]//8
        pitch=(size*w+3)//4*4
        rgb=np.frombuffer(b,np.uint8,abs(h)*pitch,struct.unpack_from('<I',b,10)[0]).reshape(abs(h),pitch)
        rgb=rgb[:,:w*size].reshape(abs(h),w,size)[:,:,2::-1]
        return rgb[::-1] if h>0 else rgb
    im=bpy.data.images.load(path)
    im.colorspace_settings.name='Non-Color'
    w,h=im.size
    a=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(a)
    return np.rint(a.reshape(h,w,4)[::-1,:,:3]*255).astype(np.uint8)

def family(model):
    row=np.full((656,1840,3),(207,169,116),np.uint8)
    row[:,:576]=model
    for name,index,cx,cy in [('drillrig',4,836,365),('mobile_outpost',8,1310,392),
                              ('cannon_tower',3,1660,410),('cannon_tower',4,1660,339)]:
        data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
        w,h,offset=struct.unpack_from('<iiI',data,44+index*36)
        rgba=np.frombuffer(data,np.uint8,w*h*4,offset).reshape(h,w,4)
        x,y=cx-w//2,cy-h//2
        dst=row[y:y+h,x:x+w]
        dst[:]=np.clip(rgba[...,2::-1]+dst*(1-rgba[...,3:]/255),0,255)
    K.png(PATH+'family.png',1840,656,row.tobytes())

def original():
    a=np.full((CH,CW,3),(207,169,116),np.uint8)
    x,y,p,_=frame(420,0)
    v=a[AY-y:AY-y+len(p),AX-x:AX-x+p.shape[1]]
    v[p>0]=PAL[p[p>0]]
    return a.repeat(4,0).repeat(4,1)

if STEP in ('block','preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP!='render'
    stages=([4] if STEP=='block' else [4,5,2]) if preview else [0,1,2,4,5,6,7,8,9]
    for col,k in enumerate(stages):
        build(k,col)
    w=CW*len(stages)
    if STEP=='block':
        sc.view_layers[0].material_override=material('block',(.28,)*3,var=0,bump=0)
    camera(sc,w,CH,4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 10,transparent=True)
    if preview:
        c=load(PATH+STEP+'.png',vivid=1.13,contrast=1.12,blue=1.5)
        c=np.roll(c,(DY,DX),axis=(0,1))
        a=original()
        b=np.clip(c[...,2::-1]+(1-c[...,3:4]/255)*np.array([207,169,116]),0,255)
        if STEP=='block':
            jpg('outline',np.hstack([a,(a+b)*.5,b]))
        else:
            import subprocess
            subprocess.run(['sips','-z','656','984',DESIGN+'gameview.png','--out',PATH+'goal.png'],check=True)
            family(b[:,:576])
            jpg('comparison',np.hstack([read_rgb(PATH+'goal.png')[:,:640],a,b]))
    if not preview:
        with open(K.R+'bin/HD/'+NAME+'.fx','w') as out:
            for pt in fx:out.write('%s %.3f %.3f %d\n'%pt)
    if preview:sys.exit()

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
        for i,(u,v) in enumerate([(-27,-1-74*CE),(-15,5-63*CE)]):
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
        for j in ([4 if combined is True else combined,k] if combined else [k]):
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
    family(tile(4))
    rows=[np.hstack([pair(k+i) for i in range(3)]) for k in (0,3)]
    rings=np.vstack([np.hstack([tile(k,old)[36:200,128:344] for old in (True,False)]) for k in range(6,10)])
    rows.append(np.hstack([tile(6,combined=True),tile(8,red=True,combined=True),rings]))
    result=np.vstack(rows)
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

    # Compare record keys in order and sprite payloads at their own offsets.
    oldpath=OUT+'/queue/power_station-v1.hds'
    olddata=open(oldpath,'rb').read()
    assert len(data)<=1.3*len(olddata) and data[:20]==olddata[:20]
    for i in range(count):
        j=20+i*36
        assert olddata[j:j+16]==data[j:j+16]
        def payload(d):
            w,h,o=struct.unpack_from('<iiI',d,j+24)
            return d[o:o+5*w*h]
        print(KEYS[i], 'changed' if payload(data)!=payload(olddata) else 'same')
    assert pads[3][...,3].max()==127
    for kind,x,y,stage in points:
        if kind=='lamp':
            b,g,r,a,m=pads[int(stage)][round(4*(AY+float(y))),round(4*(AX+float(x)))]
            print('lamp RGB',stage,r,g,b)
            assert r>200 and g>85 and b<120 and not m
    rows=[np.hstack([tile(i,True),tile(i)]) for i in range(6)]
    for k in range(6,10):
        rows.append(np.hstack([tile(k,True)[24:236],tile(k)[24:236]]))
    panels=[]
    for base in (4,5):
        for red in (False,True):
            panels.append(np.hstack([tile(k,red=red,combined=base)[24:240,116:404] for k in range(6,10)]))
    jpg('states',np.vstack(rows+panels))
    if STEP!='check':return
    # The default 150px ground_check rows crop tall buildings. Use the same
    # five backgrounds at native size, centring both sprites in 320px rows.
    tool=K.R+'art/prototype/ground_check.py'
    args=sys.argv
    sys.argv=[tool,PATH+'grounds.png',oldpath+':4',K.R+'bin/HD/'+NAME+'.hds:4']
    try:
        source=open(tool).read().replace('150 * len(rows)','320 * len(rows)').replace('r * 150 + 80','r * 320 + 164')
        exec(compile(source,tool,'exec'),{'__file__':tool})
    finally:
        sys.argv=args
    if os.path.getmtime(PATH+'grounds.png')>=os.path.getmtime(K.R+'bin/HD/'+NAME+'.hds'):
        grounds=read_rgb(PATH+'grounds.png')
        goal=read_rgb(PATH+'goal.png')[:,:640]
        top=np.hstack([goal,tile(4)[:,40:536],tile(5)[:,40:536]])
        jpg('wasteland',np.vstack([np.pad(top,((0,0),(19,19),(0,0)),constant_values=185),grounds]))

if STEP in ('render','pack','check'):
    if STEP!='check':pack()
    check()
