"""Neutral projectiles. Run original with Blender Python, preview and pack via the Blender queue."""
import os, sys, struct, glob, math, subprocess
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K

DESIGN = K.R + 'art/design/projectiles/'
PACK = K.R + 'bin/HD/projectiles.hds'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
groups = [(2,0x184,0x238),(4,0x6fc,0x704),(5,0x444,0x4f8),(16,0x444,0x538),
          (38,0x484,0x538),(60,0x484,0x578),(63,0x4c4,0x4dc),(77,0x284,0x284),(83,0x184,0x1b0)]

def frames():
    for m,a,b in groups:
        n = 2 if m in (16,60) else 1
        directional = m in (2,5,16,38,60)
        for off in range(a,b+1,4):
            ptr = L.tab('MOBD')[m]+off
            if ptr not in L.ptr:
                continue
            d,f = divmod((off-a)//4,n+2) if directional else (0,(off-a)//4)
            frame = L.u(ptr)
            ox,oy,_,image = struct.unpack_from('<4i',L.d,frame)
            w,h,px,flags,_ = L.sprite(image)
            key = K.raw_hash(L,image)[2],w,h,flags&1
            yield m,off,d,f,ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),key

F = list(frames())
digits = ['75557','26227','71747','71717','55711','74717','74757','71222',
          '75757','75717','25755','65656','74447','65556','74647','74644','00000','00124']
def label(canvas,x,y,s):
    for c in s:
        for j,row in enumerate(digits['0123456789ABCDEF /'.index(c)]):
            for i in range(3):
                if int(row)&(4>>i):
                    canvas[y+j*2:y+j*2+2,x+i*2:x+i*2+2]=40
        x+=8

def original():
    w,h=160,160
    pic=np.full((h*17+352,w*8,3),(199,175,137),np.uint8)
    for i,(m,t,d,f,ox,oy,p,k) in enumerate(F):
        x,y=i%8*w,i//8*h
        if i>=128: y+=176
        label(pic,x+6,y+5,f'{m:02X} {t:03X}/{f:X}')
        a=pic[y+20:y+20+8*len(p),x+4:x+4+8*p.shape[1]]
        q=p.repeat(8,0).repeat(8,1)
        a[q>0]=PAL[q[q>0]]
    K.png(DESIGN+'original.png',pic.shape[1],pic.shape[0],pic.tobytes())

if sys.argv[-1]=='original':
    for m,_,_ in groups:
        l=[p for mm,*_,p,k in F if mm==m]
        print(m,len(l),np.max([p.shape for p in l],0),sorted(set(b''.join(p.tobytes() for p in l))))
    original()

