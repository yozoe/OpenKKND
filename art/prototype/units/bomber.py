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
if STEP in ('block', 'preview', 'render', 'pack', 'finish'):
    from common import PX, OUT, reset, material, mesh_object, camera, ground, render
    from vehicles import place
    from hdpack import Pack, load
    import numpy as np
    import math


def build():
    block = STEP == 'block'
    grey = material('block', (.24,)*3, var=0, bump=0)
    blue = edge = dark = glass = grey

    if not block:
        import bpy
        dark = material('underskin',(.034,.035,.038),.77,.23)
        edge = material('oxide steel',(.191,.171,.151),.66,.38)
        steel = material('polished lips',(.223,.198,.178),.54,.4)
        rust = material('rust',(.19,.065,.023),.9)
        black = material('carbon',(.008,.007,.006),.8)
        glass = material('smoke',(.042,.098,.116),.32,.34,.07,bump=0)
        highlight = material('reflection',(.21,.34,.36),.38,.25,bump=0)
        # Local UVs follow the swept chord and the fuselage bulkheads. Use the
        # same enamel everywhere. The repairs drawn on the sheet are already
        # modelled, so never project their colour underneath the real plates.
        def enamel(part, side=1):
            size = 640
            v,u = (np.indices((size,size),dtype=float)+.5)/size
            x = u*35
            rng = np.random.default_rng(73+side)
            def field(n):
                a = rng.standard_normal((n+1,n+1))
                i,j = (u*n).astype(int),(v*n).astype(int)
                f,g = u*n-i,v*n-j
                return ((1-f)*a[j,i]+f*a[j,i+1])*(1-g)+((1-f)*a[j+1,i]+f*a[j+1,i+1])*g
            grit = field(35)+.58*field(82)+.3*field(170)
            shade = 1+.2*field(16)+.18*grit
            metal = np.zeros_like(x,dtype=bool)
            if part == 'body':
                y = 32*v-30
                x = (u-.5)*16
                shade *= np.select([y<-25,y<-19,y<-12,y<-6],[1.2,.76,1.09,.85],1.)
                for joint in (-19,-12,-6):
                    gap = abs(y-joint-.19*abs(x))
                    shade[gap<.2] *= .24
                    metal |= (gap<.45) & (grit>.72)
                metal |= (abs(abs(x)-1.6)<.33+grit*.26) & (grit>.12)
                metal |= (y<-26) & (abs(x+.3)<.65+.3*grit) & (y>-28)
                shade *= 1-.72*np.clip((y+8+grit*.6)/4,0,1)
            else:
                wing = part=='wing'
                shade *= np.where(x<11, .78 if side>0 else 1.07,
                                  np.where(x<22,1.2 if side>0 else .84,.86 if side>0 else 1.15))
                # Flakes stop at the lip and change width along each edge.
                metal |= (v<.115+.128*grit) & (grit>.04)
                metal |= (v>.825-.057*grit) & (grit>.23)
                metal |= (x>(32.15 if wing else 9.9)-.62*grit)
                if wing:
                    # One outer repair per side, plus the inboard mesh repair.
                    if side>0:
                        a,b = x-25.7, (v-.55)*8.7
                        dist = np.maximum(abs(a+.24*b)/2.65,abs(b-.12*a)/1.52)
                    else:
                        a,b = x-18.65, (v-.40)*9.4
                        dist = np.maximum(abs(a-.38*b)/1.72,abs(b+.21*a)/2.46)
                    dist += .085*grit
                    shade[dist<1.18] *= .32
                    metal |= dist<1
                    seam = abs(x-(17 if side>0 else 28)-2.4*v)
                    shade[seam<.18] *= .25
                    metal |= (seam<.36) & (grit>.65)
            color = np.empty((size,size,4),np.float32)
            color[...,:3] = np.maximum(.13,shade[...,None]) * np.array([.013,.052,.204])
            color[metal,:3] = (.152,.128,.108)
            color[...,3] = 1
            name = part+str(side)
            image = bpy.data.images.new(name,size,size,float_buffer=True)
            image.colorspace_settings.name = 'Non-Color'
            image.pixels.foreach_set(color.ravel())
            image.update()
            mat = material(name,(1,1,1),.74,.21,0,bump=.06)
            nt = mat.node_tree
            tex = nt.nodes.new('ShaderNodeTexImage')
            tex.image = image
            mix = nt.nodes.new('ShaderNodeVectorMath')
            mix.operation = 'MULTIPLY'
            bsdf = nt.nodes['Principled BSDF']
            bsdf.inputs['Specular IOR Level'].default_value = .23
            socket = bsdf.inputs['Base Color']
            nt.links.new(socket.links[0].from_socket,mix.inputs[0])
            nt.links.new(tex.outputs[0],mix.inputs[1])
            nt.links.new(mix.outputs[0],socket)
            return mat
        blue = enamel('body')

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

        return obj

    def pod(name, stations, colors):
        # Looking aft along +Y, clockwise around each bulkhead.
        outline = [(-.56,1),(.56,1),(.92,.66),(1,0),(.8,-.72),
                   (.48,-1),(-.48,-1),(-.8,-.72),(-1,0),(-.92,.66)]
        obj = loft(name, [[(u*w,y,z+v*h) for u,v in outline] for y,w,z,h in stations],colors,.12)
        if not block and blue in colors:
            uv = obj.data.uv_layers.new()
            for loop in obj.data.loops:
                i = loop.vertex_index
                arc = (i%10+4)%10-4.5
                uv.data[loop.index].uv = (.5+arc*.19,(stations[i//10][0]+30)/32)

    pod('spine',[(-29.2,1.55,-.25,1.35),(-26,2.6,0,1.9),(-16,4.1,0,2.9),
                 (-10,4.25,.2,3.1),(-5,3.4,.1,2.85),(-3,3.05,0,2.7)],
        [blue]*3+[dark]*5+[blue]*2)
    pod('cockpit',[(-24,1.6,1.6,.8),(-16,2.8,2.4,1.95),(-11,2.5,2.55,1.75),
                   (-8,1.6,2.15,1.2)], [blue]*3+[dark]*5+[blue]*2)
    for side in (-1,1):
        def rise(x): return max(0,x-12)*.079
        def foil(name, stations):
            profile = [(0,0),(.045,.41),(.16,.88),(.6,1),(.84,.64),(1,0),(1,-.4),(.35,-.8),(0,-.35)]
            rings = [[(side*x,y+t*c,z*h+rise(x)) for t,z in profile] for x,y,c,h in stations]
            if block:
                loft(name,rings[::-side],[blue]*5+[dark]*4)
                return
            coat = enamel(name,side)
            for j,(a,b) in enumerate(zip(stations,stations[1:])):
                obj = loft(name,rings[j:j+2][::-side],[dark]+[coat]*3+[edge]+[dark]*4)
                uv = obj.data.uv_layers.new()
                for loop in obj.data.loops:
                    x,y,z = obj.data.vertices[loop.vertex_index].co/PX
                    station = min((a,b),key=lambda s:abs(s[0]-abs(x)))
                    t = (y-station[1])/station[2]
                    uv.data[loop.index].uv = (abs(x)/35,t)
                if j and name=='wing':
                    join = np.array(rings[j])
                    join[:5,2] += .095
                    offset = np.array([side*.19,.11,0])
                    loft('lap seam',[join-offset,join+offset][::-side],[dark]*9,.035)

        foil('wing',[(2.8,-16,15,1.5),(11,-10.5,11.5,1.28),(22,-2.5,9.3,1),(33.6,5.8,7.8,.7)])
        foil('canard',[(1.6,-26.7,6.4,.87),(7,-22.6,4.15,.62),(11.6,-19,1.5,.37)])
        tip = [(5.6,-.55),(13.8,-.55),(14,2.8),(14,3.4),(8,3.4),(6,2.6)]
        loft('fin',[[(side*x,y,z+1.7) for y,z in tip] for x in (33.1,34.1)[::side]],
             [edge]*6,.16)

        if not block:
            def plate(name,poly,height,thick,mat):
                rings = [[(side*x,y,height(x,y)+dz) for x,y in poly] for dz in (0,thick)]
                loft(name,[r[::side] for r in rings],[mat]*len(poly),.046)
            def rect(x,y,w,h):
                return [(x,y),(x+w,y),(x+w,y+h),(x,y+h)]
            def level(x,y): return 1.46-.038*(x-4)
            plate('intake flange',rect(3.65,-7.65,4.8,4.25),level,.44,dark)
            plate('lip',rect(4,-7.25,4.1,3.5),level,.55,steel)
            plate('vent',rect(4.25,-7,3.6,3),level,.6,black)
            for x in (5.2,6.2,7.2):
                plate('vane',rect(x,-6.95,.18,2.9),level,.71,edge)
            if side>0:
                def camber(x,y): return 1.12+.055*(x-13)-.044*(y-.65*x+9)
                plate('corrugated repair',[(12,-3),(15.7,-.6),(14.7,2.7),(11.1,.4)],camber,.34,edge)
                for k in range(4):
                    x,y = 12.3+.91*k,-2.95+.59*k
                    plate('rib',[(x,y),(x+.44,y+.29),(x-.54,y+3.5),(x-1,y+3.25)],camber,.58,steel)
            else:
                plate('welded doubler',[(9,-9),(11,-8.6),(12.5,-6),(11,-5.6),
                      (10.5,-4.6),(8.6,-6.4)],level,.28,edge)
            plate('rust scar',[(6,-4),(6.9,-3.8),(6.5,-1.82)],lambda x,y:1.15,.12,rust)

    def nozzle(y,r):
        return [(r*math.sin(i*math.pi/12),y,r*math.cos(i*math.pi/12)) for i in range(24)]
    if block:
        loft('engine',[nozzle(-4,3.25),nozzle(2,2.9)],[edge]*24)
        return
    pod('nose cuff',[(-29.36,1.61,-.25,1.41),(-28.45,1.94,-.21,1.61)],[edge]*10)
    pod('inlet',[(-29.42,1.14,-.25,.92),(-29.3,1.14,-.25,.92)],[black]*10)
    pod('canopy surround',[(-23.9,1.73,1.7,.9),(-16,2.9,2.48,2.01),
                           (-11,2.5,2.6,1.88),(-8,1.78,2.32,1.26)],
        [blue,blue,dark,dark,dark,dark,dark,dark,dark,blue])
    pod('windshield',[(-22.8,1.26,2.1,.68),(-16,2.27,2.98,1.73),
                      (-11,1.95,3,1.42),(-9.4,1.5,2.97,1.05)],[glass]*10)
    mesh_object('sky reflection',np.array([(-.65,-22.4,2.93),(-.36,-22.4,2.93),
                (-.38,-16,4.76),(-1,-16,4.76),(-.8,-11,4.5)])*PX,
                [(0,1,2,3),(3,2,4)],highlight,smooth=False)
    # Overlapping service bands behind the glazing and at the nose.
    for y,w,z,h in [(-25,2.82,0,2.1),(-6,3.67,.15,3.06)]:
        pod('strap',[(y-.18,w,z,h),(y+.18,w,z,h)],[dark,edge,edge]+[dark]*5+[edge,edge])
    for side in (-1,1):
        for x,y,z in [(4.3,-7.36,2.02),(7.76,-3.7,1.94),(.92,-23.34,2.81),(.95,-8.57,3.75)]:
            ring = [(side*x+.26*math.cos(a),y+.26*math.sin(a)) for a in np.arange(6)*math.pi/3]
            loft('fastener',[[(u,v,k) for u,v in ring] for k in (z-.35,z)],[rust]*6,.05)
    # Join the outer wall, lip and recessed inner liner without capping the mouth.
    rings = [(-4.6,3.2),(-3,3.36),(-2.8,3.48),(-1.2,3.48),(-1,3.2),(-.35,3.1),
             (0,3.28),(1.85,2.87),(2,2.7),(2,2.22),(1.55,2.11),(-2.8,2.05)]
    verts = np.array([nozzle(y,r) for y,r in rings]).reshape(-1,3)*PX
    faces = []
    for j in range(len(rings)-1):
        for i in range(24):
            a,b = 24*j+i,24*j+(i+1)%24
            faces.append((a,b,b+24,a+24))
    obj = mesh_object('jet pipe',verts,faces,smooth=False)
    soot = material('scorched steel',(.063,.052,.044),.86,.25,.45,3)
    for mat in (dark,edge,steel,rust,black,soot):
        obj.data.materials.append(mat)
    for f in obj.data.polygons:
        j,i = divmod(f.index,24)
        f.material_index = 3 if j==2 and i in (2,19) else [0,2,1,1,4,1,0,1,2,0,4][j]
        if j == 7 and i in (0,1,6,7,15,20,23):
            f.material_index = 5


if STEP in ('block','preview','render','finish'):
    preview = STEP in ('block','preview')
    dirs = [0,4,8,6,12,2] if preview else range(16)
    cols = 2 if preview else 4
    sc = reset()
    # Measured wingtip angles and registration in the original directional art.
    headings = [0,18,38,64,90,116,145,162,180,198,215,244,270,296,322,342]
    shift = [(-1.5,-.9),(-1,0),(-.6,1.1),(0,-.6),(-.6,-1.35),(-.5,-.4),(-.8,1.4),(-1,1),(0,.25)]
    shift += [(-x,y) for x,y in shift[7:0:-1]]
    place(build, [(math.pi-math.radians(headings[d]),ground(i%cols*88+44+shift[d][0],i//cols*72+38+shift[d][1]))
                  for i,d in enumerate(dirs)])
    camera(sc,cols*88,len(dirs)//cols*72,4)
    render(sc,'bomber_'+(STEP if preview else 'render')+'.png',5 if preview else 24,transparent=True)


if STEP in ('pack','finish'):
    body = load(os.path.join(OUT,'bomber_render.png'), vivid=1.09, contrast=1.11)
    # Keep the cyan glass when the wings change team.
    b,g,r = body[...,:3].astype(float).transpose(2,0,1)
    body[...,4] = np.round(body[...,4]*np.clip((b-g*1.1)/38,0,1) * (b>r+8))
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
