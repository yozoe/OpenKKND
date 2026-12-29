"""Tilts the drawing of a ruin, sinks it into the ground and heaps earth against it. Used by mock.py and art/prototype/landmark_map.py."""
import numpy as np
import repaint_map as R

def turn(p,a,deg,cx,cy,down):
    """Rigid: turned round the middle of its foot and lowered, nothing is bent."""
    h,w=a.shape; c,q=np.cos(np.radians(deg)),np.sin(np.radians(deg)); y,x=np.mgrid[:h,:w].astype(np.float32); y=y-down-cy; x=x-cx
    u,v=c*x+q*y+cx,-q*x+c*y+cy; ok=(u>=0)&(v>=0)&(u<w-1)&(v<h-1); u=u.clip(0,w-1.01); v=v.clip(0,h-1.01); i,j=v.astype(int),u.astype(int); f,g=v-i,u-j
    im=np.concatenate([p*a[...,None],a[...,None]],2)
    o=(im[i,j]*((1-f)*(1-g))[...,None]+im[i,j+1]*((1-f)*g)[...,None]+im[i+1,j]*(f*(1-g))[...,None]+im[i+1,j+1]*(f*g)[...,None])*ok[...,None]
    return o[...,:3]/np.maximum(o[...,3:],1e-3),o[...,3]
def fade(p,med,worn=False):
    """Weathered for decades: darker, less colourful, a film of the soil. Still a little lighter than the ordinary houses, so that a landmark is seen at once."""
    light,colour,dust=(.95,.85,.08) if worn else (.72,.62,.12)      # weathered drawings are dark already
    grey=p.mean(-1,keepdims=True); p=(grey+(p-grey)*colour)*light
    return p*(1-dust)+med*dust
