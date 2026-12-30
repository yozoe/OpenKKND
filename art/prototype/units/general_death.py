"""General and El Presidente. Queue steps preview, render, pack, check."""
import os
import struct
import subprocess
import sys
import math
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import general as g
import death_pack
if sys.argv[-1] != 'check':
    from common import (Vector as V, Matrix, bpy, reset, short_shadows, ground,
                    render, mesh_object, camera, PX, SE, OUT)
    from hdpack import load
    from soldier import ik
else:
    OUT = g.K.R+"art/prototype/out"

BASE = os.path.join(OUT, 'general_fall_')
W,H,AX,AY = 62,56,31,28
STEP = sys.argv[-1]


def R(axis, angle):
    return Matrix.Rotation(math.radians(angle), 3, axis)


def rig(f):
    # Root, spine extension, lean to the left, neck extension and head turn.
    x,y,z,back,side,nod,turn = [
        (0,0,.914,-2.865,0,13.46,0),
        (.005,.026,.907,14,1,6,-2),
        (.024,.066,.849,10,3,25,-5),
        (.046,.119,.741,4,6,27,-7),
        (.068,.167,.61,1,8,23,-6),
        (.09,.194,.496,7,10,19,-3),
        (.115,.25,.401,23,15,20,2),
        (.14,.319,.274,51,21,40,6),
        (.15,.362,.192,90,23,88,12),
        (.15,.362,.2,84,23,81,24),
        (.15,.362,.193,89,23,90,39),
        (.15,.362,.193,90,23,92,43)][f]
    pelvis = V((x,y,z))
    yaw = R('Z',-side)
    C = yaw @ R('X',-back)
    head = pelvis+C@V((0,-.041,.652))
    head.z -= (0,0,0,0,0,0,0,.018,.099,.09,.101,.105)[f]
    N = yaw @ R('X',-nod) @ R('Z',turn)
    bones = {'body':(pelvis,C), 'head':(head,N)}
    # Let the belt lag the recoil, then tuck the pelvis under the spine.
    tuck = (0,-9,-5,3,9,12,14,11,0,4,1,0)[f]
    bones['belt'] = pelvis,C@R('X',-tuck)
    for i,s in enumerate((-1,1)):
        hip = pelvis + R('Z',-side*.72)@V((s*.092,0,0))
        if not i:
            ankle = V(([(-.17,.05,.09)]*6 + [(-.19,-.026,.133),(-.231,-.222,.162),
                       (-.257,-.391,.103),(-.259,-.405,.124),(-.26,-.407,.09),(-.26,-.407,.09)])[f])
            pole = V((-.16,-1,(.06,.06,.12,.16,.25,.55,.85,1,1,1,1,1)[f]))
            F = R('Z',-6-side) @ R('X',-(0,0,0,0,0,0,21,58,86,94,92,92)[f])
        else:
            ankle = V([(.17,-.05,.09),(.17,-.05,.09),(.202,.114,.178),(.251,.348,.165),
                       (.26,.493,.157),(.26,.514,.153),(.24,.475,.165),(.162,.28,.188),
                       (.023,.015,.147),(-.07,-.119,.12),(-.117,-.203,.089),(-.12,-.211,.089)][f])
            pole = V(((.16,.16,.18,.19,.22,.31,.88,1,1,1,1,1)[f],-1,
                      (.06,.06,.01,-.14,-.43,-.95,-.55,-.31,-.1,-.12,-.14,-.14)[f]))
            F = R('Z',6+side*2) @ R('X',(0,0,13,19,25,26,22,9,-16,-46,-71,-77)[f])
        knee,_ = ik(hip,ankle,.428,.427,pole)
        knee.z = max(.094,knee.z)
        bones['thigh%d'%i] = hip,knee
        bones['shin%d'%i] = knee,ankle
        bones['foot%d'%i] = ankle,F
        shoulder = pelvis+C@V((s*.211,0,.411))
        if i:
            hand = pelvis+C@V([(.181,-.113,.07),(.204,-.181,.098),(.165,-.244,.204),
                              (.074,-.276,.316),(.035,-.282,.369),(.029,-.282,.363),
                              (.028,-.282,.358),(.022,-.282,.354),(.024,-.281,.344),
                              (.028,-.303,.339),(.036,-.28,.33),(.04,-.279,.326)][f])
            pole = V((.54,.8,-.6)).lerp(V((.68,-.16,-1)),min(1,f/3))
        else:
            hand = shoulder+V([(-.07,-.119,-.54),(-.103,-.215,-.497),(-.154,-.173,-.551),
                               (-.222,-.076,-.572),(-.303,.014,-.526),(-.391,.043,-.47),
                               (-.491,-.041,-.347),(-.541,-.197,-.225),(-.536,-.269,-.125),
                               (-.541,-.266,-.079),(-.548,-.254,-.122),(-.55,-.249,-.129)][f])
            pole = V((-.54,.8,-.6)).lerp(V((.06,-.25,-1)),max(0,min(1,(f-4)/4)))
        elbow,_ = ik(shoulder,hand,.292,.33,C@pole)
        if f>=7 and not i:
            elbow.z = max(.097,elbow.z)
        bones['upper%d'%i] = shoulder,elbow
        bones['lower%d'%i] = elbow,hand
        bones['hand%d'%i] = hand,C
    grip = bones['hand0'][0]
    G = R('Z',(0,-6,-14,-23,-35,-49,-63,-78,-83,-86,-86,-86)[f]) @ R('X',(76.2,61,70,77,58,38,18,6,0,0,0,0)[f]) @ R('Y',(0,0,0,0,21,47,73,90,96,90,90,90)[f])
    if f>=4:
        center = V([(-.478,.173,.472),(-.535,.27,.397),(-.593,.367,.252),(-.65,.464,.034),
                    (-.682,.534,.065),(-.704,.578,.033),(-.704,.578,.033),(-.704,.578,.033)][f-4])
        grip = center-G@V((0,-.08,.043))
    bones['gun'] = grip,G
    if f<8:
        bones['cap'] = head,N
    else:
        center = V([(.461,1.104,.242),(.558,1.225,.222),(.649,1.3,.104),(.667,1.316,.094)][f-8])
        T = R('Z',(-21,-6,14,20)[f-8]) @ R('X',(-65,-29,9,4)[f-8]) @ R('Y',(11,24,5,7)[f-8])
        bones['cap'] = center-T@V((0,.013,.133)),T
    return bones


