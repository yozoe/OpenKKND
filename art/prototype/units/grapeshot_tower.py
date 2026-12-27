"""Grapeshot tower. Run reference/check with numpy Python, preview/render/pack via queued Blender."""
import os,sys,struct
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
N='grapeshot_tower'
D=K.R+'art/design/'+N+'/'
H=K.R+'bin/HD/'+N
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[29]
P=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
# Idle 700+32, preview 828+32, construction 764/768/772. No damaged lookup at 636.
# Projectile slots 444..504 alias frame 0, no separate impact image. Attack and idle both use 572.
tables=[732,860,764,768,772,444]+list(range(572,636,4))
step=sys.argv[-1]
assert {frame_offset for frame_offset,kind in L.h.items() if kind==b"TRPS" and B<=frame_offset<L.tab("MOBD")[30]} == {L.u(L.u(L.u(B+t)+4)+12) for t in tables}
assert all(L.u(L.u(B+t)+4)==L.u(L.u(B+444)+4) for t in range(444,508,4))
def frame(t):
    f=L.u(L.u(B+t)+4)
    x,y,_,im=struct.unpack_from('<4i',L.d,f)
    w,h,px,fl,_=L.sprite(im)
    return x,y,np.frombuffer(px,np.uint8).reshape(h,w),im
def attach(t):
    p=L.u(L.u(L.u(B+t)+4)+24)
    return struct.unpack_from('<ii',L.d,p+4)
