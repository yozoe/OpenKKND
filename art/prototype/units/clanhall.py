"""Evolved Clanhall. Reference with Python, preview and render with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'clanhall'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[13]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u((BASE if t==0 else L.u(BASE+t))+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# Direct sequence 0, then resolved lookup slots (including the three construction selectors).
TABLES={0:list(range(9)),808:[9]*5+[10]*10+[11,12,11,11,11,12,12]+[10]*9+[9]*4+[10]*20+[11,11,12,12,12,11,11]+[10]*10,
        872:[15]*60,936:[13],968:[6],972:[7],976:[8],1064:[14]}
ids={}
for t,seq in TABLES.items():
    p=BASE if not t else L.u(BASE+t)
    for f,k in enumerate(seq):
        assert L.u(p+4+4*f)==BASE+1096+28*k,(t,f)
        ids.setdefault(k,(t,f))
    assert p+4+4*len(seq) not in L.ptr

assert {frame(*ids[i])[3] for i in range(16)}=={
    p for p,h in L.h.items() if BASE<=p<L.tab('MOBD')[14] and h==b'TRPS'}

def label(a,x,y,s):
    digits=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','00124']
    for c in s:
        for j,v in enumerate(digits[int(c) if c!='/' else 10]):
            for i in range(3):
                if int(v)&(4>>i):a[y+j,x+i]=25
        x+=4

if STEP=='reference':
    pic=np.full((4*156,4*166,3),176,np.uint8)
    for i,k in enumerate([15,13,14,8,0,1,2,3,4,5,6,7,9,10,11,12]):
        t,f=ids[k]
        ox,oy,a,_=frame(t,f)
        x=i%4*166;y=i//4*156
        label(pic,x+3,y+1,str(t)+'/'+str(f))
        x+=(166-a.shape[1])//2;y+=8+(145-len(a))//2
        pic[y:y+len(a),x:x+a.shape[1]][a>0]=PAL[a[a>0]]
    K.png(DESIGN+'original.png',3984,3744,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

if STEP!='check':
    from common import *
    from hdpack import Pack,load
else:
    OUT=K.R+'art/prototype/out'
from math import cos,sin,pi
CW,CH,AX,AY=208,180,104,56
PATH=OUT+'/clanhall_'
if STEP!='check':V=Vector

FX=K.R+'bin/HD/clanhall.fx'
effects=[]

def build(k,col,row):
    rng=np.random.default_rng(13)
    pieces={}
    blue=material('dyed hide',(.017,.15,.54),.74,0,.45,8,.24)
    azure=material('sun faded',(.032,.22,.62),.77,0,.4,7,.26)
    navy=material('indigo',(.015,.052,.15),.85,0,.5)
    bone=material('ivory',(.277,.252,.22),.68,0,.28,9,.16)
    edge=material('polished tips',(.335,.3,.25))
    stone=material('flint',(.225,.19,.164),.9,0,.55,6,.32)
    wood=material('plank',(.104,.046,.021),.81,0,.68,6,.31)
    bark=material('bark',(.067,.031,.015),.78,0,.63,10)
    cord=material('rawhide',(.306,.158,.057),.85,0,.54)
    black=material('burnt',(.009,.006,.005))
    iron=material('strap',(.062,.056,.05),.55,.5)
    feather=material('raven',(.011,.012,.016),.54)
    quill=material('flight feathers',(.033,.032,.036),.55)
    base=ground(col*CW+AX,row*CH+AY)
    def screen(x,y,z):return ground(x,y,z*PX)/PX
    def mesh(verts,faces,m):
        v,f=pieces.setdefault(m,([],[]))
        start=len(v)
        v.extend(base+PX*p for p in verts)
        f.extend(tuple(i+start for i in face) for face in faces)
    def loft(loops,m,cap=True):
        n=len(loops[0]);end=n*(len(loops)-1)
        faces=[tuple(reversed(range(n))),tuple(range(end,end+n))] if cap else []
        for j in range(0,end,n):
            for i in range(n):
                a,b=j+i,j+(i+1)%n
                faces.append((a,b,b+n,a+n))
        mesh(sum(loops,[]),faces,m)
    def limb(points,r,m,n=10):
        loops=[]
        for i,p in enumerate(points):
            d=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
            u=d.orthogonal().normalized() if not i else (u-u.dot(d)*d).normalized()
            v=d.cross(u)
            radius=r[i] if isinstance(r,(list,tuple)) else r
            loops.append([p+float(radius)*(cos(a)*u+sin(a)*v) for a in np.arange(n)*2*pi/n])
        loft(loops,m)
    def rod(p,q,r,m,n=10):limb([p,q],r,m,n)
    def ball(p,w,d,h,m,n=10):
        loft([[p+V((w*cos(t)*cos(a),d*cos(t)*sin(a),h*sin(t))) for a in np.arange(n)*2*pi/n]
              for t in np.linspace(-1.51,1.51,8)],m)
    def rock(p,r,h):
        loft([[p+V((r*w*cos(a)+.32*z,r*w*sin(a),h*z))*rng.uniform(.9,1.08)
               for a in np.arange(7)*2*pi/7] for z,w in [(0,.86),(.16,1),(.8,.78),(1,.42)]],stone)
    def emit():
        for m,(v,f) in pieces.items():
            mesh_object(m.name,v,f,m,m not in (stone,wood,bark,iron))
    if 9<=k<=12:
        # The right half of the perch is already present on the parent.
        def B(x,y):return screen(x,y,60-y*.54)
        a=k-9
        cx=-40
        hx=[-40,-43,-43,-41][a];hy=[9,10,10,8][a]
        for x in (-41,-39):
            rod(B(x,14),B(x,18),.43,black)
            rod(B(x,17.8),B(x-1,18.1),.44,iron)
        ball(B(cx,13.3),3,2.7,4.2,feather)
        rod(B(cx,13),B(hx,hy),[2.5,1.65],feather)
        ball(B(hx,hy),2.1,2,2.1,feather)
        rod(B(hx-1,hy),B(hx-4.6,hy+1.4),[1,.07],iron)
        ball(B(hx-.7,hy-.36)+V((0,-1.6,1)),.35,.32,.32,cord)
        for j in range(4):
            rod(B(-39,14+j*.35),B([-31,-33,-30,-30][a]-j*.8,19+j*.9),[1.25,.24],feather)
        for s in (-1,1):
            tip=[(-37,16),(-37,15),((-50,11) if s<0 else (-31,8)),((-49,4) if s<0 else (-26,2))][a]
            start=B(cx+s*1.6,12)
            for j in range(7):
                end=B(tip[0]-s*j*.93,tip[1]+j*1.28)
                limb([start,start.lerp(end,.5)+V((0,0,1.5)),end],[1.6,1,.12],quill if j%2 else feather,7)
        emit()
        return

    broken=k==15
    # Vestibule axis in screen space (0.59,-0.62), front gate fixed at (-24,64).
    lift=[14,6,2,2,2,2,0,0,0][min(k,8)]
    def P(x,l,z):
        return screen(-24+.8074*x+.59*l,64+.452*x-.6185*l,0)+V((0,0,z+lift))
    def arch(l,t,r,h):
        return P(r*sin(t),l,h*cos(t)+.22*h*(1-cos(t)))
    def shell(profile,m):
        loops=[]
        for l,r,h in profile:
            loops.append([P(-r,l,0)]+[arch(l,t,r,h) for t in np.linspace(-pi/2,pi/2,31)]+[P(r,l,0)])
        loft(loops,m,False)
        mesh(loops[-1],[tuple(range(len(loops[-1])))],navy)
    def rib(l,r,h,size,small=False,spread=0):
        for s in (-1,1):
            missing=broken and s==1 and l in (48,72)
            def point(t):
                return arch(l-spread*sin(t),s*t,r,h)
            angles=np.linspace(.02 if k>=13 or small else .14,1.57,17)
            if missing:angles=angles[:10]
            path=[point(t) for t in angles]
            foot=P(r*s,l-spread,0)
            if not missing:path.append(foot+V((0,0,1)))
            limb(path,list(np.linspace(size*1.17,size*.77,len(path))),bone,12)
            if missing:continue
            rock(foot,1.4*size,1.75*size)
            for j in range(2):
                a=foot+V((0,0,size*(1.5+j*.49)))
                rod(a,a+V((0,0,.46*size)),1.08*size,cord)
            if not small:
                for t in (.26,.302):
                    rod(point(t),point(t+.035),size*1.27,cord)
    # Entrance stays assembled on the wagon.
    shell([(l,10.4+.045*l,17+.18*l+.24*cos(1.5*l)) for l in range(0,35 if k==6 else 31,2)],azure)
    for l in range(0,33 if k==6 else 31,4):rib(l,11+.045*l,17.6+.18*l,.91,True)
    for s in (-1,1):
        def G(z):return P(s*(9.3+.7*cos(z*.21)),0,z)
        limb([G(z) for z in (0,3,6,17,21,24,26)],[2.3,2.55,1.7,1.42,1.75,2.46,.8],bone)
        for z in (3,4,16,17):
            rod(G(z),G(z+.86),2.23,cord)
        ball(G(24),2.35,2.1,2.65,edge)
    rod(P(0,0,18),P(0,30,23.6),.72,bone)
    for l in range(1,30,2):
        rod(P(-1,l,18.2+.18*l),P(1,l+.45,18.2+.18*l),.34,cord)
    for i in range(6):
        x=-9+3*i
        rod(P(x,0,.2),P(x,20,.2),1.43,bark)
    mesh([P(-10,7,0),P(10,7,0),P(10,7,16),P(-10,7,16)],[(0,1,2,3)],black)
    if k<6:
        # Hinged timber sides. The planks telescope beneath the doorway.
        left=[-72,-88,-90,-74,-57,-41][k]
        right=[40,56,60,43,26,10][k]
        
        # Continuous axle bed underneath both hinges, with a dropping front flap.
        def bed(u,v,h):
            return screen(-17+24*u-19*v,43+10*u+22*v-.64*lift,lift+2)+V((0,0,h))
        for j in range(9):
            corners=[bed(u,v,0) for u,v in [(j/9,0),((j+1)/9,0),((j+1)/9,1.02),(j/9,1.02)]]
            loft([[p-V((0,0,4+lift*.55)) for p in corners],corners],wood if j%3 else bark)
        if k<5:
            for j in range(8):
                def flap(u,v):
                    return screen(-36+24*u-[2,6,18,12,6][k]*v,64+10*u-.64*lift+[14,14,18,12,7][k]*v,2+lift*(1-v))
                corners=[flap(u,v) for u,v in [(j/8,0),((j+1)/8,0),((j+1)/8,1),(j/8,1)]]
                loft([corners,[p+V((0,0,2.4)) for p in corners]],wood if j%2 else bark)
        for s in (-1,1):
            z=[57,31,4,4,4,4][k]
            def W(u,v,h=0):
                p=bed(int(s>0),v,0)
                x=(left+19 if s<0 else right)-19*v
                y=([-1,11,29,35,40,43][k] if s<0 else [24,42,73,67,61,56][k])+24*v
                return p.lerp(screen(x,y,z),u)+V((0,0,h))
            for j in range(8):
                v=j/8
                end=1 if j in (0,6,7) else rng.uniform(.87,.98)
                corners=[W(u,t) for u,t in [(0,v),(end,v),(end,v+.12),(0,v+.12)]]
                loft([corners,[p+V((0,0,3)) for p in corners]],wood if j%3 else bark)
                for f in (.03,.075):
                    rod(W(.06,v+f,3),W(end-.04,v+f,3),.15,bark,5)
                for u in (.13,end-.13):
                    ball(W(u,v+.06,3),.62,.6,.56,iron,6)
            for u in (.19,.8):
                rod(W(u,0),W(u,1),1.5,navy)
            if k<3:
                for v in (0,1):
                    c=screen((-43 if s<0 else 17)-13*v,(54 if s<0 else 63)+20*v,10)
                    if k==1:c=screen((-55 if s<0 else 29)-15*v,(56 if s<0 else 68)+17*v,8)
                    if k==2:c=W(.6,.18+.62*v)-V((0,0,4))
                    for r,w,m in [(9,5,bark),(7,5.4,navy),(4,5.7,iron),(2,6,cord)]:
                        rod(c-V((.83*w,-.56*w,0)),c+V((.83*w,-.56*w,0)),r if k<2 else r*.49,m,16)
                    rod(c,bed(int(s>0),v,-7),4,navy)
        emit()
        return
    if k>=8:
        length=96 if k>=13 else 60
        def shape(l):
            t=min(1,(l-23)/28)
            return 11.5+13*t-max(0,l-85)*.46,21+14*t+.13*(l-23)-max(0,l-88)*.85
        profile=[]
        for l in range(23,length+1):
            r,h=shape(l)
            profile.append((l,r+.48*cos(l*.59),h+.57*cos(l*.59)))
        shell(profile,blue)
        for s in (-1,1):
            for angle in (.78,1.36):
                def seam(l,t=angle):
                    r,h=shape(l)
                    return arch(l,s*t,r+.68+.48*cos(l*.59),h+.68+.57*cos(l*.59))
                limb([seam(l) for l in range(24,length)],.34,bark,7)
                for l in range(25,length-1,2):
                    rod(seam(l,angle-.047),seam(l+.55,angle+.047),.29,cord,6)
        if broken:
            for l,t,size in [(33,.29,3),(42,.8,4),(68,.74,5),(83,1.21,3),(57,.2,3)]:
                for i in range(24):
                    q=l+rng.normal()*size*.52
                    r,h=shape(q)
                    p=arch(q,t+rng.normal()*size*.017,r+.42,h+.48)
                    ball(p,1.2,1.2,1.05,black if i%4 else bark,6)
            rod(P(34,64,1),P(39,72,1.4),[1.4,.6],bone)
    if k>=7:
        for j,l in enumerate((36,48,60,72,84,95)):
            if k==7 and j>4:break
            if k==7:
                rib(l,22,26,1.75,spread=12)
                continue
            h=[33,40,43,44,46,44][j]
            r=[23,27,28,28,27,28][j]
            rib(l,r,h-(4 if k==8 and j==5 else 0),2.08,spread=[14,10,6,4,3,-3][j])
            if k==8:continue
            p=P(0,l,h+2)
            q=P(0,l+6,h+3)
            rod(P(0,l-6,h),q,[4.1,4.8],bone)
            ball(p,6.2,5.8,4.5,bone)
            for s in (-1,1):
                ball(P(s*4,l,h+1),2.3,2.65,2.7,edge)
            limb([p,P(0,l+1,h+6),P(0,l+3,h+10),P(0,l+5,h+13)],[3.5,2.8,1.6,.26],bone)
        if k>=13:
            rod(P(0,24,22),P(0,36,35),1.3,bone)
    for x,y in [(-47,61),(-7,74),(-59,66),(-8,82),(-61,76),(-22,87),(-37,87),(-51,83)][:({6:2,7:4,8:7}.get(k,8))]:
        rock(screen(x,y,0),2.5,10)
    def T(x,z):return screen(-55+x,54,0)+V((0,-.23*x,z))
    height={6:19,7:28,8:38}.get(k,69)
    limb([T(0,0),T(0,4),T(0,18),T(0,height)],[6,6,5.25,4.35],navy,12)
    for i in range(12):
        d=V((cos(i*pi/6),sin(i*pi/6),0))
        rod(T(0,1)+d*4.63,T(0,height)+d*2.93,[1.49,1.13],blue if i%3 else wood,7)
    for z in (3,4.4,16,17.5,35,36.4):
        if z<height:rod(T(0,z),T(0,z+1.18),6.11 if z<10 else 5.6,cord)
    if k>=13:
        rod(T(-9,60),T(16,60),1.16,navy)
        for s in (-1,1):
            limb([T(3*s,63),T(9*s,64),T(13*s,68),T((11 if broken and s<0 else 16)*s,73)],[1.9,1.52,1,.1],bone)
        def face(x,z):return T(x,z)+V((0,-5.4,0))
        ball(face(0,65),4.6,2.8,5,bone)
        rod(face(0,64),face(0,57),[3.3,1.6],bone)
        for s in (-1,1):
            ball(face(s*2.2,65)+V((0,-2,1)),1.23,1.3,1.45,black)
        for j in range(11):
            x=j-5
            rod(face(x,54),face(x,31+3*cos(4*j)),.82,blue)
        def rune(x,z):return face(x,z)+V((0,-1.32,0))
        for a,b in [((0,37),(0,51)),((-4,46),(4,46)),((-4,46),(0,40)),((4,46),(0,40))]:
            rod(rune(*a),rune(*b),.58,edge)
    emit()
    if k not in (7,8):return
    # The wagon has already unfolded. Lookup 968 selects frames 6,7,8.
    pieces.clear()
    up=V((0,0,1))
    def mark(kind,p):
        effects.append(f'{kind} {p.x:.2f} {-SE*p.y-CE*p.z:.2f} {k-6}')
    def tie(p,r=1.5):
        for z in (-.86,0,.86):
            rod(p+up*(z-.37),p+up*(z+.37),r,cord,12)
    timber=material('split logs',(.22,.106,.043),.84,0,.62,9,.32)
    # Two trestles, a lashed bone brace, split planks and a climbing ladder.
    l0,l1=(31,53) if k==7 else (49,64)
    inside=24 if k==7 else 29
    deck=19 if k==7 else 15
    def S(u,v,z):
        return P(inside+8*u,l0+(l1-l0)*v,z)
    for v in (0,1):
        for u in (0,1):
            a=S(u,v,0)
            limb([a,S(u-.12,v+.03,10),S(u,v,deck+6+u)],[1.5,1.06,1.14],timber)
            for z in (4,deck-1,deck+4):tie(S(u,v,z))
        rod(S(-.2,v,deck-1),S(1.25,v,deck-1),1.12,wood)
    for u in (0,1):
        for z in (4,deck+4):
            rod(S(u,-.08,z),S(u,1.08,z),.78,timber)
    for j in range(4):
        loop=[S(u,v,deck) for u,v in [(j/4,-.13),(j/4+.23,-.13),(j/4+.23,1.12),(j/4,1.12)]]
        loft([loop,[p+up*1.35 for p in loop]],timber if j%2 else wood)
    for a,b in [(S(1,0,4),S(1,1,deck-1)),(S(0,1,4),S(0,0,deck-1))]:
        limb([a,a.lerp(b,.48)+V((.8,0,0)),b],[1.45,.79,1.4],bone)
    def ladder(u,t):return S(u,-.35*(1-t),t*(deck+2))
    for u in (.14,.92):rod(ladder(u,0),ladder(u,1),.82,timber)
    for t in np.arange(3,deck,3.6)/(deck+2):
        rod(ladder(.04,t),ladder(1,t),.63,bone)
    if k==7:
        # Braced derrick, sheave, rope sling and a suspended foundation stone.
        a=S(1,1,0)
        b=a+up*49
        tip=b+V((-21,5,2))
        rod(a,b+up*3,[1.95,1.52],timber)
        rod(b+V((3,0,0)),tip,1.56,timber)
        rod(b-up*14,b.lerp(tip,.56),1.1,bone)
        for z in (22,35,49):tie(a+up*z,2.12)
        hub=b.lerp(tip,.87)-up*3
        for dx in (-1,1):rod(hub+V((dx,0,3)),hub,.56,cord)
        for r,d,m in [(2.42,1,iron),(1.85,1.2,wood),(.69,1.5,cord)]:
            rod(hub-V((0,d,0)),hub+V((0,d,0)),r,m,14)
        knot=hub-up*14
        rod(hub,knot,.52,cord)
        tie(knot,1)
        c=knot-up*11
        rock(c,4.6,5)
        for dx in (-1,1):
            limb([knot,c+V((dx*3,-2,4)),c+V((dx*3,-3,0)),c-up*.35],.47,cord)
        mark('weld',c+V((0,-2,4)))
    # Unlit iron brazier. The engine supplies the moving fire.
    pole=T(8,0)
    rod(pole,pole+up*26,[1.48,1.06],wood)
    for z in (3,19,24):tie(pole+up*z)
    for j in range(3):
        rod(pole+up*18+V((j-1,0,0)),pole+V((j-3,-1,11+j)),[1,.1],azure)
    for z,r in [(25,1.86),(28.8,3.1)]:
        limb([pole+V((r*cos(t),r*sin(t),z)) for t in np.linspace(0,2*pi,17)],.54,iron)
    for t in np.arange(8)*pi/4:
        d=V((cos(t),sin(t),0))
        rod(pole+up*25+d*1.55,pole+up*30+d*3.45,.51,iron)
    ball(pole+up*27,2.45,2.45,1.55,black)
    mark('fire',pole+up*30)
    # Existing dressed stones at the gate and at the exposed rib foot.
    mark('weld',screen(-7,74,0)+up*9)
    mark('weld',P(22,72,2.8) if k==7 else P(28,98,3.3))
    emit()

def write_fx():
    with open(FX,'w') as f:
        f.write('\n'.join(effects)+'\n')

if STEP in ('preview','render','construction'):
    preview=STEP=='preview'
    stages=list(range(14))+[15]
    for row in ([None] if preview else [1] if STEP=="construction" else range(3)):
        sc=reset()
        batch=stages if preview else stages[row*5:row*5+5]
        if STEP=="construction":batch=[7,8]
        for i,k in enumerate(batch):build(k,i%5,i//5)
        w,h=(2 if STEP=="construction" else 5)*CW,(3 if preview else 1)*CH
        for i,k in enumerate(batch):
            if 9<=k<=12:continue
            ox,oy,a,_=frame(*ids[k])
            x,y=i%5*CW+AX-ox,i//5*CH+AY-oy
            plane=[ground(x+u,y+v) for u,v in [(-6,len(a)+15),(a.shape[1]+19,len(a)+15),
                   (a.shape[1]+19,-5),(-6,-5)]]
            mesh_object('ground',plane,[(0,1,2,3)]).is_shadow_catcher=True
        camera(sc,w,h,2 if preview else 4)
        suffix='preview' if preview else 'render'+str(row)
        if STEP=='construction':suffix=STEP
        render(sc,NAME+'_'+suffix+'.png',3 if preview else [5,5,7][row],transparent=True)
    if not preview:write_fx()

def bounds(mask,s,x,y):
    j,i=np.where(mask)
    return np.array([i.min()/s-x,j.min()/s-y,(i.max()+1)/s-x,(j.max()+1)/s-y])

def compare(k,px,s,ox=AX,oy=AY):
    x,y,a,_=frame(*ids[k])
    mask=a>0
    if k in (13,15):
        # Ignore earth, grass and shadow palette entries.
        mask &= (a<180)&(a!=150)&(a!=153)
    ref=bounds(mask,1,x,y)
    b=bounds(px[...,3]>(110 if k==14 else 249),s,ox,oy)
    if STEP=='measure' or max(abs(b-ref))>2:print('extent',k,ref,b,'delta',b-ref)

def cell(im,i,s=4):
    x=i%5*CW*s;y=i//5*CH*s
    return im[y:y+CH*s,x:x+CW*s]

if STEP=='measure':
    im=load(PATH+'preview.png')
    solid=im[im[...,3]>242,:3]/255
    lum=solid @ [.114,.587,.299]
    print('preview luma/white',lum.mean(),(lum>.75).mean())
    for i,k in enumerate(list(range(14))+[15]):
        compare(k,cell(im,i,2),2)

def pack():
    partial=STEP in ('construction','repack')
    if partial:
        im=load(PATH+'construction.png',vivid=1.17,contrast=1.04,blue=1.36)
        cells={7:cell(im,0),8:cell(im,1)}
        previous=read_pack()
    else:
        im=np.vstack([load(PATH+'render'+str(row)+'.png',vivid=1.17,contrast=1.04,blue=1.36) for row in range(3)])
        cells={k:cell(im,i) for i,k in enumerate(list(range(14))+[15])}
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX;y-=AY
    rng=np.random.default_rng(13)
    grain=rng.normal(size=x.shape)
    clods=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    # An irregular ellipse aligned to the long axis of the hall.
    u=(x+2)*.73-(y-40)*.68
    v=(x+2)*.68+(y-40)*.73
    radius=np.hypot(u/94,v/50)
    earth=np.clip((1-radius+.031*grain+.052*clods+.032*np.sin(u*.29))*5,0,.88)
    soil=np.clip(np.array([49,96,149])+(grain*9+clods*10+6*np.cos(.31*u+.23*v))[...,None],0,255)
    fade=np.clip(np.minimum.reduce([x+99,99-x,y+51,118-y])/6,0,1)
    for k,c in cells.items():
        if k==1:
            c[:]=np.roll(c,-4,axis=0)
        # Keep contact shadows and taper the catcher out within six original pixels.
        solid=c[...,3]>=220
        contact=solid.astype(np.float32)
        for _ in range(24):
            contact=np.maximum.reduce((contact,np.roll(contact,1,0)-.06,np.roll(contact,-1,0)-.08,
                                       np.roll(contact,1,1)-.042,np.roll(contact,-1,1)-.08))
        shadow=(c[...,3]<220)&(c[..., :3].max(-1)<25)
        c[shadow,:4]=np.rint(c[shadow,:4]*(contact[shadow,None]*.69))
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        if 9<=k<=12:
            c[c[...,3]<120]=0
            perch=(x>=-52)&(x<-42)&(y>=7)&(y<25)&(cells[13][...,3]==255)&(c[...,3]==0)
            c[perch]=cells[13][perch]
    if partial:
        # Preserve the exact crop, origin, order and byte offsets of the installed pack.
        out=Pack()
        for k,(t,f) in ids.items():
            ox,oy,_,im=frame(t,f)
            w,h,v=K.raw_hash(L,im)
            key=v,w,h,L.u(im+4)&1
            dx,dy,p,m=previous[key]
            ch,cw=p.shape[:2]
            if k in cells:
                x=(AX-ox)*4+dx
                y=(AY-oy)*4+dy
                c=cells[k][y:y+ch,x:x+cw]
                assert np.count_nonzero(c[...,3]>6)==np.count_nonzero(cells[k][...,3]>6)
                p,m=c[...,:4],c[...,4:]
            out.mine.add(L.u(im+8))
            out.found[key]=(dx,dy,cw,ch,len(out.blob),(NAME,0,0))
            out.blob+=p.tobytes()+m.tobytes()
        assert list(out.found)==list(previous)
        out.save(NAME)
        return
    else:
        ghost=cells[13].copy()
        ghost[ghost[...,3]<208]=0
        ghost[...,:4]=np.rint(ghost[...,:4]*.5)
        cells[14]=ghost
        for k in (13,15):
            c=cells[k]
            a=earth*fade*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
            c[...,3]=np.rint(c[...,3]+255*a)
    out=Pack()
    # Pack.add takes a pointer slot. For direct sequence 0 use the MOBD index entry itself.
    direct=L.sec['MOBD']+13*4-BASE
    assert L.u(BASE+direct)==BASE
    for t,seq in TABLES.items():
        for f,k in enumerate(seq):
            out.add(NAME,13,t or direct,8 if t else 0,f,cells[k],0,0,(CW,CH),(AX,AY))
    out.save(NAME)

def read_pack():
    data=open(K.R+'bin/HD/clanhall.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,16)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    return records

def check():
    records=read_pack()
    points=[line.split() for line in open(FX)]
    def tile(k,old=False,overlay=False,red=False):
        a=np.full((CH*4,CW*4,3),(214,176,121),np.uint8)
        for i in ([k,12] if overlay else [k]):
            ox,oy,art,im=frame(*ids[i])
            x=(AX-ox)*4;y=(AY-oy)*4
            if old:
                z=art.repeat(4,0).repeat(4,1)
                a[y:y+len(z),x:x+z.shape[1]][z>0]=PAL[z[z>0]]
                continue
            w,h,v=K.raw_hash(L,im)
            dx,dy,p,m=records[v,w,h,L.u(im+4)&1]
            x+=dx;y+=dy
            if not overlay:compare(i,p,4,-x/4+AX,-y/4+AY)
            dst=a[y:y+len(p),x:x+p.shape[1]]
            rgb=p[...,2::-1].astype(np.int32)
            if red:
                light=rgb @ [2,3,1]
                new=np.minimum(p[...,3:],light[...,None]*PAL[26]//int(PAL[10] @ [2,3,1]))
                rgb+=np.trunc((new-rgb)*m/255).astype(np.int32)
            dst[:]=np.clip(rgb+dst*(1-p[...,3:]/255),0,255)
        if not old and k in (7,8):
            for kind,u,v,stage in points:
                if int(stage)!=k-6:continue
                x=round((AX+float(u))*4)
                y=round((AY+float(v))*4)
                for r,b,color in [(10,3,(30,20,15)),(8,1,(255,96,12) if kind=='fire' else (50,255,205))]:
                    a[y-b:y+b+1,x-r:x+r+1]=color
                    a[y-r:y+r+1,x-b:x+b+1]=color
        return a
    def crop(a,x,y,w,h,d=2):
        i=(x+AX)*4;j=(y+AY)*4
        return a[j:j+4*h,i:i+4*w].reshape(h*4//d,d,w*4//d,d,3).mean((1,3)).astype(np.uint8)
    def pair(k,*args):
        return np.hstack([crop(tile(k,old),*args) for old in (True,False)])
    result=np.full((1600,1600,3),(214,176,121),np.uint8)
    def put(x,y,a):result[y:y+len(a),x:x+a.shape[1]]=a
    for j,k in enumerate([13,15]):
        put(j*800,0,pair(k,-96,-45,198,162))
    for j,k in enumerate([14,8]):
        put(j*800,324,pair(k,-96,-45,198,144))
    for j,k in enumerate(range(8)):
        put(j%2*800,[612,820,998,1176][j//2],
            pair(k,-100,[-7,2,13,13,13,13,0,-10][k],198,[104,104,89,89,89,89,96,96][k]))
    for j in range(4):put(j*244,1408,pair(9+j,-54,0,30,30,1))
    for j in range(2):put(1030+j*279,1368,crop(tile(13,overlay=True,red=j),-90,-48,174,171,3))
    K.png(PATH+'check.png',1600,1600,result.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP in ('pack','render','construction','repack'):
    pack()
if STEP in ("render","pack","check","construction","repack"):
    check()
