"""用 PIL 生成抗锯齿的圆角矩形图片，供按钮 / 输入框的 Canvas 绘制使用。

Canvas 的 polygon / 圆头线在画圆角时没有抗锯齿，放大看有阶梯；这里在 4 倍尺寸下
用 PIL 画好、LANCZOS 缩回来，圆角边缘带半透明过渡，叠在 Canvas 背景上就是平滑的。

图片按 ``(宽, 高, 圆角, 边框宽, 填充色, 描边色)`` 缓存：同一套主题里大量按钮尺寸、
颜色都一样，实际只渲染几次。
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Tuple

try:
    from PIL import Image, ImageDraw, ImageTk

    _HAS_PIL = True
except Exception:  # noqa: BLE001 - 没装 Pillow 时退回 Canvas 图元
    Image = None  # type: ignore[assignment]
    ImageDraw = None  # type: ignore[assignment]
    ImageTk = None  # type: ignore[assignment]
    _HAS_PIL = False

#: 超采样倍数：3 倍已经能消掉 1 像素阶梯，再大只是浪费渲染时间。
SCALE = 3


def _scale_for(width: int, height: int) -> int:
    """统一 2 倍超采样：1 像素台阶在 2 倍下已经能消掉，3 倍渲染时间翻倍但看不出差别。"""
    return 2
#: 缓存上限，超过就整体清空（尺寸 / 颜色组合不会太多）。
_CACHE_LIMIT = 512
_PHOTOS: Dict[Tuple, Any] = {}


def _rgb(color: Any) -> Tuple[int, int, int]:
    """把 ``#rrggbb`` 转成 PIL 的 RGB 元组；不合法时用黑色兜底。"""
    text = str(color or "").strip()
    if text.startswith("#") and len(text) == 7:
        try:
            return int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16)
        except ValueError:
            pass
    return 0, 0, 0


def has_pil() -> bool:
    """是否装了 Pillow；没装时调用方应保留 Canvas 图元绘制。"""
    return _HAS_PIL


def _draw_shape(width: int, height: int, radius: float, fill: Any, outline: Any, border: int, bg: Any = None):
    """在 3 倍画布上画一个圆角矩形，返回 RGBA 图（未缩放）。

    ``bg`` 给了就把圆角外的部分填成这个底色（九宫格角图需要不透明，才能盖住直角矩形）。
    """
    scale = SCALE
    w, h = width * scale, height * scale
    r, b = int(round(radius * scale)), int(round(border * scale))
    if bg:
        image = Image.new("RGBA", (w, h), _rgb(bg) + (255,))
    else:
        image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    if b > 0 and outline:
        draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=_rgb(outline))
        draw.rounded_rectangle((b, b, w - 1 - b, h - 1 - b), radius=max(0, r - b), fill=_rgb(fill))
    else:
        draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=_rgb(fill))
    return image


#: 九宫格角图缓存：键是 (半径, 填充, 描边, 边框宽, 背景)，四种角共用一次渲染。
_CORNER_CACHE: Dict[Tuple, Any] = {}


def corner_photos(radius: float, fill: Any, outline: Any, border: int, bg: Any) -> Optional[Dict[str, Any]]:
    """返回四个角的 ``PhotoImage``（tl / tr / bl / br），圆角外填 ``bg`` 色。"""
    if not _HAS_PIL:
        return None

    r = max(1, int(round(radius)))
    b = max(0, int(round(border)))
    key = (r, str(fill or ""), str(outline or ""), b, str(bg or ""))
    photos = _CORNER_CACHE.get(key)
    if photos is not None:
        return photos

    if len(_CORNER_CACHE) > _CACHE_LIMIT:
        _CORNER_CACHE.clear()

    shape = _draw_shape(2 * r, 2 * r, r, fill, outline, b, bg)
    scale = SCALE
    boxes = {"tl": (0, 0, r, r), "tr": (r, 0, 2 * r, r), "bl": (0, r, r, 2 * r), "br": (r, r, 2 * r, 2 * r)}
    photos = {}
    for name, box in boxes.items():
        crop = shape.crop(tuple(value * scale for value in box))
        photos[name] = ImageTk.PhotoImage(crop.resize((r, r), Image.BOX))
    _CORNER_CACHE[key] = photos
    return photos


