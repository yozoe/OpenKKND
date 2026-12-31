"""Survivors' stationary drill rig. Run reference with Python, preview/render/pack with queued Blender."""
import os, sys, struct
sys.dont_write_bytecode=True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

DESIGN = K.R + 'art/design/drillrig/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[75]
PAL = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1] if __name__=='__main__' else None


def frame(table, f):
    p = L.u(L.u(BASE + table) + 4 + 4*f)
    ox, oy = struct.unpack_from('<ii', L.d, p)
    im = L.u(p+12)
    w, h, px, flags, _ = L.sprite(im)
    return ox, oy, np.frombuffer(px, np.uint8).reshape(h,w), im


def original(canvas, x, y, table, f):
    ox, oy, a, im = frame(table, f)
    y -= oy
    x -= ox
    dst = canvas[y:y+a.shape[0], x:x+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]


if STEP == 'reference':
    pic = np.full((300, 480, 3), 169, np.uint8)
    for i,(t,f) in enumerate([(460,0),(460,2),(460,4),(460,6),(332,0),(268,0),(268,1),(268,3)]):
        original(pic, 60+i%4*120, 75+i//4*150, t,f)
    K.png(DESIGN+'original.png',1440,900,pic.repeat(3,0).repeat(3,1).tobytes())
    sys.exit()

OUT=K.R+'art/prototype/out'
if STEP in ('block','preview','render','pack') or 'bpy' in sys.modules:
    from common import *
    import vehicles
    from hdpack import Pack, load

# Only slot 8 is populated in each 16-slot lookup. 492 aliases the idle art.
TABLES = {460:[0,0,1,1,2,2,3,3], 396:[3], 332:[4], 268:[5,6,7,8,7,6], 492:[3]}
CW, CH, AX, AY = 160, 144, 62, 70
PATH = os.path.join(OUT, 'drillrig_')



sys.path.insert(0, os.path.dirname(__file__))
import mobile_derrick as D
from mobile_derrick import slab, drum, bolt, scar, BLUE, LIGHT, PALE, DARK, RUST, IRON
from math import sin,cos,pi,radians
BLOCK = STEP=='block'
OIL=(.036,.028,.021)
BROWN=(.258,.107,.049)
GROUND=[14,23,21,16]


def paint_sheet():
    im=bpy.data.images.load(DESIGN+'sheet.png',check_existing=True)
    data=np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(data)
    return data.reshape(im.size[1],im.size[0],4)[::-1,:,:3]


def build(stage):
    phase=min(stage,3)
    broken=stage==4
    m=vehicles.Mesh()
    zscale=[.856,.85,.9,1][phase]
    drum(m,0,14,12,IRON,12)
    for i in range(4):
        start=len(m.v)
        for s in [-1,1]:
            x=s*8.9
            if not BLOCK:
                # Same fork as the carrier, fitted to the original socket.
                first=len(m.v)
                D.hinge(m,x,-14.5,s,-1)
                for v in m.v[first:]:
                    v[:,0]=x+(v[:,0]-x)*.8
                    v[:,1]=-14.5+(v[:,1]+14.5)*.9
                    v[:,2]=1+(v[:,2]-21)*1.385+i*.06
                continue
            slab(m,[(x-4,-10,1),(x-4,-19,1),(x-4,-19,8),
                    (x-4,-16,11.1+i*.06),(x-4,-10,11.1+i*.06)],(8,0,0),PALE)
        for v in m.v[start:]:
            x,y=v[:,:2].T.copy()
            v[:,0]=x*cos(i*pi/2)-y*sin(i*pi/2)
            v[:,1]=x*sin(i*pi/2)+y*cos(i*pi/2)
    m.tube([(0,0,10),(0,0,63)],[10.2,8.9],IRON,32)
    for s in [-1,1]:
        m.box((s*11-1.45,-2,10),(s*11+1.45,2,34),PALE)
    start=len(m.v)
    drum(m,62,10.6,11,BROWN,8)
    collar_start=start
    collar_end=len(m.v)
    slab(m,[(x,y,73) for x,y in [(-5,-6),(5,-6),(6,-5),(6,5),(5,6),(-5,6),(-6,5),(-6,-5)]],(0,0,13),BLUE)
    start=len(m.v)
    for z,h,r in [(86,4,3.6),(90,9,3),(99,7,2.6),(106,10.5,1.05)]:
        drum(m,z,r,h,DARK,16)
    if broken:
        for v in m.v[start:]:
            h=v[:,2]-86
            v[:,0]+=.39*h
            v[:,2]-=.10*h
        m.tube([(0,0,86),(-6,-1,104),(-7,0,110)],.53,DARK)
    if not BLOCK:
        detail(m,stage,collar_start,collar_end)
    # Preserve local paint coordinates before folding or raising any leaf.
    coords=list(np.concatenate(m.v).copy())
    if not BLOCK:
        for i,v in m.bind_ring.items():
            coords[i]=v
    # Unroll the mobile derrick leaves about their inner hinges. Retain
    # the transverse sections, camber, splits and overlaid repair plates.
    for dx,dy in [(-1,0),(1,0),(0,1)]:
        leaf=vehicles.Mesh()
        D.plate(leaf,-dx,dy)
        # D.plate supplies the torn lip, worn ribs and riveted doublers.
        if not BLOCK and dx<0:
            def patch(u,t,h=.66):
                return (9.4+16.3*t,-1.135*u,44-14*t+1.25*sin(pi*t)+h)
            edge=[(-2.2,.51),(2,.48),(5.9,.55),(5.4,.72),(3,.74),
                  (2.3,.82),(-1.3,.77),(-2.6,.66)]
            slab(leaf,[patch(*q) for q in edge],(0,0,-.56),(.041,.093,.198))
            for a,b in zip(edge,edge[1:]+edge[:1]):
                leaf.tube([patch(*a),patch(*b)],.24,DARK,6)
            for u,t in [(-1.6,.55),(4.9,.61),(2,.75)]:
                scar(leaf,patch,u,t,1.27,.069,RUST,round(91+t*21))
                bolt(leaf,patch(u,t),(0,0,1),.51,IRON)
            scar(leaf,lambda u,t:patch(u,t,.76),.1,.76,1.72,.074,IRON,17)
        if not BLOCK and dx>0:
            # Boots polish the ridges at the exposed end of the repair.
            for u,t,l in [(-4.95,.62,.17),(-3.3,.67,.19),(-1.65,.79,.12),
                          (1.65,.44,.13),(4.95,.73,.16)]:
                path=[(-9.4-16.3*v,1.135*u,44-14*v+1.25*sin(pi*v)+.61)
                      for v in np.linspace(t,t+l,5)]
                leaf.tube(path,[.06,.4,.32,.41,.08],(.249,.202,.155),7)
            for u,t,w,h in [(5.1,.949,1.82,.053),(-2.8,.966,2.17,.044),
                            (5.94,.47,1.26,.083)]:
                scar(leaf,lambda x,v:(-9.4-16.3*v,1.135*x,44-14*v+1.25*sin(pi*v)+.28),
                     u,t,w,h,IRON,int(77+t*100))
        if stage==4 and dx:
            for j in range(4):
                scar(leaf,lambda u,t:(-dx*(9.4+16.3*t),dx*u,44-14*t+1.25*sin(pi*t)+1.36),
                     j-2,.46+.062*j,1.44,.071,OIL,42+j)
        coords.extend(np.concatenate(leaf.v))
        a=radians([63,56,14,0][phase])
        for v in leaf.v:
            x,y,z=v.T.copy()
            t=(-dx*x+dy*y-9.4)/16.3
            u=dy*x+dx*y
            h=z-44+14*t
            if dx<0:
                t-=np.maximum(0,1-abs(u-3)/1.8)*np.clip((t-.69)*.87,0,.25)
            if dx:
                u*=1.09
            r=[13,16,17,16][phase]+t*(22 if dx else 13)*cos(a)-h*sin(a)
            v[:,0]=dx*r+dy*u
            v[:,1]=dy*r-dx*u
            v[:,2]=[10,8,2,6][phase]+t*((22 if dx else 13)*sin(a)-3.8)+h
        m.add(np.concatenate(leaf.v),leaf.f,np.concatenate(leaf.c))
    # The hinge cluster is carried above the oil spot until the last pair.
    lift=[0,10,12,0][phase]
    for v in m.v:
        z=v[:,2]
        z+=lift*np.clip((58-z)/38,0,1)
    if phase==0:
        for s in [-1,1]:
            m.box((s*11-10,-33,0),(s*11+10,8,2.4),BLUE)
            m.box((s*11-7,-30,2.4),(s*11+7,-15,4.1),LIGHT)
            # Replaceable wear strips on the two transport skids.
            for side in (-1,1):
                x=s*11+side*9.7
                m.tube([(x,-33,2.42),(x,-13,2.42)],.27,DARK,6)
            for j,(u,y,w,h) in enumerate([(-7,-29,1.5,3),(5,-30,2.4,1.1),
                                          (7,-23,1.5,2.2),(-2,-32.7,3,.68)]):
                z=2.5 if j==3 else 4.19
                for f,c in [(1,(.139,.081,.044)),(.71,(.258,.202,.154))]:
                    scar(m,lambda a,b:(a,b,z-.05*f),s*(11+u),y,w*f,h*f,c,63+j+s)
            for x in [s*11-6,s*11+6]:
                bolt(m,(x,-28,4.12),(0,0,1),.81,IRON)
    coords.extend(np.concatenate(m.v)[len(coords):])
    # Use the mobile shield perimeter and turn the inside face upwards.
    shield=vehicles.Mesh()
    D.shield(shield)
    pts=shield.v[0][:10]
    deck=vehicles.Mesh()
    edge=[(x,-(z-27),0) for x,y,z in pts[::-1]]
    slab(deck,edge,(0,0,2),(.235,.222,.212))
    if not BLOCK:
        docking(deck,broken)
        # The outside face of the transported shield faces the viewer
        # when stowed. The painted landing side is hidden until it opens.
        # Flatten the exterior in the shield's own coordinates. Omit the
        # rear braces, already represented by the two deployment arms.
        offsets=np.cumsum([0]+[len(v) for v in shield.v])
        faces={}
        for f in shield.f:
            j=np.searchsorted(offsets,f[0],side='right')-1
            faces.setdefault(j,[]).append(tuple(int(i-offsets[j]) for i in f))
        for j,(v,c) in enumerate(zip(shield.v,shield.c)):
            x,y,z=v.T
            depth=-25.5+.49*(z-27)-y
            if j and depth.mean()>0:
                deck.add(np.column_stack([x,27-z,-depth]),faces[j],c)
    deck_coords=np.concatenate(deck.v).copy()
    a=radians([103,91,49,0][phase])
    b=radians([0,0,4,12][phase])
    for v in deck.v:
        x,y,z=v.T.copy()
        u=.86*x
        l=-y*[1.76,1.38,1,1][phase]
        r=[26,24,23,21][phase]+l*cos(a)-z*sin(a)
        v[:,0]=u*cos(b)-r*sin(b)
        v[:,1]=-r*cos(b)-u*sin(b)
        v[:,2]=[18,17,11,0][phase]+l*sin(a)+z*cos(a)
    for s in [-1,1]:
        m.tube([(s*7,-16,6+lift),deck.v[0][8 if s>0 else 9]],1.3,IRON)
    coords.extend(np.concatenate(m.v)[len(coords):])
    coords.extend(deck_coords)
    m.add(np.concatenate(deck.v),deck.f,np.concatenate(deck.c))
    # Exposed steel and faded paint get different diffuse responses.
    for i,c in enumerate(m.c):
        blue=c[:,2]>1.35*c[:,0]
        bare=(~blue)&(c[:,0]<.3)&(c[:,2]>.62*c[:,0])
        steel=np.minimum(c*1.48,.271+np.maximum(0,c-.25)*.26)
        m.c[i]=np.where(blue[:,None],c*[1.12,1.47,1.76],
                        np.where(bare[:,None],steel,c))
    if BLOCK:
        m.c=[np.full_like(v,.32) for v in m.v]
    ob=m.out('rig',Matrix.Diagonal((PX,PX,PX*zscale,1)),.78,.13,False,.14)
    if not BLOCK:
        patina(ob,coords)


def patina(ob,coords):
    # Same plate finish as mobile_derrick, with a bind-space attribute
    # so worn areas travel with the panel when it folds open.
    attr=ob.data.attributes.new('Bind','FLOAT_VECTOR','POINT')
    attr.data.foreach_set('vector',np.asarray(coords,np.float32).ravel())
    nt=ob.data.materials[0].node_tree
    if nt.nodes.get('Bind'):
        return
    bind=nt.nodes.new('ShaderNodeAttribute')
    bind.name=bind.attribute_name='Bind'
    base=nt.nodes['Principled BSDF'].inputs['Base Color']
    rgb=nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(nt.nodes['Attribute'].outputs['Color'],rgb.inputs[0])
    excess=nt.nodes.new('ShaderNodeMath')
    excess.operation='SUBTRACT'
    nt.links.new(rgb.outputs[2],excess.inputs[0])
    nt.links.new(rgb.outputs[0],excess.inputs[1])
    weight=nt.nodes.new('ShaderNodeMapRange')
    weight.inputs['From Min'].default_value=.05
    weight.inputs['From Max'].default_value=.16
    nt.links.new(excess.outputs[0],weight.inputs[0])
    mix=nt.nodes.new('ShaderNodeMixRGB')
    nt.links.new(weight.outputs[0],mix.inputs[0])
    for i,(scale,low,high) in enumerate([(.46,.81,1.27),(.79,.47,1.62)]):
        flakes=nt.nodes.new('ShaderNodeTexNoise')
        flakes.inputs['Scale'].default_value=scale
        flakes.inputs['Detail'].default_value=2.5
        nt.links.new(bind.outputs['Vector'],flakes.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB')
        for stop,pos,val in zip(ramp.color_ramp.elements,(.35,.64),(low,high)):
            stop.position=pos
            stop.color=(val,val,val,1)
        nt.links.new(flakes.outputs['Fac'],ramp.inputs[0])
        nt.links.new(ramp.outputs[0],mix.inputs[i+1])
    product=nt.nodes.new('ShaderNodeVectorMath')
    product.operation='MULTIPLY'
    nt.links.new(base.links[0].from_socket,product.inputs[0])
    nt.links.new(mix.outputs[0],product.inputs[1])
    nt.links.new(product.outputs[0],base)


def jpg(path,a,name):
    import subprocess
    K.png(PATH+path+'.png',a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+path+'.png','--out',DESIGN+name+'.jpg'],check=True)


def draw():
    D.STEP=STEP
    stages=list(range(5 if STEP!='render' else 9))
    global paint
    sc=reset()
    paint=paint_sheet()
    for col,k in enumerate(stages):
        # Drop the lifting assembly along the optical axis so its feet
        # stay on the catcher, with no change to the projected anchor.
        phase=min(3,k)
        anchor=ground(CW*col+AX,AY+GROUND[phase],-PX*[0,8.47,9.82,0][phase])
        vehicles.place(lambda:build(k),[(radians(-28),anchor)])
    width=CW*len(stages)
    D.STEP=None
    if not BLOCK:
        mesh_object('sand',[(-20,-40,0),(width*PX+20,-40,0),(width*PX+20,20,0),(-20,20,0)],
                    [(0,1,2,3)]).is_shadow_catcher=True
    scale=2 if BLOCK else 4
    camera(sc,width,CH,scale)
    render(sc,'drillrig_'+STEP+'.png',2 if BLOCK else 4 if STEP=='preview' else 10,transparent=True)
    if STEP!='render':
        sheet=load(PATH+STEP+'.png',vivid=1.1,contrast=1.12,blue=1.42)
        pic=np.full((CH,width,3),(199,163,112),np.uint8)
        for i in stages:
            original(pic,CW*i+AX,AY,*((460,i*2) if i<4 else (332,0)))
        pic=pic.repeat(scale,0).repeat(scale,1)
        hd=sheet[...,2::-1]+np.array([199,163,112])*(1-sheet[...,3:4]/255)
        if BLOCK:
            jpg('overlay',np.vstack([pic,(pic+hd)/2,hd]),'outline')
        else:
            jpg('previewcheck',hd,'preview')
            for c in np.hsplit(sheet,5):
                rgb=c[...,2::-1].astype(float)
                solid=c[...,3]>242
                team=solid & (c[...,4]>128)
                lum=rgb[solid]@[.299,.587,.114]
                print('tone',lum.mean()/255,'white',(lum>191).mean(),'blue',rgb[team].mean(0),'share',team.sum()/solid.sum())



def docking(m,broken):
    # Project the plan view onto the two steel plates. Neutralise the
    # painted red lanes here, since their chipped edges are raised below.
    v,c=[],[]
    for d in np.linspace(.05,32.95,84):
        w=np.interp(d,[0,6,11,28,33],[6.5,6.5,12,12,6])
        for x in np.linspace(-w+.02,w-.02,57):
            v.append((x,-d,2.02))
            rgb=paint[round(261+6.43*x),round(1084-7.07*d)]
            value=np.clip(rgb.mean()**2.2*.53,.083,.32)
            if rgb[0]-rgb[1]>.24:
                value=.195
            c.append((value*1.04,value,value*.96))
    m.add(v,[(i,i+57,i+58,i+1) for i in range(57*83) if i%57<56],c)
    # Upper face, two sections joined by a bead across the landing area.
    for s in [-1,1]:
        for j in range(3):
            y=-10-9*j
            x=s*5
            m.box((x-1.04,y-2.9,2.03),(x+1.04,y+2.9,2.14),(.395,.038,.024))
            for k in range(4):
                scar(m,lambda u,v:(u,v,2.16),x+(-1)**k*.93,y-2+k*1.52,.6,.7,IRON,53+j+k)
        for x,y in [(4,-1),(8,-11),(10.5,-17),(10.6,-26),(5,-31)]:
            scar(m,lambda u,v:(u,v,2.04),s*x,y,1.3,1.55,RUST,int(-y))
            bolt(m,(s*x,y,2.12),(0,0,1),.68,DARK)
        m.box((s*5-.91,-6,2),(s*5+.91,1,3),IRON)
        for j in range(10):
            scar(m,lambda u,v:(u,v,2.05),s*(11.6-.24*sin(j)),-12-j*1.7,.51,1.26,
                 DARK if j%3 else RUST,j)
    seam=[(x,-18.5-.19*sin(2*x)-.15*cos(.7*x),2.16) for x in np.linspace(-12,12,43)]
    m.tube(seam,.58,DARK,8)
    m.tube([np.add(v,(0,0,.38)) for v in seam],[.37+.11*sin(i*4) for i in range(len(seam))],IRON,8)
    if broken:
        m.tube([(-12,-23,2.2),(-3,-24,2.2),(3,-21,2.2),(12,-23,2.2)],1,OIL)
        m.tube([(-7,-24,2.2),(-5,-27,2.2),(-7,-32,2.2)],.62,DARK)


def detail(m,stage,lo,hi):
    # Lap joints in the boiler. The same unwrapped positions carry paint,
    # rivets, rust streaks and oil through all stages of extension.
    def skin(a,z,h=0):
        r=10.25-(z-10)*.0245+h
        return r*sin(a),-r*cos(a),z
    def seam(a,j):
        return 11+j*12.6+(1.94*sin(a*3+1.2*j)+.45*sin(11*a))*(0<j<4)
    for j in range(4):
        angles=np.linspace(-pi,pi,81)
        pts=[]
        cols=[]
        for a in angles:
            for k in range(18):
                z=seam(a,j)+(seam(a,j+1)-seam(a,j))*k/17
                pts.append(skin(a,z,.14+.34*(k/17)))
                grey=[.136,.217,.257,.19][j]
                if -.83+.17*j < a < .24-.23*j:
                    grey*=1.34 if j%2 else .63
                # Project the weathered steel between the ladder and the struts.
                rgb=paint[round(878-(z-10)*3.8),round(389+41*sin(a))]
                grey*=np.clip((rgb.mean()/.53)**1.36,.48,1.41)
                cols.append((grey*1.06,grey,grey*.94))
        m.add(pts,[(i,i+18,i+19,i+1) for i in range(1440) if i%18<17],cols)
        m.tube([skin(a,seam(a,j),.44) for a in angles],.33,DARK,6)
        a=.24-.23*j
        m.tube([skin(a,z,.5) for z in (seam(a,j),seam(a,j+1))],.22,RUST,6)
        for i,a in enumerate((-1.16,-.72,-.26,.18,.61,.98,1.49)):
            z=seam(a,j)+1.32
            if (i+j)%3:
                scar(m,lambda u,v:skin(u,v,.61),a,z-.31,.137,1.95,RUST,j*10+i)
                length=2.8+(i*7+j*3)%5
                m.tube([skin(a+da,z-d,.65) for da,d in
                        [(0,0),(.024,1.9),(-.011,length)]],[.54,.33,.05],(.15,.057,.022),6)
            bolt(m,skin(a,z,.67),(sin(a),-cos(a),0),.6,DARK)
            bolt(m,skin(a,z,1.01),(sin(a),-cos(a),0),.42,PALE)
    # Oil creeps out under two lap joints and down the side of the ladder.
    for i,(a,z,w,l) in enumerate([(.56,25,.18,9),(.72,24,.09,6),(-.32,59,.13,7),
                                 (.87,49,.16,11),(.96,48,.11,7),(.18,35,.1,5)]):
        scar(m,lambda u,v:skin(u,v,.66),a,z-1.6,w,2.9,(.065,.047,.031),21+i)
        m.tube([skin(a+da,z-d,.69) for da,d in
                [(0,0),(.03,2),(-.015,l*.7),(.01,l)]],[w*6,w*5,w*2,.035],OIL,7)
    m.box((-3.6,-10.8,38),(3.6,-9.3,46),DARK)
    m.box((-3.37,-11,38.4),(3.37,-10.7,45.7),LIGHT)
    for s in [-1,1]:
        for z in (39.2,44.8):
            bolt(m,(s*2.63,-11,z),(0,-1,0),.45,PALE)
        m.tube([skin(1.41+s*.32,z,.88) for z in (23,59)],.46,DARK)
    for z in range(26,61,6):
        m.tube([skin(a,z,1.06) for a in (1.07,1.4,1.75)],.68,BROWN)
    # Independent octagonal lamp ring. The lamps are tarnished, unlit glass.
    start=len(m.v)
    for z in (62,72.4):
        drum(m,z,10.72,.65,DARK,8)
    for i in range(8):
        a=i*pi/4
        m.tube([(r*sin(a),-r*cos(a),67.3) for r in (9.5,10.32,10.53)],
               [2.48,2.43,0],DARK,16)
        m.tube([(r*sin(a),-r*cos(a),67.3) for r in (10.29,10.73,11.02)],
               [1.87,1.67,0],(.204,.161,.112),16)
        for k in range(4):
            u=-3.3+k*2.2
            scar(m,lambda x,z:(10*sin(a)+x*cos(a),-10*cos(a)+x*sin(a),z),
                 u,71.66,.93,.94,RUST if k%2 else IRON,k+i)
    a=-max(0,stage-5)*pi/24
    m.bind_ring={}
    offsets=np.cumsum([0]+[len(v) for v in m.v])
    for j in list(range(lo,hi))+list(range(start,len(m.v))):
        v=m.v[j]
        m.bind_ring.update(enumerate(v.copy(),int(offsets[j])))
        x,y=v[:,:2].T.copy()
        v[:,0]=x*cos(a)-y*sin(a)
        v[:,1]=x*sin(a)+y*cos(a)
    for s in [-1,1]:
        for i in range(9):
            scar(m,lambda x,z:(x,-6.03,z),s*(4.8-i*.53),74+i%3*.56,.81,1.48,
                 IRON if i%3 else RUST,i)
        for j in range(6):
            scar(m,lambda y,z:(6.03,y,z),s*(4.4-j*.67),85-j%3,.8,1.4,DARK,j)
    for i in range(16):
        a=pi*i/8
        r=5.72/max(abs(cos(a)),abs(sin(a)))
        if i%4==2: r-=.7
        scar(m,lambda x,y:(x,y,86.04),r*cos(a),r*sin(a),.8,.57,
             PALE if i%3 else RUST,i)
    for i in range(7):
        scar(m,lambda x,z:(x,-6.06,z),-4.52+1.4*i,85.6-.45*sin(i),.93,.77,IRON,14+i)
        scar(m,lambda x,z:(x,-6.08,z),4.76-.46*sin(i),75+1.51*i,.62,1.29,
             RUST if i%2 else DARK,i)
    # Bent replacement cheek on the cap. Keep oxidation close to its lip.
    cheek=[(-4.9,77),(-1.2,77.4),(.38,79),(-.54,85.5),(-4.9,85.7)]
    slab(m,[(x,-6.12,z) for x,z in cheek],(0,.18,0),(.029,.086,.211))
    m.tube([(x,-6.16,z) for x,z in cheek],.23,DARK,6)
    for i,(x,z) in enumerate([(-4.4,84.8),(-1.1,78.8),(4.27,82)]):
        scar(m,lambda u,v:(u,-6.23,v),x,z,1.52,1.77,(.225,.169,.127),i+62)
        bolt(m,(x,-6.24,z),(0,-1,0),.48,IRON)
    for z,r in [(86,3.68),(90,3.31),(98,3.12),(105,2.68)]:
        if stage!=4:
            drum(m,z,r,.84,IRON,16)
    for s in [-1,1]:
        x=s*11
        m.tube([(x,-3,12),(x,-3,28),(s*9,-3,35)],1.24,PALE)
        for z in (14,29):
            bolt(m,(x,-3.94,z),(0,-1,0),1.18,IRON)
    # A slack heavy chain and the rubber return hose.
    for i,t in enumerate(np.linspace(-1,1,15)):
        x=10*t
        y=-14.3+6*t*t
        z=10.1+5*t*t
        m.tube([(x+1.31*cos(a),y+.68*sin(a)*(i%2),z+(.84-.55*(i%2))*sin(a)) for a in np.linspace(0,2*pi,13)],
               .34,BROWN if i%2 else IRON,7)
    m.tube([(10,-8,15),(14,-8,13),(16,-3,11),(15,6,13),(10,9,17)],1.06,OIL)
    for j,c in enumerate([(.147,.112,.051),(.286,.071,.03)]):
        x=12.3+j*4.7
        m.box((x-2.24,5,10),(x+2.24,11,18),c)
        m.tube([(x-1.35,8,18),(x-1.35,8,19.32),(x+1.35,8,19.32),(x+1.35,8,18)],.42,c)
        m.box((x-.55,4.8,10),(x+.55,11.2,18.12),DARK)
        bolt(m,(x,4.74,14),(0,-1,0),.72,RUST)
    if stage==4:
        for a,z,r in [(.36,37,3.1),(.59,42,1.91),(-.37,25,2)]:
            scar(m,lambda u,v:skin(u,v,.93),a,z,r*.1,r,OIL,int(z))

def pack():
    sheet = load(PATH+'render.png',vivid=1.1,contrast=1.12,blue=1.42)
    y,x = np.mgrid[:CH*4,:CW*4]/4
    x -= AX
    y -= AY
    rng = np.random.default_rng(75)
    # The original deployed base includes a broken oval of churned earth.
    r = np.hypot((x+3)/47,(y-22)/31)
    rough = rng.normal(size=r.shape)*.52
    for step in (5,13,23):
        noise=rng.normal(size=(1+len(r)//step,1+r.shape[1]//step))
        patch=noise.repeat(step,0).repeat(step,1)[:len(r),:r.shape[1]]
        rough+=sum(np.roll(patch,(i,i//2),(0,1)) for i in range(-step//2,step//2))/step*.63
    earth = np.clip((1-r+.043*rough)*4,0,.87)
    soil = np.clip(np.array([39,61,84])+rough[...,None]*13,0,255)
    for k in range(9):
        c = sheet[:,k*CW*4:(k+1)*CW*4]
        # Fade isolated shadow catcher noise well outside the footprint.
        fade = np.clip(np.minimum.reduce([x+53,74-x,y+62,60-y])/3,0,1)
        c[:,:,:4] = np.round(c[:,:,:4]*fade[...,None])
        if k >= 5:
            # Same origin as the tower. Retain the revolving signal band only.
            c[(abs(x)>11.5)|(y < -38)|(y > -17)] = 0
        elif k in (3,4):
            a = earth*fade*(1-c[...,3]/255)
            c[...,:3] = np.round(c[...,:3]+soil*a[...,None])
            c[...,3] = np.round(c[...,3]+255*a)
    p = Pack()
    for t,seq in TABLES.items():
        for i,k in enumerate(seq):
            p.add('drillrig',75,t,8,i,sheet,k,0,(CW,CH),(AX,AY))
    p.save('drillrig')


def check():
    data = open(K.R+'bin/HD/drillrig.hds','rb').read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',data)
    assert (magic,version,scale)==(b'KHDS',1,4)
    records = {}
    for j in range(count):
        v,w,h,m,x,y,cw,ch,o = struct.unpack_from('<4I4iI',data,20+36*j)
        px = np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask = np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4)
        print(j,x,y,cw,ch,'team',np.count_nonzero(mask>128))
        records[v,w,h,m] = x,y,px
    used = set()
    def tile(t,f,old=False):
        img = np.full((124,130,3),(204,167,113),np.uint8)
        if old:
            original(img,54,62,t,f)
        img = img.repeat(4,0).repeat(4,1)
        if old:
            return img
        for table,i in ([(396,0),(t,f)] if t==268 else [(t,f)]):
            ox,oy,a,im = frame(table,i)
            w,h,v = K.raw_hash(L,im)
            key = v,w,h,L.u(im+4)&1
            used.add(key)
            x,y,px = records[key]
            x += (54-ox)*4
            y += (62-oy)*4
            dst = img[y:y+len(px),x:x+px.shape[1]]
            assert dst.shape[:2]==px.shape[:2], (t,f,x,y,px.shape)
            dst[:] = np.round(px[...,2::-1]+dst*(1-px[...,3:]/255)).clip(0,255)
        return img
    def half(a):
        return a.reshape(248,2,260,2,3).mean((1,3)).astype(np.uint8)
    left = np.vstack([np.hstack([tile(t,0,True),tile(t,0)]) for t in (396,332)])
    right = np.vstack([np.hstack([half(tile(460,i+j)) for j in range(2)]) for i in range(0,8,2)])
    lamps = [tile(268,i) for i in range(6)]
    result = np.vstack([np.hstack([left,right]),np.hstack(list(map(half,lamps))),
                        np.hstack([a[62:230,86:346] for a in lamps])])
    assert np.array_equal(tile(492,0),tile(396,0))
    assert used==set(records)
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())


def compare():
    import subprocess
    old=OUT+'/queue/drillrig-v3.hds'
    if not os.path.exists(old):
        old=PATH+'pass1.hds'
    if not os.path.exists(old):
        return
    def row(path):
        b=open(path,'rb').read()
        cells=[]
        for j in range(5):
            v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',b,20+36*j)
            ox,oy,_,im=frame(460,j*2) if j<4 else frame(332,0)
            assert K.raw_hash(L,im)==(w,h,v)
            a=np.full((496,520,3),(204,167,113),np.uint8)
            x+=(54-ox)*4
            y+=(62-oy)*4
            dst=a[y:y+ch,x:x+cw]
            p=np.frombuffer(b,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
            dst[:]=np.clip(p[...,2::-1]+dst*(1-p[...,3:]/255),0,255)
            cells.append(a)
        return cells
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    base=np.full((124,650,3),(204,167,113),np.uint8)
    for i in range(5):
        original(base,54+130*i,62,*((460,i*2) if i<4 else (332,0)))
    prev=row(old)
    new=row(K.R+'bin/HD/drillrig.hds')
    rows=np.vstack([half(np.hstack(p)) for p in (prev,new)])
    jpg('states',np.vstack([base.repeat(2,0).repeat(2,1),rows]),'states')
    large=np.vstack([np.hstack([new[i][:,:496] for i in pair]) for pair in [(0,2),(3,4)]])
    large=large.repeat(2,0).repeat(2,1)
    left=np.full_like(large,(204,167,113))
    subprocess.run(['sips','-Z','1980','-s','format','bmp',DESIGN+'gameview.png','--out',PATH+'ref.bmp'],check=True)
    b=open(PATH+'ref.bmp','rb').read()
    w,h=struct.unpack_from('<ii',b,18)
    ref=np.frombuffer(b,np.uint8,abs(h)*w*3,struct.unpack_from('<I',b,10)[0]).reshape(abs(h),w,3)[:,:,::-1]
    left[:abs(h),:w]=ref[::-1] if h>0 else ref
    left[1400:1896,342:1642]=rows
    jpg('wasteland',np.hstack([left,large]),'wasteland')

if __name__=='__main__' and STEP in ('block','preview','render'):
    draw()
if __name__=='__main__' and STEP in ('pack','render','check'):
    if STEP!='check': pack()
    check()
    import subprocess
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',
                    PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)

    compare()
