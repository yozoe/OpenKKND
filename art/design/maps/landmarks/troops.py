"""Puts HD units of their real size on the picture made by mock.py, with the starting bases of all six sides, laid out for Beijing, New York and Tokyo.   python troops.py beijing"""
import sys,os,subprocess,json
T='art/prototype/out/landmarks/'; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__)),'art/prototype']
import hds,numpy as np,make_map as M
R=M.R; MAP=sys.argv[1]; S=48; F=S/64/4            # packs hold 4 pixels per original pixel, a cell has 64
G=R.read_image(T+MAP+'_final.png')[...,:3].astype(np.float32); N=G.shape[0]; C={}
def get(u,i,team=None):
    if u not in C: C[u]=hds.load(u)
    d,o=C[u]; p,a=hds.pic(d,o[i]); h,w=a.shape
    if team:       # recoloured as in src/HdSprites.cpp
        k=o[i]; m=np.frombuffer(d,np.uint8,w*h,k[8]+w*h*4).reshape(h,w,1)/255; was=np.array([d[18],d[17],d[16]],float)
        light=p.max(-1,keepdims=True)/was.max(); p=p*(1-m)+np.minimum(a[...,None]*255,np.array(team)*light)*m
    H,W=max(1,round(h*F)),max(1,round(w*F))
    q=R.resize(np.concatenate([p,p*0+a[...,None]],2)[...,:3],H,W); b=R.resize(np.repeat(a[...,None],3,2),H,W)[...,0]; return q,b
def put(u,i,x,y,dx=0,dy=0,team=None):
    """x, y in cells: the middle of the picture; dx, dy in original pixels."""
    p,a=get(u,i,team); h,w=a.shape; X=round(x*S+dx*.75-w/2); Y=round(y*S+dy*.75-h/2)
    t,l=max(-Y,0),max(-X,0); p,a=p[t:N-Y,l:N-X],a[t:N-Y,l:N-X]; h,w=a.shape; s=np.s_[Y+t:Y+t+h,X+l:X+l+w]; G[s]=G[s]*(1-a[...,None])+p
L=[]
def u(n,i,x,y): L.append((y,[(n,i,0,0)],x))
def tank(x,y): L.append((y,[('anaconda_tank',4,0,0),('anaconda_tank',36,9,-9)],x))
def cannon(x,y): L.append((y,[('autocannon_tank',8,0,0),('autocannon_tank',51,10,-6)],x))
def beijing():
    # before the gate and on the avenue
    for k,(x,y) in enumerate(((22.6,18.6),(23.4,18.8),(24.2,18.6),(22.9,19.4),(23.8,19.5))): u('rifleman',(45,60,75,83,60)[k],x,y)
    for k,(x,y) in enumerate(((25.2,19.3),(26,19.1))): u('sniper',(45,60)[k],x,y)
    tank(14.6,19); cannon(16.4,18.9); u('monster_truck',4,12.6,19.1); u('dirtbike',4,18.3,18.8); u('dirtbike',4,19.2,19.3)
    # on the square
    cannon(22.6,22.6); tank(24.6,22.7); u('barrage_craft',5,27.4,22.8); u('atv',4,22.4,24.6)
    for k,(x,y) in enumerate(((23.6,24.3),(24.3,24.7),(25,24.3))): u('rifleman',(83,45,75)[k],x,y)
    # beside the other ruins
    tank(14.6,29.6); u('rifleman',60,16.2,29.6); u('mobile_derrick',5,32.6,30.6); u('oil_tanker',5,33.4,29.6); u('rifleman',45,35,42+3.2); cannon(33,45.4)
    u('rifleman',60,24.6,8.5); u('dirtbike',4,26,8.6); u('monster_truck',4,33.6,6)
def newyork():
    # on the island of the statue, along the middle road, around the stations and at the bridge
    for k,(x,y) in enumerate(((9.6,43.4),(10.4,43.6),(11.2,43.3))): u('rifleman',(45,60,75)[k],x,y)
    u('barrage_craft',5,17.6,42.4)
    tank(25,20.2-1.2); cannon(27,19.1); u('monster_truck',4,29.2,19); u('dirtbike',4,31,18.8); u('dirtbike',4,31.8,19.3)
    for k,(x,y) in enumerate(((26.4,16.4),(27.2,16.7),(28.2,16.4),(29,16.8))): u('rifleman',(83,45,60,75)[k],x,y)
    cannon(26.6,28.2); tank(28.8,28.1); u('sniper',45,24.6,26.6); u('rifleman',60,29.8,26.6); u('atv',4,21,35.6)
    cannon(30,40); tank(27.6,40); u('rifleman',45,29,46.4); u('rifleman',75,30,46.8); u('monster_truck',4,40,40)
