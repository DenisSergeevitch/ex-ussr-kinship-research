#!/usr/bin/env python3
"""Вырезает фрагмент-доказательство и отмечает на нём найденную запись.

Из одного изображения (скан, страница PDF, снимок экрана) вырезается
область с запасом контекста — заголовком графы, соседними строками, — а
найденная запись обводится рамкой. Исходный файл не меняется, существующий
файл результата не перезаписывается. Координаты задаются долями кадра,
как в `scan_montage.py`. Требует Pillow (`pip install pillow`).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from scan_montage import parse_box  # noqa: E402


def parse_color(value: str) -> tuple[int, int, int]:
    text = value.strip().lstrip("#")
    if len(text) != 6:
        raise argparse.ArgumentTypeError("цвет — шесть шестнадцатеричных цифр, например ff0000")
    try:
        return tuple(int(text[i : i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise argparse.ArgumentTypeError("цвет — шесть шестнадцатеричных цифр, например ff0000") from exc


def context_box(mark, crop, context: float):
    """Область вырезки в долях кадра: явная или рамка с запасом context."""
    if crop is not None:
        cx0, cy0, cx1, cy1 = crop
        x0, y0, x1, y1 = mark
        if not (cx0 <= x0 and cy0 <= y0 and x1 <= cx1 and y1 <= cy1):
            raise ValueError("отмечаемая область должна лежать внутри --crop")
        return crop
    x0, y0, x1, y1 = mark
    return (max(0.0, x0 - context), max(0.0, y0 - context),
            min(1.0, x1 + context), min(1.0, y1 + context))


def mark_fragment(source: Path, target: Path, mark, crop=None, context: float = 0.05,
                  color=(255, 0, 0), line: int | None = None) -> tuple[int, int]:
    from PIL import Image, ImageDraw, ImageOps

    if target.exists() or target.is_symlink():
        raise FileExistsError(f"файл уже существует, перезапись запрещена: {target}")
    with Image.open(source) as original:
        image = ImageOps.exif_transpose(original).convert("RGB")
    w, h = image.size
    cx0, cy0, cx1, cy1 = context_box(mark, crop, context)
    crop_px = (int(w * cx0), int(h * cy0), round(w * cx1), round(h * cy1))
    if crop_px[2] <= crop_px[0] or crop_px[3] <= crop_px[1]:
        raise ValueError("область вырезки после округления пуста")
    fragment = image.crop(crop_px)
    x0, y0, x1, y1 = mark
    box_px = (int(w * x0) - crop_px[0], int(h * y0) - crop_px[1],
              round(w * x1) - crop_px[0] - 1, round(h * y1) - crop_px[1] - 1)
    if box_px[2] <= box_px[0] or box_px[3] <= box_px[1]:
        raise ValueError("отмечаемая область после округления пуста")
    width = line if line is not None else max(2, round(min(fragment.size) / 150))
    ImageDraw.Draw(fragment).rectangle(box_px, outline=color, width=width)
    output = target.open("xb")
    try:
        with output:
            fragment.save(output, format="JPEG" if target.suffix.lower() in {".jpg", ".jpeg"} else "PNG")
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    return fragment.size


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Вырезает фрагмент с контекстом и обводит найденную запись.")
    parser.add_argument("image", help="Исходное изображение (не изменяется)")
    parser.add_argument("--box", type=parse_box, required=True,
                        help="Отмечаемая запись долями кадра: x0,y0,x1,y1")
    parser.add_argument("--out", required=True, help="Файл результата (.png или .jpg); перезапись запрещена")
    parser.add_argument("--crop", type=parse_box, help="Область вырезки долями кадра; по умолчанию рамка с запасом --context")
    parser.add_argument("--context", type=float, default=0.05, help="Запас вокруг рамки долей кадра (по умолчанию 0.05)")
    parser.add_argument("--color", type=parse_color, default=(255, 0, 0), help="Цвет рамки, по умолчанию ff0000")
    parser.add_argument("--line", type=int, help="Толщина рамки в пикселях; по умолчанию по размеру фрагмента")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("Ошибка: нужен Pillow (pip install pillow)", file=sys.stderr)
        return 2
    if not 0 <= args.context <= 1 or (args.line is not None and args.line < 1):
        print("Ошибка: --context должно быть в [0, 1], --line ≥ 1", file=sys.stderr)
        return 2
    source = Path(args.image).expanduser()
    if not source.is_file():
        print(f"Ошибка: файл не найден: {source}", file=sys.stderr)
        return 2
    target = Path(args.out).expanduser()
    try:
        size = mark_fragment(source, target, args.box, args.crop, args.context, args.color, args.line)
    except Exception as exc:  # Pillow поднимает и собственные ошибки формата
        print(f"Ошибка: {exc}", file=sys.stderr)
        return 2
    print(target)
    print(f"Фрагмент {size[0]}×{size[1]} px; перед сохранением в дело просмотрите, что в рамке именно нужная запись",
          file=sys.stderr)
    return 0


if __name__ == "__main__":
    from research_common import configure_utf8_stdio

    configure_utf8_stdio()
    raise SystemExit(main())
