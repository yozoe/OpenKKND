"""Survivors oil truck. Queued Blender steps: preview, render, pack.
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


def stained_shell(steel):
    """Project oil rings and irregular runs from the three filler necks onto the crown."""
    if "crown" in bpy.data.materials:
        return bpy.data.materials["crown"]
    mat = steel.copy()
    mat.name = "crown"
    y, x = np.mgrid[-10.525:10.525:256j, -9.825:9.825:256j]
    rng = np.random.default_rng(49)
    oil = np.zeros_like(x)
    def stain(cx, cy, w, h):
        r = ((x-cx)/w)**2 + ((y-cy)/h)**2
        np.maximum(oil, np.clip(1.55-r, 0, 1), out=oil)
    for cy, side, length in [(-5.7, -1, 6), (0, 1, 9), (5.7, -1, 4)]:
        stain(0, cy, 2.82, 2.82)
        for t in np.arange(2, length, .24):
            stain(side*t, cy+.32*np.sin(2*t)+rng.normal(0,.22),
                  .65, rng.uniform(.35,1.35)*(1.25-t/12))
        for _ in range(14):
            stain(side*rng.uniform(2, length+1), cy+rng.normal(0,1.3),
                  rng.uniform(.1,.48), rng.uniform(.12,.44))
    im = bpy.data.images.new("oil residue", 256, 256, float_buffer=True)
    rgba = np.ones((256, 256, 4), np.float32)
    rgba[:,:,:3] -= oil[:,:,None]*[.82,.87,.89]
    im.pixels.foreach_set(rgba.ravel())
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = im
    tex.extension = 'EXTEND'
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"], tex.inputs[0])
    color = nt.nodes["Principled BSDF"].inputs["Base Color"]
    mul = nt.nodes.new("ShaderNodeVectorMath")
    mul.operation = 'MULTIPLY'
    nt.links.new(color.links[0].from_socket, mul.inputs[0])
    nt.links.new(tex.outputs[0], mul.inputs[1])
    nt.links.new(mul.outputs[0], color)
    return mat


def model(frame, sheet):
    # Side drawing x=158..1400, ground at 416. Broaden track to match original.
    cobalt = (.006, .075, .34)
    blue = material("paint", cobalt, .52, .19, .32)
    silver = material("steel", (.153, .145, .14), .72, .46, .38)
    iron = material("iron", (.097, .083, .072), .68, .4)
    dark = material("tank", (.049, .045, .044), .68, .32)
    rust = (.155, .051, .016)
    chip = (.034, .032, .03)
    chipped = weathered(blue, "chipped", [(.31,rust), (.365,chip), (.43,chip),
                                        (.46,cobalt), (.68,(.01,.095,.41))])
    oxidized = weathered(iron, "oxide", [(.33,rust), (.38,rust), (.43,chip),
                                          (.54,(.125,.111,.095)), (.68,(.21,.2,.18))])
    dust = weathered(iron, "road dust", [(.31,chip), (.47,(.082,.064,.048)),
                                         (.59,(.17,.105,.052)), (.67,(.24,.16,.085))])
    crown = stained_shell(silver)
    black = material("rubber", (.018, .014, .012))
    glass = material("glass", (.012, .021, .032), .22, .32)
    lamp = material("lamp", (.85, .75, .51))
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
            if mat == blue or mat in (iron, silver, crown, dust):
                o.data.materials.append(chipped if mat == blue else oxidized)
                m.material = 1
            m.width, m.segments = bevel * PX, 4
            o.modifiers.new("normals", "WEIGHTED_NORMAL")

    def disk(mat, loc, diameter, length, axis='z'):
        part(mat, loc, (diameter, diameter, length), min(.13, length*.23), axis)

    wheels = M.Mesh()
    for s in [-1, 1]:
        for col, x, y in [(345, 7, -23), (1042, 10.9, 13.5), (1215, 10.9, 23)]:
            M.wheel(wheels, sheet, (col, 341), 74, x*s*16, 41, y*16, frame*.24, 20, tread=(.078, .054, .034))
    rolling = wheels.out("rolling", Matrix.Scale(PX/16, 4))
    # Advance half a tread pitch around each axle without moving the hubs.
    if frame:
        verts = rolling.data.vertices
        v = np.empty((len(verts), 3), np.float32)
        verts.foreach_get("co", v.ravel())
        for y in (-23, 13.5, 23):
            mask = abs(v[:, 1]-16*y) <= 74.1
            center = np.array([16*y, 74])
            a = math.pi/20
            c, t = math.cos(a), math.sin(a)
            v[mask, 1:] = (v[mask, 1:]-center) @ [[c,t],[-t,c]] + center
        verts.foreach_set("co", v.ravel())
        rolling.data.update()
    part(dark, (0, 0, 6), (14, 59, 4), .55)
    part(iron, (0, 1, 8), (17, 58, 1))
    part(blue, (0, -21, 11), (10, 17, 7.6), 1.05)
    part(blue, (0, -11.4, 11.45), (13, 5.4, 7.1), .8)
    part(blue, (0, -3.8, 13), (18.6, 10, 10), .7)
    part(glass, (0, -4, 16.7), (18.8, 10.1, 3.7), .5)
    part(blue, (0, -3.8, 19), (20, 10.3, 2.2), .96)
    part(blue, (0, -3.8, 20), (16, 8, .36))
    for x in (-4.5, 4.5):
        part(glass, (x, -9.24, 16.74), (8.4, .67, 3.51), .3)
    part(blue, (0, -21, 14.81), (5.6, 15.1, .31))
    for y in (-26, -16):
        part(iron, (0, y, 14.99), (8.6, .19, .12))
    part(blue, (0, -9.6, 17), (.5, .4, 3.6))
    part(silver, (0, -29.5, 10), (10.4, 2, 10), .9)
    part(black, (0, -30.49, 10), (8.7, .25, 8.4))
    for x in range(-4, 5):
        part(iron, (x, -30.7, 10), (.34, .38, 8))
    part(silver, (0, -32, 4.5), (19, 2, 1.9), .4)
    for z in (6, 9):
        disk(silver, (0, -32.6, z), .82, 17, 'x')
    # Rounded upper half and dark lower shell, two straps and three filler caps.
    part(dark, (0, 17.4, 13.15), (19.6, 21, 10), 2.8)
    part(crown, (0, 17.4, 16.25), (19.65, 21.05, 6.6), 2.95)
    part(dark, (0, 17.4, 13.4), (19.7, 21.1, 5.5), 1.2)
    for y in (11.7, 17.4, 23.1):
        disk(oxidized, (0, y, 19.7), 5, .62)
        disk(silver, (0, y, 20.24), 4.25, .62)
        part(iron, (0, y, 20.65), (2.4, .5, .35))
    for y in (14.5, 20.3):
        part(oxidized, (0, y, 19.56), (14, .36, .19))
    part(dust, (0, 29, 7), (25, 3, 2), .55)
    for y, diam, mat in [(29, 6, dark), (31, 5, iron), (32.6, 4.5, silver), (33.2, 3.4, black)]:
        disk(mat, (0, y, 8.2), diam, 1 if y > 32 else 2.5, 'y')
    for s in (-1, 1):
        part(blue, (7.6*s, -23, 10), (5.7, 11, 2.6), 1.16)
        for y, angle in [(-28, .55), (-18, -.55)]:
            part(blue, (7.6*s, y, 8.4), (5.65, 1.35, 4.5), .59)
            bpy.context.object.rotation_euler.x = angle
        disk(iron, (7.5*s, -28.45, 10), 2.6, .8, 'y')
        disk(lamp, (7.5*s, -28.95, 10), 2, .45, 'y')
        disk(silver, (4.7*s, -32.5, 8), .95, 8)
        disk(silver, (4.7*s, -31.35, 12), .95, 3, 'y')
        for z in [10, 11, 12, 13]:
            part(iron, (5*s, -17, z), (.25, 5.5, .4))
        for y in (-8.6, -.3):
            part(blue, (9.12*s, y, 16.6), (.95, 1, 4.3))
        part(silver, (9.5*s, -1.8, 14), (.42, 1.8, .39))
        disk(iron, (9.7*s, -9.6, 12), 1.65, 14)
        disk(silver, (9.7*s, -9.6, 19.5), 1, 5.5)
        disk(black, (9.7*s, -9.6, 22.28), .74, .12)
        disk(black, (7.45*s, 3.75, 13.4), 8.8, 3.7, 'x')
        disk(iron, (9.35*s, 3.75, 13.4), 4.7, .6, 'x')
        disk(dark, (9.7*s, 3.75, 13.4), 3, .45, 'x')
        part(dust, (8*s, -4, 5.2), (3.6, 19, 3.4), .75)
        for z in (4, 6, 8):
            part(silver, (9.6*s, -4, z), (1.5, 5.4, .45))
        for y in (12.8, 22):
            part(blue, (9.8*s, y, 13.45), (.6, 1.2, 7.7))
        for y in (13.4, 23.3):
            part(silver, (10.95*s, y, 9.93), (6.2, 9.65, 1.55), .75)
        for y in (8.4, 28.35):
            part(dust, (11*s, y, 7.5), (6, 1, 5), .35)
        for y in (16.2, 19.1):
            disk(silver, (10.25*s, y, 14), .41, 8.6)
        for z in (11, 13, 15, 17):
            disk(silver, (10.26*s, 17.65, z), .36, 3, 'y')


def draw(preview):
    sc = reset()
    sheet = M.Sheet(NAME)
    dirs = [0, 2, 4, 6, 8] if preview else range(16)
    w, h = CELL
    ax, ay = ANCHOR
    rows = 1 if preview else 2
    for f in range(rows):
        M.place(lambda: model(f, sheet), [(math.pi-d*math.pi/8, ground(j*w+ax, f*h+ay+7))
                                         for j, d in enumerate(dirs)])
    mesh_object("ground", [(-20,-50,0),(200,-50,0),(200,20,0),(-20,20,0)],
                [(0,1,2,3)]).is_shadow_catcher = True
    camera(sc, len(dirs)*w, rows*h, 4)
    render(sc, NAME + ("_preview.png" if preview else "_sheet.png"), 5 if preview else 20, True)


def pack():
    p = Pack()
    sheet = load(os.path.join(OUT, NAME+"_sheet.png"), vivid=1.12, contrast=1.15, blue=1.35)
    for t, f in TABLES:
        for d in range(16):
            p.add(NAME, MOBD, t+4*d, d, f, sheet, d, f, CELL, ANCHOR)
    p.save(NAME)


if STEP in ("preview", "render", "pack"):
    from common import *
    import vehicles as M
    from hdpack import Pack, load
    if STEP == "pack":
        pack()
    else:
        draw(STEP == "preview")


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
