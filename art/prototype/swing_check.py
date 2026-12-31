"""Run through art/queue/blender.py with -- all or -- UNIT[,UNIT...].
Gaps are vertical, in original pixels. Columns advance clockwise from forward
in 22.5 degree steps. Add a builder and pivot for a new unit. Primitive tags
refer to lines in units/NAME.py, to distinguish parts merged before rendering.
The numbers are those of the first version: swing_labels.json finds them again.
"""
import os, sys, math, time, struct, importlib, json
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree
root = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [root, root+'/units']
import common as C, vehicles as M, rifleman_unit as R
from common import PX, SE, CE
import kknd_assets as K
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
UNITS='pickup atv atv_flamethrower autocannon_tank barrage_craft anaconda_tank dirtbike mobile_derrick mobile_outpost oil_tanker'.split()
start = time.monotonic()
requested = sys.argv[-1]
sys.argv[-1] = 'measure'


def find_labels():
    # Where the labelled lines are now: (line, number used below), in order.
    text = [s.strip() for s in open(root+'/units/'+name+'.py')]
    found = []
    for number,block in json.load(open(root+'/swing_labels.json'))[name].items():
        n = len(block)
        at = [i+n for i in range(len(text)-n+1) if text[i:i+n]==block]
        assert len(at)==1, '%s: label %s found %d times, correct swing_labels.json: %s' % (name,number,len(at),block[-1])
        found.append((at[0],int(number)))
    assert found==sorted(found) and [n for _,n in found]==sorted(n for _,n in found), name+': labels changed their order'
    return found


def label(line):
    # Added lines count to the label before them, but never reach the next one.
    before = [a for a in anchors if a[0]<=line]
    if not before: return min(line-anchors[0][0]+anchors[0][1],anchors[0][1]-1)
    at,number = before[-1]
    number += line-at
    return min(number,anchors[len(before)][1]-1) if len(before)<len(anchors) else number


def trace(cls, emit):
    # Keep the generating line of each primitive, even in a merged mesh.
    add, show = cls.add, getattr(cls, emit)
    def tagged(m, *args, **kw):
        f = sys._getframe(1)
        line = 0
        while f and f.f_code.co_name not in ('capture','<module>'):
            if f.f_code.co_filename.endswith('/'+name+'.py'):
                line = label(f.f_lineno)
                if f.f_code.co_name in ('hull','turret','tyre','wheel','tracks','running_gear','tyres','tires','cargo','barrel','guard','rider','chassis'): break
            f = f.f_back
        add(m,*args,**kw)
        labels[id(m.v[-1])] = line
    def output(m,*args,**kw):
        obj = show(m,*args,**kw)
        tags[obj.name] = np.repeat([labels.get(id(v),0) for v in m.v], [len(v) for v in m.v])
        return obj
    cls.add = tagged
    setattr(cls,emit,output)


trace(M.Mesh,'out')
trace(R.Mesh,'show')


def capture(fn,*args):
    sc = bpy.context.scene
    before = set(sc.objects)
    fn(*args)
    bpy.context.view_layer.update()
    vs,fs,ls,n = [],[],[],0
    for ob in sorted(set(sc.objects)-before,key=lambda o:o.name):
        if ob.type!='MESH': continue
        mesh=ob.data
        if name=='oil_tanker' and ob.active_material and ob.active_material.name.startswith(('canvas','belts')):
            tags[ob.name]=np.full(len(mesh.vertices),293 if ob.active_material.name.startswith('canvas') else 295)
        v=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',v.ravel())
        w=np.array(ob.matrix_world)[:3]/PX
        v=v@w[:,:3].T+w[:,3]
        mesh.calc_loop_triangles()
        t=np.empty((len(mesh.loop_triangles),3),np.int32)
        mesh.loop_triangles.foreach_get('vertices',t.ravel())
        vs.append(v)
        fs.append(t+n)
        ls.append(tags.get(ob.name,np.full(len(v),-n))[t[:,0]])
        n+=len(v)
    return np.vstack(vs),np.vstack(fs),np.concatenate(ls)