if step=='reference':
    a=np.full((6*360,4*360,3),166,np.uint8)
    for i,t in enumerate(tables):
        x,y,q,im=frame(t)
        print(t,attach(t) if t!=444 else '',sorted(set(q.flat))[:5])
        r=a[i//4*360:][:360,i%4*360:][:360]
        h,w=q.shape
        s=r[18:18+h*6,180-w*3:180+w*3]
        mask=q.repeat(6,0).repeat(6,1)
        s[mask>0]=P[mask[mask>0]]
        for j,c in enumerate(str(t)+'/0'):
            for k,z in enumerate(map(int,['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','11244'][int(c) if c!='/' else 10])):
                for b in range(3):
                    if z&(4>>b):r[k*3:k*3+3,j*12+b*3:j*12+b*3+3]=20
    K.png(D+'original.png',1440,2160,a.tobytes())
    sys.exit()

W,A,Y=88,44,50
def bounds(q):
    j,i=np.where(q)
    return np.array([i.min(),j.min(),i.max()+1,j.max()+1])

def target(t):
    x,y,q,_=frame(t)
    if t==732:
        return np.array([-21,-15,12,20])
    return bounds(q>0)-[x,y,x,y]

def socket():
    p=L.u(L.u(L.u(B+732)+4)+24)
    while L.u(p)!=0xffffffff:
        if not L.u(p):
            return np.array(struct.unpack_from('<ii',L.d,p+4))/256
        p+=16
    return np.zeros(2)

if step in ('preview','render','pack'):
    from common import *
    from hdpack import Pack,load
    from math import pi,sin,cos
    V=Vector

def model(t,col):
    pieces={}
    rng=np.random.default_rng(29)
    def mat(name,c,metal=0):
        return material(name,c,.58,metal,.24 if name in ('ivory','skull') else .4,8,.19)
    blue=mat('cobalt',(.023,.19,.68),.2)
    sky=mat('paint',(.045,.32,.81),.15)
    iron=mat('iron',(.079,.069,.066),.38)
    steel=mat('steel',(.152,.141,.133),.38)
    rim=mat('wear',(.225,.205,.18),.48)
    rust=mat('rust',(.235,.082,.025))
    black=mat('carbon',(.016,.012,.011))
    bone=mat('skull',(.18,.156,.135))
    ivory=mat('ivory',(.205,.173,.135))
    amber=mat('eye',(1,.17,.006))
    bs=amber.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(1,.16,.005,1)
    bs.inputs['Emission Strength'].default_value=1.1
    head=t>=572 and t<636
    angle=-(t-572)*pi/32 if head else 0
    rot=Matrix.Rotation(angle,3,'Z')
    def loft(rows,m,b=.12,smooth=False):
        v,f=pieces.setdefault((m,b,smooth),([],[]))
        n=len(rows[0])
        start=len(v)
        for row in rows:
            v.extend(rot@V(p) for p in row)
        f.extend([tuple(reversed(range(start,start+n))),tuple(range(len(v)-n,len(v)))])
        for j in range(start,len(v)-n,n):
            for i in range(n):
                a,c=j+i,j+(i+1)%n
                f.append((a,c,c+n,a+n))
    def tube(a,c,r,m,n=16,b=.09):
        a,c=V(a),V(c)
        R=(c-a).to_track_quat('Z','Y').to_matrix()
        d=[R@V((cos(i*2*pi/n),sin(i*2*pi/n),0)) for i in range(n)]
        loft([[p+u*s for u in d] for p,s in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)
    def ring(z,h,r,m):
        tube((0,0,z),(0,0,z+h),r,m,32)
    def box(x,y,z,w,l,h,m,b=.25):
        loft([[(x+i*w/2,y+j*l/2,k) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in (z-h/2,z+h/2)],m,b)
    def oval(x,y,z,w,l,h,m):
        loft([[(x+w*cos(a)*cos(u),y+l*sin(a)*cos(u),z+h*sin(u)) for a in np.arange(20)*pi/10] for u in np.linspace(-1.55,1.55,13)],m,0,True)
    spots=[]
    if t==444:
        oval(-.5,0,0,1.48,1.48,1.48,ivory)
    elif not head:
        # The splayed left shoe is much longer than the other three.
        edge=[(11,6),(6,10),(-3,12),(-11,9),(-21,0),(-18,-5),(-7,-6),(-2,-13),(5,-13),(6,-9),(10,-12),(12,-9),(9,-2)]
        def top(p):
            x,y=p
            return V((x*.31,y*.31,13))
        for i,p in enumerate(edge):
            q=edge[(i+1)%len(edge)]
            a,c=V((*p,1.6)),V((*q,1.6))
            u,v=top(p),top(q)
            loft([[(0,0,0),(*p,0),(*q,0)],[(0,0,1.55),a,c]],iron,.08)
            loft([[(0,0,1),a,c],[(0,0,13),u,v]],sky if i in (4,7) else blue,.14)
            tube(a,u,.36,iron if i%3==0 else blue,8)
            def surface(f,g):
                return a.lerp(c,f).lerp(u.lerp(v,f),g)
            for f in (.18,.82):
                r=surface(f,.17)
                tube(r,r+V((0,0,.38)),.42,steel,6)
            for j in range(7):
                r=surface(rng.random(),rng.uniform(.02,.25))
                oval(*r,rng.uniform(.13,.52),.24,.22,rust if j%2 else rim)
            if i in (4,7): spots.append(surface(.55,.42))
        ring(11,3,5,blue)
        if t!=764:
            ring(13,8,(5,4),blue)
            ring(19,1.6,4.54,iron)
            for i in range(10):
                a=i*pi/5
                tube((4.8*sin(a),4.8*cos(a),13),(4*sin(a),4*cos(a),20),.52,sky)
            spots.append(V((0,-4.5,19.6)))
        if t in (772,732):
            ring(20,5,5,iron)
            ring(24,1,5.25,steel)
        if t==732:
            ring(24,4,8.4,iron)
            ring(25,1.2,8.55,steel)
            ring(28,19/CE-28,7.2,black)
            for a in np.arange(16)*pi/8:
                tube((8*sin(a),8*cos(a),25.6),(8.92*sin(a),8.92*cos(a),25.6),.52,rim,6)
    else:
        ring(-1,4,6.7,iron)
        box(0,-8,10,13,21,12,iron,1)
        box(0,-19,10,11,3.8,10,iron,.65)
        box(0,-21,10,8,.6,7,steel)
        for s in (-1,1):
            box(s*6,-12,10,3,10,11,steel)
            box(s*7.6,-12,10,.4,8,9,iron)
            for y in (-15,-9):
                for z in (7,13):
                    tube((s*7.6,y,z),(s*8.1,y,z),.56,rim,6)
            tube((s*5,2,1),(s*6,-4,11),2.4,steel,8)
            for x,r,m in [(7,3.7,iron),(8,2.7,steel),(8.6,1.65,rust)]:
                tube((s*(x-1),-3,10),(s*x,-3,10),r,m)
        for y,end,r,m in [(-4,14,5,iron),(9,30,5.55,steel),(10,12,5.9,iron),(13,13.7,5.8,rim),(28,31,6,steel),(30.7,31.2,5.9,rim),(31.2,31.3,4.68,black)]:
            tube((0,y,10),(0,end,10),r,m,32)
        for i in range(48):
            a=rng.uniform(0,2*pi)
            y=rng.choice([14,27])+rng.normal()*.65
            oval(5.52*cos(a),y,10+5.52*sin(a),.32,.54,.24,rust if i%3 else rim)
        # Dorsal skull contours, sagittal ridge and elongated nasal bones.
        profile=[(-14,1,21,2),(-12,5,22,5),(-8,7,23,6),(-4,8,23,7),(0,8,22,6),(5,6,21,5),(11,4,19,3),(15,1,17,1)]
        loft([[(w*cos(a),y,z-h*sin(a)) for a in np.arange(24)*pi/12] for y,w,z,h in profile],bone,0,True)
        for p,q in zip(profile,profile[1:]):
            tube((0,p[0],p[2]+p[3]),(0,q[0],q[2]+q[3]),.16,iron,6)
        for s in (-1,1):
            oval(s*3,-7,24,4,5,5,bone)
            oval(s*6.5,1,22,2.3,5,4,bone)
            oval(s*7,2,23.6,2.1,3.7,2.38,black)
            oval(s*8,2.4,24,1.45,2.48,1.45,rust)
            oval(s*8.5,2.8,24.45,1.24,1.87,1.14,amber)
            tube((s*7,-1,26),(s*5,8,23),(1.42,.6),ivory)
            tube((s*7,1,20),(s*4,11,17),(2,.65),bone)
            for j in range(4):
                tube((s*5,5+j*1.7,19-j*.4),(s*4.6,6+j*1.7,15-j*.36),(1,.16),ivory)
            path=[(6,1,19,2.25),(8,4,14,2),(9,8,10,1.8),(10,13,8,1.85),(10,17,8,1.45),(9,20,9,.94),(7,22,12,.06)]
            rows=[]
            for i,(x,y,z,r) in enumerate(path):
                v=V(path[min(i+1,6)][:3])-V(path[max(i-1,0)][:3])
                v.x*=s
                R=v.to_track_quat('Z','Y').to_matrix()
                rows.append([V((s*x,y,z))+R@V((r*cos(a),r*sin(a),0)) for a in np.arange(14)*pi/7])
            loft(rows,ivory,0,True)
    # The source uses foreshortening that varies by view. Fit the outer
    # contours in projection, holding the centre of the bearing fixed.
    anchor=np.array([0.,-9.]) if head or t==732 else np.array([0.,10.])
    if t==444: anchor=np.array([0.,0.])
    if head: anchor+=socket()
    def project(v):
        return np.array([v.x,-SE*v.y-CE*v.z+(-9 if head else 0 if t==444 else 10)])
    xy=np.array([project(v) for vs,_ in pieces.values() for v in vs])
    low,high=target(t).reshape(2,2)
    neg=(low-anchor)/(xy.min(0)-anchor)
    pos=(high-anchor)/(xy.max(0)-anchor)
    if t==444: neg=pos=np.ones(2)
    def screen(v):
        d=project(v)-anchor
        return anchor+d*np.where(d<0,neg,pos)
    def world(v):
        x,y=screen(v)
        return ground(A+col*W+x,Y+y,v.z*PX)
    if head:
        print('bearing',t,round(np.linalg.norm(screen(V((0,0,0)))-socket()-[0,-9]),4))
    for (m,b,smooth),(vs,fs) in pieces.items():
        ob=mesh_object(m.name,[world(v) for v in vs],fs,m,smooth)
        if b:
            mod=ob.modifiers.new('Edge','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True
    return [np.rint(screen(p)).astype(int) for p in spots]

if step in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=step=='preview'
    seq=[732,580,588,596,604,612] if preview else tables[:1]+tables[2:]
    lines=[]
    for i,t in enumerate(seq):
        spots=model(t,i)
        if t in (768,772):
            lines.extend('weld %d %d %d\n'%(x,y,(t-764)//4) for x,y in spots)
    camera(sc,W*len(seq),W,2 if preview else 4)
    render(sc,N+'_'+step+'.png',4 if preview else 14,True)
    if not preview: open(H+'.fx','w').writelines(lines)
    sys.exit()

path=K.R+'art/prototype/out/'+N+'_'
if step=='pack':
    data=load(path+'render.png',vivid=1.16,contrast=1.14,blue=1.38)
    cells={t:c.copy() for t,c in zip(tables[:1]+tables[2:],np.hsplit(data,21))}
    # Placement silhouette uses the southwest assembly without ground.
    base=cells[732]
    gun=cells[616]
    ghost=base.copy()
    ghost[:,:,:4]=np.rint((gun[:,:,:4]+base[:,:,:4]*(1-gun[:,:,3:4]/255))*.5)
    ghost[:,:,4]=np.rint(base[:,:,4]*(1-gun[:,:,3]/255))
    cells[860]=ghost
    y,x=np.mgrid[:W*4,:W*4]/4
    x-=A
    y-=Y
    rng=np.random.default_rng(29)
    grit=rng.normal(size=x.shape)
    grain=rng.normal(size=(W,W)).repeat(4,0).repeat(4,1)
    radius=np.hypot((x-1)/28,(y-17)/17)
    earth=np.clip((1-radius+.052*grain+.032*grit)*3.6,0,.84)
    soil=np.clip([47,93,145]+(grit*10+grain*11+6*np.sin(x+y*.64))[...,None],0,255)
    shadow=np.clip((1-np.hypot((x-2)/17,(y-12)/10))*3,0,.48)
    a=1-base[:,:,3]/255
    base[:,:,:3]=np.rint(base[:,:,:3]+a[...,None]*(soil*earth[...,None]*(1-shadow[...,None])))
    base[:,:,3]=np.rint(base[:,:,3]+255*a*(shadow+(1-shadow)*earth))
    pack=Pack()
    for t in tables:
        pack.add(N,29,t,(t-572)//4 if 572<=t<636 else 8 if t in (732,860) else 0,0,cells[t],0,0,(W,W),(A,Y))
    pack.save(N)

def check():
    import subprocess
    data=open(H+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,22)
    entries={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        rgba=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        entries[v,w,h,m]=x,y,rgba,mask
    fx=[list(map(int,line.split()[1:])) for line in open(H+'.fx')]
    used=set()
    def tile(ts,old=False,red=False):
        a=np.full((W*4,W*4,3),(215,181,128),np.uint8)
        for t in ts:
            ox,oy,q,im=frame(t)
            x,y=4*(A-ox),4*(Y-oy)
            if old:
                r=q.repeat(4,0).repeat(4,1)
                a[y:y+len(r),x:x+r.shape[1]][r>0]=P[r[r>0]]
                continue
            w,h,v=K.raw_hash(L,im)
            key=(v,w,h,L.u(im+4)&1)
            used.add(key)
            dx,dy,px,mask=entries[key]
            x+=dx
            y+=dy
            rgb=px[:,:,2::-1].astype(int)
            alpha=px[:,:,3:4].astype(int)
            if len(ts)==1:
                bb=bounds(alpha[:,:,0]>(60 if t==860 else 244))/4+[x/4-A,y/4-Y]*2
                if max(abs(bb-target(t)))>2: print('bbox',t,bb,target(t))
            if red:
                weight=np.array([2,3,1])
                light=rgb@weight
                tint=np.minimum(alpha,light[...,None]*P[26]//(P[10]@weight))
                rgb+=np.trunc((tint-rgb)*mask/255).astype(int)
            dst=a[y:y+len(px),x:x+px.shape[1]]
            dst[:]=np.clip(rgb+dst*(1-alpha/255),0,255)
            for u,v,k in fx:
                if t==764+4*k:
                    i,j=(u+A)*4,(v+Y)*4
                    a[j-1:j+2,i-7:i+8]=a[j-7:j+8,i-1:i+2]=(255,65,12)
        return a
    pic=np.full((8*312,8*312,3),(215,181,128),np.uint8)
    def put(i,a):
        x,y=i%8*312,i//8*312
        pic[y:y+312,x:x+312]=a[35:347,20:332] if i>=44 or i<2 else a[24:336,20:332]
    for i,t in enumerate(tables):
        put(i*2,tile([t],True))
        put(i*2+1,tile([t]))
    for i in range(4):
        put(44+i,tile([732,612 if i<2 else 596],red=bool(i%2)))
    for i,t in enumerate(tables[6:]):
        put(48+i,tile([732,t]))
    assert used==set(entries)
    K.png(path+'check.png',len(pic),len(pic),pic.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','97',path+'check.png','--out',D+'check.jpg'],check=True)

if step in ('pack','check'):
    check()
