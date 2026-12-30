"""Rifleman shoulder hit. Run preview, render, pack, check through the Blender queue."""
import os, sys, math, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rifleman_unit as u
from common import Matrix, Vector as V, reset, short_shadows, camera, ground, mesh_object, render, SE, PX, METER
import death_pack as dp

W,H,A,B = 52,48,26,26
PATH = u.OUTFILE+'death_'
def rot(axis, angle):
    return Matrix.Rotation(math.radians(angle),3,axis)

def X(a): return rot('X',a)
def Y(a): return rot('Y',a)
def Z(a): return rot('Z',a)

# In the frame of the final heading, +Y runs from the boots towards the head.
# pelvis, chest heading, extension, side bend, twist, pelvic heading, head pitch and turn
KEYS = [
    (0,0,.905,70,-3,0,0,70,-1,70),
    (0,.024,.9,44,10,0,0,66,-6,68),
    (.01,.055,.861,29,14,4,0,57,12,51),
    (.03,.072,.788,18,5,9,0,43,16,32),
    (.06,.082,.676,9,-7,13,0,29,2,17),
    (.09,.108,.537,4,-10,17,0,16,-18,6),
    (.115,.116,.398,0,5,21,-4,8,-12,-7),
    (.124,.147,.259,0,38,16,-14,3,22,-15),
    (.133,.175,.184,0,67,5,-20,0,68,-26),
    (.133,.175,.198,0,60,6,-18,0,96,-37),
    (.133,.175,.185,0,64,5,-20,0,112,-49),
    (.133,.175,.184,0,64,5,-20,0,115,-53),
]

