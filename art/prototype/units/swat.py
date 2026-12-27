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
    return parts + [("box",(0,.25+i*.047,.098),(.016,.016,.004),black) for i in range(6)]


def build():
    import rifleman as r
    from common import bpy
    from mathutils import Vector
    # The rig is local to this Blender invocation. Project the SWAT drawing
    # onto new meshes using the shared bilinear sampler and bone transforms.
    r.FRONT, r.BACK, r.SIDE, r.FOOT, r.PPM = 393,1377,893,856,456.
    im = bpy.data.images.load(DESIGN+"turnaround.png")
    w,h = im.size
    assert (w,h) == (1774,887)
    a = np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(h,w,4)[::-1,:,:3].copy()
    a[a.min(2)>.64] = (.11,.18,.35)
    blue = (a[:,:,2]-a[:,:,0]>.10)
    a[blue] = np.clip(a[blue]*(.69,1.44,1.36),0,1)
    r._S.update(rgb=a,mask=blue)
    r.gun_parts = gun
    r.GLOVE = (.013,.012,.012)
    r.SKIN = (.021,.019,.018)  # Covered fingertips

    # Recolour after relief so the original folds and outlines stay fixed.
    armour = (.155,.158,.165)
    leather = (.132,.125,.119)
    navy = (.100,.153,.256)

    def tint(c, base):
        shade = np.clip(c.mean(1,keepdims=True)/.31, .45, 1.85)
        return shade * base

    class Swat(r.Body):
        def profile(self, points, bone, side=0, power=2.5, colour=armour):
            # Row, centre offset, half-width, front and rear profile columns.
            p = np.array(points).T
            rows = np.linspace(*p[0,[0,-1]],max(8,int(np.ptp(p[0])/3)))
            x,width,y,b = [np.interp(rows,p[0],q) for q in p[1:]]
            v,f = r.loft(rows,(x-width)/456,(x+width)/456,(y-893)/456,(b-893)/456,40,power)
            self.add(v,f,[(bone,1)],side,None,.005)
            if colour is not None:
                self.c[-1] = tint(self.c[-1], colour)

        def torso(self):
            self.profile([(108,0,34,858,926),(145,0,52,849,940),(180,0,85,828,953),
                          (228,0,83,816,951),(292,0,73,822,942),(358,0,67,828,939)],"chest")
            self.profile([(320,0,69,824,936),(366,0,78,821,937),(410,0,74,824,941),
                          (449,0,53,844,929)],"pel")

        def head(self):
            self.profile([(17,0,9,872,895),(22,0,22,857,909),(34,0,34,842,924),
                          (53,0,41,832,934),(83,0,42,828,935),(94,0,34,836,917),
                          (112,0,26,842,895),(124,0,15,856,890)],"head",1)
            self.profile([(55,0,39,825,858),(62,0,43,822,865),(87,0,38,825,860),
                          (92,0,25,831,850)],"head",1,3.5,(.088,.101,.113))
            for s in (-1,1):
                self.profile([(55,s*39,4,885,906),(72,s*39,10,875,917),
                              (92,s*39,5,885,907)],"head",1)

        def leg(self,i):
            s = 2*i-1
            def legpart(bone,points,side=0,colour=navy):
                self.profile([(y,s*x,w,f,b) for y,x,w,f,b in points],(bone,i),side,colour=colour)
            legpart("thigh",[(386,46,39,831,933),(437,51,48,824,945),(511,60,46,836,943),
                             (547,63,42,838,939),(600,69,32,849,919)])
            legpart("shin",[(558,69,33,845,930),(611,73,34,850,932),(659,78,43,851,942),
                            (688,83,33,863,930),(699,84,37,859,939),(776,94,27,867,928),
                            (815,98,29,861,930)],1,None)
            boots = self.v[-1][:,2] < r.Z(688)
            self.c[-1][boots] = tint(self.c[-1][boots],leather)
            self.c[-1][~boots] = tint(self.c[-1][~boots],navy)
            legpart("foot",[(764,98,26,866,925),(796,98,30,850,931),(827,98,36,805,939),
                            (854,98,39,799,941)],1,leather)
            legpart("shin",[(562,68,18,840,868),(593,69,32,827,870),(630,70,17,840,865)],colour=(.055,.345,.80))
            legpart("thigh",[(444,80,22,839,921),(461,82,27,831,923),(528,85,21,840,924)],colour=leather)

        def arm(self,i):
            s = 2*i-1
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
                c = r.sample(393+v[:,0]*456,856-v[:,2]*456)
                c[c[:,2]<c[:,0]+.055] = (.08,.16,.33)
                if i and bone=="fore":
                    guard = (np.repeat(t,28)>.035)&(np.repeat(t,28)<.207)&(np.tile(x,32)>.18)
                    c[guard] = (.235,.226,.22)
                    v[guard] += np.array(cross)*.019
                self.add(v,f,[((bone,i),1)],color=c)

        def gear(self):
            self.box((344,443),(176,237),809,831,"chest")
            self.box((1325,1429),(166,294),935,963,"chest","back")
            for x in (302,432):
                self.box((x,x+52),(330,386),803,853,"pel")
            for c in self.c[-4:]:
                c[:] = tint(c, armour)
            self.roll = self.n

    r._B[:] = [Swat()]
    return r.soldier


def render_sheet(kind):
    from common import reset, short_shadows, camera, render, mesh_object, ground, PX, SE, METER, Vector
    scene = reset()
    short_shadows()
    model = build()
    preview = kind == "preview"
    rows = [("idle",0),("aim",1),("run",0)] if preview else [(kind,i) for i in range(TABLES[kind][1])]
    dirs = [0,2,3,4] if preview else range(8)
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
    render(scene,"swat_"+kind+".png",6 if preview else 32,transparent=True)


def pack():
    from hdpack import Pack,load
    p = Pack()
    for kind,(offset,count) in TABLES.items():
        sheet = load(OUT+kind+".png",vivid=1.15,contrast=1.14,blue=1.35)
        for d in range(8):
            for f in range(count):
                p.add(kind,MOBD,offset+8*d,d,f,sheet,d,f,(CW,CH),(AX,AY))
    assert len(p.found)==86
    p.save("swat")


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
        # Only the sleeves, knees and navy cloth carry team colour.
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
