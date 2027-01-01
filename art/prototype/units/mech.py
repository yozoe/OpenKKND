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

import robot

class Part(robot.Part):
    def bolt(self,at,to=(0,0,1),r=.36,c=None):
        super().bolt(at,to,r,iron*.8 if c is None else c*.73)

    def flat(self,v,f,c,step=.65):
        # Sample the octagonal end caps as well as the walls of painted blocks.
        if callable(c) and getattr(c,'detail',False):
            for face in f:
                if len(face)==4: continue
                ring=np.array(v)[list(face)]
                centre=ring.mean(0)
                for a,b in zip(ring,np.roll(ring,-1,axis=0)):
                    super().flat([a,b,centre,centre],[(0,1,2,3)],c,.21)
            f=[face for face in f if len(face)==4]
            step=min(step,.23)
        super().flat(v,f,c,step)

def finish(p,name,*args):
    import bpy
    bpy.context.scene.cycles.filter_width=.92
    ob=robot.finish(p,name,*args)
    ob.data.polygons.foreach_set('use_smooth',np.zeros(len(ob.data.polygons),bool))
    return ob

blue=np.array((.007,.041,.166))
steel=np.array((.133,.124,.115))
iron=steel*.58
dark=np.array((.044,.041,.039))
black=np.array((.006,.005,.005))
cyan=(.002,.43,.74)

def metal(seed,c=steel,low=-99,rust=.8):
    def shade(p):
        grain=noise(p,1.65,seed)
        base=c*(.22+1.55*grain[:,None])
        stain=np.clip((noise(p,2.1,seed+11)-max(.72,rust))*8,0,.74)[:,None]
        return base*(1-stain)+rusty*.48*stain
    return shade

def paint(seed,c=blue,scars=(),soil=False):
    def enamel(p):
        x,y,z=p.T
        n=noise(p,.59,seed)
        stain=noise(p,2.3,seed+1)
        q=c*(.06+1.02*stain+.78*n)[:,None]
        # Rust fans down from the lip of each plate in its local coordinates.
        if seed in (103,119,157,159,183):
            lateral,down={
                103:(abs(x)-1.44,z-.6),119:(x+1.65,2.25-y),
                157:(x-6.1,2.36-z),159:(x-10.4,2.36-z),
                183:(x-16.6,-2.2-z)}[seed]
            width=.64-.12*down+.7*(n-.5)
            run=np.clip((width-abs(lateral+.09*down))*7,0,1)*(down>0)*(down<4)
            if seed in (157,159): run*=y<-3.63
            if seed==119: run*=(z>2.45)*.61
            if seed==103: run*=(y>2.1)*.68
            q+=run[:,None]*(rusty*.81-q)
        for a,b,h,r in scars:
            d=np.linalg.norm(p-(a,b,h),axis=1)-r-1.75*(n-.5)-.84*(stain-.5)
            q[d<.21]=steel*1.63
            q[d<0]=steel*(.24+.54*n[d<0,None])
        if soil:
            dirt=np.clip((.25-y+2*n-1)*.31,0,.86)[:,None]
            q=q*(1-dirt)+dust*(.12+.55*stain[:,None])*dirt
        return q
    enamel.detail=True
    return enamel

def lamp(part,at,half,power):
    x,y,z=at
    a,b=half
    def glass(v):
        radius=((v[:,0]-x)/a)**2+((v[:,1]-y)/b)**2
        return np.array(cyan)*power*(.034+np.exp(-2.6*radius))[:,None]
    part.flat([(x-a,y-b,z),(x+a,y-b,z),(x+a,y+b,z),(x-a,y+b,z)],[(0,1,2,3)],glass,.1)

def shield(p,w,y,start,end,seed):
    def oily(v):
        grime=noise(v,1.36,seed)
        t=(v[:,2]-start)/(end-start)
        q=iron*(.33+1.7*grime[:,None])
        q[grime<.32]*=.21
        q[t>.76]=dust*.38
        q[abs(t-.72)<.063]=black
        return q
    oily.detail=True
    p.box((-w,y-.38,start),(w,y+.38,end),oily,.21)

def light(p):
    if STEP=='block': return
    ob=finish(p,'ion',.7,0)
    tree=ob.data.materials[0].node_tree
    if any(n.type=='EMISSION' for n in tree.nodes): return
    e=tree.nodes.new('ShaderNodeEmission')
    tree.links.new(next(n for n in tree.nodes if n.type=='ATTRIBUTE').outputs['Color'],e.inputs['Color'])
    tree.links.new(e.outputs[0],next(n for n in tree.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])