# Bind the material batches of general.general in their construction order.
# A profile has 20 vertices per ring, an ellipsoid 100, a box 8.
def binding(ob):
    name = ob.name.split('.')[0]
    if name in ('Peaked cap','Cap trim'):
        return [('cap',len(ob.data.vertices))]
    if name == 'Pistol':
        return [('gun',len(ob.data.vertices))]
    if name == 'Greatcoat':
        return [('body',2*19*9),('tails',6*23*13)]
    groups = {
        g.COAT: 'body:176 upper0:200 upper1:100',
        g.BOOT: 'belt:48 shin0:100 foot0:200 shin1:100 foot1:200 body:80 belt:16 scabbard:160',
        g.STEEL: 'body:160 head:80 shin0:40 shin1:40 body:168',
        g.SHIRT: 'body:40 thigh0:140 body:100 lower0:40 thigh1:140 body:100',
        g.BLUE: 'body:16 belt:100 shin0:120 lower0:140 shin1:120',
        g.WRAP: 'body:8 shin1:100 upper1:100 belt:8',
        g.CANVAS: 'body:8 lower0:100 belt:8',
        g.ARM: 'upper1:80 lower1:100 hand1:100',
        g.SKIN: 'body:100 head:380 hand0:100',
        g.GREY: 'belt:100', g.HAIR: 'head:100', g.BLACK:'head:200', (.55,.515,.475):'head:8',
    }
    for color, spec in groups.items():
        if ob.data.materials[0].name == str(color):
            pairs = [v.split(':') for v in spec.split()]
            return [(k,int(n)) for k,n in pairs]
    return [('body',len(ob.data.vertices))]


