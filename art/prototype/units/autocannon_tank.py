"""Autocannon tank. Steps: original, preview, hull, turret0, turret8, pack, check. Use finish for the complete batch.

Flash-only revision: keep the previous pack as out/autocannon_tank_preflash.hds for comparison.
Run bare through Blender, study with numpy, flash through Blender and compare with numpy.
"""
import os
import sys
import struct
import math
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'autocannon_tank'
DESIGN = K.R + 'art/design/' + NAME + '/'
OUTFILE = K.R + 'art/prototype/out/' + NAME + '_'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[11]
u = L.u
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
TABLES = {1280: 1, 1408: 2, 1152: 1, 1088: 4}


def frame(t, d, i):
    p = u(B + t + d * 4)
    assert u(p + 4 + TABLES[t] * 4) == 0xffffffff
    f = u(p + 4 + i * 4)
    x, y = struct.unpack_from('<ii', L.d, f)
    return x, y, u(f + 12)


def mount(d, i=0):
    f = u(u(B + 1408 + d * 4) + 4 + 4 * i)
    slot, x, y = struct.unpack_from('<iii', L.d, u(f + 24))
    assert slot == 0
    return x // 256, y // 256


def original(t, d, i, scale):
    x, y, o = frame(t, d, i)
    w, h, pixels, *_ = L.sprite(o)
    a = np.frombuffer(pixels, np.uint8).reshape(h, w).repeat(scale, 0).repeat(scale, 1)
    return -x * scale, -y * scale, PAL[a] * (a != 0)[..., None], (a != 0)[..., None]


def paste(dst, x, y, sprite):
    dx, dy, rgb, alpha = sprite
    x, y = x + dx, y + dy
    h, w = rgb.shape[:2]
    part = dst[y:y+h, x:x+w]
    part[:] = np.minimum(255, rgb + part * (1. - alpha))


if sys.argv[-1] == 'original':
    a = np.full((6*340, 4*440, 3), (184, 158, 117), np.uint8)
    for j, d in enumerate(list(range(16)) + [4]*4 + [8]*4):
        x, y = j%4*440+175, j//4*340+205
        for t, i in [(1408, j%2 if j>=16 else 0), (1088, j%4 if j>=16 else 0)]:
            dx, dy = mount(d) if t == 1088 else (0, 0)
            paste(a, x+dx*4, y+dy*4, original(t, d, i, 4))
    K.png(DESIGN+'original.png', a.shape[1], a.shape[0], a.tobytes())
    for t, n in TABLES.items():
        print(t, [[frame(t,d,i)[2] for i in range(n)] for d in (0,4,8,12)])
        for d in range(16):
            for i in range(n):
                frame(t,d,i)
    sys.exit()

if sys.argv[-1] in ('study','compare'):
    SE = math.sin(math.radians(50))
else:
    from common import bpy, reset, camera, ground, mesh_object, render, PX, SE, Matrix
    from vehicles import Mesh, place
    from hdpack import Pack, load

# Linear paint and metal swatches matched to the approved gameview.
blue = (.017, .066, .255)
edge = (.026, .084, .294)
navy = (.013, .045, .162)
iron = (.056, .053, .05)
black = (.011, .01, .012)
shoe = (.097, .088, .077)
gun_joint = (.081, .073, .065)
mud = (.063, .033, .016)
worn = (.268, .216, .164)
faded = (.042, .102, .242)
alloy = (.204, .201, .191)
bright = (.263, .255, .24)
rust = (.177, .065, .025)
steel = (.12, .116, .11)
oil = (.014, .013, .017)
canvas=(.19,.135,.083)
leather=(.085,.038,.018)
brass=(.32,.18,.063)
tau = 2 * math.pi


def box(x, y, z, w, l, h, c, slope=0):
    parts.box((x-w/2, y-l/2, z-h/2), (x+w/2, y+l/2, z+h/2), c)
    if slope:
        v = parts.v[-1]
        v[:, 2] += slope * (v[:, 1] - y)


def drum(axis, pos, length, radius, c, n=24):
    v = []
    for end in (-1, 1):
        for j in range(n):
            p = np.array(pos, float)
            p[axis] += end * length / 2
            p[(axis+1)%3] += radius * math.cos(tau*j/n)
            p[(axis+2)%3] += radius * math.sin(tau*j/n)
            v.append(p)
    f = [(j, (j+1)%n, n+(j+1)%n, n+j) for j in range(n)]
    parts.add(v, f + [tuple(reversed(range(n))), tuple(range(n, 2*n))], c)


def armor(levels, c):
    # Octagonal cross sections, (height, half width, front, back, chamfer).
    v, f = [], []
    for z, w, a, b, k in levels:
        i = len(v)
        if i:
            for j in range(8):
                u0, u1 = i+j, i+(j+1)%8
                f.append((u0-8, u1-8, u1, u0))
        v.extend((x,y,z) for x,y in [(-w+k,a),(w-k,a),(w,a+k),(w,b-k),
                                      (w-k,b),(-w+k,b),(-w,b-k),(-w,a+k)])
    parts.add(v, f + [tuple(reversed(range(8))), tuple(range(i,i+8))], c)


def scar(center, along, across, color):
    # Broken outlines in the plane of the panel, in original pixel units.
    ring = [(-.51,-.24),(-.16,-.49),(.07,-.25),(.39,-.42),
            (.5,.09),(.22,.43),(-.09,.27),(-.38,.47)]
    marks.add([np.array(center) + a*np.array(along) + b*np.array(across)
               for a,b in ring], [tuple(range(len(ring)))], color)