def thigh(l):
    p=Part(); p.box((-1.7,-1.9,-.6),(1.7,1.9,l+.4),metal(101,dark*1.3),.6)
    p.box((-2.35,.9,-1.2),(2.35,2.9,l+.2),paint(103,blue*1.04,[(2,2.8,2,1.74),(-1.85,2.86,l-.4,1.39)]),.7)          # armour on the upper side
    shield(p,1.68,-1.82,1,l-.6,215)
    for z in (.6,):
        for a in (-1,1): p.bolt((a*1.45,2.9,z),(0,1,0),.32)
    return p

def shin(l):
    p=Part()
    shield(p,1.73,1.28,l*.4+1.9,l-2,216)
    for a in (-1,1): p.rod((a*1.05,.55,0),(a*1.05,.55,l),.8,metal(105,dark,rust=.64),12)
    p.rod((0,-1.1,1.5),(0,-1.1,l-1.5),[(0,.95),(.55,.95),(.56,.6),(1,.6)],metal(107,steel*1.25),12)      # piston
    p.box((-1.95,-1.1,l*.4),(1.95,1.5,l*.4+2),metal(109,dark*1.2),.4)
    p.rod((0,-1.1,l*.51),(0,-1.1,l*.59),1.14,iron,10)
    p.box((-1.9,1.1,2),(1.9,1.83,l*.4),paint(110,blue*.79),.36)
    return p

def instep(l):
    p=Part(); p.lathe([(0,1.5),(1.2,1.95),(l*.45,2.05),(l-5,1.6),(l-1,1.4)],lines(metal(111,dark,rust=.64),(l*.3,l*.62),2),16,3.2)
    shield(p,1.67,-1.99,3.6,l*.63,233)
    p.box((-1.3,1.3,3),(1.3,2.65,l*.62),paint(113,blue*.88,[(1,2.5,4,1)]),.35)
    shield(p,1.21,2.04,l*.62,l-2.45,231)
    for a in (-1,1):
        p.rod((a*1.65,.76,1),(a*1.65,.76,l-2),[(0,.59),(.56,.59),(.57,.43),(1,.43)],metal(114,steel*.87),9)
        p.rod((a*1.65,.76,l*.52),(a*1.65,.76,l*.6),.79,iron,10)
    for z in (4,): p.bolt((0,2.65,z),(0,1,0),.4)
    return p

def foot(glass):
    """Origin at the ankle, Z to the toes, Y up; the sole is 3.6 below."""
    p=Part(); c=metal(115,dark*1.3,rust=.72)
    t=np.array([0,.43,.53,.59,.61,.75,.84,.96,1])
    for a in (-1,1):
        # one toe: wedge, lower to the front
        v=[]
        for q in t:
            z=.2+q*6.6; h=np.interp(q,[0,.55,.94,1],[2.6,1.82,1.32,.5]); w=np.interp(q,[0,.8,1],[1.35,1.35,.8]); x=a*(1.5+.25*q)
            v+=[(x-w,-3.6,z),(x+w,-3.6,z),(x+w,-3.6+h*.75,z),(x+w*.87,-3.6+h,z),(x-w*.87,-3.6+h,z),(x-w,-3.6+h*.75,z)]
        def tread(v):
            n=noise(v,.86,189+a)
            mud=(v[:,1]<-3.58+1.5*n)|(n>.68)
            q=c(v)*1.28
            q[mud]=dust*(.12+.5*n[mud,None])
            q[abs(v[:,2]-4.93)<.24]=black*.4
            return q
        p.flat(v,faces(9,6),tread,.18)
    p.box((-2.1,-3.6,-3.4),(2.1,-1.4,.6),metal(117,dark*1.1),.5)
    # Blue cap over the ankle
    # Segmented boot with a recessed strip in a steel socket.
    p.box((-3.48,-3.12,-3.5),(3.48,1.1,3.4),metal(118,iron),.88)
    p.box((-3.76,-2.27,-3.8),(3.76,2.24,3.74),paint(119,blue*1.37,[(2.8,1.8,3.3,1.8),(-3,1,-3.5,1.3)],True),1.05)
    p.box((-1.62,2,-.04),(1.62,2.43,1.92),black,.25)
    p.box((-2.65,1.98,2.34),(2.65,2.29,2.68),iron*.55,.09)
    lens=Part()
    lamp(lens,(0,0,0),(1.0,.48),.33)
    glass.put(lens,(0,2.48,1.02),np.array([[1,0,0],[0,0,1],[0,-1,0]]))
    for a in (-1,1):
        p.rod((a*3.54,-.41,0),(a*4,-.41,0),1.13,iron,10)
        p.bolt((a*4,-.41,0),(a,0,0),.54,steel)
    return p

