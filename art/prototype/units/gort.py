"""GORT, a robot from the tech bunkers. Run preview/body/pack in Blender and check in Python with numpy.
The poses are in art/design/gort/walk.json, see trace_walk.py."""
import json, math, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
from robot import *
from trace_walk import Gort, frames

NAME, MOBD, STEP = 'gort', 0x1C, sys.argv[-1]
IDLE, FIRE, WALK, BEAM = 2620, 2684, 2748, 2364
CELL, ANCHOR = (100,124), (44,72)
SE, CE = math.sin(math.radians(50)), math.cos(math.radians(50))
WALKED = json.load(open(K.R+f'art/design/{NAME}/walk.json'))
BODY, POSES, BOW = WALKED['body'], WALKED['poses'], WALKED['attack']
HX,HZ,THIGH,SHIN,FOOT,SX,SZ,ARM,FORE,TOP,LOW = BODY
POSES = [*POSES[:]]
STAND = [0]*6+[0,.06]*2+[0,0,0]
coat = np.array((.036,.035,.039)); strip = np.array((.15,.115,.095)); dull = np.array((.13,.125,.12)); light = np.array((.35,.36,.375))

def eight(p, z, w, d, c, cut=.35, power=None):
    """Eight sided sections: heights z, half widths w and depths d."""
    v=[]
    for h,a,b in zip(z,w,d): v+=[(a*x,b*y,h) for x,y in ((-1,-1+cut),(-1+cut,-1),(1-cut,-1),(1,-1+cut),(1,1-cut),(1-cut,1),(-1+cut,1),(-1,1-cut))]
    p.flat(v,faces(len(z),8),c)

def torso():
    """Origin between the hips, front is -Y."""
    p=Part(); h=SZ-HZ; c=metal(211,coat,rust=.73)
    a=np.arange(48)*2*math.pi/48
    p.lathe([(-4.6,8.2),(-4.2,9.3),(-2.4,9.6),(-2.2,9.35),(h*.5,9.6),(h+.6,9.3),(h+2.2,7)],lines(c,(-2.3,),2,.2),48,3.4,flat=(1,.72))
    for s in (-1,1):       # strip of lamellae, in front and behind, a little pocket plates beside it
        y=s*6.95
        p.box((-2.75,min(y-.3,y+.1),-1.2),(2.75,max(y-.3,y+.1),h-.5),strip*.35,.12)
        for x in np.linspace(-2.2,2.2,5): p.box((x-.36,min(y,y+s*.4),-1.1),(x+.36,max(y,y+s*.4),h-.6),metal(213,strip*1.15,rust=.72),.16)
        for x in (-1,1):
            for z in np.linspace(1,h-3,5): p.bolt((x*3.4,s*6.9,z),(0,s,0),.3,dull*1.3)
            z0=3 if x*s>0 else h-9
            p.box((x*6.3-1.7,min(s*6.2,s*6.95),z0),(x*6.3+1.7,max(s*6.2,s*6.95),z0+6.5),metal(215+x,coat*1.35,rust=.68),.25)
    for x in (-1,1):
        for y in (-3.6,0,3.6): p.bolt((x*9.6,y,-3.3),(x,0,0),.32,dull*1.4)
    # collar, lower in front
    t=.2; q=Part(); q.lathe([(-1.6,9.2),(-1.1,9.6),(.3,9.3),(1.4,7.4),(2.2,5.1),(2.0,4.4),(.8,4.2)],metal(219,light,rust=.72),48,2.2,flat=(1,.86))
    for k in range(12): b=(k+.5)*math.pi/6; q.bolt((8.5*math.cos(b),7.3*math.sin(b),.75),(.4*math.cos(b),.4*math.sin(b),1),.32,dull*1.5)
    p.put(q,(0,-.1,h+2.4),np.array([[1,0,0],[0,math.cos(t),-math.sin(t)],[0,math.sin(t),math.cos(t)]]))
    # shoulder caps, cut off below
    for s in (-1,1):
        t=np.linspace(0,math.pi/2,12); q=Part()
        q.lathe([(-3.7,4.9),(-3.7,5.35),(-3,5.4),*[(4.7*math.sin(a),5.25*max(math.cos(a),.02)**.8) for a in t]],lines(paint(221+s,blue),(-2.8,),2,.25),36,2.3,flat=(1,.94))
        for k in range(10): b=(k+.5)*math.pi/5; q.bolt((5.3*math.cos(b),5*math.sin(b),-3.3),(math.cos(b),math.sin(b),0),.3,dull*1.5)
        r=s*.16; p.put(q,(s*(SX-.5),0,h+.6),np.array([[math.cos(r),0,math.sin(r)],[0,1,0],[-math.sin(r),0,math.cos(r)]]))
        p.rod((s*6,0,h-1),(s*SX,0,h-.5),2.7,metal(225,coat),16)
    return p

