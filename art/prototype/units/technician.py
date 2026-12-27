"""Survivors technician. Queue steps: preview, idle, run, pack, check."""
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
    blue, skin = (.11,.48,.99), (.84,.515,.345)
    def tube(profile, at, rot, color, projection=None, power=2.3):
        profile = np.array(profile)
        rows = np.unique(np.r_[np.arange(profile[0,0],profile[-1,0],3),profile[:,0]])
        x,y,cy = [np.interp(rows,profile[:,0],q)[:,None] for q in profile.T[1:]]
        n = 32
        c,s = superellipse(n,power)
        X,Y = x*c, y*s+cy
        R = np.broadcast_to(rows[:,None],X.shape)
        points = np.stack((X,Y,profile[0,0]-R),-1).reshape(-1,3)
        verts = (points/414) @ np.array(rot).T + np.array(at)
        rgb = np.tile(color,(len(points),1))
        if projection:
            front,back = projection
            col = np.where(s<0,front+.91*X,back-.91*X)
            rgb = tex[R.astype(int),col.astype(int)].reshape(-1,3).copy()
            # At the tapered knees and inner thighs the sheet can show
            # background between the legs. Extend the cloth to the seam.
            if profile[0,0] in (329,477):
                outside = rgb.min(1)>.49
                rgb[outside] = np.where(R.flatten()[outside,None]>=547, (.14,.32,.68), (.23,.21,.20))
            elif profile[0,0] in (102,282):
                outside = rgb.min(1)>.63
                rgb[outside] = (.13,.31,.69)
            team = rgb[:,2] > rgb[:,0]*1.22
            rgb[team] = np.minimum(1,rgb[team]*[.69,1.65,1.5])
            rgb[~team] *= 1.13
        offset = len(vertices)
        vertices.extend(verts)
        colors.extend(rgb)
        faces.extend(tuple(offset+i for i in reversed(q)) for q in grid_faces(len(rows),n))

    def limb(a,b,profile,color,projection=None):
        # Keep the painted front facing forward as the joint flexes.
        z = (a-b).normalized()
        x = V((1,0,0))
        y = z.cross(x).normalized()
        rot = Matrix((y.cross(z),y,z)).transposed()
        start,end = profile[0][0],profile[-1][0]
        scale = (b-a).length*414/(end-start)
        tube(profile,a,rot @ Matrix.Diagonal((1,1,scale)),color,projection)

    phase = f*math.pi/3
    swing = math.cos(phase) if run else 0
    pel = V((0,0,.775+.031*math.cos(2*phase) if run else .846))
    chest = Matrix.Rotation(-.22*swing,3,'Z') @ Matrix.Rotation(.29 if run else .035,3,'X')
    def body(x,row,y=0):
        return pel+chest @ V((x/414,y/414,(355-row)/414))
    tube([(102,28,28,3),(117,36,35,3),(135,75,48,1),(158,73,52,0),
          (195,71,57,-3),(242,58,45,-3),(269,61,46,0),(283,60,47,0),
          (289,70,51,0),(307,70,52,0),(313,67,48,0),(350,72,51,2),(377,54,39,0)],
         body(0,102),chest,blue,(517,1654))
    head = Matrix.Rotation(.055 if run else 0,3,'X')
    neck = body(0,110)
    def skull(row):
        return neck+head @ V((0,-.012,(110-row)/414))
    tube([(47,29,35,0),(64,35,40,-3),(83,32,38,-6),(97,27,34,-9),
          (110,23,30,-9),(119,21,22,0)],skull(47),head,skin,(517,1654))
    tube([(14,6,9,0),(17,16,22,0),(24,26,31,0),(35,32,38,0),(52,35,42,0),
          (55,35,42,0)],skull(14),head,(1,.65,.025))
    tube([(48,35,42,0),(54,40,51,-5),(59,41,53,-6),(62,38,50,-6)],
         skull(48),head,(1,.46,.035))
    tube([(13,6,12,0),(18,7,26,0),(29,7,36,0),(46,7,42,0)],skull(13),head,(1,.79,.04))
    for i,sg in enumerate((-1,1)):
        tube([(282,15,17,0),(287,21,23,0),(307,21,23,0),(311,19,21,0),(332,18,21,0)],
             body(sg*62,282,-31),chest,blue,(517+sg*62,1654-sg*62),4)
        shoulder = body(sg*79,165,2)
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
             [(0,20,21,0),(9,21,22,0),(13,17,18,0),(29,21,25,0),(46,19,22,0),(55,9,12,0)],blue)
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
        def leg(a,b,prof,dx):
            limb(a,b,prof,blue,(517+sg*dx,1654-sg*dx))
        leg(hip+V((0,0,.062)),knee+(knee-hip).normalized()*.055,
            [(329,31,39,0),(357,39,47,0),(390,40,43,0),(447,36,37,0),
             (472,30,33,0),(498,27,27,0),(516,18,20,0)],47)
        leg(knee-(ankle-knee).normalized()*.051,ankle+V((0,0,-.02)),
            [(477,22,23,0),(499,29,31,0),(522,32,34,1),(545,29,32,2),
             (551,32,34,2),(580,29,32,3),(618,24,25,0),(641,26,28,0),(659,23,25,0)],64)
        foot = Matrix.Rotation(sg*.10,3,'Z') @ Matrix.Rotation(pitch,3,'X')
        tube([(639,21,25,0),(660,24,32,-4),(675,27,50,-18),(684,29,60,-25),
              (695,31,61,-25),(705,31,61,-25)],ankle+foot@V((0,0,.044)),foot,(.21,.19,.17),None,3)
    return np.array(vertices)*(.96,.95,.93),faces,linear(np.clip(colors,0,1))


