"""Evolved berserker. Run check with numpy, render steps with Blender."""
import os, sys, struct, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DES = K.R + 'art/design/berserker/'
TABLES = {'idle': (1536,1), 'bow': (1600,4), 'run': (1664,6)}
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)

def original(kind,d,f):
    a = L.u(L.tab('MOBD')[5]+TABLES[kind][0]+4*d)
    assert L.u(a+4+4*TABLES[kind][1]) in (0,0xffffffff)
    fr = L.u(a+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,fr)
    im = L.u(fr+12)
    w,h,p,flag,_ = L.sprite(im)
    return x,y,np.frombuffer(p,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,flag&1)

def paste(canvas,x,y,index):
    sub = canvas[y:y+len(index),x:x+index.shape[1]]
    sub[index>0] = PAL[index[index>0]]

OUT = K.R+'art/prototype/out/berserker_'
CW,CH,AX,AY = 48,48,22,31

def check():
    import subprocess
    b = open(K.R+'bin/HD/berserker.hds','rb').read()
    data = {}
    for i in range(struct.unpack_from('<I',b,12)[0]):
        v,w,h,m,x,y,c,r,o = struct.unpack_from('<4I4iI',b,20+36*i)
        px = np.frombuffer(b,np.uint8,c*r*4,o).reshape(r,c,4)
        mask = np.frombuffer(b,np.uint8,c*r,o+c*r*4)
        assert (mask>128).sum()>50
        data[v,w,h,m] = x,y,px
    a = np.full((1600,1600,3),(191,159,116),np.uint8)
    used = set()
    pairs = []
    for kind,(_,n) in TABLES.items():
        for f in range(n):
            for d in range(16):
                used.add(original(kind,d,f)[3])
        pairs.extend((kind,d,0) for d in range(0,16,2))
        pairs.extend((kind,d,f) for f in range(1,n) for d in (4,10))
    assert used==set(data)
    for i,(kind,d,f) in enumerate(pairs):
        x,y,p,key = original(kind,d,f)
        dx,dy,px = data[key]
        left,top = (i%4)*400+89-x*4,(i//4)*160+102-y*4
        paste(a,left,top,p.repeat(4,0).repeat(4,1))
        X,Y = left+184+dx,top+dy
        dst = a[Y:Y+len(px),X:X+px.shape[1]]
        dst[:] = np.minimum(255,px[:,:,2::-1]+dst*(1-px[:,:,3:]/255))
    png = OUT+'check.png'
    K.png(png,1600,len(a),a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',png,'--out',DES+'check.jpg'],check=True)

    comparison(data,a)
    print(len(used),'unique images checked')


def comparison(data,sheet):
    import subprocess
    def read_rgb(path,w,h):
        subprocess.run(['sips','-s','format','bmp',path,'--out',OUT+'rgb.bmp'],
                       check=True,stdout=subprocess.DEVNULL)
        b=open(OUT+'rgb.bmp','rb').read()
        offset=struct.unpack_from('<I',b,10)[0]
        a=np.frombuffer(b,np.uint8,offset=offset).reshape(h,w,-1)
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

    for kind,(_,n) in TABLES.items():
        for f in range(n):
            row=strip(kind,f,range(8)).reshape(160,2,640,3).transpose(1,0,2,3).reshape(320,640,3)
            save('audit_'+kind+str(f),row.repeat(4,0).repeat(4,1))
    board=np.full((1216,2560,3),(191,159,116),np.uint8)
    board[:1024,:1536]=read_rgb(DES+'gameview.png',1536,1024)
    for i,(kind,d,f) in enumerate([('idle',0,0),('idle',4,0),('bow',2,1),('run',3,0)]):
        x,y=1536+512*(i%2),512*(i//2)
        board[y:y+512,x:x+512]=tile(kind,d,f)[8:136,16:144].repeat(4,0).repeat(4,1)
    board[1040:1200,1280:]=strip('idle',0,range(8))
    if os.path.isfile(OUT+'pass2.hds'):
        b=open(OUT+'pass2.hds','rb').read()
        data={}
        for i in range(struct.unpack_from('<I',b,12)[0]):
            v,w,h,m,x,y,c,r,o=struct.unpack_from('<4I4iI',b,20+36*i)
            data[v,w,h,m]=x,y,np.frombuffer(b,np.uint8,c*r*4,o).reshape(r,c,4)
        board[1040:1200,:1280]=strip('idle',0,range(8))
    else:
        for d in range(8):
            x,y,p,_=original('idle',2*d,0)
            paste(board,d*160+80-x*4,1146-y*4,p.repeat(4,0).repeat(4,1))
    save('wasteland',board)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    OUT+'wasteland.png','--out',DES+'wasteland.jpg'],check=True)
    if os.path.isfile(OUT+'pass2.jpg'):
        save('both',np.concatenate([read_rgb(OUT+'pass2.jpg',1600,1600),sheet],1))


def model(kind,f):
    from common import Vector, Matrix
    from rifleman import linear, grid_faces, superellipse
    from soldier import ik, pose
    V=Vector
    Z,F=V((0,0,1)),V((0,-1,0))
    vertices, faces, colors = [], [], []
    parts=[]
    def finish(name):
        parts.append((name,np.asarray(vertices),faces.copy(),linear(np.clip(colors,0,1))))
        vertices.clear()
        faces.clear()
        colors.clear()
    skin,dirt=(.558,.484,.43),(.521,.447,.395)
    blue,pants=(.268,.351,.499),(.378,.373,.369)
    hide,dark,fur=(.536,.471,.409),(.385,.342,.315),(.417,.393,.37)
    wrap,bone=(.647,.602,.545),(.692,.635,.517)
    def tube(profile, at, rot, color, projection=None, power=2.3, rag=False, patchable=True):
        p = np.array(profile)
        n = 48 if projection else 12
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
                # Faded crests of the newly exposed chest and trailing fabric.
                if front==357 or rag:
                    rgb += np.maximum(folds,0)[...,None]*[.037,.033,.018]
                gain[:,[0,24]] *= .52
                if front==357:
                    R -= 14*np.maximum(-c,0)*(1-t)
            elif color==skin:
                gain = np.clip(g/.49,.52,.97)
                gain[(Y<0)&(abs(R-62)<10)] *= .46
                gain[(X<0)&(Y<0)&(abs(R-72)<13)] *= .58
                stripe=(abs(X+3*np.sin(.18*R))<7+2*np.cos(.39*R))&((R<54)|((Y>0)&(R<107)))
                rgb[stripe]=blue
                gain[stripe]=np.where((R[stripe]>32)&(R[stripe]<39),.58,1.1)
            else:
                gain=np.clip(g/.22,.64,1.12)*(1+.19*folds)
            rgb *= gain[...,None]
        else:
            rgb *= (1+.115*np.cos(angle*3+R*.17))[...,None]
            if color in (skin,dirt):
                rgb *= (.96+.105*np.sin(4*angle+R*.095)+.086*np.cos(3*angle-R*.24))[...,None]
        if rag:
            R[-1] += 10*np.sin(angle*5)+6*np.sin(angle*9)
            rgb[-1] *= .42
            if color==blue and projection[-1]==530:
                rgb[-5:] = np.array([.424,.361,.302])*gain[-5:,:,None]
                if patchable and p[0,1]>40:
                    patch=(abs(X-6+4*folds)<28)&(abs(R-55+6*folds)<16)
                    rgb[patch]=np.array([.555,.49,.44])*gain[patch,None]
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

    run,draw=kind=='run',kind=='bow'
    sw=math.cos(f*math.pi/3) if run else 0
    P=pose('run' if run else 'aim' if draw else 'idle',f/6)
    pel=P['pel']-Z*.055
    chest=Matrix.Rotation(-.35*sw if run else -1.03 if draw else -.16,3,'Z') @ Matrix.Rotation(.36 if run else .17,3,'X')
    def body(x,row,y=0):
        return pel+chest@V((x/414,y/414,(378-row)/414))
    # Faded sleeveless coat, traced in front and back projection.
    tube([(107,40,35,0),(133,104,64,0),(155,131,77,0),(192,117,77,-4),
          (250,110,73,0),(302,108,73,0),(353,120,80,0),(408,131,90,0)],
         body(0,107),chest,blue,(357,1414,110,416))
    for side in (-1,1):
        pts=[body(x,r,y*side) for x,r,y in [(-91,349,34),(-79,302,59),(-53,250,74),
                                            (7,200,84),(52,168,67),(76,133,48),(78,126,0)]]
        for a,b in zip(pts,pts[1:]):
            bar(a,b,13,hide,8)
    for j in range(3):
        tilt=Matrix.Rotation((-.13,.06,.21)[j],3,'Y')
        tube([(0,52,49,0),(12,67,75,-6),(24,61,70,-10),(29,42,53,-9)],
             body(0,99+15*j,-12),chest@tilt,wrap if j!=1 else (.49,.43,.36),rag=j==2)
    finish('tunic')
    # Neck and face turn to the line of aim independently of the torso.
    neck=body(0,119,-20)
    head=Matrix.Rotation(-.08 if draw else .08*sw,3,'Z') @ Matrix.Rotation(-.09 if run else -.23,3,'X')
    def face(x,r,y):
        return neck+head@V((x/414,(y-17)/414,(110-r)/414))
    bar(body(0,159),neck+Z*.089,37,dirt)
    tube([(5,10,14,1),(13,31,39,0),(29,42,49,0),(57,45,52,0),
          (76,40,49,-3),(99,34,39,-10),(117,20,27,-19)],
         face(0,5,0),head,skin,(357,1414,13,124),2.25)
    for s in (-1,1):
        bar(face(s*40,58,0),face(s*42,83,0),9,dirt)
        bar(face(s*5,56,-50),face(s*32,54 if s>0 else 68,-39),8,skin)
        bar(face(s*8,64 if s>0 else 72,-49),face(s*27,63 if s>0 else 80,-42),4,dark)
    bar(face(0,55,-49),face(0,82,-59),9,skin)
    bar(face(-18,97,-46),face(13,92,-51),3,dark)
    finish('head')
    bottom,top=body(-19,342,85),body(123,116,94)
    leather=(.249,.218,.193)
    up=(top-bottom).normalized()
    bar(bottom,top,46,leather)
    bar(top-up*.049,top,52,(.612,.553,.491))
    bar(top,top+up*.008,44,(.095,.086,.075))
    bar(bottom+up*.012,bottom+up*.043,48,dark)
    bar(body(26,270,130),body(69,201,132),26,(.618,.562,.495),12)
    for j in range(5):
        q=top+chest@V(((j-2)*.032,(-1)**j*.041,0))
        end=q+chest@V((.018+j*.049,.028*(-1)**j,(.246,.327,.275,.361,.225)[j]))
        bend=q.lerp(end,.5)+chest@V((.014*(-1)**j,.012,0))
        bar(q,bend,4,hide)
        bar(bend,end,4,hide)
        limb(bend,end,[(0,3,3,0),(18,11,6,0),(42,10,5,0),(58,2,2,0)],
             leather if j%2 else (.319,.298,.27))
        bar(end,end+up*.025,4,wrap)
    finish('quiver')
    for i,s in enumerate((-1,1)):
        hip=pel+V((s*.106,0,0))
        ankle=P['feet'][i].copy()
        if run:
            ankle.y*=1.10
        pitch=P['pitch'][i]
        ankle.z=max(ankle.z-.015,.078-.175*math.sin(pitch))
        knee,_=ik(hip,ankle,.427,.435,V((s*.26,-1,0)))
        thigh=(knee-hip).normalized()
        calf=(ankle-knee).normalized()
        limb(hip-thigh*.083,knee+thigh*.05,
             [(0,45,47,0),(42,50,54,0),(112,54,56,0),(179,51,53,0),(211,53,50,0)],
             pants,(357+s*73,1414-s*73,495,609),True)
        limb(knee-calf*.088,ankle,[(0,32,34,0),(41,35,36,3),(74,33,35,6),
             (126,22,23,3),(166,17,19,0),(191,19,22,0)],dirt)
        foot=Matrix.Rotation(s*.18,3,'Z')@Matrix.Rotation(-pitch,3,'X')
        tube([(0,17,20,0),(20,22,34,-9),(36,26,51,-28),(48,26,53,-29)],
             ankle+foot@V((0,0,.038)),foot,dirt,None,2.7)
        if s>0:
            tube([(0,29,55,-28),(9,29,55,-28)],ankle-foot@Z*.061,foot,dark,None,3)
            for y in (-.134,-.032):
                bar(ankle+foot@V((-.061,y,-.008)),ankle+foot@V((.061,y,-.008)),10,dark)
        # Drape the torn panels from the waist onto the moving thigh.
        swing=(-Z).rotation_difference(thigh)
        for j,(dx,dy,length) in enumerate([(-s*26,-1,166 if i==0 else 74),
                 (s*70,0,67 if i==0 else 102),(-s*9,1,93 if i==0 else 268)]):
            radial=V((dx,dy*78,0))/414
            a=pel+V((s*.106,0,.081))+radial*.94
            b=hip+thigh*(length/414)+swing@(radial*(1.30 if j==2 else 1.31))
            if j==2 and i==1:
                # Let the tail drop behind the joint even on a bent leg.
                b=b.lerp(knee+V((-.098,.306,-.158)),.68)
            w,h=(16,66) if j==1 else (55,14)
            if j==2:
                w,h=55,18
            profile=[(0,w,h,0),(49,w,h,0),(80,w*.73,h*.9,0),(110,w*.45,h*.53,0)]
            if j==2 and i==1:
                # Narrow, split-looking point with a broader fold above the knee.
                profile=[(0,w,h,0),(47,w*1.15,h,0),(88,w*.64,h*.82,3),(110,12,6,6)]
            orient=(-Z).rotation_difference(b-a).to_matrix()
            tube(profile,a,orient@Matrix.Diagonal((1,1,(b-a).length*414/110)),
                 blue,(313+s*25,1414-s*52,386,530),rag=True,patchable=(j!=2 or i==1))
        finish('leg')
    if draw:
        grip=pel+V((.052,-(.76,.80,.82,.75)[f],(.48,.51,.50,.43)[f]))
        hand=pel+V((.018,(-.31,-.115,.035,.148)[f],(.47,.52,.53,.42)[f]))
        axis=(Z+V((.18,0,0))).normalized()
        forward=F
    elif run:
        grip=pel+V((.342,.055-.26*sw,.085+.105*sw))
        hand=pel+V((-.335,-.22+.4*sw,.16-.16*sw))
        axis=V((.08,.721,.688)).normalized()
        forward=V((.86,-.41,.33)).normalized()
    else:
        grip=pel+V((.265,-.421,.045))
        hand=pel+V((-.393,-.109,-.06))
        axis=V((.98,.06,.25)).normalized()
        forward=V((.18,0,-.98)).normalized()
    for s,target in ((-1,hand),(1,grip)):
        shoulder=body(s*99,146 if s<0 else 167)
        el,_=ik(shoulder,target,.323,.341,V((s,.63,-.15 if draw else -.7)))
        u=(el-shoulder).normalized()
        v=(target-el).normalized()
        k=1.15 if s<0 else 1
        limb(shoulder-u*.069,el+u*.038,
             [(0,14,15,0),(27,33*k,35*k,0),(68,31*k,32*k,0),(100,32*k,33*k,0),
              (145,21,22,0),(169,16,17,0)],skin)
        limb(el-v*.042,target,[(0,14,15,0),(23,24*k,24*k,0),(53,27*k,26*k,0),
                              (97,20,21,0),(141,16,17,0)],dirt)
        limb(target-v*.043,target+v*.067,
             [(0,16,17,0),(21,23,24,0),(35,22,24,0),(47,14,17,0)],dirt)
        if s<0:
            bar(shoulder.lerp(el,.35)+V((-.072,-.043,0)),
                shoulder.lerp(el,.59)+V((-.081,-.015,0)),4,(.676,.52,.413))
        if s>0:
            tube([(0,18,40,0),(15,38,60,0),(32,41,61,0),(49,36,55,0)],
                 body(92,125),chest,blue,(442,1320,152,218),rag=True)
            for j in range(6):
                t=.33+j*.091
                bar(el.lerp(target,t),el.lerp(target,t+.10),29-j,(.494,.466,.431) if j%2 else (.558,.528,.49))
        else:
            root=shoulder+Z*.076
            bar(root-Z*.072,root,48,fur)
            for j in range(17):
                a=j*2.4
                q=root+V((.078*math.cos(a),.085*math.sin(a),.024))
                limb(q,q+V((-.076+.04*math.cos(a),.06*math.sin(a),-.12-.028*(j%3))),
                     [(0,18,18,0),(17,20,19,0),(65,2,3,0)],fur if j%3 else (.367,.338,.312))
        finish('arm')
    loaded=draw and f<2
    nock=hand+Z*.041 if loaded else grip-forward*.169
    for s in (-1,1):
        prev=grip
        for j,(u,v,r) in enumerate([(.118,0,15),(.23,.024,16),(.385,-.052,14),
             (.504,-.188 if loaded else -.14,11),(.565,-.225 if loaded else -.169,10),
             (.643,-.182 if loaded else -.125,6)]):
            q=grip+axis*(s*u)+forward*v
            bar(prev,q,r,dark if not j else bone)
            if j==4:
                bar(prev,prev.lerp(q,.55),13,hide)
                bar(q,nock,4.6,hide)
            prev=q
    if loaded:
        tip=grip+Z*.044+F*.208
        bar(nock,tip,7,dark)
        limb(tip,tip+F*.095,[(0,17,17,0),(34,1,1,0)],(.32,.30,.27))
    finish('bow')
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
    rows=[('idle',0),('bow',1),('run',0)] if preview else [(step,f) for f in range(TABLES[step][1])]
    dirs=[0,2,3,4] if preview else range(8)
    for row,(kind,f) in enumerate(rows):
        parts=model(kind,f)
        for col,d in enumerate(dirs):
            pos=ground(col*CW+AX,row*CH+AY)
            W=Matrix.Translation(pos)@Matrix.Rotation(math.pi-d*math.pi/4,4,'Z')@Matrix.Scale(.835*METER,4)
            for name,v,faces,rgb in parts:
                coloured_mesh(name,v,faces,rgb,mat,W)
    mesh_object('sand',[(-20,-100,0),(100,-100,0),(100,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,len(rows)*CH,4)
    render(sc,'berserker_'+step+'.png',7 if preview else 24,transparent=True)

    if preview:
        from hdpack import load
        pixels=load(OUT+'preview.png')
        solid=pixels[pixels[...,3]>242]
        rgb=solid[:,2::-1]/255
        lum=rgb[rgb.max(-1)>.1]@np.array([.299,.587,.114])
        bg=np.minimum(255,pixels[...,2::-1]+(1-pixels[...,3:4]/255)*[191,159,116]).astype(np.uint8)
        K.png(OUT+'small.png',768,576,bg.tobytes())
        crop=bg.reshape(3,192,4,192,3)[:,15:143,:,24:152].reshape(384,512,3)
        K.png(OUT+'large.png',2048,1536,crop.repeat(4,0).repeat(4,1).tobytes())
        print('preview tone',lum.mean(),(lum>.75).mean(),'blue',rgb[solid[:,4]>128].mean(0)*255)

def pack():
    from hdpack import Pack, load
    p=Pack()
    for kind in ('bow','idle','run'):
        off,n=TABLES[kind]
        pixels=load(OUT+kind+'.png')
        for d in range(8):
            for f in range(n):
                p.add(kind,5,off+d*8,d,f,pixels,d,f,(CW,CH),(AX,AY))
    p.save('berserker')

if __name__=='__main__':
    step=sys.argv[-1]
    if step=='check':
        check()
    elif step=='pack':
        pack()
    elif step=='stride':
        draw('run')
        pack()
    elif step=='all':
        for kind in TABLES:
            draw(kind)
        pack()
    else:
        draw(step)
