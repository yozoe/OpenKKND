"""Sentinel Droid, a robot from the tech bunkers. Run body/gun/pack in Blender and check in Python with numpy.
The poses of the legs are in art/design/sentinel_droid/walk.json, see trace_walk.py."""
import json, math, os, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
from robot import *
from trace_walk import Sentinel

NAME, MOBD, STEP = 'sentinel_droid', 0x42, sys.argv[-1]
IDLE, WALK, GUN, SHOT = 1792, 1920, 1664, 1536
CELL, ANCHOR = (84,64), (36,34)
WALKED = json.load(open(K.R+f'art/design/{NAME}/walk.json'))
BODY, POSES = WALKED['body'], WALKED['poses']
HX, HY, HZ, _, _, _, FX, FY, LOW = BODY
RING = 23.2         # height of the bearing: the game draws the turret 10 above the origin, the ground is LOW below it

def standing(): return Sentinel.walking(BODY,[v for a,b in Sentinel.corners for v in (a*FX,b*FY,.6)]+[0])[1]

def draw(step):
    base=[(lambda:body(standing()),'idle',heading(d),(0,LOW),0) for d in range(16)]
    for f,q in enumerate(POSES):
        q=[*q[:12],0]       # the game keeps the turret at one height
        base+=[(lambda q=q:body(Sentinel.walking(BODY,q)[1]),f,heading(d),(0,LOW),0) for d in range(16)]
    guns=[(gun,'gun',heading(d),(0,0),0) for d in range(16)]
    if step=='body': sheet(f'{NAME}_w_{step}',base,CELL,ANCHOR,16,samples=14)
    if step=='gun': sheet(f'{NAME}_w_{step}',guns,CELL,ANCHOR,16,shadow=False)

def star(d):
    """Four rays, the longest along the flight."""
    a=d*math.pi/8
    def f(x,y):
        t,s=x*math.sin(a)-y*math.cos(a),x*math.cos(a)+y*math.sin(a)
        ray=lambda u,v,l,w: np.where(np.abs(u)<l,w*np.maximum(0,1-np.abs(u)/l)**.8-np.abs(v),-np.hypot(np.maximum(np.abs(u)-l,0),v))
        return np.maximum(ray(t,s,11,1.9),ray(s,t,5.6,1.7))
    return f

def pack():
    from hdpack import Pack
    p=Pack(); s=sheets(NAME+'_w_body',vivid=1.1,contrast=1.15); g=sheets(NAME+'_w_gun',vivid=1.1,contrast=1.15)
    optics(g)
    for d in range(16):
        p.add('idle',MOBD,IDLE+4*d,d,0,s,d,0,CELL,ANCHOR)
        for f in range(10): p.add('walk',MOBD,WALK+4*d,d,f,s,d,1+f,CELL,ANCHOR)
        p.add('gun',MOBD,GUN+4*d,d,0,g,d,0,CELL,ANCHOR)
    for f in range(4): p.add('shot',MOBD,SHOT,0,f,energy(star(2*f),(40,40),(20,20)),0,0,(40,40),(20,20))
    p.save(NAME)

ROOT=Path(K.R)
DESIGN=ROOT/'art/design'/NAME
OUT=ROOT/'art/prototype/out'
OLD=OUT/'queue'/f'{NAME}-v1.hds'
NEW=ROOT/'bin/HD'/f'{NAME}.hds'
DIRS=[0,4,8,6,12] if STEP=='block' else [0,12,8,6,4]
GREY=(.19,.18,.17)

def block_body():
    p=Part()
    p.lathe([(HZ-4,7),(HZ-2,11),(HZ,11),(HZ+.3,8),(HZ+4,8),(RING,4)],GREY,20)
    for h,k,f in standing():
        p.rod((0,0,HZ),h,2,GREY)
        p.ball(h,2.5,GREY,12)
        p.rod(h,k,1.65,GREY)
        p.ball(k,2.45,GREY,12)
        p.rod(k,f,[(0,2.1),(.6,1.9),(1,.64)],GREY)
    finish(p,'block')

def block_gun():
    p=Part()
    p.rod((0,-4,4),(0,15,4),[(0,2),(.28,4.6),(.65,5),(.9,3.6),(1,1)],GREY,12)
    p.rod((0,-3,4),(0,-20,4),[(0,3.3),(1,1)],GREY)
    finish(p,'laser')

