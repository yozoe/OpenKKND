"""Rioter, unit 7. Queue preview, render and pack in Blender, then check with NumPy or Blender."""
import os, sys, math, struct, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import death_pack as dp
import kknd_assets as K

step = sys.argv[-1]
if step != 'check':
    import rioter as u
    import soldier
    from common import Matrix, Vector as V, METER, reset, short_shadows, ground, mesh_object, camera, render

prefix = K.R+'art/prototype/out/rioter_death_'
W,H,A,B = 46,46,23,25
idle = (0,1,2,3,4,4,6,1)


def X(a): return Matrix.Rotation(math.radians(a),3,'X')
def Y(a): return Matrix.Rotation(math.radians(a),3,'Y')
def Z(a): return Matrix.Rotation(math.radians(a),3,'Z')


def capture():
    # Collect the original coloured sections once, before the world transform.
    # The two flame lofts are separate from the wick and glass.
    pieces=[]
    mesh,limb=u.coloured_mesh,u.limb
    try:
        u.coloured_mesh=lambda name,v,f,c,m,w: pieces.append((name,v,f.copy(),c,m))
        u.limb=lambda *args: None
        u.model('idle',0,0,V())
    finally:
        u.coloured_mesh,u.limb=mesh,limb
    return pieces


# Pelvis translation in the takeoff frame, turn, back arch, bank, pelvic pitch,
# neck extension relative to the spine and turn of the face.
motion=[
    (0,0,.953,0,-9.167,0,0,27.5,0),
    (0,.018,.955,2,10,-4,2,-8,0),
    (0,.052,.894,7,16,-8,6,9,-4),
    (-.01,.082,.825,16,19,-11,10,22,-8),
    (-.025,.097,.805,32,26,-16,16,23,-12),
    (-.048,.098,.764,50,36,-20,23,19,-15),
    (-.073,.093,.65,67,49,-23,35,12,-18),
    (-.096,.084,.461,81,69,-19,54,1,-22),
    (-.11,.073,.168,89,96,-5,79,9,-27),
    (-.11,.073,.155,90,88,-2,87,16,-34),
    (-.11,.073,.137,90,91,0,90,21,-40),
    (-.11,.073,.137,90,91,0,90,26,-41)]


def move(points,a,b,R):
    points[:]=(points-np.array(a))@np.array(R).T+np.array(b)


def link(points,a,b,c,d):
    v,w=b-a,d-c
    axis=np.array(v.normalized())
    R=np.array(v.rotation_difference(w).to_matrix())
    points[:]=(points-np.array(a))@(R@(np.eye(3)+(w.length/v.length-1)*np.outer(axis,axis))).T+np.array(c)


def legs(f,s,hip,root,yaw):
    if f<=3:
        ankle=Z(-yaw)@(V((s*.194,s*.028,.10))-root)
        knee,_=u.ik(hip,ankle,.443,.443,V((s*.17,-1,0)))
        return knee,ankle,Z(-yaw+s*6.303)
    # Thigh and calf directions in the turning frame. The heels trail the
    # shoulders through impact, then the knees drop together to the right.
    i=int(s>0)
    a,b,pitch,roll=[
        [((-.15,-.2,-.36),(.02,.18,-.4),12,0),
         ((.07,-.24,-.36),(.11,.24,-.36),15,0)],
        [((-.16,-.27,-.31),(.02,.24,-.37),14,0),
         ((.09,-.33,-.28),(.13,.22,-.35),18,0)],
        [((-.09,-.37,-.21),(-.05,.18,-.4),6,7),
         ((.17,-.39,-.13),(.08,.16,-.4),4,14)],
        [((.016,-.44,-.028),(-.09,-.11,-.39),-18,25),
         ((.25,-.35,.01),(-.01,-.09,-.41),-22,33)],
        [((.11,-.39,.18),(-.16,-.31,-.21),-60,43),
         ((.29,-.31,.13),(-.11,-.32,-.19),-62,55)],
        [((.19,-.38,.12),(-.19,-.36,-.18),-74,59),
         ((.33,-.29,.012),(-.15,-.4,-.084),-82,77)],
        [((.25,-.36,.032),(-.256,-.34,-.12),-83,76),
         ((.36,-.26,.0),(-.199,-.39,-.063),-85,84)]
    ][min(6,f-4)][i]
    knee=hip+V(a).normalized()*.443
    ankle=knee+V(b).normalized()*.443
    if f<8:
        # Raise the toes clear of the ground after push-off, retaining
        # both bone lengths and the forward bend of the knee.
        ankle.z=(.167,.235,.253,.225)[f-4]-root.z
        knee,ankle=u.ik(hip,ankle,.443,.443,knee-(hip+ankle)*.5)
    return knee,ankle,Y(roll)@X(pitch)@Z(s*6)


