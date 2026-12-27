"""Evolved shotgunner. Run reference/check with numpy, preview/idle/aim/run/pack via the Blender queue."""
import os, sys, struct, math, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + "art/design/shotgunner/"
TABLES = dict(idle=(1408, 1), aim=(1472, 5), run=(1536, 6))
MOBD = 0x44
STEP = sys.argv[-1]


def source(l, kind, d, f):
    tab = l.u(l.tab("MOBD")[MOBD] + TABLES[kind][0] + 4*d)
    p = l.u(tab + 4 + 4*f)
    return l.u(p+12), *struct.unpack_from("<ii", l.d, p)


def originals():
    l = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
    pal[0] = (191,161,119)
    return l, pal


if STEP == "reference":
    l, pal = originals()
    out = np.full((12*36,8*44,3), pal[0], np.uint8)
    for d in range(8):
        row = 0
        for kind, (_, count) in TABLES.items():
            frames = []
            for f in range(count):
                im, x, y = source(l, kind, d*2, f)
                w,h,p,*_ = l.sprite(im)
                frames.append((im,x,y,w,h))
                a,b = d*44+22-x,row*36+26-y
                out[b:b+h,a:a+w] = pal[np.frombuffer(p,np.uint8).reshape(h,w)]
                row += 1
            if d==2: print(kind,frames)
    K.png(DESIGN+"original.png",352*4,432*4,out.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

CW, CH, AX, AY = 52, 44, 26, 27
DIRECTIONS = dict(idle=[0,2,4,6], aim=list(range(8)), run=list(range(8)))
TIMES = dict(idle=[0], aim=[0,1,.55,.18], run=[i/6 for i in range(6)])


def compare():
    l,pal = originals()
    data = open(K.R+"bin/HD/shotgunner.hds","rb").read()
    magic,ver,scale,n = struct.unpack_from("<4sIII",data)
    assert (magic,ver,scale)==(b"KHDS",1,4)
    lookup = {}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from("<4I4iI",data,20+36*i)
        lookup[v,w,h,m] = x,y,cw,ch,o
    used = set()
    def pair(kind,d,f):
        image,x,y = source(l,kind,d,f)
        w,h,p,flags,_ = l.sprite(image)
        key = K.raw_hash(l,image)[2],w,h,flags&1
        used.add(key)
        dx,dy,a,b,o = lookup[key]
        rgba = np.frombuffer(data,np.uint8,a*b*4,o).reshape(b,a,4)
        mask = np.frombuffer(data,np.uint8,a*b,o+4*a*b)
        assert (mask>127).sum()>100
        left = np.full((176,192,3),pal[0],np.uint8)
        right = left.copy()
        u,t = 96-4*x,108-4*y
        left[t:t+h*4,u:u+w*4] = pal[np.frombuffer(p,np.uint8).reshape(h,w)].repeat(4,0).repeat(4,1)
        u,t = u+dx,t+dy
        assert u>=0 and t>=0 and u+a<=192 and t+b<=176, (kind,d,f,u,t,a,b)
        right[t:t+b,u:u+a] = np.minimum(255,rgba[:,:,2::-1]+pal[0]*(1-rgba[:,:,3:]/255))
        return np.hstack((left,right))
    for k,(_,count) in TABLES.items():
        for d in range(16):
            for f in range(count): pair(k,d,f)
    assert len(used)==n
    # Eight bearings per action, then two complete sequences in row order.
    pics = [pair(k,d,0) for k in TABLES for d in range(0,16,2)]
    pics += [pair(k,d,f) for d in (4,10) for k,(_,count) in TABLES.items() for f in range(count)]
    # Give north-facing barrels and long diagonal shadows extra clearance.
    rows = []
    for i in range(0,len(pics),4):
        row = np.hstack(pics[i:i+4])
        y = np.where(np.abs(row.astype(int)-pal[0]).max(axis=(1,2))>4)[0]
        rows.append(row[y.min()-3:y.max()+4])
    print([len(r) for r in rows])
    gap = min(6,(1600-sum(map(len,rows)))//len(rows))
    assert gap>=0
    canvas = np.vstack([np.vstack((r,np.full((gap,r.shape[1],3),pal[0],np.uint8))) for r in rows])
    path = K.R+"art/prototype/out/shotgunner_check.png"
    K.png(path,canvas.shape[1],canvas.shape[0],canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,"--out",DESIGN+"check.jpg"],check=True)
    print(n,"verified")


if STEP == "check":
    compare()
    sys.exit()

from common import *
from hdpack import Pack, load
import soldier
import importlib.util

# Reuse the rifleman skinning functions with this sheet's own rest landmarks.
spec = importlib.util.spec_from_file_location("shotgunner_rig", HERE+"/rifleman.py")
rig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rig)
rig.FRONT,rig.SIDE,rig.BACK,rig.FOOT,rig.PPM = 268,786,1276,988,550.
V = Vector
rig.REST["neck"] = V((0,-.119,1.49))
for i,s in enumerate((-1,1)):
    for name,x,y,z in (("sh",112,190 if i else 235,.008),("el",166,344,.02),("wr",223,515,-.01),
                       ("hip",50,495,0),("kn",78,685,-.018),("an",98,924,.012)):
        rig.REST[name,i] = rig.J(268+s*x,y,z)
