"""Chieftan and King Zog. Queue steps preview, render, pack, check."""
import os
import struct
import zlib
import subprocess
import sys
import math
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chieftan as g
import death_pack
if sys.argv[-1] != 'check' or 'bpy' in sys.modules:
    from common import (Vector as V, Matrix, bpy, reset, short_shadows, ground,
                    render, mesh_object, camera, PX, SE, OUT)
    from hdpack import load
    from soldier import ik
else:
    OUT = g.K.R+"art/prototype/out"

BASE = os.path.join(OUT, 'chieftan_fall_')
W,H,AX,AY = 56,52,28,28
STEP = sys.argv[-1]


def R(axis, angle):
    return Matrix.Rotation(math.radians(angle), 3, axis)


def rig(f):
    # First fold forward, rally, then pitch over the fur shoulder and roll.
    x,y,z,tilt,bend,roll,nod,turn = [
        (0,0,.912,0,2.865,0,0,0),
        (0,.02,.9,-4,23,4,6,0),
        (.015,.05,.843,0,29,6,36,4),
        (.03,.06,.824,3,6,1,22,2),
        (.065,.057,.734,9,3,-4,2,0),
        (.104,.03,.56,21,24,-6,28,2),
        (.144,-.005,.39,40,42,-12,59,3),
        (.193,-.045,.295,67,31,-40,43,-7),
        (.236,-.08,.217,91,11,-69,15,-8),
        (.254,-.09,.212,84,3,-83,8,-6),
        (.265,-.09,.187,90,0,-92,1,-10),
        (.265,-.09,.186,90,0,-90,0,-8)][f]
    P=V((x,y,z))
    C=R('Y',tilt)@R('X',bend)@R('Z',roll)
    head=P+C@V((0,-.046,.66))
    N=R('Y',tilt+([0]*8+[2,10,14,15])[f])@R('X',nod)@R('Z',roll+turn)
    if f>=8:
        head.z=(.272,.265,.2,.19)[f-8]
    bones={'body':(P,C),'head':(head,N)}
    for i,s in enumerate((-1,1)):
        hip=P+R('Z',roll)@V((s*.095,0,0))
        if i:
            ankle=V(([(.17,-.05,.09)]*5+
                     [(.25,.121,.179),(.42,.06,.22),(.031,-.18,.21),
                      (-.19,-.328,.166),(-.267,-.34,.131),(-.314,-.307,.091),(-.33,-.32,.09)])[f])
            pole=V((.18,-1,(.03,.03,.03,.03,.03,-.45,-.77,-.25,.28,.82,.64,.62)[f]))
            foot=R('Z',(7.45,7.45,7.45,7.45,7.45,12,19,10,-22,-44,-55,-58)[f])@R('X',(0,0,0,0,0,30,57,57,22,-16,-33,-34)[f])
        else:
            ankle=V(([(-.17,.05,.09)]*7+[(-.334,.046,.159),(-.51,.056,.144),
                     (-.576,.122,.113),(-.61,.135,.095),(-.612,.135,.091)])[f])
            pole=V((-.18,-1,.03)).lerp(V((0,.36,1)),max(0,min(1,(f-5)/4)))
            foot=R('Z',-7.45+roll)@R('X',-(0,0,0,0,0,0,0,31,68,83,90,92)[f])
        knee,_=ik(hip,ankle,.447,.445,pole)
        # Guide the kneeling leg through deep flexion, where the IK pole
        # would otherwise flip as the ankle crosses under the hip.
        if i and 6<=f<=8:
            knee=V([(.316,-.354,.1),(.33,-.495,.1),(.154,-.58,.31)][f-6])
        knee.z=max(.099,knee.z)
        bones['thigh%d'%i]=hip,knee
        bones['shin%d'%i]=knee,ankle
        bones['foot%d'%i]=ankle,foot
        sh=P+C@V((s*.235,0,.466 if i else .435))
        if i:
            hand=P+C@V((.203,-.145,.078)) if f<4 else V([
                (.38,-.24,.77),(.481,-.45,.355),(.52,-.54,.07),(.52,-.54,.07),
                (.44,-.67,.077),(.463,-.776,.128),(.495,-.832,.073),(.5,-.837,.068)][f-4])
            pole=V((.68,.52,-.86)) if f<5 else V((1,.1,-.36))
        else:
            hand=P+V([(-.321,-.106,-.14),(-.35,-.229,-.145),(-.33,-.399,-.062),
                      (-.288,-.536,.156),(-.27,-.591,.205),(-.385,-.428,.047),
                      (-.46,-.182,.067),(-.343,.198,.18),(-.278,.537,.132),
                      (-.224,.618,-.054),(-.211,.644,-.116),(-.21,.645,-.119)][f])
            pole=V((-.68,.52,-.86)) if f<6 else V((.14,1,-.57))
        el,hand=ik(sh,hand,.326,.344,pole)
        el.z=max(.078,el.z)
        bones['upper%d'%i]=sh,el
        bones['lower%d'%i]=el,hand
        bones['hand%d'%i]=hand,C if i else R('X',(77.92,65,52,30,25,38,40,52,65,78,87,90)[f])
    G=R('Z',(0,0,0,0,0,-13,-31,-52,-77,-99,-106,-106)[f])@R('X',(77.92,65,52,30,25,27,34,40,26,4,0,0)[f])@R('Y',(0,0,0,0,0,19,42,61,74,91,90,90)[f])
    grip=bones['hand0'][0]
    if f>=5:
        center=V([(-.241,-.453,.907),(-.244,-.223,.81),(-.247,.007,.646),
                  (-.25,.237,.402),(-.253,.467,.091),(-.256,.566,.079),(-.257,.59,.059)][f-5])
        grip=center-G@V((0,-.11,.06))
    bones['gun']=grip,G
    return bones


