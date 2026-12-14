"""
Master headless Blender scene generator & Cycles GPU renderer for the
Zambales Modern Tropical Resort Blueprint.

Usage (local or Google Colab):
    blender --background --python build_scene.py -- \
        --output ./renders \
        --res 1920x1080 \
        --samples 128 \
        --lighting golden_hour \
        --cameras all \
        --export-blend \
        --export-glb
"""

import argparse
import json
import math
import os
import random
import sys
from pathlib import Path
from typing import Dict, List, Tuple

# Ensure local project directory is importable inside Blender's bundled Python
SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import bpy
from mathutils import Vector

from config import SiteConfig
from geometry_utils import (
    add_box,
    add_box_minmax,
    add_canopy_tree,
    add_ebike,
    add_fluted_wall,
    add_hedge,
    add_palm_tree,
    add_wpc_slat_fence,
    ensure_collection,
    link_object,
)
from materials import create_material_library, setup_world_lighting
from units import (
    build_ahouse,
    build_family_2rooms,
    build_forest_cafe_and_cr,
    build_single_room_with_pool,
    build_utilities,
)


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1 :]
    else:
        argv = []

    p = argparse.ArgumentParser(description="Build & render Zambales Resort in Blender.")
    p.add_argument("--output", type=str, default=str(SCRIPT_DIR / "renders"), help="Output directory")
    p.add_argument("--res", type=str, default="1920x1080", help="Resolution WxH (e.g. 1920x1080 or 1280x720)")
    p.add_argument("--samples", type=int, default=128, help="Cycles samples per pixel")
    p.add_argument("--lighting", type=str, default="golden_hour", choices=["golden_hour", "midday", "twilight"])
    p.add_argument("--cameras", type=str, default="all", help="'all' or comma-separated camera names")
    p.add_argument("--overrides-json", type=str, default="", help="Optional JSON file overriding SiteConfig fields")
    p.add_argument("--export-blend", action="store_true", help="Save zambales_resort.blend")
    p.add_argument("--export-glb", action="store_true", help="Export zambales_resort.glb for 3D viewers")
    p.add_argument("--no-render", action="store_true", help="Only build/export scene without rendering PNGs")
    return p.parse_args(argv)


def load_config(overrides_path: str) -> SiteConfig:
    cfg = SiteConfig()
    if overrides_path and os.path.isfile(overrides_path):
        with open(overrides_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        for k, v in data.items():
            if hasattr(cfg, k):
                cur = getattr(cfg, k)
                if isinstance(cur, tuple) and isinstance(v, list):
                    v = tuple(v)
                setattr(cfg, k, v)
    return cfg


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def configure_cycles_gpu(scene: bpy.types.Scene, res_x: int, res_y: int, samples: int) -> str:
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 8.0

    # OpenImageDenoise (dramatically cleans interior & glass renders)
    scene.cycles.use_denoising = True
    if hasattr(scene.cycles, "denoiser"):
        try:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        except Exception:
            pass

    # Color Management: prefer AgX (Blender 4.0+) with Punchy look, fallback to Filmic
    cm = scene.view_settings
    for transform in ("AgX", "Filmic"):
        try:
            cm.view_transform = transform
            break
        except Exception:
            continue
    for look in ("AgX - Punchy", "AgX - Medium High Contrast", "Medium High Contrast", "None"):
        try:
            cm.look = look
            break
        except Exception:
            continue
    cm.exposure = 0.15

    # Auto-detect best GPU backend (OPTIX -> CUDA -> CPU fallback)
    prefs = bpy.context.preferences.addons.get("cycles")
    active_backend = "CPU"
    if prefs is not None:
        cp = prefs.preferences
        for backend in ("OPTIX", "CUDA"):
            try:
                cp.compute_device_type = backend
                cp.get_devices()
                gpu_found = False
                for dev in cp.devices:
                    if dev.type == backend:
                        dev.use = True
                        gpu_found = True
                    else:
                        dev.use = False
                if gpu_found:
                    scene.cycles.device = "GPU"
                    active_backend = backend
                    break
            except Exception:
                continue
    if active_backend == "CPU":
        scene.cycles.device = "CPU"
        print("[WARN] No CUDA/OPTIX GPU detected — falling back to CPU rendering.")
    else:
        print(f"[INFO] Cycles GPU acceleration enabled via {active_backend}.")
    return active_backend


def create_camera(
    name: str,
    location: Tuple[float, float, float],
    target: Tuple[float, float, float],
    coll: bpy.types.Collection,
    lens_mm: float = 28.0,
    ortho_scale: float = 0.0,
) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name=name)
    if ortho_scale > 0.0:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho_scale
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens_mm
    cam_data.clip_start = 0.1
    cam_data.clip_end = 500.0

    cam_obj = bpy.data.objects.new(name=name, object_data=cam_data)
    cam_obj.location = Vector(location)
    direction = Vector(target) - Vector(location)
    if direction.length < 1e-4:
        direction = Vector((0.0, 0.0, -1.0))
    # For straight top-down orthographic camera, keep +Y aligned with up
    if abs(direction.x) < 1e-3 and abs(direction.y) < 1e-3 and direction.z < 0:
        cam_obj.rotation_euler = (0.0, 0.0, 0.0)
    else:
        cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    link_object(cam_obj, coll)
    return cam_obj


