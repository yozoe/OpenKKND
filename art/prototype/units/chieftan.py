"""Chieftan / King Zog. Run reference and check with numpy, other steps in Blender."""
import sys, os, math, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DES = K.R+'art/design/chieftan/'
TABLES = {'idle':(1344,1), 'aim':(1408,4), 'run':(1472,6)}
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
M = 0x23
def original(kind,d,f):
    off,n = TABLES[kind]
    p = L.u(L.tab('MOBD')[M]+off+4*d)
    assert all(p+4+i*4 in L.ptr for i in range(n)) and p+4+n*4 not in L.ptr
    fr = L.u(p+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,fr)
    im = L.u(fr+12)
    w,h,b,flag,_ = L.sprite(im)
    return x,y,np.frombuffer(b,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,flag&1)

def reference():
    a = np.full((6*40,8*44,3),(185,155,114),np.uint8)
    for j,(kind,f) in enumerate([('idle',0),('aim',0),('aim',1),('run',0),('run',1),('run',2)]):
        for i in range(8):
            x,y,p,key = original(kind,2*i,f)
            sub=a[j*40+29-y:j*40+29-y+len(p),i*44+22-x:i*44+22-x+p.shape[1]]
            sub[p>0]=PAL[p[p>0]]
    for kind,(_,n) in TABLES.items():
        keys=[]
        for d in range(16):
            x,y,p,k=original(kind,d,0)
            keys.append(k)
        print(kind,[keys.index(k) for k in keys],len({original(kind,d,f)[3] for d in range(16) for f in range(n)}))
    a=a.repeat(4,0).repeat(4,1)
    K.png(DES+'original.png',a.shape[1],len(a),a.tobytes())


