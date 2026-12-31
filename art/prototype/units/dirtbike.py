"""Compact Survivors chopper. Blender queue steps: block, preview, render, pack, check."""
import os, sys, struct, subprocess, math
import numpy as np
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.dirname(sys.path[0]))
import kknd_assets as K
if 'bpy' in sys.modules:
    from common import *
    from hdpack import Pack, load
    import rifleman_unit as R
    from vehicles import place

A=K.R+'art/design/dirtbike/'
O=K.R+'art/prototype/out/dirtbike_'
OLD=K.R+'art/prototype/out/queue/dirtbike-v2.hds'
LIVE=K.R+'bin/HD/dirtbike.hds'
SAND=(205,171,120)
ROWS=[(1024,0,0),(960,0,1),(960,1,2),(896,0,1)]
TEST=[0,4,8,6,12,2,10,14]
CELL=(72,64)
ANCHOR=(30,40)

def save(name,a,final=False):
    path=O+name+'.png'
    K.png(path,a.shape[1],a.shape[0],a.astype('uint8').tobytes())
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','97',path,'--out',
                    (A if final else O)+name+'.jpg'],stdout=subprocess.DEVNULL,check=True)

def packdata(path):
    data=open(path,'rb').read()
    result={}
    cover=[]
    for i in range(struct.unpack_from('<I',data,12)[0]):
        v,w,h,m,x,y,a,b,o=struct.unpack_from('<4I4iI',data,20+36*i)
        p=np.frombuffer(data,np.uint8,a*b*5,o)
        rgba=p[:a*b*4].reshape(b,a,4)
        cover.append((p[a*b*4:].reshape(b,a)[rgba[:,:,3]>242]>128).mean())
        result[v,w,h,m]=x,y,rgba
    print(len(result),'mask min/mean',round(min(cover),3),round(np.mean(cover),3))
    return result

def frames():
    l=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
    pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1])
    pal[0]=SAND
    for i,(t,f,r) in enumerate(ROWS):
        for d in range(16):
            seq=l.u(l.tab('MOBD')[7]+t+d*4)
            assert seq+4+4*f in l.ptr and seq+(12 if t==960 else 8) not in l.ptr
            fr=l.u(seq+4+4*f)
            x,y=struct.unpack_from('<ii',l.d,fr)
            im=l.u(fr+12)
            w,h,p,fl,_=l.sprite(im)
            yield (i,d),(K.raw_hash(l,im)[2],w,h,fl&1),80-4*x,80-4*y,pal[np.frombuffer(p,np.uint8).reshape(h,w)].repeat(4,0).repeat(4,1)

def tile(p,x,y):
    b=np.full((160,160,3),SAND,np.uint8)
    if p.shape[2]==4:
        p=np.clip(p[:,:,2::-1]+np.array(SAND)*(1-p[:,:,3:]/255),0,255)
    h,w=p.shape[:2]
    b[max(0,y):y+h,max(0,x):x+w]=p[max(0,-y):160-y,max(0,-x):160-x]
    return b

def zoom(a,n):
    return a.repeat(n,0).repeat(n,1)

def bitmap(path):
    tmp=O+'reference.bmp'
    subprocess.run(['sips','-s','format','bmp',path,'--out',tmp],check=True,stdout=subprocess.DEVNULL)
    data=open(tmp,'rb').read()
    w,h=struct.unpack_from('<ii',data,18)
    channels=struct.unpack_from('<H',data,28)[0]//8
    a=np.frombuffer(data,np.uint8,offset=struct.unpack_from('<I',data,10)[0]).reshape(abs(h),w,channels)
    return a[::-1 if h>0 else 1,:,2::-1]

