import bpy
import math
from mathutils import Vector
from pathlib import Path

OUT = Path(r"E:\Projects\Ecotwin\Website\images\plans")
OUT.mkdir(parents=True, exist_ok=True)

def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    # remove default if any
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

def mat(name, color, rough=0.45):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = rough
    return m

def add_box(loc, scale, material, name="Box"):
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # bevel for softer look
    bpy.ops.object.modifier_add(type="BEVEL")
    obj.modifiers["Bevel"].width = 0.04
    obj.modifiers["Bevel"].segments = 2
    obj.data.materials.append(material)
    return obj

def add_roof(loc, sx, sz, material, pitch=0.55):
    # simple prism roof via cone scaled or two wedges - use cube rotated
    bpy.ops.mesh.primitive_cube_add(location=loc)
    obj = bpy.context.active_object
    obj.scale = (sx, sz * 0.08, sz * pitch)
    obj.rotation_euler[0] = math.radians(45)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    # squash into roof ridge along Y
    obj.scale = (1, 1.15, 0.55)
    bpy.ops.object.transform_apply(scale=True)
    obj.data.materials.append(material)
    return obj

def add_tree(loc, canopy_mat, trunk_mat, size=1.0):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.06*size, depth=0.45*size, location=(loc[0], loc[1], loc[2]+0.22*size))
    trunk = bpy.context.active_object
    trunk.data.materials.append(trunk_mat)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.32*size, location=(loc[0], loc[1], loc[2]+0.55*size))
    canopy = bpy.context.active_object
    canopy.data.materials.append(canopy_mat)
    return trunk, canopy

def add_window(parent_loc, face_offset, material):
    bpy.ops.mesh.primitive_cube_add(location=(parent_loc[0]+face_offset[0], parent_loc[1]+face_offset[1], parent_loc[2]+face_offset[2]))
    w = bpy.context.active_object
    w.scale = (0.12, 0.04, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    w.data.materials.append(material)
    return w

def make_ground(size, mat_ground):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=size, depth=0.12, location=(0,0,-0.06))
    g = bpy.context.active_object
    g.name = "Ground"
    g.data.materials.append(mat_ground)
    return g

def setup_world():
    world = bpy.data.worlds.new("World")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.86, 0.91, 0.94, 1)
    bg.inputs[1].default_value = 1.0
    # sun
    bpy.ops.object.light_add(type="SUN", location=(5, -4, 8))
    sun = bpy.context.active_object
    sun.data.energy = 2.2
    sun.rotation_euler = (math.radians(45), math.radians(15), math.radians(30))
    bpy.ops.object.light_add(type="AREA", location=(-3, 4, 5))
    fill = bpy.context.active_object
    fill.data.energy = 80
    fill.data.size = 6

def setup_camera():
    bpy.ops.object.camera_add(location=(7.2, -7.2, 5.4))
    cam = bpy.context.active_object
    cam.rotation_euler = (math.radians(55), 0, math.radians(45))
    bpy.context.scene.camera = cam
    cam.data.lens = 50
    return cam

def render_to(path, res=(880, 440)):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    if hasattr(scene, "eevee"):
        # Blender 5 may use EEVEE_NEXT
        pass
    try:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    except Exception:
        scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.filepath = str(path)
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    bpy.ops.render.render(write_still=True)

def build_weekly(mats):
    make_ground(2.2, mats["grass"])
    # cottage
    add_box((0, 0, 0.45), (0.7, 0.55, 0.45), mats["wall"], "House")
    add_roof((0, 0, 1.05), 0.82, 0.7, mats["roof"])
    add_window((0, -0.55, 0.5), (0, 0, 0), mats["glass"])
    add_window((-0.25, -0.55, 0.5), (0, 0, 0), mats["glass"])
    add_tree((-1.1, 0.3, 0), mats["leaf"], mats["trunk"], 1.0)
    # tiny path
    add_box((0, -1.0, 0.02), (0.25, 0.7, 0.02), mats["path"], "Path")

