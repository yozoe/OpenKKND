"""Bike & Sidecar. Queue steps: preview, render, pack, or finish (render and pack). Run check with bundled Python."""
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

blue=(.032,.253,.76)
denim=(.012,.063,.32)
bone=(.39,.267,.131)
black=(.041,.032,.026)
leather=(.102,.077,.059)
iron=(.197,.189,.179)
steel=(.394,.38,.35)
rust=(.22,.079,.029)
brass=(.47,.266,.071)
def oval(p,r,c):
    v=[]
    for a in np.linspace(-1.54,1.54,10):
        for b in np.arange(16)*math.pi/8:
            v.append(np.array(p)+np.array(r)*(math.cos(a)*math.cos(b),math.cos(a)*math.sin(b),math.sin(a)))
    soft.add(v,M.grid_faces(10,16),M.speckle(len(v),c,.19))
def pipe(a,b,r,c,n=12):
    soft.tube([a,b],r,c,n)
def box(p,r,c):
    hard.box(np.subtract(p,r),np.add(p,r),c)
def disc(x,y,z,h,r,c):
    pipe((x,y,z),(x,y,z+h),r,c,32)

def biker(gun,bob):
    # Positive X is the rider's left. Keep both grips in the vehicle's frame.
    y,z=(3,10.5) if gun else (4,10.6+bob)
    sy,sz=(2,16.4) if gun else (.35,17.3+bob)
    skin=(.405,.18,.053) if gun else (.204,.267,.125)
    spot=(.24,.084,.029) if gun else (.145,.116,.052)
    oval((0,y,z),(3,2,2),black)
    pipe((0,y,z+.25),(0,y,z+1),2.7,leather)
    # Rounded hide hump, with a scalloped trailing hem and stitched seam.
    w=4.35 if gun else 3.95
    vest=blue if gun else (.115,.066,.038)    # two blue backs would look like one body
    oval((0,sy+1,sz-.45),(w,3.68,3.91 if gun else 4.47),vest)
    pipe((0,y,z+.7),(0,sy+.8,sz),[3.03,w-.3],vest)
    for i in range(-2,3):
        pipe((1.33*i,sy+3.3,sz-.4),(1.24*i,y+2.81-.28*abs(i),z+.18+.61*(i%2)),
             [1.23,.09],vest if i%2 else tuple(.75*c for c in vest))
    for i in range(3):
        a=.35+i*.33
        h=3.91 if gun else 4.47
        pipe((-.49,sy+1+3.68*math.sin(a),sz-.45+h*math.cos(a)),
             (.49,sy+1+3.68*math.sin(a+.09),sz-.45+h*math.cos(a+.09)),.14,leather)
    hy,hz=(-.54,18.25) if gun else (-3.64,18.27+bob)
    pipe((0,sy,sz+.2),(0,hy,hz),[2.05,1.41],skin)
    oval((0,hy,hz),(2.38 if gun else 1.93,2.27,2.29),skin)
    oval((-.18,hy-1.45,hz-1.04),(1.57 if gun else 1.19,1,1.16),skin)
    oval((0,hy-2.34,hz-1.14),(.94,.15,.17),black)
    oval((-.1,hy-2.21,hz-.51),(.48,.49,.46),skin)
    if gun:
        oval((.98,hy-1.87,hz+.1),(1.03,.65,.93),(.39,.117,.064))
        oval((-1,hy-2,hz+.07),(.57,.23,.27),black)
        pipe((-1.79,hy-1.65,hz+.73),(-.39,hy-2.2,hz+.28),.4,skin)
        for x,dy,dz in [(1,-.91,1.57),(1.85,.18,1.08),(.56,.61,1.87),(2,.97,.3)]:
            pipe((x,hy+dy,hz+dz),(x+.72,hy+dy+.55,hz+dz+1.12),[.84,.21],bone,6)
    else:
        for x,dy,dz,r in [(-1,-.4,1.52,.94),(.63,.41,1.93,.71),(-1.56,.61,.62,.65),(.34,-1,1.82,.46)]:
            oval((x,hy+dy,hz+dz),(r,r,r),skin)
            oval((x,hy+dy,hz+dz+.8*r),(.49*r,.57*r,.27*r),spot)
        for side in (-1,1):
            x=side*.97
            r=.92 if side<0 else .72
            eye=hz+.18*side
            pipe((side*1.8,hy+.93,hz),(side*1.71,hy-1.69,eye),.29,leather)
            for depth,rad,col in [(1.82,r,black),(2.27,r*.83,iron),(2.47,r*.62,(.8,.29,.018))]:
                oval((x,hy-depth,eye),(rad,.31,rad),col)
    for s in (-1,1):
        if not gun:    # the sidecar hides the gunner's legs
            knee=(s*3.84,-1.42,10+bob)
            foot=(s*3.65,.13,5.48)
            pipe((s*1.65,y,z),knee,[2.02,1.45],leather)
            oval(knee,(1.31,1.37,1.42),skin)
            pipe(knee,foot,[1.22,1],skin)
            pipe(foot,np.array(foot)*.47+np.array(knee)*.53,1.26,black)
            oval(np.add(foot,(0,-.66,-.19)),(1.29,2.02,1.02),black)
        big=gun and s==1
        shoulder=(s*3.82,sy-.4,sz+(.56 if big else -.49))
        elbow=(s*(5.13 if big else 4.84),-.52,13.51) if gun else (s*5.98,.44,12.13+bob)
        hand=(s*2,-3,13.1) if gun else (s*4.67,-6.34,14.12+bob)
        r=2.49 if big else (1.28 if gun else .94)
        oval(shoulder,(r+.31,r+.29,r+.35),skin)
        pipe(shoulder,elbow,[r+.1,r*.86],skin)
        oval(elbow,(r,r,r),skin)
        pipe(elbow,hand,[r,r*.54],skin)
        for loc,offset in [(shoulder,(.67*s,-.42,.58)),(elbow,(.78*s,-.57,.13))]:
            oval(np.add(loc,np.multiply(offset,r+.19)),(.38*r,.33*r,.32*r),spot)
        if big:
            for x,dy,dz in [(3.69,2,2.02),(5.12,1.05,1.98),(5.91,-.31,1.42),(6,.85,.68),(4.01,-.55,2.32)]:
                pipe((x,shoulder[1]+dy,shoulder[2]+dz),
                     (x+.86,shoulder[1]+dy+.81,shoulder[2]+dz+1.19),[.98,.19],bone,6)
        else:
            oval((s*3.76,sy-.17,sz+.36),(1.33,1.78,1.09),vest)
        wrist=np.subtract(elbow,hand)
        for lo,hi,width,col in [(.14,.39,1,leather),(.23,.29,1.06,iron)]:
            pipe(hand+lo*wrist,hand+hi*wrist,width*(1.61 if big else 1.03),col)
        oval(hand,(1.21,1.08,1.03),skin)

