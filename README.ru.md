# realme Buds Air 8 Pro · 066C12

[🇺🇸 English](README.md) | [🇷🇺 Русский](README.ru.md)

Редактируемые 3D-модели и анимации подключения realme Buds Air 8 Pro для ColorOS 17. Для каждой расцветки есть открытый кейс с наушниками, четыре отдельные детали в формате GLB, прозрачный ролик для карточки подключения и анимированная капсула.

![Master Black · Master White](previews/finishes.svg)

## 3D-модели

| Расцветка | Открытый кейс | Отдельные детали |
| --- | --- | --- |
| Master Black · 2 | [GLB](models/master-black/buds-air8-pro-open.glb) | [Левый](models/master-black/earbud-left.glb) · [Правый](models/master-black/earbud-right.glb) · [Основание](models/master-black/case-base.glb) · [Крышка](models/master-black/case-lid.glb) |
| Master White · 1 | [GLB](models/master-white/buds-air8-pro-open.glb) | [Левый](models/master-white/earbud-left.glb) · [Правый](models/master-white/earbud-right.glb) · [Основание](models/master-white/case-base.glb) · [Крышка](models/master-white/case-lid.glb) |

![Наушники спереди, сзади и со стороны амбушюр](previews/earbuds.svg)

[Открытые кейсы](previews/finishes.svg) и [наушники](previews/earbuds.svg) нарисованы вручную в SVG по 3D-рендерам. В каждом файле расцветки разделены на группы `master-black` и `master-white`.

В Blender выберите File → Import → glTF 2.0 и включите Material Preview. Чтобы закрыть крышку, измените угол поворота `case-lid` вокруг локальной оси X с −90° до 0°. Крышка открывается максимум на 90°. Шов делит переднюю выемку пополам. Индикатор находится слева в нижней части выемки. Наушники можно перемещать независимо. В GLB сохранены статичные модели. Движение задаёт [рендерер](src/studio.cu).

В каждой сборке 1 809 826 треугольников. Ширина кейса около 60 мм. Размеры и зазоры оценены по фотографиям.

## Анимация подключения

![Кейс открывается, наушники выходят из гнёзд](previews/connection.svg)

Векторные превью в README показывают упрощённую версию движения. Для исходных 3D-рендеров скачайте WebM и WebP из таблицы.

В полном ролике сцена подключения начинается на 13-й секунде. Крышка открывается один раз, затем Melody повторяет вращение с 15,9 до 23,8 с. Оба WebM содержат 1435 кадров VP9 с альфа-каналом, 960 × 1040 при 60 кадрах/с. Для просмотра прозрачности нужен проигрыватель с поддержкой VP9 Alpha.

| Расцветка | Подключение | Капсула |
| --- | --- | --- |
| Master Black | [WebM](media/master-black/connection.webm) | [WebP](media/master-black/capsule.webp) |
| Master White | [WebM](media/master-white/connection.webm) | [WebP](media/master-white/capsule.webp) |

### Анимированные капсулы

<p align="center">
  <a href="previews/master-black-capsule.svg"><img src="previews/master-black-capsule.svg" alt="Master Black" width="148"></a>
  <a href="previews/master-white-capsule.svg"><img src="previews/master-white-capsule.svg" alt="Master White" width="148"></a>
</p>

Каждый WebP с прозрачным фоном повторяется каждые три секунды. Размер кадра 148 × 148 пикселей, частота 60 кадров/с.

## Сборка в Linux

Готовые файлы можно открыть сразу. Для сборки нужны Python 3.14 в виртуальном окружении, GCC с OpenMP, FFmpeg с libx264 и libvpx-vp9, ffprobe, img2webp и rsvg-convert (librsvg). Начните в корне репозитория. Команды создают новую папку build.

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

Рендерер строит обе расцветки за один проход на CPU. Для CUDA замените шаги с cpu.py и g++ командой `nvcc -O3 --use_fast_math -arch=native studio.cu -o current`. Чтобы изменить надписи, отредактируйте [labels.svg](src/labels.svg) и снова запустите `python labels.py`.

### Локальные пакеты Melody

После сборки папка `build/media` содержит прозрачные WebM и WebP, а также локальные копии MP4 на светлом и тёмном фоне для Melody. В репозитории опубликованы только прозрачные версии.

Из корня репозитория передайте [melody.py](src/melody.py) штатную папку control с config.json и res/image для нужной расцветки. Скрипт копирует исходные изображения одиночных наушников и собирает пакеты для Melody 17.8.0 локально. Он не подключается к телефону. Эту версию на устройстве не проверяли.

```sh
python src/melody.py master-black /path/to/066C12_color2/control packages
python src/melody.py master-white /path/to/066C12_color1/control packages
```

## Проверка

В комплект входят [результаты проверки медиа](media/validation.json) и [отчёт Khronos glTF Validator](models/gltf-validation.json).

## Авторство и лицензия

Названия расцветок сверены с [магазином realme](https://buy.realme.com/in/goods/815). Форму корпуса и отделку помогли уточнить [фотографии FoneArena](https://www.fonearena.com/blog/483395/realme-buds-air-8-pro-review.html), [крупные планы контактов и маркировки](https://club.dns-shop.ru/review/t-156-naushniki-i-garnituryi/174035-obzor-tws-naushnikov-realme-buds-air-8-pro/) и [сравнение двух расцветок в Клубе DNS](https://club.dns-shop.ru/review/t-156-naushniki-i-garnituryi/178133-obzor-tws-naushnikov-realme-buds-air-8-pro/). Подпись внутри крышки перерисована по фотографии кейса. Для печатных надписей использован [Geist](https://github.com/vercel/geist-font). Это независимый проект.

Оригинальные материалы gimgiwer можно использовать и изменять по лицензии [CC BY 4.0](LICENSE), в том числе в коммерческих прошивках. [Область действия лицензии](NOTICE.md#русский).

### Как указать авторство

В прошивке авторство можно указать в разделе «Лицензии» или «Об устройстве».

> [Модели и анимации realme Buds Air 8 Pro](https://github.com/gimgiwer/assets-realme-buds-air-8-pro) — gimgiwer · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Если вы изменили материалы, укажите, что именно поменялось, и сохраните сведения о предыдущих изменениях.

### Альтернативное лицензирование

Если вам нужны другие условия, в том числе разрешение на использование графики без указания авторства, свяжитесь с [gimgiwer](https://github.com/gimgiwer). Отдельное соглашение может охватывать только те права, которые принадлежат автору. CC BY 4.0 уже разрешает коммерческое использование.