# Local X runs from tail to nose. The other two coordinates span a cross section.
steel=(.23,.225,.22)
light=(.43,.44,.45)
iron=(.067,.071,.082)
black=(.014,.018,.026)
blue=(.018,.16,.56)
cord=(.32,.16,.052)
def model(m):
    verts,faces,colors=[],[],[]
    def rings(rs,c):
        n=len(rs[0])
        for a,b in zip(rs,rs[1:]):
            j=len(verts)
            verts.extend(a+b)
            for i in range(n):
                k=(i+1)%n
                faces.append((j+i,j+k,j+n+k,j+n+i))
                colors.append(c)
    def lathe(c,*profile,y=0,z=0,ripple=0):
        rings([[(x,y+r*math.cos(a)*(1+ripple*math.cos(12*a)),
                   z+r*math.sin(a)*(1+ripple*math.cos(12*a)))
                for a in np.arange(72 if ripple else 24)*math.tau/(72 if ripple else 24)]
               for x,r in profile],c)
    def band(c,x,end,r):
        lathe(c,(x,0),(x,r*.86),(x+.05,r),(end-.05,r),(end,r*.86),(end,0))
    def vanes(c,x,l,r,h,w):
        for sign in (-1,1):
            outline=[(x,r),(x-.13,h),(x+.26*l,h),(x+l,r)]
            a=[(u,v*sign,-w) for u,v in outline]
            b=[(u,v*sign,w) for u,v in outline]
            rings([a,b],c)
            j=len(verts)-8
            faces.extend([tuple(range(j,j+4)),tuple(range(j+4,j+8))])
            colors.extend([c,c])
    if m==2:
        lathe(steel,(0,0),(0,.68),(.8,.93),(7,.93),(9.2,.62),(10,0))
        band(iron,0,.7,.78)
        band(light,6.6,7,.96)
        vanes(steel,1.2,2.7,.53,1.86,.2)
    elif m==4:
        lathe((.009,.57,.001),*[(math.sin(t),math.cos(t)) for t in np.linspace(-math.pi/2,math.pi/2,21)])
        lathe((.16,.94,.005),(-.68,0),(-.47,.22),(-.26,0),y=.35,z=.79)
    elif m==5:
        band((.023,.013,.008),0,10.5,.42)
        vanes(blue,.17,2.65,.15,1.49,.13)
        band(cord,2.1,2.51,.49)
        band(cord,9.58,10.13,.48)
        lathe((.69,.61,.45),(10,.26),(10.15,.72),(12,0))
    elif m==16:
        band(iron,0,1.2,1.04)
        lathe(steel,(.5,.9),(1.1,1.2),(3.35,1.2),(4.9,.68),(8.8,.68))
        vanes(blue,.15,4.55,.65,3.4,.21)
        band(blue,.9,3,1.25)
        for x in (3.4,3.82):
            band(cord,x,x+.33,1.23-(x-3.4)*.29)
        lathe(light,(7.15,.62),(7.55,1.25),(9.55,1.25),(10.7,.63),(12,0))
        band(iron,7.4,7.87,1.28)
    elif m==38:
        for i,c in enumerate([(.38,.006,.002),(.93,.019,.001),(1,.19,.001),(1,.82,.012)]):
            band(c,i*1.5,i*1.5+1.51,.93)
    elif m==60:
        lathe(light,(0,0),(0,.75),(1,.94),(5.2,.94),(6.48,.59),(7,0))
        band(iron,0,.52,.84)
        band(steel,4.38,4.86,.99)
        vanes(light,.83,1.89,.56,1.96,.17)
    elif m==63:
        band(black,0,3.23,.97)
        band(iron,2.24,2.74,1)
        band(black,3.2,4,.5)
    elif m==77:
        for i,c in enumerate([(.82,.006,0),(1,.065,0),(1,.32,0),(1,.76,.01)]):
            r=2.48-.59*i
            lathe(c,(-r,0),(-r*.84,r*.56),(0,r),(r*.84,r*.56),(r,0),z=i*1.78)
    elif m==83:
        lathe((.38,.411,.46),(0,0),(.25,2.5),(1.35,5),(3.4,6.95),(6,7.76),
              (8.4,7.53),(10,6.85),(10,0),ripple=.024)
        lathe(iron,(9.55,7.09),(10,6.94),(10.38,6.6),(10.38,0),ripple=.024)
        for a in np.arange(10)*math.tau/10:
            rings([[(x,r*math.cos(a)+.21*math.cos(b),r*math.sin(a)+.21*math.sin(b))
                    for b in np.arange(8)*math.tau/8] for x,r in [(10,6.74),(20,1.8)]],black)
        band(iron,18.5,21,1.72)
        lathe(black,(19,0),(19,2.15),(22,2.64),(26,4.76),(32,4.76),(35,3.65),(37,1),(37,0))
        vanes(black,19.6,5,1.7,4.35,.56)
        band((.044,.048,.061),26,27,4.84)
        band(iron,36.65,39,.83)
    return np.array(verts),faces,colors

def bounds(mask):
    y,x=np.where(mask)
    lo=np.array([x.min(),y.min()])
    hi=np.array([x.max(),y.max()])+1
    return (hi+lo)/2,hi-lo

def flame(m,p):
    return np.isin(p,[168,172]) if m in (16,60) else np.zeros_like(p,bool)

