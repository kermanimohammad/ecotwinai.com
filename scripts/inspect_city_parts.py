"""Find underground pieces, rocks, and tree structure in the current city."""
import bpy
import bmesh
from mathutils import Vector

SRC = r"E:\Projects\Ecotwin\Website\models\low-poly-city-lite.glb"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)

for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    if not obj.name.startswith(("GroundBox", "Elements", "Trees", "GroundPlane")):
        continue
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    islands = 0
    seen = set()
    low_islands = 0
    for vert in bm.verts:
        if vert.index in seen:
            continue
        stack = [vert]
        seen.add(vert.index)
        zs = []
        while stack:
            current = stack.pop()
            world = obj.matrix_world @ current.co
            zs.append(world.z)
            for edge in current.link_edges:
                other = edge.other_vert(current)
                if other.index not in seen:
                    seen.add(other.index)
                    stack.append(other)
        islands += 1
        if min(zs) < -20:
            low_islands += 1
    print(
        obj.name,
        "islands",
        islands,
        "low_islands",
        low_islands,
        "faces",
        len(bm.faces),
    )
    bm.free()
