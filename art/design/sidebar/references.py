"""Reproduce the icon and map sprite sheets used by the three pack prompts."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'prototype'))
from menu import *
import re
L=K.L(K.R+'bin/LEVELS/640/SPRITES.LVL')
pal=np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1],float)
pal[0]=[54,48,43]
data=open(K.R+'src/_unsorted_data.cpp').read()
stats=re.findall(r'\{\s*(MOBD_\w+|\d+),',data.split('UnitStat unit_stats[89]')[1])
ids=dict(re.findall(r'(MOBD_\w+) = (0x\w+)',open(K.R+'src/kknd.h').read()))
def pic(f):
 w,h,p,*_=L.sprite(L.u(f+12))
 return pal[np.frombuffer(p,'B').reshape(h,w)]
B=L.tab('MOBD')[10]
groups=[[2488,2736,2704,2728,2720,2400,2392,2384,2268],[2688,2696,2496,2680,2664,2672,2432,2424,2408,2260]]
for kind,step in [('ref',1),('more',-1)]:
 for idx,order in enumerate([[58,60,48,63,65,52,54,56,44],[59,61,62,64,66,49,53,55,57,43]]):
  sheet=np.full((len(order)*136,1000,3),32.)
  for row,i in enumerate(order):
   print(i,stats[i],end=' ')
   m=int(ids[stats[i]],16); b=L.tab('MOBD')[m]; y=row*136
   sheet[y:y+128,:128]=resize(pic(L.u(L.u(B+groups[idx][row])+4)),128,128)
   fs=[L.u(j) for j in range(b,b+5000,4) if j in L.ptr and L.u(j)+12 in L.ptr and L.h.get(L.u(L.u(j)+12))==b'TRPS' and L.u(j)<b+16000 and L.u(j)>b]
   x=136;seen=set()
   for f in fs[::step]:
    im=pic(f); h,w=im.shape[:2]
    if (h,w) in seen:continue
    seen.add((h,w));s=min(130/h,148/w,3);h,w=round(h*s),round(w*s)
    if x+w>1000:break
    print(f-b,end=',');sheet[y:y+h,x:x+w]=resize(im,h,w);x+=w+5
   print()
  target=Path(K.R)/f'art/prototype/out/sidebar_{kind}{idx}.png'
  if not target.exists():
   write_image(str(target),sheet)