def draw(step):
    global tex
    sc = reset()
    short_shadows()
    im = bpy.data.images.load(BASE+'turnaround.png')
    tex = np.empty(724*2172*4,np.float32)
    im.pixels.foreach_get(tex)
    tex = tex.reshape(724,2172,4)[::-1,:,:3]
    # Matte fabric and skin under the steeper sun. Keep the hard hat saturated.
    workwear = cloth_material('workwear',.82)
    workwear.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .16
    preview = step=='preview'
    rows = [('idle',0),('run',0),('run',2)] if preview else [(step,i) for i in range(TABLES[step][1])]
    dirs = [0,2,3,4] if preview else range(8)
    for row,(kind,f) in enumerate(rows):
        v,faces,rgb = model(kind=='run',f)
        for col,d in enumerate(dirs):
            pos = ground(col*CW+AX,row*CH+AY+(4 if kind=='idle' else 1))
            W = Matrix.Translation(pos) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(METER,4)
            coloured_mesh('technician',v,faces,rgb,workwear,W)
    w,h = len(dirs)*CW,len(rows)*CH
    mesh_object('ground',[(-20,-h,0),(w,-h,0),(w,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,'technician_'+step+'.png',8 if preview else 32,transparent=True)


def pack():
    from hdpack import Pack, load
    p = Pack()
    for kind,(off,count) in TABLES.items():
        sheet = load(OUT+kind+'.png',vivid=1.12,contrast=1.14)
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
    assert len(used)==count
    sheet = np.full((154*len(rows),1280,3),(199,164,116),np.uint8)
    for i,row in enumerate(rows):
        sheet[154*i:154*(i+1),:320*len(row)] = np.concatenate(row,axis=1)
    K.png(OUT+'check.png',1280,len(sheet),sheet.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    OUT+'check.png','--out',BASE+'check.jpg'],check=True)
    print(count,'unique images verified')


if __name__=='__main__':
    step = sys.argv[-1]
    if step=='pack':
        pack()
    elif step=='check':
        check()
    else:
        from common import *
        from rifleman import superellipse, grid_faces, linear, coloured_mesh, cloth_material
        from soldier import ik
        draw(step)
