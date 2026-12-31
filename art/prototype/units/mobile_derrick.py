"""Survivors mobile derrick. Blender steps: block, preview, render (both poses and
pack), pack (reuse renders). Numpy steps: reference, check, compare.

For the stationary rig, pass a vehicles.Mesh to folded() or to any of
cylinder(), collar(), cap(), plate(mesh, dx, dy) and shield(). Coordinates
are in original pixels. The platform is at z=26 and the shield faces -Y.
"""
from math import sin, cos, pi
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import kknd_assets as K

NAME = 'mobile_derrick'
DESIGN = Path(K.R)/'art/design'/NAME
MOBD, IDLE, MOVE = 0x41, 732, 860
STEP = sys.argv[-1] if __name__ == '__main__' else None


def original(level, table, d, f):
    seq = level.u(level.tab('MOBD')[MOBD] + table + 4*d)
    frame = level.u(seq + 4 + 4*f)
    return struct.unpack_from('<ii4xI', level.d, frame)


def reference():
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
    canvas = np.full((6*72, 4*64, 3), 176, np.uint8)
    for i,d in enumerate(list(range(16))+list(range(0,16,2))):
        x,y,o = original(level, MOVE, d, int(i>=16))
        w,h,p,*_ = level.sprite(o)
        a = np.frombuffer(p,np.uint8).reshape(h,w)
        u,v = i%4*64+32-x,i//4*72+38-y
        canvas[v:v+h,u:u+w][a!=0] = pal[a[a!=0]]
    K.png(str(DESIGN/'original.png'),1024,1728,canvas.repeat(4,0).repeat(4,1).tobytes())


if STEP == 'reference':
    reference()

CELL, ANCHOR = (108, 88), (40, 45)
DIRS = range(16)
if 'bpy' in sys.modules or STEP in ('block','preview','render','pack'):
    from common import PX, SE, ground, camera, mesh_object, reset, render, Matrix
    import vehicles as M
    from hdpack import Pack, load


# Coordinates are original pixels, front -Y, deck datum Z=26.
BLUE = (.01,.04,.154)
LIGHT = (.021,.071,.242)
IRON = (.239,.226,.209)
PALE = (.285,.27,.25)
DARK = (.105,.088,.074)
RUST = (.245,.098,.038)


