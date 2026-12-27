"""Run with Blender's standalone Python on macOS. Steps: refs, pack, check."""
from pathlib import Path
import sys, struct, subprocess
import numpy as np
P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P))
import kknd_assets as K
import menu
from repaint_map import encode_blocks, read_image, resize, write_image
D = P.parent / 'design/screens'
HD = P.parents[1] / 'bin/HD'
MAPS = [('WAIT',0,'wait',10), ('FMV',0,'briefing_1',10), ('FMV',1,'briefing_2',10),
        ('SUPER',13,'mission_pictures',4)]


def source(file, index):
    level = K.L(str(HD.parent / f'LEVELS/640/{file}.LVL'))
    layers, pal = K.mapitem(level,index)
    layer = layers[0]
    nx, ny = level.u(layer+12), level.u(layer+16)
    rgb = np.zeros((ny*32,nx*32),np.uint8)
    fingerprint = 0x811c9dc5
    for k in range(nx*ny):
        t = level.u(layer+20+4*k)
        y, x = divmod(k,nx)
        if t:
            rgb[y*32:y*32+32,x*32:x*32+32] = np.frombuffer(level.d,np.uint8,1024,t+4).reshape(32,32)
        if k % 7 == 0:
            for i in range(5,1024,331):
                fingerprint = ((fingerprint ^ (level.d[t+4+i] if t else 0))*0x01000193)&0xffffffff
    return np.array(pal,np.float32)[rgb],fingerprint


def refs():
    pages = []
    for file,index,name,margin in MAPS:
        a,h = source(file,index)
        print(name, a.shape, hex(h))
        write_image(D/(name+'_original.png'),a)
        if file == 'SUPER':
            for i,b in enumerate(np.split(a,6)):
                write_image(D/f'mission_{i+1}_original.png',b)
                pages.append(b)
        elif file == 'WAIT':
            pages.extend([a[:480],a[490:970]])
        else:
            pages.append(a[:480,:640])
    write_image(D/'original.png',np.vstack([np.hstack(pages[i:i+2]) for i in range(0,10,2)]))


COPY = [
    'Published by Melbourne House',
    'Designed and Programmed by Beam Software Pty. Ltd.',
    'Krush, Kill & Destroy ©1997 Beam Software Pty. Ltd.',
    'The EA Logo is a trademark of Electronic Arts.',
    'Any Logo appearing in this game are copyright protected',
    'by their respective owners.',
    'Video Beam™ is a trade mark of Beam Software.',
]


