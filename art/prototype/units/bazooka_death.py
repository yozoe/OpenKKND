"""Right shoulder collapse. Queue steps: preview, render, pack, check."""
import math
import os
import struct
import subprocess
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bazooka as g
import death_pack
from common import Matrix, Vector as V
from hdpack import load

STEP = sys.argv[-1]
BASE = g.outdir+'fall_'
W,H,AX,AY = 58,58,29,32
Z = g.Z


def rot(axis, angle):
    return g.rot(axis,math.radians(angle))


def bind_model():
    # Record the surface boundaries while building the actual idle meshes.
    parts = {}
    body = g.Body

    class Capture(body):
        def __init__(self):
            super().__init__()
            self.cuts = [0]

        def surface(self,*args):
            super().surface(*args)
            self.cuts.append(len(self.v))

        def emit(self,world,name):
            parts[name] = self

    g.Body = Capture
    try:
        g.model('idle',0,0,V((0,0,0)))
    finally:
        g.Body = body
    assert len(parts['linen'].cuts)==59 and len(parts['arms'].cuts)==20
    return parts


def fall(parts,f):
    import copy
    pose = {name:copy.copy(part) for name,part in parts.items()}
    for part in pose.values():
        part.v = np.array(part.v)
    if not f:
        return pose

    def move(name,i,j,a,b,R):
        part = parts[name]
        sl = slice(part.cuts[i],part.cuts[j])
        pose[name].v[sl] = (np.array(part.v[sl])-np.array(a))@np.array(R).T+np.array(b)

    def bone(name,i,j,a,b,c,d):
        u,v = b-a,d-c
        R = u.rotation_difference(v).to_matrix()
        move(name,i,j,a,c,np.array(R)+np.outer(v-R@u,u)/u.length_squared)
        return R

    P = g.pose('idle',0)
    origin = P['pel']-Z*.04
    bind = g.rot('X',P['lean'])
    # Hip translation, forward flexion, lateral bend, twist, neck flexion and turn.
    x,y,z,pitch,side,twist,nod,turn = [
        (0,0,.91,3,0,0,0,0),
        (-.023,0,.903,6,-17,3,-9,6),
        (-.063,-.012,.862,11,-25,6,-5,3),
        (-.105,-.032,.793,16,-30,10,3,-6),
        (-.15,-.064,.696,22,-34,13,9,-12),
        (-.192,-.113,.573,32,-36,16,11,-16),
        (-.225,-.174,.429,46,-32,21,6,-23),
        (-.253,-.246,.278,65,-21,22,-8,-35),
        (-.269,-.308,.142,92,-5,6,-4,-58),
        (-.269,-.308,.163,87,-3,4,-11,-67),
        (-.269,-.308,.15,90,-2,3,-5,-74),
        (-.269,-.308,.15,90,-2,3,-4,-76)][f]
    p = V((x,y,z))
    C = rot('Y',side)@rot('X',pitch)@rot('Z',twist)
    pelvis = rot('Y',side*.48)@rot('X',pitch*.96)@rot('Z',twist*.5)
    R = C@bind.transposed()
    move('linen',16,17,origin,p,pelvis)
    move('linen',17,-1,origin,p,R)
    move('arms',0,1,origin,p,R)
    neck = V((.024,-.044,.646))
    skull = p+C@neck
    skull.z = max(.116,skull.z)
    N = C@rot('Z',turn)@rot('X',nod)
    bone('head',0,1,origin+bind@(Z*.45),origin+bind@neck,p+C@(Z*.45),skull)
    move('head',1,-1,origin+bind@neck,skull,N@g.rot('X',.21))

    cloth = pose['linen']
    for i,s in enumerate((-1,1)):
        base = V((s*.095,0,-.015))
        old = origin+base
        hip = p+pelvis@base
        foot = P['feet'][i]-Z*.018
        pole = V((s*.18,-1,0))
        mid,_ = g.ik(old,foot,.446,.457,pole)
        targets = [
            [(-.19,.076,.138),(-.245,.158,.195),(-.36,.247,.165),(-.453,.348,.088),
             (-.459,.36,.084),(-.46,.361,.071),(-.46,.361,.069)],
            [(.17,-.012,.133),(.15,.065,.179),(.103,.284,.172),(.05,.545,.105),
             (.04,.55,.091),(.039,.55,.072),(.039,.55,.068)]]
        ankle = foot if f<5 else V(targets[i][f-5])
        bend = [0,0,3,9,19,32,49,68,87,92,92,92][f]
        pole = rot('Z',s*bend)@pole
        pole.z = [0,0,0,0,0,-.45,-.95,-.46,-.04,-.03,-.03,-.03][f] * (1 if not i else .42)
        F = rot('Z',-s*bend*.74)@rot('X',[0,0,0,0,0,22,49,89,139,152,165,171][f])@rot('Y',s*max(0,bend-47)*1.76)
        if f>=5:
            sole = np.array(parts['linen'].v[cloth.cuts[8*i+3]:cloth.cuts[8*i+8]])
            ankle.z = .002-((sole-np.array(foot))@np.array(F).T)[:,2].min()
        knee,ankle = g.ik(hip,ankle,.446,.457,pole)
        if f>=8 or (not i and f>=6):
            knee.z = .092
        knee.z = max(.092,knee.z)
        j = i*8
        thigh = bone('linen',j,j+1,old+Z*.08,mid,hip+pelvis@Z*.08,knee)
        move('linen',j+1,j+2,mid,knee,thigh)
        bone('linen',j+2,j+3,mid,foot,knee,ankle)
        move('linen',j+3,j+8,foot,ankle,F)
        for panel in ((51,52) if i==0 else (48,49)):
            sl = slice(cloth.cuts[panel],cloth.cuts[panel+1])
            waist = cloth.v[sl].copy()
            move('linen',panel,panel+1,old,hip,thigh)
            t = np.linspace(0,1,26).repeat(21)[:,None]
            cloth.v[sl] = waist*(1-t)+cloth.v[sl]*t

    # Two loose ends trail the shoulder, then fold over the crown.
    for j in range(2):
        sl = slice(cloth.cuts[56+j],cloth.cuts[57+j])
        q = cloth.v[sl].reshape(21,9,3)
        t = np.linspace(0,1,21)[:,None,None]
        u = np.linspace(-.5,.5,9)[None,:,None]
        lag = [0,.01,.034,.07,.12,.16,.19,.22,.23,.15,.055,0][f]
        q[:,:,2] += lag*t[:,:,0]
        blend = [0,0,0,0,.04,.12,.27,.47,.64,.79,.94,1][f]
        end = q[:1,4:5]+t*[.13-.32*j,-.47-.06*j,-.235]+u*[.139,.018,.012]
        end += np.sin(t*math.pi)*[.04,.0,.142+lag]+np.sin(t*9+j)*[.026,0,.017]
        q[:] += (end-q)*blend

    # Release at frame four. Track the tube as a rigid object through impact.
    oldR = g.rot('Z',1.03)@g.rot('X',1.26)
    socket = V((-.301,-.145,.522))
    offset = oldR@V((0,-.045,.079))
    center = origin+bind@socket+offset
    A = rot('Z',[59,57,54,51,49,48,50,54,59,63,65,65][f])@rot('X',
        [72,67,57,43,26,12,1,-7,-16,-12,-15,-16][f])
    pivot = p+C@socket+A@V((0,-.045,.079))
    if f>=2:
        pivot = V([(-.542,-.337,1.35),(-.622,-.337,1.455),
                   (-.69,-.267,1.54),(-.68,-.205,1.411),(-.643,-.244,1.16),
                   (-.59,-.349,.786),(-.558,-.426,.31),(-.53,-.442,.398),
                   (-.518,-.451,.338),(-.517,-.453,.307)][f-2])
    gun = A@rot('Y',min(90,max(0,f-3)*28))@oldR.transposed()
    move('launcher',0,-1,center,pivot,gun)
    tube = pose['launcher'].v
    tube[:,2] += max(0,.002-tube[:,2].min())
    for i,s in enumerate((-1,1)):
        sh = V((s*.205,0,.451-.029*s))
        old = origin+bind@sh
        shoulder = p+C@sh
        grip = V((0,-.398,-.103) if i else (0,-.202,-.156))
        hand = center+oldR@grip
        pole = V((s*.54,.75,-1))
        elbow,_ = g.ik(old,hand,.311,.361,bind@pole)
        target = pivot+A@grip
        if f>=4:
            target = V(([
                (-.68,-.56,1.014),(-.74,-.71,.704),(-.755,-.83,.27),(-.737,-.987,.085),
                (-.70,-1.12,.069),(-.68,-1.136,.094),(-.67,-1.14,.067),(-.67,-1.14,.065)],
                [(-.32,-.68,1.04),(-.01,-.62,.76),(.218,-.444,.533),(.272,-.26,.365),
                 (.189,-.128,.134),(.168,-.091,.096),(.146,-.074,.071),(.14,-.068,.065)])[i][f-4])
        pole = (C@pole).lerp(V((s,.15,-.19)),min(1,f/7))
        el,wrist = g.ik(shoulder,target,.311,.361,pole)
        if not i and f==7:
            el.z = .057
        if f>=8:
            el.z = .058+(.031 if f==9 else 0)
        el.z = max(.057,el.z)
        j = 1+9*i
        move('arms',j,j+1,old,shoulder,R)
        bone('arms',j+1,j+2,old,elbow,shoulder,el)
        move('arms',j+2,j+3,elbow,el,R)
        lower = bone('arms',j+3,j+4,elbow,hand,el,wrist)
        move('arms',j+4,j+9,hand,wrist,gun if f<4 else lower)
    clearance = np.linalg.norm(tube-np.array(skull),axis=1).min()
    print('Head clearance',f,round(float(clearance),3),flush=True)
    if STEP=='preview':
        for name,indices in [('linen',[1,3,9,11]),('arms',[3,12]),('launcher',[0])]:
            ob = pose[name]
            print(f,name,[round(float(ob.v[ob.cuts[i]:ob.cuts[i+1],2].min()),3) for i in indices],flush=True)
    for name,part in pose.items():
        if name=='launcher':
            continue
        v = part.v
        low = v[:,2]<.05
        if low.any():
            v[low,2] = .002+.048*np.exp((v[low,2]-.05)/.048)
    return pose


