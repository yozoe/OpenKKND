"""Missile battery, MOBD 44. Python reference/check, queued Blender preview/render/pack."""
import sys,os,struct,subprocess,math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='missile_battery'
D=K.R+'art/design/'+NAME+'/'
OUTFILE=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[44]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
# UnitStat idle, damage, placement and construction. Singletons in slot 8.
BASE=[(596,0),(532,0),(724,0),(628,0),(632,0),(636,0)]
# RocketTower 0x174 slot 8 cycles through 0 1 2 3 4 3 2 5 0.
LOOP=[(404,i) for i in (0,1,2,3,4,7)]
AIM=[(436+4*i,0) for i in range(16)]
ALL=BASE+LOOP+AIM
def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    x,y=struct.unpack_from('<ii',L.d,p)
    im=L.u(p+12)
    w,h,a,m,_=L.sprite(im)
    return x,y,np.frombuffer(a,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,m&1)

def attachment():
    # kknd.cpp assigns the default zero offset when slot 0 is absent.
    p=L.u(L.u(L.u(B+596)+4)+24)
    while L.u(p)!=0xffffffff:
        if L.u(p)==0:
            return np.array(struct.unpack_from('<ii',L.d,p+4))/256
        p+=16
    return np.zeros(2)

def reference():
    a=np.full((4*380,7*336,3),172,np.uint8)
    for i,k in enumerate(ALL):
        x,y,q,_=frame(*k)
        u=i%7*336+6;v=i//7*380+26
        s=q.repeat(6,0).repeat(6,1)
        a[v:v+len(s),u:u+s.shape[1]][s>0]=PAL[s[s>0]]
        for j,c in enumerate('%d %d'%k):
            if c==' ': continue
            n=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695][int(c)]
            for z in range(15):
                if n&(16384>>z):
                    r=v-22+z//3*4;l=u+j*16+z%3*4
                    a[r:r+4,l:l+4]=25
    K.png(D+'original.png',a.shape[1],len(a),a.tobytes())
if sys.argv[-1]=='reference':
    reference()
    print(struct.unpack_from('<20i',L.d,B+1684))
    sys.exit()

from math import pi,sin,cos,radians
STEP=sys.argv[-1]
W,H,X,Y=72,92,36,55
def bounds(a):
    j,i=np.where(a)
    return np.array([i.min(),j.min(),i.max()+1,j.max()+1])

def original_box(k):
    x,y,a,_=frame(*k)
    m=a>0
    if k in BASE[:2]:
        m &= (a<180)&(np.indices(a.shape)[0]<y+19)
    return bounds(m)-[x,y,x,y]

