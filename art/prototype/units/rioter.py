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
step = sys.argv[-1]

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

if step=='check':
    data=open(K.R+'bin/HD/rioter.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    entries={}
    for i in range(count):
        record=struct.unpack_from('<4I4iI',data,20+36*i)
        entries[record[:4]]=record[4:]
    keys=set()
    for k,(_,n) in TABLES.items():
        for d in range(16):
            for f in range(n):
                key=original(k,d,f)[3]
                keys.add(key)
                dx,dy,w,h,o=entries[key]
                mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4)
                assert (mask>127).sum()>80
    assert keys==set(entries)
    print(count,'unique images verified')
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
from soldier import ik
V=Vector
I=Matrix.Identity(3)
def rot(a,axis='X'):
    return Matrix.Rotation(a,3,axis)

def palette():
    colors=dict(skin=(.217,.165,.072),scar=(.245,.092,.048),band=(.025,.016,.012),
        sky=(.054,.398,.86),navy=(.018,.072,.221),patch=(.038,.115,.244),
        strap=(.115,.066,.033),rope=(.32,.185,.08),bone=(.46,.34,.18),
        iron=(.082,.075,.063),amber=(.24,.065,.009),olive=(.116,.102,.021),
        sole=(.05,.024,.013),fire=(1,.14,.005),core=(1,.58,.025))
    result={k:material('riot_'+k,c,.28 if k in ('amber','olive') else .77,
                       .45 if k=='iron' else 0,var=.46,scale=4,bump=.19)
            for k,c in colors.items()}
    for k in ('fire','core'):
        shader=result[k].node_tree.nodes["Principled BSDF"]
        shader.inputs["Emission Color"].default_value=(*colors[k],1)
        shader.inputs["Emission Strength"].default_value=1.6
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

def oval(c,r,mat,R=I):
    x,y,z=r
    loft(c,R,[(z*math.sin(t),x*math.cos(t),y*math.cos(t))
              for t in np.linspace(-1.54,1.54,11)],mat)

def limb(a,b,profile,mat):
    v=b-a
    loft(a,v.to_track_quat('Z','Y').to_matrix(),[(t*v.length,r,r) for t,r in profile],mat)

def cord(a,b,r,mat):
    limb(a,b,[(0,r),(1,r)],mat)

