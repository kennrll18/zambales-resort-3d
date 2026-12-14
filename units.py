"""
Detailed Modern Tropical Resort architectural unit builders for the Zambales site plan:
- Single Room w/ Pool (Variant A & Variant B) — full exterior + furnished interior
- Family 2 Rooms — full exterior + furnished interior (living/dining/kitchen + 2 bedrooms + bath)
- A-House (A-Frame Villa) — iconic sloped fluted-metal roof + full-height glass gable + loft bedroom
- Forest Cafe + twin CR/CR pavilion
- Bottom-left Utility Strip (Laundry Area, His & Hers Toilet/Bath, Water Filtration)
"""

import math
from typing import Dict, Tuple

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from config import SiteConfig
from geometry_utils import (
    add_bathroom_fixtures,
    add_bed,
    add_box,
    add_box_minmax,
    add_cylinder,
    add_dining_set,
    add_fluted_wall,
    add_hedge,
    add_pool_lounger,
    add_sliding_glass_door,
    add_sofa,
    add_wall_with_openings,
    add_window,
    add_wpc_slat_fence,
    assign_material,
    ensure_collection,
    link_object,
)


def _add_interior_area_light(
    name: str,
    location: Tuple[float, float, float],
    energy: float,
    size_xy: Tuple[float, float],
    coll: bpy.types.Collection,
    color: Tuple[float, float, float] = (1.0, 0.86, 0.68),
    rotation: Tuple[float, float, float] = (0.0, 0.0, 0.0),
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="AREA")
    ldata.energy = energy
    ldata.color = color
    ldata.shape = "RECTANGLE"
    ldata.size = size_xy[0]
    ldata.size_y = size_xy[1]
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = Vector(location)
    lobj.rotation_euler = Euler(rotation, "XYZ")
    link_object(lobj, coll)
    return lobj


def _add_point_light(
    name: str,
    location: Tuple[float, float, float],
    energy: float,
    radius: float,
    coll: bpy.types.Collection,
    color: Tuple[float, float, float] = (1.0, 0.80, 0.54),
) -> bpy.types.Object:
    ldata = bpy.data.lights.new(name=name, type="POINT")
    ldata.energy = energy
    ldata.color = color
    ldata.shadow_soft_size = radius
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = Vector(location)
    link_object(lobj, coll)
    return lobj


# ---------------------------------------------------------------------------
# 1. SINGLE ROOM w/ POOL (Upper Row, facing South toward E-Bike Lane)
# ---------------------------------------------------------------------------

