"""Parts, paint, shots and check pictures for the walking robots (Sentinel Droid, Mech, GORT).

Lengths are original game pixels: X across (positive on the robot's left), Y along with the front negative, Z up.
A part is built once in its own coordinates, so that rust and chips stay where they are when a limb moves.
"""
import glob, math, os, struct, subprocess
import numpy as np
import kknd_assets as K

blue=np.array((.011,.078,.31))
deep=np.array((.007,.037,.14))
bare=np.array((.088,.082,.076))
rusty=np.array((.17,.066,.026))
dust=np.array((.2,.142,.09))
black=np.array((.013,.013,.014))
iron=np.array((.10,.093,.087))
steel=np.array((.235,.222,.207))
pale=np.array((.33,.315,.295))

def noise(p,size,seed):
    """Smooth noise from 0 to 1 at the points p."""
    q=np.asarray(p,float)/size+1000
    i=np.floor(q).astype(np.int64); f=q-i; f=f*f*(3-2*f); total=0
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                a=(i+(dx,dy,dz)).astype(np.uint64)
                h=(a[:,0]*np.uint64(73856093)^a[:,1]*np.uint64(19349663)^a[:,2]*np.uint64(83492791)^np.uint64(seed*2654435761%2**32))&np.uint64(0xffffffff)
                h=(h*np.uint64(1597334677)^(h>>np.uint64(15)))&np.uint64(0xffffffff)
                h=(h*np.uint64(3812015801)&np.uint64(0xffffffff))/2**32
                total=total+h*np.abs(1-dx-f[:,0])*np.abs(1-dy-f[:,1])*np.abs(1-dz-f[:,2])
    return total

def paint(seed,c=blue,low=-99,wear=0.):
    """Paint with a few large chips and dust below the height low; a function of the points."""
    def f(p):
        q=np.array(c)*(.84+.32*noise(p,5,seed))[:,None]
        n=.62*noise(p,3.1,seed+1)+.38*noise(p,1.1,seed+2)+wear
        m,r=np.clip((n-.69)*26,0,1)[:,None],np.clip((n-.745)*30,0,1)[:,None]
        q=q*(1-m)+bare*1.25*m; q=q*(1-r)+rusty*r
        d=np.clip((low-p[:,2]+2.4*(noise(p,2.2,seed+3)-.5))/2.6,0,.8)[:,None]
        return q*(1-d)+dust*d
    return f

def metal(seed,c=steel,low=-99,rust=.76):
    def f(p):
        q=np.array(c)*(.8+.4*noise(p,2.4,seed))[:,None]
        r=np.clip((noise(p,1.7,seed+5)-rust)*9,0,.75)[:,None]; q=q*(1-r)+rusty*r
        d=np.clip((low-p[:,2]+2.4*(noise(p,2.2,seed+3)-.5))/2.6,0,.7)[:,None]
        return q*(1-d)+dust*d
    return f

def faces(rows,cols,caps=True):
    f=[(r*cols+c,r*cols+(c+1)%cols,(r+1)*cols+(c+1)%cols,(r+1)*cols+c) for r in range(rows-1) for c in range(cols)]
    return f+[tuple(range(cols))[::-1],tuple(range((rows-1)*cols,rows*cols))] if caps else f

def dense(rows,step=.6):
    """More rings between those that are far apart along the axis."""
    r=[rows[0]]
    for a,b in zip(rows[:-1],rows[1:]):
        n=1+min(80,int(abs(b[0]-a[0])/step)); r+=[tuple(p+(q-p)*k/n for p,q in zip(a,b)) for k in range(1,n+1)]
    return r