# ---------------------------------------------------------------------------
# Site Hardscape, Perimeter Walls, Roads, Parking & Tropical Landscaping
# ---------------------------------------------------------------------------

def build_site_grounds_and_walls(
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
) -> None:
    coll = ensure_collection("Site_Grounds_and_Walls", parent_coll)
    W = cfg.site_width_x
    D = cfg.site_depth_y

    # Surrounding tropical meadow extending well past site borders
    add_box("Surrounding_Terrain", (W * 0.5, D * 0.5, -0.22), (W + 180.0, D + 180.0, 0.30), mats["grass"], coll)
    # Main manicured resort lawn pad
    add_box_minmax("Site_Lawn_Pad", -0.5, -0.5, -0.10, W + 0.5, D + 0.5, 0.0, mats["grass"], coll)

    # --- 1. PARKING LOT (Left 20 m, X = 0..20, Y = 5.5..inner_north_fence_y) ---
    park_y0 = 5.4
    park_y1 = cfg.inner_north_fence_y - 0.6
    add_box_minmax("Parking_Lot_Asphalt", 0.5, park_y0, 0.0, cfg.parking_width - 0.3, park_y1, 0.06, mats["asphalt"], coll)
    # Concrete wheel curbs & white parking bay lines (2 facing columns of stalls)
    for sy in range(int(park_y0) + 2, int(park_y1) - 1, 3):
        add_box(f"Park_Line_W_{sy}", (3.2, float(sy), 0.068), (5.0, 0.12, 0.01), mats["road_paint"], coll)
        add_box(f"Park_Line_E_{sy}", (16.4, float(sy), 0.068), (5.0, 0.12, 0.01), mats["road_paint"], coll)
    add_box_minmax("Parking_Curb_E", cfg.parking_width - 0.35, park_y0, 0.0, cfg.parking_width - 0.15, park_y1, 0.16, mats["warm_concrete"], coll)

    # --- 2. FOR FUTURE DEVELOPMENT (X = 20..45 m, 25m wide -> total 45m span) ---
    fd_x0 = cfg.parking_width + 0.6
    fd_x1 = cfg.parking_width + cfg.future_dev_width - 0.6
    add_box_minmax("FutureDev_Border_W", fd_x0, 5.4, 0.0, fd_x0 + 0.22, park_y1, 0.14, mats["paver_stone"], coll)
    add_box_minmax("FutureDev_Border_E", fd_x1 - 0.22, 5.4, 0.0, fd_x1, park_y1, 0.14, mats["paver_stone"], coll)
    add_box_minmax("FutureDev_Border_S", fd_x0, 5.4, 0.0, fd_x1, 5.62, 0.14, mats["paver_stone"], coll)
    add_box_minmax("FutureDev_Border_N", fd_x0, park_y1 - 0.22, 0.0, fd_x1, park_y1, 0.14, mats["paver_stone"], coll)

    # --- 3. E-BIKE TRANSPORT LANE (5.8 m wide horizontal resort spine) ---
    lane_x0 = cfg.parking_width - 0.3
    lane_x1 = W - 2.2
    ly0, ly1 = cfg.ebike_lane_y0, cfg.ebike_lane_y1
    add_box_minmax("EBike_Lane_Pavers", lane_x0, ly0, 0.0, lane_x1, ly1, 0.08, mats["paver_stone"], coll)
    # Stone curbs along north & south edges of E-Bike lane
    add_box_minmax("EBike_Curb_S", lane_x0, ly0 - 0.18, 0.0, lane_x1, ly0, 0.15, mats["warm_concrete"], coll)
    add_box_minmax("EBike_Curb_N", lane_x0, ly1, 0.0, lane_x1, ly1 + 0.18, 0.15, mats["warm_concrete"], coll)
    # Subtle dashed center guide line for two-way e-bike traffic
    lane_mid_y = (ly0 + ly1) * 0.5
    for dx in range(int(lane_x0) + 2, int(lane_x1) - 2, 4):
        add_box(f"EBike_Dash_{dx}", (float(dx), lane_mid_y, 0.086), (1.8, 0.12, 0.01), mats["road_paint"], coll)

    # Connecting paver walkways from E-Bike lane straight to every villa entry gate / steps
    for idx, ux in enumerate(cfg.upper_unit_x_positions):
        # Align with courtyard gate (East side for Variant A, West side for Variant B)
        gate_cx = (ux + cfg.single_pool_size[0] - 2.0) if idx < 2 else (ux + 2.0)
        add_box_minmax(f"Walkway_U_{idx}", gate_cx - 0.85, ly1 + 0.18, 0.0, gate_cx + 0.85, cfg.upper_row_y0 + 0.15, 0.08, mats["paver_stone"], coll)
    for idx, lx in enumerate(cfg.lower_unit_x_positions):
        if idx < 2:
            step_cx = lx + 3.60  # Family 2 Rooms front steps
            unit_d = cfg.family_2room_size[1]
        else:
            step_cx = lx + cfg.ahouse_size[0] * 0.5  # A-House center porch steps
            unit_d = cfg.ahouse_size[1]
        add_box_minmax(f"Walkway_L_{idx}", step_cx - 1.0, cfg.lower_row_y0 + unit_d, 0.0, step_cx + 1.0, ly0 - 0.18, 0.08, mats["paver_stone"], coll)

    # Warm architectural path bollard lights along E-Bike Transport Lane
    for bx in range(int(cfg.villa_x_start) - 4, int(lane_x1) - 2, 7):
        for side, by in (("S", ly0 - 0.42), ("N", ly1 + 0.42)):
            add_box(f"Bollard_{side}_{bx}_post", (float(bx), by, 0.35), (0.12, 0.12, 0.70), mats["matte_black"], coll)
            add_box(f"Bollard_{side}_{bx}_glow", (float(bx), by, 0.62), (0.13, 0.13, 0.14), mats["warm_emissive"], coll)

    # Stylized resort E-Bikes along the E-Bike Transport Lane
    add_ebike("Resort_EBike_1", (cfg.villa_x_start + 7.5, lane_mid_y - 1.25), 0.08, mats, coll, rotation_z=0.05)
    add_ebike("Resort_EBike_2", (cfg.villa_x_start + 26.0, lane_mid_y + 1.30), 0.08, mats, coll, rotation_z=math.pi - 0.04)
    add_ebike("Resort_EBike_3", (cfg.parking_width + 4.5, lane_mid_y - 1.10), 0.08, mats, coll, rotation_z=0.0)

    # --- 4. RIGHT OF WAY (Top 5.0 m Access Road) ---
    row_y0 = cfg.inner_north_fence_y
    row_y1 = cfg.site_depth_y
    add_box_minmax("Right_of_Way_Road", 0.0, row_y0, 0.0, W, row_y1, 0.07, mats["row_road"], coll)

    # --- 5. PERIMETER WALLS (CHB + WPC FENCE + FLUTED METAL CLADDING) ---
    chb_h = cfg.chb_wall_height
    wpc_h = cfg.wpc_fence_top_height

    # Outer North boundary: CHB wall + WPC Fence topping (Blueprint: "CHB" + "WPC FENCE")
    add_box_minmax("North_CHB_Wall", 0.0, row_y1 - 0.22, 0.0, W, row_y1, chb_h, mats["chb_wall"], coll)
    add_wpc_slat_fence("North_WPC_Fence_Top", (0.0, row_y1 - 0.11), (W, row_y1 - 0.11), chb_h, wpc_h, mats, coll, horizontal=True)

    # Inner North boundary (South side of Right of Way):
    # - Entry opening into Parking Lot (X = 4..12 m)
    # - Fluted Metal Cladding architectural frontage (X = 12..46 m, Blueprint: "FLUTED METAL CLADDING")
    # - CHB + WPC privacy wall behind Upper Row villas (X = 46..W)
    add_fluted_wall("Fluted_Cladding_West", (0.0, row_y0), (4.0, row_y0), 0.0, cfg.fluted_fence_height, mats["fluted_metal"], coll)
    add_fluted_wall("Fluted_Cladding_Main", (12.0, row_y0), (46.0, row_y0), 0.0, cfg.fluted_fence_height, mats["fluted_metal"], coll)
    # Modern entry gate arch beam over Parking entrance
    add_box("Entry_Gate_Pillar_L", (4.0, row_y0, 1.55), (0.45, 0.45, 3.1), mats["warm_concrete"], coll)
    add_box("Entry_Gate_Pillar_R", (12.0, row_y0, 1.55), (0.45, 0.45, 3.1), mats["warm_concrete"], coll)
    add_box("Entry_Gate_Beam", (8.0, row_y0, 3.25), (8.6, 0.55, 0.36), mats["fluted_metal"], coll, bevel=0.02)
    # Inner North fence behind the villas
    add_box_minmax("Inner_North_CHB", 46.0, row_y0 - 0.20, 0.0, W, row_y0, 1.85, mats["chb_wall"], coll)
    add_wpc_slat_fence("Inner_North_WPC", (46.0, row_y0 - 0.10), (W, row_y0 - 0.10), 1.85, 0.55, mats, coll, horizontal=True)

    # South, West & East Perimeter CHB Walls
    add_box_minmax("South_CHB_Wall", 0.0, 0.0, 0.0, W, 0.22, chb_h, mats["chb_wall"], coll)
    add_box_minmax("West_CHB_Wall", 0.0, 0.0, 0.0, 0.22, row_y0, chb_h, mats["chb_wall"], coll)
    add_box_minmax("East_CHB_Wall", W - 0.22, 0.0, 0.0, W, row_y0, chb_h, mats["chb_wall"], coll)


