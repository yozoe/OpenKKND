"""Survivor sniper. Run reference and check with numpy, preview/idle/aim/run/pack via the Blender queue."""
import os
import struct
import subprocess
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + "art/design/sniper/"
MOBD = 0x47
TABLES = dict(idle=1344, aim=1408, run=1472)
lvl = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
base = lvl.tab("MOBD")[MOBD]
palette = np.array(K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)


def frames(kind, slot):
    p = lvl.u(base + TABLES[kind] + slot * 4) + 4
    result = []
    while p in lvl.ptr:
        frame = lvl.u(p)
        result.append((*struct.unpack_from("<ii", lvl.d, frame), lvl.u(frame + 12)))
        p += 4
    return result


def original(canvas, x, y, frame, scale):
    ox, oy, image = frame
    w, h, pixels, _, _ = lvl.sprite(image)
    a = np.frombuffer(pixels, np.uint8).reshape(h, w).repeat(scale, 0).repeat(scale, 1)
    x, y = x - ox * scale, y - oy * scale
    canvas[y:y+h*scale, x:x+w*scale][a != 0] = palette[a[a != 0]]


if sys.argv[-1] == "reference":
    for kind in TABLES:
        slots = [frames(kind, i) for i in range(16)]
        print(kind, [slots.index(v) for v in slots], len(slots[0]))
        print([(x,y,*lvl.sprite(im)[:2]) for x,y,im in slots[4]])
    a = np.full((5*192, 8*200, 3), (184,163,126), np.uint8)
    for r, (k, f) in enumerate([("idle",0),("aim",0),("aim",1),("run",0),("run",2)]):
        for d in range(8):
            original(a, d*200+100, r*192+142, frames(k,2*d)[f],5)
    if not os.path.exists(DESIGN+"original.png"):
        K.png(DESIGN+"original.png",1600,960,a.tobytes())
    sys.exit()

TIMES = dict(idle=[0], aim=[0, .65, 1, .32], run=[i/6 for i in range(6)])
CW, CH, AX, AY = 64, 64, 26, 41
STEP = sys.argv[-1]


def key(image):
    w, h, v = K.raw_hash(lvl, image)
    return v, w, h, lvl.u(image+4) & 1


