"""Survivor detention center. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
sys.dont_write_bytecode=True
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

def comparison(step):
    import subprocess
    prefix=K.R+'art/prototype/out/'+NAME+'_'
    def read(file):
        assert os.path.isfile(file),file
        bmp=prefix+'ref.bmp'
        subprocess.run(['sips','-s','format','bmp',file,'--out',bmp],check=True,stdout=subprocess.DEVNULL)
        d=open(bmp,'rb').read()
        w,h=struct.unpack_from('<ii',d,18)
        stride=(3*w+3)//4*4
        a=np.frombuffer(d,np.uint8,abs(h)*stride,struct.unpack_from('<I',d,10)[0]).reshape(abs(h),stride)[:,:3*w].reshape(abs(h),w,3)[...,::-1]
        return a[::-1] if h>0 else a
    def save(name,a):
        file=prefix+'board_'+name+'.png'
        K.png(file,a.shape[1],len(a),a.astype(np.uint8).tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',file,'--out',DESIGN+name+'.jpg'],check=True,stdout=subprocess.DEVNULL)
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3))
    ref=half(read(DESIGN+'gameview.png')[154:922,70:934])
    if step=='compare':
        result=read(prefix+'check.png')
        save('states',result[:,:1056])
        pair=result[:,528:1056]
        top=np.hstack([half(read(DESIGN+'gameview.png')[96:1024,0:1000]),*np.vsplit(pair,2)])
        bottom=read(prefix+'grounds.png')
        board=np.full((464+len(bottom),bottom.shape[1],3),[207,169,114])
        left=(bottom.shape[1]-top.shape[1])//2
        board[:464,left:left+top.shape[1]]=top
        board[464:]=bottom
        save('wasteland',board)
    else:
        model=read(prefix+step+'_view.png')
        pair=np.hstack([row[32:416,104:536] for row in np.hsplit(model,2)])
        a=frame(312,0)[2]
        y,x=np.mgrid[:384,:432]/4
        orig=PAL[a[np.clip(((y-36)/.884+32).astype(int),0,101),np.clip(((x-56)/.884+66).astype(int),0,127)]].copy()
        orig[(orig.max(2)==0)|(y<7.7)]=(207,169,114)
        board=np.full((864,1728,3),[207,169,114])
        board[:384]=np.hstack([ref,orig,pair])
        for n,i,cx in [('cannon_tower',3,170),('drillrig',3,575),('mobile_outpost',0,1000)]:
            b=open(K.R+'bin/HD/'+n+'.hds','rb').read()
            w,h,o=struct.unpack_from('<2iI',b,44+i*36)
            px=np.frombuffer(b,np.uint8,w*h*4,o).reshape(h,w,4)
            dst=board[624-h//2:624-h//2+h,cx-w//2:cx-w//2+w]
            dst[:]=px[...,2::-1]+dst*(1-px[...,3:]/255)
        board[432:816,1220:1652]=pair[:,:432]
        save(step,board)
if STEP=='grounds':
    # Reuse ground_check with one building per row and enough space for the soil.
    tool=K.R+'art/prototype/ground_check.py'
    code=open(tool).read().replace('150 * len(rows)','240 * len(rows)').replace('r * 150 + 80','r * 240 + 123')
    old=K.R+'art/prototype/out/queue/'+NAME+'-v1.hds'
    new=K.R+'bin/HD/'+NAME+'.hds'
    sys.argv=[tool,K.R+'art/prototype/out/'+NAME+'_grounds.png',old+':0',new+':0',old+':1',new+':1']
    exec(compile(code,tool,'exec'),{'__file__':tool,'__name__':'__main__'})
    comparison('compare')
    sys.exit()
if STEP in ('compare','review'):
    comparison('preview' if STEP=='review' else STEP)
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
        return ground(col*CW+AX+.897*(18.45+.925*x+.576*y-66),
                      AY+.89*(48.4+.32*x-.539*y-32))+V((0,0,z*PX*.884))
    def mat(n,c,metal=.15):
        m=material(n,c,.68,metal,.24 if n in ("aggregate","cap","armor","brushed") else .45,5.4,.16)
        if not col:
            nt=m.node_tree
            noise=next(a for a in nt.nodes if a.type=='TEX_NOISE')
            tex=nt.nodes.new('ShaderNodeTexCoord')
            nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
            ramp=next(a for a in nt.nodes if a.type=='VALTORGB').color_ramp
            ramp.elements[0].position=.35
            ramp.elements[1].position=.65
        return m
    stone=mat('aggregate',(.214,.202,.188))
    rim=mat('cap',(.29,.267,.238),.3)
    plate=mat('armor',(.171,.162,.155),.42)
    steel=mat('brushed',(.14,.132,.126),.52)
    iron=mat('iron',(.068,.062,.06),.5)
    black=mat('recess',(.005,.004,.004))
    dust=mat('silt',(.171,.119,.078))
    rust=mat('rust',(.17,.061,.022))
    blue=mat('cobalt',(.022,.067,.258),.28)
    trim=mat('blue rails',(.014,.124,.351),.3)
    faded=mat('patched blue',(.048,.11,.31),.32)
    light=mat('worn steel',(.25,.229,.202),.36)
    sack=mat('canvas',(.235,.15,.079))
    bs=trim.node_tree.nodes['Principled BSDF']
    bs.inputs['Emission Color'].default_value=(.018,.18,.56,1)
    bs.inputs['Emission Strength'].default_value=.29
    group=Matrix.Identity(4)
    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((stone if STEP=='block' else m,b),([],[]))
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
    def flake(x,y,z,w,h,m,side=False):
        # Chipped paint, including long drips down exposed concrete.
        loop=[]
        for i in range(11):
            a=i*2*pi/11
            k=rng.uniform(.46,1.15)
            u,v=w*cos(a)*k,h*sin(a)*k
            loop.append((x,y+u,z+v) if side else (x+u,y,z+v))
        mesh(loop,[tuple(range(len(loop)))],m,0)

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
        scar(x,y,z,r*1.54,r*1.42,iron)
        scar(x,y,z+.07,r*1.32,r*1.18,black)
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
            smashed=broken and x==0 and y
            if smashed:
                prism([(-5,45),(5,45),(5,50),(2,49),(1,47),(-2,49),(-4,53),(-5,53)],23,3.4,rim)
                scar(x,y+1,23.32,4,3,black)
                for i in (-3,0,2):
                    tube((i,49,23),(i-1,52,26.7),.26,rust)
            else:
                box(x,y,22.8,10.3,10.3,.85,iron)
                loft([rect(x,y,z,w,w,1) for z,w in [(23.5,11),(25.8,11),(26.8,9.6)]],rim)
            for s in (-1,1):
                for q in (-1,1):
                    if not smashed:
                        scar(x+s*3.55,y+q*3.55,26.82,1,.82,rust)
                        bolt(x+s*3.55,y+q*3.55,26.87,.62)
                for j in range(4):
                    u=x+s*rng.uniform(2,4.5)
                    tube((u,y-5,23),(u+.2,y-5,rng.uniform(10,21)),(.42,.06),rust if j==0 else dust,6,0)
                    if not smashed:
                        scar(x+rng.uniform(-4,4),y+s*4.4,26.8,1.4,.45,stone)
            for k in range(8):
                flake(x+rng.uniform(-4,4),y-5.03,8.5,.93,rng.uniform(.7,2.5),dust if k%2 else steel)
                flake(x+5.03,y+rng.uniform(-4,4),9,.87,rng.uniform(.85,3.3),dust if k%3 else plate,True)
            for level in (13,19):
                tube((x+5,y-4.6,level),(x+5,y+4.6,level),.12,steel,6,0)
            for k in range(3):
                flake(x+3,y-5.05,22-k*2,.8-k*.18,2,rust)

            if not x and not y:
                crack([(x+1,-5.12,23),(x+2,-5.12,19),(x,-5.12,18),(x+.6,-5.12,13),(x-2,-5.12,10)],.26)
                for j in range(3):
                    tube((-1,-5.2,15+j*1.4),(2,-5.2,15+j*1.4),.19,rust)
            if broken and x and not y:
                for j,w in enumerate((2,5,4,7,6,6,7,5,4,4,2)):
                    box(x+.65*sin(j*2),-5.18,10+j*.97,w,.52,1.12,black,.08)
                    for sign in (-1,1):
                        tube((x+.65*sin(j*2)+w*.5*sign,-5.2,10+j*.97),
                             (x+w*.58*sign,-5.87,11+j*.97),.64,iron if j%2 else stone,5)
                crack([(x,-5.4,16),(x+3,-5.4,19),(x+2,-5.4,22),(x+4,-5.4,23)])
                for i in (-1,1):
                    tube((x+i,-5.6,10),(x+i*1.6,-5.9,18),.22,rust)
    # Three wall runs, modelled in wall-local coordinates.
    for side in range(3):
        group=Matrix.Translation((0 if side!=1 else 68,50 if side==2 else 0,0)) @ Matrix.Rotation(pi/2 if side<2 else 0,4,'Z')
        length,n=(50,4) if side<2 else (68,5)
        pitch=(length-10)/n
        box(length/2,0,0,length-9,8,22,steel)
        for j in range(n):
            u=5+pitch*(j+.5)
            for k in range(3):
                box(u,0,k*6.2,pitch-.14,8.65,6.08,stone if (k+j)%3 else plate,.15)
            box(u,0,18.6,pitch-.18,9,3.5,rim,.23)
            for r in (-1,1):
                scar(u-3,r*4,22.1,1.55,.51,dust)
                tube((u-3,r*4.54,22),(u-2.8,r*4.54,18.7),(.4,.12),dust,6)
            if broken and ((side==2 and j==2) or (side==0 and j==2)):
                for s in (-1,1):
                    tube((u+s*4,0,22),(u+s*3,-1,26),.67,trim)
                    tube((u+s*3,-1,26),(u+s*1.9,-3,27+s),(.67,.36),trim)
                continue
            for k in (-1,0,1):
                t=u+k*2.35
                for v in (-2.7,2.7):
                    box(t,v,22.1,1.95,1.9,.84,iron)
                arc=[(t+.35*cos(a),2.7*cos(a),22.75+4.6*sin(a)) for a in np.linspace(0,pi,13)]
                for a,b in zip(arc,arc[1:]):
                    tube(a,b,.66,trim,10,0)
                    if a[2]>25:
                        tube((a[0]-.19,a[1]-.35,a[2]+.45),(b[0]-.19,b[1]-.35,b[2]+.45),.17,faded,6,0)
                for sign in (-1,1):
                    tube((t,0,27.6),(t+sign*1.05,.15,29.1),(.35,.12),iron,6,0)
        if broken and side==2:
            crack([(49,4,22.2),(47,-1,22.2),(48,-4.6,22.2),(48,-4.6,18),(46,-4.6,15),(47,-4.6,12)],.63)
    group=Matrix.Identity(4)
    rng=np.random.default_rng(181)
    # Dark foundation between the cell block and perimeter.
    box(34,23,.02,60,43,.23,black)
    # Central block and stepped armour skirt.
    loft([rect(34,19,0,40,40,4),rect(34,19,24,40,40,4)],stone,.36)
    loft([rect(34,19,z,w,d,c) for z,w,d,c in [(23,41,41,5),(27,41,41,5),(32,34,34,3)]],rim,.22)
    for i in range(3):
        x=23+i*11
        box(x,11,32,10.65,15.7,.45,(plate,steel,plate)[i],.11)
        if i==2:
            for j in range(8):
                box(40+j*1.28,10,32.45,.89,13+.5*sin(j),.52,light,.22)
        for s in (-1,1):
            for y in (4.4,17.7):
                bolt(x+4.35*s,y,32.47,.33)
            for j in range(6):
                scar(x+rng.uniform(-5,5),11+s*7.6,32.47,rng.uniform(.35,1.4),.36,steel if j else rust)
        if i:
            crack([(x-5.5,3,32.2),(x-5.5,-1.5,27),(x-5.5,-1.5,23.3)],.12)
    for x in (21,28.5,39.5,47):
        tube((x,2,32.12),(x,-1.57,27),.16,iron,6,0)
        tube((x,-1.57,27),(x,-1.57,23.1),.16,iron,6,0)
        tube((x+1,-.29,29),(x+1,-.6,29.34),.45,steel,6)
        flake(x,-1.57,25,.6,2,rust)
    for y in (6,16,27,33):
        tube((51,y,32),(54.57,y,27),.19,iron,6,0)
        tube((54.57,y,27),(54.57,y,23),.19,iron,6,0)
    box(34,26.8,32,32.7,15.3,.31,plate)
    box(23,27,32.3,9,14,2.3,stone,.55)
    box(23,27,34.6,8.2,13.2,.16,plate)
    for x in (20.5,25.5):
        for y in (22,32):
            scar(x,y,34.76,1.1,.93,rust)
            bolt(x,y,34.85,.66)
    for j in range(2):
        for i in range(2):
            box(34+i*11,22.9+7.6*j,32.31,10.76,7.42,.17,plate if i!=j else steel,.07)
    if not broken:
        grate(34,22.5,32.5,10,5)
    grate(44,29,32.5,8,6)
    grate(45,19,32.5,5,4)
    for x in (18.8,27,29.8,38.1,40.8,49.1):
        for y in (4.5,17.4,20,33.1):
            z=32.5 if x>28 or y<19 else 34.65
            if y>19 and x<28: continue
            scar(x,y,z,1.16,.86,rust)
            bolt(x,y,z+.08,.51)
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
    box(34,-7,16,14.3,12.4,7.1,blue,.45)
    for u in (28.35,39.65):
        box(u,-13.25,3,.48,.34,18,faded,.05)

    for i,m in enumerate((faded,blue,trim)):
        box(29.45+i*4.55,-7,23,4.39,11.85,.52,m)
    for i in range(3):
        for j in range(2):
            x=22+j*3.7+.48*sin(i)
            y=-7+i
            loft([rect(x,y,z+i*2.5,w,d,1) for z,w,d in [(0,3.7,5),(1,4.4,5.6),(2.6,3.7,4.8)]],sack,.43)
    for i in range(3):
        path=[(43+cos(a)*(1.8+.38*i),-5.65-.22*i,14+sin(a)*(3+.4*i)) for a in np.linspace(0,2*pi,18)]
        for a,b in zip(path,path[1:]):
            tube(a,b,.26,iron,7,0)
    tube((47,-7,0),(47,-7,8),2.37,steel)
    for z in (.5,3,6,8):
        tube((47,-7,z),(47,-7,z+.36),2.5,rust)

    for i in range(21):
        u=rng.uniform(27.7,40.3)
        v=rng.uniform(-12.5,-11.7) if i<13 else rng.uniform(-11.7,-3)
        scar(u,v,23.54,1.23,.71,light if i%3 else rust)
        if i<13:
            flake(u,-13.24,21.98,.93,1.18,light if i%3 else rust)
    for sign in (-1,1):
        for j in range(12):
            v=rng.uniform(.95,18)
            flake(34+sign*rng.uniform(5.25,6.3),-13.31,v,.85,1.43,
                  dust if v<4 else (steel if j%3 else rust))
            flake(41.17,rng.uniform(-12.2,-2),v,.86,1.43,steel if j%2 else rust,True)
        for v in (5,14,20):
            tube((34+sign*5.6,-13.35,v),(34+sign*5.6,-13.56,v),.4,light,6)
    tube((32,-13.39,16.2),(32,-13.39,21.95),.1,iron)
    for x in (28.3,39.7):
        for y in (-12,-2):
            bolt(x,y,23.1)
            scar(x,y,23.1,1.2,.66,iron)
    box(34,-7,0,9,4,16,black)
    for i in range(2):
        box(34,-9.1,6+i*7,8.6,.55,.6,steel)
    for x in (30.8,32.4,34,35.6,37.2):
        box(x,-9.4,3,.58,.56,13,light)
    for i in range(3):
        box(34,-12.6+i*1.4,0,8.8,1.45,1.2+i*1.25,steel)
    group=Matrix.Identity(4)
    if broken:
        impact(34,26,32.55,6.3)
        for j in range(7):
            angle=j*pi*2/7
            u,v=34+6*cos(angle),26+6*sin(angle)
            a,b=2*cos(angle),2*sin(angle)
            mesh([(u-b,v+a,32.7),(u+a-b,v+b+a,32.6),(u+a+b,v+b-a,32.6),
                  (u+b,v-a,33.1),(u-a,v-b,34+j%3)],[(0,1,2,3,4)],plate if j%2 else steel)

        for j in (-2,1):
            tube((30,26+j,32.91),(38,26+j,33.3),.24,rust)
            tube((34+j,22,33.3),(34+j,30,33.4),.21,steel)
        impact(21,10,32.56,3.1)
        impact(42,13,33.05,1.55)
        crack([(32,12,32.5),(30,8,32.5),(33,6,32.5),(32,3,32.5),(32,1.95,32),(31,-1.58,27),(32,-1.65,23)],.55)
    for (m,b),(v,f) in pieces.items():
        offset=V((col*CW*PX,0,0))
        obj=mesh_object(m.name,[point-offset for point in v],f,m,False)
        obj.location=offset
        if b:
            mod=obj.modifiers.new('edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

if STEP in ('block','preview','render','finish'):
    sc=reset()
    short_shadows()
    build(0)
    build(1)
    mesh_object('ground',[(-10,-30,0),(50,-30,0),(50,10,0),(-10,10,0)],[(0,1,2,3)]).is_shadow_catcher=True
    preview=STEP in ('block','preview')
    camera(sc,2*CW,CH,4)
    render(sc,NAME+'_'+(STEP if preview else 'render')+'.png',4 if preview else 22,transparent=True)
    if preview:
        c=load(PATH+STEP+'.png',1.1,1.12,1.4)
        bg=np.full(c.shape[:2]+(3,),(207,169,114))
        img=np.clip(c[...,2::-1]+bg*(1-c[...,3:4]/255),0,255).astype(np.uint8)
        if STEP=='block':
            a=frame(312,0)[2]
            y,x=np.mgrid[:CH*4,:CW*4]/4
            src=a[np.clip(((y-AY)/.884+32).astype(int),0,101),np.clip(((x-AX)/.884+66).astype(int),0,127)]
            mask=(y>=AY-32*.884)&(( (src>0)&(src<14))|((src>=159)&(src<=168)))
            ref=np.where(mask[...,None],PAL[src],bg[:,:CW*4])
            model=img[:,:CW*4]
            img=np.hstack([ref,(ref+model)//2,model]).astype(np.uint8)
        K.png(PATH+STEP+'_view.png',img.shape[1],len(img),img.tobytes())
        if STEP=='block':
            subprocess.run(['sips','-Z','1450','-s','format','jpeg',PATH+'block_view.png','--out',DESIGN+'outline.jpg'],check=True)
    if STEP!='finish': sys.exit()

def bounds(mask,scale):
    y,x=np.where(mask)
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])/scale

def pack():
    sheet=load(PATH+'render.png',vivid=1.1,contrast=1.12,blue=1.4)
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
        target=(old-[66,32,66,32])*.884+[66,32,66,32]
        print('requested scale bounds',target,'delta',new-target,'size',new[2:]-new[:2])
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
    prior=open(OUT+'/queue/'+NAME+'-v1.hds','rb').read()
    assert data[:20]==prior[:20] and len(data)<=1.3*len(prior)
    records={}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+j*36)
        header=20+j*36
        assert data[header:header+16]==prior[header:header+16]
        before=struct.unpack_from('<4i',prior,header+16)
        print('tile crop old vs new',before,(x,y,cw,ch))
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

if STEP in ('pack','finish'):
    pack()
    check()