def build(k,col,row):
    V=Vector
    blue=material('enamel',(.033,.091,.285),.61,.36,.13,26,.024)
    iron=material('iron',(.074,.071,.069),.55,.45)
    bare=material('edges',(.235,.213,.183),.45,.55)
    scuff=material('fresh steel',(.44,.404,.36),.42,.26,.12,26,.03)
    dark=material('grease',(.013,.011,.01),.64,.3)
    rust=material('rust',(.175,.055,.018),.85,.2,.65)
    copper=material('bands',(.263,.118,.065),.49,.52,.135,31,.06)
    stone=material('cement',(.22,.209,.193),.92,0,.37,19,.17)
    dust=material('dust',(.145,.087,.045),.92)
    red=material('red',(.205,.009,.005),.86,.08,.1,18,.03)
    sleeve=material('weathered sleeve',(.051,.112,.303),.66,.3,.27,30,.19)
    shaft=material('shaft',(.028,.076,.264),.66,.33,.24,30,.18)
    sideplate=material('side panel',(.017,.047,.16),.65,.3,.23,31,.17)
    endpaint=material('blued rims',(.021,.063,.218),.63,.31,.26,32,.19)
    undercoat=material('chipped enamel',(.092,.188,.426),.6,.36,.26,30,.13)
    worn=material('oxidised steel',(.185,.135,.092),.67,.38,.38,22,.1)
    oxide=material('streak',(.365,.088,.014),.83,.16,.32,18,.07)
    soot=material('carbon',(.019,.021,.028),.87,.12)
    sack=material('burlap',(.24,.155,.081),.92,0,.58,12)
    rng=np.random.default_rng(44)
    rot=lambda a:Matrix.Rotation(radians(a),4,'Z')
    tr=lambda *p:Matrix.Translation(p)
    weld=[]
    group = Matrix.Identity(4)
    pieces = {}

    def mesh(v,f,m,b=.13):
        verts,faces,coords = pieces.setdefault((m,b),([],[],[]))
        coords.extend(tuple(V(p)*.058) for p in v)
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

    def mark(x,y,z,w,h,m,top=False):
        pts=[]
        for i in range(10):
            a=i*pi/5
            r=rng.uniform(.26,.66)
            u,v=w*r*cos(a),h*r*sin(a)
            pts.append((x+u,y+v,z) if top else (x+u,y,z+v))
        mesh(pts,[tuple(range(10))],m,0)

    def short_edges(r,depth,bottom,top):
        for sign in (-1,1):
            x=sign*(r-.13)
            for a,b,w in ((0,.32,1.14),(.32,.67,.58),(.67,1,.93)):
                lo=bottom+(top-bottom)*a
                hi=bottom+(top-bottom)*b
                mesh([(x,-depth,lo),(x-sign*w,-depth,lo),(x-sign*w*.57,-depth,hi),
                      (x,-depth,hi)],[(0,1,2,3)],worn,0)

    def foot(stage):
        nonlocal group
        axis=tr(-1.5,0,0)@rot(-24)
        group=axis
        # A single cast plinth. The facets widen locally at spalled corners.
        def course(z,r,cuts):
            pts=[]
            for i,c in enumerate(cuts):
                for x,y in ((r-c,-r),(r-c*.33,-r+c*.32),(r,-r+c)):
                    pts.append(rot(90*i)@V((x,y,z)))
            return pts
        broken=stage==1
        loft([course(0,7.95,[1.3,.8,.7,1.5]),
              course(1.65,7.9,[3.7 if broken else 1.8,.9,1,1.4]),
              course(4.8,6.6,[3.2 if broken else .8,1.2,.7,2.4]),
              course(7.1,5.7,[1.9 if broken else 1,.8,1,1.3])],stone,.13)
        for i in range(4):
            group=axis@rot(90*i)
            drum(7,7.35,.46,iron,6,4.75,-4.8)
            mark(4.75,-4.8,7.12,1.6,1.4,rust,True)
            for j in range(9):
                mark(rng.uniform(-6,6),-7.97,.7,rng.uniform(.5,2),1.15,dust)
            # Hairline fracture follows the slope of the concrete.
            path=[(-4.6,-5.78,7),(-3.6,-6.3,5.8),(-3.95,-6.68,4.8),(-3.15,-7.21,3.55)]
            for a,b in zip(path,path[1:]):tube(a,b,.12,iron,5,0)
            # Spalled edge around a short exposed length of reinforcing rod.
            if i==0:
                mesh([(-5.6,-7.98,1.55),(-4.6,-7.26,3.55),(-3.5,-6.86,4.46),
                      (-3.74,-7.46,2.93),(-4.36,-8,1.53)],[(0,1,2),(0,2,3),(0,3,4)],iron,0)
                tube((-5.14,-8.01,1.51),(-3.8,-6.93,4.25),.21,rust,7)
            if broken:
                for a,b in [((2,-5.76,7.1),(.56,-6.64,4.8)),((.56,-6.64,4.8),(1,-7.39,3)),
                            ((1,-7.39,3),(-.4,-7.96,1.6)),((-.4,-7.96,1.6),(-.7,-8,.1))]:
                    tube(a,b,.28,dark,6,0)
        group=axis
        tube((6.75,-6.75,.55),(5.2,-5.18,5.6),.24,rust,9)
        group=tr(6.3,1.4,0)@rot(23)
        for j in range(2):
            loft([[(cos(t*pi/6)*r*3,sin(t*pi/6)*r*1.55+j*2.4,z) for t in range(12)]
                  for r,z in ((.78,.05),(1,1.1),(.83,2),(.48,2.9))],sack,.24)
        group=axis
        for j in range(17):
            x=rng.uniform(-8,7)
            y=-8+rng.uniform(-.7,.4)
            tube((x,y,.03),(x+.18,y,rng.uniform(.3,1.24)),(rng.uniform(.34,.85),.25),stone,5)
        post=tr(1.25,0,0)@rot(-24)
        group=post
        box(0,0,7,8,8,2,iron)
        if stage==3:
            drum(9,14,3,iron)
            return
        if stage==4:
            box(0,0,9,7,7,6,shaft)
            short_edges(3.5,3.53,9,15)
            for x in (-2.1,2.1):
                tube((x,-3.5,14),(x,-3.76,14),.4,bare,6)
                mark(x,-3.56,12.9,.85,2.4,oxide)
            drum(15,17,3,iron)
            weld.extend(group@V(p) for p in ((-2,-3.5,10),(3,-3,15)))
            return
        tilt=pivot((0,0,10),-17,'Y') if stage==5 else Matrix.Identity(4)
        for lo,hi,w in [(9,30,7),(30,38 if stage==5 else 50,8.5)]:
            group=tilt@post
            r=w/2
            if lo==30:
                box(0,0,lo-.74,w-.14,w-.14,.83,dark,.06)
            box(0,0,hi-.28,w-.1,w-.1,.28,iron,.04)
            for side in range(4):
                group=tilt@post@rot(side*90)
                y=-r
                paint=(sleeve if side!=1 else shaft) if lo==30 else (shaft if side!=1 else sideplate)
                outer=[(-r,lo),(r,lo),(r,hi),(-r,hi)]
                def plate(points,mat,depth=.025):
                    mesh([(x,y-depth,z) for x,z in points],[tuple(range(len(points)))],mat,0)
                if stage==1 and lo==9 and side==0:
                    from mathutils.geometry import tessellate_polygon
                    rip=[(-2.48,16),(-1.7,19),(-2.15,20.6),(-.55,21.1),(2.4,24),
                         (1.96,21.5),(2.7,20.7),(1.25,18.3),(1.45,16.7),(-.8,17.8)]
                    faces=tessellate_polygon([[V((x,z,0)) for x,z in loop] for loop in (outer,rip)])
                    mesh([(x,y,z) for x,z in outer+rip],faces,paint,0)
                    box(0,1,lo,6.98,1,hi-lo,dark,0)
                    for t,((x,z),(u,v)) in enumerate(zip(rip,rip[1:]+rip[:1])):
                        a,b=(x,y,z),(u,y,v)
                        mesh([a,b,(u,y+.56,v),(x,y+.56,z)],[(0,1,2,3)],iron,0)
                        tube(a,b,.22,scuff,6,0)
                        if t in (0,3,5,7,9):
                            flap=((x+u)*.6,y-1.56,(z+v)*.5+(.84 if z>20 else -1.1))
                            mesh([a,b,flap],[(0,1,2)],scuff,0)
                    for x,z,l in [(-2.8,21.7,3),(-2.34,22.8,1.6),(-1.42,14.6,3.9),(.22,14,2.6)]:
                        plate([(x,z),(x+l,z+2.12),(x+.42,z+1.17)],scuff)
                else:
                    plate(outer,paint,0)
                # Broken strips of exposed metal, flush with the flat faces.
                wear=np.random.default_rng(190+side+lo)
                for sign in (-1,1):
                    edge=sign*(r-.02)
                    last=0
                    for j,z in enumerate(np.linspace(lo,hi,int((hi-lo)*1.32)+1)):
                        width=(1.27 if lo==30 or z<14 else .96)*wear.uniform(.48,1.37)
                        if (j+side+sign*3)%13 in (4,5,6):width*=.23
                        if j:
                            def strip(a,b,mat,d):
                                plate([(edge,last),(edge-sign*a,last),(edge-sign*b,z),(edge,z)],mat,d)
                            if j%13 not in (5,6,7):
                                strip(prev+.42,width+.64,undercoat,.014)
                            strip(prev,width,worn,.026)
                            strip(prev*.47,width*.47,bare if j%5 else iron,.043)
                        prev,last=width,z
                    for z in (lo+.98,hi-1.16):
                        x=sign*(r-1.49)
                        length=min(z-lo,7.35 if sign==1 else 3.65)
                        plate([(x-.55,z),(x-.4,z-length*.44),(x-.17,z-length),
                               (x+.26,z-length*.65),(x+.13,z-length*.39),(x+.58,z)],oxide,.06)
                        tube((x,y,z),(x,y-.23,z),.42,scuff,6,.055)
                if lo==9:
                    plate([(-r,25.4),(r,25.4),(r,26.1),(-r,26.1)],dark,.067)
                    plate([(-r,25.18),(r,25.18),(r,25.42),(-r,25.42)],bare,.069)
                    for j in range(14):
                        x=-r+j*.5
                        plate([(x,lo),(x,lo+wear.uniform(1.8,4.3)),
                               (x+.5,lo+wear.uniform(1,3.7)),(x+.5,lo)],dust,.08)
                    if side==0:
                        box(-.72,y-.16,11.3,3.94,.32,4.22,bare,.09)
                        for u in (-2.06,.62):
                            for z in (12,14.8):
                                tube((u,y-.29,z),(u,y-.54,z),.33,iron,6,.035)
            group=tilt@post
            if lo==9:
                box(3.52,.15,11,.45,4.3,5,bare)
                for z in (11.7,15.4):
                    for y in (-1.35,1.6):tube((3.6,y,z),(4,y,z),.33,iron,6)
            else:
                drum(hi-.42,hi,w*.48,iron)
                if stage!=5:
                    tube((4,0,44),(5.33,0,44),1.17,iron)
                    tube((5,0,44),(5.65,0,44),.67,bare,6)
                    loop=[(5.21+.85*sin(i*pi/14),1.45*sin(2*pi*i/14),44-11*sin(pi*i/14)) for i in range(15)]
                    for a,b in zip(loop,loop[1:]):tube(a,b,.42,dust,8,.03)
            if stage==5:weld.append(group@V((2,-w/2,hi-1)))
        if stage!=5: drum(50,51.75,3.6,iron)

    def project(v):
        return np.array((v.x,9.35-SE*v.y-CE*v.z))
    def head(index):
        nonlocal group
        # Sleeve on the attack strip hides the top of the fixed post.
        if index<0:
            f=-index-1
            yaw,pitch,lift=[(135,0,0),(135,56,5),(135,87,5),(135,87,-10),
                            (135,87,-11.5),(135,23,0)][f]
            group=tr(1.25,0,0)@rot(-24)
            box(0,0,40.6,8.4,8,9,sleeve,.23)
            short_edges(4.2,4.04,40.6,48)
            for x in (-3.3,3.3):
                for z in (41.5,47.2):
                    tube((x,-4,z),(x,-4.3,z),.34,bare,6)
                    mark(x,-4.06,z-.56,1.3,1.74,rust)
            box(0,0,48,8.5,8.1,1.3,iron)
            drum(48,52+max(lift,0),3.7,iron)
        else:
            yaw,pitch,lift=-22.5*index,0,0
        axis=tr(1.25,0,51)@rot(yaw)
        group=axis
        drum(.75,2,2.65,blue)
        box(0,0,1.6,5,5,2.4,iron,.4)
        # Shorter stepped tail behind the broad jackets. Keep the trunnion fixed.
        rise=1.65 if index in (0,1,2,3,4,11,12,13,14,15) else 0
        if index==0:rise=1.12
        if index==11:rise=.18
        # Slide along the rails without moving the ring bearing.
        group=axis@tr(0,-2.2 if index==7 else 0,6.15+rise+lift)@Matrix.Rotation(radians(pitch),4,'X')
        # Hollow front plate. The two copper jackets are open down to the breech.
        from mathutils.geometry import tessellate_polygon
        def ring(x,z,r,n=24):
            return [(x+r*cos(i*2*pi/n),z+r*sin(i*2*pi/n)) for i in range(n)]
        def shell(points,a,b,m):
            n=len(points)
            mesh([(x,y,z) for y in (a,b) for x,z in points],
                 [(i,i+n,(i+1)%n+n,(i+1)%n) for i in range(n)],m,0)
        def face(loops,y,m):
            verts=[(x,y,z) for loop in loops for x,z in loop]
            faces=tessellate_polygon([[V((x,z,0)) for x,z in loop] for loop in loops])
            mesh(verts,[tuple(reversed(f)) for f in faces],m,0)
        holes=[(0,0)]+ring(0,0,3.87,6)
        front=ring(0,0,6.26,48)
        face([front]+[ring(x,z,1.69)[::-1] for x,z in holes],13,endpaint)
        for x,z in holes:
            shell(ring(x,z,1.69)[::-1],-3,13,dark)
            face([ring(x,z,1.77),ring(x,z,1.69)[::-1]],13.03,bare)
        shell(front,-3,13,endpaint)
        # Carbon deposits feather out between the seven open bores.
        chips=np.random.default_rng(344)
        def uneven(x,z,r,spread,n=24):
            return [(x+u*f,z+v*f) for (u,v),f in zip(ring(0,0,1,n),chips.uniform(r-spread,r+spread,n))]
        for x,z in holes:
            face([uneven(x,z,2.01,.21),ring(x,z,1.77)[::-1]],13.018,soot)
        face([front,uneven(0,0,5.96,.25,48)[::-1]],13.046,worn)
        for j in range(48):
            a=j*pi/24
            b=a+pi/24
            for y,sign in ((13,-1),(-3,1)):
                def pt(angle,d):
                    return (6.29*cos(angle),y+sign*d,6.29*sin(angle))
                mesh([pt(a,0),pt(a,chips.uniform(.08,.94)),pt(b,chips.uniform(.12,1.25)),pt(b,0)],
                     [(0,1,2,3)],worn if j%4 else bare,0)
        for a,b,m in [(-2.5,3,copper),(3,4.1,bare),(4.1,10,copper)]:
            if m==copper:
                # Shallow hammer facets, fixed in barrel coordinates.
                hammer=np.random.default_rng(718+int(b))
                verts=[]
                faces=[]
                for row in range(7):
                    for j,(x,z) in enumerate(ring(0,0,6.39,48)):
                        factor=1+hammer.uniform(-.004,.004)
                        verts.append((x*factor,a+(b-a)*row/6,z*factor))
                        if row:
                            u=(row-1)*48+j
                            v=(row-1)*48+(j+1)%48
                            faces.append((u,u+48,v+48,v))
                mesh(verts,faces,m,0)
            else:
                shell(ring(0,0,6.39,48),a,b,m)
            for y in (a,b-.21):
                shell(ring(0,0,6.43,48),y,y+.21,iron)
            if m==copper:
                box(0,(a+b)/2,6.15,1.72,b-a-.4,.58,copper)
                for y in (a+.94,b-.94):drum(6.7,7.05,.43,iron,6,0,y)
                saved=group
                for angle,dy in [(31,1.6),(-48,3.2),(102,2.4),(-8,4)]:
                    group=saved@Matrix.Rotation(radians(angle),4,'Y')
                    z=6.425
                    mesh([(-1,a+dy,z),(.8,a+dy+.74,z),(.18,a+dy+.08,z)],[(0,1,2)],scuff,0)
                group=saved
        rng=np.random.default_rng(940)
        for j in range(23):
            angle=rng.uniform(0,360)
            saved=group
            group=group@Matrix.Rotation(radians(angle),4,'Y')
            y=rng.choice([-4, -2,2.8,4.5,9.3,12.6])
            mark(0,y,6.45 if -3<y<10 else 6.29,1.6,1.42,rust if j%2 else bare,True)
            group=saved
        tube((0,-6.75,0),(0,-3,0),(3.45,6.28),endpaint,36)
        tube((0,-6.9,0),(0,-6.75,0),3.1,iron,28)
        saved=group
        for j in range(6):
            group=saved@Matrix.Rotation(j*pi/3,4,'Y')
            # Abrasion follows the slope of the cone above each rear notch.
            def cone(x,y):
                return (x,y,3.51+(y+6.75)*.755)
            mesh([cone(-1.26,-5.3),cone(-.38,-4.72),cone(.17,-4.98),cone(.78,-4.11),
                  cone(1.12,-5.32)],[(0,1,2,3,4)],bare if j%2 else worn,0)
            box(0,-6.28,2.68,2.9,1.9,1.56,endpaint)
            mesh([(-1.33,-7.1,4.31),(-.6,-6.36,4.31),(.24,-6.84,4.31),(1.27,-6.71,4.31),
                  (1.27,-7.1,4.31)],[(0,1,2,3,4)],worn,0)
            box(0,-7.22,3.39,2.84,.15,.44,bare)
        group=saved
        if index in (-2,-6):
            flash=material('flare',(.19,.64,1.0),.36)
            shader=flash.node_tree.nodes['Principled BSDF']
            shader.inputs['Emission Color'].default_value=(.21,.62,1,1)
            shader.inputs['Emission Strength'].default_value=1.25
            for x,z in holes:
                tube((x,12.2,z),(x,13.18,z),1.12,flash,18)
        group=saved@tr(0,0,1.45 if index in (3,4) else 0)
        box(7.35,5,-2.1,5.6,2.7,1.9,iron)
        box(8.72,6,-2.05,4.8,6.8,4.9,dark,.51)
        box(8.72,6,2.54,4,5.8,.4,dark)
        for y in (4,8):drum(2.9,3.2,.38,bare,6,8.72,y)
        tube((8.72,9,0),(8.72,10,0),1.39,iron)
        end=20 if index in (3,4,11,12,-3,-4,-5) else 16
        tube((8.72,9,0),(8.72,end-1,0),.7,dark)
        tube((8.72,end-1,0),(8.72,end,0),.76,red)
        if index>=0:
            bearing=project(V((1.25,0,51.75)))
            socket=project(axis@V((0,0,.75)))+attachment()
            print('bearing',index,'distance',np.linalg.norm(socket-bearing))
    if k<6:
        foot(0 if k==2 else k)
    if k>=6 or k==2:
        head(-1 if k==2 else 5-k if k<12 else k-12)
    origin=ground(W*col+X,H*row+Y+9.35)
    if weld and STEP in ('render','adjust'):
        with open(OUTFILE+'weld.txt','a') as file:
            for v in weld: print('weld',*np.rint(project(v)).astype(int),k-3,file=file)
    for (m,b),(verts,faces,coords) in pieces.items():
        if STEP=="block": m=stone
        ob=mesh_object(m.name,verts,faces,m,False)
        ob.location=origin
        # Keep material detail local to each rotating part.
        attr=ob.data.attributes.new('plate_coord','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(coords,np.float32).ravel())
        nt=m.node_tree
        if not nt.nodes.get('Local wear'):
            src=nt.nodes.new('ShaderNodeAttribute')
            src.name='Local wear'
            src.attribute_name='plate_coord'
            noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
            nt.links.new(src.outputs['Vector'],noise.inputs['Vector'])
        if b:
            mod=ob.modifiers.new('bevel','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True

ADJUST=[7,10,11,12,19,23,4,5]
if STEP in ('adjust','block','preview','render','pack'):
    from common import *
    from hdpack import Pack,load
if STEP in ('adjust','block','preview','render'):
    sc=reset()
    pre=STEP!='render'
    keys=[0,1,3,5,12,16,20,22] if pre else range(28)
    if STEP=='adjust':keys=ADJUST
    cols=4 if pre else 7
    rows=len(keys)//cols
    if STEP in ('render','adjust'):open(OUTFILE+'weld.txt','w').close()
    for i,k in enumerate(keys):build(k,i%cols,i//cols)
    camera(sc,W*cols,H*rows,4)
    render(sc,NAME+'_'+STEP+'.png',6 if pre and STEP!="adjust" else 12,True)

if STEP in ('render','pack','adjust'):
    sheet=load(OUTFILE+'render.png',vivid=1.08,contrast=1.12,blue=1.36)
    if (STEP=='adjust' or (STEP=='pack' and os.path.isfile(OUTFILE+'adjust.png') and
            os.path.getmtime(OUTFILE+'adjust.png')>os.path.getmtime(OUTFILE+'render.png'))):
        fixes=load(OUTFILE+'adjust.png',vivid=1.08,contrast=1.12,blue=1.36)
        for n,i in enumerate(ADJUST):
            sheet[i//7*368:i//7*368+368,i%7*288:i%7*288+288]=fixes[n//4*368:n//4*368+368,n%4*288:n%4*288+288]
    p=Pack()
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=X
    y-=Y
    rng=np.random.default_rng(44)
    rough=rng.normal(size=x.shape)
    dist=np.hypot(x/26,(y-15)/16)
    earth=np.clip((1-dist+.055*rough+.04*np.sin(x*.72+y*.35))*3.1,0,.87)
    soil=np.clip(np.array([46,88,140])+rough[...,None]*14,0,255)
    for i,k in enumerate(ALL):
        c=sheet[(i//7)*H*4:(i//7+1)*H*4,(i%7)*W*4:(i%7+1)*W*4].copy()
        if i==2:
            c[:,:,:4]//=2
        elif i in (0,1,3,4,5):
            # Short contact shadow, fading down and right over the soil.
            foot=np.hypot((x-1)/11,(y-11-.25*x)/6.5)
            shadow=.42*np.clip((1.22-foot)*4,0,1)
            if i<2:
                shadow=np.maximum(shadow,.33*np.clip(4*(1-np.hypot((x-8)/9,(y-13-.36*(x-8))/5)),0,1))
            dirt=earth if i<2 else 0
            a=(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+(a*dirt*(1-shadow))[...,None]*soil)
            c[...,3]=np.rint(c[...,3]+255*a*(shadow+dirt*(1-shadow)))
        p.add(NAME,44,k[0],i, k[1],c,0,0,(W,H),(X,Y))
    p.save(NAME)
    open(HD+'.fx','w').write(open(OUTFILE+'weld.txt').read())

def check():
    data=open(HD+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,28)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        a=np.frombuffer(data,np.uint8,cw*ch*5,o)
        records[v,w,h,m]=(x,y,a[:4*cw*ch].reshape(ch,cw,4),a[4*cw*ch:].reshape(ch,cw))
    assert len([o for o,h in L.h.items() if B<=o<B+2536 and h==b"TRPS"])==count
    assert set(records)=={frame(*k)[3] for k in ALL+[(404,j) for j in range(9)]}
    for i,k in enumerate(ALL):
        ox,oy,q,key=frame(*k)
        x,y,a,mask=records[key]
        box=bounds(a[:,:,3]>(62 if i==2 else 250))/4+np.tile([x/4-ox,y/4-oy],2)
        diff=box-original_box(k)
        if max(abs(diff))>2: print(k,box,'delta',diff)
    print("Checked",count,"unique sprites, bounds above 2 px listed above")
    canvas=np.full((1596,1596,3),(205,168,116),np.uint8)
    welds=[line.split() for line in open(HD+'.fx')]
    def draw(i,x,y,old=False,red=False,cross=False):
        ox,oy,q,key=frame(*ALL[i])
        if old:
            q=q.repeat(4,0).repeat(4,1)
            x-=ox*4
            y-=oy*4
            dst=canvas[y:y+len(q),x:x+q.shape[1]]
            dst[q>0]=PAL[q[q>0]]
            return
        dx,dy,a,m=records[key]
        l=x+dx-ox*4
        t=y+dy-oy*4
        start=max(0,-l)
        dst=canvas[t:t+len(a),max(0,l):l+a.shape[1]]
        a=a[:len(dst),start:start+dst.shape[1]]
        m=m[:len(dst),start:start+dst.shape[1]]
        rgb=a[:,:,2::-1].astype(int)
        alpha=a[:,:,3:].astype(int)
        if red:
            weights=np.array([2,3,1])
            light=(rgb@weights)[...,None]
            target=np.minimum(alpha,light*PAL[27]//(PAL[10]@weights))
            rgb+=np.trunc((target-rgb)*m[...,None]/255).astype(int)
        dst[:]=np.minimum(255,rgb+dst*(255-alpha)//255)
        if cross:
            for _,u,v,s in welds:
                if int(s)==i-3:
                    r=x+4*int(u)
                    j=y+4*int(v)
                    canvas[j-1:j+2,r-5:r+6]=(255,239,0)
                    canvas[j-5:j+6,r-1:r+2]=(255,239,0)
    for i in range(6):
        for j in range(2):
            draw(i,133+532*(i%3)+j*266,118+182*(i//3)+(38 if i==2 else 0),not j,cross=True)
    for i in range(6):
        for j in range(2):
            draw(6+i,85+266*i+133*j,570,not j)
    for i in range(16):
        for j in range(2):
            draw(12+i,100+399*(i%4)+198*j,700+120*(i//4),not j)
        x=99+199*(i%8)
        y=1180+280*(i//8)
        draw(0,x,y,red=i>=8)
        draw(12+i,x,y,red=i>=8)
    diagonal=np.hstack([canvas[y-166:y-44,x-90:x+90] for y in (1180,1460) for x in (497,1293)])
    K.png(OUTFILE+"diagonal.png",1440,244,diagonal.repeat(2,0).repeat(2,1).tobytes())
    K.png(OUTFILE+'check.png',canvas.shape[1],len(canvas),canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',OUTFILE+'check.png','--out',D+'check.jpg'],check=True)
    canvas=np.full((360,1512,3),(205,168,116),np.uint8)
    for i in range(6):
        draw(0,126+252*i,216)
        draw(i+6,126+252*i,216)
    K.png(OUTFILE+'reload.png',1512,360,canvas.tobytes())
    sand=(205,168,116)
    canvas=np.full((7*360,4*250*2,3),sand,np.uint8)
    for i in range(28):
        for j in (0,1):
            x=125+500*(i%4)+250*j
            y=216+360*(i//4)
            if i>=6:draw(0,x,y,not j)
            draw(i,x,y,not j,cross=True)
    jpg('states',canvas)
    canvas=np.full((6*350,4*240,3),sand,np.uint8)
    for i in range(22):
        x,y=120+240*(i%4),216+350*(i//4)
        draw(1,x,y)
        draw(i+6,x,y)
    K.png(OUTFILE+'damaged.png',960,2100,canvas.tobytes())
    old=open(K.R+'art/prototype/out/queue/'+NAME+'-v3.hds','rb').read()
    assert len(data)<=1.3*len(old)
    current=records
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',old,20+36*i)
        a=np.frombuffer(old,np.uint8,cw*ch*5,o)
        records[v,w,h,m]=(x,y,a[:4*cw*ch].reshape(ch,cw,4),a[4*cw*ch:].reshape(ch,cw))
    assert records.keys()==current.keys()
    # The packer trims transparent pixels. A one-sample change at a
    # silhouette edge can shift the crop without moving the sprite.
    for k in ALL:
        key=frame(*k)[3]
        def crop(record):
            x,y,a,_=record
            return np.array((x,y,x+a.shape[1],y+len(a)))
        delta=crop(current[key])-crop(records[key])
        if np.any(delta):print(k,'crop delta (HD px)',delta)
    print('Replaced',sum(records[k][2].tobytes()!=current[k][2].tobytes() for k in records),'of',count)
    canvas=np.full((2*332,4*212,3),sand,np.uint8)
    for j in (0,1):
        if j:records=current
        # ground_check centres by rectangle. Compose by the original origins first.
        flat=bytearray(struct.pack('<4s4I',b'KHDS',1,4,3,team)+bytes(108))
        for n,(body,top) in enumerate(((0,22),(1,16),(0,20))):
            rgba=np.zeros((284,216,4),np.uint8)
            for idx in (body,top):
                ox,oy,_,key=frame(*ALL[idx])
                dx,dy,px,_=records[key]
                x,y=108+dx-ox*4,166+dy-oy*4
                l,t=max(0,x),max(0,y)
                dst=rgba[t:y+len(px),l:x+px.shape[1]]
                src=px[t-y:t-y+len(dst),l-x:l-x+dst.shape[1]]
                dst[:]=np.clip(src+dst*(1-src[:,:,3:]/255),0,255)
            struct.pack_into('<iiI',flat,44+36*n,216,284,len(flat))
            flat.extend(rgba.tobytes()+bytes(216*284))
        open(OUTFILE+str(j)+'.hds','wb').write(flat)
        for i,t in enumerate((12,16,20,22)):
            x,y=106+212*i,206+332*j
            draw(int(i==2),x,y)
            draw(t,x,y)
    cells=canvas[332:].reshape(332,4,212,3).transpose(1,0,2,3)[:,18:304,6:206]
    big=np.vstack([np.hstack(cells[:2]),np.hstack(cells[2:])]).repeat(4,0).repeat(4,1)
    board=np.full((2288,2480,3),sand,np.uint8)
    board[:,880:]=big
    goal=bitmap(D+'gameview.png')[...,:3]
    board[:1480,:880]=goal[np.arange(1480)*len(goal)//1480][:,np.arange(880)*len(goal)//1480]
    board[1510:2174,16:864]=canvas
    if os.path.exists(OUTFILE+'ground.png'):
        ground=bitmap(OUTFILE+'ground.png')[...,:3]
        pad=np.full((len(ground),2480,3),sand,np.uint8)
        pad[:,405:405+ground.shape[1]]=ground
        board=np.vstack([board,pad])
    jpg('wasteland',board)


def bitmap(path):
    tmp=OUTFILE+'inspect.bmp'
    subprocess.run(['sips','-s','format','bmp',path,'--out',tmp],stdout=subprocess.DEVNULL,check=True)
    d=open(tmp,'rb').read()
    o=struct.unpack_from('<I',d,10)[0]
    w,h,_,bits=struct.unpack_from('<iiHH',d,18)
    a=np.frombuffer(d,np.uint8,offset=o,count=abs(h)*((w*bits+31)//32*4)).reshape(abs(h),-1)[:,:w*(bits//8)].reshape(abs(h),w,-1)
    return (a if h<0 else a[::-1])[...,[2,1,0]+([3] if bits==32 else [])]

def jpg(name,a):
    K.png(OUTFILE+name+'.png',a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',OUTFILE+name+'.png','--out',D+name+'.jpg'],check=True)

if STEP in ('outline','compare'):
    a=bitmap(OUTFILE+('block' if STEP=='outline' else 'preview')+'.png')
    def sample(j,orig):
        cell=np.full((368,288,3),(205,168,116),np.uint8)
        for i in (0,4+j):
            if orig:
                x,y,q,_=frame(*ALL[[0,1,3,5,12,16,20,22][i]])
                q=q.repeat(4,0).repeat(4,1)
                dst=cell[(Y-y)*4:(Y-y)*4+len(q),(X-x)*4:(X-x)*4+q.shape[1]]
                dst[q>0]=PAL[q[q>0]]
            else:
                p=a[i//4*368:i//4*368+368,i%4*288:i%4*288+288]
                cell[:]=np.rint(cell+(p[:,:,:3].astype(float)-cell)*p[:,:,3:]/255)
        return cell[32:332,43:245]
    rows=[]
    for j in range(4):
        o,n=sample(j,True),sample(j,False)
        rows.append(np.hstack([o,((o.astype(int)+n)//2).astype(np.uint8),n]))
    jpg(STEP,np.vstack([np.hstack(rows[:2]),np.hstack(rows[2:])]))
    def lineup():
        row=np.full((480,1440,3),(205,168,116),np.uint8)
        row[90:390,:202]=sample(3,False)
        for name,i,x in [('cannon_tower',3,202),('drillrig',3,430),('mobile_outpost',4,946)]:
            d=open(K.R+'bin/HD/'+name+'.hds','rb').read()
            w,h,o=struct.unpack_from('<iiI',d,44+i*36)
            c=np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4)
            dst=row[240-h//2:240-h//2+h,x:x+w]
            dst[:]=np.clip(c[:,:,2::-1]+dst*(1-c[:,:,3:]/255),0,255)
        goal=bitmap(OUTFILE+'goal.png')[...,:3]
        row[14:243,1240:1366]=goal[::2,40:292:2][:229]
        K.png(OUTFILE+'lineup.png',1440,480,row.tobytes())
    lineup()

if STEP=='check':check()
