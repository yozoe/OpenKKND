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
    solid(vs,fs,m,0,smooth)

def rod(a,b,r,m,end=None,n=12):
    tube([a,b],[r,r if end is None else end],m,n,False)

FX=K.R+'bin/HD/blacksmith.fx'
effects=[]

def site(k,forge,iron,brass,rope,bone,blue):
    def mark(kind,p):
        effects.append((kind,p.x/PX,-(SE*p.y+CE*p.z)/PX,k-2))

    bark=material('bark',(.17,.077,.029),.88,0,.62,6,.37)
    split=material('split logs',(.32,.162,.064),.82,0,.52,8,.24)
    hemp=material('bindings',(.48,.295,.107),.78,0,.45)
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

def build(k):
    rng=np.random.default_rng(105)
    dark=material('carbon',(.002,.001,.001))
    iron=material('iron',(.094,.083,.077),.54,.4,.62,9)
    brass=material('bronze',(.265,.122,.056),.41,.54,.36,7)
    rust=material('oxide',(.17,.064,.025),.8,.22,.69)
    rope=material('twine',(.29,.18,.088),.86,0,.48)
    bone=material('ivory',(.376,.318,.252),.7,0,.32,8)
    blue=material('leather',(.012,.144,.64),.56,0,.54,9,.28)
    blue2=material('edge',(.026,.172,.67),.57,0,.42)
    damaged=k==5
    if k>=6:
        # Two pitched bronze paddles, turning about the gear centres.
        for j,(x,y) in enumerate([(-3,-49),(50,-28)]):
            angle=[[-.16,.56,1.57,-.76],[.32,.84,1.57,-.58]][j][k-6]
            def blade(u,v,d):
                u*=[[1,.87,.905,1],[1,.99,.90,.81]][j][k-6]
                return face(x+u*cos(angle)-v*sin(angle),y+u*sin(angle)+v*cos(angle),d)
            for s in [-1,1]:
                outline=[(1,-1.9),(10,-4),(15,-3.8),(18,-2),(18,1),(16,3),(11,4),(1,2)]
                slab(*[[blade(s*u,s*v,d+s*v*.54) for u,v in outline] for d in (20,21)],brass,.32)
                rod(blade(2*s,0,21),blade(16*s,0,21),.54,rust,.21)
            for r,d,m in [(4.5,22,iron),(3.7,23,brass),(1.7,24,rope)]:
                rod(face(x,y,d-1.7),face(x,y,d),r,m,r*.9,16)
        # Nested tongues and sparks in the mouth of the forge.
        for layer,(col,scale) in enumerate([((1,.044,.002),1),((1,.225,.007),.68),((1,.71,.13),.33)]):
            m=material('coal'+str(layer),col)
            bs=m.node_tree.nodes['Principled BSDF']
            bs.inputs['Emission Color'].default_value=(*col,1)
            bs.inputs['Emission Strength'].default_value=1.02
            for i in range(8):
                x=-36+i*1.77
                y=13-.14*(x+30)
                h=(6+3*sin(3*i+2*k)+2*cos(i+k))*scale
                path=[face(x+sin(5*t+k+i)*t*1.52,y-t*h,31+layer*4) for t in (0,.28,.6,1)]
                tube(path,[1.47,1.6,1,.06],m)
                if layer==1 and i%2==k%2:
                    rod(face(x,y-9-i%3,32),face(x+.32,y-10-i%3,32),.35,m,.1)
        return

    # Barrel vault with hide strips pierced by lacing; back edge recedes right.
    def roof(i,t,h=0):
        a=i*pi/36
        return point(13-24.9*cos(a)+11.7*t,14.9-4.9*cos(a)-11.2*t,
                     .7+22.25*sin(a)+h+.46*cos(6*pi*t)*sin(a))
    for i in range(36):
        if i%3==1:
            t=.12+.065*(i%11)
            rod(roof(i,t,.16),roof(i+.52,t+.041,.19),.28,rope,.075)
        for j in range(12):
            if damaged and (i,j) in [(12,0),(13,0),(13,1),(14,1),(14,2),(23,4),(24,4),(24,5),(25,5),(29,1)]:
                continue
            def panel(h):
                return [roof(i+u,(j+v)/12,h) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
            slab(panel(-.67),panel(0),blue,.046)
        if i%2==0:
            rod(roof(i,.03,.22),roof(i+.7,.03,.22),.13,rope)
    for t in [0,.33,.67,1]:
        path=[roof(i,t,.43) for i in range(37)]
        tube(path,[.49]*37,blue2 if t==0 else bone)
        for i in range(4,34,2):
            rod(roof(i,t-.044,.77),roof(i+.32,t+.04,.75),.19,rope)
    if damaged:
        for i in [11,12,14,22,25]:
            tube([roof(i,0),roof(i,0,-3),roof(i+.3,0,-7-i%3)],[1,.73,.05],blue)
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
        # Skull, sockets, split nasal bones and teeth.
        def skull(t,x=0,h=0):
            return point(13+11*t+x,11-12*t,23+5*t+h)
        tube([skull(t) for t in [-.36,.03,.26,.48,.75,.95]],[1.6,2.2,3,4.9,5,3],bone,16)
        for s in [-1,1]:
            rod(skull(.45,3.4*s,1),skull(.45,3.4*s,3.2),1.92,dark,1.42)
            tube([skull(.67,4*s,1),skull(.4,5*s),skull(.14,2*s)],[1.4,1,.6],bone)
            rod(skull(-.18,s,1),skull(.13,s,1.5),.43,dark)
            for i in range(6):
                rod(skull(.04*i,s*2,-1),skull(.04*i,s*2,-2.3),.38,bone)
    stone=[material('basalt'+str(i),(.066*v,.057*v,.054*v),.88,0,.59,7,.36)
           for i,v in enumerate([.73,.92,1,1.19])]
    def forge(x,y,z):
        return point(-31+x,15-.15*x-y,z)
    def brick(x,y,z,w,l,h,m=None):
        slab(*[[forge(x+u*w,y+v*l,z+a*h) for u,v in [(0,0),(1,0),(1,1),(0,1)]]
               for a in [0,1]],m or rng.choice(stone),.36)
    if k!=3:
        brick(-13,.7,0,26,13,16,dark)
    else:
        for i in range(4):
            brick(-12+i*6,.7,0,6,7,4)
    brick(-13,-.4,0,26,1.3,1,dark)
    for j in range(6 if k!=3 else 2):
        width=28.75-j*2.65 if k!=3 else 26-j*3
        for s in [-1,1]:
            left=12 if j<4 else 0
            n=max(1,round((width-left)/6))
            for i in range(n):
                w=(width-left)/n
                brick(s*(left+(i+.5)*w)-w/2,0,j*4,w,13,4)
        if j<4:
            brick(-12,6,j*4,24,7,4)
    if k!=3:
        for i in range(13):
            def arch(y):
                return [forge(r*cos(a*pi/13),y,3+1.03*r*sin(a*pi/13))
                        for a,r in [(i,12),(i,17),(i+1,17),(i+1,12)]]
            slab(arch(-.84),arch(4),rng.choice(stone),.26)
        for j in range(6):
            z=24+j*3.67
            brick(-9,9,z,18,3,3.67)
            for x in [-9,5]:
                brick(x,3,z,4,6,3.67)
            cuts=[-9,-3,3,9] if j%2 else [-9,-5,1,6,9]
            for a,b in zip(cuts,cuts[1:]):
                brick(a,0,z,b-a,3,3.67,dark if damaged and j in [1,2] and a in [-3,-5] else None)
        brick(-5,3,26,10,6,4,dark)
        if damaged:
            for i in range(19):
                a=i*2.4
                r=1+3*i/19
                rod(forge(r*cos(a),0,31+r*sin(a)),forge(r*cos(a),-1.4,31+r*sin(a)),1.54,dark,.8)
            for i in range(7):
                a=i*2*pi/7
                tube([forge(cos(a+t*.44)*r,-.18,31+r*sin(a)) for t,r in enumerate([2,4,6,9])],
                     [.8,.55,.4,.06],dark)
    else:
        for x in [-11,-5,1]:
            brick(x,4,8,6,9,6)
            brick(x,4,14,6,9,6)
            brick(x,4,20,6,9,5)

    for j,(x,y,gx,gy) in enumerate([(-6,-12,-3,-49),(55,8,50,-28)]):
        height=32 if not j else 30
        if k==3: height=[18,7][j]
        if k==4 and j: height=17
        wood=material('staves',(.145,.071,.035),.78,0,.69,7,.31)
        def tower(a,z,r=0):
            radius=10-z*.127+r
            return point(x+radius*cos(a),y+SE*radius*sin(a),z)
        for i in range(16):
            def plank(z):
                return [tower((i+u)*pi/8,z,r) for u,r in [(0,0),(1,0),(1,-4),(0,-4)]]
            slab(plank(0),plank(height),wood,.21)
        rod(point(x,y,height-1),point(x,y,height+.1),7,wood)
        for z in [2,height*.53,height-1.5]:
            rod(point(x,y,z-1.45),point(x,y,z+1.45),11.2-z*.127,iron,10.9-z*.127,24)
            for i in range(9):
                a=i*pi/8
                rod(tower(a,z,.95),tower(a,z,1.55),.64,brass,.47,8)
        for z,s in [(3,1),(18,1),(15,-1)]:
            if (k==3 and z>3) or z>height or (s<0 and j): continue
            a=0 if s==1 else pi
            root=tower(a,z,.3)
            reach=5 if z==3 else (10 if j else 8)
            curve=[(0,0),(.4*reach,1),(.78*reach,5),(reach,11),(reach,16)]
            tube([root+V((s*dx,-2,dz))*PX for dx,dz in curve],
                 [3.25,2.82,2.15,1.14,.08],bone)
            for u in [0,.7,1.4]:
                p=root+V((u*s,-2,u*.45))*PX
                rod(p,p+V((s,0,.45))*.06,3.43,rope)
        for a in (.47,1.2,2.5):
            rod(tower(a,2,1.18),tower(a+.21,2.37,1.13),.39,rust,.12)
        if k==3 or (k==4 and j): continue
        tube([point(x,y+4,height-5),point(x-1,y+5,height+1),point(x-1,y+4,height+8)],
             [3.6,2.7,.15],bone)
        rod(point(x,y,height),point(gx,y,y-gy),3.6,bone,2)
        def gear(a,r,d):
            return face(gx+r*cos(a),gy+r*sin(a)*1.13,d-(56 if not j else 42))
        for r,d,m in [(8,96,iron),(7.7,97,brass),(6.6,98,rust),(3,99,brass),(1.55,100,iron)]:
            rod(gear(0,0,d-2),gear(0,0,d),r,m,r,32)
        for i in range(16):
            a=i*pi/8
            slab(*[[gear(a+u,r,d) for u,r in [(-.1,7),(-.08,9),(.08,9),(.1,7)]]
                   for d in [94,96.8]],brass,.14)
            if i%2==0:
                rod(gear(a,5.45,98),gear(a,5.45,98.6),.54,brass)
        if damaged and not j:
            for a in [-1.1,3.5]:
                tube([gear(a+t*.12,r,100) for t,r in enumerate([2,4,6,9])],[.4,.72,1,1.2],dark)

    if k in (3,4):
        site(k,forge,iron,brass,rope,bone,blue)

if STEP in ('render','preview','construction'):
    sc=reset()
    short_shadows()
    stages=[0,2,3,4,5,6,7,8,9] if STEP=='render' else [0,2,3,4,5,6]
    if STEP=='construction': stages=[3,4]
    for col,k in enumerate(stages):
        place(lambda:build(k),[(0,ground(col*CW+AX,AY))])
    width=CW*len(stages)
    mesh_object('earth',[(-10,-25,0),(CW*5*PX,-25,0),(CW*5*PX,10,0),(-10,10,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,width,CH,2 if STEP=='preview' else 4)
    render(sc,NAME+'_'+STEP+'.png',3 if STEP=='preview' else 10,True)
    if STEP!='preview':
        with open(FX,'w') as out:
            for kind,x,y,stage in effects:
                print(kind,round(x,2),round(y,2),stage,file=out)
    if STEP!='construction': sys.exit()

def pack():
    sheet=load(PATH+'render.png',vivid=1.14,contrast=1.16,blue=1.35)
    cells=list(np.split(sheet,9,axis=1))
    cells.insert(1,cells[0].copy())
    if (os.path.exists(PATH+'construction.png') and
            os.path.getmtime(PATH+'construction.png') >= os.path.getmtime(PATH+'render.png')):
        work=load(PATH+'construction.png',vivid=1.14,contrast=1.16,blue=1.35)
        cells[3:5]=np.split(work,2,axis=1)
    y,x=np.mgrid[:4*CH,:4*CW]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(804)
    grain=rng.normal(size=x.shape)
    clumps=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    r=np.hypot((x-6)/78,(y-17)/32)
    earth=np.clip((1-r+.031*grain+.047*clumps+.033*np.sin(x*.37+y*.28))*4,0,.81)
    earth*=np.clip(np.minimum.reduce([x+74,86-x,50-y])/5,0,1)
    soil=np.clip(np.array([45,91,145])+(grain*10+clumps*8+8*np.cos(x*.56-y*.32))[...,None],0,255)
    fade=np.clip(np.minimum.reduce([x+69,80-x,y+68,34-y])/6,0,1)
    for k,c in enumerate(cells):
        if k<6:
            # Keep only short contact shadows. Fade the catcher at the toe of the forge.
            contact=np.clip((26-y)/6,0,1)*np.clip((y+16)/9,0,1)
            strength=np.where(c[...,3]<231,.68*contact,1)
            c[:,:,:4]=np.rint(c[:,:,:4]*(fade*strength)[...,None])
        if k in (0,5):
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
            bg=cells[0][window]
            fg=c[window]
            a=1-fg[:,3:4]/255
            c[window,:4]=np.rint(fg[:,:4]+a*bg[:,:4]).clip(0,255)
            c[window,4]=bg[:,4]
    cells[1][:,:,:4]=np.rint(cells[1][:,:,:4]*.5)
    assert sorted(BASE+4+12*i for i in range(6))+[BASE+i for i in (76,80,84,88)] == sorted(
        L.u(BASE+t)+4+4*f for t,f in FRAMES)
    assert {i for i in range(96,544,4) if BASE+i in L.ptr}==set(TABLES)
    p=Pack()
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+len(seq)*4 not in L.ptr
        for f,k in enumerate(seq):
            p.add(NAME,8,t,8 if t not in (416,420,424) else (t-416)//4,
                  f,cells[k],0,0,(CW,CH),(AX,AY))
    p.save(NAME)

def check():
    import subprocess
    data=open(K.R+'bin/HD/blacksmith.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,10)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    used=set()
    def tile(ids,old=False,red=False,full=False):
        a=np.full((CH,CW,3),(210,172,117),np.uint8)
        if old:
            for i in ids:
                original(a,AX,AY,*FRAMES[i])
        a=a.repeat(4,0).repeat(4,1)
        if not old:
            for i in ids:
                ox,oy,src,im=frame(*FRAMES[i])
                w,h,v=K.raw_hash(L,im)
                key=v,w,h,L.u(im+4)&1
                x,y,px,mask=records[key]
                if key not in used:
                    # Exclude catcher and soft soil. Placement is the same
                    # solid silhouette as idle without either of those layers.
                    j,l=np.where(px[...,3]>(100 if i==1 else 243))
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
    detail=np.vstack([np.hstack([tile([0,i],old,full=True) for old in (True,False)]) for i in (6,8)])
    K.png(PATH+'detail.png',detail.shape[1],len(detail),detail.tobytes())
    assert used==set(records)
    result=np.vstack(rows)
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png',
                    '--out',DESIGN+'check.jpg'],check=True)

if STEP in ('pack','construction'):
    pack()
    check()
