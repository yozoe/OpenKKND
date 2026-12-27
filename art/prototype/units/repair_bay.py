"""Survivors repair bay. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'repair_bay'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[56]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im


def original(canvas,x,y,t,f):
    ox,oy,a,_ = frame(t,f)
    dst = canvas[y-oy:y-oy+len(a),x-ox:x-ox+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]


# UnitStat lookup bases 448/384/576 and DockPoint 320 use slot 8.
# Construction uses three consecutive entries starting at 512. Its first
# ten frames share a picture, and HdEffects advances on image changes.
# Cell 3 is idle, 4 damaged, 5 placement, 6 through 11 the robot poses.
TABLES={512:[0]*10,516:[1],520:[2],480:[3],416:[4],608:[5],
        352:[6,7,8,9,10,11,10,9,10,11,10,9,10,11,10,9,8,7,6]}
unique=list(dict((k,(t,seq.index(k))) for t,seq in TABLES.items() for k in seq).values())
if STEP=='reference':
    pic=np.full((4*146,3*144,3),171,np.uint8).repeat(6,0).repeat(6,1)
    for i,(t,f) in enumerate(unique):
        ox,oy,a,im=frame(t,f)
        print(t,f,ox,oy,a.shape)
        x,y=i%3*144,i//3*146
        tile=np.full((132,144,3),171,np.uint8)
        original(tile,68,60,t,f)
        pic[y*6:(y+132)*6,x*6:(x+144)*6]=tile.repeat(6,0).repeat(6,1)
        for j,c in enumerate('%d / %d'%(t,f)):
            if c==' ':continue
            bits=[0x7b6f,0x2492,0x73e7,0x73cf,0x5bc9,0x79cf,0x79ef,0x7249,0x7bef,0x7bcf,0x1294][10 if c=='/' else int(c)]
            for b in range(15):
                if bits&(1<<(14-b)):
                    u,v=x*6+40+j*32+b%3*8,(y+134)*6+b//3*8
                    pic[v:v+8,u:u+8]=25
    K.png(DESIGN+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi
V=Vector
CW,CH,AX,AY=160,152,74,70
PATH=OUT+'/repair_bay_'
FX=[]
# Local deck coordinates fitted to the stripe endpoints and roof corners.
def project(x,y,z):
    return (7+.9*x+.54*y,11+.29*x-.54*y-CE*z)

def build(k,col):
    rng=np.random.default_rng(56)
    blue=material('cobalt',(.015,.084,.294),.52,.32,.49,8)
    trim=material('blue trim',(.036,.141,.39),.48,.35)
    iron=material('cast',(.078,.074,.071),.55,.47,.44)
    steel=material('steel',(.21,.199,.185),.55,.42,.34)
    rim=material('rim',(.32,.305,.28),.52,.41)
    deck=material('plate',(.185,.177,.17),.74,.23,.48,4)
    dark=material('seal',(.013,.012,.011),.78)
    oil=material('oil',(.048,.036,.028),.38)
    oxide=material('rust',(.19,.064,.022),.78)
    dust=material('earth',(.22,.14,.08))
    red=material('stripe',(.38,.004,.002),.68,.1,.35)
    yellow=material('yellow',(.65,.32,.012),.55,.22)
    copper=material('bronze',(.38,.175,.083),.46,.4)
    glass=material('glass',(.015,.46,.72),.24)
    amber=material('amber',(1,.28,.005))
    for m,c in [(glass,(.035,.51,.85,1)),(amber,(1,.25,.01,1))]:
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=c
        bs.inputs['Emission Strength'].default_value=.64
    # Transform local points to the fixed orthographic camera.
    def point(p):
        x,y,z=p
        if k>=6 or preview_arm:
            sx,sy=x,-y*SE-z*CE
            if preview_arm:
                sx,sy=-.7*sx+7,sy+15
        else:
            if z>=51: z+=2
            sx,sy=project(x,y,z)
        return ground(CW*col+AX+sx,AY+sy,z*PX)
    pieces = {}

    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((m,b),([],[]))
        start = len(verts)
        verts.extend(point(p) for p in v)
        faces.extend(tuple(start+i for i in face) for face in f)

    def loft(loops,m,b=.13):
        n = len(loops[0])
        end = n*(len(loops)-1)
        faces = [tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c = j+i,j+(i+1)%n
                faces.append((a,c,c+n,a+n))
        mesh(sum(loops,[]),faces,m,b)

    def prism(p,z,h,m,b=.13):
        loft([[(x,y,t) for x,y in p] for t in (z,z+h)],m,b)

    def box(x,y,z,w,l,h,m,b=.13):
        prism([(x+i*w/2,y+j*l/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],z,h,m,b)

    def tube(a,c,r,m,n=14,b=.09):
        a,c = V(a),V(c)
        rot = (c-a).to_track_quat('Z','Y').to_matrix()
        dirs = [rot @ V((cos(2*pi*i/n),sin(2*pi*i/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)

    def drum(z,t,r,m,n=28,x=0,y=0):
        tube((x,y,z),(x,y,t),r,m,n)

    def spot(x,y,z,w,l,m):
        pts=[]
        for j in range(13):
            a=2*pi*j/13
            r=rng.uniform(.23,.62)
            pts.append((x+w*r*cos(a),y+l*r*sin(a),z))
        mesh(pts,[tuple(range(13))],m,0)

    def panel(x,y,z,w,l,m):
        box(x,y,z,w,l,.48,m,.18)
        for i in (-1,1):
            for j in (-1,1):
                drum(z+.45,z+.67,.39,steel if m!=deck else iron,6,x+i*(w/2-1),y+j*(l/2-1))
        for i in range(int((w+l)/3)):
            xx,yy=rng.uniform(-1,1),rng.choice([-1,1])
            if i%2: xx,yy=yy,xx
            spot(x+xx*(w/2-.52),y+yy*(l/2-.52),z+.49,rng.uniform(.5,2),rng.uniform(.6,2),[iron,oxide,steel][i%3])

    def vent(x,y,z,w,l):
        box(x,y,z,w,l,.47,iron)
        box(x,y,z+.44,w-1,l-1,.22,dark)
        for v in np.arange(1.5,l-1,1.45):
            box(x,y-l/2+v,z+.66,w-1.5,.5,.38,steel,.08)

    def grille(x,y,z,w,h):
        box(x,y,z,w,.5,h,iron)
        box(x,y-.32,z+.55,w-1,.3,h-1,dark)
        for t in np.arange(1,h-.8,1.8):
            box(x,y-.65,z+t,w-1.5,.55,.57,steel)

    def tower():
        box(-10,23.5,0,40,26,22,blue,.65)
        box(-10,9,0,39.6,3.6,3.1,iron,.32)
        for x in (-24,-10,4):
            box(x,10.45,1,11,.45,20,trim)
            box(x,10.15,2,10.6,.4,18,blue)
        def rect(w,l,z):
            return [(-10+i*w/2,23.5+j*l/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        loft([rect(40,26,22),rect(29,18,32)],blue,.38)
        for a,b,c,d in [(-29,-19,-23.8,-18),(-18,-2,-17,-3),(-1,9,-2,3.8)]:
            mesh([(a,10.15,22.5),(b,10.15,22.5),(d,14.1,31.6),(c,14.1,31.6)],[(0,1,2,3)],glass,0)
        for x,u in [(-29.5,-24),(-18.5,-17.5),(-1.5,-2.5),(9.5,4)]:
            tube((x,10,22),(u,14,32),.57,trim)
        box(-10,23.5,32,29,18,20,blue,.5)
        grille(0,14.35,35,7,7)
        box(-10,23,51,39.6,25,8.6,blue,.5)
        box(-10,10.35,52,37,.6,6,dark)
        box(-10,9.9,52,1.4,1,6,trim)
        box(-10,10,58,39,1,.92,trim)
        for x,w in [(-23,12),(-9,15),(3.5,9)]:
            panel(x,23,59.6,w,23.8,blue)
        vent(-23,28,60.1,9,6)
        box(-10,14,60.1,13,1.6,.9,steel)
        for i in range(16):
            x=rng.uniform(-28,8)
            tube((x,10.35,51.45),(x,9.99,51.45),rng.uniform(.22,.55),iron if i%2 else oxide,5,0)

    def walls():
        box(1,5,0,60.2,10,12.97,blue,.45)
        for x in (-21.5,-6.5,8.5,23.5):
            panel(x,5,13,14.8,9.8,blue)
        grille(2,-.1,4,13,7)
        for x,w,start,end,h in [(-36.5,15,-32,10,20),(36,10,-43,7,13)]:
            box(x,(start+end)/2,0,w,end-start,h,blue,.62)
            grille(x,start,2,w-3,h-4)
            for i in range(3):
                l=(end-start)/3
                panel(x,start+(i+.5)*l,h,w-.35,l-.3,blue)
            for i in range(14):
                u=x+w/2
                v=rng.uniform(start+1,end-1)
                tube((u-.15,v,1.5),(u+.1,v,1.5),rng.uniform(.4,1.4),dust,6,0)
        for y in (-21,0):
            box(-39.6,y,20.46,7.8,20,6,blue,.45)
            panel(-39.6,y,26.46,7.5,19.4,blue)
        vent(36,-20,13.48,7,9)

    def floor():
        box(2,-27.5,0,58,55,1.95,iron)
        for i in range(4):
            for x,w in [(-21,12),(-.1,18.4),(25,12)]:
                panel(x,-6.875-13.75*i,1.95,w-.1,13.58,deck)
        for x in (-12,12.6):
            box(x,-27.7,0,6.15,55.4,2.51,deck if k==2 else red,.11)
            for j in range(35):
                spot(x+rng.choice([-2.8,2.8]),rng.uniform(-54,-1),2.53,.95,2,deck)
        for x in (-21,25):
            for y in (-7,-47):
                vent(x,y,2.43,7,7)
        for i in range(24):
            spot(rng.normal(2,2),rng.normal(-20,3),2.46,rng.uniform(1,4),rng.uniform(1,3),oil if i%4==0 else iron)
        for y in (15,21,27):
            tube((9,y,17),(19,y,17),2.42,steel)
            tube((10,y,17),(11.5,y,17),3.1,iron)
            p=(19,y,17)
            for a in np.linspace(0,pi/2,8)[1:]:
                q=(19+4*sin(a),y,13+4*cos(a))
                tube(p,q,2.46,steel,20,0)
                p=q
            drum(0,13.6,2.45,steel,20,23,y)
            drum(11,12,2.61,iron,20,23,y)
            drum(0,3,3.1,oxide,16,23,y)

    def tanks():
        tube((-44,-21,5),(-53,-21,5),(5,3.7),steel)
        tube((-53,-21,5),(-55,-21,5),(3.7,1.6),iron)
        for y in (-34,-21,-8):
            tube((40,y,6),(44,y,6),5.99,iron)
            tube((43,y,6),(55,y,6),5.6,steel,24)
            for x in (44,53):
                tube((x,y,6),(x+.85,y,6),5.81,rim)
            for i in range(5):
                a,b=i*pi/10,(i+1)*pi/10
                tube((55+6*sin(a),y,6),(55+6*sin(b),y,6),(5.6*cos(a),max(.02,5.6*cos(b))),steel,24,0)
        for x,y in [(-36,-32),(36,-43)]:
            tube((x,y,5),(x,y-6,5),(4.3,2.5),steel)
            tube((x,y-6,5),(x,y-7,5),2.5,iron)

    def damage():
        for x,y,z,r in [(-15,19,60.42,5),(1,24,60.42,3.6),(-2,-39,2.6,2.5),(35,-12,13.7,3)]:
            for j,m in enumerate((oil,iron,dark)):
                spot(x,y,z+j*.06,(3.3-j)*r,(3.2-j)*r,m)
            for a in np.arange(0,6,1.5):
                p=V((x,y,z+.18))
                for i in range(5):
                    q=p+V((cos(a)*2+rng.normal(),sin(a)*2+rng.normal(),0))
                    tube(p,q,.42-i*.065,dark,5,0)
                    p=q
        for x,y,z in [(-13,12,27),(-10,10,23),(4,9,17),(0,-1,10)]:
            for i in range(10):
                u=x+rng.normal()*2
                h=z+rng.normal()*2
                tube((u,y+2,h),(u,y-1,h),rng.uniform(.5,2.5),dark if i%3 else iron,6)
        for y in (-34,-21,-8):
            for x in (48,53):
                drum(10.6,11.9,1.3,oil,7,x,y)
                drum(11.9,12,1,dark,6,x,y)

    def work():
        def fx(kind,p):
            FX.append('%s %.2f %.2f %d'%((kind,)+project(*p)+(k,)))
        a,b=(-36,-12) if k==1 else (-29,-15)
        for x in (41.5,46):
            for y in (a,b):
                drum(0,24,.63,yellow,12,x,y)
                for z in (0,10,18,23):
                    drum(z,z+1,.97,steel,10,x,y)
            for z in (10,18,23):
                tube((x,a,z),(x,b,z),.55,yellow)
            tube((x,a,2),(x,b,17),.55,yellow)
        for z in (10,18):
            box(43.75,(a+b)/2,z,5,b-a,1,steel)
            for y in range(a+1,b,2):
                box(43.75,y,z+1,4.4,.5,.22,iron)
        drum(23,29,.66,yellow,12,46,a)
        drum(28,29,1.55,iron,12,46,a)
        drum(29,31.4,1.22,amber,12,46,a)
        fx('lamp',(46,a,30))
        fx('weld',(41,b,13))
        fx('weld',(-39,-21,26.95))
        if k==1:
            fx('weld',(-13,0,5))
            for x in (29,34):
                drum(13,48,.87,yellow,12,x,4)
            for i in range(6):
                z=13+i*5.5
                tube((29,4,z),(34,4,z+5.5),.54,yellow)
                tube((29,4,z),(34,4,z),.54,steel)
            for z in (46,50):
                tube((10,4,z),(39,4,z),.72,yellow)
            for i in range(7):
                tube((10+i*4,4,46+4*(i%2)),(14+i*4,4,50-4*(i%2)),.53,yellow)
            box(37,4,45,5,5,6,iron)
            drum(33,46,.49,iron,10,12,4)
            box(12,4,32,3,3,3,yellow)
            for p,q in [((12,4,32),(13,4,29)),((13,4,29),(10,4,28)),((10,4,28),(9,4,30))]:
                tube(p,q,.62,iron)

    def robot(f):
        # Two links per tool. Interpolate in the image plane at measured joint landmarks.
        def joint(x,y,z):
            return V((x,(-y-CE*z)/SE,z))
        def hub(p,r):
            for d,l,s,m in [(0,8,r,iron),(-4,1,r*.83,steel),(-5,.65,r*.65,iron),(-5.6,.6,r*.34,rim)]:
                tube(p+V((0,d-l/2,0)),p+V((0,d+l/2,0)),s,m,20)
        for j in (1,0):
            base=joint(-40+7*j,-10-6*j,22)
            elbow=joint([-34,-31,-29,-26][min(f,3)]+7*j,[-36,-33,-29,-25][min(f,3)]-3*j,51-3*min(f,3))
            wrist=joint(([-20,-13,-7,-5,-6,-7][f] if j else [-28,-21,-16,-12,-11,-10][f]),[-21,-17,-14,-11,-11,-11][f]-3*j,35)
            hub(base,7.18)
            for a,c in [(base,elbow),(elbow,wrist)]:
                axis=(c-a).normalized()
                tube(a,c,5.3,steel,8,.36)
                tube(a+axis*4,c-axis*4,5.45,iron,8)
                tube(a+axis*5,c-axis*5,5.6,steel,8)
                u=axis.cross(V((0,1,0))).normalized()
                tube(a+u*4,c+u*4,1.1,iron)
                tube(a+u*4+axis*4,c+u*4-axis*4,.83,rim)
                for h in (.39,.51,.63):
                    p=a.lerp(c,h)+V((0,-4,3))
                    tube(p-u*1.6,p+u*1.6,.44,iron)
            hub(elbow,5.5)
            hub(wrist,4.6)
            p=base+V((-5,0,2))
            for t in np.linspace(0,1,12)[1:]:
                q=base.lerp(elbow,t)+V((-5-4*sin(pi*t),2,2+6*sin(pi*t)))
                tube(p,q,.85,blue)
                p=q
            if j:
                gap=[5,5,5,5,3,1][f]
                for s in (-1,1):
                    p=wrist+V((s*2,-2,0))
                    q=joint(wrist.x+6+s*gap,[-15,-12,-10,-7,-7,-7][f],28)
                    e=joint([-10,-2,5,7,6,5][f]-gap+s*gap,[-7,-5,-2,2,3,4][f],18)
                    tube(p,q,1.82,iron,8)
                    tube(q,e,(1.65,.56),copper,8)
            else:
                tip=joint([-18,-12,-9,-10,-10,-10][f],[-3,0,3,6,5,6][f],17)
                tube(wrist,wrist.lerp(tip,.58),3.12,iron)
                tube(wrist.lerp(tip,.46),wrist.lerp(tip,.65),3.34,steel)
                tube(wrist.lerp(tip,.65),tip,(1.8,.53),copper)
        for p,q in [((-36,-9),(-30,-9)),((-30,-9),(-30,-3)),((-30,-3),(-36,-3))]:
            tube(joint(*p,20),joint(*q,20),1.32,red)

    preview_arm=False
    if k>=6:
        robot(k-6)
    else:
        tower()
        if k: walls()
        if k>=2: floor()
        if k>=3: tanks()
        if k==5:
            preview_arm=True
            robot(0)
        if k==4: damage()
        if k in (1,2): work()
    for (mat,b), (verts,faces) in pieces.items():
        obj = mesh_object(mat.name,verts,faces,mat,False)
        if b:
            mod = obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals = b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    stages=[0,1,2,3,4,6,9] if STEP=='preview' else range(12)
    for i,k in enumerate(stages): build(k,i)
    w=CW*len(stages)
    mesh_object('ground',[(-10,-40,0),(5*CW*PX,-40,0),(5*CW*PX,20,0),(-10,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,2 if STEP=='preview' else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if STEP=='preview' else 12,transparent=True)
    if STEP=='render':
        open(K.R+'bin/HD/repair_bay.fx','w').write('\n'.join(FX)+'\n')

def pack():
    img=load(PATH+'render.png',vivid=1.14,contrast=1.13,blue=1.52)
    cells=np.stack(np.split(img,12,axis=1))
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(56)
    noise=rng.normal(size=x.shape)
    grain=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    r=np.hypot((x-3)/65,(y-23-.1*x)/43)
    earth=np.clip((1-r+.034*noise+.036*grain+.04*np.sin(x*.19+y*.25))*4,0,.86)
    soil=np.clip(np.array([47,96,148])+(noise*9+grain*7+9*np.sin(.26*x+.38*y))[...,None],0,255)
    for k,c in enumerate(cells):
        if k==5:
            # Placement includes both stowed tools. No catch plane or soil.
            arm=cells[6].astype(float)
            c[:,:,:4]=np.rint(arm[:,:,:4]+c[:,:,:4]*(1-arm[:,:,3:4]/255)).clip(0,255)
            c[:,:,4]=np.where(arm[:,:,3]>127,arm[:,:,4],c[:,:,4])
            c[:,:,:4]=np.rint(c[:,:,:4]*.5)
        if k<5:
            fade=np.clip(np.minimum.reduce([x+65,71-x,y+62,69-y])/4,0,1)
            c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        if k in (3,4):
            a=earth*fade*(1-c[:,:,3]/255)
            c[:,:,:3]=np.rint(c[:,:,:3]+a[...,None]*soil)
            c[:,:,3]=np.rint(c[:,:,3]+255*a)
    p=Pack()
    assert {o for o in L.h if BASE<=o<L.tab('MOBD')[57] and L.h[o]==b'TRPS'}=={frame(*tf)[3] for tf in unique}
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            assert frame(t,f)[3]==frame(*unique[k])[3]
            p.add(NAME,56,t,8,f,cells[k],0,0,(CW,CH),(AX,AY))
    p.save(NAME)


def check():
    raw=open(K.R+'bin/HD/repair_bay.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',raw)
    assert (magic,version,scale,count)==(b'KHDS',1,4,12)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',raw,20+36*i)
        px=np.frombuffer(raw,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(raw,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=x,y,px,mask
    def bounds(a,x,y,s):
        iy,ix=np.nonzero(a)
        return np.array([ix.min(),iy.min(),ix.max()+1,iy.max()+1])/s+[x,y,x,y]
    def tile(k,old=False,red=False,overlay=None):
        pic=np.full((CH,CW,3),(207,170,117),np.uint8)
        if old: original(pic,AX,AY,*unique[k])
        pic=pic.repeat(4,0).repeat(4,1)
        if old: return pic
        for j in [k] if overlay is None else [k,overlay]:
            t,f=unique[j]
            ox,oy,a,im=frame(t,f)
            w,h,v=K.raw_hash(L,im)
            dx,dy,px,mask=records[v,w,h,L.u(im+4)&1]
            x,y=dx+4*(AX-ox),dy+4*(AY-oy)
            if overlay is None:
                keep=(a>0)&(a<=168)&((a<149)|(a>158)) if j in (3,4) else a>0
                orig=bounds(keep,-ox,-oy,1)
                hd=bounds(px[:,:,3]>(66 if j==5 else 251),x/4-AX,y/4-AY,4)
                print('BBOX' if abs(orig-hd).max()>2 else 'ok',t,f,orig,hd)
            rgb=px[:,:,2::-1].astype(int)
            alpha=px[:,:,3:4].astype(int)
            if red:
                weights=np.array([2,3,1])
                target=np.minimum(alpha,(rgb@weights)[:,:,None]*PAL[26]//(PAL[10]@weights))
                rgb+=np.trunc((target-rgb)*mask[:,:,None]/255).astype(int)
            dst=pic[y:y+len(px),x:x+px.shape[1]]
            dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
        if k in (1,2):
            for line in open(K.R+'bin/HD/repair_bay.fx'):
                kind,u,v,stage=line.split()
                if int(stage)!=k: continue
                x,y=round(4*(AX+float(u))),round(4*(AY+float(v)))
                color=(255,75,0) if kind=='lamp' else (20,255,220)
                pic[y-2:y+2,x-9:x+10]=color
                pic[y-9:y+10,x-2:x+2]=color
        return pic
    def half(a):
        h,w=a.shape[:2]
        return a.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    pairs=[np.hstack([tile(k,True),tile(k)]) for k in range(12)]
    body=half(np.vstack([np.hstack(pairs[i:i+2]) for i in range(0,6,2)]))
    arms=half(np.vstack([np.hstack([p[64:368,x+72:x+392] for x in (0,640)]) for p in pairs[6:]]))
    top=np.hstack([body,arms])
    bottom=np.hstack([tile(3,overlay=6),tile(3,red=True,overlay=9),np.vstack([tile(3,overlay=j)[64:368,72:392] for j in (8,11)])])
    result=np.vstack([top,bottom])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
