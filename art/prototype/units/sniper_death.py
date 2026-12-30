"""Blender queue steps: preview, render, pack, check."""
import math
import os
import struct
import sys
import subprocess

import numpy as np
from mathutils import Vector as V, Matrix

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sniper as S
import death_pack as D

W, H, X, Y = 56, 56, 28, 32
OUT = os.path.join(S.OUT, 'sniper_death_')
Z = V((0, 0, 1))


def rot(a, axis='Y'):
    return Matrix.Rotation(a, 3, axis)


def rigid(a, b, r):
    def apply(v):
        return (v - np.array(a)) @ np.array(r).T + np.array(b)
    return apply


def limb(a, b, c, d):
    u, v = b-a, d-c
    r = u.rotation_difference(v).to_matrix()
    # Only the longitudinal coordinate follows the small IK length correction.
    return rigid(a, c, np.array(r) + np.outer(v-r@u, u)/u.length_squared)


def rifle(yaw, pitch, roll):
    axis = V((math.sin(yaw)*math.cos(pitch), -math.cos(yaw)*math.cos(pitch), -math.sin(pitch)))
    side = axis.cross(Z).normalized()
    return Matrix((side, axis, side.cross(axis))).transposed() @ rot(roll)


def skeleton(f):
    def k(*values):
        return values[f]

    drop = k(0,0,.04,.16,.39,.72,1,1,1,1,1,1)
    roll = k(0,0,0,.01,.04,.17,.49,.98,1.57,1.49,1.55,1.56)
    pelvis = V((k(0,0,0,0,-.01,-.03,-.075,-.135,-.225,-.23,-.235,-.235),
                .09*drop, k(.927,.927,.903,.827,.677,.46,.274,.239,.193,.207,.195,.193)))
    chest = rot(-roll) @ rot(k(.05,.05,.08,.15,.23,.28,.24,.18,.09,.11,.13,.14),'X')
    neck = pelvis + chest @ (Z*.602)
    head = rot(.04-k(0,0,0,0,.02,.14,.39,.86,1.72,1.54,1.73,1.77)) @ rot(
        k(.08,.08,.11,.21,.35,.43,.35,.24,.12,.14,.1,.09),'X') @ rot(.55*max(0,roll-.65),'Z')
    grip = pelvis + chest @ V((-.14,-.245,.26))
    gun = rifle(math.atan2(.49,.63), math.atan2(.66,math.hypot(.49,.63)), 0)
    if f:
        gun = rifle(k(0,.66,.68,.74,.85,.79,.49,.07,-.33,-.59,-.78,-.81),
                    k(0,.76,.87,1.04,1.18,1.24,1.16,.99,.73,.38,.04,0),
                    k(0,0,0,.04,.13,.28,.49,.77,1.08,1.34,1.54,1.57))
        grip += V((.02,-.14,-.115))*min(1,f*f/16)
        if f >= 5:
            tip = V((.264,-.72,.023))
            grip = tip - gun @ V((0,.7533,.073))
    joints = {}
    for i,s in enumerate((-1,1)):
        turn = k(0,0,0,.015,.05,.1,.21,.71,1.37,1.36,1.39,1.4)
        hip = pelvis + rot(-turn) @ V((s*.092,0,-.006))
        ankle = V((s*.17,-s*.05,.099))
        foot = rot(s*.09,'Z')
        if f >= 5:
            a = k(0,0,0,0,0,.24,.63,1,1.36,1.39,1.39,1.39)
            ankle = V((s*.17+.065*drop, -s*.05+.10*drop, .099+.118*math.sin(a)))
            foot = rot(a,'X') @ foot
        if f >= 7:
            t = min(1,(f-6)*.5)
            ankle = ankle.lerp(V((.104,.023,.099) if not i else (.349,-.122,.092)),t)
            foot = rot(-1.42*t) @ foot
        pole = V((s*.15+.44*drop,-1,0))
        if f >= 7:
            pole = V((.35,-1,-.45 if i else -.12))
        knee,_ = S.ik(hip,ankle,.422,.42,pole)
        if f >= 8:
            knee = V((-.131,-.326,.094) if not i else (.017,-.311,.244))
            ankle = knee+(ankle-knee).normalized()*.42
        shoulder = pelvis + chest @ V((s*.205,0,.455))
        if not i and f>=7:
            shoulder.y -= .137*min(1,(f-6)/2)
            shoulder.z = max(.094,shoulder.z)
        hand = grip + gun @ V((0,.243 if i else 0,.018 if i else -.012))
        if f >= 4:
            end = V((-1.024,-.54,.059) if not i else (-.39,-.642,.06))
            hand = hand.lerp(end,k(0,0,0,0,.09,.26,.49,.74,1,.97,1,1))
        pole = chest @ V((s*.65,.15,-.94))
        if f >= 5:
            pole = pole.lerp(V((-.84,-.35,.17) if not i else (1,-.3,-.44)),min(1,(f-4)/4))
        elbow,reach = S.ik(shoulder,hand,.29,.32,pole)
        if f >= 4:
            hand = reach
        joints[i] = hip,knee,ankle,foot,shoulder,elbow,hand
    return pelvis,chest,neck,head,grip,gun,joints