# Vertex ranges in chief()'s material batches, in construction order.
def binding(ob):
    name=ob.name.split('.')[0]
    if name in ('Helm','Head','Hide','Pistol'):
        key={'Hide':'hide','Pistol':'gun'}.get(name,'head')
        return [(key,len(ob.data.vertices))]
    if name=='Jerkin and trousers':
        return [('body',600),('head',1000),('thigh0',360),('shin0',320),('thigh1',360),('shin1',320)]
    groups={
        g.TRIM:'body:4740 lower0:160 lower1:160',
        g.PANTS:'body:100',g.BELT:'body:2120 foot0:200 foot1:200',
        g.STEEL:'body:80',g.GREY:'body:100 shin0:48 thigh1:48',g.IRON:'body:600',
        g.PATCH:'body:1280 shin0:88 thigh1:16 shin1:80',
        g.SKIN:'body:100 foot0:500 upper0:220 hand0:400 foot1:500 upper1:220 hand1:400',
        g.BONE:'body:280',g.BLUE:'thigh0:740 shin0:600 thigh1:740 shin1:600',
        (.28,.186,.131):'shin0:80 shin1:80',g.SOLE:'foot0:100 foot1:100',
        g.ARM:'foot0:100 lower0:200 hand0:200 foot1:100 lower1:200 hand1:100',
        g.SCAR:'upper0:40'}
    spec=next(spec for col,spec in groups.items() if ob.data.materials[0].name==str(col))
    return [(k,int(n)) for k,n in (item.split(':') for item in spec.split())]


def deform(ob,rest,bones,f):
    me=ob.data
    verts=np.empty((len(me.vertices),3),np.float32)
    me.vertices.foreach_get('co',verts.ravel())
    start=0
    for key,count in binding(ob):
        v=verts[start:start+count]
        start+=count
        part='body' if key=='hide' else key
        p,q=rest[part]
        b,c=bones[part]
        rot=(q-p).rotation_difference(c-b).to_matrix() if isinstance(q,V) else c@q.transposed()
        if key=='hand0' and f>=5:
            reach=np.array(rot.transposed()@(b-bones['lower0'][0]).normalized())
            local=v-np.array(p)
            v[:]+=min(1,(f-4)/3)*(.85*np.outer(local@reach,reach)-.22*local+.025*reach)
        v[:]=(v-np.array(p))@np.array(rot).T+np.array(b)
        if key=='body':
            # Let the belt follow the pelvis while the shoulders lead.
            high=np.array((v-np.array(b))@np.array(c))[:,2]
            lag=(0,-9,-7,9,6,-6,-11,-8,-3,2,0,0)[f]
            delta=c@R('X',lag)@c.transposed()
            weight=np.clip((.39-high)/.27,0,1)[:,None]
            v[:]+=weight*((v-np.array(b))@(np.array(delta).T-np.eye(3)))
        if key=='hide' and f>=7:
            shoulder=np.array(bones['upper1'][0])
            t=min(1,(f-6)/3)
            v[:,:2]+=t*(v[:,:2]-shoulder[:2])*.38
            v[:,2]*=1-.23*t
    assert start==len(verts),(ob.name,start,len(verts))
    verts[:,2]=np.maximum(.002,verts[:,2])
    me.vertices.foreach_set('co',verts.ravel())
    me.update()


