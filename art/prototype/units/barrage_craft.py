"""Queued Blender steps: preview, hull, launcher, pack. Standalone numpy Python: check."""
import os, sys, struct
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

NAME = 'barrage_craft'
DESIGN = Path(K.R)/'art/design'/NAME
STEP = sys.argv[-1]
PARTS = {'hull': (832, (80,72), (36,40)), 'launcher': (704,(54,50),(27,25))}
if STEP != 'check':
    from common import *
    from vehicles import Mesh, place, grid_faces
    from hdpack import Pack, load

blue = (.005,.071,.35)
azure = (.009,.115,.49)
navy = (.006,.035,.16)
steel = (.163,.161,.158)
rim = (.235,.225,.21)
tube = (.107,.106,.104)
alloy = (.123,.119,.114)
iron = (.064,.061,.058)
black = (.018,.016,.016)
glass = (.012,.021,.033)


def block(m, c, pos, size):
    m.box(np.array(pos)-np.array(size)*.5, np.array(pos)+np.array(size)*.5, c)


def loft(m, c, rows):
    # Sections from nose to stern: station, half breadth, bottom, roof, chine.
    points = []
    for y,w,b,t,k in rows:
        points.extend((x,y,z) for x,z in [(-w,b+k),(-w+k,b),(w-k,b),
                      (w,b+k),(w,t-k),(w-k,t),(-w+k,t),(-w,t-k)][::-1])
    m.add(points,grid_faces(len(rows),8),c)


def nozzle(m,x,y,z,r,s):
    for a,b,u,v,c in [(0,.76,1,1,alloy),(.76,.84,1,1.06,iron),(.84,1,1.06,1,rim),
                      (1,1.01,1,.79,alloy),(1.01,.65,.79,.72,black)]:
        m.tube([(x,y+s*a*r,z),(x,y+s*b*r,z)],[u*r,v*r],c,24)
    m.tube([(x,y+s*.63*r,z),(x,y+s*.66*r,z)],.78*r,(.004,)*3,24)


def weather(ob, dusty=False):
    # Object coordinates follow each copy through all sixteen rotations.
    nt = ob.data.materials[0].node_tree
    if nt.nodes.get('Patina'):
        return
    def node(kind):
        return nt.nodes.new('ShaderNode'+kind)
    def link(src, dest, slot):
        nt.links.new(src, dest.inputs[slot])
    coord = node('TexCoord')
    coord.name = 'Patina'
    noise = node('TexNoise')
    link(coord.outputs['Object'],noise,'Vector')
    noise.inputs['Scale'].default_value = .46
    noise.inputs['Detail'].default_value = 3
    bsdf = nt.nodes['Principled BSDF']
    bsdf.inputs['Specular IOR Level'].default_value = .37
    base = bsdf.inputs['Base Color'].links[0].from_socket
    def ramp(src,lo,hi,start,end):
        n = node('MapRange')
        link(src,n,0)
        for i,v in enumerate((lo,hi,start,end),1):
            n.inputs[i].default_value = v
        return n.outputs[0]
    def mix(src,fac,color,mode):
        n = node('MixRGB')
        n.blend_type = mode
        link(fac,n,0)
        link(src,n,1)
        n.inputs[2].default_value = (*color,1)
        return n.outputs[0]
    grain = noise.outputs['Fac']
    base = mix(base,ramp(grain,.28,.69,.32,0),(.18,.17,.16),'MULTIPLY')
    if dusty:
        xyz = node('SeparateXYZ')
        link(coord.outputs['Object'],xyz,0)
        if ob.name.startswith('pontoon'):
            # Scuffs concentrated on the exposed upper shoulders of the pontoons.
            shoulder = node('Math')
            shoulder.operation = 'MULTIPLY'
            link(ramp(grain,.59,.66,0,1),shoulder,0)
            link(ramp(xyz.outputs['Z'],9,13,0,1),shoulder,1)
            base = mix(base,shoulder.outputs[0],chip,'MIX')
        height = node('Math')
        height.operation = 'MULTIPLY_ADD'
        link(grain,height,0)
        height.inputs[1].default_value = 7
        link(xyz.outputs['Z'],height,2)
        base = mix(base,ramp(height.outputs[0],6,11,.7,0),(.103,.069,.042),'MIX')
    link(base,bsdf,'Base Color')


def scar(m, x, y, z, length, width, color):
    # Broken outlines on horizontal plate edges, in original sprite pixels.
    outline = [(-.5,0),(-.28,-.46),(-.1,-.3),(.2,-.5),(.5,-.15),
               (.32,.05),(.4,.32),(.06,.5),(-.15,.2),(-.42,.3)]
    m.add([(x+a*length,y+b*width,z) for a,b in outline],[tuple(range(len(outline)))],color)


rust = (.155,.049,.014)
oil = (.015,.012,.009)
chip = (.045,.042,.039)


