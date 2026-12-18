"""Import the downloaded city pack and render inspection views."""
import math
from pathlib import Path

import bpy
from mathutils import Vector

SRC = Path(r"C:\Users\Kermani_Concordia\Downloads\low_poly_city_pack.glb")
OUT_DIR = Path(r"E:\Projects\Ecotwin\Website\models\inspect")
OUT_DIR.mkdir(parents=True, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))

meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
tris = 0
verts = 0
for obj in meshes:
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris += len(mesh.loop_triangles)
    verts += len(mesh.vertices)

mins = Vector((1e18, 1e18, 1e18))
maxs = Vector((-1e18, -1e18, -1e18))
for obj in meshes:
    for corner in obj.bound_box:
        world = obj.matrix_world @ Vector(corner)
        mins.x, mins.y, mins.z = min(mins.x, world.x), min(mins.y, world.y), min(mins.z, world.z)
        maxs.x, maxs.y, maxs.z = max(maxs.x, world.x), max(maxs.y, world.y), max(maxs.z, world.z)

size = maxs - mins
center = (mins + maxs) * 0.5
print({
    "objects": len(bpy.context.scene.objects),
    "meshes": len(meshes),
    "verts": verts,
    "tris": tris,
    "materials": len(bpy.data.materials),
    "images": len(bpy.data.images),
    "bounds_min": tuple(round(v, 2) for v in mins),
    "bounds_max": tuple(round(v, 2) for v in maxs),
    "size": tuple(round(v, 2) for v in size),
})

# Largest meshes by triangle count
ranked = []
for obj in meshes:
    obj.data.calc_loop_triangles()
    ranked.append((len(obj.data.loop_triangles), obj.name, tuple(round(v, 1) for v in obj.dimensions)))
ranked.sort(reverse=True)
for row in ranked[:12]:
    print("heavy", row)

scene = bpy.context.scene
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.render.resolution_x = 1280
scene.render.resolution_y = 800
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"

world = bpy.data.worlds.new("InspectWorld")
scene.world = world
world.color = (0.62, 0.70, 0.76)

cam_data = bpy.data.cameras.new("InspectCam")
cam = bpy.data.objects.new("InspectCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.lens = 35
cam_data.clip_end = max(size) * 8

radius = max(size.x, size.y, size.z) * 0.85
views = {
    "iso": (center.x + radius, center.y - radius, center.z + radius * 0.72),
    "top": (center.x, center.y - 0.01, center.z + radius * 1.35),
}
for name, loc in views.items():
    cam.location = loc
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT_DIR / f"city-pack-{name}.png")
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)

bpy.ops.wm.save_as_mainfile(filepath=str(OUT_DIR / "city-pack-source.blend"))
print("saved blend")