def build_tropical_landscaping(
    cfg: SiteConfig,
    mats: Dict[str, bpy.types.Material],
    parent_coll: bpy.types.Collection,
) -> None:
    coll = ensure_collection("Tropical_Landscaping", parent_coll)
    rng = random.Random(cfg.random_seed)
    W = cfg.site_width_x
    ly0, ly1 = cfg.ebike_lane_y0, cfg.ebike_lane_y1

    # 1. Palms lining the E-Bike Transport Lane (avoiding walkways & camera sightlines)
    palm_pts = [
        (cfg.parking_width + 3.0, ly0 - 1.5),
        (cfg.parking_width + 13.0, ly0 - 1.5),
        (cfg.parking_width + 22.0, ly0 - 1.5),
        (cfg.parking_width + 6.0, ly1 + 1.5),
        (cfg.parking_width + 17.5, ly1 + 1.5),
        (cfg.villa_x_start - 1.2, ly1 + 1.4),
        (cfg.villa_x_start - 1.2, ly0 - 1.4),
    ]
    # Palms in the garden dividers between villa pairs
    s1, s2 = cfg.sewer_x_positions
    ux = cfg.upper_unit_x_positions
    mid_x = (ux[1] + cfg.single_pool_size[0] + ux[2]) * 0.5
    for px in (s1, mid_x, s2):
        palm_pts.append((px, ly1 + 1.5))
        palm_pts.append((px, ly0 - 1.5))
        palm_pts.append((px, cfg.upper_row_y1 - 1.2))
        palm_pts.append((px, cfg.lower_row_y0 + 1.4))

    # Perimeter framing palms (parking lot & north backdrop)
    for px in (2.0, 19.0, 29.0, 39.0, 52.0, 66.0, 82.0):
        palm_pts.append((px, cfg.site_depth_y + 2.5))

    for i, (px, py) in enumerate(palm_pts):
        add_palm_tree(f"Palm_{i:02d}", (px, py), rng.uniform(5.6, 8.2), mats, coll, seed=100 + i)

    # 2. Lush Forest Canopy Trees surrounding the FOREST CAFE (bottom-right!)
    cafe_x = W - 5.5
    forest_trees = [
        (W - 1.8, 2.2, 7.8, 2.8),
        (W - 1.4, 9.5, 8.5, 3.1),
        (W - 2.2, 16.5, 7.2, 2.5),
        (W + 3.0, 4.5, 9.2, 3.4),
        (W + 3.5, 12.0, 8.6, 3.2),
        (W + 2.5, 22.0, 8.0, 2.8),
        (cafe_x - 3.0, 1.8, 6.4, 2.2),
        (cafe_x - 5.5, 13.5, 6.2, 2.1),
        # Background forest trees outside south & west perimeter for realism
        (12.0, -4.5, 8.5, 3.2),
        (32.0, -5.0, 9.0, 3.4),
        (56.0, -4.5, 8.2, 3.0),
        (76.0, -4.5, 8.8, 3.2),
        (-4.5, 14.0, 8.4, 3.0),
        (-4.5, 28.0, 8.0, 2.9),
    ]
    for i, (tx, ty, th, tr) in enumerate(forest_trees):
        add_canopy_tree(f"ForestTree_{i:02d}", (tx, ty), th, tr, mats, coll, seed=300 + i)

    # 3. Manicured tropical hedges along E-Bike garden strips & entry
    for hx in range(int(cfg.parking_width) + 2, int(cfg.villa_x_start) - 2, 5):
        add_hedge(f"Hedge_Entry_S_{hx}", (float(hx), ly0 - 1.1, 0.35), (3.4, 0.85, 0.70), mats, coll)
        add_hedge(f"Hedge_Entry_N_{hx}", (float(hx), ly1 + 1.1, 0.35), (3.4, 0.85, 0.70), mats, coll)


