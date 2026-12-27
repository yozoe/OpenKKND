"""Dire wolf fall. Run reference/check with Blender's Python, render/pack via the queue."""
import sys
import struct
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent)]
import numpy as np
import kknd_assets as K

NAME = 'dire_wolf_death'
DESIGN = HERE.parents[1] / 'design' / NAME
HD = Path(K.R) / 'bin/HD'
OUT = HERE.parent / 'out'
TABLES = [(0x4c0, 0, 5), (0x528, 1, 6)]
CELL = (72, 60)
ANCHOR = (36, 29)


def frames(level):
    base = level.tab('MOBD')[19]
    for row, (table, first, count) in enumerate(TABLES):
        for col in range(count):
            f = col + first
            slot = table + 4 + 4*f
            frame = level.u(base + slot)
            origin = struct.unpack_from('<ii', level.d, frame)
            image = level.u(frame+12)
            w, h, v = K.raw_hash(level, image)
            yield row, col, slot, f, origin, image, (v, w, h, level.u(image+4)&1)


def label(tile, string):
    font = dict(zip('0123456789xcdfe ', [
        '75557','26227','71747','71717','55711','74717','74757','71111',
        '75757','75717','05250','74447','65556','74644','74747','00000']))
    for j, char in enumerate(string):
        for i, bits in enumerate(font[char]):
            for k in range(3):
                if int(bits)&(4>>k):
                    x,y = 9+12*j+k*3,8+i*3
                    tile[y:y+3,x:x+3] = (66,45,29)


def reference():
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    canvas = np.full((4*320,3*392,3), (218,185,137), np.uint8)
    for row,col,slot,f,(ox,oy),im,(_,w,h,_) in frames(level):
        j = row*6+col
        top,left = j//3*320,j%3*392
        tile = canvas[top:top+320,left:left+392]
        if j%2:
            tile[:] = (206,170,123)
        label(tile, f'0x{slot:x}  f{f}')
        x,y = 196-8*ox, 160-8*oy
        a = np.frombuffer(level.sprite(im)[2],np.uint8).reshape(h,w).repeat(8,0).repeat(8,1)
        tile[y:y+8*h,x:x+8*w][a>0] = pal[a[a>0]]
    K.png(str(DESIGN/'original.png'),1176,1280,canvas.tobytes())


if __name__ == '__main__' and sys.argv[-1]=='reference':
    reference()


def rotation(axis, degrees):
    a = np.deg2rad(degrees)
    i, j = (axis+1)%3, (axis+2)%3
    m = np.eye(3)
    m[i,i] = m[j,j] = np.cos(a)
    m[i,j],m[j,i] = -np.sin(a),np.sin(a)
    return m


