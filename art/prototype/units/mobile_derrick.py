"""Survivors mobile derrick. Run reference/check with numpy, preview/render/pack in Blender."""
import os
import struct
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import numpy as np
import kknd_assets as K

NAME = 'mobile_derrick'
DESIGN = Path(K.R)/'art/design'/NAME
MOBD, IDLE, MOVE = 0x41, 732, 860
STEP = sys.argv[-1]


def original(level, table, d, f):
    seq = level.u(level.tab('MOBD')[MOBD] + table + 4*d)
    frame = level.u(seq + 4 + 4*f)
    return struct.unpack_from('<ii4xI', level.d, frame)


def reference():
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
    canvas = np.full((6*72, 4*64, 3), 176, np.uint8)
    for i,d in enumerate(list(range(16))+list(range(0,16,2))):
        x,y,o = original(level, MOVE, d, int(i>=16))
        w,h,p,*_ = level.sprite(o)
        a = np.frombuffer(p,np.uint8).reshape(h,w)
        u,v = i%4*64+32-x,i//4*72+38-y
        canvas[v:v+h,u:u+w][a!=0] = pal[a[a!=0]]
    K.png(str(DESIGN/'original.png'),1024,1728,canvas.repeat(4,0).repeat(4,1).tobytes())


if STEP == 'reference':
    reference()

CELL, ANCHOR = (108, 88), (40, 45)
DIRS = range(16)
if STEP in ('preview', 'render', 'pack'):
    from common import PX, SE, ground, camera, mesh_object, reset, render, Matrix
    import vehicles as M
    from math import sin, cos, pi
    from hdpack import Pack, load


