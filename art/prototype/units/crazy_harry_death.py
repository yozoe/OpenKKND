"""Crazy Harry's collapse. Run preview, render, pack and check via queue/blender.py."""
import os
import struct
import subprocess
import sys
import zlib
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crazy_harry as u
import death_pack as dp
from common import (Vector as V, Matrix, math, reset, short_shadows, bpy, ground,
                    METER, mesh_object, camera, render, PX, SE)
from rifleman import cloth_material, coloured_mesh
from hdpack import load
from soldier import ik


def idle(d):
    return u.source('idle', 2*d, 0)[:3]


def heading(d):
    return next(i for i in range(0, 8, 2) if idle(i)[0] == idle(d)[0])


W,H,A,B = 72,80,36,45
SAND = np.array([202,171,125])


def X(a):
    return Matrix.Rotation(math.radians(a),3,'X')


def Y(a):
    return Matrix.Rotation(math.radians(a),3,'Y')


def Z(a):
    return Matrix.Rotation(math.radians(a),3,'Z')


REST = V((0,0,.91))
C0 = Matrix.Rotation(.05,3,'X')
G0 = Matrix.Rotation(-.18,3,'X')
STOCK = REST + V((-.326,-.566,.61))
NECK = V((0,-57,235))/388
FEET = [V((s*.17,-s*.05,.09)) for s in (-1,1)]


def shoulder(s):
    return V((143*s,0,191-s*8))/388


def bind(parts):
    # All textured lofts have two 48-sided caps. The untextured scar
    # between forearm and palm is a two-ring tube with 14 sides.
    faces = parts['body'][1]
    caps = [face for face in faces if len(face)==48]
    assert len(caps)==24
    start = [min(face) for face in caps[::2]]
    end = [max(face)+1 for face in caps[1::2]]
    limits = [0,start[1]]
    for i in (2,7):
        limits.extend([start[i],start[i+1],end[i+1]+28,start[i+2],start[i+3],end[i+4]])
    limits.append(len(parts['body'][0]))
    return [slice(a,b) for a,b in zip(limits,limits[1:])]


def move(vertices,origin,target,R):
    return (vertices-np.array(origin)) @ np.array(R).T + np.array(target)


def bone(vertices,a,b,c,d):
    old,new = b-a,d-c
    n = old.normalized()
    stretch = np.eye(3)+(new.length/old.length-1)*np.outer(n,n)
    return move(vertices,a,c,old.rotation_difference(new).to_matrix() @ Matrix(stretch))


