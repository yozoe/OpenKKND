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
    from rifleman import grid_faces
    from hdpack import Pack, load
    V = Vector

TABLES = dict(idle=(1344, 1), aim=(1408, 4), run=(1472, 6))
CW, CH, AX, AY = 56, 52, 21, 32
MOBD = 0x15
BLUE = (.025, .18, .70)
SHIRT = (.015, .061, .32)
GOLD = (.61, .29, .005)
SKIN = (.68, .29, .135)
BLACK = (.015, .012, .011)
BOOT = (.017, .019, .026)
STEEL = (.047, .048, .049)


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
    def part(color):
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

    # Traced from columns 320 and 765, belt row 405, shoulder row 195.
    body = [(.10,.152,.127),(.14,.176,.138),(.17,.165,.134),
            (.26,.191,.151),(.36,.21,.166),(.438,.226,.142),
            (.48,.187,.12),(.524,.084,.09)]
    profile(part(SHIRT), pelvis, C, body)
    profile(part(GOLD), pelvis, C, [(.05,.17,.139),(.057,.176,.145),
                                    (.11,.176,.145),(.118,.17,.14)])
    part(STEEL).box(chest(0,-.145,.085), (.048,.014,.039), C)
    part(GOLD).box(chest(0,-.16,.085), (.039,.01,.031), C)
    # Wrap a ribbon over the chest and back, interpolating the same cross sections.
    for s in (-1, 1):
        ribbon = part(GOLD)
        start = len(ribbon.v)
        for j in range(33):
            t = j/32
            z = .109 + .384*t
            w, h = [np.interp(z, np.array(body)[:,0], col) for col in np.array(body).T[1:]]
            for i in range(9):
                x = (.73-1.46*t)*w + (i-4)*.012
                y = s*(h+.009)*math.sqrt(max(.01,1-(x/(w+.008))**2))
                ribbon.v.append(chest(x,y,z))
                if i and j:
                    k = start+j*9+i
                    face = (k-10,k-9,k,k-1)
                    ribbon.f.append(face if s < 0 else face[::-1])
    part(BLUE).ball(pelvis, (.187,.141,.135), C)
    part(SKIN).ball(chest(0,0,.526), (.078,.08,.107), C)
    H = rot("X", .08 if run else -.06)
    head = chest(0,-.028,.636)
    def face(x,y,z):
        return head + H @ V((x,y,z))
    profile(part(SKIN), head, H, [(-.11,.055,.083),(-.078,.083,.107),
                                   (.008,.092,.115),(.097,.087,.104)])
    part(BLACK).ball(face(0,.043,.027), (.101,.089,.109), H)
    part(SKIN).ball(face(0,-.113,-.012), (.022,.031,.029), H)
    for s in (-1,1):
        part(SKIN).ball(face(s*.093,0,0), (.019,.024,.034), H)
        part(BLACK).ball(face(s*.041,-.105,.014), (.047,.022,.034), H)
        part(BLACK).ball(face(s*.021,-.112,-.041), (.033,.012,.013), H @ rot("Y",s*.31))
    # Peaked cap, high front and overhanging lacquered bill.
    profile(part(SHIRT), head, H, [(.048,.104,.123),(.101,.119,.129)])
    part(BOOT).ball(face(0,-.103,.05), (.111,.09,.018), H @ rot("X",.15))
    profile(part(BLUE), face(0,-.012,.116), H @ rot("X",-.21),
            [(-.04,.11,.12),(-.008,.142,.157),(.018,.138,.15),(.044,.097,.11),(.054,.035,.04)])
    part(GOLD).ball(face(0,-.155,.119), (.026,.014,.031), H)
    for i,s in enumerate((-1,1)):
        hip = pelvis + V((s*.092,0,0))
        ankle = p["feet"][i]
        knee, _ = ik(hip, ankle, .428,.427,V((s*.16,-1,.06)))
        segment(BLUE, hip, knee, [(-.11,.081),(.17,.106),(.5,.098),(.8,.077),
                                  (.9,.092),(1.05,.077),(1.14,.055)])
        segment(BLUE, knee, ankle, [(-.11,.066),(.065,.079),(.17,.094),(.24,.08),(.32,.086),(.39,.063)])
        segment(BOOT, knee, ankle, [(.34,.078),(.39,.081),(.43,.077),(.8,.057),(1.06,.066)])
        F = rot("X",-p["pitch"][i]) @ rot("Z",s*.1)
        part(BOOT).ball(ankle+F@V((0,-.064,-.021)), (.077,.154,.07), F)
        part(BOOT).ball(ankle+F@V((0,-.064,-.07)), (.08,.158,.021), F)

        shoulder = chest(.211*s,0,.411)
        part(GOLD).ball(chest(.204*s,0,.487), (.089,.071,.028), C @ rot("Y",s*.23))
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
        segment(SHIRT,shoulder,elbow,[(-.09,.086),(.26,.1),(.58,.088)])
        segment(BLUE,shoulder,elbow,[(.46,.096),(.62,.094)])
        segment(SKIN,shoulder,elbow,[(.55,.074),(.69,.08),(.96,.055),(1.1,.049)])
        segment(SKIN,elbow,hand,[(-.11,.047),(.21,.067),(.4,.063),(.82,.041),(1,.043)])
        part(SKIN).ball(hand,(.057,.065,.065))
        if i == 0:
            G = rot("X",-angle)
            def pistol(color,y,z,w,l,h):
                part(color).box(hand+G@V((0,y,z)), (w,l,h), G)
            pistol(BLACK,0,.002,.027,.04,.09)
            pistol(BLACK,-.09,.054,.032,.144,.027)
            pistol(STEEL,-.098,.087,.03,.151,.023)
            pistol(BLACK,-.223,.115,.011,.012,.01)
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,"Z") @ Matrix.Scale(METER,4)
    # Fit the stocky concept to the narrower original silhouette at the fixed camera scale.
    W = W @ Matrix.Diagonal((.85, .91, .92, 1))
    for col, piece in parts.items():
        mat = material(str(col),col, .47 if col == BOOT else .76, var=.19)
        if col in (GOLD, SKIN):
            mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .16
        mesh_object("General",piece.v,piece.f,mat,col != STEEL).matrix_world = W


