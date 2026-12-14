bl_info = {
    "name": "Kitbash House Generator",
    "author": "GameDev Assistant",
    "version": (3, 14),
    "blender": (3, 6, 0),
    "location": "View3D > N-Panel > House Gen",
    "description": "Процедурный генератор домов (Exterior/Interior/Foundation, 45° митра углов, Shade Flat) + экспорт каталога и импорт JSON",
    "category": "Object",
}

import bpy
import bmesh
import os
import re
import json
import random
import math
from bpy_extras.io_utils import ExportHelper, ImportHelper
from mathutils import Vector

FLOOR_DEFS = [
    ("Floor_4x4", 4, 4),
    ("Floor_3x4", 3, 4),
    ("Floor_2x4", 2, 4),
    ("Floor_3x3", 3, 3),
    ("Floor_2x3", 2, 3),
    ("Floor_2x2", 2, 2),
]

JSON_MODULE_ALIASES = {
    "Wall_2m": ["Wall_2m", "Wall_1", "Wall1"],
    "Wall_3m": ["Wall_3m", "Wall_2", "Wall2"],
    "Wall_4m": ["Wall_4m", "Wall_3", "Wall3"],
    "Wall_1": ["Wall_1", "Wall1", "Wall_2m"],
    "Wall_2": ["Wall_2", "Wall2", "Wall_3m"],
    "Wall_3": ["Wall_3", "Wall3", "Wall_4m"],
    "Window_2m": ["Window_2m", "Window_1", "Window1"],
    "Window_3m": ["Window_3m", "Window_2", "Window2"],
    "Window_4m": ["Window_4m", "Window_3", "Window3"],
    "Window_1": ["Window_1", "Window1", "Window_2m"],
    "Window_2": ["Window_2", "Window2", "Window_3m"],
    "Window_3": ["Window_3", "Window3", "Window_4m"],
    "Door_2m": ["Door_2m", "Door_1", "Door1"],
    "Door_3m": ["Door_3m", "Door_2", "Door2"],
    "Door_4m": ["Door_4m", "Door_3", "Door3"],
    "Door_1": ["Door_1", "Door1", "Door_2m"],
    "Door_2": ["Door_2", "Door2", "Door_3m"],
    "Door_3": ["Door_3", "Door3", "Door_4m"],
    "Foundation_2m": ["Foundation_2m", "Foundation_1", "Foundation1", "Found_1", "Found_2m"],
    "Foundation_3m": ["Foundation_3m", "Foundation_2", "Foundation2", "Found_2", "Found_3m"],
    "Foundation_4m": ["Foundation_4m", "Foundation_3", "Foundation3", "Found_3", "Found_4m"],
    "Foundation_1": ["Foundation_1", "Foundation1", "Foundation_2m"],
    "Foundation_2": ["Foundation_2", "Foundation2", "Foundation_3m"],
    "Foundation_3": ["Foundation_3", "Foundation3", "Foundation_4m"],
    "Floor_2x2": ["Floor_2x2"],
    "Floor_3x3": ["Floor_3x3"],
    "Floor_4x4": ["Floor_4x4"],
    "Floor_2x3": ["Floor_2x3"],
    "Floor_2x4": ["Floor_2x4"],
    "Floor_3x4": ["Floor_3x4"],
}


# ==========================================
# 1. ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ГЕОМЕТРИИ И КОЛЛЕКЦИЙ
# ==========================================

def get_mesh_bounds(obj):
    if obj.type != 'MESH' or not obj.data.vertices:
        return {
            'min_x': 0.0, 'max_x': 0.0, 'size_x': 0.0,
            'min_y': 0.0, 'max_y': 0.0, 'size_y': 0.0,
            'min_z': 0.0, 'max_z': 0.0, 'size_z': 0.0,
        }
    bbox = [Vector(corner) for corner in obj.bound_box]
    xs = [v.x for v in bbox]
    ys = [v.y for v in bbox]
    zs = [v.z for v in bbox]
    return {
        'min_x': min(xs), 'max_x': max(xs), 'size_x': max(xs) - min(xs),
        'min_y': min(ys), 'max_y': max(ys), 'size_y': max(ys) - min(ys),
        'min_z': min(zs), 'max_z': max(zs), 'size_z': max(zs) - min(zs),
    }


def get_module_thickness(obj, fallback=0.3):
    b = get_mesh_bounds(obj)
    t = min(abs(b['size_x']), abs(b['size_y']))
    return t if t > 0.01 else fallback


def iter_collection_objects_with_path(col, path=None, seen=None):
    if path is None:
        path = []
    if seen is None:
        seen = set()
    if col.name in seen:
        return
    seen.add(col.name)

    current_path = path + [col.name]
    for obj in col.objects:
        yield obj, current_path
    for child in col.children:
        yield from iter_collection_objects_with_path(child, current_path, seen)


def iter_collection_objects(col):
    for obj, _ in iter_collection_objects_with_path(col):
        yield obj, _


def find_root_collection(name):
    if not name:
        return None
    col = bpy.data.collections.get(name)
    if col:
        return col
    for c in bpy.data.collections:
        if c.name.lower() == name.lower():
            return c
    return None


def resolve_kitbash_object(module_name, assets_dict):
    if not module_name:
        return None
    candidates = JSON_MODULE_ALIASES.get(module_name, [module_name])
    if module_name not in candidates:
        candidates = [module_name] + candidates
    for name in candidates:
        if name in assets_dict:
            return assets_dict[name]
        obj = bpy.data.objects.get(name)
        if obj and obj.type == 'MESH':
            return obj
    return None


def partition_length(total_len):
    total_len = int(round(total_len))
    if total_len < 2:
        return []
    dp = {0: []}
    for i in range(2, total_len + 1):
        for step in (4, 3, 2):
            if (i - step) in dp:
                dp[i] = sorted(dp[i - step] + [step], reverse=True)
                break
    return dp.get(total_len, [])


def len_to_suffix(length):
    return {2: '1', 3: '2', 4: '3'}.get(length, '1')


def get_or_create_collection(name, parent=None):
    if parent is not None:
        for child in parent.children:
            if child.name == name or child.name.startswith(name + "."):
                return child
        col = bpy.data.collections.new(name)
        parent.children.link(col)
        return col

    col = bpy.data.collections.get(name)
    if col:
        if col.name not in bpy.context.scene.collection.children:
            try:
                bpy.context.scene.collection.children.link(col)
            except Exception:
                pass
        return col

    for c in bpy.data.collections:
        if c.name.lower() == name.lower():
            return c

    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def clear_collection_tree(col):
    for child in list(col.children):
        clear_collection_tree(child)
        bpy.data.collections.remove(child)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def spawn_instance(source_obj, collection, location, rot_z_rad, scale=(1.0, 1.0, 1.0), name_prefix=""):
    new_obj = bpy.data.objects.new(name=f"{name_prefix}{source_obj.name}", object_data=source_obj.data)
    new_obj.location = location
    new_obj.rotation_euler = (0.0, 0.0, rot_z_rad)
    new_obj.scale = scale
    collection.objects.link(new_obj)
    return new_obj


