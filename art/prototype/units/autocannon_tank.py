"""Autocannon tank. Steps: original, preview, hull, turret0, turret8, pack, check."""
import os
import sys
import struct
import math
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'autocannon_tank'
DESIGN = K.R + 'art/design/' + NAME + '/'
OUTFILE = K.R + 'art/prototype/out/' + NAME + '_'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[11]
u = L.u
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
TABLES = {1280: 1, 1408: 2, 1152: 1, 1088: 4}


def frame(t, d, i):
    p = u(B + t + d * 4)
    assert u(p + 4 + TABLES[t] * 4) == 0xffffffff
    f = u(p + 4 + i * 4)
    x, y = struct.unpack_from('<ii', L.d, f)
    return x, y, u(f + 12)


def mount(d, i=0):
    f = u(u(B + 1408 + d * 4) + 4 + 4 * i)
    slot, x, y = struct.unpack_from('<iii', L.d, u(f + 24))
    assert slot == 0
    return x // 256, y // 256


def original(t, d, i, scale):
    x, y, o = frame(t, d, i)
    w, h, pixels, *_ = L.sprite(o)
    a = np.frombuffer(pixels, np.uint8).reshape(h, w).repeat(scale, 0).repeat(scale, 1)
    return -x * scale, -y * scale, PAL[a] * (a != 0)[..., None], (a != 0)[..., None]


def paste(dst, x, y, sprite):
    dx, dy, rgb, alpha = sprite
    x, y = x + dx, y + dy
    h, w = rgb.shape[:2]
    part = dst[y:y+h, x:x+w]
    part[:] = np.minimum(255, rgb + part * (1. - alpha))


if sys.argv[-1] == 'original':
    a = np.full((6*340, 4*440, 3), (184, 158, 117), np.uint8)
    for j, d in enumerate(list(range(16)) + [4]*4 + [8]*4):
        x, y = j%4*440+175, j//4*340+205
        for t, i in [(1408, j%2 if j>=16 else 0), (1088, j%4 if j>=16 else 0)]:
            dx, dy = mount(d) if t == 1088 else (0, 0)
            paste(a, x+dx*4, y+dy*4, original(t, d, i, 4))
    K.png(DESIGN+'original.png', a.shape[1], a.shape[0], a.tobytes())
    for t, n in TABLES.items():
        print(t, [[frame(t,d,i)[2] for i in range(n)] for d in (0,4,8,12)])
        for d in range(16):
            for i in range(n):
                frame(t,d,i)
    sys.exit()

from common import bpy, reset, camera, ground, mesh_object, render, PX, SE, Matrix
from vehicles import Mesh, place
from hdpack import Pack, load

# Linear paint and metal swatches matched to sheet.png.
blue = (.011, .093, .39)
edge = (.022, .15, .54)
navy = (.012, .044, .14)
iron = (.052, .045, .042)
black = (.011, .01, .012)
shoe = (.152, .126, .100)
alloy = (.135, .136, .132)
bright = (.185, .181, .169)
rust = (.225, .074, .026)
steel = (.067, .064, .06)
oil = (.014, .013, .017)
rail = (.035, .56, 1.)
tau = 2 * math.pi


def box(x, y, z, w, l, h, c, slope=0):
    parts.box((x-w/2, y-l/2, z-h/2), (x+w/2, y+l/2, z+h/2), c)
    if slope:
        v = parts.v[-1]
        v[:, 2] += slope * (v[:, 1] - y)


def drum(axis, pos, length, radius, c, n=24):
    v = []
    for end in (-1, 1):
        for j in range(n):
            p = np.array(pos, float)
            p[axis] += end * length / 2
            p[(axis+1)%3] += radius * math.cos(tau*j/n)
            p[(axis+2)%3] += radius * math.sin(tau*j/n)
            v.append(p)
    f = [(j, (j+1)%n, n+(j+1)%n, n+j) for j in range(n)]
    parts.add(v, f + [tuple(reversed(range(n))), tuple(range(n, 2*n))], c)


def armor(levels, c):
    # Octagonal cross sections, (height, half width, front, back, chamfer).
    v, f = [], []
    for z, w, a, b, k in levels:
        i = len(v)
        if i:
            for j in range(8):
                u0, u1 = i+j, i+(j+1)%8
                f.append((u0-8, u1-8, u1, u0))
        v.extend((x,y,z) for x,y in [(-w+k,a),(w-k,a),(w,a+k),(w,b-k),
                                      (w-k,b),(-w+k,b),(-w,b-k),(-w,a+k)])
    parts.add(v, f + [tuple(reversed(range(8))), tuple(range(i,i+8))], c)


