"""Mech, a robot from the tech bunkers. Run preview/legs/upper/pack in Blender and check in Python with numpy.
The poses of the legs are in art/design/mech/walk.json, see trace_walk.py. Not symmetric: long cannon on its right arm (negative X), barrel cluster on its left."""
import json, math, os, struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
from robot import *
from trace_walk import Mech

NAME, MOBD, STEP = 'mech', 0x28, sys.argv[-1]
IDLE, WALK, UPPER, SHOT = 1432, 1560, 1304, 1152
CELL, ANCHOR = (88,80), (38,46)
CELL2, ANCHOR2 = (64,56), (32,26)
CE = math.cos(math.radians(50))
WALKED = json.load(open(K.R+f'art/design/{NAME}/walk.json'))
BODY, POSES = WALKED['body'][:8], WALKED['poses']
LOW = BODY[7]
BOB = [21,21,21,21,18,21,22,21,20,18]       # the game draws the upper body this far above the origin

dark=np.array((.058,.054,.05))

def thigh(l):
    p=Part(); p.box((-1.7,-1.9,-.6),(1.7,1.9,l+.4),metal(101,dark*1.3),.6)
    p.box((-2.25,.9,-1.2),(2.25,2.9,l+.2),paint(103,blue*1.05),.7)          # armour on the upper side
    for z in (.6,l-1.3):
        for a in (-1,1): p.bolt((a*1.45,2.9,z),(0,1,0),.32)
    return p

def shin(l):
    p=Part()
    for a in (-1,1): p.rod((a*1.05,.55,0),(a*1.05,.55,l),.8,metal(105,dark,rust=.64),12)
    p.rod((0,-1.1,1.5),(0,-1.1,l-1.5),[(0,.95),(.55,.95),(.56,.6),(1,.6)],metal(107,steel*.6),12)      # piston
    p.box((-1.95,-1.1,l*.4),(1.95,1.5,l*.4+2),metal(109,dark*1.2),.4)
    return p

def instep(l):
    p=Part(); p.lathe([(0,1.5),(1.2,1.95),(l*.45,2.05),(l-5,1.6),(l-1,1.4)],lines(metal(111,dark,rust=.64),(l*.3,l*.62),2),16,3.2)
    p.box((-1.3,1.3,3),(1.3,2.35,l*.62),metal(113,dark*1.25),.35)
    for z in (4,l*.62-1): p.bolt((0,2.35,z),(0,1,0),.4)
    return p

def foot():
    """Origin at the ankle, Z to the toes, Y up; the sole is 3.6 below."""
    p=Part(); c=metal(115,dark,rust=.64)
    t=np.linspace(0,1,9)
    for a in (-1,1):
        # one toe: wedge, lower to the front
        v=[]
        for q in t:
            z=.2+q*6.6; h=np.interp(q,[0,.6,1],[2.6,1.7,.5]); w=np.interp(q,[0,.8,1],[1.35,1.35,.8]); x=a*(1.5+.25*q)
            v+=[(x-w,-3.6,z),(x+w,-3.6,z),(x+w,-3.6+h*.75,z),(x+w*.7,-3.6+h,z),(x-w*.7,-3.6+h,z),(x-w,-3.6+h*.75,z)]
        p.add(v,faces(9,6),c)
    p.box((-2.1,-3.6,-3.4),(2.1,-1.4,.6),metal(117,dark*1.1),.5)
    # blue cap over the ankle
    p.ball((0,-1.0,-.1),(3.75,3.3,3.9),lines(paint(119,blue*1.1),(-1.9,),1,.25))
    for a in (-1,1): p.bolt((a*3.65,-.8,0),(a,0,0),.45)
    return p

