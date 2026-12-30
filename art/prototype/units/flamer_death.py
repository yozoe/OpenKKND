"""Flamer fall. Run preview, render, pack, check through art/queue/blender.py."""
import os
import struct
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import flamer as F
import death_pack
from common import (Matrix, Vector as V, bpy, math, np, camera, ground, mesh_object,
                    reset, short_shadows, render, OUT, PX, SE)

NAME = 'flamer_death'
W, H, AX, AY = 72, 72, 36, 37
Z = F.Z
Y = V((0, 1, 0))


def rot(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 3, axis)


# Bind the existing mesh at its construction seams, before the world transform.
# No mesh indices depend on the tessellation of balls, rods or panels.
class Bind(F.Model):
    def __init__(self):
        super().__init__()
        self.marks = {}
        self.role = len(parts)
        parts.append(self)

    def mark(self, name):
        self.marks[name] = len(self.v)

    def rings(self, rows, n, point, cap=True):
        if point.__name__ in ('hood', 'skirt'):
            self.mark(point.__name__)
            if point.__name__ == 'skirt':
                parts[2].mark('tabs')
        super().rings(rows, n, point, cap)

    def box(self, p, r, m):
        if self.role == 1:
            self.mark('lance')
            self.grip = p - m @ V((0, -.047, .05))
            self.axes = m
        return super().box(p, r, m)

    def tube(self, a, b, profile, color):
        if color == F.PIPE and 'hose' not in self.marks:
            self.mark('hose')
        if color in (F.SKIN, F.SLEEVE) and profile[0][1] == .089:
            self.mark('arm'+str(len(arms)))
            arms.append((a,b))
        if color == F.PANTS and len(profile) == 6:
            self.mark('leg'+str(len(legs)))
            legs.append((a,b))
        super().tube(a,b,profile,color)

    def oval(self, p, r, color, rot=None):
        if color == F.SKIN and 'shoulder' not in self.marks:
            self.mark('shoulder')
        if color == F.BOOT and r[1] == .151:
            self.mark('boot'+str(len(legs)-1))
        if self.role == 1:
            self.mark('pad')
        if color == (.17,.099,.049):
            self.mark('bag')
        super().oval(p,r,color,rot)
        if color == F.BOOT and r[1] == .151:
            self.mark('cuff'+str(len(legs)-1))

    def finish(self, name, world, metal=0):
        self.mark('end')
        self.output = name, world, metal

    def move(self, start, end, fn):
        a = self.marks[start] if start else 0
        b = self.marks[end]
        self.v[a:b] = [fn(p) for p in self.v[a:b]]


def rigid(a, b, m):
    return lambda p: b + m @ (p-a)


def limb(a,b,c,d):
    u, v = b-a, d-c
    m = u.rotation_difference(v).to_matrix()
    return lambda p: c + m @ (p-a) + (v-m@u)*((p-a).dot(u)/u.length_squared)


def joint(part, start, end, old, new):
    a,b,c = old
    first, second = limb(a,b,*new[:2]), limb(b,c,*new[1:])
    def bend(p):
        u, v = (a-b).normalized(), (c-b).normalized()
        t = min(1,max(0,.5+(p-b).dot(v-u)*6))
        return first(p).lerp(second(p),t)
    part.move(start,end,bend)


# Local +X is the soldier's left. Knee contact, recoil, then the hand gives way.
# pelvis xyz, pitch, yaw, bank, neck pitch (world), head turn
KEYS = [
    (0,0,.916,3,0,0,-12,0),
    (.01,-.032,.885,24,-4,4,-4,-6),
    (.025,-.086,.795,29,-6,6,19,-9),
    (.04,-.155,.64,19,-5,5,31,-5),
    (.05,-.236,.48,14,-3,7,27,1),
    (.062,-.253,.50,9,3,9,12,6),
    (.082,-.30,.492,26,9,11,14,10),
    (.11,-.36,.385,55,14,10,38,18),
    (.13,-.407,.174,89,16,2,83,55),
    (.13,-.413,.198,86,16,3,76,63),
    (.13,-.416,.18,89,16,1,87,70),
    (.13,-.416,.18,89,16,1,89,72),
]
# Grip position, heading, elevation, roll
LANCE = [
    (-.155,-.31,1.17,39,-28,0),(-.17,-.46,1.14,22,-14,6),
    (-.22,-.54,.98,22,-18,12),(-.29,-.59,.79,15,-23,24),
    (-.37,-.62,.595,3,-29,43),(-.44,-.64,.36,-9,-27,62),
    (-.5,-.65,.13,-20,-7,79),(-.53,-.66,.085,-24,-2,94),
    (-.54,-.66,.071,-26,-2,86),(-.54,-.66,.071,-26,-2,86),
    (-.54,-.66,.071,-26,-2,86),(-.54,-.66,.071,-26,-2,86)]
