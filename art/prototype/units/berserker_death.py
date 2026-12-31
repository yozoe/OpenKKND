"""Berserker: side impact, stumble and roll. Run preview, render, pack, check."""
import math
import os
import struct
import subprocess
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import berserker as g
import death_pack
from common import Matrix, Vector as V
from soldier import ik
from hdpack import load

STEP = sys.argv[-1]
BASE = g.OUT+'fall_'
W,H,AX,AY = 56,56,28,29


def rot(axis, a):
    return Matrix.Rotation(math.radians(a),3,axis)


def tubes(faces):
    # Each tube in model() ends with two polygon caps.
    ends = [max(q)+1 for q in faces if len(q)>4][1::2]
    return [0]+ends


def fall(parts,f):
    if not f:
        return parts
    rest = V((0,0,.895))
    bind = Matrix.Rotation(-.16,3,'Z') @ Matrix.Rotation(.17,3,'X')
    x,y,z,yaw,tilt,roll,nod,turn = [
        (0,0,.895,-9,0,0,0,0),
        (.025,0,.883,9,16,0,-13,-13),
        (.053,.01,.837,35,10,0,-19,-21),
        (.066,.03,.756,65,1,0,-8,-19),
        (.045,.05,.652,97,-9,0,9,-13),
        (-.01,.06,.533,128,-22,-3,18,-8),
        (-.073,.052,.396,151,-40,-8,21,-5),
        (-.132,.03,.275,169,-62,-17,16,-6),
        (-.17,.01,.235,181,-94,-30,-8,-12),
        (-.17,.01,.248,184,-89,-54,0,8),
        (-.17,.01,.241,182,-94,-42,-12,16),
        (-.17,.01,.241,181,-94,-36,-14,21)][f]
    p = V((x,y,z))
    spin = rot('Z',yaw)
    C = spin @ rot('Y',tilt) @ rot('Z',roll) @ rot('X',[10,1,-5,3,10,14,12,6,0,0,0,0][f])
    pelvis = rot('Z',[0,2,11,32,64,100,136,165,180,182,181,181][f]) @ rot('Y',tilt*.92)
    neck = V((0,-20/414,259/414))
    N = C @ rot('Y',nod) @ rot('Z',turn) @ rot('X',-13)
    grip = V((.265,-.421,.045))
    out = []
    for k,(name,src,faces,col) in enumerate(parts):
        v = src.copy()
        cuts = tubes(faces)

        def move(a,b,R,i=0,j=-1):
            sl = slice(cuts[i],cuts[j])
            v[sl] = (src[sl]-np.array(a)) @ np.array(R).T + np.array(b)

        if name in ('tunic','quiver'):
            move(rest,p,C@bind.transposed())
            if name=='quiver':
                # The heavy quiver swings outward on the strap at impact.
                pivot = V((-19/414,85/414,36/414))
                Q = rot('Y',[0,0,0,0,0,0,2,7,14,21,18,17][f])
                move(rest+bind@pivot,p+C@pivot,C@Q@bind.transposed())
                # Release the five fletched shafts separately as the shoulder rolls.
                for j in range(5):
                    t = max(0,min(1,(f-6-.24*j)/3.5))
                    if not t:
                        continue
                    i = 5+4*j
                    q = V((123/414+(j-2)*.032,94/414+(-1)**j*.041,262/414))
                    shaft = V((.018+j*.049,.028*(-1)**j,(.246,.327,.275,.361,.225)[j]))
                    axis = rot('Z',-6-15*j)@V((1,0,0))
                    dest = V((.36-.016*j,-.61-.014*j,.019))+.43*axis
                    R = (C@Q).to_quaternion().slerp(shaft.rotation_difference(axis),t).to_matrix()
                    move(rest+bind@q,(p+C@(pivot+Q@(q-pivot))).lerp(dest,t),R@bind.transposed(),i,i+4)
                    # The idle mesh stops at the rim. Expose the concealed
                    # length of the shaft as it slides out of the quiver.
                    extension = R@shaft.normalized()*(.43*t)
                    for ring,weight in enumerate((1,.86,.14,0)):
                        start = cuts[i]+ring*12
                        v[start:start+12] -= np.array(extension)*weight
        elif name=='head':
            move(rest,p,C@bind.transposed(),0,1)
            move(rest+bind@neck,p+C@neck,N@Matrix.Rotation(.23,3,'X'),1)
        elif name=='leg':
            s = -1 if k==3 else 1
            h = V((s*.106,0,0))
            a = V((s*.17,-s*.05,.078))
            b,_ = ik(rest+h,a,.427,.435,V((s*.26,-1,0)))
            hip = p+pelvis@h
            if s<0:
                ankle = V(([tuple(a)]*5+[
                    (-.23,.03,.134),(-.44,-.04,.197),(-.731,-.12,.156),
                    (-.976,-.18,.084),(-.985,-.19,.094),(-.985,-.19,.079),(-.985,-.19,.079)])[f])
            else:
                ankle = V(([tuple(a)]*4+[(.14,-.115,.155),(.02,-.22,.249),
                           (-.17,-.26,.306),(-.39,-.116,.261),(-.64,.04,.19),
                           (-.64,.19,.123),(-.63,.22,.09),(-.63,.23,.079)])[f])
            pole = rot('Z',[0,3,19,45,78,112,146,171,180,180,180,180][f])@V((s*.26,-1,0))
            if f>=6:
                pole = V((0,1,-.28 if s>0 else -.08))
            knee,ankle = ik(hip,ankle,.427,.435,pole)
            thigh = (b-rest-h).rotation_difference(knee-hip).to_matrix()
            shin = (a-b).rotation_difference(ankle-knee).to_matrix()
            move(rest+h,hip,thigh,0,1)
            move(b,knee,shin,1,2)
            foot = rot('Z',[0,0,0,0,12,60,102,143,166,173,176,176][f])@rot('Y',tilt)
            move(a,ankle,foot,2,-4)
            for j in range(3):
                sl = slice(cuts[j-4],cuts[j-3])
                local = src[sl]-np.array(rest)
                t = np.linspace(0,1,len(local)//48).repeat(48)[:,None]
                waist = local@np.array(pelvis).T + np.array(p)
                hem = (local-np.array(h))@np.array(thigh).T + np.array(hip)
                if j==2 and s>0:
                    lag = [0,.02,.07,.14,.2,.26,.27,.22,.15,.09,.03,0][f]
                    hem = local@np.array(pelvis).T+np.array(p)+[.13*f/11,-.34*f/11,lag-.31*f/11]
                v[sl] = waist*(1-t)+hem*t
        elif name=='arm':
            s = -1 if k==5 else 1
            sh = V((s*99/414,0,(232 if s<0 else 211)/414))
            shoulder = p+C@sh
            if s<0:
                shoulder.z = max(shoulder.z,.123)
            old = rest+bind@sh
            hand = rest+(V((-.393,-.109,-.06)) if s<0 else grip)
            elbow,_ = ik(old,hand,.323,.341,V((s,.63,-.7)))
            if s<0:
                target = V([None,(-.44,-.18,.91),(-.49,-.45,1.04),(-.26,-.77,1.21),
                            (.13,-.79,1.32),(.52,-.66,1.23),(.78,-.51,1.04),(.95,-.41,.67),
                            (1.02,-.34,.068),(1.01,-.37,.135),(1,-.4,.065),(1,-.4,.053)][f])
                pole = V((-.7,.45,-1)).lerp(V((0,-1,.02)),min(1,f/6))
            else:
                target = V([None,(.54,-.34,1.04),(.68,.01,1.21),(.44,.54,1.28),
                            (-.03,.84,1.26),(-.48,.77,1.18),(-.48,.69,.96),(-.23,.69,.58),
                            (.15,.67,.116),(.36,.56,.084),(.45,.46,.065),(.48,.42,.056)][f])
                pole = spin@V((1,.63,-.7)) if f<6 else V((-1,.55,-.2))
            el,wrist = ik(shoulder,target,.323,.341,pole)
            upper = (elbow-old).rotation_difference(el-shoulder).to_matrix()
            lower = (hand-elbow).rotation_difference(wrist-el).to_matrix()
            move(old,shoulder,upper,0,1)
            move(elbow,el,lower,1,3)
            if s<0:
                move(old,shoulder,upper,3,4)
                fur = C@rot('Y',max(0,-tilt-52)*.86)
                move(old,shoulder,fur,4)
            else:
                move(rest,p,C@bind.transposed(),3,4)
                move(elbow,el,lower,4)
                bow = wrist
        else:
            if f>=4:
                bow = V([(.235,.78,1.19),(.062,.93,1.01),(-.11,1.03,.759),
                         (-.28,1.11,.44),(-.43,1.16,.052),(-.48,1.17,.115),
                         (-.5,1.17,.046),(-.5,1.17,.035)][f-4])
            pitch = rot('Y',[0,7,17,28,40,46,38,24,14,10,14,14][f])
            R = rot('Z',[0,23,51,78,102,126,148,168,183,191,195,196][f]) @ rot('X',[0,0,0,0,-4,-10,-16,-24,-32,-25,-35,-39][f]) @ pitch
            move(rest+grip,bow,R)
            v[:,2] += max(0,.003-v[:,2].min())
        # Compress the underside of cloth and fur against the ground.
        if name in ('tunic','leg','arm'):
            below = v[:,2] < .09
            lo = v[:,2].min()
            if lo < .002:
                v[below,2] = .002+.088*(v[below,2]-lo)/(.09-lo)
        v[:,2] = np.maximum(.002,v[:,2])
        out.append((name,v,faces,col))
    return out


def draw(step):
    from common import reset, short_shadows, bpy, Matrix, METER, ground, camera, render, mesh_object
    from rifleman import cloth_material,coloured_mesh
    DES = g.DES
    sc=reset()
    short_shadows()
    im=bpy.data.images.load(DES+'turnaround.png')
    tex=np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    tex=tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    g.tex=tex
    mat=cloth_material('linen',.86)
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.06
    # Diffuse return of light from weathered cloth and hide in the folds.
    nt=mat.node_tree
    bsdf=nt.nodes['Principled BSDF']
    pigment=next(n for n in nt.nodes if n.type=='ATTRIBUTE')
    nt.links.new(pigment.outputs['Color'],bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value=.55
    # Reduce hard direct reflections on the powdery surfaces.
    mix=next(n for n in nt.nodes if n.type=='VECT_MATH')
    attenuate=nt.nodes.new('ShaderNodeVectorMath')
    attenuate.operation='SCALE'
    attenuate.inputs['Scale'].default_value=.67
    nt.links.new(mix.outputs[0],attenuate.inputs[0])
    nt.links.new(attenuate.outputs[0],bsdf.inputs['Base Color'])
    preview=step=='preview'
    parts = g.model('idle',0)
    dirs = (1,3,5,7) if preview else range(8)
    for f in range(12):
        pose = fall(parts,f)
        objects = []
        for row,d in enumerate(dirs):
            pos = ground(f*W+AX,row*H+AY)
            world = Matrix.Translation(pos)@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(.835*METER,4)
            if not row:
                objects = [coloured_mesh(name,v,faces,rgb,mat,world) for name,v,faces,rgb in pose]
            else:
                for ob in objects:
                    copy = ob.copy()
                    sc.collection.objects.link(copy)
                    copy.matrix_world = world
    mesh_object('sand',[(-20,-100,0),(100,-100,0),(100,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,12*W,len(dirs)*H,4)
    render(sc,'berserker_fall_'+step+'.png',4 if preview else 24,transparent=True)
    if preview:
        board(cells(step),BASE+'preview.jpg',1)


def cells(name):
    a = load(BASE+name+'.png')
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
            strip.append(tile[8:-4,4:-4])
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
    pack = unpack('berserker_death')
    assert len(pack)==96
    living = unpack('berserker')
    src = g.L
    table = src.tab('MOBD')[5]+g.TABLES['idle'][0]
    rows,comparison = [],[]
    for d in range(8):
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_01%d%02d'%(d,f)).ljust(32,b'\0'):
                key = (key^b)*0x01000193 & 0xffffffff
            a,x,y = pack[key,32,1,0]
            y -= death_pack.LIFT
            b,green,r,alpha,mask = a.astype(float).transpose(2,0,1)
            blue = (alpha>242)&(b>r*1.6)&(b>green*1.2)&(b>40)
            # load() measures colour before vividness and contrast. Pale
            # folds have partial coverage, saturated cloth has strong coverage.
            deep = blue & (b>r*2.2)
            assert deep.sum()>100 and (mask[deep]>128).all()
            assert (mask[blue]>0).all()
            assert not ((mask>128)&(alpha>242)&(b<r)).any()
            assert -AX*4+4<=x and x+a.shape[1]<=4*(W-AX)-4
            assert -AY*4+8<=y and y+a.shape[0]<=4*(H-AY)-4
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
    board(rows,g.K.R+'art/design/berserker/death.jpg',3)
    print('Verified 96 frames, anchors, bounds and team masks.')


if __name__ == '__main__':
    if STEP in ('preview','render'):
        draw(STEP)
    elif STEP=='pack':
        death_pack.save('berserker',1,cells('render'))
    elif STEP=='check':
        check()
