# SPDX-License-Identifier: CC-BY-4.0
"""Extract editable, material-separated meshes from studio.cu. Units: metres."""

import argparse
import ctypes
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image
from skimage.measure import marching_cubes
from trimesh.visual.material import PBRMaterial

SCALE = 0.030
MATERIALS = {
    1: ("earbud_body", (30, 32, 35), 0.25, 0.14),
    2: ("earbud_stem", (25, 27, 30), 0.3, 0.19),
    3: ("stem_glass", (17, 20, 23), 0.45, 0.055),
    4: ("silicone_tip", (29, 31, 34), 0.0, 0.54),
    5: ("case_matte", (24, 26, 29), 0.0, 0.55),
    6: ("pairing_button", (30, 32, 35), 0.0, 0.62),
    7: ("lid_matte", (24, 26, 29), 0.0, 0.55),
    8: ("lid_glass", (14, 17, 20), 0.35, 0.055),
    9: ("usb_c_tongue", (48, 50, 53), 0.5, 0.35),
    10: ("case_gasket", (8, 9, 11), 0.0, 0.8),
    11: ("charging_pins", (218, 161, 65), 0.8, 0.22),
    13: ("acoustic_mesh", (15, 16, 17), 0.1, 0.65),
    14: ("grille_bars", (76, 80, 84), 0.3, 0.31),
    12: ("charging_wells", (16, 18, 21), 0.1, 0.16),
}


def compile_sdf(source, directory):
    text = source.read_text().split("D float decal(")[0]
    text = text.replace(
        "#include <cuda_runtime.h>",
        """
struct float3 { float x,y,z; };
#define make_float3(x,y,z) float3{x,y,z}
#define __saturatef(x) fminf(1,fmaxf(0,x))
static thread_local int selected_part;
""",
    )
    text = text.replace("__device__ __forceinline__", "inline")
    text = text.replace(
        "if(t<d){",
        "if((selected_part==0 && (m<5 || m>=13 || m==7 || m==8)) || (selected_part==1 && m!=7 && m!=8))return; if(t<d){",
    )
    # Keep the seated cutout when sampling the empty tray.
    text = text.replace(
        "bud(seated,q);",
        "int part=selected_part; selected_part=2; bud(seated,q); selected_part=part;",
    )
    text += """
Hit sample(float x,float y,float z,int part){
 selected_part=part; V p=v(x,y,z);
 if(part>=2){Hit h={10,0,p}; if(part==2)p.x=-p.x; bud(h,p);if(part==3)h.id+=20;return h;}
 Scene s={};
 return sdf(p,s);
}
extern "C" void field(float* out,int nx,int ny,int nz,float x,float y,float z,float step,int part){
 #pragma omp parallel for schedule(static)
 for(int i=0;i<nx;i++)for(int j=0;j<ny;j++)for(int k=0;k<nz;k++)
 out[(i*ny+j)*nz+k]=sample(x+i*step,y+j*step,z+k*step,part).d;
}
extern "C" void classify(float* p,int count,int part,int* ids,float* local){
 #pragma omp parallel for schedule(static)
 for(int i=0;i<count;i++){
 Hit h=sample(p[i*3],p[i*3+1],p[i*3+2],part);ids[i]=h.id;
 local[i*3]=h.p.x;local[i*3+1]=h.p.y;local[i*3+2]=h.p.z;
 }
}
"""
    cpp = directory / "sdf.cpp"
    library = directory / "sdf.so"
    cpp.write_text(text)
    subprocess.run(
        [
            "c++",
            "-std=c++17",
            "-O3",
            "-march=native",
            "-fopenmp",
            "-shared",
            "-fPIC",
            str(cpp),
            "-o",
            str(library),
        ],
        check=True,
    )
    lib = ctypes.CDLL(str(library))
    array = np.ctypeslib.ndpointer(dtype=np.float32, flags="C_CONTIGUOUS")
    lib.field.argtypes = [
        array,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int,
    ]
    lib.classify.argtypes = [
        array,
        ctypes.c_int,
        ctypes.c_int,
        np.ctypeslib.ndpointer(dtype=np.int32, flags="C_CONTIGUOUS"),
        array,
    ]
    return lib


