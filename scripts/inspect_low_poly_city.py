"""Inspect the downloaded low-poly city and render a preview."""
from pathlib import Path

import bpy
from mathutils import Vector

SRC = Path(
    r"E:\Program Source\3DRipper\Downloads\AlexanderKovalevSvitlanaPrylepska\01- Low.Poly.City\c5f3bb50fed947e8891b236bc85b4f7d.gltf"
)
PREVIEW = Path(r"E:\Projects\Ecotwin\Website\models\inspect\low-poly-city-iso.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
rows = []
total_tris = 0
total_verts = 0
for obj in meshes:
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = len(mesh.loop_triangles)
    total_tris += tris
    total_verts += len(mesh.vertices)
    rows.append((tris, len(mesh.vertices), obj.name, len(obj.material_slots)))

rows.sort(reverse=True)
print({"meshes": len(meshes), "verts": total_verts, "tris": total_tris, "materials": len(bpy.data.materials), "images": len(bpy.data.images)})
print("TOP_MESHES")
for row in rows[:25]:
    print(row)

print("IMAGES")
for image in bpy.data.images:
    print(image.name, tuple(image.size), image.filepath)

mins = Vector((1e18, 1e18, 1e18))
maxs = Vector((-1e18, -1e18, -1e18))
for obj in meshes:
    for corner in obj.bound_box:
        world = obj.matrix_world @ Vector(corner)
        mins.x = min(mins.x, world.x)
        mins.y = min(mins.y, world.y)
        mins.z = min(mins.z, world.z)
        maxs.x = max(maxs.x, world.x)
        maxs.y = max(maxs.y, world.y)
        maxs.z = max(maxs.z, world.z)
size = maxs - mins
print({"bounds_min": tuple(mins), "bounds_max": tuple(maxs), "size": tuple(size)})

center = (mins + maxs) * 0.5
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
world = bpy.data.worlds.new("InspectWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.55, 0.64, 0.72, 1)
bg.inputs[1].default_value = 1.0

light_data = bpy.data.lights.new("Key", "SUN")
light_data.energy = 3.2
light = bpy.data.objects.new("Key", light_data)
scene.collection.objects.link(light)
light.rotation_euler = (0.7, 0.2, 0.6)

cam_data = bpy.data.cameras.new("InspectCam")
cam = bpy.data.objects.new("InspectCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 35
cam_data.clip_end = max(size) * 8
radius = max(size.x, size.y, size.z) * 0.72
cam.location = (center.x + radius, center.y - radius, center.z + radius * 0.62)
direction = center - cam.location
cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
PREVIEW.parent.mkdir(parents=True, exist_ok=True)
scene.render.filepath = str(PREVIEW)
bpy.ops.render.render(write_still=True)
print("preview", PREVIEW)
