"""Survivors bomber. Run reference and check in Python, preview/render/pack via the Blender queue."""
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + 'art/design/bomber/'
MOBD = 0x53
TABLES = (828, 508)
STEP = sys.argv[-1]


def originals():
    lvl = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
    palette = K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1]
    for table in TABLES:
        for d in range(16):
            seq = lvl.u(lvl.tab('MOBD')[MOBD] + table + 4*d)
            assert lvl.u(seq+8) == 0
            frame = lvl.u(seq+4)
            ox, oy = struct.unpack_from('<ii', lvl.d, frame)
            image = lvl.u(frame+12)
            w, h, data, flags, _ = lvl.sprite(image)
            key = (K.raw_hash(lvl, image)[2], w, h, flags & 1)
            yield table, d, key, ox, oy, data, palette


if STEP == 'reference':
    width = 320
    buf = bytearray([175, 158, 129] * width * 480)
    for t, d, key, ox, oy, data, pal in originals():
        for n, c in enumerate(data):
            if c:
                x = 40 + d%4*80 + n%key[1] - ox
                y = 30 + (d//4 + TABLES.index(t)*4)*60 + n//key[1] - oy
                i = 3*(y*width+x)
                buf[i:i+3] = bytes(pal[c])
    rows = [b''.join(buf[i:i+3]*4 for i in range(j,j+width*3,3))*4
            for j in range(0,len(buf),width*3)]
    K.png(DESIGN+'original.png',1280,1920,b''.join(rows))


CELL = (88, 72)
ANCHOR = (44, 36)
if STEP in ('preview', 'render', 'pack'):
    from common import PX, OUT, reset, material, mesh_object, camera, ground, render
    from vehicles import place
    from hdpack import Pack, load
    import numpy as np
    import math


def build():
    # Sections in original pixels. The drawings give the cross sections and livery.
    # The eastbound frame fixes the longitudinal stations along the swept wings.
    blue = material('cobalt', (.014,.087,.44), .61,.18)
    sky = material('azure', (.029,.239,.71), .56,.18)
    edge = material('titanium', (.104,.098,.095), .69,.43)
    leading = material('gunmetal', (.041,.044,.049), .69,.42)
    steel = material('scuffed steel', (.158,.15,.137), .63,.36)
    rust = material('oxidized joints', (.174,.061,.022), .86)
    dust = material('dust', (.143,.103,.067), .91)
    oil = material('oil', (.016,.014,.012), .39,.15)
    dark = material('graphite', (.038,.044,.058), .44,.35)
    seam = material('recess', (.009,.012,.018), .55)
    glass = material('ice', (.01,.145,.205), .32,.36,.075,bump=0)
    tint = material('tinted glass', (.007,.072,.12), .29,.34,.08,bump=0)
    glint = material('glazing edge', (.067,.348,.431), .32,.25,.05,bump=0)
    shader = glass.node_tree.nodes['Principled BSDF']
    shader.inputs['Emission Color'].default_value = (.05,.48,.71,1)
    shader.inputs['Emission Strength'].default_value = .13

    def loft(name, rings, colors, bevel=.06):
        n = len(rings[0])
        verts = np.array(rings).reshape(-1,3)*PX
        faces = [tuple(reversed(range(n)))]
        paints = [colors[0]]
        for j in range(len(rings)-1):
            for i in range(n):
                a, b = j*n+i, j*n+(i+1)%n
                faces.append((a,b,b+n,a+n))
                paints.append(colors[i])
        faces.append(tuple(range(len(verts)-n,len(verts))))
        paints.append(colors[0])
        obj = mesh_object(name, verts, faces, smooth=False)
        mats = list(dict.fromkeys(paints))
        for mat in mats:
            obj.data.materials.append(mat)
        for face, mat in zip(obj.data.polygons, paints):
            face.material_index = mats.index(mat)
        if bevel:
            mod = obj.modifiers.new('edge','BEVEL')
            mod.width, mod.segments = bevel*PX, 2

    def pod(name, stations, colors):
        # Looking aft along +Y, clockwise around each bulkhead.
        outline = [(-.56,1),(.56,1),(.92,.66),(1,0),(.8,-.72),
                   (.48,-1),(-.48,-1),(-.8,-.72),(-1,0),(-.92,.66)]
        loft(name, [[(u*w,y,z+v*h) for u,v in outline] for y,w,z,h in stations],colors,.12)

    pod('hull',[(-29.5,1.8,-.4,1.1),(-26,2.6,-.25,1.8),(-18,3.8,0,2.45),
                (-10,4.45,.25,3.25),(-5,4,.3,3.1),(-2,3,0,2.75)],
        [blue,blue,blue,dark,dark,dark,dark,dark,blue,blue])
    pod('coaming',[(-26,1.7,.8,.64),(-17,2.7,1.55,1.78),(-12,2.95,2,2.05),
                   (-8,2.5,2.1,1.82),(-6,2.2,2,1.5)],
        [edge,edge,dark,dark,dark,dark,dark,dark,dark,edge])
    pod('canopy',[(-24.8,1.45,1.5,.42),(-16,2.43,2.5,1.45),
                  (-12,2.52,2.96,1.72),(-9.2,1.98,3,1.38)],
        [glass,tint,tint,dark,dark,dark,dark,dark,tint,tint])
    mesh_object('canopy reflection', np.array([(-.78,-24,2.15),(-.57,-22.6,2.47),
                (-.97,-16,3.99),(-1.34,-16,3.99),(-1.35,-12.3,4.66)])*PX,
                [(0,1,2,3),(3,2,4)],glint,smooth=False)

    for side in (-1,1):
        def wing(name, sections, paints):
            # Top surface runs from leading edge to trailing edge.
            profile = [(0,0),(.13,.77),(.37,1),(.59,.96),(.81,.67),
                       (1,.05),(1,-.3),(.4,-.8),(0,-.48)]
            rings = [[(side*x,front+t*chord,z+h*r) for t,r in profile]
                     for x,front,chord,z,h in sections]
            loft(name, rings[::-side], paints+[dark]*4)
        stations = [(2.7,-16,15,0,1.95),(9,-12,14,0,1.51),(17,-6,12,0,1.16),
                    (25,.1,10.5,0,.9),(31,4.5,9.2,0,.72),(33.6,5.4,9,0,.66)]
        # Trace the panel seams and damage in local span/chord coordinates.
        # Keep marks on the same wing when place() rotates the model.
        def patch(mat, points, lift=.042):
            verts = []
            for x,t in points:
                u = (x-a[0])/(b[0]-a[0])
                _,front,chord,z,h = (1-u)*np.array(a)+u*np.array(b)
                height = np.interp(t,[0,.13,.37,.59,.81,1],[0,.77,1,.96,.67,.05])
                verts.append((side*x,front+t*chord,z+h*height+lift))
            marks.setdefault(mat, []).append(verts)

        marks = {}
        rng = np.random.default_rng(53+side)
        for j,(a,b) in enumerate(zip(stations,stations[1:])):
            end = np.array(a)*.018 + np.array(b)*.982
            wing('panel',[a,end],[leading,blue,sky,blue,edge])
            wing('joint',[end,b],[seam]*5)
            lo,hi = a[0],b[0]
            for t in (.155,.775):
                patch(seam,[(lo,t),(hi,t),(hi,t+.026),(lo,t+.026)])
            if j == 4:
                continue
            # Offset inspection panel with clipped corners and a hinge.
            x = lo + (hi-lo)*.61
            for left,right in ((.025,.13),(.13,.37),(.37,.59),(.59,.81),(.81,.98)):
                patch(seam,[(x,left),(x+.26,left),(x+.26,right),(x,right)])
            patch(leading,[(x-2.6,.64),(x-.45,.64),(x-.45,.76),(x-3,.76)])
            patch(steel,[(x-2.45,.665),(x-.8,.665),(x-.8,.698),(x-2.55,.698)],.066)
            for t in (.22,.72):
                patch(rust,[(x+.32,t),(x+.87,t-.01),(x+1,t+.041),(x+.32,t+.062)])
            for t,mat in [(.13,edge),(.18,leading),(.81,dust),(.75,oil if j==0 else leading)]:
                start = rng.uniform(lo+.2,hi-2.6)
                length = rng.uniform(1.1,2.35)
                depth = rng.uniform(.04,.093)
                patch(mat,[(start,t),(start+length,t-.018),(start+.8*length,t+depth*.57),
                           (start+.54*length,t+depth*.39),(start+.25*length,t+depth)],.075)
                patch(steel,[(start-.1,t),(start+length*.8,t-.017),
                             (start+.31*length,t+.023)],.098)
        for mat,polys in marks.items():
            verts,faces = [],[]
            for poly in polys:
                faces.append(tuple(range(len(verts),len(verts)+len(poly)))[::side])
                verts.extend(poly)
            mesh_object('wing finish',np.array(verts)*PX,faces,mat,smooth=False)
        wing('foreplane',[(1.6,-27,5,-.5,.75),(10.8,-20.8,2,-.3,.44),
                          (11.7,-19,1,-.3,.32)],[leading,sky,blue,blue,dark])
        tip = [(5.4,-.45),(14.4,-.45),(15,3.6),(10,3.6),(5.4,.6)]
        loft('winglet',[[(side*x,y,z) for y,z in tip] for x in (33.1,34.1)[::side]],
             [dark,dark,edge,dark,dark],.16)
        for k in range(4):
            wing('vent',[(4.2,-5.6+k*.8,.59,1.42,.24),
                         (6.9,-4.3+k*.8,.59,1.27,.23)],[seam]*5)

    def nozzle(y,r):
        return [(r*math.sin(i*math.pi/12),y,r*math.cos(i*math.pi/12)) for i in range(24)]
    for a,b,r,s,m in [(-3,-1,3.14,3.1,dark),(-1,.3,3.18,3.12,edge),
                      (.3,.74,3,3,dark),(.74,2.5,3.05,2.66,edge),
                      (2.5,2.56,2.2,2.2,seam),(2.56,2.6,1.4,1.4,dark),
                      (2.6,2.65,.98,.98,seam)]:
        finish = [m]*24
        if m == edge:
            finish[2] = finish[21] = oil
            finish[19] = rust
            finish[5] = dust
        loft('exhaust',[nozzle(a,r),nozzle(b,s)],finish)


if STEP in ('preview','render'):
    preview = STEP == 'preview'
    dirs = [0,4,8,10] if preview else range(16)
    cols = 2 if preview else 4
    sc = reset()
    place(build, [(math.pi-d*math.pi/8,ground(i%cols*88+44,i//cols*72+38))
                  for i,d in enumerate(dirs)])
    camera(sc,cols*88,cols*72,4)
    render(sc,'bomber_'+STEP+'.png',5 if preview else 24,transparent=True)


if STEP == 'pack':
    body = load(os.path.join(OUT,'bomber_render.png'), vivid=1.09, contrast=1.11)
    # Keep the cyan glass when the wings change team.
    b,g,r = body[...,:3].astype(float).transpose(2,0,1)
    body[...,4] = np.round(body[...,4]*np.clip((b-g*1.1)/38,0,1))
    shadow = np.zeros_like(body)
    # Aircraft.cpp moves the ground silhouette independently of the aircraft.
    alpha = body[...,3].astype(float)
    for axis in (0,1):
        alpha = sum(np.roll(alpha,k,axis) for k in range(-3,4))/7
    shadow[...,3] = np.round(.45*alpha)
    pack = Pack()
    for t,d,*_ in originals():
        pack.add('bomber' if t==828 else 'shadow',MOBD,t+d*4,d,0,
                 body if t==828 else shadow,d%4,d//4,CELL,ANCHOR)
    assert len(pack.found)==32
    pack.save('bomber')


if STEP == 'check':
    import numpy as np
    import subprocess
    blob = open(K.R+'bin/HD/bomber.hds','rb').read()
    assert struct.unpack_from('<4s3I',blob)==(b'KHDS',1,4,32)
    entries = {}
    for i in range(32):
        entry = struct.unpack_from('<4I4iI',blob,20+i*36)
        entries[entry[:4]] = entry[4:]
    sand = np.array([202,172,125])
    canvas = np.full((8*248,4*600,3),sand,np.uint8)
    masks = []
    for t,d,key,ox,oy,data,pal in originals():
        _,w,h,_ = key
        dx,dy,cw,ch,start = entries.pop(key)
        pixels = np.frombuffer(blob,np.uint8,4*cw*ch,start).reshape(ch,cw,4)
        mask = np.frombuffer(blob,np.uint8,cw*ch,start+4*cw*ch).reshape(ch,cw)
        if t == 828:
            masks.append((mask[pixels[...,3]>128]>128).mean())
        else:
            assert not mask.any()
        rgb = pixels[...,2::-1]+sand*(255-pixels[...,3:])/255
        indices = np.frombuffer(data,np.uint8).reshape(h,w)
        original = np.where(indices[...,None]>0,np.array(pal)[indices],sand)
        original = original.repeat(4,0).repeat(4,1)
        # Center the union, preserving the relative offsets from the same anchor.
        x = (300-min(0,dx)-max(w*4,dx+cw))//2
        y = (248-min(0,dy)-max(h*4,dy+ch))//2
        assert x>=0 and y>=0 and x+dx>=0 and y+dy>=0
        x += d%4*600
        y += (d//4+4*TABLES.index(t))*248
        canvas[y:y+h*4,x:x+w*4] = original
        x += 300+dx
        y += dy
        canvas[y:y+ch,x:x+cw] = rgb
    assert not entries
    print('Team coverage',min(masks),max(masks))
    path = K.R+'art/prototype/out/bomber_comparison.png'
    K.png(path,canvas.shape[1],canvas.shape[0],canvas.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',
                    path,'--out',DESIGN+'check.jpg'],check=True)
