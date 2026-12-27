"""Survivors machine shop. Run reference with Python, preview/render/pack with queued Blender. Use construction to update stages 1 and 2."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'machine_shop'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[0x25]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]
# DockPoint 260+32, damage 324+32, idle 388+32, construction, placement 516+32.
TABLES = {420:[3],356:[4],452:[0]*10,456:[1],460:[2],548:[5],292:[6,7,8,9]}
FRAMES = [(t,f) for t,seq in TABLES.items() for f in range(len(seq)) if t!=452 or not f]

def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

if STEP=='reference':
    pic = np.full((5*126,2*136,3),164,np.uint8)
    font = ['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','11244','00000','00007']
    for n,(t,f) in enumerate(FRAMES):
        x,y=n%2*136,n//2*126
        ox,oy,a,im=frame(t,f)
        print(t,f,ox,oy,a.shape, np.bincount(a.ravel()).argsort()[-10:])
        dst=pic[y+6:y+6+len(a),x:x+a.shape[1]]
        dst[a>0]=PAL[a[a>0]]
        for i,c in enumerate(str(t)+'/'+('0-9' if t==452 else str(f))):
            for j,r in enumerate(font['0123456789/ -'.index(c)]):
                for k in range(3):
                    if int(r)&(4>>k): pic[y+j,x+4*i+k]=20
    K.png(DESIGN+'original.png',1632,3780,pic.repeat(6,0).repeat(6,1).tobytes())
    for i in range(0,5,2):
        a=pic[126*i:126*(i+2)]
        K.png(DESIGN+'view%d.png'%i,1088,len(a)*4,a.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi,sqrt
CW,CH,AX,AY=156,144,74,63
PATH=os.path.join(OUT,NAME+'_')
FX=K.R+'bin/HD/'+NAME+'.fx'
places=[]
V=Vector

def pack():
    sheet=load(PATH+'render.png',vivid=1.15,contrast=1.15,blue=1.42)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    # No checkerboard or dirt on the placement ghost.
    cells=np.split(sheet,10,axis=1)
    if STEP=='construction':
        # Replace only the two populated work sites in the existing render.
        sites=load(PATH+'construction.png',vivid=1.15,contrast=1.15,blue=1.42)
        for old,new in zip(cells[1:3],np.split(sites,2,axis=1)):
            # Preserve the original crop and fade only the outer cast shadow.
            yy,xx=np.nonzero(old[...,3]>6)
            u,v=x+AX,y+AY
            edge=np.minimum.reduce([4*u-xx.min(),xx.max()-4*u,4*v-yy.min(),yy.max()-4*v])
            weight=np.clip((edge-2)/18,0,1)[...,None]
            weight[new[...,3]>210]=1
            old[:]=np.rint(old*(1-weight)+new*weight)
    # Register both hubs together, in every pose, to the subpixel centre of the grilles.
    for rotor in cells[6:]:
        rotor[:]=np.roll(rotor,1,axis=1)
    ghost=cells[5]
    ghost[:]=cells[3]
    ghost[ghost[...,3]<200]=0
    ghost[:,:,:4]//=2
    blade=cells[6]
    mix=1-blade[...,3:4]/255
    ghost[...,:3]=np.rint(ghost[...,:3]*mix+blade[...,:3]*.5)
    ghost[...,4]=np.rint(ghost[...,4]*mix[...,0])
    ghost[:,:,:3]=np.round(ghost[:,:,:3]*(.36+.55*ghost[...,4:]/255)+
                            ghost[:,:,:3].mean(2,keepdims=True)*(.64-.55*ghost[...,4:]/255))
    rng=np.random.default_rng(37)
    noise=rng.normal(size=x.shape)
    r=((abs((x-2)/63))**3+(abs((y-14)/52))**3)**(1/3)
    fringe=.025*np.sin(x*.4+y*.7)+.03*np.sin(x*.22-y*.17)+.045*noise
    earth=np.clip((1.03-r+fringe)*4.6,0,1)*np.clip(np.minimum.reduce([x+61,69-x,70-y,y+48])/6,0,1)
    soil=np.array([48,92,143])*(1+.14*noise+.06*np.sin(x*.39+y*.3))[...,None]
    for c in cells[3:5]:
        a=earth*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+soil*a[...,None]).clip(0,255)
        c[...,3]=np.rint(c[...,3]+255*a)
    p=Pack()
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            p.add(NAME,37,t,8 if t not in (452,456,460) else (t-452)//4,f,sheet,k,0,(CW,CH),(AX,AY))
    if STEP=='construction':
        old=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
        assert len(p.found)==struct.unpack_from('<I',old,12)[0]==10
        for j,(key,(x,y,w,h,start,_)) in enumerate(p.found.items()):
            rec=struct.unpack_from('<4I4iI',old,20+36*j)
            assert rec[:4]==key and rec[4:6]==(x,y)
            off=rec[-1]
            same=rec[4:8]==(x,y,w,h) and old[off:off+w*h*5]==p.blob[start:start+w*h*5]
            print(FRAMES[j], 'unchanged' if same else 'changed')
            assert same or FRAMES[j][0] in (456,460)
    p.save(NAME)

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,10)
    records={}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*j)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=x,y,px,mask
    def bounds(a):
        y,x=np.nonzero(a)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
    def tile(t,f,old=False,red=False,overlay=None):
        a=np.full((134*4,148*4,3),(209,172,115),np.uint8)
        for table,i in ([(t,f)] if overlay is None else [(t,f),(292,overlay)]):
            ox,oy,q,im=frame(table,i)
            w,h,v=K.raw_hash(L,im)
            x,y,px,mask=records[v,w,h,L.u(im+4)&1]
            dx,dy=(70-ox)*4,(58-oy)*4
            if old:
                src=q.repeat(4,0).repeat(4,1)
                a[dy:dy+4*h,dx:dx+4*w][src>0]=PAL[src[src>0]]
                continue
            rgb=px[...,2::-1].astype(np.int32)
            alpha=px[...,3:].astype(np.int32)
            if overlay is None:
                solid=q>0
                if table in (420,356):
                    # Soil includes isolated palette 152 specks below the slab.
                    solid &= q<178
                    # Ignore single dirt pixels disconnected from the foundation.
                    adjacent=np.zeros_like(solid)
                    adjacent[1:] |= solid[:-1]
                    adjacent[:-1] |= solid[1:]
                    adjacent[:,1:] |= solid[:,:-1]
                    adjacent[:,:-1] |= solid[:,1:]
                    solid &= adjacent
                fg=alpha[...,0]>(95 if table==548 else 210)
                if table in (420,356):
                    fg &= ~((rgb[...,0]>1.32*rgb[...,1])&(rgb[...,1]>1.35*rgb[...,2]))
                diff=(bounds(fg)+[x,y,x,y])/4-bounds(solid)
                print(table,i,'bbox delta',diff,'**' if max(abs(diff))>2 else '')
            if red:
                light=rgb @ [2,3,1]
                target=np.minimum(alpha,light[...,None]*PAL[26]//(PAL[10]@[2,3,1]))
                rgb+=np.trunc((target-rgb)*mask[...,None]/255).astype(np.int32)
            dst=a[y+dy:y+dy+len(px),x+dx:x+dx+px.shape[1]]
            dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
        return a
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    pairs=[np.hstack([tile(t,f,True),tile(t,f)]) for t,f in FRAMES]
    with open(FX) as fx:
        for line in fx:
            kind,x,y,stage=line.split()
            a=pairs[FRAMES.index((452+4*int(stage),0))]
            u,v=round((218+float(x))*4),round((58+float(y))*4)
            for r,b,color in [(10,3,(24,17,12)),(8,1,(255,154,15) if kind=='lamp' else (45,245,255))]:
                a[v-b:v+b+1,u-r:u+r+1]=a[v-r:v+r+1,u-b:u+b+1]=color
    rows=[np.hstack([half(pairs[i]),half(pairs[i+1])]) for i in (0,2,4)]
    rows.extend([np.hstack([p[48:188,112:480] if j==0 else p[48:188,704:1072]
                            for p in pairs[i:i+2] for j in (0,1)]) for i in (6,8)])
    rows.append(np.hstack([tile(420,0,red=r,overlay=i)[0:516] for r,i in [(False,0),(True,2)]]))
    result=np.vstack([np.pad(a,((0,0),((1472-a.shape[1])//2,)*2,(0,0)),constant_values=45) for a in rows])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()

def build(k,col):
    broken=k==4
    stage=min(3,k)
    rng=np.random.default_rng(25)
    blue=material('cobalt',(.014,.105,.40),.52,.3,.45,10)
    edge=material('blue edge',(.033,.16,.54),.55,.32,.36,13)
    iron=material('cast iron',(.092,.086,.079),.64,.42,.52,11)
    steel=material('steel',(.245,.226,.208),.55,.51,.35,9)
    zinc=material('zinc',(.35,.333,.31),.49,.47,.24,13)
    slab=material('cement',(.078,.072,.068),.91,0,.41,30,.18)
    dark=material('soot',(.016,.013,.011))
    oil=material('lubricant',(.056,.044,.038),.42,.24)
    rust=material('rust',(.19,.067,.024),.77,.13,.62)
    red=material('crimson',(.48,.012,.006),.6,.19,.32)
    copper=material('copper',(.52,.232,.082),.49,.45)
    origin=Matrix.Translation((CW*col+AX,-AY/SE,0))
    local=Matrix(((.92,.56,0,1.5),(-.31/SE,.70/SE,0,-1/SE),(0,0,1,0),(0,0,0,1)))
    group=origin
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

    def finish():
        for (mat,b),(verts,faces) in pieces.items():
            ob=mesh_object(mat.name,verts,faces,mat,False)
            if b:
                mod=ob.modifiers.new('edge','BEVEL')
                mod.width,mod.segments,mod.harden_normals=b*PX,2,True

    # The two offset fans share the parent's origin. Wide paddle and thin counterweight.
    if k>=6:
        for dx,dy in [(0,0),(51,16)]:
            a=[-.34,-1.39,.77,.04][k-6]
            group=origin @ Matrix.Translation((-24+dx,(32.75-dy)/SE,0)) @ Matrix.Diagonal((1,.85,1,1)) @ Matrix.Rotation(a,4,'Z')
            loft([[(x,y,z) for y,z in [(-r,2),(0,1.1),(r,1),(r,2),(0,3),(-r,3.3)]]
                  for x,r in [(-14.6,.9),(-11.8,3.9),(-6,4.7),(-2,3),(0,1.5)]],copper,.22)
            tube((0,0,2),(15,0,2),(.95,.6),steel)
            box(11,0,1,6,3,1.9,iron)
            drum(1,4,3,iron)
            drum(4,5,2.35,copper)
            drum(5,5.5,1.1,zinc,6)
        finish()
        return

    # Trace the irregular foundation in screen coordinates at slab level.
    def floor(x,y,z=3):
        return (x,-(y+3*CE)/SE,z)
    outline=[(-58,40),(-58,37),(-48,27),(-57,14),(-56,9),(-50,4),(-54,-3),(-54,-5),
             (-25,-29),(-10,-31),(55,-11),(60,-6),(60,-2),(51,7),(56,11),(56,14),
             (43,24),(29,26),(21,34),(-8,39),(-17,49),(-25,53),(-30,53),(-55,45)]
    prism([floor(x,y)[:2] for x,y in reversed(outline)],0,3,slab,.55)
    def line(a,b,r,m,z=3.04):
        tube(floor(*a,z),floor(*b,z),r,m,8,0)
    def spot(x,y,r,m,z=3.09):
        p=[floor(x+r*rng.uniform(.5,1.3)*cos(i*pi/6),y+r*rng.uniform(.43,.92)*sin(i*pi/6))[:2] for i in range(12)]
        prism(p[::-1],z,.055,m,0)
    for x,y in outline:
        drum(3,3.44,.65,iron,6,*floor(x*.945,y*.94)[:2])
    for j in (0,1,2):
        line((-35-9*j,19+9*j),(-5-9*j,29+9*j),.18,dark)
    for x,y in [(-54,41),(-30,49)]:
        line((x-3,y-1),(x+23,y-28),.17,iron)
        if stage==3:
            for u,v in [(0,10),(13,23)]:
                line((x+u,y-u),(x+v,y-v),.83,red,2.6)
    for i in range(12):
        spot(-39+rng.normal()*4,35+rng.normal()*3,rng.uniform(.65,2.9),oil if i%3 else iron)
    for i in range(15):
        spot(-43+i*1.65,45-i*1.74,.92,iron if i%3 else oil)
    if broken:
        for x,y in [(-44,35),(-17,35),(-3,28),(-32,19)]:
            for a in range(4):
                p=(x,y)
                for j in range(5):
                    q=(p[0]+2.45*cos(a*1.57)+rng.normal(),p[1]+1.8*sin(a*1.57)+rng.normal())
                    line(p,q,.74-j*.12,dark,3.23)
                    p=q

    group=origin@local
    def mark(kind,point):
        x,y,z=origin.inverted() @ (group @ V(point))
        places.append(f'{kind} {x:.2f} {-y*SE-z*CE:.2f} {stage}\n')

    # Recessed bay and braced door frame.
    for s in (-1,1):
        x=s*20
        box(x,-26,3,5,10,19,blue,.45)
        box(x,-30,3,6.5,5,10,edge,.36)
        box(s*17.5,-30,3,1,2,18,steel)
        box(x,-30,3,7,6,1.4,iron)
        for z in (7,11,17):
            tube((x,-32,z),(x,-32.9,z),.6,steel,6)
    box(0,-27,19,42,5,5,blue,.37)
    for x in range(-16,17,4):
        tube((x,-29,21),(x,-30,21),.58,steel,6)
    if stage==1:
        mark('weld',(-12,-30,21))
    if stage:
        box(0,-18,3,36,2,23,dark)
        for i in range(7):
            box(0,-19,5+2*i,33,.55,.38,iron)
        for i in range(2 if stage==1 else 4):
            # Barrel vault in strips. Stage two still lacks the left half.
            def arch(y,r):
                return [(r*cos(a),y,3+1.26*r*sin(a)) for a in
                        np.linspace(i*pi/4,(i+1)*pi/4,13)]
            def band(y,d,r,mat):
                loft([arch(t,r)+arch(t,25.4)[::-1] for t in (y+d,y)],mat,.14)
            band(-32,54 if stage==1 else 62,27,steel)
            for j in range(13 if stage==1 else 15):
                if broken and (i,j) in [(1,4),(2,5),(2,6),(2,7),(1,5)]:
                    band(-31+j*4,3,27.4,dark)
                else:
                    band(-31+j*4,2.16,28,zinc)
            band(-33,2,28.3,steel)
            for x,y,z in arch(-33,26.8)[1::4]:
                if stage in (1,2) and (i==0 and 10<z<17 or i==1 and z>34 and x<6):
                    mark('weld',(x,y-.6,z))
                tube((x,y,z),(x,y-.6,z),.55,rust if x>14 else iron,8)
        if stage>=2:
            box(0,25,21,20,11,17,iron,.65)
            drum(38,39.2,5.9,iron,8,-3,25)
            for i in range(6):
                box(3+i,25,38,.62,7,.42,dark)
    # Segmented ventilation housings, access covers and intake grilles.
    for s in (-1,1):
        if stage==0 and s==1: continue
        base=origin@Matrix.Translation((1.5+s*25.5,(-1-s*8.5)/SE,0))@Matrix.Diagonal((1,.82,1,1))
        group=base
        height=([15,28,40,40] if s<0 else [0,15,29,40])[stage]
        if (s,stage) in [(-1,1),(1,2)]:
            mark('weld',(0,-21.8,height-1))
        drum(3,5,22,iron,48)
        drum(5,13,21.6,blue,48)
        drum(13,14,21.8,steel if height>15 else edge,48)
        drum(6,min(34,height-1),20.8,iron,48)
        if height>15:
            for j in range(24):
                a=j*pi/12
                group=base@Matrix.Rotation(a,4,'Z')
                box(0,-20.7,14,4.95,1,height-16,blue if j%4 else iron)
                if j%4==1:
                    box(0,-21.3,16,4.2,.7,8,steel)
                    for z in (17,22):
                        for x in (-1.45,1.45):
                            box(x,-21.77,z,.69,.5,.69,rust)
            group=base
        if height<40:
            if height>15: drum(height-1,height,19,copper,48)
            else:
                drum(14,15,21.6,blue,48)
                drum(15,15.2,15.5,iron,48)
                for i in range(16):
                    drum(15,15.45,.68,steel,6,18*cos(i*pi/8),18*sin(i*pi/8))
        else:
            drum(26,28,22,iron,48)
            drum(28,29,22.2,steel,48)
            drum(34,35,16,dark,48)
            for j in range(-12,13,4):
                l=2*sqrt(16**2-j*j)
                box(j,0,36,.73,l,.9,steel)
                box(0,j,36.7,l,.73,.82,iron)
            for j in range(16):
                a=j*pi/8
                group=base@Matrix.Rotation(a,4,'Z')
                def arc(z,r):
                    return [(r*sin(t),-r*cos(t),z) for t in np.linspace(-.193,.193,5)]
                loft([arc(z,r)+arc(z,15.8)[::-1] for z,r in [(29,22),(39,21.55),(40,21)]],
                     dark if broken and j in (1,2,14) else blue,.19)
                drum(40,40.48,.78,iron,8,0,-18.7)
                drum(40.45,40.62,.46,steel,6,0,-18.7)
                for i in range(5):
                    box(rng.uniform(-3,3),rng.choice([-20.45,-16.25]),40,rng.uniform(.3,1.55),rng.uniform(.19,.68),.1,
                        steel if i%3 else rust,0)
                if j in (2,4,12):
                    box(0,-21.97,30,6,.6,7,iron)
                    for i in range(5): box(0,-22.3,31+i,5,.55,.45,steel)
            group=base@Matrix.Rotation(-.54,4,'Z')
            tube((0,-20,30),(0,-26,30),5,red,24)
            tube((0,-25,30),(0,-26,30),5.4,red,24)
            for i in range(8):
                x,z=4.4*cos(i*pi/4),30+4.4*sin(i*pi/4)
                tube((x,-26,z),(x,-26.6,z),.46,iron,6)
            pts=[(0,-26,30)]+[(0,-31-6*sin(a),24+6*cos(a)) for a in np.linspace(0,pi/2,9)]+[(0,-37,4)]
            for i,(a,b) in enumerate(zip(pts,pts[1:])):
                tube(a,b,3.05,zinc,24,0)
                if i<9:
                    tangent=(V(pts[i+2])-V(a)).normalized()
                    tube(V(b)-tangent*.75,V(b)+tangent*.75,3.05,zinc,24,0)
            drum(3,6,4.5,iron,24,0,-37)
            drum(6,7,4.1,steel,24,0,-37)
            drum(21,22,3.2,rust,24,0,-37)
    if stage in (1,2):
        group=origin
        yellow=material('safety yellow',(.78,.345,.013),.49,.34,.41,8)
        glass=material('amber lens',(1,.21,.003),.24,.08,.09)
        shader=glass.node_tree.nodes['Principled BSDF']
        shader.inputs['Emission Color'].default_value=(1,.20,.002,1)
        shader.inputs['Emission Strength'].default_value=.78

        def scaffold(posts):
            # The two rails follow the edge of the circular housing.
            for j,(inside,outside) in enumerate(posts):
                for pt in (inside,outside):
                    x,y,_=floor(*pt)
                    box(x,y,3,2.9,2.9,.7,iron)
                    drum(3,30,.67,yellow,12,x,y)
                    for z in (4,12,21,29):
                        drum(z-.7,z+.7,1.04,steel,8,x,y)
                if j==0:
                    drum(29,30.5,1.92,iron,16,x,y)
                    drum(30.5,33.7,1.57,glass,16,x,y)
                    drum(33.7,34.1,1.34,copper,16,x,y)
                    mark('lamp',(x,y,32.1))
                if not j: continue
                a,b=posts[j-1]
                for z in (12,21):
                    deck=[floor(*p)[:2] for p in (a,b,outside,inside)]
                    if (V(deck[1])-V(deck[0])).cross(V(deck[2])-V(deck[0]))<0:
                        deck.reverse()
                    prism(deck,z-.75,1,steel)
                    for f in (.25,.5,.75):
                        tube(V(floor(*a,z+.27)).lerp(V(floor(*b,z+.27)),f),
                             V(floor(*inside,z+.27)).lerp(V(floor(*outside,z+.27)),f),.12,iron,6,0)
                    tube(floor(*b,z),floor(*outside,z),.62,yellow)
                tube(floor(*b,29),floor(*outside,29),.64,yellow)
                tube(floor(*b,4 if j==1 else 20),floor(*outside,20 if j==1 else 4),.63,yellow)
                tube(floor(*inside,29),floor(*outside,29),.6,yellow)
                if j==1:
                    for z in range(6,21,3):
                        tube(floor(*a,z),floor(*b,z),.51,steel)

        scaffold([((31,23.4),(32,25.5)),((43,18.8),(45,21.5)),((50,10),(54,11))][:3 if stage==1 else 2])
        if stage==1:
            scaffold([((-47,2),(-52,3)),((-38,13),(-41,16))])
            # Bolted lattice hoist on the unfinished right intake.
            x,y,_=floor(32,7)
            box(x,y,15,10,10,2,iron)
            for d in (-3,3):
                for e in (-3,3):
                    drum(17,53,.74,yellow,10,x+d,y+e)
                for j,z in enumerate(range(17,49,8)):
                    a=3*(-1)**j
                    tube((x+a,y+d,z),(x-a,y+d,z+8),.6,yellow)
                    tube((x+d,y+a,z),(x+d,y-a,z+8),.6,yellow)
            for z in (17,49,53):
                box(x,y,z,8,8,1.3,steel)
            box(x,y,54,5,5,6,yellow)
            box(x+7,y,51,5,6,6,iron)
            for z in (51,55):
                box(x-18,y,z,48,3,1.1,yellow)
            for j in range(14):
                u=x-42+3*j
                tube((u,y-1.3,51+4*(j%2)),(u+3,y-1.3,55-4*(j%2)),.58,yellow)
            tube((x,y,60),(x-41,y,56),.38,iron)
            x-=40
            for d in (-1,1):
                tube((x+d,y,51),(x+d,y,40),.34,dark)
            box(x,y,38,4,3,4,yellow,.6)
            tube((x,y-2,40),(x,y+2,40),1.15,iron)
            hook=[(x,y,38)]+[(x+2.1*cos(t),y,34+2.1*sin(t)) for t in np.linspace(pi/2,2*pi,12)]
            for a,b in zip(hook,hook[1:]):
                tube(a,b,.85,iron,10,0)
    finish()

if STEP in ('preview','render','construction'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    stages=[3,4,0,1,2] if preview else ([1,2] if STEP=='construction' else range(10))
    for col,k in enumerate(stages):
        if k!=5: build(k,col)
    w=len(stages)*CW
    mesh_object('ground',[(-20,-40,0),(CW*5*PX,-40,0),(CW*5*PX,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 12,transparent=True)

    if STEP!='preview':
        with open(FX,'w') as fx:
            fx.writelines(places)
    if STEP=='construction':
        pack()
        check()
