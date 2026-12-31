"""Evolved menagerie. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'menagerie'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[42]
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


# Construction lookup 428 uses consecutive slots, the others use slot eight.
# 428 frames 0..9 repeat the foundation, 432:0 walls, 436:0 first two posts.
# 396:0 complete, 332:0 damaged, 524:0 placement. No overlay in this MOBD.
TABLES = {428:10,432:1,436:1,396:1,332:1,524:1}
if STEP=='reference':
    pic=np.full((312,420,3),172,np.uint8)
    for i,(t,n) in enumerate(TABLES.items()):
        x,y=140*(i%3),156*(i//3)
        original(pic,x+70,y+72,t,0)
        label=str(t)+'/0'+('-9' if n>1 else '')
        for j,d in enumerate(label):
            bits=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,4772,448]['0123456789/-'.index(d)]
            for k in range(15):
                if bits&(16384>>k):pic[y+3+k//3,x+4+j*4+k%3]=20
    K.png(DESIGN+'original.png',2520,1872,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()
from common import *
from vehicles import place
from hdpack import Pack, load
from math import sin,cos,pi
V=Vector
CW,CH,AX,AY=160,164,80,74
PATH=os.path.join(OUT,NAME+'_')
# Survey (screen pixels from placement). Floor corners (-23,-6), (36,13),
# (15,36), (-44,16). Ramp width 34, end (-52,38)..(-20,48).
# Wall feet below, rear crest y=-37..-21. Skull bounds L,T,R,B:
# (-40,-50,-24,-39), (-13,-60,1,-48), (-63,-34,-37,-21), (31,-44,55,-32).
BLOCK=STEP=='block'
FX=[]
def build(k):
    broken=k==4
    rng=np.random.default_rng(42)
    u=rng.uniform
    # Split ash and hemp from mute_mobile_derrick, with greyer sun-bleached bone.
    pole=material("split ash",(.156,.094,.056),.87,0,.53,3,.26)
    cord=material("hemp",(.44,.295,.17),.88,0,.52,10,.26)
    ivory=material("bone",(.42,.36,.276),.94,0,.32,9,.22)
    teeth=material("fang",(.49,.433,.336),.94)
    bark=material('bark',(.066,.042,.028),.94,0,.78,11,.36)
    iron=material('iron',(.084,.079,.074),.6,.55)
    rust=material('oxide',(.198,.068,.022),.77,.22)
    blue=material('paint',(.025,.084,.321),.99,0,.31,7,.26)
    rim=material('fade',(.042,.108,.366),.97,0,.33,9,.26)
    chalk=material('chalky blue',(.035,.093,.295),.98,0,.23,6,.19)
    crest=material('sun lip',(.048,.125,.373),.97,0,.24,8,.21)
    cut=material('scored clay',(.56,.443,.29),.96,0,.32,9,.24)
    shale=material('clay',(.147,.095,.067),.92,0,.64,9,.38)
    grey=material('weathered',(.158,.132,.103),.91,0,.61,8,.34)
    char=material('soot',(.012,.008,.006),.97)
    straw=material('straw',(.43,.226,.073),.94)
    planks=[material('board'+str(j),tuple(c*r for c in (.087,.067,.054)),.95,0,.63,11,.26)
            for j,r in enumerate((.67,.88,1,1.22))]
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

    def pt(x,y,z=0):
        return V((x,-y/SE,z))
    def effect(p,kind='weld'):
        FX.append((kind,p.x,-p.y*SE-p.z*CE,k))
    def rock(p,r,m,n=10):
        loft([[p+V((r[0]*cos(a)*sin(t),r[1]*sin(a)*sin(t),-r[2]*cos(t)))
               for a in (2*pi*j/n for j in range(n))]
              for t in (.16,.72,1.32,1.92,2.45,2.98)],m,0)

    def floor(x,y,z):
        return pt(-23+x-.525*y,-6+x*.323+.61*y,z)
    left=[(-44,28),(-45,11),(-31,-3),(-6,-10)]
    right=[(35,2),(37,18),(18,34),(-4,41)]
    # Clip each course of planking at the two walls in local deck coordinates.
    contour=left+right
    hull=[((x+23+.525*(y+6)/.61)/(1+.525*.323/.61),(y+6-.323*(x+23))/(.61+.323*.525)) for x,y in contour]
    if k>=3:
        prism([tuple(pt(x,y)[:2]) for x,y in reversed(contour)],0,1.5,char)
    def span(y):
        xs=[a+(c-a)*(y-b)/(d-b) for (a,b),(c,d) in zip(hull,hull[1:]+hull[:1]) if min(b,d)<=y<max(b,d)]
        return (min(xs),max(xs)) if xs else (7,39)
    def board(l,r,y,d,h,m,slope=0):
        def top(x,t):
            return floor(x,t,h-slope*(t-y))
        a,b=l
        c,e=r
        # The split follows the fibres inward from the butt joint.
        split=13<b<45 and (round(y) in (5,14,19,32,49,61))
        points=[(a,y),(b,y)]
        if split:
            chip=.57+.42*sin(y*1.7)
            points.extend([(b-.22,y+.19*d),(b-3.42*chip,y+.32*d),(b-.98,y+.39*d),
                           (b-1.3*chip,y+.64*d),(b-4.21*(1.26-chip),y+.72*d),(b-.45,y+.79*d)])
        points.extend([(e,y+d),(c,y+d)])
        points.reverse()
        loft([[top(x,t)-V((0,0,z)) for x,t in points] for z in (min(h-.23,1.34),0)],m,.17)
        if BLOCK:return
        # Open seams, pale splintered edges and a few nail heads on each board.
        tube(top(a,y+.06),top(b,y+.06),.194,char,5,0)
        for index in range(3):
            x=u(a,a+.67*(b-a))
            tube(top(x,y+.34),top(min(b,x+u(3,11)),y+.34),(.165,.04),cord,5,0)
        for edge in (.14,.86):
            for x in (a*(1-edge)+c*edge+1.2,b*(1-edge)+e*edge-1.2):
                if split and x>b-2:continue
                p=top(x,y+d*edge)
                tube(p,p+V((0,0,.14)),.29,iron,7,.04)
        scuff=np.random.default_rng(round(5000+y*27+a)).uniform
        for _ in range(26):
            t=scuff(.09,.94)
            lo=max(a*(1-t)+c*t,23-scuff(6,18))
            hi=min(b*(1-t)+e*t-(4.4 if split else .45),23+scuff(9,20))
            if hi-lo<2:continue
            x=scuff(lo,hi-1)
            tube(top(x,y+t*d),top(min(hi,x+scuff(2,12)),y+t*d+.09),
                 (scuff(.1,.27),.04),grey if scuff()<.8 else cord,5,0)
        for j in range(int(b-a)):
            t=u(.02,.98)
            x=u(a*(1-t)+c*t,b*(1-t)+e*t)
            end=min(b*(1-t)+e*t,x+u(1,9))
            if end-x<.3:continue
            p=top(x,y+t*d)
            q=top(end,y+t*d+u(-.13,.13))
            width=u(.074,.208)
            if split and end>b-4.25:continue
            tube(p,q,(width,.016),[grey,bark,pole,char][j%4],4,0)
    if k<3:
        for j in range(8):
            for i in range(3):
                cuts=(-.78,17+4*sin(j*5),41+6*cos(j*4),59.1)
                ends=(cuts[i],cuts[i+1]-.07)
                board(ends,ends,j*4.75,4.69,1.15,planks[(i+j)%4])
    else:
        for j in range(13):
            y=-12+j*4.4
            a,b=span(y)
            c,d=span(y+4.4)
            mid=(max(a,c)+min(b,d))*.5+u(-6,6)
            gap=11 if broken and j in (7,8) else 1.03 if j in (6,10,12) else .35
            board((a,mid),(c,mid-.2),y,4.34,(2.09 if j==9 else 3)+u(-.12,.12),planks[j%4])
            board((mid+gap,b),(mid+gap-.2,d),y,4.34,3+u(-.12,.12),planks[(j+2)%4])
        for j in range(2):
            y=44.8+3.5*j
            a,b=span(y)
            c,d=span(y+3.5)
            board((39,b),(39,d),y,3.44,2.83-.4*j,planks[1],.107)
            board((a,7),(c,7),y,3.44,2.83-.4*j,planks[2],.107)
        for x in (7.8,38.2):
            loft([[floor(x+dx,y,z) for dx,y in ((-1,69),(1,69),(1,44),(-1,44))] for z in (0,.48)],bark)
        for j in range(6):
            board((7,39),(7,39),44.8+j*4.05,4,3-j*.43,planks[(j+1)%4],.105)
    rng=np.random.default_rng(77)
    u=rng.uniform
    def wall(line,high=False):
        u=np.random.default_rng(33+len(line)).uniform
        loops=[]
        for j,(a,b) in enumerate(zip(line,line[1:])):
            a,b=pt(*a),pt(*b)
            n=round((b-a).length)
            d=(b-a)/n
            normal=V((d.y,-d.x,0)).normalized()
            for i in range(n+int(j==len(line)-2)):
                p=a+d*i
                h=np.interp(i/n,[0,.04,.23,.34,.5,.59,.67,.76,.91,1],[36,39,38,33,38,34,38,32,36,34]) if high else 16
                h+=u(-.86,.86)
                if broken:h-=max(0,(14 if high else 8)-abs(p.x-(23 if high else 11))*2)
                loops.append([p+normal*t+V((0,0,z)) for t,z in ((3,0),(2.5,h),(-2.5,h),(-3,0))])
                if k in (1,2) and ((high and i==(12 if k==1 else 36)) or (not high and j==1 and i==n//2)):
                    effect(p+V((0,0,h)))
        if BLOCK:
            loft(loops,blue,.12)
            return
        # Coherent chips in the paint, deepest at the base. Round the lip into the two faces.
        rows=[]
        for i,(a,b,c,d) in enumerate(loops):
            e=(b-c).normalized()
            z=V((0,0,1))
            row=[a.lerp(b-z,t/20)+e*u(-.24,.24) for t in range(21)]
            row.extend([b-.52*e,b.lerp(c,.5)+z*u(0,.48),c+.52*e])
            row.extend([d.lerp(c-z,t/20)+e*u(-.24,.24) for t in range(20,-1,-1)])
            rows.append(row)
        # Gouge the inner face, with a narrow light-catching clay facet.
        def score_face(i,j,face,paint):
            if not high or j>=20:return False
            for x,h in [(9,12),(13,11),(17,10),(26,8),(30,7)]:
                if j<21-h or (broken and x>18):continue
                def centre(t):
                    return x+(t-21+h)*.86-.18*sin(t*.85+x)
                lo,hi=centre(j),centre(j+1)
                if i+1<lo-.75 or i>hi+.75:continue
                normal=(rows[i][20]-rows[i][24]).normalized()
                # Clip across the slope, sharing cut positions between neighbouring faces.
                def clip(poly,limit,side):
                    result=[]
                    for (p,a),(q,b) in zip(poly,poly[1:]+poly[:1]):
                        if side*(a-limit)>=0:result.append((p,a))
                        if (a-limit)*(b-limit)<0:
                            result.append((p.lerp(q,(limit-a)/(b-a)),limit))
                    return result
                poly=list(zip(face,[i-lo,i+1-lo,i+1-hi,i-hi]))
                for a,b,mat in [(-4,-.64,paint),(-.64,0,cut),(0,.64,grey),(.64,4,paint)]:
                    part=clip(clip(poly,a,1),b,-1)
                    if len(part)<3:continue
                    verts=[p-normal*max(0,.64-abs(t))*.88 for p,t in part]
                    mesh(verts,[tuple(range(len(part)))],mat,0)
                return True
            return False
        for i,(aa,bb) in enumerate(zip(rows,rows[1:])):
            for j in range(44):
                l=min(j,43-j)
                edge=5.15+1.6*sin(.39*i)+1.38*sin(.16*i)+u(-.83,.83)
                m=shale if l<edge or (l>=18 and sin(i*.74+j*.58)+u(0,.7)>1.29) else rim if l>=20 else blue
                if m==rim:m=crest
                if m==blue and sin(i*.225+l*.22)+.62*cos(l*.44-i*.15)>.25:m=chalk
                if broken and high and 15<aa[j].x<29 and l>=17:m=shale
                # Triangular flakes, with exposed pale aggregate just at the chipped edges.
                face=[aa[j],bb[j],bb[j+1],aa[j+1]]
                if score_face(i,j,face,m):pass
                elif abs(l-edge)<1.3 or (l>=18 and m==shale):
                    mesh(face,[(0,1,2)],m,0)
                    mesh(face,[(0,2,3)],grey if m==shale else shale,0)
                else:
                    mesh(face,[(0,1,2),(0,2,3)],m,0)
                if 3<l<20 and u()<.024:
                    p=aa[j]
                    rock(p,(.23,.24,.39),shale,5)
        for row in (rows[0],rows[-1]):
            for j in range(22):
                mesh([row[j],row[j+1],row[43-j],row[44-j]],[(0,1,2,3)],
                     shale if j<5 else crest if j>=19 else chalk,0)
        if broken:
            for idx in ([13,24,32] if high else [9,26,35]):
                t=idx
                for j in range(21,5,-1):
                    nxt=t+int(rng.integers(-1,2))
                    side=0 if high or line==left else 44
                    tube(rows[t][abs(side-j)],rows[nxt][abs(side-j+1)],u(.19,.56),char,6,0)
                    t=nxt
    wall([left[-1],(37,2)],True)
    if k:
        wall(left)
        wall(right)
    if k>=2:
        for x,y in [(-46.7,14),(38.55,14)]:
            drum(0,8,3.53,iron,9,x,-y/SE)
            drum(8,9,3.32,rust,9,x,-y/SE)
    def ties(x,y,z,r):
        for j in range(3):
            for sector in range(16):
                def knot(t):
                    a=t*pi/8
                    return V((x+r*cos(a),y+r*sin(a),z+j*.86+.38*sin(a+j*.47)))
                tube(knot(sector),knot(sector+1),.47,cord,7,0)

    def skull(x,y,h,angle,size):
        nonlocal group
        group=Matrix.Translation(pt(x,y,h-(.39 if i==1 else 0))) @ Matrix.Rotation(angle,4,'Z') @ Matrix.Scale(size,4)
        # Polar sections from occiput to muzzle. Carve sockets into the
        # upper cheeks so that the overhanging brow shades the inside.
        wide=(1.34,1.19,1.02,.97)[i]
        length=(1.05,.86,1,1)[i]
        stain=material('old marrow',(.22,.142,.085),.97,0,.56,8,.24)
        skullbone=material('sun bone',(.35,.30,.234),.98,0,.46,9,.24)
        profile=[(8,1.9,1.8,0),(6,4.3,3.5,0),(3,5.65,4.21,.1),
                 (.5,6,4.52,0),(-3,5.4,4.14,-.29),(-5,4.27,3.53,-.51),
                 (-9,3.18,2.81,-.96),(-13,2.67,2.06,-1.52),
                 (-15,1.98,1.53,-1.82),(-16,.62,.77,-2)]
        def section(y):
            for a,b in zip(profile,profile[1:]):
                if y>=b[0]:
                    t=(a[0]-y)/(a[0]-b[0])
                    return [v+t*(w-v) for v,w in zip(a[1:],b[1:])]
        def surface(y,t):
            w,r,z=section(y)
            side=1 if cos(t)>0 else -1
            phi=abs((t+pi/2)%(2*pi)-pi)
            orbit=((phi-.88+.04*i+.043*y)/.49)**2+((y+1.14+.28*side-.24*i)/(2.37+i*.09))**2
            nose=((phi-.34)/.23)**2+((y+12.63+.3*side)/1.89)**2
            depth=max(0,1-min(orbit,nose))**1.4
            lip=max(0,1-((y-1.17)/1.64)**2-((phi-.77)/.59)**2)
            wear=sin(3*t+y*.84+i)*.107+sin(8*t-y*.41)*.086
            w*=1+(wide-1)*min(1,(y+16)/12)
            x=(w+wear+.51*lip)*cos(t)*(1-.66*depth)
            z+=(r+wear+.58*lip)*sin(t)*(1-.82*depth)
            return V((x,y*length,z)),min(orbit,nose)
        rings=[]
        for j in range(49):
            y=8-j*.5
            ring=[surface(y,t*pi/24) for t in range(48)]
            rings.append([p for p,d in ring])
            if not j or BLOCK:continue
            for t,(v,depth) in enumerate(ring):
                n=(t+1)%48
                patch=sin(t*.47+i)+cos(y*.93-t*.24)+.35*sin(2*t+y)
                m=char if depth<.64 else stain if depth<1.06 or (patch>1.28 and (y>2 or v.z<-.3)) else skullbone
                mesh([rings[-2][t],rings[-2][n],ring[n][0],v],[(0,1,2,3)],m,0)
        if BLOCK:loft(rings,ivory,0)
        else:
            for ring in (rings[0],rings[-1]):mesh(ring,[tuple(range(48))],stain,0)
            for sign in (-1,1):
                # Slim lower jaw, broken shadow line and recessed tooth roots.
                jaw=[(sign*w*wide,y*length,z) for w,y,z in
                     [(4.4,1,-1.4),(4.21,-4,-2.34),(3.14,-8,-3.12),(2.03,-13,-3.39),(.77,-15,-3.28)]]
                for j,(a,b) in enumerate(zip(jaw,jaw[1:])):
                    tube(a,b,(1.18-.21*j,.98-.21*j),skullbone,9)
                    if j>0:
                        lift=V((0,0,1.08-.16*j))
                        tube(V(a)+lift,V(b)+lift,.19,bark,6,0)
                for y in (-7,-8.6,-10.4):
                    v=V((sign*(3.31+.27*(y+7))*wide,y*length,-2.72))
                    tube(v,v+V((0,-.16,-.48)),(.34,.26),ivory,6,0)
            for j,(y,t) in enumerate([(6,1.46),(3,.57),(-4,1.8),(-9,1.48)]):
                for n in range(6):
                    v=surface(y,t)[0]
                    y-=.54
                    t+=.065*sin(i+n*3)+.049*(-1)**j
                    tube(v,surface(y,t)[0],(.115-.011*n,.096-.011*n),shale,5,0)
            # Preserve the random sequence used for the other trunks.
            if i!=1:u(0,.8,12)
            for j in range(3):
                for n in range(24):
                    def wrap(t):
                        return V(((3.86/size+.18)*cos(t),(3.86/size+.18)*sin(t),-6.4/size+j*.94/size+.55*sin(t+j)))
                    tube(wrap(n*pi/12),wrap((n+1)*pi/12),.48/size,cord,7,0)
            for sign in (-1,1):
                tube((sign*3.81/size,0,-6/size),(sign*4.1*wide,4.8,.3),.44,cord)
        group=Matrix.Identity(4)

    # Trunks and their paired horn pegs. The damaged pen loses its second crown.
    if k>=2:
        for i,(x,y,h,a,size) in enumerate([(-30,-3,62,-1.92,.74),(-6,-11,68.6,-2.46,.65),
                                             (-47,14,69,-1.13,1.11),(39,4,65,1.59,1.01)]):
            if i>=2 and k==2:continue
            snapped=broken and i==0
            if snapped:h=31
            drum(0,h-2,(5.65,3.43),bark,11,x,-y/SE)
            for j in range(10):
                v=V((cos(j*pi/5),sin(j*pi/5),0))
                tube(pt(x,y)+v*4.94,pt(x,y,h+u(-4,-1))+v*2.8,(1.18,.87),bark if j%4 else iron,7)
            for z in (9,):
                ties(x,-y/SE,z,6.08-z*.033)
            if snapped:continue
            for s in (-1,1):
                side=s if i<2 else (1 if x>0 else -1)
                z=h-(25 if i>=2 else 18)+(s*3 if i>=2 else 0)
                p=pt(x,y,z)
                q=p+V((side*7,-2,2))
                length=13 if i==0 and s<0 else 7
                tube(p,q,(1.88,1.08),ivory)
                tube(q,q+V((side*length,-2,-7 if broken else 2.5*s if i>=2 else 5)),(1.12,.04),teeth)
                ties(x,-y/SE,z-.65,4.9)
            if not BLOCK:
                for j in range(35):
                    angle=u(0,2*pi)
                    v=V((cos(angle),sin(angle),0))
                    z=u(0,h-9)
                    t=min(z+u(6,26),h)
                    tube(pt(x,y,z)+v*(5.8-.034*z),pt(x,y,t)+v*(5.8-.034*t),(.32,.09),pole if j%3 else char,5,0)
            skull(x,y,h,a,size)
    if k>=3:
        u=np.random.default_rng(96).uniform
        for x,y,w,d,height,count in [(-10,-1,14,6,12,490),(29,14,5,4,3,62),(-42,35,4,3,1,25)]:
            for j in range(count):
                t=u(0,1)
                a,b=u(-1,1)*(1-.53*t),u(-1,1)*(1-.62*t)
                p=pt(x+w*a,y+d*b, (1.35 if y>30 else 3.14)+height*t*(1-.48*(a*a+b*b)))
                v=V((u(.17,.48)*w,u(-.35,.35)*w,u(-1.32,1.32)))
                tube(p-v,p+v,u(.07,.2) if j%7 else .34,[straw,pole,cord,bark][j%4],5,0)
        if broken:
            for j in range(15):
                p=floor(u(23,29),u(19,26),3)
                tube(p,p+V((u(1,6),-1,u(-1,1))),(.43,.02),pole,5,0)
            for j in range(28):
                x=u(4,26)
                rock(pt(x,u(28,37),1),(u(.41,1.9),1.06,1.16),shale if j%3 else blue,6)
    if k in (1,2):
        x=6 if k==1 else 16
        for dx in (-8,8):
            for y in (2,9):
                tube(pt(x+dx,y),pt(x+dx-.56,y,12),(1.27,1.14),pole,8)
                tube(pt(x+dx-.56,y,12),pt(x+dx+.64,y,24),(1.14,.88),pole,8)
                ties(x+dx+.5,-y/SE,15,1.41)
        for j in range(4):
            box(x,-(2+j*2.3)/SE,16,20,2.78,1.25,pole)
        tube(pt(x-8,9,2),pt(x+8,9,16),.91,ivory)
        tube(pt(x+8,9,2),pt(x-8,9,16),.92,pole)
        for dx in (-8,8):
            ties(x+dx,-9/SE,13,1.46)
        if k==1:
            tube(pt(x-8,3),pt(x-9,3,43),1.47,bark)
            tube(pt(x-8,3,29),pt(-15,5,40),1,pole)
            tube(pt(2,3,41),pt(-19,5,41),1.31,pole)
            ties(-3,-3/SE,40,2)
            drum(41,43,1.87,iron,12,-17,-5/SE)
            tube(pt(-17,5,42),pt(-17,5,18),.51,cord)
            rock(pt(-17,5,15),(3.8,3.3,3.4),grey,7)
            for s in (-1,1):
                tube(pt(-17,5,21),pt(-17+s*3,7,13),.45,cord)
        x,y=-33,20
        tube(pt(x,y),pt(x,y,26),1.17,bark)
        ties(x,-y/SE,21,1.56)
        drum(25,26,2,iron,12,x,-y/SE)
        drum(29,30,3.17,iron,12,x,-y/SE)
        drum(30,30.1,2.59,char,12,x,-y/SE)
        for j in range(8):
            d=V((cos(j*pi/4),sin(j*pi/4),0))
            tube(pt(x,y,25)+d*1.62,pt(x,y,30)+d*3,.47,rust)
        effect(pt(x,y,30),'fire')
    for (mat,b),(verts,faces) in pieces.items():
        obj=mesh_object(mat.name,verts,faces,material("block",(.32,)*3) if BLOCK else mat,False)
        if b:
            mod=obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

def jpg(name,pic):
    import subprocess
    K.png(PATH+name+'.png',pic.shape[1],len(pic),np.clip(pic,0,255).astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+name+'.png','--out',DESIGN+name+'.jpg'],check=True)

def read_rgb(path,w,h,crop=None):
    import subprocess
    args=['-z',str(h),str(w)] if not crop else ['--cropOffset',*map(str,crop),'-c',str(h),str(w)]
    bmp=PATH+'read.bmp'
    subprocess.run(['sips',*args,'-s','format','bmp',path,'--out',bmp],stdout=subprocess.DEVNULL,check=True)
    data=open(bmp,'rb').read()
    img=np.frombuffer(data,np.uint8,w*h*3,struct.unpack_from('<I',data,10)[0]).reshape(h,w,3)[:,:,::-1]
    return img[::-1] if struct.unpack_from('<i',data,22)[0]>0 else img

def neighbours(pic):
    row=np.full((480,2304,3),(197,160,110),np.uint8)
    row[:,:576]=pic[32:512,32:608]
    left=576
    for name,i in zip(('clanhall_wagon','mute_mobile_derrick','mute_drillrig','war_mastodon','berserker'),(2,2,3,2,2)):
        buf=open(K.R+'bin/HD/'+name+'.hds','rb').read()
        w,h,o=struct.unpack_from('<iiI',buf,44+36*i)
        a=np.frombuffer(buf,np.uint8,w*h*4,o).reshape(h,w,4)
        dst=row[460-h:460,left:left+w]
        dst[:]=a[...,2::-1]+dst*(1-a[...,3:]/255)
        left+=w+18
    return half(row)

def half(pic):
    h,w=pic.shape[:2]
    return pic.reshape(h//2,2,w//2,2,3).mean((1,3))

def goal():
    return read_rgb(DESIGN+'gameview.png',888,592)[4:548,:576]

if BLOCK:
    sc=reset()
    short_shadows()
    place(lambda:build(3),[(0,ground(AX,AY))])
    camera(sc,CW,CH,4)
    render(sc,NAME+'_block.png',3,transparent=True)
    pic=np.full((CH,CW,3),174,np.uint8)
    original(pic,AX,AY,396,0)
    pic=pic.repeat(4,0).repeat(4,1).astype(float)
    a=load(PATH+'block.png')
    model=a[...,2::-1]+174*(1-a[...,3:4]/255)
    jpg('outline',np.hstack([pic,(pic+model)/2,model])[32:520])
    sys.exit()

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    for i in range(5):
        place(lambda:build(i),[(0,ground(CW*i+AX,AY))])
    mesh_object('sand',[(-20,-40,0),(110,-40,0),(110,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    preview=STEP=='preview'
    camera(sc,5*CW,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 18,transparent=True)
    if preview:
        a=load(PATH+'preview.png',vivid=1.05,contrast=1.06,blue=1.3)[:,CW*6:CW*8]
        m=(a[...,4]>128)&(a[...,3]>242)
        print('preview rgb',a[m][:,2::-1].mean(0))
        model=(a[...,2::-1]+np.array([197,160,110])*(1-a[...,3:4]/255)).repeat(2,0).repeat(2,1)
        pic=np.full((CH,CW,3),(197,160,110),np.uint8)
        original(pic,AX,AY,396,0)
        jpg('comparison',np.vstack([np.hstack([goal(),pic.repeat(4,0).repeat(4,1)[24:568,32:608],model[24:568,32:608]]),
                                     np.pad(neighbours(model),((0,0),(288,288),(0,0)),mode='edge')]))
    if not preview:
        with open(K.R+'bin/HD/menagerie.fx','w') as out:
            for kind,x,y,k in FX:print(kind,round(x,2),round(y,2),k,file=out)
    if preview:sys.exit()

def bounds(mask,ox,oy,scale):
    j,i=np.where(mask)
    return np.array([i.min()-ox,j.min()-oy,i.max()+1-ox,j.max()+1-oy])/scale

def pack():
    sheet=load(PATH+'render.png',vivid=1.05,contrast=1.06,blue=1.3)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(583)
    grain=rng.normal(size=x.shape)
    # Smooth, irregular clods below individual grains, with no pixel replication.
    grit=rng.normal(size=x.shape)
    for step in (1,2,4,7):
        for axis in (0,1):
            grit=(np.roll(grit,step,axis)+2*grit+np.roll(grit,-step,axis))*.25
    grit/=grit.std()
    radius=np.hypot((x+2)/66,(y-29)/47)
    earth=np.clip((1-radius+.041*grit+.026*grain)*4.1,0,.97)
    soil=np.clip(np.array([41,87,142])+(grain*9+grit*8+6*np.sin(.34*x+.19*y))[...,None],0,255)
    for cx,cy,r in rng.uniform([4,4,.68],[CW*4-5,CH*4-5,3.68],(1850,3)):
        ix,iy=int(cx),int(cy)
        if earth[iy,ix]<.08:continue
        area=np.s_[iy-4:iy+5,ix-4:ix+5]
        dy,dx=np.mgrid[-4:5,-4:5]
        dx=dx+ix-cx
        dy=(dy+iy-cy)*rng.uniform(1.08,1.81)+dx*rng.uniform(-.44,.44)
        stone=np.clip(r+.43-np.hypot(dx,dy),0,1)
        light=rng.uniform(-31,27)-22*(dx+dy)/r
        soil[area]+=stone[...,None]*(light[...,None]+np.array([10,3,-7]))
    soil=np.clip(soil,0,255)
    fade=np.clip(np.minimum.reduce([x+73,73-x,y+68,84-y])/4,0,1)
    p=Pack()
    for k,(t,n) in enumerate(TABLES.items()):
        col=3 if k==5 else k
        c=sheet[:,col*CW*4:(col+1)*CW*4].copy()
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        # Exclude shadow catcher and windblown soil before measuring the solid silhouette.
        ox,oy,a,_=frame(t,0)
        b=bounds((a>0)&(a<190)&(a!=188)&(a!=152),ox,oy,1)
        hd=bounds(c[...,3]>240,AX*4,AY*4,4)
        print(t,'bounds',b,hd,'delta',hd-b,'CHECK' if max(abs(hd-b))>2 else '')
        # Fade the shadow beyond the right-hand foot. Keep opaque geometry intact.
        shadow=(c[...,3]<245)&(y>-10)
        c[shadow,:4]=np.rint(c[shadow,:4]*np.clip((55-x[shadow])/9,0,1)[:,None])
        if k in (3,4):
            alpha=earth*fade*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*alpha[...,None])
            c[...,3]=np.rint(c[...,3]+255*alpha)
        c[c[...,3]==0,4]=0
        if k==5:
            c[c[...,3]<240]=0
            c[...,:4]=np.rint(c[...,:4]*.5)
        assert L.u(BASE+t)+4+4*n not in L.ptr
        for f in range(n):
            p.add(NAME,42,t,k if k<3 else 8,f,c,0,0,(CW,CH),(AX,AY))
    images={L.u(o+8) for o,kind in L.h.items()
            if kind==b'TRPS' and BASE<=o<L.tab('MOBD')[43]}
    assert p.mine==images and len(p.found)==6
    if not os.path.exists(PATH+'first.hds'):
        import shutil
        shutil.copyfile(K.R+'bin/HD/menagerie.hds',PATH+'first.hds')
    p.save(NAME)

def check():
    import subprocess
    buf=open(K.R+'bin/HD/menagerie.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',buf)
    assert (magic,version,scale,count)==(b'KHDS',1,4,6)
    fx=[line.split() for line in open(K.R+'bin/HD/menagerie.fx')]
    tiles=[]
    def tile(t,k,old=False,red=False,buf=buf,background=None):
        canvas=np.full((CH,CW,3),(211,175,119),np.uint8)
        if old:original(canvas,AX,AY,t,0)
        canvas=canvas.repeat(4,0).repeat(4,1)
        if background is not None:canvas=background.copy()
        if not old:
            ox,oy,_,im=frame(t,0)
            w,h,v=K.raw_hash(L,im)
            for i in range(count):
                a,b,c,m,x,y,W,H,o=struct.unpack_from('<4I4iI',buf,20+36*i)
                if (a,b,c,m)==(v,w,h,L.u(im+4)&1):break
            else:raise ValueError(t)
            px=np.frombuffer(buf,np.uint8,W*H*4,o).reshape(H,W,4).astype(int)
            mask=np.frombuffer(buf,np.uint8,W*H,o+W*H*4).reshape(H,W,1)
            rgb=px[...,2::-1].copy()
            if red:
                light=(rgb@[2,3,1])[...,None]
                painted=np.array([team>>16,team>>8&255,team&255])@[2,3,1]
                target=np.minimum(px[...,3:],PAL[26]*light//painted)
                rgb+=np.trunc((target-rgb)*mask/255).astype(int)
            x+=(AX-ox)*4
            y+=(AY-oy)*4
            dst=canvas[y:y+H,x:x+W]
            dst[:]=np.rint(rgb+dst*(1-px[...,3:]/255)).clip(0,255)
            for kind,x,y,stage in fx:
                if k!=int(stage):continue
                x,y=round((AX+float(x))*4),round((AY+float(y))*4)
                color=(255,62,0) if kind=='fire' else (255,244,32)
                canvas[y-2:y+2,x-9:x+9]=canvas[y-9:y+9,x-2:x+2]=color
        return canvas[16:624,16:624]
    for k,t in enumerate(TABLES):
        tiles.extend([tile(t,k,True),tile(t,k)])
    for red in (False,True):
        tiles.extend([tile(396,3,red=red),tile(332,4,red=red)])
    pic=np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,16,4)])
    jpg('states',pic)
    jpg('game-size',half(pic))
    jpg('native',half(half(pic)))
    old=open(PATH+'first.hds','rb').read()
    assert len(buf)<=len(old)*1.3 and buf[:20]==old[:20]
    for i in range(count):
        j=20+36*i
        assert old[j:j+16]==buf[j:j+16]
        x,y,w,h,at=struct.unpack_from('<4iI',buf,j+16)
        prev=struct.unpack_from('<4i',old,j+16)
        print('crop change (HD pixels)',np.array([x,y,w,h])-prev)
        pixels=np.frombuffer(buf,np.uint8,w*h*4,at).reshape(h,w,4)
        if i==5:assert 120<=pixels[...,3].max()<=128
        print('table',list(TABLES)[i],'changed',not np.array_equal(tile(list(TABLES)[i],i,buf=old),tiles[2*i+1]))
    grounds=[]
    for level,y,x in [('mute_12',1560,700),('mute_17',3000,2900),('surv_25',1100,1800),('surv_20',1500,1900)]:
        bg=read_rgb(DESIGN+'../maps/'+level+'/map.jpg',CW*2,CH*2,(y,x)).repeat(2,0).repeat(2,1)
        grounds.append(np.vstack([np.hstack([half(tile(t,3,buf=b,background=bg))[10:266,18:280] for b in (old,buf)]) for t in (396,332)]))
    top=np.hstack([goal(),tiles[7][8:552,16:592],tiles[9][8:552,16:592]])
    row=neighbours(np.pad(tiles[7],((16,32),(16,16),(0,0))))
    def center(a):
        pad=(2096-a.shape[1])//2
        return np.pad(a,((0,0),(pad,pad),(0,0)),mode='edge')
    jpg('wasteland',np.vstack([center(top),center(row),np.hstack(grounds)]))
    K.png(PATH+'check.png',pic.shape[1],len(pic),pic.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP in ('pack','render'):
    pack()
    check()
