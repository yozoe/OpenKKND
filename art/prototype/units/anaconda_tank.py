"""Anaconda Tank. Run reference/check in Python with numpy and preview/finish in Blender. Finish renders the hull and carries over the installed turret."""
import sys, os, struct, math
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'anaconda_tank'
DESIGN = Path(K.R)/'art/design'/NAME
PACK = Path(K.R)/'bin/HD'/f'{NAME}.hds'
STEP = sys.argv[-1]
MOBD = 77
IDLE, MOVE, GUN = 1088, 1216, 960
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
    K.png(str(DESIGN/'original.png'),2176,1920,canvas.repeat(4,0).repeat(4,1).tobytes())

if STEP=='reference':
    reference()
    sys.exit()

if STEP != 'check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

# Sheet landmarks in game pixels. The bearing sits six pixels aft of the origin.
blue=(.010,.078,.29)
edge=(.016,.102,.35)
navy=(.014,.055,.195)
black=(.055,.048,.04)
iron=(.185,.174,.152)
steel=(.22,.20,.19)
gunmetal=(.098,.091,.083)
rust=(.205,.068,.023)
dust=(.164,.132,.097)
oil=(.024,.019,.016)
chip=(.074,.071,.066)
cyan=(.06,.68,1.)

def plate(m,x,y,w,h,z,top,c,cut=1,slope=0):
    v=[]
    for a,b,t in [(w/2,h/2,z),(w/2-slope,h/2-slope,top)]:
        k=min(cut,a*.8,b*.8)
        v.extend((x+i,y+j,t) for i,j in [(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),
                                         (a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)])
    m.add(v,grid_faces(2,8),c)

def pin(m,x,y,z,r=.29,c=steel):
    m.tube([(x,y,z-.1),(x,y,z+.14)],r,c,8)

def finish(m,name,bevel):
    rough=.59 if name in ('cannon','armor') else .72
    ob=m.out(name,Matrix.Scale(PX,4),rough,.22,False,bevel*PX)
    if name in ('armor','cannon','salvage'):
        enamel(ob,m,name)

def enamel(ob,m,name):
    """Bake sheet pigment, scuffs and exposed edges in the plane of each armour face."""
    me=ob.data
    mat=me.materials[0].copy()
    me.materials.append(mat)
    uv=me.uv_layers.new()
    verts=np.concatenate(m.v)
    colors=np.concatenate(m.c)
    # The bent skirts already carry a continuous projection. Leave their small quads alone.
    size=2048
    atlas=np.ones((size,size,4),np.float32)
    left=bottom=row=0
    for i,face in enumerate(m.f):
        ids=list(face)
        c=colors[ids].mean(0)
        if c[2]<.12 or c[2]<c[0]*3: continue
        q=verts[ids]
        normal=np.cross(q[1]-q[0],q[-1]-q[0])
        if np.linalg.norm(normal)<.6: continue
        normal/=np.linalg.norm(normal)
        u=q[1]-q[0]
        u/=np.linalg.norm(u)
        xy=q@np.stack([u,np.cross(normal,u)],1)
        xy-=xy.min(0)
        w,h=np.ceil(xy.max(0)*6).astype(int)+8
        if left+w>size: left=0; bottom+=row; row=0
        assert bottom+h<=size
        poly=me.polygons[i]
        poly.material_index=1
        for j,t in zip(poly.loop_indices,xy):
            uv.data[j].uv=(t*6+[left+4,bottom+4])/size
        y,x=(np.indices((h,w))+.5-4)/6
        dist=np.full_like(x,100.)
        for a,b in zip(xy,np.roll(xy,1,0)):
            dx,dy=b-a
            dist=np.minimum(dist,((x-a[0])*dy-(y-a[1])*dx)/max(.001,np.hypot(dx,dy)))
        # Sample the worn roof seen in plan. Mirror at the patch edges on longer plates.
        def mirror(z): return np.abs((z%2)-1)
        patch=sheet[606+(82*mirror(y*.083+i*.31)).astype(int),
                    960+(90*mirror(x*.079+i*.71)).astype(int)]
        r,g,b=patch.transpose(2,0,1)
        # Keep the oxides and diagonal scoring visible after downsampling.
        value=np.clip(1+(b-r-.15)*2.6,.62,1.3)      # faded and stained, without a pattern of cracks
        scars=np.clip(1.3-np.abs(y-.34*x-1.3-.08*np.sin(4*x))*5,0,1)
        value*=1-.3*scars
        base=c*np.array([.773,.512,.514])*(1.05 if abs(normal[2])>.65 else .68)
        # Dust and old rain marks in the lower corners.
        value*=.72+.28*np.clip(dist/1.6,0,1)
        paint=(1.55*value)[...,None]*base
        paint+=np.array([.0004,.002,.017])
        # Brown steel at high-contact edges, with a broken lip of brighter metal.
        oxide=np.clip((r-g+.08)*7,0,1)
        metal=np.array([.116,.091,.063])+oxide[...,None]*[.105,-.01,-.034]
        width=-.02+.19*oxide+.19*np.sin(2*x+y+i)+.12*np.cos(3*y-2*x)
        primer=np.clip((width+.10-dist)*6,0,1)
        paint+=primer[...,None]*(np.array([.003,.021,.123])-paint)
        bare=np.clip((width-dist)*8,0,1)*(oxide>.4)
        metal*=np.clip(1.35-dist,.5,1.6)[...,None]
        atlas[bottom:bottom+h,left:left+w,:3]=paint+(metal-paint)*bare[...,None]
        left+=w; row=max(row,h)
    nt=mat.node_tree
    tex=nt.nodes.new('ShaderNodeTexImage')
    im=bpy.data.images.new(name+' enamel',size,size,float_buffer=True)
    im.colorspace_settings.name='Non-Color'
    im.pixels.foreach_set(atlas.ravel())
    im.update()
    tex.image=im
    tex.interpolation="Closest"
    blend=next(n for n in nt.nodes if n.type=='VECT_MATH')
    nt.links.new(tex.outputs[0],blend.inputs[0])
    bump=nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.34
    bump.inputs['Distance'].default_value=.026
    nt.links.new(tex.outputs[0],bump.inputs['Height'])
    bsdf=nt.nodes['Principled BSDF']
    bsdf.inputs['Roughness'].default_value=.77
    bsdf.inputs['Specular IOR Level'].default_value=.19
    nt.links.new(bump.outputs[0],bsdf.inputs['Normal'])


def fleck(m,center,u,v,color,seed):
    """Jagged patch on a panel, with half axes u and v in model space."""
    rng=np.random.default_rng(seed)
    a=np.arange(14)*math.pi/7
    r=rng.uniform(.48,1.18,(14,1))
    points=center+r*(np.outer(np.cos(a),u)+np.outer(np.sin(a),v))
    m.add(points,[tuple(range(14))],color)

