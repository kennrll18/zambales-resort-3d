"""
Procedural PBR materials and tropical sky/lighting setup for Blender 4.x (with 3.6 fallback).
All shaders use Object-space procedural nodes so no external textures are required.
"""

import math
from typing import Dict, Iterable, Tuple

import bpy


def _set_input(node: bpy.types.Node, names: Iterable[str], value) -> None:
    for n in names:
        if n in node.inputs:
            node.inputs[n].default_value = value
            return


def _new_material(name: str) -> Tuple[bpy.types.Material, bpy.types.NodeTree, bpy.types.Node, bpy.types.Node]:
    if name in bpy.data.materials:
        mat = bpy.data.materials[name]
        mat.node_tree.nodes.clear()
    else:
        mat = bpy.data.materials.new(name=name)
        mat.use_nodes = True
        mat.node_tree.nodes.clear()
    nt = mat.node_tree
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (500, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (180, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out


def _add_noise_bump(
    nt: bpy.types.NodeTree,
    bsdf: bpy.types.Node,
    scale: float,
    detail: float,
    strength: float,
    stretch: Tuple[float, float, float] = (1.0, 1.0, 1.0),
    color_a: Tuple[float, float, float, float] = None,
    color_b: Tuple[float, float, float, float] = None,
) -> None:
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-800, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-600, 0)
    mp.inputs["Scale"].default_value = stretch
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-380, 0)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = detail
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(mp.outputs["Vector"], noise.inputs["Vector"])

    if strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (-60, -160)
        bump.inputs["Strength"].default_value = strength
        bump.inputs["Distance"].default_value = 0.015
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if color_a is not None and color_b is not None:
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.location = (-120, 140)
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = color_a
        ramp.color_ramp.elements[1].position = 0.78
        ramp.color_ramp.elements[1].color = color_b
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])


def _make_brick_material(
    name: str,
    col1: Tuple[float, float, float, float],
    col2: Tuple[float, float, float, float],
    mortar: Tuple[float, float, float, float],
    scale: float,
    brick_w: float,
    row_h: float,
    roughness: float,
    bump_strength: float,
) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_material(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-650, 0)
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-350, 80)
    brick.inputs["Color1"].default_value = col1
    brick.inputs["Color2"].default_value = col2
    brick.inputs["Mortar"].default_value = mortar
    brick.inputs["Scale"].default_value = scale
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = row_h
    nt.links.new(tc.outputs["Object"], brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-80, -140)
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.01
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    _set_input(bsdf, ("Roughness",), roughness)
    return mat


