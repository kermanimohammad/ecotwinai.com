"""Split turbine rotors and a set of road cars so the hero can animate them."""
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

SRC = Path(r"E:\Projects\Ecotwin\Website\models\compare\low-poly-city-color.glb")
OUT = Path(r"E:\Projects\Ecotwin\Website\models\low-poly-city-lite.glb")
MAX_CARS = 40


def welded_groups(obj, dist=0.18):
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


def group_info(obj, indices):
    matrix = obj.matrix_world
    points = [matrix @ obj.data.vertices[i].co for i in indices]
    xs = [p.x for p in points]
    ys = [p.y for p in points]
    zs = [p.z for p in points]
    faces = []
    wanted = set(indices)
    for poly in obj.data.polygons:
        if any(index in wanted for index in poly.vertices):
            faces.append(poly.index)
    return {
        "faces": faces,
        "minz": min(zs),
        "maxz": max(zs),
        "sx": max(xs) - min(xs),
        "sy": max(ys) - min(ys),
        "sz": max(zs) - min(zs),
        "cx": (min(xs) + max(xs)) * 0.5,
        "cy": (min(ys) + max(ys)) * 0.5,
        "cz": (min(zs) + max(zs)) * 0.5,
    }


def extract_faces(obj, face_indices, name):
    if not face_indices:
        return None
    mesh = obj.data
    new_mesh = mesh.copy()
    new_obj = obj.copy()
    new_obj.data = new_mesh
    new_obj.name = name
    bpy.context.scene.collection.objects.link(new_obj)

    keep = set(face_indices)
    bm = bmesh.new()
    bm.from_mesh(new_mesh)
    bm.faces.ensure_lookup_table()
    doomed = [face for face in bm.faces if face.index not in keep]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(new_mesh)
    new_mesh.update()
    bm.free()
    return new_obj


