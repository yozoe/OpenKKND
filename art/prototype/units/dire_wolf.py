"""Dire wolf and mutant dwarf. Queue steps: preview, first, second, pack."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K
if sys.argv[-1]!='check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load
    V = Vector
else:
    OUT = K.R+'art/prototype/out'


NAME = "dire_wolf"
CELL, ANCHOR = (72, 60), (28, 29)
TABLES = [(1648,[0]), (1712,[0,1,2,3,0]), (1776,list(range(4,11)))]
blue, light, navy = (.014,.135,.54), (.04,.235,.68), (.013,.048,.14)
fur, ash, black = (.028,.027,.028), (.058,.055,.052), (.009,.008,.007)
hide, rust, skin = (.072,.034,.017), (.27,.109,.038), (.29,.206,.09)
ivory, grey, slate = (.345,.245,.134), (.19,.173,.15), (.108,.098,.089)
iron, steel = (.09,.084,.078), (.103,.098,.088)

# Local paw targets (forward, height) for three independent pairs.
# Contact advances backwards four pixels per beat including the loop seam.
# The middle pair gathers before the leading foreleg extends.
stride = [
    ((10.4,0),(6.3,0),(2.35,0),(-1.6,0),(-5.45,0),(-9.95,0)),
    ((6,0),(3,0),(-1,0),(-4,0),(-5,1),(-8,2)),
    ((2,0),(6,4),(-5,0),(-1,4),(-4,0),(-8,0)),
    ((4,5),(13,7),(0,4),(-5,2),(-8,0),(-12,0)),
    ((12,8),(17,9),(6,5),(1,4),(-12,0),(-15,2)),
    ((19,10),(16,9),(10,7),(6,6),(-16,5),(-11,4)),
    ((16,6),(12,4),(9,3),(4,2),(-13,4),(-8,5)),
    ((10,0),(7,0),(3,0),(0,0),(-9,2),(-5,4))]
bob = [0,-.6,-.9,.2,1.4,2,1.6,.6]


def build(row):
    k = max(0,row-3)
    dz = bob[k]
    m, hard = Mesh(), Mesh()
    rng = np.random.default_rng(19)

    def ball(p, r, c, mesh=m, n=12):
        v = []
        for a in np.linspace(-1.53,1.53,9):
            for b in np.arange(n)*2*math.pi/n:
                v.append((p[0]+r[0]*math.cos(a)*math.cos(b),
                          p[1]+r[1]*math.cos(a)*math.sin(b),p[2]+r[2]*math.sin(a)))
        mesh.add(v,grid_faces(9,n),c)

    def bone(a,b,r,t,c):
        a,b = V(a),V(b)
        m.tube([a,a.lerp(b,.32),b],[r,r*1.04,t],c)
        ball(a,(r,r,r),c)
        ball(b,(t,t,t),c)

    def lock(p,delta,r,c):
        p = V(p)
        m.tube([p,p+V(delta)*.38,p+V(delta)],[r*.72,r,.035],c,6)

    # Section widths from the plan, heights from the sheet profile, stretched
    # vertically to fit the original's raised saddle and rider.
    reach = [0,0,.6,1,1.5,2,1.8,.5][k]
    lift = [0,-1,-.6,.5,1,1,.2,-.5][k]
    sections = [(-9,14,1,1),(-7,14,3.6,4),(-5,14,4,4.4),
                (0,14,3.6,4.2),(4,14,4.3,5.1),(6,14.4,4.1,5.2),
                (8,15,3.6,4.6),(10+reach,15+lift,3,3.7),(12+reach,15+lift,2.2,2.6)]
    verts, cols = [], []
    for y,z,w,h in sections:
        for a in np.arange(24)*math.pi/12:
            verts.append((w*math.sin(a),y,z+dz+h*math.cos(a)))
            cols.append(blue if math.cos(a)>-.44 else fur)
    m.add(verts,grid_faces(len(sections),24),cols)
    for y,z,w,h in sections[1:-1]:
        for a in np.linspace(-1.64,1.64,13):
            top = math.cos(a)
            lock(((w-.35)*math.sin(a),y+rng.uniform(-.6,.6),z+dz+(h-.35)*top),
                 (math.sin(a)*.95,-rng.uniform(2,3.6),top*2.7-1.8),.68,
                 rng.choice([blue,light,blue,navy] if top>-.1 else [ash,fur]))
    # Articulated brush
    tail = []
    for i in range(10):
        f=i/9
        tail.append(V((math.sin(k*.9)*f*1.6,-6-f*(8.5+reach),
                       15+dz-7*f**1.5+f*[0,1,3,4,6,6,3,2][k])))
    m.tube(tail,np.linspace(1.55,.15,10),navy)
    for i,p in enumerate(tail[:-1]):
        for s in (-1,0,1):
            r=1.5-i*.125
            lock(p+V((s*r*.55,0,r*.6)),(s*r*.45,-2,-.25-i*.13),r*.55,blue if s else light)

    def head(x,y,z):
        return V((x,y+reach,z+dz+lift))
    ball(head(0,12,15),(2.98,2.9,3.1),ash)
    m.tube([head(0,13,15),head(0,15,14.4),head(0,16.7,14)],[2.2,1.55,.96],fur)
    ball(head(0,16.6,14.45),(1,.65,.7),black)
    ball(head(0,15,13.35),(1.2,1.8,.52),black)
    ball(head(0,12.6,17.25),(2.64,2.74,1.34),blue,hard)
    for s in (-1,1):
        lock(head(s*1.8,11,16.6),(s*1.4,-1,4.1),1.12,fur)
        lock(head(s*2,11.65,17),(s*.96,-.9,3),.61,black)
        ball(head(s*1.94,14.12,15.84),(.54,.55,.46),black)
        ball(head(s*2,14.48,15.86),(.3,.31,.24),(.95,.39,.025))
        for j in range(4):
            lock(head(s*2.28,12+j*.32,16-j*.55),(s*1.15,-2,-1.5),.62,ash if j%2 else fur)
        for j in range(3):
            ball(head(s*(1.9-j*.45),12.5+j,18.17),(.22,.24,.2),rust,hard)

        # Exposed teeth against the dark lower jaw.
        for j in range(3):
            lock(head(s*(1.65-.21*j),14.7+j*.73,14.3),
                 (0,.19,-1.52 if j==1 else -1),.33,ivory)
        lock(head(s*1.16,16.21,13.02),(0,.36,1.1),.3,ivory)
    # Swept horns part the ridge of guard hairs in front of and behind the saddle.
    for y,z,h in [(-6,17.65,2.25),(-4,18,2.6),(5,19,3.5),(7,19,3),(9,18.6,2.5)]:
        for s in (-1,1):
            lock((s*1.46,y,z+dz),(s*.65,-2.25,h),.63,ivory)

    # Three connected bones per limb. The hock folds up during recovery.
    # The middle pair runs in the outer lane to clear the gathering hind paws.
    for i,(y,h) in enumerate(stride[k]):
        pair=i//2
        s=1 if i%2==0 else -1
        x=s*(2.84,3.36,2.65)[pair]
        root=V((x,(6.7,0,-6.25)[pair],14+dz))
        paw=V((s*(3.02,4.35,2.29)[pair],y,h+.81))
        joint=root.lerp(paw,.42)
        joint.y+=(-1.48,-1.2,1.52)[pair]*(1-.07*h)
        if pair==1:
            joint.x+=s*1.25
        wrist=root.lerp(paw,.79)
        wrist.y-=(.72,1,1.5)[pair]
        wrist.z+=h*.14
        if not k:
            # Stagger the two ranks so both sets of paws clear the belly in profile.
            paw.x=s*(1.58,2.05,1.43)[pair]
            joint.x=s*(2.38,2.84,2.27)[pair]
            joint.y=(7.2,-.5,-6.24)[pair]+s*1.88
            wrist.x=paw.x
            wrist.y=y-.82
        bone(root,joint,1.88,1.13,slate)
        bone(joint,wrist,1.01,.73,grey)
        bone(wrist,paw,.76,.67,slate)
        ball(paw,(1.04,1.31,.81),slate)
        for j in (-1,0,1):
            toe=paw+V((j*.57,.86,-.23))
            ball(toe,(.42,.63,.54),grey)
            lock(toe,(0,.95,-.24),.22,black)
        for j in range(5):
            lock(root+V((s*1.19,.65*j-1.28,1.7)),
                 (s*.55,-1.55,-4.45+.32*(j%2)),.83,blue if j%3 else light)
        ball(root+V((s*.68,0,.99)),(1.44,2.65,2.73),blue)
        # Two raised diagonal scars anchored to the near surface.
        for j in range(2):
            p=root+V((s*2.06,.62-j*.95,2-j*.51))
            m.tube([p,p+V((s*.13,-.78,-.92)),p+V((0,-1.14,-1.57))],
                   [.04,.19,.04],(.39,.18,.112),6)

    def at(x,y,z):
        return V((x,y,z+dz))
    for y in (-2,2):
        m.tube([at(3.94*math.sin(a),y,14+4.48*math.cos(a)) for a in np.linspace(0,6.29,25)],.38,hide)
    ball(at(0,-.75,18.14),(4.36,3.66,1.22),hide)
    ball(at(0,-.8,19.85),(3.36,2.58,2.16),fur)
    lean=[0,.25,-.25,-.65][row] if row<4 else 1.2
    # Short wide torso, humped pelt and ragged cobalt mantle.
    bone(at(0,-.83,21.4),at(0,-1+lean,25.95),2.95,3.82,blue)
    ball(at(0,-2+lean,26),(4.15,3.38,3.85),navy)
    for j in range(-5,6):
        z=28.3-.08*j*j
        lock(at(.72*j,-2.92+lean,z),(.25*j,-3.51,-5.6+j%3),1.11,
             (light,blue,blue)[j%3])
    ball(at(0,-.83,21.86),(3.56,3,.79),hide)
    skull=at(0,1.09+lean,30.25)
    ball(skull,(2.52,2.33,2.66),skin)
    ball(skull+V((0,1,-.97)),(1.99,1.73,1.67),skin)
    ball(skull+V((1.36,.28,1.42)),(1.31,1.38,1.38),skin)
    sore=(.27,.116,.057)
    for j in range(6):
        a=j*2.4
        ball(skull+V((1.63*math.sin(a),1.58*math.cos(a),1.93)),
             (.49,.51,.53),sore if j%2 else skin)
    m.tube([skull+V((-.94,-1,2.31)),skull+V((-.83,.61,2.55)),
            skull+V((-.63,2,1.51)),skull+V((-.53,2.4,.33))],[.34,.43,.33,.12],blue)
    ball(skull+V((0,2.56,-.66)),(.56,.61,.56),sore)
    ball(skull+V((0,2.35,-1.43)),(1.28,.37,.39),black)
    for s in (-1,1):
        ball(skull+V((s*2.43,.06,-.47)),(.56,.52,.83),sore)
        eye=skull+V((s*.98,2.12,.01))
        if s>0:
            ball(eye,(.91,.69,.87),sore)
            ball(eye+V((.05,.31,.24)),(.73,.44,.6),skin)
        else:
            ball(eye,(.77,.45,.48),black)
            ball(eye+V((.06,.41,-.04)),(.29,.17,.2),ivory)
        lock(eye+V((s*.76,-.31,.75)),(-s*1.54,.72,-.67),.53,skin)
        lock(skull+V((s*1.4,1.63,-.99)),(s*.38,-.1,-2.94),.78,ash)
        lock(skull+V((s*.86,2.51,-1.85)),(0,.24,.96),.27,ivory)
        knee=at(s*4.68,1.24,18.81)
        bone(at(s*2,-1,20.6),knee,1.78,1.34,blue)
        bone(knee,at(s*4.85,.29,16.61),1.02,.86,hide)
        ball(at(s*4.85,.95,16.36),(1.05,1.53,.87),hide)
        m.tube([at(s*4.85,.38,17.24),at(s*4.85,.44,17.69)],1.06,iron)
        ball(at(s*3.37,-2,20.46),(.98,1.23,1.14),hide)
        lock(at(s*4.13,-2,20.44),(s*.55,-.7,-3),.44,ivory)

    angle = [0,.025,.42,.86][row] if row<4 else -.17
    def gun(d,z=0):
        return at(-1.15,1.55+lean+d*math.cos(angle)-z*math.sin(angle),
                  (27.8 if not k else 26.3)+d*math.sin(angle)+z*math.cos(angle))
    for s in (-1,1):
        big=s>0
        r=1.97 if big else 1.25
        shoulder=at(s*3.6,-.82+lean,26.74+big*.55)
        elbow=at(s*(4.81 if big else 4.08),1.62+lean,24+max(0,angle)*3)
        hand=gun(2 if not big else 5.48,-.65)
        bone(shoulder,elbow,r,.81*r,skin)
        bone(elbow,hand,.87*r,.62*r,skin)
        ball(shoulder+V((0,-.63,1)),(1.91,2.22,1.25),slate if big else blue)
        for j in range(3):
            lock(shoulder+V((s*1.12,-.83*j,1.69)),(s*.95,-1.83,-2.06),
                 .75,grey if big else light)
        lock(shoulder+V((s*.85,-.68,1.88)),(s*1.47,-1.37,1.91),.69,ivory)
        if big:
            m.tube([shoulder.lerp(elbow,f) for f in (.37,.56)],1.98,blue)
            for j in range(3):
                ball(elbow.lerp(hand,.21*j)+V((.34,.82,1.14)),(.46,.51,.44),sore)
        else:
            m.tube([elbow.lerp(hand,f) for f in (.32,.55)],1.15,iron)
        ball(hand,(.71*r,.68*r,.66*r),skin)
    for start,end,r,c,z in [(-2,2,.66,hide,0),(1,7,.58,iron,0),(6,12.4,.34,steel,0),
                             (12,12.7,.46,iron,0),(1,4.6,.39,iron,.94),(4,4.7,.52,steel,.94)]:
        hard.tube([gun(start,z),gun(end,z)],r,c)
    for j in range(5):
        hard.tube([gun(5.9+j*.33),gun(6.11+j*.33)],.61,(.34,.23,.13))
    for mesh,name,rough,metal in [(m,'pelt',.82,0),(hard,'plates',.73,.18)]:
        # Lift the deep blue midtones and keep bone highlights warm.
        mesh.c = [c * (1.18 if c[0,0]>.25 else 1.52) for c in mesh.c]
        mesh.out(name,Matrix.Scale(PX,4),rough,metal)


def draw(step):
    preview=step=="preview"
    sc=reset()
    short_shadows()
    # The original shadow falls directly under the animal, even at the nose.
    main=max((o for o in sc.objects if o.type=="LIGHT"),key=lambda o:o.data.energy)
    main.rotation_euler=V((0,-.025,-1)).to_track_quat("-Z","Y").to_euler()
    dirs=[0,2,4,6,8,12,14] if preview else range(16)
    rows=[0,5] if preview else (range(5) if step=="first" else range(5,11))
    for j,row in enumerate(rows):
        before=set(sc.objects)
        place(lambda:build(row),[(-d*math.pi/8,ground(i*CELL[0]+ANCHOR[0],j*CELL[1]+ANCHOR[1]+9.6))
                                 for i,d in enumerate(dirs)])
        # Match the foreshortening of the original north and south views.
        for ob in set(sc.objects)-before:
            i=round((ob.location.x/PX-ANCHOR[0])/CELL[0])
            ob.scale.y *= 1-.16*math.cos(dirs[i]*math.pi/8)**2
    mesh_object('sand',[(-30,-150,0),(160,-150,0),(160,30,0),(-30,30,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CELL[0],len(rows)*CELL[1],4)
    render(sc,NAME+('_preview.png' if preview else '_'+step+'.png'),6 if preview else (7 if step=="first" else 6),True)


if __name__=='__main__' and sys.argv[-1] in ('preview','first','second'):
    draw(sys.argv[-1])


def pack():
    sheet=np.concatenate([load(os.path.join(OUT,NAME+'_'+step+'.png'),vivid=1.15,contrast=1.15)
                          for step in ('first','second')])
    p=Pack()
    for t,rows in TABLES:
        for d in range(16):
            for f,row in enumerate(rows):
                p.add(NAME,19,t+4*d,d,f,sheet,d,row,CELL,ANCHOR)
    p.save(NAME)


def check():
    import subprocess
    data=open(K.R+'bin/HD/dire_wolf.hds','rb').read()
    magic,ver,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.asarray(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    base=l.tab('MOBD')[19]
    seen=set()
    pairs=[(1648,d,0) for d in range(16)]
    for d in (4,7):
        pairs.extend((t,d,f) for t,rows in TABLES[1:] for f in range(len(rows)))
    canvas=np.empty((1600,1600,3),np.uint8)
    extra=[(t,d,f) for d in (0,8) for t,f in ((1712,3),(1776,1),(1776,4),(1776,6))]
    detail=np.empty((400,1600,3),np.uint8)
    masks=[]
    for t,rows in TABLES:
        for d in range(16):
            start=l.u(base+t+4*d)+4
            assert start+4*len(rows) not in l.ptr
            for f in range(len(rows)):
                frame=l.u(start+4*f)
                ox,oy=struct.unpack_from('<ii',l.d,frame)
                im=l.u(frame+12)
                w,h,v=K.raw_hash(l,im)
                key=(v,w,h,l.u(im+4)&1)
                seen.add(key)
                dx,dy,cw,ch,offset=index[key]
                a=np.frombuffer(data,np.uint8,cw*ch*4,offset).reshape(ch,cw,4)
                mask=np.frombuffer(data,np.uint8,cw*ch,offset+cw*ch*4).reshape(ch,cw)
                masks.append((mask[a[...,3]>240]>128).mean())
                if (t,d,f) not in pairs+extra:
                    continue
                more=(t,d,f) in extra
                j=(extra if more else pairs).index((t,d,f))
                height=200 if more else 160
                top,left=j//4*height,j%4*400
                tile=(detail if more else canvas)[top:top+height,left:left+400]
                tile[:]=(210,177,125) if j%2 else (221,191,143)
                # Align both images to the frame origin.
                y=(63 if d==10 else 59 if 7<=d<=9 else 73)+(height-160)//2-4*oy
                x=83-4*ox
                split,origin=166,263
                q=np.frombuffer(l.sprite(im)[2],np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
                if (t,d,f)==(1648,4,0):
                    # Index 17 is the baked shadow. Ignore faint penumbra in HD.
                    for name,shadow,scale in [('original',(q==17)&(np.arange(q.shape[0])[:,None]>=q.shape[0]//2),4),('HD',(a[...,3]>=115)&(a[...,3]<230)&(a[...,:3].max(-1)<15),4)]:
                        yy,xx=np.where(shadow)
                        print(name,'shadow span', (np.ptp(xx)+1)/scale,(np.ptp(yy)+1)/scale)
                tile[y:y+4*h,x:x+4*w][q!=0]=pal[q[q!=0]]
                x+=dx+origin-83
                y+=dy
                sl=np.s_[max(0,-y):min(ch,height-y),max(0,split-x):min(cw,400-x)]
                edge=a[...,3].copy()
                edge[sl]=0
                if edge.max()>80: print('edge',t,d,f,edge.max())
                src=a[sl]
                x,y=max(split,x),max(0,y)
                dst=tile[y:y+src.shape[0],x:x+src.shape[1]]
                dst[:]=np.minimum(255,src[...,2::-1]+dst*(1-src[...,3:]/255))
    assert seen==set(index) and min(masks)>.08
    print('Verified',len(seen),'team range',min(masks),max(masks))
    out=os.path.join(OUT,NAME+'_check.png')
    K.png(os.path.join(OUT,NAME+"_ends.png"),1600,400,detail.tobytes())
    K.png(out,1600,1600,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',out,'--out',
                    K.R+'art/design/dire_wolf/check.jpg'],check=True)


if __name__=='__main__' and sys.argv[-1]=='pack':
    pack()
    check()

if __name__=='__main__' and sys.argv[-1]=='measure':
    a=load(os.path.join(OUT,NAME+'_preview.png'),vivid=1.15,contrast=1.15)
    q=a[a[...,3]>242][:,2::-1]/255
    print('brightness',np.mean(q[q.max(-1)>.1]@[.299,.587,.114]))
    for j in range(a.shape[0]//240):
        for i in (0,1,2,4):
            c=a[j*240:j*240+240,i*288:i*288+288]
            y,x=np.where(c[...,3]>240)
            print(j,i,x.min()/4-28,x.max()/4-28,y.min()/4-29,y.max()/4-29)

if __name__=='__main__' and sys.argv[-1]=='check':
    check()
