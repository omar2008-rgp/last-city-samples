"""
THE LAST CITY - character sample renderer v2 (Blender 4.2, headless, CPU).

Run:
  blender -b -P scripts/make_samples.py -- --out renders --width 1920 --height 1080 --samples 64

v2 changes: smooth organic bodies (full figure with arms, legs, shoes), shaped
jaw/chin, layered anime eyes with highlights, hair built from a cap plus
strands, city backdrop with lit windows, rim lighting, depth of field,
Freestyle outlines created with an explicit line style.

Renders: 01_lineup, 02_adam, 03_mia, 04_the_ai
"""
import argparse
import math
import os
import random
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
p = argparse.ArgumentParser()
p.add_argument("--out", default="renders")
p.add_argument("--width", type=int, default=1080)
p.add_argument("--height", type=int, default=1920)
p.add_argument("--samples", type=int, default=64)
p.add_argument("--only", default=None,
               help="render a single shot instead of all of them (see scripts/list_shots.py for the names)")
args = p.parse_args(argv)

os.makedirs(args.out, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def lin(hexstr):
    h = hexstr.lstrip("#")
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return (r ** 2.2, g ** 2.2, b ** 2.2, 1.0)


def mat(name, hexstr, emit=0.0, rough=0.55, flat=0.3):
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
        n = nt.nodes.new("ShaderNodeBsdfPrincipled")
        n.inputs["Base Color"].default_value = lin(hexstr)
        n.inputs["Roughness"].default_value = rough
        n.inputs["Emission Color"].default_value = lin(hexstr)
        n.inputs["Emission Strength"].default_value = flat
    nt.links.new(n.outputs[0], out.inputs["Surface"])
    return m


def adopt(obj, loc, scale, material, parent, rot=(0, 0, 0), sub=0):
    obj.parent = parent
    obj.location = loc
    obj.scale = scale
    obj.rotation_euler = rot
    obj.data.materials.append(material)
    bpy.ops.object.shade_smooth()
    if sub:
        m = obj.modifiers.new("sub", "SUBSURF")
        m.levels = sub
        m.render_levels = sub
    return obj


def part(kind, loc, scale, material, parent, rot=(0, 0, 0), sub=0, **kw):
    if kind == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=kw.get("r", 1.0), segments=40, ring_count=24)
    elif kind == "cone":
        bpy.ops.mesh.primitive_cone_add(radius1=kw["r1"], radius2=kw["r2"], depth=kw["d"], vertices=40)
    elif kind == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(radius=kw["r"], depth=kw["d"], vertices=32)
    elif kind == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1)
    elif kind == "torus":
        bpy.ops.mesh.primitive_torus_add(major_radius=kw["R"], minor_radius=kw["r"], major_segments=64, minor_segments=14)
    return adopt(bpy.context.active_object, loc, scale, material, parent, rot, sub)


def head_shape(parent, material, loc, r=0.5, scale=(1.0, 0.95, 1.1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=32)
    obj = bpy.context.active_object
    for v in obj.data.vertices:
        t = max(0.0, -v.co.z / r)
        v.co.x *= 1 - 0.38 * t ** 1.3
        v.co.y *= 1 - 0.25 * t
        if v.co.z < 0:
            v.co.z *= 1.08
    return adopt(obj, loc, scale, material, parent)


def hair_cap(parent, material, loc, scale, r, front_cut, back_cut, side_cut=0.0):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=48, ring_count=32)
    obj = bpy.context.active_object
    bm = bmesh.new()
    bm.from_mesh(obj.data)

    def zcut(v):
        c = front_cut if v.co.y < -0.1 * r else back_cut
        if abs(v.co.x) > 0.75 * r and v.co.y < 0.35 * r:
            c = max(c, side_cut * r)
        return c

    kill = [v for v in bm.verts if v.co.z < zcut(v)]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    adopt(obj, loc, scale, material, parent)
    sol = obj.modifiers.new("solid", "SOLIDIFY")
    sol.thickness = 0.02
    return obj


def lock(parent, material, x, y, top_z, base, length, rot=(0, 0, 0), up=False):
    """Tapered hair lock: wide at the root, pointed tip. Hangs down (or sticks up)."""
    if up:
        return part("cone", (x, y, top_z + length / 2), (1.0, 0.6, 1.0), material, parent, rot=rot, r1=base, r2=0.0, d=length)
    return part("cone", (x, y, top_z - length / 2), (1.0, 0.6, 1.0), material, parent, rot=rot, r1=0.0, r2=base, d=length)