def hull_wear(m):
    for s in (-1,1):
        # Abrasion on the outer edges of the blue side covers and around bolts.
        for i,y in enumerate((-8,0,8)):
            k=10+i+3*s
            fleck(m,(s*11.82,y+.5*s,12.48),(.36,0,0),(0,1.6,0),chip,k)
            fleck(m,(s*11.64,y+.8*s,12.5),(.21,0,0),(0,.78,0),steel,k+12)
            fleck(m,(s*11,y-2.2*s,12.48),(.58,0,0),(0,.53,0),rust,k+16)
            fleck(m,(s*10,y+2.68,12.48),(1.24,0,0),(0,.32,0),chip,k+20)
        # Sloping nose, along the seam between the top and chamfer.
        for i,(y,x,z,slope) in enumerate([(-18.5,7,10.1,.36),(-13.5,8.5,11.8,.32)]):
            fleck(m,(s*(x-.39),y, z+.035),(.42,0,0),(.2*s,1.34,1.34*slope),chip,40+i+s)
PROW=[(-24,8),(-21,9.2),(-16,11),(-11,12.6),(-5,13.3),(1,13.5)]      # height of the front deck along the hull

def deck(y): return float(np.interp(y,*zip(*PROW)))

def strip(m,stations,lift,c,inset=.22):
    """A plate that lies on the sloping front deck: (y, left, right) at its corners."""
    ys=sorted({q[0] for q in stations}|{y for y,_ in PROW if stations[0][0]<y<stations[-1][0]})
    v=[]
    for i,y in enumerate(ys):
        a,b=(np.interp(y,[q[0] for q in stations],[q[k] for q in stations]) for k in (1,2))
        z,e=deck(y),inset*((i==0)-(i==len(ys)-1))      # the upper edge is cut back all round
        v.extend([(a,y,z-.6),(a+inset,y+e,z+lift),(b-inset,y+e,z+lift),(b,y,z-.6)])
    m.add(v,grid_faces(len(ys),4),c)

def front_deck(m,wear):
    """The front deck as on the sheet: armour in separate plates, a hatch, louvres and the grilles in the nose."""
    lit,mid=tuple(1.22*q for q in blue),tuple(.86*q for q in blue)
    strip(m,[(-18.9,-4.4,4.4),(-15,-5.1,5.1),(-1,-5.3,5.3)],.06,black,.02)      # dark joints between the plates
    strip(m,[(-18.5,-3.5,3.5),(-12.4,-4.3,4.3)],.5,lit)
    strip(m,[(-11.9,-4.35,4.35),(-2.4,-4.5,4.5)],.42,mid)
    for s in (-1,1):
        def side(stations,lift,c): strip(m,[(y,*sorted((s*a,s*b))) for y,a,b in stations],lift,c)
        side([(-19.7,4.75,5.9),(-15.7,5.35,7.9),(-12.6,5.45,8.6)],.62,blue)
        side([(-12.1,5.5,8.65),(-3.2,5.6,8.8)],.78,lit)
        # louvres in the side plates
        side([(-9.6,6.1,8.2),(-5.6,6.1,8.2)],.86,black)
        for y in (-9.2,-8.2,-7.2,-6.2): side([(y,6.15,8.15),(y+.42,6.15,8.15)],1.16,navy)
        # grilles in the nose
        side([(-22.9,.55,3.7),(-20.2,.55,4.5)],.2,black)
        for y in (-22.5,-21.7,-20.9): side([(y,.7,3.7),(y+.3,.7,3.9)],.42,iron)
        for x,y,h in [(5.75,-17.4,.62),(7.6,-13.3,.62),(6.1,-11.5,.78),(8.2,-11.5,.78),(6.1,-3.9,.78),(8.2,-3.9,.78),(2.8,-17.7,.5),(3.6,-13.2,.5)]:
            pin(m,s*x,y,deck(y)+h,.27,navy)
        # towing eye
        m.tube([(s*4.9,-23.1,8),(s*4.9,-24.3,8.3),(s*4.9,-24.3,7.2),(s*4.9,-23.1,6.9)],.34,iron,8)
        for i,(x,y,u,v,h,c) in enumerate([(8.5,-10.6,.2,1.2,.83,chip),(5.8,-5.2,.2,.8,.83,rust),(7.4,-14.8,.24,.9,.67,chip),(3.2,-14.6,.26,1,.55,chip),(3.9,-3.1,.7,.24,.47,rust),(1.9,-18.1,.9,.2,.55,steel)]):
            t=(deck(y+.1)-deck(y-.1))/.2
            fleck(wear,(s*x,y+.5*s,deck(y+.5*s)+h),(u,0,0),(0,v,v*t),c,160+7*i+s)
        for k,(x,y) in enumerate([(6.25,-14.2),(3,-15.6),(3.7,-10.7),(7.6,-4.05)]):
            height=(.70,.57,.54,.88)[k]
            t=deck(y+.5)-deck(y-.5)
            fleck(wear,(s*x,y,deck(y)+height),(.26,.04,0),(.54*s,1.12,t*1.12),
                  (.139,.082,.046) if k%2 else chip,961+4*k+s)
    # hatch of the driver
    y=-7.6; z=deck(y)
    t=(deck(y+1)-deck(y-1))/2
    ring=lambda r,h: [(r*math.cos(a),y+r*math.sin(a),z+h+t*r*math.sin(a)) for a in np.arange(24)*math.pi/12]
    for r0,h0,r1,h1,c in ((3.1,.2,2.95,.8,black),(2.75,.6,2.55,1.15,iron),(2.2,1,1.95,1.38,lit)):
        m.add(ring(r0,h0)+ring(r1,h1),grid_faces(2,24),c)
    m.box((-1.1,y-.25,z+1.3),(1.1,y+.25,z+1.75),steel)
    for k in range(6): a=k*math.pi/3+.5; pin(m,2.62*math.cos(a),y+2.62*math.sin(a),z+.95+t*2.6*math.sin(a),.2,steel)

