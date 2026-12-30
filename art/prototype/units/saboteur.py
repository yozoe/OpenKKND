"""Queued Blender steps: preview, idle, aim, run, pack. Run check with numpy Python."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K

if "bpy" in sys.modules or (__name__ == "__main__" and sys.argv[-1] != "check"):
    from common import *
    from soldier import Part, ik, pose
    from rifleman import grid_faces, superellipse, coloured_mesh, cloth_material
    from hdpack import Pack, load

TABLES = dict(idle=(1344, 1), aim=(1408, 4), run=(1472, 6))
CW, CH, AX, AY = 56, 52, 22, 34
DESIGN = K.R + "art/design/saboteur/"
COLORS = dict(plate="506fb9", blue="3d5ba1", jacket="324c8f", cap="3f61ac", patch="476099", skin="986e4c",
              vest="706760", black="473d35", steel="897e71", pouch="997f63", visor="181719",
              gun="605952", rust="966f56", rope="9e835f", boot="725b49", tape="998364", dial="bda782",
              rubber="4b4541", wood="694637", edge="968774", seam="1e2b56", pot="3c599e")
OUTPUT = K.R+"art/prototype/out/saboteur_"


def sheet():
    im = bpy.data.images.get("turnaround.png") or bpy.data.images.load(DESIGN+"turnaround.png")
    a = np.empty((1024,1536,4),np.float32)
    im.pixels.foreach_get(a.ravel())
    return a[::-1,:,:3]


def model(kind, f, d, at):
    V = Vector
    rot = lambda a: Matrix.Rotation(a, 3, 'X')
    yaw = lambda a: Matrix.Rotation(a, 3, 'Z')
    parts = {}
    tex = sheet()
    tint = {}
    group = 'body'
    def part(key):
        return parts.setdefault((group,key), Part())

    def tube(key, a, b, rings, power=2.2, panel=None):
        z = b - a
        R = z.to_track_quat('Z', 'Y').to_matrix()
        p = part(key)
        n = len(p.v)
        xs, ys = superellipse(16, power)
        for j,(t,w,h) in enumerate(rings):
            for x, y in zip(xs, ys):
                v = V((x*w,y*h,0))
                if panel:
                    cx,top,width,height = panel
                    u = j/(len(rings)-1)
                    color = tex[int(top+height*u),int(cx+width*x)]
                    shade = np.clip(1+3.6*(color[2]-.38),.53,1.39) if color[2]>1.12*color[0] else .82
                    if key in ('blue','jacket'):
                        crease = math.sin(21*u+2.4*x-1.5*y+math.cos(5*y))
                        v *= 1+.084*crease
                        shade *= .98+.19*crease
                        if abs(y)<.05:
                            shade *= .65
                    tint.setdefault((group,key),{})[len(p.v)] = shade
                    if key in ('blue','jacket'):
                        v.z += .012*math.sin(4*x+3*y+6*t)*math.sin(math.pi*u)
                p.v.append(a+t*z+R@v)
        p.f.extend(tuple(n+i for i in q) for q in grid_faces(len(rings), 16))

    def limb(key, a, b, r, end):
        tube(key, a, b, [(-.08,.6*r,.6*r),(.1,r,r),(.38,r*1.03,r*1.03),
                         (.92,end,end),(1.07,.75*end,.75*end)])

    run, fire = kind == 'run', kind == 'aim'
    t = f/6
    P = pose(kind, t)
    kick = (0, 1, .42, .08)[f] if fire else 0
    old_pel = P['pel'] - V((0,0,.038))
    pelvis_drop = .022 if run else .042
    pel = old_pel - V((0,-.025,pelvis_drop))
    original = yaw(.28 if fire else P['yaw']) @ rot(P['lean']-.09*kick)
    C = original @ rot(.066 if run else .135)
    ch = lambda x,y,z: pel+C@V((x,y,z))
    def box(key, xyz, size):
        part(key).box(ch(*xyz), size, C)

    def rod(key,a,b,r):
        tube(key,a,b,[(0,r,r),(1,r,r)])

    def pipe(key,points,r):
        for a,b in zip(points,points[1:]):
            rod(key,a,b,r)
        for a in points[1:-1]:
            part(key).ball(a,r)

    def fold(key,a,b,r,end,panel):
        rings=[]
        for j in range(13):
            u=j/12
            w=(r*(1-u)+end*u)*(1+.10*math.sin(21*u)-.115*math.cos(30*u))
            rings.append((u,w,w))
        tube(key,a,b,rings,2.4,panel)

    def shell(key, rows):
        # Closed cross sections along the rolled edge or bent sheet.
        p = part(key)
        n = len(p.v)
        p.v.extend(v for row in rows for v in row)
        p.f.extend(tuple(n+i for i in face) for face in grid_faces(len(rows),len(rows[0])))

    part('blue').ball(pel,(.18,.133,.15))
    tube('jacket',pel,ch(0,0,1),[
        (-.07,.183,.15),(-.03,.19,.153),(.04,.164,.13),(.08,.18,.146),
        (.13,.167,.13),(.19,.19,.152),(.23,.18,.15),(.32,.207,.153),
        (.38,.213,.14),(.426,.181,.116),(.45,.105,.091)],2.7,(1220,457,96,-300))
    box('boot',(0,0,.025),(.177,.143,.029))
    for j in range(3):
        rows=[]
        for k in range(15):
            a=(k-7)*.235
            z=.048+.091*j+.023*math.sin(4*a+j)+.012*math.cos(19*a)
            def bib(r,h):
                return ch((.196+r)*math.sin(a),-(.17+r)*math.cos(a),h)
            rows.append([bib(.024,z),bib(-.018,z),bib(-.033,z+.133),bib(0,z+.133)])
        shell('vest' if j!=1 else 'rubber',rows)
        pipe('black',[row[0] for row in rows],.01)
    rod('boot',ch(-.143,-.14,.405),ch(.137,-.214,-.061),.029)
    box('steel',(-.064,-.211,.277),(.031,.012,.026))
    # Folded collar visible above the harness on each side of the mask.
    for side in (-1,1):
        pipe('cap',[ch(side*x,y,z) for x,y,z in [(.128,.075,.413),(.162,-.057,.412),
             (.154,-.139,.381),(.121,-.168,.314)]],.047)
    # Swing the satchel out from the advancing left thigh.
    bag=lambda x,y,z: ch(.189+x,-.172+y,-.048+z+.055*(fire or (run and f in (2,3,4))))
    def satchel(key,xyz,size):
        part(key).box(bag(*xyz),size,C)
    satchel('pouch',(0,0,0),(.118,.092,.133))
    satchel('boot',(0,-.007,.063),(.126,.094,.049))
    satchel('pouch',(0,-.013,.077),(.129,.094,.039))
    for x in (-.082,.082):
        satchel('boot',(x,-.106,.015),(.014,.011,.088))
    clock=lambda z: bag(.013,-.114-z,.012+.35*z)
    rod('black',clock(-.018),clock(.023),.056)
    rod('dial',clock(.023),clock(.034),.041)
    pipe('boot',[clock(.037)+C@V(v) for v in [(-.019,0,.018),(0,0,0),(.027,0,.009)]],.007)

    # Salvaged cylinder, strapping and ladder roll.
    tank=lambda z: ch(-.115,.211,z)
    tube('cap',tank(0),tank(1),[(.093,.053,.053),(.108,.084,.084),(.148,.094,.094),
         (.436,.094,.094),(.494,.08,.08),(.52,.045,.045)],2,(1347,327,33,-190))
    for z in (.173,.413):
        rod('rubber',tank(z),tank(z+.035),.101)
    rod('gun',tank(.512),tank(.565),.037)
    rod('steel',tank(.55),tank(.577),.05)
    for x,z in [(-.152,.477),(-.103,.28),(-.066,.329),(-.187,.228)]:
        y=.211+math.sqrt(.094**2-(x+.115)**2)
        rod('steel',ch(x,y,z),ch(x+.026,y-.003,z+.044),.012)
    # Wound rope coils around a horizontal axis with exposed wooden steps.
    for x in (.024,.054,.127,.156):
        for r in (.052,.085):
            pipe('rope' if r>.06 else 'boot',[ch(x,.221+r*math.sin(j*math.pi/6),
                 .289+1.72*r*math.cos(j*math.pi/6)) for j in range(13)],.019)
    for z,y in [(.166,.297),(.28,.333),(.404,.304)]:
        rod('wood',ch(-.024,y,z),ch(.19,y,z+.013),.027)
    pipe('rubber',[ch(x,.186,z) for x,z in [(-.183,.252),(-.222,.563),(-.237,.629),
          (-.287,.704),(-.361,.696),(-.405,.612)]],.032)
    group = 'head'
    head = ch(0,-.069,.607)
    H=lambda x,y,z: head+rot(-.23)@V((x,y,z))
    limb('skin',ch(0,0,.395),head,.09,.079)
    part('boot').ball(H(0,-.017,-.039),(.107,.117,.12))
    tube('visor',H(0,-.061,-.088),H(0,-.061,.005),[(0,.126,.12),(1,.134,.124)],3.8)
    part('rubber').ball(H(0,-.139,-.125),(.101,.089,.072))
    rod('steel',H(.018,-.197,-.112),H(.018,-.267,-.097),.052)
    rod('black',H(.018,-.267,-.097),H(.018,-.275,-.095),.04)
    hose=[H(-.046,-.19,-.119),H(-.093,-.234,-.153),H(-.169,-.191,-.167),
          ch(-.198,-.139,.456),ch(-.188,-.004,.535),ch(-.167,.104,.523),tank(.491)]
    pipe('rubber',hose,.037)
    for a,b in zip(hose,hose[1:]):
        for u in (.18,.62):
            rod('vest',a.lerp(b,u),a.lerp(b,u+.14),.04)
    group = 'helmet'
    H=lambda x,y,z: head+V((x,y,z+.023))
    # Flat enamel base with a local impact dent and rolled wire lip.
    def pot(a,r,z):
        x,y=r*math.cos(a),r*math.sin(a)
        dent=math.exp(-((x+.086)**2+(y-.046)**2)/.0019)*max(0,z/.113)
        return H(x+.018*dent,y-.007*dent,z-.037*dent)
    shell('pot',[[pot(k*math.pi/16,r,z) for k in range(32)] for r,z in
          [(.163,-.018),(.163,.001),(.141,.004),(.141,.108),(.139,.115),(.114,.115),(.086,.115),(.05,.115),(.003,.115)]])
    for key,z,r in [('black',-.017,.016),('steel',.001,.012)]:
        pipe(key,[pot(k*math.pi/16,.16,z) for k in range(33)],r)
    pipe('gun',[H(x,y,z) for x,y,z in [(.127,-.068,.04),(.213,-.077,.069),
         (.257,-.047,.079),(.254,.048,.079),(.199,.078,.063),(.127,.067,.038)]],.021)
    for x,y,r,key in [(-.079,-.053,.057,'steel'),(-.105,-.023,.034,'rust'),
                      (-.048,-.063,.035,'rust'),(-.072,-.088,.028,'edge'),
                      (.076,.063,.019,'steel'),(.104,.025,.012,'edge')]:
        part(key).ball(H(x,y,.115),(r,r*.81,.008))
    for a in (-2.3,-1.91,-.45,.62,2.95):
        part('rust').ball(pot(a,.144,.076),(.014,.013,.035))
        part('steel').ball(pot(a,.158,.004),(.017,.017,.013))

    for i,s in enumerate((-1,1)):
        group = 'limbs'
        hip = pel+V((s*.094,0,0))
        foot = P['feet'][i]
        if fire:
            foot.y *= .61
            foot.x *= 1.16
        knee,_ = ik(hip,foot,.418,.425,V((s*.16,-1,.04)))
        fold('blue',hip,knee,.111,.087,(245+164*i,458,44,185))
        fold('blue',knee,foot,.09,.066,(237+178*i,641,33,183))
        part('blue').ball(knee,.085)
        patch = knee.lerp(hip,.27 if i else .41)
        thigh = (hip-knee).normalized()
        outward = V((s*.72,-.69,0))
        side = thigh.cross(outward).normalized()
        normal = side.cross(thigh)
        patch_axis = Matrix((side,normal,thigh)).transposed()
        part('pouch' if i else 'patch').box(patch+normal*.093,(.061,.015,.07),
                                           patch_axis@Matrix.Rotation(.27*s,3,'Y'))
        limb('boot',knee.lerp(foot,.62),foot,.074,.069)
        for j,key in enumerate(('boot','tape','pouch','rope','boot')):
            u=.48+.083*j+.036*i
            a=knee.lerp(foot,u)
            rod(key,a,a+.052*(foot-knee).normalized()+V((.019*(-1)**j,.01*s,0)),.086-.003*j)
        B = rot(-P['pitch'][i]) @ yaw(s*.12)
        part('boot').ball(foot+B@V((0,-.054,-.021)),(.078,.158,.068),B)
        part('black').box(foot+B@V((0,-.057,-.068)),(.071,.14,.021),B)

        sh = old_pel + original@V((s*.216,0,.365))
        angle = 1.32
        if fire and i == 0:
            wrist = sh+V((-.084,-.537+.26*kick,.184+.249*kick))
            angle = -.09-1.38*kick
        elif run:
            swing = s*math.cos(2*math.pi*t)
            wrist = sh+V((s*.067,-.151-.373*swing,-.358+.146*swing))
            angle = .63-.56*swing
        else:
            wrist = sh+V((s*.068,-.123 if not i else -.197,-.536 if not i else -.461))
        elbow,wrist = ik(sh,wrist,.302,.278,V((s*.36,.75,-.58)))
        if i:
            wrist.x = max(wrist.x,.38)
        sh = ch(s*.216,0,.365)
        elbow,_ = ik(sh,wrist,.307,.288,V((s*.43,.75,-.58)))
        limb('skin',sh,elbow,.081,.057)
        part('skin').ball(elbow,.06)
        part('jacket').ball(sh,(.124,.129,.111),C)
        if i:
            fold('jacket',sh,elbow,.108,.081,(459,231,26,108))
            rod('patch',elbow,elbow.lerp(wrist,.29),.095)
        else:
            fold('jacket',sh,sh.lerp(elbow,.38),.106,.092,(200,204,18,69))
            for k in range(5):
                a=k*1.25
                v=V((.089*math.cos(a),.089*math.sin(a),0))
                limb('seam' if k%2 else 'jacket',sh+v*.85,sh.lerp(elbow,.43+.12*math.sin(3*a))+v,.032,.014)
            rows=[]
            for k in range(9):
                y=(k-4)*.032
                z=.47-2.4*y*y
                tip=.325+.021*math.sin(k*4)
                rows.append([ch(x,y,h) for x,h in [(-.155,z),(-.286,z-.022),(-.347,z-.078),
                             (-.363,tip),(-.33,tip),(-.319,z-.096),(-.27,z-.063),(-.155,z-.038)]])
            shell('plate',rows)
            pipe('seam',[row[1] for row in rows],.011)
            rod('rust',rows[2][1],rows[3][1],.024)
            for k in (1,4,7):
                rod('rust',rows[k][3],rows[k+1][3],.014)
            rod('steel',rows[0][1],rows[0][2],.012)
        limb('skin',elbow,wrist,.069,.045)
        limb('black',elbow.lerp(wrist,.8),wrist,.056,.053)
        G = rot(angle)
        hand = wrist+G@V((0,-.067,0))
        part('black').ball(hand,(.05,.068,.052),G)
        part('skin').ball(hand+G@V((0,-.051,-.015)),(.045,.039,.042),G)
        if not i:
            group = 'pistol'
            for key,pos,size in [('black',(0,0,0),(.029,.039,.103)),
                                 ('gun',(0,-.088,.068),(.037,.164,.041)),
                                 ('black',(0,-.157,.044),(.034,.107,.022)),
                                 ('steel',(0,-.084,.11),(.017,.139,.004)),
                                 ('black',(0,-.223,.118),(.009,.013,.012))]:
                part(key).box(hand+G@V(pos),size,G)

            rod('black',hand+G@V((0,-.252,.068)),hand+G@V((0,-.259,.068)),.022)

    # Match the shorter 17-pixel idle silhouette at the common camera scale.
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(.79*METER,4)
    for (group,key),p in parts.items():
        rgb = tuple((v/255)**2.2 for v in bytes.fromhex(COLORS[key]))
        mat = cloth_material("salvage",.9)
        # Soft occlusion in the recesses of dirty cloth and overlapping equipment.
        ao = next(n for n in mat.node_tree.nodes if n.type=='AMBIENT_OCCLUSION')
        ao.inputs['Distance'].default_value = .145
        mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .015
        colors = np.tile(rgb,(len(p.v),1))
        for j,gain in tint.get((group,key),{}).items():
            colors[j] *= gain**(2.55 if key in ("blue","jacket") else 2)
        coloured_mesh(group+"."+key,p.v,p.f,colors,mat,W,key not in ("pot","rubber","plate","vest","pouch","gun","steel","boot"))


def draw(step):
    sc = reset()
    short_shadows()
    rows = [('idle',0)] if step=='preview' else [(step,f) for f in range(TABLES[step][1])]
    for row,(kind,f) in enumerate(rows):
        for d in range(8):
            model(kind,f,d,ground(d*CW+AX,row*CH+AY+1))
    w,h = CW*8,CH*len(rows)
    X,Y = w*PX,h*PX/SE
    mesh_object('floor',[(-20,-Y-20,0),(X+20,-Y-20,0),(X+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,'saboteur_'+step+'.png',16,transparent=True)
    if step=='preview':
        a=load(OUTPUT+'preview.png',vivid=1.03,contrast=1.08,blue=1.04)
        pics=[]
        for d in (0,2,4,6):
            c=a[42:154,d*224+36:d*224+148]
            pics.append(np.clip(c[:,:,2::-1]+np.array([207,173,125])*(1-c[:,:,3:4]/255),0,255).astype(np.uint8))
        strip=np.hstack(pics)
        zoom=np.vstack([np.hstack(pics[i:i+2]) for i in (0,2)]).repeat(4,0).repeat(4,1)
        K.png(OUTPUT+'round.png',896,1008,np.vstack((zoom,np.tile(strip,(1,2,1)))).tobytes())





def frames(level):
    base = level.tab("MOBD")[0x3e]
    for kind,(offset,count) in TABLES.items():
        for slot in range(16):
            table = base+offset+4*slot
            start = level.u(table)+4
            assert all(start+4*j in level.ptr for j in range(count))
            assert start+4*count not in level.ptr
            for f in range(count):
                frame = level.u(start+4*f)
                im = level.u(frame+12)
                w,h,v = K.raw_hash(level,im)
                yield (kind,slot,f), (v,w,h,level.u(im+4)&1), frame, im


def pack():
    p = Pack()
    seen = set()
    sheets = {k:load(os.path.join(OUT,"saboteur_"+k+".png"),vivid=1.03,contrast=1.08,blue=1.04) for k in TABLES}
    records = list(frames(p.L))
    for (kind,slot,f),key,frame,im in records:
        if slot%2 or (kind=='idle' and slot%4) or key in seen:
            continue
        seen.add(key)
        d = slot//2
        p.add(kind,62,TABLES[kind][0]+4*slot,d,f,sheets[kind],d,f,(CW,CH),(AX,AY))
    assert set(p.found)=={r[1] for r in records}
    p.save("saboteur")


def review(blob,index,records,level):
    import subprocess
    sand=(207,173,125)
    def tile(data,entry,ox=0,oy=0):
        dx,dy,w,h,o=entry
        a=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        rgb=np.clip(a[:,:,2::-1]+np.array(sand)*(1-a[:,:,3:]/255),0,255)
        out=np.full((128,128,3),sand,np.uint8)
        x,y=(54-4*ox+dx,92-4*oy+dy) if oy else ((128-w)//2,(128-h)//2)
        out[y:y+h,x:x+w]=rgb
        return out

    tiles=np.array([tile(blob,e) for e in index.values()])
    for j in range(0,len(tiles),12):
        grid=np.full((12,128,128,3),sand,np.uint8)
        grid[:len(tiles[j:j+12])]=tiles[j:j+12]
        grid=grid.reshape(3,4,128,128,3).transpose(0,2,1,3,4).reshape(384,512,3)
        K.png(OUTPUT+f'detail{j//12}.png',2048,1536,grid.repeat(4,0).repeat(4,1).tobytes())
    if not os.path.isfile(OUTPUT+'pass1.hds'):
        return
    old=open(OUTPUT+'pass1.hds','rb').read()
    rows=[struct.unpack_from('<4I4iI',old,20+36*i) for i in range(struct.unpack_from('<I',old,12)[0])]
    prev={r[:4]:r[4:] for r in rows}
    assert index.keys()==prev.keys()
    board=np.full((1168,2032,3),sand,np.uint8)
    subprocess.run(['sips','-s','format','bmp',DESIGN+'gameview.png','--out',OUTPUT+'goal.bmp'],check=True)
    ref=np.fromfile(OUTPUT+'goal.bmp',np.uint8,offset=54).reshape(1024,1536,3)[:,:,::-1]
    board[:1024,:1008]=ref[:,:1008]
    for i,d in enumerate((0,4,8,12)):
        key,frame,_=records['idle',d,0]
        ox,oy=struct.unpack_from('<ii',level.d,frame)
        for j,(data,entry) in enumerate(((old,prev[key]),(blob,index[key]))):
            pic=tile(data,entry,ox,oy)
            x=110+508*i+j*148
            board[1032:1160,x:x+128]=pic
        y,x=i//2*512,1008+i%2*512
        board[y:y+512,x:x+512]=pic.repeat(4,0).repeat(4,1)
    K.png(OUTPUT+'comparison.png',2032,1168,board.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',OUTPUT+'comparison.png',
                    '--out',DESIGN+'wasteland.jpg'],check=True)


def check():
    import subprocess
    level = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    blob = open(K.R+"bin/HD/saboteur.hds","rb").read()
    magic,version,scale,n,team = struct.unpack_from("<4s4I",blob)
    assert (magic,version,scale)==(b'KHDS',1,4)
    index = {}
    for j in range(n):
        row = struct.unpack_from("<4I4iI",blob,20+j*36)
        index[row[:4]] = row[4:]
    records = {pos:(key,frame,im) for pos,key,frame,im in frames(level)}
    assert len(index)==n and set(index)=={r[0] for r in records.values()}
    review(blob,index,records,level)
    canvas = np.empty((11*145,4*350,3),np.uint8)
    counts = []
    for row in range(11):
        canvas[row*145:row*145+145] = (199,166,119) if row%2 else (213,181,134)

    def pair(row,col,kind,d,f):
        key,frame,im = records[kind,2*d,f]
        ox,oy = struct.unpack_from("<ii",level.d,frame)
        w,h,p,*_ = level.sprite(im)
        q = np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        x,y = 350*col+84-4*ox,145*row+95-4*oy
        canvas[y:y+4*h,x:x+4*w][q!=0] = palette[q[q!=0]]
        dx,dy,w,h,off = index[key]
        px = np.frombuffer(blob,np.uint8,w*h*4,off).reshape(h,w,4)
        mask = np.frombuffer(blob,np.uint8,w*h,off+4*w*h).reshape(h,w)
        opaque = px[:,:,3]>190
        counts.append((mask[opaque]>128).mean())
        x,y = x+146+dx,y+dy
        bg = canvas[y:y+h,x:x+w]
        assert bg.shape[:2]==(h,w), (row,col,x,y,w,h)
        bg[:] = np.minimum(255,px[:,:,2::-1]+bg*(1-px[:,:,3:]/255))

    for i,kind in enumerate(TABLES):
        for d in range(8):
            pair(i*2+d//4,d%4,kind,d,0)
    for i,d in enumerate((2,5)):
        for f in range(4):
            pair(6+i,f,'aim',d,f)
        for f in range(6):
            j = 6*i+f
            pair(8+j//4,j%4,'run',d,f)
    print(len(records),"references",n,"sprites, team fraction",min(counts),max(counts))
    path = K.R+"art/prototype/out/saboteur_check.png"
    K.png(path,canvas.shape[1],canvas.shape[0],canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                    "--out",DESIGN+"check.jpg"],check=True)


if __name__ == '__main__':
    step = sys.argv[-1]
    if step == 'pack':
        pack()
    elif step == 'all':
        for action in TABLES:
            draw(action)
        pack()
    elif step == 'check':
        check()
    else:
        draw(step)
