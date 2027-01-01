"""Plasma Tank, a robot from the tech bunkers. Run preview/hull/gun/pack in Blender and check in Python with numpy."""
import math, os, struct, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'plasma_tank'
DESIGN = Path(K.R)/'art/design'/NAME
PACK = Path(K.R)/'bin/HD'/f'{NAME}.hds'
STEP = sys.argv[-1]
MOBD = 0x24
IDLE, MOVE, GUN, BALL, STAR = 1048, 1176, 920, 792, 768     # STAR is one animation, not a table of directions
CELL, ANCHOR = (92,84), (46,40)
AFT, RING = 5.9, 17.6       # bearing of the turret: behind the middle of the hull, above the ground

SE,CE=math.sin(math.radians(50)),math.cos(math.radians(50))
if STEP not in ('check','outline','compare'):
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

# Game pixels: X across, Y along with the front negative, Z up.
blue=np.array((.005,.048,.182))
deep=np.array((.007,.037,.14))
bare=np.array((.088,.082,.076))
rusty=np.array((.118,.046,.018))
dust=np.array((.2,.142,.09))
black=(.013,.013,.014)
iron=(.10,.093,.087)
steel=(.175,.16,.147)
pipe=(.159,.147,.136)

def noise(p,size,seed):
    """Smooth noise from 0 to 1 at the points p."""
    q=np.asarray(p)/size
    i=np.floor(q).astype(np.int64)
    f=q-i
    f=f*f*(3-2*f)
    total=0
    for dx in (0,1):
        for dy in (0,1):
            for dz in (0,1):
                a=(i+(dx,dy,dz)).astype(np.uint64)
                h=(a[:,0]*np.uint64(73856093)^a[:,1]*np.uint64(19349663)^a[:,2]*np.uint64(83492791)^np.uint64(seed*2654435761%2**32))&np.uint64(0xffffffff)
                h=(h*np.uint64(1597334677)^(h>>np.uint64(15)))&np.uint64(0xffffffff)
                h=(h*np.uint64(3812015801)&np.uint64(0xffffffff))/2**32
                total=total+h*np.abs(1-dx-f[:,0])*np.abs(1-dy-f[:,1])*np.abs(1-dz-f[:,2])
    return total

def paint(p,seed,edge=0,low=-99):
    """Blue paint with a few large chips, more of them where edge is near 1, and dust below low."""
    c=blue*(.69+.62*noise(p,3.6,seed))[:,None]
    n=.62*noise(p,3.1,seed+1)+.38*noise(p,1.1,seed+2)+.13*np.asarray(edge)
    m=np.clip((n-.786)*26,0,1)[:,None]
    r=np.clip((n-.855)*30,0,1)[:,None]
    c=c*(1-m)+bare*1.25*m
    c=c*(1-r)+rusty*r
    d=np.clip((low-p[:,2]+2.4*(noise(p,2.2,seed+3)-.5))/2.6,0,.8)[:,None]
    return c*(1-d)+dust*d

def metal(p,seed,c=pipe):
    c=np.array(c)*(.51+.98*noise(p,1.41,seed))[:,None]
    r=np.clip((noise(p,1.7,seed+5)-.76)*9,0,.75)[:,None]
    return c*(1-r)+rusty*r

def bolt(m,x,y,z,r=.34,c=steel):
    m.tube([(x,y,z-.2),(x,y,z+.22)],[r,r*.8],c,8)

def plate(m,x,y,w,h,z,top,c,cut=1,slope=0):
    v=[]
    for a,b,t in [(w/2,h/2,z),(w/2-slope,h/2-slope,top)]:
        k=min(cut,a*.8,b*.8)
        v.extend((x+i,y+j,t) for i,j in [(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)])
    v=np.array(v)
    m.add(v,grid_faces(2,8),c(v) if callable(c) else c)


def finish(m,name,rough=.66,bevel=0,shine=.12,smooth=False):
    return m.out(name,Matrix.Scale(PX,4),rough,shine,smooth,bevel*PX)

def luminous(m):
    ob=finish(m,'ion',shine=0)
    nodes=ob.data.materials[0].node_tree
    b=nodes.nodes.new('ShaderNodeEmission')
    nodes.links.new(next(n for n in nodes.nodes if n.type=='ATTRIBUTE').outputs['Color'],b.inputs['Color'])
    nodes.links.new(b.outputs[0],next(n for n in nodes.nodes if n.type=='OUTPUT_MATERIAL').inputs['Surface'])

cyan=(.002,.465,.81)
glint=(.23,.86,1.)
seal=(.024,.019,.016)

def surface(m,corners,colour,warp=None):
    """Sample one planar facet in model space, sharing the wear field across seams."""
    a,b,c,d=np.array(corners,float)
    u,v=[max(2,int(np.linalg.norm(k-a)*4)+1) for k in (b,d)]
    t,s=np.mgrid[0:1:complex(v),0:1:complex(u)].reshape(2,-1,1)
    p=(a*(1-s)+b*s)*(1-t)+(d*(1-s)+c*s)*t
    if warp: warp(p)
    m.add(p,[(i,i+1,i+u+1,i+u) for i in range((v-1)*u) if i%u!=u-1],colour(p))

