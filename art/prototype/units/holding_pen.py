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
if STEP in ('render','trial','preview','pack') and not os.path.exists(PATH+'pass1.hds'):
    import shutil
    shutil.copyfile(K.R+'bin/HD/holding_pen.hds',PATH+'pass1.hds')
V=Vector
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))

# Trace the four post feet in the source frame. Local u follows the gate,
# v follows the side rails. Heights are in world pixels.
def point(u,v,z=0):
    return V((12.7+.91*u+.49*v,(-70-.29*u+.49*v)/SE,z))

# Screen measurements from the 131 x 126 original, before adding margin.
# Feet (13,70), (80,91), (49,34), (116,55), post width 9.
# Skull boxes x/y 0..19/37..48, 76..85/57..74, 43..54/0..9, 108..127/21..31.
# Dome x37..85 y42..76, entrance x31..56 y65..86, fence rise 8..13.
def proof(c,final=False):
    import subprocess
    def save(name,a,design=False):
        path=PATH+name+'.png'
        K.png(path,a.shape[1],len(a),a.astype(np.uint8).tobytes())
        if design:
            subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',DESIGN+name+'.jpg'],check=True)
    def read(path,i=0):
        data=open(path,'rb').read()
        x,y,w,h,o=struct.unpack_from('<4iI',data,36+i*36)
        return x,y,np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
    def over(bg,p):
        return np.clip(p[...,2::-1]+np.array(bg)*(1-p[...,3:4]/255),0,255).astype(np.uint8)
    bg=(202,161,112)
    def cell(path):
        x,y,p=read(path)
        dst=np.zeros((640,680,4),np.uint8)
        dst[64+y:64+y+len(p),64+x:64+x+p.shape[1]]=p
        return dst
    old=cell(PATH+'pass1.hds')
    new=cell(K.R+'bin/HD/holding_pen.hds') if final else c
    orig=np.full((512,560,3),bg,np.uint8)
    a=src.repeat(4,0).repeat(4,1)
    orig[8:,16:540][a>0]=PAL[a[a>0]]
    def crop(p):
        return p[56:568,48:608]
    goal=bpy.data.images.load(DESIGN+'gameview.png')
    w,h=goal.size
    pixels=np.empty(w*h*4,np.float32)
    goal.pixels.foreach_get(pixels)
    goal=pixels.reshape(h,w,4)[::-1,:1024,:3]
    goal=np.rint(goal.reshape(512,2,512,2,3).mean((1,3))*255).astype(np.uint8)
    top=np.hstack([goal,orig,over(bg,crop(new))])
    save(STEP+'_compare',top)
    row=[]
    for n,i in [('clanhall_wagon',0),('mute_mobile_derrick',0),('mute_drillrig',3),('war_mastodon',0),('berserker',0)]:
        p=over(bg,read(K.R+'bin/HD/'+n+'.hds',i)[2])
        row.append(np.pad(p,((512-len(p),0),(0,0),(0,0)),mode='edge'))
    save(STEP+'_family',np.hstack([over(bg,crop(new)),*row]))
    if final:
        board=np.full((2560,1632,3),bg,np.uint8)
        board[:512]=top
        for i,color in enumerate([bg,(156,85,58),(109,129,65),(53,47,43)]):
            pair=np.hstack([over(color,crop(p)) for p in (old,new)])
            x=256
            y=512+i*512
            board[y:y+512]=color
            board[y:y+512,x:x+1120]=pair
        save('wasteland',board,True)