def draw(preview):
    sc = reset()
    short_shadows()
    dirs = [1,3,5,7] if preview else range(8)
    g.chief('idle',0,0,V())
    model = [o for o in sc.objects if o.type=='MESH']
    rest = rig(0)
    # A boundary through a face stretches it across two moving parts.
    for ob in model:
        labels=np.repeat(np.arange(len(binding(ob))),[n for _,n in binding(ob)])
        edges=np.empty(2*len(ob.data.edges),np.int32)
        ob.data.edges.foreach_get('vertices',edges)
        assert (labels[edges[::2]]==labels[edges[1::2]]).all(),ob.name
    for f in range(12):
        bones = rig(f)
        print(f, *[tuple(round(x,3) for x in bones[k][0]) for k in ('shin0','shin1','lower0','hand0','lower1','hand1')])
        for ob in model:
            shape = ob.copy()
            shape.data = ob.data.copy()
            if f:
                deform(shape,rest,bones,f)
            for row,d in enumerate(dirs):
                at = ground(f*W+AX,row*H+AY)
                obj = shape if row==0 else shape.copy()
                # The idle table shares cardinal poses across adjacent headings.
                idle=(0,0,2,4,4,4,6,8)[d]
                heading=d+(idle-d)*max(0,1-f/2)
                view=Matrix.Rotation(-heading*math.pi/4,4,'Z')
                obj.matrix_world=Matrix.Translation(at) @ view @ ob.matrix_world
                sc.collection.objects.link(obj)
    for ob in model:
        bpy.data.objects.remove(ob,do_unlink=True)
    w,h = W*12,H*len(dirs)
    x,y = w*PX+20,h*PX/SE+20
    mesh_object('ground',[(-20,-y,0),(x,-y,0),(x,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,4)
    name = 'preview' if preview else 'render'
    render(sc,'chieftan_fall_'+name+'.png',3 if preview else 24,transparent=True)
    if preview:
        board(cells(name),BASE+'proof.jpg',1)


def cells(name):
    a = load(BASE+name+'.png')
    return [[(a[y:y+4*H,x:x+4*W],-AX*4,-AY*4) for x in range(0,a.shape[1],4*W)]
            for y in range(0,a.shape[0],4*H)]


def playback(sheet):
    # A lossless APNG of the eight views at 20 fps, holding the last pose.
    tiles=sheet.reshape(2,4,H*4-24,12,W*4-24,3)
    frames=tiles.transpose(3,0,2,1,4,5).reshape(12,2*(H*4-24),4*(W*4-24),3)
    h,w=frames.shape[1:3]
    with open(BASE+'play.png','wb') as stream:
        def chunk(tag,data):
            stream.write(struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)))
        stream.write(b'\x89PNG\r\n\x1a\n')
        chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))
        chunk(b'acTL',struct.pack('>II',12,0))
        for i,frame in enumerate(frames):
            control=struct.pack('>5I2H2B',max(0,2*i-1),w,h,0,0,20 if i==11 else 1,20,0,0)
            chunk(b'fcTL',control)
            data=zlib.compress(b''.join(b'\0'+line.tobytes() for line in frame))
            if i:
                chunk(b'fdAT',struct.pack('>I',2*i)+data)
            else:
                chunk(b'IDAT',data)
        chunk(b'IEND',b'')


