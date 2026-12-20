"""
THE LAST CITY - character sample renderer (Blender 4.2, headless, CPU).

Run:
  blender -b -P scripts/make_samples.py -- --out renders --width 1920 --height 1080 --samples 64

Builds simple toon-style versions of Adam, Mia and The AI from primitives and
renders: lineup, Adam close-up, Mia close-up, AI close-up.
These are look-dev samples, not final production models.
"""
import argparse
import math
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--out", default="renders")
p.add_argument("--width", type=int, default=1920)
p.add_argument("--height", type=int, default=1080)
p.add_argument("--samples", type=int, default=64)
args = p.parse_args(argv)

os.makedirs(args.out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def lin(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def mat(name, hexstr, emit=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    if emit:
        n = nt.nodes.new("ShaderNodeEmission")
        n.inputs["Color"].default_value = lin(hexstr)
        n.inputs["Strength"].default_value = emit
    else:
        n = nt.nodes.new("ShaderNodeBsdfDiffuse")
        n.inputs["Color"].default_value = lin(hexstr)
    nt.links.new(n.outputs[0], out.inputs["Surface"])
    return m


def part(kind, loc, scale, material, parent, **kw):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=kw.get("r", 0.5), segments=48, ring_count=24)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(radius1=kw["r1"], radius2=kw["r2"], depth=kw["d"], vertices=48)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(radius=kw["r"], depth=kw["d"], vertices=32)
    elif kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=kw["R"], minor_radius=kw["r"], major_segments=64, minor_segments=12)
    obj = bpy.context.active_object
    if kind != "cube":
        bpy.ops.object.shade_smooth()
    obj.parent = parent
    obj.location = loc
    obj.scale = scale
    if "rot" in kw:
        obj.rotation_euler = kw["rot"]
    obj.data.materials.append(material)
    return obj


SKIN = mat("skin", "#f6d3b3")
SKIN_DARK = mat("neck", "#f2c9a5")
WHITE = mat("white", "#ffffff")
MOUTH = mat("mouth", "#a5655a")


def human(name, x, jacket, trim, hair, eye, long_hair):
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.location = (x, 0, 0)
    jm, tm, hm, em = mat(name + "_j", jacket), mat(name + "_t", trim, emit=2.0), mat(name + "_h", hair), mat(name + "_e", eye)
    part("cone", (0, 0, 0.8), (1, 1, 1), jm, root, r1=0.7, r2=0.55, d=1.6)
    part("cube", (0, -0.66, 0.85), (0.07, 0.02, 1.45), tm, root)
    part("cyl", (0, 0, 1.75), (1, 1, 1), SKIN_DARK, root, r=0.15, d=0.3)
    part("sphere", (0, 0, 2.2), (1, 1, 1.1), SKIN, root, r=0.5)
    part("sphere", (0, 0.1, 2.28), (1.04, 1.0, 1.12), hm, root, r=0.54)
    if long_hair:
        part("sphere", (0, 0.22, 1.95), (1.05, 0.8, 1.6), hm, root, r=0.5)
    else:
        part("sphere", (-0.28, -0.3, 2.62), (1.0, 0.7, 0.6), hm, root, r=0.3)
    for k in (-1, 1):
        part("sphere", (k * 0.18, -0.44, 2.17), (1, 0.5, 1.25), WHITE, root, r=0.095)
        part("sphere", (k * 0.18, -0.47, 2.16), (1, 0.5, 1.2), em, root, r=0.06)
    part("cube", (0, -0.5, 1.95), (0.16, 0.02, 0.03), MOUTH, root)
    return root


def the_ai(x):
    root = bpy.data.objects.new("AI", None)
    scene.collection.objects.link(root)
    root.location = (x, 0, 0)
    body, neck, head = mat("ai_b", "#cfd9ee"), mat("ai_n", "#b9c7e6"), mat("ai_h", "#e8f1ff")
    glow = mat("ai_glow", "#7ee7ff", emit=6.0)
    part("cone", (0, 0, 0.8), (1, 1, 1), body, root, r1=0.7, r2=0.55, d=1.6)
    part("sphere", (0, -0.64, 1.1), (1, 0.5, 1), glow, root, r=0.1)
    part("cyl", (0, 0, 1.75), (1, 1, 1), neck, root, r=0.15, d=0.3)
    part("sphere", (0, 0, 2.2), (1, 1, 1.2), head, root, r=0.46)
    part("cube", (0, -0.44, 2.2), (0.7, 0.1, 0.12), glow, root)
    part("torus", (0, 0.35, 2.25), (1, 1, 1), glow, root, R=0.85, r=0.03, rot=(math.pi / 2, 0, 0))
    return root


human("Adam", -2.5, "#2a2f45", "#7ee7ff", "#14172b", "#3d7bff", False)
human("Mia", 0.0, "#dfe7f5", "#2fd0b5", "#6b2a4f", "#2fb38a", True)
the_ai(2.5)

bpy.ops.mesh.primitive_circle_add(radius=6, fill_type="NGON", location=(0, 0, 0))
floor = bpy.context.active_object
floor.data.materials.append(mat("floor", "#0b1230"))

world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = lin("#1b2a5e")
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
scene.world = world

bpy.ops.object.light_add(type="SUN", location=(4, -6, 8))
sun = bpy.context.active_object
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
sun.data.energy = 3.5
bpy.ops.object.light_add(type="AREA", location=(-4, -6, 4))
fill = bpy.context.active_object
fill.data.energy = 300
fill.data.color = (0.5, 0.8, 1.0)

bpy.ops.object.camera_add()
cam = bpy.context.active_object
scene.camera = cam

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.render.resolution_x = args.width
scene.render.resolution_y = args.height
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"

scene.render.use_freestyle = True
vl = bpy.context.view_layer
vl.use_freestyle = True
if not vl.freestyle_settings.linesets:
    bpy.ops.scene.freestyle_lineset_add()
ls = vl.freestyle_settings.linesets[0]
if ls.linestyle is None:
    ls.linestyle = bpy.data.linestyles.new("InkLine")
ls.linestyle.thickness = 2.5 * args.width / 1920
ls.linestyle.color = (0.02, 0.03, 0.1)

shots = [
    ("01_lineup", (0, -12, 1.9), 50),
    ("02_adam", (-2.5, -7.0, 2.12), 85),
    ("03_mia", (0, -7.0, 2.12), 85),
    ("04_the_ai", (2.5, -7.0, 2.12), 85),
]
for name, loc, lens in shots:
    cam.location = loc
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam.data.lens = lens
    scene.render.filepath = os.path.join(args.out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
