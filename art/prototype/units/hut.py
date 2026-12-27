"""Neutral settlement. Run reference/check with numpy Python, preview/render/pack with queued Blender."""
import os, sys, struct, subprocess, random, math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[33]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
D = K.R+'art/design/hut/'
PATH = K.R+'art/prototype/out/hut_'
STEP = sys.argv[-1]
# Detenshn.cpp chooses one of five variants. Idle and death have one frame per slot.
TABLES = [(400+4*i,0) for i in range(5)]+[(336+4*i,0) for i in range(5)]+[(0,i) for i in range(4)]

def frame(t,f):
    p = L.u((L.u(B+t) if t else B)+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return x,y,np.frombuffer(px,np.uint8).reshape(h,w),im

def label(pic,x,y,s):
    for c in s:
        n = [31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,4772]['0123456789/'.index(c)]
        bits = np.array(list(f'{n:015b}')).reshape(5,3)=='1'
        pic[y:y+15,x:x+9][bits.repeat(3,0).repeat(3,1)] = 34
        x += 13

def old(i):
    x,y,a,_ = frame(*TABLES[i])
    pic = np.full((80,72,3),176,np.uint8)
    dst = pic[36-y:36-y+len(a),36-x:36-x+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]
    return pic

if STEP=='reference':
    pic = np.full((1212,2160,3),176,np.uint8)
    for i,(t,f) in enumerate(TABLES):
        x,y = i%5*432,i//5*508
        tile = old(i)
        if i>=10: tile = tile[40:68]
        pic[y+28:y+28+len(tile)*6,x:x+432] = tile.repeat(6,0).repeat(6,1)
        label(pic,x+165,y+6,f'{t}/{f}')
    K.png(D+'original.png',2160,1212,pic.tobytes())
    sys.exit()

# Projected contours traced at the solid edges, excluding dithered earth and cast shadow.
BOUNDS = [(-29,-30,27,16),(-23,-28,23,11),(-31,-30,26,21),
          (-27,-27,24,25),(-26,-32,25,24),(-27,-23,27,25),
          (-23,-22,32,22),(-31,-14,30,25),(-28,-10,26,34),
          (-28,-18,30,29)]
W,H,X,Y = 100,100,50,46

if STEP in ('preview','render','pack'):
    from common import *
    from hdpack import Pack,load
from math import pi,sin,cos

def build(i):
    rng = random.Random(3300+min(i,10))
    rand,pick = rng.uniform,rng.choice
    def pigment(n,rgb):
        return material(n,rgb,.85,0,.52,4,.19)
    tan = pigment('buckskin',(.294,.169,.058))
    umber = pigment('buffalo',(.105,.056,.032))
    hide = pigment('hide',(.144,.088,.052))
    dark = pigment('char',(.034,.017,.011))
    ash = pigment('ash',(.065,.044,.032))
    wood = pigment('bark',(.115,.052,.019))
    cane = pigment('split',(.2,.105,.04))
    rope = pigment('sinew',(.38,.221,.105))
    ivory = pigment('tusk',(.26,.229,.20))
    red = pigment('ochre',(.28,.109,.025))

    # Control points are in projected pixel coordinates plus physical height.
    def P(x,y,z=0):
        return ground(X+i*W+x,Y+y,z*PX)
    def tube(points,radii,m,n=9):
        vs,fs = [],[]
        for j,p in enumerate(points):
            axis=(points[min(j+1,len(points)-1)]-points[max(j-1,0)]).normalized()
            u=axis.cross(Vector((0,1,0)) if abs(axis.y)<.92 else Vector((1,0,0))).normalized()
            v=axis.cross(u)
            for k in range(n):
                a=k*2*pi/n
                vs.append(p+(cos(a)*u+sin(a)*v)*PX*radii[j])
                if j:
                    b,c=(j-1)*n+k,(j-1)*n+(k+1)%n
                    fs.append((b,c,c+n,b+n))
        fs.extend([tuple(reversed(range(n))),tuple(range(len(vs)-n,len(vs)))])
        return mesh_object('rib',vs,fs,m)
    def bar(a,b,r,m):
        tube([a,b],[r,r*.93],m)
    def bind(a,b,t,r):
        d=(b-a).normalized()*PX
        for q in (-.54,0,.54):
            p=a.lerp(b,t)+q*d
            bar(p-.215*d,p+.215*d,r,rope)
    def tusk(x,y,dx,h,dy=0):
        pts=[P(x+dx*t**2.6,y-h*t,1+t*(h*1.27+dy)) for t in np.linspace(0,1,10)]
        tube(pts,[1.04-.92*t**3 for t in np.linspace(0,1,10)],ivory,12)
        bind(pts[0],pts[2],.46,1.07)
    def skin(fn,m,n=16,k=12):
        vs,fs=[],[]
        for j in range(k+1):
            for l in range(n+1):
                vs.append(fn(l/n,j/k))
                a=len(vs)-1
                if j and l: fs.append((a-n-2,a-n-1,a,a-1))
        o=mesh_object('pelt',vs,fs,m)
        o.modifiers.new('raw edge','SOLIDIFY').thickness=.032
    def pelt(a,b,c,d,m,depth=.5):
        def f(u,v):
            p=a.lerp(b,u).lerp(d.lerp(c,u),v)
            if i>=5:
                p.x+=PX*(rand(-.5,.5)+.65*sin(v*11))
                p.y+=PX*(rand(-.5,.5)+.55*cos(u*8))
            p.z+=PX*depth*(sin(u*pi)*sin(pi*v)+.45*sin(24*u+6*v)+rand(-.35,.35))
            return p
        skin(f,m)
    if i<5:
        # Floor and roof perimeters, clockwise from the left rear post.
        bases=[
          [(-19,-13),(-6,-17),(15,-15),(27,3),(9,13),(-11,15),(-28,6)],
          [(-17,-11),(11,-16),(22,-1),(11,9),(-10,10),(-22,1)],
          [(-20,-13),(12,-14),(25,4),(9,12),(-10,13),(-24,6)],
          [(-17,-14),(10,-15),(23,2),(11,11),(-12,14),(-26,7)],
          [(-17,-13),(-3,-15),(13,-14),(24,4),(9,12),(-9,14),(-24,6)]]
        roofs=[
          [(-17,-24),(-6,-28),(11,-26),(17,-17),(6,-10),(-11,-9),(-19,-13)],
          [(-14,-21),(10,-26),(15,-16),(7,-10),(-7,-9),(-16,-12)],
          [(-18,-25),(12,-25),(17,-16),(7,-11),(-10,-11),(-20,-14)],
          [(-15,-23),(9,-25),(16,-17),(10,-11),(-13,-10),(-18,-15)],
          [(-17,-23),(-3,-28),(13,-27),(16,-16),(7,-11),(-8,-10),(-18,-15)]]
        z=[23,20,20,21,22][i]
        floor=[P(*p) for p in bases[i]]
        rim=[P(*p,z) for p in roofs[i]]
        center=sum(rim,Vector())/len(rim)+Vector((0,0,.16))
        earth=pigment('packed earth',(.175,.078,.027))
        bs=earth.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=(.012,.008,.006,1)
        bs.inputs['Emission Strength'].default_value=1
        mesh_object('inside',[v+Vector((0,0,.01)) for v in floor],[tuple(reversed(range(len(floor))))],earth,False)
        mesh_object('lining',[v-Vector((0,0,.109)) for v in rim],[tuple(reversed(range(len(rim))))],tan,False)
        for j,(a,b) in enumerate(zip(floor,rim)):
            c,d=rim[(j+1)%len(rim)],floor[(j+1)%len(rim)]
            if j!=[5,3,4,3,4][i]:
                pelt(a,d,c,b,hide if j%2 else umber,1.1)
            if j!=[5,3,4,3,4][i]:
                # A raised hem and a short run of hide ties near the dusty foot.
                e,g=a.lerp(b,.07),d.lerp(c,.07)
                bar(e,g,.36,wood)
                for t in (.14,.27,.4,.53,.66,.79,.92):
                    q=e.lerp(g,t)
                    bar(q.lerp(a.lerp(d,t),.39),q.lerp(b.lerp(c,t+.025),.052),.17,cane)
            bar(a,b.lerp(a,-.07),.86,wood)
            if j==[5,3,4,3,4][i]:
                def sill(u,v):
                    q=a.lerp(d,u)
                    q.y+=PX*(v*7-2.6+rand(-.7,.7))
                    q.z=PX*(.23+.12*sin(14*u+v)+rand(-.08,.08))
                    return q
                skin(sill,earth)
            bar(b,c,.68,cane)
            bind(a,b,.94,1.08)
            bind(a,b,.07,.97)
            if i==4 and j in (0,1,2):
                bar(b,b+Vector((0,0,.54)),.88,ivory)
            def cap(u,v):
                p=b.lerp(c,u).lerp(center,v)
                p.z+=PX*(.14+(1-v)*(.31*cos(20*u+3*v)+rand(-.32,.32)-.44*sin(pi*u))+.28*sin(8*p.x+4*p.y))
                return p
            skin(cap,tan if i!=2 else umber)
            for l in range(1,8):
                q=b.lerp(c,l/8)
                bar(q.lerp(center,.115)+Vector((0,0,.04)),q.lerp(center,-.055),.145,rope)
        if i==1:
            for s in [-1,1]:
                tusk(11.5*s,10,-5*s,14)
                tusk(9.1*s,10,-4*s,10)
        if i==2:
            for j in range(9):
                y=-25+j*1.75
                a,b=P(rand(-29,-25),y,22),P(rand(20,25),y+rand(-2,1),22)
                tube([a,a.lerp(b,.54)+Vector((0,0,rand(-.05,.06))),b],[.84,1,.69],pick([wood,cane,umber]))
            for x in [-30,-14,6]:
                a,b=P(x,-29,24),P(x+19,-10,24)
                bar(a,b,.82,cane)
                for t in [.16,.48,.85]: bind(a,b,t,1.03)
            for p in [(-23,7,5,16),(-11,9,5,19),(0,20,-3,12),(-2.5,21,-3,9)]: tusk(*p)
        if i==3:
            def arch(u,v):
                a=u*pi
                return P(1+6*v-(14+1.3*v)*cos(a),16+9*v-9*v*u-(30-10*v)*sin(a),.4+(24-1*v)*sin(a))
            skin(arch,red,38,26)
            for v in [0,.5,1]:
                tube([arch(u,v)+Vector((0,0,.065)) for u in np.linspace(0,1,32)],[.9]*32,ivory)
            for v in np.linspace(0,1,10):
                bar(arch(.47,v)+Vector((0,0,.05)),arch(.53,v)+Vector((0,0,.05)),.17,rope)
        if i==4:
            for p in [(-25,6,1,16),(-21,8,4,14),(-17,12,3,16),(-14,14,4,11),
                      (-11,14,4,9),(9,10,-5,13),(11,10,-4,12),(16,15,1,14),
                      (19,17,3,11),(-4,21,5,15),(-1,23,3,10),(2,24,-1,7)]: tusk(*p)
    elif i<10:
        # Collapsed hides and splintered poles. Keep the different surviving ribs.
        def scrap(x,y,w,h,m,z):
            pelt(P(x-w,y-h,.6),P(x+w,y-h+1,1),P(x+w*.82,y+h,1),P(x-w*.82,y+h,1),m,z)
        def pole(x,y,u,v,z=10):
            a,b=P(x,y,1),P(u,v,z)
            bar(a,b,.85,wood)
            bind(a,b,.87,.99)
            bar(b,b.lerp(a,.09),.87,ash)
        for j in range(12):
            a=pi*j/6
            scrap(16*cos(a),6+9*sin(a),rand(4,7),rand(3,6),pick([dark,ash,umber]),2)
        for j in range(8):
            a=pi*j/4
            bar(P(24*cos(a),6+12*sin(a),1),P(-13*cos(a),6-7*sin(a),4),.94,pick([wood,ash]))
        if i==5:
            scrap(-22,-8,4,4,ash,1)
            pole(-11,4,-25,-10,3)
            scrap(2,-6,14,6,tan,2)
            scrap(-8,18,6,6,umber,2)
            pole(-11,-2,-13,-22,29)
            pole(12,-4,-3,-22,21)
            pole(-22,12,4,-8)
            pole(26,11,16,-7)
            pole(2,13,3,-7,23)
        if i==6:
            scrap(17,0,14,7,tan,4)
            pole(-1,3,-2,-17,25)
            pole(10,-3,10,-21,24)
            for p in [(-14,11,7,15),(-5,14,9,12),(18,17,-8,13)]: tusk(*p)
        if i==7:
            for y in range(-9,21,5):
                bar(P(rand(-30,-23),y,4),P(29.5 if y==1 else rand(22,29),y+rand(-3,3),4),.92,wood)
            pole(-30,11,-6,-13)
            pole(0,7,0,-10,24)
            scrap(20,21,4,3,ash,1)
            tusk(-12,17,5,13)
            tusk(11,21,-4,16)
        if i==8:
            scrap(-18,25,9,7,ash,2)
            scrap(3,2,10,6,hide,3)
            for p in [(-17,16,5,18),(-10,21,10,24),(-7,33,11,26),(5,24,0,15),(14,12,-1,16)]: tusk(*p)
            bar(P(-6,23,3),P(14,23,4),.66,ivory)
            pole(17,14,16,-10,19)
            scrap(21,3,5,3,ash,2)
        if i==9:
            scrap(21,-1,8,5,ash,2)
            scrap(-24,9,4,4,umber,2)
            scrap(-3,8,16,5,umber,4)
            for p in [(-18,6,0,26), (10,3,-7,19),(-14,23,1,12),(-6,26,6,15),(-2,28,9,11),(21,18,-6,12)]: tusk(*p)
            pole(15,7,13,-13,18)
    else:
        # A fixed stone fireplace with curling, emissive tongues of flame.
        stone = pigment('basalt',(.137,.099,.071))
        for j in range(16):
            a=pi*j/8
            p=P(15+9*cos(a)+1.7*sin(a),18+7*sin(a),1.2)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.248,location=p)
            o=bpy.context.object
            o.scale=(rand(.84,1.18),rand(.86,1.18),rand(.65,.98))
            o.rotation_euler.z=a
            o.data.materials.append(pick([ash,stone,stone]))
        bar(P(15,19),P(15,18,1.5),7.5,dark)
        for j in range(5):
            bar(P(10+j,14,2),P(13+j*2,22,3),.85,wood)
        for j in range(10):
            a=j*2.4
            x,y=15+5*sin(a),18+2*cos(a)
            h=4+5*(.5+.5*sin(j*4+i*pi/2))
            if j==0: y=19; h=[11.7,11.7,12.7,11.7][i-10]
            for k,col in enumerate([(1,.024,.001),(1,.235,.002),(1,.78,.12)]):
                m=material('coal'+str(k),(.03,.01,.003))
                bs=m.node_tree.nodes['Principled BSDF']
                bs.inputs['Emission Color'].default_value=(*col,1)
                bs.inputs['Emission Strength'].default_value=1.2
                tube([P(x+sin(5*t+a+i*pi/2)*t*2,y-h*t+k*.92,4+h*t+k*.6)
                      for t in np.linspace(0,1,8)],np.linspace(1.75-.39*k,.09,8),m)
        bpy.ops.object.light_add(type='POINT',location=P(15,16,6))
        bpy.context.object.data.energy=6
        bpy.context.object.data.color=(1,.22,.024)

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    for i in range(14): build(i)
    mesh_object('ground',[(-10,-30,0),(160,-30,0),(160,10,0),(-10,10,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,W*14,H,2 if STEP=='preview' else 4)
    render(sc,'hut_'+STEP+'.png',4 if STEP=='preview' else 12,transparent=True)

def pack():
    sheet=load(PATH+'render.png',vivid=1.07,contrast=1.10)
    sheet[:,:,4]=0  # Neutral, even in blue skylight.
    p=Pack()
    y,x=np.mgrid[:4*H,:4*W]/4
    x-=X
    y-=Y
    fade=np.clip(np.minimum.reduce([43-abs(x),45-abs(y)] )/5,0,1)
    for i,(t,f) in enumerate(TABLES):
        c=sheet[:,4*W*i:4*W*(i+1)]
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        if i<10:
            rng=np.random.default_rng(33+i%5)
            grain=rng.normal(size=x.shape)
            clump=rng.normal(size=(H,W)).repeat(4,0).repeat(4,1)
            low=np.sin(.38*x+.21*y)+np.cos(.55*y-.3*x)
            cy,ry=(12,28) if i%5>=3 else (9,23)
            r=np.hypot(x/34,(y-cy)/ry)+.024*low+.027*clump+.015*grain
            soil=np.clip([44,91,146]+(9*grain+7*clump+6*low)[...,None],0,255)
            a=np.clip((1.04-r)*3.6,0,.93)*fade*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
            c[...,3]=np.rint(c[...,3]+255*a)
        # Fire is a direct sequence at B, not a direction lookup. Use the
        # actual pointer to B from the MOBD directory for Pack.add.
        slot=t or L.sec['MOBD']+33*4-B
        p.add('hut',33,slot,i%5 if t else 0,f,sheet,i,0,(W,H),(X,Y))
    assert p.mine=={L.u(o+8) for o,k in L.h.items() if B<=o<min(q for q in L.tab('MOBD') if q>B) and k==b'TRPS'}
    p.save('hut')

def check():
    data=open(K.R+'bin/HD/hut.hds','rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,14)
    rec={}
    for j in range(14):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*j)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        assert not any(data[o+cw*ch*4:o+cw*ch*5])
        rec[v,w,h,m]=(x,y,px)
    def tile(i,original=False,fire=False):
        pic=np.full((400,400,3),(209,169,110),np.uint8)
        for j in ([i,10+i%4] if fire else [i]):
            ox,oy,a,im=frame(*TABLES[j])
            x,y=(50-ox)*4,(46-oy)*4
            if original:
                aa=a.repeat(4,0).repeat(4,1)
                dst=pic[y:y+len(aa),x:x+aa.shape[1]]
                dst[aa>0]=PAL[aa[aa>0]]
            else:
                w,h,v=K.raw_hash(L,im)
                dx,dy,px=rec[v,w,h,L.u(im+4)&1]
                x+=dx
                y+=dy
                dst=pic[y:y+len(px),x:x+px.shape[1]]
                dst[:]=np.rint(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
                if not fire:
                    yy,xx=np.where(px[...,3]>=253)
                    got=np.array([x+xx.min(),y+yy.min(),x+xx.max()+1,y+yy.max()+1])/4-[50,46,50,46]
                    want=BOUNDS[j] if j<10 else [-ox,-oy,w-ox,h-oy]
                    print(TABLES[j],got.tolist(),'delta', (got-want).tolist(),'OVER' if max(abs(got-want))>2 else '')
        return pic[40:360,56:344]
    # HdSprites.cpp bypasses the recolour branch for a zero mask. Show
    # both team composites in the right column, with fire at its own origin.
    result=np.full((1600,1440,3),(209,169,110),np.uint8)
    for k in range(5):
        for kind in range(4):
            start=4 if kind<2 else 24
            j=k+5*(kind//2)
            result[296*k:296*(k+1),kind*288:(kind+1)*288]=tile(j,kind%2==0)[start:start+296]
        for team in range(2):
            y=k*296+team*148
            result[y:y+148,1224:1368]=tile(k,fire=True)[4:300].reshape(148,2,144,2,3).mean((1,3))
    for j in range(4):
        for orig in (True,False):
            x=360*j+34+144*(not orig)
            result[1480:,x:x+144]=tile(10+j,orig)[156:276,132:276]
    K.png(PATH+'check.png',1440,1600,result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',D+'check.jpg'],check=True)

if STEP in ('pack','render'): pack()
if STEP in ('pack','render','check'): check()