def deform(f, pieces, weapon):
    p0,c0,n0,h0,g0,r0,j0 = skeleton(0)
    p,c,n,h,g,r,j = skeleton(f)
    torso = rigid(p0,p,c@c0.transposed())
    face = rigid(n0,n,h@h0.transposed())
    gun = rigid(g0,g,r@r0.transposed())
    cap = face
    if f >= 7:
        centre = V([(-.866,-.105,.749),(-1.13,.035,.42),(-1.27,.181,.139),
                    (-1.333,.278,.116),(-1.36,.329,.089)][f-7])
        cap = rigid(n0+h0@(Z*.158),centre,rot(-1.32+(f-7)*.37)@rot(.52,'Z')@h0.transposed())
    bones = [torso,face,cap]+[torso]*10
    thighs, boots, elbows, hands, knees, shoulders = [],[],[],[],[],[]
    for i in range(2):
        a,b,d,e,u,v,w = j0[i]
        A,B,D1,E,U,V1,T = j[i]
        thigh,shin = limb(a,b,A,B),limb(b,d,B,D1)
        upper,lower = limb(u,v,U,V1),limb(v,w,V1,T)
        thighs.append(thigh)
        boots.append(rigid(d,D1,E@e.transposed()))
        elbows.append(lower)
        hands.append(rigid(w,T,r@r0.transposed()) if f<4 else lower)
        knees.append(shin)
        shoulders.append(upper)
        bones += [thigh]*3+[shin]*(16 if not i else 9)
        bones += [upper]*2+[lower]*2
        for _ in range(4):
            bones += [upper] if i else [upper,lower]
    bones += [torso]*4

    def cloak(v):
        # Follow the living drape until the knee folds, then fan each strip
        # across the upper hip. Preserve the cut teeth and raised seams.
        q = np.clip((1.45-v[:,2])/1.08,0,1.1)
        angle = np.arctan2(v[:,1]+.05*q, v[:,0]-.12)
        spread = np.clip((f-2-q*1.5)/4,0,1)
        flat = np.clip((f-5-.55*q)/3,0,1)
        root = p+c@V((.126,0,.528))
        radius = np.hypot(v[:,0]-.12,v[:,1]+.05*q)
        theta = .58*(angle-.13)
        x = root.x+(.95*q+.075)*np.cos(theta)
        y = root.y+(.69*q+radius*.49)*np.sin(theta)
        # The central folds rest on the bent upper leg. The outer
        # scallops drop to the ground on either side of it.
        support = np.exp(-((x+.12)/.37)**4-((y+.09)/.45)**4)
        edge = np.clip((q-.37)*1.95,0,1)
        z = (root.z+.087)*(1-edge)+edge*(.012+.318*support)
        z += .023*np.sin(14*angle)*q+.044*radius
        gathered = torso(v)
        gathered[:,2] += q**2*.47
        gathered[:,1] += q**2*.27
        gathered = gathered*(1-flat[:,None])+np.stack((x,y,z),1)*flat[:,None]
        return torso(v)*(1-spread[:,None])+gathered*spread[:,None]

    bones += [cloak]*58
    # Part batches are grouped by colour in sniper.model. Each sphere has
    # 100 vertices and each box has eight, in construction order.
    blocks = [
        [face]*3,[face],[face],[cap,*boots],[torso,(torso,8)],
        [(torso,8),thighs[0],(torso,8),(torso,8)],[torso],knees,[(b,8) for b in thighs],
        [(b,8) for b in (boots[0],torso,boots[1],torso)],
        [shoulders[0],thighs[1],shoulders[1]],elbows,hands,[boots[1]]*2]
    assert len(pieces)==len(bones)+len(blocks), (len(pieces),len(bones))
    result = []
    for idx,(v,faces,col) in enumerate(pieces):
        if idx<len(bones):
            vs = bones[idx](v)
        else:
            parts = []
            start = 0
            for item in blocks[idx-len(bones)]:
                bone,size = item if isinstance(item,tuple) else (item,100)
                parts.append(bone(v[start:start+size]))
                start += size
            assert start==len(v),(idx,start,len(v))
            vs = np.concatenate(parts)
        if idx==2 and f>=9:
            vs[:,2] += (.004 if f!=10 else .036)-vs[:,2].min()
        vs[:,2] = np.maximum(vs[:,2],.003)
        result.append((vs,faces,col))
    if f>=7:
        hair = S.Part()
        hair.ball(n+h@V((0,.008,.126)),(.111,.122,.053),h)
        result.append((np.array(hair.v),hair.f,np.tile((.018,.012,.009),(len(hair.v),1))))
    rifle_parts = [(gun(v),faces,col) for v,faces,col in weapon]
    bottom = min(v[:,2].min() for v,_,_ in rifle_parts)
    for v,_,_ in rifle_parts:
        v[:,2] += max(0,.003-bottom)
    return result,rifle_parts


