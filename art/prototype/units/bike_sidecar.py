"""Bike & Sidecar. Queue steps: block, swing, preview, render, pack or finish.
Preview and finish render and pack, then test the rotating layer against both
driving frames. Run check with bundled Python for pack and map comparisons.
"""
import sys, struct, math, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
name='bike_sidecar'
root=Path(K.R)
design=root/'art/design'/name
out=root/'art/prototype/out'
packfile=root/'bin/HD'/f'{name}.hds'
L=K.L(str(root/'bin/LEVELS/640/SPRITES.LVL'))
base=L.tab('MOBD')[70]
rows=[(896,0),(1024,1),(768,0)]
def frame(t,d,f):
    return L.u(L.u(base+t+4*d)+4+4*f)
def attachment(d,f):
    return np.array(struct.unpack_from('<ii',L.d,L.u(frame(1024,d,f)+24)+4))/256

step=sys.argv[-1]
if step!='check':
    from common import *
    import vehicles as M
    from hdpack import Pack,load

# In original pixels. Gun layer starts on the bearing at Z=6.
block=step=='block'
blue=(.012,.059,.282)
ink=(.012,.009,.008)
rubber=(.048,.042,.038)
iron=(.195,.18,.157)
pale=(.31,.295,.269)
skin=(.365,.185,.108)
hide=(.16,.098,.063)
rust=(.21,.082,.032)

def oval(p,r,c):
    v=[]
    for a in np.linspace(-1.54,1.54,10):
        for b in np.arange(16)*math.pi/8:
            v.append(np.array(p)+np.array(r)*(math.cos(a)*math.cos(b),math.cos(a)*math.sin(b),math.sin(a)))
    soft.add(v,M.grid_faces(10,16),c)

def pipe(a,b,r,c,n=12):
    soft.tube([a,b],r,c,n)

def box(p,r,c):
    hard.box(np.subtract(p,r),np.add(p,r),c)

def disc(x,y,z,h,r,c):
    pipe((x,y,z),(x,y,z+h),r,c,32)

def scaled(c,t):
    return tuple(np.asarray(c)*t)

def along(a,b,t):
    return np.asarray(a)*(1-t)+np.asarray(b)*t

def band(a,b,t,u,r,c):
    pipe(along(a,b,t),along(a,b,u),r,c,16)

def wheel(x,y,r,w,f):
    if block:
        pipe((x-w,y,r),(x+w,y,r),r,rubber,32)
        return
    front=y<-10
    # Revolve a rounded casing, with two offset rows of chevron lugs.
    N=24 if front else 16
    def point(u,h,a):
        return (x+w*u,y+r*h*math.sin(a),r+r*h*math.cos(a))
    def ring(profile,c):
        n=48
        v=[point(u,h,2*math.pi*j/n) for u,h in profile for j in range(n)]
        soft.add(v,M.grid_faces(len(profile),n,False),c)
    inner=.68 if front else .47
    ring([(-.72,inner),(-1,inner+.09),(-.99,.85),(-.7,.94),(.7,.94),(.99,.85),(1,inner+.09),(.72,inner)],rubber)
    for s in (-1,1):
        for i in range(N):
            a=2*math.pi*i/N+f*math.pi/N
            v=[point(s*u,h,a+(k+u*(.04 if front else .145))) for h in (.89,1) for u in (0,.87) for k in (0,3.95/N)]
            hard.add(v,[(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)],
                     scaled((.101,.085,.069),1.45 if i in (1,2,7,12) else .83))
        ring([(s*u,h) for u,h in ((.46,inner-.1),(.82,inner-.1),(.94,inner),(.8,inner+.04))],pale if front else iron)
        if front:
            for i in range(7):
                a=(i+f*.5)*math.tau/7
                pipe(point(s*.48,.16,a),point(s*.59,.62,a+.35),.101,iron)
        else:
            pipe((x,y,r),(x+s*w*.81,y,r),r*inner,ink,24)
        pipe((x,y,r),(x+s*(w+.34),y,r),r*.245,iron,16)
        pipe((x+s*w,y,r),(x+s*(w+.59),y,r),r*.14,pale,6)