def scar(center, along, across, color):
    # Broken outlines in the plane of the panel, in original pixel units.
    ring = [(-.51,-.24),(-.16,-.49),(.07,-.25),(.39,-.42),
            (.5,.09),(.22,.43),(-.09,.27),(-.38,.47)]
    marks.add([np.array(center) + a*np.array(along) + b*np.array(across)
               for a,b in ring], [tuple(range(len(ring)))], color)


def tracks(s, phase):
    x = s*16
    box(x, 0, 7, 5, 36, 9, black)
    for y, r in [(-16, 4.5), (-6, 5.9), (6, 5.9), (16, 4.5)]:
        for off, width, radius, col in [(0,7,r,black),(3.55,.5,r*.84,iron),
                                        (3.9,.4,r*.67,black),(4.1,.55,r*.34,shoe)]:
            drum(0, (x+s*off,y,7.4),width,radius,col, 8 if off>4 else 20)
    # Tangential pads around a closed stadium, advanced half a link.
    r = 6.4
    path = 64 + tau*r
    # Mix sandy and worn pads by link index, including during the half-step.
    dirt = np.random.default_rng(42+s)
    for j in range(28):
        t = (j + phase*.5)*path/28
        sign = 1 if t < path/2 else -1
        t %= path/2
        a = max(0, t-32)/r
        y = sign*(min(t,32)-16+r*math.sin(a))
        z = 7.6+sign*r*math.cos(a)
        pad = np.array(shoe) + dirt.uniform(.08,.88)*np.array([.103,.043,.005])
        for h, depth, width, length, col in [(0,1.7,7.6,3.8,iron),(.92,.64,7.2,2.85,pad),
                                              (1.22,.32,4.5,.68,bright)]:
            box(x,0,h,width,length,depth,col)
            v = parts.v[-1]
            v[:,1:] = v[:,1:] @ np.array([[math.cos(a),-math.sin(a)],
                                          [math.sin(a),math.cos(a)]])*sign + [y,z]


def hull(phase):
    for s in (-1,1):
        tracks(s, phase)
    armor([(3,10,-18,19,3),(11,13,-24,22,4),(16,12,-16,21,2)],navy)
    armor([(10,12,-24,22,4),(13,13,-24,22,4),(19,12,-12,20,3)],blue)
    box(0,-18,16.5,11,12,1,edge,.5)
    for s in (-1,1):
        for y in (-22,-14):
            drum(2,(4.4*s,y,17.1+.5*(y+18)),.48,.5,shoe,8)
        box(s*6,-18,16.55,.45,11,.4,navy,.5)
        box(s*8.5,15.5,25.3,1.3,5,.6,navy)
        for y in (14,17):
            drum(2,(8.5*s,y,25.7),.45,.48,shoe,8)
    for y in (-10,-8,-6):
        box(0,y,19.4,7,.9,.8,navy)
    box(0,-23.95,11.6,8,.55,2.4,black)
    for s in (-1,1):
        box(9*s,-15,18,5,9,1.5,blue,.5)
        box(10*s,-10,20,3,1,1,alloy)
        box(11*s,4,19.4,2,12,1,iron)
        for y in (0,8):
            drum(2,(11*s,y,20),.5,.65,alloy,8)
        box(9*s,21,13,3,2,2,iron)
    # Raised rear engine housing and recessed cooling fins.
    armor([(17,12,8,23,2),(22,12,8,23,2),(25,10,10,21,2)],blue)
    box(0,16,25.1,14,8,.5,black)
    for y in range(13,20,2):
        box(0,y,25.5,13,.8,.65,iron)
    for z in range(15,23,2):
        box(0,23,z,15,1,1.45,black)
    # Chips on the sloping glacis and rust around its fasteners.
    for s in (-1,1):
        for x,y,size,c in [(4.4,-22,1.9,rust),(4.4,-14,1.5,rust),
                           (5,-18+s,1.1,steel),(1.7*s,-23.5,2.8,steel)]:
            scar((x*s,y,17.04+.5*(y+18)),(size,0,0),(0,1.0,.5),c)
        for y in (-18,-13+s):
            scar((11*s,y,18.79+.5*(y+15)),(.94,0,0),(0,2.6,1.3),steel)
        scar((8.5*s,17,25.63),(1.2,0,0),(0,2.4,0),rust)
        scar((9.4*s,11.6+s,25.04),(.97,0,0),(0,2.2,0),steel)
        scar((12.04*s,17+s,21.4),(0,2.6,0),(0,0,1.1),steel)
    for x,y,w,l in [(-5,20.3,3.1,1.3),(-3.2,20.5,1.8,.8),(3,11.4,2.4,1)]:
        scar((x,y,25.04),(w,0,0),(0,l,0),oil)
    scar((-5,23.04,18),(1.3,0,0),(0,0,4),oil)
    drum(2,(0,6,20),2,9,iron)
    drum(2,(0,6,21),1,8,navy)


