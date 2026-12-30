"""Saboteur. Run preview, render, pack, check with the Blender queue."""
import os, sys, struct, subprocess
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import saboteur as T
from common import (bpy, np, Vector as V, Matrix, math, reset, short_shadows,
                    ground, METER, mesh_object, camera, render)
from rifleman import coloured_mesh
from soldier import ik, Part
from hdpack import load
import death_pack

OUT = T.OUTPUT+'death_'
W,H,X,Y = 48,46,24,25
DYE = dict(vivid=1.03,contrast=1.08,blue=1.04)


def rot(axis,degrees):
    return Matrix.Rotation(math.radians(degrees),3,axis)


def pose(rest,f):
    if not f:
        return rest
    out = {k:(v.copy(),*args) for k,(v,*args) in rest.items()}
    def move(key,start,end,a,b,R):
        sl = slice(start,end)
        out[key][0][sl] = (rest[key][0][sl]-np.array(a))@np.array(R).T+np.array(b)

    def bone(key,start,end,a,b,c,d,twist=0):
        axis = (d-c).normalized()
        R = rot(axis,twist)@(b-a).rotation_difference(axis).to_matrix()
        move('limbs.'+key,start,end,a,c,R)

    def floor(keys):
        z = min(out[key][0][:,2].min() for key in keys)
        for key in keys:
            out[key][0][:,2] -= z

    idle = Matrix.Rotation(.185,3,'X')
    base = V((0,.025,.87))
    hip = V(([0,.025,.052,.085,.117,.139,.148,.15,.15,.15,.15,.15][f],
             [0,.005,.018,.047,.086,.13,.164,.18,.18,.18,.18,.18][f]+.025,
             [.87,.852,.807,.736,.636,.509,.37,.294,.292,.306,.296,.296][f]))
    roll = [0,18,23,26,30,37,48,66,102,96,101,101][f]
    lean = [10,-5,-2,6,13,17,15,10,5,6,6,6][f]
    twist = [0,0,3,5,7,9,13,20,31,28,30,30][f]
    C = rot('Y',roll)@rot('X',lean)@rot('Z',-twist)
    body = C@idle.transposed()
    for key in rest:
        if key.startswith('body.'):
            move(key,0,None,base,hip,body)

    # The tied ladder shifts up the back when the lowest rung meets the ground.
    lift = max(0,-out['body.wood'][0][:,2].min())
    for key,start in [('wood',0),('rope',0),('boot',-4*(12*32+11*100))]:
        out['body.'+key][0][start:] += [0,.44*lift,lift]

    # Neck lags the first jolt and the rebound. Flex the hose back to the bottle.
    h0 = base+idle@V((0,-.069,.607))
    neck = C@rot('Y',[0,-18,-11,-4,0,2,1,-6,7,-4,2,3][f])
    head = hip+C@V((0,0,.397))+neck@V((0,-.069,.21))
    if f>=8:
        head.z = [.107,.165,.109,.106][f-8]
    R = neck@idle.transposed()@rot('Z',[0,0,4,9,11,12,9,5,-13,-21,-17,-16][f])
    for key in rest:
        if key.startswith('head.'):
            move(key,0,None,h0,head,R)
            if key in ('head.skin','head.rubber','head.vest'):
                p = rest[key][0]
                w = np.clip((p[:,1]+.32)/.32,0,1) if key!='head.skin' else np.clip((h0.z-p[:,2])/.2,0,1)
                if key=='head.rubber':
                    w[:100] = 0
                q = out[key][0]
                q += w[:,None]*((p-np.array(base))@np.array(body).T+np.array(hip)-q)
    # The open end of the pot is hidden until it leaves the head.
    hat = head.copy()
    turn = R
    if f>=8:
        hat = V([( .90,.28,.30),(1.005,.37,.24),(1.09,.46,.15),(1.116,.474,.13)][f-8])
        turn = rot('Z',20)@rot('Y',[123,165,194,180][f-8])
        hair = Part()
        hair.ball(head+R@V((0,.013,.032)),(.115,.117,.095),R)
        out['hair'] = np.array(hair.v),hair.f,np.tile([.021,.016,.012],(len(hair.v),1)),rest['head.boot'][3],True
        v,faces,rgb,mat,smooth = out['helmet.pot']
        # Replace the closing disk with a recessed enamel lining.
        inner = v[:64].copy()-np.array(h0)
        inner[:,:2] *= .81
        inner[32:,2] += .084
        inner += np.array(h0)
        n = len(v)
        lining = [tuple(n+i for i in q) for q in T.grid_faces(2,32)[:-2]]
        lining.append(tuple(range(n+32,n+64)))
        out['helmet.pot'] = np.vstack([v,inner]),faces[:-2]+faces[-1:]+lining,np.vstack([rgb,rgb[:64]*.32]),mat,smooth
    for key in rest:
        if key.startswith('helmet.'):
            v = out[key][0]
            v[:] = (v-np.array(h0))@np.array(turn).T+np.array(hat)
    if f>=10:
        floor([key for key in rest if key.startswith('helmet.')])

    # Ranges follow the two folds, knee cap, boot and individual wraps in model().
    slip = [0,0,0,.055,.18,.38,.65,.86,1,.985,1,1][f]
    pelvis = rot('Y',[0,3,7,12,20,34,52,72,83,79,81,81][f])
    for i,s in enumerate((-1,1)):
        a0 = base+V((s*.094,0,0))
        foot0 = V((s*.17,-s*.05,.09))
        k0,_ = ik(a0,foot0,.418,.425,V((s*.16,-1,.04)))
        a = hip+pelvis@V((s*.094,0,0))
        end = V((-.584,-.043,.09) if i else (-.487,-.257,.108))
        foot = foot0.lerp(end,slip)
        shoe = rot('Y',slip*(84 if i else 107))@rot('X',slip*(32 if i else 49))
        sole = rest['limbs.black'][0][188*i:188*i+8]
        foot.z = max(foot.z,-((sole-np.array(foot0))@np.array(shoe).T)[:,2].min())
        pole = V((s*.16,-1,.04)).lerp(V((0,-1,-.48) if i else (0,.94,-.34)),slip)
        if not i:
            # Carry the upper knee over the other shin before the ankles cross.
            pole.z += .92*math.sin(math.pi*slip)
            foot.z += .09*math.sin(math.pi*slip)
        knee,foot = ik(a,foot,.418,.425,pole)
        knee.z = max(.094,knee.z)
        j = 516*i
        bone('blue',j,j+208,a0,k0,a,knee)
        bone('blue',j+208,j+516,k0,foot0,knee,foot)
        if i:
            bone("pouch",32,40,a0,k0,a,knee)
        else:
            bone("patch",0,8,a0,k0,a,knee)
        for key,j,n in [("boot",244*i,144),("tape",32*i,32),("pouch",40*i,32),("rope",32*i,32)]:
            bone(key,j,j+n,k0,foot0,knee,foot)
        for key,j,n in [('boot',244*i+144,100),('black',188*i,8)]:
            move('limbs.'+key,j,j+n,foot0,foot,shoe)

        # Plant the left glove, fold the loaded elbow and throw the arm past the ear.
        sh0 = base+idle@V((s*.216,0,.365))
        w0 = V((.38,-.197,.912) if i else (-.284,-.123,.912))
        w0 += Matrix.Rotation(.05,3,'X')@V((0,0,.365))
        w0.z -= .461 if i else .536
        e0,_ = ik(sh0,w0,.307,.288,V((s*.43,.75,-.58)))
        sh = hip+C@V((s*.216,0,.365))
        sh.z = max(.128,sh.z)
        if i:
            wrist = V([(0,0,0),(.49,-.17,.76),(.57,-.19,.69),(.66,-.21,.57),
                       (.71,-.23,.43),(.74,-.24,.232),(.75,-.24,.071),(.75,-.24,.071),
                       (.91,-.26,.073),(.99,-.21,.11),(1.02,-.176,.065),(1.025,-.17,.058)][f])
            pole = V((.6,.8,-.32)).lerp(V((-.4,-1,.1)),min(1,f/7))
            G = rot('Z',min(78,10*f))@rot('X',max(0,76-12*f))
        else:
            wrist = V([(0,0,0),(-.37,-.19,.83),(-.45,-.27,.79),(-.48,-.32,.72),
                       (-.44,-.38,.66),(-.32,-.42,.6),(-.15,-.43,.56),(.06,-.37,.5),
                       (.21,-.171,.34),(.196,-.18,.393),(.18,-.178,.348),(.18,-.174,.338)][f])
            pole = V((-.46,.66,-.58)).lerp(V((-.85,-.42,.13)),min(1,f/8))
            G = rot('Z',-f*7)@rot('X',max(5,76-6*f))
        elbow,wrist = ik(sh,wrist,.307,.288,pole)
        elbow.z = max(.091,elbow.z)
        j = 360*i
        bone('skin',j,j+180,sh0,e0,sh,elbow)
        bone('skin',j+180,j+260,e0,w0,elbow,wrist)
        j = 548*i
        move('limbs.jacket',j,j+100,base,hip,body)
        out['limbs.jacket'][0][j:j+100,2] += sh.z-(hip+C@V((s*.216,0,.365))).z
        bone('jacket',j+100,856 if i else 548,sh0,e0,sh,elbow)
        if i:
            bone('patch',8,None,e0,w0,elbow,wrist)
        else:
            bone('seam',0,160,sh0,e0,sh,elbow)
            for key,start in [('plate',0),('steel',0),('rust',0),('seam',160)]:
                move('limbs.'+key,start,None,base,hip,body)
        j = 188*i+8
        bone('black',j,j+80,e0,w0,elbow,wrist)
        grip = G@Matrix.Rotation(-1.32,3,'X')
        move('limbs.black',j+80,j+180,w0,wrist,grip)
        move('limbs.skin',360*i+260,360*i+360,w0,wrist,grip)
        if not i:
            gun = wrist+G@V((0,-.067,0))
            if f>=4:
                gun = V([(-.49,-.45,.54),(-.44,-.5,.36),(-.35,-.56,.077),
                         (-.274,-.586,.074),(-.226,-.588,.04)][min(4,f-4)])
                G = rot('Z',[-34,-51,-71,-83,-87][min(4,f-4)])@rot('X',max(0,95-14*f))@rot('Y',min(90,22*(f-3)))
            for key in rest:
                if key.startswith('pistol.'):
                    move(key,0,None,w0+Matrix.Rotation(1.32,3,'X')@V((0,-.067,0)),gun,G@Matrix.Rotation(-1.32,3,'X'))
            if f>=8:
                floor([key for key in rest if key.startswith('pistol.')])
    for key,(v,*_) in out.items():
        if v[:,2].min()<-.035:
            print('contact',f,key,round(v[:,2].min(),3))
        v[:,2] = np.maximum(v[:,2],0)
    print("floor mm",f,[round(1000*min(v[:,2].min() for k,(v,*_) in out.items() if k.startswith(g)))
                        for g in ("body.","head.","helmet.","limbs.boot","limbs.blue","limbs.skin","pistol.")],flush=True)
    return out


