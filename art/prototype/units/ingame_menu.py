"""Build and audit the in-level menu pack with the main menu renderer."""
import sys, os, struct, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import menu as m
from menu import K, resize, write_image, read_image

D = K.R + 'art/design/ingame_menu/'
OUT = K.R + 'art/prototype/out/ingame_menu_'
HD = K.R + 'bin/HD/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
u = L.u

def unpack(name):
    data = open(HD + name + '.hds','rb').read()
    version, scale, count, team = struct.unpack_from('<4I', data, 4)
    assert data[:4] == b'KHDS' and (version,scale,team)==(1,4,0)
    result = {}
    for i in range(count):
        *key,x,y,w,h,pos = struct.unpack_from('<4I4iI',data,20+i*36)
        assert pos+5*w*h <= len(data)
        px = np.frombuffer(data,np.uint8,4*w*h,pos).reshape(h,w,4)
        result[tuple(key)] = x,y,px[:,:,[2,1,0,3]]
    return result

main = unpack('menu')
frames = {}
for group, stop in [(30,708),(15,96)]:
    table = L.tab('MOBD')[group]
    for j in range(4,stop-4,4):
        if table+j not in L.ptr: continue
        f = u(table+j)
        ox,oy = struct.unpack_from('<ii',L.d,f)
        img = u(f+12)
        w,h,v = K.raw_hash(L,img)
        key = v,w,h,u(img+4)&1
        index = j-4 if group==30 else 1000+j-4
        frames[index] = f,key,-ox,-oy

pal = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.float32)
def original(i):
    w,h,b = L.sprite(u(frames[i][0]+12))[:3]
    a = np.frombuffer(b,np.uint8).reshape(h,w)
    return np.dstack([pal[a],(a!=0)*255])

def atlas():
    sheet = np.full((1400,960,3),42.,np.float32)
    x=y=r=0
    for i in frames:
        a=original(i)
        h,w=a.shape[:2]
        if x+w>960: x=0;y+=r+8;r=0
        sheet[y:y+h,x:x+w]=np.where(a[:,:,3:]!=0,a[:,:,:3],42)
        x+=w+10;r=max(h,r)
    return sheet[:y+r]

# Indices below 1000 are MOBD 30 byte offsets. Add 1000 for MOBD 15.
names = {864:'选项',888:'读取存档',900:'保存游戏',852:'任务简报',840:'返回游戏',
         876:'重新开始',828:'返回主菜单',756:'完成',780:'是',768:'否',
         744:'▲',732:'▼',792:'保存',804:'读取',816:'取消'}
uses = {0:'Pause and subdialogs',12:'Briefing',24:'Save/load list and input',
        36:'Options track',48:'Options thumb',60:'Hidden menu',72:'Sidebar only (excluded)',
        696:'Save/load row hit area',1000:'Outcome left',1012:'Outcome right',
        1060:'Complete',1072:'Failed',1084:'Winner (no call in Mission.cpp)'}
buttons = {}
for table,name in names.items():
    size = 0 if table>=828 else 2 if table in (732,744) else 1
    ids = [(u(L.tab('MOBD')[30]+table+4*s)-L.tab('MOBD')[30]) for s in range(3)]
    buttons[table] = size,ids
    for i,state in zip(ids,['normal','pressed','hover']):
        where = ('pause' if not size else 'options/briefing' if table==756 else
                 'restart/quit' if table in (780,768) else 'save/load')
        uses[i] = f'{where} {name} {state} table {table}'
    for b,state in [(720,'raised'),(708,'pressed')]:
        idx=u(L.tab('MOBD')[30]+b+4*size)-L.tab('MOBD')[30]
        uses[idx]=f'{["pause","dialog","arrows"][size]} plate {state} table {b}'
for n in range(7): uses[1024+n*4]=f'Outcome MISSION reveal {n+1}/7'

def inventory():
    with open(D+'frames.tsv','w') as file:
        print('MOBD\toffset\tframe_address\twidth\theight\torigin_x\torigin_y\thash\tuse',file=file)
        for i,(f,(v,w,h,_),x,y) in frames.items():
            print(15 if i>=1000 else 30,i%1000,f,w,h,-x,-y,hex(v),uses[i],sep='\t',file=file)

