"""Evolved blacksmith. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'blacksmith'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[8]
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

# UnitStat lookup bases 352, 480, 416 and 288. Single pictures
# select slot 8. The build sequence instead selects slots 0, 1, 2.
# attach_blacksmith uses 224 + 8*4. There is no point 0 on the parent.
# Finished, placement, three construction pictures, damaged, four DockPoint frames.
TABLES = {384:[0],512:[1],416:[2],420:[3],424:[4],320:[5],256:[6,7,8,9]}
FRAMES = [(t,f) for t,seq in TABLES.items() for f in range(len(seq))]

if STEP=='reference':
    pic = np.full((5*144,2*168,3),165,np.uint8)
    digits = [31599,11415,29671,29647,23497,31183,31215,29257,31727,31695]
    for i,(t,f) in enumerate(FRAMES):
        x,y=i%2*168,i//2*144
        original(pic,x+77,y+82,t,f)
        for j,c in enumerate(f'{t}/{f}'):
            for k in range(15):
                if (4772 if c=='/' else digits[int(c)])>>(14-k)&1:
                    a,b=x+4+j*8+k%3*2,y+3+k//3*2
                    pic[b:b+2,a:a+2]=24
    K.png(DESIGN+'original.png',2016,4320,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin, cos, pi
from vehicles import place

CW,CH,AX,AY=190,140,88,76
PATH=OUT+'/blacksmith_'
V=Vector

# Ground coordinates and rise measured in projected pixels.
def point(x,y,z):
    return V((x,-y/SE,z/CE))*PX

def face(x,y,d=0):
    return ground(x,y)+V((0,-CE,SE))*d*PX

def solid(vertices,faces,m,b=0,smooth=False):
    o=mesh_object(m.name,vertices,faces,m,smooth)
    if b:
        mod=o.modifiers.new('chamfer','BEVEL')
        mod.width=b*PX
        mod.segments=2
        mod.harden_normals=True
    return o

def slab(a,b,m,r=.14):
    n=len(a)
    return solid(a+b,[tuple(range(n))[::-1],tuple(range(n,2*n))]+[
        (i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m,r)

def tube(path,radii,m,n=10,smooth=True):
    vs=[]
    for j,p in enumerate(path):
        axis=(path[min(j+1,len(path)-1)]-path[max(j-1,0)]).normalized()
        u=axis.cross(V((0,0,1)) if abs(axis.z)<.9 else V((1,0,0))).normalized() if not j else v.cross(axis).normalized()
        v=axis.cross(u).normalized()
        vs.extend(p+PX*radii[j]*(u*cos(i*2*pi/n)+v*sin(i*2*pi/n)) for i in range(n))
    fs=[tuple(range(n))[::-1],tuple(range(len(vs)-n,len(vs)))]
    for j in range(0,len(vs)-n,n):
        for i in range(n):
            a=j+i
            b=j+(i+1)%n
            fs.append((a,b,b+n,a+n))
    return solid(vs,fs,m,0,smooth)

def rod(a,b,r,m,end=None,n=12):
    tube([a,b],[r,r if end is None else end],m,n,False)

FX=K.R+'bin/HD/blacksmith.fx'
effects=[]

def site(k,forge,iron,brass,rope,bone,blue):
    def mark(kind,p):
        effects.append((kind,p.x/PX,-(SE*p.y+CE*p.z)/PX,k-2))

    bark=material('bark',(.105,.064,.038),.88,0,.62,6,.37)
    split=material('split logs',(.156,.094,.056),.87,0,.53,3,.26)
    hemp=material('bindings',(.44,.295,.17),.88,0,.52,10,.26)
    def bind(p,r=1.36):
        for i in [-1,0,1]:
            a=p+V((0,0,i*.55))*PX
            rod(a,a+V((0,0,.48))*PX,r,hemp,r-.08)
    def trunk(a,b,r):
        tube([a,a.lerp(b,.42)+V((.51,-.25,0))*PX,b],[r,r*.93,r*.77],bark,9,False)

    # Trestle with a split-log deck and a ladder on the near face.
    deck=20 if k==3 else 27
    left,right=(-55,-42) if k==3 else (-56,-45)
    for y in (11,20):
        for x in (left,right):
            h=deck+(8 if y==11 else 3)
            foot=point(x,y,0)
            top=point(x+(.85 if x==left else -.65),y,h)
            if y==20 and x==right:
                tube([foot,foot.lerp(top,.14),foot.lerp(top,.65)+V((.065,0,0)),top],
                     [1.4,.99,.76,1.28],bone)
            else:
                trunk(foot,top,1.13)
            for z in (5,deck-1,deck+1.6):
                bind(foot.lerp(top,z/h))
        rod(point(left,y,deck-1),point(right,y,deck-1),1,bark)
    for i in range(4):
        y=10.5+2.6*i
        slab(*[[point(x,y+u,z) for x,u in [(left-1,0),(right+1,0),(right+1,2.5),(left-1,2.5)]]
               for z in (deck-.45,deck+.62)],split if i%2 else bark,.21)
    for x in (left,right):
        a,b=point(x,20,5),point(x,11,deck-1)
        tube([a,a.lerp(b,.12),a.lerp(b,.72),b],[1.25,.8,.67,1.19],bone)
    rod(point(left,11,deck+6),point(right,11,deck+6),.83,bark)
    for x in (left+1,right-1):
        bind(point(x,11,deck+6))
    for z in range(3,deck,4):
        rod(point(left,21,z),point(right,21,z+.45),.68,split)
    if k==4:
        for p in [forge(-6,0,38.68),forge(4,0,24),forge(18,0,8)]:
            mark('weld',p)
        return

    for p in [forge(-5,4,14),forge(4,4,20),forge(-3,.7,4)]:
        mark('weld',p)
    # Braced derrick with an iron pulley and a stone in a two-leg sling.
    def arm(x,z):
        return point(x,11,z)
    trunk(arm(-18,0),arm(-18,47),1.58)
    trunk(arm(-14,44),arm(-47,46),1.48)
    rod(arm(-18,34),arm(-28,45),.96,bark)
    for z in (9,34,44.4):
        bind(arm(-18,z),1.86)
    for x in (-44,-28,-22):
        for u in (-.6,0,.6):
            z=44-(x+14)/16.5
            rod(arm(x+u,z),arm(x+u+.49,z),1.74,hemp)
    rod(arm(-18,9),arm(-43,43),.38,rope)
    for y,r,m in [(11,2.5,iron),(12,1.95,brass),(13, .78,iron)]:
        rod(point(-43,y-1,43),point(-43,y,43),r,m)
    rod(arm(-44,43),arm(-44,38),.47,hemp)
    slab(*[[point(-44+x,11+y,z) for x,y in [(-4,-2),(3,-2),(4,1),(3,2),(-4,2)]]
           for z in (30,34)],material('hoist stone',(.146,.122,.096),.89,0,.62,8,.37),.54)
    for sign in (-1,1):
        tube([arm(-44,38),point(-44+sign*3,13.3,34),point(-44+sign*3,13.3,30),
              point(-44+sign*3,9,30),arm(-44,38)],[.43]*5,hemp)
    bind(arm(-44,38),.96)

    # Open fire basket. The engine supplies flames above the rim.
    def pole(z,r=0,t=0):
        return point(63+r*cos(t),14+SE*r*sin(t),z)
    trunk(pole(0),pole(26),1.21)
    rod(pole(17),pole(22),1.49,blue)
    for z in (2,17,23):
        bind(pole(z),1.57)
    rod(pole(24),pole(26),1.57,iron,2.2)
    for i in range(9):
        t=i*2*pi/9
        rod(pole(26,2,t),pole(30,3.17,t),.45,iron)
    for z,r in [(27,2.35),(30,3.17)]:
        tube([pole(z,r,i*pi/12) for i in range(25)],[.52]*25,iron)
    mark('fire',pole(30))

# Projected bounds, relative to the MOBD origin, in original pixels.
# Forge steps x -60..-3, feet y 19..11. Flue x -40..-22, lip y -44..-30.
# Arch x -43..-19 y -1..16. Hide x -12..50, front feet (-12,10),(38,20)
# and crown (13,-8)..(25,-20). Skull x 8..28 y -30..-9.
# Stacks radius 10 at (-6,-12),(55,8), rises 29 and 22.
# Saw centres (-3.5,-50),(52,-30), radii 9. Swept arms 36 across.
def build(k):
    rng=np.random.default_rng(105)
    dark=material('carbon',(.002,.001,.001),1)
    dark.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=0
    iron=material('iron',(.142,.13,.118),.54,.4,.62,9)
    brass=material('bronze',(.265,.122,.056),.41,.54,.36,7)
    rust=material('oxide',(.17,.064,.025),.8,.22,.69)
    rope=material('twine',(.29,.18,.088),.86,0,.48)
    bone=material('ivory',(.319,.273,.211),.95,0,.45,8,.29)
    hides=[]
    for i,col in enumerate([(.078,.151,.453),(.116,.206,.539),(.052,.107,.319),(.067,.151,.426)]):
        m=material('canvas'+str(i),col,1,0,.22,4,.24)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
        hides.append(m)
    blue=hides[0]
    tread=material('rubber',(.025,.022,.019),.9,0,.48,8,.28)
    edge=material('worn metal',(.234,.174,.113),.68,.28,.56,11)
    saw=material('ferric',(.052,.021,.009),.88,.16,.78,8,.39)
    dust=material('dust',(.116,.074,.043),1,0,.55)
    damaged=k==5
    if k>=6:
        # Riveted sheet vanes on the fixed saw axles.
        sheet=material('salvaged iron',(.11,.082,.06),.94,.14,.29,7,.17)
        lip=material('abraded fold',(.242,.198,.151),.91,.18,.26,8,.17)
        patina=material('pitting',(.086,.047,.026),.96,.13,.51)
        for j,(x,y) in enumerate([(-3.5,-50),(52,-30)]):
            angle=[[-.16,.56,1.57,-.76],[.32,.84,1.57,-.58]][j][k-6]
            def blade(u,v,d):
                u*=[[1,.87,.905,1],[ .91,.95,.90,.75]][j][k-6]
                return face(x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),d)
            for s in [-1,1]:
                broad=s==(-1 if j==0 and k==8 else 1)
                width=1 if broad else .44
                def rim(u,v,d):
                    return blade(s*u,s*v*width,d+s*v*.11)
                outline=[(1,-1.31),(5,-2.51),(12,-3.26),(12.55,-2.98),(13,-3.24),
                         (15.85,-3.09),(17.35,-1.39),(17.65,1.09),(15.38,2.87),(10,2.74),
                         (9.35,2.18),(9,2.74),(5,2.29),(1,1.28)]
                slab(*[[rim(u,v,d) for u,v in outline] for d in (20,20.49)],sheet,.06)
                # Creased corner and a ragged line of corrosion along the cut.
                slab(*[[rim(17.65,1.09,d),rim(16.75,2.4,d+1.27),rim(15.38,2.87,d)]
                       for d in (20,20.49)],patina,.05)
                path=[rim(u,v,20.54) for u,v in outline[1:7]]
                tube(path,[.11,.21,.09,.19,.16,.09],lip,6)
                rod(rim(2,1.15,20.54),rim(8,2.48,20.54),.43,patina,.14)
                rod(rim(1,0,20.6),rim(9,0,20.6),.52,patina,.16)
                for u,v,r in [(14,-2.62,.45),(13.2,-2.38,.26),(16,.95,.29),(10,2.4,.33)]:
                    rod(rim(u,v,20.52),rim(u+1.16,v*.86,20.52),r,patina,.07)
                for u in [4,7]:
                    rod(rim(u,0,20.9),rim(u,0,21.24),.38,lip)
            for r,d,m in [(3,22,iron),(2.49,23,sheet),(1.28,24,lip),(.53,24.3,patina)]:
                rod(face(x,y,d-1.7),face(x,y,d),r,m,r*.9,16)
        # Nested tongues and sparks in the mouth of the forge.
        for layer,(col,scale) in enumerate([((.58,.028,.001),1),((1,.155,.003),.64),((1,.43,.018),.19)]):
            m=material('coal'+str(layer),col)
            bs=m.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value=(*col,1)
            bs.inputs['Emission Strength'].default_value= .32
            for i in range(9):
                x=-36+i*1.39
                y=12-.14*(x+30)
                h=(3.25+1.42*sin(3*i+2*k)+1.23*cos(i+k))*scale
                path=[face(x+sin(5*t+k+i)*t*1.08,y-t*h,31+layer*4) for t in (0,.28,.6,1)]
                tube(path,[.95,.76,.38,.04],m)
                if layer==1 and i%2==k%2:
                    rod(face(x,y-4-i%3,32),face(x+.19,y-4.55-i%3,32),.19,m,.1)
        return

    # Barrel vault with hide strips pierced by lacing; back edge recedes right.
    def roof(i,t,h=0):
        a=i*pi/36
        sag=sin(3*pi*t)**2
        fray=max(0,1-15*t)*(.4*sin(17*i)+.34*cos(9*i))
        return point(13-24.9*cos(a)+12*t,14.9-4.9*cos(a)-11.2*t+fray,
                     .7+22.25*sin(a)+h+(.53-2.12*sag+.33*sin(5*i+3*t)+.24*sin(2*i-12*t))*sin(a))
    # Irregular selvage and seams over three separate cuts of hide.
    holes={(26,4),(27,4),(9,8),(31,1)}
    if damaged:
        holes.update((i,j) for i in range(18,30) for j in range(8)
                     if (i-23)**2+(j-2)**2 < 23+6*sin(i*4+j*3))
        holes.update([(11,0),(12,0),(12,1),(13,2),(15,0)])
    for j in range(12):
        vs,fs=[],[]
        for i in range(36):
            if (i,j) in holes: continue
            n=len(vs)
            vs.extend(roof(i+u,(j+v)/12) for u,v in [(0,0),(1,0),(1,1),(0,1)])
            fs.append((n,n+1,n+2,n+3))
        solid(vs,fs,hides[[0,1,2][j//4]])
    for j in [4,8]:
        for i in range(36):
            if (i,j) in holes: continue
            rod(roof(i,j/12,.14),roof(i+1,j/12,.14),.22,tread)
            if i%2:
                rod(roof(i,j/12-.032,.32),roof(i+.28,j/12+.034,.3),.15,rope)
    # Cross seams and an overlapping repair on the right slope.
    for i in (12,28):
        for j in range(12):
            if (i,j) in holes: continue
            rod(roof(i,j/12,.23),roof(i,(j+1)/12,.23),.24,tread)
            if j%2:
                rod(roof(i-.24,j/12,.31),roof(i+.24,j/12+.02,.31),.16,rope)
    for i in range(23,26):
        for j in range(4,8):
            if (i,j) in holes: continue
            solid([roof(i+u,(j+v)/12,.28) for u,v in [(0,0),(1,0),(1,1),(0,1)]],
                  [(0,1,2,3)],hides[2])
            if i in (23,25):
                a=i+(i==25)
                rod(roof(a-.21,j/12,.42),roof(a+.17,j/12+.032,.43),.15,rope)
    for t in [0,1/3,2/3,1]:
        path=[roof(i,t,.31) for i in range(37)]
        tube(path,[.55+.13*cos(i*.52+t) for i in range(37)],bone)
        for i in range(4,34,2):
            rod(roof(i,t-.064,.81),roof(i+.32,t+.064,.81),.26,rope)
    for i in range(6,35):
        if (i,0) in holes: continue
        end=2.1+.94*sin(i*4)
        # Draped scalloped hem with torn ends.
        hem=[roof(i+u,0,h) for u,h in [(0,0),(1,0),(.89,-end*.63),(.52,-end),(.15,-end*.76)]]
        solid(hem,[(0,1,2,3,4)],hides[0])
        if damaged and i in [10,13,16,19,28,30]: end+=5
        tube([roof(i,0),roof(i,-.02,-.47),roof(i+.24,0,-end)],
             [.49,.42,.04],dust if i>30 or i<8 else hides[i%4])
    if damaged:
        for i,j in sorted(holes):
            if (i,j+1) in holes or j>=7: continue
            t=(j+1)/12
            length=1.6+sin(i*7)*1.25
            a,b=roof(i,t),roof(i+1,t)
            rim=[a,b,b.lerp(a,.41)-V((.02,.04,length*PX)),a-V((0,0,.09))]
            slab(rim,[p+V((0,.02,-.035)) for p in rim],hides[2],.04)
    for j in range(26):
        t=j/26
        rod(roof(35,t,.1),roof(33.28-.73*sin(j*3),t+.038,.1),.58,dust,.11)
    # The back of the tent is closed with dark hide.
    for i in range(36):
        a,b=roof(i,1),roof(i+1,1)
        solid([a,b,V((b.x,b.y,0)),V((a.x,a.y,0))],[(0,1,2,3)],dark)
    if k==2:
        return
    for i in [7,29]:
        top=roof(i,0)
        x,y=top.x/PX,-top.y*SE/PX
        tube([point(x,y,0),point(x,y,1.2),top*.5+point(x+.9,y,0)*.5,top-V((0,0,.25)),top],
             [2.05,1.75,.96,1.55,2.12],bone)
        for z in [.1,.17,.24]:
            rod(top-V((0,0,z)),top-V((0,0,z+.066)),1.92,rope)
    if k in (0,5):
        # Menagerie skull, rotated down the front slope. Batch its facets by material.
        i=2
        transform=Matrix.Translation(point(21,9.1,26.4)) @ Matrix.Rotation(-.57,4,'Z') @ Matrix.Rotation(.26,4,'X') @ Matrix.Scale(.94*PX,4)
        pieces={}
        def facet(points,m):
            vs,fs=pieces.setdefault(m,([],[]))
            fs.append(tuple(range(len(vs),len(vs)+len(points))))
            vs.extend(transform @ V(p) for p in points)
        def line(a,b,r,m,n,*args):
            ra,rb=r if isinstance(r,tuple) else (r,r)
            rod(transform @ V(a),transform @ V(b),ra*.94,m,rb*.94,n)
        char,bark,ivory,shale=dark,tread,bone,dust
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
            if not j:continue
            for t,(v,depth) in enumerate(ring):
                n=(t+1)%48
                patch=sin(t*.47+i)+cos(y*.93-t*.24)+.35*sin(2*t+y)
                m=char if depth<.64 else stain if depth<1.06 or (patch>1.28 and (y>2 or v.z<-.3)) else skullbone
                facet([rings[-2][t],rings[-2][n],ring[n][0],v],m)
        for ring in (rings[0],rings[-1]): facet(ring,stain)
        for mat,(vs,fs) in pieces.items(): solid(vs,fs,mat)
        for sign in (-1,1):
            # Slim lower jaw, broken shadow line and recessed tooth roots.
            jaw=[(sign*w*wide,y*length,z) for w,y,z in
                 [(4.4,1,-1.4),(4.21,-4,-2.34),(3.14,-8,-3.12),(2.03,-13,-3.39),(.77,-15,-3.28)]]
            for j,(a,b) in enumerate(zip(jaw,jaw[1:])):
                line(a,b,(1.18-.21*j,.98-.21*j),skullbone,9)
                if j>0:
                    lift=V((0,0,1.08-.16*j))
                    line(V(a)+lift,V(b)+lift,.19,bark,6,0)
            for y in (-7,-8.6,-10.4):
                v=V((sign*(3.31+.27*(y+7))*wide,y*length,-2.72))
                line(v,v+V((0,-.16,-.48)),(.34,.26),ivory,6,0)
        for j,(y,t) in enumerate([(6,1.46),(3,.57),(-4,1.8),(-9,1.48)]):
            for n in range(6):
                v=surface(y,t)[0]
                y-=.54
                t+=.065*sin(i+n*3)+.049*(-1)**j
                line(v,surface(y,t)[0],(.115-.011*n,.096-.011*n),shale,5,0)
    stone=[material('basalt'+str(i),(.101*v,.09*v,.08*v),.99,0,.23,15,.27)
           for i,v in enumerate([.62,.87,1.09,1.32])]
    for mat in stone:
        mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.29
    chipped=material('fresh chipped edge',(.214,.187,.156),.94,0,.29,12,.25)
    def forge(x,y,z):
        return point(-31+x,15-.15*x-y,z)
    def brick(x,y,z,w,l,h,m=None):
        # Broken corners and projecting courses catch the overhead sun.
        mat=m or rng.choice(stone)
        if not m:
            # Soot deposits on the cap and immediately above the arch.
            if z>=42 or (16<=z<=24 and abs(x+w*.5)<8):
                mat=stone[stone.index(mat)//2]
        c=min(rng.uniform(.43,1.48),w*.23,l*.24)
        def course(d):
            return [forge(x+u+rng.uniform(-.16,.16),y+v+rng.uniform(-.19,.19),z+d+rng.uniform(-.23,.23))
                    for u,v in [(c,0),(w-c,0),(w,c),(w,l-c),(w-c,l),(c,l),(0,l-c),(0,c)]]
        low,high=course(0),course(h)
        if rng.random()<.28:
            high[1]+=V((-.6,.26,-.66))*PX
            high[2]+=V((-.16,.12,-.38))*PX
        slab(low,high,mat,.29)
        if y<=0 and not m:
            # Thin exposed planes on impact fractures along the leading arris.
            span=rng.uniform(.3,.93)
            tip=high[0].lerp(high[1],span)
            down=V((0,-.26,-.54))*PX
            solid([high[0]+down*.38,high[0].lerp(tip,.42)+down,
                   tip+down*.22,tip+V((0,.28,.09))*PX,
                   high[0]+V((0,.23,.13))*PX],[(0,1,4),(1,2,3,4)],chipped)
            rod(high[0],tip,.22,chipped,.09)
            if rng.random()<.36:
                p=high[0].lerp(high[1],.61)
                tube([p+V((dx,-.18,dz))*PX for dx,dz in [(0,0),(.28,-1),(-.43,-2)]],[.18,.22,.03],tread)
    if k!=3:
        brick(-13,5,0,26,8,16,dark)
        for row in range(4):
            for side in [-1,1]:
                brick(8*side-3,3.3,row*3,6,3,3,tread)
        for i in range(14):
            a=pi*(i+.5)/14
            hot=material('scorched'+str(i),(.065,.034,.021),.88,0,.72,8,.46)
            bs=hot.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value=(1,.134,.014,1)
            bs.inputs['Emission Strength'].default_value=.094/(1+3*sin(a))
            rod(forge(10.8*cos(a),3,3+10*sin(a)),forge(10.2*cos(a),1.4,3+10*sin(a)),1.47,hot,1.29,6)
    else:
        for i in range(4):
            brick(-12+i*6,.7,0,6,7,4)
    brick(-13,-.4,0,26,1.3,1,dark)
    for j in range(6 if k!=3 else 2):
        width=28.75-j*2.65 if k!=3 else 26-j*3
        for s in [-1,1]:
            left=12 if j<4 else 0
            n=max(1,round((width-left)/6))
            joints=np.linspace(left,width,n+1)
            joints[1:-1]+=rng.uniform(-1.56,1.56,n-1)
            for a,b in zip(joints,joints[1:]):
                brick(a if s>0 else -b,0,j*4,b-a,13,4)
        if j<4:
            brick(-12,6,j*4,24,7,4)
    if k!=3:
        for i in range(13):
            def arch(y):
                return [forge(r*cos(a*pi/13),y,3+1.03*r*sin(a*pi/13))
                        for a,r in [(i,12),(i,17),(i+1,17),(i+1,12)]]
            slab(arch(-.84),arch(4),rng.choice(stone[:2] if 4<=i<=8 else stone),.26)
        for j in range(6):
            z=24+j*3.67
            for start in (-11,-1):
                brick(start,9,z,10,3,3.67)
            for x in [-11,5]:
                brick(x,3,z,4,6,3.67)
            cuts=[[-11,-4,1,9],[-11,-4,3,9],[-11,-6,1,5,9],
                  [-11,-3,4,9],[-11,-7,0,9],[-11,-2,4,9]][j]
            for a,b in zip(cuts,cuts[1:]):
                if damaged and j==5 and a in [-2,4]:
                    brick(a,0,z,b-a,3,1 if a==4 else 2.3)
                    continue
                if damaged and (j,a) in [(1,-4),(2,-6),(2,1),(3,-3)]:
                    # Missing courses, jagged stubs tapering into the cavity.
                    left=a<0
                    u=a if left else b
                    ext=1 if left else -1
                    length=1.5 if j==2 else 3.5
                    def fracture(depth):
                        return [forge(u+ext*dx,depth,z+dz) for dx,dz in
                                [(0,0),(length,0),(length*.52,1.67),(length+.34,3.63),(0,3.63)]]
                    slab(fracture(0),fracture(3),stone[1],.21)
                    continue
                brick(a,0,z,b-a,3,3.67)
        # Recessed flue with a carbon lining below the exposed capstones.
        soot=material('flue soot',(.014,.011,.009),1,0,.62,5,.46)
        brick(-7,3,24,12,6,2,dark)
        brick(-7.1,8.36,26,12.2,.94,19.57,soot)
        for x in (-7.32,4.52):
            brick(x,2.92,26,.8,6,19.42,soot)
        brick(-7,3,34,12,5.7,1,dark)
        if damaged:
            for x,z,w in [(-4.7,28,2.3),(1.7,30,1.65),(-2.3,34,2.6),(-5.8,31,1.63)]:
                slab(*[[forge(x+dx,y,z+dz) for dx,dz in [(0,0),(w,.62),(.63*w,1.65),(-.4,1.27)]]
                       for y in (-.21,2)],stone[2],.16)
            brick(-7,4.7,26,12,1,11,dark)
            for i in range(5):
                brick(-4+i*1.45,1.5,27,1.65,2,1+sin(i)*.66,stone[0])
    else:
        for x in [-11,-5,1]:
            brick(x,4,8,6,9,6)
            brick(x,4,14,6,9,6)
            brick(x,4,20,6,9,5)

    if k in (0,5):
        rng=np.random.default_rng(201)
        # Coal bed, singed inner arch and reflected amber along the rear lip.
        ember=material('hot clinker',(.36,.035,.002),.97)
        bs=ember.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(1,.056,.002,1)
        bs.inputs['Emission Strength'].default_value=.35
        for i in range(60):
            x=rng.uniform(-9,9)
            y=rng.uniform(.4,3)
            rod(forge(x,y,.2),forge(x+.4,y,1.35+rng.random()),1.35,
                ember if abs(x)<7 and i%3==1 else rng.choice([tread,dark,stone[0]]),.62,6)
        for i in range(12):
            a=pi*(i+.5)/12
            rod(forge(12*cos(a),-.44,3+12*sin(a)),forge(11.8*cos(a),-.44,3+11*sin(a)),.68,saw)
        # A rope coil and an open pail beside the front supports.
        path=[point(-12+(2+.023*i)*cos(i*.31),19+.63*(2+.023*i)*sin(i*.31),.51+.31*sin(i*.21)) for i in range(110)]
        tube(path,[.46]*len(path),rope,7)
        def pail(a,z,r):
            return point(27+r*cos(a),19.4+SE*r*sin(a),z)
        rod(pail(0,0,0),pail(0,5,0),2.7,iron,3.29,16)
        rod(pail(0,5,0),pail(0,5.12,0),3.06,tread)
        for z in (1,4.9):
            tube([pail(i*pi/12,z,2.83+z*.1) for i in range(25)],[.24]*25,edge)
        tube([pail(i*pi/12,4.7-3*sin(i*pi/12),3.4) for i in range(13)],[.18]*13,rust)
    for j,(x,y,gx,gy) in enumerate([(-6,-12,-3.5,-50),(55,8,52,-30)]):
        height=29 if not j else 22
        if k==3: height=[18,10][j]
        if k==4 and j: height=18
        def tower(a,z,r=0):
            radius=10-z*.105+r
            return point(x+radius*cos(a),y+SE*radius*sin(a),z)
        # Dented sheet drum with rolled beads and islands of oxidised paint.
        paint=material('slate enamel',(.119,.14,.154),.74,.29,.31,6,.22)
        under=material('exposed steel',(.102,.085,.067),.69,.38,.44,5,.33)
        lug=material('rubber tread',(.048,.042,.037),.97,0,.43,6,.38)
        rod(point(x,y,0),point(x,y,height),7.9,tread,7.7-height*.105,32)
        def drum(a,z,offset=0):
            dent=max(0,cos((a-1.2)*3.2))**4*max(0,1-abs(z-height*.44)/5) if .6<a<1.8 else 0
            return tower(a,z,-.34-1.13*dent+.12*sin(a*7+z*.28)+offset)
        faces={m:([],[]) for m in (paint,under,saw,rust)}
        for i in range(48):
            a=i*pi/24
            for z in range(height):
                if damaged and j and 9<=i<=13 and 6+sin(i)<z<16+cos(i): continue
                wear=sin(5*a+z*.4)+.52*cos(9*a-z*.31)+.23*sin(z*2+i*7)
                m=paint if wear>.33 else under if wear>-.42 else rust if wear>-.84 else saw
                vs,fs=faces[m]
                n=len(vs)
                vs.extend(drum(a+u*pi/24,z+v) for u,v in [(0,0),(1,0),(1,1),(0,1)])
                fs.append((n,n+1,n+2,n+3))
        for m,(vs,fs) in faces.items():
            if fs: solid(vs,fs,m,0,True)
        for z in [5,height-5,height*.58]:
            tube([drum(i*pi/24,z,.26) for i in range(49)],[.41]*49,under)
        for i in (3,8,15,17,21):
            a=i*pi/22
            z=height-5
            tube([drum(a+.015*sin(v),z-v,.16) for v in range(5)],[.6,.42,.39,.19,.06],rust)
        # Moulded sidewalls and staggered chevron lugs.
        belts=[2,height-2] if height>12 else [height-2]
        if height>23: belts.insert(1,height*.43)
        for z in belts:
            rod(point(x,y,z-1.92),point(x,y,z+1.92),10.51-z*.105,tread,10.24-z*.105,32)
            for dz,r in [(-1.86,.23),(1.86,.23),(1.93,-.55)]:
                tube([tower(i*pi/20,z+dz,r) for i in range(41)],[.32]*41,lug)
            for i in range(22):
                a=i*pi/11
                for sign in (-1,1):
                    def block(d):
                        return [tower(a+u+d*.066,z+sign*d,r) for u,r in
                                [(0,1.03),(.186,1.03),(.186,-.14),(0,-.14)]]
                    slab(block(.09),block(1.77),lug,.11)
        rod(point(x,y,height),point(x,y,height+.25),5.2,dark)
        if k==3 or (k==4 and j):
            rod(point(x,y,height),point(x,y,height+.46),4.5,saw)
        if height>=18:
            for dz in [-.58,0,.58]:
                path=[tower(.15+i*.12,16+dz+.46*sin(i*.23),1.18) for i in range(26)]
                tube(path,[.32]*26,rope,7)
        for z,s in [(3,1),(18,1),(15,-1)]:
            if (not j and s<0) or (k==4 and j and z>3) or (k==3 and z>3) or z>height or (s<0 and j): continue
            a=0 if s==1 else pi
            root=tower(a,z,.3)
            if not j and z==18:
                root+=V((-3,0,10))*PX
            reach=4 if z==3 else (9 if j else 8)
            curve=[(0,0),(.4*reach,1),(.78*reach,5),(reach,11),(reach,16)]
            if damaged and j and z>3: curve=curve[:3]+[(reach*.84,6),(reach*.92,7)]
            tube([root+V((s*dx,-2,dz))*PX for dx,dz in curve],
                 [2.88,2.55,1.89,1.14,.87 if damaged and j else .08],bone)
            for u in [0,.7,1.4]:
                p=root+V((u*s,-2,u*.45))*PX
                rod(p,p+V((s,0,.45))*.06,3.43,rope)
        for a in (.47,1.2,2.5):
            rod(tower(a,2,1.18),tower(a+.21,2.37,1.13),.39,rust,.12)
        if k==3 or (k==4 and j): continue
        base=point(x,y,height-1)
        hub=point(gx,y,y-gy)
        tube([base,base.lerp(hub,.6),hub],[3.45,2.63,2.22],bone)
        for i in range(3):
            rod(base.lerp(hub,.1+i*.046),base.lerp(hub,.144+i*.046),3.56,rope)
        def gear(a,r,d):
            return face(gx+r*cos(a),gy+r*sin(a),d-12)
        for r,d,m in [(8.32,96,iron),(8.24,96.37,edge),(7.93,96.61,saw),(2.6,97,rust),(1.47,98,iron)]:
            if damaged and not j and r>3:
                # Torn sectors remove all three layers, including the bevel.
                for i in range(44):
                    a=i*pi/22
                    def radius(q):
                        return min(r,{23:6.7,24:3.9,25:5.6,26:6.3,
                                      35:6.5,36:4.6,37:3.1,38:6.8}.get(q,r))
                    slab(*[[gear(a,0,h),gear(a,radius(i),h),gear(a+pi/22,radius(i+1),h)]
                           for h in (d-.42,d)],m,0)
            else:
                rod(gear(0,0,d-.42),gear(0,0,d),r,m,r,32)
        for i in range(22):
            if damaged and not j and i in (11,12,13,17,18,19): continue
            a=i*pi/11
            slab(*[[gear(a+u,r,d) for u,r in [(-.16,7.8),(.055,9.38),(.132,9.34),(.118,7.8)]]
                   for d in [96,96.55]],saw,.08)
            rod(gear(a-.12,8.1,96.61),gear(a+.052,9.31,96.61),.15,edge,.06)

    if k in (3,4):
        site(k,forge,iron,brass,rope,bone,blue)

def savejpg(name,a):
    import subprocess
    K.png(PATH+name+'.png',a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+name+'.png',
                    '--out',DESIGN+name+'.jpg'],check=True)

def drawing():
    im=bpy.data.images.load(DESIGN+'gameview.png')
    im.scale(896,598)
    return (np.array(im.pixels[:]).reshape(598,896,4)[::-1,:560,:3]*255).astype(np.uint8)[18:578]

def neighbours(a):
    row=np.full((560,1824,3),(210,172,117),np.uint8)
    row[:,:640]=a[:,64:704]
    x=645
    for name in ('clanhall_wagon','mute_mobile_derrick','mute_drillrig','war_mastodon','berserker'):
        d=open(K.R+'bin/HD/'+name+'.hds','rb').read()
        w,h,o=struct.unpack_from('<iiI',d,44+36*(3 if name=='mute_drillrig' else 0))
        p=np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4)
        print(name,w,h)
        y=332-h//2
        if x+w>1824:
            row=np.pad(row,((0,0),(0,w),(0,0)),mode='edge')
        dst=row[y:y+h,x:x+w]
        dst[:]=p[...,2::-1]+dst*(1-p[...,3:]/255)
        x+=w+8
    savejpg('neighbours',row[:,:x])

def compare():
    a=np.full((CH,CW,3),(210,172,117),np.uint8)
    original(a,AX,AY,384,0)
    original(a,AX,AY,256,0)
    p=load(PATH+'preview.png',1.14,1.16,1.35)
    model=p[...,2::-1]+np.array([210,172,117])*(1-p[...,3:4]/255)
    fg=p[:,1520:,:4]
    for left in (0,760):
        base=model[:,left:left+760]
        base[:]=fg[...,2::-1]+base*(1-fg[...,3:]/255)
    neighbours(model[:,:760])
    print('blue',p[(p[...,4]>128)&(p[...,3]>242),2::-1].mean(0))
    savejpg('comparison',np.hstack([drawing(),a.repeat(4,0).repeat(4,1)[:,64:704],model[:,64:704],model[:,824:1464]]))

if STEP=='compare':
    compare()

if STEP in ('block','preview'):
    sc=reset()
    short_shadows()
    place(lambda:build(0),[(0,ground(AX,AY))])
    grey=material('block',(.29,.29,.29),var=0,bump=0)
    for ob in sc.objects:
        if ob.type=='MESH':
            ob.data.materials[0]=grey
    camera(sc,CW,CH,4)
    render(sc,NAME+'_block.png',4,True)
    block=load(PATH+'block.png')
    a=np.full((CH,CW,3),170,np.uint8)
    original(a,AX,AY,384,0)
    a=a.repeat(4,0).repeat(4,1)
    savejpg('outline',np.vstack([a, a*(1-block[...,3:4]/510)+block[...,2::-1]*.5]))
    if STEP=='block': sys.exit()

if STEP in ('render','preview'):
    sc=reset()
    short_shadows()
    stages=[0,2,3,4,5,6,7,8,9] if STEP=='render' else [0,5,6]

    for col,k in enumerate(stages):
        place(lambda:build(k),[(0,ground(col*CW+AX,AY))])
    width=CW*len(stages)
    mesh_object('earth',[(-10,-25,0),(CW*(5 if STEP=="render" else 2)*PX,-25,0),(CW*(5 if STEP=="render" else 2)*PX,10,0),(-10,10,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,width,CH,4)
    render(sc,NAME+'_'+STEP+'.png',4 if STEP=='preview' else 7,True)
    if STEP=='render':
        with open(FX,'w') as out:
            for kind,x,y,stage in effects:
                print(kind,round(x,2),round(y,2),stage,file=out)
    if STEP=='preview':
        compare()
        sys.exit()

PRIOR=OUT+'/queue/blacksmith-v4.hds'

def preserve(cells,x,y):
    # Keep the approved pixels outside this revision. Even an unchanged
    # render cell can otherwise pick up small differences from denoising.
    if not os.path.isfile(PRIOR): return
    data=open(PRIOR,'rb').read()
    for i,c in enumerate(cells[:6]):
        dx,dy,w,h,o=struct.unpack_from('<4iI',data,36+i*36)
        ox,oy,_,_=frame(*FRAMES[i])
        left,top=dx+4*(AX-ox),dy+4*(AY-oy)
        area=np.s_[top:top+h,left:left+w]
        old=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w)
        forge=((x<-16)&(y>-46)) | ((x<-2)&(y>-12))
        skull=(x>4)&(x<33)&(y>-29)&(y<4)
        disc=(x+3.5)**2+(y+50)**2<11**2
        changed=forge if i in (3,4) else forge|skull
        if i==5: changed=changed|disc
        if i in (0,5): changed=changed|(c[...,3]<255)|(y>20)
        keep=~changed[area] if i!=2 else np.ones((h,w),bool)
        c[area][keep,:4]=old[keep]
        c[area][keep,4]=mask[keep]

def pack():
    sheet=load(PATH+'render.png',vivid=1.14,contrast=1.16,blue=1.35)
    cells=list(np.split(sheet,9,axis=1))
    cells.insert(1,cells[0].copy())
    y,x=np.mgrid[:4*CH,:4*CW]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(804)
    grain=rng.normal(size=x.shape)
    # Smooth, irregular clods below individual grains, with no pixel replication.
    grit=rng.normal(size=x.shape)
    for step in (1,2,4,7):
        for axis in (0,1):
            grit=(np.roll(grit,step,axis)+2*grit+np.roll(grit,-step,axis))*.25
    grit/=grit.std()
    radius=np.hypot((x-6)/78,(y-17)/32)
    density=np.clip(.854+.101*grit+.063*grain,.62,.975)
    earth=np.clip((1-radius+.041*grit+.026*grain)*4,0,density)
    earth*=np.clip(np.minimum.reduce([x+74,86-x,50-y])/5,0,1)
    soil=np.clip(np.array([45,91,145])+(grain*9+grit*8+6*np.sin(.34*x+.19*y))[...,None],0,255)
    for cx,cy,r in rng.uniform([4,4,.68],[CW*4-5,CH*4-5,3.68],(3500,3)):
        ix,iy=int(cx),int(cy)
        if earth[iy,ix]<.08:continue
        area=np.s_[iy-4:iy+5,ix-4:ix+5]
        dy,dx=np.mgrid[-4:5,-4:5]
        dx=dx+ix-cx
        dy=(dy+iy-cy)*rng.uniform(1.08,1.81)+dx*rng.uniform(-.44,.44)
        stone=np.clip(r+.43-np.hypot(dx,dy),0,1)
        # Gravel sits above the fine dust and casts a narrow earthward shadow.
        light=rng.uniform(-18,42)-36*(dx+dy)/r
        earth[area]+=stone*(1-earth[area])*np.clip((earth[area]-.35)*3,0,1)*.98
        soil[area]+=stone[...,None]*(light[...,None]+np.array([10,3,-7]))
    soil=np.clip(soil,0,255)
    fade=np.clip(np.minimum.reduce([x+69,80-x,y+71,34-y])/6,0,1)
    for k,c in enumerate(cells):
        if k<6:
            # Exclude indirect blue bounce on unpainted walls and ground.
            painted=(x>=-13)&(x<=51)&(y>=-22)
            if k==3: painted|=(x>60)&(x<66)&(y>-10)&(y<0)
            c[...,4][~painted|(c[...,3]<120)]=0
            # Keep only short contact shadows. Fade the catcher at the toe of the forge.
            contact=np.clip((26-y)/6,0,1)*np.clip((y+16)/9,0,1)
            strength=np.where(c[...,3]<231,.68*contact,1)
            c[:,:,:4]=np.rint(c[:,:,:4]*(fade*strength)[...,None])
        if k in (0,5):
            np.save(PATH+'solid'+str(k)+'.npy',c[...,3])
            a=earth*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
            c[...,3]=np.rint(c[...,3]+255*a)
        if k==1:
            # Construction cursor: no catcher, no soil, half opacity.
            c[c[...,3]<200]=0
            c[...,:3]=np.rint(c[...,:3]*.76+c[...,:3].mean(-1,keepdims=True)*.24)
        if k>=6:
            # Frame 256 includes the arch background, not just the flame.
            window=(x>=-42)&(x< -16)&(y>=1)&(y<17)
            c[~window & (y>-10)]=0
            # Contact shadow of each moving vane, clipped to its disc.
            shadow=np.roll(c[...,3],(5,3),axis=(0,1)).astype(float)/255
            disc=((x+3.5)**2+(y+50)**2<8**2)|((x-52)**2+(y+30)**2<8**2)
            c[...,3]=np.rint(c[...,3]+(255-c[...,3])*.58*shadow*disc)
            bg=cells[0][window]
            fg=c[window]
            a=1-fg[:,3:4]/255
            c[window,:4]=np.rint(fg[:,:4]+a*bg[:,:4]).clip(0,255)
            c[...,4]=0
    cells[1][:,:,:4]=np.rint(cells[1][:,:,:4]*.5)
    preserve(cells,x,y)
    assert sorted(BASE+4+12*i for i in range(6))+[BASE+i for i in (76,80,84,88)] == sorted(
        L.u(BASE+t)+4+4*f for t,f in FRAMES)
    assert {i for i in range(96,544,4) if BASE+i in L.ptr}==set(TABLES)
    p=Pack()
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+len(seq)*4 not in L.ptr
        for f,k in enumerate(seq):
            p.add(NAME,8,t,8 if t not in (416,420,424) else (t-416)//4,
                  f,cells[k],0,0,(CW,CH),(AX,AY))
    # Keep the signed HD offsets and transparent margins of the approved
    # pass. Pack.add normally trims a new rectangle around each render.
    bounds=[(-3,3,638,436),(1,3,532,324),(-3,-2,266,178),(-5,-3,552,243),
            (-4,3,545,335),(-3,3,638,436),(0,-4,440,292),(0,-3,427,303),
            (0,-6,392,334),(0,-7,424,323)]
    blob=bytearray()
    for i,key in enumerate(p.found):
        dx,dy,w,h=bounds[i]
        ox,oy,_,_=frame(*FRAMES[i])
        x,y=dx+4*(AX-ox),dy+4*(AY-oy)
        c=cells[i]
        crop=c[y:y+h,x:x+w]
        outside=c[...,3].copy()
        outside[y:y+h,x:x+w]=0
        print('outside prior rectangle',i,int(outside.max()),int((outside>120).sum()))
        p.found[key]=(dx,dy,w,h,len(blob),p.found[key][-1])
        blob+=crop[...,:4].tobytes()+crop[...,4].tobytes()
    p.blob=blob
    p.save(NAME)

def check():
    import subprocess
    data=open(K.R+'bin/HD/blacksmith.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,10)
    prior=open(PRIOR,'rb').read()
    assert len(data)<=len(prior)*1.3 and data[:20]==prior[:20]
    def unpack(data):
        records={}
        for i in range(count):
            v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
            px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
            mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
            records[v,w,h,m]=x,y,px,mask
        return records
    records,before=unpack(data),unpack(prior)
    assert data[:380]==prior[:380] and list(records)==list(before)
    print("changed", [FRAMES[i] for i,key in enumerate(records)
                      if not np.array_equal(records[key][2],before[key][2])])
    used=set()
    def tile(ids,old=False,red=False,full=False,background=None,previous=False):
        a=np.full((CH,CW,3),(210,172,117),np.uint8)
        if old:
            for i in ids:
                original(a,AX,AY,*FRAMES[i])
        a=a.repeat(4,0).repeat(4,1)
        if background is not None:
            a=background.copy()
        if not old:
            for i in ids:
                ox,oy,src,im=frame(*FRAMES[i])
                w,h,v=K.raw_hash(L,im)
                key=v,w,h,L.u(im+4)&1
                x,y,px,mask=(before if previous else records)[key]
                if key not in used:
                    # Exclude catcher and soft soil. Placement is the same
                    # solid silhouette as idle without either of those layers.
                    alpha=px[...,3]
                    if i in (0,5):
                        top,left=y+4*(AY-oy),x+4*(AX-ox)
                        solid=np.load(PATH+'solid'+str(i)+'.npy')
                        alpha=np.minimum(alpha,solid[top:top+len(px),left:left+px.shape[1]])
                    j,l=np.where(alpha>(100 if i==1 else 243))
                    bb=np.array([l.min()+x,j.min()+y,l.max()+1+x,j.max()+1+y])/4-[ox,oy,ox,oy]
                    rx,ry,ref,_=frame(512,0) if i in (0,5) else (ox,oy,src,im)
                    orig=np.array([-rx,-ry,ref.shape[1]-rx,len(ref)-ry])
                    delta=bb-orig
                    print(FRAMES[i],'bounds',bb,'delta',delta,'CHECK' if max(abs(delta))>2 else '')
                    if i==1: assert px[...,3].max()==128
                    used.add(key)
                x+=(AX-ox)*4
                y+=(AY-oy)*4
                dst=a[y:y+len(px),x:x+px.shape[1]]
                rgb=px[...,2::-1].astype(np.int32)
                alpha=px[...,3:]
                if red:
                    light=(rgb@[2,3,1])[...,None]
                    paint=np.minimum(alpha,PAL[26]*light//(PAL[10]@[2,3,1]))
                    rgb+=np.trunc((paint-rgb)*mask/255).astype(int)
                dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
                if i in (3,4):
                    for line in open(FX):
                        kind,u,v,stage=line.split()
                        if int(stage)!=i-2: continue
                        cx,cy=round(4*(AX+float(u))),round(4*(AY+float(v)))
                        for r,b,color in [(10,3,0),(9,1,(255,158,26) if kind=='fire' else (74,255,238))]:
                            a[cy-b:cy+b+1,cx-r:cx+r+1]=color
                            a[cy-r:cy+r+1,cx-b:cx+b+1]=color
        a=a[32:512,8:744]
        if full: return a
        return a.reshape(240,2,368,2,3).mean((1,3)).astype(np.uint8)
    rows=[np.hstack([tile([i],old) for i in (j,j+1) for old in (True,False)]) for j in range(0,10,2)]
    rows.append(np.hstack([tile([0,i],red=i>=8) for i in range(6,10)]))
    detail=np.vstack([np.hstack([tile([0,i],old,full=True) for old in (True,False)]) for i in range(6,10)])
    K.png(PATH+'detail.png',detail.shape[1],len(detail),detail.tobytes())
    for base in (0,5):
        full=np.vstack([np.hstack([tile([base,i],full=True) for i in (j,j+1)]) for j in (6,8)])
        K.png(PATH+'full'+str(base)+'.png',full.shape[1],len(full),full.tobytes())
    assert used==set(records)
    result=np.vstack(rows)
    savejpg('check',result)
    composed=[np.hstack([tile([base,i],old) for i in (j,j+1) for old in (True,False)])
              for base in [0,5] for j in [6,8]]
    savejpg('states',np.vstack(rows[:5]+composed))
    neighbours(np.pad(tile([0,6],full=True),((32,48),(8,16),(0,0)),mode='edge'))
    landscapes=[]
    for level,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500)]:
        path=K.R+'art/design/maps/'+level+'/map.jpg'
        bmp=PATH+'terrain.bmp'
        subprocess.run(['sips','-c','280','380','--cropOffset',str(y),str(x),'-s','format','bmp',path,'--out',bmp],
                       check=True,stdout=subprocess.DEVNULL)
        b=open(bmp,'rb').read()
        a=np.frombuffer(b,np.uint8,380*280*3,struct.unpack_from('<I',b,10)[0]).reshape(280,380,3)[:,:,::-1]
        if struct.unpack_from('<i',b,22)[0]>0: a=a[::-1]
        bg=a.repeat(2,0).repeat(2,1)
        landscapes.append(np.vstack([tile([0,6],background=bg,previous=previous) for previous in (True,False)]))
    top=np.hstack([drawing(),*[np.pad(tile([base,6],full=True)[:,48:688],((40,40),(0,0),(0,0)),mode="edge") for base in (0,5)]])
    savejpg('wasteland',np.vstack([top,np.pad(np.hstack(landscapes),((0,0),(184,184),(0,0)),constant_values=48)]))

if STEP in ('pack','render'):
    pack()
if STEP in ('pack','render','check'):
    check()
