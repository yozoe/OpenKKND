"""Queued Blender steps: outline, preview, full (hull, launcher, pack). Standalone numpy Python: check."""
import os, sys, struct, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'barrage_craft'
DESIGN = Path(K.R)/'art/design'/NAME
STEP = sys.argv[-1]
PARTS = {'hull': (832, (80,72), (36,40)), 'launcher': (704,(54,50),(27,25))}
if STEP != 'check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

faded = (.044,.097,.259)
worn = (.225,.179,.132)
blue = (.013,.063,.269)
azure = (.017,.083,.318)
navy = (.006,.035,.16)
steel = (.197,.191,.185)
rim = (.235,.225,.21)
tube = (.118,.116,.113)
alloy = (.155,.151,.146)
iron = (.078,.076,.073)
black = (.018,.016,.016)
glass = (.012,.021,.033)


def block(m, c, pos, size):
    m.box(np.array(pos)-np.array(size)*.5, np.array(pos)+np.array(size)*.5, c)


def loft(m, c, rows):
    # Sections from nose to stern: station, half breadth, bottom, roof, chine.
    points = []
    for y,w,b,t,k in rows:
        points.extend((x,y,z) for x,z in [(-w,b+k),(-w+k,b),(w-k,b),
                      (w,b+k),(w,t-k),(w-k,t),(-w+k,t),(-w,t-k)][::-1])
    m.add(points,grid_faces(len(rows),8),c)


def nozzle(m,x,y,z,r,s):
    # Continuous annular lip, recessed sooty inner wall, no cap over the mouth.
    rings=[(-.7,.93),(.62,.97),(.66,1.04),(.9,1.04),(1,1),(1,.78),(.84,.76),(-.6,.71)]
    for ((a,u),(b,v),c) in zip(rings,rings[1:],[tube,iron,alloy,rim,steel,iron,(.006,)*3]):
        pts=[(x+rad*r*math.cos(t),y+s*q*r,z+rad*r*math.sin(t))
             for q,rad in [(a,u),(b,v)] for t in np.arange(32)*math.pi/16]
        faces=grid_faces(2,32,False)
        m.add(pts,[f[::-1] for f in faces] if s>0 else faces,c)
    m.tube([(x,y-s*.64*r,z),(x,y-s*.59*r,z)],.74*r,(.003,)*3,24)


def bolt(p,x,y,z):
    p.tube([(x,y,z),(x,y,z+.14)],.41,rust,8)
    p.tube([(x,y,z+.13),(x,y,z+.31)],.27,rim,6)


def plate(d,p,x,y,z,w,h,c):
    block(d,black,(x,y,z),(w+.41,h+.41,.24))
    block(d,c,(x,y,z+.15),(w,h,.24))
    for i in (-1,1):
        for j in (-1,1):
            bolt(p,x+i*(w/2-.6),y+j*(h/2-.6),z+.27)
    scar(d,x+.12*w,y+h*.5-.21,z+.28,w*.32,.46,chip)
    scar(d,x-w*.5+.2,y-.14*h,z+.29,.47,h*.42,rim)


def scuff(d, surface, u, v, w, h, seed, edge, core):
    # Two irregular nested flakes on a local surface. Subdivide to hug curved caps.
    rng=np.random.default_rng(seed)
    angles=np.arange(19)*math.tau/19
    radius=rng.uniform(.39,1.09,len(angles))
    for size,lift,c in [(1,.065,edge),(.77,.105,core)]:
        pts=[surface(u,v,lift)]
        faces=[]
        for ring in range(1,5):
            for j,t in enumerate(angles):
                r=size*radius[j]*ring/8
                pts.append(surface(u+w*r*math.cos(t),v+h*r*math.sin(t),lift))
                a=1+(ring-1)*19+j
                b=a+1 if j<18 else a-18
                faces.append((0,a,b) if ring==1 else (a-19,a,b,b-19))
        d.add(pts,faces,c)


def skirt(d):
    rng=np.random.default_rng(485)
    path=[(0,-25),(5,-25),(11,-17),(13,-9),(17,-7),(20,-4),(20,6),(17,9),(12,15),(9,21),(0,21)]
    for s in (-1,1):
        for a,b in zip(path,path[1:]):
            n=int(math.dist(a,b)*1.4)
            for j in range(n):
                v=[]
                for k in (0,.66,1):
                    x,y=np.array(a)+(np.subtract(b,a)*(j+k)/n)
                    z=(2.3 if x>14 else 1)+rng.uniform(-.32,.26)
                    if k==1 and rng.random()<.67:
                        z+=rng.uniform(.5,2.6)
                    v.extend([(x*s*.98,y*.98,5.2),(x*s*1.043,y*1.028,z)])
                d.add(v,[(0,1,3,2),(2,3,5,4)],rng.uniform(.019,.048)*np.array([1,.85,.75]))


