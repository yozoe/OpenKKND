"""MOBD 17 interface art. Run with Blender's standalone Python and numpy."""
import sys, struct, subprocess
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import kknd_assets as K

design = Path(K.R)/'art/design/cursors'
packs = Path(K.R)/'bin/HD'
level = K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
base = level.tab('MOBD')[17]
palette = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],int)
u = level.u


def frames():
    t = 0
    while base+t+4 in level.ptr:
        p = base+t+4
        while p in level.ptr:
            a = u(p)
            im = u(a+12)
            w,h,data,flags,_ = level.sprite(im)
            key = K.raw_hash(level,im)[2],w,h,flags&1
            yield t,(p-base-t-4)//4,struct.unpack_from('<ii',level.d,a),key,np.frombuffer(data,'u1').reshape(h,w)
            p += 4
        assert u(p)==0xffffffff
        t = p+4-base


items = list(frames())

digits = ['75557','26227','71747','71717','55711','74717','74757','71111','75757','75717','02020']


def label(canvas,x,y,s,size):
    for c in s:
        bits = np.array([int(k) for k in digits[10 if c==':' else int(c)]])[:,None] & [4,2,1]
        mask = bits.repeat(size,0).repeat(size,1)
        canvas[y:y+5*size,x:x+3*size][mask>0] = (252,247,224)
        x += size*4


def original():
    canvas = np.full((6000,3276,3), (85,96,102), 'u1')
    x=y=row=0
    for t,f,o,k,a in items:
        h,w = np.array(a.shape)*8
        if x+w+22>canvas.shape[1]:
            x,y,row = 0,y+row,0
        label(canvas,x+6,y+5,f'{t}:{f}',3)
        b = a.repeat(8,0).repeat(8,1)
        canvas[y+26:y+26+h,x+6:x+6+w][b!=0] = palette[b[b!=0]]
        row=max(row,h+44)
        x+=max(w+22,94)
    K.png(design/'original.png',canvas.shape[1],y+row,canvas[:y+row].tobytes())

def origin_side(v):
    return (v>0)*3


# Geometry in original pixels. Negative distances are inside the painted face.
def box(x,y,cx,cy,w,h,r=0):
    a,b = abs(x-cx)-w/2+r, abs(y-cy)-h/2+r
    return np.minimum(np.maximum(a,b),0)+np.hypot(a.clip(0),b.clip(0))-r


def line(x,y,a,b,r):
    dx,dy=b[0]-a[0],b[1]-a[1]
    px,py=x-a[0],y-a[1]
    u=((px*dx+py*dy)/(dx*dx+dy*dy)).clip(0,1)
    return np.hypot(px-u*dx,py-u*dy)-r


def poly(x,y,*points):
    d,inside=1e4,False
    for a,b in zip(points,points[1:]+points[:1]):
        d=np.minimum(d,line(x,y,a,b,0))
        if a[1]!=b[1]:
            inside ^= ((y>a[1])!=(y>b[1])) & (x<a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]))
    return np.where(inside,-d,d)


def rotate(x,y,angle):
    c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle))
    return x*c+y*s,y*c-x*s


def wrench(x,y,angle):
    x,y=rotate(x,y,angle)
    jaw=np.maximum(np.hypot(x-1.65,y)-4.27,-box(x,y,-2,0,8.45,5.5,1))
    shaft=box(x,y,13,0,18.6,3.55,1.5)
    slot=box(x,y,20.1,0,2.45,1.55,.72)
    return np.minimum(np.maximum(shaft,-slot),np.minimum(jaw,np.hypot(x,y)-1.75))


def research(x,y,f):
    edge=np.maximum(abs(x)-7.9,abs(abs(y)-6.8)-.5)
    for j in range(4):
        u=x+7.9-j*4
        s=1+(.28 if j==3 else .52)*(j+1==f)
        edge=np.minimum(edge,poly(u,y,(0,-2.65*s),(3*s,0),(0,2.65*s))-.08)
    return edge