def tails(v,f,root,C):
    # Six original panels retain their UV colours and damaged hems. The rear
    # panels settle first, the two loose front edges fan out over them.
    panel,t,u = np.indices((6,23,13)).reshape(3,-1)
    i,j = panel//3,panel%3
    s = i*2-1
    t,u = t/22,u/12
    length = np.array([.71,.77,.68,.49,.64,.54])[panel]
    hem = length-.057*abs(2*u-1)+.036*np.sin(13*u+3*j+i)
    q = (.15 + .76*j + .87*u)
    span = np.minimum(1,t*2)
    local = v-np.array((0,0,.914))
    p = local @ np.array(C).T+np.array(root)
    fan = (.0,.0,.04,.12,.26,.47,.62,.78,.92,.99,1,1)[f]
    fold = .027*np.cos(14*q+t*5)
    radial = t*hem - .07*np.maximum(0,np.sin(q*22+i))**4*t**5
    a = 1.46-.59*q
    spread = np.column_stack((s*(.184+radial*np.sin(a)),
                              -.025-radial*np.cos(a),.023+fold+.027*(2-j)))
    spread = spread @ np.array(R('Z',-(0,1,3,6,8,10,15,21,23,23,23,23)[f])).T
    spread[:,:2] += np.array(root)[:2]
    spread[:,2] += max(0,root.z-.19)*(1-t)
    weight = (fan*span)[:,None]
    return p*(1-weight)+spread*weight


def deform(ob,rest,bones,f):
    me = ob.data
    verts = np.empty((len(me.vertices),3),np.float32)
    me.vertices.foreach_get('co',verts.ravel())
    start = 0
    for key,count in binding(ob):
        v = verts[start:start+count]
        start += count
        if key == 'tails':
            v[:] = tails(v,f,*bones['body'])
            continue
        if key == 'scabbard':
            a = V((.209,-.12,.02))
            p = rest['body'][0]+rest['body'][1]@a
            b = bones['body'][0]+bones['body'][1]@a
            rot = bones['body'][1]@R('X',-31*min(1,f/8))@rest['body'][1].transposed()
        else:
            p,q = rest[key]
            b,c = bones[key]
            if isinstance(q,V):
                rot = (q-p).rotation_difference(c-b).to_matrix()
            else:
                rot = c@q.transposed()
        if key == 'hand0' and f>=4:
            # Relax the clenched fist into a flat palm along the forearm.
            axis = (b-bones['lower0'][0]).normalized()
            reach = np.array(rot.transposed()@axis)
            amount = min(1,(f-3)/3)
            local = v-np.array(p)
            v[:] += amount*(.81*np.outer(local@reach,reach)-.23*local+.021*reach)
        v[:] = (v-np.array(p))@np.array(rot).T+np.array(b)
    assert start == len(verts),(ob.name,me.materials[0].name,start,len(verts))
    verts[:,2] = np.maximum(.002,verts[:,2])
    me.vertices.foreach_set('co',verts.ravel())
    me.update()


