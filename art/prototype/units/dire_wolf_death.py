"""Dire wolf fall. Use Blender's Python for check, queued Blender for preview or finish."""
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

    # Match the live southeast pose down to its local foreshortening.
    if step == 0:
        move(0,None,np.zeros(3),screen(0,9.6,0),
             rotation(2,-135)@np.diag([1,1-(.21 if name=='wolf' else .16)*.5,1]))
        return

    x,y,z,yaw,pitch,roll = pick(None,(-3.9,1,11.7,116,-12,7),
        (-5.9,2,9,105,-5,-5),(-6.2,5.6,6.2,100,-4,-55),
        (-6.1,6.8,4.55,95,-2,-84),(-6.1,7.2,4.35,95,-2,-89))
    center=screen(x,y,z)
    body=rotation(2,yaw)@rotation(0,pitch)@rotation(1,roll)
    def local(p):
        return center+body@(np.array(p)-[0,0,14])

    if name=='wolf':
        assert len(v)==897,len(v)
        # Bend the continuous neck and the guard hairs with the same weights.
        pivot=np.array([0,8,14])
        head=body@rotation(0,pick(0,-9,25,17,6,2))@rotation(2,pick(0,-3,2,9,10,11))
        for part in v[:1]+v[190:658]+v[855:]:
            weight=np.clip((part[:,1:2]-7)/4,0,1)
            part[:]=local(pivot)+(part-pivot)@body.T*(1-weight)+(part-pivot)@head.T*weight
        tail=body@rotation(0,pick(0,-20,-30,14,44,49))@rotation(2,pick(0,-4,-13,-5,-9,-12))
        move(658,855,[0,-6,15.7],local([0,-6,15.7]),tail)
        # Three staggered pairs. Fold elbows and stifles in opposite
        # directions and ease the upper paws down as the weight settles.
        for i,n in enumerate((1,32,63,94,125,159)):
            a,b,c,d=[joint(n+j) for j in (1,2,5,8)]
            pair=i//2
            side=(-1)**i
            root=local(a)
            knee,wrist,paw=[root.copy() for _ in range(3)]
            flex=pick(0,.4,.73,.91,1,1)
            sign=(-1,-1,1)[pair]
            angles=np.array([(42,-51,32),(51,-57,43),(39,-53,25)][pair])*sign*flex
            angles=angles+side*pick(0,3,6,8,9,10)*np.array([1.,-.55,1.3])
            prev=root
            for j,(u,w,pt,radius) in enumerate(zip((a,b,c),(b,c,d),(knee,wrist,paw),(1,.79,1.05))):
                # The paws trail the shoulder roll until impact.
                lag=pick(0,5,24,8,4,0)
                delta=body@rotation(1,lag)@rotation(0,angles[j])@(w-u)
                length=np.linalg.norm(delta)
                height=max(radius,prev[2]+delta[2])
                if step>=3:
                    target=(radius if side<0 else (5.5,3.25,1.1)[j])
                    height+=pick(0,0,0,.42,.86,1)*(target-height)
                dz=np.clip(height-prev[2],-.98*length,.98*length)
                delta[:2]*=np.sqrt(length**2-dz**2)/np.linalg.norm(delta[:2])
                delta[2]=dz
                pt[:]=prev+delta
                link(n+3*j,u,w,prev,pt)
                prev=pt
            foot=body@rotation(1,lag)@rotation(0,angles[2]*.6)
            move(n+9,n+16,d,paw,foot)
            move(n+16,n+(34 if i==4 else 31),a,root,body)
    elif name=='rifle':
        gx,gy,gz,az,el,spin=pick(None,(-8,-9,25,50,24,0),
            (-9,-9,27,-25,75,33),(-8,-5,19,-47,16,73),
            (-7,2,13,-135,6,121),(-6,14.7,1,-114,0,90))
        move(0,None,[-1.15,6.55,27.8],screen(gx,gy,gz),
             rotation(2,az)@rotation(0,el)@rotation(1,spin))
    else:
        assert name=='rider' and len(v)==79,len(v)
        # Saddle and girth stay with the animal.
        for n in (0,63):
            move(n,n+1,[0,0,14],center,body)
        rx,ry,rz,heading,lean,twist=pick(None,(-2,-2,18,116,31,7),
            (-.8,-1,16,99,68,11),(-1,0,13,92,94,8),
            (2,4,8,84,107,6),(3.4,6.9,3.55,87,90,4))
        rider=rotation(2,heading)@rotation(0,lean)@rotation(1,twist)
        hip=screen(rx,ry,rz)
        base=np.array([0,-1,20])
        def seat(p):
            return hip+rider@(p-base)
        move(1,9,base,hip,rider)
        move(64,None,base,hip,rider)
        for n,s in ((9,-1),(36,1)):
            a,b,c=[joint(n+j) for j in (1,2,5)]
            root=seat(a)
            thigh=rider@rotation(1,s*pick(0,0,9,22,28,33))
            knee=root+thigh@(b-a)
            foot=knee+thigh@rotation(0,pick(0,0,-12,12,24,-18))@(c-b)
            knee[2]=max(1.4,knee[2])
            foot[2]=max(.9,foot[2])
            link(n,a,b,root,knee)
            t=link(n+3,b,c,knee,foot)
            move(n+6,n+7,c,foot,t)
            for j in range(4):
                move(n+17+j*2,n+18+j*2,c,foot,t)
            n+=7
            a,b,c=[joint(n+j) for j in (1,2,5)]
            shoulder=seat(a)
            if s>0:
                elbow=shoulder+pick(None,(-1,2,-2),(1,2,1),(1,2,2),(2,1,2),(1.8,2.3,-1.8))
                hand=elbow+pick(None,(-5,-2,4),(-4,-4,5),(3,-2,6),(6,-2,4),(7.2,-.25,-1))
            else:
                elbow=shoulder+pick(None,(0,-2,-2),(0,-3,1),(-1,-2,2),(-1,-2,2),(-1,-2,-1.7))
                hand=elbow+pick(None,(-4,-1,1),(-3,-2,3),(-3,0,4),(-2,1,4),(-3,-3,-1))
            elbow[2]=max(1.6,elbow[2])
            hand[2]=max(1.23,hand[2])
            r=link(n,a,b,shoulder,elbow)
            t=link(n+3,b,c,elbow,hand)
            move(n+6,n+7,a,shoulder,r)
            move(n+7,n+8,b,elbow,t)
            for j in (8,9,11,13,15,17):
                move(n+j,n+j+1,c,hand,t)
            move(n+18,n+19,b+.625*(c-b),elbow+.625*(hand-elbow),t)
            move(n+19,n+20,a,shoulder,rider)

    for p in v:
        # Contact compression at the ground plane.
        p[:,2] = np.maximum(.025,p[:,2])
        if mirror:
            p[:,0] *= -1
    if mirror:
        mesh.f = [tuple(reversed(face)) for face in mesh.f]