def model(sheet, phase):
    # Side profile in sheet pixels, with the vertical stretch seen in the game.
    body, tyre = M.Mesh(), M.Mesh()
    blue = (.018,.18,.63)
    light = (.047,.53,.95)
    steel = (.247,.237,.225)
    dark = (.128,.114,.103)
    copper = (.39,.17,.085)
    shield_grey = (.284,.28,.27)
    rust = (.245,.094,.042)
    chip = (.09,.082,.075)
    oil = (.054,.042,.032)
    rng = np.random.default_rng(65)
    marks = M.Mesh()

    def stain(surface, u, v, w, h, color):
        # Irregular outlines in panel coordinates, identical in both wheel poses.
        angles = np.arange(12)*pi/6
        r = rng.uniform(.57,1.16,12)
        marks.add([surface(u+w*k*cos(a),v+h*k*sin(a)) for k,a in zip(r,angles)],
                  [tuple(range(12))],color)
    W = Matrix.Scale(PX*.096,4)
    for s in (-1,1):
        for j in range(3):
            i = len(tyre.v)
            y = (j-1)*158
            M.wheel(tyre,sheet,(162+158*j,503),77,s*102,73,y,0,16,(.212,.164,.119))
            # Bake ochre dust into the shoulders and individual tread blocks before rotation.
            for idx in range(i,len(tyre.v)):
                v = tyre.v[idx]
                angle = np.arctan2(v[:,1]-y,v[:,2]-77)
                dirt = np.clip((np.hypot(v[:,1]-y,v[:,2]-77)-41)/35,0,1)
                dirt *= .55+.26*np.cos(9*angle+j)+.18*np.sin(17*angle+s)
                tyre.c[idx] = tyre.c[idx]*(1.18-.42*dirt[:,None])+dirt[:,None]*[.177,.115,.067]
                a = phase*pi/16
                v[:,1:] = (v[:,1:] - [y,77]) @ [[cos(a),-sin(a)],[sin(a),cos(a)]] + [y,77]
            for radius,offset,col in [(39,0,(.265,.23,.202)),(30,4,(.123,.106,.095)),(18,8,(.38,.345,.31))]:
                edge = s*(173+offset)
                tyre.tube([(edge-s*8,y,77),(edge,y,77),(edge+s*2,y,77)],
                          [radius,radius,0],col,12)
    tyre.out('treads',W,.8)
    # Closed sections, ordered counterclockwise looking at the outer face.
    def prism(points, delta, color):
        n = len(points)
        faces = [tuple(reversed(range(n))),tuple(range(n,2*n))]
        faces += [(k,(k+1)%n,(k+1)%n+n,k+n) for k in range(n)]
        body.add(np.vstack([points,np.array(points)+delta]),faces,color)

    def deck(x,y,w,h,c,z,t,color):
        pts = [(x+i,y+j,z) for i,j in [(-w+c,-h),(w-c,-h),(w,-h+c),(w,h-c),
                                        (w-c,h),(-w+c,h),(-w,h-c),(-w,-h+c)]]
        prism(pts,(0,0,t),color)

    def disc(x,y,z,r,t,color,n=32):
        prism([(x+r*cos(i*2*pi/n),y+r*sin(i*2*pi/n),z) for i in range(n)],(0,0,t),color)

    deck(0,0,108,206,36,60,138,dark)
    deck(0,0,171,226,48,154,66,blue)
    deck(0,0,209,226,78,204,12,dark)
    deck(0,0,216,230,85,215,28,steel)
    for s in (-1,1):
        for t in (-1,1):
            x,y = s*148,t*153
            deck(x,y,44,44,16,201,55,steel)
            deck(x,y,35,35,13,255,9,(.258,.245,.23))
            disc(x,y,264,7,4,dark,6)
            stain(lambda u,v:(u,v,264.4),x+3*s,y-2*t,17,13,rust)
            stain(lambda u,v:(u,v,243.4),s*88,t*85,24,15,oil)
            stain(lambda u,v:(u,v,243.4),s*101,t*98,9,7,oil)
            stain(lambda u,v:(u,v,243.4),s*203,t*52,9,27,chip)
            stain(lambda u,v:(s*216.4,u,v),t*66,225,38,9,(.275,.16,.078))
            body.box((s*184-6,t*78-21,137),(s*184+6,t*78+21,194),blue)
            body.box((s*184-9,t*78-14,154),(s*184+9,t*78+14,167),dark)

    # Copper flanges and cap, traced from the top and side views.
    for z,r,t,c in [(243,107,14,dark),(255,104,25,copper),(278,88,256,steel),
                    (331,90,5,dark),(478,90,5,dark),(531,96,10,dark),
                    (539,100,23,copper),(561,76,26,blue),(586,34,9,dark)]:
        disc(0,0,z,r,t,c)
    disc(0,0,594,24,19,steel,6)
    for i in range(10):
        a = i*pi/5
        disc(87*cos(a),87*sin(a),562,9,10,steel,6)
        disc(94*cos(a),94*sin(a),280,7,7,dark,6)

    # Three folding panels with striped faces and recessed hinge pins.
    for dx,dy in [(0,1),(-1,0),(1,0)]:
        def point(u,v,z):
            return (dy*u+dx*v,dy*v-dx*u,z)
        def plate(lo,hi,offset,t,c,inset=0):
            def edge(k,s):
                return point(s*(60+11*k-inset),96+167*k,452-160*k+offset)
            prism([edge(lo,-1),edge(lo,1),edge(hi,1),edge(hi,-1)],(0,0,t),c)
        plate(0,1,-22,24,dark)
        plate(0,1,1,16,blue)
        for k in (.27,.61):
            plate(k,k+.105,17,2,light,2)
        for s in (-1,1):
            def skin(u,v):
                return point(u,v,470-160*(v-96)/167)
            for v in (120,174,225,253):
                u = s*(53+11*(v-96)/167)
                stain(skin,u,v,6,9,chip)
                stain(skin,u-s*4,v+2,3,5,steel)
            stain(skin,31*s,257,15,5,rust)
            body.tube([point(49*s,74,455),point(49*s,119,432)],15,dark)
            body.tube([point(45*s,106,449),point(74*s,106,449)],11,steel)
            body.tube([point(s*49,119,245),point(s*49,218,329)],10,dark)
            for k in (.06,.94):
                disc(*point(s*(49+11*k),96+167*k,469-160*k),5,6,steel,6)
    # Front shield outline from the front elevation, including the short tongue.
    outline = [(-56,0),(56,0),(56,77),(121,144),(121,284),(65,345),
               (-65,345),(-121,284),(-121,144),(-56,77)]
    def shield(x,h):
        return (x,-263+.49*h,241+h)
    prism([shield(x,h) for x,h in outline],(0,-13,6),shield_grey)
    def face(u,h):
        return (u,-276.6+.49*h,247+h)
    for x,h in [(-110,211),(111,191),(-28,335),(45,52),(-45,66)]:
        stain(face,x,h,8,14,(.18,.166,.148))
    for s in (-1,1):
        for x,h in [(41,19),(105,156),(105,277),(54,330)]:
            stain(face,x*s,h-3,12,14,rust)
            x,y,z = shield(x*s,h)
            body.tube([(x,y-10,z+6),(x,y-18,z+10),(x,y-19,z+11)],[7,7,0],dark,8)
        body.tube([(s*62,-103,240),(s*62,-177,366),(s*62,-68,476)],14,dark)
    for vertices in body.v + marks.v:
        vertices[:,2] += np.interp(vertices[:,2], [137,243,613], [0,42,30])
    marks.out('weathering',W,.85,.04,False)
    ob = body.out('derrick',W,.71,.15,False,3.2)
    # Local coordinates keep the patina registered when the rig changes heading.
    nt = ob.data.materials[0].node_tree
    bsdf = nt.nodes['Principled BSDF']
    base = bsdf.inputs['Base Color']
    if nt.nodes.get("Noise Texture"):
        return  # Both wheel poses use this material.
    coords = nt.nodes.new('ShaderNodeTexCoord')
    noise = nt.nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = .041
    noise.inputs['Detail'].default_value = 3
    nt.links.new(coords.outputs['Object'],noise.inputs['Vector'])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    for stop,pos,value in zip(ramp.color_ramp.elements,(.32,.62),(.87,1.067)):
        stop.position = pos
        stop.color = (value,value,value,1)
    nt.links.new(noise.outputs['Fac'],ramp.inputs[0])
    multiply = nt.nodes.new('ShaderNodeVectorMath')
    multiply.operation = 'MULTIPLY'
    nt.links.new(base.links[0].from_socket,multiply.inputs[0])
    nt.links.new(ramp.outputs[0],multiply.inputs[1])
    nt.links.new(multiply.outputs[0],base)


