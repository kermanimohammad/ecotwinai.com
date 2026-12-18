"""Shrink the lite city: drop buried geometry, halve trees, bake colors."""
import math
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SRC = Path(r"E:\Projects\Ecotwin\Website\models\compare\low-poly-city-lite.glb")
OUT = Path(r"E:\Projects\Ecotwin\Website\models\low-poly-city-small.glb")
PREVIEW = Path(r"E:\Projects\Ecotwin\Website\models\inspect\low-poly-city-small-iso.png")
TREE_RADIUS = 18.0


def world_z(obj, co):
    return (obj.matrix_world @ co).z


def mesh_image(obj):
    for mat in obj.data.materials:
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE" and node.image:
                return node.image
    return None


def sample_image(image, pixels, u, v):
    width, height = image.size
    u = u - math.floor(u)
    v = v - math.floor(v)
    x = min(width - 1, max(0, int(u * (width - 1))))
    y = min(height - 1, max(0, int(v * (height - 1))))
    index = (y * width + x) * 4
    return pixels[index], pixels[index + 1], pixels[index + 2]


def delete_faces(obj, face_indices):
    if not face_indices:
        return 0
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    doomed = [bm.faces[i] for i in face_indices if i < len(bm.faces)]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(obj.data)
    obj.data.update()
    bm.free()
    return len(doomed)


