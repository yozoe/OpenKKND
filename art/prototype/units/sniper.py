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


if __name__ == "__main__" and sys.argv[-1] == "reference":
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

    out = K.R+"art/prototype/out/sniper_"
    def rgb(path,w,h):
        subprocess.run(["sips","-s","format","bmp",path,"--out",out+"rgb.bmp"],check=True,stdout=subprocess.DEVNULL)
        b = open(out+"rgb.bmp","rb").read()
        a = np.frombuffer(b,np.uint8,offset=struct.unpack_from("<I",b,10)[0]).reshape(h,w,-1)
        return (a[::-1] if struct.unpack_from("<i",b,22)[0]>0 else a)[:,:,2::-1]

    def tile(k,d,f):
        ox,oy,im = frames(k,2*d)[f]
        dx,dy,a = entries[key(im)]
        x,y = 96+dx-4*ox,100+dy-4*oy
        b = np.full((160,192,3),(199,169,127),np.uint8)
        v = b[y:y+len(a),x:x+a.shape[1]]
        v[:] = a[...,2::-1]+v*(1-a[...,3:]/255)
        return b

    def save(name,a):
        K.png(out+name+".png",a.shape[1],len(a),a.tobytes())

    masks = []
    for i in range(count):
        w,h,p = struct.unpack_from("<iiI",data,20+36*i+24)
        a = np.frombuffer(data,np.uint8,w*h*5,p)
        masks.append(a[w*h*4:][a[3:w*h*4:4]>242]>128)
    print("team",np.concatenate(masks).mean(),"minimum",min(m.mean() for m in masks))
    for k,ts in TIMES.items():
        for f in range(len(ts)):
            cells = [tile(k,d,f) for d in range(0,8,2 if k=="idle" else 1)]
            a = np.concatenate([np.concatenate(cells[i:i+4],1) for i in range(0,len(cells),4)])
            save(k+str(f)+"_audit",a.repeat(4,0).repeat(4,1))
    if os.path.exists(out+"pass1.hds"):
        board = np.full((1184,2560,3),(199,169,127),np.uint8)
        board[:1024,:1536] = rgb(DESIGN+"gameview.png",1536,1024)
        for j,d in enumerate((0,2,4,6)):
            y,x = j//2*512,1536+j%2*512
            board[y:y+512,x:x+512] = tile("idle",d,0)[10:138,32:160].repeat(4,0).repeat(4,1)
        for x in (1320,40):
            board[1024:,x:x+1152] = np.concatenate([tile("idle",d,0) for d in (0,2,4,6)]+[tile("aim",2,0),tile("run",5,0)],1)
            if x==1320:
                old = open(out+"pass1.hds","rb").read()
                for j in range(count):
                    *k,dx,dy,w,h,p = struct.unpack_from("<4I4iI",old,20+36*j)
                    entries[tuple(k)] = dx,dy,np.frombuffer(old,np.uint8,w*h*4,p).reshape(h,w,4)
        save("wasteland",board)
        subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",out+"wasteland.png","--out",DESIGN+"wasteland.jpg"],check=True)
    if os.path.exists(out+"pass1.jpg"):
        save("both",np.concatenate([rgb(out+"pass1.jpg",1520,1600),canvas],1))


if __name__ == "__main__" and STEP == "check":
    check()
    sys.exit()

from common import *
from rifleman import grid_faces, superellipse, coloured_mesh, cloth_material, linear
from soldier import pose, ik, Part
from hdpack import Pack, load

V = Vector
sheet = lambda k: os.path.join(OUT, "sniper_"+k+".png")
if __name__ == "__main__" and STEP == "pack":
    pack = Pack()
    for k, times in TIMES.items():
        pixels = load(sheet(k), vivid=1.04, contrast=1.04, blue=1.07)
        for d in range(8):
            if k == "idle" and d%2:
                continue
            assert len(frames(k,d*2)) == len(times)
            for f in range(len(times)):
                pack.add(k,MOBD,TABLES[k]+8*d,d,f,pixels,d,f,(CW,CH),(AX,AY))
    pack.save("sniper")
    sys.exit()


from functools import lru_cache


