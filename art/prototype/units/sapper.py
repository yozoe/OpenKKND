"""Queued Blender steps: preview, idle, throw, run, pack. Check with Blender's Python using check."""
import os, sys, struct
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K

DESIGN = K.R + 'art/design/sapper/'
TABLES = {'idle': (2112, 1), 'throw': (2176, 6), 'run': (2240, 6)}
CELL, ORIGIN = (60, 54), (21, 34)
STEP = sys.argv[-1]
if STEP != 'check':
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


def model(kind, f, d, at, tex):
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
    def section(a,b,profile,center,mode,power=2.3):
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
        X = np.interp(r,rows,center)[:,None] if isinstance(center,list) else center
        col = np.where(v>0,1406-(X-369+x*.88),X+x*.88)
        rgb = tex[r.astype(int)[:,None], col.astype(int)].copy()
        if mode=='face':
            side = tex[r.astype(int)[:,None],(874+y*.89).astype(int)]
            rgb = np.where((abs(u)>.78)[None,:,None],side,rgb)
        if mode=='pants':
            lum = np.clip(rgb.mean(-1),.19,.62)
            rgb = np.clip(lum[...,None]*[.37,1.27,2.52],0,1)
        elif mode=='arm':
            rgb = np.clip(rgb.mean(-1,keepdims=True),.44,.79)*[1.34,.88,.61]
        elif mode=='body':
            rgb *= [1.33,1.12,1.12]
        relief = (rgb.mean(-1)-rgb.mean())*.023
        points = (np.array(a)+(t[...,None]*np.array(b-a))+
                  (x/440+u*relief)[...,None]*np.array(right)+
                  (y/462+v*relief)[...,None]*np.array(depth))
        # Compensate for the steeper sun on bare shoulders without changing relief.
        if mode == "arm":
            rgb *= .91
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

    skin, black = (.89,.56,.37),(.14,.12,.11)
    neck=chest(0,-.02,.53)
    section(chest(0,0,.55),chest(0,0,.075),
            [(122,31,-26,29),(144,73,-40,44),(178,83,-49,54),(222,82,-64,56),
             (270,66,-59,44),(312,67,-61,40),(328,64,-60,39)],369,'body')
    ball(neck,(.067,.071,.107),skin,C)
    section(neck+H@V((0,-.02,.237)),neck+H@V((0,-.02,-.012)),
            [(18,9,-12,12),(23,27,-31,32),(36,35,-40,46),(56,34,-39,46),
             (75,34,-46,42),(87,31,-42,36),(108,24,-44,17),(114,14,-41,-8)],369,'face')
    for s in (-1,1):
        ball(neck+H@V((s*.075,-.019,.091)),(.015,.025,.031),skin,H)
    ball(neck+H@V((0,-.111,.088)),(.014,.022,.021),skin,H)
    ball(pelvis,(.179,.13,.155),(.09,.31,.72),C)
    ball(chest(0,0,.082),(.172,.147,.047),black,C)
    box(chest(0,-.144,.082),(.032,.01,.021),(.53,.40,.22),C)
    box(chest(.163,-.045,.014),(.049,.062,.055),(.41,.26,.15),C)
    def bundle(pos,R):
        for j in (-1,0,1):
            ball(pos+R@V((j*.034,0,0)),(.021,.024,.092),(.88,.18,.10),R)
        box(pos,(.057,.027,.017),black,R)
    bundle(chest(.117,-.124,.007),C)
    for i,s in enumerate((-1,1)):
        hip=pelvis+V((s*.087,0,0))
        knee,foot=ik(hip,p['feet'][i],.432,.444,V((s*.17,-1,.05)))
        section(hip+V((0,0,.065)),knee.lerp(foot,.09),
                [(369,37,-52,51),(415,46,-58,52),(452,53,-52,52),(530,47,-48,51),
                 (566,44,-43,42),(598,37,-38,37)], [321,321,310,303,295,291],'pants')
        section(knee.lerp(hip,.105),foot,
                [(551,35,-36,37),(585,42,-44,43),(632,41,-44,51),(664,37,-39,45),
                 (701,43,-46,44),(731,38,-40,39),(744,27,-32,31)], [295,291,284,282,276,272,272],'pants')
        F=rot(s*.12)@rot(-p['pitch'][i],'X')
        foot.z=max(foot.z,.089+.19*max(0,-p['pitch'][i]))
        ball(foot+F@V((0,0,.052)),(.063,.075,.121),black,F)
        ball(foot+F@V((0,-.07,-.022)),(.071,.139,.062),(.18,.16,.15),F)
        box(foot+F@V((0,-.066,-.071)),(.059,.128,.018),(.08,.07,.064),F)
        sh=chest(s*.189,0,.42)
        delta=(s*.049,-.117 if i else -.235,-.57 if i else -.49)
        if kind=='run':
            swing=s*sw
            delta=(s*.10,-.14+.47*swing,-.42+.21*abs(swing))
        if kind=='throw' and f<5:
            delta=([(-.12,.37,.11),(-.09,.33,.47),(-.03,-.27,.56),(.28,-.51,-.26),(.28,-.51,-.26)],
                   [(.06,-.58,.06),(.08,-.54,-.23),(.14,-.31,-.46),(.12,.36,-.44),(.12,.36,-.44)])[i][f]
        el,hand=ik(sh,sh+V(delta),.314,.325,V((s*.65,.54,-.86)))
        section(sh.lerp(el,-.24),el.lerp(sh,-.13),
                [(150,13,-17,17),(166,33,-36,36),(195,36,-40,40),(226,29,-34,34),
                 (248,25,-26,26),(265,17,-19,19)], [297,286,269,249,230,216],'arm')
        section(el.lerp(hand,-.1),hand,
                [(245,18,-17,17),(269,26,-27,27),(294,24,-23,23),(334,17,-16,16),(363,15,-16,16)],
                [231,211,194,159,139],'arm')
        ball(hand,(.047,.055,.052),skin)
        ball(hand+V((-s*.032,-.024,.016)),(.023,.031,.027),skin)
        if kind=='throw' and i==0 and f<3:
            bundle(hand+V((0,-.033,.03)),rot(-.41,'Y'))
    coloured_mesh('Sapper',np.array(verts)*(.81,.85,.85),faces,linear(np.array(colors)),cloth_material('paint',.79),W)


def draw(step):
    sc=reset()
    short_shadows()
    tex=texture()
    preview=step=='preview'
    poses=[('idle',0),('throw',1),('throw',3),('run',0)] if preview else [(step,f) for f in range(TABLES[step][1])]
    dirs=[0,2,3,4] if preview else range(8)
    w,h=CELL
    for row,(kind,f) in enumerate(poses):
        for col,d in enumerate(dirs):
            model(kind,f,d,ground(col*w+ORIGIN[0],row*h+ORIGIN[1]),tex)
    W,H=len(dirs)*w,len(poses)*h
    mesh_object('ground',[(-20,-H*PX/SE-20,0),(W*PX+20,-H*PX/SE-20,0),
                          (W*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,W,H,4)
    render(sc,'sapper_'+step+'.png',6 if preview else 24,transparent=True)


def pack():
    p=Pack()
    for kind,(offset,count) in TABLES.items():
        sheet=load(os.path.join(OUT,'sapper_'+kind+'.png'),vivid=1.16,contrast=1.14)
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


if STEP=='pack':
    pack()
elif STEP!='check':
    draw(STEP)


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


if STEP=='check':
    check()
