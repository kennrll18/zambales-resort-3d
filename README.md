# Zambales Modern Tropical Resort — Blender Architectural Pipeline

Parametric Blender (`bpy`) + Google Colab GPU Cycles pipeline built directly from your Zambales site development blueprint.

## What's Modeled (Matching Your Blueprint)
- **Perimeter & Access:** `CHB` perimeter walls + `WPC Fence` topping, `Right of Way` access road (`5.0 m`), `Fluted Metal Cladding` architectural frontage, entry gate arch, `Toilet/Bath`, and `2× Septic Tanks` aligned with the vertical sewer corridors.
- **Left Zone:** `Parking Lot` (`20 m` wide) + `For Future Development` (`25 m` wide, `45 m` total span).
- **Bottom-Left Utilities:** `Laundry Area`, `His & Hers Toilet/Bath`, and `Water Filtration` (with external vertical filtration tanks).
- **Center Corridor:** `E-Bike Transport Lane` (`5.8 m` wide) with stone pavers, bollards, tropical palms, and stylized resort e-bikes.
- **Upper Row (`1 m` rear setback):** 2× `Single Room w/ Pool` (Type A) + 2× `Single Room w/ Pool B` (mirrored pool deck + timber pergola), each with full bedroom & en-suite bath interiors.
- **Lower Row (`1 m` rear setback):** 2× `Family 2 Rooms` (open living/dining/kitchenette + 2 bedrooms + shared bath + veranda) + 2× `A-House` (iconic fluted-metal A-frame villas with full-height glass gable, double-height lounge, and mezzanine loft bedroom).
- **Bottom-Right:** Twin `CR / CR` block + angled `Forest Cafe` open-air timber pergola pavilion with espresso bar, warm string lights, and surrounding forest canopy.

## 9 Curated Camera Renders
| File | View |
| :--- | :--- |
| `01_aerial_masterplan.png` | High 3/4 bird's-eye overview of the full compound |
| `02_topdown_siteplan.png` | Orthographic top-down architectural site plan (matches your sketch orientation) |
| `03_ebike_lane_eyelevel.png` | Eye-level perspective looking down the 5.8 m E-Bike Transport Lane |
| `04_forest_cafe_exterior.png` | Forest Cafe & A-House tropical corner |
| `05_single_pool_exterior.png` | Hero exterior of Single Room w/ Pool & plunge pool courtyard |
| `06_single_pool_interior.png` | Interior looking past king bed through sliding glass doors onto the private pool |
| `07_family_2rooms_interior.png` | Interior of Family 2 Rooms open living, dining, and kitchenette |
| `08_ahouse_exterior.png` | Hero exterior of the A-House villas |
| `09_ahouse_interior.png` | Double-height A-House interior showing timber trusses & loft bedroom |

## Quick Start in Google Colab (Recommended)
1. Upload **`zambales_blender_colab.ipynb`** to [Google Colab](https://colab.research.google.com/) (it is 100% self-contained—all 5 Python modules are bundled inside!).
2. In Colab, select **Runtime → Change runtime type → T4 GPU** (or L4/A100).
3. In **Step 3**, tweak any blueprint dimension, lighting mood (`golden_hour`, `midday`, `twilight`), resolution, or sample count.
4. Click **Runtime → Run all**.
5. View all 9 rendered images inline in **Step 5**, and download `zambales_resort_renders.zip` (which also includes `zambales_resort.blend` and `zambales_resort.glb`).

## Updating Dimensions Locally
Edit [`config.py`](./config.py) (or any unit layout in [`units.py`](./units.py)), then regenerate the single-file Colab notebook:
```bash
python make_colab_notebook.py
```
Or run directly if you install Blender locally:
```bash
blender --background --python build_scene.py -- --res 1920x1080 --samples 128 --lighting golden_hour --export-blend --export-glb
```
