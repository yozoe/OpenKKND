"""Puts the picture of a landmark map together from its plan and the drawings of its ruins. From the repository root, after one.py:   python mock.py beijing"""
import sys,os,json
sys.path.insert(0,'art/prototype')
import repaint_map as R, numpy as np
from collections import deque
T='art/prototype/out/landmarks/'; S=48; N=50*S; MAP=sys.argv[1]; r=np.random.default_rng(7)
hd=R.resize(R.read_image('art/design/maps/mlti_13/map.jpg')[...,:3],N,N)     # finished map the ground and the houses are taken from
def smooth(m,n):
    k=np.ones(n)/n
    for ax in(0,1): m=np.apply_along_axis(lambda v:np.convolve(np.pad(v,n//2,'edge'),k,'valid')[:len(v)],ax,m)
    return m
# ground of blocks without anything on them
B=3*S; step=S//2; med=np.median(hd[::7,::7].reshape(-1,3),0)
low=R.resize(hd,200,200); d=np.abs(low-med).max(-1); C=[]
for y in range(0,200-12,2):
    for x in range(0,200-12,2):
        if d[y:y+12,x:x+12].max()<15: C.append((y*12,x*12))
print('ground blocks',len(C),med)
acc=np.zeros((N+2*B,N+2*B,3),np.float32); wt=np.zeros((N+2*B,N+2*B,1),np.float32)
v=np.minimum(np.arange(B)+1,B-np.arange(B)).clip(0,S//2)/(S/2); w=(v[:,None]*v[None])[...,None]**2+1e-4
for y in range(0,N+B,B-S//2):
    for x in range(0,N+B,B-S//2):
        a,b=C[r.integers(len(C))]; acc[y:y+B,x:x+B]+=hd[a:a+B,b:b+B]*w; wt[y:y+B,x:x+B]+=w
G=acc[:N,:N]/wt[:N,:N]
def cut(img,box,tol,soil=None):
    x0,y0,x1,y1=box; p=img[y0:y1,x0:x1].copy(); h,w=p.shape[:2]
    edge=np.concatenate([p[0],p[-1],p[:,0],p[:,-1]]); g=np.median(edge,0) if soil is None else soil
    q=sum(np.roll(np.roll(p,i,0),j,1) for i in(-1,0,1) for j in(-1,0,1))/9
    # soil and its shadow: same hue, any darker shade
    lum=q.sum(-1)/g.sum(); hue=np.abs(q/np.maximum(q.sum(-1,keepdims=True),1)-g/g.sum()).max(-1)
    like=(hue<tol)&(lum>.72)&(lum<1.35)
    out=np.zeros((h,w),bool); todo=deque([(y,x) for y in range(h) for x in(0,w-1)]+[(y,x) for y in(0,h-1) for x in range(w)])
    while todo:
        y,x=todo.popleft()
        if out[y,x] or not like[y,x]: continue
        out[y,x]=True
        for t,s in((y+1,x),(y-1,x),(y,x+1),(y,x-1)):
            if 0<=t<h and 0<=s<w and not out[t,s]: todo.append((t,s))
    return p,smooth(largest(~out).astype(np.float32),3)
def largest(m,keep=.0):
    m=m.copy(); best=None; parts=[]
    while m.any():
        y,x=np.argwhere(m)[0]; todo=[(y,x)]; m[y,x]=False
        for a,b in todo:
            for t in range(max(a-1,0),min(a+2,m.shape[0])):
                for s in range(max(b-1,0),min(b+2,m.shape[1])):
                    if m[t,s]: m[t,s]=False; todo.append((t,s))
        parts.append(todo)
    parts.sort(key=len,reverse=True); r_=np.zeros(m.shape,bool)
    for q in parts[:1]+[q for q in parts[1:] if keep and len(q)>keep*len(parts[0])]:
        q=np.array(q); r_[q[:,0],q[:,1]]=True
    return r_
def green(img,box):
    x0,y0,x1,y1=box; p=img[y0:y1,x0:x1].copy(); d=p[...,1]-np.maximum(p[...,0],p[...,2])
    a=1-((d-8)/50).clip(0,1); p[...,1]=np.minimum(p[...,1],np.maximum(p[...,0],p[...,2])+4)
    m=largest(a>.5,.002); a=a*(smooth(m.astype(np.float32),3)>0)
    ys,xs=np.nonzero(m); return p[ys.min():ys.max()+1,xs.min():xs.max()+1],a[ys.min():ys.max()+1,xs.min():xs.max()+1]
sys.path.insert(0,'art/design/maps/landmarks')
import ruins
def put(pa,x,y,wide,flip=False,shade=False):
    """x, y in cells: middle of the foot."""
    p,a=pa; k=wide*S/p.shape[1]; h,w=int(p.shape[0]*k),int(p.shape[1]*k)
    p=R.resize(p,h,w); a=R.resize(np.repeat(a[...,None],3,2),h,w)[...,:1].clip(0,1)
    if flip: p,a=p[:,::-1],a[:,::-1]
    y0,x0=int(y*S-h),int(x*S-w/2); ya,xa=max(y0,0),max(x0,0); yb,xb=min(y0+h,N),min(x0+w,N)
    if yb<=ya or xb<=xa: return
    if shade:      # light from the upper left; every separate piece throws its own shadow from its own foot
        m=a[...,0]>.5; st=4; c=m[:h//st*st,:w//st*st].reshape(h//st,st,w//st,st).any((1,3)); lab=np.where(c,np.arange(1,c.size+1).reshape(c.shape),0)
        while True:
            l2=np.pad(lab,1); l2=np.where(c,np.maximum.reduce([l2[1:-1,1:-1],l2[:-2,1:-1],l2[2:,1:-1],l2[1:-1,:-2],l2[1:-1,2:]]),0)
            if (l2==lab).all(): break
            lab=l2
        for k in np.unique(lab[lab>0]):
            ys,xs=np.nonzero(lab==k)
            if len(ys)<6: continue
            t0,t1,l0,l1=ys.min()*st,min(ys.max()*st+st,h),xs.min()*st,xs.max()*st+st
            z=(a[t0:t1,l0:l1]*np.repeat(np.repeat(lab==k,st,0),st,1)[t0:t1,l0:l1,None]); hh=t1-t0; h2=max(int(hh*.45),2); z=R.resize(np.repeat(z,3,2),h2,l1-l0)[...,:1]
            for i in range(h2):
                yy_=y0+t1-h2+i-3; o=int((h2-i)*.55)+x0+l0
                if 0<=yy_<N:
                    u,v=max(o,0),min(o+l1-l0,N)
                    if v>u: G[yy_,u:v]*=1-.42*z[i,u-o:v-o]
    s=a[ya-y0:yb-y0,xa-x0:xb-x0]; G[ya:yb,xa:xb]=G[ya:yb,xa:xb]*(1-s)+p[ya-y0:yb-y0,xa-x0:xb-x0]*s
P=json.load(open(T+MAP+'.json'))
# water
yy,xx=np.mgrid[:N,:N].astype(np.float32)/S
noise=R.resize(r.random((36,36,3)).astype(np.float32),N,N)[...,0]; fine=R.resize(r.random((600,600,3)).astype(np.float32),N,N)[...,0]
def dist(pts):
    best=np.full((N,N),99,np.float32); pos=np.zeros((N,N),np.float32); run=0
    for (a,b),(c,d) in zip(pts,pts[1:]):
        L=((c-a)**2+(d-b)**2)**.5; t=(((xx-a)*(c-a)+(yy-b)*(d-b))/L**2).clip(0,1)
        e=np.hypot(xx-a-t*(c-a),yy-b-t*(d-b)); m=e<best; best[m]=e[m]; pos[m]=(run+t*L)[m]; run+=L
    return best,pos
K=np.array(P['kind'])
def mask(names,soft=S//2|1):
    m=np.repeat(np.repeat(np.isin(K,names).astype(np.float32),S,0),S,1); return smooth(smooth(m,soft),S//3|1)
# water also under the bridges
import copy
Wt=np.zeros((N,N),np.float32)
def full():
    y,x=np.mgrid[:200,:200]/4+.125; m=np.zeros((200,200),bool)
    for k,w_,pts in P['line']:
        if k!='water': continue
        for (a,b),(c,d) in zip(pts,pts[1:]):
            t=(((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2)).clip(0,1); m|=np.hypot(x-a-t*(c-a),y-b-t*(d-b))<=w_/2+.1
    for k,a,b,rx,ry in P['blob']:
        if k=='water': m|=((x-a)/rx)**2+((y-b)/ry)**2<=1
    dry=np.repeat(np.repeat(~np.isin(K,['water']),4,0),4,1)
    for k,a,b,rx,ry in P['blob']:
        if k=='water': m&=~(dry&(((x-a)/rx)**2+((y-b)/ry)**2<=.98)&~near)
    for a,b,rx,ry in P.get('island',[]): m&=((x-a)/rx)**2+((y-b)/ry)**2>1      # no bridge deck on the island itself
    return m
rd=np.full((200,200),99.); gy,gx=np.mgrid[:200,:200]/4+.125
for q in P['road']:
    for (a,b),(c,d) in zip(q,q[1:]):
        t=(((gx-a)*(c-a)+(gy-b)*(d-b))/((c-a)**2+(d-b)**2)).clip(0,1); rd=np.minimum(rd,np.hypot(gx-a-t*(c-a),gy-b-t*(d-b)))
near=rd<2.6
if any(k=='water' for k,*_ in P['line']+P['blob']):
    m=full(); m&=~((~np.repeat(np.repeat(np.isin(K,['water']),4,0),4,1))&(rd>=2.6))
    Wt=smooth(smooth(np.repeat(np.repeat(m.astype(np.float32),S//4,0),S//4,1),S*3//4|1),9)+(noise-.5)*.16+(fine-.5)*.05
    rock=((Wt-.22)*7).clip(0,1)*(1-((Wt-.5)*16).clip(0,1)); sand=((Wt-.08)*6).clip(0,1)*(1-((Wt-.3)*8).clip(0,1))
    lit=np.roll(Wt,(6,6),(0,1))-Wt       # the shore away from the light is brighter
    G[:]=G*(1-.45*sand[...,None])+np.array([150,112,62])*.45*sand[...,None]
    rk=(64+46*fine+260*lit.clip(-.12,.2))[...,None]*np.array([1.08,.86,.58]); G[:]=G*(1-rock[...,None])+rk*rock[...,None]
    wv=np.sin(yy*9+noise*14+xx*1.5)*5+fine*12; w_=((Wt-.5)*16).clip(0,1)[...,None]; deep=((Wt-.5)*2.2).clip(0,1)[...,None]
    G[:]=G*(1-w_)+((np.array([74,98,106])+wv[...,None])*(1-.22*deep))*w_
road=np.full((N,N),99,np.float32); mark=np.zeros((N,N),bool)
# the square: worn stone slabs
for _,a,b,dx,dy in P['area']:
    m=((dx/2-np.abs(xx-a)).clip(-1,1)*2).clip(0,1)*((dy/2-np.abs(yy-b)).clip(-1,1)*2).clip(0,1)*(.35+.65*(noise>.38))
    slab=np.where((((xx+.08*noise)*1.5)%1<.05)|(((yy+.08*noise)*1.5)%1<.05),84,104+22*fine)
    G[:]=G*(1-m[...,None]*.7)+(slab[...,None]*np.array([1.02,.93,.80]))*m[...,None]*.7
for q in P['road']:
    e,pos=dist(q); m=e<road; road[m]=e[m]; mark|=(e<.035)&(pos%1.2<.55)
a=((.72-road+(noise-.5)*.3+(fine-.5)*.25)*4).clip(0,1)*(.55+.45*(noise>.22)); a*=.86
asphalt=(66+28*fine)[...,None]*np.array([1.06,.95,.84]); G[:]=G*(1-a[...,None])+asphalt*a[...,None]
wet=((Wt-.36)*20).clip(0,1)      # broken bridges: a wider deck with edges, holes where the slabs are gone
BRIDGES=dict(dubai=((0,8.7,34,5.3),),tokyo=((2,36.9,17,6.6),(4,36.1,28,6))).get(MAP)      # drawing of common/bridges.png, middle, road, length
if wet.max()>0 and BRIDGES:      # the causeway to the hotel: a drawing, put down as landmark_map.py does it
    import river
    river.Z=S; s_=river.River.__new__(river.River); s_.h=s_.w=50; s_.p=dict(plan=MAP,sheet='common/bridges')
    s_.d=(R.resize(np.repeat(Wt[...,None],3,2).astype(np.float32),50*river.Q,50*river.Q)[...,0]-.5)*2
    grey=np.median(G[(road<.45)&(a>.75)&(wet<.05)],0); s_.tone=lambda *q:grey
    for only in (False,True):
        for q_ in BRIDGES: s_.bridge(G,*q_,deck_only=only)
elif wet.max()>0:
    hole=(R.resize(r.random((25,25,3)).astype(np.float32),N,N)[...,0]<.2)
    deck=((1.25-road)*14).clip(0,1)*wet*(~hole); rim=((np.abs(road-1.15)<.1)|((road<1.2)&((xx*1.1+yy*1.1)%1<.04)))
    G[:]=G*(1-deck[...,None])+(np.where(rim,150,104)+18*fine)[...,None]*np.array([1.02,.96,.86])*deck[...,None]
    sh=np.roll(deck,(14,8),(0,1))*(1-deck)*wet; G[:]*=1-.4*sh[...,None]
G[mark&(noise>.35)]=G[mark&(noise>.35)]*.6+np.array([150,140,115])*.4
# buildings of the original city map, in pixels of the 1066 px preview
kk=N/1066.67; box=lambda b:[int(v*kk) for v in b]
tw=[cut(hd,box(b),.045) for b in((205,36,272,138),(838,62,896,164),(108,368,177,468),(722,182,778,280),(832,628,884,728))]
mid=[cut(hd,box(b),.03) for b in((130,43,176,112),(422,396,470,456),(604,502,648,560),(816,512,862,570),(690,578,734,644),(739,580,783,646))]
hs=[cut(hd,box(b),.03) for b in((137,148,172,186),(818,185,858,224),(222,138,270,186),(596,454,642,494),(444,218,484,256),(402,320,452,366),(380,452,420,492),(222,712,260,762) if 0 else (616,220,654,258))]
ru=[cut(hd,box(b),.03) for b in((222,280,278,324),(818,406,872,450),(626,876,680,920),(523,655,574,696))]
block=cut(hd,box((389,772,500,870)),.03)
D_='art/design/scenery/'+MAP+'/'
if MAP in ('dubai','tokyo','pyongyang','paris'):       # the ordinary houses, as landmark_map.py uses them
    def of(name):
        if MAP=='pyongyang': name=dict(small='houses',rubble='huts').get(name,name)
        q=R.read_image('art/design/scenery/'+(MAP if MAP!='tokyo' or name!='towers' else 'houses')+'/'+name+'.png')[...,:3]; H,W=q.shape[:2]
        out=[]
        for p,a in [green(q,(int(W*x/3),int(H*y/2),int(W*(x+1)/3),int(H*(y+1)/2))) for y in(0,1) for x in(0,1,2)]:
            ys,xs=np.nonzero(largest(a>.5,.06)); e=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1]; out.append((p[e],a[e]))      # without what reaches in from the next field
        return out
    sized=lambda l,w: [(R.resize(p,int(p.shape[0]*w*S/p.shape[1]),int(w*S)),R.resize(np.repeat(a[...,None],3,2),int(p.shape[0]*w*S/p.shape[1]),int(w*S))[...,0]) for p,a in l]
    t_=of('towers'); tw=sized(t_[:3],2); mid=sized(t_[3:5],2.4); block=sized(t_[5:],5.2)[0]; hs=sized(of('small'),1.9); ru=sized(of('rubble')[:4],2.3)
WORN=os.path.exists(D_+'hero-weathered.png') or MAP=='paris'      # drawn weathered from the start
def sheet(name):       # the weathered version of a drawing, if there is one: same outlines, but peeled, stained and rusty
    q=D_+name+'-weathered.png'
    return R.read_image(q if os.path.exists(q) else D_+name+'.png')
bj=sheet('landmarks' if MAP!='paris' else 'small'); H,W=bj.shape[:2]      # Paris has no sheet, one drawing for each landmark
X3=(0,.332,.644,1) if MAP=='beijing' else (0,1/3,2/3,1)
c6=[green(bj,(int(W*X3[x]),int(H*y/2),int(W*X3[x+1]),int(H*(y+1)/2))) for y in(0,1) for x in(0,1,2)]
if MAP=='dubai':       # the fields are not equally wide
    c6=[green(bj,(int(W*a/1536),int(H*y/2),int(W*b/1536),int(H*(y+1)/2))) for y,l in enumerate((((0,500),(540,950),(990,1536)),((0,570),(600,930),(980,1536)))) for a,b in l]
if MAP=='tokyo' and not WORN:       # these three were too whole on the first sheet
    bj=sheet('landmarks-2'); H,W=bj.shape[:2]
    for k,x,y in ((1,0,0),(2,1,1),(3,2,0)): c6[k]=green(bj,(int(W*x/3),int(H*(0,.52,1)[y]),int(W*(x+1)/3),int(H*(0,.52,1)[y+1])))
if MAP=='moscow':      # recognisable at once, unlike the first sheet
    bj=sheet('landmarks-2'); H,W=bj.shape[:2]
    for k,x,y in ((2,1,0),): c6[k]=green(bj,(int(W*x/3),int(H*y/2),int(W*(x+1)/3),int(H*(y+1)/2)))
if MAP=='moscow':      # these three were still too whole on the second sheet
    bj=sheet('landmarks-3'); H,W=bj.shape[:2]
    for k,x,y in ((1,0,0),(3,1,0),(4,2,0)): c6[k]=green(bj,(int(W*x/3),int(H*y/2),int(W*(x+1)/3),int(H*(y+1)/2)))
    for k in (3,4):    # the fallen piece touches the foot of the standing one: apart, so that each sinks for itself
        q,al=c6[k]; w=q.shape[1]; at=int(w*.5)+int(al[:,int(w*.5):int(w*.75)].sum(0).argmin()); al[:,at-3:at+3]=0; z=int(w*.05)
        c6[k]=np.concatenate([q[:,:at],np.zeros((len(q),z,3),q.dtype),q[:,at:]],1),np.concatenate([al[:,:at],np.zeros((len(q),z),al.dtype),al[:,at:]],1)
NAMES=dict(beijing=("人民大会堂","国家博物馆","人民英雄纪念碑","故宫","天坛","故宫角楼"),newyork=("布鲁克林大桥","帝国大厦","熨斗大厦","华盛顿广场拱门","中央车站","红砖公寓"),
  tokyo=("浅草寺五重塔","雷门","皇居","国会议事堂","彩虹大桥","晴空塔"),moscow=("圣瓦西里大教堂","克里姆林宫钟楼","大剧院","国立百货商场","斯大林式高楼","宫墙"),
  dubai=("帆船酒店","迪拜之框","未来博物馆","地铁站","公寓楼","别墅"),
  paris=('','','','','',''),pyongyang=("柳京饭店","平壤凯旋门","主体思想塔","五一体育场","大同门","人民大学习堂"))[MAP]
L=dict(zip(NAMES,zip(c6,(6.2,5.8,4.4,6.4,5.6,5.2) if MAP=='beijing' else (6.4,4.6,4.4,4.2,5.4,3.4) if MAP=='newyork' else (6.2,5.7,5,5,5.4,4.8) if MAP=='tokyo' else (5.4,5.2,5.8,5.6,2.7,2.7) if MAP=='dubai' else (6,8,6,7,7.6,5) if MAP=='moscow' else (6,5.2,5.2,5,5.2,5))))
if MAP=='moscow':      # every piece of the wall has a drawing of its own; the theatre more ruined than before
    bj=sheet('landmarks-4'); H,W=bj.shape[:2]
    for n,x,y,wide in (('宫墙北段',0,0,6.6),('宫墙角楼',1,0,4.6),('宫墙西段',2,0,4.8),('宫墙南段',0,1,6),('大剧院',2,1,8.4)): L[n]=(green(bj,(int(W*(.562 if n=='大剧院' else x/3)),int(H*y/2),int(W*(x+1)/3),int(H*(y+1)/2))),wide)
    (q,al),wide=L['大剧院']; w=q.shape[1]; at=int(w*.6)+int(al[:,int(w*.6):int(w*.72)].sum(0).argmin()); al[:,at-4:at+4]=0; z=int(w*.03)      # the fallen chariot for itself
    L['大剧院']=(np.concatenate([q[:,:at],np.zeros((len(q),z,3),q.dtype),q[:,at:]],1),np.concatenate([al[:,:at],np.zeros((len(q),z),al.dtype),al[:,at:]],1)),wide
BIG={}
if MAP=='beijing':     # drawings of their own in the real proportions, see plan.py
    for n,f,wide in (('人民大会堂','great-hall',7.5),('国家博物馆','national-museum',7.5),('毛主席纪念堂','mausoleum',4),('故宫','palace',7.6),('天坛','temple-of-heaven',6.4),('人民英雄纪念碑','monument',3.4)): q=sheet(f); L[n]=(green(q,(0,0,q.shape[1],q.shape[0])),wide)
    BIG={id(L[n][0][0]):v for n,v in (('人民大会堂',(('right',),.1)),('国家博物馆',(('left','right'),.4)),('毛主席纪念堂',(('left','right'),.12)),('故宫',((),.5)),('天坛',((),.4)),('人民英雄纪念碑',((),.35,.4)))}
if MAP=='tokyo':       # one drawing each, three quarters gone, each fallen another way
    for n,f,wide,how in (('浅草寺五重塔','pagoda',5.6,(.15,.9,.9)),('雷门','kaminarimon',4.3,(.15,.9,.6)),('皇居','castle',5.5,(.2,.9,.8)),('国会议事堂','diet',6.8,(.15,.9,.8)),('彩虹大桥','bridge',6,(.12,.9,.7)),('晴空塔','skytree',4.8,(.12,.9,.3))):
        q=sheet(f); L[n]=(green(q,(0,0,q.shape[1],q.shape[0])),wide); BIG[id(L[n][0][0])]=((),*how)
if MAP=='dubai':       # as for Tokyo
    for n,f,wide,how in (('帆船酒店','burj',6.2,(.15,.9,.9)),('迪拜之框','frame',5.4,(.12,.9,1.1)),('未来博物馆','museum',4.6,(.15,.9,.8)),('地铁站','station',5.2,(.12,.9,.9))):
        q=sheet(f); c,al=green(q,(0,0,q.shape[1],q.shape[0])); g=c.mean(-1,keepdims=True); red=((c[...,:1]/(c[...,1:2]+1)-1.3)*3).clip(0,1)*.6      # the soil in the drawings is redder than that of the map
        L[n]=((c*(1-red)+g*np.array([1.2,.97,.74],np.float32)*.95*red,al),wide); BIG[id(L[n][0][0])]=((),*how)
if MAP=='pyongyang':   # as for Tokyo; two apartment blocks of the city on one sheet
    for n,f,wide,how in (('平壤凯旋门','arch',5.2,(.15,.9,.9)),('五一体育场','stadium',7.9,(.15,.9,.8)),('人民大学习堂','study',7.4,(.15,.9,.8)),('主体思想塔','juche',8.2,(.12,.35,.6))):
        q=sheet(f); L[n]=(green(q,(0,0,q.shape[1],q.shape[0])),wide); BIG[id(L[n][0][0])]=((),*how)
    q=sheet('flats'); H,W=q.shape[:2]
    for n,x,wide in (('板楼',0,4),('圆楼',1,2.7)): L[n]=(green(q,(W*x//2,0,W*(x+1)//2,H)),wide); BIG[id(L[n][0][0])]=((),.12,.9,.6)
    P['mark']=[[q[0],21.3,16.9,*q[3:]] if q[0]=='平壤凯旋门' else [q[0],29.7,*q[2:]] if q[0]=='主体思想塔' else q for q in P['mark']]       # as far north of the hotel as in reality, measured against the stadium
if MAP=='paris':       # as for Tokyo
    for n,f,wide,how in (('凯旋门','arc',4.7,(.15,.9,.9)),('巴黎圣母院','notredame',5.9,(.15,.9,.9)),('卢浮宫','louvre',7.4,(.15,.9,.7)),('荣军院','invalides',6.4,(.15,.9,.9))):
        q=sheet(f); L[n]=(green(q,(0,0,q.shape[1],q.shape[0])),wide); BIG[id(L[n][0][0])]=((),*how)
    P['mark']=[[q[0],12,11.6,*q[3:]] if q[0]=='凯旋门' else [q[0],40.5,*q[2:]] if q[0]=='巴黎圣母院' else q for q in P['mark']]       # the arch clear of the base, the cathedral clear of the water
hero=None
if os.path.exists(D_+'hero.png') or MAP=='paris':
    q=sheet(dict(pyongyang='hotel',paris='eiffel').get(MAP,'hero')); hero=green(q,(0,0,q.shape[1],q.shape[0]))
if MAP=='tokyo': BIG|={id(hero[0]):((),.12,1.6,.5)}
if MAP=='dubai': BIG|={id(hero[0]):((),.12,1.6,2.4)}
if MAP=='paris': BIG|={id(hero[0]):((),.12,.9,1.2)}
if MAP=='pyongyang': BIG|={id(hero[0]):((),.12,1.6,1.6)}
items=[]; pillar=None
if MAP=='beijing':     # the broken column stands before the wall: a piece of its own
    q=sheet('hero'); hh,ww=q.shape[:2]; yy_,xx_=np.mgrid[:hh,:ww]*1000/ww
    col=((xx_>244)&(xx_<292)&(yy_>344)&(yy_<=445))|((xx_>200)&(xx_<462)&(yy_>(474-(xx_>300)*(xx_-300)*.0-(xx_>312)*46))&(yy_<540))|((xx_>216)&(xx_<304)&(yy_>440)&(yy_<540))|((xx_>316)&(xx_<376)&(yy_>428+(0))&(yy_<500)&(yy_>441-(xx_-316)*.0))
    col&=~((xx_>304)&(yy_<466)&((q[...,0]-q[...,2])>.5*q[...,0]))
    gr=np.zeros_like(q); gr[...,1]=255
    only=np.where(col[...,None],q,gr); sh=int(50*ww/1000); wall=np.where((xx_>243)&(xx_<293)&(yy_<442),True,False)
    rest=np.where(col[...,None],gr,q); rest=np.where((col&wall)[...,None],np.roll(q,-sh,1),rest)
    hero=green(rest,(0,0,ww,hh)); pillar=green(only,(0,0,ww,hh))
    print('hero',hero[0].shape,'pillar',pillar[0].shape,ww,hh)
if MAP=='dubai': P['mark']=[[q[0],q[1]-.7,*q[2:]] if q[0]=='迪拜之框' else q for q in P['mark']]       # its pillar stands at the right now, clear of the watchtower of the base
main=P['mark'][0][0]
for n,x,y,dx,dy in P['mark']:
    if n not in L: continue
    if n!=main or hero is None and x==P['mark'][1][1]: items.append((y+dy/2+.3,(*L[n][0],'s'),x,L[n][1]*(1.6 if n==main else 1),False))
if MAP=='newyork':      # the statue and the spire as the game has them in Survivors levels 11 and 9
    def original(path,polygons,box):
        q=R.read_image(path)[...,:3]; q=q*(med/np.median(q.reshape(-1,3),0))**.35; hh,ww=q.shape[:2]; y,x=np.mgrid[:hh,:ww]; a=np.zeros((hh,ww),bool)
        for pts in polygons:
            c=np.zeros((hh,ww),bool)
            for (x0,y0),(x1,y1) in zip(pts,pts[1:]+pts[:1]): c^=((y0>y)!=(y1>y))&(x<(x1-x0)*(y-y0)/((y1-y0) or 1)+x0)
            a|=c
        x0,y0,x1,y1=box; q,a=q[y0:y1,x0:x1],smooth(a.astype(np.float32),3)[y0:y1,x0:x1]; hh,ww=int((y1-y0)*S/64),int((x1-x0)*S/64)
        return R.resize(q,hh,ww),R.resize(np.repeat(a[...,None],3,2),hh,ww)[...,0]
    q=R.read_image('art/design/scenery/usa/original-liberty.png')[...,:3]; g0=np.median(q.reshape(-1,3),0); hh,ww=q.shape[:2]
    d=np.abs(q-g0).max(-1); a=smooth(((smooth((d>46).astype(np.float32),5)>.45)).astype(np.float32),3); shade_=((q.mean(-1)<g0.mean()*.62)&(d<=60)); a=np.maximum(a,smooth(shade_.astype(np.float32),5)*.8)
    q=q*(1-(a<.5)[...,None])+med*(a<.5)[...,None]; h2,w2=int(hh*S/64),int(ww*S/64)
    hero=None; items.append((P['hero'][1]+1.6,(R.resize(q,h2,w2),R.resize(np.repeat(a[...,None],3,2),h2,w2)[...,0]),P['hero'][0],w2/S,False))
    spire=original('art/design/scenery/towers/original.png',[[(102,92),(130,112),(152,130),(187,180),(212,213),(247,258),(279,293),(289,343),(306,349),(323,378),(320,420),(286,452),(246,470),(220,468),(163,434),(163,418),(180,410),(158,396),(168,388),(139,330),(141,290),(137,245),(129,200),(129,150),(122,116)]],(98,88,328,475))
    n,x,y,dx,dy=next(m for m in P['mark'] if m[0]=='克莱斯勒大厦'); items.append((y+dy/2+.6,spire,x,spire[0].shape[1]/S,False))
if hero is not None: items.append((P['hero'][1]+1.4,(*hero,'s'),P['hero'][0],P['hero'][2],False))
if pillar is not None: items.append((P['hero'][1]+1.5,(*pillar,'s'),P['hero'][0]-4.0*P['hero'][2]/17,4.4*P['hero'][2]/17,False))
walls=-1
for k,w_,pts in P['line']:
    if k=='wall':
        for (a,b),(c,d) in zip(pts,pts[1:]):
            n=max(1,round(((c-a)**2+(d-b)**2)**.5/3.4))
            for i in range(n):
                x,y=a+(i+.5)/n*(c-a),b+(i+.5)/n*(d-b)
                if K[min(int(y),49)][min(int(x),49)]=='wall': items.append((y+.8,(*c6[5],'s'),x,(3.9,3,3.5,4.2,2.8)[(walls:=walls+1)%5],walls%3==1))
    if k=='cliff': items.append((max(q[1] for q in pts)+1,None,sum(q[0] for q in pts)/len(pts),7.8,False))
own_=[n for n in ('红砖公寓','公寓楼','板楼','圆楼','别墅') if n in L]; used_=[]
bx,by=P['block']; items.append((by+2.4,block,bx,120/21.33,False))
i=0
for n,x,y,dx,dy in P['tower']:
    if abs(x-bx)<3 and abs(y-by)<3: continue
    if MAP in ('pyongyang','dubai','tokyo','paris'):      # always the picture that is farthest away, with the apartment blocks of the city among them
        pool=[(q,q[0].shape[1]/S) for q in tw+mid]+[((*L[n_][0],'s'),L[n_][1]) for n_ in own_ if n_!='别墅' and 2.4<x<47.6 and not any(abs(a-x)<2.6 and 0<y+1.4-b<4 for k in ('rigs','own','contested','bunkers') for a,b in P[k])]
        kind=lambda k_: 0 if k_ in [id(q[0]) for q in tw] else k_      # the tall grey ones look alike
        c,wide=max(pool,key=lambda q:min([99]+[np.hypot(x-u,y-v) for k_,u,v in used_ if kind(k_)==kind(id(q[0][0]))])); used_.append((id(c[0]),x,y)); items.append((y+dy/2,c,x,wide,False)); continue
    c=(tw+mid)[i%len(tw+mid)] if dx>1.5 else mid[i%len(mid)]; i+=1; items.append((y+dy/2,c,x,c[0].shape[1]/S,False))
if own_ and MAP not in ('pyongyang','dubai','tokyo','paris'):          # some of the ordinary houses are the brick houses of the city
    low=P.get('low') or (0,0,0); far=[q for q in P['house'] if np.hypot(q[1]-low[0],q[2]-low[1])>low[2]+3][::3]
    def clear(x,y):    # they are taller than the houses plan.py counted on
        spots=[q for k in ('rigs','own','contested','bunkers') for q in P[k]]+[(x,y+.7-i) for i in range(5) if min(float(dist(q)[0][min(max(int((y+.7-i)*S),0),N-1),min(int((x+u)*S),N-1)]) for q in P['road'] for u in (-1.2,1.2))<.9]
        return not any(abs(a-x)<2.2 and 0<y+1.2-b<5.6 for a,b in spots)
    far=[q for q in far if clear(q[1],q[2])]
    for i,(n,x,y,dx,dy) in enumerate(far): c,wide=L[own_[i%len(own_)]]; items.append((y+dy/2+.4,(*c,'s'),x,wide,False))
    P['house']=[q for q in P['house'] if q not in far]
if MAP=='dubai':       # the office tower stands only once, beside the museum (landmark_map.py); at its three places three different high-rises
    other=iter([t_[4],t_[0],t_[1]]); at=[k for k,q in enumerate(items) if q[1] is not None and q[1][0] is L['公寓楼'][0][0]]
    for k in sorted(at,key=lambda k:items[k][0]): c,al=next(other); g=c.mean(-1,keepdims=True); c=((g+(c-g)*.65)*.86,al); items[k]=(items[k][0],(*c,'s'),items[k][2],3.1,items[k][4]); BIG[id(c[0])]=((),.1,.9,.5)
    # in reality the office tower stands southeast of the museum, about 200 m away: the two change places
    k=next(k for k,q in enumerate(items) if q[1] is not None and q[1][0] is L['未来博物馆'][0][0]); items[k]=(4.2,items[k][1],29,*items[k][3:])
    near=[k for k,q in enumerate(items) if q[1] is not None and abs(q[2]-28.2)<.5 and abs(q[0]-3.2)<.5 and q[1][0] is not L['未来博物馆'][0][0]]; assert len(near)==1,[(q[2],q[0]) for q in items if q[0]<9]
    q=sheet('office'); office=green(q,(0,0,q.shape[1],q.shape[0])); k=near[0]; items[k]=(11.9,(*office,'s'),29.9,4.2,False); BIG[id(office[0])]=((),.12,.9,.7)
for i,(n,x,y,dx,dy) in enumerate(P['house']): items.append((y+dy/2,hs[i%len(hs)],x,hs[i%len(hs)][0].shape[1]/S,False))
for i,(x,y,a_,b_) in enumerate(P['rubble']): items.append((y+b_,ru[i%4],x,ru[i%4][0].shape[1]/S,False))
m1=R.read_image('art/design/maps/mlti_01/map.jpg'); m1=R.resize(m1,m1.shape[0]*25*S//m1.shape[1],25*S)
tree=cut(m1,box((8,566,78,624)),.02) if False else None
def clump(b):
    x0,y0,x1,y1=box(b); p=m1[y0:y1,x0:x1].copy(); a=((np.abs(p-np.median(p.reshape(-1,3),0)).max(-1)-22)/18).clip(0,1)
    return p,smooth(a,3)
tree=clump((8,566,78,624)); cliff=clump((2,596,168,672))
items=[(y,cliff if c is None else c,x,w_,fl) for y,c,x,w_,fl in items]
for k,a,b,rx,ry in P['blob']:
    if k=='forest': items+=[(b+ry,tree,a,3.3,False),(b+ry-1,tree,a+1.4,2.8,True)]
def bit(i,path=D_+'island.png'):
    q=R.read_image(path)[...,:3]; H,W=q.shape[:2]
    c,al=green(q,(int(W*(i%3)/3),int(H*(i//3)/2),int(W*(i%3+1)/3),int(H*(i//3+1)/2))); ys,xs=np.nonzero(largest(al>.5,.02)); e=np.s_[ys.min():ys.max()+1,xs.min():xs.max()+1]; c=c[e]; g=c.mean(-1,keepdims=True); return (g+(c-g)*.7)*np.array([.93,.93,.8],np.float32),al[e]      # less pink
SUNK=[]; SHIPS='art/design/scenery/common/ships.png'      # number, middle, foot, width, share under water
if MAP=='dubai' and os.path.exists(D_+'island.png'):      # what lies on the island of the hotel and beside it, small and flat, clear of the road
    SMALL=[]
    for i,x,y,wide in ((0,2.8,35.8,1.9),(3,1.9,34.3,1.9),(4,3.6,34.4,1.1),(2,6.7,32.9,1.4),(5,1,32.6,.9),(1,8.25,31.9,1.9)):
        if i!=1: items.append((y,(*bit(i),'s'),x,wide,False)); SMALL.append(id(items[-1][1][0]))
        else: SUNK=[(y,bit(i),x,wide,.08)]
for i,x,y,wide,low in dict(dubai=((0,3.4,7.4,4.6,.2),(1,7.3,12.6,3.6,.2),(2,3,18.6,4.4,.11),(3,6.2,24.2,2.6,.08),(4,2.2,42.6,2,.12),(5,8.4,3.2,1.6,.03)),
        tokyo=((0,31,45.8,4.2,.2),(1,36.6,45.6,3.4,.2),(4,28.4,49,1.9,.12),(5,39.6,48,1.5,.03))).get(MAP,()): SUNK.append((y,bit(i,SHIPS),x,wide,low))
for y,c_,x,wide,low in sorted(SUNK,key=lambda q:q[0]): ruins.sink(G,S,*c_,x,y,wide,low)
# what the pictures hide: they are taller than the ground they stand on, which plan.py cannot know
def hidden():
    names={id(v[0][0]):n for n,v in L.items()}
    if hero is not None: names[id(hero[0])]=P['mark'][0][0]
    def off(a,b,q): return min(((a-x0-(t:=max(0,min(1,((a-x0)*(x1-x0)+(b-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2))))*(x1-x0))**2+(b-y0-t*(y1-y0))**2)**.5 for (x0,y0),(x1,y1) in zip(q,q[1:]))
    for y,c,x,w,fl in items:
        if c[0] is tree[0]: continue
        h=w*c[0].shape[0]/c[0].shape[1]; n=names.get(id(c[0]),'building'); a=c[1]>.5; hh,ww=a.shape
        seen=lambda px,py: 0<=px-(x-w/2)<w and 0<=py-(y-h)<h and a[min(int((py-y+h)/h*hh),hh-1),min(int((px-x+w/2)/w*ww),ww-1)]
        cells=[(i/4,j/4) for i in range(int((x-w/2)*4),int((x+w/2)*4)+1) for j in range(int((y-h)*4),int(y*4)+1)]
        r=sum(seen(px,py) and min(off(px,py,q) for q in P['road'])<.9 for px,py in cells)/16
        if r>.6: print('  %s at %.1f %.1f hides %.1f cells of road'%(n,x,y,r))
        for what in ('rigs','own','contested','bunkers','base'):
            for px,py in P[what]:
                if any(seen(px+u,py+v) for u in (-.5,0,.5) for v in (-.5,0,.5)) : print('  %s at %.1f %.1f hides %s %.1f %.1f'%(n,x,y,what,px,py))
hidden()
LEAN={id(L[n][0][0]):v for n,v in (('平壤凯旋门',-7),('五一体育场',-4),('人民大学习堂',6),('主体思想塔',10),('板楼',-6),('圆楼',9),('宫墙北段',4),('宫墙角楼',-6),('宫墙西段',-4),('宫墙南段',2),('大剧院',5),('人民大会堂',-1.5),('国家博物馆',1.5),('毛主席纪念堂',-3),('人民英雄纪念碑',11),('故宫',-3),('天坛',3),('故宫角楼',6),('布鲁克林大桥',-6),('帝国大厦',10),('熨斗大厦',-9),('华盛顿广场拱门',8),('中央车站',-5),('红砖公寓',7),('浅草寺五重塔',8),('雷门',-6),('皇居',7),('国会议事堂',-5),('彩虹大桥',-6),('公寓楼',6)) if n in L}
if MAP=='dubai' and os.path.exists(D_+'island.png'): LEAN|={k:v for k,v in zip(SMALL,(3,1,3,2,3))}
if MAP=='dubai': LEAN|={id(office[0]):2,id(L['帆船酒店'][0][0]):-3,id(L['迪拜之框'][0][0]):2,id(L['未来博物馆'][0][0]):-2,id(L['地铁站'][0][0]):2,id(hero[0]):-2}|{id(q[1][0]):v for q,v in zip([q for q in items if id(q[1][0]) in BIG and q[3]==3.1],(3,-3,2))}
if MAP=='pyongyang': LEAN|={id(hero[0]):-2,**{id(L[n][0][0]):v for n,v in (('平壤凯旋门',2),('五一体育场',-2),('人民大学习堂',-3),('主体思想塔',2),('板楼',-2),('圆楼',3))}}
if MAP=='paris': LEAN|={id(hero[0]):-2,**{id(L[n][0][0]):v for n,v in (('凯旋门',2),('巴黎圣母院',-2),('卢浮宫',2),('荣军院',-2))}}
LAID=[]; SMALL=globals().get('SMALL',[])
for y,c,x,w_,fl in sorted(items,key=lambda q:q[0]):
    if len(c)>2:
        how=(x,y,w_,LEAN.get(id(c[0]),(-5 if MAP in ('dubai','beijing') else -6 if MAP=='tokyo' else -12) if w_>9 else 7),.38 if id(c[0]) in BIG else (.55 if w_>12 else .07 if id(c[0]) in SMALL else .3) if MAP in ('dubai','tokyo','pyongyang','paris') else (.5 if pillar is not None else 1.4) if w_>9 else .38 if c[0] is L.get('人民英雄纪念碑',[[0]])[0][0] else .4 if id(c[0]) in {id(v[0][0]) for n,v in L.items() if n.startswith('宫墙') or n=='大剧院' and MAP=='moscow'} else .85)
        ruins.slump(G,S,med,ruins.fade(c[0],med,WORN),c[1],*how,small=[9,5,12,-8,10] if MAP=='tokyo' else [9,-11,12,-8,10],broad=BIG.get(id(c[0]))); LAID.append((how,c[0],c[1]))
    else: put(c[:2],x,y,w_,fl)
R.write_image(T+MAP+'_plain.png',G)
np.savez_compressed(T+MAP+'_ruins.npz',worn=WORN,how=np.array([q[0] for q in LAID]),med=med,**{'p%d'%i:q[1].clip(0,255).astype(np.uint8) for i,q in enumerate(LAID)},**{'a%d'%i:(q[2].clip(0,1)*255).astype(np.uint8) for i,q in enumerate(LAID)})     # for landmark_map.py

import base64,subprocess
R.write_image(T+MAP+'_final.png',G); subprocess.run(['sips','-Z','1800','-s','format','jpeg','-s','formatOptions','82',T+MAP+'_final.png','--out','art/design/maps/landmarks/'+MAP+'-mock.jpg'],capture_output=True)
b64=base64.b64encode(open('art/design/maps/landmarks/'+MAP+'-mock.jpg','rb').read()).decode()
o=[]
for k,c,st in (('rigs','#111','#ddd'),('own','#111','#ddd'),('contested','#111','#ffb52e')):
    for a,b in P[k]: o.append('<circle cx="%s" cy="%s" r=".55" fill="%s" stroke="%s" stroke-width=".22"/>'%(a,b,c,st))
for a,b in P['bunkers']: o.append('<rect x="%s" y="%s" width="1.1" height="1.1" fill="#25c4e8" stroke="#10343d" stroke-width=".18"/>'%(a-.55,b-.55))
for i,(a,b) in enumerate(P['base']): o.append('<circle cx="%s" cy="%s" r="2" fill="#0006" stroke="#fff" stroke-width=".25"/><text x="%s" y="%s" font-size="2">%d</text>'%(a,b,a,b+.7,i+1))
seen_=set()
for n,a,b,dx,dy in sorted(P['mark'],key=lambda q:-q[3]):
    if n in seen_: continue
    seen_.add(n); o.append('<text x="%s" y="%s" font-size="1.05" stroke="#1a120c" stroke-width=".28" paint-order="stroke">%s</text>'%(a,b+dy/2+1.5,n))
open('art/design/maps/landmarks/'+MAP+'-mock.html','w').write('<!DOCTYPE html><html lang="zh-CN"><meta charset="utf-8"><title>'+P['name']+'草图</title><style>body{margin:0;background:#1d1712;color:#eee;font-family:"PingFang SC","Microsoft YaHei",sans-serif}p{margin:10px 14px}div{position:relative;max-width:1100px;margin:auto}img,svg{display:block;width:100%%}svg{position:absolute;inset:0}text{fill:#fff;text-anchor:middle}</style><div><p>'+P['name']+'。白圈数字：出生点。黑点：各基地的油井。黄圈黑点：争夺的油井。青色方块：科技碉堡。</p></div><div><img alt="地图" src="data:image/jpeg;base64,%s"><svg viewBox="0 0 50 50">%s</svg></div></html>'%(b64,''.join(o)))
