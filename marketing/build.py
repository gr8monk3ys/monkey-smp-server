"""Renders the Monkey SMP logo PNGs and the server icon from marketing/logo/*.svg.

    python marketing/logo.py     # only after changing the pixel grids
    python marketing/build.py    # needs Inkscape on PATH and Pillow
"""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def svg_png(name, cell):
    """The logo SVG rasterised at `cell` pixels per pixel-art cell (crisp: every edge on a whole pixel)."""
    src = HERE / "logo" / f"{name}.svg"
    cells_w = int(src.read_text(encoding="utf-8").split('viewBox="0 0 ')[1].split()[0])
    with tempfile.TemporaryDirectory() as made:
        dst = Path(made) / f"{name}.png"
        subprocess.run(
            ["inkscape", str(src), "--export-type=png", f"--export-filename={dst}", f"--export-width={cells_w * cell}"],
            check=True,
            capture_output=True,
        )
        return Image.open(dst).convert("RGBA")


def main():
    dst = HERE / "logo" / "png"
    dst.mkdir(exist_ok=True)
    for size in (512, 256, 128, 64):
        svg_png("mark", size // 16).save(dst / f"mark-{size}.png", optimize=True)
    for name, cell in (("logo", 8), ("logo", 16), ("logo-stacked", 16)):
        im = svg_png(name, cell)
        im.save(dst / f"{name}-{im.width}w.png", optimize=True)
    # Minecraft wants exactly 64 x 64, PNG, no transparency needed.
    svg_png("mark", 4).save(HERE / "server-icon.png", optimize=True)


if __name__ == "__main__":
    main()
