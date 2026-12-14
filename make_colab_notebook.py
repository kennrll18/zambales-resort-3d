"""
Generate a self-contained Google Colab notebook (`zambales_blender_colab.ipynb`)
that bundles the latest local Blender Python modules (`config.py`, `geometry_utils.py`,
`materials.py`, `units.py`, `build_scene.py`) so the user can upload ONE notebook
to Google Colab and render immediately on a Colab GPU.

Re-run `python make_colab_notebook.py` whenever you edit the local `.py` files.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODULE_FILES = [
    "config.py",
    "geometry_utils.py",
    "materials.py",
    "units.py",
    "build_scene.py",
]


def _md_cell(source: str) -> dict:
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.strip("\n").splitlines()],
    }


def _code_cell(source: str, cell_view: str = "") -> dict:
    meta = {}
    if cell_view:
        meta["cellView"] = cell_view
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": meta,
        "outputs": [],
        "source": [line + "\n" for line in source.strip("\n").splitlines()],
    }


def build_notebook() -> dict:
    cells = []

    cells.append(
        _md_cell(
            """
# Zambales Modern Tropical Resort — Headless Blender Cycles GPU Renderer

This notebook builds a full 3D architectural model from your **Zambales Site Development Plan** and renders **9 Cycles exterior & interior views** (plus `.blend` and `.glb` exports) on a Google Colab GPU.

### Before you click **Run All**:
1. Go to **Runtime → Change runtime type** and select **T4 GPU** (or **L4 / A100** if available).
2. Adjust dimensions, lighting mood, resolution, and Cycles samples in **Step 3** below.
3. Click **Runtime → Run all** — renders will appear inline at the bottom and can be downloaded as a `.zip` (or saved straight to Google Drive).
"""
        )
    )

    # Cell 1: Check GPU & Install Blender 4.2 LTS
    cells.append(
        _code_cell(
            """
#@title 1. Check GPU & Install Blender 4.2 LTS (Headless)
import os, subprocess, pathlib

print("=== GPU Check ===")
gpu_out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True)
if gpu_out.returncode == 0 and gpu_out.stdout.strip():
    print("GPU detected:", gpu_out.stdout.strip())
else:
    print("WARNING: No GPU detected! Switch Runtime -> Change runtime type -> T4 GPU for 10-20x faster Cycles renders.")

BLENDER_VERSION = "4.2.3"
BLENDER_DIR = pathlib.Path("/content/blender")
BLENDER_BIN = BLENDER_DIR / "blender"

if not BLENDER_BIN.exists():
    tar_name = f"blender-{BLENDER_VERSION}-linux-x64.tar.xz"
    url = f"https://download.blender.org/release/Blender4.2/{tar_name}"
    print(f"Downloading Blender {BLENDER_VERSION} LTS...")
    subprocess.run(["wget", "-q", "--show-progress", url, "-O", f"/content/{tar_name}"], check=True)
    BLENDER_DIR.mkdir(parents=True, exist_ok=True)
    print("Extracting Blender...")
    subprocess.run(["tar", "-xf", f"/content/{tar_name}", "-C", str(BLENDER_DIR), "--strip-components=1"], check=True)
    os.remove(f"/content/{tar_name}")

# Install minimal runtime libs needed by headless Blender on Colab Linux
subprocess.run(["apt-get", "-qq", "update"], check=False)
subprocess.run(["apt-get", "-qq", "install", "-y", "libxi6", "libxxf86vm1", "libxfixes3", "libxrender1", "libgl1", "libxkbcommon0", "libsm6"], check=False)

ver = subprocess.run([str(BLENDER_BIN), "--version"], capture_output=True, text=True, check=True)
print(ver.stdout.splitlines()[0], "is ready!")
"""
        )
    )

    # Cell 2: Write bundled project modules into /content/zambales
    writer_lines = [
        "#@title 2. Unpack Project Scripts (or load from Google Drive)",
        "USE_GOOGLE_DRIVE_OUTPUT = False #@param {type:'boolean'}",
        "DRIVE_FOLDER = '/content/drive/MyDrive/zambales_renders' #@param {type:'string'}",
        "",
        "import pathlib, base64",
        "PROJECT_DIR = pathlib.Path('/content/zambales')",
        "PROJECT_DIR.mkdir(parents=True, exist_ok=True)",
        "",
        "if USE_GOOGLE_DRIVE_OUTPUT:",
        "    from google.colab import drive",
        "    drive.mount('/content/drive')",
        "    OUTPUT_DIR = pathlib.Path(DRIVE_FOLDER)",
        "else:",
        "    OUTPUT_DIR = pathlib.Path('/content/zambales_renders')",
        "OUTPUT_DIR.mkdir(parents=True, exist_ok=True)",
        "",
        "# Bundled Python modules from your workspace",
        "BUNDLED_FILES = {",
    ]

    import base64

    for fname in MODULE_FILES:
        raw = (ROOT / fname).read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        writer_lines.append(f"    {fname!r}: {b64!r},")

    writer_lines.extend(
        [
            "}",
            "for name, b64_data in BUNDLED_FILES.items():",
            "    (PROJECT_DIR / name).write_bytes(base64.b64decode(b64_data))",
            "print(f'Wrote {len(BUNDLED_FILES)} Blender modules to {PROJECT_DIR}')",
            "print(f'Renders will be saved to: {OUTPUT_DIR}')",
        ]
    )
    cells.append(_code_cell("\n".join(writer_lines)))

    # Cell 3: Interactive Parametric Blueprint & Render Settings
    cells.append(
        _code_cell(
            """