def cloth(g,waist,neck):
    # Staggered hems, raised folds and repaired hide stitched into the back.
    n=32
    v=[]; colours=[]
    for row,(t,w,h) in enumerate([(-.13,3.38,2.64),(.12,3.08,2.37),(.31,3.2,2.56),(.49,3.43,2.63),(.72,3.8,2.77),(.93,3.91,2.53),(1.12,3.48,1.88),(1.21,2,.94)]):
        for j in range(n):
            a=math.tau*j/n
            fold=math.cos(a*7+t*2)+.51*math.sin(a*11-t)
            wear=(j*7%9)/9 if row==0 else 0
            p=along(waist,neck,t-.19*wear)
            p[0]+=(w+.25*fold)*math.cos(a)
            p[1]+=(h+.34*fold)*math.sin(a)
            p[2]+=.27*math.sin(a*3+t)+(.69*math.sin(a) if not g else 0)
            v.append(p)
            col=scaled(blue,(1.01+.56*fold)*(.43 if row in (0,2) else 1.14))
            if (row,j) in [(1,9),(1,10),(2,10),(4,4),(5,4),(5,5),(6,16),(0,24)]: col=hide
            colours.append(col)
    soft.add(v,M.grid_faces(8,n),colours)
    if g:
        strap=[v[i*n+j] for i,j in enumerate([11,11,10,9,8,7,6,5])]
        soft.tube(strap,.34,hide)
        oval(strap[4],(.57,.43,.57),iron)
    else:
        for j in (5,7,9,11):
            soft.tube([v[32*i+j] for i in (4,3,2,1,0)], [.16,.31,.45,.54,.04],scaled(blue,.66 if j==9 else 1.38))
        oval(v[4*n+9],(.83,.54,.39),hide)
    for idx in (2,4,6):
        soft.tube([v[n*idx+j] for j in range(5,11)],.105,scaled(blue,.46))

def face(p,g):
    def at(x,y,z):
        return np.add(p,(x,y,z))
    oval(at(0,-.83,-1.04),(1.41,1.19,1.35),scaled(skin,.8))
    for s in (-1,1):
        oval(at(s*1.77,-.36,-.38),(.36,.38,.6),skin)
        oval(at(s*.76,-1.77,.03*s),(.61,.34,.24 if s<0 else .37),hide)
        pipe(at(s*1.35,-1.45,.48),at(s*.23,-1.97,.22),.295,skin)
        oval(at(.94*s,-1.56,-.62),(.66,.47,.58 if s<0 else .86),skin)
    pipe(at(0,-1.8,.35),at(.1,-2.27,-.8),[.23,.43],skin)
    oval(at(.14,-1.95,-1.34),(.72,.18,.13),ink)
    for t in (0,.4):
        pipe(at(-1.1,-1.56,.81+t),at(.64,-1.71,.73+t),.092,scaled(skin,.55))
    for i in range(3):
        oval(at(-.85+.75*i,1.31,.99),(.42,.45,.58),scaled(hide,1.27))
    for z in (-2.35,-2.84):
        oval(at(0,.64,z),(2.35,2.51,.78),scaled(hide,1.6 if z<-2.5 else 1))

def limbs(g,knee,boot,elbow,hand,s):
    oval(knee,(1.37,1.29,1.37),rubber)
    for t in (.13,.49,.68):
        band(knee,boot,t,t+.12,1.19,hide if t<.5 else iron)
    oval(np.add(boot,(0,-.7,-.1)),(1.04,1.14,.71),skin)
    oval(np.add(boot,(0,-.18,-.59)),(1.17,1.82,.32),ink)
    for dy in (-.98,-.37):
        pipe(np.add(boot,(-.92,dy,.13)),np.add(boot,(.92,dy,.13)),.32,hide)
    oval(elbow,(1.05,1.08,1.06),skin)
    band(elbow,hand,.47,.8,1.01,hide)
    band(elbow,hand,.56,.67,1.08,iron)
    for i in (-1,0,1):
        oval(np.add(hand,(i*.5,-.54,.13)),(.32,.55,.56),skin)

