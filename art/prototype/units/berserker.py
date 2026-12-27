"""Evolved berserker. Run reference and check with numpy, render steps with Blender."""
import os, sys, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DES = K.R + 'art/design/berserker/'
TABLES = {'idle': (1536,1), 'bow': (1600,4), 'run': (1664,6)}
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)

def original(kind,d,f):
    a = L.u(L.tab('MOBD')[5]+TABLES[kind][0]+4*d)
    assert L.u(a+4+4*TABLES[kind][1]) in (0,0xffffffff)
    fr = L.u(a+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,fr)
    im = L.u(fr+12)
    w,h,p,flag,_ = L.sprite(im)
    return x,y,np.frombuffer(p,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,flag&1)

def paste(canvas,x,y,index):
    sub = canvas[y:y+len(index),x:x+index.shape[1]]
    sub[index>0] = PAL[index[index>0]]

step = sys.argv[-1]
if step == 'reference':
    a = np.full((6*38,8*40,3),(184,153,112),np.uint8)
    for j,(kind,f) in enumerate([('idle',0),('bow',1),('bow',2),('bow',3),('run',0),('run',2)]):
        for i in range(8):
            x,y,p,key = original(kind,2*i,f)
            paste(a,i*40+20-x,j*38+28-y,p)
    a = a.repeat(5,0).repeat(5,1)
    K.png(DES+'original.png',a.shape[1],len(a),a.tobytes())
    sys.exit()

