from pathlib import Path
from menu import np, resize, read_image, write_image
import subprocess

def save(path, pixels):
    assert not Path(path).exists()
    write_image(path, pixels)

labels = read_image('menus-labels.png')
overview = np.full((1968,1800,3),[26,23,22],dtype='f')
for n,d in enumerate(('a/','b/')):
    screen = read_image(d+'level_menu.png')
    radar = read_image(d+'level_map.png')
    sheet = read_image(d+'slots.png')
    units = read_image(d+'units.png')
    xs = [0,324,648,973,1294,1619] if not n else [0,325,646,970,1294,1619]
    ys = [0,323,623,971] if not n else [0,324,627,971]
    def tile(i):
        r,c = divmod(i,5)
        return resize(sheet[r*280:r*280+280,c*280:c*280+280],72,72)
    def new(i):
        r,c = divmod(i,5)
        return resize(units[ys[r]:ys[r+1],xs[c]:xs[c+1]],72,72)
    screen[:72,1848:] = radar[:72,1848:]
    screen[72:360,1344:1632] = radar[72:360,1560:1848]
    # Clear the old hover label beyond the new flyouts.
    field = resize(read_image("battlefield.png"),1080,1920)
    screen[206:252,1632:1776] = field[206:252,1632:1776]
    yy,xx = np.indices((288,288))
    corners = np.minimum(yy,287-yy)+np.minimum(xx,287-xx) < (12 if n else 9)
    screen[72:360,1344:1632][corners] = field[72:360,1344:1632][corners]
    queued = tile(17)
    tank = tile(13)*.58
    tank[:, :12] = queued[:, :12]
    tank[49:67,51:67] = queued[49:67,51:67]
    tank[12:39,5:10] = queued[9:10,5:10]
    tank[39:43,5:10] = queued[26:30,5:10]
    columns = [[queued,tile(11),*map(new,range(6))],
               [tile(12),tank,*map(new,range(6,11))],
               [tile(14),*map(new,range(11,15))]]
    for j,col in enumerate(columns):
        y,x = 144+j*72,1776-j*72
        screen[y:y+72,1848:] = tile(j+2)*.48
        screen[y-6:y,x:x+72] = [16,10,7]
        screen[y-5:y-1,x+3:x+69] = [[228,47,22],[36,197,80],[242,184,27]][j]
        screen[y:y+72*len(col),x:x+72] = np.vstack(col)
    save(d+'level_menus.png',screen)
    with open(d+'level_menus.txt','x') as f:
        f.write('Compose at 1920 x 1080 from round two level_menu.png, level_map.png and slots.png, plus units.png (see units.txt). Keep the 15 square 72 px buttons and oil counter. Press globe and the three production groups. Show the 288 px map at (1344,72). Place eight infantry at (1776,144), seven vehicles at (1704,216), five buildings at (1632,288). Red, green and gold producer lines. Queue three riflemen and three tanks at different progress. No hover.\n')
    top = n*984+6
    overview[top:top+972,64:1792] = resize(screen,972,1728)
    mid = 200+197*n
    overview[top+461:top+511,7:57] = labels[mid-25:mid+25]
    save(d+'menus-detail.png',screen[:730,1330:])
save('overview-menus-source.png',overview)
assert not Path('overview-menus.jpg').exists()
subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','95','overview-menus-source.png','--out','overview-menus.jpg'],check=True)