def classify(lib, points, part):
    points = np.ascontiguousarray(points, dtype=np.float32)
    ids = np.empty(len(points), dtype=np.int32)
    local = np.empty_like(points)
    lib.classify(points, len(points), part, ids, local)
    return ids, local


def decal(atlas, index, x, y, width, height):
    u, v = x / width + 0.5, 0.5 - y / height
    valid = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
    result = np.zeros_like(x)
    result[valid] = (
        atlas[(v[valid] * 100).astype(int) + index * 100, (u[valid] * 1024).astype(int)]
        / 255
    )
    return result


def rounded(x, y, width, height, radius):
    a, b = np.abs(x) - width + radius, np.abs(y) - height + radius
    return (
        np.minimum(0, np.maximum(a, b))
        + np.hypot(np.maximum(a, 0), np.maximum(b, 0))
        - radius
        < 0
    )


def material(mid, letter, atlas, variant):
    name, color, metallic, roughness = MATERIALS[mid]
    if variant == "master-white":
        color = {
            1: (230, 231, 228),
            2: (228, 229, 227),
            3: (205, 209, 211),
            4: (218, 220, 216),
            5: (225, 227, 222),
            6: (208, 210, 206),
            7: (225, 227, 222),
            8: (207, 211, 213),
            9: (83, 85, 87),
            10: (212, 214, 209),
            11: (218, 161, 65),
            12: (224, 226, 221),
            13: (15, 16, 17),
            14: (205, 206, 204),
        }[mid]
        if mid in (3, 8):
            metallic, roughness = 0.9, 0.07
    kwargs = {
        "name": name + ("_" + letter if letter else ""),
        "baseColorFactor": [*color, 255],
        "metallicFactor": metallic,
        "roughnessFactor": roughness,
    }
    if mid not in (1, 3, 7, 8):
        return PBRMaterial(**kwargs), None
    bounds = (-0.30, 0.30, -0.32, 0.32) if mid in (1, 3) else (-1.05, 1.05, -0.85, 0.85)
    joint = mid == 1 and not letter
    x = np.linspace(bounds[0], bounds[1], 1536)[None, :]
    y = np.linspace(bounds[3], bounds[2], 8 if joint else 1024)[:, None]
    x, y = np.broadcast_arrays(x, y)
    strength = np.zeros_like(x)
    if mid == 1 and letter:
        u, v = (x - 0.034) * (-1 if letter == "L" else 1), y - 0.046
        strength = decal(atlas, 3 if letter == "L" else 4, u, v + 0.014, 0.044, 0.058)
    elif mid == 7:
        strength = (
            decal(atlas, 1, x, y, 0.49, 0.068) * 0.75
            + decal(atlas, 2, x - 0.110, y + 0.179, 0.75, 0.218) * 0.85
        )
    elif mid == 8:
        strength = decal(atlas, 0, x - 0.32, -y, 0.64, 0.134)
    rgb = np.broadcast_to(np.array(color, dtype=float), (*x.shape, 3)).copy()
    rgb += strength[..., None] * (-90 if variant == "master-white" else 65)
    if mid == 1:
        if joint:
            rgb[np.abs(x) < 0.0017] *= 0.88 if variant == "master-white" else 0.73
        else:
            patch = rounded(u, v, 0.046, 0.075, 0.043)
            patch_color = 200 if variant == "master-white" else 116
            rgb[patch] = (
                patch_color
                - strength[patch] * (100 if variant == "master-white" else 106)
            )[:, None]
            rgb[rounded(u, v - 0.039, 0.022, 0.006, 0.005)] = (
                30 if variant == "master-white" else 18
            )
            contact = np.hypot(x - 0.034, np.abs(y - 0.046) - 0.119)
            rgb[contact < 0.021] = [189, 153, 95]
            rgb[(contact > 0.018) & (contact < 0.021)] *= 0.42
            rgb[rounded(x - 0.14, y - 0.029, 0.014, 0.031, 0.013)] = 5
    elif mid == 3:
        rgb[np.hypot(x, y - 0.247) < 0.015] = 112 if variant == "master-white" else 73
    kwargs["baseColorFactor"] = [255, 255, 255, 255]
    kwargs["baseColorTexture"] = Image.fromarray(np.uint8(np.clip(rgb, 0, 255)))
    return PBRMaterial(**kwargs), bounds


