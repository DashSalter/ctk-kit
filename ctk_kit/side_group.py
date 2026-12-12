"""按钮组：一组互斥选项，竖排或横排；选中项淡底高亮，主色细条标出位置。

``values`` 可为字典（键显示、``get()`` 返回对应值），规则同 :class:`ctk_kit.Segmented`。
"""

from __future__ import annotations

import contextlib
import time
import tkinter as tk
from collections.abc import Mapping
from typing import Any, Callable, Optional, Sequence

import customtkinter as ctk

from . import tokens as T
from .chain import Chainable
from .fonts import get_font, measure_text
from .paint import cached, rounded_rect_image
from .sugar import Enablable
from .theme import color_of, parent_bg

try:  # Pillow 是可选依赖：有它才画得出抗锯齿的细条
    from PIL import Image, ImageDraw, ImageTk

    _HAS_PIL = True
except Exception:  # noqa: BLE001
    _HAS_PIL = False

__all__ = ["SideGroup"]

#: 切换回调：收到控件本身，用 ``get()`` / ``get_label()`` 取值。
SideCommand = Optional[Callable[["SideGroup"], None]]

#: 细条滑动的时长（毫秒）与帧间隔。
_SLIDE_MS = 180
_STEP_MS = 16
#: 主色指示条的厚度（逻辑像素）和相对项长边（行高 / 列宽）的比例。
_BAR_WIDTH = 4
_BAR_RATIO = 0.66
#: 容器内边距与项间距（逻辑像素）。
_PAD = 4
_GAP = 2
#: 竖排默认总宽；横排每项的最小宽度与文字左右留白。
_DEFAULT_WIDTH = 168
_HORIZONTAL_MIN_ITEM = 52
_HORIZONTAL_TEXT_PAD = 14
#: 图标与文字之间的间距（逻辑像素）。
_ICON_GAP = 6
#: 默认行高：横排压矮一档，不再占那么高。
_VERTICAL_ITEM_H = 32
_HORIZONTAL_ITEM_H = 30


def _split_choices(
    values: Sequence[Any] | Mapping[str, Any],
) -> tuple[list[str], Optional[dict[str, Any]]]:
    """把列表或字典统一成「显示文字列 + 可选取值映射」。"""
    if isinstance(values, Mapping):
        mapping = {str(key): value for key, value in values.items()}
        return list(mapping), mapping
    return [str(value) for value in values], None


