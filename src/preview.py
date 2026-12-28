# SPDX-License-Identifier: CC-BY-4.0
"""Build standalone SMIL previews from the vector gallery."""

import xml.etree.ElementTree as ET
from math import cos, pi, sin, tau
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "previews"
SVG = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def group(node, transform=""):
    return ET.SubElement(node, "g", {"transform": transform} if transform else {})


def animate(node, field, keys, duration=9):
    transform = field in ("translate", "rotate", "scale")
    attr = "transform" if transform else field
    values = []
    for _, value in keys:
        nums = value if isinstance(value, tuple) else (value,)
        values.append(" ".join(f"{n:.5g}" for n in nums))
    node.set(attr, f"{field}({values[0]})" if transform else values[0])
    props = {"type": field} if transform else {}
    ET.SubElement(
        node,
        "animateTransform" if transform else "animate",
        attributeName=attr,
        dur=f"{duration}s",
        repeatCount="indefinite",
        keyTimes=";".join(f"{t:.6g}" for t, _ in keys),
        values=";".join(values),
        **props,
    )


def layer(parent, field, keys):
    node = group(parent)
    animate(node, field, keys)
    return node


def turn(parent, color, side, capsule):
    # Project the two opposite points on an inclined orbit.
    samples = [(i / 40, tau * i / 40) for i in range(41)]
    if not capsule:
        samples = (
            [(0, 0), (0.35, 0)]
            + [(0.38 + t * 0.40, a) for t, a in samples]
            + [(0.81, tau), (1, tau)]
        )

    def motion(node, field, fn):
        animate(
            node,
            field,
            [(t, fn(cos(a), side * sin(a))) for t, a in samples],
            3 if capsule else 9,
        )

    def paint(name):
        return f"url(#{color}-{name})"

    def shape(where, tag, fill, **attrs):
        return ET.SubElement(
            where, tag, fill=fill, **{k: str(v) for k, v in attrs.items()}
        )

    root = group(parent)
    if not capsule:
        for field, start, end in [
            ("translate", (250 + side * 79, 327), (250, 203)),
            ("scale", 0.78, 1),
        ]:
            root = layer(
                root,
                field,
                [
                    (0, start),
                    (0.28, start),
                    (0.35, end),
                    (0.81, end),
                    (0.88, start),
                    (1, start),
                ],
            )
    orbit = group(root)

    def position(c, s):
        return (side * 110 * c, 91 * s)

    motion(orbit, "translate", position)
    if not capsule:
        # Keep the buds centered over their sockets until the lift.
        orbit = layer(
            orbit,
            "translate",
            [
                (0, (-110 * side, 0)),
                (0.28, (-110 * side, 0)),
                (0.35, (0, 0)),
                (0.81, (0, 0)),
                (0.88, (-110 * side, 0)),
                (1, (-110 * side, 0)),
            ],
        )
    model = group(orbit, f"scale({-side} 1)")
    size = group(model)
    motion(size, "scale", lambda c, s: 0.94 + 0.11 * s)
    shadow = shape(
        (
            size
            if capsule
            else layer(
                size,
                "opacity",
                [(0, 0), (0.32, 0), (0.38, 1), (0.78, 1), (0.84, 0), (1, 0)],
            )
        ),
        "ellipse",
        "#000",
        cy=153,
        rx=48,
        ry=6,
    )
    motion(shadow, "opacity", lambda c, s: 0.07 + 0.04 * s)
    behind = group(size)
    head = shape(size, "ellipse", paint("ceramic"), rx=60, ry=50)
    motion(head, "rx", lambda c, s: 54 + 6 * c * c)
    # The visible half of the joint changes sides as the shell turns.
    seam = shape(
        size,
        "path",
        "none",
        d="M0 -49C33 -49 58 -27 58 0S33 49 0 49",
        stroke="#08080a" if color == "black" else "#96969a",
        **{"stroke-width": 0.6, "vector-effect": "non-scaling-stroke"},
    )
    motion(
        seam,
        "scale",
        lambda c, s: ((0.14 * s - c) * (1 if s + 0.14 * c >= 0 else -1), 1),
    )
    motion(
        seam,
        "opacity",
        lambda c, s: 0.54 * min(1, max(0, abs(s + 0.14 * c) - 0.23) * 3),
    )
    glint = shape(size, "ellipse", paint("glint"), cy=-29, rx=23, ry=10)
    motion(glint, "cx", lambda c, s: -18 + 14 * s)
    marks = group(size)
    motion(marks, "opacity", lambda c, s: max(0, -c) ** 2)
    motion(marks, "translate", lambda c, s: (-38 * s, 0))
    shape(
        marks,
        "rect",
        "#ddd" if color == "white" else "#808084",
        x=-10,
        y=-16,
        width=20,
        height=32,
        rx=8,
    )
    for y in (-25, 25):
        shape(marks, "circle", paint("contact"), cx=0, cy=y, r=4.5, stroke="#81582a")
    shape(marks, "rect", "#111", x=-5, y=-11, width=10, height=3, rx=1.5)
    shape(marks, "rect", "#111", x=20, y=-7, width=6, height=14, rx=3)
    shape(
        marks,
        "path",
        "none",
        stroke="#262628",
        d="M-4 10V-2H0C6-2 6 5 0 5H-4M0 5L5 10" if side == 1 else "M-3 -2V10H4",
        transform=f"scale({-side} 1)",
        **{"stroke-width": 1.7},
    )
    for front in (False, True):
        plane = size if front else behind
        tip = group(plane)
        motion(tip, "translate", lambda c, s: (-54 * c + 12 * s, 18 + 6 * s))
        if front:
            motion(
                tip, "opacity", lambda c, s: min(1, max(0, 0.5 + (s - 0.24 * c) * 6))
            )
        shape(tip, "ellipse", paint("tip"), rx=33, ry=36)
        grille = group(tip)
        motion(grille, "opacity", lambda c, s: max(0, s) ** 2)
        motion(grille, "translate", lambda c, s: (-16 * c, 2))
        shape(grille, "ellipse", "#19191b", rx=12, ry=13)
        shape(
            grille,
            "path",
            "none",
            stroke="#626265",
            d="M-7 -7H7M-10 -2H10M-10 3H10M-7 8H7",
            **{"stroke-width": 1.8},
        )
        stem = group(plane)
        motion(stem, "translate", lambda c, s: (46 * c + 29 * s, -14))
        if front:
            motion(
                stem, "opacity", lambda c, s: min(1, max(0, 0.5 + (0.7 * c - s) * 7))
            )
        if not capsule:
            stem = layer(
                stem,
                "rotate",
                [(0, 31), (0.28, 31), (0.35, 0), (0.81, 0), (0.88, 31), (1, 31)],
            )
        shape(stem, "rect", paint("edge"), x=-24, y=0, width=48, height=143, rx=23)
        shape(
            stem,
            "rect",
            paint("metal" if front else "side"),
            x=-21,
            y=3,
            width=42,
            height=137,
            rx=20,
        )
        reflection = shape(stem, "ellipse", "#fff", cy=66, rx=4, ry=54)
        motion(reflection, "cx", lambda c, s: 12 * s)
        motion(reflection, "opacity", lambda c, s: 0.12 + 0.09 * s)
        if front:
            shape(stem, "circle", "#777", cx=0, cy=21, r=3, opacity=".52")