LOWER=3    # the gunner stands this much below the socket, inside the sidecar

def gunner():
    # Only what looks out of the sidecar: this layer is always in front of the driver.
    disc(0,-2.59,9,3.45,1.17,iron)
    disc(0,-2.59,11,.53,1.58,steel)
    box((0,-4.72,13.25),(1.64,3.17,1.5),steel)
    box((0,-4.52,14.84),(1.29,2.5,.27),iron)
    pipe((0,-7,13.31),(0,-13.55,13.31),.94,steel)
    pipe((0,-13.56,13.31),(0,-13.68,13.31),.66,black)
    for i in range(5):
        oval((0,-8.42-i,14.16),(.36,.33,.15),black)
        box((1.92,-5.17,13.75-i*.72),(.36,1.11,.27),brass)
    biker(True,0)

def bike(f,mount):
    # Wheel hubs at (539,293), (1041,236) on the 1536-wide sheet.
    for x,y,r,half,hub in [(0,-16,3.16,1.17,(539,293)),(0,9.55,5.69,3.32,(1041,236)),(18.4,0,4,1.36,(539,293))]:
        class Rubber:
            def get(self,a,b):
                k=(46 if r<5 else 97)/r
                return pixels[np.rint(hub[1]+b*k).astype(int),np.rint(hub[0]+a*k).astype(int)]
        M.wheel(soft,Rubber(),(0,0),r,x,half,y,f*.24,18,(.03,.028,.027))
        pipe((x-half-.22,y,r),(x+half+.22,y,r),r*.25,iron)
    bob=.42*f
    box((0,1,5.9),(2.51,4.1,2.64),black)
    oval((0,-2.56,10.47+bob),(2.74,4.18,1.84),iron)
    oval((0,-2.68,11.52+bob),(2.2,3.4,1.1),blue)
    oval((0,4,9+bob),(3.14,3.05,1.14),leather)
    for s in (-1,1):
        x=s*1.66
        a=(x,-16,3.16)
        b=(x,-5.76,13.72+bob)
        pipe(a,b,.61,steel)
        pipe(a,np.add(a,(0,4.93,5.1)),.65,iron)
        for k in (.14,.49,.79):
            p=np.array(a)*(1-k)+np.array(b)*k
            pipe(p,p+(0,.45,.46),.73,rust if k==.49 else steel)
        soft.tube([b,(s*3,-6.34,14.12+bob),(s*5.69,-6.34,14.12+bob)],.41,iron)
        soft.tube([(x,-5.7,12),(s*2.3,-3,3),(s*4,3,3),(s*4,9.55,5.7)],.53,iron)
        for i in range(5):
            disc(x,-1.99,5.52+i*.78,.37,1.61,iron if i%2 else steel)
        pipe((s*3,3,4),(s*4.52,11,6.68),.66,leather)
    pipe((0,-5,12),(0,-7.56,12),1.42,iron)
    pipe((0,-7.55,12),(0,-7.84,12),1.08,(.7,.41,.12))
    box((9.3,0,3.98),(8.31,1.7,1.12),iron)
    for x in (4.25,6,13.8,16.3):
        box((x,0,4),( .36,1.79,1.18),rust)
        box((x+.53,.7,5.12),(.54,.67,.08),steel)
    x,y,z=mount
    # The sidecar: a tub around the gunner, part of the bike, so that the driver can hide it.
    top=z-LOWER+9.4
    pipe((x,0,4),(x,y,3.4),1.69,iron)
    pipe((x,y,2.6),(x,y,top),[4.1,5.1],iron,32)
    pipe((x,y,top-4.3),(x,y,top-1.1),[4.84,5.2],blue,32)
    for h in (2.7,top-4.7,top-.8):
        disc(x,y,h,.55,4.35 if h<3 else 5.3,rust if h<3 else steel)
    disc(x,y,top-.1,.2,4.5,black)
    for a in np.arange(12)*math.pi/6:
        oval((x+5.25*math.cos(a),y+5.25*math.sin(a),top-2.6),(.33,.33,.33),steel)
    for s in (-1,1):
        oval((s*1.23,-3.7,12.04+bob),(.48,.82,.14),rust)
        oval((s*1.37,-3.33,12.12+bob),(.36,.49,.1),steel)
        oval((s*2.1,-.7,8.5),(.64,1.33,.47),black)
    biker(False,bob)