def patch(top,left,size,lift):
    """A piece of worn metal from the design sheet, relative to its own middle tone, mirrored so that it can repeat."""
    import menu
    a=menu.read_image(str(design/'sheet.png'))[top:top+size,left:left+size,:3].astype('f')
    a=(a/np.median(a,(0,1)))**lift
    a=np.concatenate((a,a[::-1]),0)
    return np.concatenate((a,a[:,::-1]),1)


STEEL,RED=patch(218,150,56,.5),patch(270,1247,32,.4)     # inside the arrow, inside the bar
SEED=np.random.default_rng(17).random((64,64)).astype('f')


def sample(a,x,y):
    """16 pixels of the sheet are one original pixel."""
    return a[np.floor(y*16).astype(int)%len(a),np.floor(x*16).astype(int)%a.shape[1]]


def noise(x,y):
    i,j=np.floor(y).astype(int),np.floor(x).astype(int)
    v,u=y-i,x-j
    v,u=v*v*(3-2*v),u*u*(3-2*u)
    g=lambda b,a: SEED[(i+b)%64,(j+a)%64]
    return (g(0,0)*(1-u)+g(0,1)*u)*(1-v)+(g(1,0)*(1-u)+g(1,1)*u)*v


def render(t,f,origin,source):
    h,w=source.shape
    y,x=(np.indices((h*16,w*16),dtype='f')+.5)/16
    X,Y=x-w/2,y-h/2
    rgba=np.zeros((*x.shape,4),'f')
    steel=(206,196,174)
    red=(226,46,26)

    def paint(d,color=steel,rim=.61,at=None,rust=1):
        """at: coordinates that move with the piece, so that the rust does not swim over it."""
        if t==336:
            d=np.maximum(d,box(X,Y,0,0,w-.94,h-.94,.85))
        px,py=at or (x,y)
        dy,dx=np.gradient(d)
        light=(-dx*9-dy*13).clip(-1,1)
        depth=max(.3,min(1,float(-d.min())/1.6))       # thin pieces have a narrow bevel
        edge=((d+.95*depth)/(.3*depth)).clip(0,1)
        face=d<=0
        outline=(d>0)&(d<=rim)
        rgba[outline]=(17,14,12,255)
        col=np.array(color,'f')*(1+(sample(RED if color is red else STEEL,px,py)-1)*rust)
        cloud=noise(px*.33+11,py*.33+7)*.6+noise(px*2.6+1,py*2.6)*.4
        col=col*(1+(.34*(cloud-.5)*rust))[...,None]
        # Rust gathers along the edges; bare steel shows where red paint is gone.
        spots=noise(px*.62+3,py*.62+5)*.62+noise(px*1.7,py*1.7)*.38
        amount=((spots+.13*np.exp(d.clip(-9,0)/1.1)-.69)/.10).clip(0,1)*.68*rust
        col=col*(1-amount[...,None])+amount[...,None]*np.array((96,74,62) if color is red else (142,84,44),'f')
        shade=np.where(light>0,light*62,light*88)*edge
        col=col+shade[...,None]*np.array((1,.95,.84),'f')
        for i in range(3):
            rgba[...,i][face]=np.clip(col[...,i],0,255)[face]
        rgba[...,3][face]=255

    if not source.any():
        pass
    elif t in (0,12,24,36,840):
        s=1 if t!=840 else .67
        arrow=poly(x/s,y/s,(.59,.55),(.59,23),(4.45,12.95),(15.3,15.1))
        paint(arrow,rim=.59 if s==1 else .51)
        if t in (24,36):
            points=[(8,3.45),(8.5,2.2),(10,1.4),(12.9,1.4),(14.45,2.5),
                    (14.55,4.5),(13.9,5.75),(11,7.25),(11,8.9)]
            q=np.hypot(x-11,y-11.8)-1.12
            for a,b in zip(points,points[1:]):
                q=np.minimum(q,line(x,y,a,b,1))
            paint(q,(26,104,255) if t==24 else (159,155,150),.72,rust=.35)
    elif t==48 or 460<=t<=496:
        if t==48:
            a=min(f,22-f)
            u,v=np.minimum(x,w-x)-max(0,a-8),np.minimum(y,h-y)-max(0,a-8)
            length=5.3 if a>=7 else 5
        else:
            u,v=(w-x if origin[0] else x),(h-y if origin[1] else y)
            length=5
        paint(np.maximum(np.maximum(.53-np.minimum(u,v),np.minimum(u,v)-1.57),
                         np.maximum(u,v)-length+.25),rim=.53,at=(u+4*origin_side(X),v+4*origin_side(Y)))
    elif t==144:
        # The original jaw pivot is one pixel closer to the left
        # edge in the horizontal pose. Trim the open ends, not the nut.
        d=wrench(x-origin[0],y-origin[1],(f-3)*15)
        paint(np.maximum(d,box(X,Y,0,0,w-1.22,h-1.22,.76)),at=rotate(x-origin[0],y-origin[1],(f-3)*15))
    elif t==188:
        r=np.hypot(X,Y+.35)
        d=abs(r-(w/2-1.05))-.47
        if f:
            d=np.minimum(d,abs(r-(w/2-4.1))-.46)
        if f in (0,4):
            radius=5 if not f else 3.1
            d=np.minimum(d,abs(r-radius)-.5)
            d=np.minimum(d,abs(r-2.25)-.46 if not f else r-.64)
            d=np.minimum(d,line(abs(X),abs(Y), (radius*.64,)*2,(radius-.2,)*2,.82))
        tip=w/2-(1.35 if f<2 else 2)
        d=np.minimum(d,line(abs(X),abs(Y),(tip,tip),(tip-1.8,tip-1.8),.82))
        paint(d,steel,.5)
    elif t==216:
        paint(research(X,Y,f),rim=.52)
    elif t==244:
        u=abs(X)
        d=poly(u,y,(-1,.1),(0,.6),(3.5,4), (1.47,4),(1.47,h-1),(-1,h-1))
        if f>=2:
            v=y-(h-5.5)
            side=np.minimum(box(u,v,4.5,0,2.35,5.8),box(u,v,4.5,0,4.8,2))
        else:
            side=poly(u,y,(2.5,5.5),(w/2-.55,5.5),(w/2-.55,9),(w/2-2,8),(2.5,9))
        paint(np.minimum(d,side))
    elif t in (280,292,448):
        if t==280:
            paint(research(X,Y,0))
        if t==292:
            paint(wrench(x-10,y-19,-45))
        paint(np.minimum(abs(np.hypot(X,Y+.35)-12.15)-1.74,
                         line(X,Y+.35,(-8.35,-8.35),(8.35,8.35),1.8)),red)
    elif t==304:
        u,v=rotate(X,Y+.5,-15*f)
        at=u+20,v+20
        u,v=np.maximum(abs(u),abs(v)),np.minimum(abs(u),abs(v))
        reach=(11.25,10.78,11.65,11.12)[min(f,6-f)]
        paint(poly(u,v,(4.3,-.3),(4.3,0),(reach,3.25),(8.55,0),(8.55,-.3))-.17,red,.56,at=at)
    elif t==336:
        # Three colour-changing prongs interleaved with three red spokes.
        u,v=X,Y-(.5 if f<6 else 0)
        if f:
            paint(abs(np.hypot(u,v)-min(min(w,h)/2-1.68,f*.67))-(.44+.073*f),rim=.42)
        for j in range(3):
            a,b=rotate(u,v,j*120)
            b=b*max(1,6.56/(h/2-(.5 if f<6 else 0)))
            a=a*max(1,6.74/(w/2))
            reach=min(h/2+.42,w/2-.72)
            stem=box(a,b,0,-reach+2.55,1.02,4.4)
            paint(np.minimum(stem,box(a,b,0,-reach+1.55,2.65,1.72,.22)),(219,40,12),.4,rust=.4)
            paint(poly(a,b,(-2,5.8),(0,2),(2,5.8),(0,4.4))-.18,
                  palette[[143,141,140,138,137,136,135,134,134,134][f]],.4,rust=.4)
    elif t==384:
        u,v=np.minimum(x,w-x),np.minimum(y,h-y)
        paint(poly(u,v,(.54,1.7),(1.7,.54),(4.1,2.94),(5.5,1.54),
                   (5.5,5.5),(1.54,5.5),(2.94,4.1))-.12,steel,.53)
    elif t==508:
        u,v=x-origin[0],y-origin[1]
        reach=4.55 if f==0 else 5.35
        d=line(abs(u),abs(v),(0,0),(reach,reach),2.05)
        paint(d)
        rgba *= (.37,.58,.79,1)[f]
    elif t in (548,560):
        # Exactly eight periods across either edge, including subpixel samples.
        alpha=np.where((x+y)%4<1.12,.68,.375)
        rgba[...,3]=255*alpha
        rgba[...,:3]=alpha[...,None]*np.array(red if t==548 else steel)
    elif t==572:
        paint(poly(X,y,(-1.6,8),(1.6,8),(1.6,h-3),(0,h-.8),(-1.6,h-3)))
        for j in range(10,h-1,2):
            paint(box(X,y,0,j,4.3,.86,.3))
        paint(box(X,Y+h/2,0,4.5,7.65,7.65,.42))
    elif 604<=t<=784:
        rgba[:]=(19,18,17,255)
        paint(abs(box(X,Y,0,0,79.9,15.95,.98))-.49,(155,144,125),.47)
        for j in range(5):
            cx=13+14*j
            height=np.count_nonzero(np.isin(source[1:-1,cx],[168,169,170,171]))
            d=box(x,y,cx,9,height+6,height,.49)
            if j<(t-604)//36:
                glint=np.exp(-((y-9+height*.18)/(.14*height))**2)
                paint(d,np.stack((14+0*glint,78+105*glint,236+0*glint),-1),.48,rust=.45)
            else:
                paint(d,(226,221,207),rim=.48,rust=.5)
    elif t==820:
        d=1e3
        for sign,width in ((1,2.18),(-1,2.74)):
            prev=None
            for i in range(17):
                z=i/16
                start=4.3 if sign>0 else 3.42
                end=36.8 if sign>0 else 36.25
                pt=(sign*(-14.1+42*z-15*z*z),start+(end-start)*z)
                if prev:
                    d=np.minimum(d,line(X,y,prev,pt,width*(.84+.27*z)))
                prev=pt
        paint(d)
    elif t==852:
        paint(poly(x,y,(8,.62),(23.6,.62),(23.6,24.5),(31,24.5),
                   (16,39.3),(1,24.5),(8,24.5)))
    elif t==868:
        paint(poly(x,y,(.6,16.2),(5.25,20.85),(24.5,.9),(37.1,13.5),
                   (17.3,32.9),(21.8,37.4),(.6,37.4)))
    else:
        raise ValueError(t)
    result=np.zeros((h*4,w*4,5),'u1')
    result[...,:4]=np.rint(rgba.reshape(h*4,4,w*4,4,4).mean((1,3))[:,:,[2,1,0,3]])
    return result


