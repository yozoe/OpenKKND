"""Evolved menagerie. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'menagerie'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[42]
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


# Construction lookup 428 uses consecutive slots, the others use slot eight.
# 428 frames 0..9 repeat the foundation, 432:0 walls, 436:0 first two posts.
# 396:0 complete, 332:0 damaged, 524:0 placement. No overlay in this MOBD.
TABLES = {428:10,432:1,436:1,396:1,332:1,524:1}
if STEP=='reference':
    pic=np.full((312,420,3),172,np.uint8)
    for i,(t,n) in enumerate(TABLES.items()):
        x,y=140*(i%3),156*(i//3)
        original(pic,x+70,y+72,t,0)
        label=str(t)+'/0'+('-9' if n>1 else '')
        for j,d in enumerate(label):
            bits=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,4772,448]['0123456789/-'.index(d)]
            for k in range(15):
                if bits&(16384>>k):pic[y+3+k//3,x+4+j*4+k%3]=20
    K.png(DESIGN+'original.png',2520,1872,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()
from common import *
from vehicles import place
from hdpack import Pack, load
from math import sin,cos,pi
V=Vector
CW,CH,AX,AY=160,164,80,74
PATH=os.path.join(OUT,NAME+'_')
FX=[]
def build(k):
    broken=k==4
    rng=np.random.default_rng(42)
    u=rng.uniform
    blue=material('glaze',(.012,.106,.451),.68,0,.39,19,.26)
    rim=material('lapis',(.022,.155,.55),.7,0,.35,16,.2)
    shale=material('slate',(.079,.073,.071),.84,0,.65,14,.31)
    grey=material('pavers',(.107,.099,.094),.84,0,.54,16,.32)
    char=material('charcoal',(.021,.014,.011))
    bark=material('bark',(.074,.04,.024),.89,0,.76,14,.32)
    pole=material('oak',(.219,.092,.026),.81,0,.7,15,.28)
    cord=material('hemp',(.37,.207,.078),.92)
    ivory=material('skull',(.355,.31,.252),.78,0,.32,18,.16)
    teeth=material('fang',(.45,.39,.31))
    iron=material('iron',(.084,.079,.074),.6,.55)
    rust=material('oxide',(.198,.068,.022),.77,.22)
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

    def pt(x,y,z=0):
        return V((x,-y/SE,z))
    def effect(p,kind='weld'):
        FX.append((kind,p.x,-p.y*SE-p.z*CE,k))
    def rock(p,r,m,n=10):
        loft([[p+V((r[0]*cos(a)*sin(t),r[1]*sin(a)*sin(t),-r[2]*cos(t)))
               for a in (2*pi*j/n for j in range(n))]
              for t in (.16,.72,1.32,1.92,2.45,2.98)],m,0)

    # Parallel courses of split basalt and the same weathered deck extended down the slope.
    def floor(x,y,z):
        return pt(-23+x-.525*y,-6+x*.323+.61*y,z)
    def slab(x,y,w,d,z,m):
        ps=[floor(x+i,y+j,0) for i,j in ((0,d),(w,d),(w,0),(0,0))]
        loft([ps,[p+V((0,0,z)) for p in ps]],m,.32)
    for j in range(7):
        for i in range(5):
            slab(i*11.8,j*5.6,11.79,5.59,u(1.2,1.65),grey if u()<.35 else shale)
    if k>=3:
        for j in range(13):
            y=10+j*4.55
            h=min(3.1,1+(12-j)*.26)
            slab(.6,y,34.1,4.53,h,char if broken and j==4 else shale)
            for x in (2,33):
                p=floor(x,y+2,h)
                tube(p,p+V((0,0,.39)),.59,iron,6)
            for i in range(6):
                x=u(3,26)
                tube(floor(x,y+i*.66+.5,h),floor(x+u(1,7),y+i*.66+.7,h),u(.06,.17),grey if i%3 else bark,5,0)
        if broken:
            for i in range(34):
                x,y=u(12,21),u(24,33)
                rock(floor(x,y,3.09),(u(.55,2.3),u(.45,1.54),.24),char if i%4 else rust,6)

    # Polygonal curtain wall. Outline points are surveyed at the foot of the wall.
    rng=np.random.default_rng(77)
    u=rng.uniform
    left=[(-44,28),(-45,11),(-31,-3),(-5,-10)]
    right=[(35,3),(37,18),(18,34),(-4,41)]
    if k>=3:
        prism([tuple(pt(x,y)[:2]) for x,y in reversed(left+right)],0,1,shale)
    def wall(a,b,n,high=False):
        a,b=pt(*a),pt(*b)
        d=(b-a)/n
        normal=V((d.y,-d.x,0)).normalized()
        z=V((0,0,1))
        for i in range(n):
            h=(33+(5 if i%3!=1 else 0)) if high else 16
            h+=u(-.7,.7)
            if broken and high and i in (3,4,5):h-=12
            mid=a+d*(i+.5)
            for row in range(3 if high else 2):
                dz=h/(3 if high else 2)
                base=mid+z*dz*row
                r=3 if high else 2.87
                loft([[base+d*(s*.5)+normal*(r*t)+z*j for s,t in ((-1,1),(1,1),(1,-1),(-1,-1))]
                      for j in (0,dz)],blue if row<1 or i%4 else rim,.59)
            for j in range(5):
                p=mid+d*u(-.46,.46)+z*(h-.27)+normal*u(-r,r)
                rock(p,(u(.27,.85),.49,.39),cord if j==0 else shale,5)
            if broken and i%2:
                p=mid+normal*3.02+z*h
                for j in range(6):
                    q=p+d*u(-.34,.34)-z*h/6
                    tube(p,q,u(.27,.56),char,6)
                    p=q
            if k in (1,2) and high and i==(2 if k==1 else 6):
                effect(mid+z*h)
            if k in (1,2) and not high and i==1 and a.x in (-45,37):
                effect(mid+z*h)
    wall(left[-1],(37,3),8,True)
    if k:
        for line in (left,right):
            for i in range(3):
                wall(line[i],line[i+1],3+i%2)
    if k>=2:
        for x,y in [(-46.7,14),(38.55,14)]:
            drum(0,8,3.53,iron,9,x,-y/SE)
            drum(8,9,3.32,rust,9,x,-y/SE)
    def ties(x,y,z,r):
        for j in range(3):
            drum(z+j*.87,z+j*.87+.83,r,cord,16,x,y)

    def skull(x,y,h,angle,size):
        nonlocal group
        group=Matrix.Translation(pt(x,y,h)) @ Matrix.Rotation(angle,4,'Z') @ Matrix.Scale(size,4)
        # Vault, broad zygomatic arches, nasal bridge and recessed sockets.
        rock(V((0,0,0)),(6.9,6.7,5.85),ivory,16)
        rock(V((0,-5,-.15)),(4.5,6,3.72),ivory,12)
        for s in (-1,1):
            rock(V((s*5.3,-2,-1)),(2.4,4,2.44),ivory)
            rock(V((s*4.31,-4.03,1.99)),(2.12,2.13,1.91),char)
            tube((s*2.85,-4.65,4.25),(s*6.36,-2.88,3.33),(.92,.6),ivory)
            rock(V((s*.94,-9.79,1.44)),(.72,1.27,.78),char)
            tube((s*4.6,-1,-3),(s*2.8,-9,-6.7),(1.56,.91),ivory)
            tube((s*3,-9,-6.7),(0,-9.7,-6.7),.91,ivory)
            p=V((s*3,-9,-1.2))
            for j,v in enumerate(((.45*s,-1.3,-3),(.16*s,-.24,-2.8),(-.42*s,1,-2.8))):
                q=p+V(v)
                tube(p,q,((1.32,1.12,.78)[j],(1.15,.8,.07)[j]),teeth)
                p=q
            for i in range(3):
                tube((s*(.3+i*.83),-10,-1),(s*(.3+i*.83),-10,-3.3),(.56,.23),teeth)
        group=Matrix.Identity(4)

    # Trunks and their paired horn pegs. The damaged pen loses its second crown.
    if k>=2:
        for i,(x,y,h,a,size) in enumerate([(-31,-3,63,-.59,.94),(-6,-11,68,-.33,.82),
                                             (-50.4,17,71,-1.17,1.08),(42,4,66,1.04,1.01)]):
            if i>=2 and k==2:continue
            snapped=broken and i==0
            if snapped:h=31
            drum(0,h,(5.65,3.43),bark,11,x,-y/SE)
            for j in range(10):
                v=V((cos(j*pi/5),sin(j*pi/5),0))
                tube(pt(x,y)+v*4.94,pt(x,y,h+u(-1,4))+v*2.8,(1.18,.87),bark if j%4 else iron,7)
            for z in (9,h-12):
                ties(x,-y/SE,z,6.08-z*.033)
            if snapped:continue
            for s in (-1,1):
                if i>=2 and s*x<0:continue
                p=pt(x,y,h-(27 if i>=2 else 18))
                q=p+V((s*9,-2,3))
                tube(p,q,(2.55,1.51),ivory)
                tube(q,q+V((s*(10.5 if i==0 and s<0 else 4),-2,-8 if broken else 4)),(1.52,.05),teeth)
            skull(x,y,h,a,size)
    if k>=3:
        for i in range(21):
            z=2.95+1.9*(i//4)
            y=-6+2.1*(i%4)
            tube(pt(-22+u(-3,3),y,z),pt(6+u(-3,3),y+u(-3,4),z+u(0,3)),u(.75,1.33),pole if i%3 else bark,8)
        for x in (-16,-3):
            for j in range(2):
                p=pt(x+j,-8,14)
                q=pt(x+j,2,14)
                tube(p,q,.62,cord)
                tube(q,pt(x+j+2,3,2),.61,cord)
    if k in (1,2):
        x=6 if k==1 else 16
        for dx in (-8,8):
            for y in (2,9):
                tube(pt(x+dx,y),pt(x+dx+.64,y,24),(1.24,.88),pole,8)
                ties(x+dx+.5,-y/SE,15,1.41)
        for j in range(4):
            box(x,-(2+j*2.3)/SE,16,20,2.78,1.25,pole)
        tube(pt(x-8,9,2),pt(x+8,9,16),.91,ivory)
        tube(pt(x+8,9,2),pt(x-8,9,16),.92,pole)
        if k==1:
            tube(pt(x-8,3),pt(x-9,3,43),1.47,bark)
            tube(pt(x-8,3,29),pt(-15,5,40),1,pole)
            tube(pt(2,3,41),pt(-19,5,41),1.31,pole)
            ties(-3,-3/SE,40,2)
            tube(pt(-17,5,42),pt(-17,5,18),.51,cord)
            rock(pt(-17,5,15),(3.8,3.3,3.4),grey,7)
            for s in (-1,1):
                tube(pt(-17,5,21),pt(-17+s*3,7,13),.45,cord)
        x,y=-33,20
        tube(pt(x,y),pt(x,y,26),1.17,bark)
        ties(x,-y/SE,21,1.56)
        drum(25,26,2,iron,12,x,-y/SE)
        drum(29,30,3.17,iron,12,x,-y/SE)
        drum(30,30.1,2.59,char,12,x,-y/SE)
        for j in range(8):
            d=V((cos(j*pi/4),sin(j*pi/4),0))
            tube(pt(x,y,25)+d*1.62,pt(x,y,30)+d*3,.47,rust)
        effect(pt(x,y,30),'fire')
    for (mat,b),(verts,faces) in pieces.items():
        obj=mesh_object(mat.name,verts,faces,mat,False)
        if b:
            mod=obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    for i in range(5):
        place(lambda:build(i),[(0,ground(CW*i+AX,AY))])
    mesh_object('sand',[(-20,-40,0),(110,-40,0),(110,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    preview=STEP=='preview'
    camera(sc,5*CW,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 18,transparent=True)
    if not preview:
        with open(K.R+'bin/HD/menagerie.fx','w') as out:
            for kind,x,y,k in FX:print(kind,round(x,2),round(y,2),k,file=out)
    sys.exit()

def bounds(mask,ox,oy,scale):
    j,i=np.where(mask)
    return np.array([i.min()-ox,j.min()-oy,i.max()+1-ox,j.max()+1-oy])/scale

def pack():
    sheet=load(PATH+'render.png',vivid=1.15,contrast=1.15,blue=1.55)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(583)
    grain=rng.normal(size=x.shape)
    grit=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    radius=np.hypot((x+2)/66,(y-29)/47)
    earth=np.clip((1-radius+.041*grit+.026*grain)*4.1,0,.97)
    soil=np.clip(np.array([41,87,142])+(grain*9+grit*8+6*np.sin(.34*x+.19*y))[...,None],0,255)
    fade=np.clip(np.minimum.reduce([x+73,73-x,y+68,84-y])/4,0,1)
    p=Pack()
    for k,(t,n) in enumerate(TABLES.items()):
        col=3 if k==5 else k
        c=sheet[:,col*CW*4:(col+1)*CW*4].copy()
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        # Exclude shadow catcher and windblown soil before measuring the solid silhouette.
        ox,oy,a,_=frame(t,0)
        b=bounds((a>0)&(a<190)&(a!=188)&(a!=152),ox,oy,1)
        hd=bounds(c[...,3]>240,AX*4,AY*4,4)
        print(t,'bounds',b,hd,'delta',hd-b,'CHECK' if max(abs(hd-b))>2 else '')
        # Fade the shadow beyond the right-hand foot. Keep opaque geometry intact.
        shadow=(c[...,3]<245)&(y>-10)
        c[shadow,:4]=np.rint(c[shadow,:4]*np.clip((55-x[shadow])/9,0,1)[:,None])
        if k in (3,4):
            alpha=earth*fade*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*alpha[...,None])
            c[...,3]=np.rint(c[...,3]+255*alpha)
        if k==5:
            c[c[...,3]<240]=0
            c[...,:4]=np.rint(c[...,:4]*.5)
        assert L.u(BASE+t)+4+4*n not in L.ptr
        for f in range(n):
            p.add(NAME,42,t,k if k<3 else 8,f,c,0,0,(CW,CH),(AX,AY))
    images={L.u(o+8) for o,kind in L.h.items()
            if kind==b'TRPS' and BASE<=o<L.tab('MOBD')[43]}
    assert p.mine==images and len(p.found)==6
    p.save(NAME)

def check():
    import subprocess
    buf=open(K.R+'bin/HD/menagerie.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',buf)
    assert (magic,version,scale,count)==(b'KHDS',1,4,6)
    fx=[line.split() for line in open(K.R+'bin/HD/menagerie.fx')]
    tiles=[]
    def tile(t,k,old=False,red=False):
        canvas=np.full((CH,CW,3),(211,175,119),np.uint8)
        if old:original(canvas,AX,AY,t,0)
        canvas=canvas.repeat(4,0).repeat(4,1)
        if not old:
            ox,oy,_,im=frame(t,0)
            w,h,v=K.raw_hash(L,im)
            for i in range(count):
                a,b,c,m,x,y,W,H,o=struct.unpack_from('<4I4iI',buf,20+36*i)
                if (a,b,c,m)==(v,w,h,L.u(im+4)&1):break
            else:raise ValueError(t)
            px=np.frombuffer(buf,np.uint8,W*H*4,o).reshape(H,W,4).astype(int)
            mask=np.frombuffer(buf,np.uint8,W*H,o+W*H*4).reshape(H,W,1)
            rgb=px[...,2::-1].copy()
            if red:
                light=(rgb@[2,3,1])[...,None]
                painted=np.array([team>>16,team>>8&255,team&255])@[2,3,1]
                target=np.minimum(px[...,3:],PAL[26]*light//painted)
                rgb+=np.trunc((target-rgb)*mask/255).astype(int)
            x+=(AX-ox)*4
            y+=(AY-oy)*4
            dst=canvas[y:y+H,x:x+W]
            dst[:]=np.rint(rgb+dst*(1-px[...,3:]/255)).clip(0,255)
            for kind,x,y,stage in fx:
                if k!=int(stage):continue
                x,y=round((AX+float(x))*4),round((AY+float(y))*4)
                color=(255,62,0) if kind=='fire' else (255,244,32)
                canvas[y-2:y+2,x-9:x+9]=canvas[y-9:y+9,x-2:x+2]=color
        return canvas[16:624,16:624]
    for k,t in enumerate(TABLES):
        tiles.extend([tile(t,k,True),tile(t,k)])
    for red in (False,True):
        tiles.extend([tile(396,3,red=red),tile(332,4,red=red)])
    pic=np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,16,4)])
    K.png(PATH+'check.png',pic.shape[1],len(pic),pic.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