def build_monthly(mats):
    make_ground(3.2, mats["grass"])
    add_box((-0.9, 0.2, 0.4), (0.55, 0.5, 0.4), mats["wall"])
    add_roof((-0.9, 0.2, 0.95), 0.65, 0.6, mats["roof"])
    add_box((0.7, -0.3, 0.55), (0.6, 0.55, 0.55), mats["wall2"])
    add_roof((0.7, -0.3, 1.25), 0.72, 0.65, mats["roof2"])
    add_box((0.2, 1.0, 0.35), (0.45, 0.4, 0.35), mats["wall"])
    add_roof((0.2, 1.0, 0.85), 0.55, 0.5, mats["roof"])
    for x,y in [(-0.9,-0.5),(0.7,-0.85),(0.2,0.6)]:
        add_window((x,y,0.5),(0,0,0), mats["glass"])
    add_tree((-1.8, 0.6, 0), mats["leaf"], mats["trunk"], 0.95)
    add_tree((1.7, 0.8, 0), mats["leaf"], mats["trunk"], 0.85)
    add_box((0, -1.4, 0.02), (0.35, 1.4, 0.02), mats["path"])

def build_quarterly(mats):
    make_ground(4.2, mats["grass"])
    buildings = [
        ((-1.6, 0.4, 0.45), (0.55, 0.5, 0.45), mats["wall"], mats["roof"]),
        ((-0.3, -0.6, 0.6), (0.65, 0.55, 0.6), mats["wall2"], mats["roof2"]),
        ((1.2, 0.3, 0.75), (0.55, 0.55, 0.75), mats["wall"], mats["roof"]),
        ((0.4, 1.4, 0.4), (0.5, 0.45, 0.4), mats["wall2"], mats["roof2"]),
        ((-1.2, 1.5, 0.35), (0.4, 0.4, 0.35), mats["wall"], mats["roof"]),
    ]
    for loc, sc, wm, rm in buildings:
        add_box(loc, sc, wm)
        add_roof((loc[0], loc[1], loc[2]+sc[2]+0.15), sc[0]+0.12, sc[1]+0.1, rm)
        add_window((loc[0], loc[1]-sc[1]-0.02, loc[2]+0.1), (0,0,0), mats["glass"])
    # solar patch
    add_box((-2.2, -1.2, 0.08), (0.9, 0.55, 0.04), mats["solar"])
    for t in [(-2.4,0.8),(1.9,1.5),(0.0,-1.8),(2.0,-1.0)]:
        add_tree((*t, 0), mats["leaf"], mats["trunk"], 0.8+0.2*(abs(t[0])%3)/3)
    add_box((0, -2.0, 0.02), (0.4, 2.0, 0.02), mats["path"])

