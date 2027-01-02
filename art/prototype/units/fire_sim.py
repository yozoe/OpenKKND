"""Fire as a gas simulation: the jet of the flamethrowers and the explosion of vehicles. Runs in Blender:
    python3 art/queue/blender.py -b -P art/prototype/units/fire_sim.py -- explosion|jet [draft]
The frames go to art/prototype/out/fire/<kind>/; fire_pack.py makes the pictures of the game from them.
Drawings: art/design/vehicle_explosion/sheet.png, art/design/flame_jet/sheet.png
"""
import bpy, math, os, random, sys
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
LAST = 84 if jet else 64
scene.frame_start, scene.frame_end = 1, LAST
scene.render.fps = 30


def cube(name, size, at):
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    o = bpy.context.object
    o.name, o.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return o


domain = cube("domain", (6.4, 2.0, 2.2) if jet else (6.0, 4.6, 5.6), (3.0, 0, .25) if jet else (.4, .1, 2.75))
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


def source(at, radius, velocity, fuel, frames=None, rough=.35):
    """A lump of burning fuel; frames: when it gives off gas"""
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
if jet:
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
frames = range(37, 85, 6 if draft else 2) if jet else ((2, 4, 7, 10, 13, 16, 18, 20, 22, 25, 30, 37, 46))
for i, f in enumerate(frames):
    scene.frame_set(f)
    scene.render.filepath = os.path.join(out, f"{i:02d}.png")
    bpy.ops.render.render(write_still=True)