def cap(m,x,y,z,w,h,c):
    plate(m,x,y,w,h,z-.28,z,c,.42,.07)

def line(m,pts,r,c):
    m.tube(pts,r,c,10)

def pod(m,f,light,s):
    x=s*13.95
    stations=[(-23,2.45),(-22.1,4.25),(-20,5.7),(-17,6.35),(17,6.35),(20,5.7),(22.1,4.25),(23,2.45)]
    section=[(1,0),(1,.5),(.73,.87),(.43,1),(-.43,1),(-.73,.87),(-1,.5),(-1,0),(-.92,-.6),(-.6,-1),(.6,-1),(.92,-.6)]
    def ring(y,r):
        return [(x+a*r,y,8.55+b*r*.77) for a,b in section]
    def dent(p):
        if s<0:
            q=np.exp(-((p[:,0]-x+1)**2+(p[:,1]+22)**2+(p[:,2]-10.8)**2)/3.1)
            p[:,1]+=q*1.15
            p[:,2]-=q*.85
    def enamel(p):
        a,y,z=p.T
        k=noise(p,1.36,34+s)
        grain=noise(p,.71,47+s)
        edge=np.minimum.reduce([abs(y-k) for k in (-17,-4,9,17)])
        age=np.select([y<-17,y<-4,y<9,y<17],[.74,1.38 if s>0 else .91,.63,1.23],.88)
        col=blue*(age*(.32+.8*noise(p,2.35,21+s)+.65*grain))[:,None]
        col[(z>12)&(abs(abs(a-x)-4.58)<.28)]*=1.52
        col[edge<.22]*=.13
        col[(edge>=.22)&(edge<.48)]*=1.38
        # A scraped nose, an exposed shoulder and a battered tail on each side.
        scars=[(s*1.5,-21,11.7,4,3,3),(s*4.5,1+6*s,12.5,1.45,3.7,1.85),
               (-s*2,21,11.5,3.3,2.9,2.5)]
        for u,v,h,rx,ry,rz in scars:
            dist=((a-x-u)/rx)**2+((y-v)/ry)**2+((z-h)/rz)**2+1.29*k+1.28*grain
            chip=dist<2.21
            col[(dist<2.44)&~chip]*=.44
            col[chip]=metal(p[chip],102,(.135,.107,.087))*(.21+1.68*grain[chip,None])
        grit=np.clip((7.4-z+2*(k-.5))/3.5,0,.7)[:,None]
        col=col*(1-grit)+dust*grit
        col[(abs(a-x)>5.8)&(z<8)]*=.69
        # Lubricant has crept down the edge of the open cable run.
        if s<0:
            stain=np.exp(-((a-x+2.4)**2/2+(y+7)**2/5))
            col*=1-.72*stain[:,None]
        col[(abs(abs(a-x)-2.8)<.18)&(z>13)]*=1.48
        return col
    rings=[ring(*i) for i in stations]
    for a,b in zip(rings,rings[1:]):
        for j in range(len(section)):
            surface(m,[a[j-1],a[j],b[j],b[j-1]],enamel,dent)
    for i in (0,-1):
        v=np.array(rings[i]); dent(v)
        m.add(v,[tuple(range(len(v)))],deep if i else bare)
    # Overlapping armour wraps down the shoulder, with a recessed joint.
    for start,end,rise in [(-16.72,-4.24,.39),(9.27,16.74,.32)]:
        rows=[ring(y,6.35+h) for y,h in [(start,0),(start+.46,rise),(end-.22,rise),(end,0)]]
        for a,b in zip(rows,rows[1:]):
            for j in range(1,7):
                surface(m,[a[j],a[j+1],b[j+1],b[j]],enamel)
    # Recessed maintenance bay or welded patch.
    z=13.44
    if s<0:
        cap(f,x,-10,z+.08,5.35,9.5,black)
        for j in (-1,0,1):
            a=x+1.36*j
            line(f,[(a,-14.5,z),(a+.28,-12,z+.46),(a-.23,-8,z+.39),(a,-5.5,z)],.48,iron if j==0 else seal)
            for y in (-12+j,-8.3):
                line(f,[(a,y,z+.37),(a,y+.47,z+.37)],.56,bare)
        for j in (-1,1):
            line(f,[(x+2.41*j,y,z+.13+math.cos(y*6)*.08) for y in np.arange(-14.5,-5.4,.4)],.25,steel)
    else:
        cap(f,x,3,z+.25,5.6,9,rusty)
        surface(m,[(x+u,3+v,z+.28) for u,v in [(-2.4,-4),(2.4,-4),(2.4,4),(-2.4,4)]],
                lambda p:metal(p,88,(.113,.069,.042)))
        for j in (-1,1):
            for u in np.arange(-4,4.1,.48):
                bolt(f,x+2.44*j+.09*math.sin(u*7),3+u,z+.2,.29,iron if u%1<.5 else steel)
            line(f,[(x-2.4,3+j*4,z+.31),(x+2.4,3+j*4,z+.31)],.21,iron)
    for y in (-15.8,-3.1,10,15.8):
        for side in (-1,1):
            u=x+side*3.46
            h=13.25 if y!=-3.1 else 12.96
            bolt(f,u,y,h,.46,seal)
            bolt(f,u,y,h+.16,.31,steel)
    f.box((x-2,22.55,8.4),(x+2,23.07,10),black)
    light.box((x-1.58,23,8.85),(x+1.58,23.21,9.75),cyan)
    # Side armour, dusty running gear.
    for a,c in [(6.46,black),(6.61,blue*.82)]:
        f.box((x+s*a-.15,-5,6),(x+s*a+.15,6,10.7),c)
    side=x+s*6.78
    armour(m,[(side,-4.85,6.18),(side,5.85,6.18),(side,5.85,10.52),(side,-4.85,10.52)],.76,19+s)
    for y in (-4,5):
        line(f,[(side,y,9.6),(side+s*.16,y,9.6)],.34,iron)
    plate(f,x,0,8,35,.35,5,black,2)
    for y in np.arange(-17,18,1.6):
        f.box((x-4.5,y-.63,0),(x+4.5,y+.63,.97),(.112,.086,.061))
    for y in np.linspace(-15,15,7):
        for w,r,c in [(4.7,2.45,seal),(4.9,1.8,bare),(5,.81,dust)]:
            line(f,[(x-w,y,2.47),(x+w,y,2.47)],r,c)