def preview(block):
    a,b=(block_body,block_gun) if block else (lambda:body(standing()),gun)
    builds=[(fn,key,heading(d),(0,y),0) for fn,key,y in [(a,'b',LOW),(b,'g',0)] for d in DIRS]
    name=NAME+'_'+STEP
    sheet(name,builds,CELL,ANCHOR,5,samples=8,shadow=False)
    np.save(OUT/name,sheets(name,vivid=1.1,contrast=1.15))



def save(name,pic,size=None):
    path=OUT/f'{NAME}_{name}.png'
    K.png(path,pic.shape[1],pic.shape[0],pic.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',*(['-Z',str(size)] if size else []),str(path),'--out',str(DESIGN/(name+'.jpg'))],capture_output=True,check=True)

def index(path):
    data=path.read_bytes()
    rows=[struct.unpack_from('<4I4iI',data,20+36*i) for i in range(struct.unpack_from('<I',data,12)[0])]
    return data,{r[:4]:r[4:] for r in rows}

def overlay(dst,src,x,y):
    h,w=src.shape[:2]
    i,j=max(0,-y),max(0,-x)
    a=src[i:min(h,len(dst)-y),j:min(w,dst.shape[1]-x)]
    t=dst[y+i:y+i+len(a),x+j:x+j+a.shape[1]]
    t[:]=np.minimum(255,a[...,:3]+t*(1-a[...,3:4]/255))

def tile(d,f=None,pack=None,bg=(204,173,122),plasma=False,width=64,height=56):
    pic=np.empty((4*height,4*width,3),np.uint8)
    pic[:]=bg
    cx,cy=(2*width,2*height+16) if plasma else (2*width-16,2*height+4)
    base=L.tab('MOBD')[0x24 if plasma else MOBD]
    tables=(1048,920) if plasma else (IDLE if f is None else WALK,GUN)
    tx=ty=0
    for i,t in enumerate(tables):
        frame=L.u(L.u(base+t+d*4)+4+(0 if i or f is None else 4*f))
        ox,oy=struct.unpack_from('<ii',L.d,frame)
        x,y=round(cx+4*(tx-ox)),round(cy+4*(ty-oy))
        image=L.u(frame+12)
        if not i: tx,ty=np.array(struct.unpack_from('<ii',L.d,L.u(frame+24)+4))/256
        if isinstance(pack,np.ndarray):
            a=np.split(np.split(pack,2)[i],5,axis=1)[DIRS.index(d)]
            x,y=cx-144,cy-136-40*i
            a=a[:,:,[2,1,0,3]]
        elif pack:
            data,idx=pack
            w,h,v=K.raw_hash(L,image)
            dx,dy,w,h,o=idx[v,w,h,L.u(image+4)&1]
            x+=dx; y+=dy
            a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)[:,:,[2,1,0,3]]
        else:
            w,h,buf,_,_=L.sprite(image)
            b=np.frombuffer(buf,np.uint8).reshape(h,w)
            a=np.dstack((PAL[b]*(b[...,None]>0),(b>0)*255)).repeat(4,0).repeat(4,1)
        overlay(pic,a,x,y)
    return pic

def grid(rows): return np.vstack([np.hstack(row) for row in rows])
def init():
    global L,PAL
    L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)

if STEP=='outline':
    DIRS=[0,4,8,6,12]
    init()
    a=np.load(OUT/f'{NAME}_block.npy')
    def pair(d):
        orig=tile(d)
        model=tile(d,pack=a,bg=(0,0,0))
        return np.where((model.max(-1)>0)[...,None],.45*orig+.55*model,orig)
    save('outline',grid([[tile(d) for d in DIRS],[pair(d) for d in DIRS],[tile(d,pack=a) for d in DIRS]]))

