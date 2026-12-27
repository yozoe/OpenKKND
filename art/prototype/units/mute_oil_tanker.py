"""Evolved oil tanker. Queue steps: preview, render, pack. Run check with numpy Python."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'mute_oil_tanker'
STEP = sys.argv[-1]
CELL, ANCHOR = (108, 94), (49, 45)
if STEP != 'check':
    from common import *
    import vehicles as V
    from hdpack import Pack, load


def model(frame, sheet):
    # Side view spans columns 46..1110. Axles at 208, 805, 944.
    # Widen the track to the game's plan view, compress the drum pitch.
    blue = material('enamel', (.014,.106,.40), .44,.25,.48,7,.09)
    steel = material('steel', (.154,.136,.118), .47,.5,.55,5)
    black = material('frame', (.023,.019,.017), .66,.28)
    glass = material('smoke', (.009,.011,.014), .28,.4)
    drum = material('pitch', (.021,.018,.019), .5,.43,.5,6,.12)
    oil = material('oil', (.005,.003,.003), .24,.15)
    hide = material('hide', (.09,.043,.019))
    bone = material('horn', (.38,.257,.14))
    lamp = material('lamp', (.43,.32,.16), .3,.3)
    red = material('brake', (.32,.018,.004))
    ramp = blue.node_tree.nodes.get('Color Ramp') or next(n for n in blue.node_tree.nodes if n.type=='VALTORGB')
    for p,c in [(.32,(.105,.048,.021)),(.35,(.135,.127,.11)),(.36,(.008,.065,.25))]:
        ramp.color_ramp.elements.new(p).color = (*c,1)

    def solid(mat, rings, bevel=0, smooth=False, closed=True):
        n = len(rings[0])
        faces = [(i,i-i%n+(i+1)%n,i-i%n+(i+1)%n+n,i+n) for i in range(n*(len(rings)-1))]
        if closed:
            faces.extend([tuple(reversed(range(n))),tuple(range(len(faces),len(faces)+n))])
        ob = mesh_object(mat.name, [Vector(v)*PX for ring in rings for v in ring], faces, mat, smooth)
        if smooth and closed:
            for p in ob.data.polygons[-2:]:
                p.use_smooth = False
        if bevel:
            b = ob.modifiers.new('worn edge','BEVEL')
            b.width, b.segments = bevel*PX, 3
            b.harden_normals = True
        ob.matrix_world = Matrix.Translation((0,0,frame*PX*1.18))

    def panel(mat, levels, bevel=.18):
        solid(mat,[[(s*w,y,z) for s,y in [(-1,a),(1,a),(1,b),(-1,b)]] for z,w,a,b in levels],bevel)

    def box(mat,x,y,z,w,l,h,b=.12):
        solid(mat,[[(x+i*w/2,y+j*l/2,Z) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
                   for Z in (z-h/2,z+h/2)],b)

    def pipe(mat, pts, r, n=12, closed=True):
        pts=list(map(Vector,pts))
        rings=[]
        for i,p in enumerate(pts):
            t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
            if i==0:
                a=t.orthogonal().normalized()
            b=t.cross(a).normalized()
            a=b.cross(t)
            radius=r[i] if isinstance(r,list) else r
            rings.append([p+radius*(a*math.cos(q)+b*math.sin(q)) for q in np.arange(n)*2*math.pi/n])
        solid(mat,rings,0,True,closed)

    box(black,0,-1,4.8,15,64,3,.5)
    box(blue,0,14,8,20,34,2,.5)
    box(blue,0,30,7,11,10,2,.45)
    box(steel,0,-34.6,4.7,17,1.6,2)
    box(steel,0,31,6,21,1.3,2)
    # Hood, cab, raked glazing, rolled roof and raised spine.
    panel(blue,[(5,6,-33,-8),(12,7.4,-33,-8),(14,6.6,-31,-8),(14.7,5,-27,-8)],.75)
    panel(blue,[(5,8,-13,1),(13.8,9,-13,1)],.55)
    panel(glass,[(13.5,8.6,-13,.6),(17.6,8,-10,.6)],.4)
    panel(blue,[(17.4,9,-11.2,1.4),(18.9,8.6,-10.6,1.1),(19.6,5.3,-10,.9)],.42)
    panel(blue,[(19.3,2.6,-10,.6),(21.3,1.6,-8,.4)],.35)
    box(blue,0,-22,14.65,1.4,16,.8)
    box(black,0,-33,9,10,1.6,8,.45)
    for x in range(-4,5):
        box(steel,x,-33.86,9,.36,.4,7)
    pipe(steel,[(0,-13,13.7),(0,-10.3,17.5)],.17)
    for y in (-24,-18):
        pipe(steel,[(x,y,z) for x,z in [(-7.4,10),(-7.4,12),(-6.6,14),(-5,14.9),(0,15.2),(5,14.9),(6.6,14),(7.4,12),(7.4,10)]],.51)
    tyres=V.Mesh()
    for s in (-1,1):
        for y,c in [(-24,208),(14.5,805),(24,944)]:
            V.wheel(tyres,sheet,(c,405),64,s*11.25*14,41,y*14,frame*.19,18,(.022,.018,.015))
            # Curved individual mudguards, clipped where rear arches meet.
            angles=np.linspace(-1 if y==24 else -1.45,1 if y==14.5 else 1.45,21)
            rings=[]
            for a in angles:
                rings.append([(s*11.25+x,y+r*math.sin(a),4.65+r*math.cos(a))
                              for x,r in [(-3.3,5.1),(3.3,5.1),(3.3,5.9),(2.6,6.3),(-2.6,6.3),(-3.3,5.9)]])
            solid(blue,rings,.13)
        pipe(blue,[(s*8.55,-12.6,13.6),(s*8,-10,17.6)],.39)
        box(blue,s*8,-.4,15.1,1.4,2,6)
        box(steel,s*9,-3,12, .5,2,.46)
        box(hide,s*9,1,10,1,2.8,9)
        for y in (-21,-19,-17):
            pipe(steel,[(s*6,y,9),(s*8,y,8),(s*8.6,y+1,5),(s*8.6,-10,5)],.68)
        pipe(steel,[(s*8.6,-11,5),(s*8.6,-4,5),(s*9.6,1.6,6),(s*9.6,1.6,22),(s*9.6,2.5,23)],.76,16,False)
        pipe(black,[(s*9.6,1.6,21),(s*9.6,1.6,21.9)],.71)
        pipe(bone,[(0,-34,12),(s*4,-34,12),(s*6,-34,12.7),(s*7.3,-33.8,14),(s*7.7,-33,15.8)],[.79,1,.8,.51,.03])
        for x in (2.6,3.2,3.8):
            pipe(hide,[(s*x,-34,12),(s*(x+.42),-34,12)],1.14)
        pipe(steel,[(s*6,-32,9),(s*6,-34,9)],1.5)
        pipe(lamp,[(s*6,-34,9),(s*6,-34.4,9)],1.14)
        pipe(red,[(s*9,31,6),(s*9,31.9,6)],.76)
    tyres.c = [col * .44 for col in tyres.c]
    tyres.out('tyres',Matrix.Scale(PX/14,4),.88)

    for j,y in enumerate((6,14.8,23.6)):
        def ellipse(z,r):
            return [(r*math.cos(a),y+r*.49*math.sin(a),z) for a in np.arange(44)*math.pi/22]
        solid(drum,[ellipse(z,r) for z,r in [(8.5,8),(9,9),(18,9),(20,8.3),(21,8.3),(21.3,8.7),(21.7,8.65),(21.8,8.1),(21.5,7.95)]],0,True)
        for s in (-1,1):
            box(steel,s*9.15,y,15,.65,.85,13)
            box(steel,s*8.61,y,21.65,1.7,1,.65)
            box(hide,s*9.35,y,19.5,.85,1.4,1)
        pipe(black,[(-5,y,21.5),(-5,y,21.9)],.85)
        pipe(oil,[(2-j,y,21.51),(2-j,y,21.57)],1.46)
        pipe(oil,[(2-j,y,21.57),(4,y+.6,21.57),(7,y+.8,21.63)],[.91,.48,.09])
    pipe(black,[(0,31,8),(0,31,8.5),(0,31,10.5),(0,31,11)],[3.6,4.4,4.4,3.6],32)
    pipe(steel,[(0,31,11),(0,31,11.25)],2)
    pipe(black,[(0,31,11.25),(0,31,11.4)],1.5)
    box(hide,0,31,11.5,9,1,.5)


if STEP in ('preview','render'):
    preview=STEP=='preview'
    sc=reset()
    sheet=V.Sheet(NAME)
    dirs=[0,4,6,8] if preview else range(16)
    w,h=CELL
    ax,ay=ANCHOR
    for f in range(1 if preview else 2):
        V.place(lambda:model(f,sheet),[(math.pi-d*math.pi/8,ground(i*w+ax,f*h+ay+11)) for i,d in enumerate(dirs)])
    mesh_object('ground',[(-20,-50,0),(200,-50,0),(200,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w*len(dirs),h*(1 if preview else 2),4)
    render(sc,NAME+'_'+STEP+'.png',5 if preview else 20,True)


def source(level,d,f):
    u=level.u
    base=level.tab('MOBD')[48]
    t=u(base+832+4*d)
    idle=u(base+704+4*d)
    assert u(t+12)==0xffffffff and u(idle+8)==0 and u(t+4)==u(idle+4)
    fr=u(t+4+4*f)
    ox,oy,_,image=struct.unpack_from('<iiII',level.d,fr)
    return ox,oy,image


if STEP in ('pack','render'):
    p=Pack()
    sheet=load(os.path.join(OUT,NAME+'_render.png'),vivid=1.15,contrast=1.15,blue=1.28)
    for d in range(16):
        # Keep the original hand-placed offsets. Register both poses against
        # the resting silhouette, excluding the cast shadow.
        ox,oy,image=source(p.L,d,0)
        w,h=K.raw_hash(p.L,image)[:2]
        crop=sheet[:CELL[1]*4,d*CELL[0]*4:(d+1)*CELL[0]*4]
        yy,xx=np.nonzero(crop[:,:,3]>200)
        anchor=(round((xx.min()+xx.max()+1)/8+ox-w/2),
                round((yy.min()+yy.max()+1)/8+oy-h/2))
        for f in range(2):
            source(p.L,d,f)
            p.add(NAME,48,832+4*d,d,f,sheet,d,f,CELL,anchor)
        p.add(NAME,48,704+4*d,d,0,sheet,d,0,CELL,anchor)
    p.save(NAME)


def check():
    level=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    palette=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,v,s,count=struct.unpack_from('<4sIII',data)
    assert (magic,v,s,count)==(b'KHDS',1,4,32)
    records={}
    for i in range(count):
        row=struct.unpack_from('<4I4iI',data,20+i*36)
        records[row[:4]]=row[4:]
    bg=np.array([207,174,127])
    pairs={}
    team=[]
    for k in range(32):
        d,f=k%16,k//16
        ox,oy,im=source(level,d,f)
        w,h,px,flags,_=level.sprite(im)
        a=np.frombuffer(px,np.uint8).reshape(h,w)
        orig=np.where((a>0)[...,None],palette[a],bg).repeat(4,0).repeat(4,1)
        x,y,W,H,o=records.pop((K.raw_hash(level,im)[2],w,h,flags&1))
        rgba=np.frombuffer(data,np.uint8,W*H*4,o).reshape(H,W,4)
        mask=np.frombuffer(data,np.uint8,W*H,o+W*H*4).reshape(H,W)
        team.append((mask[rgba[:,:,3]>200]>128).mean())
        rgb=np.minimum(255,rgba[:,:,2::-1]+(255-rgba[:,:,3:])*(bg/255)).astype(np.uint8)
        pairs[k]=[(-4*ox,-4*oy,orig),(x-4*ox,y-4*oy,rgb)]
        if not f:
            ys,xs=np.nonzero(rgba[:,:,3]>200)
            print(d,'offset',round((x+(xs.min()+xs.max()+1)/2)/4-w/2,1),round((y+ys.max()+1)/4-h,1),'size',round(np.ptp(xs)/4,1),round(np.ptp(ys)/4,1))
    print('team',min(team),max(team))
    rows=[[0,16,8,24],[1,7,9],[15,2,6],[10,14],[3,13],[5,11],[4,12]]
    canvas=np.full((1600,1600,3),bg,np.uint8)
    top=0
    for row in rows:
        cells=[pairs[k] for k in row]
        low=min(y for pair in cells for x,y,img in pair)
        high=max(y+len(img) for pair in cells for x,y,img in pair)
        widths=[max(x+img.shape[1] for x,y,img in pair)-min(x for x,y,img in pair) for pair in cells]
        gap=(1600-2*sum(widths))//(3*len(row))
        print(row,widths,gap,high-low)
        assert gap>=0
        left=gap
        for pair,width in zip(cells,widths):
            for x,y,img in pair:
                x+=left-min(i for i,j,q in pair)
                y+=top+3-low
                canvas[y:y+len(img),x:x+img.shape[1]]=img
                left+=width+gap
            left+=gap
        top+=high-low+6
    path=K.R+'art/prototype/out/'+NAME+'_check.png'
    K.png(path,1600,top,canvas[:top].tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',
                    K.R+'art/design/'+NAME+'/check.jpg'],check=True)


if STEP=='check':
    check()