def build():
    if STEP=='block':
        grey=material('block',(.29,)*3,var=0,bump=0)
        def blob(x,y,z,rx,ry,rz):
            bpy.ops.mesh.primitive_uv_sphere_add(location=ground(M+x,M+y,z*PX))
            ob=bpy.context.object
            if z==0:
                for vertex in ob.data.vertices:
                    vertex.co.z=max(0,vertex.co.z)
            ob.scale=(rx*PX,ry*PX,rz*PX)
            ob.data.materials.append(grey)
        blob(61,64,0,23.5,17,27.4)
        for u,v,h,x,y,rx,ry in [(0,0,41,9,42,9,6),(74,0,33,80,65,4,10),
                                 (0,74,46,49,5,5,5),(74,74,45,117,26,10,5)]:
            bpy.ops.mesh.primitive_cone_add(vertices=16,radius1=.47,radius2=.35,depth=h*PX,
                location=ground(M,M)+(point(u,v)+Z*h/2)*PX)
            bpy.context.object.data.materials.append(grey)
            blob(x,y,h,rx,ry,4)
            bpy.context.object.rotation_euler.z={(0,0):.52,(74,0):-.35,(74,74):-.32}.get((u,v),0)
        for v in range(-2,25,2):
            p=point(37,v)
            blob(p.x,-p.y*SE,0,13,1,23)
            bpy.context.object.rotation_euler.z=-.4
        for u,v,i,j in [(0,74,74,74),(0,0,0,74),(74,0,74,74),(0,0,24,0),(50,0,74,0)]:
            for k in np.linspace(0,1,int(abs(i-u+j-v)/2)):
                p=point(u,v).lerp(point(i,j),k)
                blob(p.x,-p.y*SE-5,8,1.4,1.4,8)
        return
    rng=np.random.default_rng(320)
    rand=rng.uniform
    wood=material('bark',(.11,.071,.046),.92,0,.7,13,.34)
    bark=material('ridges',(.192,.14,.095),.88,0,.61,15,.26)
    rope=material('lashings',(.29,.18,.091),.86,0,.48,19)
    bone=material('ivory',(.307,.269,.216),.93,0,.21,8,.18)
    tooth=material('tips',(.251,.199,.142),.8,0,.38,12)
    dark=material('hollow',(.003,.002,.002),.95)
    cloth=[material('hide%d'%i,tuple(np.array((.041,.086,.26))*k),1,0,.28,4,.12)
           for i,k in enumerate((1.01,.58,1.47))]
    blue=cloth[0]
    faded=material('dust on hide',(.083,.103,.202),1,0,.42,7,.17)
    dust=material('dusty hem',(.092,.068,.052),1,0,.6,8,.19)
    for m in cloth+[dust,faded]:
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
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

    def sweep(path,r,m):
        # Shared rings along the curve avoid internal end caps and shading seams.
        rows=[]
        axis=(path[1]-path[0]).orthogonal().normalized()
        for i,p in enumerate(path):
            t=(path[min(i+1,len(path)-1)]-path[max(i-1,0)]).normalized()
            side=t.cross(axis).normalized()
            axis=side.cross(t)
            size=r*(1+.055*sin(.37*i+p.x)+.035*cos(i*.59))
            rows.append([p+size*(axis*cos(a)+side*sin(a)) for a in np.arange(12)*pi/6])
        surface(rows,m)

    def oval(o,d,e,f,m):
        surface([[o+f*sin(a)+(d*cos(b)+e*sin(b))*cos(a) for b in np.arange(16)*pi/8]
                 for a in np.linspace(-1.55,1.55,9)],m)

    def fabric(fn,nu,nv,pattern):
        pts=[ground(M,M)+fn(i/nu,j/nv)*PX for j in range(nv+1) for i in range(nu+1)]
        faces,mats,idx=[],[],[]
        for j in range(nv):
            for i in range(nu):
                m=pattern((i+.5)/nu,(j+.5)/nv)
                if m is None:
                    continue
                if m not in mats:
                    mats.append(m)
                k=j*(nu+1)+i
                faces.append((k,k+1,k+nu+2,k+nu+1))
                idx.append(mats.index(m))
        ob=mesh_object('skin',pts,faces)
        for m in mats:
            ob.data.materials.append(m)
        ob.data.polygons.foreach_set('material_index',np.array(idx,np.int32))

    def skull(o,angle,length):
        d=V((cos(angle),sin(angle),0))
        e=Z.cross(d)
        def head(x,y,z):
            return o+d*(x*length)+e*y+Z*(z-.21*x)
        def socket(x,a):
            b=abs(a-pi/2)
            return min(((x-.1)/1.94)**2+((b-.88)/.48)**2,
                       ((x-8.4)/1.66)**2+((b-.45)/.35)**2)
        def face(x,a):
            w,h=np.interp(x,xx,ww),np.interp(x,xx,hh)
            radius=1-.68*max(0,1-socket(x,a))**.6
            return head(x,radius*w*cos(a),radius*h*sin(a))
        xx,ww,hh=zip(*[(-5,1.7,1),(-4,3.5,2.8),(-2,4.4,3.35),(.8,4.15,3.27),
                      (2,3.7,2.6),(4,2.45,1.92),(9,1.9,1.38),(11,1.08,.86)])
        def stain(u,v):
            x,a=16*v-5,2*pi*u-pi/2
            k=socket(x,a)
            if k<.65:
                return dark
            if k<1 or x<-3.6+.35*sin(6*a) or sin(a)<-.6:
                return tooth
            return bone
        fabric(lambda u,v:face(16*v-5,2*pi*u-pi/2),48,54,stain)
        for x in [-3,2.6,6]:
            strand([face(x+q,pi/2+a) for q,a in [(0,-.46),(.57,-.19),(.26,.04),(.74,.48)]],.105,wood)
        for side in (-1,1):
            strand([head(x,side*w,-.71) for x,w in [(1,3.6),(4,2.12),(8,1.53),(10,1.2)]],.36,tooth)

    for u,v,angle,length,height in [(0,0,3.55,1.16,42.3),(74,0,-1.22,1.1,34),
                                     (0,74,2.86,.72,47.1),(74,74,-.25,1.09,45)]:
        p=point(u,v)
        trunk=material('trunk',(.066,.042,.028),.94,0,.78,11,.36)
        phase=angle*3
        def core(z):
            f=z/height
            return p+Z*z+sin(pi*f)*(X*(.91*sin(phase+5*f))+Y*(.65*cos(phase+6*f)))
        def edge(z,a,dr=0):
            r=4.55+(.44 if u and not v else 0)*max(0,1-z/4)-.034*z+.24*sin(5*a+.11*z)+.19*cos(9*a-.08*z)
            return core(z)+(X*cos(a)+Y*sin(a))*(r+dr)
        # Long irregular bark plates split along twisting grain.
        surface([[edge(z,a,-.63) for a in np.arange(32)*pi/16]
                 for z in np.linspace(0,height,15)],trunk)
        widths=rand(.45,1.55,16)
        cuts=np.r_[0,np.cumsum(widths)]*2*pi/sum(widths)
        for k,(lo,hi) in enumerate(zip(cuts,cuts[1:])):
            rows=[]
            top=height-rand(0,2)
            for z in np.linspace(0,top,14):
                a=lo+.09*sin(z*.25+phase)+.045*sin(z*.62+k)
                b=hi+.09*sin(z*.25+phase)+.045*sin(z*.62+k+1)
                rows.append([edge(z,a+(b-a)*q,r) for q,r in
                             [(0,-.81),(.06,-.08),(.35,.19),(.78,.12),(.95,0),(1,-.81)]])
            surface(rows,wood if k%4==1 else trunk)
            if k%2:
                sweep([row[2] for row in rows[2:10]],.082,bark)
        for z in (9+sin(phase),height-8):
            for j in range(2):
                sweep([edge(z+j*.85+.95*sin(a+phase)+.34*cos(2*a+j),a,.34)
                       for a in np.linspace(0,2*pi,45)],.46,rope)
        for j,a in enumerate([] if u and not v else [3.36,.34,3.52] if not u and v else [angle-.31,angle+.26]):
            d=V((cos(a),sin(a),0))
            b=p+Z*(height-10-j*5)
            rod(b+d*3,b+d*8+Z*1.5,1.63,tooth,.92)
            rod(b+d*7.8+Z*1.4,b+d*11.4+Z*3.4,.99,bone,.05)
            rod(b+d*4,b+d*5.3+Z*.44,1.88,rope)
        offset=V((-2,7,1)) if u and not v else V((0,0,0))
        skull(p+Z*height+offset,angle,length)

    # Tightly spaced pale ribs interspersed with dark split stakes.
    pale=material('bleached fence',(.37,.326,.259),.98,0,.18,8,.16)
    # Keep the narrow gaps dark without greying the whole shaft.
    for node in pale.node_tree.nodes:
        if node.type=='GAMMA':
            node.inputs['Gamma'].default_value=.65
    for u,v,i,j,count in [(0,74,74,74,35),(0,0,0,74,29),(74,0,74,74,29),
                          (0,0,22.7,0,10),(52.3,0,74,0,10)]:
        a,b=point(u,v),point(i,j)
        d=(b-a).normalized()
        normal=d.cross(Z)
        for k in range(count):
            p=a.lerp(b,(k+.5)/count)
            timber=rand()<.24 and k%3!=0
            h=rand(12.7,21.7)
            w=rand(.71,.96)
            tip=d*rand(-.5,.5)+normal*rand(.52,1.58)
            surface([[p+Z*z+tip*s+(d*cos(t)+normal*sin(t))*r
                      for t in -np.arange(10)*pi/5]
                     for z,s,r in [(0,0,w),(5,0,w),(h-4,.24,w*.81),(h-1,.73,.44),(h,1,.19)]],
                    wood if timber else pale if k%5 else bone)
            if k%3==0:
                rod(p+Z*2.6,p+Z*3.5,w+.18,rope)
        rod(a+Z*2.9,b+Z*2.9,.47,wood)

    # The eight ribs sit on a low round shelter. Cloth deflects between them.
    hub=V((61,-64/SE,0))
    def skin(a,t,lift=0):
        fold=sin(4*a)**2*sin(2*t)
        hem=(.66+.36*sin(39*a)+.42*cos(77*a))*sin(t)**16
        r=sin(t)*(23.4-2.05*fold+.25*cos(24*a+t*3)+lift)
        return hub+X*(r*cos(a))+Y*(.73*r*sin(a))+Z*((27.4+lift)*cos(t)-1.65*fold+hem)
    def panels(u,v):
        a=2*pi*u
        if v>.77+.052*sin(11*a)+.021*sin(46*a):
            return dust
        for angle,height in [(5.08,.59),(3.81,.45),(5.76,.68)]:
            if ((a-angle)*18)**2+((v-height)*36)**2<1.5+.45*cos(85*a):
                return None
        if abs(a-5.85)<.152+.013*sin(80*v) and abs(v-.41)<.09+.01*cos(a*44):
            return leather
        if abs(sin(a*4))<.29+.15*sin(v*58+a) and sin(9*a+32*v)+cos(a*24-v*8)>1.15:
            return dust
        if v>.69+.062*sin(a*11)+.044*cos(24*a)+.023*sin(58*a) or (
                abs(sin(4*a))<.46 and sin(43*a+22*v)+cos(a*17-13*v)>1.29):
            return faded
        return cloth[(0,0,1,1,2,1,2,0)[int(u*8)]]
    fabric(lambda u,v:skin(2*pi*u,v*pi/2),216,58,panels)
    oval(hub,X*21,Y*15,Z*24,dark)
    for i in range(8):
        a=i*pi/4
        sweep([skin(a,t,.42) for t in np.linspace(.06,1.56,36)],.70,bone)
        for t in (.17,1.43):
            for j in (-1,0,1):
                b=t+j*.026
                rod(skin(a,b-.009,.32),skin(a,b+.009,.32),.91,rope)
    for side in (-1,1):
        for t in np.arange(.34,.51,.043):
            rod(skin(5.85+.12*side,t*pi/2,.16),skin(5.85+.19*side,t*pi/2,.2),.13,thread)
    strand([skin(t,.76+.067*sin(3*t),.08) for t in np.linspace(pi,2*pi,70)],.24,leather)
    for t in np.arange(pi,2*pi,.11):
        h=.76+.067*sin(3*t)
        rod(skin(t,h-.033,.19),skin(t+.022,h+.033,.19),.143,thread)
    oval(hub+27.36*Z,2.6*X,2.6*Y,1.1*Z,rope)
    for i in range(6):
        a=pi*i/6
        rod(skin(a,.12,.88),skin(a+pi,.12,.88),.29,thread)

    # Barrel vault, hide sags between hoops. Raised seam and repair stitches.
    def roof(t,v,lift=0):
        r=13+.127*v+.46*sin(pi*v/12)+lift
        return point(37-r*cos(t),v*1.13,(23+.12*v+lift)*sin(t))
    angles=np.linspace(0,pi,45)
    def awning(u,v):
        if min(u,1-u)<.07+.021*cos(26*v)+.014*sin(42*v):
            return dust
        if min(u,1-u)<.12+.031*sin(29*v) or sin(u*32+v*15)+cos(v*38-u*15)>1.81:
            return faded
        return blue if v<8/19 else cloth[1] if u>.5 else cloth[2]
    fabric(lambda u,v:roof(pi*u,v*19-2),80,60,awning)
    surface([[roof(t,8)*(1-s)+point(37,10)*s for t in angles] for s in (0,1)],dark,False)
    surface([[roof(t,v,-.32)-Z*.13 for t in angles] for v in (-2,3,9)],dark,False)
    for v in (-2,6,16):
        sweep([roof(t,v,.43) for t in angles],.87,bone)
        for t in (.18,pi/2,pi-.18):
            for j in (-1,0,1):
                c=t+j*.043
                rod(roof(c-.019,v,.43),roof(c+.019,v,.43),1.13,rope)
    for t in (1,pi/2,2.18):
        strand([roof(t,v,.13) for v in range(-2,18)],.32,leather)
        for v in range(-1,17,2):
            rod(roof(t-.066,v,.36),roof(t+.066,v+.51,.36),.22,thread)
    for t,v in [(2.55,13),(.78,10)]:
        surface([[roof(t+a,v+b,.22) for a in np.linspace(-.17,.17,7)] for b in range(-3,4)],leather,False)
        for s in (-1,1):
            for b in range(-2,3,2):
                rod(roof(t+s*.13,v+b,.38),roof(t+s*.22,v+b,.38),.19,thread)
    # A staved pail and two loops of line inside the eastern fence.
    # Retain the original stave heights independently of the new fence count.
    rng=np.random.default_rng(320)
    rng.random(4*19*3+89*4)
    rand=rng.uniform
    p=point(60,50)
    for i in range(15):
        a=i*2*pi/15
        d=X*cos(a)+Y*sin(a)
        rod(p+2.34*d,p+2.7*d+Z*rand(4.8,5.2),.59,bark if i%3 else wood)
    rod(p+Z*2.3,p+Z*2.6,2.42,dark,n=18)
    for h in (1,4):
        strand([p+Z*h+(X*cos(a)+Y*sin(a))*(3+h*.06) for a in np.linspace(0,2*pi,24)],.26,tooth)
    for i in range(3):
        strand([point(63,39)+Z*(.5+i*.63)+X*(2.66*cos(a)+i*.37)+Y*1.95*sin(a)
                for a in np.linspace(0,2*pi,24)],.44,rope)
    for m,(verts,faces) in parts.items():
        mesh_object(m.name,verts,faces,m,True)