def sheet(kind):
    return os.path.join(OUT,"general_"+kind+".png")


def draw(kind):
    sc = reset()
    short_shadows()
    preview = kind == "preview"
    rows = [('idle',0),('aim',0),('aim',1),('run',0)] if preview else [(kind,i) for i in range(TABLES[kind][1])]
    dirs = [0,2,3,4] if preview else range(8)
    for row,(action,f) in enumerate(rows):
        for col,d in enumerate(dirs):
            general(action,f,d,ground(col*CW+AX,row*CH+AY+(2 if action=="run" else 3)))
    w,h = len(dirs)*CW,len(rows)*CH
    X,Y = w*PX+20,h*PX/SE+20
    mesh_object("ground",[(-20,-Y,0),(X,-Y,0),(X,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(sheet(kind)),8 if preview else 32,transparent=True)


if STEP in TABLES or STEP == "preview":
    draw(STEP)
if STEP == "all":
    for action in TABLES:
        draw(action)
if STEP in ("pack", "all"):
    pack = Pack()
    for kind,(off,n) in TABLES.items():
        pixels = load(sheet(kind), vivid=1.23,contrast=1.18)
        for d in ([0,2,4,6] if kind=="idle" else range(8)):
            for f in range(n):
                pack.add(kind,MOBD,off+8*d,d,f,pixels,d,f,(CW,CH),(AX,AY))
    # El Presidente uses this very same MOBD and the same tables.
    pack.save("general",also=[(MOBD,off) for off,n in TABLES.values()])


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
    print(count,"sprites verified")


if STEP == "check":
    check()