def fringe(parent, material, hairline_z, side=0.0, count=7):
    """Short swept bangs above the brows; longer locks only over the temples."""
    for i in range(count):
        t = i / (count - 1) * 2 - 1
        a = t * 1.05
        x = 0.5 * math.sin(a)
        y = -0.5 * math.cos(a) * 0.93 - 0.01
        edge = abs(t) ** 2
        length = 0.13 + 0.3 * edge
        lock(parent, material, x + side * 0.04, y, hairline_z + 0.03, 0.095, length, rot=(0.18, 0.0, -a * 0.5 + side * 0.25))


SKIN = mat("skin", "#f6d3b3", rough=0.6, flat=0.35)
SKIN_SHADE = mat("skin_shade", "#e9b995")
WHITE = mat("white", "#ffffff", emit=1.0)
LASH = mat("lash", "#0d0f1f")
MOUTH = mat("mouth", "#b5655e")
HILITE = mat("hilite", "#ffffff", emit=5.0)

HEAD_Z = 2.8


def face(parent, eye_hex, brow_mat):
    iris = mat("iris_" + eye_hex, eye_hex, emit=1.4)
    pupil = mat("pupil", "#070a18")
    for k in (-1, 1):
        x = k * 0.18
        part("sphere", (x, -0.462, HEAD_Z - 0.02), (0.105, 0.03, 0.125), WHITE, parent, r=1.0)
        part("sphere", (x, -0.484, HEAD_Z - 0.025), (0.078, 0.03, 0.105), iris, parent, r=1.0)
        part("sphere", (x, -0.494, HEAD_Z - 0.03), (0.04, 0.03, 0.06), pupil, parent, r=1.0)
        part("sphere", (x + 0.03, -0.506, HEAD_Z + 0.02), (0.022, 0.015, 0.022), HILITE, parent, r=1.0)
        part("sphere", (x - 0.025, -0.504, HEAD_Z - 0.06), (0.011, 0.01, 0.011), HILITE, parent, r=1.0)
        part("sphere", (x, -0.478, HEAD_Z + 0.115), (0.125, 0.022, 0.02), LASH, parent, rot=(0, k * -0.12, 0), r=1.0)
        part("cube", (x, -0.45, HEAD_Z + 0.2), (0.13, 0.02, 0.028), brow_mat, parent, rot=(0, k * 0.14, 0))
        part("sphere", (k * 0.5, 0.0, HEAD_Z - 0.02), (0.05, 0.08, 0.1), SKIN, parent, r=1.0)
    part("sphere", (0, -0.495, HEAD_Z - 0.13), (0.035, 0.03, 0.04), SKIN_SHADE, parent, r=1.0)
    part("sphere", (0, -0.474, HEAD_Z - 0.245), (0.07, 0.02, 0.018), MOUTH, parent, r=1.0)


def body(parent, jacket, trim, pants, shoes, wide=1.0):
    jm, tm, pm, sm = mat("jacket", jacket), mat("trim", trim, emit=3.0), mat("pants", pants), mat("shoes", shoes)
    part("sphere", (0, 0, 1.62), (0.55 * wide, 0.32, 0.62), jm, parent, r=1.0)
    part("cone", (0, 0, 1.12), (1.0, 0.65, 1.0), jm, parent, r1=0.5 * wide, r2=0.46 * wide, d=0.5)
    part("cube", (0, -0.325, 1.55), (0.04, 0.02, 0.95), tm, parent)
    part("cyl", (0, 0, 2.37), (1, 1, 1), SKIN, parent, r=0.13, d=0.3)
    part("torus", (0, 0, 2.28), (1, 1, 1), jm, parent, R=0.2, r=0.07)
    for k in (-1, 1):
        part("cyl", (k * 0.2 * wide, 0, 0.55), (1, 1, 1), pm, parent, r=0.15, d=1.05)
        part("sphere", (k * 0.2 * wide, -0.08, 0.1), (0.17, 0.28, 0.12), sm, parent, r=1.0)
        part("sphere", (k * 0.6 * wide, 0, 2.08), (1, 1, 1), jm, parent, r=0.18)
        part("cyl", (k * 0.7 * wide, 0, 1.62), (1, 1, 1), jm, parent, rot=(0, k * -0.12, 0), r=0.125, d=0.95)
        part("cyl", (k * 0.76 * wide, 0, 1.17), (1, 1, 1), tm, parent, rot=(0, k * -0.12, 0), r=0.13, d=0.05)
        part("sphere", (k * 0.79 * wide, 0, 1.05), (1, 1, 1), SKIN, parent, r=0.11)