def legs(joints, z, ring):
    """z: height of the hips, ring: height of the bearing."""
    m=Part(); hx=BODY[0]
    # pelvis
    p=Part(); frame=metal(121,dark*.8,rust=.72)
    p.box((-hx+.8,-3.4,z-2.6),(hx-.8,3.4,z+1.6),frame,.8)
    p.rod((-hx-.6,0,z),(hx+.6,0,z),2.2,metal(123,dark,rust=.64),20)
    for s in (-1,1):
        q=Part(); q.add([(-2.2,-3.6,z+1.2),(2.2,-3.6,z+1.2),(1.2,-3.6,z-4.2),(-1.2,-3.6,z-4.2),(-2,-4.7,z+.8),(2,-4.7,z+.8),(1,-4.5,z-3.8),(-1,-4.5,z-3.8)],[(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(0,1,2,3)],paint(125,blue*1.05))
        for x in (-1.3,1.3): q.bolt((x,-4.68,z+.1),(0,-1,0),.3)
        if s<0: m.put(q)
        else: m.put(q,(0,0,0),np.diag((-1.,-1.,1.)))
    m.put(p)
    p=Part(); p.lathe([(z+.5,4.4),(ring-1.5,4.6),(ring-1.5,6.1),(ring-.5,6.1),(ring-.3,5.6),(ring-.3,.4)],metal(127,dark,rust=.64),40)
    for k in range(12): a=(k+.5)*math.pi/6; p.bolt((6.05*math.cos(a),6.05*math.sin(a),ring-1),(math.cos(a),math.sin(a),0),.32)
    m.put(p)
    for side,j in zip((1,-1),joints):
        j=[np.array(q) for q in j]; j[0][2]=z
        for part,(a,b) in ((thigh,(0,1)),(shin,(1,2)),(instep,(2,3))): m.put(part(np.linalg.norm(j[b]-j[a])),j[a],limb(j[a],j[b])*(1.3,1.45,1))
        for q,r,w in ((j[0],2.7,3),(j[1],2.6,2.9),(j[2],2.5,2.8)):
            p=Part(); p.rod((-w,0,0),(w,0,0),r,metal(129,dark,rust=.64),20); [p.rod((s*w,0,0),(s*(w+.35),0,0),r*.55,metal(131,steel*.7),12) for s in (-1,1)]
            m.put(p,q)
        d=j[4]-j[3]; a=.27; d=np.array((0,d[1]*math.cos(a)+d[2]*math.sin(a)*1,d[2]*math.cos(a)-d[1]*math.sin(a)))
        m.put(foot(),j[3],limb((0,0,0),d)*(1.12,1,1.1))
    finish(m,'legs',.52)

def upper():
    """Origin in the middle of the bearing."""
    m=Part(); shell=metal(141,black*2.2,rust=.77); grey=metal(143,dark*1.4,rust=.68)
    m.lathe([(-.3,5.3),(.9,5.3),(1,4.6),(2.4,4.6)],grey,36)
    # dark hull, longer to the front, with vents
    m.ball((0,-3.2,4.1),(6.3,7.8,5),lines(shell,(2.2,),2,.18),40)
    for z,w in ((6.6,2.2),(5.5,2.5)): m.box((-w,-10.6+(6.6-z)*-.35,z-.3),(w,-7.5,z+.3),metal(145,iron*1.5),.15)
    for s in (-1,1): m.box((s*3.2-1,-9.35,2.4),(s*3.2+1,-7,3.5),black*.8,.1); m.box((s*3.2-1.25,-9.1,2.15),(s*3.2+1.25,-7,3.75),metal(147,iron*1.3),.15)
    # machinery behind, with a grille
    m.box((-5.6,-.5,1.8),(5.6,5.4,8.4),metal(149,dark,rust=.72),.7)
    m.box((-2.7,5,2.2),(2.7,6.4,7.4),grey,.4); m.box((-2,6.3,2.9),(2,6.55,6.7),black,.05)
    for z in (3.4,4.3,5.2,6.1): m.box((-2,6.3,z-.14),(2,6.8,z+.14),metal(151,iron*1.5),.05)
    for s in (-1,1):
        m.box((s*4.2-.9,5.2,3),(s*4.2+.9,6.2,6.8),metal(153,iron*1.4),.3)
        m.rod((s*3.4,5.6,2.6),(s*5,3.5,.6),.55,metal(155,iron),10)
    # shoulder plates, slightly falling outwards
    for s in (-1,1):
        p=Part(); p.box((1.9,-3.9,0),(12.6,4.3,2.1),lines(paint(157+s,blue*1.05),(7.6,),0,.16),.45)
        for x in (3,11.4):
            for y in (-2.8,3.2): p.bolt((x,y,2.1),r=.5)
        a=.06; turn=np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]])
        if s<0: p=p.mirrored(); turn=turn*np.array([[1,1,-1],[1,1,1],[-1,1,1]])
        m.put(p,(0,0,8.3),turn)
    # ridge from the back over the top down to the nose
    y=np.array([7.4,4,0,-3.6,-7.4]); z=np.array([9.4,11.8,12.1,11.3,8.1]); v=[]
    for a,b in zip(y,z): v+=[(-1.9,a,b-2.6),(1.9,a,b-2.6),(1.9,a,b-.4),(1.5,a,b),(-1.5,a,b),(-1.9,a,b-.4)]
    m.flat(v,faces(5,6),paint(161,blue*1.12))
    for a,b in ((3,12.1),(-3,11.6)): m.bolt((0,a,b-.1),r=.45)
    # box with an open front on its left shoulder
    x0,x1,y0,y1,z0,z1=2.5,7.5,-2.6,4.6,9.4,14.
    c=paint(163,blue*1.12); w=.75
    m.box((x0,y0,z0),(x0+w,y1,z1),c,.2); m.box((x1-w,y0,z0),(x1,y1,z1),c,.2); m.box((x0+.1,y0,z1-w),(x1-.1,y1,z1+.05),c,.25); m.box((x0+.1,y0,z0),(x1-.1,y1,z0+w),c,.2)
    m.box((x0+.3,y1-2,z0+.3),(x1-.3,y1-.1,z1-.3),black*.7,.1)
    for x in (x0+.8,x1-.8): m.bolt((x,3.6,z1+.05),r=.4)
    # upper arms, one below each plate
    for s in (-1,1):
        a,b=np.array((s*9.5,.8,8.3)),np.array((s*14.4,1.6,.2 if s<0 else 1.))
        m.rod((s*5,.6,6.6),(s*10.5,.8,7),2,metal(165,dark,rust=.72),16)
        p=Part(); l=np.linalg.norm(b-a); p.box((-2.2,-2.4,0),(2.2,2.4,l*.7),grey,.6); p.rod((0,-1.2,l*.3),(0,-1.2,l),.8,metal(167,steel*.7),12); p.rod((0,1.2,l*.3),(0,1.2,l),.8,metal(167,steel*.7),12); p.bolt((s*1.6,0,l*.3),(s,0,0),.6)
        m.put(p,a,limb(a,b,(0,1,0)) if s<0 else limb(a,b,(0,1,0)))
        m.rod(b+(-1.9,0,0),b+(1.9,0,0),2.6,grey,18); m.bolt(b+(s*1.9,0,0),(s,0,0),.8)
    # cannon on its right: a long box with cut edges
    x,z=-14.5,-5.8
    m.box((x-2.7,-3.4,z-3.9),(x+2.7,4.4,z+4),metal(169,steel*.5,rust=.68),.9)
    for y in (-2.4,3.3):
        for h in (-2.6,2.6): m.bolt((x-2.7,y,z+h),(-1,0,0),.42); m.bolt((x+2.7,y,z+h),(1,0,0),.42)
        m.bolt((x-1.5,y,z+4),r=.38); m.bolt((x+1.5,y,z+4),r=.38)
    o=np.array([(-2.3,-1.7),(-1.2,-3.2),(1.2,-3.2),(2.3,-1.7),(2.3,1.7),(1.2,3.2),(-1.2,3.2),(-2.3,1.7)]); v=[]
    for y,k in ((-3,1),(-16.6,1),(-16.6,1.1),(-18,1.1),(-18,.72),(-13,.72)): v+=[(x+a*k,y,z+b*k) for a,b in o]
    c=metal(171,steel*.62,rust=.68)
    def tube(p):
        q=c(p); r=np.max(np.abs((p[:,[0,2]]-(x,z))/(2.3,3.2)),1); return np.where((r[:,None]<.8),black*.6,q)
    m.flat(v,faces(6,8),tube)
    # barrel cluster on its left, with a blue ring and a feed below
    x,z=15.2,-4.6
    m.rod((x,4.6,z),(x,-.6,z),[(0,2.3),(.12,3),(1,3)],metal(173,dark*1.2),24)
    m.rod((x,1.6,z),(x,-2.6,z),[(0,3.2),(.1,3.6),(.9,3.6),(1,3.2)],paint(175,blue*1.15),28)
    for k in range(7):
        a=k*math.pi/3; r=0 if k==6 else 2.1; px,pz=x+r*math.cos(a),z+r*math.sin(a)
        m.rod((px,-2,pz),(px,-8.6,pz),[(0,.98),(.85,.98),(.86,1.1),(1,1.1)],metal(177+k,steel*.8),12); m.rod((px,-8.5,pz),(px,-8.72,pz),.62,black*.6,10)
    m.rod((x,-5.2,z),(x,-5.9,z),3.15,metal(179,steel*.5),24)
    a=np.linspace(0,math.pi,12)
    for p,q in zip(a[:-1],a[1:]): m.rod((x+1.4,2-3*math.cos(p),z-2.6-4.2*math.sin(p)),(x+1.4,2-3*math.cos(q),z-2.6-4.2*math.sin(q)),.75,metal(181,iron*1.1),10)
    finish(m,'upper',.48,.25)