def gun_detail():
    # Open bore, darker internal surface, a worn ferrule at the muzzle.
    profile=[(-5,1.14),(-6.1,1.31),(-6.42,1.13),(-12.94,1.03),(-13,1.16),(-13.55,1.16),(-13.55,.8),(-9,.8)]
    v=[]; c=[]
    for i,(y,r) in enumerate(profile):
        for j in range(24):
            a=math.tau*j/24
            v.append((r*math.cos(a),y,16+r*math.sin(a)))
            c.append(ink if i>=6 else iron if i==4 else pale)
    soft.add(v,M.grid_faces(len(profile),24,False),c)
    for y in (-2.5,-4.9,-5.7):
        pipe((0,y,16),(0,y-.28,16),1.49,iron,20)
    box((0,-3,17.14),(1.22,2.07,.25),scaled(iron,1.45))
    box((0,-4.76,17.63),(.24,.33,.31),ink)
    for s in (-1,1):
        pipe((s*1.86,-.65,13.9),(s*1.86,-.65,16.3),.44,hide)
        pipe((0,-1,15.2),(s*1.86,-.65,15),.41,iron)
        for y in (-2,-3.96):
            pipe((s*1.5,y,16),(s*1.79,y,16),.32,pale,6)
    disc(0,-2,1.2,.62,1.51,rust)
    disc(0,-2,1.82,.45,1.58,iron)
    disc(0,-2,12,.64,1.29,iron)

def deck(m):
    # The fixed outer race must depth-test against the driver. The smaller
    # rotating hub, pedestal and both feet stay on the independent layer.
    x,y,z=m
    for dz,h,r,c in [(0,.9,5.55,blue),(0,.18,5.59,iron),(.86,.16,5.57,pale),
                     (1,.1,5.24,blue),(1.1,.09,4.42,iron)]:
        disc(x,y,z+dz,h,r,c)
    for a in (.32,1.89,3.65,4.22,5.33):
        oval((x+5.48*math.cos(a),y+5.48*math.sin(a),z+.76),(.39,.55,.24),hide)

def fittings(m,b):
    x,y,_=m
    oval((0,4,8.75+b),(2.93,3.78,1.23),hide)
    pipe((0,-5,10+b),(0,-7,13+b),1.04,iron)
    box((0,-6.5,12.62+b),(1.96,.68,.48),iron)
    for s in (-1,1):
        a=(s*1.52,-16,3.55)
        end=(s*1.52,-6,13+b)
        for t,u,r,c in [(0,.07,.86,iron),(.07,.49,.77,pale),(.49,.57,.86,rust),(.58,.62,.8,iron),(.89,.98,.85,iron)]:
            band(a,end,t,u,r,c)
        pipe((s*3.94,-7,13+b),(s*6.13,-7,13+b),.59,hide)
        soft.tube([(s*1.68,-6,12+b),(s*2.37,-3,3),(s*3,4,3),(s*3.15,9.55,5.38)],.52,iron)
        pipe((s*2.4,0,3.57),(s*4.59,0,3.57),.45,iron)
        for i in range(4):
            disc(s*1.87,-1.43,5+i*.77,.43,1.27,scaled(iron,1.44))
        pipe((s*2.73,2.77,4.4),(s*3.1,6.85,6.1),.65,iron)
        oval((s*1.69,-4.6,10.77+b),(.63,.97,.46),iron)
        oval((s*2.4,-2.79,10.24+b),(.28,.72,.45),rust)
        oval((s*2.53,1,6.51),(.37,1.4,1.02),ink)
    disc(0,-4,11.54+b,.38,.81,iron)
    for u in (4.8,x+5.34):
        box((u,y,4.2),(.57,1.32,.98),rust)
        disc(u,y,5.1,.38,.43,iron)
    pipe((x+5,y,4.35),(x+7.8,y,4.35),.86,iron)
    disc(x,y,5.22,.62,4.83,rubber)

def finish_materials():
    # Oil tanker weathering ramp in local coordinates on the steel and woven cloth.
    for key in ('hide','metal'):
        nt=bpy.data.materials[key].node_tree
        base=nt.nodes['Principled BSDF'].inputs['Base Color']
        src=base.links[0].from_socket
        tex=nt.nodes.new('ShaderNodeTexCoord')
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=.48
        noise.inputs['Detail'].default_value=2
        nt.links.new(tex.outputs['Object'],noise.inputs[0])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        a,b=ramp.color_ramp.elements
        a.position,b.position=.32,.67
        a.color=(.46,.41,.37,1)
        b.color=(1.43,1.39,1.34,1)
        ramp.color_ramp.elements.new(.46).color=(1.1,1.1,1.1,1)
        nt.links.new(noise.outputs[0],ramp.inputs[0])
        mult=nt.nodes.new('ShaderNodeVectorMath')
        mult.operation='MULTIPLY'
        nt.links.new(src,mult.inputs[0])
        nt.links.new(ramp.outputs[0],mult.inputs[1])
        nt.links.new(mult.outputs[0],base)