# Relative to each shoulder until reaching for the ground.
REACH = [
    None,None,None,None,
    ((-.19,-.23,-.42),(.07,-.34,-.37)),
    ((-.15,-.16,-.49),(.19,-.35,-.36)),
    ((-.09,-.11,-.48),(.19,-.36,-.45)),
    ((.01,-.12,-.43),(.16,-.31,-.51)),
    ((.17,-.05,-.11),(.21,-.51,-.11)),
    ((.17,-.06,-.14),(.2,-.565,-.15)),
    ((.17,-.07,-.12),(.14,-.59,-.12)),
    ((.17,-.07,-.12),(.15,-.59,-.12))]


def build(d,f,at):
    global parts, arms, legs
    parts, arms, legs = [], [], []
    kind = 'aim' if f==0 and d%2 else 'idle'
    F.Model = Bind
    try:
        F.flamer(kind,0,d,at)
    finally:
        F.Model = Bind.__bases__[0]
    body, gear, plate, mask = parts
    if f:
        assert len(arms)==len(legs)==2
        animate(f,body,gear,plate,mask)
    for part in parts:
        F.Model.finish(part,*part.output)


def animate(f,body,gear,plate,mask):
    x,y,z,pitch,yaw,bank,nod,turn = KEYS[f]
    pel = V((x,y,z))
    base = V((0,0,.916))
    C = rot('Z',yaw) @ rot('Y',bank) @ rot('X',pitch)
    idle = Matrix.Rotation(.05,3,'X')
    chest = rigid(base,pel,C @ idle.transposed())
    body.move(None,'hood',chest)
    body.move('shoulder','arm0',chest)
    body.move('bag','end',chest)
    gear.move(None,'lance',chest)
    plate.move(None,'tabs',chest)
    hd = base+idle@V((0,-.042,.704))
    neck = chest(hd)
    neck.z = max(.177,neck.z)
    head = rigid(hd,neck,rot('Z',yaw)@rot('X',nod+12)@rot('Z',turn))
    body.move('hood','hose',head)
    mask.move(None,'end',head)

    gx,gy,gz,h,e,r = LANCE[f]
    grip = V((gx,gy,gz))
    axes = rot('Z',h)@rot('X',-e)@rot('Y',r)
    gun = rigid(gear.grip,grip,axes@gear.axes.transposed())
    gear.move('lance','pad',gun)
    # Replace the old cubic with a slack loop drawn by the same tube builder.
    end = body.marks['shoulder']
    hose = F.Model()
    a = pel+C@V((-.174,.259,.165))
    slack = min(1,max(0,(f-4)/4))
    b = a+V((-.53-.23*slack,.06+.16*slack,-.36-.28*slack))
    c = grip+V((-.34-.08*slack,.12-.10*slack,-.62))
    endpt = grip+axes@V((0,0,-.061))
    prev = a
    for j in range(1,21):
        k = j/20
        q = a*(1-k)**3+b*(3*k*(1-k)**2)+c*(3*k*k*(1-k))+endpt*k**3
        q.z = max(.032,q.z)
        hose.rod(prev,q,.032,F.PIPE)
        hose.oval(q,.032,F.PIPE)
        prev = q
    start = body.marks['hose']
    assert body.col[start:end]==hose.col
    body.v[start:end] = hose.v

    feet = F.pose('idle')['feet']
    for i,s in enumerate((-1,1)):
        a,b = arms[i]
        hand = gear.grip+gear.axes@V((0,0,-.016) if not i else (0,-.24488,.025))
        shoulder = chest(a)
        wrist = gun(hand) if f<4 else shoulder+V(REACH[f][i])
        wrist.z = max(.064,wrist.z)
        pole = V((s*.82,.28,-.74)) if f<7 else V((s,.92,-.4))
        elbow,wrist = F.ik(shoulder,wrist,.30,.33,pole)
        elbow.z = max(.074,elbow.z)
        joint(body,'arm'+str(i),'leg'+str(i),(a,b,hand),(shoulder,elbow,wrist))

        hip,knee = legs[i]
        foot = feet[i]
        foot.y *= .86
        root = pel+V((s*.094,0,-.016))
        ankle = foot.copy()
        angle = [0,0,6,20,38,40,47,65,78,84,87,87][f]
        shoe = rot('X',angle)
        toe = V((0,-.19,-.09))
        ankle += toe-shoe@toe
        mid,_ = F.ik(root,ankle,.415,.417,V((s*.18,-1,.06)))
        if f>=4:
            t = [0,0,.18,.59,.92,.99,1,1][f-4]
            mid = V((s*.15,-.39+foot.y,.097)).lerp(
                V((.528,-.161,.10) if i else (-.055,-.012,.10)),t)
            ankle = V((mid.x,mid.y+.414,.105)).lerp(
                V((.394,.227,.09) if i else (-.14,.385,.09)),t)
            ankle.z += [0,.025,.092,.135,.059,.012,0,0][f-4]
            shoe = rot('Z',(-42 if i else 14)*t)@rot('Y',-s*72*t)@rot('X',angle+41*t)
        joint(body,'leg'+str(i),'boot'+str(i),(hip,knee,foot),(root,mid,ankle))
        body.move('boot'+str(i),'cuff'+str(i),rigid(foot,ankle,shoe))
        body.move('cuff'+str(i),'arm1' if not i else 'skirt',limb(knee,foot,mid,ankle))
        if i:
            gear.move('pad','end',rigid(knee,mid,rot('X',min(85,angle*2))))

    drape = rot('X',[0,0,6,18,30,34,46,65,87,84,89,90][f])
    def cloth(p):
        q = p-base
        t = min(1,max(0,-q.z*2))
        q.x += t*t*min(1,f/8)*(.13+.35*q.x)
        v = pel+drape@q
        # The loose edge flops over the thigh after impact.
        v.z -= max(0,abs(q.x)-.21)*min(1,max(0,(f-6)/3))*1.18
        return v
    body.move('skirt','bag',cloth)
    plate.move('tabs','end',cloth)
    for part in parts:
        for p in part.v:
            p.z = max(.002,p.z)