rig.L_ARM,rig.L_FORE = .32,.30
rig.GLOVE = rig.SKIN = (.272,.215,.093)


def reach(a,c,l1,l2,pole):
    if l1 == rig.L_ARM:
        # Local elbow poles point outwards even at maximum torso twist.
        length = .735 if pole.x>0 else .595
        length = max(length,(c-a).length*1.002)
        elbow,wrist = soldier.ik(a,c,length*.51,length*.49,pole)
        assert (wrist-c).length < .001
        return elbow,wrist
    return soldier.ik(a,c,l1,l2,pole)


rig.ik = reach


def texture():
    im = bpy.data.images.load(DESIGN+"turnaround.png")
    w,h = im.size
    assert (w,h)==(1536,1024)
    a = np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(a)
    rgb = a.reshape(h,w,4)[::-1,:,:3].copy()
    solid = np.ptp(rgb,axis=-1)>.066
    # Extend the nearest interior colours under the sampled edges.
    for _ in range(2):
        solid &= np.roll(solid,1,1)&np.roll(solid,-1,1)
    for _ in range(32):
        for axis,sign in ((1,1),(1,-1),(0,1),(0,-1)):
            new = ~solid & np.roll(solid,sign,axis)
            rgb[new] = np.roll(rgb,sign,axis)[new]
            solid |= new
    blue = rgb[:,:,2]>rgb[:,:,0]*1.2
    rgb[blue] *= (.55,1.14,1.60)
    rgb[~blue] = np.minimum(rgb[~blue] * (.731,.882,.78), (.57,.56,.46))
    rig._S.update(rgb=np.clip(rgb,0,1),mask=solid)


def profile(points,sign=1):
    rows = np.arange(points[0][0],points[-1][0]+1,3)
    r,x0,x1,y0,y1 = np.array(points).T
    if sign<0: x0,x1=-x1,-x0
    return rig.loft(rows,*[np.interp(rows,r,q)/550 for q in (x0,x1,y0-786,y1-786)],m=44,power=2.2)