def draw(preview):
    sc = S.reset()
    S.short_shadows()
    S.trace.cache_clear()
    model = S.model('idle',0)
    dirs = (1,3,5,7) if preview else range(8)
    width,height = W*len(dirs),H*12
    for row in range(12):
        pieces,weapon = deform(row,*model) if row else model
        for name,group in (("rifle",weapon),("head",[pieces[1]]),("beret",[pieces[2]]),("sniper",[pieces[0]]+pieces[3:])):
            verts,faces,colors = [],[],[]
            for v,fs,cs in group:
                start = len(verts)
                faces.extend(tuple(j+start for j in face) for face in fs)
                verts.extend(v)
                colors.extend(cs)
            mat = S.cloth_material("felt" if name=="beret" else "uniform",.86)
            if name=="beret":
                mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .06
            for col,d in enumerate(dirs):
                at = S.ground(col*W+X,row*H+Y-1.3)
                world = Matrix.Translation(at) @ rot(math.pi-d*math.pi/4,'Z').to_4x4() @ Matrix.Scale(S.METER,4) @ Matrix.Diagonal((.94,.90,.91,1))
                if col==0:
                    ob = S.coloured_mesh(name,np.array(verts),faces,np.array(colors),mat,world)
                else:
                    copy = ob.copy()
                    copy.matrix_world = world
                    sc.collection.objects.link(copy)
    w,h = width*S.PX,height*S.PX/S.SE
    floor = S.mesh_object("sand",[(-20,-h-20,0),(w+20,-h-20,0),(w+20,20,0),(-20,20,0)],[(0,1,2,3)],None)
    floor.is_shadow_catcher = True
    S.camera(sc,width,height,4)
    S.render(sc,'sniper_death_'+sys.argv[-1]+'.png',6 if preview else 28,transparent=True)


