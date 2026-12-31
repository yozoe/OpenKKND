"""Evolved shotgunner. Run reference/check with numpy, preview/idle/aim/run/pack via the Blender queue."""
import os, sys, struct, math, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + "art/design/shotgunner/"
TABLES = dict(idle=(1408, 1), aim=(1472, 5), run=(1536, 6))
MOBD = 0x44
STEP = sys.argv[-1]


def source(l, kind, d, f):
    tab = l.u(l.tab("MOBD")[MOBD] + TABLES[kind][0] + 4*d)
    p = l.u(tab + 4 + 4*f)
    return l.u(p+12), *struct.unpack_from("<ii", l.d, p)


def originals():
    l = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
    pal[0] = (191,161,119)
    return l, pal


if __name__ == "__main__" and STEP == "reference":
    l, pal = originals()
    out = np.full((12*36,8*44,3), pal[0], np.uint8)
    for d in range(8):
        row = 0
        for kind, (_, count) in TABLES.items():
            frames = []
            for f in range(count):
                im, x, y = source(l, kind, d*2, f)
                w,h,p,*_ = l.sprite(im)
                frames.append((im,x,y,w,h))
                a,b = d*44+22-x,row*36+26-y
                out[b:b+h,a:a+w] = pal[np.frombuffer(p,np.uint8).reshape(h,w)]
                row += 1
            if d==2: print(kind,frames)
    K.png(DESIGN+"original.png",352*4,432*4,out.repeat(4,0).repeat(4,1).tobytes())
    sys.exit()

CW, CH, AX, AY = 52, 44, 26, 27
DIRECTIONS = dict(idle=[0,2,4,6], aim=list(range(8)), run=list(range(8)))
TIMES = dict(idle=[0], aim=[0,1,.55,.18], run=[i/6 for i in range(6)])