def fall(parts,f,world,cache,planted):
    x,y,z,yaw,back,side,twist,hips,pitch,turn=KEYS[f]
    p=V((x,y,z))
    C=Z(yaw)@Y(side)@X(-back)@Z(twist)
    R=Z(hips)@X(-min(76,back*.95))@Z(twist*.55)
    def place(k,a,r):
        m=parts[k]
        T=Matrix.Translation(a)@r.to_4x4()
        ob=m.show(str(k),world@T)
        # Let soft kit compress at contact. Share the deformed mesh between headings.
        if (k,f) in cache:
            ob.data=cache[k,f]
            return
        v=np.concatenate(m.v).reshape(-1,3)
        height=v@np.array(r[2])+a.z
        if height.min()<0:
            assert height.min()>-.05, (f,k,height.min())
            ob.data=m.mesh.copy()
            v=v+np.maximum(0,-height[:,None])*np.array(r.inverted()@V((0,0,1)))
            ob.data.vertices.foreach_set('co',v.astype('f').ravel())
            ob.data.update()
        cache[k,f]=ob.data

    def bone(k,a,b,length,base):
        axis=(a-b).normalized()
        r=(base@V((0,0,1))).rotation_difference(axis).to_matrix()@base
        place(k,a,r@Matrix.Diagonal((1,1,(a-b).length/length)))

    place('hips',p,R)
    place('jacket',p,C)
    neck=p+C@(u.REST['neck']-u.PEL)
    head=Z(max(0,yaw-5))@Y(side*.75)@X(-pitch)@Z(turn-max(0,yaw-5))
    for k in ('face','scarf'):
        place(k,neck,head)

    # The stock slips down the jacket, then the rifle spins freely about its balance point.
    grip=p+C@V((-.15,-.245,.27-[0,0,.025,.098,.18][min(f,4)]))
    direction=Z(yaw)@u.pose('idle')['gdir'].normalized()
    across=direction.cross(Z(70)@V((0,-.55,.85))).normalized()
    G=Matrix((across,direction,across.cross(direction))).transposed()
    if f>=4:
        cx,cy,cz,angle,dip,roll=[
            (.05,-.38,.63,-54,-29,16),(.08,-.49,.48,-43,-28,33),
            (.10,-.525,.345,-32,-24,54),(.12,-.536,.244,-21,-19,76),
            (.13,-.536,.201,-13,-16,90),(.135,-.532,.215,-10,-14,94),
            (.14,-.532,.202,-8,-16,90),(.14,-.532,.201,-8,-16,90)][f-4]
        G=Z(angle-90)@X(dip)@Y(roll)
        grip=V((cx,cy,cz))-G@V((0,.22,.04))
    place('rifle',grip,G*1.10)
    for i,s in enumerate((-1,1)):
        sh=p+C@(u.REST['sh',i]-u.PEL)
        hand=grip+G@(V((0,.27,.012) if i else (0,-.012,-.028))*1.1)
        pole=C@V((s*.75,.25,-.65))
        if f>=4:
            if i:
                hand=V([(.41,-.37,.55),(.62,-.28,.42),(.79,-.13,.30),(.856,.195,.155),
                        (.825,.46,.056),(.85,.49,.086),(.846,.52,.058),(.84,.53,.052)][f-4])
                pole=V((.35,.9,-.6))
            else:
                hand=p+C@V([(-.15,-.32,.08),(-.18,-.33,.08),(-.14,-.31,.11),
                             (-.08,-.27,.14),(.015,-.21,.18),(.055,-.24,.22),
                             (.06,-.18,.21),(.06,-.17,.20)][f-4])
                pole=C@V((-.92,-.22,-.65))
        el,wr=u.ik(sh,hand,u.L_ARM,u.L_FORE+.045,pole)
        bone(('arm',i),sh,el,u.L_ARM,C)
        bone(('fore',i),el,wr,u.L_FORE,C)
        place(('hand',i),wr,G if f<4 else C)
        hip=p+R@(u.REST['hip',i]-u.PEL)
        ankle=Z(70+planted)@V((s*.17,-s*.05,.118))
        foot=Z(70+planted+s*6)
        knee=Z(hips)@V((s*.25,-1,.1))
        if not i and f>=2:
            ankle=V([(-.14,-.23,.17),(-.18,-.39,.19),(-.18,-.54,.118),
                     (-.18,-.54,.118),(-.18,-.54,.118),(-.18,-.58,.15),
                     (-.18,-.63,.15)][min(f-2,6)])
            knee=V((-.35,-1,.1)) if f==2 else V((-.46,-.65,.74))
            foot=Z([36,6,-13,-13,-13,-13,-13][min(f-2,6)])@X(-max(0,back-4))@Z(-20 if f>=7 else 0)
        if i and f>=4:
            ankle=V([(.11,.16,.14),(.15,.21,.19),(.22,.24,.22),(.143,-.085,.195),
                     (.215,-.255,.118),(.26,-.302,.118),(.28,-.35,.118),(.285,-.36,.118)][f-4])
            if f<6:
                ankle=Z(planted)@ankle
            knee=V((.42,-1,-.45)) if f<7 else V((1,-.35,-.24 if f==7 else -.14))
            foot=Z(12)@X([10,31,59,36,0,0,0,0][f-4])@Z(max(0,f-6)*12)
        kn,an=u.ik(hip,ankle,u.L_THIGH,u.L_SHIN,knee)
        assert (an-ankle).length<.015
        bone(('thigh',i),hip,kn,u.L_THIGH,R)
        bone(('shin',i),kn,an,u.L_SHIN,foot)
        place(('boot',i),an,foot)

def draw(preview):
    sc=reset()
    short_shadows()
    parts=u.build()
    caches={}
    dirs=[1,3,5,7] if preview else range(8)
    for row,d in enumerate(dirs):
        for f in range(12):
            at=ground(f*W+A,row*H+B)
            heading=math.pi-d*math.pi/4
            # The living pack shares the east and west idle images with the
            # four diagonals. Ease out of that heading during the first step.
            idle=(0,2,2,2,4,6,6,6)[d]
            offset=(d-idle)*45
            blend=offset*(1,.78,.46,.18,0,0,0,0,0,0,0,0)[f]
            heading+=math.radians(blend)
            if not f:
                u.soldier(parts,'idle',0,heading,at)
            else:
                world=Matrix.Translation(at)@Z(math.degrees(heading)-70).to_4x4()@Matrix.Scale(METER,4)
                planted=offset-blend if f<5 else offset*.5 if f==5 else 0
                fall(parts,f,world,caches.setdefault(planted,{}),planted)
    w,h=W*12,H*len(dirs)
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    path=PATH+('preview' if preview else 'render')+'.png'
    render(sc,os.path.basename(path),5 if preview else 32,transparent=True)
    if preview:
        board(sheet(path,4),'death_review',1)

