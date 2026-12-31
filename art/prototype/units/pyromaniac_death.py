"""Queue Blender steps preview, render, pack and check for Evolved unit 3."""
import math
import os
import struct
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pyromaniac as u
import death_pack as dp
from common import Vector as V, Matrix, PX, SE, METER

BASE = os.path.join(u.OUT, 'pyromaniac_death_')
W,H,A,B = 48,46,24,26
X,Z = u.X,u.Z
O = V((0,0,.9))


def rot(axis, angle):
    return Matrix.Rotation(math.radians(angle),3,axis)


C0 = Matrix.Rotation(.12,3,'X')
head0 = O+C0@V((0,-.072,.712))
grip0 = O+C0@V((-.183,-.255,.27))
aim0 = (C0@V((.475,-.69,-.69))).normalized()


def link(a,b,c,d):
    r = (b-a).rotation_difference(d-c)
    return lambda v: c+r@(v-a)


def pose(f):
    def key(*values):
        return values[f]
    # Two catching steps, tank impact, then roll onto the right shoulder.
    root = V((key(0,0,.01,.025,.03,.01,-.01,-.03,-.045,-.09,-.15,-.18),
              key(0,.016,.06,.126,.204,.29,.374,.44,.48,.49,.49,.49),
              key(.9,.895,.86,.817,.764,.703,.621,.51,.358,.375,.327,.295)))
    pitch = key(7,-9,-15,-13,-17,-25,-39,-60,-89,-85,-89,-91)
    roll = key(0,0,3,6,4,0,-3,-6,-10,-33,-55,-69)
    C = rot('X',pitch)@rot('Z',roll)
    body = lambda v: root+C@C0.transposed()@(v-O)
    neck = root+C@V((0,0,.55))
    N = rot('X',key(0,13,2,-12,-9,1,9,17,18,6,-7,-13))@C
    head = neck+N@V((0,-.072,.162))
    head.z -= key(0,0,0,0,0,0,0,0,.022,.09,.162,.153)
    # The straps yield as the cylinder rolls against the ground.
    pivot = O+C0@V((.015,.245,.308))
    seat = body(pivot)
    settle = key(0,0,0,0,0,0,0,0,0,.38,.79,1)
    seat.x += .091*settle
    seat.z += (.123-seat.z)*settle
    tank_rot = rot('X',pitch+settle*(-90-pitch))@rot('Z',roll)@rot('Y',14.9*settle)
    tank = lambda v: seat+tank_rot@C0.transposed()@(v-pivot)
    skull = N@rot('Z',key(0,0,-4,-7,-5,0,7,12,19,27,34,36))@C0.transposed()
    face = lambda v: head+skull@(v-head0)
    legs,feet,arms = [],[],[]
    spread = key(0,0,0,.03,.09,.22,.4,.65,.85,.94,1,1)
    pelvis = rot('X',pitch*.84)@rot('Z',roll*.78)
    for i,s in enumerate((-1,1)):
        h0 = O+X*(s*.103)
        k0,a0 = u.ik(h0,u.pose('idle')['feet'][i],.442,.422,V((s*.18,-1,.05)))
        hip = root+pelvis@X*(s*.103)
        if i==0:
            ankle = V((-.17-.14*key(0,0,0,0,.15,.28,.28,.59,.86,.96,1,1),key(.05,.05,.05,.05,.131,.195,.195,.143,-.019,-.24,-.351,-.369),
                       key(.091,.091,.091,.091,.169,.091,.091,.158,.228,.188,.11,.07)))
        else:
            ankle = V((.17-.115*key(0,0,.18,.37,.37,.37,.37,.51,.76,.94,1,1),key(-.05,-.05,.034,.127,.127,.127,.127,.12,.048,-.081,-.149,-.169),
                       key(.091,.091,.169,.091,.091,.091,.091,.095,.145,.203,.136,.081)))
        pole = V((s*.18,-1,.05)).lerp(V((1,-.25,-.41)) if i else V((-.47,-1,.53)),spread**2)
        knee,ankle = u.ik(hip,ankle,.442,.422,pole)
        legs.append((link(h0,k0,hip,knee),link(k0,a0,knee,ankle),hip,knee))
        F = rot('X',-spread*75)@rot('Z',spread*s*54)
        feet.append(lambda v,F=F,a=ankle,b=a0: a+F@(v-b))

    release = key(0,0,0,0,.22,.52,.77,.92,1,1,1,1)
    grip = body(grip0).lerp(V((-.484,-.112,.226)),release)
    grip.y -= key(0,0,0,0,.012,.044,.095,.149,.16,.096,.022,0)
    grip.z += key(0,0,0,0,.117,.207,.251,.262,.237,.125,.024,0)
    aim = (C@C0.transposed()@aim0).lerp(V((1,-.13,-.252)),release).normalized()
    weapon = lambda v: grip+aim0.rotation_difference(aim)@(v-grip0)
    for i,s in enumerate((-1,1)):
        sh0 = O+C0@V((.203*s,-.031,.49-.026*s))
        hand0 = grip0+aim0*(.314*i)
        el0,_ = u.ik(sh0,hand0,.304,.318,C0@V((s*.74,.28,-.97)))
        sh = body(sh0)
        target = V((.12,1.414,.073)) if i else V((-.54,.506,.059))
        free = key(0,0,0,0,.14,.39,.64,.86,.98,1,1,1)
        hand = weapon(hand0).lerp(target,free)
        hand.x += s*key(0,0,0,0,.05,.122,.17,.14,.062,.028,0,0)
        hand.z += key(0,0,0,0,.06,.12,.18,.14,.035,.059,.014,0)
        pole = (C@V((s*.74,.28,-.97))).lerp(V((.87,.62,-.26) if i else (-.8,.45,-.21)),free)
        el,hand = u.ik(sh,hand,.304,.318,pole)
        arms.append((link(sh0,el0,sh,el),link(el0,hand0,el,hand),hand))

    start = seat+tank_rot@(rot('Y',-math.degrees(.26))@(-.35*Z))
    end = grip-aim*.11
    nodes = [start,start-C@rot('Y',-14.9)@Z*.21,root+C@V((-.82,.31,-.51)),
             root+C@V((-.75,-.56,-.36)),end-aim*.23,end]
    def hose(t):
        pts = nodes
        while len(pts)>1:
            pts = [a.lerp(b,t) for a,b in zip(pts,pts[1:])]
        path = [start,V((-.13,.296,.443)),arms[0][2],V((-.755,.38,.031)),
                V((-.816,.01,.03)),V((-.73,-.206,.033)),end]
        j = min(5,int(t*6))
        a,b,c,d = path[max(j-1,0)],path[j],path[j+1],path[min(j+2,6)]
        r = t*6-j
        smooth = b+(c-a)*(.5*r)+(2*a-5*b+4*c-d)*(.5*r*r)+(3*(b-c)+d-a)*(.5*r**3)
        return pts[0].lerp(smooth,release)
    return body,face,legs,feet,arms,weapon,hose,spread,tank


