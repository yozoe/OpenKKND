"""Survivors ATV. Queue Blender with preview, body, gun, pack in that order."""
import os
import sys
import struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from vehicles import Mesh, place, grid_faces
from hdpack import Pack, load
import kknd_assets as K

BLUE = (.012, .053, .223)
EDGE = (.018, .079, .294)
STEEL = (.104, .096, .089)
SILVER = (.221, .207, .19)
IRON = (.047, .043, .041)
BLACK = (.013, .012, .011)
RUST = (.18, .056, .019)
DUST = (.095, .064, .039)
NAVY = (.008, .039, .159)
W = Matrix.Scale(PX, 4)
BODY = ((72, 68), (32, 39))
GUN = ((56, 56), (28, 30))
DESIGN = os.path.join(K.R, "art/design/atv")


def box(m, center, size, color):
    p, r = np.array(center), np.array(size) / 2
    m.box(p-r, p+r, color)


def shell(m, sections, color):
    # Chamfered cross sections traced from side and plan. Follow the top from left to right.
    verts = []
    for y, width, top, bottom, chamfer in sections:
        for s, z in [(-.64, top), (.64, top), (1, top-chamfer), (.94, bottom+1),
                     (.62, bottom), (-.62, bottom), (-.94, bottom+1), (-1, top-chamfer)]:
            verts.append((width*s, y, z))
    if color == BLUE:
        color = [BLUE, BLUE, NAVY, IRON, IRON, IRON, IRON, NAVY] * len(sections)
    m.add(verts, grid_faces(len(sections), 8), color)


BLOCK = sys.argv[-1] == "block"
PROFILE = [(-12,5.9,12.1,5,1),(-4,7.55,19,4,2.7),(10,7.55,19,6,2.7),
           (14,6.75,18.3,10,2.4),(17,4.7,17.3,12,2),(18.6,2,16.3,14,1)]


def block():
    m = Mesh()
    shell(m, PROFILE, STEEL)
    box(m,(0,-15.7,9),(10.8,8,6),STEEL)
    for s in (-1,1):
        for y in (-10.6,0,10.6):
            m.tube([(s*x,y,5.1) for x in (8.5,9.4,15.6,16.6,17.5)],
                   [3.9,5.1,5.1,3.9,2.45],STEEL,32)
        box(m,(s*8,5.3,15),(2.5,4.8,3),STEEL)
    m.out("grey",W,.7,0,False)
    m = Mesh()
    box(m,(0,.3,5),(6,15,5),STEEL)
    m.tube([(0,-7,5),(0,-20.4,5)],.88,STEEL)
    m.tube([(0,0,0),(0,0,3)],2,STEEL)
    m.out("test gun",W,.7,0,False)


def record(p,d,t,f=0):
    L=p.L
    a=L.u(L.u(L.tab("MOBD")[1]+t+4*d)+4+4*f)
    x,y,_,image=struct.unpack_from("<4i",L.d,a)
    w,h,px,flags,_=L.sprite(image)
    uv=np.array(struct.unpack_from("<ii",L.d,L.u(a+24)+4))/256 if t!=768 else None
    return x,y,np.frombuffer(px,np.uint8).reshape(h,w),uv,(K.raw_hash(L,image)[2],w,h,flags&1)


def jpeg(name,a,folder=DESIGN):
    import subprocess
    path=os.path.join(OUT,"atv_"+name+".png")
    K.png(path,a.shape[1],a.shape[0],a.astype(np.uint8).tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                    "--out",os.path.join(folder,name+".jpg")],check=True)


def overlay(dirs):
    p=Pack()
    pixels=load(os.path.join(OUT,"atv_block.png"),1,1)
    a=np.full((272*2,288*len(dirs),3),(186,177,157),float)
    for i,d in enumerate(dirs):
        for j,t in enumerate((896,768)):
            x,y,px,_,_=record(p,d,t)
            h,w=px.shape
            x,y=(72*i+32-x)*4,(39-y)*4+j*272
            q=a[y:y+4*h,x:x+4*w]
            b=px.repeat(4,0).repeat(4,1)
            q[b!=0]=np.array(p.pal)[b[b!=0]]
    b=pixels.astype(float)
    a=a*(1-.48*b[:,:,3:4]/255)+.48*b[:,:,2::-1]
    jpeg("outline",a)


