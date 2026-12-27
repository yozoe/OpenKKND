"""Survivors flamer. Queue Blender steps preview, aim, idle, run, pack."""
import sys
import os
import struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from soldier import Part, pose, ik
from rifleman import grid_faces, coloured_mesh, cloth_material
from hdpack import Pack, load
import kknd_assets as K

V = Vector
Z = V((0, 0, 1))
X = V((1, 0, 0))
CW, CH, AX, AY = 64, 60, 25, 36
# Aim first because both northern diagonals at rest use east's first attack image.
TABLES = dict(aim=(1408, [0, 1, .63, .22]), idle=(1344, [0]),
              run=(1472, [i / 6 for i in range(6)]))
BLUE, PANTS = (.022,.19,.68), (.016,.071,.26)
SKIN, BOOT, BELT = (.52,.236,.115), (.043,.036,.032), (.069,.058,.051)
STEEL, BAND, PIPE = (.215,.209,.197), (.108,.097,.087), (.13,.117,.109)


class Model(Part):
    def __init__(self):
        super().__init__()
        self.col = []

    def paint(self, color):
        self.col.extend([color] * (len(self.v) - len(self.col)))

    def oval(self, p, r, color, rot=None):
        self.ball(p, r, rot)
        self.paint(color)

    def tube(self, a, b, profile, color):
        # Axial fraction, radius across, optional depth radius.
        axis = (b-a).normalized()
        u = axis.cross(X if abs(axis.x)<.9 else Z).normalized()
        v = axis.cross(u)
        n, start = 16, len(self.v)
        for t, r, *depth in profile:
            for i in range(n):
                ang = i*math.tau/n
                self.v.append(a.lerp(b,t)+u*(r*math.cos(ang))+v*((depth or [r])[0]*math.sin(ang)))
        self.f.extend(tuple(start+j for j in face) for face in grid_faces(len(profile),n))
        self.paint(color)

    def rod(self,a,b,r,color):
        self.tube(a,b,[(0,.85*r),(.065,r),(.935,r),(1,.85*r)],color)

    def finish(self,name,W,metal=0):
        coloured_mesh(name,self.v,self.f,np.array(self.col),
                      cloth_material(name,.64 if metal else .76,metal),W)


