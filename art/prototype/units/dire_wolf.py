"""Dire wolf and mutant dwarf. Queued Blender: block, preview, finish (or first, second, pack). Numpy: compare, gallery."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K
if sys.argv[-1] not in ('check','gallery','compare'):
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load
    V = Vector
else:
    import math
    OUT = K.R+'art/prototype/out'


NAME = "dire_wolf"
CELL, ANCHOR = (72, 60), (28, 29)
TABLES = [(1648,[0]), (1712,[0,1,2,3,0]), (1776,list(range(4,11)))]

# Local paw targets (forward, height) for three independent pairs.
# Contact advances backwards four pixels per beat including the loop seam.
# The middle pair gathers before the leading foreleg extends.
stride = [
    ((10.2,0),(7.35,0),(4.35,0),(1.25,0),(-1.85,0),(-5.2,0)),
    ((6,0),(3,0),(-1,0),(-4,0),(-5,1),(-8,2)),
    ((2,0),(6,4),(-5,0),(-1,4),(-4,0),(-8,0)),
    ((4,5),(13,7),(0,4),(-5,2),(-8,0),(-12,0)),
    ((12,8),(17,9),(6,5),(1,4),(-12,0),(-15,2)),
    ((19,10),(16,9),(10,7),(6,6),(-16,5),(-11,4)),
    ((16,6),(12,4),(9,3),(4,2),(-13,4),(-8,5)),
    ((10,0),(7,0),(3,0),(0,0),(-9,2),(-5,4))]
bob = [0,-.6,-.9,.2,1.4,2,1.6,.6]


sin,cos,pi=math.sin,math.cos,math.pi
STEP=sys.argv[-1]
D=K.R+'art/design/dire_wolf/'
BLOCK=STEP=='block'
blue=(.056,.117,.347)
navy=(.014,.031,.108)
sky=(.096,.201,.502)
ash=(.35,.289,.226)
pale=(.409,.349,.282)
dark=(.048,.034,.028)
hide=(.145,.087,.056)
skin=(.26,.15,.082)
stock=(.381,.331,.26)
iron=(.097,.083,.072)
black=(.009,.007,.006)


class Pose:
    """Local joint positions in source pixels. +Y faces the muzzle."""
    def __init__(self,row):
        k=self.k=max(0,row-3)
        self.dz=bob[k]
        self.lean=[0,.25,-.25,-.65][row] if row<4 else 1.2
        self.angle=[0,.025,.42,.86][row] if row<4 else -.17
        self.reach=[0,0,.6,1,1.5,2,1.8,.5][k]
        self.lift=[0,-1,-.6,.5,1,1,.2,-.5][k]
        self.rng=np.random.default_rng(27)
        self.m=Mesh()

    def at(self,x,y,z):
        return V((x,y,z+self.dz))

    def gun(self,d,z=0):
        a=self.angle
        return self.at(-1.15,1.55+self.lean+d*cos(a)-z*sin(a),
                       (26.3 if self.k else 27.8)+d*sin(a)+z*cos(a))

    def oval(self,p,r,c):
        v=[V(p)+V((r[0]*cos(a)*cos(b),r[1]*cos(a)*sin(b),r[2]*sin(a)))
           for a in np.linspace(-1.56,1.56,9) for b in np.arange(12)*pi/6]
        self.m.add(v,grid_faces(9,12),c)

    def limb(self,a,b,r,t,c):
        self.m.tube([a,a.lerp(b,.36),b],[r,r*1.03,t],c)
        self.oval(a,(r,)*3,c)
        self.oval(b,(t,)*3,c)

    def tuft(self,p,d,r,c):
        # Flattened locks, darker at the roots. The bow lifts the ridge off the coat.
        p,d=V(p),V(d)
        e=d.cross(V((1,0,0)) if abs(d.x)<.4 else V((0,0,1))).normalized()
        f=d.normalized().cross(e)
        v,cols=[],[]
        for t,w in ((0,.62),(.35,1),(.71,.64),(1,.025)):
            for a in np.arange(6)*pi/3:
                v.append(p+d*t+r*w*(e*cos(a)+f*.68*sin(a)))
                cols.append(np.array(c)*(.54+t*.72+.18*cos(a)))
        self.m.add(v,grid_faces(4,6),cols)

    def finish(self,name):
        ob=self.m.out(name,Matrix.Scale(PX,4),.94)
        self.m=Mesh()
        if ob is None:  # A bound death mesh can consume the geometry directly.
            return
        mat=ob.data.materials[0]
        mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.07
        if BLOCK:
            ob.data.materials[0]=material('block',(.28,)*3,var=0,bump=0)
        if name=='rifle':
            # Oil tanker steel at the muzzle and receiver, worn bone-grey stock.
            shader=mat.node_tree.nodes["Principled BSDF"]
            shader.inputs['Roughness'].default_value=.68
            shader.inputs['Metallic'].default_value=.4
        return ob


def legs(p):
    for i,(y,h) in enumerate(stride[p.k]):
        j=i//2
        s=(-1)**i
        root=p.at(s*(2.52,2.91,2.41)[j],(6.6,.65,-5.64)[j],13.5)
        paw=V((s*((3.02,4.35,2.29) if p.k else (1.83,2.08,1.73))[j],y,h+.75))
        joint=root.lerp(paw,.42)
        joint.y+=(-1.48,-1.2,1.52)[j]*(1-.07*h)
        if j==1:
            joint.x+=s*1.25
        wrist=root.lerp(paw,.79)
        wrist.y-=(.72,1,1.5)[j]
        wrist.z+=h*.14
        if not p.k:
            joint.x=s*(2.38,2.84,2.27)[j]
            joint.y=(7.18,1.47,-3.95)[j]+s*1.43
            wrist.x=paw.x
            wrist.y=y-.82
        umber=(.242,.193,.155)
        p.limb(root,joint,1.55,.95,umber)
        p.limb(joint,wrist,.93,.72,ash)
        p.limb(wrist,paw,.76,.66,umber)
        p.oval(paw,(1.04,1.31,.75),umber)
        for toe in (-1,0,1):
            p.oval(paw+V((toe*.56,.87,-.22)),(.42,.68,.52),pale)
            p.oval(paw+V((toe*.56,1.44,-.44)),(.19,.23,.22),dark)
        # Shoulder and haunch, with the dye fading out above the knee.
        p.oval(root+V((s*.09,0,.76)),(1.58,1.91,2.47),blue)
        p.oval(root+V((s*1.2,-.22,-.69)),(.36,1.14,1.39),umber)
        for t in range(13):
            a=t*2.4
            base=root+V((s*1.53*cos(a),1.74*sin(a),.95-.08*t))
            p.tuft(base,(s*.18*cos(a),-.56,-1.45),.14,ash if t>7 else blue)
        if j==2 and s==1:
            scar=root+V((1.63,-.2,.51))
            p.oval(scar,(.29,1.18,1.29),(.26,.124,.071))
            for t in (-.35,.27):
                p.tuft(scar+V((.26,t+.38,.72)),(.01,-.86,-1.38),.15,pale)


def wolf(p):
    at=p.at
    r,l=p.reach,p.lift
    sections=[(-8,14.7,.7,1),(-6,14,3.42,4),(-3,14.3,3.36,3.85),
              (0,14.1,3.46,4),(4,13.9,3.67,4.52),(6,14,3.82,4.7),
              (8,14.4,3.28,4.25),(10+r,14.9+l,2.8,3.46),(12+r,14.6+l,2.35,2.73),
              (13.6+r,14.15+l,2,2),(16.7+r,13.1+l,.86,.83)]
    u=p.rng.uniform
    def surface(i,f,a,offset=0):
        y,z,w,h=(1-f)*rings[i]+f*rings[i+1]
        return at((w+offset)*sin(a),y,z+(h+offset)*cos(a))

    rings=np.array(sections)
    v,c=[],[]
    for i,(y,z,w,h) in enumerate(sections):
        for a in np.arange(32)*pi/16:
            v.append(at(w*sin(a),y,z+h*cos(a)))
            c.append(blue if cos(a)>-.16 and y<13+r else ash)
    p.m.add(v,grid_faces(len(sections),32),c)
    legs(p)
    # Fine curved guard hairs lie along the surface, not normal to it.
    # Each crest has a shaded root and tapers to a single point.
    if not BLOCK:
        for i in range(1,10):
            for j in range(52):
                a=(j+u(-.48,.48))*4.1/52-2.05
                f=u(.02,1)
                fall=u(.07,.26)*(-1 if a<0 else 1)
                length=u(.55,1.05)
                shade=ash if abs(a)>u(1.48,1.96) or i==9 else blue
                pts=[]
                for t,height in ((0,-.07),(.46,.22),(1,u(.14,.42))):
                    k,g=divmod(i+f-length*t,1)
                    pts.append(surface(max(0,int(k)),g if k>=0 else 0,a+fall*t,height))
                p.m.tube(pts,[.09,u(.106,.166),.012],np.array(shade)*u(.16,2.06),4)
    # The running poses keep the same tip targets. Bend the brush down
    # gradually, measuring coat depth perpendicular to the moving spine.
    lift=[0,1,3,4,6,6,3,2][p.k]
    sweep=sin(p.k*.9)*1.6
    brush=[1.06,1.29,1.48,1.52,1.46,1.29,1.09,.94,.84,.7,.51,.28,.015]
    def coat(t,a,depth=0):
        center=at(sweep*t,-6-t*(10.35+r),15.7+(lift-8.55)*t+5.6*t*(1-t))
        axis=V((sweep,-10.35-r,lift-2.95-11.2*t)).normalized()
        side=V((-axis.y,axis.x,0)).normalized()
        normal=side*cos(a)+axis.cross(side)*sin(a)
        radius=np.interp(t*12,range(13),brush)
        return center+normal*(radius+depth)
    v,c=[],[]
    for i in range(13):
        for a in np.arange(20)*pi/10:
            v.append(coat(i/12,a))
            c.append(ash if sin(a)<-.32 or i>=10 else blue)
    p.m.add(v,grid_faces(13,20),c)
    if not BLOCK:
        for j in range(196):
            a=u(0,2*pi)
            root=u(.035,.84)
            end=min(root+u(.15,.34),u(.95,1.02))
            fall=u(.06,.29)*(-1 if cos(a)>0 else 1)
            fringe=u(.21,.62)*(1.12-root*.75)
            shade=ash if sin(a)<u(-.52,-.05) or end>u(.77,.96) else blue
            pts=[coat(root+(end-root)*t,a+fall*t,h)
                 for t,h in ((0,-.12),(.37,.14),(.72,fringe), (1,fringe*.92))]
            p.m.tube(pts,[.07,.15,.105,.008],np.array(shade)*u(.26,1.64),5)
    def head(x,y,z):
        return at(x,y+r,z+l)
    p.oval(head(0,16.69,13.46),(.83,.6,.54),black)
    p.oval(head(0,15.2,12.54),(1.17,1.74,.46),ash)
    for s in (-1,1):
        p.tuft(head(s*1.53,10.78,16.2),(s*.81,-1.15,3.65),1.13,dark)
        p.tuft(head(s*1.63,11.34,16.55),(s*.61,-1.31,2.78),.68,ash)
        p.oval(head(s*1.72,14,14.78),(.42,.45,.37),black)
        p.oval(head(s*1.88,14.23,14.88),(.18,.18,.15),(.68,.31,.064))
        p.tuft(head(s*1.31,14.52,15.17),(s*1.12,-1.98,.68),.49,ash)
        p.m.tube([head(s*1.72,13.9,13.31),head(s*1.21,15.36,12.91),
                  head(s*.75,16.67,12.74)],[.05,.16,.08],dark)
        for j in range(14):
            p.tuft(head(s*1.96,13.21,15.61-j*.21),(s*.61,-2.04,-.49),.17,
                   blue if j<3 else pale if j%3 else ash)
    return p.finish('wolf')


def rider(p):
    at=p.at
    b=p.lean
    p.oval(at(0,-.72,18),(4.36,4.87,1.43),dark)
    p.oval(at(0,-1,20),(3.62,2.79,2.36),navy)
    # Cut the waist in below the arms, flare the hem over the belt.
    def cloth(origin,levels,color,fold):
        v,c=[],[]
        for z,w,d,y in levels:
            for a in np.arange(40)*pi/20:
                ripple=(.032 if z>3 else fold)*(.7*sin(5*a+z*.54)+.33*cos(8*a-z*.35))
                v.append(origin+V((w*sin(a)*(1+ripple),y-d*cos(a)*(1+ripple),z)))
                c.append(np.array(color)*(max(.12,.91+10*ripple+.19*cos(11*a-1.3*z))))
        p.m.add(v,grid_faces(len(levels),40),c)
    cloth(at(0,-1,22),[(-.35,3.4,3,0),(.36,3.08,2.78,0),(1,3.65,3.28,0),
          (3.4,3.85,3.56,b),(5.7,4.04,3.23,b),(6.5,2.37,2.54,b)],blue,.095)
    hood=at(0,.12+b,29.63)
    cloth(hood,[(-3.13,3.71,3.46,-.76),(-2.45,3.52,3.35,-.54),
          (-1.35,3.24,3.37,-.3),(.96,3.32,3.71,.04),(1.65,3.17,3.62,.1),(2.42,2.87,3.29,.16),
          (3.14,2.38,2.72,.21),(3.54,1.84,2.23,.24),(3.86,.76,.91,.31)],blue,.081)
    # Two creases at the nape and a turned edge across the crown.
    for j in range(3):
        path=[]
        for t in np.linspace(-1,1,13):
            z=-1.75+j*1.34+.56*t+.27*cos(4*t+j)
            path.append(hood+V((3.14*t,-3.54*math.sqrt(1-.84*t*t)-.16,z)))
        p.m.tube(path,[.05]+[.24]*11+[.05],navy if j==0 else (.029,.058,.188))
    # An off-centre stitched seam follows the crown down to the back.
    for dx,color in ((0,navy),(.21,sky)):
        path=[hood+V((x+dx,y,z)) for x,y,z in
              [(-1.9,2.78,2.02),(-1.43,2.19,3.19),(-.85,1.27,3.76),
               (-.44,.12,3.91),(.38,-1.46,3.69),(1.1,-2.47,2.94),(1.4,-3.14,1.1)]]
        p.m.tube(path,.14,color,6)
    for s in (-1,1):
        knee=at(s*4.48,.92,19)
        p.limb(at(s*2,-1.23,20.7),knee,1.73,1.33,skin)
        foot=at(s*4.66,.45,16.74)
        p.limb(knee,foot,1.06,.79,skin)
        p.oval(foot+V((0,.67,0)),(.86,1.28,.69),skin)
        big=s>0
        shoulder=at(s*3.96,-.95+b,26.42+big*.55)
        elbow=at(s*(5.13 if big else 4.85),1.42+b,24.32+max(0,p.angle)*3)
        hand=p.gun(5.48 if big else 2,-.65)
        rad=1.83 if big else 1.54
        p.limb(shoulder,elbow,rad,rad*.78,skin)
        p.limb(elbow,hand,rad*.85,1,skin)
        p.tuft(shoulder+V((s*1.27,.66,.39)),(s*.49,1.41,-1.81),.58,(.39,.186,.093))
        p.tuft(elbow+V((s*.62,.78,.11)),(-s*1.41,1.14,.63),.52,(.376,.176,.104))
        p.oval(hand,(1.15,1.07,.97),skin)
        for j in range(4):
            p.oval(hand+V((-s*.66,.41*j-.59,.39)),(.45,.28,.65),skin)
            p.oval(foot+V((s*(.51-.34*j),1.69,-.23)),(.22,.46,.31),skin)
        p.oval(hand+V((s*.47,.06,.77)),(.42,.72,.48),skin)
        p.m.tube([elbow.lerp(hand,f) for f in (.54,.71)],[rad*.8,rad*.72],hide)
        # Narrow rolled armhole leaves the deltoid bare.
        p.m.tube([shoulder+V((-s*.72,1.8*cos(a),1.91*sin(a)))
                  for a in np.linspace(0,2*pi,25)],.27,navy)
    p.m.tube([at(3.71*sin(a),-.21,14.1+4.38*cos(a)) for a in np.linspace(0,2*pi,33)],.39,hide)
    cloth(at(0,-1,22),[(-.9,3.72,3.32,0),(.45,3.63,3.21,0)],dark,.018)
    for x,end in ((-2,23.4),(-.28,22.6),(1.65,23.76)):
        v=[]
        for t in (0,.38,.8,1):
            for j in (-1,0,1):
                v.append(at(x+j*(1-.24*t)+.31*t,-3.68+b*(1-t)-1.64*t+.25*j*j+.11*x*x,
                            28.42+(end-28.42)*t+.46*j*t**3))
        faces=[(i,i+1,i+4,i+3) for i in (0,1,3,4,6,7)]
        p.m.add(v,faces,np.tile([navy,blue,(.036,.073,.212)],(4,1)))
    p.oval(hood+V((0,2.23,-.42)),(2.46,1.49,2.64),dark)
    p.oval(hood+V((.09,2.99,-.14)),(2.07,1.37,2.27),skin)
    p.oval(hood+V((.17,3.41,-1.4)),(1.53,1.03,1.02),skin)
    p.oval(hood+V((.11,4.27,-.12)),(.54,.69,.61),skin)
    p.oval(hood+V((.07,4.32,-1.04)),(1,.19,.16),dark)
    for s in (-1,1):
        eye=hood+V((s*.94,4.13,.62 if s==1 else .26))
        p.oval(eye,(.57,.24,.24),dark)
        p.tuft(eye+V((s*.68,-.32,.62)),(-s*1.31,.47,-.49),.43,skin)
        if s<0:
            p.oval(eye+V((-.21,.06,-.51)),(.71,.31,.69),(.255,.108,.071))
    p.m.tube([hood+V((2.53*sin(a),3.53-.96*abs(sin(a)),2.28*cos(a)))
              for a in np.linspace(-2.24,2.24,27)],.36,(.078,.161,.424))
    return p.finish('rider')


def rifle(p):
    g=p.gun
    # Continuous annular lip with inward-facing bore, including during recoil.
    v=[]
    for d,r in ((-2,.88),(1,.72),(6,.44),(12.63,.34),(12.7,.34),(12.7,.21),(12.64,.21),(11.71,.21)):
        for a in np.arange(16)*pi/8:
            v.append(g(d,r*cos(a))+V((r*sin(a),0,0)))
    p.m.add(v,grid_faces(8,16,False),(.349,.33,.292))
    p.m.tube([g(-2.3,-.55),g(-1,-.41),g(2)],[1.03,.86,.55],hide)
    for d,e,r,c in [(1,3,.8,iron),(3,6,.63,stock),(6,6.34,.67,iron),(6.34,7,.62,pale),(12,12.34,.38,iron)]:
        p.m.tube([g(d),g(e)],r,c)
    p.m.tube([g(12.51),g(11.72)],.21,black)
    p.m.tube([g(12.1,.21),g(12.1,.82)],.16,iron)
    p.m.tube([g(2,.39),g(2,.99)],.28,iron)
    return p.finish('rifle')


def build(row):
    p=Pose(row)
    wolf(p)
    rider(p)
    rifle(p)


def jpg(name,a):
    import subprocess
    path=OUT+'/'+NAME+'_'+name+'.png'
    K.png(path,a.shape[1],a.shape[0],a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',D+name+'.jpg'],check=True)


def outline(dirs):
    a=load(OUT+'/dire_wolf_block.png',1,1)
    pack=Pack()
    l=pack.L
    tiles=[]
    for i,d in enumerate(dirs):
        f=l.u(l.u(l.tab('MOBD')[19]+1648+4*d)+4)
        x,y=struct.unpack_from('<ii',l.d,f)
        w,h,q,*_=l.sprite(l.u(f+12))
        q=np.frombuffer(q,np.uint8).reshape(h,w)
        base=np.full((60,72,3),195.)
        base[29-y:29-y+h,28-x:28-x+w]=np.where(((q!=0)&(q!=17))[...,None],np.array(pack.pal)[q],195.)
        c=a[:,i*288:(i+1)*288]
        tile=base.repeat(4,0).repeat(4,1)*(1-.56*c[...,3:4]/255)+.56*c[...,2::-1]
        tiles.append(tile[44:196,32:192])
    jpg('outline',np.hstack(tiles).repeat(2,0).repeat(2,1))
def draw(step):
    preview=step=="preview"
    sc=reset()
    preview=preview or BLOCK
    dirs=[0,4,8,6,12] if preview else range(16)
    rows=[0] if BLOCK else [0,5] if preview else (range(5) if step=="first" else range(5,11))
    for j,row in enumerate(rows):
        before=set(sc.objects)
        place(lambda:build(row),[(-d*math.pi/8,ground(i*CELL[0]+ANCHOR[0],j*CELL[1]+ANCHOR[1]+9.6))
                                 for i,d in enumerate(dirs)])
        # Match the foreshortening of the original north and south views.
        for ob in set(sc.objects)-before:
            i=round((ob.location.x/PX-ANCHOR[0])/CELL[0])
            ob.scale.y *= 1-(.16 if not ob.data.name.startswith("wolf") else .21)*math.cos(dirs[i]*math.pi/8)**2
    if BLOCK:
        camera(sc,len(dirs)*CELL[0],CELL[1],4)
        render(sc,NAME+"_block.png",3,True)
        outline(dirs)
        return
    mesh_object('sand',[(-30,-150,0),(160,-150,0),(160,30,0),(-30,30,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CELL[0],len(rows)*CELL[1],4)
    render(sc,NAME+('_preview.png' if preview else '_'+step+'.png'),6,True)


if __name__=='__main__' and sys.argv[-1] in ('block','preview','first','second'):
    draw(sys.argv[-1])


def team_sheet(path):
    sheet=load(path,vivid=1.15,contrast=1.15)
    # Preserve the dyed fringe where antialiasing blends it with pale hair.
    b,g,r=sheet[...,:3].astype(np.int16).transpose(2,0,1)
    fringe=np.minimum(b-r,2*(b-g))
    sheet[...,4]=np.maximum(sheet[...,4],np.clip((fringe-20)*7,0,255))
    return sheet


def pack():
    sheet=np.concatenate([team_sheet(os.path.join(OUT,NAME+'_'+step+'.png'))
                          for step in ('first','second')])
    p=Pack()
    for t,rows in TABLES:
        for d in range(16):
            for f,row in enumerate(rows):
                p.add(NAME,19,t+4*d,d,f,sheet,d,row,CELL,ANCHOR)
    p.save(NAME)


def check():
    import subprocess
    data=open(K.R+'bin/HD/dire_wolf.hds','rb').read()
    magic,ver,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale)==(b'KHDS',1,4)
    index={}
    for i in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*i)
        index[rec[:4]]=rec[4:]
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.asarray(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    base=l.tab('MOBD')[19]
    seen=set()
    pairs=[(1648,d,0) for d in range(16)]
    for d in (4,7):
        pairs.extend((t,d,f) for t,rows in TABLES[1:] for f in range(len(rows)))
    canvas=np.empty((1600,1600,3),np.uint8)
    extra=[(t,d,f) for d in (0,8) for t,f in ((1712,3),(1776,1),(1776,4),(1776,6))]
    detail=np.empty((400,1600,3),np.uint8)
    masks=[]
    for t,rows in TABLES:
        for d in range(16):
            start=l.u(base+t+4*d)+4
            assert start+4*len(rows) not in l.ptr
            for f in range(len(rows)):
                frame=l.u(start+4*f)
                ox,oy=struct.unpack_from('<ii',l.d,frame)
                im=l.u(frame+12)
                w,h,v=K.raw_hash(l,im)
                key=(v,w,h,l.u(im+4)&1)
                seen.add(key)
                dx,dy,cw,ch,offset=index[key]
                a=np.frombuffer(data,np.uint8,cw*ch*4,offset).reshape(ch,cw,4)
                mask=np.frombuffer(data,np.uint8,cw*ch,offset+cw*ch*4).reshape(ch,cw)
                masks.append((mask[a[...,3]>240]>128).mean())
                if (t,d,f) not in pairs+extra:
                    continue
                more=(t,d,f) in extra
                j=(extra if more else pairs).index((t,d,f))
                height=200 if more else 160
                top,left=j//4*height,j%4*400
                tile=(detail if more else canvas)[top:top+height,left:left+400]
                tile[:]=(210,177,125) if j%2 else (221,191,143)
                # Align both images to the frame origin.
                y=(63 if d==10 else 59 if 7<=d<=9 else 73)+(height-160)//2-4*oy
                x=83-4*ox
                split,origin=166,263
                q=np.frombuffer(l.sprite(im)[2],np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
                if (t,d,f)==(1648,4,0):
                    # Index 17 is the baked shadow. Ignore faint penumbra in HD.
                    for name,shadow,scale in [('original',(q==17)&(np.arange(q.shape[0])[:,None]>=q.shape[0]//2),4),('HD',(a[...,3]>=115)&(a[...,3]<230)&(a[...,:3].max(-1)<15),4)]:
                        yy,xx=np.where(shadow)
                        print(name,'shadow span', (np.ptp(xx)+1)/scale,(np.ptp(yy)+1)/scale)
                tile[y:y+4*h,x:x+4*w][q!=0]=pal[q[q!=0]]
                x+=dx+origin-83
                y+=dy
                sl=np.s_[max(0,-y):min(ch,height-y),max(0,split-x):min(cw,400-x)]
                edge=a[...,3].copy()
                edge[sl]=0
                if edge.max()>80: print('edge',t,d,f,edge.max())
                src=a[sl]
                x,y=max(split,x),max(0,y)
                dst=tile[y:y+src.shape[0],x:x+src.shape[1]]
                dst[:]=np.minimum(255,src[...,2::-1]+dst*(1-src[...,3:]/255))
    assert seen==set(index) and min(masks)>.08
    print('Verified',len(seen),'team range',min(masks),max(masks))
    out=os.path.join(OUT,NAME+'_check.png')
    K.png(os.path.join(OUT,NAME+"_ends.png"),1600,400,detail.tobytes())
    K.png(out,1600,1600,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',out,'--out',
                    K.R+'art/design/dire_wolf/check.jpg'],check=True)


if __name__=='__main__' and STEP=='finish':
    draw('first')
    draw('second')

if __name__=='__main__' and STEP in ('pack','finish'):
    pack()
    check()

if __name__=='__main__' and sys.argv[-1]=='measure':
    a=load(os.path.join(OUT,NAME+'_preview.png'),vivid=1.15,contrast=1.15)
    q=a[a[...,3]>242][:,2::-1]/255
    print('brightness',np.mean(q[q.max(-1)>.1]@[.299,.587,.114]))
    for j in range(a.shape[0]//240):
        for i in (0,1,2,4):
            c=a[j*240:j*240+240,i*288:i*288+288]
            y,x=np.where(c[...,3]>240)
            print(j,i,x.min()/4-28,x.max()/4-28,y.min()/4-29,y.max()/4-29)

if __name__=='__main__' and sys.argv[-1]=='check':
    check()

if __name__=='__main__' and STEP in ('sample','preview'):
    sheet=team_sheet(OUT+'/dire_wolf_preview.png')
    pk=Pack()
    for i,d in enumerate((0,4,8,6,12)):
        pk.add(NAME,19,1648+4*d,d,0,sheet,i,0,CELL,ANCHOR)
    header=struct.pack('<4s4I',b'KHDS',1,4,5,0)
    for key,(x,y,w,h,o,_) in pk.found.items():
        header+=struct.pack('<4I4iI',*key,x,y,w,h,o+200)
    open(OUT+'/dire_wolf_sample.hds','wb').write(header+pk.blob)
    q=sheet[sheet[...,3]>242][:,2::-1]/255
    print('brightness',np.mean(q[q.max(-1)>.1]@[.299,.587,.114]))


def gallery(final):
    import subprocess
    prefix=OUT+'/dire_wolf_'
    def read(path):
        return open(path,'rb').read()
    def bmp(path,size):
        subprocess.run(['sips','-Z',str(size),'-s','format','bmp',path,'--out',prefix+'view.bmp'],check=True,stdout=subprocess.DEVNULL)
        data=read(prefix+'view.bmp')
        w,h=struct.unpack_from('<ii',data,18)
        rgb=np.frombuffer(data,np.uint8,offset=54).reshape(abs(h),-1)[:,:3*w].reshape(abs(h),w,3)
        return rgb[::1 if h<0 else -1,:,::-1]
    goal=bmp(D+'gameview.png',660)
    old=read(prefix+'pass2.hds')
    new=read(K.R+'bin/HD/dire_wolf.hds' if final else prefix+'sample.hds')
    sand=np.array([203,166,116])
    def sprite(data,i):
        w,h,o=struct.unpack_from('<2iI',data,44+36*i)
        a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        return np.minimum(255,a[...,2::-1]+sand*(1-a[...,3:]/255))
    def center(tile,a,scale=1):
        h,w=tile.shape[:2]
        y=np.floor((np.arange(h)-h/2)/scale+a.shape[0]/2).astype(int)
        x=np.floor((np.arange(w)-w/2)/scale+a.shape[1]/2).astype(int)
        ok=(y[:,None]>=0)&(y[:,None]<a.shape[0])&(x>=0)&(x<a.shape[1])
        tile[ok]=a[y.clip(0,a.shape[0]-1)[:,None],x.clip(0,a.shape[1]-1)][ok]
    width=1872
    out=np.full((1012,width,3),sand,np.uint8)
    center(out[:760,:660],goal)
    for i,d in enumerate((4,0,6,8)):
        x=660+i%2*606
        y=i//2*380
        center(out[y:y+380,x:x+606],sprite(new,d if final else (1,0,3,2)[i]),2)
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    for i,d in enumerate(range(0,16,2) if final else (0,4,8,6,12)):
        f=l.u(l.u(l.tab('MOBD')[19]+1648+d*4)+4)
        w,h,p,*_=l.sprite(l.u(f+12))
        q=np.frombuffer(p,np.uint8).reshape(h,w)
        a=np.where((q!=0)[...,None],pal[q],sand)
        x=61+i*119
        for j,(im,s) in enumerate(((a,2),(sprite(old,d),.5),(sprite(new,d if final else i),.5))):
            y=760+84*j
            center(out[y:y+84,x:x+119],im,s)
    for i,name in enumerate(('berserker','bazooka','mekanik','oil_tanker')):
        x=1050+i*184
        center(out[761:,x:x+184],sprite(read(K.R+'bin/HD/'+name+'.hds'),4),.5)
    if final:
        jpg('wasteland',out)
        side=np.hstack([bmp(path,800) for path in (prefix+'pass2.jpg',D+'check.jpg')])
        K.png(prefix+'side.png',1600,800,side.tobytes())
    else:
        K.png(prefix+'comparison.png',width,len(out),out.tobytes())


if __name__=='__main__' and STEP in ('gallery','compare'):
    gallery(STEP=='gallery')