def head():
    """Origin at the foot of the neck."""
    p=Part(); t=np.linspace(0,math.pi/2,12); n=TOP-SZ-3.2
    p.lathe([(0,3.7),(n-4.2,3.7)],metal(231,coat*1.1),32)
    p.lathe([(n-4.8,3.8),(n-4.8,4.35),(n-3.7,4.4),*[(n-3.7+3.9*math.sin(a),4.2*max(math.cos(a),.02)) for a in t]],lines(metal(233,light*1.05,rust=.72),(n-3.6,),2,.2),32)
    for k in range(10): b=(k+.5)*math.pi/5; p.bolt((4.35*math.cos(b),4.35*math.sin(b),n-4.3),(math.cos(b),math.sin(b),0),.28,dull*1.4)
    z=n-6.8
    for s in (-1,1):
        x=s*1.55; p.rod((x,-2.6,z),(x,-6.3,z),[(0,1.45),(.7,1.45),(.72,1.25),(1,1.25)],paint(235,blue*.7,wear=-.2),16)
        p.rod((x,-6.2,z),(x,-6.6,z),[(0,1.05),(.6,.95),(1,.5)],np.array((.05,.30,.95)),16)
    return p

def thigh():
    p=Part(); l=THIGH; eight(p,(-2.4,-1,l*.35,l-4,l-3.2),(3,3.7,3.8,3.5,2.8),(3,3.9,3.9,3.5,2.8),lines(metal(241,coat,rust=.72),(l*.55,),2,.2))
    p.rod((0,0,l-4),(0,0,l),1.9,metal(243,dull),14); p.rod((-2.9,0,l),(2.9,0,l),2.35,metal(245,dull*1.15,rust=.7),20)
    for s in (-1,1): p.bolt((s*2.9,0,l),(s,0,0),1.,dull*1.5); p.bolt((s*2.2,3.75,2),(0,1,0),.3,dull*1.5)
    return p

def boot():
    """Shin with the shaft of the boot; Y is the front."""
    p=Part(); l=SHIN; p.lathe([(1,1.9),(l*.45,2.3)],metal(251,dull),14)
    c=paint(253,blue,low=-99)
    p.lathe([(l*.27,3.3),(l*.25,4.3),(l*.29,4.5),(l*.34,4.25),(l*.7,4.5),(l-1.8,4.75),(l-1.6,5.05),(l-.2,5.05),(l+.8,4.6),(l+2.4,4.4)],lines(c,(l*.33,l-1.7),2,.24),28,2.8)
    p.box((-2.2,-4.7,l*.4),(2.2,-4.2,l*.75),paint(255,blue*.9),.2)
    for x in (-1.6,1.6):
        for z in (l*.44,l*.71): p.bolt((x,-4.7,z),(0,-1,0),.28,dull*1.5)
    return p