def shade_flat_hierarchy(root_col):
    """Принудительно включает Shade Flat на всех мешах коллекции и её подколлекций.
    Исходные ассеты не изменяются: при необходимости создаётся одна плоская копия меша
    и переиспользуется для всех экземпляров."""
    if root_col is None:
        return

    def collect_objs(col):
        res = list(col.objects)
        for ch in col.children:
            res.extend(collect_objs(ch))
        return res

    flat_mesh_cache = {}

    for obj in collect_objs(root_col):
        if obj.type != 'MESH' or not obj.data:
            continue

        mesh = obj.data
        has_smooth = any(p.use_smooth for p in mesh.polygons)
        has_auto = bool(getattr(mesh, "use_auto_smooth", False))
        has_custom = bool(getattr(mesh, "has_custom_normals", False))

        if not (has_smooth or has_auto or has_custom):
            continue

        cache_key = mesh.as_pointer()
        if cache_key not in flat_mesh_cache:
            flat_mesh = mesh.copy()
            for poly in flat_mesh.polygons:
                poly.use_smooth = False
            if hasattr(flat_mesh, "use_auto_smooth"):
                flat_mesh.use_auto_smooth = False
            if getattr(flat_mesh, "has_custom_normals", False):
                try:
                    flat_mesh.free_normals_split()
                except Exception:
                    pass
            flat_mesh.update()
            flat_mesh_cache[cache_key] = flat_mesh

        obj.data = flat_mesh_cache[cache_key]


# ==========================================
# 2. КЛАССИФИКАЦИЯ АССЕТОВ (EXTERIOR / INTERIOR)
# ==========================================

def detect_group_kind_scope(obj, col_path):
    upper_path = [str(c).upper() for c in col_path]

    is_interior = any(
        c.startswith("I_") or "INTERIOR" in c
        for c in upper_path
    )
    is_exterior = any(
        c.startswith("E_") or "EXTERIOR" in c
        for c in upper_path
    )

    group = None
    kind = None

    for c in reversed(upper_path):
        cu = c.upper()
        if "WALL" in cu:
            group, kind = "Walls", "edge"
            break
        if "WINDOW" in cu:
            group, kind = "Windows", "edge"
            break
        if "DOOR" in cu:
            group, kind = "Doors", "edge"
            break
        if "FLOOR" in cu:
            group, kind = "Floors", "floor"
            break
        if "FOUND" in cu:
            group, kind = "Foundation", "foundation_edge"
            break
        if "STAIR" in cu:
            group, kind = "Stairs", "stairs"
            break
        if "PROP" in cu:
            group, kind = "Props", "prop"
            break

    if not group:
        low = obj.name.lower()
        if low.startswith("wall_"):
            group, kind = "Walls", "edge"
        elif low.startswith("window_"):
            group, kind = "Windows", "edge"
        elif low.startswith("door_"):
            group, kind = "Doors", "edge"
        elif low.startswith("floor_"):
            group, kind = "Floors", "floor"
        elif low.startswith(("foundation_", "found_")):
            group, kind = "Foundation", "foundation_edge"
        elif low.startswith("stairs_"):
            group, kind = "Stairs", "stairs"
        elif low.startswith("prop_"):
            group, kind = "Props", "prop"

    scope = None
    if group in ("Walls", "Windows", "Doors"):
        if is_interior:
            scope = "interior"
        elif is_exterior:
            scope = "exterior"
        else:
            low_name = obj.name.lower()
            if re.search(r"\.\d+$", low_name) or low_name.startswith("i_") or "_int" in low_name:
                scope = "interior"
            else:
                scope = "exterior"

    return group, kind, scope


def classify_kitbash_object(obj, col_path):
    b = get_mesh_bounds(obj)
    sx = max(0.5, round(b['size_x'] * 2) / 2)
    sy = max(0.5, round(b['size_y'] * 2) / 2)

    group, kind, scope = detect_group_kind_scope(obj, col_path)
    if not group:
        return None

    if kind == "edge":
        length = max(1, round(max(b['size_x'], b['size_y'])))
        return {
            "id": obj.name,
            "name": obj.name,
            "group": group,
            "kind": "edge",
            "scope": scope or "exterior",
            "len": length
        }

    if kind == "foundation_edge":
        length = max(1, round(max(b['size_x'], b['size_y'])))
        thickness = round(min(b['size_x'], b['size_y']), 2) or 0.3
        return {
            "id": obj.name,
            "name": obj.name,
            "group": "Foundation",
            "kind": "foundation_edge",
            "len": length,
            "thickness": thickness
        }

    if kind == "floor":
        return {
            "id": obj.name,
            "name": obj.name,
            "group": "Floors",
            "kind": "floor",
            "w": max(1, round(b['size_x'])),
            "h": max(1, round(b['size_y']))
        }

    if kind == "stairs":
        return {
            "id": obj.name,
            "name": obj.name,
            "group": "Stairs",
            "kind": "stairs",
            "w": sx,
            "h": sy
        }

    if kind == "prop":
        return {
            "id": obj.name,
            "name": obj.name,
            "group": "Props",
            "kind": "prop",
            "w": sx,
            "h": sy
        }

    return None


def collect_assets(root_col_name):
    assets = {
        "all": {},
        "floor_objects": {},
        "floors_by_name": {},
        "foundations": {},
        "exterior": {"walls": {}, "windows": {}, "doors": {}},
        "interior": {"walls": {}, "windows": {}, "doors": {}},
        "stairs": [],
        "props": [],
    }

    root = find_root_collection(root_col_name)

    if root:
        iterator = list(iter_collection_objects_with_path(root))
    else:
        iterator = []
        for obj in bpy.data.objects:
            if obj.type == 'MESH':
                cols = [c.name for c in obj.users_collection] if obj.users_collection else []
                iterator.append((obj, cols))

    seen = set()
    for obj, col_path in iterator:
        if obj.type != 'MESH' or obj.name in seen:
            continue
        seen.add(obj.name)
        assets["all"][obj.name] = obj

        entry = classify_kitbash_object(obj, col_path)
        if not entry:
            continue

        kind = entry["kind"]
        group = entry["group"]

        if kind == "floor":
            assets["floor_objects"][obj.name] = obj
            assets["floors_by_name"][obj.name] = obj

        elif kind == "foundation_edge":
            length = max(1, round(entry.get("len", 2)))
            assets["foundations"][length] = obj

        elif kind == "edge":
            length = max(1, round(entry.get("len", 2)))
            scope = entry.get("scope", "exterior")
            if scope not in ("exterior", "interior"):
                scope = "exterior"
            if group == "Walls":
                assets[scope]["walls"][length] = obj
            elif group == "Windows":
                assets[scope]["windows"][length] = obj
            elif group == "Doors":
                assets[scope]["doors"][length] = obj

        elif kind == "stairs":
            assets["stairs"].append(obj)

        elif kind == "prop":
            assets["props"].append(obj)

    return assets


# ==========================================
# 3. ПРОЦЕДУРНАЯ ДВУСКАТНАЯ КРЫША
# ==========================================

