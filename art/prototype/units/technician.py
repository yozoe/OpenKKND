"""Survivors technician. Queue steps: preview, idle, run, pack, check, all."""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

BASE = K.R + 'art/design/technician/'
OUT = K.R + 'art/prototype/out/technician_'
TABLES = {'idle': (960, 1), 'run': (1088, 6)}
CW, CH, AX, AY = 56, 52, 21, 29


def model(run, f):
    # Sheet rows measured from the top. Profiles give half width, depth and
    # front/back centre relative to the ankle axis in the side view.
    V = Vector
    vertices, faces, colors = [], [], []
    blue, pants = (.163,.346,.693),(.155,.325,.671)
    skin, wrap = (.644,.503,.379),(.705,.604,.462)
    steel, edge = (.362,.312,.279),(.504,.444,.397)
    rust, hide, rubber = (.46,.347,.25),(.465,.375,.295),(.205,.20,.19)

    ochre = (.77,.647,.245)
    boot_brown, boot_black = (.445,.355,.27),(.29,.27,.245)

    def tube(profile, at, rot, color, projection=None, power=2.3, rag=False):
        p = np.array(profile)
        n = 32 if projection else 12
        rows = np.unique(np.r_[np.arange(p[0,0],p[-1,0],4),p[:,0]]) if projection else p[:,0]
        x,y,cy = [np.interp(rows,p[:,0],q)[:,None] for q in p.T[1:]]
        c,s = superellipse(n,power)
        X,Y = x*c,y*s+cy
        R = np.broadcast_to(rows[:,None],X.shape).copy().astype(float)
        rgb = np.broadcast_to(color,(*X.shape,3)).copy().astype(float)
        angle = np.arange(n)*math.tau/n
        if projection:
            front,back,y0,y1 = projection
            t = (R-rows[0])/(rows[-1]-rows[0])
            col = np.where(s<0,front+X*1.08,back-X*1.08)
            r,g,b = tex[(y0+t*(y1-y0)).astype(int),col.astype(int)].transpose(2,0,1)
            if color in (blue,pants):
                folds = np.sin(6*angle+R*.13+1.6*np.sin(3*angle))
                ridges = .06*folds+.03*np.cos(.27*R+3*angle)
                X *= 1+ridges
                Y *= 1+ridges
                gain = np.where(b>1.16*r,np.clip((b/.39)**1.55,.39,1.68),.89)
                gain *= 1+.24*folds
                # Creases and repairs in local sheet coordinates follow the cloth.
                if front==356:
                    gain[(abs(X)>49)&(R>161)&(R<226)] *= .38
                    gain[abs(R-270+.26*X)<10] *= .31
                    gain[(R>338)&(abs(X)<25)] *= .29
                    patch = (abs(X-32)<19)&(abs(R-206+.23*X)<20)&(Y<0)
                elif front in (289,425):
                    gain[(R<371)&(X*np.sign(front-357)<-9)] *= .33
                    gain[abs(R-487+.33*X)<12] *= .32
                    patch = (abs(X-6)<22)&(abs(R-458+.27*X)<22)&(Y<0)&(front==425)
                    if front==289:
                        oil = ((X+9)/27)**2+((R-430+.5*X)/39)**2 < 1+.21*np.sin(.24*R)
                        rgb[oil&(Y<6)] = (.045,.064,.098)
                else:
                    patch = np.zeros_like(X,dtype=bool)
                rgb[patch] = (.337,.498,.69)
                gain[patch] = 1.13
                gain[:,[0,16]] *= .36
                gain = .93*(gain/.93)**.55        # worn cotton: strong contrast looks like satin
                if rag:
                    if color==pants:
                        R[-1] += 7+16*np.sin(angle*5)+8*np.sin(angle*9)
                    else:
                        R[-1] += 11*np.sin(angle*5)+6*np.sin(angle*9)
                    gain[-1] *= .3
            elif color==skin:
                gain = np.clip((g/.42)**1.4,.37,1.14)
                gain[t<.67] *= .40
            else:
                gain = np.clip((g/.60)**2,.35,1.07)
                gain[np.abs(angle[None,:]-1.3-.23*np.sin(R*.21))<.104] *= .38
                gain[np.cos(angle*5+R*.064)>.94] *= .51
                X *= 1+.046*np.sin(angle*4+R*.1)
            rgb *= gain[...,None]
        else:
            rgb *= (1+.09*np.cos(angle*3+R*.17))[...,None]
            if color==skin and rows[-1]==102:
                rgb[np.cos(angle*2+R*.06)>.32] *= .48
            if color==ochre:
                rgb *= (.77+.21*np.sin(angle*4+.36*R))[...,None]
                rgb[-2:] *= .48
        # Keep the cloth dye independent of the sun-bleached leather and skin.
        if color in (skin,hide,wrap,rust,steel,edge,boot_brown,boot_black):
            rgb *= 1.105
        points = np.stack((X,Y,p[0,0]-R),-1).reshape(-1,3)
        offset = len(vertices)
        vertices.extend(points/414 @ np.array(rot).T + np.array(at))
        colors.extend(rgb.reshape(-1,3))
        faces.extend(tuple(offset+i for i in reversed(q)) for q in grid_faces(len(rows),n))

    def limb(a,b,profile,color,projection=None,rag=False):
        z = (a-b).normalized()
        x = V((1,0,0)) if abs(z.x)<.96 else V((0,1,0))
        y = z.cross(x).normalized()
        rot = Matrix((y.cross(z),y,z)).transposed()
        scale = (b-a).length*414/(profile[-1][0]-profile[0][0])
        tube(profile,a,rot @ Matrix.Diagonal((1,1,scale)),color,projection,rag=rag)

    def bar(a,b,w,col,h=None):
        h = h or w
        rot = (a-b).to_track_quat('Z','Y').to_matrix()
        length = (a-b).length*414
        tube([(0,w*.82,h*.82,0),(.1*length,w,h,0),(.9*length,w,h,0),
              (length,w*.82,h*.82,0)],a,rot,col,None,5 if w!=h else 2)

    phase = f*math.pi/3
    swing = math.cos(phase) if run else 0
    pel = V((0,0,.775+.031*math.cos(2*phase) if run else .846))
    chest = Matrix.Rotation(-.22*swing,3,'Z') @ Matrix.Rotation(.29 if run else .035,3,'X')
    def body(x,row,y=0):
        return pel+chest @ V((x/414,y/414,(355-row)/414))
    # Repaired sleeveless suit and high folded collar.
    tube([(104,30,31,0),(127,65,47,0),(145,88,56,0),(185,82,60,-3),
          (231,68,52,0),(260,76,58,1),(284,71,56,0),(309,77,55,0),
          (350,75,54,0),(377,54,39,0)],body(0,104),chest,blue,(356,1416,115,458))
    tube([(101,43,43,1),(116,55,55,2),(134,93,61,0),(145,89,55,0)],
         body(0,101),chest,blue,(358,1416,112,155))
    tube([(278,74,58,0),(282,78,61,0),(304,78,61,0),(308,74,58,0)],body(0,278),chest,hide)
    bar(body(-14,291,-61),body(14,291,-61),5,edge,11)
    for a,b in zip([(-53,119,-29),(-40,158,-67),(6,226,-70)],
                   [(-40,158,-67),(6,226,-70),(55,293,-53)]):
        bar(body(*a),body(*b),12,hide,10)
    # Head with a sunken face under the brim.
    head = Matrix.Rotation(.055 if run else 0,3,'X')
    neck = body(0,110)
    def hat(x,row,y=0):
        return neck+head @ V((x/414,(y-21)/414,(110-row)/414))
    tube([(47,32,37,0),(68,36,40,-3),(90,30,36,-7),(112,20,30,-9),
          (130,22,24,0)],hat(0,47),head,skin,(358,1416,65,159))
    bar(hat(0,72,-43),hat(0,89,-50),6,(.46,.32,.245))
    tube([(13,9,10,0),(16,21,25,0),(24,31,34,0),(36,38,42,0),(56,40,46,0)],
         hat(0,13),head,ochre,(357,1416,11,70))
    tube([(48,41,47,0),(55,46,56,-4),(59,47,57,-4),(62,43,54,-4)],hat(0,48),head,ochre)
    tube([(39,39,45,0),(42,41,47,0),(51,42,48,0)],hat(0,39),head,rubber)
    bar(hat(-18,31,-30),hat(-18,31,-54),12,steel)
    bar(hat(-18,31,-53),hat(-18,31,-56),8,(.35,.335,.265))
    bar(hat(15,47,-39),hat(15,47,-56),13,rubber)
    bar(hat(15,47,-55),hat(15,47,-58),10,(.074,.063,.054))

    # Bundled cable in the shoulder plane. The tread bridges the loops.
    def loop(x,a):
        return body(x,184-82*math.cos(a),66*math.sin(a))
    for x in (-61,-76,-91,-106):
        for j in range(20):
            bar(loop(x,(j-.08)*math.pi/10),loop(x,(j+1.08)*math.pi/10),8,rubber if x in (-61,-91) else (.33,.32,.31))
    for j in range(6):
        bar(loop(-104,-.29*j),loop(-104,-.29*(j+1)),13,(.325,.315,.30),15)
    for a in (-1.19,.41,1.45):
        bar(loop(-117,a),loop(-58,a),10,(.52,.445,.36),6)
    # Pipe wrench, open jaw and sliding collar.
    def jaw(u,t,y=70):
        return body(51-.34*t+.94*u,310-.772*t-.36*u,y)
    bar(jaw(0,0),jaw(0,299),12,rust,9)
    bar(jaw(0,28,80),jaw(0,238,80),4,hide)
    bar(jaw(-10,236),jaw(37,236),12,rust,10)
    bar(jaw(-8,236),jaw(-8,304),9,steel)
    bar(jaw(-15,304),jaw(39,304),12,rust,12)
    bar(jaw(-15,294),jaw(38,294),6,steel)
    for t in (66,198):
        bar(jaw(-18,t),jaw(18,t),14,hide,7)
    # Blanket, canteen and open tool pouch.
    bar(body(-58,313,79),body(83,313,79),36,(.156,.273,.48))
    bar(body(-53,345,58),body(76,345,58),10,rubber)
    bar(body(80,313,79),body(86,313,79),27,(.16,.22,.38))
    bar(body(85,313,79),body(88,313,79),17,blue)
    for x in (-31,48):
        bar(body(x,313,79),body(x+13,313,79),39,hide)
    bar(body(75,299,-24),body(81,359,-28),19,(.46,.36,.255))
    bar(body(75,287,-24),body(75,304,-24),10,steel)
    bar(body(-68,309,-42),body(-77,399,-43),36,hide,22)
    for x in (-84,-59):
        bar(body(x,294,-58),body(x+4,356,-59),7,edge)
        bar(body(x,293,-58),body(x,308,-58),12,steel)
    bar(body(-68,344,-64),body(-78,388,-65),31,(.42,.31,.21),6)
    for i,sg in enumerate((-1,1)):
        shoulder = body(sg*94,165,2)
        sw = sg*swing
        elbow = shoulder+V((sg*.055,-.17*sw+.043 if run else .035,-.20 if run else -.265))
        hand = elbow+V((-sg*.025,-.188 if run else -.105,.15*sw-.093 if run else -.219))
        upper = (elbow-shoulder).normalized()
        fore = (hand-elbow).normalized()
        limb(shoulder-upper*.061,elbow+upper*.036,
             [(0,10,13,0),(13,24,26,0),(36,30,34,0),(57,28,29,0),
              (88,24,27,0),(115,20,20,0),(133,10,11,0)],skin)
        limb(elbow-fore*.035,hand,
             [(0,13,13,0),(16,21,21,0),(40,24,24,0),(75,17,18,0),(102,15,15,0)],skin)
        limb(hand-fore*.045,hand+fore*.091,
             [(0,20,21,0),(9,21,22,0),(13,17,18,0),(29,21,25,0),(46,19,22,0),(55,9,12,0)],(.258,.227,.205))
        def band(a,b,t,r,c,width=.12):
            bar(a.lerp(b,t),a.lerp(b,t+width),r,c)
        if sg<0:
            for j in range(3):
                band(shoulder,elbow,.37+j*.12,31-j,wrap if j!=1 else (.59,.49,.39),.145)
        else:
            outer = V((.076,-.018,0))
            for a,b in ((shoulder,elbow),(elbow,hand)):
                for t in (.26,.70):
                    band(a,b,t,30 if a==shoulder else 25,steel,.16)
                bar(a.lerp(b,.29)+outer, b+outer,11,edge,9)
            bar(elbow+outer,elbow+outer*1.45,20,steel)
            bar(elbow+outer*1.4,elbow+outer*1.58,9,edge)
            bar(elbow+outer,hand-fore*.04+outer*.75,15,steel,12)
            # Remnant of blue paint inside the raised steel rim.
            bar(elbow+fore*.048+outer*1.46,hand-fore*.065+outer*1.24,10,(.215,.34,.56),8)
            tube([(121,13,22,0),(134,25,35,0),(149,24,37,0),(158,17,29,0)],
                 body(83,121),chest,blue,(432,1340,143,177),rag=True)
        hip = pel+V((sg*.089,0,0))
        # Six sampled foot positions, staggered by half a stride.
        j = (f+3*i)%6
        if run:
            y,z,pitch = [(-.36,.121,0),(-.025,.115,0),(.335,.209,.59),
                         (.47,.366,1.14),(.24,.485,1.21),(-.19,.312,.26)][j]
        else:
            y,z,pitch = -sg*.035,.115,0
        ankle = V((sg*(.092 if run else .143),y,z))
        knee,_ = ik(hip,ankle,.381,.377,V((sg*.09,-1,0)))
        thigh = (knee-hip).normalized()
        calf = (ankle-knee).normalized()
        limb(hip-thigh*.072,knee+thigh*.055,
             [(329,33,41,0),(357,42,48,0),(390,43,46,0),(447,39,41,0),
              (472,39,37,0),(498,36,36,0),(516,34,34,0)],pants,
             (357+sg*68,1416-sg*68,400,597),sg<0)
        if sg<0:
            limb(knee-calf*.04,ankle,[(0,26,27,0),(40,28,30,0),(90,20,22,0)],skin)
            for j in range(6):
                band(knee,ankle,.16+j*.118,30-j,wrap if j%2 else (.425,.354,.266),.131)
        else:
            limb(knee-calf*.07,ankle,[(0,29,31,0),(27,39,39,0),
                 (58,32,31,2),(80,37,39,1),(107,26,28,0),(154,23,24,0)],
                 pants,(429,1332,550,780))
            for t in (.58,.79):
                band(knee,ankle,t,30,hide)
        boot = boot_brown if sg<0 else boot_black
        band(knee,ankle,.84,26,boot,.23)
        foot = Matrix.Rotation(sg*.10,3,'Z') @ Matrix.Rotation(pitch,3,'X')
        tube([(639,21,25,0),(660,24,32,-4),(675,27,50,-18),(684,29,60,-25),
              (695,31,61,-25),(705,31,61,-25)],ankle+foot@V((0,0,.044)),foot,boot,None,3)
        tube([(0,31,60,-25),(8,32,62,-25),(11,30,59,-25)],
             ankle+foot@V((0,0,-.089)),foot,rubber,None,3)
    return np.array(vertices)*(.96,.95,.93),faces,linear(np.clip(colors,0,1))


