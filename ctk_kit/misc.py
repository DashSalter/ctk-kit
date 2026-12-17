"""杂项控件：多种样式的进度条与圆环进度。

用 Pillow 在 3 倍尺寸绘制后重采样缩小，边缘平滑（Tk canvas 不做抗锯齿）。
Pillow 为可选依赖，缺失时退回 canvas 硬边画法，功能照常。
"""

from __future__ import annotations

import contextlib
import math
import tkinter as tk
from typing import Optional

import customtkinter as ctk

from . import tokens as T
from .fonts import get_font
from .paint import linear_gradient
from .sugar import Valuable
from .theme import color_of, parent_bg
from .tooltip import _HoverTip

try:  # Pillow 是可选依赖
    from PIL import Image, ImageDraw, ImageTk

    _HAS_PIL = True
except Exception:  # noqa: BLE001
    _HAS_PIL = False

#: 超采样倍数：先画这么大再缩回去，边缘才有渐变过渡。
_SCALE = 3
#: 拖动圆点直径（逻辑像素），和 RangeSlider 的圆球保持一致。
_HANDLE = 16


def _shade(color: str, factor: float) -> str:
    """把 ``#rrggbb`` 整体压暗一点，用来画条纹的暗色斜线。"""
    try:
        value = color.lstrip("#")
        red, green, blue = (int(value[index : index + 2], 16) for index in (0, 2, 4))
    except (ValueError, AttributeError):
        return color
    return "#{:02x}{:02x}{:02x}".format(
        max(0, min(255, round(red * factor))),
        max(0, min(255, round(green * factor))),
        max(0, min(255, round(blue * factor))),
    )


