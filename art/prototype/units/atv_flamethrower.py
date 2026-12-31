"""Queued Blender steps: preview, hull, lance, pack. Run check with Blender Python."""
import os, sys, math, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "atv_flamethrower"
DESIGN = K.R + "art/design/" + NAME + "/"
STEP = sys.argv[-1]
CELL, ANCHOR = (76, 68), (33, 38)
MOBD, GUN, IDLE, MOVE = 24, 768, 896, 1024
if __name__=="__main__" and STEP != "check":
    from common import bpy, PX, SE, Matrix, reset, ground, mesh_object, camera, render, OUT
    from vehicles import Mesh, place, wheel, Sheet, grid_faces
    from hdpack import Pack, load

from math import cos, sin, pi
import subprocess

OUT = K.R+"art/prototype/out/"
PREFIX = OUT+NAME+"_"
DETAIL=True
DIRS = [0,4,8,6,12]
L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
BASE = L.tab("MOBD")[MOBD]


def source(t,d,f=0):
    return L.u(L.u(BASE+t+d*4)+4+4*f)


def offset(d,row):
    f = row ^ int(8<=d<=12 or d>=14)
    return np.array(struct.unpack_from("<ii",L.d,L.u(source(MOVE,d,f)+24)+4))/256


def jpg(name,a):
    path = PREFIX+name+".png"
    K.png(path,a.shape[1],a.shape[0],a.astype(np.uint8).tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","95",path,
                    "--out",DESIGN+name+".jpg"],check=True)


