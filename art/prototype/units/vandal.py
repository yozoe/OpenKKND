"""Vandal. Run reference/check with Blender's Python, preview/full/pack via queue."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DIR = K.R + 'art/design/vandal/'
TABLES = {'idle': (1344, 1), 'aim': (1408, 4), 'run': (1472, 6)}
STEP = sys.argv[-1]


def reference():
    L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1])
    canvas = np.full((8*36, 8*36, 3), 158, np.uint8)
    for i, (t, f) in enumerate([(1344,0),(1408,0),(1408,1),(1472,0)]):
        keys = []
        for d in range(16):
            a = L.u(L.tab('MOBD')[81]+t+4*d)
            fr = L.u(a+4+4*f)
            ox, oy = struct.unpack_from('<ii', L.d, fr)
            w,h,p,m,q = L.sprite(L.u(fr+12))
            keys.append((q,m&1))
            y,x = (2*i+d//8)*36+26-oy,d%8*36+18-ox
            pix = np.frombuffer(p,np.uint8).reshape(h,w)
            canvas[y:y+h,x:x+w][pix>0] = pal[pix[pix>0]]
        print(t,f,[keys.index(k) for k in keys])
    K.png(DIR+'original.png',1152,1152,canvas.repeat(4,0).repeat(4,1).tobytes())

if STEP not in ('reference','check'):
    from common import *
    from soldier import Part, pose, ik
    from rifleman import grid_faces, coloured_mesh, cloth_material
    V = Vector

from math import sin, cos, tau

SKIN = (.191,.132,.096)
HAND = (.172,.119,.088)
PANTS = (.063,.098,.162)
BLUE = (.032,.057,.124)
SACK = (.102,.088,.071)
PATCH = (.171,.145,.113)
HAIR = (.147,.134,.111)
BAND = (.043,.039,.036)
HIDE = (.096,.065,.045)
IRON = (.128,.119,.108)
GUN = (.055,.053,.051)
BLADE = (.131,.13,.124)
EDGE = (.176,.171,.16)
RUST = (.112,.071,.047)
ART = None


def rot(axis,angle):
    return Matrix.Rotation(angle,3,axis)


def model(kind,f,heading,at):
    global ART
    if ART is None:
        im = bpy.data.images.load(DIR+'turnaround.png')
        w,h = im.size
        ART = np.empty((h,w,4),np.float32)
        im.pixels.foreach_get(ART.ravel())
        ART = ART[::-1]

    p = pose(kind,f/6)
    run,aim = kind=='run',kind=='aim'
    swing = cos(tau*f/6) if run else 0
    pel = p['pel']-V((0,0,.035))
    if run:
        pel.z = [.81,.825,.82,.845,.83,.82][f]
    C = rot('Z',.38 if aim else .24*swing) @ rot('X',p['lean']+.105)
    def chest(x,y,z):
        return pel+C@V((x,y,z))

    parts = {}
    def part(c,name='Body'):
        return parts.setdefault((name,c),Part())

    def profile(c,a,R,rings,name='Body',n=16):
        obj = part(c,name)
        k = len(obj.v)
        for z,x,y in rings:
            for i in range(n):
                q = i*tau/n
                obj.v.append(a+R@V((x*cos(q),y*sin(q),z)))
        obj.f.extend(tuple(k+i for i in face) for face in grid_faces(len(rings),n))

    def rod(c,a,b,r,end=None,name='Body'):
        e = r if end is None else end
        profile(c,a,(b-a).to_track_quat('Z','Y').to_matrix(),
                [(0,r,r),((b-a).length,e,e)],name,9)

    def chain(c,pts,r,name='Body'):
        for a,b in zip(pts,pts[1:]):
            rod(c,a,b,r,name=name)
            part(c,name).ball(b,r)

    cloth,colors = Part(),[]
    def fabric(a,R,rings,style,s=0,n=32):
        # Sample the front and rear panels in their flat, unposed coordinates.
        start = len(cloth.v)
        for t,rx,ry in rings:
            for i in range(n):
                q = tau*i/n
                x,y = cos(q),sin(q)
                fold = sin(7*q+5*t)+.45*sin(12*q-18*t)
                z = t
                if style=='vest':
                    u = 291+86*x if y<0 else 1245-86*x
                    v = 409-484*t
                    c = SACK
                    if y<0 and abs(x)<.22:
                        c = BLUE
                elif style=='sleeve':
                    u,v = 291+s*(111+27*x),204+t*284
                    c = BLUE
                    z += (.012*sin(5*q)+.018*x)*max(0,t/.18)
                else:
                    below = style=='calf'
                    a0 = t+(.46 if below else 0)
                    u = 291+s*(60+48*a0)+44*x if y>0 else 1245-s*(60+48*a0)-44*x
                    v = 435+520*a0
                    c = PANTS
                    z += .018*sin(3*q+10*t)
                    if a0>.806+.036*fold:
                        c = (.11,.084,.061)
                    if abs(x)>.99:
                        c = tuple(v*.49 for v in c)
                r,g,b = ART[int(v),int(u),:3]
                gain = min(1.66,max(.36,(float(b)/.355)**2)) if b>1.1*r else min(1.38,max(.47,float(g)/.32))
                gain *= 1+.21*fold
                if c==SACK:
                    gain = .59+.41*gain
                cloth.v.append(a+R@V((rx*x*(1+.06*fold),ry*y*(1+.06*fold),z)))
                colors.append(tuple(k*gain for k in c))
        cloth.f.extend(tuple(start+j for j in face) for face in grid_faces(len(rings),n))

    part(PANTS).ball(pel,(.194,.141,.136),C)
    fabric(pel,C,[(z,.177+.04*sin(z*3),.149+.019*sin(6*z))
                  for z in np.linspace(.02,.47,16)]+[(.51,.18,.127),(.536,.093,.09)],'vest')
    profile(HIDE,pel,C,[(.018,.206,.174),(.08,.202,.172)])
    part(IRON).box(chest(0,-.174,.052),(.044,.014,.035),C)
    part(HIDE).box(chest(0,-.19,.052),(.03,.006,.021),C)
    # Tilt each repair along the local seam.
    for x,y,z,c in [(.114,-.15,.212,(.161,.127,.094)),(.063,.159,.134,(.163,.139,.108)),
                    (-.124,.137,.306,(.076,.053,.038))]:
        part(c).box(chest(x,y,z),(.063,.012,.054),C@rot('Z',-x*y*28)@rot('Y',.17))

    part(SKIN).ball(chest(0,0,.53),(.074,.08,.118),C)
    for j in range(3):
        pts = [chest(.148*cos(q),.17*sin(q)-.035,.469+j*.034-.108*max(0,-sin(q))**3+.017*sin(3*q+j))
               for q in np.linspace(0,tau,21)]
        chain((.181+.023*j,.148+.022*j,.112+.017*j),pts,.029)
    rod(PATCH,chest(0,-.187,.364),chest(-.018,-.195,.217),.012,.02)
    H = rot('Z',.06*swing)@rot('X',-.41 if not run else -.22)@rot('Y',-.085)
    head = chest(0,-.078,.66)
    def face(x,y,z):
        return head+H@V((x,y,z))
    profile(SKIN,head,H,[(-.126,.061,.092),(-.069,.086,.115),(.01,.102,.125),(.104,.084,.094)])
    part(SKIN).ball(face(0,-.122,-.026),(.023,.031,.035),H)
    rod(HIDE,face(-.046,-.11,-.083),face(.045,-.11,-.074),.008)
    for s in (-1,1):
        z = -.012 if s<0 else .005
        part(HIDE if s<0 else BAND).ball(face(s*.042,-.115,z),(.032,.017,.009 if s<0 else .015),H)
        rod(SKIN,face(s*.013,-.122,z+.016),face(s*.073,-.099,z+.024),.021,.016)
    stubble = (.057,.042,.03)
    part(stubble).ball(face(0,-.084,-.101),(.067,.034,.039),H)
    rod(SKIN,face(0,-.13,-.008),face(0,-.157,-.05),.015,.024)
    for side in (-1,1):
        part(HAND).ball(face(.105*side,-.009,-.029),(.022,.026,.041),H)
    # The strip ends at the temples, tucked beneath the foremost locks.
    band = (.033,.037,.045)
    chain(band,[face(.099*sin(q),-.117*cos(q),.037+.008*sin(q))
                for q in np.linspace(-1.21,1.21,15)],.021,'Headband')
    part(HAND).ball(face(0,.006,.067),(.095,.108,.066),H)
    # Eight locks on either side of an off-centre part. Sweep a taper along
    # each bent centreline, leaving the ear exposed between locks 1 and 2.
    for side in (-1,1):
        for j,q in enumerate((-.84,-.49,.17,.42,.67,.94,1.21,1.45)):
            phase = j*4.3+side
            x,y = side*cos(q),sin(q)
            u = -.092+.026*j
            tint = tuple(k*(.92+.23*sin(phase)) for k in HAIR)
            points = [
                (face(-.009+side*.012,u,.137-3.7*u*u),.008),
                (face(.065*x,.086*y,.128-.019*abs(y)),.018),
                (face(.105*x,.121*y,.064+.009*sin(phase)),.019),
                (face(.125*x,.14*y+.006,.007),.014),
                (face(.139*x+.014*sin(phase),.157*y+.024,-.061),.018),
                (chest(.166*x,.214*y-.023,.609+.016*cos(phase)),.016),
                (chest(.185*x+.016*cos(phase),.223*y-.023,.536+.021*cos(phase)),.013),
                (chest(.191*x+.027*sin(phase),.239*y-.028,.435+.079*sin(phase)),.003)]
            obj = part(tint,'Hair')
            start = len(obj.v)
            tangent = H@V((-side*sin(q),cos(q),0))
            for i,(centre,r) in enumerate(points):
                axis = (points[min(i+1,len(points)-1)][0]-points[max(i-1,0)][0]).normalized()
                normal = axis.cross(tangent).normalized()
                across = normal.cross(axis)
                for angle in np.arange(8)*tau/8:
                    obj.v.append(centre+r*(across*cos(angle)+normal*sin(angle)))
            obj.f.extend(tuple(start+k for k in f) for f in grid_faces(len(points),8))

    # Two tied tins and a copper loop at the left hip.
    for x in (.177,.276):
        a = chest(x,-.184,.024)
        profile(IRON,a,C,[(-.093,.05,.053),(.068,.05,.053)],'Tins')
        for z in (-.08,.054,.003,.022):
            profile(PATCH if z<0 or z>.04 else HIDE,a,C,[(z,.056,.057),(z+.014,.056,.057)],'Tins')
    chain((.179,.07,.029),[chest(.214+.05*cos(q),-.184,.086+.073*sin(q))
                           for q in np.linspace(0,3.14,9)],.011,'Wire')
    for i,s in enumerate((-1,1)):
        hip = pel+V((s*.097,0,0))
        ankle = p['feet'][i].copy()
        if run:
            ankle.y,ankle.z = [(-.426,.085),(-.035,.085),(.37,.145),
                               (.61,.48),(.265,.435),(-.27,.265)][(f+3*i)%6]
        knee,ankle = ik(hip,ankle,.458,.458,V((s*.7,-1,.05)))
        for a,b,style in [(hip,knee,'thigh'),(knee,ankle,'calf')]:
            # Rotate from -Z to prevent twisting at a straight knee.
            R = V((0,0,-1)).rotation_difference(b-a).to_matrix()@rot('X',math.pi)
            rings = []
            for j in range(22):
                t = -.036+j*.0225
                r = (.109+.012*cos(t*7) if style=='thigh' else .108+.009*sin(10*t))
                r += .009*sin(59*t)+.005*sin(95*t)
                if style=='calf' and j>=19:
                    r -= .006*(j-18)
                rings.append((t,r,r*1.06))
            fabric(a,R,rings,style,s)
        part(PANTS).ball(knee,.093)
        F = rot('X',-p['pitch'][i])@rot('Z',s*.12)
        def foot(x,y,z):
            return ankle+F@V((x,y,z))
        part(HAND).ball(foot(0,-.045,-.034),(.062,.13,.053),F)
        for j in range(5):
            part(HAND).ball(foot(s*(.022*j-.043),-.166+.006*j,-.059),(.016,.036,.024),F)
        # Six sacking panels follow the thigh, flaring beyond its surface.
        for j in range(3):
            q = ( -.98,.05,1.13 )[j]
            length = ((.123,.307,.177),(.211,.106,.285))[i][j]
            def tail(t,u):
                angle = q+u*.57+.13*t
                offset = V((s*.147*cos(angle),.174*sin(angle),0))
                a = chest(.198*s*cos(angle*.88),.166*sin(angle),.036)
                b = hip.lerp(knee,length/.458*(1-.21*abs(u)+.09*u+.076*sin(8*u+j)))+offset
                return a.lerp(b,t)+offset*(.18*sin(t*math.pi))
            for k,col in enumerate((SACK,(.073,.057,.041),HIDE)):
                a,b = [0,.69,.87,1][k:k+2]
                for l in range(6):
                    u,v = l/3-1,(l+1)/3-1
                    obj = part(col)
                    start = len(obj.v)
                    for y in (a,b):
                        for x in (u,v):
                            obj.v.append(tail(y,x))
                    obj.f.append(tuple(start+j for j in (0,1,3,2)))

        sh = chest(s*.207,-.022,.452-.032*s)
        if s<0:
            if aim:
                angle = [.035,1.51,1.19,.525][f]
                vec = V((0,-cos(angle),sin(angle)))
                hand = sh+V((.01,[-.665,-.284,-.39,-.58][f],[.114,.544,.46,.315][f]))
            elif run:
                hand = sh+V((-.109,-.22-.388*swing,-.345+.162*swing))
                vec = V((-.31,-swing,-.65)).normalized()
            else:
                hand = sh+V((-.176,-.165,.02))
                vec = V((-.085,-.12,1)).normalized()
        else:
            if run:
                hand = sh+V((.157,-.033+.421*swing,-.421+.143*swing))
                vec = V((.37,swing*1.2-.45,-.14-.83*swing)).normalized()
            else:
                hand = sh+V((.191,-.05 if not aim else .158,-.648))
                vec = V((.49,-.82,-.36)).normalized()
        el,hand = ik(sh,hand,.345+.021*s,.38+.027*s,V((s*.56,.42,-1)))
        mult = 1+.098*s
        rod(SKIN,sh,el,.067*mult,.044*mult)
        part(SKIN).ball(el,.046*mult)
        part(BLUE).ball(sh,.094)
        R = (el-sh).to_track_quat('Z','Y').to_matrix()
        fabric(sh,R,[(t,r,r) for t,r in [(0,.091),(.046,.098),(.107,.09),(.15,.087),(.18,.094)]],'sleeve',s)
        fore = el.lerp(hand,.29)
        rod(SKIN,el,fore,.043*mult,.059*mult)
        rod(HAND,fore,hand,.059*mult,.032)
        rod(PATCH,fore+V((s*.051,0,0)),fore.lerp(hand,.35)+V((s*.041,-.015,0)),.007,.003)
        G = vec.to_track_quat('Z','X').to_matrix()
        if s<0:
            G = rot('X',math.atan2(-vec.y,vec.z)) if not run else rot('X',math.atan2(-vec.y,vec.z))@rot('Y',math.asin(vec.x))
        def grip(x,y,z):
            return hand+G@V((x,y,z))
        part(HAND).ball(hand,(.061,.062,.072),G)
        for j in range(4):
            part(SKIN).ball(grip(s*.039,-.02,.043-j*.028),(.026,.041,.016),G)
        rod(HAND,grip(-s*.042,-.04,-.021),grip(-s*.009,-.037,.056),.022)
        if s<0:
            part(HIDE,'Revolver').box(hand,(.027,.074,.035),G)
            part(GUN,'Revolver').box(grip(0,.078,.078),(.034,.041,.1),G)
            for c,z,t,r in [(GUN,.055,.151,.054),(GUN,.144,.364,.031),
                            (IRON,.145,.165,.039),(IRON,.338,.358,.035),(BAND,.364,.366,.022)]:
                rod(c,grip(0,.078,z),grip(0,.078,t),r,name='Revolver')
            part(GUN,'Revolver').box(grip(0,.118,.333),(.012,.017,.022),G)
        else:
            rod(HIDE,grip(0,0,-.145),grip(0,0,.13),.033,name='Machete')
            rod(IRON,grip(0,0,.092),grip(0,0,.123),.062,name='Machete')
            # Broad bevel with a chipped cutting edge.
            G = vec.to_track_quat('Z','Y').to_matrix()@rot('Z',-.79)
            obj = part(BLADE,'Machete')
            for j in range(25):
                z = .113+.022*j
                w = .069*min(1,(24-j)/5)
                edge = w*(.63 if j in (6,10,17,19) else 1)
                for x,y in [(-.018,-w),(.018,-w),(.019,.46*w),(0,edge),(-.019,.46*w)]:
                    obj.v.append(grip(x,y+.069-w,z))
            for poly in grid_faces(25,5):
                row = min(poly)//5
                facet = poly[0]%5
                if (row,facet) in ((1,1),(2,1),(3,1),(7,0),(8,0),(9,0),(10,0),(16,4),(17,4),(18,4),(19,0)):
                    finish = RUST
                elif facet in (2,3):
                    finish = EDGE
                else:
                    finish = BLADE
                if finish != BLADE:
                    spot = part(finish,'Machete')
                    k = len(spot.v)
                    spot.v.extend(obj.v[i] for i in poly)
                    spot.f.append(tuple(range(k,k+len(poly))))
                else:
                    obj.f.append(poly)

    W = Matrix.Translation(at)@Matrix.Rotation(heading,4,'Z')@Matrix.Scale(METER,4)@Matrix.Diagonal((.91,.88,.91,1))
    mat = cloth_material('Worn twill',.91)
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12
    bs = mat.node_tree.nodes['Principled BSDF']
    color = next(n for n in mat.node_tree.nodes if n.type=='ATTRIBUTE')
    mat.node_tree.links.new(color.outputs['Color'],bs.inputs['Emission Color'])
    # Diffuse bounce on the sackcloth, leaving deep folds in the blue.
    separate = mat.node_tree.nodes.new('ShaderNodeSeparateXYZ')
    mat.node_tree.links.new(color.outputs['Color'],separate.inputs[0])
    gain = mat.node_tree.nodes.new('ShaderNodeMath')
    gain.operation = 'MULTIPLY_ADD'
    mat.node_tree.links.new(separate.outputs[0],gain.inputs[0])
    gain.inputs[1].default_value = 4.05
    gain.inputs[2].default_value = .355
    mat.node_tree.links.new(gain.outputs[0],bs.inputs['Emission Strength'])
    coloured_mesh('Cloth',cloth.v,cloth.f,np.array(colors),mat,W)
    for (group,c),obj in parts.items():
        mat = material('Vandal'+str(c),c,.88,var=.25,scale=9,bump=.09)
        nt = mat.node_tree
        bs = nt.nodes['Principled BSDF']
        bs.inputs['Specular IOR Level'].default_value = .14
        bs.inputs['Emission Color'].default_value = (*c,1)
        bs.inputs['Emission Strength'].default_value = (
            1.06 if group=='Hair' else .91 if c in (HAND,IRON,SACK,PATCH)
            else .76 if c==SKIN
            else .79 if c==BLADE else .52 if c in (BLUE,PANTS) else .32)
        nt.nodes['Gamma'].inputs['Gamma'].default_value = .82
        noise = next(n for n in nt.nodes if n.type=='TEX_NOISE')
        if not noise.inputs[0].is_linked:
            coord = nt.nodes.new('ShaderNodeAttribute')
            coord.attribute_name = 'rest'
            nt.links.new(coord.outputs['Vector'],noise.inputs[0])
        ob = mesh_object(group,obj.v,obj.f,mat,group not in ('Machete','Revolver'))
        ob.matrix_world = W
        attr = ob.data.attributes.new('rest','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',REST.setdefault((group,c),np.array(obj.v,np.float32).ravel()))


REST = {}
CW, CH, AX, AY = 60,60,26,31
ROWS = [(k,f) for k,(_,n) in TABLES.items() for f in range(n)]


def draw(preview):
    sc = reset()
    short_shadows()
    rows = [ROWS[i] for i in (0,1,2,5,8)] if preview else ROWS
    dirs = [0,2,3,4] if preview else range(8)
    for y,(kind,f) in enumerate(rows):
        for x,d in enumerate(dirs):
            model(kind,f,math.pi-d*math.pi/4,ground(x*CW+AX,y*CH+AY+(1.5 if kind=='run' else 3)))
    w,h = CW*len(dirs),CH*len(rows)
    mesh_object('ground',[(-20,-100,0),(100,-100,0),(100,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w,h,4)
    name = 'vandal_preview.png' if preview else 'vandal_full.png'
    render(sc,name,7 if preview else 15,transparent=True)
    if preview:
        from hdpack import load
        sheet = load(OUT+'/'+name)
        rgb = sheet[...,2::-1]
        solid = sheet[...,3]>242
        light = rgb[solid] @ np.array([.299,.587,.114])/255
        print('tone',light.mean(),(light>.75).mean(),'blue',rgb[solid & (sheet[...,4]>128)].mean(0))
        board = np.minimum(255,rgb+(1-sheet[...,3:4]/255)*[195,160,112]).astype(np.uint8)
        tiles = np.vstack([np.hstack([board[240*y+16:240*y+160,240*x+32:240*x+176]
                                       for x in range(4)]) for y in range(len(rows))])
        K.png(OUT+'/vandal_test.png',576,len(tiles),tiles.tobytes())
        K.png(OUT+'/vandal_close.png',2304,576,tiles[:144].repeat(4,0).repeat(4,1).tobytes())




def pack():
    from hdpack import Pack, load
    p = Pack()
    sheet = load(OUT+'/vandal_full.png')
    px = sheet[sheet[...,3]>242][:,2::-1]/255
    lum = px @ np.array([.299,.587,.114])
    print('light',lum.mean(),(lum>.75).mean())
    for row,(kind,f) in enumerate(ROWS):
        for d in (0,2,4,6,1,3,5,7):
            p.add(kind,81,TABLES[kind][0]+8*d,d,f,sheet,d,row,(CW,CH),(AX,AY))
    p.save('vandal')


def review(data,keys,origins):
    import subprocess
    out = K.R+"art/prototype/out/vandal_"
    base = K.R+"art/design/vandal/"
    sand = [195,160,112]

    def tile(blob,j):
        key = keys[j]
        ox,oy = origins[key]
        record = struct.unpack_from("<4I4iI",blob,20+j*36)
        assert key==record[:4]
        x,y,w,h,pos = record[4:]
        pixels = np.frombuffer(blob,np.uint8,4*w*h,pos).reshape(h,w,4)
        buf = np.full((240,240,3),sand,np.uint8)
        x,y = 104+x-4*ox,124+y-4*oy
        dst = buf[y:y+h,x:x+w]
        dst[:] = np.minimum(255,pixels[...,2::-1]+dst*(1-pixels[...,3:]/255))
        # Keep the same crop throughout each animation.
        left = 24
        top = 8
        return buf[top:top+176,left:left+160]

    tiles = [tile(data,i) for i in range(len(keys))]
    for i in range(0,len(keys),12):
        strip = np.vstack([np.hstack(tiles[j:j+4]) for j in range(i,i+12,4)])
        K.png(out+"detail%d.png"%(i//12),2560,2112,strip.repeat(4,0).repeat(4,1).tobytes())
    old = out+"first.hds"
    if not os.path.exists(old):
        return
    previous = open(old,"rb").read()
    bmp = out+"goal.bmp"
    subprocess.run(["sips","-s","format","bmp",base+"gameview.png","--out",bmp],check=True)
    b = open(bmp,"rb").read()
    offset = struct.unpack_from("<I",b,10)[0]
    w,h,_,bits = struct.unpack_from("<iiHH",b,18)
    goal = np.frombuffer(b,np.uint8,w*abs(h)*(bits//8),offset).reshape(abs(h),w,-1)[:,:,2::-1]
    if h>0:
        goal = goal[::-1]
    board = np.full((1584,w+1280,3),sand,np.uint8)
    board[192:1216,:w] = goal
    for k,j in enumerate((2,0,1,46)):
        x,y = w+k%2*640,k//2*704
        board[y:y+704,x:x+640] = tiles[j].repeat(4,0).repeat(4,1)
        x = (2*k+1)*board.shape[1]//8-160
        board[1408:,x:x+160] = tile(previous,j)
        board[1408:,x+160:x+320] = tiles[j]
    K.png(out+"board.png",board.shape[1],1584,board.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",
                    out+"board.png","--out",base+"wasteland.jpg"],check=True)


def check():
    import subprocess
    L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    data = open(K.R+'bin/HD/vandal.hds','rb').read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    entries = {}
    for i in range(count):
        entry = struct.unpack_from('<4I4iI',data,20+36*i)
        entries[entry[:4]] = entry[4:]
    fractions = []
    for x,y,w,h,o in entries.values():
        pixels = np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w)
        solid = pixels[...,3]>242
        fractions.append(np.mean(mask[solid]>128))
        assert o+w*h*5<=len(data) and fractions[-1]>.08
    print('Team mask min/mean/max',np.round([min(fractions),np.mean(fractions),max(fractions)],3))
    origins = {}
    used = set()
    def lookup(kind,d,f):
        t,n = TABLES[kind]
        a = L.u(L.tab('MOBD')[81]+t+d*4)
        assert a+4*n in L.ptr and a+4*n+4 not in L.ptr
        fr = L.u(a+4+f*4)
        ox,oy = struct.unpack_from('<ii',L.d,fr)
        image = L.u(fr+12)
        w,h,v = K.raw_hash(L,image)
        key = (v,w,h,L.u(image+4)&1)
        origins[key] = ox,oy
        used.add(key)
        return ox,oy,image,entries[key]
    for kind,f in ROWS:
        for d in range(16):
            lookup(kind,d,f)
    assert len(used)==count
    print('Verified',len(ROWS)*16,'slots,',count,'keys')
    review(data,list(entries),origins)
    # Seven pairs per row. First 48 pairs include all 16 lookup directions.
    chart = np.full((10*160,1600,3),[202,170,121],np.uint8)
    def pair(row,col,kind,d,f):
        ox,oy,image,(x,y,w,h,o) = lookup(kind,d,f)
        u = row*160+(85 if row==9 else 92)-oy*4
        # Centre each pair including its directional shadow.
        spacing = min(102,222-x-w)
        origin = col*228+max(ox*4+2, min(48,226-spacing-x-w+ox*4))
        v = origin-ox*4
        ow,oh,px,_,_ = L.sprite(image)
        ids = np.frombuffer(px,np.uint8).reshape(oh,ow).repeat(4,0).repeat(4,1)
        chart[u:u+oh*4,v:v+ow*4][ids!=0] = pal[ids[ids!=0]]
        rgba = np.frombuffer(data,np.uint8,4*w*h,o).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,o+4*w*h).reshape(h,w)
        assert ((mask>128)&(rgba[:,:,3]>128)).sum()>40
        u,v = u+y,v+spacing+x
        assert 0<=u and u+h<=len(chart) and 0<=v and v+w<=1600,(kind,d,f,u,v,w,h)
        bg = chart[u:u+h,v:v+w]
        bg[:] = np.minimum(255,rgba[:,:,2::-1]+bg*(1-rgba[:,:,3:]/255))
    for i,kind in enumerate(TABLES):
        for d in range(16):
            pair((i*16+d)//7,(i*16+d)%7,kind,d,0)
    for i,(kind,f) in enumerate(ROWS):
        for j,d in enumerate((4,10)):
            k = i*2+j
            pair((48+k)//7,(48+k)%7,kind,d,f)
    tmp = K.R+'art/prototype/out/vandal_check.png'
    K.png(tmp,1600,len(chart),chart.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',tmp,'--out',DIR+'check.jpg'],check=True)


if __name__ == '__main__':
    if STEP == 'reference':
        reference()
    if STEP in ('preview','full','finish'):
        draw(STEP=='preview')
    if STEP in ('pack','finish'):
        pack()
    if STEP == 'check':
        check()