def lid_motion():
    # Project the rigid lid onto the viewing plane at a fixed camera tilt.
    tilt, travel = 0.72, pi / 2
    # Match the tray at y=444, with 38 units of wall on each side of the seam.
    length = (444 - 273) / sin(tilt)
    thickness = (482 - 444) / cos(tilt)
    keys = [(0, 0)]
    for start, end, reverse in ((0.063, 0.168, False), (0.886, 0.986, True)):
        for i in range(25):
            t = i / 24
            eased = t * t * (3 - 2 * t)
            keys.append((start + (end - start) * t, 1 - eased if reverse else eased))
    keys.append((1, 0))
    poses = []
    for t, fraction in keys:
        angle = tilt - travel * fraction
        poses.append((t, length * sin(angle), thickness * cos(angle)))
    return poses


def lid(parent, art, color):
    poses = lid_motion()
    hinge = group(parent, "translate(0 273)")
    # The silhouette spans the two projected faces, including at grazing angles.
    shell = ET.SubElement(
        hinge,
        "rect",
        id=f"{color}-rim",
        x="69",
        width="362",
        rx="77",
        fill=f"url(#{color}-side)",
        stroke=f"url(#{color}-edge)",
    )
    animate(shell, "y", [(t, min(0, h) - d) for t, h, d in poses])
    animate(shell, "height", [(t, abs(h) + d) for t, h, d in poses])
    animate(shell, "ry", [(t, abs(h) * 0.30 + d * 0.24) for t, h, d in poses])

    clip = ET.SubElement(hinge, "clipPath", id=f"{color}-lid-outline")
    ET.SubElement(clip, "use", {"{http://www.w3.org/1999/xlink}href": f"#{color}-rim"})
    faces = ET.SubElement(hinge, "g", {"clip-path": f"url(#{color}-lid-outline)"})
    outside = layer(faces, "translate", [(t, (0, -d)) for t, _, d in poses])
    outside = layer(outside, "scale", [(t, (1, max(0, h) / 171)) for t, h, _ in poses])
    ET.SubElement(
        outside,
        "rect",
        x="70",
        y="0",
        width="360",
        height="171",
        rx="77",
        ry="49",
        fill=f"url(#{color}-tray)",
    )
    ET.SubElement(
        outside,
        "rect",
        x="111",
        y="9",
        width="278",
        height="146",
        rx="44",
        ry="35",
        fill=f"url(#{color}-glass)",
        stroke=f"url(#{color}-edge)",
    )
    logo = ET.parse(OUT.parent / "src/labels.svg").getroot()[0][0]
    group(outside, "translate(251 71) scale(.11 .17)").append(logo)
    outside.set("fill", "#f8f8f8" if color == "white" else "#a5a5a7")
    inside = layer(faces, "scale", [(t, (1, max(0, -h) / 285)) for t, h, _ in poses])
    group(inside, "translate(0 -303)").extend([*art[1:3], art[4]])
    lip = layer(hinge, "translate", [(t, (0, h)) for t, h, _ in poses])
    lip = layer(lip, "scale", [(t, (1, -d / 38)) for t, _, d in poses])
    lip.append(
        ET.Element(
            "path",
            d="M190 0H310V2Q310 7 305 7H195Q190 7 190 2Z",
            fill=art[3].get("fill"),
        )
    )
    joint = ET.SubElement(
        hinge,
        "rect",
        x="176",
        y="-3",
        width="148",
        height="6",
        rx="3",
        fill=f"url(#{color}-edge)",
    )
    animate(joint, "opacity", [(t, min(1, max(0, -h / 48))) for t, h, _ in poses])