def armour(m,corners,shade,seed):
    """Rolled plate, with paint rubbed through near the fold."""
    def colour(p):
        a,b,c,d=np.asarray(corners)
        u,v=b-a,d-a
        edge=np.minimum.reduce([np.abs((p-i)@j)/np.linalg.norm(j) for i,j in ((a,u),(b,u),(a,v),(d,v))])
        k=noise(p,1.45,seed)
        n=noise(p,.62,seed+8)
        col=blue*shade*(.49+.63*k+.39*n)[:,None]
        col[edge<.32]*=1.52
        worn=edge<2.06*k+1.17*n-1.79
        col[worn]=bare*(.59+1.52*n[worn,None])
        return col
    surface(m,corners,colour)

def hull():
    m,f,light=Mesh(),Mesh(),Mesh()
    for s in (-1,1): pod(m,f,light,s)
    plate(f,0,0,18,31,3,5.75,deep,1)
    plate(f,0,0,17,20,5.6,12.7,blue,1,.25)
    for j,(a,b,c) in enumerate([(-7.7,-3,.71),(-2.78,4.3,1.26),(4.52,7.7,.94)]):
        armour(m,[(a,-10,12.81),(b,-10,12.81),(b,1,12.81),(a,1,12.81)],c,51+j)
    for x in (-6.6,6.6):
        for y in (-8,-2,11.5): bolt(f,x,y,12.7,.42)
    for r,z,c in [(7.2,13,black),(6.5,13.55,iron)]:
        f.tube([(0,AFT,12.6),(0,AFT,z)],r,c,32)
    def slope(s,x,t,h=0):
        return (x,s*(10+(7.35 if s>0 else 6.15)*t+h),12.75-7*t+h)
    for s in (-1,1):
        def panel(w,a,b,h,c):
            f.add([slope(s,x,t,h) for x,t in [(-w,a),(w,a),(w,b),(-w,b)]],[(0,1,2,3)],c)
        panel(8.5,0,1,0,blue*.86)
        for j,(a,b) in enumerate([(-8,-3.2),(-3,4),(4.2,8)]):
            armour(m,[slope(s,x,t,.06) for x,t in [(a,0),(b,0),(b,1),(a,1)]],[.78,1.18,.84][j],39+j)
        if s==1:
            panel(7.4,.68,.94,.09,black)
            light.add([slope(s,x,t,.18) for x,t in [(-7,.75),(7,.75),(7,.87),(-7,.87)]],[(0,1,2,3)],cyan)
        else:
            panel(7,.08,.92,.16,iron)
            def glass(p):
                k=np.exp(-((p[:,0]/5)**2+((p[:,2]-9.5)/2.6)**2))
                rim=np.clip(np.minimum(6.1-abs(p[:,0]),(2.1-abs(p[:,2]-9.5))*2),0,1)
                return cyan*(.052+rim*(.21+.71*k)*(.54+.9*noise(p,1.5,57)))[:,None]
            surface(light,[slope(s,x,t,.25) for x,t in [(-6.1,.2),(6.1,.2),(6.1,.8),(-6.1,.8)]],glass)
            for x,t in [(-5,.23),(-5.9,.72),(-1,.79),(.4,.22),(5.8,.28),(5,.76)]:
                line(f,[slope(s,-2,.52,.32),slope(s,x*.6-1,t*.5+.23,.32),slope(s,x,t,.32)],.062,seal)
            for x in (-6.5,6.5):
                for t in (.17,.83): bolt(f,*slope(s,x,t,.34),.4)
    for x in (-6,6):
        line(f,[(x,13.3,9.1),(x,16.5,6.2)],.1,iron)
    finish(m,'enamel')
    finish(f,'fittings',.66,.085)
    luminous(light)

