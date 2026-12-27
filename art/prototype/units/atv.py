"""Survivors ATV. Queue Blender with preview, body, gun, pack in that order."""
import os
import sys
import struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from vehicles import Mesh, place, grid_faces
from hdpack import Pack, load
import kknd_assets as K

BLUE = (.007, .086, .46)
EDGE = (.015, .115, .57)
STEEL = (.104, .096, .089)
SILVER = (.155, .148, .14)
IRON = (.047, .043, .041)
BLACK = (.013, .012, .011)
RUST = (.18, .056, .019)
DUST = (.095, .064, .039)
NAVY = (.004, .032, .155)
W = Matrix.Scale(PX, 4)
BODY = ((72, 68), (32, 39))
GUN = ((56, 56), (28, 30))
DESIGN = os.path.join(K.R, "art/design/atv")


def box(m, center, size, color):
    p, r = np.array(center), np.array(size) / 2
    m.box(p-r, p+r, color)


def shell(m, sections, color):
    # Chamfered cross sections traced from side and plan. Follow the top from left to right.
    verts = []
    for y, width, top, bottom, chamfer in sections:
        for s, z in [(-.64, top), (.64, top), (1, top-chamfer), (.94, bottom+1),
                     (.62, bottom), (-.62, bottom), (-.94, bottom+1), (-1, top-chamfer)]:
            verts.append((width*s, y, z))
    if color == BLUE:
        color = [BLUE, BLUE, NAVY, IRON, IRON, IRON, IRON, NAVY] * len(sections)
    m.add(verts, grid_faces(len(sections), 8), color)


