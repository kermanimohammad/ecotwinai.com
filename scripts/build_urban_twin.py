"""Dense EcoTwin city block matching the reference composition — many buildings, filled platform."""
import math
from pathlib import Path

import bpy

OUT = Path(r"E:\Projects\Ecotwin\Website\models\urban-twin.glb")
BLEND_OUT = Path(r"E:\Projects\Ecotwin\Website\models\urban-twin.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except Exception:
    scene.render.engine = "CYCLES"

root = bpy.data.collections.new("EcoTwinUrban")
scene.collection.children.link(root)


def link(obj):
    root.objects.link(obj)
    if obj.name in scene.collection.objects:
        scene.collection.objects.unlink(obj)
    return obj


def mat(name, color, roughness=0.55, metallic=0.0, emission=None, alpha=1.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if not bsdf:
        return m
    bsdf.inputs["Base Color"].default_value = (*color[:3], 1.0)
    if "Roughness" in bsdf.inputs:
        bsdf.inputs["Roughness"].default_value = roughness
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 1.0 and "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = alpha
        if hasattr(m, "blend_method"):
            m.blend_method = "BLEND"
        if hasattr(m, "surface_render_method"):
            m.surface_render_method = "BLENDED"
    if emission:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission[:3], 1.0)
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = emission[3] if len(emission) > 3 else 0.35
    return m


def assign(obj, material):
    if obj.data.materials:
        obj.data.materials[0] = material
    else:
        obj.data.materials.append(material)
    return obj


def box(name, loc, scale, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, material)
    return link(obj)


def cyl(name, loc, radius, depth, material, verts=10):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, material)
    return link(obj)


def ico(name, loc, radius, material, subdivisions=1):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdivisions, radius=radius, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    assign(obj, material)
    return link(obj)


# High-contrast palette: light ground, dark streets, saturated volumes
M_PLAT = mat("Platform", (0.93, 0.94, 0.95), 0.78)
M_EDGE = mat("Edge", (0.42, 0.46, 0.50), 0.68)
M_ROAD = mat("Road", (0.16, 0.18, 0.20), 0.92)
M_PATH = mat("Path", (0.72, 0.68, 0.58), 0.78)
M_GRASS = mat("Grass", (0.08, 0.62, 0.22), 0.86)
M_WATER = mat("Water", (0.02, 0.42, 0.82), 0.08, 0.0, emission=(0.04, 0.38, 0.78, 0.18))
M_WOOD = mat("Wood", (0.74, 0.38, 0.14), 0.52)
M_WOOD2 = mat("Wood2", (0.36, 0.16, 0.08), 0.56)
M_WOOD3 = mat("Wood3", (0.90, 0.56, 0.18), 0.48)
M_WHITE = mat("White", (0.96, 0.96, 0.94), 0.42)
M_CREAM = mat("Cream", (0.92, 0.72, 0.32), 0.5)
M_CONC = mat("Conc", (0.34, 0.37, 0.40), 0.7)
M_GLASS = mat("Glass", (0.10, 0.58, 0.86), 0.16, 0.0, emission=(0.06, 0.32, 0.52, 0.12))
M_GLASS2 = mat("Glass2", (0.06, 0.28, 0.58), 0.18, 0.0, emission=(0.04, 0.16, 0.36, 0.1))
M_FRAME = mat("Frame", (0.05, 0.06, 0.07), 0.38, 0.08)
M_ROOF = mat("Roof", (0.14, 0.16, 0.18), 0.74)
M_GREEN = mat("GreenRoof", (0.08, 0.54, 0.18), 0.82)
M_SOIL = mat("Soil", (0.28, 0.16, 0.08), 0.9)
M_SOLAR = mat("Solar", (0.02, 0.05, 0.18), 0.14, 0.35, emission=(0.08, 0.28, 0.78, 0.28))
M_TREE = mat("Tree", (0.06, 0.50, 0.14), 0.76)
M_TREE2 = mat("Tree2", (0.32, 0.68, 0.16), 0.78)
M_TRUNK = mat("Trunk", (0.22, 0.12, 0.06), 0.9)
M_CDT = mat("CDT", (0.10, 0.42, 0.95), 0.16, 0.0, emission=(0.16, 0.48, 1.0, 0.85), alpha=0.42)
M_CDT_L = mat("CDTL", (0.42, 0.78, 1.0), 0.18, 0.0, emission=(0.45, 0.8, 1.0, 1.25))
M_BENCH = mat("Bench", (0.38, 0.20, 0.08), 0.68)