def draw(step):
    sc = g.reset()
    g.short_shadows()
    im = g.bpy.data.images.load(g.D+'turnaround.png')
    w,h = im.size
    tex = np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(tex)
    g.art = tex.reshape(h,w,4)[::-1,:,:3]
    parts = bind_model()
    dirs = (1,3,5,7) if step=='preview' else range(8)
    for f in range(12):
        pose = fall(parts,f)
        for row,d in enumerate(dirs):
            pos = g.ground(f*W+AX,row*H+AY)
            world = Matrix.Translation(pos)@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(.765*g.METER,4)
            if not row:
                before = set(sc.objects)
                for name,part in pose.items():
                    g.Body.emit(part,world,name)
                objects = set(sc.objects)-before
            else:
                for ob in objects:
                    instance = ob.copy()
                    sc.collection.objects.link(instance)
                    instance.matrix_world = world
    g.mesh_object('ground',[(-30,-90,0),(90,-90,0),(90,30,0),(-30,30,0)],[(0,1,2,3)]).is_shadow_catcher=True
    g.camera(sc,12*W,len(dirs)*H,4)
    g.render(sc,'bazooka_fall_'+step+'.png',2 if step=='preview' else 16,transparent=True)
    if step=='preview':
        board(cells(step),BASE+'preview.jpg',1)