def leg(f,d):
    """Directions 1 to 7 are mirrored pictures in the original: there the other leg is in front, also when standing."""
    q=POSES[f]; z=BODY[1]+q[8]; j=Mech.walking(BODY,q)[1]
    if 0<d<8: j=[[(-x,y,h) for x,y,h in s] for s in reversed(j)]
    return lambda: legs(j,z,(BOB[f]+LOW)/CE)

def attached(table,d,f):
    """How far above the origin the game draws the upper body."""
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL'); return -struct.unpack_from('<i',l.d,l.u(l.u(l.u(l.tab('MOBD')[MOBD]+table+4*d)+4+4*f)+24)+8)[0]//256

def draw(step):
    if step=='preview':
        # legs with the upper body on top, a few directions
        sheet(f'{NAME}_plegs',[(leg(5,d),0<d<8,heading(d),(0,LOW),0) for d in (8,10,14)],CELL,ANCHOR,3,5,24)
        sheet(f'{NAME}_pupper',[(upper,'u',heading(d),(0,0),0) for d in (8,10,14,2)],CELL2,ANCHOR2,4,5,24,shadow=False)
    if step=='legs': sheet(f'{NAME}_legs',[(leg(f,d),(f,0<d<8),heading(d),(0,LOW),0) for f in range(10) for d in range(16)],CELL,ANCHOR,16,tall=True)
    if step=='upper': sheet(f'{NAME}_{step}',[(upper,'u',heading(d),(0,0),0) for d in range(16)],CELL2,ANCHOR2,16,shadow=False)