def records(stream):
    magic,v,s,n,_=struct.unpack('<4s4I',stream.read(20))
    assert (magic,v,s)==(b'KHDS',1,4)
    for _ in range(n):
        rec=struct.unpack('<4I4iI',stream.read(36))
        yield rec[:4],rec[4:]


def conflicts():
    keys={i[3] for i in items}
    assert len(items)==155 and len(keys)==124
    # effects.hds already supplies the shared transparent mission blink.
    blank={k for _,_,_,k,a in items if not a.any()}
    assert len(blank)==1
    keys-=blank
    others=sorted(packs.glob('*.hds'))
    for path in others:
        if path.name!='cursors.hds':
            with path.open('rb') as stream:
                assert keys.isdisjoint(k for k,_ in records(stream)),path
    print('Checked',sum(p.name!='cursors.hds' for p in others),'other packs')


def build():
    conflicts()
    # hdpack imports Blender via common. Only os and numpy are needed for Pack.
    import os, types
    common=types.ModuleType('common')
    common.os,common.np=os,np
    previous=sys.modules.setdefault('common',common)
    try:
        from hdpack import Pack
    finally:
        if previous is common:
            del sys.modules['common']
    pack=Pack()
    for t,f,o,key,a in items:
        # Cursor offsets are direct animation lists, without Pack.add's
        # directional lookup. Keep full extents, so no anchor adjustment.
        if not a.any():
            continue
        im=u(u(base+t+4+4*f)+12)
        pack.mine.add(u(im+8))
        if key not in pack.found:
            data=render(t,f,o,a)
            h,w=a.shape
            pack.found[key]=(0,0,4*w,4*h,len(pack.blob),('cursors',t,f))
            pack.blob.extend(data[...,:4].tobytes())
            pack.blob.extend(data[...,4].tobytes())
    assert len(pack.found)==123
    pack.save('cursors')


