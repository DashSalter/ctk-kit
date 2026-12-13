"""浮层面板的展开 / 收起动画：高度从 1px 长到全高，收起反向并淡出。

下拉面板、多选 / 层级下拉、菜单、悬浮提示共用这套帧循环：展开 260ms
（淡入 + 向下展开）、收起 320ms（高度收回 + 尾段淡出，收到最小尺寸销毁）。
"""

from __future__ import annotations

import contextlib
import ctypes
import sys
import time
import tkinter as tk
from typing import Callable, Optional

from .core.win32 import clear_window_alpha

#: 展开时长与帧间隔（毫秒），以及下落位移（逻辑像素）
OPEN_MS = 260
STEP_MS = 16
OPEN_SLIDE = 6
#: 收起时长（毫秒）
CLOSE_MS = 320
#: 收起时高度低于这个值（逻辑像素）开始淡出，线性衰减
FADE_HEIGHT = 80
#: 收到这个高度（逻辑像素）直接销毁
MIN_HEIGHT = 2
#: 高度低于这个值（逻辑像素）时把窗口底色换掉，去掉最后一圈描边
BORDER_OFF_HEIGHT = 25

#: Win32 分层窗口样式与「整窗透明」标志
_WS_EX_LAYERED = 0x00080000
_LWA_ALPHA = 0x00000002
#: RedrawWindow 标志：失效 + 立即重画 + 连子窗口一起
_RDW_INVALIDATE = 0x0001
_RDW_UPDATENOW = 0x0100
_RDW_ALLCHILDREN = 0x0080


def repaint(window: tk.Misc) -> None:
    """改完 ``geometry()`` 后同步窗口圆角区域并立刻重画。

    窗口长高时新露出来的那一条要等 Tk 处理完尺寸变更才会被画上，中间那一帧
    直接露出后面的页面，看着像被撕开；这里先处理完惰性任务，再强制整窗重画。
    Win10 的圆角是靠 ``SetWindowRgn`` 裁出来的，尺寸变了 region 必须跟着重设，
    否则新长出来的那块落在 region 外，系统根本不画。
    """
    with contextlib.suppress(Exception):
        window.update_idletasks()
    if sys.platform != "win32":
        return
    with contextlib.suppress(Exception):
        from .popup import round_window_corners

        round_window_corners(window)
    with contextlib.suppress(Exception):
        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(window.winfo_id()) or window.winfo_id()
        user32.RedrawWindow(
            hwnd,
            None,
            None,
            _RDW_INVALIDATE | _RDW_UPDATENOW | _RDW_ALLCHILDREN,
        )


def set_alpha(window: tk.Misc, value: float) -> None:
    """设置整个浮窗的透明度。

    淡入结束后会摘掉 ``WS_EX_LAYERED``（避免 125% 缩放下文字发虚），
    之后 Tk 的 ``-alpha`` 就失效了；收起要淡出，得先把分层样式挂回去。
    """
    alpha = int(max(0.0, min(1.0, float(value))) * 255)
    if sys.platform == "win32":
        try:
            user32 = ctypes.windll.user32
            hwnd = user32.GetParent(window.winfo_id()) or window.winfo_id()
            style = user32.GetWindowLongW(hwnd, -20)
            if not style & _WS_EX_LAYERED:
                user32.SetWindowLongW(hwnd, -20, style | _WS_EX_LAYERED)
            user32.SetLayeredWindowAttributes(hwnd, 0, alpha, _LWA_ALPHA)
            return
        except Exception:  # noqa: BLE001 - 非 Windows / 句柄失效时退回 Tk
            pass
    with contextlib.suppress(tk.TclError):
        window.attributes("-alpha", round(alpha / 255.0, 3))


def _ease(ratio: float) -> float:
    """缓出曲线：开头快、结尾慢。"""
    ratio = max(0.0, min(1.0, ratio))
    return 1.0 - (1.0 - ratio) ** 3


