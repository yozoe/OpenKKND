"""Build the B sidebar and read its KHDS back for the comparison sheet.
Run with Blender's Python, -B. Only production options with artwork override the game.
"""
from pathlib import Path
import os, re, struct, subprocess, sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import menu as m
import kknd_assets as K

root = Path(K.R)
design = root / 'art/design/sidebar'
out = root / 'art/prototype/out'
os.environ['CLANG_MODULE_CACHE_PATH'] = str(out / 'sidebar_modules')
packfile = root / 'bin/HD/sidebar.hds'
level = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
base = level.tab('MOBD')[10]
palette = np.array(K.mapitem(K.L(K.R + 'bin/LEVELS/640/SURV_01.LVL'))[1], 'f')
controls = level.tab('MOBD')[30]
frames = {j: level.u(base+j) for j in range(4, 2220, 12)}
frames['30/76'] = level.u(controls+72+4)


def lookup(offset, item=0):
    pos = level.u(base + offset + item*4) + 4 - base
    assert pos in frames
    return pos


def key(pos):
    image = level.u(frames[pos]+12)
    w, h, v = K.raw_hash(level, image)
    return v, w, h, level.u(image+4) & 1


def source():
    data = (root/'src/_unsorted_data.cpp').read_text()
    options = {}
    for group in re.findall(r'BasicProductionOption (?:surv_basic|mute_default)_\w+\[\d+\]\s*=\s*\{(.*?)\};', data, re.S):
        for unit, off in re.findall(r'UNIT_STATS_(\w+),\s*(\d+)', group):
            options[int(off)] = unit
    for path in (root/'src').rglob('*.cpp'):
        for unit, off in re.findall(r'production_group_enable\([^,]+,\s*(\w+),\s*(\d+)\)', path.read_text(errors='replace')):
            options[int(off)] = unit.removeprefix('UNIT_STATS_') if unit.startswith('UNIT_STATS_') else 'parachute'
    sidebar = (root/'src/Sidebar.cpp').read_text().split('_4704A8_per_sidebar_button_mobd_lookup_table_offsets')[1]
    rows = np.array(list(map(int, re.findall(r'\d{4}', sidebar.split(';')[0])))).reshape(2,11)
    aliases = dict(tanker='oil_tanker', dirt_bike='dirtbike', bike_and_sidecar='bike_sidecar',
                   war_mastadont='war_mastodon', **{'4x4_pickup':'pickup'})
    names = {}
    for off, unit in options.items():
        name = re.sub('^(SURV|MUTE)_', '', unit).lower()
        name = aliases.get(name, name)
        if unit.startswith('MUTE_') and name in ('power_station','oil_tanker','mobile_derrick'):
            name = 'mute_' + name
        names[off] = name
    assert len(names) >= 50 and names[2488] == 'outpost'
    return names, rows


def scale(a, h, w):
    return m.resize(a, h, w).clip(0,255).astype('f')


def rgba(a):
    return np.dstack((a, np.full(a.shape[:2],255,'f')))


def crop(a):
    y,x = np.where(a[...,3] > 110)
    return a[y.min():y.max()+1,x.min():x.max()+1].copy()


def chroma(a):
    r,g,b = a.transpose(2,0,1)
    spill = (np.minimum(r,b)-g).clip(0,255)
    alpha = (1-(spill-12)/229).clip(0,1)
    c = (a - (1-alpha[...,None])*np.array([255,0,255],'f')).clip(0,255)
    c[...,0] = np.minimum(c[...,0],g+np.maximum(0,r-b)+7)
    c[...,2] = np.minimum(c[...,2],g+np.maximum(0,b-r)+7)
    return crop(np.dstack((np.minimum(c,alpha[...,None]*255),alpha*255)))