def delete_faces(obj, face_indices):
    if not face_indices:
        return
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    doomed = [bm.faces[i] for i in face_indices if i < len(bm.faces)]
    bmesh.ops.delete(bm, geom=doomed, context="FACES")
    loose = [vert for vert in bm.verts if not vert.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(mesh)
    mesh.update()
    bm.free()


def set_origin_to_bounds(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    obj.select_set(False)


def set_origin_world(obj, world_point):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.context.scene.cursor.location = world_point
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.select_set(False)


def extract_turbine_rotors(building):
    islands = [group_info(building, indices) for indices in welded_groups(building, 0.25)]
    towers = [
        item
        for item in islands
        if item["minz"] < 50
        and item["maxz"] > 500
        and max(item["sx"], item["sy"]) < 80
    ]
    towers.sort(key=lambda item: item["cx"])
    created = []
    rotor_faces = []
    for order, tower in enumerate(towers):
        hx, hy = tower["cx"], tower["cy"]
        nacelles = [
            item
            for item in islands
            if (item["cx"] - hx) ** 2 + (item["cy"] - hy) ** 2 < 90 ** 2
            and item["minz"] > 500
            and item["sz"] < 45
            and 50 < max(item["sx"], item["sy"]) < 120
        ]
        blades = []
        for item in islands:
            if item is tower:
                continue
            if (item["cx"] - hx) ** 2 + (item["cy"] - hy) ** 2 > 300 ** 2:
                continue
            if item["maxz"] < 500:
                continue
            if item["minz"] < 200:
                continue
            span = max(item["sx"], item["sy"], item["sz"])
            if span < 80:
                continue
            blades.append(item)
        if len(blades) < 2:
            continue
        faces = []
        for blade in blades:
            faces.extend(blade["faces"])
        faces = sorted(set(faces))
        rotor = extract_faces(building, faces, "TurbineRotor_%02d" % order)
        if not rotor:
            continue
        if nacelles:
            hub = Vector((nacelles[0]["cx"], nacelles[0]["cy"], nacelles[0]["cz"]))
        else:
            hub = Vector((hx, hy, 580.0))
        set_origin_world(rotor, hub)
        created.append(rotor)
        rotor_faces.extend(faces)
        print(
            {
                "rotor": order,
                "blades": len(blades),
                "faces": len(faces),
                "hub": (round(hub.x, 1), round(hub.y, 1), round(hub.z, 1)),
            },
            flush=True,
        )
    delete_faces(building, rotor_faces)
    return created


def road_points():
    points = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH" or not obj.name.startswith("Road"):
            continue
        matrix = obj.matrix_world
        step = max(1, len(obj.data.vertices) // 4000)
        for index, vert in enumerate(obj.data.vertices):
            if index % step:
                continue
            world = matrix @ vert.co
            points.append((world.x, world.y))
    return points


def near_road(x, y, points, radius=70.0):
    radius2 = radius * radius
    for px, py in points:
        dx = x - px
        dy = y - py
        if dx * dx + dy * dy <= radius2:
            return True
    return False


def cluster_cars(parts, radius=30.0):
    parent = list(range(len(parts)))

    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    radius2 = radius * radius
    for i, a in enumerate(parts):
        for j in range(i + 1, len(parts)):
            b = parts[j]
            dx = a["cx"] - b["cx"]
            dy = a["cy"] - b["cy"]
            if dx * dx + dy * dy <= radius2 and abs(a["cz"] - b["cz"]) < 24:
                union(i, j)
    groups = {}
    for index in range(len(parts)):
        groups.setdefault(find(index), []).append(index)
    return list(groups.values())


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SRC))

    building = bpy.data.objects.get("Buildings_04_Buildings_04_0")
    if building:
        created = extract_turbine_rotors(building)
        print({"rotors": len(created)}, flush=True)

    roads = road_points()
    car_parts = []
    for obj in list(bpy.context.scene.objects):
        if obj.type != "MESH" or not obj.name.startswith("Cars"):
            continue
        for indices in welded_groups(obj, 0.12):
            info = group_info(obj, indices)
            info["obj"] = obj
            car_parts.append(info)

    clusters = cluster_cars(car_parts)
    candidates = []
    for cluster in clusters:
        members = [car_parts[i] for i in cluster]
        cx = sum(item["cx"] for item in members) / len(members)
        cy = sum(item["cy"] for item in members) / len(members)
        span = max(
            max(item["cx"] + max(item["sx"], item["sy"]) * 0.5 for item in members)
            - min(item["cx"] - max(item["sx"], item["sy"]) * 0.5 for item in members),
            1,
        )
        if span < 12 or span > 260:
            continue
        if not near_road(cx, cy, roads):
            continue
        candidates.append((cx, cy, members))
    candidates.sort()

    chosen = []
    for cx, cy, members in candidates:
        if any((cx - ox) ** 2 + (cy - oy) ** 2 < 95 ** 2 for ox, oy, _ in chosen):
            continue
        chosen.append((cx, cy, members))
        if len(chosen) >= MAX_CARS:
            break

    removals = {}
    car_count = 0
    for order, (_, _, members) in enumerate(chosen):
        faces_by_obj = {}
        for item in members:
            faces_by_obj.setdefault(item["obj"].name, []).extend(item["faces"])
        pieces = []
        for obj_name, faces in faces_by_obj.items():
            unique = sorted(set(faces))
            piece = extract_faces(bpy.data.objects[obj_name], unique, "CarPiece")
            if piece:
                pieces.append(piece)
            removals.setdefault(obj_name, []).extend(unique)
        if not pieces:
            continue
        bpy.ops.object.select_all(action="DESELECT")
        for piece in pieces:
            piece.select_set(True)
        bpy.context.view_layer.objects.active = pieces[0]
        if len(pieces) > 1:
            bpy.ops.object.join()
        car = bpy.context.object
        car.name = "Car_%02d" % order
        set_origin_to_bounds(car)
        car_count += 1
    for obj_name, faces in removals.items():
        delete_faces(bpy.data.objects[obj_name], sorted(set(faces)))
    print({"cars": car_count, "candidates": len(candidates)}, flush=True)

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


if __name__ == "__main__":
    main()