class Unfold:
    """一个浮窗的展开 / 收起帧循环。

    ``box`` 统一是 ``(宽, 高, 屏幕左, 屏幕上, 位移, 是否向下展开)``：
    宽高与位移是逻辑像素，左上是屏幕物理像素，和现有 ``geometry()`` 用法一致。
    """

    def __init__(self, owner: tk.Misc) -> None:
        """记录归属控件（只用来 ``after`` 调度）。"""
        self._owner = owner
        self._job: Optional[str] = None
        self._closing: Optional[tk.Misc] = None
        self._close_job: Optional[str] = None
        self._started = 0.0

    @property
    def closing(self) -> Optional[tk.Misc]:
        """正在收起（淡出中）的窗口；没有则 ``None``。"""
        return self._closing

    @property
    def opening(self) -> bool:
        """展开动画是否还在跑。"""
        return self._job is not None

    def cancel(self) -> None:
        """取消还没跑完的展开动画。"""
        if self._job is not None:
            with contextlib.suppress(Exception):
                self._owner.after_cancel(self._job)
            self._job = None

    def finish_close(self) -> None:
        """立刻结束正在收起的窗口。"""
        if self._close_job is not None:
            with contextlib.suppress(Exception):
                self._owner.after_cancel(self._close_job)
            self._close_job = None
        window = self._closing
        self._closing = None
        if window is not None:
            with contextlib.suppress(Exception):
                if window.winfo_exists():
                    window.destroy()

    def open(
        self,
        window: tk.Misc,
        box: tuple,
        *,
        on_done: Optional[Callable[[], None]] = None,
    ) -> None:
        """展开：窗口高度从 1px 长到全高，同时淡入。"""
        self.cancel()
        width, height, left, top, slide, below = box
        self._started = time.perf_counter()

        def step() -> None:
            self._job = None
            try:
                alive = bool(window.winfo_exists())
            except tk.TclError:
                return
            if not alive:
                return
            ratio = (time.perf_counter() - self._started) / (OPEN_MS / 1000.0)
            done = ratio >= 1.0
            eased = 1.0 if done else _ease(ratio)
            current = height if done else max(1, int(round(height * eased)))
            offset = 0 if done else int(round((1.0 - eased) * slide))
            current_top = top + offset if below else top + (height - current) - offset
            with contextlib.suppress(tk.TclError):
                window.geometry(f"{width}x{current}+{left}+{current_top}")
                window.attributes("-alpha", 1.0 if done else round(eased, 3))
            repaint(window)
            if done:
                # 淡入结束摘掉 WS_EX_LAYERED，避免 125% 缩放下文字发虚
                with contextlib.suppress(Exception):
                    clear_window_alpha(window)
                if on_done is not None:
                    on_done()
                return
            with contextlib.suppress(tk.TclError):
                self._job = self._owner.after(STEP_MS, step)

        with contextlib.suppress(tk.TclError):
            self._job = self._owner.after(1, step)

    def close(
        self,
        window: tk.Misc,
        box: tuple,
        *,
        panel_color: Optional[str] = None,
        on_done: Optional[Callable[[], None]] = None,
    ) -> None:
        """收起：高度收回 + 尾段淡出，收到最小尺寸直接销毁。"""
        self.finish_close()
        width, height, left, top, slide, below = box
        self._closing = window
        started = time.perf_counter()
        border_removed = False

        def step() -> None:
            nonlocal border_removed
            self._close_job = None
            if self._closing is not window:
                return
            try:
                alive = bool(window.winfo_exists())
            except tk.TclError:
                alive = False
            if not alive:
                self._closing = None
                return
            ratio = min(1.0, (time.perf_counter() - started) / (CLOSE_MS / 1000.0))
            eased = _ease(ratio)
            offset = int(round(eased * slide))
            current = max(1, int(round(height * (1.0 - eased))))
            alpha = (
                0.0
                if current <= MIN_HEIGHT
                else 1.0
                if current >= FADE_HEIGHT
                else current / FADE_HEIGHT
            )
            current_top = top + offset if below else top + (height - current) - offset
            with contextlib.suppress(tk.TclError):
                window.geometry(f"{width}x{current}+{left}+{current_top}")
            repaint(window)
            if not border_removed and current <= BORDER_OFF_HEIGHT:
                # 窗口底色就是露出的那圈描边；剩很小一块时换成面板色，等于去掉边框
                if panel_color is not None:
                    with contextlib.suppress(tk.TclError):
                        window.configure(fg_color=panel_color)
                border_removed = True
            set_alpha(window, alpha)
            if current <= MIN_HEIGHT:
                self._closing = None
                with contextlib.suppress(Exception):
                    window.destroy()
                if on_done is not None:
                    on_done()
                return
            with contextlib.suppress(tk.TclError):
                self._close_job = self._owner.after(STEP_MS, step)

        set_alpha(window, 1.0)
        with contextlib.suppress(tk.TclError):
            self._close_job = self._owner.after(1, step)
