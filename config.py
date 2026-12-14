"""
Parametric configuration for the Zambales Modern Tropical Resort Blender scene.
All dimensions are in METERS. Edit any value here to match updated survey or
architectural drawings, then re-run `build_scene.py`.

Coordinate system (matches the uploaded site blueprint):
  +X : Left -> Right (Parking Lot -> Future Dev -> Villa Compound -> Forest Cafe)
  +Y : Bottom -> Top (South boundary -> Lower Row -> E-Bike Lane -> Upper Row -> Right of Way)
  +Z : Ground level (0.0 m) upward
"""

from dataclasses import dataclass, field
from typing import Tuple


@dataclass
class SiteConfig:
    # --- Overall blueprint zones (X axis, meters) ---
    parking_width: float = 20.0            # Blueprint: "20 MTRS"
    future_dev_width: float = 25.0         # Blueprint: Parking (20m) + Future Dev (25m) = "45 MTRS"
    transition_buffer_x: float = 2.5       # Landscaped entry buffer before villas
    villa_alley_sewer: float = 2.0         # Corridor with vertical sewer pipe between paired units
    villa_alley_mid: float = 2.4           # Garden pathway between unit pairs
    cafe_zone_width: float = 13.0          # Bottom-right CR/CR + Forest Cafe zone

    # --- Overall blueprint zones (Y axis, meters) ---
    rear_setback: float = 1.0              # Blueprint: "1 MTR" setback behind upper & lower rows
    lower_row_depth: float = 10.5          # Depth reserved for Family 2 Rooms & A-House lots
    lane_garden_south: float = 2.8         # Tropical planting strip south of E-Bike lane
    ebike_lane_width: float = 5.8          # Blueprint: "5.8 MTRS" E-Bike Transport Lane
    lane_garden_north: float = 2.8         # Tropical planting strip north of E-Bike lane
    upper_row_depth: float = 10.0          # Depth reserved for Single Room w/ Pool lots
    right_of_way_width: float = 5.0        # Blueprint: "RIGHT OF WAY" road at top

    # --- Unit footprints (width X, depth Y, wall height Z) ---
    single_pool_size: Tuple[float, float, float] = (8.5, 10.0, 3.3)
    family_2room_size: Tuple[float, float, float] = (9.5, 10.5, 3.5)
    ahouse_size: Tuple[float, float, float] = (8.0, 9.5, 6.4)  # Z = ridge height

    # --- Private pool dimensions inside Single Room w/ Pool lots ---
    pool_size: Tuple[float, float, float] = (4.2, 3.0, 1.35)

    # --- Perimeter walls & fencing ---
    chb_wall_height: float = 2.2
    wpc_fence_top_height: float = 0.6      # WPC slat extension atop CHB wall
    fluted_fence_height: float = 2.4       # Blueprint: "FLUTED METAL CLADDING" frontage
    wall_thickness: float = 0.20

    # --- Utilities (bottom-left strip) ---
    laundry_size: Tuple[float, float, float] = (7.5, 3.6, 3.0)
    his_hers_bath_size: Tuple[float, float, float] = (7.5, 3.6, 3.0)
    water_filtration_size: Tuple[float, float, float] = (7.0, 3.6, 2.8)

    # --- Bottom-right Forest Cafe & CR/CR ---
    cr_block_size: Tuple[float, float, float] = (4.2, 2.6, 2.8)
    forest_cafe_size: Tuple[float, float, float] = (8.5, 6.5, 3.8)
    forest_cafe_angle_deg: float = -24.0   # Matches diagonal orientation on sketch

    # --- Render defaults ---
    render_res_x: int = 1920
    render_res_y: int = 1080
    cycles_samples: int = 128
    lighting_preset: str = "golden_hour"   # "golden_hour" | "midday" | "twilight"
    random_seed: int = 42

    # --- Derived layout coordinates ---
    @property
    def villa_x_start(self) -> float:
        return self.parking_width + self.future_dev_width + self.transition_buffer_x

    @property
    def lower_row_y0(self) -> float:
        return self.rear_setback

    @property
    def ebike_lane_y0(self) -> float:
        return self.lower_row_y0 + self.lower_row_depth + self.lane_garden_south

    @property
    def ebike_lane_y1(self) -> float:
        return self.ebike_lane_y0 + self.ebike_lane_width

    @property
    def upper_row_y0(self) -> float:
        return self.ebike_lane_y1 + self.lane_garden_north

    @property
    def upper_row_y1(self) -> float:
        return self.upper_row_y0 + self.upper_row_depth

    @property
    def inner_north_fence_y(self) -> float:
        return self.upper_row_y1 + self.rear_setback

    @property
    def site_depth_y(self) -> float:
        return self.inner_north_fence_y + self.right_of_way_width

    @property
    def upper_unit_x_positions(self) -> Tuple[float, float, float, float]:
        """X origins for [Single w/ Pool 1, Single w/ Pool 2, Single w/ Pool B1, Single w/ Pool B2]."""
        w = self.single_pool_size[0]
        # Align sewer alley between pair 1-2 with lower row pair 1-2
        fam_w = self.family_2room_size[0]
        x0 = self.villa_x_start + (fam_w - w)
        x1 = x0 + w + self.villa_alley_sewer
        # Second pair starts after Family 2 + mid alley
        pair2_start = self.villa_x_start + fam_w + self.villa_alley_sewer + fam_w + self.villa_alley_mid
        x2 = pair2_start
        x3 = x2 + w + self.villa_alley_sewer
        return (x0, x1, x2, x3)

    @property
    def lower_unit_x_positions(self) -> Tuple[float, float, float, float]:
        """X origins for [Family 2 Rooms 1, Family 2 Rooms 2, A-House 1, A-House 2]."""
        fw = self.family_2room_size[0]
        aw = self.ahouse_size[0]
        x0 = self.villa_x_start
        x1 = x0 + fw + self.villa_alley_sewer
        x2 = x1 + fw + self.villa_alley_mid
        x3 = x2 + aw + self.villa_alley_sewer
        return (x0, x1, x2, x3)

    @property
    def sewer_x_positions(self) -> Tuple[float, float]:
        """Center X coordinates of the two vertical sewer corridors."""
        lx = self.lower_unit_x_positions
        fw = self.family_2room_size[0]
        aw = self.ahouse_size[0]
        sewer1 = lx[0] + fw + self.villa_alley_sewer * 0.5
        sewer2 = lx[2] + aw + self.villa_alley_sewer * 0.5
        return (sewer1, sewer2)

    @property
    def site_width_x(self) -> float:
        ux = self.upper_unit_x_positions
        right_unit_end = ux[3] + self.single_pool_size[0]
        return right_unit_end + self.cafe_zone_width


DEFAULT_CONFIG = SiteConfig()
