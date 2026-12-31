"""Survivors machine shop. Run reference with Python, preview/render/pack with queued Blender. Run block, preview, render, pack in order.
Original pixels relative to the building origin:
slab x -58..60 y -31..54; exit down-left to (-40,45).
Intakes 44 x 26 at (-24,-34), (27,-18); pipe feet (-45,9), (20,31).
Front arch (-43,14) to (12,31), crown (-17,-5); rear hatch (13,-43).
Door posts (-35,16), (4,27). Red guides start at (-54,41), (-30,49).
"""
import os, sys, struct
sys.dont_write_bytecode=True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'machine_shop'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[0x25]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]
# DockPoint 260+32, damage 324+32, idle 388+32, construction, placement 516+32.
TABLES = {420:[3],356:[4],452:[0]*10,456:[1],460:[2],548:[5],292:[6,7,8,9]}
FRAMES = [(t,f) for t,seq in TABLES.items() for f in range(len(seq)) if t!=452 or not f]

def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

if STEP=='reference':
    pic = np.full((5*126,2*136,3),164,np.uint8)
    font = ['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','11244','00000','00007']
    for n,(t,f) in enumerate(FRAMES):
        x,y=n%2*136,n//2*126
        ox,oy,a,im=frame(t,f)
        print(t,f,ox,oy,a.shape, np.bincount(a.ravel()).argsort()[-10:])
        dst=pic[y+6:y+6+len(a),x:x+a.shape[1]]
        dst[a>0]=PAL[a[a>0]]
        for i,c in enumerate(str(t)+'/'+('0-9' if t==452 else str(f))):
            for j,r in enumerate(font['0123456789/ -'.index(c)]):
                for k in range(3):
                    if int(r)&(4>>k): pic[y+j,x+4*i+k]=20
    K.png(DESIGN+'original.png',1632,3780,pic.repeat(6,0).repeat(6,1).tobytes())
    for i in range(0,5,2):
        a=pic[126*i:126*(i+2)]
        K.png(DESIGN+'view%d.png'%i,1088,len(a)*4,a.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi,sqrt
CW,CH,AX,AY=156,144,74,63
PATH=os.path.join(OUT,NAME+'_')
FX=K.R+'bin/HD/'+NAME+'.fx'
places=[]
V=Vector

def pack():
    sheet=load(PATH+'render.png',vivid=1.15,contrast=1.15,blue=1.42)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    # No checkerboard or dirt on the placement ghost.
    cells=np.split(sheet,10,axis=1)
    # Cell 5 is a matte rendered from the very same ironwork. The rotor
    # belongs behind the crossbars, even though the engine draws it last.
    clearance=np.zeros_like(x)
    for cx,cy in [(-24,-33.3),(27,-17.3)]:
        radius=np.hypot(x+.125-cx,(y+.125-cy)/(.82*SE))
        clearance=np.maximum(clearance,np.clip((15.5-radius)*4,0,1))
    free=clearance*(1-cells[5][...,3]/255)
    for blade in cells[6:]:
        blade[:]=np.rint(blade*free[...,None])
        blade[...,4]=0
    ghost=cells[5]
    ghost[:]=cells[3]
    ghost[ghost[...,3]<200]=0
    ghost[...,3]=np.where(ghost[...,3]>0,254,0)
    ghost[:,:,:4]//=2
    blade=cells[6]
    mix=1-blade[...,3:4]/255
    ghost[...,:3]=np.rint(ghost[...,:3]*mix+blade[...,:3]*.5)
    ghost[...,4]=np.rint(ghost[...,4]*mix[...,0])
    ghost[:,:,:3]=np.round(ghost[:,:,:3]*(.36+.55*ghost[...,4:]/255)+
                            ghost[:,:,:3].mean(2,keepdims=True)*(.64-.55*ghost[...,4:]/255))
    rng=np.random.default_rng(37)
    noise=rng.normal(size=x.shape)
    r=((abs((x-2)/63))**3+(abs((y-14)/52))**3)**(1/3)
    fringe=.025*np.sin(x*.4+y*.7)+.03*np.sin(x*.22-y*.17)+.045*noise
    earth=np.clip((1.03-r+fringe)*4.6,0,1)*np.clip(np.minimum.reduce([x+61,69-x,70-y,y+48])/6,0,1)
    soil=np.array([48,92,143])*(1+.14*noise+.06*np.sin(x*.39+y*.3))[...,None]
    for c in cells[3:5]:
        a=earth*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+soil*a[...,None]).clip(0,255)
        c[...,3]=np.rint(c[...,3]+255*a)
    p=Pack()
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            p.add(NAME,37,t,8 if t not in (452,456,460) else (t-452)//4,f,sheet,k,0,(CW,CH),(AX,AY))
    assert len(p.found)==len(FRAMES)
    assert set(np.unique(ghost[...,3]))=={0,127}
    assert all(np.any(c[...,3]) for c in cells)
    assert len(p.blob)+380<=6781760*1.3
    # Keep the approved animation byte-exact across Cycles denoiser runs.
    prior=PATH+'pass1.hds'
    if os.path.exists(prior):
        with open(prior,'rb') as f:
            baseline=f.read()
        for j,(key,(x,y,w,h,start,_)) in enumerate(p.found.items()):
            if FRAMES[j][0]!=292:
                continue
            rec=struct.unpack_from('<4I4iI',baseline,20+36*j)
            assert rec[:8]==(*key,x,y,w,h)
            stop=start+5*w*h
            original=baseline[rec[8]:rec[8]+5*w*h]
            delta=np.frombuffer(p.blob[start:stop],np.uint8).astype(int)-np.frombuffer(original,np.uint8)
            assert np.abs(delta).max()<=5
            p.blob[start:stop]=original
    p.save(NAME)

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,10)
    records={}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*j)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=x,y,px,mask
    saved=PATH+'pass1.hds'
    if not os.path.exists(saved):
        saved=OUT+'/queue/machine_shop-v2.hds'
    oldpack=open(saved,'rb').read()
    assert len(data)<=len(oldpack)*1.3
    for j,(key,new) in enumerate(records.items()):
        rec=struct.unpack_from('<4I4iI',oldpack,20+36*j)
        assert rec[:4]==key
        n=rec[6]*rec[7]*5
        same=new[2].tobytes()+new[3].tobytes()==oldpack[rec[8]:rec[8]+n]
        print(FRAMES[j], 'same' if same else 'revised')
    def bounds(a):
        y,x=np.nonzero(a)
        return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
    def tile(t,f,old=False,red=False,overlay=None):
        a=np.full((134*4,148*4,3),(209,172,115),np.uint8)
        for table,i in ([(t,f)] if overlay is None else [(t,f),(292,overlay)]):
            ox,oy,q,im=frame(table,i)
            w,h,v=K.raw_hash(L,im)
            x,y,px,mask=records[v,w,h,L.u(im+4)&1]
            dx,dy=(70-ox)*4,(58-oy)*4
            if old:
                src=q.repeat(4,0).repeat(4,1)
                a[dy:dy+4*h,dx:dx+4*w][src>0]=PAL[src[src>0]]
                continue
            rgb=px[...,2::-1].astype(np.int32)
            alpha=px[...,3:].astype(np.int32)
            if overlay is None:
                solid=q>0
                if table in (420,356):
                    # Soil includes isolated palette 152 specks below the slab.
                    solid &= q<178
                    # Ignore single dirt pixels disconnected from the foundation.
                    adjacent=np.zeros_like(solid)
                    adjacent[1:] |= solid[:-1]
                    adjacent[:-1] |= solid[1:]
                    adjacent[:,1:] |= solid[:,:-1]
                    adjacent[:,:-1] |= solid[:,1:]
                    solid &= adjacent
                fg=alpha[...,0]>(95 if table==548 else 210)
                if table in (420,356):
                    fg &= ~((rgb[...,0]>1.32*rgb[...,1])&(rgb[...,1]>1.35*rgb[...,2]))
                diff=(bounds(fg)+[x,y,x,y])/4-bounds(solid)
                print(table,i,'bbox delta',diff,'**' if max(abs(diff))>2 else '')
            if red:
                light=rgb @ [2,3,1]
                target=np.minimum(alpha,light[...,None]*PAL[26]//(PAL[10]@[2,3,1]))
                rgb+=np.trunc((target-rgb)*mask[...,None]/255).astype(np.int32)
            dst=a[y+dy:y+dy+len(px),x+dx:x+dx+px.shape[1]]
            dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
        return a
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    pairs=[np.hstack([tile(t,f,True),tile(t,f)]) for t,f in FRAMES]
    with open(FX) as fx:
        for line in fx:
            kind,x,y,stage=line.split()
            a=pairs[FRAMES.index((452+4*int(stage),0))]
            u,v=round((218+float(x))*4),round((58+float(y))*4)
            for r,b,color in [(10,3,(24,17,12)),(8,1,(255,154,15) if kind=='lamp' else (45,245,255))]:
                a[v-b:v+b+1,u-r:u+r+1]=a[v-r:v+r+1,u-b:u+b+1]=color
    states=[np.hstack([half(pairs[j]),half(pairs[j+1])]) for j in (0,2,4)]
    for table in (420,356):
        for i in (0,2):
            states.append(np.hstack([half(tile(table,0,old,overlay=f))
                                     for f in (i,i+1) for old in (True,False)]))
    jpg('states',np.vstack(states),True)
    current=tile(420,0,overlay=0)
    family(current)
    shots=np.hstack([goal(),current,tile(356,0,overlay=1)])
    maps=[]
    for level,u,v in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('mlti_18',2700,2900)]:
        path=PATH+level+'.png'
        subprocess.run(['sips','--cropOffset',str(v),str(u),'-c','300','444','-s','format','png',
                        K.R+'art/design/maps/'+level+'/map.jpg','--out',path],check=True)
        maps.append(image_rgb(path))
    background=np.hstack(maps)
    for packdata in (oldpack,data):
        scene=background.repeat(2,0).repeat(2,1)
        for j in (0,6):
            ox,oy,_,_=frame(*FRAMES[j])
            x,y,w,h,off=struct.unpack_from('<4iI',packdata,36+36*j)
            a=np.frombuffer(packdata,np.uint8,w*h*4,off).reshape(h,w,4)
            for i in range(4):
                u,v=444+888*i+x-4*ox,272+y-4*oy
                dst=scene[v:v+h,u:u+w]
                dst[:]=np.clip(a[...,2::-1]+dst*(1-a[...,3:]/255),0,255)
        shots=np.vstack([shots,half(scene)])
    jpg('wasteland',shots,True)
    rows=[np.hstack([half(pairs[i]),half(pairs[i+1])]) for i in (0,2,4)]
    rows.extend([np.hstack([p[48:188,112:480] if j==0 else p[48:188,704:1072]
                            for p in pairs[i:i+2] for j in (0,1)]) for i in (6,8)])
    rows.append(np.hstack([tile(420,0,red=r,overlay=i)[0:516] for r,i in [(False,0),(True,2)]]))
    result=np.vstack([np.pad(a,((0,0),((1472-a.shape[1])//2,)*2,(0,0)),constant_values=45) for a in rows])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)



def build(k,col):
    broken=k==4
    stage=min(3,k)
    rng=np.random.default_rng(25)
    edge=material('blue edge',(.034,.113,.34),.59,.28,.77,38)
    iron=material('cast iron',(.092,.086,.079),.64,.42,.52,11)
    steel=material('steel',(.245,.226,.208),.55,.51,.35,9)
    zinc=material('zinc',(.30,.288,.268),.49,.47,.39,27)
    slab=material('cement',(.068,.065,.064),.91,0,.41,30,.18)
    dark=material('soot',(.016,.013,.011))
    oil=material('lubricant',(.034,.026,.022),.42,.24)
    rust=material('rust',(.19,.067,.024),.77,.13,.62)
    red=material('crimson',(.235,.017,.008),.6,.19,.32)
    copper=material('copper',(.52,.232,.082),.49,.45)
    origin=Matrix.Translation((CW*col+AX,-AY/SE,0))
    local=Matrix(((.92,.56,0,1.5),(-.31/SE,.70/SE,0,-1/SE),(0,0,1,0),(0,0,0,1)))
    group=origin
    pieces = {}

    def mesh(v,f,m,b=.13):
        if STEP=='block':
            if b==0 and m not in (zinc,pipe): return
            m=material('clay',(.24,.24,.24),var=0,bump=0)
        verts,faces = pieces.setdefault((m,b),([],[]))
        start = len(verts)
        verts.extend((group @ V(p))*PX for p in v)
        faces.extend(tuple(start+i for i in face) for face in f)

    def loft(loops,m,b=.13):
        n = len(loops[0])
        end = n*(len(loops)-1)
        faces = [tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c = j+i,j+(i+1)%n
                faces.append((a,c,c+n,a+n))
        mesh(sum(loops,[]),faces,m,b)

    def prism(p,z,h,m,b=.13):
        loft([[(x,y,t) for x,y in p] for t in (z,z+h)],m,b)

    def box(x,y,z,w,l,h,m,b=.13):
        prism([(x+i*w/2,y+j*l/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],z,h,m,b)

    def tube(a,c,r,m,n=14,b=.09):
        a,c = V(a),V(c)
        rot = (c-a).to_track_quat('Z','Y').to_matrix()
        dirs = [rot @ V((cos(2*pi*i/n),sin(2*pi*i/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)

    def drum(z,t,r,m,n=28,x=0,y=0):
        tube((x,y,z),(x,y,t),r,m,n)

    pale=material('old enamel',(.039,.089,.251),.68,.22,.42,27)
    navy=material('replacement',(.013,.045,.169),.63,.25,.47,32)
    burnt=material('scorched steel',(.064,.052,.042),.81,.18,.71,42)
    concrete=material('apron',(.085,.082,.079),.97,0,.135,155,.016)
    stain=material('spent oil',(.012,.010,.009),.85,0,.53,85,0)
    pipe=material('galvanized',(.34,.325,.31),.54,.38,.39,24)
    blue=material('rim cobalt',(.009,.052,.241),.61,.25,.46,37)
    paints=[blue,blue,navy,pale,blue,navy,blue,pale,navy,blue,blue,pale,blue,blue,navy,blue]
    blue=material('gate',(.025,.092,.32),.66,.23,.77,52)
    pale_patch=material('roof enamel',(.053,.091,.177),.6,.31,.47,28)
    navy_side=material('ribbed iron',(.024,.041,.089),.66,.3,.47,27)
    def enamel(ob,mat):
        # Project the approved rim wear around the two elliptical intakes.
        uv=ob.data.uv_layers.new()
        for loop in ob.data.loops:
            x,y,z=ob.data.vertices[loop.vertex_index].co/PX
            x-=CW*col+AX
            y=-y*SE-AY-z*CE
            if x<1:
                u,v=157+(x+24)*4.01,79+(y+33.3)*3.44
            else:
                u,v=359+(x-27)*4.19,165+(y+17.3)*3.52
            uv.data[loop.index].uv=(u/740,1-v/(740*2/3))
        nt=mat.node_tree
        if nt.nodes.get('Rim paint'): return
        tex=nt.nodes.new('ShaderNodeTexImage')
        tex.name='Rim paint'
        tex.image=bpy.data.images.load(DESIGN+'gameview.png',check_existing=True)
        mix=nt.nodes.new('ShaderNodeMixRGB')
        mix.inputs[0].default_value=.64
        target=nt.nodes['Principled BSDF'].inputs['Base Color']
        nt.links.new(target.links[0].from_socket,mix.inputs[1])
        # Let flakes of exposed steel interrupt the enamel at the seams.
        relief=nt.nodes.new('ShaderNodeBump')
        relief.inputs['Distance'].default_value=.026
        relief.inputs['Strength'].default_value=.78
        nt.links.new(tex.outputs[0],relief.inputs['Height'])
        shader=nt.nodes['Principled BSDF']
        nt.links.new(shader.inputs['Normal'].links[0].from_socket,relief.inputs['Normal'])
        nt.links.new(relief.outputs[0],shader.inputs['Normal'])
        nt.links.new(tex.outputs[0],mix.inputs[2])
        nt.links.new(mix.outputs[0],target)

    def finish():
        for (mat,b),(verts,faces) in pieces.items():
            ob=mesh_object(mat.name,verts,faces,mat,False)
            if mat in paints: enamel(ob,mat)
            if b:
                mod=ob.modifiers.new('edge','BEVEL')
                mod.width,mod.segments,mod.harden_normals=b*PX,2,True

    def lip_position(s):
        # Slide the upper casing toward the lens along the projection ray.
        # This keeps its centre fixed while the vault recedes behind the lip.
        h=5.6 if s>0 else 0
        return origin@Matrix.Translation((1.5+s*25.5,(-.4-s*8-h*CE)/SE,h))@Matrix(((1,0,0,0),(h/22*CE/SE,.82,0,0),(-h/22,0,1,0),(0,0,0,1)))

    def grille():
        nonlocal group
        basegrid=group
        group=basegrid@Matrix.Rotation(.55,4,'Z')
        for j in range(-14,15,4):
            length=sqrt(16.4**2-j*j)
            tube((j,-length,37.2),(j,length,37.2),.41,iron,8,0)
            tube((-length,j,37.9),(length,j,37.9),.42,gridmetal,8,0)
        group=basegrid

    gridmetal=material('oxidised grille',(.178,.106,.068),.68,.42,.52,18)
    if k==5:
        for s in (-1,1):
            group=lip_position(s)
            grille()
        finish()
        return

    # The two offset fans share the parent's origin. Wide paddle and thin counterweight.
    if k>=6:
        for dx,dy in [(0,0),(51,16)]:
            a=[-.34,-1.19,.77,.04][k-6]
            group=origin @ Matrix.Translation((-24+dx,(31.8-dy)/SE,0)) @ Matrix.Diagonal((1,.85,1,1)) @ Matrix.Rotation(a,4,'Z')
            loft([[(x,y,z) for y,z in [(-r,2),(0,1.1),(r,1),(r,2),(0,3),(-r,3.3)]]
                  for x,r in [(-15.1,.9),(-11.8,3.9),(-6,4.7),(-2,3),(0,1.5)]],copper,.22)
            tube((0,0,2),(15.2,0,2),(.95,.6),steel)
            box(11,0,1,6,3,1.9,iron)
            drum(1,4,3,iron)
            drum(4,5,2.35,copper)
            drum(5,5.5,1.1,zinc,6)
        finish()
        return

    # Trace the irregular foundation in screen coordinates at slab level.
    def floor(x,y,z=3):
        return (x,-(y+3*CE)/SE,z)
    outline=[(-58,40),(-58,37),(-48,27),(-57,14),(-56,9),(-50,4),(-54,-3),(-54,-5),
             (-25,-29),(-10,-31),(55,-11),(60,-6),(60,-2),(51,7),(56,11),(56,14),
             (43,24),(29,26),(21,34),(-8,39),(-17,49),(-25,53),(-30,53),(-55,45)]
    prism([floor(x,y)[:2] for x,y in reversed(outline)],0,3,concrete,.55)
    def line(a,b,r,m,z=3.04):
        tube(floor(*a,z),floor(*b,z),r,m,8,0)
    def spot(x,y,r,m,z=3.09):
        p=[floor(x+r*rng.uniform(.5,1.3)*cos(i*pi/6),y+r*rng.uniform(.43,.92)*sin(i*pi/6))[:2] for i in range(12)]
        prism(p[::-1],z,.055,m,0)
    for x,y in outline:
        drum(3,3.44,.65,iron,6,*floor(x*.945,y*.94)[:2])
    for j in (0,1,2):
        line((-35-9*j,19+9*j),(-5-9*j,29+9*j),.18,dark)
    for x,y in [(-54,41),(-30,49)]:
        line((x-3,y-1),(x+23,y-28),.17,iron)
        if stage==3:
            for u,v in [(0,10),(13,23)]:
                line((x+u,y-u),(x+v,y-v),.83,red,2.6)
    # A single spill soaked into the slab, with a dry tide mark.
    for j,(rad,m) in enumerate(((8.25,oil),(6.6,stain))):
        border=[]
        for t in np.arange(112)*pi/56:
            r=rad*(1+.15*sin(5*t)+.09*cos(9*t)+rng.uniform(-.18,.18))
            border.append(floor(-36+r*cos(t),33+.68*r*sin(t)-.57*r*cos(t))[:2])
        prism(border[::-1],3.005+j*.012,.01,m,0)
    for x,y,r in [(-43,39,.9),(-30,26,.8),(-28,27,.43),(-32,37,.63),(-41,35,1.4)]:
        spot(x,y,r,stain,3.03)
    # Fine branching fractures, nearly flush with the driving surface.
    def crack(points,width):
        for a,b in zip(points,points[1:]):
            line(a,b,width,dark,3.025)
            width*=.87
    crack([(-51,45),(-49,42),(-45,41),(-44,38),(-42,37)],.23)
    crack([(-45,41),(-41,42),(-40,44)],.14)
    crack([(-9,38),(-12,35),(-17,34),(-18,31),(-22,30),(-23,27)],.22)
    crack([(-17,34),(-20,35),(-24,34)],.15)
    if broken:
        for x,y in [(-44,35),(-17,35),(-3,28),(-32,19)]:
            for a in range(4):
                pts=[(x,y)]
                for j in range(5):
                    u,v=pts[-1]
                    x1=u+2.45*cos(a*1.57)+rng.normal()
                    y1=v+1.8*sin(a*1.57)+rng.normal()
                    if x1+y1 < -19 or y1>min(43+(x1+55)*.31,37-x1*.16):
                        break
                    pts.append((x1,y1))
                crack(pts,.47)

    group=origin@local
    def mark(kind,point):
        x,y,z=origin.inverted() @ (group @ V(point))
        places.append(f'{kind} {x:.2f} {-y*SE-z*CE:.2f} {stage}\n')

    if broken:
        # Smoke follows the curvature of the surviving zinc sheet. Modulate
        # distance to the tear by surface noise for an uneven burn boundary.
        smoked=zinc.copy()
        nt=smoked.node_tree
        socket=nt.nodes['Principled BSDF'].inputs['Base Color']
        dist=nt.nodes.new('ShaderNodeVectorMath')
        dist.operation='DISTANCE'
        dist.inputs[1].default_value=(group@V((-1,-12,43)))*PX
        nt.links.new(nt.nodes.new('ShaderNodeNewGeometry').outputs['Position'],dist.inputs[0])
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=23
        mix=nt.nodes.new('ShaderNodeMath')
        mix.operation='MULTIPLY_ADD'
        nt.links.new(noise.outputs[0],mix.inputs[0])
        mix.inputs[1].default_value=.83
        nt.links.new(dist.outputs['Value'],mix.inputs[2])
        grad=nt.nodes.new('ShaderNodeMapRange')
        nt.links.new(mix.outputs[0],grad.inputs[0])
        for slot,val in enumerate((1.48,2.31,.08,1),1):
            grad.inputs[slot].default_value=val
        tint=nt.nodes.new('ShaderNodeVectorMath')
        tint.operation='SCALE'
        nt.links.new(grad.outputs[0],tint.inputs['Scale'])
        nt.links.new(socket.links[0].from_socket,tint.inputs[0])
        nt.links.new(tint.outputs[0],socket)

    # Recessed bay and braced door frame.
    for s in (-1,1):
        x=s*20
        box(x,-26,3,5,10,19,blue,.45)
        box(x,-30,3,6.5,5,10,edge,.36)
        box(s*17.5,-30,3,1,2,18,steel)
        box(x,-30,3,7,6,1.4,iron)
        for z in (7,11,17):
            for sign in (-1,1):
                tube((x+sign*1.9,-32.4,z),(x+sign*1.9,-33,z),.5,rust if z==7 else steel,6)
            box(x-2.4,-32.62,z-1,.81,.29,1.8,iron)
            tube((x,-32,z),(x,-32.9,z),.6,steel,6)
    box(0,-28,19,42,5,5,blue,.37)
    for x in range(-16,17,4):
        tube((x,-30,21),(x,-31,21),.58,steel,6)
    for x in range(-15,16,5):
        box(x,-30.6,19.3,1.1,.4,1.85,iron)
        tube((x,-30.5,21),(x,-31,21),.46,steel,6)
    if stage==1:
        mark('weld',(-12,-30,21))
    if stage:
        box(0,-14,3,36,2,23,dark)
        box(0,-21,3,34,15,.15,oil)
        for x in (-16,16):
            for y in (-27,-23,-19):
                box(x,y,3,1.4,1.3,18,iron)
        for i in range(7):
            box(0,-19,5+2*i,33,.55,.38,iron)
        for i in range(2 if stage==1 else 4):
            # Barrel vault in strips. Stage two still lacks the left half.
            def arch(y,r):
                return [(r*cos(a),y,3+1.46*r*sin(a)) for a in
                        np.linspace(i*pi/4,(i+1)*pi/4,13)]
            def band(y,d,r,mat):
                loft([arch(t,r)+arch(t,25.4)[::-1] for t in (y+d,y)],mat,.14)
            length=50 if stage==1 else (62 if stage==2 else 48)
            for j in range(length//4):
                rng=np.random.default_rng(200+20*i+j)
                y=-32+4*j
                if broken and i in (1,2) and 2<=j<=7:
                    # Tear the sheet along two different profiles. Each rib
                    # ends in a thin folded tongue above the exposed truss.
                    side=1 if i==1 else -1
                    gap=([2,6,8,5,7,2] if i==1 else [7,10,9,12,6,4])[j-2]
                    curl=([1,-3,2,-4,1,-2] if i==1 else [-2,3,-4,2,-3,1])[j-2]
                    def rib(u,d,r,lift=0):
                        t=pi/2-side*u/27
                        return (r*cos(t),y+d,3+1.46*r*sin(t)+lift)
                    for lo,hi,mat in [(gap+5,27*pi/4,smoked),(gap+2,gap+5,iron),(gap,gap+2,burnt)]:
                        for d,width,r in [(0,4,27),(.45,3.15,27.76)]:
                            def section(v):
                                angles=np.linspace(lo,hi,6)
                                return [rib(u,v,r) for u in angles]+[rib(u,v,25.45) for u in angles[::-1]]
                            loft([section(d),section(d+width)],mat if d else burnt,.09)
                    def fold(d,tip):
                        return [rib(u,d,r,h) for u,r,h in
                                [(gap+.2,27.65,0),(gap-1,27.5,curl*.32),
                                 (gap-tip,27,curl+.3*d),(gap-tip,26.65,curl+.3*d),
                                 (gap-1,27.15,curl*.32),(gap+.2,27.3,0)]]
                    loft([fold(.5,1.7),fold(1.6,3.4),fold(3.5,1.3)],steel,.055)
                    continue
                band(y,4,27,steel)
                band(y+.45,3.15,27.76,smoked if broken else zinc)
                if i in (1,2):
                    for a in rng.uniform(i*pi/4+.03,(i+1)*pi/4-.02,3):
                        def edgepoint(t,d):
                            return (27.8*cos(t),y+d,3+1.46*27.8*sin(t))
                        tube(edgepoint(a,.59),edgepoint(a+.055,.59),.24,rust,7,0)
            if length%4: band(-32+length-2,2,27,steel)
            band(-33,2,28.3,steel)
            for x,y,z in arch(-33,26.8)[1::4]:
                if stage in (1,2) and (i==0 and 10<z<17 or i==1 and z>34 and x<6):
                    mark('weld',(x,y-.6,z))
                tube((x,y,z),(x,y-.6,z),.55,rust if x>14 else iron,8)
        if broken:
            box(0,-8,27,30,32,1,dark)
            for y in (-19,-8):
                box(-1,y,37,26,1.1,1.6,iron)
                box(-1,y,38.6,26,1.65,.29,steel)
            box(-4,-11,36,1.42,30,1.6,gridmetal)
            tube((-10,-16,36),(-3,-9,37),.5,steel)
        if stage==3:
            for i in range(4):
                loft([archloop for archloop in (
                    [(r*cos(t),y,3+1.45*r*sin(t)) for t in np.linspace(i*pi/4,(i+1)*pi/4,13)]+
                    [(24*cos(t),y,3+1.45*24*sin(t)) for t in np.linspace((i+1)*pi/4,i*pi/4,13)]
                    for y,r in [(27,27),(23,28),(15,28)])],slab,.48)
            box(0,21,33,19,12,9,slab,1.4)
            drum(42,43.6,8,iron,24,-1,21)
            for i in range(6):
                box(9+i,22,41,.62,7,.42,dark)
            # Patch plates sit proud of the ribs and follow the arch.
            for a,y in [(1.24,-24),(1.85,-11),(.86,1)]:
                if broken and a>1.1: continue
                def patch(t,r):
                    return [(r*cos(u),t,3+1.46*r*sin(u)) for u in np.linspace(a-.136,a+.136,6)]
                loft([patch(t,28.45)+patch(t,27.9)[::-1] for t in (y+4,y-4)],
                     pale_patch if y==-24 else steel)
                for t in (y-3.3,y+3.3):
                    for u in (a-.1,a+.1):
                        tube((28.3*cos(u),t,3+1.46*28.3*sin(u)),(28.8*cos(u),t,3+1.46*28.8*sin(u)),.42,rust,6)
            for j in range(8):
                x,y=-1+6.65*cos(j*pi/4),21+6.65*sin(j*pi/4)
                drum(43.5,44.1,.65,rust,6,x,y)
            group=origin@local@Matrix.Translation((12,22,39.8))@Matrix.Rotation(.62,4,'Y')
            box(0,0,-1,12,10,1.4,steel)
            box(0,0,.4,10,8,.38,dark)
            for j in range(-4,5):
                box(j,0,.78,.46,8,.46,iron)
            group=origin@local
    # Segmented ventilation housings, access covers and intake grilles.
    for s in (-1,1):
        if stage==0 and s==1: continue
        rng=np.random.default_rng(50+s)
        base=origin@Matrix.Translation((1.5+s*25.5,(-.4-s*8.0)/SE,0))@Matrix.Diagonal((1,.82,1,1))
        group=base
        height=([15,28,40,40] if s<0 else [0,15,29,40])[stage]
        if (s,stage) in [(-1,1),(1,2)]:
            mark('weld',(0,-21.8,height-1))
        if stage==0:
            # Open annular foundation with a dark inner return.
            for j in range(16):
                group=base@Matrix.Rotation(j*pi/8,4,'Z')
                def ring(z,r):
                    return [(r*sin(t),-r*cos(t),z) for t in np.linspace(-.193,.193,6)]
                for z,h,r,m in [(3,5,22,iron),(5,13,21.6,blue),(13,15,21.8,edge)]:
                    loft([ring(t,r)+ring(t,15.5)[::-1] for t in (z,h)],m)
                drum(15,15.45,.68,steel,6,0,-18)
            continue
        drum(3,5,22,iron,48)
        drum(5,13,21.6,blue,48)
        drum(13,14,21.8,steel if height>15 else edge,48)
        drum(6,min(34,height-1),20.8,iron,48)
        if height>15:
            for j in range(24):
                a=j*pi/12
                group=base@Matrix.Rotation(a,4,'Z')
                box(0,-20.7,13,5.33,1,height-15,navy_side if j%4 else iron)
                box(-2.37,-21.5,12,1.17,1.63,min(16,height-12),iron,.22)
                box(-2.37,-21.6,12,1.7,1.8,1.5,rust)
                if j%5==1:
                    box(0,-22,15,5.6,.67,9,steel)
                    for z in (16,23):
                        for x in (-1.8,1.8):
                            tube((x,-22,z),(x,-22.77,z),.46,rust,6)
                if j%4==0:
                    box(0,-21.38,6,5.3,.6,6,navy_side)
                for i in range(2):
                    box(rng.uniform(-2,2),-21.6,5,rng.uniform(.4,2.1),.51,rng.uniform(.5,2.7),oil,0)
            group=base
        if s==1 and stage>=2:
            tube((22,5,3),(22,5,29),1.47,zinc,16)
            tube((22,5,29),(16,5,32),1.52,zinc,16)
        if height<40:
            if height>15:
                drum(height-1,height,19,copper,48)
                drum(height,height+.5,4,iron,24)
                for a in range(8):
                    tube((0,0,height),(18*cos(a*pi/4),18*sin(a*pi/4),height),.22,rust,8,0)
            else:
                drum(14,15,21.6,blue,48)
                drum(15,15.2,15.5,iron,48)
                for i in range(16):
                    a=i*pi/8+.18
                    tube((15.5*cos(a),15.5*sin(a),15),(21.5*cos(a),21.5*sin(a),15),.23,iron,8,0)
                    drum(15,15.45,.68,steel,6,18*cos(i*pi/8),18*sin(i*pi/8))
        else:
            lower=base
            base=group=lip_position(s)
            drum(26,28,22,iron,48)
            drum(28,29,22.2,steel,48)
            drum(34,35,16,dark,48)
            grille()
            for j in range(16):
                rng=np.random.default_rng(100+20*s+j)
                a=j*pi/8
                group=base@Matrix.Rotation(a,4,'Z')
                def arc(z,r):
                    return [(r*sin(t),-r*cos(t),z) for t in np.linspace(-.191,.191,7)]
                hit=broken and j in ((2,3) if s<0 else (14,15))
                # Rolled lip and recessed inner wall, with a steel strap below.
                if hit:
                    # Missing cushions expose the carrier, ribs and snapped straps.
                    loft([arc(z,r)+arc(z,16)[::-1] for z,r in
                          [(29,21.5),(30.6,22)]],burnt)
                    loft([arc(z,16)+arc(z,15.45)[::-1] for z in (30,36.8)],iron)
                    for u,h in [(-2.9,34+j%3),(1.6,32+j%4)]:
                        tube((u,-21,30),(u,-21.5,h),.48,rust)
                        tube((u,-21.5,h),(u+1.3,-20,h+.7),.45,steel)
                    edge_sign=-1 if j in (2,14) else 1
                    def shard(x,h):
                        return [(edge_sign*x,y,z) for y,z in
                                [(-21.9,30),(-21.6,h),(-17,h-.6),(-16,30)]]
                    loft([shard(3.96,40),shard(2.5,37.5),shard(.7,31.6)],navy_side)
                    continue
                loft([arc(z,r)+arc(z,inner)[::-1] for z,r,inner in
                      [(29,21.5,16),(32,22.15,15.5),(38,22,15.35),
                       (39.5,21.6,15.7),(40.4,20.5,16.4)]],
                     paints[(j+3*s)%16],.21)
                if j%3!=1:
                    tube((2.68,-18.6,40.42),(1.64,-19.42,40.42),.44,rust,8,0)
                    drum(40.35,40.74,.61,rust,8,2.68,-18.6)
                    drum(40.72,40.88,.44,steel,6,2.68,-18.6)
                for i in range(3):
                    x=rng.choice([-2.7,2.7])+rng.uniform(-.64,.64)
                    y=rng.choice([-20.3,-16.6])+rng.uniform(-.35,.35)
                    p=[(x+rng.uniform(.35,1.4)*cos(t),y+rng.uniform(.18,.73)*sin(t)) for t in np.arange(8)*pi/4]
                    prism(p,40.37,.08,steel if i else rust,0)
                if j in (2,4,12):
                    box(0,-21.97,30,6,.6,7,iron)
                    for i in range(5): box(0,-22.3,31+i,5,.55,.45,steel)
                if j in (0,1,3,13,14):
                    box(-3.6,-21.85,30,.53,.43,8,iron)
                    tube((-3.6,-22,37),(-3.6,-22.6,37),.46,steel,6)
            if s>0:
                group=lower@Matrix.Rotation(.84,4,'Z')
                for off in (0,1.25):
                    path=[(5*cos(t),-22.45-off,31-14*sin(t)) for t in np.linspace(0,pi,16)]
                    for a,b in zip(path,path[1:]): tube(a,b,.56,oil,9,0)
                    for pt in (path[0],path[-1]):
                        tube(pt,V(pt)+V((0,2.6,0)),.9,rust)
            # Keep both feet on the slab, with the flange against the raised lip.
            h=0 if s<0 else 7/27
            group=lower@Matrix(((1,0,0,0),(0,1,-h*CE/(SE*.82),3*h*CE/(SE*.82)),
                                (0,0,1+h,-3*h),(0,0,0,1)))@Matrix.Rotation(-.58 if s<0 else -.20,4,'Z')
            tube((0,-20,30),(0,-26,30),5,red,24)
            tube((0,-25,30),(0,-26,30),5.4,red,24)
            for i in range(8):
                x,z=4.4*cos(i*pi/4),30+4.4*sin(i*pi/4)
                tube((x,-26,z),(x,-26.6,z),.46,iron,6)
            pts=[(0,-26,30)]+[(0,-31-6*sin(a),24+6*cos(a)) for a in np.linspace(0,pi/2,9)]+[(0,-37,4)]
            for i,(a,b) in enumerate(zip(pts,pts[1:])):
                tube(a,b,2.66,pipe,24,0)
                if i<9:
                    tangent=(V(pts[i+2])-V(a)).normalized()
                    tube(V(b)-tangent*.75,V(b)+tangent*.75,2.66,pipe,24,0)
            drum(3,6,3.7,iron,24,0,-37)
            drum(6,7,3.5,steel,24,0,-37)
            drum(21,21.6,2.86,rust,24,0,-37)
            drum(20.4,21,2.96,steel,24,0,-37)
            drum(8,8.5,2.82,rust,24,0,-37)
            tube((0,-23,30),(0,-23.7,30),5.37,iron,24)
            tube((0,-26.1,30),(0,-27,30),3.42,rust,24)
            if broken:
                for a in range(5):
                    box(-.4+a*.26,-39.53,11+a*1.1,1.58,.41,.68,dark)
        if stage==2 and s==1:
            group=base@Matrix.Rotation(-.2,4,'Z')
            tube((0,-18,25),(0,-35,22),2.4,zinc)
            drum(3,23,2.55,zinc,24,0,-35)
    if stage in (1,2):
        group=origin
        yellow=material('safety yellow',(.78,.345,.013),.49,.34,.41,8)
        glass=material('amber lens',(1,.21,.003),.24,.08,.09)
        shader=glass.node_tree.nodes['Principled BSDF']
        shader.inputs['Emission Color'].default_value=(1,.20,.002,1)
        shader.inputs['Emission Strength'].default_value=.78

        def scaffold(posts):
            # The two rails follow the edge of the circular housing.
            for j,(inside,outside) in enumerate(posts):
                for pt in (inside,outside):
                    x,y,_=floor(*pt)
                    box(x,y,3,2.9,2.9,.7,iron)
                    drum(3,30,.67,yellow,12,x,y)
                    for z in (4,12,21,29):
                        drum(z-.7,z+.7,1.04,steel,8,x,y)
                if j==0:
                    drum(29,30.5,1.92,iron,16,x,y)
                    drum(30.5,33.7,1.57,glass,16,x,y)
                    drum(33.7,34.1,1.34,copper,16,x,y)
                    mark('lamp',(x,y,32.1))
                if not j: continue
                a,b=posts[j-1]
                for z in (12,21):
                    deck=[floor(*p)[:2] for p in (a,b,outside,inside)]
                    if (V(deck[1])-V(deck[0])).cross(V(deck[2])-V(deck[0]))<0:
                        deck.reverse()
                    prism(deck,z-.75,1,steel)
                    for f in (.25,.5,.75):
                        tube(V(floor(*a,z+.27)).lerp(V(floor(*b,z+.27)),f),
                             V(floor(*inside,z+.27)).lerp(V(floor(*outside,z+.27)),f),.12,iron,6,0)
                    tube(floor(*b,z),floor(*outside,z),.62,yellow)
                tube(floor(*b,29),floor(*outside,29),.64,yellow)
                tube(floor(*b,4 if j==1 else 20),floor(*outside,20 if j==1 else 4),.63,yellow)
                tube(floor(*inside,29),floor(*outside,29),.6,yellow)
                if j==1:
                    for z in range(6,21,3):
                        tube(floor(*a,z),floor(*b,z),.51,steel)

        scaffold([((31,23.4),(32,25.5)),((43,18.8),(45,21.5)),((50,10),(54,11))][:3 if stage==1 else 2])
        if stage==1:
            scaffold([((-47,2),(-52,3)),((-38,13),(-41,16))])
            # Bolted lattice hoist on the unfinished right intake.
            x,y,_=floor(32,7)
            box(x,y,15,10,10,2,iron)
            for d in (-3,3):
                for e in (-3,3):
                    drum(17,53,.74,yellow,10,x+d,y+e)
                for j,z in enumerate(range(17,49,8)):
                    a=3*(-1)**j
                    tube((x+a,y+d,z),(x-a,y+d,z+8),.6,yellow)
                    tube((x+d,y+a,z),(x+d,y-a,z+8),.6,yellow)
            for z in (17,49,53):
                box(x,y,z,8,8,1.3,steel)
            box(x,y,54,5,5,6,yellow)
            box(x+7,y,51,5,6,6,iron)
            for z in (51,55):
                box(x-18,y,z,48,3,1.1,yellow)
            for j in range(14):
                u=x-42+3*j
                tube((u,y-1.3,51+4*(j%2)),(u+3,y-1.3,55-4*(j%2)),.58,yellow)
            tube((x,y,60),(x-41,y,56),.38,iron)
            x-=40
            for d in (-1,1):
                tube((x+d,y,51),(x+d,y,40),.34,dark)
            box(x,y,38,4,3,4,yellow,.6)
            tube((x,y-2,40),(x,y+2,40),1.15,iron)
            hook=[(x,y,38)]+[(x+2.1*cos(t),y,34+2.1*sin(t)) for t in np.linspace(pi/2,2*pi,12)]
            for a,b in zip(hook,hook[1:]):
                tube(a,b,.85,iron,10,0)
    finish()

import subprocess

def jpg(name,a,design=False):
    src=PATH+name+'.png'
    K.png(src,a.shape[1],len(a),np.clip(a,0,255).astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',src,'--out',
                    (DESIGN if design else PATH)+name+'.jpg'],check=True)

def reference():
    a=np.full((CH,CW,3),(201,169,120),np.uint8)
    ox,oy,q,_=frame(420,0)
    dst=a[AY-oy:AY-oy+len(q),AX-ox:AX-ox+q.shape[1]]
    dst[q>0]=PAL[q[q>0]]
    return a.repeat(4,0).repeat(4,1)

def image_rgb(path):
    im=bpy.data.images.load(path)
    w,h=im.size
    a=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    return np.rint(a.reshape(h,w,4)[::-1,:,:3]*255).astype(np.uint8)

def goal():
    src=PATH+'target.png'
    subprocess.run(['sips','-Z','880',DESIGN+'gameview.png','--out',src],check=True)
    return image_rgb(src)[:536,:592]

def family(a):
    row=[]
    for name,j in [('cannon_tower',3),('drillrig',3),('mobile_outpost',8)]:
        b=open(K.R+'bin/HD/'+name+'.hds','rb').read()
        w,h,o=struct.unpack_from('<2iI',b,44+36*j)
        q=np.frombuffer(b,np.uint8,w*h*4,o).reshape(h,w,4)
        r=np.full((536,512,3),(209,172,115),np.uint8)
        r[500-h:500,256-w//2:256-w//2+w]=np.clip(q[...,2::-1]+[209,172,115]*(1-q[...,3:4]/255),0,255)
        row.append(r)
    jpg('family',np.hstack([a]+row))

if STEP in ('block','preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    stages=[3,4,0] if preview else ([3] if STEP=='block' else range(10))
    for col,k in enumerate(stages):
        build(k,col)
    w=len(stages)*CW
    mesh_object('ground',[(-20,-40,0),(CW*5*PX,-40,0),(CW*5*PX,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 9,transparent=True)

    if STEP=='block':
        q=load(PATH+'block.png',vivid=1,contrast=1)
        a=q[...,2::-1]+(1-q[...,3:4]/255)*[201,169,120]
        ref=reference().astype(float)
        jpg('outline',np.hstack([ref,(a+ref)*.5,a])[40:496],True)
    if STEP=='preview':
        q=load(PATH+'preview.png',vivid=1.15,contrast=1.15,blue=1.42)
        a=np.clip(q[...,2::-1]+(1-q[...,3:4]/255)*[209,172,115],0,255)[20:556,16:608]
        jpg('round',np.hstack([goal(),reference()[20:556,16:608],a]))
        jpg('details',np.hstack([np.clip(c[...,2::-1]+(1-c[...,3:4]/255)*[209,172,115],0,255)[20:556,16:608] for c in np.split(q,3,axis=1)]))
        family(a)
    if STEP=='render':
        for stage in (1,2):
            entries=[p.split()[0] for p in places if int(p.split()[3])==stage]
            assert 2<=entries.count('weld')<=4 and 1<=entries.count('lamp')<=2
        with open(FX,'w') as fx:
            fx.writelines(places)


if STEP in ('pack','check','render'):
    if STEP!='check':
        pack()
    check()
