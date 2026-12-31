"""Evolved Clanhall, MOBD 13. Run reference/check with Python.
Queued Blender steps: block, proof, proof2, preview, render (includes pack).
For one sheet: batch0, batch1 or batch2 followed by pack.
The porch step updates only the porch on existing full sheets.
"""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'clanhall'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[13]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u((BASE if t==0 else L.u(BASE+t))+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im

# Direct sequence 0, then resolved lookup slots (including the three construction selectors).
TABLES={0:list(range(9)),808:[9]*5+[10]*10+[11,12,11,11,11,12,12]+[10]*9+[9]*4+[10]*20+[11,11,12,12,12,11,11]+[10]*10,
        872:[15]*60,936:[13],968:[6],972:[7],976:[8],1064:[14]}
ids={}
for t,seq in TABLES.items():
    p=BASE if not t else L.u(BASE+t)
    for f,k in enumerate(seq):
        assert L.u(p+4+4*f)==BASE+1096+28*k,(t,f)
        ids.setdefault(k,(t,f))
    assert p+4+4*len(seq) not in L.ptr

assert {frame(*ids[i])[3] for i in range(16)}=={
    p for p,h in L.h.items() if BASE<=p<L.tab('MOBD')[14] and h==b'TRPS'}

def label(a,x,y,s):
    digits=['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','00124']
    for c in s:
        for j,v in enumerate(digits[int(c) if c!='/' else 10]):
            for i in range(3):
                if int(v)&(4>>i):a[y+j,x+i]=25
        x+=4

if STEP=='reference':
    pic=np.full((4*156,4*166,3),176,np.uint8)
    for i,k in enumerate([15,13,14,8,0,1,2,3,4,5,6,7,9,10,11,12]):
        t,f=ids[k]
        ox,oy,a,_=frame(t,f)
        x=i%4*166;y=i//4*156
        label(pic,x+3,y+1,str(t)+'/'+str(f))
        x+=(166-a.shape[1])//2;y+=8+(145-len(a))//2
        pic[y:y+len(a),x:x+a.shape[1]][a>0]=PAL[a[a>0]]
    K.png(DESIGN+'original.png',3984,3744,pic.repeat(6,0).repeat(6,1).tobytes())
    sys.exit()

if STEP!='check':
    from common import *
    from hdpack import Pack,load
else:
    OUT=K.R+'art/prototype/out'
from math import cos,sin,pi
CW,CH,AX,AY=208,180,104,56
PATH=OUT+'/clanhall_'
if STEP!='check':V=Vector

FX=K.R+'bin/HD/clanhall.fx'
effects=[]

def build(k,col,row):
    rng=np.random.default_rng(13)
    pieces={}
    # The wagon module also has a command line dispatcher.
    arg=sys.argv[-1]
    sys.argv[-1]='parts'
    from units import clanhall_wagon as wagon
    sys.argv[-1]=arg
    def matt(name,color,var=.44,scale=23):
        m=material(name,color,.95,0,var,scale,.26)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.085
        return m
    stain=matt('old marrow',(.216,.126,.068),.64)
    denim=matt('dark patch',wagon.BLUE*.95)
    faded=matt('sun faded',(.10,.175,.416))
    deep=matt('deep blue',wagon.BLUE*.61)
    lining=matt('charred leather',(.058,.035,.021))
    earth_floor=matt('packed soil',(.211,.116,.057))
    dust=matt('dusty hem',(.176,.125,.085),.54)
    blue=matt('dyed hide',wagon.BLUE*1.24)
    azure=matt('faded',wagon.BLUE*1.72)
    navy=matt('indigo',wagon.BLUE*.27)
    bone=matt('bone',(.376,.328,.264),.32,36)
    joint_bone=matt('worn socket',(.308,.247,.183))
    edge=matt('tip',(.385,.334,.279))
    stone=matt('flint',(.25,.224,.19),.62)
    wood=matt('plank',wagon.WOOD*1.48,.62)
    bark=matt('bark',wagon.WOOD*.82,.62)
    cord=matt('rawhide',wagon.HEMP)
    black=material('burnt',(.003,.002,.001))
    iron=material('strap',(.062,.056,.05),.55,.5)
    feather=material('raven',(.011,.012,.016),.54)
    quill=material('flight feathers',(.033,.032,.036),.55)
    base=ground(col*CW+AX,row*CH+AY)
    def screen(x,y,z):return ground(x,y,z*PX)/PX
    def mesh(verts,faces,m):
        v,f=pieces.setdefault(m,([],[]))
        start=len(v)
        v.extend(base+PX*p for p in verts)
        f.extend(tuple(i+start for i in face) for face in faces)
    def loft(loops,m,cap=True):
        n=len(loops[0]);end=n*(len(loops)-1)
        faces=[tuple(reversed(range(n))),tuple(range(end,end+n))] if cap else []
        for j in range(0,end,n):
            for i in range(n):
                a,b=j+i,j+(i+1)%n
                faces.append((a,b,b+n,a+n))
        mesh(sum(loops,[]),faces,m)
    def limb(points,r,m,n=10):
        loops=[]
        for i,p in enumerate(points):
            d=(points[min(i+1,len(points)-1)]-points[max(i-1,0)]).normalized()
            u=d.orthogonal().normalized() if not i else (u-u.dot(d)*d).normalized()
            v=d.cross(u)
            radius=r[i] if isinstance(r,(list,tuple)) else r
            loops.append([p+float(radius)*(cos(a)*u+sin(a)*v) for a in np.arange(n)*2*pi/n])
        loft(loops,m)
    def rod(p,q,r,m,n=10):limb([p,q],r,m,n)
    def ball(p,w,d,h,m,n=10):
        loft([[p+V((w*cos(t)*cos(a),d*cos(t)*sin(a),h*sin(t))) for a in np.arange(n)*2*pi/n]
              for t in np.linspace(-1.51,1.51,8)],m)
    def rock(p,r,h):
        loft([[p+V((r*w*cos(a)+.32*z,r*w*sin(a),h*z))*rng.uniform(.9,1.08)
               for a in np.arange(7)*2*pi/7] for z,w in [(0,.86),(.16,1),(.72,.84),(1,.51)]],stone)
    # Interpolate deposited earth across the leather before occlusion.
    deposits={}
    def weather(m,quad,weights):
        if m not in deposits:
            coat=m.copy()
            nt=coat.node_tree
            attr=nt.nodes.new('ShaderNodeAttribute')
            attr.attribute_name='Earth'
            mix=nt.nodes.new('ShaderNodeMixRGB')
            ramp=next(n for n in nt.nodes if n.type=='VALTORGB')
            link=ramp.outputs[0].links[0]
            dest=link.to_socket
            nt.links.new(attr.outputs['Fac'],mix.inputs[0])
            nt.links.new(ramp.outputs[0],mix.inputs[1])
            mix.inputs[2].default_value=(.176,.125,.085,1)
            nt.links.new(mix.outputs[0],dest)
            deposits[m]=(coat,[])
        coat,values=deposits[m]
        values.extend(weights)
        mesh(quad,[(0,1,2,3)],coat)
    def emit():
        for m,(v,f) in pieces.items():
            obj=mesh_object(m.name,v,f,material("block",(.28,)*3,var=0,bump=0) if STEP=="block" else m,m not in (stone,wood,bark,iron))
            for coat,values in deposits.values():
                if m==coat:
                    data=obj.data.attributes.new('Earth','FLOAT','POINT')
                    data.data.foreach_set('value',np.array(values,np.float32))
    if 9<=k<=12:
        # The right half of the perch is already present on the parent.
        def B(x,y):return screen(x,y,60-y*.54)
        a=k-9
        cx=-40
        hx=[-40,-43,-43,-41][a];hy=[9,10,10,8][a]
        for x in (-41,-39):
            rod(B(x,14),B(x,18),.43,black)
            rod(B(x,17.8),B(x-1,18.1),.44,iron)
        ball(B(cx,13.3),3,2.7,4.2,feather)
        rod(B(cx,13),B(hx,hy),[2.5,1.65],feather)
        ball(B(hx,hy),2.1,2,2.1,feather)
        rod(B(hx-1,hy),B(hx-4.6,hy+1.4),[1,.07],iron)
        ball(B(hx-.7,hy-.36)+V((0,-1.6,1)),.35,.32,.32,cord)
        for j in range(4):
            rod(B(-39,14+j*.35),B([-31,-33,-30,-30][a]-j*.8,19+j*.9),[1.25,.24],feather)
        for s in (-1,1):
            tip=[(-37,16),(-37,15),((-50,11) if s<0 else (-31,8)),((-49,4) if s<0 else (-26,2))][a]
            start=B(cx+s*1.6,12)
            for j in range(7):
                end=B(tip[0]-s*j*.93,tip[1]+j*1.28)
                limb([start,start.lerp(end,.5)+V((0,0,1.5)),end],[1.6,1,.12],quill if j%2 else feather,7)
        emit()
        return

    broken=k==15
    # Vestibule axis in screen space (0.59,-0.62), front gate fixed at (-24,64).
    lift=[14,6,2,2,2,2,0,0,0][min(k,8)]
    def P(x,l,z):
        extension=2.2*max(0,(l-22)/8) if k==6 else 0
        return screen(-24+.8074*x+.59*l+extension,64+.452*x-.6185*l,0)+V((0,0,z+lift))
    def arch(l,t,r,h):
        return P(r*sin(t),l,h*cos(t)+.22*h*(1-cos(t)))
    # A single continuous skin. The shoulder rolls over the inner wall
    # before descending to the sill. The stays follow the same section.
    def porch(l,t,offset=0):
        side=-1 if t<0 else 1
        a=abs(t)
        r=10.4+.045*l
        h=23+.1*l+.24*cos(1.5*l)
        # The rear bow is pressed down until the main frame takes its load.
        if k<=6:h-=4.55*max(0,(l-21)/9)
        if a<=1:
            x,z=(r-3)*a,h-.92*a*a+offset
        elif a<=2:
            b=(a-1)*pi/2
            x=r-3+(3+offset)*sin(b)
            z=h-5.92+(5+offset)*cos(b)
        else:
            x,z=r+offset,(h-5.92)*(3-a)
        return P(side*x,l,z)
    def porch_rib(l,r,size):
        for s in (-1,1):
            path=[porch(l,s*t,.55) for t in np.linspace(1,2.92,24)]
            foot=P(r*s,l,0)
            path.append(foot+V((0,0,1)))
            limb(path,list(np.linspace(size*.92,size*.51,len(path))),bone,12)
            rock(foot,1.4*size,1.75*size)
            for j in range(2):
                a=foot+V((0,0,size*(1.5+j*.49)))
                rod(a,a+V((0,0,.46*size)),1.08*size,cord)
    # Entrance stays assembled on the wagon.
    shell=[[porch(l,t) for t in np.linspace(-3,3,61)] for l in range(31)]
    loft(shell,denim,False)
    mesh(shell[-1],[tuple(range(len(shell[-1])))],navy)
    for l in range(3,32,5):porch_rib(l,11+.045*l,.91)
    for s in (-1,1):
        def G(z):return P(s*(9.3+.7*cos(z*.21)),0,z)
        limb([G(z) for z in (0,3,6,17,21,24,29)],[2.3,2.55,1.7,1.42,1.75,2.46,.8],bone)
        for z in (3,4,16,17):
            rod(G(z),G(z+.86),2.23,cord)
        ball(G(27),2.35,2.1,2.65,edge)
    rod(P(-10,0,22),P(10,0,22),1,bone)
    for l in (10,24):
        for j in range(10):
            t=-.79+.158*j
            def stitch(a,b):
                return porch(b,a*1.24,.18)
            rod(stitch(t,l),stitch(t+.16,l),.24,navy)
            rod(stitch(t,l-.66),stitch(t+.04,l+.66),.17,cord)
    rod(P(-9,0,26),P(9,0,26),.72,bone)
    # Recessed tunnel, with an uneven rise of earth at the lip.
    for side in (-1,1):
        mesh([P(side*8.6,l,z) for l,z in [(0,0),(23,0),(23,20),(0,20)]],[(0,1,2,3)],lining)
    for j in range(20):
        x=j-10
        def floor(x,l):
            return P(x,l,1.3+.23*sin(x*3+l)+.16*cos(x-l))
        def lip(x,n):
            return floor(x,[-.6-.88*sin(3*x),2+.9*cos(x),6,25][n])
        for n,m in enumerate((stain,earth_floor,lining)):
            mesh([lip(x,n),lip(x+1,n),lip(x+1,n+1),lip(x,n+1)],[(0,1,2,3)],m)
        if j%3:
            ball(lip(x,0),.46,.68,.29,earth_floor,6)
        def fringe(i):
            return P(i,-.3,20.2-1.1*sin(i*4)-2.4*cos(i*1.2)**6)
        mesh([P(x,0,23),P(x+1,0,23),fringe(x+1),fringe(x)],[(0,1,2,3)],denim)
        if j%3:rod(fringe(x),fringe(x)-V((.15,0,.8)),[.14,.03],dust,5)
    mesh([P(x,21,z) for x,z in [(-10,0),(10,0),(10,21),(-10,21)]],[(0,1,2,3)],lining)
    if k<6:
        # Hinged timber sides. The planks telescope beneath the doorway.
        left=[-72,-88,-90,-74,-57,-41][k]
        right=[40,56,60,43,26,10][k]
        
        # Continuous axle bed underneath both hinges, with a dropping front flap.
        def bed(u,v,h):
            return screen(-17+24*u-19*v,43+10*u+22*v-.64*lift,lift+2)+V((0,0,h))
        for j in range(9):
            corners=[bed(u,v,0) for u,v in [(j/9,0),((j+1)/9,0),((j+1)/9,1.02),(j/9,1.02)]]
            loft([[p-V((0,0,4+lift*.55)) for p in corners],corners],wood if j%3 else bark)
        if k<5:
            for j in range(8):
                def flap(u,v):
                    return screen(-36+24*u-[2,6,18,12,6][k]*v,64+10*u-.64*lift+[14,14,18,12,7][k]*v,2+lift*(1-v))
                corners=[flap(u,v) for u,v in [(j/8,0),((j+1)/8,0),((j+1)/8,1),(j/8,1)]]
                loft([corners,[p+V((0,0,2.4)) for p in corners]],wood if j%2 else bark)
        hinge=[57,31,4,4,4,4][k]
        def W(u,v,h=0):
            p=bed(int(s>0),v,0)
            x=(left+19 if s<0 else right)-19*v
            y=([-1,11,29,35,40,43][k] if s<0 else [24,42,73,67,61,56][k])+24*v
            return p.lerp(screen(x,y,hinge),u)+V((0,0,h))
        # Reuse the wagon's actual split logs, iron hoops, hubs and wheels.
        # Its ten logs per side swing about the edges of the telescoping bed.
        import bmesh
        existing=set(bpy.context.scene.objects)
        wagon.wagon(0)
        for ob in set(bpy.context.scene.objects)-existing:
            name=ob.name.split('.')[0]
            boards=name in ('Split timber','Worn iron')
            wheel=name in ('Felloes','Iron tyres')
            if not boards and not (wheel and k<3):
                bpy.data.objects.remove(ob,do_unlink=True)
                continue
            # The inner, planed faces are lighter than the exposed bark.
            # Keep grain in proportion to a log as the sides flatten out.
            if name=='Split timber':
                col=ob.data.color_attributes['Col']
                rgba=np.empty((len(col.data),4),np.float32)
                col.data.foreach_get('color',rgba.ravel())
                rgba[:,:3]=rgba[:,:3]*1.54+(.012,.011,.009)
                col.data.foreach_set('color',rgba.ravel())
                mat=ob.data.materials[0]
                for node in mat.node_tree.nodes:
                    if node.type=='VALTORGB':
                        for e,c in zip(node.color_ramp.elements,(.57,1.43)):
                            e.color=(c,c,c,1)
            bm=bmesh.new()
            bm.from_mesh(ob.data)
            if boards:
                drop=[v for v in bm.verts if abs(v.co.x)<19.88 or abs(v.co.y)>31.5
                      or (abs(v.co.y)>26 and abs(v.co.x)<20.01)]
                bmesh.ops.delete(bm,geom=drop,context='VERTS')
                # Remove end boards, floor fragments and end-plate fragments.
                drop=[f for f in bm.faces if max(v.co.x for v in f.verts)-min(v.co.x for v in f.verts)>10]
                bmesh.ops.delete(bm,geom=drop,context='FACES')
            for v in bm.verts:
                x,y,z=v.co
                s=1 if x>0 else -1
                if boards:
                    p=W(max(0,min(1,(z-16)/([56,65,53,59,56,55,53,61,55,58][min(9,max(0,int((y+30)/6)))]-16))),.5-y/61,3-(abs(x)-20)*.85)
                else:
                    t=int(ob.location.y<0)
                    c=screen((-43 if s<0 else 17)-13*t,(54 if s<0 else 63)+20*t,10)
                    if k==1:c=screen((-55 if s<0 else 29)-15*t,(56 if s<0 else 68)+17*t,8)
                    if k==2:c=W(.6,.18+.62*t)-V((0,0,4))
                    p=c+V((.83,-.56,0))*(x-s*34)*.84+V((.56,.83,0))*y*.65+V((0,0,z))*(.65 if k<2 else .23)
                v.co=p
            bm.to_mesh(ob.data)
            bm.free()
            ob.matrix_world=Matrix.Translation(base) @ Matrix.Scale(PX,4)
        for s in (-1,1):
            for u in (.32,.59):
                rod(W(u,0,3.3),W(u,1,3.3),.55,cord)
            if k<3:
                for v in (0,1):
                    c=screen((-43 if s<0 else 17)-13*v,(54 if s<0 else 63)+20*v,10)
                    if k==1:c=screen((-55 if s<0 else 29)-15*v,(56 if s<0 else 68)+17*v,8)
                    if k==2:c=W(.6,.18+.62*v)-V((0,0,4))
                    rod(c,bed(int(s>0),v,-7),4,navy)
        emit()
        return
    # Dimensions recorded in dimensions.txt. Interpolate between the ribs in
    # world space. Front ribs sweep back to the ground more than the tail ones.
    stations=[(33,24,15,2),(43,35,23,13),(50,40,26,15),(58,41,26,10),
              (66,42,26,7),(74,43,26,5),(82,44,26,3),(90,45,25,2),(97,45,24,0),(100,42,23,-1)]
    def curve(i,s,t):
        l,h,r,d=stations[i]
        a=min(t,pi/2)
        q=arch(l-d*sin(a),s*a,r,h)
        if t>pi/2:q=P(s*r,l-d,.22*h*(2-t)/(2-pi/2))
        if s>0:
            q.y+=sin(a)**3*[0,12,15,11,10,8,7,6,5,5][i]/SE
            q.x-=sin(a)**3*[0,6,2,0,0,0,0,0,0,0][i]
            q.x+=sin(a)*([0,0,0,0,6,0,1,2,3,3.1][i] if k==7 else max(0,i-5)*.8)
        q.x+=.68*sin(3.78*i+s)*sin(pi*t*.5)**2
        q.z+=.6*sin(i*4.31+s+t)*sin(pi*t)
        if k==8:q.z-=max(0,i-7)*1.2
        return q
    up=V((0,0,1))
    if k>=7:
        for s in [-1,1]:
            for i in range(1,10):
                if k==7 and i not in (2,3,4):continue
                gap=broken and s==1 and i in (3,7)
                end=1.06 if gap else 2
                path=[curve(i,s,t) for t in np.linspace(.14 if k<13 else .01,end,36)]
                limb(path,[1.21-.58*j/35+.105*sin(j*.33+i) for j in range(36)],bone)
                if gap:
                    limb([curve(i,s,1.79)+V((3,0,0)),curve(i,s,2)],[.62,1.15],edge)
                foot=curve(i,s,2)
                ball(foot+up*1.5,1.6,1.54,2,stain)
                for dz in (2.4,3,3.6):rod(foot+up*dz,foot+up*(dz+.51),1.37,cord)
                for t in (.3,.33):
                    rod(curve(i,s,t),curve(i,s,t+.019),1.33,cord)
                if s>0 and i%2:
                    limb([curve(i,s,.67+j*.041)+V((1,-.3,.9-j*.08)) for j in range(4)],[.03,.15,.11,.02],bark,5)
            if k>=8:
                count=4 if k==8 else 9
                for i in range(count):
                    def skin(u,t,offset=0):
                        q=curve(i,s,t).lerp(curve(i+1,s,t),u)
                        a=min(t,pi/2)
                        normal=V((s*.807*sin(a),-s*.59*sin(a),cos(a)))
                        sag=sin(pi*u)*(1.59+.34*sin(9*t+i)+.23*sin(19*t+u*8))
                        return q+normal*(offset-.24-sag)+up*max(0,t-1.65)*(3+1.5*sin(42*u+i)+sin(19*u))
                    def torn(u,t):
                        if s<0:return False
                        holes=[(1.65,.9,.13,.07),(4.3,1.3,.16,.09),(6.53,.52,.11,.05)]
                        if broken:holes+=[(1.45,.64,.65,.34),(3.05,1.22,1.16,.54),(6.74,.68,1.15,.46),(8.55,1.32,.5,.3)]
                        return any(((i+u-x)/w)**2+((t-y)/h)**2<1+.28*sin(55*u+17*t)+.13*cos(93*t) for x,y,w,h in holes)
                    # Torn edges expose the dark inner lining and rafters.
                    if not broken and s>0 and i in (1,4,6):
                        loft([[skin(u,t,-1.9) for t in np.linspace(0,2,41)] for u in (0,.5,1)],lining,False)
                    if broken:
                        loft([[skin(u,t,-6) for t in np.linspace(0,2,31)] for u in (0,.5,1)],lining,False)
                        for t in (.52,1.21,1.54):
                            limb([skin(u,t+.04*sin(i+u),-3) for u in (0,.5,1)],.62,wood)
                        limb([skin(.45+.11*sin(4*t+i),t,-4) for t in np.linspace(.15,1.87,25)],.66,stain)
                    for j in range(16):
                        u=j/16
                        for n in range(50):
                            t=n*.04
                            if torn(u,t):continue
                            shade=([blue,deep] if i>4 else [faded,azure])[int(t>.76+.1*sin(i+u))]
                            if broken and any(torn(u+du,t+dt) for du,dt in [(0,.05),(0,-.05),(.07,0),(-.07,0)]):shade=stain
                            quad=[skin(u+du,t+dt) for du,dt in [(0,0),(1/16,0),(1/16,.04),(0,.04)]]
                            if t>=1.12 and shade!=stain:
                                def deposit(v,a):
                                    x=i+v+.034*sin(a*14+i)
                                    height=1.58+.091*sin(8*x)+.064*cos(21*x)+.037*sin(39*x+a*9)
                                    w=max(0,min(1,.5+(a-height)*3.2))
                                    return .96*w*w*(3-2*w)
                                # A narrow V cut from the hem, with loose fibres.
                                cut=(5*i+6)%10+3
                                start=43+i%4
                                if cut<=j<=cut+1 and n>=start and i%3!=0:
                                    def rag(row):
                                        depth=(row-start)/(50-start)
                                        spread=.76*depth**.77
                                        v=(cut+1+(.13*sin(row*4+i)+(-spread if j==cut else spread))*depth**.2)/16
                                        return skin(v,row*.04,.42*depth)
                                    a,b=rag(n),rag(n+1)
                                    if j==cut:quad[1:3]=[a,b]
                                    else:quad[0],quad[3]=a,b
                                    rod(a,b,.088,dust,5)
                                    if (n+j)%3==0:
                                        rod(a,a-up*(.86+.62*sin(n)**2)+V((.23,0,0)),[.125,.02],dust,5)
                                weather(shade,quad,[deposit(u+du,t+dt) for du,dt in
                                        [(0,0),(1/16,0),(1/16,.04),(0,.04)]])
                            else:
                                mesh(quad,[(0,1,2,3)],shade)
                            if shade==stain:
                                rod(quad[0],quad[2],.21,bark)
                                if torn(u,t+.05) and j%2:
                                    tip=quad[0].lerp(quad[1],.44)-up*(1.2+1.4*sin(17*u)**2)
                                    mesh([quad[0],quad[1],tip],[(0,1,2)],denim)
                                    rod(quad[0],tip,[.21,.04],dust,5)
                    for j in range(12):
                        u=j/12
                        t=.76+.1*sin(i+u)
                        if torn(u,t):continue
                        rod(skin(u,t,.13),skin(u+1/12,.76+.1*sin(i+u+1/12),.13),.26,navy)
                        if j%2:rod(skin(u,t-.05,.42),skin(u+.04,t+.05,.42),.225,cord,6)
                    if i in (1,4,7):
                        for u,t in [(.22,.9),(.33,.83),(.47,.82),(.16,1.62),(.69,1.69),(.75,1.66)]:
                            if not torn(u,t):
                                limb([skin(u+q,t+q*.25,.06) for q in (-.09,0,.12)],[.07,.44,.03],dust,6)
                    if i==0:
                        loft([[P(s*11*sin(t),26,24*cos(t)) for t in np.linspace(0,pi/2,33)],
                              [skin(0,t) for t in np.linspace(0,2,33)]],blue,False)
            limb([porch(l,s,.73) for l in range(31)]+[P(2*s,48,40)], [.78]*31+[1.24],bone)
            for z in (0,1,2):
                rod(porch(14+z,s,.73),porch(14.72+z,s,.73),1.28,cord)
    if broken:
        # Recessed lower return behind the ragged hem.
        for i in range(1,9):
            a,b=curve(i,1,2),curve(i+1,1,2)
            inner=V((-9,6,0))
            mesh([a,b,b+inner,a+inner],[(0,1,2,3)],lining)
    if k>=13:
        for j,(l,h) in enumerate([(48,40),(62,44),(76,44),(90,44),(103,42)]):
            # One continuous section from the centrum through flared
            # transverse wings into a blunt, swept-back neural spine.
            scale=1.08-.069*j
            def joint(x,y,z):
                return P(scale*x,l+scale*y,h+scale*z)
            outline=[(0,-4.6),(2.3,-5),(3.6,-4.4),(3.8,-2.2),(6.8,-1.4),
                     (7.5,-.4),(7.2,1.6),(4,2.1),(3.8,4.5),(2.4,5.2),(0,4.7)]
            outline+= [(-x,y) for x,y in outline[-2:0:-1]]
            rings=[]
            for z,w,d,sweep in [(-3,.52,.72,0),(-1,.96,.96,0),(.6,1,1,0),
                                  (2.3,.89,.97,0),(3.6,.56,.83,0),(3.9,.35,.55,.2),
                                  (5,.31,.44,.6),(8.7,.23,.32,1.8),(9.4,.19,.28,2.1)]:
                rings.append([joint(w*x,d*y+sweep,z+(2.8 if j==4 and z>8 else 0)+.23*sin(i*3+j)-max(0,abs(x)-4)*(.46 if z<4 else 0)
                                    +(.55*cos(y*1.26) if 2<z<4 else 0))
                              for i,(x,y) in enumerate(outline)])
            loft(rings,bone)
            rod(joint(0,-4.7,-.6),joint(0,10,-.6),2.85,joint_bone)
            for side in (-1,1):
                limb([joint(side*x,y,z) for x,y,z in [(1,-2,4.6),(1.6,-2.6,4.1),(1.3,-3.5,3.8),(2,-4.4,3),(2.4,-4.9,1)]],[.04,.17,.11,.16,.04],bark,5)
        if broken:
            rod(P(33,64,1),P(37,72,1.4),[1.4,.6],bone)
        bag=P(17,31,0)
        limb([bag+up*z for z in (0,1,4,6,7,8)],[2.2,3.2,2.75,.8,.74,1.52],cord)
        rod(bag+up*6,bag+up*7,1.25,bark)
        for f in (0,.69,1.38):
            limb([bag+V((3+(1.6+f)*cos(a),-4+(1.6+f)*sin(a),.62)) for a in np.linspace(0,2*pi,26)],.36,cord,6)
    for x,y in [(-47,61),(-7,74),(-59,66),(-8,82),(-61,76),(-19,85 if k==8 else 86),(-39,85 if k==8 else 89),(-51,83),(-30,89)][:({6:2,7:4,8:7}.get(k,9))]:
        rock(screen(x,y,0),2.5,10)
    def T(x,z):return screen(-55+x,54,0)+V((0,-.23*x,z))
    height={6:20,7:28,8:38}.get(k,69)
    rod(T(0,0),T(0,20),[6.04,5.68],blue,9)
    if height==20:rod(T(0,20),T(0,20.3),5.65,blue,10)
    if height>20:rod(T(0,19),T(0,height),[4.08,3.68],blue,11)
    for j in range(14):
        d=V((cos(j*pi/7),sin(j*pi/7),0))
        for z,h,w in [(0,20,4.86),(20,height,3)]:
            if h<=z:continue
            a=T(0,z)+d*w
            b=T(0,h)+d*(w-.58)
            rod(a,b,[1.43,1.24],blue if j%3 else denim,7)
            rod(a+d*1.31,b.lerp(a,.53)+d*1.23,[.44,.04],wood,6)
    for z in (2,18,39,59):
        if z+2>=height:break
        for f in (0,.8,1.6):
            rod(T(0,z+f),T(0,z+f+.65),6 if z<20 else 4.4,cord)
    if k>=13:
        # Wrap the breast and lap the front over the waist bindings.
        for j in range(18):
            def fold(i,t):
                x=(i-9)/9
                return T(x*(7-2*t),55-t*(28-10*abs(x)+3*sin(i*4)))+V((0,-5.9+2*x*x+.39*sin(i*2.5+t),0))
            for n in range(6):
                mesh([fold(j+a,(n+b)/6) for a,b in [(0,0),(1,0),(1,1),(0,1)]],[(0,1,2,3)],azure if j%5 else blue)
            rod(fold(j,1),fold(j,1.09),[.25,.04],denim)
        rod(T(-10,51),T(10,51),1.7,blue)
        for x in (-9,-7,7,9):rod(T(x,51),T(x+.81,51),1.79,wood)
        for x in range(-5,6):
            rod(T(x*.83,17)+V((0,-4.8,0)),T(x,3)+V((0,-5.1,0)),[.12,.42],wood if x%2 else blue)
        ball(T(0,66),5,4.8,5,blue)
        for a in np.arange(10)*pi/5:
            limb([T(0,66)+V((5*cos(a)*cos(t),4.8*sin(a)*cos(t),5*sin(t))) for t in np.linspace(-1.47,1.47,13)],.18,bark,5)
        for s in (-1,1):
            a=screen(-55-(11 if broken and s>0 else 15)*s,8,69)
            b=screen(-55+(11 if broken and s<0 else 16)*s,18,69)
            rod(a,b,1.04,blue)
            for t in (.08,.18,.67,.86,.93):rod(a.lerp(b,t),a.lerp(b,t+.047),1.08,wood)
    emit()
    if k not in (7,8):return
    # The wagon has already unfolded. Lookup 968 selects frames 6,7,8.
    pieces.clear()
    up=V((0,0,1))
    def mark(kind,p):
        effects.append(f'{kind} {p.x:.2f} {-SE*p.y-CE*p.z:.2f} {k-6}')
    def tie(p,r=1.5):
        for z in (-.86,0,.86):
            rod(p+up*(z-.37),p+up*(z+.37),r,cord,12)
    timber=material('split logs',(.22,.106,.043),.84,0,.62,9,.32)
    # Two trestles, a lashed bone brace, split planks and a climbing ladder.
    l0,l1=(31,53) if k==7 else (49,64)
    inside=24 if k==7 else 29
    deck=19 if k==7 else 15
    def S(u,v,z):
        return P(inside+8*u,l0+(l1-l0)*v,z)
    for v in (0,1):
        for u in (0,1):
            a=S(u,v,0)
            limb([a,S(u-.12,v+.03,10),S(u,v,deck+6+u)],[1.5,1.06,1.14],timber)
            for z in (4,deck-1,deck+4):tie(S(u,v,z))
        rod(S(-.2,v,deck-1),S(1.25,v,deck-1),1.12,wood)
    for u in (0,1):
        for z in (4,deck+4):
            rod(S(u,-.08,z),S(u,1.08,z),.78,timber)
    for j in range(4):
        loop=[S(u,v,deck) for u,v in [(j/4,-.13),(j/4+.23,-.13),(j/4+.23,1.12),(j/4,1.12)]]
        loft([loop,[p+up*1.35 for p in loop]],timber if j%2 else wood)
    for a,b in [(S(1,0,4),S(1,1,deck-1)),(S(0,1,4),S(0,0,deck-1))]:
        limb([a,a.lerp(b,.48)+V((.8,0,0)),b],[1.45,.79,1.4],bone)
    def ladder(u,t):return S(u,-.35*(1-t),t*(deck+2))
    for u in (.14,.92):rod(ladder(u,0),ladder(u,1),.82,timber)
    for t in np.arange(3,deck,3.6)/(deck+2):
        rod(ladder(.04,t),ladder(1,t),.63,bone)
    if k==7:
        # Braced derrick, sheave, rope sling and a suspended foundation stone.
        a=S(1,1,0)
        b=a+up*49
        tip=b+V((-21,5,2))
        rod(a,b+up*3,[1.95,1.52],timber)
        rod(b+V((3,0,0)),tip,1.56,timber)
        rod(b-up*14,b.lerp(tip,.56),1.1,bone)
        for z in (22,35,49):tie(a+up*z,2.12)
        hub=b.lerp(tip,.87)-up*3
        for dx in (-1,1):rod(hub+V((dx,0,3)),hub,.56,cord)
        for r,d,m in [(2.42,1,iron),(1.85,1.2,wood),(.69,1.5,cord)]:
            rod(hub-V((0,d,0)),hub+V((0,d,0)),r,m,14)
        knot=hub-up*14
        rod(hub,knot,.52,cord)
        tie(knot,1)
        c=knot-up*11
        rock(c,4.6,5)
        for dx in (-1,1):
            limb([knot,c+V((dx*3,-2,4)),c+V((dx*3,-3,0)),c-up*.35],.47,cord)
        mark('weld',c+V((0,-2,4)))
    # Unlit iron brazier. The engine supplies the moving fire.
    pole=T(8,0)
    rod(pole,pole+up*26,[1.48,1.06],wood)
    for z in (3,19,24):tie(pole+up*z)
    for j in range(3):
        rod(pole+up*18+V((j-1,0,0)),pole+V((j-3,-1,11+j)),[1,.1],azure)
    for z,r in [(25,1.86),(28.8,3.1)]:
        limb([pole+V((r*cos(t),r*sin(t),z)) for t in np.linspace(0,2*pi,17)],.54,iron)
    for t in np.arange(8)*pi/4:
        d=V((cos(t),sin(t),0))
        rod(pole+up*25+d*1.55,pole+up*30+d*3.45,.51,iron)
    ball(pole+up*27,2.45,2.45,1.55,black)
    mark('fire',pole+up*30)
    # Existing dressed stones at the gate and at the exposed rib foot.
    mark('weld',screen(-7,74,0)+up*9)
    mark('weld',curve(4 if k==7 else 9,1,2)+up*2)
    emit()

def write_fx():
    with open(FX,'w') as f:
        f.write('\n'.join(effects)+'\n')

def drawing():
    im=bpy.data.images.load(DESIGN+'gameview.png')
    a=np.empty(1536*1024*4,np.float32)
    im.pixels.foreach_get(a)
    return a.reshape(1024,1536,4)[::-1,:1024,:3]*255

def neighbours(a):
    tiles=[a]
    for name in ['clanhall_wagon','mute_mobile_derrick','mute_drillrig','war_mastodon','berserker']:
        data=open(K.R+'bin/HD/'+name+'.hds','rb').read()
        n=struct.unpack_from('<I',data,12)[0]
        pics=[struct.unpack_from('<2iI',data,44+j*36) for j in range(n)]
        w,h,o=max(pics,key=lambda t:t[0]*t[1]) if name=='mute_drillrig' else pics[0]
        p=np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        b=np.full_like(a,(191,157,109))
        x=(b.shape[1]-w)//2
        y=(len(b)-h)//2
        b[y:y+h,x:x+w]=np.clip(p[...,2::-1]+(1-p[...,3:]/255)*[191,157,109],0,255)
        tiles.append(b)
    return np.vstack([np.hstack(tiles[i:i+3]) for i in (0,3)])

def proof(px,a):
    full=np.clip(px[...,2::-1]+(1-px[...,3:4]/255)*[191,157,109],0,255)
    ref=np.full_like(a,185)
    ref[80:592,160:672]=drawing()[::2,::2]
    top=np.hstack([ref,a,full])
    jpg(np.vstack([top,neighbours(full)]),STEP+'-comparison')
    print('Blue',px[(px[...,4]>128)&(px[...,3]>242),2::-1].mean(0))

def jpg(a,name):
    import subprocess
    path=PATH+name+'.png'
    K.png(path,a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',path,'--out',DESIGN+name+'.jpg'],check=True)

def reference(k):
    x,y,p,_=frame(*ids[k])
    a=np.full((CH,CW,3),175,np.uint8)
    a[AY-y:AY-y+len(p),AX-x:AX-x+p.shape[1]][p>0]=PAL[p[p>0]]
    return a.repeat(4,0).repeat(4,1)

if STEP in ('block','proof','proof2'):
    sc=reset()
    build(13,0,0)
    if STEP=='proof2':build(15,1,0)
    camera(sc,CW*(2 if STEP=='proof2' else 1),CH,4)
    render(sc,NAME+'_'+STEP+'.png',4,True)
    px=load(PATH+STEP+'.png',1.12,1.15,1.05)
    if STEP=='proof2':
        proof_damage=px[:,CW*4:]
        jpg(np.hstack([reference(15),np.clip(proof_damage[...,2::-1]+(1-proof_damage[...,3:4]/255)*[191,157,109],0,255)]),'damage-comparison')
        px=px[:,:CW*4]
    a=reference(13)
    compare_image=a*(1-px[...,3:4]/510)+.5*px[...,2::-1]
    if STEP=='block':jpg(np.hstack([a,compare_image]),'outline')
    else:proof(px,a)

porch_states=[*range(9),13,15]
if STEP in ('porch','preview','render','construction','batch0','batch1','batch2'):
    preview=STEP=='preview'
    stages=list(range(14))+[15]
    for row in (porch_states if STEP=="porch" else [None] if preview else [1] if STEP=="construction" else [int(STEP[-1])] if STEP.startswith('batch') else range(3)):
        sc=reset()
        batch=stages if preview else stages[row*5:row*5+5]
        if STEP=="construction":batch=[7,8]
        cols=1 if STEP=='porch' else 5
        if STEP=='porch':batch=[row]
        for i,k in enumerate(batch):build(k,i%cols,i//cols)
        w,h=(2 if STEP=="construction" else cols)*CW,(3 if preview else 1)*CH
        for i,k in enumerate(batch):
            if 9<=k<=12:continue
            ox,oy,a,_=frame(*ids[k])
            x,y=i%cols*CW+AX-ox,i//cols*CH+AY-oy
            plane=[ground(x+u,y+v) for u,v in [(-6,len(a)+15),(a.shape[1]+19,len(a)+15),
                   (a.shape[1]+19,-5),(-6,-5)]]
            mesh_object('ground',plane,[(0,1,2,3)]).is_shadow_catcher=True
        camera(sc,w,h,2 if preview else 4)
        suffix='preview' if preview else 'render'+str(row)
        if STEP=='construction':suffix=STEP
        if STEP=='porch':
            suffix=STEP+str(row)
            sc.render.use_border=True
            sc.render.border_min_x=.29
            sc.render.border_max_x=.57
            sc.render.border_min_y=.26
            sc.render.border_max_y=.65
        render(sc,NAME+'_'+suffix+'.png',3 if preview else 6 if STEP=="porch" else [5,5,7][row],transparent=True)
    if not preview and STEP not in ("batch0","batch2","porch"):write_fx()

def bounds(mask,s,x,y):
    j,i=np.where(mask)
    return np.array([i.min()/s-x,j.min()/s-y,(i.max()+1)/s-x,(j.max()+1)/s-y])

def compare(k,px,s,ox=AX,oy=AY):
    x,y,a,_=frame(*ids[k])
    mask=a>0
    if k in (13,15):
        # Ignore earth, grass and shadow palette entries.
        mask &= (a<180)&(a!=150)&(a!=153)
    ref=bounds(mask,1,x,y)
    b=bounds(px[...,3]>(110 if k==14 else 249),s,ox,oy)
    if STEP=='measure' or max(abs(b-ref))>2:print('extent',k,ref,b,'delta',b-ref)

def cell(im,i,s=4):
    x=i%5*CW*s;y=i//5*CH*s
    return im[y:y+CH*s,x:x+CW*s]

if STEP in ('measure','preview'):
    im=load(PATH+'preview.png')
    solid=im[im[...,3]>242,:3]/255
    lum=solid @ [.114,.587,.299]
    print('preview luma/white',lum.mean(),(lum>.75).mean())
    for i,k in enumerate(list(range(14))+[15]):
        compare(k,cell(im,i,2),2)

def pack():
    partial=STEP in ('construction','repack')
    if partial:
        im=load(PATH+'construction.png',vivid=1.12,contrast=1.15,blue=1.05)
        cells={7:cell(im,0),8:cell(im,1)}
        previous=read_pack()
    else:
        im=np.vstack([load(PATH+'render'+str(row)+'.png',vivid=1.12,contrast=1.15,blue=1.05) for row in range(3)])
        cells={k:cell(im,i) for i,k in enumerate(list(range(14))+[15])}
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX;y-=AY
    if STEP in ('porch','pack'):
        for k in porch_states:
            patch=PATH+'porch%d.png'%k
            full=PATH+'render%d.png'%(min(2,k//5))
            if not os.path.exists(patch) or os.path.getmtime(patch)<os.path.getmtime(full):continue
            region=(x>=-36)&(x<9)&(y>=12)&(y<71)
            cells[k][region]=load(patch,1.12,1.15,1.05)[region]
    rng=np.random.default_rng(13)
    grain=rng.normal(size=x.shape)
    clods=rng.normal(size=x.shape)
    for step in (1,2,4,7):
        for axis in (0,1):
            clods=(np.roll(clods,step,axis)+2*clods+np.roll(clods,-step,axis))*.25
    clods/=clods.std()
    # An irregular ellipse aligned to the long axis of the hall.
    u=(x+2)*.73-(y-40)*.68
    v=(x+2)*.68+(y-40)*.73
    radius=np.hypot(u/94,v/50)
    earth=np.clip((1-radius+.019*grain+.039*clods+.032*np.sin(u*.29))*5,0,.88)
    soil=np.clip(np.array([49,96,149])+(grain*8+clods*7+6*np.cos(.31*u+.23*v))[...,None],0,255)
    # Scatter grit on the existing footprint, with the same alpha falloff.
    yy,xx=np.mgrid[-4:5,-4:5]
    for cx,cy,r in rng.uniform([5,5,.65],[CW*4-6,CH*4-6,3.56],(2650,3)):
        ix,iy=int(cx),int(cy)
        if earth[iy,ix]<.05:continue
        dx=xx+ix-cx
        dy=(yy+iy-cy)*rng.uniform(1.1,1.87)+dx*rng.uniform(-.5,.5)
        pebble=np.clip(r+.5-np.hypot(dx,dy),0,1)
        light=rng.uniform(-32,24)-23*(dx+dy)/r
        soil[iy-4:iy+5,ix-4:ix+5]+=pebble[...,None]*(light[...,None]+[13,4,-8])
    soil=np.clip(soil,0,255)
    fade=np.clip(np.minimum.reduce([x+99,99-x,y+51,118-y])/6,0,1)
    for k,c in cells.items():
        b,g,r,a,team=np.moveaxis(c,-1,0)
        # The crow is neutral. Its copied patch of the perch retains the
        # parent mask. Exclude cool skylight on the shadowed bone and steel.
        team[(b<1.18*g)|(b<1.32*r)|(a<8)]=0
        team[(b>1.55*r)&(b>1.22*g)&(a>=18)&(b>22)]=255
        if 9<=k<=12:team[:]=0
        if k==1:
            c[:]=np.roll(c,-4,axis=0)
        # Keep contact shadows and taper the catcher out within six original pixels.
        solid=c[...,3]>=220
        contact=solid.astype(np.float32)
        for _ in range(24):
            contact=np.maximum.reduce((contact,np.roll(contact,1,0)-.06,np.roll(contact,-1,0)-.08,
                                       np.roll(contact,1,1)-.042,np.roll(contact,-1,1)-.08))
        shadow=(c[...,3]<220)&(c[..., :3].max(-1)<25)
        c[shadow,:4]=np.rint(c[shadow,:4]*(contact[shadow,None]*.69))
        c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        if 9<=k<=12:
            c[c[...,3]<120]=0
            perch=(x>=-52)&(x<-42)&(y>=7)&(y<25)&(cells[13][...,3]==255)&(c[...,3]==0)
            c[perch]=cells[13][perch]
    if partial:
        # Preserve the exact crop, origin, order and byte offsets of the installed pack.
        out=Pack()
        for k,(t,f) in ids.items():
            ox,oy,_,im=frame(t,f)
            w,h,v=K.raw_hash(L,im)
            key=v,w,h,L.u(im+4)&1
            dx,dy,p,m=previous[key]
            ch,cw=p.shape[:2]
            if k in cells:
                x=(AX-ox)*4+dx
                y=(AY-oy)*4+dy
                c=cells[k][y:y+ch,x:x+cw]
                assert np.count_nonzero(c[...,3]>6)==np.count_nonzero(cells[k][...,3]>6)
                p,m=c[...,:4],c[...,4:]
            out.mine.add(L.u(im+8))
            out.found[key]=(dx,dy,cw,ch,len(out.blob),(NAME,0,0))
            out.blob+=p.tobytes()+m.tobytes()
        assert list(out.found)==list(previous)
        out.save(NAME)
        return
    else:
        ghost=cells[13].copy()
        ghost[ghost[...,3]<208]=0
        ghost[...,:4]=np.rint(ghost[...,:4]*.5)
        cells[14]=ghost
        for k in (13,15):
            c=cells[k]
            a=earth*fade*(1-c[...,3]/255)
            c[...,:3]=np.rint(c[...,:3]+soil*a[...,None])
            c[...,3]=np.rint(c[...,3]+255*a)
    # Keep the previous pass bit-exact outside the two strips of leather
    # and their contact shadows. Cycles denoising can change distant pixels.
    baseline=OUT+'/queue/clanhall-v4.hds'
    if os.path.exists(baseline):
        old=read_pack(baseline)
        for k,(t,f) in ids.items():
            ox,oy,_,im=frame(t,f)
            w,h,v=K.raw_hash(L,im)
            dx,dy,p,m=old[v,w,h,L.u(im+4)&1]
            left,top=(AX-ox)*4+dx,(AY-oy)*4+dy
            prior=np.zeros_like(cells[k])
            prior[top:top+len(p),left:left+p.shape[1]]=np.concatenate((p,m),axis=-1)
            lift=[9,5,1.3,1.3,1.3,1.3,0][min(k,6)]
            porch=(x>=-37)&(x<10)&(y+lift>15)&(y+lift<73)&(x+y+lift>1)&(x+y+lift<62)
            hem=(k>=8)&(x>-29)&(x<65)&(y>-12)&(y<49)&(x+y>0)&(x+y<82)
            keep=~(porch|hem) if k not in range(9,13) else np.ones_like(x,bool)
            cells[k][keep]=prior[keep]
    out=Pack()
    # Pack.add takes a pointer slot. For direct sequence 0 use the MOBD index entry itself.
    direct=L.sec['MOBD']+13*4-BASE
    assert L.u(BASE+direct)==BASE
    for t,seq in TABLES.items():
        for f,k in enumerate(seq):
            out.add(NAME,13,t or direct,8 if t else 0,f,cells[k],0,0,(CW,CH),(AX,AY))
    out.save(NAME)

def read_pack(path=K.R+'bin/HD/clanhall.hds'):
    data=open(path,'rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,16)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    return records

def check():
    records=read_pack()
    previous=read_pack(OUT+'/queue/clanhall-v4.hds')
    assert list(records)==list(previous)
    assert sum(map(len,TABLES.values()))==146
    assert os.path.getsize(K.R+'bin/HD/clanhall.hds')<=1.3*os.path.getsize(OUT+'/queue/clanhall-v4.hds')
    print('Changed sprites', [k for k,key in zip(ids,records)
          if any(not np.array_equal(a,b) for a,b in zip(records[key],previous[key]))])
    points=[line.split() for line in open(FX)]
    def tile(k,old=False,overlay=False,red=False,bg=(214,176,121),source=records):
        a=np.full((CH*4,CW*4,3),bg,np.uint8)
        for i in ([k,12 if overlay is True else overlay] if overlay else [k]):
            ox,oy,art,im=frame(*ids[i])
            x=(AX-ox)*4;y=(AY-oy)*4
            if old:
                z=art.repeat(4,0).repeat(4,1)
                a[y:y+len(z),x:x+z.shape[1]][z>0]=PAL[z[z>0]]
                continue
            w,h,v=K.raw_hash(L,im)
            dx,dy,p,m=source[v,w,h,L.u(im+4)&1]
            x+=dx;y+=dy
            if not overlay:compare(i,p,4,-x/4+AX,-y/4+AY)
            dst=a[y:y+len(p),x:x+p.shape[1]]
            rgb=p[...,2::-1].astype(np.int32)
            if red:
                light=rgb @ [2,3,1]
                new=np.minimum(p[...,3:],light[...,None]*PAL[26]//int(PAL[10] @ [2,3,1]))
                rgb+=np.trunc((new-rgb)*m/255).astype(np.int32)
            dst[:]=np.clip(rgb+dst*(1-p[...,3:]/255),0,255)
        if not old and k in (7,8):
            for kind,u,v,stage in points:
                if int(stage)!=k-6:continue
                x=round((AX+float(u))*4)
                y=round((AY+float(v))*4)
                for r,b,color in [(10,3,(30,20,15)),(8,1,(255,96,12) if kind=='fire' else (50,255,205))]:
                    a[y-b:y+b+1,x-r:x+r+1]=color
                    a[y-r:y+r+1,x-b:x+b+1]=color
        return a
    def crop(a,x,y,w,h,d=2):
        i=(x+AX)*4;j=(y+AY)*4
        return a[j:j+4*h,i:i+4*w].reshape(h*4//d,d,w*4//d,d,3).mean((1,3)).astype(np.uint8)
    def pair(k,*args):
        return np.hstack([crop(tile(k,old),*args) for old in (True,False)])
    result=np.full((1600,1600,3),(214,176,121),np.uint8)
    def put(x,y,a):result[y:y+len(a),x:x+a.shape[1]]=a
    for j,k in enumerate([13,15]):
        put(j*800,0,pair(k,-96,-45,198,162))
    for j,k in enumerate([14,8]):
        put(j*800,324,pair(k,-96,-45,198,144))
    for j,k in enumerate(range(8)):
        put(j%2*800,[612,820,998,1176][j//2],
            pair(k,-100,[-7,2,13,13,13,13,0,-10][k],198,[104,104,89,89,89,89,96,96][k]))
    for j in range(4):put(j*244,1408,pair(9+j,-54,0,30,30,1))
    for j in range(2):put(1030+j*279,1368,crop(tile(13,overlay=True,red=j),-90,-48,174,171,3))
    jpg(result,'check')
    # The two sequences consist of repeated poses, so validate contact for
    # every time step but show each distinct composition just once.
    def alpha(k):
        ox,oy,_,im=frame(*ids[k])
        w,h,v=K.raw_hash(L,im)
        dx,dy,p,m=records[v,w,h,L.u(im+4)&1]
        x,y=(AX-ox)*4+dx,(AY-oy)*4+dy
        a=np.zeros((CH*4,CW*4),bool)
        a[y:y+len(p),x:x+p.shape[1]]=p[...,3]>127
        return a
    for k in (13,15):
        parent=alpha(k)
        poses={i:alpha(i) for i in set(TABLES[808])}
        for i in TABLES[808]:
            for x in (-41,-39):
                assert (parent & poses[i])[4*(AY+16):4*(AY+19),4*(AX+x)-2:4*(AX+x)+2].any(),(k,i,x)
    rows=[]
    for k in [13,15,14,0,1,2,3,4,5,6,7,8]:
        rows.append(np.hstack([tile(k,old) for old in (True,False)]))
    states=np.vstack([np.hstack([rows[i],rows[i+1]]) for i in range(0,12,2)])
    birds=np.vstack([np.hstack([tile(k,overlay=i) for i in range(9,13)]) for k in (13,15)])
    jpg(np.vstack([states,birds]),'states')
    if STEP!='check':
        gallery=np.full((1440,2688,3),(191,157,109),np.uint8)
        gallery[208:1232,:1024]=drawing()
        for j,k in enumerate((13,15)):
            gallery[0:720,1024+j*832:1856+j*832]=tile(k,overlay=9)
        for r,source in enumerate((previous,records)):
            for j,bg in enumerate([(191,157,109),(149,79,49),(85,112,53),(44,40,38)]):
                thumb=tile(13,overlay=10,bg=bg,source=source).reshape(360,2,416,2,3).mean((1,3))
                gallery[720+r*360:1080+r*360,1024+j*416:1440+j*416]=thumb
        jpg(gallery,'wasteland')
        jpg(neighbours(tile(13,overlay=9)),'neighbours')

if STEP in ('porch','pack','render','construction','repack'):
    pack()
if STEP in ("porch","render","pack","check","construction","repack"):
    check()
