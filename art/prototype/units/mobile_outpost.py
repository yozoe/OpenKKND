"""Mobile outpost. Run reference/check in Python, preview/render0..render3/pack via the Blender queue."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "mobile_outpost"
DESIGN = K.R + "art/design/" + NAME + "/"
MOBD = 0x35
TABLES = {832: 1, 960: 4}


def frames():
    level = K.L(K.R + "bin/LEVELS/640/SPRITES.LVL")
    base = level.tab("MOBD")[MOBD]
    for table, count in TABLES.items():
        for d in range(16):
            p = level.u(base + table + 4*d)
            assert level.u(p + 4*count + 4) == 0xffffffff
            for f in range(count):
                frame = level.u(p + 4*f + 4)
                ox, oy = struct.unpack_from("<ii", level.d, frame)
                im = level.u(frame + 12)
                w, h, data, flag, ptr = level.sprite(im)
                key = (K.raw_hash(level, im)[2], w, h, flag & 1)
                yield table, d, f, ox, oy, key, data


if sys.argv[-1] == "reference":
    pal = K.mapitem(K.L(K.R + "bin/LEVELS/640/SURV_01.LVL"))[1]
    W, H = 8*96, 4*76
    rgb = bytearray([187,165,130]*W*H)
    for t,d,f,x,y,key,data in frames():
        if t == 832:
            print(d,x,y,key[1:3])
            continue
        if f > 1:
            continue
        w = key[1]
        for i,c in enumerate(data):
            if c:
                j = ((d//8*76+f*152+44-y+i//w)*W+d%8*96+48-x+i%w)*3
                rgb[j:j+3] = bytes(pal[c])
    K.png(DESIGN+"original.png", W*2,H*2,b''.join(b''.join(rgb[i:i+3]*2 for i in range(j,j+W*3,3))*2 for j in range(0,len(rgb),W*3)))
    sys.exit()


def check():
    import numpy as np
    import subprocess
    blob = open(K.R+"bin/HD/"+NAME+".hds", "rb").read()
    magic, version, scale, count, team = struct.unpack_from("<4s4I", blob)
    assert (magic,version,scale,count) == (b"KHDS",1,4,64)
    index = {}
    for i in range(count):
        entry = struct.unpack_from("<4I4iI",blob,20+36*i)
        index[entry[:4]] = entry[4:]
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    canvas = np.full((6*300,8*400,3), [193,161,114], np.uint8)
    seen, coverage, centres = {}, [], [[] for _ in range(16)]
    for t,d,f,ox,oy,key,data in frames():
        dx,dy,w,h,p = index[key]
        px = np.frombuffer(blob,np.uint8,4*w*h,p).reshape(h,w,4)
        mask = np.frombuffer(blob,np.uint8,w*h,p+4*w*h).reshape(h,w)
        a = px[:,:,3]
        coverage.append((mask[a>210]>128).mean())
        pos = (dx-4*ox,dy-4*oy)
        iy,ix = np.nonzero(a>210)
        centres[d].append((ix.mean()+pos[0],iy.mean()+pos[1]))
        assert seen.setdefault(key,(d,pos)) == (d,pos)
        if t == 832:
            row,col = divmod(d,4)
        elif d in (2,8):
            row,col = (4 if d==2 else 5),f
        else:
            continue
        x,y = col*800+200,row*300+162
        orig = np.frombuffer(data,np.uint8).reshape(key[2],key[1]).repeat(4,0).repeat(4,1)
        dst = canvas[y-4*oy:y-4*oy+orig.shape[0],x-4*ox:x-4*ox+orig.shape[1]]
        dst[orig>0] = pal[orig[orig>0]]
        x,y = x+400+pos[0],y+pos[1]
        dst = canvas[y:y+h,x:x+w]
        dst[:] = np.minimum(255, px[:,:,2::-1] + dst.astype(float)*(1-a[:,:,None]/255))
    drift = np.ptp(centres,axis=1).max()
    print("Maximum opaque centroid drift in HD pixels",drift)
    assert drift < 2 and min(coverage) > .10
    print(len(seen), "unique keys, team coverage",min(coverage),max(coverage))
    path = K.R+"art/prototype/out/"+NAME+"_check.png"
    K.png(path,3200,1800,canvas.tobytes())
    subprocess.run(["sips","-Z","1600","-s","format","jpeg","-s","formatOptions","96",path,"--out",DESIGN+"check.jpg"],check=True)


if sys.argv[-1] == "check":
    check()
    sys.exit()


from common import *
from vehicles import Mesh, place, grid_faces
from hdpack import Pack, load

# Dimensions in original pixels. The plan view spans columns 74..692,
# track centres 134 and 635. Keep the slightly wider drum of the sprite.
blue = (.009,.068,.325)
edge = (.032,.19,.73)
navy = (.009,.034,.104)
iron = (.062,.058,.055)
black = (.019,.016,.015)
steel = (.119,.115,.111)
silver = (.161,.155,.148)
earth = (.155,.105,.073)
dust = (.215,.157,.105)
rust = (.157,.056,.021)
oil = (.031,.025,.021)
pi = math.pi


def build(phase):
    body, trim, bolts = Mesh(), Mesh(), Mesh()

    # Flat, irregular wear decals in each panel's local coordinates.
    wear, deck_mesh = Mesh(), Mesh()
    rng = np.random.default_rng(53)
    def mark(surface, u, v, rx, ry, color):
        verts = [surface(u,v)]
        for k in range(12):
            angle = k*pi/6
            r = rng.uniform(.55,1.18)
            verts.append(surface(u+rx*r*math.cos(angle),v+ry*r*math.sin(angle)))
        wear.add(verts,[(0,k+1,(k+1)%12+1) for k in range(12)],color)

    def box(m, pos, size, color, angle=0, roll=0):
        R = Matrix.Rotation(angle,3,"Z") @ Matrix.Rotation(roll,3,"X")
        v = [R @ Vector((x*size[0],y*size[1],z*size[2])) + Vector(pos)
             for z in (-.5,.5) for x,y in ((-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5))]
        m.add(v,grid_faces(2,4),color)

    def drum(n, profile, color, start=0):
        v = [(r*math.cos(start+i*2*pi/n),r*math.sin(start+i*2*pi/n),z)
             for z,r in profile for i in range(n)]
        (deck_mesh if color in (steel,silver) else trim).add(v,grid_faces(len(profile),n),color)

    drum(12,[(1.5,18),(4,22),(13.8,22)],iron,pi/12)
    drum(12,[(4,22.1),(5,22.1)],black,pi/12)
    drum(12,[(13.5,22.2),(14.6,22.2),(15,21.6)],steel,pi/12)
    for i in range(12):
        a = i*pi/6
        def radial(x,y,z):
            return (-y*math.sin(a)+x*math.cos(a),y*math.cos(a)+x*math.sin(a),z)
        box(trim,radial(0,21.3,9.2),(11,.32,8.45),iron,a)
        for x in (-4.6,4.6):
            for z in (6,12.3):
                bolts.tube([radial(x,21.4,z),radial(x,21.74,z)],.4,steel,6)
        deck = lambda x,y: radial(x,y,15.025)
        if i%3:
            mark(deck,.18,19.9,1.12,.83,rust)
        for x in (-4.6,4.6):
            mark(lambda u,v: radial(u,21.48,v),x,5.95,.78,.92,rust)
        bolts.tube([radial(0,19.9,15),radial(0,19.9,15.35)],.55,silver,8)
    # Forward folding door, opposite the single aft housing.
    box(body,(0,-21.9,8.2),(12,3.1,13.3),blue)
    box(trim,(0,-23.5,8),(9,.45,11),navy)
    for z in (4.6,8,11.4):
        box(trim,(0,-23.9,z),(8,.7,2.4),blue)
    for x in (-5,5):
        box(trim,(x,-23.6,8.4),(1,.8,12),edge)
    drum(5,[(14,9),(21,9)],iron,pi/2)
    drum(5,[(21,9.3),(22,9.3),(22.6,8.6),(24,.3)],silver,pi/2)
    for i in range(5):
        a = i*2*pi/5
        roof = lambda x,y: radial(x,y,21.025)
        for side in (-1,1):
            y = rng.uniform(10.5,15.9)
            mark(roof,side*4.03,y,.86,1.51,iron)
            mark(lambda u,v: radial(u,v,21.04),side*4.02,y+.28,.42,.81,steel)
            mark(roof,side*3.65,9.32,.84,.72,rust)
            mark(lambda u,v: radial(u,v,21.18),side*3.72,17.78,1.04,.53,iron)
        # Seepage at the vent base, just outside the grille.
        mark(lambda u,v: radial(u,v,15.045),rng.uniform(-2,2),19.13,1.84,.87,oil)
        box(body,radial(0,13,17.7),(10,12.4,6.6),blue,a)
        box(trim,radial(0,17.8,17.8),(10.25,1.4,6.7),edge,a)
        box(trim,radial(0,19.2,17.6),(8,.45,4.3),black,a)
        for z in (16.3,17.6,18.9):
            box(trim,radial(0,19.5,z),(7.4,.34,.52),iron,a)
        for x in (-4,4):
            box(trim,radial(x,13,21.02),(.38,8,.15),navy,a)
        box(trim,radial(0,9,21.04),(8.4,.38,.15),edge,a)
        for x in (-3.7,3.7):
            for y in (9,17.8):
                bolts.tube([radial(x,y,21),radial(x,y,21.36)],.32,steel,6)
        bolts.tube([radial(0,7.4,22.6),radial(0,7.4,23.2)],.58,iron,8)

    # Run each shoe around the full track, advancing 1/4 pitch per frame.
    loop = np.array([(-20,10.8),(20,10.8),(24.7,6.5),(24.7,5),
                     (20,.8),(-20,.8),(-24.7,5),(-24.7,6.5),(-20,10.8)])
    arc = np.r_[0,np.linalg.norm(np.diff(loop,axis=0),axis=1).cumsum()]
    pitch = arc[-1]/32
    def point(t):
        return np.array([np.interp(t%arc[-1],arc,c) for c in loop.T])
    for y in (-9,9):
        trim.tube([(-28,y,6),(28,y,6)],3.6,steel,12)
    for s in (-1,1):
        for y in (-9,9):
            trim.tube([(23*s,y,6),(25*s,y,6)],4,iron,12)

        def shield(x,width,outline,color):
            v = [(s*x+u,y,z) for u in (-width/2,width/2) for y,z in outline]
            body.add(v,grid_faces(2,len(outline)),color)
        shield(29.5,10,[(-24,5),(-20,1.1),(20,1.1),(24,5),(24,6.6),(20,10.5),(-20,10.5),(-24,6.6)],blue)
        shield(34.6,.9,[(-6,2.5),(6,2.5),(8,9),(-8,9)],iron)
        for end in (-1,1):
            panel = [(7,2.5),(19.5,2.5),(22.7,5.8),(19.5,9),(9,9)]
            shield(34.6,.9,[(y*end,z) for y,z in panel[::end]],iron)
            for y in (5,10,19):
                for z in (3.6,8):
                    bolts.tube([(s*35,end*y,z),(s*35.35,end*y,z)],.45,steel,6)
        for end in (-1,1):
            for y in (5,10,19):
                mark(lambda u,v: (s*35.07,u,v),end*y,3.58,1.09,.83,rust)
            for y in (2,12,16):
                mark(lambda u,v: (s*35.08,u,v),end*y,3.16,1.76,.54,earth)
        for j in range(32):
            t = (j+phase/4)*pitch
            y,z = point(t)
            dy,dz = point(t+1.4)-point(t-1.4)
            b = math.atan2(dz,dy)
            def link(u,h):
                return (s*29.5+u,y-h*math.sin(b),z+h*math.cos(b))
            box(trim,link(0,0),(9.2,pitch*.96,1.12),iron,0,b)
            # Four frames advance one shoe. Repeat its wear at that pitch
            # so the loop from frame 3 to frame 0 has no colour jump.
            rng = np.random.default_rng(530+s)
            shoe = earth
            box(trim,link(0,.56),(8.9,pitch*.86,.55),shoe,0,b)
            def tread(u,v):
                x0,y0,z0 = link(u,.85)
                return x0,y0+v*math.cos(b),z0+v*math.sin(b)
            mark(tread,rng.uniform(-2,2),.38,1.86,.82,dust)
            mark(tread,3*s,-.2,1.09,.84,rust)
            for x in (-3,3):
                bolts.tube([link(x,.8),link(x,1.02)],.34,steel,6)
    for m,n,b in ((body,"armor",.47),(deck_mesh,"deck",.12),(trim,"plates",.12),(bolts,"fasteners",0)):
        ob = m.out(n,Matrix.Scale(PX,4),.61,.19,False,b*PX)
        if m in (body, deck_mesh):
            # Object coordinates stay fixed across the 16 linked copies.
            nt = ob.active_material.node_tree
            base = nt.nodes["Principled BSDF"].inputs["Base Color"]
            noise = nt.nodes.new("ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = .63
            noise.inputs["Detail"].default_value = 3
            nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], noise.inputs["Vector"])
            ramp = nt.nodes.new("ShaderNodeValToRGB")
            for e, x, val in zip(ramp.color_ramp.elements,(.32,.68),(.52,1.29)):
                e.position, e.color = x, (val,val,val,1)
            nt.links.new(noise.outputs["Fac"],ramp.inputs[0])
            mix = nt.nodes.new("ShaderNodeVectorMath")
            mix.operation = "MULTIPLY"
            nt.links.new(base.links[0].from_socket,mix.inputs[0])
            nt.links.new(ramp.outputs[0],mix.inputs[1])
            nt.links.new(mix.outputs[0],base)
    wear.out("weathering",Matrix.Scale(PX,4),.84,.05,False)


CELL, ANCHOR = (112,96),(51,52)
step = sys.argv[-1]
path = os.path.join(OUT,NAME+"_render.png")
batches = ["render%d" % i for i in range(4)]
if step == "preview" or step in batches:
    sc = reset()
    dirs = [0,2,4,8] if step=="preview" else range(16)
    rows = 1
    cw,ch = CELL
    phase = 0 if step=="preview" else batches.index(step)
    place(lambda:build(phase),[(pi-d*pi/8,ground(i*cw+ANCHOR[0],ANCHOR[1]+1.5)) for i,d in enumerate(dirs)])
    w,h = cw*len(dirs),ch*rows
    mesh_object("ground",[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                          (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,NAME+"_"+step+".png",6 if step=="preview" else 24,transparent=True)
elif step=="pack":
    paths = [os.path.join(OUT,NAME+"_"+b+".png") for b in batches]
    if not any(os.path.exists(p) for p in paths):
        paths = [path]  # Combined sheet from the first run
    img = np.concatenate([load(p,vivid=1.15,contrast=1.15) for p in paths])
    pack = Pack()
    # Idle keys are all present in motion, at direction-dependent phases.
    for t,d,f,x,y,key,data in frames():
        if t==960:
            pack.add(NAME,MOBD,t+4*d,d,f,img,d,f,CELL,ANCHOR)
    assert all(r[5] in pack.found for r in frames())
    pack.save(NAME)
