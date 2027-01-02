"""Evolved oil tanker. Queue steps: block, preview, proof (optional), render (includes pack).
Run check and gallery with numpy Python. Gallery uses the archived pass1.hds in out/."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'mute_oil_tanker'
STEP = sys.argv[-1]
CELL, ANCHOR = (108, 94), (49, 45)
DESIGN=K.R+'art/design/'+NAME+'/'
if STEP not in ('check','gallery','mask'):
    from common import *
    import vehicles as V
    from hdpack import Pack, load


def weathered(base, name, stops):
    """Use local coordinates so chips follow each bevel through all headings."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = base.copy()
    mat.name = name
    nodes = mat.node_tree.nodes
    noise = next(n for n in nodes if n.type == 'TEX_NOISE')
    coords = nodes.new("ShaderNodeTexCoord")
    mat.node_tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 3
    ramp = next(n for n in nodes if n.type == 'VALTORGB').color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i, (t, color) in enumerate(stops):
        e = ramp.elements.new(t) if i else ramp.elements[0]
        e.position, e.color = t, (*color, 1)
    return mat


def model(frame):
    cobalt=(.009,.044,.203)
    blue=material("paint",cobalt,.59,.23,.26,3,.072)
    steel=material("steel",(.284,.277,.26),.72,.46,.38)
    iron=material("iron",(.115,.103,.092),.68,.4)
    rust=(.155,.051,.016)
    chip=(.043,.037,.03)
    chipped=weathered(blue,"folded edges",[(.30,rust),(.36,chip),(.416,cobalt),
                                             (.66,(.022,.072,.27))])
    faded=material("faded sheet",(.016,.058,.238),.61,.22,.22,3,.072)
    deep=material("repair sheet",(.004,.022,.123),.62,.2,.09,3,.01)
    bare=material("scuffed steel",(.135,.111,.086),.69,.36,.38,4,.08)
    # Object space avoids stretching the finish along the long axis of each sheet.
    for paint in (blue,faded,chipped,bare):
        tree=paint.node_tree
        noise=next(n for n in tree.nodes if n.type=='TEX_NOISE')
        tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
        noise.inputs['Scale'].default_value=10.5 if paint!=chipped else 6.5
        noise.inputs['Detail'].default_value=2
    lip=weathered(blue,"worn rolled seam",[(.31,rust),(.39,chip),(.445,(.11,.081,.055)),
                                              (.47,(.006,.02,.091)),(.59,(.026,.09,.33))])
    next(n for n in lip.node_tree.nodes if n.type=="TEX_NOISE").inputs["Scale"].default_value=7.5
    tyre=material("dusty sidewall",(.048,.041,.035),.9,0,.35,7,.09)
    oxidized=weathered(iron,"oxide",[(.33,rust),(.38,rust),(.43,chip),
                                      (.54,(.155,.138,.121)),(.68,(.24,.23,.21))])
    dust=weathered(iron,"road dust",[(.31,chip),(.47,(.082,.064,.048)),
                                      (.59,(.17,.105,.052)),(.67,(.24,.16,.085))])
    black=material("rubber",(.014,.012,.011),.88)
    drum=material("tarred hide",(.036,.031,.029),.84,.08,.65,4,.16)
    oil=material("pitch",(.006,.004,.003),.5)
    rope=material("rope",(.29,.165,.073),.89)
    leather=material("leather",(.102,.052,.025),.85)
    lamp=material("lens",(.39,.31,.19),.39)
    groove=material("groove",(.004,.013,.04))
    def solid(mat, rings, bevel=0, smooth=False, closed=True):
        n = len(rings[0])
        faces = [(i,i-i%n+(i+1)%n,i-i%n+(i+1)%n+n,i+n) for i in range(n*(len(rings)-1))]
        if closed:
            faces.extend([tuple(reversed(range(n))),tuple(range(len(faces),len(faces)+n))])
        ob = mesh_object(mat.name, [Vector(v)*PX for ring in rings for v in ring], faces, mat, smooth)
        if smooth and closed:
            for p in ob.data.polygons[-2:]:
                p.use_smooth = False
        if bevel:
            b = ob.modifiers.new('worn edge','BEVEL')
            b.width, b.segments = bevel*PX, 3
            b.harden_normals = True
        return ob

    def panel(mat, levels, bevel=.18):
        solid(mat,[[(s*w,y,z) for s,y in [(-1,a),(1,a),(1,b),(-1,b)]] for z,w,a,b in levels],bevel)

    def box(mat,x,y,z,w,l,h,b=.12):
        return solid(mat,[[(x+i*w/2,y+j*l/2,Z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
                   for Z in (z-h/2,z+h/2)],b)

    def pipe(mat, pts, r, n=12, closed=True):
        pts=list(map(Vector,pts))
        rings=[]
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            if i==0:
                a=t.orthogonal().normalized()
            b=t.cross(a).normalized()
            a=b.cross(t)
            radius=r[i] if isinstance(r,list) else r
            rings.append([p+radius*(a*math.cos(q)+b*math.sin(q)) for q in np.arange(n)*2*math.pi/n])
        solid(mat,rings,0,True,closed)



    def slab(mat,xy,z,h,b=.1):
        solid(mat,[[(x,y,t) for x,y in xy] for t in (z,z+h)],b)

    axles=(-28,11.6,22)
    block=STEP=='block'
    for s in (-1,1):
        box(iron,s*5,-4,6,2,63,2.4)
    box(oxidized,0,-1,7.5,18,45,1.3)
    panel(blue,[(6,6,-37,-20),(12,6.6,-37,-20),(13.6,5.4,-36,-20),
                (14,4,-35,-20)],.6)
    box(oxidized,0,-38,6,16,1.6,2.2,.5)
    box(iron,0,-11,10,17,20,5)
    # Crown all three skins and the underlying flange on the same radius.
    def crown(x):
        return 21.91-.016*x*x

    def skin(mat,left,right,front,rear,depth,thickness,bevel):
        rings=[]
        for x in np.linspace(left,right,1+math.ceil(right-left)):
            top=crown(x)-depth
            rings.append([(x,front,top-thickness),(x,rear,top-thickness),
                          (x,rear,top),(x,front,top)])
        solid(mat,rings,bevel)

    skin(deep,-10,10,-20.9,-.3,.57,1.48,.36)
    scar=[(0,0),(.79,.04),(1,.44),(.68,.53),(.52,1),(.32,.66),(.05,.83)]
    def scrape(mat,points):
        solid(mat,[[(x,y,z+h) for x,y,z in points] for h in (-.12,.044)])

    pipe(steel,[(10,-16,6),(10,-16,23),(10,-15.4,24)],.66,18,False)
    for y in (3,10.2,17.4):
        box(drum,0,y,14.6,18.6,7.1,14,2.6)
    box(blue,0,24,7.7,20,7,2)
    for s in (-1,1):
        xy=[(s*x,y) for x,y in [(1,27),(9,20),(10,26),(4,30),(1,30)]]
        slab(chipped,xy[::s],8.6,1.4,.23)
        scrape(bare,[(s*(2.1+3*a),29.94-1.46*b-.35*a,10) for a,b in scar[::s]])
    pipe(black,[(0,24,10),(0,28,10),(0,30,9),(0,31,5)],1.2)
    for y in axles:
        pipe(iron,[(-11 if y>0 else -8,y,5.14),(11 if y>0 else 8,y,5.14)],1.1)
        for s in (-1,1):
            x=s*(7.8 if y<0 else 11.7)
            # Rounded tyre shoulder and paired chevron tread blocks.
            pipe(tyre,[(x+t,y,5.14) for t in (-2.8,-2.54,-1.93,1.93,2.54,2.8)],
                 [3.93,4.63,4.96,4.96,4.63,3.93],36)
            if not block:
                def hub(mat,a,b,r):
                    pipe(mat,[(x+s*a,y,5.14),(x+s*b,y,5.14)],r,24)
                hub(dust,2.71,2.83,2.94)
                hub(black,2.83,2.87,2.48)
                hub(oxidized,2.87,2.94,2.14)
                hub(iron,2.94,3.1,1.27)
                hub(dust,3.1,3.27,.84)
                for i in range(18):
                    a=(i+.47*frame)*math.pi/9
                    rings=[]
                    for u in (-2.32,0,2.32):
                        rings.append([(x+u,y+r*math.sin(t+a+abs(u)*.047),5.14+r*math.cos(t+a+abs(u)*.047))
                                     for t,r in [(-.123,4.17),(-.104,5.14),(.104,5.14),(.123,4.17)]])
                    solid(tyre if i%5 else iron,rings,.06)
                    if not i%3:
                        pipe(dust,[(x+s*t,y+1.72*math.sin(a),5.14+1.72*math.cos(a)) for t in (2.92,3.13)],.27,6)
            rings=[]
            for a in np.linspace(-1.32 if y!=22 else -.96,1.32 if y!=11.6 else .96,24):
                rings.append([(x+u,y+r*math.sin(a),5+r*math.cos(a))
                              for u,r in [(-3,5.39),(3,5.39),(3,6),(2,6.5),(-2,6.5),(-3,6)]])
            solid(chipped,rings,.16)
            if not block:
                # Worn outer lip of each guard, following the wheel arch.
                start={-28:-.64,11.6:.15,22:-.32}[y]+s*.17
                patch=[]
                for a,b in scar[::s]:
                    t=start+.57*a
                    u=2.86-2.36*b
                    r=6.5-.5*max(0,u-2)
                    patch.append((x+s*u,y+r*math.sin(t),5+r*math.cos(t)))
                scrape(bare,patch)
                pipe(lip,[(x,y+6.32*math.sin(a),5+6.32*math.cos(a)) for a in
                           np.linspace(-.89 if y==22 else -1.23,.89 if y==11.6 else 1.23,18)],.38)
    if block:
        return

    for left,right,paint in [(-9.84,-3.59,blue),(-2.84,2.84,faded),(3.59,9.84,blue)]:
        skin(paint,left,right,-20.82,-.4,0,.78,.24)
    # Rolled front edge, interrupted by the bare patches.
    pipe(lip,[(x,-20.83,crown(x)-.25) for x in range(-9,10)],.33)
    for x,y,w,h in [(-9.35,-20.79,3.36,2.32),(-5.5,-20.78,1.42,.89),
                    (-1.91,-20.8,2.74,1.72),(5.92,-20.77,3.63,2.03),
                    (8.5,-12.1,1.31,2.56),(-9.77,-5.21,1.44,3.44)]:
        scrape(bare,[(x+w*a,y+h*b,crown(x+w*a)) for a,b in scar])
    for s in (-1,1):
        # Turned-down seam lips catch light against the dusty recess.
        pipe(lip,[(s*3.72,y,crown(3.72)-.07) for y in (-20.42,-.86)],.21)
        pipe(lip,[(s*9.62,y,crown(9.62)-.11) for y in (-20.45,-.8)],.25)
        box(groove,s*3.22,-10.6,21.2,.81,19.93,.19,.04)
        for y,length in [(-18,4.4),(-6,2.7)]:
            box(dust,s*3.22,y,21.32,.56,length,.1,.04)
        box(steel,s*2.94,-28.8,14.08,1.21,14.6,.63,.21)
        pipe(steel,[(s*2.94,-36,14.1),(s*2.94,-37.2,12.4)],.61)
        for y in (-34,-24):
            box(iron,s*2.94,y,14.41,.57,.54,.21)
        pipe(steel,[(s*8.55,-21.8,12),(s*8.55,-19.7,19.2)],.56)
        pipe(leather,[(s*8.5,-1,8),(s*8.5,-1,19)],.72)
        for y,z in ((-1,10),(-1,17),(-20,17),(-21.6,12.6)):
            for t in (0,.43):
                pipe(rope,[(8.55*s,y,z+t),(8.55*s,y,z+t+.38)],.85)
        box(oxidized,s*8.65,-11,10,1,19,4,.22)
        box(leather,s*8.98,-16.3,10,.6,7,3.6)
        for z in (9.4,10.7):
            box(black,9.2*s,-6,z,.25,5.4,.48)
        box(dust,s*9,-17,5.4,4.4,7,.62)
        box(oxidized,s*8,-9,5,3.5,5.6,3,.36)
        for y in (-11,-7):
            box(iron,s*8,y,5,3.8,.54,3.3)
        # Cab, worn seat backs, engine block and belt pulleys.
        box(leather,s*4,-15,14,5,1.9,5,.72)
        box(dust,s*4,-17.4,12.8,5,4.5,1.2)
        for y,r in ((-9,1.8),(-4.5,1.4)):
            pipe(iron,[(6*s,y,14),(7*s,y,14)],r)
            pipe(oxidized,[(7*s,y,14),(7.5*s,y,14)],r*.51)
        pipe(oxidized,[(s*6,-36,9),(s*6,-37.8,9)],1.45)
        pipe(lamp,[(s*6,-37.8,9),(s*6,-38.1,9)],1.04)
        for y in (3,10.2,17.4):
            pipe(steel,[(8.35*s,y,20.2),(9.4*s,y,19.6),(9.72*s,y,18.7),(9.72*s,y,9)],.49)
            for z in (11.7,17.6):
                box(oxidized,9.69*s,y,z,1.38,1.54,1.06)
        pipe(oxidized,[(s*7,-6,5),(s*7,6,5)],1)
        for y in (-4,3):
            pipe(dust,[(s*7,y,5),(s*7,y+.82,5)],1.28)
        for x,y in ((3,28.6),(8,23.5)):
            box(iron,s*x,y,10,.65,.65,.39)
    box(steel,0,-21.8,12.7,17,1.18,1.12)
    box(oxidized,0,-20.35,18.68,17,.75,.73)
    for x,y in ((-4,-30),(4,-34)):
        slab(oxidized,[(x,y),(x+.82,y+.47),(x+.5,y+1.9),(x-.5,y+2.6),(x-.26,y+.6)],13.82,.2)
    for s in (-1,1):
        pipe(lip,[(s*5,-36,13.5),(s*5.9,-33,13.51),(s*5.9,-23,13.51)],.42)
    box(black,0,-37,9.7,9,1.24,6.5,.46)
    for i in range(-3,4):
        box(oxidized,i*1.22,-37.74,9.72,.58,.61,6.27)
    box(iron,0,-6,14,12,8,4,.5)
    for x in (-4,0,4):
        box(oxidized,x,-6,16,2.8,6,1.5,.5)
    pipe(black,[(10,-16,22),(10,-15.55,23.76)],.57)
    pipe(oxidized,[(10,-16,15),(10,-16,16)],.84)
    for j,y in enumerate((3,10.2,17.4)):
        x=(0,-1,1)[j]
        box(oxidized,x,y,21.62,5.65,2.25,.21)
        for dx in (-2,0,2):
            box(dust,x+dx,y,21.75,.45,2.59,.25)
        pipe(oil,[(x+2.3,y,21.64),(x+3.4,y-.41,21.64),(x+5,y+.12,21.59)],[.65,.41,.08])
    pipe(oxidized,[(0,24,9.7),(0,24,11.3)],1.43)
    pipe(black,[(0,24,11.3),(0,24,11.5)],1.02)
    pipe(steel,[(0,30.6,6.6),(0,31,5),(0,31.2,4.5)],[1.36,1.39,1.62],20,False)
    for y in (26,27.5):
        pipe(iron,[(0,y,10),(0,y+.42,10)],1.31)


def source(level,d,f):
    u=level.u
    base=level.tab('MOBD')[48]
    t=u(base+832+4*d)
    idle=u(base+704+4*d)
    assert u(t+12)==0xffffffff and u(idle+8)==0 and u(t+4)==u(idle+4)
    fr=u(t+4+4*f)
    ox,oy,_,image=struct.unpack_from('<iiII',level.d,fr)
    return ox,oy,image


def draw(preview, frame=0):
    sc = reset()
    dirs = [0, 4, 8, 6, 12] if preview else range(16)
    if STEP == "preview":
        dirs = [6,12,14,8]
    w, h = CELL
    ax, ay = ANCHOR
    rows = 1
    for f in range(rows):
        V.place(lambda: model(frame), [(math.pi-d*math.pi/8, ground(j*w+ax, f*h+ay+10))
                                         for j, d in enumerate(dirs)])
    if STEP == "block":
        grey = material("grey",(.25,.25,.25))
        for o in sc.objects:
            if o.type == 'MESH':
                for i in range(len(o.data.materials)):
                    o.data.materials[i] = grey
    else:
        mesh_object("ground", [(-20,-50,0),(200,-50,0),(200,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc, len(dirs)*w, rows*h, 4)
    if STEP == "block":
        render(sc, NAME+"_block.png", 4, True)
        pixels = load(os.path.join(OUT, NAME+"_block.png"),1,1,1)
        level = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
        pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
        tiles = []
        for j,d in enumerate(dirs):
            u = level.u
            f = u(u(level.tab("MOBD")[48]+704+4*d)+4)
            x,y,_,im = struct.unpack_from("<iiII",level.d,f)
            a,b,raw,*_ = level.sprite(im)
            src = np.frombuffer(raw,np.uint8).reshape(b,a)
            bg = np.full((h,w,3),187)
            bg[ay-y:ay-y+b,ax-x:ax-x+a] = np.where(src[...,None]>0,pal[src],187)
            orig = bg.repeat(4,0).repeat(4,1)
            tile = pixels[:,j*w*4:(j+1)*w*4]
            yy,xx=np.nonzero(tile[:,:,3]>200)
            tile=np.roll(tile,(4*(ay-round((yy.min()+yy.max()+1)/8+y-b/2)),
                               4*(ax-round((xx.min()+xx.max()+1)/8+x-a/2))),axis=(0,1))
            over = orig*(1-tile[:,:,3:4]/510.)+tile[:,:,2::-1]*.5
            tiles.append(np.hstack((orig,over)).astype(np.uint8))
        rgb = np.vstack(tiles)
        path = os.path.join(OUT, NAME+"_outline.png")
        K.png(path,rgb.shape[1],len(rgb),rgb.tobytes())
        subprocess.run(["sips","-s","format","jpeg",path,"--out",DESIGN+"outline.jpg"],check=True)
        return
    render(sc, NAME + ("_preview.png" if preview else "_row%d.png" % frame), 5 if preview else 8, True)
    if preview:
        px = load(os.path.join(OUT, NAME+"_preview.png"),1.12,1.15,1.35)
        rgb = (px[:,:,2::-1]+(1-px[:,:,3:4]/255)*np.array([207,174,127])).clip(0,255).astype(np.uint8)
        K.png(os.path.join(OUT, NAME+"_proof.png"),rgb.shape[1],len(rgb),rgb.tobytes())
        m = (px[:,:,4]>128)&(px[:,:,3]>242)
        print("blue",px[:,:,2::-1][m].mean(0),"mask",m.sum()/(px[:,:,3]>242).sum())




if STEP in ('block','preview'):
    draw(True)

if STEP in ('preview','proof'):
    px=load(os.path.join(OUT,NAME+'_preview.png'),1.12,1.15,1.35)
    h,w=px.shape[0],px.shape[1]//4
    head=struct.pack('<4s4I',b'KHDS',1,4,4,0)
    data=bytearray()
    for i in range(4):
        cell=px[:,i*w:i*w+w]
        head+=struct.pack('<4I4iI',0,0,0,0,0,0,w,h,164+len(data))
        data+=cell[:,:,:4].tobytes()+cell[:,:,4].tobytes()
    open(os.path.join(OUT,NAME+'_proof.hds'),'wb').write(head+data)

if STEP=='render':
    for frame in (0,1):
        draw(False,frame)


if STEP in ('pack','render'):
    p=Pack()
    sheet=np.vstack([load(os.path.join(OUT,NAME+'_row%d.png'%f),1.12,1.15,1.35) for f in (0,1)])
    for d in range(16):
        # Preserve the approved registration. A slightly larger tyre or a
        # lower roof edge must not round the entire chassis to a new pixel.
        anchor=((49,48),(50,44),(50,44),(54,45),(49,45),(50,48),(52,47),(51,49),
                (50,54),(47,49),(46,48),(48,48),(50,46),(44,46),(48,44),(49,45))[d]
        for f in range(2):
            # Cycles leaves isolated faint catcher pixels at the sheet corners.
            # Keep an extra two original pixels around the visible shadow.
            cell=sheet[f*CELL[1]*4:(f+1)*CELL[1]*4,d*CELL[0]*4:(d+1)*CELL[0]*4]
            y,x=np.nonzero(cell[:,:,3]>48)
            assert min(x.min(),y.min(),cell.shape[1]-x.max(),cell.shape[0]-y.max())>8
            cell[:y.min()-8]=0
            cell[y.max()+9:]=0
            cell[:,:x.min()-8]=0
            cell[:,x.max()+9:]=0
            source(p.L,d,f)
            p.add(NAME,48,832+4*d,d,f,sheet,d,f,CELL,anchor)
        p.add(NAME,48,704+4*d,d,0,sheet,d,0,CELL,anchor)
    p.save(NAME)
    import bob; bob.restore(NAME)    # the second picture stands higher


def complete_mask():
    # The shared loader tests before the colour transform. Include paint edges
    # that become distinctly blue after the transform, leaving BGRA untouched.
    path=K.R+'bin/HD/'+NAME+'.hds'
    data=bytearray(open(path,'rb').read())
    assert struct.unpack_from('<4sIII',data)==(b'KHDS',1,4,32)
    for i in range(32):
        w,h,at=struct.unpack_from('<2iI',data,44+i*36)
        b,g,r,a=np.frombuffer(data,np.uint8,w*h*4,at).reshape(-1,4).T.astype(float)
        mask=np.frombuffer(data,np.uint8,w*h,at+4*w*h)
        strength=np.clip((b-1.35*r)/np.maximum(b,1)*4,0,1)
        mask[:]=np.maximum(mask,np.rint(255*strength*(b>24)*(b>g)))
    with open(path,'wb') as output:
        output.write(data)

if STEP in ('render','pack','mask'):
    complete_mask()


def check():
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    palette=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,v,s,count=struct.unpack_from('<4sIII',data)
    assert (magic,v,s,count)==(b'KHDS',1,4,32)
    records={}
    for i in range(count):
        row=struct.unpack_from('<4I4iI',data,20+i*36)
        records[row[:4]]=row[4:]
    bg=np.array([207,174,127])
    pairs={}
    team=[]
    anchors={}
    missed=total=0
    for k in range(32):
        d,f=k%16,k//16
        ox,oy,im=source(level,d,f)
        w,h,px,flags,_=level.sprite(im)
        a=np.frombuffer(px,np.uint8).reshape(h,w)
        orig=np.where((a>0)[...,None],palette[a],bg).repeat(4,0).repeat(4,1)
        x,y,W,H,o=records.pop((K.raw_hash(level,im)[2],w,h,flags&1))
        rgba=np.frombuffer(data,np.uint8,W*H*4,o).reshape(H,W,4)
        mask=np.frombuffer(data,np.uint8,W*H,o+W*H*4).reshape(H,W)
        # Both driving poses must place the fixed chassis at the same origin.
        yy,xx=np.nonzero(rgba[:,:,3]>200)
        bounds=np.array([xx.min()+x-4*ox,yy.min()+y-4*oy,xx.max()+x-4*ox,yy.max()+y-4*oy])
        if not f:
            anchors[d]=bounds
        else:
            assert np.max(abs(anchors[d]-bounds))<=3,(d,bounds,anchors[d])
        blue=(rgba[:,:,3]>242)&(rgba[:,:,0]>rgba[:,:,2].astype(float)*1.65)&(rgba[:,:,0]>50)
        missed+=np.count_nonzero(blue&(mask<128))
        total+=blue.sum()
        team.append((mask[rgba[:,:,3]>200]>128).mean())
        rgb=np.minimum(255,rgba[:,:,2::-1]+(255-rgba[:,:,3:])*(bg/255)).astype(np.uint8)
        pairs[k]=[(-4*ox,-4*oy,orig),(x-4*ox,y-4*oy,rgb)]
        if not f:
            ys,xs=np.nonzero(rgba[:,:,3]>200)
            print(d,'offset',round((x+(xs.min()+xs.max()+1)/2)/4-w/2,1),round((y+ys.max()+1)/4-h,1),'size',round(np.ptp(xs)/4,1),round(np.ptp(ys)/4,1))
    assert not records
    print('team',min(team),max(team),'blue outside mask',missed,'of',total)
    rows=[[0,16,8,24],[1,7,9],[15,2,6],[10,14],[3,13],[5,11],[4,12]]
    canvas=np.full((2000,1600,3),bg,np.uint8)
    top=0
    for row in rows:
        cells=[pairs[k] for k in row]
        low=min(y for pair in cells for x,y,img in pair)
        high=max(y+len(img) for pair in cells for x,y,img in pair)
        widths=[max(x+img.shape[1] for x,y,img in pair)-min(x for x,y,img in pair) for pair in cells]
        gap=(1600-2*sum(widths))//(3*len(row))
        print(row,widths,gap,high-low)
        assert gap>=0
        left=gap
        for pair,width in zip(cells,widths):
            for x,y,img in pair:
                x+=left-min(i for i,j,q in pair)
                y+=top+3-low
                canvas[y:y+len(img),x:x+img.shape[1]]=img
                left+=width+gap
            left+=gap
        top+=high-low+6
    path=K.R+'art/prototype/out/'+NAME+'_check.png'
    K.png(path,1600,top,canvas[:top].tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','96',path,'--out',
                    K.R+'art/design/'+NAME+'/check.jpg'],check=True)


if STEP=='check':
    check()

def gallery():
    out = K.R+"art/prototype/out/mute_oil_tanker_"
    sand = (207,174,127)
    def blank(h,w):
        return np.full((h,w,3),sand,np.uint8)
    def jpg(array, name):
        path = out+name+".png"
        K.png(path,array.shape[1],len(array),array.tobytes())
        subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                        "--out",DESIGN+name+".jpg"],check=True)
    def read(path):
        bmp = out+"temp.bmp"
        subprocess.run(["sips","-s","format","bmp",path,"--out",bmp],check=True,stdout=subprocess.DEVNULL)
        b = open(bmp,"rb").read()
        w,h = struct.unpack_from("<ii",b,18)
        a = np.frombuffer(b,np.uint8,abs(w*h)*3,54).reshape(abs(h),w,3)[:,:,::-1]
        return a if h<0 else a[::-1]
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    def packrow(path):
        data = open(path,"rb").read()
        cells = []
        ratios = []
        for i in range(16):
            x,y,w,h,at = struct.unpack_from("<4iI",data,36+i*72)
            p = np.frombuffer(data,np.uint8,w*h*5,at)
            rgba = p[:w*h*4].reshape(h,w,4)
            ratios.append((p[w*h*4:].reshape(h,w)[rgba[:,:,3]>242]>128).mean())
            rgb = rgba[:,:,2::-1]+(1-rgba[:,:,3:4]/255)*sand
            tile = blank(320,384)
            x += 176-origins[i][0]*4
            y += 152-origins[i][1]*4
            tile[y:y+h,x:x+w] = rgb.clip(0,255)
            cells.append(tile)
        print(path,"mask",np.mean(ratios))
        return cells
    l = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    origins,original = [],[]
    for d in range(16):
        f = l.u(l.u(l.tab("MOBD")[48]+704+4*d)+4)
        x,y,_,im = struct.unpack_from("<iiII",l.d,f)
        origins.append((x,y))
        a,b,raw,*_ = l.sprite(im)
        src = np.frombuffer(raw,np.uint8).reshape(b,a)
        tile = blank(80,96)
        tile[38-y:38-y+b,44-x:44-x+a] = np.where(src[...,None]>0,pal[src],sand)
        original.append(tile.repeat(4,0).repeat(4,1))
    old,new = packrow(out+"pass1.hds"),packrow(K.R+"bin/HD/mute_oil_tanker.hds")
    goal = read(DESIGN+"gameview.png")
    result = blank(1760,3072)
    result[:1024,:1536] = goal
    for j,d in enumerate((6,12,14,8)):
        x,y = 1536+j%2*768,j//2*640
        result[y:y+640,x:x+768] = new[d].repeat(2,0).repeat(2,1)

    for j,row in enumerate((original,old,new)):
        result[1280+j*160:1440+j*160,768:2304] = np.hstack([half(row[d]) for d in range(0,16,2)])
    jpg(result,'wasteland')
    comparison=blank(1600,3200)
    for j,name in enumerate(('pass1','check')):
        page=read(DESIGN+name+'.jpg')
        comparison[:len(page),j*1600:j*1600+1600]=page
    jpg(half(comparison),'revision')

if STEP=='gallery':
    gallery()
