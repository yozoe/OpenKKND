"""Shotgunner, MOBD 0x44. Run preview, render and pack via the Blender queue, check with Python."""
import os, sys, math, struct, subprocess
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import death_pack as dp
import kknd_assets as K

step = sys.argv[-1]
if step != 'check':
    import shotgunner as u
    from common import Matrix, Vector as V, METER, reset, short_shadows, ground, mesh_object, camera, render
    r = u.rig

prefix = K.R+'art/prototype/out/shotgunner_death_'
W,H,A,B = 52,48,26,26
idle = (0,2,2,2,4,6,6,6)


def X(a): return Matrix.Rotation(math.radians(a),3,'X')
def Y(a): return Matrix.Rotation(math.radians(a),3,'Y')
def Z(a): return Matrix.Rotation(math.radians(a),3,'Z')


# Pelvis, heading, side bend, forward bend, opening the chest, chin, look.
motion = [
    (0,.035,.91, 0,-2,-10,0, 16,0),
    (0,.024,.847, 0,1,5,0, 31,0),
    (0,-.035,.708, 0,0,21,0, 23,-4),
    (0,-.16,.495, 0,-3,24,1, 16,-5),
    (-.02,-.156,.318, 0,-7,16,4, 24,-7),
    (-.091,-.189,.304, -4,-23,9,17, 25,-12),
    (-.195,-.224,.264, -12,-54,4,48, 23,-16),
    (-.266,-.237,.18, -24,-94,0,83, -14,-24),
    (-.26,-.232,.184, -24,-87,0,89, 4,-31),
    (-.26,-.232,.18, -24,-91,0,85, -10,-41),
    (-.26,-.232,.18, -24,-91,0,85, -13,-43),
]


def weapon(f):
    # Pivot on the muzzle for one beat. Roll onto the side of the fore-end.
    x,y,z,az,down,roll = [
        (-.15,-.18,1.27,39,43,0),(-.15,-.28,1.16,40,52,0),
        (-.15,-.405,.936,33,65,0),(-.134,-.55,.706,26,76,0),
        (-.098,-.63,.688,19,81,0),(-.09,-.698,.568,13,56,20),
        (-.083,-.834,.318,8,23,55),(-.091,-.923,.091,6,3,84),
        (-.10,-.953,.085,6,0,90),(-.10,-.953,.08,6,0,90),
        (-.10,-.953,.08,6,0,90)][f-1]
    d=Z(-az) @ V((math.cos(math.radians(down)),0,-math.sin(math.radians(down))))
    side=d.cross(V((0,-.55,.85))).normalized()
    G=Matrix((side,d,side.cross(d))).transposed() @ Y(roll)
    return V((x,y,z)), G


