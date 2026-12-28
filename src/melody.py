# SPDX-License-Identifier: CC-BY-4.0
"""Build a new local Melody tree from the owner's original control artwork."""

import argparse
import json
from pathlib import Path
from shutil import copyfile

from PIL import Image


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def package(stock, dest, finish):
    code = "1" if finish == "master-white" else "2"
    media = Path(__file__).resolve().parents[1] / "build" / "media" / finish
    images = stock / "res/image"
    names = ("connected_buds", "connected_box", "disconnected", "disconnected_to_pair")
    cfg = json.loads((stock / "config.json").read_text())
    for name in names:
        with Image.open(images / f"{name}.png") as im:
            if im.size != (390, 390):
                raise ValueError(name)
            im.verify()
    control = dest / f"control_066C12_{code}"
    targets = [dest / f"popup_066C12_{code}_{theme}" for theme in ("normal", "night")]
    for path in [control, *targets]:
        if path.exists():
            raise FileExistsError(path)
    (control / "res/image").mkdir(parents=True)
    for img in images.glob("*.png"):
        copyfile(img, control / "res/image" / img.name)
    (control / "res/video").mkdir()
    copyfile(media / "capsule.webp", control / "res/video/capsule.webp")
    cfg["capsuleVideoRes"] = {"path": "res/video/capsule.webp"}
    write(control / "config.json", cfg)
    states = cfg["discoveryStates"]
    states["initState"] = {"startTime": 0, "endTime": 1700}
    for key, hold in [("readyState", 1600), ("connectingState", 2040)]:
        states[key].update(
            startTime=2020, endTime=9320, loopTime=2020, continueTime=hold
        )
    states["pairingState"].update(startTime=9600, endTime=12200)
    states["errorState"].update(startTime=2020, endTime=2020)
    states["connectedState"].update(startTime=13000, endTime=23800, loopTime=15900)
    popup = {
        "discoveryStates": states,
        "videoLandOffsetY": 20,
        "videoRes": {
            "path": "res/video{NIGHT}/boot.mp4",
            "backgroundColor": "#fafafa",
            "nightBackgroundColor": "#404040",
        },
    }
    for target, theme, suffix in zip(
        targets, ("normal", "night"), ("", "-night"), strict=True
    ):
        folder = target / "res" / ("video" + suffix)
        folder.mkdir(parents=True)
        copyfile(media / f"boot-{theme}.mp4", folder / "boot.mp4")
        (target / "res/image").mkdir()
        for name in names:
            copyfile(images / f"{name}.png", target / "res/image" / f"{name}.png")
        write(target / "config.json", popup)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("finish", choices=["master-black", "master-white"])
    parser.add_argument("stock", type=Path, help="Matching original control directory")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.stock, args.output, args.finish)