# ---------------------------------------------------------------------------
# Build Complete Scene & Render Cameras
# ---------------------------------------------------------------------------

def build_full_scene(cfg: SiteConfig) -> Dict[str, bpy.types.Object]:
    clear_scene()
    scene = bpy.context.scene
    mats = create_material_library()
    setup_world_lighting(scene, preset=cfg.lighting_preset)

    root_coll = ensure_collection("Zambales_Resort")

    # 1. Site hardscape, parking, Future Dev, E-Bike Lane, Right of Way, perimeter walls
    build_site_grounds_and_walls(cfg, mats, root_coll)

    # 2. Upper Row: 2x Single Room w/ Pool (A) + 2x Single Room w/ Pool B
    ux = cfg.upper_unit_x_positions
    uy = cfg.upper_row_y0
    upper_anchors = []
    for i, x0 in enumerate(ux):
        variant = "A" if i < 2 else "B"
        label = f"SingleRoom_Pool_{'A' if variant == 'A' else 'B'}_{i+1}"
        upper_anchors.append(build_single_room_with_pool(label, x0, uy, cfg, mats, root_coll, variant=variant))

    # 3. Lower Row: 2x Family 2 Rooms + 2x A-House
    lx = cfg.lower_unit_x_positions
    ly = cfg.lower_row_y0
    fam_anchors = [
        build_family_2rooms("Family_2Rooms_1", lx[0], ly, cfg, mats, root_coll),
        build_family_2rooms("Family_2Rooms_2", lx[1], ly, cfg, mats, root_coll),
    ]
    ahouse_anchors = [
        build_ahouse("A_House_1", lx[2], ly, cfg, mats, root_coll),
        build_ahouse("A_House_2", lx[3], ly, cfg, mats, root_coll),
    ]

    # 4. Forest Cafe + Twin CR/CR + Bottom-left Utilities & Septic Tanks
    cafe_anchors = build_forest_cafe_and_cr(cfg, mats, root_coll)
    build_utilities(cfg, mats, root_coll)

    # 5. Tropical Palms, Canopy Trees & Hedges
    build_tropical_landscaping(cfg, mats, root_coll)

    # 6. Curated Exterior & Interior Architectural Cameras
    cam_coll = ensure_collection("Cameras", root_coll)
    W = cfg.site_width_x
    D = cfg.site_depth_y
    lane_mid_y = (cfg.ebike_lane_y0 + cfg.ebike_lane_y1) * 0.5

    cameras: Dict[str, bpy.types.Object] = {}
    cameras["01_aerial_masterplan"] = create_camera(
        "01_aerial_masterplan",
        location=(W * 0.48, -36.0, 42.0),
        target=(W * 0.52, D * 0.48, 1.5),
        coll=cam_coll,
        lens_mm=30.0,
    )
    cameras["02_topdown_siteplan"] = create_camera(
        "02_topdown_siteplan",
        location=(W * 0.50, D * 0.50, 95.0),
        target=(W * 0.50, D * 0.50, 0.0),
        coll=cam_coll,
        ortho_scale=max(W * 1.08, D * 1.95),
    )
    cameras["03_ebike_lane_eyelevel"] = create_camera(
        "03_ebike_lane_eyelevel",
        location=(cfg.villa_x_start - 5.5, lane_mid_y - 0.6, 1.75),
        target=(W - 8.0, lane_mid_y + 0.4, 2.2),
        coll=cam_coll,
        lens_mm=26.0,
    )
    cameras["04_forest_cafe_exterior"] = create_camera(
        "04_forest_cafe_exterior",
        location=cafe_anchors["exterior_cam"],
        target=cafe_anchors["exterior_target"],
        coll=cam_coll,
        lens_mm=26.0,
    )
    cameras["05_single_pool_exterior"] = create_camera(
        "05_single_pool_exterior",
        location=upper_anchors[0]["exterior_cam"],
        target=upper_anchors[0]["exterior_target"],
        coll=cam_coll,
        lens_mm=26.0,
    )
    cameras["06_single_pool_interior"] = create_camera(
        "06_single_pool_interior",
        location=upper_anchors[0]["interior_cam"],
        target=upper_anchors[0]["interior_target"],
        coll=cam_coll,
        lens_mm=22.0,
    )
    cameras["07_family_2rooms_interior"] = create_camera(
        "07_family_2rooms_interior",
        location=fam_anchors[0]["interior_cam"],
        target=fam_anchors[0]["interior_target"],
        coll=cam_coll,
        lens_mm=22.0,
    )
    cameras["08_ahouse_exterior"] = create_camera(
        "08_ahouse_exterior",
        location=ahouse_anchors[0]["exterior_cam"],
        target=ahouse_anchors[0]["exterior_target"],
        coll=cam_coll,
        lens_mm=26.0,
    )
    cameras["09_ahouse_interior"] = create_camera(
        "09_ahouse_interior",
        location=ahouse_anchors[0]["interior_cam"],
        target=ahouse_anchors[0]["interior_target"],
        coll=cam_coll,
        lens_mm=20.0,
    )

    scene.camera = cameras["01_aerial_masterplan"]
    return cameras