def pods(p,d):
    # Wrap the paint from the front-view tank, avoiding its surrounding clamp.
    im=bpy.data.images.load(str(DESIGN/'sheet.png'))
    w,h=im.size
    buf=np.empty(w*h*4,'f')
    im.pixels.foreach_get(buf)
    ref=buf.reshape(h,w,4)[::-1,:,:3]
    for s in (-1,1):
        for y in (-5.5,5.5):
            shell=Mesh()
            def centre(x):
                return (s*x,y,11-.29*(x-10))
            def point(x,t,r):
                a,b,c=centre(x)
                return (a,b+r*math.sin(t),c+r*math.cos(t))
            def radius(x):
                return np.interp(x,[9,18,20,22,23.3],[5.77,5.72,5.4,4.1,.65])
            verts,colors=[],[]
            n=64
            for x in np.linspace(9,23.3,48):
                for t in np.arange(n)*math.tau/n:
                    dent=.65*math.exp(-((x-18.9)**2+(t-5.74)**2*22)) if s==1 and y<0 else 0
                    verts.append(point(x,t,radius(x)-dent))
                    rgb=ref[int(580+32*math.sin(t+s)),int(583+(x-16)*3.4)]
                    wear=np.clip((rgb[0]-.34)*3.1,0,1)
                    colors.append(np.array((faded if s<0 and y>0 else azure) if x>21 else (navy if s<0 and y>0 and x<17 else blue))*np.clip(.97+(rgb[2]-.43)*2.7,.47,1.49)*(1-wear)+np.array(alloy)*wear)
            faces=grid_faces(48,n)
            shell.add(verts,[q[::-1] for q in faces] if s>0 else faces,colors)
            weather(shell.out('pontoon',Matrix.Scale(PX,4),.55,.15),True)
            for x,width in [(16.6,.91),(20.65,.33)]:
                for off,c,r in [(0,iron,.2),(.11,faded,.32)]:
                    u,v=x+off,x+width-off
                    band=[point(q,t,radius(q)+r) for q in (u,v) for t in np.arange(32)*math.pi/16]
                    faces=grid_faces(2,32,False)
                    d.add(band,[q[::-1] for q in faces] if s>0 else faces,c if x<20 else navy)
                for t in np.arange(8)*math.pi/4:
                    p.tube([point(x+width/2,t,radius(x)+.22),point(x+width/2,t,radius(x)+.58)],.31,rim,8)
            for u,v in [(16.6,17.51),(20.65,20.98)]:
                for x in (u,v):
                    p.tube([point(x,t,radius(x)+.18) for t in np.linspace(0,math.tau,33)],.135,iron if x<20 else navy,6)
            for j in (-1,1):
                block(d,iron,(s*17,y+j*5,7.5),(1.6,.9,6.3))
                block(d,alloy,(s*17,y+j*5.4,9),(1.95,.63,1.6))
            # A strip follows the curvature of the tank, even over the end dome.
            def wrap(x0,x1,t0,t1,c,lift=.12):
                pts=[]
                for i,x in enumerate(np.linspace(x0,x1,9)):
                    for j,t in enumerate(np.linspace(t0,t1,13)):
                        pts.append(point(x,t,radius(x)+lift))
                faces=[q for i,q in enumerate(grid_faces(9,13,False)) if i%13!=12]
                d.add(pts,[q[::-1] for q in faces] if s>0 else faces,c)
            front=y<0
            hand=-1 if front else 1
            a=hand*.74
            # Rolled lip of the painted end cap. A split exposes the darker backing.
            wrap(19.82,20.61,-math.pi,math.pi,navy,.21)
            wrap(19.96,20.53,-2.9,a*.33,azure,.31)
            wrap(19.96,20.53,a*.33+.14,2.9,blue,.31)
            wrap(20.61,21.12,-math.pi,math.pi,iron,.34)
            wrap(20.7,21.03,-math.pi,math.pi,faded,.42)
            # Worn ring seats and a bruised dome, mapped in axial and angular coordinates.
            idx=int(s+1)+(1 if front else 0)
            def skin(x,t,lift):
                return point(x,t,radius(x)+lift)
            def dome(u,v,lift):
                r=math.hypot(u,v)
                x=np.interp(r,[0,.65,4.1,5.4],[23.32,23.3,22,20])
                return point(x+lift,math.atan2(u,v),r)
            scuff(d,dome,hand*(2.6-idx*.34),2.48-idx*.37,3.9-idx*.45,1.76+idx*.24,10+idx,chip,worn)
            if idx in (1,2):
                scuff(d,dome,-hand*3.35,1.3,1.33,3.42,15+idx,rust,steel)
            scuff(d,skin,19.82,-hand*(.35+.22*idx),2.1,.53,22+idx,chip,worn)
            scuff(d,skin,15.96,hand*1.18,2.4,.74,30+idx,rust,alloy)
            scuff(d,skin,18.12,hand*(.44+idx*.14),2.2,.58,48+idx,rust,worn)
            scuff(d,skin,19.4,hand*1.85,3,.81,95+idx,iron,(.14,.101,.069))
            # Split clamp and its rust-stained buckle.
            wrap(16.15,17.96,a-.24,a+.24,iron,.47)
            wrap(16.35,17.76,a-.18,a+.18,rust,.55)
            p.tube([point(17,a,6.16),point(17,a,6.68)],.46,rim,6)
            wrap(17.58,18.14,min(a,a*1.8),max(a,a*1.8),rust,.15)
            if front and s<0:
                wrap(17.72,20.54,-1.1,-.03,iron,.16)
                wrap(17.89,20.39,-1.04,-.08,steel,.26)
                for t in (-.93,-.21):
                    p.tube([point(19,t,5.86),point(19,t,6.2)],.31,rust,6)
            # Flaked paint along the hoop and the exposed end, varying by pod.
            for x,t,dx,dt in [(21.13,a*.38,.92,.56),(21.22,-a,.6,.29),
                              (19.98,hand*1.24,.71,.48),(17.56,-a*.45,.83,.33)]:
                t+=s*.19
                for k,(u,v) in enumerate([(0,.69),(.12,1),(-.18,.57),(.05,.36)]):
                    wrap(x+k*dx/4,x+(k+1)*dx/4,t+dt*u,t+dt*v,
                         worn if k!=3 else alloy,.18)
            for t in (a,-a*1.6):
                p.tube([point(21.91,t,4.14),point(22.25,t,4.14)],.34,alloy,6)