def create_gable_roof(collection, min_x, min_y, width, depth, top_z, roof_height, overhang):
    mesh = bpy.data.meshes.new(name="Procedural_Roof_Mesh")
    obj = bpy.data.objects.new(name="Procedural_Roof", object_data=mesh)
    collection.objects.link(obj)

    oh = overhang
    w = float(width)
    d = float(depth)
    z0 = float(top_z)
    z1 = z0 + float(roof_height)

    x_min, x_max = min_x - oh, min_x + w + oh
    y_min, y_max = min_y - oh, min_y + d + oh

    if w <= d:
        x_mid = min_x + w * 0.5
        verts = [
            Vector((x_min, y_min, z0)),
            Vector((x_max, y_min, z0)),
            Vector((x_mid, y_min, z1)),
            Vector((x_min, y_max, z0)),
            Vector((x_max, y_max, z0)),
            Vector((x_mid, y_max, z1)),
        ]
        faces = [
            (0, 1, 2),
            (4, 3, 5),
            (0, 2, 5, 3),
            (2, 1, 4, 5),
            (0, 3, 4, 1),
        ]
    else:
        y_mid = min_y + d * 0.5
        verts = [
            Vector((x_min, y_min, z0)),
            Vector((x_min, y_max, z0)),
            Vector((x_min, y_mid, z1)),
            Vector((x_max, y_min, z0)),
            Vector((x_max, y_max, z0)),
            Vector((x_max, y_mid, z1)),
        ]
        faces = [
            (1, 0, 2),
            (3, 4, 5),
            (0, 3, 5, 2),
            (4, 1, 2, 5),
            (0, 1, 4, 3),
        ]

    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = False
    return obj


# ==========================================
# 4. РАСЧЁТ УГЛОВЫХ МИТР (L-УГЛЫ 45°)
# ==========================================

def assign_miters_to_records(records, ext_amount):
    for r in records:
        r['miter_start'] = None
        r['miter_end'] = None

    if len(records) < 2:
        return

    tol = 0.25
    clusters = []

    def get_cluster(pt):
        for cl in clusters:
            if (cl['pt'] - pt).length <= tol:
                return cl
        cl = {'pt': pt.copy(), 'incidences': []}
        clusters.append(cl)
        return cl

    for r in records:
        d = r['dir']
        c_start = get_cluster(r['start'])
        c_start['incidences'].append((r, 'start', d.copy()))
        c_end = get_cluster(r['end'])
        c_end['incidences'].append((r, 'end', -d.copy()))

    for cl in clusters:
        incs = cl['incidences']
        if len(incs) < 2:
            continue

        dirs = [inc[2] for inc in incs]
        has_opposite = False
        for i in range(len(dirs)):
            for j in range(i + 1, len(dirs)):
                if dirs[i].dot(dirs[j]) < -0.8:
                    has_opposite = True
                    break
            if has_opposite:
                break

        if has_opposite:
            continue

        for i in range(len(incs)):
            rec_i, end_i, d_i = incs[i]
            d_other = None
            for j in range(len(incs)):
                if i == j:
                    continue
                if abs(d_i.dot(dirs[j])) < 0.3:
                    d_other = dirs[j]
                    break
            if d_other is not None:
                miter = {
                    'co': cl['pt'].copy(),
                    'no': (d_other - d_i).normalized(),
                    'ext': float(ext_amount)
                }
                if end_i == 'start':
                    rec_i['miter_start'] = miter
                else:
                    rec_i['miter_end'] = miter


# ==========================================
# 5. РАЗМЕЩЕНИЕ МОДУЛЕЙ (С 45° МИТРОЙ)
# ==========================================

def place_wall_module(source_obj, collection, start_pos, direction_vec, z_offset,
                      flip=False, miter_start=None, miter_end=None):
    bounds = get_mesh_bounds(source_obj)
    along_x = bounds['size_x'] >= bounds['size_y']
    target_angle = math.atan2(direction_vec.y, direction_vec.x)

    if along_x:
        rot_z = target_angle + (math.pi if flip else 0.0)
        local_start = Vector((
            bounds['max_x'] if flip else bounds['min_x'],
            (bounds['min_y'] + bounds['max_y']) * 0.5,
            bounds['min_z']
        ))
    else:
        rot_z = target_angle - math.pi / 2.0 + (math.pi if flip else 0.0)
        local_start = Vector((
            (bounds['min_x'] + bounds['max_x']) * 0.5,
            bounds['max_y'] if flip else bounds['min_y'],
            bounds['min_z']
        ))

    cos_a = math.cos(rot_z)
    sin_a = math.sin(rot_z)
    rotated_offset = Vector((
        local_start.x * cos_a - local_start.y * sin_a,
        local_start.x * sin_a + local_start.y * cos_a,
        local_start.z
    ))

    final_pos = Vector((start_pos.x, start_pos.y, z_offset)) - rotated_offset
    obj = spawn_instance(source_obj, collection, final_pos, rot_z, scale=(1.0, 1.0, 1.0))

    if miter_start or miter_end:
        mesh = source_obj.data.copy()
        obj.data = mesh

        bm = bmesh.new()
        bm.from_mesh(mesh)

        min_L = bounds['min_x'] if along_x else bounds['min_y']
        max_L = bounds['max_x'] if along_x else bounds['max_y']
        span_len = max(0.001, max_L - min_L)
        end_tol = max(0.04, span_len * 0.03)

        ext_s = miter_start['ext'] if miter_start else 0.0
        ext_e = miter_end['ext'] if miter_end else 0.0

        for v in bm.verts:
            c = v.co.x if along_x else v.co.y
            delta = 0.0

            if ext_s > 0.0:
                if not flip and c <= min_L + end_tol:
                    delta -= ext_s
                elif flip and c >= max_L - end_tol:
                    delta += ext_s

            if ext_e > 0.0:
                if not flip and c >= max_L - end_tol:
                    delta += ext_e
                elif flip and c <= min_L + end_tol:
                    delta -= ext_e

            if abs(delta) > 1e-6:
                if along_x:
                    v.co.x += delta
                else:
                    v.co.y += delta

        inv_rot = -rot_z
        c_ir = math.cos(inv_rot)
        s_ir = math.sin(inv_rot)

        def w2l(pt):
            dx = pt.x - final_pos.x
            dy = pt.y - final_pos.y
            return Vector((dx * c_ir - dy * s_ir, dx * s_ir + dy * c_ir, 0.0))

        def n2l(nv):
            nx = nv.x * c_ir - nv.y * s_ir
            ny = nv.x * s_ir + nv.y * c_ir
            return Vector((nx, ny, 0.0)).normalized()

        def do_bisect(miter):
            if not miter:
                return
            pco = w2l(miter['co'])
            pno = n2l(miter['no'])
            geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
            res = bmesh.ops.bisect_plane(
                bm,
                geom=geom,
                dist=0.0001,
                plane_co=pco,
                plane_no=pno,
                clear_outer=True,
                clear_inner=False
            )
            cut_edges = [
                e for e in res.get('geom_cut', [])
                if isinstance(e, bmesh.types.BMEdge)
            ]
            if cut_edges:
                bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)

        do_bisect(miter_start)
        do_bisect(miter_end)

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        mesh.validate()
        mesh.update()

    return obj


