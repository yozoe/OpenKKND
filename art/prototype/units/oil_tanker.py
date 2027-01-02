"""Survivors oil truck. Queued Blender steps: block, preview, finish (render and pack).
Run reference and check with numpy Python (check uses macOS sips).
"""
import os
import sys
import struct
import subprocess
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kknd_assets as K

NAME = "oil_tanker"
DESIGN = K.R + "art/design/oil_tanker/"
STEP = sys.argv[-1]
CELL, ANCHOR = (96, 80), (43, 38)
TABLES = [(704, 0), (832, 0), (832, 1)]
MOBD = 0x49


def weathered(base, name, stops):
    """Use local coordinates so chips follow each bevel through all headings."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = base.copy()
    mat.name = name
    nodes = mat.node_tree.nodes
    noise = next(n for n in nodes if n.type == 'TEX_NOISE')
    coords = nodes.new("ShaderNodeTexCoord")
    mat.node_tree.links.new(coords.outputs["Object"], noise.inputs["Vector"])
    noise.inputs["Scale"].default_value = 4.2
    noise.inputs["Detail"].default_value = 3
    ramp = next(n for n in nodes if n.type == 'VALTORGB').color_ramp
    ramp.elements.remove(ramp.elements[1])
    for i, (t, color) in enumerate(stops):
        e = ramp.elements.new(t) if i else ramp.elements[0]
        e.position, e.color = t, (*color, 1)
    return mat


def model(frame, sheet):
    # Axles and box dimensions from measurements.txt, not the longer tank on the sheet.
    cobalt = (.009, .05, .236)
    blue = material("paint", cobalt, .52, .19, .32)
    silver = material("steel", (.245, .24, .235), .72, .46, .38)
    iron = material("iron", (.097, .083, .072), .68, .4)
    dark = material("tank", (.049, .045, .044), .68, .32)
    rust = (.155, .051, .016)
    chip = (.034, .032, .03)
    chipped = weathered(blue, "chipped", [(.31,rust), (.365,chip), (.43,chip),
                                        (.46,cobalt), (.68,(.021,.069,.27))])
    oxidized = weathered(iron, "oxide", [(.33,rust), (.38,rust), (.43,chip),
                                          (.54,(.125,.111,.095)), (.68,(.21,.2,.18))])
    dust = weathered(iron, "road dust", [(.31,chip), (.47,(.082,.064,.048)),
                                         (.59,(.17,.105,.052)), (.67,(.24,.16,.085))])

    black = material("rubber", (.012, .009, .007))
    glass = material("glass", (.012, .021, .032), .22, .32)
    lamp = material("lamp", (.67, .61, .48))
    def part(mat, loc, dims, bevel=.12, axis=None):
        if axis is None:
            bpy.ops.mesh.primitive_cube_add(size=1)
        else:
            bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.5, depth=1)
        o = bpy.context.object
        o.data.transform(Matrix.Diagonal(Vector((*dims, 1))) @ Matrix.Scale(PX, 4))
        o.location = Vector(loc) * PX
        if axis == 'y':
            o.rotation_euler.x = math.pi / 2
        if axis == 'x':
            o.rotation_euler.y = math.pi / 2
        o.data.materials.append(mat)
        if bevel:
            m = o.modifiers.new("rolled edges", "BEVEL")
            if mat == blue or mat in (iron, silver, dust) or mat.name in ("roof","bonnet","crown","door"):
                o.data.materials.append(chipped if mat == blue or mat.name in ("roof","bonnet") else oxidized)
                m.material = 1
            m.width, m.segments = bevel * PX, 4
            o.modifiers.new("normals", "WEIGHTED_NORMAL")

    def disk(mat, loc, diameter, length, axis='z'):
        part(mat, loc, (diameter, diameter, length), min(.13, length*.23), axis)

    def paint(name, base, rect, gains, axes=(1,0)):
        # Project the selected plate from the orthographic drawing in local space.
        if name in bpy.data.materials:
            return bpy.data.materials[name]
        m = base.copy()
        m.name = name
        nt = m.node_tree
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.get('sheet.png')
        xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
        nt.links.new(nt.nodes.new('ShaderNodeTexCoord').outputs['Generated'],xyz.inputs[0])
        uv = nt.nodes.new('ShaderNodeCombineXYZ')
        x,y,w,h = rect
        for i,(a,b) in enumerate(((w/2001,x/2001),(-h/786,1-y/786))):
            n = nt.nodes.new('ShaderNodeMath')
            n.operation = 'MULTIPLY_ADD'
            n.inputs[1].default_value = a
            n.inputs[2].default_value = b
            nt.links.new(xyz.outputs[axes[i]],n.inputs[0])
            nt.links.new(n.outputs[0],uv.inputs[i])
        nt.links.new(uv.outputs[0],tex.inputs[0])
        mix = next(n for n in nt.nodes if n.type=='VECT_MATH')
        mul = nt.nodes.new('ShaderNodeVectorMath')
        mul.operation = 'MULTIPLY'
        nt.links.new(tex.outputs[0],mul.inputs[0])
        mul.inputs[1].default_value = gains
        nt.links.new(mul.outputs[0],mix.inputs[0])
        return m

    def pipe(mat,pts,r):
        curve = bpy.data.curves.new("pipe","CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth,curve.bevel_resolution = r*PX,2
        curve.use_fill_caps = True
        line = curve.splines.new("POLY")
        line.points.add(len(pts)-1)
        for v,p in zip(line.points,pts):
            v.co = (*[q*PX for q in p],1)
        curve.materials.append(mat)
        o = bpy.data.objects.new("pipe",curve)
        bpy.context.scene.collection.objects.link(o)

    def tube(loc,r,depth,axis):
        # Annular mouth, recessed black bore.
        verts,faces = [],[]
        for i,(radius,z) in enumerate([(r,0),(r,depth),(.74*r,depth),(.74*r,0)]):
            for j in range(24):
                a = math.pi*j/12
                x,y = radius*math.cos(a),radius*math.sin(a)
                p = (x,y,z) if axis=='z' else (x,z,-y)
                verts.append((Vector(loc)+Vector(p))*PX)
                k = i*24+j
                l = i*24+(j+1)%24
                if i:
                    faces.append((k-24,l-24,l,k))
        o = mesh_object("open pipe",verts,faces,silver if axis=='z' else iron,False)
        o.data.materials.append(black)
        for f in list(o.data.polygons)[48:]:
            f.material_index = 1
        disk(black,loc,r*1.6,.18,axis)

    def arch(s,front,y,torn=False):
        verts,faces = [],[]
        width = 5.9 if front else 6.1
        center = 7.35 if front else 10.9
        for j in range(9):
            x = s*(center+width*(j/8-.5))
            end = [0,.13,.28,.01,.54,.08,.44,.23,.05][j] if torn else 0
            for i in range(25):
                start = -1.48 if front or y<18 else -.91
                stop = 1.32 if front else (.91 if y<18 else 1.52-end)
                a = start+(stop-start)*i/24
                r = (6.18 if front else 6.05)-.36*(j/4-1)**6
                verts.append(Vector((x,y+r*math.sin(a),4.7+r*math.cos(a)))*PX)
                k = len(verts)-1
                if i and j:
                    face = (k-26,k-1,k,k-25)
                    faces.append(face if s>0 else face[::-1])
        o = mesh_object("mudguard",verts,faces,blue if front else silver)
        o.data.materials.append(chipped if front else oxidized)
        m = o.modifiers.new("lip","SOLIDIFY")
        m.thickness = .85*PX
        m.offset = .35
        m.material_offset_rim = 1
        m = o.modifiers.new("wear","BEVEL")
        m.width,m.segments,m.material = .19*PX,2,1

    wheels = M.Mesh()
    for s in [-1, 1]:
        for col, x, y in [(289, 7, -22), (905, 10.9, 13.5), (1122, 10.9, 23)]:
            M.wheel(wheels, sheet, (col, 355), 74, x*s*16, 41, y*16, frame*.24, 20, tread=(.043, .032, .024))
    wheels.c = [c*.48 for c in wheels.c]
    rolling = wheels.out("rolling", Matrix.Scale(PX/16, 4))
    # Advance half a tread pitch around each axle without moving the hubs.
    if frame:
        verts = rolling.data.vertices
        v = np.empty((len(verts), 3), np.float32)
        verts.foreach_get("co", v.ravel())
        for y in (-22, 13.5, 23):
            mask = abs(v[:, 1]-16*y) <= 74.1
            center = np.array([16*y, 74])
            a = math.pi/20
            c, t = math.cos(a), math.sin(a)
            v[mask, 1:] = (v[mask, 1:]-center) @ [[c,t],[-t,c]] + center
        verts.foreach_set("co", v.ravel())
        rolling.data.update()
    if STEP != "block":

        faded = material("faded",(.029,.091,.282),.7,.21,.32)
        navy = material("replacement",(.008,.042,.192),.66,.22)
        bare = material("scuffed",(.236,.185,.159),.82,.33,.45)
        crown = material("lid steel",(.226,.224,.22),.8,.34,.34)
        plates = material("wall",(.113,.109,.106),.78,.37,.37)
        door = material("ochre",(.44,.192,.029),.74,.24,.39)
        bonnet,roof = blue,faded
        canvas = paint("canvas",iron,(602,504,61,200),(.65,.69,.69),(1,2))
        leather = material("belts",(.105,.046,.019))
        oil = material("spill",(.013,.009,.007),.36,.22)
        copper = material("rust",(.158,.063,.023),.73,.25)
    else:
        crown = silver
    part(dark,(0,0,5.8),(13,57,4),.7)
    part(iron,(0,1,8),(17,55,1))
    part(blue,(0,-23,11),(10.7,13,7),.85)
    part(blue,(0,-13.7,12.6),(13.75,8.6,10),1)
    part(blue,(0,-4.4,12),(18.6,11,10),.8)
    part(glass,(0,-4,18.6),(18.2,10,6.45),.6)
    part(blue,(0,-4,22.2),(20,10.7,1.7),.63)
    part(dark,(0,13.6,14),(19,20.6,13),1.45)
    part(crown,(0,13.6,20),(19.1,20.7,2.4),1)
    for y in (8,13.6,19.2):
        disk(iron,(0,y,21.55),3.29,.56)
    if STEP == "block":
        disk(dark,(0,27.7,9),6,11.8,'y')
    for s in (-1,1):
        arch(s,True,-22)
        arch(s,False,13.5)
        arch(s,False,23,s<0)
        part(dust,(8.3*s,-4.5,5),(3.5,19,3),.5)
    if STEP == "block":
        part(silver,(0,-32,7.6),(16.5,1.4,8.5))
        bpy.context.view_layer.update()
        return
    for s in (-1,1):
        for y,x in ((-22,7),(13.5,10.9),(23,10.9)):
            disk(dark,((x+2.12)*s,y,4.63),5.7,.41,'x')
            disk(oxidized,((x+2.4)*s,y,4.63),4.7,.27,'x')
            disk(iron,((x+2.62)*s,y,4.63),2.46,.46,'x')
        part(blue,(s*8.7,-5,7.79),(2.22,21,1.57),.4)
        part(blue,(s*8.7,3,11.6),(1.54,3.4,8.7),.35)
        part(blue,(s*6.95,-14.2,13.82),(.56,6.3,5.55))
        for y in (-16.5,-10.3):
            disk(oxidized,(5.64*s,y,18.02),.55,.27)
        part(blue,(s*8.13,25.82,9),(3.58,4.6,2.1),.48)
    part(blue,(0,1.97,16.32),(18,2.3,9.74),.61)
    part(blue,(0,1.53,21.79),(19,2.9,1.64),.52)
    # Sheet steel lips on the bonnet, windscreen frame and repaired deck.
    for s in (-1,1):
        part(blue,(5.18*s,-22.96,13.31),(1.64,12.42,2.68),.57)
        part(blue,(9.22*s,-4.03,20.98),(1.17,10.47,1.37),.32)
        part(blue,(s*8.54,4.32,9.5),(3.65,6.21,1.94),.47)
        part(blue,(s*6.32,25.77,9.34),(5.46,4.91,2.78),.42)
        part(blue,(s*7.87,20.63,21.22),(3.55,2.09,.34),.14)
        for y in (-24.54,-18.39):
            part(chipped,(s*5.34,y,14.58),(.81,1.8,.27))
        for y in (-16.6,-11):
            part(chipped,(s*6.38,y,17.92),(.87,1.85,.21))
        for y,x in ((-22,7),(13.5,10.9),(23,10.9)):
            for a in np.arange(6)*math.pi/3:
                disk(iron,((x+2.62)*s,y+1.9*math.cos(a),4.63+1.9*math.sin(a)),.53,.32,'x')
    part(blue,(0,-9.18,21.15),(18,.7,1.26))
    part(blue,(0,-9.57,16.6),(18,.9,1.45))
    part(blue,(0,-28.98,14.27),(10.37,1.51,1.54),.53)
    part(blue,(0,-16.75,17.95),(12.77,1.8,.34))
    for x in (-4.66,4.66):
        part(chipped,(x,-16.78,18.11),(1.3,1.48,.26))
    for s in (-1,1):
        # Blue chassis runners below the replacement tank and cab.
        part(blue,(s*9.15,-4.73,6.47),(2.5,20.5,2.5),.44)
        part(blue,(s*9.53,13.52,10.94),(1.95,19.77,1.54),.32)
        part(blue,(s*9.48,4.12,15.56),(1.48,1.67,10.13),.29)
        part(blue,(s*8.39,4.24,21.1),(3.63,1.7,.51),.17)
        part(blue,(s*7.94,23.92,15.81),(2.4,1.12,9.47),.34)
        part(blue,(s*7.02,-20.22,10.94),(5.74,5.6,1.33),.64)
        part(blue,(s*7.16,-26.96,10.57),(4.76,3,1.62),.76)
        for y in (4.06,20.6):
            disk(iron,(s*8.59,y,21.46),.72,.23)
    part(blue,(0,-9.68,22.45),(20.24,2.58,1.1),.43)
    part(blue,(0,2.16,22.82),(20.13,2.93,.8),.32)
    part(blue,(0,-17.68,16.66),(14.04,2.67,2.23),.54)
    for s in (-1,1):
        part(blue,(s*9.89,-3.87,22.25),(1.58,12.7,1.28),.46)
        part(blue,(s*8.21,24.26,14.73),(2.26,1.52,9.21),.42)
        part(blue,(s*9.72,23.01,15.11),(1.38,1.69,8.61),.27)
        part(blue,(s*10.06,-4.32,8.51),(1.92,13.26,1.55),.38)
        part(blue,(s*8.85,-22.48,10.98),(3.06,7.61,1.31),.63)
        part(blue,(s*5.35,-23.38,14.35),(1.74,11.39,1.3),.45)
        for y in (3,-9.48):
            disk(oxidized,(s*9.28,y,23.27),.57,.25)
    # Overlapping cowling, bonnet and cab roof.
    part(bonnet,(0,-23,14.55),(10.22,11.6,.44),.18)
    part(navy,(0,-13.4,17.67),(13.5,8.7,.56),.15)
    part(navy,(0,-4,23.04),(19.35,9.93,.45),.2)
    part(roof,(-2,-4.4,23.29),(11.7,7.3,.23),.09)
    for i in range(5):
        disk(oxidized,(4+i*.76,-7.2,23.47),.84,3.6+i%2*.6,'y')
    for x in (-7.4,3.5):
        for y in (-7.4,-2):
            disk(iron,(x,y,23.47),.69,.29)
    disk(canvas,(0,-.44,24.45),3.55,14.5,'x')
    for s in (-1,1):
        disk(leather,(s*4.87,-.44,24.45),3.94,1.2,'x')
        part(copper,(s*4.87,-1.72,26.18),(1.55,1.22,.46))
        pipe(leather,[(s*7.32,-.44+.09*a*math.cos(a),24.45+.09*a*math.sin(a))
                      for a in np.arange(0,18,.27)],.17)
        part(blue,(s*9,-4.4,12.15),(1.2,10.7,7.8),.4)
        part(door if s>0 else navy,(s*9.65,-4.5,12.1),(.37,8.28,6.98),.17)
        part(iron,(s*9.83,-7,10.37),(.3,2.6,1.66))
        part(silver,(s*10,-2,14.3),(.4,2.1,.46))
        for y in (-8.75,.4):
            part(blue,(s*8.96,y,18.57),(.91,1,6.6))
        for z in (10,13):
            part(copper,(s*9.94,-8.48,z),(.5,.72,1.23))
        pipe(silver,[(9*s,-8,16),(11.12*s,-9.5,17),(11.12*s,-9.6,18)],.23)
        part(silver,(s*11.12,-9.6,18.65),(1.67,.62,2.85),.27)
        for z in (4.3,6.45,8):
            part(oxidized,(9.5*s,-4,z),(2,8.8,.6))
        for z in (12,13.2,14.4,15.6):
            part(dark,(7.19*s,-13.7,z),(.28,5,.48))
        disk(iron,(7.22*s,-28.74,10.62),3.4,1.67,'y')
        disk(lamp,(7.22*s,-29.64,10.62),2.64,.47,'y')
    part(blue,(0,-9.15,19.02),(.67,.55,5.76))
    for x in np.arange(-8.2,0,1.26):
        part(silver,(x,-9.93,19.04),(.33,.37,4.7))
    for z in (17,18.23,19.46,20.69):
        part(silver,(-4.4,-9.98,z),(8,.33,.29))
    tube((-10.48,.6,12.5),.88,11.6,'z')
    disk(oxidized,(-10.48,.6,12),2,9)
    # Radiator behind a bent tubular guard.
    part(black,(0,-29.52,10),(9,.6,8),.29)
    for z in range(7,14):
        part(iron,(0,-29.94,z),(8.5,.46,.37))
    for s in (-1,1):
        pipe(silver,[(s*8.6,-31.6,3.7),(s*8.6,-31.6,10.3),(s*8,-31.6,11.4),
                     (s*6.9,-31.6,11.75),(s*4,-31.6,11.75)],.67)
        pipe(silver,[(s*4,-32.28,3.55),(s*4,-32.28,12.4),(s*4,-31.7,13),
                     (s*4,-29.5,13)],.64)
        part(iron,(4*s,-30.1,5),(1.42,4,1.44))
    for z,dip in ((4.9,0),(8.2,1.24),(11.75,.47)):
        pipe(silver,[(-8 if z<10 else -4,-31.6,z),(-3.8,-31.6,z),(.63,-31.4,z-dip),
                     (4,-31.6,z),(8 if z<10 else 4.15,-31.6,z)],.58)

    # Patches and flaked edges in truck coordinates. Keep the exposed primer
    # just outside the rubbed steel, with one ragged edge facing into the paint.
    def skin(mat, points, thickness=0):
        o = mesh_object("patch",[Vector(p)*PX for p in points],
                        [tuple(range(len(points)))],mat,False)
        if thickness:
            mod = o.modifiers.new("fold","SOLIDIFY")
            mod.thickness = thickness*PX
            mod.offset = 0

    rng = np.random.default_rng(4917)
    def scrape(origin, along, across, finish=bare, under=copper):
        a,b,c = map(Vector,(origin,along,across))
        n = b.cross(c).normalized()
        if n.dot(Vector((a.x,0,1))) < 0:
            n.negate()
        edge = [(0,0),(.43,.06),(.58,-.04),(.91,.09),(1,.23)]
        for i in range(11,0,-1):
            edge.append((i/12+rng.uniform(-.036,.036),rng.uniform(.09,1.14)*min(1,i/3,(12-i)/3+.3)))
        for mat,k,h in ((under,1,0),(finish,.77,.026)):
            pts = [a+b*(.5+(u-.5)*k)+c*v*k+n*h for u,v in edge]
            skin(mat,pts)

    # Bent corner on the replacement roof and the mismatched engine covers.
    def panel(mat,z,path):
        skin(mat,[(x,y,z+lift) for x,y,lift in path],.13)
    panel(blue,23.54,[(-9.3,-9.89,0),(-2.2,-9.89,0),(-2.2,-7,.05),
                     (-3,-6.52,0),(-3.7,-6.97,.32),(-4,-6.18,.42),(-9.3,-6.45,0)])
    panel(faded,18.22,[(-6.2,-16.13,0),(-1,-16.13,0),(-1,-10.1,0),(-6.2,-10.1,0)])
    panel(blue,18.22,[(-.53,-16.13,0),(6,-16.13,0),(6,-10.1,0),(-.53,-10.1,0)])
    panel(navy,14.96,[(-4.63,-28.67,0),(4.63,-28.67,0),(4.63,-24.58,.03),
                       (1,-24.58,0),(-1.4,-23.99,.17),(-1.8,-24.5,0),(-4.63,-24.5,0)])
    for x,y,z,w,h in [(-9.2,-9.86,23.68,5,2.3),(-2,-8,23.46,4.8,2.3),
                      (5,-10.88,23.03,4.4,2),(-6,-16,18.33,4.3,2.75),
                      (2,-16,18.33,4,1.9),(-4.6,-28.6,15.08,6,2.4),
                      (1,-23.9,14.83,3.6,2.1),(-7,1.49,23.25,5,1.9)]:
        scrape((x,y,z),(w,0,0),(0,h,0))
    for s in (-1,1):
        scrape((s*10.25,-8,22.94),(0,6,0),(-s*1.24,0,0))
        scrape((s*9.86,-3,15.51),(0,-s*3.8,0),(0,0,-2.4))
        scrape((s*9.88,-7.85,9),(0,6.2,0),(0,0,2.24),oxidized)
        scrape((s*10.63,-8,9.31),(0,7,0),(-s*1.41,0,0))
        scrape((s*5.88,-27,15.03),(0,4.4,0),(-s*1.85,0,0))
        scrape((s*9.98,-25,11.66),(0,5.8,0),(-s*2,0,0))
        for y in (6.6,16.9):
            scrape((s*9.75,y,19.3),(0,1.59,0),(0,0,-5.3),copper,oxidized)
        scrape((s*9.48,7.6,21.23),(0,5.9,0),(-s*1.6,0,0),oxidized)
    # Rust streaks across the steps and scratched access panels.
    for s in (-1,1):
        scrape((s*10.44,-7,7.62),(0,6.2,0),(0,0,-1.61),dust,iron)
        scrape((s*10.45,-1,7.61),(0,3.6,0),(0,0,-2.25),oxidized)
        scrape((s*10.24,23.4,18.8),(0,-1.25,0),(0,0,-5.7),copper,iron)
        scrape((s*10.19,4.9,19.9),(0,-1.32,0),(0,0,-3.9),bare,iron)
        scrape((s*9.42,-9.87,23.04),(0,3.7,0),(-s*.98,0,0),oxidized)
        for x,y,z in ((5.56,-10.83,18.42),(4.15,-27.76,15.2),(8.6,-9.74,23.31)):
            disk(oxidized,(x*s,y,z),.68,.36)
    for x,y,z,w,h in [(-3.9,-24.92,15.12,2.8,-1.14),(-3.8,-18.4,14.82,1.5,-3.8),
                      (-.8,-15.89,18.34,-1.62,3.1),(3,-10.24,18.32,2.73,-1.49),
                      (-6.3,-3.26,23.46,3.34,-1.79),(-9.2,-6.84,23.68,1.82,-2.19),
                      (2.2,-10.86,23.05,-3.71,1.16),(6.96,3.41,23.26,2.74,-2.22)]:
        scrape((x,y,z),(w,0,0),(0,h,0),bare,iron)
    # Folded seam on the tank. Oil pools at the collars before draining
    # over the rolled steel edge, with a different spill path at each lid.
    part(iron,(0,16.55,21.21),(17.45,.27,.07),.02)
    part(plates,(0,5.48,21.21),(17.2,.16,.05),.02)
    for s in (-1,1):
        scrape((s*8.66,20.69,21.25),(-s*3.7,0,0),(0,2.21,0),oxidized,plates)
        scrape((s*8.45,4.67,21.25),(-s*3.22,0,0),(0,1.33,0),iron,plates)
        for y in (5.8,20.6):
            disk(oxidized,(s*6.42,y,21.29),.74,.22)

    for i,y in enumerate((8,13.6,19.2)):
        disk(oil,(0,y,21.28),3.89,.19)
        disk(silver,(0,y,21.94),2.93,.35)
        part(iron,(0,y,22.21),(1.72,.43,.33))
        side = -1 if i!=1 else 1
        drift = (-.93,1.23,-.57)[i]
        width = (1.19,1.72,.87)[i]
        pts = []
        for k in range(15):
            t = k/14
            mid = y+t*drift+.24*math.sin(k*.71+i)
            r = width*(1-.71*t)*rng.uniform(.58,1.31)
            pts.append((side*(.72+7.97*t),mid,r))
        for mat,scale,z in ((plates,1.52,21.256),(dark,1.14,21.27),(oil,.71,21.284)):
            skin(mat,[(x,b+r*scale,z) for x,b,r in pts]+
                     [(x,b-r*scale,z) for x,b,r in reversed(pts)])
        yy = pts[-1][1]
        pipe(oil,[(side*8.42,yy,21.21),(side*8.79,yy,21.4),
                  (side*9.88,yy+.12,21.4),(side*10.13,yy+.16,21.09),
                  (side*10.13,yy,19.96),(side*9.75,yy,19.63)],.21)
        scrape((side*9.77,yy-.47,19.98),(0,1.78,0),(0,0,-7.62),oil,dark)
        scrape((side*9.76,yy-.8,19.94),(0,.63,0),(0,0,-4.6),oil,iron)
    for s in (-1,1):
        for y,l,z,h in ((7.1,7,15.8,8.6),(14.42,7.37,15.35,9.6),(21,5.4,15.73,8.8)):
            part(plates if y<10 else iron,(s*9.52,y,z),(.4,l-.18,h),.05)
            for v in (-1,1):
                disk(copper,(s*9.76,y+v*(l/2-.65),z+h/2-.66),.55,.28,'x')
        part(blue,(s*9.91,20.63,15.6),(.58,1.52,10.5),.28)
        part(blue,(s*8.86,20.63,20.85),(2.35,2.14,.66))
        part(oxidized,(s*9.85,22.7,17.8),(.42,2.32,3.6))
        for z in (12,19.4):
            disk(iron,(10.24*s,20.63,z),.7,.32,'x')
    for i in range(3):
        pipe(black,[(-10.19-i*.17,13.5+(4.6-.69*i)*math.cos(t),15.62+(3.67-.71*i)*math.sin(t))
                    for t in np.linspace(0,math.pi*2,39)],.49)
    for y,z in ((13.5,18.34),(10.5,13.5),(16.5,13.5)):
        part(leather,(-10.87,y,z),(.45,1.27,2.5))
        disk(copper,(-11.12,y,z),.58,.27,'x')
    part(blue,(5.9,24,15.3),(1.78,.62,10),.26)
    for x,y,back in ((-10.15,5.8,False),(10.15,5.8,False),(-5.9,24.49,True)):
        for j in range(8):
            a = .52 if j%2 else -.93
            pipe(oxidized if j%2 else copper,[(x+.71*math.cos(t)*math.cos(a+back*1.57),
                          y+.71*math.cos(t)*math.sin(a+back*1.57),
                          11.45+j*1.14+.96*math.sin(t)) for t in np.linspace(0,2*math.pi,14)],.29)
    # Narrow painted retainers wrap the top edges of the salvage box.
    for s in (-1,1):
        part(blue,(s*9.34,13.58,20.64),(1.64,19.8,1.56),.28)
        part(blue,(s*6.75,24.86,10.98),(5.94,4.88,1.25),.25)
        part(blue,(s*8.34,24.59,15.36),(2.64,1.22,9.87),.32)
        for y in (6.13,18.28):
            disk(oxidized,(s*9.32,y,21.43),.65,.29)
        scrape((s*9.93,11.59,21.44),(0,3.86,0),(-s*1.12,0,0),bare,iron)
    part(blue,(0,3.68,20.64),(18.46,1.46,1.54),.28)
    for s in (-1,1):
        part(blue,(s*5.17,24.19,16.37),(1.34,1.23,8.78),.19)
        scrape((s*7.95,24.13,21.44),(-s*4.4,0,0),(0,-1.23,0),oxidized,iron)
        disk(oxidized,(s*5.2,24.82,19.44),.77,.29,'y')
    part(blue,(0,23.62,20.64),(18.46,1.4,1.54),.28)
    part(blue,(0,24.3,12.22),(15.77,1.06,1.83),.31)
    part(blue,(0,26.2,7.58),(20,5.5,3.61),.86)
    disk(dark,(0,26.72,9.5),6.77,5.67,'y')
    for y,r in ((26,7.44),(29.43,6.3)):
        disk(oxidized,(0,y,9.5),r,.72,'y')
    tube((0,29.56,9.5),2.51,4,'y')

    # Cut wheel wells through the chassis, deck and lower tank corners.
    bpy.context.view_layer.update()
    panels=[o for o in bpy.context.scene.objects if o.name.startswith("Cube")]
    for x,y in ((7,-22),(10.9,13.5),(10.9,23)):
        for s in (-1,1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=4.68*PX,depth=5.3*PX,
                location=Vector((s*x,y,4.625))*PX,rotation=(0,math.pi/2,0))
            tool=bpy.context.object
            for o in panels:
                dx,dy,dz=np.abs(np.array(o.location-tool.location))/PX-np.array(o.dimensions)/(2*PX)
                if dx>2.65 or max(dy,dz)>4.68: continue
                cut=o.modifiers.new("wheel well","BOOLEAN")
                cut.operation,cut.object="DIFFERENCE",tool
                o.modifiers.move(len(o.modifiers)-1,0)
                with bpy.context.temp_override(object=o):
                    bpy.ops.object.modifier_apply(modifier=cut.name)
            bpy.data.objects.remove(tool,do_unlink=True)
    bpy.context.view_layer.update()

def draw(preview, frame=0):
    sc = reset()
    sheet = M.Sheet(NAME)
    dirs = [0, 4, 8, 6, 12] if preview else range(16)
    if STEP == "preview":
        dirs = [6,12,14,8]
    w, h = CELL
    ax, ay = ANCHOR
    rows = 1
    for f in range(rows):
        M.place(lambda: model(frame, sheet), [(math.pi-d*math.pi/8, ground(j*w+ax, f*h+ay+7))
                                         for j, d in enumerate(dirs)])
    if STEP == "block":
        grey = material("grey",(.25,.25,.25))
        for o in sc.objects:
            if o.type == 'MESH':
                for i in range(len(o.data.materials)):
                    o.data.materials[i] = grey
    else:
        mesh_object("ground", [(-20,-50,0),(200,-50,0),(200,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc, len(dirs)*w, rows*h, 4)
    if STEP == "block":
        render(sc, NAME+"_block.png", 4, True)
        pixels = load(os.path.join(OUT, NAME+"_block.png"),1,1,1)
        level = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
        pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
        tiles = []
        for j,d in enumerate(dirs):
            u = level.u
            f = u(u(level.tab("MOBD")[MOBD]+704+4*d)+4)
            x,y,_,im = struct.unpack_from("<iiII",level.d,f)
            a,b,raw,*_ = level.sprite(im)
            src = np.frombuffer(raw,np.uint8).reshape(b,a)
            bg = np.full((h,w,3),187)
            bg[ay-y:ay-y+b,ax-x:ax-x+a] = np.where(src[...,None]>0,pal[src],187)
            orig = bg.repeat(4,0).repeat(4,1)
            tile = pixels[:,j*w*4:(j+1)*w*4]
            over = orig*(1-tile[:,:,3:4]/510.)+tile[:,:,2::-1]*.5
            tiles.append(np.hstack((orig,over)).astype(np.uint8))
        rgb = np.vstack(tiles)
        path = os.path.join(OUT, NAME+"_outline.png")
        K.png(path,rgb.shape[1],len(rgb),rgb.tobytes())
        subprocess.run(["sips","-s","format","jpeg",path,"--out",DESIGN+"outline.jpg"],check=True)
        return
    render(sc, NAME + ("_preview.png" if preview else "_row%d.png" % frame), 5 if preview else 8, True)
    if preview:
        px = load(os.path.join(OUT, NAME+"_preview.png"),1.12,1.15,1.35)
        rgb = (px[:,:,2::-1]+(1-px[:,:,3:4]/255)*np.array([207,174,127])).clip(0,255).astype(np.uint8)
        K.png(os.path.join(OUT, NAME+"_proof.png"),rgb.shape[1],len(rgb),rgb.tobytes())
        m = (px[:,:,4]>128)&(px[:,:,3]>242)
        print("blue",px[:,:,2::-1][m].mean(0),"mask",m.sum()/(px[:,:,3]>242).sum())



def pack():
    p = Pack()
    sheet = np.vstack([load(os.path.join(OUT, NAME+"_row%d.png"%f), vivid=1.12, contrast=1.15, blue=1.35) for f in (0,1)])
    for t, f in TABLES:
        for d in range(16):
            p.add(NAME, MOBD, t+4*d, d, f, sheet, d, f, CELL, ANCHOR)
    p.save(NAME)
    import bob; bob.restore(NAME)    # the second picture stands higher


if STEP in ("block", "preview", "render", "pack","finish"):
    from common import *
    import vehicles as M
    from hdpack import Pack, load
    if STEP == "pack":
        pack()
    elif STEP in ("block","preview"):
        draw(True)
    else:
        for frame in (0,1):
            draw(False,frame)
        if STEP == "finish":
            pack()


def compare(reference):
    level = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    palette = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1], np.uint8)
    u = level.u
    base = level.tab("MOBD")[MOBD]
    records = {}
    if not reference:
        data = open(K.R+"bin/HD/oil_tanker.hds", "rb").read()
        magic, ver, scale, count, team = struct.unpack_from("<4s4I", data)
        assert (magic, ver, scale, count) == (b'KHDS', 1, 4, 32)
        for j in range(count):
            entry = struct.unpack_from("<4I4iI", data, 20+j*36)
            records[entry[:4]] = entry[4:]
    used = set()
    pairs = {}
    for d in range(16):
        for t, f in TABLES:
            tab = u(base+t+4*d)
            assert u(tab+(8 if t == 704 else 12)) == (0 if t == 704 else 0xffffffff)
            frame = u(tab+4+4*f)
            ox, oy, _, image = struct.unpack_from("<iiII", level.d, frame)
            w, h, pixels, flags, _ = level.sprite(image)
            src = np.frombuffer(pixels, np.uint8).reshape(h,w)
            bg = 185 if reference else [207, 174, 127]
            original = np.where((src>0)[..., None], palette[src], bg).astype(np.uint8)
            pair = [(-4*ox, -4*oy, original.repeat(4,0).repeat(4,1))]
            if not reference:
                key = K.raw_hash(level,image)[2], w, h, flags&1
                used.add(key)
                x, y, a, b, pos = records[key]
                raw = np.frombuffer(data, np.uint8, a*b*5, pos)
                rgba = raw[:4*a*b].reshape(b,a,4)
                mask = raw[4*a*b:].reshape(b,a)
                opaque = rgba[:,:,3] > 200
                ratio = (mask[opaque]>128).mean()
                assert ratio > .08
                rgb = rgba[:,:,2::-1] + np.outer(255-rgba[:,:,3], np.array(bg)/255).reshape(b,a,3)
                pair.append((x-4*ox, y-4*oy, np.minimum(255, rgb).astype(np.uint8)))
                if f:
                    assert abs(pair[1][0]-pairs[d,0][1][0]) < 9
                    assert abs(pair[1][1]-pairs[d,0][1][1]) < 9
            pairs[d,f] = pair
    assert used == set(records)
    if reference:
        canvas = np.full((1280,1280,3), 185, np.uint8)
        for j,d in enumerate(list(range(16))+[4,6,8,12]):
            x,y,img = pairs[d,j//16][0]
            x += (j%4)*320+160
            y += (j//4)*256+116
            canvas[y:y+len(img),x:x+img.shape[1]] = img
        K.png(DESIGN+"original.png",1280,1280,canvas.tobytes())
        return
    rows = [[0,1,7,8], [9,15,6], [2,10,14], [3,4], [5,11], [12,13], [0,16,8,24]]
    canvas = np.empty((1600,1600,3), np.uint8)
    canvas[:] = bg
    top = 0
    for row in rows:
        cells = [pairs[k%16,k//16] for k in row]
        low = min(y for p in cells for x,y,img in p)
        high = max(y+len(img) for p in cells for x,y,img in p)
        widths = [max(x+img.shape[1] for x,y,img in p)-min(x for x,y,img in p) for p in cells]
        gap = (1600-2*sum(widths))//(3*len(row))
        print(row, widths, gap, high-low)
        assert gap >= 0
        left = gap
        for p,width in zip(cells,widths):
            for x,y,img in p:
                x += left-min(i for i,j,k in p)
                y += top+3-low
                canvas[y:y+len(img),x:x+img.shape[1]] = img
                left += width+gap
            left += gap
        top += high-low+6
    assert top <= 1600
    path = K.R+"art/prototype/out/oil_tanker_check.png"
    K.png(path,1600,top,canvas[:top].tobytes())
    subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                    "--out",DESIGN+"check.jpg"], check=True)


if STEP in ("reference", "check"):
    compare(STEP == "reference")


def gallery():
    out = K.R+"art/prototype/out/oil_tanker_"
    sand = (207,174,127)
    def blank(h,w):
        return np.full((h,w,3),sand,np.uint8)
    def jpg(array, name):
        path = out+name+".png"
        K.png(path,array.shape[1],len(array),array.tobytes())
        subprocess.run(["sips","-s","format","jpeg","-s","formatOptions","96",path,
                        "--out",DESIGN+name+".jpg"],check=True)
    def read(path):
        bmp = out+"temp.bmp"
        subprocess.run(["sips","-s","format","bmp",path,"--out",bmp],check=True,stdout=subprocess.DEVNULL)
        b = open(bmp,"rb").read()
        w,h = struct.unpack_from("<ii",b,18)
        a = np.frombuffer(b,np.uint8,abs(w*h)*3,54).reshape(abs(h),w,3)[:,:,::-1]
        return a if h<0 else a[::-1]
    def half(a):
        return a.reshape(len(a)//2,2,a.shape[1]//2,2,3).mean((1,3)).astype(np.uint8)
    def packrow(path):
        data = open(path,"rb").read()
        cells = []
        ratios = []
        for i in range(16):
            x,y,w,h,at = struct.unpack_from("<4iI",data,36+i*36)
            p = np.frombuffer(data,np.uint8,w*h*5,at)
            rgba = p[:w*h*4].reshape(h,w,4)
            ratios.append((p[w*h*4:].reshape(h,w)[rgba[:,:,3]>242]>128).mean())
            rgb = rgba[:,:,2::-1]+(1-rgba[:,:,3:4]/255)*sand
            tile = blank(280,336)
            x += 152-origins[i][0]*4
            y += 132-origins[i][1]*4
            tile[y:y+h,x:x+w] = rgb.clip(0,255)
            cells.append(tile)
        print(path,"mask",np.mean(ratios))
        return cells
    l = K.L(K.R+"bin/LEVELS/640/SPRITES.LVL")
    if STEP.startswith("fleet"):
        data = open(K.R+"bin/HD/anaconda_tank.hds","rb").read()
        entries = [struct.unpack_from("<4I4iI",data,20+36*i)
                   for i in range(struct.unpack_from("<I",data,12)[0])]
        index = {e[:4]:e[4:] for e in entries}
        row = blank(320,1536)
        for j,d in enumerate((6,12,14,8)):
            x,y = j*384+172,152
            for t in (1088,960):
                f = l.u(l.u(l.tab("MOBD")[77]+t+4*d)+4)
                ox,oy,_,im = struct.unpack_from("<iiII",l.d,f)
                w,h,v = K.raw_hash(l,im)
                dx,dy,w,h,at = index[v,w,h,l.u(im+4)&1]
                a = np.frombuffer(data,np.uint8,w*h*4,at).reshape(h,w,4)
                left,top = x+dx-4*ox,y+dy-4*oy
                dest = row[top:top+h,left:left+w]
                dest[:] = np.minimum(255,a[:,:,2::-1]+dest*(1-a[:,:,3:]/255))
                if t==1088:
                    u,v = struct.unpack_from("<ii",l.d,l.u(f+24)+4)
                    x,y = x+u//64,y+v//64
        view = half(np.vstack((row,read(out+"proof.png"))))
        K.png(out+STEP+".png",view.shape[1],len(view),view.tobytes())
        return
    pal = np.array(K.mapitem(K.L(K.R+"bin/LEVELS/640/SURV_01.LVL"))[1])
    origins,original = [],[]
    for d in range(16):
        f = l.u(l.u(l.tab("MOBD")[MOBD]+704+4*d)+4)
        x,y,_,im = struct.unpack_from("<iiII",l.d,f)
        origins.append((x,y))
        a,b,raw,*_ = l.sprite(im)
        src = np.frombuffer(raw,np.uint8).reshape(b,a)
        tile = blank(70,84)
        tile[33-y:33-y+b,38-x:38-x+a] = np.where(src[...,None]>0,pal[src],sand)
        original.append(tile.repeat(4,0).repeat(4,1))
    old,new = packrow(out+"pass1.hds"),packrow(K.R+"bin/HD/oil_tanker.hds")
    goal = read(DESIGN+"gameview.png")
    result = blank(1280,2880)
    result[:1024,:1536] = goal
    for j,d in enumerate((6,12,14,8)):
        x,y = 1536+j%2*672,j//2*560
        result[y:y+560,x:x+672] = new[d].repeat(2,0).repeat(2,1)
    for j,row in enumerate((old,new)):
        result[1024:1164,80+j*720:752+j*720] = np.hstack([half(row[d]) for d in (6,12,14,8)])
    jpg(result[:1164],"wasteland")
    jpg(np.vstack([np.hstack([half(row[d]) for d in range(0,16,2)]) for row in (original,old,new)]),"directions")
    comparison = blank(1600,3200)
    for j,path in enumerate((out+"pass1.jpg",DESIGN+"check.jpg")):
        page = read(path)
        comparison[:len(page),j*1600:j*1600+1600] = page
    jpg(half(comparison),"revision")


if STEP == "gallery" or STEP.startswith("fleet"):
    gallery()
