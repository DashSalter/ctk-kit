"""形状：圆 / 方 / 三角等矢量图形，可调尺寸、填充色和描边。

绘制方式和 :class:`Badge` 的圆点一致：Pillow 在 4 倍画布上画好再交给
``CTkImage`` 缩回逻辑尺寸，边缘带抗锯齿过渡，放大看没有阶梯。
"""

from __future__ import annotations

import math
import os
import tkinter as tk
from functools import lru_cache
from typing import Any, Optional

import customtkinter as ctk
from PIL import Image, ImageChops, ImageDraw, ImageFont

from . import tokens as T
from .paint import cached
from .sugar import Bindable

__all__ = ["Shape", "SHAPES"]

#: 支持的形状；顺序也是示例页里小样的排列顺序。
SHAPES = ("circle", "square", "triangle", "diamond", "hexagon", "star")

#: 背景图超采样倍数：4 倍画、缩回逻辑尺寸，斜边和圆边才平滑。
_SCALE = 4

#: 中间文字的字体；优先中文可用的系统字体。
_FONT_CANDIDATES = (
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\segoeui.ttf",
    "/System/Library/Fonts/PingFang.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)

#: 语义名到颜色令牌（和 Badge 保持一致）。
_COLOR_TOKENS = {
    "accent": T.COLOR_ACCENT,
    "primary": T.COLOR_ACCENT,
    "success": T.COLOR_SUCCESS,
    "warning": T.COLOR_WARNING,
    "danger": T.COLOR_DANGER,
    "error": T.COLOR_DANGER,
    "info": T.COLOR_ACCENT,
    "neutral": T.COLOR_MUTED,
}


def _resolve_color(color: Any) -> str:
    """语义名 / 单色 / 色对，统一成单色。"""
    if isinstance(color, (tuple, list)):
        return str(color[-1]) if color else "#000000"
    token = _COLOR_TOKENS.get(color)
    if token is not None:
        return token
    return str(color)


def _check_shape(shape: str) -> str:
    """校验形状名；写错时直接报错，避免静默画成默认圆。"""
    name = str(shape).strip().lower()
    if name not in SHAPES:
        raise ValueError(f"不支持的形状 {shape!r}，可选：{', '.join(SHAPES)}")
    return name


def _polygon_points(
    kind: str, left: float, top: float, right: float, bottom: float
) -> list[tuple[float, float]]:
    """按外接方框生成顶点；圆不在这里处理。"""
    cx = (left + right) / 2
    cy = (top + bottom) / 2
    radius = (right - left) / 2

    if kind == "square":
        return [(left, top), (right, top), (right, bottom), (left, bottom)]
    if kind == "triangle":
        return [(cx, top), (right, bottom), (left, bottom)]
    if kind == "diamond":
        return [(cx, top), (right, cy), (cx, bottom), (left, cy)]
    if kind == "hexagon":
        return [
            (
                cx + radius * math.cos(math.radians(-90 + 60 * index)),
                cy + radius * math.sin(math.radians(-90 + 60 * index)),
            )
            for index in range(6)
        ]
    if kind == "star":
        points = []
        for index in range(10):
            angle = math.radians(-90 + 36 * index)
            arm = radius if index % 2 == 0 else radius * 0.45
            points.append((cx + arm * math.cos(angle), cy + arm * math.sin(angle)))
        return points

    raise ValueError(f"不支持的形状 {kind!r}")


@lru_cache(maxsize=1)
def _font_path() -> Optional[str]:
    """找一个能显示中文的字体文件；没有就退回 Pillow 内置字体。"""
    for path in _FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    return None


@lru_cache(maxsize=32)
def _font(pixel: int) -> Any:
    """按像素字号取字体对象；同一字号复用。"""
    path = _font_path()
    if path is not None:
        try:
            return ImageFont.truetype(path, pixel)
        except OSError:
            pass
    return ImageFont.load_default()


@cached
def _shape_image(
    kind: str,
    size: int,
    fill: str,
    border_width: int,
    border_color: str,
    hole_size: int,
    text: str,
    text_color: str,
    text_size: int,
    text_offset: int,
) -> Image.Image:
    """画一张形状图（4 倍尺寸，交给 ``CTkImage`` 缩回逻辑尺寸）。"""
    pixel = max(4, int(size)) * _SCALE
    image = Image.new("RGBA", (pixel, pixel), (0, 0, 0, 0))
    pen = ImageDraw.Draw(image)

    # 留 1px 逻辑边距，圆角 / 尖角的抗锯齿过渡不会被图片边界裁掉
    pad = _SCALE
    left, top = pad, pad
    right, bottom = pixel - 1 - pad, pixel - 1 - pad
    border = max(0, int(border_width)) * _SCALE
    border = min(border, (right - left) // 2)

    if kind == "circle":
        if border > 0:
            pen.ellipse((left, top, right, bottom), fill=border_color)
            inner = (left + border, top + border, right - border, bottom - border)
            if inner[2] > inner[0] and inner[3] > inner[1]:
                pen.ellipse(inner, fill=fill)
        else:
            pen.ellipse((left, top, right, bottom), fill=fill)
    else:
        points = _polygon_points(kind, left, top, right, bottom)
        pen.polygon(points, fill=fill)
        if border > 0:
            # 沿边界画一条 2 倍粗的线，再用形状本身做遮罩裁掉外侧一半，
            # 结果就是完全贴在内侧、粗细均匀、带尖角描边的边框。
            stroke = Image.new("RGBA", (pixel, pixel), (0, 0, 0, 0))
            ImageDraw.Draw(stroke).line(
                points + [points[0]],
                fill=border_color,
                width=border * 2,
                joint="curve",
            )
            mask = Image.new("L", (pixel, pixel), 0)
            ImageDraw.Draw(mask).polygon(points, fill=255)
            stroke.putalpha(ImageChops.multiply(stroke.getchannel("A"), mask))
            image.alpha_composite(stroke)

    # 镂空：用同一形状在中间挖掉一块，透明度清 0，圆环 / 方环都靠它。
    hole = max(0, int(hole_size))
    if hole > 0:
        hole_px = min(hole * _SCALE, (right - left) - 2 * border - 2)
        if hole_px > 0:
            half = hole_px / 2
            cx = (left + right) / 2
            cy = (top + bottom) / 2
            mask = Image.new("L", (pixel, pixel), 0)
            hole_pen = ImageDraw.Draw(mask)
            if kind == "circle":
                hole_pen.ellipse((cx - half, cy - half, cx + half, cy + half), fill=255)
            else:
                hole_pen.polygon(
                    _polygon_points(kind, cx - half, cy - half, cx + half, cy + half),
                    fill=255,
                )
            image.putalpha(ImageChops.subtract(image.getchannel("A"), mask))

    # 中间文字：直接画进图里，和形状共用同一套抗锯齿，不需要额外的背景色。
    if text:
        if text_size:
            font_pixel = max(6, int(text_size)) * _SCALE
        else:
            # 字号只跟形状整体大小走，不受镂空影响；text_offset 是在这个
            # 自动字号上的偏移，形状变大时文字跟着变大。
            font_pixel = max(6, int(round(size * 0.45 + text_offset))) * _SCALE
        pen.text(
            ((left + right) / 2, (top + bottom) / 2),
            str(text),
            font=_font(font_pixel),
            fill=text_color,
            anchor="mm",
        )

    return image


class Shape(Bindable, ctk.CTkFrame):
    """一个可改尺寸、填充色和描边的矢量形状。

    参数:
        master: 父容器。
        shape: ``circle``（默认）/ ``square`` / ``triangle`` / ``diamond`` /
            ``hexagon`` / ``star``，也接受 ``SHAPES`` 里的任意名字。
        size: 外接方框边长（逻辑像素），默认 24。
        color: 语义名（``accent`` / ``success`` / ``warning`` / ``danger`` /
            ``info`` / ``neutral``）、单色或色对；默认 ``accent``。
        border_width: 描边宽度（逻辑像素），默认 0（不描边）。
        border_color: 描边颜色，默认 :data:`tokens.COLOR_BORDER_INPUT`。
        hole_size: 中间镂空的大小（逻辑像素），0 表示实心；填满就是一个圆环 / 方环。
        text: 中间的文字，数字 / 字母 / 中文都行，默认空字符串（不显示）。
        text_color: 文字颜色，默认 :data:`tokens.COLOR_TEXT`。
        text_size: 文字字号（逻辑像素），0 表示按形状大小自动估算。
        text_offset: 自动字号的偏移（逻辑像素），正数变大、负数变小。
        **kwargs: 透传给外层 ``CTkFrame``。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        shape: str = "circle",
        size: int = 24,
        color: Any = "accent",
        border_width: int = 0,
        border_color: Optional[Any] = None,
        hole_size: int = 0,
        text: str = "",
        text_color: Optional[Any] = None,
        text_size: int = 0,
        text_offset: int = 0,
        **kwargs: Any,
    ) -> None:
        """建形状控件；所有参数都可以之后用 ``set_*`` 动态修改。"""
        self._shape = _check_shape(shape)
        self._size = max(4, int(size))
        self._fill = _resolve_color(color)
        # 名字避开 CTkFrame 自己的 _border_width / _border_color / _text，
        # 否则 super().__init__ 会把形状的参数覆盖成外框的默认值。
        self._shape_border_width = max(0, int(border_width))
        self._shape_border_color = _resolve_color(
            T.COLOR_BORDER_INPUT if border_color is None else border_color
        )
        self._shape_hole_size = max(0, int(hole_size))
        self._shape_text = str(text or "")
        self._shape_text_color = _resolve_color(
            T.COLOR_TEXT if text_color is None else text_color
        )
        self._shape_text_size = max(0, int(text_size))
        self._shape_text_offset = int(text_offset)

        kwargs.pop("fg_color", None)
        kwargs.setdefault("width", self._size)
        kwargs.setdefault("height", self._size)
        super().__init__(master, fg_color="transparent", **kwargs)

        self._label = ctk.CTkLabel(
            self,
            text="",
            image=self._image(),
            fg_color="transparent",
            width=self._size,
            height=self._size,
        )
        self._label.place(x=0, y=0, relwidth=1, relheight=1)

    # ---- 动态修改 ----
    def set_shape(self, shape: str) -> "Shape":
        """换形状。"""
        self._shape = _check_shape(shape)
        self._apply()
        return self

    def set_size(self, size: int) -> "Shape":
        """改外接方框边长（逻辑像素）。"""
        self._size = max(4, int(size))
        self._apply()
        self.configure(width=self._size, height=self._size)
        return self

    def set_color(self, color: Any) -> "Shape":
        """改填充色。"""
        self._fill = _resolve_color(color)
        self._apply()
        return self

    def set_border_width(self, width: int) -> "Shape":
        """改描边宽度；0 表示不描边。"""
        self._shape_border_width = max(0, int(width))
        self._apply()
        return self

    def set_border_color(self, color: Any) -> "Shape":
        """改描边颜色。"""
        self._shape_border_color = _resolve_color(color)
        self._apply()
        return self

    def set_hole_size(self, size: int) -> "Shape":
        """改中间镂空的大小；0 表示实心。"""
        self._shape_hole_size = max(0, int(size))
        self._apply()
        return self

    def set_text(self, text: Any) -> "Shape":
        """改中间的文字；传空字符串就不显示。"""
        self._shape_text = str(text or "")
        self._apply()
        return self

    def set_text_color(self, color: Any) -> "Shape":
        """改中间文字的颜色。"""
        self._shape_text_color = _resolve_color(color)
        self._apply()
        return self

    def set_text_size(self, size: int) -> "Shape":
        """改中间文字的字号；0 表示自动。"""
        self._shape_text_size = max(0, int(size))
        self._apply()
        return self

    def set_text_offset(self, offset: int) -> "Shape":
        """在自动字号上加减偏移；形状变大时文字跟着变大。"""
        self._shape_text_offset = int(offset)
        self._apply()
        return self

    # ---- 读取 ----
    def get_shape(self) -> str:
        """当前形状名。"""
        return self._shape

    def get_size(self) -> int:
        """当前边长（逻辑像素）。"""
        return self._size

    def get_color(self) -> str:
        """当前填充色（hex）。"""
        return self._fill

    def get_border_width(self) -> int:
        """当前描边宽度。"""
        return self._shape_border_width

    def get_border_color(self) -> str:
        """当前描边颜色（hex）。"""
        return self._shape_border_color

    def get_hole_size(self) -> int:
        """当前镂空大小（逻辑像素）。"""
        return self._shape_hole_size

    def get_text(self) -> str:
        """当前中间文字。"""
        return self._shape_text

    def get_text_color(self) -> str:
        """当前文字颜色（hex）。"""
        return self._shape_text_color

    def get_text_size(self) -> int:
        """当前文字字号；0 表示自动。"""
        return self._shape_text_size

    def get_text_offset(self) -> int:
        """当前自动字号的偏移。"""
        return self._shape_text_offset

    # ---- 内部 ----
    def configure(self, **kwargs: Any) -> Any:
        """``shape`` / ``size`` / ``color`` 等参数转发给对应的 ``set_*``。"""
        if "shape" in kwargs:
            self.set_shape(kwargs.pop("shape"))
        if "size" in kwargs:
            self.set_size(kwargs.pop("size"))
        if "color" in kwargs:
            self.set_color(kwargs.pop("color"))
        if "fill" in kwargs:
            self.set_color(kwargs.pop("fill"))
        if "border_width" in kwargs:
            self.set_border_width(kwargs.pop("border_width"))
        if "border_color" in kwargs:
            self.set_border_color(kwargs.pop("border_color"))
        if "hole_size" in kwargs:
            self.set_hole_size(kwargs.pop("hole_size"))
        if "text" in kwargs:
            self.set_text(kwargs.pop("text"))
        if "text_color" in kwargs:
            self.set_text_color(kwargs.pop("text_color"))
        if "text_size" in kwargs:
            self.set_text_size(kwargs.pop("text_size"))
        if "text_offset" in kwargs:
            self.set_text_offset(kwargs.pop("text_offset"))
        return super().configure(**kwargs)

    def _apply(self) -> None:
        """按当前参数重画图片。"""
        self._label.configure(
            image=self._image(),
            width=self._size,
            height=self._size,
        )

    def _image(self) -> ctk.CTkImage:
        """生成当前形状的 ``CTkImage``；内部图片按 4 倍渲染后由它缩放。"""
        image = _shape_image(
            self._shape,
            self._size,
            self._fill,
            self._shape_border_width,
            self._shape_border_color,
            self._shape_hole_size,
            self._shape_text,
            self._shape_text_color,
            self._shape_text_size,
            self._shape_text_offset,
        )
        return ctk.CTkImage(
            light_image=image,
            dark_image=image.copy(),
            size=(self._size, self._size),
        )