def find_best_floor(available_floors, req_w, req_d):
    if not available_floors:
        return None

    for obj in available_floors.values():
        b = get_mesh_bounds(obj)
        sx, sy = b['size_x'], b['size_y']
        if ((abs(sx - req_w) < 0.05 and abs(sy - req_d) < 0.05) or
                (abs(sy - req_w) < 0.05 and abs(sx - req_d) < 0.05)):
            return obj

    best_obj = None
    best_score = float('inf')
    for obj in available_floors.values():
        b = get_mesh_bounds(obj)
        sx = max(0.001, b['size_x'])
        sy = max(0.001, b['size_y'])
        for ax, ay in ((sx, sy), (sy, sx)):
            scx = req_w / ax
            scy = req_d / ay
            score = abs(math.log(scx)) + abs(math.log(scy))
            if score < best_score:
                best_score = score
                best_obj = obj
    return best_obj


def place_floor_tile(source_obj, collection, cell_x, cell_y, req_w, req_d):
    bounds = get_mesh_bounds(source_obj)
    sx = max(0.001, bounds['size_x'])
    sy = max(0.001, bounds['size_y'])

    if abs(sx - req_w) < 0.05 and abs(sy - req_d) < 0.05:
        rot_z = 0.0
        scale_x, scale_y = 1.0, 1.0
    elif abs(sy - req_w) < 0.05 and abs(sx - req_d) < 0.05:
        rot_z = math.pi / 2.0
        scale_x, scale_y = 1.0, 1.0
    else:
        scale_ax = req_w / sx
        scale_ay = req_d / sy
        score_a = abs(math.log(scale_ax)) + abs(math.log(scale_ay))

        scale_bx = req_d / sx
        scale_by = req_w / sy
        score_b = abs(math.log(scale_bx)) + abs(math.log(scale_by))

        if score_b < score_a:
            rot_z = math.pi / 2.0
            scale_x, scale_y = scale_bx, scale_by
        else:
            rot_z = 0.0
            scale_x, scale_y = scale_ax, scale_ay

    corners = [
        Vector((bounds['min_x'] * scale_x, bounds['min_y'] * scale_y, bounds['min_z'])),
        Vector((bounds['max_x'] * scale_x, bounds['min_y'] * scale_y, bounds['min_z'])),
        Vector((bounds['min_x'] * scale_x, bounds['max_y'] * scale_y, bounds['min_z'])),
        Vector((bounds['max_x'] * scale_x, bounds['max_y'] * scale_y, bounds['min_z'])),
    ]
    cos_a = math.cos(rot_z)
    sin_a = math.sin(rot_z)
    rot_corners = [
        Vector((c.x * cos_a - c.y * sin_a, c.x * sin_a + c.y * cos_a, c.z))
        for c in corners
    ]
    min_rx = min(c.x for c in rot_corners)
    min_ry = min(c.y for c in rot_corners)
    min_rz = min(c.z for c in rot_corners)

    final_pos = Vector((cell_x - min_rx, cell_y - min_ry, -min_rz))
    return spawn_instance(
        source_obj, collection, final_pos, rot_z,
        scale=(scale_x, scale_y, 1.0)
    )


def place_box_object(source_obj, collection, cell_x, cell_y, z_pos, rot_deg):
    bounds = get_mesh_bounds(source_obj)
    rot_z = math.radians(-rot_deg)

    corners = [
        Vector((bounds['min_x'], bounds['min_y'], bounds['min_z'])),
        Vector((bounds['max_x'], bounds['min_y'], bounds['min_z'])),
        Vector((bounds['min_x'], bounds['max_y'], bounds['min_z'])),
        Vector((bounds['max_x'], bounds['max_y'], bounds['min_z'])),
    ]
    cos_a = math.cos(rot_z)
    sin_a = math.sin(rot_z)
    rot_corners = [
        Vector((c.x * cos_a - c.y * sin_a, c.x * sin_a + c.y * cos_a, c.z))
        for c in corners
    ]
    min_rx = min(c.x for c in rot_corners)
    min_ry = min(c.y for c in rot_corners)
    min_rz = min(c.z for c in rot_corners)

    final_pos = Vector((cell_x - min_rx, cell_y - min_ry, z_pos - min_rz))
    return spawn_instance(source_obj, collection, final_pos, rot_z)


def tile_room_floor(x0, y0, room_w, room_d, available_floors, collection):
    max_floor_height = 0.0
    for obj in available_floors.values():
        max_floor_height = max(max_floor_height, get_mesh_bounds(obj)['size_z'])

    cols = partition_length(room_w)
    rows = partition_length(room_d)

    if cols and rows:
        cur_y = y0
        for r_len in rows:
            cur_x = x0
            for c_len in cols:
                chosen_obj = find_best_floor(available_floors, c_len, r_len)
                if chosen_obj:
                    place_floor_tile(chosen_obj, collection, cur_x, cur_y, c_len, r_len)
                cur_x += c_len
            cur_y += r_len
        return max_floor_height

    fallback_obj = available_floors.get("Floor_2x2") or next(iter(available_floors.values()), None)
    if fallback_obj:
        place_floor_tile(fallback_obj, collection, x0, y0, room_w, room_d)
    return max_floor_height


# ==========================================
# 6. ПРОЦЕДУРНАЯ ПЛАНИРОВКА КОМНАТ И ВНЕШНИЙ ЦОКОЛЬ
# ==========================================

def generate_exact_rooms_layout(width, depth, target_rooms, rng):
    rooms = [(0, 0, width, depth)]
    walls = []

    while len(rooms) < target_rooms:
        splittable = []
        for idx, (rx, ry, rw, rd) in enumerate(rooms):
            can_x = rw >= 4
            can_y = rd >= 4
            if can_x or can_y:
                splittable.append((idx, rx, ry, rw, rd, can_x, can_y))
        if not splittable:
            break

        splittable.sort(key=lambda item: item[3] * item[4], reverse=True)
        idx, rx, ry, rw, rd, can_x, can_y = splittable[0]

        if can_x and can_y:
            split_vertical = (rw > rd) if rw != rd else rng.choice([True, False])
        else:
            split_vertical = can_x

        if split_vertical:
            possible_cuts = list(range(rx + 2, rx + rw - 1))
            if not possible_cuts:
                break
            sx = rng.choice(possible_cuts)
            rooms.pop(idx)
            rooms.append((rx, ry, sx - rx, rd))
            rooms.append((sx, ry, (rx + rw) - sx, rd))
            walls.append((sx, ry, sx, ry + rd, True))
        else:
            possible_cuts = list(range(ry + 2, ry + rd - 1))
            if not possible_cuts:
                break
            sy = rng.choice(possible_cuts)
            rooms.pop(idx)
            rooms.append((rx, ry, rw, sy - ry))
            rooms.append((rx, sy, rw, (ry + rd) - sy))
            walls.append((rx, sy, rx + rw, sy, True))

    return rooms, walls


