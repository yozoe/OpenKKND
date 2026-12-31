"""Evolved Machinegun Nest. Python: reference/check. Queued Blender: preview/render/pack."""
import os, sys, struct, subprocess
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K
NAME='machinegun_nest'
D=K.R+'art/design/'+NAME+'/'
PATH=K.R+'art/prototype/out/'+NAME+'_'
HD=K.R+'bin/HD/'+NAME
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
B=L.tab('MOBD')[43]
PAL=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],np.uint8)
STEP=sys.argv[-1]
TABLES=[572,576,580,540,668]+list(range(380,444,4))
def frame(t):
    q=L.u(B+t)
    assert q+4 in L.ptr and q+8 not in L.ptr
    p=L.u(q+4)
    x,y=struct.unpack_from('<ii',L.d,p)
    im=L.u(p+12)
    w,h,a,flags,_=L.sprite(im)
    return x,y,np.frombuffer(a,np.uint8).reshape(h,w),im,L.u(p+24)

def label(tile,s):
    for i,c in enumerate(s):
        a=np.array([int(b) for b in f'{[31599,11415,29671,29647,23497,31183,31215,29257,31727,31695,1170][int(c) if c.isdigit() else 10]:015b}']).reshape(5,3)
        tile[4:19,5+i*12:14+i*12][a.repeat(3,0).repeat(3,1)>0]=25

