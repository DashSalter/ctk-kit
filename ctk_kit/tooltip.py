"""悬浮提示：鼠标停在控件上时，在下方弹一行说明。

提示窗口是无边框 ``Toplevel``，不抢焦点；文字传函数时每次弹出前现取。
"""

from __future__ import annotations

import contextlib
import sys
import tkinter as tk
from typing import Any, Callable, Optional, Union

import customtkinter as ctk

from . import tokens as T
from ._unfold import OPEN_SLIDE, Unfold
from .popup import round_window_corners
from .fonts import get_font
from .theme import color_of

__all__ = ["Tooltip"]

TextSource = Union[str, Callable[[], str]]

# 底色和右键菜单（context_menu._MENU_BG）、下拉面板（dropdown._PANEL_BG）
# 同一个值：比 COLOR_CARD 浅一档，一小块浮层才不会糊成黑块。
_TIP_BG = "#2B2B2B"


def _round_corners(window: tk.Misc, radius: int = 6) -> None:
    """把无边框窗口裁成圆角，公共逻辑在 :mod:`ctk_kit.popup`。"""
    round_window_corners(window, radius)


class _HoverTip:
    """按控件内横坐标定位的数字小浮层：给滑块 / 拖动条显示当前值。

    不绑事件、不等延迟，由调用方手动 ``show(text, x)`` / ``hide()``，浮层贴在控件上方。
    """

    def __init__(self, widget: tk.Misc) -> None:
        self._widget = widget
        self._tip: Optional[tk.Toplevel] = None
        self._label: Optional[tk.Label] = None
        self._font = get_font(T.FONT_SMALL)

    def show(self, text: str, x: float) -> None:
        """在控件的 ``x`` 处上方显示 ``text``，贴边时左右收一收。"""
        tip, label = self._ensure()
        label.configure(text=text)
        tip.update_idletasks()
        width = max(1, tip.winfo_reqwidth())
        height = max(1, tip.winfo_reqheight())
        root_x = self._widget.winfo_rootx() + x
        x0 = int(root_x - width / 2)
        x0 = max(4, min(x0, self._widget.winfo_screenwidth() - width - 4))
        y0 = max(4, self._widget.winfo_rooty() - height - 4)
        tip.geometry(f"+{x0}+{y0}")
        tip.deiconify()
        tip.lift()
        with contextlib.suppress(tk.TclError):
            tip.attributes("-topmost", True)

    def hide(self) -> None:
        """收起；没建过窗口就什么都不做。"""
        if self._tip is not None:
            with contextlib.suppress(tk.TclError):
                self._tip.withdraw()

    def destroy(self) -> None:
        """销毁浮层窗口。"""
        if self._tip is not None:
            with contextlib.suppress(tk.TclError):
                self._tip.destroy()
        self._tip = None
        self._label = None

    def _ensure(self) -> tuple[tk.Toplevel, tk.Label]:
        """第一次显示时建窗口，之后复用。"""
        if self._tip is not None:
            try:
                if self._tip.winfo_exists():
                    assert self._label is not None
                    return self._tip, self._label
            except tk.TclError:
                pass
        tip = tk.Toplevel(self._widget)
        tip.withdraw()
        tip.overrideredirect(True)
        label = tk.Label(
            tip,
            text="",
            bg=_TIP_BG,
            fg=color_of(T.COLOR_TEXT),
            font=self._font,
            padx=8,
            pady=2,
            bd=0,
            highlightthickness=0,
        )
        label.pack()
        self._tip = tip
        self._label = label
        return tip, label


