"""Monster Truck. Queued Blender: block, preview, finish. Numpy Python: reference, review, check."""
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

if STEP not in ('check','review'):
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

import math
CELL=(80,76)
ANCHOR=(35,39)
BED=12
Z=25.3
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

# Measurements excluding index 17 (black shadow), original pixels:
# E 43 x 37, N 37 x 37, S 37 x 42, SE 46 x 46. Tyres 16 x 10,
# centres 21 apart along the frame. E bed 17, cab 13, nose 12.
# E gun 19 x 7, N gun 8 x 15. Attachment behind cab takes precedence.
import subprocess
O=Path(K.R)/'art/prototype/out'
def path(step):
    return str(O/(NAME+'_'+step+'.png'))

def box(m,x,y,z,w,l,h,c):
    m.box((x-w/2,y-l/2,z),(x+w/2,y+l/2,z+h),c)

def axles(d):
    # The original artist shifted both axles forward in the side views.
    a=d*math.pi/8
    return 13.1-1.3*math.sin(2*a)**2, -3.4*math.sin(a)**6

def block(d):
    m=Mesh()
    c=(.24,)*3
    for s in (-1,1):
        x,shift=axles(d)
        for y in (shift-10.1,shift+10.1):
            m.tube([(s*(x-5),y,7.35),(s*(x+5),y,7.35)],7.35,c,32)
    box(m,0,12,16,17,17,9.8,c)
    box(m,0,-2.6,15,14,12.2,14.3,c)
    box(m,0,-14.45,15,13,11.5,6.1,c)
    box(m,0,-21,16.5,15,1.6,1.6,c)
    m.out('Block',Matrix.Scale(PX,4),.92,0,False,.19)

def jpg(name,img):
    K.png(path(name),img.shape[1],len(img),img.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path(name),'--out',str(DESIGN/(name+'.jpg'))],check=True)

def outline():
    sc=reset()
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    dirs=[0,4,8,6,12]
    w,h=CELL
    spots=[]
    for i,d in enumerate(dirs):
        a,(x,y),_=pose(l,d,0)
        spots.append((a,ground(i*w+35+x,39+y)))
    for d,spot in zip(dirs,spots): place(lambda:block(d),[spot])
    camera(sc,w*5,h,4)
    render(sc,NAME+'_block.png',4,True)
    pixels=load(path('block'),1,1)
    rows=[]
    for i,d in enumerate(dirs):
        p=l.u(l.u(l.tab('MOBD')[47]+IDLE+4*d)+4)
        x,y,_,im=struct.unpack_from('<iiII',l.d,p)
        a,b,raw,*_=l.sprite(im)
        src=np.frombuffer(raw,np.uint8).reshape(b,a)
        orig=np.full((h,w,3),190)
        orig[39-y:39-y+b,35-x:35-x+a]=np.where(src[...,None]>0,pal[src],190)
        orig=orig.repeat(4,0).repeat(4,1)
        tile=pixels[:,i*w*4:(i+1)*w*4]
        yy,xx=np.where(tile[...,3]>128)
        print(d,xx.min()/4-35,(xx.max()+1)/4-35,yy.min()/4-39,(yy.max()+1)/4-39)
        over=orig*(1-tile[...,3:4]/510)+tile[...,2::-1]*.5
        rows.append(np.hstack([orig,over,190*(1-tile[...,3:4]/255)+tile[...,2::-1]])[36:272])
    jpg('outline',np.vstack(rows))

if STEP=='block': outline()