if BLOCK:
    sc=reset()
    dirs=[0,4,8,6,12]
    place(block,[(math.pi-d*math.pi/8,ground(i*72+32,39)) for i,d in enumerate(dirs)])
    # Move the test gun into its own row.
    for ob in sc.objects:
        if ob.name.startswith("test gun"):
            ob.location+=ground(0,68)
    camera(sc,360,136,4)
    render(sc,"atv_block.png",4,transparent=True)
    overlay(dirs)


def read_rgb(path):
    im=bpy.data.images.load(path)
    w,h=im.size
    rgb=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(rgb)
    return rgb.reshape(h,w,4)[::-1,:,:3]*255


def composite(p,d,pack):
    tile=np.full((224,224,3),(201,168,115),float)
    x,y=100,134
    for t in (896,768):
        ox,oy,b,uv,key=record(p,d,t)
        u,v=x-4*ox,y-4*oy
        if pack is None:
            base=b.repeat(4,0).repeat(4,1)
            a=tile[v:v+len(base),u:u+base.shape[1]]
            a[base!=0]=np.array(p.pal)[base[base!=0]]
        else:
            for i in range(48):
                r=struct.unpack_from("<4I4iI",pack,20+36*i)
                if r[:4]==key:
                    dx,dy,w,h,pos=r[4:]
                    img=np.frombuffer(pack,np.uint8,w*h*4,pos).reshape(h,w,4)
                    a=tile[v+dy:v+dy+h,u+dx:u+dx+w]
                    a[:]=np.minimum(255,img[:,:,2::-1]+a*(1-img[:,:,3:]/255))
                    break
            else:
                raise ValueError(key)
        if t==896:
            x,y=np.array([x,y])+np.round(4*uv).astype(int)
    return tile


def compare(p,preview=None):
    prior=os.path.join(OUT,"atv_pass1.hds")
    new=open(K.R+"bin/HD/atv.hds","rb").read()
    old=open(prior,"rb").read() if os.path.isfile(prior) else None
    dirs=[0,4,6,8]
    if preview is None:
        tiles=[composite(p,d,new) for d in dirs]
    else:
        tiles=[]
        for i in range(4):
            b=preview[22:246,28+288*i:252+288*i]
            tiles.append(np.minimum(255,b[:,:,2::-1]+np.array([201,168,115])*(1-b[:,:,3:4]/255)))
    a=np.full((1792,3328,3),(201,168,115),float)
    a[:1024,:1536]=read_rgb(os.path.join(DESIGN,"gameview.png"))
    for i,b in enumerate(tiles):
        x,y=1536+i%2*896,i//2*896
        a[y:y+896,x:x+896]=b.repeat(4,0).repeat(4,1)
        for j,c in enumerate([composite(p,dirs[i],old),b]):
            x,y=32+i*367,1034+j*224
            a[y:y+224,x:x+224]=c
            a[y+50:y+162,x+232:x+344]=c.reshape(112,2,112,2,3).mean((1,3))
    if os.path.isfile(K.R+"art/design/anaconda_tank/check.jpg"):
        reference=army(dirs,tiles)[224:]
        for i in range(4):
            x=32+i*367
            a[1482:1706,x:x+224]=reference[:,224*i:224*(i+1)]
    if preview is None:
        row=np.concatenate([composite(p,d,k)[24:200,16:208] for d in range(0,16,2)
                            for k in (None,old,new)],1)
        jpeg("lineup",row)
        jpeg("wasteland",a)
    else:
        jpeg("atv_preview",a[::2,::2],OUT)


