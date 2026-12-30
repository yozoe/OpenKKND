"""SWAT. Queue Blender steps preview, idle, aim, run, pack.
Run check with Blender's bundled Python. It uses sips for JPEG encoding.
"""
import os
import sys
import struct
import math
import numpy as np

sys.dont_write_bytecode = True
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import kknd_assets as K

DESIGN = K.R + "art/design/swat/"
OUT = ROOT + "/out/swat_"
TABLES = dict(idle=(1344, 1), aim=(1408, 4), run=(1472, 6))
MOBD = 0x4c
CW, CH, AX, AY = 72, 64, 28, 38


def gun():
    # Black telescopic sight, perforated shroud and raised sight from gameview.
    black, steel, edge = (.016,.016,.017), (.056,.053,.049), (.12,.116,.11)
    parts = [
        ("box",(0,-.22,.035),(.032,.106,.048),steel),
        ("box",(0,-.33,.018),(.04,.02,.082),black),
        ("tube",(0,-.12,.05),(.03,.06),edge),
        ("box",(0,.066,.05),(.042,.157,.058),steel),
        ("box",(0,0,-.055),(.026,.03,.07),black),
        ("mag",(0,.137,-.063),(.032,.05,.082),black),
        ("box",(0,.07,.114),(.032,.145,.014),black),
        ("tube",(0,.044,.174),(.036,.11),steel),
        ("tube",(0,.135,.174),(.044,.029),black),
        ("box",(0,.038,.137),(.02,.053,.027),edge),
        ("tube",(0,.369,.056),(.043,.158),steel),
        ("tube",(0,.598,.056),(.021,.082),steel),
        ("tube",(0,.68,.056),(.03,.044),black),
        ("box",(0,.642,.108),(.012,.016,.056),black)]
    parts += [("box",(0,-.293+k*.035,.035),(.039,.016,.057),(.115+.027*(k%2),.081,.048)) for k in range(4)]
    return parts + [("box",(0,.25+i*.047,.098),(.016,.016,.004),black) for i in range(6)]