def welded_groups(obj, dist=0.08):
    """Group original vertices that touch or share a welded position."""
    mesh = obj.data
    parent = list(range(len(mesh.vertices)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for poly in mesh.polygons:
        verts = list(poly.vertices)
        for other in verts[1:]:
            union(verts[0], other)

    buckets = {}
    scale = 1.0 / dist
    matrix = obj.matrix_world
    for vert in mesh.vertices:
        world = matrix @ vert.co
        key = (round(world.x * scale), round(world.y * scale), round(world.z * scale))
        buckets.setdefault(key, []).append(vert.index)
    for group in buckets.values():
        for other in group[1:]:
            union(group[0], other)

    groups = {}
    for vert in mesh.vertices:
        groups.setdefault(find(vert.index), []).append(vert.index)
    return list(groups.values())


def group_bounds(obj, indices):
    matrix = obj.matrix_world
    points = [matrix @ obj.data.vertices[i].co for i in indices]
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    zs = [p.z for p in points]
    return {
        "minz": min(zs),
        "maxz": max(zs),
        "sx": max(xs) - min(xs),
        "sy": max(ys) - min(ys),
        "sz": max(zs) - min(zs),
        "cx": (min(xs) + max(xs)) * 0.5,
        "cy": (min(ys) + max(ys)) * 0.5,
        "cz": (min(zs) + max(zs)) * 0.5,
        "n": len(indices),
    }


def faces_for_verts(obj, vert_ids):
    wanted = set(vert_ids)
    faces = []
    for poly in obj.data.polygons:
        if any(index in wanted for index in poly.vertices):
            faces.append(poly.index)
    return faces


def remove_underground(obj):
    mesh = obj.data
    below = []
    for poly in mesh.polygons:
        zs = [world_z(obj, mesh.vertices[i].co) for i in poly.vertices]
        if max(zs) < -0.4:
            below.append(poly.index)
    removed = delete_faces(obj, below)

    # The city skirt is one wide island whose top sits near z=0.
    skirt_faces = []
    for indices in welded_groups(obj):
        bounds = group_bounds(obj, indices)
        wide = max(bounds["sx"], bounds["sy"]) > 1000
        buried = bounds["minz"] < -8 and bounds["maxz"] < 1.2
        if buried or (wide and bounds["minz"] < -8):
            skirt_faces.extend(faces_for_verts(obj, indices))
    removed += delete_faces(obj, skirt_faces)
    return removed


def island_color(obj, indices, image, pixels, uv_layer):
    wanted = set(indices)
    colors = []
    mesh = obj.data
    for poly in mesh.polygons:
        if not any(index in wanted for index in poly.vertices):
            continue
        us = []
        vs = []
        for loop_index in poly.loop_indices:
            uv = uv_layer[loop_index].uv
            us.append(uv.x)
            vs.append(uv.y)
        colors.append(sample_image(image, pixels, sum(us) / len(us), sum(vs) / len(vs)))
        if len(colors) >= 8:
            break
    if not colors:
        return None
    return tuple(sum(channel[i] for channel in colors) / len(colors) for i in range(3))


def remove_rocks(obj):
    image = mesh_image(obj)
    if image is None or not obj.data.uv_layers:
        return 0
    pixels = list(image.pixels)
    uv_layer = obj.data.uv_layers.active.data
    rock_faces = []
    rocks = 0
    for indices in welded_groups(obj):
        bounds = group_bounds(obj, indices)
        span = max(bounds["sx"], bounds["sy"])
        if bounds["n"] > 48 or span > 36 or bounds["sz"] < 1.2:
            continue
        if bounds["maxz"] < -0.4 or bounds["minz"] > 8:
            continue
        color = island_color(obj, indices, image, pixels, uv_layer)
        if color is None:
            continue
        red, green, blue = color
        grassy = green > red + 0.04 and green > blue + 0.03
        if grassy:
            continue
        # Rocks and dirt chips are gray or brown and sit on the rim.
        rock_faces.extend(faces_for_verts(obj, indices))
        rocks += 1
    delete_faces(obj, rock_faces)
    return rocks


def tree_islands():
    islands = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith("Trees"):
            continue
        for indices in welded_groups(obj):
            bounds = group_bounds(obj, indices)
            islands.append({"obj": obj, "indices": indices, **bounds})
    return islands


def cluster_trees(islands, radius):
    parent = list(range(len(islands)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    cell = radius
    grid = {}
    for index, island in enumerate(islands):
        key = (int(island["cx"] // cell), int(island["cy"] // cell))
        grid.setdefault(key, []).append(index)
    radius2 = radius * radius
    for index, island in enumerate(islands):
        gx = int(island["cx"] // cell)
        gy = int(island["cy"] // cell)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for other in grid.get((gx + dx, gy + dy), []):
                    if other <= index:
                        continue
                    peer = islands[other]
                    ddx = island["cx"] - peer["cx"]
                    ddy = island["cy"] - peer["cy"]
                    if ddx * ddx + ddy * ddy > radius2:
                        continue
                    # Keep stacked canopy pieces together, separate distant rows.
                    if island["maxz"] < peer["minz"] - 30 or peer["maxz"] < island["minz"] - 30:
                        continue
                    union(index, other)
    groups = {}
    for index in range(len(islands)):
        groups.setdefault(find(index), []).append(index)
    return list(groups.values())


def halve_trees(islands, clusters):
    ranked = []
    for cluster in clusters:
        cx = sum(islands[i]["cx"] for i in cluster) / len(cluster)
        cy = sum(islands[i]["cy"] for i in cluster) / len(cluster)
        ranked.append((cx, cy, cluster))
    ranked.sort()
    drop = set()
    for order, (_, _, cluster) in enumerate(ranked):
        if order % 2 == 1:
            drop.update(cluster)
    by_obj = {}
    for index in drop:
        island = islands[index]
        by_obj.setdefault(island["obj"].name, set()).update(island["indices"])
    removed_faces = 0
    for name, vert_ids in by_obj.items():
        obj = bpy.data.objects[name]
        removed_faces += delete_faces(obj, faces_for_verts(obj, vert_ids))
    return len(ranked), len(ranked) - len(ranked) // 2, removed_faces


def face_tint(obj, poly, image, pixels, uv_layer, leafy):
    samples = []
    coords = [uv_layer[i].uv for i in poly.loop_indices]
    center_u = sum(uv.x for uv in coords) / len(coords)
    center_v = sum(uv.y for uv in coords) / len(coords)
    probes = [(center_u, center_v)]
    for uv in coords:
        probes.append((center_u * 0.65 + uv.x * 0.35, center_v * 0.65 + uv.y * 0.35))
    for u, v in probes:
        color = sample_image(image, pixels, u, v)
        if leafy and max(color) < 0.05:
            continue
        samples.append(color)
    if not samples:
        samples.append(sample_image(image, pixels, center_u, center_v))
    return tuple(sum(color[i] for color in samples) / len(samples) for i in range(3))


PALETTE = {}


def palette_material(color):
    key = tuple(max(0, min(12, int(round(channel * 12)))) for channel in color)
    material = PALETTE.get(key)
    if material:
        return material
    tint = tuple(channel / 12 for channel in key)
    material = bpy.data.materials.new("Color_%d_%d_%d" % key)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*tint, 1)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    if hasattr(material, "blend_method"):
        material.blend_method = "OPAQUE"
    PALETTE[key] = material
    return material


def assign_palette(obj):
    mesh = obj.data
    image = mesh_image(obj)
    mesh.materials.clear()
    slots = {}
    if image is None or not mesh.uv_layers:
        mesh.materials.append(palette_material((0.72, 0.74, 0.76)))
        for poly in mesh.polygons:
            poly.material_index = 0
    else:
        pixels = list(image.pixels)
        uv_layer = mesh.uv_layers.active.data
        for poly in mesh.polygons:
            tint = face_tint(obj, poly, image, pixels, uv_layer, False)
            material = palette_material(tint)
            index = slots.get(material.name)
            if index is None:
                mesh.materials.append(material)
                index = len(mesh.materials) - 1
                slots[material.name] = index
            poly.material_index = index
    if mesh.uv_layers:
        while mesh.uv_layers:
            mesh.uv_layers.remove(mesh.uv_layers[0])


def kept_tree_clusters(islands, clusters):
    ranked = []
    for cluster in clusters:
        cx = sum(islands[i]["cx"] for i in cluster) / len(cluster)
        cy = sum(islands[i]["cy"] for i in cluster) / len(cluster)
        ranked.append((cx, cy, cluster))
    ranked.sort()
    kept = []
    for order, (_, _, cluster) in enumerate(ranked):
        if order % 2 == 0:
            kept.append(cluster)
    return kept


def rebuild_trees(islands, clusters):
    kept = kept_tree_clusters(islands, clusters)
    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj.name.startswith("Trees"):
            bpy.data.objects.remove(obj, do_unlink=True)
    greens = [
        palette_material((0.10, 0.26, 0.07)),
        palette_material((0.14, 0.32, 0.08)),
        palette_material((0.08, 0.22, 0.06)),
    ]
    made = []
    for index, cluster in enumerate(kept):
        members = [islands[i] for i in cluster]
        minx = min(item["cx"] - item["sx"] * 0.5 for item in members)
        maxx = max(item["cx"] + item["sx"] * 0.5 for item in members)
        miny = min(item["cy"] - item["sy"] * 0.5 for item in members)
        maxy = max(item["cy"] + item["sy"] * 0.5 for item in members)
        minz = min(item["minz"] for item in members)
        maxz = max(item["maxz"] for item in members)
        sx = max(8.0, maxx - minx)
        sy = max(8.0, maxy - miny)
        sz = max(10.0, maxz - minz)
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=1,
            radius=1.0,
            location=((minx + maxx) * 0.5, (miny + maxy) * 0.5, minz + sz * 0.55),
        )
        canopy = bpy.context.object
        canopy.name = "TreeCanopy"
        canopy.scale = (sx * 0.34, sy * 0.34, sz * 0.36)
        canopy.data.materials.append(greens[index % len(greens)])
        made.append(canopy)
    if not made:
        return 0
    bpy.ops.object.select_all(action="DESELECT")
    for canopy in made:
        canopy.select_set(True)
    bpy.context.view_layer.objects.active = made[0]
    bpy.ops.object.join()
    joined = bpy.context.object
    joined.name = "Trees"
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return len(kept)


def render_preview(path):
    meshes = [obj for obj in bpy.context.scene.objects if obj.type == "MESH"]
    mins = Vector((1e18, 1e18, 1e18))
    maxs = Vector((-1e18, -1e18, -1e18))
    for obj in meshes:
        if obj.name.startswith(("Buildings", "Road", "Pavement", "Cars", "Elements")):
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
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("SmallWorld")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes["Background"]
    background.inputs[0].default_value = (0.18, 0.24, 0.30, 1)
    background.inputs[1].default_value = 0.8
    light_data = bpy.data.lights.new("Key", "SUN")
    light_data.energy = 4.0
    light = bpy.data.objects.new("Key", light_data)
    scene.collection.objects.link(light)
    light.rotation_euler = (0.85, 0.15, 0.7)
    cam_data = bpy.data.cameras.new("SmallCam")
    cam = bpy.data.objects.new("SmallCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam_data.lens = 40
    cam_data.clip_end = max(size) * 10
    radius = max(size.x, size.y, size.z) * 0.95
    cam.location = (center.x + radius, center.y - radius, center.z + radius * 0.7)
    direction = center - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC))

    underground = 0
    rocks = 0
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH":
            continue
        if obj.name.startswith(("Ground", "Elements", "Pavement", "Road")):
            underground += remove_underground(obj)
        if obj.name.startswith("GroundBox"):
            rocks += remove_rocks(obj)
    print({"underground_faces": underground, "rocks": rocks}, flush=True)

    islands = tree_islands()
    clusters = cluster_trees(islands, TREE_RADIUS)
    print({"tree_clusters": len(clusters)}, flush=True)

    for obj in list(bpy.context.scene.objects):
        if obj.type == "MESH" and obj.name.startswith("Trees"):
            continue
        if obj.type == "MESH" and len(obj.data.polygons) == 0:
            bpy.data.objects.remove(obj, do_unlink=True)
            continue
        if obj.type == "MESH":
            assign_palette(obj)

    trees = rebuild_trees(islands, clusters)
    print({"trees_kept": trees, "palette": len(PALETTE)}, flush=True)

    shared = bpy.data.materials.new("CityColor")
    shared.use_nodes = True
    bsdf = shared.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.62
    attr_node = shared.node_tree.nodes.new("ShaderNodeVertexColor")
    attr_node.layer_name = "Col"
    shared.node_tree.links.new(attr_node.outputs["Color"], bsdf.inputs["Base Color"])

    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        mesh = obj.data
        colors = []
        for poly in mesh.polygons:
            mat = mesh.materials[poly.material_index] if mesh.materials else None
            if mat and mat.use_nodes:
                base = mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value
                colors.append((base[0], base[1], base[2], 1.0))
            else:
                colors.append((0.7, 0.7, 0.7, 1.0))
        while mesh.color_attributes:
            mesh.color_attributes.remove(mesh.color_attributes[0])
        attr = mesh.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        for poly, color in zip(mesh.polygons, colors):
            for loop_index in poly.loop_indices:
                attr.data[loop_index].color = color
        mesh.materials.clear()
        mesh.materials.append(shared)

    tris = 0
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        obj.data.calc_loop_triangles()
        tris += len(obj.data.loop_triangles)
    print({"tris": tris}, flush=True)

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
        export_vertex_color="ACTIVE",
    )
    bpy.ops.export_scene.gltf(
        **kwargs,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=6,
    )
    print({"bytes": OUT.stat().st_size if OUT.exists() else 0}, flush=True)
    render_preview(PREVIEW)
    print("preview", PREVIEW)


if __name__ == "__main__":
    main()
