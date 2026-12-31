"""Evolved rotary cannon, MOBD 0x3D.

Run reference with Blender Python. Queue block, preview, base, render0, render1 and pack in that order,
then run check with Blender Python. Only base writes construction effect coordinates.
UnitStat uses 956 for construction, 1020 for placement and 892 for both idle and
damage. Slot 8 resolves to 1052 and 924 for the latter lookups. Towers.cpp selects
construction slots 0..2. Attachment idle is 764 and attack is 700.
"""
import os, sys, struct, math
sys.dont_write_bytecode=True
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='rotary_cannon'
D=K.R+'art/design/'+NAME+'/'
PATH=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[61]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
step=sys.argv[-1]
# Construction 0..2, completed (also 956), placement. Idle 764+4*d aliases attack frame zero.
bases=[956,960,964,924,1052]
items=[(t,0) for t in bases]+[(700+4*d,f) for d in range(16) for f in range(4)]
def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    im=L.u(p+12)
    w,h,px,m,_=L.sprite(im)
    return (*struct.unpack_from('<ii',L.d,p),np.frombuffer(px,np.uint8).reshape(h,w),im)
def old(t,f):
    x,y,a,im=frame(t,f)
    c=np.full((90,94,3),171,np.uint8)
    dst=c[38-y:38-y+len(a),46-x:46-x+a.shape[1]]
    dst[a>0]=PAL[a[a>0]]
    return c
