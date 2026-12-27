"""Monster Truck. Run reference/check in Python with numpy and preview/hull/pack in Blender."""
import sys, os, struct
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'monster_truck'
DESIGN = Path(K.R)/'art/design'/NAME
PACK = Path(K.R)/'bin/HD'/f'{NAME}.hds'
STEP = sys.argv[-1]
MOBD = 47
IDLE, MOVE, GUN = 896, 1024, 704
ROWS = [(IDLE,0), (MOVE,0), (MOVE,1), (GUN,0)]

def reference():
    l = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base = l.tab('MOBD')[MOBD]
    def frame(t,d,f):
        a = l.u(base+t+d*4)
        assert a+4+4*f in l.ptr
        p = l.u(a+4+4*f)
        return (*struct.unpack_from('<ii',l.d,p), l.u(p+12))
    canvas = np.full((8*60,8*68,3),95,np.uint8)
    for r,(t,f) in enumerate(ROWS):
        for d in range(16):
            ox,oy,i = frame(t,d,f)
            w,h,data,_,_ = l.sprite(i)
            a = np.frombuffer(data,np.uint8).reshape(h,w)
            x,y = d%8*68+34-ox,(r*2+d//8)*60+(26 if t!=GUN else 28)-oy
            if t==GUN: y+=3
            c = canvas[y:y+h,x:x+w]
            c[a>0] = pal[a[a>0]]
    K.png(str(DESIGN/'original.png'),1088,960,canvas.repeat(2,0).repeat(2,1).tobytes())

if STEP=='reference':
    reference()
    sys.exit()

if STEP != 'check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

import math
CELL=(80,76)
ANCHOR=(35,39)
BED=12
Z=28
def target(l,d,t,f):
    a=l.u(l.tab('MOBD')[MOBD]+t+4*d)
    p=l.u(a+4+4*f)
    return np.array(struct.unpack_from('<ii',l.d,l.u(p+24)+4))/256

def pose(l,d,f):
    a=math.pi-d*math.pi/8
    delta=target(l,d,MOVE,f)-target(l,d,MOVE,0)
    drop=delta[1]/math.cos(math.radians(50))
    projection=np.array([-BED*math.sin(a),-BED*math.cos(a)*math.sin(math.radians(50))-(Z-drop)*math.cos(math.radians(50))])
    return a,target(l,d,MOVE,f)-projection,drop

blue=(.008,.034,.124)
navy=(.006,.023,.072)
bonnet=(.012,.106,.31)
rim=(.018,.074,.19)
bone=(.52,.38,.22)
hide=(.16,.077,.031)
dark=(.009,.008,.008)
metal=(.095,.084,.075)
steel=(.19,.164,.14)
rust=(.145,.052,.019)
dust=(.103,.083,.063)
rubber=(.018,.016,.015)

def tires(frame):
    m=Mesh()
    grit=Mesh()
    rng=np.random.default_rng(471)
    for s in (-1,1):
        for y in (-11,11):
            x=s*13.5
            def axle(a,b,r,c):
                m.tube([(x+s*a,y,8.5),(x+s*b,y,8.5)],r,c,32)
            axle(-5,5,7.3,rubber)
            axle(5,5.22,4,metal)
            axle(5.21,5.35,3.5,dark)
            axle(5.32,5.6,2.75,steel)
            axle(5.58,5.95,1.65,rust)
            axle(5.94,6.1,.86,metal)
            for j in (-1,1):
                for i in range(12):
                    a=(i+.4*j+.5*frame)*math.pi/6
                    v=[]
                    for r,w in [(7.1,1.52),(8.38,1.15)]:
                        for u,t in [(.12,-w),(4.85,-w),(4.85,w),(.12,w)]:
                            b=a+(t+.23*u)/8
                            v.append((x+j*u,y+r*math.sin(b),8.5+r*math.cos(b)))
                    faces=grid_faces(2,4)
                    m.add(v,faces if j>0 else [q[::-1] for q in faces],
                          np.array([rubber]*4+[dust]*4)*rng.uniform(.55,1.38,(8,1)))
                    # Dust adheres to individual tread blocks as they turn.
                    if (i+j+s+y)%3:
                        top=np.array(v[4:])
                        patch=[]
                        for k in range(9):
                            t=k*math.tau/9
                            u=.5+.42*math.cos(t)*rng.uniform(.58,1.1)
                            q=.5+.43*math.sin(t)*rng.uniform(.5,1)
                            point=np.array([(1-u)*(1-q),u*(1-q),u*q,(1-u)*q])@top
                            patch.append(point+[0,.035*math.sin(a),.035*math.cos(a)])
                        grit.add(patch,[tuple(range(9))],np.array(dust)*rng.uniform(1.4,1.96))
                    if j==1:
                        yy=y+2.23*math.sin(a)
                        zz=8.5+2.23*math.cos(a)
                        m.tube([(x+s*5.5,yy,zz),(x+s*5.85,yy,zz)],.27,dark,6)
    grit.out('Caked dust',Matrix.Scale(PX,4),.97,0,False)
    m.out('Paddles',Matrix.Scale(PX,4),.85,0,False,.024)

def hull(drop):
    m,p=Mesh(),Mesh()
    def box(x,y,z,w,l,h,c):
        m.box((x-w/2,y-l/2,z),(x+w/2,y+l/2,z+h),c)
    def spindle(x,y,z,r,h,c):
        p.tube([(x,y,z),(x,y,z+h)],r,c,20)
    def loft(rows,c):
        v=[]
        for z,w,a,b,k in rows:
            v.extend((x,y,z) for x,y in [(-w+k,a),(w-k,a),(w,a+k),(w,b-k),(w-k,b),(-w+k,b),(-w,b-k),(-w,a+k)])
        m.add(v,grid_faces(len(rows),8),c)
    # Hood and raised cab traced from the left profile and plan.
    box(0,0,16,11,37,3,dark)
    loft([(18,7,-20,4,1),(24,7.4,-20,4,1),(25,6.25,-19.3,4,1)],blue)
    loft([(24,7,-9,4,1),(31,6.55,-6.6,4,.9),(32.5,6,-6,3.7,1)],blue)
    box(0,-1.2,32.35,12.3,9.8,.54,navy)
    for x in (-5.88,5.88):
        box(x,-1.2,32.86,.44,9.5,.1,rim)
    loft([(24.97,6.23,-19.25,-9.4,1),(25.12,6.06,-19.1,-9.5,1)],bonnet)
    for x in (-3.9,3.9):
        box(x,-14.3,25.11,.18,9.3,.07,blue)
    box(0,-14,24.9,4.4,6,1.15,dark)
    for y in range(-16,-11):
        box(0,y,26,4,.28,.32,metal)
    box(0,-20,19,8,.7,5,dark)
    for x in range(-3,4):
        box(x,-20.45,19,.38,.55,5,steel)
    box(0,-20.5,17,17,2,2.2,metal)
    for z in (26,27,28,29,30):
        box(0,-9.55+(z-24)*.35,z,11.8,1,1.04,dark if z in (27,28) else metal)
    box(0,4,26,10,.45,4,dark)
    # Recessed cargo bed, bearing and post to meet the pickup gun at 6.6 above its origin.
    box(0,12.7,18,16,17,6.8,blue)
    for i in range(-3,4):
        box(i*2,12.7,24.78,1.84,15,.3,navy)
    for y in (4.8,20.8):
        box(0,y,24.6,16.3,1,3.3,blue)
        box(0,y,27.85,16.6,1.2,.45,rim)
    for z,r,h,c in [(25,3.7,1,metal),(26,3,1.6,blue),(27.6,2.45,.4,steel),(28,1.02,6.75,metal),(29,1.42,.85,rust),(33,1.28,.65,steel)]:
        spindle(0,BED,z,r,h,c)
    for a in np.arange(8)*math.pi/4:
        spindle(2*math.cos(a),BED+2*math.sin(a),28,.24,.25,dark)
    rng=np.random.default_rng(79)
    for s in (-1,1):
        box(s*7.6,12.7,24.5,1,16,3.5,blue)
        box(s*7.6,12.7,28,1.3,17,.45,rim)
        box(s*6,21.4,18.7,2.4,.6,1,(.31,.024,.006))
        box(s*7,-14,21,2.7,10,2.3,metal)
        p.tube([(s*6,-19,22),(s*6,-20.8,22)],1.23,steel)
        # Tusks seated in oxidised sockets, with a wide root and a recurved tip.
        p.tube([(s*5,-21,18.35),(s*5,-21.8,18.35)],1.75,rust)
        p.tube([(s*5,-21.65,18.35),(s*5,-22.45,18.5),(s*5.35,-23.8,19.3),
                (s*6.25,-24.55,21),(s*7.5,-24.95,23.65)],[1.5,1.38,1.1,.7,.04],bone)
        for k in (-1,1):
            p.tube([(s*6+k*.57,-20.9,21),(s*6+k*.57,-20.9,23)],.12,metal)
        box(s*6.85,-1.5,26,.58,8.4,4.4,metal)
        box(s*7.17,-1.5,27,.4,7,1.7,dark)
        # A torn pelt stretched between door studs. Bind the crossed shanks at their centre.
        outline=[(-6.6,25.3),(-4.5,24.7),(-2,25.15),(1,24.6),(2.6,25.3),
                 (1.7,23),(2.4,21),(1,21.4),(1.6,19.1),(-.6,19.7),
                 (-2,18.15),(-2.9,19.35),(-4.8,18.8),(-4.4,20.6),(-6.5,20),(-5.6,22.7)]
        v=[(s*7.85,-2,22)]+[(s*7.56,y,z) for y,z in outline]
        p.add(v,[(0,i+1,(i+1)%len(outline)+1) for i in range(len(outline))],
              np.array(hide)*rng.uniform(.48,1.45,(len(v),1)))
        for j in (-1,1):
            x=s*(8.05+.23*j)
            p.tube([(x,-6.25,22+j*2.9),(x,-5.6,22+j*2.47),(x,-2,22),
                    (x,1.6,22-j*2.47),(x,2.25,22-j*2.9)],[.58,.34,.29,.34,.58],bone,8)
        p.tube([(s*8.4,-2,21.45),(s*8.4,-2,22.55)],.51,hide,8)
        # Rope wound around the bed rail, in front of the bearing.
        for k in range(4):
            y=7.25+k*.56
            p.tube([(s*x,y+offset,z) for x,offset,z in
                    [(6.75,0,25.2),(6.75,0,28.4),(7,.1,28.7),(8.3,.24,28.7),
                     (8.6,.3,28.35),(8.45,.42,24.6)]],.3,(.27,.152,.063),8)
        for y in (-11,11):
            p.tube([(0,y,8.5+drop),(s*10,y,8.5+drop)],1.25,metal)
            p.tube([(s*8,y,8.5+drop),(s*6,y,19)],.82,dark)
            for z in np.arange(11+drop,18,1.3):
                spindle(s*(8-(z-10)*.21),y,z,1.09,.6,steel)
            p.tube([(s*7,y,9+drop),(s*4,0,16)],.74,rust)
        for y in (-6,2,5,12,20):
            for z in (19.5,23.5):
                x=8 if y>3 else 7.45
                p.tube([(s*(x-.2),y,z),(s*(x+.23),y,z)],.32,steel,8)
    # Ragged patches in panel coordinates. Keep a dark lip of exposed primer
    # around the smaller islands of rust or rubbed steel.
    def chip(center,u,v,color):
        edge=[]
        for a in np.arange(10)*math.pi/5:
            edge.append(rng.uniform(.53,1.19)*(math.cos(a)*np.array(u)+math.sin(a)*np.array(v)))
        normal=np.cross(u,v)
        normal=normal/np.linalg.norm(normal)
        for scale,offset,c in [(1,0,(.041,.029,.021)),(.78,.012,color)]:
            p.add(np.array(center)+scale*np.array(edge)+offset*normal,[tuple(range(10))],c)
    for z,w,a,b in [(32.91,5.6,-6,3.5),(25.14,5.55,-18.75,-10),(28.47,7.6,5,21),(25.11,6,6,20)]:
        for i in range(16):
            x=(-1)**i*(w-rng.uniform(0,.32))
            y=rng.uniform(a+1,b-1)
            if i%3==0 and w<6:
                x=rng.uniform(-4,4)
                y=(a+.52 if i%2 else b-.52)
            chip((x,y,z+.002*i),(.56,0,0),(0,rng.uniform(.72,1.54),0),[steel,rust,metal][i%3])
    for y,z in [(-4,32.91),(1.8,32.91),(-17.9,25.14),(-10.6,25.14),(20.8,28.32),(4.8,28.32)]:
        for x in (-3.5,1,4.8):
            chip((x+rng.uniform(-.7,.7),y,z),(1.24,0,0),(0,.5,0),rng.choice([rust,steel]))
    for i in range(8):
        chip((rng.choice([-2.3,2.3]),rng.uniform(-16,-12),25.15+i*.004),(.78,0,0),(0,1.28,0),dark)
    for i in range(20):
        x=rng.uniform(-7,7)
        z=rng.uniform(18.6,20.4) if i%2 else rng.uniform(23,24.45)
        chip((x,21.23+i*.002,z),(-1.21,0,0),(0,0,.58),dust if i%2 else rust)
    for s in (-1,1):
        for y in (5,12,20):
            box(8.05*s,y,18.4,.31,.6,9.45,metal if y==5 else blue)
            for z in (19,26.8):
                p.tube([(8*s,y,z),(8.4*s,y,z)],.32,steel,8)
        for y in (5.2,20.2):
            spindle(s*7.62,y,28.42,.34,.16,steel)
        for i in range(24):
            z=rng.uniform(18.6,20.1) if i%2 else rng.uniform(25.4,27.25)
            y=rng.uniform(5.6,19.8)
            x=s*((8.04 if z<21 else 8.14)+.001*i)
            chip((x,y,z),(0,s*1.32,0),(0,0,.62),dust if i%2 else rust)
        for y in (5,12,20):
            for z in (19,26.8):
                chip((s*8.23,y,z),(0,s*.57,0),(0,0,.96),rust)
        for y in (-17,-14,-11,-7,3):
            chip((s*7.34,y,21),(0,s*.92,0),(.05*s,0,.92),rust)
            chip((s*7.12,y,18.68),(0,s*1.32,0),(.04*s,0,.55),dust)
    W=Matrix.Translation((0,0,-drop*PX))@Matrix.Scale(PX,4)
    panels=m.out('Scrap',W,.77,.14,False,.029)
    # Object-local mottling under the chips, roughly two model pixels across.
    nt=panels.data.materials[0].node_tree
    if not nt.nodes.get('Patina'):
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.name='Patina'
        noise.inputs['Scale'].default_value=.52
        noise.inputs['Detail'].default_value=3
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs[0])
        mix=nt.nodes.new('ShaderNodeMapRange')
        for port,value in zip(range(1,5),(.28,.72,.48,1.48)):
            mix.inputs[port].default_value=value
        nt.links.new(noise.outputs[0],mix.inputs[0])
        scale=nt.nodes.new('ShaderNodeVectorMath')
        scale.operation='SCALE'
        color=nt.nodes['Principled BSDF'].inputs['Base Color']
        nt.links.new(color.links[0].from_socket,scale.inputs[0])
        nt.links.new(mix.outputs[0],scale.inputs['Scale'])
        nt.links.new(scale.outputs[0],color)
    p.out('Hardware',W,.68,.21,False)