def review(frames,entries):
    prefix=K.R+"art/prototype/out/shotgunner_"
    sand = (191,161,119)
    def tile(rgba):
        return np.clip(rgba[:,:,2::-1]+np.array(sand)*(1-rgba[:,:,3:]/255),0,255).astype(np.uint8)

    # All distinct packed images, grouped by action and bearing.
    for j in range(0,len(entries),12):
        board=np.full((3*132,4*132,3),sand,np.uint8)
        for i,(_,_,rgba,_) in enumerate(list(entries.values())[j:j+12]):
            h,w=rgba.shape[:2]
            x,y=i%4*132+(132-w)//2,i//4*132+(132-h)//2
            board[y:y+h,x:x+w]=tile(rgba)
        K.png(prefix+"detail%d.png"%(j//12),2112,1584,board.repeat(4,0).repeat(4,1).tobytes())

    if not os.path.isfile(prefix+"pass2.hds"):
        return
    old=open(prefix+"pass2.hds","rb").read()
    board=np.full((1168,2032,3),sand,np.uint8)
    subprocess.run(["sips","-s","format","bmp",DESIGN+"gameview.png","--out",prefix+"goal.bmp"],check=True)
    ref=np.fromfile(prefix+"goal.bmp",np.uint8,offset=54).reshape(1024,1536,3)[:,:,::-1]
    board[:1024,:1008]=ref[:,:1008]
    for i,d in enumerate((0,4,8,12)):
        ox,oy,_,entry=frames["idle",d,0]
        num=next(k for k,e in enumerate(entries.values()) if e is entry)
        x,y,w,h,o=struct.unpack_from("<4iI",old,36+36*num)
        prev=np.frombuffer(old,np.uint8,w*h*4,o).reshape(h,w,4)
        for k,(dx,dy,rgba,_) in enumerate(((x,y,prev,0),entry)):
            canvas=np.full((128,128,3),sand,np.uint8)
            a,b=62-ox*4+dx,81-oy*4+dy
            h,w=rgba.shape[:2]
            canvas[b:b+h,a:a+w]=tile(rgba)
            x0=110+508*i+k*148
            board[1032:1160,x0:x0+128]=canvas
        y,x=i//2*512,1008+i%2*512
        board[y:y+512,x:x+512]=canvas.repeat(4,0).repeat(4,1)
    K.png(prefix+"comparison.png",2032,1168,board.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","97",prefix+"comparison.png",
                    "--out",DESIGN+"wasteland.jpg"],check=True)


def compare():
    l,pal = originals()
    data = open(K.R+"bin/HD/shotgunner.hds","rb").read()
    magic,ver,scale,n = struct.unpack_from("<4sIII",data)
    assert (magic,ver,scale)==(b"KHDS",1,4)
    lookup = {}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from("<4I4iI",data,20+36*i)
        lookup[v,w,h,m] = x,y,cw,ch,o
    entries={}
    frames={}
    used = set()
    def pair(kind,d,f):
        image,x,y = source(l,kind,d,f)
        w,h,p,flags,_ = l.sprite(image)
        key = K.raw_hash(l,image)[2],w,h,flags&1
        used.add(key)
        dx,dy,a,b,o = lookup[key]
        rgba = np.frombuffer(data,np.uint8,a*b*4,o).reshape(b,a,4)
        mask = np.frombuffer(data,np.uint8,a*b,o+4*a*b)
        entries.setdefault(key,(dx,dy,rgba,mask))
        frames[kind,d,f]=(x,y,key,entries[key])
        assert (mask>127).sum()>100
        left = np.full((176,192,3),pal[0],np.uint8)
        right = left.copy()
        u,t = 96-4*x,108-4*y
        left[t:t+h*4,u:u+w*4] = pal[np.frombuffer(p,np.uint8).reshape(h,w)].repeat(4,0).repeat(4,1)
        u,t = u+dx,t+dy
        assert u>=0 and t>=0 and u+a<=192 and t+b<=176, (kind,d,f,u,t,a,b)
        right[t:t+b,u:u+a] = np.minimum(255,rgba[:,:,2::-1]+pal[0]*(1-rgba[:,:,3:]/255))
        return np.hstack((left,right))
    for k,(_,count) in TABLES.items():
        for d in range(16):
            for f in range(count): pair(k,d,f)
    assert len(used)==n
    # Eight bearings per action, then two complete sequences in row order.
    pics = [pair(k,d,0) for k in TABLES for d in range(0,16,2)]
    pics += [pair(k,d,f) for d in (4,10) for k,(_,count) in TABLES.items() for f in range(count)]
    # Give north-facing barrels and long diagonal shadows extra clearance.
    rows = []
    for i in range(0,len(pics),4):
        row = np.hstack(pics[i:i+4])
        y = np.where(np.abs(row.astype(int)-pal[0]).max(axis=(1,2))>4)[0]
        rows.append(row[y.min()-3:y.max()+4])
    print([len(r) for r in rows])
    gap = min(6,(1600-sum(map(len,rows)))//len(rows))
    assert gap>=0
    canvas = np.vstack([np.vstack((r,np.full((gap,r.shape[1],3),pal[0],np.uint8))) for r in rows])
    path = K.R+"art/prototype/out/shotgunner_check.png"
    K.png(path,canvas.shape[1],canvas.shape[0],canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,"--out",DESIGN+"check.jpg"],check=True)
    print(n,"verified")
    review(frames,entries)


if __name__ == "__main__" and STEP == "check":
    compare()
    sys.exit()

from common import *
from hdpack import Pack, load
import soldier
import importlib.util

# Reuse the rifleman skinning functions with this sheet's own rest landmarks.
spec = importlib.util.spec_from_file_location("shotgunner_rig", HERE+"/rifleman.py")
rig = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rig)
V = Vector
rig.FOOT,rig.PPM = 856,456.
for i in range(2):
    rig.REST["sh",i].x *= 1.25
    rig.REST["sh",i].z += .044+.038*i
rig.REST["neck"] = V((0,-.033,1.594))
rig.GLOVE,rig.SKIN = (.175,.121,.089),(.218,.158,.11)


def reach(a,c,l1,l2,pole):
    if l1 == rig.L_ARM:
        length=max(.60,(c-a).length*1.003)
        return soldier.ik(a,c,length*.515,length*.485,pole)
    return soldier.ik(a,c,l1,l2,pole)


rig.ik = reach


def texture():
    im=bpy.data.images.load(DESIGN+"turnaround.png")
    w,h=im.size
    a=np.empty((h,w,4),np.float32)
    im.pixels.foreach_get(a.ravel())
    rig._S.update(rgb=a[::-1,:,:3],mask=None)
    for name in ("drawn","hands","gunmetal"):
        mat=rig.cloth_material(name,.86,.17 if name=="gunmetal" else 0)
        mat.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.126