def key_green(a):
    rgb=a.copy()
    maximum=np.maximum(rgb[:,:,0],rgb[:,:,2])
    alpha=np.clip(1-(rgb[:,:,1]-maximum-5)/165,0,1)
    rgb[:,:,1]=np.minimum(maximum,rgb[:,:,1])
    y,x=np.nonzero(alpha>.5)
    return np.dstack([rgb*alpha[:,:,None],255*alpha])[y.min():y.max()+1,x.min():x.max()+1]

def scaled(src,h,w):
    a=np.clip(resize(src,h,w),0,255)
    a[:,:,:3]=np.minimum(a[:,:,:3],a[:,:,3:])
    return a

def weight(mask,radius):
    # Strengthen fine strokes at 640x480.
    for axis in (0,1):
        mask=np.maximum.reduce([np.roll(mask,d,axis) for d in range(-radius,radius+1)])
    return mask

def build():
    p=m.Pack()
    p.level=L
    def put(i,a,dx=0,dy=0):
        f,key,x,y=frames[i]
        if key in p.sprites: return
        assert key not in main
        p.shared.add(key)
        p.add(f,a,x*4+dx,y*4+dy)

    sheet=read_image(D+'steel.png')
    panels=read_image(D+'panels.png')
    base=key_green(sheet[:660])
    base[50:-56,400:1050,:3]*=.68
    put(0,scaled(base,812,1792))
    rect=key_green(panels[:800])
    rect[21:-21,22:-22,:3]*=.48
    put(12,scaled(rect,964,1752))
    # Two recessed fields with a continuous metal divider.
    field=scaled(rect,512,808)
    field[355:379]=scaled(rect[:19],24,808)
    put(24,field)
    put(60,np.zeros((1,1,4)))
    outcome=scaled(key_green(panels[800:]),704,1524)
    put(1000,outcome[:,:756])
    put(1012,outcome[:,756:])

    # Keep the bevel and slope at each end when shortening a plate.
    red,hot=[key_green(a) for a in (sheet[660:847],sheet[847:])]
    def plate(src,h,w):
        cap=min(w//2-1,round(h*.85))
        return np.concatenate([scaled(src[:,:110],h,cap),scaled(src[:,110:-110],h,w-2*cap),
                               scaled(src[:,-110:],h,cap)],axis=1)
    track=plate(red,120,652)*[.43,.43,.43,1]
    track[49:72,66:592,:3]=[15,10,8]
    track[72:76,66:592,:3]=[176,119,68]
    for x in range(80,593,32):
        track[30 if x%128==80 else 37:46,x-2:x+2,:3]=[240,198,128]
    put(36,track)
    knob=plate(hot,100,128)
    for x in (54,64,74):
        for y in range(25,76):
            k=x+(50-y)//3
            knob[y,k-2:k+2,:3]=[97,39,9]
            knob[y,k+2:k+4,:3]=[255,238,167]
    put(48,knob)

    for size,idx in enumerate([108,96,84]):
        _,(_,w,h,_),x,y=frames[idx]
        # Adjacent buttons are 24 or 50 px apart. Keep the original
        # footprint with the lower extrusion in shadow.
        face=88 if not size else 108
        normal=plate(red,face,w*4)
        bright=plate(hot,face,w*4)
        def extrude(a,height):
            result=np.zeros((height,w*4,4),np.float32)
            for offset in range(height-face,-1,-1):
                layer=result[offset:offset+face]
                layer[:]=a*[.26,.23,.21,1]+layer*(1-a[:,:,3:]/255)
            result[:face]=a+result[:face]*(1-a[:,:,3:]/255)
            return result
        put(idx,extrude(normal,h*4))
        put(idx+36,extrude(normal*[.16,.16,.16,1],(h-2)*4))
        group=[t for t in names if buttons[t][0]==size]
        masks=m.labels([names[t] for t in group],w*4,face,[60,57,44][size])
        for t,mask in zip(group,masks):
            assert not (mask[:,[0,-1]].any() or mask[[0,-1]].any())
            ids=buttons[t][1]
            for state in (0,2,1):
                i=ids[state]
                _,_,ox,oy=frames[i]
                # Pressed uses the same bitmap as hover or idle, shifted by
                # the game. Translucent enamel lets the dark base show through.
                a=bright*.56 if state==2 else np.zeros_like(normal)
                colours=(m.WHITE,m.YELLOW) if state==2 else (m.LIGHT,m.DARK)
                put(i,m.engraved(a,weight(mask,1),*colours),(x-ox)*4,(y-oy)*4)

    def title(i,label,w,h,size,cx,cy,light=m.LIGHT,dark=m.DARK,cut=None):
        mask=m.labels([label],w,h,size)[0]
        mask=weight(mask,3 if size>100 else 1)
        a=m.engraved(np.zeros((h,w,4),np.float32),mask,light,dark,2)
        if cut is not None and cut<7:
            cols=np.flatnonzero(mask.any(0))
            a[:,round(cols[0]+(cols[-1]+1-cols[0])*cut/7):]=0
        x,y=frames[i][2:]
        put(i,a,4*(cx-x)-w//2,4*(cy-y)-h//2)
    for n,cut in enumerate(range(1,8)):
        title(1024+4*n,'任务',640,186,150,4,-26,cut=cut)
    title(1060,'完成',660,200,164,-24,21,m.WHITE,(255,185,62))
    title(1072,'失败',660,200,164,-4,21,(255,231,198),(237,113,77))
    title(1084,'胜利',384,64,56,-150,-154)
    assert set(p.sprites)=={f[1] for i,f in frames.items() if i!=72}
    # the game writes these texts letter by letter, see render_menu_text() in GameMenu.cpp:
    # name of the picture, lines as (text, middle x, middle y) from the start of the text
    for name,lines in [('#volume',[('音效音量',71,22),('音乐音量',71,86)]),
                       ('#restart',[('确定要重新开始吗？',75,41)]),('#quit',[('确定要退出吗？',75,41)])]:
        w,h=880,440
        a=np.zeros((h,w,4),np.float32)
        for text,cx,cy in lines:
            line=m.engraved(np.zeros((80,w,4),np.float32),m.labels([text],w,80,64)[0],m.LIGHT,m.DARK)
            a[cy*4-40:cy*4+40]=line
        p.put(m.text_key(name),a,71*4-w//2 if name=='#volume' else 75*4-w//2,0)
    p.save(HD+'ingame_menu.hds')

def composite(canvas,px,x,y):
    layer=canvas[y:y+len(px),x:x+px.shape[1]]
    assert layer.shape[:2]==px.shape[:2],(layer.shape,px.shape,x,y)
    layer[:]=px[:,:,:3]+layer*(1-px[:,:,3:]/255.)

def render(scene,pack=None,state=2):
    s=4 if pack else 1
    canvas=np.full((480*s,640*s,3),39,np.float32)
    canvas[:]*=[.84,.92,.85]
    palette=pal
    if scene=='main' and not pack:
        level=K.L(K.R+'bin/LEVELS/640/SUPER.LVL')
        layers,colours=K.mapitem(level)
        palette=np.array(colours)
        for k in range(300):
            tile=level.u(layers[0]+20+4*k)
            if tile:
                ty,tx=divmod(k,20)
                indices=np.frombuffer(level.d,np.uint8,1024,tile+4).reshape(32,32)
                canvas[32*ty:32*ty+32,32*tx:32*tx+32]=palette[indices]
    def draw(i,x=320,y=64):
        _,key,dx,dy=frames[i]
        xx,yy,a=pack[key] if pack else (0,0,original(i))
        if scene=='main' and not pack:
            indices=np.frombuffer(L.sprite(u(frames[i][0]+12))[2],np.uint8).reshape(a.shape[:2])
            a[:,:,:3]=palette[indices]
        composite(canvas,a,(x+dx)*s+xx,(y+dy)*s+yy)
    def extra(l,f,x,y):
        image=l.u(f+12)
        w,h,v=K.raw_hash(l,image)
        key=v,w,h,l.u(image+4)&1
        ox,oy=struct.unpack_from('<ii',l.d,f)
        if pack and key in main: dx,dy,a=main[key]
        else:
            indices=np.frombuffer(l.sprite(image)[2],np.uint8).reshape(h,w)
            a=np.dstack([palette[indices],(indices!=0)*255])
            a=a.repeat(s,0).repeat(s,1)
            dx=dy=0
        composite(canvas,a,(x-ox)*s+dx,(y-oy)*s+dy)
    def line(string,x,y):
        for c in string:
            f=u(L.tab('MOBD')[80]+4*(ord(c)+1))
            extra(L,f,x,y)
            x+= (u(u(f+24)+4)>>8 if f+24 in L.ptr else 14)
    def slots(dy):
        extra(L,u(L.tab('MOBD')[80]+1068),232,126+dy)
        for n,name in enumerate(['Outpost','Convoy','Raid','','']):
            line(f'  {n}: {name}',230,96+dy+n*16)
    def button(t,x,y,selected=False):
        size,ids=buttons[t]
        mode=state if selected else 0
        draw([108,96,84][size]+36*(mode==1),320+x,64+y)
        draw(ids[mode],320+x,64+y)
    if scene=='main':
        l=m.Pack().level
        t=l.tab('MOBD')[45]
        if pack: canvas[:]=m.background()
        extra(l,l.u(t+1396),316,220)
        slots(160)
        for j,bx,by,left,w,name in m.DIALOG_BUTTONS:
            mode=state if j==1764 else 0
            draw((84 if left==19 else 96)+36*(mode==1),216+bx,270+by)
            extra(l,l.u(l.u(t+j+mode*4)+4),216+bx,270+by)
        return canvas[208*s:450*s,85*s:565*s]
    if scene in ('win','loss'):
        for i in [1000,1012,1048]: draw(i,320,240)
        if scene=='win': draw(1060,340,240)
        else: draw(1072,320,240)
        return canvas[126*s:356*s,85*s:565*s]
    draw(12 if scene=='briefing' else 0)
    if scene in ('pause','multi'):
        tables=[864,888,900,852,840,876,828] if scene=='pause' else [864,840,828]
        for n,t in enumerate(tables): button(t,-92,(18 if len(tables)==7 else 66)+24*n,t==840)
    elif scene=='options':
        for y,value,label in [(136,96,' SFX VOLUME'),(204,48,'MUSIC VOLUME')]:
            draw(36,270,y)
            draw(48,270+value,y)
            line(label,262,y-32)
        button(756,-200,153,True)
    elif scene=='briefing':
        for n,string in enumerate(['THE NEXT GENERATION','The surface is currently owned by the',
                'mutants.   To start reclaiming the land,','we must destroy all mutants in the','surrounding area.']):
            line(string,190 if not n else 134,86+16*(n+int(n!=0)))
        button(756,-55,185,True)
    elif scene in ('save','load'):
        draw(24)
        slots(0)
        if scene=='save': line('Convoy',236,190)
        for t,x in [(744,-180),(732,-130),(792 if scene=='save' else 804,-80),(816,0)]:
            button(t,x,153,x==-80)
    else:
        for n,string in enumerate(['Are you sure','You want to',' restart?' if scene=='restart' else '   quit?']):
            line(string,270,112+n*16)
        button(780,-90,120,scene=='restart')
        button(768,0,120,scene=='quit')
    return canvas[48*s:320*s,85*s:565*s]

def jpg(name,a):
    path=OUT+name+'.png'
    write_image(path,a)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','94',path,'--out',D+name+'.jpg'],
                   check=True,stdout=subprocess.DEVNULL)

def check():
    pack=unpack('ingame_menu')
    assert not main.keys() & pack.keys()
    scenes=['pause','multi','options','save','load','briefing','restart','quit','win','loss','main']
    originals=[atlas()]
    rows=[]
    for n,scene in enumerate(scenes):
        old=render(scene)
        hd=render(scene,pack)
        if n%2==0: originals.append(np.zeros((272,960,3),np.float32)+35)
        x=n%2*480
        originals[-1][:len(old),x:x+480]=old
        rows.append(np.hstack([old.repeat(2,0).repeat(2,1),hd.reshape(len(old)*2,2,960,2,3).mean((1,3))]))
        if n in (3,7,10):
            a=np.vstack(rows)
            jpg(['check','check2','check3'][n//4],resize(a,round(len(a)*.8),1536))
            rows=[]
    write_image(D+'original.png',np.vstack(originals).repeat(2,0).repeat(2,1))
    reveal=[]
    for i in [1024+4*j for j in range(7)]+[1084]:
        x,y,a=pack[frames[i][1]]
        assert a[:,:,3].any()
        tile=np.zeros((200,440,3),np.float32)+[72,16,12]
        composite(tile,a,(440-a.shape[1])//2 if i==1084 else x+4*frames[i][2]+204,
                  64 if i==1084 else y+4*frames[i][3]+204)
        reveal.append(tile)
    jpg('reveal',np.vstack([np.hstack(reveal[j:j+2]) for j in range(0,8,2)]))
    states=[]
    for scene in ('pause','save','main'):
        for mode in (0,2,1):
            a=render(scene,pack,mode)
            y,x=(148,120) if scene=='main' else (107,140) if scene=='pause' else (158,45)
            states.append(a[y*4:(y+55)*4,x*4:(x+260)*4])
    jpg('states',np.vstack(states))
if __name__=='__main__':
    inventory()
    if '--check' not in sys.argv: build()
    check()