def gun_mesh(f,grip,G,world,palms):
    v,faces,colors=[],[],[]
    finger_start=None
    for j,(shape,p,h,col) in enumerate(u.shotgun()):
        # The two groups of seven grip details belong to the fingers.
        fingers=f>=5 and 20<=j<34
        if shape=='tube':
            verts=[(h[0]*math.cos(a),y*h[1],h[0]*math.sin(a))
                   for y in (-1,1) for a in np.arange(14)*math.tau/14]
            ff=r.grid_faces(2,14)
        else:
            verts=[(x*h[0],y*h[1],z*h[2]) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
            ff=((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))
        k=len(v)
        faces.extend(tuple(i+k for i in q) for q in ff)
        if fingers:
            if finger_start is None: finger_start=k
            hand,axis=palms[(j-20)//7]
            center=V((0,-.038 if j<27 else .281,-.032))
            v.extend(hand+axis@((V(p)+V(q)-center)*.69) for q in verts)
        else:
            v.extend(grip+G@((V(p)+V(q))*1.1) for q in verts)
        colors.extend([col]*len(verts))
    v=np.array(v)
    if finger_start is not None:
        fingers=v[finger_start:len(v)-15*28]
        fingers[:,2]=np.maximum(.002,fingers[:,2])
        gun=np.r_[0:finger_start,len(v)-15*28:len(v)]
        v[gun,2]-=v[gun,2].min()-.002
    elif f==4:
        v[:,2]-=v[:,2].min()-.002
    ob=r.coloured_mesh('gun',v,faces,np.array(colors),r.cloth_material('gunmetal',.42,.35),world,False)
    bevel=ob.modifiers.new('b','BEVEL')
    bevel.width,bevel.segments=.005,2


def leg(f,i,hip,adjust):
    s=2*i-1
    if f<=3:
        an=Z(adjust) @ V((s*.252,-s*.05,.118))
        return (*u.soldier.ik(hip,an,r.L_THIGH,r.L_SHIN,V((s*.12,-1,.1))),Z(adjust+s*5.73))
    # Knees touch first. Heels roll up, then separate as the hips roll over.
    kn,an,pitch,turn=[
        [((-.207,-.485,.25),(-.25,-.075,.202),67,-5),((.201,-.547,.3),(.25,-.15,.205),67,6)],
        [((-.204,-.506,.121),(-.248,-.099,.146),132,-5),((.184,-.528,.121),(.241,-.125,.136),135,6)],
        [((-.231,-.541,.12),(-.155,-.129,.123),144,1),((.132,-.56,.146),(.246,-.162,.122),145,-8)],
        [((-.236,-.601,.114),(.084,-.353,.108),139,-39),((.06,-.565,.216),(.369,-.297,.116),146,-46)],
        [((-.149,-.633,.114),(.241,-.566,.065),164,-68),((.047,-.491,.251),(.419,-.295,.079),159,-65)]
    ][min(f,7)-4][i]
    foot=Z(turn)@X(pitch)
    if f>=6:
        relaxed=Z(16+20*i)@Y(-74+7*i)@X(-10-6*i)
        foot=foot.to_quaternion().slerp(relaxed.to_quaternion(),(.32,.78,1)[min(f,8)-6]).to_matrix()
    return V(kn),V(an),foot


def fall(f,world,adjust):
    x,y,z,yaw,tilt,lean,twist,nod,look=motion[f-1]
    pel=V((x,y,z))
    C=Z(yaw)@Y(tilt)@X(lean)@Z(twist)
    P=Z(yaw)@Y(tilt*.82)@Z(twist*.43)
    neck=pel+C@(r.REST['neck']-r.PEL)
    bones={'chest':(C,r.PEL,pel),'pel':(P,r.PEL,pel),
           'head':(C@X(nod)@Z(look),r.REST['neck'],neck)}
    grip,G=weapon(f)
    palms=[]
    hand_v,hand_f,hand_c=[],[],[]
    sphere,faces=u.soldier._unit()

    def segment(name,a,b,start,end,ref,pole):
        origin=r.REST[a,i]
        axis=r.REST[b,i]-origin
        d=end-start
        R=r.frame(d,pole)@Matrix.Diagonal((1,d.length/axis.length,1))@r.frame(axis,ref).transposed()
        bones[name,i]=R,origin,start

    for i,s in enumerate((-1,1)):
        hip=pel+P@(r.REST['hip',i]-r.PEL)
        kn,an,foot=leg(f,i,hip,adjust)
        knee=kn-(hip+an)/2+V((s*.02,-.06,0))
        segment('thigh','hip','kn',hip,kn,V((0,-1,0)),knee)
        segment('shin','kn','an',kn,an,V((0,-1,0)),knee)
        bones['foot',i]=foot,r.REST['an',i],an
        sh=pel+C@(r.REST['sh',i]-r.PEL)
        hand=grip+G@(V(((0,-.012,-.028),(0,.27,.012))[i])*1.1)
        pole=C@V((s*.75,.25,-.65))
        if f>=5:
            local=[
                [(-.17,-.418,.32),(.13,-.459,.204)],
                [(-.37,-.381,.316),(.075,-.386,.198)],
                [(-.606,-.274,.423),(.019,-.353,.205)],
                [(-.72,-.164,.546),(-.041,-.34,.214)],
                [(-.776,-.112,.497),(-.04,-.314,.19)],
                [(-.812,-.074,.464),(-.045,-.31,.182)],
                [(-.812,-.074,.464),(-.045,-.31,.182)]][f-5][i]
            hand=pel+C@V(local)
            pole=C@V((s*.69,.11,-.87))
        el,wr=u.reach(sh,hand-(hand-sh).normalized()*.045,r.L_ARM,r.L_FORE,pole)
        if not i and f>=9:
            el.z-=(.012,.03,.034)[f-9]
        bend=el-(sh+wr)/2+pole*.02
        ref=V((s*.25,1,0))
        segment('arm','sh','el',sh,el,ref,bend)
        segment('fore','el','wr',el,wr,ref,bend)
        axis=r.frame(hand-wr,pole)
        palms.append((hand,axis))
        M=G if f<5 else axis
        for p,R,col in [(wr.lerp(hand,.75),M@Matrix.Diagonal((.046,.050,.046)),r.GLOVE),
                        (wr.lerp(hand,.25),axis@Matrix.Diagonal((.041,.055,.041)),r.GLOVE),
                        (hand+M@V((s*.012,.018,.012)),M@Matrix.Diagonal((.044,.036,.026)),r.SKIN)]:
            k=len(hand_v)
            hand_f.extend(tuple(k+j for j in q) for q in faces)
            hand_v.extend(np.array(sphere)@np.array(R).T+np.array(p))
            hand_c.extend([col]*len(sphere))
    gun_mesh(f,grip,G,world,palms)
    body=r.body()
    v=np.zeros_like(body.V)
    for name,idx,w in body.w:
        rot,a,b=bones[name]
        v[idx]+=((body.V[idx]-np.array(a))@np.array(rot).T+np.array(b))*w[:,None]
    # Let the back of the skull settle into the scarf, with a small rebound.
    if f>=8:
        skull=np.concatenate([idx for name,idx,w in body.w if name=='head'])
        v[skull,2]+=np.clip((.004,.05,.008,.003)[f-8]-v[skull,2].min(),-.095,.045)
    # Compress the soft cloth at ground contact.
    v[:,2]=np.maximum(.002,v[:,2])
    r.coloured_mesh('body',v,body.f,r.linear(body.C),r.cloth_material('drawn',.78),world)
    hand_v=np.array(hand_v)
    hand_v[:,2]=np.maximum(.002,hand_v[:,2])
    r.coloured_mesh('hands',hand_v,hand_f,np.array(hand_c),r.cloth_material('hands',.6),world)


def draw(preview):
    sc=reset()
    short_shadows()
    u.texture()
    r._B[:]=[u.Raider()]
    r.gun_parts,r.base_pose=u.shotgun,u.pose
    dirs=[1,3,5,7] if preview else range(8)
    scale=METER*.798
    for row,d in enumerate(dirs):
        for f in range(12):
            pos=ground(f*W+A,row*H+B+2)
            delta=(d-idle[d])*45
            correction=delta*(1,.84,.5,.17,0,0,0,0,0,0,0,0)[f]
            angle=180-d*45+correction
            if not f:
                r.soldier('idle',0,math.radians(angle),pos,scale=scale)
            else:
                world=Matrix.Translation(pos)@Z(angle).to_4x4()@Matrix.Scale(scale,4)
                fall(f,world,delta-correction)
    w,h=12*W,len(dirs)*H
    mesh_object('sand',[(-20,-80,0),(90,-80,0),(90,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(prefix+step+'.png'),6 if preview else 28,transparent=True)
    if preview:
        board(sheet(step,4),'review')


def sheet(name,n):
    px=u.load(prefix+name+'.png',blue=1.45)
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
if step=='pack': dp.save('shotgunner',5,sheet('render',8))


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
    live=read('shotgunner')
    packed=read('shotgunner_death')
    assert len(packed)==96
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    mob=level.tab('MOBD')[0x44]
    rows,red,pairs,coverage=[],[],[],[]
    for d in range(8):
        frame=level.u(level.u(mob+1408+8*d)+4)
        ox,oy=struct.unpack_from('<ii',level.d,frame)
        im=level.u(frame+12)
        w,h,key=K.raw_hash(level,im)
        ref,x0,y0=live[key,w,h,level.u(im+4)&1]
        row,other=[],[]
        for f in range(12):
            key=0x811C9DC5
            for byte in (b'#die_05%d%02d'%(d,f)).ljust(32,b'\0'):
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
    dest=K.R+'art/design/shotgunner/death'
    if os.path.exists(dest+'.jpg'):
        i=1
        while os.path.exists(dest+'-v%d.jpg'%i): i+=1
        os.rename(dest+'.jpg',dest+'-v%d.jpg'%i)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    prefix+'large.png','--out',dest+'.jpg'],check=True)


if step=='check': check()
