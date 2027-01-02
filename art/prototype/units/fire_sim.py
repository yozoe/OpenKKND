"""Fire as a gas simulation: the jet of the flamethrowers and the explosions. Runs in Blender:
    python3 art/queue/blender.py -b -P art/prototype/units/fire_sim.py -- jet|explosion|shell|building|small|scattered [draft]
The frames go to art/prototype/out/fire/<kind>/; fire_pack.py makes the pictures of the game from them.
explosion is that of a vehicle. Drawings: art/design/{flame_jet,vehicle_explosion,shell_explosion,building_explosion,small_explosion,scattered_explosion}/sheet.png
"""
import bpy, json, math, os, random, sys
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
args = sys.argv[sys.argv.index("--") + 1:]
kind, draft = args[0], "draft" in args
out = os.path.join(ROOT, "art/prototype/out/fire", kind)
os.makedirs(out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = random.Random(7)
jet = kind == "jet"
DUST, EARTH, SOOT, GREY = (.95, .78, .57), (.66, .46, .30), (.12, .105, .095), (.62, .53, .44)     # colours of smoke
# The other explosions. size and middle of the box; wind: pushes what rises to the right; fire: how fast fuel burns; view: width of the picture,
# what it looks at, its pixels; frames: one for each picture of the original
OTHER = {
    "shell": dict(box=(7.0, 4.6, 4.6), at=(.7, .1, 2.25), wind=5, fire=1.15, smoke=1.2, soot=GREY, view=(7.2, (.7, 0, 1.5), 560),
                  frames=(2, 3, 5, 7, 9, 11, 14, 17, 21, 26, 32, 40), dissolve=34),
    "small": dict(box=(6.0, 4.0, 4.6), at=(.7, .1, 2.25), wind=5, fire=.62, smoke=2.6, soot=SOOT, view=(6.2, (.7, 0, 1.5), 560),
                  frames=(2, 3, 5, 7, 9, 12, 15, 18, 21, 25, 30, 37), dissolve=40),
    "scattered": dict(box=(8.6, 4.8, 5.6), at=(.7, .1, 2.75), wind=6, fire=.5, smoke=3, soot=SOOT, view=(8.8, (.6, 0, 1.5), 640),
                      frames=(2, 3, 5, 7, 9, 12, 15, 18, 21, 24, 28, 32, 37, 43, 50, 58), dissolve=42),
    "building": dict(box=(9.0, 5.4, 9.0), at=(.9, .1, 4.45), wind=4.5, fire=.5, smoke=3.5, soot=SOOT, view=(9.4, (.9, 0, 3.4), 860),
                     frames=(3, 5, 8, 11, 14, 17, 20, 24, 28, 32, 36, 41, 47, 54, 62, 72), dissolve=60),
}
other = OTHER.get(kind)
LAST = 84 if jet else other["frames"][-1] + 1 if other else 64
scene.frame_start, scene.frame_end = 1, LAST
scene.render.fps = 30


def cube(name, size, at):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


domain = cube("domain", *((other["box"], other["at"]) if other else ((6.4, 2.0, 2.2), (3.0, 0, .25)) if jet else ((6.0, 4.6, 5.6), (.4, .1, 2.75))))
m = domain.modifiers.new("fluid", "FLUID")
m.fluid_type = "DOMAIN"
d = m.domain_settings
d.domain_type = "GAS"
d.resolution_max = 96 if draft else 160
d.cache_directory = os.path.join(out, "cache")
d.cache_type = "ALL"
d.cache_frame_start, d.cache_frame_end = 1, LAST
d.use_adaptive_domain = False
d.vorticity = .25 if jet else .5
d.burning_rate = .25 if jet else .62
d.cfl_condition = 3
d.timesteps_max = 8
d.flame_smoke = .5 if jet else 5
d.flame_vorticity = .6 if jet else 1.6
d.flame_max_temp, d.flame_ignition = (2.2, 1.2) if jet else (2.6, 1.4)
d.use_dissolve_smoke = jet
d.dissolve_speed = 22 if jet else 60
d.use_dissolve_smoke_log = False
d.gravity = (0, 0, -3) if jet else (0, 0, -9.8)
d.alpha = .4 if jet else 1.0
d.beta = 1.0 if jet else 1.7
d.time_scale = 1.0
if not jet: d.use_collision_border_bottom = True
if other:
    d.resolution_max = (96 if draft else 176) if kind != "building" else (112 if draft else 208)
    d.burning_rate, d.flame_smoke, d.flame_smoke_color = other["fire"], other["smoke"], other["soot"]
    d.use_dissolve_smoke, d.dissolve_speed, d.use_dissolve_smoke_log = True, other["dissolve"], True
    d.gravity = (-other["wind"], 0, -9.8)


def source(at, radius, velocity, fuel, frames=None, rough=.35, dust=None, density=1.1):
    """A lump of burning fuel, or of dust in the given colour; frames: when it gives off gas"""
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=at)
    o = bpy.context.object
    o.visible_camera = o.visible_diffuse = o.visible_glossy = o.visible_transmission = o.visible_volume_scatter = o.visible_shadow = False
    for v in o.data.vertices: v.co *= 1 + rng.uniform(-rough, rough)
    f = o.modifiers.new("fluid", "FLUID")
    f.fluid_type = "FLOW"
    s = f.flow_settings
    s.flow_type, s.flow_behavior = "FIRE" if jet else "BOTH", "INFLOW"
    s.fuel_amount, s.density, s.temperature = fuel, .8 if jet else 1.1, 1.5
    s.surface_distance = .6
    if other:
        s.smoke_color = dust or other["soot"]
        if dust: s.flow_type, s.density, s.temperature = "SMOKE", density, .15
        elif kind == "shell": s.density = .5
    s.use_initial_velocity = True
    s.velocity_coord = velocity
    if frames:
        for at_frame, on in ((1, frames[0] <= 1), (frames[0], True), (frames[1], False)):
            s.use_inflow = on
            s.keyframe_insert("use_inflow", frame=at_frame)
    return o, s