def add_outer_foundation_perimeter(min_x, min_y, width, depth, found_by_len, collection):
    if not found_by_len:
        return 0

    x0, y0 = float(min_x), float(min_y)
    x1, y1 = x0 + float(width), y0 + float(depth)

    raw_spans = [
        (Vector((x0, y0, 0.0)), Vector((x1, y0, 0.0))),
        (Vector((x1, y0, 0.0)), Vector((x1, y1, 0.0))),
        (Vector((x1, y1, 0.0)), Vector((x0, y1, 0.0))),
        (Vector((x0, y1, 0.0)), Vector((x0, y0, 0.0))),
    ]

    first_obj = next(iter(found_by_len.values()))
    found_thickness = get_module_thickness(first_obj, fallback=0.3)
    found_ext = found_thickness

    records = []
    for p1, p2 in raw_spans:
        d = (p2 - p1).normalized()
        records.append({
            'start': p1.copy(),
            'end': p2.copy(),
            'dir': d.copy(),
        })

    assign_miters_to_records(records, found_ext)

    total = 0
    for rec in records:
        p1 = rec['start']
        p2 = rec['end']
        d = rec['dir']
        outward = Vector((d.y, -d.x, 0.0))
        length = round((p2 - p1).length)
        if length < 2:
            continue

        segments = partition_length(length)
        cursor = p1.copy()

        for i, seg_len in enumerate(segments):
            src_obj = found_by_len.get(seg_len) or first_obj
            bounds = get_mesh_bounds(src_obj)
            thickness = min(bounds['size_x'], bounds['size_y']) or 0.3
            offset_pos = cursor + outward * (thickness * 0.5)

            m_start = rec['miter_start'] if i == 0 else None
            m_end = rec['miter_end'] if i == len(segments) - 1 else None

            place_wall_module(
                src_obj, collection, offset_pos, d,
                z_offset=0.0, flip=False,
                miter_start=m_start, miter_end=m_end
            )
            cursor += d * seg_len
            total += 1

    return total


# ==========================================
# 7. ОПЕРАТОР ПРОЦЕДУРНОЙ ГЕНЕРАЦИИ ДОМА
# ==========================================

class OBJECT_OT_generate_kitbash_house(bpy.types.Operator):
    bl_idname = "object.generate_kitbash_house"
    bl_label = "Generate House"
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        props = context.scene.house_gen_props
        rng = random.Random(props.seed)

        assets = collect_assets(props.kitbash_collection)
        floors = assets["floor_objects"]

        ext_walls = assets["exterior"]["walls"]
        ext_windows = assets["exterior"]["windows"]
        ext_doors = assets["exterior"]["doors"]

        int_walls = assets["interior"]["walls"]
        int_windows = assets["interior"]["windows"]
        int_doors = assets["interior"]["doors"]

        def first_non_empty(*dicts):
            for d in dicts:
                if d:
                    return d
            return {}

        ext_walls_use = first_non_empty(ext_walls, int_walls)
        ext_windows_use = first_non_empty(ext_windows, int_windows)
        ext_doors_use = first_non_empty(ext_doors, int_doors)

        int_walls_use = first_non_empty(int_walls, ext_walls)
        int_windows_use = first_non_empty(int_windows, ext_windows)
        int_doors_use = first_non_empty(int_doors, ext_doors)

        if not ext_walls_use and not int_walls_use:
            self.report({'ERROR'}, "Не найдены модули стен (EXTERIOR/INTERIOR)!")
            return {'CANCELLED'}

        wall_sample = next(iter(ext_walls_use.values())) if ext_walls_use else next(iter(int_walls_use.values()))
        wall_thickness = get_module_thickness(wall_sample, fallback=0.3)
        wall_ext = wall_thickness * 0.5

        house_name = f"House_{props.house_type}_{props.width}x{props.depth}_R{props.room_count}_S{props.seed}"
        root_col = get_or_create_collection(house_name)
        clear_collection_tree(root_col)

        ext_col = get_or_create_collection("Exterior", parent=root_col)
        int_col = get_or_create_collection("Interior", parent=root_col)
        found_col = get_or_create_collection("Foundation", parent=root_col)

        if props.house_type in ('UNLOCKED', 'TRAP'):
            rooms, interior_walls = generate_exact_rooms_layout(
                props.width, props.depth, props.room_count, rng
            )
        else:
            rooms = [(0, 0, props.width, props.depth)]
            interior_walls = []

        floor_height = 0.0
        if floors:
            for rx, ry, rw, rd in rooms:
                h = tile_room_floor(rx, ry, rw, rd, floors, int_col)
                floor_height = max(floor_height, h)

        if props.auto_foundation:
            add_outer_foundation_perimeter(
                0.0, 0.0, props.width, props.depth,
                assets["foundations"], found_col
            )

        z_offset = floor_height if props.walls_on_floor else 0.0

        wall_height = 0.0
        for w_dict in (ext_walls_use, int_walls_use):
            for w_obj in w_dict.values():
                wall_height = max(wall_height, get_mesh_bounds(w_obj)['size_z'])

        def pick_from_bucket(bucket, seg_len):
            if not bucket:
                return None
            return bucket.get(seg_len) or next(iter(bucket.values()))

        w, d = props.width, props.depth

        bottom_cuts = {0, w}
        top_cuts = {0, w}
        left_cuts = {0, d}
        right_cuts = {0, d}

        for x1, y1, x2, y2, _ in interior_walls:
            if y1 == 0:
                bottom_cuts.add(x1)
            if y2 == 0:
                bottom_cuts.add(x2)
            if y1 == d:
                top_cuts.add(x1)
            if y2 == d:
                top_cuts.add(x2)
            if x1 == 0:
                left_cuts.add(y1)
            if x2 == 0:
                left_cuts.add(y2)
            if x1 == w:
                right_cuts.add(y1)
            if x2 == w:
                right_cuts.add(y2)

        exterior_spans = []
        b_pts = sorted(bottom_cuts)
        for i in range(len(b_pts) - 1):
            exterior_spans.append((Vector((b_pts[i], 0, 0)), Vector((b_pts[i + 1], 0, 0))))

        r_pts = sorted(right_cuts)
        for i in range(len(r_pts) - 1):
            exterior_spans.append((Vector((w, r_pts[i], 0)), Vector((w, r_pts[i + 1], 0))))

        t_pts = sorted(top_cuts, reverse=True)
        for i in range(len(t_pts) - 1):
            exterior_spans.append((Vector((t_pts[i], d, 0)), Vector((t_pts[i + 1], d, 0))))

        l_pts = sorted(left_cuts, reverse=True)
        for i in range(len(l_pts) - 1):
            exterior_spans.append((Vector((0, l_pts[i], 0)), Vector((0, l_pts[i + 1], 0))))

        ext_records = []
        for p1, p2 in exterior_spans:
            vec = p2 - p1
            if round(vec.length) < 2:
                continue
            ext_records.append({
                'start': p1.copy(),
                'end': p2.copy(),
                'dir': vec.normalized(),
                'allow_door': False
            })

        assign_miters_to_records(ext_records, wall_ext)

        valid_door_indices = [
            idx for idx, r in enumerate(ext_records)
            if round((r['end'] - r['start']).length) >= 2
        ]
        entrance_rec_idx = (
            rng.choice(valid_door_indices)
            if (props.house_type != 'BLOCKED' and valid_door_indices)
            else -1
        )

        def build_wall_span_record(rec, is_exterior, allow_door, flip, walls_b, windows_b, doors_b, target_col):
            p_start = rec['start']
            p_end = rec['end']
            direction = rec['dir']
            length = round((p_end - p_start).length)
            segments = partition_length(length)
            if not segments:
                return False

            door_idx = -1
            if allow_door and doors_b:
                valid_indices = [
                    i for i, s_len in enumerate(segments)
                    if s_len in doors_b or doors_b
                ]
                if valid_indices:
                    door_idx = rng.choice(valid_indices)

            cursor = p_start.copy()
            for idx, seg_len in enumerate(segments):
                chosen_obj = None

                if idx == door_idx and doors_b:
                    chosen_obj = pick_from_bucket(doors_b, seg_len)

                if not chosen_obj and props.house_type != 'BLOCKED' and windows_b:
                    win_chance = 0.45 if is_exterior else 0.2
                    if rng.random() < win_chance:
                        chosen_obj = pick_from_bucket(windows_b, seg_len)

                if not chosen_obj:
                    chosen_obj = pick_from_bucket(walls_b, seg_len)

                m_start = rec['miter_start'] if idx == 0 else None
                m_end = rec['miter_end'] if idx == len(segments) - 1 else None

                if chosen_obj:
                    place_wall_module(
                        chosen_obj, target_col, cursor, direction, z_offset,
                        flip=flip, miter_start=m_start, miter_end=m_end
                    )

                cursor += direction * seg_len

            return door_idx != -1

        for idx, rec in enumerate(ext_records):
            build_wall_span_record(
                rec,
                is_exterior=True,
                allow_door=(idx == entrance_rec_idx),
                flip=props.flip_exterior,
                walls_b=ext_walls_use,
                windows_b=ext_windows_use,
                doors_b=ext_doors_use,
                target_col=ext_col
            )

        int_records = []
        for idx, (x1, y1, x2, y2, has_door) in enumerate(interior_walls):
            is_vert = (x1 == x2)
            cuts = {y1, y2} if is_vert else {x1, x2}

            for j, (ox1, oy1, ox2, oy2, _) in enumerate(interior_walls):
                if idx == j:
                    continue
                if is_vert and oy1 == oy2:
                    if min(ox1, ox2) <= x1 <= max(ox1, ox2) and min(y1, y2) < oy1 < max(y1, y2):
                        cuts.add(oy1)
                elif not is_vert and ox1 == ox2:
                    if min(oy1, oy2) <= y1 <= max(oy1, oy2) and min(x1, x2) < ox1 < max(x1, x2):
                        cuts.add(ox1)

            sorted_cuts = sorted(cuts)
            for k in range(len(sorted_cuts) - 1):
                if is_vert:
                    sp1 = Vector((x1, sorted_cuts[k], 0))
                    sp2 = Vector((x1, sorted_cuts[k + 1], 0))
                else:
                    sp1 = Vector((sorted_cuts[k], y1, 0))
                    sp2 = Vector((sorted_cuts[k + 1], y1, 0))

                vec = sp2 - sp1
                if round(vec.length) < 2:
                    continue
                int_records.append({
                    'start': sp1.copy(),
                    'end': sp2.copy(),
                    'dir': vec.normalized(),
                    'has_door': has_door
                })

        assign_miters_to_records(int_records, wall_ext)

        for rec in int_records:
            build_wall_span_record(
                rec,
                is_exterior=False,
                allow_door=rec['has_door'],
                flip=False,
                walls_b=int_walls_use,
                windows_b=int_windows_use,
                doors_b=int_doors_use,
                target_col=int_col
            )

        if props.generate_roof and wall_height > 0.0:
            create_gable_roof(
                collection=ext_col,
                min_x=0.0,
                min_y=0.0,
                width=props.width,
                depth=props.depth,
                top_z=z_offset + wall_height,
                roof_height=props.roof_height,
                overhang=props.roof_overhang
            )

        if props.house_type == 'TRAP':
            marker = bpy.data.objects.new(f"Trap_Marker_S{props.seed}", None)
            marker.empty_display_type = 'SPHERE'
            marker.empty_display_size = 1.0
            marker.location = Vector((w * 0.5, d * 0.5, z_offset + 1.0))
            int_col.objects.link(marker)

        # Shade Flat в конце для всей сгенерированной модели
        shade_flat_hierarchy(root_col)

        self.report({'INFO'}, f"Дом '{house_name}' сгенерирован (комнат: {len(rooms)})!")
        return {'FINISHED'}


