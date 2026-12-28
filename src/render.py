# SPDX-License-Identifier: CC-BY-4.0
"""Render two finishes in a single traversal of the scene."""

import argparse
import subprocess as sp
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

FINISHES = ("master-black", "master-white")


def frames(w, h, start, end, aa):
    cmd = ["./current", str(w), str(start), str(end), "1", str(aa)]
    with sp.Popen(cmd, stdout=sp.PIPE) as process:
        for i in range(start, end + 1):
            raw = process.stdout.read(w * h * 8)
            data = np.frombuffer(raw, np.uint8).reshape(h, w, 2, 4)
            yield i, [Image.fromarray(data[:, :, k, :]) for k in range(2)]
        if process.wait():
            raise RuntimeError("Render failed")


def capsule(dest):
    with TemporaryDirectory() as tmp:
        args = [
            ["img2webp", "-loop", "0", "-lossy", "-q", "92", "-m", "6"]
            for _ in FINISHES
        ]
        for i, images in frames(148, 148, 0, 179, 4):
            for prefix, arg, im in zip(FINISHES, args, images, strict=True):
                name = f"{tmp}/{prefix}-{i}.png"
                im.save(name)
                arg.extend(["-d", str(16 if i % 3 == 1 else 17), name])
        for arg, prefix in zip(args, FINISHES, strict=True):
            sp.run(arg + ["-o", str(dest / prefix / "capsule.webp")], check=True)


def video(dest):
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-n",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "960x1040",
        "-r",
        "60",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-threads",
        "3",
        "-pix_fmt",
        "yuv420p",
        "-profile:v",
        "main",
        "-level:v",
        "4.1",
        "-g",
        "600",
        "-sc_threshold",
        "0",
        "-crf",
        "14",
        "-movflags",
        "+faststart",
        "-force_key_frames",
    ]
    enc = []
    try:
        for k, name in enumerate(FINISHES):
            for theme, bg in [("normal", 250), ("night", 64)]:
                path = dest / name / f"boot-{theme}.mp4"
                proc = sp.Popen(
                    cmd
                    + [
                        "expr:eq(n,0)+eq(n,121)+eq(n,576)+eq(n,780)+eq(n,954)",
                        str(path),
                    ],
                    stdin=sp.PIPE,
                )
                enc.append((k, proc, Image.new("RGB", (960, 1040), (bg,) * 3)))
            alpha = sp.Popen(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-n",
                    "-f",
                    "rawvideo",
                    "-pix_fmt",
                    "rgba",
                    "-s",
                    "960x1040",
                    "-r",
                    "60",
                    "-i",
                    "-",
                    "-an",
                    "-c:v",
                    "libvpx-vp9",
                    "-pix_fmt",
                    "yuva420p",
                    "-auto-alt-ref",
                    "0",
                    "-threads",
                    "3",
                    "-row-mt",
                    "1",
                    "-cpu-used",
                    "5",
                    "-crf",
                    "15",
                    "-b:v",
                    "0",
                    "-g",
                    "120",
                    str(dest / name / "connection.webm"),
                ],
                stdin=sp.PIPE,
            )
            enc.append((k, alpha, None))
        for i, images in frames(960, 1040, 0, 1434, 2):
            box = images[0].getbbox()
            if not box or box[3] > 640 or box[0] == 0 or box[1] == 0 or box[2] == 960:
                raise ValueError((i, box))
            for k, proc, bg in enc:
                if bg is None:
                    proc.stdin.write(images[k].tobytes())
                    continue
                obj = images[k].crop(box)
                rgb = bg.copy()
                rgb.paste(obj, box, obj.getchannel("A"))
                proc.stdin.write(rgb.tobytes())
            if i % 120 == 0:
                print(i, box, flush=True)
    finally:
        for _, proc, _ in enc:
            proc.stdin.close()
        codes = [proc.wait() for _, proc, _ in enc]
        if any(codes):
            raise RuntimeError(codes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--capsule-only", action="store_true")
    args = parser.parse_args()
    for name in FINISHES:
        (args.output / name).mkdir(exist_ok=True, parents=True)
    capsule(args.output)
    if not args.capsule_only:
        video(args.output)
