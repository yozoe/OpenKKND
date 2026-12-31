"""Survivors repair bay. Run reference/check with Python, block/preview/pass2/render/pack with queued Blender."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'repair_bay'
DESIGN = K.R+'art/design/'+NAME+'/'
L = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
BASE = L.tab('MOBD')[56]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)
STEP = sys.argv[-1]


def frame(t,f):
    p = L.u(L.u(BASE+t)+4+4*f)
    ox,oy = struct.unpack_from('<ii',L.d,p)
    im = L.u(p+12)
    w,h,px,flags,_ = L.sprite(im)
    return ox,oy,np.frombuffer(px,np.uint8).reshape(h,w),im


def original(canvas,x,y,t,f):
    ox,oy,a,_ = frame(t,f)
    dst = canvas[y-oy:y-oy+len(a),x-ox:x-ox+a.shape[1]]
    dst[a>0] = PAL[a[a>0]]


# UnitStat lookup bases 448/384/576 and DockPoint 320 use slot 8.
# Construction uses three consecutive entries starting at 512. Its first
# ten frames share a picture, and HdEffects advances on image changes.
# Cell 3 is idle, 4 damaged, 5 placement, 6 through 11 the robot poses.
TABLES={512:[0]*10,516:[1],520:[2],480:[3],416:[4],608:[5],
        352:[6,7,8,9,10,11,10,9,10,11,10,9,10,11,10,9,8,7,6]}
unique=list(dict((k,(t,seq.index(k))) for t,seq in TABLES.items() for k in seq).values())
if STEP=='reference':
    pic=np.full((4*146,3*144,3),171,np.uint8).repeat(6,0).repeat(6,1)
    for i,(t,f) in enumerate(unique):
        ox,oy,a,im=frame(t,f)
        print(t,f,ox,oy,a.shape)
        x,y=i%3*144,i//3*146
        tile=np.full((132,144,3),171,np.uint8)
        original(tile,68,60,t,f)
        pic[y*6:(y+132)*6,x*6:(x+144)*6]=tile.repeat(6,0).repeat(6,1)
        for j,c in enumerate('%d / %d'%(t,f)):
            if c==' ':continue
            bits=[0x7b6f,0x2492,0x73e7,0x73cf,0x5bc9,0x79cf,0x79ef,0x7249,0x7bef,0x7bcf,0x1294][10 if c=='/' else int(c)]
            for b in range(15):
                if bits&(1<<(14-b)):
                    u,v=x*6+40+j*32+b%3*8,(y+134)*6+b//3*8
                    pic[v:v+8,u:u+8]=25
    K.png(DESIGN+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

if STEP=='check':
    OUT=K.R+'art/prototype/out'
else:
    from common import *
    from hdpack import Pack,load
    from math import sin,cos,pi
    V=Vector
CW,CH,AX,AY=160,152,74,70
PATH=OUT+'/repair_bay_'
FX=[]
# Local deck coordinates fitted to the stripe endpoints and roof corners.
def project(x,y,z):
    return (7+.9*x+.54*y,11+.29*x-.54*y-CE*z)

def build(k,col):
    rng=np.random.default_rng(56)
    edge_rng=np.random.default_rng(352)
    blue=material('cobalt',(.017,.066,.265),.68,.26,.34,2.5,.07)
    trim=material('blue trim',(.034,.104,.36),.66,.26,.20,2,.05)
    faded=material('faded',(.068,.137,.324),.71,.25,.24,2,.05)
    navy=material('navy',(.011,.034,.145),.7,.27,.23,2,.05)
    salvage=material('washed cobalt',(.095,.157,.249),.78,.22,.38,3,.11)
    deep=material('old enamel',(.006,.023,.103),.75,.22,.42,3,.1)
    marine=material('replacement panel',(.009,.073,.339),.73,.17,.42,3,.11)
    bare=material('abraded alloy',(.215,.158,.107),.66,.36,.51,4,.12)
    grime=material('track dirt',(.085,.045,.026),.85,.09,.45,3,.1)
    rail=material('rail enamel',(.224,.011,.004),.79,.16,.58,3,.1)
    wear=np.random.default_rng(1038)
    # The stacked steel sheets expose darker primer underneath chipped edges.
    primer=material('undercoat',(.007,.018,.061),.81,.23,.34,4,.14)
    scuff=material('frosted enamel',(.096,.186,.365),.68,.19,.44,4,.16)
    iron=material('cast',(.078,.074,.071),.55,.47,.44)
    steel=material('steel',(.259,.242,.222),.52,.39,.38,3)
    rim=material('rim',(.32,.305,.28),.52,.41)
    deck=material('plate',(.285,.269,.252),.92,.02,.58,2)
    dark=material('seal',(.013,.012,.011),.78)
    oil=material('oil',(.048,.036,.028),.38)
    oxide=material('rust',(.19,.064,.022),.78)
    dust=material('earth',(.22,.14,.08))
    red=material('stripe',(.39,.014,.004),.68,.1,.19,2,.035)
    yellow=material('yellow',(.65,.32,.012),.55,.22)
    copper=material('bronze',(.38,.175,.083),.46,.4)
    glass=material('glass',(.12,.28,.42),.44,.12,.27,2)
    amber=material('amber',(1,.28,.005))
    for m,c in [(glass,(.165,.365,.49,1)),(amber,(1,.25,.01,1))]:
        bs=m.node_tree.nodes['Principled BSDF']
        bs.inputs['Emission Color'].default_value=c
        bs.inputs['Emission Strength'].default_value=.64
    # World-scale mottling, anchored to each cell, with broad oxide islands.
    for mat in (deck,steel):
        if mat.get("worn"): continue
        mat["worn"]=True
        nt=mat.node_tree
        def node(t): return nt.nodes.new("ShaderNode"+t)
        origin=node("TexCoord")
        tex=node("TexNoise")
        tex.inputs["Scale"].default_value=3.3 if mat!=deck else 2.1
        tex.inputs["Detail"].default_value=3.1
        nt.links.new(origin.outputs["Object"],tex.inputs[0])
        ramp=node("ValToRGB")
        stops=ramp.color_ramp.elements
        stops[0].position=.315
        stops[0].color=(.39,.31,.23,1) if mat==steel else (.21,.16,.12,1)
        stops[1].position=.61
        stops[1].color=(1,1,1,1)
        mid=stops.new(.45)
        mid.color=(.71,.65,.57,1)
        nt.links.new(tex.outputs[0],ramp.inputs[0])
        base=nt.nodes["Principled BSDF"].inputs["Base Color"]
        mix=node("VectorMath")
        mix.operation='MULTIPLY'
        nt.links.new(base.links[0].from_socket,mix.inputs[0])
        nt.links.new(ramp.outputs[0],mix.inputs[1])
        nt.links.new(mix.outputs[0],base)
        bp=nt.nodes.get("Bump")
        if bp:
            nt.links.new(tex.outputs[0],bp.inputs["Height"])
            bp.inputs["Strength"].default_value=.26
            bp.inputs["Distance"].default_value=.042
    # Transform local points to the fixed orthographic camera.
    def point(p):
        x,y,z=p
        if k>=6 or preview_arm:
            sx,sy=x,-y*SE-z*CE
            if preview_arm:
                sx,sy=-.7*sx+7,sy+15
        else:
            if z>=51: z+=2
            sx,sy=project(x,y,z)
        return ground(CW*col+AX+sx,AY+sy,z*PX)
    pieces = {}

    def mesh(v,f,m,b=.13):
        verts,faces = pieces.setdefault((m,b),([],[]))
        start = len(verts)
        verts.extend(point(p) for p in v)
        faces.extend(tuple(start+i for i in face) for face in f)

    def loft(loops,m,b=.13):
        n = len(loops[0])
        end = n*(len(loops)-1)
        faces = [tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c = j+i,j+(i+1)%n
                faces.append((a,c,c+n,a+n))
        mesh(sum(loops,[]),faces,m,b)

    def prism(p,z,h,m,b=.13):
        loft([[(x,y,t) for x,y in p] for t in (z,z+h)],m,b)

    def box(x,y,z,w,l,h,m,b=.13):
        prism([(x+i*w/2,y+j*l/2) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],z,h,m,b)

    def tube(a,c,r,m,n=14,b=.09):
        a,c = V(a),V(c)
        rot = (c-a).to_track_quat('Z','Y').to_matrix()
        dirs = [rot @ V((cos(2*pi*i/n),sin(2*pi*i/n),0)) for i in range(n)]
        loft([[p+d*rad for d in dirs] for p,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m,b)

    def drum(z,t,r,m,n=28,x=0,y=0):
        tube((x,y,z),(x,y,t),r,m,n)

    def spot(x,y,z,w,l,m):
        pts=[]
        for j in range(13):
            a=2*pi*j/13
            r=rng.uniform(.23,.62)
            pts.append((x+w*r*cos(a),y+l*r*sin(a),z))
        mesh(pts,[tuple(range(13))],m,0)

    # Nested ragged strips follow the physical lip of a plate. Keep this
    # generator separate so repainting cannot move the slab fractures.
    def strip(pt,length,width,layers):
        profile=wear.uniform(.38,1.2,11)
        profile[[0,-1]]=.08
        for j,(m,factor) in enumerate(layers):
            vs=[]
            for i,d in enumerate(profile):
                u=length*i/10
                vs.extend([pt(u,v,.013*j) for v in (0,width*d*factor)])
            mesh(vs,[(i,i+2,i+3,i+1) for i in range(0,20,2)],m,0)

    abrasion=[(grime,1),(bare,.78),(steel,.38)]
    def panel(x,y,z,w,l,m):
        box(x,y,z,w,l,.27,primer,.08)
        box(x,y,z+.23,w-.24,l-.24,.25,m,.09)
        for i in (-1,1):
            for j in (-1,1):
                drum(z+.45,z+.67,.39,steel if m!=deck else iron,6,x+i*(w/2-1),y+j*(l/2-1))
        for sign in (-1,1):
            for swap in (True,False):
                span=l if swap else w
                length=wear.uniform(2.1,3.8)
                start=wear.uniform(-span/2+.25,span/2-length-.25)
                def lip(u,v,d):
                    a=start+u
                    b=sign*((w if swap else l)/2-.2-v)
                    return (x+b,y+a,z+.57+d) if swap else (x+a,y+b,z+.57+d)
                strip(lip,length,wear.uniform(.82,1.52),abrasion)
        # Intermittent edge scrapes. Each forms one continuous strip with
        # a dark undercoat and a narrow polished patch on its outer lip.
        for sign in (-1,1):
            vertical=l>w or x<-30
            span=(l if vertical else w)
            along=rng.uniform(-.19,.19)*span
            length=min(span*.57,rng.uniform(2.6,4.3))
            profile=np.sin(np.linspace(0,pi,12))*edge_rng.uniform(.24,1.32,12)
            for depth,dz,metal in [(1.93,.49,primer),(1.55,.51,grime),(1.08,.535,bare),(.76,.56,steel)]:
                pts=[]
                for i,d in enumerate(profile):
                    u=along+length*(i/(len(profile)-1)-.5)
                    v=sign*((w if vertical else l)/2-.24-d*depth)
                    pts.append((x+v,y+u,z+dz) if vertical else (x+u,y+v,z+dz))
                mesh(pts,[tuple(range(len(pts)))],metal,0)
        # One scuffed corner and an intermittent strip of exposed metal.
        for j in range(2 if x < -30 else 1):
            sx,sy=rng.choice([-1,1],2)
            u=x+sx*(w/2-1.5)
            v=y+sy*(l/2-1.25)
            # Extend the chip only towards the interior of the panel.
            spot(u-sx*.39,v-sy*.44,z+.49,4.25,3.65,primer)
            spot(u,v,z+.51,3.7,2.8,oxide)
            spot(u,v,z+.54,3.1,2.2,steel)
            if x < -30:
                spot(u,v-sy*2.5,z+.51,1.7,4.7,iron)
                spot(u,v-sy*2.4,z+.54,1.5,3.9,steel)

    def skin(x,y,z,w,h,m,side=False):
        # Upright salvaged plates. Local u runs along the wall, v upwards.
        def pt(u,v,d):
            return (x+d,y+u,z+v) if side else (x+u,y-d,z+v)
        box(x,y,z,.66 if side else w,w if side else .66,h,m,.21)
        for i in (-1,1):
            for j in (1,h-1):
                u=i*(w/2-.93)
                tube(pt(u,j,.28),pt(u,j,.66),.42,steel,6)
                if j>1:
                    mesh([pt(u-.45,j,.35),pt(u+.44,j,.35),pt(u+.1,j-rng.uniform(2,5),.35)],[(0,1,2)],oxide,0)
                    run=min(h-1.6,wear.uniform(3.4,7.2))
                    strip(lambda a,b,d: pt(u-.56+b,j-a,.37+d),run,1.28,
                          [(oxide,1),(grime,.51)])
        strip(lambda a,b,d: pt(-w/2+.28+a,h-.33-b,.42+d),
              min(w-.6,wear.uniform(2.8,4.4)),1.3,abrasion)
        if w>9:
            strip(lambda a,b,d: pt(w/2-.32-b,h-.42-a,.43+d),
                  3.75,1.26,abrasion)
        if z<2:
            strip(lambda a,b,d: pt(-w/2+.24+a,.25+b,.4+d),w-.48,h*.22,
                  [(grime,1),(dust,.57)])
        # A folded flange catches light along the top of each upright panel.
        for d,mat,v in [(.36,primer,h-.65),(.4,scuff,h-.27)]:
            pts=[pt(u,v+dv,d) for u,dv in [(-w/2+.38,0),(w*.18,.04),(w/2-.4,0),
                                          (w/2-.4,.21),(-w/2+.38,.21)]]
            mesh(pts,[tuple(range(5))],mat,0)
        end=rng.choice([-1,1])
        u=end*(w/2-.46)
        mesh([pt(u-end*a,h-b,.36) for a,b in
              [(0,.4),(2.9,.4),(2.2,.87),(1,.83),(.48,2.3),(0,2.7)]],
             [tuple(range(6))],steel,0)
        if z<2:
            for i in (-1,1):
                u=i*(w/2-.6)
                mesh([pt(u-i*a,b,.37) for a,b in
                      [(0,.35),(3.8,.35),(2,.8),(.95,.69),(0,2.2)]],
                     [tuple(range(5))],dust,0)

    def vent(x,y,z,w,l):
        box(x,y,z,w,l,.47,iron)
        box(x,y,z+.44,w-1,l-1,.22,dark)
        for v in np.arange(1.5,l-1,1.45):
            box(x,y-l/2+v,z+.66,w-1.5,.5,.38,steel,.08)

    def grille(x,y,z,w,h):
        box(x,y,z,w,.5,h,iron)
        box(x,y-.32,z+.55,w-1,.3,h-1,dark)
        for t in np.arange(1,h-.8,1.8):
            box(x,y-.65,z+t,w-1.5,.55,.57,steel)

    def weather_side(x,y,z,l,h):
        for f in (.08,.55,.81):
            strip(lambda a,b,d:(x+d,y+l*f+a,z-.25-b),min(l*.17,3.7),1.46,abrasion)
        for f in (.14,.74):
            v=y+l*f
            tube((x-.16,v,z-1.6),(x+.22,v,z-1.6),.45,steel,6)
            strip(lambda a,b,d:(x+d,v-.56+b,z-1.62-a),h*.61,1.22,[(oxide,1),(grime,.46)])

    def tower():
        box(-10,23.5,0,40,26,22,deep,.65)
        box(-10,9,0,39.6,3.6,3.1,iron,.32)
        for x in (-24,-10,4):
            box(x,10.45,1,11,.45,20,trim)
            box(x,10.15,2,10.6,.4,18,blue)
        def rect(w,l,z):
            return [(-10+i*w/2,23.5+j*l/2,z) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        loft([rect(40,26,22),rect(29,18,32)],marine,.38)
        for a,b,c,d in [(-29,-19,-23.8,-18),(-18,-2,-17,-3),(-1,9,-2,3.8)]:
            mesh([(a,10.15,22.5),(b,10.15,22.5),(d,14.1,31.6),(c,14.1,31.6)],[(0,1,2,3)],glass,0)
        for x,u in [(-29.5,-24),(-18.5,-17.5),(-1.5,-2.5),(9.5,4)]:
            tube((x,10,22),(u,14,32),.57,trim)
        box(-10,23.5,32,26,17,20,marine,.5)
        box(-10,14.6,32,28,1,1,iron)
        skin(-11,14.7,34,10,11,faded)
        for x in (-21,-1):
            skin(x,14.68,34,6,11,blue if x< -5 else navy)
        grille(0,14,35,6,8)
        # Open mouth with a recessed liner and separate blue fascia.
        box(-10,25,51,39.6,21,8.6,navy,.38)
        weather_side(9.82,14.5,59.6,21,8.6)
        weather_side(3.02,15,50.7,17,16)
        weather_side(10.02,10.5,22,26,18)
        box(-10,14,51.4,38,1,7.7,dark)
        for z in (51,58.6):
            box(-10,12,z,39.6,4.8,1,trim)
        for x in (-28.7,-10,8.7):
            box(x,12,51,2.15,5,8.6,blue,.31)
        for x,w,ys in [(-23.3,12.4,[10.8,22,35]),(-9.2,15,[10.8,27,35]),(3.7,10,[10.8,19,35])]:
            for j,(a,b) in enumerate(zip(ys,ys[1:])):
                panel(x,(a+b)/2,59.6,w,b-a-.45,{-23.3:(marine,deep),-9.2:(deep,faded),3.7:(salvage,marine)}[x][j])
        panel(-24,30,60.12,10,8,salvage)
        panel(3,15,60.14,7,7,bare)
        for u in (-29,-17,-10,4):
            strip(lambda a,b,d:(u+a,9.58-d,59.45-b),3.35,.94,abrasion)
        for u in (-27,-12,4):
            strip(lambda a,b,d:(u+a,9.58-d,51.85-b),3.08,.78,abrasion)
        for x in (-28.5,8.6):
            for y in (12,33):
                drum(60.1,60.9,.96,iron,10,x,y)
                drum(60.9,61.2,.52,rim,6,x,y)
        for x,u in [(-29,-24),(-18.5,-17.5),(-1.5,-2.5),(9,4)]:
            tube((x,9.74,22),(u,13.78,32),.47,steel)
        for z,y,w in [(22,9.82,38),(32,13.87,29)]:
            tube((-10-w/2,y,z),(-10+w/2,y,z),.48,steel)
        for x in (-24,-10,4):
            skin(x,9.8,12,12,9.6,{-24:deep,-10:marine,4:salvage}[x])

    def walls():
        box(1,5,0,60.2,10,12.97,blue,.45)
        for idx,x in enumerate((-21.5,-6.5,8.5,23.5)):
            panel(x,5,13,14.5,9.65,[marine,salvage,deep,marine][idx])
            skin(x,-.18,.4,14.53,12.4,[deep,marine,faded,navy][idx])
        for x in range(-23,-13,2):
            box(x,-1,3,1.36,3,10,steel,.3)
            box(x,1,13,1.36,6.6,1.35,steel)

        for x,w,start,end,h in [(-36.5,15,-32,10,19),(36,10,-43,7,13)]:
            box(x,(start+end)/2,0,w,end-start,h,blue,.62)
            skin(x,start,1,w-.3,h-1,salvage if x<0 else marine)
            for i in range(3):
                l=(end-start)/3
                if x>0: panel(x,start+(i+.5)*l,h,w-.35,l-.48,[marine,deep,salvage][i])
                skin(x+w/2,start+(i+.5)*l,.3,l-.52,h-.63,[navy,salvage,marine][i],True)
            strip(lambda a,b,d:(x-w/2+.5+a,start-.36-d,1.22+b),w-1,3.7,
                  [(grime,1),(dust,.53)])
            for i in range(14):
                u=x+w/2
                v=rng.uniform(start+1,end-1)
                tube((u-.15,v,1.5),(u+.1,v,1.5),rng.uniform(.4,1.4),dust,6,0)
        for x,z in [(-40,25),(-32.5,20)]:
            for y in (-21.5,-.3):
                paint=[salvage,deep,marine,navy][(x>-35)*2+(y>-10)]
                box(x,y,18,7.35,20.45,z-17,paint,.73)
                weather_side(x+3.69,y-10,z+.8,20,z-17)
                if y<-10:
                    skin(x,-31.63,18.7,6.9,z-18,paint)
                panel(x,y,z+1,7.05,20,paint)

    def floor():
        # Keep the original fractured slab profile independent of paint edits.
        rng.bit_generator.state=np.random.PCG64(56).advance(14489).state
        # Cast slabs with fractured front edges and rusty exposed rebar.
        for x,w in [(-20.4,15.4),(2.25,18.5),(25.5,14.3)]:
            for i in range(4):
                back=-13.75*i-.1
                front=back-13.53
                left=x-w/2+.1
                right=x+w/2-.1
                poly=[]
                for u in np.linspace(left,right,20):
                    d=rng.uniform(-.1,.1)
                    if i==3:
                        d=rng.uniform(-.8,1.1)+max(0,3-abs(u-x-2))
                    poly.append((u,front+d))
                prism(poly+[(right,back),(left,back)],0,2.48,deck,.085)
                for j in range(14):
                    spot(rng.uniform(left,right),rng.uniform(front+3,back),2.5,rng.uniform(.6,3),rng.uniform(.4,2),steel if j%3 else iron)
                if i==3:
                    for u in (x+1,x+3):
                        tube((u,-51,1.4),(u,-55,1.4),.28,oxide)
                        tube((u,-55,1.4),(u,-55,.1),.28,iron)
        # On a rail top screen x+y = 18+1.19*x-CE*3.56.
        # Measured centre lines of the original are x+y=4 and 34.
        for x in (-9.65,14.95):
            for i in range(4):
                y=-7.4-i*14.8
                box(x,y,0,6.15,14.73,3.56,deck if k==2 else rail,.22)
                if k>2 and i in (0,3):
                    sign=1 if i==0 else -1
                    for u in (-2,1.7):
                        spot(x+u,y+sign*6.7,3.59,2.25,1.35,oil)
            if k>2:
                for y,sign in [(-58.9,1),(-30.8 if x<0 else -27.4,-1)]:
                    strip(lambda a,b,d:(x-2.84+a,y+sign*b,3.61+d),4.97 if y<-50 else 4.25,
                          4.2 if y<-50 else 3.2,[(grime,1),(bare,.63),(steel,.31)])
                for u,v in [(-2.2,-58.7),(.84,-56),(-1.6,-34 if x<0 else -30),(.47,-33)]:
                    strip(lambda a,b,d:(x+u+b,v+a,3.66+d),wear.uniform(4,7),1.12,
                          [(grime,1),(bare,.56)])
                strip(lambda a,b,d:(x-2.82+a,-59.18-d,3.37-b),5.64,2.6,abrasion)
        stain=material('old lubricant',(.146,.119,.096),.48,.06,.24)
        spot(1,-20,2.53,7,4.6,stain)
        spot(4,-22,2.54,2,3,stain)
        for x,y in [(-4,-27.6),(26,-13.8),(-16,-41.4)]:
            p=(x,y,2.51)
            for i in range(5):
                q=(p[0]+rng.uniform(-.8,1.4),p[1]-1,2.51)
                tube(p,q,.135,iron,5,0)
                p=q
        for y in (15,21,27):
            tube((9,y,17),(19,y,17),2.42,rim)
            tube((10,y,17),(11.5,y,17),3.1,iron)
            rings=[]
            for a in np.linspace(0,pi/2,16):
                q=(19+4*sin(a),y,13+4*cos(a))
                rings.append([(q[0]+sin(a)*2.46*sin(t),y+2.46*cos(t),q[2]+cos(a)*2.46*sin(t)) for t in np.arange(32)*pi/16])
            loft(rings,rim,0)
            drum(0,13.6,2.45,rim,20,23,y)
            drum(11,12,2.61,iron,20,23,y)
            drum(0,3,3.1,oxide,16,23,y)

    def tanks():
        def bulb(x,y,z,r,l,side):
            loops=[]
            for t in np.linspace(0,pi/2,18):
                q=l*sin(t)
                rad=r*max(.008,cos(t)**.74)
                ring=[]
                for i in range(40):
                    a=i*pi/20
                    u,v=rad*cos(a),rad*sin(a)
                    ring.append((x+q,y+u,z+v) if side else (x+u,y-q,z+v))
                loops.append(ring)
            loft(loops,steel,0)
            if side:
                p=(x,y-r,z)
                for ring in loops[1:]:
                    q=ring[20]
                    tube(p,q,.15,oxide,6,0)
                    p=q
        for y in (-34,-21,-8):
            tube((40,y,6),(43,y,6),5.95,iron)
            bulb(42,y,6,5.95,19.45,True)
        tube((-44,-26,5),(-46,-26,5),4,iron)
        bulb(-46,-26,5,4.54,6,False)
        bulb(-34,-32,5,4.25,8,False)
        for x in (34,37):
            box(x,-44,1,1.9,4,8,steel,.4)

    def damage():
        soot=material('scorched',(.042,.033,.029),.96)
        cavity=material('interior',(.0003,.0002,.0001),1)
        for x,y,z,r in [(-17,23,60.66,4.9),(2,25,60.34,3.2),(36,-20,13.57,3),
                        (-40,-18,26.6,2.6),(-2,-38,2.57,3.7)]:
            # Torn polygon with a scorched lip and unevenly folded sheet.
            rings=[[],[],[],[]]
            n=17
            for i in range(n):
                a=2*pi*i/n
                d=r*rng.uniform(.64,1.23)
                lift=max(0,sin(2*a+x))*rng.uniform(.4,2.15)
                for ring,scale,h in zip(rings,[rng.uniform(1.24,1.7),1.13,1,.83],[0,.05,lift+.1,.035]):
                    ring.append((x+d*cos(a)*scale,y+.86*d*sin(a)*scale,z+h))
            for j in range(3):
                for i in range(n):
                    u=(i+1)%n
                    m=soot if j==0 else (dark if j==2 else (steel if i in (1,2,8) else iron))
                    mesh([rings[j][i],rings[j][u],rings[j+1][u],rings[j+1][i]],[(0,1,2,3)],m,0)
            mesh(rings[-1],[tuple(range(n))],cavity,0)
        # Broken glazing and punctures follow the slope of the actual panels.
        for x,y,z,slope,r in [(-10,11.32,27,.43,3.5),(4,9.28,17,0,2.7),(0,-.65,10,0,2.8)]:
            def surface(dx,dz,offset=0):
                return (x+dx,y+slope*dz-offset,z+dz)
            outline=[(-1,.13),(-.72,-.18),(-.83,-.77),(-.37,-.71),(-.06,-1),
                     (.56,-.7),(.59,-.32),(.89,-.06),(.75,.58),(.24,.76),
                     (.09,.98),(-.47,.64),(-.85,.7)]
            for scale,offset,m in [(1.18,.02,iron),(1,.12,cavity)]:
                mesh([surface(u*r*scale,v*r*scale,offset) for u,v in outline],
                     [tuple(range(len(outline)))],m,0)
            for side in (-1,1):
                p=surface(side*r*.65,0,.16)
                for dx,dz in [(1,.3),(1.46,.21),(1.81,.69)]:
                    q=surface(side*r*dx,r*dz,.16)
                    tube(p,q,.14,dark,5,0)
                    p=q
        for y in (-34,-21,-8):
            for x in (48,53):
                drum(10.6,11.9,1.3,oil,7,x,y)
                drum(11.9,12,1,dark,6,x,y)

    def work():
        def fx(kind,p):
            FX.append('%s %.2f %.2f %d'%((kind,)+project(*p)+(k,)))
        a,b=(-36,-12) if k==1 else (-29,-15)
        for x in (41.5,46):
            for y in (a,b):
                drum(0,24,.63,yellow,12,x,y)
                for z in (0,10,18,23):
                    drum(z,z+1,.97,steel,10,x,y)
            for z in (10,18,23):
                tube((x,a,z),(x,b,z),.55,yellow)
            tube((x,a,2),(x,b,17),.55,yellow)
        for z in (10,18):
            box(43.75,(a+b)/2,z,5,b-a,1,steel)
            for y in range(a+1,b,2):
                box(43.75,y,z+1,4.4,.5,.22,iron)
        drum(23,29,.66,yellow,12,46,a)
        drum(28,29,1.55,iron,12,46,a)
        drum(29,31.4,1.22,amber,12,46,a)
        fx('lamp',(46,a,30))
        fx('weld',(31,1,13.48))
        fx('weld',(-39,-21.5,26.48))
        if k==1:
            fx('weld',(-13,-.51,9))
            for x in (29,34):
                drum(13,48,.87,yellow,12,x,4)
            for i in range(6):
                z=13+i*5.5
                tube((29,4,z),(34,4,z+5.5),.54,yellow)
                tube((29,4,z),(34,4,z),.54,steel)
            for z in (46,50):
                tube((10,4,z),(39,4,z),.72,yellow)
            for i in range(7):
                tube((10+i*4,4,46+4*(i%2)),(14+i*4,4,50-4*(i%2)),.53,yellow)
            box(37,4,45,5,5,6,iron)
            drum(33,46,.49,iron,10,12,4)
            box(12,4,32,3,3,3,yellow)
            for p,q in [((12,4,32),(13,4,29)),((13,4,29),(10,4,28)),((10,4,28),(9,4,30))]:
                tube(p,q,.62,iron)

    def robot(f):
        # Rigid links in planes parallel to the film. Their depth is independent
        # of bearing, so changing pose never stretches a cylinder or finger.
        def delta(angle,length):
            a=angle*pi/180
            return V((cos(a),-SE*sin(a),-CE*sin(a)))*length
        face=V((0,-CE,SE))
        plate=material('blackened steel',(.082,.076,.068),.7,.44,.56,4,.14)
        piston=material('worked steel',(.174,.159,.138),.52,.52,.38,3,.08)
        def hub(p,r):
            for d,l,s,m in [(-3,7,r,iron),(4,.7,r*.83,plate),(4.7,.45,r*.62,iron),(5.15,.3,r*.40,plate)]:
                tube(p+face*d,p+face*(d+l),s,m,24)
            for a in range(0,360,60):
                q=p+delta(a,r*.73)
                tube(q+face*4.6,q+face*5.1,.38,oxide,6)
        def link(a,b):
            u=(b-a).normalized()
            v=u.cross(face)
            length=(b-a).length
            tube(a,b,3.1,iron,16)
            tube(a+u*3,a+u*(length*.58),3.42,plate,16)
            tube(a+u*(length*.58),b-u*2,3.16,steel,16)
            tube(a+u*(length*.53),a+u*(length*.61),3.58,oxide,16)
            for sign in (-1,1):
                section=[(0,2.1),(3,1.65),(length-4,1.65),(length,2.1),
                         (length,4),(length-3,4.9),(4,5.32),(0,4.2)]
                if sign>0: section.reverse()
                loft([[a+u*t+v*(sign*d)+face*h for t,d in section]
                      for h in (-2.5,3.65)],plate if sign>0 else iron,.22)
                for t in (4,length-4):
                    q=a+u*t+sign*v*3.25+face*3.6
                    tube(q,q+face*.42,.56,iron,6)
        for j in (1,0):
            base=V((-40,-(22*CE-8)/SE,22))+delta(-39,9)*j-face*(11*j)
            elbow=base+delta([-78,-65,-52,-40,-40,-40][f],26)
            wrist=elbow+delta([60,52,46,49,49,49][f],18)
            link(base,elbow)
            link(elbow,wrist)
            hub(base,7.6)
            hub(elbow,5.5)
            hub(wrist,4.2)
            p=base
            for t in np.linspace(0,1,19)[1:]:
                q=base.lerp(elbow,t)+delta(-141,10*sin(pi*t))+face
                tube(p,q,.94,trim)
                p=q
            if j:
                for sign in (-1,1):
                    p=wrist+delta(0,sign*2)
                    q=p+delta(76-sign*[32,30,28,20,13,7][f],11)
                    e=q+delta(76+sign*31,10)
                    tube(p,q,(2.4,1.74),iron,9)
                    bend=q.lerp(e,.68)+delta(76+sign*31-90,sign*1.12)
                    tube(q,bend,(2.15,1.35),piston,9)
                    tube(bend,e,(1.39,.51),plate,9)
                    hub(q,1.8)
            else:
                q=wrist+delta([57,67,83,104,98,93][f],9)
                finger=[78,87,96,86,88,90][f]
                e=q+delta(finger,8.7)
                tube(wrist,q,2.8,iron,8)
                bend=q.lerp(e,.64)+delta(finger-90,-1.32)
                tube(q,bend,(2,1.34),piston,8)
                tube(bend,e,(1.39,.44),plate,8)
                hub(q,2.35)
                p=base+delta(36,9)
                tube(p-delta(0,3),p+delta(0,3),2.45,red,8)
                tube(p,p+face*3,1.57,red)
                tube(base+delta(6,5),p,1.5,iron)

    preview_arm=False
    if k>=6:
        robot(k-6)
    else:
        tower()
        if k: walls()
        if k>=2: floor()
        if k>=3: tanks()
        if k==5:
            preview_arm=True
            robot(0)
        if k==4: damage()
        if k in (1,2): work()
    for (mat,b), (verts,faces) in pieces.items():
        if STEP=='block': mat=material('block',(.32,.32,.32),var=0,bump=0)
        offset=V((col*CW*PX,0,0))
        obj = mesh_object(mat.name,[v-offset for v in verts],faces,mat,mat in (rim,steel) and b==0)
        obj.location=offset
        if b:
            mod = obj.modifiers.new('worn edge','BEVEL')
            mod.width,mod.segments,mod.harden_normals = b*PX,2,True

if STEP in ('block','preview','pass2','render'):
    sc=reset()
    short_shadows()
    stages=range(12)
    if STEP in ('block','preview'): stages=[3]
    if STEP=='pass2': stages=[3,4,9]
    for i,k in enumerate(stages): build(k,i)
    w=CW*len(stages)
    edge=(2 if STEP=='pass2' else 5)*CW*PX
    mesh_object('ground',[(-10,-40,0),(edge,-40,0),(edge,20,0),(-10,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,CH,4)
    render(sc,NAME+'_'+STEP+'.png',5 if STEP=="render" else 4,transparent=True)
    if STEP=='render':
        open(K.R+'bin/HD/repair_bay.fx','w').write('\n'.join(FX)+'\n')

def pack():
    img=load(PATH+'render.png',vivid=1.06,contrast=1.06,blue=1.32)
    cells=np.stack(np.split(img,12,axis=1))
    y,x=np.mgrid[:CH*4,:CW*4]/4
    x-=AX
    y-=AY
    rng=np.random.default_rng(56)
    noise=rng.normal(size=x.shape)
    grain=rng.normal(size=(CH,CW)).repeat(4,0).repeat(4,1)
    r=np.hypot((x-3)/65,(y-23-.1*x)/43)
    earth=np.clip((1-r+.034*noise+.036*grain+.04*np.sin(x*.19+y*.25))*4,0,.86)
    soil=np.clip(np.array([47,96,148])+(noise*9+grain*7+9*np.sin(.26*x+.38*y))[...,None],0,255)
    for k,c in enumerate(cells):
        # Preserve neutral steel in shadow, fully key the chipped cobalt panels.
        b,g,r=c[:,:,:3].astype(float).transpose(2,0,1)
        c[:,:,4]=np.rint(255*np.clip((b-g*.99-4)/14,0,1)*np.clip((b-r-5)/15,0,1))
        if k<=5:
            # Exclude the pale window band before compositing the stowed arm.
            # Its blue tint remains constant for all players.
            poly=[project(*p) for p in [(-29,10,22),(9,10,22),(4,14,32),(-24,14,32)]]
            inside=np.ones(x.shape,bool)
            for (a,b),(u,v) in zip(poly,poly[1:]+poly[:1]):
                inside &= (u-a)*(y-b)-(v-b)*(x-a)<=0
            c[inside,4]=0
        if k==5:
            # Placement includes both stowed tools. No catch plane or soil.
            arm=cells[6].astype(float)
            c[:,:,:4]=np.rint(arm[:,:,:4]+c[:,:,:4]*(1-arm[:,:,3:4]/255)).clip(0,255)
            c[:,:,4]=np.where(arm[:,:,3]>127,arm[:,:,4],c[:,:,4])
            c[:,:,:4]=np.rint(c[:,:,:4]*.5)
        if k<5:
            # Soften the ground shadow outside the wall and under the tanks.
            shadow=c[:,:,3]<245
            c[shadow,:4]=np.rint(c[shadow,:4]*.77)
            fade=np.clip(np.minimum.reduce([x+65,71-x,y+62,69-y])/4,0,1)
            c[:,:,:4]=np.rint(c[:,:,:4]*fade[...,None])
        if k in (3,4):
            a=earth*fade*(1-c[:,:,3]/255)
            c[:,:,:3]=np.rint(c[:,:,:3]+a[...,None]*soil)
            c[:,:,3]=np.rint(c[:,:,3]+255*a)
    # Preserve the approved silhouettes and robot exactly across Cycles runs.
    # A clean build without the previous pack can still render all 12 cells.
    baseline=PATH+'before3.hds'
    if not os.path.isfile(baseline) and os.path.isfile(K.R+'bin/HD/repair_bay.hds'):
        import shutil
        shutil.copyfile(K.R+'bin/HD/repair_bay.hds',baseline)
    if os.path.isfile(baseline):
        prev=open(baseline,'rb').read()
        for i,c in enumerate(cells):
            ox,oy,_,im=frame(*unique[i])
            w,h,key=K.raw_hash(L,im)
            v,ow,oh,mirror,dx,dy,cw,ch,o=struct.unpack_from('<4I4iI',prev,20+36*i)
            assert (v,ow,oh,mirror)==(key,w,h,L.u(im+4)&1)
            left,top=dx+4*(AX-ox),dy+4*(AY-oy)
            old=np.zeros_like(c)
            target=old[top:top+ch,left:left+cw]
            target[:,:,:4]=np.frombuffer(prev,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
            target[:,:,4]=np.frombuffer(prev,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
            if i>=6:
                c[:]=old
            else:
                boundary=(old[:,:,3]!=(128 if i==5 else 255)) | (c[:,:,3]!=old[:,:,3])
                c[boundary]=old[boundary]
    p=Pack()
    assert {o for o in L.h if BASE<=o<L.tab('MOBD')[57] and L.h[o]==b'TRPS'}=={frame(*tf)[3] for tf in unique}
    for t,seq in TABLES.items():
        assert L.u(BASE+t)+4+4*len(seq) not in L.ptr
        for f,k in enumerate(seq):
            assert frame(t,f)[3]==frame(*unique[k])[3]
            p.add(NAME,56,t,8,f,cells[k],0,0,(CW,CH),(AX,AY))
    p.save(NAME)


def check():
    raw=open(K.R+'bin/HD/repair_bay.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',raw)
    assert (magic,version,scale,count)==(b'KHDS',1,4,12)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',raw,20+36*i)
        px=np.frombuffer(raw,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(raw,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw)
        records[v,w,h,m]=x,y,px,mask
    baseline=PATH+'before3.hds'
    oldraw=open(baseline,'rb').read() if os.path.exists(baseline) else raw
    assert len(raw)<=len(oldraw)*1.3
    assert raw[:20]==oldraw[:20]
    for i in range(count):
        off=20+36*i
        assert raw[off:off+16]==oldraw[off:off+16]
        ax,ay,_,_=frame(*unique[i])
        for buf in (raw,oldraw):
            x,y,w,h,o=struct.unpack_from('<4iI',buf,off+16)
            assert 0<=x+4*(AX-ax)<=4*CW-w and 0<=y+4*(AY-ay)<=4*CH-h
        def payload(data):
            w,h,o=struct.unpack_from('<iiI',data,off+24)
            return data[o:o+w*h*5]
        print('changed',unique[i],payload(raw)!=payload(oldraw))
    def bounds(a,x,y,s):
        iy,ix=np.nonzero(a)
        return np.array([ix.min(),iy.min(),ix.max()+1,iy.max()+1])/s+[x,y,x,y]
    def tile(k,old=False,red=False,overlay=None):
        pic=np.full((CH,CW,3),(207,170,117),np.uint8)
        if old:
            original(pic,AX,AY,*unique[k])
            if overlay is not None: original(pic,AX,AY,*unique[overlay])
        pic=pic.repeat(4,0).repeat(4,1)
        if old: return pic
        for j in [k] if overlay is None else [k,overlay]:
            t,f=unique[j]
            ox,oy,a,im=frame(t,f)
            w,h,v=K.raw_hash(L,im)
            dx,dy,px,mask=records[v,w,h,L.u(im+4)&1]
            x,y=dx+4*(AX-ox),dy+4*(AY-oy)
            if overlay is None:
                keep=(a>0)&(a<=168)&((a<149)|(a>158)) if j in (3,4) else a>0
                orig=bounds(keep,-ox,-oy,1)
                hd=bounds(px[:,:,3]>(66 if j==5 else 251),x/4-AX,y/4-AY,4)
                print('BBOX' if abs(orig-hd).max()>2 else 'ok',t,f,orig,hd)
            rgb=px[:,:,2::-1].astype(int)
            alpha=px[:,:,3:4].astype(int)
            if red:
                weights=np.array([2,3,1])
                target=np.minimum(alpha,(rgb@weights)[:,:,None]*PAL[26]//(PAL[10]@weights))
                rgb+=np.trunc((target-rgb)*mask[:,:,None]/255).astype(int)
            dst=pic[y:y+len(px),x:x+px.shape[1]]
            dst[:]=np.rint(rgb+dst*(1-alpha/255)).clip(0,255)
        if k in (1,2):
            for line in open(K.R+'bin/HD/repair_bay.fx'):
                kind,u,v,stage=line.split()
                if int(stage)!=k: continue
                x,y=round(4*(AX+float(u))),round(4*(AY+float(v)))
                color=(255,75,0) if kind=='lamp' else (20,255,220)
                pic[y-2:y+2,x-9:x+10]=color
                pic[y-9:y+10,x-2:x+2]=color
        return pic
    def half(a):
        h,w=a.shape[:2]
        return a.reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)
    pairs=[np.hstack([tile(k,True),tile(k)]) for k in range(12)]
    body=half(np.vstack([np.hstack(pairs[i:i+2]) for i in range(0,6,2)]))
    arms=half(np.vstack([np.hstack([p[64:368,x+72:x+392] for x in (0,640)]) for p in pairs[6:]]))
    top=np.hstack([body,arms])
    bottom=np.hstack([tile(3,overlay=6),tile(3,red=True,overlay=9),np.vstack([tile(3,overlay=j)[64:368,72:392] for j in (8,11)])])
    result=np.vstack([top,bottom])
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    views=[np.hstack([tile(k,True,overlay=j),tile(k,overlay=j)]) for k in (3,4) for j in range(6,12)]
    jpg('states',np.vstack([np.hstack(group[i:i+2]) for group in (pairs,views) for i in range(0,len(group),2)]))
    import subprocess
    if STEP=='check':
        # ground_check.py uses 150px rows. Keep its map crops but allow
        # enough height for a complete building and composite both arms.
        cols=[]
        for level,x,y in [('mute_12',700,1560),('mute_17',2900,3000),('surv_25',1800,1100),
                          ('surv_20',1900,1500),('mlti_18',2700,2900)]:
            crop=PATH+'land.jpg'
            subprocess.run(['sips','-c','304','384','--cropOffset',str(y),str(x),
                            K.R+'art/design/maps/'+level+'/map.jpg','--out',crop],check=True,stdout=subprocess.DEVNULL)
            land=photo(crop,384)
            row=[]
            for buf in (oldraw,raw):
                pic=land.repeat(2,0).repeat(2,1).copy()
                for i in (3,6):
                    ox,oy,_,_=frame(*unique[i])
                    dx,dy,w,h,o=struct.unpack_from('<4iI',buf,36+36*i)
                    x0,y0=dx+4*(96-ox),dy+4*(70-oy)
                    px=np.frombuffer(buf,np.uint8,w*h*4,o).reshape(h,w,4)
                    dst=pic[y0:y0+h,x0:x0+w]
                    dst[:]=np.clip(px[:,:,2::-1]+dst*(1-px[:,:,3:4]/255),0,255)
                row.append(half(pic))
            cols.append(np.vstack(row))
        top=np.hstack([photo(DESIGN+'gameview.png',1032)[:608,:640],tile(3,overlay=6),tile(4,overlay=9)])
        jpg('wasteland',np.vstack([top,np.hstack(cols)]))
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97' ,PATH+'check.png','--out',DESIGN+'check.jpg'],check=True)



def jpg(name,a):
    import subprocess
    K.png(PATH+name+'.png',a.shape[1],len(a),np.ascontiguousarray(a,dtype=np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+name+'.png','--out',DESIGN+name+'.jpg'],check=True)

def photo(path,width):
    import subprocess
    subprocess.run(['sips','--resampleWidth',str(width),'-s','format','bmp',path,'--out',PATH+'photo.bmp'],check=True,stdout=subprocess.DEVNULL)
    b=open(PATH+'photo.bmp','rb').read()
    w,h=struct.unpack_from('<ii',b,18)
    c=b[28]//8
    a=np.frombuffer(b,np.uint8,abs(h)*w*c,struct.unpack_from('<I',b,10)[0]).reshape(abs(h),w,c)
    return (a[::-1] if h>0 else a)[:,:,2::-1]

def compare(step):
    a=np.full((CH,CW,3),(207,170,117),np.uint8)
    original(a,AX,AY,480,0)
    a=a.repeat(4,0).repeat(4,1)
    p=load(PATH+step+'.png',vivid=1.06,contrast=1.06)[:,:640]
    def over(bg,p):
        return np.clip(p[:,:,2::-1]+bg*(1-p[:,:,3:4]/255),0,255).astype(np.uint8)
    b=over(np.array([207,170,117]),p)
    if step=='block':
        jpg('outline',np.hstack([a,((a.astype(float)+over(a,p))*.5),b]))
        return
    ref=photo(DESIGN+'gameview.png',1032)[:608,:640]
    row=np.full((500,1920,3),(207,170,117),np.uint8)
    for x,n,i in [(0,'cannon_tower',3),(300,'drillrig',3),(880,'mobile_outpost',0)]:
        d=open(K.R+'bin/HD/'+n+'.hds','rb').read()
        w,h,o=struct.unpack_from('<iiI',d,44+i*36)
        dst=row[490-h:490,x:x+w]
        dst[:]=over(dst,np.frombuffer(d,np.uint8,w*h*4,o).reshape(h,w,4))
    row[:,1280:]=b[54:554]
    jpg(step+'-compare',np.vstack([np.hstack([ref,a,b]),row]))

if STEP in ('block','preview','pass2','render'):
    compare(STEP)

if STEP in ('pack','check','render'):
    if STEP!='check': pack()
    check()