def weather(ob, dusty=False):
    # Object coordinates follow each copy through all sixteen rotations.
    nt = ob.data.materials[0].node_tree
    if nt.nodes.get('Patina'):
        return
    def node(kind):
        return nt.nodes.new('ShaderNode'+kind)
    def link(src, dest, slot):
        nt.links.new(src, dest.inputs[slot])
    coord = node('TexCoord')
    coord.name = 'Patina'
    noise = node('TexNoise')
    link(coord.outputs['Object'],noise,'Vector')
    noise.inputs['Scale'].default_value = .46
    noise.inputs['Detail'].default_value = 3
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Specular IOR Level'].default_value = .37
    base = bsdf.inputs['Base Color'].links[0].from_socket
    def ramp(src,lo,hi,start,end):
        n = node('MapRange')
        link(src,n,0)
        for i,v in enumerate((lo,hi,start,end),1):
            n.inputs[i].default_value = v
        return n.outputs[0]
    def mix(src,fac,color,mode):
        n = node('MixRGB')
        n.blend_type = mode
        link(fac,n,0)
        link(src,n,1)
        n.inputs[2].default_value = (*color,1)
        return n.outputs[0]
    grain = noise.outputs['Fac']
    base = mix(base,ramp(grain,.28,.69,.32,0),(.18,.17,.16),'MULTIPLY')
    if dusty:
        xyz = node('SeparateXYZ')
        link(coord.outputs['Object'],xyz,0)
        height = node('Math')
        height.operation = 'MULTIPLY_ADD'
        link(grain,height,0)
        height.inputs[1].default_value = 7
        link(xyz.outputs['Z'],height,2)
        base = mix(base,ramp(height.outputs[0],5,9,.56,0),(.103,.069,.042),'MIX')
    link(base,bsdf,'Base Color')


def scar(m, x, y, z, length, width, color):
    # Broken outlines on horizontal plate edges, in original sprite pixels.
    outline = [(-.5,0),(-.28,-.46),(-.1,-.3),(.2,-.5),(.5,-.15),
               (.32,.05),(.4,.32),(.06,.5),(-.15,.2),(-.42,.3)]
    m.add([(x+a*length,y+b*width,z) for a,b in outline],[tuple(range(len(outline)))],color)


rust = (.147,.048,.015)
oil = (.015,.012,.009)
chip = (.045,.042,.039)


def finish(body, detail, pipes, dusty=False):
    W = Matrix.Scale(PX,4)
    if STEP=='outline':
        for mesh in (body,detail,pipes):
            mesh.c=[np.full(v.shape,.24) for v in mesh.v]
            mesh.out('block',W,.8,0,False)
        return
    weather(body.out('cast', W,.56,.17,False,.33),dusty)
    weather(detail.out('trim', W,.56,.23,False,.085),dusty)
    weather(pipes.out('turned', W,.455,.32),dusty)


