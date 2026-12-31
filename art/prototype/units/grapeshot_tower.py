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

if step in ('block','preview','trial','render','pack'):
    from common import *
    from hdpack import Pack,load
    from math import pi,sin,cos
    V=Vector

def model(t,col):
    pieces={}
    rng=np.random.default_rng(29)
    # War mastodon palette. Matte canvas, stained bone and hemp.
    def mat(name,c,metal=0):
        m=material(name,c,.79 if metal else .98,metal,.165 if metal else .34,12 if metal else 5,.055)
        m.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.13
        return m
    blue=mat('cobalt',(.029,.083,.302))
    sky=mat('patch',(.061,.155,.452))
    navy=mat('navy',(.016,.052,.176))
    iron=mat('iron',(.088,.082,.079),.22)
    steel=mat('steel',(.143,.135,.128),.22)
    rim=mat('wear',(.246,.233,.217),.22)
    rust=mat('rust',(.16,.061,.022))
    black=mat('carbon',(.009,.006,.004))
    bone=mat('skull',(.276,.239,.195))
    ivory=mat('ivory',(.287,.25,.201))
    amber=mat('ochre',(.308,.105,.034))
    rope=mat('rope',(.24,.148,.072))
    wood=mat('wood',(.105,.066,.039))
    stain=mat('old bone',(.23,.165,.105))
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
    # Original pixels from the building origin. Foot x -21..12, y -2..20,
    # neck 9 wide, stage tops -2/-7/-10, platter 17 x 13 centred (0,-9).
    # Broadside gun -21..31, bore OD 12, skull -15..15, tusks 23 apart.
    spots=[]
    if t==444:
        oval(-.5,0,0,1.48,1.48,1.48,ivory)
    elif not head:
        edge=[(11,6),(6,10),(-3,12),(-11,9),(-21,0),(-17,-6),(-7,-6),(-2,-13),(5,-13),(6,-9),(9,-12),(12,-9),(9,-2)]
        for i,p in enumerate(edge):
            q=edge[(i+1)%len(edge)]
            a,c=V((*p,1.6)),V((*q,1.6))
            u,v=[V((x*.29,y*.29,13)) for x,y in (p,q)]
            loft([[(0,0,0),(*p,0),(*q,0)],[(0,0,1.55),a,c]],iron,.08)
            loft([[(0,0,1),a,c],[(0,0,13),u,v]],wood,.08)
            fabric=([navy,blue,blue,navy,blue,blue,navy,sky,navy,blue,navy,blue,blue])[i]
            # Six broad covers. Narrow return faces close the notches between feet.
            def surface(f,g):
                return a.lerp(c,f).lerp(u.lerp(v,f),g)+V((0,0,.73))
            r,s0,h,k=surface(0,0),surface(1,0),surface(1,1),surface(0,1)
            loft([[x-V((0,0,.92)) for x in (r,s0,h,k)],[r,s0,h,k]],fabric,.105)
            if i in (0,2,4,5,6,7,8,9,11,12):
                tube(r,k,.235,wood,8)
                for g in np.arange(.105,.94,.155):
                    tube(surface(-.073,g)+V((0,0,.30)),surface(.136,g+.014)+V((0,0,.27)),.157,rope,7)
            # Chipped paint at the shoe and along the raised joints.
            for j in range(13):
                f=rng.uniform(.045,.955)
                g=rng.uniform(.008,.074) if j<9 else rng.uniform(.13,.8)
                if j>=9: f=.043
                z=V((0,0,.041))
                tube(surface(f,g)+z,surface(f+.03,g+rng.uniform(.01,.065))+z,
                     (.13,.052),wood if j%3 else stain,6,0)
            if i in (5,7):
                spots.append(surface(.54,.27))
        ring(11,3,5,blue)
        if t!=764:
            ring(13,8,(5,4),navy)
            for j in range(11):
                d=V((cos(j*2*pi/11),sin(j*2*pi/11),0))
                tube(d*4.8+V((0,0,13)),d*4.1+V((0,0,20)),.55,blue if j%3 else wood,9)
            for z in (14,14.55,19,19.55):
                ring(z,.45,5.25 if z<16 else 4.8,rope)
            spots.append(V((0,-4.6,19.3)))
        if t in (772,732):
            ring(20,5,5,iron)
            ring(23,1.3,5.35,steel)
        if t==732:
            ring(24,4,8.4,iron)
            ring(25,1,8.55,steel)
            ring(28,19/CE-28,7.2,black)
            for j in range(18):
                a=j*pi/9
                oval(8.25*cos(a),8.25*sin(a),26,.36,.36,.52,rust if j%3 else rim)
    else:
        ring(-1,4,6.7,iron)
        # Hollow muzzle, rolled lip, dark bore and heavy stepped breech.
        def sleeve(y0,y1,r,m):
            tube((0,y0,10),(0,y1,10),r,m,32,.105)
        cast=mat('casting',(.079,.071,.064),.26)
        breech=mat('breech',(.039,.034,.032),.28)
        char=mat('soot',(.022,.018,.016))
        oxide=mat('oxide',(.118,.052,.024))
        sleeve(-21,-17.8,8,breech)
        sleeve(-17.8,-14,7.45,char)
        sleeve(-21.3,-20.7,6.7,black)
        sleeve(-21.55,-21,4.3,breech)
        sleeve(-16.8,-13.5,7.74,breech)
        sleeve(-14,5,7,iron)
        sleeve(-13.5,-12.7,7.3,steel)
        sleeve(3,20,5.88,cast)
        sleeve(3.1,4,6.3,iron)
        sleeve(4,4.42,6.05,rim)
        def shell(rings,m):
            v,f=pieces.setdefault((m,0,True),([],[]))
            start=len(v)
            for y,r in rings:
                v.extend(rot@V((r*cos(a),y,10-r*sin(a))) for a in np.arange(40)*pi/20)
            for j in range(start,len(v)-40,40):
                for i in range(40):
                    a,c=j+i,j+(i+1)%40
                    f.append((a,c,c+40,a+40))
        shell([(19.8,5.88),(27.8,5.88),(28,5.64)],cast)
        shell([(28,5.64),(28.25,6.09),(28.48,6.14),(30.68,6.14)],iron)
        shell([(30.68,6.14),(31.3,5.88),(31.3,4.49)],cast)
        shell([(31.3,4.49),(31.15,4.12),(29,4.12)],char)
        shell([(29,4.12),(20,4.12)],black)
        sleeve(20,20.15,4.69,black)
        for j in range(85):
            a=rng.uniform(0,2*pi)
            y=rng.choice([4.6,27.7,28.5,30.8])+rng.normal()*.46
            r=6.08 if y>28.25 else 5.84
            tube((r*cos(a),y,10+r*sin(a)),(r*cos(a+.054),min(31.1,y+.53),10+r*sin(a+.054)),
                 (.139,.057),oxide if j%4 else char,6,0)
        # A three-turn lashing. Each ply follows a helix around the hawser.
        for turn in range(3):
            def coil(a,phase=None):
                twist=18*a+(phase or 0)
                r=7.49+(.32*cos(twist) if phase is not None else 0)
                y=-12+1.34*turn+.22*sin(a)+(.32*sin(twist) if phase is not None else 0)
                return (r*cos(a),y,10+r*sin(a))
            for j in range(96):
                a=j*pi/48
                for l,m in enumerate([rope,stain,rope]):
                    phase=l*2*pi/3
                    tube(coil(a,phase),coil(a+.07,phase),.343,m,7,0)
        for s in (-1,1):
            for j in range(3):
                def strand(g,l):
                    a=g*25+l*2*pi/3
                    return (s*(7.59-1.95*g+.32*cos(a)),-11.9+j*1.35+2.91*g+.32*sin(a),11+9*g)
                for l in range(3):
                    for k in range(28):
                        tube(strand(k/28,l),strand((k+1.08)/28,l),.352,rope if l else stain,7,0)
            for j in range(3):
                tube((s*7.89,-12+j*.84,11.5),(s*7.8,-10.65+j*.84,14),.62,stain if j==1 else rope,9)
            tube((s*7.98,-10.9,13.2),(s*7.87,-7.45,10.8),(.48,.24),rope)
        profile=[(-15,1,21,1),(-13.6,4.6,22,4.4),(-10,6.2,23,5.45),
                 (-6,6.85,23,6),(-2,6.4,22.5,5.8),(1,6,22,5.1),
                 (4,5.1,21,4.3),(9,3.65,19,3),(13.5,2.45,17.9,1.85),(15,1.7,17.3,.8)]
        # Sculpt sockets into the cranium itself. Paint only the upper brow.
        from math import exp,hypot
        def skull(y,a):
            for p,q in zip(profile,profile[1:]):
                if y<=q[0]: break
            f=(y-p[0])/(q[0]-p[0])
            w,z,h=[i+(j-i)*f for i,j in zip(p[1:],q[1:])]
            u=abs(a)
            d=hypot((y-1.4)/3.1,(u-1.32+.036*y)/.49)
            cheek=exp(-((y+.6)/4.8)**2)
            brow=exp(-((u-.78)/.26)**2-((y-.6)/4.1)**2)
            nose=hypot((y-13.31)/1.37,(u-.45)/.24)
            depth=3.1*max(0,1-d*d)**1.32+.8*max(0,1-nose*nose)
            x=(w+2.29*cheek+1.1*brow-depth)*sin(a)
            z+=(h-depth)*cos(a)+.77*brow-.42*exp(-(a/.135)**2)
            m=bone
            if d<.64 or nose<.76: m=char
            elif d<.84 or nose<1: m=stain
            elif hypot((y+1.4)/2.29,(u-.804+.053*y)/.23)<1+.09*sin(8*y): m=amber
            elif (u>1.8 and y<3 and sin(y*.94+u*6)>.4) or (y<-11 and cos(7*a+y)>.56): m=stain
            return (x,y,z),m
        grid=[[skull(y,a) for a in np.linspace(-pi,pi,81)] for y in np.linspace(-15,15,91)]
        indices={}
        for row,nxt in zip(grid,grid[1:]):
            for i in range(80):
                v,faces=pieces.setdefault((row[i][1],0,True),([],[]))
                index=indices.setdefault(row[i][1],{})
                face=[]
                for r,j in ((row,i),(row,i+1),(nxt,i+1),(nxt,i)):
                    point=r[j][0]
                    if point not in index:
                        index[point]=len(v)
                        v.append(rot@V(point))
                    face.append(index[point])
                faces.append(tuple(face))
        oval(0,-14.88,21,.99,.24,.94,stain)
        oval(0,14.91,17.3,1.69,.25,.76,stain)
        for y,a in [(-11,.92),(-7,-.7),(3,.41),(9,-.36)]:
            for j in range(6):
                p=skull(y,a)[0]
                a+=.058*(-1 if a>0 else 1)+.076*(-1)**j
                y+=.61
                tube(p,skull(y,a)[0],.078,wood,5,0)
        for s in (-1,1):
            tube((s*6.8,-1,19.8),(s*2.15,13,16.6),(1.27,.42),bone)
            tube((s*2.1,8.6,20.45),(s*.93,15.75,17.3),(.68,.31),ivory)
            path=[(6,0,19,1.85),(8,4,15,1.66),(9.6,8,11,1.42),(10.5,13,8,1.18),(10.25,17,7,.97),(9,21,7,.64),(7,24,8,.08)]
            for _ in range(2):
                path=[path[0]]+[tuple((1-f)*np.array(a)+f*np.array(b))
                      for a,b in zip(path,path[1:]) for f in (.25,.75)]+[path[-1]]
            rows=[]
            for i,(x,y,z,r) in enumerate(path):
                d=V(path[min(i+1,len(path)-1)][:3])-V(path[max(i-1,0)][:3])
                d.x*=s
                R=d.to_track_quat('Z','Y').to_matrix()
                rows.append([V((s*x,y,z))+R@V((.81*r*cos(a),.81*r*sin(a),0)) for a in np.arange(14)*pi/7])
            loft(rows[:6],stain,0,True)
            loft(rows[5:],ivory,0,True)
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
        if head:
            # End centres measured from the old pack model. A single affine
            # projection along the whole bore keeps both diagonals straight.
            j=(t-572)//4
            k=min(j,16-j)
            mx,my,bx,by=[(0,-33.06,0,-3.72),(10.32,-32.62,-7.18,-4.52),
                (17.72,-30.51,-12.73,-5.88),(27.91,-24.07,-18.12,-9.26),
                (31,-15.86,-20.7,-15.86),(27.91,-5.40,-18.12,-23.10),
                (17.72,2.61,-12.73,-29.89),(10.32,5.28,-7.18,-33.40),(0,6.68,0,-34.31)][k]
            x,y,z=rot.transposed()@v
            if z<=3.01 and abs(y)<7 and abs(x)<7:
                return np.array([v.x,-9-.52*v.y-.6*z])
            f=(y+21)/52.3
            axis=np.array([(bx+(mx-bx)*f)*(1 if j<=8 else -1),by+(my-by)*f])
            delta=np.array([x*cos(angle),-.65*x*sin(angle)-(z-10)*(.86 if k<=4 else .78)])
            # Foreshorten the end faces towards the two axial views.
            rear=min(1,max(0,(-y-6)/13))
            front=min(1,max(0,(y-12)/15))
            if k<4 and delta[1]>0:
                delta[1]*=1-rear*[.76,.72,.6,.39][k]
            if k<=2:
                delta[1]*=1-front*[.42,.38,.24][k]
            if k>=5 and delta[1]<0:
                delta[1]*=1-rear*[0,.06,.24,.31][k-5]
            if k in (2,6): delta[0]*=1-.31*max(front,rear)
            if k in (1,7): delta[0]*=1-.30*rear-.10*front
            if k in (3,5): delta[0]*=1-.12*rear
            if k==3 and z>17: delta[1]+=.11*(z-17)
            if k in (3,5): delta[1]*=1+.2*front
            if k==8: delta[1]*=1-.22*front
            return axis+delta
        d=project(v)-anchor
        return anchor+d*np.where(d<0,neg,pos)
    if t==732:
        # Tied leather pouch and loose turns of hawser beside the left shoe.
        oval(-11,-9,2.35,2.35,2.1,2.5,stain)
        tube((-11,-9,3),(-11.2,-9,5.75),(1.32,.86),stain,9)
        oval(-11.1,-9,4.54,1.1,1,.39,rope)
        for j in range(44):
            def spiral(i):
                a=i*.42
                r=.89+i*.05
                return (-15+r*cos(a),-10.4+r*.8*sin(a),.47+.11*sin(3*a))
            tube(spiral(j),spiral(j+1),.32,rope,7,.025)
    def world(v):
        x,y=screen(v)
        return ground(A+col*W+x,Y+y,v.z*PX)
    if head:
        projected=np.array([screen(v) for vs,_ in pieces.values() for v in vs])
        print('delta',t,(np.r_[projected.min(0),projected.max(0)]-target(t)).round(2))
        print('bearing',t,round(np.linalg.norm(screen(V((0,0,0)))-socket()-[0,-9]),4))
    for (m,b,smooth),(vs,fs) in pieces.items():
        if step=="block": m=material("block",(.28,)*3)
        ob=mesh_object(m.name,[world(v) for v in vs],fs,m,smooth)
        if b:
            mod=ob.modifiers.new('Edge','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True
    return [np.rint(screen(p)).astype(int) for p in spots]

path=K.R+'art/prototype/out/'+N+'_'
sand=(211,173,119)
def reference_image(level='goal',x=0,y=0):
    import subprocess
    dst=path+level+'.bmp'
    if level=='goal':
        args=['-z','640','960',D+'gameview.png']
        size=(640,960,3)
    else:
        args=['-c','128','360','--cropOffset',str(y),str(x),K.R+'art/design/maps/'+level+'/map.jpg']
        size=(128,360,3)
    if not os.path.exists(dst):
        subprocess.run(['sips',*args,'-s','format','bmp','--out',dst],check=True,stdout=subprocess.DEVNULL)
    return np.fromfile(dst,np.uint8,offset=54).reshape(size)[:,:,::-1]

def savejpg(name,pic,out=D):
    import subprocess
    K.png(path+name+'.png',pic.shape[1],len(pic),pic.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',path+name+'.png','--out',out+name+'.jpg'],check=True)

def neighbors():
    row=np.full((390,1440,3),sand,np.uint8)
    left=20
    for unit in 'clanhall_wagon mute_mobile_derrick mute_drillrig war_mastodon berserker'.split():
        data=open(K.R+'bin/HD/'+unit+'.hds','rb').read()
        w,h,o=struct.unpack_from('<iiI',data,44)
        p=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        row[385-h:385,left:left+w]=p[:,:,2::-1]+row[385-h:385,left:left+w]*(1-p[:,:,3:]/255)
        left+=w+14
    return row

def compare(seq):
    data=load(path+step+'.png',vivid=1.08,contrast=1.07,blue=1.5)
    tiles=dict(zip(seq,np.hsplit(data,len(seq))))
    goal=reference_image()
    pic=np.full((1080,1440,3),sand,np.uint8)
    pic[:320,:320]=goal[:640:2,:640:2]
    for i,t in enumerate(seq):
        old=np.full((352,352,3),sand,np.uint8)
        new=old.copy()
        for k in ([732,t] if t!=732 else [732]):
            ox,oy,q,_=frame(k)
            r=q.repeat(4,0).repeat(4,1)
            dst=old[(Y-oy)*4:,(A-ox)*4:][:len(r),:r.shape[1]]
            dst[r>0]=P[r[r>0]]
            px=tiles[k]
            new[:]=px[:,:,2::-1]+new*(1-px[:,:,3:4]/255)
        if step=='block':
            new=np.uint8(.5*old+.5*new)
        j=i+1
        x,y=j%4*360,j//4*345
        for off,img in enumerate((old,new)):
            pic[y+60:y+236,x+off*180:x+off*180+176]=img[29:293,44:308][np.arange(176)*3//2][:,np.arange(176)*3//2]
    pic[690:]=neighbors()
    savejpg('outline' if step=='block' else step,pic,D if step=='block' else path)
if step in ('block','preview','trial','render'):
    sc=reset()
    short_shadows()
    preview=step!='render'
    seq=[732,616,588,572,580,596,604] if preview else tables[:1]+tables[2:]
    lines=[]
    for i,t in enumerate(seq):
        spots=model(t,i)
        if t in (768,772):
            lines.extend('weld %d %d %d\n'%(x,y,(t-764)//4) for x,y in spots)
    camera(sc,W*len(seq),W,4)
    render(sc,N+'_'+step+'.png',4 if preview else 12,True)
    if preview: compare(seq)
    if not preview: open(H+'.fx','w').writelines(lines)
    if preview: sys.exit()

path=K.R+'art/prototype/out/'+N+'_'
if step in ('render','pack'):
    data=load(path+'render.png',vivid=1.08,contrast=1.07,blue=1.5)
    cells={t:c.copy() for t,c in zip(tables[:1]+tables[2:],np.hsplit(data,21))}
    for t in tables[5:]:
        cells[t][:,:,4]=0
    # The projectile is outside this revision. Preserve even its sampling noise.
    baseline=path+'pass1.hds'
    if os.path.exists(baseline):
        prior=open(baseline,'rb').read()
        ox,oy,_,im=frame(444)
        v,w,h,m,x0,y0,cw,ch,offset=struct.unpack_from('<4I4iI',prior,20+5*36)
        assert (w,h,v)==K.raw_hash(L,im)
        y0+=4*(Y-oy)
        x0+=4*(A-ox)
        cells[444][:]=0
        cells[444][y0:y0+ch,x0:x0+cw,:4]=np.frombuffer(prior,np.uint8,cw*ch*4,offset).reshape(ch,cw,4)
    # Placement silhouette uses the southwest assembly without ground.
    base=cells[732]
    gun=cells[616]
    ghost=base.copy()
    ghost[:,:,:4]=np.rint((gun[:,:,:4]+base[:,:,:4]*(1-gun[:,:,3:4]/255))*.5)
    ghost[:,:,4]=np.rint(base[:,:,4]*(1-gun[:,:,3]/255))
    # Placement omits the little ground props.
    ghost[4*(Y+15):,:4*(A-7)]=0
    cells[860]=ghost
    y,x=np.mgrid[:W*4,:W*4]/4
    x-=A
    y-=Y
    rng=np.random.default_rng(29)
    grit=rng.normal(size=x.shape)
    # Filter at HD resolution, without expanding a grid of original pixels.
    grain=sum(np.roll(grit,(i,j),(0,1)) for i in range(-2,3) for j in range(-2,3))/5
    radius=np.hypot((x-1)/28,(y-17)/17)
    earth=np.clip((1-radius+.031*grain+.039*grit)*3.6,0,.84)
    soil=np.clip([47,93,145]+(grit*11+grain*6+6*np.sin(x+y*.64))[...,None],0,255)
    for _ in range(230):
        a=rng.uniform(0,2*np.pi)
        r=rng.uniform(.39,1.03)
        dx=x-1-28*r*np.cos(a)
        dy=y-17-17*r*np.sin(a)
        size=rng.uniform(.19,.72)
        rock=np.hypot(dx+.34*dy,dy*1.45)<size
        soil[rock]=np.clip(rng.uniform(.72,1.04)*np.array([70,99,132])-
            ((dx[rock]+dy[rock])/size*34)[:,None],0,255)
        earth[rock]=np.maximum(earth[rock],np.clip((1.07-r)*3,0,.92))
    shadow=np.clip((1-np.hypot((x-2)/17,(y-12)/10))*3,0,.48)
    shadow=np.maximum(shadow,np.clip(1-np.hypot((x+11.6)/6,(y-18)/2.6),0,.51))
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
    def tile(ts,old=False,red=False,bg=sand):
        a=np.full((W*4,W*4,3),sand,np.uint8)
        if isinstance(bg,np.ndarray): a[20:340,56:296]=bg.repeat(2,0).repeat(2,1)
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
    pic=np.full((8*312,8*312,3),sand,np.uint8)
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
    assert len(fx)==6 and sorted(k for _,_,k in fx)==[1,1,1,2,2,2]
    K.png(path+'check.png',len(pic),len(pic),pic.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','97',path+'check.png','--out',D+'check.jpg'],check=True)

    savejpg('states',pic)
    previous=path+'pass1.hds'
    if not os.path.exists(previous):
        previous=K.R+'art/prototype/out/queue/'+N+'-v1.hds'
    olddata=open(previous,'rb').read()
    assert len(data)<=len(olddata)*1.3
    prior={}
    for i,t in enumerate(tables):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',olddata,20+36*i)
        key=v,w,h,m
        assert key in entries
        p=np.frombuffer(olddata,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        prior[key]=x,y,p,None
        new=entries[key]
        assert new[2][:,:,3].max()==(128 if t==860 else 255)
        if t in tables[5:]:
            assert not new[3].any()
        print('changed',t,not np.array_equal(new[2],p))
    current=entries
    sheet=np.full((1510,1440,3),sand,np.uint8)
    goal=reference_image()
    sheet[:460,:580]=goal[:460,:580]
    for j,t in enumerate((616,588,604)):
        a=tile([732,t])
        sheet[80:400,580+280*j:860+280*j]=a[16:336,36:316]
    for j,ground_args in enumerate([('mute_12',700,1560),('mute_17',2900,3000),
                                    ('surv_25',1800,1100),('surv_20',1900,1500)]):
        terrain=reference_image(*ground_args)
        for k,ts in enumerate(([732,616],[732,596],[732,604],[732,580])):
            for r in range(3):
                entries=prior if r==1 else current
                a=tile(ts,r==0,bg=np.pad(terrain[:,120*r:120*r+120],((16,16),(0,0),(0,0)),mode="reflect"))
                y,x=460+j*160,k*360+r*120
                sheet[y:y+160,x:x+120]=a[20:340:2,56:296:2]
    sheet[1120:]=neighbors()
    savejpg('wasteland',sheet)

if step in ('render','pack','check'):
    check()