def label(a,s):
    for j,k in enumerate(s):
        for i,b in enumerate(bin(65536+[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,4772][int(k) if k!='/' else 10])[-15:]):
            if b=='1':a[2+i//3,2+4*j+i%3]=20
if step=='reference':
    pic=np.full((90+8*57,544,3),171,np.uint8)
    for j,(t,f) in enumerate(items):
        c=old(t,f)
        if j<5:
            x,y=j*94,0
            p=L.u(L.u(B+t)+4)
            print(t,struct.unpack_from('<9i',L.d,L.u(p+24)))
        else:
            x,y=(j-5)%8*68,90+57*((j-5)//8)
            c=c[:57,12:80]
        label(c,str(t)+'/'+str(f))
        pic[y:y+len(c),x:x+c.shape[1]]=c
    K.png(D+'original.png',pic.shape[1]*6,len(pic)*6,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

from math import sin,cos,pi
S=sin(math.radians(50))
C=cos(math.radians(50))
Y=13.5
def project(pt):
    x,y,z=pt
    return np.array([x,Y-y*S-z*C])
if step!='check':
    from common import *
    from hdpack import load,Pack
    from vehicles import place
    V=Vector
CW,CH,AX,AY=104,104,50,48
joints={1:[],2:[]}

def neighbours(img):
    row=np.full((450,1900,3),(191,155,110),np.uint8)
    left=0
    for name,index in [('clanhall_wagon',0),('mute_mobile_derrick',0),('mute_drillrig',3),(None,0),('war_mastodon',0),('berserker',0)]:
        if name:
            data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
            w,h,o=struct.unpack_from('<iiI',data,44+36*index)
            p=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            q=np.clip(p[...,2::-1]+(1-p[...,3:4]/255)*row[0,0],0,255)
        else:
            q=img
            h,w=q.shape[:2]
        row[430-h:430,left:left+w]=q
        left+=w+12
    return row[:,:left]

def model(base=False,stage=3,phase=0,d=8):
    rng=np.random.default_rng(61)
    block=step=='block'
    clay=material('block',(.29,)*3,.94,0,0,1,0)
    # Scene-linear palette from clanhall_wagon, with soot and oxidised copper.
    BLUE=np.array((.044,.095,.305))
    def worn(name,c,var=.31,metal=.12):
        if block: return clay
        m=material(name,c,.81,metal,var,4,.12)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.14
        return m
    blue,fade,deep=[worn('cobalt'+str(i),BLUE*i,.34) for i in (.72,.94,.5)]
    steel=worn('abraded steel',(.208,.155,.115),.36,.32)
    patina=worn('old enamel',(.036,.085,.278),.26)
    slate=worn('faded enamel',(.057,.103,.287),.28)
    plates=[patina,deep,slate,blue]
    band=worn('blue bands',(.053,.128,.427),.32)
    iron=worn('cast',(.084,.072,.063),.42,.32)
    grey=worn('barrels',(.096,.089,.084),.38,.32)
    hole=worn('bore',(.006,.004,.003))
    copper=worn('old copper',(.268,.111,.054),.41,.26)
    brass=worn('worn lip',(.36,.216,.12),.34,.3)
    rust=worn('oxides',(.144,.051,.019),.47)
    bone=worn('pale sleeves',(.328,.289,.247),.43,.24)
    hemp=worn('hemp',(.25,.145,.071))
    dust=worn('dust',(.167,.103,.054),.53)

    batch={}
    T=Matrix.Identity(3)
    def loft(loops,m,b=.12):
        verts,faces=batch.setdefault((m,b),([],[]))
        n=len(loops[0])
        k=len(verts)
        for ring in loops:
            for p in ring:
                v=T @ V(p)
                verts.append(v*PX)
        faces.append(tuple(reversed(range(k,k+n))))
        for _ in loops[1:]:
            for i in range(n):
                a,c=k+i,k+(i+1)%n
                faces.append((a,c,c+n,a+n))
            k+=n
        faces.append(tuple(range(k,k+n)))
    def box(x,y,z,w,l,h,m,b=.2):
        loft([[(x+i*w/2,y+j*l/2,t) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for t in (z,z+h)],m,b)
    def rod(a,c,r,m,n=12,b=.08):
        a,c=V(a),V(c)
        R=(c-a).to_track_quat('Z','Y').to_matrix()
        dirs=[R @ V((cos(i*2*pi/n),sin(i*2*pi/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)
    def drum(z,h,r,m):
        rod((0,0,z),(0,0,z+h),r,m,48)
    def chip(x,y,z,m,r):
        rod((x,y,z-.15),(x+.2,y,z+.09),r,m,5,0)
    def finish():
        for (m,b),(v,f) in batch.items():
            o=mesh_object(m.name,v,f,m,False)
            if b:
                mod=o.modifiers.new('rounded corners','BEVEL')
                mod.width,mod.segments,mod.harden_normals=b*PX,2,True

    # Original pixel survey relative to origin. Foundation spans x -32..32,
    # y -9..32. Skirt +/-21, front lip y25. Feet taper to 8 wide.
    # Bearing z16, disc +/-17.6, bottom y17. Pipe elbows +/-21.
    # Gun centre y -13.5 in profile, rear -27, muzzle +27.77.
    def arc(rad,z,m,r=.42,n=64):
        for i in range(n):
            a=i*2*pi/n
            b=(i+1)*2*pi/n
            rod((rad*cos(a),rad*sin(a),z),(rad*cos(b),rad*sin(b),z),r,m,8,0)
    def scar(x,y,z,w,m):
        ring=[(x+w*k,y+w*l,z+.06) for k,l in [(-1,0),(-.45,-.36),(.4,-.25),(1,.05),(.34,.28),(-.2,.18),(-.4,.41)]]
        loft([[(a,b,c-.19) for a,b,c in ring],ring],m,0)
    if base:
        stretch=Matrix.Diagonal((1,.74,1))
        T=stretch
        drum(.4,1.6,20.9,iron)
        drum(2,9.4,(20.8,15.9),iron)
        drum(11.4,4.6,(16,10),deep)
        for j in range(12):
            T=stretch @ Matrix.Rotation(j*pi/6,3,'Z')
            def panel(r,z):
                return [(q*sin(a),-q*cos(a),z) for q,seq in ((r,range(-3,4)),(r-1,range(3,-4,-1))) for a in [i*.084 for i in seq]]
            loft([panel(21.3,1.3),panel(20.3,5),panel(16.3,11.45)],plates[j%4],.1)
            # A dusty hem, broken up where the paint wore through.
            loft([panel(21.34,1.29),panel(21.12,2.18)],dust,.04)
            for i in range(11):
                a=rng.uniform(-.25,.25)
                z=rng.uniform(1.3,3.1) if i<8 else rng.uniform(3,8)
                if i>=8: a=.244
                r=21.3-(z-1.3)*.27 if z<5 else 20.3-(z-5)*.62
                rod((r*sin(a),-r*cos(a)+.36,z),(r*sin(a),-r*cos(a)-.08,z+.05),rng.uniform(.2,.74),[rust,dust,brass,iron][i%4],5,0)
        for j in range(4):
            T=Matrix.Diagonal((1,.80 if j%2 else (.76 if j==0 else .88),1)) @ Matrix.Rotation(j*pi/2,3,'Z')
            loft([[(-4,-32,0),(4,-32,0),(6,-13,0),(-6,-13,0)],
                  [(-4,-31,2),(4,-31,2),(5,-13,13),(-5,-13,13)]],plates[(j+2)%4],.19)
            def skin(x,y):
                return (x,y,2+(y+31)*11/18+.07)
            def flake(points,m):
                face=[skin(*p) for p in points]
                loft([[(x,y,z-.17) for x,y,z in face],face],m,0)
            for side in (-1,1):
                for start in (-30.8,-28,-23,-19):
                    t=start+rng.uniform(0,.85)
                    end=t+rng.uniform(1.45,2.85)
                    edge=lambda y:side*(3.98+(y+31)/18)
                    path=[(edge(y)-side*rng.uniform(.23,.96),y) for y in np.linspace(t,end,8)]
                    flake([(edge(t),t),(edge(end),end)]+path[::-1],steel if start!=-23 else rust)
            for x in (-3.9,-1.1,1.6):
                flake([(x,-30.97),(x+2.35,-30.97)]+[(u,rng.uniform(-30.8,-29.8)) for u in np.linspace(x+2.35,x,9)],steel)
            loft([[(-4,-32,0),(4,-32,0),(4,-31,0),(-4,-31,0)],
                  [(-4,-31.3,1.55),(4,-31.3,1.55),(4,-31,1.55),(-4,-31,1.55)]],dust,.05)
            for side in (-1,1):
                rod(skin(side*4.45,-21),skin(side*4.92,-13.3),.17,iron,7,0)
        if not block and stage!=4:
            T=Matrix.Identity(3)
            for i in range(2):
                for j in range(32):
                    def rope(k):
                        a=k*pi/16
                        return (-17+3.3*cos(a)+i*.6,-21+2.4*sin(a),.55+i*.83+.2*sin(3*a))
                    rod(rope(j),rope(j+1),.52,hemp if j%4 else dust,7,0)
            def sack(r,z):
                return [(-11+r*cos(a)*(1+.09*sin(a*5)),-23+r*sin(a),z+.18*sin(3*a)) for a in np.arange(16)*pi/8]
            loft([sack(2.5,.35),sack(3.1,1.4),sack(2,4),sack(.75,5.1),sack(1.4,6.2)],dust,.08)
            rod((-11,-23,4.8),(-11,-23,5.4),1,hemp)
        finish()
        return
    drum(16,1.2,17.5,iron)
    # The vertical rim receives little sky light under the copper pipe.
    rim=worn('rim paint',(.066,.182,.615),.32)
    deck=[worn('deck'+str(i),c,.24) for i,c in enumerate([
        (.046,.119,.421),(.038,.097,.357),(.063,.14,.448),(.044,.11,.395)])]
    drum(17,4.56,(17.5,17.1),rim)
    for j in range(4):
        T=Matrix.Rotation(j*pi/2+.29,3,'Z')
        def wedge(z):
            return [(.19,.19,z)]+[(17.08*cos(a),17.08*sin(a),z) for a in np.linspace(.012,pi/2-.012,17)]
        loft([wedge(21.48),wedge(21.72)],deck[j],.04)
        rod((0,0,21.57),(17,0,21.57),.18,iron,8,0)
    T=Matrix.Identity(3)
    if not block:
        arc(17.28,20.8,copper,.57)
        for j in range(12):
            T=Matrix.Rotation(j*pi/6,3,'Z')
            if j%2==0 and not (stage==1 and j==0):
                for x in (-1.08,1.12):
                    rod((x,-17.53,16.22),(x,-17.31,20.3),(.12,.43),rust,7,0)
                box(0,-17.3,17,1.8,1.7,5.1,iron)
                rod((0,-18,19.4),(0,-18.4,19.4),.49,brass,6)
            for i in range(8):
                x=rng.uniform(-4,4)
                y=-math.sqrt(17.46**2-x*x)
                rod((x,y+.42,17.6),(x,y-.03,17.6),rng.uniform(.32,.83),[rust,dust,iron][i%3],5,0)
                scar(x,y+1.3,21.7,rng.uniform(.36,1.16),[grey,rust,deep][i%3])
        T=Matrix.Identity(3)
    for s in (-1,1):
        for y in (-7.4,-3.8,-.2,3.4):
            # Pipe rises from a hex union on the disc and turns into a sleeve.
            pts=[(s*20,y,19)]+[(s*(17.2+2.8*cos(a)),y,26.2+2.8*sin(a)) for a in np.linspace(0,pi/2,6)]+[(s*11,y,29)]
            for a,b in zip(pts,pts[1:]):
                v=(V(b)-V(a)).normalized()*.13
                rod(V(a)-v,V(b)+v,.83,copper,10,0)
            rod((s*15,y,19),(s*20,y,19),1.36,iron,8)
            rod((s*20,y,18.3),(s*20,y,21.2),1.4,grey,6)
            rod((s*20,y,21.2),(s*20,y,22),1.07,brass)
            if stage!=1:
                rod((s*14.6,y,29),(s*7,y,29),1.65,bone)
                for x,m,r in [(14.5,grey,1.72),(15,brass,1.23),(10,iron,1.69)]:
                    rod((s*x,y,29),(s*(x+.44),y,29),r,m)
            if stage in (1,2) and y==3.4:
                joints[stage].append(pts[2 if s<0 else 5])
    if stage==1:
        finish()
        return
    for s in (-1,1):
        box(s*7.7,-1,21.7,5.2,26,2.8,iron)
        for y in (-11.7,9.7):
            rod((s*7.7,y,24),(s*7.7,y,25),1.14,grey,6)
        def section(z,y,r):
            return [(s*7.7+x,y+t,z) for x,t in ((-2.24,-r),(2.24,-r),(2.24,r),(-2.24,r))]
        loft([section(24,-1,11),section(26,-2,9),section(33,-4,8),section(42,-7,6),section(45,-7,4)],iron,.35)
        rod((s*7,-7,40),(s*10.5,-7,40),3.25,grey,16)
        rod((s*10.5,-7,40),(s*11.2,-7,40),1.82,iron,6)
    if stage==2:
        for y,z,w,l,h,m in [(-3,24,14,27,13,iron),(-10,37,10,14,6,grey),(-15,43,6,7,7,grey)]:
            box(0,y,z,w,l,h,m,.45)
            box(0,y,z+h-.96,w+.3,l+.3,.7,rust)
            for x in (-w*.34,w*.34):
                chip(x,y+l*.36,z+h,brass,.47)
        joints[2].extend([(0,-15,50),(4,8,37)])
        finish()
        return
    # Rotate the local Y axis once to match the old projected muzzle.
    a=-d*pi/8
    T=Matrix.Rotation(-a,3,'Z') @ Matrix.Rotation(math.atan2(sin(a),.805*cos(a)),3,'Z')
    length=math.hypot(sin(a),.805*cos(a))
    def shaft(y,end,r,m):
        rod((0,y*length,42),(0,end*length,42),r,m,32)
    # Faceted casting and trunnion shoulder, from the cap to the first band.
    def casting(y,r,k):
        return [(x,y*length,42+z) for x,z in
                [(-r+k,r),(r-k,r),(r,r-k),(r,k-r),(r-k,-r),(k-r,-r),(-r,k-r),(-r,r-k)]]
    loft([casting(-24,6.1,3),casting(-21,7.15,2.65),casting(-13,7.4,2.4),
          casting(-12,7.4,3.8)],iron,.28)
    loft([casting(-13,7.9,3),casting(-12,8.3,3),casting(-6.1,8.3,3),
          casting(-5.2,7.7,3)],iron,.22)
    loft([casting(-13.2,7.97,3),casting(-12.5,8.2,3)],grey,.1)
    shaft(-25,-24,4.86,grey)
    shaft(-27,-25,4.32,copper)
    shaft(-27.4,-26.95,2.72,band)
    def point(r,y):
        return (r*cos(a),y*length,42+r*sin(a))
    for side in (-1,1):
        for y,z in [(-19,49.24),(-9,50.32)]:
            x=side*3.47
            rod((x,y*length,z-.32),(x,y*length,z+.5),.8,grey,6)
        for y in (-16,-21):
            rod((side*6.9,y*length,42),(side*7.72,y*length,42),.95,grey,6)
        # Rust along the fractured upper arris of the casting.
        for i in range(12):
            y=-20.9+i*.31
            x=side*(4.56+.062*i+rng.uniform(-.24,.18))
            z=49.12+.01*i
            rod((x,y*length,z-.52),(x,y*length,z+.07),rng.uniform(.27,.62),rust if i%4 else steel,5,0)
        for i in range(8):
            x=side*(5.08-i*.32)
            rod((x,-12*length,49.95),(x,-12*length,50.36),rng.uniform(.16,.47),steel,5,0)
    # Six open tubes. All rings are normal to local Y, no per-vertex warping.
    shaft(-6,26,1.91,iron)
    for i in range(6):
        a=pi/2+i*pi/3+phase*pi/12
        x,z=4.38*cos(a),42+4.38*sin(a)
        def tube(y,r):
            return [(x+r*cos(t),y*length,z-r*sin(t)) for t in np.arange(16)*pi/8]
        rod((x,21*length,z),(x,25.5*length,z),1.84,hole,16,0)
        # Explicit annular faces, including the inside of each muzzle.
        for m,rings in [(grey,[tube(-5.55,2.04),tube(27.42,2.04)]),
                        (brass,[tube(27.42,2.04),tube(27.77,2.07),tube(27.77,1.7)]),
                        (iron,[tube(27.77,1.7),tube(25.5,1.7)])]:
            loft(rings,m,0)
            faces=batch[m,0][1]
            faces.pop()
            del faces[-16*(len(rings)-1)-1]
        if not block:
            for j in range(10):
                u=a+rng.uniform(-.97,.97)
                y=rng.uniform(4,26)*length
                def mark(r,v):
                    return (x+r*cos(u),v,z+r*sin(u))
                rod(mark(1.85,y),mark(2.09,y+.14),rng.uniform(.2,.55),[rust,iron,brass,iron][j%4],5,0)
        for y in (-3.6,9.7,23):
            rod((6.55*cos(a),y*length,42+6.55*sin(a)),(6.97*cos(a),y*length,42+6.97*sin(a)),.45,brass,6)
    for y in (-3.6,9.7,23):
        shaft(y-1,y+1,6.76,band)
        shaft(y-1.1,y-.85,6.8,grey)
        if not block:
            for i in range(9):
                a=i*2*pi/9+phase*pi/12+.45*y
                v=y+rng.choice([-.76,.78])
                rod(point(6.56,v),point(6.82,v+.08),rng.uniform(.19,.46),iron if i%3 else rust,5,0)
    finish()
def run():
    sc=reset()
    short_shadows()
    preview=step in ('preview','block')
    def put(fn,d,col,row=0):
        place(fn,[(-pi*d/8,ground(CW*col+AX,CH*row+AY+Y))])
    if step in ('base','preview','block'):
        put(lambda:model(True),0,0)
        for k in [1,2]:
            put(lambda:model(stage=k),8,k)
        if preview:
            for i,d in enumerate([0,2,4,6,8]):
                put(lambda:model(True),0,i+3)
                put(lambda:model(d=d),d,i+3)
        if not preview: put(lambda:model(True,4),0,3)
        w,h=(8 if preview else 4)*CW,CH
        # Catch shadows on the foundation only.
        if not preview: mesh_object('sand',[(-5,-20,0),(9,-20,0),(9,5,0),(-5,5,0)],[(0,1,2,3)]).is_shadow_catcher=True
        if not preview:
            with open(HD+'.fx','w') as file:
                for stage,points in joints.items():
                    for x,y,z in points:
                        X,Q=project((-x,-y,z))
                        print('weld',round(X),round(Q),stage,file=file)
    else:
        for f in range(2):
            for d in range(16):
                place(lambda:model(phase=f+2*int(step[-1]),d=d),[(-pi*d/8,ground(68*d+34,64*f+40+Y))])
        w,h=16*68,2*64
    camera(sc,w,h,4)
    render(sc,NAME+'_'+step+'.png',3 if preview else (6 if step.startswith('render') else 9),True)
if step in ('preview','render0','render1','base','block','inspect'):
    if step!='inspect': run()
    else: step='block'
    if step in ('block','preview'):
        import subprocess
        pix=load(PATH+step+'.png',1.06,1.09,1.38)
        def sample(i):
            p=pix[40:400,416*i+16:416*i+392]
            return np.clip(p[...,2::-1]+(255-p[...,3:4])*.67,0,255).astype(np.uint8)
        def source(d):
            c=old(924,0)
            g=old(700+4*d,0)
            m=(g!=171).any(2)
            c[m]=g[m]
            return c.repeat(4,0).repeat(4,1)
        def savepic(name,img):
            K.png(PATH+name+'.png',img.shape[1],len(img),img.tobytes())
            subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+name+'.png','--out',D+name+'.jpg'],check=True)
        if step=='block':
            savepic('outline',np.vstack([np.hstack([a,((a.astype(float)+b)/2).astype(np.uint8),b]) for a,b in [(old(924,0).repeat(4,0).repeat(4,1),sample(0))]+[(source(i*2),sample(i+3)) for i in (0,2,3)]]))
        else:
            goal=load(D+'goal.png',1,1)[110:560,:540,2::-1]
            goal=goal[np.arange(360)*450//360][:,np.arange(376)*540//376]
            savepic('neighbours',neighbours(sample(6)))
            savepic('comparison',np.vstack([np.hstack([goal,source(i*2),sample(i+3)]) for i in (0,2,3,4)]))
    sys.exit()

def pack():
    def read(n):
        return load(PATH+n+'.png',vivid=1.06,contrast=1.09,blue=1.38)
    gun=np.vstack([read("render0"),read("render1")]).reshape(4,256,16,272,5)
    # Denoising varies a little across cells. Keep the first exposure outside
    # the swept envelope of the bundle, including the fixed breech and cap.
    yy,xx=np.mgrid[:256,:272]/4
    xy=np.stack([xx-34,yy-40-Y+42*C],axis=-1)
    for d in range(16):
        a=-pi*d/8
        vec=np.array([-sin(a),-.805*S*cos(a)])
        u=np.clip((xy@vec)/(vec@vec),-5.15,27.77)
        dist=np.linalg.norm(xy-u[...,None]*vec,axis=-1)
        # The back end projects as an ellipse. On northbound headings
        # the shoulder occludes its near side, on southbound ones it is behind.
        along=(xy@vec)/np.linalg.norm(vec)
        across=(xy@np.array([-vec[1],vec[0]]))/np.linalg.norm(vec)
        slope=.805*C*cos(a)/math.hypot(sin(a),.805*cos(a))
        edge=-5.2*np.linalg.norm(vec)+slope*np.sqrt(np.maximum(0,6.8**2-across**2))
        fixed=(dist>7.35)|(along<edge-.32)
        for f in range(1,4):
            gun[f,:,d][fixed]=gun[0,:,d][fixed]
    gun=np.pad(gun,((0,0),(32,128),(0,0),(64,80),(0,0))).reshape(4*416,16*416,5)
    building=read('base')
    def cell(a,i,j=0):
        return a[j*4*CH:(j+1)*4*CH,i*4*CW:(i+1)*4*CW].copy()
    def over(dst,src):
        q=src[...,3:4]/255
        dst[...,:4]=np.minimum(255,np.rint(dst[...,:4]*(1-q)+src[...,:4]))
        dst[...,4:]=np.rint(dst[...,4:]*(1-q)+src[...,4:]*q)
    y,x=np.mgrid[:4*CH,:4*CW]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(61)
    # Continuous value noise at two scales, plus individual HD grains.
    def soil_noise(n):
        g=rng.normal(size=(len(x)//n+2,len(x[0])//n+2))
        def interp(a):
            u=a/n
            t=u%1
            return u.astype(int),t*t*(3-2*t)
        (j,v),(i,u)=map(interp,np.indices(x.shape))
        return ((1-u)*g[j,i]+u*g[j,i+1])*(1-v)+((1-u)*g[j+1,i]+u*g[j+1,i+1])*v
    grain=soil_noise(6)
    broad=soil_noise(19)
    grit=rng.normal(size=x.shape)
    r=np.hypot((x-2)/41,(y-21)/25)
    dirt=np.clip((1-r+.039*grain+.025*broad+.033*grit)*4.4,0,.92)*np.clip((1.1-r)*7,0,1)
    soil=np.clip(np.array([49,93,145])+(grit*10+grain*8+broad*9)[...,None],0,255)
    for i in range(175):
        j,k=rng.integers(8,408,2)
        if not .48<r[j,k]<1: continue
        area=np.s_[j-7:j+8,k-7:k+8]
        dx,dy=np.mgrid[-7:8,-7:8][::-1]
        radius=rng.uniform(1.1,4.8)
        u=(dx+dy*rng.uniform(-.5,.5))/radius
        v=dy/(radius*.72)
        # Ground shadow, chipped face and sunlit upper edge.
        m=np.clip((1.17-np.hypot(u-.31,v-.52))*3,0,1)
        soil[area]*=1-.42*m[...,None]
        w=np.clip((1.07-np.hypot(u,v)+.081*grit[area])*3,0,1)
        rock=np.array([77,99,125])+rng.uniform(-17,23)+np.where(u+v<-.38,49,-17)[...,None]+grit[area][...,None]*7
        soil[area]+=w[...,None]*(rock-soil[area])
    soil=np.clip(soil,0,255)
    floor=cell(building,0)
    floor[floor[...,3]<12]=0
    floor[(x>42)|(x<-37)|(y>39)|(y<-14)]=0
    p=Pack()
    for t,f in items:
        if t==1052:
            a=cell(building,3)
            a[a[...,3]<200]=0
            over(a,cell(gun,8))
            a[...,:4]=np.rint(a[...,:4]*.5)
        elif t in bases:
            a=floor.copy()
            if t in (960,964):
                over(a,cell(building,bases.index(t)))
            q=dirt*(1-a[...,3]/255)
            a[...,:3]=np.rint(a[...,:3]+q[...,None]*soil)
            a[...,3]=np.rint(a[...,3]+255*q)
        else:
            a=cell(gun,(t-700)//4,f)
        p.add(NAME,61,t,(t-700)//4 if t<764 else 8,f,a,0,0,(CW,CH),(AX,AY))
    assert len(p.found)==68
    p.save(NAME)
if step=='pack':
    pack()

def check():
    import subprocess
    data=open(HD+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,68)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    sprites={frame(t,f)[3] for t,f in items}
    assert sprites=={i for i,k in L.h.items() if k==b'TRPS' and B<i<L.tab('MOBD')[62]}
    assert frame(956,0)[3]==frame(924,0)[3]
    for t in bases+list(range(700,828,4)):
        count=4 if 700<=t<764 else 1
        a=L.u(B+t)+4
        assert all(a+4*f in L.ptr for f in range(count))
        assert a+4*count not in L.ptr
    for d in range(16):
        assert frame(764+4*d,0)[3]==frame(700+4*d,0)[3]
    p=L.u(L.u(B+924)+4)
    a=L.u(p+24)
    offset=np.zeros(2)
    while L.u(a)!=0xffffffff:
        if L.u(a)==0: offset=np.array(struct.unpack_from('<ii',L.d,a+4))/256
        a+=16
    for d in range(16):
        rot=-d*pi/8
        # Project the centres of the mating circular rims in the common camera.
        def centre(r,angle):
            angles=angle+np.arange(48)*pi/24
            return np.mean([project((r*cos(a),r*sin(a),16)) for a in angles],axis=0)
        hub=centre(10,0)
        seat=centre(17.5,rot)+offset
        print("bearing",d,"error",round(float(np.linalg.norm(seat-hub)),4))
        assert np.linalg.norm(seat-hub)<1
    used=set()
    def bbox(mask):
        y,x=np.nonzero(mask)
        return np.array([min(x),min(y),max(x)+1,max(y)+1])
    def get(t,f,table):
        ox,oy,raw,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        key=v,w,h,L.u(im+4)&1
        x,y,px,m=table[key]
        if key not in used:
            a=raw>0
            if t in bases and t!=1052:
                # Omit the ochre dirt palette and sparse brown flecks below the foot.
                a &= (raw<=180)&(np.arange(h)[:,None]-oy<32)
            b=bbox(a)
            q=bbox(px[...,3]>(64 if t==1052 else 244))/4+[x/4,y/4]*2
            diff=q-b
            if max(abs(diff))>2: print('bbox',t,f,diff)
            if t==1052:
                assert px[...,3].max()==128
            assert m.max()==255
            used.add(key)
        return x-ox*4,y-oy*4,px,m
    def tile(layers,orig=False,red=False,ground=None,table=records):
        out=np.full((360,376,3),(214,177,122),np.uint8)
        if ground is not None: out=ground.copy()
        for t,f in layers:
            if orig:
                ox,oy,a,_=frame(t,f)
                a=a.repeat(4,0).repeat(4,1)
                dst=out[152-oy*4:152-oy*4+len(a),184-ox*4:184-ox*4+a.shape[1]]
                dst[a>0]=PAL[a[a>0]]
                continue
            x,y,px,m=get(t,f,table)
            rgb=px[...,2::-1].astype(int)
            alpha=px[...,3:].astype(int)
            if red:
                lum=rgb@np.array([2,3,1])
                target=np.minimum(alpha,lum[...,None]*PAL[26]//(PAL[10].astype(int)@[2,3,1]))
                rgb+=np.trunc((target-rgb)*m/255).astype(int)
            x+=184
            y+=152
            dst=out[y:y+len(px),x:x+px.shape[1]]
            h,w=dst.shape[:2]
            dst[:]=np.minimum(255,rgb[:h,:w]+dst*(1-alpha[:h,:w]/255))
            if t in (960,964):
                for l in open(HD+'.fx'):
                    _,u,v,s=l.split()
                    if int(s)==bases.index(t):
                        X,Q=184+int(u)*4,152+int(v)*4
                        out[Q-2:Q+2,X-9:X+10]=(255,251,0)
                        out[Q-9:Q+10,X-2:X+2]=(255,251,0)
        return out
    def size(img,w,h):
        # Area resampling of the 4x contact sheet.
        def axis(a,n):
            x=np.arange(n+1)*len(a)/n
            i=np.minimum(x.astype(int),len(a)-1)
            s=np.concatenate([np.zeros_like(a[:1]),a.cumsum(0)])
            return np.diff(s[i]+a[i]*(x-i)[:,None,None],axis=0)*n/len(a)
        return axis(axis(img,h).transpose(1,0,2),w).transpose(1,0,2).clip(0,255).astype(np.uint8)
    canvas=np.full((1570,1584,3),(200,156,104),np.uint8)
    for j,t in enumerate([956,960,964,1052]):
        for side in range(2):
            x=(2*j+side)*198
            canvas[:180,x:x+188]=size(tile([(t,0)],not side),188,180)
    for j,k in enumerate(items[5:]):
        for side in range(2):
            x,y=(j%8*2+side)*99,186+j//8*89
            canvas[y:y+84,x:x+96]=size(tile([k],not side)[8:232,56:312],96,84)
    for j,d in enumerate(list(range(16))+[6,6]):
        x,y=j%6*264,900+j//6*222
        canvas[y:y+216,x:x+252]=size(tile([(924,0),(700+4*d,0)],red=j==17)[:344],252,216)
    assert used==set(records)
    print(len(used),"unique images checked, including all mirrored directions")
    K.png(PATH+'check.png',1584,1570,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',D+'check.jpg'],check=True)
    def save(name,a):
        path=PATH+name+'.png'
        K.png(path,a.shape[1],len(a),a.tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',D+name+'.jpg'],check=True,stdout=subprocess.DEVNULL)
    def bmp(path,w,h,pos=None):
        dest=PATH+'crop.bmp'
        args=['-c',str(h),str(w),'--cropOffset',str(pos[1]),str(pos[0])] if pos else []
        subprocess.run(['sips',*args,'-s','format','bmp',path,'--out',dest],check=True,stdout=subprocess.DEVNULL)
        b=open(dest,'rb').read()
        off=struct.unpack_from('<I',b,10)[0]
        a=np.frombuffer(b,np.uint8,w*h*3,off).reshape(h,w,3)[:,:,::-1]
        return a if struct.unpack_from('<i',b,22)[0]<0 else a[::-1]
    def gun(d,f=0):
        return [(924,0),(700+4*d,f)]
    lines=[]
    for d in range(16):
        a=-pi*d/8
        v=np.array([-sin(a),-.805*S*cos(a)])
        pic=tile(gun(d))
        for k in np.linspace(-33,33,500):
            x,y=np.rint([184,152]+4*(project((0,0,42))+v*k)).astype(int)
            if 0<=y<360: pic[y,x:x+2]=(255,228,60)
        lines.append(pic)
        # The stationary area must even match byte-for-byte after packing.
        poses=[tile([(700+4*d,f)]) for f in range(4)]
        iy,ix=np.mgrid[:360,:376]
        delta=np.stack((ix-184,iy-152),-1)/4-project((0,0,42))
        u=np.clip((delta@v)/(v@v),-5.15,27.77)
        fixed=np.linalg.norm(delta-u[...,None]*v,axis=-1)>7.36
        for j,q in enumerate(poses):
            assert np.array_equal(q[fixed],poses[0][fixed])
            assert not np.array_equal(q,poses[j-1])
    save('axis',np.vstack([np.hstack(lines[j:j+4]) for j in range(0,16,4)]))
    states=[]
    for row in [[[(t,0)] for t in (956,960,964,1052)]]+[[gun(d,f) for f in range(4)] for d in range(16)]:
        states.append(np.hstack([size(tile(k,orig),188,180) for k in row for orig in (True,False)]))
    save('states',np.vstack(states))
    # Inspect the packed pixels at full HD resolution, including construction.
    save('details',np.vstack([np.hstack([tile(k) for k in row]) for row in (
        [[(t,0)] for t in (956,960,964,1052)], [gun(d) for d in (0,4,5,8)])]))
    for start in range(0,16,4):
        save('phases'+str(start),np.vstack([np.hstack([tile(gun(d,f)) for f in range(4)])
                                           for d in range(start,start+4)]))
    save('neighbours',neighbours(tile(gun(6))))
    goal=bmp(D+'goal.png',960,640)
    top=np.hstack([size(goal[90:630,:564],376,360),tile(gun(6)),tile(gun(8),red=True),tile(gun(4))])
    prior=open(PATH+'firstpass.hds','rb').read()
    assert len(data)<=1.3*len(prior)
    before={}
    for i in range(68):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',prior,20+i*36)
        px=np.frombuffer(prior,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        before[v,w,h,m]=x,y,px,None
    assert list(records)==list(before)
    print('changed images',sum(not np.array_equal(records[k][2],before[k][2]) for k in records))
    grounds=[[],[]]
    for name,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500)]:
        bg=bmp(K.R+'art/design/maps/'+name+'/map.jpg',376,180,(x,y))
        for j,table in enumerate((before,records)):
            for k,d in enumerate((6,8)):
                patch=bg[:,188*k:188*(k+1)].repeat(2,0).repeat(2,1)
                grounds[j].append(size(tile(gun(d),ground=patch,table=table),188,180))
    save('wasteland',np.vstack([top,*[np.hstack(row) for row in grounds]]))
if step=='check':
    check()