def read_rgb(path,*opts):
    bmp=OUT/f'{NAME}_ref.bmp'
    subprocess.run(['sips',*opts,'-s','format','bmp',str(path),'--out',str(bmp)],check=True,capture_output=True)
    buf=bmp.read_bytes()
    w,h,_,b=struct.unpack_from('<iiHH',buf,18)
    n=b//8
    rgb=np.frombuffer(buf,np.uint8,offset=struct.unpack_from('<I',buf,10)[0],count=abs(h)*((w*n+3)//4*4)).reshape(abs(h),-1)[:,:w*n].reshape(abs(h),w,n)[...,:3][...,::-1]
    return rgb[::-1] if h>0 else rgb

def compare(pack,name,zoom):
    tank=index(ROOT/'bin/HD/plasma_tank.hds')
    old=index(OLD)
    ref=read_rgb(DESIGN/'gameview.png','-z',str(112*zoom*4),str(168*zoom*4))
    def big(a): return a.repeat(zoom,0).repeat(zoom,1)
    def model(d): return tile(d,pack=pack)
    top=np.hstack([ref,big(grid([[model(12),model(6)],[model(8),model(0)]]))])
    bottom=grid([[tile(d,pack=tank,plasma=True,width=80,height=76),tile(d,pack=old,width=80,height=76),tile(d,pack=pack,width=80,height=76)] for d in (4,6)])
    if isinstance(pack,np.ndarray):
        save(name,top)
        save(name+'_pair',bottom)
        return
    rows=[]
    for level,x,y in [('mute_12',700,1560),('surv_25',1800,1100)]:
        bg=read_rgb(ROOT/f'art/design/maps/{level}/map.jpg','-c','336','1024','--cropOffset',str(y),str(x)).repeat(2,0).repeat(2,1)
        rows.append(grid([[tile(2*j,pack=p,bg=bg[224*i:224*i+224,256*j:256*j+256]) for j in range(8)] for i,p in enumerate([None,old,pack])]))
    siblings=grid([[tile(d,pack=tank,plasma=True,width=80,height=84),tile(d,pack=pack,width=80,height=84)] for d in (0,4,6,8)])
    other=grid([[tile(2*j,pack=p,width=64,height=56,bg=bg) for j in range(8)]
                for bg in ((158,98,63),(75,72,63)) for p in (None,old,pack)])
    save(name,np.vstack([top,np.hstack([np.vstack(rows),siblings,other])]))
    save('siblings',bottom)

# Colours in linear light. Keep the chips in the part's own coordinates.
COBALT=np.array((.001,.036,.187))
STEEL=np.array((.175,.16,.147))
LIGHT=np.array((.228,.219,.203))
SEAL=np.array((.028,.023,.019))
OXIDE=np.array((.118,.046,.018))

def enamel(seed,shade=1,scars=()):
    def colour(v):
        n=noise(v,1.55,seed)
        grain=noise(v,.52,seed+1)
        base=COBALT*shade*(.29+1.2*n+.9*(grain-.5))[:,None]
        patina=np.clip((noise(v,3,seed+17)-.51)*.24,0,.08)[:,None]
        base=base*(1-patina)+dust*patina
        for loc,r in scars:
            dist=np.linalg.norm((v-loc)/r,axis=1)+.76*(grain-.5)+.55*(n-.5)
            k=(dist<1)[:,None]
            # Runoff follows gravity on vertical panels, in part coordinates.
            x,y,z=((v-loc)/r).T
            drip=(np.hypot(x,y)<.28+.38*grain)&(z<-.54)&(z>-2.45+n)
            base[drip]=OXIDE*(.6+grain[drip,None])
            c=np.where((dist>.83)[:,None],bare,STEEL*(.58+.65*grain[:,None]))
            base=base*(1-k)+c*k
        return base
    return colour

def joint(i,hip):
    p=Part()
    lost=i==2 and not hip
    c=enamel(30+i+10*hip,[1.14,.89,1.22,1][i],
             [((1.84,1.9,1.34),(1.44,1.3,1.6))] if i==0 or i==3 and hip else [])
    # Cross-pin, exposed cheek and a two-bolt cover. The upper arm's
    # local Y points up, the shin's negative Z points up.
    p.rod((-2.55,0,0),(2.55,0,0),[(0,1.48),(.1,2.06),(.9,2.06),(1,1.48)],SEAL,12)
    for side in (-1,1):
        p.rod((side*2.39,0,0),(side*2.68,0,0),1.18,iron,10)
        p.bolt((side*2.68,0,0),(side,0,0),.65,OXIDE if lost else bare)
    if not lost:
        cover=Part()
        cover.box((-2.11,-2.23,-1.32),(2.11,2.23,2.32),c,.61)
        for x in (-1.18,1.18):
            cover.bolt((x,.55 if hip else -.88,2.32),r=.55,c=LIGHT)
        p.put(cover,turn=((1,0,0),(0,0,1),(0,-1,0)) if hip else ((1,0,0),(0,-1,0),(0,0,-1)))
    if lost:
        for a in np.arange(0,6.2,math.pi/4):
            p.rod((1.45*math.cos(a),1.45*math.sin(a),-1.94),
                  (2.47*math.cos(a),2.47*math.sin(a),.76),.39,STEEL,6)
        p.lathe([(-2.48,1.14),(-2.19,1.55)],OXIDE,8)
    if i==3 and not hip:
        for sign in (-1,1):
            strip=Part()
            strip.lathe([(-.23,2.67),(.21,2.69)],SEAL if sign==1 else iron,20,flat=(1,.97))
            t=1.17*sign
            p.put(strip,turn=((math.cos(t),0,-math.sin(t)),(0,1,0),(math.sin(t),0,math.cos(t))))
    return p

def upper(i):
    p=Part()
    p.lathe([(1.45,1.57),(2.25,1.91),(2.86,1.73),(5.26,1.73),(5.7,1.94),(6.56,1.48)],metal(i+3,LIGHT),12,2.5)
    for z in (1.84,5.47):
        p.lathe([(z,1.92),(z+.57,1.96)],iron,12)
    return p

def lower(i):
    p=Part()
    # Parallel cheek plates around the exposed ram; +Y faces away from the body.
    p.rod((0,.28,1.34),(0,.61,10.8),[(0,1.43),(.43,1.23),(.49,1.12),(.5,.76),(1,.76)],SEAL)
    p.rod((0,1,1.83),(0,1.28,6.33),[(0,1.04),(.85,.93),(1,1.02)],metal(i+5,LIGHT),12)
    p.rod((0,1.28,6.25),(0,1.08,10.52),.59,STEEL,12)
    for a in (-1,1):
        p.lathe([(2, .47,a*1.34,.22),(3,.76,a*1.74,.65),(4.5,.76,a*1.65,.75),
                 (9.6,.58,a*1.13,.77),(10.6,.56,a*.89,.51)],
                 metal(i+12+a,LIGHT*1.12,rust=.74),8,5,flat=(.96,2.1))
        p.bolt((a*1.68,1.92,3.76),(0,1,0),.4,iron)
    if i==3:
        p.lathe([(7.64,2.02,0,.56),(8.54,1.96,0,.58)],metal(54,iron,rust=.61),10,4,flat=(1,.8))
    def toe(v):
        n=noise(v,1.1,i+34)
        mix=np.clip((v[:,2]+2.8*(n-.5)-10.7)*.45,0,.92)[:,None]
        return metal(16+i,LIGHT)(v)*(1-mix)+(.46+.49*n[:,None])*dust*mix
    p.lathe([(9.55,1.68,0,.77),(10,1.88,0,.76),(13.7,.96,0,.14),(14.45,.6,0,0)],toe,8,4,flat=(1,.87))
    return p

def crisp():
    import bpy
    bpy.context.scene.render.filter_size=.93

def body(joints):
    crisp()
    p=Part()
    p.lathe([(HZ-4.2,5.8),(HZ-2.6,9.55),(HZ-2,10)],metal(65,SEAL),20)
    p.lathe([(HZ-2,9.6),(HZ-1.6,10),(HZ+1.86,10),(HZ+2.45,8.4)],
            enamel(22,1.1,[((1,-10,HZ+1),(2.25,1,1.3)),((9.68,-2,HZ+1.4),(1.2,1.55,1.21)),((-9,4,HZ+1),(1.4,1.8,1.25))]),96)
    for z in (HZ-2.34,HZ+1.65):
        p.lathe([(z,9.55),(z+.12,10.48),(z+.65,10.48),(z+.81,9.78),(z+.83,8)],metal(78,STEEL),40)
    p.lathe([(HZ+2.36,9.98),(HZ+3.66,5.1)],SEAL,36)
    p.lathe([(HZ+3.52,5.3),(RING,4.7)],iron,32)
    # Six sloped deck bays. One is open to the cooling ribs.
    for j in range(6):
        centre=j*math.pi/3
        if j==5:
            for a in np.linspace(centre-.36,centre+.36,5):
                u=np.array([math.cos(a),math.sin(a),0])
                p.rod(u*5.4+(0,0,HZ+3.55),u*9.63+(0,0,HZ+2.51),.38,iron,6)
            continue
        angles=centre+np.linspace(-.482,.482,29)
        rise=[.25,.03,.46,.18,.38,0][j]
        radii=np.array([9.98,9.98,9.72,*np.linspace(9.61,5.52,17),5.32,5.32])[:,None]
        z=HZ+2.73+rise+.29*(10-radii)
        z[[0,-1],0]=HZ+np.array([2.33,3.5])
        z[1]-=.18
        x,y=radii*np.cos(angles),radii*np.sin(angles)
        deck=np.stack((x,y,z+np.zeros_like(x)),axis=-1)
        c=enamel(101+j,[.67,1.55,.98,.55,1.19,0][j],
                 [((9.3,1,HZ+3),(1.86,2.31,1.3)),((-8.65,-3,HZ+3),(1.69,1.65,1.1))])
        p.grid(deck,deck.shape[:2],c)
        for edge in deck[:,[0,-1]].transpose(1,0,2):
            p.grid(np.stack((edge,edge-(0,0,.8))), (2,len(edge)),bare)
        a=centre+.31
        p.bolt((8.96*math.cos(a),8.96*math.sin(a),HZ+3.04+rise),r=.49,c=iron)
    for i,(h,k,f) in enumerate(joints):
        h,k,f=map(np.array,(h,k,f))
        u=h*(1,1,0)/np.linalg.norm(h[:2])
        p.rod(h-u*5,h,[(0,2.6),(.57,2.63),(.68,2.1),(1,2.12)],metal(15+i,STEEL),12)
        side=np.cross((0,0,1),k-h)
        top,shin=limb(h,k,side),limb(k,f,side)
        p.put(joint(i,True),h,top)
        p.put(upper(i),h,top)
        p.put(joint(i,False),k,shin)
        p.put(lower(i),k,shin)
    finish(p,'body',.68,.12).data.set_sharp_from_angle(angle=.42)

def gun():
    crisp()
    m=Part()
    light=Part()
    z=4.2
    m.lathe([(-.22,4.56),(.42,4.86),(1.1,4.63)],metal(81,iron),24,centre=(0,.42))
    # Loft the housing in longitudinal strips, leaving a raised spine.
    rows=[(-3.8,2),(-1,3.55),(2,4.6),(5,5.16),(9,5.01),(12.6,4.22),(14.55,2.48),(15.2,.035)]
    colour=enamel(73,1.12,[((2.52,12.6,6.72),(2.78,3.1,1.86)),((-3.7,10,6.82),(1.52,2.6,1.74)),((-3.8,.2,5),(1.2,1.64,1.18))])
    for i in range(14):
        a,b=np.array([i-.5,i+.5])*math.pi/7
        strip=[]
        for y,r in dense(rows,.16):
            w=np.linspace(a,b,16)
            strip.append(np.stack([r*np.sin(w),np.full_like(w,y),z+.79*r*np.cos(w)],1))
        shade=[1.29,.58,1.24,.64,.72,.8,.73,.7,.73,.76,.83,1,.86,1][i]
        m.grid(strip,(len(strip),16),lambda v:colour(v)*shade)
    for sign in (-1,1):
        for (y,r),(yy,rr) in zip(rows[1:5],rows[2:6]):
            m.rod((sign*.223*r,y,z+.77*r),(sign*.223*rr,yy,z+.77*rr),.125,bare,6)
    h=Part()
    h.box((-2.93,-2.91,-.77),(2.93,2.91,.22),SEAL,.46)
    h.box((-2.62,-2.62,.15),(2.62,2.62,1.08),metal(22,LIGHT,rust=.66),.59)
    for a in (-1,1):
        for b in (-1,1): h.bolt((a*1.94,b*1.94,1.1),r=.5,c=iron)
    m.put(h,(0,9.42,8.06),((1,0,0),(0,.987,.16),(0,-.16,.987)))
    m.box((3.84,3.1,3.61),(5.35,8.58,7.13),metal(31,iron,rust=.62),.31)
    for y in (3.6,8.12):
        for v in (4.14,6.06): m.bolt((5.23,y,v),(1,0,0),.37,STEEL)
    for y in (3.22,8.46):
        m.rod((4.06,y,7.04),(5.24,y,7.04),.2,STEEL,6)
    m.rod((5.17,3.24,7.01),(5.17,8.46,7.01),.2,STEEL,6)
    cable=[(3.61,1.84,4.55),(5.75,1.23,4.84),(5.76,-1.2,4.35),(4.6,-3.63,4.1),(2.5,-4.21,4)]
    for j,(a,b) in enumerate(zip(cable,cable[1:])):
        m.rod(a,b,.68 if j==0 else .49,iron if j==0 else SEAL,10)
        m.ball(b,.59,bare,10)
    # Heat sink with radial fins. Lowest fin clears the upper hull ring.
    def axial(y1,y2,r,c):
        m.rod((0,y1,z),(0,y2,z),r,c,20)
    axial(-1.56,-6.94,2.64,SEAL)
    axial(-1.74,-2.73,3.42,STEEL)
    for a in np.arange(12)*math.pi/6:
        x,t=2.8*math.cos(a),z+2.8*math.sin(a)
        m.rod((x,-2.56,t),(x,-6.68,t),.47,metal(17,STEEL),6)
    axial(-6.65,-19.91,[(0,2.39),(1,1.14)],metal(58,LIGHT))
    for y,r in ((-6.83,2.71),(-8.45,2.51)):
        axial(y,y-1.23,[(0,r-.29),(.2,r),(.79,r),(1,r-.28)],(.29,.218,.139))
    axial(-18.71,-19.63,[(0,1.16),(.22,1.39),(.58,1.39),(1,1.06)],iron)
    light.rod((0,-19.6,z),(0,-20.12,z),1.23,(.003,.28,.49))
    axial(-20.1,-20.38,[(0,1.16),(1,.94)],bare)
    light.ball((0,-20.4,z),(.67,.64,.67),(.012,.55,.83),20)
    light.ball((0,-20.72,z+.07),(.38,.33,.38),(.15,.86,1.),16)
    m.box((-1.12,-.04,6.71),(1.12,3.08,8.24),iron,.27)
    light.box((-.76,.27,8.16),(.76,2.74,8.28),(.003,.36,.69),.12)
    light.box((-.46,.62,8.28),(.38,1.85,8.32),(.046,.63,.91),.08)
    finish(m,'housing',.68,.12).data.set_sharp_from_angle(angle=.40)
    nodes=finish(light,'glass',.78,0).data.materials[0].node_tree
    b=nodes.nodes.new('ShaderNodeEmission')
    nodes.links.new(next(n for n in nodes.nodes if n.type=='ATTRIBUTE').outputs['Color'],b.inputs['Color'])
    nodes.links.new(b.outputs[0],next(n for n in nodes.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])

def optics(g):
    for cell in np.split(g,g.shape[1]//(CELL[0]*4),axis=1):
        b,v,r,a=cell[...,:4].astype(float).transpose(2,0,1)
        lit=(v>97)&(v-r>48)&(v>.65*b)&(b-r>52)
        halo=lit.astype(float)
        for _ in range(4):
            for axis in (0,1):
                halo=(np.roll(halo,2,axis)+np.roll(halo,-2,axis)+2*halo)*.25
        rgb=np.minimum(255,cell[...,:3]+halo[...,None]*[38,25,0])
        cell[...,:3]=rgb
        cell[...,3]=np.maximum(a,rgb.max(-1))
        cell[...,4][(v>b*.63)|(b-r<21)|lit|(halo>.06)]=0

if STEP in ('block','preview'): preview(STEP=='block')
if STEP.startswith('round'):
    init()
    data=np.load(OUT/f'{NAME}_preview.npy')
    optics(data[len(data)//2:])
    compare(data,STEP,3)
if STEP in ('body','gun'): draw(STEP)
if STEP=='pack': pack()

def verify(pack):
    old=index(OLD)
    assert NEW.stat().st_size<=OLD.stat().st_size*1.5
    assert old[1].keys()==pack[1].keys()
    assert not missing(NAME,MOBD,[IDLE,WALK,GUN,SHOT])
    base=L.tab('MOBD')[MOBD]
    for d in range(16):
        errs=[]
        for t,n in ((IDLE,1),(WALK,10),(GUN,1),(SHOT,4)):
            q=L.u(base+t+4*d)+4
            assert q+n*4 not in L.ptr
            for f in range(n):
                assert q+4*f in L.ptr
                frame=L.u(q+4*f)
                img=L.u(frame+12)
                w,h,v=K.raw_hash(L,img)
                key=(v,w,h,L.u(img+4)&1)
                x,y,w,h,o=pack[1][key]
                if t in (IDLE,WALK):
                    at=np.array(struct.unpack_from('<ii',L.d,L.u(frame+24)+4))/256
                    errs.append(np.linalg.norm(at-[0,LOW-RING*math.cos(math.radians(50))]))
                elif t==SHOT:
                    a,b,c,e,j=old[1][key]
                    assert (a,b,c,e)==(x,y,w,h)
                    assert pack[0][o:o+w*h*5]==old[0][j:j+w*h*5]
                else:
                    px=np.frombuffer(pack[0],np.uint8,w*h*5,o)
                    b,g,r,alpha=px[:4*w*h].reshape(-1,4).astype(int).T
                    cyan=(g>97)&(g-r>48)&(g>.65*b)&(b-r>52)
                    assert cyan.sum()>6 and not px[4*w*h:][cyan].any()
        print('direction',d,'max bearing error %.3f'%max(errs))
        assert max(errs)<1
    print('shots identical, bytes',NEW.stat().st_size)

if STEP=='check':
    init()
    new=index(NEW)
    verify(new)
    cases=[(d,None) for d in range(16)]+[(d,f) for d in (4,8) for f in range(10)]
    save('check',grid([[tile(d,f,p,width=68,height=60) for d,f in cases[i:i+4] for p in (None,new)] for i in range(0,36,4)]),1600)
    save('walk',grid([[tile(d,f,p,width=68,height=60) for f in range(10)] for d in (4,8) for p in (None,new)]))
    save('step',grid([[tile(d+i,2,new,width=68,height=60) for i in range(4)] for d in range(0,16,4)]).repeat(2,0).repeat(2,1))
    compare(new,'wasteland',4)

if STEP=='all':
    draw('gun')
    draw('body')
    pack()

if STEP=='grounds':
    init()
    old,new=index(OLD),index(NEW)
    rows=[]
    # Same map samples as ground_check.py, with each turret placed from its real attachment.
    for level,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500),('mlti_18',2700,2900)]:
        bg=read_rgb(ROOT/f'art/design/maps/{level}/map.jpg','-c','112','512','--cropOffset',str(y),str(x)).repeat(2,0).repeat(2,1)
        rows.append([tile(d,pack=p,bg=bg[:,j*256:(j+1)*256]) for p in (old,new) for j,d in enumerate((4,6,8,12))])
    save('grounds',grid(rows))

if STEP=='review':
    init()
    new=index(NEW)
    prior=index(OUT/f'{NAME}_prior.hds')
    assert new[1].keys()==prior[1].keys()
    save('before_after',np.hstack([read_rgb(path,'-Z','1050') for path in
          (OUT/f'{NAME}_prior.jpg',DESIGN/'check.jpg')]))
    base=L.tab('MOBD')[MOBD]
    tips=[]
    for d in range(16):
        for t,n in ((GUN,1),(SHOT,4)):
            for f in range(n):
                frame=L.u(L.u(base+t+4*d)+4+4*f)
                img=L.u(frame+12)
                w,h,v=K.raw_hash(L,img)
                key=(v,w,h,L.u(img+4)&1)
                x,y,w,h,o=new[1][key]
                if t==SHOT:
                    *dims,j=prior[1][key]
                    assert dims==[x,y,w,h] and new[0][o:o+w*h*5]==prior[0][j:j+w*h*5]
                    continue
                ox,oy=struct.unpack_from('<ii',L.d,frame)
                yy,xx=np.indices((h,w))
                px=np.frombuffer(new[0],np.uint8,w*h*5,o)
                b,g,r,a=px[:4*w*h].reshape(h,w,4).astype(int).transpose(2,0,1)
                far=np.hypot(xx+x-4*ox,yy+y-4*oy+11)>43
                lens=far&(g>97)&(g-r>48)&(g>.65*b)&(b-r>52)
                assert lens.any() and not px[4*w*h:].reshape(h,w)[lens].any()
                y0,x0=np.rint(np.argwhere(lens).mean(0)).astype(int)
                tile_tip=np.full((26,26,3),(204,173,122),np.uint8)
                overlay(tile_tip,np.stack([r,g,b,a],2),13-x0,13-y0)
                tips.append(tile_tip)
    save('lenses',grid([tips[:8],tips[8:]]).repeat(6,0).repeat(6,1))