def pose(mesh, name, step, mirror):
    # The builder keeps one vertex array per primitive. Bind them before
    # Mesh.out joins them, retaining the live unit's geometry and colours.
    v = mesh.v
    def move(start, end, pivot, target, basis):
        for p in v[start:end]:
            p[:] = (p-pivot) @ basis.T + target

    def screen(x,y,z):
        return np.array([x,(-y-z*.64278761)/.76604444,z])

    def joint(i):
        return v[i].mean(0)

    def link(i, a, b, u, w, extra=0):
        # Aim a joint-to-joint segment and keep the end caps round.
        d, e = b-a, w-u
        scale = np.linalg.norm(e)/np.linalg.norm(d)
        d,e = d/np.linalg.norm(d),e/np.linalg.norm(e)
        x,y,z = np.cross(d,e)
        k = np.array([[0,-z,y],[z,0,-x],[-y,x,0]])
        r = np.eye(3)+k+k@k/(1+np.dot(d,e))
        move(i,i+1,a,u,r@(np.eye(3)+(scale-1)*np.outer(d,d)))
        move(i+1,i+2,a,u,r)
        move(i+2,i+3+extra,b,w,r)
        return r

    def pick(*values):
        return values[step]

    # Chest centre in projected pixels, yaw, nose pitch, roll onto flank.
    x,y,z,yaw,pitch,roll = pick(
        (-.5,1,13,137,-1,0), (-4,1,11,116,-9,12),
        (-6,1.7,9,105,-6,32), (-6.3,4.6,6.1,102,-5,64),
        (-6.3,6.2,5.2,99,-2,77), (-6.3,6.5,5.1,99,-2,81))
    center = screen(x,y,z)
    body = rotation(2,yaw)@rotation(0,pitch)@rotation(1,roll)
    body = body@np.diag([1,pick(.85,.91,.94,.94,.94,.94),1])
    def local(p):
        return center + body@(np.array(p)-[0,0,14])

    head = body@rotation(0,pick(-6,-6,33,18,4,1))@rotation(2,pick(0,8,14,20,15,15))
    if name=='plates':
        assert len(v)==18
        move(0,7,[0,9,15],local([0,9,15]),head)
        # The rifle slips free, turns in the air and lands below the wolf.
        gx,gy,gz,az,el = pick((-6,-5.5,27,121,1),(-9,-9,25,57,23),
                               (-9,-9,28,-39,78),(-8,-5,20,-44,17),
                               (-7,2,16,-137,6),(-6,12.9,.69,-121,0))
        gun = rotation(2,az)@rotation(0,el)
        move(7,None,[-1.15,6.6,27.8],screen(gx,gy,gz),gun)
    else:
        assert len(v)==395,len(v)
        move(0,92,[0,0,14],center,body)
        tail = body@rotation(2,pick(-18,17,23,59,78,78))@rotation(0,-28)
        move(92,120,[0,-6,15],local([0,-6,15]),tail)
        move(120,148,[0,9,15],local([0,9,15]),head)
        move(148,158,[0,0,14],center,body)
        for i in range(6):
            n = 158+24*i
            a,b,c,d = [joint(n+j) for j in (1,2,5,8)]
            side = (-1)**i
            pair = i//2
            root = local(a)
            # Each pair buckles at a different time. The lower legs fold
            # under the body as the upper paws swing towards the camera.
            bend = pick(0,21,49,83,97,100)
            fore = (1,1,-1)[pair]
            thigh = body@rotation(0,fore*(bend*.56+side*7))
            shin = body@rotation(0,-fore*(bend*1.13+side*9))
            foot = body@rotation(0,fore*bend*.35)
            knee = root+thigh@(b-a)
            hock = knee+shin@(c-b)
            paw = hock+foot@(d-c)
            for point,h in [(knee,1.15),(hock,.78),(paw,.85)]:
                point[2] = max(h,point[2])
            if step>=2:
                for point in (hock,paw):
                    point[1] += pick(0,0,1.1,2.5,2.6,2.6)
            link(n,a,b,root,knee)
            link(n+3,b,c,knee,hock)
            link(n+6,c,d,hock,paw)
            move(n+9,n+16,d,paw,foot)
            move(n+16,n+24,a,root,body)
        move(302,305,[0,0,14],center,body)

        # Independent pelvis and shoulders after the rider leaves the saddle.
        rx,ry,rz,heading,lean,twist = pick(
            (.4,-2,19,137,4,0),(-1,-2,18,115,32,8),
            (-1,-1,16,94,68,10),(-2,0,13,90,94,8),
            (2,5,7,81,107,8),(3,7,4.2,79,92,18))
        rider = rotation(2,heading)@rotation(0,lean)@rotation(1,twist)
        hip = screen(rx,ry,rz)
        def seat(p):
            return hip+rider@(p-np.array([0,-.8,20]))
        move(305,366,[0,-.8,20],hip,rider)
        for n,s in [(366,-1),(379,1)]:
            a,b,c = [joint(n+j) for j in (1,2,5)]
            shoulder = seat(a)
            elbow = seat(b)
            hand = seat(c)
            if step:
                # The big arm swings past the head. The other braces for impact.
                if s>0:
                    elbow = shoulder + pick(None, (2,1,-2), (2,1,1), (2,1,1),
                                            (3,0,2), (-2,2,-2))
                    hand = elbow + pick(None, (3,0,-4), (2,1,1), (3,0,2),
                                        (3,-1,4), (-3,2,-1))
                else:
                    elbow = shoulder + pick(None, (-1,-2,-1), (-1,-3,1), (-1,-2,2),
                                            (-2,-2,2), (0,-3,-1))
                    hand = elbow + pick(None, (-4,-1,-1), (-2,-2,3), (-3,0,3),
                                        (-2,1,4), (-2,-3,-2))
            elbow[2],hand[2] = max(1.6,elbow[2]),max(1.3,hand[2])
            r = link(n,a,b,shoulder,elbow)
            t = link(n+3,b,c,elbow,hand)
            move(n+6,n+11,a,shoulder,rider)
            if s==1:
                move(n+11,n+12,a,shoulder,r)
                # Keep the raised skin details on the contracted forearm.
                for j in range(3):
                    at = b+.21*j*(c-b)
                    target = elbow+.21*j*(hand-elbow)
                    move(n+12+j,n+13+j,at,target,t)
            else:
                move(n+11,n+12,b,elbow,t)
            move(n+12 if s<0 else n+15,n+13 if s<0 else n+16,c,hand,t)

    for p in v:
        # Contact compression at the ground plane.
        p[:,2] = np.maximum(.025,p[:,2])
        if mirror:
            p[:,0] *= -1
    if mirror:
        mesh.f = [tuple(reversed(face)) for face in mesh.f]


