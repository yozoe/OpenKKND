"""Evolved Holding Pen. Python reference, queued Blender preview/render/pack."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'holding_pen'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[32]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# Lookup 216 (damage) and 280 (idle), slot 8, frame 0. Direct sequences
# 12 and 0 share TRPS 668. Lookups 344 and 408 have no frames.
TABLES = {248:[0],312:[0]}
ox,oy,src,im = frame(312,0)
assert {i for i in range(216,472,4) if BASE+i in L.ptr}==set(TABLES)
assert {o for o,k in L.h.items() if BASE<=o<L.tab('MOBD')[33] and k==b'TRPS'}=={im}
for t in TABLES:
    assert frame(t,0)[3]==im and L.u(BASE+t)+8 not in L.ptr

if STEP=='reference':
    pic=np.full((816,786,3),170,np.uint8)
    pic[:756]=np.where((src>0)[...,None],PAL[src],170).repeat(6,0).repeat(6,1)
    font=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717']
    for i,c in enumerate('248 0     312 0'):
        if c==' ': continue
        for j,row in enumerate(font[int(c)]):
            for k in range(3):
                if int(row)&(4>>k): pic[768+j*7:775+j*7,154+i*32+k*7:161+i*32+k*7]=20
    K.png(DESIGN+'original.png',786,816,pic.tobytes())
    print(sorted([(int((src==i).sum()),int(i),PAL[i].tolist()) for i in np.unique(src)],reverse=True)[:24])
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi
from collections import defaultdict

W,H,M=170,160,16
PATH=OUT+'/'+NAME+'_'
V=Vector
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))

# Trace the four post feet in the source frame. Local u follows the gate,
# v follows the side rails. Heights are in world pixels.
def point(u,v,z=0):
    return V((12.7+.91*u+.49*v,(-70-.29*u+.49*v)/SE,z))

def build():
    rng=np.random.default_rng(320)
    rand=rng.uniform
    wood=material('bark',(.098,.068,.049),.92,0,.7,13,.34)
    bark=material('ridges',(.161,.116,.081),.88,0,.61,15,.26)
    rope=material('lashings',(.31,.175,.077),.86,0,.48,19)
    bone=material('ivory',(.323,.279,.225),.78,0,.36,8,.18)
    tooth=material('tips',(.254,.213,.161),.8,0,.38,12)
    dark=material('hollow',(.003,.002,.002),.95)
    blue=material('stretched hide',(.012,.094,.52),.81,0,.54,9,.24)
    leather=material('repair',(.18,.093,.047),.85,0,.56,12)
    thread=material('sinew',(.38,.24,.11),.91)
    parts=defaultdict(lambda:([],[]))

    def surface(rows,m,closed=True):
        verts,faces=parts[m]
        n=len(rows[0])
        s=len(verts)
        verts.extend(ground(M,M)+v*PX for row in rows for v in row)
        for j in range(len(rows)-1):
            for i in range(n if closed else n-1):
                a=s+j*n+i
                b=s+j*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
        if closed:
            e=s+(len(rows)-1)*n
            faces.extend([tuple(reversed(range(s,s+n))),tuple(range(e,e+n))])

    def rod(a,b,r,m,t=None,n=9):
        q=(b-a).to_track_quat('Z','Y')
        d=[q@V((cos(i*2*pi/n),sin(i*2*pi/n),0)) for i in range(n)]
        surface([[p+v*w for v in d] for p,w in [(a,r),(b,r if t is None else t)]],m)

    def strand(path,r,m):
        for a,b in zip(path,path[1:]):
            rod(a,b,r,m,n=7)

    def oval(o,d,e,f,m):
        surface([[o+f*sin(a)+(d*cos(b)+e*sin(b))*cos(a) for b in np.arange(16)*pi/8]
                 for a in np.linspace(-1.55,1.55,9)],m)

    def skull(o,angle,length):
        d=V((cos(angle),sin(angle),0))
        e=Z.cross(d)
        def head(x,y,z):
            return o+d*(x*length)+e*y+Z*(z-.24*x)
        rings=[(-5,1.8,1.2),(-4,3.8,2.5),(-1,4.2,3.2),(2,3.6,2.7),
               (4,2.45,1.74),(9,2,1.28),(11,1.35,.78)]
        surface([[head(x,w*cos(a),h*sin(a)) for a in np.arange(20)*pi/10] for x,w,h in rings],bone)
        for s in (-1,1):
            oval(head(1,s*2.8,1.85),d*1.94,e*1.2,Z*.79,dark)
            oval(head(8.7,s*.83,1.2),d*1.49*length,e*.49,Z*.27,dark)
            strand([head(x,s*y,z) for x,y,z in [(-2,3,2.1),(0,2,2.85),(3,2,2.14),(5,1.8,1)]],.36,tooth)
            for j in range(4):
                a=head(j*1.3+2,2*s,-.85)
                rod(a,a-Z*(2.6-.3*j),.53,tooth,.19)
        strand([head(-3,0,2.6),head(0,0,3.12),head(4,0,1.9),head(10,0,1)],.22,tooth)

    for u,v,angle,length in [(0,0,3.55,1.13),(74,0,-1.17,1.04),(0,74,2.3,.64),(74,74,-.25,1.01)]:
        p=point(u,v)
        rod(p,p+Z*47,4.73,wood,3.19,16)
        for i in range(19):
            a=i*2*pi/19
            d=V((cos(a),sin(a),0))
            z=rand(0,9)
            rod(p+d*(4.6-z*.033)+Z*z,p+d*3.07+Z*rand(38,47),rand(.19,.5),bark if i%3 else dark,.14)
        for z in (4,19,36,43):
            for j in range(3):
                h=z+j*.86
                rod(p+Z*h,p+Z*(h+.75),5.14-.032*h,rope,n=18)
        for j,a in enumerate([angle-.83,angle+.87,angle-.44]):
            d=V((cos(a),sin(a),0))
            b=p+Z*(36-j*4)
            rod(b+d*3,b+d*8+Z*1.5,1.63,tooth,.92)
            rod(b+d*7.8+Z*1.4,b+d*11.4+Z*3.4,.99,bone,.05)
            rod(b+d*4,b+d*5.3+Z*.44,1.88,rope)
        skull(p+Z*47,angle,length)

    # Individual teeth set into short stakes, with paired horizontal bindings.
    for u,v,i,j,count in [(0,74,74,74,21),(0,0,0,74,19),(74,0,74,74,19),
                          (0,0,24,0,6),(50,0,74,0,6)]:
        a,b=point(u,v),point(i,j)
        d=(b-a).normalized()
        normal=d.cross(Z)
        for k in range(count):
            p=a.lerp(b,(k+.5)/count)
            h=rand(13.5,19.8)
            w=rand(1.19,1.58)
            rod(p,p+Z*7,w,wood,w*.91)
            tip=d*rand(-1,1)+normal*rand(-.84,.84)
            surface([[p+Z*z+tip*s+(d*cos(t)+normal*sin(t))*r
                      for t in -np.arange(10)*pi/5]
                     for z,s,r in [(4,0,w*.8),(8,0,w),(h-4,.2,w*.82),(h-1,.7,.56),(h,1,.09)]],
                    bone if k%4 else tooth)
            for z in (5.4,6.2):
                rod(p+Z*z,p+Z*(z+.61),w+.24,rope)
        for side in (-1,1):
            off=normal*side*1.28
            rod(a+off+Z*4,b+off+Z*4,.9,bark)
            rod(a+off+Z*5,b+off+Z*5,.35,rope)

    # Barrel vault, hide sags between hoops. Raised seam and repair stitches.
    def roof(t,v,lift=0):
        r=13+.127*v+.46*sin(pi*v/12)+lift
        return point(37-r*cos(t),v*1.13,(20+.18*v+lift)*sin(t))
    angles=np.linspace(0,pi,45)
    surface([[roof(t,v) for t in angles] for v in np.linspace(-2,34,49)],blue,False)
    surface([[roof(t,8)*(1-s)+point(37,10)*s for t in angles] for s in (0,1)],dark,False)
    surface([[roof(t,v,-.32)-Z*.13 for t in angles] for v in (-2,3,9)],dark,False)
    for v in (-2,6,26,34):
        strand([roof(t,v,.43) for t in angles],.91,bone)
        for t in (.54,pi/2,2.57):
            for j in (-1,0,1):
                c=t+j*.043
                rod(roof(c-.019,v,.43),roof(c+.019,v,.43),1.13,rope)
    for t in (1,pi/2,2.18):
        strand([roof(t,v,.13) for v in range(-2,35)],.32,leather)
        for v in range(-1,34,2):
            rod(roof(t-.066,v,.36),roof(t+.066,v+.51,.36),.22,thread)
    for t,v in [(2.55,13),(.78,19)]:
        surface([[roof(t+a,v+b,.22) for a in np.linspace(-.17,.17,7)] for b in range(-3,4)],leather,False)
        for s in (-1,1):
            for b in range(-2,3,2):
                rod(roof(t+s*.13,v+b,.38),roof(t+s*.22,v+b,.38),.19,thread)
    for m,(verts,faces) in parts.items():
        mesh_object(m.name,verts,faces,m,True)

if STEP in ('render','preview'):
    sc=reset()
    short_shadows()
    build()
    mesh_object('soil',[(-5,-32,0),(30,-32,0),(30,5,0),(-5,5,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,W,H,4)
    render(sc,NAME+'_'+STEP+'.png',5 if STEP=='preview' else 32,True)
    sys.exit()

def bounds(mask,scale,pad):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])/scale-pad

def pack():
    c=load(PATH+'render.png',vivid=1.15,contrast=1.15,blue=1.38)
    old=bounds(((src>0)&(src<30))|((src>=159)&(src<=168)),1,0)
    new=bounds(c[...,3]>235,4,M)
    for t in TABLES:
        print(t,0,'solid boxes',old,new,'delta',new-old)
        if max(abs(new-old))>2:
            print('BBOX mismatch',t,0)
    y,x=np.mgrid[:4*H,:4*W]/4-M
    # Soft, broken fringe of ochre soil in the footprint traced from the sprite.
    rng=np.random.default_rng(32)
    def smooth(a,n):
        for axis in [0,1]:
            a=sum(np.roll(a,k,axis) for k in range(-n,n+1))/(2*n+1)
        return a
    grain=rng.normal(size=x.shape)
    grit=smooth(rng.normal(size=x.shape),2)*5
    clods=smooth(rng.normal(size=x.shape),8)*17
    u=(x-12.7+y-70)/1.2
    v=(x-12.7-.91*u)/.49
    dist=52*(1-((abs(u-41)/56)**3.4+(abs(v-21)/68)**3.4)**(1/3.4))
    dist+=smooth(clods,15)*4
    fringe=np.clip((dist+clods*3+grit*2+grain*1.7)/19,0,1)
    edge=np.clip(np.minimum.reduce([x+2,134-x,y+6,128-y])/6,0,1)
    earth=fringe*edge
    soil=np.clip([43,91,144]+(grain*8+grit*8+clods*9)[...,None],0,255)
    # Suppress isolated catcher noise, retaining short shadows under the gate.
    a=c[...,3]/255
    reach=np.minimum.reduce([u+14,89-u,v+18,91-v])
    fade=np.where(a>.93,1,np.clip(reach/8,0,1)*edge)
    c[...,:4]=np.rint(c[...,:4]*fade[...,None])
    f=earth*(1-c[...,3]/255)
    c[...,:3]=np.rint(c[...,:3]+soil*f[...,None]).clip(0,255)
    c[...,3]=np.rint(c[...,3]+255*f)
    p=Pack()
    for t,frames in TABLES.items():
        for i in frames:
            p.add(NAME,32,t,8,i,c,0,0,(W,H),(ox+M,oy+M))
    p.save(NAME)
    # Mission building, no construction stages or emitter positions.
    open(K.R+'bin/HD/holding_pen.fx','w').close()

def check():
    import subprocess
    data=open(K.R+'bin/HD/holding_pen.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,1)
    v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20)
    assert (w,h,v)==K.raw_hash(L,im) and m==0 and o+cw*ch*5==len(data)
    px=np.frombuffer(data,np.uint8,4*cw*ch,o).reshape(ch,cw,4).astype(int)
    mask=np.frombuffer(data,np.uint8,cw*ch,o+4*cw*ch).reshape(ch,cw,1).astype(int)
    print('team pixels',np.sum(mask>127))
    sand=np.full((H*4,W*4,3),[210,172,118],np.uint8)
    original=sand.copy()
    old=src.repeat(4,0).repeat(4,1)
    dst=original[M*4:M*4+h*4,M*4:M*4+w*4]
    dst[old>0]=PAL[old[old>0]]
    def tile(red):
        rgb=px[...,2::-1]
        a=px[...,3:]
        if red:
            painted=np.array([team>>16,team>>8&255,team&255])
            light=rgb@[2,3,1]
            target=light[...,None]*PAL[26]//(painted@[2,3,1])
            rgb=rgb+np.trunc((np.minimum(a,target)-rgb)*mask/255)
        img=sand.copy()
        left,top=M*4+x,M*4+y
        dst=img[top:top+ch,left:left+cw]
        dst[:]=np.rint(rgb+dst*(1-a/255)).clip(0,255)
        return img
    blue=tile(False)
    result=np.vstack([np.hstack([original,blue]),np.hstack([blue,tile(True)])])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