def tokyo():
    # below the tower and between its legs, on the cross road, at the gate and at the bridge
    tank(12.4,38); cannon(15,38); u('monster_truck',4,9.8,38); u('dirtbike',4,7.6,37.8); u('dirtbike',4,6.8,38.3)
    for k,(x,y) in enumerate(((13,36.4),(13.8,36.7),(14.6,36.4),(15.4,36.8))): u('rifleman',(45,60,75,83)[k],x,y)
    u('sniper',45,9.6,36.9); u('atv',4,17.6,36.6)
    for k,(x,y) in enumerate(((31.8,13.8),(32.6,14.1),(33.4,13.8))): u('rifleman',(83,45,60)[k],x,y)
    cannon(31.4,17); tank(33.2,17); u('mobile_derrick',5,20.4,27.6); u('rifleman',60,16,27.4); tank(13,27.4)
def moscow():
    # below the cathedral, on the square and at the tower, on the bridge
    tank(26.6,32.6); cannon(29,32.6); u('monster_truck',4,21.4,32.4); u('atv',4,31.4,32.2)
    for k,(x,y) in enumerate(((23.2,31.2),(24,31.5),(28.6,31.2),(29.4,31.5))): u('rifleman',(45,60,75,83)[k],x,y)
    tank(28,21.6); cannon(30,21.6); u('rifleman',60,26.4,21.8); u('sniper',45,17.2,25); u('rifleman',45,18.6,25.4)
    cannon(32,38.4); u('dirtbike',4,21,14); u('dirtbike',4,22,14.2)
def pyongyang():
    # below the hotel, at the arch, on the bridge and at the tower
    tank(8.6,27.6); cannon(11.4,27.6); u('monster_truck',4,14.4,27.8); u('atv',4,5.4,27.6)
    for k,(x,y) in enumerate(((7,26.9),(7.6,27.2),(12.8,26.9),(13.4,27.2))): u('rifleman',(45,60,75,83)[k],x,y)
    cannon(21,17.2); u('rifleman',60,19.4,16.8); u('sniper',45,24.2,17.6)
    tank(29.6,21); cannon(27.4,21); u('dirtbike',4,34,21); u('dirtbike',4,35,21.2); u('rifleman',45,28.4,36.6); u('rifleman',83,30.4,36.8)
def dubai():
    # below the tower, on the main road, on the causeway to the hotel, at the frame and the museum
    tank(24.7,26.9); cannon(31.4,27); u('monster_truck',4,21,20); u('atv',4,21,29.4)
    for k,(x,y) in enumerate(((27,26.5),(27.7,26.8),(28.6,26.5),(29.3,26.8))): u('rifleman',(45,60,75,83)[k],x,y)
    cannon(13.4,34); u('dirtbike',4,15,33.8); u('dirtbike',4,16,34.2); u('rifleman',60,8.6,34); u('sniper',45,3,33)
    tank(30,14); u('rifleman',45,28,12.6); u('rifleman',83,31.6,12.8); u('rifleman',75,37.6,8.2); u('rifleman',60,41,8)
# the bases of all six sides at their starting positions: Survivors and Evolved as in the base file MLTI_13, drill rigs on the oil of the plan
TEAMS=((40,110,235),(30,190,180),(205,30,150),(40,170,60),(215,35,30),(225,165,30))
SIDES=(dict(rig=('drillrig',3),list=(('outpost',10,0,0),('power_station',4,3,-2),('machine_shop',0,3,2),('research_lab',0,-2.6,2.6),('guard_tower',3,-3,-2),('oil_tanker',5,0,3),('rifleman',45,1.2,1.8),('rifleman',60,-1.4,1.7))),
       dict(rig=('mute_drillrig',3),list=(('clanhall',13,0,0),('mute_power_station',0,3,-2),('beast_enclosure',0,3,2),('alchemy_hall',0,-2.6,2.6),('blacksmith',0,-3,-2),('mute_oil_tanker',5,0,3),('berserker',0,1.2,1.8),('berserker',60,-1.4,1.7))))
