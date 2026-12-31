"""Thunder Wasp. Save the old pack as out/wasp_pass1.hds before replacing it.
Queued Blender steps: block, preview, finish (or render0..3, pack).
Run reference, proof (preview gallery), check and gallery with numpy Python.
"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

D = K.R + 'art/design/wasp/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
pal = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
base = L.tab('MOBD')[82]


def frame(d, f):
    table = (896 if f < 3 else 576) + 4*d
    addr = L.u(L.u(base + table) + 4 + 4*(f % 3))
    return (*struct.unpack_from('<ii', L.d, addr), L.u(addr+12))


def original(d, f):
    x, y, im = frame(d, f)
    w, h, px, *_ = L.sprite(im)
    a = np.frombuffer(px, np.uint8).reshape(h, w)
    return x, y, a


if sys.argv[-1] == 'reference':
    canvas = np.full((7*120, 4*124, 3), 178, np.uint8)
    for i, (d,f) in enumerate([(d,0) for d in range(16)] + [(d,f) for f in (1,2,3) for d in (0,2,4,8)]):
        x,y,a = original(d,f)
        u,v = i%4*124+62-x, i//4*120+70-y
        q = canvas[v:v+len(a),u:u+a.shape[1]]
        q[a!=0] = pal[a[a!=0]]
    c = canvas.repeat(3,0).repeat(3,1)
    K.png(D+'original.png', c.shape[1],len(c),c.tobytes())
    for f in range(4):
        x,y,a=original(4,f)
        from collections import Counter
        print(f,x,y,a.shape,[(int(i),n,pal[i].tolist()) for i,n in Counter(a.flatten()).most_common(9)])
    sys.exit()

OUT = K.R+'art/prototype/out'
CW, CH = 120, 124
AX, AY = 60, 64

def check():
    import subprocess
    data = open(K.R+'bin/HD/wasp.hds','rb').read()
    assert struct.unpack_from('<4sIII',data)==(b'KHDS',1,4,64)
    records = {}
    for i in range(64):
        rec = struct.unpack_from('<4I4iI',data,20+36*i)
        records[rec[:4]] = rec[4:]
    def pair(d,f,red=False):
        x,y,a = original(d,f)
        im = frame(d,f)[2]
        w,h,v = K.raw_hash(L,im)
        dx,dy,w,h,offset = records[v,w,h,L.u(im+4)&1]
        rgba = np.frombuffer(data,np.uint8,w*h*4,offset).reshape(h,w,4)
        team = np.frombuffer(data,np.uint8,w*h,offset+4*w*h)
        assert (team.max()==0) == (f==3)
        rgb = np.full((CH*4,CW*8,3),(198,165,115),np.uint8)
        u,v = (AX-x)*4,(AY-y)*4
        a = a.repeat(4,0).repeat(4,1)
        old = rgb[v:v+len(a),u:u+a.shape[1]]
        old[a!=0] = pal[a[a!=0]]
        u += CW*4+dx
        v += dy
        new = rgb[v:v+h,u:u+w]
        color = rgba[...,2::-1].astype(np.int32)
        if red:
            # Exercise the game's recolour weights with a warm team palette.
            light = color @ [2,3,1]
            target = np.minimum(rgba[...,3:],light[...,None]*[190,48,20]//(pal[10].astype(int) @ [2,3,1]))
            color += np.trunc((target-color)*team.reshape(h,w,1)/255).astype(int)
        new[:] = color+np.rint(new*(1-rgba[...,3:]/255))
        return rgb
    for d in range(16):
        for f in range(4):
            pair(d,f)
    sample = np.vstack([pair(d,1,True) for d in (0,6)])
    K.png(OUT+'/wasp_red.png',sample.shape[1],len(sample),sample.tobytes())
    rows = []
    def tile(d,f,r,lo,hi):
        q = pair(d,f)
        return np.hstack([q[lo:hi,x-r:x+r] for x in (240,720)])
    for i in range(4):
        rows.append(np.hstack([tile(d,0,180,16,400) for d in range(i*4,i*4+4)]))
    for d in (4,6):
        rows.append(np.hstack([tile(d,f,240,12,480) for f in range(3)]))
    for i in range(4):
        rows.append(np.hstack([tile(d,3,180,152,396) for d in range(i*4,i*4+4)]))
    c = np.vstack(rows)
    path = OUT+'/wasp_check.png'
    K.png(path,c.shape[1],len(c),c.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',path,'--out',D+'check.jpg'],check=True)


if sys.argv[-1]=='check':
    check()
    sys.exit()


def gallery():
    import subprocess
    out = OUT+'/wasp_'
    sand = (198,165,115)
    def save(name,a):
        K.png(out+name+'.png',a.shape[1],len(a),a.tobytes())
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    def tile(data,i,d=None):
        a=np.full((496,480,3),sand,np.uint8)
        if d is not None:
            ox,oy,src=original(d,0)
            x,y=4*(AX-ox),4*(AY-oy)
        if not data:
            src=src.repeat(4,0).repeat(4,1)
            a[y:y+len(src),x:x+src.shape[1]][src>0]=pal[src[src>0]]
        else:
            dx,dy,w,h,p=struct.unpack_from('<4iI',data,36+36*i)
            if d is None:
                x,y=240-w//2,248-h//2
            else:
                x,y=x+dx,y+dy
            rgba=np.frombuffer(data,np.uint8,w*h*4,p).reshape(h,w,4)
            a[y:y+h,x:x+w]=np.clip(rgba[...,2::-1]+(1-rgba[...,3:]/255)*sand,0,255)
        return a
    old=open(out+'pass1.hds','rb').read()
    preview=sys.argv[-1]=='proof'
    new=open(out+'preview.hds' if preview else K.R+'bin/HD/wasp.hds','rb').read()
    index=lambda d: d if preview else d*4
    rows=np.vstack([np.hstack([half(tile(data,index(d) if data is new else 4*d,d))[10:202] for d in range(0,16,2)]) for data in (None,old,new)])
    top=np.full((928,1920,3),sand,np.uint8)
    subprocess.run(['sips','-z','640','960','-s','format','bmp',D+'gameview.png','--out',out+'goal.bmp'],check=True)
    bmp=open(out+'goal.bmp','rb').read()
    stride=struct.unpack_from('<H',bmp,28)[0]//8
    pic=np.frombuffer(bmp,np.uint8,640*960*stride,struct.unpack_from('<I',bmp,10)[0]).reshape(640,960,stride)
    top[80:720,:960]=pic[::1 if struct.unpack_from('<i',bmp,22)[0]<0 else -1,:,2::-1]
    for j,d in enumerate([6,12,0,10]):
        y,x=j//2*464,960+j%2*480
        top[y:y+464,x:x+480]=tile(new,index(d),d)[:464]
    # Each HD texel is half a display pixel in the browser.
    # Double the upper views for 4x game size. Keep the rows at game scale.
    large=top.repeat(2,0).repeat(2,1)
    strip=np.full((len(rows),3840,3),sand,np.uint8)
    for j in range(8):
        strip[:,480*j+120:480*j+360]=rows[:,240*j:240*j+240]
    save('wasteland',np.vstack((large,strip)))
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',out+'wasteland.png','--out',D+'wasteland.jpg'],check=True)
    line=[tile(new,index(6),6),tile(new,index(12),12)]
    for unit in ['berserker','bazooka','mekanik','oil_tanker']:
        line.append(tile(open(K.R+'bin/HD/'+unit+'.hds','rb').read(),6))
    save('line',half(np.hstack(line)[0:440]))
    save('detail',np.hstack([tile(new,index(d),d)[130:370,100:380] for d in [6,8,12,14]]).repeat(2,0).repeat(2,1))


if sys.argv[-1] in ('gallery','proof'):
    gallery()
    sys.exit()


from common import *
from hdpack import Pack, load
from vehicles import Mesh, place, grid_faces

W = Matrix.Scale(PX, 4)


def ball(m, p, size, color, n=20):
    a,b = np.meshgrid(np.arange(n)*2*math.pi/n, np.linspace(-1.56,1.56,n//2+1))
    v = np.stack((np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)),2).reshape(-1,3)
    m.add(v*size+p, grid_faces(len(a),n), color)


# Extents relative to origin (inclusive), from SPRITES. E body -30..27,
# -8..23, abdomen width 18. N shadow 25x49, S 25x48, SE 41x44.
# N spans 75/109/103, E vertical extents -55..23/-46..34/-30..48.
step = sys.argv[-1]
block = step=='block'
dark = (.061,.047,.037)
joint = (.095,.064,.044)
bone = (.324,.281,.241)
blue = (.035,.076,.242)
claw = (.298,.256,.207)


def block_body(f):
    m = Mesh()
    m.tube([(0,-14,-3),(0,0,-3),(0,12,-3)],[4,5,2.6],dark)
    ball(m,(0,0,-2),(6.6,8.2,7),blue)
    ball(m,(0,-13,-2),(6.8,6.6,6.8),blue)
    rings=[(7,2.1,-2),(10,5.8,-3),(14,8.5,-3.9),(17,9,-4.6),
           (20,8.6,-5.2),(24,6.8,-6.2),(27,4.5,-7.3),(29,1.3,-8.4)]
    m.tube([(0,y,z) for y,r,z in rings],[r for y,r,z in rings],bone)
    m.tube([(0,28,-7),(0,30,-9)],[2,.05],dark)
    for s in (-1,1):
        def limb(points,r,c):
            m.tube([(s*x,y,z) for x,y,z in points],r,c)
        ball(m,(s*4.9,-14,-2),(2.5,4.3,4.5),dark)
        limb([(2,-14,3),(3,-15,6),(4,-16,8),(4,-18,8),(3,-20,6),(3,-21,4)],
             [.82,.8,.72,.62,.46,.08],dark)
        limb([(4,-9,-5),(10,-14,-9),(11,-18,-10),(10,-24,-12),(7,-28,-14)],
             [2,2.4,2,1.5,.1],claw)
        for j in range(2):
            k = (f-1)*s*(-1)**j*.63 if f<3 else 0
            limb([(4,-4+6*j,-5),(10,-3+7*j,-11),(8,3+6*j+k,-23),
                  (6,5+6*j+k,-29),(5,6+6*j+k,-32)],[1.9,1.9,1.5,.93,.05],dark)
    m.out('Chitin',W,.9)


def block_wings(f, yaw):
    m = Mesh()
    t,u = np.meshgrid(np.linspace(0,1,101),np.linspace(-1,1,25),indexing='ij')
    r = np.interp(t,[0,.17,.45,.74,.89,.96,.99,1],[1.3,4.1,6.8,7.6,6.8,4.7,2.7,.1])
    for s in (-1,1):
        span = t*[32.5,49,46.5][f]
        x = 5+span*math.cos(yaw)
        y = -.8+u*r+2*t+s*span*math.sin(yaw)
        z = 2+t*[40.2,6.25,-16.5][f]+u*r*.06
        v = np.stack((s*x,y,z),-1)
        ids = np.arange(t.size).reshape(t.shape)[:-1,:-1].ravel()
        faces = np.stack((ids,ids+25,ids+26,ids+1),1)
        m.add(v.reshape(-1,3),faces[:,::s].tolist(),(.22,.19,.17))
    m.out('Wing',W,.95)


def shell_profile(y, profile):
    # Cubic Hermite interpolation keeps the tangent continuous across bands.
    knots, r, z = np.asarray(profile, float).T
    i = np.clip(np.searchsorted(knots, y)-1, 0, len(knots)-2)
    h = knots[i+1]-knots[i]
    u = (y-knots[i])/h
    def curve(values):
        slope = np.gradient(values, knots)
        slope[1:-1][np.diff(values)[:-1]*np.diff(values)[1:] <= 0] = 0
        return (values[i] + u*u*(3-2*u)*(values[i+1]-values[i])
                + h*u*(1-u)*((1-u)*slope[i]-u*slope[i+1]))
    return curve(r), curve(z)


def plate(m,start,end,profile,c,seed):
    # A rigid, rolled rear lip overlaps the recessed root of the next plate.
    t,a=np.meshgrid(np.linspace(0,1,41),np.arange(96)*math.pi/48,indexing='ij')
    y=start+(end-start)*t
    rad,mid=shell_profile(y,profile)
    front,back=y-start,end-y
    root=np.exp(-(front/.53)**2)
    lip=np.exp(-(back/.21)**2)
    r=rad+.14*np.sin(math.pi*t)-.31*root-.18*lip
    v=np.stack((r*np.sin(a),y,mid+.97*r*np.cos(a)),2)
    # Darker flanks and a narrow dirt line. Local rubbed spots affect
    # pigment only, so the edge and reflection remain continuous.
    tone=(.92+.16*np.cos(a)-.48*root-.38*lip
          +.08*np.exp(-((back-.39)/.20)**2))
    col=tone[...,None]*c
    dirt=np.exp(-back/.46)*(.42+.08*np.cos(5*a+seed))
    for angle,width,depth in [(2.37*seed+.45,.19,.64),(4.2*seed-1,.12,.43)]:
        dist=np.arccos(np.cos(a-angle))
        reach=depth*np.maximum(0,1-(dist/width)**2)*(1+.17*np.sin(28*a+seed))
        dirt+=.46*np.clip((reach-back)*6,0,1)
    stain=(.139,.095,.065) if c==bone else (.096,.075,.061)
    col+=(stain-col)*dirt[...,None]
    m.add(v.reshape(-1,3),grid_faces(len(t),96),col.reshape(-1,3))


def body(f):
    m = Mesh()
    m.tube([(0,-15,-3),(0,0,-3),(0,13,-3)],[4,4.6,2.5],dark)
    abdomen=[(6,2.1,-2),(8,3,-2.4),(10,5.7,-3),(12,7.55,-3.6),(15,9.02,-4.2),
             (17.8,9.34,-4.9),(20,9.05,-5.5),(23,7.75,-6.5),(26,5.25,-7.65),(28,2.8,-8.3),(29,1,-8.6)]
    chest=[(-20,.9,-3),(-18,4.8,-2.5),(-15,6.4,-2),(-12,6.6,-2),(-10,5.7,-2),
           (-8,4.7,-2),(-6,5.6,-1.4),(-3,6.5,-1),(0,6.7,-1),(3,5.8,-1.2),(5,4.3,-1.6),(7,2.6,-2),(9,2.8,-2.5)]
    for i,(p,q,c) in enumerate([(7,12,bone),(12,16.4,blue),(16.4,21.1,bone),
                                 (21.1,25,blue),(25,29,bone)]):
        plate(m,p-.24,q,abdomen,c,i)
    for i,(p,q) in enumerate([(-19.8,-10),(-10,-7.4),(-7.4,-2),(-2,4.7),(4.7,8)]):
        plate(m,p-.22,q,chest,blue,5+i)
    m.tube([(0,28,-8),(0,29,-8.65),(0,30.4,-9)],[1.8,1.13,.04],joint)
    for s in (-1,1):
        def limb(points,r,c):
            m.tube([(s*x,y,z) for x,y,z in points],r,c)
        def link(p,q,r,c):
            a,b=np.array(p),np.array(q)
            limb([a,.88*a+.12*b,.66*a+.34*b,.14*a+.86*b,b],
                 [r*.65,r*.98,r,r*.77,r*.59],c)
            ball(m,(s*a[0],*a[1:]),(r*.88,)*3,joint,14)
            if r>1:
                axis=(b-a)/np.linalg.norm(b-a)
                up=np.array([.43,0,1.])
                up-=axis*(axis@up)
                up/=np.linalg.norm(up)
                # The upper keel and a lighter collar break up the dark legs.
                edge=(.14,.095,.061) if c==dark else (.32,.268,.215)
                limb([a+(b-a)*t+up*r*h for t,h in [(.13,.91),(.34,.96),(.67,.82),(.85,.73)]],
                     [.09,r*.22,r*.14,.04],edge)
                limb([a+(b-a)*t for t in [.1,.16,.22]],[r*.91,r*1.035,r*.98],edge)
        ball(m,(s*4.9,-14.4,-1.7),(2.75,4.7,4.9),dark)
        # Facets lie on the ellipsoid, with a lighter brow above the dark socket.
        a,b=np.meshgrid(np.arange(40)*math.pi/20,np.linspace(-1.56,1.56,21))
        facet=np.stack((np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)),2)
        v=facet*(2.54,4.25,4.48)+(s*5.15,-14.6,-1.37)
        tint=(1+.30*np.sin(b)+.08*np.cos(19*a)*np.cos(18*b))[...,None]*(.151,.13,.115)
        m.add(v.reshape(-1,3),grid_faces(21,40),tint.reshape(-1,3))
        limb([(3,-17,-4),(2.5,-20,-5),(1.3,-21,-7),(.4,-21,-6.7)],[1.7,1.2,.54,.04],dark)
        antenna=[(2,-14,3),(3,-15,6),(4,-16,8),(4.5,-18.4,8),(4,-20,6.5),(3,-21,4)]
        for i,(p,q) in enumerate(zip(antenna,antenna[1:])):
            link(p,q,1-.105*i,dark)
        ball(m,(s*5.8,-.9,2.1),(2.25,2.6,2.35),(.335,.097,.024))
        fore=[(4,-8,-5),(8,-12,-8),(11,-16,-9),(11,-19,-10),(9.8,-24,-12)]
        for i,(p,q) in enumerate(zip(fore,fore[1:])):
            link(p,q,[2.25,2.18,2.06,1.76][i],claw)
        limb([fore[-1],(9,-25.3,-13),(7.4,-27,-13.8),(6.6,-28,-13.5)],
             [1.19,1.12,.61,.04],(.145,.103,.072))
        for j in range(2):
            k = (f-1)*s*(-1)**j*.63 if f<3 else 0
            leg=[(4,-4+6*j,-5),(9.9,-4+7*j,-10),(10.2,1+6*j+k,-19),
                 (8,3+6*j+k,-25),(6,5+6*j+k,-29)]
            for i,(p,q) in enumerate(zip(leg,leg[1:])):
                link(p,q,[2.05,1.83,1.42,1.11][i],dark)
            for start,end in zip(leg[1:3],leg[2:4]):
                for n in range(5):
                    t=.16+n*.145
                    x,y,z=np.array(start)*(1-t)+np.array(end)*t
                    h=(-1)**n
                    limb([(x,y+h*.8,z),(x+.4,y+h*1.48,z-.62),
                          (x+.55,y+h*1.86,z-1.72)],[.22,.15,.015],joint)
            limb([leg[-1],(5,6+6*j+k,-31),(4.7,5.5+6*j+k,-32),
                  (4.4,4.5+6*j+k,-31.6)],[.86,.68,.44,.04],joint)
    mat=m.out('Chitin',W,.94).data.materials[0]
    mat.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.045


def wings(f,yaw):
    m,veins=Mesh(),Mesh()
    t,u=np.meshgrid(np.linspace(0,1,125),np.linspace(-1,1,25),indexing='ij')
    def point(t,u):
        r=np.interp(t,[0,.17,.45,.74,.89,.96,.99,1],[1.3,4.1,6.8,7.6,6.8,4.7,2.7,.1])
        for at,width,depth in [(.49,.024,.82),(.57,.015,.6),(.66,.014,1.6),(.69,.01,.7),(.74,.02,1.04)]:
            r=r-depth*np.maximum(0,1-abs(t-at)/width)*np.maximum(0,u)**4
        span=t*[32.5,49,46.5][f]
        x=5+span*math.cos(yaw)
        y=-.8+u*r+2*t+s*span*math.sin(yaw)
        z=2+t*[40,6.25,-16.5][f]+u*r*.06+.88*(1-u*u)*np.sin(math.pi*t)
        return np.stack((s*x,y,z),-1)
    for s in (-1,1):
        v=point(t,u)
        ids=np.arange(t.size).reshape(t.shape)[:-1,:-1].ravel()
        faces=np.stack((ids,ids+25,ids+26,ids+1),1)
        col=(1-.27*np.abs(u)**5+.073*np.cos(t*37+u*4)+.055*np.sin(18*u+21*t))[...,None]*(.172,.155,.143)
        m.add(v.reshape(-1,3),faces[:,::s].tolist(),col.reshape(-1,3))
        for i,(a,b,c,d,r) in enumerate([(0,-1,1,-1,.42),(0,1,1,1,.29),(0,-.5,1,0,.37),
                                       (0,.2,.92,.83,.27),(.28,-.4,.62,-1,.22),
                                       (.56,-.22,.89,-1,.19),(.22,.41,.43,1,.19),
                                       (.51,.6,.65,1,.16),(.48,-.23,.65,.64,.17),
                                       (.76,-.09,.86,.75,.15)]):
            line=point(np.linspace(a,c,33),np.linspace(b,d,33))
            veins.tube(line,np.linspace(r,r*.43,33),(.103,.066,.039),7)
    wing=m.out('Membrane',W,.93)
    wing.visible_shadow=False
    shader=wing.data.materials[0].node_tree.nodes.get('Principled BSDF')
    # Light scattered through the opposite face of the membrane.
    shader.inputs['Emission Color'].default_value=(.173,.156,.143,1)
    shader.inputs['Emission Strength'].default_value=1
    nt=wing.data.materials[0].node_tree
    thick=wing.data.attributes.new('Thickness','FLOAT','POINT')
    opacity=.987-.34*np.maximum(0,u)**12-.18*np.maximum(0,-u)**14
    thick.data.foreach_set('value',np.tile(opacity.ravel(),2).astype(np.float32))
    field=nt.nodes.new('ShaderNodeAttribute')
    field.attribute_name='Thickness'
    nt.links.new(field.outputs['Fac'],shader.inputs['Alpha'])
    shader.inputs['Specular IOR Level'].default_value=.04
    veins.out('Wing veins',W,.91).visible_shadow=False


def draw():
    sc = reset()
    dirs = [0,4,8,6,12] if block else range(16)
    cols = 5 if block else 8
    combined = step=='finish'
    frames = range(3) if block or combined else [int(step[-1])]
    for row,f in enumerate(frames):
        spots = [(math.pi-d*math.pi/8,ground(i%cols*CW+AX,(row*(2 if combined else 1)+i//cols)*CH+AY))
                 for i,d in enumerate(dirs)]
        place(lambda: (block_body if block else body)(f),spots)
        if f<3:
            # The original has wider diagonal wing spans than a rigid turn.
            # Sweep the tips around fixed hinges, keeping the fusiform body on axis.
            for i,d in enumerate(dirs):
                yaw = math.radians([0,6,9,5,0,-5,-9,-6][d%8])
                place(lambda: (block_wings if block else wings)(f,yaw),[spots[i]])
    if block:
        grey = material('grey',(.25,.25,.25))
        for o in sc.objects:
            if o.type=='MESH':
                o.data.materials[0]=grey
    camera(sc,cols*CW,(3 if block else 6 if combined else 2)*CH,4)
    render(sc,'wasp_'+step+'.png',3 if block or f==3 else 7,True)
    if block:
        a=load(OUT+'/wasp_block.png',1,1)
        for row in range(3):
            for i,d in enumerate(dirs):
                x,y,src=original(d,row)
                q=a[row*496:row*496+496,i*480:i*480+480]
                yy,xx=np.where(q[:,:,3]>128)
                print(d,row,np.round([xx.min()/4-AX,xx.max()/4-AX,yy.min()/4-AY,yy.max()/4-AY],1))
                bg=np.full((496,480,3),190,np.uint8)
                src=src.repeat(4,0).repeat(4,1)
                u,v=4*(AX-x),4*(AY-y)
                bg[v:v+len(src),u:u+src.shape[1]][src>0]=pal[src[src>0]]
                q[:,:,:3]=q[:,:,2::-1]*.56+bg*(1-q[:,:,3:4]*.56/255)
        K.png(OUT+'/wasp_overlay.png',a.shape[1],len(a),a[:,:,:3].tobytes())
        import subprocess
        subprocess.run(['sips','-s','format','jpeg','-Z','1600',OUT+'/wasp_overlay.png','--out',D+'outline.jpg'],check=True)


if step=='preview':
    step='render0'
    draw()
    sheet=load(OUT+'/wasp_render0.png',1.12,1.15,.82)
    p=Pack()
    for d in range(16):
        p.add('wasp',82,896+4*d,d,0,sheet,d%8,d//8,(CW,CH),(AX,AY))
    header=struct.pack('<4s4I',b'KHDS',1,4,16,0)
    for key,(x,y,w,h,o,_) in p.found.items():
        header+=struct.pack('<4I4iI',*key,x,y,w,h,o+596)
    open(OUT+'/wasp_preview.hds','wb').write(header+p.blob)
elif block or step.startswith('render'):
    draw()


def pack():
    names = ['finish','render3'] if step=='finish' else ['render'+str(f) for f in range(4)]
    sheet = np.vstack([load(OUT+'/wasp_'+name+'.png',vivid=1.12,contrast=1.15,blue=.82) for name in names])
    # The secondary sprite is a flying unit's ground shadow. Keep its own alpha.
    shade = sheet[6*CH*4:]
    shade[...,:3] = 0
    shade[...,4] = 0
    shade[...,3] = np.round(shade[...,3]*.48)
    p = Pack()
    for d in range(16):
        for f in range(4):
            table = 576 if f==3 else 896
            p.add('wasp',82,table+4*d,d,f%3,sheet,d%8,2*f+d//8,(CW,CH),(AX,AY))
    assert len(p.found)==64
    p.save('wasp')


if step=='finish':
    # Keep the approved shadow sheet independent of the flight animation.
    if not os.path.exists(OUT+'/wasp_render3.png'):
        step='render3'
        draw()
        step='finish'
    draw()
if step in ('finish','pack'):
    pack()
    check()
