"""Sentinel Droid, a robot from the tech bunkers. Run body/gun/pack in Blender and check in Python with numpy.
The poses of the legs are in art/design/sentinel_droid/walk.json, see trace_walk.py."""
import json, math, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
from robot import *
from trace_walk import Sentinel

NAME, MOBD, STEP = 'sentinel_droid', 0x42, sys.argv[-1]
IDLE, WALK, GUN, SHOT = 1792, 1920, 1664, 1536
CELL, ANCHOR = (84,64), (36,34)
WALKED = json.load(open(K.R+f'art/design/{NAME}/walk.json'))
BODY, POSES = WALKED['body'], WALKED['poses']
HX, HY, HZ, _, _, _, FX, FY, LOW = BODY
RING = 23.2         # height of the bearing: the game draws the turret 10 above the origin, the ground is LOW below it

def upper(l):
    p=Part(); c=metal(11,steel*.68,rust=.66)
    p.lathe([(1.2,1.7),(1.9,2.15),(l*.5,1.95),(l-1.9,2.2),(l-1.3,1.7)],c,12,3.4)
    p.lathe([(1.5,2.3),(2.5,2.4),(2.5,2.1)],metal(13,iron),16); p.lathe([(l-2.6,2.1),(l-2.6,2.35),(l-1.7,2.25)],metal(13,iron),16)
    for a in (-1,1): p.bolt((a*1.9,0,3.1),(a,0,0),.3); p.bolt((0,a*1.95,3.1),(0,a,0),.3)
    return p

def lower(l):
    """A claw: thick below the knee, bent outwards, with a blunt point. Local Y points inwards."""
    p=Part(); t=np.linspace(0,1,26); r=np.interp(t,[0,.08,.25,.6,.9,1],[1.3,1.9,2.25,1.75,1.15,.55]); out=-np.sin(t*math.pi)*1.25
    p.lathe([(1.1+q*(l-1.1),a,0,b) for q,a,b in zip(t,r,out)],metal(21,steel*.68,rust=.64),14,3)
    p.lathe([(1.2,2,0,-.3),(1.3,2.35,0,-.35),(2.5,2.45,0,-.5),(2.5,2.1,0,-.5)],metal(23,iron),16)
    for a in (-1,1): p.bolt((a*2.05,-.8,3.8),(a,0,0),.32); p.bolt((a*1.75,-1.1,6.6),(a,0,0),.28)
    # mud on the point
    v=np.concatenate(p.v); c=np.concatenate(p.c); d=np.clip((v[:,2]-l+3.2+1.6*(noise(v,1.3,27)-.5))/2.4,0,.75)[:,None]; p.v,p.c=[v],[c*(1-d)+dust*d]
    return p

def body(joints):
    m=Part()
    # shell: round, thick, clearly blue; grey frame around it, a dark dish below
    p=Part()
    t=np.linspace(0,math.pi/2,16)
    p.lathe([(HZ-1.2,9.7),*[(HZ-.6+5.3*math.sin(a)**.9,9.9*math.cos(a)**.55+.02) for a in t[:-1]],(HZ+4.7,1.4)],lines(paint(31,wear=.02),(0,),0,.2),64)
    p.lathe([(HZ-5.2,4.6),(HZ-3.6,8),(HZ-2,10)],metal(33,black*2),40)
    ring=metal(35,steel*.75,rust=.66)
    p.lathe([(HZ-2.7,9.6),(HZ-2.7,10.9),(HZ-2.1,11.5),(HZ-.3,11.5),(HZ+.4,10.9),(HZ+.4,9.4)],ring,64)
    for k in range(16):
        a=(k+.5)*math.pi/8; p.bolt((11.45*math.cos(a),11.45*math.sin(a),HZ-1.2),(math.cos(a),math.sin(a),0),.34)
    for a in (-1,1): p.box((-3.1,min(a*10.6,a*13),HZ-4.3),(3.1,max(a*10.6,a*13),HZ-.7),metal(37,iron*1.2),.5); [p.bolt((x,a*12.95,z),(0,a,0),.32) for x in (-2.1,2.1) for z in (HZ-3.4,HZ-1.6)]
    p.lathe([(HZ+3.6,7.4),(HZ+4.75,6.6),(HZ+5.05,4.4)],paint(31,wear=.02),48); p.lathe([(HZ+4,4.5),(RING-.5,4.5),(RING-.3,4.1),(RING-.25,.5)],metal(39,iron),40)
    m.put(p)
    for (a,b),(hip,knee,foot) in zip(Sentinel.corners,joints):
        hip,knee,foot=map(np.array,(hip,knee,foot))
        s=Part(); w=np.array((a*HX,b*HY,HZ)); u=w/np.linalg.norm(w[:2])*(1,1,0)
        s.rod(w-u*5.6,w-u*.6,[(0,2.9),(.75,2.9),(.82,2.55),(1,2.5)],metal(41,steel*.68,rust=.66),16)      # socket at the corner of the frame
        m.put(s)
        outward=np.array((knee[0]-hip[0],knee[1]-hip[1],0)); outward/=np.linalg.norm(outward)+1e-6
        side=np.cross((0,0,1),outward)
        ball=Part(); ball.ball((0,0,0),2.55,paint(43,blue*1.08,wear=-.02)); m.put(ball,hip)
        m.put(upper(np.linalg.norm(knee-hip)),hip,limb(hip,knee,side))
        ball=Part(); ball.ball((0,0,0),2.3,paint(47,blue*1.08,wear=-.02)); m.put(ball,knee)
        m.put(lower(np.linalg.norm(foot-knee)),knee,limb(knee,foot,side))
    finish(m,'body',.52)

