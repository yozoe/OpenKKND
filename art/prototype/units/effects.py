"""Neutral special effects. Run reference with Blender Python, build with queued Blender."""
import os,sys,struct
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
import numpy as np
D=K.R+'art/design/effects/'
O=K.R+'art/prototype/out/effects_'
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
M=L.tab('MOBD')
pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
tables={}
for m in (22,23,51,72,20):
    b=M[m]
    for t in range(0,L.u(b+4)-b,4):
        if b+t in L.ptr or L.u(b+t) in (0,0xffffffff): continue
        seq=[]
        p=b+t+4
        while p in L.ptr:
            f=L.u(p)
            i=L.u(f+12)
            assert L.h.get(i)==b'TRPS'
            w,h,px,fl,ptr=L.sprite(i)
            data=np.frombuffer(px,np.uint8).reshape(h,w)
            seq.append(((K.raw_hash(L,i)[2],w,h,fl&1),struct.unpack_from('<ii',L.d,f),data,ptr))
            p+=4
        if seq: tables[m,t]=seq
font=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','25755','65656','74447','65556','74747','74744','02020','00700']
def label(im,x,y,s,k):
    for c in s:
        a=np.array([[int(n)>>i&1 for i in (2,1,0)] for n in font['0123456789ABCDEF:-'.index(c)]])
        im[y:y+5*k,x:x+3*k][a.repeat(k,0).repeat(k,1)>0]=255
        x+=4*k

def ref(items,path,width,scale=None):
    cells=[]
    x=y=row=0
    for (m,t),seq in items:
        for j,((_,w,h,_),_,data,_) in enumerate(seq):
            k=scale or (12 if max(w,h)<20 else 6)
            z=1 if scale else 3
            cw=max(44*z,w*k+6)
            if x+cw>width: x=0;y+=row;row=0
            cells.append((x,y,z,k,m,t,j,data))
            row=max(row,h*k+9*z+6)
            x+=cw
    im=np.full((y+row,width,3),76,np.uint8)
    for x,y,z,k,m,t,j,a in cells:
        label(im,x,y,'%02X:%d-%d'%(m,t,j),z)
        y+=7*z
        c=pal[a].copy()
        c[a==0]=76
        im[y:y+len(a)*k,x:x+a.shape[1]*k]=c.repeat(k,0).repeat(k,1)
    K.png(path,width,len(im),im.tobytes())
# Schrap and damage handlers use 0..276 for fireballs. 204/212 have no frames.
# Projectiles: rifle hits 332/364/388, rocket exhaust 412, flame 496,
# beetle 704, Gort 2112, plasma 2084. 2184/2248/2440 point into the
# same muzzle pictures. Scar uses 1976..2060; include 2072 too.
effects={k:s for k,s in tables.items() if k[0]!=22 or k[1]>=332}
unique={}
for (m,t),seq in effects.items():
    for j,(key,org,data,ptr) in enumerate(seq):
        unique.setdefault(key,(m,t,j,data,org))
assert len(unique)==208
assert not set(unique).intersection(v[0] for k,s in tables.items() if k not in effects for v in s)
for m in (22,23,51,72,20):
    assert {L.u(i+8) for i,h in L.h.items() if h==b'TRPS' and M[m]<=i<M[m+1]}=={v[3] for k,s in tables.items() if k[0]==m for v in s}
if sys.argv[-1]=='reference':
    ref(effects.items(),D+'original.png',3840)
    sys.exit()

def sat(a):
    return np.clip(a,0,1)

def smooth(a):
    a=sat(a)
    return a*a*(3-2*a)

def sample(a,x,y):
    x=np.clip(x,0,a.shape[1]-1.001)
    y=np.clip(y,0,a.shape[0]-1.001)
    i=x.astype(int)
    j=y.astype(int)
    u=x-i
    return (a[j,i]*(1-u)+a[j,i+1]*u)*(j+1-y)+(a[j+1,i]*(1-u)+a[j+1,i+1]*u)*(y-j)