def gun():
    parts,light=Mesh(),Mesh()
    plate(parts,0,4,14,16,-4.8,-2.7,deep,2)
    shell=Mesh()
    def tier(w,front,rear,k,z):
        return [(-w+k,front,z),(w-k,front,z),(w,front+k,z),(w,rear-k,z),
                (w-k,rear,z),(-w+k,rear,z),(-w,rear-k,z),(-w,front+k,z)]
    foot=tier(7.5,-3.55,12.5,2.5,-3.18)
    waist=tier(7.5,-3.55,12.5,2.5,.41)
    crown=tier(5.92,-1.62,11.45,1.95,3.83)
    for i in range(8):
        j=(i+1)%8
        for bot,top,shade in [(foot,waist,.65),(waist,crown,[.97,.64,1.24,.84,1,.87,.89,1.25][i])]:
            armour(shell,[bot[i],bot[j],top[j],top[i]],shade,70+i)
    plate(parts,0,4.9,11.85,13.1,3.62,3.88,seal,2)
    for x1,x2,shade in [(-5.69,-3.61,.64),(-3.41,3.41,1.29),(3.61,5.69,.89)]:
        armour(shell,[(x1,-1.38+max(0,abs(x1)-3.8),4),(x2,-1.38+max(0,abs(x2)-3.8),4),
                      (x2,9,4),(x1,9,4)],shade,int(47+x1))
    cap(parts,0,1.52,4.2,5.42,3.97,seal)
    cap(parts,0,1.52,4.34,4.95,3.52,blue*.81)
    line(parts,[(-1,.6,4.32),(-.88,.6,4.64),(.88,.6,4.64),(1,.6,4.32)],.16,iron)
    for x in (-4.5,4.5):
        bolt(parts,x,.34,4,.38)
    for i in range(8):
        j=(i+1)%8
        line(parts,[crown[i],crown[j]],.125,bare if i in (1,7) else deep)
        line(parts,[waist[i],crown[i]],.105,seal)
    tube_path=[(-4.1,-3.4,.9),(-6.1,-1.75,1.78),(-6.94,1,2.25),(-6.84,6,2.35),(-5.3,10,3.64)]
    line(parts,tube_path,.32,seal)
    for y in (2.1,5.1):
        line(parts,[(-6.93,y,2.29),(-6.93,y+.42,2.29)],.417,iron)
    finish(shell,'mantle')
    def curve(points,n=26):
        """Smooth curve through the points."""
        q=np.array(points,float); q=np.concatenate([2*q[:1]-q[1:2],q,2*q[-1:]-q[-2:-1]]); o=[]
        for i in range(1,len(q)-2):
            for t in np.linspace(0,1,n,endpoint=i==len(q)-3):
                a,b,d,e=q[i-1:i+3]; o.append(.5*(2*b+(d-a)*t+(2*a-5*b+4*d-e)*t*t+(3*b-a-3*d+e)*t**3))
        return o
    def tube(points,r,seed,c=pipe):
        t=Mesh(); t.tube(points,r,c,18)
        v=np.concatenate(t.v); parts.add(v,t.f,metal(v,seed,c))
    for i,x in enumerate((-4.4,0,4.4)):       # three hoops over the rear
        tube(curve([(x,5.2,3),(x,6.6,5.5),(x,10.2,5.9),(x,13.8,4.2),(x,14.8,-.2),(x,12.6,-3)]),1.22,81+i)
        plate(parts,x,5,3.4,2.4,3.8,4.7,iron,.5)
        parts.box((x-1.9,12.2,-3.4),(x+1.9,15.1,-1.6),iron)
        bolt(parts,x,4.2,4.7,.3)
    for s in (-1,1):                          # one bent pipe on each side
        tube(curve([(s*5.8,1.6,.4),(s*8.7,.7,.4),(s*9.75,-2.4,.3),(s*8.2,-5.6,.1),(s*3.6,-7.3,0)]),1.12,91+s)
        parts.tube([(s*6,1.5,.4),(s*7.7,1.15,.4)],1.75,iron,16)
        parts.tube([(s*5.4,-6.8,0),(s*3.4,-7.35,0)],1.7,iron,16)
    # fork: two prongs, open in the middle, joined before and behind
    for x in (-4.4,0,4.4):
        line(parts,[(x,5.8,4.1),(x,6.15,4.95)],1.46,iron)
        line(parts,[(x,14.7,1),(x,14.75,-.4)],1.44,bare)
    line(parts,[(-4.4,7.9,5.96),(-4.4,9.2,6.06)],1.38,iron)
    tube(curve([(3,-3,1),(6,-2,1),(7.5,3,2),(7,9,2.6),(5,11,1)]),.37,86,seal)
    for s in (-1,1):
        line(light,[(s*4.72,-7.05,0),(s*4.19,-7.21,0)],1.82,cyan)
        plate(parts,s*3.08,-8.3,2.14,11.1,-1.91,2.13,steel,.38,.13)
        for y in (-4.5,-12.6): bolt(parts,s*3.08,y,2.13,.43,iron)
    parts.box((-3,-13,-2.4),(3,-3,-1.6),iron)
    parts.box((-3,-5,-2),(3,-3,2.45),steel)
    # Open rails. The recessed core is visible through gaps between solid straps.
    parts.box((-2,-10,-.96),(2,-4.9,2.13),iron)
    parts.box((-1.65,-9.8,2.1),(1.65,-5,2.3),steel)
    for s in (-1,1):
        for a,b,c in [(10,28,(.22,.214,.204)),(28,29,(.215,.159,.103)),(29,30,(.108,.072,.113)),
                      (30,32,(.205,.134,.069)),(32,33.45,(.083,.076,.07))]:
            plate(parts,s*(1.78 if a>=30 else 1.66),-(a+b)/2,1.53,b-a,-.88,1.32,c,.08,.035)
        parts.box((s*.834-.095,-31.05,-.86),(s*.834+.095,-10,1.29),seal)
        line(light,[(s*.74,-31.05,1.12),(s*.74,-10,1.12)],.085,(.025,.13,.16))
        # Brushed rail shoulders, soot confined to the last fifth.
        line(parts,[(s*2.29,-14,1.31),(s*2.29,-27.9,1.31)],.103,(.29,.27,.23))
        line(parts,[(s*2.29,-31,1.31),(s*2.29,-33.33,1.31)],.119,seal)
    for i,y in enumerate((-14.6,-21.6,-29.8)):
        w=(1.53,.91,1.87)[i]
        plate(parts,0,y,5.65,w,-1.29,1.74,[iron,seal,(.112,.067,.041)][i],.18,.07)
        for s in (-1,1): bolt(parts,s*1.75,y,1.74,.35,steel)
    line(parts,[(-2.42,-30.25,1.77),(2.45,-29.68,1.77)],.18,bare)
    for s in (-1,1):
        line(parts,[(s*1.18,-31.2,.98),(s*1.18,-33.39,.98)],.126,(.094,.061,.081))
    def ion(p):
        t=np.clip((-p[:,1]-10)/22,0,1)
        return np.array((.003,.28,.41))*(.22+.65*t+.32*(noise(p,1.3,11)-.5))[:,None]
    surface(light,[(-.46,-31.85,1.02),(.46,-31.85,1.02),(.36,-10,1.02),(-.36,-10,1.02)],ion)
    line(light,[(0,-33.37,.65),(0,-32.09,.65)],.69,(.058,.56,.71))
    for s in (-1,1):
        for y in (-9,-11):
            bolt(parts,s*3.1,y,2.13,.32,bare)
        # Rust beneath the two outer pipe sockets.
        line(parts,[(s*4.4,5,4.63),(s*4.4,5,4.85)],1.52,(.105,.066,.043))
    finish(parts,'induction',.59,.10,.24)
    luminous(light)

