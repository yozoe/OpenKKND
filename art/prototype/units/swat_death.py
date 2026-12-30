"""Queued Blender steps: preview, render, pack, check. Local forward is -Y."""
import math
import os
import struct
import subprocess
import sys
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import swat
from common import (Matrix, Vector as V, reset, short_shadows, camera, render,
                    mesh_object, ground, PX, SE, METER, bpy)
import rifleman as r
from soldier import ik, pose
from hdpack import load
import death_pack

OUT = swat.OUT + "fall_"
W, H, AX, AY = 52, 48, 24, 26
J = r.REST


def rot(axis, degrees):
    return Matrix.Rotation(math.radians(degrees), 3, axis)


def transform(v, R, at):
    return v @ np.array(R).T + np.array(at)


def idle_dir(d):
    return V((.92,-.32,-.32) if d in (0,4) else
             (.08,-.86,-.72) if d in (2,6) else (.47,-.60,-.83))


def weapon(d, f, pel, C):
    # Transfer from the three idle holds to a common release. Rotate about
    # the centre of mass in flight, then pivot the stock down on contact.
    aim = idle_dir(d).normalized().lerp(idle_dir(1).normalized(), min(1,f/3))
    if f < 4:
        grip = pel + C @ V((-.15,-.245,.27)) + V(((0,.022,.087,.206)[f],-.023*f,.027*f))
        aim = rot("Z", (0,5,9,6)[f]) @ aim
        aim.z += (0,.09,.19,.23)[f]
    else:
        aim = V(((.55,.42,.27,.14,.08,.065,.06,.06)[f-4],-1,
                 (-.65,-.49,-.29,-.11,0,.025,0,0)[f-4]))
    aim.normalize()
    side = aim.cross(V((0,-.55,.85))).normalized()
    G = Matrix((side,aim,side.cross(aim))).transposed() @ rot("Y",(0,0,4,11,24,42,62,80,90,94,90,90)[f])
    if f >= 4:
        centre = V(((.339,.509,.67,.81,.904,.927,.932,.932)[f-4],
                    (-.185,-.131,-.077,-.023,.031,.051,.057,.057)[f-4],
                    (.996,.839,.631,.361,.049,.082,.049,.049)[f-4]))
        grip = centre - G @ V((0,.19,.052))
    return grip,G


