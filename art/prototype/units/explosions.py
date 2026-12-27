"""Neutral fireballs. Use Pillow/numpy for reference and check. Queue Blender for
preview, 0, 72, 144, 220, 276 (one emission pass each), then pack.

Buildings and Aircraft use 0, building mini explosions use 220. Schrap
selects 276/220/72/144 via dword_46BC98 and also loads 144 directly.
Projectile impact handlers use 0x114 (276) for shells and rockets.
The 496 flame in that same Schrap list and Scar decals belong to effects.
"""
import sys, os, struct
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
D = K.R+'art/design/explosions/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
base = L.tab('MOBD')[22]
tables = {}
for t in range(0,L.u(base+4)-base,4):
    p = base+t
    if p in L.ptr or p+4 not in L.ptr:
        continue
    frames = []
    while p+4 in L.ptr:
        p += 4
        a = L.u(p)
        im = L.u(a+12)
        if L.h.get(im)!=b'TRPS':
            break
        w,h,buf,fl,_ = L.sprite(im)
        frames.append((im,*struct.unpack_from('<ii',L.d,a),np.frombuffer(buf,np.uint8).reshape(h,w)))
    if frames:
        tables[t] = frames

def reference(keys, small=False):
    from PIL import Image,ImageDraw,ImageFont
    cols = 8 if small else 4
    width = 150 if small else 800
    height = 145 if small else 1000
    cells = [(t,f,a) for t in keys for f,(_,x,y,a) in enumerate(tables[t])]
    img = Image.new('RGB',(width*cols,height*((len(cells)+cols-1)//cols)), '#756c60')
    draw=ImageDraw.Draw(img)
    for i,(t,f,a) in enumerate(cells):
        y,x=divmod(i,cols)
        h,w=a.shape
        s=min(120/max(h,w),4) if small else (12 if max(h,w)<20 else 6)
        z=Image.fromarray(np.where(a[:,:,None]>0,pal[a],[117,108,96]).astype('uint8')).resize((int(w*s),int(h*s)),0)
        img.paste(z,(x*width+(width-z.width)//2,y*height+(height-z.height)//2+8))
        draw.text((x*width+4,y*height+2),f'{t} / {f}',font=ImageFont.load_default(14 if small else 26))
    img.save(D+('survey.png' if small else 'original.png'))
if sys.argv[-1]=='survey':
    reference([t for t in tables if t<824 or t>=2084],True)
FIRE=(0,72,144,220,276)
if sys.argv[-1]=='reference':
    reference(FIRE)

O=K.R+'art/prototype/out/explosions_'
def bake(t,preview=False):
    import bpy
    from common import reset,camera,ground,render,SE,CE,PX
    from mathutils import Vector
    import bmesh
    sc=reset()
    sc.cycles.use_denoising=False
    sc.view_settings.view_transform='Raw'
    size=384 if preview else {0:768,72:512,144:352,220:224,276:224}[t]
    frames=[0,4,9,13] if preview else range(len(tables[t]))
    camera(sc,size,len(frames)//4*size/4+(size/4 if len(frames)%4 else 0),4)
    # Bake a multichannel emission pass. Two scales of turbulent fuel and a light pass.
    m=bpy.data.materials.new('plume')
    m.use_nodes=True
    nt=m.node_tree
    node=lambda n:nt.nodes.new('ShaderNode'+n)
    link=nt.links.new
    coord=node('Attribute')
    coord.attribute_name='flow'
    combine=node('CombineXYZ')
    for i,freq in enumerate([2.8,8.2]):
        noise=node('TexNoise')
        link(coord.outputs['Vector'],noise.inputs['Vector'])
        for k,v in [('Scale',freq),('Detail',5),('Roughness',.59),('Distortion',.52)]:
            noise.inputs[k].default_value=v
        link(noise.outputs[0],combine.inputs[i])
    light=node('VectorMath')
    light.operation='DOT_PRODUCT'
    link(node('NewGeometry').outputs['Normal'],light.inputs[0])
    light.inputs[1].default_value=(-.48,.15,.86)
    link(light.outputs['Value'],combine.inputs[2])
    em=node('Emission')
    link(combine.outputs[0],em.inputs[0])
    link(em.outputs[0],nt.nodes['Material Output'].inputs[0])
    bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=5,radius=1)
    bm.verts.index_update()
    u=np.array([v.co[:] for v in bm.verts])
    faces=np.array([[v.index for v in face.verts] for face in bm.faces])
    bm.free()
    rng=np.random.default_rng(127+t)
    lobes=[(0,0,-.12,.81)]
    for j in range(19):
        a=j*2.4
        r=.66 if j<12 else .38
        lobes.append((r*np.cos(a),r*np.sin(a),rng.uniform(-.22,.22) if j<12 else .42,rng.uniform(.30,.50)))
    waves=rng.normal(size=(3,18))*np.geomspace(3,38,18)
    amps=np.geomspace(.075,.011,18)
    for index,f in enumerate(frames):
        age=f/(len(tables[t])-1)
        centre=np.array(ground((index%4+.5)*size/4,(index//4+.5)*size/4))
        points=[]
        for j,(x,y,z,r) in enumerate(lobes):
            p=u*r+[x,y,z]
            displacement=np.sin(p@waves+j+age*np.linspace(3,12,18))@amps
            p=u*(r*(1+displacement[:,None])*(1.07-.24*age))+np.array([x,y,z])*(.82+.33*age)
            points.append(p)
        p=np.concatenate(points)
        xyz=centre+(p@np.array([[1,0,0],[0,SE,CE],[0,-CE,SE]]))*size*PX/12
        me=bpy.data.meshes.new('billows')
        me.from_pydata(xyz.tolist(),[],np.concatenate([faces+j*len(u) for j in range(len(lobes))]).tolist())
        me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
        att=me.attributes.new('flow','FLOAT_VECTOR','POINT')
        flow=p+[t*.07,-age*.64,age*.36]
        att.data.foreach_set('vector',flow.astype('f').ravel())
        me.materials.append(m)
        obj=bpy.data.objects.new('fire',me)
        sc.collection.objects.link(obj)
    render(sc,'explosions_%s.png'%('preview' if preview else t),3,True)

step=sys.argv[-1]
if step=='preview' or step.isdigit():
    bake(0 if step=='preview' else int(step),step=='preview')

def clip(x):
    return np.clip(x,0,1)

def blur(a,r):
    for axis in (0,1):
        b=np.swapaxes(a,axis,0)
        c=np.pad(b,((r+1,r),(0,0))).cumsum(0,dtype=float)
        a=np.swapaxes((c[2*r+1:]-c[:-2*r-1])/(2*r+1),axis,0)
    return a

def load(cell,t,f,src):
    """Develop the Cycles pass into premultiplied BGRA and additive light."""
    h,w=np.array(src.shape)*4
    pad=int(min(h,w)*.093)+5
    Y,X=np.mgrid[-pad:h+pad,-pad:w+pad]
    x,y=(X+.5)/w*2-1,(Y+.5)/h*2-1
    age=f/(len(tables[t])-1)
    hot=pal[src[src>0],1].mean()/229
    iy,ix=np.nonzero(cell[:,:,3]>.25)
    assert min(ix.min(),iy.min())>0 and max(ix.max(),iy.max())<len(cell)-1
    u=np.clip(((x*.87+1)*.5*np.ptp(ix)+ix.min()).astype(int),0,len(cell)-1)
    v=np.clip(((y*.87+1)*.5*np.ptp(iy)+iy.min()).astype(int),0,len(cell)-1)
    n,b,l,a=cell[v,u].transpose(2,0,1)
    n=(n-.5)*a
    b=(b-.5)*a
    r=max(2,int(min(h,w)*.036))
    # Broad original coverage guides breakup without carrying over pixel edges.
    guide=np.pad((src>0).repeat(4,0).repeat(4,1),pad)
    wisps=blur(blur(guide,2),2)
    guide=blur(blur(guide,r*2),r)
    rim=blur(blur(a,r),r)
    density=rim*.29+guide*.71+n*1.30+b*.76
    late=clip(1-hot*5)
    alpha=clip((density-.405-late*.12)*(5-2*late))*(1-.66*late)
    alpha*=clip(.16+guide*6)*clip((1.095-np.maximum(abs(x),abs(y)))*12)
    alpha=np.maximum(alpha,late*blur(wisps*(.24+.76*clip(.39+2*n+b)),2)*.56)
    radial=np.sqrt(x*x+y*y)
    folds=abs(n+.34*b)
    heat=(hot*1.02-.16 + .26*(.54-radial) + y*.18 + n*1.39 + b*.85
          +.18*np.exp(-folds*75) + .18*(l-.45) - .32*(1-rim))
    heat+=hot*(.31-.42*radial+.19*y)+.07*hot**5-.26*late
    heat-=.35*(1-guide)
    peak=max(pal[a[a>0],1].mean() for *_,a in tables[t])/229
    heat+=.06*clip(1-(peak-hot)*65)
    levels=[-.2,.02,.14,.30,.49,.70,.90,1.10,1.32]
    colors=[[36,29,26],[61,39,29],[119,38,14],[211,49,5],[255,100,6],
            [255,164,13],[255,211,47],[255,247,147],[255,255,246]]
    rgb=np.stack([np.interp(heat,levels,c) for c in zip(*colors)],-1)
    rgb+=(clip(1-heat*4)*(l*43+n*110+b*70-6))[:,:,None]
    rgb=np.clip(rgb,0,255)*alpha[:,:,None]
    bloom=blur(blur(clip(heat*2)*alpha,2*r),r)
    glow=clip((hot-.30)*2)*bloom*86
    glow[glow<6]=0
    # Ballistic embers stay on the same ray as the plume expands.
    rng=np.random.default_rng(981+t)
    for angle,speed,life in rng.uniform([0,.84,.39],[6.283,1.19,.92],(46,3)):
        if age>=life:
            continue
        c,s=np.cos(angle),np.sin(angle)
        radius=speed*(.76+.57*age)
        dx=x-c*radius
        dy=y-s*radius-.13*age**2
        half=max(1.2,min(h,w)*.0042)
        q=((dx*c+dy*s)*min(h,w)/(half*5))**2+((dx*s-dy*c)*min(h,w)/(half*1.35))**2
        spark=clip(1-q)*clip((life-age)*6)
        glow+=spark*355
    edge=clip(np.minimum(1.16-abs(x),1.16-abs(y))*17)
    glow*=edge
    glow[glow<6]=0
    rgb*=edge[:,:,None]
    alpha*=edge
    rgb+=glow[:,:,None]*[1,.47,.092]
    alpha=np.maximum(alpha,(glow>=6)*(8/255))
    out=np.zeros((*alpha.shape,5),np.uint8)
    out[:,:,:3]=np.clip(rgb[:,:,::-1],0,255)
    out[:,:,3]=np.round(alpha*255)
    out[out[:,:,3]<7]=0
    return np.pad(out,((4,4+(-pad*2)%4),(4,4+(-pad*2)%4),(0,0))),pad+4

def pack():
    import bpy
    from hdpack import Pack
    pack=Pack()
    # Pack.add expects a direction lookup. Provide one virtual slot per direct table.
    read=pack.L.u
    pack.L.u=lambda addr: base+(-addr-1) if addr<0 else read(addr)
    for t in FIRE:
        im=bpy.data.images.load(O+str(t)+'.png')
        im.colorspace_settings.name='Non-Color'
        w,h=im.size
        a=np.empty(w*h*4,'f')
        im.pixels.foreach_get(a)
        a=a.reshape(h,w,4)[::-1]
        size=w//4
        for f,(_,ox,oy,src) in enumerate(tables[t]):
            y,x=divmod(f,4)
            px,pad=load(a[y*size:(y+1)*size,x*size:(x+1)*size],t,f,src)
            # Align subpixel padding to the four-pixel grid.
            k=(-pad)%4
            px=np.pad(px,((k,(-k)%4),(k,(-k)%4),(0,0)))
            pack.add('explosions',22,-base-t-1,0,f,px,0,0,
                     (px.shape[1]//4,px.shape[0]//4),(ox+(pad+k)//4,oy+(pad+k)//4))
    assert len(pack.found)==69 and len(pack.blob)<39997000
    pack.save('explosions')
if step=='pack':
    pack()

def unpack(name):
    blob=open(K.R+'bin/HD/'+name+'.hds','rb').read()
    n=struct.unpack_from('<I',blob,12)[0]
    data={}
    for i in range(n):
        *key,x,y,w,h,p=struct.unpack_from('<4I4iI',blob,20+i*36)
        px=np.frombuffer(blob,'B',4*w*h,p).reshape(h,w,4)
        if name=='explosions':
            assert not any(blob[p+4*w*h:p+5*w*h])
        data[tuple(key)]=(x,y,px[:,:,[2,1,0,3]])
    return data

def composite(canvas,px,x,y):
    h,w=px.shape[:2]
    bg=canvas[y:y+h,x:x+w]
    assert bg.shape[:2]==(h,w)
    bg[:]=np.minimum(255,px[:,:,:3]+bg.astype('f')*(1-px[:,:,3:]/255))

def check():
    from PIL import Image, ImageDraw, ImageFont
    hd=unpack('explosions')
    truck=list(unpack('pickup').values())[3]
    sand=(191,153,104)
    sizes={0:(800,800,310,545),72:(600,460,365,284),144:(400,360,145,224),
           220:(244,240,120,140),276:(300,270,165,155)}
    def pair(t,f,mode=0):
        i,x,y,src=tables[t][f]
        w,h,hashval=K.raw_hash(L,i)
        dx,dy,px=hd[hashval,w,h,L.u(i+4)&1]
        W,H,X,Y=sizes[t]
        bg=np.full((H,W,3),sand,np.uint8)
        if mode==1:
            rng=np.random.default_rng(555)
            bg[:]=np.clip([82,114,50]+rng.normal(0,15,(H,W,1)),0,255)
        if mode==2:
            car=truck[2]
            composite(bg,car,X-car.shape[1]//2,Y-car.shape[0]//2)
        left=bg.copy()
        a=src.repeat(4,0).repeat(4,1)
        X-=4*x
        Y-=4*y
        left[Y:Y+h*4,X:X+w*4][a>0]=pal[a[a>0]]
        composite(bg,px,X+dx,Y+dy)
        return Image.fromarray(np.hstack([left,bg]))
    img=Image.new('RGB',(1600,1600),sand)
    draw=ImageDraw.Draw(img)
    def tile(t,f,x,y,w,h,mode=0):
        z=pair(t,f,mode)
        z.thumbnail((w,h),Image.Resampling.LANCZOS)
        img.paste(z,(x+(w-z.width)//2,y))
        draw.text((x+3,y+1),f'{t}/{f}',fill='#38251b',font=ImageFont.load_default(12))
    for f in range(16):
        tile(0,f,f%4*400,f//4*184,400,184)
        tile(72,f,f%4*320,736+f//4*122,320,122)
    for j,f in enumerate([0,5,10,14]):
        tile(0,f,1280,736+j*122,320,122,1+j%2)
    for j,t in enumerate(FIRE[2:]):
        for f in range(len(tables[t])):
            tile(t,f,(f%7)*228,1224+j*125+f//7*62,228,62)
    img.save(D+'check.jpg',quality=96,subsampling=0)
    seq=[]
    for f in range(16):
        page=Image.new('RGB',(960,920),sand)
        for t,x,y,w,h in [(0,0,0,960,480),(72,0,480,600,230),(144,0,710,466,210),
                          (220,600,480,360,230),(276,466,710,494,210)]:
            if f<len(tables[t]):
                z=pair(t,f)
                z.thumbnail((w,h),Image.Resampling.LANCZOS)
                page.paste(z,(x,y))
        seq.append(page)
    seq[0].save(D+'check.gif',save_all=True,append_images=seq[1:],loop=0,
                duration=[70,60,70]*5+[70],disposal=2)
    for f in (4,5,6,12,14,15):
        pair(0,f).crop((800,0,1600,800)).resize((480,480)).save(O+str(f)+'_detail.png')
if step=='check':
    check()