def crew(g,f):
    b=.32*f
    waist=(0,2.36 if g else 3.5,9 if g else 10+b)
    neck=(0,2.73,16.4) if g else (0,-1.6,15.7+b)
    head=(0,2.0,19.5) if g else (0,-4.52,17.5+b)
    oval(waist,(2.9,2,1.7),rubber)
    if block: pipe(waist,neck,[2.8,3.35],blue)
    else:
        cloth(g,waist,neck)
        face(head,g)
    oval(neck,(3.75,2.4,2.15),blue)
    oval(head,(1.84,1.94,2.22),skin)
    for s in (-1,1):
        knee=(s*3,-.55,8) if g else (s*3.32,-2,9+b)
        boot=(s*3,.2,2.15) if g else (s*3.5,0,4.5)
        pipe(waist,knee,[1.86,1.38],rubber)
        pipe(knee,boot,1.1,hide)
        oval(boot,(1.14,1.74,.85),hide)
        shoulder=(s*3.22,neck[1],neck[2]+.25*s)
        elbow=(s*4.05,1,13.2) if g else (s*4.54,-2,12.4+b)
        hand=(s*1.86,-.65,15) if g else (s*5,-7,13+b)
        oval(shoulder,(1.43,1.5,1.57),skin)
        if not block:
            cap=np.add(shoulder,(-s*.23,0,.95))
            oval(cap,(1.48,1.76,1.03),scaled(blue,1.21))
            soft.tube([cap+(s*.82,-1.24,.03),cap+(s*.91,0,.78),cap+(s*.7,1.36,.12)],.21,scaled(blue,.44))
            if (s<0)==g:
                oval(cap+(-.36*s,.48,.91),(.51,.74,.19),hide)
            else:
                soft.tube([cap+(s*.43,-1.4,.12),cap+(s*.62,-.3,.89),
                           cap+(s*.52,1.21,.38)],.29,scaled(blue,.34))
        pipe(shoulder,elbow,[1.31,1.05],skin)
        pipe(elbow,hand,[1.07,.77],skin)
        oval(hand,(1,.94,.87),skin)
        if not block: limbs(g,knee,boot,elbow,hand,s)

def gunner():
    if block:
        disc(0,0,.04,.86,5.55,blue)
    else:
        disc(0,0,1.21,.23,2.11,iron)
        disc(0,0,1.44,.14,1.91,blue)
    disc(0,-2,1.21,13.67,1.08,iron)
    box((0,-3,15.7),(1.55,2.6,1.39),iron)
    if not block: gun_detail()
    else: pipe((0,-5,16),(0,-13.55,16),1.08,pale)
    crew(True,0)

def bike(f,m):
    b=.32*f
    x,y,z=m
    wheel(0,-16,3.55,1.02,f)
    wheel(0,9.55,5.38,2.62,f)
    wheel(x+7.85,y,4.35,1.62,f)
    box((0,1,5.7),(2.55,4.1,2.8),rubber)
    oval((0,-3,10+b),(2.65,3.66,1.82),blue)
    for s in (-1,1):
        pipe((s*1.52,-16,3.55),(s*1.52,-6,13+b),.66,pale)
        pipe((s*2,1,4),(s*3.2,9.55,5.55),.59,iron)
    pipe((-5.9,-7,13+b),(5.9,-7,13+b),.47,iron)
    box(((x+7)/2,y,4.2),((x+7)/2,1.21,.87),iron)
    disc(x,y,4.95,1.05,4.55,iron)
    if not block:
        fittings(m,b)
        deck(m)
    crew(False,f)

def build(row,m=None,shift=0):
    global soft,hard
    soft,hard=M.Mesh(),M.Mesh()
    if row==2: gunner()
    else: bike(row,m)
    W=Matrix.Scale(PX,4) @ Matrix.Translation((shift,0,0))
    soft.out('hide',W,.77,.10)
    hard.out('metal',W,.62,.31,False,.022)

