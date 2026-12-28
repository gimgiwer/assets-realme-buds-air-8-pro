# SPDX-License-Identifier: CC-BY-4.0
"""Rasterize the vector markings into the renderer's grayscale atlas."""

import io
import subprocess
from pathlib import Path

from PIL import Image

source = Path(__file__).with_name("labels.svg")
png = subprocess.check_output(["rsvg-convert", str(source)])
atlas = Image.open(io.BytesIO(png)).getchannel("A")
if atlas.size != (1024, 512):
    raise ValueError("Expected a 1024 × 512 atlas")
Path("labels.bin").write_bytes(atlas.tobytes())