def arms(f,s,sh,el,hand):
    if f==0: return el-V((0,0,.953)),hand-V((0,0,.953))
    # Upper arm and forearm swing independently. The free palm folds
    # behind the waist while the throwing arm opens out.
    a,b=[
        [((-.19,.06,-.33),(-.12,-.23,-.29)),((.19,.04,-.29),(.1,-.2,-.27))],
        [((-.27,.035,-.28),(-.12,-.29,-.22)),((.22,.04,-.26),(.08,-.21,-.26))],
        [((-.31,-.03,-.22),(-.11,-.33,-.16)),((.27,.01,-.23),(.02,-.23,-.26))],
        [((-.35,-.09,-.14),(-.10,-.35,-.12)),((.31,-.03,-.16),(-.05,-.25,-.24))],
        [((-.37,-.1,-.07),(-.17,-.32,-.12)),((.32,-.08,-.13),(-.14,-.2,-.25))],
        [((-.36,-.13,-.05),(-.26,-.24,-.14)),((.3,-.12,-.14),(-.23,-.1,-.24))],
        [((-.36,-.12,.04),(-.32,-.14,-.15)),((.28,-.16,-.14),(-.3,.01,-.18))],
        [((-.37,-.09,.065),(-.37,-.05,-.08)),((.24,-.22,-.076),(-.34,.06,-.02))],
        [((-.37,-.11,-.025),(-.37,-.03,-.09)),((.24,-.24,-.095),(-.34,.06,-.02))],
        [((-.36,-.135,-.063),(-.38,.015,.006)),((.24,-.24,-.073),(-.34,.06,-.006))],
        [((-.36,-.135,-.063),(-.38,.025,-.005)),((.24,-.24,-.073),(-.34,.06,-.006))]
    ][f-1][int(s>0)]
    length=.386 if s<0 else .351
    elbow=sh+V(a).normalized()*length
    return elbow,elbow+V(b).normalized()*length


