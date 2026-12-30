"""Wasteland rifleman. Run preview, idle, aim, run, pack and check in order."""
import os, sys, struct, subprocess, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
if 'bpy' in sys.modules:
    from common import *
    from rifleman import (REST, PEL, L_ARM, L_FORE, L_THIGH, L_SHIN,
                          grid_faces, coloured_mesh, cloth_material, gun_parts)
    from soldier import pose, ik
    from hdpack import Pack, load
    V = Vector

ART = K.R+'art/design/rifleman/'
OUTFILE = K.R+'art/prototype/out/rifleman_'
OLD = K.R+'art/prototype/out/queue/rifleman-v3.hds'
LIVE = K.R+'bin/HD/rifleman.hds'
CW, CH, AX, AY = 72,64,24,38
ANIMS = dict(idle=(1344,[0]), aim=(1408,[0,1,.55,.2]), run=(1472,[i/6 for i in range(6)]))
SAND = (204,169,117)


def png(name, board):
    K.png(OUTFILE+name+'.png',board.shape[1],board.shape[0],board.tobytes())


def jpg(name, board):
    png(name,board)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',OUTFILE+name+'.png',
                    '--out',ART+name+'.jpg'],check=True,stdout=subprocess.DEVNULL)


def readpack(path):
    data=open(path,'rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,84)
    entries={}
    for i in range(84):
        v,w,h,m,x,y,a,b,o=struct.unpack_from('<4I4iI',data,20+36*i)
        p=np.frombuffer(data,np.uint8,a*b*5,o)
        rgba=p[:a*b*4].reshape(b,a,4)
        mask=p[a*b*4:].reshape(b,a)
        cover=(mask[rgba[:,:,3]>242]>128).mean()
        rgb=np.clip(rgba[:,:,2::-1]+np.array(SAND)*(1-rgba[:,:,3:]/255),0,255).astype('uint8')
        entries[v,w,h,m]=x,y,rgb,cover
    return entries


def check(old=False):
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    mob=level.tab('MOBD')[34]
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    pal[0]=SAND
    entries=readpack(OLD if old else LIVE)
    frames={}
    for action,(off,times) in ANIMS.items():
        for d in range(16):
            seq=level.u(mob+off+4*d)
            assert seq+4+4*len(times) not in level.ptr
            for i in range(len(times)):
                assert seq+4+4*i in level.ptr
                f=level.u(seq+4+4*i)
                ox,oy=struct.unpack_from('<ii',level.d,f)
                im=level.u(f+12)
                w,h,pixels,flags,_=level.sprite(im)
                key=K.raw_hash(level,im)[2],w,h,flags&1
                raw=pal[np.frombuffer(pixels,np.uint8).reshape(h,w)].repeat(4,0).repeat(4,1)
                frames[action,d,i]=ox*4,oy*4,raw,key
    assert {v[3] for v in frames.values()}==set(entries)
    cover=[e[3] for e in entries.values()]
    print(len(frames),'slots, mask min/mean',min(cover),np.mean(cover))
    anchors={}
    for d in range(0,16,2):
        bounds=[]
        for (_,direction,_),(ox,oy,raw,key) in frames.items():
            if direction!=d: continue
            x,y,rgb,_=entries[key]
            bounds.append((min(x,0)-ox,min(y,0)-oy,max(raw.shape[1],x+rgb.shape[1])-ox,max(raw.shape[0],y+rgb.shape[0])-oy))
        l,t=np.min(bounds,axis=0)[:2]
        r,b=np.max(bounds,axis=0)[2:]
        anchors[d]=(np.clip(78,-l,192-r),np.clip(113,-t,192-b))
    def tile(ref,pack=entries,size=192):
        ox,oy,raw,key=frames[ref]
        x,y,rgb,_=pack[key]
        board=np.full((size,size*2,3),SAND,np.uint8)
        for i,(a,b,img) in enumerate(((0,0,raw),(x,y,rgb))):
            u=anchors[ref[1]][0]+a-ox
            v=anchors[ref[1]][1]+b-oy
            h,w=img.shape[:2]
            assert 0<=u<=size-w and 0<=v<=size-h,(ref,u,v,w,h)
            u+=size*i
            board[v:v+h,u:u+w]=img
        return board
    refs=[(a,2*d,0) for a in ANIMS for d in range(8)]
    refs+=[(a,d,i) for d in (4,10) for a,(_,ts) in ANIMS.items() for i in range(len(ts))]
    # Fit each action to one fixed origin for the whole cycle, at native 4x.
    sheet=np.full((1600,1600,3),SAND,np.uint8)
    for j,ref in enumerate(refs):
        height=176 if 5<=j<15 else 156
        y,x=j//5*156+min(2,max(0,j//5-1))*20,j%5*320
        cycle=np.stack([tile((*ref[:2],i)) for i in range(len(ANIMS[ref[0]][1]))])
        yy,xx=np.where((cycle!=SAND).any(axis=(0,3)))
        # Allow the longer shadow of a previous pack in comparisons.
        top=int(np.clip((int(yy.min()+yy.max())-height+1)//2,0,192-height))
        assert yy.max()-yy.min()<height,(ref,yy.min(),yy.max())
        west=xx[xx<192]
        left=int(np.clip((int(west.min()+west.max())-127)//2,0,64))
        assert west.max()-west.min()<128
        row=cycle[ref[2],top:top+height]
        sheet[y:y+height,x:x+320]=np.concatenate([row[:,left:left+128],row[:,192:]],axis=1)
    if old:
        png('old',sheet)
        return
    jpg('check',sheet)
    allrefs=[(a,d,i) for a,(_,ts) in ANIMS.items() for i in range(len(ts)) for d in range(0,16,2)]
    for j in range(0,len(allrefs),8):
        # Trim blank margins only. Keep all the pixels of the cast shadow.
        images=[entries[frames[ref][3]][2] for ref in allrefs[j:j+8]]
        w=max(img.shape[1] for img in images)+4
        h=max(img.shape[0] for img in images)+4
        b=np.full((2*h,4*w,3),SAND,np.uint8)
        for i,img in enumerate(images):
            dy,dx=img.shape[:2]
            x=i%4*w+(w-dx)//2
            y=i//4*h+(h-dy)//2
            b[y:y+dy,x:x+dx]=img
        png('detail%d'%(j//8),b.repeat(4,0).repeat(4,1))
    if os.path.exists(OLD) and os.path.exists(ART+"gameview.png"):
        prev=readpack(OLD)
        assert set(entries)==set(prev)
        board=np.full((1740,3072,3),SAND,np.uint8)
        subprocess.run(['sips','-s','format','bmp',ART+'gameview.png','--out',OUTFILE+'goal.bmp'],check=True)
        goal=np.fromfile(OUTFILE+'goal.bmp',np.uint8,offset=54).reshape(1024,1536,3)[:,:,::-1]
        board[256:1280,:1536]=goal
        for i,d in enumerate((6,10,14,2)):
            ref='aim',d,0
            for k,p in enumerate((prev,entries)):
                img=tile(ref,p)[:,192:]
                x=220+768*i+192*k
                board[1540:1732,x:x+192]=img
            y,x=i//2*768,1536+i%2*768
            board[y:y+768,x:x+768]=img.repeat(4,0).repeat(4,1)
        jpg('wasteland',board)


# Local coordinates in metres. Each assembly is rigid in its joint frame.
BLUE=(.033,.08,.263)
ROLL=(.061,.127,.326)
PANTS=(.028,.064,.172)
SEAM=(.008,.017,.055)
SKIN=(.252,.146,.073)
BOOT=(.097,.065,.046)
HIDE=(.157,.098,.069)
ROPE=(.386,.293,.196)
STEEL=(.164,.156,.144)
BLACK=(.036,.032,.03)
X,Y,Z=np.eye(3)


class Mesh:
    def __init__(self):
        self.v,self.f,self.c=[],[],[]
        self.n=0

    def add(self,v,f,c):
        v=np.asarray(v).reshape(-1,3)
        self.v.append(v)
        self.f.extend(tuple(j+self.n for j in face) for face in f)
        self.c.append(np.broadcast_to(np.asarray(c).reshape(-1,3),v.shape))
        self.n+=len(v)

    def tube(self,a,b,r,c,profile=None,tex=None,quilt=False,power=1):
        # Cross-sections run from a to b. Cloth folds have fixed sheet coordinates.
        a,b=np.array(a),np.array(b)
        axis=(b-a)/np.linalg.norm(b-a)
        u=np.cross(axis,Y if abs(axis[1])<.9 else Z)
        u/=np.linalg.norm(u)
        v=np.cross(axis,u)
        n=32 if tex else 14
        if profile is None: profile=[(0,.86),(.12,1),(.88,1),(1,.86)]
        t,w=np.array(profile).T
        if tex:
            t2=np.unique(np.r_[t,np.linspace(0,1,39)])
            w=np.interp(t2,t,w)
            t=t2
        t=t[:,None]
        q=np.arange(n)*math.tau/n
        ca,sa=np.cos(q),np.sin(q)
        gain=1
        radius=w[:,None]
        if tex:
            # Compression folds at the belt, crotch, elbow and boot cuffs.
            creases={
                'coat':(.19,.29,.38,.78),
                'thigh':(.24,.34,.71,.84),
                'calf':(.17,.3,.68,.78),
                'sleeve':(.21,.66,.83),
                'roll':(.21,.29,.69,.78),
                'head':(.16,.34),
                'skin':(.76,)
            }
            gain=np.ones((len(t),n))
            ridge=np.zeros_like(gain)
            for i,pos in enumerate(creases[tex]):
                d=t-pos+(.025 if tex=='roll' else .065)*np.sin(q*2+i*1.8)
                valley=np.exp(-(d/.028)**2)
                lip=np.exp(-((d-.044)/.033)**2)
                ridge+=lip-valley
                gain+=.32*lip-.68*valley
            if tex=='skin':
                gain=.94+.16*np.sin(3*q+5*t)+.15*ridge-.3*np.exp(-((t-.8)/.12)**2)
            else:
                pleat=np.cos((9 if tex=='head' else 6)*q+2*t)
                gain+=.14*pleat
                radius=radius*(1+.068*ridge+.028*pleat)
                seam=np.cos(q-.25*np.sin(3*t))>.991
                gain*=np.where(seam,.29,1)
            if quilt:
                stitch=np.maximum(np.cos(4*q+12*t),np.cos(4*q-12*t))>.87
                radius*=np.where(stitch,.91,1)
                gain*=np.where(stitch,.38,1.12)
            c=np.asarray(c)*np.clip(gain,.14,1.58)[:,:,None]
        rx,ry=np.broadcast_to(r,(2,))
        curve=lambda z:np.sign(z)*abs(z)**power
        ring=np.outer(curve(ca)*rx,u)+np.outer(curve(sa)*ry,v)
        pts=a+(b-a)*t[:,:,None]+ring*radius[:,:,None]
        self.add(pts,grid_faces(len(t),n),c)

    def oval(self,p,r,c):
        x,y,z=r
        self.tube(p-z*Z,p+z*Z,(x,y),c,[(.5-.5*math.cos(t),max(.04,math.sin(t))) for t in np.linspace(0,math.pi,10)])

    def block(self,p,r,c):
        x,y,z=r
        self.tube(p-z*Z,p+z*Z,(x,y),c,power=.28)

    def show(self,name,world):
        if hasattr(self,'mesh'):
            ob=bpy.data.objects.new(name,self.mesh)
            bpy.context.scene.collection.objects.link(ob)
            ob.matrix_world=world
            return ob
        mat=cloth_material('ragged',.88)
        mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
        ob=coloured_mesh(name,np.concatenate(self.v),self.f,np.concatenate(self.c),mat,world)
        self.mesh=ob.data
        return ob


def blanket(m):
    # A raised spiral at each end of the roll, pinched at the lashings.
    p=np.array([0,.214,.46])
    m.tube(p-.311*X,p+.311*X,.124,ROLL,[(0,.86),(.04,.98),(.17,1),(.26,.91),(.46,1.04),(.66,1),(.74,.91),(.88,1.03),(.98,.97),(1,.86)],'roll')
    for s in (-1,1):
        for k in (-1,1):
            a=p+X*(s*.15+.016*k)
            m.tube(a-.015*X,a+.015*X,.131,ROPE)
        m.oval(p+s*.15*X+.114*Y+.04*Z,(.031,.023,.026),ROPE)
        for j in range(32):
            def coil(i):
                q=i*.41
                return p+s*.314*X+(.009+.00296*i)*(math.sin(q)*Y+math.cos(q)*Z)
            m.tube(coil(j),coil(j+1),.016,BLUE)
    for i in range(3):
        a=p+(.255+i*.022)*X+.101*Y-.046*Z
        m.tube(a,a+.021*X-(.102+.034*(i%2))*Z,.023,BLUE,[(0,1),(1,.18)])


def head(face,scarf):
    face.tube((0,0,-.09),(0,-.01,.1),.077,SKIN)
    face.tube((0,-.065,.012),(0,-.04,.225),(.093,.102),SKIN,
              [(0,.57),(.14,.82),(.43,1),(.75,.98),(1,.63)],power=.77)
    face.oval((0,.004,.117),(.096,.097,.117),BOOT)
    face.oval((0,-.157,.093),(.019,.031,.033),SKIN)
    face.oval((0,-.125,.041),(.075,.044,.051),(.063,.044,.031))
    for s in (-1,1):
        face.oval((s*.091,-.041,.093),(.017,.026,.033),SKIN)
        face.oval((s*.044,-.147,.129),(.044,.021,.018),BLACK)
    scarf.tube((0,-.037,.117),(0,-.031,.261),(.115,.144),BLUE,
               [(0,.96),(.1,1),(.22,.91),(.32,.99),(.6,.86),(.86,.58),(1,.18)],'head')
    scarf.oval((0,.114,.166),(.059,.057,.048),BLUE)
    for s in (-1,1):
        pts=[(0,.10,.144),(.03*s,.166,.144),(.077+.041*s,.215,.127),(.155+.046*s,.229,.077+.018*s),(.232+.025*s,.268-.058*s,.008+.025*s)]
        for i in range(4):
            scarf.tube(pts[i],pts[i+1],(.04,.021),PANTS if i!=2 else BLUE,[(0,1),(1,.34 if i==3 else 1)])


def jacket(m):
    m.tube((0,0,.016),(0,.007,.64),(.2,.139),BLUE,
           [(0,.97),(.22,.92),(.34,1),(.41,.94),(.64,1.04),(.84,1.09),(.93,.92),(1,.46)],'coat')
    m.tube((0,0,.03),(0,0,.118),(.199,.154),HIDE)
    m.tube((.136,-.094,.59),(-.171,-.142,.07),(.033,.02),HIDE)
    m.tube((.133,.091,.58),(-.16,.146,.04),(.029,.019),HIDE)
    for x,y,z in ((.004,-.167,.069),(.139,-.135,.124),(.12,.14,.025)):
        m.block((x,y,z),(.065,.045,.078),(.32,.241,.156))
        m.block((x,y*1.17,z+.038),(.069,.027,.038),ROPE)
        m.block((x,y*1.32,z+.006),(.014,.009,.041),HIDE)
    m.oval((-.212,-.02,.005),(.066,.083,.103),(.205,.176,.141))
    m.tube((-.217,-.02,.082),(-.225,-.02,.125),.034,STEEL)
    blanket(m)


def leg(thigh,shin,boot,s):
    thigh.tube((0,0,.075),(0,0,-.44),(.109,.12),PANTS,
               [(0,.8),(.2,1),(.5,1.04),(.8,.94),(.88,.98),(1,.68)],'thigh')
    # Five overlapping panels on the outer half of the two thighs.
    for angle,length in ([(.62,.201),(2.39,.31)] if s<0 else [(.39,.38),(1.56,.305),(2.73,.218)]):
        v,f,c=[],[],[]
        for j,t in enumerate((0,.32,.71,.85,.94,1)):
            for k in range(9):
                u=(k-4)/4
                q=angle+u*(.77 if s<0 else .55)*(1-.17*t)
                r=.112+.084*t+.009*math.cos(5*u+angle)
                z=.063-length*t+(.059*u+.024*math.sin(k*2+angle))*t**4
                v.append((s*r*math.sin(q),-r*math.cos(q),z))
                dye=(BLUE,BLUE,ROLL,(.158,.111,.069),(.054,.034,.02),BLACK)[j]
                c.append(np.array(dye)*(.54 if k in (0,8) else 1+.24*math.cos(5*u)))
                if j and k:
                    n=len(v)-1
                    f.append((n-10,n-9,n,n-1)[::s])
        thigh.add(v,f,c)
        # Stitch a patch onto the outer panel of each leg, following the cloth.
        if angle in (.62,1.56):
            def patch(u,t):
                q=angle+u*(.77 if s<0 else .55)*(1-.17*t)
                r=.129+.084*t+.009*math.cos(5*u+angle)
                return np.array([s*r*math.sin(q),-r*math.cos(q),.063-length*t])
            for k in range(4):
                u=k*.3-.6
                thigh.add([patch(x,t) for t in (.3,.67) for x in (u,u+.3)],
                          [(0,1,3,2)],(.106,.153,.227))
                for t in (.31,.66):
                    thigh.tube(patch(u,t),patch(u+.18,t),.006,ROPE)
    shin.tube((0,0,.064),(0,0,-.355),(.092,.103),PANTS,
              [(0,.7),(.15,1),(.4,.91),(.65,1),(.71,.83),(.84,.95),(1,.58)],'calf')
    if s<0:
        # The upper lip of the tyre stays above the patella when the knee bends.
        thigh.tube((0,0,-.317),(0,-.022,-.428),(.116,.133),(.013,.011,.009))
        thigh.oval((0,-.101,-.383),(.115,.079,.094),(.009,.008,.007))
        for z in (-.337,-.386):
            thigh.block((0,-.172,z),(.079,.014,.013),(.041,.034,.029))
        shin.oval((0,-.08,-.019),(.119,.088,.128),(.009,.008,.007))
        for k in (-1,0,1):
            shin.block((0,-.163,-.016+k*.052),(.081,.014,.016),(.039,.033,.027))
        for z in (.035,-.084):
            shin.tube((0,-.019,z),(0,-.019,z+.023),(.112,.119),BLACK)
    else:
        shin.block((0,-.093,-.024),(.064,.018,.074),BLUE)
        for i in range(4):
            a=-.135-i*.05
            shin.tube((0,0,a),(.012*(-1)**i,0,a-.071),(.113,.122),ROPE if i%2 else (.224,.164,.101))
    boot.tube((0,0,-.072),(0,0,.111),(.072,.086),BOOT)
    boot.block((0,-.055,-.094),(.078,.152,.024),BLACK)
    boot.oval((0,-.066,-.046),(.079,.147,.064),BOOT)
    boot.oval((0,-.148,-.054),(.078,.074,.052),HIDE)
    for k in range(3):
        boot.block((0,-.084,.012+.03*k),(.039,.01,.006),HIDE)


def rifle(m):
    import rifleman as base
    for kind,p,h,col in gun_parts():
        c={base.WOOD:(.114,.057,.031),base.WRAP:ROPE,base.STEEL:STEEL,base.DARK:BLACK}[col]
        if kind=='tube':
            r,l=h
            if p[1]==.735:
                m.tube(p-l*Y,p+l*Y,r,c,[(0,1),(1,1),(1,.64),(.66,.64)])
            else:
                m.tube(p-l*Y,p+l*Y,r,c)
        else:
            m.block(p,h,c)
    for k in range(3):
        m.block((0,-.231+.035*k,.033),(.03,.011,.045),(.29,.224,.145))


def build():
    parts={k:Mesh() for k in ('jacket','face','scarf','rifle','hips')}
    jacket(parts['jacket'])
    head(parts['face'],parts['scarf'])
    rifle(parts['rifle'])
    parts['hips'].oval((0,0,-.014),(.19,.132,.13),PANTS)
    for i,s in enumerate((-1,1)):
        for k in ('thigh','shin','boot','arm','fore','hand'):
            parts[k,i]=Mesh()
        leg(parts['thigh',i],parts['shin',i],parts['boot',i],s)
        for k,l,r in [('arm',L_ARM,.074),('fore',L_FORE,.056)]:
            m=parts[k,i]
            if s<0:
                m.tube((0,0,.049),(0,0,-l-.025),r,SKIN,[(0,.45),(.13,1),(.35,1.04),(.61,.86),(.88,.7),(1,.49)],'skin')
            else:
                m.tube((0,0,.063),(0,0,-l-.044),r*1.55,(.04,.098,.278),[(0,.47),(.16,1),(.4,.95),(.73,1),(.86,.88),(1,.6)],'sleeve',True)
                m.tube((0,0,-l+.02),(0,0,-l-.014),r*1.48,PANTS)
        if s>0:
            m.tube((0,0,-l-.008),(0,0,-l-.044),.073,SEAM)
        hand=parts['hand',i]
        hand.oval((0,0,0),(.058,.055,.052),BOOT)
        hand.oval((.017*s,.01,.037),(.046,.04,.031),SKIN)
    return parts


def soldier(parts,kind,t,heading,at,change=None):
    P=pose(kind,t)
    P.update(change or {})
    W=Matrix.Translation(at) @ Matrix.Rotation(heading,4,'Z') @ Matrix.Scale(METER,4)
    def place(k,p,R):
        parts[k].show(str(k),W @ Matrix.Translation(p) @ R.to_4x4())
    def limb(k,a,b,length):
        R=V((0,0,1)).rotation_difference(a-b).to_matrix()
        place(k,a,R @ Matrix.Diagonal((1,1,(a-b).length/length)))
    pel = P["pel"] + V((0, 0, -0.045 if kind == "idle" else -0.035))
    yaw = Matrix.Rotation(P["yaw"], 3, "Z")
    C = yaw @ Matrix.Rotation(P["lean"], 3, "X")
    hipR = Matrix.Rotation(P["yaw"] * 0.35, 3, "Z") if kind == "aim" else Matrix.Rotation(-P["yaw"] * 0.4, 3, "Z")
    ch = lambda q: pel + C @ (q - PEL)
    neck = ch(REST["neck"])
    H = Matrix.Rotation(P["yaw"] * 0.15, 3, "Z") @ Matrix.Rotation(P["lean"] * 0.3, 3, "X")
    if kind == "aim":
        H = Matrix.Rotation(-0.05, 3, "Z") @ Matrix.Rotation(0.16, 3, "Y") @ Matrix.Rotation(0.12, 3, "X")
        neck = neck + V((-0.035, -0.045, -0.02))
    # weapon frame
    d = P["gdir"].normalized()
    if P["gun"] is None:
        # t is the recoil: the weapon kicks straight back into the shoulder
        grip = pel + V((-0.125, -0.37 + 0.07 * t, 0.565 + 0.012 * t))
    else:
        grip, d = pel + C @ (P["gun"] + V((0, -0.045, 0.05))), yaw @ d
    up = V((0, 0, 1)) if kind == "aim" else V((0, -0.55, 0.85))
    side = d.cross(up).normalized()
    up = side.cross(d).normalized()
    G = Matrix((side, d, up)).transposed()
    at_g = lambda q: grip + G @ (V(q) * 1.10)
    hands = [at_g((0, -0.012, -0.028)), at_g((0, 0.30, 0.012))]
    if kind != "aim":
        hands[1] = at_g((0, 0.27, 0.012))
    place('hips',pel,hipR)
    place('jacket',pel,C)
    place('face',neck,H)
    place('scarf',neck,H)
    if P.get('hands'):
        hands=P['hands']
    else:
        place('rifle',grip,G*1.10)
    for i,s in enumerate((-1,1)):
        sh=ch(REST['sh',i])
        pole=C @ V((s*.75,.25,-.65))
        el,wr=ik(sh,hands[i]-(hands[i]-sh).normalized()*.045,L_ARM,L_FORE,pole)
        limb(('arm',i),sh,el,L_ARM)
        limb(('fore',i),el,hands[i],L_FORE)
        place(('hand',i),hands[i],G)
        hip=pel+hipR @ (REST['hip',i]-PEL)
        kn,an=ik(hip,P['feet'][i]+V((0,0,.028)),L_THIGH,L_SHIN,V((s*.12,-1,.1)))
        limb(('thigh',i),hip,kn,L_THIGH)
        limb(('shin',i),kn,an,L_SHIN)
        place(('boot',i),an,Matrix.Rotation(-P['pitch'][i],3,'X') @ Matrix.Rotation(s*.1,3,'Z'))


def draw(kind):
    sc=reset()
    short_shadows()
    preview=kind=='preview'
    parts=build()
    dirs=[3,5,7,1] if preview else range(8)
    rows=[('aim',0),('idle',0),('run',.5)] if preview else [(kind,t) for t in ANIMS[kind][1]]
    for y,(action,t) in enumerate(rows):
        for x,d in enumerate(dirs):
            soldier(parts,action,t,math.pi-d*math.pi/4,ground(x*CW+AX,y*CH+AY))
    w,h=len(dirs)*CW,len(rows)*CH
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),(w*PX+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    path=OUTFILE+kind+'.png'
    render(sc,os.path.basename(path),7 if preview else 32,transparent=True)
    if preview:
        p=load(path,vivid=1.1,contrast=1.12,blue=1.13)
        b=np.clip(p[:,:,2::-1]+np.array(SAND)*(1-p[:,:,3:4]/255),0,255).astype(np.uint8)
        a=b.reshape(3,256,4,288,3)[:,22:206,:,10:202].reshape(3,184,4,192,3).reshape(552,768,3)
        png('proof',a)
        png('large',a[:184].repeat(4,0).repeat(4,1))
        mask=(p[:,:,3]>242)&(p[:,:,4]>128)
        print('blue',p[mask][:,2::-1].mean(0),'tone',p[p[:,:,3]>242][:,2::-1].mean(0),'mask',mask.sum()/(p[:,:,3]>242).sum())


def pack():
    p=Pack()
    for kind,(off,times) in ANIMS.items():
        sheet=load(OUTFILE+kind+'.png',vivid=1.1,contrast=1.12,blue=1.13)
        for d in (2,6,0,1,3,4,5,7):
            for f in range(len(times)):
                p.add(kind,34,off+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    assert len(p.found)==84
    if os.path.exists(OLD):
        assert set(p.found)==set(readpack(OLD))
    p.save('rifleman')


if __name__=='__main__':
    step=sys.argv[-1]
    if step=='check': check()
    elif step=='pack': pack()
    elif step=='old': check(True)
    else: draw(step)
