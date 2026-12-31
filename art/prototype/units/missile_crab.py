"""Missile crab. Blender queue: block, test, finish (includes clearance and pack).
Numpy Python: reference, check, gallery. Gallery uses the saved pre-revision pack.
"""
import sys, os, struct, math
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME='missile_crab'
DESIGN=Path(K.R)/'art/design'/NAME
PACK=Path(K.R)/'bin/HD/missile_crab.hds'
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE=L.tab('MOBD')[16]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
GUN,IDLE,MOVE=1472,1600,1728

def frame(t,d,f=0):
    return L.u(L.u(BASE+t+4*d)+4+4*f)

def xy(p):
    return np.array(struct.unpack_from('<ii',L.d,p))

def mount(p):
    return xy(L.u(p+24)+4)/256

def original(tile,p,at):
    w,h,b,_,_=L.sprite(L.u(p+12))
    x,y=at-xy(p)
    a=np.frombuffer(b,np.uint8).reshape(h,w)
    tile[y:y+h,x:x+w][a!=0]=PAL[a[a!=0]]

if sys.argv[-1]=='reference':
    a=np.full((8*80,4*124,3),162,np.uint8)
    for j in range(32):
        d=j%16
        p=frame(MOVE,d,0 if j<16 else 4)
        at=np.array([j%4*124+62,j//4*80+40])
        original(a,p,at)
        if j<16: original(a,frame(GUN,d),at+mount(p).round().astype(int))
        print(d,mount(p),len(set(frame(MOVE,d,f) for f in range(9))))
    K.png(str(DESIGN/'original.png'),1488,1920,a.repeat(3,0).repeat(3,1).tobytes())
    sys.exit()

STEP=sys.argv[-1]
if STEP not in ('check','gallery'):
    from common import *
    from hdpack import Pack,load
    from vehicles import place
    V=Vector

from math import sin,cos,pi
CELL=(140,120)
ANCHOR=(68,63)
SMALL=(46,44)
CENTER=(22,23)
Z=29.5

def palette():
    global blue,edge,black,steel,rim,rust,void,rope,pearl,dust,joint,iron,carapace
    def solid(name,c,metal=0):
        m=material(name,c,.76 if metal else .94,metal,0,1,0)
        nt=m.node_tree
        mx=next(n for n in nt.nodes if n.type=='VECT_MATH')
        nt.links.remove(mx.inputs[0].links[0])
        mx.inputs[0].default_value=c
        nt.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.22 if metal else .045
        return m
    blue=solid('indigo chitin',(.019,.046,.15))
    edge=solid('dorsal ridge',(.048,.108,.294))
    black=solid('undershell',(.024,.017,.014))
    joint=solid('horn',(.052,.029,.016))
    dust=solid('rubbed rim',(.144,.084,.046))
    pearl=solid('ogive',(.275,.213,.15),.24)
    rope=solid('sisal',(.135,.105,.079))
    rust=solid('rust',(.135,.048,.018))
    void=solid('inside',(.003,.002,.002))
    iron=solid('iron',(.079,.071,.063),.32)
    steel=solid('steel',(.163,.153,.144),.35)
    rim=solid('rolled edges',(.051,.045,.04),.25)
    carapace=solid('growth bands',(.03,.06,.18))
    nt=carapace.node_tree
    attr=nt.nodes.new('ShaderNodeAttribute')
    attr.attribute_name='shell'
    mx=next(n for n in nt.nodes if n.type=='VECT_MATH')
    nt.links.new(attr.outputs['Color'],mx.inputs[0])

def coat(obj,*bands):
    # Assign consecutive bands of a loft, from its first ring to the last.
    count=(len(obj.data.polygons)-2)//len(bands)
    for i,m in enumerate(bands):
        obj.data.materials.append(m)
        for j in range(i*count,(i+1)*count):
            obj.data.polygons[j].material_index=i+1
    return obj

limb=None
def loft(mat,rings,smooth=True):
    n=len(rings[0])
    faces=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(len(rings)-1) for j in range(n)]
    faces+=[tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))]
    obj=mesh_object(mat.name,[V(p)*PX for ring in rings for p in ring],faces,mat,smooth)
    if limb:
        obj['limb']=limb
    return obj

