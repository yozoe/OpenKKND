"""Sapper, belly hit. Run preview, render, pack and check through the Blender queue."""
import os, sys, struct, subprocess, math
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import sapper as T
from sapper import V, rot, ik, np, load
import death_pack

OUT=os.path.join(T.OUT,'sapper_death_')
W,H,X,Y=46,44,23,24


class Fall:
    def __init__(self,f):
        self.f=f
        # Pelvis, spinal flexion, direction of lean, roll, cervical flexion, head turn.
        x,y,z,bend,yaw,roll,nod,turn=[
            (0,0,.915,.05,0,0,-.17,0),
            (0,.042,.903,.32,.01,-.07,-.41,0),
            (.012,.073,.854,.58,.045,-.12,-.16,.06),
            (.024,.095,.768,.78,.02,-.06,.14,.08),
            (.009,.067,.65,.85,-.06,.06,.22,.11),
            (-.023,.01,.528,.83,-.14,.15,.25,.16),
            (-.065,-.061,.445,.95,-.24,.24,.22,.23),
            (-.11,-.136,.371,1.365,-.34,.38,.12,.36),
            (-.139,-.19,.295,1.795,-.39,.52,.084,.84),
            (-.153,-.205,.253,1.69,-.41,.46,.04,1.01),
            (-.159,-.215,.221,1.69,-.42,.41,.077,1.10),
            (-.16,-.217,.21,1.68,-.42,.39,.075,1.14)][f]
        self.p=V((x,y,z))
        self.C=rot(yaw)@rot(bend,'X')@rot(roll)
        self.H=rot(yaw)@rot(bend+nod,'X')@rot(turn)
        self.D=self.C@rot([0,-.09,-.15,-.08,.04,.09,.03,-.13,.06,-.42,-.96,-.88][f],'X')@rot(
            [0,0,.04,.05,.06,.02,-.04,-.12,-.46,-.67,-.73,-.69][f],'Y')
        swing=[0,0,0,0,0,0,.09,.4,.82,1,.91,.87][f]
        self.center=self.p+self.C@V((-.065*swing,.225+.075*swing,.007+.084*swing))

    def body(self):
        return self.p,self.C,self.H

    def drum(self,x,y,z):
        return self.center+self.D@V((x,y,z))

    def spill(self,j,x,y,z,rod,cord,red,black,brass):
        if self.f<7 or j not in (0,3):
            return False
        k=self.f-7
        offset,angle,spin=([
            ((-.019,-.036,0),0,0),((-.112,-.115,-.022),.18,.26),
            ((-.204,-.195,-.205),.29,.7),((-.74,-.44,.03),1.57,.92),
            ((-.82,-.47,.028),1.57,1.04)] if j==0 else [
            ((0,0,0),0,0),((-.035,-.043,.016),-.1,.18),
            ((-.141,-.096,-.195),-.22,.45),((-.71,-.312,.072),1.28,.6),
            ((-.775,-.318,.028),1.57,.48)])[k]
        c=V(offset)
        if k<3:
            c+=self.drum(x,y,(z+.067)/2)
            R=rot(-spin)@self.D@rot(angle,'X')
        else:
            R=rot(-spin)@rot(angle,'X')
        half=(z-.067)/2
        point=lambda a,b: c+R@V((a,0,b))
        rod(point(0,-half),point(0,half),.027,red)
        rod(point(0,half),point(0,half+.005),.012,black)
        cord([point(.016*(1-math.cos(q)),half+.034*math.sin(q)) for q in np.linspace(0,math.pi,6)],.0045,brass)
        return True

    def trim(self,knee,foot):
        q=V((0,0,-1)).rotation_difference((foot-knee).normalized())
        return T.Matrix.Identity(3).to_quaternion().slerp(q,min(1,self.f/5)).to_matrix()

    def leg(self,s,hip,foot):
        f=self.f
        angle=[0,0,0,.08,.32,.71,1.14,1.65,2.23,2.55,2.72,2.78][f]
        F=rot(s*(.12+.13*angle))@rot(angle,'X')
        if f<=5:
            # Pivot around the toes while the heels rise.
            foot+=rot(s*.12)@V((0,-.194,-.089))-F@V((0,-.194,-.089))
            if f>=4:
                # The trailing foot lifts first and catches briefly behind him.
                foot[1]+=([.042,.206] if s<0 else [.095,.29])[f-4]
                foot.z+=.025 if f==4 else .012
            knee,foot=ik(hip,foot,.432,.444,V((s*(.17+.045*f),-1,.05)))
        else:
            # Shins fold outward, with the right knee tucked nearer the ribs.
            q=([(-.35,-.335,.12),(-.445,-.344,.107),(-.537,-.155,.105),
                (-.54,-.065,.104),(-.54,.01,.104),(-.54,.04,.104)] if s<0 else
               [(.224,-.324,.184),(.262,-.27,.12),(.248,-.084,.106),
                (.188,.061,.105),(.135,.13,.104),(.102,.153,.104)])[f-6]
            dz=q[2]-hip.z
            knee=hip+V((q[0]-hip[0],q[1]-hip[1],0)).normalized()*math.sqrt(.432**2-dz**2)
            knee.z=q[2]
            height=[.206,.207,.171,.135,.123,.122][f-6]
            reach=math.sqrt(.444**2-(height-knee.z)**2)
            foot=knee+V((.236 if s<0 else -.12,.41,0)).normalized()*reach
            foot.z=height
        return hip,knee,foot,F

    def arm(self,s,sh):
        # Fold hands over the apron, then reach past the brow with the gauntlet.
        f=self.f
        right=s<0
        local=([(-.17,-.262,.043),(-.083,-.26,.118),(.016,-.24,.166),
                (.064,-.224,.18),(.014,-.242,.208),(-.095,-.263,.272)] if right else
               [(.145,-.19,.01),(.063,-.222,.061),(-.018,-.202,.083),
                (-.064,-.197,.098),(-.086,-.2,.109),(-.089,-.195,.122)])[min(5,f-1)]
        hand=self.p+self.C@V(local)
        pole=self.C@V((s*.83,-.08,-.72))
        if f>=7:
            hand=V(([(-.408,-.735,.186),(-.49,-.981,.07),(-.477,-1.014,.083),
                      (-.46,-1.036,.064),(-.451,-1.043,.062)] if right else
                    [(-.145,-.349,.108),(-.199,-.421,.062),(-.204,-.448,.063),
                     (-.211,-.453,.062),(-.213,-.454,.062)])[f-7])
            pole=V((s,.2,.012 if right and f>=8 else -.07))
        return ik(sh,hand,.314,.325,pole)

    def apron(self,top,mid,lane,u,side,t,half,crease,z):
        end=V((lane*(.094+.015*t)+u*half,mid.y+side*(.15+crease+.009*t*t),mid.z))
        a=top.lerp(end,min(1,t*2.7))
        b=self.p+V((lane*(.086+.069*t)+u*half,z-.08,side*.15+crease-.18*t*t))
        b.z=max(.012+crease,b.z)
        return a.lerp(top.lerp(b,min(1,3*t)),[0,0,0,.02,.09,.24,.46,.72,.95,1,1,1][self.f])

    def contact(self,verts):
        for i,v in enumerate(verts):
            if v[2]<.003:
                verts[i]=(v[0],v[1],.003)


