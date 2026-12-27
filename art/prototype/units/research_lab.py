"""Survivors research laboratory, MOBD 57.

Run "reference" with Blender Python. Run "preview", "render", then "pack"
through art/queue/blender.py. The full render also writes construction FX.
UnitStat uses 416 for construction, 480 for placement, 352 for idle and
288 for damage. DockPoint uses 224. Except construction, use slot 8.
"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + 'art/design/research_lab/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[57]
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(table, f):
    p = L.u(L.u(BASE + table) + 4 + 4*f)
    ox, oy = struct.unpack_from('<ii', L.d, p)
    im = L.u(p+12)
    w, h, px, flags, _ = L.sprite(im)
    return ox, oy, np.frombuffer(px, np.uint8).reshape(h,w), im


def original(canvas, x, y, table, f):
    ox, oy, a, im = frame(table, f)
    y -= oy
    x -= ox
    dst = canvas[y:y+a.shape[0], x:x+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]


# Idle, damaged, three construction lookups, placement, DockPoint.
frames = [(t,0) for t in (384,320,416,420,424,512)]+[(256,i) for i in range(4)]
if STEP=='reference':
    glyphs=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','00202']
    pic=np.full((3*142,3*132,3),165,np.uint8)
    for i,(t,f) in enumerate(frames):
        x,y=(i%3*132, i//3*142) if i<6 else ((i-6)*99,284)
        original(pic,x+65 if i<6 else x+6,y+58,t,f)
        for j,c in enumerate(f'{t}:{f}'):
            for r,v in enumerate(glyphs[ord(c)-48]):
                for k in range(3):
                    if int(v)&(4>>k):pic[y+r+2,x+j*4+k+4]=25
    pic=pic[:350].repeat(6,0).repeat(6,1)
    K.png(DESIGN+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi,tau
W,H,X,Y=152,156,76,63
PATH=OUT+'/research_lab_'
FX=[]
V=Vector

# Plan coordinates in projected pixels at slab height. Vertical dimensions
# measure projected rise. Work in local frames for the gate and observatory.
def build(i):
    broken=i==1
    full=i in (0,1,5)
    rng=np.random.default_rng(570)
    concrete=material('cement',(.278,.256,.238),.83,.06,.39,17,.32)
    stone=material('aggregate',(.173,.162,.147),.8,.1,.48,14,.26)
    deck=material('asphalt',(.059,.056,.054),.81,.12,.34,20,.27)
    iron=material('graphite',(.067,.062,.057),.62,.48,.47,11)
    rim=material('nickel',(.218,.201,.19),.53,.52,.33,10)
    steel=material('steel',(.183,.169,.159),.6,.36,.42,15)
    black=material('soot',(.012,.009,.008),.87)
    rust=material('oxide',(.17,.058,.02),.88,.1,.6)
    blue=material('enamel',(.012,.092,.413),.47,.29,.4,12)
    red=material('red',(.39,.008,.004))
    yellow=material('safety',(.65,.31,.014),.54,.32,.42)
    amber=material('glass',(.94,.24,.009),.3,.14)
    def world(p):
        x,y,z=p
        return ground(i*W+X+x,Y+y-z,(z+2)*PX/CE)
    def point(kind,p):
        q=world(p)
        FX.append(f'{kind} {q.x/PX-X-i*W:.2f} {-(q.y*SE+q.z*CE)/PX-Y:.2f} {i-2}\n')
    def mesh(v,faces,m,b=0,s=False):
        ob=mesh_object(m.name,v,faces,m,s)
        if b:
            mod=ob.modifiers.new('rolled edge','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True
        return ob
    def solid(a,b,m,bev=.18):
        n=len(a)
        fs=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        fs.extend((j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n))
        return mesh([world(p) for p in a+b],fs,m,bev)
    def slab(poly,z,h,m,b=.18):
        solid([(x,y,z) for x,y in poly],[(x,y,z+h) for x,y in poly],m,b)
    def box(x,y,z,w,d,h,m,b=.16,fn=lambda x,y:(x,y),top=0):
        def corners(k,t):
            return [(*fn(x+u*(w/2-t),y+v*(d/2-t)),k) for u,v in [(-1,1),(1,1),(1,-1),(-1,-1)]]
        solid(corners(z,0),corners(z+h,top),m,b)
    def rod(a,b,r,m,n=10):
        u,v=world(a),world(b)
        rot=(v-u).to_track_quat('Z','Y')
        ring=[rot@V((cos(t*tau/n),sin(t*tau/n),0))*PX*r for t in range(n)]
        mesh([c+p for c in (u,v) for p in ring],
             [tuple(reversed(range(n))),tuple(range(n,2*n))]+
             [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],m,min(.11,r*.23))
    def path(pts,r,m):
        for a,b in zip(pts,pts[1:]):rod(a,b,r,m,8)
    def disk(x,y,z,r,h,m,d=.62,n=48,taper=0):
        def loop(k,rad):
            return [(x+rad*cos(t*tau/n),y-rad*d*sin(t*tau/n),k) for t in range(n)]
        solid(loop(z,r),loop(z+h,r-taper),m,min(.29,h*.26))
    def stain(fn,w,h,m):
        a=[rng.uniform(.45,1) for j in range(14)]
        mesh([world(fn(w*cos(t*tau/14)*r,h*sin(t*tau/14)*r)) for t,r in enumerate(a)],[tuple(range(14))],m)
    def surface(fn,aa,bb,m):
        v=[world(fn(a,b)) for a in aa for b in bb]
        k=len(bb)
        mesh(v,[(j,j+k,j+k+1,j+1) for j in range(len(v)-k) if j%k!=k-1],m,0,True)
    if i>=6:
        # Fixed pedestal. Axis and cup centres follow the four originals.
        disk(35,13,10.5,1.9,2,iron)
        rod((35,13,12),(35,13,22),.88,rim)
        disk(35,13,20.8,1.8,2.2,iron)
        disk(35,13,23,1,.65,rim)
        for k in range(4):
            a=k*pi/2+pi/4+(i-6)*pi/8
            x,y=35+10.65*cos(a),13+6.7*sin(a)
            rod((35,13,22),(x,y,22),.68,steel)
            def cup(t,u,r=2.48):
                l=r*cos(t)
                return x+l*sin(a)+r*sin(t)*cos(u)*cos(a),y-.69*l*cos(a)+.69*r*sin(t)*cos(u)*sin(a),22+.69*r*sin(t)*sin(u)
            for r,m in [(2.48,rim),(2.19,steel)]:
                surface(lambda t,u:cup(t,u,r),np.linspace(0,1.68,10),np.linspace(0,tau,21),m)
            path([cup(1.68,t) for t in np.linspace(0,tau,17)],.22,rim)
        return

    outline=[(-51,37),(-49,41),(4,56),(11,56),(19,47),(54.7,29),(54.7,26),(30,1),(24,-1.7),(-30,-1),(-35,5),(-41,23)]
    slab(outline,-2,2,deck,.54)
    for j,(x,y) in enumerate(outline):
        a,b=outline[j-1]
        rod((a*.97,22+(b-22)*.94,0),(x*.97,22+(y-22)*.94,0),.16,iron)
        for u in np.arange(0,1,12/max(1,math.hypot(x-a,y-b))):
            q=a+(x-a)*u
            p=b+(y-b)*u
            disk(q*.94,22+(p-22)*.9,0,.57,.21,steel,n=8)
            rod((q,p,.01),(q*.68,22+(p-22)*.68,.01),.11,iron)
            stain(lambda a,b:(q*.98+a,22+(p-22)*.94+b,.055),1.2,.58,stone)
    for j in range(25):
        x,y=rng.normal((-24,36),(5,2))
        stain(lambda a,b:(x+a,y+b,.08),7 if j==0 else rng.uniform(.3,2),4 if j==0 else rng.uniform(.2,1),iron if j%3 else black)
    if full:
        for x,y in [(-26,43),(-3,51)]:
            slab([(x-.65,y),(x+.65,y+.3),(x+10.2,y-9.7),(x+8.8,y-10)],.09,.09,red,.03)
    if broken:
        for x,y in [(-48,38),(-17,48),(6,54),(42,33)]:
            path([(x,y,0.2),(x+3,y-4,.21),(x+2,y-6,.21),(x+6,y-10,.21)],.55,black)

    # Garage and three tapering buttresses
    def G(x,y):return (-1+.93*x+.58*y,34+.305*x-.55*y)
    def gate(*args,**kw):box(*args,fn=G,**kw)
    gate(0,15,0,27,30,15,concrete,.54)
    for j in range(3):
        y=5+10*j
        gate(13.55,y,9,1,9,4,black)
        def rib(z,l):return [(*G(x,y+v),z) for x,v in [(13,-3.6),(l,-3.6),(l,3.6),(13,3.6)]]
        solid(rib(0,21),rib(6,19),stone,.3)
        solid(rib(6,19),rib(10,14),concrete,.28)
        for v in (-2,2):disk(*G(20,y+v),1,.51,.6,iron,n=8)
        for k in range(2):gate(6-k*12,y,15,11.86,9.82,.4,stone,.14)
    gate(0,-.36,0,15,1,12,black)
    for j in range(6):gate(0,-1,j*1.28,11.8,.75,1.06,steel,.19)
    for s in (-1,1):
        gate(6.65*s,-1.3,0,2.3,2.8,12,blue,.34)
        gate(6.65*s,-2.76,.2,2,.4,2,iron)
        for h in (1,10.6):rod((*G(s*6.65,-2.8),h),(*G(s*6.65,-3.18),h),.52,rim)
    gate(0,-1.3,8.2,15.6,2.8,4.3,blue,.32)
    for j in range(12):
        x=rng.uniform(-7,7)
        stain(lambda a,b:(*G(x+a,-2.74),12+b),.95,.49,steel)
    gate(0,.05,13.75,6,.6,1.35,iron)
    if i==2:return
    # Observatory drum, segmented walls and inset shutter
    def polar(t,z,r=21):return (-16+r*sin(t),17.5+.61*r*cos(t),z)
    disk(-16,17.5,0,21,15,concrete,.61)
    disk(-16,17.5,0,21.35,1.4,stone,.61)
    for a in np.arange(-1.4,1.3,.49):
        rod(polar(a,1),polar(a,15),.115,stone)
        box(*polar(a,0)[:2],0,2.4,1.35,3,steel)
        disk(*polar(a,0,21.65)[:2],2,.43,.45,iron,n=8)
    for h in (5,14.5):path([polar(t,h) for t in np.linspace(-1.6,1.6,33)],.12,stone)
    for h,r,m in [(10,21.35,iron),(10.4,21.6,black)]:
        surface(lambda a,b:polar(a,b,r),np.linspace(-.68,-.35,9),[h,13],m)
    if i==3:
        disk(-16,17.5,15,20.95,.35,iron)
        for j in range(11):
            x=-16+j*1.85
            box(x,17.5,15.4,1.8,2*.6*math.sqrt(420-(x+16)**2),.5,stone)
    else:
        disk(-16,17.5,15,21.1,4,blue if full else concrete)
        for a in np.arange(-1.45,.9,.32):
            rod(polar(a,17),polar(a,17,21.65),.63,iron)
            rod(polar(a,17,21.5),polar(a,17,21.9),.39,rim)
            for j in range(4):
                t=a+rng.uniform(-.14,.14)
                stain(lambda u,v:polar(t+u/21,18.6+v,21.18),1.24,.56,steel)
        # Slit and two concentric rolled lips over the curved roof.
        def dome(a,b,r=18.8):
            x,y=r*sin(a),r*cos(a)*cos(b)
            return -16+.86*x-.51*y,17.5+.61*(.51*x+.86*y),19+.77*r*cos(a)*sin(b)
        arc=np.linspace(0,pi,41)
        surface(lambda a,b:dome(a,b,18.25),np.linspace(-.24,.24,10),arc,iron)
        for b in arc[::2]:rod(dome(-.2,b,18.3),dome(.2,b,18.3),.16,black)
        for s in (-1,1):
            surface(dome,np.linspace(.18*s,pi/2*s,26),arc,rim)
            surface(lambda a,b:dome(a,b,19.44),np.linspace(.17*s,.31*s,5),arc,steel)
            for u in (.17,.31,.85):
                path([dome(u*s,b,19.42 if u<.4 else 18.8) for b in arc],.24 if u<.4 else .14,iron)
            for b in arc[1:31:4]:rod(dome(.246*s,b,19.35),dome(.246*s,b,19.82),.42,rim)
            for b in (.45,1.34,2.2):path([dome(a*s,b) for a in np.linspace(.31,1.55,19)],.13,iron)
        # Rear pressure tower
        z=41.5 if full else 23.5
        disk(11,10,0,12.35,z,concrete)
        for h in range(8,int(z),8):disk(11,10,h,12.45,.28,steel)
        def cap(a,b,r=12.45):
            return 11+r*sin(a)*cos(b),10+.62*r*cos(a)*cos(b),z+r*sin(b)*.89
        surface(cap,np.linspace(0,tau,49),np.linspace(0,pi/2,21),rim)
        if full:
            for a in (-.76,.81,2.38,3.95):
                surface(lambda u,h:(11+13*sin(u),10+.62*13*cos(u),h),
                        np.linspace(a-.23,a+.23,9),[0,z],blue)
                surface(lambda u,b:cap(a+math.atan2(u,cos(b)),math.asin(sin(b)/math.sqrt(1+u*u)),13.1),
                        np.linspace(-.24,.24,9),np.linspace(0,pi/2,19),blue)
                for h in range(8,44,6):
                    rod((11+13*sin(a),10+8.1*cos(a),h),(11+13.6*sin(a),10+8.5*cos(a),h),.5,rim)
                    stain(lambda u,v:(11+13.1*sin(a+.19+u/13),10+8.13*cos(a+.19+u/13),h+v),.89,1.28,steel)
            for x in (7,11,15):
                path([(x,18.5,14),(x,18.5,30),(x,18,31),(x,16,31.5)],1.3,steel)
                for h in (21,28.5):
                    disk(x,18.5,h,1.7,.68,rust)
                    disk(x,18.5,h+.6,1.7,.48,rim)
        gate(0,19,15.4,21,13,5.3,stone,.4,top=2)
        gate(0,19,20.7,14,6,.33,iron)
        for j in range(5):gate(0,16.8+j*1.1,21,13,.55,.49,steel)
        for h,r,d,m in [(0,8,5,stone),(5,6,4,steel),(9,6.1,1.8,blue if full else iron),(10.8,5.8,1.1,rim)]:
            disk(35,13,h,r,d,m,n=12,taper=1 if h in (0,10.8) else 0)
        if broken:
            for fn,pts in [
                (lambda a,h:polar(a,h,21.2),[(.06,15),(-.07,12),(.02,9),(-.12,5),(-.08,3),(-.32,0)]),
                (lambda a,b:dome(a,b,19),[(.46,1.55),(.52,1.25),(.72,1.04),(.55,.55),(.74,.32),(.68,0)]),
                (lambda a,h:(11+12.58*sin(a),10+7.84*cos(a),h),[(-.53,34),(-.17,37),(-.05,39),(.28,40),(.39,43)]),
                (lambda a,b:cap(a,b,12.72),[(.39,0),(.21,.24),(.39,.53),(-.23,.7),(-.46,.88)])]:
                path([fn(*p) for p in pts],.49,black)
                a,b=pts[2]
                c,d=pts[3]
                path([fn(a,b),fn(a+.16,b),fn(a+.27,(b+d)/2)],.3,black)
            for x,y,h in [(-7,19,34),(8,17,39),(6,29,21),(-18,30.6,8)]:
                for r,m in [(3.6,iron),(2.3,black)]:
                    stain(lambda u,v:(x+u,y,h+v),r,r*.8,m)
    if i in (3,4):
        # Bolted steel staging, tube rails, amber beacon and lifting jib.
        x,y=(-36,30) if i==3 else (15,37)
        w=17 if i==3 else 10
        for a in (x,x+w):
            for b in (y,y+4):
                rod((a,b,0),(a,b,16),.65,yellow)
                for h in (1,10,15):disk(a,b,h,1,.92,steel,n=8)
        for h in (10,15):rod((x,y+4,h),(x+w,y+4,h),.64,yellow)
        for a,b in [(0,w),(w,0)]:rod((x+a,y+4,1),(x+b,y+4,10),.53,yellow)
        box(x+w/2,y+2,10,w+2,5,1,steel)
        for j in range(w//2):box(x+2*j,y+2,11,.48,5,.2,iron)
        rod((x,y+4,15),(x,y+4,19),.61,yellow)
        disk(x,y+4,18.5,1.58,.8,iron)
        disk(x,y+4,19.3,1.3,2,amber)
        disk(x,y+4,21.3,1.34,.38,steel)
        point('lamp',(x,y+4,20.3))
        point('weld',(x+w,y+4,10))
        if i==3:
            for a in (-38,-34):rod((a,19,0),(a,19,31),.87,yellow)
            for j in range(6):
                rod((-38,19,j*5),(-34,19,j*5+5),.55,yellow)
                rod((-34,19,j*5),(-38,19,j*5+5),.55,yellow)
            for h in (29,32):rod((-41,19,h),(-19,19,h),.7,yellow)
            for j in range(7):rod((-40+j*3,19,29+j%2*3),(-37+j*3,19,32-j%2*3),.52,yellow)
            box(-40,19,28,4,4,4,iron)
            rod((-20,19,29),(-20,19,21),.27,iron)
            path([(-20,19,21),(-21,19,20),(-20,19,19),(-18.8,19,20)],.5,yellow)
            point('weld',polar(.09,14))
            point('weld',(*G(11,0),15))
        else:
            point('weld',dome(.29,1.2,19.5))
            point('weld',(*G(7,-2.7),10))

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    for i in ([0,1,2,3,4,6] if preview else [0,1,2,3,4,6,7,8,9]):build(i)
    width=W*(7 if preview else 10)
    mesh_object('soil',[(-20,-40,0),(width*PX+20,-40,0),(width*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,width,H,2 if preview else 4)
    render(sc,'research_lab_'+STEP+'.png',4 if preview else 16,transparent=True)
    if not preview:open(K.R+'bin/HD/research_lab.fx','w').writelines(FX)
    sys.exit()

def pack():
    sheet=load(PATH+'render.png',vivid=1.13,contrast=1.12,blue=1.38)
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=X
    y-=Y
    def cell(i):return sheet[:,i*W*4:(i+1)*W*4]
    for i in range(10):
        c=cell(i)
        fade=np.clip(np.minimum.reduce([x+60,66-x,y+53,66-y])/4,0,1)
        if i>=6:
            fade=((abs(x-35)<14)&(y>-20)&(y<4)).astype(float)
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
    # Placement includes the first rotor pose and no ground.
    c=cell(5)
    rotor=cell(6)
    c[:,:,:4]=np.rint(.5*(rotor[:,:,:4]+cell(0)[:,:,:4]*(1-rotor[:,:,3:4]/255)))
    c[:,:,4]=cell(0)[:,:,4]
    rng=np.random.default_rng(57)
    grain=rng.normal(size=(H,W)).repeat(4,0).repeat(4,1)
    grit=rng.normal(size=x.shape)
    r=np.hypot((x-1)/62,(y-38)/39)
    alpha=np.clip((1-r+.041*grain+.025*grit+.025*np.sin(.6*x+.14*y))*4,0,.84)
    soil=np.clip(np.array([43,87,142])+(grain*10+grit*10+8*np.cos(.33*x-.2*y))[...,None],0,255)
    for i in (0,1):
        c=cell(i)
        a=alpha*np.clip((74-abs(x))/6,0,1)*np.clip((90-y)/6,0,1)*(1-c[:,:,3]/255)
        c[:,:,:3]=np.rint(c[:,:,:3]+soil*a[...,None])
        c[:,:,3]=np.rint(c[:,:,3]+255*a)
    p=Pack()
    for j,(t,f) in enumerate(frames):
        p.add('research_lab',57,t,8 if t not in (416,420,424) else (t-416)//4,f,sheet,j,0,(W,H),(X,Y))
    assert {q for q,k in L.h.items() if BASE<=q<L.tab('MOBD')[58] and k==b'TRPS'}=={frame(*tf)[3] for tf in frames}
    p.save('research_lab')


def bounds(mask):
    y,x=np.nonzero(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])


def check():
    data=open(K.R+'bin/HD/research_lab.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,10)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    fx=[line.split() for line in open(K.R+'bin/HD/research_lab.fx')]
    assert len(records)==len(frames)
    # Soil indices sampled around the slab in 384 and 320. A high alpha
    # threshold on the HD side excludes the soft earth and shadow catcher.
    soil_indices=[0,152,188,192,195,196,197,208,220,226,227,234,235,236,237,238,239]
    def tile(j,old=False,red=False,assembled=False):
        pic=np.full((H,W,3),(204,167,113),np.uint8)
        if old:original(pic,X,Y,*frames[j])
        pic=pic.repeat(4,0).repeat(4,1)
        if old:return pic
        for k in ([0,j] if assembled else [j]):
            ox,oy,a,im=frame(*frames[k])
            w,h,v=K.raw_hash(L,im)
            dx,dy,px,mask=records[v,w,h,L.u(im+4)&1]
            alpha=px[:,:,3:].astype(int)
            rgb=px[:,:,2::-1].astype(int)
            if red:
                weights=[2,3,1]
                target=(rgb@weights)[:,:,None]*PAL[26]//(PAL[10]@weights)
                rgb+=np.trunc((np.minimum(alpha,target)-rgb)*mask/255).astype(int)
            x,y=(X-ox)*4+dx,(Y-oy)*4+dy
            dst=pic[y:y+len(px),x:x+px.shape[1]]
            dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
            if not assembled:
                original_mask=~np.isin(a,soil_indices) if k<2 else a>0
                packed_mask=alpha[:,:,0]>(120 if k==5 else 244)
                delta=(bounds(packed_mask)+np.array([dx,dy]*2))/4-bounds(original_mask)
                if k==5:assert alpha.max()==128
                if k<6:assert mask.max()==255
                for kind,u,v,stage in fx:
                    if k==int(stage)+2:
                        row=round((Y+float(v))*4)-y
                        col=round((X+float(u))*4)-x
                        assert packed_mask[row,col], (kind,stage,u,v)
                print(frames[k], 'bbox delta',delta,'OVER 2' if abs(delta).max()>2 else '', 'max alpha',alpha.max())
        for kind,u,v,stage in fx:
            if j!=int(stage)+2:continue
            x,y=round((X+float(u))*4),round((Y+float(v))*4)
            color=(255,65,0) if kind=='lamp' else (0,255,255)
            pic[y-2:y+2,x-9:x+9]=pic[y-9:y+9,x-2:x+2]=color
        return pic
    def pair(j):
        pair=np.hstack([tile(j,True),tile(j)])
        if j>=6:
            return np.hstack([pair[152:292,c+360:c+556] for c in (0,4*W)])
        return pair.reshape(H*2,2,W*4,2,3).mean((1,3)).astype(np.uint8)
    result=np.full((1580,1568,3),(204,167,113),np.uint8)
    for j in range(6):
        x=110+j%2*734
        y=j//2*302
        result[y:y+302,x:x+608]=pair(j)[:302]
    result[906:1046]=np.hstack([pair(j) for j in range(6,10)])
    for j in range(2):
        x=96+j*768
        result[1046:,x:x+608]=tile(6+2*j,red=bool(j),assembled=True)[52:586]
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
