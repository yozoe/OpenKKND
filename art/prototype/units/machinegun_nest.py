"""Evolved Machinegun Nest. Python: reference/check. Queued Blender: preview/render/pack."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='machinegun_nest'
D=K.R+'art/design/'+NAME+'/'
PATH=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[43]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
STEP=sys.argv[-1]
TABLES=[572,576,580,540,668]+list(range(380,444,4))
def frame(t):
    q=L.u(B+t)
    assert q+4 in L.ptr and q+8 not in L.ptr
    p=L.u(q+4)
    x,y=struct.unpack_from('<ii',L.d,p)
    im=L.u(p+12)
    w,h,a,flags,_=L.sprite(im)
    return x,y,np.frombuffer(a,np.uint8).reshape(h,w),im,L.u(p+24)

def label(tile,s):
    for i,c in enumerate(s):
        a=np.array([int(b) for b in f'{[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,1170][int(c) if c.isdigit() else 10]:015b}']).reshape(5,3)
        tile[4:19,5+i*12:14+i*12][a.repeat(3,0).repeat(3,1)>0]=25

if STEP=='reference':
    pic=np.full((5*504,5*432,3),177,np.uint8)
    for i,t in enumerate(TABLES):
        x,y,a,im,p=frame(t)
        print(t,x,y,a.shape, L.u(im+4),struct.unpack_from('<5i',L.d,p) if p else '-',np.unique(a)[:12])
        tile=pic[i//5*504:][:504,i%5*432:][:,:432]
        label(tile,str(t)+':0')
        h,w=a.shape
        z=tile[24:24+h*6,4:4+w*6]
        u=a.repeat(6,0).repeat(6,1)
        z[u>0]=PAL[u[u>0]]
    K.png(D+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

# UnitStat 53. All slots have exactly frame 0. Attack 572 slots 0..2
# build the frame, floor and parapet. Move 636 slot 8 is placement.
# Idle and damage both use 508 slot 8. Attachment 380 slots 0..15
# are N through NNW, identical for idle and fire (no embedded flash).
assert [t for t in range(380,700,4) if B+t in L.ptr]==sorted(TABLES)
p=frame(540)[4]
while L.u(p)!=0xffffffff:
    assert L.u(p)!=0  # no type-zero offset, child uses parent's origin
    p+=16
W,H,A,Y=80,100,40,58
if STEP!='check':
    from common import *
    from hdpack import Pack,load
    from math import cos,sin,pi
    V=Vector
    rot=Matrix.Rotation(-math.atan(.5),3,'Z')

def world(pt,heading=None):
    x,y,z=pt
    if heading is None:
        x,y,_=rot@V(pt)
        y*=.99-.30*min(1,z/58)
    else:
        x,y,_=Matrix.Rotation(-heading*pi/8,3,'Z')@V(pt)
        y*=.72
        z+=min(2.9,max(0,z-79)*.48)
    return V((x,y,z))

def project(pt,heading=None):
    x,y,z=world(pt,heading)
    return x,12.5-SE*y-CE*z

def leg(s,t,u):
    bow=1-u**2.45
    return (s*(3.2+9.8*bow),t*(3+6.1*bow),58*u)

def make_materials():
    global bone,root,cord,wood,deep,iron,steel,rust,blue,azure,skin,scar,hide
    bone=material('aged bone',(.213,.185,.156),.81,0,.38,7,.12)
    root=material('dust',(.195,.112,.048),.85,0,.55,6)
    cord=material('hemp',(.31,.17,.067),.85,0,.51,9)
    wood=material('oak',(.094,.051,.032),.85,0,.56,7)
    deep=material('pitch',(.016,.012,.011))
    iron=material('gun',(.068,.062,.058),.57,.48,.35)
    steel=material('wear',(.16,.15,.14),.54,.42,.39)
    rust=material('rust',(.215,.073,.021),.75,.2,.6)
    blue=material('paint',(.014,.132,.55),.57,.22,.38,7)
    azure=material('faded',(.025,.17,.61),.55,.21,.34)
    skin=material('ochre',(.46,.194,.076),.74,0,.42,5)
    scar=material('welts',(.37,.091,.037))
    hide=material('leather',(.062,.034,.018),.8)

def build(col,k):
    heading=k-4 if k>=4 else None
    at=ground(col*W+A,Y+12.5)
    groups={}
    def mesh(v,f,m,bevel=0,smooth=False):
        a,b=groups.setdefault((m,bevel,smooth),([],[]))
        n=len(a)
        a.extend(at+PX*world(q,heading) for q in v)
        b.extend(tuple(n+j for j in face) for face in f)
    def loft(rows,m,b=0,smooth=False):
        n=len(rows[0])
        end=n*(len(rows)-1)
        f=[tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c=j+i,j+(i+1)%n
                f.append((a,c,c+n,a+n))
        mesh(sum(rows,[]),f,m,b,smooth)
    def box(x,y,z,w,l,h,m,b=.14):
        loft([[(x+i*w/2,y+j*l/2,t) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
              for t in (z-h/2,z+h/2)],m,b)
    def rod(a,c,r,m,n=12):
        a,c=V(a),V(c)
        R=(c-a).to_track_quat('Z','Y').to_matrix()
        dirs=[R@V((cos(i*2*pi/n),sin(i*2*pi/n),0)) for i in range(n)]
        loft([[q+d*rad for d in dirs] for q,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m)
    def oval(x,y,z,w,l,h,m):
        loft([[(x+w*cos(a)*cos(b),y+l*sin(a)*cos(b),z+h*sin(b))
               for a in (i*pi/6 for i in range(12))] for b in (i*pi/10 for i in range(-4,5))],m,0,True)
    if k<4:
        for s in (-1,1):
            for t in (-1,1):
                rows=[]
                for i in range(17):
                    x,y,z=leg(s,t,i/16)
                    r=1.55+.55*i/16+.28*cos(i*.7)
                    rows.append([(x+r*cos(j*pi/7),y+r*sin(j*pi/7),z) for j in range(14)])
                loft(rows[:2],root,0,True)
                loft(rows[1:],bone,0,True)
                for u in (.19,.204,.218):
                    rod(leg(s,t,u),leg(s,t,u+.012),1.86,cord if u!=.204 else hide)
                for u in (.83,.844,.858):
                    rod(leg(s,t,u),leg(s,t,u+.012),2.52,cord)
                rod(leg(s,t,1),(s*12,t*12,64),1.64,bone)
                for i in range(3):
                    x=s*(14.4+i*.76)
                    rod((x,-12*t,64),(x+s*.7,-12*t,64),2.49,cord)
                for j in (-1,1):
                    oval(s*19.8,12*t+j*1.74,64,3.2,2.58,2.68,bone)
                rod((s*16,t*12,64),(s*20,t*12,64),(1.86,3.1),bone)
            rod((-19,s*12,64),(19,s*12,64),1.95,bone)
            rod((s*12,-12,64),(s*12,12,64),1.12,bone)
            rod((s*3.1,0,57),(s*3.1,0,64),1.6,wood)
        if k>=1:
            for j in range(9):
                box(0,j*2.45-9.8,64,24,2.39,1.8,deep if j%3 else hide)
                for s in (-1,1):
                    rod((s*10,j*2.45-9.8,64.8),(s*10,j*2.45-9.8,65.2),.49,steel)
        if k>=2:
            rng=np.random.default_rng(43)
            for s in (-1,1):
                for axis in range(2):
                    for j in range(-2 if axis else -3,3 if axis else 4):
                        x,y=(j*3.6,s*10.6) if not axis else (s*10.6,j*3.6)
                        h=5.35+(2.3 if abs(j)==3 else 0)+rng.uniform(-.55,.55)
                        top=65+h
                        box(x,y,65+h/2,3.59,3.59,h,azure if j%3==1 else blue,.28)
                        box(x,y,65.2,3.67,3.67,.67,iron)
                        oval(x+.96,y-.84,top,.36,.36,.22,steel)
                        for i in range(2):
                            a=rng.uniform(-1,1)
                            oval(x+a,y+1.43,top-.07,.69,.32,.13,steel if i else rust)
                        oval(x-.7,y-1.76,top-1,.56,.08,.86,rust if j%2 else steel)
            rod((0,0,64.8),(0,0,66),4,iron,24)
            rod((0,0,66),(0,0,67),2.4,steel)
        if k==3:
            for s in (-1,1):
                box(s*4.2,-1,28.5,1.68,2.2,57,wood)
            for i in range(12):
                z=2+i*4.5
                rod((-5,-1,z),(5,-1,z),.78,wood)
                for s in (-1,1):
                    oval(s*4.2,-2.1,z,.56,.28,.56,steel)
            rod((-5,-3,41),(5,-3,41),.94,wood)
            for i in range(9):
                x=(i-4)*.78
                box(x,-3.55-.32*cos(i*1.4),27,.84,.58,26,blue if i%3 else azure)
                rod((x,-3.55,14),(x,-3.55,12-i*3%5),(.47,.08),blue)
            for i in range(8):
                a=i*pi/4
                rod((0,-4.2,30),(3*cos(a),-4.2,30+5*sin(a)),(.84,.05),bone)
    else:
        # Pivot and belt-fed gun. Local +Y points north.
        rod((0,0,67),(0,0,78),1.46,iron)
        rod((0,0,68),(0,0,70),2.2,steel)
        box(0,1,78.6,3.1,6.5,3,iron,.27)
        box(0,1,80.1,2.4,5.6,.35,steel)
        box(2.26,1.7,77,2,4,2.9,hide)
        for y in (0,3.1):
            box(2.26,y,77,2.15,.42,3.05,steel)
        rod((0,4,78.7),(0,14.9,78.7),1.03,iron)
        for i in range(5):
            y=5+i*1.71
            for j in range(6):
                a=j*pi/3
                oval(.98*cos(a),y,78.7+.98*sin(a),.3,.52,.3,deep)
        rod((0,13.6,78.7),(0,15.2,78.7),1.28,steel)
        rod((0,15.21,78.7),(0,15.34,78.7),.9,deep)
        # Hunched gunner, swollen left arm and brow, sunken right eye.
        oval(0,-5,74.8,4.5,2.8,6.9,hide)
        oval(-.72,-5.3,79,4.4,2.66,3.4,skin)
        for s in (-1,1):
            r=2.27 if s<0 else 1.51
            oval(s*3.7,-4.6,79,r,r,r*1.26,skin)
            rod((s*3.7,-4.6,79),(s*4.6,-2.2,76),r*.87,skin)
            rod((s*4.6,-2.2,76),(s*1.7,-.84,78.6),(r,.88),skin)
            oval(s*1.6,-.7,78.7,1,1.11,1.05,hide)
            rod((s*2,-6.4,80.7),(s*2,-3,76),.74,hide)
            oval(s*1.83,-4.2,83,.67,.64,.96,skin)
        for i in range(3):
            oval(-4.6+i*.48,-4.6,81.52,.33,.49,.29,scar)
        oval(-.34,-4.85,83.1,2.34,2.17,2.98,skin)
        oval(.16,-2.94,82.1,1.48,1.23,1.7,skin)
        oval(-1,-2.71,83.43,1.22,.61,.82,skin)
        oval(.86,-2.65,83.2,.61,.35,.44,deep)
        oval(0,-1.83,82.6,.54,.58,.62,skin)
        rod((-.32,-4.5,83.93),(-.32,-4.5,85.53),(2.44,2.02),blue)
        for j in (-1,1):
            rod((0,-6.3,84.6),(j*1.5,-8,83.2),(.77,.18),azure)
    for (m,b,smooth),(vertices,faces) in groups.items():
        o=mesh_object(m.name,vertices,faces,m,smooth)
        if b:
            mod=o.modifiers.new('rolled edges','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    make_materials()
    quick=STEP=='preview'
    ids=[0,3,4,7,10,12] if quick else range(20)
    for i,k in enumerate(ids):
        build(i,k)
    camera(sc,W*len(ids),H,2 if quick else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if quick else 16,True)

def over(bg,fg):
    # Keep the underlying deck exact wherever the rotating model is absent.
    c=bg.copy()
    a=fg[...,3:4]/255
    c[...,:4]=np.rint(fg[...,:4]+bg[...,:4]*(1-a)).clip(0,255)
    c[...,4:]=np.rint(fg[...,4:]*a+bg[...,4:]*(1-a))
    return c

def pack():
    cells=np.split(load(PATH+'render.png',vivid=1.18,contrast=1.15,blue=1.47),20,axis=1)
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=A
    y-=Y
    rng=np.random.default_rng(43)
    grain=rng.normal(size=x.shape)
    clods=rng.normal(size=(H,W)).repeat(4,0).repeat(4,1)
    r=np.hypot((x+2)/28,(y-16)/16)
    earth=np.clip((1-r+grain*.045+clods*.057)*4,0,.88)
    soil=(np.array([43,87,139])+((grain+clods)*10+8*np.sin(.7*x+y))[...,None]).clip(0,255)
    shadow=np.zeros_like(x)
    def stroke(a,b,r,opacity):
        u,v=a
        i,j=b[0]-u,b[1]-v
        t=np.clip(((x-u)*i+(y-v)*j)/max(.01,i*i+j*j),0,1)
        dist=np.hypot(x-u-i*t,y-v-j*t)
        np.maximum(shadow,opacity*np.clip(1.6-dist/r,0,1),out=shadow)
    def cast(p):
        a,b,c=world(p)
        return a+c*.074,12.5-SE*b+c*.053
    sprites=[]
    for s in (-1,1):
        for t in (-1,1):
            foot=cast(leg(s,t,0))
            stroke(foot,foot,2,.76)
            stroke(foot,cast(leg(s,t,1)),2.2,.55)
            stroke(cast((s*12,t*12,64)),cast((s*12,-t*12,64)),1.35,.48)
            stroke(cast((s*12,t*12,64)),cast((-s*12,t*12,64)),1.6,.48)
    for k in range(4):
        if k:
            u=(x-4.74)*.894-(16-y)*.447/.53
            v=(x-4.74)*.447+(16-y)*.894/.53
            np.maximum(shadow,.58*np.clip((14-np.maximum(abs(u),abs(v)))/3,0,1),out=shadow)
        floor=np.zeros_like(cells[0])
        dust=earth if k==3 else 0
        floor[...,:3]=np.rint(soil*((1-shadow)*dust)[...,None])
        floor[...,3]=np.rint(255*(shadow+(1-shadow)*dust))
        sprites.append(over(floor,cells[k]))
    preview=over(cells[3],cells[10])
    preview[...,:4]=np.rint(preview[...,:4]*.5)
    sprites.append(preview)
    for d,head in enumerate(cells[4:]):
        pivot=project((0,0,67),d)
        delta=math.dist(pivot,project((0,0,67)))
        print('bearing',d,'delta',delta)
        assert delta<1
        bg=cells[3].copy()
        bg[(y>=-26)|(bg[...,3]<128)]=0
        sprites.append(over(bg,head))
    pack=Pack()
    for t,c in zip(TABLES,sprites):
        d=(t-380)//4 if t<444 else (t-572)//4 if 572<=t<=580 else 8
        pack.add(NAME,43,t,d,0,c,0,0,(W,H),(A,Y))
    assert len(pack.found)==21
    pack.save(NAME)
    with open(HD+'.fx','w') as fp:
        for stage,points in [(1,[(-14,-12,65),(10,7.35,65),leg(1,-1,.84)]),
                             (2,[(10.6,3.6,70),(-7.2,-10.6,70),leg(-1,-1,.84)])]:
            for pt in points:
                print('weld %.2f %.2f %d'%(*project(pt),stage),file=fp)

def check():
    data=open(HD+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,21)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    fx=[line.split() for line in open(HD+'.fx')]
    def bounds(a):
        j,i=np.where(a)
        return np.array([i.min(),j.min(),i.max()+1,j.max()+1])
    used=set()
    def tile(seq,old=False,red=False):
        pic=np.full((H*4,W*4,3),(210,174,119),np.uint8)
        for t in seq:
            ox,oy,src,im,_=frame(t)
            left,top=(A-ox)*4,(Y-oy)*4
            if old:
                a=src.repeat(4,0).repeat(4,1)
                pic[top:top+len(a),left:left+a.shape[1]][a>0]=PAL[a[a>0]]
                continue
            w,h,v=K.raw_hash(L,im)
            key=v,w,h,L.u(im+4)&1
            x,y,c,mask=records[key]
            if key not in used:
                orig=bounds((src>0)&(src<150)&((src!=17)|(np.arange(len(src))[:,None]<oy)))
                new=(bounds(c[...,3]>(64 if t==668 else 245))+[x,y,x,y])/4
                print('bbox',t,new-orig,'OUT' if abs(new-orig).max()>2 else '')
                used.add(key)
            x+=left
            y+=top
            dst=pic[y:y+len(c),x:x+c.shape[1]]
            rgb=c[...,2::-1].astype(int)
            a=c[...,3:4].astype(int)
            if red:
                weights=np.array([2,3,1])
                target=(rgb@weights)[...,None]*PAL[26]//(PAL[10]@weights)
                rgb+=np.trunc((np.minimum(a,target)-rgb)*mask/255).astype(int)
            dst[:]=np.clip(rgb+dst*(255-a)//255,0,255)
            for kind,sx,sy,k in fx:
                if t==572+4*int(k):
                    u,v=round((A+float(sx))*4),round((Y+float(sy))*4)
                    assert c[v-y,u-x,3]>190
                    pic[v-1:v+2,u-7:u+8]=pic[v-7:v+8,u-1:u+2]=(250,45,18)
        return pic
    def panel(seq,old=False,red=False,head=False):
        a=tile(seq,old,red)
        return a[(Y-51)*4:(Y+(-23 if head else 35))*4,(A-32)*4:(A+32)*4]
    def pair(t,head=False):
        return np.hstack([panel([t],old,head=head) for old in (True,False)])
    def shrink(a):
        # Exact area average from 4x to 3x.
        for axis in range(2):
            a=a.swapaxes(0,axis)
            a=a.reshape(-1,4,*a.shape[1:]).astype(float)
            a=np.stack([3*a[:,0]+a[:,1],2*a[:,1]+2*a[:,2],a[:,2]+3*a[:,3]],1)/4
            a=a.reshape(-1,*a.shape[2:]).swapaxes(0,axis)
        return a.astype(np.uint8)
    rows=[np.hstack([pair(t) for t in TABLES[:3]]),
          np.hstack([pair(540),pair(668),panel([540,404]),panel([540,404],red=True)])]
    for i in range(0,16,4):
        rows.append(shrink(np.hstack([pair(380+d*4,True) for d in range(i,i+4)])))
    for i in (0,8):
        rows.append(shrink(np.hstack([panel([540,380+4*d],red=i==8) for d in range(i,i+8)])))
    assert used==set(records)
    result=np.vstack(rows)
    assert max(result.shape)<=1600
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',D+'check.jpg'],check=True)

if STEP=='pack':
    pack()
if STEP in ('pack','check'):
    check()
