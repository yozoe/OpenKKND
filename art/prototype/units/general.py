"""General / El Presidente. Queue steps: preview, idle, aim, run, pack.
Run check using Blender's standalone Python after packing.
"""
import os
import sys
import struct
import math
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

STEP = sys.argv[-1]
if STEP != "check":
    from common import *
    from soldier import Part, ik, pose
    from rifleman import grid_faces, coloured_mesh, cloth_material
    from hdpack import Pack, load
    V = Vector

TABLES = dict(idle=(1344, 1), aim=(1408, 4), run=(1472, 6))
CW, CH, AX, AY = 56, 52, 21, 32
MOBD = 0x15
BLUE = (.019,.062,.295)
SHIRT = (.017,.044,.202)
COAT = (.018,.057,.247)
GOLD = (.39,.258,.121)
SASH = (.419,.259,.085)
SKIN = (.235,.117,.052)
BLACK = (.014,.011,.009)
BOOT = (.178,.131,.103)
STEEL = (.16,.146,.131)
CANVAS = (.303,.219,.141)
WRAP = (.282,.212,.134)
GREY = (.39,.348,.301)
CROWN = (.033,.095,.355)
BRASS = (.154,.086,.023)
ROPE = (.215,.148,.086)
ARM = (.199,.095,.044)
HAIR = (.37,.346,.316)
art = None


def dye(x,y,col):
    # Project cloth folds in rest coordinates, excluding other equipment.
    global art
    if art is None:
        im = bpy.data.images.load(K.R+"art/design/general/turnaround.png")
        w,h = im.size
        art = np.empty((h,w,4),np.float32)
        im.pixels.foreach_get(art.ravel())
        art = art[::-1]
    r,g,b = art[int(y),int(x),:3]
    gain = max(.21,min(2.45,(float(b)/.35)**2.6)) if b>r*1.12 else .82
    return tuple(k*gain for k in col)


def rot(axis, angle):
    return Matrix.Rotation(angle, 3, axis)


def profile(part, center, R, rings):
    # Local elliptical cross sections (height, half width, half depth).
    n = 20
    base = len(part.v)
    for z, w, h in rings:
        for a in range(n):
            q = a * math.tau / n
            part.v.append(center + R @ V((w*math.cos(q), h*math.sin(q), z)))
    part.f.extend(tuple(base+i for i in face) for face in grid_faces(len(rings), n))