class Part:
    def __init__(s): s.v,s.f,s.c,s.n=[],[],[],0
    def add(s,v,f,c):
        v=np.asarray(v,float)
        s.f+=[tuple(i+s.n for i in q) for q in f]; s.v.append(v); s.n+=len(v)
        s.c.append(np.broadcast_to(np.asarray(c(v) if callable(c) else c,float),v.shape))
    def flat(s,v,f,c,step=.65):
        """Flat faces. Paint sits on the vertices, so faces with four corners get a grid of their own."""
        v=np.asarray(v,float); rest=[]
        for q in f:
            if len(q)!=4 or not callable(c): rest.append(q); continue
            a,b,d,e=v[list(q)]; n=1+min(60,int(max(np.linalg.norm(b-a),np.linalg.norm(d-e))/step)); m=1+min(60,int(max(np.linalg.norm(e-a),np.linalg.norm(d-b))/step))
            x,y=np.linspace(0,1,n+1)[None,:,None],np.linspace(0,1,m+1)[:,None,None]
            s.grid((a*(1-x)+b*x)*(1-y)+(e*(1-x)+d*x)*y,(m+1,n+1),c)
        if rest: s.add(v,rest,c)
    def lathe(s,rows,c,n=40,power=2.,centre=(0,0),flat=(1,1),seams=()):
        """Rings along Z: (z, radius) or (z, radius, x, y). power above 2 makes the section square, seams are heights with a dark joint."""
        a=np.arange(n)*2*math.pi/n+math.pi/n
        u=np.stack([np.sign(np.cos(a))*np.abs(np.cos(a))**(2/power),np.sign(np.sin(a))*np.abs(np.sin(a))**(2/power)],-1)
        v=[]
        if callable(c): rows=dense([(*q,0,0)[:4] for q in rows])
        for q in rows:
            z,r=q[:2]; x,y=q[2:] if len(q)>2 else (0,0)
            v.append(np.column_stack([u[:,0]*r*flat[0]+x+centre[0],u[:,1]*r*flat[1]+y+centre[1],np.full(n,z)]))
        s.add(np.concatenate(v),faces(len(rows),n),lines(c,seams,2) if seams else c)
    def ball(s,at,r,c,n=28):
        r=np.broadcast_to(np.asarray(r,float),3)
        t=np.linspace(0,math.pi,n//2+1)[1:-1]
        a=np.arange(n)*2*math.pi/n
        v=np.concatenate([np.column_stack([math.sin(q)*np.cos(a),math.sin(q)*np.sin(a),np.full(n,-math.cos(q))]) for q in t])
        s.add(v*r+at,faces(len(t),n),c)
    def box(s,lo,hi,c,cut=.35):
        """A block with cut edges, like plate(), closed below."""
        (a,b,z),(d,e,t)=lo,hi; k=min(cut,(d-a)*.3,(e-b)*.3,(t-z)*.45); rows=[]
        for h,i in ((z,k),(z+k,0),(t-k,0),(t,k)):
            x0,x1,y0,y1=a+i,d-i,b+i,e-i; q=min(cut,(x1-x0)*.3,(y1-y0)*.3)
            rows+=[(x0+q,y0,h),(x1-q,y0,h),(x1,y0+q,h),(x1,y1-q,h),(x1-q,y1,h),(x0+q,y1,h),(x0,y1-q,h),(x0,y0+q,h)]
        s.flat(rows,faces(4,8),c)
    def rod(s,a,b,r,c,n=16):
        """Round rod from a to b; r one radius or a list of (place from 0 to 1, radius)."""
        a,b=np.asarray(a,float),np.asarray(b,float); w=b-a; l=np.linalg.norm(w); w/=l
        rows=[(0,r),(1,r)] if isinstance(r,(int,float)) else r
        if callable(c): rows=dense(rows,.7/l)
        u=np.cross(w,(0,0,1) if abs(w[2])<.9 else (1,0,0)); u/=np.linalg.norm(u); v=np.cross(w,u); t=np.arange(n)*2*math.pi/n
        s.add(np.concatenate([a+w*l*k+q*(np.outer(np.cos(t),u)+np.outer(np.sin(t),v)) for k,q in rows]),faces(len(rows),n),c)
    def bolt(s,at,to=(0,0,1),r=.36,c=pale):
        at,to=np.asarray(at,float),np.asarray(to,float); s.rod(at-to*.2,at+to*.28,[(0,r),(.7,r),(1,r*.6)],c,8)
    def grid(s,v,shape,c):
        n,m=shape; s.add(np.asarray(v).reshape(-1,3),[(i*m+j,i*m+j+1,i*m+m+j+1,i*m+m+j) for i in range(n-1) for j in range(m-1)],c)
    def put(s,part,at=(0,0,0),turn=None):
        """A finished part, turned (matrix with the new axes as columns) and moved."""
        v=np.concatenate(part.v); s.f+=[tuple(i+s.n for i in q) for q in part.f]
        if turn is not None: v=v@np.asarray(turn).T
        s.v.append(v+at); s.c.append(np.concatenate(part.c)); s.n+=len(v); return s
    def mirrored(s):
        """The same for the other side, with chips of its own place."""
        r=Part(); r.v=[np.concatenate(s.v)*(-1,1,1)]; r.f=[q[::-1] for q in s.f]; r.c=[np.concatenate(s.c)]; r.n=s.n; return r

def lines(c,at,axis,wide=.24):
    """Dark joints between plates at these places along an axis."""
    def f(p):
        q=c(p) if callable(c) else np.broadcast_to(np.asarray(c,float),p.shape)
        k=np.clip(1-np.min([np.abs(p[:,axis]-a) for a in at],0)/wide,0,1)[:,None]*.75
        return q*(1-k)+black*k
    return f

def limb(a,b,side=(1,0,0)):
    """Axes for a part that is built along +Z: Z from a to b, X as near as possible to side."""
    z=np.asarray(b,float)-a; z/=np.linalg.norm(z); y=np.cross(z,side); y/=np.linalg.norm(y)
    return np.column_stack([np.cross(y,z),y,z])

# ---- in Blender

def finish(part,name,rough=.55,metallic=.15,bevel=0):
    from common import PX,Matrix
    from rifleman import coloured_mesh,cloth_material
    ob=coloured_mesh(name,np.concatenate(part.v),part.f,np.concatenate(part.c),cloth_material(name,rough,metallic),Matrix.Scale(PX,4),True)
    ob.data.set_sharp_from_angle(angle=math.radians(38))
    return ob

PIXELS = 4.2e6     # largest picture: denoising a whole sheet of a walk at once takes 16 GB

def sheet(name,builds,cell,anchor,cols,scale=4,samples=24,shadow=True,tall=False):
    """builds: for each cell (function that builds, key, heading in radians, offset on the screen, height). Cells with the same key share their mesh.
    Written as name_0.png, name_1.png, ... with whole rows each, see sheets()."""
    from common import reset,camera,render,ground,mesh_object,short_shadows,PX,Vector
    from vehicles import place
    (cw,ch),(ax,ay)=cell,anchor; band=cols*max(1,int(PIXELS/(cols*cw*ch*scale*scale)))
    first=int(os.environ.get('FROM',0))      # go on after an interruption
    for old in [] if first else glob.glob(K.R+f'art/prototype/out/{name}_[0-9]*.png'): os.remove(old)
    for k in range(first*band,len(builds),band):
        sc=reset(); some=builds[k:k+band]
        sc.cycles.denoising_use_gpu=True
        if tall: short_shadows()
        todo={}
        w,h=cols*cw,(len(some)+cols-1)//cols*ch
        for i,(f,key,a,(x,y),z) in enumerate(some):
            todo.setdefault(key,(f,[]))[1].append((a,ground(i%cols*cw+ax+x,i//cols*ch+ay+y+z*math.cos(math.radians(50)))+Vector((0,0,z*PX))))
        for f,spots in todo.values(): place(f,spots)
        if shadow: mesh_object('g',[(-20,-200,0),(w*PX+20,-200,0),(w*PX+20,40,0),(-20,40,0)],[(0,1,2,3)]).is_shadow_catcher=True
        camera(sc,w,h,scale); render(sc,f'{name}_{k//band}.png',samples,transparent=True)

def sheets(name,**more):
    """All parts of a sheet, one below the other, ready for Pack."""
    from hdpack import load
    r=[]
    while os.path.exists(p:=K.R+f'art/prototype/out/{name}_{len(r)}.png'): r.append(load(p,**more))
    return np.concatenate(r)

def heading(d): return math.pi-d*math.pi/8

def energy(shape,size,anchor,tint=(1.,.80,.06),white=1.):
    """White core, coloured rim and a faint glow as B, G, R (premultiplied), A, mask. shape: distance to the edge in original pixels, positive inside."""
    y,x=np.mgrid[:size[1]*16,:size[0]*16]/16+1/32
    d=shape(x-anchor[0],y-anchor[1])
    core,body=np.clip((d-.75)*2.2,0,1)*white,np.clip(d*3+.5,0,1)
    glow=np.exp(-np.clip(-d,0,None)/.75)*.42*(d>-3)
    alpha=np.maximum(body,glow)
    rgb=np.array(tint)*(1-core[...,None])+np.array((1.,1.,.96))*core[...,None]
    q=np.concatenate([rgb*alpha[...,None],alpha[...,None],alpha[...,None]*0],-1)
    q=q.reshape(size[1]*4,4,size[0]*4,4,5).mean((1,3)); q[q[...,3]<.03]=0
    return np.round(q*255).astype(np.uint8)

# ---- after packing

def check(name,mobd,cases,size,wide,out='check.jpg'):
    """Original and HD side by side, put together from the finished pack as the game does it. cases: lists of (table, direction, frame, x, y), or a callable place."""
    data=open(K.R+f'bin/HD/{name}.hds','rb').read()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data); assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i); index[rec[:4]]=rec[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL'); pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8); base=l.tab('MOBD')[mobd]
    W,H=size[0]*4,size[1]*4; tiles=[]
    for i,case in enumerate(cases):
        for hd in (0,1):
            t=np.empty((H,W,3),np.uint8); t[:]=((128,126,72),(207,175,125),(150,96,60))[i%3]
            for table,d,f,x,y in case:
                frame=l.u((table if d is None else l.u(base+table+4*d))+4+4*f) if d is not None else l.u(base+table+4+4*f)
                ox,oy=struct.unpack_from('<ii',l.d,frame); x0,y0=round(4*(x-ox)),round(4*(y-oy)); image=l.u(frame+12)
                if hd:
                    w,h,v=K.raw_hash(l,image); dx,dy,w,h,o=index[v,w,h,l.u(image+4)&1]; x0+=dx; y0+=dy
                    a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4); rgb,alpha=a[...,2::-1],a[...,3:]
                else:
                    w,h,buf,_,_=l.sprite(image); a=np.frombuffer(buf,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1); rgb,alpha=pal[a]*(a[...,None]>0),(a[...,None]!=0)*255
                h,w=rgb.shape[:2]; a,b,c,e=max(-y0,0),max(-x0,0),min(h,H-y0),min(w,W-x0)
                if c<=a or e<=b: continue
                dst=t[y0+a:y0+c,x0+b:x0+e]; dst[:]=np.minimum(255,rgb[a:c,b:e]+dst*(1-alpha[a:c,b:e]/255))
            tiles.append(t)
    while len(tiles)%wide: tiles.append(np.full((H,W,3),90,np.uint8))
    pic=np.concatenate([np.concatenate(tiles[i:i+wide],1) for i in range(0,len(tiles),wide)])
    png=K.R+f'art/prototype/out/{name}_check.png'; K.png(png,pic.shape[1],pic.shape[0],pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','90',png,'--out',K.R+f'art/design/{name}/{out}'],check=True,capture_output=True)
    print('sprites in the pack',count)

def missing(name,mobd,tables):
    """Pictures of these tables, 16 directions each, that the pack does not have."""
    data=open(K.R+f'bin/HD/{name}.hds','rb').read(); keys={struct.unpack_from('<4I',data,20+36*i) for i in range(struct.unpack_from('<I',data,12)[0])}
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL'); base=l.tab('MOBD')[mobd]; want=set()
    for t in tables:
        for d in range(16):
            o=l.u(base+t+4*d)+4
            while o in l.ptr:
                image=l.u(l.u(o)+12); w,h,v=K.raw_hash(l,image); want.add((v,w,h,l.u(image+4)&1)); o+=4
    print('pictures of the original',len(want),'missing',len(want-keys),'unused',len(keys-want)); return want-keys