def draw(preview):
    sc = reset()
    short_shadows()
    dirs = (1,3,5,7) if preview else range(8)
    rest = {}
    def collect(name,v,faces,rgb,mat,world,smooth):
        rest[name] = np.array(v),faces,rgb,mat,smooth
    T.coloured_mesh = collect
    try:
        T.model('idle',0,0,V())
    finally:
        T.coloured_mesh = coloured_mesh
    # Each limb is assembled in material order. Fail clearly if the model changes.
    for key,n in dict(blue=1032,boot=488,skin=720,jacket=856,black=376,pouch=72,patch=40).items():
        assert len(rest['limbs.'+key][0])==n, (key,len(rest["limbs."+key][0]))
    for f in range(12):
        parts = pose(rest,f)
        # Diagonal idle slots share the nearest north or south picture.
        worlds = []
        for row,d in enumerate(dirs):
            pos = ground(f*W+X,row*H+Y+1)
            heading = d + (0,-1,0,1,0,-1,0,1)[d]*(1,.78,.42,.13,0,0,0,0,0,0,0,0)[f]
            worlds.append(Matrix.Translation(pos)@Matrix.Rotation(math.pi-heading*math.pi/4,4,'Z')@Matrix.Scale(.79*METER,4))
        for name,(v,faces,rgb,mat,smooth) in parts.items():
            ob = coloured_mesh(name,v,faces,rgb,mat,worlds[0],smooth)
            for world in worlds[1:]:
                copy = ob.copy()
                sc.collection.objects.link(copy)
                copy.matrix_world = world
    w,h = W*12,H*len(dirs)
    mesh_object('ground',[(-20,-h,0),(w,-h,0),(w,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,3 if preview else 4)
    render(sc,'saboteur_death_'+('preview' if preview else 'sheet')+'.png',5 if preview else 16,transparent=True)
    if preview:
        a = load(OUT+'preview.png',**DYE)
        rgb = np.clip(a[:,:,2::-1]+(1-a[:,:,3:4]/255)*[199,164,116],0,255).astype(np.uint8)
        T.K.png(OUT+'strip.png',len(rgb[0]),len(rgb),rgb.tobytes())


def pack():
    sheet = load(OUT+'sheet.png',**DYE)
    frames = [[(sheet[d*4*H:(d+1)*4*H,f*4*W:(f+1)*4*W],-4*X,-4*Y)
               for f in range(12)] for d in range(8)]
    death_pack.save('saboteur',10,frames)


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
    live = read('saboteur')
    death = read('saboteur_death')
    assert len(death)==96
    rows,compare,coverage = [],[],[]
    for d in range(8):
        frame = L.u(L.u(L.tab('MOBD')[62]+1344+d*8)+4)
        ox,oy = struct.unpack_from('<ii',L.d,frame)
        im = L.u(frame+12)
        w,h,key = T.K.raw_hash(L,im)
        idle = tile(live[key,w,h,L.u(im+4)&1],ox*4,oy*4)
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_10%d%02d'%(d,f)).ljust(32,b'\0'):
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
    # Replay all views from the decoded pack at 20 fps with a hold at impact.
    w,h = 2*(x1-x0),2*(y1-y0)
    with open(OUT+'play.html','w') as file:
        file.write(f"""<!doctype html><title>Saboteur · 20 fps</title>
<style>
body {{ background:#252422; display:grid; grid-template-columns:repeat(4,{w}px);
        gap:4px; justify-content:center; align-content:center; min-height:95vh }}
div {{ width:{w}px; height:{h}px; background-image:url(saboteur_death_overview.png);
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