def extract(lib, part, name, step, atlas, variant):
    lo = (
        np.array([-1.06, -0.44, -0.84]) if part < 2 else np.array([-0.54, -0.64, -0.38])
    )
    hi = np.array([1.06, 0.45, 0.84]) if part < 2 else np.array([0.54, 0.30, 0.40])
    shape = np.ceil((hi - lo) / step).astype(int) + 1
    field = np.empty(tuple(shape), dtype=np.float32)
    lib.field(field, *map(int, shape), *map(float, lo), float(step), part)
    vertices, faces, _, _ = marching_cubes(
        field,
        level=0,
        spacing=(step,) * 3,
        gradient_direction="ascent",
        allow_degenerate=False,
    )
    vertices += lo
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    mesh.fix_normals()
    if not mesh.is_watertight:
        raise RuntimeError(f"{name} is not watertight at grid spacing {step}")
    ids, centers = classify(lib, mesh.triangles_center, part)
    scene = trimesh.Scene()
    for mid in sorted(set(ids % 20)):
        masks = [("", ids % 20 == mid)]
        if mid == 1:
            # Keep the contact decal and the joint on separate UV islands.
            contacts = centers[:, 2] < -0.12
            masks = [
                ("L" if part == 3 else "R", (ids % 20 == 1) & contacts),
                ("", (ids % 20 == 1) & ~contacts),
            ]
        for letter, mask in masks:
            if not mask.any():
                continue
            sub = mesh.submesh([mask], append=True, repair=False)
            _, local = classify(lib, sub.vertices, part)
            mat, bounds = material(int(mid), letter, atlas, variant)
            if bounds:
                x = local[:, 0]
                y = local[:, 1] if mid in (1, 3) else local[:, 2]
                if mid == 1 and not letter:
                    # Signed distance in the stem frame matches studio.cu on both ears.
                    sx, sy, sz = sub.vertices.T
                    x = sz + (0.14 if part == 3 else -0.14) * sx + 0.035 * sy - 0.057
                    y = np.zeros_like(x)
                uv = np.column_stack(
                    (
                        (x - bounds[0]) / (bounds[1] - bounds[0]),
                        (y - bounds[2]) / (bounds[3] - bounds[2]),
                    )
                )
                sub.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
            else:
                sub.visual = trimesh.visual.TextureVisuals(material=mat)
            if part == 1:
                sub.vertices -= [0, 0, -0.715]
            sub.vertices *= SCALE * (1.20 if part >= 2 else 1)
            scene.add_geometry(
                sub, node_name=name + "/" + mat.name, geom_name=name + "/" + mat.name
            )
    print(
        name,
        len(mesh.vertices),
        len(mesh.faces),
        "watertight:",
        mesh.is_watertight,
        flush=True,
    )
    if part == 0:
        lens = trimesh.creation.cylinder(radius=0.014, height=0.0016, sections=32)
        lens.apply_translation([-0.29, -0.0255, 0.787])
        lens.apply_scale(SCALE)
        lens.visual = trimesh.visual.TextureVisuals(
            material=PBRMaterial(
                name="status_led",
                baseColorFactor=[50, 250, 101, 255],
                metallicFactor=0,
                roughnessFactor=0.32,
            )
        )
        scene.add_geometry(
            lens, node_name="case-base/status_led", geom_name="case-base/status_led"
        )
    return scene


