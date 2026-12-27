"""Evolved beast enclosure. Run reference with Python, preview/ghost/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'beast_enclosure'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[3]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# Direct construction slots 452 (ten holds), 456, 460. Lookup slot 8 for the rest.
TABLES={420:[0],356:[1],548:[2],452:[3]*10,456:[4],460:[5],292:[6,7,8,9]}
ROWS=[(t,f) for t,seq in TABLES.items() for f in range(len(seq)) if not f or t!=452]
if STEP=='reference':
    pic=np.full((2*744+462,3*1032,3),174,np.uint8)
    for i,(t,f) in enumerate(ROWS):
        x,y=(i%3*1032,i//3*744) if i<6 else ((i-6)*770,1488)
        ox,oy,a,im=frame(t,f)
        print(t,f,ox,oy,sorted(zip(*np.unique(a,return_counts=True)),key=lambda v:-int(v[1]))[:5])
        b=PAL[a].copy()
        b[a==0]=174
        pic[y+34:y+34+len(a)*6,x+12:x+12+a.shape[1]*6]=b.repeat(6,0).repeat(6,1)
        for j,c in enumerate(str(t)+'/'+('0-9' if t==452 else str(f))):
            code=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,5284,448]['0123456789/-'.index(c)]
            for n in range(15):
                if code&(1<<(14-n)):
                    u,v=x+12+j*20+n%3*5,y+4+n//3*5
                    pic[v:v+5,u:u+5]=26
    K.png(DESIGN+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi,radians

CW,CH,AX,AY=204,144,98,49
PATH=os.path.join(OUT,NAME+'_')
V=Vector
effects=[]

def build(k,col):
    full=k<2
    broken=k==1
    rng=np.random.default_rng(142)
    def mat(name,r,g,b,scale=8):
        return material(name,(r,g,b),var=.48,scale=scale,bump=.24)
    stone=mat('basalt',.108,.091,.084)
    slate=mat('slate',.146,.129,.115)
    wood=mat('cedar',.124,.056,.025)
    bark=mat('bark',.079,.038,.021)
    rope=mat('hemp',.315,.16,.064)
    bone=mat('rib',.255,.221,.175)
    ivory=mat('skull',.398,.352,.285)
    blue=mat('hide',.017,.109,.43,17)
    seam=mat('patch',.026,.158,.56,15)
    clay=mat('clay',.418,.109,.036,25)
    lip=mat('ochre',.49,.137,.043,28)
    dark=mat('char',.014,.008,.005)
    dark.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.04
    iron=mat('iron',.065,.052,.042)
    def at(x,y,angle=0):
        return Matrix.Translation((x,-y/SE,0)) @ Matrix.Rotation(radians(angle),4,'Z')
    group=at(0,0)
    def fx(kind,p):
        x,y,z=group @ V(p)
        effects.append((kind,x-80,-y*SE-z*CE-37,k-3))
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

    def path(points,r,m):
        for a,c in zip(points,points[1:]):
            tube(a,c,r,m,9,0)

    def oval(p,size,m,angle=0):
        rot=Matrix.Rotation(radians(angle),3,'X')
        loft([[V(p)+rot @ V((size[0]*cos(a)*cos(t),size[1]*sin(a)*cos(t),size[2]*sin(t)))
               for a in np.arange(16)*pi/8] for t in np.linspace(-1.55,1.55,10)],m,-1)

    def lash(x,y,z,r):
        for i in range(3):
            tube((x,y,z+i*.59),(x,y,z+i*.59+.53),r+.08*(i%2),rope,12,.12)

    def finish():
        shift=ground(col*CW+AX-80,AY-37)
        for (m,b),(v,f) in pieces.items():
            ob=mesh_object(m.name,v,f,m,b<0)
            ob.location=shift
            if b>0:
                mod=ob.modifiers.new('edge','BEVEL')
                mod.width,mod.segments,mod.harden_normals=b*PX,2,True

    if k>=6:
        # Separate animal pass. The four poses share the same planted feet.
        shell=material('chitin',(.005,.052,.201),.31,.3)
        glint=material('carapace',(.011,.19,.49),.34,.22)
        group=at(124,49,-34)
        f=k-6
        for s in (-1,1):
            for j in range(4):
                y=j*3-5
                a=(s*4,y,6)
                b=(s*(10+sin(j)),y*1.6,9)
                c=(s*(14+sin(j)),y*2,4)
                tube(a,b,(1.65,1.1),shell)
                tube(b,c,(1.35,.89),glint)
                tube(c,(c[0]+s,c[1]-1,0),(.95,.16),shell)
            lift=[0,2,5,3][f] if s<0 else [1,3,0,-1][f]
            p=(s*10,-12,7+lift)
            tube((s*3,-5,6),p,1.9,shell)
            oval(p,(3.5,5,2.8),glint)
            for side in (-1,1):
                a=(p[0]+side*2,-14,p[2])
                b=(p[0]+side*(3+lift*.22),-18,p[2]+lift*.4)
                tube(a,b,(1.6,1),shell)
                tube(b,(p[0]+side*1.2,-21,p[2]+lift), (1,.15),glint)
        oval((0,0,6),(7,11,5),shell)
        for j in range(6):
            oval((0,j*3-7,8),(7.4-j*.55,3,4-j*.32),shell if j else glint)
        for s in (-1,1):
            oval((s*2,-9.6,10),(.7,.8,.55),lip)
        sway=[0,-2,-1,2][f]
        pts=[(0,7,7),(1,12,10),(2,16,15),(3,18,21),(3+sway,18,27),
             (2+sway,16,31),(sway,12,33),(-1+sway,8,32)]
        for j,(a,c) in enumerate(zip(pts,pts[1:])):
            tube(a,c,(2.4,2),shell)
            oval(c,(2.6,2.7,2.8),glint if j in (2,3) else shell)
        tube(pts[-1],(sway-2,5,27),(1.85,.1),glint)
        finish()
        return

    # Fence coordinates are feet on the ground plane in the original image.
    for x,y,u,v,n,side in [(52,23,111,23,15,0),(42,25,18,63,12,-1),
                            (121,25,153,55,12,1),(152,58,108,91,16,2),
                            (111,24,85,54,10,3)]:
        if side==3 and k in (3,4): continue
        for j in range(n):
            t=(j+.5)/n
            group=at(x+(u-x)*t,y+(v-y)*t)
            h=rng.uniform(10,13) if side<2 else rng.uniform(8,11)
            tube((0,0,0),(0,0,h),(2.05,1.7),[wood,bark][j%2],8,.14)
            lash(0,0,h-3,1.93)
            length=(18 if j%7 in (0,1,6) else 11) if side==0 else (14 if side<2 else 5)
            dx=side if side<2 else .16
            a=(0,0,h-.5)
            for i in range(4):
                q=(i+1)/4
                b=(dx*5*q*q,1.6*q*q,h+length*(1-(1-q)**1.65))
                tube(a,b,(1.62-.37*i,1.25-.37*i),bone,10,0)
                a=b
    if k!=3:
        for x,y in [(46,21),(117,22),(155.3,55)]:
            group=at(x,y)
            for i in range(4):
                tube((0,0,5*i),(0,0,5*i+4.97),6.7,stone if i%2 else slate,9,.46)
            if k==4 and x!=46: fx('weld',(0,-2,20))
    # Hemisphere, bone ribs and hide with stitched radial seams.
    group=at(77,68,-18)
    def dome(a,t,r=1):
        return (26*r*cos(a)*cos(t),25*r*sin(a)*cos(t),31*r*sin(t))
    if k!=3:
        if k!=4:
            loft([[dome(a,t) for a in np.arange(48)*pi/24] for t in np.linspace(0,1.56,17)],blue,-1)
        for j in range(16):
            a=pi*j/8
            if j%2 and k==4: continue
            path([dome(a,t,1.009) for t in np.linspace(0,1.57,15)],.99 if not j%2 else .27,bone if not j%2 else bark)
            if j%2:
                for t in np.arange(.1,1.35,.105):
                    path([dome(a+d,t+d*.7,1.016) for d in (-.04,.04)],.19,rope)
        oval((0,0,31),(3,3,1.3),rope)
    # Hollow entrance, tilted just like both front bastions.
    group=at(54,88,-18)
    def arch(a,y,r=1):
        return (16.6*r*cos(a),y,24*r*sin(a))
    for y in (0,8,16,24):
        path([arch(a,y,1.02) for a in np.linspace(0,pi,23)],1 if y==0 else .78,bone)
    if k!=3:
        for j in range(12):
            if broken and j in (4,8): continue
            a=j*pi/12
            loft([[arch(t,y,r) for t,r in [(a,.94),(a+pi/12,.94),(a+pi/12,1),(a,1)]]
                  for y in (0,31)],blue if j%3 else seam,.09)
            if j%3==0:
                path([arch(a,y,1.01) for y in (0,28)],.34,bark)
                for y in range(2,26,2):
                    path([arch(a+d,y+d*8,1.022) for d in (-.043,.043)],.22,bone)
        mesh([arch(t,6,.99) for t in np.linspace(0,pi,25)],[tuple(range(25))],dark,0)
        box(0,3,.05,32,6,.2,dark)
    if k not in (3,4):
        # Coiled clay hive, with individual rolled lips and impact craters.
        group=at(62,37.2)
        hscale=.59 if k==5 else 1
        rings=[(0,22),(12,22.8),(22,21.2),(31,17.8),(39,13.1),(46,8.4),(50,2.6)]
        for j,((z,r),(h,s)) in enumerate(zip(rings,rings[1:])):
            loft([[(rad*cos(a),rad*sin(a),t*hscale) for a in np.arange(48)*pi/24]
                  for rad,t in [(r-.6,z),(r+.12,z+.87),(r+.08,z+2),(s,h-.65),(s-.6,h)]],
                 clay if j%2==0 else lip,-1)
        if broken:
            for x,y,z,r in [(-9,-16,33,2.7),(1,-16,35,3.8),(6,-19,26,4.4),(-13,-17,23,2)]:
                oval((x,y,z),(r,2.5,r),bark)
                oval((x,y-1,z+.5),(r*.73,2.3,r*.74),dark)
                path([(x,y-2,z),(x-3,y-3,z-4),(x-2,y-4,z-6),(x-4,y-5,z-9)],.54,dark)
        # Split masonry and flanking buttresses.
        for x,y,s in [(14,69,1),(98,95,-1)]:
            group=at(x,y,-18)
            if k==5 and s==1:
                group=group @ Matrix.Translation((10,0,0)) @ Matrix.Diagonal((.77,1,1,1)) @ Matrix.Translation((-10,0,0))
            for j in range(5):
                cut=2.6 if j%2 else -1.7
                for a,b in [(-10,cut),(cut,10)]:
                    box((a+b)/2,0,j*6.5,b-a-.05,13,6.48,stone if (a+j)%3 else slate,.58)
                    for l in range(4):
                        u=rng.uniform(a+.6,b-.6)
                        oval((u,-6.43,j*6.5+rng.uniform(.6,5.9)),(.47,.14,.3),slate if l%2 else iron)
                box(s*(15-j*.7),0,j*5.6,10-j*1.5,10,5.54,stone,.48)
            if k==5:
                fx('weld',(3,-4,32.5) if s==1 else (-4,-6.5,21))
            else:
                for i in (-1,1):
                    for a,c in [((i*10,-6,0),(i*10,-6,34)),((i*10,-8,33),(i*10,8,33)),
                                ((-12,i*6,33),(12,i*6,33))]:
                        tube(a,c,.95,bone)
                    for z in (3,30.7,33):
                        lash(i*10,-6,z,1.44)
                    oval((i*10,6,33),(1.8,1.6,1.6),bone)
            if broken:
                path([(s*a,-6.56,b) for a,b in [(-5,28),(-2,23),(-4,19),(2,14),(1,9),(7,3)]],.66,dark)
                path([(2,-6.6,14),(6,-6.6,16),(9,-6.6,21)],.47,dark)
        for x,y in [(46,71),(80,82)]:
            group=at(x,y,-32)
            for j in range(5):
                box(0,0,j*6,8,8,6,stone,.56)
            for z in (19,27): lash(0,0,z,5.35)
            oval((0,0,35),(5.4,7,6.7),ivory,32)
            tube((0,-3,35),(0,-14,29),(4.32,1.7),ivory)
            for s in (-1,1):
                oval((s*4.17,-3.4,36.7),(1.58,2.7,2.84),dark,30)
                oval((s*1.47,-12.9,30),(.62,1.36,1),bark,32)
                for j in range(4):
                    a=(s*(3.4-j*.37),-4-j*1.65,31-j*.75)
                    tube(a,V(a)+V((0,-.6,-2.5)),(.77,.13),bone)
        if full:
            group=at(101,46,-32)
            box(0,0,2,15,21,5,blue)
            box(0,0,7,14,20,.56,seam)
            for s in (-1,1):
                for i in (-1,1):
                    drum(0,8,.86,wood,9,s*7,i*10)
                box(s*7,0,7,1,21,1.3,bone)
            for y in (-10,0,10):
                box(0,y,7.6,15,.81,.75,bone)
                if broken: oval((2,y*.64,7.5),(3,2.1,.6),dark)
    if k in (4,5):
        # Last scaffold is smaller. Braided rope hoist only in the middle stage.
        group=at(42,45,-16) if k==4 else at(120,66,-35)
        w=14 if k==4 else 8
        for i in (-1,1):
            for j in (-1,1):
                x,y=i*w,j*4
                tube((x-i,y,0),(x,y,20),(1.26,.92),wood,8)
                for z in (4,12,17): lash(x,y,z,1.47)
            tube((i*w,-4,4),(-i*w,-4,13),.64,bone)
            tube((i*w,-5,13),(i*w,5,13),.9,bark)
        for y in (-3,0,3):
            box(0,y,14,w*2+4,2.9,1.1,rope,.21)
        tube((-w,4,18),(w,4,18),.8,bone)
        if k==4:
            tube((7,3,0),(6,3,36),1.48,wood)
            tube((-12,3,33),(9,3,33),1.24,wood)
            tube((6,3,24),(-3,3,33),.98,bone)
            lash(6,3,32,1.96)
            tube((-10,2,32),(-10,4,32),2.22,iron)
            path([(-10,2,33),(-10,2,25)],.49,rope)
            box(-10,2,19,7,5,4,slate,.45)
            for i in (-1,1):
                path([(-10,2,26),(-10+3*i,-1,22),(-10+3*i,-1,19)],.47,rope)
            fx('weld',(-10,-1,22))
        group=at(111,73) if k==4 else at(31,60)
        drum(0,27,1.14,wood)
        for z in (3,23): lash(0,0,z,1.55)
        drum(26,27,2,iron)
        for a in np.arange(8)*pi/4:
            tube((1.6*cos(a),1.6*sin(a),27),(3*cos(a),3*sin(a),31),.38,iron)
        drum(29,30,2.9,iron)
        fx('fire',(0,0,31))
    finish()

if STEP in ('preview','render','ghost'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    stages=[0,4,5,6] if preview else [0,1,3,4,5,6,7,8,9]
    if STEP=='ghost': stages=[0]
    for col,k in enumerate(stages):
        build(k,col)
    w=CW*len(stages)
    if STEP!='ghost':
        mesh_object('ground',[(-20,-40,0),(w*PX+20,-40,0),(w*PX+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 9,transparent=True)
    if STEP=='render':
        with open(K.R+'bin/HD/'+NAME+'.fx','w') as out:
            for kind,x,y,s in effects:
                print(kind,round(x,2),round(y,2),s,file=out)
    sys.exit()

def bounds(mask,scale=4):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])/scale-[AX,AY,AX,AY]

def pack():
    sheet=load(PATH+'render.png',vivid=1.18,contrast=1.16,blue=1.5)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    cells=list(np.split(sheet,9,axis=1))
    cells.insert(2,load(PATH+'ghost.png',vivid=1.18,contrast=1.16,blue=1.5))
    # Hide shadow catcher noise along margins. Measure silhouettes before applying ground.
    for i,c in enumerate(cells):
        c[c[...,3]<10]=0
        if i<6:
            print('solid bounds',i,bounds(c[...,3]>220))
    ghost=cells[2]
    ghost[ghost[...,3]<20]=0
    grey=ghost[...,:3].mean(-1,keepdims=True)
    ghost[...,:3]=.61*ghost[...,:3]+.39*grey
    ghost[...,:4]=np.rint(ghost[...,:4]*.5)
    ghost[...,4]=ghost[...,4]*.65
    rng=np.random.default_rng(36)
    noise=rng.normal(size=x.shape)
    grain=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    # Fade outward from the polygon of the stockade, not the tops of the stakes.
    outline=[(-70,36),(-36,-17),(38,-17),(78,16),(25,62)]
    distance=np.minimum.reduce([((x-u)*(b-v)-(y-v)*(a-u))*-1/math.hypot(b-v,a-u)
                                for (u,v),(a,b) in zip(outline,outline[1:]+outline[:1])])
    alpha=np.clip((distance+15+1.5*grain+.8*noise)/15,0,1)
    alpha*=np.clip(np.minimum(85-abs(x-1),80-y)/7,0,1)
    soil=np.clip([46,92,145]+(noise*8+grain*8+6*np.sin(.51*x+.26*y))[...,None],0,255)
    for c in cells[:2]:
        a=alpha*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+a[...,None]*soil)
        c[...,3]=np.rint(c[...,3]+255*a)
    # DockPoint index 0 absent on the parent. Composite onto the identical opaque
    # pixels of the idle pass, avoiding double alpha on the soft outer fringe.
    for i,c in enumerate(cells[6:]):
        base=cells[0]
        window=(x>=17)&(x<67)&(y>=-20-(i==3))&(y<48)&(base[...,3]==255)
        c[(c[...,3]<50)&~window]=0
        a=1-c[window,3:4]/255
        c[window,:4]=np.rint(c[window,:4]+a*base[window,:4]).clip(0,255)
        c[window,4]=np.rint(c[window,4]*(1-a[:,0])+a[:,0]*base[window,4])
    assert ghost[...,3].max()==128
    assert all(c[...,4].max()==255 for i,c in enumerate(cells) if i not in (2,3))
    p=Pack()
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,i in enumerate(seq):
            p.add(NAME,3,t,8 if t not in (452,456,460) else 0,f,cells[i],0,0,(CW,CH),(AX,AY))
    assert len(p.found)==10
    p.save(NAME)

def check():
    import subprocess
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,v,s,n,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,s,n)==(b'KHDS',1,4,10)
    index={}
    for i in range(n):
        rec=struct.unpack_from('<4I4iI',data,20+i*36)
        index[rec[:4]]=rec[4:]
    seen=set()
    reported=set()
    sand=np.full((CH*4,CW*4,3),(211,175,119),np.uint8)
    def tile(i,old=False,red=False,base=None):
        t,f=ROWS[i]
        ox,oy,a,im=frame(t,f)
        canvas=sand.copy() if base is None else base.copy()
        x,y=(AX-ox)*4,(AY-oy)*4
        if old:
            a=a.repeat(4,0).repeat(4,1)
            dst=canvas[y:y+len(a),x:x+a.shape[1]]
            dst[a>0]=PAL[a[a>0]]
            return canvas
        ow,oh,v=K.raw_hash(L,im)
        key=v,ow,oh,L.u(im+4)&1
        seen.add(key)
        dx,dy,w,h,o=index[key]
        px=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w,1).astype(int)
        if base is None and key not in reported:
            reported.add(key)
            original=np.array([-ox,-oy,ow-ox,oh-oy])
            actual=bounds(px[...,3]>(88 if i==2 else 220))+[AX+dx/4-ox,AY+dy/4-oy]*2
            if i<2:
                # Use the identical model without dirt from the placement record.
                _,_,_,preview=frame(548,0)
                pw,ph,pv=K.raw_hash(L,preview)
                u,l,r,b,p=index[pv,pw,ph,0]
                actual=bounds(np.frombuffer(data,np.uint8,r*b*4,p).reshape(b,r,4)[...,3]>88)+[AX+u/4-80,AY+l/4-37]*2
                px0,py0,placement,_=frame(548,0)
                original=np.array([-px0,-py0,placement.shape[1]-px0,placement.shape[0]-py0])
            print(t,f,'bounds',actual,'delta',actual-original,'OUTLIER' if max(abs(actual-original))>2 else '')
        rgb=px[...,2::-1].astype(int)
        alpha=px[...,3:].astype(int)
        if red:
            light=rgb@[2,3,1]
            denom=(team>>16)*2+((team>>8)&255)*3+(team&255)
            target=np.minimum(alpha,light[...,None]*PAL[28]//denom)
            rgb+=np.trunc((target-rgb)*mask/255).astype(int)
        x+=dx
        y+=dy
        dst=canvas[y:y+h,x:x+w]
        dst[:]=np.clip(rgb+dst*(255-alpha)//255,0,255)
        if i in (4,5):
            for line in open(K.R+'bin/HD/'+NAME+'.fx'):
                kind,u,l,stage=line.split()
                if int(stage)!=i-3: continue
                a,b=round(4*(AX+float(u))),round(4*(AY+float(l)))
                color=(255,78,8) if kind=='fire' else (0,255,212)
                canvas[b-2:b+2,a-10:a+10]=color
                canvas[b-10:b+10,a-2:a+2]=color
        return canvas
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    rows=[np.hstack([half(tile(i,old)[12:540,8:808]) for i in (j,j+1) for old in (True,False)]) for j in (0,2,4)]
    rows.append(np.hstack([tile(i,old)[94:406,460:660] for i in range(6,10) for old in (True,False)]))
    rows.append(np.hstack([tile(6,red=r,base=tile(0,red=r))[36:532,8:808] for r in (False,True)]))
    assert seen==set(index)
    for i in range(6,10):
        # Every pose must also fit on top of the parent, using the same origin.
        combined=tile(i,base=tile(0))
        assert np.any(combined!=tile(0))
    a=np.vstack(rows)
    K.png(PATH+'check.png',a.shape[1],len(a),a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
