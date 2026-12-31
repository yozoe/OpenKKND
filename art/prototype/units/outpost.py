"""Outpost. Wasteland model. Queue block, preview, transport, castle, motion, pack."""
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
def bitmap(file):
    im=bpy.data.images.load(file,check_existing=False)
    w,h=im.size
    p=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(p)
    bpy.data.images.remove(im)
    return (p.reshape(h,w,4)[::-1,:,:3]*255).astype(np.uint8)

def jpg(n,a):
    png(path+n+'.png',np.clip(a,0,255).astype(np.uint8))
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path+n+'.png','--out',D+n+'.jpg'],check=True)

def resize(a,h,w):
    return a[np.arange(h)*len(a)//h][:,np.arange(w)*a.shape[1]//w]

def raw(d,i):
    x,y,w,h,o=struct.unpack_from('<4iI',d,36+36*i)
    a=np.frombuffer(d,np.uint8,4*w*h,o).reshape(h,w,4)
    m=np.frombuffer(d,np.uint8,w*h,o+4*w*h).reshape(h,w)
    return x,y,np.dstack((a,m))

def companion():
    row=np.full((540,1560,3),(209,170,114),np.uint8)
    for n,i,x in [('drillrig',3,280),('cannon_tower',3,790),('mobile_outpost',46,1290)]:
        d=open(K.R+'bin/HD/'+n+'.hds','rb').read()
        _,_,p=raw(d,i)
        y=510-len(p)
        x-=p.shape[1]//2
        dst=row[y:y+len(p),x:x+p.shape[1]]
        dst[:]=p[...,2::-1]+dst*(1-p[...,3:4]/255)
    return row

def proof(n,pic):
    art=bitmap(D+'gameview.png')
    art=resize(art[:,:int(art.shape[1]*.64)],568,532)
    orig=np.full((H,W,3),(209,170,114),np.uint8)
    ox,oy,idx,_=frame(1200,0)
    orig[Y-oy:Y-oy+len(idx),X-ox:X-ox+idx.shape[1]][idx>0]=pal[idx[idx>0]]
    orig=orig.repeat(4,0).repeat(4,1)
    jpg(n,np.vstack((np.hstack([art,orig[120:688,72:586],pic[120:688,72:586]]),companion())))

def vehicle(k,col):
    # Import the live vehicle definition without running its command-line driver.
    sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
    saved=sys.argv[-1]
    sys.argv[-1]='geometry'
    import mobile_outpost as mobile
    sys.argv[-1]=saved
    sc=bpy.context.scene
    before=set(sc.objects)
    mobile.build(2)
    made=list(set(sc.objects)-before)
    for ob in made:
        assert any(n.type=='ATTRIBUTE' for n in ob.active_material.node_tree.nodes), ob.name
    def rot(deg):
        a=radians(deg)
        return np.array([[cos(a),sin(a)],[-sin(a),cos(a)]])
    # The track bogies pivot independently about their sliding axle.
    for ob in made:
        # Bake the vehicle object's pixel scale into both mesh and bevels.
        for mod in ob.modifiers if k<6 else ():
            if mod.type=='BEVEL':mod.width*=PX
        me=ob.data
        p=np.empty(len(me.vertices)*3,np.float32)
        me.vertices.foreach_get('co',p)
        # vehicles.Mesh stores vertices in original pixels and scales the object.
        p=p.reshape(-1,3)
        tracks=np.abs(p[:,0])>23.25
        if k>=5:p[tracks]=[0,0,10]
        sign=np.sign(p[tracks,0:1])
        uv=p[tracks,:2]-sign*[29.05,0]
        uv[:,1]*=[1,1,.94,.78,.58,.02,.02][k]
        uv=uv@rot([-59,-90,-117,-117,-117,-117,-117][k])
        uv+=sign*np.array([(32,-14),(36,-14),(41,-10),(30,-8),(20,-6),(0,0),(0,0)][k])
        p[:,:2]=p[:,:2]@rot(-31)
        if k<5:p[tracks,:2]=uv
        p[:,1]*=.63/SE
        if k==6:p[:,2]*=.91
        me.vertices.foreach_set('co',(p*PX).ravel())
        me.update()
    # Fit to the original projected contact rectangle. The first pose is not
    # the parked vehicle: its tracks have already swung half way out.
    verts=np.array([tuple(v.co) for ob in made for v in ob.data.vertices])/PX
    xy=verts@np.array([[1,0],[0,-SE],[0,-CE]])
    ox,oy,a,_=frame(0,min(5,k))
    sx,sy=np.array(a.shape[::-1])/np.ptp(xy,axis=0)
    shift=ground(col*W+X-ox-sx*xy[:,0].min(),Y-oy-sy*xy[:,1].min())
    if k==6:
        shift=ground(col*W+X, Y+26)
        sx,sy=1.055,.98
    for ob in made:
        ob.location=shift
        ob.scale=(sx,sy,sy)

def build(k,col):
    rng=np.random.default_rng(52)
    broken=k==19
    blue=material('enamel',(.016,.071,.289),.55,.24,.62,9)
    band=material('trim',(.026,.098,.361),.49,.32,.54)
    iron=material('frame',(.079,.073,.066),.56,.51,.42)
    steel=material('outpost steel',(.21,.202,.196),.52,.4,.3)
    dark=material('black',(.009,.007,.006))
    concrete=material('precast',(.194,.182,.17),.88,0,.38,9,.27)
    stone=material('aggregate',(.255,.235,.218),.85,0,.36,11,.23)
    red=material('paint',(.435,.009,.004),.48,.15)
    dust=material('dust',(.215,.124,.064),.96,0,.63)
    rust=material('oxide',(.16,.04,.012),.86,.13,.56)
    white=material('outpost canvas',(.4,.39,.36),.85)
    lens=material('ruby',(.114,.008,.004),.43,.31,.65,8)
    bs=lens.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(1,.006,.001,1)
    bs.inputs['Emission Strength'].default_value=.008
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
    faded=material('faded',(.037,.101,.286),.66,.27,.59,12)
    navy=material('patch',(.012,.046,.179),.72,.21,.62,9)
    clinker=material('broken chip',(.116,.109,.097),.96,0,.65,11)
    sack=material('hessian',(.182,.116,.062),.98,0,.47,9)
    # Use local space for the cast paint texture so that larger slabs keep
    # the same flake size as the small cover plates.
    for m in (blue,band,faded,navy):
        nodes=m.node_tree.nodes
        noise=next(n for n in nodes if n.type=='TEX_NOISE')
        if not noise.inputs["Vector"].is_linked:
            coord=nodes.new('ShaderNodeTexCoord')
            m.node_tree.links.new(coord.outputs['Object'],noise.inputs['Vector'])
            noise.inputs['Scale'].default_value=4.35
            noise.inputs['Detail'].default_value=3
    paving=material('ramp',(.173,.158,.146),.9,0,.42,11,.22)
    def bolt(x,y,z,wall=False):
        tube((x,y,z),(x,y-.32,z) if wall else (x,y,z+.32),.47,steel,6,.04)
    deep=material('old cobalt',(.008,.032,.128),.72,.25,.38,10)
    washed=material('sun bleached',(.059,.139,.342),.64,.25,.34,11)
    def plate(x,y,z,w,l,c):
        box(x,y,z,w-.3,l-.32,.5,c,.09)
        for s in (-1,1):
            for t in (-1,1):
                u,v=x+s*(w/2-1),y+t*(l/2-1)
                fleck(u,v,z+.52,clinker if s==t else c,1.05,.8)
                bolt(u,v,z+.52)
            for j in range(4):
                u=x+rng.uniform(-w*.38,w*.38)
                v=y+s*(l*.5-rng.uniform(.38,.63))
                fleck(u,v,z+.53+j*.008,[clinker,steel,rust,steel][j],rng.uniform(1.4,4.2),rng.uniform(.45,1.15))
    def breach(x,y,z,w,h):
        # Ragged spall, exposed cage and bent ends in the blasted recess.
        nonlocal rng
        remember=rng
        rng=np.random.default_rng(int(100*z))
        contour=[]
        for t in np.arange(19)*2*pi/19:
            r=rng.uniform(.66,1.24)
            contour.append((w*r*cos(t)+.22*h*sin(t),h*r*sin(t)))
        for j,m in enumerate([clinker,iron,dark]):
            mesh([(x+u*(1.28-.19*j),y-j*.07,z+v*(1.28-.19*j)) for u,v in contour],[tuple(range(19))],m,0)
        for u,v in contour[::2]:
            tube((x+u,y-.12,z+v),(x+1.2*u,y-.33,z+1.22*v),(.59,.27),stone if u>0 else clinker,6)
        for s in (-1,1):
            u=x+s*.38*w
            tube((u,y-.22,z-h*.92),(u,y-.38,z+.16*h),.3,rust)
            tube((u,y-.38,z+.16*h),(u+s*.8,y-1.2,z+h*.7),.28,steel)
            tube((x-w*.8,y-.4,z+s*h*.28),(x+w*.84,y-.45,z+s*h*.26),.24,rust)
        rng=remember
    def bag(x,y,z,w):
        loops=[]
        for u,r in [(-1,.38),(-.82,.94),(-.36,1.06),(.3,.95),(.76,1),(1,.42)]:
            loops.append([(x+w*u,y+2.4*r*cos(a),z+1.44*r*sin(a)+.23*u) for a in np.arange(12)*pi/6])
        loft(loops,sack,.14)
        tube((x-w,y-1.85,z),(x+w,y-1.85,z),.14,dust)
    def crown():
        nonlocal group
        starts={key:len(v) for key,(v,_) in pieces.items()}
        drum(88,91,14,iron)
        drum(90,95,16,blue,32)
        for j in range(8):
            a,b=j*pi/16,(j+1)*pi/16
            drum(95+14*sin(a),95+14*sin(b),(13.2*cos(a),max(.1,13.2*cos(b))),lens,32)
        for i in range(16):
            group=shaft@R(i*22.5)
            box(0,-15.84,90.25,5.88,.67,4.56,[blue,navy,faded,blue,band][i%5])
            for s in (-1,1):
                fleck(2*s,-16.19,92,rust,1.44,2,True)
                bolt(2*s,-16.22,92.6,True)
                fleck(s,-16.23,94.2,steel,2.4,.8,True)
            for j in range(8):
                def arc(t):return (0,-13.26*cos(t),95+14.13*sin(t))
                tube(arc(j*pi/16),arc((j+1)*pi/16),.152,iron,6,0)
        group=shaft
        for a in (.29,.61,.93,1.23):
            drum(94.88+14*sin(a),95.16+14*sin(a),13.28*cos(a),iron,32)
        for i in range(4):
            # Four tapering armour ribs. Only the last short segment turns up.
            group=shaft@R(i*90+36)
            profile=[(14.55,94.6,4.4),(14,99,4.3),(12.4,103,4.1),
                     (9.65,106.45,3.75),(6.5,108.7,3),(4,109.95,2.05),(4.08,113,1.9)]
            if i==2:
                group=shaft@R(177)
                profile[-1]=(4.65,115.4,1.24)
            if i==3:profile[-1]=(3.97,116.2,1.65)
            if i in (1,3):
                profile[:4]=[(14.1,94.6,5),(13.65,99,5.05),(12.05,103,4.7),(9.45,106.45,4.2)]
            def rib(t,x,h):
                j=min(5,int(t))
                r,z,w=np.array(profile[j])*(1-t+j)+np.array(profile[j+1])*(t-j)
                a=np.interp(t,range(7),[0,.27,.54,.83,1.13,.48,0])
                return V((w*x,-r-h*cos(a),z+h*sin(a)))
            def strip(a,b,width,lo,hi,m):
                loft([[rib(t,x*width,h) for x,h in [(-1,hi),(1,hi),(1,lo),(-1,lo)]]
                      for t in np.linspace(a,b,13)],m,.12)
            strip(0,6,1,-1.48,1.42,navy)
            for j in range(3):
                strip(2*j+.045,2*j+1.96,.96,1.35,1.91,[blue,band,faded][j])
                for t in [2*j+.28,2*j+(1.36 if j==2 else 1.72)]:
                    p=rib(t,-.72 if j%2 else .72,1.55)
                    d=rib(t,0,1)-rib(t,0,0)
                    tube(p+d*.3,p+d*.45,.66,rust,7,0)
                    tube(p+d*.4,p+d*.62,.39,steel,6,0)
                    for m in (steel,rust):
                        q=p+V((rng.uniform(-.4,.4),0,0))+d*.41
                        e=V((0,d.z,-d.y))
                        pts=[q+V((rng.uniform(.25,1)*cos(t),0,0))+e*(sin(t)*rng.uniform(.5,2)) for t in np.arange(10)*pi/5]
                        if j!=2 or t<5:mesh(pts,[tuple(range(10))],m,0)

        group=shaft
        drum(108,110,3,iron)
        # The back of the cap is shallower, leaving the two lugs above the shell.
        axis=shaft@R(28)
        inverse=axis.inverted()
        for key,(verts,_) in pieces.items():
            for j in range(starts.get(key,0),len(verts)):
                v=inverse @ (verts[j]/PX)
                if v.y>0:
                    v.y*=.63-.23*min(1,max(0,(v.z-95)/12))
                else:
                    v.y*=.98
                # Narrow shoulders above the belt, with a recessed socket between the lugs.
                h=v.z*CE+v.y*SE
                if h>70 and v.z<113 and abs(v.x)<3:
                    v.z-=min(2.8,(h-70)*.86)*min(1,(3-abs(v.x))*.8)
                u=min(1,max(0,(h-62)/6))
                v.x*=1-u*(.165 if v.x>0 else .13)
                if h>70 and abs(v.x)>2:
                    v.z+=min(2.5,(h-70)*.9)*min(1,(abs(v.x)-2)/3)*max(0,min(1,(115-v.z)/3))
                # Asymmetric shoulders and two offset tips traced from table 1200.
                high=CE*v.z+SE*v.y-18
                tip=min(1,max(0,(high-50)/4))
                v.x+=tip*np.interp(v.x,[-13,-8,-6,-4,-1,0,1,3,5,9],[0,-1.1,-1.1,-.64,0,.37,.22,0,0,0])
                if v.x< -5.5 and high<56:
                    v.z+=1.85*max(0,1-abs(v.x+8)/3.2)*min(1,max(0,(high-50)/3))
                if v.x<0:
                    v.x+=.29*tip*max(0,1-abs(v.x+2)/3)
                else:
                    v.x-=.61*min(1,max(0,(high-55)/2))*max(0,1-abs(v.x-1)/3)
                v.x*=np.interp(high,[32,35,39,43,46,48,51],[.82,.947,1.012,.98,.96,.933,1])
                v.z+=min(2.65,max(0,(39-high)*.31))
                if k==8:
                    # The rigid crown tilts on the telescoping shaft while lifting.
                    v.z-=(15.28-.21*v.x)/CE
                    v.x-=7.27+.205*(high-41)
                    v.z+=min(1.43,max(0,(high-53)*.5))*min(1,abs(v.x+9)/3)
                    side=min(1,max(0,(abs(v.x+10)-4)/4))
                    lift=min(1,max(0,(high-46)/5))
                    v.x+=lift*(side*(.51 if v.x>-10 else -.44)-.42*(1-side))
                    if v.x< -14:
                        v.x+=.38*min(1,max(0,(high-54)/2))
                    if v.x>-6:
                        v.z+=lift*.53
                    # Keep the front rim clear of the octagonal telescoping sleeve.
                    verts[j]=(v+V((0,-CE,SE))*10)*PX
                else:
                    verts[j]=(axis @ v)*PX
    def mast(j):
        nonlocal group
        group=I
        drum(108,110,4.4,steel)
        drum(110,120,2.1,iron)
        drum(120,161,1,steel)
        drum(160,162.2,1.35,blue)
        # The diamond and the curled inner stroke share the cloth's UV grid.
        cloth=material('old sail',(.71,.68,.61),.95,0,.33,13)
        fabric=cloth.node_tree.nodes['Principled BSDF']
        fabric.inputs['Emission Color'].default_value=(1,.97,.87,1)
        fabric.inputs['Emission Strength'].default_value=.178
        ink=material('indigo',(.011,.042,.172),.84,0,.55,29)
        width=[9,12,21,22,23,17,12,9][j]
        N,M=80,56
        def point(i,l):
            u,v=i/N,l/M
            wave=sin(7*u-j*pi/4)
            tear=max(0,(u-.82)/.18)*(1.15*sin(22*v)+.65*sin(59*v)+.4*sin(119*v)-.72)
            return (.85+width*u+u*(v-.5)+tear, u*wave*2.2+.45*sin(14*u+v*3-j*.785),
                    159-25*v-u*([12,10,7,2,-7,0,4,10][j]+wave*3)+.48*sin(17*u-j*.785)*u)
        for i in range(N):
            for l in range(M):
                u,v=(i+.5)/N,(l+.5)/M
                a,b=(u-.493)*2.72,(v-.484)*2.81
                d=(abs(a+b)**6+abs(a-b)**6)**(1/6)
                # A tapered crook with its short return pointing down the hoist.
                hook=((a-.045)**2+(b+.115)**2<.198**2 and (a>.037 or b<-.112)
                      and (a-.045)**2+(b+.115)**2>.045**2)
                hook |= -.09<b<.34 and abs(a-.117+.52*b)<.128-.11*b
                m=ink if .635<d<1.02 or hook or u>.641+.017*sin(v*12) and d>1.075 else cloth
                if u>.94+.035*sin(v*47) and l%11<2:continue
                if (v<.042 or v>.945 or u>.82) and rng.random()<.21:m=iron if m==ink else steel
                mesh([point(i,l),point(i,l+1),point(i+1,l+1),point(i+1,l)],[(0,1,2,3)],m,0)
        for z in (134,158):drum(z,z+1.3,1.4,iron)
        # Dish pivot directly above the low forward bastion.
        group=T((-27,-15,30.5))@R([24,-21,-66,-111,-156,-190,-246,-291][j])
        red=material('oxblood mount',(.26,.017,.009),.63,.24,.48,12)
        drum(-3.5,0,3,iron)
        drum(0,2,4.2,red)
        for s in (-1,1):
            # Paired rear counterweights remain visible behind the edge-on reflector.
            tube((2.4*s,0,8),(2.4*s,7.7,5.8),1.35,red)
            tube((2.4*s,6.2,6.1),(2.4*s,8.2,5.7),1.6,red)
            tube((3*s,0,1),(3*s,0,14.75),1.7,red)
            tube((3*s,0,14.75),(5*s,0,14.75),1.35,steel)
        group=group@T((0,0,14.75))@Matrix.Rotation(radians(75),4,'X')
        drum(-1,1,4,iron)
        reflector=material("reflector",(.74,.72,.67),.61,.19,.41,10)
        backing=material("reflector back",(.67,.65,.59),.68,.16,.44,9)
        for mat in (backing,reflector):
            bs=mat.node_tree.nodes["Principled BSDF"]
            bs.inputs["Emission Color"].default_value=(.94,.91,.86,1)
            bs.inputs["Emission Strength"].default_value=.286
        for i in range(6):
            a,b=i*2,(i+1)*2
            for h,m in [(0,backing),(.68,reflector)]:
                ring=lambda r:[(r*cos(t),r*sin(t),h+r*r/36) for t in np.arange(32)*pi/16]
                mesh(ring(a)+ring(b),[(n,n+32,32+(n+1)%32,(n+1)%32) for n in range(32)],m,0)

        for a in np.arange(32)*pi/16:
            tube((12*cos(a),12*sin(a),4.33),(12*cos(a+pi/16),12*sin(a+pi/16),4.33),.46,steel,8,0)
        for t in np.arange(8)*pi/4:
            for r in range(0,12,3):
                def spoke(d):return (d*cos(t),d*sin(t),.72+d*d/36)
                tube(spoke(r),spoke(r+3),.16,steel,6,0)
                tube(V(spoke(r))-V((0,0,.78)),V(spoke(r+3))-V((0,0,.78)),.32,steel,6,0)
        drum(0,10,.68,iron)
        drum(9,11,1.64,steel)
    if 11<=k<=18:
        mast(k-11)
    if k<=6:
        vehicle(k,col)
        if k<6:
            if k in (1,2,3):
                group=T((-1,-9,0))
                for sign in (-1,1):
                    x,y=[(36,-11),(41,-8),(30,-6)][k-1]
                    a=V((sign*15,-sign*8,9))
                    b=V((sign*x,sign*y,9))
                    tube(a,b,4.4,steel)
                    tube(a,a.lerp(b,.59),5.2,iron)
                    tube(a.lerp(b,.48),a.lerp(b,.57),5.5,band)
            else:return
    if k==6:
        group=T((0,-8,0))@base
        box(0,-22,4,16,6,13,blue)
        box(0,-25.4,4,13,1,11,dark)
        box(0,-23,16,18,6,3,band)
        box(0,-4,27,9,29,2,blue)
    if 7<=k<=9 or broken:
        group=base
        outline=[(-23,-23),(23,-23),(26,14),(7,29),(-25,14)]
        prism(outline,0,21,concrete)
        prism(outline,20,6,blue,.46)
        box(0,-23,0,24,4,17,dark)
        box(0,-24,17,26,4,7,blue)
        for i in range(5):
            for j in range(5):
                paint=[deep,blue,washed,blue,deep,washed,blue][(3*i+j*5)%7]
                if k==7 and (i in (0,4) or (j in (0,4) and i!=2) or (i==1 and j==2)):
                    paint=stone if (i+j)%2 else concrete
                plate(-18+9*i,-18+8*j,26.03,9,8,paint)
        for i in range(3):
            x=(i-1)*8
            box(x,-26.1,17,7.7,.44,6.8,[blue,faded,navy][i])
            for u in (-3,3):
                bolt(x+u,-26.34,22,True)
                fleck(x+u,-26.4,21,rust,1.2,2.7,True)
        box(0,-26.45,19,7,.55,2,steel)
        box(0,-26.77,19.3,6,.17,1.35,iron)
        for j in range(4):box(0,-25.12,14+.7*j,16,.22,.34,iron)
        for x in (-7,7):box(x,-25.11,0,.46,.36,16,iron)
        group=base@T((25,-6,0))@R(90)
        for j in range(3):
            for t in np.arange(24)*pi/12:
                def loop(t):return (2.8*cos(t)+j*.54,-2-j*.57,14+(6-j*.46)*sin(t))
                tube(loop(t),loop(t+pi/12),.42,dark,8,0)
        box(0,-2,19,2,4,2,steel)
        for j in range(3):bag(3+j%2,-4,1.6+j*2.55,4.3)
        tube((-11,-5,2.4),(-4,-5,2.4),2.5,sack)
        for u in (-10,-6):tube((u,-5,2.4),(u+.7,-5,2.4),2.64,iron)
        group=base
        for j in range(2):bag(-16,5,28+j*2.52,4.4)
        for s in (-1,1):
            box(10*s,-25,0,4,3,17,blue)
            vent(10*s,-26.4,8,3.7)
            box(15*s,-6,26.03,8,21,.45,band)
            box(15*s,-7,26.5,5,10,.35,iron)
            for j in range(6):box(15*s,-11+j*1.6,26.86,4,.6,.48,steel)
        for i in range(34):fleck(rng.uniform(-17,17),rng.uniform(-22,-17),26.03,iron if i%3 else rust)
        for n,(x,y,h) in enumerate([(-27,8,35),(2,28,32),(28,15,31),(18,-23,41),(-18,-21,23)]):
            tower=base@T((x,y,0))
            if k==7:h=[20,15,29,30,27.5][n]
            if k==8:h-=7 if n==3 else 0
            group=tower
            box(0,0,0,14,14,h-5,concrete,.56)
            for z in range(0,int(h)-6,8):box(0,0,z,14.25,14.25,.63,iron)
            for s in (-1,1):
                box(s*6,-7,0,1.45,.84,h-5,stone)
                box(7,s*6,0,.84,1.45,h-5,stone)
            for a in (0,90,-90) if n==4 else (0,90):
                group=tower@R(a)
                hatch(-7,8)
                if h>30:vent(0,-7,19)
                for u in (-5,5):
                    for z in range(6,int(h)-7,9):
                        fleck(u,-7.17,z,rust,1.4,5,True)
                        bolt(u,-7.2,z+1,True)
                for j in range(14):fleck(rng.uniform(-6,6),-7.16,rng.uniform(1,6),dust,2,3,True)
                if (n>=2 and (n!=4 or a!=90) or n==0 and a==0):
                    loft([[(u,v,z) for u,v in [(-4,-r),(4,-r),(4,-7),(-4,-7)]] for z,r in [(0,15 if n!=2 else 14),(16,9)]],blue,.32)
                    radius=15 if n!=2 else 14
                    for j in range(3):
                        z=j*5.33
                        def face(u,v,d):return (u,-radius+(radius-9)*v/16-d,v)
                        loft([[face(u,v,d) for u,v in [(-3.8,z+.2),(3.8,z+.2),(3.8,z+5.2),(-3.8,z+5.2)]] for d in (0,.38)],[deep,blue,washed][j])
                        for u in (-2.9,2.9):
                            bolt(*face(u,z+3.5,.43),True)
                            for m in (rust,steel,dust if j==0 else iron):
                                v=z+rng.uniform(.6,4.4)
                                pts=[face(u*1.15+rng.uniform(.18,.61)*cos(t),v+rng.uniform(.72,2.05)*sin(t),.44) for t in np.arange(10)*pi/5]
                                mesh(pts,[tuple(range(10))],m,0)
                if a==0:
                    for u in (-5.1,4.9):
                        for j in range(3):fleck(u,-7.25,5+j*2,dust,2.8,4.4,True)
                if broken and a==0 and n in (2,3,4):breach(1,-8,min(21,h-7),4,5)
            group=tower
            box(0,0,h-6,16,16,6,stone,.48)
            if n!=4 and (k>=9 or (k==8 and n in (1,2))):
                for i in range(4):
                    group=tower@R(90*i)
                    box(0,-6.5,h,16,3,2.6,concrete)
                    bh=[5.65,4.7,5.5,5.2,3.6][(i+2*n)%5]
                    if broken and (i+n)%3==0:bh=1.45
                    poly=[(3,-8),(7.4,-8),(8,-7),(8,-3),(5,-3),(5,-5),(3,-5)]
                    loft([[(u,v,h+2.56+dz*(bh-.43*((u+v)%3))) for u,v in poly] for dz in (0,1)],stone,.26)
                    for j in range(8):
                        fleck(rng.uniform(-6,6),-8.06,h-rng.uniform(.5,4),clinker,2,2,True)
                        fleck(rng.uniform(-7,7),rng.uniform(-7,-5),h+2.63,stone if j%3 else clinker,2.1,1.2)
                    for u in (-4.5,3):
                        fleck(u,-8.15,h-4,rust,1.27,4.2,True)
                    for j in range(2):box(-3.2+j*4,-.1,h+.04,.17,9,.08,clinker,.01)
                    box(0,-8,h-.12,15.5,.27,.35,clinker,.04)
                    box(3,-8.02,h+2.52,.27,.22,bh-.35,clinker,.04)
                    for u in (-5.7,-2.8,2.8):fleck(u,-8.07,h+1,clinker,1.6,1.4,True)
                    if (i+n)%3==0:
                        breach(4,-8.06,h-2,1.65,2.6)
                    for j in (-4,1):box(j,-8.04,h-5.8,.18,.19,5.72,clinker,.02)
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
                box(2.64,-11.33,26,1.6,.95,62,stone)
                for z in range(30,87,9):
                    fleck(.55,-11.34,z,stone,1.9,5.1,True)
                    fleck(3,-11.82,z+1,concrete,1.39,6,True)
                    fleck(-2.9,-11.35,z,clinker,1.42,4.4,True)
                    fleck(1.68,-11.37,z-1,rust,.73,3.5,True)
                if broken and i in (0,1,7):
                    breach(0,-12.2,{0:57,1:68,7:44}[i],4.2,13 if i==0 else 7)
                    fracture(1,-12.28,56+i,5,17)
            group=shaft
            crown()
    if k in (6,7,8,9,19):
        group=base@pivot((0,-56,0),8,'X')@Matrix(((1,0,0,0),(.1,1,0,-1.05),(0,0,1,0),(0,0,0,1)))
        if broken:
            corner=[(-22,-53.8),(-19.3,-54.2),(-19.6,-56.1),(-17,-57),(-16.1,-58.83)]
            prism(corner+[(14,-58.83),(14,-21),(-22,-21)],.15,1.2,iron)
        else:
            box(-4,-40,.15,36,38,1.2,iron)
        for j in range(3):
            y=-52.6+12.6*j
            if broken and j==0:
                # A spalled opening bounded by chipped aggregate and a recessed steel mat.
                rim=corner+[(14,-58.83),(14,-46.37),(-22,-46.37)]
                pit=[(-1,-54),(1,-54.4),(1.7,-55.4),(3.6,-54.7),(5,-55.1),
                     (7,-52.8),(5.1,-50.1),(1.5,-49.7),(-.6,-51)]
                # Triangulate the slab with its hole before raising the reveals.
                from mathutils.geometry import tessellate_polygon
                rings=[[V((x,y,2.31)) for x,y in loop] for loop in (rim,pit[::-1])]
                vertices=sum(rings,[])
                triangles=tessellate_polygon(rings)
                if isinstance(triangles[0][0],V):
                    triangles=[tuple(vertices.index(v) for v in face) for face in triangles]
                mesh(vertices,triangles,paving,0)
                for loop,m in ((rim,paving),(pit,clinker)):
                    for (x1,y1),(x2,y2) in zip(loop,loop[1:]+loop[:1]):
                        mesh([(x1,y1,1.35),(x2,y2,1.35),(x2,y2,2.31),(x1,y1,2.31)],[(0,1,2,3)],m,0)
                for u in (1,3,5):tube((u,-56,1.85),(u,-49,1.85),.18,rust,8)
                for v in (-53.4,-51.5):tube((-2,v,1.68),(8,v,1.68),.17,steel,8)
            else:
                box(-4,y,1.35,36,12.46,.96,paving,.22)
            for s in (-1,1):
                x=-4+s*8.7
                box(x,y,2.32,2.15,12.44,.16,red if k>=9 else concrete,.04)
                for v in (-4,4):
                    if not (broken and y<-50 and s<0 and v<0):
                        drum(2.3,2.56,.48,iron,6,-4+s*17,y+v)
                for i in range(6):
                    v=y+rng.uniform(-5,5)
                    fleck(x+s*6,max(-54,v) if broken and s<0 else v,2.34,dust if i%2 else concrete)
                for j in range(11):
                    fleck(x+rng.choice([-1,1])*.91,y+rng.uniform(-5.7,5.7),2.51,concrete,1.34,rng.uniform(.6,2.45))
                for j in range(5):
                    v=y+rng.uniform(-5,5)
                    fleck(x+s*7.5,max(-53,v) if broken and s<0 else v,2.34,iron,1,1.5)
        if broken:
            def split_line(points,width):
                for i,(p,q) in enumerate(zip(points,points[1:])):
                    r=width*(1-.64*i/len(points))
                    tube((*p,2.325),(*q,2.325),(r,r*.84),dark,5,0)
            split_line([(-19,-55),(-16,-53),(-16.5,-51),(-14,-50),(-11,-46),(-8,-45),(-9,-42),(-5,-40)],.235)
            split_line([(-16.5,-51),(-18,-49),(-17.6,-47),(-21,-44)],.145)
            split_line([(-1,-54),(-4,-53),(-7,-55),(-9,-54.7),(-11,-58)],.17)
            split_line([(5,-50.2),(8,-49),(7,-46),(11,-44),(10,-42),(13,-39)],.19)
            split_line([(11,-44),(12,-45.6),(14,-46)],.12)
    if k in (6,7,8,9,19):
        group=base@pivot((0,-56,0),8,'X')@Matrix(((1,0,0,0),(.1,1,0,-1.05),(0,0,1,0),(0,0,0,1)))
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
            mark('weld',(22,-30,27))
            mark('weld',(28,7,26))
        else:
            group=shaft@R(22.5)
            mark('weld',(-3.8,-11.3,68))
            group=base
            mark('weld',(-12,-26,18))
            mark('weld',(23,-30,32))
        for (mat,b),(verts,faces) in pieces.items():
            obj=mesh_object('construction '+mat.name,verts,faces,mat,False)
            obj.location=ground(col*W+X,Y+18)
            if b:
                mod=obj.modifiers.new('rolled','BEVEL')
                mod.width,mod.segments=b*PX,2
        pieces=permanent
    shift=ground(col*W+X,Y+18)
    sx=sy=1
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

def contour(alpha,k=9):
    ox,oy,idx,_=frame(*keys[k])
    original=np.zeros((H,W),bool)
    original[Y-oy:Y-oy+len(idx),X-ox:X-ox+idx.shape[1]]=idx>0
    def edge(mask):
        inside=mask.copy()
        for ax in (0,1):
            for d in (-1,1):inside&=np.roll(mask,d,ax)
        y,x=np.where(mask & ~inside)
        x,y=x/4-X,y/4-Y
        return np.stack((x,y),1)[(abs(x)<25)&(y< -22)]
    a,b=edge(original.repeat(4,0).repeat(4,1)),edge(alpha>=128)
    for p,q in ((a,b),(b,a)):
        # Below -34 the grooved shaft and rear battlements meet the rim.
        p=p[p[:,1]<(-32 if k==8 else -34)]
        dist=np.sqrt(((p[:,None]-q)**2).sum(-1).min(1))
        print('contour',k,dist.max(),p[dist.argmax()],p[dist>1][:24].tolist(),flush=True)

if step=='block' or step.startswith('onion'):
    sc=reset()
    short_shadows()
    pose=8 if step.startswith('onionLift') else 9
    build(pose,0)
    grey=material('block',(.26,)*3,var=0,bump=0)
    for ob in sc.objects:
        if step=='block' and ob.type=='MESH':ob.data.materials[0]=grey
    camera(sc,W,H,4)
    render(sc,'outpost_'+step+'.png',4,True)
    a=load(path+step+'.png',1.15,1.15,1.37)
    orig=np.full((H,W,3),180,np.uint8)
    ox,oy,idx,_=frame(*keys[pose])
    orig[Y-oy:Y-oy+len(idx),X-ox:X-ox+idx.shape[1]][idx>0]=pal[idx[idx>0]]
    orig=orig.repeat(4,0).repeat(4,1)
    pic=a[...,2::-1]+180*(1-a[...,3:4]/255)
    mix=a[...,2::-1]*.54+orig*(1-.54*a[...,3:4]/255)
    if step!='block':
        contour(a[...,3],pose)
        top,left=(200,208) if pose==8 else (140,236)
        crop=lambda p:p[top:top+140,left:left+168].repeat(3,0).repeat(3,1)
        jpg(step+'-detail',np.hstack([crop(p) for p in (orig,mix,pic)]))
        if pose==9:proof(step+'-proof',pic)
        sys.exit()
    png(path+'outline.png',np.hstack([p[128:676,100:560] for p in (orig,mix,pic)]).astype(np.uint8))
    subprocess.run(['sips','-s','format','jpeg',path+'outline.png','--out',D+'outline.jpg'])
    proof("block-proof",pic)
    sys.exit()
sheets={0:list(range(6)),6:[6,7,8,9,19],11:list(range(11,19))}
def draw(step):
    preview=step in ('preview','pass2')
    first={'transport':0,'castle':6,'motion':11}.get(step,-1)
    stages=sheets.get(first,[9,19,14])
    sc=reset()
    if first!=0:short_shadows()  # Match the parked mobile unit on the unfolding sheet.
    for i,k in enumerate(stages):
        before=set(sc.objects)
        build(k,i)
        if first==11:
            for obj in set(sc.objects)-before:
                obj.location+=ground(i*(80-W)+46-X,96-Y)
    width=W*len(stages)
    if first!=11:
        mesh_object('soil',[(-20,-40,0),(width*PX+20,-40,0),(width*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    if first==11:camera(sc,80*len(stages),120,4)
    else:camera(sc,width,H,3 if preview else 4)
    suffix=step+"-render" if preview else str(first)
    if step=='measure':return
    render(sc,'outpost_'+suffix+'.png',3 if preview else 6,True)
    if step=='castle':
        with open(fxfile,'w') as out:
            print(*effects,sep='\n',file=out)
    if preview:
        a,b,c=np.split(load(path+suffix+'.png',1.15,1.15,1.37),3,axis=1)
        def compose(p):
            rgb=p[...,2::-1]+[209,170,114]*(1-p[...,3:4]/255)
            return c[...,2::-1]+rgb*(1-c[...,3:4]/255)
        proof(step,resize(compose(a),4*H,4*W))
        jpg(step+'-damage',np.hstack([compose(a),compose(b)]))

# All populated lookups. 1048 is empty. The three plant poses alias deploy 6..8.
tables={0:list(range(9)),1136:[19]*50,1200:[9],1232:[6],1236:[7],1240:[8],1328:[10]}
for t in range(1040,1104,4):
    if t!=1048:tables[t]=list(range(11,19))

def pack():
    cells={}
    for first,stages in sheets.items():
        n=len(stages)
        sheet=load(path+str(first)+'.png',vivid=1.15,contrast=1.15,blue=1 if first==0 else 1.37)

        if first==11 and sheet.shape[0]==480:
            sheet=np.hstack([np.pad(cell,((8,248),(136,200),(0,0))) for cell in np.split(sheet,n,axis=1)])
        assert sheet.shape==(4*H,n*4*W,5)
        for j,c in enumerate(np.split(sheet,n,axis=1)):
            cells[stages[j]]=c.copy()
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
    grey=ghost[...,:3].mean(-1,keepdims=True)
    ghost[...,:3]=np.rint(ghost[...,:3]*.68+grey*.32)
    ghost[...,:4]=np.rint(ghost[...,:4]*.5)
    cells[10]=ghost
    # Retain the approved pixels outside the crown, including the Cycles
    # denoising and masks on other frames of the same sheet.
    baseline=path+'pass3base.hds'
    if os.path.exists(baseline):
        prior=open(baseline,'rb').read()
        indices={struct.unpack_from('<4I',prior,20+36*i):i for i in range(20)}
        yy,xx=np.mgrid[:H*4,:W*4]/4
        xx-=X
        yy-=Y
        for k,c in cells.items():
            if k==0:continue
            ox,oy,_,im=frame(*keys[k])
            w,h,v=K.raw_hash(L,im)
            u,v,p=raw(prior,indices[v,w,h,L.u(im+4)&1])
            x,y=u+4*(X-ox),v+4*(Y-oy)
            old=np.zeros_like(c)
            old[y:y+len(p),x:x+p.shape[1]]=p
            if k in (8,9,10,19):
                dx,dy=(xx+5,yy-16) if k==8 else (xx,yy)
                region=(abs(dx)<19)&(dy>=-62)&(dy< -26.25-.025*dx**2)
                if k==8:
                    region|=(xx>=-24)&(xx<12)&(yy>=-46)&(yy< -13-.021*(xx+10)**2)
                old[region]=c[region]
            cells[k]=old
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
    original=tile([9],True)
    hd=tile([9])
    jpg('outline',np.hstack([im[140:290,232:408].repeat(3,0).repeat(3,1)
                            for im in (original,.5*original+.5*hd,hd)]))
    jpg('crowns',np.vstack([np.hstack([tile(ids,o)[top:top+152,212:404].repeat(3,0).repeat(3,1)
                             for o in (True,False)]) for ids,top in
                            [([8],196),([9,14],140),([19,14],140),([10],140)]]))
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

    # Resolve by hash, including the aliases, and compose at native origins.
    prev=open(path+'pass3base.hds','rb').read()
    assert len(data)<=1.3*len(prev)
    assert prev[:20]==data[:20]
    assert read(10)[2][...,3].max()==128
    oldkeys={struct.unpack_from('<4I',prev,20+36*i):i for i in range(20)}
    assert set(oldkeys)==set(records)
    def oldcell(k):
        ox,oy,a,im=frame(*keys[k])
        w,h,v=K.raw_hash(L,im)
        x,y,p=raw(prev,oldkeys[v,w,h,L.u(im+4)&1])
        return x-4*ox,y-4*oy,p
    for k in range(20):
        x,y,p,m=read(k)
        u,v,q=oldcell(k)
        same=(x,y)==(u,v) and np.array_equal(p,q[...,:4]) and np.array_equal(m,q[...,4])
        print('unchanged' if same else 'revised',keys[k])
        assert same==(k not in (0,8,9,10,19)),keys[k]
        if k in (8,9,19):
            alpha=np.zeros((H*4,W*4),np.uint8)
            alpha[y+4*Y:y+4*Y+len(p),x+4*X:x+4*X+p.shape[1]]=p[...,3]
            contour(alpha,k)
    def half(a):
        h,w=a.shape[:2]
        return a.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    rows=[]
    for ids in ([[i] for i in range(11)]+[[19]]+
                [[base,j] for base in (9,19) for j in range(11,19)]):
        rows.append(np.hstack([half(tile(ids,o)[16:704,48:608]) for o in (True,False)]))
    jpg('states',np.vstack([np.hstack(rows[i:i+4]) for i in range(0,len(rows),4)]))
    # The same real map locations used by ground_check, padded for a tall building.
    grounds=[]
    for level,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500),('mlti_18',2700,2900)]:
        subprocess.run(['sips','-c','368','328','--cropOffset',str(y),str(x),
                        K.R+'art/design/maps/'+level+'/map.jpg','--out',path+level+'.jpg'],check=True)
        bg=bitmap(path+level+'.jpg')
        pair=[]
        for old in (True,False):
            a=bg.repeat(2,0).repeat(2,1)
            for k in [9,14]:
                if old:
                    u,v,p=oldcell(k)
                else:u,v,p,_=read(k)
                u+=X*4
                v+=Y*4
                dst=a[v:v+len(p),u:u+p.shape[1]]
                dst[:]=np.clip(p[...,2::-1]+dst*(1-p[...,3:4]/255),0,255)
            pair.append(half(a))
        grounds.append(np.vstack(pair))
    art=bitmap(D+'gameview.png')
    top=np.hstack([resize(art[:,:int(art.shape[1]*.64)],736,680),
                   tile([9,14])[:,84:564],tile([19,14])[:,84:564]])
    jpg('wasteland',np.vstack((top,np.hstack(grounds))))
    proof('army',tile([9]))

if step in ('preview','pass2','transport','castle','motion','measure'):
    draw(step)
if step=='dome':draw('castle')
if step=='tracks':draw('transport')
if step=='dish':draw('motion')
if step=='recoat':
    draw('castle')
    draw('motion')
if step in ('finish','deploy'):
    for batch in (('transport','castle','motion') if step=='finish' else ('transport','castle')):
        draw(batch)
if step in ('pack','dome','finish','deploy','recoat','dish','tracks'):
    pack()
if step in ('pack','check','dome','finish','deploy','recoat','dish','tracks'):
    check()