def running_gear(m,pads,s,frame):
    # The five tyres touch both straight runs. Positive travel on the
    # ground goes aft, so the wheel faces turn about local +X.
    pitch=5.24
    radius=2.29
    z=radius+.78
    path_r=radius+.39
    span=4*pitch
    mid=1.6
    step=(2*span+2*math.pi*path_r)/32
    travel=frame*step/2
    rim=(.39,.33,.255)
    tyre=(.026,.022,.018)
    hub=(.225,.161,.104)
    m.box((min(12*s,16.75*s),mid-span/2,1.2),(max(12*s,16.75*s),mid+span/2,5.3),tyre)
    for i in range(5):
        y=mid+(i-2)*pitch
        def disc(r,a,b,c):
            m.tube([(s*a,y,z),(s*b,y,z)],r,c,32)
        disc(radius,16.8,19.98,tyre)
        disc(2.04,19.96,20.24,(.445,.391,.321))
        disc(1.56,20.23,20.29,tyre if i%2==0 else (.258,.218,.171))
        for k in range(6):
            a=math.tau*k/6+travel/radius+.17*i
            def pos(x,r):
                return (s*x,y+r*math.cos(a),z+r*math.sin(a))
            if i%2==0:
                m.tube([pos(20.3,.55),pos(20.3,1.7)],.254,iron,8)
            else:
                m.tube([pos(20.28,1.33),pos(20.42,1.33)],.21,chip if k else rust,8)
        disc(.81,20.26,20.48,hub if i%2==0 else iron)
        disc(.43,20.47,20.65,rim if i%2==0 else gunmetal)
    # Wrap individual shoes along the two semicircles and straight runs.
    for j in range(32):
        t=j*step+travel
        half=span+math.pi*path_r
        sign=1 if t<half else -1
        t%=half
        a=max(0,t-span)/path_r
        normal=np.array([0,math.sin(a),math.cos(a)])*sign
        tangent=np.array([0,math.cos(a),-math.sin(a)])*sign
        center=np.array([0,mid+sign*(min(t,span)-span/2),z])+path_r*normal
        def shoe(x0,x1,width,lo,hi,c):
            v=[center+(x,0,0)+tangent*u+normal*v
               for x in sorted((s*x0,s*x1)) for u in (-width,width) for v in (lo,hi)]
            pads.add(v,((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)),c)
        shoe(13.57,19.78,step*.51,-.37,-.12,black)
        shoe(13.57,20.03,.745,-.27,.25,[(.224,.187,.149),(.149,.128,.109),(.266,.22,.17)][j%3])
        shoe(13.57,20.09,.245,.24,.39,(.304,.268,.222) if j%4 else dust)
        if j%3:
            fleck(pads,center+(s*18.73,0,0)+.55*tangent+.27*normal,
                  (1.07,0,0),.31*tangent,(.129,.078,.039),512+j)

def hull(frame):
    # Sun-bleached grit sits in the shoe grooves and on the exposed wheel rims.
    dust=(.245,.197,.146)
    iron=(.228,.208,.182)
    black=(.085,.074,.064)
    m,lugs,wear=Mesh(),Mesh(),Mesh()
    hull_wear(wear)
    m_deck=Mesh()
    front_deck(m_deck,wear)
    plate(m,0,1,27,40,2,8,black,5)
    plate(m,0,.5,24,44,4,10,navy,5)
    # Sloping prow traced from the plan and side elevations.
    for start,end in [(0,3),(3,4),(4,5)]:
        v=[]
        for y,w,z in [(-24,6,8),(-21,9,9.2),(-16,11,11),(-11,12,12.6),
                      (-5,12,13.3),(1,11,13.5)][start:end+1]:
            v.extend((x,y,h) for x,h in [(-w,5),(-w,z-2),(-w+3,z),(w-3,z),(w,z-2),(w,5)])
        m.add(v,grid_faces(end-start+1,6),blue)
    m.f+=[tuple(i+m.n for i in q) for q in m_deck.f]; m.v+=m_deck.v; m.c+=m_deck.c; m.n+=m_deck.n
    running=Mesh()
    for s in (-1,1):
        x=s*2.6
        m.box((x-2,-24.12,5.5),(x+2,-23.9,7.65),black)
        for z in (6,6.7,7.4):
            m.box((x-1.8,-24.2,z),(x+1.8,-24,z+.14),iron)
        running_gear(running,lugs,s,frame)
        for y,h in [(-8,8),(0,7.5),(8,8)]:
            plate(m,s*10,y,5.8,h,7,12,blue if y else navy,1,.65)
            plate(m,s*10,y,4.3,h-1.5,12,12.45,edge,.8)
            for k in (-1,1): pin(m,s*11,y+k*2.3,12.45,.23,navy)
        plate(m,s*10,8,2.8,3.6,12.45,12.6,iron,.2)
        for y in (7,8,9): plate(m,s*10,y,2.6,.35,12.6,12.8,navy)
    # Recessed steel cheeks below the swept radius of the turret.
    for side in (-1,1):
        x=side*10.54
        plate(m,x,4,2.05,9.3,12.45,13.37,(.198,.186,.165),.48)
        for y in (.5,4,7.5):
            pin(m,x+side*.59,y,13.44,.44,(.29,.264,.222))
    plate(m,0,6,18,18,8,12.5,blue,3)
    plate(m,0,17,23,12,4,11,navy,2)
    plate(m,0,17,23,12,10.7,12,blue,2)
    for s in (-1,1):
        plate(m,s*4.26,16.7,8.18,4.32,12,12.35,edge if s>0 else blue,.62)
        for x in (1.1,7.4):
            pin(m,s*x,17.94,12.41,.32,iron)
            fleck(wear,(s*x,17.32,12.42),(.25,0,0),(.18,.87,0),rust,501+int(x)+s)
    body_marks=len(wear.v)
    m.box((-5,22.9,5),(5,23.1,10),black)
    for z in range(6,10): m.box((-5,23,z),(5,23.4,z+.4),blue)
    for side in (-1,1):
        for i in range(13):
            y=-17.7+i*.42
            m.tube([(side*3.76,y,deck(y)+.38),(side*4.25,y+.18,deck(y)+.4)],.17,iron,6)
    # A flat hull like the original: its bearing has to be where the game puts the turret.
    for v in m.v+wear.v[:body_marks]:
        v[:,2]=np.where(v[:,2]>5,5+(v[:,2]-5)*.65,v[:,2])
    # Move only the hull paint with the sprung body.
    if frame:
        for v in m.v+wear.v[:body_marks]:
            v[:,2]+=1/CE
    salvaged=Mesh()
    skirts(salvaged)
    start=len(salvaged.v)
    cargo(salvaged)
    # Swept volumes in local coordinates, including original rounding of the pivot.
    for cx,cy in centres:
        for section in salvaged.v[start:]:
            lo,hi=section.min(0),section.max(0)
            delta=np.maximum(0,np.maximum(lo[:2]-(cx,cy),(cx,cy)-hi[:2]))
            assert hi[2]<RING+AXIS-4.37*BORE, (lo,hi)
            assert hi[2]<RING or np.linalg.norm(delta)>11.32, (cx,cy,lo,hi)

    if frame:
        for v in salvaged.v: v[:,2]+=1/CE
    finish(salvaged,'salvage',.075)
    finish(wear,'wear',0)
    finish(running,'suspension',.12)
    finish(m,'armor',.17)
    finish(lugs,'shoes',.13)


