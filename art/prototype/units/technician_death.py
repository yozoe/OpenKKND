"""Technician side fall. Run preview, render, pack and check via the Blender queue."""
import os, sys, struct, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import technician as T
from common import (bpy, np, Vector as V, Matrix, math, reset, short_shadows,
                    ground, METER, mesh_object, camera, render)
from rifleman import superellipse, grid_faces, linear, coloured_mesh, cloth_material
from soldier import ik
from hdpack import load
import death_pack

# The living script imports these dependencies only in its command-line entry point.
for name in 'np Vector Matrix math superellipse grid_faces linear ik'.split():
    setattr(T, name, V if name=='Vector' else globals()[name])

OUT = T.OUT+'death_'
W,H,X,Y = 64,60,32,30
scale = np.array((.96,.95,.93))
def rot(axis, degrees):
    return Matrix.Rotation(math.radians(degrees),3,axis)

def pose(rest,f):
    v,faces,colors = rest
    if not f:
        return rest
    # Each tube in model() ends with two caps. Keep its original vertex colours.
    ends = [max(q)+1 for q in faces if len(q)>4][1::2]
    assert len(ends)==165, len(ends)
    cuts = [0]+ends
    p = v/scale
    rgb = colors.copy()
    def move(i,j,a,b,r):
        s = slice(cuts[i],cuts[j])
        p[s] = (p[s]-np.array(a)) @ np.array(r).T + np.array(b)

    # The landing plane is fixed. Turn the pelvis first around the planted boots,
    # then carry it over the outside of the right thigh.
    turn = [-0,-9,-26,-49,-73,-94,-109,-116,-119,-120,-120,-120][f]
    landing = rot('Z',-120)
    yaw = rot('Z',turn+120)
    roll = [0,9,13,16,21,29,42,63,91,86,90,90][f]
    curl = [2,-7,-4,3,10,15,18,19,18,16,18,19][f]
    hip = V(([0,.025,.046,.067,.092,.127,.165,.194,.21,.21,.21,.21][f],
             [0,0,.01,.03,.055,.084,.11,.124,.13,.13,.13,.13][f],
             [.846,.836,.796,.727,.638,.535,.406,.263,.192,.21,.201,.201][f]))
    resthip = V((0,0,.846))
    idle = Matrix.Rotation(.035,3,'X')
    trunk = yaw @ rot('Y',roll) @ rot('X',curl)
    body = trunk @ idle.transposed()
    move(0,7,resthip,hip,body)
    move(16,127,resthip,hip,body)
    # Blend the lower suit into the pelvis. The pouch and blanket ride the belt.
    pelvis = yaw@rot('Y',[0,1,4,8,14,23,38,64,89,87,90,90][f])
    belt = pelvis @ rot('X',curl*.34) @ idle.transposed()
    suit = slice(0,cuts[1])
    local = v[suit]/scale-np.array(resthip)
    weight = np.clip((.31-local[:,2])/.25,0,1)[:,None]
    p[suit] += weight*(local@(np.array(belt)-np.array(body)).T)
    for i,j in ((2,4),(113,127)):
        s = slice(cuts[i],cuts[j])
        p[s] = (v[s]/scale-np.array(resthip))@np.array(belt).T+np.array(hip)
    neck0 = resthip+idle@V((0,0,245/414))
    neck = hip+body@(neck0-resthip)
    head = yaw @ rot('Y',[0,2,16,21,23,28,37,55,96,88,94,96][f]) @ rot('X',curl+[-2,-1,-6,-7,-4,1,3,5,9,3,6,7][f]) @ rot('Z',[0,7,12,10,6,0,-7,-13,-24,-17,-21,-22][f])
    move(7,9,neck0,neck,head)
    center = V((0,-21/414,68/414))
    hat = neck+head@center
    spin = head
    if f>=5:
        # The brim clears the crown, strikes on edge and rocks to a stop.
        hat = V([( .65,.14,1.19),(.84,.115,1.05),(1.00,.10,.82),
                 (1.12,.09,.50),(1.20,.08,.126),(1.25,.07,.148),(1.28,.06,.112)][f-5])
        spin = rot('Y',[54,93,144,204,269,321,347][f-5]) @ rot('Z',-22)
        # Grey crown, extending the existing scalp underneath the helmet.
        s = slice(cuts[7],cuts[8])
        t = np.clip(((v[s]/scale)[:,2]-neck0.z-.065)/.085,0,1)
        scalp = v[s]/scale-np.array(neck0)
        scalp[:,1] += .056
        scalp[:,2] = 0
        p[s] += (t[:,None]*np.array((0,.01,.051)) -
                 (.48*t**8)[:,None]*scalp)@np.array(head).T
        rgb[s][t>.36] = linear(np.array([.57,.55,.51]))*(.65+.35*t[t>.36,None])
    move(9,16,neck0+center,hat,spin)
    if f>=9:
        s = slice(cuts[9],cuts[16])
        p[s,2] += (0.024 if f==10 else 0)-p[s,2].min()

    def bone(i,j,a,b,c,d,parent):
        adjust = (parent@(b-a)).rotation_difference(d-c).to_matrix()
        move(i,j,a,c,adjust@parent)
    for sg in (-1,1):
        left = sg<0
        sh0 = resthip+idle@V((sg*94/414,2/414,190/414))
        e0 = sh0+V((sg*.055,.035,-.265))
        h0 = e0+V((-sg*.025,-.105,-.219))
        sh = hip+body@(sh0-resthip)
        if left:
            # Reach around the pouch, with the elbow remaining outside the coil.
            elbow = sh+trunk@V((-.135,[0,.075,.09,.093,.084,.07,.05,.03,.01,.025,.03,.03][f],-.245)).normalized()*.273
            hand = elbow+trunk@V((.125,-.19,[-.22,-.18,-.115,-.06,-.045,-.07,-.105,-.14,-.17,-.183,-.221,-.235][f])).normalized()*.244
            i = 127
        else:
            # Bring the lower shoulder forward so the arm can fold by the cheek.
            reach = [0,0,0,0,0,.08,.30,.68,1,.95,1,1][f]
            sh += trunk@V((-.109,-.16,0))*reach
            upper = V((.10,-.05,-.25)).lerp(V((.015,-.21,-.13)),reach)
            upper.y += [0,.07,.115,.12,.065,0,0,0,0,0,0,0][f]
            elbow = sh+trunk@upper.normalized()*.273
            fore = V((-.025,-.105,-.219)).lerp(V((-.005,.035,.24)),[0,0,.06,.17,.32,.48,.65,.84,1,.97,1,1][f])
            hand = elbow+trunk@fore.normalized()*.244
            i = 144
        bone(i,i+1,sh0,e0,sh,elbow,trunk)
        bone(i+1,i+3,e0,h0,elbow,hand,trunk)
        if left:
            bone(130,133,sh0,e0,sh,elbow,trunk)
        else:
            bone(147,150,sh0,e0,sh,elbow,trunk)
            bone(150,153,e0,h0,elbow,hand,trunk)
            move(153,155,e0,elbow,trunk)
            bone(155,157,e0,h0,elbow,hand,trunk)
            move(157,158,resthip,hip,body)

        a0 = V((sg*.143,-sg*.035,.115))
        thigh0 = resthip+V((sg*.089,0,0))
        k0,_ = ik(thigh0,a0,.381,.377,V((sg*.09,-1,0)))
        thigh = hip+pelvis@V((sg*.089,0,0))
        release = ([0,0,0,.08,.27,.5,.72,.9,1,1,1,1] if left else
                   [0,0,0,0,.06,.22,.52,.82,1,1,1,1])[f]
        ankle = (landing.transposed()@a0).lerp(V((-.382,-.245,.081) if left else (-.334,.079,.081)),release)
        ankle.z += ([0,0,0,.055,.12,.158,.135,.072,0,.028,.005,0] if left else
                    [0,0,0,0,.034,.073,.086,.044,0,.009,0,0])[f]
        pole = (yaw@V((sg*.09,-1,0))).lerp(V((0,-1,-.16 if left else -.045)),release)
        knee,ankle = ik(thigh,ankle,.381,.377,pole)
        i,j = (133,142) if left else (158,163)
        bone(i,i+1,thigh0,k0,thigh,knee,pelvis)
        bone(i+1,j,k0,a0,knee,ankle,pelvis)
        foot = rot('Z',120*(1-release))@rot('Y',90*release)@rot('X',(22 if left else 54)*release)
        move(j,j+2,a0,ankle,foot)
        sole = slice(cuts[j],cuts[j+2])
        p[sole,2] -= min(0,p[sole,2].min())
    p = p@np.array(landing).T
    p[:,2] = np.maximum(p[:,2],0)
    return p*scale,faces,rgb


