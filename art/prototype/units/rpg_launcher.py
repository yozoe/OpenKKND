"""RPG Launcher. Run original and check in numpy Python, preview/idle/aim/run/east/pack in queued Blender."""
import os, sys
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K, struct
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
base=L.tab('MOBD')[59]
def frames(off):
    p=L.u(base+off)+4
    while p in L.ptr:
        yield L.u(p)
        p+=4

name='rpg_launcher'
design=K.R+'art/design/'+name+'/'
pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
def original(off,d,f):
    fr=list(frames(off+8*d))[f]
    x,y=struct.unpack_from('<ii',L.d,fr)
    im=L.u(fr+12)
    w,h,p,flags,_=L.sprite(im)
    return x,y,np.frombuffer(p,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,flags&1)
step=sys.argv[-1]
if step=='original':
    a=np.full((5*36,8*32,3),190,np.uint8)
    for i,(o,f) in enumerate([(1408,0),(1472,0),(1472,2),(1536,0),(1536,2)]):
        for d in range(8):
            x,y,p,_=original(o,d,f)
            h,w=p.shape
            u,v=d*32+16-x,i*36+27-y
            a[v:v+h,u:u+w][p>0]=pal[p[p>0]]
    K.png(design+'original.png',1536,1080,a.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

animations={'idle':(1408,[0]),'aim':(1472,[0,.48,1,.48,0]),'run':(1536,[i/6 for i in range(6)])}
for off,times in animations.values():
    assert all(len(list(frames(off+4*j)))==len(times) for j in range(16))

if step=='check':
    import subprocess
    data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,76)
    records={}
    coverage=[]
    for i in range(count):
        entry=struct.unpack_from('<4I4iI',data,20+i*36)
        dx,dy,w,h,start=entry[4:]
        rgba=np.frombuffer(data,np.uint8,w*h*4,start).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,start+w*h*4).reshape(h,w)
        coverage.append(np.mean(mask[rgba[:,:,3]>200]>128))
        records[entry[:4]]=dx,dy,rgba
    print(count,'sprites, team coverage',min(coverage),max(coverage))
    assert min(coverage)>.04
    # Four unique idle views, eight headings per action, then the remaining
    # attack frames and both complete strides. Place both sprites by their origins.
    cells=[(1408,d,0) for d in range(0,8,2)]
    cells.extend((o,d,0) for o in (1472,1536) for d in range(8))
    cells.extend((1472,d,f) for d in (2,5) for f in range(1,5))
    cells.extend((1536,d,f) for d in (2,5) for f in range(6))
    heights=[140,176,176,150,150,176,176,150,150,150]
    canvas=np.empty((sum(heights),1520,3),np.uint8)
    for i,(o,d,f) in enumerate(cells):
        x,y,p,key=original(o,d,f)
        dx,dy,rgba=records[key]
        row,col=divmod(i,4)
        top=sum(heights[:row])
        cell=canvas[top:top+heights[row],col*380:col*380+380]
        cell[:]=(211,178,131) if (row+col)%2 else (220,188,142)
        p=p.repeat(4,0).repeat(4,1)
        u,v=84-x*4,{1408:99,1472:118,1536:100}[o]-y*4
        cell[v:v+len(p),u:u+p.shape[1]][p>0]=pal[p[p>0]]
        u+=174+dx
        v+=dy
        h,w=rgba.shape[:2]
        yy,xx=np.nonzero(rgba[:,:,3]>24)
        assert v+min(yy)>=0 and v+max(yy)<len(cell) and u+min(xx)>=0 and u+max(xx)<380
        a,b=max(0,-u),max(0,-v)
        q=rgba[b:len(cell)-v,a:380-u]
        dst=cell[v+b:v+h,u+a:u+w]
        dst[:]=np.minimum(255,q[:,:,2::-1]+dst*(1-q[:,:,3:]/255))
    for o,times in animations.values():
        for d in range(16):
            for f in range(len(times)):
                assert original(o+4*(d%2),d//2,f)[3] in records
    path=K.R+'art/prototype/out/'+name+'_check.png'
    K.png(path,1520,sum(heights),canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',design+'check.jpg'],check=True)
    sys.exit()

from common import *
import rifleman as R
from rifleman import (V, Body, superellipse, grid_faces, loft, blur, smooth, run_at, sample, paint, normals,
                      frame, coloured_mesh, linear, cloth_material, PEL, base_pose, ik, GLOVE, SKIN)
from hdpack import Pack, load

# Configure rifleman's projection helpers for this sheet in this Blender process.
R.SHEET=design+'turnaround.png'
R.PPM=PPM=452.
R.FOOT=FOOT=848
R.FRONT=FRONT=300
R.SIDE=SIDE=722
R.BACK=BACK=1144
Z=R.Z
REST=dict(neck=V((0,.01,Z(128))))
for i,sg in enumerate((-1,1)):
    for joint,x,y,row in [('sh',100,5,194),('el',154,5,302),('wr',190,-6,400),
                          ('hip',49,0,440),('kn',72,-6,620),('an',84,0,795)]:
        REST[joint,i]=V((sg*x/PPM,y/PPM,Z(row)))
L_ARM,L_FORE,L_THIGH,L_SHIN=.29,.27,.405,.41

class Gunner(Body):
    def section(self, profile, bones, side=0, power=2.4):
        r=np.arange(profile[0][0],profile[-1][0]+1,2)
        x,a,b=(np.interp(r, np.array(profile)[:,0],c) for c in np.array(profile).T[1:])
        v,f=loft(r,-x/PPM,x/PPM,(a-SIDE)/PPM,(b-SIDE)/PPM,72,power)
        self.add(v,f,bones(v[:,2]),side=side)

    def torso(self):
        def weights(z):
            k=smooth(.94,1.14,z)
            return [('pel',1-k),('chest',k)]
        self.section([(115,38,690,767),(129,45,680,770),(147,68,672,777),
                      (171,92,663,795),(220,94,645,798),(255,88,650,792),
                      (310,75,662,783),(328,72,663,780),(340,82,653,783),
                      (370,82,653,781),(385,78,655,775),(418,89,659,778),
                      (443,86,660,773),(465,62,680,759)],weights,power=2.7)

    def head(self):
        self.section([(35,21,690,741),(41,30,678,752),(55,33,674,761),
                      (72,34,672,760),(90,38,665,756),(97,37,665,754),
                      (108,31,671,752),(123,26,670,751),(131,20,679,749),
                      (140,24,696,748)],lambda z:[('head',1.)],1.)

    def gear(self):
        for x in [(210,228),(227,265),(346,379),(378,394)]:
            self.box(x,(329,386),642,687,'pel')
        for x in [(1055,1086),(1201,1234)]:
            self.box(x,(330,381),755,782,'pel','back')
        self.roll=self.n

    def leg(s, i):
        sg = (-1, 1)[i]
        rows = np.arange(397, 849, 2.0)
        ext = []
        for r in rows:
            a, b = run_at(max(r, 418), FRONT + sg * 55 if r < 535 else FRONT + sg * 82,
                          *((170, 298) if i == 0 else (302, 430)))
            ya, yb = run_at(r, 722, 625, 787)
            if r < 466:
                ya, yb = 659, 778
            ext.append((a, b, ya, yb))
        e = np.array(ext, float)
        x0, x1, y0, y1 = (blur(e[:, k], 2) for k in range(4))
        v, f = loft(rows, (x0 - FRONT) / PPM, (x1 - FRONT) / PPM, (y0 - SIDE) / PPM, (y1 - SIDE) / PPM, 84, 2.4)
        z = v[:, 2]
        hip = smooth(0.80, 0.95, z + 0.25 * np.clip(v[:, 1], 0, 1))
        shin = 1 - smooth(Z(620) - 0.05, Z(620) + 0.05, z)
        foot = 1 - smooth(Z(795) - 0.02, Z(795) + 0.07, z)
        s.add(v, f, [("pel", hip), (("thigh", i), (1 - hip) * (1 - shin)),
                     (("shin", i), shin * (1 - foot)), (("foot", i), shin * foot)],
              side=smooth(Z(466), Z(493), z))

    def arm(s, i):
        sg = (-1, 1)[i]
        a, b, c = REST["sh", i], REST["el", i], REST["wr", i]
        la, lb = (b - a).length, (c - b).length
        # along the arm: distance, half width in the front view, half depth
        prof = [(-0.075, .012, .015), (-0.06, .045, .048), (-0.035, .066, .072), (0, .077, .084), (0.05, .079, .086),
                (0.11, .070, .078), (0.17, .064, .070), (0.22, .057, .060), (la, .055, .057), (la + .05, .059, .060),
                (la + .09, .053, .054), (la + .14, .042, .046), (la + lb - .01, .041, .045), (la + lb + .02, .040, .044)]
        ts = np.linspace(prof[0][0], prof[-1][0], 90)
        hw, hd = (np.interp(ts, [p[0] for p in prof], [p[k] for p in prof]) for k in (1, 2))
        hw, hd = blur(hw)*1.08, blur(hd)*1.06
        cx, cy = superellipse(48, 2.1)
        v = []
        for t, w, d in zip(ts, hw, hd):
            u1, u2 = (b - a).normalized(), (c - b).normalized()
            k = float(smooth(la - 0.05, la + 0.05, np.array(t)))
            p = a + u1 * t if t < la else b + u2 * (t - la)
            u = u1.lerp(u2, k).normalized()
            across = u.cross(V((0, 1, 0))).normalized()
            deep = across.cross(u).normalized()
            v += [p + across * (w * x) + deep * (d * y) for x, y in zip(cx, cy)]
        v = np.array(v)
        f = grid_faces(len(ts), 48)
        t = np.repeat(ts, 48)
        n = normals(v, f)
        if np.mean(np.einsum("ij,ij->i", n, v - v.reshape(len(ts), 48, 3).mean(1).repeat(48, 0))) < 0:
            f = [q[::-1] for q in f]
            n = -n
        # keep the cloth of the shirt off the shoulder
        q = v.copy()
        edge = np.where(q[:, 2] > Z(245), 0.20, 0.0)
        q[:, 0] = sg * np.maximum(np.abs(q[:, 0]), edge)
        c_ = paint(q, n, 0.0)
        s_ = sample(SIDE + (v[:, 1] + 0.012) * PPM * 0.9, FOOT - v[:, 2] * PPM)
        k = smooth(0.35, 0.65, n[:, 0] * sg)[:, None] * smooth(-0.02, 0.04, t)[:, None]
        col = c_ * (1 - k) + s_ * k
        # Armoured cap above the exposed biceps.
        cap = smooth(-.005, -.05, t)[:, None]
        col = col * (1-cap) + np.array([.095,.36,.88]) * cap
        up = smooth(-0.045, 0.03, t)
        fore = smooth(la - 0.045, la + 0.045, t)
        s.add(v, f, [("chest", 1 - up), (("arm", i), up * (1 - fore)), (("fore", i), fore)],
              color=col, relief=0.007)


def soldier(B,kind,t,heading,at):
    P=base_pose(kind,t)
    if kind=='aim':
        P.update(yaw=-.54,lean=.12-.12*t)
        P['feet']=[V((-.16,.32,.09)),V((.16,-.29,.09))]
    pel = P["pel"] + V((0, 0, -0.045 if kind == "idle" else -0.035))
    yaw = Matrix.Rotation(P["yaw"], 3, "Z")
    C = yaw @ Matrix.Rotation(P["lean"], 3, "X")
    hipR = Matrix.Rotation(P["yaw"] * 0.35, 3, "Z") if kind == "aim" else Matrix.Rotation(-P["yaw"] * 0.4, 3, "Z")
    ch = lambda q: pel + C @ (q - PEL)
    neck = ch(REST["neck"])
    H = Matrix.Rotation(P["yaw"] * 0.15, 3, "Z") @ Matrix.Rotation(P["lean"] * 0.3, 3, "X")
    if kind == "aim":
        H = Matrix.Rotation(-0.05, 3, "Z") @ Matrix.Rotation(0.16, 3, "Y") @ Matrix.Rotation(0.12, 3, "X")
        neck = neck + V((0.01, -0.045, -0.02))
    bones = dict(pel=(hipR, PEL, pel), chest=(C, PEL, pel), head=(H, REST["neck"], neck))
    if kind=='aim':
        d=V((0,-math.cos(.66*t),math.sin(.66*t)))
        center=ch(REST['sh',0])+V((.01,-.16+.055*t,.147+.015*t))
        side=V((-1,0,0))
        up=side.cross(d)
        hands=[center+d*.095-up*.16,center+d*.30-up*.09-side*.045]
    else:
        center=ch(V((0,.229,1.21)))
        # Follow the original mirrored side views so the tube clears the silhouette.
        sling=.42 if abs(heading-math.pi/2)<.001 else -.42
        d=C @ V((sling,0,.91)).normalized()
        up=C @ V((0,-1,0))
        side=d.cross(up)
        sw=math.cos(2*math.pi*t)
        hands=[]
        for s in (-1,1):
            if kind=='idle':
                hands.append(ch(V((s*.23,-.19,1.01))))
            else:
                hands.append(pel+V((s*.28,-.17-.34*s*sw,.205+.16*s*sw)))
    G=Matrix((side,d,up)).transposed()
    at_g=lambda v:center+G@V(v)
    extra = []
    for i, s in enumerate((-1, 1)):
        sh = ch(REST["sh", i])
        pole = C @ V((s * 0.75, 0.25, -0.65))
        el, wr = ik(sh, hands[i] - (hands[i] - sh).normalized() * 0.045, L_ARM, L_FORE, pole)
        for name, a, b, a2, b2 in (("arm", "sh", "el", sh, el), ("fore", "el", "wr", el, wr)):
            r0, r1 = REST[a, i], REST[b, i]
            k = (b2 - a2).length / (r1 - r0).length
            F0, F1 = frame(r1 - r0, V((s * 0.25, 1, 0))), frame(b2 - a2, el - (sh + wr) / 2 + pole * 0.02)
            bones[name, i] = (F1 @ Matrix.Diagonal((1, k, 1)) @ F0.transposed(), r0, a2)
        hands[i] = wr + (hands[i]-wr).normalized()*.045
        fwd = (hands[i] - wr).normalized()
        extra.append((wr.lerp(hands[i], 0.75), G @ Matrix.Diagonal((0.046, 0.050, 0.046)), GLOVE))
        extra.append((wr.lerp(hands[i], 0.25), frame(fwd, pole) @ Matrix.Diagonal((0.041, 0.055, 0.041)), GLOVE))
        extra.append((hands[i] + G @ V((s * 0.012, 0.018, 0.012)), G @ Matrix.Diagonal((0.044, 0.036, 0.026)), SKIN))
        # legs
        hip = pel + hipR @ (REST["hip", i] - PEL)
        kn, an = ik(hip, P["feet"][i] + V((0, 0, 0.028)), L_THIGH, L_SHIN, V((s * (0.12), -1, 0.1)))
        fw = V((0, -1, 0))
        knee = (kn - (hip + an) / 2) + V((s * 0.02, -0.06, 0))
        for name, a, b, a2, b2 in (("thigh", "hip", "kn", hip, kn), ("shin", "kn", "an", kn, an)):
            r0, r1 = REST[a, i], REST[b, i]
            k = (b2 - a2).length / (r1 - r0).length
            bones[name, i] = (frame(b2 - a2, knee) @ Matrix.Diagonal((1, k, 1)) @ frame(r1 - r0, fw).transposed(), r0, a2)
        bones["foot", i] = (Matrix.Rotation(-P["pitch"][i], 3, "X") @ Matrix.Rotation(s * 0.10, 3, "Z"), REST["an", i], an)

    out = np.zeros_like(B.V)
    for name, idx, w in B.w:
        R, a, b = bones[name]
        out[idx] += ((B.V[idx] - np.array(a)) @ np.array(R).T + np.array(b)) * w[:, None]
    W = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(METER, 4)
    coloured_mesh("body", out, B.f, linear(B.C), cloth_material("drawn", 0.78), W)

    # hands
    from soldier import _unit
    vs, fs = _unit()
    vs = np.array(vs)
    v, f, c = [], [], []
    for p, R, col in extra:
        f += [tuple(i + len(vs) * len(v) for i in q) for q in fs]
        v.append(vs @ np.array(R).T + np.array(p))
        c.append(np.tile(col, (len(vs), 1)))
    coloured_mesh("hands", np.concatenate(v), f, np.concatenate(c), cloth_material("hands", 0.6), W)

    # weapon
    v, f, c = [], [], []
    def put(vv, ff, col):
        k = len(v)
        v.extend(at_g(q) for q in vv)
        f.extend(tuple(k + i for i in q) for q in ff)
        c.extend([col] * len(vv))
    # Turn the profile of the flared exhaust, sleeves and recessed bore.
    steel=(.174,.195,.172)
    rim=(.31,.32,.29)
    iron=(.085,.081,.072)
    black=(.028,.025,.022)
    def sleeve(a,b,r,s,col):
        ring=[(math.cos(q),math.sin(q)) for q in np.arange(24)*math.pi/12]
        put([(x*rad,y,z*rad) for rad,y in [(r,a),(s,b)] for x,z in ring],
            [q[::-1] for q in grid_faces(2,24,False)],col)
    sleeve(-.59,-.46,.102,.058,iron)
    sleeve(-.46,.59,.058,.058,steel)
    for y,r in [(-.59,.11),(-.455,.072),(-.32,.067),(-.07,.069),(.20,.071),(.475,.067),(.59,.071)]:
        core=.102 if y==-.59 else .058
        sleeve(y-.016,y+.016,r,r,rim)
        sleeve(y-.016,y-.016,core,r,iron)
        sleeve(y+.016,y+.016,r,core,iron)
    for y,rad,depth in [(-.606,.102,.14),(.606,.058,-.14)]:
        sleeve(y,y+depth,rad*.84,.045,black)
        sleeve(y+depth,y+depth,.045,0,black)
        sleeve(y,y,rad*.84,rad,rim)
    def block(p,h,col):
        put([V(p)+V((x*h[0],y*h[1],z*h[2])) for x in (-1,1) for y in (-1,1) for z in (-1,1)],
            ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)),col)
    block((0,.07,-.059),(.042,.14,.027),iron)
    block((0,.095,-.14),(.027,.034,.077),black)
    block((0,.395,.08),(.014,.019,.032),iron)
    coloured_mesh('launcher',v,f,np.array(c),cloth_material('steel',.64,.38),W,False)