def flamer(kind,t,d,at):
    body, gear = Model(), Model()
    p = pose(kind,t)
    pel = p['pel'] - Z*.034
    yaw = Matrix.Rotation(p['yaw'],3,'Z')
    C = yaw @ Matrix.Rotation(p['lean'],3,'X')
    def chest(x,y,z):
        return pel+C@V((x,y,z))

    # Turnaround baseline 859, 475 px/m. Vest centred on x331, profile x862.
    body.oval(pel,(.18,.133,.144),PANTS)
    body.tube(pel,chest(0,0,.62),[(0,.108,.15),(.23,.137,.16),(.28,.133,.157),
              (.48,.15,.175),(.54,.144,.17),(.72,.154,.19),(.87,.13,.187),
              (.96,.102,.13),(1,.084,.085)], BLUE)
    body.rod(chest(0,0,.52),chest(0,0,.665),.089,BLUE)
    body.tube(pel+Z*.074,pel+Z*.134,[(0,.139,.169),(1,.139,.17)],BOOT)
    gear.box(chest(0,-.14,.102),(.034,.012,.024),C)
    gear.paint(BAND)
    for s in (-1,1):
        body.rod(chest(s*.12,-.09,.24),chest(s*.119,-.115,.541),.022,BELT)
        body.rod(chest(s*.119,-.115,.541),chest(s*.119,.17,.556),.024,BELT)
        # Two 200 px tall bottles, retaining straps and valve caps.
        def tank(h):
            return chest(s*.084,.205,h)
        gear.tube(tank(.165),tank(.64),[(0,.04),(.04,.061),(.09,.063),
                  (.88,.063),(.94,.055),(1,.028)],STEEL)
        for h in (.24,.49):
            gear.rod(tank(h),tank(h+.043),.069,BAND)
        gear.rod(tank(.625),tank(.68),.032,BAND)
        gear.rod(tank(.661),tank(.689),.041,STEEL)
    for h in (.26,.51):
        gear.rod(chest(-.084,.252,h),chest(.084,.252,h),.021,BAND)

    hd = chest(0,-.025,.728)
    body.oval(hd,(.091,.109,.121),SKIN)
    body.oval(hd+Z*.055,(.101,.117,.092),BLUE)
    body.rod(hd+Z*.018,hd+Z*.046,.107,(.019,.087,.34))
    body.oval(hd+V((0,-.084,.002)),(.101,.049,.044),BOOT)
    body.oval(hd+V((0,-.10,-.062)),(.073,.059,.068),BELT)
    gear.rod(hd+V((0,-.14,-.064)),hd+V((0,-.179,-.064)),.039,BAND)
    for s in (-1,1):
        body.oval(hd+V((s*.044,-.122,.006)),(.04,.016,.028),(.016,.023,.029))
        gear.oval(hd+V((s*.061,-.118,-.061)),.03,BAND)

    if kind=='aim':
        grip = pel+V((-.145,-.351+.065*t,.486+.016*t))
        forward = V((0,-1,.036*t)).normalized()
    else:
        grip = chest(-.155,-.295,.264)
        forward = yaw@V(((.15 if d in (2,6) else .61),-.76,-.52) if kind=='idle' else ((.22 if d in (2,6) else .58),-.65,-.54)).normalized()
    across = Z.cross(forward).normalized()
    up = forward.cross(across)
    G = Matrix((across,-forward,up)).transposed()
    def gun(y,z=0):
        return grip+forward*(y-.32*max(0,y-.2))+up*z
    gear.box(gun(.047,.05),(.045,.112,.042),G)
    gear.paint(STEEL)
    gear.rod(gun(0,-.079),gun(0,.047),.029,BAND)
    gear.rod(gun(.12,.05),gun(.75,.05),.031,STEEL)
    gear.rod(gun(.125,.005),gun(.62,.005),.011,BAND)
    for a in (.17,.47,.665):
        gear.rod(gun(a,.05),gun(a+.026,.05),.04,BAND)
    gear.rod(gun(.69,.05),gun(.79,.05),.04,STEEL)
    gear.rod(gun(.788,.05),gun(.795,.05),.026,BOOT)

    # Cubic hose follows the pack and grip throughout the stride.
    a,b,c,e = chest(-.084,.206,.2),chest(-.64,.21,-.13),grip+V((-.32,0,-.62)),gun(0,-.061)
    prev = a
    for j in range(1,21):
        k = j/20
        q = a*(1-k)**3+b*(3*k*(1-k)**2)+c*(3*k*k*(1-k))+e*k**3
        body.rod(prev,q,.022,PIPE)
        body.oval(q,.022,PIPE)
        prev = q

    for i,s in enumerate((-1,1)):
        shoulder = chest(s*.202,0,.47)
        hand = gun(0,-.016) if i==0 else gun(.266,.025)
        elbow,_ = ik(shoulder,hand,.3,.33,C@V((s*.69,.14,-.74)))
        body.oval(shoulder,.081,SKIN)
        body.tube(shoulder,elbow,[(0,.078),(.47,.071),(.87,.052),(1,.049)],SKIN)
        body.oval(elbow,.052,SKIN)
        body.tube(elbow,hand,[(0,.048),(.29,.063),(.83,.039),(1,.033)],SKIN)
        body.rod(elbow.lerp(hand,.7),hand,.05,BOOT)
        body.oval(hand,(.057,.068,.062),BELT,G)

        hip = pel+V((s*.094,0,-.016))
        foot = p['feet'][i].copy()
        foot.y *= .76 if kind=='aim' else .86
        knee,_ = ik(hip,foot,.415,.417,V((s*.18,-1,.06)))
        body.tube(hip,knee,[(0,.101),(.26,.114),(.65,.096),(.8,.085),(.91,.093),(1,.08)],PANTS)
        body.oval(hip.lerp(knee,.48)+X*(s*.081),(.047,.089,.104),PANTS)
        body.oval(knee,.089,PANTS)
        body.tube(knee,foot,[(0,.082),(.21,.092),(.37,.077),(.47,.086),(.56,.074)],PANTS)
        body.rod(knee.lerp(foot,.49),foot,.069,BOOT)
        F = Matrix.Rotation(-p['pitch'][i],3,'X')
        body.oval(foot+F@V((0,-.06,-.03)),(.076,.151,.064),BOOT,F)
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(METER,4)
    body.finish('cloth',W)
    gear.finish('equipment',W,.34)