def blur(a,n=1):
    for _ in range(n):
        for axis in (0,1):
            a=(2*a+np.roll(a,1,axis)+np.roll(a,-1,axis))*.25
    return a

def rgb(v,c):
    return v[...,None]*np.array(c)

def ramp(v,colors):
    return np.stack([np.interp(v,np.linspace(0,1,len(c)),c) for c in zip(*colors)],-1)

def surface(m,t,j,data,org):
    """Displaced front shell. Sample the original as density and heat constraints.
    Wind advects the same noise lattice through successive flame envelopes.
    Height and optical thickness are independent for smoke and liquid edges.
    """
    h,w=data.shape
    y,x=np.mgrid[:4*h+32,:4*w+32]/4-3.875
    X,Y=x-org[0],y-org[1]
    rng=np.random.default_rng(719*m+t)
    lattice=rng.uniform(-1,1,(256,256))
    def noise(s,u=X,v=Y):
        return sample(lattice,(u/s+90)%254,(v/s+100)%254)
    def field(a,u=x,v=y):
        return sample(np.pad(a.astype(float),2),u+1.5,v+1.5)
    a=data!=0
    q=field(a)
    z=np.zeros_like(q)
    glow=None
    diffuse=.0
    micro=noise(.36)
    n=noise(1.27)+.45*noise(.64)+.23*micro
    if m==51:
        # Thin film interference on the meniscus, two offset bubble cycles.
        d=blur(q,10)
        edge=np.exp(-((d-.65)*5)**2)
        alpha=smooth((d-.25)*2.3)
        phase=13*d+noise(3)*3
        color=rgb(1+.26*n,(22,22,24))+rgb(edge,(64,58,63))*(1+np.cos(phase[...,None]+[0,2,4]))
        z=.7*d
        for cx,cy,off in [(14,9,0),(32,12,4),(33,7,2)]:
            age=(j+off)%8
            r=(1.25+.76*age)*(.46 if cy==7 else 1)
            u,v=(x-cx)/r,(y-cy)/(.65*r)
            rho=np.hypot(u,v)
            fade=sat((7-age)*.5)
            dome=np.sqrt(sat(1-rho*rho))*fade
            rim=np.exp(-((rho-1)*r*2.2)**2)*fade
            spec=np.exp(-((u+.46)**2+(v+.56)**2)*23)*fade
            z+=dome*1.4+rim*.33
            color+=rgb(spec*190+rim*(76-48*v)+dome*(20-20*v),(1,.98,.93))
        diffuse=.37
    elif m==22 and 1976<=t<=2072:
        u,v=(x/w-.5)*2,(y/h-.5)*2
        if t==2060:
            # Two overlapping impacts, the lower one cuts the first rim.
            first=np.hypot((x-11.5)/11.5,(y-8.5)/8.5)
            second=np.hypot((x-19.5)/11.5,(y-23.5)/8.5)
            radius=np.where(second<.83,second,np.minimum(first,second))
        else:
            radius=np.hypot(u,v)
        r=radius+.068*n+.074*noise(3)
        rim=np.exp(-((r-.745)*7)**2)
        rocks=np.abs(noise(.85))+.35*micro
        z=2.45*rim+rim*rocks*1.65-2.2*sat(1-r*1.5)+.28*n
        alpha=smooth((1.06-r)*3.8)*(.93+.07*n)
        color=ramp(r,[(31,21,17),(46,31,20),(73,46,28),(143,105,70),(81,59,39)])
        color*= (1+.19*n+.21*rocks+.25*v-.12*u)[...,None]
        diffuse=.86
    elif m==72 or t==704:
        d=blur(q,4)
        z=d**1.5+.1*n*d
        dy,dx=np.gradient(z)
        alpha=smooth((d-.14)*2.35)
        highlight=sat(3.2*dx+5*dy)**5
        color=ramp(d,[(24,51,1),(66,109,0),(144,175,4) if m==72 else (54,190,6)])
        color+=rgb(highlight,(172,165,93))+rgb(micro,(12,16,3))
        diffuse=.46
    elif t in (736,780,2084):
        if t==2084:
            yy,xx=np.where(a)
            radius=(xx.max()-xx.min()+1)*.5
            r=np.hypot(x-xx.mean()-.5,y-yy.mean()-.5)
            d=radius-r+.13*n
            core=np.exp(-((d-.8)/.47)**2)+.7*sat((2-j)/2)*sat(d)
            haze=sat(1.15-abs(d-1)*(.43+.045*j))
        else:
            # The central ridge of each filament forks under domain warping.
            u=x+.76*n
            v=y+.85*noise(.69,Y,X)+.53*noise(1.4)
            d=blur(field(a,u,v),2)
            spine=blur(field(data==168,u,v),2)
            core=sat((spine-.28)*2.25)
            fork=field(data==168,x-1.9*n,y+1.5*noise(.83,Y,X))
            core+=.68*sat((fork-.53)*3)*sat(1-d)
            core+=.12*d**3
            core+=.56*sat((field(a,x-.95*n,y+.85*n)-.64)*3)*sat(1-d*1.5)
            haze=blur(q,12)
        alpha=sat(.97*core+.67*haze)
        color=rgb(sat(core*1.08),(255,221,130))+rgb(haze,(9,173 if t!=780 else 96,255))
        glow=alpha,(24,116,255)
        z=core
    elif t==332:
        d=blur(field(a,x+.4*n,y+.5*noise(1,Y,X)),4)
        z=np.sqrt(d)*(1+.51*n)
        alpha=sat(d*1.8)*(.96-.054*j)
        color=rgb(1+.23*n,(119,111,102))
        diffuse=.78
    else:
        jet=m==23 or t in (444,496)
        if jet:
            v=Y+.77*j
            wind=noise(1.6,X,v)+.42*noise(.67,X,v)
            u=X+.57*wind
            curl=noise(1,u,v+.55*wind)+.55*noise(.5,u,v)+.29*noise(.25,u,v)
            d=blur(field(a,x+.45*wind,y+.45*curl),3)
            heat=field(pal[data,1]/255,x+.38*wind,y+.4*curl)
            temp=sat(.72*heat+.31*d+.32*curl+.14*wind-.045*j*(m==22))
            if m==23:temp=sat(.92*heat+.26*d+.25*curl+.08)
            z=d*(1+curl*.65)
            color=ramp(temp,[(51,36,30),(123,35,11),(230,52,4),(255,131,5),(255,215,49),(255,255,220)])
            alpha=smooth((d-.10)*1.5)*(.48+.52*sat(temp*5))
            if m==22:
                soot=sat(1-temp*5)
                alpha*=1-soot*sat(.33-.36*curl+.063*(j-10))
                color+=rgb(soot*(27+28*wind+17*curl),(1,.89,.78))
                if j>=11:
                    embers=sat((q-.38)*1.8)
                    alpha=np.maximum(alpha,.41*embers)
                    color+=rgb(embers*soot,(114,14,0))
            glow=alpha*sat(temp*2),(255,97,12)
            diffuse=.12
        else:
            d=blur(q,2)
            # Fine white-hot spokes around the brightest part of each flash.
            yy,xx=np.where(a)
            u,v=x-xx.mean()-.5,y-yy.mean()-.5
            r=np.hypot(u,v)
            star=sat(1-r/(len(xx)**.5*.95))*np.abs(np.cos(4*np.arctan2(v,u)))**12
            star*=sat(1.15-np.hypot(u/(np.ptp(xx)+1)*1.8,v/(np.ptp(yy)+1)*1.8))
            if t in (364,388): star*=0
            alpha=sat(d*1.5+star)
            heat=field(pal[data,2]/255)
            color=ramp(.57*d+.43*heat+.26*star,[(233,75,4),(255,134,6),(255,224,47),(255,255,237)])
            glow=alpha,(255,154,27)
            z=d
    return z,np.clip(color,0,255),sat(alpha),glow,diffuse

