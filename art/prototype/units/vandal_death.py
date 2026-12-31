"""Vandal's interrupted stride. Blender queue steps preview, render, pack, check."""
import math
import os
import struct
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vandal as u
import death_pack as dp
from common import (bpy, Matrix, Vector as V, METER, OUT, PX, SE, camera, ground,
                    mesh_object, render, reset, short_shadows)
from hdpack import load
from soldier import ik, pose

BASE = OUT + '/vandal_death_'
W,H,A,B = 74,72,37,39
IDLE = (0,0,2,4,4,4,6,0)


def X(a): return Matrix.Rotation(math.radians(a),3,'X')
def Y(a): return Matrix.Rotation(math.radians(a),3,'Y')
def Z(a): return Matrix.Rotation(math.radians(a),3,'Z')


def rest_meshes():
    # The live builder batches primitives by material. Keep its original UVs,
    # per-vertex colours, noise coordinates and shading on every posed copy.
    objects = []
    def collect(*args):
        ob = mesh_object(*args)
        objects.append(ob)
        return ob
    u.mesh_object = collect
    try:
        u.model('idle',0,0,V())
    finally:
        u.mesh_object = mesh_object
    cloth = bpy.data.objects['Cloth']
    assert len(objects) == len(u.REST)
    meshes = {('Cloth',None): cloth.data}
    meshes.update((k,ob.data) for k,ob in zip(u.REST,objects))
    for ob in objects+[cloth]:
        bpy.data.objects.remove(ob,do_unlink=True)
    return meshes


# Forward travel, hip height, waist pitch, shoulder yaw, head pitch and turn.
KEYS = [
    (0,.915,9,0,-23,0),(.018,.91,3,15,-21,3),(.051,.871,13,22,-14,15),
    (.094,.809,24,17,3,20),(.145,.723,33,9,17,14),(.195,.611,43,0,29,7),
    (.239,.481,55,-6,39,14),(.265,.326,71,-5,58,36),(.272,.164,90,-2,90,65),
    (.272,.179,87,-1,83,72),(.272,.165,90,0,89,76),(.272,.164,90,0,90,77)]


