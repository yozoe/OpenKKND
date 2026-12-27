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

step = sys.argv[-1]
if step == 'reference':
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
    sys.exit()

if step=='check':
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
    print(count,'sprites verified')
    sys.exit()

from common import *
from soldier import Part, ik, pose
from rifleman import grid_faces
from hdpack import Pack, load
V=Vector
def rot(axis,t):
    return Matrix.Rotation(t,3,axis)

# Front sheet axis x=300. Horn tips y=7, brow 185, belt 490, feet 1000.
BLUE=(.063,.309,.80)
INDIGO=(.046,.28,.72)
TAN=(.376,.259,.104)
BONE=(.52,.42,.29)
BRASS=(.48,.245,.07)
BELT=(.075,.032,.014)
IRON=(.014,.013,.013)
EDGE=(.073,.069,.061)
DUST=(.35,.22,.072)
BARK=(.245,.143,.088)
RIDGE=(.34,.201,.113)
HIDE=(.245,.125,.056)
FUR=(.52,.302,.11)

def chief(kind,f,d,at):
    run=kind=='run'
    aim=kind=='aim'
    kick=(0,1,.86,.32)[f] if aim else 0
    swing=math.cos(math.tau*f/6) if run else 0
    p=pose(kind,((f+3)%6)/6)
    pel=p['pel']-V((0,0,.038))
    C=rot('Z',.6 if aim else p['yaw']) @ rot('X',p['lean']-.1*kick)
    H=rot('X',.04 if run else -.035)
    chest=lambda x,y,z:pel+C@V((x,y,z))
    head=chest(.012,-.082,.646)
    face=lambda x,y,z:head+H@V((x,y,z))
    parts={}
    def part(c):
        if c not in parts:
            parts[c]=Part()
        return parts[c]
    def rings(col,o,R,levels):
        g=part(col)
        start=len(g.v)
        for z,w,h in levels:
            for a in range(20):
                t=a*math.tau/20
                g.v.append(o+R@V((w*math.cos(t),h*math.sin(t),z)))
        g.f.extend(tuple(start+i for i in q) for q in grid_faces(len(levels),20))
    def limb(col,a,b,*levels):
        v=b-a
        rings(col,a,v.to_track_quat('Z','Y').to_matrix(),[(t*v.length,r,r) for t,r in levels])

    part(BLUE).ball(pel,(.179,.139,.14),C)
    rings(BELT,pel,C,[(.05,.171,.14),(.06,.18,.15),(.118,.177,.146)])
    part(BRASS).box(chest(0,-.149,.09),(.048,.012,.035),C)
    part(BELT).box(chest(0,-.161,.09),(.033,.005,.022),C)
    # Vest hem, waist, ribs, armholes and collar.
    rings(INDIGO,pel,C,[(.112,.18,.15),(.14,.182,.156),(.23,.167,.14),
                         (.35,.229,.172),(.44,.253,.167),(.5,.211,.14),(.54,.135,.105)])
    # Raised scapula and split hide. The central paint follows the same folds.
    part(BLUE).ball(chest(-.046,.076,.456),(.229,.145,.151),C)
    def cloak(u,t):
        flare=.34 if run else .09
        x=u*(.204+.088*t)+.047*swing*t+math.copysign(.034*t**3,u)
        y=.19-.105*u*u+.025*math.cos(12*u)+flare*t
        z=.531-.067*abs(u)-t*(1.07-.23*run)+t**5*(.048*math.sin(22*u)+.1*(1-abs(u)))
        return chest(x,y,z)
    for sign in (-1,1):
        last=None
        for j in range(10):
            u=sign*j/9
            line=[cloak(u,t/6) for t in range(7)]
            if last:
                g=part(BLUE if j<=5 else HIDE)
                for l in range(6):
                    k=len(g.v)
                    g.v.extend([last[l],line[l],line[l+1],last[l+1]])
                    g.f.append(tuple(range(k,k+4))[::sign])
            last=line
        for l in range(12):
            a=cloak(sign,l/12)
            limb(FUR,a,cloak(sign,(l+1)/12)+C@V((sign*.025,0,-.041)),(0,.023),(1,.003))

    part(TAN).ball(chest(0,-.049,.53),(.114,.135,.113),C)
    for j in range(-4,5):
        t=abs(j)/4
        a=chest(.043*j,-.191+.075*t*t,.359+.156*t)
        part(BELT).ball(a,.037)
        limb(BONE,a,a+C@V((.011*j,-.046,-.124+.041*t)),(0,.023),(.3,.033),(1,.002))
    part(TAN).ball(head,(.123,.134,.147),H)
    part(TAN).ball(face(.01,-.079,-.075),(.113,.095,.073),H)
    part(DUST).ball(face(.017,-.153,-.037),(.034,.038,.038),H)
    part(BELT).ball(face(.026,-.167,-.087),(.062,.009,.009),H)
    rings(BLUE,head,H,[(.012,.147,.155),(.04,.143,.159),(.103,.121,.132),
                       (.15,.066,.081),(.162,.012,.016)])
    # Bark grows across one cheek and breaks up the jawline.
    for j in range(5):
        a=face(-.023*j,-.141+.004*j*j,.014-.018*(j%2))
        limb(RIDGE if j%2 else BARK,a,a+H@V((-.084,-.04,-.175+.01*j)),
             (0,.021),(.42,.047),(1,.003))
    limb(BLUE,face(0,-.146,.074),face(0,-.18,-.029),(0,.032),(1,.007))
    # Edge chips remain in helmet space as the wearer moves.
    for t in (.15,1.14,2.05,2.31,3.56,4.13,5.23):
        part(EDGE).ball(face(.138*math.cos(t),.154*math.sin(t),.039),(.019,.014,.013),H)
    for i in range(-2,3):
        part(BRASS).ball(face(0,i*.048,.162-.01*i*i),(.021,.011,.009),H)
    for i,s in enumerate((-1,1)):
        part(BELT).ball(face(.064*s,-.121,-.004),(.043,.015,.019),H@rot('Y',-s*.23))
        part(BONE).ball(face(.064*s,-.135,-.007),.01)
        part(TAN).ball(face(.116*s,0,-.01),(.028,.033,.048),H)
        # Curved horn with a corroded socket and a darker band at its root.
        root=face(s*.119,0,.058)
        part(BRASS).ball(root,.05)
        points=[face(s*x,y,z) for x,y,z in [(.12,0,.064),(.198,.006,.144),(.232,.007,.251),(.193,-.012,.409)]]
        for j,(a,b) in enumerate(zip(points,points[1:])):
            limb(BONE,a,b,(-.06,.066-j*.019),(1.06,.047-j*.019))
        limb(BELT,points[0],points[1],(.04,.064),(.21,.061))

        hip=pel+V((s*.086,0,0))
        foot=p['feet'][i].copy()
        foot.z-=.022
        if aim:
            foot.y=-s*.265
        kn,an=ik(hip,foot,.447,.445,V((s*.18,-1,0)))
        limb(BLUE,hip,kn,(-.07,.091),(.18,.109),(.6,.098),(.83,.085),(1.04,.08))
        part(BLUE).ball(kn,.084)
        limb(TAN,kn,an,(0,.064),(.34,.08),(.55,.074),(.84,.042),(1,.045))
        limb(BLUE,kn,an,(-.03,.084),(.12,.09),(.17,.081),(.23,.089),(.27,.085))
        limb(INDIGO,kn,an,(.22,.091),(.28,.088))
        F=rot('Z',s*.13)@rot('X',-p['pitch'][i])
        part(DUST).ball(an+F@V((0,-.062,-.019)),(.062,.14,.052),F)
        for j in range(5):
            part(TAN).ball(an+F@V((s*(j-2)*.022,-.185+.008*j,-.038)),(.016,.039,.024),F)
            if j%2==0:
                limb(EDGE,an+F@V((s*(j-2)*.022,-.199+.008*j,-.038)),
                     an+F@V((s*(j-2)*.024,-.247+.008*j,-.059)),(0,.017),(1,.002))
        sh=chest(s*.222,0,.433 if i else .486)
        if i==0:
            if aim:
                hand=chest(s*.198,0,.439)+V((.04,-.63+.46*kick,.105+.438*kick))
                angle=-.04-1.56*kick
            elif run:
                hand=pel+V((-.27,-.135-.43*swing,.245+.109*swing))
                angle=.83-.86*swing
            else:
                hand=pel+V((-.296,-.106,-.14))
                angle=1.36
        elif aim:
            hand=pel+V((.26,.38,-.052))
        elif run:
            hand=pel+V((.27,-.135+.43*swing,.23-.11*swing))
        else:
            hand=chest(.186,-.116,.078)
        length=.326 if i else .356
        el,wr=ik(sh,hand,length,length+.02,C@V((s*.68,.52,-.86)))
        skin=TAN if i else BARK
        r=.091 if i else .129
        part(skin).ball(sh,(r,r,r),C)
        limb(skin,sh,el,(0,r),(.42,r*.96),(.63,r*.87),(1,r*.59))
        part(skin).ball(el,r*.64)
        limb(skin,el,wr,(0,r*.61),(.29,r*.9),(.54,r*.79),(.96,r*.49),(1,r*.52))
        part(skin).ball(wr,.066 if i else .088)
        if i:
            limb(BLUE,el,wr,(.63,.07),(.88,.061))
            limb(INDIGO,el,wr,(.77,.07),(.81,.068))
            for j in range(5):
                part(DUST).ball(sh.lerp(el,.31+.09*j)+C@V((.066,-.04,.021*(j%2))),.023)
        else:
            # Staggered overlapping scales anchored to each arm bone.
            for a,b in [(sh,el),(el,wr)]:
                axis=(b-a).normalized()
                side=axis.cross(C@V((0,1,0))).normalized()
                for j in range(8):
                    t=math.tau*j/8
                    normal=side*math.cos(t)+axis.cross(side)*math.sin(t)
                    root=a.lerp(b,.16+.14*(j%2))+normal*.071
                    tip=a.lerp(b,.74+.14*(j%2))+normal*.132
                    limb(RIDGE if j%3 else BARK,root,tip,(0,.042),(.42,.056),(1,.003))
            for j in range(6):
                y=(j-2.5)*.053
                limb(BARK if j%2 else RIDGE,chest(-.092,y,.55),
                     chest(-.418+.01*abs(j-3),y*1.21,.403+.024*(j%2)),
                     (0,.044),(.5,.066),(1,.002))
        if i==0:
            G=rot('X',angle)
            def gun(col,y,z,xr,yr,zr):
                part(col).box(wr+G@V((0,y,z)),(xr,yr,zr),G)
            gun(BELT,0,0,.042,.045,.119)
            gun(IRON,-.114,.086,.061,.213,.063)
            gun(EDGE,-.096,.146,.048,.155,.008)
            gun(IRON,-.33,.094,.049,.045,.045)
            gun(EDGE,-.291,.089,.064,.018,.057)
            gun(IRON,-.275,.156,.012,.023,.021)
            gun(BRASS,-.056,.093,.062,.017,.016)
            for j in range(3):
                gun(EDGE,.012+j*.023,.094,.064,.005,.041)
    W=Matrix.Translation(at)@rot('Z',math.pi-d*math.pi/4).to_4x4()@Matrix.Scale(METER*.846,4)
    for c,g in parts.items():
        metal=c in (IRON,EDGE,BRASS)
        mat=material(str(c),c,.63 if metal else .86,.76 if metal else 0,var=.28 if c in (TAN,BARK,RIDGE,HIDE) else .15,scale=6,bump=.18)
        if c in (TAN,BONE,BLUE,RIDGE):
            mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.16
        ob=mesh_object('chief',g.v,g.f,mat,not metal)
        ob.matrix_world=W

CW,CH,AX,AY=48,46,20,30
def sheet(k):
    return os.path.join(OUT,'chieftan_'+k+'.png')

if step=='pack':
    pack=Pack()
    for k,(off,n) in TABLES.items():
        a=load(sheet(k))
        for d in (range(0,8,2) if k=='idle' else range(8)):
            for f in range(n):
                pack.add(k,M,off+8*d,d,f,a,d,f,(CW,CH),(AX,AY))
    pack.save('chieftan',also=[(M,off) for off,n in TABLES.values()])
else:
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
    render(sc,os.path.basename(sheet(step)),5 if preview else 24,transparent=True)