def layout():
    x=y=row=0
    for key,(m,t,j,data,org) in unique.items():
        h,w=np.array(data.shape)*4+32
        if x+w>1800:
            y+=row+8
            x=row=0
        yield key,int(x),int(y),int(w),int(h)
        x+=w+8
        row=max(row,h)

def shell(x,y,z,col,diffuse):
    from common import bpy,PX,CE,SE
    from rifleman import linear
    h,w=z.shape
    v,u=np.mgrid[:h,:w]
    depth=z*.64
    # Orthographic displacement parallel to the view axis keeps registration.
    vertices=np.stack(((x+u+.5)*.25,-(y+v+.5)*.25/SE-depth*CE,depth*SE),-1)*PX
    idx=np.arange(w*h).reshape(h,w)[:-1,:-1].ravel()
    faces=idx[:,None]+[0,w,w+1,1]
    mesh=bpy.data.meshes.new('relief')
    mesh.vertices.add(h*w)
    mesh.vertices.foreach_set('co',vertices.astype('f').ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index',faces.astype('i').ravel())
    mesh.polygons.add(len(idx))
    mesh.polygons.foreach_set('loop_start',np.arange(len(idx),dtype='i')*4)
    mesh.update()
    attr=mesh.color_attributes.new('Heat','FLOAT_COLOR','POINT')
    attr.data.foreach_set('color',np.dstack((linear(col/255),np.ones_like(z))).astype('f').ravel())
    name='shell%.3f'%diffuse
    mat=bpy.data.materials.get(name)
    if not mat:
        mat=bpy.data.materials.new(name)
        mat.use_nodes=True
        nt=mat.node_tree
        at=nt.nodes.new('ShaderNodeAttribute')
        at.attribute_name='Heat'
        em=nt.nodes.new('ShaderNodeEmission')
        bs=nt.nodes.new('ShaderNodeBsdfDiffuse')
        mix=nt.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value=diffuse
        for i,node in enumerate((em,bs),1):
            nt.links.new(at.outputs['Color'],node.inputs[0])
            nt.links.new(node.outputs[0],mix.inputs[i])
        nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs[0])
    mesh.materials.append(mat)
    bpy.context.scene.collection.objects.link(bpy.data.objects.new(name,mesh))