def skeleton(d,f):
    # Backward impulse, seat contact, then the roll takes the shoulder load.
    y,z,back,hips,roll,nod,turn = [
        (0,.905,-math.degrees(.05),0,0,-math.degrees(.015),0),
        (.038,.899,12,2,-2,1,0),
        (.092,.862,19,6,-4,27,-3),
        (.168,.792,20,11,-5,39,-6),
        (.26,.676,21,17,-6,43,-8),
        (.352,.517,25,27,-7,44,-10),
        (.42,.325,35,42,-8,49,-12),
        (.462,.153,54,64,-9,60,-14),
        (.473,.156,82,81,-10,100,-19),
        (.472,.163,78,82,-15,95,-32),
        (.471,.15,81,84,-19,103,-46),
        (.471,.15,81,84,-18,104,-51)][f]
    pel = V((-.045*min(1,f/8),y,z))
    C = rot("X",-back) @ rot("Z",roll)
    P = rot("X",-hips) @ rot("Z",roll*.46)
    head = rot("X",-nod) @ rot("Z",turn)
    chest = lambda q: pel + C @ (q-r.PEL)
    neck = chest(J["neck"])
    neck.z -= (0,0,0,0,0,0,0,0,.102,.08,.104,.105)[f]
    bones = dict(pel=(P,r.PEL,pel),chest=(C,r.PEL,pel),head=(head,J["neck"],neck))
    grip,G = weapon(d,f,pel,C)
    hands = []
    for i,s in enumerate((-1,1)):
        hip = pel + P @ (J["hip",i]-r.PEL)
        # Heels break free in turn as the pelvis reaches the sand.
        x,y,z,pitch,open_angle = ([
            (.17,.05,.118,0,0)]*5 + [
            (.19,.043,.128,10,4),(.218,-.015,.154,29,10),
            (.252,-.125,.194,53,19),(.301,-.26,.169,78,29),
            (.326,-.303,.093,91,39),(.327,-.305,.074,96,45),
            (.327,-.305,.074,96,46)] if not i else [
            (.17,-.05,.118,0,0)]*6 + [
            (.183,-.054,.126,9,7),(.222,-.072,.146,22,15),
            (.265,-.095,.128,32,23),(.288,-.109,.142,38,30),
            (.291,-.11,.142,39,34),(.291,-.11,.142,39,34)])[f]
        t = max(0,(min(f,10)-3)/7)
        pole = V((s*(.12+t*(1.45 if i else .54)), -1+t, .1+.9*t))
        knee,ankle = ik(hip,V((s*x,y,z)),r.L_THIGH,r.L_SHIN,pole)
        ref = knee-(hip+ankle)/2 + pole*.06
        bones["foot",i] = (rot("Z",s*open_angle*.55) @ rot("X",-pitch)
                           @ rot("Z",s*(5.73+open_angle*.45)),J["an",i],ankle)
        sh = chest(J["sh",i])
        hand = grip + G @ (V((0,.27,.012) if i else (0,-.012,-.028))*1.1)
        pole_arm = C @ V((s*.75,.25,-.65))
        if f >= 4:
            # Separate reach and elbow planes for the bracing and trailing arms.
            hand = V(([
                (-.107,-.231,1.031),(-.318,-.091,.945),(-.532,.117,.748),
                (-.709,.412,.432),(-.802,.697,.064),(-.818,.79,.096),
                (-.811,.829,.055),(-.807,.835,.054)] if not i else [
                (.415,-.215,.928),(.499,-.119,.819),(.541,.037,.692),
                (.483,.206,.504),(.48,.453,.161),(.499,.526,.099),
                (.488,.55,.064),(.493,.545,.055)])[f-4])
            pole_arm = pole_arm.lerp(V((s*.78,.86,-.57 if i else -.12)),min(1,(f-3)/5))
        el,wr = ik(sh,hand-(hand-sh).normalized()*.045,r.L_ARM,r.L_FORE,pole_arm)
        hand = wr+(hand-wr).normalized()*.045
        hands.append((hand,wr,pole_arm))
        for name,a,b,start,end,src,dst in [
            ("thigh","hip","kn",hip,knee,V((0,-1,0)),ref),
            ("shin","kn","an",knee,ankle,V((0,-1,0)),ref),
            ("arm","sh","el",sh,el,V((s*.25,1,0)),el-(sh+wr)/2+pole_arm*.02),
            ("fore","el","wr",el,wr,V((s*.25,1,0)),el-(sh+wr)/2+pole_arm*.02)]:
            origin = J[a,i]
            axis = J[b,i]-origin
            scale = Matrix.Diagonal((1,(end-start).length/axis.length,1))
            bones[name,i] = (r.frame(end-start,dst) @ scale @ r.frame(axis,src).transposed(),origin,start)
    return bones,hands,grip,G


def vertices(ob):
    a = np.empty(len(ob.data.vertices)*3,np.float32)
    ob.data.vertices.foreach_get("co",a)
    return a.reshape(-1,3)


