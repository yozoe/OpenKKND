"""Mekanik. Run reference and check with Blender Python, preview and finish with queued Blender."""
import os, sys, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + "art/design/mekanik/"
MOBD = 0x29
L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
base = L.tab("MOBD")[MOBD]
palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1],np.uint8)
palette[0] = (203,169,117)

def frames(offset):
    a = L.u(base+offset)+4
    result = []
    while a in L.ptr:
        ptr = L.u(a)
        result.append((*struct.unpack_from("<ii",L.d,ptr),L.u(ptr+12)))
        a += 4
    return result

def old(frame):
    x,y,image = frame
    w,h,pixels,_,_ = L.sprite(image)
    return palette[np.frombuffer(pixels,np.uint8).reshape(h,w)]

if sys.argv[-1]=="reference":
    canvas = np.full((7*36,8*32,3),palette[0],np.uint8)
    for off in (960,1088):
        print(off, [len(frames(off+4*i)) for i in range(16)])
        for i in range(0,16,2):
            seq = frames(off+4*i)
            print(i,len(seq),[(x,y,*L.sprite(im)[:2]) for x,y,im in seq])
            for j,fr in enumerate(seq):
                x,y,_=fr
                pic=old(fr)
                u,v=16+i*16-x,26+36*(j+(off==1088))-y
                canvas[v:v+len(pic),u:u+pic.shape[1]]=pic
    K.png(DESIGN+"original.png",1024,1008,canvas.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

def check():
    import subprocess
    b=open(K.R+"bin/HD/mekanik.hds","rb").read()
    magic,version,scale,count,team=struct.unpack_from("<4s4I",b)
    assert (magic,version,scale,count)==(b"KHDS",1,4,52)
    index={}
    for i in range(count):
        entry=struct.unpack_from("<4I4iI",b,20+i*36)
        index[entry[:4]]=entry[4:]
    canvas=np.full((8*184,7*226,3),palette[0],np.uint8)
    coverage=[]
    for row in range(7):
        for slot in range(16):
            frame=frames((1088 if row else 960)+4*slot)[max(0,row-1)]
            ox,oy,im=frame
            w,h,key=K.raw_hash(L,im)
            x,y,cw,ch,data=index[key,w,h,L.u(im+4)&1]
            if slot%2:
                continue
            pix=np.frombuffer(b,np.uint8,cw*ch*4,data).reshape(ch,cw,4)
            mask=np.frombuffer(b,np.uint8,cw*ch,data+cw*ch*4).reshape(ch,cw)
            opaque=pix[:,:,3]>240
            coverage.append((mask[opaque]>127).mean())
            rgb=pix[:,:,2::-1]+palette[0]*(1.-pix[:,:,3:]/255)
            sx=row*226+41-4*ox
            sy=slot//2*184+107-4*oy
            canvas[sy:sy+h*4,sx:sx+w*4]=old(frame).repeat(4,0).repeat(4,1)
            sx+=100+x
            sy+=y
            assert sx>=0 and sy>=0 and sx+cw<=1582 and sy+ch<=1472, (sx,sy,cw,ch)
            canvas[sy:sy+ch,sx:sx+cw]=np.clip(rgb,0,255)
    print("team coverage",min(coverage),max(coverage))
    tmp=K.R+"art/prototype/out/mekanik_check.png"
    K.png(tmp,1582,1472,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",tmp,"--out",DESIGN+"check.jpg"],check=True)

if sys.argv[-1]=="check":
    check()
    sys.exit()

from common import *
from rifleman import grid_faces, coloured_mesh, cloth_material
from soldier import Part, ik
from hdpack import Pack, load

V = Vector
def rx(a): return Matrix.Rotation(a,3,"X")
def ry(a): return Matrix.Rotation(a,3,"Y")
def rz(a): return Matrix.Rotation(a,3,"Z")
skin=(.225,.244,.081)
bone=(.43,.337,.182)
spot=(.245,.133,.048)
blue=(.014,.089,.37)
navy=(.015,.046,.139)
aqua=(.082,.44,.48)
pants=(.072,.059,.053)
hide=(.092,.039,.015)
rust=(.27,.093,.027)
iron=(.103,.101,.099)
dark=(.018,.014,.012)
yellow=(.435,.201,.006)

class Figure:
    def __init__(self):
        self.parts = {}
        self.random = np.random.default_rng(41)

    def piece(self,c,box=False):
        return self.parts.setdefault((c,box),Part())

    def ball(self,c,p,r,R=None):
        self.piece(c).ball(p,r,R)

    def box(self,c,p,r,R):
        self.piece(c,True).box(p,r,R)

    def rings(self,c,p,R,rows,fray=0):
        part=self.piece(c)
        start=len(part.v)
        for j,(z,w,h) in enumerate(rows):
            for i in range(20):
                a=i*math.pi/10
                k=1+.027*math.sin(7*a+j*.6)
                dz=fray*math.sin(9*a) if j==0 else 0
                part.v.append(p+R@V((k*w*math.cos(a),k*h*math.sin(a),z+dz)))
        part.f.extend(tuple(start+i for i in face) for face in grid_faces(len(rows),20))

    def limb(self,c,a,b,profile,fray=0):
        R=(b-a).to_track_quat("Z","Y").to_matrix()
        self.rings(c,a,R,[(t*(b-a).length,r,r) for t,r in profile],fray)

    def emit(self,W):
        for (color,box),part in self.parts.items():
            v=np.asarray(part.v)
            colors=np.array(color)*self.random.uniform(.69,1.26,(len(v),1))
            obj=coloured_mesh("mekanik",v,part.f,colors,cloth_material("scrap" if box else "cloth",
                               .54 if box else .83,.28 if box else 0),W,not box)
            if box:
                bevel=obj.modifiers.new("worn edges","BEVEL")
                bevel.width=.009
                bevel.segments=2

def build(d,f,pos):
    m=Figure()
    run=f>=0
    swing=math.cos(f*math.pi/3) if run else 0
    pelvis=V((0,0,.86+.045*math.cos(f*2*math.pi/3) if run else .937))
    C=rz(.24*swing)@rx(.29 if run else .055)
    T=lambda x,y,z: pelvis+C@V((x,y,z))
    m.ball(pants,pelvis,(.188,.146,.132))
    # Shirt and hump from the side profile, narrowing at the turquoise sash.
    m.rings(blue,pelvis,C,[(.11,.207,.157),(.24,.181,.15),(.42,.24,.197),
                           (.54,.261,.222),(.66,.224,.172),(.71,.15,.136)],.029)
    m.ball(blue,T(0,.106,.526),(.253,.225,.30),C@rx(.23))
    # Torn fabric exposing the darker underlayer along the crest.
    for x,y,z,r in [(-.098,.214,.762,.04),(-.132,.182,.758,.023),(.13,.267,.64,.033)]:
        m.ball(navy,T(x,y,z),(r,.022,r*.7),C@rx(.6))
    for j in range(3):
        m.ball(aqua,T(0,0,.182+j*.031),(.209,.177,.035),C@ry(.09-j*.08))
    m.ball(aqua,T(0,.175,.21),(.045,.034,.061))
    for sign in (-1,1):
        m.box(aqua,T(.04*sign,.175,.122),(.032,.012,.103),C@ry(-sign*.19))
    m.rings(hide,pelvis,C,[(.055,.206,.168),(.16,.215,.177)])
    for j in range(2):
        x=.052+.059*j
        m.box(iron,T(x,-.179,.08),(.013,.013,.097),C@ry(-.12))
        m.ball(iron,T(x+.01,-.179,.166),(.029,.018,.029))
        m.ball(dark,T(x+.01,-.19,.178),.016)
        m.ball(bone,T(-x,-.174,.042),(.015,.018,.084))
        m.ball(bone,T(-x,-.174,-.021),.024)
    m.box(hide,T(-.204,0,.094),(.045,.078,.067),C)
    m.ball(hide,T(.215,0,.045),(.079,.099,.103),C)
    for j in range(11):
        t=j*.52
        root=T(.215+.067*math.cos(t),.087*math.sin(t),.088)
        tip=root+C@V((.036*math.cos(t),.028*math.sin(t),-.139-.024*math.sin(7*t)))
        m.limb(spot if j%2 else (.158,.09,.043),root,tip,[(0,.032),(.6,.029),(1,.004)])

    # Project the face ahead of the shoulders and tilt it up under the brim.
    neck=T(0,-.214,.608)
    H=rx(-.41)
    head=lambda x,y,z: neck+H@V((x,y,z))
    m.ball(skin,T(0,-.157,.554),(.128,.19,.137),C)
    m.ball(skin,head(0,0,.056),(.143,.141,.171),H)
    m.ball(skin,head(-.01,-.083,-.025),(.112,.098,.101),H)
    m.ball(spot,head(.103,-.096,-.02),(.065,.064,.102),H)
    for x,y,z in [(.139,-.14,.004),(.118,-.139,-.063),(.157,-.109,-.034)]:
        m.ball(skin,head(x,y,z),.021)
    m.ball(dark,head(-.008,-.176,-.035),(.073,.012,.018),H@ry(.11))
    for x in (-.026,.002):
        m.box(bone,head(x,-.189,-.035),(.01,.009,.015),H)
    m.ball(spot,head(0,-.187,.005),(.035,.046,.03),H)
    m.ball(dark,head(0,0,.074),(.157,.15,.028),H)
    m.ball(yellow,head(0,0,.146),(.167,.177,.148),H)
    m.ball(yellow,head(0,-.018,.149),(.192,.213,.021),H)
    m.ball(yellow,head(0,.004,.16),(.027,.183,.151),H)
    for s in (-1,1):
        m.ball(skin,head(.158*s,-.023,.009+s*.029),(.061,.032,.052),H@ry(-.56*s))
        m.ball(spot,head(.174*s,-.045,.015+s*.029),(.034,.018,.029),H)
        m.ball(dark,head(.075*s,-.155,.069),(.081,.041,.08),H)
        m.ball((.114,.325,.304),head(.075*s,-.183,.069),(.061,.028,.06),H)
        m.ball((.41,.55,.441),head(.075*s-.018,-.206,.091),.014)
        m.ball(iron,head(.161*s,-.016,.181),.021)
        m.ball(rust,head(.122*s,.098,.199),(.023,.019,.012),H)
        shoulder=T(s*.236,0,.508-.052*s)
        if run:
            hand=pelvis+V((s*.324,-.12-s*.43*swing,.113+.16*swing**2+.042*s*swing))
        else:
            hand=T(-.443,-.189,.694) if s<0 else T(.168,-.155,.204)
        elbow,hand=ik(shoulder,hand,.321,.332 if s<0 else .353,C@V((s*.86,.39,-.87)))
        if not run and s<0:
            elbow=T(-.425,-.123,.327)
            hand=T(-.449,-.134,.68)
        m.ball(blue,shoulder,(.112,.127,.13),C)
        m.limb(blue,elbow,shoulder,[(.39,.104),(.63,.111),(1,.116)],.031)
        if s<0:
            # The hammer is the end of the prosthesis. Its socket follows the elbow.
            m.limb(iron,shoulder,elbow,[(0,.063),(.51,.073),(1,.06)])
            m.limb(rust,shoulder,elbow,[(.65,.08),(.9,.08)])
            m.ball(dark,elbow,.083)
            m.ball(iron,elbow+V((-.06,0,0)),.047)
            axis=(hand-elbow).normalized()
            across=axis.cross(V((1,0,0))).normalized()
            A=Matrix((across,axis.cross(across),axis)).transposed()
            def tool(z): return hand+A@V((0,0,z))
            m.limb(iron,elbow,tool(.094),[(0,.048),(.8,.051),(1,.043)])
            for k in (-1,1):
                offset=A@V((k*.054,0,0))
                m.limb(dark,elbow+offset,hand+offset,[(0,.021),(1,.021)])
            for z in (-.242,-.064,.018):
                m.limb(rust,tool(z),tool(z+.044),[(0,.077),(1,.076)])
            m.box(iron,tool(.131),(.084,.148,.081),A)
            for k in (-1,1):
                m.box((.155,.149,.142),tool(.131)+A@V((0,k*.139,0)),(.088,.022,.083),A)
            m.ball(rust,tool(.131)+A@V((-.079,.062,.047)),(.01,.045,.022),A)
        else:
            m.limb(skin,shoulder,elbow,[(0,.064),(.66,.053),(1,.038)])
            m.ball(skin,elbow,.046)
            m.limb(skin,elbow,hand,[(0,.04),(.25,.051),(.9,.03),(1,.035)])
            m.ball(spot,elbow.lerp(hand,.34)+V((.037,0,.008)),.019)
            m.ball(skin,hand,(.051,.043,.055))
            for j in range(4):
                a=hand+V((.019*j-.035,-.021,-.015))
                m.limb(skin,a,a+V((-.045,-.018,-.084+.009*j)),[(0,.015),(1,.009)])
        hip=pelvis+V((s*.099,s*.035*swing,0))
        if run:
            ph=(f+(3 if s>0 else 0))%6
            y,lift,pitch=[(-.48,.13,.14),(-.184,0,0),(.186,.025,.19),
                          (.49,.204,.98),(.32,.385,1.19),(-.135,.208,.61)][ph]
            ankle=V((s*.09,y,.092+lift))
        else:
            pitch=0
            ankle=V((s*.166,-s*.041,.091))
        knee,ankle=ik(hip,ankle,.437,.438,V((s*.14,-1,.06)))
        m.limb(pants,knee,hip,[(-.027,.091),(.12,.084),(.48,.093),(.85,.102),(1.1,.09)],.019)
        if s<0:
            m.limb(aqua,knee,hip,[(.28,.098),(.32,.10),(.45,.098)])
        m.ball(skin,knee,.067)
        m.limb(skin,knee,ankle,[(0,.063),(.21,.069),(.33,.071),(.72,.039),(1.05,.043)])
        F=rz(s*.12)@rx(pitch)
        foot=lambda y,z: ankle+F@V((0,y,z))
        m.ball(hide,foot(-.061,-.077),(.071,.158,.018),F)
        m.ball(skin,foot(-.065,-.041),(.065,.15,.05),F)
        for j in (-1,0,1):
            m.ball(bone,foot(-.201,-.061)+F@V((.036*j,0,0)),(.018,.046,.021),F)
        for y in (-.036,-.135):
            m.ball((.145,.074,.034),foot(y,-.036),(.069,.021,.051),F)
    W=Matrix.Translation(pos)@Matrix.Rotation(math.pi-d*math.pi/4,4,"Z")@Matrix.Scale(METER*.87,4)
    m.emit(W)

CW,CH,AX,AY=48,48,18,27
def draw(kind,dirs,times,samples):
    sc=reset()
    short_shadows()
    w,h=CW*len(dirs),CH*len(times)
    for row,f in enumerate(times):
        for col,d in enumerate(dirs):
            # The original mirrors the side gait, including the tool arm.
            build(d,(f+3)%6 if f>=0 and d in (1,2,3) else f,ground(col*CW+AX,row*CH+AY+3.5))
    x,y=w*PX+20,-h*PX/SE-20
    mesh_object("ground",[(-20,y,0),(x,y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,"mekanik_"+kind+".png",samples,transparent=True)

if sys.argv[-1]=="preview":
    draw("preview",[0,2,3,4],[-1,0,2],8)

if sys.argv[-1] in ("full","finish"):
    draw("full",range(8),range(-1,6),24)

if sys.argv[-1] in ("pack","finish"):
    pack=Pack()
    sheet=load(OUT+"/mekanik_full.png")
    for kind,off,dirs,n in [("idle",960,range(0,8,2),1),("run",1088,range(8),6)]:
        for d in dirs:
            assert len(frames(off+d*8))==n
            for f in range(n):
                pack.add(kind,MOBD,off+d*8,d,f,sheet,d,f+(kind=="run"),(CW,CH),(AX,AY))
    pack.save("mekanik")
    check()
