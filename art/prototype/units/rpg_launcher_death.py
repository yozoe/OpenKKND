"""Forward trip, unit 14. Queued Blender steps: preview, render, pack, check."""
import os, sys, struct, subprocess, math
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rpg_launcher as R
from common import bpy, np, Matrix, Vector as V, ground, METER, reset, camera, render, short_shadows, OUT
from rifleman import frame, ik, PEL, coloured_mesh
import death_pack as D

prefix = os.path.join(OUT, 'rpg_launcher_death_')
W,H = 72,68
X,Y = W*2,H*2


def read(path):
    data = open(D.HD+path+'.hds','rb').read()
    magic,ver,scale,n,team = struct.unpack_from('<4s4I',data)
    assert (magic,ver,scale)==(b'KHDS',1,4)
    for i in range(n):
        key,w,h,m,x,y,a,b,start = struct.unpack_from('<4I4iI',data,20+i*36)
        p = np.frombuffer(data,np.uint8,a*b*5,start)
        yield (key,w,h,m),(x,y,np.dstack((p[:4*a*b].reshape(b,a,4),p[4*a*b:].reshape(b,a))))


def tile(rec,dx,dy):
    x,y,p = rec
    x,y = x+X-dx,y+Y-dy
    h,w = p.shape[:2]
    assert 0<x<x+w<2*X and 0<y<y+h<2*Y
    a = np.zeros((2*Y,2*X,5),np.uint8)
    a[y:y+h,x:x+w] = p
    return a


def idle(d):
    ox,oy,_,key = R.original(1408,d,0)
    return tile(dict(read(R.name))[key],ox*4,oy*4)


def sheet(name,rows,zoom=1):
    a = np.asarray(rows)
    ys,xs = np.nonzero((a[...,3]>6).any(axis=(0,1)))
    crop = a[:,:,ys.min()-4:ys.max()+5,xs.min()-4:xs.max()+5]
    p = np.vstack([np.hstack(row) for row in crop])
    rgb = np.clip(p[...,2::-1]+(1-p[...,3:4]/255)*[199,165,120],0,255).astype(np.uint8)
    rgb = rgb.repeat(zoom,0).repeat(zoom,1)
    R.K.png(prefix+name+'.png',rgb.shape[1],len(rgb),rgb.tobytes())
    return crop


def check():
    data = dict(read(R.name+'_death'))
    assert len(data)==96
    rows,coverage = [],[]
    for d in range(8):
        row = []
        for f in range(12):
            k = 0x811c9dc5
            for b in (b'#die_14%d%02d'%(d,f)).ljust(32,b'\0'):
                k = (k^b)*0x01000193 & 0xffffffff
            p = tile(data[k,32,1,0],0,D.LIFT)
            solid = p[...,3]>242
            blue = p[...,0].astype(float)-p[...,2]
            m = p[...,4]>128
            assert m[solid & (blue>32)].mean()>.94
            assert not m[solid & (blue< -24)].any()
            coverage.append(m[solid].mean())
            row.append(p)
        assert np.array_equal(row[0],idle(d))
        y,x = np.nonzero(row[-1][...,3]>220)
        offset = math.hypot(x.mean()-X,y.mean()-Y)/4
        print('direction',d,'rest centre',round(offset,2))
        assert offset<8
        rows.append(row)
    print('mask coverage',min(coverage),max(coverage))
    crop = sheet('overview',rows)
    sheet('check',rows,3)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',prefix+'check.png',
                    '--out',R.design+'death.jpg'],check=True)
    h,w = crop.shape[2:4]
    with open(prefix+'play.html','w') as out:
        out.write(f"""<!doctype html><title>RPG launcher · 20 fps</title>
<style>body{{background:#332e29;display:grid;grid-template-columns:repeat(4,{w}px)}}
div{{width:{w}px;height:{h}px;background-image:url(rpg_launcher_death_overview.png);
animation:trip 1.25s steps(11,end) infinite}}
@keyframes trip{{0%{{background-position-x:0}}44%,100%{{background-position-x:-{11*w}px}}}}</style>""")
        for i in range(8):
            out.write(f'<div style="background-position-y:-{i*h}px"></div>')


