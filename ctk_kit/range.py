"""范围滑块：一根轨道、两个圆球，选一段区间。

拖动只在松开鼠标时回调一次，避免拖动过程中反复请求数据。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any, Callable, Optional, Sequence, Tuple

import customtkinter as ctk

from . import tokens as T
from .paint import blend_hex, linear_gradient
from .sugar import Enablable
from .theme import color_of, parent_bg
from .tooltip import _HoverTip

try:  # Pillow 是可选依赖
    from PIL import Image, ImageDraw, ImageTk

    _HAS_PIL = True
except Exception:  # noqa: BLE001
    _HAS_PIL = False

__all__ = ["RangeSlider"]

RangeCommand = Optional[Callable[[float, float], None]]

#: 超采样倍数。
_SCALE = 4
#: 轨道高度（逻辑像素）。
_TRACK_HEIGHT = 6
#: 圆球直径（逻辑像素），和进度条的拖动圆点一致。
_KNOB = 16


class RangeSlider(Enablable, ctk.CTkFrame):
    """双滑块范围选择。

    参数:
        master: 父容器。
        start: 起点，默认 0。
        to: 终点，默认 100。
        values: 初始 ``(low, high)``，默认 ``(start, to)``。
        width: 整体宽度，默认 240。
        height: 高度，默认 28（要能放下圆球）。
        step: 步长；大于 0 时按它取整，默认 0（不取整）。
        command: 松开鼠标时的回调，参数是 ``(low, high)``。
        hint: 悬停 / 拖动时在圆球上方显示数值，默认 ``True``。
        decimals: 提示里的小数位数，默认 ``0``（只显示整数）。
        color: 已选段 / 圆球颜色，默认 ``COLOR_SLIDER``。
        color2: 渐变终点色；给了就从 ``color`` 横向渐变到 ``color2``。
        **kwargs: 透传给外层 ``CTkFrame``。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        start: float = 0.0,
        to: float = 100.0,
        values: Optional[Sequence[float]] = None,
        width: int = 240,
        height: int = 28,
        step: float = 0.0,
        command: RangeCommand = None,
        hint: bool = True,
        decimals: int = 0,
        color: Optional[str] = None,
        color2: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        """建范围滑块；两个圆球初始在 ``values`` 或两端。"""
        super().__init__(master, fg_color="transparent", **kwargs)

        self._start = float(start)
        self._to = float(to) if float(to) != float(start) else float(start) + 1.0
        self._step = max(0.0, float(step))
        self._command = command
        self._width = max(60, int(width))
        self._height = max(_KNOB + 4, int(height))
        self._pad = _KNOB // 2 + 2
        self._decimals = max(0, int(decimals))
        # 颜色只存原值：换主题时默认令牌要重新求值
        self._color_spec = color
        self._color2_spec = color2

        initial = (self._start, self._to) if values is None else values
        self._low, self._high = self._clamp_pair(float(initial[0]), float(initial[1]))
        self._active = 0
        self._photo = None
        self._dragging = False
        self._hovering = False
        # 控件本身是否可用；禁用时两个圆球都拖不动
        self._enabled = True
        self._hint = bool(hint)
        self._tips_on = False
        self._tip_low: Optional[_HoverTip] = None
        self._tip_high: Optional[_HoverTip] = None

        self._canvas = tk.Canvas(
            self,
            width=self._width,
            height=self._height,
            bg=parent_bg(self),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self._canvas.pack()
        self._canvas.bind("<Button-1>", self._press)
        self._canvas.bind("<B1-Motion>", self._drag)
        self._canvas.bind("<ButtonRelease-1>", self._release)
        # 悬停高亮和数值浮层互不依赖：有没有 hint 都要有悬停高亮
        self._canvas.bind("<Enter>", self._on_enter)
        self._canvas.bind("<Leave>", self._on_leave)
        if self._hint:
            # 左右圆球各一个小浮层，悬停时同时显示
            self._tip_low = _HoverTip(self._canvas)
            self._tip_high = _HoverTip(self._canvas)
            self._canvas.bind("<Motion>", self._on_hover)
            self._canvas.bind("<Destroy>", lambda _e: self._destroy_tips(), add="+")
        self._render()

    # ---- 对外 ----
    def get(self) -> Tuple[float, float]:
        """当前区间 ``(low, high)``。"""
        return self._low, self._high

    def set(self, low: float, high: float, notify: bool = False) -> None:
        """改区间；超出范围会夹紧，``low > high`` 会自动对调。"""
        self._low, self._high = self._clamp_pair(float(low), float(high))
        self._render()
        if notify and self._command is not None:
            self._command(self._low, self._high)

    def set_colors(
        self,
        color: Optional[str] = None,
        color2: Optional[str] = None,
    ) -> None:
        """换已选段颜色；``color2`` 给了就自动变成渐变，传 ``None`` 回到纯色。"""
        if color is not None:
            self._color_spec = color
        self._color2_spec = color2
        self._render()

    def configure(self, **kwargs: Any) -> None:
        """``command=`` 换回调，其余交给 ``CTkFrame``。"""
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        return super().configure(**kwargs)

    def bind_config(self, target: Any, *, on_error: Any = None) -> Any:
        """绑定 conf_base 的两个元素 list / tuple：拖动即写，配置变化即回填。"""
        from .config_bind import bind_config

        return bind_config(self, target, on_error=on_error)

    def unbind_config(self) -> None:
        """解除 :meth:`bind_config` 建立的双向绑定。"""
        from .config_bind import unbind_config

        unbind_config(self)

    # ---- 内部 ----
    def _clamp(self, value: float) -> float:
        """夹到 ``[start, to]``，并按 ``step`` 取整。"""
        value = max(self._start, min(self._to, value))
        if self._step > 0:
            value = self._start + round((value - self._start) / self._step) * self._step
            value = max(self._start, min(self._to, value))
            # 消掉浮点尾差
            value = round(value, 6)
        return value

    def _clamp_pair(self, low: float, high: float) -> Tuple[float, float]:
        """排序并夹紧两个值。"""
        low, high = sorted((self._clamp(low), self._clamp(high)))
        return low, high

    def _track_width(self) -> float:
        """圆球圆心可以走的像素宽度。"""
        return self._width - 2 * self._pad

    def _value_to_x(self, value: float) -> float:
        """值 → 画布上的 x 坐标。"""
        ratio = (value - self._start) / (self._to - self._start)
        return self._pad + ratio * self._track_width()

    def _x_to_value(self, x: float) -> float:
        """画布 x 坐标 → 值。"""
        ratio = (x - self._pad) / self._track_width()
        return self._clamp(self._start + ratio * (self._to - self._start))

    def _press(self, event: tk.Event) -> None:
        """按下：选最近的圆球，并立刻跳到点击位置。"""
        if not self._enabled:
            return
        self._dragging = True
        low_x = self._value_to_x(self._low)
        high_x = self._value_to_x(self._high)
        self._active = 0 if abs(event.x - low_x) <= abs(event.x - high_x) else 1
        self._drag(event)

    def _drag(self, event: tk.Event) -> None:
        """拖动：更新当前圆球，两个圆球不会交叉。"""
        if not self._enabled:
            return
        value = self._x_to_value(event.x)
        if self._active == 0:
            self._low = min(value, self._high)
        else:
            self._high = max(value, self._low)
        self._tips_on = True
        self._render()

    def _release(self, _event: tk.Event) -> None:
        """松开：回调一次。"""
        if not self._enabled:
            return
        self._dragging = False
        self._render()
        if self._command is not None:
            self._command(self._low, self._high)

    def _on_enter(self, _event: tk.Event) -> None:
        """鼠标进入：圆球中心切高亮色，有 hint 时同时显示数值。"""
        if not self._enabled:
            return
        self._hovering = True
        self._tips_on = True
        self._render()
        self._show_tips()

    def _on_hover(self, _event: tk.Event) -> None:
        """鼠标移动：保持数值浮层显示。"""
        if not self._enabled:
            return
        self._tips_on = True
        self._show_tips()

    def _on_leave(self, _event: tk.Event) -> None:
        """鼠标移出：圆球中心恢复常态色，收起数值。"""
        self._hovering = False
        self._tips_on = False
        self._hide_tips()
        self._render()

    def _format(self, value: float) -> str:
        """按 decimals 格式化成提示里显示的字符串。"""
        if self._decimals == 0:
            return f"{int(round(value))}"
        return f"{value:.{self._decimals}f}"

    def _show_tips(self) -> None:
        """在左右圆球上方各放一个数值浮层。"""
        if self._tip_low is not None:
            self._tip_low.show(self._format(self._low), self._value_to_x(self._low))
        if self._tip_high is not None:
            self._tip_high.show(self._format(self._high), self._value_to_x(self._high))

    def _hide_tips(self) -> None:
        """收起两个数值浮层。"""
        for tip in (self._tip_low, self._tip_high):
            if tip is not None:
                tip.hide()

    def _destroy_tips(self) -> None:
        """控件销毁时一并清掉浮层窗口。"""
        for tip in (self._tip_low, self._tip_high):
            if tip is not None:
                tip.destroy()

    def _apply_enabled(self, enabled: bool) -> None:
        """禁用时两端手柄变灰、拖不动，提示也收起。"""
        self._enabled = bool(enabled)
        if not enabled:
            self._tips_on = False
            self._hide_tips()
        try:
            self._canvas.configure(cursor="hand2" if enabled else "")
        except tk.TclError:
            return
        self._render()

    def apply_theme(self) -> None:
        """按当前令牌重画轨道和两端手柄（``theming`` 运行时换色后调用）。"""
        self._render()

    def _render(self) -> None:
        """画轨道、已选段和两个圆球。"""
        canvas = self._canvas
        canvas.delete("all")
        track = color_of(T.COLOR_SLIDER_TRACK)
        active = color_of(self._color_spec or T.COLOR_SLIDER)
        gradient = (
            None if self._color2_spec is None else color_of(self._color2_spec)
        )
        if not self._enabled:
            active = color_of(T.COLOR_BORDER_STRONG)
            gradient = None

        if not _HAS_PIL:
            self._render_plain(track, active)
            if self._tips_on:
                self._show_tips()
            return

        scale = _SCALE
        w, h = self._width, self._height
        image = Image.new("RGBA", (w * scale, h * scale), (0, 0, 0, 0))
        pen = ImageDraw.Draw(image)
        center = h * scale / 2
        bar = _TRACK_HEIGHT * scale
        x0 = self._pad * scale
        x1 = (self._width - self._pad) * scale

        pen.rounded_rectangle(
            (x0, center - bar / 2, x1, center + bar / 2),
            radius=bar / 2,
            fill=track,
        )
        low_x = self._value_to_x(self._low) * scale
        high_x = self._value_to_x(self._high) * scale
        if high_x > low_x:
            rect = (low_x, center - bar / 2, high_x, center + bar / 2)
            if gradient is None:
                pen.rounded_rectangle(rect, radius=bar / 2, fill=active)
            else:
                # 已选段贴渐变：渐变按整条轨道铺，再按圆角矩形裁一下
                band_h = h * scale
                band_w = max(1, int(x1 - x0))
                mask = Image.new("L", (band_w, band_h), 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    (
                        low_x - x0,
                        center - bar / 2,
                        high_x - x0,
                        center + bar / 2,
                    ),
                    radius=bar / 2,
                    fill=255,
                )
                image.paste(
                    linear_gradient(band_w, band_h, active, gradient),
                    (int(x0), 0),
                    mask,
                )

        radius = _KNOB * scale / 2
        knob_color = color_of(
            T.COLOR_SLIDER_KNOB_HOVER
            if (self._dragging or self._hovering)
            else T.COLOR_SLIDER_KNOB
        )
        inner_r = max(2, int(radius * 0.62))
        for value in (self._low, self._high):
            cx = self._value_to_x(value) * scale
            # 圆球跟着它所在位置的渐变取色，两球颜色才对得上
            dot = active
            if gradient is not None:
                ratio = max(0.0, min(1.0, (cx - x0) / max(1.0, x1 - x0)))
                dot = blend_hex(active, gradient, ratio)
            pen.ellipse(
                (cx - radius, center - radius, cx + radius, center + radius),
                fill=dot,
            )
            if inner_r > 0:
                pen.ellipse(
                    (
                        cx - inner_r,
                        center - inner_r,
                        cx + inner_r,
                        center + inner_r,
                    ),
                    fill=knob_color,
                )

        self._photo = ImageTk.PhotoImage(
            image.resize((w, h), Image.LANCZOS)
        )
        canvas.create_image(0, 0, anchor="nw", image=self._photo)
        if self._tips_on:
            self._show_tips()

    def _render_plain(self, track: str, active: str) -> None:
        """没装 Pillow 时的退路：canvas 直角轨道 + 圆球。"""
        canvas = self._canvas
        center = self._height / 2
        half = _TRACK_HEIGHT / 2
        low_x = self._value_to_x(self._low)
        high_x = self._value_to_x(self._high)
        canvas.create_rectangle(
            self._pad,
            center - half,
            self._width - self._pad,
            center + half,
            fill=track,
            outline="",
        )
        if high_x > low_x:
            canvas.create_rectangle(
                low_x, center - half, high_x, center + half, fill=active, outline=""
            )
        radius = _KNOB / 2
        knob_color = color_of(
            T.COLOR_SLIDER_KNOB_HOVER
            if (self._dragging or self._hovering)
            else T.COLOR_SLIDER_KNOB
        )
        inner_r = max(2, int(radius * 0.62))
        for value in (self._low, self._high):
            cx = self._value_to_x(value)
            canvas.create_oval(
                cx - radius,
                center - radius,
                cx + radius,
                center + radius,
                fill=active,
                outline="",
            )
            if inner_r > 0:
                canvas.create_oval(
                    cx - inner_r,
                    center - inner_r,
                    cx + inner_r,
                    center + inner_r,
                    fill=knob_color,
                    outline="",
                )