def exterior(mask):
    """Flood from the perimeter in horizontal runs, keeping neutral metal inside."""
    h,w = mask.shape
    seen = np.zeros_like(mask)
    stack = [(y,x) for y in range(h) for x in (0,w-1)] + [(y,x) for x in range(w) for y in (0,h-1)]
    while stack:
        y,x = stack.pop()
        if seen[y,x] or not mask[y,x]:
            continue
        left = x
        while left and mask[y,left-1]:
            left -= 1
        while x < w and mask[y,x]:
            x += 1
        seen[y,left:x] = True
        for j in (y-1,y+1):
            if 0 <= j < h:
                run = mask[j,left:x] & ~seen[j,left:x]
                stack.extend((j,left+i) for i in np.flatnonzero(run & ~np.r_[False,run[:-1]]))
    return seen


# Where the large view ends on the wasteland sheets, part of the width. The smaller views right of it are not used.
SPLIT = dict(rifleman=.655, flamer=.685, pickup=.683, dirtbike=.668, atv=.692, autocannon_tank=.68, anaconda_tank=.70, barrage_craft=.68,
             oil_tanker=.692, mobile_derrick=.668, atv_flamethrower=.668, mobile_outpost=.664, bomber=.663, outpost=.61, machine_shop=.67,
             power_station=.63, repair_bay=.66, research_lab=.615, guard_tower=.60, cannon_tower=.61, missile_battery=.55, drillrig=.668,
             berserker=.645, shotgunner=.645, pyromaniac=.64, rioter=.64, bazooka=.645, crazy_harry=.622, vandal=.645, mekanik=.645, chieftan=.622,
             dire_wolf=.683, bike_sidecar=.65, monster_truck=.694, giant_scorpion=.651, war_mastodon=.638, giant_beetle=.638, missile_crab=.645,
             mute_oil_tanker=.755, mute_mobile_derrick=.677, wasp=.65, clanhall=.66, blacksmith=.625, beast_enclosure=.685, menagerie=.63,
             alchemy_hall=.615, mute_power_station=.625, machinegun_nest=.57, grapeshot_tower=.60, rotary_cannon=.58)
BUILDINGS = dict.fromkeys('outpost machine_shop power_station repair_bay research_lab guard_tower cannon_tower'.split(), 'broad')   # soil round the foot
BUILDINGS['missile_battery'] = 'thin'
BUILDINGS |= dict.fromkeys('clanhall blacksmith beast_enclosure menagerie alchemy_hall mute_power_station machinegun_nest grapeshot_tower rotary_cannon'.split(), 'broad')
EVOLVED = set('berserker shotgunner pyromaniac rioter bazooka crazy_harry vandal mekanik chieftan dire_wolf bike_sidecar monster_truck '
              'giant_scorpion war_mastodon giant_beetle missile_crab mute_oil_tanker mute_mobile_derrick wasp clanhall blacksmith beast_enclosure '
              'menagerie alchemy_hall mute_power_station machinegun_nest grapeshot_tower rotary_cannon'.split())
GAPS = 'crazy_harry pyromaniac vandal mekanik giant_beetle'.split()      # ground shows between arm and body
FLAT_GAPS = 'berserker bazooka bike_sidecar giant_scorpion mute_power_station chieftan'.split()
REACH = dict(rifleman=.69, anaconda_tank=.752)      # a barrel that crosses the border