def textile(m,x,y,z,length,r,colour,straps):
    # Pinched ends, creased cloth and raised belts.
    for i in range(13):
        u=i/12
        if i==0: points=[]; colours=[]
        for j in range(20):
            a=j*math.pi/10
            k=r*(.66+.34*math.sin(math.pi*u)**.45)*(.97+.055*math.sin(3*a+17*u))
            points.append((x+length*(u-.5),y+k*math.cos(a),z+.86*k*math.sin(a)))
            colours.append(np.array(colour)*(.76+.25*math.sin(4*a+11*u)+.13*math.cos(27*u)))
    m.add(points,grid_faces(13,20),colours)
    for dx in straps:
        for w,t,c in [(.5,r+.06,(.11,.047,.021)),(.32,r+.1,(.22,.092,.038))]:
            m.tube([(x+dx-w,y,z),(x+dx+w,y,z)],t,c,20)
            m.v[-1][:,2]=z+.87*(m.v[-1][:,2]-z)
        m.box((x+dx-.37,y-.36,z+.87*r),(x+dx+.37,y+.36,z+.87*r+.17),steel)

def skirts(m):
    # Sample the chipped plate faces in the side elevation. Each panel
    # has its own bent hem, thickness, hinge line and missing paint.
    for s in (-1,1):
        for i,(a,b,reach,low) in enumerate([(-13,-6,17.65,9.9),(-7,-1,18.2,9.9),
                                            (-2,6,18.4,9.65),(5,12,18.1,9.85),(11,17,17.7,9.45)]):
            a+=.55*s
            high=11.3+.23*(i%2)
            base=[blue,(.052,.142,.337),blue,(.013,.052,.164),blue][i]
            def surface(u,v):
                bend=max(0,v-.73)
                return np.array([s*(11.5+(reach-11.5)*v+bend*2),
                                 a+(b-a)*u-v*(.75+.22*s),
                                 high+(low-high)*v+.35*u+(.38 if i%2 else -.24)*u*v-bend*(1.6+1.1*math.sin(17*u+i)+.7*math.sin(31*u))])
            pts=[]; cols=[];faces=[]
            for j in range(17):
                for k in range(17):
                    u,v=k/16,j/16
                    q=surface(u,v)
                    rgb=sheet[round(779+52*v),round(489-14.5*q[1])]
                    paint=np.array(base)*[.78,.522,.485]*1.5*np.clip(1+3.2*(rgb[2]-rgb[0]-.15),.6,1.35)
                    # Dark remnants of the earlier coat between high spots on the skirts.
                    scuff=sheet[772+int(48*u),357+int(91*v)+13*i,2]
                    if scuff<.24: paint*=.62
                    paint+=[.001,.004,.026]
                    if rgb[0]>.88*rgb[2]: paint=.91*paint+.09*np.array(chip)
                    if i==(4 if s>0 else 1):
                        oxide=np.clip(.43+.33*math.sin(11*u+5*v)+.3*math.cos(13*v-3*u),0,1)
                        if u>.33+.095*math.sin(v*17) and v>.25+.095*math.cos(u*13):
                            paint=(1-oxide)*np.array(iron)+oxide*np.array((.262,.134,.078))
                    pts.append(q);cols.append(paint)
                    n=len(pts)-1
                    if j*k: faces.append((n-18,n-17,n,n-1))
            m.add(pts,faces,cols)
            for line in [pts[:17],pts[-17:],pts[::17],pts[16::17]]:
                m.add(list(line)+[q-(0,0,.43) for q in line],
                      [(j,j+1,j+18,j+17) for j in range(16)],(.011,.047,.16))
            for u,v in ((.16,.17),(.84,.84)):
                x,y,z=surface(u,v)
                pin(m,x,y,z,.36,steel)
            for k in range(5):
                u,v=[(.19,.21),(.85,.88),(.53,.95),(.045,.47),(.71,.43)][k]
                q=surface(u,v)
                fleck(m,q+(0,0,.07),surface(u+.06,v)-q,surface(u,v+.15)-q,
                      [rust,chip,(.006,.023,.092),steel,(.008,.035,.129)][k],220+i*8+k+s)
        # Triangular armour cheeks join the track guards to the prow.
        a=[(s*5.7,-23,7.84),(s*8.6,-12,10.5),(s*17.4,-12.8,9.67),(s*14,-16,9.1)]
        m.add([(x,y,z-2.4) for x,y,z in a]+a,grid_faces(2,4),blue)
    # Ragged piece of unpainted armour hanging ahead of the right track.
    hem=[5.5,3,5.4,1.5,4,6,4.8,3.5,1.9,5,4]
    for j,h in enumerate(hem):
        x=-6.2-j*1.04
        y=-23.6+j*.87
        z=7.9+j*.21
        if not j: v=[]
        v.extend([(x,y,z),(x-.24,y-.4,z-.4),(x-.4,y-.32+.2*math.sin(j),h),(x,y,h+.15)])
        if j in (1,5,9): m.tube([(x,y,z-.62),(x-.65,y-.62,z-.62)],.34,dust,8)
    # Old primer survives above the torn edge.
    m.add(v,grid_faces(len(hem),4),np.tile([navy,(.013,.044,.158),iron,iron],(len(hem),1)))

def cargo(m):
    for i in range(3):
        textile(m,8.9+.65*i,-18.7+2.81*i,9.34+.74*i,7.2,1.62,(.48,.313,.153),[.74] if i else [])
    textile(m,1.1,22.65,11.44,14.3,2.12,(.267,.207,.118),[-3.3,3.6])
    for i,(x,y,r,h) in enumerate([(-9,20.6,1.44,13.02),(-9.55,17.54,.93,12.3)]):
        fleck(m,(x,y,9.59),(1.94,0,0),(0,1.68,0),oil,301+i)
        m.tube([(x,y,9.4),(x,y,10.5)],r+.25,iron)
        end=(x-1.22,y+.55,h)
        m.tube([(x,y,10),(x,y,h-2.3),end],[r,r*.85,r],(.182,.104,.065))
        m.tube([end,(end[0],end[1],h+.24)],r+.1,dust)
        pin(m,end[0],end[1],h+.19,r*.8,black)
    for i,(x,y) in enumerate([(-4.3,19.85),(.22,19.85),(10.3,18.28)]):
        c=[(.133,.125,.049),(.23,.066,.024),(.102,.11,.044)][i]
        plate(m,x,y,3.95,2.12,9.5,12.8,c,.45)
        pin(m,x-1.2,y,12.88,.43,iron)
        m.tube([(x-.62,y,12.79),(x-.56,y,13.4),(x+1.3,y,13.4),(x+1.3,y,12.74)],.24,dust)
        for t in (-1,1):
            m.tube([(x-1.28,y-1.07,11.5-t*1.3),(x+1.28,y-1.07,11.5+t*1.3)],.16,dust)
    for j in range(19):
        x=j-9
        a=np.arange(13)*math.pi/6
        m.tube([(x+.89*math.cos(t),23.83+.43*(j%2)*math.sin(t),
                 4.55+.061*x*x+.094*x*math.cos(t)+.51*(1-j%2)*math.sin(t)) for t in a],
               .27,(.31,.232,.154) if j%2 else (.16,.099,.06),6)