def legs(joints, z, ring):
    """z: height of the hips, ring: height of the bearing."""
    m=Part(); lights=Part(); hx=BODY[0]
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
            p=Part(); p.rod((-w,0,0),(w,0,0),r,metal(129,dark,rust=.64),12)
            for s in (-1,1):
                p.rod((s*w,0,0),(s*(w+.35),0,0),r*.79,metal(131,steel),12)
                p.rod((s*(w+.32),0,0),(s*(w+.57),0,0),r*.58,black*2,8)
                p.bolt((s*(w+.58),0,0),(s,0,0),.66,steel)
            m.put(p,q)
        d=j[4]-j[3]; a=.27; d=np.array((0,d[1]*math.cos(a)+d[2]*math.sin(a)*1,d[2]*math.cos(a)-d[1]*math.sin(a)))
        glass=Part()
        turn=limb((0,0,0),d)*(1.12,1,1.1)
        m.put(foot(glass),j[3],turn)
        lights.put(glass,j[3],turn)
    light(lights)
    finish(m,'legs',.81,.08)

def upper():
    """Origin in the middle of the bearing."""
    m=Part(); shell=metal(141,black*2.2,rust=.77); grey=metal(143,dark*1.4,rust=.68)
    m.lathe([(-.3,5.3),(.9,5.3),(1,4.6),(2.4,4.6)],grey,36)
    # dark hull, longer to the front, with vents
    lights=Part()
    m.lathe([(-.6,3.2),(1,4.8),(3.1,6),(6.6,6.2),(8.7,4.8),(9.3,3.3)],lines(metal(144,dark*.82),(2.9,),2,.46),12,3.2,(0,-3.4),(1,1.25))
    m.box((-2.82,-11.76,6.95),(2.82,-10.59,7.98),black*.005,.12)
    m.box((-2.87,-11.62,6.52),(2.87,-10.8,6.79),iron,.1)
    m.box((-2.92,-10.69,7.66),(2.92,-9.7,8.14),metal(201,dark),.14)
    for s in (-1,1):
        m.rod((s*2.99,-10.75,6.95),(s*4,-8.61,8.64),.23,steel,6)
        m.rod((s*4,-8.61,8.64),(s*5.6,-6.1,7.16),.22,iron,6)
        # Hydraulic return hoses between the body and the shoulders.
        hose=[(s*4.9,-4,3),(s*6.84,-4.5,2),(s*8.1,-3.8,3.1),(s*8.3,-3.4,6.6),(s*7.4,-2.9,8.2)]
        for u,v in zip(hose,hose[1:]): m.rod(u,v,.58,metal(155,iron),9)
    # machinery behind, with a grille
    m.box((-5.6,-.5,1.8),(5.6,5.4,8.4),lambda p: metal(149,dark,rust=.72)(p)*(1-.72*np.clip((noise(p,2.9,105)-.5)*5,0,1)[:,None]),.7)
    m.box((-2.7,5,2.2),(2.7,6.4,7.4),grey,.4); m.box((-2,6.3,2.9),(2,6.55,6.7),black,.05)
    for z in (3.4,4.3,5.2,6.1): m.box((-2,6.3,z-.14),(2,6.8,z+.14),metal(151,iron*1.5),.05)
    for s in (-1,1):
        m.box((s*4.2-.9,5.2,3),(s*4.2+.9,6.2,6.8),metal(153,iron*1.4),.3)
        m.rod((s*3.4,5.6,2.6),(s*5,3.5,.6),.55,metal(155,iron),10)
    for s in (-1,1):
        p=Part()
        c=blue*(1.24 if s>0 else .87)
        if s>0: c=c+(.008,.004,.002)
        corners=[(2,-4.42),(11.2,-4.42),(13.1,-2.6),(13.1,2.9),(12,4.48),(2,4.48)]
        def top(v):
            x,y,z=v.T
            n=noise(v,.71,201+s)
            edge=np.minimum.reduce([x-2,13.1-x,4.46-abs(y),(15.6-x-abs(y))*.71])
            chip=np.clip((n*1.93-.53-edge)*6,0,1)[:,None]
            q=paint(158+s,c,[(12,-3.9,2.3,2.45 if s<0 else 1.6),(9 if s>0 else 4,4.5,2.3,1.62)])(v)
            dusting=np.clip((noise(v,3,257+s)-.53)*.62,0,.22)[:,None]
            q=q*(1-dusting)+dust*dusting
            return q*(1-chip)+steel*chip*(.36+n[:,None])
        rings=[(0,.28),(.24,0),(2.04,0),(2.36,.29)]
        v=[(x+np.sign(7-x)*k,y-np.sign(y)*k,h) for h,k in rings for x,y in corners]
        p.flat(v,faces(4,6,False),top,.16)
        p.add(v,[(5,4,3,2,1,0)],dark)
        for i in range(6):
            a,b=v[18+i],v[18+(i+1)%6]
            p.flat([a,b,(7,0,2.36),(7,0,2.36)],[(0,1,2,3)],top,.12)
        for x,y in ((3.3,-3.2),(3.3,3.1),(11.6,2.54)):
            p.bolt((x,y,2.36),r=.52,c=iron)
        if s<0:
            p.box((8,-3.54,2.28),(11.5,-.35,2.57),metal(191,steel*.71),.32)
            for x in (8,11.5): p.rod((x,-3.36,2.54),(x,-.47,2.54),.23,metal(193,rusty*.53),7)
            for y in (-3.46,-.42): p.rod((8,y,2.54),(11.5,y,2.54),.22,iron,7)
        a=.055
        turn=np.array([[math.cos(a),0,s*math.sin(a)],[0,1,0],[-s*math.sin(a),0,math.cos(a)]])
        m.put(p if s>0 else p.mirrored(),(0,0,8.25),turn)
    # ridge from the back over the top down to the nose
    y=np.array([7.4,4,0,-3.6,-7.4]); z=np.array([9.4,11.8,12.1,11.3,8.1]); v=[]
    for a,b in zip(y,z): v+=[(-1.9,a,b-2.6),(1.9,a,b-2.6),(1.9,a,b-.4),(1.5,a,b),(-1.5,a,b),(-1.9,a,b-.4)]
    m.flat(v,faces(5,6),paint(161,blue*1.16,[(-1.5,-6,9.5,1.5)]))
    for a,b in ((3,12.1),(-3,11.6)): m.bolt((0,a,b-.1),r=.45)
    # box with an open front on its left shoulder
    x0,x1,y0,y1,z0,z1=2.5,7.5,-2.6,4.6,9.4,14.
    c=paint(163,blue*.88,[(7,-2,14,1.31)]); w=.75
    m.box((x0,y0,z0),(x0+w,y1,z1),c,.2); m.box((x1-w,y0,z0),(x1,y1,z1),c,.2); m.box((x0+.1,y0,z1-w),(x1-.1,y1,z1+.05),c,.25); m.box((x0+.1,y0,z0),(x1-.1,y1,z0+w),c,.2)
    m.box((x0+.3,y1-2,z0+.3),(x1-.3,y1-.1,z1-.3),black*.7,.1)
    for x in (2.88,7.12):
        m.box((x-.33,-2.79,9.97),(x+.33,-2.45,13.97),metal(197,steel),.14)
    m.box((2.58,-2.79,13.48),(7.46,-2.45,14.07),iron,.11)
    m.box((3.15,-1.95,10.05),(6.87,-1.7,13.34),black*.12,.09)
    lights.box((4.63,-2.04,11.43),(5.37,-1.93,12.14),np.array(cyan)*.18,.12)
    m.box((2.87,3.68,13.85),(7.11,4.99,14.65),dark,.26)
    lamp(lights,(5,4.36,14.67),(1.78,.51),.58)
    for x in (x0+.8,x1-.8): m.bolt((x,3.6,z1+.05),r=.4)
    # upper arms, one below each plate
    for s in (-1,1):
        a,b=np.array((s*9.5,.8,8.3)),np.array((s*14.4,1.6,.2 if s<0 else 1.))
        m.rod((s*5,.6,6.6),(s*10.5,.8,7),2,metal(165,dark,rust=.72),16)
        p=Part(); l=np.linalg.norm(b-a); p.box((-2.2,-2.4,0),(2.2,2.4,l*.7),grey,.6); p.rod((0,-1.2,l*.3),(0,-1.2,l),.8,metal(167,steel*.7),12); p.rod((0,1.2,l*.3),(0,1.2,l),.8,metal(167,steel*.7),12); p.bolt((s*1.6,0,l*.3),(s,0,0),.6)
        shield(p,1.94,2.32,1.1,l*.74,220+s)
        m.put(p,a,limb(a,b,(0,1,0)))
        m.rod(b+(-1.9,0,0),b+(1.9,0,0),2.6,grey,18); m.bolt(b+(s*1.9,0,0),(s,0,0),.8)
    # cannon on its right: a long box with cut edges
    x,z=-14.5,-5.8
    m.box((x-2.7,-3.4,z-3.9),(x+2.7,4.4,z+4),metal(169,steel*.5,rust=.68),.9)
    for y in (-2.4,):
        for h in (-2.6,2.6): m.bolt((x-2.7,y,z+h),(-1,0,0),.42); m.bolt((x+2.7,y,z+h),(1,0,0),.42)
        m.bolt((x-1.5,y,z+4),r=.38); m.bolt((x+1.5,y,z+4),r=.38)
    for side in (-1,1):
        u=x+side*2.77
        m.box((u-.27,-2.6,z-1.61),(u+.27,3.2,z+1.6),metal(168,iron),.31)
        for y in (-1.84,2.55):
            m.bolt((u+side*.23,y,z),(side,0,0),.48,steel)
    for y in (-3.5,-4.55,-5.6):
        m.box((x-2.72,y-.31,z-3.12),(x+2.72,y+.31,z+3.47),metal(170,iron),.5)
    m.box((x-2,-6,z-2.75),(x+2,-3,z+2.77),dark,.51)
    for s in (-1,1):
        a=x+s*1.64
        m.box((a-.79,-17.72,z-2.94),(a+.79,-5.43,z+2.98),lines(metal(171+s,steel*1.02),(-15.88,),1,.43),.23)
        u=x+s*.8
        m.box((u-.14,-17.58,z-2.8),(u+.14,-6,z+2.94),black,.07)
        lights.rod((u,-16.75,z+2.97),(u,-6,z+2.97),.067,(.009,.069,.088),6)
    m.box((x-.8,-17.05,z-2.52),(x+.8,-5.3,z+2.63),black,.13)
    def core(v):
        t=np.clip((-v[:,1]-6)/11,0,1)
        return np.array(cyan)*((.19+.83*t**2)*(.55+.86*noise(v,1.12,184))*(1-2*(v[:,0]-x)**2))[:,None]
    lights.flat([(x-.49,-17.12,z+2.84),(x+.49,-17.12,z+2.84),
                 (x+.49,-6,z+2.84),(x-.49,-6,z+2.84)],[(0,1,2,3)],core,.12)
    lights.flat([(x-.47,-17.12,z-2.1),(x+.47,-17.12,z-2.1),
                 (x+.47,-17.12,z+2.84),(x-.47,-17.12,z+2.84)],[(0,1,2,3)],
                lambda v: core(v)*(.13+.88*np.exp(-.5*(v[:,2]-z-1.48)**2))[:,None],.15)
    for side in (-1,1):
        u=x+side*2.41
        m.box((u-.08,-16.15,z+1.5),(u+.08,-6,z+1.94),iron*.44,.06)
    m.box((x-2.54,-11.02,z-3.03),(x+2.54,-9.88,z+3.29),metal(176,iron),.19)
    # barrel cluster on its left, with a blue ring and a feed below
    x,z=15.2,-4.6
    m.rod((x,4.6,z),(x,-.6,z),[(0,2.3),(.12,3),(1,3)],metal(173,dark*1.2),24)
    m.rod((x,1.6,z),(x,-2.6,z),[(0,3.2),(.1,3.6),(.9,3.6),(1,3.2)],paint(175,blue*.76),28)
    for y in (1.52,2.63):
        m.rod((x,y+.39,z),(x,y-.39,z),3.57,metal(181,iron),12)
    for k in range(6):
        a=k*math.pi/3
        px,pz=x+2.17*math.cos(a),z+2.17*math.sin(a)
        m.rod((px,-2,pz),(px,-8.6,pz),[(0,.97),(.74,.97),(.76,1.05),(.94,1.05),(1,.86)],metal(177+k,steel*.94),10)
    m.rod((x,-2,z),(x,-8.41,z),1.23,black,12)
    for k in range(12):
        points=[(x+1.03*math.cos(a),-8.55,z+1.03*math.sin(a)) for a in (k*math.pi/6,(k+1)*math.pi/6)]
        lights.flat(points+[(x,-8.73,z)]*2,[(0,1,2,3)],
                    lambda v: np.array(cyan)*(.07+1.52*np.exp(-2.9*((v[:,0]-x)**2+(v[:,2]-z)**2)))[:,None],.1)
    cuff=paint(183,blue*1.58,[(x+2,-6,z+2,1.42),(x-2.45,-5.7,z+2,1.15)])
    m.rod((x,-2,z),(x,-6.42,z),3.36,cuff,18)
    m.rod((x,-5.95,z),(x,-6.44,z),3.39,metal(230,iron),18)
    a=np.linspace(0,math.pi,12)
    for p,q in zip(a[:-1],a[1:]): m.rod((x+1.4,2-3*math.cos(p),z-2.6-4.2*math.sin(p)),(x+1.4,2-3*math.cos(q),z-2.6-4.2*math.sin(q)),.75,metal(181,iron*1.1),10)
    finish(m,'upper',.79,.09)
    light(lights)