def fall(parts,cuts,f,plant):
    if not f:
        return parts
    # Recoil, second hit, right knee, both knees, then chest and chin.
    x,y,z,yaw,pitch,bank,nod,turn = [
        None,
        (-.024,.024,.898,-9,-11,-6,10,2),
        (.017,-.01,.831,8,7,6,-13,-6),
        (-.044,-.068,.738,-5,-4,-10,16,5),
        (-.081,-.158,.625,3,12,-12,-7,12),
        (-.086,-.286,.534,9,17,-7,6,17),
        (-.065,-.355,.534,13,30,2,9,24),
        (-.04,-.401,.452,16,54,7,5,39),
        (-.012,-.435,.242,18,89,3,0,65),
        (-.014,-.436,.267,18,82,2,-7,72),
        (-.012,-.439,.246,18,87,2,-2,78),
        (-.012,-.439,.245,18,88,2,0,81)][f]
    # Sit back over the heels before pitching forward. Planted feet
    # remain in world space while the pelvis takes the recoil.
    recoil = V((0,[0,0,.027,.08,.155,.214,.248,.26,.26,.26,.26,.26][f],0))
    p = V((x,y,z))+recoil
    C = Z(yaw) @ X(pitch) @ Y(bank)
    waist = Z(yaw*.65) @ Y([0,-2,3,-6,-14,-12,-2,2,2,2,2,2][f])
    v,faces,rgb = parts['body']
    out = np.empty_like(v)
    trunk,head = cuts[:2]
    out[trunk] = move(v[trunk],REST,p,C @ C0.transposed())
    neck = p+C@(NECK+V((0,0,.062*max(0,min(1,(f-5)/3)))))
    N = C @ X(nod) @ Z(turn) @ C0.transposed()
    out[head] = move(v[head],REST+C0@NECK,neck,N)
    tread,fa,co = parts['tread']
    armour = move(tread,REST,p,C @ C0.transposed())

    # Cradle the receiver in both hands. The butt swings clear of the
    # right knee and hits first, then the barrel drops to the dirt.
    gx,gy,gz,az,elev,roll = [
        None,(-.387,-.47,1.46,12,-3,0),
        (-.307,-.54,1.27,41,1,-6),
        (-.32,-.52,1.12,62,12,-10),
        (-.39,-.599,.982,61,26,-14),
        (-.51,-.688,.80,48,47,-12),
        (-.571,-.69,.556,31,65,-8),
        (-.61,-.687,.29,20,77,-4),
        (-.62,-.68,.093,18,90,0),
        (-.623,-.682,.101,18,89,0),
        (-.624,-.682,.088,18,90,0),
        (-.624,-.682,.088,18,90,0)][f]
    base = V((gx,gy,gz))+recoil
    G = X(elev) @ Y(az) @ Z(roll)
    gun,gfa,gco = parts['machine gun']
    weapon = move(gun,STOCK,base,G @ G0.transposed())

    for i,s in enumerate((-1,1)):
        upper,fore,hand,thigh,shin,foot = cuts[2+6*i:8+6*i]
        a = REST+C0@shoulder(s)
        b = (REST+C0@V((201,-46,-73))/388 if i else
             STOCK+G0@V((-.068,.061,.06)))
        e = ik(a,b,.368,.366,C0@V((s*.46,.28,-1)))[0]
        sh = p+C@shoulder(s)
        if not i:
            palm = base+G@V((-.068,.061,.06)) if f<=4 else V([
                (-.52,-.636,.87),(-.62,-.82,.70),(-.68,-1.04,.46),
                (-.69,-1.249,.10),(-.684,-1.278,.143),
                (-.663,-1.297,.102),(-.655,-1.301,.092)][f-5])
            orient = G@G0.transposed() if f<=4 else Z([-15,-23,-30,-37,-41,-43,-44][f-5])@X([38,24,13,0,-4,-6,-6][f-5])
        else:
            palm = V([None,(.43,-.19,.866),(.303,-.49,.99),
                      (.176,-.537,1.26),(.121,-.636,1.152),
                      (.19,-.737,.935),(.449,-.866,.734),(.612,-1.035,.45),
                      (.457,-1.221,.084),(.437,-1.259,.131),
                      (.409,-1.274,.077),(.396,-1.278,.069)][f])
            orient = X(-min(90,f*24))@Y(28 if f>6 else 0)
        if i or f>4:
            palm += recoil
        pole = V((s*.68,.25,-1)).lerp(V((s,.84 if not i else -.51,.04)),max(0,min(1,(f-4)/4)))
        elbow,palm = ik(sh,palm,.368,.366,pole)
        out[upper] = bone(v[upper],a,e,sh,elbow)
        out[fore] = bone(v[fore],e,b,elbow,palm)
        out[hand] = move(v[hand],b,palm,orient)

        hip0 = REST+V((s*.152,0,0))
        hip = p+waist@V((s*.152,0,0))
        pole = V((s*.19,-1,.06))
        knee0 = ik(hip0,FEET[i],.437,.425,pole)[0]
        ankle = Z(plant)@FEET[i]
        angle = [0,0,0,9,34,61,78,88,93,97,98,98][f] if not i else [
                 0,0,0,0,5,23,56,75,87,91,93,93][f]
        F = Z(plant+s*9.74)@X(angle)
        toe = V((0,-.19,-.06))
        ankle += (Z(plant+s*9.74)-F)@toe
        if f==4 and not i:
            ankle += V((-.045,.12,.076))
        if f<=4:
            knee = ik(hip,ankle,.437,.425,pole)[0]
        else:
            knee = V(([
                (-.316,-.394,.148),(-.336,-.314,.145),(-.37,-.175,.147),
                (-.382,-.079,.158),(-.382,-.079,.158)][min(f-5,4)] if not i else [
                (.347,-.50,.271),(.345,-.45,.149),(.424,-.328,.143),
                (.56,-.279,.157),(.562,-.277,.157)][min(f-5,4)]))
            knee += recoil
            if f>=6 or not i:
                ankle = knee+V((s*.024,.417,.049))
                if f>=7:
                    ankle = V(([
                        (-.425,.236,.183),(-.495,.33,.125),(-.505,.335,.11),
                        (-.509,.336,.095),(-.509,.336,.094)][f-7] if not i else [
                        (.402,.086,.183),(.457,.132,.135),(.449,.138,.116),
                        (.445,.139,.095),(.445,.14,.091)][f-7]))
                    ankle += recoil
                    F = Z(21 if i else 9)@Y(s*[31,56,63,68,70][f-7])@X([101,125,140,148,151][f-7])
            else:
                ankle = knee+V((-.085,.389,-.091))
                F = Z(s*10)@Y(s*30)@X(angle)
            # Pivot over the toes until the instep rolls onto the ground.
            test = move(v[foot],FEET[i],ankle,F@Z(-s*9.74))
            ankle.z += (.062 if i and f==5 else .002)-test[:,2].min()
        out[thigh] = bone(v[thigh],hip0,knee0,hip,knee)
        out[shin] = bone(v[shin],knee0,FEET[i],knee,ankle)
        out[foot] = move(v[foot],FEET[i],ankle,F@Z(-s*9.74))
    # Compress the soft belly and trouser hems against the floor.
    low = out[trunk,2]
    if low.min()<0:
        weight = np.clip((.24-low)/(.24-low.min()),0,1)
        low += (.003-low.min())*weight
    for points in (out,armour,weapon):
        points[:,2] = np.maximum(.002,points[:,2])
    return {'body':(out,faces,rgb),'tread':(armour,fa,co),'machine gun':(weapon,gfa,gco)}


