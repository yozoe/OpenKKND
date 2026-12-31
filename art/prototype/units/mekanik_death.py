"""Mekanik, belly hit and seated collapse. Queue preview, render, pack, check."""
import math
import os
import struct
import subprocess
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mekanik as u
import death_pack as dp
from common import Vector as V, Matrix, METER, reset, short_shadows, bpy, ground, camera, render, mesh_object
from rifleman import cloth_material, coloured_mesh
from soldier import ik
from hdpack import load

OUT = u.OUT+'death_'
W,H,A,B = 52,52,26,29
Z = V((0,0,1))
P = V((0,0,.937))
C = Matrix.Rotation(.20,3,'X')


def rot(axis, degrees):
    return Matrix.Rotation(math.radians(degrees),3,axis)


def body(x,r,y=0):
    return P+C@V((x/414,y/414,(378-r)/414))


def sections(faces):
    # Each tube in model() ends with a pair of polygon caps.
    return [max(face)+1 for face in faces if len(face)>4][1::2]


def pose(parts,f,plant=0):
    if not f:
        return parts
    # Seat travel, height, spine, cant, head pitch relative to torso, glance.
    y,h,pitch,lean,nod,turn = [
        (0,.937,11,0,-32,0),
        (.012,.922,24,-3,-39,0),
        (.06,.844,37,-6,-21,-4),
        (.137,.709,44,-8,0,-9),
        (.223,.525,40,-6,12,-10),
        (.293,.306,24,-4,21,-7),
        (.32,.158,-5,1,31,-4),
        (.32,.15,-37,5,33,4),
        (.32,.148,-90,9,9,15),
        (.32,.15,-84,10,5,29),
        (.32,.148,-89,11,2,41),
        (.32,.148,-90,11,2,46)][f]
    pel=V((.002*min(f,6),y,h))
    chest=rot('Z',-lean)@rot('X',pitch)
    delta=chest@C.transposed()
    neck=body(0,116,-23)
    newneck=pel+delta@(neck-P)
    head=chest@rot('X',nod)@rot('Z',turn)
    hd=head@Matrix.Rotation(.36,3,'X')
    result=[]
    for index,(name,v,faces,rgb,cuts) in enumerate(parts):
        q=v.copy()
        def span(i,j=None):
            return slice(0 if i==0 else cuts[i-1],cuts[j-1] if j else None)
        def move(section,a,b,R):
            q[section]=(v[section]-np.array(a))@np.array(R).T+np.array(b)
        def bone(section,a,b,c,d):
            move(section,a,c,(b-a).rotation_difference(d-c).to_matrix())
        whole=slice(None)
        if index==0:
            move(whole,P,pel,delta)
            # A loose spanner slips out of the right loop.
            if f>=4:
                point=V([(.31,-.058,.43),(.405,-.088,.26),(.466,-.13,.054),
                         (.485,-.15,.042),(.494,-.16,.02)][min(f-4,4)])
                R=rot('Z',12*(f-3) if f<8 else 60)@rot('X',[-25,-54,-70,-76,-72][min(f-4,4)])
                move(span(len(cuts)-5),body(59,410,-99),point,R@C.transposed())
        elif index in (1,2):
            move(whole,neck,newneck,hd)
            if f>=8:
                q[:,2]-=[.067,.048,.058,.058][f-8]
            if index==1:
                move(span(len(cuts)-3),P,pel,delta)
                bone(span(0,1),body(0,159),neck+Z*.089,pel+delta@(body(0,159)-P),newneck+head@Z*.089)
            else:
                slip=[0,0,0,.004,.008,.014,.022,.024,.041,.052,.054,.054][f]
                pivot=newneck+head@V((0,-.043,.17))
                q[:]=(q-np.array(pivot))@np.array(head@rot('X',slip*178)@head.transposed()).T+np.array(pivot-head@Z*slip)
        elif index in (3,4):
            s=-1 if index==3 else 1
            a=P+V((s*.099,0,0))
            b=V((s*.166,-s*.041,.091))
            k,_=ik(a,b,.437,.438,V((s*.14,-1,.06)))
            hip=pel+a-P
            t=[0,0,0,0,0,.045,.26,.59,.91,1,1,1][f]
            foot=rot('Z',s*(math.degrees(.18)+26*t))@rot('X',-79*t)
            lock=rot("Z",plant)
            foot=lock@foot
            ankle=(lock@b).lerp(V((-s*.115,-.506 if s<0 else -.523,.211 if s<0 else .082)),t)
            knee,ankle=ik(hip,ankle,.437,.438,V((s*(.14+.55*t),-1+t,.06+1.3*t)))
            n=5 if s<0 else 2
            bone(span(0,1),a,k,hip,knee)
            bone(span(1,2),k,b,knee,ankle)
            if s<0:
                bone(span(2,5),a,k,hip,knee)
            shoe=span(n,n+4)
            move(shoe,b,ankle,foot@Matrix.Rotation(-s*.18,3,'Z'))
            q[shoe,2]+=(.002-q[shoe,2].min())*(1-t if s<0 else 1)
            # Blend the panel roots from the belt to the rotating thighs.
            cloth=span(n+4)
            bone(cloth,a,k,hip,knee)
            weight=np.clip((v[cloth,2:3]-.78)*6,0,1)
            belt=(v[cloth]-np.array(P))@np.array(delta).T+np.array(pel)
            q[cloth]+=(belt-q[cloth])*weight
        elif index in (5,7):
            s=-1 if index==5 else 1
            a=body(s*76,145 if s<0 else 169)
            b=body(-147,136,-92) if s<0 else body(99,333,-55)
            pole=V((-.14,-.13,-1) if s<0 else (1,.62,-.31))
            e,_=ik(a,b,.311,.316,pole)
            shoulder=pel+delta@(a-P)
            t=([0,.055,.27,.56,.84,1,1,1,1,1,1,1] if s<0 else
               [0,.23,.65,.93,1,1,1,1,1,1,1,1])[f]
            folded=V((s*(.045+.023*max(0,f-8)/3),-.211,.276 if s<0 else .158))
            settle=[0]*8+[.9,.76,.98,1]
            if s>0:
                folded+=V((.078,.054,.008))*settle[f]
            hand=pel+chest@((C.transposed()@(b-P)).lerp(folded,t))
            elbow,_=ik(shoulder,hand,.311,.316,delta@pole.lerp(V((s,.55+(.95 if s>0 else .42)*settle[f],-.56)),t))
            bone(span(0,1),a,e,shoulder,elbow)
            bone(span(1),e,b,elbow,hand)
            if s>0:
                bone(span(3,4),a,e,shoulder,elbow)
            else:
                grip=hand
        else:
            start=body(-147,136,-92)
            if f<3:
                move(whole,start,grip,delta@rot('X',-f*8))
            else:
                point=V([(-.36,-.425,1.035),(-.41,-.346,.814),(-.46,-.261,.51),
                         (-.49,-.187,.085),(-.50,-.147,.11),(-.51,-.13,.076)][min(f-3,5)])
                axis=C@V((-.09,.75,1)).normalized()
                cross=axis.cross(C@V((.885,-.46,.2))).normalized()
                basis=Matrix((axis,cross.cross(axis),cross))
                R=rot('Z',-min(75,9*f+6))@rot('Y',[-65,-45,-23,-8,-12,-6][min(5,f-3)])@basis
                move(whole,start,point,R)
        if index==0:
            # During the crunch the belt follows the pelvis before the ribs.
            bend=rot('X',[0,-6,-14,-21,-21,-14,-6,4,0,0,0,0][f])
            bound=span(0,len(cuts)-(5 if f>=4 else 0))
            w=np.clip((1.23-v[bound,2:3])/.29,0,1)
            q[bound]+=w*((q[bound]-np.array(pel))@np.array(bend).T+np.array(pel)-q[bound])
        if f>=8 and not plant:
            print(f,name,round(q[:,2].min(),3),sum(q[:,2]<0),flush=True)
        q[:,2]=np.maximum(.002,q[:,2])
        result.append((name,q,faces,rgb,cuts))
    return result