def leg(f,d):
    """Directions 1 to 7 are mirrored pictures in the original: there the other leg is in front, also when standing."""
    q=POSES[f]; z=BODY[1]+q[8]; j=Mech.walking(BODY,q)[1]
    if 0<d<8: j=[[(-x,y,h) for x,y,h in s] for s in reversed(j)]
    rise=attached(WALK,d,f)
    assert abs(rise-BOB[f])<=1
    return lambda: legs(j,z,(rise+LOW)/CE)

from functools import lru_cache

@lru_cache(None)
def level_data():
    return K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')

@lru_cache(None)
def attached(table,d,f):
    """How far above the origin the game draws the upper body."""
    l=level_data(); return -struct.unpack_from('<i',l.d,l.u(l.u(l.u(l.tab('MOBD')[MOBD]+table+4*d)+4+4*f)+24)+8)[0]//256

def draw(step):
    if step=='preview':
        # legs with the upper body on top, a few directions
        sheet(f'{NAME}_plegs',[(leg(5,d),0<d<8,heading(d),(0,LOW),0) for d in (8,10,14)],CELL,ANCHOR,3,5,24)
        sheet(f'{NAME}_pupper',[(upper,'u',heading(d),(0,0),0) for d in (8,10,14,2)],CELL2,ANCHOR2,4,5,24,shadow=False)
    if step=='legs': sheet(f'{NAME}_legs',[(leg(f,d),(f,0<d<8,attached(WALK,d,f)),heading(d),(0,LOW),0) for f in range(10) for d in range(16)],CELL,ANCHOR,16,samples=10,tall=True)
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
    for sheet_ in (s,g):
        b,gc,r=sheet_[...,:3].astype(np.int16).transpose(2,0,1)
        sheet_[...,4][(gc>.636*b)|(b-r<20)]=0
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
if STEP=='final':
    draw('upper')
    draw('legs')
    pack()