def board(rows,path,scale):
    out = []
    for row in rows:
        strip = []
        for px,x,y in row:
            tile = np.full((H*4,W*4,3),[183,150,109],np.uint8)
            x,y = x+AX*4,y+AY*4
            dst = tile[y:y+len(px),x:x+px.shape[1]]
            dst[:] = np.minimum(255,px[...,2::-1]+dst*(1-px[...,3:4]/255))
            strip.append(tile[16:-8,12:-12])
        out.append(np.hstack(strip))
    a = np.vstack(out).repeat(scale,0).repeat(scale,1)
    if path==BASE+'sequence.jpg':
        playback(a)
    g.K.png(BASE+'board.png',a.shape[1],a.shape[0],a.tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','96',BASE+'board.png','--out',path],check=True)


def unpack(name):
    blob = open(death_pack.HD+name+'.hds','rb').read()
    magic,version,scale,n,team = struct.unpack_from('<4s4I',blob)
    assert (magic,version,scale)==(b'KHDS',1,4)
    entries = {}
    for j in range(n):
        key = struct.unpack_from('<4I4iI',blob,20+36*j)
        x,y,w,h,pos = key[4:]
        raw = np.frombuffer(blob,np.uint8,w*h*5,pos)
        a = np.dstack((raw[:w*h*4].reshape(h,w,4),raw[w*h*4:].reshape(h,w)))
        entries[key[:4]] = (a,x,y)
    assert len(entries)==n
    return entries


def check():
    pack = unpack('chieftan_death')
    assert len(pack)==96
    living = unpack('chieftan')
    # load computes mask before vivid=1.40 and contrast=1.3, so check
    # saturated blue after grading and compare every mask byte to source.
    source=cells('render') if 'bpy' in sys.modules else None
    overlap,offsets=[],[]
    rows,comparison = [],[]
    for d in range(8):
        row = []
        for f in range(12):
            key = 0x811C9DC5
            for b in (b'#die_19%d%02d'%(d,f)).ljust(32,b'\0'):
                key = (key^b)*0x01000193 & 0xffffffff
            a,x,y = pack[key,32,1,0]
            y -= death_pack.LIFT
            if source:
                raw=source[d][f][0]
                u,v=x+AX*4,y+AY*4
                assert np.array_equal(a,raw[v:v+len(a),u:u+a.shape[1]])
            b,green,r,alpha,mask = a.astype(float).transpose(2,0,1)
            blue = (alpha>242)&(b>r*2.2)&(b>green*1.2)&(b>40)
            assert blue.sum()>100 and (mask[blue]>128).mean()>.97
            assert not ((mask>128)&(alpha>242)&(b<r)).any()
            assert -AX*4+12<=x and x+a.shape[1]<=4*(W-AX)-12
            assert -AY*4+16<=y and y+a.shape[0]<=4*(H-AY)-8
            row.append((a,x,y))
        rows.append(row)
        ox,oy,_,key = g.original('idle',2*d,0)
        a,x,y = living[key]
        comparison.append([(a,x-ox*4,y-oy*4),row[0],row[1],row[-1]])
        silhouettes=[]
        for px,x,y in comparison[-1]:
            mask=np.zeros((4*H,4*W),bool)
            x,y=x+4*AX,y+4*AY
            mask[y:y+len(px),x:x+px.shape[1]]=px[...,3]>220
            silhouettes.append(mask)
        left,right=silhouettes[:2]
        overlap.append((left & right).sum()/(left | right).sum())
        ys,xs=np.nonzero(silhouettes[-1])
        offsets.append(math.hypot((xs.min()+xs.max())/8-AX,(ys.min()+ys.max())/8-AY))
    print('Min idle IoU',min(overlap),'max final offset (original pixels)',max(offsets))
    assert max(offsets)<=8
    board(comparison,BASE+'idle.jpg',1)
    # A compact playback sheet for inspecting the eight views in sync.
    board(rows,BASE+'sequence.jpg',1)
    board(rows,g.K.R+'art/design/chieftan/death.jpg',3)
    print('Verified 96 frames, anchors, bounds and team masks.')


if __name__ == '__main__':
    if STEP in ('preview','render'):
        draw(STEP=='preview')
    elif STEP=='pack':
        death_pack.save('chieftan',19,cells('render'))
    elif STEP=='check':
        check()