def draw(preview):
    import types
    import dire_wolf as wolf
    sc = wolf.reset()
    wolf.short_shadows()
    main = max((o for o in sc.objects if o.type=='LIGHT'),key=lambda o:o.data.energy)
    main.rotation_euler = wolf.V((0,-.025,-1)).to_track_quat('-Z','Y').to_euler()

    class BoundMesh(wolf.Mesh):
        def out(self,name,W,*args):
            pose(self,name,step,row)
            super().out(name,W,*args)

    build = types.FunctionType(wolf.build.__code__,dict(vars(wolf),Mesh=BoundMesh))
    for row,(_,first,count) in enumerate(TABLES):
        for col in range(count):
            step = col+1-row
            point = wolf.ground(col*CELL[0]+ANCHOR[0],row*CELL[1]+ANCHOR[1])
            wolf.place(lambda:build(0),[(0,point)])
    wolf.mesh_object('sand',[(-30,-150,0),(160,-150,0),(160,30,0),(-30,30,0)],
                     [(0,1,2,3)]).is_shadow_catcher=True
    wolf.camera(sc,CELL[0]*6,CELL[1]*2,4)
    wolf.render(sc,NAME+'_sheet.png',3 if preview else 12,True)


if __name__=='__main__' and sys.argv[-1] in ('preview','render'):
    draw(sys.argv[-1]=='preview')


def directory(path):
    with path.open('rb') as stream:
        magic,ver,scale,count,team = struct.unpack('<4s4I',stream.read(20))
        assert (magic,ver,scale)==(b'KHDS',1,4), path
        records = [struct.unpack('<4I4iI',stream.read(36)) for _ in range(count)]
        index = {r[:4]:r[4:] for r in records}
        assert len(index)==count
        return index


def unique(keys):
    others = sorted(HD.glob('*.hds'))
    for path in others:
        if path.stem!=NAME:
            common = keys.intersection(directory(path))
            assert not common,(path,common)
    print('Checked keys against',sum(p.stem!=NAME for p in others),'packs')


def pack():
    from hdpack import Pack,load
    p = Pack()
    level = p.L
    items = list(frames(level))
    keys = {it[-1] for it in items}
    assert len(keys)==11
    unique(keys)
    sheet = load(str(OUT/(NAME+'_sheet.png')),vivid=1.15,contrast=1.15)
    sheet[...,4][sheet[...,3]==0] = 0
    # These are direct animation headers. Expose their addresses through
    # two virtual lookup slots to let Pack.add handle keys and cropping.
    class Direct:
        def __getattr__(self,k):
            return getattr(level,k)

        def u(self,pos):
            return pos if pos in headers else level.u(pos)

    headers = {level.tab('MOBD')[19]+t for t,_,_ in TABLES}
    p.L = Direct()
    for row,col,slot,f,origin,image,key in items:
        p.add(NAME,19,TABLES[row][0],row,f,sheet,col,row,CELL,ANCHOR)
        # Recover the original anchor from the cropped sprite rectangle.
        dx,dy,w,h,offset,_ = p.found[key]
        left = 4*(col*CELL[0]+ANCHOR[0]-origin[0])+dx
        top = 4*(row*CELL[1]+ANCHOR[1]-origin[1])+dy
        pixels = sheet[top:top+h,left:left+w,:4]
        assert pixels.tobytes()==p.blob[offset:offset+4*w*h]
    p.L = level
    assert set(p.found)==keys
    p.save(NAME)


def check():
    import subprocess
    path = HD/(NAME+'.hds')
    index = directory(path)
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    items = list(frames(level))
    assert {it[-1] for it in items}==set(index)
    unique(set(index))
    data = path.read_bytes()
    canvas = np.full((6*240,2*480,3),(220,188,139),np.uint8)
    for row,col,slot,f,(ox,oy),image,key in items:
        dx,dy,w,h,offset = index[key]
        a = np.frombuffer(data,np.uint8,4*w*h,offset).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,offset+4*w*h).reshape(h,w)
        assert (a[:,:,:3]<=a[:,:,3:]).all()
        assert (mask[a[:,:,3]>242]>128).mean()>.08
        q = np.frombuffer(level.sprite(image)[2],np.uint8).reshape(key[2],key[1])
        j = col+1-row
        tile = canvas[j*240:j*240+240,row*480:row*480+480]
        if (row+j)%2:
            tile[:] = (207,173,124)
        label(tile,f'0x{slot:x}  f{f}')
        x,y = 120-4*ox,120-4*oy
        src = q.repeat(4,0).repeat(4,1)
        tile[y:y+len(src),x:x+src.shape[1]][src>0] = pal[src[src>0]]
        x,y = x+240+dx,y+dy
        assert x>=240 and y>=0 and x+w<=480 and y+h<=240,(slot,x,y,w,h)
        dst = tile[y:y+h,x:x+w]
        dst[:] = np.minimum(255,a[...,2::-1]+dst*(1-a[...,3:]/255))
        ys,xs = np.where(a[...,3]>225)
        print(hex(slot),'original',(-ox,-oy,key[1]-ox,key[2]-oy),'HD',
              ((x+xs.min().item()-360)/4,(y+ys.min().item()-120)/4,
               (x+xs.max().item()+1-360)/4,(y+ys.max().item()+1-120)/4))
    out = OUT/(NAME+'_check.png')
    K.png(str(out),960,1440,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',str(out),
                    '--out',str(DESIGN/'check.jpg')],check=True)


if __name__=='__main__' and sys.argv[-1] in ('pack','check'):
    if sys.argv[-1]=='pack':
        pack()
    check()