def hull():
    m,d,p = Mesh(),Mesh(),Mesh()
    loft(m,black,[(-25,5,1,5,1),(-17,11,1,5,1),(-9,13,1,5,1),
                  (-7,17,2,5,1),(-4,20,2.4,5,1),(6,20,2.4,5,1),(9,17,2,5,1),
                  (15,12,1,5,1),(21,9,1,5,1)])
    loft(m,iron,[(-25,5,4,7,1),(-16,11,4,10,2),(-9,12,4,14,2),
                 (15,12,4,14,2),(21,9,4,11,1)])
    loft(m,steel,[(-25,5,5,8,1),(-20,8,5,11,1.4),(-12,11,5,14,2),
                  (14,11,5,17,2),(21,9,5,14,2)])
    loft(m,glass,[(-20,6,10,11.5,.6),(-15,9,11,16.5,1),(-9,10,10,17,1)])
    loft(m,steel,[(-15,8,15.8,17,.5),(-10,10,14,18,1),(-5,11,12,18,1),
                  (14,11,13,18,1.6),(20,9,12,16,1.4)])
    loft(m,blue,[(-7,13,8,19,2.8),(-6.25,14,8,19.4,3),(6.9,14,8,19.4,3),(7.7,13,8,19,2)])
    loft(m,blue,[(-6,15.9,9,17.6,1.6),(6.9,15.9,9,17.6,1.6)])
    for s in (-1,1):
        nozzle(p,s*4.4,22.8,10.7,3.9,1)
        if STEP=='outline':
            for y in (-5.5,5.5):
                p.tube([(s*x,y,11-.29*(x-10)) for x in (9,18,20,22,23.3)],
                       [5.3,5.3,5,3.8,1.4],blue,24)
    if STEP=='outline':
        block(d,iron,(0,1,19.6),(11,10,.6))
        finish(m,d,p)
        return
    pods(p,d)
    skirt(d)
    for s in (-1,1):
        p.tube([(s*x,y,5.22) for x,y in [(5,-25),(11,-17),(13,-9),(17,-7),(20,-4),(20,6),(17,9),(12,15),(9,21)]],.25,iron)
        for x,y,z in [(3.3,-24,8.59),(5,-20,11.05),(6,-15,17.12),(6.7,15,17.74),(6.7,19,16.42)]:
            bolt(p,s*x,y,z)
        for y in (15,18.8):
            z=18-(y-14)/3
            p.tube([(s*1,y,z),(s*7.8,y,z)],.13,iron)
        p.tube([(s*7.8,-12,17.68),(s*7.8,-7,18.13)],.13,iron)
    p.tube([(-5.3,-20.1,11),(5.3,-20.1,11)],.21,alloy)
    p.tube([(-4.1,-24.35,8.34),(4.1,-24.35,8.34)],.18,iron)
    # Overlapping salvage plates follow the slope of the nose.
    for side,c in [(-1,alloy),(1,(.203,.194,.18))]:
        def nose(u,v,lift):
            return (side*u,v,8+(v+25)*.6+lift)
        corners=[(.18,-24.7),(3.86,-24.7),(5.49,-20.4),(.18,-20.4)]
        d.add([nose(x,y,.1) for x,y in corners],[(0,1,2,3)],c)
        p.tube([nose(x,y,.14) for x,y in corners+corners[:1]],.14,iron)
        scuff(d,nose,3.25,-23.7,1.63,2.65,52+side,rust,worn)
        scuff(d,nose,1.05,-20.86,2,1.46,57+side,iron,steel)
        def deck(x,y,lift):
            return (side*x,y,18-(y-14)/3+lift)
        scuff(d,deck,6.6,16,1.8,3.9,70+side,rust,alloy)
        scuff(d,deck,3.1,19.3,4.2,2,73+side,iron,chip)
        def rail(x,y,lift):
            return (side*x,y,17.9+lift)
        scuff(d,rail,14.83,4.92,2.4,3.1,76+side,chip,worn)
        scuff(d,rail,15,-3,2.3,3.7,80+side,rust,steel)
    # Front visor, a welded lattice only on the damaged half.
    for z in (11.55,16.55):
        y=z-31.55
        p.tube([(-6.2,y,z),(6.2,y,z)],.25,alloy)
    for x in np.linspace(-6,0,7):
        p.tube([(x,-20.32,11.55),(x,-15.32,16.55)],.115,alloy)
    for i in range(1,5):
        p.tube([(-6,-20.12+i,11.55+i),(0,-20.12+i,11.55+i)],.11,rim)
    for x in (-6,6):
        p.tube([(x,-20,11.5),(x*1.24,-15,16.5)],.31,steel)
    for s in (-1,1):
        block(d,iron,(s*3.6,-25,6.1),(1.55,.3,.8))
        p.tube([(s*4,-25,8),(s*5.5,-20,11)],.13,iron)
        p.tube([(s*6,-15,17),(s*7,-10,18)],.13,alloy)
        plate(d,p,9*s,1,19.42,4,10.5,blue if s<0 else azure)
    plate(d,p,0,-8,18,13,5.5,steel)
    # The team's short apron projects over the cockpit, clear of the visor.
    plate(d,p,0,-8.54,18.95,17.2,6.12,blue)
    p.tube([(-8.5,-9.33,19.24),(8.5,-9.33,19.24)],.15,navy)
    scar(d,-5.8,-11.21,19.25,3.7,1.24,worn)
    scar(d,3.56,-11.17,19.27,2.7,.84,chip)
    for s in (-1,1):
        plate(d,p,s*13.25,1,17.62,4.6,11.4,blue)
    # The transverse band wraps down behind each pod. Keep the nose and
    # the centre of the engine cover bare, with two turnover flanges.
    for s in (-1,1):
        for y0,y1,c in [(-11.67,-7.16,azure),(7.4,12.86,blue)]:
            corners=[(8.47,y0,18.18),(11.15,y0+.34,17.64),(12.33,y0+.71,15.2),
                     (12.12,y1-.31,15.32),(10.9,y1,17.69),(8.47,y1,18.2)]
            pts=[(s*x,y,z) for x,y,z in corners]
            d.add(pts,[(0,1,4,5),(1,2,3,4)],c)
            p.tube(pts[:3],.15,navy)
            p.tube(pts[3:],.14,iron)
            bolt(p,s*9.23,y0+.82,18.09)
            scar(d,s*9.13,y1-.47,18.14,1.5,.64,worn)
    # Bent wing plates hang over the upper edges of the pods.
    for side in (-1,1):
        for a,b,c in [(-7.6,-1.71,azure),(-1.32,3.5,blue),(3.93,8.1,faded if side<0 else azure)]:
            def wing(x,y,lift):
                return (side*x,y,17.87-.53*(x-15)+lift)
            corners=[(14.92,a),(17.8,a),(18.67,a+.54),(18.26,a+1.56),
                     (18.61,b-.91),(17.75,b),(14.92,b)]
            verts=[wing(x,y,.13 if j!=3 else .55) for j,(x,y) in enumerate(corners)]
            d.add(verts,[(0,1,3),(1,2,3),(0,3,6),(6,3,4),(4,5,6)],c)
            p.tube(verts[1:6],.14,iron,7)
            p.tube([verts[0],verts[1]],.16,navy,7)
            bolt(p,*wing(16.29,b-.68,.16))
            scuff(d,wing,17.35,b-.55,2.7,1.48,110+int(a)*side,chip,worn)
        # Cockpit cheek weld and rust trailing from the hinge.
        cheek=[(side*x,y,z) for x,y,z in [(8.4,-18,10.5),(10.78,-12,12.65),
                                             (11.21,-8,13.1),(11.27,-8,7.3),(8.42,-18,7)]]
        d.add(cheek,[(0,1,4),(4,1,3),(1,2,3)],alloy if side>0 else steel)
        p.tube(cheek+[cheek[0]],.14,iron,7)
        p.tube([(side*10.94,-12,12.5),(side*10.91,-12,10.4),(side*10.7,-12,8.4)],
               [.47,.28,.06],rust,7)
    panel=[(-11.65,-6,15.1),(-10.6,-13,15.2),(-6.3,-14,17.76),(-6.5,-6,18.72)]
    d.add(panel,[(0,1,2),(0,2,3)],(.23,.081,.031))
    for x,y,z in panel:
        bolt(p,x,y,z)
    p.tube(panel+[panel[0]],.2,iron)
    # Open machinery bay, neighbouring louvres and a split rear cover.
    block(d,black,(-5,11,18.07),(7,6.6,.3))
    for i in range(3):
        x=-7+2*i
        p.tube([(x,8,18.35),(x,10,18.87),(x+.8,12,18.78),(x+.8,14,18.28)],.42,
               [iron,rust,alloy][i])
    for x in (-8.5,-1.5):
        block(d,steel,(x,11,18.52),(.6,7,1))
    for y in (7.8,14.2):
        block(d,alloy,(-5,y,18.52),(7,.55,1))
    block(d,iron,(5,11,18.15),(7.6,6.5,.37))
    for i in range(5):
        block(d,steel,(5,8.6+i*1.17,18.48),(6.8,.65,.51))
    for s in (-1,1):
        for x in (1,8):
            p.tube([(x*s,14,18.1),(x*s,20,16.1)],.16,iron)
        p.tube([(s*4.4,20,10.7),(s*4.4,23,10.7)],4.12,iron,24)
    scar(d,-4,9,18.98,2.5,1,oil)
    scar(d,6,12,18.76,3.2,1.3,oil)
    # Tied canvas and a tow cable along the outer edges of the bridge.
    p.tube([(12.8,y,18.7) for y in (-4,-3.6,-1,2,3.5,4)],
           [1.35,1.8,1.55,1.7,1.8,1.45],(.128,.083,.032),16)
    for y in (-2.6,2.5):
        p.tube([(12.8,y,18.7),(12.8,y+.62,18.7)],1.78,(.049,.028,.015),16)
    for k in range(2):
        p.tube([(-12.4+1.04*math.cos(t),1+4.6*math.sin(t),18.65+.56*k)
                for t in np.linspace(0,math.tau,25)],.32,(.115,.076,.038),8)
    for y in (-2,4):
        block(d,iron,(-12.4,y,19.35),(2.6,.65,.44))
    finish(m,d,p,True)


