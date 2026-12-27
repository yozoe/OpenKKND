"""Evolved stationary oil rig. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'detention_center'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[18]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# UnitStat lookups 344,408 are empty. Slot 8 of 280 and 216
# points to sequences 0 and 12 respectively. No construction sequence.
TABLES = {312:[0],248:[1]}
if STEP=='reference':
    pic=np.full((110,264,3),169,np.uint8)
    for i,t in enumerate(TABLES):
        ox,oy,a,im=frame(t,0)
        dst=pic[7:109,2+i*132:130+i*132]
        dst[a>0]=PAL[a[a>0]]
        print(t,ox,oy,sorted(zip(*np.unique(a,return_counts=True)),key=lambda x:-x[1])[:10])
        for j,c in enumerate(str(t)+'/0'):
            v=dict(zip('012348/',[31599,11415,29671,29647,23497,31727,4688]))[c]
            for p in range(15):
                if v & (1<<(14-p)):pic[1+p//3,3+i*132+j*4+p%3]=30
    K.png(DESIGN+'original.png',1584,660,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

from common import *
from hdpack import Pack,load
from math import sin,cos,pi
import subprocess
V=Vector
CW,CH=160,128
AX,AY=82,44
PATH=OUT+'/'+NAME+'_'

def build(col):
    broken=bool(col)
    rng=np.random.default_rng(18)
    pieces={}
    # Fit the slightly oblique original projection to the four pier centres.
    def project(x,y,z):
        return ground(col*CW+16+18.2+.925*x+.586*y,12+48.4+.32*x-.539*y)+V((0,0,z*PX))
    def mat(n,c,metal=.15):
        return material(n,c,.64,metal,.46,12,.22)
    stone=mat('aggregate',(.136,.128,.124))
    rim=mat('cap',(.234,.22,.211),.3)
    plate=mat('armor',(.181,.169,.165),.42)
    steel=mat('brushed',(.14,.132,.126),.52)
    iron=mat('iron',(.068,.062,.06),.5)
    black=mat('recess',(.013,.011,.012))
    dust=mat('silt',(.171,.119,.078))
    rust=mat('rust',(.17,.061,.022))
    blue=mat('cobalt',(.013,.117,.54),.28)
    trim=mat('blue rails',(.022,.195,.68),.3)
    neon=mat('coil',(.015,.32,.81))
    bs=neon.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(.01,.28,.85,1)
    bs.inputs['Emission Strength'].default_value=.8
    group=Matrix.Identity(4)
    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((m,b),([],[]))
        start = len(verts)
        verts.extend(project(*(group @ V(p))) for p in v)
        faces.extend(tuple(start+i for i in face) for face in f)

    def loft(loops,m,b=.13):
        n = len(loops[0])
        end = n*(len(loops)-1)
        faces = [tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c = j+i,j+(i+1)%n
                faces.append((a,c,c+n,a+n))
        mesh(sum(loops,[]),faces,m,b)

    def prism(p,z,h,m,b=.13):
        loft([[(x,y,t) for x,y in p] for t in (z,z+h)],m,b)

    def box(x,y,z,w,l,h,m,b=.13):
        prism([(x+i*w/2,y+j*l/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],z,h,m,b)

    def tube(a,c,r,m,n=14,b=.09):
        a,c = V(a),V(c)
        rot = (c-a).to_track_quat('Z','Y').to_matrix()
        dirs = [rot @ V((cos(2*pi*i/n),sin(2*pi*i/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)

    def rect(x,y,z,w,d,c=.5):
        return [(x+i,y+j,z) for i,j in [(-w/2+c,-d/2),(w/2-c,-d/2),(w/2,-d/2+c),(w/2,d/2-c),(w/2-c,d/2),(-w/2+c,d/2),(-w/2,d/2-c),(-w/2,-d/2+c)]]
    def bolt(x,y,z,r=.45):
        tube((x,y,z),(x,y,z+.39),r,steel,6,.05)
    def scar(x,y,z,w,d,m):
        a=np.arange(12)*pi/6
        s=rng.uniform(.57,1.2,12)
        prism(list(zip(x+s*w*np.cos(a),y+s*d*np.sin(a))),z,.066,m,0)
    def grate(x,y,z,w,h):
        box(x,y,z,w,h,.43,steel)
        box(x,y,z+.4,w-1,h-1,.19,black)
        for i in np.arange(1.2,h-1,1.26):
            box(x,y-h/2+i,z+.58,w-1,.38,.32,plate,.06)
        for s in (-1,1):
            box(x+s*w*.26,y,z+.6,.3,h-.7,.35,iron,.04)
    def crack(points,r=.38):
        for a,b in zip(points,points[1:]):
            tube(a,b,r,black,7,0)
            r*=.91
    def impact(x,y,z,r):
        scar(x,y,z,r*1.52,r*1.36,iron)
        scar(x,y,z+.07,r*1.17,r*1.03,black)
        for i in range(13):
            a=i*pi*2/13
            u,v=x+cos(a)*r*.91,y+sin(a)*r*.91
            tube((u,v,z),(u+.45*cos(a),v+.45*sin(a),z+rng.uniform(.45,2.7)),(.8,.18),steel if i%3 else iron,5,.03)
            if i%3==0:
                crack([(u,v,z+.11),(u+cos(a)*2,v+sin(a)*2,z+.11),(u+cos(a+.25)*4,v+sin(a+.25)*4,z+.11)],.24)

    for x in (0,68):
        rng=np.random.default_rng(18+x)
        for y in (0,50):
            loft([rect(x,y,z,w,w,1.1) for z,w in [(0,14),(2,14),(7,10.6)]],stone,.22)
            box(x,y,6.6,10,10,16.7,stone,.45)
            box(x,y,22.8,10.3,10.3,.85,iron)
            loft([rect(x,y,z,w,w,1) for z,w in [(23.5,11),(25.8,11),(26.8,9.6)]],rim)
            for s in (-1,1):
                for q in (-1,1):
                    bolt(x+s*3.55,y+q*3.55,26.8)
                box(x+s*3.75,y-5,7,.42,.24,16,steel,.06)
                box(x+s*3.38,y-5.06,19,.32,.15,4,rust,.02)
                for k in range(4):
                    scar(x+rng.uniform(-4,4),y+s*4.4,26.8,.88,.35,steel)
            box(x,y-5.15,8,5,.55,4,steel)
            for j in range(3):
                box(x,y-5.47,8.6+j,4,.22,.42,black,.04)
            if broken and x==0 and y:
                impact(x,y,26.8,3.25)
            if broken and x and not y:
                for j in range(10):
                    box(x+rng.uniform(-.6,.6),-5.18,12+j*.84,rng.uniform(3,6),.52,1.1,black,.12)
                crack([(x,-5.4,16),(x+3,-5.4,19),(x+2,-5.4,22),(x+4,-5.4,23)])
    # Three wall runs, modelled in wall-local coordinates.
    for side in range(3):
        group=Matrix.Translation((0 if side!=1 else 68,50 if side==2 else 0,0)) @ Matrix.Rotation(pi/2 if side<2 else 0,4,'Z')
        length,n=(50,4) if side<2 else (68,5)
        pitch=(length-10)/n
        box(length/2,0,0,length-9,8,22,steel)
        for j in range(n):
            u=5+pitch*(j+.5)
            box(u,0,1,pitch-.1,8.5,17.5,iron,.24)
            box(u,0,18.6,pitch-.08,9,3.5,plate,.23)
            if side<2:
                v=4.32 if side else -4.32
                box(u,v,7,8,.48,7,iron)
                box(u,v*1.065,7.5,7,.26,6,black)
                for i in range(-2,3):
                    box(u+i*1.34,v*1.12,7.4,.44,.48,6.3,steel,.06)
                box(u,v*1.12,10.3,7.6,.48,.46,plate,.05)
            for s in (-1,1):
                box(u+s*(pitch/2-.94),0,22,1.62,3,2.1,iron)
                bolt(u+s*(pitch/2-.94),0,24.1)
            if broken and ((side==2 and j==2) or (side==0 and j==2)):
                for s in (-1,1):
                    tube((u+s*4,0,23),(u+s*2,-4,31+s),.65,trim)
                continue
            tube((u-4,0,23),(u+4,0,23),.75,blue)
            arc=[(u+pitch*.35*cos(a),0,23+3*sin(a)) for a in np.linspace(0,pi,9)]
            for a,b in zip(arc,arc[1:]):
                tube(a,b,.73,trim,10,0)
            tube((u-3,0,24.2),(u+3,0,24.2),.68,neon)
        if broken and side==2:
            crack([(49,4,22.2),(47,-1,22.2),(48,-4.6,22.2),(48,-4.6,18),(46,-4.6,15),(47,-4.6,12)],.63)
    group=Matrix.Identity(4)
    rng=np.random.default_rng(181)
    # Central block and stepped armour skirt.
    loft([rect(34,19,0,40,40,4),rect(34,19,24,40,40,4)],stone,.36)
    loft([rect(34,19,z,w,d,c) for z,w,d,c in [(23,41,41,5),(27,41,41,5),(32,34,34,3)]],rim,.22)
    for i in range(3):
        x=23+i*11
        box(x,11,32,10.94,16,.34,plate,.11)
        for s in (-1,1):
            for y in (4.4,17.7):
                bolt(x+4.35*s,y,32.34,.33)
            for j in range(6):
                scar(x+rng.uniform(-5,5),11+s*7.6,32.34,rng.uniform(.35,1.4),.36,steel if j else rust)
        if i:
            crack([(x-5.5,3,32.2),(x-5.5,-1.5,27),(x-5.5,-1.5,23.3)],.12)
    box(34,26.8,32,32.7,15.3,.31,plate)
    box(23,27,32.3,9,14,2.3,stone,.55)
    for x in (20,26):
        for y in (21.6,32.4):
            bolt(x,y,34.6)
    grate(34,22.5,32.32,10,5)
    grate(44,29,32.32,8,6)
    grate(45,19,32.33,5,4)
    for y in (11,27):
        box(54,y,9,.8,14,9,iron)
        box(54.35,y,10,.6,13,7,black)
        for j in range(-3,4):
            box(54.8,y+j*1.7,10,.5,.55,7,steel)
        box(55,y,13,.58,13,.52,steel)
    group=Matrix.Translation((1.8,1,0))
    for s in (-1,1):
        x=34+16*s
        loft([rect(x,-1,0,8,14),rect(x,-1,2.5,8,14),rect(x,1.9,14,7,7)],stone,.23)
        bolt(x,-6.8,4)
        box(34+9*s,-2,0,6,6,19,plate,.37)
        box(34+9*s,-2,18,6.4,6.4,3,rim,.26)
        box(34+9*s,-5.1,10,4,.55,6,steel)
        box(34+s*5.65,-7,0,2.8,12,19,blue,.27)
        box(34+s*6.45,-13,1,.56,.5,17,trim,.09)
        for j in range(9):
            box(34+s*5.6+rng.uniform(-1,1),-13.05,rng.uniform(.1,4),1,.1,.65,dust if j%2 else iron,.03)
    box(34,-7,16,14.3,12.4,5.1,blue,.62)
    box(34,-7,21,10,11.7,.52,blue)
    for i in range(12):
        scar(rng.uniform(29.4,38.6),rng.uniform(-12.7,-12.1),21.52,.72,.3,steel if i%3 else rust)
    for x in (28.3,39.7):
        for y in (-12,-2):
            bolt(x,y,21.1)
            scar(x,y,21.1,1.2,.66,iron)
    box(34,-7,0,9,4,16,black)
    for i in range(6):
        box(34,-9.1,4+i*2,8.6,.55,.6,steel)
    for x in (31,34,37):
        box(x,-9.4,3,.58,.56,13,iron)
    for i in range(3):
        box(34,-12.6+i*1.4,0,8.8,1.45,1.2+i*1.25,steel)
    group=Matrix.Identity(4)
    if broken:
        impact(33,26,33.25,4)
        impact(21,10,32.35,3.1)
        impact(42,13,32.35,1.55)
        crack([(32,12,32.5),(30,8,32.5),(33,6,32.5),(32,3,32.5),(32,1.95,32),(31,-1.58,27),(32,-1.65,23)],.55)
    for (m,b),(v,f) in pieces.items():
        obj=mesh_object(m.name,v,f,m,False)
        if b:
            mod=obj.modifiers.new('edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('preview','render'):
    sc=reset()
    short_shadows()
    build(0)
    build(1)
    mesh_object('ground',[(-10,-30,0),(50,-30,0),(50,10,0),(-10,10,0)],[(0,1,2,3)]).is_shadow_catcher=True
    preview=STEP=='preview'
    camera(sc,2*CW,CH,2 if preview else 4)
    render(sc,NAME+'_'+STEP+'.png',4 if preview else 22,transparent=True)
    sys.exit()

def bounds(mask,scale):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])/scale

def pack():
    sheet=load(PATH+'render.png',vivid=1.18,contrast=1.16,blue=1.4)
    p=Pack()
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=16
    y-=12
    rng=np.random.default_rng(18)
    def smooth(a,n):
        for _ in range(n):
            for axis in (0,1):
                a=(np.roll(a,1,axis)+2*a+np.roll(a,-1,axis))*.25
        return a
    # Follow the original apron, replacing dither by a feathered soil mask.
    terrain=np.zeros((CH,CW))
    terrain[12:114,16:144]=frame(312,0)[2]>0
    # Soil starts at the foot of the rear wall, not at the roof line.
    terrain*=np.clip((y[::4,::4]-16-.31*(x[::4,::4]-46))/7,0,1)
    grain=rng.normal(size=x.shape)
    coarse=smooth(rng.normal(size=x.shape),9)*7
    earth=smooth(smooth(terrain,14).repeat(4,0).repeat(4,1),10)
    earth=np.clip(earth*(1+.21*coarse+.08*grain),0,.99)
    soil=np.clip(np.array([44,91,145])+(grain*9+coarse*10+8*np.sin(x*.18+y*.24))[...,None],0,255)
    fade=np.clip(np.minimum.reduce([x+4,132-x,y+4,106-y])/4,0,1)
    for k,t in enumerate(TABLES):
        c=sheet[:,k*CW*4:(k+1)*CW*4]
        a=frame(t,0)[2]
        old=bounds(((a>0)&(a<14))|((a>=159)&(a<=168)),1)
        new=bounds(c[...,3]>239,4)-[16,12,16,12]
        print(t,'bounds',old,new,'delta',new-old,'WARNING' if np.max(abs(new-old))>2 else '')
        f=np.where(c[...,3]>220,1,np.clip((c[...,3].astype(float)-10)/32,0,1))
        c[...,:4]=np.rint(c[...,:4]*(fade*f)[...,None])
        alpha=earth*fade*(1-c[...,3]/255)
        c[...,:3]=np.rint(c[...,:3]+soil*alpha[...,None])
        c[...,3]=np.rint(c[...,3]+255*alpha)
        c[c[...,3]==0,4]=0
        p.add(NAME,18,t,8,0,sheet,k,0,(CW,CH),(AX,AY))
    p.save(NAME)

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,2)
    records={}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+j*36)
        px=np.frombuffer(data,np.uint8,cw*ch*5,o)
        records[v,w,h,m]=x,y,px[:cw*ch*4].reshape(ch,cw,4),px[cw*ch*4:].reshape(ch,cw,1)
    rows=[]
    for t in TABLES:
        ox,oy,a,im=frame(t,0)
        w,h,v=K.raw_hash(L,im)
        x,y,px,mask=records.pop((v,w,h,L.u(im+4)&1))
        print(t,'team pixels',np.sum(mask>128))
        bg=np.full((116,132,3),(207,169,114),np.uint8)
        old=bg.copy()
        dst=old[6:108,2:130]
        dst[a>0]=PAL[a[a>0]]
        row=[old.repeat(4,0).repeat(4,1)]
        for red in (False,True):
            img=bg.repeat(4,0).repeat(4,1)
            rgb=px[...,2::-1].astype(int)
            alpha=px[...,3:].astype(int)
            if red:
                light=(rgb@[2,3,1])[...,None]
                target=np.minimum(alpha,light*PAL[26]//(PAL[10]@[2,3,1]))
                rgb+=np.trunc((target-rgb)*mask/255).astype(int)
            xx=x+(68-ox)*4
            yy=y+(38-oy)*4
            # The last few pixels of the soil fringe extend beyond the old tile.
            l,r=max(xx,0),min(img.shape[1],xx+px.shape[1])
            dst=img[yy:yy+len(px),l:r]
            dst[:]=np.clip(rgb[:,l-xx:r-xx]+dst*(255-alpha[:,l-xx:r-xx])//255,0,255)
            row.append(img)
        rows.append(np.hstack(row))
    assert not records
    img=np.vstack(rows)
    K.png(PATH+'check.png',img.shape[1],len(img),img.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

if STEP=='pack':
    pack()
    check()