def hide(v):
    x,y,z=v.T
    # Pattern locked to rest coordinates, including the thin pale scars.
    c=rig.sample(941+np.sin(21*x+16*y)*26,211+np.sin(11*z+8*y)*39)
    light=np.clip(1+1.25*(c.mean(1)-.48),.82,1.16)
    light+=.092*np.sin(63*x+38*z)*np.sin(47*y-52*z)
    light+=.151*(np.cos(51*x+25*z+13*y+np.sin(38*y))>.97)
    return light[:,None]*(.514,.448,.391)


shirt=(.272,.389,.535)
pants=(.209,.293,.409)
patch=(.461,.429,.384)
rubber=(.344,.319,.299)


class Raider(rig.Body):
    def piece(self,bone,v,f,col):
        v=np.asarray(v,float)
        self.add(v,f,[(bone,1)],color=np.broadcast_to(col,v.shape).copy(),relief=0)

    def rod(self,bone,a,b,radius,col,power=2,n=12):
        axis=(Vector(b)-Vector(a)).normalized()
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        x,y=rig.superellipse(n,power)
        self.piece(bone,[Vector(p)+radius*(u*i+v*j) for p in (a,b) for i,j in zip(x,y)],
                   rig.grid_faces(2,n),col)

    def block(self,bone,p,size,col):
        x,y,z=p
        a,b,c=size
        rows=z+c*np.array([1,.82,-.82,-1])
        k=np.array([.82,1,1,.82])
        v,f=rig.loft(rig.FOOT-rows*rig.PPM,x-a*k,x+a*k,y-b*k,y+b*k,16,4)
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
        self.piece(bone,np.vstack((surface,inside)).reshape(-1,3),faces,np.vstack((c,c*.61)))



    def profile(self,bone,points,base=None,power=2.35):
        row,*cols=np.array(points).T
        rows=np.linspace(row[0],row[-1],max(9,int(np.ptp(row)/4)))
        x,w,f,b=[np.interp(rows,row,q)/456 for q in cols]
        v,faces=rig.loft(rows,x-w,x+w,f,b,144 if base==shirt else 40,power)
        x,y,z=v.T
        if base is None:
            col=hide(v)*np.clip(.91+z[:,None]*.24,.966,1.02)
        elif base in (shirt,pants):
            tex=rig.sample(np.where(y<0,394+414*x,1522-414*x),790-419*z)
            light=np.where(tex[:,2]>tex[:,0]*1.1,np.clip(1.032+1.48*(tex[:,2]-.35),.64,1.23),.94)
            fold=np.sin(59*z+2*np.cos(34*x)+19*y)+.47*np.cos(90*x+25*z)
            v[:,1]*=1+.052*fold
            col=base*(light+.184*fold)[:,None]
            if base==pants:
                if bone[0]=="shin":
                    end=np.clip(1-(z-z.min())/.12,0,1)
                    z-=end**3*(.034+.038*np.sin(62*x+38*y)+.019*np.cos(108*y))
                    col[end>.81]*=.55
                elif bone[0]=="thigh":
                    col[z>.79]*=.72
                v[:,2]+=.012*np.sin(87*x+21*y)
        else:
            col=base
        self.piece(bone,v,faces,col)

    def torso(self):
        self.profile("pel",[(347,0,95,-67,65),(414,0,105,-77,75),(468,0,86,-53,62)],pants)
        self.profile("chest",[(114,0,54,-48,45),(136,0,150,-78,75),(164,0,165,-89,85),
                    (221,0,141,-90,80),(310,0,121,-101,79),(408,0,116,-85,74)],shirt)
        v=self.v[-1]
        v[:,2]+=.145*v[:,0]*np.clip((v[:,2]-1.31)*4,0,1)
        self.profile("chest",[(78,0,48,-58,36),(155,0,66,-63,51)])
        for k in range(3):
            self.profile("chest",[(108+12*k,0,63,-78,49),(117+12*k,0,73,-86,58),
                         (132+12*k,0,60,-76,49)],(.58,.543,.472))
            x,y,z=self.v[-1].T
            z+=.29*y+(-1)**k*.24*x+.015*np.sin(42*x+2*k+9*y)-.047*np.exp(-((x+.055)/.067)**2)*(y<0)
            self.c[-1]*=(.97+.15*np.sin(z*99+14*x))[:,None]
        # Ragged sleeveless edges over the deltoids.
        for side in (-1,1):
            t,u=np.mgrid[0:1:11j,-1:1:25j]
            a=u*1.53
            x=side*(.214+t*(.104+.014*np.sin(11*u)+.009*np.cos(24*u)))
            y=.01+.159*np.sin(a)
            z=1.488+.019*side+.126*np.cos(a)-.026*t
            v=np.stack([x,y,z],-1)
            col=shirt*(1.023+.14*np.cos(12*u+2*t)-.19*t**8)[...,None]
            self.slab("chest",v,v-[0,0,.06],col)
        # Five split panels, each following the nearest thigh at its tip.
        # Cuts run diagonally through the weave, with a deep notch on one edge.
        seams=np.array([0,.95,2.28,3.19,4.94,math.tau]) - 1.39
        for j,length in enumerate((.31,.166,.341,.196,.363)):
            t,u=np.mgrid[0:1:21j,0:1:29j]
            tear=np.maximum(0,1-abs(u-(.23 if j%2 else .74))/.095)
            if j==2:
                tear+=1.25*np.maximum(0,1-abs(u-.28)/.18)
            cut=length+.122*(-1)**j*(u-.5)-.135*tear+.018*np.sin(21*u+j)
            a=seams[j]+(seams[j+1]-seams[j])*(u+(.46-u)*.165*t**3)+.105*t
            z=1.116-t*cut
            x=(.246+.103*t)*np.cos(a)
            y=(.207+.078*t+.008*np.sin(9*u+j))*np.sin(a)
            v=np.stack((x,y,z),-1)
            col=(1.05+.105*np.sin(9*u+j+2*t)+.058*np.cos(23*u-6*t)-.19*t**6)[...,None]*shirt
            col[t>.88]=(.372,.317,.268)
            if j in (1,4):
                col[(abs(u-.55)<.22)&(abs(t-.58)<.26)]=patch
            self.slab("chest",v,v*[.88,.86,1],col)
            _,idx,_=self.w.pop()
            wt=np.tile((.72*t**2).ravel(),2)
            self.w.extend([("chest",idx,1-wt),(("thigh",int(x.mean()>0)),idx,wt)])

    def head(self):
        first=len(self.v)
        self.profile("head",[(14,0,9,-27,0),(20,0,28,-50,21),(39,0,42,-63,31),
                    (69,0,47,-69,35),(95,2,45,-72,29),(122,3,37,-70,12),
                    (139,4,22,-66,-17),(143,3,13,-58,-30)],None,2.1)
        x,y,z=self.v[-1].T
        # A sunlit crown and a short healed scar at the right temple.
        shade=1+.035*np.sin(23*x+19*z)-.055*np.exp(-((z-1.68)/.025)**2)*(y<-.09)
        shade+=.089*(abs(z-1.766-.47*x)<.009)*(x<-.024)*(y<-.048)
        shade+=.13*np.clip((-y-.065)/.08,0,1)
        self.c[-1]=shade[:,None]*(.539,.471,.421)
        z-=(x>0)*x*.18*np.exp(-((z-1.68)/.063)**2)
        for s in (-1,1):
            self.rod("head",(s*.09,-.035,1.708),(s*.095,-.034,1.656),.018,(.4,.268,.212))
            self.rod("head",(s*.008,-.15,1.705),(s*.071,-.134,1.693-s*.011),.021,(.316,.23,.18))
            self.rod("head",(s*.017,-.152,1.681),(s*.061,-.139,1.676-s*.012),.008,(.065,.042,.028))
        self.rod("head",(.026,-.14,1.66),(.065,-.125,1.626),.026,(.395,.247,.194))
        self.rod("head",(0,-.146,1.69),(0,-.172,1.645),.021,(.466,.315,.257))
        self.rod("head",(-.033,-.149,1.612),(.033,-.149,1.603),.008,(.208,.117,.093))

        for part in self.v[first:]:
            part[:]*=(.922,.948,.93)
            part[:,2]+=.117

    def leg(self,i):
        s=2*i-1
        def part(name,points,col=None):
            self.profile((name,i),[(y,s*x,w,a,b) for y,x,w,a,b in points],col)
        part("thigh",[(384,46,45,-61,51),(455,52,60,-64,64),(537,65,56,-60,55),
                       (595,73,49,-59,49),(634,76,40,-47,39)],pants)
        part("shin",[(571,72,41,-52,45),(606,74,51,-61,50),(650,79,46,-51,53),
                     (692+16*i,84,48,-48,52)],pants)
        part("shin",[(657,80,35,-35,41),(708,85,34,-29,40),(783,96,20,-17,30),(820,98,23,-16,31)])
        part("foot",[(778,98,18,-16,26),(812,98,24,-36,32),(835,98,31,-78,34),(855,98,31,-83,31)])
        for k in range(5):
            x=s*(.165+.025*k)
            self.rod(("foot",i),(x,-.147,.032),(x,-.208+.009*k,.022),.019-k*.0015,(.441,.334,.272))
        self.mend(("shin",i) if i else ("thigh",i),s*(.193 if i else .138),-.136,.426 if i else .739)

    def arm(self,i):
        for bone,start,end,radii in [
                ("arm","sh","el",[(-.076,.032),(-.042,.082),(.015,.091),(.094,.077),
                                  (.145,.081),(.218,.058),(.266,.049)]),
                ("fore","el","wr",[(-.043,.041),(0,.056),(.066,.067),(.123,.058),(.204,.038),(.241,.034)])]:
            origin=rig.REST[start,i]
            axis=(rig.REST[end,i]-origin).normalized()
            cross=axis.cross(V((0,1,0))).normalized()
            deep=axis.cross(cross)
            t=np.linspace(radii[0][0],radii[-1][0],28)
            width=np.interp(t,*zip(*radii))*(1+(.32 if bone=="arm" else .16)*i)
            x,y=rig.superellipse(24,2.08)
            v=np.array([origin+axis*u+(cross*a+deep*b)*float(rad)
                        for u,rad in zip(t,width) for a,b in zip(x,y)])
            self.piece((bone,i),v,rig.grid_faces(len(t),24),hide(v)*(.957 if bone=="fore" else 1.018))

    def mend(self,bone,x,y,z):
        self.block(bone,(x,y,z),(.069,.022,.082),patch)
        for s in (-1,1):
            for k in (-1,0,1):
                self.rod(bone,(x+s*.032,y-.018,z+.042*k),(x+s*.055,y-.018,z+.042*k+.009),.005,(.56,.457,.324))


    def gear(self):
        self.mend("chest",.151,-.196,1.155)
        self.mend("chest",-.155,.163,1.217)
        for side in (-1,1):
            t,u=np.mgrid[0:1:28j,-1:1:9j]
            x=.196-.43*t+u*.033-(.161*np.sin(t*math.pi) if side==1 else 0)
            z=1.574-.563*t-u*.033
            y=side*((.213 if side==1 else .232)-.06*(x/.246)**2-.028*(1-t)**7+.014*np.sin(t*3))
            v=np.stack([x,y,z],-1)
            self.slab("chest",v,v-[0,.067*side,0],rubber)
        self.rod("chest",(.18,-.113,1.547),(.189,.114,1.548),.057,(.273,.2,.146),4)
        for k in range(4):
            x=.128-.044*k
            z=1.45-.054*k
            y=-.225-.011*k
            def shell(t):
                return (x+.046*t,y,z-.033*t)
            for a,b,col in [(-1,-.55,(.557,.451,.3)),(-.55,.31,(.285,.171,.124)),(.31,1,(.43,.255,.188))]:
                self.rod("chest",shell(a),shell(b),.022,col)
        self.roll=self.n