def new_root(name, x):
    root = bpy.data.objects.new(name, None)
    scene.collection.objects.link(root)
    root.location = (x, 0, 0)
    return root


def adam(x):
    root = new_root("Adam", x)
    hair = mat("adam_hair", "#14172b", rough=0.4, flat=0.25)
    body(root, "#2a2f45", "#7ee7ff", "#1b2038", "#0f1225", wide=1.0)
    head_shape(root, SKIN, (0, 0, HEAD_Z))
    hair_cap(root, hair, (0, 0.04, HEAD_Z + 0.03), (1.0, 1.0, 1.12), 0.56, 0.22, -0.55, side_cut=0.1)
    fringe(root, hair, 3.05, side=0.0, count=7)
    for k in (-1, 1):
        lock(root, hair, k * 0.47, -0.08, 2.98, 0.08, 0.38, rot=(0.0, k * 0.12, 0))
        lock(root, hair, k * 0.45, 0.12, 2.9, 0.1, 0.42, rot=(0.0, k * 0.1, 0))
    for i in range(7):
        a = i / 7 * math.tau
        lock(root, hair, 0.28 * math.cos(a), 0.1 + 0.26 * math.sin(a), 3.3, 0.11, 0.3 + 0.06 * (i % 2),
             rot=(-0.55 * math.sin(a), 0.55 * math.cos(a), 0), up=True)
    face(root, "#3d7bff", hair)
    return root


def mia(x):
    root = new_root("Mia", x)
    hair = mat("mia_hair", "#6b2a4f", rough=0.4, flat=0.25)
    body(root, "#dfe7f5", "#2fd0b5", "#273252", "#e8eefc", wide=0.86)
    head_shape(root, SKIN, (0, 0, HEAD_Z))
    hair_cap(root, hair, (0, 0.04, HEAD_Z + 0.03), (1.03, 1.03, 1.12), 0.56, 0.22, -0.5, side_cut=0.05)
    part("sphere", (0, 0.27, 2.35), (0.58, 0.3, 0.95), hair, root, r=1.0)
    fringe(root, hair, 3.05, side=1.0, count=7)
    for k in (-1, 1):
        lock(root, hair, k * 0.5, -0.05, 2.98, 0.11, 0.95, rot=(0.0, k * 0.06, 0))
        lock(root, hair, k * 0.46, 0.14, 2.9, 0.13, 1.0, rot=(0.0, k * 0.05, 0))
    face(root, "#2fb38a", hair)
    return root


def the_ai(x):
    root = new_root("AI", x)
    glow = mat("ai_glow", "#2fc8ff", emit=2.2)
    chrome = mat("ai_body", "#cfd9ee", rough=0.25, flat=0.2)
    head = mat("ai_head", "#e8f1ff", rough=0.2, flat=0.25)
    body(root, "#cfd9ee", "#7ee7ff", "#aab9d9", "#8fa2cc", wide=0.95)
    part("sphere", (0, -0.3, 1.2), (0.09, 0.06, 0.09), glow, root, r=1.0)
    part("sphere", (0, 0, HEAD_Z), (0.47, 0.47, 0.6), head, root, r=1.0)
    part("cube", (0, -0.42, HEAD_Z), (0.7, 0.1, 0.1), glow, root)
    part("torus", (0, 0.4, HEAD_Z + 0.05), (1, 1, 1), glow, root, rot=(math.pi / 2, 0, 0), R=0.85, r=0.03)
    return root


chars = [adam(-2.8), mia(0.0), the_ai(2.8)]

floor_mat = mat("floor", "#0b1230", rough=0.3, flat=0.1)
bpy.ops.mesh.primitive_circle_add(radius=7, fill_type="NGON", vertices=64)
floor = bpy.context.active_object
floor.data.materials.append(floor_mat)

