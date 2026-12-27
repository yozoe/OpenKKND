"""Giant beetle. Run reference/check with numpy Python, preview/walk/attack/pack through the Blender queue."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "giant_beetle"
D = K.R + "art/design/" + NAME + "/"
L = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
PAL = np.array(K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
M = L.tab("MOBD")[4]
IDLE, FIRE, WALK = 2424, 2488, 2552
step = sys.argv[-1]

def frame(t,d,f):
    p = L.u(M+t+4*d)
    o = L.u(p+4+4*f)
    x,y = struct.unpack_from("<ii",L.d,o)
    im = L.u(o+12)
    w,h,v = K.raw_hash(L,im)
    return (v,w,h,L.u(im+4)&1),x,y,np.frombuffer(L.sprite(im)[2],np.uint8).reshape(h,w)

def original(a,t,d,f,x,y,s):
    k,ox,oy,q = frame(t,d,f)
    q = q.repeat(s,0).repeat(s,1)
    x,y = x-ox*s,y-oy*s
    b = a[y:y+len(q),x:x+q.shape[1]]
    b[q>0] = PAL[q[q>0]]

if step == "reference":
    a = np.full((6*352,4*376,3),155,np.uint8)
    for i in range(24):
        t,d,f = (IDLE,i,0) if i<16 else (FIRE if i<20 else WALK,4,[0,1,2,3,0,2,5,7][i-16])
        original(a,t,d,f,188+i%4*376,152+i//4*352,4)
    K.png(D+"original.png",a.shape[1],len(a),a.tobytes())
    sys.exit()

def count(t,d):
    p = L.u(M+t+4*d)+4
    n = 0
    while p+4*n in L.ptr:
        n += 1
    return n

if step == "check":
    import subprocess
    data = open(K.R+"bin/HD/"+NAME+".hds","rb").read()
    entries = {}
    for i in range(struct.unpack_from("<I",data,12)[0]):
        k = struct.unpack_from("<4I4iI",data,20+36*i)
        entries[k[:4]] = k[4:]
    keys = set()
    for t in (IDLE,WALK,FIRE):
        for d in range(16):
            for f in range(count(t,d)):
                keys.add(frame(t,d,f)[0])
    assert keys == set(entries)
    print(len(keys),"verified")
    def pair(t,d,f):
        a = np.full((352,784,3),[193,163,119],np.uint8)
        original(a,t,d,f,184,176,4)
        k,ox,oy,_ = frame(t,d,f)
        x,y,w,h,o = entries[k]
        x,y = x+576-4*ox,y+176-4*oy
        q = np.frombuffer(data,np.uint8,h*w*4,o).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,h*w,o+4*w*h)
        assert (mask>128).sum()>1000
        b = a[y:y+h,x:x+w]
        b[:] = q[...,2::-1]+b*(1-q[...,3:]/255)
        return a
    rows = [(IDLE,d,0) for d in range(16)]
    rows += [(t,d,f) for d in (2,4) for t in (WALK,FIRE) for f in range(count(t,d))]
    a = np.full((352*12,784*5,3),[193,163,119],np.uint8)
    for i,r in enumerate(rows):
        y,x = i//5*352,i%5*784
        a[y:y+352,x:x+784] = pair(*r)
    path = K.R+"art/prototype/out/giant_beetle_compare.png"
    K.png(path,a.shape[1],len(a),a.tobytes())
    subprocess.run(["sips","-Z","1600","-s","format","jpeg","-s","formatOptions","96",path,"--out",D+"check.jpg"],check=True)
    sys.exit()

from common import *
from vehicles import Mesh, place, grid_faces
from hdpack import Pack, load
V = Vector
CELL, ANCHOR = (104,92),(46,45)
ink = (.006,.009,.014)
navy = (.009,.033,.091)
blue = (.012,.128,.41)
glint = (.045,.37,.73)
amber = (.66,.158,.033)
dust = (.21,.156,.1)

def oval(m,p,r,c,n=16):
    u,v = np.meshgrid(np.arange(n)*2*np.pi/n,np.linspace(-1.56,1.56,n//2+1))
    xyz = np.stack([np.cos(u)*np.cos(v),np.sin(u)*np.cos(v),np.sin(v)],-1)
    m.add(np.asarray(p)+xyz.reshape(-1,3)*r,grid_faces(len(u),n),c)

def elytron(m,s,z,opening):
    # Half dome, based on the overhead outline (1046..1264, 198..420).
    # Roll each half away from the centre as the dorsal sac expands.
    a,b = np.meshgrid(np.linspace(0,1.72,68),np.linspace(-1.54,1.54,100))
    rib = (.5+.5*np.cos(25*a))**6
    x = np.cos(b)*np.sin(a)
    y = np.sin(b)
    h = np.cos(b)*np.cos(a)
    tex = sheet[np.rint(309+105*y).astype(int),np.rint(1155+s*(3+100*x)).astype(int)]
    col = np.maximum(tex, [.075,.14,.21])**2.2
    col *= [0.48,.97,1.16]
    col[:, :, 1] = np.minimum(col[:, :, 1],.42)
    col *= (1+.32*rib[...,None])
    col[:,0] = navy
    col[:,-2:] = (.017,.022,.032)
    X = .12+10.3*x+.15*rib*x
    Z = 8.8*h+.17*rib*h
    angle = opening*(.38+.25*y)
    xx = 9+(X-9)*np.cos(angle)+Z*np.sin(angle)
    zz = Z*np.cos(angle)+(9-X)*np.sin(angle)
    pts = np.stack([s*xx,5.7+11.4*y,z+zz],-1)
    if s<0:
        pts,col = pts[:,::-1],col[:,::-1]
    n = a.shape[1]
    faces = [(i,i+1,i+n+1,i+n) for j in range(len(a)-1) for i in range(j*n,j*n+n-1)]
    m.add(pts.reshape(-1,3),faces,col.reshape(-1,3))
    for edge in (pts[:,0],pts[:,-1]):
        m.tube(edge,.17,navy,6)

def leg(m,s,j,phase,z):
    # Alternating tripods. Hip, knee, ankle and hooked tarsus in the local body frame.
    swing = math.sin(phase)
    lift = max(0,math.cos(phase))
    hip = V((s*[4,6,6][j],[-7,-1,6][j],z-1))
    tip = V((s*([23,30,24][j]-2*lift),[-24,0,23][j]-7*swing, .13+4*lift))
    knee = hip.lerp(tip,.45)
    knee.z = z+2+1.8*lift
    ankle = knee.lerp(tip,.74)
    ankle.z = 1.5+4*lift
    m.tube([hip,knee,ankle,tip],[1.55,1.24,.72,.05],ink)
    oval(m,knee,(1.55,1.55,1.46),ink,12)
    m.tube([hip.lerp(knee,t) for t in (.14,.28,.78,.9)],[1.48,1.8,1.62,1.14],blue)
    side = (ankle-knee).cross(V((0,0,1))).normalized()
    for i in range(3):
        a,b = [knee.lerp(ankle,(i+t)/3) for t in (.12,1.03)]
        r = 1.85-.32*i
        m.tube([a,a.lerp(b,.8),b],[r*.66,r,r*.75],blue)
        for sign in (-1,1):
            m.tube([a.lerp(b,.52)+sign*side*r*.54,b+sign*side*r,b+(b-a)*.43+sign*side*r*1.65],
                   [r*.54,r*.33,.04],navy,7)
        m.tube([a+V((0,0,r*.66)),b+V((0,0,r*.88))],[.36,.18],glint,7)
    m.tube([ankle,ankle.lerp(tip,.55)+V((0,0,.42)),tip],[.91,.63,.04],(.024,.018,.014))
    m.tube([ankle,ankle.lerp(tip,.13)],[.95,.9],(.09,.055,.034))

def beetle(f,attack=False):
    m = Mesh()
    ph = 2*math.pi*f/10 if not attack else .28
    op = [0,.37,.73,1][f] if attack else 0
    z = 8+.35*math.sin(2*ph)+op
    oval(m,(0,4,z-.4),(9.7,12,5.4),ink,32)
    for i in range(5):
        oval(m,(0,6+i*2,z-.8),(9-i*.85,3.6,5-i*.45),(.013,.013,.016),20)
    oval(m,(0,5.7,z+.45),(8.1,10.95,7.45+op*1.45),amber,36)
    if op:
        for i in range(4):
            oval(m,(0,5+3*i,z+2),(6-i*.48,3.2,5.8+op*2.3-.34*i*i),(.79,.215,.048),24)
    m.tube([(0,5.7+11.4*math.sin(t),z+8.87*math.cos(t)) for t in np.linspace(-1.5,1.56,36)],.27,amber)
    oval(m,(0,-6,z),(7.8,5.1,5.6),navy,28)
    oval(m,(0,-6.8,z+2),(7.5,4.3,4.45),blue,28)
    oval(m,(0,-12,z-.4),(5.3,4.4,4.1),ink,24)
    for s in (-1,1):
        elytron(m,s,z,op)
        oval(m,(s*4,-13.7,z+.6),(1.54,1.86,1.74),(.035,.023,.018))
        m.tube([(s*2.8,-14,z),(s*3.4,-17,z-1),(s*2.8,-19,z-2),(s,-20,z-1)],[1.4,1.16,.7,.04],navy)
        feel = [(s*(2+11*t),-15-24*t+op*3*t,z+1+6*math.sin(t*2.5)+t*math.sin(ph)*.8) for t in np.linspace(0,1,13)]
        for i in range(12):
            m.tube(feel[i:i+2],[.94-.052*i,.71-.05*i],blue if 2<=i<=7 else ink,8)
        for j in range(3):
            leg(m,s,j,ph+math.pi*(j+(s<0)),z)
    m.out("Chitin",Matrix.Scale(PX,4),.48,.14)

def path(name):
    return os.path.join(OUT,NAME+"_"+name+".png")

def draw(step,start=0):
    global sheet
    sc = reset()
    im = bpy.data.images.load(D+"sheet.png")
    sheet = np.empty(1024*1536*4,np.float32)
    im.pixels.foreach_get(sheet)
    sheet = sheet.reshape(1024,1536,4)[::-1,:,:3]
    dirs = [0,2,4,6,8] if step=="preview" else list(range(16))
    rows = [(0,False),(3,True)] if step=="preview" else [(i,step=="attack") for i in range(4 if step=="attack" else 10)]
    if step!="preview":
        rows = rows[start:start+2]
    w,h = CELL
    for r,(f,atk) in enumerate(rows):
        place(lambda:beetle(f,atk),[(math.pi*(1-atk)-d*math.pi/8,ground(i*w+45.5,r*h+52)) for i,d in enumerate(dirs)])
    mesh_object("sand",[(-20,-160,0),(200,-160,0),(200,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w*len(dirs),h*len(rows),4)
    render(sc,os.path.basename(path(step+str(start))),6,True)
if step=="preview":
    draw(step)
for kind,n in [("walk",10),("attack",4)]:
    if step in (kind,"all"):
        for start in range(0,n,2):
            draw(kind,start)
if step in ("all","pack"):
    pack = Pack()
    for t,name in [(WALK,"walk"),(FIRE,"attack"),(IDLE,"walk")]:
        pixels = np.concatenate([load(path(name+str(i)),vivid=1.15,contrast=1.15) for i in range(0,4 if t==FIRE else 10,2)])
        for d in range(16):
            for f in range(count(t,d)):
                row = min(f,3,10-f) if t==FIRE else round(f*10/count(t,d))
                if t==IDLE and frame(t,d,f)[0] in pack.found:
                    continue
                pack.add(NAME,4,t+4*d,d,f,pixels,d,row,CELL,ANCHOR)
    pack.save(NAME)
