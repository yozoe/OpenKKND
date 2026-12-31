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
if __name__=='__main__' and step == 'reference':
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
        tile=np.full((159,300,3),(197,161,115),np.uint8)
        old=ix.repeat(4,0).repeat(4,1)
        r,c=np.nonzero(old)
        tile[110-4*y+r,70-4*x+c]=pal[old[r,c]]
        rgba=np.frombuffer(data,np.uint8,4*W*H,o).reshape(H,W,4)
        mask=np.frombuffer(data,np.uint8,W*H,o+4*W*H)
        assert (mask>128).sum()>15
        X,Y=220-4*x+dx,110-4*y+dy
        assert X>=140 and X+W<=300 and Y>=0 and Y+H<=159,(X,Y,W,H)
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
    test=np.vstack([np.hstack([pair(frames(k,d)[0],True)[:,140:300] for d in range(0,16,2)]) for k in tables])
    K.png(outdir+'red.png',test.shape[1],test.shape[0],test.tobytes())
    def save(name,a):
        K.png(outdir+name+'.png',a.shape[1],a.shape[0],a.tobytes())

    def jpg(name):
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',outdir+name+'.png','--out',D+name+'.jpg'],check=True)

    def read(path):
        subprocess.run(['sips','-s','format','bmp',path,'--out',outdir+'rgb.bmp'],check=True,stdout=subprocess.DEVNULL)
        bmp=open(outdir+'rgb.bmp','rb').read()
        w,h=struct.unpack_from('<ii',bmp,18)
        a=np.frombuffer(bmp,np.uint8,offset=struct.unpack_from('<I',bmp,10)[0]).reshape(abs(h),w,-1)
        return (a[::-1] if h>0 else a)[:,:,2::-1]

    seq=[frames(k,d)[0] for k in tables for d in range(0,16,2)]
    seq.extend(a for d in (4,10) for k in tables for a in frames(k,d))
    tiles=[pair(a) for a in seq]
    tiles.extend([np.full_like(tiles[0],(197,161,115))]*2)
    img=np.vstack([np.hstack(tiles[i:i+5]) for i in range(0,50,5)])
    save('check',img)
    jpg('check')
    def tile(k,d,f=0):
        return pair(frames(k,d*2)[f])[:,140:300]
    for k,n in [('idle',1),('aim',3),('run',6)]:
        for f in range(n):
            a=np.vstack([np.hstack([tile(k,d,f) for d in range(i,i+4)]) for i in (0,4)])
            save('audit_'+k+str(f),a.repeat(4,0).repeat(4,1))
    board=np.full((1432,2816,3),(197,161,115),np.uint8)
    board[:1024,:1536]=read(D+'gameview.png')
    for i,(k,d) in enumerate([('idle',0),('aim',2),('aim',4),('run',5)]):
        x,y=1536+i%2*640,i//2*636
        board[y:y+636,x:x+640]=tile(k,d).repeat(4,0).repeat(4,1)
    def strip():
        row=np.hstack([tile(k,d)[:158] for k in ('idle','aim') for d in range(8)])
        return row.reshape(79,2,1280,2,3).mean((1,3)).astype(np.uint8)
    board[1352:1431,128:1408]=strip()
    if os.path.exists(outdir+'second_old.hds'):
        data=open(outdir+'second_old.hds','rb').read()
        for i in range(struct.unpack_from("<I",data,12)[0]):
            v,w,h,m,*info=struct.unpack_from('<4I4iI',data,20+36*i)
            index[v,w,h,m]=info
        board[1273:1352,128:1408]=strip()
    save('wasteland',board)
    jpg('wasteland')
    if os.path.exists(outdir+'second_old.jpg'):
        save('both',np.hstack((read(outdir+'second_old.jpg')[:len(img)],img)))

if __name__=='__main__' and step=='check':
    check()
    sys.exit()

from common import *
from rifleman import grid_faces, coloured_mesh, cloth_material
from soldier import pose, ik
from hdpack import Pack, load
V=Vector
Z=V((0,0,1))
I=Matrix.Identity(3)
def rot(axis, angle):
    return Matrix.Rotation(angle,3,axis)

blue=(.039,.073,.165)
trim=(.115,.158,.214)
hide=(.113,.067,.045)
rope=(.235,.145,.086)
wrap=(.242,.205,.164)
black=(.018,.014,.012)
shorts=(.077,.070,.068)
hair=(.065,.033,.017)
rust=(.152,.061,.035)

