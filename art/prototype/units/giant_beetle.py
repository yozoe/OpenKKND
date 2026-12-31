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

def gallery(trial):
    import subprocess
    out = K.R+'art/prototype/out/'+NAME+'_'
    def sips(*args):
        subprocess.run(['sips',*args],check=True,stdout=subprocess.DEVNULL)
    def save(a,name):
        K.png(out+name+'.png',a.shape[1],len(a),a.tobytes())
        sips('-s','format','jpeg','-s','formatOptions','97',out+name+'.png','--out',D+name+'.jpg')
    def read(path):
        b = open(path,'rb').read()
        return b,{k[:4]:k[4:] for k in struct.iter_unpack('<4I4iI',b[20:20+36*struct.unpack_from('<I',b,12)[0]])}
    def blank(h,w):
        return np.full((h,w,3),(196,163,118),np.uint8)
    def tile(data,d):
        a = blank(336,384)
        if data is None:
            original(a,IDLE,d,0,192,156,4)
        else:
            k,x,y,_ = frame(IDLE,d,0)
            b,lookup = data
            dx,dy,w,h,o = lookup[k]
            u,v = 192+dx-4*x,156+dy-4*y
            p = np.frombuffer(b,np.uint8,w*h*4,o).reshape(h,w,4)
            a[v:v+h,u:u+w] = np.clip(p[...,2::-1]+a[v:v+h,u:u+w]*(1-p[...,3:]/255),0,255)
        return a
    oldpath = out+'pass1.hds'
    if not os.path.exists(oldpath):
        oldpath = K.R+'art/prototype/out/queue/'+NAME+'-v1.hds'
    newpath = out+'trial.hds' if trial else K.R+'bin/HD/'+NAME+'.hds'
    old,new = read(oldpath),read(newpath)
    def args(path,data):
        return path+':'+','.join(str(list(data[1]).index(frame(IDLE,d,0)[0])) for d in (0,2))
    subprocess.run([sys.executable,K.R+'art/prototype/ground_check.py',D+('review/trial-grounds.png' if trial else 'grounds.png'),
                    args(oldpath,old),args(newpath,new),*[K.R+'bin/HD/'+unit+'.hds:0,2' for unit in ('berserker','bazooka','mekanik','oil_tanker')]],check=True)
    a = blank(1344+504,3072)
    sips('-z','1024','1536','-s','format','bmp',D+'gameview.png','--out',out+'goal.bmp')
    b = open(out+'goal.bmp','rb').read()
    off = struct.unpack_from('<I',b,10)[0]
    planes = struct.unpack_from('<H',b,28)[0]//8
    a[160:1184,:1536] = np.frombuffer(b,np.uint8,1536*1024*planes,off).reshape(1024,1536,planes)[::(1 if struct.unpack_from('<i',b,22)[0]<0 else -1),:,2::-1]
    for i,d in enumerate([0,2] if trial else [0,2,4,8]):
        y,x = (i//2)*672,1536+(i%2)*768
        a[y:y+672,x:x+768] = tile(new,d).repeat(2,0).repeat(2,1)
        if trial:
            a[672:1344,x:x+768] = tile(old,d).repeat(2,0).repeat(2,1)
    if trial:
        save(a[:1344],'trial')
        return
    for r,data in enumerate([None,old,new]):
        for i,d in enumerate(range(0,16,2)):
            x,y = 768+i*192,1344+r*168
            a[y:y+168,x:x+192] = tile(data,d).reshape(168,2,192,2,3).mean((1,3))
    save(a,'wasteland')

if step in ('gallery','trial'):
    gallery(step=='trial')
    sys.exit()

from common import *
from vehicles import Mesh, place, grid_faces
from hdpack import Pack, load
V = Vector
CELL, ANCHOR = (104,92),(46,45)
block = step == "block"
ink = (.019,.012,.009)
blue = (.018,.055,.19)
earth = (.103,.078,.058)
carapace = (.146,.122,.103)
orange = (.38,.091,.018)

def oval(m,p,r,c,n=20):
    u,v = np.meshgrid(np.arange(n)*2*np.pi/n,np.linspace(-1.56,1.56,n//2+1))
    xyz = np.stack([np.cos(u)*np.cos(v),np.sin(u)*np.cos(v),np.sin(v)],-1)
    m.add(np.asarray(p)+xyz.reshape(-1,3)*r,grid_faces(len(u),n),c)

def stride(f):
    # Constant rearward velocity during stance, eased return.
    t = ((f-2.5)%10)/5
    if t>=1:
        return 2*t-3,0
    return math.cos(math.pi*t), math.sin(math.pi*t)**2

def leg(m,s,j,f,z):
    travel,lift = stride(f+5*((j+1+(s>0))%2))
    hip = V((s*[4,6,7,7][j],[-9,-4,1,6][j],z-2))
    foot = V((s*([21,27,30,23][j]-lift),[-23,-10,3,18][j]+travel*5.4,.12+5*lift))
    knee = hip.lerp(foot,.42)
    knee.z = z+2+lift*2
    ankle = knee.lerp(foot,.75)
    ankle.z = foot.z+2.4
    if block:
        m.tube([hip,knee,ankle,foot],[1.35,1.48,.82,.06],blue)
        oval(m,knee,(1.6,1.6,1.6),earth,12)
        return
    # A flexing coxa, overlapping cuticle cuffs and a hooked tarsus.
    up = V((0,0,1))
    side = (ankle-knee).cross(up).normalized()
    joint = (.061,.038,.025)
    oval(m,knee,(1.18,1.18,1.21),joint,14)
    def segment(a,b,t,r):
        # Mesh.tube starts each section on the horizontal tangent. Its second
        # basis vector points down, so only the dorsal arc carries blue.
        pts = [a.lerp(b,u) for u in t]
        top = np.clip(.24-.84*np.sin(np.arange(12)*math.pi/6),0,1)
        strength = np.array([.04,.68,.99,1,.81,.52,.1])
        mix = (strength[:,None]*top).reshape(-1,1)
        palette = joint*(1-mix)+mix*np.array([.049,.126,.371])
        m.tube(pts,r,palette,12)
    segment(hip,knee,[0,.25,.43,.63,.8,.91,.98],
            [1.1,1.7,1.55,1.48,1.26,1.31,1.04])
    for i,(a,b,r) in enumerate([(.03,.59,1.6),(.55,1.01,1.22)]):
        u,v = knee.lerp(ankle,a),knee.lerp(ankle,b)
        segment(u,v,[0,.16,.39,.72,.84,.91,1],
                [r*.64,r*.88,r*.94,r,r*.99,r*.86,r*.63])
        for k in (-1,1):
            root = u.lerp(v,.73)+side*k*r*.86
            m.tube([root,root+side*k*.59+(v-u)*.16,root+side*k*.72+(v-u)*.39],
                   [.23,.14,.015],earth,6)
    toe = ankle.lerp(foot,.56)-up*.59
    m.tube([ankle,ankle.lerp(toe,.42),toe,toe.lerp(foot,.62)+up*.18,foot],
           [.73,.89,.57,.39,.04],np.repeat([joint,(.071,.047,.029),joint,joint,ink],10,axis=0),10)


def shell(m,s,z,op):
    # Dorsal arch in local polar coordinates. Keep repairs on the lifting case.
    def surface(a,b,depth=0):
        rib = np.cos(16*a+.37*np.sin(6*b))
        notch = (np.exp(-((b+.31)/.103)**2)*(.92+.18*np.cos(49*b)) if s==1 else 0)
        cut = notch*np.clip((a-1.31)*3,0,1)
        a = a-.18*cut
        relief = depth+.058*rib-.36*cut
        x = .26+(10.18+relief)*np.cos(b)*np.sin(a)
        y = 5.4+(11.1+relief)*np.sin(b)
        h = (9.95+relief)*np.cos(b)*np.cos(a)
        angle = op*(.42+.29*np.sin(b))
        xx = 9+(x-9)*np.cos(angle)+h*np.sin(angle)
        zz = h*np.cos(angle)+(9-x)*np.sin(angle)
        return np.stack([s*xx,y,z+zz],-1)
    a,b = np.meshgrid(np.linspace(0,1.78,54),np.linspace(-1.56,1.56,80))
    pts = surface(a,b)
    front = np.exp(-((b+.39)/.71)**2-((a-.52)/.68)**2)
    fade = np.clip(1.36-.45*a-.51*b,.18,1)
    rib = (.5+.5*np.cos(16*a+.37*np.sin(6*b)))**5
    col = (np.array(blue)+front[...,None]*[.061,.134,.254])*((1-.25*rib)*fade)[...,None]
    # Unwrap the small front view of the approved drawing onto the two valves.
    u = (1278+5*np.cos(b)-s*(7+102*np.cos(.86*b)*np.sin(.85*a))).astype(int)
    v = (132-74*np.sin(b)+20*(1-np.cos(a))).astype(int)
    tex = paint[v,u]
    warm = np.clip((tex[...,0]-tex[...,2]+.012)*4,0,.36) * np.clip((b-.55)*3,0,1)
    patina = np.clip((tex[...,1]/.30)**2.35,.27,1.85)
    col *= patina[...,None]*[.98,.87,.81]
    col = col*(1-warm[...,None])+warm[...,None]*np.array([.172,.117,.073])
    # Two broad scuffed patches along the trailing rim.
    edge = b+.039*np.sin(13*a)+.025*np.cos(29*a)
    wear = np.clip((edge-.91)*14,0,1)*np.clip((1.21-edge)*14,0,1)
    wear *= np.exp(-((a-(.75+.24*s))/.46)**4)
    col = col*(1-wear[...,None])+wear[...,None]*earth
    col[b>1.08] *= .37
    col[(a>1.25)|(b>.78)] *= [.43,.52,.68]
    col[:,0] = ink
    col[:,1] *= .49
    col[:,-4:] = ink
    col[:,-5] = earth
    if s==1:
        col[(a>1.39+.12*np.cos(b*38))&(abs(b+.31)<.14)] = earth
    n = a.shape[1]
    faces = [(i,i+1,i+n+1,i+n) for j in range(len(a)-1) for i in range(j*n,j*n+n-1)]
    m.add(pts.reshape(-1,3),faces if s>0 else [q[::-1] for q in faces],col.reshape(-1,3))
    ts = np.linspace(-1.54,1.54,50)
    m.tube(surface(0,ts),.21,orange if not op else earth,8)
    m.tube(surface(1.73,ts),.28,ink,8)
    if s==1:
        def mark(path,r,c):
            m.tube([surface(a,b,.055) for a,b in path],r,c,8)
        mark([(.39,.58),(.65,.31),(.71,.11),(.94,-.02),(1.05,-.21),(1.27,-.19),(1.53,-.33)],.225,ink)
        mark([(.94,-.02),(1.1,.04),(1.24,.24)],.122,ink)
        for u,v in ((.69,.15),(.98,-.11)):
            mark([(u-.18,v-.12),(u-.075,v-.06),(u+.1,v+.06),(u+.19,v+.125)],
                 [.32,.29,.31,.32],(.275,.211,.157))
    else:
        for u,v in ((.81,.39),(.96,.43)):
            m.tube([surface(u+t*.2,v-t*.46,.04) for t in np.linspace(0,1,7)],
                   [.015,.04,.066,.08,.08,.044,.01],earth,6)


def block_case(m,s,z,op):
    a,b = np.meshgrid(np.linspace(0,1.78,40),np.linspace(-1.56,1.56,56))
    x = .19+10.25*np.cos(b)*np.sin(a)
    y = 5.4+11.1*np.sin(b)
    h = 9.95*np.cos(b)*np.cos(a)
    angle = op*(.42+.29*np.sin(b))
    xx = 9+(x-9)*np.cos(angle)+h*np.sin(angle)
    zz = h*np.cos(angle)+(9-x)*np.sin(angle)
    pts = np.stack([s*xx,y,z+zz],-1)
    n = a.shape[1]
    faces = [(i,i+1,i+n+1,i+n) for j in range(len(a)-1) for i in range(j*n,j*n+n-1)]
    m.add(pts.reshape(-1,3),faces if s>0 else [q[::-1] for q in faces],blue)

def beetle(f,attack=False):
    m = Mesh()
    op = [0,.37,.73,1][f] if attack else 0
    z = 9.6+.3*math.sin(2*math.pi*f/5)*(not attack)+op
    oval(m,(0,4,z-1.6),(9.9,12.4,5.9),ink,32)
    if not block:
        for i in range(4):
            oval(m,(0,4+3*i,z-2.6),(9.6-i*.65,4.3,4.35-i*.38),(.035,.021,.015),24)
    oval(m,(0,5.4,z),(9.55,11.21,9.14),ink,32)
    oval(m,(0,5.4,z),(8.85,10.62,9.12+op*2),orange,32)
    if op:
        for i in range(4):
            oval(m,(0,4.7+3.03*i,z+2),(7.6-i*.48,3.6,7+op*2.9-.44*i*i),(.76,.21,.041),24)
    oval(m,(0,-6,z),(7.4,5.1,5.5),blue if block else ink)
    oval(m,(0,-11,z-1),(5.4,5,4.6),carapace)
    if not block:
        # Vaulted neck guard and rolled, worn front lip.
        for y,r,c in [(-6.6,7.68,ink),(-6.66,7.73,carapace)]:
            oval(m,(0,y,z+2),(r,4.58,4.68),c,32)
        oval(m,(0,-15.3,z-1.6),(2.2,1.13,1.64),(.078,.052,.034))
        oval(m,(0,-16.14,z-1.65),(1.33,.45,.78),ink)
    for s in (-1,1):
        if block:
            block_case(m,s,z,op)
        else:
            shell(m,s,z,op)
            oval(m,(s*4.06,-13.46,z+.15),(.68,.86,.75),(.01,.006,.003))
            oval(m,(s*3.32,-14.05,z),(2.31,2,2.29),(.066,.04,.024))
        ts = np.linspace(0,1,49)
        # A continuous bow, returning inward to the measured tips at +/-13.1.
        feel = [(s*(3.1+10*t+17*t*(1-t)),-14-25*t,z+3*t+9*t*(1-t)) for t in ts]
        radius = 2.12*(1-ts)**.82+.03
        tip = np.clip((ts[:,None]-.66)/.24,0,1)
        tip = tip*tip*(3-2*tip)
        tint = np.array([.021,.053,.173])*(.68+.6*np.sin(ts[:,None]*np.pi))
        tint = tint*(1-tip)+tip*np.array([.039,.021,.012])
        m.tube(feel,radius,np.repeat(tint,12,axis=0))
        for j in range(4):
            leg(m,s,j,9 if attack else f,z)
    if not block:
        # Weathering in local coordinates, before placing the instances.
        for i,verts in enumerate(m.v):
            x,y,h = verts.T
            wave = np.sin(x*3.4+np.sin(y*2.1))*np.cos(y*2.8+(h-z)*1.9+np.sin(4*x))
            if len(verts)>2000:
                continue
            m.c[i] = m.c[i]*(1+.26*wave[:,None])
    ob = m.out("Chitin",Matrix.Scale(PX,4),.93,0)
    mat = ob.data.materials[0]
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .07
    if block:
        ob.data.materials[0] = material('grey',(.24,.24,.24),var=0,bump=0)

def path(name):
    return os.path.join(OUT,NAME+"_"+name+".png")

# The idle frames share walk images except for direction 3.
idle_pose = [9,9,9,0,8,9,5,5,1,5,5,5,4,8,9,9]

def draw(step,start=0):
    global paint
    sc = reset()
    im = bpy.data.images.load(D+"gameview.png")
    paint = np.empty(1024*1536*4,np.float32)
    im.pixels.foreach_get(paint)
    paint = paint.reshape(1024,1536,4)[::-1,:,:3]
    dirs = [0,4,8,6,12] if block else [0,2] if step=="preview" else list(range(16))
    rows = [(0,False)] if block or step=="preview" else [(i,step=="attack") for i in range(start,start+2)]
    w,h = CELL
    for r,(f,atk) in enumerate(rows):
        for pose in set(idle_pose[d] for d in dirs) if block or (step=="preview" and not atk) else [f]:
            place(lambda:beetle(pose,atk),[(math.pi*(1-atk)-d*math.pi/8,ground(i*w+45.5,r*h+52)) for i,d in enumerate(dirs) if not (block or (step=="preview" and not atk)) or idle_pose[d]==pose])
    if not block:
        mesh_object("ground",[(-20,-160,0),(200,-160,0),(200,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w*len(dirs),h*len(rows),4)
    render(sc,os.path.basename(path(step+str(start))),3 if step=="preview" else 4 if block else 6,True)
    if block:
        import subprocess
        p = load(path("block0"),1,1)
        a = np.full((*p.shape[:2],3),155,np.uint8)
        for i,d in enumerate(dirs):
            original(a,IDLE,d,0,4*(w*i+46),180,4)
        a = (p[...,2::-1]*.55+a*(1-p[...,3:4]*.55/255)).astype(np.uint8)
        K.png(path('outline'),a.shape[1],len(a),a.tobytes())
        subprocess.run(['sips','-s','format','jpeg',path('outline'),'--out',D+'outline.jpg'],check=True)
if step in ('block','preview'):
    draw(step)
if step=="preview":
    preview = Pack()
    px = load(path('preview0'),1.15,1.15,blue=.72)
    for i,d in enumerate((0,2)):
        preview.add(NAME,4,IDLE+4*d,d,0,px,i,0,CELL,ANCHOR)
    # Keep test renders local to this unit, outside the installed pack.
    head = 20+36*len(preview.found)
    with open(os.path.join(OUT,NAME+'_trial.hds'),'wb') as b:
        b.write(struct.pack('<4s4I',b'KHDS',1,4,len(preview.found),0x2973ce))
        for key,(x,y,w,h,o,_) in preview.found.items():
            b.write(struct.pack('<4I4iI',*key,x,y,w,h,o+head))
        b.write(preview.blob)
for kind,n in [("walk",10),("attack",4)]:
    if step in (kind,"all"):
        for start in range(0,n,2):
            draw(kind,start)
# Include the faded blue at the worn edges of the valves in team recolouring.
if step in ("all","pack"):
    pack = Pack()
    for t,name in [(WALK,"walk"),(FIRE,"attack"),(IDLE,"walk")]:
        pixels = np.concatenate([load(path(name+str(i)),vivid=1.15,contrast=1.15,blue=.72) for i in range(0,4 if t==FIRE else 10,2)])
        for d in range(16):
            for f in range(count(t,d)):
                row = min(f,3,10-f) if t==FIRE else round(f*10/count(t,d))
                if t==IDLE and frame(t,d,f)[0] in pack.found:
                    continue
                pack.add(NAME,4,t+4*d,d,f,pixels,d,row,CELL,ANCHOR)
    pack.save(NAME)
