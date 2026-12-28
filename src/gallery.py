# SPDX-License-Identifier: CC-BY-4.0
"""Render transparent views and contact sheets for the two finishes."""

from pathlib import Path

from PIL import Image

from render import FINISHES, frames


def gallery(out):
    out.mkdir(exist_ok=True, parents=True)
    for pose, f in [("front", 954), ("back", 1191), ("angle", 1014)]:
        ((_, pair),) = frames(1200, 1040, f, f, 3)
        for im, name in zip(pair, FINISHES, strict=True):
            im.crop((0, 0, 1200, 640)).save(out / f"{name}-{pose}.png")

    cases = Image.new("RGBA", (1000, 500))
    buds = Image.new("RGBA", (1800, 830))
    ((_, pair),) = frames(960, 1040, 858, 858, 4)
    for i, (im, name) in enumerate(zip(pair, FINISHES, strict=True)):
        obj = im.crop(im.getbbox())
        obj.save(out / f"{name}-case.png")
        cases.paste(obj, (500 * i + (500 - obj.width) // 2, (500 - obj.height) // 2))
        for row, pose in enumerate(("front", "back")):
            im = Image.open(out / f"{name}-{pose}.png")
            im = im.crop(im.getbbox())
            im.thumbnail((810, 368), Image.Resampling.LANCZOS)
            buds.paste(
                im,
                (900 * i + (900 - im.width) // 2, row * 415 + (415 - im.height) // 2),
            )
    cases.save(out / "finishes.png")
    buds.save(out / "earbuds.png")


if __name__ == "__main__":
    gallery(Path("../previews"))