if STEP in ('render','preview','trial','block'):
    sc=reset()
    short_shadows()
    build()
    if STEP=='block':
        camera(sc,W,H,4)
        render(sc,NAME+'_block.png',3,True)
        c=load(PATH+'block.png')
        a=np.full((H*4,W*4,3),170.,float)
        dst=a[64:64+504,64:64+524]
        ref=src.repeat(4,0).repeat(4,1)
        dst[ref>0]=PAL[ref[ref>0]]
        out=a*(1-c[...,3:4]/510)+c[...,2::-1]*.5
        K.png(PATH+'outline.png',W*4,H*4,out.astype(np.uint8).tobytes())
        import subprocess
        subprocess.run(['sips','-s','format','jpeg',PATH+'outline.png','--out',DESIGN+'outline.jpg'],check=True)
        sys.exit()
    catcher=mesh_object('soil',[(-5,-32,0),(30,-32,0),(30,5,0),(-5,5,0)],[(0,1,2,3)])
    catcher.is_shadow_catcher=True
    camera(sc,W,H,4)
    render(sc,NAME+'_'+STEP+'.png',5 if STEP!='render' else 32,True)
    if STEP in ('trial','render'):
        catcher.hide_render=True
        render(sc,NAME+'_'+STEP+'_solid.png',5 if STEP=='trial' else 32,True)
    if STEP=='preview':
        proof(load(PATH+STEP+'.png',vivid=1.15,contrast=1.15,blue=1.38))
        sys.exit()