def army(dirs,tiles):
    tank=read_rgb(K.R+"art/design/anaconda_tank/check.jpg")
    rows=[0,240,456]
    pairs=[]
    for d,b in zip(dirs,tiles):
        x=264+528*(d%3)
        y=rows[d//3]
        pairs.append(np.vstack([b,tank[y:y+224,x+20:x+244]]))
    result=np.hstack(pairs)
    jpeg("atv_army",result,OUT)
    return result


def tyres(frame):
    rubber, rims, tread = Mesh(), Mesh(), Mesh()
    rng=np.random.default_rng(19)
    for s in (-1,1):
        for i,y in enumerate((-10.6,0,10.6)):
            x=13.29*s
            phase=(i*.41+frame*.75)*math.tau/14
            def point(u,r,a):
                return (x+s*.819*u,y+r*math.sin(a),5.1+r*math.cos(a))
            def ring(profile,c):
                v=[point(u,r,k*math.tau/42) for u,r in profile for k in range(42)]
                faces=grid_faces(len(profile),42)
                rims.add(v,[q[::-1] for q in faces] if s>0 else faces,c)
            rubber.tube([(0,y,5.1),(x,y,5.1)],1.35,IRON)
            ring([(-4,2),(-3.8,3.7),(-2.6,4.6),(2.6,4.6),(3.8,3.8),(4,2)],(.019,.017,.016))
            ring([(3.83,2.8),(4.25,2.63),(4.32,2.28)],SILVER)
            ring([(4.32,2.33),(4.4,2.16)],IRON)
            if i==1 and s<0:
                ring([(4.4,2.15),(4.55,2.12)],(.12,.115,.11))
            else:
                ring([(4.4,1.68),(4.88,1.38),(4.98,.9)],SILVER)
            for k in range(7):
                box(rims,point(4.55,1.96,k*math.tau/7+phase),(.28,.38,.38),SILVER)
            for j in range(14):
                a=phase+j*math.tau/14
                patch=i==0 and s==-1 and j==1
                for half in (-1,1):
                    v=[point(half*u,r,a+t+u*.042) for u,r in
                       [(0,4.43),(0,5.1),(2.7,5.08),(3.88,4.24),(4,3.2),(3.48,3.18)]
                       for t in (-.165,.165)]
                    faces=[(2*k,2*k+1,(2*k+3)%12,(2*k+2)%12) for k in range(6)]
                    faces+=[(0,2,4,6,8,10),(11,9,7,5,3,1)]
                    c=np.array((.021,.020,.020))*rng.uniform(.82,1.35)
                    col=np.tile(c,(12,1))
                    col[[3,5,7]]=np.array((.096,.069,.046))*rng.uniform(.28,1.52)
                    tread.add(v,faces if s*half>0 else [q[::-1] for q in faces],
                              (.012,.011,.011) if patch else col)
                    if patch:
                        for u in (.7,2.3):
                            box(tread,point(half*u,5.11,a+u*.042),(.38,.36,.35),SILVER)
    rubber.out("axles",W)
    rims.out("balloon",W,.72,.08)
    tread.out("chevrons",W,.86,0,False,.09)


def body(frame, sheet):
    tyres(frame)
    core, plates, bits, pipe=Mesh(),Mesh(),Mesh(),Mesh()
    rng=np.random.default_rng(168)
    shell(core,PROFILE,BLUE)
    box(core,(0,0,4.7),(9.5,22,4.6),IRON)

    def bolt(x,y,z):
        pipe.tube([(x,y,z-.08),(x,y,z+.1)],.41,RUST,8)
        pipe.tube([(x,y,z+.08),(x,y,z+.26)],.26,SILVER,6)

    # Project the plan drawing onto each plate independently, keeping the
    # bearing and tool boxes out of the paint. Fractures follow the perimeter.
    def panel(x0,x1,y0,y1,z,col,uv=None,wave=False):
        nx,ny=int((x1-x0)*4)+1,int((y1-y0)*5)+1
        u,v=np.meshgrid(np.linspace(0,1,nx),np.linspace(0,1,ny))
        x=x0+(x1-x0)*u
        y=y0+(y1-y0)*v
        jag=.09 if y0<-5 else .32
        x[:,[0,-1]]+=rng.uniform(-jag,jag,(ny,2))
        y[[0,-1]]+=rng.uniform(-jag,jag,(2,nx))
        h=z(x,y)+.03*np.sin(x+y)
        if wave:
            h+=.45*np.cos(3.3*y+.36*x)
        c=np.ones((*u.shape,3))*col
        if y0<-5 and col[0]>.1:
            sample=sheet[(690+u*117).astype(int),(203+v*41).astype(int)]/255
            c*=np.clip((sample.mean(2,keepdims=True)/.58)**2,.55,1.31)
            c[((u==0)|(u==1)|(v==0)|(v==1))]=STEEL
        if uv:
            a,b,l,r=uv
            sample=sheet[(l+u*(r-l)).astype(int),(a+v*(b-a)).astype(int)]/255
            c*=np.clip((sample.mean(2,keepdims=True)/.34)**1.6,.48,1.52)
            chips=(sample[:,:,0]>sample[:,:,2]*.95)&(sample[:,:,0]>.34)
            c[chips]=.57*sample[chips]**2.2
        edge=(u==0)|(v==0)|(u==1)|(v==1)
        # Worn patches follow the edges in plate coordinates.
        if col[0]>.01 or uv:
            c[edge]=IRON
            for i in range(8):
                a,b=rng.uniform(.08,.92,2)
                if i%2:
                    a=float(i%4==1)
                else:
                    b=float(i%4==0)
                r=((u-a)*(x1-x0)/rng.uniform(.48,1.64))**2+((v-b)*(y1-y0)/rng.uniform(.56,1.42))**2
                r+=.26*np.sin(7*x+3*y)+.21*np.cos(6*y-2*x)
                c[r<1.2]=(.064,.042,.032)
                c[r<.81]=(.185,.135,.093) if i%3 else STEEL
                c[(r<.35)&edge]=SILVER
        if y0<-10:
            for sign in (-1,1):
                streak=(x-sign*3.49+.13*np.sin(3*y))**2+.038*(y+10)**2
                c[streak<.23]=RUST
        if y0>6 or uv:
            c[:2]=IRON
        verts=np.stack((x,y,h),-1).reshape(-1,3)
        faces=[(i,i+1,i+1+nx,i+nx) for i in range(nx*(ny-1)) if i%nx!=nx-1]
        plates.add(verts,faces,c.reshape(-1,3))
        for boundary in [np.arange(nx),np.arange(nx)*(1)+nx*(ny-1),
                         np.arange(ny)*nx,np.arange(ny)*nx+nx-1]:
            line=verts[boundary]
            plates.add(np.vstack((line,line-[0,0,.32])),
                       [(i,i+1,i+1+len(line),i+len(line)) for i in range(len(line)-1)],IRON)

    panel(-5.32,5.32,-4.25,2.4,lambda x,y:19.34,EDGE,(283,414,666,833))
    panel(-5,5,2.2,7.7,lambda x,y:19.52,(.009,.032,.135),(440,570,653,692))
    panel(-5.3,5.3,7.15,13.5,lambda x,y:19.49-.17*np.maximum(0,y-10),
          (.032,.078,.203),(645,802,663,838),True)
    panel(1.25,5.24,6.8,12.4,lambda x,y:20.10-.10*(y-7),(.147,.148,.143))
    for x,y,z in [(-4.44,-3.45,19.35),(4.53,-3.5,19.35),(-4.46,2.5,19.5),
                  (4.49,2.5,19.5),(2.23,7.46,19.91),(4.6,10.91,19.45),(-4.6,12,19.34)]:
        bolt(x,y,z)
    # Oil darkening the inspection plate next to the bearing.
    for x,y,r in [(-2.62,4.12,.88),(-3.01,4.93,.57),(-3.58,5.35,.32)]:
        line=[(x+r*math.cos(a)*rng.uniform(.62,1.23),y+r*math.sin(a),19.512)
              for a in np.arange(14)*math.tau/14]
        plates.add(line,[tuple(range(14))],(.009,.016,.034))
    # Sloped cab visor and slit.
    slope=lambda x,y:19.32+.86*(y+4)
    panel(-4.12,4.12,-12.45,-4.42,slope,(.173,.168,.159))
    panel(-3.79,3.79,-9.62,-8.16,lambda x,y:slope(x,y)+.12,(.001,.001,.002))
    panel(-4.08,4.08,-8.27,-4.37,lambda x,y:slope(x,y)+.45, (.164,.159,.151))
    for s in (-1,1):
        for y in (-11.72,-5.04):
            bolt(3.56*s,y,slope(0,y)+(.45 if y>-8 else 0))
        # The lower side covers step inwards, clear of the tyres and axles.
        for lo,hi in ((-10.4,-4.3),(-4.1,3.4),(3.6,10.5)):
            v=[]
            for y in np.linspace(lo,hi,20):
                z=min(13.9,slope(0,y)-2.35)
                x=7.31+.12*min(0,y+4)
                v.extend([(s*x,y,z),(s*(x+.33),y,z-1.4),
                          (s*x,y,6.6+rng.uniform(-.6,.44))])
            faces=[(k,k+1,k+4,k+3) for k in range(57) if k%3!=2]
            plates.add(v,faces if s==1 else [q[::-1] for q in faces],np.tile([BLUE,NAVY,IRON],(20,1)))
        # Flared torn skirts over the axles.
        for i,(lo,hi) in enumerate([(-4.4,2.2),(1.65,8.9),(8.5,14.9)]):
            v=[]
            c=[]
            shade=[EDGE,BLUE,(.026,.061,.177)][i]
            for j,y in enumerate(np.linspace(lo,hi,41)):
                w=5.03-.26*max(0,y-10)
                z=19.22-.22*max(0,y-10)+.12*i
                rip=max(0,1-abs(j-(9+6*i+s*3))/5)*2.15
                for k,t in enumerate(np.linspace(0,1,18)):
                    lip=max(0,(t-.73)/.27)
                    x=w+5.13*t+lip*(1.74-.62*rip+.15*math.sin(j*.74))
                    h=z-3.72*t-lip*(1.54+.19*math.sin(j*.57)+.07*math.cos(j*1.95)-.89*rip)
                    if frame:
                        # Curl the apron up inside the moving tyre envelope.
                        dy=min(abs(y-axle) for axle in (0,10.6))
                        if x>9.65 and dy<5.2:
                            h=max(h,(5.1+2.15+math.sqrt(5.2**2-dy**2)-.63)/.79)
                    v.append((s*x,y,h))
                    paint=shade
                    if j<3 or k==0: paint=IRON
                    if k>=14: paint=NAVY
                    damage=min((j-6)**2/27+(k-11)**2/9,(j-29+i*3+s*3)**2/66+(k-12)**2/8,
                               (j-36)**2/45+(k-2)**2/7,(j-14)**2/24+(k-17)**2/3)
                    damage+=.25*math.sin(j*2+k)+.21*math.cos(k*4-j)
                    if damage<1.32: paint=(.065,.039,.024)
                    if damage<.88: paint=(.175,.127,.093)
                    if k==17: paint=SILVER if rip>.2 else STEEL
                    if abs(j-6)<2 and 3<k<10: paint=RUST
                    c.append(paint)
            faces=[(k,k+1,k+19,k+18) for k in range(720) if k%18!=17]
            plates.add(v,faces if s==1 else [q[::-1] for q in faces],c)
        pipe.tube([(s*9.84,-5,14.31+.32*frame),(s*9.84,10,14.31+.32*frame),(s*7.1,14.3,14)],.68,EDGE)
        for y in (-2,1.9,8.7):
            pipe.tube([(s*9.84,y,14.31),(s*9.84,y+.54,14.31)],.8,STEEL)
        for y in (-3,1,9):
            pipe.tube([(s*5.05,y,19.24),(s*8.72,y,16.54)],.135,NAVY)
            pipe.tube([(s*5.47,y+.4,18.93),(s*5.75,y+.4,19.2)],.31,STEEL,8)
        # Scuffed skirt, with large chips on the exposed outer fold.
        for y in (-3.5,-.6,3.7,8.85,10.1):
            for k in range(3):
                a=y+rng.uniform(-.68,.68)
                z=16.58-.22*max(0,y-10)
                x=8.79-.26*max(0,y-10)
                line=[(s*(x+w),a+t,z-w*.96) for w,t in
                      [(-.08,-.52),(-rng.uniform(.19,.57),-.27),(-.11,.35),(.02,.51),(.05,-.25)]]
                plates.add(line,[tuple(range(5))],[IRON,RUST,STEEL][k])
        for y in (-17.88,-15.13,-13.4):
            box(bits,(s*5.71,y,12.03),(.31,rng.uniform(.55,1.43),.08),IRON)
            box(bits,(s*5.79,y+.14,12.09),(.16,.48,.07),RUST)
        for y in (-10.75,-7.26):
            pipe.tube([(s*4.76,y-.12,slope(0,y)-.31),(s*6.51,y-.12,slope(0,y)-2.35)],.16,IRON)
        x=s*9.63
        box(bits,(x,5.32,15.24),(2.72,4.5,3.35),STEEL)
        box(bits,(x,5.32,17),(2.85,4.76,.66),SILVER)
        box(bits,(s*11.07,5.32,16.18),(.39,1.04,1.7),IRON)
        for y in (3.74,6.89):
            bolt(x,y,17.33)
        box(bits,(s*4.78,-15.49,9.04),(2.2,8.16,5.92),NAVY)
        box(bits,(s*4.74,-19.62,8.49),(1.95,.55,3.8),NAVY)
        pipe.tube([(s*3.22,-12.11,10),(s*3.22,-16.95,10),(s*2.6,-17.91,8.5)],.38,STEEL)
        bolt(s*4.76,-18.78,12)
    for s in (-1,1):
        for z in (8.35,9.58):
            box(bits,(s*5.88,-15.17,z),(.18,5.52,.25),NAVY)
        for y in (-18.41,-12.91):
            box(bits,(s*5.92,y,10.64),(.24,.51,.55),STEEL)
    box(core,(0,-15.2,6.45),(9.4,7,2.53),BLACK)
    box(bits,(0,-19,7.45),(10.5,1.59,2.2),BLUE)
    pipe.tube([(-3,-15.28,9.57),(3,-15.28,9.57)],2.18,IRON,24)
    for x in (-2.32,-1.18,0,1.18,2.32):
        pipe.tube([(x-.21,-15.28,9.57),(x+.21,-15.28,9.57)],2.31,IRON,20)
    for i in range(11):
        x=(i-5)*.91
        z=6.73+.092*x*x
        pipe.tube([(x+.69*math.cos(a),-20.22+.32*(i%2)*math.sin(a),
                    z+.35*math.sin(a)+.125*x*math.cos(a)) for a in np.linspace(0,math.tau,13)],
                  .175,(.225,.102,.038))
    # Overlapping cheeks between the visor and the front wheel wells.
    for s in (-1,1):
        # A folded lip, two torch-cut notches and a rubbed-through outer corner.
        u,r=np.meshgrid(np.linspace(0,1,23),np.linspace(0,1,53))
        y=-12.1+8.47*r
        lip=np.maximum(0,(u-.77)/.23)
        tear=np.maximum(0,1-abs(r-.31-.055*s)*10)+.67*np.maximum(0,1-abs(r-.73)*14)
        x=4.12+(3.87+2.15*r)*u-.46*lip
        x-=lip*(tear+.15*np.sin(y*6))
        h=slope(0,y)-1.52*u-.04-lip*(1.53-1.24*tear+.22*np.sin(y*9))
        h+=.24*(r>.53)
        c=np.where((r>.53)[...,None],BLUE,EDGE)
        c[lip>.25]=NAVY
        c[(r>.50)&(r<.56)]=IRON
        rough=.16*np.sin(6*x+4*y)+.22*np.cos(5*y-3*x)
        wear=np.minimum.reduce([((u-.73)/.29)**2+((r-.16-.07*s)/.13)**2,
                                ((u-.11)/.12)**2+((r-.74)/.19)**2,
                                ((u-.83)/.20)**2+((r-.88+.07*s)/.14)**2])+rough
        c[wear<1.25]=(.073,.039,.022)
        c[wear<.79]=(.166,.119,.076)
        c[(u==1)|(r==0)]=STEEL
        c[(u==1)&(tear>.2)]=SILVER
        c[(abs(r-.61+.04*u)<.028)&(u<.63)]=RUST
        v=np.stack([s*x,y,h],-1).reshape(-1,3)
        f=[(k,k+1,k+24,k+23) for k in range(52*23) if k%23!=22]
        plates.add(v,f if s==1 else [q[::-1] for q in f],c.reshape(-1,3))
        bolt(s*4.98,-7.04,slope(0,-7.04)-.06)
    # Roll tied down behind the corrugated repair.
    def roll(x,r,a):
        return (x,14.93+r*math.sin(a),19.07+r*math.cos(a))
    v=[]; c=[]
    for x in np.linspace(-5.55,5.55,62):
        for a in np.linspace(0,math.tau,36,endpoint=False):
            r=1.86+.09*math.cos(a*6+x)+.07*math.sin(x*4+a)-.36*max(0,abs(x)-4.83)
            v.append(roll(x,r,a))
            sample=sheet[int(751+x*19),int(933+a*6-18)]/255
            c.append(.49*sample**2.2)
    pipe.add(v,[q[::-1] for q in grid_faces(62,36)],c)
    for s in (-1,1):
        pipe.tube([roll(s*5.61,.16+.103*a,a) for a in np.linspace(0,4.7*math.pi,60)],.14,DUST)
        pipe.tube([(s*2.71,14.93,19.07),(s*3.59,14.93,19.07)],2.04,(.075,.033,.016),24)
        box(bits,(s*3.15,14.93,21.1),(1.17,.94,.2),STEEL)
        box(bits,(s*3.15,14.93,21.22),(.76,.57,.13),DUST)
    # Wear on the U frame and oily corners of the winch housing.
    for side in (-1,1):
        for y0,length in [(-19.5,2.18),(-14.22,1.83)]:
            v=[]
            for j in range(14):
                y=y0+length*j/13
                w=(.16+.99*math.sin(j*.24))*rng.uniform(.38,1.18)
                v.extend([(side*(5.8-w),y,12.04),(side*5.83,y,12.04),(side*5.9,y,12-w)])
            faces=[(k,k+1,k+4,k+3) for k in range(39) if k%3!=2]
            plates.add(v,faces,np.tile([IRON,(.194,.144,.092),RUST],(14,1)))
        pipe.tube([(side*1.6,-15.28,9.57),(side*2.14,-15.28,9.57)],2.23,BLACK,20)
    # Access cover ahead of the swivel, with the latch on the left.
    box(bits,(-.34,1.74,19.71),(5.81,3.13,.26),IRON)
    box(bits,(-.34,1.74,19.89),(5.39,2.69,.17),NAVY)
    box(bits,(-2.84,1.53,20.04),(.62,1.37,.24),STEEL)
    # Lower the armour between the axle pairs. Compress the overhang ahead of the visor.
    for mesh in (core,plates,bits,pipe):
        for points in mesh.v:
            y=points[:,1]
            points[:,2]-=np.clip((points[:,2]-3)*.21,0,3.3)+np.clip((-y-12)*.17,0,1)
            y[:]+=np.maximum(0,-y-12.5)*.19
    lift=W @ Matrix.Translation((0,0,-2.15*frame))
    core.out("hull",lift,.62,.14,False,.17)
    plates.out("salvage",lift,.68,.13,False)
    bits.out("boxes",lift,.64,.22,False,.14)
    pipe.out("hardware",lift,.65,.17)


def gun():
    m,t=Mesh(),Mesh()
    # Rounded receiver with a narrow raised cover and a short swivel.
    t.tube([(0,0,-.5),(0,0,1.84)],1.18,IRON,20)
    t.tube([(0,-7,3),(0,-6.4,3),(0,5.83,3),(0,7.12,3),(0,7.6,3)],
           [.85,1.34,1.34,1.03,.48],(.036,.033,.031),20)
    box(m,(0,.12,4.22),(1.52,9.83,.34),(.071,.064,.056))
    for y in (-4.8,3.62,4.49):
        box(m,(0,y,4.41),(1.38,.31,.12),IRON)
    for sign in (-1,1):
        box(m,(sign*1.29,0,3),(.2,9,.42),STEEL)
    t.tube([(0,-6.8,3),(0,-8.5,3),(0,-9,3)],[.88,.88,.51],IRON,16)
    profile=[(-8,.49),(-11,.49),(-11.2,.396),(-19,.396),(-19.2,.55),(-20.57,.55),
             (-20.57,.33),(-17.4,.33)]
    v=[(r*math.cos(a),y,3+r*math.sin(a)) for y,r in profile for a in np.arange(24)*math.tau/24]
    t.add(v,grid_faces(len(profile),24,False),np.repeat([STEEL,STEEL,IRON,IRON,STEEL,STEEL,BLACK,BLACK],24,0))
    for y in (-3.92,3.13):
        box(m,(0,y,4.42),(.58,.43,.15),STEEL)
    m.out("receiver",W,.58,.26,False,.23)
    t.out("barrel",W,.54,.33)


def base():
    m=Mesh()
    m.tube([(0,0,-4.65),(0,0,-3.42),(0,0,-1.78),(0,0,-.72)],
           [3.06,2.91,1.62,1.62],NAVY,24)
    m.tube([(0,0,-.93),(0,0,-.42),(0,0,0)],[1.92,1.91,1.75],IRON,24)
    m.tube([(0,0,-.32),(0,0,-.08)],1.93,STEEL,24)
    m.out("pivot",W,.69,.2)


def draw(step):
    preview=step=="preview"
    sc=reset()
    p=Pack()
    dirs=[0,4,6,8] if preview else range(16)
    (cw,ch),(ax,ay)=GUN if step=="gun" else BODY
    rows=2 if step=="body" else 1
    if step!="gun":
        sheet=read_rgb(os.path.join(DESIGN,"sheet.png"))
    mounts=[]
    for row in range(rows):
        spots=[(math.pi-d*math.pi/8,ground(i*cw+ax,row*ch+ay)) for i,d in enumerate(dirs)]
        if step=="gun":
            place(gun,spots)
            continue
        place(lambda:body(row,sheet),spots)
        pivots=[]
        for d,(a,r) in zip(dirs,spots):
            uv=record(p,d,1024,row)[3]
            if row==0:
                assert np.array_equal(uv,record(p,d,896)[3])
            z=(20.15-2.15*row)*PX
            at=ground(*uv,z)
            delta=np.array([at.x,-SE*at.y-CE*at.z])/PX-uv
            print("frame %d dir %02d bearing %.4f px"%(row,d,np.linalg.norm(delta)))
            assert np.linalg.norm(delta)<.01
            pivots.append((a,r+at))
            mounts.append((row,d,r+at,uv))
        place(base,pivots)
        if preview:
            place(gun,pivots)
    if step!="gun":
        mesh_object("sand",[(-20,-60,0),(150,-60,0),(150,20,0),(-20,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*cw,rows*ch,4)
    if mounts:
        from bpy_extras.object_utils import world_to_camera_view
        bpy.context.view_layer.update()
        for i,(row,d,pos,uv) in enumerate(mounts):
            x,y,_=world_to_camera_view(sc,sc.camera,pos)
            projected=np.array([x*len(dirs)*cw-(i%len(dirs))*cw-ax,(1-y)*rows*ch-row*ch-ay])
            error=np.linalg.norm(projected-uv)
            print("camera row %d direction %02d error %.4f"%(row,d,error))
            assert error<.01
    render(sc,"atv_"+step+".png",6 if preview else 20,transparent=True)
    if preview:
        compare(p,load(os.path.join(OUT,"atv_preview.png"),vivid=1.06,contrast=1.16,blue=1.15))


if sys.argv[-1] in ("body","gun","preview"):
    draw(sys.argv[-1])


def check(pack):
    """Resolve every lookup against the serialized data, including mirrored and idle aliases."""
    import subprocess
    data = open(K.R+"bin/HD/atv.hds","rb").read()
    assert struct.unpack_from("<4s3I",data)==(b"KHDS",1,4,48)
    records = {}
    for i in range(48):
        rec = struct.unpack_from("<4I4iI",data,20+i*36)
        records[rec[:4]] = rec[4:]
    L = pack.L
    mobd = L.tab("MOBD")[1]
    pal = np.array(pack.pal)
    canvas = np.full((1540,1600,3), (201,168,115),np.uint8)
    used = set()

    def draw_pair(t,d,f,cx,cy,overlay=False):
        start = L.u(mobd+t+4*d)
        assert (start+4*(3 if t==1024 else 2)) not in L.ptr
        frame = L.u(start+4+4*f)
        ox,oy,_,image = struct.unpack_from("<4i",L.d,frame)
        w,h,px,flags,_ = L.sprite(image)
        key = (K.raw_hash(L,image)[2],w,h,flags&1)
        used.add(key)
        dx,dy,cw,ch,pos = records[key]
        base = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        x,y = cx-4*ox,cy-4*oy
        a = canvas[y:y+4*h,x:x+4*w]
        a[base!=0] = pal[base[base!=0]]
        b = np.frombuffer(data,np.uint8,4*cw*ch,pos).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,pos+4*cw*ch)
        if t!=768:
            assert np.count_nonzero(mask>128)>700
        x += 192+dx
        y += dy
        a = canvas[y:y+ch,x:x+cw]
        a[:] = np.minimum(255,b[:,:,2::-1]+a*(1-b[:,:,3:4]/255))
        if overlay:
            slot,u,v = struct.unpack_from("<3i", L.d,L.u(frame+24))
            assert slot==0
            draw_pair(768,d,0,cx+u//64,cy+v//64)

    for d in range(16):
        x = 89+400*(d%4)
        draw_pair(896,d,0,x,125+200*(d//4),True)
        draw_pair(768,d,0,x,880+130*(d//4))
        for f in (0,1):
            frame = L.u(L.u(mobd+1024+4*d)+4+4*f)
            image = L.u(frame+12)
            w,h,v = K.raw_hash(L,image)
            used.add((v,w,h,L.u(image+4)&1))
    for i,d in enumerate((4,6)):
        for f in (0,1):
            draw_pair(1024,d,f,89+800*i+400*f,1445,True)
    assert used == records.keys()
    path = os.path.join(OUT,"atv_check.png")
    K.png(path,1600,1540,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","95",path,
                    "--out",os.path.join(DESIGN,"check.jpg")],check=True)


def pack():
    p = Pack()
    hull = load(os.path.join(OUT,"atv_body.png"),vivid=1.06,contrast=1.16,blue=1.15)
    weapon = load(os.path.join(OUT,"atv_gun.png"),vivid=1.05,contrast=1.18,blue=5)
    for d in range(16):
        for t,f in [(1024,0),(1024,1),(896,0)]:
            p.add("atv",1,t+4*d,d,f,hull,d,f,*BODY)
        p.add("gun",1,768+4*d,d,0,weapon,d,0,*GUN)
    assert len(p.found)==48
    p.save("atv")
    check(p)
    compare(p)
    before=os.path.join(OUT,"atv_pass1.jpg")
    if os.path.exists(before):
        pair=np.hstack([read_rgb(before),read_rgb(os.path.join(DESIGN,"check.jpg"))])
        jpeg("atv_checks",pair.reshape(770,2,1600,2,3).mean((1,3)),OUT)


if sys.argv[-1]=="pack":
    pack()


if sys.argv[-1]=="finish":
    draw("gun")
    draw("body")
    pack()