def general(kind, f, d, at):
    p = pose(kind, f/6)
    if kind == "aim":
        p["feet"] = [V((-.16,.21,.09)), V((.15,-.20,.09))]
    parts = {}
    def part(color,group="Body"):
        color = (group,color)
        if color not in parts:
            parts[color] = Part()
        return parts[color]

    def segment(color, a, b, rings):
        v = b-a
        profile(part(color), a, v.to_track_quat("Z", "Y").to_matrix(),
                [(t*v.length, r, r) for t, r in rings])

    aim, run = kind == "aim", kind == "run"
    kick = (0, 1, .68, .22)[f] if aim else 0
    swing = math.cos(math.tau*f/6) if run else 0
    pelvis = p["pel"] - V((0, 0, .036))
    C = rot("Z", .64 if aim else p["yaw"]) @ rot("X", p["lean"]-.08*kick)
    def chest(x, y, z):
        return pelvis + C @ V((x, y, z))

    cloth = Part()
    colors = []

    def panel(rows,cols,point):
        start = len(cloth.v)
        for j in range(rows+1):
            for k in range(cols+1):
                v,c = point(j/rows,k/cols)
                cloth.v.append(v)
                colors.append(c)
                if j and k:
                    n = len(cloth.v)-1
                    cloth.f.append((n-cols-2,n-cols-1,n,n-1))

    def rod(col,a,b,r):
        segment(col,a,b,[(0,.87*r),(.1,r),(.9,r),(1,.87*r)])

    # Turnaround belt row 360, collar 128, centre lines 344 and 1434.
    body = [(.065,.193,.159),(.125,.23,.185),(.159,.223,.18),(.178,.196,.15),(.29,.225,.177),
            (.413,.243,.164),(.482,.192,.136),(.53,.115,.105)]
    profile(part(COAT),pelvis,C,body)
    profile(part(BOOT),pelvis,C,[(.021,.228,.193),(.106,.229,.197)])
    part(GOLD).box(chest(0,-.177,.079),(.043,.012,.033),C)
    part(BOOT).box(chest(0,-.19,.079),(.029,.007,.021),C)
    # Bent road sign and the remaining diagonal white bar.
    part(SHIRT).box(chest(0,-.158,.287),(.145,.038,.133),C)
    part(WRAP).box(chest(0,-.205,.294),(.055,.009,.133),C@rot('Y',.65))
    for z in (.167,.418):
        rod(STEEL,chest(-.139,-.201,z),chest(.139,-.201,z+.009),.014)
    for s in (-1,1):
        def scarf(t,u):
            x=.144-.3*t+(u-.5)*.095
            z=.123+.376*t+(u-.5)*.06
            y=.222-.025*abs(2*t-1)**4 if s<0 else .191-.074*(2*t-1)**2
            return chest(x,s*(y+.01*math.sin(7*u)),z), SASH if .08<u<.92 else GOLD
        panel(18,8,scarf)
        # Lapel, turned-up collar and overlapping back yoke.
        part(COAT).box(chest(s*.16,-.15,.34),(.049,.042,.166),C@rot('Y',s*.17))
        part(BLUE).box(chest(s*.154,-.178,.423),(.052,.027,.09),C@rot('Y',-s*.45))
        part(SHIRT).box(chest(s*.124,.007,.473),(.042,.124,.025),C@rot('Y',s*.38))
        part(SHIRT).box(chest(s*.054,.11,.468),(.078,.038,.026),C@rot('X',-.25))
    for x in (.131,.18):
        part(GOLD).ball(chest(x,-.21,.362),(.022,.012,.029),C)
    part(CANVAS).box(chest(-.117,.147,.344),(.046,.018,.037),C@rot("Z",.39))
    part(BLUE).ball(pelvis,(.187,.141,.135),C)
    knees = []
    part(SKIN).ball(chest(0,0,.526), (.078,.08,.107), C)
    H = rot("X", .08 if run else -.235)
    head = chest(0,-.041,.652)
    def face(x,y,z):
        return head + H @ V((x,y,z))
    profile(part(SKIN), head, H, [(-.11,.055,.083),(-.078,.083,.107),
                                   (.008,.092,.115),(.097,.087,.104)])
    part(HAIR).ball(face(0,.054,-.002), (.106,.092,.098), H)
    part(SKIN).ball(face(0,-.113,-.012), (.022,.031,.029), H)
    for s in (-1,1):
        part(SKIN).ball(face(s*.102,-.015,-.007), (.022,.03,.043), H)
        part(BLACK).ball(face(s*.041,-.105,.014), (.047,.022,.034), H)
    part((.55,.515,.475)).box(face(0,-.136,-.035),(.066,.019,.017),H)
    rod(STEEL,face(.032,-.128,.035),face(.053,-.128,.002),.004)
    # Black band and a projecting matt leather peak beneath the tilted crown.
    profile(part(BLACK,"Cap trim"),head,H,[(.048,.114,.137),(.108,.125,.14)])
    profile(part(BLACK,"Cap trim"),face(0,-.141,.072),H@rot("X",.06),
            [(-.011,.113,.083),(.008,.117,.092)])
    brim = rot("X",-.072) @ rot("Y",-.13)
    cap = Part()
    center = face(0,.013,.133)
    profile(cap,center,H@brim,
            [(-.052,.117,.133),(-.012,.181,.168),(.014,.182,.17),
             (.023,.174,.162),(.024,.145,.14),(.024,.075,.073)])
    capcolors = []
    for j,v in enumerate(cap.v):
        ring,k = divmod(j,20)
        if k in (9,18) and 1<=ring<=3:
            v[:] = v.lerp(center,.21)
            v.z -= .013
        x,y,z = (H@brim).transposed()@(v-center)
        col = tuple(.46*b+.54*c for b,c in zip(CROWN,dye(342+340*x,45+140*y,CROWN)))
        if ring==0 or ring==1:
            col = tuple(c*.42 for c in col)
        if k in (8,9) and ring in (2,3,4):
            col = ROPE
        capcolors.append(col)
    part((.236,.146,.048),"Cap trim").ball(face(0,-.165,.129),(.041,.028,.042),H)
    for i,s in enumerate((-1,1)):
        hip = pelvis + V((s*.092,0,0))
        ankle = p["feet"][i]
        knee, _ = ik(hip, ankle, .428,.427,V((s*.16,-1,.06)))
        knees.append(knee)
        segment(SHIRT, hip, knee, [(-.11,.081),(.17,.106),(.5,.098),(.8,.077),
                                  (.9,.092),(1.05,.077),(1.14,.055)])
        segment(BLUE, knee, ankle, [(-.11,.066),(.065,.079),(.17,.094),(.24,.08),(.32,.086),(.39,.063)])
        if i:
            segment(WRAP,knee,ankle,[(.32,.08),(.45,.088),(.5,.069),(.54,.083),(.74,.064)])
        t = .68 if i else .34
        segment(BOOT,knee,ankle,[(t,.083),(t+.06,.089),(t+.095,.077),(.89,.064),(1.06,.066)])
        segment(STEEL,knee,ankle,[(t,.084),(t+.04,.087)])
        F = rot("X",-p["pitch"][i]) @ rot("Z",s*.1)
        part(BOOT).ball(ankle+F@V((0,-.064,-.021)), (.077,.154,.07), F)
        part(BOOT).ball(ankle+F@V((0,-.064,-.07)), (.08,.158,.021), F)

        shoulder = chest(.211*s,0,.411)
        R = C @ rot("Y",s*.34)
        mount = chest(.235*s,0,.49)
        def pad(x,y,z):
            return mount+R@V((x,y,z))
        profile(part(BOOT if i else BRASS),mount,R,
                [(-.035,.105,.092),(.002,.123,.107),(.013,.118,.101),(.017,.096,.08)])
        if i:
            for y in (-.062,-.021,.021,.062):
                rod(ROPE,pad(-.093,y,.018),pad(.095,y,.023),.018)
            for x in (-.043,.044):
                for y in (-.047,.043):
                    profile(part(STEEL),pad(x,y,.031),R,[(0,.038,.038),(.018,.037,.037)])
                    profile(part((.058,.043,.032)),pad(x,y,.049),R,[(0,.03,.03),(.006,.03,.03)])
        else:
            part((.114,.062,.019)).ball(pad(0,0,.014),(.092,.073,.01),R)
            for j in range(6):
                a = (j-2.5)*.47
                x,y = -.111*math.cos(a),.096*math.sin(a)
                rod(BRASS,pad(x,y,0),pad(x*1.36,y*1.39,-.122+.024*math.sin(j*4)),.018)
        if aim and i == 0:
            hand = shoulder+V((.043,-.565+.23*kick,.051+.234*kick))
            angle = 1.24*kick
        elif run:
            hand = shoulder+V((s*.105,-.21-s*.34*swing,-.307+.122*s*swing))
            angle = -.52+.46*s*swing
        elif i == 1 and not aim:
            hand = chest(.181,-.113,.07)
        else:
            hand = shoulder+V((s*.07,.21 if aim else -.119,-.54))
            angle = -1.33
        elbow, _ = ik(shoulder, hand,.292,.33,C@V((s*.54,.8,-.6)))
        part(SHIRT).ball(shoulder,.095)
        segment(COAT,shoulder,elbow,[(-.13,.09),(.21,.112),(.36,.091),(.47,.102),(.52,.094)])
        if i:
            segment(ARM,shoulder,elbow,[(.44,.084),(.68,.083),(.96,.06),(1.12,.048)])
            segment(WRAP,shoulder,elbow,[(.54,.09),(.61,.097),(.65,.083),(.71,.092),(.76,.085)])
            segment(ARM,elbow,hand,[(-.11,.047),(.21,.067),(.4,.063),(.82,.041),(1,.043)])
        else:
            segment(COAT,shoulder,elbow,[(.41,.088),(.65,.103),(.77,.082),(.89,.101),(1.14,.081)])
            segment(BLUE,elbow,hand,[(-.18,.075),(.11,.092),(.26,.075),(.33,.089),(.51,.072),(.74,.077),(.85,.081)])
            segment(SHIRT,elbow,hand,[(.77,.081),(.86,.082)])
            part(CANVAS).ball(elbow.lerp(hand,.55)+V((-.064,0,0)),(.015,.05,.039))
        part(ARM if i else SKIN).ball(hand,(.057,.065,.065))
        if i == 0:
            G = rot("X",-angle)
            def pistol(color,y,z,w,l,h):
                part(color,"Pistol").box(hand+G@V((0,y,z)), (w,l,h), G)
            pistol(BLACK,0,.002,.027,.04,.09)
            pistol(BLACK,-.09,.054,.032,.144,.027)
            pistol(STEEL,-.098,.087,.03,.151,.023)
            pistol(BLACK,-.223,.115,.011,.012,.01)
    # Each half has an open front, side gore and rear tail. Follow the
    # actual leg envelope, delaying the free corners behind the stride.
    for i,s in enumerate((-1,1)):
        lag = math.cos(math.tau*(f-.74)/6)*s if run else 0
        for j,length in enumerate(((.71,.77,.68),(.49,.64,.54))[i]):
            def tail(t,u):
                q = (.31,1.19,2.06)[j]+u*(.94,.92,1.10)[j]
                q += (.48*t*(1-u),.04*t*t*(1-2*u),t*t*(.075-.29*u))[j]
                hem = length-.057*abs(2*u-1)+.036*math.sin(13*u+3*j+i)
                z = .066-t*hem
                fold = .019*math.cos(q*14+.8*math.sin(t*6+i))
                radius = .208+.14*t+fold
                x = s*radius*math.sin(q)
                y = -(.176+.071*t+fold)*math.cos(q)
                knee = knees[i]-pelvis
                foot = p["feet"][i]-pelvis
                leg = knee*min(1,z/knee.z)
                if z<knee.z:
                    leg = knee.lerp(foot,min(1,(z-knee.z)/min(-.01,foot.z-knee.z)))
                if j==0:
                    y += min(0,leg.y)*max(.1,math.cos(q))+.07*t*lag
                    x = s*max(abs(x),leg.x*s+.114*t if y>leg.y-.11 else 0)
                elif j==1:
                    y += t*(.052*lag+.044*run)+u*u*max(0,leg.y)*min(1,t*3)*.64
                else:
                    y += max(0,leg.y)*min(1,t*3)*(.79-.24*u)+t*(.012*run+.012*lag)
                # Keep stains in fabric coordinates throughout the stride.
                col = dye(1434-424*s*radius*math.sin(q),369-440*z,COAT)
                light = 1.46+.52*math.sin(6*q+2*t)
                col = tuple(c*light for c in col)
                if (not i and j==0 and .43<t<.68 and .22<u+.16*t<.78 or
                    i and j==2 and .36<t<.57 and .28<u<.71):
                    col = (.328,.282,.236)
                if t>.86+.05*math.sin(12*u+j):
                    col = tuple(.42*c+.58*d for c,d in zip(col,(.105,.067,.04)))
                if t>.97 or u==0 or u==1:
                    col = tuple(v*.48 for v in col)
                return pelvis+V((x,y,z+.13*t*t*run)),col
            panel(22,12,tail)
    # Hip kit hangs below the belt.
    bag = chest(-.17,-.139,-.036)
    part(CANVAS).box(bag,(.092,.071,.106),C)
    part(WRAP).box(bag+C@V((0,-.061,.045)),(.094,.021,.051),C)
    part(BOOT).box(bag+C@V((0,-.077,.008)),(.016,.012,.055),C)
    bottle = chest(-.231,.05,-.035)
    part(GREY).ball(bottle,(.068,.073,.106),C)
    part(STEEL).box(bottle+C@V((0,0,.097)),(.027,.027,.028),C)
    part(BOOT).box(bottle,(.07,.074,.014),C)
    hilt = chest(.209,-.12,.02)
    tip = pelvis+V((.32,.104+.14*run,-.33))
    rod(BOOT,hilt,tip,.043)
    rod(GOLD,hilt,hilt.lerp(tip,.09),.053)
    rod(BOOT,hilt,hilt.lerp(tip,-.31),.024)
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,"Z") @ Matrix.Scale(METER,4)
    # Fit the stocky concept to the narrower original silhouette at the fixed camera scale.
    W = W @ Matrix.Diagonal((.85, .91, .92, 1))
    fabric = cloth_material("Twill",.86)
    fabric.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .14
    for name,piece,c in (("Greatcoat",cloth,colors),("Peaked cap",cap,capcolors)):
        coloured_mesh(name,piece.v,piece.f,np.array(c),fabric,W)
    for (group,col), piece in parts.items():
        mat = material(str(col),col,.84,var=.62,scale=10,bump=.08)
        mat.node_tree.nodes["Gamma"].inputs["Gamma"].default_value = 1.54 if col in (SHIRT,BLUE,COAT) else .68
        mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .14
        mesh_object(group,piece.v,piece.f,mat,col not in (STEEL,GOLD,CANVAS,BOOT)).matrix_world = W