def turret(i):
    # Origin is the engine attachment slot. Barrel axis projects four pixels above it.
    drum(2,(0,0,-3),4,8,navy)
    drum(2,(0,0,-1),2,7,blue)
    armor([(-1,5,-11,14,2),(7,6,-12,15,2),(11,4,-9,13,2)],blue)
    box(0,16,6,7,7,7,navy)
    box(0,20,6,5,5,5,blue)
    box(0,-10,6,9,18,9,blue)
    box(0,1,11.3,5,17,.7,iron)
    for s in (-1,1):
        box(s*5.8,1,6,1.6,31,3,navy)
        box(s*6.65,1,6,.45,30,1.6,rail)
    for y in (-5,0,5):
        box(0,y,11.8,4,1.5,.5,black)
    for y in (-6,7,13):
        for s in (-1,1):
            drum(2,(s*3.2,y,11.1),.5,.48,shoe,8)
    box(0,-13,10.7,2,10,.6,rail)
    for x,l,r,c in [(-7,6,4,iron),(-14,10,7.6,alloy),(-10,1,8,shoe),
                    (-18,1,8,bright),(-19,.7,6.6,alloy),(-19.6,.7,2,iron)]:
        drum(0,(x,-1,5),l,r,c)
    for j in range(8):
        drum(0,(-19.5,-1+5*math.sin(tau*j/8),5+5*math.cos(tau*j/8)),.7,.58,shoe,8)
    for s in (-1,1):
        for y in (-6,7):
            scar((s*3.2,y,11.04),(1.4,0,0),(0,2,0),rust)
        scar((s*4,-14+s,10.54),(.87,0,0),(0,2.9,0),steel)
        scar((s*6.64,-8+s,7.13),(0,2.4,0),(0,0,.6),rust)
    for j in (0,3,5):
        scar((-19.38,-1+5*math.sin(tau*j/8),5+5*math.cos(tau*j/8)),
             (0,1.7,0),(0,0,2.2),rust)
    kick = (0,0,2,1)[i]
    for y,l,r,c in [(29,29,3.5,alloy),(18,7,4.45,bright),(22,1.6,4.5,black),
                    (37,1.8,4.45,black),(42,7,3.9,bright),(45.5,1,3.6,shoe),
                    (46,.18,2.65,black)]:
        drum(1,(0,-y+kick,6),l,r,c,32)
    if i in (1,2):
        flame(i,46-kick)


def flame(i, tip):
    length = 34 if i == 1 else 23
    for k, color in enumerate(((1,.38,.012,1),(1,.95,.38,1))):
        m = bpy.data.materials.new('flash')
        m.use_nodes = True
        b = m.node_tree.nodes['Principled BSDF']
        b.inputs['Base Color'].default_value = (0,0,0,1)
        b.inputs['Emission Color'].default_value = color
        b.inputs['Emission Strength'].default_value = .92 if k == 0 else 3
        v, f = [], []
        for j in range(16):
            a = tau*j/16
            r = (3.5 if j%2 else 5.2) if not k else 3.9
            v.append((r*math.cos(a),-tip-length*(.24 if not k else .32),6+r*math.sin(a)))
            f.extend([(16,j,(j+1)%16),(17,(j+1)%16,j)])
        v.extend([(0,-tip+1,6),(0,-tip-length*(1 if not k else .87),6)])
        mesh_object('flash', np.array(v)*PX, f, m)


