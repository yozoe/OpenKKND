"""Evolved power station. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'mute_power_station'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[49]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im


# Dock loop 260+32, damaged 324+32, idle 388+32, build 452/456/460, ghost 516+32.
tables={420:[3],356:[4],548:[5],452:[0]*10,456:[1],460:[2],292:[6,7,8,9]}
unique=[(t,0) for t in (420,356,548,452,456,460)]+[(292,i) for i in range(4)]
if STEP=='reference':
    a=np.full((3*152,4*136,3),174,np.uint8)
    font="75557 26227 71747 71717 55711 74717 74757 71111 75757 75717 11244".split()
    for i,(t,f) in enumerate(unique):
        i=i+i//3 if i<6 else i+2
        x,y=i%4*136,i//4*152
        ox,oy,p,im=frame(t,f)
        print(t,f,ox,oy,p.shape,sorted(zip(*np.unique(p,return_counts=True)),key=lambda a:-a[1])[:6])
        v=a[y+9:y+9+len(p),x:x+p.shape[1]]
        v[p>0]=PAL[p[p>0]]
        for j,c in enumerate(str(t)+'/'+str(f)):
            for k,r in enumerate(font[int(c) if c!='/' else 10]):
                for b in range(3):
                    if int(r)&(4>>b):a[y+k+1,x+j*4+b]=0
    a=a[:362].repeat(6,0).repeat(6,1)
    K.png(DESIGN+'original.png',a.shape[1],len(a),a.tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi,radians
V=Vector
CW,CH,AX,AY=160,168,73,78
PATH=OUT+'/'+NAME+'_'
fx=[]

# Distances in original pixels. Draft the roof contours in camera space,
# then extrude along world Z so every palisade stake meets the ground.
def P(x,y,z):
    return V((x,(-y-z*CE)/SE,z))

def project(a):
    return a.x,-a.y*SE-a.z*CE

# Screen pixels from the engine origin. Hall -24..24, ridge -29, front -2..20.
# Tower 21..57, rim -34..-9, foot 22, doorway 24..43 x 1..21.
# Terminals (28,-56),(51,-51) radius 6. Rear winch -26..8 x -62..-18.
# Casks -59..-14 x -20..24. Ramp mouth (-45,48)..(-15,62), root (-9,17)..(21,22).
BLOCK=STEP=='block'
def build(k,col):
    broken=k==4
    rng=np.random.default_rng(491)
    Z=V((0,0,1))
    X=V((1,0,0))
    Y=V((0,1,0))
    # Ash and hemp from mute_mobile_derrick.
    wood=material("split ash",(.156,.094,.056),.87,0,.53,3,.26)
    rope=material("hemp",(.47,.324,.19),.88,0,.52,10,.26)
    hides=[]
    for j,v in enumerate((.66,1.08,.9,1.4,.8)):
        # Exposed canvas before the bones and electrodes cast their shadows.
        if k<3:v*=.65
        m=material(('bare' if k<3 else 'hide')+str(j),(.042*v,.096*v,.349*v),1,0,.42,3,.18)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
        hides.append(m)
    bark=material('charred timber',(.105,.074,.055),.93,0,.65,4,.28)
    oak=material('oak',(.26,.18,.108),.9,0,.51,4,.23)
    bone=material('bone',(.395,.319,.235),.89,0,.32,3)
    metal=material('iron',(.211,.202,.188),.72,.31,.39)
    edge=material('brushed',(.26,.241,.223),.64,.38,.36)
    bronze=material('coil',(.193,.103,.052),.72,.25,.48)
    rust=material('rust',(.174,.066,.029),.85,0,.59)
    dark=material('tar',(.036,.027,.023))
    black=material('burn',(.008,.006,.005))
    def matte(name,rgb,scale=5):
        m=material(name,rgb,.94,0,.66,scale,.19)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.09
        return m
    ash=[matte('coal'+str(i),(.046*v,.032*v,.022*v),12) for i,v in enumerate((.95,1.36,1.83))]
    staves=[matte('stave'+str(i),(.114*v,.068*v,.036*v),11) for i,v in enumerate((.9,1.22,1.55))]
    hoops=matte('oxidised bands',(.144,.135,.123))
    steel=matte('stained steel',(.216,.201,.18),3)
    ramp_red=matte('worn vermilion',(.168,.022,.013),13)
    group=Matrix.Identity(4)
    pieces={}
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

    def ball(a,r,m):
        loft([[V(a)+V((r*cos(t)*cos(j*pi/10),r*cos(t)*sin(j*pi/10),r*sin(t)))
               for j in range(20)] for t in np.linspace(-1.55,1.55,15)],m,0)
    def line(points,r,m):
        for a,c in zip(points,points[1:]):
            tube(a,c,r,m,9,.025)
    def bind(a,r):
        for j in range(3):
            drum(a.z+j*.65,a.z+j*.65+.61,r,rope,14,a.x,a.y)
    def mark(a,kind='weld'):
        x,y=project(a)
        fx.append(f'{kind} {x:.2f} {y:.2f} {k}\n')
    def fort(path,z):
        pts=[P(x,y,z) for x,y in path]
        center=sum(pts,V((0,0,0)))/len(pts)
        prism([(a.x,a.y) for a in pts],0,z-4,dark)
        # Each hide spans two rafters. Cut out faces over the exposed ribs.
        for j,(a,c) in enumerate(zip(pts,pts[1:]+pts[:1])):
            d=c-a
            out=V((d.y,-d.x,0)).normalized()
            n=round(d.length/3.1)
            tube(center-Z*2,a-Z*2,.88,wood)
            def skin(u,v):
                p=center.lerp(a+d*v,u)
                p.z+=1.5-u-1.91*sin(v*pi)*u-1.24*sin(pi*u)+.28*sin(18*v+u*4)*u+.18*sin(2*p.x+p.y)
                if u>.99:p.z-=.81*(1+sin(p.y*12+p.x*7))
                return p
            cloth=hides[((0,3,3,1,0) if z==32 else (1,1,3,3,0,0,1))[j]]
            if broken:
                for v in (.34,.67):
                    tube(center-Z*2.9,a+d*v-Z*2.9,.62,wood)
            for i in range(16):
                v=i/16
                p=skin(1,v)
                mesh([p,p-Z*(.7+1.8*sin(i*9)**2),skin(1,v+.055)],[(0,1,2)],cloth,0)
            for h in range(15):
                for i in range(16):
                    q=[skin(u/15,v/16) for u,v in ((h,i),(h+1,i),(h+1,i+1),(h,i+1))]
                    torn=broken and ((j==1 and 3+sin(i*4)<h and abs(i-7)<2+h*.26+sin(h*5)) or
                                     (j==3 and h>5+i%3 and 3<i<11) or (j==4 and h>6 and 4<i<9))
                    if torn or (h,i,j) in [(13,4,0),(10,9,2),(11,9,2)]:
                        if torn and (i+h)%4==0:
                            mesh([q[0],q[1],q[2]-Z*2.4],[(0,1,2)],cloth,0)
                        continue
                    mesh(q,[(0,1,2,3)],cloth,0)
            line([skin(i/12,0)+Z*.12 for i in range(13)],.23,dark)
            for i in range(2,12):
                t=i/12
                tube(skin(t,0)+Z*.27-out.cross(Z)*.65,skin(t+.02,0)+Z*.28+out.cross(Z)*.65,.135,rope,6,0)
            for i in range(n):
                t=a+d*i/n
                split=broken and ((j==1 and i in (1,2,5)) or (j==0 and i==3))
                h=rng.uniform(-2.5,5.7)+(1.82 if j in (0,1,2) else -1.45)
                foot=V((t.x,t.y,0))
                top=t+Z*(h-(11 if split else 0))+out*rng.uniform(-.55,.55)
                r=rng.uniform(1.12,2.04)
                m=ash[(i*7+j+i//3)%3]
                lean=d.normalized()
                if split:top+=out*2.6
                if j==1 and i in (2,6):r*=.71
                tube(foot,top-Z*1.4,(r+.09,r),m,8)
                for l in range(3):
                    e=top+lean*(l-1)*r*.47
                    high=rng.uniform(.2,3)+(1.35 if l==i%3 else -.7)
                    tube(e-Z*2.6,e+Z*high+out*.27+lean*.25,(r*.57,.055),m if l!=1 else ash[2],6,.035)
                for l in range(7):
                    u=foot+out*(r+.04)+d.normalized()*rng.uniform(-1.1,1.1)
                    u.z=rng.uniform(1,top.z-4)
                    tube(u,u+Z*min(top.z-u.z,rng.uniform(3,14))+out*.05,(.14,.025),black if l%3 else bark,5,0)
            if z>40 and j in (1,2):
                u=out*1.96-Z*14
                tube(a+u,c+u,.77,oak)
                for t in (.06,.45,.52,.94):
                    v=a+d*t+u
                    tube(v,v+d.normalized()*.7,1.05,rope)
        return pts

    if k<5:
        main=fort([(-22,-16),(-11,-1),(22,-2),(23,-20),(2,-26)],32)
        if k:
            fort([(23,-22),(23,-12),(44,-9),(55,-17),(54,-26),(45,-30),(30,-30)],47)
            def flap(s,u,v):
                x=33.6+s*(u*(.45+9.2*v**.6)+max(0,v-.56)*3.4)
                y=1+v*(19+.13*(x-34))+.42*sin(29*u)*v**9
                return P(x,y,max(.2,(23+.13*(x-34)-y)/CE)+.72*sin(13*u+v)*v)
            for s in (-1,1):
                for i in range(12):
                    for j in range(18):
                        if (i,j)==(3,13) or (broken and abs(i-6+s*2)<(j-5)*.37+sin(7*j+s) and 5<j<16+s):continue
                        q=[flap(s,u/12,v/18) for u,v in ((i,j),(i+1,j),(i+1,j+1),(i,j+1))]
                        mesh(q,[(0,1,2,3)],hides[3 if s<0 else 1] if j<16+i%2 else hides[4],0)
                line([flap(s,1,t/9)-Y*.4 for t in range(10)],.75,oak)
                for t in (.32,.63):
                    bind(flap(s,1,t)-Y*.4,.97)
                line([flap(s,0,t/10)-Y*.24 for t in range(11)],.23,rope)
        if k>=2:
            for x in (34,38,42):
                tube(P(x,-21,47),P(x,-29,59),1.05,wood)
                bind(P(x,-25,53),1.33)
        if k>=3:
            for x,y in [(28,-56),(51,-51)]:
                a=P(x,y,94)
                for z,h,r,m in [(46,49,4.4,metal),(49,64,(4,1.62),wood),(64,91,1.08,bronze),(63,65,1.79,edge),(87,89,1.67,dark)]:
                    drum(z,h,r,m,18,x,a.y)
                for j in range(10):
                    v=V((cos(j*.628),sin(j*.628),0))
                    tube(a.y*Y+x*X+49*Z+v*3.94,a.y*Y+x*X+63*Z+v*1.8,.155,oak,6)
                # Hammer depressions and oxidised patches on the lower hemisphere.
                def shell(i,j):
                    t=j*pi/24-pi/2
                    v=V((cos(t)*cos(i*pi/20),cos(t)*sin(i*pi/20),sin(t)))
                    r=6-.39*max(0,1-9*(v-V((.48,-.84,.21))).length_squared)
                    return a+v*(r+.045*sin(i*2+j))
                for j in range(24):
                    for i in range(40):
                        patch=sin(i*.67+j*.45)+cos(j*.78-i*.29)+.26*sin(i*7)
                        mat=rust if patch>1.67 and j<18 else hoops if patch>1.47 else steel
                        mesh([shell(u,v) for u,v in [(i,j),(i+1,j),(i+1,j+1),(i,j+1)]],[(0,1,2,3)],mat,0)
            tips=[(2,-25),(18,-5),(-19,-17),(19,-19),(-8,-4)]
            for i,pt in enumerate(tips):
                a=P(*pt,35+i*.43)
                c=P(*tips[(i+1)%5],35+i*.43)
                d=(c-a).normalized()
                def shaft(l,r):
                    tube(a.lerp(c,l),a.lerp(c,r),(.98,.77),bone)
                if broken and i in (0,2):
                    shaft(0,.33)
                    shaft(.64,1)
                else:shaft(0,1)
                for p,s in [(a,1),(c,-1)]:
                    tube(p,p+d*s*3,(1.38,.89),bone)
                    for v in (-.51,.51):ball(p+Y*v,1.13,bone)
                    for j in (1.6,2.3,3):
                        tube(p+d*s*j,p+d*s*(j+.59),1.34,oak if j==1.6 else rope)
                    line([p+d*s*(4+j*.53)+Z*.89+Y*.23*sin(j*2) for j in range(4)],.1,wood)
        # Corrugated salvage, bent edges and a single flaking uphill arrow.
        def lane(u,v,z):
            ripple=(.48*sin(u*21)+.25*sin(u*34+v*6))*(.4+.6*v)
            if broken:
                ripple+=2.8*max(0,1-abs(u-.12)*7-abs(v-.81)*8)+2.3*max(0,1-abs(u-.87)*6-abs(v-.46)*8)
            return P(-9+30*u-36*v+.47*sin(v*19)*abs(2*u-1)**5,
                     17+5*u+(32+8*u)*v+.65*sin(u*14)*v**8-ripple,z+ripple/CE)
        def panel(l,r,a,c,h,m):
            q=[lane(u,v,h) for u,v in ((l,c),(r,c),(r,a),(l,a))]
            loft([[p-Z*.53 for p in q],q],m,0)
        sheet=material('weathered deck',(.268,.258,.244),.79,.28,.38)
        for i in range(60):
            for j in range(50):
                u,v=i/60,j/50
                m=sheet if i not in (0,1,58,59) else edge
                if broken and (abs(i*.5-4.6)+abs(j*.5-19)*.85<3.4+.35*sin(i*4+j) or
                               abs(i*.5-25)+abs(j*.5-12)*1.2<3.1+.4*sin(j*5)):
                    continue
                h=2.5+(i in (0,1,58,59))*.43
                panel(u,u+1/60,v,v+.02,h,m)
        # Thin paint lies on the bent sheet. The point faces the docking axle.
        for j in range(48):
            def paintpoint(t,u):
                width=.078 if j<29 else .254*(48-t)/19
                q=.49+width*(u/10-1)
                v=.787-.0115*t-.17*(q-.49)
                return lane(q,v,2.72)
            for i in range(20):
                if (i in (0,19) and (i+7*j)%13<3) or (i-6)**2+(j-13)**2<4 or (i-15)**2+(j-33)**2<3 or (i*23+j*13)%69==3:continue
                v=[paintpoint(t,u) for t,u in ((j,i),(j,i+1),(j+1,i+1),(j+1,i))]
                mesh(v,[(0,1,2,3)],ramp_red,0)
        for i in range(155):
            u=rng.choice([.044,.956,.5])+rng.normal()*(.106 if i%4 else .2)
            if not .005<u<.986:continue
            v=rng.uniform(.03,.985)
            a=lane(u,v,2.72+.43*(u<.033 or u>.967))
            tube(a,a+Z*.065,rng.uniform(.07,.47),rust if i%3 else edge,6,0)
        for u in (.06,.94):
            for v in np.arange(.08,1,.16):
                a=lane(u,v,2.49)
                tube(a,a+Z*.44,.49,dark,6)
        if k:
            for x in (-7,9):
                box(x,-27,0,3.6,11,14,metal,.48)
                tube((x,-32,9),(x,-33,9),1.24,edge,6)
                box(x,-28,13,3.9,9,1.6,edge)
            tube((-9,-26,11),(11,-26,11),2,edge)
            tube((2,-23,11),(-3,-30,11),5.3,metal)
            tube((-3,-30,11),(-4,-32,11),4.2,bronze if k>=2 else edge)
            tube((-4,-32,11),(-4.3,-32.6,11),2.1,wood,8)
        if k>=2:
            for idx,(x,y,z) in enumerate([(-36,-21,0),(-21,-23,0),(-27,-21,17),(-54.85,-18,7),(-33,-6,0)]):
                if idx==3:
                    if k==2:continue
                    group=pivot((x,y,z),-90,'X') @ pivot((x,y,z),54,'Y')
                def radial(j,r,h):
                    t=j*pi/9
                    return V((x+r*cos(t),y+r*sin(t),z+h))
                drum(z,z+(8.7 if broken else 15.4),5.92,black,18,x,y)
                for j in range(18):
                    cut=(idx==1 and j==14) or (broken and j in (11,12,15))
                    h=rng.uniform(16.5,17.35)-(4+2*sin(idx+j*3) if cut else 0)
                    rings=[]
                    for t,r in [(0,6.44),(8,7),(h,6.51)]:
                        rings.append([radial(j+u,r+v,t) for u,v in ((.03,-.7),(.03,0),(.98,0),(.98,-.7))])
                    loft(rings,staves[(j+idx+j//2)%3],.058)
                    tube(radial(j+.4,6.98,7),radial(j+.54,6.71,h-1),(.12,.01),dark,5,0)
                    for t in (3,12.8):
                        if broken and 10<j<14 and idx<3:continue
                        r=7.12
                        loft([[radial(j+u,r+v,t+b) for u,v in ((0,-.5),(0,0),(1,0),(1,-.5))] for b in (0,1.56)],hoops,.05)
                        if j%3==0:ball(radial(j,7.13,t+.7),.38,bronze)
                if idx==3:
                    for j in range(-5,6,2):
                        box(x+j,y,z-.32,1.89,2*(37-j*j)**.5,.48,staves[j%3])
                for j in range(-5,6,2):
                    d=(35-j*j)**.5
                    if broken and (j in (1,3) or j==-1 and idx%2):
                        for side in (-1,1):
                            end=side*d
                            # Splintered lid halves expose the shaded barrel interior.
                            for l in range(4):
                                u=x+j-.95+.475*l
                                q=side*(1.55+sin(idx*4+j+l*2)+.53*sin(l+j))
                                r=side*(2.2+.81*cos(idx*3+l*4))
                                prism([(u,y+end),(u+.475,y+end),(u+.475,y+r),(u,y+q)][:: -side],
                                      z+15.4+.27*sin(j+l),.68,staves[j%3],.03)
                        continue
                    box(x+j,y,z+15.47,1.92,2*d,.74,staves[j%3])
                group=Matrix.Identity(4)
        if k>=3:
            for j in range(4):
                line([V((21+3*cos(t),-34+3*sin(t),.6+j*.92+.22*sin(t*3))) for t in np.linspace(0,2*pi,17)],.52,rope)
            for j in range(12):
                t=j*pi/6
                a=V((28,-34,0))
                b=V((cos(t),sin(t),0))
                tube(a+b*2.1,a+b*2.9+Z*6,.81,metal,7)
            drum(0,4,2.41,dark,16,28,-34)
            for h in (1,5):
                line([V((28+(.14*h+2.9)*cos(t),-34+(.14*h+2.9)*sin(t),h)) for t in np.linspace(0,2*pi,13)],.32,bronze)
        if k in (1,2):
            # Work platform at the left shoulder, shrinking to a single bay.
            x=-32 if k==1 else 43
            y=-17 if k==1 else -27
            w=18 if k==1 else 12
            for i in (0,w):
                line([V((x+i,y,0)),V((x+i-.42,y,12)),V((x+i+.78,y+.13,23)),V((x+i+.65,y,30))],1.15,wood)
                for z in (13,22):
                    bind(V((x+i+.43,y,z)),1.38)
            for j in range(3):
                box(x+w/2,y+j*2,13,w+3,1.87,1.28,wood)
            tube((x,y,3),(x+w,y,14),.89,bone)
            tube((x-1,y,23),(x+w+1,y,23),.86,wood)
            if k==1:
                tube((x,y,29),(x+12,y,33),1.25,wood)
                tube((x+10,y,32),(x+10,y,20),.48,rope)
                tube((x+10,y,16),(x+10,y,21),(3.32,2.1),material("stone",(.16,.141,.119),.95,0,.52),6)
                bind(V((x+10,y,17)),3.05)
            if k==2:x+=w
            a=V((x,y,30))
            drum(29,33,(1.45,3),dark,10,x,y)
            drum(33,33.8,3.1,metal,10,x,y)
            drum(33.8,34,2.57,black,10,x,y)
            for j in range(8):
                t=pi*j/4
                tube(a+V((1.9*cos(t),1.9*sin(t),0)),a+V((3*cos(t),3*sin(t),3.3)),.32,bronze)
            mark(V((x,y,34)),'fire')
            for a in [main[1],P(32,-11,47),V((-7,-32,14))]:
                mark(a)
    else:
        # The drum and eccentric crank share one rotating local frame.
        for x,s in [(-23,-1),(3,1)]:
            root=V((x+s*1.7,9,19))
            mid=V((x-s*.55,9,51))
            tip=V((x+s*.85,9,81))
            tube(root,mid,(4.35,3.51),staves[1],9)
            for j in range(7):
                v=V((sin(j*.47-1.4),-cos(j*.47-1.4),0))
                tube(root.lerp(mid,.17)+v*4.19,mid+v*3.48,(.22,.04),dark,6)
                tube(mid+v*3.68,tip+v*3.09,(.18,.03),bark,6)
            tube(mid-Z*2,tip,(3.66,3.07),staves[1],9)
            if s<0:
                tube(root-X*3,mid-Z*13,(5.23,3.42),staves[0],9)
                # The embedded sill bridges the post to the rear of the hall.
                tube(P(-30,-20,21),P(-17,-19,21),(3.3,2.4),staves[0],9)
                bind(V((-26,9,23)),5.05)
            for z in (26,46,72):
                p=root.lerp(mid,(z-15)/36) if z<51 else mid.lerp(tip,(z-51)/30)
                bind(p,4.25 if z<51 else 3.69)
            tube((x,6,60),(x,5,60),1.13,metal,6)
        group=pivot((-1,8,60),[310,40,130,220][k-6],'X')
        tube((-27,8,60),(7,8,60),4,metal)
        for x in (-21,-4):
            tube((x,8,60),(x+2,8,60),8.5,metal)
            for j in range(10):
                a=V((x+1,8+8.49*cos(j*pi/5),60+8.49*sin(j*pi/5)))
                ball(a,.56,bronze)
        for j in range(10):
            def wrap(t):
                return V((-18.35+j*1.5,8+6.57*cos(t),60+6.57*sin(t)))
            line([wrap(t) for t in np.linspace(0,2*pi,33)],.72,rope)
            # Worn segments rotate with each turn.
            t=.39*j+.52*sin(j*3)
            line([wrap(u)+V((0,.21*cos(u),.21*sin(u))) for u in np.linspace(t,t+.55,6)],.56,oak)
        tube((-5,8,60),(-5,8,77.5),1.68,bronze)
        tube((-9,8,77.5),(-2,8,77.5),1.74,edge)
        ball((-7,8,77.5),2.25,bone)
        group=Matrix.Identity(4)
        plasma=material('plasma',(.01,.72,.95))
        bs=plasma.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(.19,.67,1,1)
        bs.inputs['Emission Strength'].default_value=1.52
        points=[[(33,-53),(37,-49),(40,-51),(46,-46)],
                [(34,-55),(37,-58),(39,-54),(45,-54)],
                [(34,-58),(36,-61),(43,-60),(47,-56)],
                [(32,-60),(40,-65),(46,-64),(50,-57)]][k-6]
        arc=[P(x,y,93) for x,y in points]
        for j,centre in [(0,P(28,-56,93)),(-1,P(51,-51,93))]:
            dx,dy=project(arc[j]-centre)
            arc[j]=centre+(arc[j]-centre)*(5.68/math.hypot(dx,dy))
        line(arc,.51,plasma)
        line([arc[0],arc[1]+Y*1.6,arc[2]+X*1.8,arc[3]],.18,plasma)
    for (mat,b),(verts,faces) in pieces.items():
        if BLOCK: mat=material("grey",(.26,)*3,var=0,bump=0)
        obj=mesh_object(mat.name,verts,faces,mat,False)
        obj.location=ground(CW*col+AX,AY)
        if b:
            mod=obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('block','preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    seq=[3,6] if BLOCK else [3,4,6] if preview else [0,1,2,3,4,6,7,8,9]
    for i,k in enumerate(seq):build(k,i)
    w=CW*len(seq)
    mesh_object('earth',[(-10,-40,0),(w*PX+20,-40,0),(w*PX+20,20,0),(-10,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview or BLOCK else 10,transparent=True)
    if STEP=="render":open(K.R+'bin/HD/'+NAME+'.fx','w').writelines(fx)


def over(a,b):
    # Premultiplied foreground a over b.
    out=a.copy()
    out[...,:4]=np.minimum(255,a[...,:4]+np.rint(b[...,:4]*(1-a[...,3:4]/255)))
    out[...,4]=np.where(a[...,3]>127,a[...,4],b[...,4])
    return out

def pack():
    sheet=load(PATH+'render.png',vivid=1.05,contrast=1.06,blue=1.35)
    cells=[a.copy() for a in np.split(sheet,9,axis=1)]
    cells.insert(5,None)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    # Restrict catcher pixels to the first few pixels outside the footprint.
    # The materials and their contact shading stay untouched.
    for c in cells[:5]:
        shadow=(c[...,:3].max(-1)<6)&(c[...,3]<251)
        solid=(~shadow)&(c[...,3]>220)
        fade=np.zeros_like(x)
        for d in range(1,25):
            fade+=np.roll(solid,(d//3,d),(0,1))*(.55/24)
        c[shadow,:4]=np.rint(c[shadow,:4]*fade[shadow,None])
        c[c[...,3]<15]=0
    base=cells[3].copy()
    for i,c in enumerate(cells):
        if i==5:continue
        c[c[...,3]<15]=0
        if i>=6:
            # Copy only the original background strips. Both terminals and the
            # roof remain registered even when the arc changes height.
            c[c[...,3]<115]=0
            c[...,4]=0
            win=(x>=-34)&(x<10)&(y<-16)
            tips=(x>=21)&(x<57)&(y<-32)
            c[~(win|tips)]=0
            # Both roofs occlude the drum supports. No intact roof pixels
            # are copied over torn hide on the damaged version.
            c[win & (base[...,3]>120)]=0
            c[tips]=over(c[tips],base[tips])
            c[c[...,3]<100]=0
    ghost=base.copy()
    ghost[win]=over(base[win],cells[6][win])
    ghost[ghost[...,3]<145]=0
    rgb=ghost[...,:3].astype(float)
    grey=rgb.mean(-1,keepdims=True)
    ghost[...,:3]=np.rint(.5*(.68*rgb+.32*grey))
    ghost[...,3]=np.rint(ghost[...,3]*.5)
    cells[5]=ghost
    rng=np.random.default_rng(49)
    # Continuous value noise at two scales, plus individual HD grains.
    def soil_noise(n):
        g=rng.normal(size=(len(x)//n+2,len(x[0])//n+2))
        def interp(a):
            u=a/n
            t=u%1
            return u.astype(int),t*t*(3-2*t)
        (j,v),(i,u)=map(interp,np.indices(x.shape))
        return ((1-u)*g[j,i]+u*g[j,i+1])*(1-v)+((1-u)*g[j+1,i]+u*g[j+1,i+1])*v
    grain=soil_noise(6)
    broad=soil_noise(19)
    grit=rng.normal(size=x.shape)
    r=np.hypot((x-2)/65,(y-32+.17*x)/43)
    dirt=np.clip((1-r+.039*grain+.025*broad+.033*grit)*4.4,0,.82)*np.clip((1.1-r)*7,0,1)
    soil=np.clip(np.array([49,93,145])+(grit*10+grain*8+broad*9)[...,None],0,255)
    for i in range(560):
        j,k=rng.integers(8,np.array(x.shape)-8)
        if not .48<r[j,k]<1: continue
        area=np.s_[j-7:j+8,k-7:k+8]
        dx,dy=np.mgrid[-7:8,-7:8][::-1]
        radius=rng.uniform(1.1,4.8)
        u=(dx+dy*rng.uniform(-.5,.5))/radius
        v=dy/(radius*.72)
        # Ground shadow, chipped face and sunlit upper edge.
        m=np.clip((1.17-np.hypot(u-.31,v-.52))*3,0,1)
        soil[area]*=1-.42*m[...,None]
        w=np.clip((1.07-np.hypot(u,v)+.081*grit[area])*3,0,1)
        rock=np.array([77,99,125])+rng.uniform(-17,23)+np.where(u+v<-.38,49,-17)[...,None]+grit[area][...,None]*7
        soil[area]+=w[...,None]*(rock-soil[area])
    soil=np.clip(soil,0,255)
    pigment=soil
    soil=np.zeros_like(base)
    soil[...,3]=np.rint(255*dirt)
    soil[...,:3]=np.rint(dirt[...,None]*pigment)
    for i in (3,4):cells[i]=over(cells[i],soil)
    p=Pack()
    assert {frame(t,f)[3] for t,f in unique}=={
        o for o,h in L.h.items() if h==b'TRPS' and BASE+1248<=o<BASE+1368}
    # The dock handler uses index zero, absent from the finished building.
    for t in (420,356):
        ptr=L.u(L.u(L.u(BASE+t)+4)+24)
        while L.u(ptr)!=0xffffffff:
            assert L.u(ptr)!=0
            ptr+=16
    for t,seq in tables.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,i in enumerate(seq):
            p.add(NAME,49,t,8 if t not in (452,456,460) else 0,f,cells[i],0,0,(CW,CH),(AX,AY))
    assert len(p.found)==10
    p.save(NAME)

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,n,paint=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale,n)==(b'KHDS',1,4,10)
    records={}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        arr=np.frombuffer(data,np.uint8,5*cw*ch,o)
        c=np.empty((ch,cw,5),np.uint8)
        c[...,:4]=arr[:4*cw*ch].reshape(ch,cw,4)
        c[...,4]=arr[4*cw*ch:].reshape(ch,cw)
        records[v,w,h,m]=x,y,c
    points=[line.split() for line in open(K.R+'bin/HD/'+NAME+'.fx')]
    def box(m):
        y,x=np.nonzero(m)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
    def tile(t,f,old=False,team=False,combo=False):
        a=np.full((CH*4,CW*4,3),[212,174,118],np.uint8)
        for tab,j in ([(356 if t==356 else 420,0),(292,f)] if combo else [(t,f)]):
            ox,oy,p,im=frame(tab,j)
            w,h,v=K.raw_hash(L,im)
            x,y,c=records[v,w,h,L.u(im+4)&1]
            x+=(AX-ox)*4
            y+=(AY-oy)*4
            if old:
                dst=a[::4,::4][AY-oy:AY-oy+h,AX-ox:AX-ox+w]
                dst[p>0]=PAL[p[p>0]]
                continue
            if not combo:
                orig=box((p>0)&(p<188))-[ox,oy]*2
                hd=(box(c[...,3]>(96 if t==548 else 220))+[x,y]*2)/4-[AX,AY]*2
                print('OUTLIER' if max(abs(hd-orig))>2 else 'bounds',tab,j,orig,hd)
            dst=a[y:y+len(c),x:x+c.shape[1]]
            rgb=c[...,2::-1].astype(int)
            alpha=c[...,3:4].astype(int)
            if team:
                light=rgb@[2,3,1]
                target=PAL[26].astype(int)
                dyed=np.minimum(alpha,light[...,None]*target//(PAL[10]@[2,3,1]))
                rgb+=np.trunc((dyed-rgb)*c[...,4:5]/255).astype(int)
            dst[:]=np.clip(rgb+dst*(255-alpha)//255,0,255)
        if old:return a[::4,::4].repeat(4,0).repeat(4,1)
        if t in (456,460):
            for kind,u,v,k in points:
                if int(k)!=tables[t][0]:continue
                x,y=round(4*(AX+float(u))),round(4*(AY+float(v)))
                color=[255,68,0] if kind=='fire' else [0,255,181]
                a[y-2:y+2,x-9:x+10]=a[y-9:y+10,x-2:x+2]=color
        return a
    def pair(t,f):
        a=np.hstack([tile(t,f,True),tile(t,f)])
        if t==292:
            a=np.hstack([b[24:256,130:530] for b in np.split(a,2,axis=1)])
            return a
        return a.reshape(CH*2,2,CW*4,2,3).mean((1,3)).astype(np.uint8)
    rows=[]
    for i in [0,3]:
        row=np.hstack([pair(*q) for q in unique[i:i+3]])
        rows.append(row.reshape(336,6,320,3)[:,:,24:288].reshape(336,1584,3))
    for i in [0,2]:
        rows.append(np.hstack([pair(292,i),pair(292,i+1)])[:,8:-8])
    rows.append(np.hstack([tile(292,0,combo=True)[32:640],tile(292,3,team=True,combo=True)[32:640]]))
    # Preserve aspect ratios in the final reduction.
    a=np.vstack([np.pad(r,((0,0),((1584-r.shape[1])//2,)*2,(0,0)),mode='edge') for r in rows])
    K.png(PATH+'check.png',a.shape[1],len(a),a.tobytes())
    import subprocess
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)



    backup=PATH+'pass1.hds'
    if not os.path.isfile(backup):backup=PATH+'old.hds'
    if not os.path.isfile(backup):backup=K.R+'art/prototype/out/queue/'+NAME+'-v1.hds'
    previous=open(backup,'rb').read()
    oldrecords={}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',previous,20+36*i)
        c=np.frombuffer(previous,np.uint8,4*cw*ch,o).reshape(ch,cw,4)
        oldrecords[v,w,h,m]=x,y,c
    assert list(oldrecords)==list(records) and len(data)<=1.3*len(previous)
    for key,(x,y,c) in records.items():
        assert not np.array_equal(c[:,:,:4],oldrecords[key][2])
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    def pad(a,w):
        return np.pad(a,((0,0),((w-a.shape[1])//2,(w-a.shape[1]+1)//2),(0,0)),mode='edge')
    states=[np.hstack([half(tile(t,f,old)) for t,f in unique[i:i+3] for old in (True,False)]) for i in (0,3)]
    for t in (420,356):
        for j in (0,2):
            states.append(np.hstack([tile(t,i,old=old,combo=True)[28:368,60:540] for i in (j,j+1) for old in (True,False)]))
    jpg(DESIGN+'states',np.vstack(states))
    # Inspect every packed pose at native HD resolution and at original scale.
    poses=[tile(t,0) for t in (548,452,456,460)]
    poses.extend(tile(t,f,combo=True) for t in (420,356) for f in range(4))
    for i in range(0,len(poses),4):
        jpg(PATH+'detail'+str(i//4),np.vstack([np.hstack(poses[j:j+2]) for j in (i,i+2)]))
    sheet=np.vstack([np.hstack(poses[j:j+4]) for j in range(0,len(poses),4)])
    jpg(PATH+'native',half(half(sheet)))
    def composed(t=420,src=records):
        a=np.zeros((CH*4,CW*4,5),np.uint8)
        for tab in (t,292):
            ox,oy,_,im=frame(tab,0)
            w,h,v=K.raw_hash(L,im)
            x,y,c=src[v,w,h,L.u(im+4)&1]
            x+=(AX-ox)*4
            y+=(AY-oy)*4
            dst=a[y:y+len(c),x:x+c.shape[1]]
            dst[:,:,:4]=np.minimum(255,c[:,:,:4].astype(float)+dst[:,:,:4]*(1-c[:,:,3:4]/255))
        return a
    a=composed()
    row=neighbours(a)
    width=row.shape[1]
    first=np.hstack([drawing(),backdrop(a),backdrop(composed(356))])
    grounds=[(214,174,125),(149,80,52),(94,118,63),(47,39,34)]
    before=composed(src=oldrecords)
    last=np.hstack([half(backdrop(c,bg))[:,32:288] for bg in grounds for c in (before,a)])
    jpg(DESIGN+'wasteland',np.vstack([pad(first,width),row,pad(last,width)]))


def jpg(path,a):
    import subprocess
    K.png(PATH+'proof.png',a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',PATH+'proof.png','--out',path+'.jpg'],check=True)

def drawing():
    import subprocess
    subprocess.run(['sips','-z','600','900','-s','format','bmp',DESIGN+'gameview.png','--out',PATH+'drawing.bmp'],check=True)
    b=open(PATH+'drawing.bmp','rb').read()
    a=np.frombuffer(b,np.uint8,600*900*3,54).reshape(600,900,3)[:,:,::-1]
    if struct.unpack_from('<i',b,22)[0]>0:a=a[::-1]
    return np.pad(a[:,:555],((36,36),(42,43),(0,0)),mode='edge')

def backdrop(c,bg=(205,167,115)):
    return (c[...,2::-1]+(1-c[...,3:4]/255)*bg).clip(0,255).astype(np.uint8)

def neighbours(a):
    row=[]
    for name,i in [('clanhall_wagon',2),('mute_mobile_derrick',3),('mute_drillrig',3),('war_mastodon',2),('berserker',0)]:
        d=open(K.R+'bin/HD/'+name+'.hds','rb').read()
        w,h,o=struct.unpack_from('<2iI',d,44+36*i)
        row.append(np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4))
    row.insert(2,a[32:616,32:556,:4])
    return backdrop(np.hstack([np.pad(c,((584-len(c),0),(0,0),(0,0))) for c in row]))

if STEP in ('compare','outline','block','preview'):
    block=STEP in ('outline','block')
    cells=np.split(load(PATH+('block' if block else 'preview')+'.png',1.05,1.06,1.35),2 if block else 3,1)
    x,y,p,_=frame(420,0)
    a=np.full((CH,CW,3),160,np.uint8)
    a[AY-y:AY-y+len(p),AX-x:AX-x+p.shape[1]][p>0]=PAL[p[p>0]]
    a=a.repeat(4,0).repeat(4,1)
    model=cells[0]
    b=backdrop(model)
    if block:
        jpg(DESIGN+'outline',np.hstack([a,(a*.5+b*.5),b]))
    else:
        model=over(model,cells[-1])
        mask=(model[...,4]>128)&(model[...,3]>242)
        print('Team mean',model[mask,2::-1].mean(0))
        row=neighbours(model)
        top=np.hstack([drawing(),a,backdrop(model)])
        jpg(PATH+'compare',np.vstack([np.pad(top,((0,0),(0,row.shape[1]-1920),(0,0)),mode='edge'),row]))

if STEP in ('render','pack'):
    pack()
    check()
