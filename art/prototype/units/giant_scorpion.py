"""Giant scorpion. Run reference with numpy, preview, walk0, walk1, strike and pack with queued Blender."""
import sys,os
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K,struct,numpy as np
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
M=L.tab('MOBD')[64]
def frames(t,d):
 a=L.u(M+t+4*d)+4
 while a in L.ptr:
  f=L.u(a);a+=4
  yield (*struct.unpack_from('<ii',L.d,f), L.u(f+12))

name='giant_scorpion'
folder=K.R+'art/design/'+name+'/'
step=sys.argv[-1]
def original(a,x,y,t,d,k):
    ox,oy,i=list(frames(t,d))[k]
    w,h,b,*_=L.sprite(i)
    q=np.frombuffer(b,np.uint8).reshape(h,w)
    a[y-oy:y-oy+h,x-ox:x-ox+w][q>0]=pal[q[q>0]]
if step=='reference':
    a=np.full((4*56,8*64,3),165,np.uint8)
    for j,(t,d,k) in enumerate([(1472,d,0) for d in range(16)]+[(1536,d,k) for d in [4,8] for k in range(4)]+[(1600,4,k) for k in range(8)]):
        original(a,j%8*64+30,j//8*56+32,t,d,k)
    K.png(folder+'original.png',1536,672,a.repeat(3,0).repeat(3,1).tobytes())
    sys.exit()

if step!='check':
    from common import *
    from hdpack import Pack,load
    from vehicles import place
    V=Vector
else:
    OUT=K.R+'art/prototype/out'
from math import sin,cos,pi
cell=(78,70)
anchor=(35,37)
rows=[(1600,k) for k in range(8)]+[(1536,k) for k in range(4)]
preview=rows[:1]
directions=(4,8)
path=lambda s: os.path.join(OUT,name+'_'+s+'.png')

def materials():
    global mats
    mats=[]
    # As on the tanker, drive a colour ramp with local coordinates. Use
    # segment space here so the shell moves with each articulated joint.
    for j,(label,col) in enumerate([
        ('cuticle',(.018,.011,.008)),('enamel',(1,1,1)),
        ('horn',(.020,.012,.008)),('hemp',(.112,.065,.034)),
        ('eyes',(.144,.033,.014))]):
        m=material(label,col,.98,0,.16,4,.012)
        nt=m.node_tree
        b=nt.nodes['Principled BSDF']
        b.inputs['Specular IOR Level'].default_value=.006
        n=nt.nodes.get('Noise Texture')
        tex=nt.nodes.new('ShaderNodeAttribute')
        tex.attribute_name='shell'
        nt.links.new(tex.outputs['Vector'],n.inputs['Vector'])
        n.inputs['Scale'].default_value=.39
        n.inputs['Detail'].default_value=2
        if j==1:
            attr=nt.nodes.new('ShaderNodeAttribute')
            attr.attribute_name='tint'
            mul=nt.nodes.new('ShaderNodeVectorMath')
            mul.operation='MULTIPLY'
            ramp=nt.nodes['Color Ramp']
            ramp.color_ramp.elements[1].color=(1.16,1.16,1.16,1)
            nt.links.new(ramp.outputs[0],mul.inputs[0])
            nt.links.new(attr.outputs['Vector'],mul.inputs[1])
            nt.links.new(mul.outputs[0],nt.nodes['Vector Math'].inputs[0])
        mats.append(m)

def tint(h,light=1,wear=0):
    # Ventral chitin through a dark rim to cobalt.
    h=max(0,min(1,h))
    return tuple(light*((1-wear)*(a*(1-h)+b*h)*(1-.43*h*(1-h))+wear*c)
                 for a,b,c in zip((.020,.012,.008),(.046,.109,.346),(.094,.075,.059)))

class Shell:
    def __init__(self):
        self.v,self.f,self.ids,self.uv=[],[],[],[]
        self.seed=0
        self.tint=[]

    def tube(self,a,b,r,m=0,profile=None,flat=1,blue=0,bend=(0,0,0),n=12,fade=.99):
        a,b=V(a),V(b)
        axis=(b-a).normalized()
        u=axis.cross(V((0,0,1)) if abs(axis.z)<.97 else V((0,1,0))).normalized()
        if getattr(self,'tail',False):
            # Keep the same side of a segment painted as it passes vertical.
            u=V((self.tail,0,0))
            u=(u-axis*u.dot(axis)).normalized()
        v=u.cross(axis)
        if blue and profile is None:
            profile=[(-.09,.42),(.03,.86),(.12,1.12),(.2,1.02),
                     (.48,.88),(.71,.86),(.84,1.14),(.94,.99),(1.06,.53)]
        profile=profile or [(-.05,.03),(.04,.75),(.21,1),(.76,.88),(.94,.68),(1.05,.03)]
        start=len(self.v)
        self.seed+=1
        for j,(t,w) in enumerate(profile):
            center=a.lerp(b,t)+V(bend)*(4*t*(1-t))
            for i in range(n):
                p=2*pi*i/n
                h=sin(p)
                rim=blue and j in (2,len(profile)-3) and len(profile)>=8
                # Angular shoulders and a swept, raised dorsal lip.
                edge=max(0,h)*(.32 if rim else 0)
                shape=1+.075*cos(4*p) if blue else 1
                self.v.append(center+axis*edge+r*w*shape*(u*cos(p)+v*(flat*h)))
                # Restrict cobalt to the crown, leaving joint sockets exposed.
                paint=(h-.16)*1.45*min(1,max(0,(fade-t)*4.7))
                light=1.02 if rim else .96
                wear=0
                if getattr(self,'tail',False):
                    paint=(h-.79)*4.6*min(1,max(0,(.9-t)*6))
                    light=.82
                elif r==5 or r==2.72:
                    # The abdomen lies beneath the plates. Only the centre of the face is blue.
                    paint=0 if r==5 else (h-.48)*1.85*max(0,min(1,(.92-t)*5))
                    light=.49
                elif len(profile)>=8:
                    paint*=[0,.08,.86,1,1,.9,.64,.04,0][j]
                    wear=.56 if j==2 and self.seed%7==1 and 2<=i<=3 else 0
                self.tint.append(tint(paint,light,wear))
                self.uv.append((r*cos(p),r*sin(p),t*4+13*self.seed))
                if j:
                    k=start+(j-1)*n+i
                    l=start+(j-1)*n+(i+1)%n
                    self.f.append((k,k+n,l+n,l))
                    self.ids.append(1 if blue else m)

    def telson(self,a,b,c):
        # Continuous taper from the venom sac into the hooked aculeus.
        start=len(self.v)
        def curve(t):
            return a*(1-t)**2+(b*2-(a+c)*.5+V((0,-.97,.59)))*(2*t*(1-t))+c*t*t
        rings=[(-.03,.53),(.045,1.65),(.125,1.88),(.21,1.84),(.32,1.52),
               (.43,1.08),(.51,.74),(.61,.55),(.75,.37),(.9,.21),(1,.012)]
        for j,(t,r) in enumerate(rings):
            axis=(curve(t+.01)-curve(t-.01)).normalized()
            u=V((-1,0,0))
            v=u.cross(axis).normalized()
            for i in range(16):
                p=i*pi/8
                self.v.append(curve(t)+r*(u*cos(p)+v*sin(p)))
                self.uv.append((2*cos(p),2*sin(p),t*9))
                self.tint.append(tint((sin(p)+.64)*min(1,max(0,(.51-t)*6)),.86 if t>.5 else 1))
                if j:
                    k=start+(j-1)*16+i
                    l=start+(j-1)*16+(i+1)%16
                    self.f.append((k,k+16,l+16,l))
                    self.ids.append(1)

    def plate(self,y,z,w,index):
        # A broad vaulted chevron with an undercut trailing lip.
        start=len(self.v)
        for j,(dy,h,s) in enumerate([(-1.68,-.82,.67),(-1.48,-.21,.82),
                                     (.28,.43,.96),(1.23,.84,1),(1.49,.61,1),
                                     (1.5,.1,.98),(.55,-2.42,.68)]):
            for i in range(25):
                x=i/12-1
                chip=index==2 and i==8 and j in (3,4,5)
                self.v.append(V((x*w*s,y+dy+1.74*abs(x)-.62*chip,
                                 z+h-2.38*abs(x)**1.48-.24*chip+.08*sin(i*2+index))))
                self.uv.append((x*w,dy,y))
                scar=j in (2,3,4) and ((index==2 and 6<=i<=8) or
                        (index==5 and 14<=i<=18) or (index==0 and 16<=i<=19))
                self.tint.append(tint(min((1-abs(x))*3.4,[0,.04,.96,1,.14,0,0][j]),
                                      [.6,.42,.94,1.24,.52,.4,.5][j] * (.39 if index==0 else 1),.64 if scar else 0))
                if i and j:
                    k=start+j*25+i
                    self.f.append((k-26,k-25,k,k-1))
                    self.ids.append(1)
        if index==2:
            pts=[self.v[start+25*j+i]+V((0,0,.04)) for j,i in [(2,10),(2,8),(3,8),(4,8)]]
            pts[0].y-=.47
            for a,b in zip(pts,pts[1:]):self.tube(a,b,.16,0,n=6)

    def finish(self):
        o=mesh_object('carapace',[p*PX for p in self.v],self.f)
        for m in mats:o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index',self.ids)
        attr=o.data.attributes.new('tint','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(self.tint,dtype='f').ravel())
        attr=o.data.attributes.new('shell','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(self.uv,dtype='f').ravel())

tip=[(-.05,.4),(.05,1),(.45,.64),(.8,.29),(1,.008)]
oval=[(0,.01),(.1,.62),(.27,.91),(.5,1),(.73,.91),(.9,.62),(1,.01)]
def build(t,k):
    s=Shell()
    tube=s.tube
    walk=t==1600
    phase=k*pi/4 if walk else 0
    reach=0 if walk else [-.22,1,.64,.28][k]
    z=6+.28*cos(2*phase)-.4*reach
    tube((0,-9,z),(0,10,z),5,0,oval,.7,blue=1,n=24,fade=1.2)
    tube((0,-6,z),(0,-11,z-.7),2.72,0,oval,.88,blue=1,n=16)
    if step!='block':
        for i,w in enumerate([3.35,4.65,5.5,5.55,5.1,4.35,3.26]):
            s.plate(-7.3+2.39*i,z+[1.84,2.85,3.53,3.85,3.62,3.05,2.22][i],w,i)
    for side in (-1,1):
        def pt(x,y,h):return V((x*side,y,h))
        tube(pt(1.48,-9.24,z+.64),pt(1.49,-10.32,z+.47),.43,4,oval)
        tube(pt(.78,-9.7,z-.59),pt(.54,-11.74,z-1.7),.62,2,tip,bend=pt(.29,0,.3))
        for i,(x,y) in enumerate([(13,-7),(16,1),(14,7.5),(10,12.5)]):
            a=((k if walk else 0)+4*((i+int(side==-1))%2))%8
            dy=[3.5, 2,.5,-1,-2.5,-1,.5,2][a]-.5
            lift=[0,1.35,2,1.35,0,0,0,0][a]
            hip=pt(3.3,-4.1+3.1*i,z-1.3)
            foot=pt(x,y+.85*dy,lift)
            knee=hip.lerp(foot,.48)
            if i==0:knee.y+=1.05
            knee.z=z+1.25+.5*lift
            ankle=knee.lerp(foot,.56)
            ankle.z+=1.1
            tube(hip,knee,.97,2,blue=.64)
            tube(knee,ankle,.8,2,blue=.50)
            tube(ankle,foot,.6,2,tip,blue=1,fade=.52,bend=pt(.25,0,.34))
        bob=.5*side*sin(phase)
        elbow=pt(8,-9.75,z+.15+bob)
        wrist=pt(12.5-2*reach,-10.3-4*reach,z+.4+bob)
        tube(pt(2.2,-7.35,z-.6),elbow,1.38,2,blue=.79)
        tube(elbow,wrist,1.12,2,blue=.86)
        palm=pt(13.55-3*reach,-10.95-4.5*reach,z+.45+bob)
        tube(wrist,palm,1.45,2,blue=.88)
        for j in (0,1):
            end=pt(21.7-9*reach-j*2.5,-17.4-7*reach-j*1.25,z+bob+(1.35 if j else -1.45))
            bend=pt(1.26 if not j else -1.23,.65 if not j else -.57,.4)
            broken=side==-1 and j
            if broken:end=palm.lerp(end,.82)
            profile=[(0,.92),(.18,1),(.53,.7),(.8,.46),(1,.35 if broken else .014)]
            if broken:profile.append((1.01,.01))
            tube(palm,end,.94 if not j else .74,2,profile,blue=.68,bend=bend,fade=.71)
    s.tail=True
    dip=1.9*(1-cos(phase))+5.8*reach
    joints=[(7,z),(12,8),(16.5,11),(19.8,15),(20,20),(16.6,23.5),(13.6,26.5),(10.8,28),(7,26),(5,22)]
    tail=[V((.6*sin(phase)*i/9,y+dip*.24*sin(i*pi/6)-max(0,reach)*max(0,i-4)*1.24,h-dip*(i/9)**1.65)) for i,(y,h) in enumerate(joints)]
    for i,(a,b) in enumerate(zip(tail,tail[1:])):
        s.tail=1 if i<4 else -1
        if i==7:
            s.telson(a,b,tail[9])
            break
        tube(a,b,2.4-i*.164,0,[(-.09,.64),(.05,.79),(.18,.94),(.4,.95),
             (.67,.88),(.81,1.10),(.92,1.01),(1.08,.59)],blue=1,n=16,fade=1.0)
    a,b=tail[1:3]
    for q in (.04,.19,.34):
        tube(a.lerp(b,q),a.lerp(b,q+.15),2.59,3,oval,n=24)
    s.finish()

if step=='block':
    import subprocess
    sc=reset()
    mats=[material('grey',(.29,.29,.29))]*5
    ds=[0,4,8,6,12]
    place(lambda:build(1600,0),[(pi-d*pi/8,ground(i*78+35,38)) for i,d in enumerate(ds)])
    camera(sc,390,70,4)
    render(sc,name+'_block.png',4,True)
    out=[]
    for d,c in zip(ds,np.split(load(path('block'),1,1),5,axis=1)):
        a=np.full((70,78,3),184,np.uint8)
        original(a,35,37,1472,d,0)
        a=a.repeat(4,0).repeat(4,1)
        y,x=np.where(c[:,:,3]>128)
        print(d,(x.min()-140)/4,(x.max()-140)/4,(y.min()-148)/4,(y.max()-148)/4)
        out.append(np.hstack((a,a*(1-c[:,:,3:4]/510)+c[:,:,2::-1]*.5)))
    K.png(path('outline'),624,1400,np.vstack(out).astype('B').tobytes())
    subprocess.run(['sips','-s','format','jpeg',path('outline'),'--out',folder+'outline.jpg'],check=True)

for job in (['walk0','walk1','strike'] if step=='finish' else [step]):
    if job not in ('preview','walk0','walk1','strike'):continue
    poses={'preview':preview,'walk0':rows[:4],'walk1':rows[4:8],'strike':rows[8:]}[job]
    chunks=[(job,poses)] if job=='preview' else [(job+'_a',poses[:2]),(job+'_b',poses[2:])]
    for label,poses in chunks:
        sc=reset()
        materials()
        ds=directions if step=='preview' else range(16)
        for j,pose in enumerate(poses):
            place(lambda:build(*pose),[(pi-d*pi/8,ground(i*cell[0]+anchor[0],j*cell[1]+anchor[1]+1)) for i,d in enumerate(ds)])
        w,h=len(ds)*cell[0],len(poses)*cell[1]
        mesh_object('sand',[(-10,-120,0),(160,-120,0),(160,20,0),(-10,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
        camera(sc,w,h,4)
        render(sc,os.path.basename(path(label)),6 if step=='preview' else 7,True)

def cleaned(px):
    # Drop very faint catcher residue disconnected from real shadows.
    a=px[:,:,3]
    peak=np.maximum.reduce([np.roll(a,i,0) for i in range(-3,4)])
    peak=np.maximum.reduce([np.roll(peak,i,1) for i in range(-3,4)])
    # Keep the mixed blue/brown rim responsive to team changes too.
    # Use a partial mask where the standard threshold misses diluted cobalt.
    blue=px[:,:,0].astype(np.int16)-px[:,:,2]
    rim=np.clip((blue-12)*4,0,127).astype(np.uint8)
    px[:,:,4]=np.maximum(px[:,:,4],rim)
    px[peak<38]=0
    return px

def read(s):
    if os.path.exists(path(s+'_b')):
        return np.vstack([cleaned(load(path(s+suffix),vivid=1.15,contrast=1.15)) for suffix in ('_a','_b')])
    return cleaned(load(path(s),vivid=1.15,contrast=1.15))

if step in ('pack','finish'):
    pack=Pack()
    for label,poses in [('walk0',rows[:4]+[(1472,0)]),('walk1',rows[4:8]),('strike',rows[8:])]:
        pixels=read(label)
        for t,k in poses:
            for d in range(16):
                assert len(list(frames(t,d)))==dict([(1600,8),(1536,4),(1472,1)])[t]
                pack.add(name,64,t+4*d,d,k,pixels,d,k%4,cell,anchor)
    pack.save(name)

def check():
    import subprocess
    data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
    count=struct.unpack_from('<I',data,12)[0]
    index={}
    for j in range(count):
        e=struct.unpack_from('<4I4iI',data,20+36*j)
        index[e[:4]]=e[4:]
    seen=set()
    def sprite(t,d,k,hd):
        ox,oy,i=list(frames(t,d))[k]
        w,h,v=K.raw_hash(L,i)
        key=v,w,h,L.u(i+4)&1
        if hd:
            x,y,w,h,o=index[key]
            seen.add(key)
            a=np.frombuffer(data,np.uint8,4*w*h,o).reshape(h,w,4)
            mask=np.frombuffer(data,np.uint8,w*h,o+4*w*h).reshape(h,w)
            assert np.count_nonzero((mask>180)&(a[:,:,3]>240))>350
            return x-4*ox,y-4*oy,a[:,:,2::-1],a[:,:,3]
        a=np.frombuffer(L.sprite(i)[2],np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        return -4*ox,-4*oy,pal[a],(a!=0)*255
    for d in range(16):
        for t,k in rows+[(1472,0)]:sprite(t,d,k,True)
    assert len(seen)==count==192
    canvas=np.zeros((1596,1600,3),np.uint8)
    # Apply the engine's team palette arithmetic to a second sand preview.
    team=np.array([178,48,26])
    red=np.full((244,4*280,3),(218,188,139),dtype=np.uint8)
    for j,d in enumerate((0,4,6,8)):
        x,y,rgb,alpha=sprite(1472,d,0,True)
        h,w=alpha.shape
        i=next(frames(1472,d))[2]
        ow,oh,v=K.raw_hash(L,i)
        o=index[v,ow,oh,L.u(i+4)&1][-1]
        mask=np.frombuffer(data,np.uint8,w*h,o+4*w*h).reshape(h,w,1)
        light=(rgb@[2,3,1])[...,None]
        paint=np.minimum(alpha[...,None],team*light//(pal[10]@[2,3,1]))
        c=rgb+np.trunc((paint-rgb)*mask/255)
        yy,xx=np.where(alpha>0)
        valid=(xx+x>=-140)&(xx+x<140)&(yy+y>=-137)&(yy+y<107)
        yy,xx=yy[valid],xx[valid]
        red[137+y+yy,280*j+140+x+xx]=np.minimum(255,c[yy,xx]+red[0,0]*(1-alpha[yy,xx,None]/255))
    K.png(path('team'),1120,244,red.tobytes())
    cases=[(1472,d,0,h) for i in range(4) for d in range(i,16,4) for h in range(2)]
    for t in [1600,1536]:
        for d in [4,8]:
            cases.extend((t,d,k,1) for tab,k in rows if tab==t)
    # Keep a common origin across each comparison or animation strip.
    bounds={}
    for t,d,k,hd in cases:
        x,y,_,alpha=sprite(t,d,k,hd)
        yy,xx=np.where(alpha>45)
        bounds.setdefault((t,d),[]).append((x+xx.min(),y+yy.min(),x+xx.max(),y+yy.max()))
    # Reserve more space for the tail shadows in west-facing views.
    layout=[]
    for t,d,k,hd in cases:
        x,y,_,alpha=sprite(t,d,k,hd)
        yy,xx=np.where(alpha>45)
        lo=np.min(bounds[t,d],axis=0)[:2]
        hi=np.max(bounds[t,d],axis=0)[2:]
        if t==1472 or (t==1536 and k in (0,3)):
            lo[0],hi[0]=x+xx.min(),x+xx.max()
        layout.append((int(hi[0]-lo[0]+1),int(-lo[0]),int((227-hi[1]-lo[1])//2)))
    for j,(t,d,k,hd) in enumerate(cases):
        if j%8==0:
            left=0
            spare=1600-sum(e[0] for e in layout[j:j+8])
            assert spare>=0,(j,spare,layout[j:j+8])
        width,dx,dy=layout[j]
        pad=spare//(8-j%8)
        spare-=pad
        top=j//8*228
        tile=canvas[top:top+228,left:left+width+pad]
        left+=width+pad
        tile[:]=(207,175,125) if (j//2+j//8)%2 else (218,188,139)
        x,y,rgb,alpha=sprite(t,d,k,hd)
        x+=dx+pad//2
        y+=dy
        yy,xx=np.where(alpha>0)
        valid=(xx+x>=0)&(xx+x<width+pad)&(yy+y>=0)&(yy+y<228)
        if np.any(alpha[yy[~valid],xx[~valid]]>125):print('edge',j,d,k,x+xx.min(),x+xx.max(),y+yy.min(),y+yy.max())
        yy,xx=yy[valid],xx[valid]
        tile[y+yy,x+xx]=np.minimum(255,rgb[yy,xx]+tile[y+yy,x+xx]*(1-alpha[yy,xx,None]/255))
    K.png(path('check'),1600,1596,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path('check'),'--out',folder+'check.jpg'],check=True)
    print('verified',count)
if step in ('check','pack','finish'):check()


def gallery(src,tag):
    import subprocess
    def readpack(f):
        b=open(f,'rb').read()
        return [(b,*struct.unpack_from('<4iI',b,36+36*i)) for i in range(struct.unpack_from('<I',b,12)[0])]
    old=readpack(OUT+'/queue/'+name+'-v3.hds')
    new=readpack(src)
    def bg(h,w):
        return np.full((h,w,3),(206,174,124),np.uint8)
    def stamp(a,item,cx,cy,scale=1,d=None):
        data,x,y,w,h,o=item
        p=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        if d is None:x,y=-w//2,-h//2
        else:
            ox,oy,_=next(frames(1472,d))
            x-=4*ox
            y-=4*oy
        im=np.minimum(255,p[:,:,2::-1]+(1-p[:,:,3:]/255)*[206,174,124])
        if scale==.5:
            im=im[:h//2*2,:w//2*2].reshape(h//2,2,w//2,2,3).mean((1,3))
        else:im=im.repeat(scale,0).repeat(scale,1)
        x,y=cx+int(x*scale),cy+int(y*scale)
        a[y:y+len(im),x:x+im.shape[1]]=im
    bmp=path('goal')[:-3]+'bmp'
    subprocess.run(['sips','-s','format','bmp','-Z','880',folder+'gameview.png','--out',bmp],check=True)
    b=open(bmp,'rb').read()
    w,h=struct.unpack_from('<ii',b,18)
    goal=np.frombuffer(b,np.uint8,abs(h)*w*3,54).reshape(abs(h),w,3)[:,:,::-1]
    a=bg(1340,2000)
    a[80:80+abs(h),:w]=goal if h<0 else goal[::-1]
    for j,d in enumerate([0,4,6,8]):
        stamp(a,new[d],1150+j%2*545,245+j//2*433,2,d)
    for j,d in enumerate(range(0,16,2)):
        tile=bg(66,78)
        original(tile,35,37,1472,d,0)
        x=550+130*j
        a[880:1012,x-70:x+86]=tile.repeat(2,0).repeat(2,1)
        stamp(a,old[d],x,1075,.5,d)
        stamp(a,new[d],x,1200,.5,d)
    for i,unit in enumerate(['berserker','bazooka','mekanik','oil_tanker']):
        stamp(a,readpack(K.R+'bin/HD/'+unit+'.hds')[0],160+i*94 if i<3 else 1750,1200,.5)
    K.png(path(tag),2000,1340,a.tobytes())
    if tag=='wasteland':
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path(tag),'--out',folder+tag+'.jpg'],check=True)

if step in ('check','pack','finish'):gallery(K.R+'bin/HD/'+name+'.hds','wasteland')

if step in ('preview','proof'):
    pack=Pack()
    px=read('preview')
    for j,d in enumerate(directions):
        pack.add(name,64,1472+4*d,d,0,px,j,0,cell,anchor)
    data=bytearray(struct.pack('<4s4I',b'KHDS',1,4,len(directions),0))
    for key in pack.found:
        x,y,w,h,o,_=pack.found[key]
        data+=struct.pack('<4I4iI',*key,x,y,w,h,20+36*len(directions)+o)
    src=path('draft')[:-3]+'hds'
    open(src,'wb').write(data+pack.blob)