# ==========================================
# 8. ЭКСПОРТ КАТАЛОГА МОДУЛЕЙ В JSON
# ==========================================

class OBJECT_OT_export_kitbash_catalog(bpy.types.Operator, ExportHelper):
    bl_idname = "object.export_kitbash_catalog"
    bl_label = "Export Kitbash Catalog"
    bl_description = "Экспортировать список модулей (с Exterior/Interior) в JSON для веб-редактора"
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})

    def execute(self, context):
        props = context.scene.house_gen_props
        root = find_root_collection(props.kitbash_collection)
        if not root:
            self.report({'ERROR'}, f"Коллекция '{props.kitbash_collection}' не найдена!")
            return {'CANCELLED'}

        items = []
        seen = set()

        for obj, col_path in iter_collection_objects_with_path(root):
            if obj.type != 'MESH' or obj.name in seen:
                continue
            seen.add(obj.name)
            entry = classify_kitbash_object(obj, col_path)
            if entry:
                items.append(entry)

        items.sort(key=lambda x: (x.get("group", ""), x.get("scope", ""), x.get("name", "")))
        catalog = {
            "version": 2,
            "collection": root.name,
            "items": items
        }

        with open(self.filepath, 'w', encoding='utf-8') as f:
            json.dump(catalog, f, ensure_ascii=False, indent=2)

        self.report({'INFO'}, f"Экспортировано модулей в каталог: {len(items)}")
        return {'FINISHED'}


# ==========================================
# 9. ИМПОРТ JSON-ЧЕРТЕЖЕЙ (С 45° МИТРОЙ И SHADE FLAT)
# ==========================================

def infer_scope_from_mod_id(mod_id):
    low = (mod_id or "").lower()
    if re.search(r"\.\d+$", low) or low.startswith("i_") or "_int" in low or low.endswith("_int"):
        return "interior"
    return "exterior"


def pick_edge_asset(assets, scope, category, seg_len, mod_id):
    if scope not in ("exterior", "interior"):
        scope = infer_scope_from_mod_id(mod_id)

    bucket = assets[scope].get(category, {})
    if seg_len in bucket:
        return bucket[seg_len]

    other_scope = "interior" if scope == "exterior" else "exterior"
    other_bucket = assets[other_scope].get(category, {})
    if seg_len in other_bucket:
        return other_bucket[seg_len]

    obj = resolve_kitbash_object(mod_id, assets["all"])
    if obj:
        return obj

    for cat_bucket in (bucket, other_bucket):
        if cat_bucket:
            return next(iter(cat_bucket.values()))

    return None


