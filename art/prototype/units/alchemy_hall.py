"""Evolved alchemy hall. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'alchemy_hall'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[0]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# UnitStat offsets 416 (construction slots 0..2), 480 (placement),
# 352 (idle), 288 (damage). DockPoint uses 224, same origin.
# All except construction use slot 8. Values index the model states:
# 0..2 building, 3 complete, 4 damaged, 5 ghost, 6..9 smoke and bubbles.
TABLES={384:[3],320:[4],512:[5],416:[0],420:[1],424:[2],256:[6,7,8,9]}
entries=[(t,f,k) for t,ks in TABLES.items() for f,k in enumerate(ks)]
if STEP=='reference':
    a=np.full((2*780,5*600,3),167,np.uint8)
    digits=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717']
    for i,(t,f,k) in enumerate(entries):
        ox,oy,p,im=frame(t,f)
        print(t,f,ox,oy,p.shape)
        x=i%5*600+12
        y=i//5*780+42
        p=p.repeat(6,0).repeat(6,1)
        b=a[y:y+len(p),x:x+p.shape[1]]
        b[p>0]=PAL[p[p>0]]
        for j,c in enumerate(str(t)+' / '+str(f)):
            for r,v in enumerate(digits[int(c)] if c.isdigit() else '11244' if c=='/' else ''):
                for h in range(3):
                    if int(v)&(4>>h):
                        a[y-36+r*5:y-31+r*5,x+j*22+h*5:x+j*22+h*5+5]=24
    K.png(DESIGN+'original.png',3000,1560,a.tobytes())
    sys.exit()

import subprocess
W,H,X,Y=128,160,56,98
prefix=K.R+'art/prototype/out/'+NAME+'_'
def readpic(path):
    import ctypes as c
    cg=c.CDLL('/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics')
    io=c.CDLL('/System/Library/Frameworks/ImageIO.framework/ImageIO')
    cf=c.CDLL('/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation')
    def call(fn,*args):
        fn.restype=c.c_void_p
        return c.c_void_p(fn(*args))
    data=open(path,'rb').read()
    src=call(io.CGImageSourceCreateWithData,call(cf.CFDataCreate,None,data,len(data)),None)
    im=call(io.CGImageSourceCreateImageAtIndex,src,0,None)
    w,h=cg.CGImageGetWidth(im),cg.CGImageGetHeight(im)
    a=np.zeros((h,w,4),np.uint8)
    ctx=call(cg.CGBitmapContextCreate,c.c_void_p(a.ctypes.data),w,h,8,w*4,call(cg.CGColorSpaceCreateDeviceRGB),1)
    class Rect(c.Structure):_fields_=[(s,c.c_double) for s in "xywh"]
    cg.CGContextDrawImage(ctx,Rect(0,0,w,h),im)
    for o in (ctx,im,src):cf.CFRelease(o)
    return a
def jpg(name,img):
    fn=prefix+name+'.png'
    K.png(fn,img.shape[1],len(img),img.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',fn,'--out',DESIGN+name+'.jpg'],check=True,stdout=subprocess.DEVNULL)
def sample(a,h,w):
    return a[(np.arange(h)*len(a)//h)[:,None],np.arange(w)*a.shape[1]//w]
def raw(file,i):
    data=open(file,'rb').read()
    x,y,w,h,o=struct.unpack_from('<4iI',data,36+36*i)
    return x,y,np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)[...,[2,1,0,3]]
def over(bg,a):
    return np.clip(a[...,:3]+bg*(1-a[...,3:]/255),0,255)
def compare(step):
    a=readpic(prefix+step.rstrip('4')+('4.png' if step=='proof4' else '3.png'))
    b=np.full((640,512,3),155,np.uint8)
    x,y,q,_=frame(384,0)
    r=q.repeat(4,0).repeat(4,1)
    d=b[4*(Y-y):4*(Y-y)+len(r),4*(X-x):4*(X-x)+r.shape[1]]
    d[r>0]=PAL[r[r>0]]
    sand=np.array([184,143,96])
    def crop(t):return t[132:572,44:444]
    if step=='outline':
        jpg(step,np.hstack([crop(b),crop((b+over(b,a))*.5),crop(over(sand,a))]))
    goal=sample(readpic(DESIGN+'goal.png')[:,:600,:3],440,400)
    row=np.hstack([goal,crop(b),crop(over(sand,a))])
    peers=np.full((300,1200,3),sand,np.uint8)
    for j,name in enumerate([NAME,'clanhall_wagon','mute_mobile_derrick','mute_drillrig','war_mastodon','berserker']):
        im=a if not j else raw(K.R+'bin/HD/'+name+'.hds',0)[2]
        im=over(sand,im)
        h,w=im.shape[:2]
        im=im[max(0,h//2-300):h//2+300,max(0,w//2-200):w//2+200]
        h,w=np.array(im.shape[:2])//2
        x=200*j+100-w//2
        peers[150-h//2:150-h//2+h,x:x+w]=sample(im,h,w)
    jpg('compare-'+step,np.vstack([row,peers]))
if STEP.startswith('compare-'):
    compare(STEP[8:])
    sys.exit()

def check():
    data=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    magic,ver,scale,n,team=struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale,n)==(b'KHDS',1,4,10)
    records={}
    for i in range(n):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+36*i)
        records[v,w,h,m]=x,y,np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4),np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
    def blank():return np.full((H*4,W*4,3),(209,169,113),np.uint8)
    tiles={}
    def paint(img,k,red=False):
        x,y,c,mask=tiles[k]
        dst=img[y:y+len(c),x:x+c.shape[1]]
        rgb=c[...,2::-1].astype(int)
        a=c[...,3:].astype(int)
        if red:
            light=rgb@[2,3,1]
            target=np.minimum(a,light[...,None]*PAL[26].astype(int)//int(PAL[10]@[2,3,1]))
            rgb+=np.trunc((target-rgb)*mask[...,None]/255).astype(int)
        dst[:]=np.clip(np.rint(rgb+dst*(1-a/255)),0,255)
    def bounds(a,x,y,s):
        j,i=np.where(a)
        return (np.array([i.min(),j.min(),i.max()+1,j.max()+1])+[x,y,x,y])/s
    out=np.full((1560,1584,3),(209,169,113),np.uint8)
    for t,f,k in entries:
        ox,oy,a,im=frame(t,f)
        w,h,v=K.raw_hash(L,im)
        x,y,c,mask=records.pop((v,w,h,L.u(im+4)&1))
        x-=4*ox
        y-=4*oy
        tiles[k]=x+X*4,y+Y*4,c,mask
        old=blank()
        new=blank()
        q=a.repeat(4,0).repeat(4,1)
        dst=old[4*(Y-oy):4*(Y-oy+h),4*(X-ox):4*(X-ox+w)]
        dst[q>0]=PAL[q[q>0]]
        paint(new,k)
        if k in (3,4):
            u,b,a,_=frame(512,0)
            ox,oy=u,b
        ob=bounds(a>0,-ox,-oy,1)
        hb=bounds(c[...,3]>(75 if k>=5 else 235),x,y,4)
        print('bbox',t,f,ob,hb,'delta',hb-ob,'CHECK' if max(abs(hb-ob))>2 else '')
        if k<3:
            for line in open(K.R+'bin/HD/'+NAME+'.fx'):
                kind,u,b,stage=line.split()
                if int(stage)!=k:continue
                i,j=4*(X+int(u)),4*(Y+int(b))
                color=(255,65,12) if kind=='fire' else (0,255,225)
                new[j-2:j+2,i-10:i+11]=new[j-10:j+11,i-2:i+2]=color
        if k<6:
            i=(k%3)*528
            j=(k//3)*264
            pair=np.hstack([old,new]).reshape(H*2,2,W*4,2,3).mean((1,3))
            out[j:j+264,i:i+512]=pair[56:320]
        else:
            i=(k-6)*390
            out[534:950,i:i+384]=np.hstack([a[28:444,240:432] for a in (old,new)])
    assert not records
    for j,(k,f,red) in enumerate([(3,6,False),(3,8,True),(4,9,False)]):
        a=blank()
        paint(a,k,red)
        paint(a,f,red)
        out[952:,528*j:528*j+512]=a[32:640]
    K.png(prefix+'check.png',1584,1560,out.tobytes())
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',prefix+'check.png','--out',DESIGN+'check.jpg'],check=True)

    composed=[]
    for k in (3,4):
        group=[]
        for f in range(6,10):
            a=blank()
            paint(a,k)
            paint(a,f)
            group.append(a[24:640,40:440])
        composed.append(np.hstack(group))
    jpg('states',np.vstack([out[:952],*[sample(row,610,1584) for row in composed]]))
    # Inspect details at four times the in-game display size.
    jpg('detail',np.hstack([row[:,:400] for row in composed]).repeat(2,0).repeat(2,1))
    old=prefix+'pass2.hds'
    if os.path.exists(old):
        previous=open(old,'rb').read()
        assert len(data)<=1.3*len(previous)
        assert previous[:20]==data[:20]
        for i in range(n):
            pos=20+36*i
            assert previous[pos:pos+16]==data[pos:pos+16]
            print('changed',entries[i],raw(old,i)[2].tobytes()!=raw(K.R+'bin/HD/'+NAME+'.hds',i)[2].tobytes())
        g=sample(readpic(DESIGN+'goal.png')[:,:600,:3],616,520)
        top=np.hstack([g,composed[0][:,:400],composed[1][:,:400]])
        bot=[]
        for name,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),('surv_20',1900,1500)]:
            bg=readpic(K.R+'art/design/maps/'+name+'/map.jpg')[y:y+310,x:x+330,:3].copy()
            pair=[]
            for path in (old,K.R+'bin/HD/'+NAME+'.hds'):
                canvas=bg.repeat(2,0).repeat(2,1)
                for i in (0,6):
                    dx,dy,im=raw(path,i)
                    ox,oy,*_=frame(*entries[i][:2])
                    j,l=318+dx-ox*4,364+dy-oy*4
                    part=canvas[l:l+len(im),j:j+im.shape[1]]
                    part[:]=over(part,im)
                pair.append(canvas.reshape(310,2,330,2,3).mean((1,3)))
            bot.append(np.vstack(pair))
        jpg('wasteland',np.vstack([top,np.hstack(bot)]))

if STEP=='check':
    check()
    sys.exit()

from common import *
from hdpack import Pack,load
from math import pi,sin,cos,sqrt
import random
W,H,X,Y=128,160,56,98
prefix=OUT+'/'+NAME+'_'
fx=[]
def project(p):
    return p.x/PX-X,-(p.y*SE+p.z*CE)/PX-Y

def build(k):
    # Coordinates are footprint projections and vertical rise in screen pixels.
    def P(x,y,z):
        return ground(X+x,Y+y,z=0)+Vector((0,0,z*PX/CE))
    def mark(kind,p):
        x,y=project(P(*p))
        fx.append((kind,round(x),round(y),k))
    rng=random.Random(34)
    def mat(n,c,m=0,v=.48,s=11):
        return material(n,c,.63,m,v,s,.24)
    stones=[mat('basalt'+str(i),(v,v*.92,v*.91)) for i,v in enumerate([.085,.103,.12,.15,.134])]
    def stone():return rng.choice(stones)
    dark=mat('soot',(.021,.016,.015))
    grey=mat('mortar',(.066,.061,.06))
    dust=mat('dust',(.146,.094,.058))
    wood=material("split ash",(.12,.075,.041),.87,0,.53,3,.26)
    doors=[mat('plank'+str(i),(.15*i,.048*i,.022*i),0,.54,5) for i in (.76,1,.87)]
    def hide_mat(n,c):
        m=material(n,c,.98,0,.33,4,.19)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.03
        return m
    leather=[hide_mat('panel'+str(i),(.043*i,.109*i,.409*i)) for i in (.68,.97,.84,1.13)]
    faded=hide_mat('patch',(.084,.146,.27))
    rope=material('hemp',(.44,.295,.17),.88,0,.52,10,.26)
    bone=material('bone',(.41,.32,.21),.8,0,.35)
    iron=mat('forged',(.101,.093,.083),.48)
    copper=material('copper',(.178,.071,.03),.32,.8,.48,4,.32)
    patina=material('verdigris',(.059,.093,.067),.8,.38,.42)
    burnt=material('oxidised copper',(.078,.036,.019),.57,.62,.53)
    for m in (patina,burnt):m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.25
    rim=material('rim',(.394,.169,.070),.43,.67,.56,6,.28)
    blue=mat('hide',(.005,.055,.24),.09,.46)
    lime=mat('potion',(.016,.125,.001),.05,.26)
    bs=lime.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Emission Color'].default_value=(.003,.145,.001,1)
    bs.inputs['Emission Strength'].default_value=.85
    def loft(a,b,m,bev=.14,smooth=False):
        n=len(a)
        faces=[list(reversed(range(n))),list(range(n,2*n))]+[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
        if (a[1]-a[0]).cross(a[2]-a[0]).dot(b[0]-a[0])<0: faces=[tuple(reversed(f)) for f in faces]
        ob=mesh_object(m.name,a+b,faces,m,smooth)
        if bev:
            mod=ob.modifiers.new('worn edges','BEVEL')
            mod.width=bev*PX
            mod.segments=2
            mod.harden_normals=True
        return ob
    def bar(a,b,r,m,t=None,n=10):
        a,b=P(*a),P(*b)
        d=(b-a).normalized()
        u=d.orthogonal().normalized()*PX
        v=d.cross(u)
        dirs=[u*cos(i*2*pi/n)+v*sin(i*2*pi/n) for i in range(n)]
        loft([a+r*h for h in dirs],[b+(r if t is None else t)*h for h in dirs],m,min(.08,r*.18))
    def block(x,y,z,w,d,h,m,b=.19):
        def level(t):return [P(x+i*w/2,y+j*d/2,t) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        loft(level(z),level(z+h),m,b)
    def ball(x,y,z,r,m):
        center=P(x,y,z)
        verts=[center+Vector((cos(a)*sin(b),sin(a)*sin(b),cos(b)))*r*PX
               for b in np.linspace(.02,pi-.02,8) for a in np.arange(12)*pi/6]
        faces=[(j+i,j+12+i,j+12+(i+1)%12,j+(i+1)%12)
               for j in range(0,84,12) for i in range(12)]
        mesh_object(m.name,verts,faces+[(tuple(range(12))),tuple(range(95,83,-1))],m)
    if k>=6:
        f=k-6
        # A few short-lived bubbles, moving on a four-frame loop.
        for i in range(4):
            t=(i*.31+f/4)%1
            ball(18.5+2.26*i+.32*sin(t*5),24.7+sin(2.4*i),21.1+4.75*t,1.04-.56*t,lime)
        return
    done=k>=3
    broken=k==4
    clay=material('earth',(.164,.113,.073),.93,0,.24,7,.14)
    for m in [clay,wood,copper,iron,*leather]:
        nt=m.node_tree
        noise=next(node for node in nt.nodes if node.type=='TEX_NOISE')
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Object'],noise.inputs['Vector'])
        noise.inputs['Scale'].default_value=3.7 if m==clay else 4.8
        bs=nt.nodes['Principled BSDF']
        if m==clay:
            bs.inputs['Specular IOR Level'].default_value=.08
        if m in leather:
            geo=nt.nodes.new('ShaderNodeNewGeometry')
            sep=nt.nodes.new('ShaderNodeSeparateXYZ')
            nt.links.new(geo.outputs['Position'],sep.inputs[0])
            ramp=nt.nodes.new('ShaderNodeMapRange')
            nt.links.new(sep.outputs['Z'],ramp.inputs[0])
            for i,val in enumerate((2.5,5.9,.26,1.0),1):ramp.inputs[i].default_value=val
            mx=nt.nodes.new('ShaderNodeVectorMath')
            mx.operation='SCALE'
            nt.links.new(bs.inputs[0].links[0].from_socket,mx.inputs[0])
            nt.links.new(ramp.outputs[0],mx.inputs['Scale'])
            nt.links.new(mx.outputs[0],bs.inputs[0])
    # Low-frequency water marks in world space, rising unevenly from the foot.
    nt=clay.node_tree
    link=nt.links.new
    pos=nt.nodes.new('ShaderNodeNewGeometry').outputs['Position']
    height=nt.nodes.new('ShaderNodeSeparateXYZ')
    link(pos,height.inputs[0])
    stain=nt.nodes.new('ShaderNodeTexNoise')
    stain.inputs['Scale'].default_value=1.28
    stain.inputs['Detail'].default_value=3
    link(pos,stain.inputs[0])
    def math_node(op,a,b):
        node=nt.nodes.new('ShaderNodeMath')
        node.operation=op
        link(a,node.inputs[0])
        if isinstance(b,float):node.inputs[1].default_value=b
        else:link(b,node.inputs[1])
        return node.outputs[0]
    def limit(a):return math_node('MINIMUM',math_node('MAXIMUM',a,0.),1.)
    damp=limit(math_node('SUBTRACT',math_node('MULTIPLY',stain.outputs[0],3.1),height.outputs['Z']))
    soot=limit(math_node('SUBTRACT',math_node('MULTIPLY',stain.outputs[0],5.4),2.73))
    scale=nt.nodes.new('ShaderNodeVectorMath')
    scale.operation='SCALE'
    col=nt.nodes['Principled BSDF'].inputs[0]
    link(col.links[0].from_socket,scale.inputs[0])
    link(math_node('ADD',math_node('ADD',math_node('MULTIPLY',damp,-.48),math_node('MULTIPLY',soot,-.56)),1.),scale.inputs['Scale'])
    link(scale.outputs[0],col)
    raw_clay=material('fresh break',(.34,.207,.105),.96,0,.38,7,.26)
    hollow=material('inner earth',(.029,.016,.008),.99,0,.41,6,.21)
    hollow.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.02
    def chip(x,y):
        # A broken lip, a recessed facet and a narrow trailing fissure.
        d=math.hypot(x,y)+.105*sin(9*x+4*y)+.093*cos(13*y-3*x)+.046*sin(19*x-11*y)
        cut=max(0,min(1,(1-d)*3.5))*(.91+.08*sin(7*x+3*y))
        line=abs(x-.36-.19*sin(6*y)-.07*sin(18*y))
        return max(cut,.42*max(0,1-line*8)*max(0,1.8-y) if .6<y<1.8 else 0)
    def expose(obj,n,l,depth):
        obj.data.materials.append(raw_clay)
        for poly in obj.data.polygons:
            i,j=poly.index%n,poly.index//n
            d=depth((i+.5)/n,(j+.5)/l)
            if d>.055:
                poly.material_index=1
                poly.use_smooth=False
    def rubble(x,y,z,r):
        for i,(dx,dy,q) in enumerate([(0,0,1),(-1.24,.55,.46),(.97,.84,.36),(.53,-.97,.49),(-1.4,-.3,.24)]):
            a,b=x+r*dx,y+r*dy
            t=r*q
            def ring(h,w):
                return [P(a+t*w*cos(j*1.257+i),b+.72*t*w*sin(j*1.257+i),z+t*(h+.18*sin(7*j+i))) for j in range(5)]
            loft(ring(.08,1),ring(.86,.53),raw_clay if i%3 else clay,.12)
    def grid(fn,n,l,m,omit=lambda u,v:False):
        verts=[P(*fn(i/n,j/l)) for j in range(l+1) for i in range(n+1)]
        faces=[]
        for j in range(l):
            for i in range(n):
                if omit((i+.5)/n,(j+.5)/l):continue
                a=j*(n+1)+i
                faces.append((a,a+1,a+n+2,a+n+1))
        return mesh_object(m.name,verts,faces,m)
    def vessel(rows,m=clay,rough=.16,ratio=.73):
        steps=broken and m==clay and rows[0][0]==23
        def notch(u,v):
            return chip((u-.344-.009*j)*27,(v-.54)*2.68)
        def surface(u,v):
            a=u*2*pi
            x,y,z,r=np.array(rows)[round(v*(len(rows)-1))]
            w=rough*(sin(5*a+z*.15)+.5*cos(9*a-z*.05)+.33*sin(19*a+z))
            if steps:
                cut=notch(u,v)
                r-=cut*3.1
                z-=cut*.82
            return x+(r+w)*cos(a),y+(r+w)*ratio*sin(a),z+w*.52
        def fracture(u,v):
            if not broken or m!=clay:return False
            if steps:return False
            if rows[0][0]==12:return abs(v-.28-.14*sin(6*u)-.016*cos(36*u))<.045 or ((u-.32)*9)**2+((v-.44)*10)**2<.65
            return False
        if m==clay and rows[0][0] in (12,23) and broken:
            rows=[tuple(np.array(a)+(np.array(b)-a)*i/8) for a,b in zip(rows,rows[1:]) for i in range(8)]+[rows[-1]]
            if steps:
                shell=grid(surface,240,len(rows)-1,clay)
                expose(shell,240,len(rows)-1,notch)
                return
            base=rows
            rows=[(x,y,z-.25,r*.85) for x,y,z,r in base]
            grid(surface,96,len(rows)-1,dark)
            rows=base
        shell=grid(surface,96,len(rows)-1,m,fracture)
        if broken and m==clay:
            shell.modifiers.new('clay section','SOLIDIFY').thickness=-1.12*PX
            lip=shell.modifiers.new('crumbled edge','BEVEL')
            lip.width=.21*PX
            lip.segments=3
    def arch(x,y,ux,uy,vx,vy,r,h,peak,width,depth,point):
        def path(t):
            s=-1 if t<0 else 1
            t=abs(t)
            if t>.5:return s*(r+.6*(2*t-1)**3),2*(1-t)*h
            a=t*pi
            return s*r*sin(a),h+(peak-h)*cos(a)*(1-point*(sqrt(.008+sin(a)**2)-.089))
        def notch(u,v):
            u=(u+.38)%1-.38
            return chip((u+.102)*4.6,(v-.338)*21) if point else chip((u+.077)*5.1,(v-.548)*18)
        def shape(u,v):
            a=u*2*pi
            t=v*2-1
            b,z=path(t)
            dx,dz=np.subtract(path(t+.001),path(t-.001))
            foot=abs(t)**7
            w=width+.24*sin(3*a+5*t)+.11*cos(5*a-8*t)+.35*sin(3*t)+.83*foot
            b-=dz*w*cos(a)/np.hypot(dx,dz)
            z+=dx*w*cos(a)/np.hypot(dx,dz)
            d=depth*(1+sin(a))+.24*cos(3*a+1.9*sin(t*5))+.12*sin(5*a+5*t)
            if broken:
                cut=notch(u,v)
                b+=dz*2.82*cut*cos(a)/np.hypot(dx,dz)
                z-=dx*2.82*cut*cos(a)/np.hypot(dx,dz)
                d-=depth*.68*sin(a)*cut
            return x+b*ux+d*vx,y+b*uy+d*vy,z
        n,l=(96,224) if broken else (64,160)
        shell=grid(lambda u,v:np.add(shape(u,v),(0,.25,.24)),n,l,clay)
        if broken:expose(shell,n,l,notch)
        return shape
    gate=arch(-26,25,.94,.30,.69,-.55,10.1,30,47.8,3.15,5,.57)
    if k==0:
        for x,y,h in [(-17,-17,15),(-6,20,21),(5,7,14),(19,0,12),(33,-6,11)]:
            vessel([(x,y,0,4.65),(x-1,y,h*.7,3.3),(x-1,y,h,1.9),(x-1,y,h,.01)])
        return
    vessel([(-23,-1,0,9),(-23,-1,29,9),(-23,-2,39,9),(-23,-3,43,8),(-23,-3,45,6),(-23,-3,46.7,3),(-23,-3,47,.01)])
    east=arch(29,10,.69,-.55,-.94,-.22,8,28,40.7,3.65,4,0)
    grid(lambda u,v:(20+15*u,12-11*u-2*sin(pi*u)*sin(v*pi),v*(29+10*sin(pi*u))),32,24,hollow)
    def flank(u,v):
        # Three buttresses merging into a continuous rolled crown.
        t=min(1,v/.82)
        bend=max(0,v-.82)*pi/.18
        # Three spreading roots. Keep their crests separated in projection.
        curve=2.8*sin(pi*t)-1.6*t**3
        roots=0
        for i,c in enumerate((.298,.495,.68)):
            offset=(u-c)*38+(.58-i*.54)*sin(5*t+i)
            width=1.57+.86*(1-t)**2+.21*sin(4*t+i)
            roots+=math.exp(-.5*(offset/width)**2)
        w=((5.6+2.3*(1-t)**3)*roots-1.9)*(1-.84*t**8)
        w*=min(1,8*u,9*(1-u))
        w+=2.6*(cos(bend)-1)
        x=-15+38*u+.13*w-curve
        y=27-24*u+w+1.15*sin(t*pi)+1.3*t**3
        z=(26.8+5*u+6*(2*u-1)**4-5*max(0,2*u-1)**5)*t+2.9*sin(bend)
        return x,y,z
    grid(flank,104,64,clay)
    if broken:
        rubble(-36,26,0,1.86)
        rubble(34,9,0,1.49)
        rubble(10,38,0,1.64)
        rubble(16,35,5.2,.84)
    # Interrupted fissures follow the rounded lintels.
    for fn,u,v in [(gate,.74,.23),(gate,.8,.61),(east,.81,.3),(east,.76,.58)]:
        if broken:continue
        for j in range(6):
            q=u+.019*sin(j*3.5)
            bar(np.add(fn(u,v),(0,.39,.35)),np.add(fn(q,v+.012),(0,.39,.35)),.12,dark,.076)
            u,v=q,v+.012
    if k==1:
        def deck(u,v):
            x=(-23+47*u)*(1-v)+(-12+31*u)*v
            z=33-11*v*v+.44*sin(19*u+3*v)
            sy=(-37+11*u)*(1-v)+(3-23*u)*v+.42*cos(u*14)
            return x,sy+z,z
        grid(deck,48,24,clay)
        grid(lambda u,v:np.subtract(deck(u,1),(0,0,12*v)),48,8,clay)
        for i in range(1,7):
            bar(deck(i/7,.01),deck(i/7,.84),.56,wood)
    if k>=2:
        def hide(u,v,d=0):
            u+=.018*sin(5*v+4*u)*sin(v*pi)
            x=(-19+43*u)*(1-v)+(-12+30*u)*v-2*sin(pi*v)
            sy=(-43+14*u-5*sin(pi*u)+1.25*sin(4*pi*u))*(1-v)+(2-25*u)*v
            z=42-6*u-16*v**2-5.8*v**3+d
            return x,sy+z-d,z
        def tear(u,v):
            a,b=(u-.59)*39,(v-.51)*33
            return broken and math.hypot(a,b)<6.3+.65*sin(9*math.atan2(a,b))+sin(21*a+b)
        def lining(u,v):
            fold=0
            if broken:
                fold=2.35*math.exp(-((u-.58)/.129)**2-((v-.48)/.137)**2)
            return hide(u,v,-3.2-fold)
        grid(lining,48,36,dark)
        if broken:
            bar(hide(.38,.47,-1.43),hide(.79,.555,-1.43),.59,wood)
        def roll(u,v,d=0):
            return hide(u,v,d+2.1*sqrt(max(0,sin(pi*(u*10%1))))+.22*sin(38*v+17*u)+.13*cos(69*v-12*u))
        for j in range(10):
            def panel(u,v):return roll((j+u)/10,v)
            m=leather[[1,1,2,2,0,0,0,3,3,1][j]]
            o=grid(panel,12,64,m,lambda u,v:tear((j+u)/10,v))
            o.modifiers.new('hide thickness','SOLIDIFY').thickness=(.66 if broken else .24)*PX
            v0=[.42,.42,.54,.54,.26,.26,.26,.43,.43,.36][j]
            for i in range(12):
                u=(j+i/12)/10
                if not tear(u,v0):
                    bar(roll(u,v0,.04),roll(u+1/120,v0,.04),.24,dust)
                    if i%4==2:bar(roll(u-.002,v0-.016,.15),roll(u+.003,v0+.016,.15),.12,rope)
        for u,v in [(.20,.22),(.775,.32)]:
            def patch(a,b):
                return hide(u+.112*(a-.5)+.006*sin(b*8),v+.125*(b-.5)+.012*a,2.61+.13*sin(a*5))
            grid(patch,10,10,faded)
            for i in range(4):
                a=(i+.5)/4
                for b in (0,1):
                    bar(patch(a,b-.12),patch(a+.02,b+.12),.14,rope)
                    bar(patch(b-.1,a),patch(b+.1,a+.02),.14,rope)
        if broken:
            # Curled leather flaps still attached to the burst padding.
            fray=hide_mat('sun bleached torn edge',(.083,.175,.418))
            for i in (0,3,6,9,12,14,18,21,25,29,33):
                def tongue(a,b):
                    phi=(i+3.54*(a-.5)*(1-.19*b))*pi/18
                    r=1.21-b*(.416+.14*sin(i)+.072*sin(14*a+i))
                    u,v=.59+.16*r*cos(phi),.51+.19*r*sin(phi)
                    return roll(u,v,.12+(.59+.29*cos(i))*sin(b*pi)-.85*b*b)
                flap=grid(tongue,10,9,fray if i%3==0 else leather[3])
                flap.modifiers.new('raw edge','SOLIDIFY').thickness=.29*PX
            for i in (0,1,2,8,9,10,13,14,16,18,19,20,23,25,26,27,31,32,35):
                a=i*pi/18
                u,v=.59+.16*cos(a),.51+.19*sin(a)
                bar(roll(u,v,.15),hide(u-.041*cos(a)+.009*sin(i),v-.059*sin(a)+.012,.86),.18,fray if i%4 else rope,.046)
        for j,r in enumerate([21,17.6,14]):
            vessel([(23,25,j*2.5,r-.4),(23,25,j*2.5+.6,r),(23,25,j*2.5+2,r),(23,25,j*2.5+2.6,r-.7),(23,25,j*2.5+2.6,.01)],clay,.24)
    if done:
        vessel([(12,-8,24,10),(11,-8,37,9),(12,-8,43,6.3),(13,-8,48,5.6),(12,-8,48.5,5),(12,-8,48.5,3.6),(12,-8,42,3)])
        for a,b in [((-29,-1,43),(-38,0,46)),((-27,-3,46),(-31,-4,49)),((-22,-2,47),(-23,-2,56)),((-20,-3,46),(-19,-3,49))]:
            c=np.add(np.add(a,b)*.5,(.85,-.24,.75))
            bar(a,c,.86,iron,.62)
            bar(c,b,.63,iron,.22)
        grid(lambda u,v:(-33+16*u,16+5*u,v*(31+11*sin(pi*u))),16,10,wood)
        for i in range(9):
            u=i/9
            def plank(a,v):
                f=u+a*.106
                return -33+16*f,16.6+5*f+.09*sin(13*a+v),v*(31+11*sin(pi*f))
            grid(plank,9,18,doors[i%3])
            for j in range(2):
                a=rng.uniform(.15,.8)
                v=rng.uniform(.1,.65)
                bar(plank(a,v),plank(a+.04,v+.27),.068,dark,.025)
        for i in (-1,1):ball(-25+1.2*i,19.3+.4*i,16,.53,copper)
        # Sack with a pinched neck and a coil of hemp.
        vessel([(-5,26,z,r) for z,r in [(0,3),(2,3.6),(5,2.8),(7,1),(8,1.8),(8.4,.1)]],dust,.29)
        for i in range(2):bar((-5,26,6.4+i*.5),(-5,26,6.85+i*.5),1.46,rope)
        for i in range(56):
            def coil(a):
                return -2+2.7*cos(a),30+1.7*sin(a),.51+.109*a
            bar(coil(i*.32),coil((i+1)*.32),.4,rope)
        for i in range(3):
            a=i*2*pi/3-pi/2
            def leg(r,z):return (22+r*cos(a),25+.73*r*sin(a),z)
            bar(leg(11,8),leg(5,14),1.12,burnt,1.55)
            bar(leg(11,7.86),leg(9.8,9),1.23,dark,1.31)
        def belly(u,v):
            a=2*pi*u
            t=-1.35+2.03*v
            dent=.15*sin(5*a+3*v)+.1*sin(9*a-8*v)+.066*cos(17*a+7*v)
            r=7.83*cos(t)+dent
            return 22+r*cos(a),25+r*.52*sin(a),16.58+5.92*sin(t)+.42*dent
        bowl=grid(belly,96,40,copper)
        for m in (patina,burnt,rim):bowl.data.materials.append(m)
        for face in bowl.data.polygons:
            a=2*pi*(face.index%96)/96
            v=(face.index//96)/40
            q=sin(6*a+4*v)+.63*sin(11*a-13*v)+.42*cos(18*a+19*v)
            if v<.31+.08*q:face.material_index=2
            elif q>1.01 and v>.52:face.material_index=1
            elif q< -1.63:face.material_index=3
        vessel([(22,25,z,r) for z,r in [(19.7,6.7),(20.35,6.37),(21.2,6.7),(21.1,5.8),(20.4,5.7)]],burnt,.08,.47)
        vessel([(22,25,20.85,5.93),(22,25,20.85,.01)],lime,.04,.43)
        vessel([(22,25,20.8,6.6),(22,25,21,7.17),(22,25,21.49,7.21),(22,25,21.76,6.86),(22,25,21.72,6.22),(22,25,21.4,5.91),(22,25,20.7,5.84)],rim,.06,.47)
        if broken:
            def spill(i):return 20+.24*sin(i),29.1+.13*i,21.6-i*1.07
            for i in range(13):bar(spill(i),spill(i+1),.39,lime)
            vessel([(20,31,7.69,3),(20,31,7.74,.01)],lime,.27)

        return
    # Temporary lashed work platforms.
    def scaffold(x,y,length):
        for i in (0,1):
            for j in (0,1):
                a=x+i*length
                b=y+j*4
                bar((a,b,0),(a-.46+i,b+.18,12),.86,wood,.74)
                bar((a-.46+i,b+.18,11.5),(a+.65-i,b,24+i),.76,wood,.67)
                for h in (7,17,22):
                    for dz in (-.36,.1,.56):
                        bar((a,b,h+dz),(a,b,h+dz+.38),1.13,rope)
        for z in (7,17):
            for j in range(3):block(x+length/2,y+j*1.8,z,length+2,1.76,.92,wood)
        for i in (0,1):
            bar((x+i*length,y+4,2),(x+(1-i)*length,y+4,17),.58,bone if i else wood)
        bar((x,y+4,22),(x+length,y+4,22),.66,wood)
    scaffold(-9,23,11)
    if k==1:
        scaffold(6,15,15)
        bar((20,17,0),(19,17,43),1.15,wood)
        bar((19,17,32),(10,17,41),.72,wood)
        bar((21,17,41),(3,17,42),1,wood)
        bar((5,17,42),(5,17,32),.32,rope)
        block(5,17,28,5,3.5,4,stone())
        for s in (-1,1):bar((5,17,33),(5+2*s,19,28),.28,rope)
        for x in (5,19):
            for j in range(4):
                bar((x+j*.55-1,17,41.9 if x==5 else 41),(x+j*.55-.5,17,41.9 if x==5 else 41),1.36,rope)
    x,y=(-34,24) if k==1 else (-12,28)
    bar((x,y,0),(x,y,26),.85,wood)
    for h in range(20,25):bar((x,y,h),(x,y,h+.7),1.09,blue if h<23 else rope)
    bar((x,y,25),(x,y,29),1.32,iron,2.33)
    bar((x,y,29),(x,y,29.8),2.48,iron)
    bar((x,y,29.8),(x,y,29.9),1.95,dark)
    for j in range(8):
        a=j*pi/4
        bar((x+1.3*cos(a),y+sin(a),25),(x+2.48*cos(a),y+1.9*sin(a),29),.25,copper)
    mark('fire',(x,y,30))
    for p in [gate(.75,.52),flank(.31,.73),east(.75,.51) if k==1 else (22,34,7.5)]:mark('weld',p)

if STEP in ('preview','render','outline','proof'):
    preview=STEP in ('preview','proof')
    for k in ([3,4] if STEP=='proof' else [3] if STEP!='render' else [3,0,1,2,4,6,7,8,9]):
        sc=reset()
        short_shadows()
        build(k)
        if STEP=='outline':
            sc.view_layers[0].material_override=material('plain',(.3,.3,.3),var=0,bump=0)
        if k<6:
            catcher=mesh_object('ground',[(-10,-40,0),(40,-40,0),(40,20,0),(-10,20,0)],[(0,1,2,3)])
            catcher.is_shadow_catcher=True
        camera(sc,W,H,4)
        render(sc,NAME+'_'+STEP+str(k)+'.png',3 if preview else 12,transparent=True)
        if k<6 and STEP=='render':
            catcher.hide_render=True
            render(sc,NAME+'_matte'+str(k)+'.png',2,transparent=True)
    if STEP=='render':
        with open(K.R+'bin/HD/'+NAME+'.fx','w') as out:
            for row in fx:print(*row,file=out)

def pack():
    p=Pack()
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=X
    y-=Y
    rng=np.random.default_rng(66)
    noise=rng.standard_normal(x.shape)
    grit=rng.normal(size=x.shape)
    for step in (1,2,4,7):
        for axis in (0,1):
            grit=(np.roll(grit,step,axis)+2*grit+np.roll(grit,-step,axis))*.25
    grit/=grit.std()
    radius=np.hypot((x-4)/48,(y-26)/35)
    earth=np.clip((1-radius+.041*grit+.026*noise)*4.1,0,.89)
    soil=np.clip(np.array([48,93,148])+(noise*9+grit*8+6*np.sin(.34*x+.19*y))[...,None],0,255)
    for cx,cy,r in rng.uniform([4,4,.68],[W*4-5,H*4-5,3.68],(1850,3)):
        ix,iy=int(cx),int(cy)
        if earth[iy,ix]<.08:continue
        area=np.s_[iy-4:iy+5,ix-4:ix+5]
        dy,dx=np.mgrid[-4:5,-4:5]
        dx=dx+ix-cx
        dy=(dy+iy-cy)*rng.uniform(1.08,1.81)+dx*rng.uniform(-.44,.44)
        stone=np.clip(r+.43-np.hypot(dx,dy),0,1)
        light=rng.uniform(-31,27)-22*(dx+dy)/r
        soil[area]+=stone[...,None]*(light[...,None]+np.array([10,3,-7]))
    soil=np.clip(soil,0,255)
    def plume(c,f):
        # Optical depth of several wind-stretched, turbulent filaments.
        box=np.s_[8:181,250:422]
        u,v=x[box],y[box]
        phase=f*np.pi/2
        t=np.clip((-v-57)/30,0,1.15)
        w=1.07+4.9*t
        drift=14.4+.63*(1-t)+(21.4,18.6,21.3,23.55)[f]*t**1.62
        eddy=14*t-.38*u-phase
        lateral=u-drift-.57*np.sin(17*t-phase)-.29*np.cos(1.4*u+.87*v+phase)
        density=np.zeros_like(u)
        for j in range(4):
            offset=(j-1.48)*.48+.47*np.sin(eddy+j*1.9)+.19*np.sin(32*t-2*phase+j)
            width=.28+.16*np.cos(eddy*.85+j)**2
            density+=np.exp(-((lateral/w-offset)/width)**2)*(.71+.27*np.cos(24*t-phase+2*j))
        density*=np.clip((u-12.95)/1.35,0,1)
        density*=np.clip((-v-55.6)/2,0,1)*np.clip((v+90+1.35*np.sin(u+phase))/5,0,1)
        alpha=1-np.exp(-density*(.99-.58*t))
        light=80+24*t-7*lateral/w+8*np.sin(eddy)+3*noise[box]
        c[box][:,:,:3]=np.rint(alpha[...,None]*(light[...,None]+[2,1,0]))
        c[box][:,:,3]=np.rint(alpha*255)
    def cell(k):return load(prefix+'render%d.png'%k,vivid=1.03,contrast=1.04,blue=1.38)
    full=cell(3)
    for t,f,k in entries:
        c=full.copy() if k in (3,5) else cell(k)
        if k<6:
            matte=load(prefix+'matte%d.png'%min(k,3 if k==5 else 4))[...,3]/255
            # Restrict ground shadows to a narrow penumbra outside the masonry.
            near=matte.copy()
            for d in (1,2,4,8,8):
                near=np.maximum.reduce([near,np.roll(near,d,1),np.roll(near,d//2,0)])*.91
            weight=matte if k==5 else np.maximum(matte,near*.66)
            c[...,:4]=np.rint(c[...,:4]*weight[...,None])
            fade=np.clip(np.minimum.reduce([x+50,63-x,y+81,58-y])/5,0,1)
            c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
            if k in (3,4):
                a=earth*np.clip((61-y)/6,0,1)*(1-c[...,3]/255)
                c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
                c[...,3]=np.rint(c[...,3]+255*a)
            if k==5:
                c[c[...,3]<160]=0
                c[...,:4]=np.rint(c[...,:4]*.5)
        else:
            plume(c,k-6)
            window=(x>=15)&(x<29)&(y>=-12)&(y<10)
            # Leave the damaged pot's overflow visible below the near lip.
            window&=~((x>=18.5)&(x<=21.5)&(y>=6.25))
            a=1-c[window,3:4]/255
            c[window,:4]=np.rint(c[window,:4]+full[window,:4]*a)
        # The cool skylight on shaded clay and the smoke are not dye.
        b,g,r=c[...,:3].astype(float).transpose(2,0,1)
        c[...,4]=np.where((b>1.24*g)&(b>1.48*r)&(b>10)&(c[...,3]>6),255,0)
        if k>=6:
            c[...,4]=0
        assert L.u(BASE+t)+4+len(TABLES[t])*4 not in L.ptr
        p.add(NAME,0,t,8 if t not in (416,420,424) else k,f,c,0,0,(W,H),(X,Y))
    assert len(p.found)==10
    assert {o for o,v in L.h.items() if v==b'TRPS' and BASE<=o<L.tab('MOBD')[1]}=={frame(t,f)[3] for t,f,_ in entries}
    p.save(NAME)

if STEP in ('render','pack'):
    pack()
    check()