def build(u,r):
    if name in ('pickup','anaconda_tank'):
        u.sheet = u.bpy.data.images.load(str((u.D if name=='pickup' else u.DESIGN)/'sheet.png'))
        im=u.sheet
        a=np.empty(im.size[0]*im.size[1]*4,np.float32)
        im.pixels.foreach_get(a)
        u.sheet=a.reshape(im.size[1],im.size[0],4)[::-1,:,:3]
        u.centres=[]
        return capture(u.truck if name=='pickup' else u.hull,r),capture(u.gun)
    if name=='atv': return capture(u.body,r,u.read_rgb(u.DESIGN+'/sheet.png')),capture(u.gun)
    if name=='atv_flamethrower': return capture(u.hull,r,u.paint_source()),capture(u.lance)
    if name=='autocannon_tank': return capture(u.model,'hull',r),capture(u.model,'turret',0)
    if name=='barrage_craft': return capture(u.hull),capture(u.launcher)
    if name=='oil_tanker': return capture(u.model,r,M.Sheet(name)),None
    if name=='mobile_derrick':
        import rifleman
        old=rifleman.coloured_mesh
        def merged(*args):
            m=sys._getframe(1).f_locals['m']
            tags[args[0]]=np.repeat([labels[id(v)] for v in m.v],[len(v) for v in m.v])
            return old(*args)
        rifleman.coloured_mesh=merged
        try: return capture(u.model,r),None
        finally: rifleman.coloured_mesh=old
    if name=='mobile_outpost': return capture(u.build,r),None
    return capture(u.build,r,False),None



def tree(v,f):
    if len(f)*4<len(v):
        ids,f=np.unique(f.ravel(),return_inverse=True)
        f=f.reshape(-1,3)
        v=v[ids]
    return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)


def rot(a):
    c,s=math.cos(a),math.sin(a)
    return np.array([[c,s,0],[-s,c,0],[0,0,1]])


def pivot(u,d,r):
    a=math.pi-d*math.pi/8
    scale=1
    if name=='autocannon_tank':
        x,y=np.subtract(u.mount(d),u.correction(d))
        z=25.5
    if name=='pickup':
        a-=.10*math.sin(2*a)**3
        q=math.sin(2*a)**2
        scale=.88+.12*math.sin(a)**4-.065*q
        x,y=u.point(d,1024,r)
        def option(h):
            z=h+r/CE
            p=np.array([x,(1+.85*q-y-z*CE)/SE,z])@rot(-a)
            p[1]-=.8*q*scale
            return p[0]**2+(p[1]/scale-11)**2+.12*(h-9)**2,p
        return min(map(option,np.arange(8.6,12.31,.1)))[1],a,scale
    if name=='atv':
        x,y=u.record(u,d,1024,r)[3]
        z=20.15-2.15*r
    if name=='atv_flamethrower':
        x,y=u.offset(d,r)
        y+=1.35
        z=16.25-1.65*r
    if name=='anaconda_tank':
        x,y=u.mount(L,u.MOVE,d,r)
        y-=1
        z=u.RING+r/CE
    if name=='barrage_craft':
        f=L.u(L.u(L.tab("MOBD")[2]+832+4*d)+4)
        x,y=np.array(struct.unpack_from('<ii',L.d,L.u(f+24)+4))/256
        y-=2
        z=21.05
    p=np.array([x,-(y+z*CE)/SE,z])@rot(-a)
    # The foot of the launcher is 5.7 below the centre of its tubes.
    if name=='barrage_craft': p[2]+=5.7
    return p,a,scale