def build_house_from_json_data(data, base_name, props, x_offset=0.0):
    house_type = str(data.get("house_type", "Unlocked")).upper()
    grid_h = int(data.get("height", 16))
    modules = data.get("modules", [])
    if not modules:
        return None, 0.0

    assets = collect_assets(props.kitbash_collection)

    col_name = f"House_{house_type.capitalize()}_{base_name}"
    root_col = get_or_create_collection(col_name)
    clear_collection_tree(root_col)

    ext_col = get_or_create_collection("Exterior", parent=root_col)
    int_col = get_or_create_collection("Interior", parent=root_col)
    found_col = get_or_create_collection("Foundation", parent=root_col)

    floor_height = 0.0
    for obj in assets["floor_objects"].values():
        floor_height = max(floor_height, get_mesh_bounds(obj)['size_z'])

    z_offset = floor_height if props.walls_on_floor else 0.0

    wall_height = 0.0
    for scope_key in ("exterior", "interior"):
        for w_obj in assets[scope_key]["walls"].values():
            wall_height = max(wall_height, get_mesh_bounds(w_obj)['size_z'])

    wall_sample = None
    for scope_key in ("exterior", "interior"):
        if assets[scope_key]["walls"]:
            wall_sample = next(iter(assets[scope_key]["walls"].values()))
            break
    wall_thickness = get_module_thickness(wall_sample, fallback=0.3) if wall_sample else 0.3
    wall_ext = wall_thickness * 0.5

    found_sample = next(iter(assets["foundations"].values()), None)
    found_thickness = get_module_thickness(found_sample, fallback=0.3) if found_sample else 0.3
    found_ext = found_thickness

    edge_records_by_scope = {"exterior": [], "interior": []}
    found_records = []

    for item in modules:
        mod_id = item.get("module", "")
        low_id = mod_id.lower()
        is_found_name = low_id.startswith(("foundation_", "found_"))

        kind = item.get("kind") or (
            "foundation_edge" if is_found_name else (
                "edge" if low_id.startswith(("wall_", "window_", "door_")) else "floor"
            )
        )
        if kind == "foundation" and is_found_name:
            kind = "foundation_edge"

        gx = float(item.get("x", 0))
        gy = float(item.get("y", 0))
        rot = int(item.get("rot", 0)) % 360

        if kind in ("edge", "foundation_edge"):
            length = float(item.get("length") or max(item.get("width", 0), item.get("height", 0)) or 2)
            bx = x_offset + gx
            by = float(grid_h) - gy
            if rot == 0:
                start_pos = Vector((bx, by, 0.0))
                dir_vec = Vector((1.0, 0.0, 0.0))
            elif rot == 180:
                start_pos = Vector((bx + length, by, 0.0))
                dir_vec = Vector((-1.0, 0.0, 0.0))
            elif rot == 90:
                start_pos = Vector((bx, by, 0.0))
                dir_vec = Vector((0.0, -1.0, 0.0))
            else:
                start_pos = Vector((bx, by - length, 0.0))
                dir_vec = Vector((0.0, 1.0, 0.0))
            end_pos = start_pos + dir_vec * length

            if kind == "edge":
                if "window" in low_id:
                    category = "windows"
                elif "door" in low_id:
                    category = "doors"
                else:
                    category = "walls"
                scope = item.get("scope")
                if scope not in ("exterior", "interior"):
                    scope = infer_scope_from_mod_id(mod_id)
                edge_records_by_scope[scope].append({
                    "item": item,
                    "mod_id": mod_id,
                    "low_id": low_id,
                    "kind": kind,
                    "category": category,
                    "scope": scope,
                    "length": length,
                    "start": start_pos,
                    "end": end_pos,
                    "dir": dir_vec,
                    "rot": rot
                })
            else:
                found_records.append({
                    "item": item,
                    "mod_id": mod_id,
                    "kind": kind,
                    "length": length,
                    "start": start_pos,
                    "end": end_pos,
                    "dir": dir_vec,
                    "rot": rot
                })

    assign_miters_to_records(edge_records_by_scope["exterior"], wall_ext)
    assign_miters_to_records(edge_records_by_scope["interior"], wall_ext)
    assign_miters_to_records(found_records, found_ext)

    min_x, max_x = float('inf'), float('-inf')
    min_y, max_y = float('inf'), float('-inf')
    has_manual_foundation = False

    for scope in ("exterior", "interior"):
        for rec in edge_records_by_scope[scope]:
            mod_id = rec["mod_id"]
            category = rec["category"]
            length = rec["length"]
            start_pos = rec["start"]
            dir_vec = rec["dir"]

            seg_len = max(1, round(length))
            src_obj = pick_edge_asset(assets, scope, category, seg_len, mod_id)
            if not src_obj:
                continue

            target_col = int_col if scope == "interior" else ext_col

            min_x = min(min_x, start_pos.x, rec["end"].x)
            max_x = max(max_x, start_pos.x, rec["end"].x)
            min_y = min(min_y, start_pos.y, rec["end"].y)
            max_y = max(max_y, start_pos.y, rec["end"].y)

            place_wall_module(
                src_obj, target_col, start_pos, dir_vec, z_offset,
                flip=False,
                miter_start=rec["miter_start"],
                miter_end=rec["miter_end"]
            )

    for rec in found_records:
        has_manual_foundation = True
        mod_id = rec["mod_id"]
        length = rec["length"]
        seg_len = max(1, round(length))
        src_obj = assets["foundations"].get(seg_len) or resolve_kitbash_object(mod_id, assets["all"])
        if not src_obj:
            continue

        rot = rec["rot"]
        start_pos = rec["start"]
        dir_vec = rec["dir"]
        if rot == 0:
            out_vec = Vector((0.0, -1.0, 0.0))
        elif rot == 180:
            out_vec = Vector((0.0, 1.0, 0.0))
        elif rot == 90:
            out_vec = Vector((-1.0, 0.0, 0.0))
        else:
            out_vec = Vector((1.0, 0.0, 0.0))

        f_bounds = get_mesh_bounds(src_obj)
        thickness = min(f_bounds['size_x'], f_bounds['size_y']) or 0.3
        snapped_pos = start_pos + out_vec * (thickness * 0.5)

        place_wall_module(
            src_obj, found_col, snapped_pos, dir_vec, 0.0,
            flip=False,
            miter_start=rec["miter_start"],
            miter_end=rec["miter_end"]
        )

    for item in modules:
        mod_id = item.get("module", "")
        low_id = mod_id.lower()
        is_found_name = low_id.startswith(("foundation_", "found_"))
        kind = item.get("kind") or (
            "foundation_edge" if is_found_name else (
                "edge" if low_id.startswith(("wall_", "window_", "door_")) else "floor"
            )
        )
        if kind == "foundation" and is_found_name:
            kind = "foundation_edge"

        if kind in ("edge", "foundation_edge"):
            continue

        gx = float(item.get("x", 0))
        gy = float(item.get("y", 0))
        rot = int(item.get("rot", 0)) % 360

        if kind == "floor":
            gw = float(item.get("width", 2))
            gh = float(item.get("height", 2))
            src_obj = resolve_kitbash_object(mod_id, assets["all"])
            if not src_obj:
                src_obj = find_best_floor(assets["floor_objects"], gw, gh)
            if not src_obj:
                continue

            bx0 = x_offset + gx
            by0 = float(grid_h) - (gy + gh)
            min_x, max_x = min(min_x, bx0), max(max_x, bx0 + gw)
            min_y, max_y = min(min_y, by0), max(max_y, by0 + gh)
            place_floor_tile(src_obj, int_col, bx0, by0, round(gw), round(gh))

        else:
            gw = float(item.get("width", 1))
            gh = float(item.get("height", 1))
            src_obj = resolve_kitbash_object(mod_id, assets["all"])
            if not src_obj:
                continue

            bx0 = x_offset + gx
            by0 = float(grid_h) - (gy + gh)
            is_ext = ("ext" in low_id or "exterior" in low_id or item.get("scope") == "exterior")
            obj_z = 0.0 if is_ext else z_offset
            target_col = ext_col if is_ext else int_col
            place_box_object(src_obj, target_col, bx0, by0, obj_z, rot)

    if min_x == float('inf'):
        shade_flat_hierarchy(root_col)
        return root_col, 0.0

    span_w = max_x - min_x
    span_d = max_y - min_y

    if props.auto_foundation and not has_manual_foundation and span_w >= 2.0 and span_d >= 2.0:
        add_outer_foundation_perimeter(
            min_x, min_y, span_w, span_d,
            assets["foundations"], found_col
        )

    if props.generate_roof and span_w >= 2.0 and span_d >= 2.0 and wall_height > 0.0:
        create_gable_roof(
            collection=ext_col,
            min_x=min_x,
            min_y=min_y,
            width=span_w,
            depth=span_d,
            top_z=z_offset + wall_height,
            roof_height=props.roof_height,
            overhang=props.roof_overhang
        )

    if house_type == 'TRAP':
        marker = bpy.data.objects.new(f"Trap_Marker_{base_name}", None)
        marker.empty_display_type = 'SPHERE'
        marker.empty_display_size = 1.0
        marker.location = Vector((min_x + span_w * 0.5, min_y + span_d * 0.5, z_offset + 1.0))
        int_col.objects.link(marker)

    # Shade Flat в конце для всей импортированной модели
    shade_flat_hierarchy(root_col)

    return root_col, span_w