def build():
    import rifleman as r
    from common import bpy
    from mathutils import Vector
    # The rig is local to this Blender invocation. Project the SWAT drawing
    # onto new meshes using the shared bilinear sampler and bone transforms.
    im = bpy.data.images.load(DESIGN+"turnaround.png")
    w,h = im.size
    assert (w,h)==(2172,724)
    a = np.empty((h,w,4),np.float32)
    im.pixels.foreach_get(a.ravel())
    r._S.update(rgb=a[::-1,:,:3],mask=None)
    # Preserve the old rest mesh coordinates independently of the new texture.
    r.FOOT,r.PPM=856,456.
    r.gun_parts = gun
    r.GLOVE = (.038,.022,.015)
    r.SKIN = (.054,.034,.023)
    r.cloth_material("drawn",.9).node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.095

    navy = (.198,.284,.51)
    jacket = (.224,.329,.566)
    cobalt = (.225,.329,.57)
    rust = (.385,.215,.125)
    leather = (.218,.158,.116)
    strap = (.322,.218,.155)
    canvas = (.51,.43,.337)
    steel = (.326,.297,.269)
    seam = (.085,.092,.128)
    rubber = (.132,.122,.114)

    def dye(c,base):
        # Use the luminance of the drawing without projecting the bag onto the legs.
        blue = c[:,2]>c[:,0]*1.13
        gain=np.where(blue,np.clip(.94+1.16*(c[:,2]-.36),.76,1.105),.91)
        return gain[:,None]*base

    class Swat(r.Body):
        def piece(self,bone,v,f,col):
            v=np.asarray(v,float)
            self.add(v,f,[(bone,1)],color=np.broadcast_to(col,v.shape).copy(),relief=0)

        def rod(self,bone,a,b,radius,col,power=2,n=12):
            axis=(Vector(b)-Vector(a)).normalized()
            u=axis.orthogonal().normalized()
            v=axis.cross(u)
            x,y=r.superellipse(n,power)
            self.piece(bone,[Vector(p)+radius*(u*i+v*j) for p in (a,b) for i,j in zip(x,y)],
                       r.grid_faces(2,n),col)

        def block(self,bone,p,size,col):
            x,y,z=p
            a,b,c=size
            rows=z+c*np.array([1,.82,-.82,-1])
            k=np.array([.82,1,1,.82])
            v,f=r.loft(r.FOOT-rows*r.PPM,x-a*k,x+a*k,y-b*k,y+b*k,16,4)
            self.piece(bone,v,f,col)

        def slab(self,bone,surface,inside,colors):
            # Sew both skins around the entire boundary, including the bent corners.
            m,n,_=surface.shape
            l=m*n
            front=[(i,i+1,i+n+1,i+n) for i in range(l-n) if i%n!=n-1]
            edge=[*range(n),*range(2*n-1,l,n),*range(l-2,l-n-1,-1),*range(l-2*n,0,-n)]
            faces=front+[tuple(l+i for i in reversed(q)) for q in front]
            faces.extend((b,a,a+l,b+l) for a,b in zip(edge,edge[1:]+edge[:1]))
            c=np.broadcast_to(colors,surface.shape).reshape(-1,3)
            self.piece(bone,np.vstack((surface,inside)).reshape(-1,3),faces,np.vstack((c,c*.51)))

        def profile(self,points,bone,base,power=2.5):
            p=np.array(points).T
            rows=np.linspace(*p[0,[0,-1]],max(8,int(np.ptp(p[0])/4)))
            x,width,y,b=[np.interp(rows,p[0],q) for q in p[1:]]
            v,f=r.loft(rows,(x-width)/456,(x+width)/456,(y-893)/456,(b-893)/456,32,power)
            u,d,z=v.T
            c=r.sample(np.where(d<0,512+380*u,1662-380*u),710-357*z)
            if base in (navy,jacket):
                col=dye(c,base)
                fold=np.cos(57*z+3*np.sin(29*u)+15*d)
                v[:,1]*=1+.029*fold
                col*=1+.095*fold[:,None]
            else:
                col=base
            self.piece(bone,v,f,col)

        def torso(self):
            self.profile([(108,0,42,845,936),(145,0,64,830,947),(180,0,91,820,961),
                          (228,0,88,812,958),(292,0,76,814,949),(358,0,72,820,945)],"chest",jacket)
            self.profile([(316,0,73,818,940),(388,0,89,812,952),(451,0,90,821,949)],"pel",navy)
            self.profile([(335,0,83,807,952),(370,0,84,806,952)],"pel",leather)
            self.profile([(112,0,54,830,946),(141,0,60,825,950)],"chest",navy)

        def head(self):
            self.profile([(56,0,39,826,930),(108,0,34,830,914),(128,0,21,849,902)],"head",rubber)
            self.profile([(81,0,29,822,867),(116,0,29,793,866),(134,0,20,814,867)],"head",(.531,.404,.308))
            self.profile([(15,0,12,861,899),(21,0,29,841,918),(38,0,44,826,932),
                          (59,0,49,820,937),(94,0,48,826,934),(101,0,43,832,928)],"head",cobalt,2)
            v=self.v[-1]
            x,y,z=v.T
            # Project the repaired crown, keeping the face entirely in shadow.
            c=r.sample(np.where(y<-.024,512+346*x,1662-346*x),710-357*z)
            patch=((x+.038)**2+(.84*y+.018)**2 < .048**2)&(z>1.778)
            paint=dye(c,(.219,.32,.572))
            paint[(z<1.692)&(np.sin(81*x+48*y)>.5)]=rust
            paint[patch]=(.373,.264,.199)
            self.c[-1][:]=paint
            for dx,dy,dz in [(-.019,-.056,1.823),(-.058,-.009,1.81)]:
                self.block("head",(dx,dy,dz),(.01,.009,.009),steel)
            self.profile([(48,0,43,808,860),(56,0,51,796,878),(94,0,49,803,875),
                          (99,0,40,810,860)],"head",(.053,.051,.05),3.4)
            for s in (-1,1):
                self.rod("head",(s*.085,-.04,1.705),(s*.119,-.04,1.705),.04,navy)
            for a,b in [((.017,-.194,1.676),(.044,-.199,1.713)),((.044,-.199,1.713),(.036,-.207,1.748))]:
                self.rod("head",a,b,.0028,(.115,.11,.105))

        def leg(self,i):
            s=2*i-1
            def legpart(bone,points,col=navy):
                self.profile([(y,s*x,w,f,b) for y,x,w,f,b in points],(bone,i),col)
            legpart("thigh",[(386,46,39,831,933),(437,51,48,824,945),(511,60,46,836,943),
                             (547,63,42,838,939),(600,69,32,849,919)])
            legpart("shin",[(552,69,35,843,930),(611,73,37,842,934),(659,78,43,851,942),
                            (696,84,37,859,939)])
            boot=rubber if i else leather
            legpart("shin",[(674,82,34,854,933),(701,84,37,859,939),(776,94,27,867,928),
                            (815,98,29,861,930)],boot)
            legpart("foot",[(764,98,26,866,925),(796,98,30,850,931),(827,98,36,805,939),
                            (854,98,39,799,941)],boot)
            legpart("foot",[(838,98,38,800,940),(854,98,39,799,941)],(.083,.064,.047))
            if not i:
                legpart("shin",[(554,68,19,836,868),(591,69,39,815,870),(630,70,24,830,865)],steel)
                for k in range(3):
                    self.rod(("shin",i),(-.235,-.073,.21+k*.042),(-.168,-.073,.225+k*.042),.009,strap)
            else:
                for k in range(5):
                    legpart("shin",[(656+k*19,77+k*4,44-k*2,845+k*2,944-k),
                                    (689+k*19,81+k*4,42-k*2,850+k*2,942-k)],tuple(np.array((.39,.356,.308))*(.83+.17*(k%2))))
                    v=self.v[-1]
                    v[:,2]+=(-1)**k*.24*v[:,1]
            self.block(("foot",i),(s*.215,-.078,.087),(.074,.023,.017),strap)
            if i: self.tail()

        def arm(self,i):
            for bone,start,end,profile in [
                ("arm","sh","el",[(-.09,.025),(-.06,.083),(0,.112),(.062,.113),
                                  (.068,.093),(.15,.086),(.25,.068),(.30,.049)]),
                ("fore","el","wr",[(-.04,.052),(0,.07),(.08,.078),(.165,.066),(.25,.052),(.28,.043)])]:
                origin = r.REST[start,i]
                axis = (r.REST[end,i]-origin).normalized()
                cross = axis.cross(Vector((0,1,0)))
                deep = axis.cross(cross)
                t = np.linspace(profile[0][0],profile[-1][0],32)
                radius = np.interp(t,*zip(*profile))
                x,y = r.superellipse(28,2.3)
                v = np.array([origin+axis*u+(cross*a+deep*b)*float(rad)
                              for u,rad in zip(t,radius) for a,b in zip(x,y)])
                f = r.grid_faces(len(t),28)
                along=np.repeat(t,28)
                angle=np.tile(np.arange(28)*math.tau/28,32)
                col=r.sample(512+v[:,0]*380,710-v[:,2]*379)
                fold=np.cos(along*99+1.7*np.cos(angle*2))
                quilt=np.abs(np.cos(41*along+angle*3)*np.cos(41*along-angle*3))
                col=dye(col,jacket)*(.88+.079*fold+.18*quilt)[:,None]
                col[(quilt<.048)|(along>.228) if bone=="fore" else quilt<.048]*=.56
                v+=r.normals(v,f)*(.004*fold+.004*quilt)[:,None]
                self.piece((bone,i),v,f,col)

        def tail(self):
            t,u=np.mgrid[0:1:20j,-1:1:33j]
            length=.425+.094*np.sin(6*u)+.081*np.cos(10*u)+.043*np.sin(36*u)
            z=1.108-t*(length+.148)
            crease=9*u+1.9*t+1.2*np.sin(4*t+3*u)
            x=.192+.158*t+.009*np.sin(crease)-.044*u**2
            y=u*(.139+.069*t)+.043*t
            v=np.stack([x,y,z],-1)
            c=(.97-.2*t+.11*np.sin(crease))[...,None]*np.array((.216,.31,.55))
            c[(abs(u+.15+.24*t)<.235)&(abs(t-.68+.11*u)<.116)]=(.436,.309,.223)
            c[-2]*=.63
            c[-1]=rubber
            self.slab(("thigh",1),v,v-[.013,0,0],c)

        def shoulders(self):
            t,u=np.mgrid[0:1:28j,-1:1:21j]
            bend=10/27
            x=np.interp(t,[0,bend,1],[-.135,-.361,-.516])
            y=.018+(.148+.048*t)*u
            z=np.interp(t,[0,bend,1],[1.595,1.635,1.365])-.014*u
            z+=t**9*(.023*np.sin(14*u)+.037*u-.032*(u<-.56))
            v=np.stack([x,y,z],-1)
            c=r.sample((451-105*t+13*u).ravel(),(112+101*t+7*u).ravel())
            colors=.42*dye(c,cobalt).reshape(v.shape)+.58*np.array(cobalt)
            colors[(t>.926+.031*np.sin(13*u))|((abs(u)>.91)&(np.sin(28*t+u)>.38))]=rust
            colors[9:11,2:5]=rust
            colors[1:4,14:16]=rust
            colors[8:11,17:20]=rust
            colors[21:24,1:4]=rust
            colors[23:26,13:15]=rust
            colors[10,6:15]*=1.075
            colors[-1,::3]=steel
            self.slab("chest",v,v+np.stack([.018+.049*t,-.023*u,-.056+.034*t],-1),colors)
            for k,col,rad,span in [(19,(.358,.34,.317),.015,10),(14,rubber,.019,5),(13,steel,.012,5)]:
                for j in range(10-span,10+span):
                    self.rod("chest",v[k,j],v[k,j+1],rad,col)
            def tyre(t,u):
                a=.26+1.37*t
                return np.stack([.131+.243*np.sin(a)-.024*u*u,.024+.136*u,
                                 1.397+.209*np.cos(a)-.037*u*u],-1)
            v=tyre(t,u)
            self.slab("chest",v,v+[-.038,0,-.049],rubber)
            for k in range(4):
                for j in range(2):
                    l,q=np.mgrid[0:1:5j,0:1:5j]
                    a=(k+.087+.665*l+.15*(q if j else 1-q))/4
                    tread=tyre(a,j*1.06+.94*q-1)
                    normal=np.stack([np.sin(.26+1.37*a),.51*(2*j-1)+q*.16-.08,np.cos(.26+1.37*a)],-1)
                    self.slab("chest",tread+.048*normal,tread-.012*normal,(.184,.174,.166))
            for j in range(20):
                self.rod("chest",v[6,j]+[0,0,.018],v[6,j+1]+[0,0,.018],.013,canvas)

        def gear(self):
            self.shoulders()
            t,u=np.mgrid[0:1:16j,-1:1:20j]
            v=np.stack([u*.174,-.197+.047*u*u-.012*t,
                        1.476-.244*t+.017*np.sin(u*7)*t**6-.047*(u>.6)*(1-t)**4],-1)
            colors=dye(r.sample((515+57*u).ravel(),(157+72*t).ravel()),cobalt).reshape(v.shape)
            colors[-1]=rust
            self.slab("chest",v,v+[0,.058,0],colors)
            for side in (-1,1):
                v=np.stack([-.154+.321*t+.041*u,side*(.103+.123*np.sin(2.48*t)),
                            1.582-.557*t+.019*u],-1)
                self.slab("chest",v,v-[0,side*.036,0],strap)
            self.block("chest",(-.053,-.21,1.404),(.055,.016,.045),steel)
            self.block("chest",(-.053,-.222,1.404),(.038,.013,.03),leather)

            # Roll the blanket texture around a transverse axis. Both rope bands
            # follow the whole cylinder, including the hidden underside.
            n=32
            x=np.tile(np.linspace(-1,1,57)[:,None],(1,n))
            a=np.tile(np.arange(n)*math.tau/n,(57,1))
            radius=.103+.005*np.cos(16*x+2*np.sin(3*a))+.006*np.sin(5*a+x)
            def centre(x):
                return 1.463-.028*x-.028*(1-x*x)
            v=np.stack([x*.282,.207+radius*np.cos(a),centre(x)+radius*np.sin(a)],-1)
            wool=np.array((.298,.271,.246))
            c=np.where((abs(abs(x)-.695)<.152)[...,None],(.195,.298,.53),wool)
            c*= (1+.11*np.sin(5*a+x)+.07*np.cos(16*x+2*np.sin(a*3)))[...,None]
            self.piece("chest",v.reshape(-1,3),r.grid_faces(57,n),c.reshape(-1,3))
            for side in (-1,1):
                x=.102*side
                z=centre(x/.282)
                self.rod("chest",(x-.015,.207,z),(x+.015,.207,z),.116,(.411,.34,.255),n=28)
                theta=np.linspace(0,math.tau*1.83,34)
                radius=np.linspace(.009,.097,len(theta))
                spiral=list(zip([.284*side]*len(theta),.207+radius*np.cos(theta),
                                centre(side)+radius*np.sin(theta)))
                for a,b in zip(spiral,spiral[1:]):
                    self.rod("chest",a,b,.014,(.093,.082,.072),n=6)
            self.block("pel",(-.219,.026,.914),(.093,.113,.127),(.402,.308,.207))
            self.block("pel",(-.248,.026,.978),(.083,.117,.071),canvas)
            self.block("pel",(-.255,.026,1.052),(.077,.098,.016),strap)
            self.block("pel",(-.327,.026,.93),(.012,.022,.109),leather)
            self.block("pel",(-.34,.026,.926),(.013,.028,.02),steel)
            self.block("pel",(-.197,-.147,.924),(.062,.054,.084),steel)
            self.block("pel",(-.197,-.147,1.011),(.025,.023,.024),strap)
            self.roll=self.n

    r._B[:] = [Swat()]
    return r.soldier