def draw(step):
    sc = reset()
    short_shadows()
    preview = step=='preview'
    rows = [('idle',0),('aim',1),('run',0)] if preview else [(step,t) for t in TABLES[step][1]]
    dirs = (0,2,3,5) if preview else range(8)
    for f,(kind,t) in enumerate(rows):
        for col,d in enumerate(dirs):
            flamer(kind,t,d,ground(CW*col+AX,CH*f+AY+(3 if kind=='run' else 4)))
    w,h = CW*len(dirs),CH*len(rows)
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,'flamer_'+step+'.png',8 if preview else 32,transparent=True)


def pack():
    data = Pack()
    for kind,(off,times) in TABLES.items():
        sheet = load(os.path.join(OUT,'flamer_'+kind+'.png'),vivid=1.24,contrast=1.23)
        for d in range(8):
            for f in range(len(times)):
                data.add(kind,25,off+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    assert len(data.found)==84
    data.save('flamer')
    check(data.L,data.pal)


def check(level,pal):
    with open(K.R+'bin/HD/flamer.hds','rb') as src:
        blob = src.read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',blob)
    assert (magic,version,scale,count)==(b'KHDS',1,4,84)
    items = {}
    for i in range(count):
        h,w0,h0,flip,x,y,w,hgt,pos = struct.unpack_from('<4I4iI',blob,20+i*36)
        pixels = np.frombuffer(blob,np.uint8,5*w*hgt,pos)
        bgra = pixels[:4*w*hgt].reshape(hgt,w,4)
        mask = pixels[4*w*hgt:].reshape(hgt,w)
        assert ((mask>128)&(bgra[:,:,3]>128)).sum()>100
        items[w0,h0,h,flip] = (x,y,bgra)
    mob = level.tab('MOBD')[25]
    def original(kind,slot,f):
        tab = level.u(mob+TABLES[kind][0]+4*slot)
        frame = level.u(tab+4+4*f)
        ox,oy = struct.unpack_from('<ii',level.d,frame)
        image = level.u(frame+12)
        key = (*K.raw_hash(level,image),level.u(image+4)&1)
        return ox,oy,image,key

    seen = set()
    for kind,(off,times) in TABLES.items():
        for slot in range(16):
            tab = level.u(mob+off+4*slot)
            assert tab+4*(len(times)+1) not in level.ptr
            for f in range(len(times)):
                ox,oy,image,key = original(kind,slot,f)
                assert key in items
                seen.add(key)
    assert len(seen)==count
    print('All 176 lookup frames covered, including intermediate slots.')
    sand = np.array([201,170,123])
    board = np.full((1600,1584,3),sand,dtype=np.uint8)
    def pair(row,col,cols,kind,d,f):
        ox,oy,image,key = original(kind,d*2,f)
        w,h,px,_,_ = level.sprite(image)
        idx = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        stride = board.shape[1]//(2*cols)
        left = (2*col)*stride+stride//2-4*ox
        top = row*160+(103 if row==2 else 96 if row==3 else 88)-4*oy
        orig = board[top:top+h*4,left:left+w*4]
        orig[idx!=0] = np.asarray(pal)[idx[idx!=0]]
        dx,dy,c = items[key]
        y,x = top+dy,left+stride+dx-36
        h,w = c.shape[:2]
        assert y>=0 and x>=0 and y+h<=1600 and x+w<=1584
        dest = board[y:y+h,x:x+w]
        dest[:] = np.clip(c[:,:,2::-1]+dest*(1-c[:,:,3:]/255.),0,255)

    for j,kind in enumerate(('idle','aim','run')):
        for d in range(8):
            pair(j*2+d//4,d%4,4,kind,d,0)
    for j,d in enumerate((2,5)):
        for k,kind in enumerate(('aim','run')):
            n = len(TABLES[kind][1])
            for f in range(n):
                pair(6+2*j+k,f,n,kind,d,f)
    im = bpy.data.images.new('check',width=1584,height=1600,alpha=False)
    rgba = np.ones((1600,1584,4),np.float32)
    rgba[:,:,:3] = board[::-1]/255.
    im.pixels.foreach_set(rgba.ravel())
    im.file_format='JPEG'
    im.filepath_raw=K.R+'art/design/flamer/check.jpg'
    im.save()


if __name__=='__main__':
    step = sys.argv[-1]
    if step=='pack':
        pack()
    elif step=='check':
        data = Pack()
        check(data.L,data.pal)
    else:
        draw(step)