def review(data,records):
    keys=list(records)
    origins={}
    for k,(_,n) in TABLES.items():
        for d in range(0,16,2):
            for f in range(n):
                x,y,_,key=original(k,d,f)
                origins.setdefault(key,(x,y))
    import subprocess
    out = K.R+"art/prototype/out/chieftan_"
    base = K.R+"art/design/chieftan/"
    sand = [195,160,112]

    def tile(blob,j,full=False):
        key = keys[j]
        ox,oy = origins[key]
        record = struct.unpack_from("<4I4iI",blob,20+j*36)
        assert key==record[:4]
        x,y,w,h,pos = record[4:]
        pixels = np.frombuffer(blob,np.uint8,4*w*h,pos).reshape(h,w,4)
        buf = np.full((180,200,3),sand,np.uint8)
        x,y = 96+x-4*ox,112+y-4*oy
        dst = buf[y:y+h,x:x+w]
        dst[:] = np.minimum(255,pixels[...,2::-1]+dst*(1-pixels[...,3:]/255))
        if full:
            return buf[0:160,16:176]
        # Keep the entire muzzle in west-facing shots and the boots in
        # long strides. Keep the same crop for neighbouring frames.
        left = 26 if j in range(28,32) or j in range(72,78) else 40
        top = 20 if j>=36 else 8 if j in range(4,12) else 14
        return buf[top:top+128,left:left+128]

    tiles = [tile(data,i,True) for i in range(len(keys))]
    for i in range(0,len(keys),12):
        strip = np.vstack([np.hstack(tiles[j:j+4]) for j in range(i,i+12,4)])
        K.png(out+"detail%d.png"%(i//12),2560,1920,strip.repeat(4,0).repeat(4,1).tobytes())
    old = base+"pass1.hds"
    if not os.path.exists(old) or not os.path.exists(base+"gameview.png"):
        return
    previous = open(old,"rb").read()
    tiles = [tile(data,i) for i in range(len(keys))]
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
    for k,j in enumerate((2,0,1,54)):
        x,y = 1008+k%2*512,k//2*512
        board[y:y+512,x:x+512] = tiles[j].repeat(4,0).repeat(4,1)
        x = k*508+126
        board[1024:,x:x+128] = tile(previous,j)
        board[1024:,x+128:x+256] = tiles[j]
    K.png(out+"board.png",2032,1152,board.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",
                    out+"board.png","--out",base+"wasteland.jpg"],check=True)


def check():
    b=open(K.R+'bin/HD/chieftan.hds','rb').read()
    count=struct.unpack_from('<I',b,12)[0]
    data={}
    for i in range(count):
        v,w,h,m,x,y,c,r,o=struct.unpack_from('<4I4iI',b,20+36*i)
        px=np.frombuffer(b,np.uint8,c*r*4,o).reshape(r,c,4)
        mask=np.frombuffer(b,np.uint8,c*r,o+c*r*4)
        assert (mask>128).sum()>80
        data[v,w,h,m]=x,y,px
    assert set(data)=={original(k,d,f)[3] for k,(_,n) in TABLES.items() for d in range(16) for f in range(n)}
    # One pair per heading, one row per frame, always starting north.
    rows=[[(k,d,f) for d in range(0,16,2)] for k,(_,n) in TABLES.items() for f in range(n)]
    a=np.full((1595,1600,3),(191,157,111),np.uint8)
    for j,row in enumerate(rows):
        for i,(k,d,f) in enumerate(row):
            ox,oy,p,key=original(k,d,f)
            dx,dy,px=data[key]
            stride=1600//len(row)
            x=i*stride+stride//4-5-4*ox
            y=j*145+101-4*oy
            q=p.repeat(4,0).repeat(4,1)
            a[y:y+len(q),x:x+q.shape[1]][q>0]=PAL[q[q>0]]
            x+=stride//2+dx
            y+=dy
            s=a[y:y+len(px),x:x+px.shape[1]]
            assert s.shape[:2]==px.shape[:2]
            s[:]=np.minimum(255,px[...,2::-1]+s*(1-px[...,3:]/255))
    png=K.R+'art/prototype/out/chieftan_check.png'
    K.png(png,a.shape[1],len(a),a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',png,'--out',DES+'check.jpg'],check=True)
    review(b,data)
    print(count,'sprites verified')



if 'bpy' in sys.modules or __name__=='__main__' and sys.argv[-1] not in ('reference','check'):
    from common import *
    from soldier import Part, ik, pose
    from rifleman import grid_faces, coloured_mesh, cloth_material
    from hdpack import Pack, load
    V=Vector

CW,CH,AX,AY=48,46,20,30
BLUE=(.064,.115,.25)
PANTS=(.069,.117,.263)
TRIM=(.132,.232,.411)
SKIN=(.246,.161,.113)
ARM=(.19,.122,.086)
SCAR=(.31,.206,.146)
HIDE=(.095,.064,.047)
TUFT=(.146,.102,.073)
SOLE=(.019,.015,.012)
BELT=(.091,.051,.029)
PATCH=(.216,.164,.12)
BONE=(.566,.48,.364)
STEEL=(.176,.161,.144)
IRON=(.035,.032,.03)
LEATHER=(.041,.074,.162)
GREY=(.306,.283,.249)
art=None
def dye(x,y,col):
    # Project cloth folds in rest coordinates, excluding other equipment.
    global art
    if art is None:
        im = bpy.data.images.load(K.R+"art/design/chieftan/turnaround.png")
        w,h = im.size
        art = np.empty((h,w,4),np.float32)
        im.pixels.foreach_get(art.ravel())
        art = art[::-1]
    r,g,b = art[int(y),int(x),:3]
    gain = max(.21,min(2.45,(float(b)/.325)**3.1)) if b>r*1.12 else .82
    return tuple(k*gain for k in col)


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


def chief(kind, f, d, at):
    p = pose(kind, ((f+3)%6)/6)
    if kind == "aim":
        p["feet"] = [V((-.19,.265,.09)), V((.15,-.265,.09))]
    parts = {}
    def part(color,group="Body"):
        color = (group,color)
        if color not in parts:
            parts[color] = Part()
        return parts[color]

    def segment(color, a, b, rings):
        v = b-a
        profile(part(color), a, v.to_track_quat("Z", "Y").to_matrix(),
                [(t*v.length, r, r) for t, r in rings])

    aim,run=kind=='aim',kind=='run'
    kick=(0,1,.86,.32)[f] if aim else 0
    swing=math.cos(math.tau*f/6) if run else 0
    pel=p['pel']-V((0,0,.038))
    C=rot('Z',.6 if aim else p['yaw']) @ rot('X',p['lean']-.1*kick)
    def chest(x,y,z):
        return pel+C@V((x,y,z))
    def rod(col,a,b,r,group='Body',end=None):
        v=b-a
        profile(part(col,group),a,v.to_track_quat('Z','Y').to_matrix(),
                [(0,r,r),(v.length,end or r,end or r)])
    def line(col,pts,r,group='Body'):
        for a,b in zip(pts,pts[1:]):
            rod(col,a,b,r,group)
        for a in pts[1:-1]:
            part(col,group).ball(a,r)

    # Rest-space projection on the fitted leather and each articulated trouser leg.
    cloth=Part()
    colors=[]
    def textile(a,R,rings,color,uv,rag=False):
        start=len(cloth.v)
        n=40
        for j,(z,w,h) in enumerate(rings):
            for l in range(n):
                t=l*math.tau/n
                fold=.004*math.sin(7*t+z*29)+.003*math.cos(12*t-z*8)
                x,y=(w+fold)*math.cos(t),(h+fold)*math.sin(t)
                hem=rag and j==0
                dz=.048*math.sin(t*5+1)+.022*math.cos(t*9) if hem else 0
                if hem:
                    dz += .052*max(0,-math.sin(t))
                cloth.v.append(a+R@V((x,y,z+dz)))
                c=dye(*uv(x,y,z),color)
                colors.append(BELT if hem else c)
        cloth.f.extend(tuple(start+k for k in face) for face in grid_faces(len(rings),n))
    rings=[(-.073,.237,.181),(-.05,.237,.184),(.024,.216,.166),(.125,.214,.162),
           (.15,.23,.179),(.176,.218,.168),(.21,.222,.166),(.25,.231,.175),
           (.295,.245,.181),(.35,.255,.184),(.39,.263,.175),(.434,.256,.158),
           (.475,.226,.136),(.51,.177,.111),(.528,.10,.093)]
    textile(pel,C,rings,LEATHER,lambda x,y,z:((344 if y<0 else 1446)+x*370,423-z*435))
    # Bound lower edge and raised worn seam across the leather panels.
    profile(part(TRIM),pel,C,[(-.074,.241,.186),(-.054,.242,.19)])
    for side in (-1,1):
        line(TRIM,[chest(side*.024,-h-.007,z) for z,w,h in rings[4:12]],.008)
    part(PANTS).ball(pel,(.19,.143,.117),C)
    profile(part(BELT),pel,C,[(.016,.225,.18),(.027,.23,.186),(.117,.225,.185),(.128,.221,.176)])
    # Recessed wheel hub, pitched up so the rim shows above the belt.
    buckle=chest(0,-.216,.081)
    B=C@rot('X',1.16)
    profile(part(STEEL),buckle,B,[(-.06,.098,.098),(0,.117,.117),(.024,.109,.109),(.018,.086,.086)])
    part(GREY).ball(buckle+B@V((0,0,.024)),(.052,.052,.031),B)
    for j in range(6):
        t=j*math.pi/3
        part(IRON).ball(buckle+B@V((.078*math.cos(t),.078*math.sin(t),.022)),.016)
    line(BELT,[chest(0,-h-.012,z) for z,w,h in rings[4:13]],.015)
    for z in (.201,.256,.31,.409):
        depth=np.interp(z,[r[0] for r in rings],[r[2] for r in rings])
        line(PATCH,[chest(x,-depth-offset,z+x*.14) for x,offset in
                    ((-.032,-.005),(-.023,.023),(.023,.023),(.032,-.005))],.008)
    profile(part(TRIM),pel,C,[(.49,.191,.145),(.52,.16,.13),(.532,.122,.113)])
    part(SKIN).ball(chest(0,0,.545),(.098,.098,.112),C)
    chain=[chest(.145*s,-.205+.1*s*s,.345+.155*abs(s)) for s in np.linspace(-1,1,9)]
    line(BELT,chain,.012)
    for j,a in enumerate(chain[1:-1]):
        rod(BONE,a,a+C@V(((j-3)*.009,-.021,-.089 if j==3 else -.058)),.022,end=.003)

    # The face projects past the helmet rim in the elevated game camera.
    H=rot('X',-.35 if run else -.51)
    head=chest(0,-.046,.66)
    def face(x,y,z):
        return head+H@V((x,y,z))
    def jaw(x,y,z):
        return face(x,y-.049,z-.018)
    profile(part(SKIN,'Head'),jaw(0,0,0),H,[(-.128,.067,.089),(-.09,.098,.118),
            (-.038,.111,.13),(.019,.103,.098),(.069,.083,.064)])
    part(SCAR,'Head').ball(jaw(0,-.137,-.032),(.026,.038,.043),H)
    part(ARM,'Head').ball(jaw(-.057,-.096,-.058),(.055,.041,.068),H)
    for s in (-1,1):
        z=.004 if s>0 else -.014
        part(SOLE,'Head').ball(jaw(s*.044,-.131,z),(.034,.012,.008 if s<0 else .014),H)
        rod(ARM,jaw(s*.009,-.135,.024),jaw(s*.083,-.115,z+.021),.016,'Head')
    for j in range(6):
        a=jaw(j*.016,-.133+j*.006,-.077+j*.006)
        rod(GREY,a,a+H@V((.009,-.009,-.078+.005*j)),.022,'Head',.005)
    profile(part(BLUE,'Helm'),head,H,[(.016,.142,.158),(.055,.142,.154),(.116,.126,.135),
                                      (.159,.06,.064),(.171,.019,.024)])
    profile(part(TRIM,'Helm'),head,H,[(.019,.144,.16),(.036,.145,.159)])
    for s in (-1,1):
        line(TRIM,[face(0,s*y,z) for y,z in ((.158,.037),(.136,.115),(.064,.16),(.001,.172))],.009,'Helm')
        for x in (-.074,.074):
            part(STEEL,'Helm').ball(face(x,s*.126,.083),.012)
        # Sweep a tapered horn along a cubic, shading the root and tip continuously.
        root=face(0,0,.078)
        def horn(t):
            u=1-t
            x=.091*u**3+3*.209*t*u*u+3*.269*t*t*u+.157*t**3
            z=.039*t*u*u+.75*t*t*u+.36*t**3
            return root+V((s*x,0,z))
        for j in range(25):
            t=j/24
            a=horn(t)
            axis=(horn(t+.001)-horn(t-.001)).normalized()
            R=Matrix((V((0,1,0)).cross(axis),V((0,1,0)),axis)).transposed()
            radius=.066*(1-t**1.65)+.002
            shade=np.interp(t,[0,.28,.58,.79,.95,1],[.24,.57,.91,.8,.33,.17])
            if not j:
                start=len(cloth.v)
            for k in range(20):
                q=k*math.tau/20
                cloth.v.append(a+R@V((radius*math.cos(q),radius*math.sin(q),0)))
                colors.append(tuple(v*shade for v in (.56,.444,.301)))
            if s>0 and j==14:
                profile(part(IRON,'Helm'),a,R,[(-.015,radius+.008,radius+.008),(.015,radius+.006,radius+.006)])
        cloth.f.extend(tuple(start+k for k in f) for f in grid_faces(25,20))
        line(TRIM,[chest(s*.196,.14*math.cos(t),.388+.124*math.sin(t)) for t in np.linspace(-.5,3.65,12)],.026)
    for i,s in enumerate((-1,1)):
        hip=pel+V((s*.095,0,0))
        ankle=p['feet'][i]
        knee,_=ik(hip,ankle,.447,.445,V((s*.18,-1,.03)))
        for lower,(a,b) in enumerate(((hip,knee),(knee,ankle))):
            axis=(a-b).normalized()
            x=V((0,-1,0)).cross(-axis).normalized()
            R=Matrix((x,axis.cross(x),axis)).transposed()
            length=(a-b).length
            rings=[(-t*length,r,r*1.06) for t,r in (
                [(.451,.098),(.30,.102),(.265,.102),(.31,.095),(.22,.101),(.16,.087),(.05,.098),(-.11,.09)]
                if lower else [(1.12,.081),(1,.096),(.89,.088),(.83,.098),(.72,.094),(.54,.102),(.27,.11),(.14,.112),(-.09,.093)])]
            textile(a,R,rings,PANTS,lambda x,y,z:(345+s*(81 if lower else 63)+355*x, (620 if lower else 447)-395*z),lower)
            def leg(x,y,z):
                return a+R@V((x,y,z))
            # Double rolled seam down the outside of each straight trouser leg.
            seam=[leg(s*r,0,z) for z,r,h in rings[1:-1]]
            line(BLUE,seam,.013)
            if i!=lower:
                z=-.078 if lower else -.273
                part(PATCH).box(leg(0,-.097,z),(.061,.012,.035 if lower else .067),R@rot('Y',-.16))
                for j in (-1,0,1):
                    for k in (-1,1):
                        part(GREY).box(leg(.054*k,-.111,z+(.027 if lower else .048)*j),(.018,.005,.005),R)
            if i and not lower:
                part(PATCH).box(leg(0,.099,-.29),(.059,.012,.059),R)
        segment((.28,.186,.131),knee,ankle,[(.28,.074),(.55,.076),(.81,.061),(1.07,.047)])
        segment(PATCH,knee,ankle,[(.88,.056),(.91,.051),(.94,.057),(.96,.052)])
        F=rot('Z',s*.13)@rot('X',-p['pitch'][i])
        def shoe(y,z):
            return ankle+F@V((0,y,z))
        part(SOLE).ball(shoe(-.056,-.066),(.078,.163,.026),F)
        part(ARM).ball(shoe(-.049,-.022),(.068,.139,.053),F)
        for j in range(5):
            part(SKIN).ball(shoe(-.172+.005*j,-.033)+F@V((s*(j-2)*.024,0,0)),(.016,.036,.021),F)
        for y in (-.126,-.038):
            part(BELT).ball(shoe(y,-.016),(.075,.025,.057),F)

        sh=chest(s*.235,0,.466 if i else .435)
        if i==0:
            if aim:
                hand=chest(-.198,0,.439)+V((.04,-.63+.46*kick,.105+.438*kick))
                angle=-.04-1.56*kick
            elif run:
                hand=pel+V((-.27,-.135-.43*swing,.245+.109*swing))
                angle=.83-.86*swing
            else:
                hand=pel+V((-.321,-.106,-.14))
                angle=1.36
        elif aim:
            hand=pel+V((.26,.38,-.052))
        elif run:
            hand=pel+V((.27,-.135+.43*swing,.23-.11*swing))
        else:
            hand=chest(.203,-.145,.078)
        el,hand=ik(sh,hand,.326,.344,C@V((s*.68,.52,-.86)))
        r=.081 if i else .097
        part(SKIN).ball(sh,r)
        segment(SKIN,sh,el,[(0,r),(.24,r*1.02),(.41,r*.87),(.57,r*.94),(.81,r*.76),(1,r*.6)])
        part(ARM).ball(el,.059)
        segment(ARM,el,hand,[(0,.055),(.23,.074),(.4,.067),(.65,.052),(.99,.044)])
        for t in (.61,.69,.77,.85):
            segment(TRIM,el,hand,[(t,.065),(t+.076,.06)])
        part(ARM).ball(hand,(.062,.069,.065))
        if i:
            for j in range(4):
                part(SKIN).ball(hand+C@V((-.038,-.038,.029-j*.02)),(.054,.02,.014),C)
            part(HIDE,'Hide').ball(sh+C@V((.035,0,.043)),(.154,.174,.127),C)
            for j in range(13):
                t=j*math.tau/13
                u,v=math.cos(t),math.sin(t)
                for l in range(2):
                    a=sh+C@V((.032+.068*u,.09*v,.157-.054*l))
                    b=sh+C@V((.046+.164*u,.19*v,.058-.162*l+.052*math.sin(j*7+l)))
                    if u<-.5:
                        b.x+=.045
                    rod(TUFT if (j+l)%3==0 else HIDE,a,b,.053,'Hide',.006)
        else:
            rod(SCAR,sh.lerp(el,.31)+C@V((-.093,0,0)),sh.lerp(el,.58)+C@V((-.079,-.039,0)),.009)
            G=rot('X',angle)
            def gun(y,z):
                return hand+G@V((0,y,z))
            def block(col,y,z,w,l,h):
                part(col,'Pistol').box(gun(y,z),(w,l,h),G)
            block(BELT,0,0,.036,.036,.11)
            block(IRON,-.093,.088,.055,.166,.055)
            block(STEEL,-.093,.144,.044,.129,.007)
            block(IRON,-.215,.161,.012,.017,.016)
            for y in (.029,-.011,-.175):
                block(STEEL,y,.085,.059,.008,.042)
            rod(IRON,gun(-.22,.087),gun(-.369,.087),.044,'Pistol')
            rim=part(STEEL,'Pistol')
            profile(rim,gun(-.345,.087),G@rot('X',math.pi/2),
                    [(0,.05,.05),(.031,.05,.05),(.031,.033,.033),(.024,.033,.033)])
            rod((.003,.002,.002),gun(-.369,.087),gun(-.37,.087),.033,'Pistol')
            for j in range(4):
                part(SKIN).ball(gun(-.046,.04-.025*j),(.048,.023,.016),G)
            part(ARM).ball(gun(0,.026)+G@V((.043,0,0)),(.023,.055,.027),G)

    W=Matrix.Translation(at)@rot('Z',math.pi-d*math.pi/4).to_4x4()@Matrix.Scale(METER*.846,4)
    fabric=cloth_material('Leather',.86)
    fabric.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.14
    coloured_mesh('Jerkin and trousers',cloth.v,cloth.f,np.array(colors),fabric,W)
    for (group,col),piece in parts.items():
        mat=material(str(col),col,.85,var=.55,scale=8,bump=.084)
        mat.node_tree.nodes['Gamma'].inputs['Gamma'].default_value=.58
        mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.13
        mesh_object(group,piece.v,piece.f,mat,col not in (IRON,STEEL,PATCH)).matrix_world=W

def sheet(k):
    return os.path.join(OUT,'chieftan_'+k+'.png')

def draw(step):
    sc=reset()
    short_shadows()
    preview=step=='preview'
    rows=[('idle',0),('aim',0),('aim',1),('run',0)] if preview else [(step,f) for f in range(TABLES[step][1])]
    cols=4 if preview else 8
    for j,(k,f) in enumerate(rows):
        for i in range(cols):
            d=[0,2,3,4][i] if preview else i
            chief(k,f,d,ground(i*CW+AX,j*CH+AY))
    w,h=cols*CW,len(rows)*CH
    W,H=w*PX,h*PX/SE
    mesh_object('sand',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(sheet(step)),6 if preview else 24,transparent=True)
    if preview:
        a=load(sheet(step))
        solid=a[...,3]>242
        blue=solid & (a[...,4]>128)
        c=a[...,2::-1].astype(float)
        lum=c[solid]@[.299,.587,.114]
        print('Blue',c[blue].mean(0),'coverage',blue.sum()/solid.sum(),
              'tone',lum.mean()/255,'white',(lum>191).mean())
        rgb=np.minimum(255,a[...,2::-1]+(1-a[...,3:4]/255)*[191,157,111]).astype(np.uint8)
        q=np.hstack([rgb[:132,i*192+24:i*192+152] for i in range(4)])
        q=np.vstack([q.repeat(4,0).repeat(4,1),np.tile(q,(1,4,1))])
        K.png(OUT+'/chieftan_test.png',q.shape[1],len(q),q.tobytes())

def pack():
    pack=Pack()
    for k,(off,n) in TABLES.items():
        a=load(sheet(k))
        for d in (range(0,8,2) if k=='idle' else range(8)):
            for f in range(n):
                pack.add(k,M,off+8*d,d,f,a,d,f,(CW,CH),(AX,AY))
    pack.save('chieftan',also=[(M,off) for off,n in TABLES.values()])

if __name__=='__main__':
    step=sys.argv[-1]
    if step in ('pack','check','reference'):
        globals()[step]()
    else:
        draw(step)
