"""Crazy Harry. Run reference and check with Blender's Python, render steps via queue."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME = 'crazy_harry'
DES = K.R+'art/design/'+NAME+'/'
ANIM = dict(idle=(1344,1), aim=(1408,4), run=(1472,6))
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
M = L.tab('MOBD')[31]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
def source(a,d,f):
    off,n = ANIM[a]
    p = L.u(M+off+4*d)
    assert all(p+4*i in L.ptr for i in range(1,n+1)) and p+4*n+4 not in L.ptr
    r = L.u(p+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,r)
    im = L.u(r+12)
    w,h,b,m,_ = L.sprite(im)
    return (K.raw_hash(L,im)[2],w,h,m&1),x,y,np.frombuffer(b,np.uint8).reshape(h,w)

def reference():
    canvas=np.full((5*60,16*56,3),[193,164,123],np.uint8)
    for j,(a,f) in enumerate([('idle',0),('aim',0),('aim',2),('run',0),('run',2)]):
        keys=[]
        for d in range(16):
            key,x,y,p=source(a,d,f)
            if key not in keys: keys.append(key)
            print(keys.index(key),end=' ')
            h,w=p.shape
            u,v=d*56+28-x,j*60+40-y
            c=canvas[v:v+h,u:u+w]
            c[p!=0]=PAL[p[p!=0]]
        print(a)
    K.png(DES+'original.png',4480,1500,canvas.repeat(5,0).repeat(5,1).tobytes())


def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale,count)==(b'KHDS',1,4,84)
    index={}
    for i in range(count):
        fields=struct.unpack_from('<4I4iI',data,20+36*i)
        index[fields[:4]]=fields[4:]
    def read(a,d,f):
        key,x,y,p=source(a,d,f)
        u,v,w,h,o=index[key]
        px=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w)
        assert ((px[:,:,3]>210)&(mask>128)).sum()>60
        return p,x,y,px,u-4*x,v-4*y
    for a,(_,n) in ANIM.items():
        for d in range(16):
            for f in range(n): read(a,d,f)
    # Show each distinct heading once, then complete cycles facing E and SE.
    canvas=np.full((8*200,1600,3),[202,171,125],np.uint8)
    def pair(row,col,a,d,f):
        p,x,y,px,u,v=read(a,d,f)
        X=col*320+64-round((9 if a=='aim' else 0)*np.sin(d*np.pi/8))
        Y=row*200+dict(idle=154 if d==4 else 162,aim=132,run=144 if d in (4,6) else 162)[a]
        p=p.repeat(4,0).repeat(4,1)
        def lay(rgb,alpha,l,t):
            h,w=alpha.shape
            yy,xx=np.nonzero(alpha)
            xx,yy=xx+l+X,yy+t+Y
            valid=(xx>=0)&(xx<1600)&(yy>=0)&(yy<1600)
            dst=yy[valid],xx[valid]
            opacity=alpha[alpha>0][valid,None]/255
            canvas[dst]=np.minimum(255,rgb[alpha>0][valid]+canvas[dst]*(1-opacity))
        lay(PAL[p],(p>0)*255,-4*x,-4*y)
        lay(px[:,:,2::-1],px[:,:,3],148+u,v)
    poses=[(a,d,0) for a in ANIM for d in range(0,16,4 if a=='idle' else 2)]
    poses += [(a,d,f) for d in (4,6) for a in ('aim','run') for f in range(ANIM[a][1])]
    for i,item in enumerate(poses):
        pair(i//5,i%5,*item)
    path=K.R+'art/prototype/out/crazy_harry_check.png'
    K.png(path,1600,1600,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',DES+'check.jpg'],check=True)


    prefix=K.R+'art/prototype/out/crazy_harry_'
    sand=[202,171,125]
    poses=[(a,d,f) for a,(_,n) in ANIM.items()
           for d in range(0,16,4 if a=='idle' else 2) for f in range(n)]
    assert {source(*item)[0] for item in poses}==set(index)
    def tile(blob,item):
        key,x,y,p=source(*item)
        u,v,w,h,o=records[blob is data][key]
        px=np.frombuffer(blob,np.uint8,4*w*h,o).reshape(h,w,4)
        img=np.full((264,240,3),sand,np.uint8)
        l,t=111+u-4*x,184+v-4*y
        dst=img[t:t+h,l:l+w]
        dst[:]=np.minimum(255,px[:,:,2::-1]+dst*(1-px[:,:,3:]/255))
        return img
    def save(name,a):
        K.png(prefix+name+'.png',a.shape[1],a.shape[0],a.tobytes())
    def bmp(path):
        tmp=prefix+'rgb.bmp'
        subprocess.run(['sips','-s','format','bmp',path,'--out',tmp],check=True,stdout=subprocess.DEVNULL)
        raw=open(tmp,'rb').read()
        off=struct.unpack_from('<I',raw,10)[0]
        w,h=struct.unpack_from('<ii',raw,18)
        a=np.frombuffer(raw,np.uint8,offset=off).reshape(abs(h),w,-1)[:,:,2::-1]
        return a[::-1] if h>0 else a
    records=[{},index]
    tiles=[tile(data,item) for item in poses]
    for i in range(0,84,12):
        cells=[]
        for im in tiles[i:i+12]:
            y,x=np.nonzero(np.any(im!=sand,axis=2))
            l=int(np.clip((int(x.min())+int(x.max())-146)//2,0,94))
            t=int(np.clip((int(y.min())+int(y.max())-200)//2,0,64))
            cells.append(im[t:t+200,l:l+146])
        strip=np.vstack([np.hstack(cells[j:j+4]) for j in (0,4,8)])
        save('detail%d'%(i//12),strip.repeat(4,0).repeat(4,1))
    if os.path.exists(prefix+'rev3.jpg'):
        compare=np.hstack((bmp(prefix+'rev3.jpg'),bmp(DES+'check.jpg')))
        save('both',compare.reshape(800,2,1600,2,3).mean((1,3)).astype(np.uint8))
    if not os.path.exists(prefix+'rev3.hds'):
        return
    old=open(prefix+'rev3.hds','rb').read()
    for i in range(struct.unpack_from('<I',old,12)[0]):
        record=struct.unpack_from('<4I4iI',old,20+i*36)
        records[0][record[:4]]=record[4:]
    board=np.full((2052,2976,3),sand,np.uint8)
    board[328:1352,:1536]=bmp(DES+'gameview.png')
    for k,j in enumerate([2,0,1,54]):
        y,x=k//2*960,1536+k%2*720
        board[y:y+960,x:x+720]=tiles[j][10:250,28:208].repeat(4,0).repeat(4,1)
        x=k*744+252
        pair_im=np.hstack((tile(old,poses[j]),tiles[j]))
        board[1920:,x:x+240]=pair_im.reshape(132,2,240,2,3).mean((1,3))
    save('board',board)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',prefix+'board.png',
                    '--out',DES+'wasteland.jpg'],check=True)

CW,CH,AX,AY=56,66,26,46
def sheet(a): return os.path.join(K.R+"art/prototype/out",NAME+'_'+a+'.png')
def pack_sheets():
    from hdpack import Pack, load
    pack=Pack()
    for a,(offset,n) in ANIM.items():
        pixels=load(sheet(a))
        for d in range(0,16,4 if a=='idle' else 2):
            for f in range(n):
                pack.add(a,31,offset+4*d,d,f,pixels,d//2,f,(CW,CH),(AX,AY))
    pack.save(NAME)


def model(kind,f,tex):
    """Technician's articulated lofts, traced in the 2172 x 724 turnaround."""
    from common import Vector as V, Matrix, math
    from rifleman import superellipse, grid_faces, linear
    from soldier import Part, ik, pose
    rot=lambda a,axis='Z': Matrix.Rotation(a,3,axis)
    I=Matrix.Identity(3)
    groups={}
    def group(name):
        nonlocal vertices,faces,colors
        vertices,faces,colors=groups.setdefault(name,([],[],[]))
    vertices,faces,colors=[],[],[]
    group('body')
    blue=(.339,.433,.612)
    pants=(.308,.391,.554)
    skin=(.545,.469,.417)
    hand=(.504,.433,.38)
    scar=(.716,.562,.448)
    beard=(.439,.412,.383)
    rubber=(.282,.279,.271)
    steel=(.362,.357,.35)
    edge=(.399,.39,.375)
    hide=(.32,.251,.206)
    rust=(.49,.376,.306)
    brass=(.628,.536,.418)
    rag=(.545,.515,.467)
    scarf=(.566,.603,.636)
    dark=(.08,.056,.048)
    ppm=388
    def tube(profile,at,R,color,projection=None,power=2.2,torn=False):
        p=np.array(profile,float)
        n=48 if projection else 14
        rows=np.unique(np.r_[np.arange(p[0,0],p[-1,0],4),p[:,0]]) if projection else p[:,0]
        x,y,cy=[np.interp(rows,p[:,0],q)[:,None] for q in p.T[1:]]
        c,s=superellipse(n,power)
        X,Y=x*c,y*s+cy
        Z=np.broadcast_to(rows[:,None],X.shape).copy()
        rgb=np.broadcast_to(color,(*X.shape,3)).astype(float).copy()
        a=np.arange(n)*math.tau/n
        if projection:
            front,back,y0,y1=projection
            t=(Z-rows[0])/(rows[-1]-rows[0])
            col=np.where(s<0,front+X,back-X)
            r,g,b=tex[(y0+t*(y1-y0)).astype(int),col.astype(int)].transpose(2,0,1)
            if color in (blue,pants):
                folds=np.sin(4*a+.115*Z+2*np.sin(2*a+.023*Z))
                relief=.031*folds+.018*np.cos(.22*Z+7*a)
                X*=1+relief
                Y*=1+relief
                gain=np.where(b>1.13*r,np.clip((b/.37)**1.23,.46,1.43),.86)
                gain=.355+.695*gain
                # Stitching, puckers and earth rubbed into the weave in local coordinates.
                crease=np.sin(9*a+.20*Z+1.6*np.sin(3*a+.061*Z))
                X*=1+.017*crease
                Y*=1+.017*crease
                gain*=1+.115*crease
                gain[:,[1,n//2+1]]*=1.18
                dirt=np.clip((t-.74)*2,0,.5) if torn else 0
                spots=np.sin(a*12+Z*.043)*np.cos(.095*Z-3*a)
                wear=np.clip((spots-.61)*1.8,0,.58)+dirt
                # A rubbed flank and two faded repairs on the back of the shirt.
                if color==blue:
                    for u,v,w,h in [(1.08,255,.2,23),(2.2,213,.16,19),(4.19,289,.21,18)]:
                        patch=np.maximum(abs(a-u+.0017*(Z-v))/w,abs(Z-v+17*(a-u))/h)
                        wear=np.maximum(wear,np.clip((1.18-patch)*3,0,.75))
                        gain*=np.where(abs(patch-1)<.16,.68,1)
                rgb+=wear[...,None]*((.384,.313,.258)-rgb)
                gain*=1+.115*folds
                gain[:,[0,n//2]]*=.58
                if torn:
                    # Five separate trailing cloth points in the thigh frame.
                    Z[-1]+=np.interp(a,[0,.32,.84,1.4,1.96,2.7,3,3.5,4.1,4.8,5.2,5.7,6.28],
                                     [0,35,-3,18,0,49,-4,1,28,-3,40,3,0])
                    X[-1]*=1.09
                    Y[-1]*=1.09
            else:
                gain=np.where(r>1.1*b,np.clip((g/.465)**1.25,.58,1.21),.86)
                gain=.63+.38*gain+.038*np.sin(.19*Z+4*a)*np.cos(7*a-.07*Z)
                if color==skin:
                    gain*=1-.055*t
            rgb*=gain[...,None]
            if torn:
                rgb[-1]=(.246,.19,.148)
        else:
            rgb*=(1+.105*np.cos(a*3+Z*.14))[...,None]
        xyz=np.stack((X,Y,p[0,0]-Z),-1).reshape(-1,3)
        k=len(vertices)
        vertices.extend(xyz/ppm @ np.array(R).T+np.array(at))
        colors.extend(rgb.reshape(-1,3))
        faces.extend(tuple(k+i for i in reversed(q)) for q in grid_faces(len(rows),n))

    def limb(A,B,profile,color,projection=None,torn=False):
        z=(A-B).normalized()
        y=z.cross(V((1,0,0)) if abs(z.x)<.96 else V((0,1,0))).normalized()
        R=Matrix((y.cross(z),y,z)).transposed()
        scale=(B-A).length*ppm/(profile[-1][0]-profile[0][0])
        tube(profile,A,R@Matrix.Diagonal((1,1,scale)),color,projection,torn=torn)

    def bar(A,B,r,color,t=None):
        L=(A-B).length*ppm
        t=r if t is None else t
        tube([(0,r,r,0),(L,t,t,0)],A,(A-B).to_track_quat('Z','Y').to_matrix(),color,None,2)
    def shape(method,Q,size,color,R=I):
        q=Part()
        getattr(q,method)(Q,V(size)/ppm,R)
        k=len(vertices)
        vertices.extend(q.v)
        faces.extend(tuple(k+i for i in face) for face in q.f)
        colors.extend([color]*len(q.v))
    def ball(*args): shape('ball',*args)
    def box(*args): shape('box',*args)

    run,aim=kind=='run',kind=='aim'
    P=pose(kind,f/6)
    swing=math.cos(f*math.pi/3) if run else 0
    kick=[0,.105,.063,.024][f] if aim else 0
    pel=P['pel']-V((0,0,.04))
    C=rot(P['yaw'])@rot(.2 if run else P['lean'],'X')
    def body(x,row,y=0):
        return pel+C@V((x,y,363-row))/ppm
    tube([(102,63,54,0),(138,119,83,0),(184,132,90,-4),(238,144,104,-9),
          (279,152,119,-11),(313,142,111,-8),(342,114,86,-3),(361,94,74,0)],
         body(0,102),C,blue,(464,1721,102,361))
    ball(pel,(111,82,59),pants,C)
    tube([(337,111,90,-3),(343,115,94,-4),(368,113,91,-3),(373,105,81,0)],body(0,337),C,hide)
    box(body(9,356,-99),(23,6,15),rust,C)
    box(body(9,356,-105),(17,3,10),hide,C)
    ball(body(106,337,-36),(24,25,20),scarf,C)
    for j in range(2):
        bar(body(108,340,-37),body(137-19*j,391+30*j,-43-18*j),13,scarf,7)
    # Belt conforms to both faces of the tunic, low across the back.
    for side in (-1,1):
        for j in range(19):
            t=j/18
            x=181*t-94
            row=299-163*t if side<0 else 326-103*t**3
            depth=np.interp(row,[136,184,238,279,313,342],[88,96,106,120,114,90])
            y=side*(depth*math.sqrt(1-(x/147)**2)+11)-7
            q=body(x,row,y)
            u=C@V((.034 if side<0 else .04*t,0,-.041))
            bar(q-u,q+u,6,brass,4)
            bar(q-u*.34,q+u*.45,7,hide)
    # Draped collar, asymmetric brows, sagging right cheek and grey jaw.
    for j in range(3):
        ball(body(0,149-j*11,-14),(74-j*4,79-j*3,19),scarf if j!=1 else (.43,.462,.491),C@rot(.15*(-1)**j,'Y'))
    bar(body(-42,123,-73),body(-14,210,-105),13,scarf,5)
    H=rot(-.13,'Y')@rot(-.23,'X')
    def head(x,row,y=0):
        return body(0,128,-57)+H@V((x,y,114-row))/ppm
    tube([(10,12,14,0),(17,26,32,0),(34,37,42,0),(58,40,46,0),(85,35,41,-4),
          (108,28,32,-7),(128,28,32,0)],head(0,10),H,skin,(461,1721,13,123))
    ball(head(0,104,-37),(35,35,25),beard,H)
    for s in (-1,1):
        ball(head(39*s,65),(8,11,17),skin,H)
        ball(head(17*s,77 if s<0 else 70,-37),(17,12,17),skin,H)
        ball(head(16*s,65 if s<0 else 58,-44),(10,4,2 if s<0 else 5),dark,H)
        ball(head(17*s,58 if s<0 else 49,-44),(17,8,7),hand,H@rot(-.28*s,'Y'))
        bar(head(0,92,-72),head(22*s,86-3*s,-63),4,dark)
    ball(head(0,72,-48),(10,12,11),skin,H)
    bar(head(-12,89,-73),head(14,86,-73),2,rag)

    group('tread')
    # Cut carcasses, measured in turnaround pixels. The long strip crosses
    # the shoulder blades. The left sleeve curls down over the upper arm.
    soot=(.203,.197,.188)
    dust=(.267,.237,.211)
    tread=(.309,.301,.289)
    lip=(.371,.357,.338)
    for j,(x,row,y,w,d,roll,yaw,pitch,bend) in enumerate([
            (0,99,71,49,128,.04,-1.48,-.02,22),
            (-185,128,1,47,70,-.75,-.24,.06,25),
            (185,147,3,57,71,.86,.16,-.19,29),
            (-116,94,13,55,85,-.33,.31,-.12,31),
            (111,97,18,56,82,.37,-.42,.15,26)]):
        R=C@rot(roll,'Y')@rot(yaw)@rot(pitch,'X')
        def surface(u,v,h):
            return body(x,row,y)+R@V((u,v,h-bend*(v/d)**2-10*(u/w)**2))/ppm

        def strip(mid,half,base,top,paint,chevron=0):
            # Sweep a rounded cross section along the V. Shared ends at
            # the centreline keep the two arms joined even at steep bends.
            start=len(vertices)
            steps=16
            count=12 if not chevron else 3
            for i in range(steps+1):
                t=2*i/steps-1
                u=t*(w-(5 if chevron else 0))
                bevel=max(0,abs(t)*8-7)
                centre=mid+chevron*(.5-abs(t))
                radius=half*(1-.26*bevel)+1.7*math.sin(6*t+j)
                for side in range(2):
                    for k in range(count+1):
                        q=2*k/count-1
                        v=centre+radius*q
                        v*=1-.12*bevel**2
                        u1=u*(1-.17*(v/d)**4)
                        rim=max(bevel,float(k in (0,count)))
                        h=top-5*rim if side else base+3*rim
                        vertices.append(surface(u1,v,h))
                        colors.append((lip if chevron else dust) if side and rim else
                                      paint if side else soot)
            stride=2*(count+1)
            for i in range(steps):
                lo=start+i*stride
                for k in range(count):
                    l=lo+k
                    r=l+count+1
                    faces.extend([(l,l+1,l+stride+1,l+stride),
                                  (r,r+stride,r+stride+1,r+1)])
                    if not i:
                        faces.append((l,r,r+1,l+1))
                    if i==steps-1:
                        faces.append((l+stride,l+stride+1,r+stride+1,r+stride))
                for k in (0,count):
                    l=lo+k
                    r=l+count+1
                    face=(l,l+stride,r+stride,r)
                    faces.append(face if not k else face[::-1])
        strip(0,d,-24,5,(.233,.217,.201))
        n=5 if not j else 3
        for m in range(n):
            strip((m-(n-1)/2)*(2*d-56)/(n-1),12,-3,19,tread,32 if j%2==0 else -32)
        if j in (1,4):
            box(surface(1,-17,20),(w*.66,29,6),(.425,.333,.276),R@rot(.23))
            for k in (-1,1):
                ball(surface(k*17,-30,29),(6,6,5),edge,R)
        if j==3:
            # Alternating flat and upright oval links follow the crown.
            for k in range(9):
                v=-72+18*k
                u=6+.003*v*v
                Q=R@rot(.49*math.pi*(k%2),'Y')
                def link(a):
                    return surface(u,v,24)+Q@V((10*math.cos(a),14*math.sin(a),0))/ppm
                for i in range(10):
                    bar(link(i*math.tau/10),link((i+1)*math.tau/10),4.8,
                        (.493,.437,.365) if k%2==0 else (.378,.327,.277))

    group('machine gun')
    if aim:
        base=pel+V((-.261,.19+kick,.59))
        G=rot(math.pi/2-.38*kick,'X')
    else:
        base=pel+V((-.326,-.566+.022*swing,.61))
        G=rot(-.18 if not run else -.21+.024*swing,'X')
    def gun(z,x=0,y=0):
        return base+G@V((x,y,z))
    # The stock telescopes against the receiver when shouldered.
    if aim:
        box(gun(.095),(19,32,59),hide,G)
    else:
        box(gun(-.47),(20,34,57),hide,G)
        bar(gun(-.36),gun(-.12),18,steel)
        bar(gun(-.39),gun(-.36),23,edge)
    receiver=.32 if aim else .016
    box(gun(receiver),(21,32,74),rubber,G)
    box(gun(receiver+.147),(26,33,53),steel,G)
    box(gun(receiver+.06,-.073),(15,33,42),hide,G)
    bar(gun(receiver+.2),gun(1.19),16,steel)
    for z in (.21,.56,.84,1.06,1.11):
        bar(gun(z),gun(z+.024),20,edge)
    for j in range(5):
        z=receiver+.018+.044*j
        bar(gun(z,.069,-.06),gun(z,.069,.06),7,brass)
    # Recessed bore, with a dark interior and a narrow worn lip.
    for j in range(16):
        a=j*math.tau/16
        box(gun(1.222,.049*math.cos(a),.049*math.sin(a)),(4,4,22),steel,G@rot(a))
    bar(gun(1.16),gun(1.217),16,dark)
    for j in range(3):
        for s in (-1,1):
            ball(gun(1.185+j*.034,.057*s),(2,9,5),dark,G)
    for z in ((.52 if aim else -.139),1.03):
        bar(gun(z),gun(z+.037),22,rag)
        q=gun(z,-.046)
        for j in range(2):
            bar(q,q+V((-.117-.053*j,.045*j,-.306+.093*j)),16,rag,7)
    hands=[gun(.48,0,-.078),gun(.86,0,-.052)] if aim else [
        gun(.06,-.068,.061),body(201,436-85*abs(swing),-46-145*swing)]
    group('body')
    for i,s in enumerate((-1,1)):
        shoulder=body(143*s,172+s*8)
        palm=hands[i]
        elbow,_=ik(shoulder,palm,.368,.366,C@V((s*.46,.28,-1)))
        upper=(elbow-shoulder).normalized()
        fore=(palm-elbow).normalized()
        radius=51 if s<0 else 45
        limb(shoulder-upper*.052,elbow+upper*.054,
             [(0,27,28,0),(26,radius,radius,0),(64,radius-2,radius+2,-4),
              (103,37,39,0),(136,30,29,0)],skin,(308,1880,204,287))
        limb(elbow-fore*.056,palm,[(0,21,22,0),(29,41,43,0),(57,39,38,1),
             (107,26,25,0),(130,24,24,0)],hand,(256,1930,277,367))
        outer=V((s,0,0))
        outer=(outer-fore*outer.dot(fore)).normalized()
        q=elbow.lerp(palm,.32)+outer*.077
        bar(q-fore*.041,q+fore*.037,4,scar,1)
        grasp=aim or s<0
        ball(palm,(32,35,36) if grasp else (22,26,34),hand,G if grasp else I)
        if not aim and s<0:
            ball(gun(.075,-.018,.117),(39,26,37),skin,G)
            ball(gun(.121,-.077,-.041),(16,23,12),skin,G)
            ball(gun(.06,-.096,-.046),(20,28,34),hand,G)
        for j in range(4):
            if not aim and s<0:
                ball(gun(.005+j*.038,-.024,-.097),(34,15,8),skin,G@rot(-.14))
                ball(gun(.012+j*.037,.057,.081),(21,19,8),skin,G)
            elif grasp:
                ball(palm+G@V((-.028*s,-.068,.036*(j-1.5))),(22,14,8),skin,G)
            else:
                ball(palm+V((-.009,.026*(j-1.5),-.071)),(10,6,21-j),hand)
        hip=pel+V((s*.152,0,0))
        ankle=P['feet'][i].copy()
        if aim: ankle.y*=.62
        if run: ankle.y*=1.17
        knee,_=ik(hip,ankle,.437,.425,V((s*.19,-1,.06)))
        thigh=(knee-hip).normalized()
        calf=(ankle-knee).normalized()
        limb(hip-thigh*.043,knee+thigh*.044,
             [(0,57,61,0),(36,67,70,0),(89,64,66,0),(140,57,60,0),
              (173,53,53,0),(188,50,50,0)],pants,(465+s*67,1720-s*68,364,547))
        z=-thigh
        y=z.cross(V((1,0,0))).normalized()
        T=Matrix((y.cross(z),y,z)).transposed()
        def leg(x,y,t):
            return hip.lerp(knee,t)+T@V((x,y,0))/ppm
        if s<0:
            box(leg(-19,-74,.57),(26,11,31),(.311,.276,.259),T@rot(.27,'Y'))
            for j in range(4):
                bar(leg(-39,-84,.45+.067*j),leg(-29,-84,.46+.067*j),2,rag)
        else:
            for t in (.39,.78):
                ball(leg(3,-71 if t<.5 else -63,t),(29,10,11),hand,T@rot(-.35,'Y'))
        limb(knee-calf*.078,ankle,[(0,40,40,0),(39,46,45,0),(72,41,42,4),
             (137,23,22,0),(165,23,23,0)],hand,(465+s*105,1720-s*101,543,659))
        limb(knee-calf*.082,knee+calf*.147,
             [(0,52,53,0),(29,56,55,0),(61,54,52,0),(89,56,55,0)],
             pants,(465+s*67,1720-s*68,518,569),True)
        F=rot(.17*s)@rot(-P['pitch'][i],'X')
        tube([(0,18,19,0),(18,23,28,-4),(36,28,52,-22),(49,30,53,-24),(53,26,49,-24)],
             ankle+F@V((0,0,.046)),F,hand,None,2.6)
        for j in range(5):
            ball(ankle+F@V((s*(.03*j-.06),-.192+.009*j,-.06)),(8-j*.6,15-j,10),hand,F)
    return {k:(np.array(v),fa,linear(np.clip(co,0,1))) for k,(v,fa,co) in groups.items()}


def draw(step):
    if step=='final':
        # Keep the individual sheets small even on busy render hosts.
        for action in ANIM:
            draw(action)
        pack_sheets()
        return
    from common import reset,short_shadows,bpy,math,ground,Matrix,METER,mesh_object,camera,render,PX,SE
    from rifleman import cloth_material,coloured_mesh
    from hdpack import load
    sc=reset()
    short_shadows()
    im=bpy.data.images.load(DES+'turnaround.png')
    tex=np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    tex=tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    mat=cloth_material('salvage',.98)
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.012
    preview=step.startswith('preview')
    rows=[('idle',0),('aim',1),('run',0)] if preview else [
        (a,f) for a,(_,n) in ANIM.items() if step==a for f in range(n)]
    dirs=[0,2,4,7] if preview else range(8)
    for j,(a,f) in enumerate(rows):
        for key,(v,fa,rgb) in model(a,f,tex).items():
            for i,d in enumerate(dirs):
                W=Matrix.Translation(ground(i*CW+AX,j*CH+AY))@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(METER,4)
                if not i:
                    obj=coloured_mesh(key,v,fa,rgb,mat,W,key=='body')
                else:
                    ob=obj.copy()
                    ob.matrix_world=W
                    sc.collection.objects.link(ob)
    w,h=len(dirs)*CW,len(rows)*CH
    W,H=w*PX,h*PX/SE
    mesh_object('sand',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(sheet(step)),6 if preview else 13,transparent=True)
    if preview:
        p=load(sheet(step))
        q=p[p[:,:,3]>242,:3][:,::-1].astype(float)
        print('preview brightness',q[q.max(-1)>25].mean(0)@[.299,.587,.114]/255)
        print('preview blue',p[(p[:,:,3]>242)&(p[:,:,4]>128),:3].mean(0)[::-1])
        a=np.minimum(255,p[:,:,2::-1]+[202,171,125]*(1-p[:,:,3:4]/255)).astype(np.uint8)
        tiles=np.vstack([np.hstack([a[j*CH*4+16:j*CH*4+214,i*224+18:i*224+198] for i in range(4)]) for j in range(3)])
        samples=np.hstack([tiles[26:196,i*180+26:i*180+150] for i in range(4)])
        zoom=samples.repeat(4,0).repeat(4,1)
        small=tiles.reshape(297,2,360,2,3).mean((1,3)).astype(np.uint8)
        K.png(sheet(step+'_zoom'),1984,680,zoom.tobytes())
        K.png(sheet(step+'_small'),360,297,small.tobytes())
        K.png(sheet(step+'_sand'),720,594,tiles.tobytes())


if __name__=='__main__':
    step=sys.argv[-1]
    if step=='check':
        check()
    elif step=='reference':
        reference()
    elif step=='pack':
        pack_sheets()
    else:
        draw(step)
