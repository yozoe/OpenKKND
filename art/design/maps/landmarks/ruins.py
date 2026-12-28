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
def slump(G,S,med,p,a,x,y,wide,deg,depth,small=(9,-11,12,-8,10),laid=None):
    """Tilted and half sunk: every separate piece leans as a whole, one side deep in the ground, the other raised."""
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
def sink(G,S,p,a,x,y,wide,low):
    """A shipwreck: the share low of its height is under water, above the water line the hull fades into the colour of the sea. x, y is the middle of the foot of the drawing."""
    k=wide*S/p.shape[1]; h,w=int(p.shape[0]*k),int(p.shape[1]*k); pad=int(.2*S); N,M=G.shape[:2]
    p=np.pad(R.resize(p,h,w),((0,pad),(0,pad),(0,0)),mode='edge'); a=np.pad(R.resize(np.repeat(a[...,None],3,2),h,w)[...,0].clip(0,1),((0,pad),(0,pad))); top,left=int(y*S-h-pad),int(x*S-w/2-pad/2); down=low*h; h+=pad; w+=pad
    m=a>.5; foot=np.where(m.any(0),h-1-m[::-1].argmax(0),0).astype(float); n=max(3,w//14); foot=np.convolve(np.pad(foot,n,mode='edge'),np.ones(2*n+1)/(2*n+1),'valid')-down
    up=((foot[None]-np.arange(h)[:,None])/(S*.28)).clip(0,1); u,v=max(-top,0),max(-left,0); e=np.s_[top+u:min(top+h,N),left+v:min(left+w,M)]; q=np.s_[u:u+e[0].stop-e[0].start,v:v+e[1].stop-e[1].start]
    sea=np.median(G[e].reshape(-1,3),0); p=p*(.55+.45*up[...,None])+sea*(.45-.45*up[...,None]); a=a*(.1+.9*up)
    sh=np.pad(a,((int(.12*S),0),(int(.14*S),0)))[:h,:w]; part=G[e].astype(np.float32)*(1-.3*sh[q][...,None]); G[e]=np.clip(part*(1-a[q][...,None])+p[q]*a[q][...,None],0,255)