def decode(name,dirs):
    a = R.load(prefix+name+'.png',vivid=1.06,contrast=1.08,blue=.91)
    return [[idle(d)]+[a[j*2*Y:(j+1)*2*Y,f*2*X:(f+1)*2*X] for f in range(11)]
            for j,d in enumerate(dirs)]


def pack():
    rows = decode('render',range(8))
    D.save(R.name,14,[[(p,-X,-Y) for p in row] for row in rows])


def rot(axis,deg):
    return Matrix.Rotation(math.radians(deg),3,axis)


def rest(B):
    # Capture the exact meshes, vertex colours and shaders of the approved idle.
    from unittest.mock import patch
    meshes = {}
    def capture(name,v,f,c,mat,W,smooth_=True):
        meshes[name] = (np.array(v),f,c,mat,smooth_)
    with patch.object(R,'coloured_mesh',capture):
        R.soldier(B,'idle',0,0,V((0,0,0)))
    return meshes


def pose(B,meshes,f):
    def key(*values):
        return values[f-1]
    pitch = key(15,19,23,29,37,50,70,92,88,91,91)
    twist = key(-10,-13,-7,4,7,4,1,-3,-4,-4,-4)
    pel = V((key(.016,.029,.02,-.01,-.03,-.04,-.05,-.06,-.06,-.06,-.06),
             -key(.012,.038,.065,.102,.134,.161,.185,.205,.205,.205,.205),
             key(.9,.86,.83,.77,.68,.55,.39,.202,.211,.198,.198)))
    hipR = rot('Z',key(3,6,3,-5,-8,-5,-2,0,0,0,0)) @ rot('X',key(5,9,14,20,27,42,63,86,87,87,87))
    C = rot('Z',twist) @ rot('X',pitch) @ rot('Y',key(-6,-9,-7,-4,-1,2,4,3,2,2,2))
    def ch(q):
        return pel+C@(q-PEL)
    H = rot('Z',twist) @ rot('X',key(4,14,26,32,34,41,55,68,93,85,89)) @ rot('Z',key(0,5,9,12,16,24,33,45,63,67,68))
    neck = ch(R.REST['neck'])
    neck.z += key(0,0,0,0,0,0,0,.027,-.076,-.078,-.084)
    bones = dict(pel=(hipR,PEL,pel), chest=(C,PEL,pel), head=(H,R.REST['neck'],neck))
    def limb(name,i,a,b,p,q,ref,pole):
        u,v = R.REST[a,i],R.REST[b,i]
        k = (q-p).length/(v-u).length
        bones[name,i] = (frame(q-p,pole) @ Matrix.Diagonal((1,k,1)) @ frame(v-u,ref).transposed(),u,p)

    hands = meshes['hands'][0].copy()
    for i,s in enumerate((-1,1)):
        hip = pel+hipR@(R.REST['hip',i]-PEL)
        # Alternating planted ankles, then toe-off and a trailing shin kick.
        step = [(-.17,.05,.118),(-.16,-.062,.182),(-.15,-.165,.118),(-.15,-.165,.118),
                (-.15,-.165,.118),(-.16,.053,.243),(-.29,.304,.354),(-.32,.32,.29),
                (-.31,.33,.405),(-.285,.36,.23),(-.28,.37,.119)] if not i else [
                (.17,-.05,.118),(.17,-.05,.118),(.17,-.05,.118),(.15,-.16,.195),
                (.14,-.264,.118),(.14,-.022,.206),(.15,.335,.25),(.16,.405,.14),
                (.16,.414,.14),(.16,.417,.119),(.16,.417,.119)]
        target = V(step[f-1])
        target.y += key(0,0,0,0,0,.052,.135,.175,.175,.175,.175)
        pole = V((s*.12,-1,.1)) if f<6 else V((s*(.9 if not i else .25),-.48,-1))
        kn,an = ik(hip,target,R.L_THIGH,R.L_SHIN,pole)
        if f==7:
            kn = V((-.315 if not i else .157,.058 if not i else .1,.144))
        if f>=6:
            # Open the thigh laterally as the knee meets the dirt.
            knee = V((s*(.85 if not i else .4),-.1,-1))
            if f>=8:
                kn = V((-.407 if not i else .136,.106 if not i else .191,.122))
                if not i:
                    an.y = kn.y+math.sqrt(.41**2-(kn.z-an.z)**2-(kn.x-an.x)**2)
        else:
            knee = kn-(hip+an)/2+V((s*.02,-.06,0))
        limb('thigh',i,'hip','kn',hip,kn,V((0,-1,0)),knee)
        limb('shin',i,'kn','an',kn,an,V((0,-1,0)),knee)
        boot = key(0,12,0,0,0,32,83,123,137,143,149) if not i else key(0,0,0,15,0,26,78,137,144,149,149)
        bones['foot',i] = (rot('Z',s*key(6,6,6,6,6,8,12,14,17,20,21))@rot('X',boot),R.REST['an',i],an)

        sh = ch(R.REST['sh',i])
        # Wrist goals relative to each shoulder. The far arm sweeps round the hip.
        reach = [(-.07,-.14,-.44),(-.11,-.21,-.4),(-.14,-.35,-.32),(-.16,-.46,-.19),
                 (-.15,-.5,-.15),(-.12,-.51,-.15),(-.09,-.52,-.17),(-.04,-.54,-.1),
                 (-.01,-.52,-.13),(.025,-.51,-.108),(.04,-.51,-.108)] if not i else [
                 (.06,-.15,-.43),(.11,-.22,-.38),(.13,-.32,-.32),(.2,-.41,-.22),
                 (.32,-.37,-.2),(.44,-.18,-.27),(.46,.12,-.25),(.355,.365,-.12),
                 (.235,.448,-.114),(.15,.49,-.103),(.103,.503,-.103)]
        goal = sh+V(reach[f-1])
        if f>=8:
            goal.z = key(0,0,0,0,0,0,0,.064,.091,.058,.055)
        pole = V((s,.38,-.5)) if f<5 else V((s,.21,.08))
        el,wr = ik(sh,goal,.29,.27,pole)
        ref = V((s*.25,1,0))
        normal = el-(sh+wr)/2+pole*.02
        limb('arm',i,'sh','el',sh,el,ref,normal)
        limb('fore',i,'el','wr',el,wr,ref,normal)
        palm = np.array_split(hands,2)[i]
        forward = (wr-el).normalized()
        if f>=8:
            forward.z = 0
            forward.normalize()
        palm[:] = (palm-palm.mean(0)) @ np.array(frame(forward,V((0,0,1)))@rot('Y',180 if i else 0)).T + np.array(wr+forward*.042)

    out = np.zeros_like(B.V)
    for name,idx,w in B.w:
        m,a,b = bones[name]
        out[idx] += ((B.V[idx]-np.array(a))@np.array(m).T+np.array(b))*w[:,None]
    # Flip the torn back panel over the collar, leaving the metal plate exposed.
    cape = out[B.cape:]
    x,y,z = B.V[B.cape:].T
    flap = R.smooth(.002,.15,y)*R.smooth(1.59,1.34,z)*key(0,0,.02,.05,.11,.24,.57,.96,1,.92,.88)
    cape[:,1] -= flap*(1.58-z)*1.39
    cape[:,2] += flap*key(0,0,0,.07,.11,.15,.16,.12,.078,.034,.019)
    cape[:,0] += flap*.10
    # Gather the front hem against the ground on impact.
    low = cape[:,2] < .10
    cape[low,2] = .10*np.exp((cape[low,2]-.10)*16)
    def emit(name,v):
        _,faces,c,mat,smooth = meshes[name]
        v[:,2] = np.maximum(v[:,2],.003)
        return coloured_mesh(name,v,faces,c,mat,Matrix.Identity(4),smooth)
    heights = np.minimum.reduceat(out[:,2],np.cumsum([0]+[len(v) for v in B.v[:-1]]))
    print('floor mm', f, np.round(1000*heights).astype(int), flush=True)
    emit('body',out)
    emit('hands',hands)
    from unittest.mock import patch
    def gear(name,v,faces,c,mat,W,smooth_=True):
        # Rotate the ear cups as well as their centres when the head rolls.
        if name=='ear defenders':
            rest_neck = V((0,0,.905))+rot('X',math.degrees(.05))@(R.REST['neck']-PEL)
            v = (meshes[name][0]-np.array(rest_neck))@np.array(H@rot('X',-math.degrees(.015))).T+np.array(neck)
        emit(name,np.array(v))
    with patch.object(R,'coloured_mesh',gear):
        R.kit(bones,Matrix.Identity(4),lambda p:p)

    # Rigid tube: start in the actual sling frame, clear the shoulder,
    # strike the ground with the bell and rock back onto the muzzle.
    home = rot('X',math.degrees(.05))
    centre = V((0,0,.905))+home@(V((0,.229,1.21))-PEL)
    def axes(m):
        return m@rot('Y',-math.degrees(math.atan2(.42,.91)))@rot('X',90)
    if f<=3:
        pos = ch(V((0,.229,1.21)))+V((.025*f,0,.012*f))
        turn = axes(C)
    else:
        pos = V(key(None,None,None,(.19,-.137,1.194),(.385,-.271,1.095),(.57,-.403,.913),
                    (.735,-.49,.637),(.83,-.553,.269),(.873,-.59,.175),(.881,-.613,.115),(.882,-.619,.104)))
        turn = rot('Z',key(0,0,0,-15,-9,2,9,15,19,21,21)) @ rot('X',key(0,0,0,119,134,145,154,166,181,185,183)) @ rot('Y',key(0,0,0,-19,-9,8,32,63,82,96,99))
    tube = (meshes['launcher'][0]-np.array(centre))@np.array(turn@axes(home).transposed()).T+np.array(pos)
    if f==11:
        # Seat both ends on their rims, including the asymmetric dents.
        axis = turn@V((0,1,0))
        across = V((axis.y,-axis.x,0)).normalized()
        for _ in range(3):
            along = (tube-np.array(pos))@np.array(axis)
            tip = tube[along>.53,2].min()
            bell = tube[along<-.53,2].min()
            adjust = Matrix.Rotation((bell-tip)/1.212,3,across)
            tube = (tube-np.array(pos))@np.array(adjust).T+np.array(pos)
    if f in (8,10,11):
        tube[:,2] += .003-tube[:,2].min()
    emit('launcher',tube)