def wait():
    # Match the size and vertical centres of the original logo and type.
    import os
    os.environ.setdefault('CLANG_MODULE_CACHE_PATH', str(P/'out/screens_swift'))
    a = np.full((3968,5120,3),[2,2,6],np.float32)
    logo = resize(read_image(menu.ART+'background/background.png')[:487],704,1440)
    edge = np.minimum(np.arange(1440),np.arange(1440)[::-1])
    fade = np.clip(edge/65,0,1)[None,:,None]*np.clip(np.arange(704)[::-1]/15,0,1)[:,None,None]
    # Remove the charcoal backing in the outer shadows.
    peak = logo.max(2,keepdims=True)
    outer = np.clip((140-edge)/70,0,1)[None,:,None]
    top = np.clip(1-np.arange(704)/100,0,1)[:,None,None]
    alpha = fade*np.clip((peak-30-57*np.maximum(outer,top))/48,0,1)
    for y in (58,610):
        b = a[y*4:y*4+704,1840:3280]
        b += alpha*(logo-b)
    def line(mask, y, width, height, colour):
        yy,xx = np.nonzero(mask>.01)
        glyph = mask[yy.min():yy.max()+1,xx.min():xx.max()+1]
        ink = np.clip(resize(glyph[...,None],height,width),0,1)
        b = a[y*4:y*4+height,2560-width//2:2560-width//2+width]
        b += ink*(colour-b)
    line(menu.labels(['正在载入'],900,180,120)[0],257,704,105,[250,234,207])
    for i,(mask,w) in enumerate(zip(menu.labels(COPY,3800,96,72),[300,564,552,482,594,284,510])):
        line(mask,836+i*16,w*4,48,[245,240,232])
    return a


def pack_background(file,index,name,margin,images):
    original,key = source(file,index)
    h,w = original.shape[:2]
    w += 64*margin
    with (HD/(name+'.hdm')).open('wb') as f:
        f.write(struct.pack('<4s7I',b'KHDM',2,4,w//32,h//32,key,0,margin))
        rows = 0
        for a in images:
            assert a.shape[1:] == (4*w,3) and len(a)%4 == 0
            rows += len(a)
            for y in range(0,len(a),512):
                encode_blocks(np.clip(a[y:y+512],0,255)).tofile(f)
        assert rows == h*4
        f.write(bytes(2*(w//32)*(h//32)+4))  # no upper layer
        print(name,hex(key),f.tell(),flush=True)


WINDOWS = [(38,31,320,240),(240,313,160,128),(400,40,200,224)]


def briefing(index):
    a = resize(read_image(D/f'briefing_{index+1}.png'),1948,2560)
    # Register bezel edges independently of the generator's aspect ratio.
    def register(a,src,dst):
        t = np.interp(np.arange(dst[-1]*4),np.array(dst)*4,np.array(src)*4)
        i = t.astype(int)
        return a[i]+(a[np.minimum(i+1,len(a)-1)]-a[i])*(t-i).astype('f')[:,None,None]
    ys = ([0,27,273,310,443,487],[0,29,260,294,436,487])[index]
    a = register(a,ys,[0,28,274,310,444,480])
    xs = ([0,34,354,391,607,640],[0,32,357,390,606,640])[index]
    # Ease the horizontal correction out between the two rows of apertures.
    for y in range(1096,1240):
        t = (1240-y)/144
        dst = np.array([0,35,361,395,609,640])
        a[y] = register(a[y,:,None],np.array(xs)*t+dst*(1-t),dst)[:,0]
    a[:1096] = register(a[:1096].swapaxes(0,1),xs,[0,35,361,395,609,640]).swapaxes(0,1)
    a *= .82
    # Continue the dark recessed steel backing behind the standalone console.
    steel = read_image(menu.ART+'background/background.png')[535:975,500:945]
    side = resize(steel,2048,1408)
    side *= np.linspace(.18,.66,1408,dtype='f')[None,:,None]
    wide = np.zeros((2048,5248,3),'f')
    wide[:,:1280] = side[:,128:]
    wide[:,-1408:] = side[:,::-1]
    wide[:1920,1280:3840] = a
    original,_ = source('FMV',index)
    for x,y,w,h in WINDOWS:
        wide[y*4:(y+h)*4,(320+x)*4:(320+x+w)*4] = original[y+30,x+30]
    return wide


def missions():
    original,_ = source('SUPER',13)
    for i,ref in enumerate(np.split(original,6)):
        a = read_image(D/f'mission_{i+1}.png')
        # Match the sepia ramp of each still, retaining brightness detail.
        lum = a.mean(2)
        mid = lum[:,int(.143*a.shape[1]):int(.857*a.shape[1])]
        q = [1,10,30,50,70,90,99]
        lo = np.percentile(mid,q)
        hi = np.percentile(ref,q,axis=(0,1))
        for c in range(3):
            a[:,:,c] = .48*a[:,:,c]+.52*np.interp(lum,lo,hi[:,c])
        yield resize(a,1920,3584)


def build():
    pack_background(*MAPS[0],[wait()])
    for i in range(2):
        pack_background(*MAPS[i+1],[briefing(i)])
    pack_background(*MAPS[3],missions())


def decode(blocks):
    h,w = blocks.shape[:2]
    a = blocks[:,:,:3].astype(np.int16)[:,:,None,None,::-1]
    b = blocks[:,:,3:6].astype(np.int16)[:,:,None,None,::-1]
    q = (blocks[:,:,6:,None] >> np.array([0,2,4,6],np.uint8)) & 3
    rgb = (a*(3-q[...,None])+b*q[...,None]+1)//3
    return rgb.transpose(0,2,1,3,4).reshape(h*4,w*4,3).astype(np.uint8)


def check():
    rows = []
    for file,index,name,margin in MAPS:
        orig,key = source(file,index)
        h,w = orig.shape[:2]
        w += 64*margin
        data = (HD/(name+'.hdm')).read_bytes()
        assert struct.unpack_from('<4s7I',data) == (b'KHDM',2,4,w//32,h//32,key,0,margin)
        end = 32+h*w*10
        assert data[end:] == bytes(2*(w//32)*(h//32)+4)
        blocks = np.frombuffer(data,np.uint8,w*h*10,32).reshape(h,w,10)
        if file == 'WAIT':
            assert np.all(decode(blocks[480:512]) == [2,2,6])
        for y in ([0,490] if file=='WAIT' else range(0,h,480) if file=='SUPER' else [0]):
            a = decode(blocks[y:y+480])
            x = margin*128
            centre = a[:,x:x+2560]
            if file=='FMV':
                for u,v,b,c in WINDOWS:
                    assert np.all(centre[v*4:(v+c)*4,u*4:(u+b)*4] == orig[v+30,u+30])
            if file!='SUPER':
                write_image(P/f'out/screens_{name}_{y}.png',resize(centre.astype('f'),480,640))
            old = orig[y:y+480,:640]
            wide = np.pad(old,((0,0),(107,107),(0,0)))
            parts = (old,centre,wide,a[:,x-428:x+2988])
            row = np.full((160,984,3),53,np.float32)
            left = 4
            for part,width in zip(parts,[204,204,272,272]):
                row[3:156,left:left+width] = resize(part.astype('f'),153,width)
                left += width+8
            rows.append(row)
        print(name,'verified')
    path = P/'out/screens_proof.png'
    write_image(path,np.vstack(rows))
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',str(path),'--out',str(D/'check.jpg')],check=True)


if __name__ == '__main__':
    {'refs':refs,'pack':build,'check':check}[sys.argv[1]]()