def check():
    data = open(K.R+"bin/HD/sniper.hds", "rb").read()
    magic, ver, scale, count, team = struct.unpack_from("<4s4I", data)
    assert (magic, ver, scale) == (b"KHDS", 1, 4)
    entries = {}
    for i in range(count):
        *k, x, y, w, h, p = struct.unpack_from("<4I4iI", data, 20+36*i)
        a = np.frombuffer(data, np.uint8, 4*w*h, p).reshape(h,w,4)
        mask = np.frombuffer(data, np.uint8, w*h, p+4*w*h).reshape(h,w)
        assert ((mask > 180) & (a[...,3] > 200)).sum() > 150
        entries[tuple(k)] = x, y, a
    all_keys = {key(im) for kind in TABLES for slot in range(16) for _,_,im in frames(kind,slot)}
    assert all_keys == entries.keys()
    for kind, times in TIMES.items():
        for slot in range(16):
            assert len(frames(kind,slot)) == len(times)
    print(count, "verified sprites")
    # Four pairs per row, then two strips per action with all phases.
    canvas = np.full((1600, 8*190, 3), (199,169,127), np.uint8)

    def pair(col, row, k, d, f):
        fr = frames(k,2*d)[f]
        x, y = col*380+84, row*132+(100 if k=="aim" and d in (0,1,7) else 90 if row==0 else 81)
        original(canvas,x,y,fr,4)
        ox, oy, im = fr
        dx, dy, a = entries[key(im)]
        x, y = x+190+dx-4*ox, y+dy-4*oy
        buf = canvas[y:y+a.shape[0],x:x+a.shape[1]]
        buf[:] = a[...,2::-1] + buf*(1-a[...,3:]/255)

    for i,k in enumerate(TABLES):
        for d in range(8):
            pair(d%4,2*i+d//4,k,d,0)
    for i,d in enumerate((2,5)):
        for j,(k,f) in enumerate((k,f) for k in TABLES for f in range(len(TIMES[k]))):
            pair(j%4,6+3*i+j//4,k,d,f)
    png = K.R+"art/prototype/out/sniper_check.png"
    K.png(png,1520,1600,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",png,
                    "--out",DESIGN+"check.jpg"],check=True)


if STEP == "check":
    check()
    sys.exit()

from common import *
from rifleman import grid_faces, superellipse, coloured_mesh, cloth_material, linear
from soldier import pose, ik, Part
from hdpack import Pack, load

V = Vector
sheet = lambda k: os.path.join(OUT, "sniper_"+k+".png")
if STEP == "pack":
    pack = Pack()
    for k, times in TIMES.items():
        pixels = load(sheet(k), vivid=1.22, contrast=1.19, blue=1.38)
        for d in range(8):
            if k == "idle" and d%2:
                continue
            assert len(frames(k,d*2)) == len(times)
            for f in range(len(times)):
                pack.add(k,MOBD,TABLES[k]+8*d,d,f,pixels,d,f,(CW,CH),(AX,AY))
    pack.save("sniper")
    sys.exit()


def trace():
    """Profiles in turnaround pixels: row, left, right, front, rear."""
    im = bpy.data.images.load(DESIGN+"turnaround.png")
    tex = np.empty((1024,1536,4),np.float32)
    im.pixels.foreach_get(tex.ravel())
    tex = tex[::-1,:,:3]
    parts = []
    for head, profile in enumerate((
        [(119,302,365,722,791),(151,298,369,729,801),(177,246,420,710,815),
         (219,244,422,695,824),(254,253,413,694,818),(313,268,398,698,804),
         (352,260,406,690,808),(384,260,406,691,806),(427,254,412,699,807),
         (467,267,399,705,797),(486,300,366,721,781)],
        [(24,332,349,742,761),(29,323,361,724,778),(41,306,369,708,794),
         (55,295,370,699,804),(68,291,367,698,806),(82,288,368,705,795),
         (91,301,365,702,791),(100,304,363,698,789),(108,306,361,706,786),
         (122,311,354,709,781),(133,319,348,715,780),(144,323,345,732,775)])):
        t,l,r,f,b = np.array(profile).T
        rows = np.arange(t[0], t[-1]+1, 2)
        u,v = superellipse(48,2.3)
        l,r,f,b = [np.interp(rows,t,q)[:,None] for q in (l,r,f,b)]
        x = (l+r+(r-l)*u)/2
        y = (f+b+(b-f)*v)/2
        z = np.broadcast_to(rows[:,None],x.shape)
        def sample(col):
            return tex[z,np.rint(col).astype(int)]
        front = sample(333+(x-333)*.95)
        back = sample(1196-(x-333)*.94)
        side = sample(752+(y-752)*.94)
        c = np.where((v>0)[None,:,None],back,front)
        if head:
            weight = np.clip((abs(u)-.52)*2.6,0,1)[None,:,None]
            c = c*(1-weight)+side*weight
            c[z<55] = (.86,.068,.043)
            c[(z<83)&(c[...,0]>c[...,1]*2)] *= (1.25,1,1)
        else:
            blue = c[...,2] > c[...,0]*1.28
            c[blue] *= (.76,1.31,1.65)
        verts = np.stack([(x-333)*1.27,(y-756)*1.13,455-z],-1)/535
        if head:
            verts[...,2] -= (455-133)/535
        parts.append((verts.reshape(-1,3),[q[::-1] for q in grid_faces(len(rows),48)],
                      linear(np.clip(c.reshape(-1,3),0,1))))
    return parts


def model(k,t):
    p = pose(k,t)
    aim = k=="aim"
    run = k=="run"
    pel = V((0,.075,.455)) if aim else p["pel"]-V((0,0,.023))
    rot = Matrix.Rotation
    chest = rot(p["yaw"],3,"Z") @ rot(.27-.09*t if aim else p["lean"],3,"X")
    head = rot(.16 if aim else .04,3,"Y") @ rot(.08,3,"X")
    neck = pel+chest@V((0,0,.602))
    if aim:
        neck += V((-.018,-.044,-.018))
    pieces = []
    for (v,f,c),R,o in zip(body,(chest,head),(pel,neck)):
        pieces.append((v@np.array(R).T+np.array(o),f,c))
    blue = (.017,.09,.43)
    pants = (.014,.046,.175)
    sleeve = (.052,.052,.057)
    boot = (.021,.019,.018)
    trim = (.073,.063,.052)
    black = (.012,.012,.014)
    steel = (.06,.06,.065)
    skin = (.62,.30,.16)
    blocks = {}

    def part(color):
        return blocks.setdefault(color,Part())

    def tube(a,b,profile,color,n=14):
        axis = b-a
        R = axis.to_track_quat('Z','Y').to_matrix()
        u,v = superellipse(n,2.1)
        vertices = [a+axis*s+R@V((r*x,r*y,0)) for s,r in profile for x,y in zip(u,v)]
        pieces.append((np.array(vertices),grid_faces(len(profile),n),np.tile(color,(len(vertices),1))))

    if aim:
        grip = pel+V((-.14,-.295+.105*t,.544+.014*t))
        direction = V((0,-1,.022*t))
    else:
        grip = pel+chest@V((-.14,-.245,.26))
        direction = rot(p["yaw"],3,"Z")@V((.89,-.42,-.13) if run else (.49,-.63,-.66))
    direction.normalize()
    side = direction.cross(V((0,0,1))).normalized()
    G = Matrix((side,direction,side.cross(direction))).transposed()
    gun = lambda y,z=0: grip+G@V((0,y*(.81 if y>0 else 1),z))
    for i,s in enumerate((-1,1)):
        hip = pel+V((s*.092,0,-.006))
        if aim:
            knee = V((-.14,.115,.086) if not i else (.12,-.32,.475))
            ankle = V((-.15,.495,.195) if not i else (.12,-.32,.098))
            pitch = 1.34 if not i else 0
        else:
            ankle = p["feet"][i]+V((0,0,.009))
            knee,_ = ik(hip,ankle,.422,.42,V((s*.15,-1,0)))
            pitch = -p["pitch"][i]
        foot = rot(pitch,3,"X") @ rot(s*.09,3,"Z")
        tube(hip,knee,[(-.13,.064),(0,.101),(.32,.099),(.66,.081),(.94,.069),(1.1,.057)],pants)
        part(pants).ball(knee,.074)
        part(blue).ball(hip.lerp(knee,.38)+V((s*.078,0,0)),(.036,.072,.089))
        tube(knee,ankle,[(-.07,.063),(.14,.074),(.31,.078),(.42,.061),(.5,.069)],pants)
        tube(knee,ankle,[(.38,.075),(.43,.074),(.63,.064),(.87,.053),(1.03,.059)],boot)
        tube(knee,ankle,[(.38,.078),(.405,.078)],trim)
        part(boot).ball(ankle+foot@V((0,-.061,-.03)),(.069,.145,.061),foot)
        part(black).box(ankle+foot@V((0,-.061,-.079)),(.063,.131,.018),foot)
        part(trim).box(pel+chest@V((s*.144,-.095,.12)),(.05,.051,.06),chest)
        part(black).box(pel+chest@V((s*.144,-.14,.14)),(.052,.014,.025),chest)
        sh = pel+chest@V((s*.205,0,.455))
        hand = gun(.30 if i else 0,.018 if i else -.012)
        el,_ = ik(sh,hand,.29,.32,chest@V((s*.65,.15,-.94)))
        part(blue).ball(sh,.087)
        tube(sh,el,[(0,.086),(.39,.081),(.43,.076)],blue)
        tube(sh,el,[(.34,.076),(.66,.068),(1,.054)],sleeve)
        part(sleeve).ball(el,.059)
        tube(el,hand,[(0,.058),(.3,.067),(.75,.047),(.91,.045)],sleeve)
        tube(el,hand,[(.69,.052),(.9,.051)],boot)
        part(skin).ball(hand,(.053,.065,.043),G)

    # Slim stock, exposed barrel, raised front sight and flared scope.
    for y,z,w,l,h,col in [(-.24,.034,.033,.106,.06,black),(-.1,.045,.028,.119,.034,steel),
                           (.206,.048,.032,.246,.043,black),(.01,-.016,.022,.032,.063,boot),
                           (.849,.109,.01,.014,.042,black),(.13,.117,.018,.105,.026,steel)]:
        part(col).box(gun(y,z),(w,l,h),G)
    tube(gun(.27,.073),gun(.93,.073),[(0,.03),(.38,.024),(.42,.017),(.93,.016),(.94,.021),(1,.021)],black)
    tube(gun(-.092,.16),gun(.365,.16),[(0,.042),(.2,.042),(.22,.029),(.65,.029),(.81,.055),(1,.055)],black)
    for y,r in ((-.043,.045),(.06,.035),(.21,.035),(.35,.058)):
        tube(gun(y,.16),gun(y+.013,.16),[(0,r),(1,r)],steel)
    tube(gun(.129,.16),gun(.129,.226),[(0,.031),(1,.031)],steel)
    for col,o in blocks.items():
        pieces.append((np.array(o.v),o.f,np.tile(col,(len(o.v),1))))
    verts, faces, colors = [], [], []
    for v,f,c in pieces:
        start = len(verts)
        faces.extend(tuple(j+start for j in face) for face in f)
        verts.extend(v)
        colors.extend(c)
    return np.array(verts),faces,np.array(colors)

sc = reset()
short_shadows()
body = trace()
preview = STEP=="preview"
rows = [(k,TIMES[k][0]) for k in TIMES] if preview else [(STEP,t) for t in TIMES[STEP]]
dirs = (0,2,3,4) if preview else range(8)
width,height = CW*len(dirs), CH*len(rows)
for row,(k,t) in enumerate(rows):
    verts,faces,colors = model(k,t)
    for col,d in enumerate(dirs):
        at = ground(col*CW+AX,row*CH+AY-1.3)
        W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,"Z") @ Matrix.Scale(METER,4) @ Matrix.Diagonal((.94,.90,.91,1))
        coloured_mesh("sniper",verts,faces,colors,cloth_material("uniform",.68),W)
w,h = width*PX,height*PX/SE
floor = mesh_object("sand",[(-20,-h-20,0),(w+20,-h-20,0),(w+20,20,0),(-20,20,0)],[(0,1,2,3)],
                    material("sand",(.42,.31,.19)) if preview else None)
floor.is_shadow_catcher = not preview
camera(sc,width,height,5 if preview else 4)
render(sc,os.path.basename(sheet(STEP)),6 if preview else 28,transparent=not preview)
