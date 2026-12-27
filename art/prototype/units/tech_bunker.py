"""Neutral rising vault. Run reference in Python, then preview, render and pack in queued Blender."""
import os, sys, struct, subprocess
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='tech_bunker'
DESIGN=K.R+'art/design/'+NAME+'/'
STEP=sys.argv[-1]
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[9]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
# Slot 8 in each lookup. Closed, rising/opening (last held), open and dock lights.
TABLES={380:[0],444:[0,1,2,3,4,5,6,7,7],508:[7],252:[8,8,9,9]}
FRAMES=[(444,f) for f in range(8)]+[(252,0),(252,2)]

def frame(t,f):
    p=L.u(L.u(B+t)+4+4*f)
    im=L.u(p+12)
    w,h,px,_,_=L.sprite(im)
    return (*struct.unpack_from('<ii',L.d,p),np.frombuffer(px,np.uint8).reshape(h,w),im)

def label(a,x,y,s):
    for c in s:
        if c!=' ':
            bits=[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,1040][int(c) if c!=':' else 10]
            m=np.array(list(f'{bits:015b}')).reshape(5,3)=='1'
            a[y:y+15,x:x+9][m.repeat(3,0).repeat(3,1)]=32
        x+=13

if STEP=='reference':
    a=np.full((3*696,3*600,3),189,np.uint8)
    for i,(t,f) in enumerate(FRAMES):
        ox,oy,p,im=frame(t,f)
        x=i%3*600+12 if i<8 else 1310
        y=i//3*696+30 if i<8 else 1550+(i-8)*220
        label(a,x,y-22,['380:0 444:0','444:1','444:2','444:3','444:4','444:5','444:6','444:7 444:8 508:0','252:0 252:1','252:2 252:3'][i])
        q=p.repeat(6,0).repeat(6,1)
        a[y:y+len(q),x:x+q.shape[1]][q>0]=PAL[q[q>0]]
        u=L.u(L.u(B+t)+4+4*f)
        print(i,struct.unpack_from('<17i',L.d,L.u(u+24)) if i<4 else '')
    K.png(DESIGN+'original.png',a.shape[1],len(a),a.tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi,radians
W,H,A,D=136,136,64,62
PATH=OUT+'/'+NAME+'_'

def model(k,col):
    # Local x across the entrance, -y out along the ramp. Fit the two
    # roof diagonals separately to the slightly skewed original projection.
    rng=np.random.default_rng(901)
    drop=13*max(0,3-k)/CE
    parts={}
    group=Matrix.Identity(4)
    def mat(name,c,metal=.24):
        m=material(name,c,.72,metal,.38,7,.1)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.24
        return m
    roof=mat('ash',(.237,.219,.206))
    trim=mat('ribs',(.184,.171,.16))
    rim=mat('edge',(.205,.19,.168),.46)
    steel=mat('steel',(.072,.068,.071),.4)
    panel=mat('wall',(.037,.035,.041))
    door=mat('door',(.044,.041,.045),.44)
    black=mat('seals',(.017,.015,.014))
    void=mat('vault',(.002,.004,.008),0)
    void.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
    rust=mat('rust',(.17,.055,.019))
    dust=mat('clay',(.23,.136,.073))
    red=mat('signal'+str(k==8),(.43,.004,.001))
    bs=red.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(1,.012,.001,1)
    bs.inputs['Emission Strength'].default_value=2 if k==8 else .025

    def solid(points,faces,m,b):
        p=[group@Vector(v) for v in points]
        if max(v.z for v in p)<=drop:return
        verts,polys=parts.setdefault((m,b),([],[]))
        n=len(verts)
        for x,y,z in p:
            # The lift emerges through a fixed ground plane.
            v=ground(A+col*W+.90*x+.56*y,D+12+.32*x-.64*y)
            v.z=max(.01,z-drop)*PX
            verts.append(v)
        polys.extend(tuple(i+n for i in face) for face in faces)

    def loft(lower,upper,m,b=.16):
        n=len(lower)
        solid(lower+upper,[tuple(reversed(range(n))),tuple(range(n,2*n))]+
              [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],m,b)

    def plate(poly,z,h,m,b=.16):
        loft(*[[(x,y,t) for x,y in poly] for t in (z,z+h)],m,b)

    def rect(x,y,w,l):
        return [(x+i*w/2,y+j*l/2) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]

    def box(x,y,z,w,l,h,m,b=.16):
        plate(rect(x,y,w,l),z-h/2,h,m,b)

    def disk(x,y,z,r,m,h=.24):
        plate([(x+r*cos(i*pi/6),y+r*sin(i*pi/6)) for i in range(12)],z,h,m,.055)

    def chip(x,y,z,w,l,m):
        poly=[]
        for i in range(10):
            a=i*pi/5
            r=rng.uniform(.19,.65)
            poly.append((x+w*r*cos(a),y+l*r*sin(a),z))
        solid(poly,[tuple(range(10))],m,0)

    def transform(x,y,z,angle=0):
        return Matrix.Translation((x,y,z))@Matrix.Rotation(radians(angle),4,'X')

    # Recessed entrance, plinth, jambs and telescoping side armor.
    box(0,2,34,39,34,68,void)
    box(0,-18,3,40,5,6,trim)
    box(0,-18.7,65.7,40,3.5,6.6,trim)
    for s in (-1,1):
        box(s*17.5,-18,34,5,5,68,trim,.4)
        box(s*14.9,-17.9,34,1.2,3.5,58,steel)
        box(s*13.9,-16.8,34,.65,2,58,rim)
        box(s*19,0,34,2,39,68,steel)
        for z in (17.6,54):
            box(s*18.75,0,z,7,46,7,trim,.4)
            box(s*18.7,-23,z,5,.26,5.2,rim)
            for x in (-1.8,1.8):
                for t in (-1.65,1.65):
                    box(s*18.7+x,-23.24,z+t,.54,.3,.54,steel,.08)
        for z in (25,41):
            box(s*17.5,-20.55,z,4.7,.45,15.7,trim)
            for x in (-1.6,1.6):
                for t in (-6.8,6.8):
                    box(s*17.5+x,-20.9,z+t,.6,.32,.6,steel,.11)
        group=Matrix.Rotation(s*pi/2,4,'Z')@transform(0,-20,0,90)
        for y,h in [(5.2,10),(34,32),(63,10.5)]:
            for j in range(4):
                x=(j-1.5)*9.5
                box(x,y,.08,9.34,h,.47,panel if y==34 else steel)
                for a in (-3.9,3.9):
                    for d in (-1,1):
                        disk(x+a,y+d*(h/2-1),.32,.33,rim)
                    chip(x+a,y+h/2-2,.34,.86,4,rust)
                chip(x,y-h/2+1,.35,4,1.5,dust if y==5.2 else rim)
        box(9,24,.46,10,9,.42,steel)
        for j in range(5):
            box(9,21+j*1.3,.74,8,.67,.42,black,.08)
            box(9,21.4+j*1.3,.95,8,.34,.45,rim,.08)
        group=Matrix.Identity(4)

    # Four sloped roof faces with flanged, dark recessed observation ports.
    loft(*[[(x,y,z) for x,y in rect(0,0,w,w)] for w,z in [(40,68.7),(17,83)]],roof,.32)
    for j in range(4):
        group=Matrix.Rotation(j*pi/2,4,'Z')@transform(0,-20,68.7,math.degrees(math.atan2(14.3,11.5)))
        box(0,9,.05,.17,18,.13,steel,.02)
        for s in (-1,1):
            x=s*5.95
            box(x,10.5,.18,11.1,4.55,.52,rim)
            box(x,10.5,.42,10.45,3.85,.2,void,.08)
            for dx in (-5,5):
                disk(x+dx,8.46,.46,.19,trim,.09)
            for u in (2,12,17):
                disk(s*u,1.15,.08,.37,steel)
                chip(s*u,1.88,.085,.78,2.4,rust)
            for i in range(9):
                chip(s*rng.uniform(1,17),rng.uniform(.3,2.3),.09,1.6,.63,rim)
    group=Matrix.Identity(4)
    box(0,0,83.6,17.6,17.6,1.85,steel,.33)
    box(0,0,84.5,16.25,16.25,.72,roof)
    for s in (-1,1):
        for t in (-1,1):
            disk(s*7,t*7,84.88,.85,steel)
            disk(s*7,t*7,85.12,.49,trim)
    for x,y,r in [(-4.6,-1,1.16),(1,4.15,1.15),(3.4,-2.25,1.12),(0,0,.68)]:
        disk(x,y,84.86,r+.43,steel,.4)
        disk(x,y,85.25,r,red,.63)
        disk(x,y,85.87,r*.72,red,.28)

    # The lower door becomes the ramp. Its V socket mates with the canopy.
    i=max(0,min(k,7)-3)
    group=transform(0,-19.95,6,[-90,-70,-48,-36,9.35][i])
    # The extended toe clears the sill before the last section seats.
    group=group@Matrix.Diagonal((1,[1,1,1.06,1.19,1.02][i],1,1))
    plate([(-14.5,-27),(-5,-27),(-3,-23),(3,-23),(5,-27),(14.5,-27),(14.5,0),(-14.5,0)],-1.55,3.1,door,.38)
    for s in (-1,1):
        for side in (-1,1):
            z=side*1.62
            box(s*11.45,-13.4,z,5.45,26.2,.32,steel)
            box(s*8.35,-13.4,z,.24,26.2,.29,black,.04)
            for y in (-2,-12,-25):
                for x in (9.6,13.1):
                    disk(s*x,y,z+side*.15-.11,.39,rim,.34)
                chip(s*13,y,z+side*.21,2.4,2,rust)
            for j in range(12):
                chip(s*rng.uniform(1,8),rng.uniform(-21,-3),z+side*.05,.5,3,rim if j%2 else black)
            for j in range(5):
                chip(s*(6+j*1.7),-26.35,z+side*.2,2,1,dust)
    # Top leaf rolls inward along the ceiling as it swings up.
    group=transform(0,-19.95+[0,7,12,14,16][i],62,[90,58,37,16,0][i])@Matrix.Diagonal((1,1.55,1,1))
    plate([(-14.5,-18),(-5,-18),(-3,-22),(3,-22),(5,-18),(14.5,-18),(14.5,1),(-14.5,1)],-1.65,3.3,door,.32)
    for side in (-1,1):
        z=side*1.77
        for x in (-10,0,10):
            box(x,-8.6,z,8.65,17,.33,steel if side==1 else door)
            for u in (-3.4,3.4):
                for y in (-2,-16):
                    disk(x+u,y,z+side*.18-.12,.42,rim,.38)
                    chip(x+u,y+1,z+side*.21,1,3,rust)
            for j in range(6):
                chip(x+rng.uniform(-4,4),-16.7,z+side*.22,2,1,rim)
    for (m,b),(verts,faces) in parts.items():
        ob=mesh_object(m.name,verts,faces,m,False)
        if b:
            mod=ob.modifiers.new('chamfer','BEVEL')
            mod.width=b*PX
            mod.segments=2
            mod.harden_normals=True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    preview=STEP=='preview'
    stages=[0,3,5,7] if preview else range(9)
    for col,k in enumerate(stages):
        model(k,col)
    # Ground shadow is projected separately from the footprint when packing.
    camera(sc,W*len(stages),H,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 10,transparent=True)

def pack():
    cells=np.split(load(PATH+'render.png',vivid=1.14,contrast=1.15,blue=6),9,axis=1)
    y,x=np.mgrid[:4*H,:4*W]/4
    y-=D
    x-=A
    # The dock point follows the cap, at y = -4, -17, -30, -43.
    for k,(t,f) in enumerate(FRAMES[:8]):
        a=L.u(L.u(L.u(B+t)+4+4*f)+24)
        assert struct.unpack_from('<3i',L.d,a+32)==(0,0,-256*(4+13*min(3,k)))
    lights=[]
    for src in (cells[8],cells[7]):
        patch=np.zeros_like(src)
        patch[abs(y)<4.01]=np.roll(src,43*4,axis=0)[abs(y)<4.01]
        patch[(x<-7)|(x>=7)|(y>=4)]=0
        lights.append(patch)
    rng=np.random.default_rng(9)
    grit=rng.normal(size=x.shape)
    noise=0
    for scale in (4,11,28):
        u,v=(x+A)/scale*4,(y+D)/scale*4
        a,b=u.astype(int),v.astype(int)
        grid=rng.normal(size=(b.max()+2,a.max()+2))
        noise=noise+sum(grid[b+j,a+i]*(1-abs(u-a-i))*(1-abs(v-b-j)) for i in range(2) for j in range(2))
    radius=np.hypot((x-.5)/47,(y-23)/34)
    earth=np.clip((1.03-radius+.033*noise+.018*grit)*5,0,.96)
    soil=np.clip(np.array([43,92,145])+(noise*9+grit*9)[...,None],0,255)
    fade=np.clip(np.minimum.reduce([x+53,55-x,y+58,63-y])/5,0,1)
    for k,c in enumerate(cells[:8]):
        # Copy the dim lamp background from the same cap at each lift height.
        shift=4+13*min(k,3)
        q=np.roll(lights[1],-4*shift,axis=0)
        c[q[...,3]>0]=q[q[...,3]>0]
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        # Soft contact and cast shadows. Invert the model's screen basis to
        # project the rectangular shaft and the moving lower leaf onto dirt.
        def footprint(dx,dy,w,front,back):
            u=(.64*(x-dx)+.56*(y-12-dy))/.7552
            v=(.32*(x-dx)-.9*(y-12-dy))/.7552
            dist=np.maximum.reduce([abs(u)-w,front-v,v-back])
            return np.clip(.5-dist/4,0,1)
        shadow=.59*footprint(2+min(k,3)*2,1+min(k,3),21,-21,21)
        shadow=np.maximum(shadow,.69*footprint(0,0,21,-21,21))
        if k>=4:
            reach=[29,40,44,47][k-4]
            shadow=np.maximum(shadow,.57*footprint(2,1,14,-reach,-17))
        # Keep the shadow + dirt layer translucent even at its densest.
        opacity=(1-c[...,3]/255)*fade
        a=opacity*np.maximum(earth,shadow)
        c[...,:3]=np.rint(c[...,:3]+soil*(a*(1-shadow))[...,None])
        c[...,3]=np.rint(c[...,3]+a*255)
    p=Pack()
    sprites=cells[:8]+lights
    for t,seq in TABLES.items():
        assert [d for d in range(16) if B+t-32+d*4 in L.ptr]==[8]
        assert L.u(B+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            assert frame(t,f)[3]==frame(*FRAMES[k])[3]
            p.add(NAME,9,t,8,f,sprites[k],0,0,(W,H),(A,D))
    assert len(p.found)==10
    p.save(NAME)

def bounds(mask):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    assert struct.unpack_from('<4s3I',data)==(b'KHDS',1,4,10)
    records={}
    for i in range(10):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        assert not any(data[o+4*cw*ch:o+5*cw*ch])
        records[v,w,h,m]=x,y,px
    tiles=[]
    for k,(t,f) in enumerate(FRAMES):
        ox,oy,p,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        x,y,px=records.pop((v,w,h,L.u(im+4)&1))
        # Palette 152 and orange earth include scattered pixels outside the vault.
        old=bounds((p>0)&(p<=164)&~np.isin(p,[150,152,153]) if k<8 else p>0)
        new=(bounds(px[...,3]>249)+[x,y,x,y])/4
        print(t,f,'bounds delta',new-old,'CHECK' if max(abs(new-old))>2 else '')
        pair=np.zeros((2,480,480,4),np.uint8)
        u,z=4*(60-ox),4*(56-oy)
        dst=pair[0,z:z+4*h,u:u+4*w]
        a=p.repeat(4,0).repeat(4,1)
        dst[a>0,:3]=PAL[a[a>0]][:,::-1]
        dst[a>0,3]=255
        pair[1,z+y:z+y+len(px),u+x:u+x+px.shape[1]]=px
        tiles.append(pair)
    assert not records
    def over(dst,px):
        dst[:]=np.rint(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
    def sand(h,w):
        return np.full((h,w,3),(208,170,113),np.uint8)
    def half(img):
        h,w=img.shape[:2]
        return img.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    result=sand(1600,1440)
    for k,pair in enumerate(tiles):
        tile=sand(480,960)
        over(tile,np.hstack(pair))
        if k<8:
            i,j=divmod(k,3)
            result[i*240:(i+1)*240,j*480:(j+1)*480]=half(tile)
        else:
            y=500+100*(k-8)
            result[y:y+80,960:1440]=np.hstack([tile[184:264,u-120:u+120] for u in (240,720)])
    # 4x comparisons of both ends of the opening sequence, with dock lights.
    for i,k in enumerate((3,7)):
        y=720+440*i
        for j in range(3):
            tile=sand(480,480)
            over(tile,tiles[k][min(j,1)])
            if j:
                # HdSprites.cpp multiplies the tint delta by the mask,
                # verified zero above. Swatches identify the two team tests.
                over(tile,np.roll(tiles[8+i][1],-172,axis=0))
                tile[25:37,28:40]=(35,82,182) if j==1 else (187,40,28)
            result[y:y+440,480*j:480*(j+1)]=tile[10:450]
    K.png(PATH+'check.png',1440,1600,result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