def path(step):
    return os.path.join(OUT,NAME+'_'+step+'.png')

def draw(step):
    sc=reset()
    short_shadows()
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    test=step=='preview'
    dirs=[0,4,6,8] if test else range(16)
    cw,ch=CELL
    w,h=len(dirs)*cw,ch*(1 if test else 2)
    for f in range(h//ch):
        groups={}
        spots=[]
        for i,d in enumerate(dirs):
            a,(x,y),drop=pose(l,d,f)
            spot=(a,ground(i*cw+35+x,f*ch+39+y))
            groups.setdefault(drop,[]).append(spot)
            spots.append(spot)
        place(lambda:tires(f),spots)
        for drop,group in groups.items():
            place(lambda:hull(drop),group)
    mesh_object('ground',[(-20,-60,0),(w*PX+20,-60,0),(w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(path(step)),5 if test else 18,transparent=True)

if STEP in ('preview','hull'): draw(STEP)
if STEP=='pack':
    pack=Pack()
    sheet=load(path('hull'),vivid=1.15,contrast=1.15)
    for t,f in ROWS[:3]:
        for d in range(16):
            pack.add(NAME,MOBD,t+4*d,d,f,sheet,d,f,CELL,ANCHOR)
    pack.save(NAME)

def check():
    import subprocess
    data=PACK.read_bytes()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    gun=(PACK.parent/'pickup.hds').read_bytes()
    guns={}
    for i in range(struct.unpack_from('<I',gun,12)[0]):
        r=struct.unpack_from('<4I4iI',gun,20+36*i)
        guns[r[:4]]=r[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=l.tab('MOBD')[MOBD]
    seen=set()
    canvas=np.empty((1596,1584,3),np.uint8)
    def layer(t,d,f,x,y,hd):
        p=l.u(l.u(base+t+4*d)+4+4*f)
        ox,oy=struct.unpack_from('<ii',l.d,p)
        x-=4*ox
        y-=4*oy
        image=l.u(p+12)
        if hd:
            w,h,v=K.raw_hash(l,image)
            key=(v,w,h,l.u(image+4)&1)
            if t==GUN:
                dx,dy,w,h,o=guns[key]
                raw=gun
            else:
                seen.add(key)
                dx,dy,w,h,o=index[key]
                raw=data
            x+=dx
            y+=dy
            a=np.frombuffer(raw,np.uint8,w*h*4,o).reshape(h,w,4)
            mask=np.frombuffer(raw,np.uint8,w*h,o+w*h*4)
            assert t==GUN or mask.max()>200
            rgb,alpha=a[...,2::-1],a[...,3:]
        else:
            w,h,buf,_,_=l.sprite(image)
            a=np.frombuffer(buf,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            rgb=pal[a]
            alpha=(a[...,None]!=0)*255
        h,w=rgb.shape[:2]
        x0,y0=max(0,-x),max(0,-y)
        x1,y1=min(w,tile.shape[1]-x),min(h,266-y)
        sl=np.s_[y0:y1,x0:x1]
        dst=tile[y+y0:y+y1,x+x0:x+x1]
        if hd:
            outside=alpha.copy()
            outside[sl]=0
            if outside.max()>90: print('edge',t,d,f,outside.max())
        dst[:]=np.minimum(255,rgb[sl]+dst*(1-alpha[sl]/255))
        if t!=GUN:
            return np.array(struct.unpack_from('<ii',l.d,l.u(p+24)+4))//64
    cases=[(d,IDLE,0,d,hd) for d in range(16) for hd in (0,1)]
    cases.extend((d,MOVE,f,d,1) for d in (4,7) for f in range(2))
    diagonal=[]
    for j,(d,t,f,g,hd) in enumerate(cases):
        left=j%6*264 if j>=32 else j%6//2*528+232*hd
        top=j//6*266
        tile=canvas[top:top+266,left:left+(264 if j>=32 else (296 if hd else 232))]
        tile[:]=(207,175,125) if (j//2)%2 else (218,188,139)
        x,y=(114 if j>=32 else 116),126
        dx,dy=layer(t,d,f,x,y,hd)
        layer(GUN,g,0,x+dx,y+dy,hd)
        if hd and d in (2,6,10,14):
            diagonal.append(tile.copy())
    large=np.concatenate(diagonal,axis=1).repeat(2,0).repeat(2,1)
    K.png(K.R+'art/prototype/out/monster_truck_diagonals.png',2368,532,large.tobytes())
    tile=np.zeros((266,296,3),np.uint8)
    for d in range(16):
        errors=[]
        for t,f in ROWS[:3]:
            layer(t,d,f,114,126,1)
            a,xy,drop=pose(l,d,f)
            elevation=math.radians(50)
            projected=xy+[-BED*math.sin(a),-BED*math.cos(a)*math.sin(elevation)-(Z-drop)*math.cos(elevation)]
            errors.append(np.linalg.norm(projected-target(l,d,t,f)))
        print('Bearing %02d idle/move0/move1 %.3f %.3f %.3f'%(d,*errors))
        assert max(errors)<1
    assert seen==set(index)
    print('Verified',count,'sprites')
    out=Path(K.R)/'art/prototype/out'/f'{NAME}_check.png'
    K.png(str(out),1584,1596,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(out),'--out',str(DESIGN/'check.jpg')],check=True)

if STEP=='check': check()