def model(kind, i):
    global parts, marks
    marks = Mesh()
    parts = Mesh()
    (hull if kind=='hull' else turret)(i)
    rng = np.random.default_rng(12)
    parts.c = [c * rng.uniform(.83,1.15,(len(c),1)) for c in parts.c]
    parts.out(kind, Matrix.Scale(PX,4), .61, .24, False, .045)
    marks.out('wear', Matrix.Scale(PX,4), .78, .12, False)


def draw(kind, rows, dirs, cell, anchor, name, samples):
    sc = reset()
    w,h = cell
    x,y = anchor
    for row,i in enumerate(rows):
        place(lambda: model(kind,i), [(math.pi-d*math.pi/8, ground(w*j+x,h*row+y))
                                      for j,d in enumerate(dirs)])
    if kind == 'hull':
        mesh_object('ground',[(-20,-200,0),(200,-200,0),(200,20,0),(-20,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc, w*len(dirs), h*len(rows), 4)
    render(sc, NAME+'_'+name+'.png',samples,transparent=True)


HULL = ((84,80),(38,44))
GUN = ((180,156),(90,82))
step = sys.argv[-1]
if step == 'preview':
    draw('hull',[0],[0,4,6,8],*HULL,'preview',5)
    draw('turret',[0],[0,4,6,8],(112,104),(56,54),'gunpreview',5)


def pack():
    p = Pack()
    for kind, t, idle, cell, anchor, size in [('hull',1408,1280,*HULL,16),
                                             ('turret',1088,1152,*GUN,8)]:
        for start in range(0,16,size):
            img = load(OUTFILE+kind+str(start)+'.png',vivid=1.12,contrast=1.14)
            for d in range(start,start+size):
                for i in range(TABLES[t]):
                    p.add(kind,11,t+4*d,d,i,img,d-start,i,cell,anchor)
                # Idle reuses either track phase, depending on heading.
                row = next((i for i in range(TABLES[t])
                            if frame(idle,d,0)[2] == frame(t,d,i)[2]), 0)
                p.add(kind,11,idle+4*d,d,0,img,d-start,row,cell,anchor)
    p.save(NAME)


def check():
    data = open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,version,scale,n,_ = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale) == (b'KHDS',1,4)
    records = {}
    for j in range(n):
        hdr = struct.unpack_from('<4I4iI',data,20+j*36)
        records[hdr[:4]] = hdr[4:]

    def read(t,d,i):
        ox,oy,o = frame(t,d,i)
        w,h,v = K.raw_hash(L,o)
        x,y,cw,ch,off = records[v,w,h,u(o+4)&1]
        pixels = np.frombuffer(data,np.uint8,cw*ch*5,off)
        rgba = pixels[:cw*ch*4].reshape(ch,cw,4)
        mask = pixels[cw*ch*4:].reshape(ch,cw)
        assert ((mask>128)&(rgba[...,3]>128)).sum()>250
        return x-4*ox,y-4*oy,rgba[...,2::-1],rgba[...,3:]/255.

    for t,count in TABLES.items():
        for d in range(16):
            for i in range(count):
                read(t,d,i)
    a = np.full((6*332,4*2*448,3),(192,162,118),np.uint8)
    for j,d in enumerate(list(range(16))+[4]*4+[8]*4):
        idle = j<16
        i = 0 if idle else j%4
        dx,dy = mount(d,i%2)
        for k,fetch in enumerate((lambda t,d,i: original(t,d,i,4),read)):
            x = (j%4*2+k)*448 + (142 if j//4==4 else 224)
            y = j//4*332 + (167 if j//4==5 else 210)
            paste(a,x,y,fetch(1280 if idle else 1408,d,i%2))
            paste(a,x+dx*4,y+dy*4,fetch(1152 if idle else 1088,d,i))
    K.png(OUTFILE+'check.png',a.shape[1],a.shape[0],a.tobytes())
    import subprocess
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',
                    OUTFILE+'check.png','--out',DESIGN+'check.jpg'],check=True)
    print('Verified',n,'records and',sum(TABLES.values())*16,'frame lookups')


if step == 'hull':
    draw('hull',range(2),range(16),*HULL,'hull0',20)
elif step in ('turret0','turret8'):
    first = int(step[-1])
    draw('turret',range(4),range(first,first+8),*GUN,step,16)
elif step == 'pack':
    pack()
    check()
elif step == 'check':
    check()