rng = random.Random(11)
bld = mat("bld", "#121a3d", flat=0.4)
win_a, win_b, win_c = mat("wa", "#3fd0ff", emit=2.0), mat("wb", "#ff5fc8", emit=2.0), mat("wc", "#cfe3ff", emit=1.6)
x = -22.0
while x < 22:
    w = rng.uniform(1.4, 2.6)
    h = rng.uniform(3.5, 8)
    y = rng.uniform(10, 16)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(x + w / 2, y, h / 2))
    b = bpy.context.active_object
    b.scale = (w, 2.0, h)
    b.data.materials.append(bld)
    for _ in range(int(h * 1.4)):
        wx = x + w / 2 + rng.uniform(-w / 2 + 0.2, w / 2 - 0.2)
        wz = rng.uniform(0.6, h - 0.4)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(wx, y - 1.02, wz))
        wnd = bpy.context.active_object
        wnd.scale = (0.18, 0.02, 0.24)
        wnd.data.materials.append(rng.choice([win_a, win_a, win_b, win_c]))
    x += w + rng.uniform(0.1, 0.6)

moon_mat = mat("moon", "#cfe3ff", emit=3.0)
bpy.ops.mesh.primitive_uv_sphere_add(radius=3.2, location=(-8, 28, 10))
bpy.context.active_object.data.materials.append(moon_mat)

world = bpy.data.worlds.new("w")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = lin("#1b2a5e")
bg.inputs["Strength"].default_value = 0.7
scene.world = world


def light(kind, loc, rot, energy, color):
    ld = bpy.data.lights.new(kind + "_l", kind)
    ld.energy = energy
    ld.color = color
    lo = bpy.data.objects.new(kind + "_o", ld)
    scene.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = rot
    return lo


light("SUN", (4, -8, 10), (math.radians(55), 0, math.radians(25)), 3.0, (1.0, 0.95, 0.9))
light("AREA", (-6, 4, 5), (math.radians(70), 0, math.radians(-60)), 900, (0.3, 0.85, 1.0))
light("AREA", (6, 4, 5), (math.radians(70), 0, math.radians(60)), 700, (1.0, 0.4, 0.85))
light("AREA", (0, -8, 3), (math.radians(90), 0, 0), 250, (0.8, 0.9, 1.0))

cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.dof.use_dof = True
cam_data.sensor_fit = "HORIZONTAL"

scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = args.samples
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 4
scene.render.resolution_x = args.width
scene.render.resolution_y = args.height
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"

scene.render.use_freestyle = True
vl = bpy.context.view_layer
vl.use_freestyle = True
fs = vl.freestyle_settings
ls = fs.linesets.new("lines")
ls.select_silhouette = True
ls.select_border = True
ls.select_crease = True
# Blender in background mode leaves the auto-created "LineSet" without a line
# style, and Freestyle then dies at render time with 'NoneType' object has no
# attribute 'use_chaining', silently saving frames with no ink outlines.
for _ls in fs.linesets:
    if _ls.linestyle is None:
        _ls.linestyle = bpy.data.linestyles.new(_ls.name + "_style")
if ls.linestyle is None:
    ls.linestyle = bpy.data.linestyles.new("lines_style")
ls.linestyle.thickness = 2.0 * args.width / 1080
ls.linestyle.color = (0.02, 0.03, 0.1)

shots = [
    ("01_wide", (0, -10, 4.0), 35, None, 10.0),
    ("02_two_shot", (-1.4, -7, 2.4), 50, None, 7.0),
    ("03_adam", (-2.8, -3.5, 2.55), 85, chars[0], 2.8),
    ("04_mia", (0.0, -3.5, 2.55), 85, chars[1], 2.8),
    ("05_the_ai", (2.8, -3.5, 2.55), 85, chars[2], 2.8),
]
if args.only:
    want = args.only
    shots = [s for s in shots if s[0] == want or s[0].split("_", 1)[1] == want]
    if not shots:
        sys.exit("unknown --only value %r" % want)

for name, loc, lens, target, fstop in shots:
    cam.location = loc
    cam.rotation_euler = (math.pi / 2, 0, 0)
    cam_data.lens = lens
    cam_data.dof.aperture_fstop = fstop
    cam_data.dof.focus_object = target
    if target is None:
        cam_data.dof.focus_distance = abs(loc[1])
    scene.render.filepath = os.path.join(args.out, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name)