if step == 'check':
    import subprocess
    b = open(K.R+'bin/HD/berserker.hds','rb').read()
    data = {}
    for i in range(struct.unpack_from('<I',b,12)[0]):
        v,w,h,m,x,y,c,r,o = struct.unpack_from('<4I4iI',b,20+36*i)
        px = np.frombuffer(b,np.uint8,c*r*4,o).reshape(r,c,4)
        mask = np.frombuffer(b,np.uint8,c*r,o+c*r*4)
        assert (mask>128).sum()>50
        data[v,w,h,m] = x,y,px
    a = np.full((1600,1600,3),(191,159,116),np.uint8)
    used = set()
    pairs = []
    for kind,(_,n) in TABLES.items():
        for f in range(n):
            for d in range(16):
                used.add(original(kind,d,f)[3])
        pairs.extend((kind,d,0) for d in range(0,16,2))
        pairs.extend((kind,d,f) for f in range(1,n) for d in (4,10))
    assert used==set(data)
    for i,(kind,d,f) in enumerate(pairs):
        x,y,p,key = original(kind,d,f)
        dx,dy,px = data[key]
        left,top = (i%4)*400+89-x*4,(i//4)*160+102-y*4
        paste(a,left,top,p.repeat(4,0).repeat(4,1))
        X,Y = left+184+dx,top+dy
        dst = a[Y:Y+len(px),X:X+px.shape[1]]
        dst[:] = np.minimum(255,px[:,:,2::-1]+dst*(1-px[:,:,3:]/255))
    png = DES+'check.png'
    K.png(png,1600,len(a),a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',png,'--out',DES+'check.jpg'],check=True)
    sys.exit()

from common import *
from soldier import Part, pose, ik
from rifleman import grid_faces, coloured_mesh, cloth_material
from hdpack import Pack, load

V = Vector
Z = V((0,0,1))
F = V((0,-1,0))
CW,CH,AX,AY = 48,48,22,31
skin = (.196,.234,.108)
dust = (.262,.176,.082)
blue = (.025,.19,.73)
edge = (.065,.30,.84)
pants = (.052,.048,.051)
hide = (.15,.095,.054)
grey = (.12,.114,.102)
bone = (.328,.259,.171)
dark = (.034,.022,.017)

class Figure(Part):
    def __init__(self):
        super().__init__()
        self.colors = []
        self.rng = np.random.default_rng(305)
    def paint(self,col):
        # Fixed in local mesh order across poses.
        n = len(self.v)-len(self.colors)
        self.colors.extend(self.rng.uniform(.78,1.22,(n,1))*col)
    def oval(self,p,r,col,R=None):
        self.ball(p,r,R)
        self.paint(col)
    def tube(self,a,b,r,s,col):
        R = (b-a).to_track_quat('Z','Y').to_matrix()
        self.profile(a,R,[(0,r,r),((b-a).length,s,s)],col,12)
    def profile(self,p,R,rows,col,n=24,torn=False):
        k = len(self.v)
        for j,(z,w,h) in enumerate(rows):
            for i in range(n):
                t = math.tau*i/n
                q = 1+.035*math.cos(7*t)
                cut = .052*(i%2) if torn and j==0 else 0
                self.v.append(p+R@V((w*q*math.cos(t),h*q*math.sin(t),z-cut)))
        self.f.extend(tuple(k+i for i in face) for face in grid_faces(len(rows),n))
        self.paint(col)

def archer(kind,f):
    a = Figure()
    ball,tube = a.oval,a.tube
    run = kind=='run'
    draw = kind=='bow'
    t = f/6
    P = pose('run' if run else 'aim' if draw else 'idle',t)
    sw = math.cos(math.tau*t)
    pel = P['pel']-Z*.055
    yaw = -.35*sw if run else -1.03 if draw else -.16
    R = Matrix.Rotation(yaw,3,'Z') @ Matrix.Rotation(.42 if run else .25,3,'X')
    def chest(x,y,z):
        return pel+R@V((x,y,z))
    # The blue hide rises into a high, rounded hump behind the low forehead.
    a.profile(pel,R,[(-.075,.232,.17),(.07,.18,.15),(.26,.224,.181),
                     (.414,.29,.225),(.55,.268,.217),(.65,.202,.173),
                     (.705,.103,.094)],blue,torn=True)
    ball(chest(0,.106,.495),(.258,.19,.22),blue,R)
    ball(pel,(.207,.145,.129),pants)
    for i,s in enumerate((-1,1)):
        hip = pel+V((s*.106,0,0))
        foot = P['feet'][i].copy()
        if run:
            foot.y *= 1.10
        foot.z -= .015
        knee,_ = ik(hip,foot,.427,.435,V((s*.26,-1,0)))
        tube(hip,knee,.13,.093,pants)
        ball(hip.lerp(knee,.68),(.117,.12,.128),pants)
        ball(knee,.084,skin)
        mid = knee.lerp(foot,.37)
        tube(knee,mid,.079,.089,skin)
        tube(mid,foot,.089,.047,skin)
        ball(mid,(.081,.087,.098),skin)
        pitch = P['pitch'][i]
        A = Matrix.Rotation(s*.18,3,'Z') @ Matrix.Rotation(-pitch,3,'X')
        foot.z = max(foot.z,.073-.175*math.sin(pitch))
        ball(foot+A@V((0,-.047,-.012)),(.078,.135,.064),dust,A)
        ball(foot+A@V((0,-.144,-.03)),(.091,.084,.044),skin,A)
        for j in range(4):
            ball(foot+A@V((s*(j-1.5)*.039,-.211+j*.008,-.043)),.029-j*.002,dust,A)
        tube(foot.lerp(mid,.11),foot.lerp(mid,.24),.062,.069,hide)
        for j in range(4):
            toe = foot+A@V((s*(j-1.5)*.039,-.211+j*.008,-.043))
            tube(toe,toe+A@V((0,-.06,-.013)),.019,.002,bone)
    # Shaggy collar around the neck, leaving the blue back exposed.
    for j in range(19):
        t = math.pi*j/18
        x,z = .231*math.cos(t),.429+.266*math.sin(t)
        root = chest(x,-.112,z)
        ball(root,(.068,.093,.081),dark,R)
        tip = chest(1.34*x,-.16,z+.143*math.sin(t)-.05*(j%2))
        tube(root,tip,.056,.002,hide if j%3==1 else dark)
    hd = chest(0,-.14,.618)+F*.118
    first_head = len(a.v)
    ball(hd,(.168,.182,.179),skin)
    ball(hd+F*.091-Z*.09,(.123,.12,.098),dust)
    ball(hd+F*.198-Z*.082,(.087,.023,.034),dark)
    for x in (-.052,.012,.04):
        tube(hd+V((x,-.215,-.06)),hd+V((x,-.22,-.092)),.014,.005,bone)
    ball(hd+F*.192-Z*.03,(.035,.044,.04),dust)
    ball(hd+V((-.068,-.161,.003)),(.057,.026,.034),dark)
    ball(hd+V((-.069,-.186,.002)),.014,bone)
    ball(hd+V((-.078,-.149,.04)),(.076,.042,.032),skin)
    for x,y,z,r in ((.092,-.137,.033,.089),(.137,-.09,.067,.057),
                    (.065,-.128,.094,.051),(.113,-.155,-.019,.049)):
        ball(hd+V((x,y,z)),r,(.39,.17,.088))
    for side in (-1,1):
        ball(hd+V((side*.163,-.044,-.022)),(.037,.041,.064),dust)
    # War paint follows the skull over the crown to the brow.
    for j in range(13):
        t = -.94+.19*j
        q = hd+V((-.014,-.179*math.sin(t),.176*math.cos(t)))
        ball(q,(.048,.024,.022),blue)
    lift = Matrix.Rotation(-.52,3,'X')
    for vertex in range(first_head,len(a.v)):
        a.v[vertex] = hd+lift@(a.v[vertex]-hd)
    tube(chest(-.155,-.093,.05),chest(.166,-.117,.49),.032,.032,hide)
    for j in range(3):
        tube(chest(-.045,-.162,.21+j*.086),chest(.045,-.162,.22+j*.086),.012,.012,bone)
    bottom,top = chest(-.054,.194,.026),chest(.216,.273,.572)
    tube(bottom,top,.078,.096,grey)
    tube(bottom.lerp(top,.91),top,.105,.106,hide)
    for j in range(4):
        end = top+R@V((.012+.041*j,.033*(-1)**j,.105+.035*(j%2)))
        tube(top,end,.014,.012,hide)
        tube(top.lerp(end,.41),end,.033,.016,grey)
    # Hand targets drive both the arm chains and the bowstring.
    if draw:
        grip = pel+V((.052,-(.76,.80,.82,.75)[f],(.48,.51,.50,.43)[f]))
        hand = pel+V((-.105,(-.31,-.184,.035,.148)[f],(.47,.52,.53,.42)[f]))
        axis = (Z+V((.18,0,0))).normalized()
        forward = F
    elif run:
        grip = pel+V((.342,.055-.26*sw,.085+.105*sw))
        hand = pel+V((-.335,-.22+.4*sw,.16-.16*sw))
        axis = V((.08,.721,.688)).normalized()
        forward = V((.86,-.41,.33)).normalized()
    else:
        grip = pel+V((.339,-.27,.176))
        hand = pel+V((-.339,-.109,.045))
        axis = V((.02,.985,.17)).normalized()
        forward = V((.64,-.13,.76)).normalized()
    for i,s in enumerate((-1,1)):
        heavy = i==0
        sh = chest(-.272,-.025,.515) if heavy else chest(.244,0,.422)
        target = (hand,grip)[i]
        if heavy and not draw:
            target += V((-.075,0,-.132))
        pole = V((s,.6,-.17 if draw else -.67))
        reach = 1.21 if heavy else 1
        el,_ = ik(sh,target,.314*reach,.334*reach,pole)
        k = 1.38 if heavy else .91
        ball(sh,.119*k,skin)
        if heavy:
            for j in range(3):
                root = sh.lerp(el,j*.245)+V((-.091,0,.085-j*.011))
                bend = root+V((-.116,.05,.09-j*.014))
                end = bend+V((-.034,.077,.135-j*.032))
                ball(root,.069-j*.008,dust)
                tube(root,bend,.073-j*.009,.046-j*.007,bone)
                tube(bend,end,.046-j*.007,.002,bone)
        else:
            ball(sh+Z*.058,(.126,.135,.074),blue,R)
        tube(sh,el,.09*k,.061*k,skin)
        ball(sh.lerp(el,.41),.098*k,skin)
        ball(el,.069*k,dust)
        tube(el,target,.076*k,.042*k,skin)
        ball(el.lerp(target,.29),.08*k,skin)
        tube(el.lerp(target,.66),el.lerp(target,.82),.061*k,.056*k,hide)
        ball(target,.071*k,skin)
        if heavy:
            for j in range(3):
                q = target+V((-.04+.04*j,-.042,-.02))
                tube(q,q+V((0,-.026,-.089)),.03,.012,dust)
            tube(sh.lerp(el,.32)+V((-.115,-.02,.03)),
                 sh.lerp(el,.56)+V((-.106,-.06,0)),.017,.006,dust)
    loaded = draw and f<2
    nock = hand+Z*.042 if loaded else grip-forward*.225
    for s in (-1,1):
        pts = [(0,0,.037),(.119,0,.04),(.23,.024,.042),(.385,-.052,.032),
               (.504,-.188 if loaded else -.14,.03),(.565,-.225 if loaded else -.169,.029),
               (.643,-.182 if loaded else -.125,.01)]
        prev = grip
        for j,(u,v,r) in enumerate(pts[1:]):
            q = grip+axis*(s*u)+forward*v
            tube(prev,q,pts[j][2],r,hide if not j else bone)
            if j==4:
                tube(prev,prev.lerp(q,.48),.034,.034,hide)
                tube(q,nock,.009,.009,dark)
            prev = q
    if loaded:
        tip = grip+Z*.045+F*.208
        tube(nock,tip,.017,.017,dark)
        tube(tip,tip+F*.095,.046,.003,grey)
    return a

def sheet(kind):
    return os.path.join(OUT,'berserker_'+kind+'.png')

def render_rows(kind):
    sc = reset()
    short_shadows()
    preview = kind=='preview'
    rows = [('idle',0),('bow',1),('run',0)] if preview else [(kind,f) for f in range(TABLES[kind][1])]
    cols = [0,2,3,4] if preview else range(8)
    for r,(k,f) in enumerate(rows):
        a = archer(k,f)
        for c,d in enumerate(cols):
            at = ground(c*CW+AX,r*CH+AY)
            W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(.835*METER,4)
            coloured_mesh('archer',a.v,a.f,np.array(a.colors),cloth_material('cloth',.82),W)
    mesh_object('sand',[(-20,-100,0),(100,-100,0),(100,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(cols)*CW,len(rows)*CH,4)
    render(sc,os.path.basename(sheet(kind)),6 if preview else 24,transparent=True)

if step=='pack':
    pack = Pack()
    for kind in ('bow','idle','run'):
        offset,n = TABLES[kind]
        pixels = load(sheet(kind))
        for d in range(8):
            for f in range(n):
                pack.add(kind,5,offset+d*8,d,f,pixels,d,f,(CW,CH),(AX,AY))
    pack.save('berserker')
else:
    render_rows(step)