def rig(f,offset):
    travel,height,pitch,yaw,nod,turn = KEYS[f]
    p = V((0,-travel,height))
    C = Z(yaw)@X(pitch)
    rest = pose('idle')
    origin = rest['pel']-V((0,0,.035))
    R = u.rot('X',.155)
    transforms = {}
    def joint(name,a,b,r):
        transforms[name] = (np.array(r),np.array(b-r@a))
    def bone(name,a,b,c,d):
        joint(name,a,c,(b-a).rotation_difference(d-c).to_matrix())
    joint('body',origin,p,C@R.transposed())
    h0 = origin+R@V((0,-.078,.66))
    h = p+C@V((0,-.078,.66))
    h.z = max(.131,h.z)
    head = X(nod)@Z(turn)@Y(-5)
    joint('head',h0,h,head@(u.rot('X',-.41)@u.rot('Y',-.085)).transposed())
    # The loop pivots away from the abdomen as the belt touches dirt.
    tin = V((.215,-.184,.03))
    joint('tins',origin+R@tin,p+C@tin+V((.06,0,.12))*max(0,(pitch-45)/45),
          C@Z(max(0,pitch-45))@R.transposed())
    for i,s in enumerate((-1,1)):
        hip0 = origin+V((s*.097,0,0))
        k0,a0 = ik(hip0,rest['feet'][i],.458,.458,V((s*.7,-1,.05)))
        hip = p+Z(yaw*.45)@V((s*.097,0,0))
        a = Z(offset)@a0
        foot = Z(offset)@u.rot('Z',s*.12)
        pole = V((s*.7,-1,0))
        if i==1 and f>=4:
            a = V([(.17,-.07,.155),(.18,.092,.228),(.19,.306,.257),
                   (.21,.508,.216),(.215,.631,.164),(.215,.635,.184),
                   (.215,.635,.159),(.215,.635,.159)][f-4])
            foot = X([24,49,74,94,109,106,111,111][f-4])@Z(9)
            pole = V((.32,-1,-.3))
        if i==0 and f>=3:
            a = V([(-.202,-.023,.152),(-.26,-.111,.14),(-.325,-.145,.09),
                   (-.325,-.145,.09),(-.431,-.125,.109),(-.51,-.106,.115),
                   (-.515,-.095,.129),(-.517,-.088,.119),(-.517,-.088,.119)][f-3])
            foot = Z(-[15,29,47,47,85,108,116,121,121][f-3])@Y(-[0,0,0,0,42,72,78,82,82][f-3])
            pole = V((-.76,-1,-.35)) if f<7 else V((-1,-1,-.134))
        k,a = ik(hip,a,.458,.458,pole)
        bone(('thigh',i),hip0,k0,hip,k)
        bone(('shin',i),k0,a0,k,a)
        joint(('foot',i),a0,a,foot@u.rot('Z',-s*.12))
        shoulder = V((s*.207,-.022,.452-.032*s))
        sh0,sh = origin+R@shoulder,p+C@shoulder
        def arm(start,target,pole):
            return ik(start,target,.345+.021*s,.38+.027*s,pole)
        e0,w0 = arm(sh0,sh0+V((.191,-.05,-.648) if i else (-.176,-.165,.02)),V((s*.56,.42,-1)))
        if not i:
            target = sh+V([(-.176,-.165,.02),(-.238,-.174,.135),(-.287,-.251,.287),
                           (-.291,-.39,.401),(-.269,-.513,.329),(-.242,-.579,.202),
                           (-.214,-.635,.061),(-.195,-.635,-.115),(-.169,-.646,-.077),
                           (-.151,-.643,-.08),(-.138,-.65,-.08),(-.134,-.65,-.08)][f])
            base = X(math.degrees(math.atan(.12)))
            hand = X([7,18,35,53,73,91,105,101,94,96,93,93][f])@Y(-min(85,f*11))
        else:
            target = sh+V([(.191,-.05,-.648),(.334,.073,-.53),(.463,.15,-.252),
                           (.561,.116,.063),(.556,.08,.255),(.51,.196,.232),
                           (.407,.421,.076),(.351,.59,-.091),(.269,.678,-.082),
                           (.239,.70,-.1),(.202,.702,-.081),(.192,.70,-.08)][f])
            vec = V((.49,-.82,-.36)).normalized()
            base = vec.to_track_quat('Z','X').to_matrix()
            hand = Z(f*8)@X(-min(92,f*13))@base
            if f>5:
                palm = Z(-18)@Y(-86)
                hand = hand.to_quaternion().slerp(palm.to_quaternion(),min(1,(f-5)/4)).to_matrix()
        el,w = arm(sh,target,V((s*.56,.42,-1+min(.88,f/8))))
        bone(('upper',i),sh0,e0,sh,el)
        bone(('fore',i),e0,w0,el,w)
        joint(('hand',i),w0,w,hand@base.transposed())
        if i==0:
            gun = hand@base.transposed()
            if f>=4:
                x,y,z,angle = [(-.58,-.99,1.57,70),(-.633,-1.194,1.46,81),
                               (-.67,-1.36,1.24,91),(-.69,-1.495,.926,102),
                               (-.69,-1.601,.534,112),(-.675,-1.663,.055,121),
                               (-.65,-1.68,.083,125),(-.64,-1.69,.054,127)][f-4]
                gun = Z(angle-95)@X(68+min(22,5*(f-4)))@Z(-min(90,36+11*(f-4)))@base.transposed()
                w = V((x,y,z))
            joint('Revolver',w0,w,gun)
        else:
            blade = vec.to_track_quat('Z','Y').to_matrix()@u.rot('Z',-.79)
            spin = hand@base.transposed()
            if f>=4:
                x,y,z,angle,dip = [(.74,-.195,1.34,58,21),(.79,-.20,1.26,45,19),
                                    (.847,-.21,1.08,33,15),(.885,-.25,.81,20,10),
                                    (.914,-.307,.47,9,5),(.934,-.359,.069,0,-5),
                                    (.94,-.391,.08,-5,1),(.94,-.397,.069,-7,-5)][f-4]
                spin = Z(angle)@X(90-dip)@Z(min(90,35+11*(f-4)))@blade.transposed()
                w = V((x,y,z))
            joint('Machete',w0,w,spin)
    return transforms