def socket(d,row):
    a=math.pi-d*math.pi/8
    dx,dy=attachment(d,row)
    R=Matrix.Rotation(a,3,'Z')
    m=R.inverted() @ Vector((dx,(6-dy-6*CE)/SE,6))
    q=R@m
    err=math.hypot(q.x-dx,6-q.y*SE-q.z*CE-dy)
    print('socket',row,d,round(err,5))
    assert err<.01
    # Quantized original anchors put the bearing as close as 8.55 px
    # to the bike. Keep the beam long enough for the full swept volume.
    shift=min(-5.55,m.x-11.55)
    m.x-=shift
    return m,shift

def outline(dirs):
    sheet=load(str(out/'bike_sidecar_block.png'),1,1)
    pal=np.array(K.mapitem(K.L(str(root/'bin/LEVELS/640/SURV_01.LVL')))[1])
    tiles=[]
    for j,d in enumerate(dirs):
        tile=np.full((256,272,3),[215,183,130],np.float32)
        mask=np.zeros((256,272))
        for row,t in enumerate((896,768)):
            x,y=(124,136) if not row else np.array([124,136])+attachment(d,0).astype(int)*4
            ptr=frame(t,d,0)
            ox,oy=struct.unpack_from('<ii',L.d,ptr)
            w,h,p,*_=L.sprite(L.u(ptr+12))
            a=np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            dst=tile[y-4*oy:][:4*h,x-4*ox:][:,:4*w]
            dst[a>0]=pal[a[a>0]]
            mask=np.maximum(mask,np.roll(sheet[row*256:][:256,j*272:][:,:272,3],(y-136,x-124),(0,1)))
        tile[mask>100]=tile[mask>100]*.5+np.array([155,190,208])*.5
        tiles.append(tile[24:224,24:224])
    a=np.hstack(tiles).astype('uint8').repeat(2,0).repeat(2,1)
    path=out/'bike_sidecar_outline.png'
    K.png(str(path),a.shape[1],a.shape[0],a.tobytes())
    subprocess.run(['sips','-s','format','jpeg',str(path),'--out',str(design/'outline.jpg')],check=True)

def draw(pre):
    sc=reset()
    dirs=[0,4,8,6,12] if block else range(16)
    spots=[]
    for row in ([0,2] if block else range(3)):
        for col,d in enumerate(dirs):
            a=math.pi-d*math.pi/8
            loc=ground(col*68+31,(1 if block and row==2 else row)*64+34+(0 if row==2 else 6))
            if row==2:
                spots.append((a,loc))
            else:
                m,shift=socket(d,row)
                M.place(lambda:build(row,m,shift),[(a,loc)])
    M.place(lambda:build(2),spots)
    w=len(dirs)*68
    if block:
        grey=material('grey',(.25,.25,.25))
        for o in sc.objects:
            if o.type=='MESH': o.data.materials[0]=grey
        camera(sc,w,128,4)
        render(sc,name+'_block.png',4,True)
        outline(dirs)
        return
    finish_materials()
    mesh_object('road',[ground(x,y) for x,y in [(-10,133),(w+10,133),(w+10,-10),(-10,-10)]],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,192,4)
    render(sc,name+'_sheet.png',5 if pre else 11,True)

if step=='block': draw(True)
if step in ('preview','render','finish'):
    draw(step=='preview')
if step in ('preview','pack','finish'):
    sheet=load(str(out/'bike_sidecar_sheet.png'),vivid=1.06,contrast=1.08,blue=.85)
    # Extend the team mask through dark creases missed by load's blue cutoff.
    b,g,r,a=sheet[...,:4].astype(float).transpose(2,0,1)
    sheet[...,4][(b>1.38*r)&(b>1.24*g)&(b>22)&(a>8)]=255
    p=Pack()
    for row,(t,f) in enumerate(rows+[(1024,0)]):
        for d in range(16):
            p.add(name,70,t+4*d,d,f,sheet,d,row%3,(68,64),(31,34))
    p.save(name)
    import bob; bob.restore(name)    # the second picture stands higher