def largest(mask):
    """Only the largest connected part."""
    left, best = mask.copy(), None
    while left.any() and (best is None or left.sum() > best.sum()):
        y,x = np.argwhere(left)[left.sum()//2]
        part = np.zeros_like(mask)
        part[y,x] = True
        stack = [(y,x)]
        while stack:
            y,x = stack.pop()
            for j,i in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if 0<=j<mask.shape[0] and 0<=i<mask.shape[1] and left[j,i] and not part[j,i]:
                    part[j,i] = True
                    stack.append((j,i))
        left &= ~part
        if best is None or part.sum() > best.sum():
            best = part
    return best


def main_view(name, path):
    """The large view of a wasteland sheet as a picture of its own, on one background."""
    a = m.read_image(str(path))[...,:3].astype('f')
    split = round(a.shape[1]*SPLIT.get(name,.65))
    view = a[:,:split]
    if name in REACH:
        # The barrel lies on the sand of the smaller views: move that sand to the colour of the large view.
        beyond = a[:,split:round(a.shape[1]*REACH[name])].copy()
        sand = np.median(beyond[:40],(0,1))
        beyond[np.abs(beyond-sand).max(2)<34] = np.median(view[:20],(0,1))
        view = np.hstack((view,beyond))
    return cut(view, True, BUILDINGS.get(name), name if name in EVOLVED else None)


def grow(mask, n=1):
    for _ in range(n):
        mask = np.maximum.reduce([mask]+[np.roll(mask,s,axis=k) for k in (0,1) for s in (-1,1)])
    return mask


def shift(a, n):
    """The largest value within n pixels."""
    for _ in range(n):
        a = np.maximum.reduce([a]+[np.roll(a,s,axis=k) for k in (0,1) for s in (-1,1)])
    return a


# The legs of the machinegun nest are bone before a light ground, too alike to be told apart: x, y, half the width on the sheet.
NEST_LEGS = (((375,462,12),(330,474,12),(285,510,11),(240,560,10),(205,615,9),(175,680,8),(153,760,7),(143,840,5),(140,903,4)),
             ((320,450,10),(280,480,9),(245,520,8),(217,580,7),(205,650,6),(202,742,4)),
             ((420,464,14),(450,500,14),(480,560,12),(505,630,10),(520,720,9),(529,820,8),(533,900,6),(534,975,4)),
             ((543,505,10),(585,547,10),(620,600,9),(645,660,7),(663,725,6),(671,801,4)))


def nest_ground(shape, ratio, outside):
    y,x = np.indices(shape)/ratio
    legs = np.zeros(shape,bool)
    for leg in NEST_LEGS:
        for (x0,y0,w0),(x1,y1,w1) in zip(leg,leg[1:]):
            t = (((x-x0)*(x1-x0)+(y-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2)).clip(0,1)
            legs |= np.hypot(x-x0-t*(x1-x0),y-y0-t*(y1-y0)) < w0+t*(w1-w0)+1
    angle = np.arctan2((y-852)/125,(x-412)/285)
    rough = 1+.035*np.sin(7*angle+1)+.03*np.sin(13*angle+2)+.02*np.sin(29*angle)
    soil = np.hypot((x-412)/285,(y-852)/125) < rough
    drum = (abs(x-407)<72) & (y<835)
    return np.where(y<475, outside, ~(legs|soil|drum) & ~((y<570) & ~outside & (x>480) & (x<508)))


def cut(path, one=False, soil=None, evolved=None):
    a = path if one else m.read_image(str(path))
    # Work above final resolution to retain thin weapons and spokes.
    ratio = min(1, 720/max(a.shape[:2]))
    a = scale(a, *[round(s*ratio) for s in a.shape[:2]])
    bg = np.median(np.vstack((a[0],a[-1],a[:,0],a[:,-1])),0)
    r,g,b = a.transpose(2,0,1)
    if bg[0]-bg[2] > 12:
        ground = (abs(g-.945*r)<7) & (abs(b-.79*r)<9) & (r>75) & (r<158)
        shade = (r>=24) & (r<82) & (abs(g-r)<4) & (abs(b-r+5)<6)
        outside = exterior(ground | shade) | ground
    else:
        neutral = np.ptp(a-bg,2)
        ground = (neutral<10) & (g>bg[1]-42) & (g<bg[1]+25)
        outside = exterior(ground | ((neutral<9) & (g>85) & (g<bg[1]+23)))
        # Large, smooth enclosed patches of background between arms and legs.
        flat = ground & (neutral<6) & (abs(g-bg[1])<13)
        inside = np.minimum.reduce([np.roll(flat,(i,j),(0,1)) for i in (-5,0,5) for j in (-5,0,5)])
        outside |= flat & np.maximum.reduce([np.roll(inside,(i,j),(0,1)) for i in (-5,0,5) for j in (-5,0,5)])
    if evolved:
        # Their sheets have a lilac grey ground. A shadow on it is smooth and has its colour; gaps between arm and weapon are small.
        soft = np.dstack([m.blur(c,1.5) for c in (r,g,b)])
        smooth = np.abs(a-soft).max(2)<5
        tint = np.ptp(soft/np.maximum(soft.mean(2,keepdims=True),1)-bg/bg.mean(),2)<.06
        outside = exterior(outside | (smooth & tint & (g>45)))
        if evolved in GAPS:
            patch = tint & (neutral<14) & (g>bg[1]-30)
            outside |= grow(~grow(~patch,2),2) & patch
        elif evolved in FLAT_GAPS:      # bright metal beside the gap: only what is as flat as the ground
            flat = shift(np.abs(a-soft).max(2),2) < 3.2
            patch = tint & (neutral<9) & (abs(g-bg[1])<26)
            seed = patch & flat
            outside |= grow(grow(~grow(~seed,1),4) & patch,1) & patch
        if evolved == 'machinegun_nest':
            return finish(a, ~nest_ground(a.shape[:2], ratio, outside), True)
    if soil:
        # Its light rim would look like the edge of a sticker.
        if soil == 'thin':
            smooth = np.dstack([m.blur(c,1.5) for c in (r,g,b)])
            light = (smooth[...,0]-smooth[...,2]>9) & (smooth[...,0]>smooth[...,1]) & (smooth[...,1]>118)
        else:
            light = (r-b>24) & (r>g) & (g>112)
        light &= np.arange(len(a))[:,None] > .45*len(a)
        outside |= exterior(outside | light)
        if evolved:     # soil that fades into the ground of the sheet
            pale = (soft[...,1]>92) & (np.arange(len(a))[:,None] > .5*len(a))
            for _ in range(14):
                outside |= grow(outside) & pale
    return finish(a, ~outside, one)


def finish(a, core, one):
    # Contract the matte a fraction to drop edge pixels mixed with the ground.
    core = largest(core) if one else core
    alpha = core * (.15 + .85*np.minimum.reduce([np.roll(core,s,axis=k) for k in (0,1) for s in (-1,1)]))
    # Lift dark uniforms against B's charcoal backing while preserving highlights.
    if one:
        # The blue of the finished models, stronger than in the drawings.
        a = 255*(a/255)**.9
        blue = ((a[...,2]-a[...,0])/np.maximum(a[...,2],20)*4-.35).clip(0,1)[...,None]
        grey = a.mean(2,keepdims=True)
        a = a*(1-blue) + blue*(grey*[.45,.86,1.66]*1.12)*.85 + blue*.15*a
        a += .22*(a-a.mean(2,keepdims=True))
    else:
        a = 255*(a/255)**.81
        a += .16*(a-a.mean(2,keepdims=True))
    return crop(rgba(a.clip(0,255))*alpha[...,None]).astype('f')


INFANTRY = set('rifleman swat flamer sapper rpg_launcher sniper saboteur technician general berserker shotgunner '
               'pyromaniac rioter bazooka crazy_harry vandal mekanik chieftan'.split())
slots = m.read_image(str(design/'b/slots.png'))
tile = scale(slots[280:560,560:840],128,128)


def stamp(canvas, art, x=64, y=63, size=105):
    h,w = art.shape[:2]
    h,w = round(size*h/max(w,h)), round(size*w/max(w,h))
    layer = np.zeros((128,128,4),'f')
    layer[y-h//2:y-h//2+h,x-w//2:x-w//2+w] = scale(art,h,w)
    alpha = layer[...,3:]/255
    shadow = m.blur(np.roll(alpha,(5,4),(0,1)),2.1)
    canvas[:] = canvas*(1-shadow*.86)*(1-alpha)+layer[...,:3]


def subjects(names):
    art = {}
    for i, group in enumerate(('outpost machine_shop power_station repair_bay research_lab guard_tower cannon_tower missile_battery bomber',
                               'clanhall blacksmith beast_enclosure menagerie alchemy_hall mute_power_station machinegun_nest grapeshot_tower rotary_cannon',
                               'wasp parachute airstrike dollar')):
        sheet = m.read_image(str(design/f'pack{i}.png'))
        n = 2 if i==2 else 3
        for name, cell in zip(group.split(), (c for row in np.array_split(sheet,n) for c in np.array_split(row,n,axis=1))):
            art[name] = chroma(cell)
    for name in sorted(set(names.values()) | {'chieftan','general','guard_tower','bomber','power_station','wasp'}):
        sheet = design.parent/'style-goal/wasteland'/(name+'.png')
        if sheet.exists():
            art[name] = main_view(name, sheet)
            continue
        path = design.parent/name/'gameview.png'
        if path.exists() and name not in art:
            art[name] = cut(path)
    return art


class Sidebar(m.Pack):
    def __init__(self):
        self.level, self.sprites, self.team = level, {}, False
        self.names, self.tags = {}, {}

    def put(self, k, px, x, y):
        super().put(k, px, x, y)
        if self.team:
            a,b,w,h,block = self.sprites[k]
            red,green,blue = px[...,:3].transpose(2,0,1)
            mask = (((blue-red)/np.maximum(blue,5)*5-1).clip(0,1)*(blue>15)*255).astype('B')
            assert mask.shape == (h,w)
            self.sprites[k] = a,b,w,h,block[:4*w*h]+mask.tobytes()

    def replace(self, pos, name, px, team=False):
        self.names[pos] = name
        k = key(pos)
        if px is None or k in self.sprites:
            return
        self.team = team
        assert px.shape[:2] == (k[2]*4,k[1]*4)
        self.add(frames[pos], rgba(px) if px.shape[-1]==3 else px, 0,0)
        self.team = False

    def pair(self, off, name, px, team=False):
        for i in range(2):
            self.replace(lookup(off,i), name+(' down' if i else ''), None if px is None else px*(.53 if i else 1), team)

    def extra(self, name, px):
        self.tags[name] = m.text_key(name)
        if name[1:].isdigit():
            # Preserve the full fixed-width cell, including transparent margins.
            assert px.shape == (56,28,4)
            data = (px[..., [2,1,0,3]]+.5).clip(0,255).astype('B')
            self.sprites[self.tags[name]] = (0,0,28,56,data.tobytes()+bytes(28*56))
        else:
            self.put(self.tags[name],rgba(px),0,0)

    def save(self):
        r,g,b = map(int,palette[10])
        data = bytearray()
        head = bytearray(struct.pack('<4s4I',b'KHDS',1,4,len(self.sprites),r<<16|g<<8|b))
        for k,(x,y,w,h,blob) in self.sprites.items():
            assert len(blob)==5*w*h
            head.extend(struct.pack('<4I4iI', *k,x,y,w,h,20+36*len(self.sprites)+len(data)))
            data.extend(blob)
        packfile.write_bytes(head+data)
        print(len(self.sprites),'entries',packfile.stat().st_size,'bytes')


def glyph(mask, h, w, light, dark, field=0):
    yy,xx = np.nonzero(mask>.02)
    a = mask[yy.min():yy.max()+1,xx.min():xx.max()+1]
    th = h-8 if w==28 else min(24,round(27*a.shape[0]/a.shape[1]))
    tw = min(w-4,round(th*a.shape[1]/a.shape[0]))
    text = np.zeros((h,w),'f')
    y,x = (h-th)//2,(w-tw)//2
    text[y:y+th,x:x+tw] = scale(a,th,tw).clip(0,1)
    layer = np.zeros((h,w,4),'f')
    layer[...,3] = field
    return m.engraved(layer,text,light,dark,.48)


def extras(p):
    oil = slots[1135:1270,430:970].copy()
    oil[26:109,155:496] = [10,10,13]
    p.extra('#oil',scale(oil,88,312))
    # One symmetric periodic strip and matching mitred corner with bronze rivet.
    edge = scale(slots[842:862,939:979],24,32)
    edge = (edge+edge[:,::-1])*.5
    edge[:,0] = edge[:,-1] = edge[:,1]
    y,x = np.indices((24,24))
    corner = edge[np.minimum(x,y),0]
    bolt = scale(slots[850:873,851:874],20,20)
    mix = ((10-np.hypot(x-11.5,y-11.5))/2).clip(0,1)[...,None]
    corner = corner*(1-mix)+bolt[np.clip(y-2,0,19),np.clip(x-2,0,19)]*mix
    for name,a in zip('n s w e nw ne sw se'.split(),(edge,edge[::-1],edge.transpose(1,0,2),
                      edge[::-1].transpose(1,0,2),corner,corner[:,::-1],corner[::-1],corner[::-1,::-1])):
        p.extra('#map_'+name,a)
    masks = m.labels(list('0123456789∞?'),112,112,88)
    for i,a in enumerate(masks[:10]):
        p.extra('#'+str(i),glyph(a,56,28,[255,252,225],[255,218,155]))
    for i,a in enumerate(masks[1:11]):
        pos = lookup(2276,i) if i<9 else 2160+4
        p.replace(pos,str(i+1) if i<9 else 'infinity',glyph(a,32,32,[183,250,255],[90,222,255],174))
    for i in range(16):
        bar = np.full((128,32,3),[4,10,20],'f')
        bar[4:-4,4:-4] = [16,36,58]
        start = 124-round(120*i/15)
        if i:
            t = np.arange(start,124)[:,None,None]/124
            bar[start:124,4:28] = [66,196,255]*(1-t)+[19,86,218]*t
            bar[start:start+3,4:28] = [136,230,255]
            bar[start:124,4:7] *= 1.22
        p.replace(lookup(2312,i),'progress '+str(i),bar)
    for i,c in enumerate(([61,146,249],[240,43,22],[44,207,51],[255,214,34])):
        bar = np.full((32,128,3),[7,11,17],'f')
        bar[8:24,8:120] = np.linspace(1.18,.69,16)[:,None,None]*c
        bar[8:10,8:120] += 42
        p.replace(2004+12*i+4,['blue','red','green','yellow'][i],bar)
    return masks[-1]


def build():
    names,rows = source()
    p = Sidebar()
    question = extras(p)
    art = subjects(names)
    def icon(name):
        canvas = tile.copy()
        if name in INFANTRY:
            # a whole figure would be tiny: only down to the thighs
            figure = crop(art[name][:round(.62*len(art[name]))])
            if name in EVOLVED and figure.shape[1] > 1.12*len(figure):     # long weapons may leave the button
                body = np.average(np.arange(figure.shape[1]),weights=figure[...,3].sum(0))
                left = int(np.clip(body-.56*len(figure),0,figure.shape[1]-1.12*len(figure)))
                figure = figure[:,left:left+int(1.12*len(figure))]
            h = round(112*len(figure)/max(figure.shape[:2]))
            stamp(canvas,figure,y=119-h+h//2,size=112)    # on the lower edge of the button
        else:
            stamp(canvas,art[name])
        return canvas
    for off,name in names.items():
        p.pair(off,name,icon(name) if name in art else None,name!='parachute')
    # The unused dollar button predates the oil counter.
    for i in range(2):
        p.replace(24+4+i*12,'dollar'+(' down' if i else ''),icon('dollar')*(.53 if i else 1))
    p.replace(1980+4,'disabled',tile*.53)
    p.replace('30/76','empty blocks',np.tile(tile,(7,1,1)))
    y,x = np.indices((280,280))
    globe = slots[:280,:280]
    art['globe'] = crop(rgba(globe)*(np.hypot(x-142,y-142)<100)[...,None])
    drop = m.read_image(str(design/'b/slots-round1.png'))[:280,:280]
    yy,l,r = zip((39,139,142),(60,135,146),(97,120,157),(135,98,176),(163,84,195),
                 (184,79,200),(205,85,193),(222,99,181),(235,123,158),(237,135,145))
    mask = ((x>=np.interp(y,yy,l)) & (x<=np.interp(y,yy,r)) & (y>=39) & (y<=237))
    rim = m.blur(mask.astype('f'),4)[...,None]
    art['oil'] = crop(rgba(np.where(mask[...,None],drop,210))*np.maximum(mask[...,None],rim))
    gear = tile.copy()
    gear[12:-12,12:-12] *= [1.75,.52,.44]
    g = np.fromfile(design/'gear-alpha.bmp',np.uint8,offset=138).reshape(1254,1254,4).astype('f')
    stamp(gear,crop(np.dstack((g[...,2::-1]*g[...,3:]/255,g[...,3]))),size=96)
    help_icon = tile.copy()
    stamp(help_icon,crop(glyph(question,32,32,[220,250,255],[57,146,255])),size=82)
    for side,row in enumerate(rows):
        infantry,vehicles = tile.copy(),tile.copy()
        for name,x,y,s in zip(('berserker','chieftan','shotgunner') if side else ('rifleman','swat','swat'),
                              [40,88,64],[51,51,78],[73,73,76]):
            if name in art:
                stamp(infantry,art[name],x,y,s)
        for name,x,y in zip(('war_mastodon','dire_wolf') if side else ('oil_tanker','pickup'),[51,79],[46,81]):
            if name in art:
                stamp(vehicles,art[name],x,y,73)
        labels = ['oil','globe','gear','help','infantry','vehicles','clanhall' if side else 'power_station',
                  'machinegun_nest' if side else 'guard_tower','wasp' if side else 'bomber','airstrike']
        for j,(off,name) in enumerate(zip(row,labels)):
            px = {2:gear,3:help_icon,4:infantry,5:vehicles}.get(j)
            p.pair(off,name,icon(name) if px is None else px,4<=j<=8)
    # Legacy lookups 2824 and 2744 are absent from the production tables.
    # The first aliases two different active frames. The second has no known unit.
    for i in range(2):
        p.names[lookup(2744,i)] = 'unused infantry'
        p.names[4+12*i] = 'unused swatch'
    p.save()
    return p,names,rows


def read_pack():
    data = packfile.read_bytes()
    magic,v,s,n,team = struct.unpack_from('<4s4I',data)
    assert (magic,v,s)==(b'KHDS',1,4) and team
    images = {}
    for i in range(n):
        *k,x,y,w,h,offset = struct.unpack_from('<4I4iI',data,20+i*36)
        a = np.frombuffer(data,'B',4*w*h,offset).reshape(h,w,4)[...,[2,1,0,3]]
        mask = np.frombuffer(data,'B',w*h,offset+4*w*h).reshape(h,w)
        assert tuple(k) not in images and np.all(a[...,:3] <= a[...,3:]+0.01)
        images[tuple(k)] = x,y,a,mask
    return images


def check(p,names,rows):
    images = read_pack()
    assert images.keys()==p.sprites.keys()
    for k in p.tags.values():
        x,y,a,mask = images[k]
        assert (x,y,a.shape[1],a.shape[0]) == p.sprites[k][:4] and not mask.any()
    for off,name in names.items():
        for state in (0,1):
            k = key(lookup(off,state))
            if k in images:
                assert images[k][3].any() == (name != 'parachute'), name
    for off in [*range(2312,2376,4),*rows[:,1],*rows[:,2]]:
        assert not images[key(lookup(off))][3].any()
    def paste(dest,k,x=0,y=0):
        dx,dy,a,_ = images[k]
        x,y = x+dx,y+dy
        roi = dest[y:y+len(a),x:x+a.shape[1]]
        roi[:] = a[...,:3]+roi*(1-a[...,3:]/255)
    original,hd = {},{}
    for pos,f in frames.items():
        w,h,pixels,*_ = level.sprite(level.u(f+12))
        a = palette[np.frombuffer(pixels,'B').reshape(h,w)]
        original[pos] = a.repeat(4,0).repeat(4,1)
        hd[pos] = original[pos].copy()
        if key(pos) in images:
            hd[pos][:] = 24
            paste(hd[pos],key(pos))
    def title(pos):
        n = p.names.get(pos)
        if not n:
            n = next((v for i,v in p.names.items() if key(i)==key(pos)), 'unused')
        return str(pos)+'  '+n.replace('_',' ')+('  [original]' if key(pos) not in images else '')
    grid = np.full((31*162+999,1728,3),[23,22,23],'f')
    labels = m.labels([title(pos) for pos in frames],282,26,12)
    for i,pos in enumerate(frames):
        y,x = divmod(i,6)
        y,x = y*162+5,x*288
        if pos=='30/76':
            y,x = 31*162+46,0
        for j,im in enumerate((original[pos],hd[pos])):
            h,w = im.shape[:2]
            left = x+8+j*144+(128-w)//2
            grid[y:y+h,left:left+w] = im
        top = y+(896 if pos=='30/76' else 128)
        grid[top:top+26,x+3:x+285] += labels[i,...,None]*[200,185,155]
    top = 31*162+46
    for idx,row in enumerate(rows):
        left = 300+idx*710
        scene = grid[top:top+900,left:left+700]
        scene[:] = [48,39,31]
        def slot(pos,x,y):
            scene[y:y+56,x:x+56] = scale(hd[pos],56,56)
        for j in range(15):
            if j<8:
                off = row[[1,2,4,5,6,7,8,9][j]]
                slot(lookup(off,int(2<=j<=6)),644,56*j)
            else:
                scene[j*56:j*56+56,644:] = scale(hd['30/76'][:128],56,56)
        for j,options in enumerate(((2808,2792,2776,2800,2760,2784,2768,2752),
                         (2552,2544,2536,2220,2608,2528,2520,2512,2504),
                         (2688,2496,2672,2696,2664,2680),(2432,2424,2408),(2236,)) if idx else
                         ((2888,2872,2848,2880,2856,2864,2840,2832),
                         (2592,2584,2576,2228,2616,2568,2624,2560,2600),
                         (2488,2736,2704,2728,2720),(2400,2384,2392),(2236,))):
            for col,off in enumerate(options):
                assert off in names
                slot(lookup(off),588-56*col,(j+2)*56)
        paste(scene,p.tags['#oil'],316,8)
        for j,c in enumerate('495012'):
            paste(scene,p.tags['#'+c],432+j*28,24)
        for x in range(24,280,32):
            for side,y in [('n',0),('s',280)]:
                paste(scene,p.tags['#map_'+side],16+x,512+y)
            for side,y in [('w',0),('e',280)]:
                paste(scene,p.tags['#map_'+side],16+y,512+x)
        scene[536:792,40:296] = 9
        for side,x,y in [('nw',0,0),('ne',280,0),('sw',0,280),('se',280,280)]:
            paste(scene,p.tags['#map_'+side],16+x,512+y)
        for j in range(10):
            paste(scene,p.tags['#'+str(j)],338+28*j,518)
        demo = hd[lookup(2808 if idx else 2888,1)].copy()
        paste(demo,key(lookup(2312,10)))
        paste(demo,key(lookup(2276,2)),96,96)
        scene[625:753,380:508] = demo
        text = m.labels(['EVOLVED' if idx else 'SURVIVORS'],300,40,22)[0]
        scene[26:66,4:304] += text[...,None]*[204,182,152]
    dest = design/'check-pack.jpg'
    if dest.exists():
        i = 1
        while (old:=design/f'check-pack-v{i}.jpg').exists():
            i += 1
        dest.rename(old)
    png = str(out/'sidebar_proof.png')
    m.write_image(png,grid)
    subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','94',png,'--out',str(dest)],check=True,capture_output=True)
    print('Original:',[title(i) for i in frames if key(i) not in images])


if __name__=='__main__':
    check(*build())
