"""Mobile Outpost. Run reference/check in Python. Queue Blender for block,
preview, finish (four renders, pack and comparisons), or render0..3, pack
and compare individually. Preserve the previous pack as out/mobile_outpost_pass1.hds.
"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "mobile_outpost"
DESIGN = K.R + "art/design/" + NAME + "/"
MOBD = 0x35
TABLES = {832: 1, 960: 4}


def frames():
    level = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
    base = level.tab("MOBD")[MOBD]
    for table, count in TABLES.items():
        for d in range(16):
            p = level.u(base + table + 4*d)
            assert level.u(p + 4*count + 4) == 0xffffffff
            for f in range(count):
                frame = level.u(p + 4*f + 4)
                ox, oy = struct.unpack_from("<ii", level.d, frame)
                im = level.u(frame + 12)
                w, h, data, flag, ptr = level.sprite(im)
                key = (K.raw_hash(level, im)[2], w, h, flag & 1)
                yield table, d, f, ox, oy, key, data


if sys.argv[-1] == "reference":
    pal = K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1]
    W, H = 8*96, 4*76
    rgb = bytearray([187,165,130]*W*H)
    for t,d,f,x,y,key,data in frames():
        if t == 832:
            print(d,x,y,key[1:3])
            continue
        if f > 1:
            continue
        w = key[1]
        for i,c in enumerate(data):
            if c:
                j = ((d//8*76+f*152+44-y+i//w)*W+d%8*96+48-x+i%w)*3
                rgb[j:j+3] = bytes(pal[c])
    K.png(DESIGN+"original.png", W*2,H*2,b''.join(b''.join(rgb[i:i+3]*2 for i in range(j,j+W*3,3))*2 for j in range(0,len(rgb),W*3)))
    sys.exit()


def check():
    import numpy as np
    import subprocess
    blob = open(K.R+"bin/HD/"+NAME+".hds", "rb").read()
    magic, version, scale, count, team = struct.unpack_from("<4s4I", blob)
    assert (magic,version,scale,count) == (b"KHDS",1,4,64)
    index = {}
    for i in range(count):
        entry = struct.unpack_from("<4I4iI",blob,20+36*i)
        index[entry[:4]] = entry[4:]
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    canvas = np.full((6*324,8*432,3), [193,161,114], np.uint8)
    seen, coverage, centres = {}, [], [[] for _ in range(16)]
    for t,d,f,ox,oy,key,data in frames():
        dx,dy,w,h,p = index[key]
        px = np.frombuffer(blob,np.uint8,4*w*h,p).reshape(h,w,4)
        mask = np.frombuffer(blob,np.uint8,w*h,p+4*w*h).reshape(h,w)
        a = px[:,:,3]
        coverage.append((mask[a>210]>128).mean())
        pos = (dx-4*ox,dy-4*oy)
        iy,ix = np.nonzero(a>210)
        centres[d].append((ix.mean()+pos[0],iy.mean()+pos[1]))
        assert seen.setdefault(key,(d,pos)) == (d,pos)
        if t == 832:
            row,col = divmod(d,4)
        elif d in (2,8):
            row,col = (4 if d==2 else 5),f
        else:
            continue
        x,y = col*864+200,row*324+174
        orig = np.frombuffer(data,np.uint8).reshape(key[2],key[1]).repeat(4,0).repeat(4,1)
        dst = canvas[y-4*oy:y-4*oy+orig.shape[0],x-4*ox:x-4*ox+orig.shape[1]]
        dst[orig>0] = pal[orig[orig>0]]
        x,y = x+432+pos[0],y+pos[1]
        dst = canvas[y:y+h,x:x+w]
        dst[:] = np.minimum(255, px[:,:,2::-1] + dst.astype(float)*(1-a[:,:,None]/255))
    drift = np.ptp(centres,axis=1).max()
    print("Maximum opaque centroid drift in HD pixels",drift)
    assert drift < 2 and min(coverage) > .10
    print(len(seen), "unique keys, team coverage",min(coverage),max(coverage))
    path = K.R+"art/prototype/out/"+NAME+"_check.png"
    K.png(path,3456,1944,canvas.tobytes())
    subprocess.run(["sips","-Z","1600","-s","format","jpeg","-s","formatOptions","96",path,"--out",DESIGN+"check.jpg"],check=True)


if sys.argv[-1] == "check":
    check()
    sys.exit()


from common import *
from vehicles import Mesh, place, grid_faces
from hdpack import Pack, load

# Original pixels excluding shadow: S 69x42, E 51x55, SE 83x54, NE 81x55.
# Track centres 57 apart, 11 wide, 51 long, projected side wall 11.
# No weapon or exposed wheels. Eight concealed rollers per side in sheet.
# E shows the two track centres 36 rows apart. Compress world depth
# after rotation to reproduce that projection with the fixed 50 degree camera.
CELL, ANCHOR = (112,96),(51,52)
step = sys.argv[-1]
pi = math.pi
def radial(a,x,y,z):
    return (x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a),z)

def box(m,pos,size,color,a=0,b=0):
    R = Matrix.Rotation(a,3,"Z") @ Matrix.Rotation(b,3,"X")
    v = [R @ Vector((x*size[0],y*size[1],z*size[2])) + Vector(pos)
         for z in (-.5,.5) for x,y in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
    m.add(v,grid_faces(2,4),color)

def drum(m,n,profile,color,start=pi/12):
    v = [(r*math.cos(start+i*2*pi/n),r*math.sin(start+i*2*pi/n),z)
         for z,r in profile for i in range(n)]
    m.add(v,grid_faces(len(profile),n),color)

def wedge(m,a,c):
    m.add([radial(a,x*w,y,z) for high in (0,1)
           for x,w,y,z in [(-1,5.32,7.6,18+12*high),(1,5.32,7.6,18+12*high),
                           (1,6.46,19.4,18+9*high),(-1,6.46,19.4,18+9*high)]],grid_faces(2,4),c)

def shield(m,s,x0,x1,c):
    yz=[(-18.6,2),(18.6,2),(23.2,6.5),(23.2,11.4),(20.5,14.7),(-20.5,14.7),(-23.2,11.4),(-23.2,6.5)]
    m.add([(s*x,y,z) for x in (x0,x1) for y,z in yz],grid_faces(2,8),c)

def block():
    m,c=Mesh(),(.24,)*3
    drum(m,12,[(2,20),(7,22),(18,22)],c)
    drum(m,5,[(18,9),(32,9)],c,-pi/2)
    for i in range(5):
        wedge(m,i*2*pi/5,c)
    box(m,(0,-22,11),(14,5,14),c)
    for s in (-1,1):
        shield(m,s,23.5,34.5,c)
        m.tube([(s*18,0,9),(s*25,0,9)],[9,6],c)
    m.out("grey",Matrix.Scale(PX,4),.75,0,False)

def picture(path):
    im=bpy.data.images.load(path,check_existing=False)
    w,h=im.size
    p=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(p)
    return p.reshape(h,w,4)[::-1]*255

def save(name,arr):
    import subprocess
    path=os.path.join(OUT,NAME+"_"+name+".png")
    K.png(path,arr.shape[1],arr.shape[0],np.clip(arr,0,255).astype('uint8').tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,"--out",DESIGN+name+".jpg"],check=True)

def original(frame):
    t,d,f,x,y,k,data=frame
    pal=np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    p=np.frombuffer(data,np.uint8).reshape(k[2],k[1])
    dst=np.full((96,112,3),[193,161,114],np.uint8)
    dst[52-y:52-y+k[2],51-x:51-x+k[1]][p>0]=pal[p[p>0]]
    return dst.repeat(4,0).repeat(4,1)

def outline(dirs):
    im=picture(os.path.join(OUT,NAME+"_block.png"))
    rows=[]
    idle=list(frames())[:16]
    for d,p in zip(dirs,np.split(im,len(dirs),axis=1)):
        orig=original(idle[d])
        a=p[:,:,3:]/255
        y,x=np.where(a[:,:,0]>.5)
        print(d,(x.min()/4-51,x.max()/4-51,y.min()/4-52,y.max()/4-52))
        rows.append(np.hstack([v[60:316,20:396] for v in
                    (orig,orig*(1-.55*a)+p[:,:,:3]*.55*a,p[:,:,:3]*a+(1-a)*[193,161,114])]))
    save("outline",np.vstack(rows))

# The original headings are uneven. Fit to each pair of copper pad centres.
heading=[0,21,34,56,90,121,146,165,180,195,214,239,270,304,326,339]
def spot(i,d):
    offset=[.25,.4,.25,.5,1.5,.5,0,0,0][min(d,16-d)]
    return pi-math.radians(heading[d]),ground(i*CELL[0]+ANCHOR[0],ANCHOR[1]+offset)

blue=(.015,.066,.277)
rim=(.022,.089,.342)
navy=(.009,.029,.108)
steel=(.206,.195,.184)
light=(.26,.248,.234)
dark=(.06,.056,.051)
black=(.014,.013,.012)
rust=(.16,.054,.018)
tan=(.26,.162,.079)
copper=(.253,.129,.065)
def build(phase):
    armor,trim,fix,paint,soft=Mesh(),Mesh(),Mesh(),Mesh(),Mesh()
    random=np.random.default_rng(5353)
    uni=random.uniform
    sheet=picture(DESIGN+"sheet.png")[:,:,:3]/255

    def chip(fn,x,y,w,h,c):
        pts=[fn(x,y)]
        for t in range(10):
            ang=t*pi/5
            r=uni(.53,1.24)
            pts.append(fn(x+w*r*math.cos(ang),y+h*r*math.sin(ang)))
        paint.add(pts,[(0,k+1,(k+1)%10+1) for k in range(10)],c)

    def bolt(p,n,r=.38):
        v=Vector(p)
        u=Vector(n)
        fix.tube([v-u*.08,v+u*.11],r*1.38,dark,8)
        fix.tube([v+u*.08,v+u*.31],r,light,6)

    # Sample the drawing in local panel coordinates. Keep the patina and
    # scratches, tint intact blue paint separately from exposed metal.
    def transfer(fn,w,h,uv,c,painted=False):
        ny,nx=int(h*3)+1,int(w*3)+1
        xy=[(x,y) for y in np.linspace(0,h,ny) for x in np.linspace(-w/2,w/2,nx)]
        uv=np.array([uv(x,y) for x,y in xy]).astype(int)
        rgb=sheet[uv[:,1],uv[:,0]]
        l=rgb.mean(1,keepdims=True)
        col=np.array(c)*np.clip((l/np.median(l))**1.65,.35,2.2)
        if painted:
            exposed=(rgb[:,0]>rgb[:,2]*1.15) & (rgb[:,0]>.33)
            col[exposed]=rgb[exposed]**2*.43
        paint.add([fn(x,y) for x,y in xy],[(k,k+1,k+nx+1,k+nx) for k in range(nx*(ny-1)) if k%nx!=nx-1],col)

    # Overlapping hull strakes and individually cut deck plates.
    drum(armor,12,[(2,18.8),(6,21.5),(17.9,21.5)],dark)
    drum(trim,12,[(17,22),(18,22)],steel)
    for i in range(12):
        a=i*pi/6
        def at(x,y,z):
            return radial(a,x,y,z)
        n=at(0,1,0)
        c=np.array(steel)*[.84,1.12,.68,.88,.72,.8,.62,1.08,.78,.67,.95,.69][i]
        box(trim,at(0,21.35,16.6),(11.29,.55,2.65),c*.84,a)
        if i==5:
            for j in range(11):
                low=uni(3.2,6.8)
                box(trim,at(j-5,21,8.5+low/2),(1.02,.46+j%2*.63,17-low),steel if j%2 else dark,a)
                chip(lambda x,z:at(x,21.25+j%2*.315,z),j-5,10,.33,uni(1,4),rust)
        else:
            box(armor,at(0,20.92,11),(10.94,.65,11.8),c,a)
        if i==7:
            box(trim,at(0,21.45,12),(8,.7,4),light,a)
            box(trim,at(0,21.84,12),(6.8,.3,2.6),black,a)
        if i in (2,10):
            box(trim,at(0,21.33,10.3),(10.75,.26,5.2),dark,a)
        if i==1:
            box(trim,at(-.8,21.4,9),(7,.48,5.5),steel,a,.06)
        for x in (-4.65,4.65):
            for z in (6.5,14.4):
                chip(lambda u,v:at(u,21.28,v),x,z-(1.55 if z>10 else 0),uni(.45,.97),uni(1.7,3.8) if z>10 else .94,rust)
                bolt(at(x,21.3,z),n)
        v=[at(x*r*.253,r,z) for z in (17.9,18.25) for x,r in ((-1,8),(1,8),(1,21.18),(-1,21.18))]
        trim.add(v,grid_faces(2,4),np.array(steel)*uni(.69,1.14))
        for x in (-4.4,4.4):
            chip(lambda u,v:at(u,v,18.28),x,20,.83,.7,rust)
            bolt(at(x,20,18.3),(0,0,1))
        if i in (1,4,8,10):
            pts=[(-4,17),(1,15),(4,16),(4.6,20),(-2,20.7),(-4,19)]
            trim.add([at(x,y,z) for z in (18.23,18.57) for x,y in pts],grid_faces(2,6),light if i!=8 else steel)
        if i not in (5,6):
            x=uni(-3.4,2)
            chip(lambda u,v:at(u,21.31,v),x,6.3,2.12,1.15,(.092,.069,.049))
            chip(lambda u,v:at(u,21.32,v),x+.3,6.1,1.46,.69,(.174,.115,.069))
            chip(lambda u,v:at(u,21.29,v),x+1,14.2,1.46,.74,dark)
            chip(lambda u,v:at(u,21.30,v),x+.5,12.77,.42,1.83,rust)
        for x in (-4.8,3.6):
            chip(lambda u,v:at(u,21.65,v),x,16.8,uni(.7,1.7),.64,rust if i%3 else dark)
            chip(lambda u,v:at(u,21.29,v),x,7,1.1,uni(.9,2),(.121,.084,.051))
        chip(lambda u,v:at(u,v,18.32),uni(-3,3),20.87,1.65,.52,dark)
    # Gate, recessed shutter and hanging chain.
    box(armor,(0,-21.8,11),(14.5,4,14.7),blue)
    box(trim,(0,-23.9,10.5),(10,.5,12.4),black)
    box(trim,(0,-22.6,18),(15.7,4.86,2.46),rim)
    for j in range(6):
        box(trim,(0,-24.42,5.5+j*1.94),(9.3,.79,1.25),(.044,.042,.04),0,-.17)
    for s in (-1,1):
        box(armor,(6.2*s,-24,10.6),(2.6,1.5,14),blue)
        for z in (5,9,14):
            bolt((s*6.2,-24.8,z),(0,-1,0),.69)
        for j in range(4):
            chip(lambda u,v:(u,-24.81,v),s*uni(5,7),uni(5,16),.4,1,rust)
    for x in (-6.4,6.4):
        bolt((x,-23.7,19.3),(0,0,1),.46)
    for j in range(12):
        chip(lambda x,y:(x,y,19.268),uni(-7.2,7.2),uni(-24.71,-24.3),uni(.45,1.41),.29,[rust,dark,steel][j%3])
    for x,w,c in [(-5,1.9,steel),(-2,1.4,rust),(4,2,dark)]:
        chip(lambda u,v:(u,-25.055,v),x,18.44,w,.68,c)
        chip(lambda u,v:(u,v,19.30),x,-24.1,w,.74,c)
    for x in (-3.7,3.25):
        box(trim,(x,-22.42,19.28),(6.45,3.73,.19),blue if x<0 else (.026,.079,.227))
        chip(lambda u,v:(u,v,19.4),x+.55,-23.5,1.62,.82,(.133,.106,.085))
    for j in range(15):
        x=(j-7)*.88
        z=6+x*x*.19
        angle=math.atan(.38*x)
        pts=[]
        for t in np.linspace(0,2*pi,13):
            u,v=1.17*math.cos(t),.63*math.sin(t)
            pts.append((x+u*math.cos(angle)-v*math.sin(angle),-25.36+v*(j%2),z+u*math.sin(angle)+v*math.cos(angle)))
        fix.tube(pts,.29,tan if j%2 else copper,6)

    # Cap edges align with the inner ends of the five vents.
    drum(armor,5,[(18,9.25),(31,9.25)],dark,-pi/2)
    drum(trim,5,[(30.4,9.65),(32,9.65)],light,-pi/2)
    for x,y,k in [(-3,2,.18),(-2,1,.2),(2,-3,-.4)]:
        box(fix,(x,y,32.04),(3.3,.17,.07),steel,k)
    for j in range(4):
        ang=uni(0,2*pi)
        chip(lambda x,y:radial(ang,x,y,32.03),0,uni(6.5,7.4),uni(.64,1.39),.48,steel)
    for i in range(5):
        a=i*2*pi/5
        def at(x,y,z):
            return radial(a,x,y,z)
        bolt(at(0,-7.85,32),(0,0,1),.66)
        chip(lambda x,y:at(x,y,32.035),.5,-7.9,1.22,.72,steel)
        meshes=(armor,trim,fix,paint)
        starts=[len(m.v) for m in meshes]
        wedge(armor,a,blue)
        # Lid and edge chips. The plan-view centres are around (768,226).
        def lid(x,y):
            return at(x,7.8+y,30.21-.25*y)
        box(trim,at(0,13.1,28.54),(10.1,11.16,.55),rim,a,-math.atan(.25))
        def uv(x,y):
            u,v,_=at(x,8.5+.84*y,0)
            return (768+u*7.25,226-v*7.5)
        transfer(lid,9.88,10.57,uv,[blue,(.029,.079,.242),blue,navy,blue][i],True)
        # Replacement lip, folded up at a torn corner.
        split=[3.1,6.6,4.9,3.8,7.1][i]
        box(trim,lid(0,split),(10.1,.57,.18),black,a,-.245)
        pts=[(-5,.1),(5,.1),(5,split-.32),(2,split-.32),
             (1.6,split-.83),(.8,split-.34),(-5,split-.34)]
        patch=[(.032,.085,.255),blue,navy,blue,(.027,.075,.201)][i]
        trim.add([Vector(lid(x,y))+Vector((0,0,z+(.42 if k==3 else 0)))
                  for z in (.03,.25) for k,(x,y) in enumerate(pts)],grid_faces(2,len(pts)),patch)
        for u in (-3.85,3.85):
            bolt(Vector(lid(u,.8))+Vector((0,0,.25)),(0,0,1))
        for u,v,w,h in [(-3.6,.55,1.47,.7),(2,split-.7,1.43,.59),(4.45,8,.76,1.7),(-2,10.1,2,.67)]:
            z=.3 if v<split else .06
            chip(lambda x,y:Vector(lid(x,y))+Vector((0,0,z)),u,v,w,h,(.14,.107,.08))
        for side in (-1,1):
            for y in (9.6,17):
                chip(lambda u,v:at(side*(5.36+.097*(u-7.6)),u,v),y,23.9,uni(.57,1.25),uni(1.4,2.8),rust)
            chip(lambda u,v:at(side*(5.38+.097*(u-7.6)),u,v),12,19.8,2.56,.92,dark)
        chip(lambda u,v:at(u,19.98,v),uni(-4,4),26.45,1.89,.66,steel)
        for s in (-1,1):
            for y in (.78,9.7):
                bolt(lid(s*3.89,y),(0,0,1))
            for j in range(5):
                y=uni(.4,10)
                chip(lambda u,v:at(u,7.8+v,30.26-.25*v),s*4.8,y,uni(.14,.7),uni(.26,1.22),[dark,rust,steel][j%3])
        for side in (-1,1):
            def cheek(u,v):
                return at(side*(5.39+.097*(u-7.6)),u,v)
            box(trim,at(side*5.97,13.65,25.78),(.28,10.91,.42),navy,a-side*.096,-.237)
            chip(cheek,14.4,26.95,2.25,.75,(.168,.138,.11))
            chip(cheek,18.66,22.3,.69,2.48,(.143,.103,.072))
            chip(cheek,11.17,21.1,1.84,.69,(.055,.038,.025))
            # Folded seam on each cheek and grime where it meets the deck.
            box(trim,at(side*5.99,13.6,19.2),(.47,10.7,.72),navy,a-side*.096)
            for y in (10,17):
                bolt(at(side*(5.32+.097*(y-7.6)),y,24.9),at(side,0,0))
        box(trim,at(0,19.45,22.4),(9.8,.54,6.8),navy,a)
        box(trim,at(0,19.76,22.4),(8.9,.25,5.86),black,a)
        for side in (-1,1):
            box(trim,at(side*5.74,19.45,22.5),(.87,.72,8.1),rim,a)
            for z in (19.6,25.3):
                bolt(at(side*5.76,19.87,z),at(0,1,0))
        box(trim,at(0,19.58,26.48),(12.35,.74,1.48),blue,a)
        if i!=2:
            for z in (20.5,22,23.5,25):
                box(trim,at(0,20.05,z),(8.6,.57,.43),dark,a,-.24)
        else:
            for x in (-3,-1,1,3):
                box(trim,at(x,20.06,25.6),(1.1,.43,uni(1,3)),dark,a,.18)
        chip(lambda x,y:at(x,y,18.31),0,20,2.32,.77,black)
        if i==2:
            for x in (-3,0,2.6):
                box(trim,at(x,19.73,21.82),(.46,.4,5.4),dark,a,.11)
        if i==3:
            box(trim,at(0,15.7,28.44),(10,.9,.54),steel,a,-.24)
            box(trim,at(0,15.7,28.75),(1,4,.32),light,a,-.24)

        # Shorten each entire vent about its seat on the cap.
        for mesh,start in zip(meshes,starts):
            for verts in mesh.v[start:]:
                verts[:,:2]=verts[:,:2]*.865+np.array(at(0,7.6,0))[:2]*.135
                verts[:,2]=18.25+(verts[:,2]-18.25)*.91

    # Canvas bundles with compressed ends and straps, fitted to the aft arc.
    def bundle(center,size,a,c):
        v=[]
        for u,r in [(-1,.47),(-.91,.89),(-.72,1),(-.51,.89),(0,1.06),(.52,.9),(.8,1),(1,.67)]:
            for t in np.arange(16)*pi/8:
                rr=r*uni(.94,1.05)
                v.append(Vector(center)+Vector(radial(a,u*size[0],size[1]*rr*math.cos(t),size[2]*rr*math.sin(t))))
        soft.add(v,grid_faces(8,16),np.array(c)*random.uniform(.68,1.27,(128,1)))
    cargo=(soft,fix,trim,armor)
    start_cargo=[len(m.v) for m in cargo]
    bundle((0,21.48,22.15),(6.72,3.37,3.9),0,(.122,.088,.049))
    for x in (-3.3,3.3):
        fix.tube([(x-.52,21.48,22.15),(x+.52,21.48,22.15)],3.74,(.065,.029,.013),20)
        box(trim,(x,21.7,25.58),(1.38,1.61,.27),tan)
        box(trim,(x,21.7,25.73),(.75,1,.2),dark)
    for z in (20.35,23.44):
        bundle((10.8,18.1,z),(4.3,3,2.18),-.5,tan)
    olive=(.098,.091,.04)
    box(armor,(-9.6,17.7,22),(5.6,3.8,7.4),olive,.45)
    fix.tube([(-11.5,16.8,25),(-11.5,16.8,26.7),(-8.5,18.3,26.7),(-8.5,18.3,25)],.42,olive)
    for j in (-1,1):
        fix.tube([(-12,18.6,22+j*2),(-8.3,20.38,22-j*2)],.23,olive)

    for mesh,start in zip(cargo,start_cargo):
        for verts in mesh.v[start:]:
            verts[:]=verts*[.83,.63,.63]+[0,7.42,6.8]

    # Closed track path in the longitudinal plane. The upper run travels
    # towards the gate. Pads, hinge pins, repairs and chips move together.
    loop=np.array([(21,15.75),(-21,15.75),(-24.35,12),(-24.35,6),
                   (-19,1),(19,1),(24.35,6),(24.35,12),(21,15.75)])
    arc=np.r_[0,np.linalg.norm(np.diff(loop,axis=0),axis=1).cumsum()]
    pitch=arc[-1]/36
    def point(t):
        return np.array([np.interp(t%arc[-1],arc,c) for c in loop.T])
    for s in (-1,1):
        trim.tube([(s*x,-6,9.1) for x in (18,21,21.5,23.54,24.61)],[8.3,8.3,7.3,5.5,5.5],(.376,.37,.35),20)
        trim.tube([(s*20.7,-6,9.1),(s*21.43,-6,9.1)],8.24,steel,20)
        shield(armor,s,24.61,33.45,black)
        for end in (-1,1):
            for j,y in enumerate((2.6,7.8,13,19.4)):
                z,r=(7.8,4.02) if j==3 else (4.2,2.34)
                trim.tube([(s*33,y*end,z),(s*34.14,y*end,z)],r,dark,16)
                fix.tube([(s*34,y*end,z),(s*34.27,y*end,z)],r*.7,(.104,.077,.054),12)
                bolt((s*34.3,y*end,z),(s,0,0),.56)
            # Slightly raked side armour and a single centre brace.
            panel=[(0,4.6),(16,4.6),(22,9),(21,14.6),(0,14.6)]
            armor.add([(s*(x+.17*(z-14)),end*y,z) for x in (33.46,34.66)
                       for y,z in panel],grid_faces(2,5),np.array(dark)*uni(1,1.43))
            for y in (2,14,19):
                for z in (8,13):
                    bolt((s*(34.7+.17*(z-14)),y*end,z),(s,0,0))
        box(trim,(s*34.91,0,9.6),(.84,3.14,12),blue)
        for sign in (-1,1):
            def wall(u,v):
                return (s*(34.71+.17*(v-14)),sign*u,v)
            for y in (4.1,10,15):
                chip(wall,y,6.3,uni(1.7,3.6),uni(.7,1.52),(.143,.096,.052))
            chip(wall,14,11.6,1.05,2.4,rust)
            chip(wall,4,13.6,2.47,.73,steel)
            chip(wall,18,10.4,1.64,1.1,black)
        for z in (5.5,12.9):
            chip(lambda u,v:(s*35.36,u,v),.66,z,.82,1.51,(.151,.119,.081))
        for y in (-17,-7,7,17):
            for z in (5.1,14.2):
                chip(lambda u,v:(s*(34.72+.17*(v-14)),u,v),y,z,1.14,.49,rust)
        for y in (-14,-6,6,13):
            chip(lambda u,v:(s*(34.74+.17*(v-14)),u,v),y,6,1.78,.9,(.108,.066,.032))
        for j in range(36):
            t=(j+phase*.25)*pitch
            y,z=point(t)
            dy,dz=point(t+pitch*.48)-point(t-pitch*.48)
            b=math.atan2(-dz,-dy)
            def link(u,v,h):
                return (s*29.05+u,y+v*math.cos(b)-h*math.sin(b),z+v*math.sin(b)+h*math.cos(b))
            for side in (-1,1):
                box(trim,link(side*4.57,0,.02),(1.61,pitch*.98,1.33),blue if j%4 else (.021,.052,.16),0,b)
            if s==1 and j==5:
                fix.tube([link(-5,0,.35),link(5,0,.35)],.47,steel)
                continue
            box(trim,link(0,0,.04),(8.07,pitch*.96,1.15),dark,0,b)
            wood=j==(4 if s==1 else 9)
            repaired=j in ((2,11,22,29) if s==1 else (5,13,24,32))
            c=np.array(tan if wood else steel if repaired else copper)*uni(.64,1.13)
            box(trim,link(0,0,.7),(7.44,pitch*.85,.59),c,0,b)
            if wood:
                for v in (-.51,.43):
                    box(fix,link(0,v,1),(8,.13,.085),dark,0,b)
            for u in (-3.11,3.11):
                fix.tube([link(u,0,.93),link(u,0,1.2)],.38,light,6)
            chip(lambda x,v:link(x,v,1.02),uni(-2,2),.28,uni(.75,1.7),.49,c*.61)
            for side in (-1,1):
                chip(lambda x,v:link(x,v,.71),side*uni(4.24,4.84),uni(-.4,.42),.57,uni(.48,1.21),[steel,navy,(.112,.078,.048),dark][(j+side)%4])
                if (j+side)%3:
                    chip(lambda x,v:link(x,v,1.04),side*2.33,-.74,uni(.73,1.58),.63,
                         (.092,.065,.044) if j%3 else (.206,.162,.112))
                if j%3!=1:
                    chip(lambda v,h:link(side*5.39,v,h),.08,.04,1.27,.6,(.126,.086,.058))
            box(fix,link(0,-1.23,1.01),(7.43,.18,.07),c*1.48,0,b)
    for m,n,b in ((armor,"hull",.32),(trim,"steel",.105),(fix,"fasteners",0),
                  (paint,"patina",0),(soft,"canvas",0)):
        obj=m.out(n,Matrix.Scale(PX,4),.65,.15 if m!=soft else 0,m==soft,b*PX)


batches=["render%d"%i for i in range(4)]
def render_row(step):
    sc=reset()
    dirs=[0,4,8,6,12] if step=="block" else [0,4,6,8] if step=="preview" else range(16)
    phase=batches.index(step) if step in batches else 0
    cw,ch=CELL
    place(block if step=="block" else lambda:build(phase),
          [spot(i,d) for i,d in enumerate(dirs)])
    depth=bpy.data.objects.new("projected depth",None)
    sc.collection.objects.link(depth)
    depth.scale.y=.63/SE
    for o in sc.objects:
        if o.type=="MESH":
            o.parent=depth
            o.location.y/=depth.scale.y
    w,h=cw*len(dirs),ch
    if step!="block":
        mesh_object("ground",[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                              (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,NAME+"_"+step+".png",12 if step in batches else 5,transparent=True)
    if step=="block":
        outline(dirs)
if step in ("block","preview") or step in batches:
    render_row(step)
if step=="finish":
    for batch in batches:
        render_row(batch)
if step in ("pack","finish"):
    paths = [os.path.join(OUT,NAME+"_"+b+".png") for b in batches]
    img = np.concatenate([load(p,vivid=1.15,contrast=1.15) for p in paths])
    pack = Pack()
    # Idle keys are all present in motion, at direction-dependent phases.
    for t,d,f,x,y,key,data in frames():
        if t==960:
            pack.add(NAME,MOBD,t+4*d,d,f,img,d,f,CELL,ANCHOR)
    assert all(r[5] in pack.found for r in frames())
    pack.save(NAME)

def compare(preview=False):
    sand=np.array([193,161,114])
    idle=list(frames())[:16]
    dirs=[0,4,6,8]
    def packed(path):
        data=open(path,"rb").read()
        rows=[struct.unpack_from("<4I4iI",data,20+i*36) for i in range(64)]
        index={q[:4]:q[4:] for q in rows}
        result=[]
        for _,d,_,ox,oy,k,_ in idle:
            dx,dy,w,h,p=index[k]
            x,y=204+dx-4*ox,208+dy-4*oy
            im=np.tile(sand,(384,448,1)).astype(float)
            px=np.frombuffer(data,np.uint8,4*w*h,p).reshape(h,w,4)
            im[y:y+h,x:x+w]=px[:,:,2::-1]+sand*(1-px[:,:,3:]/255)
            result.append(im[56:344,24:408])
        return result
    old=packed(os.path.join(OUT,NAME+"_pass1.hds"))
    if preview:
        new={}
        for d,p in zip(dirs,np.split(load(os.path.join(OUT,NAME+"_preview.png"),vivid=1.15,contrast=1.15),4,axis=1)):
            m=p[:,:,3]>242
            team=m&(p[:,:,4]>128)
            rgb=p[:,:,2::-1].astype(float)
            print(d,"coverage",team.sum()/m.sum(),"rgb",rgb[team].mean(0),"tone",(rgb[m]@[.299,.587,.114]).mean()/255)
            new[d]=(p[:,:,2::-1]+sand*(1-p[:,:,3:4]/255))[56:344,24:408]
    else:
        new=packed(K.R+"bin/HD/"+NAME+".hds")
        save("directions",np.vstack([np.hstack([original(idle[d])[56:344,24:408],old[d],new[d]]) for d in range(0,16,2)]))
    def small(im):
        return im.reshape(144,2,192,2,3).mean((1,3))
    def row(seq):
        return np.hstack([small(seq[d]) for d in dirs])
    # Compare the two packs at the same two screen pixels per original pixel.
    tank=open(K.R+"bin/HD/anaconda_tank.hds","rb").read()
    entries=[struct.unpack_from("<4I4iI",tank,20+36*i) for i in range(struct.unpack_from("<I",tank,12)[0])]
    index={v[:4]:v[4:] for v in entries}
    level=K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    def anaconda(d):
        tile=np.tile(sand,(288,384,1)).astype(float)
        x,y=184,153
        for table in (1088,960):
            f=level.u(level.u(level.tab("MOBD")[77]+table+d*4)+4)
            ox,oy=struct.unpack_from("<ii",level.d,f)
            im=level.u(f+12)
            w,h,v=K.raw_hash(level,im)
            dx,dy,w,h,p=index[v,w,h,level.u(im+4)&1]
            u,v=x+dx-4*ox,y+dy-4*oy
            px=np.frombuffer(tank,np.uint8,4*w*h,p).reshape(h,w,4)
            dst=tile[v:v+h,u:u+w]
            dst[:]=px[:,:,2::-1]+dst*(1-px[:,:,3:]/255)
            if table==1088:
                dx,dy=struct.unpack_from("<ii",level.d,level.u(f+24)+4)
                x+=dx//64
                y+=dy//64
        return tile
    save("army",np.vstack([row(old),row(new),row({d:anaconda(d) for d in dirs})]))
    art=picture(DESIGN+"gameview.png")[:,:1024,:3]
    if preview:
        four=np.vstack([np.hstack([new[d] for d in pair]) for pair in (dirs[:2],dirs[2:])])
        bottom=np.tile(sand,(288,1280,1))
        bottom[:,512:]=np.vstack([row(old),row(new)])
        save("proof",np.vstack([np.hstack((art[::2,::2],np.vstack((four[15:271],four[303:559])))),bottom]))
    else:
        canvas=np.empty((2468,5120,3),np.uint8)
        canvas[:]=sand
        canvas[128:2176,:2048]=art.repeat(2,0).repeat(2,1)
        for i,d in enumerate(dirs):
            y,x=1152*(i//2),2048+1536*(i%2)
            canvas[y:y+1152,x:x+1536]=new[d].clip(0,255).astype(np.uint8).repeat(4,0).repeat(4,1)
        canvas[2314:2458,1792:3328]=np.hstack([row(old),row(new)]).clip(0,255)
        save("wasteland",canvas)
        save("checks",np.hstack([picture(DESIGN+n+".jpg")[::2,::2,:3] for n in ("check-pass1","check")]))
if step=="finish":
    check()
    compare()
if step in ("preview","compare","proof"):
    compare(step!="compare")