if STEP=='reference':
    pic=np.full((5*504,5*432,3),177,np.uint8)
    for i,t in enumerate(TABLES):
        x,y,a,im,p=frame(t)
        print(t,x,y,a.shape, L.u(im+4),struct.unpack_from('<5i',L.d,p) if p else '-',np.unique(a)[:12])
        tile=pic[i//5*504:][:504,i%5*432:][:,:432]
        label(tile,str(t)+':0')
        h,w=a.shape
        z=tile[24:24+h*6,4:4+w*6]
        u=a.repeat(6,0).repeat(6,1)
        z[u>0]=PAL[u[u>0]]
    K.png(D+'original.png',pic.shape[1],len(pic),pic.tobytes())
    sys.exit()

# UnitStat 53. All slots have exactly frame 0. Attack 572 slots 0..2
# build the frame, floor and parapet. Move 636 slot 8 is placement.
# Idle and damage both use 508 slot 8. Attachment 380 slots 0..15
# are N through NNW, identical for idle and fire (no embedded flash).
assert [t for t in range(380,700,4) if B+t in L.ptr]==sorted(TABLES)
p=frame(540)[4]
while L.u(p)!=0xffffffff:
    assert L.u(p)!=0  # no type-zero offset, child uses parent's origin
    p+=16
W,H,A,Y=80,100,40,58
if STEP!='check':
    from common import *
    from hdpack import Pack,load
    from math import cos,sin,pi
    V=Vector
    rot=Matrix.Rotation(-math.atan(.5),3,'Z')

def world(pt,heading=None):
    x,y,z=pt
    if heading is None:
        x,y,_=rot@V(pt)
        if 61<=z<=68 and pt[1]<-9:
            z-=1.9*min(1,(-pt[1]-9)/3)
        y*=.99-.30*min(1,z/58)
    else:
        x,y,_=Matrix.Rotation(-heading*pi/8,3,'Z')@V(pt)
        y*=.72
        z+=min(2.9,max(0,z-79)*.48)
    return V((x,y,z))

def project(pt,heading=None):
    x,y,z=world(pt,heading)
    return x,12.5-SE*y-CE*z

def leg(s,t,u):
    x,y={(-1,-1):(-19,15),(1,-1):(4,22),(-1,1):(-5,3),(1,1):(17.6,9.8)}[s,t]
    foot=rot.transposed()@V((x,(12.5-y)/(.99*SE),0))
    bow=1-u**(2.03 if t==-1 else 2.35)
    return (s*3+(foot.x-s*3)*bow,t*3+(foot.y-t*3)*bow,58*u)

def make_materials():
    global rib,patch,scarf,bone,root,cord,wood,deep,iron,steel,rust,blue,azure,skin,scar,hide,navy,stain,thread
    # Mastodon bone, harness and rope. Berserker tunic and skin in linear light.
    def matte(name,c,var=.34):
        m=material(name,c,.94,0,var,4,.095)
        m.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=.07
        return m
    bone=matte('bone',(.31,.26,.195),.46)
    rib=matte('aged ivory',(.41,.314,.211),.31)
    patch=matte('dusty weave',(.162,.115,.076),.54)
    scarf=matte('scarf',(.226,.175,.115))
    hide=matte('leather',(.048,.025,.016))
    cord=matte('hemp',(.24,.148,.072))
    thread=matte('twine',(.34,.23,.13))
    root=matte('dust',(.15,.09,.051))
    stain=matte('old bone',(.265,.19,.115))
    wood=matte('oak',(.094,.051,.032),.56)
    deep=matte('pitch',(.016,.012,.011))
    iron=material('gun',(.093,.086,.079),.57,.48,.24)
    steel=material('wear',(.204,.192,.17),.54,.42,.26)
    rust=matte('rust',(.16,.061,.022))
    blue=matte('canvas',(.044,.102,.307))
    azure=matte('faded',(.085,.154,.377))
    navy=matte('indigo',(.025,.061,.189))
    skin=matte('ochre',(.214,.105,.068),.29)
    scar=matte('welts',(.101,.037,.019))
    def fill(m,c):
        b=m.node_tree.nodes['Principled BSDF']
        b.inputs['Emission Color'].default_value=(*c,1)
        b.inputs['Emission Strength'].default_value=1
    fill(rib,(.082,.054,.031))
    fill(blue,(.008,.016,.044))
    fill(azure,(.009,.018,.048))
    fill(navy,(.005,.011,.033))
    fill(skin,(.038,.017,.011))
    fill(iron,(.018,.016,.014))
    fill(steel,(.034,.031,.027))
    # Constant physical weave scale across differently sized panels.
    for m in (blue,navy,azure,patch,bone,rib):
        nt=m.node_tree
        noise=next(n for n in nt.nodes if n.type=='TEX_NOISE')
        noise.inputs['Scale'].default_value=5.5
        noise.inputs['Detail'].default_value=3
        coords=nt.nodes.new('ShaderNodeAttribute')
        coords.attribute_name='rest'
        nt.links.new(coords.outputs['Vector'],noise.inputs['Vector'])
        if m in (blue,navy,azure):
            nt.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0
            ramp=next(n for n in nt.nodes if n.type=='VALTORGB').color_ramp
            ramp.elements[0].position=.36
            ramp.elements[1].position=.65
            ramp.elements.new(.247).color=(.149,.096,.057,1)

def build(col,k):
    broken=k<0
    direction=k-4 if k>=4 else None
    k=3 if broken or k>=4 else k
    heading=None
    rng=np.random.default_rng(43)
    at=ground(col*W+A,Y+12.5)
    groups={}
    def mesh(v,f,m,bevel=0,smooth=False):
        a,b,rest=groups.setdefault((m,bevel,smooth),([],[],[]))
        rest.extend(tuple(PX*V(q)) for q in v)
        n=len(a)
        a.extend(at+PX*world(q,heading) for q in v)
        b.extend(tuple(n+j for j in face) for face in f)
    def loft(rows,m,b=0,smooth=False):
        n=len(rows[0])
        end=n*(len(rows)-1)
        f=[tuple(reversed(range(n))),tuple(range(end,end+n))]
        for j in range(0,end,n):
            for i in range(n):
                a,c=j+i,j+(i+1)%n
                f.append((a,c,c+n,a+n))
        mesh(sum(rows,[]),f,m,b,smooth)
    def box(x,y,z,w,l,h,m,b=.14):
        loft([[(x+i*w/2,y+j*l/2,t) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
              for t in (z-h/2,z+h/2)],m,b)
    def rod(a,c,r,m,n=12):
        a,c=V(a),V(c)
        R=(c-a).to_track_quat('Z','Y').to_matrix()
        dirs=[R@V((cos(i*2*pi/n),sin(i*2*pi/n),0)) for i in range(n)]
        loft([[q+d*rad for d in dirs] for q,rad in zip((a,c),r if isinstance(r,tuple) else (r,r))],m)
    def oval(x,y,z,w,l,h,m):
        loft([[(x+w*cos(a)*cos(b),y+l*sin(a)*cos(b),z+h*sin(b))
               for a in (i*pi/6 for i in range(12))] for b in (i*pi/10 for i in range(-4,5))],m,0,True)
    if k<4:
        for s in (-1,1):
            for t in (-1,1):
                rows=[]
                for i in range(17):
                    x,y,z=leg(s,t,i/16)
                    r=.32 if not i else .53+1.49*i/16+.075*cos(i*.7)
                    rows.append([(x+r*cos(j*pi/7),y+r*sin(j*pi/7),z) for j in range(14)])
                loft(rows,rib,0,True)
                for u in (.32,.62,.735):
                    x,y,z=leg(s,t,u)
                    r=.53+1.49*u
                    rod((x-.45,y-r,z),(x+.21,y-r,z+.58),(.13,.047),root,6)
                    rod((x+.21,y-r,z+.58),(x-.2,y-r,z+.97),(.09,.03),hide,6)
                for u in (.19,.66,.81):
                    x,y,z=leg(s,t,u)
                    r=.53+1.49*u
                    oval(x-.38,y-r+.14,z,.39,.17,.84,stain)
                for u in (.83,.844,.858):
                    rod(leg(s,t,u),leg(s,t,u+.012),2.52,cord)
                rod(leg(s,t,1),(s*12,t*12,64),1.64,bone)
                for i in range(3):
                    x=s*(14.4+i*.76)
                    rod((x,-12*t,64),(x+s*.7,-12*t,64),2.49,cord)
                if broken and s==1 and t==-1:
                    for j in range(6):
                        rod((15,-12,64),(17+j%3,-13+j*.4,63+j%3),(.69,.06),stain)
                    continue
                # Uneven condyles, with the notch open beyond the tapered shaft.
                rod((s*16,12*t,64),(s*19.45,12*t,64),(1.82,2.04),bone)
                for j in (-1,1):
                    rows=[]
                    for u,w,h in [(17.2,.99,1.35),(19.6,1.76,2.04),(20.8,1.74,1.85),(21.62,1.29,1.42),(21.93,.71,.84)]:
                        rows.append([(s*(u+.34*j+.14*sin(a*3)),12*t+j*(1.07+.15*(u-17))+w*cos(a),
                                      64+.31*j+(h+.19*j)*sin(a)) for a in (i*pi/8 for i in range(16))])
                    loft(rows,bone,0,True)
                    rod((s*19.8,12*t+j*1.5,66+.51*j),(s*20.5,12*t+j*.96,65.73+.51*j),(.18,.045),root,6)
                rod((s*19.1,12*t,65.97),(s*20.89,12*t,64.4),(.32,.12),root)
            # Stained, bowed beam with branching hairline splits.
            rows=[]
            for u in range(-19,17 if broken and s<0 else 20):
                r=1.9+.085*sin(u*.83)
                rows.append([(u,s*12+r*cos(a),64+.16*sin(u*.37)+r*sin(a)) for a in (i*pi/9 for i in range(18))])
            loft(rows,bone,0,True)
            for u in (-13,-6,4,12):
                def crack(dx,a):
                    return (u+dx,s*12+1.92*cos(a),64+.16*sin((u+dx)*.37)+1.92*sin(a))
                for x0,x1,a0,a1 in [(-1,.24,2.18,2.45),(.24,.6,2.45,2.34),(.6,1.84,2.34,2.78),(.24,.76,2.45,2.98)]:
                    rod(crack(x0,a0),crack(x1,a1),(.127,.046),hide,6)
                oval(u+.63,s*12-1.29,65.26,.83,.24,.27,stain)
            for x in (-16,-10,10,16):
                for j in range(3):
                    u=x+j*.61-.6
                    rod((u,s*12,64),(u+.59,s*12,64),2.45,cord if j!=1 else thread)
                rod((x,12*s,62),(x+.45,12*s,59+x%3),(.35,.06),root)
            for x in (-7,3,7):
                rod((x,12*s-1.82,64.8),(x+1.3,12*s-1.45,65.36),.14,root)
            rod((s*12,-12,64),(s*12,12,64),1.12,bone)
            rod((s*3.1,0,57),(s*3.1,0,64),1.6,wood)
        rod((-12,-12,63),(-12,-20,63),(1.2,1.7),bone)
        for j in (-1,1):
            oval(-12+j*.94,-20+.29*j,63+.27*j,1.05,2.24,1.41+j*.13,bone)
        if k>=1:
            for j in range(9):
                box(0,j*2.45-9.8,64,24,2.39,1.8,deep if j%3 else hide)
                for s in (-1,1):
                    rod((s*10,j*2.45-9.8,64.8),(s*10,j*2.45-9.8,65.2),.49,steel)
        if STEP=='block' and k>=2:
            for s in (-1,1):
                box(0,s*10.9,68,26,4.4,6,bone)
                box(s*10.9,0,68,4.4,19,6,bone)
            box(-10.9,5,72,4,12,3,bone)
        if STEP=="block" and k==3:
            rod((-1.6,0,2),(-1.6,0,56),6.6,bone,32)
    if STEP!='block':
        if k>=2:
            # Padded parapet. Alternate laps at the corners on successive tiers.
            def roll(axis,side,level,lo,hi,mat,tear=False):
                def point(u,a,r=1):
                    enddist=min(u-lo,hi-u)
                    cinch=math.exp(-((enddist-.73)/.41)**2)
                    folds=sin(9*a+u*.33)+.46*cos(15*a-u*.57)
                    wave=.09*sin(u*1.64+level)+.075*cos(4*a+u)-.38*cinch
                    wave+=(.09+.17*math.exp(-max(0,enddist)*.52))*folds
                    lateral=side*10.9+(2.61+wave)*cos(a)*r
                    height=66.65+level*3.55+.22*cos(u*.51+side)+(1.99+wave)*sin(a)*r
                    return (lateral,u,height) if axis else (u,lateral,height)
                rows=[]
                for i in range(29):
                    u=lo+(hi-lo)*i/28
                    cap=(.59,.94,1)[min(i,28-i,2)]
                    rows.append([point(u+(.42*sin(j*7) if tear and i==28 else .09*cos(j*1.35)),j*pi/16,cap) for j in range(32)])
                loft(rows[::-1] if axis else rows,mat,0,True)
                if tear:
                    oval(hi,-10.9,69.4,.39,1.75,1.51,root)
                    for j in range(8):
                        rod((hi,-12+.3*j,69),(hi+.5,-12+.3*j,66-j%3),(.29,.04),cord)
                for u in (lo+.72,hi-.72):
                    for j in range(24):
                        a=j*pi/12
                        rod(point(u+.13*sin(a),a,1.06),point(u+.13*sin(a+.262),a+.262,1.06),.19,cord if j%4 else thread,6)
                # Two repairs on the outward faces, sewn over the curved cloth.
                if not axis and side<0 and ((level==1 and lo<0) or (level==0 and lo>0)):
                    u=(lo+hi)/2
                    for j in range(6):
                        a=1.36+.31*j
                        mesh([point(u+du,a+da,1.055) for du,da in [(-1.52,0),(1.6,0),(1.6,.31),(-1.52,.31)]],[(0,1,2,3)],patch)
                        for du in (-1.51,1.56):
                            rod(point(u+du-.26,a,1.09),point(u+du+.26,a+.09,1.09),.096,thread,6)
                # Dust collects along the rope creases and the low lap.
                for j in range(8):
                    a=1.15+.31*j
                    u=hi-1.13+.18*sin(7*a)
                    rod(point(u,a,1.042),point(u-.35-.44*cos(2*a),a+.18,1.04),(.19,.04),patch,6)
                for i in range(9):
                    u=lo+(hi-lo)*(.14+.085*i)
                    a=1.8+.11*sin(u)
                    rod(point(u,a,1.02),point(u+.49,a-.08,1.03),.105,stain,6)
                    if side<0 and axis==0 and not level:
                        rod(point(u,3.38),point(u+.15,3.54,1.26+.18*sin(i*6.7)),(.19,.03),patch,6)
            for level in range(1 if k==2 else 2):
                for axis in (0,1):
                    end=13 if axis==level else 9.3
                    for s in (-1,1):
                        split=1.7*s*(-1 if level else 1)
                        roll(axis,s,level,-end,split+.17,blue if axis else (azure if level else navy))
                        tear=broken and level and not axis and s<0
                        roll(axis,s,level,split-.17,end-7 if tear else end,navy if axis and level else blue,tear)
            if k==3:
                roll(1,-1,2,1,11.7,azure)
            rod((0,0,64.8),(0,0,66),4,iron,24)
            rod((0,0,66),(0,0,67),2.4,steel)
        if k==3:
            # Four stitched widths, cinched twice. Missing quads reveal the lining.
            rod((-1.6,0,3),(-1.6,0,56),5.42,deep,32)
            def cloth(j,i,extra=0):
                a=j*pi/24
                z=2+i*1.46+.45*sin(3*a+i*.15)
                if i==0:
                    z+=.84*sin(j*23)+(.9 if broken else 0)
                r=6.26+.26*cos(9*a+.4*sin(z*.52))+.14*sin(16*a+z*.3)+extra
                pinch=sum(math.exp(-((z-h)/4.4)**2) for h in (18,37))
                r+=.19*sin(6*a+z*.18)+pinch*(.41*sin(13*a+z*.21)-.65)
                r+=.21*cos(z*.32+sin(a*6))
                return (-1.6+r*cos(a),r*sin(a),z)
            for j in range(48):
                for i in range(37):
                    if (j,i) in ((33,6),(28,14),(39,20)) or broken and ((j-30)**2+(i-12)**2<8 or (j-33)**2+i<6):
                        continue
                    pts=[cloth(j,i),cloth(j+1,i),cloth(j+1,i+1),cloth(j,i+1)]
                    mat=(blue,azure,blue,navy)[j//12]
                    if i<7 and i<=rng.uniform(-1,3.6)+1.2*sin(j*.57):
                        mat=patch
                    elif i<7 and i<=4+sin(j*.57):
                        mat=patch if j%5 in (0,1) else navy
                    mesh(pts,[(0,1,2,3)],mat,0,True)
                if j%12==0:
                    for i in range(34):
                        rod(cloth(j,i),cloth(j,i+1),.185,hide,6)
                        if i%2==1:
                            rod(cloth(j-.51,i,.13),cloth(j+.51,i,.13),.116,thread,6)
                rod(cloth(j,0),V(cloth(j,0))-V((0,0,rng.uniform(.5,2.57))),(.31,.03),patch if j%3 else blue,6)
            for j in (26,29,32,35,39,41):
                for i in (2,5,7,8,14,16,22,28,29):
                    if rng.random()<.56:
                        rod(cloth(j,i,.08),cloth(j+.65,i+.76,.11),(.29,.06),patch,6)
            for i in (11,24):
                for j in range(48):
                    for strand in range(2):
                        z=i+strand*.64+.13*cos(j*3+strand*pi)
                        rod(cloth(j,z,.33),cloth(j+1,z,.33),.49,cord if (j+strand)%4 else thread,8)
            # Small leather sack and a coil next to the left foot.
            oval(-9,-4,2.4,2.35,2.1,2.8,root)
            rod((-9,-4,4),(-9,-4,5.3),(.6,1.15),cord)
            for i in range(68):
                def coil(j):
                    a=j*pi/9
                    r=.55+.034*j
                    return (-6+r*cos(a),-7+r*sin(a),.48+.1*sin(a*3))
                rod(coil(i),coil(i+1),.36,cord,7)
    if direction is not None:
        heading=direction
        # Pivot and belt-fed gun. Local +Y points north.
        rod((0,0,67),(0,0,78),1.46,iron)
        rod((0,0,68),(0,0,70),2.2,steel)
        box(0,1,78.6,3.1,6.5,3,iron,.27)
        for side in (-1,1):
            for y in (-1.3,.4,2.9):
                oval(side*1.54,y,79,.17,.28,.28,rust)
        box(0,1,80.1,2.4,5.6,.35,steel)
        box(2.26,1.7,77,2,4,2.9,hide)
        for y in (0,3.1):
            box(2.26,y,77,2.15,.42,3.05,steel)
        rod((0,4,78.7),(0,10,78.7),1.09,iron)
        rod((0,10,78.7),(0,14.9,78.7),.63,iron)
        rod((0,4,79.69),(0,9.9,79.69),.17,steel)
        rod((0,10,79.28),(0,13.65,79.28),.115,steel)
        for i in range(5):
            y=4.8+i*1.14
            for j in range(6):
                a=j*pi/3
                oval(.98*cos(a),y,78.7+.98*sin(a),.3,.52,.3,deep)
        rod((0,13.6,78.7),(0,15.2,78.7),.93,iron)
        rod((0,15.21,78.7),(0,15.34,78.7),.69,deep)
        # Berserker sleeveless coat and bald head profiles, adapted to a crouch.
        def profile(rows,z0,scale,y,m,rag=False):
            rings=[]
            for row,rx,ry,dy in rows:
                ring=[]
                for j in range(24):
                    a=j*pi/12
                    r=scale*(1+.054*cos(7*a+row*.07) if rag else 1)
                    z=z0-row*scale
                    if rag and row>250:
                        z+=.85*sin(j*2.37)
                    ring.append((rx*r*cos(a),y+ry*r*sin(a)-dy*scale,z))
                rings.append(ring)
            loft(rings[::-1],m,0,True)
        profile([(107,40,35,0),(133,104,64,0),(155,131,77,0),(192,117,77,-4),
                 (250,110,73,0),(302,108,73,0),(353,120,80,0)],86.7,.037,-5.05,blue,True)
        for i in range(6):
            u=i/6
            rod((-3+6*u,-7.77,75+u*5.7),(-2+6*u,-7.77,75.95+u*5.7),.48,hide)
            rod((-3+6*u,-8.16,75+u*5.7),(-2+6*u,-8.16,75.95+u*5.7),.14,cord)
        for z,r in [(80.85,3.04),(81.65,2.88)]:
            oval(0,-4.74,z,r+.28,r+.37,.83,scarf)
        for j in range(3):
            rod((-2.43,-6.7,81.88-.36*j),(.97,-8.12,80.57-.46*j),.42,scarf)
        rod((.97,-8.05,80),(.27,-8.53,77.38),(.83,.23),scarf)
        for j in range(7):
            u=j-3
            rod((u,-7.27,75.62),(u+.27,-7.64,73.5+.87*sin(j*4)),(.59,.09),navy if j%3 else azure)
        # Follow the scalp profile so the healed cut never floats at a silhouette.
        def scalp(q):
            row=38-23*q
            a=3.57+.47*q
            rx,ry=np.interp(row,[13,29,57],[31,42,45]),np.interp(row,[13,29,57],[39,49,52])
            return (.052*rx*cos(a),-3.78+.052*ry*sin(a),86.3-.052*row)
        for j in range(6):
            rod(scalp(j/6),scalp((j+1)/6),.115,scar,6)
        profile([(5,10,14,1),(13,31,39,0),(29,42,49,0),(57,45,52,0),
                 (76,40,49,-3),(99,34,39,-10),(117,20,27,-19)],86.3,.052,-3.78,skin)
        for s in (-1,1):
            oval(s*2.18,-3.84,83,.45,.61,.8,skin)
            rod((s*.26,-1.25,83.64),(s*1.54,-1.82,83.7 if s>0 else 82.95),(.39,.26),skin)
            rod((s*.29,-1.26,83.24),(s*1.28,-1.62,83.22 if s>0 else 82.59),.15,deep)
            shoulder=V((s*3.9,-4.6,79.6-s*.45))
            elbow=V((s*4.95,-2.93,76.1))
            hand=V((s*1.68,-1.63,78.8))
            r=1.51 if s>0 else 1.86
            oval(*shoulder,r,r,r*1.08,skin)
            oval(*elbow,r*.76,r*.74,r*.79,skin)
            rod(shoulder,elbow,(r,r*.71),skin)
            rod(elbow,hand,(r*.81,.7),skin)
            for i in range(3):
                rod(elbow.lerp(hand,.46+.12*i),elbow.lerp(hand,.57+.12*i),1.13-.09*i,root if i%2 else hide)
            rod((1.63*s,-1.57,77),(1.63*s,-1.57,79.5),.43,iron)
            oval(*hand,1.04,.96,1.05,skin)
            rod((s*2.42,-1.81,79.03),(s*1.39,-1.42,79.74),(.43,.31),skin)
            for j in range(4):
                rod((s*2.9,-5.45+j*.58,81.29),(s*(3.77+.32*cos(j*5)),-5.69+j*.58,80.62+.29*sin(j)),(.42,.08),azure if j==0 else navy)
            for i in range(3):
                oval(s*1.83,-.89,78.29+i*.45,.74,.41,.25,skin)
            rod((s*2,-7.3,77.4),(s*2.85,-4.4,81),.46,azure)
        rod((0,-1.34,83.8),(0,-.72,82.48),(.29,.49),skin)
        rod((-.82,-1.27,81.92),(.6,-1.18,82.13),.13,hide)
        for j in range(3):
            rod((-4.55+.5*j,-5.4,81.56),(-4.55+.5*j,-4.3,81.96),.16,scar)
    for (m,b,smooth),(vertices,faces,rest) in groups.items():
        o=mesh_object(m.name,vertices,faces,m,smooth)
        # Keep stains fixed to the cloth and bone in all cells, including rotation.
        attr=o.data.attributes.new('rest','FLOAT_VECTOR','POINT')
        attr.data.foreach_set('vector',np.asarray(rest,np.float32).ravel())
        if b:
            mod=o.modifiers.new('rolled edges','BEVEL')
            mod.width,mod.segments,mod.harden_normals=b*PX,2,True

def savejpg(name,a):
    path=PATH+name+'_comparison.png'
    K.png(path,a.shape[1],len(a),a.astype(np.uint8).tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',path,'--out',D+name+'.jpg'],check=True)

def source(t):
    ox,oy,a,*_=frame(t)
    im=np.full((H*4,W*4,3),155,np.uint8)
    a=a.repeat(4,0).repeat(4,1)
    im[(Y-oy)*4:][:len(a),(A-ox)*4:][:,:a.shape[1]][a>0]=PAL[a[a>0]]
    return im

def unpack(path,i):
    data=open(path,'rb').read()
    x,y,w,h,o=struct.unpack_from('<4iI',data,36+i*36)
    return x,y,np.frombuffer(data,np.uint8,4*w*h,o).reshape(h,w,4)

def paint(c,bg=(196,157,104)):
    return np.clip(c[...,2::-1]+(1-c[...,3:4]/255)*bg,0,255).astype(np.uint8)

def half(a):
    h,w=a.shape[:2]
    return a[:h//2*2,:w//2*2].reshape(h//2,2,w//2,2,3).mean((1,3)).astype(np.uint8)

def neighbours(cell):
    row=[cell]
    for name,i in [('berserker',4),('war_mastodon',3),('mute_mobile_derrick',3),('clanhall_wagon',2),('mute_drillrig',3)]:
        row.append(paint(unpack(K.R+'bin/HD/'+name+'.hds',i)[2]))
    return half(np.hstack([np.pad(a,((410-len(a),0),(0,0),(0,0)),constant_values=155) for a in row]))

def goal():
    c=paint(load(D+'goal.png',1,1))
    return c[0:700,:560][np.arange(400)*7//4][:,np.arange(320)*7//4]

def compare(cells,name):
    c=np.vstack(cells)
    print('masked RGB',c[(c[...,4]>128)&(c[...,3]>242)][:,2::-1].mean(0))
    savejpg(name+'-detail',np.vstack([np.hstack([paint(c) for c in cells[i:i+3]]) for i in (0,3)]))
    strip=np.hstack([goal(),source(540),*[paint(c) for c in cells]])
    row=neighbours(paint(cells[0]))
    savejpg(name,np.vstack([half(strip),np.pad(row,((0,0),(0,strip.shape[1]//2-row.shape[1]),(0,0)),constant_values=155)]))

if STEP=='block':
    sc=reset()
    short_shadows()
    make_materials()
    stain=rib=patch=root=cord=wood=hide=steel=deep=bone=material('grey',(.32,)*3)
    build(0,3)
    camera(sc,W,H,4)
    render(sc,NAME+'_block.png',4,True)
    c=load(PATH+'block.png',1,1).astype(float)
    o=source(540)
    savejpg('outline',np.hstack([o,c[...,2::-1]+155*(1-c[...,3:4]/255),o*(1-c[...,3:4]/510)+c[...,2::-1]/2]))

if STEP in ('preview','trial','render'):
    sc=reset()
    short_shadows()
    make_materials()
    quick=STEP!='render'
    ids=[3,4,8,11,17,-1] if quick else [*range(20),-1]
    for i,k in enumerate(ids):
        build(i,k)
    camera(sc,W*len(ids),H,4)
    render(sc,NAME+'_'+STEP+'.png',6 if quick else 16,True)
    if quick:
        compare(np.split(load(PATH+STEP+'.png',1.08,1.1,1.4),len(ids),axis=1),STEP)

def over(bg,fg):
    # Keep the underlying deck exact wherever the rotating model is absent.
    c=bg.copy()
    a=fg[...,3:4]/255
    c[...,:4]=np.rint(fg[...,:4]+bg[...,:4]*(1-a)).clip(0,255)
    c[...,4:]=np.rint(fg[...,4:]*a+bg[...,4:]*(1-a))
    return c

def pack():
    global damaged
    cells=np.split(load(PATH+'render.png',1.08,1.1,1.4),21,axis=1)
    damage=cells.pop()
    savejpg('neighbours',neighbours(paint(cells[8])))
    y,x=np.mgrid[:H*4,:W*4]/4
    x-=A
    y-=Y
    rng=np.random.default_rng(43)
    # Continuous value noise at two scales, plus individual HD grains.
    def soil_noise(n):
        g=rng.normal(size=(len(x)//n+2,len(x[0])//n+2))
        def interp(a):
            u=a/n
            t=u%1
            return u.astype(int),t*t*(3-2*t)
        (j,v),(i,u)=map(interp,np.indices(x.shape))
        return ((1-u)*g[j,i]+u*g[j,i+1])*(1-v)+((1-u)*g[j+1,i]+u*g[j+1,i+1])*v
    grain=soil_noise(6)
    broad=soil_noise(19)
    grit=rng.normal(size=x.shape)
    r=np.hypot((x+2)/28,(y-16)/16)
    earth=np.clip((1-r+.039*grain+.025*broad+.033*grit)*4,0,.88)*np.clip((1.1-r)*7,0,1)
    soil=np.clip(np.array([43,87,139])+(grit*10+grain*8+broad*9)[...,None],0,255)
    for i in range(305):
        j,k=rng.integers((225,37),(368,276))
        if not .48<r[j,k]<1: continue
        area=np.s_[j-7:j+8,k-7:k+8]
        dx,dy=np.mgrid[-7:8,-7:8][::-1]
        radius=rng.uniform(.74,3.28)
        u=(dx+dy*rng.uniform(-.5,.5))/radius
        v=dy/(radius*.72)
        # Ground shadow, chipped face and sunlit upper edge.
        m=np.clip((1.17-np.hypot(u-.31,v-.52))*3,0,1)
        soil[area]*=1-.42*m[...,None]
        w=np.clip((1.07-np.hypot(u,v)+.081*grit[area])*3,0,1)
        rock=np.array([77,99,125])+rng.uniform(-17,23)+np.where(u+v<-.38,49,-17)[...,None]+grit[area][...,None]*7
        soil[area]+=w[...,None]*(rock-soil[area])
    soil=np.clip(soil,0,255)
    shadow=np.zeros_like(x)
    def stroke(a,b,r,opacity):
        u,v=a
        i,j=b[0]-u,b[1]-v
        t=np.clip(((x-u)*i+(y-v)*j)/max(.01,i*i+j*j),0,1)
        dist=np.hypot(x-u-i*t,y-v-j*t)
        np.maximum(shadow,opacity*np.clip(1.6-dist/r,0,1),out=shadow)
    def cast(p):
        a,b,c=world(p)
        return a+c*.074,12.5-SE*b+c*.053
    sprites=[]
    for s in (-1,1):
        for t in (-1,1):
            foot=cast(leg(s,t,0))
            stroke(foot,foot,.55,.49)
            for j in range(8):
                stroke(cast(leg(s,t,j/8)),cast(leg(s,t,(j+1)/8)),.49+.19*j,.51)
            stroke(cast(leg(s,t,1)),cast((s*12,t*12,64)),1.46,.51)
            stroke(cast((s*12,t*12,64)),cast((s*12,-t*12,64)),1.35,.48)
            stroke(cast((s*12,t*12,64)),cast((-s*12,t*12,64)),1.6,.48)
    for k in range(4):
        if k:
            u=(x-4.74)*.894-(16-y)*.447/.53
            v=(x-4.74)*.447+(16-y)*.894/.53
            np.maximum(shadow,.58*np.clip((14-np.maximum(abs(u),abs(v)))/3,0,1),out=shadow)
        if k==3:
            for q,radius in [((-1.6,0,0),6.3),((-9,-4,0),2.5),((-6,-7,0),2.9)]:
                u,v=cast(q)
                stroke((u,v),(u+1,v+.4),radius*.74,.81)
        floor=np.zeros_like(cells[0])
        dust=earth if k==3 else 0
        floor[...,:3]=np.rint(soil*((1-shadow)*dust)[...,None])
        floor[...,3]=np.rint(255*(shadow+(1-shadow)*dust))
        sprites.append(over(floor,cells[k]))
    damaged=over(floor,damage)
    preview=cells[10].copy()
    preview[...,:4]=np.rint(preview[...,:4]*.5)
    assert preview[...,3].max()==128
    sprites.append(preview)
    for d,head in enumerate(cells[4:]):
        pivot=project((0,0,67),d)
        delta=math.dist(pivot,project((0,0,67)))
        print('bearing',d,'delta',delta)
        assert delta<1
        assert not np.any(head[:4,:,3]>6)
        muzzle=project((0,15.34,78.7),d)
        assert math.dist(muzzle,(15.34*sin(d*pi/8),12.5-CE*78.7-SE*.72*15.34*cos(d*pi/8)))<.001
        bg=cells[3].copy()
        # The fixed rim, corners and deck outside the moving area always
        # come from the same render. Keep true 3-D occlusion inside it.
        moving=(abs(x)<16.6)&(y<-28)
        bg[moving]=head[moving]
        bg[(y>=-26)|(bg[...,3]<128)]=0
        sprites.append(bg)
    pack=Pack()
    for t,c in zip(TABLES,sprites):
        d=(t-380)//4 if t<444 else (t-572)//4 if 572<=t<=580 else 8
        pack.add(NAME,43,t,d,0,c,0,0,(W,H),(A,Y))
    assert len(pack.found)==len(TABLES)==len(sprites)==21
    old=open(K.R+'art/prototype/out/queue/'+NAME+'-v2.hds','rb').read()
    assert len(pack.blob)+776 <= 1.3*len(old)
    for i,key in enumerate(pack.found):
        assert key==struct.unpack_from('<4I',old,20+36*i)
    pack.save(NAME)
    with open(HD+'.fx','w') as fp:
        for stage,points in [(1,[(-14,-12,65),(10,7.35,65),leg(1,-1,.67)]),
                             (2,[(10.9,3.6,68.1),(-7.2,-10.9,68.1),leg(-1,-1,.64)])]:
            for pt in points:
                print('weld %.2f %.2f %d'%(*project(pt),stage),file=fp)

def check():
    data=open(HD+'.hds','rb').read()
    magic,version,scale,count,team=struct.unpack_from('<4s4I',data)
    assert (magic,version,scale,count)==(b'KHDS',1,4,21)
    records={}
    for i in range(count):
        v,w,h,m,x,y,cw,ch,o=struct.unpack_from('<4I4iI',data,20+i*36)
        px=np.frombuffer(data,np.uint8,cw*ch*4,o).reshape(ch,cw,4)
        mask=np.frombuffer(data,np.uint8,cw*ch,o+cw*ch*4).reshape(ch,cw,1)
        records[v,w,h,m]=x,y,px,mask
    fx=[line.split() for line in open(HD+'.fx')]
    def bounds(a):
        j,i=np.where(a)
        return np.array([i.min(),j.min(),i.max()+1,j.max()+1])
    used=set()
    def tile(seq,old=False,red=False):
        pic=np.full((H*4,W*4,3),(210,174,119),np.uint8)
        for t in seq:
            ox,oy,src,im,_=frame(t)
            left,top=(A-ox)*4,(Y-oy)*4
            if old:
                a=src.repeat(4,0).repeat(4,1)
                pic[top:top+len(a),left:left+a.shape[1]][a>0]=PAL[a[a>0]]
                continue
            w,h,v=K.raw_hash(L,im)
            key=v,w,h,L.u(im+4)&1
            x,y,c,mask=records[key]
            if key not in used:
                orig=bounds((src>0)&(src<150)&((src!=17)|(np.arange(len(src))[:,None]<oy)))
                new=(bounds(c[...,3]>(64 if t==668 else 245))+[x,y,x,y])/4
                print('bbox',t,new-orig,'OUT' if abs(new-orig).max()>2 else '')
                used.add(key)
            x+=left
            y+=top
            dst=pic[y:y+len(c),x:x+c.shape[1]]
            rgb=c[...,2::-1].astype(int)
            a=c[...,3:4].astype(int)
            if red:
                weights=np.array([2,3,1])
                target=(rgb@weights)[...,None]*PAL[26]//(PAL[10]@weights)
                rgb+=np.trunc((np.minimum(a,target)-rgb)*mask/255).astype(int)
            dst[:]=np.clip(rgb+dst*(255-a)//255,0,255)
            for kind,sx,sy,k in fx:
                if t==572+4*int(k):
                    u,v=round((A+float(sx))*4),round((Y+float(sy))*4)
                    assert c[v-y,u-x,3]>190
                    pic[v-1:v+2,u-7:u+8]=pic[v-7:v+8,u-1:u+2]=(250,45,18)
        return pic
    def panel(seq,old=False,red=False,head=False):
        a=tile(seq,old,red)
        return a[(Y-51)*4:(Y+(-23 if head else 35))*4,(A-32)*4:(A+32)*4]
    def pair(t,head=False):
        return np.hstack([panel([t],old,head=head) for old in (True,False)])
    def shrink(a):
        # Exact area average from 4x to 3x.
        for axis in range(2):
            a=a.swapaxes(0,axis)
            a=a.reshape(-1,4,*a.shape[1:]).astype(float)
            a=np.stack([3*a[:,0]+a[:,1],2*a[:,1]+2*a[:,2],a[:,2]+3*a[:,3]],1)/4
            a=a.reshape(-1,*a.shape[2:]).swapaxes(0,axis)
        return a.astype(np.uint8)
    rows=[np.hstack([pair(t) for t in TABLES[:3]]),
          np.hstack([pair(540),pair(668),panel([540,404]),panel([540,404],red=True)])]
    for i in range(0,16,4):
        rows.append(shrink(np.hstack([pair(380+d*4,True) for d in range(i,i+4)])))
    for i in (0,8):
        rows.append(shrink(np.hstack([panel([540,380+4*d],red=i==8) for d in range(i,i+8)])))
    assert used==set(records)
    result=np.vstack(rows)
    assert max(result.shape)<=1600
    K.png(PATH+'check.png',result.shape[1],len(result),result.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',PATH+'check.png','--out',D+'check.jpg'],check=True)

    if STEP=='check':
        return
    oldpath=K.R+'art/prototype/out/queue/'+NAME+'-v2.hds'
    old=open(oldpath,'rb').read()
    assert len(data)<=len(old)*1.3
    def frompack(path,d,ground):
        a=np.full((400,320,3),ground,np.uint8)
        for i in (3,5+d):
            x,y,c=unpack(path,i)
            ox,oy=frame(TABLES[i])[:2]
            x+=(A-ox)*4
            y+=(Y-oy)*4
            dst=a[y:y+len(c),x:x+c.shape[1]]
            dst[:]=paint(c,dst)
        return a
    for i,t in enumerate(TABLES):
        off=20+36*i
        assert old[off:off+16]==data[off:off+16]
        print('revised',t,not np.array_equal(unpack(oldpath,i)[2],unpack(HD+'.hds',i)[2]))
    top=np.hstack([goal(),*[tile([540,380+4*d]) for d in (0,4,7,13)],paint(damaged)])
    lines=[]
    for bg in [(211,168,114),(150,76,49),(106,117,59),(53,48,45)]:
        lines.append(half(np.hstack([frompack(path,d,bg) for d in (0,4,7,13,8,11) for path in (oldpath,HD+'.hds')])))
    savejpg('wasteland',np.vstack([top,*lines]))
    states=[np.hstack([pair(t) for t in TABLES[:3]]),
            np.hstack([pair(540),pair(668),panel([540,396]),paint(damaged)[28:372,32:288]])]
    for i in range(0,16,2):
        r=[]
        for d in (i,i+1):
            t=380+4*d
            r.extend([panel([540,t],True),panel([540,t]),panel([540,t],red=True)])
        states.append(np.hstack(r))
    savejpg('states',np.vstack(states))
    # Damage is a model study only. Table 540 has no distinct damaged frame.
    damaged_views=[]
    for d in range(16):
        x,y,c=unpack(HD+'.hds',5+d)
        ox,oy=frame(380+4*d)[:2]
        x+=(A-ox)*4
        y+=(Y-oy)*4
        pic=paint(damaged)
        dst=pic[y:y+len(c),x:x+c.shape[1]]
        dst[:]=paint(c,dst)
        damaged_views.append(pic[28:372,32:288])
    savejpg('damage',np.vstack([np.hstack(damaged_views[i:i+4]) for i in range(0,16,4)]))
    savejpg('scale',half(half(np.vstack([np.hstack([panel([540,380+4*d]) for d in range(i,i+8)]) for i in (0,8)]))))

if STEP in ('pack','render'):
    pack()
if STEP in ('pack','render','check'):
    check()
