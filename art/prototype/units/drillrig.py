"""Survivors' stationary drill rig. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + 'art/design/drillrig/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[75]
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(table, f):
    p = L.u(L.u(BASE + table) + 4 + 4*f)
    ox, oy = struct.unpack_from('<ii', L.d, p)
    im = L.u(p+12)
    w, h, px, flags, _ = L.sprite(im)
    return ox, oy, np.frombuffer(px, np.uint8).reshape(h,w), im


def original(canvas, x, y, table, f):
    ox, oy, a, im = frame(table, f)
    y -= oy
    x -= ox
    dst = canvas[y:y+a.shape[0], x:x+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]


if STEP == 'reference':
    pic = np.full((300, 480, 3), 169, np.uint8)
    for i,(t,f) in enumerate([(460,0),(460,2),(460,4),(460,6),(332,0),(268,0),(268,1),(268,3)]):
        original(pic, 60+i%4*120, 75+i//4*150, t,f)
    K.png(DESIGN+'original.png',1440,900,pic.repeat(3,0).repeat(3,1).tobytes())
    sys.exit()

from common import *
import vehicles
from hdpack import Pack, load

# Only slot 8 is populated in each 16-slot lookup. 492 aliases the idle art.
TABLES = {460:[0,0,1,1,2,2,3,3], 396:[3], 332:[4], 268:[5,6,7,8,7,6], 492:[3]}
CW, CH, AX, AY = 160, 144, 62, 70
PATH = os.path.join(OUT, 'drillrig_')
V = Vector


def build(stage):
    before = set(bpy.context.scene.objects)
    damaged = stage == 4
    phase = min(stage, 3)
    sc = bpy.context.scene
    blue = material('cobalt', (.022,.128,.52), .44,.28)
    edge = material('trim', (.07,.29,.71), .48,.25)
    iron = material('iron', (.115,.109,.105),.48,.48)
    dark = material('gasket', (.025,.021,.019),.65,.25)
    steel = material('brushed', (.148,.144,.14),.67,.46,.48,8,.11)
    silver = material('rim', (.235,.22,.2),.61,.48,.35)
    deck = material('deck', (.205,.20,.195),.65,.43,.33)
    ramp = material('ramp', (.084,.085,.089),.74,.38,.4,10,.09)
    rust = material('oxide', (.18,.066,.024),.88,.12,.64)
    dust = material('dust', (.24,.153,.082),.92,0,.48)
    chip = material('bare', (.052,.049,.045),.63,.52)
    oil = material('oil', (.026,.019,.011),.37,.23)
    bronze = material('collar', (.37,.142,.063),.51,.32)
    red = material('warning', (.68,.029,.009))
    glow = material('signal', (1,.44,.08))
    bs = glow.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value = (1,.33,.046,1)
    bs.inputs['Emission Strength'].default_value = 2
    group = Matrix.Identity(4)

    def finish(obj, bevel):
        if bevel:
            m = obj.modifiers.new('edge','BEVEL')
            m.width, m.segments = bevel*PX, 2
            m.harden_normals = True
        return obj

    def prism(points, z, height, mat, bevel=.22):
        n = len(points)
        verts = [group @ V((x,y,h)) * PX for h in (z,z+height) for x,y in points]
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces += [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
        return finish(mesh_object(mat.name,verts,faces,mat,False),bevel)

    def box(x,y,z,w,l,h,mat,b=.21):
        prism([(x+i*w/2,y+j*l/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],z-h/2,h,mat,b)

    def rod(a,b,r,mat,n=16,bevel=.13):
        u,v = [group @ V(p)*PX for p in (a,b)]
        bpy.ops.mesh.primitive_cylinder_add(vertices=n,radius=r*PX,depth=(v-u).length,location=(v+u)/2)
        ob = bpy.context.object
        ob.rotation_euler = (v-u).to_track_quat('Z','Y').to_euler()
        ob.data.materials.append(mat)
        finish(ob,bevel)

    def ring(z,h,r,mat,n=8):
        a = (np.arange(n)*2+1)*math.pi/n
        prism(list(zip(r*np.cos(a),r*np.sin(a))),z,h,mat,min(.32,h*.22))

    def hinge(p,angle,axis):
        return Matrix.Translation(p) @ Matrix.Rotation(math.radians(angle),4,axis) @ Matrix.Translation(-V(p))

    # Irregular flakes in the local surface plane, carried by each hinge.
    rng = np.random.default_rng(754)
    def mark(x,y,z,w,h,mat,vertical=False):
        pts = []
        for i in range(12):
            a = math.tau*i/12
            r = rng.uniform(.22,.61)
            u,v = w*r*math.cos(a), h*r*math.sin(a)
            local = (x+u,y,z+v) if vertical else (x+u,y+v,z)
            pts.append(group @ V(local)*PX)
        mesh_object('wear',pts,[tuple(range(len(pts)))],mat,False)

    # Side and front profiles of sheet.png, with the spindle extended above the cap.
    box(0,0,4,33,31,7,dark,1.4)
    box(0,0,8,36,32,7,blue,1.3)
    box(0,0,12,32,30,4,deck,.9)
    box(0,-15,9,28,5,9,deck)
    box(0,-18,9,7,3,6,bronze)
    for s in (-1,1):
        for j in range(5):
            mark(s*(10+j*.93),-10+j*.58,14.03,2.6,2,oil if j<3 else rust)
        for x in (5,10,12):
            mark(s*x,-17.52,6.3,2.6,2.8,dust,True)
    ring(14,3,11,iron)
    ring(17,43,10,steel)
    for i in range(8):
        group = Matrix.Rotation(i*math.pi/4,4,'Z')
        box(0,-9.25,38,7.1,.45,39,steel if i!=2 else iron)
        if i in (0,1,2,7):
            for x,z,w,h in [(-2.6,54.8,1.4,4.5),(2.6,56,1.7,1.4),
                            (-2.4,20,2,2.3),(2,19.6,2.6,1.5),(2.9,39,1,4)]:
                mark(x,-9.50,z,w,h,rust,True)
            for j in range(4):
                mark(-2.8+j*1.8,-9.51,19.1,1.9,1.1,dust,True)
            if i==1:
                for j in range(6):
                    mark(1.5-j*.13,-9.52,34-j*2,1+j*.42,4,oil if j<4 else rust,True)
        for z in (20,56):
            for x in (-2.7,2.7):
                rod((x,-9.4,z),(x,-9.9,z),.38,iron,6)
        if i%2==0:
            box(0,-9.65,30,6,.55,14,dark)
            for j in range(7):
                box(0,-10,24+j*1.8,5.4,.65,.68,iron,.09)
            box(0,-9.7,48,6.4,.6,9,iron)
            box(0,-10.1,48,5.5,.5,7.6,blue)
    group = Matrix.Identity(4)
    ring(59,2,10.25,silver)
    ring(61,1.5,9.6,dark)
    group = Matrix.Rotation(-max(0,stage-5)*math.pi/24,4,'Z')
    collar = group
    ring(62,10,10,bronze)
    for i in range(8):
        group = collar @ Matrix.Rotation(i*math.pi/4,4,'Z')
        box(0,-9.4,67,6,.6,3.8,dark)
        box(0,-9.8,67,4.8,.45,2.1,glow)
        for x in (-3,3):
            rod((x,-9.3,70.6),(x,-9.75,70.6),.38,silver,6)
    group = Matrix.Identity(4)
    ring(72,1,8,iron)
    ring(73,14,7.2,blue)
    ring(87,1.6,6.7,edge)
    for i in range(8):
        group = Matrix.Rotation(i*math.pi/4,4,'Z')
        box(0,-6.7,80,4.3,.55,10,blue)
        if i in (0,1,2,7):
            mark(-1.45,-6.99,76.1,1.1,1.7,chip,True)
        box(2.2,-6.85,80,.44,.45,11,edge,.09)
    group = Matrix.Identity(4)
    ring(88,2,4,iron,16)
    for z,h,r,mat in [(90,7,3,steel),(97,2,3.5,iron),(99,6,2.8,steel),(105,2,3,iron),
                      (107,6,2,dark),(113,7,1.15,iron)]:
        if damaged:
            group = hinge((0,0,90),44,'Y')
        ring(z,h,r,mat,16)
    group = Matrix.Identity(4)
    if damaged:
        rod((0,0,90),(-7,-1,110),.57,dark)
        rod((-7,-1,110),(-6,0,117),.45,iron)
        for x,y,z,r in [(0,-10,44,3),(8,-6,33,3.8),(6,-7,37,2),(0,-10,47,1.8)]:
            rod((x,y,z),(x+.5,y-1,z),r,dark,7)

    for s in (-1,1):
        # Hydraulic lines, hinges and the blue outrigger fairings.
        x = s*12
        rod((x,2,14),(x,2,42),1.3,silver)
        rod((x,2,42),(s*8,2,46),1.32,iron)
        for z in (16,36,42):
            rod((x,2,z),(x,2,z+2),1.8,iron)
        rod((s*7,-17,8),(s*15,-17,8),5,silver)
        for i in (7,13,15):
            rod((s*i,-17,8),(s*(i+.6),-17,8),5.1 if i<15 else 3,iron)
        rod((s*17,-10,9),(s*17,11,9),3.6,blue)
        for y in (-11,8):
            rod((s*17,y,9),(s*17,y+3,9),4,steel)
        group = hinge((s*16,0,4),-s*[78,41,12,0][phase],'Y')
        outline = [(15,-9),(31,-10),(41,-5),(41,6),(30,11),(15,10)]
        pts = [(s*x,y) for x,y in outline[::s]]
        prism(pts,0,2,iron)
        prism(pts,1.6,3.4,blue,.6)
        box(s*24,0,5.5,13,17,2,blue,.6)
        for j in range(4):
            box(s*24,-5+j*3.2,6.6,9,.8,.55,edge)
        box(s*35,1,5,6,9,.5,dark)
        for j in range(5):
            box(s*35,-2+j*1.5,5.45,5.4,.62,.45,iron,.08)
        for x,y,z,w,l in [(20,-7.8,6.53,3.6,1),(28,7.9,6.53,2.4,1),
                          (29.7,-3,6.53,1,3),(33,-7,5.03,3,1.5),
                          (40,-2,5.03,1.1,3),(39.8,4,5.03,1.2,2)]:
            mark(s*x,y,z,w,l,chip)
            mark(s*(x-.35),y+.25,z+.02,w*.58,l*.72,deck)
        for j in range(5):
            mark(s*(32+j*1.64),-8.3+j*.84,5.03,2.1,1.2,dust)
        for j in range(3):
            mark(s*(31.8+j*.33),3+j,5.04,1.4,2.3,oil)
        if damaged:
            for j in range(3):
                box(s*(21+j*2),-3+j,6.9,1,6,.4,dark)
        group = Matrix.Identity(4)

    if phase == 0:
        for s in (-1,1):
            box(s*12,-11,1.4,19,52,2.8,blue)
            box(s*12,-28,3,12,13,1,edge)
            box(s*12,-36,2,18,1.2,1,iron)
    # The building stands at 28 degrees, but tankers stop at 45 degrees: the ramp turns by the rest while it folds down.
    group = hinge((0,-18,7),-[0,6,12,17][phase],'Z') @ hinge((0,-18,7),[-95,-69,-28,0][phase],'X')
    for s in (-1,1):
        rod((s*7,-17,8),(s*7,-26,2),1.45,iron)
        rod((s*7,-17,8.5),(s*7,-26,2.5),.91,silver)
    outline = [(-10,-23),(-10,-44),(-6,-49),(6,-49),(10,-44),(10,-23)]
    if phase < 2:
        group = group @ Matrix.Translation((0,-18,0)) @ Matrix.Diagonal((1,1.7,1,1)) @ Matrix.Translation((0,18,0))
    prism(outline,0,2.6,ramp,.5)
    for s in (-1,1):
        box(s*9.5,-34,2.7,.7,20,.65,steel)
        for j,y in enumerate((-26,-30,-33,-40,-42,-44)):
            mark(s*8.65,y,2.63,1.4,2.8,rust if j%2 else chip)
        for j in range(5):
            mark(s*(.7+j*1.5),-48+max(0,j-3)*1.4,2.64,1.8,1.3,dust if j%2 else rust)
        mark(s*6.6,-26.6,2.64,2.3,4,oil)
        for y in (-30,-41):
            box(s*4,y,2.65,1.8,7,.22,red,.06)
            rod((s*8.4,y,2.5),(s*8.4,y,3.1),.46,iron,6)
    if damaged:
        box(0,-36,2.9,19,1,.5,dark)
        box(6,-37,3,5,3,.5,iron)

    for ob in set(sc.objects) - before:
        ob.matrix_world = Matrix.Diagonal((1,1,[.83,.85,.89,1][phase],1)) @ ob.matrix_world


if STEP in ('preview' ,'render'):
    stages = [0,2,3,4] if STEP == 'preview' else list(range(9))
    sc = reset()
    for col,k in enumerate(stages):
        vehicles.place(lambda: build(k),[(math.radians(-28),ground(CW*col+AX,AY+[13,24,21,18][min(3,k)]))])
    width = CW*len(stages)
    mesh_object('sand',[(-20,-40,0),(width*PX+20,-40,0),(width*PX+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,width,CH,2 if STEP=='preview' else 4)
    render(sc,'drillrig_'+STEP+'.png',4 if STEP=='preview' else 20,transparent=True)
    sys.exit()

def pack():
    sheet = load(PATH+'render.png',vivid=1.18,contrast=1.16,blue=1.42)
    y,x = np.mgrid[:CH*4,:CW*4]/4
    x -= AX
    y -= AY
    rng = np.random.default_rng(75)
    # The original deployed base includes a broken oval of churned earth.
    r = np.hypot((x+3)/47,(y-22)/32)
    rough = rng.normal(size=r.shape)
    earth = np.clip((1-r+.043*rough)*4,0,.87)
    soil = np.clip(np.array([46,94,148])+rough[...,None]*13,0,255)
    for k in range(9):
        c = sheet[:,k*CW*4:(k+1)*CW*4]
        # Fade isolated shadow catcher noise well outside the footprint.
        fade = np.clip(np.minimum.reduce([x+53,74-x,y+62,60-y])/3,0,1)
        c[:,:,:4] = np.round(c[:,:,:4]*fade[...,None])
        if k >= 5:
            # Same origin as the tower. Retain the revolving signal band only.
            c[(abs(x)>11)|(y < -36)|(y > -13)] = 0
        elif k in (3,4):
            a = earth*fade*(1-c[...,3]/255)
            c[...,:3] = np.round(c[...,:3]+soil*a[...,None])
            c[...,3] = np.round(c[...,3]+255*a)
    p = Pack()
    for t,seq in TABLES.items():
        for i,k in enumerate(seq):
            p.add('drillrig',75,t,8,i,sheet,k,0,(CW,CH),(AX,AY))
    p.save('drillrig')


def check():
    data = open(K.R+'bin/HD/drillrig.hds','rb').read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    records = {}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from('<4I4iI',data,20+36*j)
        px = np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4)
        print(j,x,y,cw,ch,'team',np.count_nonzero(mask>128))
        records[v,w,h,m] = x,y,px
    used = set()
    def tile(t,f,old=False):
        img = np.full((124,130,3),(204,167,113),np.uint8)
        if old:
            original(img,54,62,t,f)
        img = img.repeat(4,0).repeat(4,1)
        if old:
            return img
        for table,i in ([(396,0),(t,f)] if t==268 else [(t,f)]):
            ox,oy,a,im = frame(table,i)
            w,h,v = K.raw_hash(L,im)
            key = v,w,h,L.u(im+4)&1
            used.add(key)
            x,y,px = records[key]
            x += (54-ox)*4
            y += (62-oy)*4
            dst = img[y:y+len(px),x:x+px.shape[1]]
            assert dst.shape[:2]==px.shape[:2], (t,f,x,y,px.shape)
            dst[:] = np.round(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
        return img
    def half(a):
        return a.reshape(248,2,260,2,3).mean((1,3)).astype(np.uint8)
    left = np.vstack([np.hstack([tile(t,0,True),tile(t,0)]) for t in (396,332)])
    right = np.vstack([np.hstack([half(tile(460,i+j)) for j in range(2)]) for i in range(0,8,2)])
    lamps = [tile(268,i) for i in range(6)]
    result = np.vstack([np.hstack([left,right]),np.hstack(list(map(half,lamps))),
                        np.hstack([a[62:230,86:346] for a in lamps])])
    assert np.array_equal(tile(492,0),tile(396,0))
    assert used==set(records)
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())


if STEP=='pack':
    pack()
    check()
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)