def draw(preview):
    import dire_wolf as wolf
    sc=wolf.reset()

    class Fall(wolf.Pose):
        def finish(self,name):
            pose(self.m,name,step,row)
            return super().finish(name)

    def build():
        p=Fall(0)
        wolf.wolf(p)
        wolf.rider(p)
        wolf.rifle(p)

    for row,(_,first,count) in enumerate(TABLES):
        for col in range(count):
            step = col+1-row
            point = wolf.ground(col*CELL[0]+ANCHOR[0],row*CELL[1]+ANCHOR[1])
            wolf.place(build,[(0,point)])
    wolf.mesh_object('sand',[(-30,-150,0),(160,-150,0),(160,30,0),(-30,30,0)],
                     [(0,1,2,3)]).is_shadow_catcher=True
    wolf.camera(sc,CELL[0]*6,CELL[1]*2,4)
    wolf.render(sc,NAME+'_sheet.png',3 if preview else 12,True)


if __name__=='__main__' and sys.argv[-1] in ('preview','render','finish'):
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
    from hdpack import Pack
    from dire_wolf import team_sheet
    p = Pack()
    level = p.L
    items = list(frames(level))
    keys = {it[-1] for it in items}
    assert len(keys)==11
    unique(keys)
    sheet = team_sheet(str(OUT/(NAME+'_sheet.png')))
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
    previous = HD/(NAME+'.hds')
    if previous.exists():
        assert set(directory(previous)) == keys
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
    canvas = np.full((2*432,6*256,3),(220,188,139),np.uint8)
    for row,col,slot,f,(ox,oy),image,key in items:
        dx,dy,w,h,offset = index[key]
        a = np.frombuffer(data,np.uint8,4*w*h,offset).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,offset+4*w*h).reshape(h,w)
        assert (a[:,:,:3]<=a[:,:,3:]).all()
        assert (mask[a[:,:,3]>242]>128).mean()>.08
        q = np.frombuffer(level.sprite(image)[2],np.uint8).reshape(key[2],key[1])
        j = col+1-row
        tile = canvas[row*432:row*432+432,j*256:j*256+256]
        if (row+j)%2:
            tile[:] = (207,173,124)
        label(tile,f'0x{slot:x}  f{f}')
        x,y = 128-4*ox,107-4*oy
        src = q.repeat(4,0).repeat(4,1)
        tile[y:y+len(src),x:x+src.shape[1]][src>0] = pal[src[src>0]]
        x,y = x+dx,y+216+dy
        assert x>=0 and y>=216 and x+w<=256 and y+h<=432,(slot,x,y,w,h)
        dst = tile[y:y+h,x:x+w]
        dst[:] = np.minimum(255,a[...,2::-1]+dst*(1-a[...,3:]/255))
        ys,xs = np.where(a[...,3]>225)
        print(hex(slot),'original',(-ox,-oy,key[1]-ox,key[2]-oy),'HD',
              ((x+xs.min().item()-128)/4,(y+ys.min().item()-323)/4,
               (x+xs.max().item()+1-128)/4,(y+ys.max().item()+1-323)/4))
    out = OUT/(NAME+'_check.png')
    K.png(str(out),1536,864,canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',str(out),
                    '--out',str(DESIGN/'check.jpg')],check=True)


if __name__=='__main__' and sys.argv[-1] in ('pack','check','finish'):
    if sys.argv[-1]!='check':
        pack()
    check()
