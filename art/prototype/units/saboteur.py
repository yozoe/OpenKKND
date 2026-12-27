"""Queued Blender steps: preview, idle, aim, run, pack. Run check with numpy Python."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K

STEP = sys.argv[-1]
if STEP != "check":
    from common import *
    from soldier import Part, ik, pose
    from rifleman import grid_faces, superellipse
    from hdpack import Pack, load

TABLES = dict(idle=(1344, 1), aim=(1408, 4), run=(1472, 6))
CW, CH, AX, AY = 56, 52, 22, 34
DESIGN = K.R + "art/design/saboteur/"
COLORS = dict(blue="4a8fdf", cap="287bd9", rim="355373", skin="cb8966", vest="969391", plate="a09d99",
              black="232123", steel="605e5c", pouch="918677", visor="121318", gun="454346")


def model(kind, f, d, at):
    V = Vector
    rot = lambda a: Matrix.Rotation(a, 3, 'X')
    yaw = lambda a: Matrix.Rotation(a, 3, 'Z')
    parts = {}
    def part(key):
        return parts.setdefault(key, Part())

    def tube(key, a, b, rings, power=2.2):
        z = b - a
        R = z.to_track_quat('Z', 'Y').to_matrix()
        p = part(key)
        n = len(p.v)
        xs, ys = superellipse(16, power)
        for t, w, h in rings:
            for x, y in zip(xs, ys):
                p.v.append(a + t*z + R @ V((x*w, y*h, 0)))
        p.f.extend(tuple(n+i for i in q) for q in grid_faces(len(rings), 16))

    def limb(key, a, b, r, end):
        tube(key, a, b, [(-.08,.6*r,.6*r),(.1,r,r),(.38,r*1.03,r*1.03),
                         (.92,end,end),(1.07,.75*end,.75*end)])

    run, fire = kind == 'run', kind == 'aim'
    t = f/6
    P = pose(kind, t)
    kick = (0, 1, .42, .08)[f] if fire else 0
    pel = P['pel'] - V((0,0,.038))
    C = yaw(.28 if fire else P['yaw']) @ rot(P['lean']-.09*kick)
    ch = lambda x,y,z: pel+C@V((x,y,z))
    def box(key, xyz, size):
        part(key).box(ch(*xyz), size, C)

    # Sheet front centred at 378, profile at 862. Vest spans rows 142..339.
    part('blue').ball(pel,(.18,.133,.15))
    tube('vest', pel, ch(0,0,1), [((354-row)/465, w/465, h/465) for row,w,h in
         [(340,66,54),(305,71,57),(232,87,69),(178,89,65),(145,65,45)]], 3)
    box('plate',(0,-.134,.244),(.119,.022,.115))
    box('plate',(0,.129,.243),(.14,.022,.11))
    box('black',(0,0,.008),(.169,.139,.032))
    box('steel',(0,-.148,.008),(.041,.012,.026))
    box('pouch',(.182,-.022,-.086),(.054,.086,.09))
    box('steel',(.182,-.035,-.033),(.059,.088,.035))
    box('gun',(.182,-.124,-.05),(.015,.009,.031))
    for s in (-1,1):
        box('plate',(s*.119,0,.389),(.031,.117,.032))
        box('gun',(s*.119,-.117,.366),(.026,.014,.029))
        for z in (.105,.179):
            box('black',(s*.159,-.071,z),(.022,.048,.017))
    box('vest',(-.131,.177,.269),(.068,.058,.111))
    box('plate',(-.131,.19,.344),(.072,.057,.031))
    for key,z1,z2,r in [('steel',.34,.602,.039),('black',.394,.428,.045),
                        ('black',.534,.558,.045),('steel',.595,.607,.033)]:
        tube(key,ch(-.131,.18,z1),ch(-.131,.18,z2),[(0,r,r),(1,r,r)])
    head = ch(0,-.038,.607)
    limb('skin',ch(0,0,.395),head,.078,.074)
    part('skin').ball(head+V((0,-.021,-.038)),(.092,.113,.12))
    part('skin').ball(head+V((0,-.126,-.066)),(.023,.024,.025))
    # Dome, visor and circular ear guards traced from rows 18..101.
    tube('cap',head,head+V((0,0,1)),[(-.053,.111,.122),(-.018,.119,.138),
         (.046,.115,.129),(.093,.091,.102),(.123,.054,.061),(.135,.012,.015)])
    part('visor').ball(head+V((0,-.069,-.025)),(.123,.091,.042))
    part('cap').ball(head+V((0,-.105,.012)),(.116,.078,.017))
    for s in (-1,1):
        part('gun').ball(head+V((s*.113,0,-.018)),(.022,.048,.048))
        part('rim').ball(head+V((s*.127,0,-.018)),(.014,.032,.032))

    for i,s in enumerate((-1,1)):
        hip = pel+V((s*.094,0,0))
        foot = P['feet'][i]
        if fire:
            foot.y *= .61
            foot.x *= 1.16
        knee,_ = ik(hip,foot,.418,.425,V((s*.16,-1,.04)))
        limb('blue',hip,knee,.107,.082)
        limb('blue',knee,foot,.086,.066)
        part('blue').ball(knee,.085)
        limb('black',knee.lerp(foot,.42),foot,.077,.069)
        limb('gun',knee.lerp(foot,.38),knee.lerp(foot,.47),.083,.082)
        B = rot(-P['pitch'][i]) @ yaw(s*.12)
        part('black').ball(foot+B@V((0,-.054,-.021)),(.078,.158,.068),B)
        part('black').box(foot+B@V((0,-.057,-.068)),(.071,.14,.021),B)

        sh = ch(s*.216,0,.365)
        angle = 1.32
        if fire and i == 0:
            wrist = sh+V((-.084,-.537+.26*kick,.184+.249*kick))
            angle = -.09-1.38*kick
        elif run:
            swing = s*math.cos(2*math.pi*t)
            wrist = sh+V((s*.067,-.151-.373*swing,-.358+.146*swing))
            angle = .63-.56*swing
        else:
            wrist = sh+V((s*.068,-.123 if not i else -.197,-.536 if not i else -.461))
        elbow,wrist = ik(sh,wrist,.302,.278,V((s*.36,.75,-.58)))
        limb('skin',sh,elbow,.081,.057)
        part('skin').ball(elbow,.06)
        limb('skin',sh,sh.lerp(elbow,.49),.094,.088)
        part('skin').ball(sh,(.109,.117,.106),C)
        limb('skin',elbow,wrist,.069,.045)
        limb('black',elbow.lerp(wrist,.8),wrist,.056,.053)
        G = rot(angle)
        hand = wrist+G@V((0,-.067,0))
        part('black').ball(hand,(.05,.068,.052),G)
        part('skin').ball(hand+G@V((0,-.051,-.015)),(.045,.039,.042),G)
        if not i:
            for key,pos,size in [('black',(0,0,0),(.029,.039,.103)),
                                 ('gun',(0,-.088,.068),(.037,.164,.041)),
                                 ('black',(0,-.157,.044),(.034,.107,.022)),
                                 ('steel',(0,-.084,.11),(.017,.139,.004)),
                                 ('black',(0,-.223,.118),(.009,.013,.012))]:
                part(key).box(hand+G@V(pos),size,G)

    # Match the shorter 17-pixel idle silhouette at the common camera scale.
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(.79*METER,4)
    for key,p in parts.items():
        rgb = tuple((v/255)**2.2 for v in bytes.fromhex(COLORS[key]))
        mat = material(key,rgb,.52 if key in ('visor','steel') else .82,
                       .35 if key in ('steel','gun') else 0,var=.18,bump=.07)
        if key in ('skin','vest','plate','blue','cap','pouch'):
            mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .09
        ob = mesh_object(key,p.v,p.f,mat)
        ob.matrix_world = W
        for poly in ob.data.polygons:
            if key in ("plate","pouch","gun","steel"):
                poly.use_smooth=False


def draw(step):
    sc = reset()
    short_shadows()
    rows = [('idle',0),('aim',0),('run',0)] if step=='preview' else [(step,f) for f in range(TABLES[step][1])]
    for row,(kind,f) in enumerate(rows):
        for d in range(8):
            model(kind,f,d,ground(d*CW+AX,row*CH+AY+1))
    w,h = CW*8,CH*len(rows)
    X,Y = w*PX,h*PX/SE
    mesh_object('floor',[(-20,-Y-20,0),(X+20,-Y-20,0),(X+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,'saboteur_'+step+'.png',6 if step=='preview' else 32,transparent=True)


if STEP in (*TABLES,'preview'):
    draw(STEP)


def frames(level):
    base = level.tab("MOBD")[0x3e]
    for kind,(offset,count) in TABLES.items():
        for slot in range(16):
            table = base+offset+4*slot
            start = level.u(table)+4
            assert all(start+4*j in level.ptr for j in range(count))
            assert start+4*count not in level.ptr
            for f in range(count):
                frame = level.u(start+4*f)
                im = level.u(frame+12)
                w,h,v = K.raw_hash(level,im)
                yield (kind,slot,f), (v,w,h,level.u(im+4)&1), frame, im


def pack():
    p = Pack()
    seen = set()
    sheets = {k:load(os.path.join(OUT,"saboteur_"+k+".png")) for k in TABLES}
    records = list(frames(p.L))
    for (kind,slot,f),key,frame,im in records:
        if slot%2 or (kind=='idle' and slot%4) or key in seen:
            continue
        seen.add(key)
        d = slot//2
        p.add(kind,62,TABLES[kind][0]+4*slot,d,f,sheets[kind],d,f,(CW,CH),(AX,AY))
    assert set(p.found)=={r[1] for r in records}
    p.save("saboteur")


def check():
    import subprocess
    level = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    blob = open(K.R+"bin/HD/saboteur.hds","rb").read()
    magic,version,scale,n,team = struct.unpack_from("<4s4I",blob)
    assert (magic,version,scale)==(b'KHDS',1,4)
    index = {}
    for j in range(n):
        row = struct.unpack_from("<4I4iI",blob,20+j*36)
        index[row[:4]] = row[4:]
    records = {pos:(key,frame,im) for pos,key,frame,im in frames(level)}
    assert len(index)==n and set(index)=={r[0] for r in records.values()}
    canvas = np.empty((11*145,4*350,3),np.uint8)
    counts = []
    for row in range(11):
        canvas[row*145:row*145+145] = (199,166,119) if row%2 else (213,181,134)

    def pair(row,col,kind,d,f):
        key,frame,im = records[kind,2*d,f]
        ox,oy = struct.unpack_from("<ii",level.d,frame)
        w,h,p,*_ = level.sprite(im)
        q = np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        x,y = 350*col+84-4*ox,145*row+95-4*oy
        canvas[y:y+4*h,x:x+4*w][q!=0] = palette[q[q!=0]]
        dx,dy,w,h,off = index[key]
        px = np.frombuffer(blob,np.uint8,w*h*4,off).reshape(h,w,4)
        mask = np.frombuffer(blob,np.uint8,w*h,off+4*w*h).reshape(h,w)
        opaque = px[:,:,3]>190
        counts.append((mask[opaque]>128).mean())
        x,y = x+146+dx,y+dy
        bg = canvas[y:y+h,x:x+w]
        assert bg.shape[:2]==(h,w), (row,col,x,y,w,h)
        bg[:] = np.minimum(255,px[:,:,2::-1]+bg*(1-px[:,:,3:]/255))

    for i,kind in enumerate(TABLES):
        for d in range(8):
            pair(i*2+d//4,d%4,kind,d,0)
    for i,d in enumerate((2,5)):
        for f in range(4):
            pair(6+i,f,'aim',d,f)
        for f in range(6):
            j = 6*i+f
            pair(8+j//4,j%4,'run',d,f)
    print(len(records),"references",n,"sprites, team fraction",min(counts),max(counts))
    path = K.R+"art/prototype/out/saboteur_check.png"
    K.png(path,canvas.shape[1],canvas.shape[0],canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                    "--out",DESIGN+"check.jpg"],check=True)


if STEP == 'pack':
    pack()
elif STEP == 'check':
    check()