class OBJECT_OT_import_kitbash_house_json(bpy.types.Operator, ImportHelper):
    bl_idname = "object.import_kitbash_house_json"
    bl_label = "Import JSON Blueprints"
    bl_description = "Импортировать один или несколько JSON-чертежей из веб-редактора"
    bl_options = {'REGISTER', 'UNDO'}
    filename_ext = ".json"
    filter_glob: bpy.props.StringProperty(default="*.json", options={'HIDDEN'})
    files: bpy.props.CollectionProperty(type=bpy.types.OperatorFileListElement)
    directory: bpy.props.StringProperty(subtype='DIR_PATH')

    def execute(self, context):
        props = context.scene.house_gen_props
        file_paths = []
        if self.files and self.directory:
            for f in self.files:
                file_paths.append(os.path.join(self.directory, f.name))
        elif self.filepath:
            file_paths.append(self.filepath)

        if not file_paths:
            self.report({'ERROR'}, "Файлы JSON не выбраны.")
            return {'CANCELLED'}

        imported_count = 0
        cursor_x = 0.0
        for path in file_paths:
            if not os.path.isfile(path):
                continue
            try:
                with open(path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
            except Exception as e:
                self.report({'WARNING'}, f"Ошибка чтения {os.path.basename(path)}: {e}")
                continue

            base_name = os.path.splitext(os.path.basename(path))[0]
            col, width_used = build_house_from_json_data(data, base_name, props, x_offset=cursor_x)
            if col:
                imported_count += 1
                cursor_x += max(width_used, 4.0) + 4.0

        self.report({'INFO'}, f"Импортировано домов из JSON: {imported_count}")
        return {'FINISHED'}


# ==========================================
# 10. СВОЙСТВА И ПАНЕЛЬ ИНТЕРФЕЙСА
# ==========================================

class HouseGenProperties(bpy.types.PropertyGroup):
    kitbash_collection: bpy.props.StringProperty(
        name="Коллекция",
        description="Имя коллекции с модулями китбэша (например, HOUSE_ASSETS)",
        default="HOUSE_ASSETS"
    )
    house_type: bpy.props.EnumProperty(
        name="House Type",
        description="Тип генерируемого дома",
        items=[
            ('BLOCKED', "Blocked", "Без планировки и дверей, только внешние стены"),
            ('UNLOCKED', "Unlocked", "Жилой дом с комнатами, окнами и дверями"),
            ('TRAP', "Trap", "Дом-ловушка с комнатами и маркером спавна внутри"),
        ],
        default='UNLOCKED'
    )
    width: bpy.props.IntProperty(name="Width", default=8, min=4, max=64)
    depth: bpy.props.IntProperty(name="Depth", default=8, min=4, max=64)
    room_count: bpy.props.IntProperty(name="Комнат", default=3, min=1, max=16)
    seed: bpy.props.IntProperty(name="Seed", default=1, min=0)
    walls_on_floor: bpy.props.BoolProperty(name="Стены поверх пола", default=True)
    flip_exterior: bpy.props.BoolProperty(name="Развернуть внешние стены", default=False)
    auto_foundation: bpy.props.BoolProperty(name="Внешний фундамент", default=False)
    generate_roof: bpy.props.BoolProperty(name="Генерировать крышу", default=True)
    roof_height: bpy.props.FloatProperty(name="Высота крыши", default=2.5, min=0.5, max=10.0)
    roof_overhang: bpy.props.FloatProperty(name="Свес крыши", default=0.3, min=0.0, max=2.0)


class VIEW3D_PT_kitbash_house_gen(bpy.types.Panel):
    bl_label = "Kitbash House Generator"
    bl_idname = "VIEW3D_PT_kitbash_house_gen"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'House Gen'

    def draw(self, context):
        layout = self.layout
        props = context.scene.house_gen_props

        cat_box = layout.box()
        cat_box.prop(props, "kitbash_collection")
        cat_box.operator("object.export_kitbash_catalog", text="Export Catalog (.json)", icon='EXPORT')

        box = layout.box()
        box.label(text="Процедурная генерация:", icon='MOD_BUILD')
        box.prop(props, "house_type")
        col = box.column(align=True)
        col.prop(props, "width")
        col.prop(props, "depth")
        if props.house_type != 'BLOCKED':
            col.prop(props, "room_count")
        box.prop(props, "seed")
        box.prop(props, "walls_on_floor")
        box.prop(props, "flip_exterior")
        box.prop(props, "auto_foundation")

        roof_box = layout.box()
        roof_box.prop(props, "generate_roof")
        if props.generate_roof:
            r_col = roof_box.column(align=True)
            r_col.prop(props, "roof_height")
            r_col.prop(props, "roof_overhang")

        layout.separator()
        row = layout.row()
        row.scale_y = 1.5
        row.operator("object.generate_kitbash_house", text="Generate House", icon='HOME')

        imp_row = layout.row()
        imp_row.scale_y = 1.3
        imp_row.operator("object.import_kitbash_house_json", text="Import JSON Blueprints", icon='IMPORT')


# ==========================================
# 11. РЕГИСТРАЦИЯ
# ==========================================

classes = (
    HouseGenProperties,
    OBJECT_OT_generate_kitbash_house,
    OBJECT_OT_export_kitbash_catalog,
    OBJECT_OT_import_kitbash_house_json,
    VIEW3D_PT_kitbash_house_gen,
)


def register():
    for cls in classes:
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.house_gen_props = bpy.props.PointerProperty(type=HouseGenProperties)


def unregister():
    if hasattr(bpy.types.Scene, "house_gen_props"):
        del bpy.types.Scene.house_gen_props
    for cls in reversed(classes):
        try:
            bpy.utils.unregister_class(cls)
        except Exception:
            pass


if __name__ == "__main__":
    register()