def pose(row,geo):
    m,t,d,f,ox,oy,p,k=row
    v=geo.copy()
    center,size=bounds((p!=0)&~flame(m,p))
    # Tables alternate right and left around the north-south axis.
    angle=90-22.5*((d+1)//2)*(1 if d%2 or d==0 else -1)
    if m==63:
        angle=[90,153,180,236,270,153,180][f]
    if m==83:
        angle=-90
        tilt=[-2.5,0,2.5,4,6.5,8.5,6.5,4,2.5,-2.5,-4,-6.5][f]
        v[:,1]+=tilt*(v[:,0]-6)/32
    a=math.radians(angle)
    v[:,:2]=v[:,:2]@np.array([[math.cos(a),-math.sin(a)],[-math.sin(a),-math.cos(a)]])
    v[:,:2]-=(v[:,:2].min(0)+v[:,:2].max(0))/2
    v[:,:2]*=size/np.ptp(v[:,:2],axis=0)
    if m==4:
        v[:,2]*=size[0]/2
    return v,center

CELL=48
SAMPLES=[7,18,26,49,74,97,117,122,124]
def draw(indices,step):
    import common as C
    import bpy
    sc=C.reset()
    models={m:model(m) for m,_,_ in groups}
    cols=3 if step=='preview' else 15
    scale=10 if step=='preview' else 4
    materials={}
    for j,i in enumerate(indices):
        row=F[i]
        m,t,d,f,x,y,p,key=row
        geo,faces,colors=models[m]
        v,center=pose(row,geo)
        if step=='preview':
            v*=36/max(np.ptp(v[:,:2],axis=0))
            center=np.array([x,y])
        u,w,z=v.T
        sx=u+CELL*(j%cols+.5)+center[0]-x
        sy=w+CELL*(j//cols+.5)+center[1]-y-(14 if m==83 and step!="preview" else 0)
        points=np.stack((sx,-sy*C.SE-z*C.CE,-sy*C.CE+z*C.SE),axis=1)*C.PX
        obj=C.mesh_object(str(i),points,faces,smooth=False)
        unique=list(dict.fromkeys(colors))
        for color in unique:
            if color not in materials:
                mat=bpy.data.materials.new(str(color))
                mat.use_nodes=True
                b=mat.node_tree.nodes.get('Principled BSDF')
                b.inputs['Base Color'].default_value=(*color,1)
                b.inputs['Roughness'].default_value=.26 if m==4 else .52
                if m in (38,77,4):
                    b.inputs['Emission Color'].default_value=(*color,1)
                    b.inputs['Emission Strength'].default_value=.72 if m!=4 else .24
                materials[color]=mat
            obj.data.materials.append(materials[color])
        obj.data.polygons.foreach_set('material_index',np.array([unique.index(c) for c in colors],np.int32))
    C.camera(sc,CELL*cols,CELL*math.ceil(len(indices)/cols),scale)
    C.render(sc,'projectiles_'+step+'.png',8 if step=='preview' else 20,True)

if sys.argv[-1] in ('preview','render'):
    draw(SAMPLES if sys.argv[-1]=='preview' else range(len(F)),sys.argv[-1])

def entries(path):
    with open(path,'rb') as file:
        magic,version,scale,count,team=struct.unpack('<4s4I',file.read(20))
        assert (magic,version,scale)==(b'KHDS',1,4),path
        data=[struct.unpack('<4I4iI',file.read(36)) for _ in range(count)]
        return {r[:4]:r[4:] for r in data}

def conflicts():
    keys={row[-1] for row in F}
    others=sorted(set(glob.glob(K.R+'bin/HD/*.hds'))-{PACK})
    for path in others:
        overlap=keys.intersection(entries(path))
        assert not overlap,(path,overlap)
    print(len(others),'packs checked',len(keys),'unique keys')

def load_sheet(step):
    import bpy
    from common import OUT
    im=bpy.data.images.load(os.path.join(OUT,'projectiles_'+step+'.png'))
    w,h=im.size
    px=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(h,w,4)[::-1].copy()

def design():
    im=load_sheet('preview')
    pic=im[:,:,:3]*im[:,:,3:]+.82*(1-im[:,:,3:])
    with open(DESIGN+'sheet.png','xb') as file:
        pass
    K.png(DESIGN+'sheet.png',len(pic),len(pic),(pic*255).astype(np.uint8).tobytes())

def pack():
    from hdpack import Pack
    conflicts()
    pack=Pack()
    refs={L.u(o):o for o in L.ptr}
    sheet=load_sheet('render')
    n=CELL*4
    Y,X=np.mgrid[:n,:n]+.5
    for i,(m,t,d,f,x,y,p,key) in enumerate(F):
        if key in pack.found:
            continue
        ax,ay=24,10 if m==83 else 24
        c=sheet[(i//15)*n:(i//15+1)*n,(i%15)*n:(i%15+1)*n]
        a=c[:,:,3:]
        rgb=c[:,:,:3]
        mask=np.zeros_like(a)
        if m in (5,16):
            mask[:,:,0]=np.clip((rgb[:,:,2]-rgb[:,:,0]-.15)*3.8,0,1)*(a[:,:,0]>.05)
        rgb=rgb*a
        fire=flame(m,p)
        if fire.any():
            center,size=bounds(fire)
            cx,cy=(center+[ax-x,ay-y])*4
            r=np.hypot((X-cx)/(size[0]*2),(Y-cy)/(size[1]*2))
            alpha=np.clip((1-r)*7,0,1)+.18*np.exp(-2*r*r)
            # The small pulse sometimes leaves a one-pixel gap at the nozzle.
            # Keep its core where it was and fade a warm halo toward the tail.
            if m==16 and f==1:
                direction=bounds((p!=0)&~fire)[0]-center
                dx,dy=direction/np.linalg.norm(direction)
                along=(X-cx)*dx+(Y-cy)*dy
                cross=(X-cx)*dy-(Y-cy)*dx
                alpha+=.48*np.exp(-((along-5)/4.8)**2-(cross/2.6)**2)
            alpha=np.minimum(1,alpha)[:,:,None]
            heat=np.stack([np.ones_like(r),np.clip(1.95-1.7*r,.29,1),np.clip(1.81-2.23*r,0,1)],2)
            rgb+=(1-a)*alpha*heat
            a+=(1-a)*alpha
        out=np.rint(np.concatenate((rgb[:,:,::-1],a,mask),2).clip(0,1)*255).astype(np.uint8)
        base=L.tab("MOBD")[m]
        target=base+t-4*(f+1)
        if target not in refs:
            # Bomber loads its animation directly. Give Pack.add an indirect
            # lookup in the private in-memory copy only.
            assert m==83 and target==base+0x180
            refs[target]=len(pack.L.d)
            pack.L.d+=struct.pack("<I",target)
        table=refs[target]-base
        # Limit even the reconstruction filter fringe to the original bounds.
        mid,span=bounds(p>0)
        mx,my=(mid+[ax-x,ay-y])*4
        out[(abs(X-mx)>span[0]*2)|(abs(Y-my)>span[1]*2)]=0
        pack.add('projectiles',m,table,d,f,out,0,0,(CELL,CELL),(ax,ay))
    assert set(pack.found)=={row[-1] for row in F}
    pack.save('projectiles')

if sys.argv[-1]=='pack':
    pack()
    if not os.path.exists(DESIGN+'sheet.png'):
        design()

def check():
    conflicts()
    data=open(PACK,'rb').read()
    directory=entries(PACK)
    assert set(directory)=={row[-1] for row in F}
    pic=np.full((13*91+2*186,9*176,3),(202,174,129),np.uint8)
    errors=[]
    for i,(m,t,d,f,ox,oy,p,key) in enumerate(F):
        x,y,w,h,pos=directory[key]
        px=np.frombuffer(data,np.uint8,5*w*h,pos)
        mask=px[4*w*h:]
        c=px[:4*w*h].reshape(h,w,4)
        assert bool(mask.any())==(m in (5,16)),(m,t)
        assert np.all(c[:,:,:3]<=c[:,:,3:])
        center,size=bounds(p>0)
        offset=np.array([x+w/2,y+h/2])/4-center
        assert w<=4*size[0] and h<=4*size[1]
        errors.append(np.abs(offset).max())
        if errors[-1]>.5:
            print('offset',hex(m),hex(t),offset)
        j=i//9
        left=176*(i%9)
        top=min(j,13)*91+max(0,j-13)*186
        label(pic,left+4,top+2,f'{m:02X} {t:03X}/{f:X}')
        anchor=np.array([left+44,top+15])+np.rint([0,(164 if j>=13 else 74)/2]-(center-[ox,oy])*4).astype(int)
        x0,y0=anchor-np.array([ox,oy])*4
        q=p.repeat(4,0).repeat(4,1)
        yy,xx=np.nonzero(q)
        pic[y0+yy,x0+xx]=PAL[q[yy,xx]]
        dest=pic[y0+y:y0+y+h,x0+88+x:x0+88+x+w]
        dest[:]=np.rint(c[:,:,2::-1]+dest*(1-c[:,:,3:]/255)).clip(0,255)
    print('max offset',max(errors))
    fn=K.R+'art/prototype/out/projectiles_check.png'
    K.png(fn,pic.shape[1],pic.shape[0],pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',fn,'--out',DESIGN+'check.jpg'],check=True)
    assert max(errors)<=.5

if sys.argv[-1]=='check':
    check()