def check():
    data=packfile.read_bytes()
    magic,v,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,scale)==(b'KHDS',1,4)
    index={}
    for j in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+36*j)
        index[rec[:4]]=rec[4:]
    seen=set()
    pal=np.asarray(K.mapitem(K.L(str(root/'bin/LEVELS/640/SURV_01.LVL')))[1],np.uint8)
    def layer(tile,t,d,f,x,y,hd):
        ptr=frame(t,d,f)
        ox,oy=struct.unpack_from('<ii',L.d,ptr)
        x,y=x-4*ox,y-4*oy
        im=L.u(ptr+12)
        if hd:
            w,h,key=K.raw_hash(L,im)
            k=key,w,h,L.u(im+4)&1
            seen.add(k)
            dx,dy,w,h,o=index[k]
            x,y=x+dx,y+dy
            a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4)
            assert (mask>200).sum()>60
            rgb,alpha=a[...,2::-1],a[...,3:]/255.
        else:
            w,h,p,*_=L.sprite(im)
            a=np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
            rgb,alpha=pal[a],(a[...,None]!=0)*1.
        h,w=rgb.shape[:2]
        assert x>=0 and y>=0 and y+h<=tile.shape[0] and x+w<=tile.shape[1],(t,d,x,y,w,h)
        dst=tile[y:y+h,x:x+w]
        dst[:]=np.minimum(255,rgb+dst*(1-alpha))
    canvas=np.empty((7*228,1584,3),np.uint8)
    cases=[(d,896,0,d) for d in range(16)]
    cases+=[(d,1024,f,d) for d in (3,10) for f in range(2)]
    cases.append((6,896,0,2))
    for j,(d,t,f,g) in enumerate(cases):
        for hd in range(2):
            tile=canvas[j//3*228:][:228,(j%3*2+hd)*264:][:,:264]
            tile[:]=(211,179,130) if j%2 else (223,193,144)
            x,y=120,124
            layer(tile,t,d,f,x,y,hd)
            dx,dy=(attachment(d,f)*4).astype(int)
            layer(tile,768,g,0,x+dx,y+dy,hd)
    for d in range(16):
        for f in range(2):
            layer(tile.copy(),1024,d,f,120,124,1)
    assert len(seen)==count==len(index)==48
    diagonals=[]
    for d in (2,6,10,14):
        x,y=d%3*528+264,d//3*228
        diagonals.append(canvas[y+12:y+216,x+14:x+218])
    zoom=np.concatenate(diagonals,axis=1).repeat(2,0).repeat(2,1)
    K.png(str(out/'bike_sidecar_diagonals.png'),zoom.shape[1],zoom.shape[0],zoom.tobytes())
    print('verified',count,'sprites')
    path=out/'bike_sidecar_check.png'
    K.png(str(path),1584,1596,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(path),'--out',str(design/'check.jpg')],check=True)

if step=='check':
    check()