def case(parent, art, color):
    def body():
        base = layer(
            parent,
            "translate",
            [
                (0, (0, 0)),
                (0.30, (0, 0)),
                (0.39, (0, 16)),
                (0.78, (0, 16)),
                (0.86, (0, 0)),
                (1, (0, 0)),
            ],
        )
        animate(
            base,
            "opacity",
            [(0, 1), (0.30, 1), (0.37, 0), (0.79, 0), (0.86, 1), (1, 1)],
        )
        return base

    base = body()
    socket = art[8]
    socket.remove(socket[-1])
    base.extend(art[5:])
    for side in (-1, 1):
        turn(parent, color, side, False)
    glass = ET.SubElement(
        art[0], "linearGradient", id=f"{color}-glass", x2=".88", y2=".44"
    )
    colors = (
        ("#edeaec", "#cbc9cd", "#aba9ad", "#939195")
        if color == "white"
        else ("#48484b", "#262628", "#19191b", "#101012")
    )
    for offset, paint in zip((0, 0.48, 0.483, 1), colors, strict=True):
        ET.SubElement(glass, "stop", offset=str(offset), **{"stop-color": paint})
    lid(body(), art, color)


def build(capsule, colors, name):
    width = 500 * len(colors)
    svg = ET.Element("svg", width=str(width), height="500", viewBox=f"0 0 {width} 500")
    ET.SubElement(svg, "title").text = "realme Buds Air 8 Pro · " + name
    for i, color in enumerate(colors):
        art = ET.parse(OUT / "finishes.svg").find(f".//*[@id='master-{color}']")
        defs = art[0]
        for gradient in ET.parse(OUT / "earbuds.svg").find(
            f".//*[@id='master-{color}']"
        )[0]:
            if gradient.get("id").endswith(("-glint", "-contact")):
                defs.append(gradient)
        svg.append(defs)
        if capsule:
            center = group(svg, "translate(250 195) scale(1.09)")
            for side in (-1, 1):
                turn(center, color, side, True)
        else:
            case(group(svg, f"translate({i * 500} 0)"), art, color)
    ET.indent(svg)
    ET.ElementTree(svg).write(OUT / f"{name}.svg", encoding="unicode")


if __name__ == "__main__":
    build(False, ["black", "white"], "connection")
    for finish in ("black", "white"):
        build(True, [finish], f"master-{finish}-capsule")