def check():
    import subprocess
    data=((O/'monster_truck_preview.hds') if STEP=='review' else PACK).read_bytes()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    prior=O/'monster_truck_paintbase.hds'
    previous=prior.read_bytes() if prior.exists() else data
    old={}
    for i in range(struct.unpack_from('<I',previous,12)[0]):
        r=struct.unpack_from('<4I4iI',previous,20+36*i)
        old[r[:4]]=r[4:]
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
            seen.add(key)
            dx,dy,w,h,o=(old if hd==2 else index)[key]
            raw=previous if hd==2 else data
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
    if STEP=='check': cases.extend((d,MOVE,f,d,1) for d in (4,7) for f in range(2))
    diagonal=[]
    for j,(d,t,f,g,hd) in enumerate(cases):
        left=j%6*264 if j>=32 else j%6//2*528+224*hd
        top=j//6*266
        tile=canvas[top:top+266,left:left+(264 if j>=32 else (304 if hd else 224))]
        tile[:]=(207,175,125) if (j//2)%2 else (218,188,139)
        x,y=(105 if j>=32 else 112),126
        dx,dy=layer(t,d,f,x,y,hd)
        layer(GUN,g,0,x+dx,y+dy,hd)
        if hd and d in (2,6,10,14):
            diagonal.append(tile.copy())
    large=np.concatenate(diagonal,axis=1).repeat(2,0).repeat(2,1)
    K.png(K.R+'art/prototype/out/monster_truck_diagonals.png',large.shape[1],large.shape[0],large.tobytes())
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
    if STEP=='check': jpg('check',canvas)
    if not prior.exists(): return
    def read(file):
        dest=O/'monster_truck_temp.bmp'
        subprocess.run(['sips','-s','format','bmp',str(file),'--out',str(dest)],check=True,stdout=subprocess.DEVNULL)
        b=dest.read_bytes()
        w,h=struct.unpack_from('<ii',b,18)
        a=np.frombuffer(b,np.uint8,abs(w*h)*3,54).reshape(abs(h),w,3)[:,:,::-1]
        return a if h<0 else a[::-1]
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    page=np.full((1420,2816,3),(207,175,125),np.uint8)
    page[:1024,:1536]=read(DESIGN/'gameview.png')
    tile=np.empty((266,320,3),np.uint8)
    for i,hd in enumerate([0,2,1]):
        for d in range(0,16,2):
            tile[:]=(207,175,125)
            dx,dy=layer(IDLE,d,0,128,128,hd)
            layer(GUN,d,0,128+dx,128+dy,hd)
            x,y=d*176+96,1024+132*i
            page[y:y+132,x:x+160]=half(tile[:264])
            if hd==1 and d in (6,12,14,8):
                j=(6,12,14,8).index(d)
                x,y=1536+640*(j%2),512*(j//2)
                page[y:y+512,x:x+640]=tile[:256].repeat(2,0).repeat(2,1)
    if STEP=='review':
        K.png(path('review'),2816,1420,page.tobytes())
        return
    jpg('wasteland',page)
    if not (O/'monster_truck_paintbase.jpg').exists(): return
    cmp=half(np.hstack([read(O/'monster_truck_paintbase.jpg'),canvas]))
    K.png(path('comparison'),cmp.shape[1],len(cmp),cmp.tobytes())

if STEP in ('review','check'): check()

# As on the oil tanker, weathering follows object rather than world space.
def finish(m,name,rough=.72,metal=.25,bevel=0,drop=0,smooth=False):
    W=Matrix.Translation((0,0,-drop*PX))@Matrix.Scale(PX,4)
    ob=m.out(name,W,rough,metal,smooth,bevel*PX)
    mat=ob.data.materials[0]
    nt=mat.node_tree
    if not nt.nodes.get('Local dust'):
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.name='Local dust'
        noise.inputs['Scale'].default_value=.63
        noise.inputs['Detail'].default_value=3
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeMapRange')
        values=[.26,.74,.41,1.51]
        if name=='Panels':
            # Keep the broad faces uniform. Only fine surface grain varies.
            noise.inputs['Scale'].default_value=2.4
            values=[.29,.71,.78,1.22]
        for k,v in enumerate(values,1):
            ramp.inputs[k].default_value=v
        nt.links.new(noise.outputs[0],ramp.inputs[0])
        mix=nt.nodes.new('ShaderNodeVectorMath')
        mix.operation='SCALE'
        base=nt.nodes['Principled BSDF'].inputs['Base Color']
        nt.links.new(base.links[0].from_socket,mix.inputs[0])
        nt.links.new(ramp.outputs[0],mix.inputs['Scale'])
        nt.links.new(mix.outputs[0],base)
    return ob

def pipe(m,p,q,r,wall,c):
    axis=(Vector(q)-Vector(p)).normalized()
    u=axis.cross(Vector((0,0,1))).normalized()
    v=axis.cross(u)
    rings=[(p,r),(q,r),(q,r-wall),(p,r-wall),(p,r)]
    pts=[Vector(pt)+rad*(u*math.cos(a)+v*math.sin(a)) for pt,rad in rings for a in np.arange(16)*math.pi/8]
    m.add(pts,grid_faces(5,16,False),np.repeat([c,c,c,black,c],16,axis=0))

def draw(test):
    render_sheets(test)
    build_pack(test)

def render_sheets(test):
    sc=reset()
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    cw,ch=CELL
    rows=1 if test else 2
    for f in range(rows):
        groups={}
        spots=[]
        for d in range(16):
            a,(x,y),drop=pose(l,d,f)
            spot=(a,ground(d*cw+35+x,f*ch+39+y))
            groups.setdefault(drop,[]).append(spot)
            spots.append(spot)
        wheels={}
        for d,spot in enumerate(spots):
            x,y=axles(d)
            wheels.setdefault((round(x,3),round(y,3),round(pose(l,d,f)[2],3)),[]).append(spot)
        for (x,y,drop),group in wheels.items():
            place(lambda:tires(f,x,y,drop),group)
        for dz,group in groups.items():
            place(lambda:hull(dz),group)
    mesh_object('ground',[(-20,-60,0),(200,-60,0),(200,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,16*cw,rows*ch,4)
    render(sc,NAME+'_hull.png',5 if test else 11,True)
    sc=reset()
    place(gun,[(math.pi-d*math.pi/8,ground(d*44+22,32)) for d in range(16)])
    camera(sc,16*44,48,4)
    render(sc,NAME+'_gun.png',12,True)

def build_pack(test):
    pack=Pack()
    sheet=load(path('hull'),vivid=1.12,contrast=1.15,blue=1.2)
    # Recover blue mixed with steel on the antialiased panel edges.
    excess=sheet[...,0].astype(float)-sheet[...,2]
    edge=np.clip((excess-22)/39,0,1)
    sheet[...,4]=np.maximum(sheet[...,4],np.rint(edge*255).astype(np.uint8))
    guns=load(path('gun'),1,1,1.35)
    guns[...,4]=0
    assert sheet.shape[:2]==((1 if test else 2)*CELL[1]*4,CELL[0]*64)
    for t,f in ROWS:
        for d in range(16):
            if t==GUN:
                pack.add(NAME,MOBD,t+4*d,d,f,guns,d,0,(44,48),(22,32))
            else:
                pack.add(NAME,MOBD,t+4*d,d,f,sheet,d,0 if test else f,CELL,ANCHOR)
    if test:
        # Pack.save normally writes under bin/HD, keep trial output in out.
        pack.save(os.path.relpath(O/(NAME+"_preview"),PACK.parent),also=[(0x36,768)])
    else:
        pack.save(NAME,also=[(0x36,768)])

def clearance():
    from mathutils.bvhtree import BVHTree
    def capture(builder):
        sc=reset()
        builder()
        bpy.context.view_layer.update()
        verts,faces=[],[]
        for obj in sc.objects:
            if obj.type!='MESH' or obj.name=='Pivot': continue
            ob=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh=ob.data
            n=len(verts)
            verts.extend(tuple((ob.matrix_world@v.co)/PX) for v in mesh.vertices)
            faces.extend(tuple(i+n for i in p.vertices) for p in mesh.polygons)
        return np.array(verts),faces
    body,faces=capture(lambda:hull(0))
    tree=BVHTree.FromPolygons(body.tolist(),faces)
    weapon,polys=capture(gun)
    # Both suspension phases translate the bearing and the body equally.
    # Wheels stay below the lowest point of the rotating assembly.
    assert 14.8+3.12<Z+weapon[:,2].min()
    gaps=[]
    for j in range(16):
        rot=np.array(Matrix.Rotation(-j*math.pi/8,3,'Z'))
        v=weapon@rot.T+[0,BED,Z]
        assert not tree.overlap(BVHTree.FromPolygons(v.tolist(),polys))
        gaps.append(min(z-hit.z for x,y,z in v if (hit:=tree.ray_cast((x,y,80),(0,0,-1))[0])))
    print('Swing gaps',np.round(gaps,2))
    assert min(gaps)>.3

black=(.012,.01,.009)
iron=(.097,.083,.072)
steel=(.21,.19,.16)
rust=(.155,.051,.016)
rope=(.26,.14,.062)
blue=(.013,.052,.235)
navy=(.005,.021,.097)
faded=(.035,.099,.321)
dust=(.112,.092,.077)

def loft(m,rows,c):
    v=[]
    for z,w,a,b,k in rows:
        v.extend((x,y,z) for x,y in [(-w+k,a),(w-k,a),(w,a+k),(w,b-k),(w-k,b),(-w+k,b),(-w,b-k),(-w,a+k)])
    m.add(v,grid_faces(len(rows),8),c)

def scar(m,rng,at,u,v,col):
    edge=[np.array(at)+rng.uniform(.32,1.24)*(math.cos(a)*np.array(u)+math.sin(a)*np.array(v))
          for a in np.arange(13)*math.tau/13]
    m.add(edge,[tuple(range(13))],col)

def gun():
    # The post is the sole contact surface. The receiver and belt clear the cab.
    post,m=Mesh(),Mesh()
    h=7.25
    post.tube([(0,0,-.1),(0,0,h-1)],.63,iron)
    post.tube([(0,0,4.8),(0,0,6.9)],[.84,1.05],iron)
    finish(post,'Pivot',.64,.32)
    dark=(.029,.026,.025)
    box(m,0,.35,h-.94,1.94,5.75,1.92,dark)
    box(m,0,.4,h+.94,1.57,4.8,.29,iron)
    box(m,1.58,.35,h-1.65,1.46,2.36,1.38,iron)
    box(m,1.58,.35,h-.37,1.62,2.5,.24,dark)
    for x,z in [(.98,.64),(1.37,.58),(1.75,.39),(1.96,.04)]:
        m.tube([(x,-.45,h+z),(x,.64,h+z)],.17,(.32,.156,.049),8)
    m.tube([(-.73,3,h),(-.73,4.15,h),(.73,4.15,h),(.73,3,h)],.21,iron)
    m.tube([(0,-2.3,h),(0,-5.95,h)],.68,dark,16)
    for y in (-2.7,-5.6):
        m.tube([(0,y,h),(0,y-.34,h)],.77,iron)
    for i in range(4):
        box(m,0,-3.25-i*.61,h+.61,.46,.32,.08,black)
    m.tube([(0,-5.9,h),(0,-10.15,h)],.4,(.123,.12,.112))
    pipe(m,(0,-10,h),(0,-11.05,h),.54,.21,iron)
    finish(m,'Gun',.59,.38,.055)

def tires(frame,span,shift,drop):
    casing,lugs,m=Mesh(),Mesh(),Mesh()
    rng=np.random.default_rng(471)
    R=7.45
    m.tube([(0,shift-10.1,R),(0,shift+10.1,R)],.85,iron)
    for y in (shift-10.1,shift+10.1):
        m.tube([(-span,y,R),(span,y,R)],1.1,iron)
        m.tube([(x,y,R) for x in (-2.5,-1.6,0,1.6,2.5)],[1.2,2,2.32,2,1.2],iron,16)
        for s in (-1,1):
            m.tube([(s*5.5,y,R),(s*4.8,shift,15.5-drop)],.55,iron)
            m.tube([(s*6.15,y,R),(s*6.15,y,16-drop)],.58,black)
            m.tube([(s*6.15+math.cos(a),y+math.sin(a),R+1+(6.9-drop)*a/(10*math.pi))
                    for a in np.linspace(0,10*math.pi,66)],.395,steel,7)
            x=s*span
            # Rounded tyre shoulders, recessed dished rim and rusty bead.
            profile=[(-4.8,0),(-4.8,4),(-4.46,5.7),(-3.5,6.47),(3.5,6.47),
                     (4.53,5.6),(4.94,4.45),(4.88,3.59),(4.66,3.32),(4.37,3.12),(4.3,0)]
            pts=[(x+s*u,y+r*math.cos(a),R+r*math.sin(a)) for u,r in profile for a in np.arange(40)*math.pi/20]
            faces=grid_faces(len(profile),40,False)
            casing.add(pts,faces if s>0 else [q[::-1] for q in faces],
                       np.repeat([[.028,.023,.02],[.044,.036,.03],[.032,.027,.023],black,black,
                                  [.055,.045,.04],[.032,.026,.024],[.05,.04,.033],black,black,black],40,axis=0))
            for u,v,r,c in [(4.35,4.7,3.25,iron),(4.7,4.78,2.91,black),(4.78,4.86,2.57,(.057,.042,.032)),
                             (4.86,5.12,1.6,iron),(5.12,5.25,1,rust)]:
                m.tube([(x+s*u,y,R),(x+s*v,y,R)],r,c,24)
            for i in range(12):
                a=(i+.5*frame)*math.pi/6
                if i%2==0:
                    yy,zz=y+2.05*math.sin(a),R+2.05*math.cos(a)
                    m.tube([(x+s*4.8,yy,zz),(x+s*5.08,yy,zz)],.25,steel,7)
                for j in (-1,1):
                    v=[]
                    for r,w in [(6,1.62),(R,1.22)]:
                        for u,t in [(.04,-w),(4.57,-w),(4.57,w),(.04,w)]:
                            b=a+(t-.32*u+.31*j)/R
                            rr=r-(.48 if u>4 else 0)
                            v.append((x+j*u,y+rr*math.sin(b),R+rr*math.cos(b)))
                    face=grid_faces(2,4)
                    top=np.array(dust)*rng.uniform(.68,1.38)
                    lugs.add(v,face if j>0 else [q[::-1] for q in face],
                             [black]*4+[top*.42,top*.82,top*1.35,top*.7])
    finish(m,'Running gear',.72,.39,.04)
    finish(casing,'Balloon rubber',.91,0,smooth=True)
    finish(lugs,'Caked tread',.86,0,.21)

def hull(drop):
    m,p,wear=Mesh(),Mesh(),Mesh()
    rng=np.random.default_rng(314)
    box(m,0,0,14.7,11.7,37,2.35,iron)
    # Rounded engine cover and a cab with inset open windows.
    loft(m,[(15.5,6,-19.6,-7,1),(19.8,6.4,-19.6,-7,1.1),(21.3,5.55,-18.6,-7.7,1.1)],faded)
    loft(m,[(15.1,6.9,-9,3.5,.7),(22,7.15,-9,3.5,.7)],blue)
    loft(m,[(21.95,6.48,-8.65,3,.6),(28.1,5.94,-6.1,2.7,.65)],black)
    loft(m,[(27.9,6.87,-7.1,3.55,1),(28.8,6.6,-6.9,3.4,1),(29.32,5.66,-6.2,2.9,1)],blue)
    box(m,.75,-1.35,29.33,7.6,6.2,.16,(.025,.075,.281))
    box(m,0,-13.9,21.3,5.3,5.8,.4,steel)
    box(m,0,-13.9,21.66,4.6,5.2,.12,black)
    for y in (-15.75,-14.5,-13.25,-12):
        box(m,0,y,21.78,4.5,.42,.29,iron)
    box(m,0,-19.77,15.1,8.2,.85,5.05,black)
    for x in range(-4,5):
        box(m,x,-20.25,15.2,.38,.45,4.85,steel if abs(x)==4 else iron)
    # Bent bumper, lashed to the chassis. Open on both ends.
    bumper=(.141,.132,.116)
    p.tube([(-6,-21,14.6),(-3,-21.5,14.6),(4,-21.5,14.6),(6,-21.25,14.44)],.8,bumper)
    for s in (-1,1):
        pipe(p,(s*5.85,-21.25+.25*(s<0),14.52),(s*8,-21,14.53),.81,.18,bumper)
        box(m,s*4,-19.8,14.3,1.23,3.6,1.15,iron)
        for k in range(3):
            x=s*(3.5+.47*k)
            p.tube([(x,-21.42,14.6),(x+s*.33,-21.42,14.6)],.99,rope)
        x=s*5.74
        pipe(p,(x,-18.78,18.25),(x,-20.55,18.25),1.5,.31,iron)
        p.tube([(x,-19.55,18.25),(x,-20.24,18.25)],1.18,black if s<0 else (.9,.71,.42))
        if s>0:
            for v in [(0,0,1.28),(1.28,0,0)]:
                p.tube([np.array([x,-20.6,18.25])+q*np.array(v) for q in (-1,1)],.115,steel,6)
        else:
            p.tube([(x,-20.45,18),(x-.4,-20.9,17),(x-.12,-21,16.1)],.13,rust)
        # Door skin, latch, hinges and rain gutters.
        box(m,s*7.15,-2.6,16,.42,10.2,5.69,navy if s<0 else blue)
        box(m,s*7.45,1.27,20.35,.44,1.94,.42,iron)
        for z in (16.35,20.77):
            box(m,s*7.44,-7.57,z,.49,1.4,.62,iron)
        for y,Y in [(-8.6,-6.51),(3,2.93)]:
            p.tube([(s*6.66,y,21.54),(s*6.1,Y,28.4)],.57,blue,9)
        for i in range(8):
            p.tube([(s*6.63,-7.71+i*1.4,22),(s*6.06,-5.78+i*1.18,28)],.11,steel,6)
        for z in range(23,28):
            p.tube([(s*(6.64-.09*(z-22)),y,z) for y in (-8.5+.36*(z-22),3)],.102,steel,6)
        box(m,s*6.5,-2,28,.53,9.4,.39,iron)
    for x in np.arange(-5.5,6,1.1):
        p.tube([(x,-8.86,22),(x,-6.51,28)],.115,steel,6)
    for i in range(7):
        p.tube([(-6,-8.93+.4*i,22+i),(6,-8.93+.4*i,22+i)],.115 if i%6 else .26,steel,6)
    for x in range(-5,6):
        p.tube([(x,3.1,22),(x,2.87,28)],.12,iron,6)
    # Seams between the replacement panel and the rolled steel roof.
    for x in (-3.04,4.54):
        box(m,x,-1.35,29.49,.19,6.19,.085,navy)
    for y in (-4.37,1.71):
        box(m,.75,y,29.49,7.5,.19,.085,navy)
    # Empty ribbed bed and reinforced mounting shoe at the original socket.
    box(m,0,11.6,16,14.72,16.3,6.65,navy)
    for i in range(6):
        box(m,(i-2.5)*2.4,11.7,22.64,2.31,14.65,.28,(.008,.022,.085))
    for y in (4,19.52):
        box(m,0,y,16,16.5,.94,9.4,blue)
        box(m,0,y,25.4,16.75,1.07,.46,blue)
    for z,r,h,c in [(22.89,3.05,.52,iron),(23.4,2.37,.62,navy),(24,1.65,1.3,iron)]:
        p.tube([(0,BED,z),(0,BED,z+h)],r,c,24)
    for y in (6.3,17.3):
        box(m,0,y,22.94,14.48,.27,.09,navy)
    for s in (-1,1):
        box(m,s*7.78,11.7,17.7,1,15.1,7.7,blue)
        box(m,s*7.78,11.7,25.4,1.26,15.4,.51,(.021,.067,.256))
        for y in (4.3,18.99):
            box(m,s*8.3,y,16,.38,1.26,9.84,iron)
            for z in (17,24.65):
                p.tube([(s*8.42,y,z),(s*8.72,y,z)],.31,steel,7)
        box(m,s*5.9,20.07,16.43,2,.42,1.07,iron)
        box(m,s*5.9,20.34,16.57,1.5,.23,.7,(.24,.024,.009))
        for y in (5.8,13.5,17.7):
            scar(wear,rng,(s*8.31,y,17.02),(0,s*1.5,0),(0,0,.81),dust)
            scar(wear,rng,(s*7.8,y,25.94),(.58,0,0),(0,1.61,0),iron)
        for y in (-7,1.6):
            scar(wear,rng,(s*7.38,y,17.7),(0,s*.58,0),(0,0,1.54),rust)
    # Split wooden beam and two rope bindings on the driver's side.
    box(m,-8.84,11.9,19.21,1.32,14.37,2.09,(.148,.079,.036))
    for z in (19.76,20.5):
        p.tube([(-9.53,5.2,z),(-9.53,13,z+.21),(-9.53,18.52,z-.05)],.11,(.067,.03,.014),6)
    for at in (6.1,16.3):
        for k in range(3):
            y=at+.48*k
            p.tube([(-8,y,21.5),(-9.41,y,21.62),(-9.81,y+.09,21.2),(-9.73,y+.18,19.05),(-8,y+.23,18.92)],.24,rope,8)
    for z,w,a,b in [(29.35,5.4,-5.8,2.4),(21.33,5.1,-18,-9),(22.95,6.5,5.1,18.33)]:
        for x,y in [(-w,a+1),(w,b-1),(-w,b-1.7),(-2,a),(3.1,b)]:
            scar(wear,rng,(x,y,z),(1.32,0,0),(0,.69,0),rng.choice([iron,(.074,.037,.021),dust]))
    for x,y in [(-2.72,-14.1),(2.81,-15.4)]:
        scar(wear,rng,(x,y,21.35),(.78,0,0),(0,1.51,0),(.018,.014,.011))
    # Scraped rain gutters, door edging, sill and the folded bed seam.
    for s in (-1,1):
        box(m,s*7.45,-2.64,16,.28,10.1,.45,iron)
        box(m,s*7.42,-2.6,21.43,.24,10.1,.31,iron)
        box(m,s*7.39,-7.52,16,.21,.23,5.58,iron)
        box(m,s*8.31,11.65,22.18,.29,14.54,.32,navy)
        box(m,s*8.34,11.65,17.66,.35,14.5,.54,iron)
        box(m,s*8.4,13.54,18,.37,.78,7.62,navy)
        for z in (18.46,24.77):
            p.tube([(s*8.53,13.54,z),(s*8.72,13.54,z)],.32,steel,7)
        for y in (-3.7,1.32):
            p.tube([(3.95*s if s>0 else -2.1,y,29.48),(3.95*s if s>0 else -2.1,y,29.64)],.22,iron,7)
        for y in (-18.3,-11.4):
            scar(wear,rng,(s*5.4,y+.8,21.46),(.29,0,-s*.44),(0,1.52,0),iron)
        for y in (5.15,10.23,18.31):
            scar(wear,rng,(s*8.18,y,25.94),(.31,0,0),(0,1.6,0),steel)
        for y in (5.34,13.5,18.54):
            scar(wear,rng,(s*8.316,y,24.89),(0,s*.96,0),(0,0,.52),rust)
        p.tube([(s*6.34,-6.46,28.52),(s*6.63,-5.8,28.78),(s*6.58,2.54,28.78),(s*6.1,3.18,28.5)],.17,iron,8)
        p.tube([(s*6.42,-8.95,22.1),(s*5.87,-6.65,28)],.185,iron,8)
        p.tube([(s*5.17,-17.77,21.3),(s*5.18,-9.29,21.3)],.11,navy,6)
        box(m,s*6.64,-13.9,18.49,.61,8.95,.45,iron)
        for x in (2.7,5.9):
            scar(wear,rng,(s*x,19.74,25.88),(1.4,0,0),(0,.31,0),iron)
    # Exposed steel along torn edges, broken up in short sections.
    for x,y,z,w in [(-3,-6.19,29.36,2.1),(3.9,-6.17,29.36,1.37),(-.9,2.82,29.36,1.6),
                     (-3.5,-18.52,21.33,1.71),(1,-18.53,21.34,2.1),(-.4,-4.4,29.51,1.27)]:
        scar(wear,rng,(x,y,z),(w,0,0),(0,.41,0),iron)
    for x in (-6,6):
        box(m,x,20.09,21.65,.72,.26,3.74,navy)
        p.tube([(x,20.2,24.73),(x,20.42,24.73)],.32,steel,7)
    # Loading scrapes follow the bed ribs around the gun socket.
    bare=(.159,.136,.112)
    oxide=(.19,.069,.027)
    for x,y,w,l in [(-3.5,11,.92,2.9),(-2.9,14.25,.61,1.94),
                    (1.12,15.7,1.02,1.3),(3.49,12.7,.89,2.91),(.8,8.3,1.44,1.06)]:
        scar(wear,rng,(x,y,22.963),(w,0,0),(0,l,0),iron)
        scar(wear,rng,(x+.14,y-.21,22.974),(.52*w,0,0),(0,.8*l,0),bare)
    # Worn rolled edges, rusty wheel lips and dust kicked up at the sills.
    for s in (-1,1):
        for x,y,z,u,v in [(5.46,-2.7*s-1.4,29.37,.52,1.91),
                          (4.87,-13.5+s*1.36,21.36,.61,1.85)]:
            scar(wear,rng,(s*x,y,z),(u,0,0),(0,v,0),oxide)
            scar(wear,rng,(s*x,y+.58,z+.014),(.65*u,0,0),(0,v*.68,0),bare)
        for x,y,z,l in [(6.42,-15.8,18.1,1.8),(7.38,-5.7,16.89,1.54),
                        (8.31,9.43,18.65,1.94),(8.31,16.3,18.2,1.66)]:
            scar(wear,rng,(s*x,y,z),(0,l,0),(0,0,.84),(.161,.114,.076))
        scar(wear,rng,(s*6.96,-14+s*2.2,18.72),(0,1.79,0),(0,0,.22),oxide)
        scar(wear,rng,(s*8.31,16.67,24.99),(0,1.56,0),(0,0,.73),bare)
        for x,z,w,h,c in [(5.72,24.98,1.42,.64,oxide),(4.21,25.27,1.06,.41,bare),
                          (6.5,18.31,1.51,.97,dust),(2.53,16.62,2.16,.58,iron)]:
            scar(wear,rng,(s*x,20.009,z),(w,0,0),(0,0,h),c)
    scar(wear,rng,(-2.6,20.069,25.61),(2.08,0,0),(0,0,.24),oxide)
    # A rubbed patch below the tailgate lip, with the upper edge worn through.
    scar(wear,rng,(-2.25,20.025,23.72),(2.61,0,0),(0,0,1.06),rust)
    scar(wear,rng,(-1.8,20.042,24.06),(2.18,0,0),(0,0,.69),iron)
    scar(wear,rng,(3.4,20.022,17.65),(1.85,0,0),(0,0,1.08),(.15,.103,.064))
    scar(wear,rng,(3.76,-2.65,29.51),(.81,0,0),(0,1.47,0),iron)
    scar(wear,rng,(-1.56,1.36,29.52),(1.58,0,0),(0,.52,0),oxide)
    finish(m,'Panels',.78,.19,.135,drop)
    finish(p,'Fittings',.68,.34,0,drop)
    finish(wear,'Scuffs',.83,.24,0,drop)

if STEP=='pack': build_pack(False)
if STEP in ('preview','finish'):
    clearance()
    draw(STEP=='preview')