def finish(body, detail, pipes, dusty=False):
    W = Matrix.Scale(PX,4)
    weather(body.out('cast', W,.56,.17,False,.33),dusty)
    weather(detail.out('trim', W,.56,.23,False,.085),dusty)
    weather(pipes.out('turned', W,.455,.32),dusty)


def hull():
    m,d,p = Mesh(),Mesh(),Mesh()
    # Top outline from sheet x=727..1265, axis at 1014, half-span 203.
    loft(m,black,[(-25,5,2,6,1),(-17,12,.3,6,1.7),(-12,20,.2,6,2),
                  (-8,22,0,6,2),(11,22,0,6,2),(20,13,.5,6,2),(21,10,1,6,1)])
    loft(m,iron,[(-26,5,4,7,1),(-15,11,3,11,2),(-9,13,3,13,2),(18,13,3,13,2),(22,10,4,10,1)])
    loft(m,alloy,[(-26,5,6,8,.65),(-21,8,6,11,1),(-10,12,6,14,2),
                  (17,12,6,14,2),(21,10,6,12,1)])
    loft(m,glass,[(-23,5.5,8,10,.5),(-20,7,9,13,1),(-13,10.5,11,16,1),(-10,10.8,11,16,1)])
    loft(m,steel,[(-20,5,13,13.7,.25),(-13,10,14,16.7,1),(-10,11,11,18,1.6),
                   (16,11,11,18,1.8),(20,10,10,16,1.4)])
    loft(m,steel,[(-26.4,4.6,6.5,8,.4),(-23,5.4,7.5,10.5,.6)])
    block(d,alloy,(0,-7,18),(16,5.2,.38))
    block(d,steel,(0,-7,18.23),(15.4,4.6,.24))
    for s in (-1,1):
        for y in (-6,9.4):
            # Rounded pressure housings. Narrow dark seams at each end cap.
            x = s*16.8
            pod = Mesh()
            block(pod,blue,(x,y,8.2),(12.3,14.7,11.8))
            shell = pod.out('pontoon',Matrix.Scale(PX,4),.51,.19,False,4.6)
            shell.modifiers[0].segments=5
            weather(shell,True)
            edge = (1 if y<0 else -1)*s
            scar(d,x-s*1.3,y+edge*2.85,14.26,2.5,.68,chip)
            scar(d,x-s*2.55,y-edge*1.6,14.26,.58,1.6,chip)
            scar(d,s*18.4,y-edge*1.85,14.27,1.75,1.1,rust)
            for j in (-1,1):
                block(d,navy,(x,y+j*3.35,14.11),(6.8,.22,.14))
                block(d,navy,(s*22.96,y+j*3.35,8.2),(.15,.22,6.5))
            block(d,azure,(x,y,14.12),(5.6,6.25,.24))
            block(d,iron,(s*18.5,y,14.35),(1.2,3.7,.44))
            block(d,rim,(s*18.5,y,14.59),(.56,3,.23))
            block(d,black,(s*23,y,7.9),(.25,4.8,2.6))
            for z in (7,7.9,8.8):
                block(d,alloy,(s*23.18,y,z),(.24,4.6,.24))
        scar(d,s*7.6,16,18.29,3.4,1.55,oil)
        scar(d,s*6.7,17.2,18.12,2.3,.86,oil)
        scar(d,s*5.4,-9.55,18.03,2.65,.66,chip)
        scar(d,s*8.75,-6,18.04,.8,2.6,rim)
        scar(d,s*8.8,14.7,18.08,1.3,2.7,oil)
        scar(d,s*7,-8.55,18.37,1.7,1.15,rust)
        scar(d,s*11,-2,19.23,2.2,1.7,rust)
        scar(d,s*10,5.32,19.23,2.85,.68,chip)
        nozzle(p,s*5.4,20.5,9,4,1)
        block(d,iron,(s*5.8,14,18.08),(5.4,5.6,.35))
        for j in range(5):
            block(d,alloy,(s*5.8,12+j,18.3),(4.8,.42,.34))
        p.tube([(s*5.5,-23,10),(s*5,-20,13.5)],.24,alloy)
        for y in (-8.6,-5.4):
            p.tube([(s*7,y,18.3),(s*7,y,18.55)],.26,iron)
        for y in (8,17):
            block(d,alloy,(s*5.4,y,18.03),(8.8,.2,.13))
        block(d,alloy,(s*8.3,-7,18.1),(.3,5,.26))
        block(d,iron,(s*3.2,-26.4,7.2),(1.7,.3,.69))
    loft(m,blue,[(-3.6,12,10,18.7,2),(-3,15,8,19.2,3),(5.7,15,8,19.2,3),(6.3,12,10,18.7,2)])
    for s in (-1,1):
        block(m,blue,(s*16,1.6,11),(11,6.5,8.5))
        for y in (-2,5):
            p.tube([(s*11,y,19),(s*11,y,19.45)],.39,alloy)
    for z,r,col in [(19,8,navy),(19.5,6.8,iron),(20,6,alloy),(20.5,5,black)]:
        p.tube([(0,2.5,z),(0,2.5,z+.6)],r,col,32)
    finish(m,d,p,True)


