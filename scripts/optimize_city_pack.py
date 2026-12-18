"""Make a web-weight copy of the downloaded city pack."""
from pathlib import Path

import bpy

SRC = Path(r"C:\Users\Kermani_Concordia\Downloads\low_poly_city_pack.glb")
OUT = Path(r"E:\Projects\Ecotwin\Website\models\city-pack-lite.glb")
PREVIEW = Path(r"E:\Projects\Ecotwin\Website\models\inspect\city-pack-lite-iso.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]

# The import contains a second group that repeats several meshes. Drop exact positional duplicates.
seen = {}
removed = 0
for obj in list(meshes):
    key = (
        len(obj.data.vertices),
        len(obj.data.polygons),
        tuple(round(v, 2) for v in obj.location),
        tuple(round(v, 3) for v in obj.dimensions),
    )
    if key in seen:
        bpy.data.objects.remove(obj, do_unlink=True)
        removed += 1
    else:
        seen[key] = obj.name

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
print({"removed_duplicates": removed, "meshes_left": len(meshes)})

for obj in meshes:
    mesh = obj.data
    while len(mesh.uv_layers) > 1:
        mesh.uv_layers.remove(mesh.uv_layers[-1])
    # Color lives in materials; extra UV sets only inflate the file.
    if len(mesh.uv_layers) == 1 and not any(slot.material and slot.material.use_nodes for slot in obj.material_slots):
        pass

bpy.ops.object.select_all(action="DESELECT")
before = 0
after = 0
for obj in meshes:
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    before += tris
    if tris > 2500:
        ratio = 0.08 if tris > 20000 else 0.28
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        mod = obj.modifiers.new("Lite", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.select_set(False)
    mesh = obj.data
    mesh.calc_loop_triangles()
    after += len(mesh.loop_triangles)

print({"tris_before": before, "tris_after": after})

# Export a compressed GLB. Draco keeps the city readable at a much smaller download.
kwargs = dict(
    filepath=str(OUT),
    export_format="GLB",
    export_apply=True,
    export_yup=True,
    export_texcoords=False,
    export_normals=True,
    export_materials="EXPORT",
    export_cameras=False,
    export_lights=False,
)
try:
    bpy.ops.export_scene.gltf(
        **kwargs,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=7,
    )
    print("draco", True)
except TypeError as err:
    print("draco_unavailable", err)
    bpy.ops.export_scene.gltf(**kwargs)

print({"bytes": OUT.stat().st_size if OUT.exists() else 0})

# Preview the optimized scene from the same kind of isometric view.
from mathutils import Vector

mins = Vector((1e18, 1e18, 1e18))
maxs = Vector((-1e18, -1e18, -1e18))
for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    for corner in obj.bound_box:
        world = obj.matrix_world @ Vector(corner)
        mins = Vector((min(mins.x, world.x), min(mins.y, world.y), min(mins.z, world.z)))
        maxs = Vector((max(maxs.x, world.x), max(maxs.y, world.y), max(maxs.z, world.z)))
center = (mins + maxs) * 0.5
size = maxs - mins
scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"
world = bpy.data.worlds.new("LiteWorld")
scene.world = world
world.color = (0.62, 0.70, 0.76)
cam_data = bpy.data.cameras.new("LiteCam")
cam = bpy.data.objects.new("LiteCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 35
cam_data.clip_end = max(size) * 8
radius = max(size.x, size.y, size.z) * 0.85
cam.location = (center.x + radius, center.y - radius, center.z + radius * 0.72)
direction = center - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
scene.render.filepath = str(PREVIEW)
bpy.ops.render.render(write_still=True)
print("preview", PREVIEW)