class Tooltip:
    """挂在任意控件上的悬停提示。

    参数:
        widget: 要挂提示的控件。
        text: 提示文字；也可传返回字符串的函数，每次显示前调用。
        delay: 鼠标停多久后弹出（毫秒），默认 500。
        wraplength: 文字超过该宽度就换行（像素），默认 300。
        font: 提示文字字体，默认正文字号大一档（14px）。
        padding: ``(左右, 上下)`` 的内边距，默认 ``(14, 10)``。
    """

    def __init__(
        self,
        widget: tk.Misc,
        text: TextSource = "",
        *,
        delay: int = 500,
        wraplength: int = 300,
        font: T.FontSpec = (T.FONT_NAME, 14),
        padding: tuple[int, int] = (14, 10),
    ) -> None:
        """建提示对象并绑好 ``<Enter>`` / ``<Leave>`` 等事件。"""
        self._widget = widget
        self._source: TextSource = text
        self._delay = max(0, int(delay))
        self._wraplength = max(80, int(wraplength))
        self._font = font
        self._padding = (int(padding[0]), int(padding[1]))

        self._after_id: Optional[str] = None
        self._tip: Optional[tk.Toplevel] = None
        self._label: Optional[tk.Label] = None
        self._unfold = Unfold(widget)
        self._box: Optional[tuple] = None
        self._shown = False
        self._alive = True

        widget.bind("<Enter>", self._on_enter, add="+")
        widget.bind("<Leave>", self._on_leave, add="+")
        widget.bind("<ButtonPress>", self._on_press, add="+")
        widget.bind("<Destroy>", self._on_destroy, add="+")

    # ---- 对外 ----
    @property
    def text(self) -> str:
        """当前提示文字；传的是函数时每次读都重新求值。"""
        return self._resolve()

    def set_text(self, text: TextSource) -> None:
        """换掉提示文字；正在显示时立刻按新文字重排。"""
        self._source = text
        if self._shown:
            self.show()

    def configure(self, **kwargs: Any) -> None:
        """只认 ``text=``，其余参数忽略（保留自定义控件常见的调用写法）。"""
        if "text" in kwargs:
            self.set_text(kwargs.pop("text"))

    def show(self) -> None:
        """立刻弹出提示，不等待 ``delay``。"""
        self._cancel()
        if not self._widget_alive():
            return
        text = self._resolve()
        if not text:
            return
        if not self._widget.winfo_viewable():
            return
        if self._unfold.closing is not None:
            # 上一轮收起还没播完：直接收掉，重建一块干净的窗口再展开
            self._unfold.finish_close()
            self._teardown()

        self._ensure_window()
        assert self._tip is not None and self._label is not None
        self._label.configure(
            text=text,
            font=get_font(self._font),
            bg=_TIP_BG,
            fg=color_of(T.COLOR_TEXT),
            wraplength=self._wraplength,
            padx=self._padding[0],
            pady=self._padding[1],
        )
        self._tip.configure(fg_color=_TIP_BG)
        self._tip.update_idletasks()
        self._place()
        _round_corners(self._tip)
        with contextlib.suppress(tk.TclError):
            self._tip.attributes("-alpha", 0.0)
        self._tip.deiconify()
        self._tip.lift()
        self._tip.attributes("-topmost", True)
        self._shown = True
        if self._box is not None:
            self._unfold.open(self._tip, self._box)

    def hide(self) -> None:
        """收起提示：播放收起动画，收到最小尺寸再销毁窗口。"""
        self._cancel()
        if not self._shown:
            return
        self._shown = False
        tip = self._tip
        box = self._box
        opening = self._unfold.opening
        self._unfold.cancel()
        # 展开还没跑完就移开指针，直接收掉：从半截高度再播收起会跳一下
        if tip is None or box is None or opening:
            self._teardown()
            return
        self._unfold.close(tip, box, panel_color=_TIP_BG, on_done=self._teardown)

    def destroy(self) -> None:
        """解绑事件并销毁提示窗口。"""
        self._alive = False
        self._cancel()
        self._shown = False
        self._unfold.cancel()
        self._unfold.finish_close()
        self._teardown()

    def _teardown(self) -> None:
        """销毁提示窗口并清掉引用；下次显示时重新建。"""
        tip = self._tip
        self._tip = None
        self._label = None
        self._box = None
        if tip is not None:
            with contextlib.suppress(tk.TclError):
                tip.destroy()

    # ---- 内部 ----
    def _resolve(self) -> str:
        """求值文字来源。"""
        if callable(self._source):
            try:
                return str(self._source())
            except Exception:
                return ""
        return str(self._source)

    def _widget_alive(self) -> bool:
        """控件还在不在。"""
        if not self._alive:
            return False
        try:
            return bool(self._widget.winfo_exists())
        except tk.TclError:
            return False

    def _on_enter(self, _event: Optional[tk.Event] = None) -> None:
        """鼠标进入：延迟弹出。"""
        if not self._alive:
            return
        self._cancel()
        if self._delay <= 0:
            self.show()
        else:
            self._after_id = self._widget.after(self._delay, self.show)

    def _on_leave(self, _event: Optional[tk.Event] = None) -> None:
        """鼠标离开：取消或收起。"""
        if self._alive:
            self.hide()

    def _on_press(self, _event: Optional[tk.Event] = None) -> None:
        """按下控件时收起，避免提示挡着。"""
        if self._alive:
            self.hide()

    def _on_destroy(self, event: tk.Event) -> None:
        """控件销毁：清理提示窗口。"""
        if event.widget is self._widget:
            self.destroy()

    def _cancel(self) -> None:
        """取消还没到时的弹出任务。"""
        if self._after_id is not None:
            with contextlib.suppress(tk.TclError):
                self._widget.after_cancel(self._after_id)
            self._after_id = None

    def _ensure_window(self) -> None:
        """第一次显示时建窗口，之后复用。"""
        if self._tip is not None:
            try:
                if self._tip.winfo_exists():
                    return
            except tk.TclError:
                pass
        # 和下拉面板、右键菜单同一路：整块铺面板底色，系统毛玻璃糊了反而看不清。
        tip = ctk.CTkToplevel(self._widget)
        tip.withdraw()
        tip.overrideredirect(True)
        tip.configure(fg_color=_TIP_BG)
        label = tk.Label(
            tip,
            text="",
            justify="left",
            anchor="w",
            bd=0,
            highlightthickness=0,
            bg=_TIP_BG,
            fg=color_of(T.COLOR_TEXT),
        )
        label.pack(padx=1, pady=1)
        self._tip = tip
        self._label = label

    def _place(self) -> None:
        """把提示放在控件下方居中；贴边时翻到上方或往回收。

        同时记下展开动画用的几何：宽高是逻辑像素（``CTkToplevel.geometry``
        会自己乘缩放），位置是屏幕物理像素。
        """
        assert self._tip is not None
        tip = self._tip
        width_px = max(1, tip.winfo_reqwidth())
        height_px = max(1, tip.winfo_reqheight())
        try:
            scaling = tip._get_window_scaling()
        except Exception:  # noqa: BLE001 - 不是 CTk 窗口时按 1 倍算
            scaling = 1.0
        width = max(1, int(round(width_px / scaling)))
        height = max(1, int(round(height_px / scaling)))
        x = self._widget.winfo_rootx() + self._widget.winfo_width() // 2 - width_px // 2
        y = self._widget.winfo_rooty() + self._widget.winfo_height() + 8
        below = True

        screen_w = self._widget.winfo_screenwidth()
        screen_h = self._widget.winfo_screenheight()
        if x + width_px > screen_w - 4:
            x = screen_w - width_px - 4
        if x < 4:
            x = 4
        if y + height_px > screen_h - 4:
            # 下方放不下：翻到控件上方，动画改成向上展开
            y = self._widget.winfo_rooty() - height_px - 8
            below = False
        if y < 4:
            y = 4
        tip.geometry(f"{width}x{height}+{x}+{y}")
        self._box = (width, height, x, y, int(OPEN_SLIDE * scaling), below)