DESIGN=Path(K.R)/'art/design/mech'
OUT=Path(K.R)/'art/prototype/out'
DIRS=(0,4,6,8,12,10)
if STEP in ('block','round1','round2','round3'):
    if STEP=='block':
        import robot
        def finish(p,name,*args):
            p.c=[np.full_like(v,.2) for v in p.v]
            return robot.finish(p,name,.85,0)
    for tag,builds,cell,anchor in (
        ('base',[(leg(5,d),0<d<8,heading(d),(0,LOW),0) for d in DIRS],CELL,ANCHOR),
        ('top',[(upper,'u',heading(d),(0,0),0) for d in DIRS],CELL2,ANCHOR2)):
        name='mech_'+STEP+tag
        sheet(name,builds,cell,anchor,len(DIRS),4,8,shadow=False,tall=tag=='base')
        np.save(OUT/(name+'.npy'),sheets(name,vivid=1.1,contrast=1.15))

def jpeg(name,pic):
    path=OUT/('mech_'+name+'.png')
    K.png(path,pic.shape[1],pic.shape[0],pic.astype('uint8').tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',str(path),'--out',str(DESIGN/(name+'.jpg'))],capture_output=True,check=True)

def bitmap(path,*args):
    out=OUT/'mech_bitmap.bmp'
    subprocess.run(['sips',*args,'-s','format','bmp',str(path),'--out',str(out)],capture_output=True,check=True)
    b=out.read_bytes()
    w,h=struct.unpack_from('<ii',b,18)
    a=np.frombuffer(b,np.uint8,offset=struct.unpack_from('<I',b,10)[0]).reshape(abs(h),-1)[:,:w*3].reshape(abs(h),w,3)
    return a[::1 if h<0 else -1,:,::-1]

def archive(path):
    b=path.read_bytes()
    records=[struct.unpack_from('<4I4iI',b,20+36*i) for i in range(struct.unpack_from('<I',b,12)[0])]
    return b,{r[:4]:r[4:] for r in records}

def setup():
    global lvl,pal,old,new,tank
    lvl=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    old=archive(OUT/'queue/mech-v2.hds')
    new,tank=[archive(Path(K.R)/('bin/HD/'+n+'.hds')) for n in ('mech','plasma_tank')]

def frame(t,d,f=0,m=MOBD):
    o=lvl.tab('MOBD')[m]+t
    return lvl.u((o if d is None else lvl.u(o+4*d))+4+4*f)

def mount(fr):
    return np.array(struct.unpack_from('<ii',lvl.d,lvl.u(fr+24)+4))//256

def over(dst,a,x,y):
    i,j=max(0,-y),max(0,-x)
    q=dst[max(y,0):max(y,0)+a.shape[0]-i,max(x,0):max(x,0)+a.shape[1]-j]
    p=a[i:i+len(q),j:j+q.shape[1]]
    q[:]=np.minimum(255,p[...,2::-1]+q*(1-p[...,3:4]/255))

def sprite(pack,d,f=None,bg=(202,170,120),pad=0,solid=False):
    tile=np.empty((256 if pack is tank else 208+2*pad,280 if pack is tank else 208+2*pad,3),np.uint8); tile[:]=bg
    is_tank=pack is tank
    fr=frame(1048,d,0,36) if is_tank else frame(IDLE if f is None else WALK,d,f or 0)
    top=frame(920,d,0,36) if is_tank else frame(UPPER,d)
    for k,r in enumerate((fr,top)):
        x,y=np.array([140,150] if is_tank else [104+pad,154+pad])+4*k*mount(fr)
        if isinstance(pack,str):
            cell,anchor=[(CELL,ANCHOR),(CELL2,ANCHOR2)][k]
            a=np.load(OUT/('mech_'+pack+('top' if k else 'base')+'.npy'))
            start=DIRS.index(d)*cell[0]*4
            over(tile,a[:,start:start+4*cell[0]],x-4*anchor[0],y-4*anchor[1])
            continue
        im=lvl.u(r+12)
        x,y=np.array([x,y])-4*np.array(struct.unpack_from('<ii',lvl.d,r))
        if pack is None:
            w,h,b,*_=lvl.sprite(im)
            q=np.frombuffer(b,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            a=np.dstack((pal[q][...,::-1]*(q[...,None]>0),(q>0)*255))
        else:
            w,h,v=K.raw_hash(lvl,im)
            dx,dy,w,h,o=pack[1][v,w,h,lvl.u(im+4)&1]
            x+=dx;y+=dy
            a=np.frombuffer(pack[0],np.uint8,w*h*4,o).reshape(h,w,4)
        if solid and pack is not None:
            a=a.copy()
            a[a[...,3]<220]=0
        over(tile,a,x,y)
    return tile

def grid(pics,n):
    return np.vstack([np.hstack(pics[i:i+n]) for i in range(0,len(pics),n)])

def compare(pack,scale=3):
    dirs=(6,8,12,0)
    models=grid([sprite(pack,d,5 if isinstance(pack,str) else None) for d in dirs],2).repeat(scale,0).repeat(scale,1)
    size=len(models)
    ref=bitmap(DESIGN/'gameview.png','-Z',str(size))
    left=np.full((max(size,len(ref)+464),size,3),(202,170,120),np.uint8);left[:len(ref)]=ref
    models=np.pad(models,((0,len(left)-len(models)),(0,0),(0,0)),mode="edge")
    for k,p in enumerate((tank,pack)):
        for i,d in enumerate(dirs):
            a=sprite(p,d,5 if isinstance(p,str) else None)
            x=int((i+.5)*size/4)-a.shape[1]//2
            y=len(ref)+256*k
            left[y:y+len(a),x:x+a.shape[1]]=a
    return np.hstack((left,models))

if STEP.startswith('see'):
    setup(); tag=STEP[3:]
    if tag=='block':
        jpeg('outline',grid([(sprite(None,d).astype(float)*.51+sprite(tag,d,5)*.49) for d in DIRS],3).repeat(2,0).repeat(2,1))
    else: jpeg(tag,compare(tag))

def key(fr):
    im=lvl.u(fr+12)
    w,h,v=K.raw_hash(lvl,im)
    return v,w,h,lvl.u(im+4)&1

def verify():
    assert new[1].keys()==old[1].keys() and len(new[1])==180
    first=archive(OUT/'queue/mech-v1.hds')
    assert len(new[0])<=1.5*min(len(old[0]),len(first[0]))
    for f in range(4):
        k=key(frame(SHOT,None,f))
        def payload(pack):
            x,y,w,h,o=pack[1][k]
            return x,y,w,h,pack[0][o:o+w*h*5]
        assert payload(new)==payload(old)==payload(first)
    for table,count in ((IDLE,1),(WALK,10),(UPPER,1)):
        for d in range(16):
            at=lvl.u(lvl.tab('MOBD')[MOBD]+table+4*d)+4
            assert all(at+4*f in lvl.ptr for f in range(count))
            assert at+4*count not in lvl.ptr
            for f in range(count):
                x,y,w,h,o=new[1][key(frame(table,d,f))]
                b,g,r,a=np.frombuffer(new[0],np.uint8,w*h*4,o).reshape(-1,4).astype(int).T
                mask=np.frombuffer(new[0],np.uint8,w*h,o+w*h*4)
                assert not mask[(g>.64*b)&(b>r+30)&(g>42)].any()
                assert np.any(mask>128)
    for d in range(16):
        errors=[]
        for f in range(10):
            fr=frame(WALK,d,f)
            ring=(attached(WALK,d,f)+LOW)/CE
            errors.append(np.linalg.norm(mount(fr)-(0,LOW-ring*CE)))
            if key(fr)==key(frame(IDLE,d)):
                assert np.array_equal(mount(fr),mount(frame(IDLE,d)))
        x,y,w,h,o=new[1][key(frame(UPPER,d))]
        px=np.frombuffer(new[0],np.uint8,w*h*4,o).reshape(h,w,4).astype(float)
        mask=np.frombuffer(new[0],np.uint8,w*h,o+w*h*4).reshape(h,w)
        b,g,r,a=px.transpose(2,0,1)
        lit=(g>.64*b)&(g>95)&(b>r+65)
        assert not np.any(mask[lit])
        # Follow the projected axis of the exposed rail, ignoring the other lamps.
        ox,oy=struct.unpack_from('<ii',lvl.d,frame(UPPER,d))
        t=heading(d)
        u=np.linspace(-17.5,-8.4,38)
        cx=4*(-14.5*math.cos(t)-u*math.sin(t)+ox)-x
        cy=4*(-(-14.5*math.sin(t)+u*math.cos(t))*math.sin(math.radians(50))+2.87*CE+oy)-y
        count=sum(lit[round(j)-2:round(j)+3,round(i)-2:round(i)+3].any() for i,j in zip(cx,cy))
        print('%02d bearing max %.3f px, rail %d/38'%(d,max(errors),count))
        assert max(errors)<.001 and count>0
    print(len(new[1]),'sprites, four unchanged shots, bytes',len(new[0]))

def proof():
    sand=(208,177,128)
    # Preserve native 4x pixels. Adjacent cells share empty margins around the feet.
    board=np.full((1600,1600,3),sand,np.uint8)
    for row in range(8):
        count=4 if row<4 else 5
        for col in range(count):
            if row<4:
                d,f=row*4+col,None
                origin=153+202*row
                shift={3:-14,5:-14,11:14,13:14}.get(d,0)
            else:
                d,f=(0 if row<6 else 8),(row%2)*5+col
                origin=(957,1153,1347,1541)[row-4]
                if col==3: origin-=(0,15,44,22)[row-4]
                if d==0 and col==4: origin-=14
                shift=5 if d==0 else -4
            for k,p in enumerate((None,new)):
                tile=sprite(p,d,f,sand,32,solid=True)
                y,x=np.where((tile!=sand).any(2))
                u=x-136+shift+(2*col+k)*800//count+400//count
                v=y-186+origin
                ok=(u>=0)&(u<1600)&(v>=0)&(v<1600)
                board[v[ok],u[ok]]=tile[y[ok],x[ok]]
    jpeg('check',board)
    # Compare the two check sheets without changing the saved earlier sheet.
    pair=np.hstack([bitmap(OUT/'queue/mech-v2.jpg'),board])
    K.png(OUT/'mech_pair.png',pair.shape[1],len(pair),pair.tobytes())
    jpeg('walk',grid([sprite(p,d,f,sand,32) for d in (4,8) for p in (None,new) for f in range(10)],10))
    jpeg('step',grid([sprite(new,d,2,sand,32) for d in range(16)],4).repeat(2,0).repeat(2,1))
    for d in range(16):
        path=OUT/('mech_motion%02d.png'%d)
        a=grid([sprite(new,d,f,sand,32) for f in range(10)],5)
        K.png(path,a.shape[1],a.shape[0],a.tobytes())
    jpeg('versions',grid([sprite(p,d,None,sand,32) for group in (0,8) for p in (old,new) for d in range(group,group+8)],8))
    board=compare(new,4)
    grounds=[]
    for level,x,y in [('mute_12',700,1560),('surv_25',1800,1100),('mute_17',2900,3000),('surv_20',1900,1500)]:
        patch=bitmap(DESIGN.parent/'maps'/level/'map.jpg','-c','120','120','--cropOffset',str(y),str(x)).repeat(2,0).repeat(2,1)
        grounds.append(grid([sprite(p,d,None,patch,16) for p in (None,old,new) for d in range(0,16,2)],8))
    jpeg('grounds',grid(grounds,1))
    games=np.vstack(grounds[:2])
    margin=(board.shape[1]-games.shape[1])//2
    bottom=np.full((len(games),board.shape[1],3),(202,170,120),np.uint8)
    bottom[:,margin:-margin]=games
    jpeg('wasteland',np.vstack((board,bottom)))

if STEP=='check':
    setup()
    assert not missing(NAME,MOBD,(IDLE,WALK,UPPER))
    proof()
    verify()