# The pivot is embedded in the deck. The collar rises two screen pixels above it.
PIVOT=5/math.cos(math.radians(50))
RING=7/math.cos(math.radians(50))
# The gun leaves the middle of the turret front, its top just below the roof at 9.82. barrel() builds it round 8.95.
AXIS,BORE=6.6,.85

def seat(mesh):
    for v in mesh.v:
        v[:,0]*=BORE
        v[:,2]=AXIS+(v[:,2]-8.95)*BORE

def bearing():
    m=Mesh()
    m.tube([(0,0,PIVOT-RING),(0,0,-.45)],8.8,navy,32)
    for r,z,c in [(9.3,-1.8,(.009,.031,.119)),(8.99,-.72,steel),(8.55,-.44,navy)]:
        m.tube([(0,0,z),(0,0,z+.5)],r,c,32)
    finish(m,'bearing',.09)

def gun():
    m=Mesh()
    plate(m,0,0,17,17,0,2,navy,4)
    plate(m,0,0,18,18,1.6,9,blue,4.8,1.5)
    plate(m,0,0,12,12,9,9.32,black,3)
    plate(m,0,0,11.5,11.5,9.31,9.82,edge,3)
    for s in (-1,1):
        for y in (-3,3): pin(m,s*4.54,y,9.85,.4,steel)
        fleck(m,(s*4.75,.9*s,9.88),(.58,0,0),(0,1.4,0),chip,140+s)
        fleck(m,(s*2.65,6.2,9.05),(.92,0,0),(0,.37,0),rust,150+s)
    # Repaired roof with a replacement plate and a raised weld along its joint.
    plate(m,0,1.92,10.5,3.36,9.81,9.94,(.043,.128,.288),1.38)
    m.box((-5.65,-.21,9.82),(5.65,.22,9.98),black)
    for j in range(16):
        x=-5.18+j*.66
        m.tube([(x,.05,9.96),(x+.27,.32,9.99)],.135,iron if j%4 else rust,6)
    for x,y in [(-3.1,-2.6),(2.65,2.3),(.8,-4.1)]:
        fleck(m,(x,y,10 if y>0 else 9.88),(1.14,.49,0),(-.06,.13,0),iron,420+int(x))
    # Break up the upper chamfer and streaks down the octagon.
    for i in range(8):
        a=i*math.pi/4
        n=np.array([math.cos(a),math.sin(a),0])
        t=np.array([-n[1],n[0],0])
        slope=.2027 if i%2==0 else .2867
        radius=7.5 if i%2==0 else 10.2/math.sqrt(2)
        top=(radius+.06)*n+(0,0,9)
        for k in range(3):
            offset=1.45*(k-1)+.46*math.sin(34*i+k)
            h=.36+.58*(1+math.cos(8*i+2*k))
            down=slope*n-[0,0,1]
            fleck(m,top+t*offset+h*down,.68*(.41+.21*k)*t,.79*h*down,
                  [(.105,.061,.035),rust,(.005,.022,.093)][(i+k)%3],737+3*i+k)
            fleck(m,top+t*offset-.61*n+[0,0,.06],.43*n,(.45+.15*k)*t,
                  (.155,.094,.054) if k!=1 else navy,786+3*i+k)
    for k,(x,y,w,h) in enumerate([(-3.2,-4.1,1,.57),(-4.9,-1.6,.59,1.6),(1,-5.24,1.5,.41),
            (4.97,1.91,.47,.93),(2.68,4.71,1.28,.47),(-.7,3.49,1.19,.4)]):
        fleck(m,(x,y,10.01 if y>0 else 9.91),(w,0,0),(0,h,0),(.147,.088,.046),862+k)
    # Sign and spare shoes bolted to opposite bevels of the octagon.
    for s in (-1,1):
        start=len(m.v)
        if s<0:
            for w,h,z,c in [(7.4,6.6,.4,iron),(7,6.24,.58,(.36,.051,.013)),(5.84,5.14,.67,(.424,.35,.242))]:
                plate(m,0,0,w,h,0,z,c,.6)
            for x in (-2.85,2.85):
                for y in (-2.45,2.45): pin(m,x,y,.72,.28,chip)
            fleck(m,(.8,1,.695),(.51,0,0),(0,1.35,0),dust,322)
        else:
            plate(m,0,0,7,6,0,.3,black)
            for x in (-2.48,0,2.48): plate(m,x,0,1.68,6.7,.27,.85,iron,.27)
            for y in (-1.62,1.62):
                plate(m,0,y,7.67,1,.78,1.25,dust,.2)
                for x in (-2.48,0,2.48): pin(m,x,y,1.24,.35,steel)
        for v in m.v[start:]:
            u,t,z=v.T.copy()
            n=8.26-.31*t+z
            v[:]=np.stack([(s*n+u)*.707,(-n+s*u)*.707,5.45+.94*t+.31*z],1)
    for side in (-1,1):
        for i in range(3):
            y=-2.8+2.78*i
            x=side*(8.93-.6*i)
            m.tube([(x,y,2.3+i*1.71),(x-side*.44,y+.5,4.44+i*1.71)],.28,iron)
        plate(m,side*4.4,8.28,4.2,2.08,2.8,6.99,navy,.43)
        for i in range(3):
            m.box((side*4.4-1.6,9.23,3.4+i),(side*4.4+1.6,9.52,3.92+i),iron)
    # Scuffed boarding corner, small nicks on the opposite lip.
    for i,(x,y,w,h,c) in enumerate([(-1.73,4.87,1.84,.86,chip),(-2.36,4.72,1.04,.53,steel),
            (-3.53,4.13,.56,.47,rust),(1.41,-5.31,.83,.3,chip),(5.33,-1.45,.3,.72,iron)]):
        fleck(m,(x,y,9.86+.009*i),(w,0,0),(0,h,0),c,350+i)
    for side,y,h in [(-1,1.8,2.1),(1,-1.5,1.6),(1,1.86,1.)]:
        x=side*7.82
        m.tube([(x,y,7.6),(x+.29*side,y,7.6)],.36,iron,8)
        fleck(m,(x+.21*h*side,y,7.6-h),(0,.34,0),(.2027*h*side,0,-h),rust,380+int(y*4))
    # Recessed mantlet with pitched shoulders. The breech ends inside the casting.
    for y,w,z,c in [(-8.23,9.4,10.12,(.055,.052,.047)),(-9.29,8.7,9.86,(.105,.096,.09))]:
        plate(m,0,y,w,2.64,2.75,z,c,.82,.36)
    for side in (-1,1):
        pin(m,side*3.3,-8.2,10.13,.37,dust)
    finish(m,'cannon',.14)
    barrel()