def skin(q):
    x,y,z=q.T
    m=np.sin(56*x+27*z)*np.cos(34*y-43*z)
    gain=1+.31*m-.25*(m<-.65)+.26*(abs(x+.012*np.sin(50*z))<.006)
    return gain[:,None]*[.205,.143,.105]

def tan(q):
    return skin(q)*.81

class Body:
    def __init__(self):
        self.v,self.f,self.c=[],[],[]

    def surface(self,q,col,faces):
        n=len(self.v)
        self.f.extend(tuple(n+i for i in face) for face in faces)
        self.v.extend(q)
        self.c.extend(np.broadcast_to(col,q.shape))

    def profile(self,p,R,rows,col,n=14,cap=True):
        z,x,y=np.array(rows).T
        a=np.arange(n)*math.tau/n
        q=np.stack([np.outer(x,np.cos(a)),np.outer(y,np.sin(a)),np.repeat(z[:,None],n,1)],-1).reshape(-1,3)
        self.surface(q@np.array(R).T+np.array(p),col(q) if callable(col) else col,grid_faces(len(rows),n,cap))

    def ball(self,p,r,col,R=I):
        self.profile(p,R,[(r[2]*math.sin(t),r[0]*math.cos(t),r[1]*math.cos(t)) for t in np.linspace(-1.54,1.54,9)],col)

    def segment(self,a,b,radii,col):
        v=b-a
        self.profile(a,v.to_track_quat("Z","Y").to_matrix(),[(t*v.length,r,r) for t,r in radii],col)

    def rod(self,a,b,r,col,end=None):
        self.segment(a,b,[(0,r), (1,end or r)],col)

    def panel(self,rows,cols,fn):
        q,c=[],[]
        faces=[]
        for j in range(rows+1):
            for k in range(cols+1):
                p,col=fn(j/rows,k/cols)
                i=len(q)
                q.append(tuple(p))
                c.append(col)
                if j and k:
                    faces.append((i-cols-2,i-cols-1,i,i-1))
        self.surface(np.array(q),c,faces)

    def emit(self,W,name):
        mat=cloth_material(name,.86)
        shader=mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Specular IOR Level"].default_value=.08
        pigment=next(n for n in mat.node_tree.nodes if n.type=='ATTRIBUTE')
        mat.node_tree.links.new(pigment.outputs['Color'],shader.inputs['Emission Color'])
        shader.inputs['Emission Strength'].default_value=.63 if name=='launcher' else .49
        if name=='launcher':
            # A broad matte reflection keeps the top of the pale steel grey.
            nt=mat.node_tree
            ao=next(n for n in nt.nodes if n.type=='VECT_MATH')
            scale=nt.nodes.new('ShaderNodeVectorMath')
            scale.operation='SCALE'
            scale.inputs['Scale'].default_value=.62
            nt.links.new(ao.outputs[0],scale.inputs[0])
            nt.links.new(scale.outputs[0],shader.inputs['Base Color'])
        coloured_mesh(name,np.array(self.v),self.f,np.array(self.c),mat,W)

