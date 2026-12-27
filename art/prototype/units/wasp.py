"""Thunder Wasp. Run reference with numpy, preview, render0 through render3, then pack via the Blender queue."""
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
        rows.append(np.hstack([tile(d,f,240,48,480) for f in range(3)]))
    for i in range(4):
        rows.append(np.hstack([tile(d,3,180,152,396) for d in range(i*4,i*4+4)]))
    c = np.vstack(rows)
    path = OUT+'/wasp_check.png'
    K.png(path,c.shape[1],len(c),c.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',path,'--out',D+'check.jpg'],check=True)


if sys.argv[-1]=='check':
    check()
    sys.exit()


from common import *
from hdpack import Pack, load
from vehicles import Mesh, place, grid_faces, linear

black = (.013,.011,.012)
horn = (.042,.032,.029)
blue = (.012,.11,.48)
navy = (.008,.039,.145)
shell = (.28,.258,.232)
iron = (.21,.19,.175)
rust = (.164,.068,.027)
skin = (.49,.182,.048)
W = Matrix.Scale(PX, 4)


def ball(m, p, size, color, n=20):
    a,b = np.meshgrid(np.arange(n)*2*math.pi/n, np.linspace(-1.56,1.56,n//2+1))
    v = np.stack((np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)),2).reshape(-1,3)
    m.add(v*size+p, grid_faces(len(a),n), color)


def abdomen(m):
    # Profile of the abdomen in the side drawing, with overlapping sclerites.
    rng = np.random.default_rng(52)
    for start,end,r0,r1,c in [(6,10,1.8,5,horn),(9,14,4.6,8.2,shell),
                               (13.8,16.3,8,8.65,blue),(16,21.8,8.5,7.7,shell),
                               (21.6,24,7.65,6.65,navy),(23.8,29,6.5,2.4,shell),
                               (28,30,3,0.1,horn)]:
        t,a = np.meshgrid(np.linspace(0,1,24),np.arange(96)*math.pi/48,indexing='ij')
        y = start+(end-start)*t
        r = r0+(r1-r0)*t+.42*np.sin(t*math.pi)-.32*(t**15+(1-t)**15)
        v = np.stack((r*np.sin(a),y,-3-.195*(y-9)+.91*r*np.cos(a)),2)
        grain = rng.normal(0,.085,t.shape)+.05*np.cos(a*15+y*2)
        col = (1+grain-.32*t**12-.2*(1-t)**10)[...,None]*c
        m.add(v.reshape(-1,3),grid_faces(len(t),96),col.reshape(-1,3))


def rider(m):
    # Low forward crouch, oversized right arm and a raised, knotted shoulder.
    ball(m,(0,-5,5),(5,5,2),horn)
    ball(m,(0,-6,7),(3.9,4.2,3.1),black)
    for i in range(-4,5):
        x = i*.82
        m.tube([(x*.66,-6,9),(x,-3.7,9.6-.14*abs(x)),(x,-.5,7-.23*abs(x))],[.75,.81,.04],horn)
    m.tube([(-5,-12,5),(5,-12,5)],.48,iron)
    for s in (-1,1):
        r = 1.95 if s<0 else 1.35
        ball(m,(s*3,-8,8.6),(r,r,1.25*r),skin)
        m.tube([(3*s,-8,8.6),(s*4.9,-8.6,6.6),(s*3,-12,5.3)],[r,.82*r,.75],skin)
        ball(m,(s*3,-12,5),(.9,.92,1),skin)
        m.tube([(s*2,-5,6),(s*5.4,-8,3),(s*6,-5,-1)],[1.85,1.4,.77],horn)
        m.tube([(s*4,-12,5),(s*5,-14,1)],.31,rust)
    for i in range(3):
        ball(m,(-3-i*.5,-8+i*.6,10.55-i*.34),(.54,.6,.56),skin)
    ball(m,(0,-10,9.8),(2,2.3,2.25),skin)
    ball(m,(-.79,-11.6,9.7),(1.28,.95,1.32),skin)
    ball(m,(.85,-12,10),(.5,.31,.23),black)
    ball(m,(0,-11.9,8.8),(1.16,.56,.24),horn)
    ball(m,(0,-9.9,11.65),(1.96,1.87,.81),blue)
    m.tube([(0,-9,11.8),(.8,-6,12.5),(-.6,-3,11.7),(1,1,12.4)],[.95,.83,.56,.07],blue)


def body(f):
    m,g = Mesh(),Mesh()
    abdomen(m)
    ball(m,(0,0,-3),(6.9,9,7),black)
    ball(m,(0,.4,-.9),(6.95,8.2,5.9),navy)
    ball(m,(0,1,1),(5.7,7.6,4.25),blue)
    ball(m,(0,-14,-3),(6.9,6.9,6.7),horn)
    ball(m,(0,-14,1.2),(4.4,5.8,3),blue)
    rider(m)
    for s in (-1,1):
        ball(m,(s*4.3,-16.6,-2),(2.82,4,4.1),black)
        ball(m,(s*4.6,-17,-1.6),(2.6,3.85,3.55),iron)
        m.tube([(3*s,-18,-5),(3.1*s,-21,-7),(s,-23,-8),(.5*s,-23,-7)],[2,1.35,.74,.05],black)
        m.tube([(2*s,-16,2),(3*s,-19,6),(4*s,-22,8),(4.3*s,-25,7.2),(4*s,-28,4.7),(3.4*s,-29,2)],
               [.94,.87,.78,.6,.4,.08],black)
        # Strapped twin scrap launchers, vent slots and worn edges.
        x = s*9.4
        m.tube([(s*4,-12,-2),(x,-13,-2)],1.6,rust)
        g.box((x-2.2,-25,-4.2),(x+2.2,-10,.25),iron)
        for y in (-18,-12):
            g.box((x-2.5,y-1,-4.55),(x+2.5,y+.55,.65),rust)
            for dx in (-1.55,1.55):
                ball(m,(x+dx,y-.25,.68),(.4,.4,.22),iron)
        for dx in (-1,1):
            m.tube([(x+dx,-25,-2),(x+dx,-26.1,-2)],.89,horn)
            m.tube([(x+dx,-26,-2),(x+dx,-26.3,-2)],.62,black)
        for y in (-24,-22,-20,-15):
            g.box((x-.68,y,.24),(x+.68,y+1,.34),black)
        for i in range(4):
            g.box((x+1.75*s-.22,-24+i*3,.23),(x+1.75*s+.22,-23+i*3,.33),(.33,.28,.21))
        # Three suspended leg chains per side, alternating flex on the wing beat.
        for j in range(3):
            y = -6+5*j
            k = (f-1)*s*(-1)**j*.63 if f<3 else 0
            hip = (s*4,y,-6)
            knee = (s*(8+j),y+2,-12+j*.7)
            ankle = (s*(5+j),y+6+k,-21-j)
            foot = (s*(5+j),y+8+k,-24-j*.65)
            for p,q,r in [(hip,knee,1.62),(knee,ankle,1.22),(ankle,foot,.79)]:
                ball(m,p,(r,r,r),horn)
                m.tube([p,Vector(p).lerp(Vector(q),.55),q],[r*.82,r,r*.55],black)
            m.tube([foot,(s*4,y+8+k,-26-j*.6),(s*3,y+7+k,-26-j*.6)],[.7,.5,.03],horn)
    # Fixed pits and mottling on the shell, independent of flight direction.
    obj = m.out('Chitin',W,.49,.08)
    nt = obj.data.materials[0].node_tree
    shader = nt.nodes.get('Principled BSDF')
    shader.inputs['Specular IOR Level'].default_value = .27
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 27
    noise.inputs['Detail'].default_value = 3
    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .27
    bump.inputs['Distance'].default_value = .035
    nt.links.new(noise.outputs[0],bump.inputs['Height'])
    nt.links.new(bump.outputs[0],shader.inputs['Normal'])
    g.out('Cast iron',W,.6,.28,False,.28)


def wings(f, art):
    # Trace and project the right wing from the dorsal view (1774 x 887).
    t,u = np.meshgrid(np.linspace(0,1,170),np.linspace(-1,1,57),indexing='ij')
    knots = [0,.14,.34,.54,.7,.83,.93,.98,1]
    top = np.interp(t,knots,[197,188,178,170,171,181,197,217,235])
    bottom = np.interp(t,knots,[214,235,269,289,292,284,270,255,236])
    row = (top+bottom+(bottom-top)*u)/2
    col = 1376+388*t
    color = linear(art[row.astype(int),col.astype(int)])*.51
    color = np.minimum(color,.218) + .046
    color *= (1-.54*np.abs(u)**15)[...,None]
    a = math.radians([49,7,-21][f])
    for s in (-1,1):
        m = Mesh()
        def point(t,u,row):
            z = 1.2*(1-u*u)*np.sin(math.pi*t)+u*t*1.6
            return np.stack((s*(5.5+49*t*math.cos(a)-z*math.sin(a)),
                             (row-218)*.113-1.5*t,1.6+49*t*math.sin(a)+z*math.cos(a)),axis=-1)
        v = point(t,u,row)
        ids = np.arange(t.size).reshape(t.shape)[:-1,:-1].ravel()
        faces = np.stack((ids,ids+57,ids+58,ids+1),1)
        m.add(v.reshape(-1,3),faces[:,::s].tolist(),color.reshape(-1,3))
        for i in (0,15,34,56):
            m.tube(v[::3,i],np.linspace(.34,.075,len(v[::3])),(.124,.099,.089),6)
        membrane = m.out('Veined membrane',W,.71)
        bsdf = membrane.data.materials[0].node_tree.nodes.get('Principled BSDF')
        bsdf.inputs['Specular IOR Level'].default_value = .14
        # Avoid occluding the rider and body with a broad opaque shadow.
        bpy.context.scene.objects[-1].visible_shadow = False


def draw(test):
    sc = reset()
    im = bpy.data.images.load(D+'sheet.png')
    w,h = im.size
    art = np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(art)
    art = art.reshape(h,w,4)[::-1,:,:3]
    dirs = [0,4,6] if test else range(16)
    cols = 3 if test else 8
    for f in (range(4) if test else [int(step[-1])]):
        def build():
            body(f)
            if f<3:
                wings(f,art)
        place(build, [(math.pi-d*math.pi/8,ground(i%cols*CW+AX,((f if test else 0)*len(dirs)//cols+i//cols)*CH+AY))
                      for i,d in enumerate(dirs)])
    camera(sc,cols*CW,(4 if test else 1)*len(dirs)//cols*CH,4)
    render(sc,'wasp_preview.png' if test else 'wasp_'+step+'.png',4 if test else 7,True)


step = sys.argv[-1]
if step=='preview' or step.startswith('render'):
    draw(step=='preview')


def pack():
    sheet = np.vstack([load(OUT+f'/wasp_render{f}.png',vivid=1.15,contrast=1.15,blue=1.32) for f in range(4)])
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


if step=='pack':
    pack()
    check()