def barrel():
    # Revolve a single open section around the original gun axis. The profile
    # doubles back inside the lip, leaving no transverse faces in the bore.
    iron=(.105,.096,.09)
    black=(.015,.014,.014)
    tube=Mesh()
    n=64
    angles=np.arange(n)*2*math.pi/n
    x,z=np.cos(angles),np.sin(angles)
    def spot(a,w):
        return np.exp(-((np.angle(np.exp(1j*(angles-a))))/w)**2)
    nick=.5*spot(2.25,.15)
    dent=.32*spot(.58,.23)+.22*spot(4.77,.19)+.72*nick
    soot=(.008,.006,.005)
    dark=(.055,.053,.049)
    def lathe(profile,tilt=0,lip=False):
        pts=[]; cols=[]
        for y,r,c in profile:
            k=max(0,min(1,(y-32.2)/1.6)) if lip else 0
            radius=r-k*dent*(1 if r>3.35 else .13)
            dist=y+tilt*x-k*.83*nick
            pts.extend(np.stack([radius*x,-dist,8.95+radius*z],1))
            mottling=1+.18*np.sin(7*angles+y)+.12*np.cos(13*angles-.8*y)
            cols.extend(mottling[:,None]*np.array(c))
        tube.add(pts,grid_faces(len(profile),n,False),cols)
    profile=[]
    for y in np.arange(10,31.51,.5):
        burnt=np.clip((y-27.3+1.1*np.sin(5*angles)+.5*np.cos(11*angles))/5,0,.94)
        oxidation=sum(np.exp(-((y-t)/.54)**2) for t in (12,15.6,17.6,20.4,24.7,30.9))
        stain=oxidation*np.clip(.24+.48*np.cos(4*angles+y)+.31*np.sin(7*angles),0,.87)
        c=np.array(dark)+(np.array(rust)-dark)*stain[:,None]
        profile.append((y,3.56,c+(soot-c)*burnt[:,None]))
    profile.extend([(31.55,3.57,rust),(31.82,4.09,(.09,.049,.026)),(32,4.29,dark),
        (32.3,4.32,(.033,.027,.022)),(33.68,4.32,soot),(33.8,4.29,chip),
        (34.12,3.98,(.32,.285,.239)),(34.15,3.88,(.165,.149,.124)),(34.15,3.42,(.084,.076,.065)),
        (34.04,3.23,chip),(33.87,3.18,(.17,.155,.131)),(33.05,3.18,(.091,.081,.067)),
        (32.15,3.18,(.018,.016,.014)),(31,3.18,(.003,.002,.002)),(18,3.18,soot)])
    lathe(profile,lip=True)
    for y in (10.6,16,21,23.1):
        tilt=.31 if y>20 else 0
        c=(.189,.113,.058) if tilt else iron
        lathe([(y-.24,3.53,black),(y-.17,3.82,rust),(y,4,chip),(y+.14,4.02,c),
               (y+.94,4.02,c),(y+1.12,3.94,iron),(y+1.19,3.61,rust),(y+1.29,3.54,black)],tilt)
    seat(tube)
    tube.out('bored steel',Matrix.Scale(PX,4),.63,.37,True)
    bolts=Mesh()
    for y in (21,23.1):
        for a in np.arange(8)*math.pi/4+.18:
            u,v=math.cos(a),math.sin(a)
            bolts.tube([(r*u,-y-.55-.31*u,8.95+r*v) for r in (3.94,4.32)],.44,steel,8)
    bolts.box((-.69,-24.6,12.8),(.69,-20.5,13.32),iron)
    for v in bolts.v[-1:]: v[:,1]-=.08*v[:,0]
    seat(bolts)
    finish(bolts,'rivets',.08)

def mount(l,t,d,f):
    p=l.u(l.u(l.tab('MOBD')[MOBD]+t+d*4)+4+4*f)
    return np.array(struct.unpack_from('<ii',l.d,l.u(p+24)+4))/256

TEST=[4,6,10,12]
CHECK_ROWS=(240,216,228,228,228,240,216)

CELL=(88,80)
ANCHOR=(40,42)
def path(name):
    return os.path.join(OUT,NAME+'_'+name+'.png')

