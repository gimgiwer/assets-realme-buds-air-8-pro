# realme Buds Air 8 Pro · 066C12

[🇺🇸 English](README.md) | [🇷🇺 Русский](README.ru.md)

Editable 3D models and ColorOS 17 connection animations for realme Buds Air 8 Pro in Master Black and Master White. Each finish includes an open case with both earbuds, four individual GLB parts, a transparent connection video and an animated capsule.

![Master Black · Master White](previews/finishes.svg)

## 3D models

| Finish | Open case | Individual parts |
| --- | --- | --- |
| Master Black · 2 | [GLB](models/master-black/buds-air8-pro-open.glb) | [Left](models/master-black/earbud-left.glb) · [Right](models/master-black/earbud-right.glb) · [Base](models/master-black/case-base.glb) · [Lid](models/master-black/case-lid.glb) |
| Master White · 1 | [GLB](models/master-white/buds-air8-pro-open.glb) | [Left](models/master-white/earbud-left.glb) · [Right](models/master-white/earbud-right.glb) · [Base](models/master-white/case-base.glb) · [Lid](models/master-white/case-lid.glb) |

![Front, rear and ear tip views](previews/earbuds.svg)

[Open cases](previews/finishes.svg) and [earbuds](previews/earbuds.svg) are hand-drawn SVG illustrations based on the 3D renders. Each file groups the two finishes under `master-black` and `master-white`.

In Blender, choose File → Import → glTF 2.0 and switch to Material Preview. Rotate `case-lid` around its local X axis from −90° to 0° to close the lid. The lid stops at 90°. The front recess spans the seam equally, with the status light on the left in the lower half. Both earbuds move independently. The GLBs contain static meshes. The [renderer](src/studio.cu) defines the motion.

Each assembly has 1,809,826 triangles. The case is about 60 mm wide. Dimensions and clearances are estimates from photos.

## Connection animation

![The case opens and the earbuds lift out](previews/connection.svg)

The SVG previews simplify the motion. Download the WebM and WebP files in the table for the original 3D renders.

The connected state starts at 13 s. The lid opens once, then Melody loops the rotation from 15.9 to 23.8 s. Each WebM contains 1,435 VP9 frames with alpha at 960 × 1040 and 60 fps. Use a player with VP9 alpha support to see transparency.

| Finish | Connection | Capsule |
| --- | --- | --- |
| Master Black | [WebM](media/master-black/connection.webm) | [WebP](media/master-black/capsule.webp) |
| Master White | [WebM](media/master-white/connection.webm) | [WebP](media/master-white/capsule.webp) |

### Animated capsules

<p align="center">
  <a href="previews/master-black-capsule.svg"><img src="previews/master-black-capsule.svg" alt="Master Black" width="148"></a>
  <a href="previews/master-white-capsule.svg"><img src="previews/master-white-capsule.svg" alt="Master White" width="148"></a>
</p>

Each transparent WebP loops every three seconds at 148 × 148 pixels and 60 fps.

## Rebuild on Linux

You can open the finished files directly. To rebuild them, use Python 3.14 in a virtual environment, GCC with OpenMP, FFmpeg with libx264 and libvpx-vp9, ffprobe, img2webp and rsvg-convert (librsvg). Start in the repository root with a fresh build directory.

```sh
python -m pip install -r src/export-requirements.txt
mkdir build
cd src
python labels.py
python preview.py
python cpu.py
g++ -Ofast -march=native -fopenmp studio-cpu.cpp -o current
python export_glb.py --variant master-black --out ../build/models
python export_glb.py --variant master-white --out ../build/models
python render.py ../build/media
python validate.py ../build/media
```

The CPU renderer produces both finishes in one pass. For CUDA, replace the cpu.py and g++ steps with `nvcc -O3 --use_fast_math -arch=native studio.cu -o current`. To edit the markings, update [labels.svg](src/labels.svg) and run `python labels.py` again.

### Local Melody packages

The build writes transparent WebM and WebP files to `build/media` alongside local light and dark MP4 copies for Melody. Only the transparent versions are distributed here.

From the repository root, pass the matching stock control directory with config.json and res/image to [melody.py](src/melody.py). The script copies the original single-earbud artwork and writes local packages for Melody 17.8.0. It never connects to a phone. This revision has not been tested on a device.

```sh
python src/melody.py master-black /path/to/066C12_color2/control packages
python src/melody.py master-white /path/to/066C12_color1/control packages
```

## Verification

See the [media checks](media/validation.json) and [Khronos glTF Validator report](models/gltf-validation.json).

## Credits and license

This independent reconstruction uses the finish names from [realme](https://buy.realme.com/in/goods/815) and photo references from [FoneArena](https://www.fonearena.com/blog/483395/realme-buds-air-8-pro-review.html) and DNS Club ([details](https://club.dns-shop.ru/review/t-156-naushniki-i-garnituryi/174035-obzor-tws-naushnikov-realme-buds-air-8-pro/), [both finishes](https://club.dns-shop.ru/review/t-156-naushniki-i-garnituryi/178133-obzor-tws-naushnikov-realme-buds-air-8-pro/)). The signature inside the lid was traced from a photo of the case. The printed lettering uses [Geist](https://github.com/vercel/geist-font).

You can use and adapt gimgiwer’s original work, including in commercial firmware, under [CC BY 4.0](LICENSE). [License scope](NOTICE.md#english).

### How to give credit

For firmware, the credit can go in the Licenses or About screen.

> [realme Buds Air 8 Pro models and animations](https://github.com/gimgiwer/assets-realme-buds-air-8-pro) by gimgiwer · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

If you modify the material, indicate your changes and retain existing modification notices.

### Alternative licensing

To request different terms, including permission to use the artwork without attribution, contact [gimgiwer](https://github.com/gimgiwer). Separate agreements cover only the rights the author holds. Commercial use is already permitted under CC BY 4.0.