def posed(d,f,gun,balls):
    bones,hands,grip,G = skeleton(d,f)
    B = r.body()
    body = np.empty_like(B.V)
    for name,index,_ in B.w:
        R,a,b = bones[name]
        v = transform(B.V[index]-np.array(a),R,b)
        if name == ("thigh",1) and len(index)==1320:
            # The rag opens from the left belt seam and trails along the sand.
            t = np.tile(np.repeat(np.linspace(0,1,20),33),2)
            u = np.tile(np.linspace(-1,1,33),40)
            weight = max(0,min(1,(f-4)/5))
            spread = np.stack([.147+t*(.49+.8*(.54-B.V[index,2]+.57*(1-t)))+.045*u,
                               .46-.32*t+.19*u+(B.V[index,2]-.8)*.23,
                               .135*(1-t)**6+.012+.009*np.sin(13*u+4*t)],1)
            spread[660:,2] -= .006
            v += weight*(spread-v)
        if f>=8 and name in ("chest","pel"):
            # Compress the blanket and satchel against the floor while
            # preserving the curvature of their visible sides.
            z = v[:,2]
            depth = (.116,.065,.142,.139)[f-8] if name=="chest" else .035
            soft = np.clip((.11-z)/(.11+depth),0,1)
            v[:,2] += depth*soft**2
        body[index] = v
    gloves = []
    for i,(hand,wr,pole) in enumerate(hands):
        F = r.frame(hand-wr,pole)
        Q = G if f<4 else F
        for p,R,size in [(wr.lerp(hand,.75),Q,(.046,.05,.046)),
                         (wr.lerp(hand,.25),F,(.041,.055,.041)),
                         (hand+Q@V(((2*i-1)*.012,.018,.012)),Q,(.044,.036,.026))]:
            gloves.append(transform(balls*size,R,p))
    gloves = np.concatenate(gloves)
    for v in (body,gloves):
        v[:,2] = np.maximum(v[:,2],.001)
    rifle = transform(gun,G,grip)
    rifle[:,2] -= min(0,rifle[:,2].min()-.001)
    return body,gloves,rifle