def draw(step):
    sc=reset()
    sc.cycles.filter_width=1.0
    sc.cycles.denoising_input_passes="RGB_ALBEDO_NORMAL"
    test=step=='preview'
    global sheet,centres
    im=bpy.data.images.load(str(DESIGN/'sheet.png'))
    sheet=np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(sheet)
    sheet=sheet.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    dirs=TEST if test else range(16)
    rows=2 if step=='hull' else 1
    cw,ch=CELL
    w,h=len(dirs)*cw,rows*ch
    pivots=[]
    for r in range(rows):
        spots=[(math.pi-d*math.pi/8,ground(i*cw+40,r*ch+42+(4 if step not in ('gun','tips') else -2))) for i,d in enumerate(dirs)]
        centres=[]
        for d,(a,origin) in zip(dirs,spots):
            dx,dy=mount(l,MOVE,d,r)
            v=Matrix.Rotation(-a,4,'Z')@Vector((dx,-(dy+6+r)/SE,0))
            centres.append((v.x,v.y))
        place(gun if step in ('gun','tips') else lambda: hull(r),spots)
        if step not in ('gun','tips'):
            rings=[]
            for i,d in enumerate(dirs):
                dx,dy=mount(l,MOVE,d,r)
                rings.append((spots[i][0],ground(i*cw+40+dx,r*ch+45+dy,(RING+r/CE)*PX)))
            place(bearing,rings)
            pivots.extend(at+Vector((0,0,(PIVOT-RING)*PX)) for _,at in rings)
            if test: place(gun,rings)
    if step not in ('gun','tips'):
        mesh_object('g',[(-20,-60,0),(w*PX+20,-60,0),(w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    if step=='hull':
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        coordinates=[]
        for j,v in enumerate(pivots):
            x,y,_=world_to_camera_view(sc,sc.camera,v)
            coordinates.append((x*w-j%16*cw-40,(1-y)*h-j//16*ch-47))
        np.save(os.path.join(OUT,NAME+'_pivots.npy'),np.array(coordinates).reshape(2,16,2))
    render(sc,os.path.basename(path(step)),3 if step=='tips' else 6 if test else 7,transparent=True)
    if step in ('tips','preview'):
        inspect_render(step)

def wheel_grid(tiles,x,y,name):
    # Centre crops on the near wheel row, retaining its projected slope.
    SE,CE=math.sin(math.radians(50)),math.cos(math.radians(50))
    crops=[]
    for d,tile in zip(TEST,tiles):
        angle=d*math.pi/8
        u=x-round(4*(1.6*math.sin(angle)-20*math.copysign(1,math.sin(angle))*math.cos(angle)))
        v=y+round(4*(SE*(20*abs(math.sin(angle))+1.6*math.cos(angle))-3.23*CE))-4
        crops.append(np.pad(tile,((0,32),(32,32),(0,0)),mode="edge")[v-53:v+53,u-48:u+112])
    grid=np.vstack([np.hstack(crops[:2]),np.hstack(crops[2:])])
    K.png(K.R+'art/prototype/out/'+NAME+'_wheels_'+name+'.png',1280,848,
          grid.repeat(4,0).repeat(4,1).tobytes())

def inspect_render(step):
    test=step=='preview'
    cw,ch=CELL
    dirs=TEST if test else range(16)
    w,h=len(dirs)*cw,ch
    a=load(path(step),vivid=1.1,contrast=1.15).astype(float)
    rgb=np.minimum(255,a[...,2::-1]+(1-a[...,3:4]/255)*[211,180,133]).astype(np.uint8)
    if test:
        mask=(a[...,4]>128)&(a[...,3]>242)
        v=a[...,2::-1].mean(2)
        solid=a[...,3]>242
        print('coverage, luminance',mask.sum()/solid.sum(),(a[...,2::-1][solid]@[.299,.587,.114]).mean()/255)
        print('Blue',a[...,2::-1][mask].mean(0),np.percentile(v[mask],[10,50,90]),np.abs(np.diff(v))[mask[:,1:]&mask[:,:-1]].mean())
        K.png(path('four'),4*w,4*h,rgb.tobytes())
        wheel_grid(rgb.reshape(4*h,len(TEST),4*cw,3).transpose(1,0,2,3),160,188,'preview')
    else:
        tiles=[]
        for d in dirs:
            theta=d*math.pi/8
            x=round(4*(d*cw+40+34.15*math.sin(theta)))
            y=round(4*(40-8.95*CE-34.15*SE*math.cos(theta)))
            tiles.append(rgb[y-24:y+24,x-24:x+24])
        grid=np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,16,4)])
        K.png(path('bores'),1536,1536,grid.repeat(8,0).repeat(8,1).tobytes())
def pack():
    p=Pack()
    sheet=load(path('hull'),vivid=1.1,contrast=1.15)
    for t,f in ROWS[:3]:
        for d in range(16):
            p.add('hull',MOBD,t+d*4,d,f,sheet,d,f,CELL,(40,47))
    # Preserve the approved turret including its original team mask.
    old=PACK.read_bytes() if PACK.exists() else None
    if old is None:
        gun_sheet=load(path('gun'),vivid=1.1,contrast=1.15)
        for d in range(16):
            p.add('gun',MOBD,GUN+d*4,d,0,gun_sheet,d,0,CELL,ANCHOR)
        p.save(NAME,also=[(MOBD,t) for t in (IDLE,MOVE,GUN)])
        return
    records=[struct.unpack_from('<4I4iI',old,20+36*i)
             for i in range(struct.unpack_from('<I',old,12)[0])]
    by_key={rec[:4]:rec for rec in records}
    for d in range(16):
        entry=p.L.tab('MOBD')[MOBD]+GUN+4*d
        image=p.L.u(p.L.u(p.L.u(entry)+4)+12)
        w,h,v=K.raw_hash(p.L,image)
        key=(v,w,h,p.L.u(image+4)&1)
        if key in p.found: continue
        rec=by_key[key]
        x,y,w,h,o=rec[4:]
        p.found[key]=(x,y,w,h,len(p.blob),('gun',d,0))
        p.blob+=old[o:o+5*w*h]
    assert len(records)==len(p.found)
    # G.O.R.N. uses the same MOBD and tables, including turret_AnacondaCannon.
    p.save(NAME,also=[(MOBD,t) for t in (IDLE,MOVE,GUN)])

if STEP in ('preview','hull','gun','tips'): draw(STEP)
if STEP=='finish':
    draw('hull')
    pack()
if STEP=='pack': pack()

def check():
    import subprocess
    data=PACK.read_bytes()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=l.tab('MOBD')[MOBD]
    seen=set()
    canvas=np.empty((1596,1584,3),np.uint8)
    coverage=[]
    def layer(t,d,f,x,y,hd):
        p=l.u(l.u(base+t+4*d)+4+4*f)
        ox,oy=struct.unpack_from('<ii',l.d,p)
        x-=4*ox
        y-=4*oy
        image=l.u(p+12)
        if hd:
            w,h,v=K.raw_hash(l,image)
            key=(v,w,h,l.u(image+4)&1)
            seen.add(key)
            dx,dy,w,h,o=index[key]
            x+=dx
            y+=dy
            a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4)
            assert mask.max()>200
            rgb,alpha=a[...,2::-1],a[...,3:]
        else:
            w,h,buf,_,_=l.sprite(image)
            a=np.frombuffer(buf,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            rgb=pal[a]
            alpha=(a[...,None]!=0)*255
        h,w=rgb.shape[:2]
        x0,y0=max(0,-x),max(0,-y)
        x1,y1=min(w,tile.shape[1]-x),min(h,tile.shape[0]-y)
        sl=np.s_[y0:y1,x0:x1]
        dst=tile[y+y0:y+y1,x+x0:x+x1]
        if hd:
            area=visible[y+y0:y+y1,x+x0:x+x1]
            a=alpha[sl]/255
            area[:]=area*(1-a)+np.concatenate([a,a*mask.reshape(h,w,1)[sl]/255],2)
            outside=alpha.copy()
            outside[sl]=0
            if outside.max()>90: print('edge',t,d,f,outside.max())
        dst[:]=np.minimum(255,rgb[sl]+dst*(1-alpha[sl]/255))
        if t!=GUN:
            return np.array(struct.unpack_from('<ii',l.d,l.u(p+24)+4))//64
    crops=[]
    cases=[(d,IDLE,0,d) for d in range(16)]
    for d in (4,7):
        cases.extend([(d,MOVE,0,d),(d,MOVE,1,d)])
    cases.append((4,IDLE,0,8))
    for j,(d,t,f,g) in enumerate(cases):
        for hd in (0,1):
            left=j%3*528+264*hd
            top=sum(CHECK_ROWS[:j//3])
            tile=canvas[top:top+CHECK_ROWS[j//3],left:left+264]
            tile[:]=(207,175,125) if j%2 else (218,188,139)
            visible=np.zeros((*tile.shape[:2],2))
            x=123
            y=154 if g==0 else 151 if g in (1,15) else 138 if g in (2,14) else 120 if j//3 in (1,6) else 126
            dx,dy=layer(t,d,f,x,y,hd)
            layer(GUN,g,0,x+dx,y+dy,hd)
        if j<16 and d in TEST:
            crops.append(tile[y-110:y+100,x-120:x+120])
        opaque=visible[:,:,0]>.95
        coverage.append((visible[:,:,1][opaque]>.5).mean())
    wheel_grid(crops,120,110,'pack')
    print('Visible mask %.1f to %.1f percent'%(100*min(coverage),100*max(coverage)))
    # Exercise independent aiming with the actual frame offsets, including
    # the one-pixel travel of the sprung hull in the second movement frame.
    tile=np.zeros((400,400,3),np.uint8)
    coverage=[]
    for d in range(16):
        for t,f in ROWS[:3]:
            visible=np.zeros((400,400,2))
            dx,dy=layer(t,d,f,200,205,1)
            hull_alpha=visible.copy()
            for g in range(16):
                visible[:]=hull_alpha
                layer(GUN,g,0,200+dx,205+dy,1)
                opaque=visible[:,:,0]>.95
                coverage.append((visible[:,:,1][opaque]>.5).mean())
    print('Independent aim: %d cases, mask %.1f to %.1f percent'%
          (len(coverage),100*min(coverage),100*max(coverage)))
    assert seen==set(index)
    previous=Path(K.R)/'art/prototype/out'/(NAME+'_pass3.hds')
    if previous.exists():
        old=previous.read_bytes()
        def bounds(buf,rec):
            x,y,w,h,o=rec
            alpha=np.frombuffer(buf,np.uint8,w*h*4,o).reshape(h,w,4)[:,:,3]
            j,i=np.where(alpha>240)
            return np.array([x+i.min(),x+i.max(),y+j.min(),y+j.max()])
        old_index={}
        for i in range(count):
            rec=struct.unpack_from('<4I4iI',old,20+36*i)
            old_index[rec[:4]]=rec[4:]
        assert old_index.keys()==index.keys()
        changes=[]
        for t,f in ROWS:
            for d in range(16):
                image=l.u(l.u(l.u(base+t+d*4)+4+4*f)+12)
                w,h,v=K.raw_hash(l,image)
                key=(v,w,h,l.u(image+4)&1)
                a,b=old_index[key],index[key]
                if t==GUN:
                    size=5*a[2]*a[3]
                    assert a[:4]==b[:4] and old[a[4]:a[4]+size]==data[b[4]:b[4]+size]
                else:
                    changes.append(bounds(data,b)-bounds(old,a))
        diff=np.array(changes)/4
        print('Turret identical. Hull edge changes (left/right/top/bottom)',diff.min(0),diff.max(0))
        print('Maximum projected width change', abs(diff[:,1]-diff[:,0]).max())
    measured=np.load(Path(K.R)/'art/prototype/out'/(NAME+'_pivots.npy'))
    for d in range(16):
        distances=[]
        for t,f in ROWS[:3]:
            projected=measured[f,d]
            distances.append(np.linalg.norm(projected-mount(l,t,d,f)))
        print('Bearing %2d idle/move0/move1'%d,*(round(float(e),3) for e in distances))
        assert max(distances)<1
    print('Verified',count,'sprites')
    out=Path(K.R)/'art/prototype/out'/f'{NAME}_check.png'
    K.png(str(out),1584,1596,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(out),'--out',str(DESIGN/'check.jpg')],check=True)


def ground_samples():
    """Centre both layers on the unit origin for ground_check.py's image reader."""
    out=Path(K.R)/'art/prototype/out'
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    for label,file in [('old',out/(NAME+'_pass3.hds')),('new',PACK)]:
        data=file.read_bytes()
        idx={}
        for i in range(struct.unpack_from('<I',data,12)[0]):
            entry=struct.unpack_from('<4I4iI',data,20+i*36)
            idx[entry[:4]]=entry[4:]
        images=bytearray(20+3*36)
        for j,d in enumerate([1,6,11]):
            tile=np.zeros((400,400,4))
            for t in (IDLE,GUN):
                p=l.u(l.u(l.tab('MOBD')[MOBD]+t+4*d)+4)
                ox,oy=struct.unpack_from('<ii',l.d,p)
                image=l.u(p+12)
                w,h,v=K.raw_hash(l,image)
                x,y,w,h,o=idx[v,w,h,l.u(image+4)&1]
                x+=200-4*ox
                y+=200-4*oy
                if t==GUN:
                    dx,dy=(4*mount(l,IDLE,d,0)).astype(int)
                    x+=dx
                    y+=dy
                pixels=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
                dst=tile[y:y+h,x:x+w]
                dst[:]=pixels+dst*(1-pixels[:,:,3:]/255)
            struct.pack_into('<2iI',images,44+j*36,400,400,len(images))
            images+=np.minimum(tile,255).astype(np.uint8).tobytes()
        (out/(NAME+'_'+label+'.samples')).write_bytes(images)

def comparison():
    import subprocess
    out=Path(K.R)/'art/prototype/out'
    def bitmap(file):
        tmp=out/(NAME+'_ref.bmp')
        subprocess.run(['sips','-s','format','bmp',str(file),'--out',str(tmp)],check=True,stdout=subprocess.DEVNULL)
        raw=tmp.read_bytes()
        w,h=struct.unpack_from('<ii',raw,18)
        n=struct.unpack_from('<I',raw,10)[0]
        channels=struct.unpack_from('<H',raw,28)[0]//8
        im=np.frombuffer(raw,np.uint8,abs(h)*w*channels,n).reshape(abs(h),w,channels)
        return im[::1 if h<0 else -1,:,:3][:,:,::-1]
    def save(name,a):
        tmp=out/(NAME+'_'+name+'.png')
        K.png(str(tmp),a.shape[1],a.shape[0],a.tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(tmp),'--out',str(DESIGN/(name+'.jpg'))],check=True,stdout=subprocess.DEVNULL)
    def sprites(pic,rows):
        tiles=[]
        for d in TEST:
            y=sum(rows[:d//3])
            x=d%3*528+264
            tiles.append(pic[y:y+228,x:x+264])
        return tiles
    old=bitmap(out/(NAME+'_pass3.jpg'))
    new=bitmap(DESIGN/'check.jpg')
    save('side-by-side',np.hstack([old,new]))
    a,b=sprites(old,CHECK_ROWS),sprites(new,CHECK_ROWS)
    canvas=np.full((1824,3648,3),(224,223,225),np.uint8)
    ref=bitmap(DESIGN/'gameview.png')
    canvas[100:1124,:1536]=ref
    for k,t in enumerate(b):
        x,y=1536+k%2*1056,k//2*912
        canvas[y:y+912,x:x+1056]=t.repeat(4,0).repeat(4,1)
    rows=np.vstack([np.hstack(a),np.hstack(b)])
    canvas[1140:1596,240:1296]=rows
    canvas[1596:,504:1032]=rows.reshape(228,2,528,2,3).mean((1,3))
    save('wasteland',canvas)

if STEP=='check':
    check()
    # the pack before this design is not in the repository
    if all((Path(K.R)/'art/prototype/out'/(NAME+'_pass3'+end)).exists() for end in ('.hds','.jpg')):
        ground_samples()
        comparison()
