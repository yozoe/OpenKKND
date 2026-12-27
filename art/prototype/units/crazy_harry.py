"""Crazy Harry. Run reference and check with Blender's Python, render steps via queue."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME = 'crazy_harry'
DES = K.R+'art/design/'+NAME+'/'
ANIM = dict(idle=(1344,1), aim=(1408,4), run=(1472,6))
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
M = L.tab('MOBD')[31]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
def source(a,d,f):
    off,n = ANIM[a]
    p = L.u(M+off+4*d)
    assert all(p+4*i in L.ptr for i in range(1,n+1)) and p+4*n+4 not in L.ptr
    r = L.u(p+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,r)
    im = L.u(r+12)
    w,h,b,m,_ = L.sprite(im)
    return (K.raw_hash(L,im)[2],w,h,m&1),x,y,np.frombuffer(b,np.uint8).reshape(h,w)

step = sys.argv[-1]
if step=='reference':
    canvas=np.full((5*60,16*56,3),[193,164,123],np.uint8)
    for j,(a,f) in enumerate([('idle',0),('aim',0),('aim',2),('run',0),('run',2)]):
        keys=[]
        for d in range(16):
            key,x,y,p=source(a,d,f)
            if key not in keys: keys.append(key)
            print(keys.index(key),end=' ')
            h,w=p.shape
            u,v=d*56+28-x,j*60+40-y
            c=canvas[v:v+h,u:u+w]
            c[p!=0]=PAL[p[p!=0]]
        print(a)
    K.png(DES+'original.png',4480,1500,canvas.repeat(5,0).repeat(5,1).tobytes())
    sys.exit()

if step=='check':
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale,count)==(b'KHDS',1,4,84)
    index={}
    for i in range(count):
        fields=struct.unpack_from('<4I4iI',data,20+36*i)
        index[fields[:4]]=fields[4:]
    def read(a,d,f):
        key,x,y,p=source(a,d,f)
        u,v,w,h,o=index[key]
        px=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w)
        assert ((px[:,:,3]>210)&(mask>128)).sum()>60
        return p,x,y,px,u-4*x,v-4*y
    for a,(_,n) in ANIM.items():
        for d in range(16):
            for f in range(n): read(a,d,f)
    # Show each distinct heading once, then complete cycles facing E and SE.
    canvas=np.full((8*200,1600,3),[202,171,125],np.uint8)
    def pair(row,col,a,d,f):
        p,x,y,px,u,v=read(a,d,f)
        X=col*320+64-round((9 if a=='aim' else 0)*np.sin(d*np.pi/8))
        Y=row*200+dict(idle=155,aim=132,run=151)[a]
        p=p.repeat(4,0).repeat(4,1)
        def lay(rgb,alpha,l,t):
            h,w=alpha.shape
            yy,xx=np.nonzero(alpha)
            xx,yy=xx+l+X,yy+t+Y
            valid=(xx>=0)&(xx<1600)&(yy>=0)&(yy<1600)
            dst=yy[valid],xx[valid]
            opacity=alpha[alpha>0][valid,None]/255
            canvas[dst]=np.minimum(255,rgb[alpha>0][valid]+canvas[dst]*(1-opacity))
        lay(PAL[p],(p>0)*255,-4*x,-4*y)
        lay(px[:,:,2::-1],px[:,:,3],148+u,v)
    poses=[(a,d,0) for a in ANIM for d in range(0,16,4 if a=='idle' else 2)]
    poses += [(a,d,f) for d in (4,6) for a in ('aim','run') for f in range(ANIM[a][1])]
    for i,item in enumerate(poses):
        pair(i//5,i%5,*item)
    path=K.R+'art/prototype/out/crazy_harry_check.png'
    K.png(path,1600,1600,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',DES+'check.jpg'],check=True)
    sys.exit()

from common import *
from soldier import Part, pose, ik, V
from hdpack import Pack, load
CW,CH,AX,AY=56,60,26,42
def sheet(a): return os.path.join(OUT,NAME+'_'+a+'.png')
def pack_sheets(combined=None):
    first=0
    pack=Pack()
    for a,(offset,n) in ANIM.items():
        last=first+n*CH*4
        pixels=load(sheet(a)) if combined is None else combined[first:last]
        first=last
        for d in range(0,16,4 if a=='idle' else 2):
            for f in range(n):
                pack.add(a,31,offset+4*d,d,f,pixels,d//2,f,(CW,CH),(AX,AY))
    pack.save(NAME)

if step=='pack':
    pack_sheets()
    sys.exit()

def rot(angle,axis='Z'): return Matrix.Rotation(angle,3,axis)
I=Matrix.Identity(3)

# Section profiles measured relative to the 866 px standing height of the front drawing.
def profile(part,center,R,rows,power=.8):
    k=len(part.v)
    n=16
    for j,(z,w,h) in enumerate(rows):
        for i in range(n):
            a=i*math.tau/n
            curve=lambda x: math.copysign(abs(x)**power,x)
            part.v.append(center+R@V((w*curve(math.cos(a)),h*curve(math.sin(a)),z)))
            if j:
                u=k+(j-1)*n+i
                v=k+(j-1)*n+(i+1)%n
                part.f.append((u,v,v+n,u+n))
    part.f.extend([tuple(range(k+n-1,k-1,-1)),tuple(range(len(part.v)-n,len(part.v)))])

def build(a,f):
    parts={}
    def g(key): return parts.setdefault(key,Part())
    def rod(key,A,B,r,t=None):
        t=r if t is None else t
        profile(g(key),A,(B-A).to_track_quat('Z','Y').to_matrix(),
                [(0,r,r),((B-A).length,t,t)],1)
    aim=a=='aim'
    run=a=='run'
    P=pose(a,f/6)
    sw=math.cos(f*math.pi/3) if run else 0
    kick=[0,.105,.063,.024][f] if aim else 0
    pelvis=P['pel']-V((0,0,.04))
    C=rot(P['yaw'])@rot(.2 if run else P['lean'],'X')
    def ch(x,y,z): return pelvis+C@V((x,y,z))
    # Broad hump above the jaw, with the shoulders framing the face.
    profile(g('hide'),pelvis,C,[(0,.21,.16),(.19,.255,.19),(.42,.345,.211),(.58,.323,.18),(.63,.2,.14)])
    g('skin').ball(ch(0,.015,.594),(.304,.221,.221),C)
    g('denim').ball(pelvis,(.237,.171,.158))
    profile(g('strap'),pelvis,I,[(-.02,.248,.186),(.075,.244,.185)])
    g('edge').box(pelvis+V((0,-.19,.03)),(.06,.017,.04),I)
    for s in (-1,1):
        g('hide').box(pelvis+V((s*.224,-.04,0)),(.067,.096,.088),I)
        rod('bone',ch(s*.215,-.154,.062),ch(s*.224,-.154,-.028),.017,.012)
        # Two crossed cartridge belts follow the expanding chest front and back.
        for side in (-1,1):
            for i in range(13):
                t=i/12
                q=ch(s*(.439*t-.189),side*(.144+.088*math.sin(math.pi*t)+.012*s),.097+.496*t)
                b=C@V((.049,0,-s*.043))
                rod('brass',q-b,q+b*.67,.022)
                rod('rust',q+b*.67,q+b,.021,.007)
                rod('strap',q-b*.21,q+b*.21,.024)
    head=ch(0,-.229,.55)+V((.048,-.024,-.022) if aim else (0,0,0))
    g('skin').ball(head,(.095,.122,.119))
    g('skin').ball(head+V((.014,-.066,-.054)),(.078,.079,.068))
    g('hair').ball(head+V((.008,-.141,-.05)),(.054,.01,.017),rot(-.25,'Y'))
    for s in (-1,1):
        g('hair').ball(head+V((s*.04,-.111,.009)),(.028,.014,.012))
        g('scar' if s==1 else 'skin').ball(head+V((s*.044,-.103,.039)),(.05,.032,.033),rot(-s*.32,'Y'))
        rod('bone',head+V((s*.03,-.149,-.067)),head+V((s*.034,-.153,-.034)),.01,.002)
    rod('scar',ch(-.118,-.11,.754),ch(-.039,-.032,.802),.012)
    profile(g('blue'),head,I,[(-.34,.025,.026),(-.212,.143,.053),(-.104,.16,.058),(-.072,.09,.05)])
    # Weapon coordinates run from butt to brake along local Z.
    if aim:
        base=pelvis+V((-.154,.292+kick,.59))
        G=rot(math.pi/2-.38*kick,'X')
    else:
        base=pelvis+V((-.434,-.264+.06*sw,.61))
        G=rot(.015 if not run else -.06+.07*sw,'X')
    def gun(z,x=0,y=0): return base+G@V((x,y,z))
    for z,w,h,l,key in [(.035,.053,.092,.035,'strap'),(.17,.036,.043,.14,'hide'),
                         (.436,.075,.088,.18,'iron'),(.41,.103,.108,.099,'strap'),
                         (.61,.056,.058,.09,'iron'),(1.18,.061,.06,.098,'iron')]:
        g(key).box(gun(z),(w,h,l),G)
    rod('iron',gun(.65),gun(1.28),.043)
    for z in (.705,.94,1.075):
        rod('edge',gun(z),gun(z+.028),.045)
    for j in range(3):
        g('hair').box(gun(1.13+.05*j),(.063,.061,.009),G)
    for i in range(5):
        rod('brass',gun(.32+i*.043,-.071,-.05),gun(.32+i*.043,-.071,.048),.015)
    hands=[gun(.48,0,-.078),gun(.86,0,-.052)] if aim else [
        gun(.046),ch(.452,-.12-.39*sw,-.286+.24*abs(sw))]
    for i,s in enumerate((-1,1)):
        sh=ch(s*.344,0,.556)
        hand=hands[i]
        el,_=ik(sh,hand,.424,.446,C@V((s*.51,.27,-1)))
        for start,end,r in [(sh,el,.163),(el,hand,.147)]:
            R=(end-start).to_track_quat('Z','Y').to_matrix()
            mid=start.lerp(end,.43)
            rod('skin',start,end,r*.86,r*.63)
            g('skin').ball(mid,(r,r,(end-start).length*.59),R)
            rod('scar',mid+R@V((s*r*.81,-.064,-.075)),mid+R@V((s*r*.88,.045,.058)),.012,.007)
            for k in range(3):
                g('callus').ball(mid+R@V((s*r*.83,.03*k,-.072+.038*k)),.036-.006*k)
        g('skin').ball(el,.116)
        rod('strap',el.lerp(hand,.61),hand,.123,.094)
        rod('blue',el.lerp(hand,.695),el.lerp(hand,.86),.126,.115)
        for t in (.67,.86):
            rod('hide',el.lerp(hand,t),el.lerp(hand,t+.044),.127 if t<.8 else .11)
        rod('bone',el.lerp(hand,.68)+V((s*.119,0,0)),el.lerp(hand,.91)+V((s*.105,0,0)),.017)
        g('skin').ball(hand,.111)
        for j in range(4):
            g('skin').ball(hand+G@V((-.057*s,-.074,.041*(j-1.5))),(.055,.044,.025),G)
        # Overlapping arched shoulder shells with rolled, chipped lips.
        R=C@rot(s*.48,'Y')
        for j in range(3):
            q=sh+R@V((0,0,-.113+j*.076))
            w=.198-j*.009
            profile(g('iron'),q,R,[(-.015,w,.221),(.03,w,.232),(.127,.147,.185),(.157,.075,.085)],.72)
            profile(g('rim'),q,R,[(-.018,w+.005,.224),(.004,w+.006,.234)],.72)
            if j==2:
                g('denim').box(q+R@V((0,0,.155)),(.045,.12,.009),R)
                for end in (-1,1):
                    bolt=q+R@V((0,end*.084,.166))
                    g('rust').ball(bolt,(.03,.03,.012),R)
                    g('edge').ball(bolt+R@V((0,0,.01)),.018)
                for x,y in [(.094,.052),(-.081,-.06),(.075,-.082)]:
                    g('rust').ball(q+R@V((x,y,.147)),(.028,.017,.009),R)
            for k in (-1,1):
                g('edge').ball(q+R@V((s*.14,k*.15,.057)),.023)
            for k in range(3):
                g(['rust','edge','rust'][k]).ball(q+R@V((s*(w-.008),.086*(k-1),.012)),(.017,.036,.019),R)
        hip=pelvis+V((s*.121,0,0))
        an=P['feet'][i].copy()
        if aim: an.y*=.62
        if run: an.y*=1.17
        kn,_=ik(hip,an,.437,.425,V((s*.19,-1,.06)))
        rod('denim',hip,kn,.126,.103)
        g('denim').ball(hip.lerp(kn,.36),(.137,.137,.155))
        g('denim').ball(kn,.114)
        rod('blue',kn.lerp(hip,.12),kn,.119,.115)
        rod('skin',kn,an,.092,.062)
        g('skin').ball(kn.lerp(an,.34),.099)
        F=rot(-P['pitch'][i],'X')@rot(.12*s)
        g('skin').ball(an+F@V((0,-.06,-.022)),(.086,.165,.068),F)
        rod('strap',an,an.lerp(kn,.18),.078,.088)
        for j in range(4):
            g('dust').ball(an+F@V((s*(.043*j-.061),-.19+.01*j,-.043)),(.031,.055,.036),F)
            rod('bone',an+F@V((s*(.043*j-.061),-.22+.01*j,-.043)),
                an+F@V((s*(.043*j-.061),-.26+.01*j,-.061)),.021,.004)
    return parts

sc=reset()
short_shadows()
colors=dict(blue=(.022,.21,.66),denim=(.018,.154,.51),skin=(.165,.169,.078),
            callus=(.42,.218,.059),scar=(.49,.245,.142),bone=(.51,.373,.2),
            dust=(.29,.201,.083),hide=(.022,.018,.016),strap=(.043,.031,.022),
            iron=(.056,.055,.058),rim=(.11,.1,.095),edge=(.205,.186,.155),
            rust=(.21,.073,.027),brass=(.405,.221,.069),hair=(.007,.006,.005))
mats={k:material(k,c,.68,.35 if k in ('iron','rim','edge') else 0,var=.23 if k=='skin' else .32,scale=8,bump=.22)
      for k,c in colors.items()}
preview=step=='preview'
if preview:
    rows=[('idle',0),('aim',1),('run',0)]
elif step=='final':
    rows=[(a,f) for a,(_,n) in ANIM.items() for f in range(n)]
else:
    rows=[(step,f) for f in range(ANIM[step][1])]
dirs=[0,2,3,4] if preview else list(range(8))
for j,(a,f) in enumerate(rows):
    for key,part in build(a,f).items():
        obj=mesh_object(key,part.v,part.f,mats[key],key not in ('iron','rim','strap','edge'))
        for i,d in enumerate(dirs):
            ob=obj if not i else obj.copy()
            if i: sc.collection.objects.link(ob)
            ob.location=ground(i*CW+AX,j*CH+AY)
            ob.rotation_euler.z=math.pi-d*math.pi/4
            ob.scale=(METER,)*3
w,h=len(dirs)*CW,len(rows)*CH
W,H=w*PX,h*PX/SE
mesh_object('sand',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
camera(sc,w,h,4)
render(sc,os.path.basename(sheet(step)),5 if preview else 24,transparent=True)

if step=='final':
    pack_sheets(load(sheet(step)))