def tracks(s,phase):
    x=s*17.6
    box(x,0,6.8,4.5,30,8.7,black)
    for y,r in [(-15.4,4.1),(-5,4.62),(5,4.62),(15.4,4.1)]:
        for off,width,radius,col in [(0,6.6,r,black),(3.35,.5,r*.88,steel),
                                    (3.63,.3,r*.72,iron),(3.84,.45,r*.4,shoe),
                                    (4.1,.22,r*.22,black)]:
            drum(0,(x+s*off,y,6.7),width,radius,col,16)
            if not off:
                parts.v[-1][:,0]=s*np.maximum(15.2,s*parts.v[-1][:,0])
        for j in range(5):
            a=tau*(j+phase*.25)/5
            drum(0,(x+3.85*s,y+r*.57*math.cos(a),6.7+r*.57*math.sin(a)),.3,.36,alloy,6)
    r=5.6
    path=60+tau*r
    for j in range(24):
        t=(j+phase*.5)*path/24
        sign=1 if t<path/2 else -1
        t%=path/2
        a=max(0,t-30)/r
        y=sign*(min(t,30)-15+r*math.sin(a))
        z=6.85+sign*r*math.cos(a)
        pad=np.array(mud if (j+s)%7 in (1,2,5) else shoe)*(1+.26*math.sin(37*j+s))
        for h,depth,width,length,col,off in [(0,1.55,7.7,3.8,iron,0),(.83,.65,7.4,2.88,pad,0),
                     (1.15,.32,4.7,.84,shoe if j%4 else steel,0),(.96,.55,1.15,2.5,shoe if j%3 else steel,3*s),(1.17,.24,1.6,1.2,shoe if j%4 else steel,-1.75*s)]:
            box(x+off,0,h,width,length,depth,col)
            # Leave the inner edges clear of the hull and its side bolts.
            parts.v[-1][:,0]=s*np.maximum(15.2,s*parts.v[-1][:,0])
            v=parts.v[-1]
            # Packed dirt around the hinge moves with its own link.
            if h==.83 and j%5 in (0,1,3):
                parts.c[-1]=np.array([mud if q[0]*s>x*s else pad for q in v])
            if h==.83:
                # Raised packed clay and polished corners travel with the link.
                for side in (-1,1):
                    k=math.sin(2.3*j+side*4+s)
                    X=x+side*(2.45+.52*k)
                    pts=[(s*max(15.2,s*(X+side*u)),y0,h+.36+dz) for u,y0,dz in
                         [(-1,-1.28,0),(.84,-1.42,.04),(1,.12,.1),(.4,.97,0),
                          (-.3,.55,.03),(-.66,.8,0),(-.38,-.52,.17)]]
                    parts.add(pts,[(q,(q+1)%6,6) for q in range(6)],
                              (.179,.114,.063) if k>-.35 else mud)
                    parts.v[-1][:,1:]=parts.v[-1][:,1:]@np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])*sign+[y,z]
            v[:,1:]=v[:,1:]@np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])*sign+[y,z]


def flake(center,u,v):
    # A ragged exposed edge, dark undercut and smaller polished lip.
    points=[(-.5,0),(-.39,.48),(-.21,.32),(-.12,.86),(.03,.71),
            (.14,1),(.27,.46),(.45,.52),(.39,.18),(.5,0)]
    # Different fracture profiles along each cut edge.
    rng=np.random.default_rng(int(abs(np.dot(center,[97,343,51]))*100))
    points=[(a,b*rng.uniform(.54,1.36)) for a,b in points]
    for scale,lift,color in [(1,0,iron),(.88,.018,worn),(.34,.04,alloy)]:
        marks.add([np.array(center)+np.array(u)*a*scale+np.array(v)*b*scale+[0,0,lift]
                   for a,b in points],[tuple(range(len(points)))],color)


def abrasion(center, u, v, seed, joint=shoe):
    # A contiguous scuff with a broken halo of oxide and exposed steel.
    rng=np.random.default_rng(seed)
    center,u,v=map(np.array,(center,u,v))
    for j in range(10):
        t=rng.uniform(-1,1)
        pos=center+t*u+rng.uniform(-.6,.6)*v
        size=rng.uniform(.32,.81)*(1-.36*abs(t))
        ang=np.arange(13)*tau/13
        radii=rng.uniform(.42,1.32,(13,1))*size
        pts=pos+radii*(np.outer(np.cos(ang),u)+np.outer(np.sin(ang),v))
        marks.add(pts+[0,0,j*.006],[tuple(range(13))],
                  [iron,rust,worn,worn,steel,worn,worn,joint,alloy,worn][j])


def plate(x,y,z,w,l,c,gun=False):
    # Inset the face into a dark joint. A bent corner exposes the backing.
    box(x,y,z-.16,w,l,.36,black)
    a,b=w/2-.27,l/2-.27
    sign=1 if x>0 else -1
    rim=[(-a,-b),(a-.4,-b),(a,-b+.4),(a,b-2.3),(a-.8,b-1.6),
         (a-.46,b-1.25),(a-1.6,b),(-a,b)]
    verts=[(x+sign*u,y+v,z+h+(.61 if j==4 and h>0 else 0))
           for h in (-.14,.34) for j,(u,v) in enumerate(rim)]
    faces=[(j,(j+1)%8,8+(j+1)%8,j+8) for j in range(8)]
    faces.extend([(8,9,10,11,12,14,15),(12,13,14)])
    parts.add(verts,[q if sign>0 else q[::-1] for q in faces],c)
    for sx,sy in [(-1,-1),(1,-1),(-1,1),(1,1)]:
        X,Y=x+sx*(a-.77),y+sy*(b-.79)
        if sx==sign and sy==1:
            X-=sign*1.05
        if int(X*3+Y*5)%3:
            scar((X,Y-.46,z+.355),(1.62,0,0),(.55,2.44,0),rust)
        drum(2,(X,Y,z+.45),.26,.36,alloy,7)
    h=z+.38
    flake((x+sign*a,y-.16*b,h),(0,min(4,l*.45),0),(-sign*1.84,.52,0))
    flake((x-.23*sign*a,y-b,h),(min(w*.56,4.6),0,0),(.53,1.45,0))
    joint=gun_joint if gun else shoe
    seed=int(1000+17*x+y*23)
    abrasion((x+sign*(a-.36),y+.35*b,h+.04),(0,min(2.3,b*.52),0),
             (-sign*.86,.32,0) if gun else (-sign*.62,.26,0),seed,joint)
    if l>7:
        abrasion((x-sign*.24*a,y+b-.46,h+.04),(min(2.25,a*.49),.16,0),
                 (.24,-.78,0),seed+51,joint)
        flake((x-sign*a,y+.27*b,h),(0,4.5,0),(sign*1.39,-.67,0))
    if w>6:
        flake((x-.42*sign*a,y+b,h),(3.25,0,0),(-.65,-1.05,0))