def shotgun():
    wood,steel,dark=(.119,.075,.049),(.111,.109,.103),(.009,.008,.007)
    yield "box",(0,-.152,.016),(.033,.157,.046),wood
    yield "box",(0,-.284,.009),(.037,.042,.059),wood
    for y in (-.305,-.282,-.221,-.195):
        yield "box",(0,y,.011),(.039,.006,.061 if y<-.24 else .054),(.071,.068,.06)
    yield "box",(0,.07,.039),(.046,.101,.049),steel
    yield "box",(0,.074,.088),(.034,.081,.008),(.067,.062,.058)
    yield "box",(0,.497,.012),(.026,.014,.055),steel
    yield "tube",(0,.34,-.035),(.026,.183),steel
    yield "tube",(0,.308,-.031),(.066,.141),(.074,.045,.029)
    for k in range(8):
        yield "tube",(0,.185+k*.035,-.031),(.07,.011),(.131,.082,.058)
    yield "tube",(0,.344,.069),(.032,.247),(.064,.062,.06)
    # Fingers and thumbs locked to the grip and sliding fore-end.
    for y,side,z in ((-.038,1,-.016),(.281,-1,-.032)):
        yield "box",(.045*side,y,z),(.027,.062,.054),(.162,.113,.081)
        yield "tube",(0,y,z-.043),(.037,.061),(.168,.118,.086)
        for j in range(4):
            yield "box",(-.071*side,y-.045+.03*j,z-.018),(.025,.014,.065),(.204,.148,.114)
        yield "tube",(.035*side,y+.018,z+.041),(.026,.05),(.174,.106,.064)
    # Separate staves around a recessed black bore.
    yield "tube",(0,.592,.069),(.031,.002),(.001,.001,.001)
    for a in np.arange(14)*math.tau/14:
        yield "tube",(.031*math.cos(a),.609,.069+.031*math.sin(a)),(.008,.021),steel