def slab(m, pts, delta, c):
    n = len(pts)
    f = [tuple(reversed(range(n))),tuple(range(n,2*n))]
    f += [(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
    if np.dot(np.cross(np.subtract(pts[1],pts[0]),np.subtract(pts[2],pts[1])),delta)<0:
        f = [q[::-1] for q in f]
    m.add(np.vstack([pts,np.array(pts)+delta]),f,c)


def drum(m,z,r,h,c,n=32,x=0,y=0):
    slab(m,[(x+r*cos((i+.5)*2*pi/n),y+r*sin((i+.5)*2*pi/n),z)
            for i in range(n)],(0,0,h),c)


def bolt(m,at,axis,r=.62,c=IRON):
    a=np.array(at)
    v=np.array(axis)
    m.tube([a+v*t for t in (-.18,.12,.36,.38)],[r*1.2,r,r*.8,0],c,8)


def scar(m,p,x,y,w,h,c,seed):
    rng=np.random.default_rng(seed)
    points=[]
    for i in range(12):
        a=i*pi/6
        k=rng.uniform(.46,1.13)
        points.append(p(x+k*w*cos(a),y+k*h*sin(a)))
    m.add(points,[tuple(range(12))],c)


def cylinder(m):
    m.tube([(0,0,z) for z in (25,28,52,54)],[10,10,8.9,8.9],(.211,.214,.213),32)
    m.c[-1]=m.c[-1]*np.repeat([[.29,.25,.22],[.67,.62,.58],[1,1,1],[.67,.64,.63]],32,axis=0)
    if STEP=='block': return
    for z,r,c in [(26,10.7,DARK),(27,10.5,RUST),(51.8,9.3,IRON)]:
        drum(m,z,r,1.2,c)
    # Rolled steel shell with circumferential reinforcement and oil under the flange.
    for z,r,h,col in [(34,9.94,.85,IRON),(48.6,9.29,.53,IRON),(51,9.18,.85,DARK)]:
        drum(m,z,r,h,col)
    for a,length in [(.46,6),(2.5,9),(4,4),(5.7,8)]:
        m.tube([((9.05+.046*k)*cos(a),(9.05+.046*k)*sin(a),51.5-k)
                for k in (0,1,length)], [.57,.38,.046],DARK,7)


def collar(m):
    drum(m,53,10.7,3.4,(.087,.038,.022),8)
    if STEP=='block': return
    drum(m,52.7,10.55,.64,DARK,8)
    drum(m,55.9,10.75,.52,(.119,.057,.031),8)
    for i in range(8):
        a=(i+.5)*pi/4
        x,y=8.8*cos(a),8.8*sin(a)
        drum(m,56.42,1.34,.23,DARK,12,x,y)
        drum(m,56.6,1.06,1.2,(.19,.175,.148),10,x,y)


def cap(m):
    m.tube([(0,0,z) for z in (56.4,58,59.9)],[7.82,7.75,6.93],LIGHT,24)
    drum(m,59.7,6.92,.19,LIGHT)
    drum(m,59.9,3,1.6,IRON)
    if STEP=='block': return
    for i in range(8):
        a=i*pi/4
        m.tube([(r*cos(a),r*sin(a),z) for r,z in ((7.8,58),(6.93,59.96),(6.1,59.96))],
               .15,(.36,.28,.17),6)
    drum(m,59.92,3.61,.32,DARK,16)
    drum(m,61.45,2.6,.2,(.274,.268,.25),16)
    drum(m,61.65,1.55,.08,DARK,8)
    drum(m,61.73,1.14,.12,IRON,6)
    # Bare shoulders on the two sides used as handholds.
    for start,end in [(.47,1.37),(2.92,3.61),(4.11,4.57),(5.32,5.88)]:
        arc=np.linspace(start,end,9)
        for r,z,c in [(7.65,58.37,DARK),(7.08,59.72,IRON)]:
            m.tube([(r*cos(t),r*sin(t),z) for t in arc],
                   [.16,.36,.28,.63,.48,.29,.44,.24,.09],c,6)
    drum(m,61.84,.79,.14,(.083,.054,.037),6)
    for a,b in [(.15,.58),(1.45,2.23),(3.7,4.04),(5.27,5.44)]:
        for j,t in enumerate(np.linspace(a,b,5)):
            scar(m,lambda x,y:(x,y,60.01+j*.034),6.18*cos(t),6.18*sin(t),
                 .72+j%2*.44,.85,IRON if j%2 else (.225,.159,.097),int(t*79))


def plate(m,dx,dy):
    """One folding leaf. The lower edge is parameter t=1."""
    width=1
    def p(x,t,h=0):
        x*=width
        r=9.4+16.3*t
        return (dy*x+dx*r,dy*r-dx*x,44-14*t+h+1.25*sin(pi*t))
    if STEP=='block':
        slab(m,[p(-6,0),p(6,0),p(7,1),p(-7,1)],(0,0,-2.4),BLUE)
        return
    # Rolled sides and a doubled lower edge are proud of the folding leaf.
    width=1.135
    m.tube([p(-6,.06,-1),p(6,.06,-1)],1.48,IRON)
    # Broken strips of exposed primer with a polished steel core.
    def rub(u,v,du,dv,h,seed):
        for k,col in ((1,(.154,.084,.047)),(.72,(.145,.128,.112))):
            scar(m,lambda a,b:p(a,b,h+.24-.12*k),u,v,du*k,dv*k,col,seed)
    # Continuous flaked paint along the fold, with a thin dark oxide border.
    def flake(path, depths, lift=0):
        for f,z,c in [(1,.09,(.095,.056,.034)),(.78,.14,(.13,.096,.069)),
                      (.28,.18,(.165,.15,.127))]:
            strip=[]
            for (x,t),(a,b) in zip(path,depths):
                strip.extend((p(x,t,lift+z),p(x+a*f,t+b*f,lift+z)))
            m.add(strip,[(i,i+1,i+3,i+2) for i in range(0,len(strip)-2,2)],c)
    if dx!=1:
        flake([(x,.997) for x in (-7,-6.6,-6,-5.4,-5,-4,-3.6,-3,-2.3,-1,2,3,4,5,6,7)],
              [(0,-k*.01) for k in (4,8,13,9,10,5,7,2,3,1,1,2,6,3,4,2)])
    # Boxed edges tie the skin to the lower hinge and keep the folds closed.
    for side in (-1,1):
        u=side*5.6
        slab(m,[p(u,.08,-1.9),p(u,.91,-1.8),p(u,.81,-4.8),p(u,.19,-8)],
             (side*.95*dy,-side*.95*dx,0),BLUE)
        m.tube([p(side*(6.34+v),v,.04) for v in np.linspace(.02,.87,12)],
               .22,DARK,6)
    for x in (-5,5):
        m.tube([p(x,.13,-3),p(x,.72,-7)],.94,DARK)
        m.tube([p(x,.62,-6),p(x,.82,-3)],.82,IRON)
    # Cross sections following the gentle bend, with a split lower lip on one side.
    xs=np.linspace(-1,1,21)
    tears=[0,.07,.03,.15,.02,.05,.01,.19,.04,.07,.01]+[0]*10
    verts=[]
    for t in np.linspace(0,1,13):
        for j,x in enumerate(xs):
            v=t-(tears[j]*t**14 if dx==1 else 0)
            verts.append(p(x*(6.4+t),v))
    faces=[(i,i+1,i+22,i+21) for i in range(252) if i%21<20]
    # A single sun-faded area on each leaf, dark where it folds under the hinge.
    shade=np.array([.39,.52,.69,.81,.95,1.07,1.24,1.39,1.47,1.51,1.28,.91,.53])
    skin=np.array(LIGHT if dx==1 else BLUE)*shade.repeat(21)[:,None]
    # Dust collects in the recesses at the foot of each folding plate.
    u,v=np.meshgrid(xs,np.linspace(0,1,13))
    dust=(np.clip((v-.66)*3,0,1)*abs(u)**3).reshape(-1,1)
    skin=skin*(1-.74*dust)+dust*[.135,.092,.061]
    m.add(verts,faces,skin)
    m.add(np.array(verts)-[0,0,2],faces,DARK)
    for row in (list(range(21)),list(range(252,273)),list(range(0,273,21)),list(range(20,273,21))):
        for i,j in zip(row,row[1:]):
            slab(m,[verts[i],verts[j],np.subtract(verts[j],(0,0,2)),np.subtract(verts[i],(0,0,2))],(.09*dy+.05*dx,.09*dx+.05*dy,0),BLUE)
    if dx==-1:
        for x in np.linspace(-4.95,4.95,7):
            m.tube([p(x,t,.06) for t in np.linspace(.24,.93,9)],.57,(.021,.064,.192),8)
            if x<0 or x>3:
                m.tube([p(x,t,.59) for t in (.66+.03*x,.84,.91)], [.09,.21,.12],IRON,6)
    edge=[(-6,.02),(5.9,.02),(6.4,.22),(-6.3,.52)]
    if dx==1: edge=[(-6,.04),(5.8,.04),(6.3,.55),(3,.51),(2,.44),(-6.1,.33)]
    patches=[(edge,(.034,.093,.264) if dx!=1 else (.006,.026,.107),1.1)]
    if dy:
        patches+=[([(-1.4,.47),(6.1,.3),(6.6,.91),(-1.7,.78)],(.008,.031,.12),.68),
                  ([(2.1,.92),(6.6,.59),(6.6,.94)],IRON,1.03)]
    axis=(dx*.62,dy*.62,.76)
    for edge,col,h in patches:
        slab(m,[p(x,t,h-.68) for x,t in edge],(0,0,.74),col)
        for a,b in zip(edge,edge[1:]+edge[:1]):
            v=np.array(p(*a,h+.04))
            w=np.array(p(*b,h+.04))
            m.tube([v,w],.20,(.034,.032,.03),6)
            m.tube([v*.71+w*.29,v*.45+w*.55],.21,(.105,.088,.074),6)
        for x,t in (edge[0],edge[1],edge[2],edge[-1]):
            at=p(x*.84,t*.89+.036,h+.09)
            bolt(m,at,axis,.8,DARK)
            bolt(m,np.array(at)+np.array(axis)*.28,axis,.52,(.32,.269,.2))
    for side in (-1,1):
        start=.56 if side<0 else .35
        ts=np.linspace(start,.86,13)
        flake([(side*(6.34+t),t) for t in ts],
              [(-side*k,0) for k in (.24,.34,.72,.44,1.9,1.1,1.32,.55,.81,.44,.31,.6,.1)])
        at=p(side*6,.77,.16)
        bolt(m,at,axis,.81,DARK)
        bolt(m,np.add(at,np.multiply(axis,.29)),axis,.54,PALE)
    # A chipped lip and rust trailing from the upper fasteners.
    for x,t in [(-5,.07),(5,.07)]:
        rub(x,t,.97,.054,1.1,43+dx)
        m.tube([p(x,t,1.36),p(x-.11,.14,1.34),p(x+.13,.21,1.26)],
               [.39,.27,.03],(.158,.062,.028),6)
    if dx==1:
        rub(-4.7,.34,1.64,.069,1.1,93)
        rub(3.5,.516,1.32,.052,1.1,27)
        flake([((j-10)*.74,1-tears[j]) for j in range(11)],
              [(0,-k*.01) for k in (8,5,9,3,13,11,7,4,6,3,1)])
    else:
        rub(-4.86,.458,1.53,.074,1.1,23)
        rub(3.5,.28,1.31,.053,1.1,34)
        if dy:
            rub(-1.25,.69,1.25,.112,.68,46)
    if dx==1:
        # Gouge spreading from the torn corner to the last sound rivet.
        rub(-5.24,.736,1.76,.105,0,38)
        rub(-4.63,.801,1.22,.098,0,29)
        m.tube([p(-5,.8,.27),p(-3.3,.74,.25),p(-2.1,.628,.24)],
               [.36,.21,.025],IRON,6)
    elif dx==-1:
        for x,t in [(-4.95,.73),(-3.3,.77),(-1.65,.89),(4.95,.59)]:
            m.tube([p(x,v,.57) for v in (t-.08,t,t+.04,t+.075)],
                   [.08,.41,.34,.13],(.242,.194,.156),7)
    else:
        rub(5.07,.843,1.29,.056,1.03,82)
        rub(-4.83,.84,1.87,.094,0,62)
    if dx==1:
        for j in range(10):
            x=(j-10)*.74
            m.tube([p(x,1-tears[j],0),p(x+.74,1-tears[j+1],0)],.31,IRON,6)


def shield(m):
    def p(x,h,d=0):
        return x,-25.5+.49*h-d,27+h
    edge=[(-6.5,0),(6.5,0),(6.5,6),(12,11),(12,28),(6,33),(-6,33),(-12,28),(-12,11),(-6.5,6)]
    slab(m,[p(*q) for q in edge],(0,1.3,-.5),IRON)
    if STEP=='block': return
    for side in (-1,1):
        slab(m,[p(side*x,h,-1.3) for x,h in [(1,8),(10,13),(10,27),(5,31),(1,31)]],
             (0,.61,0),BLUE)
        # Backs of the shield braces are visible between the leaves from behind.
        m.tube([(side*5.6,-7.7,46),(side*5.6,-14.9,46),(side*5.6,-20.8,34)],
               1.34,IRON)
        m.tube([(side*5,-9,48),(side*5,-11.9,54)],1.1,PALE)
        m.tube([(side*4,-17,26),(side*4,-23.9,27)],1.75,DARK)
        m.tube([p(side*8,12,-1.4),p(side*8,29,-1.4)],.71,PALE)
    # Butt weld between two salvaged sheets, uneven bead over a heat-darkened groove.
    for outline,col in [(edge[:4]+[(12,18.5),(-12,18.5)]+edge[-2:],(.269,.263,.251)),
                        ([(-12,18.5),(12,18.5)]+edge[4:8],(.277,.272,.263))]:
        slab(m,[p(*q,.16) for q in outline],(0,.25,0),col)
    m.tube([p(x,h,.2) for x,h in edge+[edge[0]]],.32,IRON,8)
    # Scored steel above the weld and a dark stain below the shoulder.
    for x,h,dx,dh in [(-4,22,9,7),(-1,22,8,6),(-3,21,4,3),(7,29,3,-2)]:
        m.tube([p(x+dx*t,h+dh*t,.23) for t in (0,.23,.81,1)],
               [.02,.095,.071,.01],(.103,.085,.069),5)
    for i,(x,h,w,l) in enumerate([(-5,2,1.45,2),(2,1,2,1.3),(5.7,5,.9,2.6),
            (10.9,12,1.4,2),(-11.4,16,.9,2.7),(-9,30,1.4,1),(5,32.3,2.3,.84),
            (11.1,26,1.15,2.35),(-6,7,1.47,2)]):
        scar(m,lambda u,v:p(u,v,.21),x,h,w,l,(.203,.116,.063),i)
        scar(m,lambda u,v:p(u,v,.24),x,h,.7*w,.7*l,IRON,i)
    for x,h,length in [(-9,18.5,7),(-2,18.5,11),(5,18.5,8),(4,32.8,5),(-8,30.9,3)]:
        ts=np.linspace(0,1,12)
        m.tube([p(x+.11*sin(13*t+x)+.17*t,h-length*t,.25) for t in ts],
               [(.18+.075*cos(t*27+x))*(1-.72*t) for t in ts],(.155,.051,.016),7)
    # Local pitting, ragged steel at the neck and a shallow impact near the top.
    for i,(x,h,w,l) in enumerate([(-3.7,1.35,1.7,1.4),(4.9,3,1.18,2.3),
            (-10,13,1.54,1.74),(9.1,29,1.6,1.21),(-7.6,29,1.46,.92),
            (4.7,18,2.61,.91),(-8.7,18.4,2.2,1.13),(-1,18.7,1.71,.94)]):
        scar(m,lambda u,v:p(u,v,.29),x,h,w,l,(.15,.114,.089),61+i)
    for r,d,c in [(2.15,.21,(.197,.179,.157)),(1.49,.25,IRON),(.87,.29,DARK)]:
        scar(m,lambda u,v:p(u,v,d),-6.6,26,r,r,c,73)
    m.tube([p(-8,25,.32),p(-7,24.5,.32),p(-5,25,.32)],[.05,.32,.06],PALE,6)
    seam=[p(x,18.5+.19*sin(2*x)+.15*cos(.7*x),.36) for x in np.linspace(-12,12,43)]
    m.tube(seam,.62,DARK,8)
    m.tube([np.add(v,(0,-.45,.15)) for v in seam],[.39+.11*sin(i*4) for i in range(len(seam))],(.263,.206,.153),8)


def wheel(m,s,y,phase):
    x=s*8.25
    start=len(m.v)
    m.tube([(x+s*k,y,7.35) for k in (-7.3,-7.1,-6.4,6.4,7.1,7.3)],
           [4.9,6.1,6.85,6.85,6.1,4.9],(.012,.009,.007),32)
    for i in range(14):
        a=i*pi/7
        def point(u,t,r):
            return (x+u,y+r*sin(a+t),7.35+r*cos(a+t))
        slab(m,[point(-6.35,t,r) for t,r in [(-.19,6.55),(-.18,7.35),(.18,7.35),(.19,6.55)]],
             (12.7,0,0),(.043,.032,.024))
        for j in range(3):
            scar(m,lambda u,t:point(u,t,7.42-.5*t),-4+j*4,.12,2.52,.084,(.107,.078,.051),i*3+j)
    m.tube([(x+s*k,y,7.35) for k in (7,7.55,7.75,7.8)],[5.2,4.9,4.5,0],(.097,.083,.072),20)
    # The lip encloses the hub. Both rusty rings and the lug nuts turn with it.
    for radius,offset,thickness,color in [(5,7.56,.46,DARK),(4.62,7.8,.24,(.159,.106,.074))]:
        m.tube([(x+s*offset,y+radius*cos(a),7.35+radius*sin(a))
                for a in np.linspace(0,2*pi,25)],thickness,color,6)
    for i in range(6):
        a=i*pi/3
        scar(m,lambda u,v:(x+s*7.81,y+u,7.35+v),3.65*sin(a),3.65*cos(a),.88,.95,
             (.185,.092,.035),i+67)
        bolt(m,(x+s*7.74,y+3.8*sin(a),7.35+3.8*cos(a)),(s,0,0),.53,DARK)
    m.tube([(x+s*k,y,7.35) for k in (7.74,7.96,8.14,8.18)],
           [2.55,2.42,2.12,0],(.063,.055,.049),12)
    a=phase*pi/14
    for v in m.v[start:]:
        v[:,1:]=(v[:,1:]-[y,7.35])@[[cos(a),-sin(a)],[sin(a),cos(a)]]+[y,7.35]


def guard(m,s,y):
    x=8.3*s
    bare=s==-1 and y==-15
    top=19.6 if not bare else 19
    profile=[(-7.2,14),(-7.2,16),(-5.7,top),(4.9,top+.22),(7.2,16.7),(7.2,14),
             (5.9,14),(4.7,16.5),(-5,16.5),(-6.2,14)]
    slab(m,[(x-7.35,y+u,z) for u,z in profile],(14.7,0,0),IRON if bare else LIGHT)
    if not bare:
        m.box((x-7.45,y-6.5,15.4),(x+7.45,y+6.5,18.5),BLUE)
    for i in range(4):
        u=(-5.8,-4.5,2.6,5.9)[i]
        scar(m,lambda a,b:(x+a,y+b,top+.22*(b+5.7)/10.6+.05),u,(-1)**i*4.3,
             1.19,.89,IRON if i%3 else RUST,53+i)
    for u,z,w in [(-5.1,16.4,1.57),(-3.4,17,1.69),(3,15.98,2.8),(5.1,16.6,1.3)]:
        scar(m,lambda a,b:(x+s*7.49,y+a,b),u,z,w,1.4,(.208,.146,.093),int(31+u))
    for t in (-1,1):
        for u,z,w in [(-5.7,15.6,1.6),(-3.4,15.13,1.3),(2,15.7,2.4)]:
            scar(m,lambda a,b:(x+a,y+t*7.23,b),u,z,w,.91,IRON,int(83+u+t))
    # Rolled, nicked outer edge and a dusty strip just above the tyre.
    m.tube([(x+s*7.29,y+u,z) for u,z in profile[:6]],.32,IRON if bare else BLUE,8)
    for t in (-1,1):
        m.tube([(x+u,y+t*7.14,15.1) for u in (-7,7)],.35,(.22,.148,.087),8)
    for i in (-6,-3,1,5):
        for t in (-1,1):
            m.tube([(x+i,y+5.6*t,19.5),(x+i+.61,y+6.42*t,18.04)],.26,
                   (.31,.218,.146) if i%2 else IRON,6)
    # A bent front return with a broken band of primer above the tread.
    if y:
        t=y/15
        strip=[(x+u,y+7.25*t,z) for u,z in
               [(-7,16.3),(-5,16),(-3.3,16.45),(1,16.4),(5.7,16.52),(7.2,16.2)]]
        m.tube(strip,.37,DARK,6)
        for u,z,w in [(-5.4,16.73,1.56),(-3.9,16.61,1.61),(3.3,16.37,2.36)]:
            scar(m,lambda a,b:(x+a,y+t*(7.27-.46*(b-16.5)),b),u,z,w,.94,
                 (.272,.205,.142),int(u+36+s))
    m.tube([(x+s*7.52,y+u,z) for u,z in [(-6,15),(-3,15.3),(3,14.9),(6,15.4)]],
           [.19,.48,.31,.12],(.235,.169,.119),6)
    if bare:
        m.tube([(x+t,y-6.5,17.5+.78*sin(t)) for t in range(-7,8)],.58,IRON)


def cargo(m):
    # A cantilevered shelf clears the guard and supports the strapped box.
    first=len(m.v)
    m.box((-17.45,-23.8,21),(-9.9,-16.4,23.8),BLUE)
    m.box((-17.2,-23,23.8),(-11,-18.8,31.8),(.109,.061,.031))
    m.box((-17.5,-23.4,28.8),(-10.8,-18.9,32.2),(.17,.103,.059))
    m.box((-14.9,-23.6,23.8),(-13.4,-18.9,32.65),(.117,.058,.026))
    m.box((-15.2,-23.85,27.6),(-13.1,-23.6,29.4),(.37,.259,.127))
    for x in (-16.4,-11.95):
        m.tube([(x,-23.26,24.8),(x,-23.52,32.4),(x,-19.1,32.5)],.36,DARK,6)
    m.tube([(-17.3,-23.43,28.9),(-14.5,-23.43,28.4),(-11,-23.43,29.1)],.31,DARK,6)
    # Fit the load between the fork and the original diagonal silhouette.
    for part in m.v[first:]:
        part[:,1]=-18.8+(part[:,1]+18.8)*.59
    # The reel sits between the box and shield neck, hung from the fork.
    for k in range(4):
        m.tube([(-8.89+1.49*cos(a),-24+.71*k+.31*sin(a),28.2+3.15*sin(a))
                for a in np.linspace(0,2*pi,25)],.33,(.135,.111,.087) if k%2 else IRON,8)
    m.box((-9.6,-24.38,30.5),(-8.2,-17.4,31.9),(.21,.09,.043))
    m.box((-9.6,-18.7,27.3),(-8.2,-16.4,31.9),DARK)


def folded(m):
    cylinder(m)
    collar(m)
    cap(m)
    for a,b in [(0,1),(-1,0),(1,0)]:
        plate(m,a,b)
    shield(m)


def hinge(m,x,y,s,t):
    # Cast fork with twin cheeks and a transverse pin.
    m.box((x-4.8,y-4.7,21),(x+4.8,y+4.7,24),IRON)
    profile=[(-5,22),(-5,26),(-3,28.3),(2,28.3),(4.9,26),(4.9,22)]
    for u,w,col in [(-5,3.15,PALE),(-1.45,2.9,DARK),(1.85,3.15,PALE)]:
        slab(m,[(x+u,y+t*v,z) for v,z in profile],(w,0,0),col)
        if col==PALE:
            m.c[-1]=np.tile([[.103,.088,.073],[.192,.184,.17],[.236,.24,.234],
                             [.231,.234,.227],[.192,.177,.16],[.091,.073,.061]],(2,1))
        if col==DARK:
            m.v[-1][:,2]-=1.3
    m.tube([(x+s*k,y,24.7) for k in (-5,5.2,5.6,5.65)],[3.4,3.4,3.1,0],DARK)
    for u in (-3.55,3.45):
        for k in (-1,1):
            scar(m,lambda a,b:(x+a,y+t*(2+b),28.36-b*.79),u+.28*k,1.22,1.02,1.28,
                 (.189,.155,.134),int(17+u+s+k))
        scar(m,lambda a,b:(x+a,y+t*5.03,b),u,23.65,1.43,1.48,RUST,int(22+u+t))
    # Grease around the pin, with oil trapped in the shoulder of the fork.
    m.tube([(x+s*k,y,24.7) for k in (5.01,5.3,5.45)],[3.76,3.61,3.24],IRON,12)
    for u in (-3.42,3.42):
        drum(m,28.32,1.46,.24,DARK,8,x+u,y)
        m.tube([(x+u,y+t*k,z) for k,z in [(1.8,28.41),(3.5,27.28),(4.94,26.05)]],
               [.64,.48,.15],(.103,.068,.043),6)
    bolt(m,(x+s*5.65,y,24.7),(s,0,0),2.42,PALE)
    bolt(m,(x+s*6.02,y,24.7),(s,0,0),1.31,IRON)
    bolt(m,(x+s*6.34,y,24.7),(s,0,0),.88,DARK)
    for u in [-3.4,3.4]:
        scar(m,lambda a,b:(x+a,y+t*b,28.35),u,.23,1.43,1.88,(.145,.078,.04),int(23+u+t))
        bolt(m,(x+u,y,28.61),(0,0,1),1.09,PALE)
        bolt(m,(x+u,y+t*5,24),(0,t,0),1.21,DARK)
        bolt(m,(x+u,y+t*5.35,24),(0,t,0),.76,IRON)
        scar(m,lambda a,b:(x+a,y+t*b,28.41),u+.37,1.3,1.12,.84,RUST,int(64+u))
        m.tube([(x+u,y+t*v,z) for v,z in [(-2.9,28.32),(-2.32,28.43),(-1.1,28.45)]],
               [.11,.53,.72],IRON,6)
    scar(m,lambda u,v:(u,v,25.54),s*7.8,t*17,1.85,2.5,DARK,16+s+t)


def model(phase):
    m=M.Mesh()
    folded(m)
    wheel_ranges=[]
    m.box((-15,-20,18.6),(15,20,21),BLUE)
    drum(m,19,22.5,6.5,LIGHT,8)
    if STEP!='block':
        for s in (-1,1):
            for x,y,w,h in [(5,19.5,3.3,1.24),(-7,19,1.88,1.8),(-4,18.5,1.8,1.16),
                            (17,7,2.8,1.42),(18,-6,1.92,2.3)]:
                scar(m,lambda a,b:(a*s,b*s,25.58),x,y,w,h,IRON,int(61+x+y+s))
            for t in (-1,1):
                scar(m,lambda a,b:(s*a,t*b,25.56),11,9,3.4,3.72,(.054,.042,.032),19+s+t)
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            def deck(u,z,d=20.83):
                return (dx*d+dy*u,dy*d-dx*u,z)
            m.tube([deck(u,20.3) for u in (-8,8)],.36,DARK,6)
            for u,z,w,h in [(-7,24,1.3,1.5),(-5.9,24.9,1.8,.53),(4.3,20.92,2.31,.94),(6.6,21.24,1.67,1.05)]:
                scar(m,deck,u,z,w,h,(.209,.146,.1),int(72+u+dx))
            for u in (-6.9,6.9):
                bolt(m,deck(u,23),(dx,dy,0),.71,DARK)
    if STEP!='block':
        drum(m,25.5,12.25,1.7,BLUE,16)
        for s in (-1,1):
            for t in (-1,1):
                m.box((s*12-5.3,t*12-5.3,19),(s*12+5.3,t*12+5.3,23),LIGHT)
    if STEP!='block':
        cargo(m)
    for s in (-1,1):
        for t in (-1,1):
            x,y=12.9*s,12.9*t
            if STEP=='block':
                m.box((x-5,y-5,21),(x+5,y+5,28),PALE)
            else:
                hinge(m,x,y,s,t)
        for y in (-15,0,15):
            if STEP!='block':
                start=m.n
                wheel(m,s,y,phase)
                wheel_ranges.append((start,m.n,y))
                guard(m,s,y)
                continue
            x=8.3*s
            m.tube([(x+k,y,7.35) for k in (-7.4,-7.3,-6.1,6.1,7.3,7.4)],[0,5.3,7.35,7.35,5.3,0],DARK,32)
            m.box((x-7.4,y-6.9,16),(x+7.4,y+6.9,19),BLUE)
    if STEP=='block':
        m.c=[np.full_like(v,.32) for v in m.v]
        m.out('block',Matrix.Scale(PX,4),.77,.095,False,.21)
    else:
        finish(m,wheel_ranges,phase)


def finish(m, wheel_ranges, phase):
    """Tanker lighting and AO. Coordinates are bound before spinning the tyres."""
    from common import bpy, material
    from rifleman import coloured_mesh
    v=np.concatenate(m.v)
    c=np.concatenate(m.c).copy()
    x,y,z=v.T
    bind=v.copy()
    wheels=np.zeros(len(v),bool)
    for start,end,cy in wheel_ranges:
        wheels[start:end]=True
        a=-phase*pi/14
        bind[start:end,1:]=(v[start:end,1:]-[cy,7.35])@[[cos(a),-sin(a)],[sin(a),cos(a)]]+[cy,7.35]
    blue=c[:,2]>c[:,0]*1.5
    c[blue]*=[1.13,1.18,1.14]
    c[~blue & ~wheels]*=1.48
    c[~blue & (z>34)]*=1.06
    c[~blue & (z>55)]*=.63
    c[~blue & (z<34) & ~wheels]*=.87
    c[wheels]*=1.23
    c[wheels & (c[:,0]>.076)]*=1.17
    # Lift dull iron in shade, keeping the sunlit shield below chalk white.
    steel=(~blue)&(~wheels)
    c[steel]*=np.interp(c[steel,0],[.04,.14,.29,.405],[1.18,1.43,1.04,.90])[:,None]
    # Project the front shield and the repaired rear panel of the sheet.
    # Use luminance only, preserving team paint and the metal underneath it.
    uv=np.zeros_like(v)
    shield_face=(y< -25.5+.49*(z-27)+.1)&(z>=27)&(abs(x)<=12.4)
    c[shield_face]*=.70
    uv[shield_face]=np.stack([243+4.83*x,508-4.36*(z-27),np.full_like(z,1.31)],1)[shield_face]
    for dx,dy in ((0,1),(-1,0),(1,0)):
        u=dy*x-dx*y
        r=dx*x+dy*y
        surface=blue&(r>9)&(z>27)&(z<46)&(abs(u)<8.6)
        uv[surface]=np.stack([718+5.85*u,384+7*(r-9),np.full_like(z,6.5)],1)[surface]
    uv[:,:2]/=[960,-640]
    uv[:,1]+=1
    # Common.material supplies the same crevice darkening and relief as the tanker.
    mat=material('salvage',(.6,.6,.6),.77,.24,.38)
    ob=coloured_mesh('derrick',v,m.f,c,mat,Matrix.Scale(PX,4),False)
    for name,data in [('Bind',bind),('Projection',uv)]:
        ob.data.attributes.new(name,'FLOAT_VECTOR','POINT').data.foreach_set('vector',data.astype('f').ravel())
    nt=mat.node_tree
    new=nt.nodes.new
    link=nt.links.new
    def attr(name):
        node=new('ShaderNodeAttribute')
        node.attribute_name=name
        return node
    def multiply(a,b):
        node=new('ShaderNodeVectorMath')
        node.operation='MULTIPLY'
        link(a,node.inputs[0])
        link(b,node.inputs[1])
        return node.outputs[0]
    coords=attr('Projection').outputs['Vector']
    tex=new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(DESIGN/'sheet.png'))
    link(coords,tex.inputs[0])
    channel=new('ShaderNodeSeparateXYZ')
    link(coords,channel.inputs[0])
    gain=channel.outputs[2]
    gray=new('ShaderNodeRGBToBW')
    link(tex.outputs[0],gray.inputs[0])
    amount=new('ShaderNodeMath')
    amount.operation='MULTIPLY'
    link(gray.outputs[0],amount.inputs[0])
    link(gain,amount.inputs[1])
    mix=new('ShaderNodeMixRGB')
    mix.inputs[1].default_value=(1,1,1,1)
    enabled=new('ShaderNodeMath')
    enabled.operation='MINIMUM'
    enabled.inputs[1].default_value=.29
    link(gain,enabled.inputs[0])
    link(enabled.outputs[0],mix.inputs[0])
    link(amount.outputs[0],mix.inputs[2])
    noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
    link(attr('Bind').outputs['Vector'],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=.69
    noise.inputs['Detail'].default_value=3
    ramp=next(n for n in nt.nodes if n.type=='VALTORGB').color_ramp
    for e,pos,k in zip(ramp.elements,(.32,.68),(.8,1.2)):
        e.position,e.color=pos,(k,k,k,1)
    bump=next(n for n in nt.nodes if n.type=='BUMP')
    bump.inputs['Distance'].default_value=.014
    ao_mix=next(n for n in nt.nodes if n.type=='VECT_MATH')
    paint=multiply(attr('Col').outputs['Color'],mix.outputs[0])
    link(multiply(paint,next(n for n in nt.nodes if n.type=='VALTORGB').outputs[0]),ao_mix.inputs[0])
    # Diffuse bounce from the ground in the recesses of the tall folded rig.
    bsdf=nt.nodes['Principled BSDF']
    # Bounce reaches vertical plates more strongly than sky-facing surfaces.
    normal=new('ShaderNodeSeparateXYZ')
    link(new('ShaderNodeNewGeometry').outputs['Normal'],normal.inputs[0])
    bounce=new('ShaderNodeMapRange')
    bounce.inputs['From Min'].default_value=.16
    bounce.inputs['From Max'].default_value=.98
    bounce.inputs['To Min'].default_value=.63
    bounce.inputs['To Max'].default_value=.10
    link(normal.outputs[2],bounce.inputs[0])
    # Matte steel. Diffuse skylight fills the side opposite the key light.
    incidence=new('ShaderNodeVectorMath')
    incidence.operation='DOT_PRODUCT'
    incidence.inputs[1].default_value=(-.5,.16,.85)
    link(normal.inputs[0].links[0].from_socket,incidence.inputs[0])
    fill=new('ShaderNodeMapRange')
    fill.inputs['From Min'].default_value=.25
    fill.inputs['From Max'].default_value=.92
    fill.inputs['To Min'].default_value=1.25
    fill.inputs['To Max'].default_value=.57
    link(incidence.outputs['Value'],fill.inputs[0])
    energy=new('ShaderNodeMath')
    energy.operation='MULTIPLY'
    link(bounce.outputs[0],energy.inputs[0])
    link(fill.outputs[0],energy.inputs[1])
    link(ao_mix.outputs[0],bsdf.inputs['Emission Color'])
    # Diffuse bounce in the recessed metalwork, below the sunlit surface.
    shade=new('ShaderNodeMapRange')
    shade.inputs['From Min'].default_value=.03
    shade.inputs['From Max'].default_value=.67
    shade.inputs['To Min'].default_value=.155
    shade.inputs['To Max'].default_value=0
    link(incidence.outputs['Value'],shade.inputs[0])
    # Bare metal reflects the light sand more than the blue enamel.
    colour=new('ShaderNodeSeparateXYZ')
    link(paint,colour.inputs[0])
    reflection=new('ShaderNodeMapRange')
    reflection.inputs['From Min'].default_value=.055
    reflection.inputs['From Max'].default_value=.15
    reflection.inputs['To Min'].default_value=0
    reflection.inputs['To Max'].default_value=1
    link(colour.outputs[0],reflection.inputs[0])
    # Exclude pale alloys and the shield from the extra ground bounce.
    dull=new('ShaderNodeMapRange')
    dull.inputs['From Min'].default_value=.19
    dull.inputs['From Max'].default_value=.32
    dull.inputs['To Min'].default_value=1
    dull.inputs['To Max'].default_value=0
    link(colour.outputs[0],dull.inputs[0])
    mask=new('ShaderNodeMath')
    mask.operation='MULTIPLY'
    link(reflection.outputs[0],mask.inputs[0])
    link(dull.outputs[0],mask.inputs[1])
    total=new('ShaderNodeMath')
    total.operation='MULTIPLY_ADD'
    link(shade.outputs[0],total.inputs[0])
    link(mask.outputs[0],total.inputs[1])
    link(energy.outputs[0],total.inputs[2])
    link(total.outputs[0],bsdf.inputs['Emission Strength'])
    gamma=next(n for n in nt.nodes if n.type=='GAMMA')
    gamma.inputs['Gamma'].default_value=1.12
    bevel=ob.modifiers.new('rolled edges','BEVEL')
    bevel.width,bevel.segments=.13,3


def overlay(dirs):
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    data=load(str(Path(K.R)/'art/prototype/out'/('mobile_derrick_'+STEP+'.png')),
              vivid=1.12,contrast=1.15,blue=1.35)
    tiles=[]
    for i,d in enumerate(dirs):
        x,y,o=original(level,MOVE,d,0)
        w,h,p,*_=level.sprite(o)
        a=np.frombuffer(p,np.uint8).reshape(h,w)
        tile=np.full((88,108,3),191.)
        tile[45-y:45-y+h,40-x:40-x+w]=np.where(((a>0)&(pal[a].max(2)>30))[...,None],pal[a],191)
        tile=tile.repeat(4,0).repeat(4,1)
        q=data[:,432*i:432*i+432]
        if STEP=='block':
            tile=tile*(1-q[...,3:4]/510)+q[...,2::-1]*.5
            b=q[...,3]>128
            Y,X=np.where(b)
            print(d,X.min()/4-40,X.max()/4-40,Y.min()/4-45,Y.max()/4-45)
            tile[b & ~(np.roll(b,1,0)&np.roll(b,-1,0)&np.roll(b,1,1)&np.roll(b,-1,1))]=(180,53,22)
        else:
            tile=q[...,2::-1]+np.array([200,164,116])*(1-q[...,3:4]/255)
        if STEP=='preview':
            mask=(q[...,3]>242)&(q[...,:3].max(2)>25)
            rgb=tile[mask]
            blue=q[...,4][mask]>128
            lum=rgb@[.299,.587,.114]
            ys,xs=np.where(q[...,3]>6)
            print('padding',xs.min(),431-xs.max(),ys.min(),351-ys.max())
            print('tone',lum.mean()/255,(lum>191).mean())
            print('preview',d,rgb.mean(0),blue.mean(),rgb[blue].mean(0))
        tiles.append(tile[16:302,28:292])
    pic=np.hstack(tiles).clip(0,255).astype('uint8')
    save(pic,'outline' if STEP=='block' else 'proof4')


def save(pic,name):
    import subprocess
    path=Path(K.R)/'art/prototype/out'/('mobile_derrick_'+name+'.png')
    K.png(str(path),pic.shape[1],pic.shape[0],pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',str(path),'--out',str(DESIGN/(name+'.jpg'))],check=True)

def draw(preview,phase=0):
    sc = reset()
    dirs = [0,4,8,6,12] if STEP=="block" else [0,6,8,14] if preview else DIRS
    cw,ch = CELL
    ax,ay = ANCHOR
    M.place(lambda: model(phase), [(pi-d*pi/8,ground(i*cw+ax,ay+11))
                                   for i,d in enumerate(dirs)])
    w,h = cw*len(dirs),ch
    if STEP!="block":
        mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                          (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w,h,4)
    suffix = STEP if preview else 'render%d' % phase
    render(sc,NAME+'_'+suffix+'.png',4 if preview else 8,transparent=True)


    if preview: overlay(dirs)

if STEP in ("block","preview","render"):
    draw(STEP!="render")
    if STEP=="render":
        draw(False,1)


def frames():
    for table,count in [(MOVE,2),(IDLE,1)]:
        for d in DIRS:
            for f in range(count):
                yield table,d,f


if STEP in ('render','pack'):
    pack = Pack()
    data = np.vstack([load(str(Path(K.R)/('art/prototype/out/mobile_derrick_render%d.png'%r)),
                           vivid=1.12,contrast=1.15,blue=1.35) for r in range(2)])
    # Suppress isolated catcher noise in the empty strip above the model.
    for row in np.vsplit(data,2):
        assert row[:20,:,3].max()<64
        row[:20]=0
    for table,d,f in frames():
        pack.add(NAME,MOBD,table+4*d,d,f,data,d,f,CELL,ANCHOR)
    pack.save(NAME)


def check():
    import subprocess
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
    blob = (Path(K.R)/'bin/HD/mobile_derrick.hds').read_bytes()
    magic,ver,scale,count,color = struct.unpack_from('<4s4I',blob)
    assert (magic,ver,scale) == (b'KHDS',1,4)
    directory = {}
    for i in range(count):
        row = struct.unpack_from('<4I4iI',blob,20+36*i)
        directory[row[:4]] = row[4:]
    used = set()
    sand = np.array([200,164,116])
    canvas = np.tile(sand.astype(np.uint8),(1640,1640,1))
    coverage = []
    bounds = {}
    # Show both movement frames together for east and southeast.
    order = [(d,f) for d in [12,13,14,15,*range(12)] for f in range(2 if d in (4,6) else 1)]
    for table,d,f in frames():
        ox,oy,image = original(level,table,d,f)
        w,h,p,flags,_ = level.sprite(image)
        key = (K.raw_hash(level,image)[2],w,h,flags&1)
        used.add(key)
        x,y,cw,ch,o = directory[key]
        rgba = np.frombuffer(blob,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask = np.frombuffer(blob,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        a = rgba[:,:,3]
        coverage.append(mask[a>240].mean()/255)
        if table==MOVE:
            ys,xs=np.where(a>240)
            bounds[d,f]=np.array([xs.min()+x-4*ox, ys.min()+y-4*oy,
                                   xs.max()+x-4*ox, ys.max()+y-4*oy])
        if table!=MOVE or (d,f) not in order:
            continue
        i = order.index((d,f))
        left,top = i%3*532+117-4*ox,i//3*266+[151,151,145,138,136,136][i//3]-4*oy
        indices = np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        canvas[top:top+h*4,left:left+w*4] = np.where(indices[:,:,None]>0,pal[indices],sand)
        u,v = left+229+x,top+y
        # The contact sheet trims only the distant shadow at each pair boundary.
        # The full shadow is retained by Pack.add and in the enlarged comparison.
        right=min(cw,(i%3+1)*532-u)
        bottom=min(ch,1596-v)
        assert u>=0 and v>=0 and not (a[:,right:]>215).any() and not (a[bottom:]>215).any()
        area = canvas[v:v+bottom,u:u+right]
        rgba,a=rgba[:bottom,:right],a[:bottom,:right]
        area[:] = np.minimum(255,rgba[:,:,2::-1]+area.astype(float)*(1-a[:,:,None]/255))
    assert len(used)==count and min(coverage)>.1
    print('Verified',count,'sprites. Team mask min/mean/max',min(coverage),np.mean(coverage),max(coverage))
    print('Largest moving bounding box change (HD pixels)',
          np.max([np.abs(bounds[d,0]-bounds[d,1]) for d in DIRS],axis=0))
    path = Path(K.R)/'art/prototype/out/mobile_derrick_check.png'
    K.png(str(path),1596,1596,canvas[:1596,:1596].tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',str(path),
                    '--out',str(DESIGN/'check.jpg')],check=True)


if STEP == 'check':
    check()


def comparisons():
    import subprocess
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
    out = Path(K.R)/'art/prototype/out'
    def read(path):
        b=path.read_bytes()
        rows=[struct.unpack_from('<4I4iI',b,20+36*i) for i in range(struct.unpack_from('<I',b,12)[0])]
        return b,{q[:4]:q[4:] for q in rows}
    packs=[read(out/'mobile_derrick_before4.hds'),read(Path(K.R)/'bin/HD/mobile_derrick.hds')]
    def tile(d,k):
        ox,oy,o=original(level,MOVE,d,0)
        w,h,p,flags,_=level.sprite(o)
        a=np.full((328,352,3),[200,164,116],np.uint8)
        x,y=128-ox*4,164-oy*4
        if k==0:
            q=np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            a[y:y+h*4,x:x+w*4][q>0]=pal[q[q>0]]
        else:
            b,rows=packs[k-1]
            u,v,w,h,i=rows[(K.raw_hash(level,o)[2],w,h,flags&1)]
            q=np.frombuffer(b,np.uint8,w*h*4,i).reshape(h,w,4)
            x+=u
            y+=v
            q=q[max(-y,0):,max(-x,0):]
            area=a[max(0,y):y+h,max(0,x):x+w]
            q=q[:len(area),:area.shape[1]]
            area[:]=np.clip(q[...,2::-1]+area*(1-q[...,3:4]/255),0,255)
        return a
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype('uint8')
    save(np.vstack([half(np.hstack([tile(d,k) for d in range(0,16,2)])) for k in range(3)]),'eight')
    path=out/'mobile_derrick_ref.bmp'
    subprocess.run(['sips','-Z','1408','-s','format','bmp',str(DESIGN.parent/'style-goal/wasteland/mobile_derrick.png'),'--out',str(path)],check=True)
    b=path.read_bytes()
    w,h=struct.unpack_from('<ii',b,18)
    ref=np.frombuffer(b,np.uint8,abs(h)*w*3,struct.unpack_from('<I',b,10)[0]).reshape(abs(h),w,3)[:,:,::-1]
    if h>0:
        ref=ref[::-1]
    ds=[2,6,10,14]
    large=np.vstack([np.hstack([tile(d,2) for d in ds[j:j+2]]) for j in (0,2)])
    large=large.repeat(4,0).repeat(4,1)
    left=np.full((len(large),w,3),[200,164,116],np.uint8)
    left[:len(ref)]=ref
    left[964:1620]=np.vstack([np.hstack([tile(d,k) for d in ds]) for k in (1,2)])
    left[1644:1972]=np.vstack([half(np.hstack([tile(d,k) for d in range(0,16,2)])) for k in (1,2)])
    save(np.hstack([left,large]),'wasteland')


if STEP=='compare':
    comparisons()
