"""Evolved beast enclosure. Run reference with Python. Queue block, preview, proof and render with Blender. Render also packs and checks."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'beast_enclosure'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[3]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# Direct construction slots 452 (ten holds), 456, 460. Lookup slot 8 for the rest.
TABLES={420:[0],356:[1],548:[2],452:[3]*10,456:[4],460:[5],292:[6,7,8,9]}
ROWS=[(t,f) for t,seq in TABLES.items() for f in range(len(seq)) if not f or t!=452]
if STEP=='reference':
    pic=np.full((2*744+462,3*1032,3),174,np.uint8)
    for i,(t,f) in enumerate(ROWS):
        x,y=(i%3*1032,i//3*744) if i<6 else ((i-6)*770,1488)
        ox,oy,a,im=frame(t,f)
        print(t,f,ox,oy,sorted(zip(*np.unique(a,return_counts=True)),key=lambda v:-int(v[1]))[:5])
        b=PAL[a].copy()
        b[a==0]=174
        pic[y+34:y+34+len(a)*6,x+12:x+12+a.shape[1]*6]=b.repeat(6,0).repeat(6,1)
        for j,c in enumerate(str(t)+'/'+('0-9' if t==452 else str(f))):
            code=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,5284,448]['0123456789/-'.index(c)]
            for n in range(15):
                if code&(1<<(14-n)):
                    u,v=x+12+j*20+n%3*5,y+4+n//3*5
                    pic[v:v+5,u:u+5]=26
    K.png(DESIGN+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

from common import *
from hdpack import Pack, load
from math import sin,cos,pi,radians

CW,CH,AX,AY=204,144,98,49
PATH=os.path.join(OUT,NAME+'_')
V=Vector
effects=[]
# Original pixels, from top left of 420. Origin (80,37).
# Hill x40..85 y0..48, rear fence x52..113 y3..24, corners
# (46,21),(117,22),(155,55), inner row (111,24)->(86,49).
# Arch mouth x39..71 y67..93, hide dome x51..104 y39..76,
# canopy x87..113 y32..48. Skulls x38..51 y31..53, x72..85 y41..63.
# Bastions x0..39 y35..78 and x76..117 y62..102. Yard centre (124,49).
import subprocess
def jpg(name,a,design=True):
    path=PATH+name+'.png'
    K.png(path,a.shape[1],len(a),a.clip(0,255).astype('B').tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',
                    (DESIGN if design else PATH)+name+'.jpg'],check=True)

def stock():
    a=np.full((CH,CW,3),175,np.uint8)
    ox,oy,b,_=frame(420,0)
    d=a[AY-oy:AY-oy+len(b),AX-ox:AX-ox+b.shape[1]]
    d[b>0]=PAL[b[b>0]]
    return a.repeat(4,0).repeat(4,1)



def photo(path):
    im=bpy.data.images.load(path)
    w,h=im.size
    p=np.empty(w*h*4,'f')
    im.pixels.foreach_get(p)
    return np.rint(p.reshape(h,w,4)[::-1,:,:3]*255).astype('B')

def fit(a,h,w):
    return a[np.arange(h)*len(a)//h][:,np.arange(w)*a.shape[1]//w]

def drawing():
    return fit(photo(DESIGN+'gameview.png')[20:985,:1080],576,650)

def neighbor(a,tag):
    row=np.full((600,2400,3),(205,170,113),np.uint8)
    x=0
    for p in [a]+[record(K.R+'bin/HD/'+name+'.hds',0) for name in
                  ('clanhall_wagon','mute_mobile_derrick','mute_drillrig','war_mastodon','berserker')]:
        h,w=p.shape[:2]
        d=row[300-h//2:300-h//2+h,x:x+w]
        d[:]=p[...,2::-1]+d*(1-p[...,3:4]/255)
        x+=w+8
    jpg(tag+'_neighbors',row[:,:x],False)

def record(file,i):
    with open(file,'rb') as f:
        f.seek(20+36*i+24)
        w,h,o=struct.unpack('<iiI',f.read(12))
        f.seek(o)
        return np.frombuffer(f.read(w*h*4),np.uint8).reshape(h,w,4)

def proof():
    a,b,c=np.hsplit(load(PATH+STEP+'.png',1.15,1.15,1.35),3)
    neighbor(a,STEP)
    for p in (a,b,c):
        print('blue',p[(p[...,4]>128)&(p[...,3]>242),:3].mean(0)[::-1])
    def over(p,d):
        return p[...,2::-1]+d*(1-p[...,3:4]/255)
    hd=over(c,over(a,np.array([178,133,85])))
    jpg(STEP+'_compare',np.hstack([drawing(),stock()[:,65:745],hd[:,65:745],
                                    over(b,np.array([178,133,85]))[:,65:745]]),False)

def build(k,col):
    full=k<2
    broken=k==1
    rng=np.random.default_rng(142)
    def mat(name,r,g,b,scale=3,var=.42,bump=.13):
        name='pen '+name
        if bpy.data.materials.get(name): return bpy.data.materials[name]
        exposure=1 if 'hide' in name or 'skull' in name or 'char' in name else (
            1.1 if 'bone' in name or 'clay' in name else 1.29)
        m=material(name,(r*exposure,g*exposure,b*exposure),.96,0,var,scale,bump)
        nt=m.node_tree
        nodes=nt.nodes
        bs=nodes['Principled BSDF']
        bs.inputs['Specular IOR Level'].default_value=.014
        tex=nodes.new('ShaderNodeTexCoord')
        noise=nodes['Noise Texture']
        nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
        if 'clay' in name:
            distort=nodes.new('ShaderNodeVectorMath')
            distort.operation='SCALE'
            distort.inputs['Scale'].default_value=.23
            nt.links.new(noise.outputs['Color'],distort.inputs[0])
            add=nodes.new('ShaderNodeVectorMath')
            nt.links.new(tex.outputs['Object'],add.inputs[0])
            nt.links.new(distort.outputs[0],add.inputs[1])
            vor=nodes.new('ShaderNodeTexVoronoi')
            vor.feature='DISTANCE_TO_EDGE'
            vor.inputs['Scale'].default_value=2.57
            nt.links.new(add.outputs[0],vor.inputs[0])
            ramp=nodes.new('ShaderNodeValToRGB')
            nt.links.new(vor.outputs[0],ramp.inputs[0])
            e=ramp.color_ramp.elements
            e[0].color=(.175,.127,.088,1)
            e[1].position=.043
            # Interrupt fissures where the crust is still intact.
            patches=nodes.new('ShaderNodeMath')
            patches.operation='SUBTRACT'
            patches.inputs[1].default_value=.545
            nt.links.new(noise.outputs[0],patches.inputs[0])
            patches.use_clamp=True
            cuts=nodes.new('ShaderNodeMath')
            cuts.operation='ADD'
            nt.links.new(patches.outputs[0],cuts.inputs[0])
            nt.links.new(vor.outputs[0],cuts.inputs[1])
            nt.links.new(cuts.outputs[0],ramp.inputs[0])
            mul=nodes.new('ShaderNodeVectorMath')
            mul.operation='MULTIPLY'
            nt.links.new(nodes['Vector Math'].outputs[0],mul.inputs[0])
            nt.links.new(ramp.outputs[0],mul.inputs[1])
            nt.links.new(mul.outputs[0],bs.inputs[0])
            relief=nodes.new('ShaderNodeBump')
            relief.inputs['Strength'].default_value=.29
            nt.links.new(ramp.outputs[0],relief.inputs['Height'])
            nt.links.new(nodes['Bump'].outputs[0],relief.inputs['Normal'])
            nt.links.new(relief.outputs[0],bs.inputs['Normal'])
        return m
    stone=mat('basalt',.059,.052,.046,8,.24,.31)
    slate=mat('slate',.073,.062,.053,8,.27,.32)
    # Split ash, hemp and bone from mute_mobile_derrick, weathered as on mute_drillrig.
    wood=mat('ash',.128,.077,.046,3,.53,.26)
    bark=mat('bark',.068,.042,.026)
    rope=mat('hemp',.283,.184,.096,10,.52,.26)
    bone=mat('bone',.313,.246,.174,2,.42)
    ivory=mat('skull',.369,.302,.222,2,.59)
    blues=[mat('hide'+str(i),.043*f,.099*f,.29*f,3,.48,.14)
           for i,f in enumerate((.65,1.22,.87,1.51,.76))]
    dust=mat('frayed',.19,.123,.074)
    clay=mat('clay',.184,.079,.041,4,.39,.29)
    lip=mat('clay lip',.209,.089,.046,4,.4,.29)
    dark=mat('char',.013,.008,.005)
    iron=mat('iron',.065,.052,.042)
    def at(x,y,angle=0):
        return Matrix.Translation((x,-y/SE,0)) @ Matrix.Rotation(radians(angle),4,'Z')
    group=at(0,0)
    def fx(kind,p):
        x,y,z=group @ V(p)
        effects.append((kind,x-80,-y*SE-z*CE-37,k-3))
    pieces = {}

    def mesh(v,f,m,b=.13):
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

    def path(points,r,m):
        for a,c in zip(points,points[1:]):
            tube(a,c,r,m,9,0)

    def oval(p,size,m,angle=0):
        rot=Matrix.Rotation(radians(angle),3,'X')
        loft([[V(p)+rot @ V((size[0]*cos(a)*cos(t),size[1]*sin(a)*cos(t),size[2]*sin(t)))
               for a in np.arange(16)*pi/8] for t in np.linspace(-1.55,1.55,10)],m,-1)

    def lash(x,y,z,r):
        for i in range(3):
            tube((x,y,z+i*.59),(x,y,z+i*.59+.53),r+.08*(i%2),rope,12,.12)

    def finish():
        shift=ground(col*CW+AX-80,AY-37)
        for (m,b),(v,f) in pieces.items():
            ob=mesh_object(m.name,v,f,material('block',(.26,)*3,var=0,bump=0) if STEP=='block' else m,b<0)
            ob.location=shift
            if b>0:
                mod=ob.modifiers.new('edge','BEVEL')
                mod.width,mod.segments,mod.harden_normals=b*PX,2,True

    if k>=6:
        # Import the actual articulated beast without running its CLI.
        sys.argv[-1]='enclosure'
        try:
            from units import giant_scorpion as beast
        finally:
            sys.argv[-1]=STEP
        if not hasattr(beast,'mats'):
            beast.materials()
            # A grazing band of worn enamel across the sunward shell edges.
            nt=beast.mats[1].node_tree
            normal=nt.nodes.new('ShaderNodeNewGeometry').outputs['Normal']
            dot=nt.nodes.new('ShaderNodeVectorMath')
            dot.operation='DOT_PRODUCT'
            dot.inputs[1].default_value=(-.58,.29,.76)
            nt.links.new(normal,dot.inputs[0])
            band=nt.nodes.new('ShaderNodeMapRange')
            for socket,value in zip(list(band.inputs)[1:5],(.49,.96,1.19,3.1)):
                socket.default_value=value
            nt.links.new(dot.outputs['Value'],band.inputs[0])
            scale=nt.nodes.new('ShaderNodeVectorMath')
            scale.operation='SCALE'
            nt.links.new(nt.nodes['Vector Math'].outputs[0],scale.inputs[0])
            nt.links.new(band.outputs[0],scale.inputs['Scale'])
            nt.links.new(scale.outputs[0],nt.nodes['Principled BSDF'].inputs[0])
        f=k-6
        before=set(bpy.context.scene.objects)
        beast.build(1536,[0,3,2,1][f])
        ob=(set(bpy.context.scene.objects)-before).pop()
        assert ob.name.startswith('carapace')
        for vert in ob.data.vertices:
            p=vert.co/PX
            lift=max(0,min(1,(-p.y-9)/7))*max(0,min(1,(abs(p.x)-6)/6))
            # Keep the heavy body in the centre of the pen, clear of the canopy.
            if abs(p.x)<7 and abs(p.y)<10 and p.z>6:
                p.x*=1+.19*min(1,(10-abs(p.y))/2)*min(1,7-abs(p.x))
            # Turn the left pincer forward around its elbow, away from the awning.
            if p.x<-6 and p.y<-8 and p.z>3:
                a=(.99 if f==0 else .86)*min(1,(-p.y-8)/2)*min(1,(-p.x-6)/2)
                u,v=p.x+8,p.y+9.75
                p.x,p.y=-8+u*cos(a)-v*sin(a),-9.75+u*sin(a)+v*cos(a)
            p.z+=lift*([0,2,4,3] if p.x<0 else [1,0,2,3])[f]
            if p.y>4 and p.z>12:
                h=(p.z-12)/16
                p.z+=h*[1.6,4,5.7,7][f]
                p.x+=h*[0,1,-1,-2][f]
            vert.co=p*PX
        ob.scale=(.81,.93,1.44)
        ob.rotation_euler.z=radians(-38)
        ob.location=ground(col*CW+AX+45,AY+16)
        return

    def rock(x,y,z,w,d,h,m,seed,rect=False):
        rand=np.random.default_rng(seed).uniform
        rings=[]
        # Split faces run down the full height, interrupted by shelves and spalls.
        n=12 if rect else 10
        axes=[]
        for i in range(n):
            a=(i+.5)*2*pi/n+rand(-.11,.11)
            f=rand(.88,1.09)
            if rect: f/=(abs(cos(a))**4+abs(sin(a))**4)**.25
            axes.append((cos(a)*f,sin(a)*f,rand(.24,.7),rand(.61,.91)))
        for j,(q,r) in enumerate([(0,1),(.15,1.03),(.5,1),(.85,.99),(1,.69)]):
            row=[]
            for i,(u,v,shelf,cap) in enumerate(axes):
                f=r*rand(.91,1.08)
                if j in (1,2,3) and (i+seed+j)%6==0: f*=.69
                t=(0,rand(.06,.21),shelf,cap,1-rand(0,.082))[j]
                row.append((x+w*(u*f+.065*sin(seed+4*t)),y+d*(v*f+.07*cos(seed+5*t)),z+h*t))
            rings.append(row)
        chips=mat('fresh split',.086,.074,.063,9,.28,.32)
        verts=sum(rings,[])+[(x-.13*w,y+.15*d,z+h)]
        faces=[]
        for i in range(n):
            faces.append((4*n+i,4*n+(i+1)%n,5*n))
        for j in range(4):
            for i in range(n):
                a=j*n+i
                b=j*n+(i+1)%n
                for tri in [(a,b,a+n),(b,b+n,a+n)]:
                    u,v,t=[V(verts[ix]) for ix in tri]
                    if (v-u).cross(t-u).normalized().z>.34 and m!=dark:
                        mesh([u,v,t],[(0,1,2)],chips,0)
                    else:
                        faces.append(tri)
        mesh(verts,faces,m,0)

    def rib(a,c,r=.95):
        a,c=V(a),V(c)
        axis=(c-a).normalized()
        tube(a,c,(r,r*.82),bone,10,0)
        for p in (a,c):
            oval(p,(1.24*r,1.22*r,1.06*r),bone)
            for t in (1.5,2.16):
                v=p+axis*r*t*(1 if p==a else -1)
                tube(v,v+axis*.4,r*1.17,rope,9,0)

    pale=mat('bone fence',.384,.319,.242,5,.31,.19)
    # Fence coordinates are feet on the ground plane in the original image.
    for x,y,u,v,n,side in [(52,23,111,23,21,0),(42,25,18,63,17,-1),
                            (121,25,153,55,16,1),(152,58,108,91,21,2),
                            (111,24,85,54,13,3)]:
        if side==3 and k in (3,4): continue
        for j in range(n):
            t=(j+.5)/n
            group=at(x+(u-x)*t,y+(v-y)*t)
            h=rng.uniform(9,11.5) if side<2 else rng.uniform(7,10)
            length=(17 if j%9 in (0,1,8) else 14) if side==0 else (16 if side<2 else 5)
            length+=rng.uniform(-1.6,1.6)+2.1*sin(j*4.1+side)*(.68 if side>=2 else 1)
            dx=side if side<2 else .12
            lean=rng.uniform(-.87,.87)
            tube((0,0,0),(lean*.4,0,h+2),(1.68,1.19),[wood,bark][j%2],7,.08)
            tube((1.3,.1,0),(1.46,.3,h+length*.55),(1.06,.28),wood,6,0)
            lash(lean*.36,0,h-2,1.63)
            a=(lean*.28,0,h-.45)
            for i in range(6):
                q=(i+1)/6
                b=(dx*5*q*q+lean*(q+.3)+.45*sin(q*pi*1.5+j),1.7*q*q,h+length*(1-(1-q)**1.55))
                if broken and side not in (1,2) and j%8==3 and i>2: break
                tube(a,b,(1.16-.15*i,1.01-.15*i),pale if j%4 else ivory,9,0)
                a=b
    if k!=3:
        for x,y in [(46,21),(117,22),(155.3,55)]:
            group=at(x,y)
            rock(0,0,0,7.1,7,20,slate,int(x))
            if k==4 and x!=46: fx('weld',(0,-2,20))
    # Sewn strips. Share vertices along the folds, leave ragged holes through both layers.
    def cloth(point,n,m,holes,seed):
        rand=np.random.default_rng(seed).uniform
        pts={}
        for i in range(n+1):
            for j in range(m+1):
                u=i/n
                v=(j+rand(-.72,.72)*(j==0))/m
                sag=.58*sin(pi*u*4)**2+.26*sin(41*u+v*7)+.15*sin(69*u-v*8)
                pts[i,j]=V(point(u,v,-sag+rand(-.13,.13)))
        keep=set()
        for i in range(n):
            for j in range(m):
                if any(((i-x)/w)**2+((j-y)/h)**2<rand(.68,1.3) for x,y,w,h in holes): continue
                keep.add((i,j))
        for i,j in sorted(keep):
            corners=[pts[i,j],pts[i+1,j],pts[i+1,j+1],pts[i,j+1]]
            fabric=blues[(i*4//n+seed)%5]
            if (j<rand(-1,m*.16) or (i%n in (1,n-2) and sin(j*.6)> .3)): fabric=dust
            if (i%12<2 or j%7==0) and sin(i*.55+j*.87)>.74 and rand(0,1)<.5:
                a,b,c,d=corners
                mesh([a,a.lerp(b,.66),a.lerp(c,.64),d],[(0,1,2,3)],dust,0)
            mesh(corners,[(0,1,2,3)],fabric,0)
            for l,adj in enumerate(((i,j-1),(i+1,j),(i,j+1),(i-1,j))):
                if adj in keep: continue
                a,b=corners[l],corners[(l+1)%4]
                drop=V((0,0,-rand(.45,1.6)))
                mesh([a,b,b+drop,a+drop],[(0,1,2,3)],bark,0)
                if j==0 or 0<adj[0]<n-1:
                    tube(a,b,.2,dust,6,0)
                    if rand(0,1)<.44: tube(a,a+drop*1.27,(.14,.04),rope,5,0)
        for i in (n//4-1,n//2+2,3*n//4+1):
            for j in range(m):
                if (i,j) not in keep: continue
                a,b=pts[i,j],pts[i,j+1]
                tube(a,b,.29,bark,7,0)
                if j%2==0:
                    tube(a.lerp(pts[i-1,j],.56),b.lerp(pts[i+1,j+1],.65),.21,rope,7,0)

    group=at(77,67,-18)
    def dome(a,t,r=1):
        return (26*r*cos(a)*cos(t),25*r*sin(a)*cos(t),31*r*sin(t))
    if k!=3:
        if k!=4:
            for half in range(2):
                holes=[(11,9,1.4,2)] if half else []
                if broken and half: holes.extend([(22,13,6,7),(28,16,4,5),(17,8,3,4)])
                cloth(lambda u,v,d:dome(pi*(half+u),1.57*v,1+d/27),48,23,holes,half+1)
        for j in range(8):
            a=pi*j/4
            path([dome(a,t,1.01) for t in np.linspace(0,1.57,16)],.9,bone)
            for t in (.48,1.14):
                path([dome(a,b,1.01) for b in (t,t+.054)],1.1,rope)
        oval((0,0,31),(2.7,2.7,1.32),rope)
    group=at(55,89,-21)
    def arch(a,y,r=1):
        return (16*r*cos(a),y,28*r*sin(a))
    for y in (0,8,16,24):
        path([arch(a,y,1.008) for a in np.linspace(0,pi,25) if not (broken and y==0 and a>1.6)],1 if y==0 else .74,bone)
        for t in (.43,1.08,2.13,2.7):
            if broken and y==0 and t>1.6: continue
            path([arch(a,y,1.02) for a in (t,t+.075)],1.18,rope)
    if k!=3:
        holes=[(7,6,1.2,1.6),(37,13,1.4,1)]
        if broken: holes.extend([(19,4,5,7),(22,11,6,4),(11,15,4,2)])
        cloth(lambda u,v,d:arch(pi*u,31*v,1+(d-.39*sin(31*v*pi/8)**2)/21),48,24,holes,4)
        mesh([arch(t,9,.98) for t in np.linspace(0,pi,25)],[tuple(range(25))],dark,0)
    if k not in (3,4):
        group=at(62,37.2)
        if k==5:
            group=at(59,42) @ Matrix.Diagonal((.74,.81,.91,1))
        # Six hand-packed clay coils. Missing sectors reveal a recessed burnt core.
        rings=[(0,22),(12,22.4),(22,20.6),(31,17.5),(39,13.2),(46,8.5),(50,.6)]
        for j,((z,r),(h,s)) in enumerate(zip(rings,rings[1:])):
            if k==5 and j>=4: break
            def section(i):
                a=i*pi/48
                row=[]
                for q,bulge in [(0,-2.7),(.13,-.34),(.27,.68),(.57,.62),(.82,.1),(1,-2.45)]:
                    rad=r+(s-r)*q+bulge+.36*sin(a*7+j)+.22*cos(a*15+q)+.14*sin(a*31+q*3)
                    t=z+(h-z)*q+.49*sin(a*4+j+q)+.23*cos(a*12)
                    if k==5: t*=.69
                    row.append(V((rad*cos(a),rad*sin(a),t)))
                return row
            drum(z*(.69 if k==5 else 1),h*(.69 if k==5 else 1),(r*.76,s*.76),dark if broken else bark,36)
            for i in range(96):
                a,b=section(i),section(i+1)
                for l in range(5):
                    delta=min(abs(i-76-3*sin(j+l*.37)),abs(i-66+2*sin(l*.46+j)))
                    if broken and (j!=1 or i>71) and (j!=3 or i<72) and delta<[0,1,3,1.6,.4,0][j]+.55*sin(i*4+l): continue
                    v=[a[l],b[l],b[l+1],a[l+1]]
                    inner=[V((p.x*.69,p.y*.69,p.z)) for p in v]
                    mesh(v+inner,[(0,1,2,3)],(clay,lip)[j%2],0)
                    if broken or l in (0,4):
                        mesh(v+inner,[(m,(m+1)%4,(m+1)%4+4,m+4) for m in range(4)],bark if broken else clay,0)
            if j==5 or (k==5 and j==3):
                oval((0,0,49 if j==5 else 26),(5 if j==5 else 12,5 if j==5 else 12,2),lip)
        for x,y,s in [(14,69,1),(98,95,-1)]:
            group=at(x,y,-18)
            if k==5 and s==1:
                group=group @ Matrix.Translation((10,0,0)) @ Matrix.Diagonal((.77,1,1,1)) @ Matrix.Translation((-10,0,0))
            rock(0,0,0,10.05,6.9,32.5,stone,x,True)
            rock(13*s,0,0,6.3,6.2,21,slate,x+1)
            rock(10*s,0,0,4.1,6.5,29,stone,x+2)
            for i in (-1,1):
                rock(i*5,-5,0,5.4,2.8,19 if broken and i==s else 31,slate if i==1 else stone,x+i,True)
            if k==5:
                fx('weld',(3,-4,32.5) if s==1 else (-4,-7.8,21))
            else:
                box(0,0,32.5,20,12,.56,bark)
                for i in (-1,1):
                    rib((i*10,-7,2 if not broken else 19),(i*10,-7,34))
                    rib((i*10,-8,33),(i*10,8,33))
                    rib((-12,i*6,33),(12,i*6,33))
                    for j in range(3): lash(i*10,-7,29+j,1.32)
                for t in range(-8,10,3):
                    tube((t,-6,33),(t,-4,33.3),.18,rope)
                if broken:
                    for j in range(4):
                        rock(s*(4+sin(j)), -7, 20+2*j, 2.5, 1.45, 3.5, dark, x+j+8)
                    path([(-3,-7.9,31),(0,-8,24),(-2,-8,19),(3,-8,11),(2,-7.9,2)],.42,dark)
        for x,y in [(46,69),(80,80)]:
            group=at(x,y,-32)
            rock(0,0,0,5.2,5,31,stone,x)
            for z in (19,27): lash(0,0,z,5.25)
            group=group @ Matrix.Translation((0,-.6,34.9)) @ Matrix.Rotation(radians(17),4,'X')
            i=int(x==80)
            # Polar sections from occiput to muzzle. Carve sockets into the
            # upper cheeks so that the overhanging brow shades the inside.
            wide=.94
            length=.94
            stain=material('old marrow',(.22,.142,.085),.97,0,.56,8,.24)
            skullbone=material('sun bone',(.326,.277,.209),.98,0,.46,9,.24)
            profile=[(8,1.9,1.8,0),(6,4.3,3.5,0),(3,5.65,4.21,.1),
                     (.5,6,4.52,0),(-3,5.4,4.14,-.29),(-5,4.27,3.53,-.51),
                     (-9,3.18,2.81,-.96),(-13,2.67,2.06,-1.52),
                     (-15,1.98,1.53,-1.82),(-16,.62,.77,-2)]
            def section(y):
                for a,b in zip(profile,profile[1:]):
                    if y>=b[0]:
                        t=(a[0]-y)/(a[0]-b[0])
                        return [v+t*(w-v) for v,w in zip(a[1:],b[1:])]
            def surface(y,t):
                w,r,z=section(y)
                side=1 if cos(t)>0 else -1
                phi=abs((t+pi/2)%(2*pi)-pi)
                orbit=((phi-.88+.04*i+.043*y)/.49)**2+((y+1.14+.28*side-.24*i)/(2.37+i*.09))**2
                nose=((phi-.34)/.23)**2+((y+12.63+.3*side)/1.89)**2
                depth=max(0,1-min(orbit,nose))**1.4
                lip=max(0,1-((y-1.17)/1.64)**2-((phi-.77)/.59)**2)
                wear=sin(3*t+y*.84+i)*.107+sin(8*t-y*.41)*.086
                w*=1+(wide-1)*min(1,(y+16)/12)
                x=(w+wear+.51*lip)*cos(t)*(1-.66*depth)
                z+=(r+wear+.58*lip)*sin(t)*(1-.82*depth)
                return V((x,y*length,z)),min(orbit,nose)
            rings=[]
            for j in range(49):
                y=8-j*.5
                ring=[surface(y,t*pi/24) for t in range(48)]
                rings.append([p for p,d in ring])
                if not j or (STEP=='block'):continue
                for t,(v,depth) in enumerate(ring):
                    n=(t+1)%48
                    patch=sin(t*.47+i)+cos(y*.93-t*.24)+.35*sin(2*t+y)
                    m=dark if depth<.64 else stain if depth<1.06 or (patch>1.28 and (y>2 or v.z<-.3)) else skullbone
                    mesh([rings[-2][t],rings[-2][n],ring[n][0],v],[(0,1,2,3)],m,0)
            if (STEP=='block'):loft(rings,ivory,0)
            else:
                for ring in (rings[0],rings[-1]):mesh(ring,[tuple(range(48))],stain,0)
                for sign in (-1,1):
                    # Slim lower jaw, broken shadow line and recessed tooth roots.
                    jaw=[(sign*w*wide,y*length,z) for w,y,z in
                         [(4.4,1,-1.4),(4.21,-4,-2.34),(3.14,-8,-3.12),(2.03,-13,-3.39),(.77,-15,-3.28)]]
                    for j,(a,b) in enumerate(zip(jaw,jaw[1:])):
                        tube(a,b,(1.18-.21*j,.98-.21*j),skullbone,9)
                        if j>0:
                            lift=V((0,0,1.08-.16*j))
                            tube(V(a)+lift,V(b)+lift,.19,bark,6,0)
                    for y in (-7,-8.6,-10.4):
                        v=V((sign*(3.31+.27*(y+7))*wide,y*length,-2.72))
                        tube(v,v+V((0,-.16,-.48)),(.34,.26),ivory,6,0)
                for j,(y,t) in enumerate([(6,1.46),(3,.57),(-4,1.8),(-9,1.48)]):
                    for n in range(6):
                        v=surface(y,t)[0]
                        y-=.54
                        t+=.065*sin(i+n*3)+.049*(-1)**j
                        tube(v,surface(y,t)[0],(.115-.011*n,.096-.011*n),bark,5,0)
        if full:
            group=at(101,45,-32)
            cloth(lambda u,v,d:((u-.5)*15,(v-.5)*21,8+d),16,21,
                  [(6,6,3,3),(9,15,3,2)] if broken else [],3)
            for s in (-1,1):
                for i in (-1,1):
                    drum(0,8,.86,wood,9,s*7,i*10)
                rib((s*7,-10,7),(s*7,10,7))
            for y in (-10,0,10):
                tube((-7,y,8),(7,y,8),.49,rope)
            group=at(76,89)
            oval((0,0,4),(3.6,3.8,4.6),wood)
            lash(0,0,7,1.43)
            drum(8,9,(.86,2),wood)
            for r in (2,2.8,3.6):
                path([(-3+r*cos(t),-4+r*.56*sin(t),.42) for t in np.linspace(0,2*pi,16)],.37,rope)
    if k in (4,5):
        # Last scaffold is smaller. Braided rope hoist only in the middle stage.
        group=at(42,45,-16) if k==4 else at(120,66,-35)
        w=14 if k==4 else 8
        for i in (-1,1):
            for j in (-1,1):
                x,y=i*w,j*4
                tube((x-i,y,0),(x+i*.61,y,11),(1.26,1.06),wood,8)
                tube((x+i*.61,y,11),(x,y,20),(1.08,.92),wood,8)
                for z in (4,12,17): lash(x,y,z,1.47)
            tube((i*w,-4,4),(-i*w,-4,13),.64,bone)
            tube((i*w,-5,13),(i*w,5,13),.9,bark)
        for y in (-3,0,3):
            box(0,y,14,w*2+4,2.9,1.1,rope,.21)
        tube((-w,4,18),(w,4,18),.8,bone)
        if k==4:
            tube((7,3,0),(6,3,36),1.48,wood)
            tube((-12,3,33),(9,3,33),1.24,wood)
            tube((6,3,24),(-3,3,33),.98,bone)
            lash(6,3,32,1.96)
            tube((-10,2,32),(-10,4,32),2.22,iron)
            path([(-10,2,33),(-10,2,25)],.49,rope)
            rock(-10,2,19,3.5,2.5,4,slate,71,True)
            for i in (-1,1):
                path([(-10,2,26),(-10+3*i,-1,22),(-10+3*i,-1,19)],.47,rope)
            fx('weld',(-10,-1,22))
        group=at(111,73) if k==4 else at(31,60)
        drum(0,27,1.14,wood)
        for z in (3,23): lash(0,0,z,1.55)
        drum(26,27,2,iron)
        for a in np.arange(8)*pi/4:
            tube((1.6*cos(a),1.6*sin(a),27),(3*cos(a),3*sin(a),31),.38,iron)
        drum(29,30,2.9,iron)
        fx('fire',(0,0,31))
    finish()

if STEP=='block':
    sc=reset()
    short_shadows()
    build(0,0)
    camera(sc,CW,CH,4)
    render(sc,NAME+'_block.png',3,True)
    q=load(PATH+'block.png',1,1)
    a=stock()
    jpg('outline',np.hstack((a,a*(1-q[...,3:4]/510)+q[...,2::-1]*.5)))
    sys.exit()

if STEP in ('preview','proof','render','ghost'):
    sc=reset()
    short_shadows()
    preview=STEP in ('preview','proof')
    stages=[0,1,8 if STEP=="proof" else 6] if preview else [0,1,3,4,5,6,7,8,9]
    if STEP=='ghost': stages=[0]
    for col,k in enumerate(stages):
        build(k,col)
    w=CW*len(stages)
    if STEP!='ghost':
        mesh_object('ground',[(-20,-40,0),(w*PX+20,-40,0),(w*PX+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,4)
    render(sc,NAME+'_'+STEP+'.png',3 if preview else 7,transparent=True)
    if preview: proof()
    if STEP=='render':
        with open(K.R+'bin/HD/'+NAME+'.fx','w') as out:
            for kind,x,y,s in effects:
                print(kind,round(x,2),round(y,2),s,file=out)
        sc=reset()
        short_shadows()
        build(0,0)
        camera(sc,CW,CH,4)
        render(sc,NAME+'_ghost.png',5,True)
    else:
        sys.exit()

def bounds(mask,scale=4):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])/scale-[AX,AY,AX,AY]

def pack():
    solids=[]
    sheet=load(PATH+'render.png',vivid=1.15,contrast=1.15,blue=1.35)
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    cells=list(np.split(sheet,9,axis=1))
    cells.insert(2,load(PATH+'ghost.png',vivid=1.15,contrast=1.15,blue=1.35))
    # Hide shadow catcher noise along margins. Measure silhouettes before applying ground.
    for i,c in enumerate(cells):
        c[c[...,3]<10]=0
        b,g,r,alpha,mask=np.moveaxis(c,2,0)
        mask[(b>1.5*r)&(b>1.22*g)&(b>24)&(alpha>18)]=255
        mask[(b<=1.13*g)|(b<=1.22*r)|(alpha==0)]=0
        if i<6:
            solid=bounds(c[...,3]>220)
            solids.append(solid)
            print('solid bounds',i,solid)
            if i<2:
                delta=solid-[-80,-37,82,65]
                print('model vs original placement',i,delta,'OUTLIER' if max(abs(delta))>2 else '')
    ghost=cells[2]
    ghost[ghost[...,3]<20]=0
    grey=ghost[...,:3].mean(-1,keepdims=True)
    ghost[...,:3]=.61*ghost[...,:3]+.39*grey
    ghost[...,:4]=np.rint(ghost[...,:4]*.5)
    ghost[...,4]=ghost[...,4]*.65
    rng=np.random.default_rng(36)
    noise=rng.normal(size=x.shape)
    # Smooth, irregular clods below individual grains, with no pixel replication.
    grain=rng.normal(size=x.shape)
    for step in (1,2,4,7):
        for axis in (0,1):
            grain=(np.roll(grain,step,axis)+2*grain+np.roll(grain,-step,axis))*.25
    grain/=grain.std()
    # Fade outward from the polygon of the stockade, not the tops of the stakes.
    outline=[(-70,36),(-36,-17),(38,-17),(78,16),(25,62)]
    distance=np.minimum.reduce([((x-u)*(b-v)-(y-v)*(a-u))*-1/math.hypot(b-v,a-u)
                                for (u,v),(a,b) in zip(outline,outline[1:]+outline[:1])])
    alpha=np.clip((distance+15+1.5*grain+.8*noise)/15,0,1)
    alpha*=np.clip(np.minimum(85-abs(x-1),80-y)/7,0,1)
    soil=np.clip([60,109,162]+(noise*8+grain*8+6*np.sin(.51*x+.26*y))[...,None],0,255)
    for cx,cy,r in rng.uniform([4,4,.68],[CW*4-5,CH*4-5,3.68],(1850,3)):
        ix,iy=int(cx),int(cy)
        if alpha[iy,ix]<.08:continue
        area=np.s_[iy-4:iy+5,ix-4:ix+5]
        dy,dx=np.mgrid[-4:5,-4:5]
        dx=dx+ix-cx
        dy=(dy+iy-cy)*rng.uniform(1.08,1.81)+dx*rng.uniform(-.44,.44)
        stone=np.clip(r+.43-np.hypot(dx,dy),0,1)
        light=rng.uniform(-31,27)-22*(dx+dy)/r
        soil[area]+=stone[...,None]*(light[...,None]+np.array([10,3,-7]))
    soil=np.clip(soil,0,255)
    for c in cells[:2]:
        a=alpha*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+a[...,None]*soil)
        c[...,3]=np.rint(c[...,3]+255*a)
    # DockPoint index 0 absent on the parent. Composite onto the identical opaque
    # pixels of the idle pass, avoiding double alpha on the soft outer fringe.
    for i,c in enumerate(cells[6:]):
        base=cells[0]
        window=(x>=17)&(x<67)&(y>=-20-(i==3))&(y<48)&(base[...,3]==255)
        awning=(x>9)&(x<34)&(y>-10)&(y<13)&(base[...,4]>128)
        claw=(c[...,3]>220)&(x<41)&(y<24)&(y>-8)
        for gap in range(32):
            if (awning & claw).any(): break
            claw=claw|np.roll(claw,1,0)|np.roll(claw,-1,0)|np.roll(claw,1,1)|np.roll(claw,-1,1)
        print('pose',i,'clearance to blue canopy (HD pixels)',gap)
        # Leave the damaged canopy and broken fence visible through this overlay.
        window &= ~((x<35)&(y>-10)&(y<14))
        window &= ~((x<28)&(y<0))
        window &= ~((x<22)&(y>=14)&(y<32))
        c[(c[...,3]<24)&~window]=0
        a=1-c[window,3:4]/255
        c[window,:4]=np.rint(c[window,:4]+a*base[window,:4]).clip(0,255)
        c[window,4]=np.rint(c[window,4]*(1-a[:,0])+a[:,0]*base[window,4])
    for c in cells:
        b,g,r,alpha,mask=np.moveaxis(c,2,0)
        mask[(b<=r)|(b<=g)]=0
        mask[(b>1.5*r)&(b>1.22*g)&(b>24)&(alpha>180)]=255
    assert ghost[...,3].max()==128
    assert all(c[...,4].max()==255 for i,c in enumerate(cells) if i not in (2,3))
    p=Pack()
    for t,seq in TABLES.items():
        if t not in (452,456,460):
            assert [j for j in range(16) if BASE+t-32+4*j in L.ptr]==[8]
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,i in enumerate(seq):
            p.add(NAME,3,t,8 if t not in (452,456,460) else 0,f,cells[i],0,0,(CW,CH),(AX,AY))
    assert len(p.found)==10
    p.save(NAME)
    return solids

def check(solids):
    import subprocess
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,v,s,n,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,s,n)==(b'KHDS',1,4,10)
    index={}
    for i in range(n):
        rec=struct.unpack_from('<4I4iI',data,20+i*36)
        index[rec[:4]]=rec[4:]
    seen=set()
    reported=set()
    sand=np.full((CH*4,CW*4,3),(211,175,119),np.uint8)
    def tile(i,old=False,red=False,base=None):
        t,f=ROWS[i]
        ox,oy,a,im=frame(t,f)
        canvas=sand.copy() if base is None else base.copy()
        x,y=(AX-ox)*4,(AY-oy)*4
        if old:
            a=a.repeat(4,0).repeat(4,1)
            dst=canvas[y:y+len(a),x:x+a.shape[1]]
            dst[a>0]=PAL[a[a>0]]
            return canvas
        ow,oh,v=K.raw_hash(L,im)
        key=v,ow,oh,L.u(im+4)&1
        seen.add(key)
        dx,dy,w,h,o=index[key]
        px=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w,1).astype(int)
        if base is None and key not in reported:
            reported.add(key)
            original=np.array([-ox,-oy,ow-ox,oh-oy])
            actual=bounds(px[...,3]>(88 if i==2 else 220))+[AX+dx/4-ox,AY+dy/4-oy]*2
            if i<2:
                # Compare each pre-soil silhouette to the original placement footprint.
                actual=solids[i]
                px0,py0,placement,_=frame(548,0)
                original=np.array([-px0,-py0,placement.shape[1]-px0,placement.shape[0]-py0])
            print(t,f,'bounds',actual,'delta',actual-original,'OUTLIER' if max(abs(actual-original))>2 else '')
        rgb=px[...,2::-1].astype(int)
        alpha=px[...,3:].astype(int)
        if red:
            light=rgb@[2,3,1]
            denom=(team>>16)*2+((team>>8)&255)*3+(team&255)
            target=np.minimum(alpha,light[...,None]*PAL[28]//denom)
            rgb+=np.trunc((target-rgb)*mask/255).astype(int)
        x+=dx
        y+=dy
        dst=canvas[y:y+h,x:x+w]
        dst[:]=np.clip(rgb+dst*(255-alpha)//255,0,255)
        if i in (4,5):
            for line in open(K.R+'bin/HD/'+NAME+'.fx'):
                kind,u,l,stage=line.split()
                if int(stage)!=i-3: continue
                a,b=round(4*(AX+float(u))),round(4*(AY+float(l)))
                color=(255,78,8) if kind=='fire' else (0,255,212)
                canvas[b-2:b+2,a-10:a+10]=color
                canvas[b-10:b+10,a-2:a+2]=color
        return canvas
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    rows=[np.hstack([half(tile(i,old)[12:540,8:808]) for i in (j,j+1) for old in (True,False)]) for j in (0,2,4)]
    rows.append(np.hstack([tile(i,old)[94:406,460:660] for i in range(6,10) for old in (True,False)]))
    rows.append(np.hstack([tile(6,red=r,base=tile(0,red=r))[36:532,8:808] for r in (False,True)]))
    assert seen==set(index)
    for i in range(6,10):
        # Every pose must also fit on top of the parent, using the same origin.
        combined=tile(i,base=tile(0))
        assert np.any(combined!=tile(0))
    a=np.vstack(rows)
    K.png(PATH+'check.png',a.shape[1],len(a),a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)


    source=OUT+'/queue/'+NAME+'-v2.hds'
    old=open(source,'rb').read()
    assert len(data)<=1.3*len(old)
    for i in range(10):
        at=20+36*i
        assert old[at:at+16]==data[at:at+16]
        print('changed',ROWS[i],old[at+16:at+32]!=data[at+16:at+32] or
              not np.array_equal(record(source,i),record(K.R+'bin/HD/'+NAME+'.hds',i)))
    def pair(i):
        return np.hstack([tile(i,old=t)[:,48:768] for t in (True,False)])
    states=[pair(i) for i in range(6)]
    for i in range(6,10):
        states.append(np.hstack([tile(i,old=t,base=tile(j,old=t))[74:464,392:752]
                                 for j in (0,1) for t in (True,False)]))
    jpg('states',np.vstack(states))
    jpg('actual_size',half(half(np.vstack([np.hstack([tile(j) for j in range(i,i+3)]+[sand])
        for i in (0,3)]+[np.hstack([tile(j,base=tile(i)) for j in range(6,10)]) for i in (0,1)]))),False)
    neighbor(np.dstack([tile(6,base=tile(0))[...,::-1],np.full(sand.shape[:2],255,'B')]),'final')
    panels=[drawing()]+[tile(6,base=tile(j))[:,48:768] for j in (0,1)]
    rows=[fit(np.hstack(panels),450,1632)]
    new=data
    for data in (old,new):
        index={}
        for i in range(n):
            rec=struct.unpack_from('<4I4iI',data,20+i*36)
            index[rec[:4]]=rec[4:]
        strip=[]
        for level,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500)]:
            if not os.path.exists(PATH+level+'.jpg'):
                subprocess.run(['sips','-c','288','408','--cropOffset',str(y),str(x),
                                K.R+'art/design/maps/'+level+'/map.jpg','--out',PATH+level+'.jpg'],check=True)
            sand[:]=photo(PATH+level+'.jpg').repeat(2,0).repeat(2,1)
            strip.append(half(tile(6,base=tile(0))))
        rows.append(np.hstack(strip))
    jpg('wasteland',np.vstack(rows))

if STEP in ('pack','render'):
    check(pack())