def deform(key,mesh,rigging,f):
    group,c = key
    v = np.empty((len(mesh.vertices),3),'f')
    mesh.vertices.foreach_get('co',v.ravel())
    out = np.empty_like(v)
    def move(k,points):
        r,t = rigging[k]
        return points@r.T+t
    # Counts follow model() in vandal.py. A ball has 100 vertices, a rod
    # two nine-point rings. Assert the boundaries if the live mesh changes.
    pos = 0
    def take(k,n):
        nonlocal pos
        out[pos:pos+n] = move(k,v[pos:pos+n])
        pos += n
    if group=='Cloth':
        take('body',18*32)
        for i in range(2):
            take(('thigh',i),22*32)
            take(('shin',i),22*32)
            take(('upper',i),5*32)
    elif group=='Hair':
        out[:] = move('head',v)
        locks = out.reshape(8,8,3)
        t = np.linspace(0,1,5)[:,None]
        spread = max(0,(f-5)/6)
        side = np.sign(v[-8:,0].mean())
        locks[3:,:,1] -= t**1.6*.516*spread
        locks[3:,:,0] += t**2*.146*side*spread
        locks[3:,:,2] += t**2*(.014-locks[-1:,:,2])*spread
        pos = len(v)
    elif group!='Body':
        take({'Headband':'head','Tins':'tins','Wire':'tins'}.get(group,group),len(v))
    elif c==u.SKIN:
        take('body',100)
        take('head',64+100+54)
        for i in range(2):
            take(('upper',i),118)
            take(('fore',i),18)
            take(('hand',i),400)
    elif c==u.HAND:
        take('head',300)
        for i in range(2):
            take(('foot',i),600)
            take(('fore',i),18)
            take(('hand',i),118)
    elif c in (u.SACK,u.HIDE,(.073,.057,.041)):
        if c==u.HIDE:
            take('body',40)
            take('head',118)
        for i in range(2):
            a = v[pos:pos+72]
            weight = np.clip((.95-a[:,2:])/np.maximum(.115,.95-a[:,2:].min()),0,1)
            out[pos:pos+72] = move('body',a)*(1-weight)+move(('thigh',i),a)*weight
            pos += 72
    elif c==u.PATCH:
        take('body',18)
        for i in range(2):
            take(('fore',i),18)
    elif c in (u.PANTS,u.BLUE):
        if c==u.PANTS:
            take('body',100)
        for i in range(2):
            take(('thigh' if c==u.PANTS else 'upper',i),100)
    else:
        take('head' if c in (u.BAND,(.057,.042,.03)) else 'body',len(v))
    assert pos==len(v),(key,pos,len(v))
    if group in ('Machete','Revolver'):
        out[:,2] += max(0,-out[:,2].min())
    out[:,2] = np.maximum(0,out[:,2])
    m = mesh.copy()
    m.vertices.foreach_set('co',out.ravel())
    m.update()
    return m


def draw(preview):
    sc = reset()
    short_shadows()
    meshes = rest_meshes()
    dirs = (1,3,5,7) if preview else range(8)
    cache = {}
    for row,d in enumerate(dirs):
        delta = ((d-IDLE[d]+4)%8-4)*45
        for f in range(12):
            blend = delta*(1,.85,.54,.23,.06,0,0,0,0,0,0,0)[f]
            offset = (delta-blend) if f<4 else 0
            at = ground(f*W+A,row*H+B+3)
            world = Matrix.Translation(at)@Z(180-d*45+blend).to_4x4()@Matrix.Scale(METER,4)@Matrix.Diagonal((.91,.88,.91,1))
            if (f,offset) not in cache:
                joints = rig(f,offset)
                cache[f,offset] = [deform(k,m,joints,f) if f else m for k,m in meshes.items()]
            for m in cache[f,offset]:
                ob = bpy.data.objects.new(m.name,m)
                sc.collection.objects.link(ob)
                ob.matrix_world = world
    w,h = W*12,H*len(dirs)
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w,h,4)
    path = BASE+('preview' if preview else 'render')+'.png'
    render(sc,os.path.basename(path),5 if preview else 15,transparent=True)
    if preview:
        board(sheet(path,4),'review',1)


def sheet(path,n):
    px = load(path)
    return [[(px[d*H*4:(d+1)*H*4,f*W*4:(f+1)*W*4],-A*4,-B*4)
             for f in range(12)] for d in range(n)]


