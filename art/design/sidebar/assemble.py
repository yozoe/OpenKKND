from menu import *
from pathlib import Path
def save(p,x):
    if Path(p).exists(): return
    write_image(p,x)
def note(p,t):
    if Path(p).exists(): return
    with open(p,'x') as f:f.write(t+'\n')
def scale(x,h,w):
    return np.clip(resize(x,h,w),0,255)
g=np.fromfile('gear-alpha.bmp',np.uint8,offset=138).reshape(1254,1254,4).astype('f')
alpha=g[:,:,3:]/255
mask=scale(alpha,210,210)
steel=scale(g[:,:,2::-1]*alpha,210,210)
base=scale(read_image('battlefield.png'),1080,1920)
ov=np.full((780,1800,3),[26,23,22],dtype='f')
old=read_image('overview-round1.jpg')
ov[:,:50]=old[:780,:50]
for n,v in enumerate('ab'):
    pre=v+'/'
    sheet=read_image(pre+'slots-round1.png')
    menu=read_image(pre+'level_menu-round1.png')
    map1=read_image(pre+'level_map-round1.png')
    def tile(i):
        y,x=divmod(i,5)
        return sheet[y*280:y*280+280,x*280:x*280+280].copy()
    gear=tile(9)
    if n:
        gear[27:253,27:253]*=[1.75,.52,.44]
    shadow=np.zeros((280,280,1),'f')
    shadow[44:254,40:250]=mask
    gear*=1-.87*blur(shadow,5)
    gear[33:243,35:245]=gear[33:243,35:245]*(1-mask)+steel
    pressed=gear*.53
    pressed[8:25]*=.55
    pressed[:,8:25]*=.55
    oil=menu[350:395,1556:1774].copy()
    oil[7:38,15:-15]=[10,10,13]
    oil=np.concatenate([oil[:,:60],oil[:,98:]],axis=1)
    oil=scale(oil,135,540)
    drop=tile(0)
    y,x=np.indices((280,280))
    # Trace the original drop's outline.
    pts=[(33,153,154),(55,144,159),(90,127,170),(137,99,196),(165,84,212),(185,80,215),(205,84,210),(222,95,201),(238,115,186),(246,145,152)] if not n else [(39,139,142),(60,135,146),(97,120,157),(135,98,176),(163,84,195),(184,79,200),(205,85,193),(222,99,181),(235,123,158),(237,135,145)]
    yy,l,r=zip(*pts)
    m=((x>=np.interp(y,yy,l))&(x<=np.interp(y,yy,r))&(y>=yy[0])&(y<=yy[-1]))[...,None].astype('f')
    rim=blur(m,6)
    icon=drop*m+(1-m)*(rim*400+10)
    oil[21:114,33:126]=scale(icon,93,93)*scale(blur(m,8)*3,93,93).clip(0,1)+oil[21:114,33:126]*(1-scale(blur(m,8)*3,93,93).clip(0,1))
    digits=menu[21:46,1732:1802]
    oil[30:105,288:498]=scale(digits,75,210)
    tiles=[tile(1),gear,*map(tile,[4,5,6,7,8,9]),pressed,scale(menu[432:504,1776:1848],280,280),*map(tile,range(10,20))]
    atlas=np.vstack([np.hstack(tiles[i:i+5]) for i in range(0,20,5)])
    foot=np.full((165,1400,3),[19,16,15],dtype='f')
    foot[15:150,430:970]=oil
    atlas=np.vstack((atlas,foot))
    save(pre+'slots.png',atlas)
    material=['warm brown worn bronze','dark steel with crimson accents'][n]
    note(pre+'slots.txt',f'Use the finished {material} plates in slots-round1.png. Composite gear.png (prompt in ../gear.txt) with a soft cast shadow on the empty plate. Five columns of 280 px squares. Globe, gear, infantry, vehicles, buildings / towers, air strike, empty, pressed gear, gunner / rifleman, technician, pickup, tank, outpost / rifleman bright, pressed, producing, text frame, minimap frame. Below the grid, show a 4:1 thin framed dark oil counter with a small glossy drop and right-aligned 4950, leaving space for six digits.')
    top=8+n*389

    for j,name in enumerate(['level_menu','level_map']):
        a=base.copy()
        for i in range(15):
            s=tiles[min(i,7)]
            if i==(0 if j else 2):s=s*.48
            a[i*72:i*72+72,1848:]=scale(s,72,72)
        a[:45,1668:1848]=scale(oil,45,180)
        if j:
            a[72:360,1560:1848]=map1[72:360,1560:1848]
            desc='Press the globe. Reuse the 288 px framed terrain map with fog, viewport and unit dots at (1560,72) from level_map-round1.png. No flyout.'
        else:
            a[137:360,1776:1848]=menu[281:504,1776:1848]
            a[206:252,1556:1775]=menu[350:396,1556:1775]
            desc='Press infantry. Move the finished three-unit flyout from level_menu-round1.png up two slots to (1776,144), with red producer line, blue progress bar, queue 3, pointer and 步枪兵 $50 tooltip. No map.'
        save(pre+name+'.png',a)
        note(pre+name+'.txt',Path('battlefield.txt').read_text().strip()+'\n\nComposite battlefield.png at 1920x1080 with '+material+' slots from slots.png. Place fifteen 72 px squares at x=1848, starting at y=0. Globe, gear, infantry, vehicles, buildings, towers, air strike, eight empty plates. Place the 180x45 oil display flush left of the strip at (1668,0). '+desc)
        left=54+661*j
        ov[top:top+365,left:left+649]=scale(a,365,649)
    ov[top:top+382,1377:1793]=scale(atlas,382,416)
save('overview-source.png',ov)
