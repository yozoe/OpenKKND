"""Shared helpers for the HD art prototype (run inside Blender)."""
import bpy, math, os
import numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
ELEV = math.radians(50)            # camera elevation above the horizon
SE, CE = math.sin(ELEV), math.cos(ELEV)
PX = 0.1                           # one original game pixel in Blender units
METER = 17.5 * PX                  # soldier metre -> Blender units


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        pr.compute_device_type = "METAL"
        pr.get_devices()
        for d in pr.devices:
            d.use = True
        sc.cycles.device = "GPU"
    except Exception as e:
        print("GPU unavailable:", e)
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("w")
    sc.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.60, 0.68, 0.85, 1)
    bg.inputs[1].default_value = 0.55
    sun(Vector((0.50, -0.16, -0.85)), 4.4, (1.0, 0.90, 0.76), 1.5)
    sun(Vector((-0.2, 0.8, -0.55)), 0.7, (0.9, 0.93, 1.0), 40)
    return sc


def sun(direction, energy, color, angle):
    l = bpy.data.lights.new("sun", "SUN")
    l.energy, l.color, l.angle = energy, color, math.radians(angle)
    o = bpy.data.objects.new("sun", l)
    o.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)


def short_shadows():
    """For infantry, after reset(): a steeper main light, so that shadows are half as long."""
    main = max((o for o in bpy.data.objects if o.type == "LIGHT"), key=lambda o: o.data.energy)
    main.rotation_euler = Vector((0.28, -0.09, -0.95)).to_track_quat("-Z", "Y").to_euler()


def ground(sx, sy, z=0.0):
    """Screen position in original pixels (y down) + height -> world position."""
    return Vector((sx * PX, (-sy * PX - z * CE) / SE, z))


def camera(sc, w, h, scale):
    """Orthographic camera framing screen rect (0,0)-(w,h), in original pixels."""
    c = bpy.data.cameras.new("cam")
    c.type = "ORTHO"
    c.ortho_scale = max(w, h) * PX
    c.clip_end = 1000
    o = bpy.data.objects.new("cam", c)
    o.location = ground(w / 2, h / 2) + Vector((0, -CE, SE)) * 200
    o.rotation_euler = (math.pi / 2 - ELEV, 0, 0)
    sc.collection.objects.link(o)
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = int(w * scale), int(h * scale)
    sc.render.resolution_percentage = 100


def render(sc, name, samples, transparent=False):
    import time; t0 = time.time()
    sc.cycles.samples = samples
    sc.cycles.max_bounces = 3
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.render.film_transparent = transparent
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA" if transparent else "RGB"
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("render seconds", round(time.time() - t0, 1), flush=True)


def material(name, color, rough=0.7, metal=0.0, var=0.25, scale=6.0, bump=0.15):
    """Principled material with noise driven colour variation and bump."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = 6
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = 0.3, 0.7
    r.color_ramp.elements[0].color = (*[c * (1 - var) for c in color], 1)
    r.color_ramp.elements[1].color = (*[min(1, c * (1 + var)) for c in color], 1)
    nt.links.new(n.outputs[0], r.inputs[0])
    # darken crevices so the sprite still reads at game scale
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 0.35
    ao.samples = 2
    g = nt.nodes.new("ShaderNodeGamma")
    g.inputs["Gamma"].default_value = 1.8
    mx = nt.nodes.new("ShaderNodeVectorMath")
    mx.operation = "MULTIPLY"
    nt.links.new(ao.outputs["Color"], g.inputs[0])
    nt.links.new(r.outputs[0], mx.inputs[0])
    nt.links.new(g.outputs[0], mx.inputs[1])
    nt.links.new(mx.outputs[0], b.inputs["Base Color"])
    if bump:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        nt.links.new(n.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs[0], b.inputs["Normal"])
    return m


def mesh_object(name, verts, faces, mat=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if mat:
        me.materials.append(mat)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o