def tyres(frame):
    rubber, lugs, metal = Mesh(), Mesh(), Mesh()
    rng = np.random.default_rng(19)
    for side in (-1, 1):
        x = 11.95 * side
        for index, y in enumerate((-10.9, 1, 12.9)):
            z = 5.78
            phase = (index + frame*1.5)*math.pi/16
            def point(u, r, a):
                return (x+side*u, y+r*math.sin(a), z+r*math.cos(a))
            def ring(profile, color, count=48):
                verts = [point(u, r, a*math.tau/count) for u,r in profile for a in range(count)]
                faces = grid_faces(len(profile), count)
                metal.add(verts, [q[::-1] for q in faces] if side>0 else faces, color)
            ring([(-4,2),(-3.9,4.35),(-3,5.25),(3,5.25),(3.9,4.35),(4,2)], (.022,.019,.017))
            ring([(3.95,2.55),(4.25,2.46),(4.25,2.05),(4.02,1.85)], SILVER)
            ring([(4.06,1.9),(4.15,1.8)], IRON)
            ring([(4.1,1.17),(4.62,.97),(4.76,.52)], SILVER)
            for j in range(6):
                box(metal, point(4.24,1.55,phase+j*math.pi/3), (.25,.34,.34), SILVER)
            for j in range(16):
                for half in (-1,1):
                    a = phase+j*math.pi/8 + half*.063
                    verts = [point(half*u,r,a+t) for u in (.06,2.98)
                             for r in (5.03,5.78) for t in (-.125,.125)]
                    faces = [(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
                    lugs.add(verts, faces if side*half<0 else [q[::-1] for q in faces],
                             np.array(DUST if (j+3*index+half)%9==0 else (.048,.039,.032))*rng.uniform(.74,1.22))
                # Shoulder lugs
                a = phase+j*math.pi/8
                verts = [point(u,r,a+t) for u in (3,4.08) for r in (3.65,4.93) for t in (-.12,.12)]
                lugs.add(verts, faces if side<0 else [q[::-1] for q in faces], (.036,.029,.024))
            rubber.tube([(0,y,z),(x,y,z)], 1.55, IRON)
    rubber.out("axles", W)
    metal.out("wheels", W, .65)
    lugs.out("tread", W, .85, 0, False, .12)


def deck(fittings, tubes):
    # Shallow hatch behind the gun, with a recessed latch and hinge pins.
    box(fittings,(0,9.22,19.73),(7.4,4.2,.14),BLACK)
    box(fittings,(0,9.22,19.82),(6.85,3.65,.17),NAVY)
    box(fittings,(0,9.22,19.9),(6.35,3.16,.11),BLUE)
    box(fittings,(0,10.14,19.98),(2.48,.64,.13),IRON)
    for s in (-1,1):
        box(fittings,(s*2.32,7.47,19.96),(1.48,.62,.34),STEEL)
        box(fittings,(s*2.95,7.47,19.98),(.32,.66,.38),RUST)
        for y in (-2.53, 3.99, 10.9):
            tubes.tube([(s*4.55,y,19.73),(s*7.26,y,17.33)],.135,BLACK)
        for y in (-1.7, 5.1, 9.95):
            box(fittings,(s*4.03,y,19.73),(.48,.48,.19),STEEL)
        box(fittings,(s*3.47,-14.68,13.52),(.32,3.67,.18),IRON)
    box(fittings,(0,-2.58,19.72),(9.08,.32,.11),BLACK)
    box(fittings,(0,11.57,19.72),(9.08,.29,.11),IRON)

    # Follow the two slopes of the tapered tail without changing its profile.
    def tail(x,y,h):
        return (x,y,19.7-.3125*(y-11.6)+h)
    for y0,y1,w0,w1,h,c in [(11.8,16.76,4.09,1.52,.045,BLACK),
                            (12.12,16.35,3.64,1.43,.083,NAVY),
                            (12.42,16.09,3.21,1.31,.12,BLUE)]:
        fittings.add([tail(-w0,y0,h),tail(w0,y0,h),tail(w1,y1,h),tail(-w1,y1,h)],
                     [(0,1,2,3)],c)
    for y,w in [(13.1,2.33),(14.08,1.77),(15.06,1.21)]:
        tubes.tube([tail(-w,y,.15),tail(w,y,.15)],.22,IRON)
    for s in (-1,1):
        tubes.tube([tail(s*3.8,12.15,.12),tail(s*3,13.62,.12)],.17,STEEL)
        tubes.tube([tail(s*3.8,12.15,.13),tail(s*3.52,12.68,.13)],.19,RUST)

    # Irregular flakes on the roof and oil seeping from the turret bearing.
    rng = np.random.default_rng(41)
    def stain(x,y,z,rx,ry,color):
        points = [(x,y,z)]
        for i in range(15):
            angle = math.tau*i/15
            r = rng.uniform(.48,1.23)
            points.append((x+rx*r*math.cos(angle),y+ry*r*math.sin(angle),z))
        fittings.add(points,[(0,i+1,1+(i+1)%15) for i in range(15)],color)
    for s in (-1,1):
        for y in (-2.1, .8, 5.3, 7.6, 10.8):
            x = s*rng.uniform(3.82,4.28)
            stain(x,y,19.739,.44,.88,IRON)
            stain(x,y+.29,19.75,.24,.43,SILVER)
        stain(s*2.61,7.68,19.97,.66,.68,RUST)
    stain(-2.73,4.63,19.735,1.09,1.82,BLACK)
    stain(-3.41,5.96,19.736,.44,.62,IRON)
    stain(1.79,10.92,19.97,1.19,.32,STEEL)


def body(frame):
    tyres(frame)
    armor, fittings, tubes = Mesh(), Mesh(), Mesh()
    # Sheet columns 36..802, ground row 390. Broaden the hull for the original sprite footprint.
    shell(armor, [(-18.1,4.45,12,5.6,1),(-16.9,5.35,13.1,5,1),
                  (-10,6.7,13.9,4.3,1.3),(-3,7.25,19.7,4.3,2.4),
                  (11.6,7.2,19.7,5,2.4),(14,5.4,18.95,6,2),
                  (18.6,.6,17.15,14.4,.6)], BLUE)
    shell(fittings,[(-11.35,5.4,14.35,11.8,.7),(-7.7,6.55,17.55,12,1.45),
                    (-3.5,6.65,19.65,12,2)], SILVER)
    shell(fittings,[(-9.8,4.4,16.23,14,.66),(-8.45,5.1,17.45,14,.8),
                    (-7,5.2,17.8,14,1)], BLACK)
    box(fittings,(0,-14.5,14.1),(5.45,3.7,1.97),SILVER)
    box(fittings,(0,-16.38,14.1),(4.6,.24,1.25),BLACK)
    box(fittings,(0,-16.54,14.1),(4.6,.22,.2),STEEL)
    box(fittings,(0,4.45,19.76),(5,4.7,.68),STEEL)
    tubes.tube([(0,4.45,20),(0,4.45,20.5)],1.95,IRON,24)
    box(fittings,(0,0,5.1),(10.6,28,4.45),IRON)
    for s in (-1,1):
        tubes.tube([(0,-19.65,7),(s*4.9,-19.65,7),(s*6,-19.5,8),
                    (s*6,-19.5,10.4),(s*5,-19.65,11.1),(0,-19.65,11.1)],.54,IRON)
        tubes.tube([(s*3,-17,6),(s*3,-19.65,7),(s*3,-19.65,11),(s*3,-17,12)],.48,STEEL)
        tubes.tube([(s*4.54,-2.7,19.68),(s*4.54,11.6,19.68),(s*.42,18.55,17.12)],.115,EDGE)
        for y in (.55,7.5):
            box(fittings,(s*7.14,y,15.48),(.66,6.32,3.65),STEEL)
            box(fittings,(s*7.51,y,15.48),(.24,5.55,2.86),BLACK)
            for z in (14.8,15.65,16.5):
                box(fittings,(s*7.74,y,z),(.52,5.4,.29),STEEL)
    deck(fittings, tubes)
    lift = W @ Matrix.Translation((0,0,-2.15*frame))
    armor.out("enamel",lift,.58,.1,False,.19)
    fittings.out("trim",lift,.60,.29,False,.14)
    tubes.out("rails",lift,.45,.29)


def gun():
    m, t = Mesh(), Mesh()
    box(m,(0,.85,4.25),(6.35,15.35,5.25),(.066,.063,.060))
    box(m,(0,.85,6.98),(4.5,13,.52),(.102,.096,.089))
    box(m,(0,-2.49,7.25),(4.42,.34,.09),BLACK)
    box(m,(-2.13,.27,7.26),(.28,2.14,.12),STEEL)
    box(m,(1.91,5.77,7.26),(.59,1.66,.09),RUST)
    for y in (3.6,4.5,5.4):
        box(m,(0,y,7.24),(3.25,.39,.14),IRON)
    box(m,(0,8.62,4.2),(5.45,.85,4.2),IRON)
    box(m,(0,-7.8,4.22),(4.6,2.6,3.9),IRON)
    for s in (-1,1):
        box(m,(s*3.23,.8,4.83),(.53,13,.99),SILVER)
        for y in (-5.1,6.8):
            box(m,(s*2,y,7.3),(.5,.5,.24),SILVER)
    t.tube([(0,0,-.75),(0,0,2.55)],2.46,IRON,24)
    t.tube([(0,-9,4.2),(0,-20.6,4.2)],1.01,IRON,20)
    t.tube([(0,-20,4.2),(0,-20.68,4.2)],1.13,STEEL,20)
    t.tube([(0,-20.65,4.2),(0,-20.8,4.2)],.82,BLACK)
    m.out("receiver",W,.55,.32,False,.34)
    t.out("barrel",W,.38,.34)


def draw(step):
    preview = step == "preview"
    sc = reset()
    dirs = [0,4,6,8] if preview else range(16)
    (cw,ch),(ax,ay) = GUN if step=="gun" else BODY
    rows = 2 if step=="body" else 1
    for row in range(rows):
        spots = [(math.pi-d*math.pi/8,ground(i*cw+ax,row*ch+ay)) for i,d in enumerate(dirs)]
        place(gun if step=="gun" else lambda: body(row),spots)
        if preview:
            place(gun,[(a,p+Matrix.Rotation(a,3,"Z") @ Vector((0,.445,2))) for a,p in spots])
    if step!="gun":
        mesh_object("sand",[(-20,-60,0),(150,-60,0),(150,20,0),(-20,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*cw,rows*ch,4)
    render(sc,"atv_"+step+".png",6 if preview else 24,transparent=True)


if sys.argv[-1] in ("body","gun","preview"):
    draw(sys.argv[-1])


def check(pack):
    """Resolve every lookup against the serialized data, including mirrored and idle aliases."""
    import subprocess
    data = open(K.R+"bin/HD/atv.hds","rb").read()
    assert struct.unpack_from("<4s3I",data)==(b"KHDS",1,4,48)
    records = {}
    for i in range(48):
        rec = struct.unpack_from("<4I4iI",data,20+i*36)
        records[rec[:4]] = rec[4:]
    L = pack.L
    mobd = L.tab("MOBD")[1]
    pal = np.array(pack.pal)
    canvas = np.full((1540,1600,3), (201,168,115),np.uint8)
    used = set()

    def draw_pair(t,d,f,cx,cy,overlay=False):
        start = L.u(mobd+t+4*d)
        assert (start+4*(3 if t==1024 else 2)) not in L.ptr
        frame = L.u(start+4+4*f)
        ox,oy,_,image = struct.unpack_from("<4i",L.d,frame)
        w,h,px,flags,_ = L.sprite(image)
        key = (K.raw_hash(L,image)[2],w,h,flags&1)
        used.add(key)
        dx,dy,cw,ch,pos = records[key]
        base = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        x,y = cx-4*ox,cy-4*oy
        a = canvas[y:y+4*h,x:x+4*w]
        a[base!=0] = pal[base[base!=0]]
        b = np.frombuffer(data,np.uint8,4*cw*ch,pos).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,pos+4*cw*ch)
        if t!=768:
            assert np.count_nonzero(mask>128)>700
        x += 192+dx
        y += dy
        a = canvas[y:y+ch,x:x+cw]
        a[:] = np.minimum(255,b[:,:,2::-1]+a*(1-b[:,:,3:]/255))
        if overlay:
            slot,u,v = struct.unpack_from("<3i", L.d,L.u(frame+24))
            assert slot==0
            draw_pair(768,d,0,cx+u//64,cy+v//64)

    for d in range(16):
        x = 89+400*(d%4)
        draw_pair(896,d,0,x,125+200*(d//4),True)
        draw_pair(768,d,0,x,880+130*(d//4))
        for f in (0,1):
            frame = L.u(L.u(mobd+1024+4*d)+4+4*f)
            image = L.u(frame+12)
            w,h,v = K.raw_hash(L,image)
            used.add((v,w,h,L.u(image+4)&1))
    for i,d in enumerate((4,6)):
        for f in (0,1):
            draw_pair(1024,d,f,89+800*i+400*f,1445,True)
    assert used == records.keys()
    path = os.path.join(OUT,"atv_check.png")
    K.png(path,1600,1540,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","95",path,
                    "--out",os.path.join(DESIGN,"check.jpg")],check=True)


def pack():
    p = Pack()
    hull = load(os.path.join(OUT,"atv_body.png"),vivid=1.15,contrast=1.17,blue=1.5)
    weapon = load(os.path.join(OUT,"atv_gun.png"),vivid=1.05,contrast=1.18,blue=5)
    for d in range(16):
        for t,f in [(1024,0),(1024,1),(896,0)]:
            p.add("atv",1,t+4*d,d,f,hull,d,f,*BODY)
        p.add("gun",1,768+4*d,d,0,weapon,d,0,*GUN)
    assert len(p.found)==48
    p.save("atv")
    check(p)


if sys.argv[-1]=="pack":
    pack()
