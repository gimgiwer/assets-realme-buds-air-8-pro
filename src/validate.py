# SPDX-License-Identifier: CC-BY-4.0
"""Decode all frames and test the required seek positions and loop boundaries."""

import json
import subprocess as sp
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def video(path, bg):
    probe = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,profile,level,width,height,pix_fmt,avg_frame_rate,duration,bit_rate:frame=key_frame,best_effort_timestamp_time",
                "-of",
                "json",
                str(path),
            ]
        )
    )
    (stream,) = probe["streams"]
    assert [
        stream[k]
        for k in (
            "codec_name",
            "profile",
            "level",
            "width",
            "height",
            "pix_fmt",
            "avg_frame_rate",
        )
    ] == ["h264", "Main", 41, 960, 1040, "yuv420p", "60/1"]
    keys = [i for i, f in enumerate(probe["frames"]) if f["key_frame"]]
    assert set(keys) >= {0, 121, 576, 780, 954}
    assert len(probe["frames"]) == 1435
    assert all(
        abs(float(f["best_effort_timestamp_time"]) - i / 60) < 0.00001
        for i, f in enumerate(probe["frames"])
    )
    blob = path.read_bytes()
    assert 0 < blob.find(b"moov") < blob.find(b"mdat")
    saved = {}
    low, high = 255, 0
    with sp.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-pix_fmt",
            "rgb24",
            "-f",
            "rawvideo",
            "-",
        ],
        stdout=sp.PIPE,
    ) as proc:
        for i in range(1435):
            rgb = np.frombuffer(proc.stdout.read(960 * 1040 * 3), np.uint8).reshape(
                (1040, 960, 3)
            )
            assert np.all(rgb[::1039, ::959] == bg), (path, i)
            low = min(low, int(rgb[640:].min()))
            high = max(high, int(rgb[640:].max()))
            if i in (121, 559, 954, 1428):
                saved[i] = rgb.astype(np.int16)
        assert not proc.stdout.read() and proc.wait() == 0
    assert low >= bg - 3 and high <= bg + 3, (low, high)
    loops = []
    for a, b in [(121, 559), (954, 1428)]:
        obj = np.abs(saved[a] - bg).max(axis=2) > 8
        delta = np.abs(saved[a] - saved[b])[obj].mean()
        assert obj.any() and delta < 5
        loops.append(round(float(delta), 3))
    return dict(
        stream,
        frames=1435,
        keyframes=keys,
        corners=bg,
        lower_range=[low, high],
        loop_mae=loops,
    )


def capsule(path):
    duration = 0
    with Image.open(path) as im:
        assert (
            im.format == "WEBP"
            and im.size == (148, 148)
            and im.n_frames == 180
            and im.info["loop"] == 0
        )
        for i in range(im.n_frames):
            im.seek(i)
            im.load()
            assert im.mode == "RGBA"
            a = np.asarray(im)[:, :, 3]
            assert (
                a.max() == 255
                and a[0].max() == a[-1].max() == a[:, 0].max() == a[:, -1].max() == 0
            )
            assert im.info["duration"] in (16, 17)
            duration += im.info["duration"]
    assert duration == 3000 and path.stat().st_size <= 700 * 1024
    return {
        "frames": 180,
        "loop": 0,
        "duration_ms": duration,
        "bytes": path.stat().st_size,
    }


def transparent_video(path):
    stream = json.loads(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )["streams"][0]
    assert (
        stream["codec_name"],
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
    ) == ("vp9", 960, 1040, "60/1")
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-c:v",
        "libvpx-vp9",
        "-i",
        str(path),
        "-vf",
        "alphaextract",
        "-fps_mode",
        "passthrough",
        "-f",
        "rawvideo",
        "-",
    ]
    with sp.Popen(cmd, stdout=sp.PIPE) as proc:
        for i in range(1435):
            alpha = np.frombuffer(proc.stdout.read(960 * 1040), np.uint8).reshape(
                (1040, 960)
            )
            assert alpha[650:].max() <= 4 and alpha[:, [0, -1]].max() <= 4, (path, i)
            if i > 40 and i not in range(780, 802):
                assert alpha.max() > 235, (path, i)
        assert not proc.stdout.read() and proc.wait() == 0
    return {
        "codec": "VP9",
        "width": 960,
        "height": 1040,
        "frames": 1435,
        "fps": 60,
        "alpha": True,
    }


if __name__ == "__main__":
    base = Path(sys.argv[1])
    results = {}
    for finish in ["master-black", "master-white"]:
        folder = base / finish
        results[finish] = {
            "capsule": capsule(folder / "capsule.webp"),
            "connection": transparent_video(folder / "connection.webm"),
        }
        if (folder / "boot-normal.mp4").exists():
            results[finish]["normal"] = video(folder / "boot-normal.mp4", 250)
            results[finish]["night"] = video(folder / "boot-night.mp4", 64)
    print(json.dumps(results, indent=2))
