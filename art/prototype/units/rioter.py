"""Rioter: reference, articulated model, KHDS export and readback."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

D = K.R + 'art/design/rioter/'
MOBD = 0x3a
TABLES = dict(idle=(1472,1), throw=(1536,6), run=(1600,6))
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
M = L.tab('MOBD')[MOBD]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
step = sys.argv[-1] if __name__ == '__main__' else None

def original(kind,d,f):
    p = L.u(M + TABLES[kind][0] + 4*d)
    a = L.u(p+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,a)
    i = L.u(a+12)
    w,h,b,flags,_ = L.sprite(i)
    return x,y,np.frombuffer(b,np.uint8).reshape(h,w), (K.raw_hash(L,i)[2],w,h,flags&1)

if step == 'reference':
    canvas = np.full((5*40,8*36,3),[184,155,111],np.uint8)
    for k,(t,n) in TABLES.items():
        print(k,[L.u(M+t+4*d)-M for d in range(16)])
        for d in range(16):
            p=L.u(M+t+4*d)
            assert all(p+4+4*f in L.ptr for f in range(n)) and p+4+4*n not in L.ptr
    for j,(k,f) in enumerate([('idle',0),('throw',0),('throw',2),('throw',3),('run',0)]):
        for d in range(8):
            x,y,b,_=original(k,d*2,f)
            yy,xx=np.nonzero(b)
            canvas[j*40+31-y+yy,d*36+18-x+xx]=PAL[b[yy,xx]]
    K.png(D+'original.png',1152,800,canvas.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

CW,CH,AX,AY=48,56,20,36
directions = range(0,16,2)

def paste(dst, x, y, pixels):
    h,w = pixels.shape[:2]
    area = dst[y:y+h,x:x+w]
    area[:] = pixels[...,2::-1] + area.astype(float)*(1-pixels[...,3:4]/255)

def review(data,keys,origins):
    import subprocess
    out = K.R+"art/prototype/out/rioter_"
    base = K.R+"art/design/rioter/"
    sand = [195,160,112]

    def tile(blob,j,detail=False):
        key = keys[j]
        ox,oy = origins[key]
        record = struct.unpack_from("<4I4iI",blob,20+j*36)
        assert key==record[:4]
        x,y,w,h,pos = record[4:]
        pixels = np.frombuffer(blob,np.uint8,4*w*h,pos).reshape(h,w,4)
        buf = np.full((260,280,3),sand,np.uint8)
        x,y = 136+x-4*ox,152+y-4*oy
        dst = buf[y:y+h,x:x+w]
        dst[:] = np.minimum(255,pixels[...,2::-1]+dst*(1-pixels[...,3:]/255))
        if detail:
            # Keep the throw above the head and the longest stride in the detail sheet.
            return buf[16:192,56:216]
        left = 72
        top = 44
        return buf[top:top+128,left:left+128]

    tiles = [tile(data,i) for i in range(len(keys))]
    enlarged = [tile(data,i,True) for i in range(len(keys))]
    enlarged.extend([np.full_like(enlarged[0],sand)]*(-len(keys)%12))
    for i in range(0,len(keys),12):
        strip = np.vstack([np.hstack(enlarged[j:j+4]) for j in range(i,i+12,4)])
        K.png(out+"detail%d.png"%(i//12),2560,2112,strip.repeat(4,0).repeat(4,1).tobytes())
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
    for k,j in enumerate((4,0,3,5)):
        x,y = 1008+k%2*512,k//2*512
        board[y:y+512,x:x+512] = tiles[j].repeat(4,0).repeat(4,1)
        x = k*508+126
        board[1024:,x:x+128] = tile(previous,j)
        board[1024:,x+128:x+256] = tiles[j]
    K.png(out+"board.png",2032,1152,board.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",
                    out+"board.png","--out",base+"wasteland.jpg"],check=True)


if step=='check':
    data=open(K.R+'bin/HD/rioter.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    entries={}
    for i in range(count):
        record=struct.unpack_from('<4I4iI',data,20+36*i)
        entries[record[:4]]=record[4:]
    origins={}
    keys=set()
    for k,(_,n) in TABLES.items():
        for d in range(16):
            for f in range(n):
                key=original(k,d,f)[3]
                keys.add(key)
                origins[key]=original(k,d,f)[:2]
                dx,dy,w,h,o=entries[key]
                mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4)
                assert (mask>127).sum()>80
    assert keys==set(entries)
    print(count,'unique images verified')
    review(data,list(entries),origins)
    # Eight headings per action followed by full cycles.
    canvas=np.full((8*186,6*264,3),[199,166,115],np.uint8)
    def pair(row,col,k,d,f):
        x,y,b,key=original(k,d,f)
        u,v=col*264+52-x*4,row*186+124-y*4
        bb=b.repeat(4,0).repeat(4,1)
        yy,xx=np.nonzero(bb)
        canvas[v+yy,u+xx]=PAL[bb[yy,xx]]
        dx,dy,w,h,o=entries[key]
        paste(canvas,u+116+dx,v+dy,np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4))
    for i,(k,f) in enumerate([("idle",0),("run",0),("throw",0)]):
        for j,d in enumerate(directions):
            row,col=divmod(i*8+j,6)
            pair(row,col,k,d,f)
    for j,d in enumerate([4,10]):
        for f in range(6):
            pair(4+2*j,f,'throw',d,f)
            pair(5+2*j,f,'run',d,f)
    tmp=K.R+'art/prototype/out/rioter_check.png'
    K.png(tmp,1584,1488,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',tmp,'--out',D+'check.jpg'],check=True)
    sys.exit()

from common import *
from hdpack import Pack,load
from soldier import ik, Part
from rifleman import grid_faces, coloured_mesh, cloth_material, linear
V=Vector
I=Matrix.Identity(3)
def rot(a,axis='X'):
    return Matrix.Rotation(a,3,axis)

def palette():
    colors=dict(fire=(.79,.067,.006),core=(1,.43,.025))
    result={k:material('riot_'+k,c,.77,var=.46,scale=4,bump=.19)
            for k,c in colors.items()}
    for k in ('fire','core'):
        shader=result[k].node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value=(*colors[k],1)
        shader.inputs["Emission Strength"].default_value=.82 if k=="core" else .55
    return result

# Sections in metres, local +Y towards the back.
def loft(c,R,rows,mat):
    N=20
    verts=[]
    faces=[]
    for z,x,y in rows:
        for j in range(N):
            a=2*math.pi*j/N
            verts.append(c+R@V((x*math.cos(a),y*math.sin(a),z)))
    for i in range(len(rows)-1):
        for j in range(N):
            a=i*N+j
            b=i*N+(j+1)%N
            faces.append((a,b,b+N,a+N))
    faces.extend([tuple(reversed(range(N))),tuple(range(len(verts)-N,len(verts)))])
    ob=mesh_object(mat,verts,faces,mats[mat])
    ob.matrix_world=world

def limb(a,b,profile,mat):
    v=b-a
    loft(a,v.to_track_quat('Z','Y').to_matrix(),[(t*v.length,r,r) for t,r in profile],mat)

def texture():
    im = bpy.data.images.load(D + 'turnaround.png')
    w, h = im.size
    data = np.empty(w*h*4, np.float32)
    im.pixels.foreach_get(data)
    return data.reshape(h, w, 4)[::-1, :, :3]


def model(kind,f,d,at):
    global world
    world=Matrix.Translation(at)@rot(math.pi-d*math.pi/8,'Z').to_4x4()@Matrix.Scale(.79*METER,4)
    run=kind=='run'
    throwing=kind=='throw'
    phase=f*math.pi/3
    if run:
        height=(.864,.855,.91)[f%3]
        lean=.32
        twist=-.36*math.cos(phase)
    elif throwing:
        height=.84
        lean=(-.19,-.06,.24,.55)[f]
        twist=(-.74,-.46,.23,.77)[f]
    else:
        height=.953
        lean=.16
        twist=0
    pel=V((0,0,height))
    R=rot(lean)@rot(twist,'Z')
    def body(x,y,z):
        return pel+R@V((x,y,z))
    verts, colors, faces = [], [], []
    def add(v, c, fs):
        k = len(verts)
        verts.extend(v)
        colors.extend(np.broadcast_to(c,(len(v),3)))
        faces.extend(tuple(k+i for i in q) for q in fs)

    def ball(pt,size,color,R=None):
        part=Part()
        part.ball(pt,size,R)
        add(part.v,color,part.f)

    def rod(a,b,r,color,r2=None):
        axis=(b-a).normalized()
        x=axis.orthogonal().normalized()
        y=axis.cross(x)
        ring=[x*math.cos(q)+y*math.sin(q) for q in np.arange(12)*math.pi/6]
        add([p+v*k for p,k in ((a,r),(b,r2 or r)) for v in ring],color,grid_faces(2,12))

    def cord(path,r,color):
        for a,b in zip(path,path[1:]):
            rod(a,b,r,color)
    # Sapper's articulated sections, sampled in a 600 x 400 rest view.
    skin=(.543,.457,.393)
    dark=(.499,.417,.355)
    rope=(.545,.462,.362)
    black=(.17,.141,.126)
    blue=(.202,.271,.415)
    sky=(.393,.521,.667)
    def flush(name):
        mat=cloth_material('Dust',.91)
        mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.12
        shader=mat.node_tree.nodes['Principled BSDF']
        if not shader.inputs['Emission Color'].is_linked:
            mat.node_tree.links.new(mat.node_tree.nodes.get('Attribute').outputs['Color'],shader.inputs['Emission Color'])
            shader.inputs['Emission Strength'].default_value=.245
        pigments=np.array(colors)
        warm=pigments[:,0]>pigments[:,2]
        # Lift weathered hide in shade without washing out the sunlit side.
        pigments[warm]=pigments[warm]*.88+(.082,.075,.066)
        coloured_mesh(name,np.array(verts),faces,linear(np.clip(pigments,0,1)),mat,world)
        verts.clear()
        colors.clear()
        faces.clear()

    def section(a,b,profile,color,uv=None,frame=None,rag=False):
        axis=(b-a).normalized()
        X=axis.cross(V((0,1,0))).normalized()
        Y=X.cross(axis)
        if frame is not None:
            X,Y=frame@V((1,0,0)),frame@V((0,1,0))
        t=np.linspace(0,1,33)[:,None]
        theta=np.arange(40)*math.pi/20
        u,v=np.cos(theta),np.sin(theta)
        r=np.interp(t,*zip(*profile))
        gain=1+.09*np.sin(t*15+v*4+u*3)
        if uv:
            x,y=uv(t,u,v)
            ink=tex[(y*len(tex)/400).astype(int),(x*tex.shape[1]/600).astype(int)].mean(-1)
            gain*=np.clip(1+(ink-np.median(ink))*2,.57,1.44)
        z=t*np.ones_like(u)
        if rag:
            fold=np.sin(10*theta+4*t)*.56+np.sin(t*27+v*5-u*3)*.44
            gain*=1+.26*fold
            r=r*(1+.105*fold)
            z+=t**7*(.035*np.sin(theta*7)+.024*np.cos(theta*11))
        x=u*r
        y=v*r*(.68 if frame is R else 1.16 if frame is H else 1)
        points=np.array(a)+z[...,None]*np.array(b-a)+x[...,None]*np.array(X)+y[...,None]*np.array(Y)
        if not rag and color[0]>.45:
            gain=np.clip(gain,.85,1.10)
        paint=gain[...,None]*color
        if frame is R:
            spine=np.exp(-((u/.22)**2))*np.maximum(v,0)
            ribs=np.maximum(0,np.sin(89*t+3*abs(u)))*np.exp(-((t-.54)/.16)**2)
            paint*=1-(.4*spine+.31*ribs)[...,None]
        if rag:
            # Frayed raised seam on the outside of each trouser leg.
            paint*=1+.22*np.exp(-((v+.19)/.12)**2)[None,:,None]
            paint[-2:]*=(1,.76,.52)
        add(points.reshape(-1,3),paint.reshape(-1,3),[q[::-1] for q in grid_faces(len(t),40)])

    H=rot(-.32)@rot(twist*.16,'Z')
    neck=body(0,-.037,.55)
    section(body(0,0,.555),body(0,0,.034),
            [(0,.073),(.1,.165),(.26,.181),(.48,.158),(.72,.125),(1,.147)],skin,
            lambda t,u,v:(np.where(v>0,472-u*22,126+u*23),67+t*84),R)
    ball(neck,(.068,.073,.105),skin,R)
    for s in (-1,1):
        ball(body(.077*s,-.081,.386),(.092,.048,.071),skin,R)
        for j in range(3):
            ball(body(.082*s,-.061,.246+.032*j),(.058,.029,.015),(.451,.368,.305),R@rot(s*.34,'Y'))
    flush('Chest')
    face=lambda x,y,z:neck+H@V((x,y-.041,z))
    section(face(0,0,.245),face(0,-.019,.005),
            [(0,.035),(.13,.08),(.37,.09),(.68,.081),(.91,.064),(1,.04)],skin,
            lambda t,u,v:(np.where(v>0,472-u*14,127+u*15),10+t*47),H)
    for s in (-1,1):
        ball(face(s*.082,0,.113),(.016,.024,.031),dark,H)
        ball(face(s*.033,-.098,.117+.009*s),(.027,.012,.009),black,H)
    ball(face(-.04,-.091,.122),(.043,.026,.03),skin,H@rot(.27,'Y'))
    ball(face(0,-.106,.087),(.017,.025,.029),skin,H)
    ball(face(-.005,-.088,.046),(.034,.011,.006),dark,H@rot(-.2,'Y'))
    ball(face(0,-.061,.026),(.043,.04,.027),skin,H)
    flush('Head')
    ball(face(0,.006,.191),(.093,.114,.073),black,H)
    for j in range(13):
        a=j*2.4
        ball(face(.059*math.cos(a),.076*math.sin(a),.224+.009*math.sin(3*a)),
             (.023,.046,.029),(.21,.162,.128),H@rot(a,'Z'))
    section(face(0,0,.199),face(0,0,.15),[(0,.097),(.6,.101),(1,.098)],(.125,.111,.116),frame=H)
    rod(face(.032,.093,.167),face(.061,.122,.065),.021,black,.012)
    flush('Headband and hair')

    # Flat fabric bands wrap over both shoulders and cross at the spine.
    for s in (-1,1):
        path=[(.023,-.104,.064),(.067,-.09,.236),(.101,-.134,.39),
              (.128,-.102,.485),(.143,-.05,.538),(.145,.018,.549),
              (.127,.089,.49),(.087,.124,.416),(0,.114,.302),
              (-.06,.086,.196),(-.113,.077,.066)]
        strip=[]
        for j,(x,y,z) in enumerate(path):
            pt=body(s*x,y,z-s*.017*(j in range(3,8)))
            n=R@V((0,math.sin((j-4)*.62),math.cos((j-4)*.62))) if 2<=j<=6 else R@V((0,-1 if j<3 else 1,0))
            for w,h in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                strip.append(pt+R@V((w*.04,0,0))+n*h*.013)
        add(strip,sky,grid_faces(len(path),4))
        cord(strip[2::4],.006,(.26,.42,.66))
    flush('Braces')
    ball(pel,(.194,.139,.139),blue)
    for j in range(2):
        cord([pel+V((.178*math.sin(a),.134*math.cos(a),.064+j*.031+.008*math.sin(3*a)))
              for a in np.linspace(0,math.tau,27)],.018,rope)
        rod(pel+V((0,-.14,.08)),pel+V((.043-j*.066,-.16,-.055-.089*j)),.014,rope,.009)
    flush('Rope belt')

    def flask(base,B,glass,lit=False):
        def pt(z,x=0,y=0):
            return base+B@V((x,y,z))
        rod(pt(0),pt(.146),.056,glass,.059)
        rod(pt(.146),pt(.182),.059,glass,.024)
        rod(pt(.18),pt(.246),.024,glass)
        rod(pt(.224),pt(.242),.031,glass)
        rod(pt(.244),pt(.268),.019,rope)
        if not lit:
            for j in range(5):
                for sense in (-1,1):
                    path=[]
                    for h in range(7):
                        a=math.tau*j/5+sense*.316*h
                        path.append(pt(h*.025,.06*math.sin(a),.06*math.cos(a)))
                    cord(path,.007,rope)
            cord([pt(.21),pt(.26),pt(.29,-base.x*.34,-base.y*.3)],.012,rope)
        flush('Held bottle' if lit else 'Netted flask')
        if lit:
            wick=pt(.267)
            limb(wick,wick+V((-.046,.012,.172)),[(0,.019),(.26,.048),(.57,.026),(1,.002)],'fire')
            limb(wick,wick+V((.024,-.012,.111)),[(0,.016),(.34,.033),(1,.003)],'core')

    amber=(.415,.301,.204)
    for s,y in [(-1,-.087),(-1,.08),(1,-.043)]:
        flask(pel+V((s*.26,y,-.184)),rot(-s*.20,'Y'),amber if y<-.05 else (.435,.424,.228))
    for s in (-1,1):
        sh=body(s*.185,0,.456-.023*s)
        thick=1.26 if s<0 else .91
        ball(sh,(.073*thick,.078*thick,.086*thick),(.526,.398,.336),R)
        if throwing:
            # Upper arm and forearm angles from the side silhouettes.
            angles=((-110,-51),(-117,-159),(151,118),(102,76)) if s<0 else (
                (58,104),(24,69),(-18,-34),(-72,-46))
            def arm(angle,length):
                a=math.radians(angle)
                return V((s*.094,-length*math.sin(a),-length*math.cos(a)))
            a,b=angles[f]
            reach=.369 if s<0 else .337
            el=sh+arm(a,reach)
            hand=el+arm(b,reach)
        else:
            reach=.386 if s<0 else .351
            if run:
                swing=s*math.cos(phase)
                hand=sh+V((s*.151,-.168-.49*swing,-.54+.141*swing))
            else:
                hand=sh+V((s*.248,-.124,-2*reach+.067))
            el,hand=ik(sh,hand,reach,reach,V((s*.8,1,-.45)))
        section(sh,el,[(0,.062*thick),(.32,.068*thick),(.64,.053*thick),(.91,.041*thick),(1,.043)],
                skin,lambda t,u,v:(86-23*t+u*7,86+43*t))
        ball(el,.044,dark)
        section(el,hand,[(0,.042*thick),(.23,.054*thick),(.68,.036*thick),(1,.03*thick)],
                (.507,.429,.368),lambda t,u,v:(63-27*t+u*6,129+52*t))
        ball(el.lerp(hand,.28)+V((s*.043,0,0)),(.012,.019,.031),dark)
        hold=s<0 and (not throwing or f<2)
        ball(hand,(.048,.046,.064),dark)
        if hold:
            B=rot(-.42,'Y')@rot(.35 if not throwing else -.66)
            base=hand+V((-.015,-.055,0))-B@V((0,0,.074))
            for j in range(4):
                ball(base+B@V((-.042,-.037,.036+j*.022)),(.04,.022,.015),skin,B)
            ball(base+B@V((.043,-.024,.098)),(.022,.029,.044),skin,B)
            flush('Grip')
            flask(base,B,amber,True)
        else:
            for j in range(4):
                tip=hand+V(((j-1.5)*.019,-.017,-.104+.011*abs(j-1.5)))
                rod(hand+V(((j-1.5)*.018,0,-.026)),tip,.014,dark,.011)
            ball(hand+V((-s*.037,-.024,-.026)),(.018,.022,.04),skin)
            flush('Arm and hand')
        hip=pel+V((s*.101,0,0))
        if run:
            j=(f+(3 if s>0 else 0))%6
            y,z,pitch=[(-.38,.111,0),(.019,.1,0),(.349,.158,.28),
                       (.588,.389,.99),(.493,.41,1.16),(.027,.277,.53)][j]
        elif throwing:
            y,z,pitch=(-.396,.1,0) if s>0 else (.46,.186,.39)
        else:
            y,z,pitch=s*.028,.1,0
        foot=V((s*(.124 if run else .194),y,z))
        knee,_=ik(hip,foot,.443,.443,V((s*.17,-1,0)))
        section(hip+V((0,0,.054)),knee,
                [(0,.091),(.2,.124),(.56,.121),(.9,.109),(1,.119)],blue,
                lambda t,u,v:(126+s*(22+11*t)+17*u,166+94*t),rag=True)
        axis=(knee-hip).normalized()
        X=axis.cross(V((0,1,0))).normalized()
        Y=X.cross(axis)
        def thigh(x,z):
            return hip.lerp(knee,.61)+X*x+axis*z-Y*math.sqrt(max(.002,.133**2-x*x))
        if s<0:
            rod(thigh(-.064,.035),thigh(.05,.071),.016,black)
            for x in (-.041,0,.035):
                rod(thigh(x,.032+x*.31),thigh(x,.074+x*.31),.008,rope)
        else:
            # Sew the patch to the outer thigh in its moving local frame.
            patch=Matrix((X,Y,-axis)).transposed()@rot(-.58,'Z')
            ball(hip.lerp(knee,.62)+X*.095-Y*.066,(.046,.083,.095),(.467,.426,.384),patch)
        section(knee,foot,[(0,.068),(.28,.073),(.72,.041),(1,.039)],
                (.498,.42,.36),lambda t,u,v:(90+u*6,296+59*t))
        # The torn panels follow the calf, including when the knee folds.
        axis=(foot-knee).normalized()
        X=axis.cross(V((0,1,0))).normalized()
        Y=X.cross(axis)
        ball(knee,(.114,.117,.105),blue)
        for j,length in enumerate((.155,.052,.234,.083,.178)):
            panel=[]
            dye=[]
            for l in range(5):
                for angle in np.linspace(-.75,.75,9):
                    a=math.tau*j/5+angle+.26*s
                    r=.105+.014*math.cos(5*a)+.031*l/4
                    z=-.065+(length+.065)*l/4-.113*angle**2*(l/4)**3+.021*math.sin(9*a)
                    panel.append(knee+axis*z+(X*math.cos(a)+Y*math.sin(a))*r)
                    dye.append((.31,.223,.163) if l==4 else np.array(blue)*(.92+.17*math.sin(8*a+l)))
            add(panel,dye,[(i,i+9,i+10,i+1) for i in range(36) if i%9!=8])
        F=rot(pitch)@rot(s*.11,'Z')
        shoe=lambda x,y,z:foot+F@V((x,y,z))
        ball(shoe(0,-.055,-.056),(.058,.117,.041),dark,F)
        ball(shoe(0,0,-.027),(.048,.063,.066),dark,F)
        for j in range(5):
            ball(shoe((j-2)*.023*s,-.165+.006*j,-.078),(.016,.037,.019),dark,F)
        flush('Leg')

def sheet(k):
    return os.path.join(OUT,'rioter_'+k+'.png')

def pack_sheets():
    pack=Pack()
    for k,(t,n) in TABLES.items():
        px=load(sheet(k))
        for d in directions:
            for f in range(n):
                if original(k,d,f)[3] not in pack.found:
                    pack.add(k,MOBD,t+4*d,d,f,px,d//2,f,(CW,CH),(AX,AY))
    assert set(pack.found)=={original(k,d,f)[3] for k,(_,n) in TABLES.items()
                             for d in range(16) for f in range(n)}
    pack.save('rioter')

def render_sheet(kind):
    global mats,tex
    sc=reset()
    short_shadows()
    mats=palette()
    tex=texture()
    preview=kind=='preview'
    rows=[('idle',0),('throw',1),('throw',3),('run',0)] if preview else [
        (kind,f) for f in range(4 if kind=='throw' else TABLES[kind][1])]
    dirs=[0,4,6,8] if preview else directions
    for j,(k,f) in enumerate(rows):
        for i,d in enumerate(dirs):
            model(k,f,d,ground(i*CW+AX,j*CH+AY))
    mesh_object('sand',[(-20,-90,0),(80,-90,0),(80,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,len(rows)*CH,4)
    render(sc,os.path.basename(sheet(kind)),6 if preview else 24,transparent=True)

    if preview:
        px=load(sheet(kind))
        tiles=[]
        for j in range(4):
            row=[]
            for i in range(4):
                a=np.full((224,192,3),[199,166,115],np.uint8)
                paste(a,0,0,px[j*224:j*224+224,i*192:i*192+192])
                row.append(a[26:186,10:154])
            tiles.append(np.hstack(row))
        a=np.vstack(tiles)
        board=np.vstack([a[:160].repeat(4,0).repeat(4,1),np.hstack(tiles)])
        K.png(sheet('comparison'),2304,800,board.tobytes())
        rgb=px[px[:,:,3]>242][:,2::-1].astype(float)
        print("Preview tone",rgb.mean(0),rgb[rgb.max(1)>25].mean(0)@[.299,.587,.114]/127.5)
        print("Blue",px[(px[:,:,3]>242)&(px[:,:,4]>128)][:,2::-1].mean(0))
        K.png(sheet('zoom'),1152,1280,a.repeat(2,0).repeat(2,1).tobytes())

if __name__ == '__main__':
    if step=='all':
        for kind in TABLES:
            render_sheet(kind)
        pack_sheets()
    elif step=='pack':
        pack_sheets()
    else:
        render_sheet(step)