def parts(a,S):
    h,w=a.shape; m=a>.5; st=4; c=m[:h//st*st,:w//st*st].reshape(h//st,st,w//st,st).any((1,3)); lab=np.where(c,np.arange(1,c.size+1).reshape(c.shape),0)
    while True:
        q=np.pad(lab,1); q=np.where(c,np.maximum.reduce([q[1:-1,1:-1],q[:-2,1:-1],q[2:,1:-1],q[1:-1,:-2],q[1:-1,2:]]),0)
        if (q==lab).all(): break
        lab=q
    big=np.zeros((h,w),int); z=np.repeat(np.repeat(lab,st,0),st,1); big[:z.shape[0],:z.shape[1]]=z
    out=[]
    for k in np.unique(lab[lab>0]):
        ys,xs=np.nonzero(big==k)
        if (m&(big==k)).sum()>S*S*.08: out.append((ys.min(),ys.max()+1,xs.min(),xs.max()+1,big==k))
    return sorted(out,key=lambda q:q[1])
def slump(G,S,med,p,a,x,y,wide,deg,depth,small=(9,-11,12,-8,10),laid=None,broad=None):
    """Tilted and half sunk: every separate piece leans as a whole, one side deep in the ground, the other raised."""
    if broad: return settle(G,S,med,p,a,x,y,wide,deg,depth,laid,*broad)
    k=wide*S/p.shape[1]; h,w=int(p.shape[0]*k),int(p.shape[1]*k); p=R.resize(p,h,w); a=R.resize(np.repeat(a[...,None],3,2),h,w)[...,0].clip(0,1)
    X0,Y0=int(x*S-w/2),int(y*S-h); rr=np.random.default_rng(3); under=G.copy() if laid is not None else None; N,wd=G.shape[:2]; ps=parts(a,S); largest=max(range(len(ps)),key=lambda i:(ps[i][1]-ps[i][0])*(ps[i][3]-ps[i][2]))
    for i,(t0,t1,l0,l1,mk) in enumerate(ps):
        hh,ww=t1-t0,l1-l0; d=min(depth*S,hh*(.34 if hh>1.6*S and i==largest else .2)); g=deg if i==largest else small[i%5]
        lim=np.degrees(np.arcsin(min(.95,(2.7 if depth==.8 else 1.9)*d/ww))); g=float(np.clip(g,-lim,lim)); M=int(.45*S+hh*abs(np.sin(np.radians(g))))+4
        P_=np.zeros((hh+2*M,ww+2*M,3),np.float32); A_=np.zeros((hh+2*M,ww+2*M),np.float32); P_[M:M+hh,M:M+ww]=p[t0:t1,l0:l1]; A_[M:M+hh,M:M+ww]=(a*mk)[t0:t1,l0:l1]
        m=A_[M:M+hh,M:M+ww]>.5; foot=np.where(m.any(0),hh-1-m[::-1].argmax(0),0).astype(float)
        for r,fn in ((max(3,min(int(1.7*S),ww//3)),'max'),(max(3,min(int(.9*S),ww//6)),'mean')): foot=getattr(np.lib.stride_tricks.sliding_window_view(np.pad(foot,r,mode='edge'),2*r+1),fn)(1)
        foot=M+np.pad(foot,M,mode='edge'); H_,W_=A_.shape
        P_,A_=turn(P_,A_,g,M+ww/2,foot[M+ww//2],d)
        n=np.arange(W_); nz=sum(np.interp(n,np.arange(0,W_+e,e),rr.uniform(-1,1,len(np.arange(0,W_+e,e))))*v for e,v in ((S*1.2,.12),(S*.35,.07),(S*.1,.03)))*S
        line=foot-S*.12-nz; dy=np.arange(H_)[:,None]-line[None]
        hit=((A_>.5)&(np.abs(dy)<max(4,S/12))).any(0).astype(float); r=S//4; near=np.convolve(np.pad(hit,r,mode='edge'),np.ones(2*r+1)/(2*r+1),'valid')
        A_=A_*(.5-dy/3).clip(0,1); dust=np.exp(-(-dy).clip(0)/(S*.16))*(dy<=0)*.6; P_=P_*(1-dust[...,None])+med*dust[...,None]
        ox,oy=X0+l0-M,Y0+t0-M; gl=int(round(float(line[int(M+ww/2)])))
        q=A_[:gl+S//3]; h2=max(int(q.shape[0]*.45),2); z=R.resize(np.repeat(q[...,None],3,2),h2,W_)[...,0]
        for j in range(h2):
            yy_=oy+q.shape[0]-S//3-h2+j+4; o=ox+int((h2-j)*.55); u,v=max(o,0),min(o+W_,wd)
            if 0<=yy_<N and v>u: G[yy_,u:v]*=1-.42*z[j,u-o:v-o,None]
        # earth heaped up against the piece, higher on the deep side
        deep=1+.7*np.sign(g)*np.linspace(-1,1,W_)*(abs(g)>1); top=line-S*.05*deep; e=np.arange(H_)[:,None]-top[None]; thick=S*(.2+.13*deep); u_=(e/thick).clip(0,1); soil=(e>=0)*(1-u_)**.8*near[None]
        grain=rr.normal(0,1,(H_,W_)); grain=(grain+np.roll(grain,1,0)+np.roll(grain,1,1)+np.roll(grain,(1,1),(0,1)))/4; shade_=1.12-.42*u_+grain*.10
        ya,xa=max(oy,0),max(ox,0); yb,xb=min(oy+H_,N),min(ox+W_,wd); sl=(slice(ya-oy,yb-oy),slice(xa-ox,xb-ox))
        al=A_[sl][...,None]; G[ya:yb,xa:xb]=G[ya:yb,xa:xb]*(1-al)+P_[sl]*al
        if laid is not None: laid.append((ya,xa,al[...,0].copy(),line[xa-ox:xb-ox]+oy))
        so=soil[sl][...,None]; G[ya:yb,xa:xb]=G[ya:yb,xa:xb]*(1-so)+((med*shade_[...,None])[sl] if laid is None else under[ya:yb,xa:xb]*(1.06-.36*u_)[sl][...,None])*so
def cloud(rr,h,w,sizes):
    """Uneven field from 0 to 1, sizes = (pixels, weight)."""
    out=np.zeros((h,w),np.float32)
    for e,v in sizes:
        q=rr.random((max(int(h/e),1)+2,max(int(w/e),1)+2)).astype(np.float32); out+=v*R.resize(np.repeat(q[...,None],3,2),h,w)[...,0]
    lo,hi=np.percentile(out,(2,98)); return ((out-lo)/max(hi-lo,1e-3)).clip(0,1)
def spread(a,n):
    """Mean over 2n+1 pixels both ways."""
    for k in (0,1):
        q=np.pad(a,[(n+1,n) if i==k else (0,0) for i in (0,1)],mode='edge').cumsum(k,dtype=np.float64); m=2*n+1
        a=((q[m:]-q[:-m]) if k==0 else (q[:,m:]-q[:,:-m])).astype(np.float32)/m
    return a
def settle(G,S,med,p,a,x,y,wide,deg,depth,laid,open_,high=.15,up=.9,tower=0,seed=None):
    """A low, broad building that covers a large area. Its shadow is a narrow strip as long as its walls are high, not the whole outline. high: that length in cells, small where
    steps or a terrace run down to the ground. Its foot (up: also where it lies so many cells above the lowest point) and the sides in open_ ("left", "right"), where steps or a terrace lie on the ground, vanish unevenly under the soil that is there; broken stone lies around it.
    tower: something tall stands on it, so many cells above the lowest point: it throws the slanting shadow of the other tall ruins on the ground, besides the strip. seed: other stones, for a drawing that appears more than once."""
    k=wide*S/p.shape[1]; h,w=int(p.shape[0]*k),int(p.shape[1]*k); M=int(1.1*S); H,W=h+2*M,w+2*M; rr=np.random.default_rng(int(x*7+y*3) if seed is None else seed); N,wd=G.shape[:2]
    P_=np.zeros((H,W,3),np.float32); A_=np.zeros((H,W),np.float32); P_[M:M+h,M:M+w]=R.resize(p,h,w); A_[M:M+h,M:M+w]=R.resize(np.repeat(a[...,None],3,2),h,w)[...,0].clip(0,1)
    P_,A_=turn(P_,A_,deg,W/2,H-M,0); ox,oy=int(x*S-w/2)-M,int(y*S-h)-M
    ya,xa,yb,xb=max(oy,0),max(ox,0),min(oy+H,N),min(ox+W,wd); s=np.s_[ya-oy:yb-oy,xa-ox:xb-ox]; under=np.zeros((H,W,3),np.float32); under[:]=med; under[s]=G[ya:yb,xa:xb]
    m=A_>.5; rows=np.arange(H)[:,None]; cols=np.arange(W)[None]
    # how far a point lies inside the outline, from the foot and from the open sides
    foot=np.where(m.any(0),H-1-m[::-1].argmax(0),0); foot=np.where(foot>H-M-up*S,foot,H*9); left=np.where(m.any(1),m.argmax(1),W); right=np.where(m.any(1),W-1-m[:,::-1].argmax(1),0)
    flat=lambda v,n: np.median(np.lib.stride_tricks.sliding_window_view(np.pad(v.astype(np.float32),n,mode='edge'),2*n+1),1)
    deep=np.full((H,W),9.,np.float32); deep=np.minimum(deep,(foot[None]-rows)/S)
    if 'left' in open_: deep=np.minimum(deep,(cols-flat(left,S//12)[:,None])/S)
    if 'right' in open_: deep=np.minimum(deep,(flat(right,S//12)[:,None]-cols)/S)
    big,fine=cloud(rr,H,W,((S*1.3,1),(S*.5,.6))),cloud(rr,H,W,((S*.16,1),(S*.05,.6),(S*.02,.4)))
    reach=depth*(.15+1.45*big**1.6)                               # cells the soil reaches in, here a hand, there a heap over the steps
    cover=((reach-deep+(fine-.5)*.26)/.05).clip(0,1)
    film=(1-(deep-reach)/.7).clip(0,1)*(.25+.45*fine)*(deep<8)       # thinner and thinner farther up
    lay=A_*(1-cover)
    # shadow of what still shows, to the lower right as in the drawings of the game, soft at its end; none along an outline that is under the soil
    long=max(int(high*S),2); cast=np.zeros((H,W),np.float32); steps=12
    for i in range(1,steps+1):
        dx,dy=int(long*i/steps),int(long*.22*i/steps); q=np.zeros((H,W),np.float32); q[dy:,dx:]=lay[:H-dy,:W-dx]; cast=np.maximum(cast,q*(1-.45*i/steps))
    if tower:
        # every column from its own foot, else what lies on rising ground throws a shadow apart from itself
        some=m.any(0); f_=np.interp(np.arange(W),np.flatnonzero(some),(H-1-m[::-1].argmax(0))[some]); f_=np.minimum(flat(f_,S//3)-.12*S,H-M-tower*S); cast*=.6; to=np.arange(W)
        for t in range(int(f_.max())):
            v=(f_-t).astype(int); v2=(f_-.45*t).astype(int); u2=to+int(.25*t); ok=(v>=0)&(v2>=0)&(u2<W); np.maximum.at(cast,(v2[ok],u2[ok]),lay[v[ok],to[ok]]*.85)
    cast=spread(cast,max(S//26,1))*.5; close=spread(lay,max(S//14,1))*.38
    # soil that has blown against it is the ground of the place itself, a little lighter where it lies on the steps
    ground=under*(1+.10*(spread(A_*cover,S//10)*(.4+fine))[...,None]); grit=cloud(rr,H,W,((S*.03,1),(S*.012,1)))[...,None]
    near=spread(((A_>.5)&(deep<1)).astype(np.float32),S//5).clip(0,.5)[...,None]*2*(.25+.75*big[...,None]); ground=ground*(1-.30*near)+(med*(.74+.4*grit))*.30*near     # dust and grit over the paving around it
    g=ground*(1-np.maximum(cast,close)[...,None])
    pic=P_*(1-film[...,None])+(med*(.78+.4*fine[...,None]))*film[...,None]; g=g*(1-lay[...,None])+pic*lay[...,None]
    # broken stone with edges and faces, thick where the soil meets the building, single pieces farther out
    tone=np.median(P_[m][::97],0); tone=tone*min(1,96/tone.mean()); seam=spread(cover*A_,S//8)*spread(lay,S//8)*4; edge=np.argwhere((rr.random((H,W))<seam.clip(0,1)**1.5+.04*(spread(A_,S//2)>.1)*(deep<.2))&(rows>M+h*.1)&(deep<1.2))
    edge=edge[rr.permutation(len(edge))[:int(wide*46)]] if len(edge) else edge
    for cy,cx in edge[np.argsort(edge[:,0])] if len(edge) else ():
        size=S*(.010+.052*rr.random()**2.6); e=int(size*2)+3
        if not (e<cy<H-e and e<cx<W-e): continue
        v,u=np.mgrid[-e:e+1,-e:e+1].astype(np.float32); v=v*1.3; tu=rr.uniform(0,3.14); long_=rr.uniform(1,1.7); a_,b_=(u*np.cos(tu)+v*np.sin(tu))/long_,-u*np.sin(tu)+v*np.cos(tu)
        an=np.arange(5)*1.257+rr.uniform(-.45,.45,5); d=np.max([(a_*np.cos(k_)+b_*np.sin(k_))/(size*rr.uniform(.7,1.05)) for k_ in an],0); stone=((1-d)*size/1.3).clip(0,1)
        face=(v-u*rr.uniform(-.5,.5))>size*rr.uniform(-.05,.35); light=np.where(face,.95,1.5)+rr.uniform(-.2,.12); sh=np.roll(stone,(max(int(size*.35),1),max(int(size*.6),1)),(0,1)); q=np.s_[cy-e:cy+e+1,cx-e:cx+e+1]
        g[q]*=1-.42*(sh*(1-stone))[...,None]; c=(tone*.75+med*.25)*light[...,None]*(.8+.4*fine[q][...,None]); g[q]=g[q]*(1-stone[...,None])+c*stone[...,None]
    G[ya:yb,xa:xb]=g[s]
    if laid is not None: laid.append((ya,xa,lay[s].copy(),flat(np.where(foot>H,H-M,foot),S//4)[xa-ox:xb-ox]+oy-.15*S))
def sink(G,S,p,a,x,y,wide,low):
    """A shipwreck: the share low of its height is under water, above the water line the hull fades into the colour of the sea. x, y is the middle of the foot of the drawing."""
    k=wide*S/p.shape[1]; h,w=int(p.shape[0]*k),int(p.shape[1]*k); pad=int(.2*S); N,M=G.shape[:2]
    p=np.pad(R.resize(p,h,w),((0,pad),(0,pad),(0,0)),mode='edge'); a=np.pad(R.resize(np.repeat(a[...,None],3,2),h,w)[...,0].clip(0,1),((0,pad),(0,pad))); top,left=int(y*S-h-pad),int(x*S-w/2-pad/2); down=low*h; h+=pad; w+=pad
    m=a>.5; foot=np.where(m.any(0),h-1-m[::-1].argmax(0),0).astype(float); n=max(3,w//14); foot=np.convolve(np.pad(foot,n,mode='edge'),np.ones(2*n+1)/(2*n+1),'valid')-down
    up=((foot[None]-np.arange(h)[:,None])/(S*.28)).clip(0,1); u,v=max(-top,0),max(-left,0); e=np.s_[top+u:min(top+h,N),left+v:min(left+w,M)]; q=np.s_[u:u+e[0].stop-e[0].start,v:v+e[1].stop-e[1].start]
    sea=np.median(G[e].reshape(-1,3),0); p=p*(.55+.45*up[...,None])+sea*(.45-.45*up[...,None]); a=a*(.1+.9*up)
    sh=np.pad(a,((int(.12*S),0),(int(.14*S),0)))[:h,:w]; part=G[e].astype(np.float32)*(1-.3*sh[q][...,None]); G[e]=np.clip(part*(1-a[q][...,None])+p[q]*a[q][...,None],0,255)
