"""Evolved mobile derrick. Blender: block, preview, finish. NumPy: original, check, gallery."""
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
    coverage, missed = [], []
    for i in range(32):
        v,w,h,m,x,y,a,b,o = struct.unpack_from("<4I4iI",data,20+36*i)
        rgba = np.frombuffer(data,np.uint8,a*b*4,o).reshape(b,a,4)
        mask = np.frombuffer(data,np.uint8,a*b,o+4*a*b).reshape(b,a)
        assert ((mask>128)&(rgba[:,:,3]>240)).sum()>1500
        solid = rgba[:,:,3]>242
        blue = (rgba[:,:,0].astype(int)>rgba[:,:,2]*1.65) & (rgba[:,:,0]>48) & solid
        coverage.append((mask[solid]>128).mean())
        missed.append((mask[blue]<128).mean())
        sprites[v,w,h,m] = x,y,rgba
    print("mask range",min(coverage),max(coverage),"max unmasked blue",max(missed))
    def key(obj):
        w,h,v = K.raw_hash(L,obj)
        return v,w,h,L.u(obj+4)&1
    for d in range(16):
        for table,count in ((704,1),(832,2)):
            seq = L.u(L.tab("MOBD")[39]+table+4*d)
            assert all(seq+4+4*f in L.ptr for f in range(count))
            assert seq+4+4*count not in L.ptr
        assert frame(L,704,d,0)==frame(L,832,d,0)
        for f in range(2):
            assert key(frame(L,832,d,f)[2]) in sprites
        # Compare solid outlines in origin coordinates, ignoring moving treads and the shadow.
        ends = []
        for f in range(2):
            ox,oy,obj = frame(L,832,d,f)
            dx,dy,p = sprites[key(obj)]
            yy,xx = np.where(p[...,3]>242)
            ends.append((xx.min()+dx-4*ox,yy.min()+dy-4*oy,xx.max()+dx-4*ox,yy.max()+dy-4*oy))
        assert np.max(np.abs(np.subtract(*ends)))<=4,(d,ends)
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


def gallery():
    L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    sand = (195,159,114)
    def read(path,w,h):
        bmp = BASE+"temp.bmp"
        subprocess.run(["sips","-z",str(h),str(w),"-s","format","bmp",path,"--out",bmp],
                       check=True,stdout=subprocess.DEVNULL)
        b = open(bmp,"rb").read()
        a = np.frombuffer(b,np.uint8,w*h*3,54).reshape(h,w,3)[:,:,::-1]
        return a if struct.unpack_from("<i",b,22)[0]<0 else a[::-1]

    def save(name,a):
        path = BASE+name+".png"
        K.png(path,a.shape[1],len(a),a.tobytes())
        subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                        "--out",DESIGN+name+".jpg"],check=True,stdout=subprocess.DEVNULL)

    def cells(path):
        data = open(path,"rb").read() if path else None
        result = []
        for d in range(0,16,2):
            x,y,obj = frame(L,704,d,0)
            tile = np.full((320,392,3),sand,np.uint8)
            x,y = 158-4*x,150-4*y
            if data:
                dx,dy,w,h,o = struct.unpack_from("<4iI",data,36+72*d)
                p = np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
                x,y = x+dx,y+dy
                tile[y:y+h,x:x+w] = (p[:,:,2::-1]+(1-p[:,:,3:]/255)*sand).clip(0,255)
            else:
                w,h,px,*_ = L.sprite(obj)
                a = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
                tile[y:y+4*h,x:x+4*w] = np.where(a[...,None]>0,pal[a],sand)
            result.append(tile)
        return result

    old = BASE+"pass1.hds"
    if not os.path.exists(old):
        old = K.R+"art/prototype/out/queue/"+NAME+"-v1.hds"
    sets = [cells(path) for path in (None,old,K.R+"bin/HD/"+NAME+".hds")]
    rows = np.vstack([np.hstack(r) for r in sets]).reshape(480,2,1568,2,3).mean((1,3)).astype(np.uint8)
    a = np.full((1120,1568,3),sand,np.uint8)
    a[:640,64:720] = read(DESIGN+"gameview.png",960,640)[:,:656]
    a[:640,784:] = np.vstack([np.hstack([sets[-1][i] for i in pair]) for pair in ((3,2),(0,4))])
    a[640:] = rows
    save("wasteland",a)
    save("comparison",np.hstack([read(DESIGN+n+".jpg",800,800) for n in ("pass1","check")]))


