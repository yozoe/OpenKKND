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
preview=[rows[i] for i in (0,2,8,9)]
directions=[0,2,4,6,8]
path=lambda s: os.path.join(OUT,name+'_'+s+'.png')

def materials():
    global mats
    mats=[]
    for j,(label,col) in enumerate([
        ('obsidian',(.002,.003,.004)),('enamel',(.015,.211,.62)),
        ('horn',(.026,.018,.013)),('rope',(.21,.116,.057)),
        ('bone',(.43,.30,.17)),('amber',(.9,.196,.012)),
        ('ridge',(.05,.39,.78)),('dust',(.054,.039,.027))]):
        m=material(label,col,.49 if j in (1,6) else .64,0,.42,4,.13)
        nt=m.node_tree
        b=nt.nodes['Principled BSDF']
        b.inputs['Specular IOR Level'].default_value=.23 if j in (1,6) else .034
        if j==5:
            b.inputs['Emission Color'].default_value=(1,.16,.005,1)
            b.inputs['Emission Strength'].default_value=.65
        # Bind weathering to longitudinal and angular coordinates on each shell.
        n=nt.nodes.get('Noise Texture')
        tex=nt.nodes.new('ShaderNodeAttribute')
        tex.attribute_name='shell'
        nt.links.new(tex.outputs['Vector'],n.inputs['Vector'])
        n.inputs['Scale'].default_value=1.35
        n.inputs['Detail'].default_value=3
        if j in (1,6):
            ramp=nt.nodes.get('Color Ramp').color_ramp
            ramp.elements[0].position=.385
            ramp.elements[0].color=(.018,.013,.01,1)
            ramp.elements.new(.409).color=(*[c*.64 for c in col],1)
        mats.append(m)