def bearing():
    p=Mesh()
    for z,r,c in [(19.1,7.1,navy),(19.65,6.55,iron),(20.1,6,alloy),(20.5,5.4,black)]:
        p.tube([(0,0,z),(0,0,z+.55)],r,c,32)
    weather(p.out('pivot',Matrix.Scale(PX,4),.56,.2))


def bearings(dirs,w,x,y):
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    for j,i in enumerate(dirs):
        f=l.u(l.u(l.tab('MOBD')[2]+832+4*i)+4)
        _,dx,dy=struct.unpack_from('<iii',l.d,l.u(f+24))
        target=Vector((dx/256,dy/256))
        at=ground(j*w+x+target.x,y+target.y+21.05*CE)
        place(bearing,[(math.pi-i*math.pi/8,at)])
        projected=Vector((at.x/PX-j*w-x,-at.y*SE/PX-21.05*CE-y))
        err=(projected-target).length
        print('bearing %2d: %.4f px'%(i,err))
        assert err<1


def launcher():
    m,d,p = Mesh(),Mesh(),Mesh()
    p.tube([(0,0,-5.7),(0,0,-2.4)],5.2,iron,32)
    block(m,navy,(0,4,-2.8),(13,19,2.4))
    for x in (-5.65,0,5.65):
        p.tube([(x,-12.5,0),(x,10,0)],2.78,tube,24)
        for y in (-10.5,4.6):
            p.tube([(x,y,0),(x,y+.55,0)],2.88,iron,24)
            p.tube([(x,y+.12,0),(x,y+.39,0)],2.92,rim,24)
        nozzle(p,x,-12.4,0,2.77,-1)
    for y,length in [(-2,5.9),(11.5,11.8)]:
        # Folded painted collar beyond the chipped edge of the lid.
        loft(m,navy,[(y-length/2-1.05,8.95,-3.7,3.96,1.64),
                     (y-length/2+.21,8.95,-3.7,3.96,1.64)])
        block(d,faded,(0,y-length/2-.64,4),(14.35,.74,.17))
        loft(m,blue,[(y+t*length/2,9,-3.8,4.1,1.65) for t in (-1,1)])
        block(d,azure,(0,y,4.12),(13.9,length-.65,.28))
        scar(d,-4,y-length/2+.55,4.28,2.7,.65,chip)
        scar(d,2.2,y+length/2-.62,4.28,3.1,.77,chip)
        scar(d,4.25,y+length/2-.55,4.28,.85,.5,rim)
        scar(d,-6,y+length/2-1,4.29,1.75,1.22,rust)
        for s in (-1,1):
            for t in (-1,1):
                yy=y+t*(length/2-1)
                p.tube([(s*6,yy,4.1),(s*6,yy,4.5)],.4,alloy)
    block(m,navy,(0,17.6,0),(15,2,5.5))
    for s in (-1,1):
        for z in (-1.4,0,1.4):
            block(d,black,(9*s,13,z),(.32,5,.82))
    # Salvaged lids, stepped flanges and bare metal exposed along the seams.
    for x,y,w,h,c in [(-4.6,11.6,4.3,9.3,faded),(2.25,11.55,8.6,9.6,blue),
                      (-2.4,-2,8.4,4.48,azure),(4.55,-2,4.5,4.48,navy)]:
        plate(d,p,x,y,4.34,w,h,c)
    for s in (-1,1):
        p.tube([(s*7.3,7.2,4.08),(s*7.3,16.8,4.08)],.17,iron)
        for y in (7.7,15.6,-3.7):
            block(d,navy,(s*9,y,-.12),(.45,1.48,4.95))
            p.tube([(s*7.08,y,4.18),(s*9.14,y,2.42),(s*9.14,y,.2)],.32,faded,8)
            block(d,rust,(s*9.24,y,1),(.15,.74,2.1))
    for x,y,w,h in [(-5.8,8,2,2.3),(-1.7,12.8,1.4,3.6),(4.8,16,3.6,1.1),
                    (5.95,9,1.15,2.75),(-4.7,-3.88,3.75,1.1),(2.23,-1.48,1.87,2.3)]:
        scar(d,x,y,4.64,w,h,rust)
        scar(d,x+.19,y-.15,4.67,w*.83,h*.83,worn)
    d.add([(2,6.75,4.65),(6.55,6.75,4.65),(6.4,8.42,4.88),
           (5.6,7.82,4.93),(5.25,8.1,4.87),(3.9,7.55,4.7),(2,7.76,4.62)],
          [(0,1,3,5,6),(1,2,3),(3,4,5)],steel)
    # Repaired rear lid with a sun-faded blue insert and a torn leading lip.
    plate(d,p,2.23,13.84,4.66,8.12,4.25,(.016,.079,.288))
    def lid(x,y,lift):
        return (x,y,4.94+lift)
    def strap(x,y,lift):
        return (x,y,4.63+lift)
    for x,y,w,h,seed in [(-1.03,14.1,2.4,3.85,3),(4.96,15.63,3.45,1.59,5),
                         (2.8,12.08,2.4,1.21,6)]:
        scuff(d,lid,x,y,w*.89,h*.88,seed,chip,worn)
    for x,y,w,h,seed in [(-5.66,15.3,2.74,2.76,4),(-3.18,9,1.73,4.05,8),
                         (.83,-3.31,3.6,2.32,9),(5.95,-1.2,2.0,2.51,11),
                         (-6.06,-1.32,2.02,2.9,12),(5.86,10.22,2.1,2.21,14)]:
        scuff(d,strap,x,y,w*.84,h*.86,seed,rust,worn)
    for side in (-1,1):
        def flank(y,z,lift):
            return (side*(9+lift),y,z)
        scuff(d,flank,8.66,.06,2.32,4.01,60+side,rust,alloy)
        scuff(d,flank,-2.89,1,2.8,2.6,63+side,chip,worn)
    for side in (-1,1):
        # Broken outer rail on the chamfer of the launcher.
        for a,b,c in [(-4.61,.64,azure),(6,11.2,blue),(11.64,17.13,azure)]:
            def slope(u,v,lift):
                return (side*u,v,11.45-u+lift)
            verts=[slope(x,y,z) for x,y,z in [(7.32,a,.25),(9.08,a,.29),(9.14,b-1,.32),
                    (8.55,b-.82,.65),(8.94,b,.38),(7.32,b,.24)]]
            d.add(verts,[(0,1,2,3),(3,4,5),(0,3,5)],c)
            p.tube(verts[1:5],.13,alloy)
            scuff(d,slope,8.22,a+.74,1.59,2.2,123+int(a)+side,rust,worn)
    for z in (-1,1):
        block(d,black,(0,18.6,z),(8,.28,.94))
    for x in (-7,7):
        block(d,navy,(x,11,4.16),(.35,7,.22))
    finish(m,d,p)