def draw(preview=False):
    from common import reset,short_shadows,camera,render
    sc=reset()
    short_shadows()
    sc.cycles.use_denoising=False
    H=0
    for key,x,y,w,h in layout():
        m,t,j,data,org=unique[key]
        H=max(H,y+h)
        if preview and (t not in (332,444,568,636,704,736,780,824,1976,2084,0,88) or j>5): continue
        if m==20: continue
        if t in (568,636):
            death(x,y,t,j,data)
        else:
            z,col,alpha,glow,diffuse=surface(m,t,j,data,org)
            shell(x,y,z,col,diffuse)
    camera(sc,450,H/4,4)
    render(sc,'effects_'+('preview' if preview else 'atlas')+'.png',4 if preview else 12,True)

def load(path):
    """Cycles PNG is straight sRGB in the image datablock. Composite in engine space."""
    import bpy
    im=bpy.data.images.load(path,check_existing=False)
    w,h=im.size
    raw=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(raw)
    atlas=raw.reshape(h,w,4)[::-1]
    for key,x,y,w,h in layout():
        m,t,j,data,org=unique[key]
        cell=atlas[y:y+h,x:x+w]
        color=cell[:,:,:3]*255
        glow=None
        if m==20 or t in (568,636):
            alpha=cell[:,:,3]
            if m!=20:
                # Follow the detached shadow on the ground during the fall.
                yy,xx=np.mgrid[:h,:w]/4-4.375
                shadow=blur(sample(np.pad((data==177)|(data==240),2).astype(float),xx+2,yy+2),15)*.60
                coverage=alpha+(1-alpha)*shadow
                color=color*(alpha/np.maximum(coverage,.0001))[...,None]
                alpha=coverage
        else:
            _,_,alpha,glow,_=surface(m,t,j,data,org)
        premul=color*alpha[...,None]
        if glow:
            src,c=glow
            # Padded separable diffusion. No wrap to the opposite side of the cell.
            halo=blur(np.pad(src,10),48)[10:-10,10:-10]*.54
            halo*=sat(1-alpha)
            halo[halo<6/255]=0
            premul+=rgb(halo,c)
            alpha=np.where(halo>0,np.maximum(alpha,8/255),alpha)
        out=np.zeros((h,w,5),np.uint8)
        out[:,:,:3]=np.clip(premul[:,:,::-1]+.5,0,255)
        out[:,:,3]=np.round(alpha*255)
        out[out[:,:,3]<7]=0
        yield key,out