def comparison():
    old=out/'queue/bike_sidecar-v2.hds'
    pal=np.array(K.mapitem(K.L(str(root/'bin/LEVELS/640/SURV_01.LVL')))[1])
    def decode(path):
        data=path.read_bytes()
        recs=[struct.unpack_from('<4I4iI',data,20+i*36) for i in range(struct.unpack_from('<I',data,12)[0])]
        def read(rec):
            w,h,o=rec[-3:]
            return np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)[:,:,[2,1,0,3]]
        return {r[:4]:(*r[4:6],read(r)) for r in recs}
    def composite(path,d):
        src=decode(path) if path else None
        tile=np.zeros((232,232,4),np.uint8)
        for t in (896,768):
            ptr=frame(t,d,0)
            x,y=116-4*np.array(struct.unpack_from('<ii',L.d,ptr))
            if t==768:
                x,y=np.array([x,y])+4*attachment(d,0).astype(int)
            im=L.u(ptr+12)
            if src:
                w,h,v=K.raw_hash(L,im)
                dx,dy,a=src[v,w,h,L.u(im+4)&1]
                x,y=x+dx,y+dy
            else:
                w,h,p,*_=L.sprite(im)
                b=np.frombuffer(p,np.uint8).reshape(h,w)
                a=np.dstack([pal[b],(b>0)*255]).repeat(4,0).repeat(4,1)
                a[a[:,:,3]==0]=0
            dst=tile[y:][:len(a),x:][:,:a.shape[1]]
            dst[:]=np.minimum(255,a+dst*(1-a[...,3:]/255))
        return tile
    def sand(a):
        return np.minimum(255,a[...,:3]+(1-a[...,3:]/255)*[213,181,133]).astype(np.uint8)
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype('uint8')
    def jpg(a,key):
        path=out/(name+'_'+key+'.png')
        K.png(str(path),a.shape[1],len(a),a.tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',str(path),'--out',str(design/(key+'.jpg'))],check=True,stdout=subprocess.DEVNULL)
    # ground_check centres layers independently. Give it pre-composited RGBA tiles.
    paths=[]
    rows=[]
    for i,path in enumerate((None,old,packfile)):
        tiles=[composite(path,d) for d in range(0,16,2)]
        rows.append(half(sand(np.hstack(tiles))))
        if i:
            p=out/f'bike_sidecar_ground{i}.hds'
            body=bytearray(20+36*8)
            for j,tile in enumerate(tiles):
                struct.pack_into('<2iI',body,44+36*j,232,232,len(body))
                body+=tile[:,:,[2,1,0,3]].tobytes()
            p.write_bytes(body)
            paths.append(str(p)+':0,3,6')
    ground_path=design/'ground.png'
    previous=ground_path.stat().st_mtime_ns if ground_path.exists() else None
    subprocess.run([sys.executable,str(root/'art/prototype/ground_check.py'),str(ground_path),*paths],check=True)
    if not ground_path.exists() or ground_path.stat().st_mtime_ns==previous:
        print('Chrome did not refresh ground.png. Run ground_check.py with', *paths)
    bmp=out/'bike_sidecar_goal.bmp'
    subprocess.run(['sips','-Z','680','-s','format','bmp',str(design/'gameview.png'),'--out',str(bmp)],check=True,stdout=subprocess.DEVNULL)
    data=bmp.read_bytes()
    w,h=struct.unpack_from('<ii',data,18)
    goal=np.frombuffer(data,np.uint8,offset=54).reshape(abs(h),w,3)[:,:,::-1]
    if h>0: goal=goal[::-1]
    big=np.vstack([np.hstack([sand(composite(packfile,d))[16:216,16:216] for d in pair]) for pair in [(6,12),(0,9)]]).repeat(2,0).repeat(2,1)
    board=np.full((1148,1480,3),[213,181,133],np.uint8)
    board[:800,680:]=big
    board[:len(goal),:680]=goal
    board[800:,276:1204]=np.vstack(rows)
    for i,path in enumerate((old,packfile)):
        t=sand(composite(path,6))
        board[455:635,i*190:i*190+180]=t[26:206,26:206]
    for j,label in enumerate(('berserker','bazooka','mekanik','oil_tanker')):
        px=list(decode(packfile.with_name(label+'.hds')).values())[6][-1]
        h,w=px.shape[:2]
        x=[40,162,284,405][j]
        board[780-h:780,x:x+w]=sand(px)
    jpg(board,'wasteland')
    def small(path):
        p=out/('bike_sidecar_'+path.stem+'.bmp')
        subprocess.run(['sips','-Z','640','-s','format','bmp',str(path),'--out',str(p)],check=True,stdout=subprocess.DEVNULL)
        b=p.read_bytes()
        w,h=struct.unpack_from('<ii',b,18)
        a=np.frombuffer(b,np.uint8,offset=54).reshape(abs(h),-1)[:,:3*w].reshape(abs(h),w,3)[:,:,::-1]
        return a if h<0 else a[::-1]
    jpg(np.hstack([small(design/k) for k in ('check-v3.jpg','check.jpg')]),'before-after')

if step=='check': comparison()

def swing():
    from mathutils.bvhtree import BVHTree
    def mesh(fn,*args):
        global soft,hard
        soft,hard=M.Mesh(),M.Mesh()
        fn(*args)
        v=np.vstack(soft.v+hard.v)
        faces=soft.f+[tuple(i+soft.n for i in face) for face in hard.f]
        return v,faces
    collisions=[]
    v,faces=mesh(gunner)
    guns=[BVHTree.FromPolygons((v@np.asarray(Matrix.Rotation(i*math.pi/8,3,'Z'))).tolist(),faces) for i in range(16)]
    for f in range(2):
        for d in range(16):
            m,_=socket(d,f)
            u,fs=mesh(bike,f,m)
            hull=BVHTree.FromPolygons((u-np.array(m)).tolist(),fs)
            hits=[i for i,g in enumerate(guns) if hull.overlap(g)]
            if hits: collisions.append((f,d,hits))
            for i in hits:
                a,b=hull.overlap(guns[i])[0]
                print('contact',i, np.mean(u[list(fs[a])],0), np.mean(v[list(faces[b])],0))
            print('swing',f,d,'overlaps',hits,flush=True)

    assert not collisions, collisions

if step in ('swing','preview','finish'): swing()
