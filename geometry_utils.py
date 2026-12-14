"""
Reusable Blender (bpy) mesh construction primitives for architectural modeling:
- Boxes & beveled architectural slabs
- Parametric walls with clean door/window cutouts (no flaky booleans)
- Sliding glass doors, aluminum windows, fluted metal walls, WPC slat fences
- Procedural tropical palms, canopy trees, hedges, and resort furniture
"""

import math
import random
from typing import Dict, List, Optional, Sequence, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


def ensure_collection(name: str, parent: Optional[bpy.types.Collection] = None) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    coll = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(coll)
    else:
        parent.children.link(coll)
    return coll


def link_object(obj: bpy.types.Object, coll: bpy.types.Collection) -> bpy.types.Object:
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def assign_material(obj: bpy.types.Object, mat: Optional[bpy.types.Material]) -> None:
    if mat is None:
        return
    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)


def add_box(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    mat: Optional[bpy.types.Material],
    coll: bpy.types.Collection,
    rotation_z: float = 0.0,
    bevel: float = 0.0,
) -> bpy.types.Object:
    """Create a box with given full size (sx, sy, sz) centered at `center`."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=min(bevel, min(size) * 0.25),
            segments=2,
            affect="EDGES",
        )
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler((0.0, 0.0, rotation_z), "XYZ")
    link_object(obj, coll)
    assign_material(obj, mat)
    return obj


def add_box_minmax(
    name: str,
    x0: float,
    y0: float,
    z0: float,
    x1: float,
    y1: float,
    z1: float,
    mat: Optional[bpy.types.Material],
    coll: bpy.types.Collection,
    bevel: float = 0.0,
) -> bpy.types.Object:
    sx, sy, sz = abs(x1 - x0), abs(y1 - y0), abs(z1 - z0)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    return add_box(name, (cx, cy, cz), (max(sx, 1e-4), max(sy, 1e-4), max(sz, 1e-4)), mat, coll, bevel=bevel)


def add_cylinder(
    name: str,
    center: Tuple[float, float, float],
    radius: float,
    height: float,
    mat: Optional[bpy.types.Material],
    coll: bpy.types.Collection,
    segments: int = 16,
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=height,
    )
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(center)
    obj.rotation_euler = Euler(rotation, "XYZ")
    link_object(obj, coll)
    assign_material(obj, mat)
    return obj


def add_wall_with_openings(
    name: str,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    z_base: float,
    height: float,
    thickness: float,
    openings: Sequence[Tuple[float, float, float, float]],
    mat: bpy.types.Material,
    coll: bpy.types.Collection,
) -> List[bpy.types.Object]:
    """
    Build a straight wall from 2D point p1 to p2 with exact rectangular cutouts.
    Each opening is `(dist_start, dist_end, sill_z_rel, head_z_rel)` measured along
    the wall from p1 and vertically from z_base.
    """
    v1 = Vector((p1[0], p1[1], 0.0))
    v2 = Vector((p2[0], p2[1], 0.0))
    delta = v2 - v1
    length = delta.length
    if length < 1e-4:
        return []
    direction = delta / length
    angle = math.atan2(delta.y, delta.x)

    sorted_ops = sorted(openings, key=lambda o: o[0])
    objs: List[bpy.types.Object] = []

    def _seg(tag: str, d0: float, d1: float, z0: float, z1: float) -> None:
        seg_len = d1 - d0
        seg_h = z1 - z0
        if seg_len <= 0.02 or seg_h <= 0.02:
            return
        mid_d = (d0 + d1) * 0.5
        mid_xy = v1 + direction * mid_d
        objs.append(
            add_box(
                f"{name}_{tag}",
                (mid_xy.x, mid_xy.y, z_base + (z0 + z1) * 0.5),
                (seg_len, thickness, seg_h),
                mat,
                coll,
                rotation_z=angle,
            )
        )

    cursor = 0.0
    for idx, (d0, d1, sill, head) in enumerate(sorted_ops):
        d0 = max(0.0, min(length, d0))
        d1 = max(d0, min(length, d1))
        sill = max(0.0, min(height, sill))
        head = max(sill, min(height, head))
        _seg(f"solid_{idx}", cursor, d0, 0.0, height)
        _seg(f"sill_{idx}", d0, d1, 0.0, sill)
        _seg(f"lintel_{idx}", d0, d1, head, height)
        cursor = d1
    _seg("solid_end", cursor, length, 0.0, height)
    return objs


def add_sliding_glass_door(
    name: str,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    z_base: float,
    height: float,
    panels: int,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
) -> None:
    """Multi-panel dark aluminum sliding glass door between p1 and p2."""
    v1 = Vector((p1[0], p1[1], 0.0))
    v2 = Vector((p2[0], p2[1], 0.0))
    delta = v2 - v1
    length = delta.length
    if length < 0.1:
        return
    direction = delta / length
    normal = Vector((-direction.y, direction.x, 0.0))
    angle = math.atan2(delta.y, delta.x)

    frame_m = mats["matte_black"]
    glass_m = mats["clear_glass"]
    mid = (v1 + v2) * 0.5

    # Outer head & sill track
    add_box(f"{name}_track_bot", (mid.x, mid.y, z_base + 0.03), (length, 0.14, 0.06), frame_m, coll, angle)
    add_box(f"{name}_track_top", (mid.x, mid.y, z_base + height - 0.03), (length, 0.14, 0.06), frame_m, coll, angle)

    panel_w = length / max(panels, 1)
    for i in range(panels):
        d_mid = (i + 0.5) * panel_w
        offset_n = (0.025 if i % 2 == 0 else -0.025)
        pc = v1 + direction * d_mid + normal * offset_n
        # Glass sheet
        add_box(
            f"{name}_glass_{i}",
            (pc.x, pc.y, z_base + height * 0.5),
            (panel_w - 0.08, 0.015, height - 0.12),
            glass_m,
            coll,
            angle,
        )
        # Left & right stiles
        for side, sign in (("L", -1.0), ("R", 1.0)):
            sc = pc + direction * (sign * (panel_w * 0.5 - 0.025))
            add_box(
                f"{name}_stile_{i}_{side}",
                (sc.x, sc.y, z_base + height * 0.5),
                (0.05, 0.05, height - 0.06),
                frame_m,
                coll,
                angle,
            )


def add_window(
    name: str,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    z_sill: float,
    height: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    mullions: int = 1,
) -> None:
    v1 = Vector((p1[0], p1[1], 0.0))
    v2 = Vector((p2[0], p2[1], 0.0))
    delta = v2 - v1
    length = delta.length
    if length < 0.1:
        return
    direction = delta / length
    angle = math.atan2(delta.y, delta.x)
    mid = (v1 + v2) * 0.5

    frame_m = mats["matte_black"]
    glass_m = mats["clear_glass"]

    # Frame
    add_box(f"{name}_sill", (mid.x, mid.y, z_sill + 0.025), (length, 0.16, 0.05), frame_m, coll, angle)
    add_box(f"{name}_head", (mid.x, mid.y, z_sill + height - 0.025), (length, 0.16, 0.05), frame_m, coll, angle)
    for i in range(mullions + 2):
        frac = i / (mullions + 1)
        mc = v1 + direction * (frac * length)
        add_box(f"{name}_mull_{i}", (mc.x, mc.y, z_sill + height * 0.5), (0.05, 0.12, height), frame_m, coll, angle)
    add_box(f"{name}_glass", (mid.x, mid.y, z_sill + height * 0.5), (length - 0.06, 0.015, height - 0.08), glass_m, coll, angle)


def add_fluted_wall(
    name: str,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    z_base: float,
    height: float,
    mat: bpy.types.Material,
    coll: bpy.types.Collection,
    rib_pitch: float = 0.18,
) -> None:
    """Architectural fluted metal cladding wall with real 3D ribs."""
    v1 = Vector((p1[0], p1[1], 0.0))
    v2 = Vector((p2[0], p2[1], 0.0))
    delta = v2 - v1
    length = delta.length
    if length < 0.1:
        return
    direction = delta / length
    normal = Vector((-direction.y, direction.x, 0.0))
    angle = math.atan2(delta.y, delta.x)
    mid = (v1 + v2) * 0.5

    # Backing panel
    add_box(f"{name}_backing", (mid.x, mid.y, z_base + height * 0.5), (length, 0.08, height), mat, coll, angle)

    # Combine all ribs into a single bmesh for fast scene performance
    mesh = bpy.data.meshes.new(f"{name}_ribs")
    bm = bmesh.new()
    count = max(1, int(length / rib_pitch))
    rib_w = rib_pitch * 0.45
    rib_d = 0.055
    for i in range(count):
        d = (i + 0.5) * (length / count)
        for sign in (-1.0, 1.0):
            rc = v1 + direction * d + normal * (sign * (0.04 + rib_d * 0.5))
            mat_loc = Matrix.Translation((rc.x, rc.y, z_base + height * 0.5))
            mat_rot = Matrix.Rotation(angle, 4, "Z")
            mat_scl = Matrix.Diagonal((rib_w, rib_d, height, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mat_loc @ mat_rot @ mat_scl)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_ribs", mesh)
    link_object(obj, coll)
    assign_material(obj, mat)


def add_wpc_slat_fence(
    name: str,
    p1: Tuple[float, float],
    p2: Tuple[float, float],
    z_base: float,
    height: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    slat_pitch: float = 0.16,
    horizontal: bool = False,
) -> None:
    """WPC wood composite slatted privacy fence."""
    v1 = Vector((p1[0], p1[1], 0.0))
    v2 = Vector((p2[0], p2[1], 0.0))
    delta = v2 - v1
    length = delta.length
    if length < 0.1:
        return
    direction = delta / length
    angle = math.atan2(delta.y, delta.x)

    mesh = bpy.data.meshes.new(f"{name}_slats")
    bm = bmesh.new()
    if horizontal:
        rows = max(2, int(height / slat_pitch))
        slat_h = slat_pitch * 0.65
        mid = (v1 + v2) * 0.5
        for i in range(rows):
            z = z_base + (i + 0.5) * (height / rows)
            mat_loc = Matrix.Translation((mid.x, mid.y, z))
            mat_rot = Matrix.Rotation(angle, 4, "Z")
            mat_scl = Matrix.Diagonal((length, 0.045, slat_h, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mat_loc @ mat_rot @ mat_scl)
    else:
        cols = max(2, int(length / slat_pitch))
        slat_w = slat_pitch * 0.58
        for i in range(cols):
            d = (i + 0.5) * (length / cols)
            pc = v1 + direction * d
            mat_loc = Matrix.Translation((pc.x, pc.y, z_base + height * 0.5))
            mat_rot = Matrix.Rotation(angle, 4, "Z")
            mat_scl = Matrix.Diagonal((slat_w, 0.045, height, 1.0))
            bmesh.ops.create_cube(bm, size=1.0, matrix=mat_loc @ mat_rot @ mat_scl)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_slats", mesh)
    link_object(obj, coll)
    assign_material(obj, mats["wpc_wood"])

    # Black steel posts every ~3m
    posts = max(2, int(length / 3.0) + 1)
    for i in range(posts):
        pc = v1 + direction * (i / (posts - 1) * length)
        add_box(f"{name}_post_{i}", (pc.x, pc.y, z_base + height * 0.5), (0.07, 0.07, height + 0.04), mats["matte_black"], coll, angle)


def add_palm_tree(
    name: str,
    xy: Tuple[float, float],
    height: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    seed: int = 0,
) -> None:
    """Procedural curved coconut/tropical palm tree (single trunk + arching frond mesh)."""
    rng = random.Random(seed)
    lean_angle = rng.uniform(0.0, math.tau)
    lean_amount = rng.uniform(0.35, 1.1)

    # Trunk
    trunk_mesh = bpy.data.meshes.new(f"{name}_trunk")
    bm = bmesh.new()
    segs = 10
    ring_verts = []
    for i in range(segs + 1):
        t = i / segs
        z = t * height
        curve = math.sin(t * math.pi * 0.7) * lean_amount
        cx = xy[0] + math.cos(lean_angle) * curve
        cy = xy[1] + math.sin(lean_angle) * curve
        rad = (0.20 * (1.0 - 0.52 * t)) * (1.0 + 0.06 * math.sin(i * 2.5))
        ring = []
        for k in range(8):
            a = k * math.tau / 8.0
            ring.append(bm.verts.new((cx + math.cos(a) * rad, cy + math.sin(a) * rad, z)))
        ring_verts.append(ring)
    for i in range(segs):
        for k in range(8):
            k2 = (k + 1) % 8
            bm.faces.new((ring_verts[i][k], ring_verts[i][k2], ring_verts[i + 1][k2], ring_verts[i + 1][k]))
    bm.to_mesh(trunk_mesh)
    bm.free()
    trunk_obj = bpy.data.objects.new(f"{name}_trunk", trunk_mesh)
    link_object(trunk_obj, coll)
    assign_material(trunk_obj, mats["palm_trunk"])

    # Crown position
    top_curve = math.sin(math.pi * 0.7) * lean_amount
    tx = xy[0] + math.cos(lean_angle) * top_curve
    ty = xy[1] + math.sin(lean_angle) * top_curve
    tz = height

    # Arching fronds
    frond_mesh = bpy.data.meshes.new(f"{name}_fronds")
    bm_f = bmesh.new()
    num_fronds = rng.randint(9, 12)
    for f in range(num_fronds):
        az = f * (math.tau / num_fronds) + rng.uniform(-0.18, 0.18)
        frond_len = rng.uniform(2.1, 3.0)
        lift = rng.uniform(0.35, 0.95)
        droop = rng.uniform(0.9, 1.55)
        dir_x, dir_y = math.cos(az), math.sin(az)
        perp_x, perp_y = -dir_y, dir_x

        steps = 6
        prev_l = prev_r = None
        for s in range(steps + 1):
            u = s / steps
            r = u * frond_len
            z = tz + lift * math.sin(u * math.pi * 0.65) - droop * (u ** 2.2)
            half_w = 0.36 * math.sin(u * math.pi) + 0.04
            px = tx + dir_x * r
            py = ty + dir_y * r
            vl = bm_f.verts.new((px + perp_x * half_w, py + perp_y * half_w, z - half_w * 0.25))
            vr = bm_f.verts.new((px - perp_x * half_w, py - perp_y * half_w, z - half_w * 0.25))
            if prev_l is not None:
                bm_f.faces.new((prev_l, prev_r, vr, vl))
            prev_l, prev_r = vl, vr
    bm_f.to_mesh(frond_mesh)
    bm_f.free()
    frond_obj = bpy.data.objects.new(f"{name}_fronds", frond_mesh)
    link_object(frond_obj, coll)
    assign_material(frond_obj, mats["palm_frond"])


def add_canopy_tree(
    name: str,
    xy: Tuple[float, float],
    height: float,
    crown_radius: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    seed: int = 0,
) -> None:
    """Lush tropical forest canopy tree (great around Forest Cafe & perimeter)."""
    rng = random.Random(seed)
    trunk_h = height * 0.55
    add_cylinder(f"{name}_trunk", (xy[0], xy[1], trunk_h * 0.5), 0.22, trunk_h, mats["palm_trunk"], coll, segments=10)

    mesh = bpy.data.meshes.new(f"{name}_crown")
    bm = bmesh.new()
    blobs = 6
    for i in range(blobs):
        ox = rng.uniform(-crown_radius * 0.45, crown_radius * 0.45)
        oy = rng.uniform(-crown_radius * 0.45, crown_radius * 0.45)
        oz = rng.uniform(-crown_radius * 0.2, crown_radius * 0.45)
        rad = crown_radius * rng.uniform(0.55, 0.85)
        mat_t = Matrix.Translation((xy[0] + ox, xy[1] + oy, trunk_h + crown_radius * 0.45 + oz))
        mat_s = Matrix.Diagonal((rad, rad, rad * 0.72, 1.0))
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=mat_t @ mat_s)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"{name}_crown", mesh)
    link_object(obj, coll)
    assign_material(obj, mats["foliage_dark"])


def add_hedge(
    name: str,
    center: Tuple[float, float, float],
    size: Tuple[float, float, float],
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
) -> None:
    add_box(name, center, size, mats["foliage_light"], coll, bevel=min(size) * 0.22)


# ---------------------------------------------------------------------------
# Furniture & Architectural Detail Helpers
# ---------------------------------------------------------------------------

def add_bed(
    name: str,
    center_xy: Tuple[float, float],
    z_floor: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    rotation_z: float = 0.0,
    width: float = 1.85,
    length: float = 2.1,
) -> None:
    """Modern tropical resort bed with timber platform, upholstered headboard, mattress, duvet & pillows."""
    rot = Matrix.Rotation(rotation_z, 4, "Z")
    base = Vector((center_xy[0], center_xy[1], z_floor))

    def _part(tag: str, local_pos: Tuple[float, float, float], size: Tuple[float, float, float], mat_key: str, bev: float = 0.02):
        wp = base + (rot @ Vector(local_pos))
        add_box(f"{name}_{tag}", (wp.x, wp.y, wp.z), size, mats[mat_key], coll, rotation_z=rotation_z, bevel=bev)

    # Timber platform frame
    _part("frame", (0.0, 0.0, 0.14), (width + 0.14, length + 0.10, 0.28), "dark_walnut", 0.015)
    # Headboard (at -Y local)
    _part("headboard", (0.0, -length * 0.5 - 0.04, 0.68), (width + 0.35, 0.10, 1.20), "wpc_wood", 0.02)
    # Mattress
    _part("mattress", (0.0, 0.02, 0.40), (width, length - 0.04, 0.26), "linen_white", 0.05)
    # Tropical sage/sand throw blanket over lower half
    _part("throw", (0.0, 0.48, 0.42), (width + 0.04, length * 0.46, 0.27), "fabric_accent", 0.04)
    # Two pillows
    for side, sx in (("L", -width * 0.24), ("R", width * 0.24)):
        _part(f"pillow_{side}", (sx, -length * 0.34, 0.59), (width * 0.38, 0.42, 0.16), "linen_white", 0.06)
    # Two nightstands + warm table lamps
    for side, sx in (("L", -(width * 0.5 + 0.34)), ("R", width * 0.5 + 0.34)):
        _part(f"nightstand_{side}", (sx, -length * 0.34, 0.26), (0.48, 0.42, 0.52), "dark_walnut", 0.015)
        _part(f"lamp_{side}", (sx, -length * 0.34, 0.68), (0.18, 0.18, 0.26), "warm_emissive", 0.04)


def add_sofa(
    name: str,
    center_xy: Tuple[float, float],
    z_floor: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    rotation_z: float = 0.0,
    width: float = 2.4,
    depth: float = 0.92,
) -> None:
    rot = Matrix.Rotation(rotation_z, 4, "Z")
    base = Vector((center_xy[0], center_xy[1], z_floor))

    def _part(tag: str, lp: Tuple[float, float, float], sz: Tuple[float, float, float], mk: str, bev: float = 0.03):
        wp = base + (rot @ Vector(lp))
        add_box(f"{name}_{tag}", (wp.x, wp.y, wp.z), sz, mats[mk], coll, rotation_z=rotation_z, bevel=bev)

    _part("base", (0.0, 0.0, 0.16), (width, depth, 0.22), "dark_walnut", 0.01)
    _part("seat", (0.0, 0.04, 0.36), (width - 0.18, depth - 0.14, 0.20), "fabric_sand", 0.05)
    _part("back", (0.0, -depth * 0.5 + 0.11, 0.62), (width, 0.20, 0.58), "fabric_sand", 0.05)
    for side, sx in (("L", -width * 0.5 + 0.09), ("R", width * 0.5 - 0.09)):
        _part(f"arm_{side}", (sx, 0.0, 0.46), (0.18, depth, 0.38), "fabric_sand", 0.04)


def add_dining_set(
    name: str,
    center_xy: Tuple[float, float],
    z_floor: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    rotation_z: float = 0.0,
    table_size: Tuple[float, float] = (1.6, 0.9),
    chairs: int = 4,
) -> None:
    rot = Matrix.Rotation(rotation_z, 4, "Z")
    base = Vector((center_xy[0], center_xy[1], z_floor))
    tw, td = table_size

    def _part(tag: str, lp: Tuple[float, float, float], sz: Tuple[float, float, float], mk: str, bev: float = 0.01):
        wp = base + (rot @ Vector(lp))
        add_box(f"{name}_{tag}", (wp.x, wp.y, wp.z), sz, mats[mk], coll, rotation_z=rotation_z, bevel=bev)

    _part("top", (0.0, 0.0, 0.74), (tw, td, 0.05), "wpc_wood", 0.015)
    for sx in (-tw * 0.42, tw * 0.42):
        for sy in (-td * 0.40, td * 0.40):
            _part(f"leg_{sx:.1f}_{sy:.1f}", (sx, sy, 0.36), (0.06, 0.06, 0.72), "matte_black", 0.005)

    per_side = max(1, chairs // 2)
    for s_idx, sy in enumerate((-td * 0.5 - 0.32, td * 0.5 + 0.32)):
        sign = -1.0 if s_idx == 0 else 1.0
        for c in range(per_side):
            cx = -tw * 0.32 + (0.0 if per_side == 1 else c * (tw * 0.64 / (per_side - 1)))
            _part(f"ch_seat_{s_idx}_{c}", (cx, sy, 0.44), (0.44, 0.44, 0.06), "fabric_sand", 0.015)
            _part(f"ch_back_{s_idx}_{c}", (cx, sy + sign * 0.20, 0.68), (0.44, 0.05, 0.42), "wpc_wood", 0.01)
            _part(f"ch_legs_{s_idx}_{c}", (cx, sy, 0.22), (0.38, 0.38, 0.44), "matte_black", 0.005)


def add_pool_lounger(
    name: str,
    center_xy: Tuple[float, float],
    z_floor: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    rotation_z: float = 0.0,
) -> None:
    rot = Matrix.Rotation(rotation_z, 4, "Z")
    base = Vector((center_xy[0], center_xy[1], z_floor))

    def _part(tag: str, lp: Tuple[float, float, float], sz: Tuple[float, float, float], mk: str, bev: float = 0.02):
        wp = base + (rot @ Vector(lp))
        add_box(f"{name}_{tag}", (wp.x, wp.y, wp.z), sz, mats[mk], coll, rotation_z=rotation_z, bevel=bev)

    _part("frame", (0.0, 0.0, 0.18), (0.72, 1.95, 0.12), "wpc_wood", 0.01)
    _part("pad", (0.0, 0.12, 0.29), (0.68, 1.38, 0.10), "linen_white", 0.03)
    # Tilted backrest
    wp = base + (rot @ Vector((0.0, -0.72, 0.44)))
    obj = add_box(f"{name}_back", (wp.x, wp.y, wp.z), (0.68, 0.56, 0.10), mats["linen_white"], coll, rotation_z=rotation_z, bevel=0.03)
    obj.rotation_euler = Euler((math.radians(32.0), 0.0, rotation_z), "XYZ")


def add_bathroom_fixtures(
    name: str,
    origin_xy: Tuple[float, float],
    z_floor: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
) -> None:
    """Compact modern resort bathroom set (vanity + mirror + toilet + glass shower)."""
    ox, oy = origin_xy
    add_box(f"{name}_vanity", (ox + 0.55, oy + 0.30, z_floor + 0.42), (1.0, 0.52, 0.84), mats["dark_walnut"], coll, bevel=0.015)
    add_box(f"{name}_counter", (ox + 0.55, oy + 0.30, z_floor + 0.86), (1.04, 0.56, 0.05), mats["white_stucco"], coll, bevel=0.01)
    add_box(f"{name}_mirror", (ox + 0.55, oy + 0.06, z_floor + 1.48), (0.90, 0.03, 0.90), mats["mirror"], coll)
    add_box(f"{name}_toilet_base", (ox + 1.45, oy + 0.36, z_floor + 0.22), (0.40, 0.62, 0.44), mats["linen_white"], coll, bevel=0.06)
    add_box(f"{name}_toilet_tank", (ox + 1.45, oy + 0.14, z_floor + 0.56), (0.40, 0.20, 0.44), mats["linen_white"], coll, bevel=0.03)
    add_box(f"{name}_shower_glass", (ox + 1.90, oy + 0.55, z_floor + 1.05), (0.02, 1.05, 2.10), mats["clear_glass"], coll)


def add_ebike(
    name: str,
    center_xy: Tuple[float, float],
    z_floor: float,
    mats: Dict[str, bpy.types.Material],
    coll: bpy.types.Collection,
    rotation_z: float = 0.0,
) -> None:
    """Stylized resort electric golf/shuttle e-bike on the E-Bike Transport Lane."""
    rot = Matrix.Rotation(rotation_z, 4, "Z")
    base = Vector((center_xy[0], center_xy[1], z_floor))

    def _box(tag: str, lp, sz, mk, bev=0.02):
        wp = base + (rot @ Vector(lp))
        add_box(f"{name}_{tag}", (wp.x, wp.y, wp.z), sz, mats[mk], coll, rotation_z=rotation_z, bevel=bev)

    # Chassis & canopy (resort e-trike / shuttle aesthetic)
    _box("chassis", (0.0, 0.0, 0.42), (2.2, 1.15, 0.32), "white_stucco", 0.05)
    _box("hood", (0.85, 0.0, 0.66), (0.55, 1.10, 0.38), "fabric_accent", 0.06)
    _box("seat_front", (0.20, 0.0, 0.72), (0.48, 1.02, 0.18), "fabric_sand", 0.04)
    _box("seat_back", (-0.55, 0.0, 0.72), (0.48, 1.02, 0.18), "fabric_sand", 0.04)
    _box("roof", (-0.10, 0.0, 1.72), (1.95, 1.18, 0.06), "matte_black", 0.02)
    for px in (-0.88, 0.55):
        for py in (-0.52, 0.52):
            _box(f"pillar_{px:.1f}_{py:.1f}", (px, py, 1.14), (0.04, 0.04, 1.15), "matte_black", 0.005)
    # 4 wheels
    for wx in (-0.75, 0.78):
        for wy in (-0.58, 0.58):
            wp = base + (rot @ Vector((wx, wy, 0.24)))
            add_cylinder(
                f"{name}_wheel_{wx:.1f}_{wy:.1f}",
                (wp.x, wp.y, wp.z),
                0.24,
                0.16,
                mats["matte_black"],
                coll,
                segments=14,
                rotation=(math.pi * 0.5, 0.0, rotation_z),
            )
