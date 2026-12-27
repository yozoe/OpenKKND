"""Outpost. Use construction to render and replace only plant stages 1 and 2 in an existing pack."""
import os,sys,struct,subprocess
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
name='outpost'
D=K.R+'art/design/outpost/'
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[52]
pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
step=sys.argv[-1]
# Direct deploy sequence, idle, placement, overlay, damaged.
keys=[(0,i) for i in range(9)]+[(1200,0),(1328,0)]+[(1040,i) for i in range(8)]+[(1136,0)]
def frame(t,f):
    p=L.u((L.u(B+t) if t else B)+4+4*f)
    im=L.u(p+12)
    w,h,px,_,_=L.sprite(im)
    return (*struct.unpack_from('<ii',L.d,p),np.frombuffer(px,np.uint8).reshape(h,w),im)
def png(path,a):
    K.png(path,a.shape[1],len(a),a.tobytes())
def label(a,s):
    for j,c in enumerate(s):
        v=int('75557 26227 71747 71717 55711 74717 74757 71111 75757 75717 00124'.split()['0123456789/'.index(c)],8)
        for i in range(15):
            if v&(1<<(14-i)):
                y,x=8+i//3*5,12+(4*j+i%3)*5
                a[y:y+5,x:x+5]=30
if step=='reference':
    ref=np.full((5*960,4*800,3),173,np.uint8)
    for i,(t,f) in enumerate(keys):
        x,y,a,im=frame(t,f)
        yy,xx=np.where(a>0)
        print(i,t,f,x,y,a.shape,(xx.min()-x,yy.min()-y,xx.max()-x+1,yy.max()-y+1),len(xx),L.u(im+8))
        cell=ref[i//4*960:][:960,i%4*800:][:,:800]
        label(cell,str(t)+'/'+str(f))
        pic=np.where((a>0)[...,None],pal[a],173).astype(np.uint8).repeat(6,0).repeat(6,1)
        cell[490-len(pic)//2:490+len(pic)//2,400-pic.shape[1]//2:400+pic.shape[1]//2]=pic
        if i in (9,10,11,19):png(D+str(i)+'.png',pic)
    png(D+'original.png',ref)
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi,radians
V=Vector
W,H,X,Y=164,184,80,98
path=OUT+'/outpost_'
effects=[]
fxfile=K.R+'bin/HD/outpost.fx'
def build(k,col):
    rng=np.random.default_rng(52)
    broken=k==19
    blue=material('enamel',(.013,.085,.32),.55,.24,.43,9)
    band=material('trim',(.025,.148,.47),.49,.32)
    iron=material('frame',(.079,.073,.066),.56,.51,.42)
    steel=material('steel',(.21,.202,.196),.52,.4,.3)
    dark=material('black',(.009,.007,.006))
    concrete=material('precast',(.177,.16,.151),.88,0,.38,9,.27)
    stone=material('aggregate',(.226,.205,.19),.85,0,.36,11,.23)
    red=material('paint',(.66,.009,.003),.48,.15)
    dust=material('dust',(.215,.124,.064),.96,0,.63)
    rust=material('oxide',(.16,.04,.012),.86,.13,.56)
    white=material('canvas',(.65,.64,.6),.85)
    lens=material('ruby',(.51,.006,.001),.26,.25)
    bs=lens.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(1,.006,.001,1)
    bs.inputs['Emission Strength'].default_value=.32
    I=Matrix.Identity(4)
    T=Matrix.Translation
    R=lambda a:Matrix.Rotation(radians(a),4,'Z')
    base=R(-28)
    group = Matrix.Identity(4)
    pieces = {}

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

    def fleck(x,y,z,m,w=2,h=1,wall=False):
        pts=[]
        for a in np.arange(10)*pi/5:
            r=rng.uniform(.22,.65)
            u,v=w*r*cos(a),h*r*sin(a)
            pts.append((x+u,y,z+v) if wall else (x+u,y+v,z))
        mesh(pts,[tuple(range(10))],m,0)
    def vent(x,y,z,w=6):
        box(x,y,z,w,1,6,iron)
        box(x,y-.55,z+.5,w-1,.25,5,dark)
        for i in range(4):box(x,y-.82,z+1+i*1.22,w-1,.43,.54,steel,.06)
    def hatch(y,z):
        box(0,y,z,7.6,.7,9,iron)
        box(0,y-.35,z+.4,6.8,.5,8.2,steel)
        for s in (-1,1):
            for j in (1.35,7.6):tube((s*2.5,y-.6,z+j),(s*2.5,y-1,z+j),.45,iron,6)
    def fracture(x,y,z,w,h,wall=True):
        for j in range(6):
            a=j*1.047+.21
            u,v=x,z if wall else y
            for i in range(5):
                b=a+rng.uniform(-.6,.6)
                p,q=u+w*cos(b)/5,v+h*sin(b)/5
                tube((u,y,v) if wall else (u,v,z),(p,y,q) if wall else (p,q,z),(.82-i*.14,.68-i*.14),dark,6,0)
                u,v=p,q
        fleck(x,y,z,dark,5,4,wall)
    def crown():
        nonlocal group
        drum(88,91,14,iron)
        drum(90,95,16,blue,24)
        drum(94.4,95.3,15.85,band,24)
        for j in range(7):
            a,b=j*pi/15,(j+1)*pi/15
            drum(95+14*sin(a),95+14*sin(b),(13.2*cos(a),13.2*cos(b)),lens,32)
        for i in range(8):
            group=shaft@R(i*45)
            tube((0,-15.8,92),(0,-16.3,92),.64,steel,8)
            for j in range(3):fleck(-4+j,-16.04,94,rust if j==0 else steel,1.6,.9,True)
            loops=[]
            for a in np.linspace(0,1.42,12):
                loops.append([(x,-r*cos(a),95+r*sin(a)) for x,r in [(-2.1,15.7),(2.1,15.7),(2.1,13.6),(-2.1,13.6)]])
            loft(loops,blue,.18)
            drum(110,110.55,.45,steel,6,0,-3.4)
        group=shaft
        drum(108,111,3,iron)
    def mast(j):
        nonlocal group
        group=I
        drum(108,110,4.4,steel)
        drum(110,120,2.1,iron)
        drum(120,161,1,steel)
        drum(160,162.2,1.35,blue)
        # Billboard-facing cloth with a rippling depth profile and woven diamond.
        width=[9.4,12.4,21.4,22.4,23.4,17.4,12.4,9.4][j]
        for i in range(32):
            for l in range(20):
                def point(i,l):
                    u,v=i/32,l/20
                    wave=sin(7*u-j*pi/4)
                    return (1+width*u+1.5*u*(v-.5),u*wave*2,159-25*v-u*([12,10,7,2,-7,0,4,10][j]+wave*3))
                dist=abs((i+.5)/32-.55)+abs((l+.5)/20-.5)
                mesh([point(i,l),point(i,l+1),point(i+1,l+1),point(i+1,l)],[(0,1,2,3)],blue if .23<dist<.43 or dist<.11 or i>=29 else white,0)
        # Dish pivot directly above the low forward bastion.
        group=T((-27,-15,31))@R([24,-21,-66,-111,-156,-190,-246,-291][j])
        drum(-3.5,0,3,iron)
        drum(0,2,4.2,red)
        for s in (-1,1):
            # Paired rear counterweights remain visible behind the edge-on reflector.
            tube((2.4*s,0,8),(2.4*s,9.7,5.8),1.35,red)
            tube((2.4*s,8.2,6.1),(2.4*s,10.2,5.7),1.6,red)
            tube((3*s,0,1),(3*s,0,11),1.7,red)
            tube((3*s,0,11),(5*s,0,11),1.35,steel)
        group=group@T((0,0,11))@Matrix.Rotation(radians(59),4,'X')
        drum(-1,1,4,iron)
        for i in range(6):
            a,b=i*2,(i+1)*2
            for h,m in [(0,iron),(.68,stone)]:
                ring=lambda r:[(r*cos(t),r*sin(t),h+r*r/36) for t in np.arange(32)*pi/16]
                mesh(ring(a)+ring(b),[(n,n+32,32+(n+1)%32,(n+1)%32) for n in range(32)],m,0)

        for a in np.arange(32)*pi/16:
            tube((12*cos(a),12*sin(a),4.33),(12*cos(a+pi/16),12*sin(a+pi/16),4.33),.46,steel,8,0)
        drum(0,10,.68,iron)
        drum(9,11,1.64,steel)
    if 11<=k<=18:
        mast(k-11)
    if k<=6:
        group=base
        transport=T((1,-8,0))@Matrix.Diagonal((1.05,.87,1,1)) if k==6 else I
        group=transport@base
        drum(0,12,21,concrete,10)
        drum(12,14,21,iron,10)
        drum(14,17,19,steel,10)
        drum(17,21,10,stone,8)
        for i in range(5):
            group=transport@base@R(i*72)
            box(0,-14,15,10,11,6,blue,.6)
            box(0,-16,21,8,2,.6,band)
            for s in (-1,1):drum(21,21.6,.52,steel,6,s*3,-11)
        group=transport@base
        box(0,-19,1,16,6,14,blue)
        box(0,-22,1,13,.6,11,dark if k==6 else steel)
        if k==6:
            box(0,-24,0,19,6,4,iron)
            box(0,-23,13,17,4,4,blue)
            box(0,-23,3,13,.6,10,dark)
        if k<6:
            for z in range(2,12,2):box(0,-22.4,z,12,.3,.35,iron)
        if k<5:
            for s in (-1,1):
                x,y=[(31,-12),(36,-9),(42,-6),(30,-5),(21,-5)][k]
                group=T((s*x,s*y,0))@R([28,0,-23,-23,-23][k])
                length=[45,47,46,38,28][k]
                box(0,0,6,length,9,5,blue)
                for i in range(12):
                    box((i-5.5)*length/12,0,11,length/12-.28,9,1.9,rust if i%3==0 else dust)
                for i in (-1,1):
                    box(i*length*.22,-4,1,length*.41,2,8,concrete,.5)
                    for a in (-1,1):tube((i*length*.22+a*4,-5,5),(i*length*.22+a*4,-5.5,5),.59,iron,6)
                group=base
                box(17*s,0,3,22,14,4,steel)
    if k>=7 and (k<=9 or broken):
        group=base
        outline=[(-23,-23),(23,-23),(26,14),(7,29),(-25,14)]
        prism(outline,0,21,concrete)
        prism(outline,20,6,blue,.46)
        box(0,-23,0,24,4,17,dark)
        box(0,-24,17,26,4,7,blue)
        box(0,-26,19,7,.55,2,steel)
        for s in (-1,1):
            box(10*s,-25,0,4,3,17,blue)
            vent(10*s,-26.4,8,3.7)
            box(15*s,-6,26.03,8,21,.45,band)
            box(15*s,-7,26.5,5,10,.35,iron)
            for j in range(6):box(15*s,-11+j*1.6,26.86,4,.6,.48,steel)
        for i in range(34):fleck(rng.uniform(-17,17),rng.uniform(-22,-17),26.03,iron if i%3 else rust)
        for n,(x,y,h) in enumerate([(-27,8,46),(2,28,41),(28,15,48),(18,-23,52),(-19,-22,27.5)]):
            tower=base@T((x,y,0))
            if k==7:h=[20,15,26,28,27][n]
            if k==8:h-=7 if n==3 else 0
            group=tower
            box(0,0,0,14,14,h-5,concrete,.56)
            for z in range(0,int(h)-6,8):box(0,0,z,14.25,14.25,.63,iron)
            for s in (-1,1):
                box(s*6,-7,0,1.45,.84,h-5,stone)
                box(7,s*6,0,.84,1.45,h-5,stone)
            for a in (0,90):
                group=tower@R(a)
                hatch(-7,8)
                if h>32:vent(0,-7,21)
                for j in range(14):fleck(rng.uniform(-6,6),-7.16,rng.uniform(1,6),dust,2,3,True)
                if n>=2:
                    box(0,-10,0,7,6,13,blue,.56)
                    box(0,-10,13,7,5,.65,band)
                    for u in (-2.3,2.3):
                        for v in (2,11):tube((u,-13,v),(u,-13.5,v),.55,steel,6)
                        fleck(u,-13.02,9,iron,1,3,True)
                if broken:fracture(1,-7.6,min(19,h-8),7,8)
            group=tower
            box(0,0,h-6,16,16,6,stone,.48)
            if n!=4 and (k>=9 or (k==8 and n in (1,2))):
                for i in range(4):
                    group=tower@R(90*i)
                    box(0,-6.5,h,16,3,2.6,concrete)
                    box(5.5,-6.5,h+2.6,5,3,5,stone)
                    box(6.5,-4,h+2.6,3,2,5,stone)
                    for j in range(3):fleck(rng.uniform(3.5,7),-6,h+7.63,concrete)
        if k>=8:
            shaft=base if k!=8 else base@T((0,0,25))@Matrix.Rotation(radians(8),4,'X')@Matrix.Diagonal((1,1,.78,1))@T((0,0,-25))
            group=shaft
            drum(25,90,11.4,iron,8)
            for i in range(8):
                group=shaft@R(i*45+22.5)
                box(0,-10.5,26,8.32,1.55,63,concrete,.24)
                box(-3.8,-11.3,26,.7,.85,62,stone)
                if i%2==0:
                    hatch(-11.33,38)
                    vent(0,-11.32,67)
                for j in range(8):fleck(-3,-11.31,rng.uniform(28,85),steel,1,2,True)
                if broken:fracture(0,-11.8,53+i*2,6,20)
            group=shaft
            crown()
    if k in (6,7,8,9,19):
        group=base@pivot((0,-56,0),9,'X')
        box(-4,-40,.15,38,38,1.2,iron)
        for j in range(3):
            y=-52.6+12.6*j
            box(-4,y,1.35,38,12.46,.96,stone,.22)
            for s in (-1,1):
                x=-4+s*8.7
                box(x,y,2.32,2.15,12.44,.16,red if k>=9 else concrete,.04)
                for v in (-4,4):drum(2.3,2.56,.48,iron,6,-4+s*17,y+v)
                for i in range(6):fleck(x+s*6,y+rng.uniform(-5,5),2.34,dust if i%2 else concrete)
                fleck(x,y+3,2.5,concrete,2,1)
        if broken:
            for x,y in [(-13,-47),(8,-51)]:fracture(x,y,2.62,9,8,False)
    if k in (6,7,8,9,19):
        group=base@pivot((0,-56,0),9,'X')
        for i in range(7):
            box(-8+i,-33,2.34,.92,1.65,.1,white if i%3 else steel,.03)
    # 1232/1236/1240 reuse deploy 6/7/8. The first pose has no equipment.
    if k in (7,8):
        # Batch the temporary steelwork separately from the permanent building.
        permanent=pieces
        pieces={}
        yellow=material('safety yellow',(.86,.405,.012),.46,.31,.34)
        amber=material('amber glass',(.98,.22,.003),.26,.15)
        glass=amber.node_tree.nodes['Principled BSDF']
        glass.inputs['Emission Color'].default_value=(1,.22,.001,1)
        glass.inputs['Emission Strength'].default_value=.55
        def mark(kind,p):
            u,v,z=group@V(p)
            effects.append(f'{kind} {u:.2f} {18-SE*v-CE*z:.2f} {k-6}')
        def rail(a,b):
            tube(a,b,.58,yellow,10,.045)
        def scaffold(width,light):
            half=width/2
            for x in (-half,half):
                for y in (0,-5):
                    box(x,y,0,2.6,2.6,.85,iron)
                    top=29 if (x==light*half and y==-5) else 26
                    rail((x,y,.7),(x,y,top))
                    for z in (2,15.5,18,25):
                        tube((x,y,z-.66),(x,y,z+.66),.92,steel,8)
                    if top==29:
                        drum(27,29,1.7,iron,12,x,y)
                        drum(29,31.4,1.38,amber,12,x,y)
                        drum(31.4,31.85,1.12,steel,12,x,y)
                        mark('lamp',(x,y,30.2))
                for z in (3,15.5,25):rail((x,0,z),(x,-5,z))
            for z in (2,15.5,25):rail((-half,-5,z),(half,-5,z))
            rail((-half,-5,3),(half,-5,15))
            box(0,-2.5,15.6,width+1,6,1,iron)
            for i in range(width):
                box(i-half+.5,-2.5,16.6,.84,5.6,.46,steel,.04)
        group=base@T((27,-22,0))@R(90)
        scaffold(16,-1)
        if k==7:
            group=base@T((-27.3,-17,0))@R(-90)
            scaffold(12,0)
            # Roof-mounted lattice jib, ballast and cable with a free hook.
            group=T((14,0,26))
            box(0,0,0,7,7,2,iron)
            for y in (-1.7,1.7):
                for x in (-1.7,1.7):rail((x,y,2),(x,y,17))
                for j in range(4):
                    x=(-1)**j*1.7
                    rail((x,y,2+3.7*j),(-x,y,5.7+3.7*j))
            drum(16,18,3.4,iron)
            box(0,0,18,5,5,4,yellow)
            box(0,-2.5,19,3,.5,2,dark)
            box(5,0,17,5,4,5,steel)
            for x in (3.5,6.5):box(x,0,17,1,4.3,5.2,yellow)
            for z in (18,21):rail((-21,0,z),(7,0,z))
            for j in range(7):
                z=18+3*(j%2)
                rail((-21+3*j,0,z),(-18+3*j,0,39-z))
            for x in (-21,7):
                tube((x,0,21),(0,0,25),.26,iron)
            rail((0,0,21),(0,0,25))
            for x in (-21,-19.6):tube((x,0,18),(x,0,10),.25,dark)
            box(-20.3,0,8,3,2,3,yellow)
            tube((-20.3,0,8),(-20.3,0,6),.48,iron)
            for a in np.arange(pi,2*pi,.4):
                def hook(t):return (-19+1.3*cos(t),0,6+1.3*sin(t))
                tube(hook(a),hook(a+.4),.46,iron,8,0)
            group=base
            mark('weld',(-11,-26,23))
            mark('weld',(25,-30,27))
            mark('weld',(28,7,26))
        else:
            group=shaft@R(22.5)
            mark('weld',(-3.8,-11.3,68))
            group=base
            mark('weld',(-12,-26,18))
            mark('weld',(24,-31,44))
        for (mat,b),(verts,faces) in pieces.items():
            obj=mesh_object('construction '+mat.name,verts,faces,mat,False)
            obj.location=ground(col*W+X,Y+18)
            if b:
                mod=obj.modifiers.new('rolled','BEVEL')
                mod.width,mod.segments=b*PX,2
        pieces=permanent
    shift=ground(col*W+X,Y+18)
    # Fit the retracting track arms to each transport pose before meshing.
    if k<=5:
        vs=np.asarray([v for vv,_ in pieces.values() for v in vv])
        xy=vs@np.array([[1,0],[0,-SE],[0,-CE]])/PX
        ox,oy,a,_=frame(*keys[k])
        sx,sy=np.array(a.shape[::-1])/np.ptp(xy,axis=0)
        shift=ground(col*W+X-ox-sx*xy[:,0].min(),Y-oy-sy*xy[:,1].min())
    else:sx=sy=1
    vs=np.asarray([v for vv,_ in pieces.values() for v in vv])
    xy=vs@np.array([[sx,0],[0,-sy*SE],[0,-sy*CE]])/PX
    xy+=[shift.x/PX-col*W-X,-shift.y*SE/PX-Y]
    print(k,np.round([*xy.min(0),*xy.max(0)],1),flush=True)
    for (mat,b),(verts,faces) in pieces.items():
        obj=mesh_object(mat.name,verts,faces,mat,False)
        obj.location=shift
        obj.scale=(sx,sy,sy)
        if b:
            mod=obj.modifiers.new('rolled','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

sheets={0:list(range(6)),6:[6,7,8,9,19],11:list(range(11,19))}
if step in ('preview','render','fix','measure','construction'):
    if step=='construction':sheets={'construction':[7,8]}
    if step=='fix':sheets={7:[7],11:sheets[11]}
    preview=step=='preview'
    for first,stages in ({-1:[0,6,7,8,9,15,19]} if preview else sheets).items():
        sc=reset()
        short_shadows()
        for i,k in enumerate(stages):
            before=set(sc.objects)
            build(k,i)
            if first==11:
                for obj in set(sc.objects)-before:
                    obj.location+=ground(i*(80-W)+46-X,96-Y)
        if step=='measure':continue
        width=W*len(stages)
        if first!=11:
            mesh_object('soil',[(-20,-40,0),(width*PX+20,-40,0),(width*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
        if first==11:camera(sc,80*len(stages),120,4)
        else:camera(sc,width,H,2 if preview else 4)
        suffix='preview' if preview else str(first)
        render(sc,'outpost_'+suffix+'.png',4 if preview else 5,True)
    if step in ('render','construction'):
        with open(fxfile,'w') as out:
            print(*effects,sep='\n',file=out)
    if step!='construction':sys.exit()

# All populated lookups. 1048 is empty. The three plant poses alias deploy 6..8.
tables={0:list(range(9)),1136:[19]*50,1200:[9],1232:[6],1236:[7],1240:[8],1328:[10]}
for t in range(1040,1104,4):
    if t!=1048:tables[t]=list(range(11,19))

def pack():
    cells={}
    for first,stages in sheets.items():
        n=len(stages)
        sheet=load(path+str(first)+'.png',vivid=1.16,contrast=1.14,blue=1.37)
        if first==0:sheet=sheet[:,:n*4*W]  # Also accept the initial ten-cell sheet.
        if first==11 and sheet.shape[0]==480:
            sheet=np.hstack([np.pad(cell,((8,248),(136,200),(0,0))) for cell in np.split(sheet,n,axis=1)])
        assert sheet.shape==(4*H,n*4*W,5)
        for j,c in enumerate(np.split(sheet,n,axis=1)):
            cells[stages[j]]=c.copy()
    # The selective fix pass replaces just the intermediate platform and the overlays.
    if os.path.exists(path+'7.png') and os.path.getmtime(path+'7.png')>os.path.getmtime(path+'6.png'):
        cells[7]=load(path+'7.png',vivid=1.16,contrast=1.14,blue=1.37)
    if os.path.exists(path+'construction.png') and os.path.getmtime(path+'construction.png')>os.path.getmtime(path+'6.png'):
        cells[7],cells[8]=np.split(load(path+'construction.png',vivid=1.16,contrast=1.14,blue=1.37),2,axis=1)
    y,x=np.mgrid[:H*4,:W*4]/4
    y-=Y
    x-=X
    rng=np.random.default_rng(52)
    fine=rng.normal(size=x.shape)
    def noise(n):
        return rng.normal(size=(H*4//n+1,W*4//n+1)).repeat(n,0).repeat(n,1)[:H*4,:W*4]
    grain=noise(3)*.6+noise(7)*.35+noise(17)*.28
    radius=np.hypot((x-3)/59,(y-39)/35)
    dirt=np.clip((1-radius+.056*grain+.031*fine)*5,0,.88)
    color=np.clip([44,93,145]+(grain*16+fine*9+np.sin(.4*x+.6*y)*5)[...,None],0,255)
    for k,c in cells.items():
        c[(abs(x)>74)|(y>83)|(y< -94)]=0
        if 11<=k<=18:
            c[(y>21)|((y>-42)&(y< -17))]=0
        else:
            # The shadow catcher outputs translucent black. Lower its density
            # before combining it with dirt and omit it from the placement ghost.
            shadow=(c[...,3]<250)&(c[...,:3].max(-1)<12)
            c[shadow,:4]=np.rint(c[shadow,:4]*.52)
    ghost=cells[9].copy()
    for k in (9,19):
        c=cells[k]
        a=dirt*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+color*a[...,None]).clip(0,255)
        c[...,3]=np.rint(c[...,3]+255*a)
    # Uniform half-opacity preview with the deployed flag and no soil.
    a=cells[14][...,3:4]/255
    ghost[...,:4]=np.rint(cells[14][...,:4]+ghost[...,:4]*(1-a)).clip(0,255)
    ghost[...,4]=np.where(a[...,0]>.5,cells[14][...,4],ghost[...,4])
    ghost[ghost[...,3]<150]=0
    ghost[...,:4]=np.rint(ghost[...,:4]*.5)
    cells[10]=ghost
    p=Pack()
    # Pack.add expects an indirect lookup. Give the direct sequence a virtual slot.
    read=p.L.u
    p.L.u=lambda o:B if o==-1 else read(o)
    assert {i for i in range(1040,1360,4) if B+i in L.ptr}==set(tables)-{0}
    for t,seq in tables.items():
        ptr=L.u(B+t) if t else B
        assert ptr+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            assert frame(t,f)[3]==frame(*keys[k])[3]
            p.add(name,52,t or -1-B,0,f,cells[k],0,0,(W,H),(X,Y))
    assert len(p.found)==20
    p.save(name)

def revise():
    # Keep the original crop rectangles, atlas offsets and all other payloads.
    filename=K.R+'bin/HD/outpost.hds'
    old=open(filename,'rb').read()
    assert struct.unpack_from('<4sIII',old)==(b'KHDS',1,4,20)
    new=bytearray(old)
    sheet=load(path+'construction.png',vivid=1.16,contrast=1.14,blue=1.37)
    assert sheet.shape==(4*H,8*W,5)
    spans=[]
    for k,c in enumerate(np.split(sheet,2,axis=1),7):
        ox,oy,_,im=frame(*keys[k])
        assert frame(1232+4*(k-6),0)[3]==im
        w,h,v=K.raw_hash(L,im)
        key=(v,w,h,L.u(im+4)&1)
        records=struct.iter_unpack('<4I4iI',old[20:740])
        (record,)=[r for r in records if r[:4]==key]
        dx,dy,cw,ch,o=record[4:]
        x,y=dx+4*(X-ox),dy+4*(Y-oy)
        shadow=(c[...,3]<250)&(c[...,:3].max(-1)<12)
        c[shadow,:4]=np.rint(c[shadow,:4]*.52)
        outside=c[...,3].copy()
        outside[y:y+ch,x:x+cw]=0
        print('outside crop max alpha',k,outside.max())
        assert outside.max()<135
        crop=c[y:y+ch,x:x+cw]
        end=o+5*cw*ch
        new[o:end]=crop[...,:4].tobytes()+crop[...,4].tobytes()
        spans.append((o,end))
    (a,b),(c,d)=spans
    assert old[:a]==new[:a] and old[b:c]==new[b:c] and old[d:]==new[d:]
    with open(filename,'wb') as out:
        out.write(new)
    assert open(filename,'rb').read()==new
    print('Verified unchanged directory and 18 other payloads')

def check():
    data=open(K.R+'bin/HD/outpost.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,20)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=x,y,px,mask
    def read(k):
        ox,oy,a,im=frame(*keys[k])
        w,h,v=K.raw_hash(L,im)
        x,y,px,mask=records[v,w,h,L.u(im+4)&1]
        return x-4*ox,y-4*oy,px,mask
    def bounds(mask):
        y,x=np.where(mask)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
    for k,key in enumerate(keys):
        ox,oy,a,_=frame(*key)
        orig=bounds((a>0)&(a<178)&~np.isin(a,[152,153]))-[ox,oy,ox,oy]
        x,y,px,mask=read(k)
        hd=(bounds(px[...,3]>(114 if k==10 else 240))+[x,y,x,y])/4
        print('DIFF' if max(abs(hd-orig))>2 else 'ok',k,orig,hd,'team',np.count_nonzero(mask>128))
    sand=(209,170,114)
    def tile(ids,old=False,red=False):
        pic=np.full((H*4,W*4,3),sand,np.uint8)
        for k in ids:
            if old:
                ox,oy,a,_=frame(*keys[k])
                y,x=(Y-oy)*4,(X-ox)*4
                idx=a.repeat(4,0).repeat(4,1)
                pic[y:y+len(idx),x:x+idx.shape[1]][idx>0]=pal[idx[idx>0]]
            else:
                x,y,px,mask=read(k)
                x+=X*4
                y+=Y*4
                dst=pic[y:y+len(px),x:x+px.shape[1]]
                rgb=px[...,2::-1].astype(np.int32)
                alpha=px[...,3:]
                if red:
                    light=rgb@[2,3,1]
                    target=np.minimum(alpha,light[...,None]*pal[26]//(pal[10]@[2,3,1]))
                    rgb+=np.trunc((target-rgb)*mask[...,None]/255).astype(np.int32)
                dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
        return pic
    result=np.full((1596,1596,3),sand,np.uint8)
    def pair(k,x,y,left,top,w,h):
        for old in (True,False):
            src=tile([k],old)[4*(Y+top):4*(Y+top+h),4*(X+left):4*(X+left+w)]
            result[y:y+2*h,x:x+2*w]=src.reshape(2*h,2,2*w,2,3).mean((1,3))
            x+=w*2
    for i in range(6):pair(i,i%3*532,i//3*132,-68,-15,133,66)
    for i in range(3):
        pair(6+i,i*532,264,-60,-48,133,118)
        if i and os.path.exists(fxfile):
            for line in open(fxfile):
                kind,u,v,stage=line.split()
                if int(stage)!=i:continue
                x=i*532+266+round(2*(float(u)+60))
                y=264+round(2*(float(v)+48))
                for r,t,color in [(6,1,(25,20,17)),(5,0,(255,234,36) if kind=='lamp' else (35,255,255))]:
                    result[y-t:y+t+1,x-r:x+r+1]=color
                    result[y-r:y+r+1,x-t:x+t+1]=color
        pair([9,19,10][i],i*532,500,-61,-93,133,172)
    for i in range(8):
        for j in range(2):
            src=tile([11+i],j==0)[20:480,120:520].astype(float)
            # Area resampling from five pixels to two.
            def reduce(a):
                a=a.reshape(len(a)//5,5,*a.shape[1:])
                return np.stack([.4*(a[:,0]+a[:,1])+.2*a[:,2],.4*(a[:,3]+a[:,4])+.2*a[:,2]],1).reshape(-1,*a.shape[2:])
            x,y=4+i%2*326+j*160,848+i//2*186
            result[y:y+184,x:x+160]=reduce(reduce(src).swapaxes(0,1)).swapaxes(0,1)
    for j in range(2):
        result[860:1596,660+j*468:1128+j*468]=tile([9,14],red=bool(j))[:,100:568]
    png(path+'check.png',result)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',path+'check.png','--out',D+'check.jpg'],check=True)

if step in ('pack','repack'):
    pack()
    check()

if step in ('revise','construction'):
    revise()
    check()