class Raider(rig.Body):
    def bulb(self,bone,p,r,col):
        v,f = soldier._unit()
        self.add(np.array(v)*r+p,f,[(bone,1)],color=np.tile(col,(len(v),1)),relief=0)

    def point(self,bone,p,delta,r,col,bend=(0,0,0)):
        axis = V(delta).normalized()
        x = axis.orthogonal().normalized()
        y = axis.cross(x)
        rings = []
        for t in (0,.24,.55,.83,1):
            center = V(p)+V(delta)*t+V(bend)*(t*t)
            rings.extend(center+r*(1-.97*t)*(math.cos(q)*x+math.sin(q)*y)
                         for q in np.arange(10)*math.pi/5)
        colors = np.repeat(np.outer([.57,.83,.98,1,.87],col),10,axis=0)
        self.add(np.array(rings),rig.grid_faces(5,10),[(bone,1)],color=colors,relief=0)

    def torso(self):
        v,f = profile([(73,-12,46,784,835),(103,-53,90,714,891),(163,-85,114,695,939),
                       (224,-94,114,682,951),(301,-88,105,682,933),(357,-96,94,684,899),
                       (416,-84,87,691,853),(455,-92,95,686,847),(501,-90,94,690,843),
                       (529,-65,72,698,830)])
        c = rig.paint(v,rig.normals(v,f),0)
        v[:,1] *= .78
        v[:,0] *= .94
        w = rig.smooth(.91,1.15,v[:,2])
        self.add(v,f,[("pel",1-w),("chest",w)],color=c,relief=.018)

    def head(self):
        v,f = profile([(75,-12,8,640,670),(87,-44,34,615,708),(120,-63,56,594,728),
                       (151,-64,54,582,728),(181,-54,40,591,704),(207,-39,30,577,683),
                       (224,-13,14,582,627)])
        c = rig.sample(268+550*v[:,0],988-550*v[:,2])
        v[:,1] += .062
        v[:,0] += .025
        self.add(v,f,[("head",1)],color=c,relief=.018)
        self.bulb("chest",(0,-.117,1.47),(.113,.135,.126),(.47,.39,.21))
        self.bulb("head",(.073,-.29,1.53),(.06,.046,.068),(.568,.434,.29))
        self.bulb("head",(-.032,-.295,1.534),(.034,.016,.014),(.13,.09,.06))
        for x,y,z,r in [(-.061,-.22,1.627,.032),(.051,-.16,1.61,.037),(.086,-.24,1.56,.026)]:
            self.bulb("head",(x+.025,y,z),(r,r,r),(.53,.454,.21))

    def leg(self,i):
        v,f = profile([(452,4,83,702,841),(510,3,100,693,855),(595,18,106,685,838),
                       (671,37,116,698,807),(700,47,108,736,817),(758,52,119,744,826),
                       (818,69,118,760,818),(889,77,122,754,810),(928,76,119,757,815),
                       (956,67,134,693,837),(982,63,143,672,834)],2*i-1)
        for j in (-1,0,1):
            self.point(("foot",i),((2*i-1)*.18+.044*j,-.142,.047),
                       (.021*j,-.102,.009),.031,(.62,.48,.31),(0,0,-.043))
        z = v[:,2]
        hip = rig.smooth(.82,.97,z)
        shin = 1-rig.smooth(.49,.59,z)
        foot = 1-rig.smooth(.09,.17,z)
        self.add(v,f,[("pel",hip),(("thigh",i),(1-hip)*(1-shin)),(("shin",i),shin*(1-foot)),
                      (("foot",i),foot)],side=1-rig.smooth(.75,.86,z))

    def arm(self,i):
        s = 2*i-1
        a,b,c = [rig.REST[k,i] for k in ("sh","el","wr")]
        rings = []
        ts = np.linspace(-.48,2.12,48)
        for t in ts:
            u = (b-a if t<1 else c-b).normalized()
            x = u.cross(V((0,1,0))).normalized()
            y = u.cross(x)
            p = a.lerp(b,t) if t<1 else b.lerp(c,t-1)
            r = np.interp(t,[-.48,-.32,0,.45,.78,1,1.31,1.83,1.9,2.12],
                          [.015,.057,.076,.064,.059,.046,.055,.035,.046,.041])
            if i:
                r *= np.interp(t,[-.48,0,1,1.4,1.9,2.12],[1,1.41,1.5,1.88,1.49,1.27])
            rings.extend(p+float(r)*(x*math.cos(q)+y*math.sin(q)) for q in np.arange(24)*math.pi/12)
        v,f = np.array(rings),rig.grid_faces(len(ts),24)
        t = np.repeat(ts,24)
        col = rig.sample(268+s*np.maximum(.21,abs(v[:,0]))*550,988-v[:,2]*550)
        col[col[:,0]<col[:,2]] = (.56,.51,.29)
        if i:
            for u,r in ((1.24,.038),(1.4,.03),(1.51,.022)):
                p = b.lerp(c,u-1)+V((.085,-.026,0))
                self.bulb(("fore",i),p,(r,r,r),(.55,.45,.23))
        w = rig.smooth(.81,1.19,t)
        self.add(v,f,[(("arm",i),1-w),(("fore",i),w)],color=col,relief=.006)

    def gear(self):
        # The mantle and its three hooked spurs move with the high shoulder.
        self.bulb("chest",(.17,.014,1.518),(.146,.16,.144),(.169,.143,.135))
        rng = np.random.default_rng(44)
        for j in range(36):
            angle = j*2.4
            x,y = math.cos(angle),math.sin(angle)
            z = rng.uniform(1.49,1.612)
            self.point("chest",(.17+.083*x,.014+.096*y,z),
                       (.094*x,.109*y,-rng.uniform(.12,.229)),.054,
                       np.array((.26,.228,.217))*rng.uniform(.65,1.2))
        for j in range(3):
            self.point("chest",(.124+.075*j,.07-.063*j,1.607-.035*j),
                       (.028,.035,.29-.047*j),.055-.005*j,(.607,.519,.381),
                       (.108,.087,-.089))
        for j in range(5):
            for dz,col in ((0,(.45,.19,.103)),(.025,(.78,.56,.27))):
                self.bulb("chest",(-.065+.033*j,-.14,1.136+.033*j+dz),
                          (.014,.025,.033 if not dz else .012),col)