def windows(prefix, x, y, sx, sy, floors, faces, fh=2.75, cols=3):
    for face in faces:
        for f in range(floors):
            cz = f * fh + fh * 0.55
            for c in range(cols):
                ww, wh = 0.5, 1.25
                if face == "x+":
                    wx, wy = x + sx / 2 + 0.04, y - sy / 2 + (c + 0.5) * (sy / cols)
                    box(f"{prefix}_{face}_{f}_{c}", (wx, wy, cz), (0.04, ww, wh), M_GLASS)
                elif face == "x-":
                    wx, wy = x - sx / 2 - 0.04, y - sy / 2 + (c + 0.5) * (sy / cols)
                    box(f"{prefix}_{face}_{f}_{c}", (wx, wy, cz), (0.04, ww, wh), M_GLASS)
                elif face == "y+":
                    wx, wy = x - sx / 2 + (c + 0.5) * (sx / cols), y + sy / 2 + 0.04
                    box(f"{prefix}_{face}_{f}_{c}", (wx, wy, cz), (ww, 0.04, wh), M_GLASS)
                else:
                    wx, wy = x - sx / 2 + (c + 0.5) * (sx / cols), y - sy / 2 - 0.04
                    box(f"{prefix}_{face}_{f}_{c}", (wx, wy, cz), (ww, 0.04, wh), M_GLASS)


def building(name, x, y, sx, sy, floors, wall, *, green=False, solar=False, faces=None, fh=2.75, cols=3):
    h = floors * fh
    box(name, (x, y, h / 2), (sx, sy, h), wall)
    for f in range(1, floors):
        box(f"{name}_S{f}", (x, y, f * fh), (sx * 1.015, sy * 1.015, 0.07), M_FRAME)
    box(f"{name}_Roof", (x, y, h + 0.08), (sx * 0.97, sy * 0.97, 0.16), M_SOIL if green else M_ROOF)
    if green:
        box(f"{name}_GR", (x, y, h + 0.22), (sx * 0.85, sy * 0.85, 0.18), M_GREEN)
    if solar:
        cols_s, rows_s = max(2, int(sx)), max(1, int(sy * 0.7))
        for i in range(min(cols_s, 4)):
            for j in range(min(rows_s, 3)):
                box(
                    f"{name}_PV{i}{j}",
                    (x - 1.2 + i * 0.85, y - 0.7 + j * 0.7, h + 0.35),
                    (0.75, 0.55, 0.05),
                    M_SOLAR,
                )
    if faces:
        windows(name, x, y, sx, sy, floors, faces, fh=fh, cols=cols)
    return h


def tree(i, x, y, r=0.58):
    trunk_h = 1.15 + r * 0.35
    cyl(f"T{i}", (x, y, trunk_h / 2), 0.11, trunk_h, M_TRUNK, 8)
    ico(f"C{i}", (x, y, trunk_h + r * 0.55), r, M_TREE if i % 2 == 0 else M_TREE2, 1)


# ——— Dense platform (reference-like footprint) ———
PL = 26
box("Platform", (0, 0, -0.5), (PL, PL, 1.0), M_PLAT)
box("PlatformEdge", (0, 0, -0.95), (PL + 0.4, PL + 0.4, 0.15), M_EDGE)

# Soft street grid
for i, v in enumerate((-8.5, 0, 8.5)):
    box(f"RdV{i}", (v, 0, 0.03), (1.8, PL - 2, 0.04), M_ROAD)
    box(f"RdH{i}", (0, v, 0.04), (PL - 2, 1.8, 0.04), M_ROAD)

# Parks
box("ParkA", (-7.5, 7.5, 0.07), (7.5, 7.0, 0.08), M_GRASS)
box("ParkB", (7.5, -7.5, 0.07), (6.5, 6.5, 0.08), M_GRASS)
box("Plaza", (0, 0, 0.08), (5.0, 5.0, 0.06), M_PATH)

# Canal cutting through NE (L / snake like reference)
box("WaterA", (6.5, 9.0, 0.02), (10.5, 2.3, 0.12), M_WATER)
box("WaterB", (10.2, 5.0, 0.02), (2.3, 7.0, 0.12), M_WATER)
box("WaterC", (7.5, 2.0, 0.02), (5.0, 2.0, 0.12), M_WATER)
box("Bridge", (6.5, 9.0, 0.2), (2.4, 3.0, 0.14), M_PATH)

# ——— MANY buildings packed like the reference ———
# SW quadrant — wood residential cluster
building("B01_WoodA", -8.5, -8.5, 5.2, 4.6, 5, M_WOOD, green=True, solar=True, faces=("x+", "y-"), cols=4)
building("B02_WoodB", -3.2, -9.0, 3.6, 3.8, 4, M_WOOD2, green=True, solar=True, faces=("y-", "x+"), cols=3)
building("B03_WoodC", -9.0, -3.5, 3.8, 3.4, 3, M_WOOD3, green=False, solar=True, faces=("x+", "y+"), cols=3)

# South — glass offices
building("B04_GlassA", 1.5, -8.8, 4.8, 4.4, 6, M_GLASS2, green=False, solar=True, faces=("y+", "x-"), cols=4)
building("B05_Tower", 8.5, -8.5, 4.2, 4.2, 10, M_GLASS, green=False, solar=True, faces=("x-", "y+"), cols=3)
building("B06_GlassB", 8.8, -3.5, 3.6, 3.4, 5, M_GLASS2, green=True, solar=True, faces=("x-", "y-"), cols=3)

