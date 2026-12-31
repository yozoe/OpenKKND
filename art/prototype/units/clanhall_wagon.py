"""Clanhall wagon. Run reference with Blender's Python, preview and pack via the Blender queue."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'clanhall_wagon'
DESIGN = K.R + 'art/design/' + NAME + '/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[14]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)

def original(d, f, table=832):
    seq = L.u(B+table+4*d)
    assert L.u(seq+(3 if table==832 else 2)*4)==0xffffffff
    frame = L.u(seq+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,frame)
    im = L.u(frame+12)
    w,h,data,fl,p = L.sprite(im)
    return x,y,np.frombuffer(data,np.uint8).reshape(h,w),im

if sys.argv[-1]=='reference':
    a=np.full((8*104,4*108,3),160,np.uint8)
    for d in range(16):
        for f in range(2):
            x,y,p,i=original(d,f)
            if not f: assert original(d,0,704)[3]==i
            h,w=p.shape
            print(d,f,-x,-y,w-x,h-y,i-B)
            X,Y=d%4*108+54-x,(d//4+4*f)*104+54-y
            a[Y:Y+h,X:X+w][p!=0]=PAL[p[p!=0]]
    K.png(DESIGN+'original.png',864,1664,a.repeat(2,0).repeat(2,1).tobytes())
    sys.exit()

def check():
    import subprocess
    blob=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    count=struct.unpack_from('<I',blob,12)[0]
    entries={}
    for i in range(count):
        v,w,h,m,*data=struct.unpack_from('<4I4iI',blob,20+i*36)
        entries[w,h,v,m]=data
    assert len(entries)==32
    cw,ch=600,536
    a=np.full((ch*6,cw*6,3),(190,156,105),np.uint8)
    ratios=[]
    for idx,(d,f) in enumerate([(d,0) for d in range(16)]+[(2,1),(6,1)]):
        x,y,p,i=original(d,f)
        xx,yy=idx%3*2*cw+252,idx//3*ch+268
        q=p.repeat(4,0).repeat(4,1)
        dest=a[yy-4*y:yy-4*y+len(q),xx-4*x:xx-4*x+q.shape[1]]
        dest[q!=0]=PAL[q[q!=0]]
        dx,dy,w,h,o=entries[(*K.raw_hash(L,i),L.u(i+4)&1)]
        px=np.frombuffer(blob,np.uint8,4*w*h,o).reshape(h,w,4)
        mask=np.frombuffer(blob,np.uint8,w*h,o+4*w*h).reshape(h,w)
        ratios.append((mask[px[...,3]>242]>127).mean())
        X,Y=xx+cw-4*x+dx,yy-4*y+dy
        dest=a[Y:Y+h,X:X+w]
        dest[:]=np.minimum(255,px[...,2::-1]+dest*(1-px[...,3:]/255))
    print('Team coverage',min(ratios),max(ratios))
    path=os.path.join(K.R+"art/prototype/out",NAME+'_check.png')
    K.png(path,a.shape[1],a.shape[0],a.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',path,'--out',DESIGN+'check.jpg'],check=True)

if sys.argv[-1]=='check':
    check()
    sys.exit()

from common import *
import vehicles as M
from hdpack import Pack, load
from math import sin, cos, pi

CELL, ANCHOR = (156,136),(62,66)
import subprocess
step=sys.argv[-1]
HEIGHTS=[56,65,53,59,56,55,53,61,55,58]
def box(m,x,y,z,w,l,h,c):
    m.box((x-w/2,y-l/2,z-h/2),(x+w/2,y+l/2,z+h/2),c)

def block():
    m=M.Mesh()
    c=(.3,)*3
    for s in [-1,1]:
        for j,h in enumerate(HEIGHTS):
            box(m,s*21.5,(j-4.5)*6,(h+19)/2,3,6,h-19,c)
        for j in range(10):
            h=56-abs(j-4.5)*1.1
            box(m,(j-4.5)*4.3,s*28,(h+19)/2,4.3,4,h-19,c)
        box(m,s*10,-32,29,6,6,30,c)
        for y in [-17,15]:
            m.tube([(s*x,y,15) for x in [29,36,36,40.5]],[15,15,7,7],c,48)
    m.out("Block",Matrix.Scale(PX,4),.8,0,False)

def draw(dirs,mode,batch=0):
    sc=reset()
    cw,ch=CELL
    ax,ay=ANCHOR
    rows=2 if mode=='part' else 1
    for f in range(rows):
        M.place(block if mode=='block' else lambda: wagon(f),
                [(pi-d*pi/8,ground(i*cw+ax+(-2 if d==0 else 0),f*ch+ay+13)) for i,d in enumerate(dirs)])
    w,h=cw*len(dirs),ch*rows
    # Original diagonal drawings foreshorten the ground footprint more than
    # the cardinals. Compress depth about the axle centre, keeping Z and contact.
    for ob in list(sc.objects):
        if ob.type=='MESH':
            d=dirs[round((ob.location.x/PX-ax)/cw)]
            col=round((ob.location.x/PX-ax)/cw)
            row=round((-ob.location.y*SE/PX-ay-13)/ch)
            at=ground(col*cw+ax+(-2 if d==0 else 0),row*ch+ay+13)
            offset=ob.location.copy()-at
            depth=1-.12*sin(d*pi/4)**2
            root=bpy.data.objects.new('Ground projection',None)
            sc.collection.objects.link(root)
            root.location=at
            root.scale.y=depth
            ob.parent=root
            ob.location=offset
    if mode!='block':
        mesh_object('ground',[(-20,-50,0),(200,-50,0),(200,20,0),(-20,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    file=NAME+'_'+mode+(str(batch) if mode=='part' else '')+'.png'
    render(sc,file,{'block':3,'preview':6,'part':12}[mode],True)
    if mode=='block':
        px=load(os.path.join(OUT,file),1,1)
        tiles=[]
        for j,d in enumerate(dirs):
            x,y,p,i=original(d,0)
            a=np.full((ch,cw,3),175,np.uint8)
            a[ay-y:ay-y+len(p),ax-x:ax-x+p.shape[1]][p>0]=PAL[p[p>0]]
            a=a.repeat(4,0).repeat(4,1)
            b=px[:,4*j*cw:4*(j+1)*cw]
            yy,xx=np.where(b[...,3]>127)
            print(d,xx.min()/4-ax,yy.min()/4-ay,xx.max()/4-ax,yy.max()/4-ay)
            over=a*(1-b[...,3:4]/510)+.5*b[...,2::-1]
            tiles.append(np.hstack([a,over.astype(np.uint8)]))
        rgb=np.vstack(tiles)
        path=os.path.join(OUT,NAME+'_outline.png')
        K.png(path,rgb.shape[1],len(rgb),rgb.tobytes())
        subprocess.run(['sips','-Z','1600','-s','format','jpeg',path,'--out',DESIGN+'outline.jpg'],check=True)

if step=='block':
    draw([0,4,8,6,12],'block')

def jpg(rgb,name):
    tmp=os.path.join(OUT,NAME+'_'+name+'.png')
    K.png(tmp,rgb.shape[1],len(rgb),rgb.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',tmp,'--out',DESIGN+name+'.jpg'],check=True)

def gallery():
    im=bpy.data.images.load(DESIGN+'gameview.png')
    p=np.empty(1024*1536*4,np.float32)
    im.pixels.foreach_get(p)
    drawing=p.reshape(1024,1536,4)[::-1,:1024,:3]*255
    sand=(191,157,109)
    a=np.full((1024+3*256,2304,3),sand,np.uint8)
    a[:1024,:1024]=drawing
    for row,path in enumerate([OUT+'/queue/'+NAME+'-v1.hds',K.R+'bin/HD/'+NAME+'.hds']):
        b=open(path,'rb').read()
        for j in range(8):
            x,y,q,i=original(j*2,0)
            tile=np.full((512,576,3),sand,np.uint8)
            X,Y=240-4*x,264-4*y
            if row==0:
                part=q.repeat(4,0).repeat(4,1)
                tile[Y:Y+len(part),X:X+part.shape[1]][part>0]=PAL[part[part>0]]
                a[1024:1280,j*288:j*288+288]=tile.reshape(256,2,288,2,3).mean((1,3))
                tile[:]=sand
            dx,dy,w,h,o=struct.unpack_from('<4iI',b,36+j*144)
            px=np.frombuffer(b,np.uint8,4*w*h,o).reshape(h,w,4)
            X+=dx
            Y+=dy
            dest=tile[Y:Y+h,X:X+w]
            dest[:]=(px[...,2::-1]+dest*(1-px[...,3:]/255)).clip(0,255)
            t=1280+row*256
            a[t:t+256,j*288:j*288+288]=tile.reshape(256,2,288,2,3).mean((1,3))
            if row and j in (0,2,3,5):
                n=(0,2,3,5).index(j)
                a[n//2*512:n//2*512+512,1088+n%2*576:1664+n%2*576]=tile
    jpg(a,'wasteland')

def read_sheet(suffix):
    return load(os.path.join(OUT,NAME+'_'+suffix+'.png'),1.12,1.15,1.05)

def pack():
    p=Pack()
    for batch in range(4):
        sheet=read_sheet('part%d'%batch)
        for t,n in [(832,2),(704,1)]:
            for col in range(4):
                d=batch*4+col
                assert original(d,0,704)[3]==original(d,0)[3]
                for f in range(n):
                    p.add(NAME,14,t+4*d,d,f,sheet,col,f,CELL,ANCHOR)
    assert len(p.found)==32
    p.save(NAME)
    check()
    gallery()

def preview():
    dirs=[6,0,4,8]
    draw(dirs,'preview')
    px=read_sheet('preview')
    rgb=(px[...,2::-1]+(1-px[...,3:4]/255)*np.array([191,157,109])).clip(0,255)
    rgb=np.vstack(np.split(np.hstack([rgb[40:464,j*624+32:j*624+536] for j in range(4)]),2,axis=1))
    K.png(OUT+'/'+NAME+'_proof.png',rgb.shape[1],len(rgb),rgb.astype(np.uint8).tobytes())
    p=Pack()
    for j,d in enumerate(dirs):
        p.add(NAME,14,832+4*d,d,0,px,j,0,CELL,ANCHOR)
    data=struct.pack('<4s4I',b'KHDS',1,4,len(dirs),0)
    for key,(x,y,w,h,o,_) in p.found.items():
        data+=struct.pack('<4I4iI',*key,x,y,w,h,20+36*len(dirs)+o)
    open(OUT+'/'+NAME+'_proof.hds','wb').write(data+p.blob)
    rgb=px[...,:3][(px[...,3]>242)&(px[...,:3].max(-1)>25)]
    print('tone',rgb.mean(0)@[.114,.587,.299]/255)

# All dimensions below are original pixels. Colour values are scene linear.
BLUE=np.array((.044,.095,.305))
STEEL=np.array((.084,.072,.063))
RUST=(.144,.051,.019)
HEMP=(.25,.145,.071)
BONE=(.49,.372,.25)
WOOD=np.array((.086,.048,.028))
DUST=(.167,.103,.054)


def surface(m,name,bevel,metal=0,stretch=(1,1,1),strength=.3):
    # Oil tanker's object-space ramp, modulating the plank/plate vertex colours.
    ob=m.out(name,Matrix.Scale(PX,4),.83,metal,not bevel,bevel)
    if bevel:
        ob.modifiers['b'].harden_normals=True
    mat=ob.data.materials[0]
    if mat.get('finished'):
        return ob
    mat['finished']=True
    tree=mat.node_tree
    link=tree.links.new
    new=tree.nodes.new
    bs=tree.nodes['Principled BSDF']
    bs.inputs['Specular IOR Level'].default_value=.14
    mul=new('ShaderNodeVectorMath')
    mul.operation='MULTIPLY'
    link(bs.inputs[0].links[0].from_socket,mul.inputs[0])
    link(mul.outputs[0],bs.inputs[0])
    noise=new('ShaderNodeTexNoise')
    scale=new('ShaderNodeVectorMath')
    scale.operation='MULTIPLY'
    scale.inputs[1].default_value=stretch
    link(new('ShaderNodeTexCoord').outputs['Object'],scale.inputs[0])
    link(scale.outputs[0],noise.inputs['Vector'])
    noise.inputs['Scale'].default_value=1.05
    noise.inputs['Detail'].default_value=3
    ramp=new('ShaderNodeValToRGB')
    for e,t,k in zip(ramp.color_ramp.elements,[.32,.68],[1-strength,1+strength]):
        e.position=t
        e.color=(k,k,k,1)
    link(noise.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],mul.inputs[1])
    bump=new('ShaderNodeBump')
    bump.inputs['Distance'].default_value=.052
    bump.inputs['Strength'].default_value=strength*.63
    link(noise.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    return ob

def wagon(f):
    rand=np.random.default_rng(128).uniform
    wear=np.random.default_rng(16).uniform
    boards,iron,soft,hide=[M.Mesh() for _ in range(4)]
    box(boards,0,0,19,43,57,5,WOOD*.62)
    def log(side,s,t,width,h,c):
        # Split trunk, flat inside, rounded bark outside and broken end grain.
        def at(u,v,z):
            return (s*(20+v),t+u,z) if side else (t+u,s*(26.6+v),z)
        r=width/2-.08
        path=[(-r,0),(-r,2.1),(-.75*r,2.8),(0,3.2),(.69*r,2.9),(r,2.25),(r,0)]
        lo=rand(16,19)
        v=[at(u,w,z+rand(-.66,.66)) for z in [lo,h] for u,w in path]
        faces=[tuple(range(7)),tuple(range(13,6,-1))]+[(i,i+7,(i+1)%7+7,(i+1)%7) for i in range(7)]
        if (side and s>0) or (not side and s<0):
            faces=[q[::-1] for q in faces]
        boards.add(v,faces,np.array([c*.65]*7+[c*1.24]*7))
        for k in range(4):
            u=rand(-.66,.66)*r
            w=3.17-.43*abs(u/r)
            z=h if k==0 else rand(lo+10,h)
            boards.tube([at(u,w,z),at(u+.17,w,z-3),at(u-.07,w,z-rand(5,12))],
                        [.18,.12,.02],c*.21,5)
    for s in (-1,1):
        for j,h in enumerate(HEIGHTS):
            log(True,s,(j-4.5)*6,6,h+rand(-1.4,1.4),WOOD*rand(.68,1.24))
        for j in range(10):
            c=np.array((.13,.089,.059)) if j in [2,7] else WOOD*rand(.72,1.26)
            log(False,s,(j-4.5)*4,4,57-abs(j-4.5)*1.55+rand(-1.8,1.8),c)
        box(boards,s*10,-32,29,6,6,30,WOOD*1.25)
        box(iron,s*10,-32,44,6.1,6,.72,STEEL)
        for x in [9,11]:
            iron.tube([(s*x,-32,z) for z in [44,44.9]],.42,RUST)
        for z in [32,45]:
            box(iron,s*23.6,0,z,1.7,60.6,6,BLUE*(1 if z==45 else .88))
            for y in [-26,-18,-10,-2,6,14,22,28]:
                iron.tube([(s*x,y,z) for x in [24.2,24.7,25.37,25.65]],
                          [1.48,1.48,1,.54],STEEL*rand(.75,1.4))
            for k in range(9):
                y=rand(-29,29)
                edge=z+(2.65 if k%2 else -2.65)
                iron.tube([(s*24.57,y+t,edge+dz) for t,dz in [(-1,.15),(0,0),(rand(.5,2),-.12)]],
                          [.04,rand(.33,.81),.08],RUST if k%3 else STEEL,7)
            for edge in (-1,1):
                y=wear(-25,23)
                iron.tube([(s*24.49,y+t,z+edge*(2.5+dz)) for t,dz in
                           [(-2,.25),(-.8,0),(0,-.17),(.65,.12),(2.35,.25)]],
                          [.08,.42,.67,.51,.12],STEEL,7)
            for end in [-1,1]:
                box(iron,s*21.5,end*30,z,5.8,1.3,6,BLUE)
                for dz in [-1.5,1.5]:
                    iron.tube([(s*21,end*y,z+dz) for y in [30.4,31.3]],[.85,.56],STEEL)
        for end in (-1,1):
            box(iron,s*19.5,end*30,22,5.6,1.3,6.5,STEEL*.78)
            for x in [18,21]:
                iron.tube([(s*x,end*y,23.7) for y in (30.4,31.2)],[.76,.51],RUST)
        # Front braces tied to the box.
        soft.tube([(s*x,y,z) for x,y,z in [(23,-28,28),(22,-31,27),(14,-32,26),
                  (13,-35.4,26),(7,-35.4,26),(6,-30.4,32),(0,-30.4,31)]],.54,HEMP)
        for z in [26.6,27.35]:
            soft.tube([(s*x,y,z+.35*sin(x)) for x,y in [(23,-28),(22,-31),(14,-32),
                       (13,-35.5),(7,-35.5),(6,-30.4)]],.39,HEMP)
        soft.tube([(s*x,-15,z) for x,z in [(13,19),(12,43),(12,56),(12,59),(12,61),(12,62)]],
                  [2.5,1.8,1.5,2.4,2.35,.6],BONE,16)
        for z in [48,49.2,50.4]:
            soft.tube([(s*12+2*cos(a),-15+2*sin(a),z+.36*sin(a)) for a in np.linspace(0,2*pi,25)],.64,HEMP)
    for y in [-13,5,14]:
        soft.tube([(18*sin(a),y,28+20*cos(a)) for a in np.linspace(-1.52,1.52,31)],1.56,BONE)
        for s in [-1,1]:
            for x in [9.8,10.7]:
                z=28+20*(1-(x/18)**2)**.5
                soft.tube([(s*x,y+1.85*cos(t),z+1.85*sin(t)) for t in np.linspace(0,2*pi,17)],.5,HEMP)
    def cover(u,v):
        return (u*(10.2-1.28*cos(pi*v)),v*16+.42*sin(22*u)*v**8,
                52.4-4.5*u*u-.96*cos(6*v)-.86*v*v+.44*sin(18*u+5*v)+.29*sin(22*v+7*u))
    verts=[]
    cols=[]
    for j in range(49):
        for i in range(33):
            u,v=i/16-1,j/24-1
            verts.append(cover(u,v))
            cols.append(BLUE*(1.01+.13*sin(13*u+6*v)+.12*cos(19*v)) if abs(v)<1 or rand()<.63 else DUST)
    hide.add(verts,[(k,k+1,k+34,k+33) for k in range(48*33) if k%33<32],cols)
    for v in [-.56,.26,.96]:
        soft.tube([cover(u,v) for u in np.linspace(-1,1,41)],.25,BLUE*.28)
        for u in np.arange(-.94,1,.15):
            soft.tube([(x,y,z+.24) for x,y,z in [cover(u,v-.03),cover(u+.034,v+.03)]],.135,HEMP,5)
    for u,v in [(-.86,-.61),(.9,.56),(-.47,.91),(.48,-.91),(.22,.28)]:
        hide.tube([cover(u+t,v+.05*sin(13*t)) for t in [-.13,0,.08,.15]],
                  [.08,.59,.36,.06],DUST,7)
    for u in [-.97,.97]:
        soft.tube([cover(u,v) for v in np.linspace(-1,1,49)],.26,BLUE*.54)
    # Bind the stretched corners down to the ends of the three ribs.
    for s in (-1,1):
        for y in [-13,5,14]:
            for dy in [-.45,.45]:
                v=(y+dy)/16
                x,_,z=cover(s*.91,v)
                soft.tube([(x,y+dy,z+.14),(x+s*1.2,y+dy,z+.35),
                           (s*11.4,y+dy,44.5),(s*11.1,y+dy,42.9),
                           (s*9.2,y+dy,42.6)],.37,HEMP,7)
    surface(boards,'Split timber',.22,0,(1,1,.085),.65)
    surface(iron,'Worn iron',.15,.29,strength=.27)
    surface(soft,'Lashings',0,strength=.31)
    surface(hide,'Tanned hide',0,strength=.395)
    for y in [-17,15]:
        axle=M.Mesh()
        axle.tube([(-33,y,15),(33,y,15)],5.5,BLUE,24)
        surface(axle,'Axle',.24,.2)
        wheels,tyres=M.Mesh(),M.Mesh()
        for s in [-1,1]:
            def pt(x,r,a):
                return (s*x,r*sin(a),r*cos(a))
            def disk(m,x0,x1,r,c,n=48):
                m.tube([(s*x0,0,0),(s*x1,0,0)],r,c,n)
            disk(tyres,29,36,15,STEEL*.69)
            disk(wheels,35.96,36.13,14.1,WOOD*.31)
            for j in range(18):
                a=j*pi/9
                v=[pt(x,r,a+t) for x in [35.9,36.52] for r in [4,14.07] for t in [-.166,.166]]
                faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
                wheels.add(v,[q[::-1] if s==1 else q for q in faces],WOOD*rand(.82,1.46))
                if j%2==0:
                    tyres.tube([pt(x,5.9,a) for x in [37.55,38.24]],[.58,.46],STEEL)
                if j in [2,6,9,12,17]:
                    wheels.tube([pt(36.56,r,a+.065) for r in [10,12,13.8]],[.03,.34,.1],DUST,6)
                if j%3==1:
                    tyres.tube([pt(x,15,a) for x in [29,36]],.14,STEEL*.42,6)
                if j in (1,5,8,10,11,16):
                    x=rand(30.7,35)
                    tyres.tube([pt(x,14.57,a+t) for t in [-.17,0,.11]],[.16,1,.2],DUST,8)
            disk(tyres,36.48,37.85,7.25,BLUE,32)
            disk(wheels,37.75,40.5,4.18,WOOD*1.14,10)
            for j in range(3):
                wheels.tube([pt(40.5,4.3,j*2*pi/3),pt(40.5,0,0)],[.14,.05],WOOD*.17,5)
        for m,n,b,metal in [(wheels,'Felloes',.12,0),(tyres,'Iron tyres',.105,.35)]:
            ob=surface(m,n,b,metal,strength=.27)
            ob.matrix_world=Matrix.Translation((0,y*PX,15*PX)) @ Matrix.Rotation(f*pi/13,4,'X') @ ob.matrix_world

if step=='preview':
    preview()
elif step.startswith('render'):
    batch=int(step[-1])
    draw(range(4*batch,4*batch+4),'part',batch)
elif step=='pack':
    pack()
elif step=='finish':
    for batch in range(4):
        draw(range(4*batch,4*batch+4),'part',batch)
    pack()