def build(row,mount=None):
    global soft,hard
    soft,hard=M.Mesh(),M.Mesh()
    if row==2: gunner()
    else: bike(row,mount)
    shift=0 if row==2 else -5.55
    W=Matrix.Scale(PX,4) @ Matrix.Translation((shift,0,0))
    if row==2: W=W @ Matrix.Translation((0,0,-LOWER))
    soft.out('hide',W,.64,.08)
    hard.out('metal',W,.55,.25,False,.024)

def weather():
    # Object coordinates keep grease and abraded patches fixed under rotation.
    for mat in ('hide','metal'):
        nt=bpy.data.materials[mat].node_tree
        base=nt.nodes['Principled BSDF'].inputs['Base Color']
        src=base.links[0].from_socket
        tex=nt.nodes.new('ShaderNodeTexCoord')
        noise=nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value=.43
        noise.inputs['Detail'].default_value=3
        nt.links.new(tex.outputs['Object'],noise.inputs[0])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        a,b=ramp.color_ramp.elements
        a.position,b.position=.31,.67
        a.color=(.4,.34,.32,1)
        b.color=(1.26,1.19,1.09,1)
        ramp.color_ramp.elements.new(.46).color=(1.09,1.09,1.09,1)
        nt.links.new(noise.outputs[0],ramp.inputs[0])
        mult=nt.nodes.new('ShaderNodeVectorMath')
        mult.operation='MULTIPLY'
        nt.links.new(src,mult.inputs[0])
        nt.links.new(ramp.outputs[0],mult.inputs[1])
        nt.links.new(mult.outputs[0],base)

def draw(pre):
    global pixels
    sc=reset()
    # Preserve the approved wheel texture and its original hub coordinates.
    im=bpy.data.images.load(str(design/'sheet-v1.png'))
    pixels=np.array(im.pixels[:]).reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    dirs=[0,3,6,12] if pre else range(16)
    for row in range(3):
        spots=[]
        for col,d in enumerate(dirs):
            a=math.pi-d*math.pi/8
            loc=ground(col*68+31,row*64+34+(0 if row==2 else 6))
            if row==2:
                spots.append((a,loc))
                continue
            dx,dy=attachment(d,row)
            R=Matrix.Rotation(a,3,'Z')
            # Invert the camera projection at the top of the socket.
            m=R.inverted() @ Vector((dx,(6-dy-6*CE)/SE,6))
            q=R@m
            err=math.hypot(q.x-dx,6-q.y*SE-q.z*CE-dy)
            print('socket',row,d,round(err,5))
            assert err<.01
            m.x+=5.55
            M.place(lambda:build(row,m),[(a,loc)])
    M.place(lambda:build(2),spots)
    weather()
    w=len(dirs)*68
    # Separate shadow catcher for the two chassis rows.
    mesh_object('road',[ground(x,y) for x,y in [(-10,133),(w+10,133),(w+10,-10),(-10,-10)]],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,192,4)
    render(sc,name+('_preview.png' if pre else '_sheet.png'),6 if pre else 18,True)

if step in ('preview','render','finish'):
    draw(step=='preview')
if step in ('pack','finish'):
    sheet=load(str(out/'bike_sidecar_sheet.png'),vivid=1.15,contrast=1.15)
    p=Pack()
    for row,(t,f) in enumerate(rows+[(1024,0)]):
        for d in range(16):
            p.add(name,70,t+4*d,d,f,sheet,d,row%3,(68,64),(31,34))
    p.save(name)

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
    assert len(seen)==count==len(index)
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