def build_single_room_with_pool(
    name: str,
    x0: float,
    y0: float,
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
    variant: str = "A",
) -> Dict[str, Tuple[float, float, float]]:
    """Build a Single Room w/ Pool villa facing -Y (E-Bike Transport Lane)."""
    coll = ensure_collection(name, parent_coll)
    w, d, h = cfg.single_pool_size
    t = cfg.wall_thickness
    zf = 0.28  # finished floor elevation

    # Courtyard occupies y0 .. y0 + 4.3, interior room occupies y0 + 4.3 .. y0 + d
    y_front = y0 + 4.3
    y_back = y0 + d
    x1 = x0 + w

    # --- Private Courtyard & Plunge Pool ---
    pw, pd, pdepth = cfg.pool_size
    if variant == "A":
        px0, px1 = x0 + 0.45, x0 + 0.45 + pw
        deck_x0, deck_x1 = px1, x1 - 0.15
    else:
        px1, px0 = x1 - 0.45, x1 - 0.45 - pw
        deck_x0, deck_x1 = x0 + 0.15, px0
    py0, py1 = y0 + 0.70, y0 + 0.70 + pd

    # Pool basin floor & walls (sunken into deck)
    add_box_minmax(f"{name}_pool_floor", px0, py0, -0.55, px1, py1, -0.45, mats["pool_tile"], coll)
    add_box_minmax(f"{name}_pool_wS", px0, py0 - 0.15, -0.55, px1, py0, zf, mats["pool_tile"], coll)
    add_box_minmax(f"{name}_pool_wN", px0, py1, -0.55, px1, py1 + 0.15, zf, mats["pool_tile"], coll)
    add_box_minmax(f"{name}_pool_wW", px0 - 0.15, py0 - 0.15, -0.55, px0, py1 + 0.15, zf, mats["pool_tile"], coll)
    add_box_minmax(f"{name}_pool_wE", px1, py0 - 0.15, -0.55, px1 + 0.15, py1 + 0.15, zf, mats["pool_tile"], coll)
    # Pool coping stones
    add_box_minmax(f"{name}_cope_S", px0 - 0.22, py0 - 0.22, zf, px1 + 0.22, py0, zf + 0.04, mats["paver_stone"], coll, bevel=0.01)
    add_box_minmax(f"{name}_cope_N", px0 - 0.22, py1, zf, px1 + 0.22, py1 + 0.22, zf + 0.04, mats["paver_stone"], coll, bevel=0.01)
    # Turquoise tropical water plane
    add_box_minmax(f"{name}_pool_water", px0 + 0.01, py0 + 0.01, zf - 0.12, px1 - 0.01, py1 - 0.01, zf - 0.08, mats["pool_water"], coll)

    # Surrounding warm timber sun deck (4 strips around pool)
    add_box_minmax(f"{name}_deck_side", deck_x0, y0 + 0.15, 0.0, deck_x1, y_front, zf, mats["wpc_wood"], coll, bevel=0.01)
    add_box_minmax(f"{name}_deck_walkN", x0 + 0.15, py1 + 0.15, 0.0, x1 - 0.15, y_front, zf, mats["wpc_wood"], coll, bevel=0.01)
    add_box_minmax(f"{name}_deck_walkS", x0 + 0.15, y0 + 0.15, 0.0, x1 - 0.15, py0 - 0.15, zf, mats["paver_stone"], coll)

    # Courtyard privacy walls (CHB/stucco + WPC slats, open entry doorway)
    gate_x = (deck_x0 + deck_x1) * 0.5
    add_wall_with_openings(
        f"{name}_yard_S", (x0, y0), (x1, y0), 0.0, 1.85, 0.16,
        [(gate_x - x0 - 0.75, gate_x - x0 + 0.75, 0.0, 1.85)], mats["white_stucco"], coll,
    )
    add_wpc_slat_fence(f"{name}_yard_W", (x0, y0), (x0, y_front), 0.0, 2.0, mats, coll, horizontal=True)
    add_wpc_slat_fence(f"{name}_yard_E", (x1, y0), (x1, y_front), 0.0, 2.0, mats, coll, horizontal=True)

    # Two sun loungers on the timber deck
    lounger_cx = (deck_x0 + deck_x1) * 0.5
    add_pool_lounger(f"{name}_lounger_1", (lounger_cx - 0.52, y0 + 2.35), zf, mats, coll, rotation_z=math.pi)
    add_pool_lounger(f"{name}_lounger_2", (lounger_cx + 0.52, y0 + 2.35), zf, mats, coll, rotation_z=math.pi)

    # Variant B adds a modern WPC sun-shading pergola over the lounge deck
    if variant == "B":
        for bx in (deck_x0 + 0.18, deck_x1 - 0.18):
            add_box(f"{name}_perg_post_{bx:.1f}", (bx, y0 + 0.95, zf + 1.45), (0.10, 0.10, 2.9), mats["matte_black"], coll)
        add_box(f"{name}_perg_beam", (lounger_cx, y0 + 0.95, zf + 2.90), (abs(deck_x1 - deck_x0), 0.12, 0.14), mats["matte_black"], coll)
        for i in range(9):
            ry = y0 + 1.15 + i * 0.34
            add_box(f"{name}_perg_rafter_{i}", (lounger_cx, ry, zf + 2.95), (abs(deck_x1 - deck_x0) - 0.1, 0.06, 0.12), mats["wpc_wood"], coll)

    # --- Villa Floor Slab (Bedroom + En-Suite Bathroom) ---
    bath_split_x = x0 + 5.75
    add_box_minmax(f"{name}_slab_base", x0, y_front, 0.0, x1, y_back, zf - 0.03, mats["warm_concrete"], coll)
    add_box_minmax(f"{name}_floor_bed", x0 + t, y_front + t, zf - 0.03, bath_split_x, y_back - t, zf, mats["wood_floor"], coll)
    add_box_minmax(f"{name}_floor_bath", bath_split_x, y_front + t, zf - 0.03, x1 - t, y_back - t, zf, mats["bath_tile"], coll)

    # --- Villa Exterior Walls ---
    # South facade (wide sliding glass door opening to private pool!)
    door_d0, door_d1 = 0.55, 5.15
    add_wall_with_openings(
        f"{name}_wall_S", (x0, y_front), (x1, y_front), zf, h, t,
        [(door_d0, door_d1, 0.0, 2.65), (6.35, 7.85, 1.35, 2.55)], mats["white_stucco"], coll,
    )
    add_sliding_glass_door(
        f"{name}_slider", (x0 + door_d0, y_front), (x0 + door_d1, y_front), zf, 2.65, 4, mats, coll,
    )
    add_window(f"{name}_bath_winS", (x0 + 6.35, y_front), (x0 + 7.85, y_front), zf + 1.35, 1.20, mats, coll, mullions=1)

    # North (rear) wall with clerestory window
    add_wall_with_openings(
        f"{name}_wall_N", (x0, y_back), (x1, y_back), zf, h, t,
        [(1.2, 4.5, 2.15, 2.85), (6.4, 7.8, 1.75, 2.65)], mats["white_stucco"], coll,
    )
    add_window(f"{name}_win_N1", (x0 + 1.2, y_back), (x0 + 4.5, y_back), zf + 2.15, 0.70, mats, coll, mullions=2)
    add_window(f"{name}_win_N2", (x0 + 6.4, y_back), (x0 + 7.8, y_back), zf + 1.75, 0.90, mats, coll, mullions=1)

    # West & East exterior walls
    add_wall_with_openings(
        f"{name}_wall_W", (x0, y_front), (x0, y_back), zf, h, t,
        [(1.4, 3.8, 0.85, 2.55)], mats["white_stucco"], coll,
    )
    add_window(f"{name}_win_W", (x0, y_front + 1.4), (x0, y_front + 3.8), zf + 0.85, 1.70, mats, coll, mullions=1)
    add_wall_with_openings(f"{name}_wall_E", (x1, y_front), (x1, y_back), zf, h, t, [], mats["white_stucco"], coll)

    # Interior bathroom partition wall with doorway
    add_wall_with_openings(
        f"{name}_bath_part", (bath_split_x, y_front + t), (bath_split_x, y_back - t), zf, h, 0.14,
        [(0.65, 1.55, 0.0, 2.25)], mats["white_stucco"], coll,
    )

    # --- Cantilevered Modern Tropical Roof (Wood Soffit + Fluted Metal Fascia) ---
    roof_z0 = zf + h
    # Warm wood ceiling & cantilevered overhang (projects 1.35m over pool deck)
    add_box_minmax(f"{name}_soffit", x0 - 0.55, y_front - 1.35, roof_z0, x1 + 0.55, y_back + 0.55, roof_z0 + 0.08, mats["wpc_wood"], coll)
    # Main roof slab + charcoal fluted fascia band
    add_box_minmax(f"{name}_roof_slab", x0 - 0.60, y_front - 1.40, roof_z0 + 0.08, x1 + 0.60, y_back + 0.60, roof_z0 + 0.44, mats["fluted_metal"], coll, bevel=0.02)
    # Decorative exterior recessed soffit downlights
    for lx in (x0 + 1.2, x0 + 3.5, x0 + 5.8, x0 + 7.5):
        add_box(f"{name}_ext_light_{lx:.1f}", (lx, y_front - 0.75, roof_z0 - 0.01), (0.16, 0.16, 0.02), mats["warm_emissive"], coll)

    # --- Interior Furnishings (Bedroom + En-Suite) ---
    bed_cx = x0 + 3.05
    bed_cy = y_back - 1.55
    # Vertical WPC wood slat feature wall behind king bed
    add_wpc_slat_fence(f"{name}_head_slats", (x0 + 1.35, y_back - t - 0.04), (x0 + 4.75, y_back - t - 0.04), zf, h - 0.05, mats, coll, slat_pitch=0.14)
    # King bed facing south (looking out to private pool!)
    add_bed(f"{name}_king_bed", (bed_cx, bed_cy), zf, mats, coll, rotation_z=math.pi, width=1.95, length=2.15)
    # Woven tropical area rug under bed
    add_box(f"{name}_rug", (bed_cx, bed_cy - 0.35, zf + 0.012), (3.1, 2.5, 0.024), mats["fabric_sand"], coll, bevel=0.01)
    # Wardrobe / minibar console on West wall
    add_box(f"{name}_wardrobe", (x0 + 0.48, y_back - 1.15, zf + 1.15), (0.62, 1.60, 2.30), mats["dark_walnut"], coll, bevel=0.015)
    add_box(f"{name}_tv_console", (x0 + 0.45, y_front + 2.40, zf + 0.35), (0.48, 1.80, 0.56), mats["dark_walnut"], coll, bevel=0.015)
    # Hanging warm pendant bulbs over nightstands
    for side, px in (("L", bed_cx - 1.30), ("R", bed_cx + 1.30)):
        add_cylinder(f"{name}_pend_cord_{side}", (px, bed_cy + 0.72, zf + 2.30), 0.01, 1.80, mats["matte_black"], coll)
        add_cylinder(f"{name}_pend_shade_{side}", (px, bed_cy + 0.72, zf + 1.35), 0.12, 0.18, mats["warm_emissive"], coll)

    # En-suite Bathroom fixtures
    add_bathroom_fixtures(f"{name}_bath", (bath_split_x + 0.25, y_back - 1.35), zf, mats, coll)

    # Interior warm architectural lighting
    _add_interior_area_light(f"{name}_ceil_light", (bed_cx, y_front + 2.7, roof_z0 - 0.12), 180.0, (2.4, 1.8), coll)
    _add_point_light(f"{name}_lamp_light_L", (bed_cx - 1.30, bed_cy + 0.72, zf + 1.25), 35.0, 0.18, coll)
    _add_point_light(f"{name}_lamp_light_R", (bed_cx + 1.30, bed_cy + 0.72, zf + 1.25), 35.0, 0.18, coll)

    return {
        "center": ((x0 + x1) * 0.5, (y0 + y_back) * 0.5, zf + 1.5),
        "interior_cam": (x0 + 5.20, y_back - 0.95, zf + 1.50),
        "interior_target": (x0 + 2.55, y0 + 2.25, zf + 0.85),
        "exterior_cam": (x0 + w * 0.62, y0 - 4.6, 2.95),
        "exterior_target": (x0 + w * 0.45, y_front + 0.2, 1.45),
    }