def fall(pieces,f,world):
    x,y,z,yaw,arch,bank,pitch,nod,look=motion[f]
    root=V((x,y,z))
    C=Y(bank)@X(-arch)
    P=X(-pitch)
    rest=V((0,0,.953))
    R=u.rot(.16)
    neck=V((0,-.037,.55))
    H=C@X(-nod)@Z(look)
    N=C@neck
    n=len(soldier._unit()[0])
    ring=33*40
    flask=0
    objects=[]
    for name,verts,faces,colors,mat in pieces:
        v=verts.copy()
        if name in ('Chest','Braces'):
            move(v,rest,V(),C@R.transposed())
        elif name.startswith('Head'):
            move(v,rest+R@neck,N,H@u.rot(.32))
        elif name=='Rope belt':
            move(v,rest,V(),P)
        elif name=='Netted flask':
            s,j=[(-1,-.087),(-1,.08),(1,-.043)][flask]
            offset=V((s*.26,j,-.184))
            t=(0,0,0,0,.03,.09,.2,.45,.87,1,1,1)[f]
            target=V(([-.237,-.373,.294][flask],[-.183,-.112,-.161][flask],.066-z))
            move(v,rest+offset,(P@offset).lerp(target,t),Z(s*12*t)@X(-pitch)@Y(s*11*t))
            flask+=1
        elif name in ('Grip','Arm and hand'):
            s=-1 if name=='Grip' else 1
            sh0=V((s*.185,0,.456-.023*s))
            old=rest+R@sh0
            sh=C@sh0
            length=.386 if s<0 else .351
            el,hand=u.ik(old,old+V((s*.248,-.124,-2*length+.067)),length,length,V((s*.8,1,-.45)))
            e,h=arms(f,s,sh,el,hand)
            move(v[:n],old,sh,C@R.transposed())
            link(v[n:n+ring],old,el,sh,e)
            k=3*n+2*ring
            link(v[n+ring:k],el,hand,e,h)
            palm=(hand-el).rotation_difference(h-e).to_matrix()
            if s<0 and f>=4:
                # Uncurl the four fingertips against the palm after release.
                v[k+n:k+5*n]+=np.array((.015,.052,-.019))
                v[k+5*n:]+=np.array((-.008,.023,0))
            move(v[k:],hand,h,palm)
        elif name=='Held bottle':
            grip=hand+V((-.015,-.055,0))
            pos=h+palm@(grip-hand)
            if f>=4:
                bx,by,bz,spin,tilt=[
                    (-.637,-.52,.862,37,-54),(-.651,-.632,.868,45,-59),
                    (-.665,-.744,.791,53,-66),(-.679,-.856,.634,61,-74),
                    (-.693,-.968,.392,69,-82),(-.707,-1.08,.061,77,-90),
                    (-.71,-1.11,.081,81,-86),(-.711,-1.125,.059,84,-90)][f-4]
                pos=Z(-yaw)@(V((bx,by,bz))-root)
                palm=Z(spin-yaw)@Y(tilt)@(u.rot(-.42,'Y')@u.rot(.35)).transposed()
            move(v,grip,pos,palm)
        elif name=='Leg':
            origin=rest+V((s*.101,0,0))
            foot=V((s*.194,s*.028,.1))
            knee,_=u.ik(origin,foot,.443,.443,V((s*.17,-1,0)))
            hip=P@(origin-rest)
            kn,an,F=legs(f,s,hip,root,yaw)
            k=ring+(4*24 if s<0 else n)
            link(v[:k],origin,knee,hip,kn)
            link(v[k:-7*n],knee,foot,kn,an)
            move(v[-7*n:],foot,an,F@u.rot(-s*.11,'Z'))
            if f>=9:
                # Roll onto the outside edge of the foot, taking the calf with it.
                lift=.002-z-v[-7*n:,2].min()
                v[-7*n:,2]+=lift
                v[k:k+ring,2]+=np.repeat(np.linspace(0,lift,33),40)
        else:
            raise ValueError(name)
        if step=="preview": print(f,name,round(v[:,2].min()+z,3),flush=True)
        v[:,2]=np.maximum(v[:,2],.001-z)
        objects.append(u.coloured_mesh(name,v,faces,colors,mat,world))
    return objects