def tube(m,pts,rs,k=1,n=12):
    pts=list(map(V,pts))
    rings=[]
    for i,(p,r) in enumerate(zip(pts,rs)):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
        if not i: a=t.cross(V((0,0,1) if abs(t.z)<.92 else (1,0,0))).normalized()
        b=t.cross(a).normalized()
        a=b.cross(t)
        rings.append([p+r*(cos(j*2*pi/n)*a+k*sin(j*2*pi/n)*b) for j in range(n)])
    return loft(m,rings)

def oval(m,c,r,turn=0):
    x,y,z=c
    u=V((cos(turn)*r[0],sin(turn)*r[0],0))
    v=V((-sin(turn)*r[1],cos(turn)*r[1],0))
    return loft(m,[[V((x,y,z+r[2]*sin(i*pi/10)))+cos(i*pi/10)*(cos(j*pi/10)*u+sin(j*pi/10)*v)
                    for j in range(20)] for i in range(-5,6)])

def disk(m,z,r,h):
    return tube(m,[(0,0,z+i*h) for i in (0,.13,.87,1)],[r*.95,r,r,r*.95],1,32)

def box(m,x,y,z,w,l,h,b=.22):
    rings=[[(x+i*w/2,y+j*l/2,z+q*h/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for q in (-1,1)]
    ob=loft(m,rings,False)
    mod=ob.modifiers.new('worn edges','BEVEL')
    mod.width=b*PX
    mod.segments=2
    mod.material=1
    ob.data.materials.append(rim)

def body():
    # The rolled lip breaks away at three impact sites. The two broad
    # growth folds flatten at the front and rise on the flanks.
    rings,colors=[],[]
    profile=[(13,.47),(15,.80),(17,.94),(17.8,1),(18.6,1.035),(19,1.017),
             (19.6,.986),(20.5,.956),(21,.956),(21.65,.932),(22.4,.886),
             (23.4,.847),(24,.835),(24.65,.794),(25.3,.735),(26.5,.65),(28,.5)]
    for i,(z,r) in enumerate(profile):
        ring=[]
        for j in range(96):
            a=-j*pi/48
            broken=max(0,1-min(abs(j-12),abs(j-39),abs(j-73))/2.3)
            lip=max(0,1-abs(i-4)/2)
            radius=r-lip*.057*broken
            dz=.55*cos(a)+(.23*sin(7*a)+.15*cos(11*a))*(1+lip)
            ring.append((16*radius*sin(a),14*radius*cos(a),z+dz+lip*.52*broken))
            c=[(.022,.014,.009),(.043,.023,.013),(.065,.033,.016),
               (.083,.043,.022),(.116,.064,.034),(.052,.029,.018),
               (.027,.037,.078),(.023,.055,.174),(.043,.094,.262),
               (.028,.064,.192),(.015,.034,.116),(.025,.06,.185),
               (.045,.096,.27),(.031,.074,.215),(.017,.04,.127),
               (.033,.076,.221),(.041,.085,.23)][i]
            if 4<=i<=7 and broken>.25*(i-4): c=(.155,.096,.055)
            colors.append((*c,1))
        rings.append(ring)
    mesh=loft(carapace,rings).data
    mesh.color_attributes.new(name='shell',type='FLOAT_COLOR',domain='POINT').data.foreach_set(
        'color',np.array(colors,np.float32).ravel())
    for s in (-1,1):
        # Folded underside, dark eye sockets, iron saddle and frayed lashings.
        oval(joint,(s*5,8,14),(6.2,4,2.3))
        oval(black,(s*10,10,17.3),(2.22,2,1.77))
        oval(iron,(s*10.55,11.16,17.76),(1.36,1.24,1.24))
        oval(void,(s*10.8,11.93,18.04),(.77,.72,.75))
        for y in (-5,5):
            tube(joint,[(s*4,y*.8,28.7),(s*9,y,26.58),(s*12,y*1.46,22),(s*13.5,y*1.55,17)],
                 [.83,.83,.84,.7],.55)
            oval(rim,(s*9,y,26.45),(.8,.79,.42))
        tube(rope,[(s*5,4,28.62),(s*8.8,7,25.95),(s*11.55,9,21.63),(s*12.3,10.6,16.3)],
             [.37,.42,.46,.55])
        oval(rope,(s*12.26,10.44,17),(.72,.78,.83))
    disk(black,27,8,1.6)
    coat(disk(iron,28.5,7.6,1),rim,iron,rim)["bearing"]=True

def dorsal(obj,segments,n,axis):
    # Colour the outer arc only. The dark ventral strip continues into the toe.
    mesh=obj.data
    mesh.materials.append(joint)
    mesh.materials.append(edge)
    for i in segments:
        for face in list(mesh.polygons)[i*n:(i+1)*n]:
            k=face.normal.dot(axis)
            if k<.02: face.material_index=len(mesh.materials)-2
            elif k>.91: face.material_index=len(mesh.materials)-1

def legs(f):
    global limb
    for s in (-1,1):
        # E near foot tips (rear, middle, front) peak at frames 0, 0, 3,
        # W near tips at 1, 7, 0. Constant travel while planted.
        phases=(3,0,7) if s==1 else (2,4,0)
        for i,(x,y) in enumerate([(22,-17),(25,-1),(23,10)]):
            limb="leg%d.%d"%(s,i)
            if s<0 and i==1: y+=.35
            phase=(f+phases[i])%9
            stride=(3.2,1.6,0,-1.6,-3.2,-4,-2,1,3)[phase]
            lift=(0,0,0,0,0,2,5,6,3)[phase]
            x-=lift*(.74 if i!=1 else .33)
            hip=V((s*11,(i-1)*5.4,15))
            knee=V((s*((x+.6*lift)*.81),y*.72+stride*.48,17+lift*.52))
            toe=V((s*x,y+stride,.08+lift))
            upper=coat(tube(joint,[hip,hip.lerp(knee,.34),hip.lerp(knee,.79),knee],
                      [2.2,2,1.66,1.28]),joint,blue,joint)
            dorsal(upper,[1],12,V((0,0,1)))
            oval(black,knee,(1.65,1.65,1.65))
            chain=[knee,knee.lerp(toe,.27)+V((s*1.6,0,1)),knee.lerp(toe,.62)+V((s*1.7,0,1)),toe]
            a,b,c,d=chain
            lower=coat(tube(blue,[a,a.lerp(b,.22),b,c,c.lerp(d,.42),c.lerp(d,.67),d],
                 [1.47,1.61,1.78,1.17,.83,.54,.06],.86),joint,blue,blue,blue,joint,joint)
            dorsal(lower,[1,2,3],12,V((s*.87,(i-1)*.34,.49)).normalized())

def arms(f):
    global limb
    limb="small"
    t=(1-cos(2*pi*f/9))*.5
    tip=(-12,21+t*1.6,10)
    tube(blue,[(-7,10,16),(-11,15,14),tip],[2,1.36,1.4])
    for s in (-1,1):
        coat(tube(blue,[tip,(-10+s*2,23+t*1.6,9),(-7+s,25+t*1.6,8)],[1.35,1,.05]),blue,joint)
    limb="large"
    wrist=V((17-3*t,29+5*t,6.2+5*t))
    elbow=V((18-2*t,21+2*t,11))
    coat(tube(blue,[(7,10,15),(12,14,13),elbow,elbow.lerp(wrist,.3),wrist],
           [2.54,1.81,1.84,2.25,3.68]),joint,blue,joint,blue)
    oval(joint,elbow,(2,2,2))
    for q in (.5,.71):
        tube(joint,[elbow.lerp(wrist,q),elbow.lerp(wrist,q+.11)],[2.9,3.04])
    def P(x,y,z=0): return wrist+V((-x,y+.16*t*x,z))
    palm=[P(-7,4),P(-6,4),P(-2,4),P(3,4),P(8,4),P(11,4)]
    palm_shell=tube(blue,palm,[1,4.8,8,8.4,6,3],.68,24)
    dorsal(palm_shell,range(5),24,V((0,0,1)))
    # Growth folds curve across the propodus, ending at the hinge.
    for x,h in [(-2,5.32),(1.5,5.51),(5,5.02)]:
        fold=[P(x+3,-2.6,2.6),P(x+1,.5,h-.46),P(x,4,h),P(x-.35,8,h-.69),P(x+.5,11,1.76)]
        tube(joint,fold,[.32,.55,.62,.57,.18])
        tube(edge,[v+V((-.98,0,.06)) for v in fold],[.5,.94,1,.84,.27])
    oval(joint,P(8,.8,2.13),(3.81,3.47,3.01))
    # Each jaw is a curved, flattened horn. Teeth sit along the concave arc.
    for sign,profile in [
        (-1,[(6,8,4.7),(11,10,4.25),(16,11.7,3.65),(21,12.3,3.12),
             (26,12,2.49),(30,10.85,1.82),(33,9,1.07),(35,6.3,.08)]),
        (1,[(5,0,4.1),(10,-1.1,3.87),(15,-1.49,3.4),(20,-1.23,2.78),
            (24,-.55,2.21),(27,.41,1.7),(29.3,1.85,1.09),(31,4.9,.07)])]:
        pts=[]
        for x,y,r in profile:
            if sign<0: pts.append(P(x-.23*t*max(0,x-9),y+.21*t*(x-9),-2.35))
            else: pts.append(P(x,y-.38*t*(x-7),1.6))
        jaw=coat(tube(blue,pts,[v[2] for v in profile],.78,24),
                 blue,blue,blue,blue,blue,joint,joint)
        jaw.data.materials.append(edge)
        for i in range(5):
            tangent=(pts[i+1]-pts[i]).normalized()
            inward=tangent.cross(V((0,0,sign)))
            for face in list(jaw.data.polygons)[24*i:24*i+24]:
                if face.normal.dot(inward)>.64 or face.normal.z<-.3:
                    face.material_index=6
                elif face.normal.z>.94 and i<4:
                    face.material_index=8
            if not i: continue
            r=(profile[i][2]+profile[i+1][2])*.5
            p=pts[i].lerp(pts[i+1],.48)+inward*(r-.22)
            h=(1.38,1.08,1.22,.83)[i-1]
            oval(joint,p,(h,h*.89,h*.85))
    # A worn crest running along the outside of the palm.
    tube(dust,[P(-5,7,3.45),P(-4,9,3.4),P(-3,10.4,2.7)],[.11,.54,.09])

def turret():
    disk(black,0,6,.55)
    disk(rim,.45,5.6,.45)
    box(iron,0,0,.79,13.5,7,.57,.1)
    for s in (-1,1):
        x=s*3.35
        # Four walls around a recessed throat, with an exposed ogive.
        box(steel,x,-2,4.1,6.3,18,6.3,.15)
        box(void,x,7.06,4.1,5.8,.2,5.8,.04)
        for q in (-1,1):
            box(steel,x+q*2.91,9,4.1,.48,4,6.25,.07)
            box(steel,x,9,4.1+q*2.91,5.45,4,.48,.07)
            box(rim,x+q*2.98,10.65,4.1,.58,.72,6.55,.07)
            box(rim,x,10.65,4.1+q*2.98,5.5,.72,.58,.07)
        tube(iron,[(x,7,4.1),(x,7.75,4.1)],[2.28,2.25],1,20)
        tube(pearl,[(x,y,4.1) for y in (7.7,8.35,9.3,10.3,11.36)],[2.25,2.21,1.91,1.14,.11],1,24)
        box(rim,x,-11,4.1,5.55,.46,5.55,.21)
        box(iron,x,-11.22,4.1,4.55,.19,4.5,.1)
        for y in (-7.7,5+s):
            box(rim,x+s*.35,y,7.29,3.47,3.18,.24,.09)
            box(steel,x+s*.35,y,7.41,3.04,2.86,.18,.06)
            for q in (-1,1):
                oval(iron,(x+s*.35+q,y+q*.88,7.53),(.24,.24,.12))
        for q in (-1,1):
            box(rim,x+q*2.91,-1.7,7.24,.46,17,.22,.05)
        box(rim,s*6.56,-5,4,.23,6.2,4.6,.09)
        box(steel,s*6.69,-5,4,.19,5.72,4.21,.05)
        box(rust,s*6.55,5,2.1,.19,3,1.47,.05)
        oval(iron,(s*6.92,.1,2),(.52,1.13,1.15))
        # Runs start at the side seams and taper down the box.
        for y,z,h in [(-9.8,7.1,2.2),(-8.9,7.1,1.2),(3.6+s,7.1,3),(9.9,7.1,2)]:
            tube(rust,[(s*6.50,y,z),(s*6.5,y+.13,z-.64),(s*6.5,y+.19,z-h)],
                 [.35,.21,.025],.47)
        for y in (-9.6,2.5+s,8.5):
            tube(rust,[(s*6.23,y,7.34),(s*6.03,y+.87,7.33),(s*6.12,y+1.67,7.29)],
                 [.08,.28,.05],.47)
    for i,y in enumerate((-.88,-.24,.4)):
        a=.16*(i-1)
        path=[(-7,y+a,1),(-7,y+a,6.93),(-6.4,y+a,7.68),(6.4,y-a,7.68),
              (7,y-a,6.93),(7,y-a,1),(6.4,y-a,.57),(-6.4,y+a,.57),(-7,y+a,1)]
        tube(rope,path,[.235]*len(path),1,9)
    for s in (-1,1):
        oval(rope,(s*7,0,4),(.59,1.05,.61))
        tube(rope,[(s*7,0,4),(s*7.66,1.3,2.73),(s*7.84,1.78,1.26)],[.23,.21,.25])
def build(f):
    body()
    legs(f)
    arms(f)
    global limb
    limb=None

def draw(name,dirs,rows,gun=False,preview=False):
    sc=reset()
    palette()
    (w,h),(x,y)=(SMALL,CENTER) if gun else (CELL,ANCHOR)
    for row,f in enumerate(rows):
        spots=[]
        for col,d in enumerate(dirs):
            a=-d*pi/8
            pos=ground(col*w+x,row*h+y)
            if not gun:
                dx,dy=mount(frame(MOVE,d,f))
                pos+=ground(dx,dy+Z*CE)
            spots.append((a,pos))
        place(turret if gun else lambda:build(f),spots)
        if preview:
            place(turret,[(a,p+V((0,0,Z*PX))) for a,p in spots])
    if STEP=='block':
        grey=material("grey",(.22,.22,.22))
        for o in sc.objects:
            if o.type=='MESH':
                for slot in o.material_slots: slot.material=grey
    if not gun and STEP!='block':
        W,H=len(dirs)*w*PX,len(rows)*h*PX/SE
        mesh_object('ground',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*w,len(rows)*h,4)
    if not gun:
        sc.view_layers[0].update()
        distances={d:[] for d in dirs}
        for ob in sc.objects:
            if not ob.get("bearing"): continue
            # Project the centre of the actual top ring through the orthographic camera.
            center=sum((ob.matrix_world @ v.co for v in list(ob.data.vertices)[-32:]),V())/32
            x,y,z=sc.camera.matrix_world.inverted() @ center
            sx,sy=x/PX+len(dirs)*w/2,-y/PX+len(rows)*h/2
            col,row=int(sx/w),int(sy/h)
            pt=np.array([sx-col*w-ANCHOR[0],sy-row*h-ANCHOR[1]])
            d=dirs[col]
            distances[d].append(np.linalg.norm(pt-mount(frame(MOVE,d,rows[row]))))
        for d,errors in distances.items():
            print(name,d,'bearing distance %.4f'%max(errors),flush=True)
            assert len(errors)==len(rows) and max(errors)<1
    render(sc,NAME+'_'+name+'.png',2 if preview else (14 if gun else 5),transparent=True)

if STEP=='block':
    import subprocess
    dirs=[0,4,8,6,12]
    draw(STEP,dirs,[0],preview=True)
    px=load(OUT+'/'+NAME+'_block.png',1,1)
    tiles=[]
    for j,d in enumerate(dirs):
        a=np.full((120,140,3),176,np.uint8)
        p=frame(IDLE,d)
        original(a,p,np.array(ANCHOR))
        original(a,frame(GUN,d),ANCHOR+mount(p).astype(int))
        a[(a==41).all(2)]=176
        a=a.repeat(4,0).repeat(4,1)
        b=px[:,560*j:560*j+560]
        over=a*(1-b[:,:,3:4]/510)+b[:,:,2::-1]*.5
        tiles.append(np.hstack([a,over])[75:405,56:484+560])
    out=np.vstack(tiles).astype(np.uint8)
    path=OUT+'/'+NAME+'_outline.png'
    K.png(path,out.shape[1],len(out),out.tobytes())
    subprocess.run(['sips','-s','format','jpeg',path,'--out',str(DESIGN/'outline.jpg')],check=True)

OUTBASE=Path(K.R)/'art/prototype/out/missile_crab_'
def output(s): return str(OUTBASE)+s

def compare(preview=False):
    import subprocess
    sand=(207,174,127)
    def jpg(a,name):
        path=output(name+'.png')
        K.png(path,a.shape[1],len(a),a.astype(np.uint8).tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',str(DESIGN/(name+'.jpg'))],check=True)
    def read(path,width):
        bmp=output('temp.bmp')
        subprocess.run(['sips','--resampleWidth',str(width),'-s','format','bmp',str(path),'--out',bmp],check=True,stdout=subprocess.DEVNULL)
        b=Path(bmp).read_bytes()
        w,h=struct.unpack_from('<ii',b,18)
        a=np.frombuffer(b,np.uint8,abs(w*h)*3,struct.unpack_from('<I',b,10)[0]).reshape(abs(h),w,3)[:,:,::-1]
        return a if h<0 else a[::-1]
    def image(a): return np.clip(a[:,:,2::-1]+(1-a[:,:,3:4]/255)*sand,0,255).astype(np.uint8)
    def half(a): return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    def crop(a):
        y,x=np.where(a[:,:,3]>185)
        cx,cy=(x.min()+x.max())//2,(y.min()+y.max())//2
        return np.pad(a,((200,200),(200,200),(0,0)))[cy+52:cy+348,cx+20:cx+380]
    def packed(path):
        b=Path(path).read_bytes()
        ix={}
        for j in range(struct.unpack_from('<I',b,12)[0]):
            rec=struct.unpack_from('<4I4iI',b,20+j*36)
            ix[rec[:4]]=rec[4:]
        cells=[]
        for d in range(0,16,2):
            tile=np.zeros((480,560,4),np.uint8)
            p=frame(IDLE,d)
            for q,pos in [(p,np.array(ANCHOR)),(frame(GUN,d),ANCHOR+mount(p).astype(int))]:
                im=L.u(q+12)
                w,h,key=K.raw_hash(L,im)
                dx,dy,w,h,o=ix[key,w,h,L.u(im+4)&1]
                a=np.frombuffer(b,np.uint8,w*h*4,o).reshape(h,w,4)
                x,y=(pos-xy(q))*4+[dx,dy]
                dst=tile[y:y+h,x:x+w]
                dst[:]=np.minimum(255,a+dst*(1-a[:,:,3:]/255))
            cells.append(crop(tile))
        return cells
    previous=Path(output('pass1.hds'))
    if not previous.exists(): previous=OUTBASE.parent/'queue/missile_crab-v1.hds'
    old=packed(previous)
    if preview:
        a=load(output('preview.png'),1.15,1.15,1.35)
        new=[crop(a[:480,j*560:(j+1)*560,:4]) for j in range(8)]
        mask=(a[:,:,4]>128)&(a[:,:,3]>242)
        print('preview rgb',a[:,:,2::-1][mask].mean(0))
    else: new=packed(PACK)
    # Flat proof layers for ground_check, composited at the actual MOBD socket.
    for name,cells in [('old',old),('new',new)]:
        data=bytearray(20+36*len(cells))
        for i,c in enumerate(cells):
            struct.pack_into('<2iI',data,44+36*i,360,296,len(data))
            data.extend(c.tobytes())
        Path(output(name+'.proof')).write_bytes(data)
    orig=[]
    for d in range(0,16,2):
        a=np.zeros((120,140,3),np.uint8)
        p=frame(IDLE,d)
        original(a,p,np.array(ANCHOR))
        original(a,frame(GUN,d),ANCHOR+mount(p).astype(int))
        rgba=np.dstack([a[:,:,::-1],255*(a.max(2)>0)]).astype(np.uint8)
        orig.append(crop(rgba.repeat(4,0).repeat(4,1)))
    out=np.full((1740,2880,3),sand,np.uint8)
    ref=read(DESIGN/'gameview.png',1440)
    out[:len(ref),:1440]=ref
    for j,i in enumerate((3,4,6,0)):
        x=1440+720*(j%2)
        y=592*(j//2)
        out[y:y+592,x:x+720]=image(new[i]).repeat(2,0).repeat(2,1)
    for k,cells in enumerate((orig,old,new)):
        out[1240+k*160:1388+k*160,720:2160]=np.hstack([half(image(c)) for c in cells])
    jpg(out,'wasteland')
    if not preview:
        jpg(np.hstack([read(previous.with_suffix('.jpg'),1024),read(DESIGN/'check.jpg',1024)]),'revision')

if STEP=='gallery': compare()

if STEP=='sample':
    draw('sample',[6,10],[0],preview=True)
if STEP=='preview':
    draw(STEP,range(0,16,2),[0],preview=True)
    compare(True)
if STEP=='turret':
    draw(STEP,range(16),[0],True)
if STEP.startswith('body'):
    for f in map(int,STEP[4:]):
        for i in range(2): draw('body%d_%d'%(f,i),range(8*i,8*i+8),range(f,f+3))

def pack():
    pack=Pack()
    def sheet(name):
        return load(os.path.join(OUT,NAME+'_'+name+'.png'),vivid=1.15,contrast=1.15,blue=1.35)
    gun=sheet('turret')
    for d in range(16):
        pack.add('gun',16,GUN+4*d,d,0,gun,d,0,SMALL,CENTER)
    for j in (0,3,6):
        for i in range(2):
            a=sheet('body%d_%d'%(j,i))
            for f in range(j,j+3):
                for col in range(8):
                    d=i*8+col
                    pack.add(NAME,16,MOVE+4*d,d,f,a,col,f%3,CELL,ANCHOR)
                    if f==0:
                        assert frame(IDLE,d)==frame(MOVE,d)
                        pack.add(NAME,16,IDLE+4*d,d,0,a,col,0,CELL,ANCHOR)
    pack.save(NAME)

if STEP=='pack': pack()
def finish():
    draw('turret',range(16),[0],True)
    for f in (0,3,6):
        for i in range(2):
            name='body%d_%d'%(f,i)
            draw(name,range(8*i,8*i+8),range(f,f+3))
    pack()

def check():
    import subprocess
    b=PACK.read_bytes()
    magic,v,scale,n,team=struct.unpack_from('<4s4I',b)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for j in range(n):
        rec=struct.unpack_from('<4I4iI',b,20+j*36)
        index[rec[:4]]=rec[4:]
    seen=set()
    def layer(p,at,show=True):
        im=L.u(p+12)
        w,h,key=K.raw_hash(L,im)
        key=(key,w,h,L.u(im+4)&1)
        seen.add(key)
        dx,dy,w,h,o=index[key]
        rgba=np.frombuffer(b,np.uint8,4*w*h,o).reshape(h,w,4)
        mask=np.frombuffer(b,np.uint8,w*h,o+4*w*h).reshape(h,w)
        if not show: return np.mean(mask[rgba[:,:,3]>240])/255
        x,y=at*4-xy(p)*4+[dx,dy]
        dst=tile[y:y+h,x:x+w]
        assert dst.shape[:2]==(h,w)
        dst[:]=np.minimum(255,rgba[:,:,2::-1]+dst*(1-rgba[:,:,3:]/255))
    masks=[]
    for d in range(16):

        for f in range(9):
            p=frame(MOVE,d,f)
            masks.append(layer(p,None,False))
            assert np.array_equal(mount(p),mount(frame(IDLE,d)))
    print('team mask',min(masks),max(masks))
    cases=[(d,IDLE,0,d) for d in range(16)]
    cases+=[(d,MOVE,f,d) for d in (4,7) for f in range(9)]
    cases+=[(2,IDLE,0,8),(14,IDLE,0,4)]
    out=np.zeros((9*344,4*2*368,3),np.uint8)
    for j,(d,t,f,g) in enumerate(cases):
        p=frame(t,d,f)
        pos=np.array(ANCHOR)
        gunpos=pos+mount(p).astype(int)
        sand=(203,171,119) if j%2 else (220,188,140)
        old=np.full((120,140,3),sand,np.uint8)
        original(old,p,pos)
        original(old,frame(GUN,g),gunpos)
        tile=np.full((480,560,3),sand,np.uint8)
        layer(p,pos)
        layer(frame(GUN,g),gunpos)
        pair=[old.repeat(4,0).repeat(4,1),tile]
        y,x=np.where(np.any((pair[0]!=sand)|(pair[1]!=sand),axis=2))
        cx,cy=(x.min()+x.max())//2,(y.min()+y.max())//2
        if t==MOVE:
            cx,cy=(363,230) if d==4 else (303,267)
        for k,a in enumerate(pair):
            left=(j%4*2+k)*368
            top=j//4*344
            out[top:top+344,left:left+368]=a[cy-172:cy+172,cx-184:cx+184]
    assert seen==set(index)
    diagonals=np.vstack([np.hstack([out[r*344:(r+1)*344,(2*c+1)*368:(2*c+2)*368] for c in (2,3)]) for r in (0,1)])
    K.png(str(Path(K.R)/'art/prototype/out/missile_crab_diagonal.png'),1472,1376,
          diagonals.repeat(2,0).repeat(2,1).tobytes())
    path=Path(K.R)/'art/prototype/out/missile_crab_check.png'
    K.png(str(path),out.shape[1],out.shape[0],out.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','97',str(path),'--out',str(DESIGN/'check.jpg')],check=True)
if STEP=='check': check()

def clearance():
    """Use evaluated triangles, with only the turntable contact pair exempt."""
    from mathutils.bvhtree import BVHTree
    def geometry(build):
        sc=reset()
        palette()
        build()
        dg=bpy.context.evaluated_depsgraph_get()
        parts=[]
        for ob in sc.objects:
            if ob.type!='MESH': continue
            obj=ob.evaluated_get(dg)
            me=obj.data
            me.calc_loop_triangles()
            v=np.array([obj.matrix_world@p.co for p in me.vertices])/PX
            faces=np.array([tuple(t.vertices) for t in me.loop_triangles])
            parts.append((v,faces,ob.get('bearing'),ob.get('limb')))
        return parts
    def joined(parts):
        vs,fs=[],[]
        n=0
        for v,f,*_ in parts:
            vs.append(v)
            fs.append(f+n)
            n+=len(v)
        return np.vstack(vs),np.vstack(fs)
    def tree(v,f):
        return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
    g,t=joined(geometry(turret))
    g[:,2]+=Z
    assert g[:,2].min()>=Z-.001
    for f in range(9):
        parts=geometry(lambda:build(f))
        v,b=joined([o for o in parts if not o[2]])
        surface=tree(v,b)
        gaps=[]
        # A horizontal plane through the socket separates the whole hull
        # from the gun. On a camera ray, the higher surface is nearer.
        assert v[:,2].max()<Z-.3
        for j in range(16):
            w=g@np.array(Matrix.Rotation(-j*pi/8,3,'Z')).T
            assert not surface.overlap(tree(w,t))
            gaps.append(round(float(w[:,2].min()-v[:,2].max()),2))
        print('walk',f,'lower bounds',gaps,flush=True)
        labels={o[3] for o in parts if o[3]}
        limbs={l:tree(*joined([o for o in parts if o[3]==l])) for l in labels}
        for l in labels:
            for other in labels:
                if l<other and limbs[l].overlap(limbs[other]):
                    raise AssertionError(('CONTACT',f,l,other))
if STEP in ('clearance','test','sample'):
    clearance()
    if STEP=='test':
        draw('preview',range(0,16,2),[0],preview=True)
        compare(True)

if STEP=='finish':
    clearance()
    finish()