def outline():
    pal=np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    im=load(PREFIX+"outline.png",1,1)
    rows=[]
    for i,d in enumerate(DIRS):
        x,y,_,p=struct.unpack_from("<4i",L.d,source(IDLE,d))
        w,h,raw,*_=L.sprite(p)
        a=np.frombuffer(raw,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        bg=np.full((272,304,3),[198,167,118],float)
        mask=(a>0)&(a!=177)
        X,Y=(33-x)*4,(38-y)*4
        bg[Y:Y+h*4,X:X+w*4][mask]=pal[a[mask]]
        c=im[:,304*i:304*(i+1)]
        model=bg*0+np.where(c[:,:,3:4]>=128,c[:,:,2::-1],(198,167,118))
        rows.append(np.hstack([q[32:212,26:242] for q in (bg,(model+bg)/2,model)]))
    jpg("outline",np.vstack(rows).repeat(2,0).repeat(2,1))


def block():
    m=Mesh()
    grey=(.21,)*3
    v=[]
    for y,w,z,h in [(-20.5,5.8,5.6,7.6),(-16,8,4,9),(-12,8.4,3,10),(14,8.4,4,10)]:
        v.extend([(-w,y,z),(-w,y,h),(w,y,h),(w,y,z)])
    m.add(v,grid_faces(4,4),grey)
    m.tube([(0,y,9.65) for y in (-16,-13,12,15,18,19)], [2,6,6.5,7.6,5,2],grey,32)
    for s in (-1,1):
        for y in (-10,0,10):
            m.tube([(s*x,y,4.9) for x in (9,10,15.6,17.4)],[2.5,4.9,4.9,2.5],grey,32)
    m.out("block",Matrix.Scale(PX,4),.8)



BLUE=(.016,.068,.255)
EDGE=(.031,.106,.365)
IRON=(.085,.079,.074)
BLACK=(.018,.016,.016)
STEEL=(.239,.226,.21)
RIM=(.35,.332,.31)
RUST=(.145,.054,.022)
BELT=(.109,.044,.021)


def drum(m,sections,color,sheet=None,section=0):
    """Lathe the salvaged shells. Sample the sheet along the crown, avoiding the straps."""
    n=72
    v,c=[],[]
    for y,r in sections:
        a=np.arange(n)*2*pi/n
        x,z=r*np.sin(a),r*np.cos(a)
        if sheet is not None:
            tx=np.interp(y,[-16,-9,-2,5,12,19],[890,758,646,520,403,307])
            patch=sheet.get(tx,655+x*16)
            if section==4:
                patch=sheet.get(260-(y-12)*14,655+x*14)
            light=patch.mean(-1)
            factor=np.clip(.89+(light-(.37 if section==4 else .56))*1.65,.54,1.36)
            col=factor[:,None]*color
            if section==4:
                chips=(patch[:,0]>patch[:,2]*.96)&(light>.31)
                col[chips & (y<17.7)]=np.array(IRON)*1.5
                col[chips & (y>=17.7)]=BLUE
                # Staggered sheets wrapped over the tail, with a lap joint.
                seam=y-15.38-.48*np.cos(3*a)
                col[seam>0]*=(.84,.89,.98)
                col[(a>4.93)&(seam<0)]*= (1.82,1.33,1.07)
                col[abs(seam)<.23]=(.034,.029,.025)
                for t,b,w in [(.72,15.1,1.5),(-.48,15.8,1.12),(1.51,13,1.35),(-1.3,17.4,1.22),(.08,13.2,.89)]:
                    dist=((np.sin((a-t)/2)*14)**2+((y-b)*1.72)**2)**.5
                    edge=w*(1+.29*np.sin(34*a+y*5)+.12*np.cos(11*y))
                    col[dist<edge*1.23]=RUST
                    col[dist<edge]=(.24,.184,.135)
            else:
                # A shallow dent in a different place on each donor shell.
                dent=np.exp(-((x-[-3,4,-4,2][section])/1.8)**2-((y-[-12,-5,2,9][section])/1.52)**2)
                z-=.79*dent
                col*=1.17
                col*=1-.53*dent[:,None]
                lip=min(y+16-section*7, -9+section*7-y)
                col*=np.clip(.38+.51*lip,.46,1)
                oil=np.exp(-((x-[2,-2,3,-1][section])/1.37)**2-((lip-.63)/1.18)**2)
                col*=1-.69*oil[:,None]
                col[(patch[:,0]-patch[:,2]>.185)&(light<.53)]=RUST
            c.extend(col)
        v.extend(zip(x,np.full(n,y),9.65+z))
    m.add(v,grid_faces(len(sections),n),c or color)


def tires(frame,sheet):
    m=Mesh()
    for s in (-1,1):
        for y in (-10,0,10):
            first=len(m.v)
            special=s==1 and y==0
            wheel(m,sheet,(288,302),100,s*266,78,y*20.4,0,12 if special else 16,
                  tread=(.054,.05,.046))
            for i in (-2,-3):
                m.c[i]=np.clip(m.c[i]*.74,.012,.23)
            n=len(m.c[-1])//6
            v=m.v[-1].reshape(6,n,3)
            t=m.c[-1].reshape(6,n,3).copy()
            rng=np.random.default_rng(y+30+s)
            for j in range(6):
                dust=np.repeat(rng.uniform(0,1,n//6)**3,6)
                t[j]*=1+dust[:,None]*(1.65,1.12,.61)
                # Dry earth trapped against the tread shoulders.
                if j in (0,1,4,5):
                    phase=np.arange(n)*2*pi/n+y+s
                    t[j]+=np.maximum(0,np.cos(phase*3)+.42*np.sin(phase*7))[:,None]*(.047,.031,.016)
            # Round both shoulders and cut deep channels between tread blocks.
            for j in range(6):
                radius=np.linalg.norm(v[j,:,1:]-[y*20.4,100],axis=1)
                groove=radius<92 if j in (0,5) else radius<96
                t[j,groove]*=.28
                t[j,~groove]*=1.28
                v[j,:,1:]=[y*20.4,100]+(v[j,:,1:]-[y*20.4,100])*(1-.06*groove[:,None])
            m.c[-1]=t.reshape(-1,3)
            for v in m.v[first:]:
                v[:]=v/20
                q=v[:,1:]-[y*1.02,5]
                q*=.965
                q*=1-.125*np.clip((abs(v[:,0]-s*13.3)-2.1)/1.8,0,1)[:,None]**2
                v[:,1:]=q+[y*1.02,5]
                if special and len(v)==6*n:
                    q=v[:,1:]-[y*1.02,5]
                    angle=.38*(1-abs(v[:,0]-s*13.3)/3.9)
                    q2=q[:,0]*np.cos(angle)-q[:,1]*np.sin(angle)
                    v[:,2]=5+q[:,1]*np.cos(angle)+q[:,0]*np.sin(angle)
                    v[:,1]=y*1.02+q2
            Y=1.02*y
            for r,a,b,col in [(2.65,15,16.55,IRON),(2.35,16.5,17.15,RIM),
                              (1.7,17.12,17.27,IRON),(1.52,17.25,17.65,STEEL)]:
                m.tube([(s*a,Y,5),(s*b,Y,5)],r,col,24)
            for i in range(8):
                a=i*pi/4
                u,z=Y+2*cos(a),5+2*sin(a)
                m.tube([(16.95*s,u,z),(17.32*s,u,z)],.24,RUST if i%3==0 else IRON,6)
            for v in m.v[first:]:
                center=np.array([0,Y,5])
                v[:]=(v-center)@np.array(Matrix.Rotation(-frame*.29,3,"X")).T+center-[0,0,.175]
    m.out("rubber",Matrix.Scale(PX,4),.86)



def repairs(m,p):
    # Riveted salvage patch, following the tank curvature, plus strap buckle.
    def curved(a,b,angle,span,r,col):
        v=[]
        for t in np.linspace(angle-span,angle+span,10):
            v.extend((k*sin(t),y,9.65+k*cos(t)) for y,k in
                     [(a,r-.19),(a,r+.13),(b,r+.13),(b,r-.19)])
        p.add(v,grid_faces(10,4),col)
    for a,b,t,r in [(-13.62,-11.5,.66,6.03),(5.94,9.73,-.71,6.55),(-7.91,-4.41,-.87,6.26)]:
        curved(a,b,t,.31,r,IRON)
        curved(a+.17,b-.17,t,.28,r+.13,(.162,.157,.151))
        for sign in (-1,1):
            q=t+sign*.2
            for y in (a+.48,b-.48):
                m.tube([(k*sin(q),y,9.65+k*cos(q)) for k in (r+.19,r+.45)],.22,RIM,7)
    def strap_point(t,y):
        return (6.49*sin(t),y,9.65+6.49*cos(t))
    m.tube([strap_point(t,y) for t,y in [(.44,-11.23),(.87,-11.23),(.87,-9.17),(.44,-9.17),(.44,-11.23)]],.184,RIM,8)
    for t in (-.79,-.53,-.27,0,.26):
        m.tube([(k*sin(t),-10.2,9.65+k*cos(t)) for k in (6.2,6.39)],.173,BLACK)
    # Oblong flaked edges and oxidised spots on the lips of the side channels.
    rng=np.random.default_rng(780)
    def scuff(x,y,z,dx,dy,c):
        ring=[(x+dx*cos(q)*rng.uniform(.62,1.2),y+dy*sin(q)*rng.uniform(.65,1.25),z)
              for q in np.arange(11)*2*pi/11]
        m.add(ring,[tuple(range(len(ring)))],c)
    worn=(.255,.195,.15)
    def flake(surface,u,v,w,h,colour):
        # Two ragged layers of exposed metal, tied to the local plate coordinates.
        path=[(w*x,h*y) for x,y in [(-1,-.25),(-.6,-.36),(-.8,-.86),(-.18,-.69),
              (.15,-1),(.32,-.52),(.84,-.66),(1,.14),(.62,.24),(.78,.78),(.06,.56),(-.5,1),(-.43,.37)]]
        for k,z,c in [(1,.034,RUST),(.76,.058,colour)]:
            pts=[surface(u+k*x,v+k*y,z) for x,y in path]
            p.add(pts,[tuple(range(len(pts)))],c)
    for s in (-1,1):
        top=lambda x,y,h:(s*x,y,10.88+h)
        side=lambda y,z,h:(s*(8.97+h),y,z)
        for y in ([-12.6,-8.95,6.3,11.7] if s<0 else [-13.1,-9.7,-4.6,2.45,8,12.7]):
            flake(top,8.25,y,.78,1.32,worn)
            flake(side,y-.28,10.18,1.12,.78,IRON)
        for y in (-13.45,-7.15,4.85,12.96):
            flake(top,7.61,y,.97,.75,(.125,.056,.025))
            flake(side,y,9.69,.48,1.31,RUST)
        nose=lambda x,y,h:(s*(x+np.interp(y,[-20.6,-19.2,-18,-17.4,-16.7,-14],[5.97,6.5,7,7.1,7.25,7.6])),y,
                       np.interp(y,[-20.6,-19.2,-18,-17.4,-16.7,-14],[9.35,9.6,9.9,10,10.3,10.65])+h)
        flake(nose,.48,-19.26,.77,1.35,worn)
        flake(nose,-.61,-16.65,.64,1.43,IRON)
        flake(lambda x,z,h:(s*x,-20.6-h,z),6.46,8.15,.72,1.27,worn)
        flake(lambda x,z,h:(s*x,-20.55-h,z),3.95,5.35,1.6,.54,worn)
        scuff(4*s,-18.6,9.365,.85,.71,RUST)
        cheek=lambda y,z,h:(s*(1.22+h+np.interp(y,[-20.6,-19.2,-18,-17.4,-16.7,-14],
                               [5.97,6.5,7,7.1,7.25,7.6])),y,z)
        flake(cheek,-19.65,8.48,1.04,1.13,worn)
        flake(cheek,-16.12,9.62,1.78,.61,IRON)
        flake(cheek,-17.88,7.68,.63,.84,RUST)
        # Torn return flange, folded outward at the missing corner.
        if s<0:
            p.add([(-7.27,-20.6,8.76),(-7.95,-18.72,9.1),(-8.42,-18.18,7.4),
                   (-8.75,-19.38,6.64),(-8.19,-19.21,7.65),(-8.46,-20.43,6.95)],
                  [(0,1,4),(1,2,3,4),(0,4,5)],[EDGE,BLUE,IRON,worn,BLUE,IRON])
            flake(top,7.47,-3.2,.89,1.95,IRON)
            flake(top,8.2,1.33,.76,1.43,worn)
            flake(side,-4.8,9.49,2.32,.84,IRON)
        else:
            flake(side,-11,8.87,1.79,.67,worn)
    for x,y in [(1,-17.77),(1.56,-18.12),(-2.83,-16.82)]:
        scuff(x,y,9.371,.79,.63,(.026,.023,.022))



def hull(frame,sheet):
    tires(frame,sheet)
    p,m=Mesh(),Mesh()
    box,pipe=p.box,m.tube
    W=Matrix.Translation((0,0,-frame*1.65*PX))@Matrix.Scale(PX,4)
    box((-7.9,-16.8,3.3),(7.9,14,9.7),(.024,.021,.019))
    for y in (-10.2,0,10.2):
        pipe([(-12,y,5.4),(12,y,5.4)],1.55,IRON)
    # Front grille and torn side plates.
    box((-5.8,-20,5.25),(5.8,-15.6,9),BLACK)
    box((-6,-19.95,8.85),(6,-14,9.35),IRON)
    for z in (6.2,7.35,8.5):
        box((-5.8,-20.28,z),(5.8,-19.8,z+.36),(.126,.12,.108))
    # The front sill has a bent lip and a missing piece by the left tow eye.
    v=[]
    for x,y,z in [(-6.7,-20.1,5.2),(-5,-20.55,4.85),(-2,-20.55,4.85),
                  (-1.6,-19.8,5.3),(-1,-20.26,5.1),(.38,-20.62,4.75),
                  (5,-20.55,4.85),(6.7,-20.84,4.7)]:
        v.extend([(x,y,z),(x,-19,z),(x,-19,5.87),(x,y,5.87)])
    p.add(v,grid_faces(len(v)//4,4),BLUE)
    for x in (-5.52,4.87):
        pipe([(x,-20.18,5.55),(x,-21.14,5.19),(x,-21.12,4.43),(x,-19.7,4.6)],.27,IRON,8)
    for s in (-1,1):
        v=[]
        for y,x,b,h in [(-20.6,5.97,6.8 if s<0 else 5.1,9.35),(-20.1,6.14,5.6,9.43),(-19.72,6.34,7.46 if s<0 else 5.1,9.5),(-19.2,6.5,4.9,9.6),(-18,7,7 if s==1 else 5,9.9),
                        (-17.4,7.1,5.8,10),(-16.7,7.25,7.5,10.3),(-14,7.6,6.4,10.65)]:
            v.extend([(s*(x+u),y,z) for u,z in [(-1.2,b),(-1.2,h),(1.22,h),(1.22,b)]])
        faces=grid_faces(len(v)//4,4)
        p.add(v,faces if s==1 else [q[::-1] for q in faces],BLUE)
        for i,(a,b) in enumerate([(-14.3,-8),(-8,4),(4,13.9)]):
            col=RUST if s<0 and i==1 else [EDGE,BLUE,(.026,.082,.264)][i]
            x=s*7.7
            box((x-1.22,a,8.25),(x+1.22,b,10.38),BLACK)
            box((x-1.27,a,8.25),(x+1.27,b-.42,10.88),col)
            for y in (a+.85,b-.94):
                pipe([(x,y,10.85),(x,y,11.09)],.41,IRON,6)
                pipe([(x,y,11),(x,y,11.23)],.24,RIM,6)
        for y in (-5,5):
            pipe([(s*7,y,6.8),(s*9.5,y,6.8)],.99,RUST)
        pipe([(s*4,-18.55,9.24),(s*4,-18.55,9.53)],.44,STEEL,6)
    drum(m,[(-16,3.6),(-14,5.3),(12,6.2)],IRON)
    for i,(a,b,r,col) in enumerate([(-16,-9,6,(.27,.257,.24)),(-9,-2,6.25,(.18,.174,.17)),
                                    (-2,5,6.42,(.31,.30,.284)),(5,12,6.53,(.221,.219,.214))]):
        stations=[(a+.19,r-.54)]
        for y in np.linspace(a+.43,b-.43,25):
            stations.append((y,r-max(0,-13-y)*.63))
        stations.append((b-.19,r-.48))
        drum(m,stations,col,sheet,i)
    drum(m,[(y,np.interp(y,[11.5,12,14,15.5,17,18.4,19],[6.65,7.35,7.48,7.22,6.28,4.24,1.22]))
            for y in np.linspace(11.5,19,34)],BLUE,sheet,4)
    for y,r in [(-9,6.26),(-2,6.44),(5,6.55)]:
        drum(m,[(y-.49,r-.18),(y-.35,r+.08),(y+.35,r+.08),(y+.5,r-.13)],(.046,.039,.034))
        drum(m,[(y+.14,r+.102),(y+.29,r+.102)],(.21,.169,.122))
    drum(m,[(-10.98,6.05),(-10.86,6.32),(-9.48,6.32),(-9.38,6.05)],BELT)
    for y in (-10.99,-9.43):
        drum(m,[(y,6.33),(y+.13,6.33)],(.235,.108,.052))
    # A linked chain draped over the lip of the end cap.
    for i,a in enumerate(np.linspace(-1.54,1.54,21)):
        path=[]
        for b in np.linspace(0,2*pi,13):
            angle=a+.112*cos(b)
            r=7.69+(i%2)*.49*sin(b)
            path.append((r*sin(angle),12.45+(1-i%2)*.52*sin(b),9.65+r*cos(angle)))
        pipe(path,.267,(.108,.062,.032) if i%2 else (.29,.184,.108),8)
    # Rolled fire blanket, edge of the canvas and two leather ties.
    def roll(a,b,r,c):
        pipe([(7.62,a,12.18),(7.62,b,12.18)],r,c,18)
    roll(-1.9,6.55,1.53,(.29,.163,.071))
    for i in range(4):
        roll(-2.04-i*.06,-1.88,1.36-i*.32,[BELT,(.29,.16,.064)][i%2])
    for y in (-.65,4.52):
        roll(y,y+.78,1.68,BELT)
        box((7.3,y,13.78),(8,y+.78,14.02),STEEL)
    box((6.36,-5.25,10.82),(8.91,-2.23,13.3),(.122,.103,.061))
    box((6.27,-5.28,12.72),(9.08,-2.17,13.52),(.17,.138,.074))
    if DETAIL:
        repairs(m,p)
    p.out("plates",W,.72,.15,False,.14)
    m.out("dished",W,.73,.24)


def lance():
    m,p=Mesh(),Mesh()
    pipe=m.tube
    pipe([(0,0,-1.5),(0,0,2.9)],1.48,IRON,24)
    pipe([(0,0,-.23),(0,0,.64)],1.97,BLACK,24)
    def barrel(ys,rs,c):
        pipe([(0,y,3.55) for y in ys],rs,c,28)
    barrel([-17,-14,-11,-5,1,6,7.5,8.3],[.63,.78,.94,1.07,1.31,1.28,1.08,.68],(.104,.093,.082))
    for y,r in [(-14,.99),(-11,1.15),(-2.4,1.38),(4.7,1.48),(6.2,1.39)]:
        barrel([y-.46,y-.32,y+.33,y+.42],[r-.18,r,r,r-.18],BLACK)
        barrel([y-.23,y+.03],r+.04,STEEL)
    for s in (-1,1):
        pipe([(s*1.45,0,.33),(s*1.34,0,3.57)],.37,IRON)
        pipe([(s*1.33,0,3.54),(s*1.85,0,3.54)],.46,STEEL,8)
        for y in (-9,-6.7,-4.4):
            p.box((s*.56-.13,y,4.21),(s*.56+.13,y+1.45,4.48),BLACK)
    # Return the profile along the bore, with a recessed black interior.
    v=[]
    for y,r in [(-16,.84),(-19.9,.68),(-21,.74),(-21,.46),(-17,.41)]:
        v.extend((r*sin(a),y,3.55+r*cos(a)) for a in np.arange(24)*pi/12)
    m.add(v,[q[::-1] for q in grid_faces(5,24,False)],np.repeat([IRON,BLACK,BLACK,BLACK,(.003,)*3],24,axis=0))
    # The flexible supply arches back to the rotating collar.
    pipe([(0,7.7,3.57),(.8,8.23,3.36),(2.12,8.1,3.13),(3.26,7.15,2.6),
          (3.53,5.16,1.71),(2.92,3.22,1.18),(1.8,1.31,.5)],.44,(.034,.023,.017),12)
    for y in (4.5,5.65,6.64):
        x=np.interp(y,[4,5,7],[3.16,3.53,3.26])
        z=np.interp(y,[4,5,7],[1.4,1.71,2.6])
        pipe([(x,y,z),(x,y+.24,z+.11)],.51,IRON)
    m.out("lance",Matrix.Scale(PX,4),.68,.31).visible_shadow=False
    p.out("vents",Matrix.Scale(PX,4),.74,.15,False,.12).visible_shadow=False


def bearing(d,row):
    # The legacy attachment points are rounded independently for every frame.
    angle=d*pi/8
    z=16.25-row*1.65
    dy=2.45
    center=np.array([-dy*sin(angle),dy*cos(angle)*SE-1.35-z*cos(math.radians(50))])
    delta=offset(d,row)-center
    return delta


def pivot():
    m=Mesh()
    for r,z,k,c in [(2.66,-2,-.68,IRON),(2.38,-.7,-.2,STEEL),(2.08,-.2,0,BLACK)]:
        m.tube([(0,0,z),(0,0,k)],r,c,32)
    for a in np.arange(10)*pi/5:
        x,y=2.24*cos(a),2.24*sin(a)
        m.tube([(x,y,-.4),(x,y,.03)],.23,RIM,6)
    m.out("bearing",Matrix.Scale(PX,4),.67,.27)


def preview_board():
    c=load(PREFIX+"preview.png",1.12,1.12)
    solid=(c[...,3]>242)&(c[...,:3].max(-1)>25)
    print("preview luminance", np.mean(c[solid][:,2::-1]@[.299,.587,.114])/255)
    print("preview blue", c[solid&(c[...,4]>128)][:,2::-1].mean(0))
    a=np.clip(c[...,2::-1]+(1-c[...,3:4]/255)*[198,167,118],0,255)
    row=np.hstack([a[24:228,304*i+28:304*i+244] for i in range(4)])
    board=np.vstack([np.vstack(np.split(row,2,axis=1)).repeat(2,0).repeat(2,1),row])
    K.png(PREFIX+"sample.png",board.shape[1],len(board),board.astype(np.uint8).tobytes())


def proof():
    """Composite by original frame anchors, also for independently rotated weapons."""
    def read(path):
        data=open(path,"rb").read()
        recs={}
        for i in range(struct.unpack_from("<I",data,12)[0]):
            r=struct.unpack_from("<4I4iI",data,20+i*36)
            recs[r[:4]]=r[4:]
        return data,recs
    before=PREFIX+"pass1.hds"
    new=read(K.R+"bin/HD/"+NAME+".hds")
    old=read(before) if os.path.exists(before) else None
    pal=np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    def pair(d,pack,t=IDLE,f=0,gun=None):
        bg=np.full((264,296,3),[198,167,118],np.uint8)
        ptr=source(t,d,f)
        u,v=struct.unpack_from("<ii",L.d,L.u(ptr+24)+4)
        for p,x,y in [(ptr,148,166),(source(GUN,d if gun is None else gun),148+u//64,166+v//64)]:
            ox,oy,_,im=struct.unpack_from("<4i",L.d,p)
            x-=4*ox
            y-=4*oy
            if pack is None:
                w,h,raw,*_=L.sprite(im)
                a=np.frombuffer(raw,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
                bg[y:y+h*4,x:x+w*4][a>0]=pal[a[a>0]]
            else:
                data,records=pack
                w,h,v=K.raw_hash(L,im)
                dx,dy,w,h,pos=records[v,w,h,L.u(im+4)&1]
                px=np.frombuffer(data,np.uint8,w*h*4,pos).reshape(h,w,4)
                clip=bg[y+dy:y+dy+h,x+dx:x+dx+w]
                px=px[:len(clip),:clip.shape[1]]
                clip[:]=np.clip(px[...,2::-1]+clip*(1-px[...,3:]/255.),0,255)
        return bg[30:242,44:260]
    def enlarge(a):
        return a.repeat(4,0).repeat(4,1)
    for i in range(16):
        arr=[pair(i,new),pair(i,new,MOVE,0),pair(i,new,MOVE,1),pair(i,new,gun=(i+4)%16)]
        a=enlarge(np.vstack([np.hstack(arr[:2]),np.hstack(arr[2:])]))
        K.png(PREFIX+"audit%d.png"%i,a.shape[1],len(a),a.tobytes())
    dirs=[0,4,6,8]
    right=enlarge(np.vstack([np.hstack([pair(d,new) for d in dirs[i:i+2]]) for i in (0,2)]))
    left=np.full((len(right),1536,3),[198,167,118],np.uint8)
    left[:1024]=load(DESIGN+"gameview.png",1,1)[...,2::-1]
    for i,p in enumerate((old,new)):
        left[1040+i*216:1252+i*216,336:1200]=np.hstack([pair(d,p) for d in dirs])
    if os.path.exists(DESIGN+"check-pass1.jpg"):
        checks=[load(DESIGN+n+".jpg",1,1)[...,2::-1] for n in ("check-pass1","check")]
        side=np.hstack(checks)
        K.png(PREFIX+"checks.png",side.shape[1],len(side),side.tobytes())
    jpg("wasteland",np.hstack([left,right]))
    jpg("comparison",np.vstack([np.hstack([pair(d,p) for d in range(0,16,2)]) for p in (None,old,new)]))



def paint_source():
    # Only interior samples are used. No background expansion or soft copy needed.
    im=bpy.data.images.load(DESIGN+"sheet.png")
    w,h=im.size
    pixels=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(pixels)
    sheet=Sheet.__new__(Sheet)
    sheet.a=pixels.reshape(h,w,4)[::-1,:,:3]
    return sheet


def draw(step):
    sc = reset()
    sc.cycles.denoising_input_passes="RGB_ALBEDO_NORMAL"
    preview = step in ("preview","outline")
    dirs = DIRS if preview else range(16)
    cw,ch = CELL
    ax,ay = ANCHOR
    rows = 1 if preview or step=="lance" else 2
    if step != "lance":
        sheet = None if step=="outline" else paint_source()
    for row in range(rows):
        def spots(gun=False):
            for i,d in enumerate(dirs):
                a = d*math.pi/8
                x,y = cw*i+ax,ch*row+ay-(0 if gun else 1.35)
                z=0
                if gun and step!="lance":
                    delta=bearing(d,row)
                    u,v=offset(d,row)
                    if not preview:
                        # Check the actual projection of the pivot after placing it.
                        at=ground(u,v,(16.25-row*1.65)*PX)
                        error=np.linalg.norm([at.x/PX-u,(-at.y*SE-at.z*cos(math.radians(50)))/PX-v])
                        print("bearing %02d row %d correction %.2f error %.4f"%(d,row,np.linalg.norm(delta),error))
                        assert error<.01
                    x+=u
                    y+=v
                    z=(16.25-row*1.65)*PX
                yield math.pi-a,ground(x,y,z)
        if step != "lance":
            place(block if step=="outline" else lambda: hull(row,sheet), list(spots()))
        if step not in ("outline","lance"):
            place(pivot,list(spots(True)))
        if step not in ("hull","outline"):
            place(lance,list(spots(True)))
    w,h = len(dirs)*cw,rows*ch
    if step not in ("lance","outline"):
        X,Y = w*PX+20,-h*PX/SE-20
        mesh_object("ground",[(-20,Y,0),(X,Y,0),(X,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,NAME+"_"+step+".png",4 if preview else 10,transparent=True)


def pack():
    p = Pack()
    for part in ("hull","lance"):
        img = load(os.path.join(OUT,NAME+"_"+part+".png"),vivid=1.12,contrast=1.12)
        for d in range(16):
            if part=="lance":
                frames = [(GUN,0,0)]
            else:
                # Idle uses the higher suspension position, which changes frame at south.
                low = int(8<=d<=12 or d>=14)
                frames = [(MOVE,0,low),(MOVE,1,1-low),(IDLE,0,0)]
            for table,f,row in frames:
                p.add(part,MOBD,table+4*d,d,f,img,d,row,CELL,ANCHOR)
    p.save(NAME)


def check():
    """Reconstruct both layers using the game's offsets and the KHDS directory."""
    import subprocess
    L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1],np.uint8)
    base = L.tab("MOBD")[MOBD]
    data = open(K.R+"bin/HD/"+NAME+".hds","rb").read()
    magic,version,scale,count,_ = struct.unpack_from("<4s4I",data)
    assert (magic,version,scale)==(b"KHDS",1,4)
    records = {}
    for i in range(count):
        rec = struct.unpack_from("<4I4iI",data,20+36*i)
        records[rec[:4]] = rec[4:]
    used = set()
    def frame(table,d,f):
        seq = L.u(base+table+4*d)
        assert seq+4+4*f in L.ptr
        ptr = L.u(seq+4+4*f)
        ox,oy,_,img = struct.unpack_from("<4i",L.d,ptr)
        w,h,v = K.raw_hash(L,img)
        key = v,w,h,L.u(img+4)&1
        used.add(key)
        return ptr,ox,oy,img,records[key]
    for t,n in ((MOVE,2),(IDLE,1),(GUN,1)):
        assert base+t+64 not in L.ptr
        for d in range(16):
            assert L.u(L.u(base+t+4*d)+4+4*n) in (0,0xffffffff)
            for f in range(n):
                frame(t,d,f)
    assert len(used)==count
    canvas = np.full((1600,1600,3),[197,164,115],np.uint8)
    def paste(t,d,f,x,y):
        ptr,ox,oy,img,(dx,dy,w,h,pos) = frame(t,d,f)
        X,Y = x-4*ox,y-4*oy
        ow,oh,pix,*_ = L.sprite(img)
        a = np.frombuffer(pix,np.uint8).reshape(oh,ow).repeat(4,0).repeat(4,1)
        canvas[Y:Y+oh*4,X:X+ow*4][a>0] = palette[a[a>0]]
        X,Y = X+260+dx,Y+dy
        px = np.frombuffer(data,np.uint8,w*h*4,pos).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,pos+w*h*4)
        if t!=GUN:
            assert (mask>128).sum()>500
        bg = canvas[Y:Y+h,X:X+w]
        bg[:] = np.clip(px[...,2::-1]+bg*(1.-px[...,3:]/255.),0,255)
        return ptr
    # Clockwise idle pairs followed by idle, both running frames and isolated gun.
    for i in range(24):
        d = i if i<16 else (4 if i<20 else 10)
        x,y = 130+530*(i%3),122+200*(i//3)
        k = 0 if i<16 else i%4
        if k==3:
            paste(GUN,d,0,x,y)
            continue
        ptr = paste(IDLE if k==0 else MOVE,d,max(0,k-1),x,y)
        idx,u,v = struct.unpack_from("<3i",L.d,L.u(ptr+24))
        assert idx==0
        paste(GUN,d,0,x+u//64,y+v//64)
    src = K.R+"art/prototype/out/"+NAME+"_check.png"
    K.png(src,1600,1600,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","95",src,
                    "--out",DESIGN+"check.jpg"],check=True)
    print("Verified",count,"sprites")


if __name__=="__main__":
    if STEP=="review":
        draw("outline")
        outline()
        draw("preview")
        preview_board()
    elif STEP=="finish":
        draw("hull")
        draw("lance")
        pack()
        check()
        proof()
    elif STEP=="pack":
        pack()
        check()
        proof()
    elif STEP!="check":
        draw(STEP)
        if STEP=="outline":
            outline()
            DETAIL=False
            draw("preview")
            preview_board()
            os.replace(PREFIX+"sample.png",PREFIX+"plain.png")
            DETAIL=True
            draw("preview")
            preview_board()
        if STEP=="preview": preview_board()

    if STEP=="check":
        check()
