"""Queued Blender steps: preview, hull, lance, pack. Run check with Blender Python."""
import os, sys, math, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "atv_flamethrower"
DESIGN = K.R + "art/design/" + NAME + "/"
STEP = sys.argv[-1]
CELL, ANCHOR = (76, 68), (33, 38)
MOBD, GUN, IDLE, MOVE = 24, 768, 896, 1024
if STEP != "check":
    from common import PX, SE, Matrix, reset, ground, mesh_object, camera, render, OUT
    from vehicles import Mesh, place, wheel, Sheet, grid_faces
    from hdpack import Pack, load

BLUE = (.012, .104, .62)
EDGE = (.022, .18, .83)
BLACK = (.022, .019, .018)
IRON = (.095, .083, .076)
RIM = (.234, .216, .194)
STEEL = (.195, .188, .181)


def weather(ob, hardware=False):
    """Paint in model space before the shared AO multiply, independent of heading and suspension."""
    nt = ob.data.materials[0].node_tree
    if nt.nodes.get("Wear"):
        return
    coord = nt.nodes.new("ShaderNodeTexCoord")
    coord.name = "Wear"
    pos = coord.outputs["Object"]
    split = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(pos, split.inputs[0])
    x,_,z = split.outputs
    noise = nt.nodes.new("ShaderNodeTexNoise")
    nt.links.new(pos,noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = .58
    noise.inputs["Detail"].default_value = 3
    grain = noise.outputs[0]
    ao = next(n for n in nt.nodes if n.type=="VECT_MATH")
    color = ao.inputs[0].links[0].from_socket

    def blend(mask, tint, mode="MIX"):
        nonlocal color
        node = nt.nodes.new("ShaderNodeMixRGB")
        node.blend_type = mode
        nt.links.new(mask,node.inputs[0])
        nt.links.new(color,node.inputs[1])
        node.inputs[2].default_value = (*tint,1)
        color = node.outputs[0]

    def calc(op,a,b=0):
        node = nt.nodes.new("ShaderNodeMath")
        node.operation = op
        for socket,value in zip(node.inputs,(a,b)):
            if isinstance(value,(int,float)):
                socket.default_value = value
            else:
                nt.links.new(value,socket)
        return node.outputs[0]

    def patch(center, radius):
        dist = nt.nodes.new("ShaderNodeVectorMath")
        dist.operation = "DISTANCE"
        nt.links.new(pos,dist.inputs[0])
        dist.inputs[1].default_value = center
        # Broken boundaries, with a softer rim of partially stained paint.
        d = calc("SUBTRACT",radius,dist.outputs["Value"])
        return calc("ADD",calc("MULTIPLY",d,2.4),calc("MULTIPLY",grain,4))

    blend(grain,(.64,.61,.58),"MULTIPLY")
    if hardware:
        # Oil from the swivel and corrosion at the retaining straps.
        for side in (-1,1):
            blend(patch((side*3.6,2.9,15.7),1.1),(.26,.21,.17),"MULTIPLY")
            for station in (-3,11):
                blend(patch((side*5.9,station,13.1),.86),(.16,.055,.019))
        blend(patch((2,12.1,16.6),.72),(.34,.16,.07),"MULTIPLY")
        # Scuffs on the enamel rails, confined to the outside of the tank.
        outer = calc("GREATER_THAN",calc("ABSOLUTE",x),8)
        blend(calc("MULTIPLY",outer,calc("GREATER_THAN",grain,.59)),(.065,.059,.052))
    else:
        blend(calc("LESS_THAN",z,7.25),(.039,.038,.038))
        blend(calc("LESS_THAN",z,calc("ADD",4,calc("MULTIPLY",grain,3))),(.092,.063,.04))
        for side in (-1,1):
            for a,b,c,r in [(5.65,-18,8,.28),(7.6,-14,9.7,.23),(11.25,-10+side,11.5,.54),
                            (11.2,3*side,11.3,.31),(11.05,14,11.4,.58),(7,17,10,.22)]:
                chip = patch((side*a,b,c),r)
                blend(calc("MULTIPLY",chip,calc("GREATER_THAN",grain,.43)),(.046,.042,.039))
        blend(patch((-3,-12,11),.9),(.24,.18,.13),"MULTIPLY")
    nt.links.new(color,ao.inputs[0])


def shell(mesh, sections, color):
    # Cross sections from the nose to the tail: station, half width, bottom, deck.
    vertices = []
    for y, w, z, top in sections:
        vertices.extend((x, y, h) for x, h in [
            (-w*.72,z), (-w,z+.6), (-w,top-.6), (-w*.79,top),
            (w*.79,top), (w,top-.6), (w,z+.6), (w*.72,z)])
    mesh.add(vertices, grid_faces(len(sections),8), color)


def hull(bounce, sheet):
    panels, roundparts, rubber = Mesh(), Mesh(), Mesh()
    box, pipe = panels.box, roundparts.tube
    shell(panels, [(-20,4.6,5,7.4),(-12,9,3,10.6),(-8,10,3,11.4),
                   (14,10,3,11.4),(18,8,4,10)], BLUE)
    box((-4,-20.25,5),(4,-19.9,7.1),BLACK)
    for z in (5.35,6,6.65):
        box((-3.8,-20.4,z),(3.8,-20.2,z+.23),IRON)
    box((-5,-14,9.5),(5,-9,11.1),EDGE)
    for y in np.arange(-13,-9,.85):
        box((-3.65,y,11),(3.65,y+.42,11.25),IRON)
    # Brushed tank with dished end caps and steel retaining bands.
    def tank(stations, radii, color):
        pipe([(0,y,11.3) for y in stations], radii, color, 36)
    tank([-7,-6.9,-6.3,-5.4,-4,14,15.4,16.3,16.9,17],
         [2,3,4.5,5.35,5.7,5.7,5.35,4.5,3,2],STEEL)
    for y in (-3,11):
        tank([y-1,y-.82,y+.82,y+1],[5.75,6.05,6.05,5.75],IRON)
        for i in (-1,1):
            tank([y+i*.84-.08,y+i*.84+.08],6.06,RIM)
    for z,r,h,c in [(15.5,3.7,1.5,BLACK),(17,3.3,.65,IRON),(17.65,2.6,.5,RIM)]:
        pipe([(0,2.6,z),(0,2.6,z+h)],r,c,24)
    for s in (-1,1):
        x = 9.45*s
        box((x-1.65,-13,10.4),(x+1.65,16,11.65),BLUE)
        pipe([(x,-13,11.3),(x,-10,12),(x,15,12),(s*7,18,12),(0,18,12)],.6,EDGE,8)
        for y in (-3,11):
            box((s*6.25-.8,y-1,11),(s*6.25+.8,y+1,13.3),IRON)
            pipe([(s*6.25,y,13.3),(s*6.25,y,13.6)],.5,RIM)
        for y in (-9,-5,0,5,10,14):
            pipe([(x,y,12.44),(x,y,12.72)],.39,RIM,6)
        for y in (-5,5):
            pipe([(s*10,y-2,11.1),(s*11,y,9.5),(s*10,y+2,11.1)],.58,EDGE,8)
        for y in (-10,0,10):
            # The sheet's side-view tire radius is 99 pixels.
            start = len(rubber.v)
            wheel(rubber,sheet,(336,380),99,s*13*20,75,y*20,0,16,tread=(.038,.032,.027))
            # Packed sand on individual tread blocks rotates with the wheel.
            tread = rubber.c[-1].reshape(6,16,6,3)
            rng = np.random.default_rng(120 + int(y) + s)
            dust = rng.uniform(0,1,(6,16,1,1))**3
            rubber.c[-1] = (tread * (1 + dust * (2.4,1.65,.95))).reshape(-1,3)
            if bounce:
                center = np.array([0,y*20,99])
                rot = np.array(Matrix.Rotation(-.29,3,"X"))
                for v in rubber.v[start:]:
                    v[:] = (v-center) @ rot.T + center
            for r,a,b,c in [(2.54,15,16.5,IRON),(2.09,16.5,16.8,RIM),
                            (1.65,16.8,17,BLACK),(1.03,17,17.42,STEEL)]:
                pipe([(s*a,y,4.95),(s*b,y,4.95)],r,c,20)
            for a in np.arange(8)*math.pi/4+-bounce*.29:
                Y,Z = y+1.38*math.cos(a),4.95+1.38*math.sin(a)
                pipe([(s*17,Y,Z),(s*17.16,Y,Z)],.19,RIM,6)
    W = Matrix.Scale(PX,4)
    lift = Matrix.Translation((0,0,-bounce*PX*1.65)) @ W
    weather(panels.out("enamel",lift,.62,.13,False,.16))
    weather(roundparts.out("hardware",lift,.64,.32),True)
    rubber.out("tires",Matrix.Scale(PX/20,4),.88)


def lance():
    p, g = Mesh(), Mesh()
    p.tube([(0,0,-2),(0,0,3)], [2.1,1.8],IRON,20)
    p.tube([(0,0,-1),(0,0,.1)],2.55,BLACK,20)
    shell(g,[(-15,1.33,2,4.4),(-3,2.42,1,5.72),(2,2.5,1,5.9)],(.133,.125,.119))
    g.box((-.78,-3,5.65),(.78,1.7,6.05),IRON)
    for a,b,r,c in [(-21,-18,.8,BLACK),(-18.4,-15,1.14,IRON),(-18.6,-18.1,1.21,RIM),
                    (1.8,5,2.1,IRON),(5,5.55,1.65,BLACK),(5.55,7,1.8,RIM),(7,8,1.28,IRON)]:
        p.tube([(0,a,3.25),(0,b,3.25)],r,c,16)
    for s in (-1,1):
        g.box((s*2.4-.22,-2,2.3),(s*2.4+.22,2,4.9),IRON)
        for y in (-1.5,1.5):
            p.tube([(s*2.55,y,3.5),(s*2.8,y,3.5)],.34,RIM,8)
    W = Matrix.Scale(PX,4)
    p.out("nozzle",W,.56,.35)
    g.out("shroud",W,.58,.35,False,.22)


def draw(step):
    sc = reset()
    preview = step == "preview"
    dirs = [0,4,8,10] if preview else range(16)
    cw,ch = CELL
    ax,ay = ANCHOR
    rows = 1 if preview or step=="lance" else 2
    if step != "lance":
        sheet = Sheet(NAME)
    for row in range(rows):
        def spots(gun=False):
            for i,d in enumerate(dirs):
                a = d*math.pi/8
                x,y = cw*i+ax,ch*row+ay
                if gun and preview:
                    x -= 2.6*math.sin(a)
                    y += 2*math.cos(a)-11.5
                yield math.pi-a,ground(x,y,18*PX if gun and preview else 0)
        if step != "lance":
            place(lambda: hull(row,sheet), list(spots()))
        if step != "hull":
            place(lance,list(spots(True)))
    w,h = len(dirs)*cw,rows*ch
    if step != "lance":
        X,Y = w*PX+20,-h*PX/SE-20
        mesh_object("ground",[(-20,Y,0),(X,Y,0),(X,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,NAME+"_"+step+".png",6 if preview else 24,transparent=True)


def pack():
    p = Pack()
    for part in ("hull","lance"):
        img = load(os.path.join(OUT,NAME+"_"+part+".png"),vivid=1.12,contrast=1.12)
        for d in range(16):
            if part=="lance":
                frames = [(GUN,0,0)]
            else:
                # Idle uses the higher suspension position, which changes frame at south.
                low = int(8<=d<=12 or d>=14)
                frames = [(MOVE,0,low),(MOVE,1,1-low),(IDLE,0,0)]
            for table,f,row in frames:
                p.add(part,MOBD,table+4*d,d,f,img,d,row,CELL,ANCHOR)
    p.save(NAME)


if STEP=="pack":
    pack()
elif STEP!="check":
    draw(STEP)


def check():
    """Reconstruct both layers using the game's offsets and the KHDS directory."""
    import subprocess
    L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1],np.uint8)
    base = L.tab("MOBD")[MOBD]
    data = open(K.R+"bin/HD/"+NAME+".hds","rb").read()
    magic,version,scale,count,_ = struct.unpack_from("<4s4I",data)
    assert (magic,version,scale)==(b"KHDS",1,4)
    records = {}
    for i in range(count):
        rec = struct.unpack_from("<4I4iI",data,20+36*i)
        records[rec[:4]] = rec[4:]
    used = set()
    def frame(table,d,f):
        seq = L.u(base+table+4*d)
        assert seq+4+4*f in L.ptr
        ptr = L.u(seq+4+4*f)
        ox,oy,_,img = struct.unpack_from("<4i",L.d,ptr)
        w,h,v = K.raw_hash(L,img)
        key = v,w,h,L.u(img+4)&1
        used.add(key)
        return ptr,ox,oy,img,records[key]
    for t,n in ((MOVE,2),(IDLE,1),(GUN,1)):
        assert base+t+64 not in L.ptr
        for d in range(16):
            assert L.u(L.u(base+t+4*d)+4+4*n) in (0,0xffffffff)
            for f in range(n):
                frame(t,d,f)
    assert len(used)==count
    canvas = np.full((1600,1600,3),[197,164,115],np.uint8)
    def paste(t,d,f,x,y):
        ptr,ox,oy,img,(dx,dy,w,h,pos) = frame(t,d,f)
        X,Y = x-4*ox,y-4*oy
        ow,oh,pix,*_ = L.sprite(img)
        a = np.frombuffer(pix,np.uint8).reshape(oh,ow).repeat(4,0).repeat(4,1)
        canvas[Y:Y+oh*4,X:X+ow*4][a>0] = palette[a[a>0]]
        X,Y = X+260+dx,Y+dy
        px = np.frombuffer(data,np.uint8,w*h*4,pos).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,pos+w*h*4)
        if t!=GUN:
            assert (mask>128).sum()>500
        bg = canvas[Y:Y+h,X:X+w]
        bg[:] = np.clip(px[...,2::-1]+bg*(1.-px[...,3:]/255.),0,255)
        return ptr
    # Clockwise idle pairs followed by idle, both running frames and isolated gun.
    for i in range(24):
        d = i if i<16 else (4 if i<20 else 10)
        x,y = 130+530*(i%3),122+200*(i//3)
        k = 0 if i<16 else i%4
        if k==3:
            paste(GUN,d,0,x,y)
            continue
        ptr = paste(IDLE if k==0 else MOVE,d,max(0,k-1),x,y)
        idx,u,v = struct.unpack_from("<3i",L.d,L.u(ptr+24))
        assert idx==0
        paste(GUN,d,0,x+u//64,y+v//64)
    src = K.R+"art/prototype/out/"+NAME+"_check.png"
    K.png(src,1600,1600,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","95",src,
                    "--out",DESIGN+"check.jpg"],check=True)
    print("Verified",count,"sprites")


if STEP=="check":
    check()