def death(x,y,t,j,data):
    """Six keyed screen-space poses, then hold. Depth orders limbs as they fall."""
    from common import Vector,Matrix,PX,SE,CE
    from rifleman import coloured_mesh,cloth_material
    from soldier import Part
    mutant=t==636
    V=Vector
    class Body(Part):
        def __init__(self):
            super().__init__()
            self.c=[]
        def oval(self,p,r,c,rot=None):
            self.ball(V(p),r,rot)
            self.c.extend([c]*(len(self.v)-len(self.c)))
        def limb(self,a,b,r,c):
            a,b=V(a),V(b)
            self.oval((a+b)/2,(r,r,(a-b).length/2+.42*r),c,(b-a).to_track_quat('Z','Y').to_matrix())
    body=Body()
    oval,limb=body.oval,body.limb
    blue=(.025,.16,.63)
    skin=(.196,.234,.108) if mutant else (.49,.24,.12)
    leather=(.058,.033,.018)
    black=(.019,.018,.021)
    pants=(.049,.046,.04) if mutant else (.032,.065,.13)
    metal=(.102,.103,.112)
    bone=(.39,.29,.17)
    # neck, belt, elbows, wrists, knees and heels
    poses=[
      [(9,3),(9,8),(5,5),(13,5),(4,7),(13,7),(7,12),(11,12),(5,18),(13,17)],
      [(14,3),(14,9),(11,5),(18,5),(9,7),(20,7),(12,13),(18,12),(10,18),(16,16)],
      [(15,7),(14,12),(10,8),(20,8),(7,10),(22,7),(10,16),(18,16),(7,19),(21,19)],
      [(14,13),(14,16),(10,14),(18,14),(8,16),(21,16),(10,18),(18,17),(8,21),(20,19)],
      [(16,18),(16,20),(13,19),(19,19),(11,21),(21,21),(13,21),(19,21),(10,23),(22,23)],
      [(15,1.6),(15,4),(11,2),(19,2),(9,4),(21,4),(12,4.5),(18,4.5),(9,6),(21,6)]]
    neck,belt,*joints=poses[j]
    N,B=V((*neck,2)),V((*belt,2))
    chest=N.lerp(B,.43)
    oval(chest,(3.12 if mutant else 2.65,max(1.6,(B-N).length*.59),1.44),blue)
    oval(B,(2.35,1.33,1.28),pants)
    limb(B+V((-1.9,0,1)),B+V((1.9,0,1)),.44,leather)
    oval(B+V((0,0,1.42)),(.56,.36,.18),metal)
    for i,s in enumerate((-1,1)):
        sh=N+V((s*2.35,.55,0))
        el,wr,kn,ft=[V((*joints[k+i],depth)) for k,depth in [(0,2),(2,2),(4,3),(6,3)]]
        hip=B+V((s*1.2,.45,0))
        if j>=4:
            kn.y+=.35
            ft.x+=s*.8
            ft.y-=.58
            ft.z+=.65
        limb(hip,kn,1.14,pants)
        limb(kn,ft,.83,skin if mutant else black)
        oval(kn,(1.0,.94,.92),leather if mutant else metal)
        oval(ft,(1.22,.86,.78),skin if mutant else black)
        limb(chest+V((.42*s,0,1.32)),sh+V((0,0,1)),.4,leather)
        r=1.24 if mutant and i else .93
        limb(sh,el,r,skin)
        limb(el,wr,r*.78,skin)
        oval(wr,.75,leather)
        oval(sh,(r*1.19,r*1.05,r*1.13),leather if mutant else blue)
        if mutant:
            limb(sh+V((0,0,.81)),sh+V((s*1.22,-1.18,1.12)),.38,bone)
    head=N+V((.28,-1.4 if j<3 else -.36,1))
    oval(head,(1.57 if mutant else 1.34,1.54,1.24),skin)
    if mutant:
        oval(head+V((.7,-.5,.35)),(1.11,1.21,1.15),skin)
        oval(head+V((-.44,.18,1.18)),.31,black)
    else:
        oval(head+V((0,-.48,.45)),(1.63,1.23,1.31),blue)
        limb(head+V((-1.2,.12,1.53)),head+V((1.2,.12,1.53)),.38,black)
    # Released rifle / bow follows the original thrown prop.
    a,b=[((.7,14.5),(4.5,7)),((.6,11),(8,8.5)),((.8,8),(7,14)),((4.6,8.5),(.8,16)),((.5,22),(8.5,19)),((.5,6),(8,4))][j]
    a,b=V((*a,1)),V((*b,1))
    mid=a.lerp(b,.5)
    if mutant:
        bend=mid+V((-1,-1,0))
        limb(a,bend,.37,leather)
        limb(bend,b,.37,leather)
        limb(a,b,.09,bone)
    else:
        limb(a,b,.51,metal)
        limb(mid,b,.81,black)
        limb(mid,mid+V((.37,1.6,0)),.48,metal)
    for v,u in zip(*np.nonzero((data==29)|(data==146))):
        oval((u+.5,v+.5,5),(.47,.56,.29),(.27,.003,.001))
    verts=[((x/4+4+u)*PX,(-(y/4+4+v)/SE-CE*d)*PX,SE*d*PX) for u,v,d in body.v]
    coloured_mesh('infantry',verts,body.f,np.array(body.c),cloth_material('gear',.75),Matrix.Identity(4))