# SE / East — townhouses + mid
building("B07_TownA", 9.0, 1.5, 3.2, 3.6, 3, M_WOOD, green=True, solar=True, faces=("x-",), cols=2)
building("B08_TownB", 9.0, 5.2, 3.0, 3.2, 3, M_WOOD2, green=False, solar=True, faces=("x-",), cols=2)
building("B09_Cream", 4.5, 8.5, 4.0, 3.8, 4, M_CREAM, green=True, solar=True, faces=("y-", "x+"), cols=3)

# North — concrete / white / CDT
building("B10_Conc", -1.0, 8.5, 4.6, 4.2, 5, M_CONC, green=True, solar=True, faces=("y-", "x+"), cols=4)
building("B11_White", -8.0, 3.0, 4.2, 3.8, 4, M_WHITE, green=False, solar=False, faces=None)  # massing LOD
building("B12_WhiteB", -4.0, 8.2, 3.4, 3.2, 3, M_WHITE, green=False, solar=True, faces=("y-",), cols=2)

# Center cluster
building("B13_CDT", -1.5, 2.0, 3.4, 3.2, 4, M_CDT, green=False, solar=False, faces=None)
for f in range(5):
    box(f"CDT_L{f}", (-1.5, 2.0, f * 2.75), (3.5, 3.3, 0.04), M_CDT_L)
building("B14_Mid", 2.8, -2.5, 3.2, 3.0, 3, M_CONC, green=False, solar=True, faces=("y+", "x-"), cols=2)
building("B15_Low", -3.5, -2.8, 3.0, 2.8, 2, M_WOOD3, green=True, solar=False, faces=("y+",), cols=2)

# Extra infill to kill empty ground (reference density)
building("B16_InfillA", 3.5, 3.5, 2.8, 2.6, 3, M_CREAM, green=True, solar=True, faces=("x+",), cols=2)
building("B17_InfillB", -6.0, 0.5, 2.6, 2.8, 3, M_WOOD2, green=False, solar=True, faces=("y+",), cols=2)
building("B18_InfillC", 5.5, -4.5, 2.8, 2.6, 4, M_GLASS, green=False, solar=True, faces=("y+",), cols=2)
building("B19_InfillD", -5.5, 5.5, 2.6, 2.4, 2, M_WHITE, green=False, solar=False, faces=None)
building("B20_InfillE", 0.5, 4.5, 2.4, 2.4, 3, M_WOOD, green=True, solar=False, faces=("x+",), cols=2)

# Trees sit on sidewalks and park ground, clear of building footprints
spots = [
    (-9.5, 9.2, 0.82), (-7.6, 10.7, 0.72), (-10.6, 11.0, 0.62), (-10.8, 7.6, 0.62),
    (-4.6, 11.65, 0.56), (-1.5, 11.7, 0.54), (1.6, 11.7, 0.54), (4.6, 11.7, 0.54),
    (7.6, 11.6, 0.56), (10.8, 11.5, 0.56),
    (-11.55, -11.65, 0.50), (-8.3, -11.85, 0.48), (-5.1, -11.85, 0.48), (-1.9, -11.85, 0.48),
    (1.5, -11.85, 0.48), (4.9, -11.7, 0.50), (8.3, -11.75, 0.50), (11.35, -11.35, 0.52),
    (-12.05, -10.4, 0.46), (-11.75, -5.1, 0.48), (-11.65, -1.5, 0.52), (-11.55, 2.3, 0.56),
    (-11.5, 5.7, 0.56),
    (11.75, -8.3, 0.52), (11.75, -4.9, 0.52), (11.75, -1.5, 0.52),
    (-0.35, -5.05, 0.56), (3.45, 0.45, 0.56), (5.35, -7.15, 0.52), (6.15, 5.15, 0.50),
    (-4.55, 3.05, 0.52),
]
for i, (tx, ty, radius) in enumerate(spots):
    tree(i, tx, ty, radius)

# Benches
for i, (bx, by) in enumerate(((-9.2, 8.6), (-10.4, 6.6), (1.2, 1.6), (-0.8, -1.6), (6.4, -1.0))):
    box(f"Bench{i}", (bx, by, 0.35), (1.3, 0.35, 0.35), M_BENCH)

# Camera looking at WHOLE block
cam_data = bpy.data.cameras.new("HeroCam")
cam = bpy.data.objects.new("HeroCam", cam_data)
link(cam)
cam.location = (32, -34, 24)
cam.rotation_euler = (math.radians(55), 0, math.radians(42))
cam.data.lens = 32
scene.camera = cam

sun = bpy.data.lights.new("Sun", type="SUN")
sun.energy = 3.8
sun_obj = bpy.data.objects.new("Sun", sun)
link(sun_obj)
sun_obj.rotation_euler = (math.radians(50), math.radians(10), math.radians(-35))

world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
if bg:
    bg.inputs[0].default_value = (0.78, 0.86, 0.92, 1.0)
    bg.inputs[1].default_value = 1.0

bpy.ops.object.select_all(action="DESELECT")
n = 0
for obj in root.objects:
    if obj.type == "MESH":
        obj.select_set(True)
        n += 1

OUT.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))
bpy.ops.export_scene.gltf(
    filepath=str(OUT),
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_yup=True,
)

print({"ok": True, "meshes": n, "bytes": OUT.stat().st_size if OUT.exists() else 0, "buildings": 20})
