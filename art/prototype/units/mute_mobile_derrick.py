"""Evolved mobile derrick. Steps: original, preview, render, pack, check."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "mute_mobile_derrick"
DESIGN = K.R + "art/design/" + NAME + "/"
BASE = K.R + "art/prototype/out/" + NAME + "_"
STEP = sys.argv[-1]


def frame(L, t, d, f):
    seq = L.u(L.tab("MOBD")[39] + t + 4*d)
    a = L.u(seq + 4 + 4*f)
    return (*struct.unpack_from("<ii", L.d, a), L.u(a+12))


def original():
    L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
    canvas = np.full((8*320, 4*320, 3), (193,157,110), np.uint8)
    for i in range(32):
        d, f = i%16, i//16
        ox, oy, obj = frame(L,832,d,f)
        w,h,px,fl,p = L.sprite(obj)
        if not f:
            print(d,ox,oy,w,h,p,fl)
        y,x = (i//4)*320+168-4*oy,(i%4)*320+144-4*ox
        ids = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        dst = canvas[y:y+4*h,x:x+4*w]
        dst[ids!=0] = pal[ids[ids!=0]]
    K.png(DESIGN+"original.png",1280,2560,canvas.tobytes())


def check():
    L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
    data = open(K.R+"bin/HD/"+NAME+".hds","rb").read()
    assert struct.unpack_from("<4sIII",data) == (b"KHDS",1,4,32)
    sprites = {}
    for i in range(32):
        v,w,h,m,x,y,a,b,o = struct.unpack_from("<4I4iI",data,20+36*i)
        rgba = np.frombuffer(data,np.uint8,a*b*4,o).reshape(b,a,4)
        mask = np.frombuffer(data,np.uint8,a*b,o+4*a*b).reshape(b,a)
        assert ((mask>128)&(rgba[:,:,3]>240)).sum()>1500
        sprites[v,w,h,m] = x,y,rgba
    def key(obj):
        w,h,v = K.raw_hash(L,obj)
        return v,w,h,L.u(obj+4)&1
    for d in range(16):
        assert frame(L,704,d,0)==frame(L,832,d,0)
        for f in range(2):
            assert key(frame(L,832,d,f)[2]) in sprites
    canvas = np.full((1600,1600,3),(198,161,112),np.uint8)
    pairs = [(d,f) for d in range(16) for f in range(2 if d in (4,6) else 1)]
    widths = []
    for d,f in pairs:
        obj = frame(L,832,d,f)[2]
        widths.append(4*L.sprite(obj)[0]+sprites[key(obj)][2].shape[1])
    for i,(d,f) in enumerate(pairs):
        ox,oy,obj = frame(L,832,d,f)
        w,h,px,_,_ = L.sprite(obj)
        ids = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        if i%3 == 0:
            gap = (1600-sum(widths[i:i+3]))//6
            assert gap >= 0
            start = gap//2
        origin = start+4*ox
        x = origin-4*ox
        y = [134,410,667,931,1189,1450][i//3]-4*oy
        dst = canvas[y:y+h*4,x:x+w*4]
        dst[ids!=0] = pal[ids[ids!=0]]
        dx,dy,rgba = sprites[key(obj)]
        origin += 4*w+gap-dx
        x = origin-4*ox+dx
        start = x+rgba.shape[1]+gap
        y += dy
        h,w = rgba.shape[:2]
        assert x>=0 and y>=0 and x+w<=1600 and y+h<=1600,(d,x,y,w,h)
        dst = canvas[y:y+h,x:x+w]
        dst[:] = rgba[:,:,2::-1]+dst*(1-rgba[:,:,3:]/255.)
    K.png(BASE+"check.png",1600,1600,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","95",BASE+"check.png","--out",DESIGN+"check.jpg"], check=True)


if STEP in ("original","check"):
    if STEP == "original":
        original()
    else:
        check()
    sys.exit()

from common import *
from hdpack import Pack, load
from vehicles import Mesh, place

CW, CH, AX, AY = 108, 96, 43, 46
V = Vector
Z = V((0,0,1))
X = V((1,0,0))


def build(f):
    # Profile scale: 10 sheet pixels per original pixel. Four axles from plan.
    groups = {}
    def finish(label, rgb, metal=.25, wear=.46):
        return material(label, rgb, .61, metal, wear, 16, .23)
    blue = finish("cobalt", (.016,.11,.39))
    rim = finish("edge paint", (.046,.235,.62))
    iron = finish("plate", (.255,.245,.235))
    bolt = finish("steel", (.42,.40,.36),.48)
    dark = finish("oily steel", (.066,.054,.047))
    rust = finish("oxide", (.275,.114,.056))
    hide = finish("rawhide", (.52,.32,.145),0)
    bone = finish("horn", (.66,.49,.29),0)
    red = finish("tow", (.58,.027,.014))
    tire = finish("rubber", (.047,.041,.038),0)
    dust = finish("dust", (.085,.071,.059),0)
    def group(m):
        return groups.setdefault(m,Mesh())

    def box(m, p, dims, rot=None):
        a = V(dims)*.5
        mesh = group(m)
        mesh.box(-a,a,0)
        v = mesh.v[-1]
        if rot is not None:
            v[:] = v @ np.array(rot).T
        v += np.array(p)

    def tube(m, pts, r, n=12):
        group(m).tube(pts,r,0,n)

    def rod(m,p,q,r,n=16):
        tube(m,[p,q],r,n)

    def disk(m,x,y,z,h,r,n=24):
        rod(m,(x,y,z),(x,y,z+h),r,n)

    # Wheels, inset hubs and individual moving tread blocks.
    for s in (-1,1):
        for y in (-18.6,-7,7,18.6):
            c = V((s*12,y,5.25))
            rod(tire,c-3.5*X,c+3.5*X,4.98,32)
            for j in range(16):
                a = math.tau*(j+.5*f)/16
                rot = Matrix.Rotation(a,3,'X')
                box(dust if j%4==0 else tire,c+rot@(Z*5),(6.85,1.55,.55),rot)
            for off,r,m in [(3.55,3.52,dust),(3.73,2.8,iron),(3.9,2.1,dark),(4.1,1.13,bolt)]:
                rod(m,c+s*3.3*X,c+s*off*X,r)
            for j in range(5):
                b = c+Matrix.Rotation(j*math.tau/5+.54*f,3,'X')@(Z*2.35)
                rod(bolt,b+s*3.7*X,b+s*4*X,.34,6)
    box(dark,(0,0,7),(21,48,7))
    z = .7*f
    box(blue,(0,0,11.6+z),(32,50,4))
    box(rim,(0,0,13.4+z),(32.3,50.1,.8))
    for s in (-1,1):
        box(blue,(0,24*s,9+z),(20,2,4))
        for y in (-14,0,14):
            box(iron,(6.65*s,y,13.9+z),(13.2,13.85,.55))
            for t in (-1,1):
                disk(dark,12*s,y+6*t,14+z,.35,.44,8)
    rng = np.random.default_rng(19)
    for s in (-1,1):
        for j in range(16):
            box(rust if rng.integers(2) else iron,(s*rng.uniform(14.4,15.8),rng.uniform(-24,24),13.8+z),
                (rng.uniform(.35,1),rng.uniform(.45,2.2),.12),Matrix.Rotation(rng.uniform(-.6,.6),3,'Z'))
    # Oil beneath the drill.
    for j in range(19):
        disk(dark,rng.normal(0,2),rng.normal(1,2),14.15+z,.05,rng.uniform(.4,1.6),9)

    # Three inclined girders with riveted repairs and lashed horn tips.
    for x,y in [(0,19),(-15,-9),(15,-9)]:
        foot = V((x,y,14+z))
        out = V((x,y,0)).normalized()
        top = V((0,1,40+z))+out*5.8
        up = (top-foot).normalized()
        side = Z.cross(out)
        face = side.cross(up)
        R = Matrix((face,side,up)).transposed()
        box(dark,foot+Z,(8,8,2))
        box(rust,(foot+top)/2,(6.1,7,(top-foot).length+1),R)
        for sign in (-1,1):
            disk(bolt,x+3*sign,y,15.8+z,.85,.72,6)
        patch = foot.lerp(top,.48)+face*3.1
        box(iron,patch,(.5,5.7,7),R)
        for a in (-1,1):
            for b in (-1,1):
                q = patch+side*(a*2)+up*(b*2.65)
                rod(bolt,q,q+face*.55,.48,6)
        q = top+face*3
        tube(bone,[q-4*up,q,q+Z*2,q+Z*4-out*1.7],[.9,1.55,1,.08])
        for j in range(3):
            q = top-up*(2.2+j*.85)
            tube(hide,[q+face*a+side*b for a,b in [(4,0),(3.3,3.65),(-3.3,3.65),(-3.3,-3.65),(3.3,-3.65),(4,0)]],.53,8)

    # Blue hydraulic head and bolted cap.
    for start,end,r,m in [(29,34,1.7,dark),(32,35,3.4,iron),(35,41,5.6,blue),
                          (40,42,7,dark),(41,50,7.35,blue),(50,51,7.5,iron)]:
        disk(m,0,1,start+z,end-start,r,36)
    for j in range(8):
        a = j*math.pi/4
        disk(bolt,6*math.cos(a),1+6*math.sin(a),51+z,.85,.86,6)
    for j in range(24):
        a = rng.uniform(0,math.tau)
        box(iron if j%3 else rust,(7.29*math.cos(a),1+7.29*math.sin(a),rng.choice([42,49])+z+rng.uniform(-.55,.55)),
            (.17,rng.uniform(.4,1.75),rng.uniform(.4,1.15)),Matrix.Rotation(a,3,'Z'))

    for s in (-1,1):
        box(iron,(s*5,-18,28+z),(9.6,1.65,30))
        box(bolt,(s*9.5,-17.25,28+z),(1,2.6,30))
    box(red,(0,-20,21+z),(10,2.6,16))
    for s in (-1,1):
        rod(dark,(s*3.3,-21,16+z),(s*3.3,-21.8,16+z),.88,6)
    tube(red,[(x,y,17+z) for x,y in [(-2.7,-21),(-2.7,-26),(-1.6,-28),(1.6,-28),(2.7,-26),(2.7,-21)]],1.08)
    disk(rust,12,17,14+z,15,2.25)
    disk(iron,12,17,28+z,1.35,2.52)
    disk(dark,12,17,29.35+z,.05,1.97)
    for m,g in groups.items():
        obj = mesh_object(m.name,np.concatenate(g.v)*PX,g.f,m,False)
        bevel = obj.modifiers.new("worn edges","BEVEL")
        bevel.width, bevel.segments = .028, 2
        bevel.limit_method = 'ANGLE'


def draw(preview):
    sc = reset()
    dirs = [0,4,6,11] if preview else range(16)
    rows = 1 if preview else 2
    for f in range(rows):
        place(lambda: build(f),[(math.pi-d*math.pi/8,ground(i*CW+AX,f*CH+AY+12.5)) for i,d in enumerate(dirs)])
    mesh_object("ground",[(-20,-60,0),(220,-60,0),(220,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,CH*rows,4)
    render(sc,NAME+("_preview.png" if preview else "_sheet.png"),5 if preview else 14,True)


if STEP in ("preview","render"):
    draw(STEP=="preview")
elif STEP == "pack":
    target = K.R+"bin/HD/"+NAME+".hds"
    if os.path.exists(target) and os.path.getmtime(target) > max(os.path.getmtime(BASE+"sheet.png"), os.path.getmtime(__file__)):
        print("Pack already up to date")
        sys.exit()
    p = Pack()
    pixels = load(BASE+"sheet.png",vivid=1.15,contrast=1.15)
    for table,count in ((832,2),(704,1)):
        for d in range(16):
            for f in range(count):
                p.add(NAME,39,table+4*d,d,f,pixels,d,f,(CW,CH),(AX,AY))
    p.save(NAME)