# ---------------------------------------------------------------------------
# 2. FAMILY 2 ROOMS (Lower Row Left, facing North toward E-Bike Lane)
# ---------------------------------------------------------------------------

def build_family_2rooms(
    name: str,
    x0: float,
    y0: float,
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
) -> Dict[str, Tuple[float, float, float]]:
    """Build a Family 2 Rooms modern tropical villa facing +Y (E-Bike Lane)."""
    coll = ensure_collection(name, parent_coll)
    w, d, h = cfg.family_2room_size
    t = cfg.wall_thickness
    zf = 0.30

    x1 = x0 + w
    y_veranda = y0 + d - 2.3  # Front veranda along north edge (facing E-bike lane)
    y_north = y0 + d

    # --- Floor Slabs & Front Veranda ---
    add_box_minmax(f"{name}_veranda_deck", x0, y_veranda, 0.0, x1, y_north, zf, mats["paver_stone"], coll, bevel=0.015)
    # Entry steps facing north
    add_box_minmax(f"{name}_step", x0 + 2.2, y_north, 0.0, x0 + 5.0, y_north + 0.42, zf * 0.5, mats["paver_stone"], coll)
    # Interior floor slab
    add_box_minmax(f"{name}_slab", x0, y0, 0.0, x1, y_veranda, zf - 0.03, mats["warm_concrete"], coll)
    add_box_minmax(f"{name}_wood_floor", x0 + t, y0 + t, zf - 0.03, x1 - t, y_veranda - t, zf, mats["wood_floor"], coll)
    # Bathroom tile floor (SW corner)
    add_box_minmax(f"{name}_bath_floor", x0 + t, y0 + t, zf - 0.02, x0 + 3.0, y0 + 2.6, zf + 0.005, mats["bath_tile"], coll)

    # --- Exterior Walls ---
    # North facade (facing E-bike lane): wide sliding glass into living room + Master bedroom window
    add_wall_with_openings(
        f"{name}_wall_N", (x0, y_veranda), (x1, y_veranda), zf, h, t,
        [(0.8, 5.0, 0.0, 2.75), (6.0, 8.6, 0.85, 2.65)], mats["white_stucco"], coll,
    )
    add_sliding_glass_door(f"{name}_slider_N", (x0 + 0.8, y_veranda), (x0 + 5.0, y_veranda), zf, 2.75, 4, mats, coll)
    add_window(f"{name}_win_masterN", (x0 + 6.0, y_veranda), (x0 + 8.6, y_veranda), zf + 0.85, 1.80, mats, coll, mullions=2)

    # South (rear) wall
    add_wall_with_openings(
        f"{name}_wall_S", (x0, y0), (x1, y0), zf, h, t,
        [(0.9, 2.3, 1.65, 2.55), (6.1, 8.4, 0.95, 2.55)], mats["white_stucco"], coll,
    )
    add_window(f"{name}_win_bathS", (x0 + 0.9, y0), (x0 + 2.3, y0), zf + 1.65, 0.90, mats, coll, mullions=1)
    add_window(f"{name}_win_bed2S", (x0 + 6.1, y0), (x0 + 8.4, y0), zf + 0.95, 1.60, mats, coll, mullions=1)

    # West wall (with kitchen/living window) & East wall
    add_wall_with_openings(
        f"{name}_wall_W", (x0, y0), (x0, y_veranda), zf, h, t,
        [(3.2, 6.4, 1.10, 2.55)], mats["white_stucco"], coll,
    )
    add_window(f"{name}_win_W", (x0, y0 + 3.2), (x0, y0 + 6.4), zf + 1.10, 1.45, mats, coll, mullions=2)
    add_wall_with_openings(f"{name}_wall_E", (x1, y0), (x1, y_veranda), zf, h, t, [], mats["white_stucco"], coll)

    # --- Interior Partitions (2 Bedrooms on East side + Bath SW) ---
    split_x = x0 + 5.35
    mid_y = y0 + 4.10
    # Vertical spine separating living/dining from the 2 bedrooms (with 2 bedroom doors)
    add_wall_with_openings(
        f"{name}_part_spine", (split_x, y0 + t), (split_x, y_veranda - t), zf, h, 0.14,
        [(2.65, 3.55, 0.0, 2.20), (4.35, 5.25, 0.0, 2.20)], mats["white_stucco"], coll,
    )
    # Partition between Bedroom 1 (North) and Bedroom 2 (South)
    add_wall_with_openings(
        f"{name}_part_beds", (split_x, mid_y), (x1 - t, mid_y), zf, h, 0.14, [], mats["white_stucco"], coll,
    )
    # Bathroom enclosure in SW corner
    add_wall_with_openings(
        f"{name}_part_bathN", (x0 + t, y0 + 2.65), (x0 + 3.05, y0 + 2.65), zf, h, 0.14,
        [(1.85, 2.70, 0.0, 2.20)], mats["white_stucco"], coll,
    )
    add_wall_with_openings(
        f"{name}_part_bathE", (x0 + 3.05, y0 + t), (x0 + 3.05, y0 + 2.65), zf, h, 0.14, [], mats["white_stucco"], coll,
    )

    # --- Modern Tropical Cantilevered Roof + Veranda Steel Columns ---
    roof_z0 = zf + h
    for cx in (x0 + 0.25, x0 + 5.25, x1 - 0.25):
        add_box(f"{name}_col_{cx:.1f}", (cx, y_north - 0.25, zf + h * 0.5), (0.14, 0.14, h), mats["matte_black"], coll)
    # Warm wood soffit + bold charcoal fluted fascia
    add_box_minmax(f"{name}_soffit", x0 - 0.55, y0 - 0.50, roof_z0, x1 + 0.55, y_north + 0.55, roof_z0 + 0.08, mats["wpc_wood"], coll)
    add_box_minmax(f"{name}_roof_slab", x0 - 0.62, y0 - 0.56, roof_z0 + 0.08, x1 + 0.62, y_north + 0.62, roof_z0 + 0.48, mats["fluted_metal"], coll, bevel=0.02)
    # Veranda WPC accent privacy slats on east & west edges
    add_wpc_slat_fence(f"{name}_ver_screenW", (x0, y_veranda), (x0, y_north - 0.25), zf, h, mats, coll, slat_pitch=0.18)

    # --- Interior Furniture ---
    # Open Living Area (front left, near big north sliding doors)
    add_sofa(f"{name}_sofa", (x0 + 2.55, y_veranda - 2.35), zf, mats, coll, rotation_z=0.0, width=2.55, depth=0.95)
    add_box(f"{name}_coffee_tbl", (x0 + 2.55, y_veranda - 1.25, zf + 0.22), (1.20, 0.68, 0.36), mats["wpc_wood"], coll, bevel=0.02)
    add_box(f"{name}_living_rug", (x0 + 2.55, y_veranda - 1.75, zf + 0.012), (2.9, 2.3, 0.024), mats["fabric_sand"], coll, bevel=0.01)
    # Vertical WPC accent slats on the spine wall facing living room
    add_wpc_slat_fence(f"{name}_living_slats", (split_x - 0.09, y_veranda - 2.95), (split_x - 0.09, y_veranda - 0.55), zf, h - 0.05, mats, coll, slat_pitch=0.14)

    # Dining Set & Kitchenette along West wall
    add_dining_set(f"{name}_dining", (x0 + 3.45, y0 + 3.85), zf, mats, coll, rotation_z=math.pi * 0.5, table_size=(1.75, 0.92), chairs=6)
    add_box(f"{name}_kit_base", (x0 + 0.55, y0 + 4.75, zf + 0.44), (0.68, 3.20, 0.88), mats["dark_walnut"], coll, bevel=0.015)
    add_box(f"{name}_kit_top", (x0 + 0.56, y0 + 4.75, zf + 0.90), (0.72, 3.24, 0.05), mats["white_stucco"], coll, bevel=0.01)
    add_box(f"{name}_kit_upper", (x0 + 0.42, y0 + 4.75, zf + 2.15), (0.38, 2.60, 0.72), mats["wpc_wood"], coll, bevel=0.01)
    add_box(f"{name}_fridge", (x0 + 0.58, y0 + 2.98, zf + 0.95), (0.72, 0.76, 1.90), mats["fluted_metal"], coll, bevel=0.02)

    # Master Bedroom (NE) + Bedroom 2 (SE)
    add_bed(f"{name}_bed_master", (x1 - 1.95, y_veranda - 2.15), zf, mats, coll, rotation_z=-math.pi * 0.5, width=1.75, length=2.05)
    add_bed(f"{name}_bed_room2", (x1 - 1.95, y0 + 2.05), zf, mats, coll, rotation_z=-math.pi * 0.5, width=1.65, length=2.00)

    # Shared Bathroom (SW)
    add_bathroom_fixtures(f"{name}_bath", (x0 + 0.35, y0 + 0.25), zf, mats, coll)

    # Veranda outdoor lounge bench
    add_sofa(f"{name}_veranda_sofa", (x0 + 7.2, y_veranda + 0.85), zf, mats, coll, rotation_z=0.0, width=1.85, depth=0.78)

    # Interior warm architectural lighting
    _add_interior_area_light(f"{name}_light_living", (x0 + 2.8, y_veranda - 1.8, roof_z0 - 0.12), 240.0, (2.8, 2.2), coll)
    _add_interior_area_light(f"{name}_light_dining", (x0 + 2.8, y0 + 4.1, roof_z0 - 0.12), 180.0, (2.2, 2.0), coll)
    _add_interior_area_light(f"{name}_light_master", (x1 - 2.0, y_veranda - 2.0, roof_z0 - 0.12), 140.0, (2.0, 1.8), coll)

    return {
        "center": ((x0 + x1) * 0.5, (y0 + y_north) * 0.5, zf + 1.6),
        "interior_cam": (x0 + 1.55, y0 + 3.15, zf + 1.52),
        "interior_target": (x0 + 4.15, y_veranda - 0.60, zf + 1.20),
        "exterior_cam": (x0 + w * 0.35, y_north + 6.0, 2.4),
        "exterior_target": (x0 + w * 0.5, y_veranda, 1.8),
    }


