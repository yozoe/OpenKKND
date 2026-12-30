"""Survivor cannon tower. Python: reference/check. Queued Blender: preview/render."""
import os, sys, struct, subprocess, math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='cannon_tower'
D=K.R+'art/design/'+NAME+'/'
OUTFILE=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[12]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
STEP=sys.argv[-1]
# 828 slot 8 finished, 956 slot 8 placement, 892 slots 0..2 building.
# 764 has no pictures. 636 firing frame 2 is also 700 idle.
BASE=[(t,0) for t in (892,896,900,860,988)]
HEAD=[(636+4*d,f) for d in range(16) for f in range(3)]
ALL=BASE+HEAD

def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    x,y=struct.unpack_from('<ii',L.d,p)
    i=L.u(p+12)
    w,h,a,m,_=L.sprite(i)
    return x,y,np.frombuffer(a,np.uint8).reshape(h,w),(*K.raw_hash(L,i),m&1)

def label(pic,x,y,s):
    for c in s:
        v=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,448][int(c) if c!='-' else 10]
        pic[y:y+10,x:x+6][((v>>np.arange(14,-1,-1))&1).reshape(5,3).repeat(2,0).repeat(2,1)>0]=24
        x+=8

if STEP=='reference':
    pic=np.full((370,360,3),170,np.uint8)
    labels=[]
    for j,(t,f) in enumerate(ALL):
        x,y,a,key=frame(t,f)
        cx,cy=(36+j*72,31) if j<5 else (30+(j-5)%6*60,68+(j-5)//6*38+16)
        h,w=a.shape
        dst=pic[cy-h//2:cy-h//2+h,cx-w//2:cx-w//2+w]
        dst[a>0]=PAL[a[a>0]]
        labels.append((cx*6-24,(0 if j<5 else 64+(j-5)//6*38)*6,t,f))
    pic=pic.repeat(6,0).repeat(6,1)
    for x,y,t,f in labels:label(pic,x,y,str(t)+'-'+str(f))
    K.png(D+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

def attachment():
    p=L.u(L.u(B+860)+4)
    a=L.u(p+24)
    while L.u(a)!=0:
        assert L.u(a)!=0xffffffff
        a+=16
    return np.array(struct.unpack_from('<ii',L.d,a+4))/256

def bounds(a):
    y,x=np.nonzero(a)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])

if STEP!='check':
    from common import *
    from hdpack import Pack,load
    from math import sin,cos,pi

W,H,X,Y=88,76,44,37
floor=11
bearing_height=43.5
fx=[]
def paint():
    global blue,trim,metal,black,rust,brass,dust,steel,hot,fire
    blue=material('cobalt',(.023,.114,.406),.54,.32,.49,8)
    trim=material('blue edges',(.035,.19,.56),.78,.19,.4)
    global canvas,concrete,iron
    canvas=material('canvas',(.28,.18,.093),.91,0,.52,5)
    concrete=material('cement',(.235,.206,.174),.89,0,.54,8)
    iron=material('old rust',(.086,.041,.021),.7,.32,.51)
    enamel()
    metal=material('iron',(.119,.11,.099),.56,.46,.42)
    steel=material('machined',(.235,.212,.19),.5,.48,.35)
    black=material('oil',(.017,.014,.012),.48)
    rust=material('oxide',(.165,.062,.029),.82,.24,.64)
    brass=material('bronze',(.285,.13,.058),.54,.36,.43)
    dust=material('grime',(.172,.102,.056),.87)
    hot=material('core',(1,.8,.25))
    fire=material('flare',(1,.25,.01))
    for m,c in [(hot,(1,.78,.08,1)),(fire,(1,.185,.007,1))]:
        nt=m.node_tree
        emission=nt.nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value=c
        nt.links.new(emission.outputs[0],nt.nodes['Material Output'].inputs['Surface'])

def loft(rings,m,b=.14):
    n=len(rings[0])
    vs=[pos+T@Vector(p)*PX for r in rings for p in r]
    faces=[tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))]
    for j in range(0,len(vs)-n,n):
        for i in range(n):
            a=j+i
            c=j+(i+1)%n
            faces.append((a,c,c+n,a+n))
    o=mesh_object(m.name,vs,faces,m,False)
    if b:
        mod=o.modifiers.new('rolled edges','BEVEL')
        mod.width=b*PX
        mod.segments=2
        mod.harden_normals=True
    return o

def slab(levels,m,b=.15):
    rings=[]
    for x,y,z,w,h,c in levels:
        u,v=w/2,h/2
        rings.append([(x+i,y+j,z) for i,j in [(-u+c,-v),(u-c,-v),(u,-v+c),(u,v-c),(u-c,v),(-u+c,v),(-u,v-c),(-u,-v+c)]])
    loft(rings,m,b)

def box(x,y,z,w,h,l,m,b=.1):
    slab([(x,y,z+i*l/2,w,h,min(w,h)*.14) for i in (-1,1)],m,b)

def pipe(x,y,z,r,length,m,axis=2,b=.08,n=16):
    rings=[]
    for side in (-1,1):
        ring=[]
        for i in range(n):
            a=i*2*pi/n
            v=[x,y,z]
            v[axis]+=side*length/2
            v[(axis+1)%3]+=r*cos(a)
            v[(axis+2)%3]+=r*sin(a)
            ring.append(v)
        rings.append(ring)
    loft(rings,m,b)

def enamel(top=False):
    # Bilinear projection from the approved cheek, shutter and patched rear wall.
    global paints,shutter,strap,casting,khaki
    ref=bpy.data.images.load(D+'gameview.png',check_existing=True)
    pixels=np.empty(1536*1024*4,np.float32)
    ref.pixels.foreach_get(pixels)
    src=pixels.reshape(1024,1536,4)[::-1]
    v,u=np.mgrid[0:192,0:192]/191
    d=np.minimum.reduce([u,v,1-u,1-v])
    paints=[]
    for k,quad in enumerate([[(596,223),(818,167),(779,87),(646,123)],
                             [(1120,788),(1245,733),(1216,673),(1162,661)],
                             [(1170,919),(1304,930),(1276,799),(1190,842)],
                             [(257,833),(452,869),(505,568),(340,617)]]):
        a,b,c,e=np.array(quad)
        xy=((1-u)*(1-v))[...,None]*a+(u*(1-v))[...,None]*b+(v*u)[...,None]*c+((1-u)*v)[...,None]*e
        patch=src[xy[...,1].astype(int),xy[...,0].astype(int)]
        r,g,b=patch[:,:,:3].transpose(2,0,1)
        # Retain the illustrated scuffs and exposed iron, with stronger lip wear.
        value=np.clip((g-.368)*(7 if k==3 else 11)+1,.5 if k==3 else .2,1.7 if k==3 else 2.6)
        oxide=np.clip((r-b+.09)*7,0,1)
        # Rust in stretches of uneven depth: an even rim looks like an orange outline.
        edge=np.clip((-.012+.034*np.sin(15*u+11*v+2*k)+.022*np.cos(41*v-29*u)-d)*48,0,1)
        wear=np.maximum(edge,oxide)
        if k==3:wear*=.31
        tint=[(.019,.068,.225),(.024,.115,.335),(.046,.128,.285),(.036,.125,.31)][k]
        col=np.array(tint)*value[...,None]*(.43 if top else 1.08)
        atlas=np.ones_like(patch)
        atlas[:,:,:3]=col+wear[...,None]*(np.array([.15,.064,.03])*value[...,None]**.58-col)
        # A few short strokes of exposed grey primer on the worn lip.
        for h in range(7):
            x0=.076+.139*h
            y0=.88+.063*math.sin(h*13+k)
            cut=((u-x0+.44*(v-y0))/.022)**2+((v-y0)/.061)**2<1
            atlas[cut,:3]=[.091,.159,.272] if h%2 else [.012,.021,.071]
        im=bpy.data.images.new('salvaged paint',192,192,float_buffer=True)
        im.colorspace_settings.name='Non-Color'
        im.pixels.foreach_set(atlas.ravel())
        im.update()
        m=trim.copy()
        nt=m.node_tree
        nt.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.15
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.image=im
        tex.extension='EXTEND'
        nt.links.new(tex.outputs[0],next(n for n in nt.nodes if n.type=='VECT_MATH').inputs[0])
        paints.append(m)
    shutter=paints[3]
    strap=material('strap',(.063,.031,.015),.79)
    casting=material('cast steel',(.15,.122,.10),.78,.31,.73,4)
    khaki=material('tarp',(.135,.109,.053),.96,0,.64,4)

def rod(a,b,r,m,n=8):
    a,b=Vector(a),Vector(b)
    axis=(b-a).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    loft([[p+r*(u*cos(i*2*pi/n)+v*sin(i*2*pi/n)) for i in range(n)] for p in (a,b)],m,0)

def line(points,r,m):
    for a,b in zip(points,points[1:]):
        rod(a,b,r,m)

def panel(points,offset,m=None,rect=(0,0,1,1)):
    m=m or paints[0]
    ob=loft([points,[Vector(p)+Vector(offset) for p in points]],m,.07)
    if m in paints:
        uv=ob.data.uv_layers.new()
        a,b,c,d=rect
        for loop in ob.data.loops:
            uv.data[loop.index].uv=((a,b),(c,b),(c,d),(a,d))[loop.vertex_index%4]

def lump(x,y,z,w,h,l,m,seed):
    rng=np.random.default_rng(seed)
    rings=[]
    for q,s in [(-.92,.53),(-.4,.96),(.12,1),(.74,.78),(1,.32)]:
        ring=[]
        for i in range(10):
            a=i*pi/5
            def soft(t):return math.copysign(abs(t)**.58,t)
            ring.append((x+w*soft(cos(a))*s*rng.uniform(.78,1.15),y+h*soft(sin(a))*s,z+l*(q+.15*sin(a*3+seed))))
        rings.append(ring)
    loft(rings,m,.06)

def base(k):
    def joint(x,y,z):
        p=T@Vector((x,y,z))
        fx.append((p.x,floor-p.y*SE-p.z*CE,k))
    def level(z):
        return (0,0,z,21.6-.19*z,19-.154*z,3.5-.036*z)
    slab([level(.35),level(40.6)],blue,.18)
    def front(x,z,s=0):return (x,-9.56+.077*z-s,z)
    def side(y,z,s=0):return (10.85-.095*z+s,y,z)
    # Overlapping repairs follow the two slopes of the tower.
    for face,patches in [(front,[(-7,1,6,12),(-6,12,6,30),(-5,30,5,40)]),
                         (side,[(-6,1,5,10),(-5,10,5,25),(-5,25,1,40),(1,25,4,39)])]:
        for idx,(a,z,b,h) in enumerate(patches):
            panel([face(a,z),face(b,z+.6),face(b-.55,h),face(a+.32,h-.72)],
                  (0,-.52,0) if face==front else (.52,0,0),
                  steel if face==side and idx==3 else paints[(idx+1)%3])
            # Lap seam, weld bead and gravity streaks fixed in plate coordinates.
            rod(face(a,z,.51),face(b,z+.6,.51),.27,iron)
            for j in range(4):
                rod(face(a+.3+j*.6,z+.26,.69),face(a+.81+j*.6,z+.18,.69),.18,metal)
            if z==1:
                panel([face(a,1,.56),face(b,1,.56),face(b,6,.56),face(a,8,.56)],
                      (0,-.09,0) if face==front else (.09,0,0),iron)
            for x,q in [(a+1,h-1.6),(b-1,z+1.7)]:
                rod(face(x,q,.5),face(x,q,.88),.4,steel)
                rod(face(x,q-1,.6),face(x,q-3.6,.6),.25,rust)
    # Overlapping side returns fill the bevels up to the bearing.
    for a,h in [(2,14),(13,26),(25,38)]:
        panel([side(2,a,1.03),side(7,a+1,1.04),side(5,h,1),side(1.8,h-.75,1)],
              (.54,0,0),paints[(a//10)%3])
    # Staggered upper repairs under the rusty ring.
    panel([front(x,z,1.24) for x,z in [(-5.7,34),(1.8,31.9),(2.4,40),(-5,40)]],(0,-.48,0),paints[1])
    for x in (-3.9,1.2,3.81):
        rod(front(x,39,1.6),front(x,39,2.15),.46,brass)
        rod(front(x,38.6,1.81),front(x-.18,36+sin(x),1.81),.19,rust)
    if k:
        pipe(0,0,41,7.25,1.2,black)
        pipe(0,0,42,7,1.55,metal)
        pipe(0,0,42.8,6.98,.29,steel)
        pipe(0,0,43.2,5.8,.6,black)
        for j in range(12):
            a=j*pi/6
            pipe(6.29*cos(a),6.29*sin(a),43,.38,.35,brass,n=8)
        if k==1:
            joint(0,-7,42)
            joint(*front(4,14,.6))
            joint(*side(-3.9,38.4,.8))
    if k<2:return
    # Torn shutter, alternating crests and valleys with separate broken tips.
    ends=[1,1.4,5,3,2.4,8,10,6,1.6,2,1,.7,1.8]
    panel([front(-6,.5,.72),front(3,.5,.72),front(3,11,.72),front(-6,11,.72)],(0,-.13,0),black)
    for j in range(12):
        def corr(i,z):
            return front(-7.51+1.13*i+.034*z,z,1.22+.79*(i%2))
        for lo,hi in ([(0,14),(17,29)] if j in (3,4) else [(0,29)]):
            h0,h1=lo or ends[j],lo or ends[j+1]
            panel([corr(j,h0),corr(j+1,h1),corr(j+1,hi),corr(j,hi)],(0,-.24,0),shutter,
                  (j/12,h0/29,(j+1)/12,hi/29))
            if j in (3,4):
                rod(corr(j,lo or hi),corr(j+1,lo or hi),.28,rust)
        if j%2==0 and j!=4:
            rod(corr(j+1,ends[j+1]+.34),corr(j+1,27),.14,blue)
        rod(corr(j,ends[j]),corr(j+1,ends[j+1]),.32,rust)
    panel([front(x,z,2.15) for x,z in [(-6,26),(6.23,28),(5.78,32),(-5,31)]],(0,-.39,0))
    panel([front(x,z,2.36) for x,z in [(-6.75,31),(6.11,32),(5.2,39.78),(-5.82,39.62)]],
          (0,-.26,0),paints[0])
    for j in (-4,0,4):
        rod(front(j,37.8,2.55),front(j,37.8,3.1),.42,steel)
        rod(front(j,37.4,2.7),front(j+.23,35.7,2.67),.17,rust)
    # Inclined I section on a fractured footing.
    slab([(-9,-8,0,6.36,6,1),(-9.4,-8,4.6,5.85,5.77,.52)],concrete,.16)
    def girder(x,z,y):return (-10.68+.127*z+x*.19-y*.98,-8.62+.059*z+x*.98+y*.19,z)
    for y,w,h,m in [(-1.67,4.5,.68,brass),(1.67,4.4,.68,brass),(0,1.28,3.4,rust)]:
        loft([[girder(x*w,z,y+t*h) for x,t in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]] for z in (4,39)],m)
    for t in (-1,1):
        rod(girder(-2.2,4,t*1.67),girder(-2.2,39,t*1.67),.25,brass)
    for z in (5,33,38):
        rod(girder(-2.5,z,-1.8),girder(2.5,z,-1.8),.5,brass)
    for x in (-4.6,3.7):
        rod(front(x,29.5,2.54),front(x,29.5,3),.53,steel)
    for x in (-1.7,1.7):
        rod(girder(x,5,-1.83),girder(x,38,-1.83),.14,steel)
    for x,z in [(-4.5,6),(-2.61,21),(3,17),(5.5,24)]:
        rod(front(x,z,1.58),front(x,z,2.52),.38,steel)
        rod(front(x,z-.44,2.28),front(x-.19,z-2.74,2.13),.17,rust)
    # Riveted return between the shutter and hatch, behind the ladder.
    panel([(6.5,-10.2,.4),(10.94,-6.3,.6),(8.9,-4.9,22),(5.1,-8.5,21)],(.4,-.51,0))
    panel([(5.1,-8.5,21),(8.9,-4.9,22),(7.1,-4.1,40),(3.9,-6.95,39)],(.4,-.5,0))
    # Staggered weather strips around the front corner and hatch.
    panel([(5.88,-10.99,1),(11.22,-6.82,2),(9.61,-5.97,16),(5.88,-9.58,14)],
          (.42,-.53,0),paints[0])
    panel([(5.88,-9.58,14),(9.61,-5.97,16),(8.64,-5.65,30),(5.16,-8.9,27)],
          (.39,-.52,0),paints[2])
    panel([side(-5.5,22,1),side(4,22,1),side(4,26,1),side(-5,29,1)],(.52,0,0),paints[0])
    # Bent rebar ladder runs along the chamfer.
    def rung(x,z):return (8.23-.055*z+x,-11.23+.079*z+x*.48,z)
    for i in [-1.83,1.83]:
        line([rung(i+.34*cos(z+i),z) for z in (3,11,17,31,40)],.37,rust)
    for z in range(6,41,5):
        line([rung(-2.13,z),rung(.1,z+.41*cos(z)),rung(2.13,z+.45*sin(z))],.36,brass)
        if z in (6,21,36):
            for x in (-1.8,1.8):
                rod(rung(x,z),Vector(rung(x,z))+Vector((-1,2,0)),.4,iron)
    for j in range(6):
        x,y,z=12.34-.55*(j//2),1.55+3.68*(j%2)+.39*sin(j),1.46+2.95*(j//2)
        lump(x,y,z,3.29,1.84,1.59,canvas,20+j)
        rod((x+2.99,y-1,z),(x+2.99,y+1,z+.23),.13,iron)
    if k==2:
        joint(*girder(-1,33,-1.8))
        joint(*rung(1.5,11))
        joint(*front(3,29,2.6))
        return
    for r,m,z in [(4.32,black,4),(3.95,steel,5),(3.51,metal,6)]:
        panel([side(-1-r,z,.82),side(-1+r,z,.82),side(-1+r,27-z,.82),side(-1-r,27-z,.82)],(1.3-r*.19,0,0),m)
    # Salvaged blue armour fascia around the old steel hatch.
    for y in (-5.25,3.05):
        panel([side(y-1,4,1.43),side(y+1,5,1.43),side(y+1,23,1.43),side(y-1,22,1.43)],
              (.51,0,0),paints[0])
    for z in [8,19]:
        rod(side(-4.3,z,1.25),side(-4.3,z,2),.68,brass)
    rod(side(-2,13,2),side(.7,13,2),.43,steel)
    for z in (7,19):
        rod(side(1.8,z,1.33),side(1.8,z,2.12),.62,steel)
    pipe(*side(-1,13,2.2),.74,1.35,brass,0)
    wheel=[side(-1+2.19*cos(i*pi/6),13+2.19*sin(i*pi/6),2.75) for i in range(13)]
    line(wheel,.36,steel)
    for i in range(0,12,4):rod(side(-1,13,2.75),wheel[i],.25,brass)
    for z in (7,18):
        rod(side(2,z,2),side(2,z+2,2),.54,brass)
    for h in (8,13):
        line([side(-3+6*i/12,39-h*sin(pi*i/12),2.24) for i in range(13)],.69,black)
    rod(side(-3,39,0),side(-3,39,2.44),.63,brass)
    rod(side(3,39,0),side(3,39,2),.55,iron)
    lump(12,-4,1.6,2,4.1,1.65,concrete,74)
    line([(12,-6,2),(13,-6,4),(14,-4,4),(14,-3,1)],.23,rust)
    rng=np.random.default_rng(333)
    for j in range(22):
        a=rng.uniform(-2.6,.45)
        r=rng.uniform(.43,1.25)
        x,y=14*cos(a),11*sin(a)
        loft([[(x+r*cos(i*1.25),y+r*sin(i*1.25),0) for i in range(5)],
              [(x+r*.59*cos(i*1.25),y+r*.57*sin(i*1.25),r*(1+.4*sin(i+j))) for i in range(5)]],
             [dust,concrete,iron][j%3],0)

def barrel(x,end):
    # Fold the rim back down the bore. No cap across the opening.
    n=24
    profile=[(9,2.45,metal),(11,2.49,brass),(15.8,2.21,iron),(16.5,2.17,metal),
             (17,1.62,metal),(end-3,1.6,casting),(end-1.3,1.6,metal),
             (end-1.1,1.86,iron),(end-.24,1.9,metal),(end,1.75,steel),
             (end,1.28,metal),(end-.46,1.24,iron),(end-2,1.22,black),(16,1.19,black)]
    vs=[]
    for y,r,m in profile:
        for j in range(n):
            a=j*2*pi/n
            vs.append(pos+T@Vector((x+r*cos(a),y,3.65+r*sin(a)))*PX)
    faces=[(i,i+n,i+n+1 if i%n<n-1 else i+1,i+1 if i%n<n-1 else i-n+1)
           for i in range(len(vs)-n)]
    obj=mesh_object('bore',vs,faces,None,True)
    for y,r,m in profile[1:]:obj.data.materials.append(m)
    for poly in obj.data.polygons:poly.material_index=poly.index//n
    for y,r,m in [(8,2.6,iron),(11,2.55,brass),(14,2.44,metal),(16,2.43,rust),(19,1.77,iron)]:
        pipe(x,y,3.65,r,.65,m,1)

def head(f):
    pipe(0,0,.16,6.8,1.45,black)
    # Flatten the front arc to make the dark mouth of the mantlet.
    rings=[]
    for z,w,h in [(.05,6.85,6.7),(1,7.66,7.9),(3.8,8.75,9.3),(5.5,8.59,9.1),
                  (7.6,7.3,8.4),(9,5.82,7.4),(9.55,4.98,6.4)]:
        rings.append([(w*cos(j*pi/16),min(4.05,-1.15+h*sin(j*pi/16)),z) for j in range(32)])
    dome=loft(rings,casting,0)
    for face in list(dome.data.polygons)[2:]:face.use_smooth=True
    box(0,4.42,4.16,11.6,.88,7.3,black)
    for i in (-1,1):
        rod((i*5.97,8,.65),(i*5.67,7,8.2),.65,metal)
        rod((i*5.7,4,8.25),(i*5.64,7.2,8.25),.56,steel)
    for z in (.69,8.14):
        box(0,6,z,12.2,3.55,.8,metal)
        rod((-5.8,7.78,z),(5.8,7.78,z),.26,steel)
    for i in (-1,1):
        panel([(i*2.72,7.6,8.55),(i*6,7.74,8.56),(i*6,3.9,9.18),(i*3.62,4,9.21)],
              (0,0,.32),paints[1])
    pipe(0,-1.4,9.55,3.44,.61,black)
    pipe(0,-1.4,10,3.22,.65,steel)
    pipe(0,-1.4,10.37,2.87,.26,casting)
    box(0,-3.92,10.67,2.57,1.05,.75,iron)
    for i in range(6):
        a=i*pi/3
        pipe(2.56*cos(a),-1.4+2.56*sin(a),10.57,.3,.34,brass,n=6)
    # The roll rests on a folded blue steel rack under its straps.
    panel([(-6.5,-11.28,.31),(6.5,-11.28,.31),(6,-12.41,4.82),(-6,-12.41,4.37)],
          (0,-.44,.1),paints[0])
    for sign in (-1,1):
        panel([(sign*6.1,-12,.42),(sign*9.6,-8.5,1.59),(sign*9.85,-8.87,5.63),(sign*6.13,-12,4.6)],
              (.39*sign,-.35,0),paints[1])
    # Closed sloping bed, welded to the rear return of each shield.
    slab([(0,-8.71,.44,12.84,5.8,.68),(0,-8.69,4.46,16.1,6.91,1.8)],blue)
    for sign in (-1,1):
        panel([(sign*6.2,-12.39,4.38),(sign*9.89,-9,5.48),
               (sign*8.54,-6.1,6.63),(sign*5.42,-8,6.27)],(0,0,.43),paints[0])
    def sag(x):return 6.12+.032*x*x
    loft([[(x,-9.04+(2.11+.18*sin(x*3+j))*cos(j*pi/6),sag(x)+(2.4+.21*cos(x+j))*sin(j*pi/6))
           for j in range(12)] for x in range(-6,7)],khaki)
    for i in (-1,1):
        pipe(i*3.8,-9.04,sag(3.8),2.52,.94,strap,0)
        box(i*3.8,-10.48,sag(3.8)+2,1.35,.78,.51,brass)
        pipe(i*6.1,-9.04,sag(6),1.46,.3,strap,0)
        pipe(i*6.3,-9.04,sag(6),.95,.28,khaki,0)
        # Freestanding folded shields. The upper return flares over the side,
        # leaving daylight above the casting and an exposed circular roof.
        def cheek(row,j):
            x,y,z=[[(6.4,-8,1),(8.48,0,.63),(6.3,8,1.3)],
                   [(9.84,-9.3,4.87),(11.08,.2,6.26),(9.95,9.37,6.15)],
                   [(4.35,-8.62,9.35),(4.94,0,10.64),(4.88,8.28,10.76)]][row][j]
            return (i*(x-.34*i),y*(1-.055*i),z-.32*i)
        for j in range(2):
            for row in range(2):
                panel([cheek(row,j),cheek(row,j+1),cheek(row+1,j+1),cheek(row+1,j)],
                      (.61*i,0,.41),paints[0 if row else 1],(j*.5,0,(j+1)*.5,1))
            a,b=[Vector(cheek(2,k)) for k in (j,j+1)]
            line([a.lerp(b,l/7)+Vector((i*.38,0,.39+.19*sin(8*l+j))) for l in range(8)],.19,rust)
            pipe(*(a.lerp(b,.24)+Vector((i*1,0,.33))),.43,.44,brass,n=6)
        # Folded rear and front returns leave the centre of the gun port open.
        for j in (0,2):
            p,q,r=[Vector(cheek(h,j)) for h in range(3)]
            corner=Vector((i*5.95,-9.67 if j==0 else 8.9,3.88))
            panel([p,q,r,corner],(.32*i,.26*(j-1),0),paints[0])
        x=i*2.65
        end=27.56+.97*i
        pipe(x,6.9,3.65,2.48,4.6,iron,1)
        barrel(x,end)
        if f<2:
            length=[9.71,4.95][f]
            for j in range(6):
                a=j*pi/3
                r=(2.45 if f==0 else 1.55)
                def ring(y,s,off):
                    return [(x+off*cos(a)+s*sin(k*pi/4),y,3.65+off*sin(a)+s*cos(k*pi/4)) for k in range(8)]
                loft([ring(end-.15,.88,0),ring(end+length*.36,r*.61,r*.52),
                      ring(end+length*(1 if j==0 else .67+.14*sin(j)),.04,r*(.2 if j==0 else 1.15))],
                     hot if j==0 else fire,0)

def scene(preview):
    global pos,T,trim
    sc=reset()
    short_shadows()
    paint()
    items=BASE[:4]+([HEAD[d*3+2] for d in (0,4,8,10)] if preview else HEAD)
    for col,(t,f) in enumerate(items):
        pos=ground(col%13*W+X,col//13*H+Y+(floor if col<4 else 0))
        if col<4:
            T=Matrix.Diagonal((.975,.93,.905 if col==0 else 1)) @ Matrix.Rotation(math.radians(-23),3,'Z')
            base(col)
            continue
        if col==4:
            trim=trim.copy()
            enamel(True)
        d=(t-636)//4
        a=d*pi/8
        # The source foreshortens depth more than the standard 50 degree camera.
        dx,dy=[(0,18),(8.1,17),(16.65,15.7),(26.2,9.6),(28,0),
               (26.2,-10.5),(16.65,-15.7),(9,-17),(0,-18.65)][min(d,16-d)]
        T=Matrix(((cos(a),dx*(1 if d<=8 else -1)/28,0),
                  (-sin(a)*(.612 if min(d,16-d) in (3,4,5,6) else .75),dy/(28*SE),0),(0,0,.59 if min(d,16-d) in (3,4,5) else .74)))
        head(f)
    w=min(13,len(items))*W
    mesh_object('floor',[(-4,-9.8,0),(4*W*PX,-9.8,0),(4*W*PX,15,0),(-4,15,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,H if preview else 4*H,4)
    render(sc,NAME+'_'+STEP+'.png',3 if preview else 4,transparent=True)

if STEP=='preview':
    scene(True)

if STEP=='render':
    scene(False)
    with open(HD+'.fx','w') as out:
        for x,y,k in fx:
            print('weld %.2f %.2f %d'%(x,y,k),file=out)

def pack():
    sheet=load(OUTFILE+'render.png',vivid=1.08,contrast=1.16,blue=.36)
    def cell(j):
        y,x=j//13*4*H,j%13*4*W
        return sheet[y:y+4*H,x:x+4*W]
    y,x=np.mgrid[:4*H,:4*W]/4
    y-=Y
    x-=X
    for j in range(4):
        c=cell(j)
        fade=np.clip(np.minimum.reduce([x+23,27-x,27-y,y+26])/4,0,1)
        # Fade the end of the cast shadow beyond the feet.
        fade*=1-np.clip((246-c[:,:,3].astype(float))/64,0,1)*np.clip((np.hypot(x,y-11)-14)/6,0,1)
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
    # Composite the placement ghost before adding ground. Keep alpha uniform.
    ghost=cell(3).copy()
    gun=np.roll(cell(4+3*10+2),tuple(np.rint(attachment()[::-1]*4).astype(int)),axis=(0,1))
    ghost[gun[:,:,3]>120]=gun[gun[:,:,3]>120]
    ghost[ghost[:,:,3]<205]=0
    ghost[:,:,:4]=np.rint(ghost[:,:,:4]*.5)
    c=cell(3)
    rng=np.random.default_rng(12)
    grain=rng.normal(size=x.shape)
    clods=sum(np.roll(grain,(j,i),(0,1)) for j in range(-2,3) for i in range(-2,3))/5
    r=np.hypot(x/26,(y-16)/15)
    dirt=np.clip((1-r+.06*clods+.04*grain)*3.3,0,.94)
    dirt*=np.clip((1.09-r)*3.55,0,1)
    earth=np.clip([48,91,139]+(grain*16+clods*8+7*np.sin(x*.7+y*.4))[...,None],0,255)
    # Small broken stones sit inside the feathered soil. Their upper left
    # facets catch light and the cast shadows disappear towards the fringe.
    for _ in range(106):
        px,py=rng.uniform(-23,23),rng.uniform(11,29)
        if np.hypot(px/26,(py-16)/15)>.99:continue
        ix,iy=round(4*(px+X)),round(4*(py+Y))
        zone=np.s_[iy-5:iy+6,ix-5:ix+6]
        u,v=x[zone]-px,y[zone]-py
        size=rng.uniform(.24,.76)
        stone=(np.abs(u+.27*v)+np.abs(v)*1.42)<size
        field=earth[zone]
        field[(np.hypot(u-.18,v-.13)<size*.94)]*=.63
        field[stone]=np.array([85,114,145])+np.where((u+v)[stone,None]<0,24,-16)
    a=dirt*(1-c[:,:,3]/255)
    c[:,:,:3]=np.rint(c[:,:,:3]+earth*a[...,None])
    c[:,:,3]=np.rint(c[:,:,3]+a*255)
    p=Pack()
    for j,(t,f) in enumerate(BASE[:4]+HEAD):
        p.add(NAME,12,t,8 if t==860 else (t-892)//4 if t>=892 else (t-636)//4,
              f,sheet,j%13,j//13,(W,H),(X,Y))
    p.add(NAME,12,988,8,0,ghost,0,0,(W,H),(X,Y))
    p.save(NAME)

if STEP in ('pack','render'):
    pack()

def bitmap(path):
    tmp=OUTFILE+'ref.bmp'
    subprocess.run(['sips','-s','format','bmp',path,'--out',tmp],check=True,stdout=subprocess.DEVNULL)
    raw=open(tmp,'rb').read()
    w,h=struct.unpack_from('<ii',raw,18)
    n=struct.unpack_from('<I',raw,10)[0]
    c=struct.unpack_from('<H',raw,28)[0]//8
    a=np.frombuffer(raw,np.uint8,abs(h)*w*c,n).reshape(abs(h),w,c)
    return a[::1 if h<0 else -1]

def compare(old,new):
    views=(0,4,8,10)
    samples=[]
    for version,records in [('old',old),('new',new)]:
        buf=bytearray(20+36*len(views))
        pictures=[]
        for index,d in enumerate(views):
            canvas=np.zeros((288,264,4),float)
            team=np.zeros((288,264),float)
            for q in [(860,0),(636+d*4,2)]:
                ox,oy,p,key=frame(*q)
                i,j,c,mask=records[key]
                sx,sy=132+i-4*ox,156+j-4*oy
                if q[0]!=860:
                    dx,dy=np.rint(4*attachment()).astype(int)
                    sx+=dx
                    sy+=dy
                dst=canvas[sy:sy+len(c),sx:sx+c.shape[1]]
                tm=team[sy:sy+len(c),sx:sx+c.shape[1]]
                a=c[:,:,3]/255.
                dst[:]=c+dst*(1-a[...,None])
                tm[:]=mask*a+tm*(1-a)
            solid=canvas[:,:,3]>242
            print(version,d,'team %.1f%%'%(100*(team[solid]>128).mean()))
            struct.pack_into('<2iI',buf,44+36*index,264,288,len(buf))
            buf+=np.clip(canvas,0,255).astype(np.uint8).tobytes()
            pictures.append(np.clip(canvas[:,:,2::-1]+[207,171,118]*(1-canvas[:,:,3:]/255),0,255).astype(np.uint8))
        with open(OUTFILE+version+'.samples','wb') as file:file.write(buf)
        samples.append(np.hstack(pictures))
    ref=bitmap(D+'gameview.png')[:,:,2::-1]
    canvas=np.full((2304,3648,3),[224,223,225],np.uint8)
    canvas[60:1084,:1536]=ref
    for j,p in enumerate(pictures):
        x,y=1536+1056*(j%2),1152*(j//2)
        canvas[y:y+1152,x:x+1056]=p.repeat(4,0).repeat(4,1)
    rows=np.vstack(samples)
    canvas[1216:1792,240:1296]=rows
    canvas[1880:2168,504:1032]=rows.reshape(288,2,528,2,3).mean((1,3))
    K.png(OUTFILE+'wasteland.png',3648,2304,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',OUTFILE+'wasteland.png','--out',D+'wasteland.jpg'],check=True)

def records(path):
    data=open(path,'rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,53)
    rec={}
    for i in range(53):
        h,w,v,m,x,y,c,r,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,r*c*4,o).reshape(r,c,4)
        mask=np.frombuffer(data,np.uint8,r*c,o+r*c*4).reshape(r,c)
        rec[w,v,h,m]=x,y,px,mask
    assert set(rec)=={frame(*q)[3] for q in ALL}
    return rec

def check():
    rec=records(HD+'.hds')
    if os.path.exists(OUTFILE+'pass1.hds'):
        old=records(OUTFILE+'pass1.hds')
        assert old.keys()==rec.keys()
        changed=[q for q in ALL if any(not np.array_equal(x,y) for x,y in zip(old[frame(*q)[3]],rec[frame(*q)[3]]))]
        print('changed sprites',len(changed))
        compare(old,rec)
    assert not any(B+764+4*d in L.ptr for d in range(16))
    assert len([i for i,k in L.h.items() if B<i<L.tab('MOBD')[13] and k==b'TRPS'])==53
    # Count only solid pixels after compositing. Exclude the feathered soil.
    for d in range(16):
        team=np.zeros((320,320),float)
        opaque=np.zeros_like(team)
        for q in [(860,0),(636+d*4,2)]:
            x,y,p,key=frame(*q)
            i,j,c,m=rec[key]
            u,v=160+i-4*x,176+j-4*y
            if q[0]!=860:
                dx,dy=(4*attachment()).astype(int)
                u+=dx
                v+=dy
            area=np.s_[v:v+len(c),u:u+c.shape[1]]
            a=c[:,:,3]/255
            team[area]=m*a+team[area]*(1-a)
            opaque[area]=a+opaque[area]*(1-a)
        share=(team[opaque>.99]>128).mean()
        assert frame(700+4*d,0)[3]==frame(636+4*d,2)[3]
        delta=np.linalg.norm(attachment()-[0,floor-bearing_height*math.cos(math.radians(50))])
        print('direction',d,'bearing error %.3f, blue %.1f%%'%(delta,100*share))
        assert delta<1
    welds=[line.split() for line in open(HD+'.fx')]
    def tile(q,old=False,assembled=False,red=False):
        t,f=q
        w,h=(264,312) if assembled else (264,216) if t<764 else (320,320)
        a=np.full((h,w,3),(207,171,118),np.uint8)
        ox,oy=w//2,h//2
        if assembled:oy+=12
        elif t<764:
            x,y,p,_=frame(t,f)
            ox+=4*x-2*p.shape[1]
            oy+=4*y-2*p.shape[0]
        for s in ([(860,0),q] if assembled else [q]):
            x,y,p,key=frame(*s)
            sx,sy=ox-4*x,oy-4*y
            if assembled and s==q:
                dx,dy=attachment()
                sx+=int(dx*4)
                sy+=int(dy*4)
            if old:
                z=p.repeat(4,0).repeat(4,1)
                dst=a[sy:sy+len(z),sx:sx+z.shape[1]]
                dst[z>0]=PAL[z[z>0]]
                continue
            i,j,c,mask=rec[key]
            if not assembled:
                # Omit scattered ochre pixels and the translucent dirt/shadow fringe.
                src=bounds((p>0)&((p<128)|((p>=159)&(p<=167))) if t==860 else p>0)
                dest=(bounds(c[:,:,3]>(100 if t==988 else 253 if t==860 else 243))+[i,j,i,j])/4
                if np.max(abs(src-dest))>2:print('bbox',q,src,dest)
                assert ((mask>128)&(c[:,:,3]>100)).any()
                if t==988:
                    assert 126<=c[:,:,3].max()<=128
            rgb=c[:,:,2::-1].astype(int)
            alpha=c[:,:,3:].astype(int)
            if red:
                weights=[2,3,1]
                target=np.minimum(alpha,(rgb@weights)[:,:,None]*PAL[26]//(PAL[10]@weights))
                rgb+=np.trunc((target-rgb)*mask[:,:,None]/255).astype(int)
            sx+=i
            sy+=j
            dst=a[sy:sy+len(c),sx:sx+c.shape[1]]
            assert dst.shape==rgb.shape,(q,sx,sy,c.shape)
            dst[:]=np.clip(rgb+dst*(1-alpha/255),0,255)
        if not old and not assembled:
            for kind,x,y,k in welds:
                if t!=892+int(k)*4:continue
                u,v=ox+round(float(x)*4),oy+round(float(y)*4)
                assert kind=='weld' and int(k) in (1,2)
                assert c[v-sy,u-sx,3]>200
                a[v-8:v+9,u-1:u+2]=a[v-1:v+2,u-8:u+9]=(255,70,10)
        return a
    def half(im):
        h,w=im.shape[:2]
        return im.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    pic=np.full((1508,1600,3),(207,171,118),np.uint8)
    for j,q in enumerate(ALL):
        x,y=(320*j,0) if j<5 else ((j-5)%6*264,168+(j-5)//6*108)
        pair=half(np.hstack([tile(q,True),tile(q)]))
        pic[y:y+len(pair),x:x+pair.shape[1]]=pair
        label(pic,x+4,y+3,'%d-%d'%q)
    for d in range(16):
        x,y=d%8*200,1032+d//8*238
        im=tile((636+4*d,2),assembled=True,red=d>=8)
        pic[y:y+468//2,x:x+198]=half(np.repeat(np.repeat(im,3,0),3,1).reshape(468,2,396,2,3).mean((1,3)))
    diag=np.hstack([tile((636+4*d,2),assembled=True) for d in (2,6,10,14)])
    diag=diag.repeat(2,0).repeat(2,1)
    K.png(OUTFILE+'diagonals.png',diag.shape[1],len(diag),diag.tobytes())
    K.png(OUTFILE+'check.png',1600,len(pic),pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',OUTFILE+'check.png','--out',D+'check.jpg'],check=True)

if STEP=='check':
    check()