def sheet(path,n):
    px=u.load(path,vivid=1.1,contrast=1.12,blue=1.13)
    return [[(px[d*H*4:(d+1)*H*4,f*W*4:(f+1)*W*4],-A*4,-B*4)
             for f in range(12)] for d in range(n)]

def board(rows,name,scale):
    b=np.full((len(rows)*H*4,len(rows[0])*W*4,3),u.SAND,np.uint8)
    for d,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            x+=(f*W+A)*4
            y+=(d*H+B)*4
            h,w=px.shape[:2]
            b[y:y+h,x:x+w]=np.clip(px[:,:,2::-1]+np.array(u.SAND)*(1-px[:,:,3:4]/255),0,255)
    b=b.repeat(scale,0).repeat(scale,1)
    if name=='death':
        path=u.ART+'death.jpg'
        if os.path.exists(path):
            version=1
            while os.path.exists(u.ART+'death-v%d.jpg'%version):
                version+=1
            os.rename(path,u.ART+'death-v%d.jpg'%version)
        u.jpg(name,b)
    else: u.png(name,b)

step=sys.argv[-1]
if step in ('render','preview'): draw(step=='preview')
elif step=='pack': dp.save('rifleman',0,sheet(PATH+'render.png',8))

def check():
    data=open(dp.HD+'rifleman_death.hds','rb').read()
    assert struct.unpack_from('<4s4I',data)==(b'KHDS',1,4,96,dp.TEAM)
    rows=[]
    masks=[]
    coverage=[]
    level=u.K.L(u.K.R+'bin/LEVELS/640/SPRITES.LVL')
    mob=level.tab('MOBD')[34]
    idle=u.readpack(u.LIVE)
    pairs=[]
    for d in range(8):
        rows.append([])
        masks.append([])
        for f in range(12):
            key,w,h,m,x,y,a,b,o=struct.unpack_from('<4I4iI',data,20+36*(12*d+f))
            y-=dp.LIFT
            raw=np.frombuffer(data,np.uint8,a*b*5,o)
            px=np.empty((b,a,5),np.uint8)
            px[:,:,:4]=raw[:a*b*4].reshape(b,a,4)
            mask=px[:,:,4]=raw[a*b*4:].reshape(b,a)
            solid=px[:,:,3]>242
            coverage.append((mask[solid]>128).mean())
            assert -A*4<=x<=4*(W-A)-a and -B*4<=y<=4*(H-B)-b
            rows[-1].append((px,x,y))
            if f in (0,5,8,11):
                red=px.copy()
                red[:,:,:3]=np.where(mask[:,:,None]>128,px[:,:,2::-1],px[:,:,:3])
                masks[-1].append((red,x,y))
        frame=level.u(level.u(mob+1344+8*d)+4)
        ox,oy=struct.unpack_from('<ii',level.d,frame)
        im=level.u(frame+12)
        w,h,_,flags,_=level.sprite(im)
        x,y,rgb,_=idle[u.K.raw_hash(level,im)[2],w,h,flags&1]
        ref=np.full((*rgb.shape[:2],5),255,np.uint8)
        ref[:,:,:3]=rgb[:,:,::-1]
        pairs.append([(ref,x-4*ox,y-4*oy),rows[d][0]])
        px,x0,y0=rows[d][0]
        print('idle delta',d,x0-x+4*ox,y0-y+4*oy,'end',rows[d][-1][0].shape)
    print('mask range',min(coverage),max(coverage))
    assert min(coverage)>.15
    board(pairs,'death_idle',1)
    board(masks,'death_red',1)
    board(rows,'death_sequence',1)
    for f in range(12):
        board([[row[f] for row in rows]],'death_time%02d'%f,1)
    board(rows,'death',3)

if step=='check': check()