def board(rows,name,scale):
    # Use a common anchor throughout the sequence, including the idle comparison.
    x0,y0,x1,y1 = -4*A,-4*B,4*(W-A),4*(H-B)
    w,h = x1-x0,y1-y0
    b = np.full((len(rows)*h,len(rows[0])*w,3),[195,160,112],np.uint8)
    for d,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            yy,xx = np.nonzero(px[...,3]>6)
            l,r,t,bottom = xx.min(),xx.max()+1,yy.min(),yy.max()+1
            px = px[t:bottom,l:r]
            x,y = x+l-x0,y+t-y0
            ph,pw = px.shape[:2]
            assert 0<=x<=w-pw and 0<=y<=h-ph,(d,f,x,y,pw,ph)
            x += f*w
            y += d*h
            dst = b[y:y+ph,x:x+pw]
            dst[:] = np.minimum(255,px[...,2::-1]+dst*(1-px[...,3:4]/255))
    b = b.repeat(scale,0).repeat(scale,1)
    u.K.png(BASE+name+'.png',b.shape[1],b.shape[0],b.tobytes())


def unpack(name):
    data = open(dp.HD+name+'.hds','rb').read()
    magic,version,scale,n,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    if name=='vandal_death':
        assert (n,team)==(96,dp.TEAM)
    entries = {}
    for j in range(n):
        key,w,h,flags,x,y,a,b,o = struct.unpack_from('<4I4iI',data,20+j*36)
        raw = np.frombuffer(data,np.uint8,a*b*5,o)
        px = np.empty((b,a,5),np.uint8)
        px[...,:4] = raw[:a*b*4].reshape(b,a,4)
        px[...,4] = raw[a*b*4:].reshape(b,a)
        entries[key,w,h,flags] = px,x,y
    assert len(entries)==n
    return entries


def idle():
    entries = unpack('vandal')
    level = u.K.L(u.K.R+'bin/LEVELS/640/SPRITES.LVL')
    mob = level.tab('MOBD')[81]
    for d in range(8):
        frame = level.u(level.u(mob+1344+d*8)+4)
        ox,oy = struct.unpack_from('<ii',level.d,frame)
        im = level.u(frame+12)
        w,h,key = u.K.raw_hash(level,im)
        px,x,y = entries[key,w,h,level.u(im+4)&1]
        yield px,x-4*ox,y-4*oy


def pack():
    rows = sheet(BASE+'render.png',8)
    # Preserve the live coverage, down to the last antialiased pixel.
    for row,(px,x,y) in zip(rows,idle()):
        canvas = np.zeros_like(row[0][0])
        h,w = px.shape[:2]
        canvas[y+B*4:y+B*4+h,x+A*4:x+A*4+w] = px
        row[0] = canvas,-A*4,-B*4
    dp.save('vandal',11,rows)


def check():
    rows = [[] for _ in range(8)]
    red = [[] for _ in rows]
    fractions = []
    centres = []
    for j,(px,x,y) in enumerate(unpack('vandal_death').values()):
        d,f = divmod(j,12)
        y -= dp.LIFT
        solid = px[...,3]>242
        mask = px[...,4]>128
        fractions.append(mask[solid].mean())
        if f==11:
            yy,xx = np.nonzero(solid & (px[...,:3].max(axis=2)>35))
            centres.append(math.hypot(x+xx.mean(),y+yy.mean())/4)
        rows[d].append((px,x,y))
        alt = px.copy()
        alt[mask,:3] = px[mask,:3][:,::-1]
        red[d].append((alt,x,y))
    print('Final centroid distances in original pixels',np.round(centres,2))
    assert max(centres)<=8
    print('Team coverage',min(fractions),max(fractions))
    assert min(fractions)>.08
    pairs = []
    for row,ref in zip(rows,idle()):
        assert row[0][1:]==ref[1:] and np.array_equal(row[0][0],ref[0])
        pairs.append([ref,row[0],row[1]])
    board(pairs,'idle',1)
    board(red,'red',1)
    board(rows,'sequence',1)
    for f in range(12):
        board([[row[f] for row in rows]],'time%02d'%f,1)
    board([[row[-1] for row in rows[:4]],[row[-1] for row in rows[4:]]],'end',1)
    board(rows,'all',3)
    path = u.DIR+'death.jpg'
    if os.path.exists(path):
        n = 1
        while os.path.exists(u.DIR+'death-v%d.jpg'%n):
            n += 1
        os.rename(path,u.DIR+'death-v%d.jpg'%n)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    BASE+'all.png','--out',path],check=True)


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        pack()
    elif step=='check':
        check()