def draw(preview):
    dirs = (1,3,5,7) if preview else range(8)
    sc = reset()
    F.art = None
    F.cloth_material("mask",.86,0)
    for f in range(12):
        for row,d in enumerate(dirs):
            at = ground(W*f+AX,H*row+AY+4)
            if not f:
                build(d,f,at)
                continue
            # Instance one pose in all eight views, including the hose and lance.
            if not row:
                before = set(sc.objects)
                build(0,f,at)
                meshes = [ob.data for ob in sc.objects if ob not in before]
                for ob in list(sc.objects):
                    if ob not in before:
                        bpy.data.objects.remove(ob,do_unlink=True)
            world = (Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')
                     @ Matrix.Scale(F.METER,4))
            for mesh in meshes:
                ob = bpy.data.objects.new(mesh.name,mesh)
                sc.collection.objects.link(ob)
                ob.matrix_world = world
    short_shadows()
    w,h = W*12,H*len(dirs)
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,2 if preview else 4)
    name = NAME+('_preview' if preview else '')+'.png'
    render(sc,name,3 if preview else 16,transparent=True)
    if preview:
        sheet(read(name,4,2),OUT+'/flamer_fall.jpg',1)


def read(name,n,repeat=1):
    px = F.load(OUT+'/'+name,vivid=1.06,contrast=1.08,blue=1.35)
    if repeat>1:
        px = px.repeat(repeat,0).repeat(repeat,1)
    px[:,:,4][px[:,:,3]==0] = 0
    return [[(px[d*H*4:(d+1)*H*4,f*W*4:(f+1)*W*4],-4*AX,-4*AY)
             for f in range(12)] for d in range(n)]