# Bind the five finished meshes in the same order as model(). Each oval
# has 7 rings of 14 plus poles. Tubes use 16 vertices per profile row.
BALL,ROD = 100,64


def deform(part,name,state):
    body,face,legs,feet,arms,weapon,hose,spread,tank = state
    v = part.v
    cursor = 0
    def bind(n,fn):
        nonlocal cursor
        for j in range(cursor,cursor+n):
            v[j] = fn(v[j])
        cursor += n
    if name=='cloth':
        bind(20*40+3*BALL,body)
        for thigh,*_ in legs:
            bind(6*16+ROD,thigh)
        for j in range(990):
            panel,k = divmod(j,165)
            t = (k//11)/14
            p = v[cursor]
            side = 1 if panel>=3 else -1
            # Blend the centre panel across both thighs without tearing.
            mix = min(1,max(0,.5+p.x/.29))
            q = legs[0][0](p).lerp(legs[1][0](p),mix)
            q.x += (p.x*.27+side*.062)*t*spread
            q.z -= spread*t*(.07+.22*min(1,abs(p.x)*3.8))
            if abs(p.x)<.215:
                for _,_,hip,knee in legs:
                    axis = knee-hip
                    nearest = hip+axis*min(1,max(0,(q-hip).dot(axis)/axis.length_squared))
                    r = q-nearest
                    if r.length<.112:
                        q = nearest+r.normalized()*.112
            v[cursor] = body(p).lerp(q,min(1,t*2.4))
            cursor += 1
    elif name=='hide':
        bind(BALL+ROD,body)
        bind(11*BALL+ROD,face)
        for _,shin,*_ in legs:
            bind(BALL+7*16,shin)
        for upper,lower,_ in arms:
            bind(BALL+6*16,upper)
            bind(6*BALL+5*16,lower)
    elif name=='kit':
        bind(13*ROD+11*BALL,body)
        for foot in feet:
            bind(6*BALL+3*ROD,foot)
        bind(len(v)-cursor,tank)
    elif name=='headband':
        bind(len(v),face)
    else:
        bind(len(v)-24*ROD-23*BALL,weapon)
        del v[cursor:]
        del part.col[cursor:]
        del part.f[next(i for i,f in enumerate(part.f) if min(f)>=cursor):]
        pts = [hose(i/24) for i in range(25)]
        for a,b in zip(pts,pts[1:]):
            part.rod(a,b,.028,(.047,)*3)
        for p in pts[1:-1]:
            part.oval(p,.028,(.047,)*3)
        cursor = len(v)
    assert cursor==len(v),(name,cursor,len(v))
    for p in v:
        p.z = max(.002,p.z)


def draw(preview):
    sc = u.reset()
    u.short_shadows()
    dirs = (1,3,5,7) if preview else range(8)
    class Rig(u.Model):
        def finish(self,name,W,metal=0):
            if f:
                deform(self,name,state)
            super().finish(name,W,metal)
    old = u.Model
    u.Model = Rig
    try:
        for f in range(12):
            state = pose(f)
            for j,d in enumerate(dirs):
                idle = (0,2,2,2,4,6,6,10)[d]
                heading = d+(idle-d)*(1,.91,.69,.42,.17,.04,0,0,0,0,0,0)[f]
                u.model('idle',0,heading,u.ground(W*f+A,H*j+B))
    finally:
        u.Model = old
    w,h = W*12,H*len(dirs)
    x,y = w*PX+20,-h*PX/SE-20
    u.mesh_object('sand',[(-20,y,0),(x,y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    u.camera(sc,w,h,4)
    u.render(sc,'pyromaniac_death_'+sys.argv[-1]+'.png',6 if preview else 20,transparent=True)
    if preview:
        board(sheet('preview',4),'review',1)


def sheet(name,n):
    a = u.load(BASE+name+'.png')
    return [[(a[j*H*4:(j+1)*H*4,f*W*4:(f+1)*W*4],-A*4,-B*4)
             for f in range(12)] for j in range(n)]


def board(rows,name,scale):
    a = np.full((len(rows)*H*4,len(rows[0])*W*4,3),(203,174,126),np.uint8)
    for j,row in enumerate(rows):
        for f,(p,x,y) in enumerate(row):
            x += (f*W+A)*4
            y += (j*H+B)*4
            h,w = p.shape[:2]
            cell = a[y:y+h,x:x+w]
            cell[:] = np.minimum(255,p[:,:,2::-1]+cell*(1-p[:,:,3:4]/255))
    a = a.repeat(scale,0).repeat(scale,1)
    u.K.png(BASE+name+'.png',a.shape[1],len(a),a.tobytes())


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        dp.save(u.NAME,3,sheet('render',8))


def read(data,entry):
    x,y,w,h,o = entry
    raw = np.frombuffer(data,np.uint8,5*w*h,o)
    p = np.empty((h,w,5),np.uint8)
    p[:,:,:4] = raw[:4*w*h].reshape(h,w,4)
    p[:,:,4] = raw[4*w*h:].reshape(h,w)
    return p,x,y


def entries(data):
    for i in range(struct.unpack_from('<I',data,12)[0]):
        yield struct.unpack_from('<4I4iI',data,20+36*i)


def check():
    live = open(dp.HD+u.NAME+'.hds','rb').read()
    idle = {e[:4]:e[4:] for e in entries(live)}
    level = u.K.L(u.K.R+'bin/LEVELS/640/SPRITES.LVL')
    mob = level.tab('MOBD')[u.MOBD]
    data = open(dp.HD+u.NAME+'_death.hds','rb').read()
    assert struct.unpack_from('<4s4I',data)==(b'KHDS',1,4,96,dp.TEAM)
    rows,pairs,red,coverage = [],[],[],[]
    for i,e in enumerate(entries(data)):
        d,f = divmod(i,12)
        p,x,y = read(data,e[4:])
        y -= dp.LIFT
        h,w = p.shape[:2]
        assert -4*A<x and x+w<4*(W-A) and -4*B<y and y+h<4*(H-B)
        mask = p[:,:,4]>128
        coverage.append(mask[p[:,:,3]>242].mean())
        if not f:
            rows.append([])
            red.append([])
            q = level.u(level.u(mob+1344+8*d)+4)
            ox,oy = struct.unpack_from('<ii',level.d,q)
            im = level.u(q+12)
            a,b,k = u.K.raw_hash(level,im)
            ref,dx,dy = read(live,idle[k,a,b,level.u(im+4)&1])
            pairs.append([(ref,dx-4*ox,dy-4*oy),(p,x,y)])
        rows[d].append((p,x,y))
        if f in (0,5,8,11):
            alt = p.copy()
            alt[mask,:3] = p[mask,2::-1]
            red[d].append((alt,x,y))
    print('mask coverage',min(coverage),max(coverage))
    assert min(coverage)>.12
    board(pairs,'idle',1)
    board(red,'red',1)
    board(rows,'sequence',1)
    for f in range(12):
        board([[row[f] for row in rows]],'time%02d'%f,1)
    board(rows,'sheet',3)
    path = u.DIR+'death.jpg'
    if os.path.exists(path):
        n = 1
        while os.path.exists(u.DIR+'death-v%d.jpg'%n):
            n += 1
        os.rename(path,u.DIR+'death-v%d.jpg'%n)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    BASE+'sheet.png','--out',path],check=True)


if __name__=='__main__' and step=='check':
    check()