def draw(part, dirs, preview):
    sc=reset()
    _,(w,h),(x,y)=PARTS[part]
    place(hull if part=='hull' else launcher,
          [(math.pi-i*math.pi/8,ground(j*w+x,y+(2 if part=='hull' else 3.15))) for j,i in enumerate(dirs)])
    if part=='hull' and STEP!='outline':
        bearings(dirs,w,x,y)
    width=w*len(dirs)
    if part=='hull':
        a,b=width*PX+20,h*PX/SE+20
        mesh_object('floor',[(-20,-b,0),(a,-b,0),(a,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,width,h,4)
    render(sc,NAME+'_'+('preview_' if preview else '')+part+'.png',5 if preview else 24,transparent=True)


if STEP=='outline':
    dirs=[0,4,8,6,12]
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    sheet=np.full((2,288,1600,3),194.,float)
    for row,(part,(table,(w,h),(ax,ay))) in enumerate(PARTS.items()):
        draw(part,dirs,True)
        renderdata=load(os.path.join(OUT,NAME+'_preview_'+part+'.png'),1,1)
        for j,i in enumerate(dirs):
            f=level.u(level.u(level.tab('MOBD')[2]+table+4*i)+4)
            ox,oy=struct.unpack_from('<ii',level.d,f)
            W,H,px,*_=level.sprite(level.u(f+12))
            index=np.frombuffer(px,'u1').reshape(H,W).repeat(4,0).repeat(4,1)
            x,y=320*j+144,160
            dst=sheet[row,y-oy*4:y+(H-oy)*4,x-ox*4:x+(W-ox)*4]
            dst[index>0]=pal[index[index>0]]
            data=renderdata[:,j*w*4:(j+1)*w*4].astype(float)
            dst=sheet[row,y-ay*4:y+(h-ay)*4,x-ax*4:x+(w-ax)*4]
            hit=data[:,:,3]>215
            dst[hit]=.5*dst[hit]+.5*data[:,:,2::-1][hit]
    K.png(str(DESIGN/'outline.png'),1600,576,sheet.astype('u1').tobytes())
elif STEP=='preview':
    for part in PARTS:
        draw(part,[0,4,6,8],True)
elif STEP in PARTS:
    draw(STEP,range(16),False)
elif STEP in ('pack','full'):
    if STEP=='full':
        for part in PARTS:
            draw(part,range(16),False)
    pack=Pack()
    for part,(table,cell,anchor) in PARTS.items():
        sheet=load(os.path.join(OUT,NAME+'_'+part+'.png'),vivid=1.05,contrast=1.13)
        for i in range(16):
            pack.add(part,2,table+4*i,i,0,sheet,i,0,cell,anchor)
    pack.save(NAME)


def check():
    data = (Path(K.R)/'bin/HD'/f'{NAME}.hds').read_bytes()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,32)
    entries={}
    for i in range(count):
        v,w,h,m,*entry=struct.unpack_from('<4I4iI',data,20+i*36)
        entries[v,w,h,m]=entry
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=level.tab('MOBD')[2]
    canvas=np.full((1560,1584,3),(200,164,116),np.uint8)
    prefix=Path(K.R)/'art/prototype/out'/NAME
    old=(prefix.parent/'queue'/(NAME+'-v3.hds')).read_bytes()
    prev={}
    for i in range(count):
        v,w,h,m,*entry=struct.unpack_from('<4I4iI',old,20+i*36)
        prev[v,w,h,m]=entry
    assert set(prev)==set(entries)
    before=np.full_like(canvas,(200,164,116))
    masks=[]
    used=set()
    coverage=[]
    # The last two cells test independent turret headings on the single-frame hull.
    for i in range(18):
        cx,cy=528*(i%3)+119,260*(i//3)+154
        tx=ty=0
        opaque=np.zeros((260,264),bool)
        team_mask=np.zeros_like(opaque)
        for table,direction in [(832,i%16),(704,i if i<16 else (4,11)[i-16])]:
            a=level.u(base+table+direction*4)
            assert a+4 in level.ptr and a+8 not in level.ptr
            f=level.u(a+4)
            ox,oy=struct.unpack_from('<ii',level.d,f)
            im=level.u(f+12)
            w,h,px,flags,_=level.sprite(im)
            x,y=cx+4*(tx-ox),cy+4*(ty-oy)
            index=np.frombuffer(px,'u1').reshape(h,w).repeat(4,0).repeat(4,1)
            canvas[y:y+4*h,x:x+4*w][index!=0]=pal[index[index!=0]]
            key=(K.raw_hash(level,im)[2],w,h,flags&1)
            used.add(key)
            dx,dy,W,H,o=entries[key]
            pixels=np.frombuffer(data,'u1',W*H*4,o).reshape(H,W,4).astype(float)
            mask=np.frombuffer(data,'u1',W*H,o+W*H*4).reshape(H,W)
            masks.append(np.sum((mask>128)&(pixels[:,:,3]>128))/np.sum(pixels[:,:,3]>128))
            bx,by,bw,bh,bo=prev[key]
            q=np.frombuffer(old,'u1',bw*bh*4,bo).reshape(bh,bw,4).astype(float)
            left,top=x+264+bx,y+by
            dst=before[top:top+bh,left:left+bw]
            dst[:]=np.minimum(255,q[:,:,2::-1]+dst*(1-q[:,:,3:]/255))
            x+=264+dx
            y+=dy
            r,c=y-cy+154,x-cx-264+119
            region=np.s_[r:r+H,c:c+W]
            solid=pixels[:,:,3]>242
            opaque[region] |= solid
            team_mask[region][solid]=mask[solid]>128
            dst=canvas[y:y+H,x:x+W]
            dst[:]=np.minimum(255,pixels[:,:,2::-1]+dst*(1-pixels[:,:,3:]/255))
            if table==832:
                kind,tx,ty=struct.unpack_from('<iii',level.d,level.u(f+24))
                assert kind==0
                tx,ty=tx//256,ty//256
        coverage.append(team_mask.sum()/opaque.sum())
    print('Combined coverage (%)',np.round(np.array(coverage)*100,1))
    assert len(used)==count and min(masks)>.1
    print(count,'records, team coverage',min(masks),max(masks))
    K.png(K.R+'art/prototype/out/'+NAME+'_check.png',1584,1560,canvas.tobytes())


    def crop(a,i,offset=264):
        x,y=528*(i%3)+119+offset-116,260*(i//3)+6
        return a[y:y+240,x:x+240]
    def small(a,i,offset=264):
        return crop(a,i,offset).reshape(120,2,120,2,3).mean((1,3)).astype('u1')
    dirs=[0,4,6,8]
    proof=montage([crop(canvas,i) for i in dirs],'proof')
    for j,i in enumerate(dirs):
        proof[535:655,80+j*160:200+j*160]=small(before,i)
        proof[677:797,80+j*160:200+j*160]=small(canvas,i)
    strip=np.vstack([np.hstack([small(a,i,k) for i in range(0,16,2)])
                     for a,k in [(canvas,0),(before,264),(canvas,264)]])
    full=np.full((1340,1720,3),(202,166,119),'u1')
    full[:960]=proof
    full[970:1330,380:1340]=strip
    K.png(str(prefix)+'_wasteland.png',1720,1340,full.tobytes())
    for name in ('check','wasteland'):
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',
                        str(prefix)+'_'+name+'.png','--out',str(DESIGN/(name+'.jpg'))],
                       check=True,stdout=subprocess.DEVNULL)



def montage(tiles, name):
    # Four headings enlarged and at map scale, with the approved concept.
    prefix=Path(K.R)/'art/prototype/out'/NAME
    bmp=str(prefix)+'_goal.bmp'
    subprocess.run(['sips','-s','format','bmp','-Z','760',str(DESIGN/'gameview.png'),'--out',bmp],
                   check=True,stdout=subprocess.DEVNULL)
    ref=np.fromfile(bmp,'u1',offset=54).reshape(506,760,3)[:,:,::-1]
    a=np.full((960,1720,3),(202,166,119),'u1')
    a[:506,:760]=ref
    for j,t in enumerate(tiles):
        y,x=480*(j//2),760+480*(j%2)
        a[y:y+480,x:x+480]=t.repeat(2,0).repeat(2,1)
        a[535:655,80+j*160:200+j*160]=t.reshape(120,2,120,2,3).mean((1,3))
    K.png(str(prefix)+'_'+name+'.png',1720,960,a.tobytes())
    return a


if STEP=='preview':
    tiles=np.full((4,240,240,3),(202,166,119),'u1')
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    for part,(table,(w,h),(ax,ay)) in PARTS.items():
        data=load(os.path.join(OUT,NAME+'_preview_'+part+'.png'),1.05,1.13)
        pix=data[data[:,:,3]>242]
        print(part,len(pix),'tone',pix[:,2::-1].mean(0) @ np.array([.299,.587,.114])/255,
              'mask',np.mean(pix[:,4]>128),'blue',pix[pix[:,4]>128,2::-1].mean(0))
        for j,i in enumerate([0,4,6,8]):
            f=l.u(l.u(l.tab('MOBD')[2]+832+4*i)+4)
            _,x,y=struct.unpack_from('<iii',l.d,l.u(f+24))
            x,y=(x//256,y//256) if table==704 else (0,0)
            x,y=116+4*(x-ax),148+4*(y-ay)
            canvas=np.zeros((480,480,4),'u1')
            canvas[100+y:100+y+h*4,100+x:100+x+w*4]=data[:,j*w*4:(j+1)*w*4,:4]
            t=canvas[100:340,100:340]
            tiles[j]=np.minimum(255,t[:,:,2::-1]+tiles[j]*(1-t[:,:,3:]/255))
    montage(tiles,'comparison')

if STEP=='check':
    check()
