"""Evolved power station. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'mute_power_station'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[49]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im


# Dock loop 260+32, damaged 324+32, idle 388+32, build 452/456/460, ghost 516+32.
tables={420:[3],356:[4],548:[5],452:[0]*10,456:[1],460:[2],292:[6,7,8,9]}
unique=[(t,0) for t in (420,356,548,452,456,460)]+[(292,i) for i in range(4)]
if STEP=='reference':
    a=np.full((3*152,4*136,3),174,np.uint8)
    font="75557 26227 71747 71717 55711 74717 74757 71111 75757 75717 11244".split()
    for i,(t,f) in enumerate(unique):
        i=i+i//3 if i<6 else i+2
        x,y=i%4*136,i//4*152
        ox,oy,p,im=frame(t,f)
        print(t,f,ox,oy,p.shape,sorted(zip(*np.unique(p,return_counts=True)),key=lambda a:-a[1])[:6])
        v=a[y+9:y+9+len(p),x:x+p.shape[1]]
        v[p>0]=PAL[p[p>0]]
        for j,c in enumerate(str(t)+'/'+str(f)):
            for k,r in enumerate(font[int(c) if c!='/' else 10]):
                for b in range(3):
                    if int(r)&(4>>b):a[y+k+1,x+j*4+b]=0
    a=a[:362].repeat(6,0).repeat(6,1)
    K.png(DESIGN+'original.png',a.shape[1],len(a),a.tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi,radians
V=Vector
CW,CH,AX,AY=160,168,73,78
PATH=OUT+'/'+NAME+'_'
fx=[]

# Distances in original pixels. Draft the roof contours in camera space,
# then extrude along world Z so every palisade stake meets the ground.
def P(x,y,z):
    return V((x,(-y-z*CE)/SE,z))

def project(a):
    return a.x,-a.y*SE-a.z*CE

def build(k,col):
    broken=k==4
    rng=np.random.default_rng(491)
    blue=material('cobalt',(.024,.177,.62),.75,0,.39,10)
    trim=material('binding',(.045,.26,.77))
    bark=material('charred timber',(.112,.068,.046),.89,0,.73,5,.23)
    wood=material('heartwood',(.24,.118,.055),.86,0,.62)
    oak=material('oak',(.365,.173,.069),.82,0,.46)
    bone=material('ivory',(.36,.297,.22))
    rope=material('hemp',(.287,.164,.078))
    metal=material('iron',(.165,.15,.136),.57,.37,.39)
    edge=material('brushed',(.226,.206,.19),.48,.46)
    bronze=material('coil',(.342,.133,.048),.43,.48,.5)
    rust=material('rust',(.23,.073,.024),.79,0,.66)
    dark=material('tar',(.033,.024,.018))
    black=material('burn',(.008,.006,.005))
    red=material('red',(.69,.009,.003))
    group=Matrix.Identity(4)
    pieces={}
    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((m,b),([],[]))
        start = len(verts)
        verts.extend((group @ V(p))*PX for p in v)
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

    def pivot(p,degrees,axis):
        return Matrix.Translation(p) @ Matrix.Rotation(radians(degrees),4,axis) @ Matrix.Translation(-V(p))

    def ball(a,r,m):
        loft([[V(a)+V((r*cos(t)*cos(j*pi/10),r*cos(t)*sin(j*pi/10),r*sin(t)))
               for j in range(20)] for t in np.linspace(-1.55,1.55,15)],m,0)
    def line(points,r,m):
        for a,c in zip(points,points[1:]):
            tube(a,c,r,m,9,.025)
    def bind(a,r):
        for j in range(3):
            drum(a.z+j*.65,a.z+j*.65+.61,r,rope,14,a.x,a.y)
    def mark(a,kind='weld'):
        x,y=project(a)
        fx.append(f'{kind} {x:.2f} {y:.2f} {k}\n')
    def fort(path,z):
        pts=[P(x,y,z) for x,y in path]
        prism([(a.x,a.y) for a in pts],0,z-.5,bark)
        prism([(a.x,a.y) for a in pts],z-.5,1,blue,.32)
        for a,c in zip(pts,pts[1:]+pts[:1]):
            d=c-a
            n=round(d.length/3.45)
            out=V((d.y,-d.x,0)).normalized()
            for i in range(n):
                t=a+d*i/n
                h=rng.uniform(.2,2.9)
                foot=V((t.x,t.y,0))
                top=t+V((0,0,h))
                tube(foot,top,1.83,bark if i%4 else wood,9)
                tube(top,top+V((.22,0,2.55)),(1.83,.11),wood if i%3 else rope,9)
                for j in range(3):
                    u=foot+out*1.76+d.normalized()*rng.uniform(-.6,.6)
                    u.z=rng.uniform(1,z-7)
                    tube(u,u+V((.2,0,rng.uniform(2,7))),(.16,.04),dark,6,0)
                if i%2==0:
                    ball(t+out*1.9-V((0,0,6)),.62,edge)
            for j in (0,.85,z-8):
                u=out*1.83-V((0,0,j+5.6))
                tube(a+u,c+u,.46 if j<2 else .87,rope if j<2 else metal)
        return pts

    if k<5:
        main=fort([(-22,-16),(-11,-1),(22,-2),(23,-20),(2,-26)],32)
        for x in (-10,11):
            tube(P(x,-19,32.85),P(x,-3,32.85),.32,trim)
            for j in range(8):
                tube(P(x-.65,-4-j*2,32.97),P(x+.76,-4.5-j*2,32.97),.21,rope)
        if k:
            fort([(23,-22),(23,-11),(44,-8),(55,-17),(54,-26),(45,-30),(30,-30)],47)
            # Split tent flaps and bent ribs.
            for s in (-1,1):
                pts=[(34,1),(34+s*6,8),(34+s*9,21+s),(34+s*2,20),(34,13)]
                pts=[P(x,y,(26+.12*(x-34)-y)/CE) for x,y in pts]
                mesh(pts,[(0,1,2,4),(4,2,3)],blue,0)
                line([p+V((0,-.56,0)) for p in pts[:3]],.72,bone)
                for i in (1,2):
                    bind(pts[i]+V((0,-.6,0)),.86)
            for y in (5,8,11):
                tube(P(32.6,y,(27-y)/CE),P(35.4,y+.7,(26.3-y)/CE),.34,rope)
        if k>=2:
            # Copper rotor between the discharge columns.
            tube(P(27,-25,51),P(51,-20,51),1.2,edge)
            for i in range(7):
                a=P(34+i*1.8,-23.55+i*.375,51)
                tube(a,a+V((1.13,-.31,0)),3.5,bronze)
        if k>=3:
            for x,y in [(28,-56),(51,-51)]:
                a=P(x,y,94)
                for z,h,r,m in [(47,49,4.5,metal),(49,72,(3.8,1.9),bronze),(72,90,1.39,bronze)]:
                    drum(z,h,r,m,18,x,a.y)
                for i in range(8):
                    z=51+i*4.8
                    drum(z,z+1.15,max(2,4.4-i*.39),bronze,18,x,a.y)
                ball(a,6,material('silver',(.255,.25,.237),.48,.36))
            # Bone ends, sinew ties and five crossing shafts.
            tips=[(2,-24),(18,-5),(-19,-17),(19,-19),(-8,-4)]
            for i,pt in enumerate(tips):
                a=P(*pt,34+i*.38)
                c=P(*tips[(i+1)%5],34+i*.38)
                d=(c-a).normalized()
                tube(a,c,1.13,bone)
                for p,s in [(a,1),(c,-1)]:
                    ball(p,1.67,bone)
                    for j in (2,2.7):
                        tube(p+d*s*j,p+d*s*(j+.53),1.37,rope)
        # Slab aligned with the tanker lane. Deck plates, edging and wear.
        def lane(u,v,z):
            return P(-9+30*u-36*v,17+5*u+(31+9*u)*v,z)
        def plate(uv,z,h,m,b=.09):
            prism([lane(u,v,z)[:2] for u,v in uv],z,h,m,b)
        def slab(l,r,a,c,z,h,m):
            plate([(l,c),(r,c),(r,a),(l,a)],z,h,m)
        slab(0,1,0,1,0,2.35,metal)
        for l,r in [(0,.11),(.11,.89),(.89,1)]:
            for j in range(4):
                slab(l,r,j/4,(j+1)/4,2.4,.83 if l!=.11 else .37,edge if l!=.11 else metal)
                if l!=.11:
                    a=lane(l+.055,j/4+.12,3.2)
                    drum(3.2,3.68,.66,dark,6,a.x,a.y)
        if k>=3:
            plate([(.4,.79),(.6,.79),(.6,.46),(.75,.46),(.5,.31),(.25,.46),(.4,.46)],2.85,.22,red,0)
        for i in range(66):
            a=lane(rng.choice([.12,.88])+rng.normal()*.055,rng.uniform(.04,.97),3)
            drum(2.74,3.29,rng.uniform(.19,.74),rust if i%3 else dark,6,a.x,a.y)
        if k:
            for x in (-7,9):
                box(x,-27,0,3.6,11,10,metal)
                tube((x,-32,7),(x,-33,7),1.24,edge,6)
            tube((-9,-26,9),(11,-26,9),2,edge)
            tube((2,-23,11),(-3,-30,11),5.3,metal)
            tube((-3,-30,11),(-4,-32,11),4.2,bronze if k>=2 else edge)
            tube((-4,-32,11),(-4.3,-32.6,11),2.1,wood,8)
        if k>=2:
            for idx,(x,y,z) in enumerate([(-36,-21,0),(-21,-23,0),(-29,-18,19),(-55,-19,7)]):
                if idx==3:
                    if k==2: break
                    group=pivot((x,y,z),-90,'X') @ pivot((x,y,z),54,'Y')
                drum(z-2 if idx==2 else z,z+17,6.94,oak,20,x,y)
                for j in range(16):
                    a=j*pi/8
                    u,v=x+6.89*cos(a),y+6.89*sin(a)
                    drum(z,z+17,.17,wood,6,u,v)
                    if j%2:ball((u,v,z+13),.53,edge)
                for j in (2,8,13):
                    drum(z+j,z+j+1.45,7.2,edge,20,x,y)
                for j in range(-4,5,2):
                    d=(44-j*j)**.5
                    tube((x+j,y-d,z+17),(x+j,y+d,z+17),.12,wood)
                group=Matrix.Identity(4)
        if broken:
            for x,y,h in [(-38,11,10),(-24,15,9),(-28,-14,34),(37,12,22),(11,-14,35),(-9,-9,35)]:
                # Thin raised splinters on exposed surfaces.
                for j in range(8):
                    a=P(x+rng.normal()*1.43,y+j*.81,h-j*.77)
                    tube(a,a+V((rng.normal(),-1,0)),rng.uniform(.54,1.55),black,6)
            for x,y in [(-36,-21),(-21,-23),(-29,-18)]:
                z=36 if x==-29 else 17
                line([(x-4+j,y+sin(j*2),z+.25) for j in range(9)],.67,black)
                for j in range(12):
                    a=(x+sin(j),y-7,z-j*1.31)
                    tube(a,V(a)+V((.6,-.6,.8)),1.2,dark,6)
            for j in range(3):
                u=.1+.31*j
                v=.7-.13*j
                line([lane(u+i*.04,v+rng.normal()*.034,3.6) for i in range(10)],.64,black)
        if k in (1,2):
            # Work platform at the left shoulder, shrinking to a single bay.
            x=-32 if k==1 else 9
            y=-17 if k==1 else -35
            w=18 if k==1 else 12
            for i in (0,w):
                tube((x+i,y,0),(x+i+.65,y,30),1.12,wood,8)
                for z in (13,22):
                    bind(V((x+i+.43,y,z)),1.38)
            for j in range(3):
                box(x+w/2,y+j*2,13,w+3,1.87,1.28,wood)
            tube((x,y,3),(x+w,y,14),.89,bone)
            tube((x-1,y,23),(x+w+1,y,23),.86,wood)
            if k==1:
                tube((x,y,29),(x+12,y,33),1.25,wood)
                tube((x+10,y,32),(x+10,y,20),.48,rope)
                tube((x+10,y,16),(x+10,y,21),(3.32,2.1),metal,6)
                bind(V((x+10,y,17)),3.05)
            a=V((x,y,30))
            drum(29,33,(1.45,3),dark,10,x,y)
            drum(33,33.8,3.1,metal,10,x,y)
            drum(33.8,34,2.57,black,10,x,y)
            for j in range(8):
                t=pi*j/4
                tube(a+V((1.9*cos(t),1.9*sin(t),0)),a+V((3*cos(t),3*sin(t),3.3)),.32,bronze)
            mark(V((x,y,34)),'fire')
            for a in [main[1],P(44,-8,47),V((-7,-32,10))]:
                mark(a)
    else:
        # Animated winding crank. Occlusion by the roof is applied in pack().
        tube(P(-24,-27,31),P(-17,-17,23),2.25,wood,9)
        tube(P(-23,-25,31),P(-30,-18,25),1.74,wood,9)
        for x in (-23,3):
            box(x,9,16,5.7,6,65,wood,.6)
            for z in (26,52,72):
                bind(V((x,9,z)),4.22)
            for z in (42,67):
                tube((x,6,z),(x,5.3,z),.83,metal,6)
        tube((-24,8,60),(5,8,60),5,metal)
        for j in range(10):
            x=-19+j*1.25
            tube((x,8,60),(x+1.17,8,60),7,rope if j%3 else oak)
        for x in (-21,-4):
            tube((x,8,60),(x+2,8,60),8.5,metal)
        group=pivot((-1,8,60),[310,40,130,220][k-6],'X')
        tube((-5,8,60),(-5,8,77.5),2.15,bronze)
        tube((-9,8,77.5),(-2,8,77.5),2,edge)
        ball((-7,8,77.5),2.25,bone)
        group=Matrix.Identity(4)
        plasma=material('plasma',(.01,.72,.95))
        bs=plasma.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(.02,.89,1,1)
        bs.inputs['Emission Strength'].default_value=3
        points=[[(33,-53),(37,-49),(40,-51),(46,-46)],
                [(34,-55),(37,-58),(39,-54),(45,-54)],
                [(34,-58),(36,-61),(43,-60),(47,-56)],
                [(32,-60),(40,-65),(46,-64),(50,-57)]][k-6]
        line([P(x,y,93) for x,y in points],.89,plasma)
    for (mat,b),(verts,faces) in pieces.items():
        obj=mesh_object(mat.name,verts,faces,mat,False)
        obj.location=ground(CW*col+AX,AY)
        if b:
            mod=obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    seq=[3,1,2,6] if preview else [0,1,2,3,4,6,7,8,9]
    for i,k in enumerate(seq):build(k,i)
    w=CW*len(seq)
    mesh_object('earth',[(-10,-40,0),(w*PX+20,-40,0),(w*PX+20,20,0),(-10,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 10,transparent=True)
    if not preview:open(K.R+'bin/HD/'+NAME+'.fx','w').writelines(fx)
    sys.exit()

def over(a,b):
    # Premultiplied foreground a over b.
    out=a.copy()
    out[...,:4]=np.minimum(255,a[...,:4]+np.rint(b[...,:4]*(1-a[...,3:4]/255)))
    out[...,4]=np.where(a[...,3]>127,a[...,4],b[...,4])
    return out

def pack():
    sheet=load(PATH+'render.png',vivid=1.17,contrast=1.14,blue=1.35)
    cells=[a.copy() for a in np.split(sheet,9,axis=1)]
    cells.insert(5,None)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    # Restrict catcher pixels to the first few pixels outside the footprint.
    # The materials and their contact shading stay untouched.
    for c in cells[:5]:
        shadow=(c[...,:3].max(-1)<6)&(c[...,3]<251)
        solid=(~shadow)&(c[...,3]>220)
        fade=np.zeros_like(x)
        for d in range(1,25):
            fade+=np.roll(solid,(d//3,d),(0,1))*(.55/24)
        c[shadow,:4]=np.rint(c[shadow,:4]*fade[shadow,None])
        c[c[...,3]<15]=0
    base=cells[3].copy()
    for i,c in enumerate(cells):
        if i==5:continue
        c[c[...,3]<15]=0
        if i>=6:
            # Copy only the original background strips. Both terminals and the
            # roof remain registered even when the arc changes height.
            c[c[...,3]<115]=0
            c[...,4]=0
            # Register the left brace to the original edge without moving
            # either electrode. Let it meet the barrel behind the roof.
            c[:, :AX*4+52]=c[:, 11:AX*4+63].copy()
            win=(x>=-34)&(x<10)&((y<-18)|((x<-21)&(y<-16.5)))
            tips=(x>=21)&(x<57)&(y<-32)
            c[~(win|tips)]=0
            c[win]=over(base[win],c[win])
            c[tips]=over(c[tips],base[tips])
            c[c[...,3]<100]=0
    ghost=base.copy()
    ghost[win]=cells[6][win]
    ghost[ghost[...,3]<145]=0
    rgb=ghost[...,:3].astype(float)
    grey=rgb.mean(-1,keepdims=True)
    ghost[...,:3]=np.rint(.5*(.68*rgb+.32*grey))
    ghost[...,3]=np.rint(ghost[...,3]*.5)
    cells[5]=ghost
    rng=np.random.default_rng(49)
    grain=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    fine=rng.normal(size=x.shape)
    dist=np.hypot((x-2)/65,(y-32+.17*x)/43)
    a=.82*np.clip((1-dist+.039*grain+.018*fine+.04*np.sin(x*.27+y*.21))*5,0,1)
    soil=np.zeros_like(base)
    soil[...,3]=np.rint(255*a)
    soil[...,:3]=np.rint(a[...,None]*np.clip([46,94,149]+(grain*10+fine*9+7*np.sin(x*.53-y*.21))[...,None],0,255))
    for i in (3,4):cells[i]=over(cells[i],soil)
    p=Pack()
    assert {frame(t,f)[3] for t,f in unique}=={
        o for o,h in L.h.items() if h==b'TRPS' and BASE+1248<=o<BASE+1368}
    # The dock handler uses index zero, absent from the finished building.
    for t in (420,356):
        ptr=L.u(L.u(L.u(BASE+t)+4)+24)
        while L.u(ptr)!=0xffffffff:
            assert L.u(ptr)!=0
            ptr+=16
    for t,seq in tables.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,i in enumerate(seq):
            p.add(NAME,49,t,8 if t not in (452,456,460) else 0,f,cells[i],0,0,(CW,CH),(AX,AY))
    assert len(p.found)==10
    p.save(NAME)

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,n,paint=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale,n)==(b'KHDS',1,4,10)
    records={}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        arr=np.frombuffer(data,np.uint8,5*cw*ch,o)
        c=np.empty((ch,cw,5),np.uint8)
        c[...,:4]=arr[:4*cw*ch].reshape(ch,cw,4)
        c[...,4]=arr[4*cw*ch:].reshape(ch,cw)
        records[v,w,h,m]=x,y,c
    points=[line.split() for line in open(K.R+'bin/HD/'+NAME+'.fx')]
    def box(m):
        y,x=np.nonzero(m)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
    def tile(t,f,old=False,team=False,combo=False):
        a=np.full((CH*4,CW*4,3),[212,174,118],np.uint8)
        for tab,j in ([(420,0),(292,f)] if combo else [(t,f)]):
            ox,oy,p,im=frame(tab,j)
            w,h,v=K.raw_hash(L,im)
            x,y,c=records[v,w,h,L.u(im+4)&1]
            x+=(AX-ox)*4
            y+=(AY-oy)*4
            if old:
                dst=a[::4,::4][AY-oy:AY-oy+h,AX-ox:AX-ox+w]
                dst[p>0]=PAL[p[p>0]]
                return a[::4,::4].repeat(4,0).repeat(4,1)
            if not combo:
                orig=box((p>0)&(p<188))-[ox,oy]*2
                hd=(box(c[...,3]>(96 if t==548 else 220))+[x,y]*2)/4-[AX,AY]*2
                print('OUTLIER' if max(abs(hd-orig))>2 else 'bounds',tab,j,orig,hd)
            dst=a[y:y+len(c),x:x+c.shape[1]]
            rgb=c[...,2::-1].astype(int)
            alpha=c[...,3:4].astype(int)
            if team:
                light=rgb@[2,3,1]
                target=PAL[26].astype(int)
                dyed=np.minimum(alpha,light[...,None]*target//(PAL[10]@[2,3,1]))
                rgb+=np.trunc((dyed-rgb)*c[...,4:5]/255).astype(int)
            dst[:]=np.clip(rgb+dst*(255-alpha)//255,0,255)
        if t in (456,460):
            for kind,u,v,k in points:
                if int(k)!=tables[t][0]:continue
                x,y=round(4*(AX+float(u))),round(4*(AY+float(v)))
                color=[255,68,0] if kind=='fire' else [0,255,181]
                a[y-2:y+2,x-9:x+10]=a[y-9:y+10,x-2:x+2]=color
        return a
    def pair(t,f):
        a=np.hstack([tile(t,f,True),tile(t,f)])
        if t==292:
            a=np.hstack([b[24:256,130:530] for b in np.split(a,2,axis=1)])
            return a
        return a.reshape(CH*2,2,CW*4,2,3).mean((1,3)).astype(np.uint8)
    rows=[]
    for i in [0,3]:
        row=np.hstack([pair(*q) for q in unique[i:i+3]])
        rows.append(row.reshape(336,6,320,3)[:,:,24:288].reshape(336,1584,3))
    for i in [0,2]:
        rows.append(np.hstack([pair(292,i),pair(292,i+1)])[:,8:-8])
    rows.append(np.hstack([tile(292,0,combo=True)[32:640],tile(292,3,team=True,combo=True)[32:640]]))
    # Preserve aspect ratios in the final reduction.
    a=np.vstack([np.pad(r,((0,0),((1584-r.shape[1])//2,)*2,(0,0)),mode='edge') for r in rows])
    K.png(PATH+'check.png',a.shape[1],len(a),a.tobytes())
    import subprocess
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