def path(step):
    return u.sheet('death_'+step)


def draw(step):
    # Limit the number of dense tread meshes resident in Cycles at once.
    for first in (0,4,8):
        batch(step,first)
    if step=='preview':
        board(sheet(step),'review')


def batch(step,first):
    print(step,first,flush=True)
    sc = reset()
    short_shadows()
    im = bpy.data.images.load(u.DES+'turnaround.png')
    tex = np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    tex = tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    mat = cloth_material('salvage',.98)
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.012
    parts = u.model('idle',0,tex)
    cuts = bind(parts)
    dirs = [1,3,5,7] if step=='preview' else range(8)
    for f in range(first,first+4):
        cache = {}
        for row,d in enumerate(dirs):
            delta = ((d-heading(d)+4)%8-4)*45
            blend = delta*[1,.79,.44,.14,0,0,0,0,0,0,0,0][f]
            plant = delta-blend if f<5 else 0
            world = (Matrix.Translation(ground((f-first)*W+A,row*H+B)) @
                     Z(180-d*45+blend).to_4x4() @ Matrix.Scale(METER,4))
            if plant not in cache:
                cache[plant] = [coloured_mesh(k,v,fa,rgb,mat,world,k=='body')
                                for k,(v,fa,rgb) in fall(parts,cuts,f,plant).items()]
            else:
                for obj in cache[plant]:
                    ob = obj.copy()
                    ob.matrix_world = world
                    sc.collection.objects.link(ob)
    w,h = W*4,H*len(dirs)
    right,bottom = w*PX+20,-h*PX/SE-20
    mesh_object('sand',[(-20,bottom,0),(right,bottom,0),(right,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(path(step+str(first))),4 if step=='preview' else 13,transparent=True)


def sheet(step):
    px = np.hstack([load(path(step+str(first))) for first in (0,4,8)])
    return [[(px[d*H*4:(d+1)*H*4,f*W*4:(f+1)*W*4],-A*4,-B*4)
             for f in range(12)] for d in range(4 if step=='preview' else 8)]


def board(rows,name,scale=1):
    canvas = np.full((len(rows)*H*4,len(rows[0])*W*4,3),SAND,np.uint8)
    for d,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            x += (f*W+A)*4
            y += (d*H+B)*4
            h,w = px.shape[:2]
            canvas[y:y+h,x:x+w] = np.minimum(255,px[:,:,2::-1]+SAND*(1-px[:,:,3:4]/255))
    if name=='sequence':
        playback(canvas.reshape(8,4*H,12,4*W,3))
    a = canvas.repeat(scale,0).repeat(scale,1)
    u.K.png(path(name),a.shape[1],a.shape[0],a.tobytes())


def playback(cells):
    """APNG for checking timing across all views, with a hold at the end."""
    def chunk(kind,body):
        return (struct.pack('>I',len(body))+kind+body+
                struct.pack('>I',zlib.crc32(kind+body)))

    w,h = 16*W,8*H
    with open(path('play'),'wb') as stream:
        stream.write(bytes.fromhex('89504e470d0a1a0a'))
        stream.write(chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0)))
        stream.write(chunk(b'acTL',struct.pack('>II',12,0)))
        for f in range(12):
            a = np.vstack([np.hstack(cells[d:d+4,:,f]) for d in (0,4)])
            frame = zlib.compress(b''.join(bytes(1)+row.tobytes() for row in a))
            ctl = struct.pack('>5I2H2B',max(0,2*f-1),w,h,0,0,1 if f<11 else 12,20,0,0)
            stream.write(chunk(b'fcTL',ctl))
            if f:
                stream.write(chunk(b'fdAT',struct.pack('>I',2*f)+frame))
            else:
                stream.write(chunk(b'IDAT',frame))
        stream.write(chunk(b'IEND',b''))