def capsule(d):
    a=d*math.pi/8
    def f(x,y):
        t,s=x*math.sin(a)-y*math.cos(a),x*math.cos(a)+y*math.sin(a)
        return 3.2-np.hypot(np.maximum(np.abs(t)-4.2,0),s)
    return f

def pack():
    from hdpack import Pack
    p=Pack(); s=sheets(NAME+'_legs',vivid=1.1,contrast=1.15); g=sheets(NAME+'_upper',vivid=1.1,contrast=1.15)
    for d in range(16):
        for f in range(10): p.add('walk',MOBD,WALK+4*d,d,f,s,d,f,CELL,ANCHOR)
        p.add('upper',MOBD,UPPER+4*d,d,0,g,d,0,CELL2,ANCHOR2)
    # the shot: a list of frames without a table, given to Pack as if there were one
    real,shot=p.L.u,p.L.tab('MOBD')[MOBD]+SHOT; p.L.u=lambda o: shot if o==shot else real(o)
    for f in range(4): p.add('shot',MOBD,SHOT,0,f,energy(capsule(2*f),(28,28),(14,14)),0,0,(28,28),(14,14))
    p.L.u=real
    p.save(NAME)

if STEP in ('preview','legs','upper'): draw(STEP)
if STEP=='pack': pack()
if STEP=='check':
    x,y=40,46
    cases=[[(IDLE,d,0,x,y),(UPPER,d,0,x,y-attached(IDLE,d,0))] for d in range(16)]+[[(WALK,d,f,x,y),(UPPER,d,0,x,y-attached(WALK,d,f))] for d in (12,10,4) for f in range(10)]
    cases+=[[(SHOT,None,f,20+40*(f%2),18+36*(f//2)) for f in range(4)]]
    check(NAME,MOBD,cases,(80,74),12); missing(NAME,MOBD,(IDLE,WALK,UPPER))