def draw(preview):
    sc=T.reset()
    T.short_shadows()
    tex=T.texture()
    dirs=(1,3,5,7) if preview else range(8)
    # Share one posed mesh across all eight views, rotating about its ground anchor.
    for f in range(12):
        before=set(sc.objects)
        T.model('idle',0,4,V((0,0,0)),tex,Fall(f) if f else None)
        for ob in set(sc.objects)-before:
            base=ob.matrix_world.copy()
            for row,d in enumerate(dirs):
                obj=ob if not row else ob.copy()
                if row:
                    sc.collection.objects.link(obj)
                at=T.ground(f*W+X,row*H+Y)
                # Four shared idle sprites. Ease the camera azimuth out of that
                # quantisation during the hit, keeping a single physical take.
                idle=(0,0,2,4,4,4,6,8)[d]
                heading=d+(idle-d)*(1,.76,.43,.14,0)[min(f,4)]
                obj.matrix_world=T.Matrix.Translation(at)@T.Matrix.Rotation(math.pi-heading*math.pi/4,4,'Z')@base
    w,h=12*W,len(dirs)*H
    a,b=w*T.PX+20,-h*T.PX/T.SE-20
    T.mesh_object('ground',[(-20,b,0),(a,b,0),(a,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    T.camera(sc,w,h,4)
    path=OUT+('preview.png' if preview else 'sheet.png')
    T.render(sc,os.path.basename(path),4 if preview else 16,transparent=True)
    if preview:
        px=load(path,vivid=1.03,contrast=1.04)
        cells=px.reshape(4,H*4,12,W*4,5)[:,15:159,:,26:158].reshape(576,-1,5)
        rgb=np.clip(cells[:,:,2::-1]+(1-cells[:,:,3:4]/255)*[199,164,116],0,255).astype(np.uint8)
        T.K.png(OUT+'poses.png',len(rgb[0]),len(rgb),rgb.tobytes())


def pack():
    sheet=load(OUT+'sheet.png',vivid=1.03,contrast=1.04)
    cells=sheet.reshape(8,H*4,12,W*4,5)
    edge=max(cells[:,[0,-1],:,:,3].max(),cells[:,:,:,[0,-1],3].max())
    assert edge<42,edge
    sheet[sheet[...,3]<=max(6,int(edge))]=0
    death_pack.save('sapper',6,[[(cells[d,:,f],-4*X,-4*Y) for f in range(12)] for d in range(8)])


def check():
    def read(name):
        with open(death_pack.HD+name+'.hds','rb') as stream:
            data = stream.read()
        magic,version,size,count,_ = struct.unpack_from('<4s4I',data)
        assert (magic,version,size)==(b'KHDS',1,4)
        records = {}
        for i in range(count):
            rec = struct.unpack_from('<4I4iI',data,20+36*i)
            x,y,w,h,o = rec[4:]
            img = np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
            mask = np.frombuffer(data,np.uint8,w*h,o+4*w*h).reshape(h,w)
            records[rec[:4]] = x,y-(death_pack.LIFT if name.endswith('_death') else 0),img,mask
        assert len(records)==count
        return records

    def tile(rec,ox=0,oy=0):
        x,y,img,mask = rec
        x,y = x+128-ox,y+120-oy
        h,w = mask.shape
        assert 0<x and x+w<256 and 0<y and y+h<240
        a = np.zeros((240,256,5),np.uint8)
        a[y:y+h,x:x+w,:4] = img
        a[y:y+h,x:x+w,4] = mask
        return a

    L = T.K.L(T.K.R+'bin/LEVELS/640/SPRITES.LVL')
    live = read('sapper')
    death = read('sapper_death')
    assert len(death)==96
    rows,compare,coverage = [],[],[]
    for d in range(8):
        frame = L.u(L.u(L.tab('MOBD')[63]+2112+d*8)+4)
        ox,oy = struct.unpack_from('<ii',L.d,frame)
        im = L.u(frame+12)
        w,h,key = T.K.raw_hash(L,im)
        idle = tile(live[key,w,h,L.u(im+4)&1],ox*4,oy*4)
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_06%d%02d'%(d,f)).ljust(32,b'\0'):
                key = (key^b)*0x01000193 & 0xffffffff
            a = tile(death[key,32,1,0])
            solid = a[:,:,3]>220
            blue = a[:,:,0].astype(float)-a[:,:,2]
            mask = a[:,:,4]>128
            assert mask[solid & (blue>26)].mean()>.95
            assert not mask[solid & (blue< -25)].any()
            coverage.append(mask[solid].mean())
            row.append(a)
        diff = np.abs(idle[:,:,:4].astype(float)-row[0][:,:,:4])
        error = diff[(idle[:,:,3]>64)|(row[0][:,:,3]>64)].mean()
        yy,xx = np.nonzero(row[-1][...,3]>220)
        offset = math.hypot(xx.mean()-128,yy.mean()-120)/4
        print('idle',d,'mean channel error',round(error,2),'rest centre',round(offset,2))
        assert offset<8 and error<10
        compare.append(np.concatenate([idle,row[0]],1))
        rows.append(row)
    print('mask range',min(coverage),max(coverage))
    a = np.array(rows)
    ys,xs = np.nonzero((a[...,3]>6).any(axis=(0,1)))
    y0,y1,x0,x1 = ys.min()-6,ys.max()+7,xs.min()-6,xs.max()+7
    def show(path,img,zoom):
        rgb = np.clip(img[:,:,2::-1]+(1-img[:,:,3:4]/255)*[199,164,116],0,255).astype(np.uint8)
        rgb = rgb.repeat(zoom,0).repeat(zoom,1)
        T.K.png(path,len(rgb[0]),len(rgb),rgb.tobytes())
    cropped = a[:,:,y0:y1,x0:x1]
    board = np.concatenate([np.concatenate(row,1) for row in cropped])
    show(OUT+'check.png',board,3)
    for d,row in enumerate(cropped):
        show(OUT+'row%d.png'%d,np.concatenate(row,1),3)
    show(OUT+'overview.png',board,1)
    # Replay all views from the decoded pack at 20 fps with a hold at impact.
    w,h = 2*(x1-x0),2*(y1-y0)
    with open(OUT+'play.html','w') as file:
        file.write(f"""<!doctype html><title>Sapper · 20 fps</title>
<style>
body {{ background:#252422; display:grid; grid-template-columns:repeat(4,{w}px);
        gap:4px; justify-content:center; align-content:center; min-height:95vh }}
div {{ width:{w}px; height:{h}px; background-image:url(sapper_death_overview.png);
       background-size:{12*w}px {8*h}px; image-rendering:pixelated;
       animation:fall 1.2s steps(11,end) infinite }}
@keyframes fall {{ 0% {{background-position-x:0}}
                   45.833333%,100% {{background-position-x:-{11*w}px}} }}
</style>""")
        for d in range(8):
            file.write(f'<div style="background-position-y:-{h*d}px"></div>')
    show(OUT+'idle.png',np.concatenate(compare),1)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',OUT+'check.png',
                    '--out',T.DESIGN+'death.jpg'],check=True)


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        pack()
    elif step=='check':
        check()