def draw(preview):
    sc = reset()
    short_shadows()
    B = R.Gunner()
    meshes = rest(B)
    dirs = [1,3,5,7] if preview else range(8)
    for f in range(1,12):
        before = set(sc.objects)
        pose(B,meshes,f)
        for ob in set(sc.objects)-before:
            for j,d in enumerate(dirs):
                obj = ob if not j else ob.copy()
                if j:
                    sc.collection.objects.link(obj)
                at = ground((f-.5)*W,(j+.5)*H)
                obj.matrix_world = Matrix.Translation(at)@rot('Z',180-45*d).to_4x4()@Matrix.Scale(METER,4)
    w,h = W*11,H*len(dirs)
    R.mesh_object('g',[(-20,-h,0),(w,-h,0),(w,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    name = 'preview' if preview else 'render'
    render(sc,prefix+name+'.png',3 if preview else 16,transparent=True)
    if preview:
        rows = decode(name,dirs)
        sheet('poses',rows)
        for d,row in zip(dirs,rows):
            y,x = np.nonzero(row[-1][...,3]>220)
            print('centre',d,(x.mean()-X)/4,(y.mean()-Y)/4)


if __name__=='__main__':
    step = sys.argv[-1]
    if step in ('preview','render'):
        draw(step=='preview')
    elif step=='pack':
        pack()
    elif step=='check':
        check()