def bottle(base,B,glass,lit=False):
    def point(z):
        return base+B@V((0,0,z))
    loft(base,B,[(z,r,r) for z,r in [(0,.044),(.012,.052),(.145,.052),
         (.17,.046),(.19,.024),(.243,.021),(.245,.027),(.26,.027)]],glass)
    cord(point(.084),point(.101),.054,'rope')
    cord(point(.26),point(.286),.019,'strap')
    if lit:
        wick=point(.286)
        limb(wick,wick+V((-.054,.018,.203)),[(0,.02),(.26,.059),(.57,.036),(1,.002)],'fire')
        limb(wick,wick+V((.042,-.018,.134)),[(0,.018),(.34,.046),(1,.003)],'core')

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
        lean=.065
        twist=0
    pel=V((0,0,height))
    R=rot(lean)@rot(twist,'Z')
    def body(x,y,z):
        return pel+R@V((x,y,z))
    oval(pel,(.186,.135,.139),'navy')
    # Belt at row 380, shoulder at 150 and head at 65 on the 990px figure.
    loft(pel,R,[(.04,.15,.11),(.15,.128,.095),(.22,.114,.089),
                (.36,.157,.116),(.446,.179,.122),(.51,.144,.108),
                (.55,.081,.078)],'skin')
    oval(body(0,.074,.456),(.133,.099,.143),'skin',R)
    oval(body(0,0,.063),(.177,.136,.065),'strap',R)
    oval(body(0,0,.077),(.181,.141,.025),'rope',R)
    oval(body(0,-.142,.075),(.061,.021,.034),'bone',R)
    oval(body(0,-.16,.075),(.027,.01,.015),'iron',R)
    # Forward neck rises out of the rounded back, independent of the shoulder twist.
    root=body(0,.067,.502)
    bend=body(-.022,-.088,.66)
    head=pel+rot(lean*.55)@rot(twist*.42,'Z')@V((0,-.295,.714))
    limb(root,bend,[(-.17,.109),(.5,.096),(1.21,.072)],'skin')
    limb(bend,head,[(-.14,.077),(.56,.063),(1,.071)],'skin')
    H=rot(-.085)
    def face(x,y,z):
        return head+H@V((x,y,z))
    loft(head,H,[(-.105,.043,.07),(-.061,.061,.086),(.009,.081,.097),
                 (.065,.078,.092),(.103,.052,.064),(.115,.023,.028)],'skin')
    loft(head,H,[(.016,.085,.102),(.048,.084,.099)],'band')
    oval(face(0,-.092,-.033),(.021,.033,.034),'skin',H)
    oval(face(-.045,-.062,-.047),(.031,.029,.057),'scar',H)
    oval(face(0,-.081,-.068),(.039,.009,.009),'band',H)
    for s in (-1,1):
        oval(face(s*.078,0,-.009),(.017,.021,.031),'skin')
        oval(face(s*.036,-.088,-.006),(.026,.012,.014),'band',rot(s*-.19,'Y'))
        for j in range(3):
            oval(body(s*(.072+.009*j),-.052,.265+.046*j),
                 (.078,.047,.022),'skin',R@rot(.32*s,'Y'))
        # Broad flat braces wrap over the shoulders and cross behind the hump.
        path=[(.101,-.112,.093),(.087,-.089,.24),(.11,-.117,.417),
              (.13,-.077,.526),(.13,.018,.558),(.114,.126,.536),
              (.087,.165,.411),(0,.115,.276),(-.103,.104,.09)]
        points=[body(s*x,y,z) for x,y,z in path]
        for a,b in zip(points,points[1:]):
            cord(a,b,.038,'sky')
            oval(b,(.038,)*3,'sky')
        for side in (-1,1):
            bottle(body(s*.208,side*.093,-.164),R@rot(-s*.14,'Y'),
                   'amber' if side==s else 'olive')
        sh=body(s*.189,0,.445-.029*s)
        thick=1.18 if s<0 else .88
        oval(sh,(.07*thick,.077*thick,.087*thick),'skin',R)
        if throwing:
            # Upper arm and forearm angles from the side silhouettes.
            angles=((-110,-51),(-117,-159),(151,118),(102,76)) if s<0 else (
                (58,104),(24,69),(-18,-34),(-72,-46))
            def arm(angle,length):
                a=math.radians(angle)
                return V((s*.094,-length*math.sin(a),-length*math.cos(a)))
            a,b=angles[f]
            reach=.419 if s<0 else .368
            el=sh+arm(a,reach)
            hand=el+arm(b,reach)
        else:
            reach=.438 if s<0 else .382
            if run:
                swing=s*math.cos(phase)
                hand=sh+V((s*.151,-.168-.49*swing,-.54+.141*swing))
            else:
                hand=sh+V((s*.169,-.121,-2*reach+.047))
            el,hand=ik(sh,hand,reach,reach,V((s*.46,1,-.45)))
        limb(sh,el,[(t,r*thick) for t,r in
             [(0,.061),(.25,.063),(.55,.049),(.89,.038),(1.09,.042)]],'skin')
        limb(el,hand,[(t,r*thick) for t,r in
             [(-.08,.034),(.18,.055),(.46,.047),(.88,.029),(1,.036)]],'skin')
        oval(el.lerp(hand,.31)+V((s*.044*thick,0,0)),(.021,.027,.031),'scar')
        oval(hand,(.052*thick,.052*thick,.078),'skin')
        if s<0 and (not throwing or f<2):
            B=rot(-.62,'Y')@rot(.59 if not throwing else -.86)
            base=hand+V((-.036,-.066,-.067))
            bottle(base,B,'amber',True)
            oval(hand+V((.015,-.087,.02)),(.031,.032,.047),'skin')
        else:
            for j in (-1,0,1):
                tip=hand+V((j*.029,-.033,-.154+.014*abs(j)))
                limb(hand+V((j*.026,0,-.036)),tip,[(0,.021),(.73,.015),(1,.006)],'skin')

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
        limb(hip,knee,[(-.14,.084),(.12,.119),(.65,.106),(.9,.103),(1.04,.11)],'navy')
        oval(hip.lerp(knee,.63)+V((s*.088,0,0)),(.032,.082,.082),'patch')
        limb(knee,foot,[(-.08,.059),(.05,.067),(.32,.074),(.78,.042),(1,.044)],'skin')
        F=rot(pitch)@rot(s*.11,'Z')
        def shoe(y,z):
            return foot+F@V((0,y,z))
        oval(shoe(-.068,-.077),(.071,.148,.023),'sole',F)
        oval(shoe(-.066,-.042),(.065,.143,.046),'skin',F)
        oval(shoe(-.004,-.021),(.055,.067,.066),'skin',F)
        for j in range(2):
            oval(shoe(0,.024+j*.033),(.061,.061,.025),'rope',F)
        for y in (-.06,-.136):
            oval(shoe(y,-.034),(.069,.026,.056),'strap',F)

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
    global mats
    sc=reset()
    short_shadows()
    mats=palette()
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

if step=='all':
    for kind in TABLES:
        render_sheet(kind)
    pack_sheets()
elif step=='pack':
    pack_sheets()
else:
    render_sheet(step)