def bounds(mask,scale,pad):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])/scale-pad

def pack():
    c=load(PATH+('trial.png' if STEP=='trial' else 'render.png'),vivid=1.15,contrast=1.15,blue=1.38)
    old=bounds(((src>0)&(src<30))|((src>=159)&(src<=168)),1,0)
    solid=load(PATH+('trial' if STEP=='trial' else 'render')+'_solid.png',
               vivid=1.15,contrast=1.15,blue=1.38)
    new=bounds(solid[...,3]>235,4,M)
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
    # Separate the floor shadow from the fence, preserving antialiased edges.
    gap=255.-solid[...,3]
    shadow=np.maximum(0.,c[...,3]-solid[...,3].astype(float))
    distance=np.minimum.reduce([abs(u),abs(74-u),abs(74-v),
                                np.where((u<24)|(u>50),abs(v),100)])
    corner=np.hypot(np.minimum(abs(u),abs(u-74)),np.minimum(abs(v),abs(v-74)))
    blend=np.clip((10-distance)/4,0,1)*np.clip((corner-4)/4,0,1)
    avg=smooth(shadow,6)/np.maximum(1,smooth(gap,6))
    soft=(.11*shadow+.78*avg*gap)*np.clip((8-distance)/4,0,1)
    c[...,3]=np.rint(c[...,3]*(1-blend)+(solid[...,3]+soft)*blend).clip(0,255)
    c[...,:3]=np.rint(c[...,:3]*(1-blend[...,None])+solid[...,:3]*blend[...,None])
    f=earth*(1-c[...,3]/255)
    c[...,:3]=np.rint(c[...,:3]+soil*f[...,None]).clip(0,255)
    c[...,3]=np.rint(c[...,3]+255*f)
    b,g,r=c[...,:3].astype(float).transpose(2,0,1)
    c[...,4]=np.where((b>g*1.16)&(b>r*1.38)&(b>15),255,0)
    if STEP=='trial':
        print('bounds',bounds(c[...,3]>6,1,64),'blue',c[(c[...,4]>128)&(c[...,3]>242),2::-1].mean(0))
        proof(c)
        return
    p=Pack()
    for t,frames in TABLES.items():
        for i in frames:
            p.add(NAME,32,t,8,i,c,0,0,(W,H),(ox+M,oy+M))
    # Keep the pre-revision trim box, including any empty rows above the skull.
    before=open(PATH+'pass1.hds','rb').read()
    x,y,w,h=struct.unpack_from('<4i',before,36)
    key=next(iter(p.found))
    left,top,width,height,at,info=p.found[key]
    print('automatic trim',left,top,width,height)
    assert left==x and width==w and top+height==y+h
    assert abs(top-y)<=3 and c[:64+y,:,3].max() < 128
    pixels=c[64+y:64+y+h,64+x:64+x+w]
    p.found[key]=(x,y,w,h,at,info)
    p.blob=bytearray(pixels[...,:4].tobytes()+pixels[...,4].tobytes())
    p.save(NAME)
    proof(c,True)
    # Mission building, no construction stages or emitter positions.

def check():
    import subprocess
    data=open(K.R+'bin/HD/holding_pen.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,1)
    v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20)
    assert (w,h,v)==K.raw_hash(L,im) and m==0 and o+cw*ch*5==len(data)
    px=np.frombuffer(data,np.uint8,4*cw*ch,o).reshape(ch,cw,4).astype(int)
    mask=np.frombuffer(data,np.uint8,cw*ch,o+4*cw*ch).reshape(ch,cw,1).astype(int)
    assert data[:56]==open(PATH+'pass1.hds','rb').read(56)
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
    states=np.vstack([np.hstack([original,blue]),np.hstack([original,tile(True)])])
    K.png(PATH+'states.png',states.shape[1],len(states),states.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    PATH+'states.png','--out',DESIGN+'states.jpg'],check=True)
    result=np.vstack([np.hstack([original,blue]),np.hstack([blue,tile(True)])])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='trial':
    pack()
if STEP in ('pack','render'):
    pack()
    check()
