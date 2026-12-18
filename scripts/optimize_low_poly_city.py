"""Rebuild missing materials, shrink textures, and export a web GLB."""
from pathlib import Path

import bpy
from mathutils import Vector

SRC_DIR = Path(
    r"E:\Program Source\3DRipper\Downloads\AlexanderKovalevSvitlanaPrylepska\01- Low.Poly.City"
)
SRC = SRC_DIR / "c5f3bb50fed947e8891b236bc85b4f7d.gltf"
OUT = Path(r"E:\Projects\Ecotwin\Website\models\low-poly-city-lite.glb")
PREVIEW = Path(r"E:\Projects\Ecotwin\Website\models\inspect\low-poly-city-lite-iso.png")
MAX_TEX = 768

TEXTURES = {
    "TreesOutside": "0ddcd0323bc64dda82b41a6171527a95_RGB_TreesOutside_VRayCompleteMap.jpeg",
    "TreesInside": "e53baef05a0a428b8101e97287e30182_RGB_TreesInside_VRayCompleteMap.jpeg",
    "Buildings_01": "0bf95c6e4dd54186b7e9bc12bb21121d_RGB_Buildings_01_VRayCompleteMap.jpeg",
    "Buildings_02": "fe671ae4ad934df68e261780a117229a_RGB_Buildings_02_VRayCompleteMap.jpeg",
    "Buildings_03": "fc979329e38f47aab21ffef9382a7db6_RGB_Buildings_03_VRayCompleteMap.jpeg",
    "Buildings_04": "f564cdfa59cf4fe890967d61e2473baf_RGB_Buildings_04_VRayCompleteMap.jpeg",
    "Elements": "3f1400d865e246de9188f4e2db318ac6_RGB_Elements_VRayCompleteMap.jpeg",
    "CarsPart1_Small": "4f37bd6b178f406aad3b030d342b7d8c_RGB_CarsPart1_Small_VRayCompleteMap.jpeg",
    "CarsPart2_Work": "19c2458f56084b98b10c543d73dc1917_RGB_CarsPart2_Work_VRayCompleteMap.jpeg",
    "Road": "a290f0db05f94664896c1413bb6aa24c_RGB_Road_VRayCompleteMap.jpeg",
    "GroundPlane": "928f0b7242e948e2b5ecbcde95f84672_RGB_GroundPlane_VRayCompleteMap.jpeg",
    "Pavement": "c7cbef9bafa9494e9e2c6612854d7b85_RGB_Pavement_VRayCompleteMap.jpeg",
    "GroundBox": "c67adfc5c55d4c81b8e26df05ad9dce0_RGB_GroundBox_VRayCompleteMap.jpeg",
    "BuildingsImages": "9d93f19f386f484ca787746a61d5d74b_RGB_BuildingsImages_VRayCompleteMap.jpeg",
}


def group_key(name):
    for key in sorted(TEXTURES, key=len, reverse=True):
        if name.startswith(key):
            return key
    if name.startswith("Light"):
        return "Light"
    if name.startswith("Rays"):
        return "Rays"
    return None


def load_scaled(path, max_size):
    image = bpy.data.images.load(str(path))
    width, height = image.size
    longest = max(width, height)
    if longest > max_size:
        scale = max_size / float(longest)
        image.scale(max(1, int(width * scale)), max(1, int(height * scale)))
    image.pack()
    return image


def make_material(name, image, cutout=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Linear"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    if cutout:
        # Leaf cards are painted on black; treat dark pixels as empty.
        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.04
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.12
        ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        links.new(tex.outputs["Color"], ramp.inputs["Fac"])
        links.new(ramp.outputs["Color"], bsdf.inputs["Alpha"])
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
        if hasattr(mat, "alpha_threshold"):
            mat.alpha_threshold = 0.4
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    mat.use_backface_culling = False
    return mat


def make_solid(name, color, roughness=0.45):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Metallic"].default_value = 0.05
    bsdf.inputs["Roughness"].default_value = roughness
    return mat


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))

materials = {}
for key, filename in TEXTURES.items():
    image = load_scaled(SRC_DIR / filename, MAX_TEX)
    materials[key] = make_material(key, image, cutout=key.startswith("Trees"))
materials["Light"] = make_solid("Light", (0.82, 0.84, 0.86), 0.35)
materials["Rays"] = make_solid("Rays", (1.0, 0.92, 0.7), 0.2)

assigned = 0
hidden = 0
for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH":
        continue
    key = group_key(obj.name)
    if key == "Rays":
        bpy.data.objects.remove(obj, do_unlink=True)
        hidden += 1
        continue
    mat = materials.get(key)
    if not mat:
        print("unmapped", obj.name)
        continue
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    assigned += 1

print({"assigned": assigned, "hidden_rays": hidden})

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
before = 0
for obj in meshes:
    obj.data.calc_loop_triangles()
    before += len(obj.data.loop_triangles)

# Keep the authored shapes. Texture size and Draco are the main weight cuts.
# A light collapse on the densest cards only, so foliage stays readable.
bpy.ops.object.select_all(action="DESELECT")
after = 0
for obj in meshes:
    obj.data.calc_loop_triangles()
    tris = len(obj.data.loop_triangles)
    if tris > 18000 and obj.name.startswith("Trees"):
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        mod = obj.modifiers.new("Lite", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = 0.42
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.select_set(False)
    obj.data.calc_loop_triangles()
    after += len(obj.data.loop_triangles)
print({"tris_before": before, "tris_after": after})

kwargs = dict(
    filepath=str(OUT),
    export_format="GLB",
    export_apply=True,
    export_yup=True,
    export_texcoords=True,
    export_normals=True,
    export_materials="EXPORT",
    export_cameras=False,
    export_lights=False,
    export_image_format="WEBP",
    export_image_quality=78,
)
try:
    bpy.ops.export_scene.gltf(
        **kwargs,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print("draco", True)
except TypeError as err:
    print("draco_unavailable", err)
    bpy.ops.export_scene.gltf(**kwargs)

print({"bytes": OUT.stat().st_size if OUT.exists() else 0})

mins = Vector((1e18, 1e18, 1e18))
maxs = Vector((-1e18, -1e18, -1e18))
focus = []
for obj in meshes:
    if obj.name.startswith(("Buildings", "Road", "Pavement", "Cars", "Elements")):
        focus.append(obj)
for obj in focus or meshes:
    for corner in obj.bound_box:
        world = obj.matrix_world @ Vector(corner)
        mins.x = min(mins.x, world.x)
        mins.y = min(mins.y, world.y)
        mins.z = min(mins.z, world.z)
        maxs.x = max(maxs.x, world.x)
        maxs.y = max(maxs.y, world.y)
        maxs.z = max(maxs.z, world.z)
center = (mins + maxs) * 0.5
size = maxs - mins
print({"focus_size": tuple(size), "focus_center": tuple(center)})

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("LiteWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.18, 0.24, 0.30, 1)
bg.inputs[1].default_value = 0.8
light_data = bpy.data.lights.new("Key", "SUN")
light_data.energy = 4.0
light = bpy.data.objects.new("Key", light_data)
scene.collection.objects.link(light)
light.rotation_euler = (0.85, 0.15, 0.7)
cam_data = bpy.data.cameras.new("LiteCam")
cam = bpy.data.objects.new("LiteCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 40
cam_data.clip_end = max(size) * 10
radius = max(size.x, size.y, size.z) * 0.95
cam.location = (center.x + radius, center.y - radius, center.z + radius * 0.7)
direction = center - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = str(PREVIEW)
bpy.ops.render.render(write_still=True)
print("preview", PREVIEW)