def sheet(preview):
    from soldier import _unit
    scene = reset()
    short_shadows()
    model = swat.build()
    model(change=dict(gdir=idle_dir(1)))
    templates = [bpy.data.objects[n] for n in ("body","hands","gun")]
    _,_,p,R = skeleton(1,0)
    gun = (vertices(templates[2])-np.array(p)) @ np.array(R)
    balls = np.array(_unit()[0])
    dirs = (1,3,5,7) if preview else range(8)
    cache = {}
    for j,d in enumerate(dirs):
        for f in range(12):
            key = (d%4 if f<3 else 0,f)
            if key not in cache:
                cache[key] = []
                for ob,v in zip(templates,posed(d,f,gun,balls)):
                    me = ob.data.copy()
                    me.vertices.foreach_set("co",v.astype(np.float32).ravel())
                    me.update()
                    cache[key].append(me)
            at = ground(f*W+AX,j*H+AY)
            for ob,me in zip(templates,cache[key]):
                copy = ob.copy()
                copy.data = me
                scene.collection.objects.link(copy)
                copy.matrix_world = (Matrix.Translation(at) @ Matrix.Rotation(math.pi-d*math.pi/4,4,"Z")
                                     @ Matrix.Scale(METER*.78,4))
    for ob in templates:
        bpy.data.objects.remove(ob,do_unlink=True)
    w,h = W*12,H*len(dirs)
    x,y = w*PX+20,-h*PX/SE-20
    mesh_object("ground",[(-20,y,0),(x,y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(scene,w,h,4)
    name = "preview" if preview else "render"
    render(scene,"swat_fall_"+name+".png",8 if preview else 22,transparent=True)
    if preview:
        board(cells(name),OUT+"preview.jpg",2)


def cells(name):
    a = load(OUT+name+".png",vivid=1.15,contrast=1.14,blue=1.12)
    return [[(p,-AX*4,-AY*4) for p in np.split(row,12,1)] for row in np.split(a,len(a)//(4*H))]


def motion(canvas,rows,path):
    """Lossless looping APNG, one fixed anchor per direction."""
    import zlib
    def chunk(tag,buf):
        return struct.pack(">I",len(buf))+tag+buf+struct.pack(">I",zlib.crc32(tag+buf))
    width,height = 184*4,184*(rows//4)
    with open(path,"wb") as out:
        out.write(b"\x89PNG\r\n\x1a\n")
        out.write(chunk(b"IHDR",struct.pack(">IIBBBBB",width,height,8,2,0,0,0)))
        out.write(chunk(b"acTL",struct.pack(">II",12,0)))
        seq = 0
        for f in range(12):
            a = canvas[:,184*f:184*(f+1)].reshape(rows//4,4,184,184,3)
            a = a.transpose(0,2,1,3,4).reshape(height,width,3)
            out.write(chunk(b"fcTL",struct.pack(">IIIIIHHBB",seq,width,height,0,0,1,15,0,0)))
            seq += 1
            buf = zlib.compress(b"".join(b"\0"+line.tobytes() for line in a))
            if f:
                out.write(chunk(b"fdAT",struct.pack(">I",seq)+buf))
                seq += 1
            else:
                out.write(chunk(b"IDAT",buf))
        out.write(chunk(b"IEND",b""))


def board(rows,path,zoom):
    canvas = np.empty((len(rows)*184,12*184,3),np.uint8)
    for j,row in enumerate(rows):
        for f,(px,x,y) in enumerate(row):
            tile = canvas[j*184:(j+1)*184,f*184:(f+1)*184]
            tile[:] = (204,169,117) if j%2 else (215,181,131)
            yy,xx = np.where(px[...,3]>6)
            a,b = xx.min(),yy.min()
            x,y = 92+x+a,102+y+b
            p = px[b:yy.max()+1,a:xx.max()+1]
            dest = tile[y:y+len(p),x:x+p.shape[1]]
            assert dest.shape[:2]==p.shape[:2],(j,f,x,y,p.shape)
            dest[:] = np.minimum(255,p[...,2::-1]+dest*(1-p[...,3:4]/255))
    if len(rows)>=4:
        motion(canvas,len(rows),OUT+"motion.png")
    canvas = canvas.repeat(zoom,0).repeat(zoom,1)
    swat.K.png(OUT+"board.png",canvas.shape[1],len(canvas),canvas.tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","97",OUT+"board.png","--out",path],check=True)


def readpack(name):
    data = open(death_pack.HD+name+".hds","rb").read()
    magic,version,scale,n,team = struct.unpack_from("<4s4I",data)
    assert (magic,version,scale)==(b"KHDS",1,4)
    if name=="swat_death":
        assert team==death_pack.TEAM
    items = {}
    for i in range(n):
        key,ow,oh,m,x,y,w,h,o = struct.unpack_from("<4I4iI",data,20+i*36)
        if name.endswith("_death"):
            y -= death_pack.LIFT
        px = np.frombuffer(data,np.uint8,w*h*4,o).reshape(h,w,4)
        mask = np.frombuffer(data,np.uint8,w*h,o+w*h*4).reshape(h,w,1)
        items[key,ow,oh,m] = (np.concatenate((px,mask),2),x,y)
    assert len(items)==n
    return items


def idle():
    level = swat.K.L(swat.K.R+"bin/LEVELS/640/SPRITES.LVL")
    base = level.tab("MOBD")[swat.MOBD]+swat.TABLES["idle"][0]
    packed = readpack("swat")
    for d in range(8):
        f = level.u(level.u(base+8*d)+4)
        ox,oy = struct.unpack_from("<ii",level.d,f)
        im = level.u(f+12)
        w,h,key = swat.K.raw_hash(level,im)
        px,x,y = packed[key,w,h,level.u(im+4)&1]
        yield px,x-4*ox,y-4*oy


def check():
    packed = readpack("swat_death")
    assert len(packed)==96
    rows,coverage,pairs = [],[],[]
    for d,standing in enumerate(idle()):
        row = []
        for f in range(12):
            key = 0x811c9dc5
            for byte in (b"#die_04%d%02d"%(d,f)).ljust(32,b"\0"):
                key = (key^byte)*0x01000193 & 0xffffffff
            px,x,y = packed[key,32,1,0]
            assert (px[...,:3]<=px[...,3:4]).all()
            mask = px[...,4]>128
            opaque = px[...,3]>220
            coverage.append(mask[opaque].mean())
            assert coverage[-1]>.15
            assert (px[...,0][mask&opaque]>px[...,2][mask&opaque]).all()
            row.append((px,x,y))
        rows.append(row)
        pairs.extend([standing,row[0],row[-1]])
    print("Mask coverage",min(coverage),max(coverage))
    board([pairs[:12],pairs[12:]],OUT+"idle.jpg",2)
    board(rows,swat.DESIGN+"death.jpg",3)


if __name__ == "__main__":
    step = sys.argv[-1]
    if step in ("preview","render"):
        sheet(step=="preview")
    elif step=="pack":
        death_pack.save("swat",4,cells("render"))
    elif step=="check":
        check()