def coat(b,ch,C,knees,swing):
    # Sample only the blue cloth. The seams and repairs are modelled separately.
    def dye(a,row):
        x=(308 if math.sin(a)<0 else 1233)+85*math.cos(a)
        r,g,v=art[int(row),int(x)]
        gain=max(.32,min(1.85,(v/.37)**2)) if v>r*1.16 else .78
        return np.array(blue)*gain*(1+.25*math.cos(9*a+.048*row))
    def torso(t,u):
        a=u*math.tau
        row=400-233*t
        r=np.interp(t,[0,.12,.4,.79,1],[.161,.212,.183,.224,.138])
        fold=.011*math.sin(9*a+3*t)+.006*math.sin(5*a+16*t)
        x=(r+fold)*math.cos(a)
        y=(.147+fold-.045*t**7)*math.sin(a)
        return ch(x,y,.08+.453*t-.09*x),dye(a,row)
    b.panel(40,64,torso)
    b.ball(ch(0,0,.417),(.212,.134,.105),blue,C)
    for s in (-1,1):
        for a in np.linspace(-1.4,1.2,12):
            def seam(q):
                return ch(.196*s,.12*math.sin(q),.39+.105*math.cos(q)-s*.023)
            b.rod(seam(a),seam(a+.25),.013,trim)
    for j in range(3):
        z=.068+.016*j
        b.profile(ch(0,0,z),C,[(-.01,.195,.16),(0,.204,.169),(.01,.192,.159)],rope if j!=1 else hide,32)
    b.ball(ch(.074,-.157,.084),(.046,.031,.035),rope)
    b.rod(ch(.074,-.16,.08),ch(.108,-.21,-.122),.014,rope)
    # Five split gores follow the moving thighs. The centre front remains open.
    for j,(a0,a1,length) in enumerate([(-1.55,-.42,.394),(-.42,.78,.29),(.78,2.17,.435),(2.17,3.64,.35),(3.64,4.69,.31)]):
        def flap(t,u):
            a=a0+(a1-a0)*u+.105*(.5-u)*t
            h=t*(length+.042*math.sin(4*u+j)+.013*math.sin(13*u))
            x=math.cos(a)
            y=math.sin(a)
            fold=.016*math.sin(11*a+3*t)
            dy=(knees[int(x>0)].y-ch(0,0,0).y)
            # Sweep the forward panel over the raised knee, leaving the split at the centre.
            lift=max(0,-dy) if y<0 else max(0,dy)
            move=dy*min(1,h*2.36)*min(1,abs(x)*5)
            p=ch((.191+.106*t+fold)*x,(.156+.085*t+fold)*y,.068-.87*h+.13*abs(move)+.27*lift*t)
            p.y+=move+.15*y*lift*t
            if y<0:
                # When the thigh approaches horizontal, lift the front gore
                # over the shorts instead of letting it trail under the knee.
                rise=knees[int(x>0)].z-ch(0,0,0).z
                raised=min(1,max(0,(rise+.30)/.19))
                p.z+=raised*t*(.27+.07*abs(y))
                p.y-=raised*t*.045
            col=dye(a,410+195*t)
            if j in (0,2,3) and abs(u-.53+.04*math.sin(16*t))<.17 and .35<t<.69:
                col=(.168,.125,.095)
            if u<.06 or u>.94 or t>.93:
                col=trim
            if t>.965:
                col=hide
            return p,col
        b.panel(25,20,flap)
    for i in range(3):
        b.profile(ch(0,-.028,.469+.032*i),C@rot('Y',.12*(-1)**i),
                  [(-.029,.119,.148),(0,.157,.171),(.03,.131,.15)],np.array(wrap)*[.73,1,.88][i])
    for j in (0,1):
        def tail(t,u):
            p=ch(.052+t*(.256-.157*j+.157*(u-.5))+.042*math.sin(7*t),.081+t*(.51+.145*j),
                 .55-.20*t+.067*math.sin(6*t+j+swing)+.116*(u-.5)*(1-.55*t)-j*.125*t)
            return p,np.array(wrap)*(.84+.21*math.cos(10*u+4*t))
        b.panel(20,8,tail)

def head(b,ch,swing):
    H=rot('Z',.08*swing)@rot('X',-.21)
    p=ch(.024,-.044,.646)
    face=lambda x,y,z:p+H@V((x,y,z))
    b.rod(ch(0,0,.45),p,.078,tan)
    b.profile(p,H,[(-.124,.047,.068),(-.081,.078,.099),(-.014,.092,.115),
                   (.045,.098,.113),(.098,.073,.091),(.123,.034,.041)],skin,26)
    for s in (-1,1):
        b.ball(face(s*.092,0,-.021),(.017,.027,.033),skin,H)
        b.rod(face(s*.012,-.117,.011),face(s*.072,-.084,.018-.023*(s>0)),.018,tan)
        b.rod(face(s*.016,-.114,-.008),face(s*.058,-.097,-.009-.021*(s>0)),.008,black)
    b.ball(face(-.074,-.075,.039),(.012,.01,.009),hide,H)
    b.rod(face(0,-.11,0),face(.004,-.139,-.048),.016,skin,.021)
    b.rod(face(-.026,-.094,-.074),face(.032,-.093,-.085),.006,hide)
    # Receding hairline with separate tapered locks rooted below the crown.
    for i in range(25):
        a=i*.205-.80
        x,y=math.cos(a),math.sin(a)
        base=face(.074*x,.089*y,.046+.031*math.sin(i*5))
        tip=base+H@V((.056*x,.046+.029*y,.071*math.sin(4*i)-.033))
        b.segment(base,tip,[(0,.014),(.45,.009),(1,.001)],hair if i%3 else hide)

    # Wisps comb back from either temple, leaving the centre bare.
    for i in range(14):
        a=.32+i*.198
        x,y=math.cos(a),math.sin(a)
        root=face(.052*x,.061*y,.092+.009*math.sin(5*i))
        bend=face(.079*x,.091*y,.116+.014*math.cos(3*i))
        end=face(.119*x+.021,.136*y+.045,.044+.032*math.cos(i))
        col=hair if i%3 else hide
        b.rod(root,bend,.009,col,.007)
        b.rod(bend,end,.007,col,.001)

