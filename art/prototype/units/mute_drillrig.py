"""Evolved stationary oil rig. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'mute_drillrig'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[50]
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


if STEP=='reference':
    pic = np.full((360,330,3),171,np.uint8)
    for i,(t,f) in enumerate([(360,0),(296,0),(424,3),(424,0),(424,1),(424,2),(232,0),(232,1),(232,3)]):
        original(pic,51+i%3*110,59+i//3*120,t,f)
    K.png(DESIGN+'original.png',1320,1440,pic.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from vehicles import place
from math import sin,cos,pi,radians

# Lookup bases + 4*8. The rig faces one way only, deploy ends on the idle image.
TABLES = {424:[0,1,2,3],360:[3],296:[4],232:[5,6,7,8]}
CW,CH,AX,AY = 140,144,58,69
PATH = os.path.join(OUT,NAME+'_')
V = Vector


def build(k):
    phase = min(k,3)
    broken = k==4
    rng = np.random.default_rng(32)
    blue = material('enamel',(.015,.12,.47),.53,.24,.42,9)
    band = material('blue rim',(.028,.18,.62),.5,.28)
    iron = material('gunmetal',(.104,.095,.087),.56,.46,.46)
    steel = material('plate',(.235,.218,.201),.59,.43,.25,10)
    dark = material('soot',(.022,.016,.013),.75)
    rust = material('oxide',(.225,.085,.031),.75,.24,.63,8)
    hide = material('hide',(.164,.078,.038),.91,0,.65,8)
    rope = material('rope',(.32,.175,.076),.86)
    bone = material('teeth',(.49,.39,.26),.82)
    red = material('arrow',(.62,.011,.004),.68,.1)
    oil = material('grease',(.034,.022,.013),.36,.36)
    group = Matrix.Identity(4)
    pieces = {}

    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((m,b),([],[]))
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

    # Pressure vessel, rolled seams, segmented dome and vent.
    drum(30,35,(5,8.25),blue)
    drum(35,58,8.25,blue)
    for z in (38,57.6):
        drum(z,z+1.15,8.65,iron)
        drum(z+.78,z+1.1,8.74,steel)
    drum(58.7,62,(7.9,6.1),steel)
    drum(62,64,(6.1,2.8),steel)
    drum(64,65,2.9,iron)
    drum(65,82,1.13,iron)
    drum(81,82.4,1.39,steel)
    drum(82.4,82.48,.95,dark)
    for i in range(10):
        a = i*pi/5
        drum(58.65,59.55,.62,iron,6,7.65*cos(a),7.65*sin(a))
        tube((8*cos(a),8*sin(a),35),(8.8*cos(a),8.8*sin(a),35),.63,steel,6)
    box(0,-8,32,7,2,4,band)
    for s in (-1,1):
        tube((2*s,-9,34),(2*s,-9.6,34),.75,steel,6)
    for a,c in [((7,0,36),(11,0,36)),((10.4,0,35.8),(13,0,38.4)),((12.7,0,37.6),(12.7,0,44))]:
        tube(a,c,1.46,iron)
    drum(43,44.3,1.75,steel,16,12.7)
    drum(44.3,44.42,1.29,dark,16,12.7)
    # Small puffs above the side vent, drawn by the dock-point loop.
    if k>=5:
        for j in range(k-3):
            x = 12.7 + (k-5)*.74 + j*.71
            z = 46 + (k-5)*2.7 + j*1.55
            drum(z,z+1.8,1.36-.13*j,dark,8,x,-.4*j)
    # Flaking around tank seams. Same local coordinates in every state.
    for i in range(53):
        a = rng.uniform(0,2*pi)
        z = rng.choice([40,56,34])+rng.normal()
        group = Matrix.Rotation(a,4,'Z')
        tube((0,-8.14,z),(0,-8.36,z+.2),rng.uniform(.27,.85),rust if i%3 else steel,5,0)
    group = Matrix.Identity(4)
    if broken:
        for i in range(13):
            tube((-6,-6,43+i*.65),(-6.4,-6.2,43+i*.65),rng.uniform(.8,1.6),dark,6)
    # Central shaft and reciprocating collar, seen between the wrapped braces.
    drum(0,11,5.4,iron)
    drum(10,31,1.9,steel)
    drum(28,32,4,iron)
    h = [12,16,21,17][max(0,k-5)]
    drum(7,h,3.2,rust)
    drum(h,h+2,3.65,iron)
    drum(h+1.5,h+2.2,3.67,steel)
    for y,r,m in [(-4,5,rust),(-7,4.7,iron),(-9,3.6,steel),(-11,3,iron),(-13,2.4,steel)]:
        tube((0,y,6),(0,y-2.1,6),r,m)
    for s in (-1,1):
        # Side foot hinges upward against the tank for transport.
        group = pivot((s*13,0,2),-s*[83,48,21,0][phase],'Y')
        p = [(11,-9),(34,6),(34,10),(11,11)]
        if s<0: p = [(-x,y) for x,y in reversed(p)]
        loft([[(x,y,0) for x,y in p],[(x,y,2+(34-abs(x))*.22) for x,y in p]],rust,.35)
        box(s*14,2,0,2,18,7,blue)
        drum(2,3.4,1.75,iron,8,31*s,7.6)
        drum(3.3,4,1.2,steel,6,31*s,7.6)
        for i in range(16):
            x = rng.uniform(15,30)
            y = rng.uniform(.68*x-15,9)
            z = 2+(34-x)*.22
            tube((s*x,y,z-.35),(s*x,y,z+.08),rng.uniform(.32,1.1),rope if i%3 else oil,5,0)
        group = Matrix.Identity(4)
        # Hide, bindings and curved teeth on the two load-bearing legs.
        def leg(z):
            return V((s*(12-.25*z),-3+.08*z,z))
        tube(leg(2),leg(32),(4.7,3.2),rust,8)
        tube(leg(11),leg(27),(4.7,3.95),hide,10)
        for z in (10,12,13,22,23,27):
            tube(leg(z),leg(z+.78),5.02-.047*(z-10),rope if z!=10 else iron)
        for j in range(1+(s==1)):
            a = leg(22-j*2)+V((j*2-1,-4.3,0))
            c = a+V((s*1.5,-1.5,-4))
            tube(a,c,(1.6,1.18),bone)
            tube(c,c+V((s*2,-1,-2.8)),(1.19,.09),bone)
        x = s*11
        for r,m,w in [(5.8,blue,4),(4.3,band,4.3),(3.2,iron,4.6),(1.7,steel,5.4)]:
            tube((x-w/2,-14,5.7),(x+w/2,-14,5.7),r,m,20)
        box(x,-14,0,4,12,5,blue)
    box(0,0,0,28,18,4,iron)
    if phase<2:
        box(0,0,-3,39,41,6,blue if phase==0 else iron)
        box(0,-21,-4,36,8,6,band if phase==0 else steel)

    # Twin runners and inset arrow. The folded ramp exposes its underside.
    group = pivot((0,-14,3),[-92,-57,-21,0][phase],'X')
    for s in (-1,1):
        box(s*6,-33.5,0,6,40,3.5,steel,.46)
        for y in range(-47,-14,6):
            drum(3.45,3.93,.66,iron,6,s*7.6,y)
        for i in range(15):
            x,y = s*rng.uniform(8,8.7),rng.uniform(-49,-15)
            drum(3.46,3.56,rng.uniform(.27,.64),rust if i%3 else iron,5,x,y)
    box(0,-31.5,.1,6.2,34,3.3,steel)
    arrow = [(-3,-41),(3,-41),(3,-27),(6,-27),(0,-17),(-6,-27),(-3,-27)]
    for z in (3.53,-.17):
        prism(arrow,z,.13,red,.02)
    if broken:
        for y in (-23,-37,-45):
            for i in range(10):
                box(i*1.8-8,y+rng.normal(),3.58,2.2,rng.uniform(1,4),.3,dark)
        box(-2,-33,3.69,4,9,.2,oil)
    for (mat,b), (verts,faces) in pieces.items():
        obj = mesh_object(mat.name,verts,faces,mat,False)
        if b:
            mod = obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals = b*PX,2,True


if STEP in ('preview','render'):
    sc = reset()
    preview = STEP=='preview'
    stages = [0,2,3,4] if preview else range(9)
    for i,k in enumerate(stages):
        place(lambda:build(k),[(radians(-30),ground(CW*i+AX,AY+[-3,3,10,14][min(3,k)]))])
    w = len(stages)*CW
    mesh_object('ground',[(-10,-40,0),(w*PX+20,-40,0),(w*PX+20,20,0),(-10,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 18,transparent=True)
    sys.exit()


def pack():
    sheet = load(PATH+'render.png',vivid=1.15,contrast=1.15,blue=1.35)
    y,x = np.mgrid[:CH*4,:CW*4]/4
    x -= AX
    y -= AY
    rng = np.random.default_rng(50)
    # Churned ochre soil, speckled fringe as in the original deployed state.
    noise = rng.normal(size=x.shape)
    grain = rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    radius = np.hypot(x/47,(y-24)/32)
    earth = np.clip((1-radius+.046*grain+.035*noise)*5,0,1)
    soil = np.clip(np.array([49,94,149])+(noise*8+grain*9+10*np.sin(.5*x+.3*y))[...,None],0,255)
    fade = np.clip(np.minimum.reduce([x+55,74-x,y+65,65-y])/3,0,1)
    for k in range(9):
        c = sheet[:,k*CW*4:(k+1)*CW*4]
        c[:,:,:4] = np.rint(c[:,:,:4]*fade[...,None])
        if k in (3,4):
            a = earth*fade*(1-c[...,3]/255)
            c[...,:3] = np.rint(c[...,:3]+soil*a[...,None])
            c[...,3] = np.rint(c[...,3]+255*a)
        if k>=5:
            # Parent has no attachment index 0, so DockPoint shares its origin.
            window = (abs(x)<4.6)&(y>-5)&(y<10)
            smoke = (x>9)&(x<20)&(y<-10.8)&(y>-36)
            c[smoke,:4] = np.rint(c[smoke,:4]*(.84-.13*(k-5)))
            c[~(window|smoke)] = 0
    pack = Pack()
    for t,seq in TABLES.items():
        assert [d for d in range(16) if BASE+t-32+4*d in L.ptr]==[8]
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            pack.add(NAME,50,t,8,f,sheet,k,0,(CW,CH),(AX,AY))
    pack.save(NAME)


def check():
    data = open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,9)
    records = {}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from('<4I4iI',data,20+i*36)
        px = np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4)
        print(i,'rect',x,y,cw,ch,'team',np.count_nonzero(mask>128))
        records[v,w,h,m] = x,y,px
    used = set()
    def tile(t,f,old=False):
        a = np.full((122,128,3),(211,175,119),np.uint8)
        layers = [(360,0),(232,f)] if t==232 else [(t,f)]
        if old:
            for table,i in layers:
                original(a,54,60,table,i)
        a = a.repeat(4,0).repeat(4,1)
        if old:
            return a
        for table,i in layers:
            ox,oy,_,im = frame(table,i)
            w,h,v = K.raw_hash(L,im)
            key = v,w,h,L.u(im+4)&1
            used.add(key)
            x,y,px = records[key]
            x += (54-ox)*4
            y += (60-oy)*4
            dst = a[y:y+len(px),x:x+px.shape[1]]
            assert dst.shape[:2]==px.shape[:2],(x,y,px.shape)
            dst[:] = np.rint(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
        return a
    def half(a):
        return a.reshape(244,2,256,2,3).mean((1,3)).astype(np.uint8)
    left = np.vstack([np.hstack([tile(t,0,True),tile(t,0)]) for t in (360,296)])
    right = np.vstack([np.hstack([half(tile(424,i,True)),half(tile(424,i))]) for i in range(4)])
    pump = [tile(232,i) for i in range(4)]
    bottom = np.hstack([a[:,24:408] for a in pump])
    assert used==set(records)
    assert np.array_equal(tile(424,3),tile(360,0))
    result = np.vstack([np.hstack([left,right]),bottom])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)


if STEP=='pack':
    pack()
    check()