def repairs():
    # Raised inspection hatch, hinge, recessed grip and a worn step.
    box(6.4,-5,15.82,10.5,8.5,.37,iron)
    plate(6.4,-5,16.12,9.7,7.9,edge)
    drum(1,(10.8,-5,16.5),4.8,.55,steel)
    box(4.1,-5,16.5,1.66,3.5,.25,black)
    parts.tube([(4,-6.4,16.5),(4,-6,17.27),(4,-4,17.27),(4,-3.6,16.5)],.32,alloy,8)
    flake((6.9,-1.3,16.52),(4.8,0,0),(.36,-2.1,0))
    parts.tube([(7.7,-7.7,16.56),(7.7,-4,16.56),(8.6,-3.5,16.56)],.24,navy,6)
    flake((2,-5.8,16.53),(0,3.7,0),(1.7,-.45,0))
    scar((9.65,-6.9,16.51),(1.25,.64,0),(.26,3.8,0),oil)
    abrasion((5.3,-7.95,16.59),(2.6,.5,0),(.34,1.22,0),81)
    abrasion((-5.5,-1.6,15.78),(2.85,-.72,0),(.17,1.12,0),74)
    abrasion((11.7,12,15.82),(1.3,-.43,0),(.22,2.7,0),38)
    # Small replacement welded across the port joint.
    plate(-10.2,-1,15.87,6.2,6.4,steel)
    for x in (-11.8,-8.6):
        scar((x,-2.4,16.27),(1.6,.8,0),(.33,2.35,0),rust)
    for s in (-1,1):
        abrasion((s*7,-27.23,7.89),(3,0,.18),(.36,0,.85),66+s)
        abrasion((s*8.5,-25.05,15.84),(2.45,.07,0),(.24,.78,0),90+s)
        abrasion((s*10.8,26.31,11.35),(1.45,0,.28),(.22,0,1.47),102+s)
        abrasion((s*13.53,1.5,15.84),(.49,.25,0),(.35,1.93,0),92+s)
        for x,z in [(3.3,12),(10,12),(10,8)]:
            scar((x*s,-27.19,z-.81),(1.45,0,0),(.38,0,2.7),rust)
        scar((s*6.4,-27.2,12.36),(4.7,0,0),(.75,0,1.44),worn)
        scar((s*8.6,-27.21,7.76),(3.6,0,0),(.58,0,1.52),mud)
        flake((s*3.1,-25.58,15.72),(4.3,0,0),(.58,1.62,0))
        flake((s*12.54,-19.4,15.71),(0,4.5,0),(-s*1.49,-.4,0))
        flake((s*8,-25.96,15.07),(4.7,0,0),(.42,1.17,0))
        flake((s*7,25.19,18.14),(4.1,0,0),(.38,.91,0))
        scar((s*8,26.29,17.4),(4.6,0,0),(.5,0,1.36),worn)
        scar((s*10.6,26.29,15.8),(1,0,0),(.33,0,2.5),rust)


def hull(phase):
    armor([(3,11,-23,23,5),(9,15,-27,27,4),(14,14,-26,26,3)],navy)
    armor([(8,14,-27,27,4),(13,14,-26.5,26.5,4)],iron)
    armor([(13,14,-26,26,3),(15,14,-26,26,3)],blue)
    if step=='block':
        for s in (-1,1):
            tracks(s,phase)
        drum(2,(0,8,17),4,8,iron)
        return
    repairs()
    for s in (-1,1):
        tracks(s,phase)
        plate(6.5*s,-18,15.3,12.8,15,edge if s==1 else (.024,.103,.342))
        box(s*6.1,-18,15.8,9.5,10,.6,black)
        for y in range(-22,-13,2):
            box(s*6.1,y,16.17,9,.68,.6,steel if y==-20 else (.181,.178,.17))
        for j in range(3):
            scar((s*(4+j*1.8),-12+j*.5,15.68),(2.5,0,0),(0,1.7,0),oil)
        box(s*6.7,-26.82,10,9,.7,6,edge,-.18)
        for x in [3.3,10]:
            for z in [8,12]:
                drum(1,(s*x,-27.25,z),.32,.46,shoe,8)
        plate(s*6.8,-5,15.32,13.3,9.4,navy if s==1 else faded)
        plate(s*10.8,8,15.32,6.2,16,blue if s<0 else faded)
        plate(s*6.5,20.8,15.32,12.8,8,navy)
        box(13.9*s,1,12,1.25,39,4,blue)
        for y in range(-17,19,6):
            drum(0,(s*14.7,y,12),.42,.55,rust,8)
    # Steps beside the pivot have worn through to bare metal.
    for s,y in [(-1,10.4),(1,4.8)]:
        flake((s*13.65,y,15.73),(0,5.7,0),(-s*3.14,.55,0))
        flake((s*13.58,y+2.7,15.72),(0,2.75,0),(-s*1.82,-.75,0))
        scar((s*10.8,y-1,15.75),(1.86,.3,0),(.7,1.48,0),worn)
        for j in range(2):
            scar((s*(10.7+j*.46),-13.14+j,15.74),(2.25,1.25,0),(-.3,2.1,0),oil)
        scar((s*13.86,-21.3,14.14),(0,4,0),(0,.41,1.52),worn)
        scar((s*13.86,22.9,13.89),(0,3,0),(0,.26,1.92),rust)
    # Folded replacement guard, with an uneven lip.
    for s in [-1,1]:
        for y in [-12,-1,12]:
            box(14*s,y,14.7,1.2,9,1.4,edge)
            for k in [-1,1]:
                scar((14*s,y+k*3,15.43),(1,0,0),(0,1.7,0),rust)
                drum(2,(14*s,y+k*3,15.49),.26,.38,bright,7)
    for j in range(12):
        y=-16+j*1.12
        box(-17.1,y,14.45,6.8,1.3,.48,steel)
        box(-17.3,y,14.9,7.2+.6*math.sin(j),.65,.58,alloy if j%5 else rust)
    for y in [-15,-5]:
        drum(2,(-15,y,15.3),.45,.55,shoe,8)
    # Tied canvas, irregular folds between the straps.
    roll=len(parts.v)
    for j in range(19):
        x=j-9
        drum(0,(x,21,18.5),1.15,2.85+.21*math.sin(j*2),np.array(canvas)*(.76+.29*math.sin(2*j)) if abs(x)!=6 else iron,12)
    for j in [-8,-4,-2,3,8]:
        parts.tube([(j,18.5,19),(j+.25,19,20.5),(j-.24,21,21.45),(j+.34,23,20.3)],.29,leather,7)
    for s in [-1,1]:
        drum(0,(6*s,21,18.5),1.44,3.25,leather,16)
        box(6*s,21,21.8,1.8,1.6,.6,shoe)
        box(6*s,21,22.1,.92,.85,.2,iron)
    # Compress the tied roll against the deck under the dish support.
    for v in parts.v[roll:]:
        v[:,2]=15.6+.78*(v[:,2]-15.6)
    box(0,25.7,16.4,22,1.1,3.4,blue)
    for x in [-8,2,8]:
        scar((x,26.29,16.48),(1.6,0,0),(.5,0,2.72),rust)
        drum(1,(x,26.38,17.17),.34,.45,alloy,8)
    scar((-3.3,26.31,16.91),(5.6,0,0),(1.1,0,1.86),worn)
    for z,r,h,c in [(16,8,1.8,iron),(17.3,7.5,1.3,steel),(18.5,6,1.4,navy)]:
        drum(2,(0,8,z),h,r,c)
    for j in range(12):
        a=tau*j/12
        drum(2,(6.8*math.cos(a),8+6.8*math.sin(a),18),.65,.48,shoe,8)