CW,CH,AX,AY=64,60,24,36
def sheet(kind):
    return os.path.join(OUT,name+'_'+kind+'.png')

if step=='pack':
    pack=Pack()
    east=load(sheet("east"),vivid=1.30,contrast=1.19)
    for kind,(off,times) in animations.items():
        pixels=load(sheet(kind),vivid=1.30,contrast=1.19)
        if kind!='aim':
            row=0 if kind=='idle' else CH*4
            pixels[:,8*CW:12*CW]=east[row:row+len(pixels)]
        # Idle diagonals alias N/S. Choose the cardinal views before aliases.
        for j in [0,4,8,12,2,6,10,14]+list(range(1,16,2)):
            d=j//2
            for f in range(len(times)):
                pack.add(kind,59,off+4*j,d,f,pixels,d,times.index(times[f]),(CW,CH),(AX,AY))
    pack.save(name)
else:
    sc=reset()
    short_shadows()
    B=Gunner()
    preview=step=='preview'
    rows=[('idle',0),('aim',0),('aim',1),('run',0)] if preview or step=="east" else [(step,t) for t in dict.fromkeys(animations[step][1])]
    dirs=[0,2,3,4] if preview else range(8)
    if step=='east':
        dirs=[2]
        rows=[('idle',0)]+[('run',t) for t in animations['run'][1]]
    for i,(kind,t) in enumerate(rows):
        for j,d in enumerate(dirs):
            soldier(B,kind,t,math.pi-d*math.pi/4,ground(j*CW+AX,i*CH+AY))
    W,H=len(dirs)*CW*PX,len(rows)*CH*PX/SE
    mesh_object('g',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,len(rows)*CH,4)
    render(sc,os.path.basename(sheet(step)),6 if preview else 28,transparent=True)