def cells(step):
    a = S.load(OUT+step+'.png', vivid=1.04, contrast=1.04, blue=1.07)
    return [[(a[f*4*H:(f+1)*4*H,d*4*W:(d+1)*4*W],-4*X,-4*Y)
             for f in range(12)] for d in range(a.shape[1]//(4*W))]


def read(name):
    data = open(D.HD+name+'.hds','rb').read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    if name.endswith('_death'):
        assert team==D.TEAM
    frames = {}
    for i in range(count):
        *key,x,y,w,h,p = struct.unpack_from('<4I4iI',data,20+36*i)
        px = np.empty((h,w,5),np.uint8)
        px[:,:,:4] = np.frombuffer(data,np.uint8,w*h*4,p).reshape(h,w,4)
        px[:,:,4] = np.frombuffer(data,np.uint8,w*h,p+w*h*4).reshape(h,w)
        frames[tuple(key)] = px,x,y-(D.LIFT if name.endswith('_death') else 0)
    return frames


def tile(frame):
    px,x,y = frame
    buf = np.zeros((4*H,4*W,5),np.uint8)
    x,y = x+4*X,y+4*Y
    buf[y:y+len(px),x:x+px.shape[1]] = px
    return buf


def board(rows,path,zoom):
    imgs = np.stack([[tile(frame) for frame in row] for row in rows])
    ys,xs = np.nonzero((imgs[...,3]>6).any(axis=(0,1)))
    imgs = imgs[:,:,ys.min()-4:ys.max()+5,xs.min()-4:xs.max()+5]
    a = np.concatenate([np.concatenate(row,1) for row in imgs])
    a = (a[...,2::-1]+(1-a[...,3:4]/255)*(199,169,127)).clip(0,255).astype(np.uint8)
    a = a.repeat(zoom,0).repeat(zoom,1)
    S.K.png(path+'.png',a.shape[1],len(a),a.tobytes())


def check():
    entries = list(read('sniper_death').values())
    assert len(entries)==96
    rows = [entries[i:i+12] for i in range(0,96,12)]
    idle = read('sniper')
    pairs = []
    masks = []
    for d,row in enumerate(rows):
        ox,oy,im = S.frames('idle',2*d)[0]
        a,x,y = idle[S.key(im)]
        ref = a,x-4*ox,y-4*oy
        pairs.append([ref,row[0]])
        for px,x,y in row:
            b,g,r,alpha,m = px.astype(int).transpose(2,0,1)
            blue = (alpha>200)&(b>1.6*r+10)
            masks.append((m[blue]>120).mean())
            assert (m[alpha>200]>150).sum()>150
        print('direction',d,'idle alpha difference',np.abs(tile(ref)[...,3].astype(int)-tile(row[0])[...,3]).sum()//255)
    print('minimum blue coverage',min(masks))
    board(pairs,OUT+'compare',1)
    board(rows,OUT+'sequence',1)
    # One column at a time, anchored to the same point as the contact sheet.
    with open(OUT+'play.html','w') as player:
        player.write("""<!doctype html><meta charset="utf-8"><title>Sniper · 20 fps</title>
<style>body{background:#c7a97f}canvas{width:100%;image-rendering:pixelated}</style>
<canvas></canvas><script>
const img=new Image(), c=document.querySelector("canvas"), ctx=c.getContext("2d")
img.onload=()=>{
  const w=img.width/12,h=img.height/8
  c.width=w*4
  c.height=h*2
  const start=performance.now()
  function draw(t){
    const f=Math.min(11,Math.floor((t-start)/50)%32)
    for(let d=0;d<8;d++)ctx.drawImage(img,f*w,d*h,w,h,d%4*w,(d>>2)*h,w,h)
    requestAnimationFrame(draw)
  }
  requestAnimationFrame(draw)
}
img.src="sniper_death_sequence.png"
</script>""")
    board(rows,OUT+'check',3)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',OUT+'check.png',
                    '--out',S.DESIGN+'death.jpg'],check=True)


if __name__=='__main__':
    step = sys.argv[-1]
    if step=='check':
        check()
    elif step=='pack':
        D.save('sniper',16,cells('render'))
    elif step in ('preview','render'):
        draw(step=='preview')
        if step=='preview':
            board(cells(step),OUT+'poses',1)
    else:
        raise ValueError(step)