# ---------------------------------------------------------------------------
# 3. A-HOUSE / A-FRAME VILLA (Lower Row Right, facing North toward E-Bike Lane)
# ---------------------------------------------------------------------------

def _add_prism_mesh(
    name: str,
    verts_2d_xz: Tuple[Tuple[float, float], ...],
    y_start: float,
    y_end: float,
    mat: bpy.types.Material,
    coll: bpy.types.Collection,
) -> bpy.types.Object:
    """Extrude a 2D (x, z) polygon along Y from y_start to y_end."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    front = [bm.verts.new((x, y_start, z)) for (x, z) in verts_2d_xz]
    back = [bm.verts.new((x, y_end, z)) for (x, z) in verts_2d_xz]
    n = len(verts_2d_xz)
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_object(obj, coll)
    assign_material(obj, mat)
    return obj


def build_ahouse(
    name: str,
    x0: float,
    y0: float,
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
) -> Dict[str, Tuple[float, float, float]]:
    """Build an iconic Modern Tropical A-Frame villa facing +Y (E-Bike Lane)."""
    coll = ensure_collection(name, parent_coll)
    w, d, h_ridge = cfg.ahouse_size
    zf = 0.32
    cx = x0 + w * 0.5
    x1 = x0 + w
    y_glass = y0 + d - 2.1   # Front full-height triangular glass facade
    y_deck_n = y0 + d        # Front timber deck porch edge
    roof_y0 = y0 - 0.65
    roof_y1 = y_glass + 1.25  # Dramatic A-frame overhang above porch

    # --- Elevated Base Slab & Front Deck ---
    add_box_minmax(f"{name}_deck", x0, y_glass, 0.0, x1, y_deck_n, zf, mats["wpc_wood"], coll, bevel=0.015)
    add_box_minmax(f"{name}_step", cx - 1.25, y_deck_n, 0.0, cx + 1.25, y_deck_n + 0.45, zf * 0.5, mats["wpc_wood"], coll)
    add_box_minmax(f"{name}_slab", x0 + 0.15, y0, 0.0, x1 - 0.15, y_glass, zf - 0.03, mats["warm_concrete"], coll)
    add_box_minmax(f"{name}_floor", x0 + 0.25, y0 + 0.20, zf - 0.03, x1 - 0.25, y_glass - 0.05, zf, mats["wood_floor"], coll)

    # --- Sloped A-Frame Roof Panels (Outer Charcoal Fluted Metal + Inner Warm Timber) ---
    apex_z = zf + h_ridge
    eave_z = zf - 0.05
    roof_thick = 0.26
    inner_thick = 0.08
    half_w = w * 0.5

    # Left slope outer shell
    _add_prism_mesh(
        f"{name}_roof_L_outer",
        (
            (x0 - 0.22, eave_z),
            (x0 - 0.22 + roof_thick, eave_z),
            (cx, apex_z - roof_thick * 0.8),
            (cx, apex_z + roof_thick * 0.45),
        ),
        roof_y0,
        roof_y1,
        mats["fluted_metal"],
        coll,
    )
    # Right slope outer shell
    _add_prism_mesh(
        f"{name}_roof_R_outer",
        (
            (x1 + 0.22 - roof_thick, eave_z),
            (x1 + 0.22, eave_z),
            (cx, apex_z + roof_thick * 0.45),
            (cx, apex_z - roof_thick * 0.8),
        ),
        roof_y0,
        roof_y1,
        mats["fluted_metal"],
        coll,
    )
    # Inner warm wood ceiling lining (left & right slopes)
    _add_prism_mesh(
        f"{name}_ceil_L_wood",
        (
            (x0 + 0.04, zf),
            (x0 + 0.04 + inner_thick, zf),
            (cx, apex_z - roof_thick * 0.8 - inner_thick),
            (cx, apex_z - roof_thick * 0.8),
        ),
        roof_y0 + 0.05,
        roof_y1 - 0.05,
        mats["wpc_wood"],
        coll,
    )
    _add_prism_mesh(
        f"{name}_ceil_R_wood",
        (
            (x1 - 0.04 - inner_thick, zf),
            (x1 - 0.04, zf),
            (cx, apex_z - roof_thick * 0.8),
            (cx, apex_z - roof_thick * 0.8 - inner_thick),
        ),
        roof_y0 + 0.05,
        roof_y1 - 0.05,
        mats["wpc_wood"],
        coll,
    )

    # Exposed interior structural timber A-frame trusses
    for i in range(5):
        ry = y0 + 0.4 + i * ((y_glass - y0 - 0.8) / 4.0)
        _add_prism_mesh(
            f"{name}_rafter_L_{i}",
            ((x0 + 0.14, zf), (x0 + 0.34, zf), (cx, apex_z - 0.52), (cx, apex_z - 0.24)),
            ry - 0.07,
            ry + 0.07,
            mats["dark_walnut"],
            coll,
        )
        _add_prism_mesh(
            f"{name}_rafter_R_{i}",
            ((x1 - 0.34, zf), (x1 - 0.14, zf), (cx, apex_z - 0.24), (cx, apex_z - 0.52)),
            ry - 0.07,
            ry + 0.07,
            mats["dark_walnut"],
            coll,
        )

    # --- North Gable: Full-Height Architectural Triangular Glass Facade ---
    _add_prism_mesh(
        f"{name}_glass_gable_N",
        ((x0 + 0.25, zf + 0.05), (x1 - 0.25, zf + 0.05), (cx, apex_z - 0.35)),
        y_glass - 0.02,
        y_glass + 0.02,
        mats["clear_glass"],
        coll,
    )
    # Crisp matte-black steel mullions on North gable
    # Horizontal transoms at loft floor level (z = zf + 2.65) and mid-loft (z = zf + 4.35)
    for z_t in (zf + 2.65, zf + 4.35):
        frac = 1.0 - (z_t - zf) / h_ridge
        span = max(0.4, (w - 0.4) * frac)
        add_box(f"{name}_transom_{z_t:.1f}", (cx, y_glass, z_t), (span, 0.10, 0.08), mats["matte_black"], coll)
    # Vertical mullions rising to meet the sloped roof
    for dx in (-2.2, -1.0, 1.0, 2.2):
        mx = cx + dx
        m_top = zf + h_ridge * (1.0 - abs(dx) / half_w) - 0.22
        m_h = max(0.3, m_top - zf)
        add_box(f"{name}_mull_{dx:.1f}", (mx, y_glass, zf + m_h * 0.5), (0.07, 0.10, m_h), mats["matte_black"], coll)

    # --- South (Rear) Gable Wall (Stucco lower + triangular clerestory glass) ---
    split_h = 2.65
    frac_s = 1.0 - split_h / h_ridge
    _add_prism_mesh(
        f"{name}_gable_S_solid",
        (
            (x0 + 0.18, zf),
            (x1 - 0.18, zf),
            (cx + half_w * frac_s - 0.10, zf + split_h),
            (cx - half_w * frac_s + 0.10, zf + split_h),
        ),
        y0,
        y0 + 0.20,
        mats["white_stucco"],
        coll,
    )
    _add_prism_mesh(
        f"{name}_gable_S_glass",
        (
            (cx - half_w * frac_s + 0.15, zf + split_h),
            (cx + half_w * frac_s - 0.15, zf + split_h),
            (cx, apex_z - 0.35),
        ),
        y0 + 0.08,
        y0 + 0.12,
        mats["clear_glass"],
        coll,
    )

    # --- Mezzanine Loft Bedroom (Rear Half, Z = zf + 2.65) ---
    z_loft = zf + 2.65
    loft_y0, loft_y1 = y0 + 0.20, y0 + 3.95
    loft_half_w = half_w * (1.0 - 2.65 / h_ridge) - 0.12
    add_box_minmax(
        f"{name}_loft_slab",
        cx - loft_half_w, loft_y0, z_loft - 0.16,
        cx + loft_half_w, loft_y1, z_loft,
        mats["wood_floor"], coll,
    )
    # Minimalist glass + black steel loft railing overlooking double-height living room
    add_box_minmax(
        f"{name}_loft_rail_glass",
        cx - loft_half_w + 0.1, loft_y1 - 0.03, z_loft,
        cx + loft_half_w - 0.95, loft_y1, z_loft + 0.95,
        mats["clear_glass"], coll,
    )
    add_box_minmax(
        f"{name}_loft_rail_top",
        cx - loft_half_w + 0.05, loft_y1 - 0.05, z_loft + 0.95,
        cx + loft_half_w - 0.90, loft_y1 + 0.02, z_loft + 1.00,
        mats["matte_black"], coll,
    )
    # Loft Queen Bed overlooking the A-frame glass facade!
    add_bed(f"{name}_loft_bed", (cx - 0.25, loft_y0 + 1.45), z_loft, mats, coll, rotation_z=0.0, width=1.65, length=2.05)

    # Open-riser timber staircase along East slope up to loft
    steps = 11
    for s in range(steps):
        u = (s + 1) / steps
        sz = zf + u * (z_loft - zf)
        sy = loft_y1 + 2.1 - u * 2.15
        sx = cx + loft_half_w - 0.48
        add_box(f"{name}_stair_{s}", (sx, sy, sz), (0.82, 0.26, 0.05), mats["wpc_wood"], coll, bevel=0.008)

    # --- Ground Floor Furnishings (Double-Height Living + Kitchenette + Rear Bath) ---
    # Rear bath tucked beneath loft (SW)
    add_wall_with_openings(
        f"{name}_bath_front", (x0 + 0.85, y0 + 2.35), (x0 + 3.45, y0 + 2.35), zf, 2.50, 0.14,
        [(1.55, 2.35, 0.0, 2.15)], mats["white_stucco"], coll,
    )
    add_wall_with_openings(
        f"{name}_bath_east", (x0 + 3.45, y0 + 0.20), (x0 + 3.45, y0 + 2.35), zf, 2.50, 0.14, [], mats["white_stucco"], coll,
    )
    add_bathroom_fixtures(f"{name}_bath", (x0 + 1.05, y0 + 0.25), zf, mats, coll)

    # Living lounge facing the big north glass facade
    add_sofa(f"{name}_sofa", (cx - 0.35, loft_y1 + 0.35), zf, mats, coll, rotation_z=0.0, width=2.30, depth=0.90)
    add_box(f"{name}_coffee_tbl", (cx - 0.35, loft_y1 + 1.45, zf + 0.22), (1.10, 0.62, 0.36), mats["wpc_wood"], coll, bevel=0.02)
    add_box(f"{name}_rug", (cx - 0.35, loft_y1 + 1.05, zf + 0.012), (2.6, 2.1, 0.024), mats["fabric_sand"], coll, bevel=0.01)
    # Compact kitchenette along West base
    add_box(f"{name}_kit", (x0 + 1.15, loft_y1 + 1.45, zf + 0.44), (0.62, 1.85, 0.88), mats["dark_walnut"], coll, bevel=0.015)
    add_box(f"{name}_kit_top", (x0 + 1.15, loft_y1 + 1.45, zf + 0.90), (0.66, 1.89, 0.05), mats["white_stucco"], coll, bevel=0.01)

    # Dramatic hanging globe pendant light suspended from the A-frame ridge
    add_cylinder(f"{name}_ridge_cord", (cx - 0.25, loft_y1 + 1.25, apex_z - 1.35), 0.012, 2.10, mats["matte_black"], coll)
    add_box(f"{name}_ridge_bulb", (cx - 0.25, loft_y1 + 1.25, apex_z - 2.45), (0.34, 0.34, 0.34), mats["warm_emissive"], coll, bevel=0.14)

    # Front porch chairs
    add_box(f"{name}_porch_tbl", (cx - 1.55, y_deck_n - 1.05, zf + 0.32), (0.55, 0.55, 0.52), mats["wpc_wood"], coll, bevel=0.02)
    add_box(f"{name}_porch_ch1", (cx - 2.25, y_deck_n - 1.05, zf + 0.38), (0.65, 0.65, 0.72), mats["fabric_sand"], coll, bevel=0.04)

    # Warm Interior Lighting
    _add_point_light(f"{name}_pendant_light", (cx - 0.25, loft_y1 + 1.25, apex_z - 2.50), 220.0, 0.35, coll)
    _add_interior_area_light(f"{name}_loft_light", (cx - 0.25, loft_y0 + 1.65, apex_z - 1.25), 140.0, (1.8, 1.6), coll)

    return {
        "center": (cx, (y0 + y_deck_n) * 0.5, zf + 2.5),
        "interior_cam": (cx - 1.65, y_glass - 0.55, zf + 1.55),
        "interior_target": (cx + 0.15, loft_y0 + 2.1, zf + 2.35),
        "exterior_cam": (cx - 4.8, y_deck_n + 6.8, 2.45),
        "exterior_target": (cx + 0.5, y_glass, 2.85),
    }


# ---------------------------------------------------------------------------
# 4. FOREST CAFE + CR / CR (Bottom-Right Corner)
# ---------------------------------------------------------------------------

def build_forest_cafe_and_cr(
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
) -> Dict[str, Tuple[float, float, float]]:
    coll = ensure_collection("ForestCafe_and_CR", parent_coll)
    lx = cfg.lower_unit_x_positions
    right_ahouse_x1 = lx[3] + cfg.ahouse_size[0]

    # --- Twin CR / CR Block (Blueprint: two small boxes [CR][CR] beside right A-House) ---
    cr_x0 = right_ahouse_x1 + 1.2
    cr_y0 = cfg.lower_row_y0 + 0.3
    cw, cd, ch = cfg.cr_block_size
    add_box_minmax("CR_slab", cr_x0, cr_y0, 0.0, cr_x0 + cw, cr_y0 + cd, 0.22, mats["warm_concrete"], coll)
    add_wall_with_openings(
        "CR_wall_N", (cr_x0, cr_y0 + cd), (cr_x0 + cw, cr_y0 + cd), 0.22, ch, 0.16,
        [(0.45, 1.35, 0.0, 2.15), (2.85, 3.75, 0.0, 2.15)], mats["white_stucco"], coll,
    )
    add_wall_with_openings("CR_wall_S", (cr_x0, cr_y0), (cr_x0 + cw, cr_y0), 0.22, ch, 0.16, [], mats["white_stucco"], coll)
    add_wall_with_openings("CR_wall_W", (cr_x0, cr_y0), (cr_x0, cr_y0 + cd), 0.22, ch, 0.16, [], mats["white_stucco"], coll)
    add_wall_with_openings("CR_wall_E", (cr_x0 + cw, cr_y0), (cr_x0 + cw, cr_y0 + cd), 0.22, ch, 0.16, [], mats["white_stucco"], coll)
    # Two WPC wood restroom doors
    add_box("CR_door_1", (cr_x0 + 0.90, cr_y0 + cd, 1.30), (0.86, 0.06, 2.12), mats["wpc_wood"], coll)
    add_box("CR_door_2", (cr_x0 + 3.30, cr_y0 + cd, 1.30), (0.86, 0.06, 2.12), mats["wpc_wood"], coll)
    add_box_minmax("CR_roof", cr_x0 - 0.35, cr_y0 - 0.30, ch + 0.22, cr_x0 + cw + 0.35, cr_y0 + cd + 0.45, ch + 0.52, mats["fluted_metal"], coll, bevel=0.02)

    # --- Angled FOREST CAFE Open-Air Tropical Pavilion ---
    cafe_cx = right_ahouse_x1 + 7.2
    cafe_cy = cfg.lower_row_y0 + 7.8
    fw, fd, fh = cfg.forest_cafe_size
    ang = math.radians(cfg.forest_cafe_angle_deg)
    rot = Matrix.Rotation(ang, 4, "Z")
    base = Vector((cafe_cx, cafe_cy, 0.0))

    def _cbox(tag: str, lp: Tuple[float, float, float], sz: Tuple[float, float, float], mk: str, bev: float = 0.015):
        wp = base + (rot @ Vector(lp))
        return add_box(f"ForestCafe_{tag}", (wp.x, wp.y, wp.z), sz, mats[mk], coll, rotation_z=ang, bevel=bev)

    zf = 0.32
    # Timber deck platform
    _cbox("deck", (0.0, 0.0, zf * 0.5), (fw, fd, zf), "wpc_wood", 0.02)
    # 6 slim black steel columns
    for px in (-fw * 0.44, 0.0, fw * 0.44):
        for py in (-fd * 0.42, fd * 0.42):
            _cbox(f"col_{px:.1f}_{py:.1f}", (px, py, zf + fh * 0.5), (0.14, 0.14, fh), "matte_black", 0.005)
    # Perimeter roof steel frame + fluted metal fascia + WPC timber pergola rafters + skylight glass
    _cbox("roof_beam_N", (0.0, fd * 0.42, zf + fh), (fw + 0.6, 0.18, 0.28), "fluted_metal", 0.01)
    _cbox("roof_beam_S", (0.0, -fd * 0.42, zf + fh), (fw + 0.6, 0.18, 0.28), "fluted_metal", 0.01)
    _cbox("roof_beam_W", (-fw * 0.44, 0.0, zf + fh), (0.18, fd + 0.6, 0.28), "fluted_metal", 0.01)
    _cbox("roof_beam_E", (fw * 0.44, 0.0, zf + fh), (0.18, fd + 0.6, 0.28), "fluted_metal", 0.01)
    for i in range(13):
        rx = -fw * 0.42 + i * (fw * 0.84 / 12.0)
        _cbox(f"rafter_{i}", (rx, 0.0, zf + fh + 0.04), (0.07, fd + 0.4, 0.16), "wpc_wood", 0.005)
    _cbox("skylight_glass", (0.0, 0.0, zf + fh + 0.16), (fw + 0.4, fd + 0.4, 0.03), "clear_glass", 0.0)

    # Espresso / Cafe Bar Counter along back edge (+X local)
    _cbox("bar_backwall", (fw * 0.36, 0.0, zf + 1.55), (0.20, fd * 0.68, 3.10), "fluted_metal", 0.01)
    _cbox("bar_counter", (fw * 0.18, 0.0, zf + 0.52), (0.75, fd * 0.62, 1.04), "dark_walnut", 0.015)
    _cbox("bar_top", (fw * 0.16, 0.0, zf + 1.06), (0.85, fd * 0.64, 0.06), "wpc_wood", 0.01)
    _cbox("espresso_machine", (fw * 0.18, -0.5, zf + 1.32), (0.45, 0.72, 0.46), "matte_black", 0.02)

    # 4 Cafe dining tables & chairs
    for t_idx, (tx, ty) in enumerate(((-2.3, -1.6), (-2.3, 1.4), (-0.4, -1.7), (-0.4, 1.5))):
        wp = base + (rot @ Vector((tx, ty, 0.0)))
        add_dining_set(f"ForestCafe_tbl_{t_idx}", (wp.x, wp.y), zf, mats, coll, rotation_z=ang, table_size=(1.15, 0.85), chairs=4)

    # Warm glowing festoon string lights strung under the pergola!
    for s_row, sy in enumerate((-1.8, 0.0, 1.8)):
        for b in range(7):
            bx = -fw * 0.36 + b * (fw * 0.72 / 6.0)
            sag = -0.18 * math.sin((b / 6.0) * math.pi)
            wp = base + (rot @ Vector((bx, sy, zf + fh - 0.25 + sag)))
            add_box(f"Cafe_bulb_{s_row}_{b}", (wp.x, wp.y, wp.z), (0.09, 0.09, 0.11), mats["string_light"], coll, bevel=0.03)
    # Warm glow area light under Forest Cafe pergola
    wp_l = base + (rot @ Vector((-0.6, 0.0, zf + fh - 0.35)))
    _add_interior_area_light("ForestCafe_warm_light", (wp_l.x, wp_l.y, wp_l.z), 360.0, (5.5, 4.2), coll, color=(1.0, 0.80, 0.50))

    return {
        "center": (cafe_cx, cafe_cy, 1.8),
        "exterior_cam": (right_ahouse_x1 - 2.2, cfg.ebike_lane_y0 + 3.2, 2.35),
        "exterior_target": (cafe_cx, cafe_cy, 1.85),
    }


# ---------------------------------------------------------------------------
# 5. BOTTOM-LEFT UTILITY STRIP & TOP SEPTIC / TOILET BLOCK
# ---------------------------------------------------------------------------

def build_utilities(
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
) -> None:
    coll = ensure_collection("Utility_Buildings", parent_coll)
    y0 = 0.8
    zf = 0.22

    # 1. LAUNDRY AREA | 2. TOILET BATH (HIS & HERS) | 3. WATER FILTRATION
    specs = [
        ("Laundry_Area", 1.5, cfg.laundry_size, "white_stucco"),
        ("His_Hers_Toilet_Bath", 1.5 + cfg.laundry_size[0] + 0.6, cfg.his_hers_bath_size, "white_stucco"),
        ("Water_Filtration", 1.5 + cfg.laundry_size[0] + cfg.his_hers_bath_size[0] + 1.2, cfg.water_filtration_size, "warm_concrete"),
    ]
    for label, ux0, (uw, ud, uh), wall_mat in specs:
        add_box_minmax(f"{label}_slab", ux0, y0, 0.0, ux0 + uw, y0 + ud, zf, mats["warm_concrete"], coll)
        add_wall_with_openings(
            f"{label}_N", (ux0, y0 + ud), (ux0 + uw, y0 + ud), zf, uh, 0.18,
            [(1.2, 2.2, 0.0, 2.15), (uw - 2.4, uw - 1.4, 0.0, 2.15)], mats[wall_mat], coll,
        )
        add_wall_with_openings(f"{label}_S", (ux0, y0), (ux0 + uw, y0), zf, uh, 0.18, [], mats[wall_mat], coll)
        add_wall_with_openings(f"{label}_W", (ux0, y0), (ux0, y0 + ud), zf, uh, 0.18, [], mats[wall_mat], coll)
        add_wall_with_openings(f"{label}_E", (ux0 + uw, y0), (ux0 + uw, y0 + ud), zf, uh, 0.18, [], mats[wall_mat], coll)
        # Doors
        add_box(f"{label}_door1", (ux0 + 1.7, y0 + ud, zf + 1.07), (0.94, 0.06, 2.12), mats["wpc_wood"], coll)
        add_box(f"{label}_door2", (ux0 + uw - 1.9, y0 + ud, zf + 1.07), (0.94, 0.06, 2.12), mats["wpc_wood"], coll)
        # Flat modern roof overhang
        add_box_minmax(f"{label}_roof", ux0 - 0.35, y0 - 0.30, zf + uh, ux0 + uw + 0.35, y0 + ud + 0.55, zf + uh + 0.34, mats["fluted_metal"], coll, bevel=0.02)

    # Vertical water filtration cylinders peeking beside Water Filtration building
    wf_x = specs[2][1] + cfg.water_filtration_size[0] + 0.8
    for i in range(3):
        add_cylinder(f"Filtration_Tank_{i}", (wf_x + i * 0.85, y0 + 1.6, 1.05), 0.32, 1.95, mats["fluted_metal"], coll, segments=16)

    # --- Top Inner Fence Service Block (Blueprint: TOILET BATH + 2x SEPTIC TANKS) ---
    fy = cfg.inner_north_fence_y
    # Top-left Toilet/Bath next to Parking / Future Dev
    tb_x0 = cfg.parking_width + cfg.future_dev_width - 4.5
    add_box_minmax("North_ToiletBath_body", tb_x0, fy - 2.6, 0.0, tb_x0 + 3.6, fy - 0.2, 2.75, mats["white_stucco"], coll)
    add_box_minmax("North_ToiletBath_roof", tb_x0 - 0.25, fy - 2.85, 2.75, tb_x0 + 3.85, fy, 3.05, mats["fluted_metal"], coll, bevel=0.015)

    # 2 Concrete Septic Tank inspection slabs under/beside the Right of Way (exact blueprint positions)
    s1_x, s2_x = cfg.sewer_x_positions
    for idx, sx in enumerate((tb_x0 + 5.8, s2_x)):
        add_box(f"Septic_Tank_Pad_{idx+1}", (sx, fy + 0.95, 0.04), (3.4, 1.8, 0.08), mats["warm_concrete"], coll, bevel=0.01)
        for m in (-0.85, 0.85):
            add_box(f"Septic_Hatch_{idx+1}_{m:.1f}", (sx + m, fy + 0.95, 0.10), (0.62, 0.62, 0.05), mats["matte_black"], coll, bevel=0.008)

    # Subtle recessed cleanout inspection covers along the two vertical sewer corridors
    for s_idx, sx in enumerate((s1_x, s2_x)):
        for cy in (cfg.lower_row_y0 + 5.0, cfg.ebike_lane_y0 + cfg.ebike_lane_width * 0.5, cfg.upper_row_y0 + 5.0):
            add_box(f"Sewer_Cleanout_{s_idx}_{cy:.0f}", (sx, cy, 0.045), (0.45, 0.45, 0.03), mats["warm_concrete"], coll)
