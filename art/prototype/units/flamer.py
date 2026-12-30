"""Survivors flamer. Queue Blender steps mask, preview, aim, idle, run, pack."""
import sys
import os
import struct
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from common import *
from soldier import Part, pose, ik
from rifleman import grid_faces, coloured_mesh, cloth_material
from hdpack import Pack, load
import kknd_assets as K

V = Vector
Z = V((0, 0, 1))
X = V((1, 0, 0))
CW, CH, AX, AY = 64, 60, 25, 36
# Aim first because both northern diagonals at rest use east's first attack image.
TABLES = dict(aim=(1408, [0, 1, .63, .22]), idle=(1344, [0]),
              run=(1472, [i / 6 for i in range(6)]))
BLUE, COAT = (.027,.089,.338), (.033,.087,.369)
SLEEVE, PANTS = (.046,.106,.328), (.025,.061,.219)
SKIN, BOOT, BELT = (.405,.213,.115), (.046,.027,.019), (.109,.055,.028)
STEEL, BAND, PIPE = (.15,.14,.127), (.085,.071,.058), (.017,.016,.016)
CANVAS, BRASS, RED = (.286,.212,.135), (.238,.167,.075), (.403,.082,.047)
RUST, EDGE = (.26,.095,.039), (.44,.363,.264)
SEAM = (.004,.008,.028)


def tint(col, gain):
    return tuple(c*gain for c in col)


DESIGN = K.R+'art/design/flamer/'
art = None


def picture(name):
    im = bpy.data.images.load(DESIGN+name)
    w,h = im.size
    buf = np.empty((h,w,4),np.float32)
    im.pixels.foreach_get(buf.ravel())
    return buf[::-1,:,:3]


def dye(x,y,base):
    # Retain the strong creases in the sheet. Model leather and patches
    # separately where the projection hits straps or the background.
    global art
    if art is None:
        art = picture('turnaround.png')
    r,g,b = art[int(y),int(x)]
    gain = max(.09,min(2.4,(float(b)/.37)**3)) if b>r*1.15 else .65
    return tint(base,gain)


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
        u = axis.cross(X if abs(axis.x)<.9 else Z).normalized()
        v = axis.cross(u)
        n, start = 16, len(self.v)
        for t, r, *depth in profile:
            for i in range(n):
                ang = i*math.tau/n
                self.v.append(a.lerp(b,t)+u*(r*math.cos(ang))+v*((depth or [r])[0]*math.sin(ang)))
        self.f.extend(tuple(start+j for j in face) for face in grid_faces(len(profile),n))
        self.paint(color)
        if color in (PANTS,SLEEVE) and len(profile)>3:
            for j in range(len(profile)):
                for k in range(n):
                    ridge = math.sin(3.5*j+1.7*math.sin(3*k*math.tau/n))
                    self.col[start+j*n+k] = tint(color,(1.35+1.18*ridge))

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
        if name=='cloth' and not mat.node_tree.nodes.get("Bump"):
            nt = mat.node_tree
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Distance"].default_value = .052
            bump.inputs["Strength"].default_value = .68
            nt.links.new(nt.nodes["Attribute"].outputs["Fac"],bump.inputs["Height"])
            nt.links.new(bump.outputs[0],nt.nodes["Principled BSDF"].inputs["Normal"])
        if name!='mask':
            mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .15
        coloured_mesh(name,self.v,self.f,np.array(self.col),mat,W,name!="plate")

    def panel(self,points,color):
        k = len(self.v)
        self.v.extend(points)
        self.f.append(tuple(range(k,len(self.v))))
        self.paint(color)