def draw(preview):
    sc = reset()
    short_shadows()
    im = bpy.data.images.load(T.BASE+'turnaround.png')
    tex = np.empty(im.size[0]*im.size[1]*4,np.float32)
    im.pixels.foreach_get(tex)
    T.tex = tex.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
    mat = cloth_material('workwear',.82)
    mat.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value = .068
    dirs = (1,3,5,7) if preview else range(8)
    rest = T.model(False,0)
    for f in range(12):
        v,faces,rgb = pose(rest,f)
        for row,d in enumerate(dirs):
            pos = ground(f*W+X,row*H+Y+4)
            # The idle table aliases diagonals to their vertical neighbours.
            heading = d + (0,-1,0,1,0,-1,0,1)[d]*(1,.8,.47,.16,0,0,0,0,0,0,0,0)[f]
            world = Matrix.Translation(pos)@Matrix.Rotation(math.pi-heading*math.pi/4,4,'Z')@Matrix.Scale(METER,4)
            coloured_mesh('technician',v,faces,rgb,mat,world)
    w,h = W*12,H*len(dirs)
    mesh_object('ground',[(-20,-h,0),(w,-h,0),(w,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,3 if preview else 4)
    render(sc,'technician_death_'+('preview' if preview else 'sheet')+'.png',6 if preview else 32,transparent=True)

def pack():
    sheet = load(OUT+'sheet.png',vivid=1.04,contrast=1.04,blue=0.)
    frames = [[(sheet[d*4*H:(d+1)*4*H,f*4*W:(f+1)*4*W],-4*X,-4*Y)
               for f in range(12)] for d in range(8)]
    death_pack.save('technician',12,frames)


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
    live = read('technician')
    death = read('technician_death')
    assert len(death)==96
    rows,compare,coverage = [],[],[]
    for d in range(8):
        frame = L.u(L.u(L.tab('MOBD')[78]+960+d*8)+4)
        ox,oy = struct.unpack_from('<ii',L.d,frame)
        im = L.u(frame+12)
        w,h,key = T.K.raw_hash(L,im)
        idle = tile(live[key,w,h,L.u(im+4)&1],ox*4,oy*4)
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_12%d%02d'%(d,f)).ljust(32,b'\0'):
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
        assert offset<8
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
    # Replay all views from the decoded pack at 15 fps with a hold at impact.
    w,h = 2*(x1-x0),2*(y1-y0)
    with open(OUT+'play.html','w') as file:
        file.write(f"""<!doctype html><title>Technician · 15 fps</title>
<style>
body {{ background:#252422; display:grid; grid-template-columns:repeat(4,{w}px);
        gap:4px; justify-content:center; align-content:center; min-height:95vh }}
div {{ width:{w}px; height:{h}px; background-image:url(technician_death_overview.png);
       background-size:{12*w}px {8*h}px; image-rendering:pixelated;
       animation:fall 1.6s steps(11,end) infinite }}
@keyframes fall {{ 0% {{background-position-x:0}}
                   45.833333%,100% {{background-position-x:-{11*w}px}} }}
</style>""")
        for d in range(8):
            file.write(f'<div style="background-position-y:-{h*d}px"></div>')
    show(OUT+'idle.png',np.concatenate(compare),1)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',OUT+'check.png',
                    '--out',T.BASE+'death.jpg'],check=True)


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        pack()
    elif step=='check':
        check()