if __name__ == "__main__" and STEP=="gallery":
    gallery()
    sys.exit()


if __name__ == "__main__" and STEP in ("original","check"):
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


Y = V((0,1,0))
BLOCK = STEP == "block"


def weathered(base, name, stops, stretch=(1,1,1), stain=None):
    """Use local coordinates so chips follow each bevel through all headings."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = base.copy()
    mat.name = name
    nodes = mat.node_tree.nodes
    noise = next(n for n in nodes if n.type == 'TEX_NOISE')
    coords = nodes.new("ShaderNodeTexCoord")
    link = mat.node_tree.links.new
    scale = nodes.new("ShaderNodeVectorMath")
    scale.operation = 'MULTIPLY'
    scale.inputs[1].default_value = stretch
    link(coords.outputs["Object"], scale.inputs[0])
    link(scale.outputs[0], noise.inputs["Vector"])
    # Bias the stain towards the tower foot or the rolled joint of the lid.
    if stain:
        dist = nodes.new("ShaderNodeVectorMath")
        dist.operation = 'DISTANCE'
        dist.inputs[1].default_value = (.5,.49,1.)
        link(coords.outputs["Generated"], dist.inputs[0])
        height = nodes.new("ShaderNodeSeparateXYZ")
        link(coords.outputs["Generated"], height.inputs[0])
        mix = nodes.new("ShaderNodeMath")
        mix.operation = 'MULTIPLY_ADD'
        link(dist.outputs["Value"] if stain=="oil" else height.outputs["Z"], mix.inputs[0])
        mix.inputs[1].default_value = .86 if stain=="oil" else .42
        link(noise.outputs[0], mix.inputs[2])
        link(mix.outputs[0], next(n for n in nodes if n.type=='VALTORGB').inputs[0])
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 3
    ramp = next(n for n in nodes if n.type == 'VALTORGB').color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i, (t, color) in enumerate(stops):
        e = ramp.elements.new(t) if i else ramp.elements[0]
        e.position, e.color = t, (*color, 1)
    return mat


class Rig:
    """Use after reset(). Pass this builder to trunks, tower, kettle and ramp.
    Positions are in original pixels. z is the deck for supports and ramp,
    and the base of the barrel for kettle. Call finish() once per assembly group.
    """
    def __init__(self):
        self.groups = {}
        self.grey = material("block",(.28,)*3)
        cobalt = (.007,.056,.255)
        self.blue = material("paint",cobalt,.65,.24,.48,8,.19)
        self.steel = material("steel",(.199,.19,.177),.72,.46,.38)
        self.iron = material("iron",(.209,.196,.175),.7,.32)
        self.dark = material("tank",(.159,.142,.121),.72,.26)
        rust,chip = (.155,.051,.016),(.034,.032,.03)
        self.worn = weathered(self.blue,"chipped",[(.29,chip),(.37,(.21,.071,.022)),(.407,rust),(.43,(.109,.091,.071)),(.45,cobalt),(.68,(.024,.094,.355))],(1,1,.48))
        self.oxide = weathered(self.iron,"oxide",[(.33,rust),(.38,rust),(.43,chip),(.54,(.196,.176,.151)),(.68,(.29,.273,.242))])
        self.dust = weathered(self.iron,"road dust",[(.31,chip),(.47,(.194,.161,.124)),(.59,(.298,.234,.168)),(.67,(.32,.23,.13))])
        self.deck = weathered(self.steel,"patched sheet",[(.44,chip),(.53,(.073,.064,.055)),(.59,(.134,.123,.107)),(.71,(.172,.169,.162)),(.93,(.20,.194,.181))],(.61,.61,1),"oil")
        self.lid = weathered(self.steel,"dirty silver",[(.44,chip),(.56,(.079,.062,.048)),(.69,(.157,.151,.141)),(.97,(.219,.217,.21))],stain="rim")
        self.tire = material("tyre",(.142,.12,.099),.88)
        self.wood = material("split ash",(.156,.094,.056),.87,0,.53,3,.26)
        self.rope = material("hemp",(.44,.295,.17),.88,0,.52,10,.26)
        self.bone = material("bone",(.59,.445,.284),.8,0,.35)
        self.pale = weathered(self.steel,"galvanised",[(.26,chip),(.32,(.14,.097,.063)),(.395,(.295,.276,.253)),(.6,(.353,.334,.303))],(1,1,.55))
        self.red = weathered(self.iron,"red ochre",[(.29,chip),(.35,(.208,.185,.156)),(.38,(.244,.217,.184)),(.397,(.31,.06,.038)),(.62,(.48,.051,.025))],(.9,1,.72))
        self.rust = material("rust",rust)
        self.cut = material("end grain",(.152,.099,.062),.89,0,.36)

        # Dust scatters light on recessed faces. Keep the brightest faces unchanged.
        for m in (self.lid,self.deck,self.iron,self.steel,self.pale,self.wood,self.dust,self.oxide,self.tire,self.dark):
            nodes = m.node_tree.nodes
            next(n for n in nodes if n.type == 'GAMMA').inputs["Gamma"].default_value = .85
            next(n for n in nodes if n.type == 'AMBIENT_OCCLUSION').inputs["Distance"].default_value = .16
            bsdf = nodes["Principled BSDF"]
            bsdf.inputs["Metallic"].default_value = .2 if m in (self.deck,self.steel,self.pale,self.iron,self.oxide) else .04
        # The tank is a single large plate. Keep pigment variation fixed in local space.
        # Each drive phase reuses this material. Build its colour stops only once.
        self.blue = weathered(self.blue,"streaked paint",[
            (.26,chip),(.306,rust),(.324,(.12,.068,.039)),
            (.367,(.002,.013,.067)),(.50,cobalt),(.619,(.019,.109,.421))],(1.85,1.85,1.05))

    def mesh(self,m):
        return self.groups.setdefault(self.grey if BLOCK else m,Mesh())

    def box(self,m,p,size,R=None):
        a = V(size)*.5
        g = self.mesh(m)
        g.box(-a,a,0)
        if R is not None:
            g.v[-1][:] = g.v[-1] @ np.array(R).T
        g.v[-1] += np.array(p)

    def tube(self,m,pts,r,n=16):
        self.mesh(m).tube(pts,r,0,n)

    def rod(self,m,p,q,r,n=16):
        self.tube(m,[p,q],r,n)

    def plate(self,m,points,z,h):
        n = len(points)
        self.mesh(m).add([(x,y,t) for t in (z,z+h) for x,y in points],
            [tuple(reversed(range(n))),tuple(range(n,2*n))]+
            [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],0)

    def finish(self):
        for m,g in self.groups.items():
            obj = mesh_object(m.name,np.concatenate(g.v)*PX,g.f,m,False)
            bevel = obj.modifiers.new("worn edges","BEVEL")
            bevel.width, bevel.segments = .017, 2
            bevel.limit_method = 'ANGLE'
            if m in (self.blue,self.steel,self.pale,self.lid):
                obj.data.materials.append(self.worn if m == self.blue else self.oxide)
                bevel.material = 1


def log(g,p,q,r):
    g.rod(g.wood,p,q,r,15)
    if BLOCK:
        return
    rng = np.random.default_rng(int(100+p.x*3+p.y))
    for j in range(15):
        a = math.tau*j/15
        u = X*math.cos(a)+Y*math.sin(a)
        t = rng.uniform(.04,.59)
        v = p.lerp(q,t)+u*r
        w = p.lerp(q,min(.99,t+rng.uniform(.21,.69)))+u*r
        g.tube(g.dark if j%3 else g.cut,[v,(v+w)/2+X*.13,w],[.03,.23,.045],5)
    g.rod(g.cut,q,q+.14*Z,r*.96)
    g.rod(g.wood,q+.14*Z,q+.19*Z,r*.62)
    g.rod(g.dark,q+.2*Z,q+.2*Z+r*X,.14,5)


def trunks(g,z):
    for s in (-1,1):
        p = V((s*13,15,z))
        log(g,p,p+14*Z,3.05)
        if not BLOCK:
            g.box(g.oxide,p+Z,(7,7,1.7))
            for t in (-1,1):
                q = p+t*3.1*X
                g.box(g.iron,q+2*Z,(.75,4,4))
                g.rod(g.steel,q+3*Z,q+3*Z+t*.85*X,1,8)


def tower(g,z):
    for s in (-1,1):
        for t in (-1,1):
            p,q = V((s*4.9,t*4.9,z)),V((s*2.45,t*2.45,z+22))
            log(g,p,q,2.15)
            if BLOCK:
                continue
            g.box(g.oxide,p+Z,(6,6,1.8))
            for k in (-1,1):
                v = p+2.25*k*X+2.2*t*Y
                g.rod(g.steel,v+1.8*Z,v+2.48*Z,.58,6)
            v = p+2.15*s*X+4.6*Z
            g.box(g.oxide,v,(.52,1.8,4.5),Matrix.Rotation(-s*.105,3,'Y'))
            for h in (9,9.8,10.6):
                v = p.lerp(q,h/22)
                g.rod(g.rope,v,v+.74*Z,2.42)
            a = q+V((1.45*s,1.45*t,0))
            g.tube(g.bone,[a-3*Z,a,a+V((1.55*s,1.55*t,1.55)),a+V((1.55*s,1.55*t,2.5))],[1.25,1.4,1.97,1.45])
    if BLOCK:
        return
    for h in (17.2,18.3,19.5):
        pts = [V((5.4*math.cos(a),5.4*math.sin(a),z+h+.42*math.sin(2*a+h))) for a in np.linspace(0,math.tau,33)]
        g.tube(g.rope,pts,.68,8)
    for h,r,m in [(0,1.2,g.dark),(3,1.7,g.steel),(6,2,g.iron),(14,2.5,g.oxide),(20,3,g.dark)]:
        g.rod(m,(0,0,z+h),(0,0,z+h+5),r)
    for i in range(-4,5):
        g.rod(g.steel if abs(i)==4 else g.iron,(i*.7,0,z+10),(i*.7+.6,0,z+10),3.1 if abs(i)==4 else 2.55)


def kettle(g,z):
    g.tube(g.blue,[(0,0,z+h) for h in (0,1,3,5,15)],[4,6.1,7.55,8,8],40)
    g.tube(g.lid,[(0,0,z+h) for h in (14,15,16.7,18,18.7,19)],[7.3,7.2,6.25,4.5,2.9,.9],40)
    if BLOCK:
        return
    g.rod(g.worn,(0,0,z+13.75),(0,0,z+15.25),8.16,40)
    g.rod(g.oxide,(0,0,z-.35),(0,0,z+.6),4.85,32)
    for j in range(13):
        a = j*math.tau/13
        u = X*math.cos(a)+Y*math.sin(a)
        p = u*7.8+Z*(z+15.2)
        g.rod(g.oxide if j%4 else g.rust,p,p+.23*Z,.4,6)
        if j in (2,5,9,10):
            v = 8.06*u+Z*(z+14.2)
            g.tube(g.oxide,[v+.95*Z,v,v-1.5*Z],[.32,.77,.18],7)
    for j in range(6):
        R = Matrix.Rotation(j*math.tau/6,3,'Z')
        u = R@X
        g.rod(g.worn,7.96*u+Z*(z+4.6),7.96*u+Z*(z+14.3),.34,6)
        if j in (1,4):
            g.box(g.oxide,u*8+Z*(z+9),(.44,4.5,3.2),R)
            for s in (-1,1):
                p = u*8.2+R@Y*s*1.5+Z*(z+9)
                g.rod(g.steel,p,p+.3*u,.38,6)
    for a,h,w in [(.4,5,2),(1.9,13,1.6),(3.2,6,2.1),(5.2,13.6,2.3),(4.1,5.4,1.3)]:
        R = Matrix.Rotation(a,3,'Z')
        p = R@X*7.99+Z*(z+h)
        g.box(g.oxide,p,(.14,w,1.22),R)
        g.box(g.rust,p+R@Y*.54+.68*Z,(.16,.73,.85),R)


def ramp(g,z):
    for s in (-1,1):
        pts = [(.12,0),(10.9,0),(10.9,30),(3.1,30),(3.1,25),(.12,25)]
        arrow = [(.16,1.5),(2.55,1.5),(2.55,15),(7,14),(.16,23.6)]
        for shape,m,y,h in [(pts,g.pale,-16.45,1.65),(arrow,g.red,-18.1,.12)]:
            if BLOCK and m==g.red:
                continue
            g.plate(m,shape,0,h)
            v = g.mesh(m).v[-1]
            v[:] = [(s*x,y-depth,z+a) for x,a,depth in v]
            if s<0:
                faces = g.mesh(m).f
                for i in range(-len(shape)-2,0):
                    faces[i] = faces[i][::-1]
        if BLOCK:
            continue
        g.box(g.oxide,(10.6*s,-17.25,z+15),(.62,2,30))
        g.box(g.iron,(9*s,-18.4,z+1.7),(2.6,1,3.5))
        g.rod(g.steel,(9*s,-18.8,z+2),(9*s,-19.45,z+2),.73,6)
        g.tube(g.blue,[(s*x,y,z+h) for x,y,h in [(12,-21,0),(13,-21,3),(13,-18,6),(12,-17,11),(11,-17,14),(9,-17,14)]],.86)
        g.rod(g.oxide,(11*s,-17,z+14),(12.35*s,-17,z+14),1.1)
        for x,h in [(9,27),(3.9,24),(8,4),(1.7,6)]:
            g.box(g.oxide,(x*s,-18.24,z+h),(1.05,.08,1.54))


def build(f):
    g = Rig()
    z = 14
    for s in (-1,1):
        for y in (-19.5,-6.5,6.5,19.5):
            c = V((12*s,y,5.25))
            g.rod(g.tire,c-3.55*X,c+3.55*X,4.91,32)
            if BLOCK:
                continue
            for i in range(18):
                R = Matrix.Rotation(math.tau*(i+f*.5)/18,3,'X')
                g.box(g.dust if i%4==1 else g.dark,c+R@Z*4.98,(6.93,1.31,.53),R)
            for r,h,m in [(4.1,3.68,g.dust),(3.32,3.84,g.dark),(2.75,4,g.oxide),(1.84,4.19,g.iron),(1,4.42,g.steel)]:
                g.rod(m,c+X*s*3.44,c+X*s*h,r,24)
            for i in range(5):
                p = c+4*X*s+Matrix.Rotation(i*math.tau/5+f*.52,3,'X')@Z*2.22
                g.rod(g.steel,p,p+.31*X*s,.38,6)
    g.box(g.dark,(0,0,7.5),(20,47,6))
    hull = [(-11,-26),(11,-26),(15,-21),(16,16),(7,26),(-7,26),(-16,16),(-15,-21)]
    g.plate(g.blue,hull,z-4,4 if BLOCK else 2.57)
    if not BLOCK:
        g.plate(g.worn,hull,z-1.45,1.5)
        g.plate(g.iron,[(x*.89,y*.92) for x,y in hull],z,.25)
        for s in (-1,1):
            for a,b,l,r in [(-23.6,-13,9,13),(-12.8,-1,13,13.45),(-.8,12,13.45,13.8),(12.2,17,13.8,12),(17.2,23.5,12,5.8)]:
                pts = [(.1,a),(l,a),(r,b),(.1,b)]
                g.plate(g.deck,[(x*s,y) for x,y in pts[::s]],z+.23,.34)
                for x,y in [(l-1,a+1),(r-1,b-1)]:
                    g.rod(g.iron,(x*s,y,z+.55),(x*s,y,z+.87),.42,8)
            for y in (-18,1,12):
                g.box(g.oxide,(s*(15.6+y*.027),y,12),(1,3.5,3.8))
            for y in (-16,-3,9,19):
                p = V((s*(14 if y<15 else 10),y,14.1))
                g.rod(g.oxide,p,p+.16*Z,.85,7)
                g.rod(g.rust,p+Y*.7,p+Y*.7+.19*Z,.49,6)
            for y in (-11,8):
                g.box(g.worn,(s*(15.6+y*.027),y,12.8),(.45,6,2.3))
        for x,y,r in [(0,1,3.7),(2,-2,2),(-1,-4,1.4),(-.6,-6,.73)]:
            g.rod(g.dark,(x,y,14.57),(x,y,14.61),r,9)
    trunks(g,z)
    tower(g,z)
    kettle(g,z+24)
    ramp(g,z)
    g.finish()


def draw(preview):
    sc = reset()
    dirs = [0,4,8,6,12] if preview else range(16)
    rows = 1 if preview else 2
    for f in range(rows):
        place(lambda: build(f),[(math.pi-d*math.pi/8,ground(i*CW+AX,f*CH+AY+12.5)) for i,d in enumerate(dirs)])
    if not BLOCK:
        mesh_object("ground",[(-20,-60,0),(220,-60,0),(220,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,CH*rows,4)
    name = NAME+("_block.png" if BLOCK else "_preview.png" if preview else "_sheet.png")
    render(sc,name,5 if preview else 10,True)
    if BLOCK:
        pixels = load(os.path.join(OUT,name),1,1)
        L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
        pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
        tiles = []
        for i,d in enumerate(dirs):
            x,y,obj = frame(L,704,d,0)
            w,h,px,*_ = L.sprite(obj)
            a = np.frombuffer(px,np.uint8).reshape(h,w)
            bg = np.full((CH,CW,3),190)
            bg[AY-y:AY-y+h,AX-x:AX-x+w] = np.where(a[...,None]>0,pal[a],190)
            orig = bg.repeat(4,0).repeat(4,1)
            p = pixels[:,i*CW*4:(i+1)*CW*4]
            over = orig*(1-p[:,:,3:4]/510.)+p[:,:,2::-1]*.5
            tiles.append(np.hstack([q[40:320,36:316] for q in (orig,over)]))
        a = np.vstack(tiles).astype(np.uint8)
        K.png(BASE+"outline.png",560,1400,a.tobytes())
        subprocess.run(["sips","-s","format","jpeg",BASE+"outline.png","--out",DESIGN+"outline.jpg"],check=True)


if __name__ == "__main__" and STEP in ("block","preview","render","finish"):
    draw(STEP in ("block","preview"))
if __name__ == "__main__" and STEP in ("pack","finish"):
    p = Pack()
    pixels = load(BASE+"sheet.png",vivid=1.15,contrast=1.15)
    for table,count in ((832,2),(704,1)):
        for d in range(16):
            for f in range(count):
                p.add(NAME,39,table+4*d,d,f,pixels,d,f,(CW,CH),(AX,AY))
    p.save(NAME)
    import bob; bob.restore(NAME)    # the second picture stands higher
