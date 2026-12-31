"""War mastodon. Steps: block, preview, swing, body0..body9, gun, pack, check, gallery. Use finish for all production renders and packing."""
import os, sys, struct, math, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import kknd_assets as K
root=Path(K.R)
name='war_mastodon'
design=root/'art/design'/name
out=root/'art/prototype/out'
packfile=root/'bin/HD'/f'{name}.hds'
step=sys.argv[-1]
L=K.L(str(root/'bin/LEVELS/640/SPRITES.LVL'))
pal=np.array(K.mapitem(K.L(str(root/'bin/LEVELS/640/SURV_01.LVL')))[1],np.uint8)
base=L.tab('MOBD')[38]
gun,idle,walk=1472,1600,1728

def frame(t,d,f=0):
    return L.u(L.u(base+t+d*4)+4+4*f)

def mount(d):
    return np.array(struct.unpack_from('<ii',L.d,L.u(frame(idle,d)+24)+4))/256

def layer(tile,t,d,f,at,index=None):
    p=frame(t,d,f)
    x,y=np.rint(at-4*np.array(struct.unpack_from('<ii',L.d,p))).astype(int)
    i=L.u(p+12)
    if index is None:
        w,h,b,_,_=L.sprite(i)
        a=np.frombuffer(b,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        rgb=pal[a]
        alpha=(a[...,None]!=0)*255
    else:
        w,h,v=K.raw_hash(L,i)
        dx,dy,w,h,o=index[v,w,h,L.u(i+4)&1]
        x+=dx
        y+=dy
        a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        rgb,alpha=a[...,2::-1],a[...,3:]
        assert np.frombuffer(data,np.uint8,w*h,o+w*h*4).max()>200
    h,w=rgb.shape[:2]
    H,W=tile.shape[:2]
    s=np.s_[max(0,-y):min(h,H-y),max(0,-x):min(w,W-x)]
    dst=tile[max(0,y):min(H,y+h),max(0,x):min(W,x+w)]
    dst[:]=np.minimum(255,rgb[s]+dst*(1-alpha[s]/255))

if step=='reference':
    img=np.full((6*344,4*384,3),165,np.uint8)
    for j in range(24):
        d=j if j<16 else 4
        tile=img[j//4*344:][:344,j%4*384:][:,:384]
        if j<22:
            layer(tile,idle if j<16 else walk,d,0 if j<16 else j-16,(192,184))
        if j<16 or j>=22:
            layer(tile,gun,6 if j==23 else d,0,(192,184)+mount(d)*4)
        if j<16: print(d,mount(d))
    K.png(str(design/'original.png'),img.shape[1],img.shape[0],img.tobytes())
    sys.exit()

rows=[(walk,f) for f in range(10)]+[(idle,0),(gun,0)]
for t,f in rows:
    for d in range(16):
        seq=L.u(base+t+d*4)
        assert seq+4+4*f in L.ptr and seq+(44 if t==walk else 8) not in L.ptr
        if t!=gun:
            assert L.u(frame(t,d,f)+24)==L.u(frame(idle,d)+24)

if step=='check':
    data=packfile.read_bytes()
    magic,v,s,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,v,s,count)==(b'KHDS',1,4,176)
    index={}
    for j in range(count):
        rec=struct.unpack_from('<4I4iI',data,20+j*36)
        index[rec[:4]]=rec[4:]
    assert len(index)==count
    prior=out/(name+'_pass1.hds')
    if prior.exists():
        previous=prior.read_bytes()
        assert previous[:20]==data[:20]
        assert set(index)=={struct.unpack_from('<4I',previous,20+36*j) for j in range(count)}
    for dx,dy,w,h,o in index.values():
        b,g,r,a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(-1,4).astype(int).T
        mask=np.frombuffer(data,np.uint8,w*h,o+w*h*4)
        blue=(b>r*2)&(b>g*1.35)&(a>242)&(b>50)
        assert blue.any() and (mask[blue]>128).all()
    print('Verified',count,'sprite keys and team masks')
    cases=[(idle,d,0) for d in range(16)]+[(walk,d,f) for d in (4,7) for f in range(10)]
    # Keep full 4x pairs in the inspection sheets. Reduce only the final overview.
    img=np.empty((6*424,6*2*488,3),np.uint8)
    for j,(t,d,f) in enumerate(cases):
        for hd in range(2):
            tile=img[j//6*424:][:424,(j%6*2+hd)*488:][:,:488]
            tile[:]=(207,175,125) if j%2 else (218,188,139)
            at=np.array([232,218])
            layer(tile,t,d,f,at,index if hd else None)
            layer(tile,gun,d,0,at+4*mount(d),index if hd else None)
    for t,f in rows:
        for d in range(16):
            layer(np.zeros((488,488,3),np.uint8),t,d,f,(244,244),index)
    def save(a,n):
        K.png(str(out/(name+'_'+n+'.png')),a.shape[1],a.shape[0],a.tobytes())
    # Four pairs per line, nine lines.
    img=img.reshape(6,424,6,976,3).transpose(0,2,1,3,4).reshape(9,4,424,976,3).transpose(0,2,1,3,4).reshape(3816,3904,3)
    save(img,'pairs')
    save(img[:848,1952:],'diagonal')
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',str(out/(name+'_pairs.png')),'--out',str(design/'check.jpg')],check=True)
    sys.exit()

from common import *
from hdpack import Pack,load
from vehicles import place
from math import sin,cos,pi
import random
V=Vector
bodycell=(124,120)
bodyanchor=(58,61)
gcell=(72,68)
ganchor=(36,34)
def sheet(tag):
    return str(out/(name+'_'+tag+'.png'))

# Coordinates are original pixels. +Y points towards the trunk.
colors=dict(fur=(.087,.076,.074),mane=(.15,.13,.122),deep=(.052,.044,.042),
    skin=(.096,.082,.079),dust=(.12,.091,.068),nail=(.24,.195,.145),
    bone=(.39,.34,.26),hide=(.048,.025,.016),rope=(.24,.148,.072),
    blue=(.012,.087,.316),edge=(.022,.166,.48),navy=(.006,.029,.093),
    iron=(.088,.082,.079),steel=(.196,.181,.16),rust=(.16,.061,.022),
    black=(.009,.006,.004),eye=(.56,.21,.029))
parts={}
weights=[]
def add(c,v,f):
    vs,fs=parts.setdefault(c,([],[]))
    start=len(vs)
    vs.extend(V(p)*PX for p in v)
    fs.extend(tuple(start+i for i in face) for face in f)

def finish():
    for c,(v,f) in parts.items():
        plate=c in ('blue','patch','edge','navy','flap','cover')
        hard=plate or c in ('iron','steel','rust','barrel')
        m=material(c,colors[c],.79 if hard else .98,.22 if hard else 0,
                   .16 if plate else .46 if c=='cloth' else .33,
                   9 if c=='cloth' else 4.2,.015 if hard else .08)
        nt=m.node_tree
        nodes=nt.nodes
        if not any(n.type=='TEX_COORD' for n in nodes):
            noise=next(n for n in nodes if n.type=='TEX_NOISE')
            noise.inputs['Detail'].default_value=3
            gamma=next(n for n in nodes if n.type=='GAMMA')
            gamma.inputs['Gamma'].default_value=1.12 if not hard else 1.6
            nt.links.new(nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
            bs=nodes['Principled BSDF']
            bs.inputs['Specular IOR Level'].default_value=.21 if hard else .01
            if c=='strand':
                attr=nodes.new('ShaderNodeAttribute')
                attr.attribute_name='tip'
                mix=nodes.new('ShaderNodeMixRGB')
                nt.links.new(attr.outputs['Fac'],mix.inputs[0])
                mix.inputs[1].default_value=(.042,.034,.029,1)
                mix.inputs[2].default_value=(.27,.246,.219,1)
                nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
        o=mesh_object(c,v,f,m,not plate and c!='plank')
        if c=='strand':
            attr=o.data.attributes.new('tip','FLOAT','POINT')
            attr.data.foreach_set('value',np.asarray(weights,np.float32))
            weights.clear()
    parts.clear()

def rings(c,rs):
    n=len(rs[0])
    f=[]
    for j in range(len(rs)-1):
        for i in range(n):
            k=j*n+i
            l=j*n+(i+1)%n
            f.append((k,l,l+n,k+n))
    f.extend([tuple(reversed(range(n))),tuple(range((len(rs)-1)*n,len(rs)*n))])
    add(c,[p for r in rs for p in r],f)

def tube(c,pts,r,n=12):
    pts=list(map(V,pts))
    rs=[]
    if isinstance(r,(float,int)):r=[r]*len(pts)
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if not i: a=V((1,0,0)) if abs(tangent.x)<.9 else V((0,1,0))
        b=tangent.cross(a).normalized()
        a=b.cross(tangent)
        rs.append([p+float(r[i])*(a*cos(2*pi*k/n)+b*sin(2*pi*k/n)) for k in range(n)])
    rings(c,rs)

def ball(c,p,r,n=14):
    x,y,z=p
    a,b,h=r
    rings(c,[[(x+a*cos(t)*cos(u),y+b*cos(t)*sin(u),z+h*sin(t))
             for u in [k*2*pi/n for k in range(n)]]
             for t in np.linspace(-1.56,1.56,n//2+2)])

def box(c,p,r):
    x,y,z=p
    a,b,h=r
    rings(c,[[(x+i*a,y+j*b,z+k*h) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))] for k in (-1,1)])

colors.update(faded=(.082,.152,.394),cloth=(.062,.134,.375),fur=(.112,.095,.088),mane=(.154,.134,.121),
    strand=(.14,.13,.12),deep=(.07,.058,.051),plank=(.127,.078,.046),
    blue=(.042,.093,.288),cover=(.059,.121,.328),edge=(.032,.079,.243),
    navy=(.015,.037,.115),flap=(.019,.043,.144),hem=(.183,.133,.094),
    patch=(.036,.081,.26),bone=(.394,.34,.275),barrel=(.246,.233,.217),strap=(.091,.048,.028))

def bundle(q,n,d,width):
    # Three narrow, slightly fanned ribbons share a curved centre line.
    across=n.cross(d).normalized()
    for j in (-1,0,1):
        root=q+across*(width*j*.81)+n*random.uniform(-.09,.09)
        length=random.uniform(.77,1.09)
        light=random.uniform(.28,1.15)
        vs=[]
        for t,w in ((0,.44),(.41,.51),(.78,.33),(1,.05)):
            centre=root+d*(length*t)+n*(.39*sin(t*pi)) + across*(j*width*.92*t+width*.36*sin(6*t+j))
            side=across*width*w
            vs.extend((centre-side,centre+side))
            weights.extend([light*(.09+.91*t)]*2)
        add('strand',vs,[(k,k+1,k+3,k+2) for k in (0,2,4)])

def fleece(p,r,count,short=False):
    for i in range(count):
        u=random.uniform(0,2*pi)
        z=random.uniform(-.82,.98)
        a=math.sqrt(1-z*z)
        n=V((a*cos(u),a*sin(u),z))
        q=V(p)+V([n[k]*r[k] for k in range(3)])
        flow=V((0,-1.65,-2.35))
        tangent=flow-n*flow.dot(n)
        length=random.uniform(1.25,2.45) if short else random.uniform(4.7,7.1)
        d=tangent.normalized()*length+n*(.42 if short else -.18)
        bundle(q+n*.08,n,d,.22 if short else .29)

def leg(hip,knee,ankle,foot,s):
    for a,b,rad,rad2 in [(hip,knee,5.95,5),(knee,ankle,5,3.9)]:
        for k in range(116):
            u=random.uniform(0,2*pi)
            t=random.random()
            n=V((cos(u),sin(u),0))
            q=a.lerp(b,t)+n*(rad+(rad2-rad)*t)
            d=(b-a).normalized()*random.uniform(3.7,5.65)+n*.12
            d.y-=.93
            d.z=max(d.z,1.5-q.z)
            bundle(q,n,d,.265)
    ball('dust',foot,(4.28,4.68,3.29))
    for i in (-1,0,1):
        ball('nail',foot+V((2.28*i,3.85-.73*abs(i),-1.55)),(1.18,1.43,1.47),10)

def tack():
    # Continuous cloth over a shaped saddle tree. Folds run down to the torn skirt.
    def cloth(s,y,t):
        ripple=.71*sin(y*1.87+.54*t)+.48*sin(y*3.1-t)+.17*sin(y*5.2+t*3)+.24*sin(y*.7+t)
        a=t*1.94
        x=(13.5+ripple)*sin(a)+max(0,t-.63)*12
        z=26+15.7*cos(a)+.105*(y+7)+ripple*.53
        return V((s*x,y-1.3*t,z))
    for s in (-1,1):
        vs=[]; fs=[]
        for i in range(85):
            y=-20+i*.28125
            end=1.105-.24*(abs(y+8)/12)**2+random.uniform(-.05,.05)
            for j in range(20):
                p=cloth(s,y,min(j/16,end) if j<15 else .875+(end-.875)*(j-14)/5)
                vs.append(p)
                k=len(vs)-1
                if i and j: fs.append((k-21,k-1,k,k-20)[::s])
        # Separate the faded crests and the dust worked up from the ragged hem.
        groups={}
        for face in fs:
            k=max(face)
            i,j=divmod(k,20)
            c='cloth'
            if j>=17.3+1.45*sin(i*.4)+random.uniform(-1.7,1.7): c='hem'
            elif i in (1,84): c='strap'
            elif abs(vs[k].x)>14.25 and j<15: c='faded'
            groups.setdefault(c,[]).append(face)
        for c,faces in groups.items():
            add(c,vs,faces)

        for i in range(84):
            p=vs[20*i+19]
            for j in range(2):
                tip=p+V((s*.23,j*.32-.28,-random.uniform(.55,2.2)))
                add(random.choice(['hem','deep','strap']),[p,vs[20*i+39],tip],[(0,1,2)])
        for i in range(0,84,2):
            k=20*i+19
            a,b=vs[k],vs[k+40]
            c=vs[k-1-random.randrange(4)]
            add(random.choice(['hem','navy','strap']),[q+V((s*.26,0,0)) for q in [a,b,c]],[(0,1,2)])
        for y in (-13,1):
            def strap(t,off=0):
                return cloth(s,y+off,t)+V((s*.58,0,.45))
            for off in (-.5,0,.5):
                tube('strap',[strap(t,off) for t in np.linspace(0,1.09,32)],.58,8)
            p=strap(.69)
            box('iron',p+V((s*.54,0,0)),(.42,1.63,1.54))
            box('hide',p+V((s*.95,0,0)),(.14,1.06,.91))
            tube('steel',[p+V((s*1.1,-1,0)),p+V((s*1.1,.52,0))],.2)
            for u in [-1,1]:
                ball('steel',p+V((s*1.04,0,u*1.19)),(.26,.42,.25),8)
        for k in range(2):
            pts=[]
            for i in range(27):
                t=i/26
                p=cloth(s,-13+14*t,.4+.18*sin(pi*t)+k*.04)
                pts.append(p+V((s*(1.38+.12*sin(31*t)),0,.84)))
            tube('rope',pts,.41,7)
    box('hide',(0,-6,41),(7.7,7.4,1.4))
    for c,z,r in [('iron',42,6.8),('steel',43,6.6),('iron',44,6.25)]:
        tube(c,[(0,-6,z),(0,-6,z+1)],r,32)

    for i in range(-3,4):
        x=i*1.55
        h=math.sqrt(5.9**2-(abs(x)+.74)**2)
        box('plank',(x,-6,44.99),(.735,h,.04))
    for k in range(16):
        a=k*pi/8
        ball('steel',(6*cos(a),-6+6*sin(a),45),(.31,.31,.08),8)

def face():
    fleece((0,-7,25),(12,19,13),670)
    fleece((0,6,28),(12,11,14),720)
    fleece((0,14,30),(9,9,11),920,True)
    tube('deep',[(0,-24,30),(0,-27,23),(.6,-28,16)],[1.4,.8,.47])
    tube('deep',[(.6,-28,17),(1,-28,15),(1.4,-28.6,12)],[.62,1.22,.08])
    for s in (-1,1):
        ball('deep',(s*8,16,28),(2.65,4,5))
        ball('skin',(s*9.4,16.8,28),(1.34,3.3,4.35))
        tube('mane',[(s*9,19,30),(s*10.6,17,32),(s*10.5,14,31),(s*10,14,27)],[.93,.94,.7,.24])
        ball('black',(s*4.8,22.05,28.8),(1.24,1.2,.94))
        ball('eye',(s*5.27,23,29),(.35,)*3,8)
        tube('mane',[(s*3,23,31),(s*6,22,30.7),(s*8,19,29)],[1.38,1.22,.66])
        ball('skin',(s*4,20,23),(2.4,3,3))
    for i in range(13):
        z=27-1.54*i
        y=24-max(0,z-19)*.4-max(0,12-z)*.4
        r=1.65+(z-7)*.102
        tube('mane',[(0,y,z+.49),(0,y+.61,z),(0,y,z-.52)],[r,r+.13,r],14)

def turret():
    # Open breech, overlapping roof sheets and swept guards, all above the bearing.
    tube('iron',[(0,0,.42),(0,0,1.5)],6,24)
    box('navy',(0,0,1.34),(6.8,7.8,.64))
    box('black',(0,-.6,3.7),(5.92,4.4,2.1))
    box('blue',(0,5.6,4),(6.76,2.51,2.9))
    box('blue',(0,-.4,6.42),(6.8,7.6,.56))
    for s in [-1,1]:
        box('patch' if s<0 else 'cover',(s*3.24,2.6,7.08),(3.14,4.52,.28))
        box('blue',(s*6.35,-.3,4),(.69,7.8,2.88))
        box('edge',(s*6.97,1.4,4),(.2,4.74,2.4))
        box('iron',(s*6.34,-8.06,4),(.72,.18,2.64))
        for x in (2.94,5.12):
            x*=s
            tube('iron',[(x,7,3.63),(x,11,3.63)],1.09)
            tube('steel',[(x,10,3.63),(x,11.8,3.63)],.91)
            # Continuous profile down into the bore.
            rs=[[(x+r*cos(a*pi/8),y,3.63+r*sin(a*pi/8)) for a in range(16)] for y,r in
                [(11,.68),(27.6,.58),(27.8,.67),(29,.67),(29,.42),(26,.42)]]
            rings('barrel',rs[::-1])
            tube('black',[(x,27,3.63),(x,27.15,3.63)],.41)
        profile=[(7,-.4,1.7),(8,-8,1.3),(12,-15.8,5.1),(13,-15.2,6),(11,-6,6.6),(9,-1,3.6)]
        rings('flap',[[(s*(x+dx),y,z+dz) for x,y,z in profile] for dx,dz in [(0,0),(3.18,.38)]])
        tube('iron',[(s*(x+2.9),y,z+.36) for x,y,z in profile[2:]],.34,6)
        for x,y,z in profile[2:]:
            ball('rust',(s*(x+2.92),y,z+.56),(.66,.96,.19),7)
            ball('steel',(s*(x+2.94),y,z+.68),(.39,.5,.19),7)
        for x,y in [(5.8,6.5),(.74,6.5),(.74,-1.2),(5.8,-1.2),(5.9,-6.55)]:
            z=7.36 if y>-2 else 6.98
            tube('iron',[(s*x,y,z-.04),(s*x,y,z+.18)],.41,8)
            ball('steel',(s*x,y,z+.17),(.32,.32,.09),8)
        for x,y,dx,dy in [(1,7.08,2.32,0),(4.78,7.08,1.54,0),(6.27,4.3,0,2.7),
                          (6.27,-1.8,0,2.35),(.25,-1.8,1.8,0),(3.6,-1.8,2.7,0)]:
            x+=random.uniform(-.34,.2) if dx else 0
            tube('steel',[(s*x,y,7.36),(s*(x+dx*.41),y+dy*.41,7.36),
                          (s*(x+dx),y+dy,7.36)],[.085,.32,.07],6)
        for i in range(4):
            box('iron',(s*(3.26+.65*i),-6.92,3.3),(.22,.66,1.06))
    for y in (-3.5,-4.52):
        tube('rope',[(-7.42,y,1.32),(-7.42,y,6.5),(-6.4,y,7.58),(0,y+.5,7.64),(6.4,y,7.58),(7.42,y,6.5),(7.42,y,1.32)],.49,8)
    finish()

def swing(sc):
    # Same broad phase as swing_check. Even the lowest flap must clear
    # the entire animal, so no face below its lower bound can overlap.
    from mathutils.bvhtree import BVHTree
    def capture(fn):
        before=set(sc.objects)
        fn()
        vs,fs=[],[]
        for ob in set(sc.objects)-before:
            off=len(vs)
            vs.extend(v.co/PX for v in ob.data.vertices)
            fs.extend([off+i for i in p.vertices] for p in ob.data.polygons)
            bpy.data.objects.remove(ob,do_unlink=True)
        return vs,fs
    w,t=capture(cannon)
    for f in range(10):
        v,faces=capture(lambda:beast(f))
        b=[p-V((0,-6,45)) for p in v]
        top=max(p.z for p in b)
        high=[face for face in faces if max(b[i].z for i in face)>=-.01]
        hull=BVHTree.FromPolygons(b,high)
        gaps=[]
        for j in range(16):
            rot=Matrix.Rotation(-j*pi/8,3,'Z')
            gunverts=[rot@p for p in w]
            gap=min(p.z for p in gunverts)-top
            assert gap>.3 and not hull.overlap(BVHTree.FromPolygons(gunverts,t))
            gaps.append(round(gap,2))
        print('swing',f,gaps,flush=True)

def proof(tag,tiles):
    # Composite with the real pivot before passing the sprites to ground_check.
    blob=bytearray()
    head=struct.pack('<4s4I',b'KHDS',1,4,len(tiles),0)
    for img in tiles:
        h,w=img.shape[:2]
        head+=struct.pack('<4I4iI',0,0,0,0,0,0,w,h,20+36*len(tiles)+len(blob))
        blob+=img[:,:,:4].tobytes()+img[:,:,4].tobytes()
    path=out/(name+'_'+tag+'.hds')
    path.write_bytes(head+blob)
    return str(path)
def ground_test(new):
    old=str(out/(name+'_baseline.hds'))
    args=[old+':2,3',new+':2,3']
    args.extend(str(root/'bin/HD'/(u+'.hds'))+':0,4' for u in ['oil_tanker','berserker','bazooka','mekanik'])
    subprocess.run(['/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13',
                    str(root/'art/prototype/ground_check.py'),str(out/(name+'_grounds.png')),*args],check=True)
def composite(file,d):
    buf=file.read_bytes()
    records={}
    for i in range(176):
        r=struct.unpack_from('<4I4iI',buf,20+i*36)
        records[r[:4]]=r[4:]
    canvas=np.zeros((416,448,5),np.uint8)
    for t in (idle,gun):
        p=frame(t,d)
        im=L.u(p+12)
        w,h,v=K.raw_hash(L,im)
        dx,dy,w,h,o=records[v,w,h,L.u(im+4)&1]
        x,y=np.array([216,224])+[dx,dy]-4*np.array(struct.unpack_from('<ii',L.d,p))
        if t==gun: x,y=np.rint([x,y]+4*mount(d)).astype(int)
        tile=np.frombuffer(buf,np.uint8,w*h*4,o).reshape(h,w,4)
        dst=canvas[y:y+h,x:x+w]
        dst[:,:,:4]=np.minimum(255,tile+dst[:,:,:4]*(1-tile[:,:,3:4]/255))
        dst[:,:,4]=np.where(tile[:,:,3]>127,np.frombuffer(buf,np.uint8,w*h,o+w*h*4).reshape(h,w),dst[:,:,4])
    return canvas

def compare(path,dirs):
    def on_sand(px):
        return np.clip(px[:,:,2::-1]+(1-px[:,:,3:4]/255)*[207,174,127],0,255).astype(np.uint8)
    def grid(arr,cols):
        return np.vstack([np.hstack(arr[i:i+cols]) for i in range(0,len(arr),cols)])
    old=[composite(out/(name+'_pass1.hds'),d) for d in dirs]
    proof('baseline',old)
    if path:
        new=[composite(path,d) for d in dirs]
    else:
        px=load(sheet('preview'),1.15,1.15)
        new=[t[20:436,16:464] for t in np.hsplit(px,len(dirs))]
    newpath=proof('trial',new)
    if not path:
        rgb=np.vstack([np.hstack(list(map(on_sand,row))) for row in (old,new)])
        K.png(sheet('detail'),896,832,rgb.tobytes())
        enlarged=rgb.repeat(2,0).repeat(2,1)
        K.png(sheet('zoom'),1792,1664,enlarged.tobytes())
        return
    target=out/(name+'_goal.bmp')
    subprocess.run(['sips','-z','1664','2496','-s','format','bmp',str(design/'gameview.png'),'--out',str(target)],check=True)
    goal=np.frombuffer(target.read_bytes(),np.uint8,offset=54).reshape(1664,2496,3)[:,:,::-1]
    big=grid([on_sand(new[i]) for i in [3,2,0,4]],2).repeat(2,0).repeat(2,1)
    top=np.hstack([goal,big])
    orig=[]
    for d in dirs:
        canvas=np.full((416,448,3),[207,174,127],np.uint8)
        at=np.array([216,224])
        layer(canvas,idle,d,0,at)
        layer(canvas,gun,d,0,at+4*mount(d))
        orig.append(canvas)
    small=np.vstack([np.hstack(orig),np.hstack(list(map(on_sand,old))),np.hstack(list(map(on_sand,new)))])
    small=small.reshape(624,2,224*len(dirs),2,3).mean((1,3))
    bottom=np.full((624,top.shape[1],3),[207,174,127],np.uint8)
    i=(bottom.shape[1]-small.shape[1])//2
    bottom[:,i:i+small.shape[1]]=small
    rgb=np.vstack([top,bottom])
    png=out/(name+'_compare.png')
    K.png(str(png),rgb.shape[1],rgb.shape[0],rgb.tobytes())
    dest=design/'wasteland.jpg' if path else out/(name+'_preview.jpg')
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',str(png),'--out',str(dest)],check=True)
    if os.environ.get('MASTODON_GROUNDS'): ground_test(newpath)

block=step=='block'
def beast(f,mirror=1):
    random.seed(38)
    ball('fur',(0,-7,25),(12,19,13))
    ball('fur',(0,6,28),(12,11,14))
    ball('mane',(0,14,30),(9,9,11))
    ball('skin',(0,19,26),(6,5,8))
    for s in [-1,1]:
        for front in [0,1]:
            j=(f+(5 if s*mirror<0 else 0))%10
            reach=([13,9,5,1,-2,-3,3,11,16,17] if front else [-29,-25,-26,-25,-21,-17,-14,-18,-22,-26])[j]
            lift=([0,0,0,0,0,2,5,6,4,1] if front else [1,4,6,4,2,0,0,0,0,0])[j]
            hip=V((s*8,6 if front else -17,26))
            foot=V((s*11,reach,3.3+lift))
            knee=hip.lerp(foot,.51)+V((s*2,-3 if front else 1,1+lift*.35))
            ankle=foot+V((0,-1,4))
            tube('fur',[hip,knee,ankle,foot],[6,5,3.9,4])
            if block: ball('skin',foot,(4.2,4.6,3.3))
            else: leg(hip,knee,ankle,foot,s)
        points=[(s*(4+9.6*sin(t*1.89)),20+26*sin(t*1.7),23-13*sin(2.57*t)) for t in np.linspace(0,1,26)]
        tube('bone',points,np.linspace(1.49,.16,26))
    tube('skin',[(0,20,29),(0,24,19),(0,24,12),(0,22,7)],[4,3,2,1.7])
    if not block:
        face()
        tack()
        finish()
        return
    box('blue',(0,-6,39),(9,8,3))
    tube('iron',[(0,-6,42),(0,-6,45)],5)
    finish()

def cannon():
    random.seed(1472)
    if not block: return turret()
    box('blue',(0,0,3),(7,8,3))
    for s in [-1,1]:
        rings('blue',[[(s*x,y,z) for x,y,z in [(7,-1,2),(8,-7,2),(14,-16,5),(12,-6,4)]] for _ in [0]]+
            [[(s*x,y,z) for x,y,z in [(8,-1,2),(9,-7,2),(16,-16,5),(14,-6,4)]]])
        for x in (3,5.2):
            tube('steel',[(s*x,8,2.4),(s*x,29,2.4)],.63)
    finish()

def pack_all():
    pack=Pack()
    for f in range(10):
        pixels=load(sheet('body'+str(f)),vivid=1.15,contrast=1.15)
        # Find clear seams between projections, including long tusk shadows.
        peak=pixels[:,:,3].max(axis=0).reshape(-1,4).max(axis=1)
        seams=[0]
        for d in range(1,16):
            mid=d*bodycell[0]
            seam=min(range(mid-7,mid+13),key=lambda x:(max(peak[x-1],peak[x]),abs(mid-x)))
            seams.append(seam)
        seams.append(16*bodycell[0])
        for d in range(16):
            left,right=seams[d:d+2]
            tile=pixels[:,4*left:4*right]
            cell=(right-left,bodycell[1])
            anchor=(bodyanchor[0]+d*bodycell[0]-left,bodyanchor[1])
            pack.add(name,38,walk+4*d,d,f,tile,0,0,cell,anchor)
            if L.u(L.u(frame(idle,d)+12)+8)==L.u(L.u(frame(walk,d,f)+12)+8):
                pack.add(name,38,idle+4*d,d,0,tile,0,0,cell,anchor)
    pixels=load(sheet('gun'),vivid=1.15,contrast=1.15)
    for d in range(16):
        pack.add('quad',38,gun+4*d,d,0,pixels,d,0,gcell,ganchor)
    assert len(pack.found)==176
    pack.save(name)



if step=='gallery':
    compare(packfile,list(range(0,16,2)))
    sys.exit()
if step=='pack':
    pack_all()
    sys.exit()
def draw(step):
    sc=reset()

    if step=='swing':
        swing(sc)
        sys.exit()
    preview=step in ('block','preview')
    weapon=step=='gun'
    dirs=[4,6] if step=='preview' else [0,2,4,6,8,12] if block else list(range(16))
    cw,ch=gcell if weapon else bodycell
    ax,ay=ganchor if weapon else bodyanchor
    spots=[]
    guns=[]
    for col,d in enumerate(dirs):
        angle=-d*pi/8
        origin=np.array((col*cw+ax,ay))
        target=origin+mount(d)
        bearing=Matrix.Rotation(angle,3,'Z')@V((0,-6,45))
        pos=ground(*target)-PX*bearing
        pos.z=0
        pos.y-=45*PX*CE/SE
        pt=pos/PX+bearing
        error=np.linalg.norm(np.array([pt.x,-pt.y*SE-pt.z*CE])-target)
        print('bearing',d,round(error,4),flush=True)
        assert error<.01
        spots.append((angle,pos))
        guns.append((angle,ground(*(origin if weapon else target),0 if weapon else 45*PX)))
    nr=1
    if not weapon:
        for row in range(nr):
            if preview:
                for d,spot in zip(dirs,spots):
                    if step=='preview':
                        place(lambda:beast(1),[spot])
                        continue
                    place(lambda:beast([6,5,5,5,1,9,9,3,2,3,9,9,1,5,5,5][d],-1 if d>8 else 1),[spot])
            else:
                place(lambda:beast(int(step[4:])),spots[:9])
                place(lambda:beast(int(step[4:]),-1),spots[9:])
    if not weapon and not block:
        mesh_object('sand',[(-30,-100,0),(220,-100,0),(220,20,0),(-30,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    if preview or weapon:
        place(cannon,guns)
    if block:
        grey=material('grey',(.24,)*3)
        for obj in sc.objects:
            if obj.type=='MESH': obj.data.materials[0]=grey
    camera(sc,cw*len(dirs),ch*nr,4)
    render(sc,os.path.basename(sheet(step)),2 if preview else (8 if weapon else 4),transparent=True)
    if block:
        pix=load(sheet(step),1,1)
        pairs=[]
        for j,d in enumerate(dirs):
            a=np.full((ch*4,cw*4,3),180,np.uint8)
            at=np.array(bodyanchor)*4
            layer(a,idle,d,0,at)
            layer(a,gun,d,0,at+4*mount(d))
            b=pix[:,j*cw*4:(j+1)*cw*4]
            over=a*(1-b[:,:,3:4]/510)+b[:,:,2::-1]*.5
            pairs.append(np.hstack((a,over)))
        rgb=np.vstack(pairs).astype(np.uint8)
        K.png(sheet('outline'),rgb.shape[1],rgb.shape[0],rgb.tobytes())
        subprocess.run(['sips','-s','format','jpeg',sheet('outline'),'--out',str(design/'outline.jpg')],check=True)

    if step=='preview':
        compare(None,dirs)

if step in ('finish','coat'):
    swing(reset())
    for part in ([] if step=='coat' else ['gun'])+['body'+str(i) for i in range(10)]:
        draw(part)
    pack_all()
    compare(packfile,list(range(0,16,2)))
else:
    draw(step)