def pack():
    rows = read(NAME+'.png',8)
    # Register the fall in the soldier's ground plane. Keep the standing
    # anchor until the heels lift, then lock it when the lance lands.
    for d,row in enumerate(rows):
        theta = d*math.pi/4
        for f,(px,x,y) in enumerate(row):
            back = (0,0,0,1,5,11,18,18,18,18,18,18)[f]
            row[f] = px,x-round(back*math.sin(theta)),y+round(back*(SE*math.cos(theta)-.16))
    death_pack.save('flamer',2,rows)


def sheet(rows,path,scale):
    w,h = 240,224
    board = np.empty((len(rows)*h,len(rows[0])*w,3),np.uint8)
    for d,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            tile = board[d*h:(d+1)*h,f*w:(f+1)*w]
            tile[:] = (201,170,123) if d%2 else (190,157,111)
            x += w//2
            y += 110
            a,b = max(0,-x),max(0,-y)
            c = px[b:h-y,a:w-x]
            dst = tile[y+b:y+b+len(c),x+a:x+a+c.shape[1]]
            dst[:] = np.clip(c[:,:,2::-1]+dst*(1-c[:,:,3:4]/255),0,255)
    F.jpg(path,board.repeat(scale,0).repeat(scale,1))


def unpack(name):
    blob = Path(death_pack.HD+name+'.hds').read_bytes()
    magic,version,scale,n,team = struct.unpack_from('<4s4I',blob)
    assert (magic,version,scale)==(b'KHDS',1,4)
    frames = {}
    for j in range(n):
        key,w0,h0,m,x,y,w,h,off = struct.unpack_from('<4I4iI',blob,20+j*36)
        buf = np.frombuffer(blob,np.uint8,5*w*h,off)
        px = np.dstack((buf[:4*w*h].reshape(h,w,4),buf[4*w*h:].reshape(h,w)))
        frames[w0,h0,key,m] = px,x,y-(death_pack.LIFT if name==NAME else 0)
    assert len(frames)==n
    if name==NAME:
        assert team==death_pack.TEAM
    return frames


def check():
    frames = unpack(NAME)
    assert len(frames)==96
    standing = unpack('flamer')
    level = F.Pack().L
    rows, comparison, coverage = [], [], []
    for d in range(8):
        table = level.u(level.tab('MOBD')[25]+1344+8*d)
        frame = level.u(table+4)
        ox,oy = struct.unpack_from('<ii',level.d,frame)
        image = level.u(frame+12)
        idle,x0,y0 = standing[(*F.K.raw_hash(level,image),level.u(image+4)&1)]
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_02%d%02d'%(d,f)).ljust(32,b'\0'):
                key = (key^b)*0x01000193 & 0xffffffff
            px,x,y = frames[32,1,key,0]
            a = px[:,:,3]
            assert (px[:,:,:3]<=a[:,:,None]).all()
            assert x>=-120 and y>=-110 and x+px.shape[1]<=120 and y+len(px)<=114,(d,f,x,y,px.shape)
            mask = px[:,:,4]>128
            assert (px[:,:,0][mask & (a>200)]>px[:,:,2][mask & (a>200)]).all()
            coverage.append(mask[a>242].mean())
            row.append((px,x,y))
        iy,ix = np.where(a>240)
        centres = [((ix.min()+ix.max())/2,(iy.min()+iy.max())/2),(ix.mean(),iy.mean())]
        delta = [math.hypot(x+u,y+v)/4 for u,v in centres]
        print(d, 'final centre offsets', *[round(r,2) for r in delta])
        assert max(delta)<=8
        rows.append(row)
        comparison.append([(idle,x0-4*ox,y0-4*oy),*row[:2],row[-1]])
    print('Opaque team coverage',min(coverage),max(coverage))
    assert min(coverage)>.1
    sheet(comparison,OUT+'/flamer_transition.jpg',1)
    sheet(rows,OUT+'/flamer_sequence.jpg',1)
    target = Path(F.DESIGN+'death.jpg')
    if target.exists():
        n = 1
        while target.with_name(f'death-v{n}.jpg').exists():
            n += 1
        target.rename(target.with_name(f'death-v{n}.jpg'))
    sheet(rows,str(target),3)


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        pack()
    elif step=='check':
        check()
