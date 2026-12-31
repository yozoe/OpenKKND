"""Survivors research laboratory, MOBD 57.

Run "reference" and "check" with Blender Python. Run "block", "pass1",
"pass2" and "render" through art/queue/blender.py. Render also packs,
writes construction FX and checks against out/research_lab_old.hds.
UnitStat uses 416 for construction, 480 for placement, 352 for idle and
288 for damage. DockPoint uses 224. Except construction, use slot 8.
"""
import os, sys, struct
sys.dont_write_bytecode=True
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

import subprocess
def read_rgb(path,width):
    bmp=K.R+'art/prototype/out/research_lab_ref.bmp'
    subprocess.run(['sips','--resampleWidth',str(width),'-s','format','bmp',path,'--out',bmp],check=True,stdout=subprocess.DEVNULL)
    d=open(bmp,'rb').read()
    w,h=struct.unpack_from('<ii',d,18)
    n=struct.unpack_from('<H',d,28)[0]//8
    a=np.frombuffer(d,np.uint8,w*abs(h)*n,struct.unpack_from('<I',d,10)[0]).reshape(abs(h),w,n)[:,:,2::-1]
    return a[::-1] if h>0 else a

def half(a):
    return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)

def comparison(lab,name):
    crop=lambda a:a[48:504,72:544]
    goal=read_rgb(DESIGN+'gameview.png',704)[:456,:472]
    top=np.hstack([goal,crop(reference()),crop(lab)])
    row=np.full((280,top.shape[1],3),(204,167,113),np.uint8)
    row[26:254,18:254]=half(crop(lab))
    for j,key in enumerate(['cannon_tower','drillrig','mobile_outpost']):
        d=open(K.R+'bin/HD/'+key+'.hds','rb').read()
        w,h,o=struct.unpack_from('<2iI',d,44)
        p=np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4)
        x,y=450+j*380-w//4,140-h//4
        rgb=p[:,:,2::-1]+(1-p[:,:,3:]/255)*[204,167,113]
        rgb=half(rgb[:h//2*2,:w//2*2])
        row[y:y+len(rgb),x:x+rgb.shape[1]]=rgb
    jpg(name,np.vstack([top,row]))

OUT=K.R+'art/prototype/out'
if STEP!='check':
    from common import *
    from hdpack import Pack, load
from math import sin,cos,pi,tau
W,H,X,Y=152,156,76,63
PATH=OUT+'/research_lab_'
FX=[]
if STEP!='check':V=Vector

# Plan coordinates in projected pixels at slab height. Vertical dimensions
# measure projected rise. Work in local frames for the gate and observatory.
def build(i):
    broken=i==1
    full=i in (0,1,5)
    rng=np.random.default_rng(570)
    concrete=material('cement',(.363,.337,.314),.83,.06,.36,17,.32)
    stone=material('aggregate',(.244,.222,.203),.8,.1,.48,14,.26)
    deck=material('asphalt',(.045,.043,.042),.81,.12,.34,20,.27)
    iron=material('graphite',(.067,.062,.057),.62,.48,.47,11)
    rim=material('nickel',(.218,.201,.19),.53,.52,.33,10)
    steel=material('steel',(.183,.169,.159),.6,.36,.42,15)
    black=material('soot',(.012,.009,.008),.87)
    rust=material('oxide',(.17,.058,.02),.88,.1,.6)
    blue=material('enamel',(.025,.089,.319),.58,.31,.79,10,.31)
    navy=material('old paint',(.018,.052,.214),.63,.3,.74,16,.26)
    faded=material('field repair',(.064,.136,.378),.64,.27,.69,18,.24)
    bronze=material('oxidized brass',(.275,.133,.056),.64,.42,.56)
    cloth=material('sacking',(.206,.129,.072),.94,.01,.58,17,.3)
    chalk=material('spalling',(.377,.342,.318),.84,.1,.39,14)
    red=material('red',(.29,.013,.006))
    yellow=material('safety',(.65,.31,.014),.54,.32,.42)
    amber=material('glass',(.94,.24,.009),.3,.14)
    def world(p):
        x,y,z=p
        return ground(i*W+X+x,Y+y-z,(z+2)*PX/CE)
    def point(kind,p):
        q=world(p)
        FX.append(f'{kind} {q.x/PX-X-i*W:.2f} {-(q.y*SE+q.z*CE)/PX-Y:.2f} {i-2}\n')
    def mesh(v,faces,m,b=0,s=False):
        if STEP=="block":m=material("grey",(.28,)*3,var=0,bump=0)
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
    def surface(fn,aa,bb,m,skip=None):
        v=[world(fn(a,b)) for a in aa for b in bb]
        k=len(bb)
        mesh(v,[(j,j+k,j+k+1,j+1) for j in range(len(v)-k) if j%k!=k-1 and
                (skip is None or not skip(aa[j//k],bb[j%k]))],m,0,True)
    def bolt(p,q,r=.55):
        rod(p,q,r*1.5,rust,10)
        rod(q,tuple(b+.65*(b-a) for a,b in zip(p,q)),r,rim,6)
    def bag(x,y,z,angle):
        def fn(a,b):
            u=4.65*cos(a)*cos(b)
            v=2.8*sin(a)*cos(b)
            return x+u*cos(angle)-v*sin(angle),y+.72*(u*sin(angle)+v*cos(angle)),z+1.56*sin(b)+.18*cos(3*a)
        surface(fn,np.linspace(0,tau,22),np.linspace(-pi/2,pi/2,11),cloth)
        path([fn(t,0) for t in np.linspace(0,tau,17)],.13,bronze)
    if i>=6:
        # Fixed pedestal. Axis and cup centres follow the four originals.
        disk(35,17,11.45,1.9,3.8,iron)
        rod((35,17,15),(35,17,26),.88,rim)
        disk(35,13,20.8,1.8,2.2,bronze)
        disk(35,13,23,1,.65,rim)
        for k in range(4):
            a=k*pi/2+pi/4+(i-6)*pi/8
            x,y=35+10.65*cos(a),13+6.7*sin(a)
            rod((35,13,22),(x,y,22),.68,steel)
            def cup(t,u,r=2.48):
                l=r*cos(t)
                return x+l*sin(a)+r*sin(t)*cos(u)*cos(a),y-.69*l*cos(a)+.69*r*sin(t)*cos(u)*sin(a),22+.69*r*sin(t)*sin(u)
            for r,m in [(2.48,rim),(2.19,iron)]:
                surface(lambda t,u:cup(t,u,r),np.linspace(0,1.68,10),np.linspace(0,tau,21),m)
            path([cup(1.68,t) for t in np.linspace(0,tau,17)],.22,bronze)
        return

    outline=[(-51,36),(-50,40),(2,56),(7,56.6),(11,56),(14,53),(17,49),(20,46),(27,43),(32,42),(35,40),(36,38),(54.7,29),(54.7,26),(30,1),(24,-1.7),(-30,-1),(-35,5),(-41,23)]
    slab(outline,-2,2,deck,.54)
    for j,(x,y) in enumerate(outline):
        a,b=outline[j-1]
        rod((a*.97,22+(b-22)*.94,0),(x*.97,22+(y-22)*.94,0),.16,iron)
        for u in np.arange(0,1,12/max(1,math.hypot(x-a,y-b))):
            q=a+(x-a)*u
            p=b+(y-b)*u
            disk(q*.94,22+(p-22)*.9,0,.57,.21,steel,n=8)
            rod((q,p,.01),(q*.68,22+(p-22)*.68,.01),.11,iron)
            stain(lambda a,b:(q*.98+a,22+(p-22)*.94+b,.055),1.2,.58,iron)
    for j in range(34):
        x,y=rng.normal((-24,36),(5,2))
        stain(lambda a,b:(x+a,y+b,.08),9 if j==0 else rng.uniform(.3,2),4 if j==0 else rng.uniform(.2,1),iron if j%3==1 else black)
    if full:
        for x,y in [(-26,43),(-3,51)]:
            slab([(x-.65,y),(x+.65,y+.3),(x+10.2,y-9.7),(x+8.8,y-10)],.09,.09,red,.03)
    if broken:
        for x,y in [(-48,38),(-17,48),(6,54),(42,33)]:
            path([(x,y,0.2),(x+3,y-4,.21),(x+2,y-6,.21),(x+6,y-10,.21)],.55,black)

    if full:
        # Shaded ledge visible just below the cups in the original.
        slab([(23,-1.55),(23,5),(34,5),(30,.25)],0,.22,iron,.06)
    # Garage and three tapering buttresses
    def G(x,y):return (-1+.93*x+.58*y,34+.305*x-.55*y)
    def gate(*args,**kw):box(*args,fn=G,**kw)
    gate(0,15,0,27,30,15,concrete,.54)
    for j in range(3):
        y=5+10*j
        gate(13.55,y,9,1,9,4,black)
        def rib(z,l):return [(*G(x,y+v),z) for x,v in [(13,-3.6),(l,-3.6),(l,3.6),(13,3.6)]]
        for a,b in zip([0,2,4,6,8,9.5],[2,4,6,8,9.5,10]):
            edge=lambda h:14+7*math.sqrt(1-(h/10)**2)
            solid(rib(a,edge(a)),rib(b,edge(b)),concrete,.09)
        for v in (-2,2):disk(*G(20,y+v),1,.51,.6,iron,n=8)
        for k in range(2):gate(6-k*12,y,15,11.86,9.82,.4,stone,.14)
    gate(0,-.36,0,15,1,12,black)
    for j in range(6):gate(0,-1,j*1.28,11.8,.75,1.06,steel,.19)
    for x in range(-5,6,2):gate(x,-1.5,0,.36,.52,8.4,rim,.06)
    for s in (-1,1):
        gate(6.65*s,-1.3,0,2.3,2.8,12,blue,.34)
        gate(6.65*s,-2.76,.2,2,.4,2,iron)
        for h in (1,10.6):rod((*G(s*6.65,-2.8),h),(*G(s*6.65,-3.18),h),.52,rim)
    gate(0,-1.3,8.2,15.6,2.8,4.3,blue,.32)
    for j in range(12):
        x=rng.uniform(-7,7)
        stain(lambda a,b:(*G(x+a,-2.74),12+b),1.25,.64,bronze if j%3 else rim)
    gate(0,.05,13.75,6,.6,1.35,iron)
    for s in (-1,1):
        gate(s*6.6,-2.78,2,2,.35,1.6,steel)
        bolt((*G(6.6*s,-2.86),11),(*G(6.6*s,-3.25),11),.53)
        for h in (3.4,8,12.6):bolt((*G(11*s,-.05),h),(*G(11*s,-.34),h),.35)
        gate(11*s,0,0,.28,.49,14.95,iron)
    for x in (-3,3):gate(x,-2.75,8.25,.18,.22,4.1,iron,.035)
    gate(0,-2.77,8.34,5.68,.22,3.98,navy)
    for j in range(3):
        y=5+10*j
        for v in (-2.5,2.5):
            gate(14,y+v,10.9,1.2,.52,2.5,rim)
        for h in (1.3,5):
            x=14+7*math.sqrt(1-(h/10)**2)
            rod((*G(x,y-3.6),h),(*G(x,y+3.6),h),.16,steel)
        for k in range(6):
            h=rng.uniform(.2,2.5)
            stain(lambda a,b:(*G(21.08,y+a),h+b),3,.92,rust if k==2 else stone)
    for k in range(5):
        gate(2+1.2*k,6,15.55,1,6,.47,steel if k%2 else rim)
    for j in range(3):
        y=5+10*j
        path([(*G(14+7*math.sqrt(1-(h/10)**2),y-3.63),h) for h in (1,2,4,6,8,9.5,10)],.16,bronze)
        for k in range(4):
            h=rng.uniform(2,8)
            stain(lambda a,b:(*G(15.6+a,y-3.66),h+b),1.4,1.8,stone if k else rust)
    for x in (-7,-3,4,7):
        stain(lambda u,v:(*G(x+u,-2.96),8.7+v),1.36,.76,bronze)
    if i==2:return
    # Observatory drum, segmented walls and inset shutter
    def polar(t,z,r=21):return (-16+r*sin(t),17.5+.61*r*cos(t),z)
    if i==3:
        # In the intermediate frame the western half of the drum is hollow.
        disk(-16,17.5,0,20.9,3,iron,.61)
        for t in np.linspace(0,tau,49)[:-1]:
            slab([polar(a,0,r)[:2] for a,r in [(t,21),(t+tau/48,21),(t+tau/48,15),(t,15)]],
                 2.8,13.05,concrete,.08)
    else:
        disk(-16,17.5,0,21,15.85,concrete,.61)
    disk(-16,17.5,0,21.35,1.4,stone,.61)
    for a in np.arange(-1.4,1.3,.49):
        rod(polar(a,1),polar(a,15),.115,stone)
        box(*polar(a,0)[:2],0,2.4,1.35,3,steel)
        disk(*polar(a,0,21.65)[:2],2,.43,.45,iron,n=8)
    for h in (5,14.5):path([polar(t,h) for t in np.linspace(-1.6,1.6,33)],.12,stone)
    for h,r,m in [(10,21.35,iron),(10.4,21.6,black)]:
        surface(lambda a,b:polar(a,b,r),np.linspace(-.68,-.35,9),[h,13],m)
    path([polar(-.21,14,21.16),polar(-.29,10,21.22),polar(-.18,9,21.24),polar(-.33,5,21.31)],.18,rust)
    for a in (-.62,-.43,.28):
        stain(lambda u,v:polar(a+u/21,8.8+v,21.21),.55,2.52,bronze)
    # Repairs at the foot of the cast drum.
    for k in range(4):bag(-36+k*.25,23+k*.34,1.42+2.15*k,.32*(-1)**k)
    for k in range(6):
        a=-.87+k*.052
        rod(polar(a,.2,22.65),polar(a,5,21.46),.57,steel if k%2 else iron)
    for a,h in [(-.22,6),(.06,3),(-1,10)]:
        path([polar(a-.18+.36*t,15.9-h*4*t*(1-t),21.66) for t in np.linspace(0,1,15)],.38,iron)
    for k in range(18):
        a=rng.uniform(-1.4,.53)
        stain(lambda u,v:polar(a+u/21,2.4+v,21.22),2.3,1.72,stone if k%4 else rust)
    if i==3:
        rod((-16,5,15),(-16,30,15),.7,steel)
        for j in range(11):
            x=-16+j*1.85
            box(x,17.5,15.4,1.8,2*.6*math.sqrt(420-(x+16)**2),.5,stone)
    else:
        disk(-16,17.5,15.8,21.1,3.2,blue if full else concrete)
        for a in np.arange(-1.45,.9,.32):
            rod(polar(a,17),polar(a,17,21.65),.63,iron)
            rod(polar(a,17,21.5),polar(a,17,21.9),.39,rim)
            for j in range(4):
                t=a+rng.uniform(-.14,.14)
                stain(lambda u,v:polar(t+u/21,18.6+v,21.18),1.24,.56,steel)
        for j,(a,b) in enumerate([(-1.65,-1.04),(-1.02,-.56),(-.54,.12),(.14,.87)]):
            paint=[navy,blue,faded,blue][j] if full else stone
            surface(lambda t,h:polar(t,h,21.29),np.linspace(a,b,18),[15.83,19.08],paint)
            bolt(polar(a+.08,17.45,21.32),polar(a+.08,17.45,21.8))
            for k in range(6):
                t=rng.uniform(a,b)
                h=rng.choice([16.1,18.75])
                stain(lambda u,v:polar(t+u/21,h+v,21.52),1.68,.92,bronze if k%2 else steel)
        # Open shell and exposed machinery.
        def dome(a,b,r=18.8):
            x,y=r*sin(a),r*cos(a)*cos(b)
            return -16+.86*x-.51*y,17.5+.61*(.51*x+.86*y),19+.77*r*cos(a)*sin(b)
        arc=np.linspace(0,pi,41)
        disk(-16,17.5,18.94,18.85,.45,iron)
        path([polar(t,19,20.5) for t in np.linspace(-1.36,.85,42)],.24,rim)
        for j in (-1,1):
            x=-25+j*5.3
            box(x,25.5,19.35,2.3,5,6.6,steel,.32,top=.49)
            bolt((x,28,23),(x,28.55,23),.51)
            rod((x,25,25),(x,22.3,29),.97,bronze)
        def axle(t):return (-16-.51*t,17.5+.525*t,23.8)
        rod(axle(-16),axle(8),5.5,iron,32)
        for t in (-13,-8,-3,2,6):
            rod(axle(t),axle(t+1.45),6.5,steel,32)
        def ball(a,b):
            return -26+5.65*sin(a)*cos(b),23+.76*5.65*cos(a)*cos(b),29+4.5*sin(b)
        if full:surface(ball,np.linspace(0,tau,41),np.linspace(-pi/2,pi/2,25),rim)
        for sign in (-1,1):
            def torn(a,b):
                return broken and sign==1 and ((a-.78)/.22)**2+((b-1.06)/.43)**2 < 1+.27*sin(51*a+13*b)
            surface(dome,np.linspace(.425*sign,pi/2*sign,25),arc,concrete,torn)
            surface(lambda r,b:dome(.425*sign,b,r),[17,19.4],arc,iron)
            surface(lambda a,b:dome(a,b,19.4),np.linspace(.425*sign,.54*sign,5),arc,rim)
            for a in (.43,.54,1.03):
                path([dome(sign*a,b,19.45 if a<.6 else 18.9) for b in arc],.19,bronze if a==.54 else iron)
            for b in (.47,1.48,2.22):
                path([dome(sign*a,b,18.91) for a in np.linspace(.54,1.56,21)],.15,steel)
            for b in arc[2:36:5]:
                bolt(dome(sign*.48,b,19.35),dome(sign*.48,b,19.8),.39)
            for k in range(15):
                a=rng.choice([.57,1.04])+rng.uniform(-.03,.05)
                b=rng.uniform(.1,2.3)
                stain(lambda u,v:dome(sign*(a+u/19),b+v/15,19.05),1.2,1.62,stone if k%3 else bronze)
        for j in range(3):
            box(-18+j*1.7,26,19,1.4,4,4+j%2,iron)
            bolt((-18+j*1.7,28,21),(-18+j*1.7,28.4,21),.38)
        surface(lambda a,b:dome(a,b,19.25),np.linspace(.92,1.35,9),np.linspace(.45,1,12),steel)
        for a in (.96,1.28):
            for b in (.51,.91):bolt(dome(a,b,19.28),dome(a,b,19.8),.36)
        # Rear pressure tower
        z=42.1 if full else 23.5
        disk(11,10,0,12.48,z,chalk)
        for h in range(8,int(z),8):disk(11,10,h,12.45,.28,steel)
        def cap(a,b,r=12.45):
            return 11+r*sin(a)*cos(b),10+.62*r*cos(a)*cos(b),z+r*sin(b)*.89
        surface(cap,np.linspace(0,tau,49),np.linspace(0,pi/2,21),chalk)
        def wall(a,h,r=12.67):return 11+r*sin(a),10+.62*r*cos(a),h
        for a in (-1.35,-.36,.33,1.23):
            path([wall(a,3),wall(a,z)],.15,steel)
        for h in (24,32,40):
            if h>=z:continue
            for a in (-.37,.02,.36):
                bolt(wall(a,h),wall(a,h,13.01),.38)
                stain(lambda u,v:wall(a+u/13,h-1.4+v),.42,1.7,bronze)
        if full:
            for a in (-.76,.81,2.38,3.95):
                surface(lambda u,h:(11+13*sin(u),10+.62*13*cos(u),h),
                        np.linspace(a-.23,a+.23,9),[0,z],blue)
                surface(lambda u,b:cap(a+math.atan2(u,cos(b)),math.asin(sin(b)/math.sqrt(1+u*u)),13.1),
                        np.linspace(-.24,.24,9),np.linspace(0,pi/2,19),blue)
                for j in range(12):
                    b=rng.uniform(.02,1.04)
                    t=a+rng.choice([-.23,.23])/cos(b)
                    stain(lambda u,v:cap(t+u/11,b+v/13,13.27),1.28,1.72,bronze if j%2 else rim)
                for j,h in enumerate([8,18,30,37]):
                    top=min([18,30,37,z][j],z)
                    surface(lambda u,b:wall(u,b,13.12),np.linspace(a-.22,a+.22,14),[h+.23,top],[navy,blue,faded,blue][j])
                    path([wall(t,h,13.13) for t in np.linspace(a-.23,a+.23,8)],.17,iron)
                    for k in range(6):
                        t=a+rng.choice([-.196,.196])
                        zz=rng.uniform(h,top)
                        stain(lambda u,v:wall(t+u/13,zz+v,13.24),1.13,1.84,bronze if k%3 else steel)
                for h in range(8,44,6):
                    rod((11+13*sin(a),10+8.1*cos(a),h),(11+13.6*sin(a),10+8.5*cos(a),h),.5,rim)
                    stain(lambda u,v:(11+13.1*sin(a+.19+u/13),10+8.13*cos(a+.19+u/13),h+v),.89,1.28,steel)
            surface(lambda a,h:wall(a,h,12.86),np.linspace(.11,.53,9),[26,31.8],steel)
            for a in (.15,.48):
                for h in (26.6,31.2):bolt(wall(a,h,12.9),wall(a,h,13.44),.4)
            for h in (32,40):
                path([wall(t,h,12.72) for t in np.linspace(-.55,.55,16)],.14,bronze)
            for x in (7,11,15):
                path([(x,18.5,14),(x,18.5,30),(x,18,31),(x,16,31.5)],1.3,steel)
                for h in (21,28.5):
                    disk(x,18.5,h,1.7,.68,rust)
                    disk(x,18.5,h+.6,1.7,.48,rim)
        gate(0,17,15.4,21,13,4.3,stone,.4,top=2)
        gate(0,17,19.7,14,6,.33,iron)
        for j in range(5):gate(0,14.8+j*1.1,20,13,.55,.49,steel)
        for h,r,d,m in [(0,8,5,stone),(5,6,4,steel),(9,6.1,1.8,blue if full else iron),(10.8,5.8,1.1,rim)]:
            disk(35,17,h,r,d,m,n=12,taper=1 if h in (0,10.8) else 0)
        for a in np.linspace(-1.3,1.3,6):
            bolt((35+6*sin(a),17+3.75*cos(a),9.9),(35+6.55*sin(a),17+4*cos(a),9.9),.35)
        if broken:
            # Jagged spalled shell edges, deep soot, exposed ties.
            def breach(fn,w,h):
                radii=rng.uniform(.66,1.15,21)
                def edge(j,scale):
                    a=tau*j/len(radii)
                    return w*cos(a)*scale*radii[j],h*sin(a)*scale*radii[j]
                for k,(scale,m) in enumerate([(1.33,stone),(1.13,iron),(.93,black)]):
                    for j in range(len(radii)):
                        mesh([world(fn(*uv,.33+k*.23)) for uv in [(0,0),edge(j-1,scale),edge(j,scale)]],[(0,1,2)],m)
                for t in (-.32,.18):
                    path([fn(w*t,-h,1),fn(w*t,h*.15,1.4),fn(w*(t+.31),h*.45,1.6)],.32,rust)
                path([fn(-w,0,1),fn(w*.42,h*.33,1.65)],.26,steel)
            breach(lambda u,v,r:wall(.04+u/12,36+v,12.76+r),4.4,5.2)
            breach(lambda u,v,r:dome(.79+u/19,1.05+v/14,17.15+r),3.7,6.2)
            breach(lambda u,v,r:polar(.07+u/21,7+v,21.26+r),2.3,4.4)
            breach(lambda u,v,r:(*G(7+u,7+v),15.95+r),4.8,5)
            for k in range(14):
                x,y=rng.normal((9,41),(3,1.6))
                disk(x,y,.1,rng.uniform(.5,1.64),rng.uniform(.3,1),stone,n=5,taper=.33)
            for fn,pts in [
                (lambda a,h:polar(a,h,21.2),[(.06,15),(-.07,12),(.02,9),(-.12,5),(-.08,3),(-.32,0)]),
                (lambda a,b:dome(a,b,19),[(.46,1.55),(.52,1.25),(.72,1.04),(.55,.55),(.74,.32),(.68,0)]),
                (lambda a,h:(11+12.58*sin(a),10+7.84*cos(a),h),[(-.53,34),(-.17,37),(-.05,39),(.28,40),(.39,43)]),
                (lambda a,b:cap(a,b,12.72),[(.39,0),(.21,.24),(.39,.53),(-.23,.7),(-.46,.88)])]:
                path([fn(*p) for p in pts],.49,black)
                a,b=pts[2]
                c,d=pts[3]
                path([fn(a,b),fn(a+.16,b),fn(a+.27,(b+d)/2)],.3,black)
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
        rod((x,y+4,15),(x,y+4,28),.61,yellow)
        disk(x,y+4,27.5,1.58,.8,iron)
        disk(x,y+4,28.3,1.3,2,amber)
        disk(x,y+4,30.3,1.34,.38,steel)
        point('lamp',(x,y+4,29.3))
        point("weld",(*G(12,-.12),6))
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
            point('weld',dome(.48,1.25,19.8))
            point('weld',(*G(7,-2.7),10))

def jpg(name,pic):
    K.png(PATH+name+'.png',pic.shape[1],len(pic),pic.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+name+'.png','--out',DESIGN+name+'.jpg'],check=True)

def reference():
    pic=np.full((H,W,3),(204,167,113),np.uint8)
    original(pic,X,Y,384,0)
    return pic.repeat(4,0).repeat(4,1)

if STEP=='block':
    sc=reset()
    short_shadows()
    build(0)
    camera(sc,W,H,4)
    render(sc,'research_lab_block.png',4,transparent=True)
    q=load(PATH+'block.png',1,1)
    ref=reference()
    new=q[:,:,2::-1]+ref*(1-q[:,:,3:4]/255)
    jpg('outline',np.hstack([a[48:500,76:540] for a in [ref,.5*(new+ref),new]]))
    sys.exit()

if STEP in ('pass1','pass2'):
    sc=reset()
    short_shadows()
    build(0)
    camera(sc,W,H,4)
    render(sc,'research_lab_'+STEP+'.png',6,transparent=True)
    a=load(PATH+STEP+'.png',1.06,1.12,1.38)
    comparison(a[:,:,2::-1]+(1-a[:,:,3:4]/255)*[204,167,113],STEP)
    sys.exit()

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    for i in ([0,1,2,3,4,6] if preview else [0,1,2,3,4,6,7,8,9]):
        build(i)
        print('built',i,flush=True)
    width=W*(7 if preview else 10)
    width_ground=5*W*PX
    mesh_object('soil',[(-20,-40,0),(width_ground,-40,0),(width_ground,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,width,H,2 if preview else 4)
    render(sc,'research_lab_'+STEP+'.png',4 if preview else 10,transparent=True)
    if not preview:open(K.R+'bin/HD/research_lab.fx','w').writelines(FX)
    if preview:sys.exit()

def pack():
    sheet=load(PATH+'render.png',vivid=1.06,contrast=1.12,blue=1.38)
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
    # The southwest corner of each rotor image carries the dark deck.
    # Copy opaque backing only. Do not duplicate feathered shadows.
    for k in range(6,10):
        ox,oy,src,_=frame(*frames[k])
        rect=cell(k)[(Y-oy)*4:(Y-oy+len(src))*4,(X-ox)*4:(X-ox+src.shape[1])*4]
        back=cell(0)[(Y-oy)*4:(Y-oy+len(src))*4,(X-ox)*4:(X-ox+src.shape[1])*4]
        sy,sx=np.indices(src.shape)
        deck=(src==159)&(sy-oy>=-1)&(sx-ox<33)
        use=deck.repeat(4,0).repeat(4,1)&(back[:,:,3]==255)&(rect[:,:,3]==0)
        assert use.any(), (k,ox,oy)
        rect[use]=back[use]
        print('deck pixels',k-6,use.sum())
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
    previous=PATH+'old.hds'
    if not os.path.exists(previous):previous=OUT+'/queue/research_lab-v1.hds'
    old=open(previous,'rb').read()
    assert old[:20]==data[:20] and len(data)<=1.3*len(old)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        prev=struct.unpack_from('<4I4iI',old,20+36*i)
        assert prev[:4]==(v,w,h,m)
        print(frames[i], 'changed', old[prev[8]:prev[8]+prev[6]*prev[7]*5]!=data[o:o+cw*ch*5])
        records[v,w,h,m]=x,y,px,mask
    fx=[line.split() for line in open(K.R+'bin/HD/research_lab.fx')]
    assert len(records)==len(frames)
    # Soil indices sampled around the slab in 384 and 320. A high alpha
    # threshold on the HD side excludes the soft earth and shadow catcher.
    soil_indices=[0,152,188,192,195,196,197,208,220,226,227,234,235,236,237,238,239]
    def tile(j,old=False,red=False,assembled=False):
        pic=np.full((H,W,3),(204,167,113),np.uint8)
        if old:
            if assembled:original(pic,X,Y,*frames[int(assembled)-1])
            original(pic,X,Y,*frames[j])
        pic=pic.repeat(4,0).repeat(4,1)
        if old:return pic
        for k in ([int(assembled)-1,j] if assembled else [j]):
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
    rows=[result[:906]]
    for base in (1,2):
        for orig in (True,False):
            rows.append(np.hstack([tile(k,old=orig,assembled=base)[120:344,216:608] for k in range(6,10)]))
    jpg('states',np.vstack(rows))
    # Enlarged completed states and the terrain comparison.
    header=np.hstack([read_rgb(DESIGN+'gameview.png',832)[:532,:552]]+
                     [tile(6,assembled=k)[52:584,28:580] for k in (1,2)])
    # Full-height versions of the ground_check crops, with the rotor
    # composed by the actual sprite offsets on both generations.
    grounds=[('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),
             ('surv_20',1900,1500),('mlti_18',2700,2900)]
    def on_ground(buf,bg):
        pic=bg.repeat(2,0).repeat(2,1)
        for j in [0,6]:
            ox,oy,_,_=frame(*frames[j])
            x,y,w,h,off=struct.unpack_from('<4iI',buf,36+36*j)
            x+=(82-ox)*4
            y+=(65-oy)*4
            px=np.frombuffer(buf,np.uint8,w*h*4,off).reshape(h,w,4)
            dst=pic[y:y+h,x:x+w]
            dst[:]=np.minimum(255,px[:,:,2::-1]+dst*(1-px[:,:,3:]/255))
        return half(pic)
    columns=[]
    for level,x,y in grounds:
        subprocess.run(['sips','-c','312','328','--cropOffset',str(y),str(x),
                        K.R+'art/design/maps/'+level+'/map.jpg','--out',PATH+'map.jpg'],
                       check=True,stdout=subprocess.DEVNULL)
        bg=read_rgb(PATH+'map.jpg',328)
        columns.append(np.vstack([on_ground(buf,bg) for buf in (old,data)]))
    jpg('wasteland',np.vstack([header,np.pad(np.hstack(columns),((0,0),(8,8),(0,0)))]))
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP in ('render','pack'):pack()
if STEP in ('render','pack','check'):check()
