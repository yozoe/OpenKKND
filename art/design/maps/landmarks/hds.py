import struct,numpy as np
def load(name):
    d=open('bin/HD/%s.hds'%name,'rb').read(); m,v,sc,n,team=struct.unpack_from('<4s4I',d); o=[]
    for i in range(n): o.append(struct.unpack_from('<4I4iI',d,20+36*i))
    return d,o
def pic(d,e):
    h,ow,oh,mi,x,y,w,hh,off=e; q=np.frombuffer(d,np.uint8,w*hh*5,off); p=q[:w*hh*4].reshape(hh,w,4).astype(np.float32)
    return p[...,2::-1],p[...,3]/255   # premultiplied RGB, alpha
