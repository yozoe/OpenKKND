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


    gallery(frame,data,entries)


def gallery(frame,data,entries):
    import subprocess
    out = K.R+"art/prototype/out/pyromaniac_"
    sand = (203,174,126)

    def tile(src,index,k,d,f):
        key,ox,oy,_ = frame(k,d*2,f)
        dx,dy,w,h,o = index[key]
        b = np.full((148,168,3),sand,np.uint8)
        x,y = (72 if d in (1,2,3) else 92 if d in (5,6,7) else 84)-4*ox+dx,(110 if k=="aim" and d==0 else 81 if k=="aim" and d in (3,4) else 96 if k=="aim" else 89)-4*oy+dy
        assert 0<=x<=168-w and 0<=y<=148-h,(k,d,f,x,y,w,h)
        a = np.frombuffer(src,np.uint8,w*h*4,o).reshape(h,w,4)
        b[y:y+h,x:x+w] = np.minimum(255,a[:,:,2::-1]+np.array(sand)*(1-a[:,:,3:]/255))
        return b

    def write(name,a):
        K.png(out+name+".png",a.shape[1],a.shape[0],a.tobytes())

    for k,(_,n) in ANIMS.items():
        for f in range(n):
            row = [tile(data,entries,k,d,f) for d in range(8)]
            a = np.vstack([np.hstack(row[:4]),np.hstack(row[4:])])
            write(k+str(f),a.repeat(4,0).repeat(4,1))

    oldpath = out+"before.hds"
    if not os.path.exists(oldpath):
        return
    old = open(oldpath,"rb").read()
    idx = {}
    for i in range(struct.unpack_from("<I",old,12)[0]):
        e = struct.unpack_from("<4I4iI",old,20+36*i)
        idx[e[:4]] = e[4:]
    board = np.full((1408,2352,3),sand,np.uint8)
    subprocess.run(["sips","-s","format","bmp",DIR+"gameview.png","--out",out+"goal.bmp"],check=True)
    ref = open(out+"goal.bmp","rb").read()
    offset = struct.unpack_from("<I",ref,10)[0]
    board[:1024,:1008] = np.frombuffer(ref,np.uint8,1536*1024*3,offset).reshape(1024,1536,3)[:,:1008,::-1]
    for i,(k,d,f) in enumerate((("idle",0,0),("idle",4,0),("aim",2,1),("run",3,0))):
        new = tile(data,entries,k,d,f)
        x,y = 1008+672*(i%2),592*(i//2)
        board[y:y+592,x:x+672] = new.repeat(4,0).repeat(4,1)
        x = 588*i+42
        board[1216:1364,x:x+168] = tile(old,idx,k,d,f)
        board[1216:1364,x+168:x+336] = new
        board[1253:1327,x+368:x+536] = np.hstack([a.reshape(74,2,84,2,3).mean((1,3)) for a in (tile(old,idx,k,d,f),new)])
    write("board",board)
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",out+"board.png","--out",DIR+"wasteland.jpg"],check=True)


if __name__ == "__main__" and STEP in ("original","check"):
    reference()
    sys.exit()

from common import *
from soldier import ik, pose
from units.flamer import Model, tint, Z, X
from hdpack import Pack, load
from math import sin, cos, pi

V = Vector
CW, CH, AX, AY = 52, 48, 24, 31
BLUE = (.063,.103,.219)
LIGHT = (.079,.131,.28)
NAVY = (.042,.075,.161)
SKIN = (.211,.151,.113)
HIDE = (.179,.139,.111)
RAG = (.217,.181,.144)
STRAP = (.235,.198,.157)
SOOT = (.024,.021,.019)
STEEL = (.139,.14,.138)
BRASS = (.223,.173,.109)
art = None


def dye(x,y,base):
    # Coordinates on a 640-wide projection of the front and back elevations.
    global art
    if art is None:
        im = bpy.data.images.load(DIR+'turnaround.png')
        w,h = im.size
        buf = np.empty((h,w,4),np.float32)
        im.pixels.foreach_get(buf.ravel())
        art = buf[::-1,:,:3]
    r,g,b = art[int(y*2.4),int(x*2.4)]
    return tint(base,max(.32,min(1.94,(float(b)/.381)**2.6)) if b>r*1.12 else .75)


def model(kind,f,d,at):
    cloth,skin,gear,gun,band = [Model() for _ in range(5)]
    kick = (0,1,.58,.22)[f] if kind=="aim" else 0
    p = pose(kind,f/6)
    root = p["pel"]-Z*.05
    C = Matrix.Rotation(p["yaw"],3,'Z') @ Matrix.Rotation(p["lean"]-.055*kick+.07,3,'X')

    def body(x,y,z):
        return root+C@V((x,y,z))

    def cord(m,pts,r,col):
        for a,b in zip(pts,pts[1:]):
            m.rod(a,b,r,col)
        for a in pts[1:-1]:
            m.oval(a,r,col)

    def limb(a,b,profile,col):
        first = len(skin.v)
        skin.tube(a,b,profile,col)
        for k in range(len(skin.v)-first):
            j,i = divmod(k,16)
            gain = 1+.24*sin(i*1.47+j*2)+.18*cos(i*.92-j)
            if (i,j) in ((3,2),(4,2),(9,4),(10,5)):
                gain *= .49
            skin.col[first+k] = tint(col,gain)

    # Raised right shoulder and an inset V-neck.
    def tunic(j,i,a):
        z = -.061+.665*j/19
        fold = sin(7*a+j*.57+.7*sin(j))
        w = .182+.043*(j/19)**2+.018*cos(j*.33)+.01*fold
        x = w*cos(a)
        y = (.146+.014*fold+.008*sin(11*a-j))*sin(a)
        if j>14:
            z -= (j-14)/5*(.12*x+.153*max(0,-sin(a))**9)
        col = dye(130+155*x if y<0 else 510-155*x,196-207*z,LIGHT if j>13 else BLUE)
        return body(x,y,z),tint(col,1+.32*fold)
    cloth.rings(20,40,tunic)
    skin.oval(body(0,-.062,.492),(.117,.096,.124),HIDE,C)
    skin.rod(body(0,0,.492),body(0,-.068,.701),.077,HIDE)
    cloth.oval(root,(.19,.14,.12),NAVY)
    for s in (-1,1):
        cloth.oval(body(s*.145,0,.541-.021*s),(.114,.146,.093),LIGHT,C)
        cord(gear,[body(s*.15,-.092,.572),body(s*.144,.005,.625-.02*s),
                   body(s*.15,.108,.558),body(0,.165,.33),body(-s*.166,.086,.119)],.021,STRAP)
    cord(gear,[body(-.15,-.092,.572),body(-.12,-.148,.46),body(-.104,-.163,.32),
               body(-.165,-.11,.193),body(-.189,0,.155),body(-.158,.09,.12)],.021,STRAP)
    gear.oval(body(-.104,-.173,.32),.03,RAG)

    # Facial planes, brow and lowered scarred eyelid.
    head = body(0,-.072,.712)
    H = Matrix.Rotation(.18*p['yaw'],3,'Z') @ Matrix.Rotation(-.18,3,"X") @ Matrix.Rotation(.085,3,'Y')
    def face(x,y,z):
        return head+H@V((x,y,z))
    skin.oval(head,(.099,.113,.123),SKIN,H)
    skin.oval(face(0,-.043,-.062),(.081,.079,.074),SKIN,H)
    for s,col in ((-1,HIDE),(1,SKIN)):
        skin.oval(face(s*.094,.002,-.023),(.018,.021,.036),col,H)
        skin.oval(face(s*.045,-.082,-.036),(.046,.036,.054),col,H)
        skin.oval(face(s*.041,-.105,.002),(.049,.025,.018),col,H)
        skin.oval(face(s*.044,-.119,-.019 if s<0 else -.014),(.024,.009,.004 if s<0 else .009),STRAP if s<0 else SOOT,H)
    skin.oval(face(0,-.122,-.038),(.019,.029,.035),SKIN,H)
    skin.rod(face(-.035,-.116,-.091),face(.036,-.116,-.08),.006,STRAP)
    # Open ribbon following the skull, dipping behind the ears.
    def wrap(j,i,a):
        z = .009+.023*j-.009*sin(a)+.006*cos(a)
        r = math.sqrt(1-(z/.123)**2)
        return face(.104*r*cos(a),.119*r*sin(a),z),tint(BLUE,(.68,1.2,.92)[j])
    band.rings(3,32,wrap,cap=False)
    band.oval(face(0,.117,.013),(.032,.024,.027),BLUE,H)
    for s in (-1,1):
        band.tube(face(0,.118,.013),face(.161*s,.204,-.068+.042*s),
                  [(0,.014),(.34,.034,.014),(1,.026,.008)],NAVY)

    # Independent knees, with the front and rear skirt carried by the thighs.
    knees = []
    for i,s in enumerate((-1,1)):
        hip = root+X*(s*.103)
        knee,ankle = ik(hip,p["feet"][i],.442,.422,V((s*.18,-1,.05)))
        knees.append(knee)
        cloth.tube(hip,knee,[(0,.106),(.2,.114),(.57,.101),(.76,.105),(.83,.09),(.92,.098)],NAVY)
        cloth.rod(hip.lerp(knee,.826),hip.lerp(knee,.876),.1,BLUE)
        skin.oval(knee,.071,SKIN)
        limb(knee,ankle,[(0,.061),(.2,.066),(.34,.071),(.47,.066),(.68,.046),(.94,.037),(1,.042)],tint(SKIN,.8))
        F = Matrix.Rotation(-p["pitch"][i],3,'X')
        def foot(y,z):
            return ankle+F@V((0,y,z))
        gear.oval(foot(-.055,-.021),(.065,.135,.057),STRAP,F)
        gear.oval(foot(-.055,-.067),(.068,.142,.024),SOOT,F)
        for j in range(4):
            gear.oval(foot(-.157+.038*j,-.025+.006*j),(.061,.035,.047+.004*j),tint(RAG,(1.1,.4,1.08,.47)[j]),F)
        for j in range(3):
            gear.rod(foot(0,j*.031-.02),foot(0,j*.031+.01),.065-.004*j,tint(RAG,(.42,1.16,.49)[j]))

    # Keep the hem on the outside of a raised knee, including the recovery
    # step where the thigh is almost horizontal.
    guides = []
    for s,knee in zip((-1,1),knees):
        hip = root+X*(s*.103)
        for j in range(9):
            guides.append((hip.lerp(knee,j/8),.123 if j<8 else .096))
    for side,lengths in ((-1,(.316,.53,.365)),(1,(.43,.542,.292))):
        for k,length in enumerate(lengths):
            for j in range(15):
                for i in range(11):
                    t = j/14
                    u = (-1,-.58,.46)[k]+(.42,1.04,.54)[k]*i/10
                    down = t*(length+.024*sin(i*1.9+k)+.034*u)
                    x = u*(.216+.116*t)
                    knee = knees[int(u>0)]
                    lead = min(a.y for a in knees) if side<0 else max(a.y for a in knees)
                    swing = lead+(knee.y-lead)*min(1,max(0,abs(u)*1.6-.17))
                    fold = sin(u*15+j*.47)+.4*cos(u*29-j*.81)
                    y = side*(.17-.079*u*u+.018*fold+.016*t)
                    q = body(x,y,.058).lerp(root+V((x,y,0)),t)
                    q.y += (swing-root.y)*min(1,down/.39)
                    q.z -= down
                    for center,r in guides:
                        dist = r*r-(q.x-center.x)**2-(q.z-center.z)**2
                        if dist>0:
                            q.y = side*max(side*q.y,side*center.y+math.sqrt(dist)+.012)
                    col = dye(130+x*172 if side<0 else 510-x*172,184+down*201,BLUE)
                    col = tint(col,1+.32*fold)
                    if j>=12+(i+k)%2:
                        col = tint((.151,.105,.069),1.45-.42*(j-12))
                    elif side<0 and k==1 and 1<=i<=6 and 6<=j<=10:
                        col = tint((.302,.255,.206),.94 if j!=6 else .55)
                    elif (i-7)**2+(j-8+k)**2<5 and k!=1:
                        col = (.167,.116,.082)
                    cloth.v.append(q)
                    cloth.col.append(col)
                    n = len(cloth.v)-1
                    if i and j:
                        face_ids = (n-12,n-11,n,n-1)
                        cloth.f.append(face_ids if side>0 else face_ids[::-1])

    # Slanting cylinder, with dents and oxide in bottle-local coordinates.
    T = C @ Matrix.Rotation(-.26,3,'Y')
    def tank(z,x=0,y=0):
        return body(.015,.245,.308)+T@V((x,y,z))
    def bottle(j,i,a):
        r = .111*(.69,.92,1,1,1,1,1,1,1,1,1,.94,.78,.39)[j]
        dent = (i,j) in ((5,7),(6,7),(11,4),(22,9),(2,2),(15,10))
        if dent:
            r -= .031
        col = tint(STEEL,1+.24*sin(i*1.4+j)+.18*cos(i-j*2))
        if dent:
            col = (.144,.069,.033)
        elif j==12 or (j==6 and i in (4,5,6,12,13)):
            col = SOOT
        elif j in (1,10):
            col = tint(col,1.32)
        return tank(-.315+j*.049,r*cos(a),r*sin(a)),col
    gear.rings(14,24,bottle)
    for z in (-.199,.105):
        gear.rod(tank(z),tank(z+.055),.118,SOOT)
        gear.rod(tank(z+.008),tank(z+.046),.121,(.074,.063,.052))
        gear.oval(tank(z+.027,.051,.108),(.028,.012,.023),BRASS,T)
    gear.rod(tank(-.361),tank(-.3),.042,BRASS)
    gear.rod(tank(.31),tank(.413),.033,BRASS)
    wheel = [tank(.411,.055*cos(i*pi/8),.055*sin(i*pi/8)) for i in range(17)]
    cord(gear,wheel,.011,BRASS)
    for pt in wheel[:16:4]:
        gear.rod(tank(.411),pt,.009,BRASS)

    if kind=="aim":
        grip = root+V((-.134,-.298+.055*kick,.408))
        forward = V((0,-1,.06*kick))
    else:
        grip = body(-.183,-.255,.27)
        forward = C@V((.475,-.69,-.69)) if kind=="idle" else V((.49+.10*math.cos(f*math.pi/3),-.73,-.56))
    forward.normalize()
    lance = lambda t:grip+forward*(t if t<.32 else .32+(t-.32)*.77)
    for j,gain in enumerate((1.18,1.32,.87,.64,.46)):
        gun.rod(lance(.11+.125*j),lance(.241+.125*j),.025,tint(STEEL,gain))
    gun.rod(lance(-.119),lance(.124),.035,BRASS)
    gun.rod(lance(.083),lance(.083)+Z*.078,.017,BRASS)
    gun.rod(lance(.05)+Z*.078,lance(.16)+Z*.078,.012,STEEL)
    gun.rod(lance(.665),lance(.744),.03,tint(BRASS,.45))
    gun.tube(lance(.73),lance(.88),[(0,.026),(.94,.054),(1,.054),(1,.043),(.18,.02)],(.013,.012,.011))
    gun.rod(lance(.74),lance(.764),.021,SOOT)
    # Bezier hose from the bottom ferrule into the grip.
    nodes = [tank(-.35),tank(-.56),body(-.82,.31,-.51),
             body(-.75,-.56,-.36),lance(-.11)-forward*.23,lance(-.11)]
    def curve(t):
        pts = nodes
        while len(pts)>1:
            pts = [a.lerp(b,t) for a,b in zip(pts,pts[1:])]
        return pts[0]
    cord(gun,[curve(i/24) for i in range(25)],.028,(.047,.047,.047))
    for s in (-1,1):
        hand = lance(0 if s<0 else .314)
        sh = body(.203*s,-.031,.49-.026*s)
        el,_ = ik(sh,hand,.304,.318,C@V((s*.74,.28,-.97)))
        r = .081 if s<0 else .069
        col = tint(HIDE,.76) if s<0 else SKIN
        skin.oval(sh,r,col)
        limb(sh,el,[(0,r),(.21,r*1.07),(.36,r*.89),(.55,r*.96),(.73,r*.86),(1,r*.62)],col)
        skin.oval(el,r*.68,col)
        limb(el,hand,[(0,r*.65),(.22,r*.84),(.36,r*.81),(.74,r*.53),(1,.037)],tint(col,.82))
        skin.oval(hand,.057,col)
        skin.oval(hand+V((-.027*s,.004,.035)),(.031,.041,.025),col)
        for j in (-1,0,1):
            skin.oval(hand+forward*(j*.024)+V((-.036*s,0,-.012)),.025,tint(col,.92+.15*j))

    W = Matrix.Translation(at) @ Matrix.Rotation(pi-d*pi/4,4,'Z') @ Matrix.Scale(METER*.89,4)
    for part,name,metal in ((cloth,'cloth',0),(skin,'hide',0),(gear,'kit',.16),(band,'headband',0),(gun,'lance',.26)):
        part.finish(name,W,metal)
        nt = bpy.data.materials[name].node_tree
        ao = next(n for n in nt.nodes if n.type=="AMBIENT_OCCLUSION")
        ao.inputs["Distance"].default_value = .092
        bs = nt.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = (0,0,0,1)
        nt.links.new(nt.nodes["Attribute"].outputs["Color"],bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = dict(cloth=.215,headband=.22,hide=.754,kit=.774,lance=.695)[name]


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


    if kind=="preview":
        c = load(os.path.join(OUT,NAME+"_preview.png"))
        q = c[c[:,:,3]>242]
        print('luminance, team', (q[:,2::-1]@[.299,.587,.114]).mean()/255,(q[:,4]>128).mean())
        m = (c[:,:,4]>128)&(c[:,:,3]>242)
        rgb = c[:,:,2::-1].astype(float)
        val = rgb.mean(-1)
        print('blue',rgb[m].mean(0),np.percentile(val[m],[10,50,90]),
              'grain',np.abs(np.diff(val,axis=1))[m[:,1:]&m[:,:-1]].mean())
        a = np.uint8(np.minimum(255,rgb+(1-c[:,:,3:4]/255)*[202,173,125]))
        strip = np.vstack([np.hstack([a[j*192+20:j*192+168,i*208+10:i*208+182] for i in range(4)]) for j in range(3)])
        b = np.vstack((strip[:148].repeat(4,0).repeat(4,1),np.hstack((strip[:148],strip[148:296],strip[296:],strip[:148]))))
        K.png(OUT+'/pyromaniac_trial.png',b.shape[1],b.shape[0],b.tobytes())


def pack():
    pack = Pack()
    for k,(offset,n) in ANIMS.items():
        sheet = load(os.path.join(OUT,NAME+"_"+k+".png"))
        for d in (2,6,0,4,1,3,5,7):
            for f in range(n):
                pack.add(k,MOBD,offset+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    pack.save(NAME)


if __name__ == "__main__":
    if STEP=="all":
        for kind in ANIMS:
            draw(kind)
        pack()
    elif STEP=="pack":
        pack()
    else:
        draw(STEP)