def launcher():
    m,d,p = Mesh(),Mesh(),Mesh()
    p.tube([(0,0,-5.7),(0,0,-2.4)],5.2,iron,32)
    block(m,navy,(0,4,-2.8),(13,19,2.4))
    for x in (-5.65,0,5.65):
        p.tube([(x,-12.5,0),(x,10,0)],2.78,tube,24)
        nozzle(p,x,-12.4,0,2.77,-1)
    for y,length in [(-2,4.4),(12.4,10.8)]:
        loft(m,blue,[(y+t*length/2,9,-4,4.5,1.65) for t in (-1,1)])
        block(d,azure,(0,y,4.52),(13.9,length-.65,.28))
        scar(d,-4,y-length/2+.55,4.68,2.7,.65,chip)
        scar(d,2.2,y+length/2-.62,4.68,3.1,.77,chip)
        scar(d,4.25,y+length/2-.55,4.68,.85,.5,rim)
        scar(d,-6,y+length/2-1,4.69,1.75,1.22,rust)
        for s in (-1,1):
            for t in (-1,1):
                yy=y+t*(length/2-1)
                p.tube([(s*6,yy,4.5),(s*6,yy,4.9)],.4,alloy)
    block(m,navy,(0,18,0),(15,3,6.7))
    for s in (-1,1):
        for z in (-1.4,0,1.4):
            block(d,black,(9*s,13,z),(.32,5,.82))
    finish(m,d,p)


def draw(part, dirs, preview):
    sc=reset()
    _,(w,h),(x,y)=PARTS[part]
    place(hull if part=='hull' else launcher,
          [(math.pi-i*math.pi/8,ground(j*w+x,y+(2 if part=='hull' else 1))) for j,i in enumerate(dirs)])
    width=w*len(dirs)
    if part=='hull':
        a,b=width*PX+20,h*PX/SE+20
        mesh_object('floor',[(-20,-b,0),(a,-b,0),(a,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,width,h,4)
    render(sc,NAME+'_'+('preview_' if preview else '')+part+'.png',5 if preview else 24,transparent=True)


if STEP=='preview':
    for part in PARTS:
        draw(part,[0,4,6,8],True)
elif STEP in PARTS:
    draw(STEP,range(16),False)
elif STEP=='pack':
    pack=Pack()
    for part,(table,cell,anchor) in PARTS.items():
        sheet=load(os.path.join(OUT,NAME+'_'+part+'.png'),vivid=1.13,contrast=1.13)
        for i in range(16):
            pack.add(part,2,table+4*i,i,0,sheet,i,0,cell,anchor)
    pack.save(NAME)


def check():
    data = (Path(K.R)/'bin/HD'/f'{NAME}.hds').read_bytes()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,32)
    entries={}
    for i in range(count):
        v,w,h,m,*entry=struct.unpack_from('<4I4iI',data,20+i*36)
        entries[v,w,h,m]=entry
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
    base=level.tab('MOBD')[2]
    canvas=np.full((1560,1584,3),(200,164,116),np.uint8)
    masks=[]
    used=set()
    # The last two cells test independent turret headings on the single-frame hull.
    for i in range(18):
        cx,cy=528*(i%3)+128,260*(i//3)+154
        tx=ty=0
        for table,direction in [(832,i%16),(704,i if i<16 else (4,11)[i-16])]:
            a=level.u(base+table+direction*4)
            assert a+4 in level.ptr and a+8 not in level.ptr
            f=level.u(a+4)
            ox,oy=struct.unpack_from('<ii',level.d,f)
            im=level.u(f+12)
            w,h,px,flags,_=level.sprite(im)
            x,y=cx+4*(tx-ox),cy+4*(ty-oy)
            index=np.frombuffer(px,'u1').reshape(h,w).repeat(4,0).repeat(4,1)
            canvas[y:y+4*h,x:x+4*w][index!=0]=pal[index[index!=0]]
            key=(K.raw_hash(level,im)[2],w,h,flags&1)
            used.add(key)
            dx,dy,W,H,o=entries[key]
            pixels=np.frombuffer(data,'u1',W*H*4,o).reshape(H,W,4).astype(float)
            mask=np.frombuffer(data,'u1',W*H,o+W*H*4).reshape(H,W)
            masks.append(np.sum((mask>128)&(pixels[:,:,3]>128))/np.sum(pixels[:,:,3]>128))
            x+=264+dx
            y+=dy
            dst=canvas[y:y+H,x:x+W]
            dst[:]=np.minimum(255,pixels[:,:,2::-1]+dst*(1-pixels[:,:,3:]/255))
            if table==832:
                kind,tx,ty=struct.unpack_from('<iii',level.d,level.u(f+24))
                assert kind==0
                tx,ty=tx//256,ty//256
    assert len(used)==count and min(masks)>.1
    print(count,'records, team coverage',min(masks),max(masks))
    K.png(K.R+'art/prototype/out/'+NAME+'_check.png',1584,1560,canvas.tobytes())


if STEP=='check':
    check()