def add_turbine(loc, mats):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.05, depth=1.4, location=(loc[0], loc[1], loc[2]+0.7))
    tower = bpy.context.active_object
    tower.data.materials.append(mats["steel"])
    bpy.ops.mesh.primitive_cube_add(location=(loc[0], loc[1]+0.12, loc[2]+1.4))
    nac = bpy.context.active_object
    nac.scale = (0.08, 0.22, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    nac.data.materials.append(mats["steel"])
    for ang in (0, 120, 240):
        bpy.ops.mesh.primitive_cube_add(location=(loc[0], loc[1]+0.28, loc[2]+1.4))
        blade = bpy.context.active_object
        blade.scale = (0.04, 0.55, 0.08)
        bpy.ops.object.transform_apply(scale=True)
        # rotate around nacelle
        bpy.context.scene.cursor.location = (loc[0], loc[1]+0.12, loc[2]+1.4)
        bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
        blade.rotation_euler[0] = math.radians(ang)
        blade.data.materials.append(mats["steel"])

def build_yearly(mats):
    make_ground(5.4, mats["grass"])
    buildings = [
        ((-2.2, 0.6, 0.4), (0.5, 0.45, 0.4), mats["wall"], mats["roof"]),
        ((-1.0, -0.8, 0.55), (0.6, 0.5, 0.55), mats["wall2"], mats["roof2"]),
        ((0.3, 0.2, 0.9), (0.7, 0.6, 0.9), mats["wall"], mats["roof"]),
        ((1.6, -0.5, 0.65), (0.55, 0.5, 0.65), mats["wall2"], mats["roof2"]),
        ((1.8, 1.2, 0.45), (0.5, 0.45, 0.45), mats["wall"], mats["roof"]),
        ((-0.2, 1.7, 0.5), (0.55, 0.45, 0.5), mats["wall2"], mats["roof2"]),
        ((-1.8, 1.8, 0.35), (0.4, 0.4, 0.35), mats["wall"], mats["roof"]),
        ((0.8, -1.8, 0.4), (0.45, 0.4, 0.4), mats["wall2"], mats["roof2"]),
    ]
    for loc, sc, wm, rm in buildings:
        add_box(loc, sc, wm)
        add_roof((loc[0], loc[1], loc[2]+sc[2]+0.18), sc[0]+0.12, sc[1]+0.1, rm)
        add_window((loc[0], loc[1]-sc[1]-0.02, loc[2]+0.15), (0,0,0), mats["glass"])
        add_window((loc[0]-0.18, loc[1]-sc[1]-0.02, loc[2]+0.15), (0,0,0), mats["glass"])
    add_box((-2.8, -1.6, 0.1), (1.3, 0.8, 0.05), mats["solar"])
    add_turbine((2.6, 2.2, 0), mats)
    add_turbine((3.2, 1.2, 0), mats)
    for t in [(-3.0,0.5),(-2.5,2.2),(0.0,-2.6),(2.4,-1.8),(1.0,2.4),(-1.2,-2.0)]:
        add_tree((*t, 0), mats["leaf"], mats["trunk"], 0.75+0.3*((abs(t[0])+abs(t[1]))%5)/5)
    add_box((0, -2.6, 0.02), (0.45, 2.6, 0.02), mats["path"])
    add_box((-2.0, 0, 0.02), (1.6, 0.35, 0.02), mats["path"])

def mats_pack():
    return {
        "grass": mat("Grass", (0.35, 0.55, 0.38), 0.7),
        "wall": mat("Wall", (0.9, 0.91, 0.93), 0.55),
        "wall2": mat("Wall2", (0.78, 0.82, 0.86), 0.55),
        "roof": mat("Roof", (0.72, 0.32, 0.26), 0.5),
        "roof2": mat("Roof2", (0.45, 0.5, 0.55), 0.5),
        "glass": mat("Glass", (0.45, 0.7, 0.85), 0.15),
        "path": mat("Path", (0.55, 0.55, 0.52), 0.8),
        "leaf": mat("Leaf", (0.25, 0.55, 0.3), 0.65),
        "trunk": mat("Trunk", (0.35, 0.25, 0.15), 0.8),
        "solar": mat("Solar", (0.15, 0.3, 0.55), 0.2),
        "steel": mat("Steel", (0.85, 0.88, 0.9), 0.35),
    }

levels = [
    ("weekly.png", build_weekly, 5.5),
    ("monthly.png", build_monthly, 7.5),
    ("quarterly.png", build_quarterly, 9.5),
    ("yearly.png", build_yearly, 11.5),
]

for fname, builder, cam_dist in levels:
    clear()
    m = mats_pack()
    setup_world()
    cam = setup_camera()
    # pull camera based on city size
    cam.location = Vector((cam_dist*0.72, -cam_dist*0.72, cam_dist*0.52))
    builder(m)
    # aim at origin
    direction = Vector((0,0,0.4)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    render_to(OUT / fname)
    print("wrote", fname, flush=True)

print("done", flush=True)
