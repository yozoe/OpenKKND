"""Neutral settlement, MOBD 0x21. No stages or team colour.
Queued Blender: roofs then repack for this revision, or outline, preview, render (includes pack and check).
NumPy Python: reference, check, grounds, proof. Run grounds before proof.
"""
import os, sys, struct, subprocess, random, math
sys.dont_write_bytecode=True
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[33]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
D = K.R+'art/design/hut/'
PATH = K.R+'art/prototype/out/hut_'
STEP = sys.argv[-1]
# Detenshn.cpp chooses one of five variants. Idle and death have one frame per slot.
TABLES = [(400+4*i,0) for i in range(5)]+[(336+4*i,0) for i in range(5)]+[(0,i) for i in range(4)]

def frame(t,f):
    p = L.u((L.u(B+t) if t else B)+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return x,y,np.frombuffer(px,np.uint8).reshape(h,w),im

def label(pic,x,y,s):
    for c in s:
        n = [31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,4772]['0123456789/'.index(c)]
        bits = np.array(list(f'{n:015b}')).reshape(5,3)=='1'
        pic[y:y+15,x:x+9][bits.repeat(3,0).repeat(3,1)] = 34
        x += 13

def old(i):
    x,y,a,_ = frame(*TABLES[i])
    pic = np.full((80,72,3),176,np.uint8)
    dst = pic[36-y:36-y+len(a),36-x:36-x+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]
    return pic

if STEP=='reference':
    pic = np.full((1212,2160,3),176,np.uint8)
    for i,(t,f) in enumerate(TABLES):
        x,y = i%5*432,i//5*508
        tile = old(i)
        if i>=10: tile = tile[40:68]
        pic[y+28:y+28+len(tile)*6,x:x+432] = tile.repeat(6,0).repeat(6,1)
        label(pic,x+165,y+6,f'{t}/{f}')
    K.png(D+'original.png',2160,1212,pic.tobytes())
    sys.exit()

# Projected contours traced at the solid edges, excluding dithered earth and cast shadow.
BOUNDS = [(-29,-30,27,16),(-23,-28,23,11),(-31,-30,26,21),
          (-27,-27,24,25),(-26,-32,25,24),(-27,-23,27,25),
          (-23,-22,32,22),(-31,-14,30,25),(-28,-10,26,34),
          (-28,-18,30,29)]
W,H,X,Y = 100,100,50,46

if STEP in ('outline','preview','roofs','render','repack','pack'):
    from common import *
    from hdpack import Pack,load
from math import pi,sin,cos

def build(i):
    rng = random.Random(3300+min(i,10))
    rand,pick = rng.uniform,rng.choice
    def pigment(n,rgb):
        variation=.45 if n=="tusk" else .57 if n in ("bleached","buckskin","parchment") else .72
        m=material(n,rgb,.91,0,variation,5,.24)
        nt=m.node_tree
        noise=next(o for o in nt.nodes if o.type=='TEX_NOISE')
        noise.inputs['Detail'].default_value=3
        noise.inputs['Scale'].default_value=1.8
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"],noise.inputs["Vector"])
        ramp=next(o for o in nt.nodes if o.type=='VALTORGB').color_ramp
        ramp.elements[0].position=.37
        ramp.elements[1].position=.63
        return m
    tan = pigment('buckskin',(.234,.134,.054))
    umber = pigment('buffalo',(.105,.056,.032))
    hide = pigment('hide',(.144,.088,.052))
    dark = pigment('char',(.034,.017,.011))
    ash = pigment('ash',(.065,.044,.032))
    wood = pigment('bark',(.115,.052,.019))
    cane = pigment('split',(.2,.105,.04))
    rope = pigment('sinew',(.38,.221,.105))
    ivory = pigment('tusk',(.32,.277,.201))
    red = pigment('ochre',(.131,.05,.024))

    canvas=pigment('canvas',(.183,.169,.148))
    rust=pigment('rust',(.119,.058,.034))
    iron=pigment('oxide',(.075,.062,.054))
    inside=pigment('blackened',(.002,.001,.0006))
    inside.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.035
    straw=pigment('parchment',(.25,.155,.066))
    # Control points are in projected pixel coordinates plus physical height.
    def P(x,y,z=0):
        return ground(X+i*W+x,Y+y,z*PX)
    def tube(points,radii,m,n=9):
        vs,fs = [],[]
        for j,p in enumerate(points):
            axis=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
            u=axis.cross(Vector((0,1,0)) if abs(axis.y)<.92 else Vector((1,0,0))).normalized()
            v=axis.cross(u)
            for k in range(n):
                a=k*2*pi/n
                vs.append(p+(cos(a)*u+sin(a)*v)*PX*radii[j])
                if j:
                    b,c=(j-1)*n+k,(j-1)*n+(k+1)%n
                    fs.append((b,c,c+n,b+n))
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        return mesh_object('rib',vs,fs,m)
    def bar(a,b,r,m):
        tube([a,b],[r,r*.93],m)
    def bind(a,b,t,r):
        d=(b-a).normalized()*PX
        for q in (-.54,0,.54):
            p=a.lerp(b,t)+q*d
            bar(p-.215*d,p+.215*d,r,rope)
    def tusk(x,y,dx,h,dy=0):
        ts=np.linspace(0,1,16)
        pts=[P(x+dx*(1-cos(t*1.53))**1.78-.12*dx*sin(t*pi),
               y-h*sin(1.29*t)/.961,1+t*(h*1.29+dy)) for t in ts]
        broken=i==4 and x==-14
        tube(pts,[.72-(.19 if broken else .66)*t**3 for t in ts],ivory,12)
        if i<5: bind(pts[0],pts[3],.39,.77)
    def skin(fn,m,n=16,k=12,cut=None):
        vs,fs=[],[]
        for j in range(k+1):
            for l in range(n+1):
                vs.append(fn(l/n,j/k))
                a=len(vs)-1
                if j and l and not (cut and cut((l-.5)/n,(j-.5)/k)): fs.append((a-n-2,a-n-1,a,a-1))
        o=mesh_object('pelt',vs,fs,m)
        o.modifiers.new('raw edge','SOLIDIFY').thickness=.032
        return o
    up=Vector((0,0,PX))
    front=Vector((0,-PX,0))
    def seam(fn,count,offset):
        path=[fn(t)+offset*.25 for t in np.linspace(0,1,17)]
        tube(path,[.29]*17,dark)
        for t in np.linspace(.04,.96,count):
            mid=fn(t)+offset*.52
            tangent=(fn(t+.02)-fn(t-.02)).normalized()
            cross=tangent.cross(offset.normalized())*PX
            span=cross*rand(.65,1.1)+tangent*PX*rand(-.35,.35)
            bar(mid-span,mid+span,.205,rope)
    def stick(a,b,r):
        bend=Vector((rand(-.65,.65),rand(-.65,.65),.1))*PX
        tube([a,a.lerp(b,.38)+bend,a.lerp(b,.78)-bend*.55,b],[r,r*.89,r*1.02,r*.76],wood)
        bar(a.lerp(b,.12)+front*r*.85,a.lerp(b,.73)+front*r*.84,.16,cane)
        bar(b.lerp(a,.13),b+Vector((.036,0,.084)),r*.42,cane)
    def patch(a,d,c,b,metal):
        def face(u,v):
            t=.18+.60*u
            h=.31+.36*v+.12*u
            return a.lerp(d,t).lerp(b.lerp(c,t),h)+(front+Vector((PX if metal else 0,0,0)))*(1.65+(.46*cos(16*pi*u) if metal else .15*sin(9*u+v)))+up*.7
        skin(face,rust if metal else canvas,48,9)
        for v in (0,1):
            if metal:
                for u in (.13,.86): bar(face(u,v)+front*.3,face(u,v)+front*.7,.34,iron)
            else: seam(lambda t:face(t,v),5,front)
        if not metal:
            for u in (0,1): seam(lambda t:face(u,t),3,front)
    if i<5:
        # Floor and roof perimeters, clockwise from the left rear post.
        bases=[
          [(-19,-13),(-6,-17),(15,-15),(27,3),(9,13),(-11,15),(-28,6)],
          [(-17,-11),(11,-16),(22,-1),(11,9),(-10,10),(-22,1)],
          [(-20,-13),(12,-14),(25,4),(9,12),(-10,13),(-24,6)],
          [(-17,-14),(10,-15),(23,2),(11,11),(-12,14),(-26,7)],
          [(-17,-13),(-3,-15),(13,-14),(24,4),(9,12),(-9,14),(-24,6)]]
        roofs=[
          [(-17,-24),(-6,-28),(11,-26),(17,-17),(6,-10),(-11,-9),(-19,-13)],
          [(-14,-21),(10,-26),(15,-16),(7,-10),(-7,-9),(-16,-12)],
          [(-18,-25),(12,-25),(17,-16),(7,-11),(-10,-11),(-20,-14)],
          [(-15,-23),(9,-25),(16,-17),(10,-11),(-13,-10),(-18,-15)],
          [(-17,-23),(-3,-28),(13,-27),(16,-16),(7,-11),(-8,-10),(-18,-15)]]
        z=[23,20,20,21,22][i]
        floor=[P(*p) for p in bases[i]]
        rim=[P(*p,z) for p in roofs[i]]
        bleach=pigment("bleached",(.286,.18,.081))
        smoke=pigment("smoked",(.077,.032,.016))
        fawn=pigment("fawn",(.197,.105,.047))
        earth=pigment('packed earth',(.078,.035,.015))
        bs=earth.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(.012,.008,.006,1)
        bs.inputs['Emission Strength'].default_value=1
        mesh_object('inside',[v+Vector((0,0,.01)) for v in floor],[tuple(reversed(range(len(floor))))],earth,False)
        mesh_object('lining',[v-up*4 for v in rim],[tuple(reversed(range(len(rim))))],inside,False)
        for j,(a,b) in enumerate(zip(floor,rim)):
            c,d=rim[(j+1)%len(rim)],floor[(j+1)%len(rim)]
            if j!=[5,3,4,3,4][i]:
                phase=i*2.3+j*4.7
                def wall(u,v):
                    edge=.12+.069*sin(17*u+phase)+.046*cos(43*u)+.03*sin(125*u+phase)
                    edge+=.28*max(0,1-abs(u-.32-.1*cos(phase))*15)
                    t=v+edge*(1-v)**6
                    q=a.lerp(d,u).lerp(b.lerp(c,u),t)
                    fold=.37*sin(12*u+v+phase)+.19*cos(27*u-3*v)-.71*sin(pi*v)
                    return q+front*(fold*sin(pi*u)+.12*sin(39*u+v*7))+up*(.22*cos(14*u+2*v))
                def torn(u,v):
                    return ((u-.7-.042*sin(v*13+phase))/.065)**2+((v-.39-.14*cos(phase))/.168)**2<1+.41*sin(u*87+v*34)
                def joint(v):
                    return .39+.16*cos(phase)+.17*v+.036*sin(10*v+phase)
                skin(lambda u,v:wall(u*(joint(v)+.055),v),[smoke,hide,fawn][(j+i)%3],24,36)
                skin(lambda u,v:wall(joint(v)+(1-joint(v))*u,v)+front*.31,
                     [hide,umber,smoke][(j+i)%3],35,36,lambda u,v:torn(joint(v)+(1-joint(v))*u,v))
                if j>=len(floor)-4:
                    def dirt(u,v):
                        return wall(u,v*(.082+.048*sin(26*u+phase)+.031*cos(75*u)))+front*(.36 if u>joint(0) else .06)
                    skin(dirt,ash,54,4)
                    seam(lambda v:wall(joint(v),v)+front*.28,9,front)
                    for t in (.11,.28,.62,.8,.92):
                        q=wall(t,.08)+front*.42
                        tube([q,q-up*1.6+front*.35,q-up*rand(2.3,4)+front*.65],[.54,.35,.025],umber)
                if (i,j) in [(0,4),(2,2)]: patch(a,d,c,b,i==2)
                if j==len(floor)-3 and i!=0:
                    seam(lambda t:wall(.06+.88*t,.73-.09*t)+front*.25,7,front)
            stick(a,b.lerp(a,-.055),1.03)
            if j==[5,3,4,3,4][i]:
                # Recessed dark interior behind the lintel.
                skin(lambda u,v:a.lerp(d,u).lerp(b.lerp(c,u),v)-front*(1+3*(1-v))+up*(1.5*(1-v)),inside)
            if i==4 and j==3:
                stick(a+Vector((-.12,-.43,0)),a.lerp(b,.5),.67)
            if j==[5,3,4,3,4][i]:
                def sill(u,v):
                    q=a.lerp(d,u)
                    q.y+=PX*(v*7-2.6+rand(-.7,.7))
                    q.z=PX*(.23+.12*sin(14*u+v)+rand(-.08,.08))
                    return q
                skin(sill,earth)
            stick(b,c,.74)
            bind(a,b,.94,1.29)
            bind(a,b,.07,.97)
            if i==4 and j in (0,1,2):
                tube([b,b+up*3,b+up*5.8+Vector((.14,0,0))],[.88,.66,.08],ivory)
        # Cross sections of a slung cover. Each seam follows a different bias.
        half=3 if len(rim)==7 else 2
        back=roofs[i][:half+1]
        fore=[back[0]]+list(reversed(roofs[i][half+1:]))+[back[-1]]
        def edge(points,x):
            for (l,h),(r,k) in zip(points,points[1:]):
                if x<=r: return h+(k-h)*(x-l)/(r-l)
            return points[-1][1]
        def cap(u,v):
            x=back[0][0]+u*(back[-1][0]-back[0][0])
            y0,y1=edge(back,x),edge(fore,x)
            sag=2.4*sin(pi*u)*sin(pi*v)+.84*sin(2*pi*u+i)*sin(pi*v)
            hem=v**6*(.9+.45*sin(21*u+i)+.39*cos(51*u)+.24*sin(136*u))
            folds=.51*cos(32*u+6*v+i)*(abs(2*u-1)**3+abs(2*v-1)**6)
            height=1.24-sag-hem+folds+.16*cos(x*1.21+v*7)
            return P(x,y0+(y1-y0)*v-height*CE+hem*.62,z+height)
        # Slits traced on the slung cover, in its local (across, back-to-front) coordinates.
        rip={
            1:[(.585,.60),(.697,.411),(.743,.397),(.805,.25),(.846,.237),(.883,.06),(.897,0),
               (.994,0),(.955,.26),(.884,.34),(.86,.425),(.826,.411),(.795,.49),(.727,.49)],
            3:[(.105,.19),(.163,.22),(.192,.14),(.214,.23),(.252,.265),(.21,.335),
               (.21,.401),(.144,.337),(.137,.29)],
            4:[(.702,.31),(.743,.19),(.746,.103),(.81,.147),(.857,.113),(.846,.239),
               (.892,.331),(.839,.37),(.822,.46),(.79,.426),(.753,.48),(.749,.384)]
        }.get(i)
        def gap(u,v):
            if rip:
                if v>.95-.19*max(0,1-abs(u-.62-.1*sin(i))*22)+.029*sin(112*u): return True
                return sum((b>v)!=(d>v) and u<a+(c-a)*(v-b)/(d-b)
                           for (a,b),(c,d) in zip(rip,rip[1:]+rip[:1]))%2
            for a,b,r in [(.20+.097*i,.50+.14*cos(i),.094),(.78-.114*i,.78-.134*i,.064)]:
                if ((u-a)/r)**2+((v-b+(.92*cos(i*2))*(u-a))/(r*.78))**2<1+.55*sin(155*u+38*v)+.22*sin(94*v):return True
            return v>.95-.19*max(0,1-abs(u-.62-.1*sin(i))*22)+.029*sin(112*u)
        def split(k,v):
            left,right=[(.25+.22*v,.65+.16*v),(.42-.24*v,.81-.18*v),
                        (.22+.14*v,.72-.11*v),(.27+.17*v,.77-.14*v),(.32-.15*v,.8-.35*v)][i]
            return [0,left,right,1][k]+(.024*sin(7*v+k+i) if k in (1,2) else 0)
        for k in range(3):
            def coord(t,v): return split(k,v)*(1-t)+split(k+1,v)*t
            skin(lambda t,v:cap(coord(t,v),v),[tan,bleach,straw][(k+i)%3] if i!=2 else umber,
                 38,54,lambda t,v:gap(coord(t,v),v))
            if k and i!=2: seam(lambda v:cap(split(k,v),v*.93),8,up)
        if rip:
            # A support seen through the gap, recessed along the viewing ray.
            depth=Vector((0,-CE,SE))*PX
            a,b={1:((.834,.05),(.909,.58)),3:((.13,.12),(.195,.49)),
                 4:((.762,.03),(.847,.56))}[i]
            bar(cap(*a)-depth*1.64,cap(*b)-depth*1.64,.41,wood)
            for j,(a,b) in enumerate(zip(rip,rip[1:]+rip[:1])):
                if a[1]==b[1]==0: continue
                q=cap(*a)+up*.17
                r=cap(*b)+up*.17
                tube([q,q.lerp(r,.57)+up*.09,r],[.16,.24,.12],ivory if j%3 else straw)
                if j%3==1:
                    tube([q,q.lerp(r,.36)+front*.47-up*.23],[.135,.024],rope)
            if i==4:
                def fold(u,v):
                    top=cap(.746+.074*u,.103+.044*u)
                    return top+front*(v*(3.75-2.32*u))+up*(.28-1.18*v*v+.24*sin(4*u))
                skin(fold,fawn,12,10,lambda u,v:v>.9+.08*cos(16*u))
        if i!=2:
            def flap(u,v):
                t=.12+.76*u
                drop=(.91+.67*sin(15*u+i)+.42*sin(41*u)+.29*cos(132*u))
                return cap(t,.84+.15*v)+up*(.35-v**3*drop)+front*(v*.85)
            skin(flap,tan,95,8,lambda u,v:v>.89+.09*sin(56*u))
            for t in np.linspace(.07,.94,8):
                bar(flap(t,.42)+up*.26,flap(t+.012,.98)-up*.33,.17,rope)
        # Small salvaged objects stay within the footprint.
        if i==0:
            q=P(-19,12,.3)
            tube([q+up*t for t in (0,1.3,2.7,3.2)],[2,2.95,2.34,2.52],iron,20)
            bar(q+up*3.2,q+up*3.31,2.1,inside)
            tube([q+up*3.4+Vector((.24*cos(t),.24*sin(t),0)) for t in np.linspace(0,2*pi,26)],[.23]*26,cane)
        if i==1:
            q=P(-16,9,.3)
            tube([q,q+up*4,q+up*4.6],[2.45,2.45,1.67],cane,4)
            bar(q+up*4.6,q+up*5.3,.85,iron)
            tube([q+Vector((.12*cos(t),0,.425+.17*sin(t))) for t in np.linspace(0,pi,9)],[.3]*9,iron)
            for s in [-1,1]:
                tusk(14*s,9,-5.9*s,14.5+s)
                tusk(11.6*s,10,-5.7*s,13)
                tusk(9.1*s,10,-4*s,10)
        if i==2:
            for j in range(9):
                y=-25+j*1.75+rand(-.6,.6)
                a,b=P(rand(-29,-25),y,22),P(rand(20,25),y+rand(-3,2),22)
                tube([a,a.lerp(b,.54)+Vector((0,rand(-.17,.17),rand(-.16,.16))),b],[.84,1,.69],pick([wood,cane,umber]))
            for x in [-30,-14,6]:
                a,b=P(x,-29,24),P(x+rand(15,19),rand(-12,-9),24)
                stick(a,b,.96)
                for t in [.16,.48,.85]: bind(a,b,t,1.22)
            for p in [(-23,7,6,16),(-13,7,5,18),(-11,9,5,19),(0,20,-3,12),(-2.5,21,-3,9)]: tusk(*p)
        if i==3:
            def arch(u,v):
                a=u*pi
                return P(1+6*v-(14+1.3*v)*cos(a),16+9*v-9*v*u-(30-10*v)*sin(a),.4+(24-1*v)*sin(a))
            def vault(u,v):
                t=v-v**9*(.04+.036*cos(62*u)+.023*sin(153*u))
                return arch(u,t)-up*(1.82*sin(4*pi*t)**2*sin(pi*u)+.23*cos(21*u+3*t))
            skin(vault,red,96,55,
                 lambda u,v:abs(u-.29)*18+abs(v-.68)*8<1+.14*sin(v*67))
            seam(lambda t:vault(.46,t)+up*.23,9,up)
            # The tunnel floor recedes behind the tips of the arch.
            def threshold(u,v):
                x=-8.2+30.4*u
                y=24.8-9*u-8*v*sin(pi*u)
                return P(x,y+.29*sin(28*u+v)+.11*cos(55*u),.45+v*1.4)
            skin(threshold,earth,44,18)
            def throat(u,v):
                t=(1-cos(pi*u))*.5
                p=arch(u,.93).lerp(threshold(t,1-t**3),v)
                return p+Vector((0,-CE,SE))*PX*((4.2-2*v)*sin(pi*u)**.45+.45)
            skin(throat,inside,48,16)
            for t in (.18,.23,.27,.39,.42,.51,.74,.75):
                a=vault(t,.98)+Vector((0,-CE,SE))*PX*5.8
                tube([a,a-up*rand(2,6)],[.57,.03],red)
            for v in [0,.25,.5,.75,1]:
                for side in [0,1]:
                    us=np.linspace(.092 if side and v<1 else 0,rand(.36,.47),32)
                    tube([arch(abs(side-u),v)+up*.58 for u in us],[.7-.62*(u/us[-1])**5 for u in us],ivory)
        if i==4:
            for p in [(-25,6,1,16),(-23,7,6,13),(21,9,3,11),(14,12,-3,16),(-21,8,4,14),(-17,12,3,16),(-14,14,4,15),
                      (-11,14,4,9),(9,10,-5,13),(11,10,-4,12),(16,15,2,14),
                      (19,17,3,11),(-4,21,5,15),(-1,23,3,10),(2,24,-1,7)]: tusk(*p)
    elif i<10:
        # Collapsed hides and splintered poles. Keep the different surviving ribs.
        def fallen(a,b,c,d,m):
            # Loose hide draped over a few crushed supports, with a charred fringe.
            a,b,c,d=[P(*q) for q in (a,b,c,d)]
            phase=rand(0,6)
            def rag(u,v):
                tear=.22*max(0,1-abs(u-.48-.23*sin(phase))*21)
                x=u+(.026*sin(22*v+phase)+.012*cos(67*v))*(2*u-1)**4
                y=v+(.044*cos(19*u+phase)+.021*sin(51*u)-tear)*(2*v-1)**5
                q=a.lerp(b,x).lerp(d.lerp(c,x),y)
                return q+up*(.35*sin(9*u+4*v+phase)+.27*cos(14*v+u*6)+
                             .83*max(0,cos(u*12+phase+v*2))**7)
            skin(rag,m,46,26,lambda u,v:abs(u-.64+.06*cos(v*6+phase))*18+abs(v-.56)*9<1+.25*sin(90*u))
            skin(lambda u,v:rag(u,1-v*(.06+.034*sin(18*u+phase)))+up*.12,dark,46,3)
            if m==tan or m==hide:
                seam(lambda u:rag(u,.32+.19*u),9,up)
        def pole(x,y,u,v,z=5):
            a,b=P(x,y,1),P(u,v,z)
            stick(a,b,.87)
            bind(a,b,.87,.99)
            bar(b,b.lerp(a,.09),.85,ash)
        # Splinters below each collapsed roof.
        for _ in range(9):
            x,y=rand(-20,12),rand(1,12)
            stick(P(x,y,1),P(x+rand(5,10),y+rand(-6,7),1.5),rand(.4,.92))
        if i==5:
            pole(-11,4,-25,-10,3)
            pole(-11,-2,-13,-22,29)
            pole(12,-4,-3,-22,21)
            pole(-22,12,4,-8)
            pole(26,11,16,-7)
            fallen((-24,-5,1),(-4,-10,5),(5,11,3),(-21,14,1),umber)
            fallen((0,-7,4),(22,-3,2),(20,15,1),(-7,10,6),hide)
            fallen((-12,-14,11),(12,-10,8),(17,-2,6),(-17,1,5),tan)
            fallen((-17,7,3),(-2,5,7),(-1,24,1),(-12,23,1),umber)
            fallen((-26,-12,2),(-18,-12,5),(-20,-6,2),(-26,-7,1),canvas)
            pole(2,13,3,-7,23)
            pole(-22,12,-2,-4,12)
            pole(23,9,12,0,9)
        if i==6:
            pole(31,-2,23,7,7)
            pole(-1,3,-2,-17,25)
            pole(10,-3,10,-21,24)
            pole(-20,7,9,-7)
            fallen((-22,0,2),(1,-9,6),(19,6,5),(-14,16,1),umber)
            fallen((-6,1,5),(22,-4,6),(28,16,1),(1,21,1),hide)
            fallen((-16,10,2),(19,-11,11),(31,-5,8),(-8,14,3),tan)
            pole(23,16,12,1,9)
            for q in [(-14,11,7,15),(-5,14,9,12),(18,17,-8,13)]: tusk(*q)
        if i==7:
            fallen((-25,-8,2),(22,-6,2),(19,14,2),(-25,15,1),umber)
            for q in [(-30,11,-6,-13),(-22,-8,11,-3),(29,13,3,15),
                      (-27,7,14,3),(-28,-9,-3,-10),(24,9,1,-11),
                      (-21,4,7,19),(2,7,0,-10,24),(-24,13,-6,16),(27,-1,4,7)]:
                pole(*q)
            fallen((-12,1,6),(17,-6,7),(24,8,3),(9,11,6),hide)
            fallen((16,16,1),(23,17,3),(24,25,1),(17,22,1),rust)
            pole(14,12,-6,-7,8)
            pole(-30,4,-5,1,9)
            pole(19,13,-13,9,8)
            pole(29,6,10,-9,9)
            tusk(-12,17,5,13)
            tusk(11,21,-4,16)
        if i==8:
            pole(-23,8,4,3)
            pole(22,16,4,12)
            fallen((-27,2,1),(-6,-8,5),(25,-4,1),(18,15,1),umber)
            fallen((0,-5,6),(15,3,5),(-9,27,2),(-26,33,1),hide)
            fallen((-18,12,3),(2,-5,7),(11,3,7),(-9,23,3),red)
            for q in [(-17,16,5,18),(-10,21,10,24),(-7,33,11,26),(5,24,0,15),(14,12,-1,16)]: tusk(*q)
            bar(P(-6,23,3),P(14,23,4),.66,ivory)
            pole(17,14,16,-10,19)
        if i==9:
            pole(-16,13,11,8)
            pole(21,17,-4,0)
            fallen((-30,5,1),(-6,-6,4),(29,-5,1),(19,11,1),umber)
            fallen((-22,6,3),(6,2,5),(21,17,1),(-12,24,1),hide)
            fallen((-17,1,6),(1,-5,7),(12,8,6),(-8,9,7),umber)
            for q in [(-18,6,0,25.5), (10,3,-7,19),(-14,23,1,12),(-6,26,6,15),(-2,28,9,11),(21,18,-6,12)]: tusk(*q)
            pole(15,7,13,-13,18)
            pole(-15,22,-12,4,10)
            pole(21,18,5,1,11)
            tube([P(4+19*t,24-6*sin(t*pi),2) for t in np.linspace(0,1,14)],np.linspace(.71,.06,14),ivory)
    else:
        # The four fires share a jagged cut rim, rolled hoops and a bed of cinders.
        def drum(u,v):
            a=2*pi*u
            r=8.45+.24*sin(7*a)+.15*cos(11*a)
            tear=1.35*max(0,cos(9*a))**6-.83*max(0,sin(13*a))**4
            return P(15+r*cos(a),21+.766*r*sin(a),0)+up*(.32+v*6.8+v**6*tear)
        skin(drum,rust,128,10)
        for v in (.09,.72,1):
            tube([drum(t,v) for t in np.linspace(0,1,129)],[.23]*129,iron)
        for t in (.08,.29,.44):
            bar(drum(t,.09)+front*.26,drum(t,.74)+front*.26,.21,ash)
        bar(P(15,21,0),P(15,17.2,5.9),8,inside)
        # Scorched earth, with a narrow uneven halo around the steel.
        skin(lambda u,v:P(15+(8+3*v+.45*sin(78*u))*cos(2*pi*u),
                    20+(5+2*v+.37*cos(91*u))*sin(2*pi*u),.23),ash,98,6)
        # Emissive sheets with interpolated optical density. The wisps cool
        # and become transparent as they rise and twist away from the coals.
        m=bpy.data.materials.new("fire")
        m.use_nodes=True
        nt=m.node_tree
        attr=nt.nodes.new("ShaderNodeVertexColor")
        attr.layer_name="heat"
        em=nt.nodes.new("ShaderNodeEmission")
        mix=nt.nodes.new("ShaderNodeMixShader")
        nt.links.new(attr.outputs[0],em.inputs[0])
        nt.links.new(attr.outputs[1],mix.inputs[0])
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0],mix.inputs[1])
        nt.links.new(em.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
        ember=material("embers",(.082,.016,.006))
        bs=ember.node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value=(.75,.063,.002,1)
        bs.inputs["Emission Strength"].default_value=.78
        for j in range(32):
            x=rand(-6,6)
            q=P(15+x,rand(17,21)-.065*x*x,6.7)
            bar(q,q+up*.45,rand(.42,1.25),pick([ember,ember,ash]))
        for j in range(6):
            phase=i*pi/2+j*2.34
            x=15+(-4.6,-2.5,.1,2.4,4.6,-1)[j]
            h=5+3*sin(phase) if j!=2 else [11.7,11.7,12.7,11.7][i-10]
            def plume(u,t):
                w=(2.3+.35*cos(14*t+phase))*(1-t)**.69
                bend=t*(1.06*sin(8*t+phase)+1.21*cos(phase))
                return P(x+bend+(2*u-1)*w,19.2-h*t+(1-t)*(1.67-.071*(x-15)**2+.44*cos(6*u+j)),8.8+h*t+.13*j)
            o=skin(plume,m,14,30)
            o.modifiers.clear()
            color=o.data.color_attributes.new(name='heat',type='FLOAT_COLOR',domain='POINT')
            for k,v in enumerate(color.data):
                t,u=(k//15)/30,(k%15)/14
                f=(1-t**1.7)*(1-abs(2*u-1)**2)
                v.color=(1.5,1.28*f**2.5,.51*f**7,min(1,1.35*f)*min(1,t*15))
        bpy.ops.object.light_add(type='POINT',location=P(15,14,11))
        bpy.context.object.data.energy=7
        bpy.context.object.data.color=(1,.22,.024)

if STEP in ('outline','preview','roofs','render'):
    sc=reset()
    short_shadows()
    count=5 if STEP in ("outline","roofs") else 14
    for i in range(count):
        if STEP!="roofs" or i in (1,3,4): build(i)
    mesh_object('ground',[(-10,-30,0),(160,-30,0),(160,10,0),(-10,10,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    if STEP=='outline': sc.view_layers[0].material_override=material('clay',(.32,.32,.32),var=0,bump=0)
    camera(sc,W*count,H,3 if STEP=="preview" else 4)
    render(sc,'hut_'+STEP+'.png',10 if STEP in ('render','roofs') else 4,transparent=True)

BASELINE=K.R+'art/prototype/out/queue/hut-v3.hds'
# Projected windows enclosing only the old holes and new tears.
def windows(i,x,y):
    mask=np.zeros_like(x,dtype=bool)
    for cx,cy,w,h,slope in {
        1:[(-5.3,-14.8,3.8,2,0),(5,-15.4,3,1.8,0),(8.6,-19,6.4,3.2,-.55)],
        3:[(-.3,-19,4.8,2.3,-.33),(-9.8,-20.6,2.9,2.3,0)],
        4:[(-6,-23,3.2,2.4,0),(2,-20,4.3,2.5,0),(9.2,-23.2,3.9,4,-.32)]
    }.get(i,[]):
        mask |= ((x-cx)/w)**2+((y-cy-slope*(x-cx))/h)**2<1
    return mask

def pack():
    src='roofs' if STEP=='repack' else 'render'
    sheet=load(PATH+src+'.png',vivid=1.07,contrast=1.10)
    baseline=open(BASELINE,'rb').read() if os.path.exists(BASELINE) else None
    if STEP=='repack':
        assert baseline
        sheet=np.pad(sheet,((0,0),(0,9*4*W),(0,0)))
    sheet[:,:,4]=0  # Neutral, even in blue skylight.
    p=Pack()
    y,x=np.mgrid[:4*H,:4*W]/4
    x-=X
    y-=Y
    fade=np.clip(np.minimum.reduce([43-abs(x),45-abs(y)] )/5,0,1)
    for i,(t,f) in enumerate(TABLES):
        c=sheet[:,4*W*i:4*W*(i+1)]
        if i>10:
            fixed=(abs(x-15)>7.5)|(y>20.5-.045*(x-15)**2)
            c[fixed]=sheet[:,4000:4400][fixed]
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        if i<10:
            rng=np.random.default_rng(33+i%5)
            grain=rng.normal(size=x.shape)
            clump=rng.normal(size=(H,W)).repeat(4,0).repeat(4,1)
            low=np.sin(.38*x+.21*y)+np.cos(.55*y-.3*x)
            cy,ry=(12,28) if i%5>=3 else (9,23)
            r=np.hypot(x/34,(y-cy)/ry)+.024*low+.027*clump+.015*grain
            soil=np.clip([44,91,146]+(9*grain+7*clump+6*low)[...,None],0,255)
            a=np.clip((1.04-r)*3.6,0,.93)*fade*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
            c[...,3]=np.rint(c[...,3]+255*a)
        # Preserve even the sampling noise outside the roof edits.
        if baseline:
            ox,oy,_,_=frame(t,f)
            dx,dy,w,h,o=struct.unpack_from('<4iI',baseline,36+36*i)
            left,top=dx+4*(X-ox),dy+4*(Y-oy)
            original=np.zeros_like(c)
            original[top:top+h,left:left+w,:4]=np.frombuffer(baseline,np.uint8,w*h*4,o).reshape(h,w,4)
            keep=~windows(i,x,y)
            c[keep]=original[keep]
        # Fire is a direct sequence at B, not a direction lookup. Use the
        # actual pointer to B from the MOBD directory for Pack.add.
        slot=t or L.sec['MOBD']+33*4-B
        p.add('hut',33,slot,i%5 if t else 0,f,sheet,i,0,(W,H),(X,Y))
    assert p.mine=={L.u(o+8) for o,k in L.h.items() if B<=o<min(q for q in L.tab('MOBD') if q>B) and k==b'TRPS'}
    p.save('hut')

def check():
    data=open(K.R+'bin/HD/hut.hds','rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,14)
    rec={}
    for j in range(14):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*j)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        assert not any(data[o+cw*ch*4:o+cw*ch*5])
        rec[v,w,h,m]=(x,y,px)
    def tile(i,original=False,fire=False):
        pic=np.full((400,400,3),(209,169,110),np.uint8)
        for j in ([i,10+i%4] if fire else [i]):
            ox,oy,a,im=frame(*TABLES[j])
            x,y=(50-ox)*4,(46-oy)*4
            if original:
                aa=a.repeat(4,0).repeat(4,1)
                dst=pic[y:y+len(aa),x:x+aa.shape[1]]
                dst[aa>0]=PAL[aa[aa>0]]
            else:
                w,h,v=K.raw_hash(L,im)
                dx,dy,px=rec[v,w,h,L.u(im+4)&1]
                x+=dx
                y+=dy
                dst=pic[y:y+len(px),x:x+px.shape[1]]
                dst[:]=np.rint(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
                if not fire:
                    solid=px[...,3]>=253
                    if j>=10: # Include the translucent red flame, exclude the cast shadow.
                        solid |= (px[...,2]>55)&(px[...,2]>px[...,0].astype(float)*2.5)
                    yy,xx=np.where(solid)
                    got=np.array([x+xx.min(),y+yy.min(),x+xx.max()+1,y+yy.max()+1])/4-[50,46,50,46]
                    want=BOUNDS[j] if j<10 else [-ox,-oy,w-ox,h-oy]
                    print(TABLES[j],got.tolist(),'delta', (got-want).tolist(),'OVER' if max(abs(got-want))>2 else '')
        return pic[40:360,56:344]
    # HdSprites.cpp bypasses the recolour branch for a zero mask. Show
    # both team composites in the right column, with fire at its own origin.
    result=np.full((1600,1440,3),(209,169,110),np.uint8)
    for k in range(5):
        for kind in range(4):
            start=4 if kind<2 else 24
            j=k+5*(kind//2)
            result[296*k:296*(k+1),kind*288:(kind+1)*288]=tile(j,kind%2==0)[start:start+296]
        for team in range(2):
            y=k*296+team*148
            result[y:y+148,1224:1368]=tile(k,fire=True)[4:300].reshape(148,2,144,2,3).mean((1,3))
    for j in range(4):
        for orig in (True,False):
            x=360*j+34+144*(not orig)
            result[1480:,x:x+144]=tile(10+j,orig)[156:276,132:276]
    K.png(PATH+'check.png',1440,1600,result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',D+'check.jpg'],check=True)

if STEP in ('repack','pack','render'): pack()
if STEP in ('repack','pack','render','check'): check()

def bitmap(name):
    assert os.path.isfile(name),name; tmp=PATH+'test.bmp'
    subprocess.run(['sips','-s','format','bmp',name,'--out',tmp],check=True,stdout=subprocess.DEVNULL)
    data=open(tmp,'rb').read()
    w,h,_,bits=struct.unpack_from('<iiHH',data,18)
    stride=((w*bits+31)//32)*4
    a=np.frombuffer(data,np.uint8,stride*abs(h),struct.unpack_from('<I',data,10)[0]).reshape(abs(h),stride)
    a=a[:,:w*(bits//8)].reshape(abs(h),w,-1)
    return (a if h<0 else a[::-1])[...,[2,1,0]+([3] if bits==32 else [])]

def jpg(name,a):
    K.png(PATH+name+'_proof.png',a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+name+'_proof.png','--out',D+name+'.jpg'],check=True)

def compare(step):
    sheet=bitmap(PATH+step+'.png')
    if len(sheet)==300: sheet=sheet[np.arange(400)[:,None]*3//4,np.arange(5600)*3//4]
    drawing=bitmap(D+'gameview.png')
    def row(i):
        orig=old(i).repeat(4,0).repeat(4,1)
        a=sheet[40:360,i*400+56:i*400+344]
        alpha=a[...,3:]/255
        model=a[...,:3]*alpha+176*(1-alpha)
        if step=='outline': return (orig+model)*.5
        x,y,n=[(243,236,480),(756,236,448),(1252,226,494),(314,736,550),(929,716,568)][i]
        return np.vstack([drawing[(y+(np.arange(320)-160)*n/288).astype(int).clip(0,1023)[:,None],
                                 (x+(np.arange(288)-144)*n/288).astype(int).clip(0,1535),:3],orig,model])
    comp=np.hstack([row(i) for i in range(5)])
    if step=='preview':
        def line(first,n):
            out=[]
            for j in range(first,first+n):
                a=sheet[40:360,j*400+56:j*400+344]
                out.append(a[...,:3]*(a[...,3:]/255)+176*(1-a[...,3:]/255))
            return np.hstack(out)
        comp=np.vstack([comp,line(5,5),np.hstack([np.full((320,288,3),176),line(10,4)])[154:276]])
        comp=comp[np.arange(len(comp)*3//2)[:,None]*2//3,np.arange(2160)*2//3]
    jpg(step,comp)
if STEP in ('outline','preview'): compare(STEP)
if STEP=='overlay': compare('outline')

if STEP=='grounds':
    old_file=BASELINE
    new_file=K.R+'bin/HD/hut.hds'
    rows=[file+':'+pair for pair in ('0,1','2,3','4,10') for file in (old_file,new_file)]
    from time import time_ns
    started=time_ns()
    subprocess.run([sys.executable,K.R+'art/prototype/ground_check.py',PATH+'grounds.png',*rows,
                    K.R+'bin/HD/mute_drillrig.hds:3',K.R+'bin/HD/clanhall_wagon.hds:28'],check=True)

    assert os.stat(PATH+'grounds.png').st_mtime_ns>=started, 'Chrome did not refresh the ground comparison'

if STEP=='proof':
    assert os.path.getmtime(PATH+'grounds.png')>=os.path.getmtime(K.R+'bin/HD/hut.hds')
    # Each adjacent pair of terrain rows is the archived pack followed by this revision.
    before=open(BASELINE,'rb').read()
    after=open(K.R+'bin/HD/hut.hds','rb').read()
    assert len(after)<=1.3*len(before) and before[:20]==after[:20]
    for i in range(14):
        pos=20+36*i
        assert before[pos:pos+16]==after[pos:pos+16]
        def pixels(data):
            x,y,w,h,o=struct.unpack_from('<4iI',data,pos+16)
            return data[o:o+5*w*h]
        assert before[pos:pos+36]==after[pos:pos+36]
        assert (pixels(before)!=pixels(after)) == (i in (1,3,4))
        dx,dy,w,h,o=struct.unpack_from('<4iI',before,pos+16)
        ox,oy,_,_=frame(*TABLES[i])
        yy,xx=np.mgrid[:h,:w]
        region=windows(i,(xx+dx)/4-ox,(yy+dy)/4-oy)
        diff=np.frombuffer(pixels(before),np.uint8)!=np.frombuffer(pixels(after),np.uint8)
        changed=diff[:4*w*h].reshape(h,w,4).any(2)
        assert not changed[~region].any() and not diff[4*w*h:].any()
        if changed.any(): print(TABLES[i],changed.sum(),'changed roof pixels')
    # Compare the fixed part of the drum in origin coordinates, after pack cropping.
    for j in range(10,14):
        ox,oy,_,_=frame(*TABLES[j])
        x,y,w,h,o=struct.unpack_from('<4iI',after,36+36*j)
        x+=(X-ox)*4
        y+=(Y-oy)*4
        sprite=np.zeros((400,400,4),np.uint8)
        sprite[y:y+h,x:x+w]=np.frombuffer(after,np.uint8,w*h*4,o).reshape(h,w,4)
        yy,xx=np.mgrid[:400,:400]/4
        fixed=(abs(xx-X-15)>7.5)|(yy-Y>20.5-.045*(xx-X-15)**2)
        if j==10: base=sprite[fixed]
        else: assert np.array_equal(base,sprite[fixed])
    print('14 keys unchanged, 3 roofs revised, static drum verified')
    state=bitmap(PATH+'check.png')[...,:3]
    jpg('states',state)
    terrain=bitmap(PATH+'grounds.png')[:900,:1332,:3]
    canvas=np.full((1620,1332,3),(209,169,110),np.uint8)
    canvas[720:]=terrain
    canvas[:360,:540]=bitmap(D+'gameview.png')[np.arange(360)[:,None]*1024//360,np.arange(540)*1536//540,:3]
    for j in range(5):
        x=546+j*156
        for k in range(2):
            a=state[j*296:(j+1)*296,(1+2*k)*288:(2+2*k)*288]
            canvas[28+166*k:176+166*k,x:x+144]=a.reshape(148,2,144,2,3).mean((1,3))
        canvas[360:656,j*266:j*266+266]=state[j*296:(j+1)*296,299:565]
    for j in range(4):
        canvas[656:720,330*j+117:330*j+213]=state[1500:1596,178+j*360:322+j*360][np.arange(64)[:,None]*3//2,np.arange(96)*3//2]
    jpg('wasteland',canvas)