def foot():
    """Origin at the ankle, Z to the toes, Y up; the sole is 3.8 below."""
    p=Part(); q=np.array((-4.9,-4.4,-1,2,4.6,7.4,9.6,10.9,11.6)); up=np.array((1.6,2.6,3.4,3.3,2.2,.6,-.6,-1.4,-2.2)); w=np.array((3.6,4.2,4.5,4.5,4.4,4.2,3.7,3.,2.1))
    v=[]
    for z,u,x in zip(q,up,w): v+=[(-x,-2.9,z),(x,-2.9,z),(x,-2.9+(u+2.9)*.55,z),(x*.62,u,z),(-x*.62,u,z),(-x,-2.9+(u+2.9)*.55,z)]
    b=paint(257,blue)
    ribs=lines(b,(-2,-.7,.7,2),0,.2)
    p.flat(v,faces(len(q),6),lambda a: np.where((a[:,2:]>3.5)&(a[:,1:2]>-1.8),ribs(a),b(a)))
    for x in (-1.35,0,1.35): p.rod((x,2.7,3.4),(x,-.2,9.2),.42,paint(259,blue*1.1),8)
    v=[]
    for z,x in zip(q,w):
        k=x+.35; z=z*1.03; v+=[(-k,-3.9,z),(k,-3.9,z),(k,-2.8,z),(-k,-2.8,z)]
    p.add(v,faces(len(q),4),metal(261,dust*.42,rust=.8))
    return p

def upper_arm():
    p=Part(); l=ARM; eight(p,(.6,2,l-3.6,l-2.9),(2.8,3.2,3.3,2.7),(3,3.5,3.4,2.8),lines(metal(271,coat*1.05,rust=.72),(l*.55,),2,.2))
    p.rod((0,0,l-3.4),(0,0,l),1.6,metal(273,dull),14); p.rod((-2.5,0,l),(2.5,0,l),2.05,metal(275,dull*1.15,rust=.7),18)
    for s in (-1,1): p.bolt((s*2.5,0,l),(s,0,0),.8,dull*1.5)
    return p

def fore_arm(side):
    """Y is the front, the thumb is there."""
    p=Part(); l=FORE; e=l*.5; eight(p,(1.9,2.8,e-1,e),(2.6,3.2,3,2.4),(2.8,3.5,3.2,2.5),metal(281,coat*1.05,rust=.7))
    c=paint(283,blue)
    p.lathe([(e-.8,1.9),(e+.5,2.3)],c,14); eight(p,(e+.3,e+1.4,e+4.8,e+5.6),(1.5,1.9,1.8,1.4),(2.1,3,3.1,2.6),c)
    for y in (-2.1,-.1,1.9):
        a=np.array((0,y,e+5)); b=a+(-side*.5,.1,3.1); d=b+(-side*1.2,.25,2.6); r=.92
        p.rod(a,b,r,paint(285,blue*1.08),10); p.ball(b,r*1.02,paint(287,blue*.8),10); p.rod(b,d,[(0,r),(.8,r*.85),(1,r*.4)],paint(289,blue*1.08),10)
    a=np.array((0,2.7,e+2.2)); b=a+(-side*.6,1.7,1.9); d=b+(-side*.6,.3,2.4)
    p.rod(a,b,1.05,c,10); p.ball(b,1.,c,10); p.rod(b,d,[(0,.95),(1,.6)],c,10)
    return p

def robot(q):
    m=Part(); lean,up,dy=q[10:]; joints=Gort.pose(BODY,q)[1]
    turn=lambda a: np.array([[1,0,0],[0,math.cos(a),-math.sin(a)],[0,math.sin(a),math.cos(a)]])
    base=np.array((0,dy,HZ+up)); m.put(torso(),base,turn(lean)); m.put(head(),base+turn(lean)@np.array((0,-.3,SZ-HZ+2.2)),turn(lean*.45))
    parts={k:f() for k,f in (('thigh',thigh),('boot',boot),('foot',foot),('arm',upper_arm))}
    for side,j in zip((1,-1),joints):
        hip,knee,ankle,toe,shoulder,elbow,hand=[np.array(v) for v in j]
        for name,a,b in (('thigh',hip,knee),('boot',knee,ankle),('foot',ankle,toe),('arm',shoulder,elbow)): m.put(parts[name],a,limb(a,b))
        m.put(fore_arm(side),elbow,limb(elbow,hand))
    finish(m,'gort',.55,.12)