def cargo(h):
    v,f,l=h
    groups={'pickup':(431,440,[431,436]),'atv':(450,455,[450]),
            'atv_flamethrower':(325,332,[325,331]),'autocannon_tank':(331,337,[331]),
            'anaconda_tank':(441,461,[441,442,452]),'barrage_craft':(403,411,[403]),
            'mobile_outpost':(406,417,[406,412,414]),'mobile_derrick':(389,401,[389]),
            'dirtbike':(389,394,[389,391]),'oil_tanker':(293,297,[293])}
    a,b,items=groups[name]
    support=tree(v,f[(l<a)|(l>b)])
    for line in items:
        ids=np.unique(f[l==line])
        q=v[ids]
        if not len(q):
            print('missing cargo',line)
            continue
        # Separate multiple rolls or cans made by the same loop.
        chunks=[q]
        if name=='anaconda_tank' and line==441:
            chunks=np.split(q,[260,260+348])  # 13 x 20 cloth, then optional straps
        if name=='anaconda_tank' and line==452: chunks=np.split(q,3)
        if name=='mobile_outpost' and line==412: chunks=np.split(q,2)
        for i,part in enumerate(chunks):
            lo,hi=part.min(0),part.max(0)
            x,y,z=(lo+hi)/2
            deck=support
            if name=='mobile_outpost' and line==412 and i:
                deck=tree(v,f[(l==line)&(f[:,0]<ids[len(ids)//2])])
            if name=='dirtbike' and line==391:
                # The bottle hangs against the side of the roll.
                print('bottle attached',bool(tree(v,f[l==391]).overlap(tree(v,f[l==389]))))
                continue
            # The centre of the autocannon roll spans the joint between plates.
            surface=deck.ray_cast((x+int(name=='autocannon_tank'),y,z),(0,0,-1))[0]
            delta=surface.z-lo[2] if surface else -math.inf
            depth=delta/(hi[2]-lo[2])
            print('cargo',line,'at',np.round([x,y],1),'depth %.2f (%.0f%%)'%(delta,depth*100),
                  'check support' if depth>1/3 or delta<0 else '')


def within(h,r):
    v,f,l=h
    def between(a,b): return (l>=a)&(l<=b)
    def compare(title,a,b,contact=False):
        assert a.any() and b.any(),title
        hits=tree(v,f[a]).overlap(tree(v,f[b]))
        if hits:
            i,j=np.array(hits).T
            print(title,'contact' if contact else 'inspect',np.unique(np.c_[l[a][i],l[b][j]],axis=0).tolist()[:30])
        elif contact: print('MISSING',title)
    if name=='dirtbike':
        compare('legs',between(376,386),between(312,322)|between(325,344))
        compare('rifle',l==454,between(395,452))
        if not r:
            for sign in (-1,1):
                side=v[f,0].mean(1)*sign>0
                compare('grip', (l==485)&side, (l==360)&side, True)
    if name=='barrage_craft': return
    a,b={'pickup':(243,257),'atv':(208,237),'atv_flamethrower':(138,183),
         'autocannon_tank':(160,176),'anaconda_tank':(274,280),'mobile_outpost':(472,494),
         'mobile_derrick':(315,344),'oil_tanker':(174,174),'dirtbike':(216,225)}[name]
    wheels=between(a,b)
    body=~wheels
    if name=='pickup': body &= l!=274
    if name=='atv': body &= l!=207
    if name=='atv_flamethrower': body &= l!=265
    if name=='dirtbike': body &= l>=239
    if name=='oil_tanker':
        for line in set(l[body]):
            size=np.ptp(v[f[l==line]],axis=(0,1))
            if size[0]<.5 and abs(size[1]-5.7)<.01: body &= l!=line
    compare('running gear',wheels,body)
    axles={'pickup':[-13,7.7],'dirtbike':[-7.95,7.7],'atv':[-10.6,0,10.6],
           'atv_flamethrower':[-10.2,0,10.2],'oil_tanker':[-22,13.5,23],
           'mobile_derrick':[-15,0,15]}.get(name)
    if axles:
        centres=v[f[wheels]].mean(1)
        group=np.argmin(abs(centres[:,1,None]-axles),axis=1)
        if name!='dirtbike': group+=len(axles)*(centres[:,0]>0)
        for i in np.unique(group):
            x=f[wheels][group==i]
            y=f[wheels][group>i]
            if len(y) and tree(v,x).overlap(tree(v,y)): print('wheel overlap',i)


def visible(b,f,low):
    # Orthographic rays through HD pixel centres. A nearer point on a ray
    # is also higher, so only the hull above the gun's lowest point matters.
    high=f[b[f,2].max(1)>low]
    if not len(high): return {}
    p=b@np.array([[1,0,0],[0,-SE,-CE],[0,-CE,SE]])
    surface=tree(p,high)
    box=p[high,:2]*4
    x0,y0=np.floor(box.min((0,1))).astype(int)
    x1,y1=np.ceil(box.max((0,1))).astype(int)
    out={}
    for x in range(x0,x1):
        for y in range(y0,y1):
            h=surface.ray_cast(((x+.5)/4,(y+.5)/4,100),(0,0,-1))[0]
            if h:
                z=h.z*SE-h.y*CE
                if z>low: out[x,y]=z
    return out


def refine(b,f,w,t,limit):
    # A closest point can also lie between vertices. Lower the barrel until
    # first contact and bisect to 0.005 px, trimming both BVHs by height.
    t=t[w[t,2].min(1)<=b[:,2].max()+limit]
    if not len(t): return limit
    f=f[b[f,2].max(1)>=w[t,2].min()-limit]
    if not len(f): return limit
    hull=tree(b,f)
    def touches(dz):
        return hull.overlap(tree(w-[0,0,dz],t))
    if not touches(limit-.005): return limit
    left=0.
    while limit-left>.005:
        mid=(limit+left)/2
        if touches(mid): limit=mid
        else: left=mid
    return limit


def swing(u,r,h,g):
    v,f,l=h
    w,t,k=g
    keep=~np.isin(k,{'pickup':[482,483],'atv':[487],'atv_flamethrower':[342,343,351],
                     'autocannon_tank':[384],'barrage_craft':[438],'anaconda_tank':[484]}[name])
    barrel={'pickup':k>=484,'atv':(k==495)|(k==499),'atv_flamethrower':(k==345)|(k==359),
            'autocannon_tank':k>=464,'anaconda_tank':k>=562,'barrage_craft':keep}[name]
    assert barrel.any() and not keep.all(), "check primitive labels"
    samples=w[np.unique(t[barrel])]
    low=w[t[keep],2].min()
    best=[100]*16
    pairs={}
    images={}
    for d in range(16):
        p,a,s=pivot(u,d,r)
        b=v*[1,s,1]-p
        high=b[f,2].max(1)>=low
        bh=tree(b,f[high]) if high.any() else None
        front=visible(b@rot(a),f,low)
        top=tree(b,f)
        for j in range(16):
            angle=math.pi-(d+j)*math.pi/8
            m=rot(angle-a)
            if front:
                key=(d+j)%16
                if key not in images: images[key]=visible(w@rot(angle),t,-100)
                gun=images[key]
                wrong=sum(z>gun.get(q,100)+.001 for q,z in front.items())
                if wrong>6: print('order: hull, traverse, HD pixels',d*22.5,j*22.5,wrong)
            if name=='autocannon_tank' and d: continue
            if bh:
                hits=bh.overlap(tree(w@m,t[keep]))
                if hits:
                    i,o=np.array(hits).T
                    for x,y in set(zip(l[high][i].tolist(),k[keep][o].tolist())):
                        # Vertical travel to separate this pair, in model pixels.
                        part=tree(b,f[l==x])
                        moving=w@m
                        lo,hi=0.,b[:,2].max()-low+.01
                        while hi-lo>.005:
                            mid=(lo+hi)/2
                            if part.overlap(tree(moving+[0,0,mid],t[k==y])): lo=mid
                            else: hi=mid
                        key=(x,y,j*22.5)
                        pairs[key]=max(pairs.get(key,0),round(float(hi),3))
            for x,y,z in (samples@m).tolist():
                hit=top.ray_cast((x,y,80),(0,0,-1))[0]
                if hit: best[j]=min(best[j],z-hit.z)
    # Check the smallest gap against the continuous triangles, including
    # edges which can run between two vertex rays.
    limit=min(best)
    for d in range(1 if name=='autocannon_tank' else 16):
        p,a,s=pivot(u,d,r)
        b=v*[1,s,1]-p
        high=f[b[f,2].max(1)>samples[:,2].min()-limit]
        if not len(high): continue
        for j in range(16):
            m=rot(math.pi-(d+j)*math.pi/8-a)
            dz=refine(b,high,w@m,t[barrel],limit)
            if dz<limit: best[j]=limit=dz
    print('barrel',np.round(best,3),'minimum',round(min(best),3),
          'LOW' if min(best)<.3 else '', 'overlap',pairs,flush=True)


def run(r):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    labels.clear()
    tags.clear()
    u=importlib.import_module(name)
    if name=="atv": u.L=L
    if name in ('oil_tanker','atv_flamethrower'):
        u.M=M
        for mod in (C,M):
            for k in vars(mod):
                if not k.startswith('_'): vars(u).setdefault(k,vars(mod)[k])
    h,g=build(u,r)
    print(name,r,len(h[1]),len(g[1]) if g else 0,round(time.monotonic()-start,2),flush=True)
    if not r: cargo(h)
    within(h,r)
    if g: swing(u,r,h,g)



labels,tags={},{}
for name in UNITS if requested=='all' else requested.split(','):
    anchors = find_labels()
    for r in range(dict(mobile_outpost=4,dirtbike=3,barrage_craft=1).get(name,2)):
        run(r)
print('seconds',round(time.monotonic()-start,2))