def draw(preview):
    sc=reset()
    short_shadows()
    im=bpy.data.images.load(u.DES+'turnaround.png')
    tex=np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    tex=tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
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
    u.tex=tex
    parts=[(*part,sections(part[2])) for part in u.model('idle',-1)]
    dirs=[1,3,5,7] if preview else range(8)
    for f in range(12):
        cache={}
        for row,d in enumerate(dirs):
            offset=(d-(0,0,2,4,4,4,6,8)[d])*45
            easing=[1,.88,.62,.31,.09,0,0,0,0,0,0,0][f]
            angle=180-d*45+offset*easing
            # Undo the idle heading blend at the soles until they lift.
            plant=offset*(1-easing)*[1,1,1,1,1,.68,.31,0,0,0,0,0][f]
            pos=ground(f*W+A,row*H+B+3.5)
            world=Matrix.Translation(pos)@rot('Z',angle).to_4x4()@Matrix.Scale(.87*METER,4)
            if plant not in cache:
                posed=pose(parts,f,plant)
                cache[plant]=[coloured_mesh(name,v,faces,rgb,mat,world) for name,v,faces,rgb,_ in posed]
            else:
                for obj in cache[plant]:
                    instance=obj.copy()
                    instance.matrix_world=world
                    sc.collection.objects.link(instance)
    mesh_object('sand',[(-20,-100,0),(100,-100,0),(100,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,12*W,len(dirs)*H,4)
    step='preview' if preview else 'render'
    render(sc,'mekanik_death_'+step+'.png',5 if preview else 24,transparent=True)
    if preview:
        board(sheet(step,4),'review')


def sheet(step,n):
    px=load(OUT+step+'.png')
    return [[(px[d*4*H:(d+1)*4*H,f*4*W:(f+1)*4*W],-4*A,-4*B)
             for f in range(12)] for d in range(n)]


def board(rows,name,scale=1):
    arr=np.full((len(rows)*H*4,len(rows[0])*W*4,3),u.palette[0],np.uint8)
    for d,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            x+=(f*W+A)*4
            y+=(d*H+B)*4
            h,w=px.shape[:2]
            arr[y:y+h,x:x+w]=np.clip(px[:,:,2::-1]+u.palette[0]*(1-px[:,:,3:4]/255),0,255)
    arr=arr.repeat(scale,0).repeat(scale,1)
    u.K.png(OUT+name+'.png',arr.shape[1],len(arr),arr.tobytes())


def readpack(name):
    data=open(dp.HD+name+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    if name.endswith('_death'):
        assert team==dp.TEAM
    entries={}
    for i in range(count):
        *key,x,y,w,h,o=struct.unpack_from('<4I4iI',data,20+36*i)
        raw=np.frombuffer(data,np.uint8,w*h*5,o)
        px=np.empty((h,w,5),np.uint8)
        px[:,:,:4]=raw[:w*h*4].reshape(h,w,4)
        px[:,:,4]=raw[w*h*4:].reshape(h,w)
        entries[tuple(key)]=(px,x,y)
    assert len(entries)==count
    return entries


def check():
    live=readpack('mekanik')
    packed=list(readpack('mekanik_death').values())
    assert len(packed)==96
    rows,pairs,red,coverage=[],[],[],[]
    for d in range(8):
        row=[]
        masks=[]
        for f in range(12):
            px,x,y=packed[12*d+f]
            y-=dp.LIFT
            assert -4*A<x<4*(W-A)-px.shape[1] and -4*B<y<4*(H-B)-len(px)
            row.append((px,x,y))
            team=px[:,:,4]>127
            solid=px[:,:,3]>240
            coverage.append(team[solid].mean())
            if f in (0,4,7,11):
                alt=px.copy()
                alt[team,:3]=px[team,2::-1]
                masks.append((alt,x,y))
        ox,oy,im=u.frames(960+d*8)[0]
        w,h,key=u.K.raw_hash(u.L,im)
        idle,x,y=live[key,w,h,u.L.u(im+4)&1]
        pairs.append([(idle,x-4*ox,y-4*oy),row[0]])
        rows.append(row)
        red.append(masks)
        px,x,y=row[-1]
        ys,xs=np.nonzero(px[:,:,3]>220)
        print(d,'end centre (original px)',(x+xs.mean())/4,(y+ys.mean())/4)
    print('team range',min(coverage),max(coverage))
    assert all(0 < fraction < 1 for fraction in coverage)
    board(pairs,'idle')
    board(red,'team')
    board(rows,'sequence')
    # Each strip holds all eight views at the same instant.
    for t in range(12):
        board([[row[t] for row in rows]],'time%02d'%t)
    board(rows,'board',3)
    path=u.DES+'death.jpg'
    if os.path.isfile(path):
        i=1
        while os.path.exists(u.DES+'death-v%d.jpg'%i):
            i+=1
        os.rename(path,u.DES+'death-v%d.jpg'%i)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    OUT+'board.png','--out',path],check=True)


if __name__=='__main__':
    step=sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        dp.save('mekanik',13,sheet('render',8))
    elif step=='check':
        check()