def gun():
    """Origin on the axis of the bearing."""
    m=Part(); z=3.5
    # egg, thicker behind
    t=np.linspace(0,math.pi,44); y=5.7-9.5*np.cos(t); fat=np.sin(t)**.78*(1+.13*np.cos(t-math.pi)*-1)
    n=48; a=np.arange(n)*2*math.pi/n; v=[]
    wide=np.interp(y,[-3.8,0,6,11,15.2],[.86,.97,1.04,1.04,.95])
    for q,f,k in zip(y,fat,wide): f=max(f,.03); v.append(np.column_stack([np.sin(a)*5.1*f*k,np.full(n,q),z+np.cos(a)*4.1*f*k]))
    m.add(np.concatenate(v),faces(len(y),n),lines(lines(paint(61,blue*1.05),(1.2,10.8),1,.2),(z-.6,),2,.18))
    m.lathe([(-.4,4.9),(.2,5),(.8,4.7)],metal(63,iron),36,centre=(0,1.2))
    # hatch on the rear
    h=Part(); h.box((-2.7,-2.9,-.3),(2.7,2.9,.75),metal(65,pale*.85,rust=.7),.6)
    for i in (-1,1):
        for j in (-1,1): h.bolt((i*1.95,j*2.1,.75),r=.42)
        h.box((i*2.4-.5,-1,-.5),(i*2.4+.5,1,1),metal(66,iron),.2)
    tilt=-.12; m.put(h,(0,9.4,z+4.05),np.array([[1,0,0],[0,math.cos(tilt),-math.sin(tilt)],[0,math.sin(tilt),math.cos(tilt)]]))
    # clamp and barrel
    c=metal(67,pale*.95,rust=.74)
    m.rod((0,-1.6,z-.1),(0,-5.4,z-.1),[(0,3.5),(.35,3.4),(.42,3.05),(.8,2.9),(1,2.6)],metal(69,steel),28)
    for k in range(8): a=k*math.pi/4+.39; m.bolt((3.2*math.cos(a),-2.6,z-.1+3.2*math.sin(a)),(math.cos(a),0,math.sin(a)),.36)
    m.rod((0,-4.6,z-.1),(0,-20,z-.1),[(0,2.35),(.5,2),(.88,1.72),(.885,2.02),(.99,2.02),(1,1.8)],c,28)
    m.rod((0,-19.6,z-.1),(0,-20.06,z-.1),1.2,black,18)
    finish(m,'gun',.45,.25)

def standing(): return Sentinel.walking(BODY,[v for a,b in Sentinel.corners for v in (a*FX,b*FY,.6)]+[0])[1]

def draw(step):
    base=[(lambda:body(standing()),'idle',heading(d),(0,LOW),0) for d in range(16)]
    for f,q in enumerate(POSES):
        q=[*q[:12],0]       # the game keeps the turret at one height
        base+=[(lambda q=q:body(Sentinel.walking(BODY,q)[1]),f,heading(d),(0,LOW),0) for d in range(16)]
    guns=[(gun,'gun',heading(d),(0,0),0) for d in range(16)]
    if step=='body': sheet(f'{NAME}_{step}',base,CELL,ANCHOR,16)
    if step=='gun': sheet(f'{NAME}_{step}',guns,CELL,ANCHOR,16,shadow=False)

def star(d):
    """Four rays, the longest along the flight."""
    a=d*math.pi/8
    def f(x,y):
        t,s=x*math.sin(a)-y*math.cos(a),x*math.cos(a)+y*math.sin(a)
        ray=lambda u,v,l,w: np.where(np.abs(u)<l,w*(1-np.abs(u)/l)**.8-np.abs(v),-np.hypot(np.maximum(np.abs(u)-l,0),v))
        return np.maximum(ray(t,s,11,1.9),ray(s,t,5.6,1.7))
    return f

def pack():
    from hdpack import Pack
    p=Pack(); s=sheets(NAME+'_body',vivid=1.1,contrast=1.15); g=sheets(NAME+'_gun',vivid=1.1,contrast=1.15)
    for d in range(16):
        p.add('idle',MOBD,IDLE+4*d,d,0,s,d,0,CELL,ANCHOR)
        for f in range(10): p.add('walk',MOBD,WALK+4*d,d,f,s,d,1+f,CELL,ANCHOR)
        p.add('gun',MOBD,GUN+4*d,d,0,g,d,0,CELL,ANCHOR)
    for f in range(4): p.add('shot',MOBD,SHOT,0,f,energy(star(2*f),(40,40),(20,20)),0,0,(40,40),(20,20))
    p.save(NAME)

if STEP in ('body','gun'): draw(STEP)
if STEP=='pack': pack()
if STEP=='check':
    x,y=40,38
    cases=[[(IDLE,d,0,x,y),(GUN,d,0,x,y-10)] for d in range(16)]+[[(WALK,d,f,x,y),(GUN,d,0,x,y-10)] for d in (12,10,4) for f in range(10)]
    cases+=[[(SHOT,0,f,20+40*(f%2),18+36*(f//2)) for f in range(4)]]
    check(NAME,MOBD,cases,(80,66),12); missing(NAME,MOBD,(IDLE,WALK,GUN,SHOT))
