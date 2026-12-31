"""Evolved stationary oil rig. Run reference/check with NumPy.
Run block, preview or finish through the Blender queue. Pack reuses the last full render.
For a deployment-only revision, deploy reuses the unchanged cells of
out/mute_drillrig_pass1.png (the saved full sheet), if available.
"""
import os, sys, struct, subprocess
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

PATH = K.R+'art/prototype/out/'+NAME+'_'

def save(name,a):
    path = PATH+name+'.png'
    K.png(path,a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',DESIGN+name+'.jpg'],check=True)


def check():
    data = open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,9)
    records = {}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from('<4I4iI',data,20+i*36)
        px = np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4)
        b,g,r,alpha = np.moveaxis(px,-1,0)
        cobalt = (b>1.5*r)&(b>1.2*g)&(b>48)&(alpha>242)
        assert (mask.reshape(ch,cw)[cobalt]>128).all()
        print(i,'rect',x,y,cw,ch,'team',np.count_nonzero(mask>128))
        records[v,w,h,m] = x,y,px
    used = set()
    def tile(t,f,old=False,source=records):
        a = np.full((122,128,3),(211,175,119),np.uint8)
        layers = [(360,0),(232,f)] if t==232 else [(t,f)]
        if old:
            for table,i in layers:
                original(a,54,60,table,i)
        a = a.repeat(4,0).repeat(4,1)
        if old:
            return a
        a = np.pad(a,((0,32),(8,16),(0,0)),mode="edge")
        for table,i in layers:
            ox,oy,_,im = frame(table,i)
            w,h,v = K.raw_hash(L,im)
            key = v,w,h,L.u(im+4)&1
            used.add(key)
            x,y,px = source[key]
            x += (54-ox)*4+8
            y += (60-oy)*4
            dst = a[y:y+len(px),x:x+px.shape[1]]
            assert dst.shape[:2]==px.shape[:2],(x,y,px.shape)
            dst[:] = np.rint(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
        return a[:488,8:520]
    def half(a):
        return a.reshape(244,2,256,2,3).mean((1,3)).astype(np.uint8)
    left = np.vstack([np.hstack([tile(t,0,True),tile(t,0)]) for t in (360,296)])
    right = np.vstack([np.hstack([half(tile(424,i,True)),half(tile(424,i))]) for i in range(4)])
    pump = [tile(232,i) for i in range(4)]
    bottom = np.hstack([a[:,24:408] for a in pump])
    assert used==set(records)
    assert np.array_equal(tile(424,3),tile(360,0))
    result = np.vstack([np.hstack([left,right]),bottom])
    save('check',result)
    before = {}
    old_path = PATH+'pass1.hds'
    if not os.path.exists(old_path):
        old_path = K.R+'art/prototype/out/queue/'+NAME+'-v1.hds'
    if not os.path.exists(old_path):
        return
    old = open(old_path,'rb').read()
    for i in range(9):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from('<4I4iI',old,20+i*36)
        before[v,w,h,m] = x,y,np.frombuffer(old,np.uint8,cw*ch*4,o).reshape(ch,cw,4)

    def read(name,w,h):
        bmp = PATH+'compare.bmp'
        subprocess.run(['sips','-z',str(h),str(w),'-s','format','bmp',DESIGN+name,'--out',bmp],
                       check=True,stdout=subprocess.DEVNULL)
        b = open(bmp,'rb').read()
        a = np.frombuffer(b,np.uint8,w*h*3,54).reshape(h,w,3)[:,:,::-1]
        return a if struct.unpack_from('<i',b,22)[0]<0 else a[::-1]

    previous = os.path.relpath(PATH+'pass1.jpg',DESIGN) if os.path.exists(PATH+'pass1.jpg') else 'before.jpg'
    save('comparison',np.hstack([read(n,768,732) for n in (previous,'check.jpg')]))
    states = [(424,i) for i in range(4)]+[(296,0)]+[(232,i) for i in (0,2,3)]
    rows = [np.hstack([half(tile(t,f,src is None,src))[:,24:232] for t,f in states])
            for src in (None,before,records)]
    top = np.vstack([np.hstack([tile(*states[i])[:,20:436] for i in pair]) for pair in ((3,4),(0,2))])
    drawing = np.pad(read('gameview.png',1248,832)[:,:832],((72,72),(0,0),(0,0)),mode='edge')
    save('wasteland',np.vstack([np.hstack([drawing,top]),*rows]))


if STEP=='check':
    check()
    sys.exit()

from common import *
from hdpack import Pack, load
from vehicles import place
from math import sin,cos,pi,radians

# Lookup bases + 4*8. The rig faces one way only, deploy ends on the idle image.
TABLES = {424:[0,1,2,3],360:[3],296:[4],232:[5,6,7,8]}
CW,CH,AX,AY = 140,144,58,69

V = Vector


from units import mute_mobile_derrick as mobile


# MOBD 50, slot 8. Measurements in original pixels from the shared origin:
# spindle y -57/-46/-40/-40, vessel x -9..7, base y -7 when deployed.
# Ramp tips (-37,47), (-19,54), valve (-8,22), feet (-28,2), (43,21).
# No wheels, gun or rotating attachment. The third brace recedes behind the tower.
BLOCK = STEP == 'block'
X,Y,Z = mobile.X,mobile.Y,mobile.Z


def part(fn, transform):
    g = mobile.Rig()
    fn(g,0)
    for m,mesh in g.groups.items():
        for a in mesh.v:
            a[:] = transform(a,m,g)
    g.finish()


def platform(g,phase):
    # Carrier deck in the folded rig footprint. Separate the plate surfaces
    # from the closed base so a shadow ray never starts inside the hull.
    sx = (38 if phase==0 else 31)/32
    def plate(m,pts,z,h):
        g.plate(m,[(x*sx,y) for x,y in pts],z,h)
    hull = [(-11,-26),(11,-26),(15,-21),(16,16),(7,26),(-7,26),(-16,16),(-15,-21)]
    plate(g.blue,hull,-8,6.45)
    plate(g.worn,hull,-1.56,1.3)
    plate(g.iron,[(x*.89,y*.92) for x,y in hull],-.27,.25)
    for s in (-1,1):
        for a,b,l,r in [(-23.6,-13,9,13),(-12.8,-1,13,13.45),(-.8,12,13.45,13.8),
                        (12.2,17,13.8,12),(17.2,23.5,12,5.8)]:
            pts = [(.1,a),(l,a),(r,b),(.1,b)]
            plate(g.deck,[(x*s,y) for x,y in pts[::s]],-.04,.34)
            for x,y in [(l-1,a+1),(r-1,b-1)]:
                g.rod(g.iron,(x*s*sx,y,.28),(x*s*sx,y,.6),.42,8)
        for y in (-18,1,12):
            g.box(g.oxide,(s*sx*(15.6+y*.027),y,-2.5),(1,3.5,3.8))


def build(k):
    phase = min(k,3)
    broken = k==4
    g = mobile.Rig()
    if phase<2:
        platform(g,phase)
    def tower(a,m,b):
        if m==b.bone:
            return a*[1.58,1.32,1.54]
        return a*[1.87,1.47,1.56]
    part(mobile.tower,tower)
    # Turn the repair plate toward the viewer without changing the tank axis.
    turn = np.array(Matrix.Rotation(radians(42),3,'Z'))
    part(mobile.kettle,lambda a,m,g:(a @ turn.T)*[1,1,1.69]+[0,0,35])
    for x,h in [(-.85,80),(.85,84)]:
        g.rod(g.iron,(x,0,65),(x,0,h),.76)
    g.tube(g.oxide,[(7,0,41),(10,0,41),(12,0,42),(12.7,0,44),(12.7,0,50)],1.62)
    g.rod(g.rust,(8,0,41),(9.3,0,41),2.12)
    angle = radians([0,37,62,90][phase])
    def supports(a,m,b):
        x,y,z = a.T
        sign = np.sign(x.mean())
        d = (x-sign*13)*1.3
        if phase==0:
            return a*[1,1,2.05]-[0,9,0]
        t = z/14
        if sign>0:
            if broken:
                t *= .59
            u = 15+t*[0,16,24,26][phase]
            v = -9+t*[0,15,19,20][phase]
            height = t*[0,32,18,0][phase]
        else:
            u = -9-t*[0,10,17,22][phase]
            v = -1+t*(1 if phase<3 else -2)
            height = t*[0,35,25,0][phase]
        return np.column_stack((u+d*cos(angle),v+(y-15)*1.55,
                               4.1+height-sign*d*sin(angle)-t*1.1*(phase==3)))
    part(mobile.trunks,supports)
    g.rod(g.wood,(0,4,4),(-4,12,3),3.5)
    tilt = radians([0,25,48,90][phase])
    def unfold(a,m,b):
        x,y,z = a.T
        if m==b.blue or (m==b.oxide and 13<z.mean()<15):
            return a if not phase else a*.01
        h = z*[1.78,1.87,1.68,1.32][phase]
        depth = -y-16.45
        if m==b.red:
            x = x*1.14
        if phase>1:
            if m==b.red:
                h = (25-z)*1.25
            x = -x
            depth = -depth
        return np.column_stack((x*.91,-15-h*sin(tilt)-depth*cos(tilt),h*cos(tilt)-depth*sin(tilt)))
    if not broken:
        part(mobile.ramp,unfold)
        if phase<3 and not BLOCK:
            # Worn ochre over the exposed steel, in ramp coordinates.
            for x,z,w,h in [(-2,5,1.4,2),(1.8,11,1.1,1.7),(-4,16,2,1.3),(2,19,1.6,1.1)]:
                pts = [(x-w,z),(x+.3*w,z-.3*h),(x+w,z+.6*h),(x,z+h)]
                g.plate(g.pale,pts,1.76,.09)
                v = g.mesh(g.pale).v[-1]
                v[:] = unfold(np.column_stack((v[:,0],-16.45-v[:,2],v[:,1])),g.red,g)
    for s in (-1,1):
        g.tube(g.blue,[(s*10,-16,1),(s*11,-16,6),(s*11,-14,9),(s*11,-11,10),(s*10,-7,7)],2.14)
    g.rod(g.iron,(0,-6,6),(0,-16,6),3.9)
    if BLOCK:
        g.finish()
        return
    soot = material('soot',(.019,.014,.012),.93)
    if broken:
        # Replace the two torn skins with jagged fragments.
        for s in (-1,1):
            lead = 25+2*s
            pts = [[(.12,15),(10,15),(10,lead+2),(6,lead),(4,lead+2),(.12,lead-1)],
                   [(.12,lead+3),(4,lead+5),(6,lead+2),(10,lead+4),(10,40-2*s),(4,41),(.12,39)],
                   [(.12,43),(4,44),(10,42-2*s),(10,54.6),(2.9,54.6),(2.9,48),(.12,48)]]
            for j,outline in enumerate(pts):
                g.plate(g.pale,[(x*s,-y) for x,y in outline[::-s]],0,1.63+.14*j)
            g.plate(g.red,[(x*s,-y) for x,y in [(.15,17),(6.2,29),(2.2,28),(2.2,38),(.15,38)][::-s]],1.83,.11)
            g.box(soot,(4.6*s,-32,.36),(9,32,.62))
        g.rod(g.wood,(34,5,3.6),(42,13,2.3),2.9)
        for i in (-2,0,2):
            g.rod(g.cut,(32,4+i,4),(35+i*.44,5+i,4.3),.65)
    # Reciprocating drive in front of the stationary winch.
    h = [12,17,22,17][max(k-5,0)]
    for z,t,r,m in [(1,27,1.75,g.steel),(2,h,2.42,g.dark),(h,h+3,3.1,g.oxide),
                    (h+2,h+3,3.14,g.steel),(h-2,h,2.61,g.rust)]:
        g.rod(m,(3,-7,z),(3,-7,t),r)
    for y,r,m in [(-15.8,3.5,g.oxide),(-16.4,2.8,g.dark),(-16.9,2.1,g.iron),(-17.5,1.24,g.steel)]:
        g.rod(m,(0,y,6),(0,y-.71,6),r,12)
    g.rod(g.oxide,(0,-13,8),(0,-13,14),.65)
    for s in [-1,1]:
        # Scraped metal shoes and binding rings.
        g.box(g.oxide,(10*s,-16,2),(4.1,4.2,3.3))
        g.rod(g.worn,(10*s,-16,3),(10.5*s,-16,5),2.08)
        g.rod(g.oxide,(11*s,-14,9),(11*s,-13.42,9.2),1.94)
        g.box(g.oxide,(s*9,-10.9,8.3),(3.1,.68,6.8),Matrix.Rotation(-s*.14,3,'Y'))
        for j in [-1,1]:
            g.rod(g.steel,(s*(9-j*.32),-11,8+j*2),(s*(9-j*.32),-11.64,8+j*2),.6,7)
    # Rope strands cross over the compression band, tied between the two uprights.
    for j in (-1,1):
        pts = [(x,-10.4+.045*x*x,29+j*(.29*x)+.4*cos(x)) for x in range(-9,10)]
        g.tube(g.rope,pts,.73,9)
    if phase==3:
        for x,y in [(-9,-52),(9,-52),(-8,-19),(8,-19)]:
            g.rod(g.oxide,(x,y,1.54),(x,y,1.94),.84,7)
        for x,y,l in [(-8.8,-26,3.7),(8.85,-40,4.1),(-3.5,-47,1.7),(6,-16,2.4)]:
            g.plate(g.oxide,[(x-1,y),(x+.6,y-1),(x+.36,y+l),(x-.46,y+l*.55)],1.63,.12)
    # Rolled lip with soot inside the elbow.

    p = V((12.7,0,50))
    for r,z,m in [(1.65,.34,g.rust),(1.8,.74,g.iron),(1.13,.78,soot)]:
        g.rod(m,p,p+z*Z,r)
    if k>=5:
        for j in range(k-4):
            p = V((12.7+.65*j+.87*(k-5),-.3*j,53+2.24*(k-5)+j*1.49))
            g.rod(g.dark,p,p+1.77*Z,1.15-j*.13,8)
    if broken:
        # Blackened splits through both boards and the painted arrow.
        for j,(cy,slope) in enumerate([(-25,.27),(-42,-.21),(-49,.13)]):
            for i in range(-9,10):
                y = cy+i*slope+.78*sin(i*2+j)
                g.box(soot,(i,y,1.89),(1.23,2.5+1.3*cos(i+j),.48))
                if (i+j)%3==0:
                    g.box(g.oxide,(i,y+1,2.17),(1.6,1.74,.67),Matrix.Rotation(i*.24,3,'Y'))
        for x,z in [(-3,48),(-1,51),(-3.6,53)]:
            g.rod(soot,(x,-7,z),(x,-8,z),1.8,8)
    g.finish()

DEPLOY = STEP=='deploy' and os.path.exists(PATH+'pass1.png')
if STEP in ('block','preview','render','finish','deploy'):
    sc = reset()
    stages = range(4 if BLOCK else 3 if DEPLOY else 9)
    for i,k in enumerate(stages):
        lift = [8,8,11,0][min(3,k)]*PX
        origin = ground(CW*i+AX,AY+[-3,8,14,14][min(3,k)],lift)
        place(lambda:build(k),[(radians(-30),origin)])
    if not BLOCK:
        # Keep the same local wear as the carrier. In service the exposed ramp,
        # bone bindings and wooden feet accumulate dust.
        for name,factor in [('galvanised',.57),('bone',.53),('split ash',.82),
                            ('red ochre',.74),('hemp',.82),('iron',.79)]:
            mat = bpy.data.materials[name]
            ramp = next(n for n in mat.node_tree.nodes if n.type=='VALTORGB').color_ramp
            for e in ramp.elements:
                e.color = (*[c*factor for c in e.color[:3]],1)
    w = len(stages)*CW
    if not BLOCK:
        mesh_object('ground',[(-10,-40,0),(w*PX+20,-40,0),(w*PX+20,20,0),(-10,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,4)
    render(sc,NAME+('_deploy.png' if DEPLOY else '_render.png'),4 if BLOCK or STEP=='preview' else 8,transparent=True)
    if BLOCK:
        pixels = load(PATH+'render.png',1,1)
        cells = []
        for i in stages:
            a = np.full((CH,CW,3),172,np.uint8)
            original(a,AX,AY,424,i)
            a = a.repeat(4,0).repeat(4,1)
            p = pixels[:,i*CW*4:(i+1)*CW*4]
            over = a*(1-p[...,3:4]/510)+.5*p[...,2::-1]
            cells.append(np.hstack([q[32:524,40:444] for q in (a,over)]))
        save('outline',np.vstack(cells))
    if STEP in ('render','block'):
        sys.exit()


def pack():
    def read_sheet(name):
        return load(PATH+name+'.png',vivid=1.15,contrast=1.15,blue=1.35)
    sheet = read_sheet('pass1' if DEPLOY else 'render')
    if DEPLOY:
        sheet[:,:3*CW*4] = read_sheet('deploy')
    # Include shaded cobalt and the thin blue hose edges in the team mask.
    b,g,r,alpha,mask = np.moveaxis(sheet,-1,0)
    mask[(b>1.5*r)&(b>1.2*g)&(b>28)&(alpha>18)] = 255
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
            window = (abs(x+1)<4.3)&(y>1)&(y<15)
            # Only the exhaust moves here. Avoid painting a second copy of
            # the port, its shadow and the semi-transparent ground over idle.
            smoke = (x>8.4)&(x<20)&(y<-15.6)&(y>-36)&(c[...,3]>48)
            c[smoke,:4] = np.rint(c[smoke,:4]*(.84-.13*(k-5)))
            c[~(window|smoke)] = 0
    pack = Pack()
    for t,seq in TABLES.items():
        assert [d for d in range(16) if BASE+t-32+4*d in L.ptr]==[8]
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            pack.add(NAME,50,t,8,f,sheet,k,0,(CW,CH),(AX,AY))
    pack.save(NAME)


if STEP in ('pack','preview','finish','deploy'):
    pack()
    check()
