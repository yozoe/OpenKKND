"""Queued Blender steps: preview, finish (or idle, throw, run, pack). Check with Blender's Python using check."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K

DESIGN = K.R + 'art/design/sapper/'
TABLES = {'idle': (2112, 1), 'throw': (2176, 6), 'run': (2240, 6)}
CELL, ORIGIN = (60, 54), (21, 34)
STEP = sys.argv[-1]
if __name__ != '__main__' or STEP != 'check':
    from common import *
    from rifleman import superellipse, grid_faces, coloured_mesh, cloth_material, linear
    from soldier import ik, pose, Part
    from hdpack import Pack, load
    V = Vector
    rot = lambda a, axis='Z': Matrix.Rotation(a, 3, axis)


def texture():
    im = bpy.data.images.load(DESIGN + 'turnaround.png')
    w, h = im.size
    data = np.empty(w*h*4, np.float32)
    im.pixels.foreach_get(data)
    return data.reshape(h, w, 4)[::-1, :, :3]


def model(kind, f, d, at, tex, fall=None):
    p = pose('run' if kind == 'run' else 'idle', f/6)
    sw = math.cos(math.pi*f/3)
    if kind == 'throw':
        p.update(yaw=[-.72,-.84,-.23,.49,.49,0][f], lean=[-.11,-.19,.11,.53,.53,.05][f],
                 feet=[V((-.14,.33,.09)), V((.14,-.32,.09))],
                 pel=V((0,[.09,.11,0,-.14,-.14,0][f],.85)))
    elif kind == 'run':
        p['yaw'] = -.30 * sw
    pelvis = p['pel'] - V((0,0,.035))
    C = rot(p['yaw']) @ rot(p['lean'],'X')
    H = rot(p['yaw']*.12) @ rot(-.12,'X')
    if fall:
        pelvis,C,H=fall.body()
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(METER,4)
    chest = lambda x,y,z: pelvis+C@V((x,y,z))
    verts, colors, faces = [], [], []
    def add(v, c, fs):
        k = len(verts)
        verts.extend(v)
        colors.extend(np.broadcast_to(c,(len(v),3)))
        faces.extend(tuple(k+i for i in q) for q in fs)

    # Rows, half width and front/back limits traced in sheet pixels.
    # Map each section along its posed axis, projecting opposite sides separately.
    def section(a,b,profile,mode,power=2.3):
        rows, width, front, back = np.array(profile).T
        r = np.linspace(rows[0],rows[-1],int((rows[-1]-rows[0])/3)+2)
        w,lo,hi = [np.interp(r,rows,x)[:,None] for x in (width,front,back)]
        u,v = superellipse(32,power)
        x,y = w*u, (lo+hi)/2+(hi-lo)/2*v
        t = ((r-rows[0])/(rows[-1]-rows[0]))[:,None]
        axis = (b-a).normalized()
        right = axis.cross(V((0,1,0))).normalized()
        depth = right.cross(axis)
        if mode in ('body','face'):
            R = C if mode=='body' else H
            right,depth = R@V((1,0,0)),R@V((0,1,0))
        # Project the sheet in rest space. Keep the folds and weathering when dyeing canvas.
        if mode=='face':
            row=16+t*105
            rgb=sample(np.where(v>0,1434-x*.9,336+x*.91),row)
            rgb=np.where((abs(u)>.8)[None,:,None],sample(856+y*.92,row),rgb)
            # Soot on the crown, beard shadow below the cheekbones.
            rgb=dye(rgb,(.451,.337,.256))*(.85+.13*np.sin(8*u+row*.09))[...,None]
            rgb*=np.where((row>88)&(v<.15),.52,1)[...,None]
        elif mode=='body':
            row=122+t*201
            ink=sample(np.where(v>0,1434-x*.94,336+x*.94),row)
            bib=(v<-.32)&(row>201+x*.12) | (row>290)
            rgb=np.where(bib[...,None],dye(ink,blue),dye(ink,(.396,.155,.162)))
        elif mode=='pants':
            high=rows[0]<500
            row=420+t*165 if high else 565+t*188
            ink=sample((253 if i==0 else 437)+x*.76,row)
            rgb=dye(ink,(.189,.295,.535))
            fold=np.sin(t*23+u*2+v*3)*np.sin(t*9+1)
            x=x*(1+.085*fold)
            y=y*(1+.085*fold)
            rgb*=1+.28*fold[...,None]
        else:
            high=rows[0]<200
            ink=sample((429+64*t if high else 488+95*t)+x*.63, (165+t*93 if high else 246+t*119))
            rgb=dye(ink,skin)*.94
            if not i and high:
                rgb=np.where((t>.44)[...,None],dye(ink,wrap),rgb)
            if not i and not high:
                rgb=dye(ink,leather)
        relief = (rgb.mean(-1)-rgb.mean())*.027
        points = (np.array(a)+(t[...,None]*np.array(b-a))+
                  (x/440+u*relief)[...,None]*np.array(right)+
                  (y/462+v*relief)[...,None]*np.array(depth))
        add(points.reshape(-1,3),np.clip(rgb.reshape(-1,3),0,1),
            [q[::-1] for q in grid_faces(len(r),32)])

    def ball(pt,size,color,R=None):
        part=Part()
        part.ball(pt,size,R)
        add(part.v,color,part.f)

    def box(pt,size,color,R):
        part=Part()
        part.box(pt,size,R)
        add(part.v,color,part.f)

    def sample(x,y):
        return tex[np.asarray(y,int),np.asarray(x,int)]

    def dye(ink,base):
        return np.clip(.46+2.25*ink.mean(-1,keepdims=True),.61,1.39)*base

    def flush(name):
        mat=cloth_material('canvas',.92)
        mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.14
        # Dye after displacement so paint changes leave the relief untouched.
        paint=np.array(colors)
        if fall:
            fall.contact(verts)
        r,g,b=paint.T
        denim=b>r*1.3
        highlight=np.clip((b[denim]-.63)*.52,-.065,.075)
        paint[denim]*=np.array([.835,.855,.89])+highlight[:,None]
        if name in ('Torso and head','Brow and scar','Arm','Leg'):
            warm=(r>g*1.18)&(g>b*1.18)&(r>.23)
            paint[warm]*=(.87,.79,.66)
            cloth=(r>g)&(r<=g*1.18)&(g>b*1.20)
            paint[cloth]*=(.79,.75,.69)
        coloured_mesh(name,np.array(verts)*(.81,.85,.85),faces,
                      linear(np.clip(paint,0,1)),mat,W)
        verts.clear()
        colors.clear()
        faces.clear()

    def rod(a,b,r,color,r2=None):
        axis=(b-a).normalized()
        x=axis.orthogonal().normalized()
        y=axis.cross(x)
        ring=[x*math.cos(q)+y*math.sin(q) for q in np.arange(12)*math.pi/6]
        add([p+v*k for p,k in ((a,r),(b,r2 or r)) for v in ring],color,grid_faces(2,12))

    def cord(path,r,color):
        for a,b in zip(path,path[1:]):
            rod(a,b,r,color)
    skin, black = (.515,.386,.299),(.124,.096,.084)
    blue, leather, wrap=(.215,.339,.618),(.348,.289,.24),(.688,.609,.49)
    brass,steel=(.54,.445,.325),(.315,.296,.28)
    red=(.57,.17,.125)
    neck=chest(0,-.02,.53)
    section(chest(0,0,.55),chest(0,0,.075),
            [(122,31,-26,29),(144,73,-40,44),(178,83,-49,54),(222,82,-64,56),
             (270,66,-59,44),(312,67,-61,40),(328,64,-60,39)],'body')
    ball(neck,(.067,.071,.107),skin,C)
    section(neck+H@V((0,-.02,.237)),neck+H@V((0,-.02,-.012)),
            [(18,9,-12,12),(23,27,-31,32),(36,35,-40,46),(56,34,-39,46),
             (75,34,-46,42),(87,31,-42,36),(108,24,-44,17),(114,14,-41,-8)],'face')
    for s in (-1,1):
        ball(neck+H@V((s*.075,-.019,.091)),(.015,.025,.031),skin,H)
    ball(neck+H@V((0,-.111,.088)),(.014,.022,.021),skin,H)
    flush('Torso and head')
    head=lambda x,y,z: neck+H@V((x,y-.02,z))
    for s in (-1,1):
        ball(head(s*.035,-.094,.105),(.032,.012,.015),(.18,.122,.084),H)
        ball(head(s*.035,-.093,.122),(.04,.018,.014),skin,H@rot(s*.17,'Y'))
    ball(head(0,-.105,.09),(.018,.026,.03),skin,H)
    cord([head(-.045,.043,.215),head(-.023,.01,.236),head(-.03,-.02,.232),
          head(.003,-.052,.219)],.008,(.218,.117,.079))
    flush('Brow and scar')
    cord([head(.078*math.cos(q),.094*math.sin(q),.176-.019*math.sin(q))
          for q in np.linspace(0,2*math.pi,25)],.016,black)
    for s in (-1,1):
        R=H@rot(s*.38)@rot(-.62,'X')
        ball(head(s*.037,-.069,.204),(.044,.028,.036),leather,R)
        ball(head(s*.039,-.082,.216),(.034,.023,.028),(.117,.098,.086),R)
    flush('Forehead goggles')
    ball(pelvis,(.179,.13,.155),blue,C)
    ball(chest(0,0,.082),(.20,.169,.054),black,C)
    box(chest(0,-.161,.082),(.041,.01,.026),brass,C)
    box(chest(0,-.172,.082),(.031,.009,.017),leather,C)
    box(chest(.179,-.015,.034),(.05,.075,.073),leather,C)
    # Shoulder slings with a broad folded canvas strap on the throwing side.
    for sign,width,col in [(-1,.049,blue),(1,.024,leather)]:
        path=[(.114,-.131,.28),(.124,-.113,.395),(.122,-.073,.505),
              (.113,0,.545),(.122,.074,.506),(.111,.122,.37),(.045,.14,.185)]
        for (x,y,z),(a,b,c) in zip(path,path[1:]):
            v=chest(sign*x,y,z)
            w=chest(sign*a,b,c)
            box((v+w)/2,(width,(v-w).length/2+.014,.019),col,
                C@rot(math.atan2(c-z,b-y),'X'))
        box(chest(sign*.124,-.139,.368),(width+.005,.014,.022),brass,C)
        box(chest(sign*.124,-.15,.368),(width*.76,.01,.012),col,C)
    box(chest(.078,-.139,.228),(.045,.011,.043),(.35,.29,.25),C@rot(.21,'Y'))
    for j in range(3):
        cord([chest(-.209+.019*j+.056*math.cos(q),-.137-.024*math.cos(q)-.011*j,
                    -.01+(.125-.013*j)*math.sin(q)) for q in np.linspace(0,2*math.pi,17)],.011,brass)
    flush('Harness and fuse')
    # Dented open drum, with a recessed dark interior and exposed charges.
    drum=lambda x,y,z: chest(x,y+.225,z+.007)
    if fall:
        drum=fall.drum
    rings=[(-.144,.108),(-.136,.131),(-.116,.127),(-.07,.127),(-.023,.13),
           (.018,.129),(.074,.133),(.115,.136),(.13,.14),(.135,.126),(.067,.121)]
    for j,(z,radius) in enumerate(rings):
        for k,q in enumerate(np.arange(32)*math.pi/16):
            r=radius-.024*math.exp(-((q-1.13)*4)**2-((j-5)/2)**2)+.005*math.sin(q*4)+.006*math.cos(3*q+j*.74)
            ink=sample(1440+55*math.cos(q),431-j*14)
            col=dye(ink,(.221,.345,.613)) if 0<j<8 else ((.41,.235,.139) if k%9<5 else steel) if j<10 else black
            verts.append(drum(r*math.cos(q),r*math.sin(q),z))
            colors.append(col)
    faces.extend(grid_faces(len(rings),32))
    for j in range(16):
        arc=np.linspace(j*math.pi/8,(j+1)*math.pi/8,4)
        cord([drum(.134*math.cos(q),.134*math.sin(q),.129+.006*math.sin(4*q))
              for q in arc],.013,(.47,.26,.136) if j%4 else steel)
    cord([drum(.134*math.cos(q),.134*math.sin(q),-.022+.01*math.cos(q)) for q in np.linspace(0,2*math.pi,25)],.009,steel)
    for j,(x,y) in enumerate([(-.069,-.038),(.003,-.041),(.07,-.029),(-.045,.06),(.045,.06)]):
        z=.153+.019*(j%3)
        if fall and fall.spill(j,x,y,z,rod,cord,red,black,brass):
            continue
        rod(drum(x,y,.067),drum(x,y,z),.027,red)
        rod(drum(x,y,z),drum(x,y,z+.005),.012,black)
        cord([drum(x+.016*(1-math.cos(q)),y,z+.034*math.sin(q)) for q in np.linspace(0,math.pi,6)],.0045,brass)
    cord([drum(-.086+.17*t,.022,.16+.093*math.sin(math.pi*t))
          for t in np.linspace(0,1,12)],.011,(.28,.227,.164))
    flush('Charge drum')
    def bundle(pos,R):
        for j in (-1,0,1):
            rod(pos+R@V((j*.036,0,-.092)),pos+R@V((j*.036,0,.092)),.022,red)
        box(pos,(.057,.027,.017),black,R)
    legs=[]
    for i,s in enumerate((-1,1)):
        hip=pelvis+V((s*.087,0,0))
        knee,foot=ik(hip,p['feet'][i],.432,.444,V((s*.17,-1,.05)))
        if fall:
            hip,knee,foot,F=fall.leg(s,hip,foot)
        legs.append((hip,knee,foot.copy()))
        section(hip+V((0,0,.065)),knee.lerp(foot,.09),
                [(369,37,-52,51),(415,46,-58,52),(452,53,-52,52),(530,47,-48,51),
                 (566,44,-43,42),(598,37,-38,37)],'pants')
        section(knee.lerp(hip,.105),foot,
                [(551,35,-36,37),(585,42,-44,43),(632,41,-44,51),(664,37,-39,45),
                 (701,43,-46,44),(731,38,-40,39),(744,27,-32,31)],'pants')
        if not fall:
            F=rot(s*.12)@rot(-p['pitch'][i],'X')
        foot.z=max(foot.z,.089+.19*max(0,-p['pitch'][i]))
        ball(foot+F@V((0,0,.052)),(.063,.075,.121),black,F)
        ball(foot+F@V((0,-.07,-.022)),(.071,.139,.062),(.217,.191,.169),F)
        box(foot+F@V((0,-.066,-.071)),(.059,.128,.018),(.08,.07,.064),F)
        trim=fall.trim(knee,foot) if fall else Matrix.Identity(3)
        if i:
            for j in range(5):
                rod(knee.lerp(foot,.36+j*.09),knee.lerp(foot,.47+j*.09),.121-j*.004,
                    np.array(wrap)*(.72+.32*(j%2)),.117-j*.004)
            box(foot+F@V((0,-.079,.021)),(.072,.023,.019),leather,F)
            ball(knee+trim@V((.054,-.083,.009)),(.049,.021,.024),black,trim)
        else:
            rod(knee.lerp(foot,.54),foot,.087,leather,.064)
            for j in range(3):
                ball(knee.lerp(foot,.6+.12*j)+trim@V((0,-.07,0)),(.046,.015,.009),brass,trim)
        flush('Leg')
        sh=chest(s*.189,0,.42)
        delta=(s*.049,-.117 if i else -.235,-.57 if i else -.49)
        if kind=='run':
            swing=s*sw
            delta=(s*.10,-.14+.47*swing,-.42+.21*abs(swing))
        if kind=='throw' and f<5:
            delta=([(-.12,.37,.11),(-.09,.33,.47),(-.03,-.27,.56),(.28,-.51,-.26),(.28,-.51,-.26)],
                   [(.06,-.58,.06),(.08,-.54,-.23),(.14,-.31,-.46),(.12,.36,-.44),(.12,.36,-.44)])[i][f]
        el,hand=ik(sh,sh+V(delta),.314,.325,V((s*.65,.54,-.86)))
        if fall:
            el,hand=fall.arm(s,sh)
        section(sh.lerp(el,-.24),el.lerp(sh,-.13),
                [(150,13,-17,17),(166,33,-36,36),(195,36,-40,40),(226,29,-34,34),
                 (248,25,-26,26),(265,17,-19,19)],'arm')
        section(el.lerp(hand,-.1),hand,
                [(245,18,-17,17),(269,26,-27,27),(294,24,-23,23),(334,17,-16,16),(363,15,-16,16)],'arm')
        if not i:
            for j in range(5):
                rod(sh.lerp(el,.25+.16*j),sh.lerp(el,.44+.16*j),.095-j*.005,
                    np.array(wrap)*(.71+.32*(j%2)),.092-j*.005)
            rod(el.lerp(hand,.11),hand,.086,leather,.05)
            for t in (.2,.48,.82):
                rod(el.lerp(hand,t),el.lerp(hand,t+.085),.096-.041*t,black)
        ball(hand,(.052,.061,.061),skin if i else leather)
        ball(hand+V((-s*.032,-.024,.016)),(.025,.035,.029),skin if i else leather)
        flush('Arm')
        if kind=='throw' and i==0 and f<3:
            bundle(hand+V((0,-.033,.03)),rot(-.41,'Y'))
            flush('Thrown bundle')
    # A continuous bib over the belt, then five torn front panels and two rear flaps.
    for side in (-1,1):
        front=side<0
        lengths=(.454,.54,.612,.565,.477) if front else (.487,.558)
        for j,length in enumerate(lengths):
            lane=j-2 if front else j*2-1
            hip,knee,ankle=legs[int(lane>=0)]
            def tail(u,t):
                z=t*(length-.067*abs(u+.17)+.019*math.sin(9*u+j))
                mid=hip.lerp(knee,min(1,z/.43))
                if z>.43:
                    mid=knee.lerp(ankle,(z-.43)/.45)
                crease=.009*math.cos(u*3.7+j+t*4)
                flap=.009 if kind=='idle' else .044+.026*math.cos(f*math.pi/3+j)
                if front and lane==0:
                    other=legs[0][0].lerp(legs[0][1],min(1,z/.43))
                    if other.y<mid.y:
                        mid=other
                half=.059 if front else .116
                top=chest(lane*.086+u*half,side*(.185-.01*abs(lane)+crease),.11)
                if fall:
                    return fall.apron(top,mid,lane,u,side,t,half,crease,z)
                end=mid+V((lane*(.094+.015*t)+u*half-mid.x,
                           side*((.165 if front else .126)+crease+flap*t*t),0))
                return top.lerp(end,min(1,t*2.7))
            if front:
                for a in range(12):
                    t=a/11
                    for u in np.linspace(-1,1,11):
                        x=lane*.086+u*.054
                        v=chest(x*(.76+.24*t),-.158-.012*math.cos(43*x+t*4),.335-x*.19)
                        verts.append(v.lerp(tail(u,0),t))
                        col=dye(sample(336+380*x,196+112*t),blue)*(1+.23*math.cos(x*55+t*4))
                        if .042<x<.15 and .27<t+x*.7<.74:
                            col=np.array((.447,.392,.321))
                        colors.append(col)
                start=len(verts)-132
                for a in range(11):
                    for b in range(10):
                        k=start+a*11+b
                        faces.append((k,k+11,k+12,k+1))
            for a in range(22):
                t=a/21
                for u in np.linspace(-1,1,11):
                    col=dye(sample(338+(j-2)*40+u*21,352+t*length*480),blue)
                    col=col*(.85 if j in (1,4) else 1.04)*(1+.17*math.cos(u*3.7+j+t*4))
                    if front and j==1 and abs(u-.16)<.83 and .37<t+.04*u<.61:
                        col=np.array((.472,.409,.327))
                    if a>=17+math.sin(u*5+j)*1.4:
                        col=col*.12+np.array((.169,.113,.075))
                    verts.append(tail(u,t))
                    colors.append(col)
            start=len(verts)-242
            for a in range(21):
                for b in range(10):
                    k=start+a*11+b
                    faces.append((k,k+1,k+12,k+11)[::side])
            if side==-1 and j==3:
                A,B=tail(-.92,.77),tail(.94,.68)
                R=Matrix(((B-A).normalized(),V((0,1,0)),(B-A).normalized().cross(V((0,1,0))))).transposed()
                center=(A+B)/2+V((0,-.022,0))
                box(center,(.082,.023,.054),(.329,.463,.638),R)
                for x in (-.055,.055):
                    ball(center+R@V((x,-.024,0)),.02,brass)
    flush('Blast apron')


def draw(step):
    sc=reset()
    short_shadows()
    tex=texture()
    preview=step=='preview'
    poses=[('idle',0),('run',0),('throw',1)] if preview else [(step,f) for f in range(TABLES[step][1])]
    dirs=[4,2,7,0] if preview else range(8)
    w,h=CELL
    for row,(kind,f) in enumerate(poses):
        for col,d in enumerate(dirs):
            model(kind,f,d,ground(col*w+ORIGIN[0],row*h+ORIGIN[1]),tex)
    W,H=len(dirs)*w,len(poses)*h
    mesh_object('ground',[(-20,-H*PX/SE-20,0),(W*PX+20,-H*PX/SE-20,0),
                          (W*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,W,H,4)
    render(sc,'sapper_'+step+'.png',6 if preview else 16,transparent=True)


    if preview:
        a=load(os.path.join(OUT,'sapper_preview.png'),vivid=1.03,contrast=1.04)
        rgb=np.clip(a[:,:,2::-1]+(1-a[:,:,3:4]/255)*[199,166,119],0,255).astype(np.uint8)
        opaque=a[:,:,3]>242
        print("preview tone",rgb[opaque].mean(0)@[.299,.587,.114]/255,
              "team",(a[:,:,4][opaque]>128).mean(),rgb[opaque&(a[:,:,4]>128)].mean(0))
        rows=[]
        for row in np.split(rgb,3):
            cells=np.concatenate([c[22:150,24:152] for c in np.split(row,4,1)],1)
            rows.append(np.concatenate([cells.repeat(4,0).repeat(4,1),np.pad(cells,((0,0),(0,1536),(0,0)),mode="edge")]))
        board=np.concatenate(rows)
        K.png(OUT+'/sapper_test.png',board.shape[1],len(board),board.tobytes())


def pack():
    p=Pack()
    for kind,(offset,count) in TABLES.items():
        sheet=load(os.path.join(OUT,'sapper_'+kind+'.png'),vivid=1.03,contrast=1.04)
        # The shadow catcher sometimes leaves faint specks far from the feet.
        cells=sheet.reshape(count,CELL[1]*4,8,CELL[0]*4,5)
        border=np.concatenate([cells[:,[0,-1],:,:,3].ravel(),cells[:,:,:,[0,-1],3].ravel()])
        print(kind,"border",border.max(),sum(border>6))
        assert border.max()<42
        sheet[sheet[...,3]<=max(6,int(border.max()))]=0
        for d in (0,2,4,6,1,3,5,7):
            for f in range(count):
                p.add(kind,63,offset+8*d,d,f,sheet,d,f,CELL,ORIGIN)
    p.save('sapper')


def check():
    """Rows per action: 16 headings, then the complete E and SE sequences."""
    import subprocess
    lvl=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=lvl.tab('MOBD')[63]
    data=open(K.R+'bin/HD/sapper.hds','rb').read()
    magic,version,scale,n,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    records={}
    for i in range(n):
        item=struct.unpack_from('<4I4iI',data,20+i*36)
        records[item[:4]]=item[4:]
    used=set()
    pixels={}
    masks=[]
    for kind,(off,count) in TABLES.items():
        for d in range(16):
            table=lvl.u(base+off+4*d)
            assert table+4+4*count not in lvl.ptr
            for f in range(count):
                assert table+4+4*f in lvl.ptr
                fr=lvl.u(table+4+4*f)
                ox,oy=struct.unpack_from('<ii',lvl.d,fr)
                img=lvl.u(fr+12)
                w,h,px,flags,_=lvl.sprite(img)
                key=(K.raw_hash(lvl,img)[2],w,h,flags&1)
                used.add(key)
                x,y,cw,ch,start=records[key]
                buf=np.frombuffer(data,np.uint8,cw*ch*5,start)
                rgba=buf[:cw*ch*4].reshape(ch,cw,4)
                mask=buf[cw*ch*4:].reshape(ch,cw)
                masks.append(int(((mask>127)&(rgba[:,:,3]>160)).sum()))
                orig=np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
                pixels[kind,d,f]=(orig,ox*4,oy*4,rgba,x,y)
    assert len(used)==n and min(masks)>0
    print(n,'unique sprites,',len(pixels),'slots, opaque team pixels',min(masks),max(masks))
    out=np.zeros((10*156,1600,3),np.uint8)
    row=0
    def draw_pair(kind,d,f,col):
        orig,ox,oy,rgba,x,y=pixels[kind,d,f]
        X,Y=col*200+43,row*156+106
        h,w=orig.shape
        out[Y-oy:Y-oy+h,X-ox:X-ox+w][orig!=0]=pal[orig[orig!=0]]
        X+=83+x-ox
        Y+=y-oy
        h,w=rgba.shape[:2]
        region=out[Y:Y+h,X:X+w]
        region[:]=np.clip(rgba[:,:,2::-1]+region*(1-rgba[:,:,3:]/255.),0,255)
    for kind,(_,count) in TABLES.items():
        out[row*156:(row+(2 if count==1 else 4))*156]=[199,166,119] if kind!='throw' else [214,184,135]
        for half in range(2):
            for col in range(8):
                draw_pair(kind,half*8+col,0,col)
            row+=1
        if count>1:
            for d in (4,6):
                for f in range(count):
                    draw_pair(kind,d,f,f)
                row+=1
    path=K.R+'art/prototype/out/sapper_check.png'
    K.png(path,1600,len(out),out.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',DESIGN+'check.jpg'],check=True)


    root=K.R+'art/prototype/out/sapper_'
    def tile(item,blob):
        x,y,w,h,start=item
        rgba=np.frombuffer(blob,np.uint8,w*h*4,start).reshape(h,w,4)
        a=np.full((288,288,3),(199,166,119),np.uint8)
        X,Y=144+x,177+y
        region=a[Y:Y+h,X:X+w]
        region[:]=np.clip(rgba[:,:,2::-1]+region*(1-rgba[:,:,3:]/255.),0,255)
        return a[72:216,72:216]
    def strip(blob,group):
        return np.concatenate([tile(q,blob) for q in group],1)
    def save(name,a):
        K.png(root+name+'.png',a.shape[1],len(a),a.tobytes())
    def read(filename,w,h):
        subprocess.run(['sips','-s','format','bmp',filename,'--out',root+'rgb.bmp'],
                       check=True,stdout=subprocess.DEVNULL)
        b=open(root+'rgb.bmp','rb').read()
        a=np.frombuffer(b,np.uint8,offset=struct.unpack_from('<I',b,10)[0]).reshape(h,w,-1)
        return (a[::-1] if struct.unpack_from('<i',b,22)[0]>0 else a)[:,:,2::-1]
    group=[]
    fractions=[]
    order={}
    for orig,ox,oy,rgba,x,y in pixels.values():
        order[rgba.ctypes.data]=ox,oy
    for x,y,w,h,start in records.values():
        px=np.frombuffer(data,np.uint8,w*h*5,start)
        ox,oy=order[px.ctypes.data]
        group.append((x-ox,y-oy,w,h,start))
        fractions.append(px[4*w*h:][px[3:w*h*4:4]>242]>128)
    print('mask',np.concatenate(fractions).mean())
    for i in range(0,n,12):
        row=strip(data,group[i:i+12])
        row=np.pad(row,((0,0),(0,12*144-row.shape[1]),(0,0)))
        save('audit%d'%(i//12),np.concatenate(np.split(row,3,1)).repeat(4,0).repeat(4,1))
    if os.path.isfile(root+'pass1.hds'):
        old=open(root+'pass1.hds','rb').read()
        before=[struct.unpack_from('<4I4iI',old,20+i*36) for i in range(n)]
        assert list(records)==[q[:4] for q in before]
        prev=[(a[0]+b[4]-r[0],a[1]+b[5]-r[1],*b[6:]) for a,b,r in zip(group,before,records.values())]
        board=np.full((1312,2688,3),(199,166,119),np.uint8)
        board[:1024,:1536]=read(DESIGN+'gameview.png',1536,1024)
        ids=[2,1,3,0]
        for j in range(2):
            row=strip(data,[group[k] for k in ids[2*j:2*j+2]])
            board[j*512:j*512+512,1536:]=row[6:134].repeat(4,0).repeat(4,1)
        for j,(blob,items) in enumerate(((old,prev),(data,group))):
            board[1024+j*144:1168+j*144,48:2640]=strip(blob,items[:18])
        save('board',board)
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',root+'board.png',
                        '--out',DESIGN+'wasteland.jpg'],check=True)
    if os.path.isfile(root+'pass1.jpg'):
        save('both',np.concatenate([read(root+'pass1.jpg',1600,1560),out],1))


if __name__=='__main__':
    if STEP=='check':
        check()
    elif STEP=='finish':
        for kind in TABLES:
            draw(kind)
        pack()
    elif STEP=='pack':
        pack()
    else:
        draw(STEP)