def draw(preview):
    sc = reset()
    short_shadows()
    dirs = [1,3,5,7] if preview else range(8)
    g.general('idle',0,0,V())
    model = [o for o in sc.objects if o.type=='MESH']
    rest = rig(0)
    for f in range(12):
        bones = rig(f)
        print(f,'knees',*[tuple(round(x,3) for x in bones['shin%d'%i][0]) for i in range(2)])
        for ob in model:
            shape = ob.copy()
            shape.data = ob.data.copy()
            if f:
                deform(shape,rest,bones,f)
            for row,d in enumerate(dirs):
                at = ground(f*W+AX,row*H+AY+3)
                obj = shape if row==0 else shape.copy()
                obj.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(-d*math.pi/4,4,'Z') @ ob.matrix_world
                sc.collection.objects.link(obj)
    for ob in model:
        bpy.data.objects.remove(ob,do_unlink=True)
    w,h = W*12,H*len(dirs)
    x,y = w*PX+20,h*PX/SE+20
    mesh_object('ground',[(-20,-y,0),(x,-y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    name = 'preview' if preview else 'render'
    render(sc,'general_fall_'+name+'.png',5 if preview else 32,transparent=True)
    if preview:
        board(cells(name),BASE+'proof.jpg',1)


def cells(name):
    a = load(BASE+name+'.png',vivid=1.03,contrast=1.04)
    return [[(a[y:y+4*H,x:x+4*W],-AX*4,-AY*4) for x in range(0,a.shape[1],4*W)]
            for y in range(0,a.shape[0],4*H)]


def board(rows,path,scale):
    out = []
    for row in rows:
        strip = []
        for px,x,y in row:
            tile = np.full((H*4,W*4,3),[183,150,109],np.uint8)
            x,y = x+AX*4,y+AY*4
            dst = tile[y:y+len(px),x:x+px.shape[1]]
            dst[:] = np.minimum(255,px[...,2::-1]+dst*(1-px[...,3:4]/255))
            strip.append(tile[16:-8,12:-12])
        out.append(np.hstack(strip))
    a = np.vstack(out).repeat(scale,0).repeat(scale,1)
    g.K.png(BASE+'board.png',a.shape[1],a.shape[0],a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',BASE+'board.png','--out',path],check=True)


def unpack(name):
    blob = open(death_pack.HD+name+'.hds','rb').read()
    magic,version,scale,n,team = struct.unpack_from('<4s4I',blob)
    assert (magic,version,scale)==(b'KHDS',1,4)
    entries = {}
    for j in range(n):
        key = struct.unpack_from('<4I4iI',blob,20+36*j)
        x,y,w,h,pos = key[4:]
        raw = np.frombuffer(blob,np.uint8,w*h*5,pos)
        a = np.dstack((raw[:w*h*4].reshape(h,w,4),raw[w*h*4:].reshape(h,w)))
        entries[key[:4]] = (a,x,y)
    assert len(entries)==n
    return entries


def check():
    pack = unpack('general_death')
    assert len(pack)==96
    living = unpack('general')
    src = g.K.L(g.K.R+'bin/LEVELS/640/SPRITES.LVL')
    table = src.tab('MOBD')[g.MOBD]+g.TABLES['idle'][0]
    rows,comparison = [],[]
    for d in range(8):
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_18%d%02d'%(d,f)).ljust(32,b'\0'):
                key = (key^b)*0x01000193 & 0xffffffff
            a,x,y = pack[key,32,1,0]
            y -= death_pack.LIFT
            b,green,r,alpha,mask = a.astype(float).transpose(2,0,1)
            blue = (alpha>242)&(b>r*1.6)&(b>green*1.2)&(b>40)
            assert blue.sum()>100 and (mask[blue]>128).mean()>.97
            assert not ((mask>128)&(alpha>242)&(b<r)).any()
            assert -AX*4+12<=x and x+a.shape[1]<=4*(W-AX)-12
            assert -AY*4+16<=y and y+a.shape[0]<=4*(H-AY)-8
            row.append((a,x,y))
        rows.append(row)
        frame = src.u(src.u(table+8*d)+4)
        ox,oy,_,im = struct.unpack_from('<iiII',src.d,frame)
        w,h,v = g.K.raw_hash(src,im)
        a,x,y = living[v,w,h,src.u(im+4)&1]
        comparison.append([(a,x-ox*4,y-oy*4),row[0],row[1],row[-1]])
    board(comparison,BASE+'idle.jpg',1)
    # A compact playback sheet for inspecting the eight views in sync.
    board(rows,BASE+'sequence.jpg',1)
    board(rows,g.K.R+'art/design/general/death.jpg',3)
    print('Verified 96 frames, anchors, bounds and team masks.')


if __name__ == '__main__':
    if STEP in ('preview','render'):
        draw(STEP=='preview')
    elif STEP=='pack':
        death_pack.save('general',18,cells('render'))
    elif STEP=='check':
        check()