if jet:
    o, s = source((.12, 0, 0), .09, (48, 0, .1), 2.5, rough=.1)
    for f in range(1, LAST + 1, 2):    # the nozzle trembles: the jet tears into tongues
        s.velocity_coord = (48 + rng.uniform(-7, 7), rng.uniform(-1.5, 1.5), .2 + rng.uniform(-1.5, 1.5))
        s.keyframe_insert("velocity_coord", frame=f)
        s.fuel_amount = rng.uniform(1.8, 3.2)
        s.keyframe_insert("fuel_amount", frame=f)
elif kind == "shell":       # dry and hard; fire_pack.py adds the earth that is thrown up
    source((0, 0, .2), .24, (3, 0, 13), 2.8, (1, 4))
    source((.15, 0, .2), .2, (17, -1, 9), 2.6, (1, 4))
    source((-.15, 0, .2), .18, (-12, 0, 7), 2.4, (1, 4))
    source((.1, -.1, .2), .17, (9, -5, 2), 2.2, (1, 3))
    source((-.1, 0, .2), .15, (-5, 2, 12), 2.2, (2, 4))
    for side in (-1, 1): source((.25 * side, 0, .14), .2, (12 * side, -2, 2), 0, (1, 5), dust=DUST, density=.9)
elif kind == "small":       # a pop to one side that falls apart into two flames
    source((0, 0, .25), .27, (10, 0, 5), 3.0, (1, 5))
    source((.25, .05, .3), .22, (15, .5, 8), 2.8, (2, 6))
    source((-.3, -.05, .2), .2, (-9, -.5, 3.5), 2.5, (2, 6))
elif kind == "scattered":   # runs over the ground to both sides
    source((-.1, 0, .2), .3, (-3, 0, 7), 3.0, (1, 5))
    source((.3, 0, .18), .26, (17, -1, 2), 3.0, (1, 6))
    source((-.4, .1, .18), .26, (-13, .5, 2.5), 3.0, (1, 5))
    source((-.9, .1, .25), .3, (1, 0, 17), 3.0, (3, 9))        # the flames climb highest at the left,
    source((1.7, .1, .2), .26, (5, 0, 12), 2.8, (6, 11))       # a second time at the right
    source((.55, 0, .2), .24, (4, 1, 9), 2.6, (5, 9))
    source((.1, -.3, .15), .22, (-3, -6, 2), 2.4, (3, 7))
    for i in range(8):
        side = 1 if i % 2 else -1
        source((side * rng.uniform(.4, .9), rng.uniform(-.6, .1), .1), .18, (side * rng.uniform(9, 17), rng.uniform(-5, 1), rng.uniform(.6, 2.5)), 0, (1, 6 + i % 3), dust=(DUST, EARTH)[i % 3 == 0], density=1.1)
