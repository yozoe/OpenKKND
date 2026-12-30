"""RPG Launcher. Run original and check in numpy Python, preview/idle/aim/run/east/pack in queued Blender."""
import os, sys
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import kknd_assets as K, struct
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
base=L.tab('MOBD')[59]
def frames(off):
    p=L.u(base+off)+4
    while p in L.ptr:
        yield L.u(p)
        p+=4

name='rpg_launcher'
design=K.R+'art/design/'+name+'/'
pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
def original(off,d,f):
    fr=list(frames(off+8*d))[f]
    x,y=struct.unpack_from('<ii',L.d,fr)
    im=L.u(fr+12)
    w,h,p,flags,_=L.sprite(im)
    return x,y,np.frombuffer(p,np.uint8).reshape(h,w),(K.raw_hash(L,im)[2],w,h,flags&1)
step=sys.argv[-1] if __name__=='__main__' else None
if __name__=='__main__' and step=='original':
    a=np.full((5*36,8*32,3),190,np.uint8)
    for i,(o,f) in enumerate([(1408,0),(1472,0),(1472,2),(1536,0),(1536,2)]):
        for d in range(8):
            x,y,p,_=original(o,d,f)
            h,w=p.shape
            u,v=d*32+16-x,i*36+27-y
            a[v:v+h,u:u+w][p>0]=pal[p[p>0]]
    K.png(design+'original.png',1536,1080,a.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

animations={'idle':(1408,[0]),'aim':(1472,[0,.48,1,.48,0]),'run':(1536,[i/6 for i in range(6)])}
for off,times in animations.values():
    assert all(len(list(frames(off+4*j)))==len(times) for j in range(16))

if __name__=='__main__' and step in ('check','compare'):
    import subprocess
    out=K.R+'art/prototype/out/'+name+'_'
    def readbmp(path):
        subprocess.run(['sips','-s','format','bmp',path,'--out',out+'temp.bmp'],check=True,stdout=subprocess.DEVNULL)
        b=open(out+'temp.bmp','rb').read()
        w,h,_,bits=struct.unpack_from('<iiHH',b,18)
        a=np.frombuffer(b,np.uint8,offset=struct.unpack_from('<I',b,10)[0]).reshape(abs(h),w,bits//8)
        return (a[::-1] if h>0 else a).copy()
    def save(path,a):
        K.png(out+'board.png',a.shape[1],len(a),a.tobytes())
        subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',out+'board.png','--out',path],check=True,stdout=subprocess.DEVNULL)
    def sand(h,w):
        return np.full((h,w,3),[209,176,131],np.uint8)
    def tile(px,height=130,width=132):
        b=sand(height,width)
        h,w=px.shape[:2]
        y,x=(height-h)//2,(width-w)//2
        dst=b[y:y+h,x:x+w]
        dst[:]=np.minimum(255,px[:,:,2::-1]+dst*(1-px[:,:,3:]/255))
        return b
    def packtiles(path,limit=None):
        data=open(path,'rb').read()
        for i in range(limit or struct.unpack_from('<I',data,12)[0]):
            w,h,start=struct.unpack_from('<iiI',data,44+i*36)
            px=np.frombuffer(data,np.uint8,w*h*4,start).reshape(h,w,4)
            if i<4:
                yield tile(px)
            else:
                yield tile(px,168,124)
    def compare(views,path):
        board=sand(1180,2064)
        board[:1024,:1008]=readbmp(design+'gameview.png')[:,:1008,2::-1]
        old=list(packtiles(out+'pass1.hds',4)) if os.path.exists(out+'pass1.hds') else []
        for j,view in enumerate(views):
            y,x=j//2*520,1008+j%2*528
            board[y:y+520,x:x+528]=view.repeat(4,0).repeat(4,1)
            x=j*500+140
            if old: board[1045:1175,x:x+132]=old[j]
            board[1045:1175,x+136:x+268]=view
        save(path,board)
    if step=='compare':
        a=readbmp(out+'preview.png')
        views=[]
        for i in range(4):
            q=a[45:175,30+256*i:162+256*i].copy()
            q[:,:,:3]=q[:,:,:3]*(q[:,:,3:]/255)
            views.append(tile(q))
        compare(views,out+'compare.jpg')
        sys.exit()
    tiles=list(packtiles(K.R+'bin/HD/'+name+'.hds'))
    compare(tiles[:4],design+'wasteland.jpg')
    for j in range(0,len(tiles),8):
        group=[np.pad(t,((19,19),(0,0),(0,0)),mode="edge")[:,4:-4] if len(t)==130 else t for t in tiles[j:j+8]]
        board=np.vstack([np.hstack(group[i:i+4]) for i in range(0,len(group),4)])
        K.png(out+'review%d.png'%j,board.shape[1]*4,len(board)*4,board.repeat(4,0).repeat(4,1).tobytes())

    data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,76)
    records={}
    coverage=[]
    for i in range(count):
        entry=struct.unpack_from('<4I4iI',data,20+i*36)
        dx,dy,w,h,start=entry[4:]
        rgba=np.frombuffer(data,np.uint8,w*h*4,start).reshape(h,w,4)
        mask=np.frombuffer(data,np.uint8,w*h,start+w*h*4).reshape(h,w)
        opaque=(rgba[:,:,3]>242)&(rgba[:,:,:3].max(-1)>25)
        coverage.append(np.mean(mask[opaque]>128))
        records[entry[:4]]=dx,dy,rgba
    print(count,'sprites, team coverage',min(coverage),np.mean(coverage),max(coverage))
    assert min(coverage)>.20
    # Show all eight headings including idle aliases, then the remaining
    # attack frames and both complete strides. Place both sprites by their origins.
    cells=[(1408,d,0) for d in range(8)]
    cells.extend((o,d,0) for o in (1472,1536) for d in range(8))
    cells.extend((1472,d,f) for d in (2,5) for f in range(1,5))
    cells.extend((1536,d,f) for d in (2,5) for f in range(6))
    heights=[138,138,160,160,144,144,129,149,144,144,144]
    canvas=np.empty((sum(heights),1520,3),np.uint8)
    for i,(o,d,f) in enumerate(cells):
        x,y,p,key=original(o,d,f)
        dx,dy,rgba=records[key]
        row,col=divmod(i,4)
        top=sum(heights[:row])
        cell=canvas[top:top+heights[row],col*380:col*380+380]
        cell[:]=(211,178,131) if (row+col)%2 else (220,188,142)
        p=p.repeat(4,0).repeat(4,1)
        u,v=84-x*4,{1408:99,1472:89 if row==6 else 111,1536:100}[o]-y*4
        cell[v:v+len(p),u:u+p.shape[1]][p>0]=pal[p[p>0]]
        u+=174+dx
        v+=dy
        h,w=rgba.shape[:2]
        yy,xx=np.nonzero(rgba[:,:,3]>24)
        assert v+min(yy)>=0 and v+max(yy)<len(cell) and u+min(xx)>=0 and u+max(xx)<380
        a,b=max(0,-u),max(0,-v)
        q=rgba[b:len(cell)-v,a:380-u]
        dst=cell[v+b:v+h,u+a:u+w]
        dst[:]=np.minimum(255,q[:,:,2::-1]+dst*(1-q[:,:,3:]/255))
    for o,times in animations.values():
        for d in range(16):
            for f in range(len(times)):
                assert original(o+4*(d%2),d//2,f)[3] in records
    path=K.R+'art/prototype/out/'+name+'_check.png'
    K.png(path,1520,sum(heights),canvas.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',design+'check.jpg'],check=True)
    if os.path.exists(out+'pass1.jpg'):
        save(out+'checks.jpg',np.hstack([readbmp(label)[:,:,2::-1] for label in [out+'pass1.jpg',design+'check.jpg']]))
    sys.exit()

from common import *
from rifleman import (V, Body, superellipse, grid_faces, loft, blur, smooth, normals,
                      frame, coloured_mesh, linear, cloth_material, PEL, base_pose, ik)
from hdpack import Pack, load

from soldier import Part
PPM=452.
FOOT=848
SIDE=722
def Z(row):
    return (FOOT-row)/PPM

def traced(rows,x0,x1,y0,y1,m,power):
    v,f=loft(rows,x0,x1,y0,y1,m,power)
    v[:,2]=np.repeat(Z(rows),m)
    return v,f

def cloth(x,y,base):
    rgb=art[np.asarray(y,int),np.asarray(x,int)]
    b=rgb[...,2]
    gain=np.where(b>rgb[...,0]*1.1,np.clip((b/.40)**1.6,.34,1.6),.76)
    return gain[...,None]*base

REST=dict(neck=V((0,.01,Z(128))))
for i,sg in enumerate((-1,1)):
    for joint,x,y,row in [('sh',100,5,194),('el',154,5,302),('wr',190,-6,400),
                          ('hip',49,0,440),('kn',72,-6,620),('an',84,0,795)]:
        REST[joint,i]=V((sg*x/PPM,y/PPM,Z(row)))
L_ARM,L_FORE,L_THIGH,L_SHIN=.29,.27,.405,.41

class Gunner(Body):
    def __init__(self):
        global art
        im=bpy.data.images.load(design+'turnaround.png')
        art=np.array(im.pixels[:],np.float32).reshape(1024,1536,4)[::-1,:,:3]
        super().__init__()
        # Body.add uses the original luminance to sculpt wrinkles. Repaint
        # only after it has finished building all vertex positions.
        offset=0
        for part,c in zip(('torso','head','leg','arm','leg','arm','cape'),self.c):
            paint=self.C[offset:offset+len(c)]
            offset+=len(c)
            if part=='head':
                paint[c[:,0]>.16]*=[.76,.68,.58]
            elif part=='arm':
                paint[c[:,0]>.20]*=[.71,.65,.56]
            else:
                paint[c[:,2]>c[:,0]*1.1]*=[.75,.777,.848]
                if part=='leg':
                    paint[(c[:,1]>.40)&(c[:,0]>c[:,2])] *= [.82,.75,.64]

    def section(self, profile, bones, side=0, power=2.4):
        r=np.arange(profile[0][0],profile[-1][0]+1,2)
        x,a,b=(np.interp(r, np.array(profile)[:,0],c) for c in np.array(profile).T[1:])
        v,f=traced(r,-x/PPM,x/PPM,(a-SIDE)/PPM,(b-SIDE)/PPM,72,power)
        x,y,z=v.T
        if side:
            row=np.clip(29+(1.797-z)*500,36,154).astype(int)
            col=art[row,(296+x*445).astype(int)]*.84
            col[(y>-.04)|(z>1.746)]=(.157,.126,.115)
        else:
            col=cloth(np.where(y<0,298+x*409,1238-x*409),np.clip(950-z*507,170,540),[.24,.38,.68])
            col[(z>.90)&(z<1.01)]=(.308,.232,.187)
        self.add(v,f,bones(z),color=col)

    def torso(self):
        def weights(z):
            k=smooth(.94,1.14,z)
            return [('pel',1-k),('chest',k)]
        self.section([(115,38,690,767),(129,45,680,770),(147,68,672,777),
                      (171,92,663,795),(220,94,645,798),(255,88,650,792),
                      (310,75,662,783),(328,72,663,780),(340,82,653,783),
                      (370,82,653,781),(385,78,655,775),(418,89,659,778),
                      (443,86,660,773),(465,62,680,759)],weights,power=2.7)

    def head(self):
        self.section([(35,21,690,741),(41,30,678,752),(55,33,674,761),
                      (72,34,672,760),(90,38,665,756),(97,37,665,754),
                      (108,31,671,752),(123,26,670,751),(131,20,679,749),
                      (140,24,696,748)],lambda z:[('head',1.)],1.)

    def gear(self):
        # A pleated mantle with six distinct tears across the back.
        n=96
        a=np.arange(n)*math.tau/n
        x,y=np.cos(a),np.sin(a)
        # Six asymmetric points on each half. Pull the right edge under the shield.
        drop=np.interp(np.arange(n),np.arange(0,97,4),
            [.15,.015,.212,.025,.115,.01,.185,.04,.144,.016,.09,.01,.02,
             .01,.074,.015,.165,.018,.095,.005,.174,.02,.114,.01,.15])
        rings=[]
        for t in np.linspace(0,1,26):
            fold=t*(.034*np.sin(11*a+1.4*t)+.014*np.cos(18*a))
            w=np.interp(t,[0,.32,.65,1],[.115,.302,.367,.391])
            depth=np.interp(t,[0,.32,.65,1],[.111,.182,.192,.208])
            right=np.maximum(0,-x)**5
            rings.append(np.stack([x*(w+fold-.109*right*t),y*(depth+fold),
                                   1.59-.224*t-1.1*drop*t**3+.078*right*t],1))
        v=np.concatenate(rings)
        x,y,z=v.T
        col=cloth(np.where(y<0,298+x*387,1238-x*387),np.minimum(355,148+(1.57-z)*428),[.214,.345,.654])
        ridge=np.sin(np.tile(a,26)*11+np.repeat(np.linspace(0,1.4,26),n))
        col*=((.71+.37*smooth(1.25,1.51,z))*(1+.19*ridge))[:,None]
        dust=(np.sin(x*45+y*25)+np.cos(z*78+x*33)>1.08)
        col[dust]=col[dust]*.71+np.array([.151,.14,.107])
        col[-2*n:]*=.52
        inside=v.copy()
        inside[:,:2]*=.90
        inside[:,2]-=.009
        f=grid_faces(52,n,False)
        f.extend((i,(i+1)%n,51*n+(i+1)%n,51*n+i) for i in range(n))
        self.cape=self.n
        self.add(np.vstack([v,inside.reshape(26,n,3)[::-1].reshape(-1,3)]),
                 [q[::-1] for q in f],[('chest',1.)],color=np.vstack([col,col.reshape(26,n,3)[::-1].reshape(-1,3)*.52]))


    def leg(s,i):
        sg=(-1,1)[i]
        rows=np.arange(397,849,2.)
        profile=[(397,47,45,-53,49),(466,52,52,-58,51),(529,64,57,-56,55),
                 (570,69,49,-52,46),(593,71,56,-56,52),(620,72,47,-55,40),
                 (638,74,52,-51,54),(655,76,41,-42,44),(705,78,39,-38,42),
                 (748,81,32,-34,38),(775,83,31,-30,34),(797,84,34,-39,36),
                 (810,86,39,-77,39),(822,87,42,-103,40),(841,87,44,-105,43),(848,87,43,-104,41)]
        cx,r,ya,yb=[np.interp(rows,np.array(profile)[:,0],q) for q in np.array(profile).T[1:]]
        r*=np.where(rows<660,1.10,1.)
        v,f=traced(rows,(sg*cx-r)/PPM,(sg*cx+r)/PPM,ya/PPM,yb/PPM,64,2.5)
        x,y,z=v.T
        u=(x-sg*np.repeat(cx,64)/PPM)*390
        row=428+(np.repeat(rows,64)-397)*1.16
        col=cloth(np.where(y<0,298+sg*74+u,1238-sg*74-u),np.minimum(674,row),[.263,.422,.732])
        du=u+(-11 if i else 16)
        dv=row-571-64*i+(.42 if i else -.29)*du
        patch=(abs(du)/(19+9*i)+abs(dv)/(32-10*i)<1.25+.16*np.sin(.28*u+.08*row))&(y<0)
        col[patch]=(.476,.438,.376) if i else (.445,.409,.36)
        col[z<.231]=(.449,.382,.318)
        col[z<.047]=(.207,.165,.138)
        hip = smooth(0.80, 0.95, z + 0.25 * np.clip(v[:, 1], 0, 1))
        shin = 1 - smooth(Z(620) - 0.05, Z(620) + 0.05, z)
        foot = 1 - smooth(Z(795) - 0.02, Z(795) + 0.07, z)
        s.add(v, f, [("pel", hip), (("thigh", i), (1 - hip) * (1 - shin)),
                     (("shin", i), shin * (1 - foot)), (("foot", i), shin * foot)],
              color=col)

    def arm(s, i):
        sg = (-1, 1)[i]
        a, b, c = REST["sh", i], REST["el", i], REST["wr", i]
        la, lb = (b - a).length, (c - b).length
        # Along the arm: distance, half width in the front view, half depth
        prof = [(-0.075, .012, .015), (-0.06, .045, .048), (-0.035, .066, .072), (0, .077, .084), (0.05, .079, .086),
                (0.11, .070, .078), (0.17, .064, .070), (0.22, .057, .060), (la, .055, .057), (la + .05, .059, .060),
                (la + .09, .053, .054), (la + .14, .042, .046), (la + lb - .01, .041, .045), (la + lb + .02, .040, .044)]
        ts = np.linspace(prof[0][0], prof[-1][0], 90)
        hw, hd = (np.interp(ts, [p[0] for p in prof], [p[k] for p in prof]) for k in (1, 2))
        hw, hd = blur(hw)*1.08, blur(hd)*1.06
        cx, cy = superellipse(48, 2.1)
        v = []
        for t, w, d in zip(ts, hw, hd):
            u1, u2 = (b - a).normalized(), (c - b).normalized()
            k = float(smooth(la - 0.05, la + 0.05, np.array(t)))
            p = a + u1 * t if t < la else b + u2 * (t - la)
            u = u1.lerp(u2, k).normalized()
            across = u.cross(V((0, 1, 0))).normalized()
            deep = across.cross(u).normalized()
            v += [p + across * (w * x) + deep * (d * y) for x, y in zip(cx, cy)]
        v = np.array(v)
        f = grid_faces(len(ts), 48)
        t = np.repeat(ts, 48)
        n = normals(v, f)
        if np.mean(np.einsum("ij,ij->i", n, v - v.reshape(len(ts), 48, 3).mean(1).repeat(48, 0))) < 0:
            f = [q[::-1] for q in f]
            n = -n
        col=art[np.clip((255+t*355).astype(int),268,402),
                (150-155*t+n[:,0]*14).astype(int)]
        good=(col[:,0]>col[:,2]*1.24)
        col=np.where(good[:,None],col*[.99,1.09,1.13],[.669,.512,.416])
        col[t>la+lb-.079]=(.19,.158,.143)
        up = smooth(-0.045, 0.03, t)
        fore = smooth(la - 0.045, la + 0.045, t)
        s.add(v, f, [("chest", 1 - up), (("arm", i), up * (1 - fore)), (("fore", i), fore)],
              color=col, relief=0.007)


X,Zaxis=V((1,0,0)),V((0,0,1))
class Model(Part):
    def __init__(self):
        super().__init__()
        self.col = []

    def paint(self, color):
        self.col.extend([color] * (len(self.v) - len(self.col)))

    def oval(self, p, r, color, rot=None):
        self.ball(p, r, rot)
        self.paint(color)

    def tube(self, a, b, profile, color):
        # Axial fraction, radius across, optional depth radius.
        axis = (b-a).normalized()
        u = axis.cross(X if abs(axis.x)<.9 else Zaxis).normalized()
        v = axis.cross(u)
        n, start = 16, len(self.v)
        for t, r, *depth in profile:
            for i in range(n):
                ang = i*math.tau/n
                self.v.append(a.lerp(b,t)+u*(r*math.cos(ang))+v*((depth or [r])[0]*math.sin(ang)))
        self.f.extend(tuple(start+j for j in face) for face in grid_faces(len(profile),n))
        self.paint(color)
    def rod(self,a,b,r,color):
        self.tube(a,b,[(0,.85*r),(.065,r),(.935,r),(1,.85*r)],color)

    def rings(self,rows,n,point,cap=True):
        start = len(self.v)
        for j in range(rows):
            for i in range(n):
                pos,col = point(j,i,math.tau*i/n)
                self.v.append(pos)
                self.col.append(col)
        self.f.extend(tuple(start+k for k in face) for face in grid_faces(rows,n,cap))

    def finish(self,name,W,metal=0):
        mat = cloth_material(name,.64 if metal else .86,metal)
        mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .15
        coloured_mesh(name,self.v,self.f,np.array(self.col),mat,W,name!="plate")


def kit(bones,W,seat):
    def anchor(key):
        m,a,b=bones[key]
        return lambda x,y,z:b+m@(V((x,y,z))-a)
    head,ch,hip=map(anchor,['head','chest','pel'])
    leather=(.112,.086,.067)
    edge=(.33,.28,.231)
    steel=(.238,.228,.222)
    blue=(.028,.076,.263)
    rust=(.281,.155,.089)
    m=Model()
    m.oval(head(0,.014,1.737),(.098,.117,.078),(.044,.034,.027))
    prev=None
    for a in np.linspace(0,math.pi,15):
        q=head(.107*math.cos(a),.008,1.661+.158*math.sin(a))
        if prev is not None:
            m.rod(prev,q,.021,(.115,.093,.073))
        prev=q
    for sg in (-1,1):
        m.oval(head(sg*.093,.005,1.659),(.043,.066,.073),(.044,.036,.029))
        m.oval(head(sg*.114,.005,1.66),(.033,.058,.058),steel)
        m.oval(head(sg*.145,.005,1.66),.016,edge)
    m.finish('ear defenders',W,.17)
    m=Model()
    for j in range(3):
        def hood(k,i,a):
            r= .046*math.cos(k*math.tau/10)
            z=1.575-.037*j+.046*math.sin(k*math.tau/10)-(.036+.038*j)*max(0,math.sin(a))**3
            return ch((.125+.025*j+r)*math.cos(a),.024+(.135+.018*j+r)*math.sin(a),z),np.array(blue)*(1.12+.51*math.sin(5*a+j)+.17*math.cos(11*a))
        m.rings(11,40,hood,False)
    m.finish('folds',W)
    m=Model()
    # Wrap a thick salvaged plate over the shoulder, with one crushed corner.
    def arc(j,i,a):
        t=j/12
        q=min(i,33-i)/16
        w=(q-.5)*.253
        rag=[0,.012,-.008,.034,-.009,.021,.014,-.018,.007,.023,.004,-.016,.019,.038,-.009,.014,0][int(q*16)]
        dent=math.exp(-((q-.34)**2+(t-.61)**2)*52)
        z=1.622-.126*t**2.8-4.3*w*w+1.55*rag*t**6-.032*dent
        x=-.152-.217*math.sin(1.39*t)+.026*dent+.011*math.cos(7*q)
        if i>16:
            x+=.027*t
            z-=.032
        c=np.array(blue)*(1.12-.64*dent+.12*math.cos(14*q+3*t))
        if i>16: c=steel
        elif j==12 or q in (0,1): c=edge if rag<.01 else rust
        elif t>.83+rag*3 or dent>.63 or (q<.2 and j<4): c=(.223,.092,.037)
        return seat(ch(x,w,z)),c
    m.rings(13,34,arc)
    for j,i in [(3,3),(9,13)]:
        m.oval(arc(j,i,0)[0],.019,(.043,.036,.028))
    m.finish('plate',W,.18)
    m=Model()
    for i,sg in enumerate((-1,1)):
        leg=anchor(('shin',i))
        at=lambda x,y,t:leg(sg*(.16+.027*t)+x,y,.504-.38*t)
        for k in range(5):
            t=.245+.105*k
            m.tube(at(0,0,t),at(.012*(-1)**k,.025*(-1)**k,t+.14),
                   [(0,.085),(.25,.099),(.91,.101),(1,.088)],
                   (np.array([.224,.175,.119])*(1-.10*(k%3))) if i else leather)
        if not i:
            def sign(j,k,a):
                t=.18+.62*j/10
                u=(min(k,19-k)-4.5)/4.5
                rad=.123 if k<10 else .086
                c=blue if k<10 else steel
                if 3.4<=j+1.4*u<=6.3: c=(.31,.24,.164)
                if j in (0,10) or abs(u)==1: c=rust
                return at(rad*math.sin(1.35*u),-rad*math.cos(1.35*u),t-.056*u),c
            m.rings(11,20,sign)
    for x in (-.113,.125):
        m.oval(hip(x,-.135,.913),(.088,.065,.082),(.268,.214,.168))
        m.rod(hip(x,-.191,.927),hip(x,-.19,.885),.022,edge)
    for i,sg in enumerate((-1,1)):
        boot=anchor(('foot',i))
        for j in range(3):
            m.rod(boot(sg*.185-.044,-.082,.154-.027*j),
                  boot(sg*.185+.044,-.085,.142-.027*j),.011,(.224,.161,.106))
    m.finish('bindings',W)
    m=Model()
    rack=lambda x,y,z:hip(-.223+x-.13*z,.107+y+.19*z,.784+z)
    m.tube(rack(0,0,0),rack(0,0,.274),[(0,.082),(.06,.10),(.91,.10),(.93,.111),(1,.111)],(.313,.302,.266))
    for z in (.105,.146):
        m.rod(rack(0,0,z),rack(0,0,z+.03),.112,leather)
    for sg,col in [(-1,(.235,.222,.098)),(1,(.36,.097,.052))]:
        def tail(x,y,z):
            return rack(.053*sg+x+sg*(z-.27)*.112,y+.19*sg*(z-.27),z)
        h=.562+.041*sg
        m.tube(tail(0,0,.245),tail(0,0,h),[(0,.043),(.82,.045),(.96,.041),(1,.032)],col)
        for sign in (-1,1):
            m.rod(tail(0,0,h-.111),tail(.041*sign,.051*sign,h-.006),.019,(.063,.052,.042))
    m.finish('rocket rack',W,.12)


def soldier(B,kind,t,heading,at):
    P=base_pose(kind,t)
    if kind=='aim':
        P.update(yaw=-.54,lean=.12-.12*t)
        P['feet']=[V((-.16,.32,.09)),V((.16,-.29,.09))]
    pel = P["pel"] + V((0, 0, -0.045 if kind == "idle" else -0.035))
    yaw = Matrix.Rotation(P["yaw"], 3, "Z")
    C = yaw @ Matrix.Rotation(P["lean"], 3, "X")
    hipR = Matrix.Rotation(P["yaw"] * 0.35, 3, "Z") if kind == "aim" else Matrix.Rotation(-P["yaw"] * 0.4, 3, "Z")
    ch = lambda q: pel + C @ (q - PEL)
    neck = ch(REST["neck"])
    H = Matrix.Rotation(P["yaw"] * 0.15, 3, "Z") @ Matrix.Rotation(P["lean"] * 0.3, 3, "X")
    if kind == "aim":
        H = Matrix.Rotation(-0.05, 3, "Z") @ Matrix.Rotation(0.16, 3, "Y") @ Matrix.Rotation(0.12, 3, "X")
        neck = neck + V((0.01, -0.045, -0.02))
    bones = dict(pel=(hipR, PEL, pel), chest=(C, PEL, pel), head=(H, REST["neck"], neck))
    if kind=='aim':
        d=V((0,-math.cos(.66*t),math.sin(.66*t)))
        center=ch(REST['sh',0])+V((.01,-.16+.055*t,.147+.015*t))
        side=V((-1,0,0))
        up=side.cross(d)
        hands=[center+d*.095-up*.16,center+d*.30-up*.09-side*.045]
    else:
        center=ch(V((0,.229,1.21)))
        # Follow the original mirrored side views so the tube clears the silhouette.
        sling=.42 if abs(heading-math.pi/2)<.001 else -.42
        d=C @ V((sling,0,.91)).normalized()
        up=C @ V((0,-1,0))
        side=d.cross(up)
        sw=math.cos(2*math.pi*t)
        hands=[]
        for s in (-1,1):
            if kind=='idle':
                hands.append(ch(V((s*.23,-.19,1.01))))
            else:
                hands.append(pel+V((s*.28,-.17-.34*s*sw,.205+.16*s*sw)))
    G=Matrix((side,d,up)).transposed()
    at_g=lambda v:center+G@V(v)
    extra = []
    for i, s in enumerate((-1, 1)):
        sh = ch(REST["sh", i])
        pole = C @ V((s * 0.75, 0.25, -0.65))
        el, wr = ik(sh, hands[i] - (hands[i] - sh).normalized() * 0.045, L_ARM, L_FORE, pole)
        for name, a, b, a2, b2 in (("arm", "sh", "el", sh, el), ("fore", "el", "wr", el, wr)):
            r0, r1 = REST[a, i], REST[b, i]
            k = (b2 - a2).length / (r1 - r0).length
            F0, F1 = frame(r1 - r0, V((s * 0.25, 1, 0))), frame(b2 - a2, el - (sh + wr) / 2 + pole * 0.02)
            bones[name, i] = (F1 @ Matrix.Diagonal((1, k, 1)) @ F0.transposed(), r0, a2)
        hands[i] = wr + (hands[i]-wr).normalized()*.045
        fwd = (hands[i] - wr).normalized()
        extra.append((wr.lerp(hands[i], 0.75), G @ Matrix.Diagonal((0.046, 0.050, 0.046)), (.038,.029,.025)))
        extra.append((wr.lerp(hands[i], 0.25), frame(fwd, pole) @ Matrix.Diagonal((0.041, 0.055, 0.041)), (.038,.029,.025)))
        extra.append((hands[i] + G @ V((s * 0.012, 0.018, 0.012)), G @ Matrix.Diagonal((0.044, 0.036, 0.026)), (.038,.029,.025)))
        # legs
        hip = pel + hipR @ (REST["hip", i] - PEL)
        kn, an = ik(hip, P["feet"][i] + V((0, 0, 0.028)), L_THIGH, L_SHIN, V((s * (0.12), -1, 0.1)))
        fw = V((0, -1, 0))
        knee = (kn - (hip + an) / 2) + V((s * 0.02, -0.06, 0))
        for name, a, b, a2, b2 in (("thigh", "hip", "kn", hip, kn), ("shin", "kn", "an", kn, an)):
            r0, r1 = REST[a, i], REST[b, i]
            k = (b2 - a2).length / (r1 - r0).length
            bones[name, i] = (frame(b2 - a2, knee) @ Matrix.Diagonal((1, k, 1)) @ frame(r1 - r0, fw).transposed(), r0, a2)
        bones["foot", i] = (Matrix.Rotation(-P["pitch"][i], 3, "X") @ Matrix.Rotation(s * 0.10, 3, "Z"), REST["an", i], an)

    out = np.zeros_like(B.V)
    for name, idx, w in B.w:
        R, a, b = bones[name]
        out[idx] += ((B.V[idx] - np.array(a)) @ np.array(R).T + np.array(b)) * w[:, None]
    W = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(METER, 4)
    if kind=='aim':
        cape=out[B.cape:]
        delta=cape-np.array(center)
        gap=.083-np.maximum(0,np.abs(delta[:,0])-.038)*.95
        cape[:,2]-=np.where(gap>0,np.maximum(0,delta@np.array(up)+gap)/up.z,0)
    mat=cloth_material("drawn",.86)
    nt=mat.node_tree
    if not nt.nodes.get("Bump"):
        bump=nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value=.045
        bump.inputs["Strength"].default_value=.62
        nt.links.new(nt.nodes["Attribute"].outputs["Fac"],bump.inputs["Height"])
        nt.links.new(bump.outputs[0],nt.nodes["Principled BSDF"].inputs["Normal"])
        nt.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value=.24
    coloured_mesh("body",out,B.f,linear(B.C),mat,W)

    def seat(point):
        # Keep the raised pipe above the rear lip of the hinged shoulder guard.
        if kind=='aim':
            dist=abs(point.x-center.x)
            gap=.084-max(0.,dist-.036)*.95
            if gap>0:
                point.z-=max(0.,(point-center).dot(up)+gap)/up.z
        return point
    kit(bones,W,seat)
    # hands
    from soldier import _unit
    vs, fs = _unit()
    vs = np.array(vs)
    v, f, c = [], [], []
    for p, R, col in extra:
        f += [tuple(i + len(vs) * len(v) for i in q) for q in fs]
        v.append(vs @ np.array(R).T + np.array(p))
        c.append(np.tile(col, (len(vs), 1)))
    coloured_mesh("hands", np.concatenate(v), f, np.concatenate(c), cloth_material("hands", 0.6), W)

    # weapon
    v, f, c = [], [], []
    def put(vv, ff, col):
        k = len(v)
        v.extend(at_g(q) for q in vv)
        f.extend(tuple(k + i for i in q) for q in ff)
        c.extend([col] * len(vv))
    # Turn the profile of the flared exhaust, sleeves and recessed bore.
    steel=(.128,.132,.122)
    rim=(.356,.334,.291)
    iron=(.098,.091,.082)
    black=(.009,.007,.006)
    def sleeve(a,b,r,s,col,steps=1):
        n=32
        points=[]
        colors=[]
        for k in range(steps+1):
            t=k/steps
            rad=r+(s-r)*t
            y=a+(b-a)*t
            for i in range(n):
                q=i*math.tau/n
                x,z=math.cos(q),math.sin(q)
                flare=max(0,(-y-.46)/.146)
                dent=1-flare*(.23*max(0,math.cos(q*3+.5))**6+.08*math.sin(5*q))
                lip=flare**4*(.023*math.cos(5*q)+.011*math.sin(11*q))
                points.append((x*rad*dent,y+lip,z*rad*dent))
                stain=math.sin(34*y+2*q)+math.cos(57*y-3*q)+.48*math.sin(89*y+6*q)
                shade=col
                if col!=black and stain>1.24-.57*flare:
                    shade=(.273,.115,.054)
                colors.append(shade)
        put(points,[q[::-1] for q in grid_faces(steps+1,n,False)],col)
        c[-len(points):]=colors
    sleeve(-.59,-.46,.123,.058,iron,9)
    sleeve(-.46,.59,.058,.058,steel,52)
    # Three broad welds and the two lips.
    for y,r in [(-.59,.136),(-.442,.074),(-.072,.072),(.397,.071),(.59,.071)]:
        core=.123 if y==-.59 else .058
        sleeve(y-.016,y+.016,r,r,rim)
        sleeve(y-.016,y-.016,core,r,iron)
        sleeve(y+.016,y+.016,r,core,iron)
    for i in range(5):
        y=.195+i*.027
        sleeve(y,y+.013,.058,.07,(.348,.283,.198))
        sleeve(y+.013,y+.027,.07,.058,(.217,.158,.103))
    for y,rad,depth in [(-.606,.123,.14),(.606,.058,-.14)]:
        sleeve(y,y+depth,rad*.84,.045,black,6)
        sleeve(y+depth,y+depth,.045,0,black)
        sleeve(y,y,rad*.84,rad,rim)
    def block(p,h,col):
        put([V(p)+V((x*h[0],y*h[1],z*h[2])) for x in (-1,1) for y in (-1,1) for z in (-1,1)],
            ((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)),col)
    block((0,.07,-.059),(.036,.084,.023),iron)
    block((0,.095,-.101),(.03,.032,.039),(.068,.033,.018))
    if kind!='aim':
        block((-.052,0,.012),(.013,.30,.019),(.056,.035,.024))
        block((-.074,.046,.012),(.012,.039,.036),rim)
    block((0,.395,.08),(.014,.019,.032),iron)
    coloured_mesh('launcher',v,f,np.array(c),cloth_material('steel',.82,.25),W,False)

CW,CH,AX,AY=64,60,24,36
def sheet(kind):
    return os.path.join(OUT,name+'_'+kind+'.png')

def draw(step):
    sc=reset()
    short_shadows()
    B=Gunner()
    preview=step=='preview'
    if step.startswith('run'):
        first=0 if step=='run1' else 3
        rows=[('run',t) for t in animations['run'][1][first:first+3]]
    elif preview:
        rows=[('idle',0),('aim',0),('run',0)]
    elif step=='east':
        rows=[('idle',0)]+[('run',t) for t in animations['run'][1]]
    else:
        rows=[(step,t) for t in dict.fromkeys(animations[step][1])]
    dirs=[0,2,4,6] if preview else range(8)
    if step=='east':
        dirs=[2]
    for i,(kind,t) in enumerate(rows):
        for j,d in enumerate(dirs):
            soldier(B,kind,t,math.pi-d*math.pi/4,ground(j*CW+AX,i*CH+AY))
    W,H=len(dirs)*CW*PX,len(rows)*CH*PX/SE
    mesh_object('g',[(-20,-H-20,0),(W+20,-H-20,0),(W+20,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*CW,len(rows)*CH,4)
    render(sc,os.path.basename(sheet(step)),6 if preview else 16,transparent=True)
    if preview:
        a=load(sheet(step),vivid=1.06,contrast=1.08,blue=.91)
        rgb=a[...,2::-1].astype(float)
        opaque=(a[...,3]>242)&(rgb.max(-1)>25)
        mask=a[...,4]>128
        print('preview',rgb[opaque].mean(0)@[.299,.587,.114]/255,mask[opaque].mean(),rgb[opaque&mask].mean(0))


if __name__=='__main__' and step in ('pack','all'):
    if step=='all':
        for batch in ('idle','aim','run1','run2','east'):
            draw(batch)
    if not all(os.path.exists(sheet(q)) for q in ['run1','run2']):
        sys.exit('Render both run batches before packing')
    pack=Pack()
    east=load(sheet("east"),vivid=1.06,contrast=1.08,blue=.91)
    for kind,(off,times) in animations.items():
        parts=[sheet('run1'),sheet('run2')] if kind=='run' else [sheet(kind)]
        pixels=np.vstack([load(q,vivid=1.06,contrast=1.08,blue=.91) for q in parts])
        if kind!='aim':
            row=0 if kind=='idle' else CH*4
            pixels[:,8*CW:12*CW]=east[row:row+len(pixels)]
        # Idle diagonals alias N/S. Choose the cardinal views before aliases.
        for j in [0,4,8,12,2,6,10,14]+list(range(1,16,2)):
            d=j//2
            for f in range(len(times)):
                pack.add(kind,59,off+4*j,d,f,pixels,d,times.index(times[f]),(CW,CH),(AX,AY))
    assert len(pack.found)==76
    pack.save(name)
elif __name__=='__main__':
    for batch in (['run1','run2'] if step=='run' else [step]):
        draw(batch)