class SideGroup(Chainable, Enablable, ctk.CTkFrame):
    """一组互斥选项，按竖排或横排摆放；选中项淡灰高亮，主色细条标出位置。

    参数:
        master: 父容器。
        values: 每项文字；传字典时键是文字、值是 ``get()`` 的返回值。
        value: 初始选中项（文字或字典里的值）；不传选第一项。
        command: 切换回调，参数是控件本身。
        allow_empty: ``True`` 时初始不选中任何项（配合 :meth:`clear` 使用），
            默认 ``False``，选第一项。
        orientation: ``"vertical"``（默认，细条在左）或
            ``"horizontal"``（细条在底部、文字居中）。
        width: 整体宽度（像素）。竖排默认 168，横排按项数算（每项约 96px）。
        item_height: 竖排是每项高度（默认 32），横排是整组行高（默认 30）。
        height: 整体高度（像素）；传了就均分给每项，不传按 ``item_height`` 算。
        font: 字体规格，默认 :data:`tokens.FONT_BODY`。
        images: 图标名列表，见 :func:`ctk_kit.icons.icon_names`；图标显示在
            文字左边，长度必须和项数一致。
        icon_size: 图标边长（逻辑像素），默认 15。
        **kwargs: 透传给外层 ``CTkFrame``。
    """

    def __init__(
        self,
        master: tk.Misc,
        values: Sequence[Any] | Mapping[str, Any] = (),
        *,
        value: Any = None,
        command: SideCommand = None,
        allow_empty: bool = False,
        orientation: str = "vertical",
        width: Optional[int] = None,
        item_height: Optional[int] = None,
        height: Optional[int] = None,
        font: T.FontSpec = T.FONT_BODY,
        images: Optional[Sequence[str]] = None,
        icon_size: int = 15,
        **kwargs: Any,
    ) -> None:
        labels, mapping = _split_choices(values)
        if orientation not in ("vertical", "horizontal"):
            raise ValueError(
                f"orientation 只能是 'vertical' 或 'horizontal'，收到 {orientation!r}"
            )
        self._image_names = [str(name) for name in images] if images else []
        if self._image_names and len(self._image_names) != len(labels):
            raise ValueError(
                f"images 的长度必须和 values 一致：{len(self._image_names)} != {len(labels)}"
            )
        self._icon_size = max(8, int(icon_size))
        self._icon_images: list[ctk.CTkImage] = []
        if self._image_names:
            from .icons import icon

            self._icon_images = [icon(name, self._icon_size) for name in self._image_names]
        self._labels = labels
        self._map = mapping
        self._command = command
        self._font = get_font(font)
        self._horizontal = orientation == "horizontal"
        self._count = max(1, len(labels))
        self._index = 0 if labels and not allow_empty else -1
        self._hover = -1
        self._enabled = True
        # 动画用的浮点索引：切换过程中落在两项之间
        self._progress = float(self._index) if self._index >= 0 else 0.0
        self._anim_job: Optional[str] = None
        self._anim_from = self._progress
        self._anim_to = self._progress
        self._anim_started = 0.0

        self._pad = _PAD
        self._gap = _GAP
        default_h = _HORIZONTAL_ITEM_H if self._horizontal else _VERTICAL_ITEM_H
        self._item_h = max(20, int(default_h if item_height is None else item_height))
        if width is not None:
            total_w = max(80, int(width))
        elif self._horizontal:
            # 横排按最长的文字算每项宽度，别让选项之间空出大片空隙
            widest = max(
                (measure_text(label, self._font) for label in labels), default=0
            )
            icon_extra = self._icon_size + _ICON_GAP if self._image_names else 0
            per_item = max(
                _HORIZONTAL_MIN_ITEM,
                widest + icon_extra + 2 * _HORIZONTAL_TEXT_PAD,
            )
            total_w = (
                self._pad * 2
                + per_item * self._count
                + self._gap * (self._count - 1)
            )
        else:
            total_w = _DEFAULT_WIDTH
        if height is not None:
            # 给了整体高度：竖排把剩余空间均分给每一项
            total_h = max(40, int(height))
            if self._horizontal:
                self._item_h = max(20, total_h - self._pad * 2)
            else:
                self._item_h = max(
                    20,
                    (
                        total_h
                        - self._pad * 2
                        - self._gap * (self._count - 1)
                    )
                    // self._count,
                )
        elif self._horizontal:
            total_h = self._pad * 2 + self._item_h
        else:
            total_h = (
                self._pad * 2
                + self._item_h * self._count
                + self._gap * (self._count - 1)
            )

        kwargs.setdefault("fg_color", "transparent")
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, width=total_w, height=total_h, **kwargs)
        # 子控件是 place 上去的，别让 canvas 反向撑大容器
        self.pack_propagate(False)

        self._canvas = tk.Canvas(
            self,
            highlightthickness=0,
            borderwidth=0,
            bg=parent_bg(master),
        )
        self._canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._canvas.bind("<Button-1>", self._on_click)
        self._canvas.bind("<Motion>", self._on_motion)
        self._canvas.bind("<Leave>", self._on_leave)
        self._canvas.bind("<Configure>", self._on_configure)

        # 布局缓存：尺寸变了才重建图元，动画时只移动
        self._size = (0, 0)
        self._pad_px = self._pad
        self._gap_px = self._gap
        self._item_w_px = float(total_w)
        self._item_h_px = float(self._item_h)
        self._pill_w_px = total_w
        self._pill_h_px = self._item_h
        self._bar_w = _BAR_WIDTH
        self._bar_h = _BAR_WIDTH
        self._pill_item: Optional[int] = None
        self._hover_item: Optional[int] = None
        self._bar_item: Optional[int] = None
        self._photos: list[Any] = []
        self._texts: list[int] = []
        self._icons: list[int] = []
        self._icon_photos: list[Any] = []
        self._icon_px = 0
        self._icon_gap = 0
        self._text_widths: list[int] = []

        if value is not None:
            found = self._index_of(value)
            if found >= 0:
                self._index = found
                self._progress = float(found)

        self._layout()

    # ---- 公共 API ----
    def get(self) -> Any:
        """当前选中项的取值；没有项时返回空字符串。"""
        if 0 <= self._index < len(self._labels):
            label = self._labels[self._index]
            return self._map[label] if self._map is not None else label
        return ""

    def get_label(self) -> str:
        """当前选中项显示的文字；没有项时返回空字符串。"""
        if 0 <= self._index < len(self._labels):
            return self._labels[self._index]
        return ""

    def set(self, value: Any) -> None:
        """选中取值（或文字）为 ``value`` 的项，并触发 ``command``。"""
        index = self._index_of(value)
        if index < 0 or index == self._index:
            return
        self._index = index
        self._animate_to(float(index))
        if self._command is not None:
            self._command(self)

    def clear(self) -> None:
        """取消选中，回到没有高亮的状态（``allow_empty=True`` 时用）。"""
        if self._index < 0:
            return
        self._cancel_anim()
        self._index = -1
        self._progress = 0.0
        self._paint()

    def _index_of(self, value: Any) -> int:
        """按取值或显示文字找项号，找不到返回 -1。"""
        if self._map is not None:
            for index, label in enumerate(self._labels):
                if self._map[label] == value:
                    return index
        try:
            return self._labels.index(str(value))
        except ValueError:
            return -1

    def _apply_enabled(self, enabled: bool) -> None:
        """禁用时点击无反应，细条和文字一起变灰。"""
        self._enabled = bool(enabled)
        self._size = (0, 0)  # 强制按新配色重建图元
        self._layout()

    def apply_theme(self) -> None:
        """按当前令牌重刷底色、细条和文字（运行时换色后调用）。"""
        if not self._canvas.winfo_exists():
            return
        try:
            self._canvas.configure(bg=parent_bg(self.master))
        except tk.TclError:
            return
        self._size = (0, 0)
        self._layout()

    # ---- 布局 ----
    def _on_configure(self, _event: tk.Event) -> None:
        self._layout()

    def _layout(self) -> None:
        """按 canvas 实际尺寸重排细条和文字。"""
        canvas = self._canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width <= 1 or height <= 1:
            return
        if (width, height) == self._size:
            return
        self._size = (width, height)

        scale = self._get_widget_scaling()
        pad = max(1, round(self._pad * scale))
        gap = max(0, round(self._gap * scale))
        self._pad_px = pad
        self._gap_px = gap

        if self._horizontal:
            item_w = (width - 2 * pad - gap * (self._count - 1)) / self._count
            item_h = height - 2 * pad
        else:
            item_w = width - 2 * pad
            item_h = (height - 2 * pad - gap * (self._count - 1)) / self._count
        self._item_w_px = item_w
        self._item_h_px = item_h
        self._pill_w_px = max(1, int(round(item_w)))
        self._pill_h_px = max(1, int(round(item_h)))

        thickness = max(2, round(_BAR_WIDTH * scale))
        if self._horizontal:
            self._bar_w = max(8, round(item_w * _BAR_RATIO))
            self._bar_h = thickness
        else:
            self._bar_w = thickness
            self._bar_h = max(8, round(item_h * _BAR_RATIO))

        canvas.delete("all")
        self._photos = []
        radius = min(
            max(1, round((T.RADIUS_SMALL + 1) * scale)),
            min(self._pill_w_px, self._pill_h_px) // 2,
        )
        self._pill_item = self._make_shape(
            self._pill_w_px, self._pill_h_px, radius, self._selected_color()
        )
        self._hover_item = self._make_shape(
            self._pill_w_px, self._pill_h_px, radius, self._hover_color(), hidden=True
        )
        self._bar_item = self._make_shape(
            self._bar_w,
            self._bar_h,
            max(1, min(self._bar_w, self._bar_h) // 2),
            self._accent_color(),
        )

        text_x = pad + max(10, round(18 * scale))
        anchor = "center" if self._horizontal else "w"
        self._text_widths = [
            measure_text(label, self._font) for label in self._labels
        ]
        self._texts = [
            canvas.create_text(
                text_x,
                0,
                anchor=anchor,
                text=label,
                font=self._font,
                fill=self._text_color(index),
            )
            for index, label in enumerate(self._labels)
        ]
        self._icon_px = max(0, round(self._icon_size * scale))
        self._icon_gap = max(0, round(_ICON_GAP * scale))
        self._icons = []
        self._icon_photos = []
        if self._icon_images:
            appearance = self._get_appearance_mode()
            for image in self._icon_images:
                photo = image.create_scaled_photo_image(scale, appearance)
                self._icon_photos.append(photo)
                self._icons.append(
                    canvas.create_image(0, 0, anchor="center", image=photo)
                )
        self._paint()

    def _make_shape(
        self,
        width: int,
        height: int,
        radius: int,
        color: str,
        *,
        hidden: bool = False,
    ) -> int:
        """建一块高亮 / 细条图元；有 Pillow 用抗锯齿圆角图，没有就用方块。"""
        canvas = self._canvas
        width, height = max(1, width), max(1, height)
        if _HAS_PIL:
            photo = ImageTk.PhotoImage(rounded_rect_image(width, height, radius, color))
            self._photos.append(photo)
            item = canvas.create_image(0, 0, anchor="nw", image=photo)
        else:
            item = canvas.create_rectangle(
                0, 0, width, height, fill=color, outline="", width=0
            )
        if hidden:
            canvas.itemconfigure(item, state="hidden")
        return item

    def _place_shape(
        self, item: Optional[int], x: float, y: float, width: int, height: int
    ) -> None:
        """移动一块图元：图片按左上角，方块按两条对角点。"""
        if item is None:
            return
        if _HAS_PIL:
            self._canvas.coords(item, x, y)
        else:
            self._canvas.coords(item, x, y, x + width, y + height)

    def _paint(self) -> None:
        """按当前选中 / 悬停状态摆好高亮块、细条和文字。"""
        if self._pill_item is None:
            return
        canvas = self._canvas
        # 没有选中项（allow_empty + clear）时，高亮块和细条都藏起来
        state = "normal" if self._index >= 0 else "hidden"
        canvas.itemconfigure(self._pill_item, state=state)
        canvas.itemconfigure(self._bar_item, state=state)
        pad, gap = self._pad_px, self._gap_px
        item_w, item_h = self._item_w_px, self._item_h_px
        text_x = self._text_x()
        text_shift = self._icon_px + self._icon_gap if self._icons else 0

        if self._horizontal:
            x = pad + self._progress * (item_w + gap)
            y = pad
            self._place_shape(
                self._pill_item, x, y, self._pill_w_px, self._pill_h_px
            )
            self._place_shape(
                self._bar_item,
                x + (item_w - self._bar_w) / 2,
                y + item_h - self._bar_h - max(1, round(self._get_widget_scaling())),
                self._bar_w,
                self._bar_h,
            )
            hover_x = pad + self._hover * (item_w + gap) if self._hover >= 0 else 0.0
            centers = [
                pad + index * (item_w + gap) + item_w / 2
                for index in range(len(self._labels))
            ]
            positions = [
                (center + text_shift / 2, pad + item_h / 2) for center in centers
            ]
            icon_positions = [
                (
                    center
                    - (text_shift + self._text_widths[index]) / 2
                    + self._icon_px / 2,
                    pad + item_h / 2,
                )
                for index, center in enumerate(centers)
            ]
        else:
            x = pad
            y = pad + self._progress * (item_h + gap)
            self._place_shape(
                self._pill_item, x, y, self._pill_w_px, self._pill_h_px
            )
            self._place_shape(
                self._bar_item,
                x + max(2, round(6 * self._get_widget_scaling())),
                y + (item_h - self._bar_h) / 2,
                self._bar_w,
                self._bar_h,
            )
            hover_x = 0.0
            positions = [
                (
                    text_x + text_shift,
                    pad + index * (item_h + gap) + item_h / 2,
                )
                for index in range(len(self._labels))
            ]
            icon_positions = [
                (
                    text_x + self._icon_px / 2,
                    pad + index * (item_h + gap) + item_h / 2,
                )
                for index in range(len(self._labels))
            ]

        if self._enabled and 0 <= self._hover < len(self._labels) and self._hover != self._index:
            if self._horizontal:
                hover_y = pad
            else:
                hover_y = pad + self._hover * (item_h + gap)
                hover_x = pad
            self._place_shape(
                self._hover_item, hover_x, hover_y, self._pill_w_px, self._pill_h_px
            )
            canvas.itemconfigure(self._hover_item, state="normal")
            canvas.tag_lower(self._hover_item, self._pill_item)
        else:
            canvas.itemconfigure(self._hover_item, state="hidden")

        for index, item in enumerate(self._texts):
            canvas.coords(item, *positions[index])
            canvas.itemconfigure(item, fill=self._text_color(index))
        for index, item in enumerate(self._icons):
            canvas.coords(item, *icon_positions[index])

        canvas.configure(cursor="hand2" if self._enabled else "")

    def _text_x(self) -> float:
        """竖排时文字左边距（和指示条留出距离）。"""
        return self._pad_px + max(10, round(18 * self._get_widget_scaling()))

    def _selected_color(self) -> str:
        """选中项底色：淡灰，比卡片亮一档；禁用时压回输入框底。"""
        return color_of(T.COLOR_INPUT if not self._enabled else T.COLOR_SOFT_HOVER)

    def _hover_color(self) -> str:
        """悬停底色：比选中态更淡一档。"""
        return color_of(T.COLOR_HOVER_FAINT)

    def _accent_color(self) -> str:
        return color_of(T.COLOR_BORDER_STRONG if not self._enabled else T.COLOR_ACCENT)

    def _text_color(self, index: int) -> str:
        """选中和悬停项用亮色，其余用柔和色；禁用整体压暗。"""
        if not self._enabled:
            return color_of(T.COLOR_FAINT)
        if index == self._index or index == self._hover:
            return color_of(T.COLOR_TEXT)
        return color_of(T.COLOR_TEXT_SOFT)

    # ---- 交互 ----
    def _index_at(self, coord: int) -> int:
        """横向坐标或纵向坐标落在哪一项，落空返回 -1。"""
        if not self._labels:
            return -1
        if self._horizontal:
            step = self._item_w_px + self._gap_px
        else:
            step = self._item_h_px + self._gap_px
        if step <= 0:
            return -1
        index = int((coord - self._pad_px) // step)
        if 0 <= index < len(self._labels):
            return index
        return -1

    def _on_click(self, event: tk.Event) -> None:
        if not self._enabled:
            return
        index = self._index_at(event.x if self._horizontal else event.y)
        if index < 0 or index == self._index:
            return
        self._index = index
        self._animate_to(float(index))
        if self._command is not None:
            self._command(self)

    def _on_motion(self, event: tk.Event) -> None:
        if not self._enabled:
            return
        index = self._index_at(event.x if self._horizontal else event.y)
        if index != self._hover:
            self._hover = index
            self._paint()

    def _on_leave(self, _event: tk.Event) -> None:
        if self._hover != -1:
            self._hover = -1
        self._paint()

    # ---- 动画 ----
    def _animate_to(self, target: float) -> None:
        """细条从当前位置滑到 ``target`` 项。"""
        self._anim_from = self._progress
        self._anim_to = target
        if abs(self._anim_from - target) < 0.001:
            self._progress = target
            self._cancel_anim()
            self._paint()
            return
        self._anim_started = time.perf_counter()
        if self._anim_job is None:
            self._anim_job = self.after(_STEP_MS, self._anim_step)

    def _anim_step(self) -> None:
        self._anim_job = None
        try:
            if not self.winfo_exists():
                return
        except tk.TclError:
            return
        elapsed = (time.perf_counter() - self._anim_started) * 1000
        ratio = min(1.0, elapsed / _SLIDE_MS)
        if ratio >= 1.0:
            self._progress = self._anim_to
            self._paint()
            return
        eased = 1.0 - (1.0 - ratio) ** 3
        self._progress = self._anim_from + (self._anim_to - self._anim_from) * eased
        self._paint()
        self._anim_job = self.after(_STEP_MS, self._anim_step)

    def _cancel_anim(self) -> None:
        if self._anim_job is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._anim_job)
            self._anim_job = None

    def destroy(self) -> None:
        self._cancel_anim()
        super().destroy()