def dish():
    # Concave forward surface and domed back. The rim is crumpled near one spoke.
    n=48
    for side in [-1,1]:
        v=[]
        for r in [.1,2,4,5.8,7]:
            for j in range(n):
                a=tau*j/n
                dent=max(0,1-abs(j-19)/3)*(r/7)**3
                v.append((-16+(r-dent)*math.cos(a),1.6-.065*r*r+side*.23+dent,7+(r-dent)*math.sin(a)))
        parts.add(v,[(k*n+j,k*n+(j+1)%n,(k+1)*n+(j+1)%n,(k+1)*n+j)
                     for k in range(4) for j in range(n)],(.283,.28,.265) if side<0 else bright)
    # Rim oxidised at the impact, polished opposite it.
    rim=v[-n:]
    for j in (3,17,20,31,40):
        parts.tube(rim[j:j+3],.46,gun_joint if j in (3,31) else rust,7)
    parts.tube(v[-n:]+[v[-n]],.4,bright,8)
    drum(1,(-16,-.5,7),4.6,1.2,steel)
    drum(1,(-16,-3,7),.6,.85,bright)
    for s in [-1,1]:
        box(-19,.4*s,4,3.2,.36,3,gun_joint,.0)
        v=parts.v[-1]
        v[:,1]+=.38*(v[:,0]+19+v[:,2]-4)
        for x in [-20,-18]:
            for z in [3,5]:
                drum(1,(x,.58*s+.38*(x+19+z-4),z),.32,.36,steel,7)
    parts.tube([(-5,1,-3),(-14,1,-3),(-16,2,0),(-16,2,7)],1.24,steel)
    drum(1,(-16,2.1,7),1,2.1,iron)


