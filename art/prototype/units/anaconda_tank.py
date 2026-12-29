"""Anaconda Tank. Run reference/check in Python with numpy and preview/hull/gun/pack in Blender."""
import sys, os, struct
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'anaconda_tank'
DESIGN = Path(K.R)/'art/design'/NAME
PACK = Path(K.R)/'bin/HD'/f'{NAME}.hds'
STEP = sys.argv[-1]
MOBD = 77
IDLE, MOVE, GUN = 1088, 1216, 960
ROWS = [(IDLE,0), (MOVE,0), (MOVE,1), (GUN,0)]

def reference():
    l = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base = l.tab('MOBD')[MOBD]
    def frame(t,d,f):
        a = l.u(base+t+d*4)
        assert a+4+4*f in l.ptr
        p = l.u(a+4+4*f)
        return (*struct.unpack_from('<ii',l.d,p), l.u(p+12))
    canvas = np.full((8*60,8*68,3),95,np.uint8)
    for r,(t,f) in enumerate(ROWS):
        for d in range(16):
            ox,oy,i = frame(t,d,f)
            w,h,data,_,_ = l.sprite(i)
            a = np.frombuffer(data,np.uint8).reshape(h,w)
            x,y = d%8*68+34-ox,(r*2+d//8)*60+(26 if t!=GUN else 28)-oy
            if t==GUN: y+=3
            c = canvas[y:y+h,x:x+w]
            c[a>0] = pal[a[a>0]]
    K.png(str(DESIGN/'original.png'),2176,1920,canvas.repeat(4,0).repeat(4,1).tobytes())

if STEP=='reference':
    reference()
    sys.exit()

if STEP != 'check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

# Sheet landmarks in game pixels. The bearing sits six pixels aft of the origin.
blue=(.010,.071,.28)
edge=(.021,.116,.41)
navy=(.009,.039,.14)
black=(.015,.014,.014)
iron=(.105,.096,.09)
steel=(.22,.20,.19)
gunmetal=(.155,.15,.145)
rust=(.205,.068,.023)
dust=(.218,.151,.093)
oil=(.024,.019,.016)
chip=(.074,.071,.066)
cyan=(.06,.68,1.)

def plate(m,x,y,w,h,z,top,c,cut=1,slope=0):
    v=[]
    for a,b,t in [(w/2,h/2,z),(w/2-slope,h/2-slope,top)]:
        k=min(cut,a*.8,b*.8)
        v.extend((x+i,y+j,t) for i,j in [(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),
                                         (a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)])
    m.add(v,grid_faces(2,8),c)

def pin(m,x,y,z,r=.29,c=steel):
    m.tube([(x,y,z-.1),(x,y,z+.14)],r,c,8)

def finish(m,name,bevel):
    rough=.59 if name in ('cannon','armor') else .72
    m.out(name,Matrix.Scale(PX,4),rough,.22,False,bevel*PX)

def fleck(m,center,u,v,color,seed):
    """Jagged patch on a panel, with half axes u and v in model space."""
    rng=np.random.default_rng(seed)
    a=np.arange(14)*math.pi/7
    r=rng.uniform(.48,1.18,(14,1))
    points=center+r*(np.outer(np.cos(a),u)+np.outer(np.sin(a),v))
    m.add(points,[tuple(range(14))],color)

def hull_wear(m):
    for s in (-1,1):
        # Abrasion on the outer edges of the blue side covers and around bolts.
        for i,y in enumerate((-8,0,8)):
            k=10+i+3*s
            fleck(m,(s*11.82,y+.5*s,12.48),(.36,0,0),(0,1.6,0),chip,k)
            fleck(m,(s*11.64,y+.8*s,12.5),(.21,0,0),(0,.78,0),steel,k+12)
            fleck(m,(s*11,y-2.2*s,12.48),(.58,0,0),(0,.53,0),rust,k+16)
            fleck(m,(s*10,y+2.68,12.48),(1.24,0,0),(0,.32,0),chip,k+20)
        # Sloping nose, along the seam between the top and chamfer.
        for i,(y,x,z,slope) in enumerate([(-18.5,7,10.1,.36),(-13.5,8.5,11.8,.32)]):
            fleck(m,(s*(x-.39),y, z+.035),(.42,0,0),(.2*s,1.34,1.34*slope),chip,40+i+s)
        fleck(m,(s*5,19,16.58),(.77,0,0),(0,.66,0),rust,50+s)
        fleck(m,(s*3.3,14.18,16.58),(1.52,0,0),(0,.37,0),chip,54+s)
        # Oil weeping below the rear grille and beside the engine cover.
        fleck(m,(s*7.5,17+s,16.03),(.89,0,0),(0,1.6,0),oil,61+s)
        fleck(m,(s*4.52,23.03,9+s),(.68,0,0),(0,0,-1.72),oil,66+s)
        fleck(m,(s*6.5,23.03,5.2),(1.24,0,0),(0,0,-.65),dust,70+s)

PROW=[(-24,8),(-21,9.2),(-16,11),(-11,12.6),(-5,13.3),(1,13.5)]      # height of the front deck along the hull

def deck(y): return float(np.interp(y,*zip(*PROW)))

def strip(m,stations,lift,c,inset=.22):
    """A plate that lies on the sloping front deck: (y, left, right) at its corners."""
    ys=sorted({q[0] for q in stations}|{y for y,_ in PROW if stations[0][0]<y<stations[-1][0]})
    v=[]
    for i,y in enumerate(ys):
        a,b=(np.interp(y,[q[0] for q in stations],[q[k] for q in stations]) for k in (1,2))
        z,e=deck(y),inset*((i==0)-(i==len(ys)-1))      # the upper edge is cut back all round
        v.extend([(a,y,z-.6),(a+inset,y+e,z+lift),(b-inset,y+e,z+lift),(b,y,z-.6)])
    m.add(v,grid_faces(len(ys),4),c)

def front_deck(m,wear):
    """The front deck as on the sheet: armour in separate plates, a hatch, louvres and the grilles in the nose."""
    lit,mid=tuple(1.22*q for q in blue),tuple(.86*q for q in blue)
    strip(m,[(-18.9,-4.4,4.4),(-15,-5.1,5.1),(-1,-5.3,5.3)],.06,black,.02)      # dark joints between the plates
    strip(m,[(-18.5,-3.5,3.5),(-12.4,-4.3,4.3)],.5,lit)
    strip(m,[(-11.9,-4.35,4.35),(-2.4,-4.5,4.5)],.42,mid)
    for s in (-1,1):
        def side(stations,lift,c): strip(m,[(y,*sorted((s*a,s*b))) for y,a,b in stations],lift,c)
        side([(-19.7,4.75,5.9),(-15.7,5.35,7.9),(-12.6,5.45,8.6)],.62,blue)
        side([(-12.1,5.5,8.65),(-3.2,5.6,8.8)],.78,lit)
        # louvres in the side plates
        side([(-9.6,6.1,8.2),(-5.6,6.1,8.2)],.86,black)
        for y in (-9.2,-8.2,-7.2,-6.2): side([(y,6.15,8.15),(y+.42,6.15,8.15)],1.16,navy)
        # grilles in the nose
        side([(-22.9,.55,3.7),(-20.2,.55,4.5)],.2,black)
        for y in (-22.5,-21.7,-20.9): side([(y,.7,3.7),(y+.3,.7,3.9)],.42,iron)
        for x,y,h in [(5.75,-17.4,.62),(7.6,-13.3,.62),(6.1,-11.5,.78),(8.2,-11.5,.78),(6.1,-3.9,.78),(8.2,-3.9,.78),(2.8,-17.7,.5),(3.6,-13.2,.5)]:
            pin(m,s*x,y,deck(y)+h,.27,navy)
        # towing eye
        m.tube([(s*4.9,-23.1,8),(s*4.9,-24.3,8.3),(s*4.9,-24.3,7.2),(s*4.9,-23.1,6.9)],.34,iron,8)
        for i,(x,y,u,v,h,c) in enumerate([(8.5,-10.6,.2,1.2,.83,chip),(5.8,-5.2,.2,.8,.83,rust),(7.4,-14.8,.24,.9,.67,chip),(3.2,-14.6,.26,1,.55,chip),(3.9,-3.1,.7,.24,.47,rust),(1.9,-18.1,.9,.2,.55,steel)]):
            t=(deck(y+.1)-deck(y-.1))/.2
            fleck(wear,(s*x,y+.5*s,deck(y+.5*s)+h),(u,0,0),(0,v,v*t),c,160+7*i+s)
    # hatch of the driver
    y=-7.6; z=deck(y)
    t=(deck(y+1)-deck(y-1))/2
    ring=lambda r,h: [(r*math.cos(a),y+r*math.sin(a),z+h+t*r*math.sin(a)) for a in np.arange(24)*math.pi/12]
    for r0,h0,r1,h1,c in ((3.1,.2,2.95,.8,black),(2.75,.6,2.55,1.15,iron),(2.2,1,1.95,1.38,lit)):
        m.add(ring(r0,h0)+ring(r1,h1),grid_faces(2,24),c)
    m.box((-1.1,y-.25,z+1.3),(1.1,y+.25,z+1.75),steel)
    for k in range(6): a=k*math.pi/3+.5; pin(m,2.62*math.cos(a),y+2.62*math.sin(a),z+.95+t*2.6*math.sin(a),.2,steel)

def hull(frame):
    m,lugs,wear=Mesh(),Mesh(),Mesh()
    hull_wear(wear)
    m_deck=Mesh()
    front_deck(m_deck,wear)
    body_marks=len(wear.v)
    plate(m,0,1,27,40,2,8,black,5)
    plate(m,0,.5,24,44,4,10,navy,5)
    # Sloping prow traced from the plan and side elevations.
    for start,end in [(0,3),(3,4),(4,5)]:
        v=[]
        for y,w,z in [(-24,6,8),(-21,9,9.2),(-16,11,11),(-11,12,12.6),
                      (-5,12,13.3),(1,11,13.5)][start:end+1]:
            v.extend((x,y,h) for x,h in [(-w,5),(-w,z-2),(-w+3,z),(w-3,z),(w,z-2),(w,5)])
        m.add(v,grid_faces(end-start+1,6),blue)
    m.f+=[tuple(i+m.n for i in q) for q in m_deck.f]; m.v+=m_deck.v; m.c+=m_deck.c; m.n+=m_deck.n
    running=Mesh()
    for s in (-1,1):
        x=s*2.6
        m.box((x-2,-24.12,5.5),(x+2,-23.9,7.65),black)
        for z in (6,6.7,7.4):
            m.box((x-1.8,-24.2,z),(x+1.8,-24,z+.14),iron)
        # Track belt around two sprockets, offset half a shoe per phase.
        x=15.5*s
        plate(running,x,2,8,22,.45,8.6,iron)
        for y in (-8,12):
            running.tube([(x-4,y,4.5),(x+4,y,4.5)],4.1,black,20)
        for j in range(30):
            t=(j+frame*.5)*(40+8.4*math.pi)/30
            flip=t>=20+4.2*math.pi
            if flip: t-=20+4.2*math.pi
            a=max(0,t-20)/4.2
            y=-10+min(t,20)
            if flip: a+=math.pi; y=-y
            v=[]
            for dx in (-4.15,4.15):
                for dy in (-.98,.98):
                    for r in (3.95,4.5):
                        v.append((x+dx,2+y+dy*math.cos(a)+r*math.sin(a),4.5+r*math.cos(a)-dy*math.sin(a)))
            # Each shoe carries its own dirt through both track phases.
            colors=np.tile((.142,.128,.109) if j%2 else (.092,.084,.077),(8,1))
            colors[4 if s>0 else 0:8 if s>0 else 4]=dust if j%3 else iron
            colors[(j*3)%8]=rust if j%5==1 else steel
            lugs.add(v,((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)),colors)
        for y in (-5,2,9):
            for r,off,c in [(3.45,4.2,black),(2.8,4.55,steel),(1.45,4.85,iron),(.8,5,rust if y!=2 else dust)]:
                running.tube([(x+s*3.9,y,4.6),(x+s*off,y,4.6)],r,c,12)
            plate(running,x,y,6.8,6.3,9,9.7,(.164,.147,.127),.9)
            plate(running,x,y,4,1.8,9.7,10,steel,.3)
            fleck(wear,(x+s*2.45,y-1.6,9.74),(.72,0,0),(0,.9,0),rust,90+y+s)
            fleck(wear,(x-s*.6,y+2.25,9.74),(1.72,0,0),(0,.74,0),dust,104+y+s)
            fleck(wear,(x+s*1.15,y+.1,10.04),(.73,0,0),(0,.48,0),chip,121+y+s)
            for k in (-1,1): pin(running,x+s*2.5,y+k*1.75,9.7,.32,iron)
        for y,h in [(-8,8),(0,7.5),(8,8)]:
            plate(m,s*10,y,5.8,h,7,12,blue if y else navy,1,.65)
            plate(m,s*10,y,4.3,h-1.5,12,12.45,edge,.8)
            for k in (-1,1): pin(m,s*11,y+k*2.3,12.45,.23,navy)
        plate(m,s*10,8,2.8,3.6,12.45,12.6,black,.2)
        for y in (7,8,9): plate(m,s*10,y,2.6,.35,12.6,12.8,navy)
    plate(m,0,6,18,18,8,12.5,blue,3)
    for z,r,c in [(12.5,8.1,black),(13,7.4,iron),(13.4,6.5,navy)]:
        m.tube([(0,6,z),(0,6,z+.5)],r,c,32)
    plate(m,0,17,22,12,4,13,navy,3)
    plate(m,0,17,22,12,12.8,13.65,cyan,3)
    plate(m,0,17,22,12,13.65,16,blue,3,1.5)
    plate(m,0,17,13,7,16,16.4,edge,1)
    plate(m,0,17,12,6.3,16.4,16.55,blue,1)
    for x in (-5,5):
        for y in (15,19): pin(m,x,y,16.55,.25,navy)
    m.box((-4,22.9,6),(4,23.1,11),black)
    for z in range(7,11): m.box((-4,23,z),(4,23.4,z+.4),blue)
    # A flat hull like the original: its bearing has to be where the game puts the turret.
    for v in m.v+wear.v[:body_marks]:
        v[:,2]=np.where(v[:,2]>5,5+(v[:,2]-5)*.65,v[:,2])
    # Move only the hull paint with the sprung body.
    if frame:
        for v in m.v+wear.v[:body_marks]:
            v[:,2]+=1/CE
    finish(wear,'wear',0)
    finish(running,'suspension',.12)
    finish(m,'armor',.17)
    finish(lugs,'shoes',.13)

def gun():
    m=Mesh()
    plate(m,0,0,16,16,-4,0,navy,3)
    plate(m,0,0,17,16,-2,4,blue,3,1.4)
    plate(m,0,0,10,10,4,4.3,navy,2)
    plate(m,0,0,9,9,4.3,4.8,edge,2)
    for s in (-1,1):
        for y in (-3,3): pin(m,s*3,y,4.8,.32,navy)
        plate(m,s*7,0,3,9,0,2.5,edge,1,.55)
        plate(m,s*7,0,1.1,5,2.5,2.65,navy)
    for x in (-5.1,-1.7,1.7,5.1):
        plate(m,x,8,2,5,-1,2.7,steel,.35)
        plate(m,x,8,1.5,4.6,2.7,3,steel,.3)
    def barrel(a,b,r,c,n=20):
        m.tube([(0,-a,.55),(0,-b,.55)],r,c,n)
    barrel(6,10,4.6,iron)
    barrel(9,33.5,3.95,gunmetal)
    for y in (10,19,26):
        barrel(y-.4,y+1.85,4.28,iron)
        barrel(y,y+1.75,4.85,steel,12)
    barrel(32.6,34,3.8,steel)
    barrel(34,34.15,3.08,black)
    wear=Mesh()
    for s in (-1,1):
        fleck(wear,(s*3,3,4.83),(.68,0,0),(0,.56,0),rust,130+s)
        fleck(wear,(s*3.98,-.65*s,4.83),(.47,0,0),(0,1.61,0),chip,140+s)
        fleck(wear,(s*5.65,1.5*s,4.03),(.54,0,0),(0,1.11,0),chip,150+s)
    finish(wear,'turret_wear',0)
    finish(m,'cannon',.14)

CELL=(88,80)
ANCHOR=(40,42)
def path(name):
    return os.path.join(OUT,NAME+'_'+name+'.png')

def draw(step):
    sc=reset()
    test=step=='preview'
    dirs=[4,6,8,11] if test else range(16)
    rows=2 if step=='hull' else 1
    cw,ch=CELL
    w,h=len(dirs)*cw,rows*ch
    for r in range(rows):
        spots=[(math.pi-d*math.pi/8,ground(i*cw+40,r*ch+42+(4 if step!='gun' else -2))) for i,d in enumerate(dirs)]
        place(gun if step=='gun' else lambda: hull(r),spots)
        if test:
            place(gun,[(a+2.2,p+Matrix.Rotation(a,4,'Z')@Vector((0,.6,1.28))) for a,p in spots])      # turned aside, so that the front deck is seen
    if step!='gun':
        mesh_object('g',[(-20,-60,0),(w*PX+20,-60,0),(w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,8 if test else 4)
    render(sc,os.path.basename(path(step)),6 if test else 22,transparent=True)

def pack():
    p=Pack()
    for name in ('hull','gun'):
        sheet=load(path(name),vivid=1.1,contrast=1.15)
        for t,f in ROWS:
            if (t==GUN)!=(name=='gun'): continue
            for d in range(16):
                p.add(name,MOBD,t+d*4,d,f,sheet,d,f,CELL,ANCHOR if name=="gun" else (40,47))
    # G.O.R.N. uses the same MOBD and tables, including turret_AnacondaCannon.
    p.save(NAME,also=[(MOBD,t) for t in (IDLE,MOVE,GUN)])

if STEP in ('preview','hull','gun'): draw(STEP)
if STEP=='pack': pack()

def check():
    import subprocess
    data=PACK.read_bytes()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=l.tab('MOBD')[MOBD]
    seen=set()
    canvas=np.empty((1596,1584,3),np.uint8)
    def layer(t,d,f,x,y,hd):
        p=l.u(l.u(base+t+4*d)+4+4*f)
        ox,oy=struct.unpack_from('<ii',l.d,p)
        x-=4*ox
        y-=4*oy
        image=l.u(p+12)
        if hd:
            w,h,v=K.raw_hash(l,image)
            key=(v,w,h,l.u(image+4)&1)
            seen.add(key)
            dx,dy,w,h,o=index[key]
            x+=dx
            y+=dy
            a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4)
            assert mask.max()>200
            rgb,alpha=a[...,2::-1],a[...,3:]
        else:
            w,h,buf,_,_=l.sprite(image)
            a=np.frombuffer(buf,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            rgb=pal[a]
            alpha=(a[...,None]!=0)*255
        h,w=rgb.shape[:2]
        x0,y0=max(0,-x),max(0,-y)
        x1,y1=min(w,264-x),min(h,228-y)
        sl=np.s_[y0:y1,x0:x1]
        dst=tile[y+y0:y+y1,x+x0:x+x1]
        if hd:
            outside=alpha.copy()
            outside[sl]=0
            if outside.max()>90: print('edge',t,d,f,outside.max())
        dst[:]=np.minimum(255,rgb[sl]+dst*(1-alpha[sl]/255))
        if t!=GUN:
            return np.array(struct.unpack_from('<ii',l.d,l.u(p+24)+4))//64
    cases=[(d,IDLE,0,d) for d in range(16)]
    for d in (4,7):
        cases.extend([(d,MOVE,0,d),(d,MOVE,1,d)])
    cases.append((4,IDLE,0,8))
    for j,(d,t,f,g) in enumerate(cases):
        for hd in (0,1):
            left=j%3*528+264*hd
            top=j//3*228
            tile=canvas[top:top+228,left:left+264]
            tile[:]=(207,175,125) if j%2 else (218,188,139)
            x=132
            y=128 if g in (0,1,15) else 119
            dx,dy=layer(t,d,f,x,y,hd)
            layer(GUN,g,0,x+dx,y+dy,hd)
    tile=np.zeros((228,264,3),np.uint8)
    for d in range(16):
        for t,f in ROWS[:3]: layer(t,d,f,122,121,1)
    assert seen==set(index)
    print('Verified',count,'sprites')
    out=Path(K.R)/'art/prototype/out'/f'{NAME}_check.png'
    K.png(str(out),1584,1596,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(out),'--out',str(DESIGN/'check.jpg')],check=True)

if STEP=='check': check()
