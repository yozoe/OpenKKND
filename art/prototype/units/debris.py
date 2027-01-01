"""MOBD 69. Run original with numpy, preview/render/pack via queue/blender.py."""
import os, sys, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

D = K.R + 'art/design/debris/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
pal = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
base = L.tab('MOBD')[69]
frames = []
# Schrap.cpp uses 46BC60 for airborne scrap, 46BC84 for organic fragments.
# Table 716 sits between the two sets and is absent from both lists.
i = 0
while base+i+4 in L.ptr:
    t, f = i, 0
    i += 4
    while base+i in L.ptr:
        a = L.u(base+i)
        ox, oy = struct.unpack_from('<ii', L.d, a)
        o = L.u(a+12)
        w,h,p,fl,_ = L.sprite(o)
        w,h,v = K.raw_hash(L,o)
        frames.append((t,f,ox,oy,np.frombuffer(p,np.uint8).reshape(h,w),(v,w,h,fl&1)))
        f += 1
        i += 4
    i += 4

def label(c,s):
    for j,k in enumerate(s):
        bits = [31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,1040][int(k) if k.isdigit() else 10]
        for m in range(15):
            if bits & (16384>>m):
                y,x = 3+2*(m//3),4+8*j+2*(m%3)
                c[y:y+2,x:x+2] = (56,38,27)

def grid(cols,w,h):
    a = np.full((((len(frames)+cols-1)//cols)*h,cols*w,3),[205,173,126],np.uint8)
    for j,(t,f,ox,oy,p,key) in enumerate(frames):
        y,x = j//cols*h,j%cols*w
        c = a[y:y+h,x:x+w]
        c[0] = c[:,0] = (167,134,85)
        label(c,'%d:%d'%(t,f))
        yield c,frames[j],a

if sys.argv[-1]=='original':
    for c,(t,f,ox,oy,p,key),a in grid(13,144,140):
        q=p.repeat(12,0).repeat(12,1)
        h,w=q.shape
        r=c[16:16+h,72-w//2:72+w//2]
        r[q>0]=pal[q[q>0]]
    K.png(D+'original.png',a.shape[1],len(a),a.tobytes())
    print(len(frames),len(set(r[-1] for r in frames)),[(int(k),pal[k].tolist()) for k in np.unique(np.concatenate([r[4].flatten() for r in frames]))])
    sys.exit()

from common import *
from hdpack import Pack
from math import sin, cos, pi
STEP = sys.argv[-1]
CELL, COLS = 18, 14
FILE = 'debris_'+('preview' if STEP=='preview' else 'render')+'.png'
S = CELL*4
BLANK = (2983787333,8,8,0)  # already in effects.hds, MOBD 20
N = len(frames)

def bounds(a):
    y,x = np.where(a)
    return int(x.min()), int(y.min()), int(x.max()+1), int(y.max()+1)

def model(t,f,p):
    rng = np.random.default_rng(6900+t)
    y,x = np.where(p)
    x,y = x-x.mean(), y-y.mean()
    # Track the long axis of each original projection, including the foreshortened ends.
    theta = .5*math.atan2(2*(x*y).mean(),x.var()-y.var())
    if t==0:
        theta = f*pi/8
    if t==40:
        theta = pi/2
    if t==120:
        if f in (4,36): theta = -pi/2 if f==4 else pi/2
        if f>=5: theta -= pi
        if f>=20: theta -= pi
    if t==448:
        if f>=5: theta += pi
        if f>=21: theta += pi
        if f>=38: theta += pi
    if t==620: theta = f*pi/4
    if t==792 and f==2: theta -= pi
    u,v = x*cos(theta)+y*sin(theta), y*cos(theta)-x*sin(theta)
    aspect = min(1.,(np.ptp(v)+.92)/(np.ptp(u)+.92))
    spin = f*pi/4
    if t==80: spin=f*pi/4+.3
    if t in (120,292,448): spin=f*pi/(5 if t!=292 else 9)
    steel=(.061,.059,.056)
    edge=(.19,.17,.14)
    rust=(.099,.042,.016)
    dark=(.018,.017,.016)
    parts=[]
    def add(verts, faces, col, bevel=0, smooth=False, glow=(0,0,0), metal=.58):
        parts.append((np.array(verts,float),faces,col,bevel,smooth,glow,metal))
    def box(a,b,col,bevel=.04):
        add([(i,j,k) for k in (a[2],b[2]) for j in (a[1],b[1]) for i in (a[0],b[0])],
            [(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(3,2,6,7),(2,0,4,6)],col,bevel)
    def tube(x0,x1,r,inner,col,n=16):
        pts=[(a,b*cos(i*2*pi/n),b*sin(i*2*pi/n)) for a,b in
             [(x0,r),(x1,r),(x1,inner),(x0,inner)] for i in range(n)]
        faces=[]
        for j in range(4):
            for i in range(n):
                k=(i+1)%n
                faces.append((j*n+i,j*n+k,(j+1)%4*n+k,(j+1)%4*n+i))
        add(pts,faces,col,.028)
    def slab(outline,col,thick,fold,glint=(0,0,0)):
        # Two broken edges connected by a creased spine.
        pts=[]
        for side in (-1,1):
            for i,(a,b,c) in enumerate(outline):
                for j,h in enumerate((b,(b+c)*.5,c)):
                    pts.append((a+rng.uniform(-.055,.055),h,side*thick+fold*(j==1)+a*h*.17+rng.uniform(-.032,.032)))
        m=len(pts)//2
        faces=[]
        for i in range(m-3):
            if i%3!=2:
                faces.extend([(i,i+1,i+4,i+3),(m+i,m+i+3,m+i+4,m+i+1)])
        ring = list(range(0,m,3))+[m-2]+list(range(m-1,0,-3))+[1]
        for a,b in zip(ring,ring[1:]+ring[:1]):
            faces.append((a,b,b+m,a+m))
        add(pts,faces,col,.033,False,glint)
    if t==0:
        slab([(-1,-.17,.21),(-.64,-.52,.5),(-.15,-.4,.6),(.63,-.55,.5),(1,-.22,.26)],steel,.26,.08)
        box((-.59,-.45,.19),(.61,.29,.38),steel)
        tube(-.46,-.18,.56,.30,steel,12)
        box((-.16,-.48,.26),(-.1,.32,.4),rust,.015)
    elif t==40:
        tube(-.92,.59,.61,.34,steel)
        tube(-.99,-.82,.64,.35,steel)
        tube(-.24,.06,.69,.58,(.11,.08,.048))
        tube(.56,.98,.32,.13,dark,9)
        for i in range(4):
            a=i*pi/2
            h,k=.69*cos(a),.69*sin(a)
            box((-.18,h-.08,k-.08),(.01,h+.08,k+.08),steel,.018)
    elif t==80:
        slab([(-1,-.52,-.39),(-.64,-.56,.06),(-.3,-.48,.33),(.42,-.44,.54),(.93,-.33,.48)],steel,.18,.06)
        for i in range(4):
            a=-.60+i*.36
            box((a,-.46,.1),(a+.14,.1+i*.115,.32),steel)
        box((-.89,-.5,.17),(.85,-.31,.36),steel)
    elif t<620:
        colors={120:(.035,.030,.027),292:(.044,.026,.013),448:(.060,.026,.011)}    # burnt and rusty sheet metal
        c=colors[t]
        if (p==17).sum()>np.count_nonzero(p)*.45: c=(.011,.019,.026)
        strength={120:{1:.05,9:.16,17:.34,18:.07},448:{1:.04,5:.04,9:.12,17:.2,18:.22}}.get(t,{}).get(min(f,40-f),0)
        outline={
          120:[(-1,-.09,.02),(-.72,-.36,.16),(-.31,-.32,.4),(.12,-.47,.37),(.47,-.19,.35),(.85,-.03,.42),(1,.12,.22)],
          292:[(-1,-.19,-.14),(-.59,-.31,.17),(-.21,-.45,.35),(.11,-.41,.53),(.35,-.23,.38),(.53,-.43,.42),(.97,-.39,.12)],
          448:[(-1,-.48,-.4),(-.48,-.4,.27),(-.19,-.42,.48),(.26,-.38,.55),(.63,-.57,.39),(.94,-.17,.42)]}[t]
        slab(outline,c,.074,.29 if t==448 else .11,tuple(strength*k for k in (1,.72,.46)))
    else:
        hot=t in (620,660,700)
        level = (4-abs(4-f)) if t!=700 else 2+2*f
        glow=[(.26,.001,0),(.88,.012,0),(2,.37,.001),(3,1.52,.045),(5,3.4,1.6)][level] if hot else (0,0,0)
        c=(.115,.004,.001) if hot else dark if t==716 else (.51,.002,.004)
        n,m=12,9
        pts=[]
        for j in range(m+1):
            a=j*pi/m
            for i in range(n):
                b=i*2*pi/n
                r=sin(a)*(1+(.24*cos(a) if t>716 else 0))*rng.uniform(.82,1.18)
                pts.append((cos(a),r*cos(b),r*sin(b)))
        faces=[]
        for j in range(m):
            for i in range(n):
                a=j*n+i
                b=j*n+(i+1)%n
                faces.append((a,a+n,b+n,b))
        add(pts,faces,c,0,t>716,glow,.08)
    rot=np.array([[1,0,0],[0,cos(spin),-sin(spin)],[0,sin(spin),cos(spin)]])
    if t==40:
        tilt=.46*cos(spin)
        rot=np.array([[cos(tilt),0,sin(tilt)],[0,1,0],[-sin(tilt),0,cos(tilt)]])@rot
    ang=np.array([[cos(theta),sin(theta),0],[-sin(theta),cos(theta),0],[0,0,1]])
    allpts=np.vstack([q[0] for q in parts])@rot.T
    k=aspect*np.ptp(allpts[:,0])/np.ptp(allpts[:,1])
    transform=ang@np.diag([1,k,min(1,k)])@rot
    points=np.vstack([q[0] for q in parts])@transform.T
    ctr=(points.max(0)+points.min(0))/2
    size=np.array([np.ptp(x)+1,np.ptp(y)+1,1])/np.ptp(points,axis=0)
    size[2]=min(size[:2])
    if t in (620,660,700): size*=.62      # a small hot core, the light round it comes from pack()
    for pts,faces,col,bevel,smooth,glow,metal in parts:
        mat=material(str((col,glow,metal)),col,.43,metal,.52,3,.19)
        bs=mat.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(*glow,1)
        bs.inputs['Emission Strength'].default_value=1
        verts=(pts@transform.T-ctr)*size*PX
        obj=mesh_object('fragment',verts,faces,mat,smooth)
        if glow[0]:
            # A travelling specular stripe, leaving the torn ends dark.
            stripe=obj.data.attributes.new("glint","FLOAT","POINT")
            for idx,pt in enumerate(pts):
                if t<620:
                    peak=-.42 if t==120 or min(f,40-f)==17 else .42
                    stripe.data[idx].value=max(.005,1.25-1.42*abs(pt[0]-peak))
                else:
                    stripe.data[idx].value=max(.015,1.12-1.17*abs(pt[0])**2)
            attr=mat.node_tree.nodes.new("ShaderNodeAttribute")
            attr.attribute_name="glint"
            mat.node_tree.links.new(attr.outputs["Fac"],bs.inputs["Emission Strength"])
        if bevel:
            mod=obj.modifiers.new('chipped edge','BEVEL')
            mod.width=bevel*min(size)*PX
            mod.segments=2
            obj.data.materials.append(material('worn',(.084,.076,.063),.55,.58,.5,5) if t==292 else material('cut',edge,.38,.67,.6,5))
            mod.material=1
        yield obj

if STEP in ('preview','render'):
    sc=reset()
    for j,(t,f,ox,oy,p,key) in enumerate(frames):
        if not p.any() or (STEP=='preview' and f not in (0,1,3,4,9,16,17,18,20,21)): continue
        at=ground((j%COLS+.5)*CELL,(j//COLS+.5)*CELL)
        for obj in model(t,f,p):
            obj.rotation_euler.x=pi/2-ELEV
            obj.location=at
    camera(sc,COLS*CELL,math.ceil(N/COLS)*CELL,4)
    render(sc,FILE,6 if STEP=='preview' else 32,True)

def pixels():
    im=bpy.data.images.load(os.path.join(OUT,FILE))
    w,h=im.size
    a=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(a)
    a=a.reshape(h,w,4)[::-1]
    return np.round(np.concatenate((a[...,2::-1]*a[...,3:],a[...,3:],np.zeros_like(a[...,3:])),axis=2)*255).astype(np.uint8)

def pack():
    sheet=pixels()
    pack=Pack()
    # Direct frame tables have no direction pointers. Provide an indirect
    # view at negative offsets, keeping all real LVL addresses unchanged.
    read=pack.L.u
    pack.L.u=lambda a: -a if a<0 else read(a)
    for j,(t,f,ox,oy,p,key) in enumerate(frames):
        if key==BLANK or key in pack.found: continue
        y,x=j//COLS*S,j%COLS*S
        cell=sheet[y:y+S,x:x+S].copy()
        if p.any():
            l,b,r,d=bounds(p)
            cx,cy=2*(l+r),2*(b+d)
            x0,y0,x1,y1=bounds(cell[...,3]>35)
            assert min(x0,y0,S-x1,S-y1)>2
            dx,dy=cx-(x0+x1)//2,cy-(y0+y1)//2
            if t in (620,660,700):
                yy,xx=np.indices((S,S))+.5
                dist=((xx-(x0+x1)/2)**2+(yy-(y0+y1)/2)**2)
                power=(4-abs(f-4))/4 if t!=700 else .5+.5*f
                halo=power*(np.exp(-dist/40)*120+np.exp(-dist/170)*60)
                ring=(halo>=6)&(cell[...,3]<8)
                cell[ring,3]=8
                # Offset the small background loss from the mandatory halo alpha.
                cell[ring,:3]=[4,5,6]
                rgb=cell[...,:3]+(halo*(1-cell[...,3]/255))[...,None]*[.023,.38,1]
                cell[...,:3]=np.minimum(255,rgb)
        else:
            # A transparent 1x1 entry for the mirrored blank. The standard
            # empty frame belongs to effects. Check all aliases before save.
            assert key==(*BLANK[:3],1)
            for o,h in L.h.items():
                if h==b'TRPS' and K.raw_hash(L,o)==(8,8,BLANK[0]):
                    assert not any(L.sprite(o)[2])
                    pack.mine.add(L.u(o+8))
            cell[S//2,S//2,3]=7
            dx=dy=-S//2
        pack.add('debris',69,-base*2-t,0,f,cell,0,0,(CELL,CELL),(ox,oy))
        if p.any():
            left,top,w,h,offset,info=pack.found[key]
            pack.found[key]=(left+dx,top+dy,w,h,offset,info)
        else:
            pack.blob[-5:]=bytes(5)
    assert pack.found.keys()=={r[-1] for r in frames}-{BLANK}
    pack.save('debris')

def unpack(name):
    data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
    magic,ver,scale,count,_=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale)==(b'KHDS',1,4)
    records={}
    for i in range(count):
        *key,x,y,w,h,o=struct.unpack_from('<4I4iI',data,20+i*36)
        records[tuple(key)]=(x,y,np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4))
        if name=='debris': assert not any(data[o+w*h*4:o+w*h*5])
    return records

def check():
    import subprocess
    items=unpack('debris')
    other=unpack('effects')
    assert not items.keys() & (other.keys() | unpack('explosions').keys())
    items[BLANK]=other[BLANK]
    issues=[]
    for c,(t,f,ox,oy,p,key),canvas in grid(13,120,84):
        x,y,a=items[key]
        ax,ay=22-4*ox,51-4*oy
        if not p.any():
            assert not a.any()
            continue
        q=p.repeat(4,0).repeat(4,1)
        yy,xx=np.where(q)
        c[ay+yy,ax+xx]=pal[q[yy,xx]]
        xx,yy=ax+60+x,ay+y
        h,w=a.shape[:2]
        target=c[yy:yy+h,xx:xx+w]
        assert target.shape[:2]==(h,w),(t,f,xx,yy,w,h)
        target[:]=np.minimum(255,a[...,2::-1]+target*(1-a[...,3:]/255))
        l,b,r,d=bounds(q)
        i,j,k,m=bounds(a[...,3]>100)
        if t not in (620,660,700) and (abs(k-i-(r-l))>max(1,.1*(r-l)) or abs(m-j-(d-b))>max(1,.1*(d-b))):
            issues.append((t,f,r-l,d-b,k-i,m-j))
        assert abs(i+k+2*x-l-r)<=4 and abs(j+m+2*y-b-d)<=4,(t,f)
    print('extent deviations',issues)
    path=os.path.join(OUT,'debris_check.png')
    K.png(path,canvas.shape[1],len(canvas),canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',path,'--out',D+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