elif kind == "building":    # several blasts one after another, in a wave of masonry dust
    for x, y, size, up, lean, when, until in ((-.95, .1, .28, 14, 0, 1, 7), (.1, .15, .36, 22, 1, 2, 10), (.95, -.1, .32, 17, 2, 4, 11), (-.5, -.2, .26, 20, 0, 7, 13),
                                              (.6, .2, .34, 29, 3, 9, 16), (-.8, .2, .24, 15, 0, 12, 17), (1.15, .1, .24, 14, 4, 12, 17)):
        source((x, y, .3), size, (lean, rng.uniform(-1, 1), up), 3.0, (when, until))
    for i in range(14):
        a = i * math.tau / 14
        source((1.3 * math.cos(a), .7 * math.sin(a), .14), rng.uniform(.16, .24), (rng.uniform(5, 9) * math.cos(a), rng.uniform(4, 7) * math.sin(a), rng.uniform(.8, 2.5)), 0,
               (1, 12 + i % 7), dust=DUST, density=rng.uniform(.8, 1.5))
else:
    source((0, 0, .32), .46, (1.5, -.3, 11), 3.2, (1, 6))
    for angle, reach, up, size, when in ((.35, 17, 3, .26, 1), (2.7, 13, 2.5, .25, 1), (4.3, 13, 2, .22, 2), (5.5, 16, 4, .22, 2), (1.6, 10, 7, .22, 3)):
        source((.3 * math.cos(angle), .3 * math.sin(angle), .25), size, (reach * .8 * math.cos(angle), reach * .6 * math.sin(angle), up), 2.4, (when, when + 4))
    source((.35, .1, .7), .3, (5, .6, 14), 3.0, (4, 10))      # ammunition a moment later, to one side
    source((-.3, -.1, .5), .22, (-4, -.5, 9), 2.6, (7, 12))

# ----- material
mat = bpy.data.materials.new("fire")
mat.use_nodes = True
n, l = mat.node_tree.nodes, mat.node_tree.links
n.clear()
output = n.new("ShaderNodeOutputMaterial")
volume = n.new("ShaderNodeVolumePrincipled")
volume.inputs["Color"].default_value = (.055, .047, .042, 1) if jet else (.16, .135, .115, 1)
volume.inputs["Anisotropy"].default_value = .2
volume.inputs["Density"].default_value = 1
density = n.new("ShaderNodeAttribute"); density.attribute_name = "density"
if other:       # each source has its own colour of smoke; the grid is multiplied with the density
    tint = n.new("ShaderNodeAttribute"); tint.attribute_name = "color"
    l.new(tint.outputs["Color"], volume.inputs["Color"])
flame = n.new("ShaderNodeAttribute"); flame.attribute_name = "flame"
thick = n.new("ShaderNodeMath"); thick.operation = "MULTIPLY"; thick.inputs[1].default_value = 7 if jet else 5
l.new(density.outputs["Fac"], thick.inputs[0])
veil = n.new("ShaderNodeMath"); veil.operation = "MULTIPLY_ADD"; veil.inputs[1].default_value = 9 if jet else 5    # flames hide what is behind them
l.new(flame.outputs["Fac"], veil.inputs[0]); l.new(thick.outputs[0], veil.inputs[2])
l.new(veil.outputs[0], volume.inputs["Density"])
volume.inputs["Density Attribute"].default_value = ""
ramp = n.new("ShaderNodeValToRGB")
e = ramp.color_ramp.elements
e[0].position, e[0].color = .04, (0, 0, 0, 1)
e[1].position, e[1].color = 1, (1, .78, .36, 1)
for p, c in ((.18, (.35, .02, .002, 1)), (.42, (1, .13, .008, 1)), (.7, (1, .38, .04, 1))): e.new(p).color = c
l.new(flame.outputs["Fac"], ramp.inputs[0])
power = n.new("ShaderNodeMath"); power.operation = "POWER"; power.inputs[1].default_value = 1.6
l.new(flame.outputs["Fac"], power.inputs[0])
glow = n.new("ShaderNodeMath"); glow.operation = "MULTIPLY"; glow.inputs[1].default_value = 22 if jet else 32
l.new(power.outputs[0], glow.inputs[0])
l.new(ramp.outputs[0], volume.inputs["Emission Color"])
l.new(glow.outputs[0], volume.inputs["Emission Strength"])
l.new(volume.outputs[0], output.inputs["Volume"])
domain.data.materials.append(mat)

