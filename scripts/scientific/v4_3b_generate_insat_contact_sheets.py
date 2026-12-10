"""Phase V4.3B — Generate Multi-Channel INSAT Satellite Contact Sheet.

Extracts representative 201x201 coregistered crops for 5 canonical North Indian Ocean cyclones:
1. Super Cyclone AMPHAN (19-May-2020 23:58 UTC) - Cat 5 / Super Cyclonic Storm
2. Extremely Severe Cyclone BIPARJOY (13-Jun-2023 02:58 UTC) - Cat 3 / ESCS
3. Extremely Severe Cyclone FANI (02-May-2019 23:58 UTC) - Cat 4 / ESCS
4. Severe Cyclonic Storm REMAL (26-May-2024 18:02 UTC) - Cat 1 / SCS
5. Severe Cyclonic Storm DANA (25-Oct-2024 23:30 UTC) - Cat 1 / SCS

Renders a 5-storm x 4-channel (TIR-1 10.8µm, WV 6.9µm, MIR 3.9µm, TIR-2 12.0µm)
publication-grade contact sheet with physical temperature colormapping.
Saves to reports/scientific/v4_3b/insat_multichannel_contact_sheet.png
"""

import os
import sys
from pathlib import Path
import numpy as np
import h5py
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
CROPS_DIR = ROOT / "data" / "processed" / "satellite" / "crops"
OUT_DIR = ROOT / "reports" / "scientific" / "v4_3b"
OUT_IMG = OUT_DIR / "insat_multichannel_contact_sheet.png"

STORMS = [
    {
        "name": "AMPHAN (2020)",
        "file": "AMPHAN_20200519_2358_MULTICHANNEL.h5",
        "intensity": "Super Cyclone (140 kt JTWC / 130 kt IMD)",
        "basin": "Bay of Bengal (BOB)",
    },
    {
        "name": "FANI (2019)",
        "file": "FANI_20190502_2358_MULTICHANNEL.h5",
        "intensity": "Extremely Severe CS (115 kt JTWC / 110 kt IMD)",
        "basin": "Bay of Bengal (BOB)",
    },
    {
        "name": "BIPARJOY (2023)",
        "file": "BIPARJOY_20230613_0258_MULTICHANNEL.h5",
        "intensity": "Very Severe CS (90 kt JTWC / 85 kt IMD)",
        "basin": "Arabian Sea (ARB)",
    },
    {
        "name": "REMAL (2024)",
        "file": "REMAL_20240526_1802_MULTICHANNEL.h5",
        "intensity": "Severe CS (60 kt JTWC / 55 kt IMD)",
        "basin": "Bay of Bengal (BOB)",
    },
    {
        "name": "DANA (2024)",
        "file": "DANA_20241025_2330_MULTICHANNEL.h5",
        "intensity": "Severe CS (60 kt JTWC / 60 kt IMD)",
        "basin": "Bay of Bengal (BOB)",
    },
]

CHANNELS = ["TIR-1", "WV", "MIR", "TIR-2"]
CHANNEL_TITLES = [
    "TIR-1 (10.8 µm Clean IR)",
    "WV (6.9 µm Water Vapour)",
    "MIR (3.9 µm Middle IR)",
    "TIR-2 (12.0 µm Split Window)",
]

# Physical bounds for display (Kelvin)
BOUNDS = {
    "TIR-1": (180.0, 305.0),
    "WV": (190.0, 260.0),
    "MIR": (180.0, 310.0),
    "TIR-2": (180.0, 305.0),
}


def kelvin_to_enhanced_ir(arr: np.ndarray, t_min: float, t_max: float) -> Image.Image:
    """Enhanced Dvorak-style thermal colormap for cyclone cloud tops."""
    # Invert so cold tops are bright/distinct
    norm = np.clip((arr - t_min) / (t_max - t_min), 0.0, 1.0)
    # Convert to 0..255 grayscale baseline
    gray = (norm * 255.0).astype(np.uint8)

    # Build RGB colormap highlighting deep convection (< 210 K, i.e. norm < (210-t_min)/(t_max-t_min))
    rgb = np.zeros((arr.shape[0], arr.shape[1], 3), dtype=np.uint8)
    
    t_cdd = t_min + 30.0  # Cold dense overcast threshold (~210 K)
    cdd_norm = (t_cdd - t_min) / (t_max - t_min)

    for i in range(arr.shape[0]):
        for j in range(arr.shape[1]):
            v = norm[i, j]
            if v < cdd_norm:
                # Extreme cold: red / cyan / white highlights
                sub = v / cdd_norm
                rgb[i, j, 0] = int(255 * (1 - sub * 0.5))
                rgb[i, j, 1] = int(100 * sub)
                rgb[i, j, 2] = int(200 * (1 - sub))
            else:
                # Standard IR gradient: dark warm, light cold
                val = int((1.0 - v) * 255)
                rgb[i, j, :] = val

    return Image.fromarray(rgb)


