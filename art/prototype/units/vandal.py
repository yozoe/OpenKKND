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


if STEP == 'reference':
    reference()
    sys.exit()

if STEP != 'check':
    from common import *
    from soldier import Part, pose, ik
    from rifleman import grid_faces

SKIN = (.165,.201,.115)
BLUE = (.062,.292,.78)
BONE = (.209,.183,.135)
IRON = (.186,.18,.172)
RUST = (.28,.102,.036)
BELT = (.185,.098,.058)
GUN = (.056,.052,.05)
EDGE = (.267,.252,.23)
HAIR = (.232,.222,.202)
EAR = (.323,.163,.108)
FUR = (.275,.158,.067)
BLACK = (.007,.005,.004)


def model(kind, f, heading, at):
    V = Vector
    Z = V((0,0,1))
    rot = lambda a, axis: Matrix.Rotation(a,3,axis)
    pieces = {}
    def part(color):
        return pieces.setdefault(color, Part())

    def ball(c, p, r, R=None):
        part(c).ball(p,r,R)

    def tube(c, a, b, profile, n=14, torn=False):
        # Profile radii measured perpendicular to each posed bone.
        obj = part(c)
        k = len(obj.v)
        R = Z.rotation_difference(b-a).to_matrix()
        for j,(t,r) in enumerate(profile):
            x,y = r if isinstance(r,tuple) else (r,r)
            for i in range(n):
                u = math.tau*i/n
                z = .023*math.cos(5*u) if torn and j == len(profile)-1 else 0
                obj.v.append(a.lerp(b,t)+R@V((x*math.cos(u),y*math.sin(u),z)))
        obj.f.extend(tuple(k+i for i in q) for q in grid_faces(len(profile),n))

    def rod(c,a,b,r,end=None):
        tube(c,a,b,[(0,r),(1,r if end is None else end)])

    run = kind == 'run'
    aim = kind == 'aim'
    p = pose(kind,f/6)
    swing = math.cos(f*math.pi/3) if run else 0
    pel = p['pel'].copy()
    pel.z -= .035
    if run:
        pel.z = [.81,.825,.82,.845,.83,.82][f]
    C = rot(-.38 if aim else -.24*swing,'Z') @ rot(p['lean'],'X')
    def chest(x,y,z):
        return pel+C@V((x,y,z))

    # The side drawing puts the skull almost a head length ahead of
    # the breastplate. Fold the upper spine over the narrow waist.
    ball(BLUE,pel,(.165,.13,.136))
    tube(BELT,pel,chest(0,0,1),[(-.045,(.19,.15)),(.16,(.136,.12)),(.36,(.14,.13))])
    tube(GUN,pel,chest(0,0,1),[(.07,(.178,.15)),(.13,(.173,.15))])
    part(EDGE).box(chest(0,-.15,.10),(.042,.015,.03),C)
    ball(IRON,chest(0,.032,.421),(.183,.186,.236),C)
    for j in range(3):
        z = .114+.112*j
        w = .156+.012*j
        tube(IRON if j!=1 else (.16,.153,.145),chest(0,0,z),chest(0,0,z+.174),
             [(0,(w+.015,w)),(.14,(w+.01,w)),(1,(w,w-.014))],20)
    for sign in (-1,1):
        for j in range(13):
            t = j/12
            a = chest(.136-.278*t,sign*(.105+.101*math.sin(math.pi*t))+.032*t,.12+.44*t)
            part(BELT).box(a,(.026,.016,.032),C@rot(-.56,'Y'))
            if j in (4,7,10):
                b = a+C@V((0,sign*.02,0))
                rod(BONE,b,b+C@V((-.027,sign*.022,-.049)),.017,.004)
    bag = chest(-.165,-.078,.046)
    ball(BELT,bag,(.074,.083,.095),C)
    for j in range(9):
        a = bag+C@V((.065*math.cos(j*2.4),.071*math.sin(j*2.4),.046))
        rod(FUR,a,a+C@V((-.014,0,-.103-.025*math.sin(j))),.033,.003)

    hd = chest(0,-.262,.581)
    rod(SKIN,chest(0,0,.49),hd,.13,.091)
    H = rot(-.095 if run else -.16,'X')@rot(.105,'Y')
    def head(x,y,z):
        return hd+H@V((x,y,z))
    ball(SKIN,hd,(.143,.153,.158),H)
    ball(SKIN,head(0,-.083,-.09),(.087,.083,.092),H)
    ball(GUN,head(0,-.16,-.097),(.061,.013,.013),H)
    rod(SKIN,head(0,-.13,.012),head(.016,-.211,-.079),.035,.018)
    for sign in (-1,1):
        x = sign*.061
        ball(GUN,head(x,-.137,-.024),(.053,.025,.031),H)
        if sign>0:
            ball((.63,.35,.054),head(x,-.16,-.024),.014)
        else:
            rod(EAR,head(-.1,-.119,.073),head(-.044,-.163,-.075),.016,.008)
        rod(SKIN,head(sign*.013,-.154,.001),head(sign*.107,-.106,.04),.032,.02)
        # Flared pinnae with a recessed russet fold and pale outer rim.
        a,b = head(sign*.093,0,-.05),head(sign*.303,.043,.101)
        tube(SKIN,a,b,[(0,.048),(.36,.084),(.68,.061),(1,.006)])
        tube(EAR,a+H@V((0,-.048,0)),b+H@V((0,-.012,-.01)),
             [(0,.024),(.36,.051),(.68,.034),(1,.002)])
        rod(SKIN,head(sign*.13,-.045,.044),b,.026,.007)
    ball(HAIR,head(0,.065,.063),(.145,.14,.116),H)
    for j in range(17):
        t = (j-8)/8
        a = head(.119*t,.009+.039*math.sin(7*j),.108-.084*t*t)
        b = head(.18*t,.229+.05*math.sin(3*j),.201-.123*t*t+.032*math.cos(5*j))
        tube(HAIR if j%3 else BONE,a,b,[(0,.034),(.45,.042),(.81,.019),(1,.001)],8)

    for i,s in enumerate([-1,1]):
        hip = pel+V((s*.093,0,0))
        ankle = p['feet'][i].copy()
        if run:
            # Contact, passing, push-off, kick, recovery, reach.
            j = (f+3*i)%6
            ankle.y,ankle.z = [(-.426,.085),(-.035,.085),(.37,.145),
                               (.61,.48),(.265,.435),(-.27,.265)][j]
        knee,ankle = ik(hip,ankle,.458,.458,V((s*.70,-1,.05)))
        tube(BLUE,hip,knee,[(-.13,.078),(.19,.108),(.55,.095),(.8,.082),(.96,.091),(1.1,.069)])
        ball(BLUE,knee,.084)
        tube(SKIN,knee,ankle,[(0,.062),(.29,.065),(.46,.056),(.83,.033),(1,.047)])
        tube(BLUE,knee,ankle,[(-.06,.082),(.04,.091),(.08,.081),(.23,.088)],torn=True)
        tube(BELT,knee,ankle,[(.76,.046),(.82,.041),(.89,.048),(.94,.044)])
        R = rot(-p['pitch'][i],'X')@rot(s*.12,'Z')
        foot = lambda x,y,z: ankle+R@V((x,y,z))
        ball(SKIN,foot(0,-.048,-.034),(.062,.125,.057),R)
        for k in range(5):
            ball(SKIN,foot(s*(.023*k-.045),-.158+.006*k,-.061),(.017,.041,.025),R)

            rod(BONE,foot(s*(.023*k-.045),-.174+.006*k,-.06),
                foot(s*(.023*k-.045),-.212+.006*k,-.079),.012,.002)

        sh = chest(.197*s,-.049,.456+.036*s)
        ball(BLUE,sh,(.091,.095,.092),C)
        if s == 1:
            if aim:
                angle = [.035,1.51,1.19,.525][f]
                vec = V((0,-math.cos(angle),math.sin(angle)))
                hand = sh+V((-.010,[-.665,-.284,-.39,-.58][f],[.114,.544,.46,.315][f]))
            elif run:
                hand = sh+V((.109,-.22-.388*swing,-.345+.162*swing))
                vec = V((.31,-swing,-.65)).normalized()
            else:
                hand = sh+V((.176,-.165,.02))
                vec = V((.085,-.12,1)).normalized()
        else:
            if run:
                hand = sh+V((-.098,-.033+.421*swing,-.421+.143*swing))
                vec = V((-.37,swing*1.2-.45,-.14-.83*swing)).normalized()
            else:
                hand = sh+V((-.137,-.05 if not aim else .158,-.648))
                vec = V((-.59 if not aim else -.57,-.82,-.36)).normalized()
        el,hand = ik(sh,hand,.345-.021*s,.38-.027*s,V((s*.56,.42,-1)))
        tube(SKIN,sh,el,[(0,.061),(.45,.056),(.78,.042),(1,.039)])
        tube(BLUE,sh,el,[(0,.092),(.18,.097),(.39,.089)],torn=True)
        ball(SKIN,el,.045)
        ball(EAR,el+V((s*.034,0,0)),.017)
        tube(SKIN,el,hand,[(0,.041),(.265,.055),(.7,.033),(1,.031)])
        ball(SKIN,hand,.058)
        side = V((1,0,0))
        up = side.cross(vec).normalized()*-1
        across = up.cross(vec).normalized()
        G = Matrix((across,up,vec)).transposed()
        def tool(x,y,z):
            return hand+G@V((x,y,z))
        for k in range(4):
            y = -.045+k*.029
            tip = tool(.05*s,y,.059-.006*k)
            rod(SKIN,tool(.036*s,y,-.036),tip,.018,.014)
            rod(SKIN,tip,tool(-.012*s,y,.047),.015,.009)
        if s == 1:
            part(GUN).box(tool(0,0,-.012),(.033,.114,.039),G)
            part(GUN).box(tool(0,.081,.062),(.046,.057,.154),G)
            rod(GUN,tool(0,.083,.184),tool(0,.083,.367),.043)
            for z in [.168,.295,.35]:
                rod(IRON,tool(0,.083,z),tool(0,.083,z+.019),.048)
            rod(BLACK,tool(0,.083,.369),tool(0,.083,.37),.031)
            part(IRON).box(tool(0,.136,.177),(.019,.02,.022),G)
        else:
            # Charge and its straps follow the blade grip through the swing.
            part(IRON).box(tool(.064,0,-.028),(.048,.134,.077),G)
            for y in (-.076,.076):
                part(BELT).box(tool(.064,y,-.028),(.052,.015,.082),G)
            def wire(t):
                return tool(.069,.097+.043*math.cos(t),-.10-.072*math.sin(t))
            for j in range(8):
                rod(RUST,wire(j*math.pi/8),wire((j+1)*math.pi/8),.009)
            rod(BELT,tool(0,0,-.15),tool(0,0,.12),.033)
            rod(IRON,tool(0,0,.082),tool(0,0,.116),(.05,.093))
            for col,offset,width in [(EDGE,0,.079),((.184,.178,.166),.013,.064)]:
                obj = part(col)
                k = len(obj.v)
                for z,r,dy in [(.11,.75,0),(.43,1,0),(.55,.72,.018),(.66,.03,.069)]:
                    for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]:
                        obj.v.append(tool(x*(.016+offset*.4),offset+y*width*r+dy,z))
                obj.f.extend(tuple(k+i for i in q) for q in grid_faces(4,4))
    W = Matrix.Translation(at)@Matrix.Rotation(heading,4,'Z')@Matrix.Scale(METER,4)@Matrix.Diagonal((-.91,.88,.91,1))
    # Coordinates from the neutral pose follow corresponding vertices.
    for color,obj in pieces.items():
        metal = color in (GUN,IRON,EDGE,RUST)
        mat = material('finish'+str(color),color,.78,.18 if metal else 0,
                       .17 if color in (SKIN,HAIR) else .30,5,.09)
        nt = mat.node_tree
        nt.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .23
        noise = next(n for n in nt.nodes if n.type == 'TEX_NOISE')
        if not noise.inputs[0].is_linked:
            coord = nt.nodes.new('ShaderNodeAttribute')
            coord.attribute_name = 'rest'
            nt.links.new(coord.outputs['Vector'],noise.inputs[0])
            noise.inputs['Scale'].default_value = 6.5
        # Lift deep shade with soft reflected colour from the sand.
        bs = nt.nodes["Principled BSDF"]
        bs.inputs['Emission Color'].default_value = (*color,1)
        bs.inputs['Emission Strength'].default_value = (
            .34 if color in (HAIR,SKIN) else .23 if color in (IRON,BONE,BELT,GUN) else .145)
        ob = mesh_object('vandal',obj.v,obj.f,mat,color != GUN)
        ob.matrix_world = W
        attr = ob.data.attributes.new('rest','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',REST.setdefault(color,np.array(obj.v,np.float32).ravel()))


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
    render(sc,name,8 if preview else 15,transparent=True)


if STEP in ('preview','full','finish'):
    draw(STEP=='preview')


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
        used.add(key)
        return ox,oy,image,entries[key]
    for kind,f in ROWS:
        for d in range(16):
            lookup(kind,d,f)
    assert len(used)==count
    print('Verified',len(ROWS)*16,'slots,',count,'keys')
    # Seven pairs per row. First 48 pairs include all 16 lookup directions.
    chart = np.full((10*160,1600,3),[202,170,121],np.uint8)
    def pair(row,col,kind,d,f):
        ox,oy,image,(x,y,w,h,o) = lookup(kind,d,f)
        u = row*160+92-oy*4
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


if STEP in ('pack','finish'):
    pack()
if STEP == 'check':
    check()