# ----- camera and light: orthographic, 50 degrees above the ground; the jet from straight above its side
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
scene.collection.objects.link(camera)
scene.camera = camera
camera.data.type = "ORTHO"
if other:
    camera.data.ortho_scale, middle, pixels = other["view"]
    aim, tilt = Vector(middle), math.radians(40)
    scene.render.resolution_x = scene.render.resolution_y = pixels
    # where the explosion stands in the picture, for fire_pack.py
    json.dump({"x": pixels * (.5 - middle[0] / camera.data.ortho_scale), "y": pixels * (.5 + middle[2] * math.sin(tilt) / camera.data.ortho_scale), "draft": draft}, open(os.path.join(out, "place.json"), "w"))
elif jet:
    camera.data.ortho_scale = 6.2
    aim, tilt = Vector((3.0, 0, .35)), math.radians(70)
    scene.render.resolution_x, scene.render.resolution_y = 640, 256
else:
    camera.data.ortho_scale = 6.2
    aim, tilt = Vector((.4, 0, 1.8)), math.radians(40)
    scene.render.resolution_x = scene.render.resolution_y = 560
camera.rotation_euler = (tilt, 0, 0)
camera.location = aim + Vector((0, -math.sin(tilt), math.cos(tilt))) * 20
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy, sun.rotation_euler = 5, (math.radians(35), math.radians(-40), 0)
scene.collection.objects.link(sun)
world = bpy.data.worlds.new("world")
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (.5, .52, .6, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = .7

scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
try:
    prefs.compute_device_type = "METAL"
    prefs.get_devices()
    for dev in prefs.devices: dev.use = dev.type == "METAL"
    scene.cycles.device = "GPU"
except Exception as problem: print("no GPU:", problem)
scene.cycles.samples = 24 if draft else 96
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 1
scene.render.film_transparent = True
scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Standard"
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"

bpy.context.view_layer.objects.active = domain
domain.select_set(True)
print("bake", bpy.ops.fluid.bake_all())
# thrown pieces: they fly as stones do
if kind in ("scattered", "building"):
    stone = bpy.data.materials.new("stone")
    stone.use_nodes = True
    stone.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*((.11, .058, .028) if kind != "building" else (.07, .058, .048)), 1)
    stone.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 1
    for i in range({"scattered": 12, "building": 26}[kind]):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=rng.uniform(.035, .085))
        o = bpy.context.object
        o.data.materials.append(stone)
        for v in o.data.vertices: v.co = Vector((v.co.x * 1.5, v.co.y, v.co.z * .8)) * rng.uniform(.6, 1.3)
        a, flat, up = rng.uniform(0, math.tau), rng.uniform(.8, 3.4), rng.uniform(5, 8.5) * (1.35 if kind == "building" else .75 if kind == "scattered" else 1)
        from_x, turn, start = rng.uniform(-1.3, 1.3), rng.uniform(-9, 9), rng.choice((1, 1, 3)) if kind != "building" else rng.choice((1, 3, 7))
        for f in range(1, LAST + 1):
            t = max(0, f - start) / 30 * 1.25
            z = .1 + up * t - 9.8 * t * t / 2
            o.location = (from_x + math.cos(a) * flat * t, math.sin(a) * flat * .7 * t, max(z, .02))
            o.rotation_euler = (turn * t, turn * .7 * t, a)
            o.hide_render = f <= start or z < 0
            o.keyframe_insert("location", frame=f); o.keyframe_insert("rotation_euler", frame=f); o.keyframe_insert("hide_render", frame=f)
frames = other["frames"] if other else range(37, 85, 6 if draft else 2) if jet else ((2, 4, 7, 10, 13, 16, 18, 20, 22, 25, 30, 37, 46))
for i, f in enumerate(frames):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(out, f"{i:02d}.png")
    bpy.ops.render.render(write_still=True)