def fleet(pics,name):
    tank=bitmap(K.R+'art/design/anaconda_tank/check.jpg')
    rows=[]
    for d in (2,4,6,8):
        x=d%3*528+264
        y=sum((240,216,228)[:d//3])
        cell=tank[y:y+216,x:x+264]
        rows.append(np.hstack([cell,np.pad(pics[d],((28,28),(0,0),(0,0)),mode='edge')]))
    save(name,np.vstack([np.hstack(rows[:2]),np.hstack(rows[2:])]),name=='fleet')

def check(old=False):
    prev=packdata(OLD if os.path.exists(OLD) else LIVE)    # OLD is not in Git
    live=prev if old else packdata(LIVE)
    assert set(live)==set(prev)=={k for _,k,*_ in frames()}
    tiles={}
    for ref,key,x,y,p in frames():
        x-=17
        row=[tile(p,x,y)]
        for pack in (prev,live):
            dx,dy,im=pack[key]
            row.append(tile(im,x+dx,y+dy))
        tiles[ref]=row
    def pair(i,d):
        return np.hstack(tiles[i,d][::2])
    board=np.vstack([np.hstack([pair(i,d) for d in range(j,j+4)]) for i in (0,1) for j in range(0,16,4)]
                    +[np.hstack([pair(i,d) for i in (0,3,1,2)]) for d in (4,10)])
    save('old' if old else 'check',board,not old)
    if old:return
    save('compare',np.hstack([np.vstack(tiles[0,d]) for d in range(0,16,2)]),True)
    fleet({d:tiles[0,d][2] for d in TEST},'fleet')
    goal=bitmap(A+'gameview.png')
    if os.path.exists(K.R+'art/prototype/out/queue/dirtbike-v2.jpg'):
        save('side-by-side',np.hstack([bitmap(K.R+'art/prototype/out/queue/dirtbike-v2.jpg'),board]),True)
    board=np.full((1480,2816,3),SAND,np.uint8)
    board[100:1124,:1536]=goal
    for j,d in enumerate([6,10,14,2]):
        y,x=640*(j//2),1536+640*(j%2)
        board[y:y+640,x:x+640]=zoom(tiles[0,d][2],4)
        board[1290:1450,760+j*320:1080+j*320]=np.hstack(tiles[0,d][1:])
    save('wasteland',board,True)


def preview(step,im):
    rgb=im[:,:,2::-1].astype(float)
    opaque=im[:,:,3]>242
    mask=(im[:,:,4]>128)&opaque
    print('blue',rgb[mask].mean(0) if mask.any() else '-',mask.sum()/opaque.sum())
    lum=rgb[opaque&(rgb.max(2)>25)]@np.array([.299,.587,.114])/255
    print('tone',lum.mean(),'white',np.mean(lum>.75))
    out=[]
    for (i,d),key,x,y,p in frames():
        if i or d not in TEST: continue
        j=TEST.index(d)
        pic=im[80:240,288*j+40:288*j+200,:4]
        raw=tile(p,x,y)
        hd=tile(pic,0,0)
        composite=(raw*.5+hd*.5)
        out.append((j,np.vstack([raw,composite,hd]) if step=='block' else hd))
    if step=='preview':fleet({TEST[j]:a for j,a in out},'army')
    board=np.hstack([a for j,a in sorted(out)[:5]])
    save('outline' if step=='block' else 'test',zoom(board,2),step=='block')
    if step!='block':
        save('small',np.vstack([np.hstack([tile(im[r*256+80:r*256+240,288*j+40:288*j+200,:4],0,0) for j in range(8)]) for r in (0,1)]))

POSES=('ride','aim','fire')

def draw(step):
    # Render one pose per sheet to bound the time and memory of each Cycles job.
    if step in ('render','finish'):
        for pose in POSES:draw(pose)
        if step=='finish':pack()
        return
    sc=reset()
    full=step in POSES
    dirs=range(16) if full else TEST
    poses=[POSES.index(step)] if full else range(2 if step=='preview' else 1)
    for row,pose in enumerate(poses):
        place(lambda:build(pose,step=='block'),[(math.pi-d*math.pi/8,ground(j*72+30,row*64+46)) for j,d in enumerate(dirs)])
    mesh_object('ground',[(-20,-60,0),(150,-60,0),(150,20,0),(-20,20,0)],[(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,len(dirs)*72,len(poses)*64,4)
    render(sc,'dirtbike_'+step+'.png',14 if full else 5,True)
    if not full:preview(step,load(O+step+'.png',vivid=1.07,contrast=1.1))

def pack():
    im=np.vstack([load(O+pose+'.png',vivid=1.07,contrast=1.1) for pose in POSES])
    pack=Pack()
    for t,f,r in ROWS:
        for d in range(16):
            pack.add('dirtbike',7,t+4*d,d,f,im,d,r,CELL,ANCHOR)
    assert set(pack.found)=={k for _,k,*_ in frames()}
    pack.save('dirtbike')

def grey_model():
    m=R.Mesh()
    T,B,E=m.tube,m.block,m.oval
    grey=(.26,)*3
    for y,r,w in [(7.7,4.55,3.1),(-7.95,3.05,1)]:
        T((-w,y,r),(w,y,r),r,grey)
    E((0,7.4,6.4),(3.6,5.25,3.65),grey)
    B((0,0,5),(2.7,5,3.9),grey)
    E((0,-3,9),(2.55,3,1.7),grey)
    for s in (-1,1):
        T((1.3*s,-8,3),(1.3*s,-5,12),.58,grey)
        T((0,-5,12),(5.7*s,-5,12),.5,grey)
        T((s*2,1,9),(s*4,-2,8),1.6,grey)
        T((s*4,-2,8),(s*4,.3,3.5),1.3,grey)
        E((s*4,-.6,3.5),(1.4,2,1.3),grey)
        T((s*2.8,.3,14.5),(s*5,-2,12),1.12,grey)
        T((s*5,-2,12),(s*5.5,-5,13),1,grey)
    T((0,1.6,8),(0,.7,15.6),(3.5,2.3),grey)
    E((0,.55,17),(2,2.1,2.2),grey)
    m.show('block',Matrix.Scale(PX,4))

BLUE=(.043,.109,.407)
LIGHT=(.065,.159,.462)
NAVY=(.024,.057,.196)
DARK=(.023,.022,.024)
RUBBER=(.018,.016,.016)
DUST=(.064,.049,.037)
IRON=(.097,.092,.09)
STEEL=(.222,.213,.201)
RUST=(.225,.077,.029)
ORANGE=(.209,.053,.012)
SCUFF=(.245,.203,.164)
TAN=(.236,.158,.087)
SKIN=(.298,.149,.072)
X,Y,Z=np.eye(3)

def wheel(m,y,r,w,rear):
    # Rounded tyre cross-section with an open centre, tread blocks and a recessed rim.
    n=40
    a=np.arange(n)*math.tau/n
    axis=np.outer(np.cos(a),Y)+np.outer(np.sin(a),Z)
    c=Y*y+Z*r
    v=[]; col=[]
    for u,h,paint in [(-1,.58,IRON),(-1,.71,DARK),(-.94,.88,RUBBER),(-.73,.966,DARK),
                      (0,.982,RUBBER),(.73,.966,DARK),(.94,.88,RUBBER),(1,.71,DARK),
                      (1,.58,IRON),(.84,.54,STEEL),(-.84,.54,STEEL),(-1,.58,IRON)]:
        v.extend(c+u*w*X+r*h*axis)
        col.extend(np.array(paint)*(1+.27*np.sin(5*a+u))[:,None])
    m.add(v,R.grid_faces(12,n,False),col)
    for i in range(0,n,2):
        p=c+axis[i]*r*.94
        m.tube(p-w*.73*X,p+w*.73*X,.06*r,DUST if i%6==0 else DARK,power=.48)
        if i%4==0:m.tube(c,c+axis[i]*r*.58,.115,STEEL)
        if not rear:
            for side in (-1,1):
                for k in (i,i+1):
                    u=c+X*w*side*.99
                    m.tube(u+axis[k]*r*.645,u+axis[(k+1)%n]*r*.645,.205,(.317,.30,.257) if k%13>2 else IRON)
    m.tube(c-X*(w+.45),c+X*(w+.45),r*.21,IRON)
    for s in [-1,1]:
        if rear:m.tube(c,c+X*s*w*.87,r*.57,DARK)
        m.oval(c+X*s*(w+.4),(.23,.46,.46),STEEL)

def plate_map():
    # Top view. The rear fender extends from x=810 to the roll at x=1000.
    im=bpy.data.images.load(A+'sheet.png',check_existing=True)
    w,h=im.size
    rgba=np.empty(w*h*4,np.float32)
    im.pixels.foreach_get(rgba)
    return rgba.reshape(h,w,4)[::-1,:,:3]

def guard(m):
    # Two overlapping curved skins. Torn tips and chipped paint use local coordinates.
    rng=np.random.default_rng(7)
    sheet=plate_map()
    for layer in (0,1):
        v=[];c=[]
        n=39
        for j in range(21):
            u=(j-10)/10
            end=(1.48 if not layer else 1.06)+rng.uniform(-.18,.18)
            if layer and 10<=j<=13:end-=.22*(14-j)/4
            for i in range(n):
                a=-1.04+(end+1.04)*i/(n-1)
                r=5.09+.26*layer-.49*u*u+.07*math.sin(13*a+3*u)
                p=(u*(3.57+.09*layer),7.55+r*math.sin(a),4.55+r*math.cos(a))
                v.append(p)
                paint=(.038,.04,.044) if layer else (.079,.078,.074)
                # Scraped corners and streaks below the rivets on the second skin.
                edge=abs(u)+.064*math.sin(15*a+u)
                if edge>.88 or i>=n-2 or (a>.68 and -.65<u<-.22 and i>n-6):
                    paint=(.121,.118,.111)
                # Crumpled lap joint across the crown and a gouge below its left fastener.
                seam=a-.42-.105*u-.034*math.sin(u*11)
                if layer and seam>0:
                    v[-1]=p=(p[0],p[1]+.15*math.sin(a),p[2]+.22*math.cos(a))
                    if abs(u)<.84:paint=(.078,.077,.076)
                if layer and abs(u)<.86:
                    if -.09<seam<0:paint=RUBBER
                    elif 0<seam<.08+.064*math.sin(10*u):paint=SCUFF
                    if (u+.49+.13*seam)**2+.27*(seam-.24)**2<.017+.006*math.cos(33*a):
                        paint=RUST if seam>.2 else STEEL
                    if j in (5,15) and 0<seam<.05:m.oval(p,(.33,)*3,STEEL)
                if layer and (.75<edge<.96 and any(lo<a<hi for lo,hi in
                        [(-.68,-.21),(-.13,.14),(.22,.34),(.39,.5)])):
                    paint=ORANGE
                if i>n-5 and (abs(u+.42)<.09 or abs(u-.63)<.11):
                    paint=RUST
                if layer and ((i==n-3 and j%4==2) or (j in (1,19) and i%7==1)):
                    m.oval(p,(.225,)*3,STEEL)
                sample=sheet[225+int(89*u),918-int(94*math.sin(a))]
                grain=np.clip((sample.mean()/.34)**1.65,.45,1.72)
                if paint in (ORANGE,STEEL,SCUFF,RUST):grain=min(grain,.85)
                c.append(np.array(paint)*grain)
        faces=[(i,i+1,i+n+1,i+n) for i in range(n*20) if i%n<n-1]
        m.add(v,faces,c)
        for s in (0,n*20):
            for i in range(s,s+n-1):
                m.tube(v[i],v[i+1],.12,IRON if i%6 else RUST)

def chassis(m):
    T,E,B=m.tube,m.oval,m.block
    wheel(m,7.7,4.55,3.07,True)
    wheel(m,-7.95,3.05,.88,False)
    guard(m)
    B((0,0,4.1),(2.74,3.04,2.8),BLUE)
    E((0,.88,8),(2.74,2.48,1.28),DARK)
    # Dented tank. Split the shell at the welded spine and expose steel at the knees.
    v=[]; colors=[]
    for t in np.linspace(-1.56,1.56,41):
        for q in np.arange(64)*math.tau/64:
            x=math.cos(t)*math.sin(q)
            y=math.cos(t)*math.cos(q)
            h=math.sin(t)
            dent=(x+.67)**2+(y+.42)**2+(h-.61)**2
            v.append((2.99*x,-3.21+2.81*y,8.66+2.07*h-.41*math.exp(-dent*17)))
            c=BLUE if x<0 else (.07,.149,.398)
            if abs(x)<.074:c=DARK
            if y<-.72:c=NAVY if y>-.79 else LIGHT
            lip=.05*math.sin(16*q+8*t)+.035*math.sin(29*t)
            if dent<.094+lip or (x>.55 and y<-.24 and .17<h<.53+lip):
                c=STEEL if dent<.043 or h<.35 else (.156,.093,.058)
            if h>.975:c=IRON if h>.989 else RUST
            colors.append(c)
    m.add(v,R.grid_faces(41,64),colors)
    T((0,-3.5,10.35),(0,-3.5,10.75),.51,IRON)
    for x,y,z in [(-1.68,-4.82,9.85),(-2.04,-4.22,9.92),(1.83,-4.53,9.93)]:
        E((x,y,z),(.38,.28,.18),IRON)
    B((2.73,-3.45,9),(.21,.85,.63),IRON)
    for u in [-1,1]:
        for k in [-1,1]:E((2.94,-3.45+u*.6,9+k*.43),(.12,)*3,RUST)
    for s in (-1,1):
        T((s*3.78,7.7,4.55),(s*3.07,0,2.7),.32,IRON)
        T((s*2.2,-3,1.7),(s*1.4,-5.4,10),.37,IRON)
        T((s*2.2,-2,1.9),(s*3.75,4.8,6.7),.48,DARK)
        T((0,-1.6,2.2),(s*6.4,-1.6,2.2),.39,STEEL)
        T((s*5,-1.6,2.2),(s*6.2,-1.6,2.2),.46,DARK)
        for k in range(4):
            T((s*2.16,-.4,5+k*.68),(s*2.16,-4,5+k*.68),.39,BLUE if k%2 else IRON)
        T((s*2,-1.9,4.25),(s*3,-1.9,4.25),1.83,BLUE)
        # Scored engine cover and a dark oil run behind the peg.
        ring=np.arange(48)*math.tau/48
        rim=np.outer(np.cos(ring),Y)+np.outer(np.sin(ring),Z)
        pts=[]; tint=[]
        for j,rad in enumerate((.04,.67,1.1,1.38,1.58,1.78)):
            pts.extend(X*s*(3.21-.006*j*j)-1.9*Y+4.25*Z+rad*rim)
            for q in ring:
                c=(LIGHT,LIGHT,BLUE,BLUE,NAVY,BLUE)[j]
                if j>=3 and 1.5<q<2.85+.23*math.cos(14*q):
                    c=SCUFF if j==4 or q<2.29 else IRON
                if j>=2 and 4.93+.12*j<q<6.1:c=DARK
                tint.append(c)
        m.add(pts,R.grid_faces(6,48,False),tint)
        E((s*3.21,-1.9,4.25),(.14,.44,.44),IRON)
        for k in range(3):
            E((s*3.03,-2.56+k*.4,3.46+.26*k),(.22,.45,.39),DARK)
        T((s*3,-2.2,3.6),(s*3.6,-1.2,1.48),.38,IRON)
        a=np.array([s*3.6,-1.3,1.48])
        T(a,a+6*Y,.61,IRON,[(0,.8),(.1,1),(.99,1),(1,.7),(.64,.7)])
        for y in (.6,4.4):T(a+y*Y,a+(y+.42)*Y,.69,STEEL)
        a=np.array([s*1.78,-7.95,3.05])
        b=np.array([s*1.78,-4.86,12])
        T(a,b,.54,STEEL)
        T(a,a+.18*(b-a),.62,IRON)
        T(a+.12*(b-a),a+.18*(b-a),.66,STEEL)
        for k in range(8):
            t=.22+.065*k
            T(a+t*(b-a),a+(t+.065)*(b-a),.59,RUST if k==4 else (.36,.274,.18) if k%3 else IRON)
        T(a+.72*(b-a),a+.81*(b-a),.61,DARK)
        T(a+.81*(b-a),a+.92*(b-a),.59,STEEL)
        T(b,(s*3,-5.2,13),.35,IRON)
        T((s*3,-5.2,13),(s*6.16,-5,12),.38,STEEL)
        T((s*4.4,-5.1,12.53),(s*6.16,-5,12),.51,DARK)
    T((0,-5,10.1),(0,-6.94,10.1),1.12,IRON)
    E((0,-6.91,10.1),(.91,.21,.91),(.47,.35,.19))
    for k in (-.52,0,.52):
        T((k,-7.16,9.31),(k,-7.16,10.89),.096,DARK)
        T((-.8,-7.16,10.1+k),(.8,-7.16,10.1+k),.086,DARK)

def rider(m,row):
    T,E,B=m.tube,m.oval,m.block
    aim=row!=0
    lift=1.38 if aim else 0
    # Sitting low between the two wheels, one boot braced when shooting.
    for s in (-1,1):
        hip=(2.73*s,1.4,9.97)
        knee=(4.48*s,-2.14,8.1)
        foot=(-6.35,3.22,1.15) if aim and s<0 else (4.86*s,.21,3.82)
        T(hip,knee,1.27,(.028,.028,.032),tex='thigh')
        T(knee,foot,1.29,(.032,.031,.034),tex='calf')
        if s>0:
            E((4.74,-3.01,8.05),(1.45,.83,1.44),DARK)
            for z in (7.51,8.21,8.91):B((4.74,-3.79,z),(.81,.16,.17),DUST)
        a=np.array(foot)
        T(a,a+.34*(np.array(knee)-a),1.31,R.BOOT,tex='calf')
        E(a-.76*Y,(1.21,2.03,1.08),R.BOOT)
        B(a-.76*Y-.79*Z,(1.19,1.94,.28),DARK)
        E(a-2.12*Y-.19*Z,(.97,.74,.55),DUST)
        T(a+.24*(np.array(knee)-a),a+.3*(np.array(knee)-a),1.37,DUST)
    # Roll, straps and water bottle.
    a=np.array([.15,4.33,9.74])
    T(a,a+3.84*X,1.14,TAN,tex='roll')
    for x in (.62,2.85):T(a+x*X,a+(x+.39)*X,1.26,R.BOOT)
    E((3.78,3.33,9.44),(.77,.93,1.16),STEEL)
    T((3.78,3.33,10.36),(3.78,3.33,10.91),.43,R.BOOT)
    T((3.78,3.33,9.3),(3.78,3.33,9.67),.94,TAN)
    z=15.82+lift
    T((0,1.65,8.75),(0,.65,z),(3.49,2.28),BLUE,
      [(0,.92),(.25,.85),(.48,1),(.82,1.06),(.94,.96),(1,.71)],'coat')
    T((0,1.6,9.39),(0,1.51,10.49),(3.58,2.64),DARK)
    for s in (-1,1):
        B((s*2.7,.14,9.95),(.78,.77,.8),TAN)
        B((s*2.7,-.56,10.21),(.83,.24,.41),R.HIDE)
        B((s*1.59,-1.07,z-2.34),(1,.38,1.08),BLUE)
        B((s*1.59,-1.44,z-1.76),(1,.19,.41),LIGHT)
        T((s*.7,-1.5,z-1.7),(s*2,-.34,z+.04),.41,LIGHT)
        E((s*2.42,.78,z-.68),(1.36,1.88,1.27),BLUE)
        for j in range(4):
            a=np.array([s*(3.12+.16*math.sin(j)),1.64-.62*j,z-.01])
            T(a,a+.34*s*X-.84*Z,.24,LIGHT if j%2 else NAVY)
        for j in range(3):
            T((s*(1.45+j*.44),3,z-2.9),(s*(1.5+j*.44),3.22,z-4.3+j*.38),.36,NAVY if j==0 else LIGHT)
    T((2.49,-.7,z+.31),(.3,-2.07,z-2.74),.37,R.BOOT)
    T((.3,-2.07,z-2.74),(-2.38,-.74,10),.37,R.BOOT)
    for side in (-1,1):
        T((side*1.01,2.76,z-.2),(side*1.61,3.07,z-3.61),.16,NAVY)
        T((side*2.5,1.93,z+.16),(side*2.62,-.54,z+.41),.17,LIGHT)
        for i in (0,1):
            E((side*2.7,.09+i*.57,z+.54),(.22,.31,.11),TAN)
    B((-1.17,3.14,z-2.6),(1.03,.22,1.16),NAVY)
    # Frayed edging, exposed liner, and a repaired shoulder strap.
    for side in (-1,1):
        T((side*1.4,-1.13,z+.02),(side*2.45,-.42,z+.53),.28,NAVY)
        T((side*2.45,-.42,z+.53),(side*2.55,1.59,z+.49),.32,LIGHT)
        for j in range(3):
            a=np.array((side*(2.78+.17*j),1.48-.65*j,z+.48-.14*j))
            T(a,a+side*.55*X-.73*Z,.21,(TAN,NAVY,SCUFF)[j])
    T((2.48,-.85,z+.24),(2.04,2.47,z+.19),.38,R.HIDE)
    T((2.04,2.47,z+.19),(-.2,3.38,z-3.75),.38,R.HIDE)
    # A torn, sun-bleached denim patch sewn across the left shoulder blade.
    patch=[(-2.9,2.13,z-.92),(-1.32,2.96,z-.53),(-.87,3.21,z-1.47),
           (-1.39,3.15,z-1.35),(-1.46,3.21,z-1.94),(-2.69,2.68,z-2.29)]
    m.add(patch,[(0,1,3),(1,2,3),(0,3,5),(3,4,5)],[LIGHT,NAVY,TAN,LIGHT,LIGHT,NAVY])
    T(patch[0],patch[1],.125,TAN)
    T(patch[4],patch[5],.15,NAVY)
    # Lift the kerchief off the brow. Tip the chin up to expose it from above.
    head,scarf=R.Mesh(),R.Mesh()
    R.BLUE=BLUE
    R.head(head,scarf)
    T((0,.65,z-.62),(0,-.49,z+1.73),1.22,(.4,.19,.089))
    for i in (0,1,3,5,7):
        head.c[i]=np.broadcast_to((.47,.232,.112),head.v[i].shape)
    world=Matrix.Scale(PX,4) @ Matrix.Translation((0,-.25,z+.83)) @ Matrix.Rotation(-.36,4,'X') @ Matrix.Scale(13.1,4)
    head.show('face',world)
    cap=R.Mesh()
    cap.tube((0,-.028,.147),(0,-.028,.17),(.117,.135),(.014,.024,.068))
    cap.tube((0,-.028,.167),(0,-.028,.275),(.114,.136),BLUE,
             [(0,1),(.19,.98),(.6,.82),(.88,.51),(1,.11)],'head')
    cap.oval((0,.117,.18),(.048,.055,.042),LIGHT)
    for s in (-1,1):
        tip=(s*.17,.326,.144+.036*s)
        mid=(s*.064,.215,.216)
        cap.tube((0,.113,.18),mid,(.037,.02),NAVY)
        cap.tube(mid,tip,(.039,.021),LIGHT,[(0,1),(.7,.88),(1,.24)])
    cap.show('kerchief',world)
    gun=R.Mesh()
    R.rifle(gun)
    if aim:
        recoil=.85 if row==2 else 0
        yaw=.33 if row==1 else .29
        grip=np.array([3.6+.4*recoil,-2.21+recoil,z-1.74])
        rot=Matrix.Rotation(math.pi-yaw,4,'Z') @ Matrix.Rotation(.085 if row==2 else 0,4,'X')
        forward=-math.cos(yaw)*Y-math.sin(yaw)*X
        hands=[grip+3.75*forward-.46*Z,grip-.43*Z]
        if row==2:
            p=grip+7.78*forward+1.64*Z
            for i in range(7):
                a=i*math.tau/7
                T(p,p-(2.4+i%2)*Y+1.38*(X*math.cos(a)+Z*math.sin(a)),.62,(2,.62,.036),[(0,.65),(.32,1),(1,.04)])
            E(p-1.4*Y,(.89,1.6,.87),(4,2.6,.8))
    else:
        grip=(-.4,4.3,12.49)
        rot=Matrix.Rotation(.74,4,'Y') @ Matrix.Rotation(math.pi/2,4,'X') @ Matrix.Rotation(-1.4,4,'Y')
        hands=[(s*5.33,-5,12.29) for s in (-1,1)]
    gun.show('rifle',Matrix.Scale(PX,4) @ Matrix.Translation(grip) @ rot @ Matrix.Diagonal((19,10.6,16,1)))
    for s,hand in zip((-1,1),hands):
        a=np.array([3.14*s,.56,z-1.04])
        b=np.array([4.97*s,-1.91,12.33]) if not aim else np.array([4.52*s,-1.23 if s<0 else 1.05,z-4.29])
        h=np.array(hand)
        E(a,(1.27,1.29,1.25),SKIN)
        T(a,b,1.24,SKIN,[(0,.85),(.31,1),(.62,.98),(1,.76)],'skin')
        E(b,(.97,)*3,SKIN)
        T(b,h,1.04,SKIN,[(0,.91),(.3,1),(1,.67)],'skin')
        if s>0:
            for j in range(4):
                t=.2+j*.12
                T(b+t*(h-b),b+(t+.14)*(h-b),1.12-j*.05,TAN if j==2 else R.ROPE)
        E(h,(.95,1.04,.91),R.BOOT)
        T(h-.22*(h-b),h-.13*(h-b),.95,DARK)

def build(row,block):
    if block:return grey_model()
    m=R.Mesh()
    chassis(m)
    rider(m,row)
    m.show('chopper',Matrix.Scale(PX,4))

if __name__=='__main__':
    step=sys.argv[-1]
    if step=='check':check()
    elif step=='pack':pack()
    else:draw(step)
