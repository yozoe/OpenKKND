"""Clanhall wagon. Run reference with Blender's Python, preview and pack via the Blender queue."""
import os, sys, struct
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = 'clanhall_wagon'
DESIGN = K.R + 'art/design/' + NAME + '/'
L = K.L(K.R + 'bin/LEVELS/640/SPRITES.LVL')
B = L.tab('MOBD')[14]
PAL = np.array(K.mapitem(K.L(K.R+'bin/LEVELS/640/SURV_01.LVL'))[1], np.uint8)

def original(d, f, table=832):
    seq = L.u(B+table+4*d)
    assert L.u(seq+(3 if table==832 else 2)*4)==0xffffffff
    frame = L.u(seq+4+4*f)
    x,y = struct.unpack_from('<ii',L.d,frame)
    im = L.u(frame+12)
    w,h,data,fl,p = L.sprite(im)
    return x,y,np.frombuffer(data,np.uint8).reshape(h,w),im

if sys.argv[-1]=='reference':
    a=np.full((8*104,4*108,3),160,np.uint8)
    for d in range(16):
        for f in range(2):
            x,y,p,i=original(d,f)
            if not f: assert original(d,0,704)[3]==i
            h,w=p.shape
            print(d,f,-x,-y,w-x,h-y,i-B)
            X,Y=d%4*108+54-x,(d//4+4*f)*104+54-y
            a[Y:Y+h,X:X+w][p!=0]=PAL[p[p!=0]]
    K.png(DESIGN+'original.png',864,1664,a.repeat(2,0).repeat(2,1).tobytes())
    sys.exit()

def check():
    import subprocess
    blob=open(K.R+'bin/HD/'+NAME+'.hds','rb').read()
    count=struct.unpack_from('<I',blob,12)[0]
    entries={}
    for i in range(count):
        v,w,h,m,*data=struct.unpack_from('<4I4iI',blob,20+i*36)
        entries[w,h,v,m]=data
    assert len(entries)==32
    cw,ch=600,536
    a=np.full((ch*6,cw*6,3),(190,156,105),np.uint8)
    ratios=[]
    for idx,(d,f) in enumerate([(d,0) for d in range(16)]+[(2,1),(6,1)]):
        x,y,p,i=original(d,f)
        xx,yy=idx%3*2*cw+252,idx//3*ch+268
        q=p.repeat(4,0).repeat(4,1)
        dest=a[yy-4*y:yy-4*y+len(q),xx-4*x:xx-4*x+q.shape[1]]
        dest[q!=0]=PAL[q[q!=0]]
        dx,dy,w,h,o=entries[(*K.raw_hash(L,i),L.u(i+4)&1)]
        px=np.frombuffer(blob,np.uint8,4*w*h,o).reshape(h,w,4)
        mask=np.frombuffer(blob,np.uint8,w*h,o+4*w*h).reshape(h,w)
        ratios.append((mask[px[...,3]>242]>127).mean())
        X,Y=xx+cw-4*x+dx,yy-4*y+dy
        dest=a[Y:Y+h,X:X+w]
        dest[:]=np.minimum(255,px[...,2::-1]+dest*(1-px[...,3:]/255))
    print('Team coverage',min(ratios),max(ratios))
    path=os.path.join(K.R+"art/prototype/out",NAME+'_check.png')
    K.png(path,a.shape[1],a.shape[0],a.tobytes())
    subprocess.run(['sips','-Z','1600','-s','format','jpeg','-s','formatOptions','95',path,'--out',DESIGN+'check.jpg'],check=True)

if sys.argv[-1]=='check':
    check()
    sys.exit()

from common import *
import vehicles as M
from hdpack import Pack, load
from math import sin, cos, pi

CELL, ANCHOR = (156,136),(62,66)
BLUE=(.005,.055,.27)
RUST=(.118,.043,.016)
IRON=(.06,.039,.028)
BONE=(.61,.49,.346)
ROPE=(.22,.116,.047)

def finish(mesh,name,bevel=0,metal=0,grain=False):
    ob=mesh.out(name,Matrix.Scale(PX,4),.77,metal,not bevel,bevel)
    mat=ob.data.materials[0]
    if mat.get('grain'): return
    mat['grain']=1
    tree=mat.node_tree
    bs=tree.nodes['Principled BSDF']
    bs.inputs['Specular IOR Level'].default_value=.16
    noise=tree.nodes.new('ShaderNodeTexNoise')
    coord=tree.nodes.new('ShaderNodeTexCoord')
    stretch=tree.nodes.new('ShaderNodeVectorMath')
    stretch.operation='MULTIPLY'
    stretch.inputs[1].default_value=(1,1,.14 if grain else 1)
    link=tree.links.new
    link(coord.outputs['Object'],stretch.inputs[0])
    link(stretch.outputs[0],noise.inputs[0])
    noise.inputs['Scale'].default_value=1.25 if grain else .56
    noise.inputs['Detail'].default_value=4
    ramp=tree.nodes.new('ShaderNodeValToRGB')
    for e,pos,k in zip(ramp.color_ramp.elements,[.31,.69],[.38,1.55]):
        e.position=pos
        e.color=(k,k,k,1)
    link(noise.outputs[0],ramp.inputs[0])
    mul=tree.nodes.new('ShaderNodeVectorMath')
    mul.operation='MULTIPLY'
    link(bs.inputs[0].links[0].from_socket,mul.inputs[0])
    link(ramp.outputs[0],mul.inputs[1])
    link(mul.outputs[0],bs.inputs[0])
    bump=tree.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value=.28
    bump.inputs['Distance'].default_value=.035
    link(noise.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
    if bevel: ob.modifiers['b'].harden_normals=True

def wagon(f):
    rng=np.random.default_rng(41)
    rand=rng.uniform
    wood,steel,soft,drums=[M.Mesh() for _ in range(4)]
    def box(m,x,y,z,w,l,h,c):
        m.box((x-w/2,y-l/2,z-h/2),(x+w/2,y+l/2,z+h/2),c)
    def timber(k=1):
        return np.array([.056,.026,.016])*rand(.73,1.28)*k
    # Side profile traced from sheet x 76..579, wheel centres 200 and 439.
    box(wood,0,0,11,46,56,8,timber())
    for s in [-1,1]:
        for j,h in enumerate([65,54,59,52,50,55,53,60,56,64]):
            y=(j-4.5)*5.9
            h+=rand(-2,2)
            box(wood,s*21.1,y,(h+9)/2,3.2,5.69,h-9,timber())
            for k in range(3):
                box(wood,s*22.7,y+rand(-2,2),h-rand(4,26),.15,.22,rand(2,8),timber(.25))
        for j in range(8):
            h=58+rand(-2,2)-abs(j-3.5)*.74
            box(wood,(j-3.5)*4.9,s*27.6,(h+7)/2,4.74,3.6,h-7,timber())
        box(wood,s*10,-31,29,6,4.7,43,timber(1.36))
        for z in [33,46]:
            box(steel,s*23.5,0,z,2,60,5,BLUE)
            for y in np.linspace(-26,26,8):
                steel.tube([(s*x,y,z) for x in (24,25,29)],[1.9,1.7,.07],IRON,8)
                for k in range(3):
                    box(steel,s*24.5,y+rand(-3,3),z+rand(-2,2),.2,rand(.5,2),rand(.35,1),RUST)
            for end in [-1,1]:
                box(steel,s*21.4,end*29.7,z,5.5,1.4,5,BLUE)
                steel.tube([(s*21,end*t,z) for t in [30,31]],[1,.75],IRON)
        # Bone standards and lashings at the front of the folded hide.
        soft.tube([(s*x,-17,z) for x,z in [(12,18),(11,44),(10,55),(10.5,60),(10.5,62),(10.5,63)]],
                  [2.4,1.4,1.2,2.4,2.1,.65],BONE)
        for z in [48,49,50]:
            soft.tube([(s*10.6+1.7*cos(a),-17+1.7*sin(a),z) for a in np.linspace(0,2*pi,17)],.59,ROPE)
        soft.tube([(s*11,-17,49),(s*18,-24,36)],.48,ROPE)
    for y in [-9,-3,4,11]:
        soft.tube([(19*sin(a),y,24+21*cos(a)) for a in np.linspace(-1.55,1.55,23)],1.26,BONE)
    def cover(u,v):
        return (u*(9+1.6*v*v),v*13,49.5-3*u*u-2*v*v+.4*sin(v*10)+.25*cos(u*14))
    soft.add([cover(i/12,j/16) for j in range(-16,17) for i in range(-12,13)],
             [(i,i+1,i+26,i+25) for i in range(800) if i%25!=24],(.009,.127,.48))
    for v in [-1,.24,1]:
        soft.tube([cover(u,v) for u in np.linspace(-1,1,25)],.28,ROPE)
    # Separate wedge blocks around the axle, half a tread advance per frame.
    for y in [-15.5,15.5]:
        steel.tube([(-34,y,15),(34,y,15)],6,BLUE)
        for s in [-1,1]:
            def pt(x,r,a):
                return (s*x,y+r*sin(a),15+r*cos(a))
            for j in range(14):
                a=(j+f*.5)*pi/7
                v=[pt(x,r,a+t) for x in [30,38] for r in [4,15] for t in [-.22,.22]]
                faces=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
                drums.add(v,[q[::-1] if s==1 else q for q in faces],timber(1.62))
                if j%2==0:
                    steel.tube([pt(x,5.6,a) for x in [39,40]],[.76,.62],RUST)
            steel.tube([pt(x,0,0) for x in [37,39.3]],7,BLUE,24)
            drums.tube([pt(x,0,0) for x in [38,41]],4.25,timber(1.25),10)
    finish(wood,'Palisade',.44,grain=True)
    finish(steel,'Forged straps',.19,.36)
    finish(soft,'Hide and bone')
    finish(drums,'Dusty wheels',.23)

def draw(preview, batch=0):
    sc=reset()
    cw,ch=CELL
    ax,ay=ANCHOR
    dirs=[0,2,4,6,8] if preview else range(4*batch,4*batch+4)
    rows=1 if preview else 2
    for f in range(rows):
        M.place(lambda: wagon(f),[(pi-d*pi/8,ground(i*cw+ax,f*ch+ay+14)) for i,d in enumerate(dirs)])
    w,h=cw*len(dirs),ch*rows
    mesh_object('sand',[(-10,10,0),(-10,-h*PX/SE-10,0),(w*PX+10,-h*PX/SE-10,0),(w*PX+10,10,0)],
                [(0,1,2,3)]).is_shadow_catcher=True
    camera(sc,w,h,2 if preview else 4)
    render(sc,NAME+('_preview.png' if preview else '_part%d.png'%batch),5 if preview else 12,True)

step=sys.argv[-1]
if step=='preview':
    draw(True)
elif step in ('render0','render1','render2','render3'):
    draw(False,int(step[-1]))

def pack():
    # Run render0 through render3 and pack. Legacy full sheets use pack_full.
    full=step=='pack_full' or not os.path.exists(os.path.join(OUT,NAME+'_part0.png'))
    width=16 if full else 4
    p=Pack()
    for batch in range(16//width):
        suffix='_sheet.png' if full else '_part%d.png'%batch
        sheet=load(os.path.join(OUT,NAME+suffix),vivid=1.15,contrast=1.15)
        for t,n in [(832,2),(704,1)]:
            for col in range(width):
                d=batch*width+col
                for f in range(n):
                    p.add(NAME,14,t+4*d,d,f,sheet,col,f,CELL,ANCHOR)
        del sheet
    p.save(NAME)

if step in ('pack','pack_full'):
    pack()
    check()