def draw(preview):
    sc=reset()
    short_shadows()
    u.tex=u.texture()
    pieces=capture()
    dirs=[1,3,5,7] if preview else range(8)
    poses=[]
    for row,d in enumerate(dirs):
        for f in range(12):
            pos=ground(f*W+A,row*H+B)
            delta=((d-idle[d]+4)%8-4)*45
            correction=delta*(1,1,1,1,.88,.68,.43,.21,.06,0,0,0)[f]
            x,y,z,yaw=motion[f][:4]
            world=(Matrix.Translation(pos)@Z(180-d*45+correction).to_4x4()@
                   Matrix.Scale(.79*METER,4)@Matrix.Translation((x,y,z))@Z(yaw).to_4x4())
            if not row:
                poses.append(fall(pieces,f,world))
            else:
                for original in poses[f]:
                    ob=original.copy()
                    ob.matrix_world=world
                    sc.collection.objects.link(ob)
    w,h=12*W,len(dirs)*H
    mesh_object('sand',[(-20,-80,0),(90,-80,0),(90,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(prefix+step+'.png'),6 if preview else 24,transparent=True)
    if preview:
        board(sheet(step,4),'review')


def sheet(name,n):
    px=u.load(prefix+name+'.png')
    return [[(px[d*H*4:(d+1)*H*4,f*W*4:(f+1)*W*4],-4*A,-4*B)
             for f in range(12)] for d in range(n)]


def board(rows,name,scale=1):
    b=np.full((len(rows)*H*4,len(rows[0])*W*4,3),(191,161,119),np.uint8)
    for d,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            x+=(f*W+A)*4
            y+=(d*H+B)*4
            h,w=px.shape[:2]
            b[y:y+h,x:x+w]=np.clip(px[:,:,2::-1]+(1-px[:,:,3:4]/255)*[191,161,119],0,255)
    b=b.repeat(scale,0).repeat(scale,1)
    K.png(prefix+name+'.png',b.shape[1],b.shape[0],b.tobytes())


if step in ('render','preview'): draw(step=='preview')
if step=='pack': dp.save('rioter',7,sheet('render',8))


def read(name):
    data=open(dp.HD+name+'.hds','rb').read()
    magic,ver,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale)==(b'KHDS',1,4)
    result={}
    for j in range(count):
        key,w,h,m,x,y,a,b,o=struct.unpack_from('<4I4iI',data,20+j*36)
        px=np.empty((b,a,5),np.uint8)
        px[:,:,:4]=np.frombuffer(data,np.uint8,a*b*4,o).reshape(b,a,4)
        px[:,:,4]=np.frombuffer(data,np.uint8,a*b,o+a*b*4).reshape(b,a)
        result[key,w,h,m]=px,x,y
    return result


def check():
    live=read('rioter')
    packed=read('rioter_death')
    assert len(packed)==96
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    mob=level.tab('MOBD')[0x3a]
    rows,red,pairs,coverage=[],[],[],[]
    for d in range(8):
        frame=level.u(level.u(mob+1472+8*d)+4)
        ox,oy=struct.unpack_from('<ii',level.d,frame)
        im=level.u(frame+12)
        w,h,key=K.raw_hash(level,im)
        ref,x0,y0=live[key,w,h,level.u(im+4)&1]
        row,other=[],[]
        for f in range(12):
            key=0x811C9DC5
            for byte in (b'#die_07%d%02d'%(d,f)).ljust(32,b'\0'):
                key=(key^byte)*0x01000193 & 0xffffffff
            px,x,y=packed[key,32,1,0]
            y-=dp.LIFT
            h,w=px.shape[:2]
            assert -4*A<x<4*(W-A)-w and -4*B<y<4*(H-B)-h
            row.append((px,x,y))
            mask=px[:,:,4]>127
            coverage.append(mask[px[:,:,3]>242].mean())
            recolor=px.copy()
            recolor[mask,:3]=px[mask,2::-1]
            other.append((recolor,x,y))
        pairs.append([(ref,x0-4*ox,y0-4*oy),row[0]])
        print('idle crop delta',d,row[0][1]-x0+4*ox,row[0][2]-y0+4*oy,
              'end centre',round((x+w/2)/4,2),round((y+h/2)/4,2))
        assert math.hypot(x+w/2,y+h/2)<=32
        rows.append(row)
        red.append(other)
    print('team coverage',min(coverage),max(coverage))
    assert min(coverage)>.12
    board(pairs,'idle')
    board(red,'red')
    board(rows,'sequence')
    for f in range(12):
        board([[row[f] for row in rows]],'time%02d'%f)
    board(rows,'large',3)
    dest=K.R+'art/design/rioter/death'
    if os.path.exists(dest+'.jpg'):
        i=1
        while os.path.exists(dest+'-v%d.jpg'%i): i+=1
        os.rename(dest+'.jpg',dest+'-v%d.jpg'%i)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    prefix+'large.png','--out',dest+'.jpg'],check=True)


if step=='check': check()