def seated_transform(side):
    def inverse(p):
        p = p.copy()
        if side > 0:
            p[0] *= -1
        p = trimesh.transform_points(
            [p], trimesh.transformations.rotation_matrix(-0.165, [0, 1, 0])
        )[0]
        p = trimesh.transform_points(
            [p], trimesh.transformations.rotation_matrix(0.17 - np.pi / 2, [1, 0, 0])
        )[0]
        p[0] *= -1
        p = trimesh.transform_points(
            [p], trimesh.transformations.rotation_matrix(0.41, [0, 1, 0])
        )[0]
        p += [0.309, -0.067, -0.225]
        p[0] *= side
        return p

    origin = inverse(np.zeros(3))
    transform = np.eye(4)
    transform[:3, :3] = np.column_stack(
        [inverse(np.eye(3)[i]) - origin for i in range(3)]
    )
    transform[:3, 3] = origin * SCALE
    return transform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--step", type=float, default=0.006, help="SDF grid spacing in source units"
    )
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent.parent / "models"
    )
    parser.add_argument(
        "--variant", choices=("master-black", "master-white"), default="master-black"
    )
    args = parser.parse_args()
    if not 0.001 <= args.step <= 0.03:
        parser.error("--step must be between 0.001 and 0.03")
    source = Path(__file__).resolve().with_name("studio.cu")
    args.out = args.out / args.variant
    args.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        prefix=".buds-glb-", dir=source.parent
    ) as temporary:
        directory = Path(temporary)
        lib = compile_sdf(source, directory)
        atlas = np.fromfile(source.with_name("labels.bin"), dtype=np.uint8).reshape(
            512, 1024
        )
        assembly = trimesh.Scene()
        reports = {}
        for part, name in enumerate(
            ("case-base", "case-lid", "earbud-right", "earbud-left")
        ):
            scene = extract(
                lib,
                part,
                name,
                args.step if part < 2 else args.step * 0.65,
                atlas,
                args.variant,
            )
            scene.metadata.update(
                units="metres",
                part=name,
            )
            (args.out / (name + ".glb")).write_bytes(
                scene.export(file_type="glb", include_normals=True)
            )
            transform = np.eye(4)
            if part == 1:
                transform = trimesh.transformations.rotation_matrix(
                    -np.pi / 2, [1, 0, 0]
                )
                transform[:3, 3] = np.array([0, 0, -0.715]) * SCALE
            elif part >= 2:
                transform = seated_transform(1 if part == 2 else -1)
            assembly.graph.update(frame_to=name, matrix=transform)
            for key, geometry in scene.geometry.items():
                assembly.add_geometry(
                    geometry, node_name=key, geom_name=key, parent_node_name=name
                )
            loaded = trimesh.load(args.out / (name + ".glb"), force="scene")
            assert len(loaded.geometry) == len(scene.geometry)
            assert all(
                np.isfinite(mesh.vertices).all() for mesh in loaded.geometry.values()
            )
            reports[name] = {
                "triangles": sum(len(mesh.faces) for mesh in loaded.geometry.values()),
                "materials": len(loaded.geometry),
                "bounds_m": loaded.bounds.tolist(),
            }
        assembly.metadata.update(
            units="metres",
            lid_angle_radians=np.pi / 2,
            scale_m_per_source_unit=SCALE,
        )
        path = args.out / "buds-air8-pro-open.glb"
        path.write_bytes(assembly.export(file_type="glb", include_normals=True))
        loaded = trimesh.load(path, force="scene")
        assert all(name in loaded.graph.nodes for name in reports)
        reports["assembly"] = {
            "triangles": sum(len(mesh.faces) for mesh in loaded.geometry.values()),
            "nodes": list(loaded.graph.nodes),
            "bounds_m": loaded.bounds.tolist(),
        }
        (args.out / "mesh-report.json").write_text(json.dumps(reports, indent=2) + "\n")
        print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