def turret(i):
    drum(2,(0,0,-6),2.5,6.1,blue)
    for s in [-1,1]:
        box(s*5,0,1,2.3,8,13,navy)
        v=parts.v[-1]
        v[v[:,2]>5,1]*=.62
        drum(0,(s*5,0,7),3,2.4,steel)
        drum(0,(s*6.6,0,7),.5,1.3,gun_joint,8)
    if step=='block':
        drum(1,(0,-11.5,7.5),69,4,blue)
        drum(1,(-16,0,7),3,7,alloy)
        return
    dish()
    # Receiver, breech plug and a low inspection cover.
    for y,l,r,c in [(18.5,9,2.78,navy),(22.5,1,2.85,steel),(0,36,4.03,blue),
                    (12,5,4.16,navy),(-17,2,4.22,navy),(7,1,4.21,iron)]:
        drum(1,(0,y,7.5),l,r,c,12)
    drum(1,(0,23.15,7.5),.38,2.45,navy)
    for y in (12,16,-3,4,-14):
        for sign in [-1,1]:
            scar((sign*1.1,y,11.34),(1.33,0,-sign*.36),(0,2.2,0),steel)
            drum(2,(sign*1.1,y,11.39),.3,.37,gun_joint,7)
    box(0,0,12,5.6,10,1.7,iron)
    plate(0,0,13,5,9,steel,gun=True)
    for j in range(5):
        drum(1,(0,-10+j,7.5),1.52,4.5+.19*math.sin(j*3.7),np.array(canvas)*[.74,1.25,.83,1.13,.66][j],16)
        parts.v[-1][:,1]+=.21*parts.v[-1][:,0]*(-1)**j
    for y in (9,15,-4):
        scar((0,y,11.56),(2.6,0,0),(0,1.2,0),steel)
    box(-7,5,-1.6,6,4,2,steel)
    box(-10,8,1.1,6,8,5.5,navy)
    plate(-10,8,4,6.4,8.4,blue,gun=True)
    for j in range(8):
        t=j/7
        drum(1,(-10+6.6*t,4,5+3*t-1.8*math.sin(math.pi*t)),2.8,.58,brass,10)
    # Crushed sleeve between the two bands, with a scraped ridge.
    for s in (-1,1):
        v=[]
        for j,y in enumerate((7.54,8.43,9.46)):
            for k in range(7):
                a=k*tau/24
                r=4.24-(.63 if j==1 and k in (2,3) else 0)
                v.append((s*r*math.sin(a),y,7.5+r*math.cos(a)))
        parts.add(v,[(j,j+1,j+8,j+7) for j in range(14) if j%7!=6],blue)
        scar((s*1.04,8.42,11.56),(1.96,0,-s*.29),(.19,1.4,0),worn)
        scar((s*4.05,13.33,8.22),(0,2.6,0),(-s*.48,.53,1.7),steel)
        scar((s*3.96,-13.45,8.04),(0,4,0),(-s*.41,.67,1.59),worn)
        scar((s*5.22,0,-4.62),(1.26,0,0),(0,4,0),rust)
    flake((0,14.44,11.71),(3.7,0,0),(-.41,-1.69,0))
    flake((0,17.91,11.58),(3.8,0,0),(.26,-1.8,0))
    drum(1,(0,20.93,7.5),.78,2.87,iron,12)
    drum(1,(0,23.45,7.5),.31,1.61,iron,12)
    # Repair across two upper receiver facets, held by four rivets.
    box(0,-13.44,11.47,3.54,4.45,.39,steel)
    flake((0,-15.62,11.7),(3,0,0),(.22,1.54,0))
    for s in (-1,1):
        for y in (-14.92,-12.04):
            drum(2,(s*1.23,y,11.76),.26,.35,alloy,7)
        scar((s*3.85,8.9,8.45),(0,2.9,0),(-s*.46,.45,1.73),iron)
        scar((s*3.9,8.9,8.17),(0,2.3,0),(-s*.21,.36,.83),worn)
    # Rolled lip of the patch and rust dragged down the two forward bolts.
    for s in (-1,1):
        scar((s*1.2,-14.48,11.72),(1,0,0),(.37,2.3,0),rust)
        scar((s*2.71,-13.7,10.36),(s*1.8,0,-1.8),(.35,3.3,-s*.35),worn)
        scar((s*2.86,-16.94,10.59),(s*1.75,0,-1.75),(.27,1.68,-s*.27),black)
        abrasion((s*2.8,12.15,10.49),(s*.91,0,-.91),(.1,1.54,-s*.1),18+s,gun_joint)
        abrasion((s*4.08,-13.4,7.6),(0,2.14,.26),(0,-.23,1.05),29+s,gun_joint)
        abrasion((s*5.03,-4.03,2.57),(1,0,.19),(.09,0,2.44),22+s,gun_joint)
        abrasion((s*2.81,3.04,12.1),(0,1.68,.14),(0,-.17,.84),45+s,gun_joint)
    tip=46-(0,0,2,1)[i]
    for j in range(6):
        a=tau*(j/6+i/24)
        x,z=2.74*math.cos(a),7.5+2.74*math.sin(a)
        # Open bore with a recessed dark stop.
        rings=[]
        for y,r in [(-17.5,1.34),(-tip,1.34),(-tip,.93),(3-tip,.93)]:
            rings.append([(x+r*math.cos(tau*k/16),y,z+r*math.sin(tau*k/16)) for k in range(16)])
        # Carbon behind the muzzle and grime at the breech.
        for k,c in enumerate([alloy,bright,black]):
            faces=[(q,(q+1)%16,16+(q+1)%16,16+q) for q in range(16)]
            if k:
                parts.add(rings[k]+rings[k+1],faces,c)
                continue
            spans=[rings[0]]+[[(X,Y,Z) for X,_,Z in rings[0]]
                              for Y in (-22.7,6.6-tip)]+[rings[1]]
            for m,pair in enumerate([(iron,alloy),(alloy,alloy),(alloy,black)]):
                parts.add(spans[m]+spans[m+1],faces,[pair[0]]*16+[pair[1]]*16)
        drum(1,(x,3-tip,z),.3,.94,black,16)
    for y in [-25,4-tip]:
        drum(1,(0,y,7.5),1.9,4.31,iron)
        drum(1,(0,y-.7,7.5),.48,4.39,steel)
        for j in range(8):
            a=j*tau/8
            drum(1,(4.19*math.sin(a),y+.25,7.5+4.19*math.cos(a)),.68,.32,
                 gun_joint if j%3 else rust,7)


def model(kind, i):
    global parts, marks
    marks = Mesh()
    parts = Mesh()
    (hull if kind=='hull' else turret)(i)
    rng = np.random.default_rng(12)
    parts.c = [c * rng.uniform(.83,1.15,(len(c),1)) for c in parts.c]
    if step=='block':
        marks=Mesh()
        parts.c=[np.full_like(c,.16) for c in parts.c]
    parts.out(kind, Matrix.Scale(PX,4), .64, .18, False, .024)
    if marks.v: marks.out('wear', Matrix.Scale(PX,4), .78, .12, False)


def correction(d):
    a=math.pi-d*math.pi/8
    x,y=mount(d)
    return x+8*math.sin(a), y+8*SE*math.cos(a)+25.5*math.cos(math.radians(50))