#@title 3. Blueprint Dimensions & Render Settings (Editable Parameters)
LIGHTING = "golden_hour" #@param ["golden_hour", "midday", "twilight"]
RESOLUTION = "1920x1080" #@param ["1280x720", "1920x1080", "2560x1440"]
CYCLES_SAMPLES = 96 #@param {type:"slider", min:32, max:256, step:16}
CAMERAS = "all" #@param ["all", "01_aerial_masterplan,02_topdown_siteplan,03_ebike_lane_eyelevel,04_forest_cafe_exterior", "05_single_pool_exterior,06_single_pool_interior,07_family_2rooms_interior,08_ahouse_exterior,09_ahouse_interior"]
EXPORT_BLEND = True #@param {type:"boolean"}
EXPORT_GLB = True #@param {type:"boolean"}

#@markdown ---
#@markdown ### Adjustable Blueprint Dimensions (meters)
PARKING_WIDTH_M = 20.0 #@param {type:"number"}
FUTURE_DEV_WIDTH_M = 25.0 #@param {type:"number"}
EBIKE_LANE_WIDTH_M = 5.8 #@param {type:"number"}
SINGLE_POOL_WIDTH_M = 8.5 #@param {type:"number"}
SINGLE_POOL_DEPTH_M = 10.0 #@param {type:"number"}
FAMILY_2ROOM_WIDTH_M = 9.5 #@param {type:"number"}
FAMILY_2ROOM_DEPTH_M = 10.5 #@param {type:"number"}
AHOUSE_WIDTH_M = 8.0 #@param {type:"number"}
AHOUSE_DEPTH_M = 9.5 #@param {type:"number"}
AHOUSE_RIDGE_HEIGHT_M = 6.4 #@param {type:"number"}

import json
overrides = {
    "parking_width": float(PARKING_WIDTH_M),
    "future_dev_width": float(FUTURE_DEV_WIDTH_M),
    "ebike_lane_width": float(EBIKE_LANE_WIDTH_M),
    "single_pool_size": [float(SINGLE_POOL_WIDTH_M), float(SINGLE_POOL_DEPTH_M), 3.3],
    "family_2room_size": [float(FAMILY_2ROOM_WIDTH_M), float(FAMILY_2ROOM_DEPTH_M), 3.5],
    "ahouse_size": [float(AHOUSE_WIDTH_M), float(AHOUSE_DEPTH_M), float(AHOUSE_RIDGE_HEIGHT_M)],
}
OVERRIDES_PATH = PROJECT_DIR / "overrides.json"
OVERRIDES_PATH.write_text(json.dumps(overrides, indent=2), encoding="utf-8")
print("Saved parameter overrides:", OVERRIDES_PATH)
"""
        )
    )

    # Cell 4: Run Headless Blender Cycles GPU Render
    cells.append(
        _code_cell(
            """
#@title 4. Build 3D Scene & Render with Blender Cycles (GPU)
import subprocess, time

cmd = [
    str(BLENDER_BIN),
    "--background",
    "--python", str(PROJECT_DIR / "build_scene.py"),
    "--",
    "--output", str(OUTPUT_DIR),
    "--res", RESOLUTION,
    "--samples", str(CYCLES_SAMPLES),
    "--lighting", LIGHTING,
    "--cameras", CAMERAS,
    "--overrides-json", str(OVERRIDES_PATH),
]
if EXPORT_BLEND:
    cmd.append("--export-blend")
if EXPORT_GLB:
    cmd.append("--export-glb")

print("Running:", " ".join(cmd))
t0 = time.time()
proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
for line in proc.stdout:
    if any(k in line for k in ("[INFO]", "[WARN]", "[DONE]", "Sample ", "Saved:", "Error", "Traceback")):
        print(line, end="")
proc.wait()
elapsed = time.time() - t0
if proc.returncode != 0:
    raise RuntimeError(f"Blender exited with code {proc.returncode}")
print(f"\\nFinished in {elapsed:.1f}s!")
"""
        )
    )

    # Cell 5: Display Render Gallery Inline & Download Zip
    cells.append(
        _code_cell(
            """
#@title 5. Preview All Rendered Views & Package Zip Download
import shutil
from IPython.display import display, Image, HTML

pngs = sorted(OUTPUT_DIR.glob("*.png"))
print(f"Found {len(pngs)} rendered image(s) in {OUTPUT_DIR}:")
for img_path in pngs:
    display(HTML(f"<h3>{img_path.stem}</h3>"))
    display(Image(filename=str(img_path), width=960))

zip_path = shutil.make_archive("/content/zambales_resort_renders", "zip", str(OUTPUT_DIR))
print(f"Packaged all renders + exports into: {zip_path}")

# Uncomment the next two lines to auto-trigger browser download in Colab:
# from google.colab import files
# files.download(zip_path)
"""
        )
    )

    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.10.0"},
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "T4"},
        },
        "cells": cells,
    }


def main() -> None:
    nb = build_notebook()
    out_path = ROOT / "zambales_blender_colab.ipynb"
    out_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"Generated self-contained Colab notebook: {out_path} ({out_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