def render_sheet(kind):
    from common import reset, short_shadows, camera, render, mesh_object, ground, PX, SE, METER, Vector
    scene = reset()
    short_shadows()
    model = build()
    preview = kind == "preview"
    rows = [("idle",0)] if preview else [(kind,i) for i in range(TABLES[kind][1])]
    dirs = [0,2,4,6] if preview else range(8)
    for j,(action,i) in enumerate(rows):
        t = (0,1,.55,.2)[i] if action=="aim" else i/6
        for k,d in enumerate(dirs):
            # Fit the 1.84-unit drawing to the original 17-pixel upright profile.
            # Preserve the common camera and pixel scale across all actions.
            change = {}
            if action == "idle":
                # The source shows a broad diagonal across the chest from
                # front/back, but the muzzle dips in both profile views.
                change = dict(gdir=(.92,-.32,-.32) if d in (0,4) else
                              (.08,-.86,-.72) if d in (2,6) else (.47,-.60,-.83))
            elif action == "run":
                change = dict(gdir=(.95,-.12,-.29))
            if change:
                change["gdir"] = Vector(change["gdir"])
            model(action,t,math.pi-d*math.pi/4,ground(k*CW+AX,j*CH+AY),
                  change=change,scale=METER*.78)
    w,h = len(dirs)*CW,len(rows)*CH
    x,y = w*PX+20,-h*PX/SE-20
    mesh_object("ground",[(-20,y,0),(x,y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(scene,w,h,4)
    render(scene,"swat_"+kind+".png",8 if preview else 22,transparent=True)


def pack():
    from hdpack import Pack,load
    p = Pack()
    for kind,(offset,count) in TABLES.items():
        sheet = load(OUT+kind+".png",vivid=1.15,contrast=1.14,blue=1.12)
        for d in range(8):
            for f in range(count):
                p.add(kind,MOBD,offset+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    assert len(p.found)==86
    p.save("swat")


def review(frames,entries):
    import subprocess
    sand = (204,169,117)
    def tile(rgba):
        return np.clip(rgba[:,:,2::-1]+np.array(sand)*(1-rgba[:,:,3:]/255),0,255).astype(np.uint8)

    # All distinct packed images, grouped by action and bearing.
    for j in range(0,len(entries),12):
        board=np.full((3*132,4*132,3),sand,np.uint8)
        for i,(_,_,rgba,_) in enumerate(list(entries.values())[j:j+12]):
            h,w=rgba.shape[:2]
            x,y=i%4*132+(132-w)//2,i//4*132+(132-h)//2
            board[y:y+h,x:x+w]=tile(rgba)
        K.png(OUT+"detail%d.png"%(j//12),2112,1584,board.repeat(4,0).repeat(4,1).tobytes())

    if not os.path.isfile(OUT+"first.hds"):
        return
    old=open(OUT+"first.hds","rb").read()
    board=np.full((1168,2032,3),sand,np.uint8)
    subprocess.run(["sips","-s","format","bmp",DESIGN+"gameview.png","--out",OUT+"goal.bmp"],check=True)
    ref=np.fromfile(OUT+"goal.bmp",np.uint8,offset=54).reshape(1024,1536,3)[:,:,::-1]
    board[:1024,:1008]=ref[:,:1008]
    for i,d in enumerate((0,4,8,12)):
        ox,oy,_,entry=frames["idle",d,0]
        num=next(k for k,e in enumerate(entries.values()) if e is entry)
        x,y,w,h,o=struct.unpack_from("<4iI",old,36+36*num)
        prev=np.frombuffer(old,np.uint8,w*h*4,o).reshape(h,w,4)
        for k,(dx,dy,rgba,_) in enumerate(((x,y,prev,0),entry)):
            canvas=np.full((128,128,3),sand,np.uint8)
            a,b=56-ox*4+dx,90-oy*4+dy
            h,w=rgba.shape[:2]
            canvas[b:b+h,a:a+w]=tile(rgba)
            x0=110+508*i+k*148
            board[1032:1160,x0:x0+128]=canvas
        y,x=i//2*512,1008+i%2*512
        board[y:y+512,x:x+512]=canvas.repeat(4,0).repeat(4,1)
    K.png(OUT+"comparison.png",2032,1168,board.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","97",OUT+"comparison.png",
                    "--out",DESIGN+"wasteland.jpg"],check=True)


def check():
    import subprocess
    level = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    mob = level.tab("MOBD")[MOBD]
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    with open(K.R+"bin/HD/swat.hds","rb") as src:
        data = src.read()
    magic,version,scale,count,team = struct.unpack_from("<4s4I",data)
    assert (magic,version,scale,count)==(b"KHDS",1,4,86)
    entries = {}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,offset = struct.unpack_from("<4I4iI",data,20+36*i)
        rgba = np.frombuffer(data,np.uint8,cw*ch*4,offset).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,offset+cw*ch*4).reshape(ch,cw)
        # The helmet, salvaged panels and quilted uniform carry team colour.
        # Exclude the translucent shadow from the visible body area.
        coverage = (mask[rgba[:,:,3]>220]>128).mean()
        assert coverage>.15
        entries[v,w,h,m] = (x,y,rgba,coverage)
    assert np.mean([e[3] for e in entries.values()])>.20
    frames = {}
    used = set()
    for action,(off,n) in TABLES.items():
        for d in range(16):
            seq = level.u(mob+off+4*d)
            assert seq+4+n*4 not in level.ptr
            for i in range(n):
                ptr = seq+4+4*i
                assert ptr in level.ptr
                f = level.u(ptr)
                ox,oy = struct.unpack_from("<ii",level.d,f)
                im = level.u(f+12)
                w,h,pixels,flags,_ = level.sprite(im)
                key = K.raw_hash(level,im)[2],w,h,flags&1
                used.add(key)
                frames[action,d,i] = (ox,oy,np.frombuffer(pixels,np.uint8).reshape(h,w),entries[key])
    assert used==set(entries)
    review(frames,entries)
    print(len(frames),"slots,",len(used),"keys, minimum mask fraction",min(e[3] for e in entries.values()))
    # Keep one origin per direction across the animation. Allow room for
    # the long rifle in the direction it points without shrinking the art.
    refs = [(action,d,0) for action in TABLES for d in range(16)]
    refs += [(action,d,i) for d in (4,10) for action,(_,n) in TABLES.items() for i in range(n)]
    width,height = 133,133
    canvas = np.full((12*height,12*width,3),(204,169,117),np.uint8)
    anchors = {}
    for d in range(16):
        bounds = []
        for (_,direction,_),(ox,oy,idx,(x,y,rgba,_)) in frames.items():
            if direction != d:
                continue
            h,w = rgba.shape[:2]
            bounds.append((min(0,x)-4*ox,min(0,y)-4*oy,
                           max(w+x,4*idx.shape[1])-4*ox,max(h+y,4*idx.shape[0])-4*oy))
        left,top = np.min(bounds,axis=0)[:2]
        right,bottom = np.max(bounds,axis=0)[2:]
        assert right-left<=width and bottom-top<=height,(d,left,top,right,bottom)
        anchors[d] = (np.clip(60,-left,width-right),np.clip(90,-top,height-bottom))
    for j,ref in enumerate(refs):
        ox,oy,idx,(x,y,rgba,_) = frames[ref]
        row,col = divmod(j,6)
        tile = canvas[row*height:(row+1)*height,col*2*width:(col+1)*2*width]
        if (row+col)%2:
            tile[:] = (216,182,132)
        ax,ay = anchors[ref[1]]
        u,v = ax-4*ox,ay-4*oy
        idx = idx.repeat(4,0).repeat(4,1)
        tile[v:v+len(idx),u:u+idx.shape[1]][idx>0] = pal[idx[idx>0]]
        u,v = u+x+width,v+y
        h,w = rgba.shape[:2]
        dst = tile[v:v+h,u:u+w]
        dst[:] = np.minimum(255,rgba[:,:,2::-1]+dst*(1-rgba[:,:,3:]/255))
    K.png(OUT+"check.png",canvas.shape[1],len(canvas),canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",OUT+"check.png",
                    "--out",DESIGN+"check.jpg"],check=True)


if __name__ == "__main__":
    step = sys.argv[-1]
    if step == "pack":
        pack()
    elif step == "check":
        check()
    elif step in TABLES or step == "preview":
        render_sheet(step)
    else:
        raise SystemExit("Expected preview, idle, aim, run, pack or check")