def model(k,f,d,at):
    run,aim=k=='run',k=='aim'
    P=pose(k,f/6)
    recoil=[0,.36,1][f] if aim else 0
    swing=math.cos(math.tau*f/6) if run else 0
    pelvis=P['pel']-Z*(.07 if run else .04)
    pelvis.y+=.06*recoil
    C=rot('Z',P['yaw']*.65)@rot('X',(.19 if run else P['lean'])-.17*recoil)
    ch=lambda x,y,z:pelvis+C@V((x,y,z))
    W=Matrix.Translation(at)@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(METER*.765,4)
    b=Body()
    knees=[]
    for i,s in enumerate((-1,1)):
        hip=pelvis+V((s*.095,0,-.015))
        ankle=P['feet'][i]-Z*.018
        if aim:
            ankle.y-=s*.115
        knee,_=ik(hip,ankle,.446,.457,V((s*.18,-1,0)))
        knees.append(knee)
        b.segment(hip+Z*.08,knee,[(0,.097),(.26,.122),(.74,.096),(1,.107)],shorts)
        b.ball(knee,(.069,.071,.077),tan)
        b.segment(knee,ankle,[(0,.056),(.33,.071),(.55,.061),(.87,.034),(1,.039)],tan)
        F=rot('X',-P['pitch'][i])
        foot=lambda y,z:ankle+F@V((0,y,z))
        b.ball(foot(-.052,-.022),(.062,.135,.05),tan,F)
        b.ball(foot(-.053,-.058),(.068,.144,.016),black,F)
        b.ball(foot(-.116,-.023),(.067,.024,.054),hide,F)
        b.ball(foot(.001,.009),(.055,.058,.022),hide,F)
        b.rod(foot(-.12,.013),foot(-.013,.034),.013,hide)
    b.ball(pelvis,(.18,.145,.13),shorts)
    coat(b,ch,C,knees,swing)
    b.emit(W,'linen')
    h=Body()
    head(h,ch,swing)
    h.emit(W,'head')
    g,b=Body(),Body()
    pitch=.055+.72*recoil if aim else (-1.24+.065*swing if run else -1.26)
    yaw=rot('Z',0 if aim else 1.03)
    R=yaw@rot('X',-pitch)
    axis=R@V((0,-1,0))
    down=R@(-Z)
    pivot=ch(-.204,0,.554) if aim else ch(-.301,-.145,.522)
    center=pivot-down*.079+axis*(.045-.105*recoil)
    pt=lambda q,z=0:center+axis*q-down*z
    # Bend a thin leather strip from chest to back over the deltoid.
    pad,colors=[],[]
    for v in np.linspace(-1,1,21):
        for side in (1,-1):
            for u in np.linspace(-side,side,11):
                z=.569-.093*v**4-.018*u*u+.011*side
                pad.append(ch(-.219+.094*u,.137*v,z))
                edge=max(abs(u),abs(v))
                colors.append(rope if edge>.96 else (np.array(hide)*.5 if edge>.79 else hide))
    b.surface(np.array(pad),colors,grid_faces(21,22))
    for i,s in enumerate((-1,1)):
        shoulder=ch(s*.205,0,.451-.029*s)
        hand=pt(.202 if not i else .398,-.156 if not i else -.103)
        elbow,_=ik(shoulder,hand,.311,.361,C@V((s*.54,.75,-1)))
        size=1.09 if i else .94
        b.ball(shoulder,(.084,.089,.095),skin)
        b.segment(shoulder,elbow,[(0,.073),(.44,.072*size),(.84,.05),(1,.046)],skin)
        b.ball(elbow,(.053,)*3,tan)
        b.segment(elbow,hand,[(0,.045),(.29,.063*size),(.8,.036),(1,.039)],tan)
        b.ball(hand,(.055,.066,.061),tan,R)
        for j in (-1,0,1):
            q=hand+axis*(j*.032)+V((.043*s,0,0))
            b.rod(q+down*.023,q-down*.065,.019,skin)
        b.ball(hand-V((s*.045,0,0))-down*.039,(.022,.046,.031),skin,R)
    b.emit(W,'arms')
    T=yaw@rot('X',math.pi/2-pitch)
    # Local depressions and iron oxide along the edges of the collars.
    rings=(.141,.527,.752)
    tube,finish=[],[]
    for z in np.linspace(-.85,.85,101):
        gap=min(abs(abs(z)-t-.018) for t in rings)
        for a in np.arange(28)*math.tau/28:
            n=math.sin(5*a+28*z)*math.cos(3*a-17*z)
            dent=sum(math.exp(-((z-t)/.055)**2-8*(1-math.cos(a-angle)))
                     for t,angle in [(-.63,1.1),(-.35,2.7),(-.29,.5),(.07,1.4),(.32,2.3),(.65,.6)])
            r=.074-.010*dent+.0015*n
            tube.append(center+T@V((r*math.cos(a),r*math.sin(a),z)))
            col=np.array([.219,.216,.211])*(1+.105*n-.36*dent)
            if gap<.032+.019*n:
                col=np.array(rust)*(1.05+.36*n)
            finish.append(col)
    g.surface(np.array(tube),finish,grid_faces(101,28,False))
    g.profile(center,T,[(.85,.061,.061),(-.85,.061,.061)],black,28,False)
    for s in (-1,1):
        g.profile(center,T,[(s*.85,.061,.061),(s*.85,.076,.076)],(.191,.187,.177),28,False)
        for t in rings:
            g.rod(pt(t*s),pt((t+.036)*s),.082,hide)
            g.rod(pt(t*s),pt((t+.01)*s),.085,rope)
    for q in (.202,.398):
        g.rod(pt(q),pt(q,-.216 if q<.3 else -.15),.03,hide)
    g.rod(pt(.535,.064),pt(.55,.169),.013,hide)
    g.rod(pt(.55,.169),pt(.49,.16),.012,hide)
    g.rod(pt(.49,.16),pt(.49,.129),.011,hide)
    g.emit(W,'launcher')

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
    image=bpy.data.images.load(D+'turnaround.png')
    w,h=image.size
    art=np.empty(w*h*4,np.float32)
    image.pixels.foreach_get(art)
    art=art.reshape(h,w,4)[::-1,:,:3]
    preview=step=='preview'
    rows=[('idle',0),('aim',0),('run',2)] if preview else [(step,f) for f in range(dict(idle=1,aim=3,run=6)[step])]
    dirs=[0,2,4,5] if preview else range(8)
    for j,(k,f) in enumerate(rows):
        for i,d in enumerate(dirs):
            model(k,f,d,ground(i*CW+AX,j*CH+AY))
    mesh_object('ground',[(-30,-90,0),(90,-90,0),(90,30,0),(-30,30,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,CW*len(dirs),CH*len(rows),4)
    render(sc,'bazooka_'+step+'.png',6 if preview else 16,transparent=True)


if __name__=='__main__':
    if step=='preview':
        render_sheet(step)
        px=load(outdir+'preview.png').astype(float)
        rgb=np.minimum(255,px[:,:,2::-1]+(1-px[:,:,3:4]/255)*[197,161,115]).astype(np.uint8)
        cells=rgb.reshape(3,208,4,216,3)[:,33:153,:,32:176]
        a=cells.reshape(360,576,3)
        small=a.reshape(180,2,288,2,3).mean((1,3)).astype(np.uint8)
        K.png(outdir+'detail.png',2304,1440,a.repeat(4,0).repeat(4,1).tobytes())
        K.png(outdir+'small.png',288,180,small.tobytes())
    elif step=='finish':
        for kind in tables:
            render_sheet(kind)
        pack_frames()
    elif step=='pack':
        pack_frames()
    else:
        render_sheet(step)