def draw(step):
    global tex
    sc = reset()
    short_shadows()
    im = bpy.data.images.load(BASE+'turnaround.png')
    tex = np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    tex = tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    # Matte fabric and skin under the steeper sun. Keep the hard hat saturated.
    workwear = cloth_material('workwear',.82)
    workwear.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .068
    preview = step=='preview'
    rows = [('idle',0),('run',0),('run',2)] if preview else [(step,i) for i in range(TABLES[step][1])]
    dirs = [0,2,4,5] if preview else range(8)
    for row,(kind,f) in enumerate(rows):
        v,faces,rgb = model(kind=='run',f)
        for col,d in enumerate(dirs):
            pos = ground(col*CW+AX,row*CH+AY+(4 if kind=='idle' else 1))
            W = Matrix.Translation(pos) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(METER,4)
            coloured_mesh('technician',v,faces,rgb,workwear,W)
    w,h = len(dirs)*CW,len(rows)*CH
    mesh_object('ground',[(-20,-h,0),(w,-h,0),(w,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,'technician_'+step+'.png',12 if preview else 32,transparent=True)


def pack():
    from hdpack import Pack, load
    p = Pack()
    for kind,(off,count) in TABLES.items():
        # Include desaturated cobalt at seams and on the faded blanket.
        sheet = load(OUT+kind+'.png',vivid=1.04,contrast=1.04,blue=0.)
        # Use the cardinal view first where adjacent headings share a key.
        for d in (0,2,4,6,1,3,5,7):
            for f in range(count):
                p.add(kind,78,off+d*8,d,f,sheet,d,f,(CW,CH),(AX,AY))
    p.save('technician')


def check():
    import numpy as np
    import subprocess
    L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    data = open(K.R+'bin/HD/technician.hds','rb').read()
    magic,version,scale,count,_ = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    records = {}
    for i in range(count):
        rec = struct.unpack_from('<4I4iI',data,20+36*i)
        records[rec[:4]] = rec[4:]
    used = set()
    def pair(off,d,f):
        p = L.u(L.u(L.tab('MOBD')[78]+off+d*8)+4+4*f)
        x,y = struct.unpack_from('<ii',L.d,p)
        im = L.u(p+12)
        w,h,b,flags,_ = L.sprite(im)
        key = (K.raw_hash(L,im)[2],w,h,flags&1)
        used.add(key)
        dx,dy,W,H,o = records[key]
        a = np.frombuffer(data,np.uint8,W*H*4,o).reshape(H,W,4)
        mask = np.frombuffer(data,np.uint8,W*H,o+W*H*4).reshape(H,W)
        assert ((mask>128)&(a[:,:,3]>150)).sum()>100
        tile = np.full((154,320,3),(199,164,116),np.uint8)
        idx = np.frombuffer(b,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        X,Y = 66-x*4,100-y*4
        tile[Y:Y+h*4,X:X+w*4][idx!=0] = pal[idx[idx!=0]]
        X,Y = X+136+dx,Y+dy
        assert X>=0 and Y>=0 and X+W<=320 and Y+H<=154,(d,f,X,Y,W,H)
        bg = tile[Y:Y+H,X:X+W]
        bg[:] = np.clip(a[:,:,2::-1]+bg*(1-a[:,:,3:]/255),0,255)
        return tile
    rows = []
    for off,n in TABLES.values():
        for f in range(n):
            tiles = [pair(off,d,f) for d in range(8)]
            if not f:
                rows.extend([tiles[:4],tiles[4:]])
    for d in (2,5):
        tiles = [pair(1088,d,f) for f in range(6)]
        rows.extend([tiles[:3],tiles[3:]])
    for off,n in TABLES.values():
        for slot in range(16):
            seq = L.u(L.tab('MOBD')[78]+off+4*slot)
            assert seq+4*(n+1) not in L.ptr
            for i in range(n):
                im = L.u(L.u(seq+4+4*i)+12)
                w,h,v = K.raw_hash(L,im)
                assert (v,w,h,L.u(im+4)&1) in used
    assert len(used)==count
    sheet = np.full((154*len(rows),1280,3),(199,164,116),np.uint8)
    for i,row in enumerate(rows):
        sheet[154*i:154*(i+1),:320*len(row)] = np.concatenate(row,axis=1)
    K.png(OUT+'check.png',1280,len(sheet),sheet.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    OUT+'check.png','--out',BASE+'check.jpg'],check=True)
    print(count,'unique images verified')
    # Compare the decoded sprites, aligned to the original frame origin.
    def read_rgb(path,w,h):
        subprocess.run(['sips','-s','format','bmp',path,'--out',OUT+'rgb.bmp'],
                       check=True,stdout=subprocess.DEVNULL)
        b = open(OUT+'rgb.bmp','rb').read()
        offset = struct.unpack_from('<I',b,10)[0]
        a = np.frombuffer(b,np.uint8,offset=offset).reshape(h,w,-1)
        return (a[::-1] if struct.unpack_from('<i',b,22)[0]>0 else a)[:,:,2::-1]

    def save(name,a):
        K.png(OUT+name+'.png',a.shape[1],a.shape[0],a.tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                        OUT+name+'.png','--out',BASE+name+'.jpg'],check=True,
                       stdout=subprocess.DEVNULL)

    def strip(off,f,dirs):
        return np.concatenate([pair(off,d,f)[6:134,148:276] for d in dirs],axis=1)

    board = np.full((1180,2560,3),(199,164,116),np.uint8)
    board[:1024,:1536] = read_rgb(BASE+'gameview.png',1536,1024)
    for i,dirs in enumerate(((0,2),(4,5))):
        board[512*i:512*i+512,1536:] = strip(1088,1,dirs).repeat(4,0).repeat(4,1)
    for j in range(7):
        row = strip(960 if not j else 1088,max(0,j-1),range(8))
        K.png(OUT+'audit%d.png'%j,4096,512,row.repeat(4,0).repeat(4,1).tobytes())
    m = []
    for dx,dy,w,h,o in records.values():
        pixels = np.frombuffer(data,np.uint8,w*h*5,o)
        solid = pixels[3:w*h*4:4]>242
        m.append((pixels[w*h*4:][solid]>128))
    print('team coverage',np.concatenate(m).mean())
    old = OUT+'pass1.hds'
    if os.path.exists(old):
        board[1038:1166,1376:2400] = strip(1088,1,range(8))
        data = open(old,'rb').read()
        before = [struct.unpack_from('<4I4iI',data,20+36*i) for i in range(count)]
        assert list(records)==[q[:4] for q in before]
        records = {q[:4]:q[4:] for q in before}
        board[1038:1166,160:1184] = strip(1088,1,range(8))
        save('wasteland',board)
        previous = read_rgb(OUT+'pass1.jpg',1280,len(sheet))
        K.png(OUT+'both.png',2560,len(sheet),np.concatenate([previous,sheet],1).tobytes())



if __name__=='__main__':
    step = sys.argv[-1]
    if step=='pack':
        pack()
    elif step=='check':
        check()
    else:
        from common import reset, short_shadows, bpy, np, Vector, math, ground, METER, mesh_object, camera, render
        from mathutils import Matrix
        from rifleman import superellipse, grid_faces, linear, coloured_mesh, cloth_material
        from soldier import ik
        if step=='all':
            for kind in TABLES:
                draw(kind)
            pack()
        else:
            draw(step)
