"""Mekanik. Run reference and check with Blender Python, preview and finish with queued Blender."""
import os, sys, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + "art/design/mekanik/"
MOBD = 0x29
L = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
base = L.tab("MOBD")[MOBD]
palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1],np.uint8)
palette[0] = (203,169,117)

def frames(offset):
    a = L.u(base+offset)+4
    result = []
    while a in L.ptr:
        ptr = L.u(a)
        result.append((*struct.unpack_from("<ii",L.d,ptr),L.u(ptr+12)))
        a += 4
    return result

def old(frame):
    x,y,image = frame
    w,h,pixels,_,_ = L.sprite(image)
    return palette[np.frombuffer(pixels,np.uint8).reshape(h,w)]

if __name__=="__main__" and sys.argv[-1]=="reference":
    canvas = np.full((7*36,8*32,3),palette[0],np.uint8)
    for off in (960,1088):
        print(off, [len(frames(off+4*i)) for i in range(16)])
        for i in range(0,16,2):
            seq = frames(off+4*i)
            print(i,len(seq),[(x,y,*L.sprite(im)[:2]) for x,y,im in seq])
            for j,fr in enumerate(seq):
                x,y,_=fr
                pic=old(fr)
                u,v=16+i*16-x,26+36*(j+(off==1088))-y
                canvas[v:v+len(pic),u:u+pic.shape[1]]=pic
    K.png(DESIGN+"original.png",1024,1008,canvas.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

def check():
    import subprocess
    b=open(K.R+"bin/HD/mekanik.hds","rb").read()
    magic,version,scale,count,team=struct.unpack_from("<4s4I",b)
    assert (magic,version,scale,count)==(b"KHDS",1,4,52)
    index={}
    for i in range(count):
        entry=struct.unpack_from("<4I4iI",b,20+i*36)
        index[entry[:4]]=entry[4:]
    canvas=np.full((8*184,7*226,3),palette[0],np.uint8)
    coverage=[]
    for row in range(7):
        for slot in range(16):
            frame=frames((1088 if row else 960)+4*slot)[max(0,row-1)]
            ox,oy,im=frame
            w,h,key=K.raw_hash(L,im)
            x,y,cw,ch,data=index[key,w,h,L.u(im+4)&1]
            if slot%2:
                continue
            pix=np.frombuffer(b,np.uint8,cw*ch*4,data).reshape(ch,cw,4)
            mask=np.frombuffer(b,np.uint8,cw*ch,data+cw*ch*4).reshape(ch,cw)
            opaque=pix[:,:,3]>240
            coverage.append((mask[opaque]>127).mean())
            rgb=pix[:,:,2::-1]+palette[0]*(1.-pix[:,:,3:]/255)
            sx=row*226+41-4*ox
            sy=slot//2*184+107-4*oy
            canvas[sy:sy+h*4,sx:sx+w*4]=old(frame).repeat(4,0).repeat(4,1)
            sx+=100+x
            sy+=y
            assert sx>=0 and sy>=0 and sx+cw<=1582 and sy+ch<=1472, (sx,sy,cw,ch)
            canvas[sy:sy+ch,sx:sx+cw]=np.clip(rgb,0,255)
    comparison(b,index,canvas)
    print("team coverage",min(coverage),max(coverage))
    tmp=K.R+"art/prototype/out/mekanik_check.png"
    K.png(tmp,1582,1472,canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",tmp,"--out",DESIGN+"check.jpg"],check=True)

OUT=K.R+"art/prototype/out/mekanik_"
DES=DESIGN
def comparison(b,index,sheet):
    data={}
    for key,(x,y,w,h,o) in index.items():
        data[key]=x,y,np.frombuffer(b,np.uint8,w*h*4,o).reshape(h,w,4)
    def original(kind,slot,f):
        x,y,im=frames((960 if kind=='idle' else 1088)+4*slot)[f]
        w,h,key=K.raw_hash(L,im)
        return x,y,im,(key,w,h,L.u(im+4)&1)

    import subprocess
    def read_rgb(path,w,h):
        subprocess.run(['sips','-s','format','bmp',path,'--out',OUT+'rgb.bmp'],
                       check=True,stdout=subprocess.DEVNULL)
        b=open(OUT+'rgb.bmp','rb').read()
        offset=struct.unpack_from('<I',b,10)[0]
        channels=struct.unpack_from("<H",b,28)[0]//8
        a=np.frombuffer(b,np.uint8,offset=offset).reshape(h,-1)[:,:w*channels].reshape(h,w,channels)
        return (a[::-1] if struct.unpack_from('<i',b,22)[0]>0 else a)[:,:,2::-1]

    def save(name,a):
        K.png(OUT+name+'.png',a.shape[1],a.shape[0],a.tobytes())

    def tile(kind,d,f):
        x,y,_,key=original(kind,2*d,f)
        dx,dy,px=data[key]
        a=np.full((240,240,3),(191,159,116),np.uint8)
        X,Y=120-4*x+dx,146-4*y+dy
        dst=a[Y:Y+len(px),X:X+px.shape[1]]
        dst[:]=np.minimum(255,px[:,:,2::-1]+dst*(1-px[:,:,3:]/255))
        return a[40:200,40:200]

    def strip(kind,f,dirs):
        return np.concatenate([tile(kind,d,f) for d in dirs],axis=1)

    for kind,(_,n) in {'idle':(960,1),'run':(1088,6)}.items():
        for f in range(n):
            row=strip(kind,f,range(8)).reshape(160,2,640,3).transpose(1,0,2,3).reshape(320,640,3)
            save('audit_'+kind+str(f),row.repeat(4,0).repeat(4,1))
    board=np.full((1216,2560,3),(191,159,116),np.uint8)
    board[:1024,:1536]=read_rgb(DES+'gameview.png',1536,1024)
    for i,(kind,d,f) in enumerate([('idle',0,0),('idle',4,0),('idle',2,0),('run',3,0)]):
        x,y=1536+512*(i%2),512*(i//2)
        board[y:y+512,x:x+512]=tile(kind,d,f)[8:136,16:144].repeat(4,0).repeat(4,1)
    board[1040:1200,1280:]=strip('idle',0,range(8))
    if os.path.isfile(OUT+'before.hds'):
        b=open(OUT+'before.hds','rb').read()
        data={}
        for i in range(struct.unpack_from('<I',b,12)[0]):
            v,w,h,m,x,y,c,r,o=struct.unpack_from('<4I4iI',b,20+36*i)
            data[v,w,h,m]=x,y,np.frombuffer(b,np.uint8,c*r*4,o).reshape(r,c,4)
        board[1040:1200,:1280]=strip('idle',0,range(8))
    else:
        board[1040:1200,:1280]=strip('run',1,range(8))
    save('wasteland',board)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    OUT+'wasteland.png','--out',DES+'wasteland.jpg'],check=True)
    if os.path.isfile(DES+'check-v3.jpg'):
        save('both',np.concatenate([read_rgb(DES+'check-v3.jpg',1582,1472),sheet],1))


def model(kind,f):
    from common import Vector, Matrix
    from rifleman import linear, grid_faces, superellipse
    from soldier import ik
    V=Vector
    Z=V((0,0,1))
    vertices, faces, colors = [], [], []
    parts=[]
    def finish(name):
        parts.append((name,np.asarray(vertices),faces.copy(),linear(np.clip(colors,0,1))))
        vertices.clear()
        faces.clear()
        colors.clear()
    skin,dirt=(.545,.457,.392),(.48,.40,.351)
    blue,pants=(.245,.314,.478),(.323,.306,.284)
    hide,dark=(.375,.31,.26),(.285,.247,.22)
    wrap=(.518,.485,.425)
    def tube(profile, at, rot, color, projection=None, power=2.3, rag=False):
        p = np.array(profile)
        n = 48 if projection or color==gold else 12
        rows = np.unique(np.r_[np.arange(p[0,0],p[-1,0],4),p[:,0]]) if projection else p[:,0]
        x,y,cy = [np.interp(rows,p[:,0],q)[:,None] for q in p.T[1:]]
        c,s = superellipse(n,power)
        X,Y = x*c,y*s+cy
        R = np.broadcast_to(rows[:,None],X.shape).copy().astype(float)
        rgb = np.broadcast_to(color,(*X.shape,3)).copy().astype(float)
        angle = np.arange(n)*math.tau/n
        if projection:
            front,back,y0,y1 = projection
            t = (R-rows[0])/(rows[-1]-rows[0])
            col = np.where(s<0,front+X*1.14,back-X*1.14)
            r,g,b = tex[(y0+t*(y1-y0)).astype(int),col.astype(int)].transpose(2,0,1)
            folds = np.sin(8*angle+R*.076+1.6*np.sin(3*angle))
            if color==blue:
                ridges = .055*folds+.036*np.cos(.17*R+4*angle)
                X *= 1+ridges
                Y *= 1+ridges
                gain = np.where(b>1.12*r,np.clip((b/.39)**1.4,.48,1.55),.86)
                gain *= 1+.17*folds
                gain = gain**.68
                gain[:,[0,24]] *= .52
                if front==311 and y0==170:
                    R -= 19*np.maximum(-c,0)*(1-t)
            else:
                gain=np.clip(g/.28,.63,1.22)*(1+.16*folds)
            rgb *= gain[...,None]
            if rag and color==blue:
                patch=(abs(X-12)<19)&(abs(R-77+.22*X)<17)
                rgb[patch]=(.425,.367,.327)
                rgb[-2:]=(.32,.26,.208)
        elif color==gold:
            if rows[0]==38:
                for a in (.3,1.54,2.48,3.92,5.48):
                    rgb[(abs(angle-a)<.118)&(R>=42)&(R<=51)]=steel
            else:
                dent=np.exp(-((angle-3.73)/.27)**2-((R-1)/15)**2)
                X *= 1-.118*dent
                Y *= 1-.118*dent
        else:
            rgb *= (1+.115*np.cos(angle*3+R*.17))[...,None]
            if color in (skin,dirt):
                rgb *= (.96+.105*np.sin(4*angle+R*.095)+.086*np.cos(3*angle-R*.24))[...,None]
        if rag:
            R[-1] += 10*np.sin(angle*5)+6*np.sin(angle*9)
            rgb[-1] *= .42
        points = np.stack((X,Y,p[0,0]-R),-1).reshape(-1,3)
        offset = len(vertices)
        vertices.extend(points/414 @ np.array(rot).T + np.array(at))
        colors.extend(rgb.reshape(-1,3))
        faces.extend(tuple(offset+i for i in reversed(q)) for q in grid_faces(len(rows),n))

    def limb(a,b,profile,color,projection=None,rag=False):
        z = (a-b).normalized()
        x = V((1,0,0)) if abs(z.x)<.96 else V((0,1,0))
        y = z.cross(x).normalized()
        rot = Matrix((y.cross(z),y,z)).transposed()
        scale = (b-a).length*414/(profile[-1][0]-profile[0][0])
        tube(profile,a,rot @ Matrix.Diagonal((1,1,scale)),color,projection,rag=rag)

    def bar(a,b,w,col,h=None):
        h = h or w
        rot = (a-b).to_track_quat('Z','Y').to_matrix()
        length = (a-b).length*414
        tube([(0,w*.82,h*.82,0),(.1*length,w,h,0),(.9*length,w,h,0),
              (length,w*.82,h*.82,0)],a,rot,col,None,5 if w!=h else 2)

    run=kind=='run'
    sw=math.cos(f*math.pi/3) if run else 0
    pel=V((0,0,.86+.045*math.cos(f*2*math.pi/3) if run else .937))
    chest=Matrix.Rotation(.24*sw,3,'Z') @ Matrix.Rotation(.35 if run else .20,3,'X')
    def body(x,row,y=0):
        return pel+chest@V((x/414,y/414,(378-row)/414))
    sash=(.414,.515,.632)
    steel=(.386,.371,.35)
    gold=(.577,.478,.203)
    soot=(.19,.165,.14)
    tube([(105,42,42,0),(128,77,59,0),(156,86,65,0),(226,78,64,-2),
          (276,89,62,0),(299,96,67,-4),(323,80,56,0),(377,82,56,0)],
         body(0,105),chest,blue,(311,1226,170,449))
    for s in (-1,1):
        bar(body(s*37,128,-48),body(0,216,-70),9,(.18,.223,.35))
    bar(body(0,204,-71),body(-4,245,-74),4,wrap)
    bar(body(-13,215,-74),body(11,215,-74),4,wrap)
    for j in range(3):
        tube([(0,84,62,0),(8,96,72,0),(21,92,68,0),(27,83,59,0)],
             body(0,296+15*j),chest@Matrix.Rotation(.09*(-1)**j,3,'Y'),sash)
    tube([(0,90,66,0),(5,95,69,0),(28,97,70,0),(33,94,64,0)],body(0,350),chest,hide)
    bar(body(-21,365,-71),body(6,365,-71),12,steel,6)
    bar(body(-91,351,-14),body(-100,413,-21),27,hide,24)
    bar(body(-91,354,-14),body(-96,369,-21),30,dark,26)
    for x,end in ((32,442),(59,459)):
        bar(body(x,369,-84),body(x,end,-114),8,steel)
        for s in (-1,1):
            bar(body(x,373,-84),body(x+s*10,355,-82),5,steel)
            bar(body(x,end,-114),body(x+s*9,end+15,-119),5,steel)
    finish('shirt and belt')
    neck=body(0,116,-23)
    head=Matrix.Rotation(.08*sw,3,'Z') @ Matrix.Rotation(-.36,3,'X')
    def face(x,r,y):
        return neck+head@V((x/414,(y-18)/414,(110-r)/414))
    bar(body(0,159),neck+Z*.089,35,dirt)
    tube([(5,12,14,0),(22,40,47,0),(57,44,51,0),(76,41,49,-3),
          (100,33,38,-11),(117,20,26,-19)],face(0,5,0),head,skin)
    for s in (-1,1):
        bar(face(s*41,53,0),face(s*42,83,0),9,dirt)
        bar(face(s*4,55,-51),face(s*32,59 if s>0 else 67,-41),10 if s>0 else 15,skin)
        bar(face(s*6,64 if s>0 else 72,-53),face(s*29,63 if s>0 else 77,-46),5,soot)
        bar(face(s*31,83,-38),face(s*12,110,-43),8,(.486,.45,.415))
    bar(face(0,54,-50),face(0,84,-61),9,skin)
    bar(face(-17,98,-50),face(15,94,-51),4,soot)
    bar(face(-16,109,-44),face(15,108,-44),9,(.49,.46,.439))
    # Folded kerchief tucked under the back of the brim.
    for j in range(3):
        tube([(0,43,46,0),(10,52+j*2,52,0),(23,46,46,0)],
             face(0,93+j*11,10),head@Matrix.Rotation(.13*(-1)**j,3,'Y'),wrap)
    for j,(x,end) in enumerate(((-25,147),(1,163),(24,143))):
        limb(body(x,82,26),body(x-5,end,69),
             [(0,20,17,0),(27,26,21,0),(60,23,18,0),(85,15,10,0)],
             wrap if j!=1 else (.56,.52,.46),rag=True)
    finish('head')
    # Pressed shell, rolled brim, raised centre rib and webbing.
    tube([(-25,7,9,0),(-22,24,28,0),(-13,39,45,0),(0,49,54,0),
          (19,54,61,0),(39,56,64,0),(43,55,63,0)],face(0,-25,0),head,gold,power=2)
    tube([(38,56,64,0),(42,69,80,-4),(46,71,82,-4),(51,70,81,-4),
          (53,55,64,0)],face(0,38,0),head,gold,power=2)
    rib=[(-55,6),(-44,-14),(-26,-26),(0,-30),(26,-26),(44,-14),(55,6)]
    for (y,r),(yy,rr) in zip(rib,rib[1:]):
        bar(face(0,r,y),face(0,rr,yy),8,(.65,.521,.185),6)
    tube([(0,57,64,0),(15,59,67,0)],face(0,19,0),head,soot,power=2)
    for s in (-1,1):
        bar(face(s*22,15,-53),face(s*22,15,-67),14,soot)
        bar(face(s*22,15,-66),face(s*22,15,-70),11,(.152,.146,.14))
    bar(face(-9,17,-63),face(9,17,-63),4,hide)
    finish('helmet')
    for i,s in enumerate((-1,1)):
        hip=pel+V((s*.099,s*.035*sw,0))
        if run:
            ph=(f+3*i)%6
            y,lift,pitch=[(-.48,.13,.14),(-.184,0,0),(.186,.025,.19),
                          (.49,.204,.98),(.32,.385,1.19),(-.135,.208,.61)][ph]
            ankle=V((s*.09,y,.092+lift))
        else:
            pitch=0
            ankle=V((s*.166,-s*.041,.091))
        knee,ankle=ik(hip,ankle,.437,.438,V((s*.14,-1,.06)))
        thigh=(knee-hip).normalized()
        calf=(ankle-knee).normalized()
        limb(hip-thigh*.09,knee+thigh*.05,[(0,40,44,0),(42,46,49,0),(112,40,44,0),
             (179,36,38,0),(211,38,39,0)],pants,(311+s*67,1226-s*67,582,704),True)
        limb(knee-calf*.057,ankle,[(0,22,24,0),(41,24,25,3),(74,26,27,5),
             (126,17,19,3),(166,14,15,0),(191,17,18,0)],dirt)
        if s<0:
            for j in range(3):
                a=knee-thigh*(.061-j*.036)
                bar(a,a+thigh*.046,44-j,sash)
        foot=Matrix.Rotation(s*.18,3,'Z')@Matrix.Rotation(pitch,3,'X')
        tube([(0,17,20,0),(20,22,34,-9),(36,26,51,-28),(48,26,53,-29)],
             ankle+foot@V((0,0,.045)),foot,dirt,None,2.7)
        tube([(0,29,57,-28),(10,29,57,-28)],ankle-foot@Z*.066,foot,soot,None,3)
        for y in (-.134,-.032):
            bar(ankle+foot@V((-.061,y,-.008)),ankle+foot@V((.061,y,-.008)),10,hide)
        # Three separate overlapping panels per leg. Ends follow the knee.
        for j,(dx,dy,length) in enumerate([(-9,-66,74 if i==0 else 55),
              (s*59,0,49 if i==0 else 98),(0,68,54 if i==0 else 104)]):
            a=body(s*49+dx,369,dy)
            radial=V((dx/414,dy/414,0))
            if run:
                # Follow the thigh normal even when the knee is raised horizontally.
                radial=(-Z).rotation_difference(thigh)@radial
                a=a.lerp(hip+radial-thigh*.055,.84)
            b=hip.lerp(knee,length/190)+radial
            w,h=(16,54) if j==1 else (43,15)
            profile=[(0,w,h,0),(43,w,h,0),(86,w*.8,h*.8,0),(110,w*.29,h*.42,0)]
            projection=(311+s*42,1226-s*53,463,624)
            if run:
                orient=(-Z).rotation_difference(b-a).to_matrix()
                tube(profile,a,orient@Matrix.Diagonal((1,1,(b-a).length*414/110)),
                     blue,projection,rag=True)
            else:
                limb(a,b,profile,blue,projection,True)
        finish('leg')
    for s in (-1,1):
        shoulder=body(s*76,145 if s<0 else 169)
        if s<0:
            target=body(-147,136+25*sw,-92)
            pole=V((-.14,-.13,-1))
        else:
            target=pel+V((.29,-.20-.26*sw,.055+.11*sw)) if run else body(99,333,-55)
            pole=V((1,.62,-.31))
        el,_=ik(shoulder,target,.311,.316,pole)
        u=(el-shoulder).normalized()
        v=(target-el).normalized()
        k=.96 if s<0 else .83
        limb(shoulder-u*.055,el+u*.034,[(0,13,14,0),(27,26*k,26*k,0),(68,21*k,22*k,0),
             (100,22*k,23*k,0),(145,16,17,0),(169,12,14,0)],skin)
        limb(el-v*.035,target,[(0,12,13,0),(23,18*k,18*k,0),(53,21*k,20*k,0),
                              (97,15,17,0),(141,13,14,0)],dirt)
        limb(target-v*.045,target+v*.056,
             [(0,14,14,0),(21,22,22,0),(35,23,21,0),(47,15,16,0)],skin)
        if s>0:
            limb(shoulder-u*.067,shoulder+u*.117,[(0,22,29,0),(28,33,44,0),(76,31,42,0)],
                 blue,(405,1134,183,250),True)
            for j in range(3):
                a=target+V((.012*j,-.035,.02-.021*j))
                bar(a,a+V((-.053,-.022,-.025)),6,dirt)
        else:
            offset=V((-.039,-.021,0))
            bar(el+offset,el.lerp(target,.81)+offset,10,steel)
            for t in (.13,.64):
                bar(el.lerp(target,t),el.lerp(target,t+.12),25,hide)
            for j in range(3):
                a=target+V((-.037,-.031,.024-.023*j))
                bar(a,a+V((.074,-.004,0)),7,skin)
        finish('arm')
        if s<0:
            axis=(chest@V((-.09,.75+.19*sw,1))).normalized()
            def handle(z):
                return target+axis*z
            bar(handle(-.231),handle(.19),12,hide)
            bar(handle(-.231),handle(-.198),16,steel)
            bar(handle(.097),handle(.155),19,soot)
            lateral=chest@V((.885,-.46,.2))
            def hammer(t):
                return handle(.196)+lateral*t
            bar(hammer(-.144),hammer(.144),32,steel,36)
            for j in (-1,1):
                bar(hammer(j*.108),hammer(j*.147),34,(.419,.394,.361),37)
            bar(hammer(-.08)+Z*.074,hammer(-.028)+Z*.074,8,hide)
            finish('hammer')
    return parts
def draw(step):
    from common import reset, short_shadows, bpy, Matrix, METER, ground, camera, render, mesh_object
    from rifleman import cloth_material,coloured_mesh
    global tex
    sc=reset()
    short_shadows()
    im=bpy.data.images.load(DES+'turnaround.png')
    tex=np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    tex=tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    mat=cloth_material('linen',.86)
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.06
    # Diffuse return of light from weathered cloth and hide in the folds.
    nt=mat.node_tree
    bsdf=nt.nodes['Principled BSDF']
    pigment=next(n for n in nt.nodes if n.type=='ATTRIBUTE')
    nt.links.new(pigment.outputs['Color'],bsdf.inputs['Emission Color'])
    bsdf.inputs['Emission Strength'].default_value=.55
    # Reduce hard direct reflections on the powdery surfaces.
    mix=next(n for n in nt.nodes if n.type=='VECT_MATH')
    attenuate=nt.nodes.new('ShaderNodeVectorMath')
    attenuate.operation='SCALE'
    attenuate.inputs['Scale'].default_value=.67
    nt.links.new(mix.outputs[0],attenuate.inputs[0])
    nt.links.new(attenuate.outputs[0],bsdf.inputs['Base Color'])
    preview=step=='preview'

    rows=[-1,0,2] if preview else range(-1,6)
    dirs=[0,2,3,4] if preview else range(8)
    cache={}
    for row,f in enumerate(rows):
        for col,d in enumerate(dirs):
            phase=(f+3)%6 if f>=0 and d in (1,2,3) else f
            if phase not in cache:
                cache[phase]=model('run' if f>=0 else 'idle',phase)
            parts=cache[phase]
            pos=ground(col*CW+AX,row*CH+AY+3.5)
            W=Matrix.Translation(pos)@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(.87*METER,4)
            for name,v,faces,rgb in parts:
                coloured_mesh(name,v,faces,rgb,mat,W)
    mesh_object('sand',[(-20,-100,0),(100,-100,0),(100,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,len(rows)*CH,4)
    render(sc,'mekanik_'+step+'.png',7 if preview else 24,transparent=True)

    if preview:
        from hdpack import load
        pixels=load(OUT+'preview.png')
        solid=pixels[pixels[...,3]>242]
        rgb=solid[:,2::-1]/255
        lum=rgb[rgb.max(-1)>.1]@np.array([.299,.587,.114])
        print('preview tone',lum.mean(),(lum>.75).mean(),'blue',rgb[solid[:,4]>128].mean(0)*255)


        a=pixels[:,:,:3][:,:,::-1]+(1-pixels[:,:,3:4]/255)*palette[0]
        K.png(OUT+'test.png',a.shape[1],len(a),np.clip(a,0,255).astype(np.uint8).tobytes())

CW,CH,AX,AY=48,48,18,27
def pack():
    from hdpack import Pack,load
    pack=Pack()
    sheet=load(OUT+"full.png")
    for kind,off,dirs,n in [("idle",960,range(0,8,2),1),("run",1088,range(8),6)]:
        for d in dirs:
            assert len(frames(off+d*8))==n
            for f in range(n):
                pack.add(kind,MOBD,off+d*8,d,f,sheet,d,f+(kind=="run"),(CW,CH),(AX,AY))
    pack.save("mekanik")
    check()

if __name__=='__main__':
    step=sys.argv[-1]
    if step=='check':
        check()
    elif step=='preview':
        draw(step)
    else:
        if step in ('full','finish'):
            draw('full')
        if step in ('pack','finish'):
            pack()