_PART_CACHE: Dict[Tuple, Any] = {}


def part_photo(
        width: float,
        height: float,
        radius: float,
        fill: Any,
        outline: Any,
        border: float,
        part: str,
        *,
        full_height: Optional[float] = None,
) -> Tuple[Optional[Tuple], Any]:
    """3-slice / 9-slice 用的小图：``part`` 取 left / right / tl / tr / bl / br。

    - ``left`` / ``right``：宽 ``radius``、高 ``full_height`` 的端头（含上下两条弧）。
    - ``tl`` 等：``radius × radius`` 的角图。
    """
    if not _HAS_PIL:
        return None, None

    r = max(1, int(round(radius)))
    b = max(0, int(round(border)))
    key = (r, int(round(height)), int(round(full_height or 0)), str(fill or ""), str(outline or ""), b, part)
    photo = _PART_CACHE.get(key)
    if photo is not None:
        return key, photo

    if len(_PART_CACHE) > _CACHE_LIMIT:
        _PART_CACHE.clear()

    scale = SCALE
    if part in ("left", "right"):
        total_h = max(2 * r + 1, int(round(full_height or height)))
        image = _draw_shape(2 * r, total_h, r, fill, outline, b)
        if part == "left":
            crop = image.crop((0, 0, r * scale, total_h * scale))
        else:
            crop = image.crop((r * scale, 0, 2 * r * scale, total_h * scale))
        target = (r, total_h)
    else:
        image = _draw_shape(2 * r, 2 * r, r, fill, outline, b)
        boxes = {"tl": (0, 0, r, r), "tr": (r, 0, 2 * r, r), "bl": (0, r, r, 2 * r), "br": (r, r, 2 * r, 2 * r)}
        box = boxes.get(part, boxes["tl"])
        crop = image.crop(tuple(v * scale for v in box))
        target = (r, r)

    photo = ImageTk.PhotoImage(crop.resize(target, Image.BOX))
    _PART_CACHE[key] = photo
    return key, photo



def rect_photo(
        width: float,
        height: float,
        corner_radius: float,
        border_width: float,
        fill: Any,
        outline: Any,
) -> Tuple[Optional[Tuple], Any]:
    """返回 ``(缓存键, PhotoImage)``；没有 Pillow 时返回 ``(None, None)``。"""
    if not _HAS_PIL:
        return None, None

    width = max(1, int(round(width)))
    height = max(1, int(round(height)))
    radius = max(0, int(round(corner_radius)))
    border = max(0, int(round(border_width)))
    key = (width, height, radius, border, str(fill or "#000000"), str(outline or ""))
    photo = _PHOTOS.get(key)
    if photo is not None:
        return key, photo

    if len(_PHOTOS) > _CACHE_LIMIT:
        _PHOTOS.clear()

    scale = _scale_for(width, height)
    w, h, r, b = width * scale, height * scale, radius * scale, border * scale
    image = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    # ``transparent`` 的控件（Collapsible 标题栏等）要让下层透出来，
    # 不能按黑色实心画，否则标题栏会变成一条黑条。
    if str(fill or "").strip().lower() in ("transparent", "none", ""):
        fill_rgba = (0, 0, 0, 0)
    else:
        fill_rgba = _rgb(fill) + (255,)
    if b > 0 and outline:
        # 先画整块描边色，再挖出内圈填充色：边框厚度就是两层的半径 / 内缩差。
        draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=_rgb(outline))
        inner_radius = max(0, r - b)
        draw.rounded_rectangle((b, b, w - 1 - b, h - 1 - b), radius=inner_radius, fill=fill_rgba)
    else:
        draw.rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=fill_rgba)

    photo = ImageTk.PhotoImage(image.resize((width, height), Image.BOX))
    _PHOTOS[key] = photo
    return key, photo