class Shell:
    def __init__(self):
        self.v,self.f,self.ids,self.uv=[],[],[],[]
        self.seed=0

    def tube(self,a,b,r,m=0,profile=None,flat=1,blue=0,bend=(0,0,0),n=12):
        a,b=V(a),V(b)
        axis=(b-a).normalized()
        u=axis.cross(V((0,0,1)) if abs(axis.z)<.97 else V((0,1,0))).normalized()
        v=u.cross(axis)
        profile=profile or [(-.05,.03),(.04,.75),(.21,1),(.76,.88),(.94,.68),(1.05,.03)]
        start=len(self.v)
        self.seed+=1
        for j,(t,w) in enumerate(profile):
            center=a.lerp(b,t)+V(bend)*(4*t*(1-t))
            for i in range(n):
                p=2*pi*i/n
                self.v.append(center+r*w*(u*cos(p)+v*(flat*sin(p))))
                self.uv.append((r*cos(p),r*sin(p),t*(a-b).length+13*self.seed))
                if j:
                    k=start+(j-1)*n+i
                    l=start+(j-1)*n+(i+1)%n
                    self.f.append((k,k+n,l+n,l))
                    h=sin(p+pi/n)
                    self.ids.append((6 if i==n//4 else 1) if blue and h>1-blue and j>1 and j<len(profile)-1 else m)

    def plate(self,y,z,w):
        # Chevron centre and flared corners from the top and front elevations.
        start=len(self.v)
        for j,(dy,h,s) in enumerate([(-1.65,-.8,.68),(-1.47,-.18,.8),(.25,.44,.95),
                                      (1.32,.76,1),(1.6,.56,1),(1.46,.05,.98),(.1,-2,.65)]):
            for i in range(17):
                x=i/8-1
                self.v.append(V((x*w*s,y+dy+1.4*abs(x),z+h-2.55*abs(x)**1.45)))
                self.uv.append((x*w,dy,y))
                if i and j:
                    k=start+j*17+i
                    self.f.append((k-18,k-17,k,k-1))
                    self.ids.append(0 if j in (1,5,6) else 6 if j==4 or i in (8,9) else 1)

    def finish(self):
        o=mesh_object('carapace',[p*PX for p in self.v],self.f)
        for m in mats:o.data.materials.append(m)
        o.data.polygons.foreach_set('material_index',self.ids)
        attr=o.data.attributes.new('shell','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(self.uv,dtype='f').ravel())

tip=[(-.05,.4),(.05,1),(.45,.64),(.8,.29),(1,.008)]
oval=[(0,.01),(.1,.62),(.27,.91),(.5,1),(.73,.91),(.9,.62),(1,.01)]
def build(t,k):
    s=Shell()
    tube=s.tube
    walk=t==1600
    phase=k*pi/4 if walk else 0
    reach=0 if walk else [-.21,1,.65,.29][k]
    z=5+.46*cos(2*phase)-.5*reach
    tube((0,-9,z),(0,11,z),5.2,0,oval,.72,n=24)
    for i,w in enumerate([3.15,4.88,5.95,5.7,4.9,3.65]):
        s.plate(-6+i*2.57,z+[2,3.27,3.87,3.82,3.19,2.12][i],w)
    tube((0,-5,z),(0,-10,z-.6),2.75,0,oval,.85)
    for side in (-1,1):
        def pt(x,y,h):return V((x*side,y,h))
        for x,r in [(1.3,.63),(2,.32)]:
            tube(pt(x,-8.45,z+.52),pt(x,-9.53,z+.19),r,5,oval)
        tube(pt(1,-9,z-.72),pt(.59,-11,z-1.84),.64,2,tip,bend=pt(.3,0,.32))
        # Two alternating sets of four legs. Stance travels aft, swing clears the ground.
        for i,(x,y) in enumerate([(14,-10),(17,-3),(16,5),(12,13)]):
            a=phase+pi*(i+(side==1))+.23*i
            dy=2.55*sin(a) if walk else 0
            lift=max(0,-cos(a))*2.12 if walk else 0
            hip=pt(3.6,-4.3+3.25*i,z-1.5)
            foot=pt(x+.45*lift,y+dy,lift)
            knee=hip.lerp(foot,.5)
            knee.z=z+1.3+.46*lift
            ankle=knee.lerp(foot,.56)
            ankle.z+=1
            tube(hip,knee,1.06,0,blue=.39)
            tube(knee,ankle,.85,0,blue=.56)
            tube(ankle,foot,.64,0,tip,bend=pt(.25,0,.34))
        # Spread the chelae on wind-up, then snap them forward.
        bob=.61*side*sin(phase)
        elbow=pt(8.6,-7.5,z+.1+bob)
        wrist=pt(13-2*reach,-10.3-2.2*reach,z+.3+bob)
        tube(pt(2.3,-6,z-.75),elbow,1.72,0,blue=.65)
        tube(elbow,wrist,1.52,0,blue=.69)
        palm=pt(14.6-3.25*reach,-11.7-3.4*reach,z+.4+bob)
        tube(wrist,palm,1.86,0,blue=.74)
        for j in (0,1):
            end=pt(21.3-8*reach-j*(5-1.65*reach),-17.8-7*reach-j*1.1,z+bob+(.22 if j else -1))
            bend=pt(1.06 if not j else -.94,-.17,.51)
            tube(palm,end,1.22 if not j else .91,0,[(0,.9),(.21,1),(.53,.72),(.8,.39),(1,.01)],blue=.78,bend=bend)
            for r in (.26,.43,.6):
                p=palm.lerp(end,r)+bend*(4*r*(1-r))
                tube(p,p+pt((1 if j else -1)*(1.8-r),-.61,-.09),.4,2,tip)
    # Tail chain in side elevation. The raised bulb dips during the stride.
    dip=2*(1-cos(phase))+6*reach
    joints=[(8,z),(12,7),(16,10),(19,14),(20,18),(19,21.7),(16,24),(12,24.5),(8,22.6),(6,19)]
    tail=[V((.61*sin(phase)*i/9,y+dip*.27*sin(i*pi/6)-max(0,reach)*max(0,i-4)*1.24,h-dip*(i/9)**1.65)) for i,(y,h) in enumerate(joints)]
    for i,(a,b) in enumerate(zip(tail,tail[1:])):
        if i==8:tube(a,b,.83,0,tip,bend=(0,-.7,.3))
        elif i==7:tube(a,b,2.11,1,oval,n=16)
        else:tube(a,b,2.48-i*.207,0,[(-.08,.62),(.1,.94),(.71,1),(.8,1.06),(.92,.97),(1.08,.61)],n=16)
    for q in (.06,.31,.51):
        a,b=tail[1:3]
        tube(a.lerp(b,q),a.lerp(b,q+.13),2.52,3,n=16)
    for side in [-1,1]:
        tube((side*1.84,13,8),(side*3.64,14.3,10.65),.67,4,tip,bend=(side*.39,0,0))
    s.finish()

if step in ('preview','walk0','walk1','strike'):
    poses={'preview':preview,'walk0':rows[:4],'walk1':rows[4:8],'strike':rows[8:]}[step]
    chunks=[(step,poses)] if step=='preview' else [(step+'_a',poses[:2]),(step+'_b',poses[2:])]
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

def read(s):
    if os.path.exists(path(s+'_b')):
        return np.vstack([load(path(s+suffix),vivid=1.15,contrast=1.15) for suffix in ('_a','_b')])
    return load(path(s),vivid=1.15,contrast=1.15)

if step=='pack':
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
if step in ('check','pack'):check()