@lru_cache(maxsize=1)
def trace():
    """Profiles in turnaround pixels: row, left, right, front, rear."""
    im = bpy.data.images.load(DESIGN+"turnaround.png")
    tex = np.empty((1024,1536,4),np.float32)
    im.pixels.foreach_get(tex.ravel())
    tex = tex[::-1,:,:3]
    parts = []
    # Closed jacket, scarf and head, and the tilted crown. Separate neck pivot.
    for j, profile in enumerate((
        [(143,268,326,712,800),(184,203,391,694,829),(230,202,392,690,828),
         (321,211,383,698,818),(388,218,376,702,815),(460,205,389,693,817),(489,242,352,718,800)],
        [(50,271,324,710,780),(72,253,340,697,801),(99,255,340,691,803),
         (110,251,342,685,806),(133,245,350,689,813),(158,238,355,693,818),(184,249,345,699,806),(196,275,318,722,789)],
        [(14,292,312,728,760),(19,273,330,714,779),(30,255,341,698,796),
         (46,240,345,686,808),(58,232,344,681,816),(67,237,338,690,809),(72,257,333,701,799)])):
        t,l,r,f,b = np.array(profile).T
        rows = np.arange(t[0],t[-1]+1,2)
        u,v = superellipse(40,2.25)
        l,r,f,b = [np.interp(rows,t,q)[:,None] for q in (l,r,f,b)]
        x,y = (l+r+(r-l)*u)/2,(f+b+(b-f)*v)/2
        z = np.broadcast_to(rows[:,None],x.shape)
        front = tex[z,np.rint(297+(x-297)*.88).astype(int)]
        rear = tex[z,np.rint(1236-(x-297)*.88).astype(int)]
        c = np.where((v>0)[None,:,None],rear,front)
        if j==0:
            tone = np.clip(c.mean(-1)*3.5,.5,1.36)
            c = tone[...,None]*(.16,.29,.58)
        elif j==1:
            c = np.minimum(c,(.51,.425,.35))
            face = (z<106) & (v[None,:]<-.12)
            c[face] = (.37,.235,.155)
            c[face & (z<89)] *= .62
        else:
            c = np.clip(tex[30+(z-14)*28//60,(292+u*32).astype(int),0],.24,.8)[...,None]*(.59,.161,.125)
        verts = np.stack([(x-297)*1.27,(y-756)*1.13,455-z],-1)/535
        if j:
            verts[...,2] -= (455-133)/535
        if j==2:
            verts[...,2] += verts[...,0]*.31
            verts[...,:2] *= 1.12
            X,Y = verts[...,0],verts[...,1]
            angle = np.arctan2(Y,X)
            fray = np.sin(17*angle)+.6*np.cos(31*angle)
            verts[...,2] += .007*fray*np.clip((z-42)/16,0,1)
            c *= (1+.1*fray[...,None])
            for a,b,slope in ((-.07,-.044,.63),(.025,.055,-.42),(.066,-.05,-.73)):
                dx = X-a
                dy = Y-b-slope*dx+.006*np.sin(145*dx)
                dist = abs(dx)/.051+abs(dy)/.026
                c[dist<1.42] *= 1.17
                c[dist<1] = (.103,.05,.035)
                verts[...,2] -= .017*np.clip(1-dist,0,1)
        parts.append((verts.reshape(-1,3),[q[::-1] for q in grid_faces(len(rows),40)],
                      linear(np.clip(c.reshape(-1,3),0,1))))
    return parts,tex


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
    body,tex = trace()
    for (v,f,c),R,o in zip(body,(chest,head,head),(pel,neck,neck)):
        pieces.append((v@np.array(R).T+np.array(o),f,c))
    blue = (.018,.059,.234)
    pants = (.012,.034,.121)
    sleeve = (.014,.04,.165)
    boot = (.021,.019,.018)
    trim = (.073,.063,.052)
    black = (.012,.012,.014)
    steel = (.046,.046,.05)
    skin = (.26,.142,.085)
    blocks = {}

    def part(color):
        return blocks.setdefault(color,Part())

    def tube(a,b,profile,color,n=14):
        axis = b-a
        R = axis.to_track_quat('Z','Y').to_matrix()
        u,v = superellipse(n,2.1)
        vertices = [a+axis*s+R@V((r*x,r*y,0)) for s,r in profile for x,y in zip(u,v)]
        pieces.append((np.array(vertices),grid_faces(len(profile),n),np.tile(color,(len(vertices),1))))

    def rod(a,b,r,col):
        tube(a,b,[(0,r),(1,r)],col,8)

    def local(x,y,z):
        return pel+chest@V((x,y,z))

    wrap = (.21,.158,.106)
    leather = (.058,.035,.022)
    # Rolled scarf, lower leather band of the beret and asymmetrical moth damage.
    for h,r in ((-.06,.139),(-.025,.128),(-.004,.116)):
        part((.083,.065,.051)).ball(neck+head@V((0,-.012,h)),(r,r,.052),head)
    # Expose the brow below the sloping crown in the elevated camera.
    part((.195,.094,.046)).ball(neck+head@V((0,-.127,.068)),(.096,.055,.042),head)
    part((.039,.019,.012)).ball(neck+head@V((0,-.127,.096)),(.09,.04,.018),head)
    tilt = head@rot(-.30,3,"Y")
    part(boot).ball(neck+head@V((0,-.01,.119)),(.113,.12,.028),tilt)
    for s in (-1,1):
        rod(local(.14*s,-.082,.505),local(-.109*s,-.119,.14),.023,leather)
    part(leather).ball(local(0,0,.12),(.2,.14,.047),chest)
    part(trim).box(local(-.18,-.111,.071),(.07,.047,.085),chest)
    part(leather).box(local(-.18,-.148,.102),(.074,.024,.042),chest)
    part(wrap).ball(local(-.18,-.176,.086),.016)
    for j in range(2):
        a,b = local(-.055-.064*j,.182,-.067),local(-.112-.063*j,.19,.578-.034*j)
        rod(a,b,.029,(.21,.118,.056))
        rod(b,b+chest@V((0,0,.012)),.024,wrap)
    for h in (.068,.39):
        for z in (h,h+.021):
            rod(local(-.209,.215,z),local(-.018,.215,z),.014,wrap)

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
        # Two sewn repairs, on opposite thighs at staggered heights.
        down = (knee-hip).normalized()
        across = down.cross(V((0,-1,0))).normalized()
        leg = Matrix((across,down.cross(across),down)).transposed()
        patch = hip.lerp(knee,.53 if i else .77)+leg@V((s*.032,-.074,0))
        part((.085,.064,.045)).box(patch,(.06,.018,.067),leg)
        for h in (-.048,.048):
            rod(patch+leg@V((-.047,-.019,h)),patch+leg@V((.047,-.019,h)),.006,trim)
        part(blue if i else trim).ball(hip.lerp(knee,.38)+V((s*.078,0,0)),(.036,.072,.089))
        tube(knee,ankle,[(-.07,.063),(.14,.074),(.31,.078),(.42,.061),(.5,.069)],pants)
        tube(knee,ankle,[(.38,.075),(.43,.074),(.63,.064),(.87,.053),(1.03,.059)],boot)
        tube(knee,ankle,[(.38,.078),(.405,.078)],trim)
        shin = (ankle-knee).normalized()
        lateral = shin.cross(V((0,-1,0))).normalized()
        front = lateral.cross(shin)
        if not i:
            tube(knee,ankle,[(.24,.087),(.36,.081),(.89,.059)],(.033,.019,.012))
        for j in range(6):
            q = .25+j*.124
            r = .09-.005*j
            if i:
                tube(knee,ankle,[(q,r),(q+.09,r-.002),(q+.117,r-.009)],(.385,.298,.199) if j%2 else (.238,.184,.12))
            else:
                for sign in (-1,1):
                    rod(knee.lerp(ankle,q)+lateral*(sign*.042)+front*r,
                        knee.lerp(ankle,q+.1)+lateral*(-sign*.042)+front*(r-.005),.011,wrap)
        part(boot).ball(ankle+foot@V((0,-.061,-.03)),(.069,.145,.061),foot)
        if i:
            for y in (.025,.066):
                part((.214,.158,.097)).ball(ankle+foot@V((0,-y,-.006)),(.073,.037,.062),foot)
        part(black).box(ankle+foot@V((0,-.061,-.079)),(.063,.131,.018),foot)
        part(trim).box(pel+chest@V((s*.144,-.095,.12)),(.05,.051,.06),chest)
        part(black).box(pel+chest@V((s*.144,-.14,.14)),(.052,.014,.025),chest)
        sh = pel+chest@V((s*.205,0,.455))
        hand = gun(.30 if i else 0,.018 if i else -.012)
        el,_ = ik(sh,hand,.29,.32,chest@V((s*.65,.15,-.94)))
        part(blue).ball(sh,.093)
        tube(sh,el,[(0,.086),(.39,.081),(.43,.076)],blue)
        tube(sh,el,[(.34,.076),(.66,.068),(1,.054)],sleeve)
        part(sleeve).ball(el,.059)
        tube(el,hand,[(0,.058),(.3,.067),(.75,.047),(.91,.045)],sleeve)
        tube(el,hand,[(.69,.052),(.9,.051)],boot)
        for j in range(4):
            q = .05+.218*j
            r = .089-.007*j
            tube(sh,el,[(q,r-.009),(q+.06,r),(q+.18,r-.003),(q+.215,r-.011)],blue if j%2==0 else sleeve)
            if not i:
                r = .073-.004*j
                tube(el,hand,[(q,r),(q+.15,r),(q+.213,r-.012)],wrap if j%2 else (.145,.103,.07))
        part(skin).ball(hand,(.053,.065,.043),G)

    # Shingles follow the outside of the left thigh. Keep the front open for the rifle.
    swing = .061*math.sin(2*math.pi*t+.6) if run else 0
    def drape(a,q,offset):
        radial = chest@V((math.cos(a),math.sin(a),0))
        root = local(.126,0,.528)
        hem = knee.lerp(ankle,.31) if not aim else knee.lerp(ankle,.73)
        hem.y += .078+swing
        if run and hem.y>hip.y:
            hem.y = hip.y+.78*(hem.y-hip.y)
        centre = root.lerp(hip,min(1,q*1.9)) if q<.526 else hip.lerp(hem,(q-.526)/.474)
        if aim:
            centre = root.lerp(hem,q)
            centre.y += .105*math.sin(q*math.pi)
        radius = .059+.154*min(1,q*5)+offset*min(1,q*11)
        return centre+radial*radius+V((0,0,.028*math.cos(a)*(1-q)))
    def open_grid(rows,cols):
        return [face[::-1] for face in grid_faces(rows,cols,False) if face[0]%cols != cols-1]

    for j in range(4):
        rag = []
        for q in (0,.5,1):
            for u in (0,.5,1):
                a = (j+u-2)*.54
                r = .066+.127*q
                rag.append(local(-.109-r*math.cos(a),r*math.sin(a),
                                 .534-.084*q*q+.022*math.sin(j+u*5)*q))
        pieces.append((np.array(rag),open_grid(3,3),np.tile(blue if j%2 else sleeve,(9,1))))
    for layer in range(3):
        for j in range(6):
            vs,cs = [],[]
            start = (0,.186,.466)[layer]
            end = (.368,.686,1.015)[layer]+.049*math.sin(j*8+layer)
            if layer==2 and j<2:
                end -= (.167,.086)[j]
            seed = 7*j+11*layer
            for row in range(17):
                v = row/16
                for m in range(13):
                    u = m/12
                    a = -1.26+.61*(j+u*1.09-.06)+.19*(layer%2)
                    tooth = abs(u-.47-.2*math.sin(seed))
                    notch = .035*math.sin(19*u+seed)+.018*math.sin(38*u+seed)
                    q = start+(end-start)*v-v**4*(.16*tooth+notch)
                    fold = math.sin(7*u+seed+v*3)
                    lift = .036*(2-layer)+.011*fold+.059*v**3
                    vs.append(drape(a,q,lift))
                    tone = tex[220+int(v*132)+layer*86,740+j*14+m].mean()
                    light = (.42+.21*fold+tone*1.91)*(1-.11*layer)
                    if m in (0,12) or row==16:
                        light *= .23
                    if layer and row<7:
                        light *= .19
                    dye = np.array((.019,.054,.205))*light
                    if row in (7,8) or row==13 or (m==2 and v>.55):
                        dye = np.array((.088,.125,.23))*light
                    if layer==2 and row>=13+(m+j)%3:
                        dye = np.array((.103,.081,.059))*light
                    if row>=14 and layer<2:
                        dye *= .22
                    cs.append(dye)
            pieces.append((np.array(vs),open_grid(17,13),np.array(cs)))
    for j in range(5):
        for sign in (-1,1):
            for m in range(4):
                def knot(k):
                    return drape(.22+.161*j+.078*k*sign,.31+k*.068,.083-.021*k/4)
                rod(knot(m),knot(m+1),.0075,wrap)

    for col,o in blocks.items():
        pieces.append((np.array(o.v),o.f,np.tile(col,(len(o.v),1))))
    blocks.clear()
    split = len(pieces)
    # Slim stock, exposed barrel, raised front sight and flared scope.
    for y,z,w,l,h,col in [(-.24,.034,.033,.106,.06,black),(-.1,.045,.028,.119,.034,steel),
                           (.206,.048,.032,.246,.043,black),(.01,-.016,.022,.032,.063,boot),
                           (.849,.109,.01,.014,.042,black),(.13,.117,.018,.105,.026,steel)]:
        part(col).box(gun(y,z),(w,l,h),G)
    # Recessed bore, unchanged end of the barrel.
    bore = [(0,.03),(.38,.024),(.42,.017),(.93,.016),(.94,.021),(1,.021),(1,.013),(.962,.013)]
    tube(gun(.27,.073),gun(.93,.073),bore,black)
    pieces[-1][2][-28:] = .002
    tube(gun(-.092,.16),gun(.365,.16),[(0,.042),(.2,.042),(.22,.029),(.65,.029),(.81,.055),(1,.055)],black)
    for y,r in ((-.043,.045),(.06,.035),(.21,.035),(.35,.058)):
        tube(gun(y,.16),gun(y+.013,.16),[(0,r),(1,r)],steel)
    tube(gun(.129,.16),gun(.129,.226),[(0,.031),(1,.031)],steel)
    for j in range(8):
        y = .399+j*.052
        tube(gun(y,.073),gun(y+.05,.073),[(0,.027),(1,.023)],(.074,.105,.176) if j%2 else (.219,.19,.146))
    for col,o in blocks.items():
        pieces.append((np.array(o.v),o.f,np.tile(col,(len(o.v),1))))
    return pieces[:split],pieces[split:]


def draw(step):
    sc = reset()
    short_shadows()
    trace.cache_clear()
    preview = step=="preview"
    rows = [(k,TIMES[k][0]) for k in TIMES] if preview else [(step,t) for t in TIMES[step]]
    dirs = (0,2,4,6) if preview else range(8)
    width,height = CW*len(dirs), CH*len(rows)
    for row,(k,t) in enumerate(rows):
        pieces,weapon = model(k,t)
        for col,d in enumerate(dirs):
            at = ground(col*CW+AX,row*CH+AY-1.3)
            W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,"Z") @ Matrix.Scale(METER,4) @ Matrix.Diagonal((.94,.90,.91,1))
            for name,group in (("rifle",weapon),("head",[pieces[1]]),("beret",[pieces[2]]),("sniper",[pieces[0]]+pieces[3:])):
                verts,faces,colors = [],[],[]
                for v,f,c in group:
                    start = len(verts)
                    faces.extend(tuple(j+start for j in face) for face in f)
                    verts.extend(v)
                    colors.extend(c)
                mat = cloth_material("felt" if name=="beret" else "uniform",.86)
                if name=="beret":
                    mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .06
                coloured_mesh(name,np.array(verts),faces,np.array(colors),mat,W)
    w,h = width*PX,height*PX/SE
    floor = mesh_object("sand",[(-20,-h-20,0),(w+20,-h-20,0),(w+20,20,0),(-20,20,0)],[(0,1,2,3)],
                        material("sand",(.42,.31,.19)) if preview else None)
    floor.is_shadow_catcher = not preview
    camera(sc,width,height,4)
    render(sc,os.path.basename(sheet(step)),14 if preview else 28,transparent=not preview)


if __name__=="__main__":
    draw(STEP)
