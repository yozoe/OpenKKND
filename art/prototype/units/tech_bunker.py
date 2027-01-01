"""Neutral rising vault. Run reference in Python, then preview, render and pack in queued Blender."""
import os, sys, struct, subprocess
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='tech_bunker'
DESIGN=K.R+'art/design/'+NAME+'/'
STEP=sys.argv[-1]
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[9]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
# Slot 8 in each lookup. Closed, rising/opening (last held), open and dim and bright trefoil.
TABLES={380:[0],444:[0,1,2,3,4,5,6,7,7],508:[7],252:[8,8,9,9]}
FRAMES=[(444,f) for f in range(8)]+[(252,0),(252,2)]

def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    im=L.u(p+12)
    w,h,px,_,_=L.sprite(im)
    return (*struct.unpack_from('<ii',L.d,p),np.frombuffer(px,np.uint8).reshape(h,w),im)

def label(a,x,y,s):
    for c in s:
        if c!=' ':
            bits=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,1040][int(c) if c!=':' else 10]
            m=np.array(list(f'{bits:015b}')).reshape(5,3)=='1'
            a[y:y+15,x:x+9][m.repeat(3,0).repeat(3,1)]=32
        x+=13

if STEP=='reference':
    a=np.full((3*696,3*600,3),189,np.uint8)
    for i,(t,f) in enumerate(FRAMES):
        ox,oy,p,im=frame(t,f)
        x=i%3*600+12 if i<8 else 1310
        y=i//3*696+30 if i<8 else 1550+(i-8)*220
        label(a,x,y-22,['380:0 444:0','444:1','444:2','444:3','444:4','444:5','444:6','444:7 444:8 508:0','252:0 252:1','252:2 252:3'][i])
        q=p.repeat(6,0).repeat(6,1)
        a[y:y+len(q),x:x+q.shape[1]][q>0]=PAL[q[q>0]]
        u=L.u(L.u(B+t)+4+4*f)
        print(i,struct.unpack_from('<17i',L.d,L.u(u+24)) if i<4 else '')
    K.png(DESIGN+'original.png',a.shape[1],len(a),a.tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi,radians
W,H,A,D=136,136,64,62
PATH=OUT+'/'+NAME+'_'

# Linear albedo in model space, before the lift clips the walls or the doors rotate.
def weather(m,kind,edge=None):
    nt=m.node_tree
    if nt.nodes.get('Weather'):return
    gate=edge is not None
    n=512 if gate else 896
    rng=np.random.default_rng(520+kind)
    y,x=(np.indices((n,n),dtype=np.float32)+.5)/n
    def noise(w,h):
        a=rng.standard_normal((h+1,w+1))
        u,v=x*w,y*h
        i,j=u.astype(int),v.astype(int)
        return sum(a[j+b,i+c]*(1-abs(u-i-c))*(1-abs(v-j-b)) for b in range(2) for c in range(2))
    clip=lambda a:np.clip(a,0,1)
    grit=noise(n,n)
    if gate:
        u,v=x*32-16,y*36-34
        d=v-np.interp(u,*zip(*edge))
        streak=noise(150,6)
        value=1+.19*noise(6,6)+.094*streak+.22*grit+.15*noise(57,43)
        for j in range(47):
            a,b=rng.uniform(-11,11),rng.uniform(-24,-1)
            r=abs(u-a+(v-b)*rng.uniform(-.13,.13))
            value+=rng.uniform(-.7,1.2)*clip(1-r/.24)*clip(1-abs(v-b)/rng.uniform(.7,9))
        # Broad, shallow impact dimples with an off-centre lip.
        for a,b in ([(4,-10),(-6,-21)] if kind==1 else [(-3,-13),(8,-19)]):
            t=(u-a+.22*(v-b))/3
            r=t*t+((v-b)/2.1)**2
            value+=1.05*t*np.exp(-r)-.17*np.exp(-r*2)
        rgb=value[...,None]*[.081,.078,.079]
        rust=clip(1.05-np.minimum.reduce([d,12-abs(u),-v])*.68+.65*streak+.48*noise(29,31)+.34*grit)
        rgb+=(np.array([.165,.066,.024])-rgb)*rust[...,None]*.82
        stripe=np.where(((u-.76*v)//2.6%2)[...,None],[.218,.132,.032],[.018,.016,.013])
        paint=clip(2.6*(2.65-d+.24*noise(43,23)))*clip(.62+.72*noise(24,29)+.29*grit+.22*streak)
        rgb+=(stripe-rgb)*paint[...,None]
    else:
        u,v=x*96-48,y*96-6
        value=1+.28*noise(10,8)+.15*noise(36,34)+.21*grit+.11*noise(181,174)
        flow=noise(105,6)+.38*noise(260,14)
        if kind==3:
            water=sum(np.exp(-np.maximum(h-v,0)/length)*(v<h) for h,length in [(13,7),(51,13),(69,6),(59,5),(21,5)])
            value-=.61*water*clip(.48+.39*flow)
            mud=clip((12-v+3.6*noise(13,5)+2.9*flow+1.4*grit)/5)
            rgb=value[...,None]*[.267,.254,.237]
            rgb+=(np.array([.197,.098,.039])*value[...,None]-rgb)*mud[...,None]*.75
        else:
            # Runoff on both visible slopes, washed out towards the cornice.
            for cross,along in ((u,v),(v,-u)):
                wet=clip((abs(cross)-1)/2)*clip((12-abs(cross))/2)*clip((-along-12)/2)*clip((along+22)/8)
                value-=wet*clip(.58+.45*np.sin(2*cross)+.26*noise(90,60))
            rgb=value[...,None]*[.211,.205,.193]
    im=bpy.data.images.new(m.name+' patina',n,n,float_buffer=True)
    im.colorspace_settings.name='Non-Color'
    rgba=np.ones((n,n,4),np.float32)
    rgba[...,:3]=np.maximum(rgb,.004)
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    node=nt.nodes.new('ShaderNodeTexImage')
    node.name='Weather'
    node.interpolation='Linear'
    node.image=im
    mx=next(q for q in nt.nodes if q.type=='VECT_MATH')
    nt.links.new(node.outputs[0],mx.inputs[0])

def model(k,col):
    # Local x across the entrance, -y out along the ramp. Fit the two
    # roof diagonals separately to the slightly skewed original projection.
    rng=np.random.default_rng(901)
    drop=13*max(0,3-k)/CE
    parts={}
    group=Matrix.Identity(4)
    def mat(name,c,metal=.24):
        m=material(name,c,.78,metal,.34,16,.16)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.24
        return m
    roof=mat('ash',(.208,.203,.197),0)
    trim=mat('ribs',(.239,.215,.188),0)
    rim=mat('edge',(.205,.19,.168),.46)
    steel=mat('steel',(.072,.068,.071),.4)
    weather(trim,3)
    weather(roof,4)
    bar=mat("oxidised rebar",(.058,.025,.013),.36)
    door=None
    black=mat('seals',(.017,.015,.014))
    void=mat('vault',(.002,.004,.008),0)
    void.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
    rust=mat('rust',(.17,.055,.019))
    red=mat('signal'+str(k==8),(.135,.007,.002))
    bs=red.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(1,.012,.001,1)
    bs.inputs['Emission Strength'].default_value=1.8 if k==8 else 0

    def solid(points,faces,m,b):
        p=[group@Vector(v) for v in points]
        if max(v.z for v in p)<=drop:return
        verts,polys,uv=parts.setdefault((m,b),([],[],[]))
        for (x,y,z),local in zip(p,points):
            if m==door:uv.append(((local[0]+16)/32,(local[1]+34)/36))
            elif m==trim:uv.append(((x+y+48)/96,(z+6)/96))
            else:uv.append(((x+48)/96,(y+48)/96))
        n=len(verts)
        for x,y,z in p:
            # The lift emerges through a fixed ground plane.
            v=ground(A+col*W+.90*x+.56*y,D+11.55+.32*x-.64*y)
            v.z=max(.01,z-drop)*PX
            verts.append(v)
        polys.extend(tuple(i+n for i in face) for face in faces)

    def loft(lower,upper,m,b=.16):
        n=len(lower)
        solid(lower+upper,[tuple(reversed(range(n))),tuple(range(n,2*n))]+
              [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],m,b)

    def plate(poly,z,h,m,b=.16):
        loft(*[[(x,y,t) for x,y in poly] for t in (z,z+h)],m,b)

    def rect(x,y,w,l):
        return [(x+i*w/2,y+j*l/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]

    def box(x,y,z,w,l,h,m,b=.16):
        plate(rect(x,y,w,l),z-h/2,h,m,b)

    def disk(x,y,z,r,m,h=.24):
        plate([(x+r*cos(i*pi/6),y+r*sin(i*pi/6)) for i in range(12)],z,h,m,.055)

    def chip(x,y,z,w,l,m):
        poly=[]
        for i in range(10):
            a=i*pi/5
            r=rng.uniform(.19,.65)
            poly.append((x+w*r*cos(a),y+l*r*sin(a),z))
        solid(poly,[tuple(range(10))],m,0)

    def transform(x,y,z,angle=0):
        return Matrix.Translation((x,y,z))@Matrix.Rotation(radians(angle),4,'X')

    grey=mat('grey',(.24,)*3)
    stain=mat('water',(.087,.074,.063),0)
    ash=mat('exposed',(.132,.123,.112),0)
    pale=mat('chalk',(.36,.33,.29),0)
    def mark(points,z,m):
        solid([(x,y,z) for x,y in points],[tuple(range(len(points)))],m,0)

    def scar(path,z,width,m):
        for (a,b),(c,d) in zip(path,path[1:]):
            r=width*.5/math.hypot(c-a,d-b)
            u,v=(d-b)*r,(a-c)*r
            mark([(a-u,b-v),(a+u,b+v),(c+u,d+v),(c-u,d-v)],z,m)

    def fracture(path,z,w=.17):
        for j,(a,b) in enumerate(zip(path,path[1:])):
            mid=((a[0]+b[0])*.5+rng.uniform(-.48,.48),(a[1]+b[1])*.5)
            r=w*(1-.65*j/len(path))
            scar([a,mid,b],z,r,stain)
            if j%3!=1:
                scar([(x+.14,y-.04) for x,y in (mid,b)],z+.007,r*.74,pale)

    def run(x,y,z,length,w):
        for j,m in enumerate((ash,stain,rust)):
            l=length*(1-.23*j)
            a=x+w*j*.11
            r=w*(1-.34*j)
            mark([(a-r,y),(a-r*.43,y-l*.37),(a+.12,y-l),(a+r*.58,y-l*.26),(a+r,y)],z+j*.014,m)

    def rod(points,r,m):
        for a,b in zip(points,points[1:]):
            v=(Vector(b)-Vector(a)).normalized()
            u=v.orthogonal().normalized()
            ring=[r*(u*cos(i*pi/4)+v.cross(u)*sin(i*pi/4)) for i in range(8)]
            loft(*[[Vector(t)+q for q in ring] for t in (a,b)],m,0)

    # Cast core, dark recess and two interrupted projecting concrete courses.
    box(0,2,32,39,34,64,void)
    box(0,-18,3,40,5,6,trim)
    box(0,-18.7,65.7,40,3.5,6.6,trim)
    for s in (-1,1):
        box(s*17.5,-18,34,5,5,68,trim,.35)
        box(s*14.9,-17.9,34,1.2,3.5,58,steel)
        box(s*14,-16.8,34,.8,2,58,rim)
        box(s*19,0,32,2,40,64,trim)
        box(s*19,0,65,2,40,6,trim)
        for z in (17,55):
            if s==1 and z==55 and k:
                box(19,-18.5,z,7.6,8,9,trim,.32)
                box(19,6,z,7.6,33,9,trim,.32)
                box(18.9,-12.5,z-2,6.4,5,3.6,ash)
                for j in range(12):
                    disk(rng.uniform(20,21.4),rng.uniform(-14.7,-10.3),54,.78,stain if j%2 else ash,rng.uniform(.4,2.5))
                for x in (20.7,22.15):
                    rod([(x,-16,57),(x+.55,-14,60.3),(x+.94,-12.9,60.9),(x+.25,-11,58.4),(x,-9,57)],.235,bar)
                for y in (-14,-12):
                    rod([(19,y,57),(21,y,59.9),(23.5,y+.2,59.5),(23.28,y-.36,55),(22,y-.4,53)],.24,bar)
            else:
                box(s*19,0,z,7.6,45,9,trim,.35)
        group=Matrix.Rotation(s*pi/2,4,'Z')@transform(0,-20,0,90)
        for x in (-15,-5,6,14):
            scar([(x,1),(x,67)],.028,.19,ash)
            run(x,51,.06,rng.uniform(8,21),rng.uniform(.7,1.6))
            run(x+2,67,.06,7,.7)
        for z in (13,51):
            for x in (-18,-11,-8,3,15):
                run(x,z,.09,rng.uniform(2,8),1.2)
        fracture([(-14,51),(-13,46),(-14,44),(-12,41),(-12.5,39),(-10,35)],.15)
        fracture([(-12,41),(-10,41.4),(-8,40)],.15,.105)
        mark([(1,21),(3,28),(7,31),(9,30),(13,36),(15,28),(14,21)],.16,stain)
        for j in range(38):
            a=rng.uniform(3,14)
            chip(a,rng.uniform(21.5,25+a*.55),.18,2.6,3.5,ash if j%3 else trim)
        fracture([(12,32),(12.8,36),(12.4,37),(13,38),(11,40),(13,41.4),(12.6,42),(15,45),(14,49)],.21)
        for z in (17,55):
            for j in range(9):
                x=rng.uniform(-21,21)
                if z==55 and s==1 and -16<x<-9:continue
                chip(x,z+4.05,2.84,2.8,rng.uniform(.4,1.9),pale if j%3 else ash)
                if j%6==0:run(x,z+3.3,2.86,6,.39)
        for z in (17,55):
            box(s*19,-22.49,z,7.28,.28,8.68,roof,.12)
        group=transform(0,-20.5,0,90)
        for z in (14,51,67):
            run(s*18,z,.09,12,1.2)
            run(s*16,z,.09,6,.46)
        for z in (17,55):
            chip(s*19,z+3,2.18,5,1.4,pale)
            chip(s*17,z-2.9,2.18,2.5,1.3,ash)

        group=Matrix.Identity(4)
    rng=np.random.default_rng(383)
    loft(*[[(x,y,z-(4 if x<0<y else 0)) for x,y in rect(0,0,40,40)] for z in (68,72)],trim,.28)
    loft(*[[(x,y,z-(4 if x<0<y and w==40 else 0)) for x,y in rect(0,0,w,w)] for w,z in [(40,72),(17,83)]],roof,.24)
    for j in (0,1):
        group=Matrix.Rotation(j*pi/2,4,'Z')@transform(0,-20,72,math.degrees(math.atan2(11,11.5)))
        for x in (-12,0,12):
            scar([(x,0),(x,15.8 if not x else 10.7)],.05,.23,ash)
        for s in (-1,1):
            x=s*5.95
            box(x,9.2,.08,10.8,3.85,.46,ash)
            box(x,9.2,.31,10.04,3.08,.22,void,.06)
            box(x,7.45,.39,11,.37,.52,trim)
            for u in (-4.9,-3,3.9,5):
                run(x+u,7,.07,rng.uniform(3,7),rng.uniform(.24,.81))
            for a,l in ((3,1.2),(14,3.6)) if s>0 else ((7,2.1),):
                chip(s*a,.53,.08,l*1.3,1.85,ash)
                chip(s*a+.31,.34,.09,l*.85,1.1,stain)
                chip(s*a-.34,.83,.1,l*.64,.47,pale)
        if j==0:
            mark([(-18,.2),(-15,5),(-11,5.7),(-8,3),(-6,.2)],.13,stain)
            for i in range(28):
                chip(rng.uniform(-15,-9),rng.uniform(.6,4.4),.16,2.3,2,ash if i%2 else trim)
            fracture([(-9,3),(-6,3.5),(-4,5),(0,4),(2,6)],.18)
        fracture([(14,.4),(13,3),(11,4),(11,7)],.14,.14)
    group=Matrix.Identity(4)
    box(0,0,83.4,17.5,17.5,1.3,ash)
    box(0,0,84.45,16.5,16.5,1.1,roof,.32)
    # A thin annular gap separates the hub from three unbroken sectors.
    for a in (15,135,255):
        arc=np.radians(np.linspace(a-30,a+30,18))
        mark([(r*cos(b),r*sin(b)) for r,angles in [(5.24,arc),(2.17,arc[::-1])] for b in angles],85.09,red)
        for i in range(11):
            b=rng.choice(arc)
            chip(5.04*cos(b),5.04*sin(b),85.13,.66,.64,roof)
    disk(0,0,85.06,1.29,red,.1)
    # Two mating leaves. Both profiles are sampled from the same broken line.
    rng=np.random.default_rng(553)
    i=max(0,min(k,7)-3)
    edge=[(-14.4,0),(-11,.4),(-8,-.4),(-5,.5),(-3,-2.6),(1,-3.6),(3,-3.2),(5,.4),(9,-.6),(12,.35),(14.4,0)]
    def seam(x):
        for (a,b),(c,d) in zip(edge,edge[1:]):
            if a<=x<=c:return b+(d-b)*(x-a)/(c-a)
    for upper in (False,True):
        if not k:continue
        if upper:
            group=transform(0,-19.95+[0,7,12,14,16][i],62,[90,58,37,16,0][i])
        else:
            group=transform(0,-19.95,6,[-90,-70,-48,-36,9.35][i])@Matrix.Diagonal((1,[1,1,1.06,1.19,1.085][i],1,1))
        def line(x):
            return -28.7+seam(x) if upper else -26.7-seam(x)
        door=mat('upper' if upper else 'lower',(.08,)*3,.49)
        weather(door,int(upper),[(x,line(x)) for x,_ in edge])
        plate([(x,line(x)) for x,_ in edge]+[(14.4,.7),(-14.4,.7)],-1.53,3.06,door,.24)
        for face in (-1,1):
            z=face*1.59
            for j in range(21):
                x=rng.uniform(-10.8,10.8)
                y=rng.uniform(-22,-2)
                scar([(x,y),(x+rng.uniform(-.48,.48),y+rng.uniform(1,6) if y<-7 else y-4)],
                     z,rng.uniform(.074,.18),(ash,steel,rust,stain)[j%4])
            for s in (-1,1):
                box(s*13,-12.8,z,1.64,25,.32,rim,.09)
                scar([(s*11.8,-.4),(s*11.8,-25)],z,.42,black)
                for y in (-2,-12,-23):
                    disk(s*13,y,z+face*.19-.12,.41,steel,.25)
                    chip(s*11.4,y,z,.86,3,rust)
        group=Matrix.Identity(4)
    for s in (-1,1):
        for z in ((6,62) if k else ()):
            rod([(s*10,-20,z),(s*14,-20,z)],1.74,steel)
            for x in (11,13):
                rod([(s*x,-20,z),(s*(x+.6),-20,z)],1.94,rust)
    if not k:
        box(0,-20,64.3,30,1,7,void)
    for (m,b),(verts,faces,uv) in parts.items():
        ob=mesh_object(m.name,verts,faces,grey if STEP=="block" else m,False)
        if m.node_tree.nodes.get('Weather'):
            layer=ob.data.uv_layers.new()
            for loop in ob.data.loops:
                layer.data[loop.index].uv=uv[loop.vertex_index]
        if b:
            mod=ob.modifiers.new('chamfer','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True

if STEP in ('block','preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP!='render'
    stages=[0,3,5,7] if preview else range(9)
    for col,k in enumerate(stages):
        model(k,col)
    # Ground shadow is projected separately from the footprint when packing.
    camera(sc,W*len(stages),H,4)
    render(sc,NAME+'_'+STEP+'.png',6 if preview else 10,transparent=True)


def jpg(name,a):
    K.png(PATH+name+'.png',a.shape[1],len(a),a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+name+'.png','--out',DESIGN+name+'.jpg'],check=True)

def bitmap(path,width):
    subprocess.run(['sips','-Z',str(width),'-s','format','bmp',path,'--out',PATH+'ref.bmp'],check=True,stdout=subprocess.DEVNULL)
    d=open(PATH+'ref.bmp','rb').read()
    w,h=struct.unpack_from('<ii',d,18)
    bpp=struct.unpack_from('<H',d,28)[0]//8
    a=np.frombuffer(d,np.uint8,offset=struct.unpack_from('<I',d,10)[0]).reshape(abs(h),-1)[:,:w*bpp].reshape(abs(h),w,bpp)[...,2::-1]
    return a[::-1] if h>0 else a

def compare(name,old,new):
    a=np.full((720,2510,3),174,np.uint8)
    ref=bitmap(DESIGN+'gameview.png',620)[:400,:370]
    a[:len(ref),:ref.shape[1]]=ref
    a[:420,380:716]=old[:420]
    a[:420,716:1052]=new[:420]
    for unit,n,x in [('cannon_tower',3,1260),('drillrig',3,1720),('research_lab',0,2220)]:
        d=open(K.R+'bin/HD/'+unit+'.hds','rb').read()
        w,h,o=struct.unpack_from('<2iI',d,44+36*n)
        p=np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4)
        u,v=x-w//2,355-h//2
        dst=a[v:v+h,u:u+w]
        dst[:]=np.clip(p[...,2::-1]+dst*(1-p[...,3:]/255),0,255)
    jpg(name,a)

if STEP=='review':
    STEP='preview'
    stages=[0,3,5,7]
if STEP=='overlay':
    STEP='block'
    stages=[0,3,5,7]
if STEP in ('block','preview'):
    rows=[]
    for k,c in zip(stages,np.split(load(PATH+STEP+'.png',vivid=1.14,contrast=1.15,blue=6),4,axis=1)):
        ox,oy,p,_=frame(444,k)
        old=np.full((4*H,4*W,3),172,np.uint8)
        q=p.repeat(4,0).repeat(4,1)
        u,v=(A-ox)*4,(D-oy)*4
        old[v:v+len(q),u:u+q.shape[1]][q>0]=PAL[q[q>0]]
        new=c[...,2::-1]+172*(1-c[...,3:4]/255)
        rows.append(np.hstack([a[32:460,80:416] for a in (old,new,(old+new)/2)]))
    if STEP=='preview':
        old,new,_=np.split(rows[-1],3,axis=1)
        version=next(i for i in range(1,100) if not os.path.exists(DESIGN+f'surface{i}.jpg'))
        compare(f'adjacent{version}',old,new)
        ref=bitmap(DESIGN+'gameview.png',840)[:576,:492]
        views=[]
        for row in (rows[3],rows[1]):
            pair=np.hstack([row[8:408,x+12:x+324] for x in (0,336)])
            views.append(np.repeat(np.repeat(pair,3,0),3,1)[::2,::2])
        board=np.full((1200,1440,3),174,np.uint8)
        board[:len(ref),:ref.shape[1]]=ref
        board[:,504:]=np.vstack(views)
        jpg(f'surface{version}',board)
    jpg('outline' if STEP=='block' else 'trial',np.vstack(rows[:2] if STEP=='block' else rows).astype(np.uint8))

def pack():
    cells=np.split(load(PATH+'render.png',vivid=1.14,contrast=1.15,blue=6),9,axis=1)
    y,x=np.mgrid[:4*H,:4*W]/4
    y-=D
    x-=A
    # The dock point follows the cap, at y = -4, -17, -30, -43.
    for k,(t,f) in enumerate(FRAMES[:8]):
        a=L.u(L.u(L.u(B+t)+4+4*f)+24)
        assert struct.unpack_from('<3i',L.d,a+32)==(0,0,-256*(4+13*min(3,k)))
    signs=[]
    for src in (cells[8],cells[7]):
        patch=np.zeros_like(src)
        patch[abs(y)<4.01]=np.roll(src,43*4,axis=0)[abs(y)<4.01]
        patch[(x<-7)|(x>=7)|(y>=4)]=0
        signs.append(patch)
    # Preserve the exact concrete and flaked edges around the emissive paint.
    bright,dim=signs
    red=dim[...,2].astype(float)-dim[...,1]
    glow=np.clip((red-12)/57,0,1)
    halo=sum(np.roll(glow,(u,v),axis=(0,1)) for u in range(-3,4) for v in range(-3,4))/49
    bright[...,:3]=np.clip(dim[...,:3]+glow[...,None]*(bright[...,:3].astype(float)-dim[...,:3])+
                               halo[...,None]*[1,13,35],0,255)
    rng=np.random.default_rng(9)
    grit=rng.normal(size=x.shape)
    noise=0
    for scale in (4,11,28):
        u,v=(x+A)/scale*4,(y+D)/scale*4
        a,b=u.astype(int),v.astype(int)
        grid=rng.normal(size=(b.max()+2,a.max()+2))
        noise=noise+sum(grid[b+j,a+i]*(1-abs(u-a-i))*(1-abs(v-b-j)) for i in range(2) for j in range(2))
    radius=np.hypot((x-.5)/47,(y-23)/34)
    earth=np.clip((1.03-radius+.033*noise+.018*grit)*5,0,.96)
    soil=np.clip(np.array([43,92,145])+(noise*9+grit*9)[...,None],0,255)
    fade=np.clip(np.minimum.reduce([x+53,55-x,y+58,63-y])/5,0,1)
    for k,c in enumerate(cells[:8]):
        # Copy the dim trefoil background from the same cap at each lift height.
        shift=4+13*min(k,3)
        q=np.roll(signs[1],-4*shift,axis=0)
        c[q[...,3]>0]=q[q[...,3]>0]
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        # Soft contact and cast shadows. Invert the model's screen basis to
        # project the rectangular shaft and the moving lower leaf onto dirt.
        def footprint(dx,dy,w,front,back):
            u=(.64*(x-dx)+.56*(y-12-dy))/.7552
            v=(.32*(x-dx)-.9*(y-12-dy))/.7552
            dist=np.maximum.reduce([abs(u)-w,front-v,v-back])
            return np.clip(.5-dist/4,0,1)
        shadow=.59*footprint(2+min(k,3)*2,1+min(k,3),21,-21,21)
        shadow=np.maximum(shadow,.69*footprint(0,0,21,-21,21))
        if k>=4:
            reach=[29,40,44,47][k-4]
            shadow=np.maximum(shadow,.57*footprint(2,1,14,-reach,-17))
        # Keep the shadow + dirt layer translucent even at its densest.
        opacity=(1-c[...,3]/255)*fade
        a=opacity*np.maximum(earth,shadow)
        # A ridge of displaced clay and small stones travels out from the shaft.
        rise=min(k,3)/3
        u=(.64*x+.56*(y-11.55))/.7552
        v=(.32*x-.9*(y-11.55))/.7552
        edge=np.maximum(abs(u),abs(v))-21.3-rise*3.5
        ridge=edge-.63*noise
        field=soil.copy()
        field+=((np.exp(-(ridge/2.4)**2)*23-np.exp(-((ridge+2)/1.8)**2)*33))[...,None]
        stones=np.random.default_rng(154)
        for j in range(48):
            r=stones.uniform(.31,1.41)
            u0=stones.uniform(-23,23)
            v0=-stones.uniform(19,26)-rise*2.8
            if j%2:u0,v0=-v0,u0
            cx=.9*u0+.56*v0
            cy=11.55+.32*u0-.64*v0
            ix,iy=int((cx+A)*4),int((cy+D)*4)
            zone=np.s_[iy-9:iy+10,ix-9:ix+10]
            dx,dy=x[zone]-cx,y[zone]-cy
            d=np.hypot(dx+.24*dy,dy*1.38)+grit[zone]*.09
            field[zone][d<r+.32]*=.77
            mask=d<r
            field[zone][mask]=np.array([63,99,139])+(grit[zone]*8-(dx+dy)*31/r)[mask,None]
        c[...,:3]=np.clip(np.rint(c[...,:3]+field*(a*(1-shadow))[...,None]),0,255)
        c[...,3]=np.rint(c[...,3]+a*255)
    # This is a surface-only revision. Keep the approved contour, including
    # subpixel coverage at the junction between the slab and the soil.
    base=open(OUT+'/queue/tech_bunker-v2.hds','rb').read()
    for k,c in enumerate(cells[:8]):
        ox,oy,_,_=frame(*FRAMES[k])
        dx,dy,w,h,o=struct.unpack_from('<4iI',base,36+36*k)
        u,v=(A-ox)*4+dx,(D-oy)*4+dy
        old=np.frombuffer(base,np.uint8,w*h*4,o).reshape(h,w,4)
        dst=c[v:v+h,u:u+w,:4]
        fringe=(old[...,3]!=255)|(dst[...,3]!=255)
        dst[fringe]=old[fringe]
    p=Pack()
    sprites=cells[:8]+signs
    for t,seq in TABLES.items():
        assert [d for d in range(16) if B+t-32+d*4 in L.ptr]==[8]
        assert L.u(B+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            assert frame(t,f)[3]==frame(*FRAMES[k])[3]
            p.add(NAME,9,t,8,f,sprites[k],0,0,(W,H),(A,D))
    assert {q for q,k in L.h.items() if B<=q<L.tab('MOBD')[10] and k==b'TRPS'}=={frame(t,f)[3] for t,seq in TABLES.items() for f in range(len(seq))}
    assert len(p.found)==10
    p.save(NAME)

def bounds(mask):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])

def sprite_data(data,j):
    w,h,o=struct.unpack_from('<2iI',data,44+36*j)
    return data[o:o+5*w*h]

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,10)
    records={}
    for i in range(10):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        assert not any(data[o+4*cw*ch:o+5*cw*ch])
        records[v,w,h,m]=x,y,px
    tiles=[]
    for k,(t,f) in enumerate(FRAMES):
        ox,oy,p,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        x,y,px=records.pop((v,w,h,L.u(im+4)&1))
        # Palette 152 and orange earth include scattered pixels outside the vault.
        old=bounds((p>0)&(p<=164)&~np.isin(p,[150,152,153]) if k<8 else p>0)
        new=(bounds(px[...,3]>249)+[x,y,x,y])/4
        print(t,f,'bounds delta',new-old,'CHECK' if max(abs(new-old))>2 else '')
        pair=np.zeros((2,480,480,4),np.uint8)
        u,z=4*(60-ox),4*(56-oy)
        dst=pair[0,z:z+4*h,u:u+4*w]
        a=p.repeat(4,0).repeat(4,1)
        dst[a>0,:3]=PAL[a[a>0]][:,::-1]
        dst[a>0,3]=255
        pair[1,z+y:z+y+len(px),u+x:u+x+px.shape[1]]=px
        tiles.append(pair)
    assert not records
    olddata=open(OUT+'/queue/tech_bunker-v2.hds','rb').read()
    assert len(data)<=1.3*len(olddata)
    for j in range(10):
        pos=20+36*j
        assert data[pos:pos+36]==olddata[pos:pos+36], ('registration',j)
        w,h,o=struct.unpack_from('<iiI',data,pos+24)
        assert data[o+3:o+4*w*h:4]==olddata[o+3:o+4*w*h:4]
    print('Changed sprites', [j for j in range(10) if sprite_data(data,j)!=sprite_data(olddata,j)])
    def over(dst,px):
        dst[:]=np.rint(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
    def sand(h,w):
        return np.full((h,w,3),(208,170,113),np.uint8)
    def half(img):
        h,w=img.shape[:2]
        return img.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    result=sand(1600,1440)
    for k,pair in enumerate(tiles):
        tile=sand(480,960)
        over(tile,np.hstack(pair))
        if k<8:
            i,j=divmod(k,3)
            result[i*240:(i+1)*240,j*480:(j+1)*480]=half(tile)
        else:
            y=500+100*(k-8)
            result[y:y+80,960:1440]=np.hstack([tile[184:264,u-120:u+120] for u in (240,720)])
    # 4x comparisons of both ends of the opening sequence, with dim and bright trefoil.
    for i,k in enumerate((3,7)):
        y=720+440*i
        for j in range(3):
            tile=sand(480,480)
            over(tile,tiles[k][min(j,1)])
            if j:
                # HdSprites.cpp multiplies the tint delta by the mask,
                # verified zero above. Swatches identify the two team tests.
                over(tile,np.roll(tiles[8+i][1],-172,axis=0))
                tile[25:37,28:40]=(35,82,182) if j==1 else (187,40,28)
            result[y:y+440,480*j:480*(j+1)]=tile[10:450]
    states=[]
    for k in range(8):
        row=sand(480,1440)
        lift=-4*(4+13*min(3,k))
        for j in range(3):
            dst=row[:,480*j:480*(j+1)]
            over(dst,tiles[k][min(j,1)])
            if j:
                symbol=np.roll(tiles[7+j][1],lift,axis=0)
                if j==2:
                    area=symbol[...,3]>0
                    assert np.array_equal(tiles[k][1][area],symbol[area])
                over(dst,symbol)
        states.append(row)
    jpg('states',np.vstack(states))
    compare('neighbours',states[7][8:428,76:412],states[7][8:428,1036:1372])
    jpg('details',np.hstack([states[i][:,960:] for i in (7,3,0)]))
    K.png(PATH+'check.png',1440,1600,result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP in ('pack','render'):
    pack()
    check()

def wasteland():
    # Actual map crops from ground_check, old then new in each pair of rows.
    a=np.full((720+6*250,1440,3),174,np.uint8)
    ref=bitmap(DESIGN+'gameview.png',930)
    a[:len(ref),:ref.shape[1]]=ref
    details=bitmap(DESIGN+'details.jpg',1440)
    for i in range(3):
        a[240*i:240*i+240,1060:1300]=details[:,480*i:480*i+480].reshape(240,2,240,2,3).mean((1,3))
    packs=[open(path,'rb').read() for path in (OUT+'/queue/tech_bunker-v2.hds',K.R+'bin/HD/tech_bunker.hds')]
    for col,(level,x,y) in enumerate([('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500)]):
        path=PATH+'crop.png'
        subprocess.run(['sips','-c','250','360','--cropOffset',str(y),str(x),'-s','format','png',K.R+'art/design/maps/'+level+'/map.jpg','--out',path],check=True,stdout=subprocess.DEVNULL)
        bg=bitmap(path,360)
        for j,k in enumerate([7,3,0]):
            for i,d in enumerate(packs):
                v,w,h,m,u,z,cw,ch,o=struct.unpack_from('<4I4iI',d,20+36*k)
                ox,oy,_,im=frame(*FRAMES[k])
                assert (w,h,v)==K.raw_hash(L,im)
                px=np.frombuffer(d,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
                tile=bg.repeat(2,0).repeat(2,1)
                u+=4*(90-ox)
                z+=4*(54-oy)
                dst=tile[z:z+ch,u:u+cw]
                dst[:]=np.clip(px[...,2::-1]+dst*(1-px[...,3:]/255),0,255)
                top=720+250*(2*j+i)
                a[top:top+250,col*360:(col+1)*360]=tile.reshape(250,2,360,2,3).mean((1,3))
    jpg('wasteland',a)

if STEP in ('wasteland','render','pack'):
    wasteland()