def sheet(kind):
    return os.path.join(OUT,"general_"+kind+".png")


def draw(kind):
    sc = reset()
    short_shadows()
    preview = kind == "preview"
    rows = [('idle',0),('aim',0),('run',4),('run',0)] if preview else [(kind,i) for i in range(TABLES[kind][1])]
    dirs = [0,2,3,4] if preview else range(8)
    for row,(action,f) in enumerate(rows):
        for col,d in enumerate(dirs):
            general(action,f,d,ground(col*CW+AX,row*CH+AY+(2 if action=="run" else 3)))
    w,h = len(dirs)*CW,len(rows)*CH
    X,Y = w*PX+20,h*PX/SE+20
    mesh_object("ground",[(-20,-Y,0),(X,-Y,0),(X,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(sheet(kind)),8 if preview else 32,transparent=True)
    if preview:
        a = load(sheet(kind),vivid=1.03,contrast=1.04)
        rgb = np.minimum(255,a[...,2::-1]+(1-a[...,3:4]/255)*[195,160,112]).astype(np.uint8)
        tiles = [rgb[r*208+36:r*208+164,c*224+28:c*224+156]
                 for r,c in ((0,0),(0,3),(0,1),(2,2))]
        line = np.hstack(tiles)
        board = np.vstack([np.hstack(tiles[:2]),np.hstack(tiles[2:])])
        K.png(sheet("proof"),1024,1152,np.vstack([board.repeat(4,0).repeat(4,1),
              np.hstack([line, np.hstack([rgb[244:372,c*224+28:c*224+156] for c in range(4)])])]).tobytes())


def review(data,keys,origins):
    import subprocess
    out = K.R+"art/prototype/out/general_"
    base = K.R+"art/design/general/"
    sand = [195,160,112]

    def tile(blob,j):
        key = keys[j]
        ox,oy = origins[key]
        record = struct.unpack_from("<4I4iI",blob,20+j*36)
        assert key==record[:4]
        x,y,w,h,pos = record[4:]
        pixels = np.frombuffer(blob,np.uint8,4*w*h,pos).reshape(h,w,4)
        buf = np.full((180,200,3),sand,np.uint8)
        x,y = 96+x-4*ox,112+y-4*oy
        dst = buf[y:y+h,x:x+w]
        dst[:] = np.minimum(255,pixels[...,2::-1]+dst*(1-pixels[...,3:]/255))
        # Keep the entire muzzle in west-facing shots and the boots in
        # long strides. Keep the same crop for neighbouring frames.
        left = 26 if j in range(28,32) or j in range(72,78) else 40
        top = 23 if j>=36 else 14
        return buf[top:top+128,left:left+128]

    tiles = [tile(data,i) for i in range(len(keys))]
    for i in range(0,len(keys),12):
        strip = np.vstack([np.hstack(tiles[j:j+4]) for j in range(i,i+12,4)])
        K.png(out+"detail%d.png"%(i//12),2048,1536,strip.repeat(4,0).repeat(4,1).tobytes())
    old = out+"pass1.hds"
    if not os.path.exists(old):
        return
    previous = open(old,"rb").read()
    bmp = out+"goal.bmp"
    subprocess.run(["sips","-s","format","bmp",base+"gameview.png","--out",bmp],check=True)
    b = open(bmp,"rb").read()
    offset = struct.unpack_from("<I",b,10)[0]
    w,h,_,bits = struct.unpack_from("<iiHH",b,18)
    goal = np.frombuffer(b,np.uint8,w*abs(h)*(bits//8),offset).reshape(abs(h),w,-1)[:,:,2::-1]
    if h>0:
        goal = goal[::-1]
    board = np.full((1152,2032,3),sand,np.uint8)
    board[:1024,:1008] = goal[:,:1008]
    for k,j in enumerate((2,0,1,54)):
        x,y = 1008+k%2*512,k//2*512
        board[y:y+512,x:x+512] = tiles[j].repeat(4,0).repeat(4,1)
        x = k*508+126
        board[1024:,x:x+128] = tile(previous,j)
        board[1024:,x+128:x+256] = tiles[j]
    K.png(out+"board.png",2032,1152,board.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",
                    out+"board.png","--out",base+"wasteland.jpg"],check=True)


def check():
    import subprocess
    src = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    base = src.tab("MOBD")[MOBD]
    palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1],np.uint8)
    data = open(K.R+"bin/HD/general.hds","rb").read()
    magic,version,scale,count,team = struct.unpack_from("<4s4I",data)
    assert (magic,version,scale)==(b"KHDS",1,4)
    index = {}
    for j in range(count):
        record = struct.unpack_from("<4I4iI",data,20+j*36)
        index[record[:4]] = record[4:]
    canvas = np.full((1600,1600,3),[195,160,112],np.uint8)
    origins = {}
    used = set()
    row = 0
    for kind,(off,n) in TABLES.items():
        for f in range(n):
            for slot in range(16):
                frame = src.u(src.u(base+off+4*slot)+4+4*f)
                ox,oy,_,image = struct.unpack_from("<iiII",src.d,frame)
                w,h,v = K.raw_hash(src,image)
                key = (v,w,h,src.u(image+4)&1)
                x,y,W,H,pos = index[key]
                origins[key] = (ox,oy)
                used.add(key)
                pix = np.frombuffer(data,np.uint8,4*W*H,pos).reshape(H,W,4)
                mask = np.frombuffer(data,np.uint8,W*H,pos+4*W*H).reshape(H,W)
                assert ((mask>128)&(pix[...,3]>200)).sum()>100
                if slot%2 or (f and slot not in (4,10)):
                    continue
                r,c = divmod(row,4)
                row += 1
                tile = canvas[r*160:(r+1)*160,c*400:c*400+400]
                tile[:,0] = tile[0,:] = [179,145,99]
                u,b = 94-4*ox,{0:99,8:86}.get(slot,94)-4*oy
                original = np.frombuffer(src.sprite(image)[2],np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
                area = tile[b:b+h*4,u:u+w*4]
                area[original!=0] = palette[original[original!=0]]
                left,top = u+146+x,b+y
                assert left >= 0 and top >= 0 and left+W <= 400 and top+H <= 160
                dest = tile[top:top+H,left:left+W]
                dest[:] = np.minimum(255,pix[...,2::-1]+dest*(1-pix[...,3:]/255))
    assert row == 40
    assert len(used)==len(index)==count
    png = K.R+"art/prototype/out/general_check.png"
    K.png(png,1600,1600,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",png,"--out",
                    K.R+"art/design/general/check.jpg"],check=True)
    review(data,list(index),origins)
    print(count,"sprites verified")


if __name__ == "__main__":
    if STEP in TABLES or STEP == "preview":
        draw(STEP)
    if STEP == "all":
        for action in TABLES:
            draw(action)
    if STEP in ("pack", "all"):
        pack = Pack()
        for kind,(off,n) in TABLES.items():
            pixels = load(sheet(kind), vivid=1.03,contrast=1.04)
            for d in ([0,2,4,6] if kind=="idle" else range(8)):
                for f in range(n):
                    pack.add(kind,MOBD,off+8*d,d,f,pixels,d,f,(CW,CH),(AX,AY))
        # El Presidente uses this very same MOBD and the same tables.
        pack.save("general",also=[(MOBD,off) for off,n in TABLES.values()])

    if STEP == "check":
        check()