def cells(name):
    a = load(BASE+name+'.png')
    return [[(a[y:y+4*H,x:x+4*W],-AX*4,-AY*4) for x in range(0,a.shape[1],4*W)]
            for y in range(0,a.shape[0],4*H)]


def pack():
    rows = cells('render')
    # Shorten the forward/right travel during toe-off, before knee contact.
    # Project the same ground displacement into all eight camera views.
    for d,row in enumerate(rows):
        yaw = g.rot('Z',math.pi-d*math.pi/4)
        for f,(a,x,y) in enumerate(row):
            delta = yaw@V((.04,.04,0))*min(1,max(0,(f-4)/2))
            px = .765*g.METER*4/g.PX
            row[f] = (a,x+round(px*delta.x),y-round(px*g.SE*delta.y))
    death_pack.save('bazooka',15,rows)


def board(rows,path,scale):
    out = []
    for row in rows:
        strip = []
        for px,x,y in row:
            tile = np.full((H*4,W*4,3),[183,150,109],np.uint8)
            x,y = x+AX*4,y+AY*4
            dst = tile[y:y+len(px),x:x+px.shape[1]]
            dst[:] = np.minimum(255,px[...,2::-1]+dst*(1-px[...,3:4]/255))
            strip.append(tile[4:-4,4:-4])
        out.append(np.hstack(strip))
    if path==BASE+'sequence.jpg':
        strips = np.stack(out).reshape(8,4*H-8,12,4*W-8,3)
        for f in range(12):
            view = strips[:,4:184,f,22:202]
            a = np.vstack([np.hstack(view[:4]),np.hstack(view[4:])])
            g.K.png(BASE+'time%02d.png'%f,a.shape[1],a.shape[0],a.tobytes())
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
    pack = unpack('bazooka_death')
    assert len(pack)==96
    living = unpack('bazooka')
    src = g.L
    rows,comparison = [],[]
    for d in range(8):
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_15%d%02d'%(d,f)).ljust(32,b'\0'):
                key = (key^b)*0x01000193 & 0xffffffff
            a,x,y = pack[key,32,1,0]
            y -= death_pack.LIFT
            b,green,r,alpha,mask = a.astype(float).transpose(2,0,1)
            blue = (alpha>242)&(b>r*1.6)&(b>green*1.2)&(b>40)
            # load() measures colour before vividness and contrast. Pale
            # folds have partial coverage, saturated cloth has strong coverage.
            deep = blue & (b>r*2.2)
            assert deep.any() and (mask[deep]>128).all()
            assert (mask[blue]>0).all()
            assert not ((mask>128)&(alpha>242)&(b<r)).any()
            assert -AX*4+4<=x and x+a.shape[1]<=4*(W-AX)-4
            assert -AY*4+4<=y and y+a.shape[0]<=4*(H-AY)-4
            if f==11:
                yy,xx = np.nonzero(alpha>190)
                middle = np.array([x+(xx.min()+xx.max())/2,y+(yy.min()+yy.max())/2])/4
                print('Direction',d,'rest centre',middle)
                assert np.linalg.norm(middle)<=8
            row.append((a,x,y))
        rows.append(row)
        frame = g.frames('idle',2*d)[0]
        ox,oy,_,im = struct.unpack_from('<iiII',src.d,frame)
        w,h,v = g.K.raw_hash(src,im)
        a,x,y = living[v,w,h,src.u(im+4)&1]
        comparison.append([(a,x-ox*4,y-oy*4),row[0],row[1],row[-1]])
    board(comparison,BASE+'idle.jpg',1)
    # A compact playback sheet for inspecting the eight views in sync.
    board(rows,BASE+'sequence.jpg',1)
    board(rows,g.K.R+'art/design/bazooka/death.jpg',3)
    print('Verified 96 frames, anchors, bounds and team masks.')


if __name__ == '__main__':
    if STEP in ('preview','render'):
        draw(STEP)
    elif STEP=='pack':
        pack()
    elif STEP=='check':
        check()