class Progress(Valuable, ctk.CTkFrame):
    """进度条：连续 / 分格 / 带百分比 / 条纹 / 不确定态。

    整块为透明容器，左侧是条本身，右侧按需放百分比文字。
    """

    #: 默认取色令牌名，子类可覆盖（``SeekBar`` 用滑动条令牌）。
    #: 存令牌名而非色值，``theming`` 改别的令牌时不会按同色值误改。
    _default_fill_token = "COLOR_PROGRESS"
    _default_rail_token = "COLOR_PROGRESS_TRACK"

    def __init__(
        self,
        master: tk.Misc,
        *,
        value: float = 0.0,
        width: int = 340,
        height: int = 8,
        steps: int = 0,
        show_text: bool = False,
        striped: bool = False,
        color: Optional[str] = None,
        color2: Optional[str] = None,
        track: Optional[str] = None,
        radius: Optional[int] = None,
        handle: bool = False,
        on_change=None,
        hint: bool = False,
        full_color: Optional[str] = None,
    ) -> None:
        """创建进度条。

        参数:
            master: 父容器。
            value: 初始进度，0~1。
            width: 整行宽度（含右侧文字），默认 240。
            height: 条本身高度（px），默认 8；2~4 为细线样式。
            steps: 大于 0 时分格显示，格子数为该值。
            show_text: 右侧是否显示百分比文字。
            striped: ``True`` 时已完成部分画斜条纹。
            color: 已完成部分颜色，默认 ``COLOR_ACTIVE``。
            color2: 渐变终点色；给了就从 ``color`` 横向渐变到 ``color2``，
                不给则是纯色。运行中可用 :meth:`set_colors` 改。
            track: 轨道颜色，默认 ``COLOR_BORDER_STRONG``。
            radius: 两端圆角，默认 ``height / 2``（胶囊）；传 0 就是直角。
            handle: ``True`` 时在进度端画可拖动的圆点把手。
            on_change: 拖把手回调，参数为 0~1 的进度。
            hint: 悬停时浮出数值气泡，默认 ``False``。``handle=True`` 时在
                圆点与鼠标位置各显示一个，纯展示进度条在鼠标上方显示进度值。
            full_color: 100% 时的填充色；默认 ``None`` 表示满了也不换色。
        """
        super().__init__(master, fg_color="transparent", width=width)
        self._value = max(0.0, min(1.0, float(value)))
        # 动画中的显示值：绘制一律用它，指向 _value 时两者相等
        self._shown = self._value
        self._steps = max(0, int(steps))
        self._height = max(2, int(height))
        self._striped = bool(striped)
        self._fill = color_of(color or getattr(T, self._default_fill_token))
        self._fill2 = None if color2 is None else color_of(color2)
        self._rail = color_of(track or getattr(T, self._default_rail_token))
        self._fill_full = None if full_color is None else color_of(full_color)
        # 构造时传的颜色只存原值：默认色要在换令牌时重新求值
        self._fill_spec = color
        self._fill2_spec = color2
        self._rail_spec = track
        self._full_spec = full_color
        self._radius = radius
        self._handle = bool(handle)
        self._on_change = on_change
        self._hint = bool(hint)
        self._photo = None
        self._dragging = False
        self._hovering = False
        self._label: Optional[ctk.CTkLabel] = None
        self._tip_knob: Optional[_HoverTip] = None
        self._tip_mouse: Optional[_HoverTip] = None
        self._hover_x: Optional[int] = None
        self._hover_line: Optional[int] = None
        self._anim_job: Optional[str] = None
        self._anim_pos = 0.0
        self._value_job: Optional[str] = None

        # 有把手时上下多留一点空间，圆点才不会被切掉
        self._canvas_height = self._height + (16 if self._handle else 0)

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="x", expand=True)

        if show_text:
            self._label = ctk.CTkLabel(
                row,
                text="0%",
                width=46,
                anchor="e",
                font=get_font(T.FONT_SMALL),
                text_color=T.COLOR_MUTED,
                fg_color="transparent",
            )
            self._label.pack(side="right", padx=(8, 0))

        self._canvas = tk.Canvas(
            row,
            width=max(20, width - (54 if show_text else 0)),
            height=self._canvas_height,
            bg=parent_bg(row),
            highlightthickness=0,
            bd=0,
        )
        # 父容器把 Progress 拉宽时画布跟着铺满，默认宽度下表现不变
        self._canvas.pack(side="left", fill="x", expand=True)
        self._canvas.bind("<Configure>", lambda _e: self._render())
        if self._handle:
            self._canvas.bind("<Button-1>", self._on_drag)
            self._canvas.bind("<B1-Motion>", self._on_drag)
            self._canvas.bind("<ButtonRelease-1>", self._on_release)
            # 悬停高亮不依赖 hint：手移上去圆点中心就切高亮色
            self._canvas.bind("<Enter>", self._on_enter)
            self._canvas.bind("<Leave>", self._on_leave)
            self._canvas.configure(cursor="hand2")
        elif self._hint:
            # 纯展示进度条：不拖动，移出时收起气泡即可
            self._canvas.bind("<Leave>", self._on_leave)
        if self._hint:
            # 圆点一个浮层、鼠标位置一个浮层；纯展示条只保留一个
            self._tip_knob = _HoverTip(self._canvas)
            if self._handle:
                self._tip_mouse = _HoverTip(self._canvas)
            self._canvas.bind("<Motion>", self._on_hover)
            self._canvas.bind("<Destroy>", lambda _e: self._destroy_tips(), add="+")
        self._render()

    # ---- 读写 ----
    def get(self) -> float:
        """当前进度（0~1）。"""
        return self._value

    def set(self, value: float, animate: bool = True) -> None:
        """写入进度；会先夹到 0~1，默认用动画滑过去。

        参数:
            value: 目标进度，0~1。
            animate: ``False`` 时立刻跳到目标位置，不做过渡动画。
        """
        self._value = max(0.0, min(1.0, float(value)))
        if self._anim_job is not None:
            # 不确定态在跑：只记目标，退出不确定态时直接显示它
            self._shown = self._value
            return
        if not animate:
            self._cancel_value_anim()
            self._shown = self._value
            self._render()
            return
        self._start_value_anim()

    def set_colors(
        self,
        color: Optional[str] = None,
        color2: Optional[str] = None,
    ) -> None:
        """换填充色；``color2`` 给了就自动变成渐变，传 ``None`` 回到纯色。"""
        if color is not None:
            self._fill_spec = color
            self._fill = color_of(color)
        self._fill2_spec = color2
        self._fill2 = None if color2 is None else color_of(color2)
        self._render()

    # ---- 值动画 ----
    def _start_value_anim(self) -> None:
        """把显示值逐步逼近目标值；已经在跑就只更新目标。"""
        if self._value_job is None:
            self._step_value()

    def _step_value(self) -> None:
        """一帧：向目标值靠拢，足够近就落位并停表。"""
        self._value_job = None
        diff = self._value - self._shown
        if abs(diff) <= 0.002:
            self._shown = self._value
            self._render()
            return
        self._shown += diff * 0.22
        self._render()
        self._value_job = self.after(16, self._step_value)

    def _cancel_value_anim(self) -> None:
        """停掉值动画（拖动、销毁、切不确定态时用）。"""
        if self._value_job is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._value_job)
            self._value_job = None

    def apply_theme(self) -> None:
        """按当前令牌重画整条（``theming`` 运行时换色后调用）。"""
        if not self._canvas.winfo_exists():
            return
        # 颜色在构造时就烤成单色了，换令牌必须重新求值
        self._fill = color_of(
            self._fill_spec or getattr(T, self._default_fill_token)
        )
        self._rail = color_of(
            self._rail_spec or getattr(T, self._default_rail_token)
        )
        self._fill_full = (
            None if self._full_spec is None else color_of(self._full_spec)
        )
        self._fill2 = None if self._fill2_spec is None else color_of(self._fill2_spec)
        try:
            self._canvas.configure(bg=parent_bg(self._canvas.master))
        except tk.TclError:
            return
        self._render()

    # ---- 绘制 ----
    def _render(self) -> None:
        """重画整条；尺寸没定下来之前先跳过。"""
        canvas = self._canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        if width <= 1:
            width = max(1, self.cget("width") or 240)
        if height <= 1:
            height = self._canvas_height
        canvas.delete("all")
        self._hover_line = None
        if self._label is not None:
            self._label.configure(text=f"{round(self._shown * 100)}%")
        if not _HAS_PIL:
            self._draw_plain(width, height)
            self._draw_hover()
            return
        image = self._paint(width, height)
        self._photo = ImageTk.PhotoImage(image.resize((width, height), Image.LANCZOS))
        canvas.create_image(0, 0, image=self._photo, anchor="nw")
        self._draw_hover()

    def _paint(self, width: int, height: int):
        """在 3 倍尺寸上画好整条，再交给调用方缩回目标尺寸。"""
        scale = _SCALE
        w, h = width * scale, height * scale
        bar_h = self._height * scale
        top = (h - bar_h) / 2
        image = Image.new("RGBA", (w, h), parent_bg(self))
        pen = ImageDraw.Draw(image)
        if self._radius is None:
            radius = bar_h // 2
        else:
            radius = max(0, min(self._radius * scale, bar_h // 2))

        def bar(left: float, right: float):
            """条本身的矩形：垂直居中，两端圆角跟着 radius。"""
            return (left, top, right, top + bar_h - 1)

        # 满值换色：显示值到 100% 时填充用「满值前景色」，比常态亮一档。
        # 设了渐变终点色就不切满值色，否则整条会突然换个颜色。
        if self._fill2 is None:
            fill = (
                self._fill_full
                if self._fill_full is not None and self._shown >= 0.999
                else self._fill
            )
            gradient = None
        else:
            fill = self._fill
            gradient = linear_gradient(w, h, fill, self._fill2)

        def paint_fill(left: float, right: float) -> None:
            """把填充铺进一个圆角矩形：有渐变就贴渐变图，否则纯色。"""
            if gradient is None:
                pen.rounded_rectangle(bar(left, right), radius=radius, fill=fill)
                return
            mask = Image.new("L", (w, h), 0)
            ImageDraw.Draw(mask).rounded_rectangle(
                bar(left, right), radius=radius, fill=255
            )
            image.paste(gradient, (0, 0), mask)

        pen.rounded_rectangle(bar(0, w - 1), radius=radius, fill=self._rail)

        if self._steps:
            gap = 3 * scale
            cell = (w - gap * (self._steps - 1)) / self._steps
            filled = round(self._shown * self._steps)
            for index in range(min(filled, self._steps)):
                left = index * (cell + gap)
                paint_fill(left, left + cell)
            return image

        filled_width = int(round(w * self._shown))
        if filled_width > 0:
            if not self._striped:
                paint_fill(0, filled_width - 1)
            else:
                # 条纹：先铺底色（或渐变），再画 45° 暗色斜线，最后用圆角蒙版裁掉两头
                mask = Image.new("L", (w, h), 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    bar(0, filled_width - 1), radius=radius, fill=255
                )
                pattern = (
                    gradient.copy()
                    if gradient is not None
                    else Image.new("RGBA", (w, h), fill)
                )
                stripe = ImageDraw.Draw(pattern)
                dark = _shade(fill, 0.82)
                step = max(6, self._height) * scale
                thick = max(2, self._height // 3) * scale
                for x in range(-int(bar_h), w + int(bar_h), step):
                    stripe.line((x, h, x + bar_h, 0), fill=dark, width=thick)
                image.paste(pattern, (0, 0), mask)

        if self._handle:
            # 进度端圆点把手：外层主色圆 + 中心小圆点，直径同区间滑块，拖动时中心高亮
            dot = _HANDLE * scale / 2
            center_x = min(max(filled_width, dot), w - dot)
            center_y = top + bar_h / 2
            pen.ellipse(
                (center_x - dot, center_y - dot, center_x + dot, center_y + dot),
                fill=fill,
            )
            knob_color = color_of(
                T.COLOR_SLIDER_KNOB_HOVER
                if (self._dragging or self._hovering)
                else T.COLOR_SLIDER_KNOB
            )
            inner = max(2, int(dot * 0.62))
            if inner > 0:
                pen.ellipse(
                    (
                        center_x - inner,
                        center_y - inner,
                        center_x + inner,
                        center_y + inner,
                    ),
                    fill=knob_color,
                )
        return image

    def _on_drag(self, event: tk.Event) -> None:
        """拖把手：按横向位置改进度，并回调。"""
        self._dragging = True
        # 拖动要跟手，停掉过渡动画，显示值直接对齐
        self._cancel_value_anim()
        width = max(1, self._canvas.winfo_width())
        self._hover_x = event.x
        self._value = max(0.0, min(1.0, event.x / width))
        self._shown = self._value
        self._render()
        if self._on_change is not None:
            self._on_change(self._value)

    def _on_release(self, _event: tk.Event) -> None:
        """松开把手：退出拖动高亮。"""
        self._dragging = False
        self._render()

    # ---- 悬停提示 ----
    def _knob_x(self, width: float) -> float:
        """圆点中心的 x；夹紧规则和绘制时保持一致（跟动画中的显示值）。"""
        dot = _HANDLE / 2
        return min(max(width * self._shown, dot), max(dot, width - dot))

    def _on_enter(self, _event: tk.Event) -> None:
        """鼠标移进条：圆点中心切高亮色。"""
        if self._hovering:
            return
        self._hovering = True
        self._render()

    def _on_hover(self, event: tk.Event) -> None:
        """鼠标在条上移动：更新竖线和两个数值提示。"""
        self._hover_x = event.x
        self._draw_hover()

    def _on_leave(self, _event: tk.Event) -> None:
        """移出条：圆点中心恢复常态色，收起竖线和提示。"""
        self._hover_x = None
        self._clear_hover()
        if self._hovering:
            self._hovering = False
            if not self._dragging:
                self._render()

    def _destroy_tips(self) -> None:
        """控件销毁时一并清掉浮层窗口。"""
        for tip in (self._tip_knob, self._tip_mouse):
            if tip is not None:
                tip.destroy()

    def _clear_hover(self) -> None:
        """删掉竖线并收起两个提示。"""
        if self._hover_line is not None:
            with contextlib.suppress(tk.TclError):
                self._canvas.delete(self._hover_line)
            self._hover_line = None
        for tip in (self._tip_knob, self._tip_mouse):
            if tip is not None:
                tip.hide()

    def _draw_hover(self) -> None:
        """画鼠标处的竖线，并在圆点和鼠标位置各放一个数值提示。

        鼠标压在圆点上时只留圆点的提示，避免两个浮层叠在一起。
        """
        if self._hover_x is None or not self._hint:
            return
        canvas = self._canvas
        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        x = max(0, min(width, self._hover_x))
        if self._hover_line is not None:
            with contextlib.suppress(tk.TclError):
                canvas.delete(self._hover_line)
        self._hover_line = canvas.create_line(
            x, 0, x, height, fill=color_of(T.COLOR_FAINT), width=1
        )
        knob_x = self._knob_x(width)
        if self._tip_knob is not None:
            # 有把手时气泡跟圆点走；纯展示条没有把手，气泡跟鼠标走
            tip_x = knob_x if self._handle else x
            self._tip_knob.show(str(round(self._value * 100)), tip_x)
        if self._tip_mouse is not None:
            if abs(x - knob_x) <= 38:
                self._tip_mouse.hide()
            else:
                self._tip_mouse.show(str(round(x / width * 100)), x)

    def _draw_plain(self, width: int, height: int) -> None:
        """没装 Pillow 时的退路：canvas 画直角色块。"""
        canvas = self._canvas
        fill = (
            self._fill_full
            if self._fill_full is not None and self._shown >= 0.999
            else self._fill
        )
        canvas.create_rectangle(0, 0, width, height, fill=self._rail, outline="")
        if self._steps:
            gap = 3
            cell = (width - gap * (self._steps - 1)) / self._steps
            for index in range(min(round(self._shown * self._steps), self._steps)):
                left = index * (cell + gap)
                canvas.create_rectangle(
                    left, 0, left + cell, height, fill=fill, outline=""
                )
            return
        filled = width * self._shown
        if filled <= 0:
            return
        canvas.create_rectangle(0, 0, filled, height, fill=fill, outline="")

    # ---- 不确定态 ----
    def start_indeterminate(self) -> None:
        """切成不确定态：一段色块在轨道里来回滚。"""
        if self._steps or self._anim_job is not None:
            return
        self._cancel_value_anim()
        self._anim_pos = -0.3
        self._animate()

    def stop_indeterminate(self) -> None:
        """退出不确定态，回到按 ``value`` 显示。"""
        if self._anim_job is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._anim_job)
            self._anim_job = None
        self._shown = self._value
        self._render()

    @property
    def animating(self) -> bool:
        """当前是不是在跑不确定态动画。"""
        return self._anim_job is not None

    def _animate(self) -> None:
        """一帧：把 30% 宽的色块往右推，出界后从左边重新进来。"""
        self._anim_pos += 0.02
        if self._anim_pos > 1.0:
            self._anim_pos = -0.3
        canvas = self._canvas
        width = max(1, canvas.winfo_width())
        height = max(1, canvas.winfo_height())
        canvas.delete("all")
        if _HAS_PIL:
            image = Image.new("RGBA", (width, height), color_of(T.COLOR_PROGRESS_TRACK))
            start = int(max(0.0, self._anim_pos) * width)
            end = min(width, start + int(0.3 * width))
            if end > start:
                pen = ImageDraw.Draw(image)
                pen.rounded_rectangle(
                    (start, 0, end - 1, height - 1),
                    radius=height // 2,
                    fill=self._fill,
                )
            self._photo = ImageTk.PhotoImage(image)
            canvas.create_image(0, 0, image=self._photo, anchor="nw")
        else:
            self._draw_plain(width, height)
        self._anim_job = self.after(30, self._animate)

    def destroy(self) -> None:
        """销毁前先停掉动画，避免 after 回调打到已销毁的控件上。"""
        self._cancel_value_anim()
        if self._anim_job is not None:
            with contextlib.suppress(tk.TclError):
                self.after_cancel(self._anim_job)
            self._anim_job = None
        super().destroy()


class SeekBar(Progress):
    """可拖动的进度条：媒体播放器那种拖动条。

    等价于 ``Progress(handle=True, hint=True)``；颜色默认走 ``COLOR_SLIDER`` /
    ``COLOR_SLIDER_TRACK``，与 ``Slider`` / ``RangeSlider`` 一致，两套令牌互不影响。
    """

    #: 默认取滑动条令牌；满值也不换色。
    _default_fill_token = "COLOR_SLIDER"
    _default_rail_token = "COLOR_SLIDER_TRACK"

    def __init__(self, master: tk.Misc, **kwargs: Any) -> None:
        """建拖动条；``handle`` / ``hint`` 默认打开，颜色默认走滑动条令牌。"""
        kwargs.setdefault("handle", True)
        kwargs.setdefault("hint", True)
        super().__init__(master, **kwargs)


class RingProgress(Valuable, ctk.CTkFrame):
    """圆环进度：外圈可带刻度，中间显示百分比。

    与 ttkbootstrap ``Meter`` 同思路：PIL 在 3 倍尺寸画弧再缩小，圆环边缘平滑。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        value: float = 0.0,
        size: int = 140,
        thickness: int = 10,
        show_text: bool = True,
        ticks: int = 0,
        color: Optional[str] = None,
        track: Optional[str] = None,
        ring: bool = True,
        tick_len: int = 6,
    ) -> None:
        """创建圆环进度。

        参数:
            master: 父容器。
            value: 初始进度，0~1。
            size: 整块正方形边长（px），默认 140。
            thickness: 圆环粗细（px），默认 10。
            show_text: 中心是否显示百分比。
            ticks: 大于 0 时在环外画该数量的刻度线。
            color: 已完成部分颜色，默认主色。
            track: 轨道颜色，默认 ``COLOR_BORDER_STRONG``。
            ring: ``False`` 时只画刻度、不画圆环本体。
            tick_len: 每根刻度长度（px），默认 6。
        """
        super().__init__(master, fg_color="transparent", width=size, height=size)
        self.pack_propagate(False)
        self._size = max(60, int(size))
        self._thickness = max(3, int(thickness))
        self._ticks = max(0, int(ticks))
        self._fill = color_of(color or T.COLOR_PROGRESS)
        self._rail = color_of(track or T.COLOR_PROGRESS_TRACK)
        # 构造时传的颜色只存原值：默认色要在换令牌时重新求值
        self._fill_spec = color
        self._rail_spec = track
        self._show_text = show_text
        self._ring = bool(ring)
        self._tick_len = max(2, int(tick_len))
        self._value = max(0.0, min(1.0, float(value)))
        self._photo = None

        self._canvas = tk.Canvas(
            self,
            width=self._size,
            height=self._size,
            bg=parent_bg(self),
            highlightthickness=0,
            bd=0,
        )
        self._canvas.pack(fill="both", expand=True)
        self._render()

    # ---- 读写 ----
    def get(self) -> float:
        """当前进度（0~1）。"""
        return self._value

    def set(self, value: float) -> None:
        """写入进度；会先夹到 0~1 再重画。"""
        self._value = max(0.0, min(1.0, float(value)))
        self._render()

    def apply_theme(self) -> None:
        """按当前令牌重画整块（``theming`` 运行时换色后调用）。"""
        if not self._canvas.winfo_exists():
            return
        self._fill = color_of(self._fill_spec or T.COLOR_PROGRESS)
        self._rail = color_of(self._rail_spec or T.COLOR_PROGRESS_TRACK)
        try:
            self._canvas.configure(bg=parent_bg(self))
        except tk.TclError:
            return
        self._render()

    # ---- 绘制 ----
    def _render(self) -> None:
        """重画整块：轨道环、进度弧、刻度、中间文字。"""
        canvas = self._canvas
        canvas.delete("all")
        if _HAS_PIL:
            image = self._paint()
            self._photo = ImageTk.PhotoImage(
                image.resize((self._size, self._size), Image.LANCZOS)
            )
            canvas.create_image(0, 0, image=self._photo, anchor="nw")
        else:
            self._draw_plain()
        if self._show_text:
            canvas.create_text(
                self._size / 2,
                self._size / 2,
                text=f"{round(self._value * 100)}%",
                fill=color_of(T.COLOR_TEXT),
                font=(T.FONT_NAME, max(8, self._size // 10)),
            )

    def _paint(self):
        """在 3 倍尺寸上画圆环和刻度。"""
        scale = _SCALE
        size = self._size * scale
        thickness = self._thickness * scale
        # 底色不透明：透明像素会与 canvas 背景拼出细微色差，像一块方框
        image = Image.new("RGBA", (size, size), parent_bg(self))
        pen = ImageDraw.Draw(image)

        tick_len = self._tick_len * scale if self._ticks else 0
        offset = (2 + (self._tick_len + 3 if self._ticks else 0)) * scale
        box = (offset, offset, size - offset - 1, size - offset - 1)

        if self._ring:
            pen.ellipse(box, outline=self._rail, width=thickness)
            if self._value > 0:
                # PIL 的 0 度在 3 点钟方向、顺时针增大；从 -90 起步就是顶部
                pen.arc(
                    box,
                    start=-90,
                    end=-90 + 360 * self._value,
                    fill=self._fill,
                    width=thickness,
                )

        if self._ticks:
            half = size / 2
            outer = half - 2 * scale
            inner = outer - tick_len
            for index in range(self._ticks):
                angle = math.radians(-90 + 360 * index / self._ticks)
                cos = math.cos(angle)
                sin = math.sin(angle)
                done = index / self._ticks <= self._value
                pen.line(
                    (
                        half + cos * inner,
                        half + sin * inner,
                        half + cos * outer,
                        half + sin * outer,
                    ),
                    fill=self._fill if done else self._rail,
                    width=2 * scale,
                )
        return image

    def _draw_plain(self) -> None:
        """没装 Pillow 时的退路：canvas 画弧（边缘会有阶梯）。"""
        canvas = self._canvas
        size = self._size
        half = size / 2
        tick_len = self._tick_len if self._ticks else 0
        offset = 2 + tick_len + (3 if self._ticks else 0)
        radius = half - offset - self._thickness / 2
        box = (half - radius, half - radius, half + radius, half + radius)
        if self._ring:
            canvas.create_oval(*box, outline=self._rail, width=self._thickness)
            if self._value > 0:
                canvas.create_arc(
                    *box,
                    start=90,
                    extent=-359.99 * self._value,
                    style="arc",
                    outline=self._fill,
                    width=self._thickness,
                )
        if self._ticks:
            outer = half - 2
            inner = half - 2 - tick_len
            for index in range(self._ticks):
                angle = math.radians(90 - 360 * index / self._ticks)
                cos = math.cos(angle)
                sin = math.sin(angle)
                done = index / self._ticks <= self._value
                canvas.create_line(
                    half + cos * inner,
                    half - sin * inner,
                    half + cos * outer,
                    half - sin * outer,
                    fill=self._fill if done else self._rail,
                    width=2,
                )