def main() -> None:
    args = parse_args()
    cfg = load_config(args.overrides_json)
    cfg.lighting_preset = args.lighting
    cfg.cycles_samples = args.samples
    res_x, res_y = (int(x) for x in args.res.lower().split("x"))

    out_dir = Path(args.output).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[INFO] Building Zambales Modern Tropical Resort scene...")
    cameras = build_full_scene(cfg)
    scene = bpy.context.scene
    backend = configure_cycles_gpu(scene, res_x, res_y, args.samples)

    if args.export_blend:
        blend_path = out_dir / "zambales_resort.blend"
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[INFO] Saved Blender project: {blend_path}")

    if args.export_glb:
        glb_path = out_dir / "zambales_resort.glb"
        try:
            bpy.ops.export_scene.gltf(filepath=str(glb_path), export_format="GLB")
            print(f"[INFO] Exported 3D GLB model: {glb_path}")
        except Exception as exc:
            print(f"[WARN] GLB export skipped: {exc}")

    if args.no_render:
        print("[INFO] --no-render specified; skipping PNG rendering.")
        return

    if args.cameras.strip().lower() == "all":
        cam_list = list(cameras.keys())
    else:
        requested = [c.strip() for c in args.cameras.split(",") if c.strip()]
        cam_list = [c for c in requested if c in cameras]
        missing = [c for c in requested if c not in cameras]
        if missing:
            print(f"[WARN] Unknown camera names ignored: {missing}")

    print(f"[INFO] Rendering {len(cam_list)} camera(s) at {res_x}x{res_y}, {args.samples} samples ({backend})...")
    for cam_name in cam_list:
        scene.camera = cameras[cam_name]
        out_file = out_dir / f"{cam_name}.png"
        scene.render.filepath = str(out_file)
        print(f"  -> Rendering {cam_name} -> {out_file.name}")
        bpy.ops.render.render(write_still=True)

    print(f"[DONE] All renders saved to: {out_dir}")


if __name__ == "__main__":
    main()