def draw(kind, rows, dirs, cell, anchor, name, samples):
    sc = reset()
    w,h = cell
    for row,i in enumerate(rows):
        spots=[]
        for j,d in enumerate(dirs):
            x,y=anchor
            if kind=='hull':
                dx,dy=correction(d)
                x,y=x+dx,y+dy
            elif cell==GUN[0]:
                x,y=gun_anchor(d)
            spots.append((math.pi-d*math.pi/8,ground(w*j+x,h*row+y)))
        place(lambda: model(kind,i),spots)
    if kind == 'hull':
        mesh_object('ground',[(-20,-200,0),(200,-200,0),(200,20,0),(-20,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc, w*len(dirs), h*len(rows), 4)
    render(sc, NAME+'_'+name+'.png',samples,transparent=True)


HULL = ((84,80),(38,44))
GUN = ((116,98),(58,49))


def gun_anchor(d):
    # Centre the span from the breech to the flash in a smaller render cell.
    a=d*math.pi/8
    return 58-round(28*math.sin(a)),54+round(28*SE*math.cos(a))

step = sys.argv[-1]
if step == 'block':
    dirs=[0,4,8,6,12]
    for kind in ('hull','turret'):
        draw(kind,[0],dirs,(110,110),(55,55),'block'+kind,3)
    a=np.full((440,2200,3),(185,157,116),np.uint8)
    for kind,t in [('hull',1280),('turret',1152)]:
        im=load(OUTFILE+'block'+kind+'.png',vivid=1,contrast=1)
        for j,d in enumerate(dirs):
            dx,dy=mount(d) if t==1152 else (0,0)
            x,y=j*440+220+4*dx,268+4*dy
            paste(a,x,y,original(t,d,0,4))
            c=im[20:420,j*440+20:j*440+420]
            xx,yy=x-200,y-200
            l,r=max(0,-xx),min(400,2200-xx)
            top,end=max(0,-yy),min(400,440-yy)
            c=c[top:end,l:r]
            part=a[yy+top:yy+end,xx+l:xx+r]
            part[:]=c[...,2::-1]*.5+part*(1-c[...,3:4]/510)
    K.png(OUTFILE+'outline.png',2200,440,a.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg',OUTFILE+'outline.png','--out',DESIGN+'outline.jpg'])
if step.startswith("preview"):
    draw('hull',[0],[0,4,6,8],*HULL,step,5)
    draw('turret',[0],[0,4,6,8],(112,104),(56,54),'gun'+step,5)


def muzzle(d, i):
    a = d*math.pi/8
    f = np.array([math.sin(a), -SE*math.cos(a)])
    side = np.array([-math.cos(a), -SE*math.sin(a)])
    up = np.array([0, -math.cos(math.radians(50))])
    return 4*((46 if i == 1 else 44)*f + 7.5*up), f, side, up


def flame(gun, d, i):
    """Composite in pack colour space. All distances here are HD pixels."""
    big = i == 1
    rng = np.random.default_rng(843+d*53+i)
    tip, f, side, up = muzzle(d, i)
    q = np.linalg.norm(f)
    ex, ey = f/q
    face = max(0, -math.cos(d*math.pi/8))
    anchor = np.array(gun_anchor(d))*4
    # Leave room for wisps beyond the old mesh cell.
    pad = 100
    out = np.pad(gun, ((pad,pad),(pad,pad),(0,0)))
    # Project the forward dish rim and catch the light on the lip, not the mounting arm.
    center = anchor+pad+4*(-16*side+7*up-1.6*f)
    left,top = np.rint(center).astype(int)-36
    dish_tile = out[top:top+72,left:left+72]
    yy,xx = np.indices((72,72))
    dist = np.full_like(xx,1e4,dtype=float)
    for a in np.linspace(0,tau,80):
        px,py = center+28*(side*math.cos(a)+up*math.sin(a))
        dist = np.minimum(dist,(xx+left-px)**2+(yy+top-py)**2)
    rim = np.exp(-dist/17)*dish_tile[...,3]*(.53 if big else .22)
    rim *= (dish_tile[...,4]<30)*np.clip(.76+(xx-36)*side[0]/55+(yy-36)*side[1]/55,.25,1)
    dish_tile[...,:3] = np.minimum(255,dish_tile[...,:3]+rim[...,None]*[.06,.45,1])
    cx,cy = anchor+pad+tip
    x0,y0 = round(cx)-150,round(cy)-150
    tile = out[y0:y0+300,x0:x0+300]
    y,x = np.indices((300,300),dtype=np.float32)
    x += x0+.5-cx
    y += y0+.5-cy
    t,r = x*ex+y*ey, y*ex-x*ey
    clip = lambda a: np.clip(a,0,1)

    def noise(size):
        # Smooth value noise, with a different phase at each octave.
        a,b = (v/size+160/size+1 for v in (x,y))
        j,k = a.astype(int),b.astype(int)
        grid = rng.standard_normal((int(320/size)+5,)*2,dtype=np.float32)
        a,b = a-j,b-k
        a,b = a*a*(3-2*a),b*b*(3-2*b)
        return ((1-a)*grid[k,j]+a*grid[k,j+1])*(1-b)+((1-a)*grid[k+1,j]+a*grid[k+1,j+1])*b

    n = noise(12)*.61+noise(5)*.36+noise(2.4)*.18
    m = noise(17)*.66+noise(6)*.34+noise(3)*.15
    u = t/q + n*4
    v = r + m*3.6
    length = 104 if big else 60
    # Distorted hot gas streams. A short overlapping pulse fills the muzzle plane.
    def stream(start, end, slope, radius, offset=0):
        phase = (u-start)/(end-start)
        w = radius*(.88+.21*np.sin(phase*5)-.46*clip(phase))
        dr = v-offset-slope*(u-start)
        return np.exp(-.72*(dr/np.maximum(2,w))**2
                      - (np.minimum(u-start,0)/6)**2
                      - (np.maximum(u-end+9,0)/9)**2)*clip(1.13-.74*phase+.08*n)

    fire = stream(0, length if big else 22, .02, 12 if big else 8)
    for j in range(5 if big else 3):
        slope = (-1)**j*math.tan(math.radians(rng.uniform(12,35)))*(1+.85*face)
        if j<2:
            slope = (-1)**j*(.46+.34*face)
        fire = np.maximum(fire,stream(2,length*rng.uniform(.36,.72)*(1-.25*face),slope,rng.uniform(4,9)+3*face,slope*10)*.86)
    if not big:
        for j in range(3):
            a = 33+j*12
            fire += stream(a,a+11,rng.uniform(-.35,.35),rng.uniform(4,8),rng.uniform(-13,13))*.67
    if big:
        fire += face*.52*np.exp(-((u-20)/24)**2-(v/24)**2)*clip(.8+.28*m)
    fire *= clip((u+7)/12)*(.89+.19*n)
    # Project the active bores from the same rotating six points as the model.
    hot = np.zeros_like(x)
    for j in ([1,2] if big else [0]):
        a = tau*(j/6+i/24)
        bx,by = 10.96*(side*math.cos(a)+up*math.sin(a))
        along = (x-bx)*ex+(y-by)*ey
        cross = (y-by)*ex-(x-bx)*ey
        spread = clip(along/16)
        jet = np.exp(-((cross+spread*(m*2+.42*(by*ex-bx*ey)))/(4.5+spread*5))**2
                     -(np.minimum(along,0)/4)**2-(np.maximum(along,0)/17)**2)
        hot = np.maximum(hot,jet*(1+.24*spread*n))
    rgb = tile[...,2::-1].astype(float)/255
    alpha = tile[...,3]/255.
    # The backs of the barrels occlude the root when facing away.
    vis = 1-alpha*(1-face)
    fire = np.maximum(fire*vis,hot*1.25*face**.55)
    fire = np.maximum(fire,clip((t+5)/6)*np.exp(-(r/15)**4-(t/17)**2)*vis*(1 if big else .7))
    # Two scales of diffusion preserve narrow threads inside the hot plume.
    blur = fire.copy()
    for axis in (0,1):
        blur = sum(np.roll(blur,k,axis)*w for k,w in enumerate(
            [1,4,10,16,19,16,10,4,1],-4))/81
    fire = .54*fire+.46*blur
    power = 1 if big else .54
    light = np.exp(-(t/36)**2-(r/18)**4)*alpha*power*(.45+rgb[...,0]*.84)
    rgb += light[...,None]*[.91,.39,.086]
    smoke = 0 if big else clip(.39+.21*m+.15*n)*np.exp(-((u-46)/32)**2-((v+10)/22)**2)
    if not big:
        rgb = rgb*(1-smoke[...,None])+smoke[...,None]*[.34,.30,.27]
        alpha += smoke*(1-alpha)
    glow = np.exp(-((t-12)**2+r*r)/1340)*power
    rgb += glow[...,None]*[.44,.16,.028]
    # Scattered emission around the brightest gas softens the transition into smoke.
    haze = .25*np.exp(-((u-26)/42)**2-(v/23)**2)*clip(.72+.28*n)*vis*power
    rgb += haze[...,None]*[1,.48,.08]
    a = clip(fire*1.76)
    color = np.stack([clip(.66+fire*2),clip(.13+1.36*fire),clip((fire-.39)*1.45)],-1)
    rgb = rgb*(1-a[...,None])+color*a[...,None]
    alpha += a*(1-alpha)
    for j in range(7 if big else 4):
        advance = rng.uniform(.39,1.07)*length*q
        drift = rng.uniform(-1,1)*37
        angle = drift/(advance+10)+rng.uniform(-.1,.1)
        dt,dr = t-advance,r-drift
        spark = np.exp(-(dt/rng.uniform(2,5))**2-((dr-angle*dt)/.83)**2)
        rgb += spark[...,None]*[1,.65,.18]
    tile[...,:3] = np.rint(255*clip(rgb[...,::-1]))
    tile[...,3] = np.rint(alpha*255)
    tile[...,4][(a>.001)|(glow>.004)|(light>.001)|(alpha==0)] = 0
    return out, tuple((anchor+pad)//4)


def bare_cell(sheet,d,i):
    w,h = (size*4 for size in GUN[0])
    return sheet[(i-1)*h:i*h,d*w:(d+1)*w]


def study():
    sheet = np.load(OUTFILE+'bare.npy')
    result = np.empty((4*160,4*244,3),np.uint8)
    for j,d in enumerate([4,6,8,0,2,10,12,14]):
        for i in (1,2):
            img,anchor = flame(bare_cell(sheet,d,i),d,i)
            tip,f,_,_ = muzzle(d,i)
            x,y = np.rint(np.array(anchor)*4+tip+f*28).astype(int)
            tile = img[y-80:y+80,x-122:x+122]
            bg = [(185,153,108),(57,39,32),(60,88,43)][j%3]
            row,col = (j//4*2+i-1)*160,j%4*244
            result[row:row+160,col:col+244] = np.minimum(255,tile[...,2::-1]+(1-tile[...,3:4]/255)*bg)
    K.png(OUTFILE+'study.png',976,640,result.tobytes())


if step == 'study':
    study()


def sprite_key(t,d,i):
    ox,oy,o = frame(t,d,i)
    w,h,v = K.raw_hash(L,o)
    return v,w,h,u(o+4)&1


def records_of(path):
    data = open(path,'rb').read()
    count = struct.unpack_from('<I',data,12)[0]
    records = {}
    for j in range(count):
        rec = struct.unpack_from('<4I4iI',data,20+j*36)
        x,y,w,h,off = rec[4:]
        records[rec[:4]] = (x,y,w,h,data[off:off+w*h*5])
    return records


def add_flash(p,d,i,gun):
    img,anchor = flame(gun,d,i)
    # Pack.add crops by alpha > 6. Include light-only pixels too.
    ys,xs = np.nonzero(img[...,:4].any(axis=2))
    x,y = int(xs.min()),int(ys.min())
    w,h = int(xs.max()+1-x),int(ys.max()+1-y)
    assert x>0 and y>0 and x+w<img.shape[1] and y+h<img.shape[0]
    cell = img[y:y+h,x:x+w]
    ox,oy,o = frame(1088,d,i)
    key = sprite_key(1088,d,i)
    p.mine.add(u(o+8))
    p.found[key] = (x+4*(ox-anchor[0]),y+4*(oy-anchor[1]),w,h,len(p.blob),('turret',d,i))
    p.blob += cell[...,:4].tobytes()+cell[...,4].tobytes()


def revise():
    path = K.R+'bin/HD/'+NAME+'.hds'
    before = records_of(path)
    sheet = np.load(OUTFILE+'bare.npy')
    p = Pack()
    changed = {sprite_key(1088,d,i):(d,i) for d in range(16) for i in (1,2)}
    for t,count in TABLES.items():
        for d in range(16):
            for i in range(count):
                p.mine.add(u(frame(t,d,i)[2]+8))
                assert (sprite_key(t,d,i) in changed) == (t==1088 and i in (1,2))
    for key,(x,y,w,h,blob) in before.items():
        if key in changed:
            d,i = changed[key]
            add_flash(p,d,i,bare_cell(sheet,d,i))
        else:
            p.found[key] = (x,y,w,h,len(p.blob),('preserved',0,0))
            p.blob += blob
    p.save(NAME)
    after = records_of(path)
    assert before.keys()==after.keys()
    assert all(before[k]==after[k] for k in before if k not in changed)
    assert len(changed)==32 and set(changed)<=after.keys()
    print(len(changed),'replaced,',len(after)-len(changed),'byte-identical sprites')


def pack():
    p = Pack()
    for kind, t, idle, cell, anchor, size in [('hull',1408,1280,*HULL,16),
                                             ('turret',1088,1152,*GUN,4)]:
        for start in range(0,16,size):
            img = load(OUTFILE+kind+str(start)+'.png',vivid=1.12,contrast=1.14)
            for d in range(start,start+size):
                if kind=="turret":
                    anchor=gun_anchor(d)
                for i in range(TABLES[t]):
                    if t==1088 and i in (1,2):
                        add_flash(p,d,i,bare_cell(img,d-start,i+1))
                    else:
                        p.add(kind,11,t+4*d,d,i,img,d-start,i,cell,anchor)
                # Idle reuses either track phase, depending on heading.
                row = next((i for i in range(TABLES[t])
                            if frame(idle,d,0)[2] == frame(t,d,i)[2]), 0)
                p.add(kind,11,idle+4*d,d,0,img,d-start,row,cell,anchor)
    p.save(NAME)


def check():
    data = open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,n,_ = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale) == (b'KHDS',1,4)
    records = {}
    for j in range(n):
        hdr = struct.unpack_from('<4I4iI',data,20+j*36)
        records[hdr[:4]] = hdr[4:]

    def read(t,d,i):
        ox,oy,o = frame(t,d,i)
        w,h,v = K.raw_hash(L,o)
        x,y,cw,ch,off = records[v,w,h,u(o+4)&1]
        pixels = np.frombuffer(data,np.uint8,cw*ch*5,off)
        rgba = pixels[:cw*ch*4].reshape(ch,cw,4)
        mask = pixels[cw*ch*4:].reshape(ch,cw)
        assert ((mask>128)&(rgba[...,3]>128)).sum()>250
        return x-4*ox,y-4*oy,rgba[...,2::-1],rgba[...,3:]/255.

    for d in range(16):
        angle=math.pi-d*math.pi/8
        projected=np.array(correction(d))+[-8*math.sin(angle),-8*SE*math.cos(angle)-25.5*math.cos(math.radians(50))]
        error=max(np.linalg.norm(projected-mount(d,i)) for i in range(2))
        print("bearing %2d  %.3f px" % (d,error))
        assert error<1
    for t,count in TABLES.items():
        for d in range(16):
            for i in range(count):
                read(t,d,i)
    a = np.full((6*332,4*2*448,3),(192,162,118),np.uint8)
    for j,d in enumerate(list(range(16))+[4]*4+[8]*4):
        idle = j<16
        i = 0 if idle else j%4
        dx,dy = mount(d,i%2)
        for k,fetch in enumerate((lambda t,d,i: original(t,d,i,4),read)):
            x = (j%4*2+k)*448 + (142 if j//4==4 else 224)
            y = j//4*332 + (167 if j//4==5 else 220)
            paste(a,x,y,fetch(1280 if idle else 1408,d,i%2))
            paste(a,x+dx*4,y+dy*4,fetch(1152 if idle else 1088,d,i))
    K.png(OUTFILE+'check.png',a.shape[1],a.shape[0],a.tobytes())
    import subprocess
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',
                    OUTFILE+'check.png','--out',DESIGN+'check.jpg'],check=True)
    print('Verified',n,'records and',sum(TABLES.values())*16,'frame lookups')


if step in ('hull','finish','redeck'):
    draw('hull',range(2),range(16),*HULL,'hull0',8)
if step in ('turret0','turret8','finish'):
    first = 0 if step=='finish' else int(step[-1])
    for start in range(first,16 if step=='finish' else first+8,4):
        draw('turret',range(4),range(start,start+4),*GUN,'turret'+str(start),9)
if step in ('pack','finish','redeck'):
    pack()
    check()
elif step == 'flash':
    revise()
    check()
elif step == 'check':
    check()

if step == 'bare':
    draw('turret',[1,2],range(16),*GUN,'bare',9)
    np.save(OUTFILE+'bare.npy',load(OUTFILE+'bare.png',vivid=1.12,contrast=1.14))


def packed_reader(path):
    records = records_of(path)

    def read(t,d,i):
        x,y,w,h,blob = records[sprite_key(t,d,i)]
        ox,oy,_ = frame(t,d,i)
        rgba = np.frombuffer(blob,np.uint8,w*h*4).reshape(h,w,4)
        return x-4*ox,y-4*oy,rgba[...,2::-1],rgba[...,3:]/255.
    return read


def comparison():
    import subprocess
    old = packed_reader(OUTFILE+'preflash.hds')
    new = packed_reader(K.R+'bin/HD/'+NAME+'.hds')
    # Each pair of rows is a direction. Groups of three show original, previous and new.
    grounds = [(188,158,115),(59,41,34),(68,94,45)]
    W,H = 288,256
    result = np.full((16*(H+3),9*(W+2),3),25,np.uint8)
    for j,d in enumerate(range(0,16,2)):
        for i in (1,2):
            tip,f,_,_ = muzzle(d,i)
            x,y = np.rint(400-tip-f*21).astype(int)
            for k,read in enumerate((lambda t,d,i: original(t,d,i,4),old,new)):
                for g,bg in enumerate(grounds):
                    tile = np.full((800,800,3),bg,np.uint8)
                    dx,dy = mount(d)
                    paste(tile,x-4*dx,y-4*dy,read(1280,d,0))
                    paste(tile,x,y,read(1088,d,i))
                    row,col = (2*j+i-1)*(H+3),(3*g+k)*(W+2)
                    result[row:row+H,col:col+W] = tile[400-H//2:400+H//2,400-W//2:400+W//2]
    K.png(OUTFILE+'flash.png',result.shape[1],result.shape[0],result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    OUTFILE+'flash.png','--out',DESIGN+'flash.jpg'],check=True)


if step == 'compare':
    comparison()