def shotgun():
    wood,steel,wrap,dark = (.117,.041,.019),(.047,.044,.041),(.13,.084,.049),(.018,.014,.013)
    yield "box",(0,-.15,.016),(.029,.155,.046),wood
    yield "box",(0,-.29,.005),(.034,.035,.066),wood
    yield "box",(0,-.327,.005),(.035,.009,.066),dark
    for y in (-.24,-.126):
        yield "box",(0,y,.016),(.034,.016,.051),wrap
    yield "box",(0,.057,.038),(.047,.099,.049),steel
    yield "box",(0,.272,.03),(.045,.12,.035),wood
    for s in (-1,1):
        yield "tube",(s*.026,.346,.069),(.026,.278),steel
        yield "tube",(s*.026,.626,.069),(.021,.004),dark
    for y in (.195,.373,.60):
        yield "box",(0,y,.069),(.054,.014,.029),wrap if y<.4 else dark


def pose(kind,t):
    p = soldier.pose(kind,t)
    if kind=="idle":
        p.update(gdir=V((.69,-.55,-.76)),gun=V((-.15,-.22,.26)))
    if kind=="run":
        p.update(gdir=V((.72,-.53,-.66)),lean=.22)
        for foot in p["feet"]: foot.y *= 1.19
    if kind=="aim":
        p.update(gdir=V((0,-1,.12*t)),lean=.145-.12*t)
    return p


def sheet(kind):
    return os.path.join(OUT,"shotgunner_"+kind+".png")


def pack_frames():
    pack = Pack()
    for kind,(off,count) in TABLES.items():
        img = load(sheet(kind),blue=1.45)
        for d in range(16):
            for f in range(count):
                src = source(pack.L,kind,d,f)
                col,row = next((i,j) for i,b in enumerate(DIRECTIONS[kind]) for j in range(len(TIMES[kind]))
                               if source(pack.L,kind,2*b,j)==src)
                pack.add(kind,MOBD,off+4*d,DIRECTIONS[kind][col],f,img,col,row,(CW,CH),(AX,AY))
    pack.save("shotgunner")


def render_action(action):
    rig._B.clear()
    sc = reset()
    short_shadows()
    texture()
    rig._B.append(Raider())
    rig.gun_parts,rig.base_pose = shotgun,pose
    if action=="preview":
        rows = [("idle",0,[0,2,4]),("aim",0,[1,2,5]),("run",0,[2,3,6])]
    else:
        rows = [(action,t,DIRECTIONS[action]) for t in TIMES[action]]
    body = rig.body()
    skull = np.concatenate([idx for name,idx,w in body.w if name=="head"])
    rest_x = body.V[skull,0].copy()
    for j,(kind,t,dirs) in enumerate(rows):
        body.V[skull,0] = rest_x + (.065 if kind=="aim" else 0)
        for i,d in enumerate(dirs):
            rig.soldier(kind,t,math.pi-d*math.pi/4,ground(i*CW+AX,j*CH+AY+2),scale=METER*.798)
    mesh_object("sand",[(-20,-80,0),(80,-80,0),(80,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(rows[0][2])*CW,len(rows)*CH,4)
    render(sc,os.path.basename(sheet(action)),10 if action=="preview" else 28,transparent=True)

if STEP=="all":
    for action in TABLES:
        render_action(action)
    pack_frames()
elif STEP=="pack":
    pack_frames()
else:
    render_action(STEP)