def draw(step):
    ground=(0,LOW)
    if step=='preview': sheet(f'{NAME}_p',[(lambda q=q:robot(q),k,heading(d),ground,0) for k,q in enumerate((STAND,BOW)) for d in (8,10,14)],CELL,ANCHOR,3,5,24)
    if step=='body': sheet(f'{NAME}_body',[(lambda q=q:robot(q),k,heading(d),ground,0) for k,q in enumerate((STAND,BOW,*POSES)) for d in range(16)],CELL,ANCHOR,16,tall=True)

# the beam: rings that leave both lenses, grow and fade; how far they are from the robot, by frame
RINGS = [(2.5,),(4.75,),(7,),(9,),(2.5,11),(4.5,13.5),(6,15.5),(8,),(10,),(12,),(13.5,),(15.5,)]
SIZE, MIDDLE = (56,52), (28,26)

def beam(d, f):
    y,x=np.mgrid[:SIZE[1]*16,:SIZE[0]*16]/16+1/32; x=x-MIDDLE[0]; y=y-MIDDLE[1]
    a=heading(d); c,s=math.cos(a),math.sin(a); out=np.zeros(x.shape+(2,))
    t=np.arange(72)*2*math.pi/72
    for far in sorted(RINGS[f],reverse=True):
        r=3.2+(far-2.5)*.35; power=np.interp(far,[2.5,9,15.5],[1,.85,.4]); line=np.interp(far,[2.5,15.5],[.8,.42])
        for eye in (-3.8,3.8):
            px,py,pz=eye+r*np.cos(t),np.full(72,-far),r*np.sin(t)
            X=px*c-py*s; Y=-(px*s+py*c)*SE-pz*CE; near=np.full(x.shape,99.)
            for i in range(72):       # distance to the outline
                ax,ay=X[i],Y[i]; ex,ey=X[(i+1)%72]-ax,Y[(i+1)%72]-ay
                k=np.clip(((x-ax)*ex+(y-ay)*ey)/(ex*ex+ey*ey+1e-9),0,1); near=np.minimum(near,np.hypot(x-ax-k*ex,y-ay-k*ey))
            edge=np.clip((line-near)*3+.5,0,1); glow=np.exp(-np.clip(near-line,0,None)/.8)*.45*(near<line+3)
            alpha=np.maximum(edge,glow)*power; core=np.clip((line*.55-near)*3+.3,0,1)*power
            out[...,0]=1-(1-out[...,0])*(1-alpha); out[...,1]=np.maximum(out[...,1],core)
    out=out.reshape(SIZE[1]*4,4,SIZE[0]*4,4,2).mean((1,3)); alpha,core=out[...,:1],out[...,1:]; alpha[alpha<.03]=0
    rgb=(np.array((1.,.50,.13))*(1-core*.55)+np.array((1.,.95,.75))*core*.55)*alpha
    return np.round(np.concatenate([rgb,alpha,alpha>0],-1)*255).astype(np.uint8)

def pack():
    from hdpack import Pack
    p=Pack(); s=sheets(NAME+'_body',vivid=1.1,contrast=1.15)
    for d in range(16):
        p.add('idle',MOBD,IDLE+4*d,d,0,s,d,0,CELL,ANCHOR)
        p.add('fire',MOBD,FIRE+4*d,d,0,s,d,1,CELL,ANCHOR)
        for f in range(frames(MOBD,WALK,d)): p.add('walk',MOBD,WALK+4*d,d,f,s,d,2+f,CELL,ANCHOR)
        for f in range(12): p.add('beam',MOBD,BEAM+4*d,d,f,beam(d,f),0,0,SIZE,MIDDLE)
    p.save(NAME)

if STEP in ('preview','body'): draw(STEP)
if STEP=='pack': pack()
if STEP=='check':
    x,y=44,66
    cases=[[(IDLE,d,0,x,y)] for d in range(16)]+[[(FIRE,d,0,x,y)] for d in range(0,16,2)]+[[(WALK,d,f,x,y)] for d in (12,10,4) for f in range(11)]
    cases+=[[(BEAM,d,f,24,30),(BEAM,d,f+5,62,30)] for d in (0,3,4,6,8,13) for f in (0,1,2,6)]
    check(NAME,MOBD,cases,(88,84),12); missing(NAME,MOBD,(IDLE,FIRE,WALK,BEAM))
