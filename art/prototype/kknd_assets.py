import struct,zlib,re,glob,os,sys
R=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..'))+'/'
class L:
    def __init__(s,p):
        b=open(p,'rb').read(); n=struct.unpack('>I',b[4:8])[0]; s.d=d=b[8:8+n]; r=b[8+n:]
        n=struct.unpack('>I',r[4:8])[0]; rl=struct.unpack('<%dI'%(n//4),r[8:8+n//4*4]); cnt=rl[0]
        s.ptr=set(); s.h={}; i=1
        while i<=cnt:
            x=rl[i]
            if x&0x80000000: o=x&0x7fffffff; s.h[o]=d[o:o+4]
            elif x&0x40000000:
                i+=1
                for k in range(rl[i]+1): s.ptr.add((x&0xbfffffff)+4*k)
            else: s.ptr.add(x)
            i+=1
        t=s.u(0); s.sec={}
        while d[t:t+4]!=b'\0\0\0\0' and t+8<=len(d): s.sec[d[t:t+4].decode('latin1')]=s.u(t+4); t+=8
    def u(s,o): return struct.unpack_from('<I',s.d,o)[0]
    def tab(s,n):
        o=s.sec[n]; r=[]
        while o in s.ptr: r.append(s.u(o)); o+=4
        return r
    def sprite(s,o):
        fl,p=s.u(o+4),s.u(o+8); w,h,t=struct.unpack_from('<iib',s.d,p); q=p+9; px=bytearray(w*h)
        if t==0: px[:]=s.d[q:q+w*h]
        else:
            for y in range(h):
                e=q+s.d[q]; k=q+1; x=0
                while x<w and k<e:
                    x+=s.d[k]; k+=1
                    if x>=w or k>=e: break
                    c=min(s.d[k],w-x); k+=1; px[y*w+x:y*w+x+c]=s.d[k:k+c]; x+=c; k+=c
                q=e
        if fl&1: px=b''.join(bytes(px[y*w:y*w+w][::-1]) for y in range(h))
        return w,h,bytes(px),fl,p
def png(fn,w,h,rgb):
    c=lambda t,b:struct.pack('>I',len(b))+t+b+struct.pack('>I',zlib.crc32(t+b))
    raw=b''.join(b'\0'+bytes(rgb[y*w*3:y*w*3+w*3]) for y in range(h))
    open(fn,'wb').write(b'\x89PNG\r\n\x1a\n'+c(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+c(b'IDAT',zlib.compress(raw))+c(b'IEND',b''))
def mapitem(l,i=0):
    o=l.tab('MAPD')[i]; n=l.u(o); im=[l.u(o+4+4*k) for k in range(n)]; p=o+4+4*n; c=l.u(p)
    return im,[tuple(l.d[p+4+4*k:p+7+4*k]) for k in range(min(c,256))]
def raw_hash(l, image):
    """FNV-1a over the run-length encoded pixels, exactly as stored."""
    p = l.u(image + 8)
    w, h, t = struct.unpack_from("<iib", l.d, p)
    p, v = p + 9, 0x811C9DC5
    e = p + w * h
    if t:
        e = p
        for _ in range(h):
            e += l.d[e]
    for c in l.d[p:e]:
        v = (v ^ c) * 0x01000193 & 0xFFFFFFFF
    return w, h, v