KIND=(0,1,0,1,1,0)
def bases():
    P=json.load(open(T+MAP+'.json')); K=np.array(P['kind'])
    box=[(m[1],m[2]+m[4]/2,m[3]/2+.6,4.6) for m in P['mark']]+[(q[1],q[2]+q[4]/2,1.1,2.6) for q in P['house']]+[(q[1],q[2]+q[4]/2,1.3,4) for q in P['tower']]+[(x,y+b,1.2,1.8) for x,y,a,b in P['rubble']]
    if len(P.get('hero') or [])==4: x,y,w,h=P['hero']; box.append((x,y+1.6,w/2+.4,h))
    def road(x,y):
        return min(np.hypot(x-a-t*(c-a),y-b-t*(d-b)) for q in P['road'] for (a,b),(c,d) in zip(q,q[1:]) for t in [min(1,max(0,((x-a)*(c-a)+(y-b)*(d-b))/((c-a)**2+(d-b)**2)))])
    taken=[(*q,.9) for k in ('own','contested','bunkers') for q in P[k]]
    yy,xx=np.mgrid[:N,:N]/S
    for i,(bx,by) in enumerate(P['base']):
        side,team=SIDES[KIND[i]],TEAMS[i]
        ring=np.abs(np.hypot(xx-bx,yy-by)-4.6)<.07; G[ring]=G[ring]*.35+np.array(team)*.65
        for x,y in sorted(P['rigs'],key=lambda q:np.hypot(q[0]-bx,q[1]-by))[:2]: L.append((y,[(*side['rig'],0,0,team)],x)); taken.append((x,y,1.2))
        for u_,k,dx,dy in side['list']:
            size=.35 if u_ in ('rifleman','berserker') else .8 if 'tanker' in u_ or u_=='guard_tower' else 1.25
            for e,f in sorted(((e/4,f/4) for e in range(-18,19) for f in range(-18,19)),key=lambda q:np.hypot(*q)):
                x,y=bx+dx+e,by+dy+f
                if not (size<=x<=50-size and size<=y<=50-size) or road(x,y)<size+.55 or K[int(y)][int(x)]: continue
                if any(abs(x-a)<w+size and b-h-size*.6<y<b+size+.2 for a,b,w,h in box) or any(np.hypot(x-a,y-b)<size+g for a,b,g in taken): continue
                taken.append((x,y,size)); L.append((y,[(u_,k,0,0,team)],x)); break
            else: print('no room for',u_,'at base',i+1)
# oil as black dots, ringed white, yellow for the contested ones; bunkers as light blue squares
def supplies():
    P=json.load(open(T+MAP+'.json')); yy,xx=np.mgrid[:N,:N]/S
    for k,c in (('own',(235,235,235)),('contested',(255,215,40))):
        for x,y in P[k]: q=np.hypot(xx-x,yy-y); G[q<.42]=c; G[q<.3]=(12,12,14)
    for x,y in P['bunkers']: q=np.maximum(abs(xx-x),abs(yy-y)); G[q<.36]=(10,20,30); G[q<.27]=(90,210,255)
CLOSE=dict(dubai=(2,38,16,43),pyongyang=(1.5,24.5,13,36),moscow=(14.5,35.5,13,34),tokyo=(20,41,2,32),beijing=(9.5,31,11,41),newyork=(9,31,17,47))[MAP]
globals()[MAP](); bases(); supplies()
for y,l,x in sorted(L,key=lambda q:q[0]):
    for q in l: put(q[0],q[1],x,y,*q[2:])
R.write_image(T+'scale.png',G); D='art/design/maps/landmarks/'
subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','85',T+'scale.png','--out',D+MAP+'-troops.jpg'],capture_output=True)
R.write_image(T+'close.png',G[int(CLOSE[0]*S):int(CLOSE[1]*S),int(CLOSE[2]*S):int(CLOSE[3]*S)])
subprocess.run(['sips','-s','format','jpeg','-s','formatOptions','88',T+'close.png','--out',D+MAP+'-troops-close.jpg'],capture_output=True)