def pose(kind,t):
    p = soldier.pose(kind,t)
    if kind=="idle":
        p.update(gdir=V((.69,-.55,-.76)),gun=V((-.15,-.22,.26)))
    if kind=="run":
        p.update(gdir=V((.72,-.53,-.66)),lean=.22)
        for foot in p["feet"]: foot.y *= 1.19
    if kind=="aim":
        p.update(gdir=V((0,-1,.12*t)),lean=.145-.12*t)
    for i,foot in enumerate(p["feet"]):
        foot.x+=(2*i-1)*(.04 if kind=="run" else .082)
    return p


def sheet(kind):
    return os.path.join(OUT,"shotgunner_"+kind+".png")


def pack_frames():
    pack = Pack()
    for kind,(off,count) in TABLES.items():
        img = load(sheet(kind),blue=1.45)
        for d in range(16):
            for f in range(count):
                src = source(pack.L,kind,d,f)
                col,row = next((i,j) for i,b in enumerate(DIRECTIONS[kind]) for j in range(len(TIMES[kind]))
                               if source(pack.L,kind,2*b,j)==src)
                pack.add(kind,MOBD,off+4*d,DIRECTIONS[kind][col],f,img,col,row,(CW,CH),(AX,AY))
    pack.save("shotgunner")


def render_action(action):
    rig._B.clear()
    sc = reset()
    short_shadows()
    texture()
    rig._B.append(Raider())
    rig.gun_parts,rig.base_pose = shotgun,pose
    if action=="preview":
        rows = [("idle",0,[0,2,4,6]),("aim",0,[1,2,5,7]),("run",0,[2,3,6,7])]
    else:
        rows = [(action,t,DIRECTIONS[action]) for t in TIMES[action]]
    body = rig.body()
    skull = np.concatenate([idx for name,idx,w in body.w if name=="head"])
    rest_x = body.V[skull,0].copy()
    for j,(kind,t,dirs) in enumerate(rows):
        body.V[skull,0] = rest_x + (.065 if kind=="aim" else 0)
        for i,d in enumerate(dirs):
            rig.soldier(kind,t,math.pi-d*math.pi/4,ground(i*CW+AX,j*CH+AY+2),scale=METER*.798)
    mesh_object("sand",[(-20,-80,0),(80,-80,0),(80,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(rows[0][2])*CW,len(rows)*CH,4)
    render(sc,os.path.basename(sheet(action)),10 if action=="preview" else 28,transparent=True)

if __name__ == "__main__":
    if STEP=="preview":
        render_action(STEP)
    if STEP in ("preview","inspect"):
        img=load(sheet("preview"),blue=1.45)
        v=img[img[:,:,3]>242]
        print("blue",v[v[:,4]>128,2::-1].mean(0),"fraction",(v[:,4]>128).mean(),"tone",(v[:,2::-1]@[.299,.587,.114]).mean()/255)
        a=np.clip(img[:,:,2::-1]+(1-img[:,:,3:4]/255)*[191,161,119],0,255).astype(np.uint8)
        tiles=a.reshape(3,176,4,208,3)[:,22:150,:,40:168].reshape(3,128,512,3).reshape(384,512,3)
        K.png(sheet("small"),512,384,tiles.tobytes())
        K.png(sheet("inspect"),2048,1536,tiles.repeat(4,0).repeat(4,1).tobytes())
    elif STEP=="all":
        for action in TABLES:
            render_action(action)
        pack_frames()
    elif STEP=="pack":
        pack_frames()
    else:
        render_action(STEP)
