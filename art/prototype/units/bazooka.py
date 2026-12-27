"""Evolved rocket infantry. Run reference/check with numpy, preview/idle/aim/run/pack or finish in Blender."""
import os, sys, struct, math, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
D = K.R + 'art/design/bazooka/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[60]
tables = dict(idle=1664, aim=1728, run=1792)
pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
def frames(kind,d):
    p = L.u(B+tables[kind]+4*d)+4
    a = []
    while p in L.ptr:
        a.append(L.u(p))
        p += 4
    return a

def original(a):
    x,y = struct.unpack_from('<ii',L.d,a)
    w,h,px,_,_ = L.sprite(L.u(a+12))
    ix = np.frombuffer(px,np.uint8).reshape(h,w)
    return x,y,ix

step = sys.argv[-1]
if step == 'reference':
    out = np.full((6*40,8*42,3),(194,158,114),np.uint8)
    for k in tables:
        print(k,[[ (a-B)//28 for a in frames(k,d)] for d in range(16)])
    for j,(k,f) in enumerate([('idle',0),('aim',0),('aim',2),('run',0),('run',2),('run',4)]):
        for d in range(8):
            x,y,ix = original(frames(k,d*2)[f])
            r,c=np.nonzero(ix)
            out[j*40+31-y+r,d*42+21-x+c]=pal[ix[r,c]]
    K.png(D+'original.png',1344,960,out.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

CW,CH,AX,AY=54,52,26,33
outdir=K.R+'art/prototype/out/bazooka_'
def check():
    data=open(K.R+'bin/HD/bazooka.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        v,w,h,m,*info=struct.unpack_from('<4I4iI',data,20+36*i)
        index[v,w,h,m]=info
    used=set()
    def pair(a,red=False):
        x,y,ix=original(a)
        im=L.u(a+12)
        w,h,v=K.raw_hash(L,im)
        key=v,w,h,L.u(im+4)&1
        dx,dy,W,H,o=index[key]
        used.add(key)
        tile=np.full((133,280,3),(197,161,115),np.uint8)
        old=ix.repeat(4,0).repeat(4,1)
        r,c=np.nonzero(old)
        tile[89-4*y+r,70-4*x+c]=pal[old[r,c]]
        rgba=np.frombuffer(data,np.uint8,4*W*H,o).reshape(H,W,4)
        mask=np.frombuffer(data,np.uint8,W*H,o+4*W*H)
        assert (mask>128).sum()>15
        X,Y=210-4*x+dx,89-4*y+dy
        assert X>=140 and X+W<=280 and Y>=0 and Y+H<=133,(X,Y,W,H)
        box=tile[Y:Y+H,X:X+W]
        rgb=rgba[:,:,2::-1].astype(float)
        if red:
            # Same brightness weights as the engine, with a red test palette.
            weights=np.array([2,3,1])
            painted=weights@[(team>>n)&255 for n in (16,8,0)]
            target=(rgb@weights)[:,:,None]*[231,48,22]/painted
            rgb+=np.trunc((np.minimum(target,rgba[:,:,3:])-rgb)*mask.reshape(H,W,1)/255)
        box[:]=np.minimum(255,rgb+box*(1-rgba[:,:,3:]/255))
        return tile
    for k in tables:
        for d in range(16):
            for a in frames(k,d): pair(a)
    assert len(used)==count
    test=np.vstack([np.hstack([pair(frames(k,d)[0],True)[:,140:] for d in range(0,16,2)]) for k in tables])
    K.png(outdir+'red.png',test.shape[1],test.shape[0],test.tobytes())
    rows=[]
    for k in tables:
        for start in (0,4):
            rows.append([frames(k,2*d)[0] for d in range(start,start+4)])
    for d in (4,10):
        seq=sum((frames(k,d) for k in tables),[])
        rows.extend([seq[i:i+4] for i in range(0,12,4)])
    img=np.vstack([np.hstack([pair(a) for a in row]) for row in rows])
    K.png(outdir+'check.png',img.shape[1],img.shape[0],img.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',outdir+'check.png','--out',D+'check.jpg'],check=True)

if step=='check':
    check()
    sys.exit()

from common import *
from rifleman import grid_faces, coloured_mesh, cloth_material
from soldier import pose, ik
from hdpack import Pack, load
V=Vector
bone=(.263,.19,.113)
def skin(q):
    x,y,z=q.T
    spots=np.sin(42*x+20*z)*np.cos(55*y-31*z)
    return np.where((spots<-.63)[:,None],(.163,.105,.045),
                    np.array([.187,.207,.104])*(1+.26*spots[:,None]))
pants=(.101,.096,.098)
hide=(.065,.031,.016)
rope=(.25,.145,.063)
steel=(.184,.181,.176)
rust=(.145,.068,.032)
black=(.009,.007,.006)
Z=V((0,0,1))

class Figure:
    def __init__(self):
        self.points,self.colors,self.faces=[],[],[]
        self.n=0

    def rings(self,p,R,z,rx,ry,color,m=16):
        a=np.arange(m)*math.tau/m
        x=np.outer(rx,np.cos(a))
        y=np.outer(ry,np.sin(a))
        xyz=np.stack((x,y,np.broadcast_to(np.array(z)[:,None],x.shape)),axis=2).reshape(-1,3)
        self.points.append(xyz@np.array(R).T+np.array(p))
        self.faces.extend(tuple(i+self.n for i in f) for f in grid_faces(len(z),m))
        self.n+=len(xyz)
        if callable(color):
            self.colors.append(color(xyz))
        else:
            self.colors.append(np.tile(color,(len(xyz),1)))

    def ball(self,p,size,col,R=Matrix.Identity(3)):
        a=np.linspace(-1.51,1.51,11)
        self.rings(p,R,np.sin(a)*size[2],np.cos(a)*size[0],np.cos(a)*size[1],col)

    def link(self,a,b,r,col,end=None):
        d=b-a
        r2=end if end is not None else r
        radii=[.84*r,r,r2,.84*r2]
        self.rings(a,Z.rotation_difference(d).to_matrix(),np.array([0,.08,.92,1])*d.length,radii,radii,col)

    def emit(self,W,name,metal=0):
        coloured_mesh(name,np.vstack(self.points),self.faces,np.vstack(self.colors),
                      cloth_material(name,.5 if metal else .76,metal),W)

# Trace the folded hide from the front and back views, excluding the overhanging head.
def vest(b,ch,C):
    row,width,depth=np.array([(90,24,38),(123,68,80),(165,102,108),(233,112,122),
                              (310,97,111),(405,92,92),(450,100,96),(518,119,99)]).T
    r=np.linspace(518,90,90)
    def dye(q):
        y=np.rint(518-q[:,2]*600).astype(int)
        x=np.where(q[:,1]<0,300+q[:,0]*510,1244-q[:,0]*510)
        c=art[y,np.rint(x).astype(int)]
        shade=np.clip(c[:,2],.27,.88)
        blue=np.array([.017,.269,.88])*(shade[:,None]/.65)**1.55
        return np.where((c[:,2]>c[:,0]*1.3)[:,None],blue,[.012,.18,.74])
    b.rings(ch(0,0,-.043),C,(518-r)/600,np.interp(r,row,width)/510,
            np.interp(r,row,depth)/585,dye,48)
    b.rings(ch(0,0,0),C,[.106,.114,.153,.16],[.185,.195,.195,.185],
            [.16,.17,.17,.16],hide)
    b.ball(ch(0,-.17,.134),(.046,.019,.031),rope,C)

def skull(b,head,H):
    # Taper the chin inward beneath the broad, flat crown.
    face=lambda x,y,z: head+H@V((x,y,z))
    b.rings(head,H,[-.13,-.098,-.035,.036,.068,.113,.132],
            [.053,.104,.165,.218,.208,.143,.045],
            [.064,.107,.13,.142,.137,.105,.04],skin,32)
    b.ball(face(0,-.092,-.096),(.086,.039,.043),skin,H)
    b.link(face(-.058,-.127,-.085),face(.057,-.13,-.061),.012,hide)
    for x,z,r in [(-.058,.057,.043),(.064,.053,.032),(-.109,-.013,.026),
                  (.005,-.016,.039),(.102,-.011,.029)]:
        y=-.137+.96*x*x
        b.ball(face(x,y,z),(r*1.35,r*.76,r*1.18),black,H)
        b.ball(face(x,y-r*.53,z),(r,r*.68,r*.87),(.96,.47,.034),H)
        b.ball(face(x,y-r*1.15,z),(r*.30,r*.16,r*.58),black,H)

def model(k,f,d,at):
    run=k=='run'
    aim=k=='aim'
    t=f/6 if run else 0
    recoil=[0,.36,1][f] if aim else 0
    P=pose(k,t)
    pelvis=P['pel'].copy()
    pelvis.z-=.07 if run else .04
    pelvis.y+=.06*recoil
    C=Matrix.Rotation(P['yaw']*.65,3,'Z') @ Matrix.Rotation((.19 if run else P["lean"])-.17*recoil,3,'X')
    ch=lambda x,y,z: pelvis+C@V((x,y,z))
    b=Figure()
    vest(b,ch,C)
    b.ball(ch(0,-.09,.54),(.14,.124,.134),skin,C)
    head=ch(.103 if aim else .038,-.174,.655)
    H=Matrix.Rotation(-.33,3,'X')
    skull(b,head,H)
    # Shoulder saddle and launcher axis.
    if aim:
        pitch=.055+.72*recoil
        axis=V((0,-math.cos(pitch),math.sin(pitch)))
        down=V((0,-math.sin(pitch),-math.cos(pitch)))
        pivot=ch(-.232,0,.549)
        center=pivot-down*.077+axis*(.14-.22*recoil)
        rest=Matrix.Rotation(-pitch,3,'X')
    else:
        pivot=ch(-.232,0,.549)
        rest=C
        center=ch(0,.267,.36)
        axis=V((-.45,.01,.893)).normalized()
        down=C@V((-.835,0,-.55)).normalized()
    # The bone shelf rolls with the shoulder under recoil. Its top touches the tube.
    for j in range(3):
        r=.239-.041*j
        a=pivot+rest@V((.019*j-.022,0,-.046*j))
        b.rings(a,rest,[-.086,-.035,-.022,-.006,0],
                [.48*r,.84*r,r,r,.84*r],[.09,.129,.145,.141,.125],
                np.array(bone)*(1-.22*j))
    for i,s in enumerate((-1,1)):
        hip=pelvis+V((s*.095,0,-.015))
        ankle=P['feet'][i].copy()
        ankle.z-=.018
        if aim:
            ankle.y-=s*.115
        knee,_=ik(hip,ankle,.446,.457,V((s*.18,-1,0)))
        b.ball(hip,(.12,.136,.132),pants)
        b.link(hip,knee,.123,pants,.101)
        b.ball(knee,(.086,.087,.085),skin)
        b.link(knee,knee.lerp(ankle,.105),.108,pants,.116)
        calf=knee.lerp(ankle,.38)
        b.link(knee,calf,.064,skin,.081)
        b.link(calf,ankle,.081,skin,.045)
        F=Matrix.Rotation(-P['pitch'][i],3,'X')
        foot=lambda y,z: ankle+F@V((0,y,z))
        b.ball(foot(-.055,-.021),(.07,.141,.055),skin,F)
        b.ball(foot(-.06,-.058),(.073,.15,.016),hide,F)
        b.ball(foot(-.108,-.019),(.073,.023,.055),hide,F)
        for x in (-.043,0,.043):
            b.ball(foot(-.187,-.035)+V((x,0,0)),(.019,.033,.018),rope,F)
        shoulder=ch(s*.214,0,.407 if i==0 else .493)
        if aim:
            hand=center+axis*(.09 if i==0 else .362)+down*(.167 if i==0 else .089)
        else:
            swing=-s*math.cos(math.tau*t) if run else 0
            hand=ch(s*.317,-.15+.455*swing,(.086 if i==0 else -.044)+.13*abs(swing))
        size=.84 if i==0 else 1.31
        length=.306 if i==0 else .393
        elbow,_=ik(shoulder,hand,length,length+.02,C@V((s*.54,.75,-1)))
        b.ball(shoulder,(.106,.106,.115),skin)
        b.link(shoulder,elbow,.083*size,skin,.051*size)
        b.ball(elbow,(.059*size,)*3,skin)
        b.link(elbow,hand,.076*size,skin,.042*size)
        for j in (.69,.77,.85):
            b.link(elbow.lerp(hand,j),elbow.lerp(hand,j+.077),.059*size,rope)
        b.ball(hand,(.061*size,.071*size,.079*size),skin)
        for j in (-1,0,1):
            knuckle=hand+V((j*.036,-.04,-.044))*size
            b.ball(knuckle,(.022*size,.027*size,.045*size),skin)
    W=Matrix.Translation(at)@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(METER*.765,4)
    # Original eastern directions mirror the opposite poses, including the sling.
    if L.u(L.u(frames(k,d*2)[f]+12)+4)&1:
        W=W@Matrix.Diagonal((-1,1,1,1))
    b.emit(W,'runner')
    g=Figure()
    point=lambda q: center+axis*q
    def chipped(q):
        x,y,z=q.T
        n=np.sin(48*x+34*z)*np.cos(42*y-21*z)
        return np.where((n>.79)[:,None],rust,np.array(steel)*(1+.29*n[:,None]))
    z=np.linspace(-.69,.69,80)
    g.rings(center,Z.rotation_difference(axis).to_matrix(),z,np.full(80,.077),np.full(80,.077),chipped,24)
    for s in (-1,1):
        g.link(point(.658*s),point(.705*s),.089,steel,.096)
        g.link(point(.705*s),point(.708*s),.071,black)
        for q in (.255,.573):
            g.link(point(s*q),point(s*(q+.04)),.086,rust)
            g.link(point(s*q),point(s*(q+.012)),.088,steel)
    g.link(point(.09),point(.09)+down*.235,.032,hide)
    g.emit(W,'scrap',.26)

def pack_frames():
    pack=Pack()
    for k,off in tables.items():
        sheet=load(outdir+k+'.png')
        refs={}
        for d in range(8):
            for f,a in enumerate(frames(k,d*2)):
                refs.setdefault(a,(d,f))
        for d in range(16):
            for f,a in enumerate(frames(k,d)):
                col,row=refs[a]
                pack.add(k,60,off+4*d,col,f,sheet,col,row,(CW,CH),(AX,AY))
    pack.save('bazooka')

def render_sheet(step):
    global art
    # Keep dry cloth and dusty skin matte under the fixed overhead lights.
    sc=reset()
    short_shadows()
    cloth_material("runner",.8).node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.18
    image=bpy.data.images.load(D+'turnaround.png')
    w,h=image.size
    art=np.empty(w*h*4,np.float32)
    image.pixels.foreach_get(art)
    art=art.reshape(h,w,4)[::-1,:,:3]
    preview=step=='preview'
    rows=[('idle',0),('aim',0),('aim',2),('run',0),('run',2)] if preview else [(step,f) for f in range(dict(idle=1,aim=3,run=6)[step])]
    dirs=[0,2,3,5] if preview else range(8)
    for j,(k,f) in enumerate(rows):
        for i,d in enumerate(dirs):
            model(k,f,d,ground(i*CW+AX,j*CH+AY))
    mesh_object('ground',[(-30,-90,0),(90,-90,0),(90,30,0),(-30,30,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,CW*len(dirs),CH*len(rows),4)
    render(sc,'bazooka_'+step+'.png',6 if preview else 16,transparent=True)


if step=='finish':
    for kind in tables:
        render_sheet(kind)
    pack_frames()
elif step=='pack':
    pack_frames()
else:
    render_sheet(step)