def flamer(kind,t,d,at):
    body, gear, plate, mask = Model(), Model(), Model(), Model()
    p = pose(kind,t)
    pel = p['pel'] - Z*.034
    yaw = Matrix.Rotation(p['yaw'],3,'Z')
    C = yaw @ Matrix.Rotation(p['lean'],3,'X')
    def chest(x,y,z):
        return pel+C@V((x,y,z))

    # Front axis at 300, belt at row 380, rear axis at 1240.
    def torso(j,i,a):
        z = .6*j/15
        x = (.177+.035*math.sin(j*.23)+.009*math.sin(7*a+j))*math.cos(a)
        y = (.15+.017*math.cos(5*a+j*.63))*math.sin(a)
        return chest(x,y,z),dye(300+470*x,437-z*465,COAT)
    body.rings(16,36,torso)
    body.oval(pel,(.18,.133,.144),PANTS)
    body.oval(chest(0,0,.552),(.205,.19,.108),BLUE,C)
    def belt(j,i,a):
        return chest(.236*math.cos(a),.184*math.sin(a),.066+.078*j),BELT
    body.rings(2,32,belt,False)
    body.box(chest(0,-.184,.105),(.047,.013,.036),C)
    body.paint(EDGE)
    # Flat harness, with a dark underside and a worn selvage.
    def strap(*path):
        for a,b in zip(path,path[1:]):
            u,v = chest(*a),chest(*b)
            normal = C@V((0,0,1) if abs(a[1]-b[1])>.12 else (0,1 if a[1]>0 else -1,0))
            side = normal.cross(v-u).normalized()
            for l,r,col in ((-.035,.035,BOOT),(-.029,.029,(.193,.096,.047)),(.018,.027,CANVAS)):
                z = normal*(0 if col==BOOT else .005 if col==CANVAS else .003)
                plate.panel([q+z+side*w for q,w in ((u,l),(v,l),(v,r),(u,r))],col)
    strap((-.187,-.137,.133),(0,-.196,.346),(.154,-.168,.556))
    for s in (-1,1):
        strap((s*.149,-.152,.133),(s*.149,-.161,.55),(s*.15,-.115,.625),
              (s*.15,.15,.616),(s*.168,.189,.135))
        # Offset cylinders and separate crowns on the scavenged pipe rack.
        blue = s>0
        x,y = (.098,.211) if blue else (-.105,.259)
        r,h = (.09,.698) if blue else (.066,.565)
        def bottle(j,i,a):
            radius = r*(.61,.91,1,1,1,1,1,1,1,.9,.46)[j]
            z = .148+(h-.148)*(.0,.024,.07,.2,.34,.5,.62,.75,.9,.965,1)[j]
            col = (.017,.054,.175) if blue else RED
            if (i,j) in ((4,6),(5,6),(11,4),(13,8),(2,3),(21,7)):
                col = RUST
            return chest(x+radius*math.cos(a),y+radius*math.sin(a),z),col
        gear.rings(11,24,bottle)
        def tank(z):
            return chest(x,y,z)
        for z,col in ((.25,BELT),(.431,BAND)):
            gear.rod(tank(z),tank(z+.036),r+.006,col)
        gear.rod(tank(h-.01),tank(h+.062),.029,BAND)
        if blue:
            gear.rod(tank(h+.05),tank(h+.072),.035,BRASS)
        else:
            gear.rod(tank(h+.05)-C@X*.083,tank(h+.085)+C@X*.042,.019,RED)
        gear.rod(chest(.19*s,y,.119),chest(.19*s,y,.567),.018,STEEL)
        gear.rod(chest(.19*s,y,.567),tank(.532),.018,STEEL)
        for z in (.151,.51):
            gear.rod(chest(s*.124,.098,z),tank(z),.032,BAND)
    gear.rod(chest(-.195,.259,.12),chest(.195,.211,.12),.022,BAND)
    body.rod(chest(-.18,.329,.244),chest(.17,.315,.33),.019,BELT)

    # Slouching hood, overhang around the mask and a torn trailing point.
    hd = chest(0,-.042,.704)
    def head(x,y,z):
        return hd+Matrix.Rotation(-.21,3,"X")@V((x,y,z))
    def hood(j,i,a):
        r,z,off = [(.154,-.16,.01),(.174,-.096,.017),(.156,.006,0),
                   (.143,.093,-.015),(.118,.14,.018),(.073,.176,.046),(.028,.19,.075)][j]
        r += .015*math.cos(6*a+j*.62)
        col = dye(757+360*r*math.sin(a),95-z*335,BLUE)
        # Deep asymmetric seams break up the light falling on the crown.
        fold = math.cos(5*a+j*.78+.65*math.sin(3*a))
        gain = .12 if i in (4+j//2,17-j//3,26) else 1+.76*fold
        col = tint(col,min(gain,.55/col[2]))
        if (i+j//2)%6==1 and (i<13 or j<5):
            col = SEAM
        elif (i+j//2)%6==2 and j<6:
            col = tint(BLUE,1.86)
        # Project a folded lip over the brow.
        lip = max(0,-math.sin(a))**3
        off -= (0,.008,.012,.046,.029,0,0)[j]*lip
        # Side folds close around the temples, leaving the lens fronts open.
        cheek = max(0,1-abs(math.sin(a)+.77)*4)
        off -= (0,.03,.051,.037,.014,0,0)[j]*cheek
        return head(r*math.cos(a),off+r*1.07*math.sin(a),z),col
    body.rings(7,32,hood)
    for k in (2,12,22):
        for j in range(2,6):
            points = []
            for row in (j,j+1):
                a = math.tau*(k+row//3)/32
                q,_ = hood(row,k,a)
                points.append(q+V((.006*math.cos(a),.006*math.sin(a),.004)))
            body.rod(*points,.011,SEAM)
    body.tube(head(0,.045,.133),head(-.212,.207,.075),
              [(0,.063),(.38,.059),(.6,.035),(.8,.031),(1,.003)],BLUE)
    rubber, rim, glass = (.036,.036,.034),(.115,.118,.114),(.013,.018,.021)
    mask.oval(head(0,-.138,-.023),(.125,.066,.126),rubber)
    for s in (-1,1):
        def lens(y):
            return head(.048*s,y,.012)
        mask.tube(lens(-.159),lens(-.207),[(0,.041),(.88,.043),(1,.04)],rim)
        mask.rod(lens(-.206),lens(-.21),.033,glass)
    mask.rod(head(0,-.163,-.046),head(0,-.222,-.072),.05,rubber)
    prev = head(0,-.222,-.072)
    for j in range(1,15):
        a = j*math.pi/28
        q = head(-.044*math.sin(a),-.215-.022*math.sin(2*a)+.125*(1-math.cos(a)),-.079-.204*math.sin(a))
        mask.rod(prev,q,.028 if j%2 else .034,rubber if j%2 else (.115,.117,.116))
        prev = q

    if kind=='aim':
        grip = pel+V((-.145,-.351+.065*t,.486+.016*t))
        forward = V((0,-1,.036*t)).normalized()
    else:
        grip = chest(-.155,-.295,.264)
        forward = yaw@V(((.15 if d in (2,6) else .61),-.76,-.52) if kind=='idle' else ((.22 if d in (2,6) else .58),-.65,-.54)).normalized()
    across = Z.cross(forward).normalized()
    up = forward.cross(across)
    G = Matrix((across,-forward,up)).transposed()
    def gun(y,z=0):
        return grip+forward*(y-.32*max(0,y-.2))+up*z
    gear.box(gun(.047,.05),(.045,.112,.042),G)
    gear.paint(STEEL)
    gear.rod(gun(0,-.079),gun(0,.047),.029,BAND)
    gear.rod(gun(.12,.05),gun(.75,.05),.031,STEEL)
    gear.rod(gun(.125,.005),gun(.62,.005),.011,BAND)
    for a in (.17,.47,.665):
        gear.rod(gun(a,.05),gun(a+.026,.05),.04,RUST)
    gear.rod(gun(.69,.05),gun(.79,.05),.04,(.05,.045,.039))
    gear.rod(gun(.788,.05),gun(.795,.05),.026,BOOT)

    hub = gun(.095,.146)
    gear.rod(gun(.095,.077),hub,.018,BRASS)
    for j in range(12):
        def rim(i):
            a = math.tau*i/12
            return hub+.062*(math.cos(a)*across+math.sin(a)*forward)
        gear.rod(rim(j),rim(j+1),.014,RED)
        if j%4==0:
            gear.rod(hub,rim(j),.01,RED)
    gear.rod(gun(.224,.062),gun(.224,.112),.035,BRASS)
    for a in (.145,.317,.571,.728):
        gear.rod(gun(a,.05),gun(a+.032,.05),.039,BRASS if a<.2 else RUST)

    # Cubic hose follows the pack and grip throughout the stride.
    a,b,c,e = chest(-.174,.259,.165),chest(-.64,.21,-.13),grip+V((-.32,0,-.62)),gun(0,-.061)
    prev = a
    for j in range(1,21):
        k = j/20
        q = a*(1-k)**3+b*(3*k*(1-k)**2)+c*(3*k*k*(1-k))+e*k**3
        body.rod(prev,q,.032,PIPE)
        body.oval(q,.032,PIPE)
        prev = q

    thighs = []
    for i,s in enumerate((-1,1)):
        shoulder = chest(s*.202,0,.47)
        hand = gun(0,-.016) if i==0 else gun(.266,.025)
        elbow,_ = ik(shoulder,hand,.3,.33,C@V((s*.69,.14,-.74)))
        sleeve = SLEEVE if i else SKIN
        if not i:
            body.oval(shoulder,(.091,.087,.085),SKIN,C)
            def tear(j,k,a):
                z = (.094,.049,-.028-.052*math.cos(5*a))[j]
                return shoulder+C@V((.115*math.cos(a),.116*math.sin(a),z)),(BLUE,COAT,SEAM)[j]
            start = len(body.v)
            body.rings(3,24,tear,False)
            body.f.append(tuple(range(start,start+24)))
            body.tube(chest(-.11,0,.542),shoulder,[(0,.103),(.77,.11),(1,.096)],COAT)
        body.tube(shoulder,elbow,[(0,.089),(.47,.084),(.87,.069),(1,.064)],sleeve)
        if not i:
            for offset,size in ((34,4),(17,3),(45,3)):
                for k in range(size):
                    body.col[-offset+k] = (.15,.073,.039)
        body.oval(elbow,.071,sleeve)
        body.tube(elbow,hand,[(0,.063),(.29,.068),(.83,.039),(1,.033)],sleeve)
        for j in range(5):
            body.rod(elbow.lerp(hand,.29+.09*j),elbow.lerp(hand,.385+.09*j),
                     .069-.004*j,CANVAS if j%2 else (.159,.112,.075))
        if i:
            # Beaten sheet over the shoulder: flat facets, an inner side against looking through, one corner bent up.
            profile = ((-.075,.108),(.028,.126),(.107,.086),(.147,.002),(.149,-.072))
            def guard(j,k,q=1):
                y = (-.128,-.05,.045,.125)[j]
                x,z = profile[k]
                if (j,k)==(0,4):
                    x,z,y = .186,-.028,-.15
                elif (j,k)==(3,4):
                    z = -.035
                elif (j,k)==(1,2):
                    x,z = .092,.07
                q *= .86 if j in (0,3) else 1
                return shoulder+C@V((x*q,y*q,z*q))
            tones = ((.040,.118,.395),(.048,.136,.43),(.030,.085,.30),(.021,.06,.215))
            for j in range(3):
                for k in range(4):
                    col = RUST if (j,k)==(2,3) else tint(tones[k],(1,.8,1.12)[j])
                    plate.panel([guard(j,k),guard(j,k+1),guard(j+1,k+1),guard(j+1,k)],col)
                    plate.panel([guard(j,k,.93),guard(j+1,k,.93),guard(j+1,k+1,.93),guard(j,k+1,.93)],SEAM)
            for j in range(3):                       # lower and outer rim, worn to the metal in places
                plate.rod(guard(j,4),guard(j+1,4),.007,(STEEL,RUST,STEEL)[j])
            for k in range(4):
                for j in (0,3):
                    plate.rod(guard(j,k),guard(j,k+1),.006,(STEEL,RUST,STEEL,SEAM)[(k+j)%4])
            for (j,k),(m,n),u,r,col in (((1,1),(2,1),.3,.022,RUST),((1,2),(1,3),.45,.028,RUST),((2,2),(2,1),.35,.017,STEEL)):
                plate.oval(guard(j,k,1.01).lerp(guard(m,n,1.01),u),(r,r*.7,r*.45),col,C)
            for k in (.38,.57,.77):
                body.rod(shoulder.lerp(elbow,k),shoulder.lerp(elbow,k+.074),.093,SEAM)
        body.rod(elbow.lerp(hand,.68),hand,.053,PANTS)
        body.oval(hand+up*.032,(.055,.063,.038),PANTS,G)
        body.oval(hand,(.057,.068,.062),BOOT,G)

        hip = pel+V((s*.094,0,-.016))
        foot = p['feet'][i].copy()
        foot.y *= .76 if kind=='aim' else .86
        knee,_ = ik(hip,foot,.415,.417,V((s*.18,-1,.06)))
        thighs.append((hip,knee))
        body.tube(hip,knee,[(0,.101),(.26,.114),(.65,.096),(.8,.085),(.91,.093),(1,.08)],PANTS)
        body.oval(knee,.089,PANTS)
        body.tube(knee,foot,[(0,.082),(.21,.092),(.37,.077),(.47,.086),(.56,.074)],PANTS)
        body.rod(knee.lerp(foot,.49),foot,.069,BOOT)
        F = Matrix.Rotation(-p['pitch'][i],3,'X')
        body.oval(foot+F@V((0,-.06,-.03)),(.076,.151,.064),BOOT,F)
        body.rod(knee.lerp(foot,.54),knee.lerp(foot,.62),.081,PANTS)
        if i:
            gear.oval(knee+V((0,-.066,0)),(.093,.059,.105),(.017,.016,.014))

    # Each half follows its thigh, with cloth bridging the two inner edges.
    # Map the unbent panels to the sheet so that repairs move with the cloth.
    def skirt(j,i,a):
        x,y = math.cos(a),math.sin(a)
        fall = .91+.17*math.cos(a*4)+.109*math.sin(17*a)+.075*math.cos(23*a)
        t = j/14
        notch = {2:.36,8:.31,14:.45,20:.27,26:.43,32:.36,39:.52,45:.38}.get(i,0)
        along = .81*t+(fall-.81-notch)*t**3
        left,right = [hip.lerp(knee,along) for hip,knee in thighs]
        seam = left.lerp(right,max(0,min(1,.5+2.5*x)))
        radius = .153+.045*t+(.012+.017*t)*math.cos(11*a)
        v = seam+V((radius*x,radius*y,.084*(1-t)))
        row = 399+295*along
        col = dye(300+(98+52*t)*x if y<0 else 1240-(96+58*t)*x,row,COAT)
        col = tint(col,(1.35-.49*t)*(1+.82*math.cos(11*a)))
        if i in (5,18,36,42):
            col = SEAM
        if j>=13 or (j==12 and i%7<2):
            col = (.055,.025,.012) if j==14 else (.16,.072,.028)
        elif j==12:
            col = (.032,.023,.025)
        return v,col
    body.rings(15,48,skirt,False)
    # Torn tabs hang from the lower seam, each anchored to its own thigh.
    for i,length in ((0,.139),(5,.092),(11,.164),(16,.105),(22,.143),
                     (25,.072),(29,.161),(34,.114),(37,.188),(41,.137),(46,.09)):
        a = math.tau*i/48
        normal = V((math.cos(a),math.sin(a),0))
        left,mid,right = [skirt(11,k,math.tau*k/48)[0]+normal*.013 for k in (i-1,i,i+1)]
        tip = mid+normal*.038-Z*length
        for u,v in ((left,mid),(mid,right)):
            corners = [u,v,v.lerp(tip,.66),u.lerp(tip,.72)]
            plate.panel(corners,COAT if u==left else PANTS)
            plate.panel([corners[3],corners[2],tip],(.087,.036,.014))
    # Duplicate the boundary vertices to keep repairs crisp as the coat swings.
    for k in (9,29):
        def repair(j,i,a):
            a = math.tau*(k+i)/48
            v,_ = skirt(6+j,k+i,a)
            return v+.009*V((math.cos(a),math.sin(a),0)),(.281,.217,.153)
        start = len(body.v)
        body.rings(5,4,repair,False)
        body.f[-16:] = [face for n,face in enumerate(body.f[-16:]) if n%4!=3]
        for j in (0,4):
            for i in (0,2):
                a = body.v[start+4*j+i]
                b = body.v[start+4*j+i+1]
                body.rod(a,a.lerp(b,.8),.006,CANVAS)
    bag = chest(-.248,.045,-.066)
    body.oval(bag,(.093,.126,.148),(.17,.099,.049),C)
    body.box(bag+C@V((-.064,0,.044)),(.032,.108,.068),C)
    body.paint((.218,.139,.08))
    body.rod(bag+C@V((-.098,0,-.067)),bag+C@V((-.098,0,.093)),.02,BELT)
    W = Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,'Z') @ Matrix.Scale(METER,4)
    body.finish('cloth',W)
    gear.finish('equipment',W,.34)
    plate.finish('plate',W,.3)
    mask.finish('mask',W)
    bpy.data.materials['mask'].node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .12


def draw(step):
    if step=='run':
        draw('run_a')
        draw('run_b')
        return
    sc = reset()
    short_shadows()
    preview = step in ('preview','mask')
    if preview:
        rows = [('idle',0),('aim',1),('run',0)]
    elif step in ('run_a','run_b'):
        start = 0 if step=='run_a' else 3
        rows = [('run',t) for t in TABLES['run'][1][start:start+3]]
    else:
        rows = [(step,t) for t in TABLES[step][1]]
    dirs = (0,2,3,5) if preview else range(8)
    if step=='mask':
        rows,dirs = [('idle',0)], [i/2 for i in range(16)]
    for f,(kind,t) in enumerate(rows):
        for col,d in enumerate(dirs):
            flamer(kind,t,d,ground(CW*col+AX,CH*f+AY+(3 if kind=='run' else 4)))
    w,h = CW*len(dirs),CH*len(rows)
    mesh_object('ground',[(-20,-h*PX/SE-20,0),(w*PX+20,-h*PX/SE-20,0),
                (w*PX+20,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    render(sc,'flamer_'+step+'.png',8 if preview else 16,transparent=True)
    if preview:
        c = load(OUT+'/flamer_'+step+'.png',vivid=1.06,contrast=1.08,blue=1.35)
        q = c[c[:,:,3]>242]
        print('luminance, team', (q[:,2::-1]@[.299,.587,.114]).mean()/255,(q[:,4]>128).mean())
        m = (c[:,:,4]>128)&(c[:,:,3]>242)
        rgb = c[:,:,2::-1].astype(float)
        val = rgb.mean(-1)
        print('blue',rgb[m].mean(0),np.percentile(val[m],[10,50,90]),
              'grain',np.abs(np.diff(val,axis=1))[m[:,1:]&m[:,:-1]].mean())
        if step=='mask':
            strip = [tile(c[:,i*256:i*256+256],0,0) for i in (0,4,6,10)]
            comparison([strip],OUT+'/flamer_trial_idle.jpg')
            tiles = [tile(c[:,i*256:i*256+256],0,0)[13:73,50:110] for i in range(16)]
            grid = np.vstack([np.hstack(tiles[j:j+4]) for j in range(0,16,4)])
            jpg(OUT+'/flamer_mask.jpg',grid.repeat(8,0).repeat(8,1))
            return
        strips = [[tile(c[j*240:j*240+240,i*256:i*256+256],0,0) for i in range(4)] for j in (0,2)]
        comparison(strips,OUT+'/flamer_trial.jpg')


def jpg(path,rgb):
    h,w = rgb.shape[:2]
    im = bpy.data.images.new('comparison',width=w,height=h,alpha=False)
    rgba = np.ones((h,w,4),np.float32)
    rgba[:,:,:3] = rgb[::-1]/255.
    im.pixels.foreach_set(rgba.ravel())
    im.file_format='JPEG'
    im.filepath_raw=path
    im.save()


def comparison(rows,path):
    board = np.full((1352,2296,3),[201,170,123],np.uint8)
    ref = picture('gameview.png')
    board[:1024,:1016] = np.rint(ref[:,:1016]*255)
    board[1024:1184,:1016] = board[1023,:1016]
    for j,strip in enumerate(rows):
        for i,tile in enumerate(strip):
            # 160 x 148 HD pixels, relative to the engine origin
            x,y = (i%2)*640,(i//2)*592
            if j or len(rows)==1:
                board[y:y+592,1016+x:1656+x] = tile.repeat(4,0).repeat(4,1)
            start = 574*i+180+172*j
            board[1194:1342,start:start+160] = tile
    # Compare the painted rear and front game views at sprite scale.
    for i,top in enumerate((500,0)):
        patch = ref[top:top+500,1036:1536].reshape(125,4,125,4,3).mean((1,3))
        for x in (34+i*1148,608+i*1148):
            board[1204:1329,x:x+125] = np.rint(patch*255)
    jpg(path,board)


def tile(c,x,y):
    buf = np.full((240,256,3),[201,170,123],np.uint8)
    dest = buf[y:y+c.shape[0],x:x+c.shape[1]]
    dest[:] = np.clip(c[:,:,2::-1]+dest*(1-c[:,:,3:4]/255.),0,255)
    return buf[48:196,20:180]


def pack():
    data = Pack()
    for kind,(off,times) in TABLES.items():
        parts = ('run_a','run_b') if kind=='run' else (kind,)
        sheet = np.vstack([load(os.path.join(OUT,'flamer_'+part+'.png'),
                                vivid=1.06,contrast=1.08,blue=1.35) for part in parts])
        for d in range(8):
            for f in range(len(times)):
                data.add(kind,25,off+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    assert len(data.found)==84
    data.save('flamer')
    check(data.L,data.pal)


def check(level,pal):
    with open(K.R+'bin/HD/flamer.hds','rb') as src:
        blob = src.read()
    magic,version,scale,count,team = struct.unpack_from('<4s4I',blob)
    assert (magic,version,scale,count)==(b'KHDS',1,4,84)
    items = {}
    coverage = []
    for i in range(count):
        h,w0,h0,flip,x,y,w,hgt,pos = struct.unpack_from('<4I4iI',blob,20+i*36)
        pixels = np.frombuffer(blob,np.uint8,5*w*hgt,pos)
        bgra = pixels[:4*w*hgt].reshape(hgt,w,4)
        mask = pixels[4*w*hgt:].reshape(hgt,w)
        assert ((mask>128)&(bgra[:,:,3]>128)).sum()>100
        coverage.append((mask[bgra[:,:,3]>242]>128).mean())
        items[w0,h0,h,flip] = (x,y,bgra)
    print('team coverage min/mean/max',min(coverage),np.mean(coverage),max(coverage))
    mob = level.tab('MOBD')[25]
    def original(kind,slot,f):
        tab = level.u(mob+TABLES[kind][0]+4*slot)
        frame = level.u(tab+4+4*f)
        ox,oy = struct.unpack_from('<ii',level.d,frame)
        image = level.u(frame+12)
        key = (*K.raw_hash(level,image),level.u(image+4)&1)
        return ox,oy,image,key

    seen = set()
    for kind,(off,times) in TABLES.items():
        for slot in range(16):
            tab = level.u(mob+off+4*slot)
            assert tab+4*(len(times)+1) not in level.ptr
            for f in range(len(times)):
                ox,oy,image,key = original(kind,slot,f)
                assert key in items
                seen.add(key)
    assert len(seen)==count
    print('All 176 lookup frames covered, including intermediate slots.')
    sand = np.array([201,170,123])
    board = np.full((1600,1584,3),sand,dtype=np.uint8)
    def pair(row,col,cols,kind,d,f):
        ox,oy,image,key = original(kind,d*2,f)
        w,h,px,_,_ = level.sprite(image)
        idx = np.frombuffer(px,np.uint8).reshape(h,w).repeat(4,0).repeat(4,1)
        stride = board.shape[1]//(2*cols)
        left = (2*col)*stride+stride//2-4*ox
        top = row*160+(103 if row==2 else 96 if row==3 else 88)-4*oy
        orig = board[top:top+h*4,left:left+w*4]
        orig[idx!=0] = np.asarray(pal)[idx[idx!=0]]
        dx,dy,c = items[key]
        y,x = top+dy,left+stride+dx-36
        h,w = c.shape[:2]
        assert y>=0 and x>=0 and y+h<=1600 and x+w<=1584
        dest = board[y:y+h,x:x+w]
        dest[:] = np.clip(c[:,:,2::-1]+dest*(1-c[:,:,3:]/255.),0,255)

    for j,kind in enumerate(('idle','aim','run')):
        for d in range(8):
            pair(j*2+d//4,d%4,4,kind,d,0)
    for j,d in enumerate((2,5)):
        for k,kind in enumerate(('aim','run')):
            n = len(TABLES[kind][1])
            for f in range(n):
                pair(6+2*j+k,f,n,kind,d,f)
    jpg(DESIGN+'check.jpg',board)
    before = K.R+'art/prototype/out/flamer_pass2.hds'     # not in the repository
    if not os.path.exists(before) or not os.path.exists(DESIGN+'check-v3.jpg'):
        return
    old = open(before,'rb').read()
    prior = {}
    for i in range(count):
        h,w0,h0,flip,x,y,w,hgt,pos = struct.unpack_from('<4I4iI',old,20+i*36)
        prior[w0,h0,h,flip] = x,y,np.frombuffer(old,np.uint8,4*w*hgt,pos).reshape(hgt,w,4)
    assert prior.keys()==items.keys()
    def bounds(item):
        x,y,c = item
        v,u = np.where(c[:,:,3]>242)
        return np.array([x+u.min(),y+v.min(),x+u.max(),y+v.max()])
    delta = np.array([bounds(items[k])-bounds(prior[k]) for k in items])
    print('outer growth L T R B',np.max(delta*[-1,-1,1,1],axis=0))
    def strip(pack):
        result = []
        for d in (0,2,3,5):
            ox,oy,_,key = original('run',d*2,0)
            x,y,c = pack[key]
            result.append(tile(c,x+4*(AX-ox),y+4*(AY-oy)))
        return result
    comparison([strip(prior),strip(items)],DESIGN+'wasteland.jpg')
    side = np.concatenate([picture('check-v3.jpg'),picture('check.jpg')],axis=1)
    jpg(OUT+'/flamer_review.jpg',np.rint(side[::2,::2]*255))


if __name__=='__main__':
    step = sys.argv[-1]
    if step=='all':
        for animation in TABLES:
            draw(animation)
        pack()
    elif step=='pack':
        pack()
    elif step=='check':
        data = Pack()
        check(data.L,data.pal)
    else:
        draw(step)