def pack():
    from hdpack import Pack
    p=Pack()
    # Most effect tables are addressed directly. Supply virtual lookup slots
    # to Pack.add without altering SPRITES.LVL or the common loader.
    read=p.L.u
    slots={}
    p.L.u=lambda addr: slots[addr] if addr in slots else read(addr)
    for key,out in load(O+'atlas.png'):
        m,t,j,data,(ox,oy)=unique[key]
        slots[-1]=M[m]+t
        h,w=out.shape[:2]
        if m==20:
            assert not data.any()
            out[16,16,3]=7
        p.add('effects',m,-1-M[m],0,j,out,0,0,(w//4,h//4),(ox+4,oy+4))
        if m==20:
            # The only intentionally empty picture. Reserve one pixel for
            # Pack.add's bounding box then restore exact zero before saving.
            assert p.found[key][2:4]==(1,1)
            p.blob[-5:]=bytes(5)
    assert p.found.keys()==unique.keys()
    # Identical blank glyphs, cursor and debris. "also" expects 16 indirect
    # entries per unit, so alias each slot to a verified blank frame.
    also=[]
    for m,offsets in [(6,[132]),(17,[832,860]),(26,[4]),(69,[172,236])]:
        addr=-1000-m*100
        for d in range(16):
            faddr=M[m]+offsets[d%len(offsets)]
            assert not any(L.sprite(L.u(L.u(faddr)+12))[2])
            slots[addr+d*4]=faddr-4
        also.append((m,addr-M[m]))
    p.save('effects',also=also)

if sys.argv[-1]=='preview': draw(True)
if sys.argv[-1]=='build':
    draw()
    pack()
if sys.argv[-1]=='pack': pack()

def check():
    import subprocess
    b=open(K.R+'bin/HD/effects.hds','rb').read()
    assert len(b)<40000000
    magic,ver,scale,count=struct.unpack_from('<4s3I',b)
    assert (magic,ver,scale,count)==(b'KHDS',1,4,len(unique))
    images={}
    for i in range(count):
        *key,x,y,w,h,p=struct.unpack_from('<4I4iI',b,20+i*36)
        assert not any(b[p+4*w*h:p+5*w*h])
        a=np.frombuffer(b,np.uint8,w*h*4,p).reshape(h,w,4)
        images[tuple(key)]=(x,y,a)
    assert images.keys()==unique.keys()
    sand=(184,151,108)
    def pair(key,org,data):
        ox,oy=np.array(org)*4
        dx,dy,hd=images[key]
        h,w=data.shape
        # Bounds in coordinates relative to the animation origin.
        left=min(0,dx)-ox
        top=min(0,dy)-oy
        right=max(w*4,dx+hd.shape[1])-ox
        bottom=max(h*4,dy+hd.shape[0])-oy
        W,H=right-left+6,bottom-top+6
        tile=np.full((H+10,2*W,3),sand,np.uint8)
        for side in (0,1):
            x=side*W+3-left-ox
            y=13-top-oy
            if side:
                c=tile[y+dy:y+dy+len(hd),x+dx:x+dx+hd.shape[1]]
                c[:]=np.minimum(255,hd[:,:,2::-1]+c*(1-hd[:,:,3:]/255)+.5)
            else:
                index=data.repeat(4,0).repeat(4,1)
                tile[y:y+4*h,x:x+4*w][index!=0]=pal[index[index!=0]]
        tile[0:9]=(120,91,61)
        tile[:,0]=(141,109,77)
        return tile
    def sheet(cells,width,path):
        row=x=y=0
        places=[]
        for m,t,j,tile in cells:
            if x+tile.shape[1]>width:
                y+=row
                row=x=0
            places.append((x,y,tile))
            label(tile,2,2,'%02X:%d-%d'%(m,t,j),1)
            row=max(row,len(tile))
            x+=tile.shape[1]
        im=np.full((y+row,width,3),sand,np.uint8)
        for x,y,tile in places:
            im[y:y+len(tile),x:x+tile.shape[1]]=tile
        K.png(path,width,len(im),im.tobytes())
        print(path,im.shape)
    sheet([(m,t,j,pair(key,org,data)) for key,(m,t,j,data,org) in unique.items()],2380,O+'check.png')
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','96',O+'check.png','--out',D+'check.jpg'],check=True)
    for tag,ts in [('people',[(22,568),(22,636)]),('detail',[(22,332),(22,496),(22,736),(22,780),(22,1976),(51,0),(23,88),(22,704)])]:
        sheet([(m,t,j,pair(key,org,data)) for m,t in ts for j,(key,org,data,_) in enumerate(tables[m,t]) if j<6 or t==496],1000,O+tag+'.png')
    assert all(key in images for seq in effects.values() for key,*_ in seq)
    assert not images[tables[20,0][0][0]][2].any()
    print(len(effects),'tables',sum(map(len,effects.values())),'frames',count,'pictures',len(b),'bytes')

if sys.argv[-1]=='check': check()