def generate_contact_sheet():
    print("Generating Multi-Channel INSAT Satellite Contact Sheet...")
    cell_w, cell_h = 240, 240
    margin_left = 320
    margin_top = 100
    margin_bottom = 60
    gap = 16

    num_storms = len(STORMS)
    num_ch = len(CHANNELS)

    total_w = margin_left + num_ch * (cell_w + gap) + 40
    total_h = margin_top + num_storms * (cell_h + gap) + margin_bottom

    canvas = Image.new("RGB", (total_w, total_h), color=(20, 24, 33))
    draw = ImageDraw.Draw(canvas)

    # Title Banner
    draw.text((40, 24), "VAYUMARG 4.0 — INSAT-3D/3DR MULTISPECTRAL SATELLITE CORE CROPS", fill=(240, 244, 250))
    draw.text((40, 52), "Calibrated Level-1B/1C Geostationary Earth Observations across 5 Canonical North Indian Ocean Cyclones (201x201 Vortex Crops)", fill=(140, 160, 190))

    # Channel Headers
    for c_idx, ch_title in enumerate(CHANNEL_TITLES):
        x = margin_left + c_idx * (cell_w + gap) + (cell_w // 2)
        y = margin_top - 36
        draw.text((x - 80, y), ch_title, fill=(200, 220, 255))

    # Iterate over storms
    for s_idx, s_meta in enumerate(STORMS):
        fpath = CROPS_DIR / s_meta["file"]
        y_pos = margin_top + s_idx * (cell_h + gap)

        # Storm Info Label on left
        draw.text((40, y_pos + 40), s_meta["name"], fill=(255, 215, 0))
        draw.text((40, y_pos + 70), s_meta["basin"], fill=(180, 200, 220))
        draw.text((40, y_pos + 95), s_meta["intensity"], fill=(150, 175, 205))
        draw.text((40, y_pos + 120), f"Source: {s_meta['file'][:25]}...", fill=(100, 120, 145))

        if not fpath.exists():
            draw.text((margin_left, y_pos + 100), f"File missing: {s_meta['file']}", fill=(255, 100, 100))
            continue

        with h5py.File(fpath, "r") as hf:
            coreg = hf["coregistered"]
            for c_idx, ch in enumerate(CHANNELS):
                x_pos = margin_left + c_idx * (cell_w + gap)
                if ch in coreg:
                    arr = coreg[ch][:]
                    t_min, t_max = BOUNDS[ch]
                    img = kelvin_to_enhanced_ir(arr, t_min, t_max)
                    img_resized = img.resize((cell_w, cell_h), Image.Resampling.BILINEAR)
                    canvas.paste(img_resized, (x_pos, y_pos))

                    # Border around cell
                    draw.rectangle([x_pos, y_pos, x_pos + cell_w, y_pos + cell_h], outline=(50, 60, 80), width=1)

                    # Dynamic range tag at bottom of cell
                    val_min = np.nanmin(arr)
                    val_max = np.nanmax(arr)
                    tag = f"min: {val_min:.1f} K | max: {val_max:.1f} K"
                    draw.rectangle([x_pos + 4, y_pos + cell_h - 22, x_pos + cell_w - 4, y_pos + cell_h - 4], fill=(10, 12, 18, 180))
                    draw.text((x_pos + 10, y_pos + cell_h - 20), tag, fill=(220, 220, 220))
                else:
                    draw.text((x_pos + 20, y_pos + 100), f"Band {ch} missing", fill=(200, 100, 100))

    # Footer
    footer_text = "Generated by Antigravity under V4.3B Scientific Calibration Protocol. Radiometric resolution: 10-bit LUT conversion to physical Kelvin."
    draw.text((40, total_h - 35), footer_text, fill=(120, 135, 160))

    canvas.save(OUT_IMG, "PNG")
    print(f"Contact sheet saved to {OUT_IMG} ({total_w}x{total_h} px)")


if __name__ == "__main__":
    generate_contact_sheet()