def draw(preview):
    sc = reset()
    sheet = M.Sheet(NAME)
    dirs = [0,4,6,8] if preview else DIRS
    cw,ch = CELL
    ax,ay = ANCHOR
    rows = 1 if preview else 2
    for r in range(rows):
        M.place(lambda: model(sheet,r), [(pi-d*pi/8,ground(i*cw+ax,r*ch+ay+11))
                                          for i,d in enumerate(dirs)])
    w,h = cw*len(dirs),ch*rows
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                          (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher = True
    camera(sc,w,h,4)
    render(sc,NAME+'_'+STEP+'.png',5 if preview else 18,transparent=True)


if STEP in ('preview','render'):
    draw(STEP=='preview')


def frames():
    for table,count in [(MOVE,2),(IDLE,1)]:
        for d in DIRS:
            for f in range(count):
                yield table,d,f


if STEP == 'pack':
    pack = Pack()
    data = load(str(Path(K.R)/'art/prototype/out/mobile_derrick_render.png'),
                vivid=1.13,contrast=1.12,blue=1.22)
    # The tall rig casts well past the original footprint. Feather only
    # translucent shadow pixels outside the contact area, in premultiplied space.
    yy,xx = np.indices((CELL[1]*4,CELL[0]*4))
    radius = np.hypot((xx-4*ANCHOR[0])/157,(yy-4*ANCHOR[1]-53)/75)
    fade = np.clip((1-radius)*4,0,1)
    for r in range(2):
        for d in DIRS:
            c = data[r*352:(r+1)*352,d*432:(d+1)*432]
            shadow = (c[:,:,3]<227) & (c[:,:,:3].max(2)<20)
            c[shadow] = np.rint(c[shadow]*fade[shadow,None]).astype(np.uint8)
    for table,d,f in frames():
        pack.add(NAME,MOBD,table+4*d,d,f,data,d,f,CELL,ANCHOR)
    pack.save(NAME)


def check():
    import subprocess
    level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
    blob = (Path(K.R)/'bin/HD/mobile_derrick.hds').read_bytes()
    magic,ver,scale,count,color = struct.unpack_from('<4s4I',blob)
    assert (magic,ver,scale) == (b'KHDS',1,4)
    directory = {}
    for i in range(count):
        row = struct.unpack_from('<4I4iI',blob,20+36*i)
        directory[row[:4]] = row[4:]
    used = set()
    sand = np.array([200,164,116])
    canvas = np.tile(sand.astype(np.uint8),(1640,1640,1))
    coverage = []
    # Show both movement frames together for east and southeast.
    order = [(d,f) for d in [12,13,14,15,*range(12)] for f in range(2 if d in (4,6) else 1)]
    for table,d,f in frames():
        ox,oy,image = original(level,table,d,f)
        w,h,p,flags,_ = level.sprite(image)
        key = (K.raw_hash(level,image)[2],w,h,flags&1)
        used.add(key)
        x,y,cw,ch,o = directory[key]
        rgba = np.frombuffer(blob,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask = np.frombuffer(blob,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        a = rgba[:,:,3]
        coverage.append(mask[a>240].mean()/255)
        if table!=MOVE or (d,f) not in order:
            continue
        i = order.index((d,f))
        left,top = i%3*532+117-4*ox,i//3*266+[151,151,145,138,136,136][i//3]-4*oy
        indices = np.frombuffer(p,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        canvas[top:top+h*4,left:left+w*4] = np.where(indices[:,:,None]>0,pal[indices],sand)
        u,v = left+250+x,top+y
        assert u>=0 and v>=0 and u+cw<=1596 and v+ch<=1596,(d,u,v,cw,ch)
        area = canvas[v:v+ch,u:u+cw]
        area[:] = np.minimum(255,rgba[:,:,2::-1]+area.astype(float)*(1-a[:,:,None]/255))
    assert len(used)==count and min(coverage)>.1
    print('Verified',count,'sprites. Team mask range',min(coverage),max(coverage))
    path = Path(K.R)/'art/prototype/out/mobile_derrick_check.png'
    K.png(str(path),1596,1596,canvas[:1596,:1596].tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95',str(path),
                    '--out',str(DESIGN/'check.jpg')],check=True)


if STEP == 'check':
    check()