def _make_arch_glass(name: str) -> bpy.types.Material:
    """
    Architectural glass shader: crisp reflection & transparency without casting
    dark Cycles shadow noise into interiors.
    """
    mat, nt, bsdf, out = _new_material(name)
    _set_input(bsdf, ("Base Color",), (0.86, 0.94, 0.96, 1.0))
    _set_input(bsdf, ("Roughness",), 0.03)
    _set_input(bsdf, ("IOR",), 1.48)
    _set_input(bsdf, ("Transmission Weight", "Transmission"), 0.92)
    _set_input(bsdf, ("Specular IOR Level", "Specular"), 0.55)

    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (180, -240)
    transp.inputs["Color"].default_value = (0.94, 0.98, 1.0, 1.0)

    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (180, 260)

    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (400, 0)
    out.location = (620, 0)

    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_pool_water(name: str) -> bpy.types.Material:
    mat, nt, bsdf, out = _new_material(name)
    _set_input(bsdf, ("Base Color",), (0.16, 0.72, 0.78, 1.0))
    _set_input(bsdf, ("Roughness",), 0.025)
    _set_input(bsdf, ("IOR",), 1.333)
    _set_input(bsdf, ("Transmission Weight", "Transmission"), 0.88)
    _add_noise_bump(nt, bsdf, scale=3.8, detail=4.0, strength=0.06, stretch=(1.0, 1.0, 1.0))

    # Mix with transparent for shadow rays so pool tiles glow bright turquoise
    transp = nt.nodes.new("ShaderNodeBsdfTransparent")
    transp.location = (180, -240)
    transp.inputs["Color"].default_value = (0.65, 0.92, 0.96, 1.0)
    lp = nt.nodes.new("ShaderNodeLightPath")
    lp.location = (180, 260)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.location = (400, 0)
    out.location = (620, 0)
    nt.links.new(lp.outputs["Is Shadow Ray"], mix.inputs["Fac"])
    nt.links.new(bsdf.outputs["BSDF"], mix.inputs[1])
    nt.links.new(transp.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    return mat


def _make_emissive(name: str, color: Tuple[float, float, float, float], strength: float) -> bpy.types.Material:
    mat, nt, bsdf, _ = _new_material(name)
    _set_input(bsdf, ("Base Color",), color)
    _set_input(bsdf, ("Emission Color", "Emission"), color)
    _set_input(bsdf, ("Emission Strength",), strength)
    _set_input(bsdf, ("Roughness",), 0.25)
    return mat


def create_material_library() -> Dict[str, bpy.types.Material]:
    """Build the full Modern Tropical Resort material palette."""
    mats: Dict[str, bpy.types.Material] = {}

    # 1. Warm tropical white architectural stucco
    m, nt, bsdf, _ = _new_material("WhiteStucco")
    _set_input(bsdf, ("Roughness",), 0.72)
    _add_noise_bump(
        nt, bsdf, scale=6.0, detail=5.0, strength=0.045,
        color_a=(0.82, 0.80, 0.76, 1.0), color_b=(0.91, 0.89, 0.85, 1.0),
    )
    mats["white_stucco"] = m

    # 2. Architectural smooth grey concrete
    m, nt, bsdf, _ = _new_material("WarmConcrete")
    _set_input(bsdf, ("Roughness",), 0.65)
    _add_noise_bump(
        nt, bsdf, scale=3.2, detail=6.0, strength=0.08,
        color_a=(0.42, 0.41, 0.39, 1.0), color_b=(0.54, 0.52, 0.50, 1.0),
    )
    mats["warm_concrete"] = m

    # 3. CHB (Concrete Hollow Block) perimeter wall
    mats["chb_wall"] = _make_brick_material(
        "CHBWall",
        col1=(0.46, 0.46, 0.45, 1.0),
        col2=(0.39, 0.39, 0.38, 1.0),
        mortar=(0.30, 0.30, 0.29, 1.0),
        scale=1.6,
        brick_w=0.65,
        row_h=0.32,
        roughness=0.85,
        bump_strength=0.14,
    )

    # 4. WPC Wood Slats & Tropical Teak Timber
    m, nt, bsdf, _ = _new_material("WPCWoodSlats")
    _set_input(bsdf, ("Roughness",), 0.48)
    _add_noise_bump(
        nt, bsdf, scale=4.5, detail=6.0, strength=0.08, stretch=(0.6, 8.0, 0.6),
        color_a=(0.24, 0.13, 0.06, 1.0), color_b=(0.42, 0.24, 0.11, 1.0),
    )
    mats["wpc_wood"] = m

    # 5. Dark Walnut (interior cabinetry, bed frames)
    m, nt, bsdf, _ = _new_material("DarkWalnut")
    _set_input(bsdf, ("Roughness",), 0.36)
    _add_noise_bump(
        nt, bsdf, scale=5.0, detail=5.0, strength=0.05, stretch=(0.8, 7.0, 0.8),
        color_a=(0.11, 0.06, 0.03, 1.0), color_b=(0.20, 0.11, 0.055, 1.0),
    )
    mats["dark_walnut"] = m

    # 6. Interior Warm Oak Flooring
    mats["wood_floor"] = _make_brick_material(
        "InteriorWoodFloor",
        col1=(0.40, 0.26, 0.14, 1.0),
        col2=(0.34, 0.21, 0.11, 1.0),
        mortar=(0.16, 0.10, 0.05, 1.0),
        scale=1.4,
        brick_w=1.4,
        row_h=0.18,
        roughness=0.35,
        bump_strength=0.04,
    )

    # 7. Fluted Metal Cladding (dark charcoal / anthracite architectural metal)
    m, nt, bsdf, _ = _new_material("FlutedMetalCladding")
    _set_input(bsdf, ("Base Color",), (0.085, 0.095, 0.105, 1.0))
    _set_input(bsdf, ("Metallic",), 0.82)
    _set_input(bsdf, ("Roughness",), 0.34)
    mats["fluted_metal"] = m

    # 8. Matte Black Aluminum (window frames, steel posts, fixtures)
    m, nt, bsdf, _ = _new_material("MatteBlackMetal")
    _set_input(bsdf, ("Base Color",), (0.045, 0.048, 0.052, 1.0))
    _set_input(bsdf, ("Metallic",), 0.75)
    _set_input(bsdf, ("Roughness",), 0.40)
    mats["matte_black"] = m

    # 9. Architectural Clear Glass & Mirror
    mats["clear_glass"] = _make_arch_glass("ArchitecturalGlass")
    m, nt, bsdf, _ = _new_material("Mirror")
    _set_input(bsdf, ("Base Color",), (0.95, 0.96, 0.96, 1.0))
    _set_input(bsdf, ("Metallic",), 0.98)
    _set_input(bsdf, ("Roughness",), 0.02)
    mats["mirror"] = m

    # 10. Pool Water & Turquoise Pool Mosaic Tile
    mats["pool_water"] = _make_pool_water("TropicalPoolWater")
    mats["pool_tile"] = _make_brick_material(
        "PoolMosaicTile",
        col1=(0.06, 0.42, 0.56, 1.0),
        col2=(0.08, 0.52, 0.64, 1.0),
        mortar=(0.75, 0.88, 0.92, 1.0),
        scale=6.0,
        brick_w=0.25,
        row_h=0.25,
        roughness=0.18,
        bump_strength=0.03,
    )

    # 11. Paver Stone (E-Bike Transport Lane & patios)
    mats["paver_stone"] = _make_brick_material(
        "ResortPaverStone",
        col1=(0.64, 0.60, 0.54, 1.0),
        col2=(0.56, 0.53, 0.48, 1.0),
        mortar=(0.35, 0.33, 0.30, 1.0),
        scale=1.5,
        brick_w=0.65,
        row_h=0.45,
        roughness=0.78,
        bump_strength=0.08,
    )

    # 12. Parking Lot Asphalt / Compacted Dark Concrete + Paint Lines
    m, nt, bsdf, _ = _new_material("ParkingAsphalt")
    _set_input(bsdf, ("Roughness",), 0.86)
    _add_noise_bump(
        nt, bsdf, scale=14.0, detail=8.0, strength=0.12,
        color_a=(0.12, 0.12, 0.13, 1.0), color_b=(0.19, 0.19, 0.20, 1.0),
    )
    mats["asphalt"] = m

    m, nt, bsdf, _ = _new_material("RoadLinePaint")
    _set_input(bsdf, ("Base Color",), (0.90, 0.88, 0.78, 1.0))
    _set_input(bsdf, ("Roughness",), 0.60)
    mats["road_paint"] = m

    # 13. Right of Way Road (warm light grey concrete road)
    m, nt, bsdf, _ = _new_material("RightOfWayConcrete")
    _set_input(bsdf, ("Roughness",), 0.82)
    _add_noise_bump(
        nt, bsdf, scale=5.0, detail=6.0, strength=0.07,
        color_a=(0.48, 0.47, 0.44, 1.0), color_b=(0.58, 0.56, 0.53, 1.0),
    )
    mats["row_road"] = m

    # 14. Tropical Grass & Landscaping
    m, nt, bsdf, _ = _new_material("TropicalGrass")
    _set_input(bsdf, ("Roughness",), 0.88)
    _add_noise_bump(
        nt, bsdf, scale=2.2, detail=8.0, strength=0.15,
        color_a=(0.11, 0.24, 0.06, 1.0), color_b=(0.20, 0.36, 0.09, 1.0),
    )
    mats["grass"] = m

    m, nt, bsdf, _ = _new_material("PalmTrunk")
    _set_input(bsdf, ("Roughness",), 0.88)
    _add_noise_bump(
        nt, bsdf, scale=6.0, detail=6.0, strength=0.18, stretch=(1.0, 1.0, 4.0),
        color_a=(0.18, 0.13, 0.09, 1.0), color_b=(0.30, 0.23, 0.16, 1.0),
    )
    mats["palm_trunk"] = m

    m, nt, bsdf, _ = _new_material("PalmFrond")
    _set_input(bsdf, ("Roughness",), 0.52)
    _add_noise_bump(
        nt, bsdf, scale=4.0, detail=4.0, strength=0.06,
        color_a=(0.08, 0.24, 0.05, 1.0), color_b=(0.18, 0.38, 0.08, 1.0),
    )
    mats["palm_frond"] = m

    m, nt, bsdf, _ = _new_material("FoliageDark")
    _set_input(bsdf, ("Roughness",), 0.62)
    _add_noise_bump(
        nt, bsdf, scale=3.5, detail=5.0, strength=0.14,
        color_a=(0.05, 0.16, 0.04, 1.0), color_b=(0.12, 0.28, 0.06, 1.0),
    )
    mats["foliage_dark"] = m

    m, nt, bsdf, _ = _new_material("FoliageLight")
    _set_input(bsdf, ("Roughness",), 0.65)
    _add_noise_bump(
        nt, bsdf, scale=5.0, detail=5.0, strength=0.12,
        color_a=(0.12, 0.29, 0.07, 1.0), color_b=(0.24, 0.42, 0.10, 1.0),
    )
    mats["foliage_light"] = m

    # 15. Interior Fabrics & Bathroom Tile
    m, nt, bsdf, _ = _new_material("LinenWhite")
    _set_input(bsdf, ("Base Color",), (0.92, 0.90, 0.87, 1.0))
    _set_input(bsdf, ("Roughness",), 0.85)
    mats["linen_white"] = m

    m, nt, bsdf, _ = _new_material("FabricSand")
    _set_input(bsdf, ("Base Color",), (0.72, 0.66, 0.57, 1.0))
    _set_input(bsdf, ("Roughness",), 0.86)
    mats["fabric_sand"] = m

    m, nt, bsdf, _ = _new_material("FabricTropicalAccent")
    _set_input(bsdf, ("Base Color",), (0.20, 0.36, 0.32, 1.0))
    _set_input(bsdf, ("Roughness",), 0.82)
    mats["fabric_accent"] = m

    mats["bath_tile"] = _make_brick_material(
        "BathroomTile",
        col1=(0.76, 0.74, 0.70, 1.0),
        col2=(0.72, 0.70, 0.66, 1.0),
        mortar=(0.55, 0.53, 0.50, 1.0),
        scale=2.4,
        brick_w=0.60,
        row_h=0.35,
        roughness=0.28,
        bump_strength=0.03,
    )

    # 16. Warm Architectural Lighting Emissives
    mats["warm_emissive"] = _make_emissive("WarmEmissive", (1.0, 0.78, 0.48, 1.0), 8.0)
    mats["string_light"] = _make_emissive("CafeStringLight", (1.0, 0.76, 0.42, 1.0), 14.0)

    return mats


def setup_world_lighting(scene: bpy.types.Scene, preset: str = "golden_hour") -> None:
    """Configure physically based Nishita sky tailored for tropical Zambales sun."""
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("ZambalesWorld")
        scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputWorld")
    out.location = (400, 0)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.location = (180, 0)
    sky = nt.nodes.new("ShaderNodeTexSky")
    sky.location = (-120, 0)

    if hasattr(sky, "sky_type"):
        sky.sky_type = "NISHITA"
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = True
    if hasattr(sky, "sun_size"):
        sky.sun_size = math.radians(0.65)
    if hasattr(sky, "air_density"):
        sky.air_density = 1.2
    if hasattr(sky, "dust_density"):
        sky.dust_density = 1.4
    if hasattr(sky, "ozone_density"):
        sky.ozone_density = 1.1

    if preset == "midday":
        elev_deg, rot_deg, bg_strength = 56.0, 38.0, 0.85
    elif preset == "twilight":
        elev_deg, rot_deg, bg_strength = 4.5, 62.0, 0.55
    else:  # golden_hour (default)
        elev_deg, rot_deg, bg_strength = 18.0, 52.0, 0.80

    if hasattr(sky, "sun_elevation"):
        sky.sun_elevation = math.radians(elev_deg)
    if hasattr(sky, "sun_rotation"):
        sky.sun_rotation = math.radians(rot_deg)
    if hasattr(sky, "sun_intensity"):
        sky.sun_intensity = 1.0

    bg.inputs["Strength"].default_value = bg_strength
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