def path(name):
    return os.path.join(OUT,NAME+'_'+name+'.png')

def attachments():
    """Where the game puts the turret on the hull of each direction, in original pixels."""
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    base=l.tab('MOBD')[MOBD]
    return [np.array(struct.unpack_from('<ii',l.d,l.u(l.u(l.u(base+IDLE+4*d)+4)+24)+4))/256 for d in range(16)]

def standing(d):
    """Foot of the hull on the screen, from the origin: the bearing lies exactly under the turret."""
    a=d*math.pi/8
    x,y=attachments()[d]
    return x+AFT*math.sin(a),y-AFT*math.cos(a)*SE+RING*CE

def draw(step):
    sc=reset()
    test=step in ('block','preview')
    dirs=[0,4,8,6,12] if step=="block" else [0,4,8,6] if test else range(16)
    (cw,ch),(ax,ay)=CELL,ANCHOR
    cols=5 if step=="block" else 4 if test else 16
    w,h=cols*cw,(len(dirs)+cols-1)//cols*ch
    at=attachments()
    feet,axes=[],[]
    for i,d in enumerate(dirs):
        x,y=i%cols*cw+ax,i//cols*ch+ay
        dx,dy=standing(d)
        feet.append((math.pi-d*math.pi/8,ground(x+dx,y+dy)))
        axes.append((math.pi-d*math.pi/8,ground(x+at[d][0],y+at[d][1]+RING*CE)+Vector((0,0,RING*PX)) if test else ground(x,y)))
    if step!='gun': place(hull,feet)
    if step!='hull': place(gun,axes)
    if step not in ('gun','block'):
        mesh_object('g',[(-20,-60,0),(w*PX+20,-60,0),(w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,os.path.basename(path(step)),8 if test else 32,transparent=True)

def energy(shape,size,anchor):
    """White core, cyan rim and a faint glow as B, G, R (premultiplied), A, mask. shape: distance to the edge in original pixels, positive inside."""
    y,x=np.mgrid[:size[1]*16,:size[0]*16]/16+1/32
    d=shape(x-anchor[0],y-anchor[1])
    core,body=np.clip((d-.75)*2.2,0,1),np.clip(d*3+.5,0,1)
    glow=np.exp(-np.clip(-d,0,None)/.75)*.42*(d>-3)
    alpha=np.maximum(body,glow)
    rgb=np.array((1.,.80,.06))*(1-core[...,None])+np.array((1.,1.,.96))*core[...,None]
    q=np.concatenate([rgb*alpha[...,None],alpha[...,None],alpha[...,None]*0],-1)
    q=q.reshape(size[1]*4,4,size[0]*4,4,5).mean((1,3))
    q[q[...,3]<.03]=0
    return np.round(q*255).astype(np.uint8)

def bolt_shape(d):
    a=d*math.pi/8
    def f(x,y):
        t,s=x*math.sin(a)-y*math.cos(a),np.abs(x*math.cos(a)+y*math.sin(a))
        half=np.interp(t,[-1,0,3,8,13,17.5,19.6,21.4,22.4],[0,.7,1.1,1.6,2.75,3.1,2.7,1.3,0])
        return np.where((t<-1)|(t>22.4),-np.hypot(s,np.maximum(-1-t,t-22.4)),half-s)
    return f

def star_shape(f):
    long,wide,round_={0:(2.4,2.4,2.2),1:(9.6,8.6,2.3),2:(5,5,1.5),3:(2.4,2.4,2.2)}[f]
    def g(x,y):
        ray=lambda u,v,l: np.where(np.abs(u)<l,round_*.95*(np.maximum(0,1-np.abs(u)/l))**1.3-np.abs(v),-9)
        return np.maximum.reduce([round_-np.hypot(x,y),ray(x,y,wide),ray(y,x,long)])
    return g

def plasma(cell):
    """Add a short optical falloff only to luminous glass and induction parts."""
    b,g,r,a=cell[...,:4].astype(float).transpose(2,0,1)
    lit=(g>98)&(g-r>43)&(g>b*.645)&(b>r+46)
    halo=lit.astype(float)
    for _ in range(4):
        for axis in (0,1):
            halo=(np.roll(halo,2,axis)+np.roll(halo,-2,axis)+2*halo)*.25
    strength=halo[...,None]
    rgb=np.minimum(255,cell[...,:3]+strength*[28,17,0])
    cell[...,:3]=rgb
    cell[...,3]=np.maximum(a,rgb.max(-1))
    # The mask belongs to enamel only. Keep even the AA fringe of the core neutral.
    cell[...,4][(g>b*.62)|(b-r<21)|lit|(halo>.06)]=0


def pack():
    p=Pack()
    for name,tables in (('hull',(IDLE,MOVE)),('gun',(GUN,))):
        sheet=load(path(name),vivid=1.1,contrast=1.15)
        for cell in np.split(sheet,16,axis=1): plasma(cell)
        for t in tables:
            for d in range(16): p.add(name,MOBD,t+d*4,d,0,sheet,d,0,CELL,ANCHOR)
    for d in range(16): p.add('ball',MOBD,BALL+d*4,d,0,energy(bolt_shape(d),(60,60),(30,30)),0,0,(60,60),(30,30))
    # the star: a list of frames without a table, given to Pack as if there were one
    real,base=p.L.u,p.L.tab('MOBD')[MOBD]
    def one(o): return base+STAR if o==base+STAR else real(o)
    n=0
    while base+STAR+4+4*n in p.L.ptr and n<4: n+=1
    p.L.u=one
    for f in range(n):
        frame=real(base+STAR+4+4*f); ox,oy=struct.unpack_from('<ii',p.L.d,frame); w,h,data,_,_=p.L.sprite(real(frame+12))
        ys,xs=np.nonzero(np.frombuffer(data,np.uint8).reshape(h,w)); kind=1 if len(xs) and np.ptp(ys)>12 else 0 if np.ptp(ys)<7 else 2
        cx,cy=(xs.min()+xs.max()+1)/2-ox,(ys.min()+ys.max()+1)/2-oy
        p.add('star%d'%f,MOBD,STAR,0,f,energy(star_shape(kind),(60,60),(10+cx,10+cy)),0,0,(60,60),(10,10))      # drawn beside the origin
    p.L.u=real
    p.save(NAME)

if STEP in ('block','preview','hull','gun'): draw(STEP)
if STEP=='all':
    draw('hull')
    draw('gun')
if STEP in ('all','pack'): pack()

def check():
    """check.jpg: original and HD side by side, put together from the finished pack as the game does it."""
    import subprocess
    out=DESIGN.parents[1]/'prototype/out'
    def bitmap(file,width=None):
        dest=out/(NAME+'_read.bmp')
        subprocess.run(['sips','-s','format','bmp']+(['--resampleWidth',str(width)] if width else [])+[str(file),'--out',str(dest)],capture_output=True,check=True)
        buf=dest.read_bytes()
        w,h=struct.unpack_from('<ii',buf,18)
        n=buf[28]//8
        a=np.frombuffer(buf,np.uint8,offset=struct.unpack_from('<I',buf,10)[0]).reshape(abs(h),-1)[:,:w*n].reshape(abs(h),w,n)
        return a if h<0 else a[::-1]
    def save(name,pic,limit=0):
        src=out/(NAME+'_'+name+'.png')
        K.png(str(src),pic.shape[1],pic.shape[0],pic.tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95']+(['-Z',str(limit)] if limit else [])+[str(src),'--out',str(DESIGN/(name+'.jpg'))],check=True,capture_output=True)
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
    W,H=284,248
    def layer(tile,frame,x,y,hd):
        ox,oy=struct.unpack_from('<ii',l.d,frame)
        x,y=x-4*ox,y-4*oy
        image=l.u(frame+12)
        if hd:
            w,h,v=K.raw_hash(l,image)
            key=(v,w,h,l.u(image+4)&1); seen.add(key)
            dx,dy,w,h,o=index[key]
            x,y=x+dx,y+dy
            a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            rgb,alpha=a[...,2::-1],a[...,3:]
            if hd==2:
                alpha=(alpha>220)*127.5
                rgb=alpha*.55
        else:
            w,h,buf,_,_=l.sprite(image)
            a=np.frombuffer(buf,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            rgb,alpha=pal[a]*(a[...,None]>0),(a[...,None]!=0)*255
        h,w=rgb.shape[:2]
        a,b,c,e=max(-y,0),max(-x,0),min(h,H-y),min(w,W-x)
        rgb,alpha=rgb[a:c,b:e],alpha[a:c,b:e]
        dst=tile[y+a:y+c,x+b:x+e]
        dst[:]=np.minimum(255,rgb+dst*(1-alpha/255))
    first=lambda t,d: l.u(l.u(base+t+4*d)+4)
    def sample(d,hd):
        tile=np.full((H,W,3),(207,175,125),np.uint8)
        layer(tile,first(IDLE,d),136,122,hd)
        x,y=(attachments()[d]*4).astype(int)
        layer(tile,first(GUN,d),136+x,122+y,hd)
        return tile
    if STEP in ('outline','compare'):
        block=STEP=='outline'
        sheet=bitmap(out/(NAME+('_block' if block else '_preview')+'.png'))
        row=[]; raw=[]
        for i,d in enumerate([0,4,8,6,12] if block else [0,4,8,6]):
            x=368*i+48
            q=sheet[38:38+H,x:x+W]
            r=sample(d,0)
            a=q[...,3:]/255
            raw.append(r)
            row.append((q[...,2::-1]*(.5 if block else 1)*a+(r if block else [207,175,125])*(1-a*(.5 if block else 1))).astype(np.uint8))
        result=np.vstack([np.hstack(raw),np.hstack(row)])
        if block: save('outline',result)
        else:
            goal=bitmap(DESIGN/'gameview.png',744)[:496,:,:3][:,:,::-1]
            board=np.hstack([goal,result])
            foot=np.full((70,board.shape[1],3),(207,175,125),np.uint8)
            foot[4:66,800:1368]=result.reshape(2,H//4,4,4*W//4,4,3).mean((2,4)).transpose(1,0,2,3).reshape(62,568,3)
            save('comparison',np.vstack([board,foot]))
            other=bitmap(DESIGN.parent/'anaconda_tank/check.jpg')[...,:3][...,::-1]
            ref=bitmap(DESIGN/'gameview.png',1120)[...,:3][...,::-1]
            zoom=[]
            for i,d in [(1,4),(3,6)]:
                x=264+d%3*528
                y=240 if d==4 else 456
                pair=np.hstack([other[y+11:y+205,x+12:x+252],row[i][25:219,16:256]])
                zoom.append(pair.repeat(3,0).repeat(3,1))
            display=np.full((1164,2120,3),223,np.uint8)
            display[:len(ref),:680]=ref[:,:680]
            display[len(ref):len(ref)+388,:600]=np.hstack([row[0][12:206,42:242],row[2][12:206,42:242]])[:,50:350].repeat(2,0).repeat(2,1)
            display[:,680:]=np.vstack(zoom)
            save('review',display)
        return
    cases=[(d,d) for d in range(16)]+[(4,8),(2,14)]
    tiles=[]
    def add(draw,ground):
        for hd in (0,1):
            t=np.empty((H,W,3),np.uint8); t[:]=ground; draw(t,hd); tiles.append(t)
    for i,(d,g) in enumerate(cases):
        def tank(t,hd):
            f=first(IDLE,d); layer(t,f,136,122,hd)
            x,y=(q//64 for q in struct.unpack_from('<ii',l.d,l.u(f+24)+4))
            layer(t,first(GUN,g),136+x,122+y,hd)
        add(tank,(207,175,125) if i%2 else (194,158,109))
    grid=np.vstack([np.hstack([t[:240,4:268] for t in tiles[i:i+6]]) for i in range(0,36,6)])
    effects=np.full((160,1584,3),(150,128,96),np.uint8)
    frames=[first(BALL,d) for d in range(16)]+[l.u(base+STAR+4+4*f) for f in range(4)]
    for i,frame in enumerate(frames):
        ox,oy=struct.unpack_from('<ii',l.d,frame)
        w,h,p,*_=l.sprite(l.u(frame+12))
        y,x=np.nonzero(np.frombuffer(p,np.uint8).reshape(h,w))
        for hd in (0,1):
            t=np.full((H,W,3),(150,128,96),np.uint8)
            layer(t,frame,140+4*ox-2*(x.min()+x.max()+1),124+4*oy-2*(y.min()+y.max()+1),hd)
            effects[hd*80:hd*80+80,2+i*79:2+i*79+79]=t[44:204,61:219].reshape(80,2,79,2,3).mean((1,3))
    for d in range(16):
        assert l.u(first(MOVE,d)+12)==l.u(first(IDLE,d)+12)
    assert seen==set(index)
    print('sprites',count,'shown',len(seen))
    save('check',np.vstack([grid,effects]))
    pair=[bitmap(f,760)[...,:3][...,::-1] for f in (out/'queue/plasma_tank-v2.jpg',DESIGN/'check.jpg')]
    height=max(map(len,pair))
    side=np.full((height,1520,3),128,np.uint8)
    for i,q in enumerate(pair): side[:len(q),760*i:760*i+760]=q
    K.png(str(out/(NAME+'_pair.png')),1520,height,side.tobytes())
    old=(out/'queue/plasma_tank-v1.hds').read_bytes()
    assert len(data)<=1.5*len(old)
    def records(buf):
        return {r[:4]:r[4:] for i in range(struct.unpack_from('<I',buf,12)[0])
                for r in [struct.unpack_from('<4I4iI',buf,20+36*i)]}
    prev=records(old)
    assert prev.keys()==index.keys()
    def payload(buf,record):
        dx,dy,w,h,start=record
        return buf[start:start+w*h*5]
    for key in list(index)[32:]:
        assert prev[key][:4]==index[key][:4] and payload(old,prev[key])==payload(data,index[key])
    print('unchanged effects',len(index)-32,'size ratio',len(data)/len(old))
    for d,target in enumerate(attachments()):
        angle=d*math.pi/8
        projected=np.array(standing(d))+[-AFT*math.sin(angle),AFT*math.cos(angle)*SE-RING*CE]
        err=np.linalg.norm(projected-target)
        assert err<=1
        print('%02d bearing %.3f'% (d,err))
    # Check the exposed channel independently of the brighter tip and sockets.
    core_counts=[]
    team_pixels=solid=0
    for t in (IDLE,GUN):
        for d in range(16):
            frame=first(t,d)
            ox,oy=struct.unpack_from('<ii',l.d,frame)
            image=l.u(frame+12)
            w,h,v=K.raw_hash(l,image)
            dx,dy,w,h,o=index[v,w,h,l.u(image+4)&1]
            b,g,r,a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4).astype(float).transpose(2,0,1)
            mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w)
            solid+=np.count_nonzero(a>242)
            team_pixels+=np.count_nonzero((mask>128)&(a>242))
            cyan_px=(g>78)&(g-r>38)&(g>b*.67)&(b>r+42)
            assert not mask[cyan_px].any()
            if t==GUN:
                y,x=np.mgrid[:h,:w]
                angle=d*math.pi/8
                along=((x+dx-4*ox+.5)*math.sin(angle)-(y+dy-4*oy+.5+4*CE)*math.cos(angle))/4
                core_counts.append(np.count_nonzero(cyan_px&(along>15.6)&(along<28)))
    print('unmasked core pixels',list(map(int,core_counts)),'team %.1f%%'%(100*team_pixels/solid))
    assert min(core_counts)>0
    new=[sample(d,1) for d in range(16)]
    orig=[sample(d,0) for d in range(16)]
    dims=[0,4,8,6,12]
    overlays=[]
    for d in dims:
        t=orig[d].copy()
        layer(t,first(IDLE,d),136,122,2)
        x,y=(attachments()[d]*4).astype(int)
        layer(t,first(GUN,d),136+x,122+y,2)
        overlays.append(t)
    save('outline',np.vstack([np.hstack([orig[d] for d in dims]),np.hstack(overlays)]))
    prior=(out/'queue/plasma_tank-v2.hds').read_bytes()
    previous=records(prior)
    for key in list(index)[32:]:
        assert previous[key][:4]==index[key][:4] and payload(prior,previous[key])==payload(data,index[key])
    data,index=prior,previous
    former=[sample(d,1) for d in range(16)]
    def small(img):
        return img.reshape(H//4,4,W//4,4,3).mean((1,3)).astype(np.uint8)
    def strip(group,dirs):
        return np.hstack([small(group[d]) for d in dirs])
    right=np.vstack([np.hstack([new[i][0:232,12:268] for i in pair]) for pair in ((4,6),(8,0))])
    right=right.repeat(4,0).repeat(4,1)
    goal=bitmap(DESIGN/'gameview.png',2048)[...,:3][...,::-1]
    left=np.full_like(right,(207,175,125))
    left[:len(goal)]=goal
    for j,group in enumerate([orig,former,new]):
        left[1430+j*124:1492+j*124,740:1308]=strip(group,range(0,16,2))
    def rows(parity):
        return np.vstack([np.hstack([group[d][:234,10:266] for d in range(parity,16,2)])
                          for group in (orig,former,new)])
    save('wasteland',np.vstack([np.hstack([left,right]),np.hstack([rows(0),rows(1)])]))


if STEP in ('check','outline','compare'): check()