def unpack(data,fields,ox=0,oy=0):
    x,y,w,h,o = fields
    raw = np.frombuffer(data,np.uint8,5*w*h,o)
    px = np.empty((h,w,5),np.uint8)
    px[:,:,:4] = raw[:4*w*h].reshape(h,w,4)
    px[:,:,4] = raw[4*w*h:].reshape(h,w)
    return px,x-ox,y-oy


def check():
    live = open(dp.HD+u.NAME+'.hds','rb').read()
    index = {}
    for i in range(struct.unpack_from('<I',live,12)[0]):
        rec = struct.unpack_from('<4I4iI',live,20+36*i)
        index[rec[:4]] = rec[4:]
    data = open(dp.HD+u.NAME+'_death.hds','rb').read()
    assert struct.unpack_from('<4s4I',data)==(b'KHDS',1,4,96,dp.TEAM)
    original = sheet('render')
    rows,pairs,red,coverage = [],[],[],[]
    for d in range(8):
        row,masks = [],[]
        for f in range(12):
            rec = struct.unpack_from('<4I4iI',data,20+36*(12*d+f))
            px,x,y = unpack(data,rec[4:],0,dp.LIFT)
            h,w = px.shape[:2]
            src,sx,sy = original[d][f]
            assert np.array_equal(px,src[y-sy:y-sy+h,x-sx:x-sx+w])
            row.append((px,x,y))
            solid = px[:,:,3]>242
            mask = px[:,:,4]>128
            coverage.append(mask[solid].mean())
            if f in (0,4,7,11):
                recolour = px.copy()
                recolour[mask,:3] = px[mask,:3][:,::-1]
                masks.append((recolour,x,y))
        rows.append(row)
        red.append(masks)
        key,x,y = idle(d)
        ref = unpack(live,index[key],4*x,4*y)
        pairs.append([ref,row[0]])
        px,x,y = row[-1]
        j,i = np.nonzero(px[:,:,3]>200)
        print('direction',d,'idle origin delta',row[0][1]-ref[1],row[0][2]-ref[2],
              'end centre',round((i.mean()+x)/4,2),round((j.mean()+y)/4,2))
    print('mask coverage',min(coverage),max(coverage))
    assert min(coverage)>.05
    board(pairs,'idle')
    board(red,'red')
    board(rows,'sequence')
    board(rows,'zoom',3)
    target = u.DES+'death.jpg'
    if os.path.exists(target):
        i = 1
        while os.path.exists(u.DES+'death-v%d.jpg'%i):
            i += 1
        os.rename(target,u.DES+'death-v%d.jpg'%i)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',
                    path('zoom'),'--out',target],check=True)


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step)
    elif step=='pack':
        dp.save(u.NAME,17,sheet('render'))
    elif step=='check':
        check()
