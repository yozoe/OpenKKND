"""Evolved Pyromaniac. Standalone: original/check. Blender: preview/idle/aim/run/pack."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
import numpy as np

NAME = "pyromaniac"
DIR = K.R + "art/design/" + NAME + "/"
STEP = sys.argv[-1]
ANIMS = dict(idle=(1344,1), aim=(1408,4), run=(1472,6))
MOBD = 0x37


def reference():
    L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1])
    base = L.tab("MOBD")[MOBD]
    def frame(kind,d,f):
        table,n = ANIMS[kind]
        p = L.u(base+4*d+table)
        assert p+4*n in L.ptr and p+4*n+4 not in L.ptr
        q = L.u(p+4+4*f)
        ox,oy = struct.unpack_from("<ii",L.d,q)
        i = L.u(q+12)
        w,h,b,m,_ = L.sprite(i)
        return (K.raw_hash(L,i)[2],w,h,m&1),ox,oy,np.frombuffer(b,np.uint8).reshape(h,w)
    for k,(_,n) in ANIMS.items():
        print(k,len({frame(k,d,f)[0] for d in range(16) for f in range(n)}))
    if STEP == "check":
        check(frame,pal)
        return
    rows = [(k,f) for k,(_,n) in ANIMS.items() for f in range(n)]
    a = np.full((30*len(rows),32*8,3),155,np.uint8)
    for j,(k,f) in enumerate(rows):
        for d in range(8):
            _,ox,oy,b = frame(k,d*2,f)
            y,x = j*30+22-oy,d*32+16-ox
            sub = a[y:y+len(b),x:x+b.shape[1]]
            sub[b>0] = pal[b[b>0]]
    K.png(DIR+"original.png",a.shape[1]*4,a.shape[0]*4,a.repeat(4,0).repeat(4,1).tobytes())


def check(frame,pal):
    import subprocess
    data = open(K.R+"bin/HD/"+NAME+".hds","rb").read()
    magic,version,scale,count,team = struct.unpack_from("<4s4I",data)
    assert (magic,version,scale,count)==(b"KHDS",1,4,84)
    entries = {}
    for i in range(count):
        entry = struct.unpack_from("<4I4iI",data,20+36*i)
        entries[entry[:4]] = entry[4:]
    used = set()
    for k,(_,n) in ANIMS.items():
        for d in range(16):
            for f in range(n):
                key,ox,oy,_ = frame(k,d,f)
                used.add(key)
                assert key in entries
    assert used==entries.keys()
    # Six rows of compass views, then two rows of recoil and three of stride.
    layout = [(k,d,0) for k in ANIMS for d in range(8)]
    layout += [(k,d,f) for k in ("aim","run") for d in (2,5) for f in range(ANIMS[k][1])]
    canvas = np.empty((1540,1440,3),np.uint8)
    sizes = []
    for i,(k,d,f) in enumerate(layout):
        j,c = divmod(i,4)
        cell = canvas[j*140:j*140+140,c*360:c*360+360]
        cell[:] = (198,168,120) if (j+c)%2 else (209,180,133)
        key,ox,oy,b = frame(k,d*2,f)
        b = b.repeat(4,0).repeat(4,1)
        y,x = ({0:110,3:79,4:78}.get(d,96) if k=="aim" else 86 if k=="run" else 96)-4*oy,86-4*ox
        sub = cell[y:y+b.shape[0],x:x+b.shape[1]]
        sub[b!=0] = pal[b[b!=0]]
        dx,dy,w,h,o = entries[key]
        pixels = np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w)
        assert ((mask>128)&(pixels[:,:,3]>200)).sum()>60
        x,y = x+180+dx,y+dy
        assert x>=180 and x+w<=360 and y>=0 and y+h<=140,(k,d,f,x,y,w,h)
        sub = cell[y:y+h,x:x+w]
        sub[:] = np.minimum(255,pixels[:,:,2::-1]+sub*(1-pixels[:,:,3:]/255))
        sizes.append((b.shape[0],h))
    print("mean heights",np.mean(sizes,axis=0))
    png = K.R+"art/prototype/out/pyromaniac_check.png"
    K.png(png,1440,1540,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",png,"--out",DIR+"check.jpg"],check=True)


if STEP in ("original","check"):
    reference()
    sys.exit()

from common import *
from soldier import Part, ik, pose
from rifleman import grid_faces
from hdpack import Pack, load

V = Vector
CW, CH, AX, AY = 52, 48, 24, 31
palette = dict(blue=(.032,.276,.725), navy=(.039,.112,.215), skin=(.241,.273,.126),
               scar=(.385,.195,.105), bone=(.342,.238,.116), fur=(.128,.099,.076),
               hood=(.056,.051,.052), leather=(.165,.10,.068), rope=(.36,.22,.104),
               steel=(.203,.195,.179), rust=(.32,.138,.062), iron=(.085,.078,.071))


def model(kind, f, d, at):
    parts = {k:Part() for k in palette}
    def ball(k,*args):
        parts[k].ball(*args)

    def loft(k, rings, u, v):
        part = parts[k]
        start = len(part.v)
        for c,x,y in rings:
            for a in range(16):
                t = math.pi*a/8
                part.v.append(c+u*(x*math.cos(t))+v*(y*math.sin(t)))
        part.f.extend(tuple(start+i for i in face) for face in grid_faces(len(rings),16))

    def tube(k,a,b,r,s=None):
        z = (b-a).normalized()
        u = z.orthogonal().normalized()
        s = s if s is not None else r
        loft(k,[(a,r,r),(a.lerp(b,.1),r,r),(a.lerp(b,.9),s,s),(b,s,s)],u,z.cross(u))

    def cord(k,points,r):
        for a,b in zip(points,points[1:]):
            tube(k,a,b,r)
            ball(k,b,r)

    kick = (0,1,.58,.22)[f] if kind=="aim" else 0
    p = pose(kind,f/6)
    root = p["pel"]-V((0,0,.05))
    C = Matrix.Rotation(p["yaw"],3,'Z') @ Matrix.Rotation(p["lean"]-.055*kick,3,'X')
    def body(x,y,z):
        return root+C@V((x,y,z))

    # The tabard flares below the belt and the spine curves towards the high shoulder.
    rings = [(-.14,0,0,.211,.148),(-.03,0,0,.19,.142),(.10,0,0,.158,.125),
             (.24,-.012,-.015,.173,.15),(.39,-.028,-.035,.223,.18),
             (.49,-.046,-.064,.199,.16),(.55,-.057,-.084,.137,.11)]
    loft("blue",[(body(x,y,z),w,h) for z,x,y,w,h in rings],C.col[0],C.col[1])
    for i in range(12):
        t = i*math.pi/6
        x,y = .17*math.cos(t),.118*math.sin(t)
        tube("blue",body(x,y,-.084),body(x*1.16,y*1.25,-.16-.055*(i%3)),.045,.004)
    loft("leather",[(body(0,0,z),.174,.142) for z in (.062,.067,.112,.116)],C.col[0],C.col[1])
    parts["iron"].box(body(0,-.143,.09),(.046,.011,.034),C)
    for s in (-1,1):
        cord("leather",[body(0,.22,.27),body(.14*s,.045,.49),body(.14*s,-.095,.49),
                        body(.128*s,-.186,.37),body(.14*s,-.08,.105)],.019)
        ball("rope",body(.128*s,-.186,.37),.023)

    # Shaggy mantle and a descending row of hooked spurs on the right hump.
    ball("hood",body(-.105,0,.502),(.268,.202,.17),C)
    ball("fur",body(-.228,0,.463),(.183,.185,.181),C)
    for i in range(19):
        t = 2*math.pi*i/19
        x,y = math.cos(t),math.sin(t)
        high = .54-.068*x
        tube("fur" if i%3 else "hood",body(-.116+.192*x,.133*y,high),
             body(-.123+.277*x,.205*y,high-.141-.042*(i%3)),.073,.006)
    for i in range(3):
        x,y,z = -.131-.106*i,.015+.042*i,.621-.042*i
        base = body(x,y,z)
        bend = body(x-.05,y+.041,z+.122)
        tip = body(x-.145,y+.084,z+.098)
        tube("bone",base,bend,.055,.034)
        ball("bone",bend,.034)
        tube("bone",bend,tip,.034,.002)

    # Offset cranium, swollen eyelid and open socket under a sloping blue rag.
    head = body(.044,-.185,.625)
    H = Matrix.Rotation(p["yaw"]*.18,3,'Z') @ Matrix.Rotation(-.19,3,'Y')
    def face(x,y,z):
        return head+H@V((x,y,z))
    ball("skin",head,(.137,.153,.165),H)
    ball("skin",face(-.042,.023,.085),(.106,.115,.098),H)
    ball("skin",face(0,-.078,-.066),(.104,.088,.093),H)
    ball("scar",face(-.071,-.123,-.016),(.069,.059,.064),H)
    ball("skin",face(-.089,-.142,-.045),.039)
    ball("hood",face(.059,-.138,.003),(.041,.023,.036),H)
    ball("skin",face(.006,-.165,-.038),.032)
    tube("leather",face(-.043,-.157,-.086),face(.052,-.151,-.096),.01)
    loft("blue",[(face(0,0,z),w,w+.014) for z,w in ((.032,.145),(.052,.15),(.093,.135))],
         H.col[0],H.col[1])
    for i in range(2):
        tube("blue",face(.123,.02,.052),face(.212,.066*i,-.096+.05*i),.034,.012)

    # Rounded bottle with clamping bands, fixed corrosion and a handwheel.
    tank = lambda z:body(0,.236,z)
    tube("steel",tank(-.04),tank(.525),.103)
    ball("steel",tank(.525),(.103,.103,.093),C)
    for z in (-.042,.135,.428):
        tube("iron",tank(z),tank(z+.039),.111)
        ball("rust",body(.04,.336,z+.02),.019)
    for z,x in ((.395,-.045),(.307,.055),(.02,0),(.56,.063)):
        ball("rust",body(x,.325,z),(.026,.012,.033),C)
    tube("rope",tank(.013),tank(.035),.11)
    tube("iron",tank(.592),tank(.68),.036)
    tube("rust",tank(.671),tank(.698),.071)
    tube("iron",tank(.693),tank(.704),.027)
    if kind=="aim":
        grip = root+V((-.134,-.298+.055*kick,.408))
        forward = V((0,-1,.06*kick))
    else:
        grip = body(-.183,-.255,.27)
        forward = C@V((.475,-.69,-.69)) if kind=="idle" else V((.49+.10*math.cos(f*math.pi/3),-.73,-.56))
    forward.normalize()
    lance = lambda t:grip+forward*(t if t<.32 else .32+(t-.32)*.77)
    tube("steel",lance(-.1),lance(.766),.039,.029)
    for t in (-.108,.085,.213,.49,.69):
        tube("rust",lance(t),lance(t+.039),.049)
    tube("rope",lance(.13),lance(.22),.045)
    tube("iron",lance(.737),lance(.864),.034,.074)
    tube("rust",lance(.859),lance(.876),.074)
    tube("hood",lance(.875),lance(.88),.059)
    # Hose travels outside the right arm and hangs below the grip.
    nodes = [tank(.644),body(-.31,.24,.58),body(-.59,.31,-.58),
             root+V((-.59,-.48,-.46)),lance(-.11)-forward*.17,lance(-.11)]
    def curve(t):
        pts = nodes
        while len(pts)>1:
            pts = [a.lerp(b,t) for a,b in zip(pts,pts[1:])]
        return pts[0]
    cord("leather",[curve(i/26) for i in range(27)],.026)
    for i,s in enumerate((-1,1)):
        hand = lance(.0 if i==0 else .302)
        large = i==0
        sh = body(-.236,-.025,.469) if large else body(.203,-.073,.371)
        upper,lower = (.366,.406) if large else (.283,.314)
        el,_ = ik(sh,hand,upper,lower,C@V((s*.65,.28,-.97)))
        r = .109 if large else .057
        ball("skin",sh,r)
        bicep = sh.lerp(el,.46)
        tube("skin",sh,bicep,r,r*1.03)
        tube("skin",bicep,el,r*1.03,r*.72)
        ball("skin",el,r*.8)
        fore = el.lerp(hand,.34)
        tube("skin",el,fore,r*.74,r)
        tube("skin",fore,hand,r,r*.54)
        if large:
            for center,offset,size in ((bicep,(-.084,0,.018),.044),
                                       (fore,(-.047,-.026,.076),.04),
                                       (fore,(-.078,-.038,.013),.029)):
                ball("scar",center+C@V(offset),size)
            tube("leather",el.lerp(hand,.76),el.lerp(hand,.85),.081,.073)
        ball("skin",hand,.086 if large else .059)
        ball("skin",hand+V((-.034*s,0,.033)),.041 if large else .031)
        hip = root+V((s*.103,0,0))
        knee,ankle = ik(hip,p["feet"][i],.442,.422,V((s*.18,-1,.05)))
        tube("navy",hip,knee,.109,.085)
        ball("navy",hip,.103)
        tube("blue",hip.lerp(knee,.83),knee,.096)
        ball("skin",knee,.071)
        calf = knee.lerp(ankle,.35)
        tube("skin",knee,calf,.064,.073)
        tube("skin",calf,ankle,.073,.041)
        tube("leather",knee.lerp(ankle,.92),ankle,.05)
        F = Matrix.Rotation(-p["pitch"][i],3,'X')
        def foot(y,z):
            return ankle+F@V((0,y,z))
        ball("skin",foot(-.055,-.023),(.065,.137,.053),F)
        ball("leather",foot(-.055,-.066),(.071,.147,.024),F)
        for toe in (-1,0,1):
            tip = foot(-.211,-.077)+V((.036*toe,0,0))
            tube("bone",tip+F@V((0,.061,.045)),tip,.022,.003)
        ball("leather",foot(-.1,-.022),(.069,.02,.055),F)
    # The 18-pixel idle figure is shorter than the rifleman.
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,"Z") @ Matrix.Scale(METER,4)
    for key,part in parts.items():
        metal = key in ("steel","iron","rust")
        mat = material(key,palette[key],.49 if metal else .79,.35 if metal else 0,var=.31 if key=="skin" else .43,scale=7,bump=.23)
        mesh_object(key,[v*.89 for v in part.v],part.f,mat).matrix_world = W


def draw(kind):
    sc = reset()
    short_shadows()
    rows = [("idle",0),("aim",1),("run",0)] if kind=="preview" else [(kind,f) for f in range(ANIMS[kind][1])]
    dirs = [0,2,3,4] if kind=="preview" else range(8)
    for j,(k,f) in enumerate(rows):
        for i,d in enumerate(dirs):
            model(k,f,d,ground(CW*i+AX,CH*j+AY))
    w,h = CW*len(dirs),CH*len(rows)
    x,y = w*PX+20,-h*PX/SE-20
    mesh_object("sand",[(-20,y,0),(x,y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w,h,4)
    render(sc,NAME+"_"+kind+".png",6 if kind=="preview" else 20,transparent=True)


if STEP=="all":
    for kind in ANIMS:
        draw(kind)

if STEP in ("all","pack"):
    pack = Pack()
    for k,(offset,n) in ANIMS.items():
        sheet = load(os.path.join(OUT,NAME+"_"+k+".png"))
        for d in (2,6,0,4,1,3,5,7):
            for f in range(n):
                pack.add(k,MOBD,offset+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    pack.save(NAME)
else:
    draw(STEP)