def check():
    path=packs/'cursors.hds'
    with path.open('rb') as stream:
        directory=dict(records(stream))
    assert directory.keys()=={i[3] for i in items if i[-1].any()}
    with (packs/'effects.hds').open('rb') as stream:
        effects=dict(records(stream))
        blank=next(k for _,_,_,k,a in items if not a.any())
        dx,dy,cw,ch,pos=effects[blank]
        stream.seek(pos)
        blink=stream.read(cw*ch*5)
        assert blink==bytes(cw*ch*5)
        directory[blank]=(dx,dy,cw,ch,path.stat().st_size)
    raw=path.read_bytes()+blink
    canvas=np.full((3000,1598,3),(190,157,111),'u1')
    x=y=row=0
    for t,f,(ox,oy),key,a in items:
        dx,dy,cw,ch,pos=directory[key]
        data=np.frombuffer(raw,'u1',count=cw*ch*5,offset=pos)
        bgra=data[:cw*ch*4].reshape(ch,cw,4)
        assert not data[cw*ch*4:].any()
        assert np.all(bgra[...,:3]<=bgra[...,3:])
        h,w=a.shape
        assert dx>=0 and dy>=0 and dx+cw<=4*w and dy+ch<=4*h
        assert a.any()==bgra[...,3].any()
        if t not in (548,560) and not 604<=t<=784:
            for edge in (bgra[0],bgra[-1],bgra[:,0],bgra[:,-1]):
                assert not ((edge[:,2]>70)&(edge[:,3]>160)).any(),(t,f)
        if t in (548,560):
            assert (dx,dy,cw,ch)==(0,0,128,128)
            assert np.array_equal(bgra,np.roll(bgra,16,axis=0))
            assert np.array_equal(bgra,np.roll(bgra,16,axis=1))
        if t<=36 or t==840:
            assert (dx,dy)==(0,0) and bgra[0,0,3]>0
        # Both origins have identical offsets from the respective cell edge.
        width=max(52,4*w+10)
        if x+width>canvas.shape[1]:
            x,y,row=0,y+row,0
        row=max(row,h*2+16)
        canvas[y:y+12,x:x+width]=(58,49,42)
        label(canvas,x+3,y+1,f'{t}:{f}',2)
        tile=np.full((4*h,8*w+8,3),canvas[y+12,x],'f')
        b=a.repeat(4,0).repeat(4,1)
        tile[:,:4*w][b!=0]=palette[b[b!=0]]
        start=4*w+8+dx
        region=tile[dy:dy+ch,start:start+cw]
        region[:]=bgra[...,2::-1]+region*(1-bgra[...,3:]/255)
        canvas[y+14:y+14+h*2,x+2:x+6+w*4]=tile.reshape(h*2,2,w*4+4,2,3).mean((1,3))
        x+=width
    print('check height',y+row)
    tmp=Path(K.R)/'art/prototype/out/cursors_check.png'
    K.png(tmp,canvas.shape[1],y+row,canvas[:y+row].tobytes())
    subprocess.run(['sips','-Z','1598','-s','format','jpeg','-s','formatOptions','96',
                    tmp,'--out',design/'check.jpg'],check=True)


if __name__=='__main__':
    if 'original' in sys.argv:
        original()
    else:
        build()
        check()
