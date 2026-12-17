"""外观相关的工具函数：给原生 tk 控件和 canvas 取当前外观的颜色。

``(浅色, 深色)`` 二元组只对 CTk 控件生效；原生控件要在切换后手动重绘。
"""

from __future__ import annotations

import ctypes
import sys
import tkinter as tk
from typing import Optional, Sequence, Union

import customtkinter as ctk

from . import styles
from . import tokens as T
from .tokens import ColorPair

try:  # 内部表：拿得到才能跳过「一次性重绘所有控件」
    from customtkinter.windows.widgets.appearance_mode.appearance_mode_tracker import (
        AppearanceModeTracker,
    )
except Exception:  # noqa: BLE001 - customtkinter 换了内部结构
    AppearanceModeTracker = None  # type: ignore[assignment]

# 颜色令牌：``(浅色, 深色)`` 二元组，或者已经解析好的单值颜色字符串。
ColorToken = Union[str, ColorPair, Sequence[str]]


def is_dark() -> bool:
    """当前是否深色外观。"""
    return ctk.get_appearance_mode() == "Dark"


def is_win11() -> bool:
    """当前系统是不是 Windows 11（build 22000 以上）。

    Win11 上 accent 模糊对普通窗口失效，要用 ``DWMWA_SYSTEMBACKDROP_TYPE``；
    Win10 没有这个属性，仍得走 accent + tint。
    """
    if not sys.platform.startswith("win"):
        return False
    try:
        return sys.getwindowsversion().build >= 22000
    except Exception:  # noqa: BLE001
        return False


def color_of(token: ColorToken) -> str:
    """把颜色令牌取成单个颜色字符串；字符串原样返回。

    兼容调用方自传的色对：``(浅色, 深色)`` 取深色，多项取最后一项。

    参数:
        token: 颜色令牌或色对。

    返回:
        可直接传给 tk 的 ``bg`` / ``fg`` / ``fill`` 等选项。
    """
    if isinstance(token, (tuple, list)):
        values = [str(part) for part in token if part]
        return values[-1] if values else "#000000"
    return token


def parent_bg(master: tk.Misc) -> str:
    """给 canvas 找一个实际背景色：canvas 不认 ``transparent``。

    遇到透明容器就继续往上找，直到第一个不透明的父容器；
    都没有时才回落到卡片色。
    """
    widget: Optional[tk.Misc] = master
    while widget is not None:
        try:
            value = widget.cget("fg_color")
        except Exception:  # noqa: BLE001 - 原生控件没有 fg_color
            value = None
        if isinstance(value, (tuple, list)) and len(value) == 2:
            return color_of(value)
        if isinstance(value, str) and value and value != "transparent":
            return value
        widget = getattr(widget, "master", None)
    return color_of(T.COLOR_CARD)


def sync_draw_size(widget: tk.Misc) -> None:
    """把 CTk 控件的逻辑尺寸对齐到实际像素。

    ``CTkFrame`` 按「逻辑尺寸 × 缩放」画描边，125% 等非整数缩放下底边/右边
    的 1px 可能落在画布外；用实际像素换算回逻辑值即可。
    """
    try:
        width, height = widget.winfo_width(), widget.winfo_height()
    except tk.TclError:
        return
    if width > 1 and height > 1:
        scale = widget._get_widget_scaling()
        widget._current_width = width / scale
        widget._current_height = height / scale


def apply_appearance(mode: str) -> None:
    """切换外观。

    参数:
        mode: ``"dark"`` / ``"light"`` / ``"system"``；只有全小写 ``"light"``
            切浅色，其余（含 ``"system"``）都落深色，与 CTk 行为一致。

    注意:
        原生 tk 控件不会自动变，需把颜色刷新挂到 ``<<AppearanceModeChanged>>``
        回调，或在自己的切换按钮里调用 :func:`repaint_native`。
    """
    ctk.set_appearance_mode("Light" if mode == "light" else "Dark")


def repaint_native(widget: tk.Misc, bg: str) -> None:
    """给原生 tk 控件换底色。

    不走 ``widget.configure(bg=...)``：customtkinter 接管后会走 CTk 重绘路径，
    可能碰到已销毁的子控件报错；直接改 Tcl 选项可绕开。

    参数:
        widget: 任意 tk 控件；已销毁的控件不会抛异常。
        bg: 目标底色，通常是 :func:`color_of` 的返回值。
    """
    try:
        widget.tk.call(widget._w, "configure", "-background", bg)
    except Exception:  # noqa: BLE001 - 控件可能已经销毁
        pass


def _set_dwm_color(
    hwnd: int, attribute: int, color: Optional[ColorToken]
) -> bool:
    """给窗口的某个 DWM 颜色属性上色；不支持就返回 ``False``。

    ``COLORREF`` 是 ``0x00BBGGRR``，与 ``#RRGGBB`` 字节序相反；``color`` 传
    ``None`` 时写 ``DWMWA_COLOR_DEFAULT``，交还系统绘制，玻璃才透得出来。
    """
    try:
        if color is None:
            value = ctypes.c_int(-1)  # 0xFFFFFFFF == DWMWA_COLOR_DEFAULT
        else:
            rgb = color_of(color).lstrip("#")
            red, green, blue = int(rgb[0:2], 16), int(rgb[2:4], 16), int(rgb[4:6], 16)
            value = ctypes.c_int(blue << 16 | green << 8 | red)
        result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
        )
    except Exception:  # noqa: BLE001 - 老系统没有这些属性
        return False
    return result == 0


def set_titlebar_dark(window: tk.Misc, dark: bool, *, glass: bool = False) -> None:
    """把窗口标题栏刷成和界面一致的颜色（仅 Windows 生效）。

    先设 ``DWMWA_USE_IMMERSIVE_DARK_MODE``（老系统只认它），再用 Windows 11
    22H2+ 的 ``DWMWA_CAPTION_COLOR`` / ``DWMWA_BORDER_COLOR`` /
    ``DWMWA_TEXT_COLOR`` 染色，避免浅色下标题栏与内容区几乎同色。

    不走 customtkinter 的 ``_windows_set_titlebar_color``：它会先 ``withdraw()``
    再 ``deiconify()``（会闪），还可能把焦点还给已销毁的控件。

    参数:
        window: 任意顶层窗口（``CTk`` / ``CTkToplevel`` / ``tk.Toplevel``）。
        dark: ``True`` 深色标题栏，``False`` 浅色。
        glass: ``True`` 时不涂标题栏和边框色，交还 DWM；否则一设
            ``CAPTION_COLOR``，玻璃就不透。
    """
    if sys.platform != "win32":
        return
    try:
        hwnd = ctypes.windll.user32.GetParent(window.winfo_id())
        if not hwnd:
            hwnd = window.winfo_id()
        value = ctypes.c_int(1 if dark else 0)
        # 20 是 Windows 10 1809+ 的 DWMWA_USE_IMMERSIVE_DARK_MODE，19 是更早的编号
        for attribute in (20, 19):
            result = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value)
            )
            if result == 0:
                break
    except Exception:  # noqa: BLE001 - 非 Windows 或 DWM 不可用
        return

    if glass:
        # 交还给 DWM：标题栏和边框恢复系统绘制，玻璃才能一直糊到顶上。
        _set_dwm_color(hwnd, 35, None)
        _set_dwm_color(hwnd, 34, None)
        return

    # 和窗口自身的层次对齐：标题栏 = 标题栏色，边框 = 描边色，文字 = 正文色
    from . import tokens as T

    _set_dwm_color(hwnd, 35, T.COLOR_TITLEBAR)  # DWMWA_CAPTION_COLOR
    _set_dwm_color(hwnd, 34, T.COLOR_BORDER)    # DWMWA_BORDER_COLOR
    _set_dwm_color(hwnd, 36, T.COLOR_TEXT)      # DWMWA_TEXT_COLOR


#: 标题栏右侧三个按钮对应的窗口样式位（``GWL_STYLE``）。
_WS_MINIMIZEBOX = 0x00020000
_WS_MAXIMIZEBOX = 0x00010000
_WS_SYSMENU = 0x00080000
_GWL_STYLE = -16
#: ``SWP_NOSIZE | SWP_NOMOVE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED``
_SWP_CAPTION = 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020


def set_caption_buttons(
    window: tk.Misc,
    visible: bool = True,
    *,
    minimize: Optional[bool] = None,
    maximize: Optional[bool] = None,
) -> bool:
    """显示 / 隐藏系统标题栏右侧的最小化、最大化、关闭按钮（仅 Windows）。

    改 ``WS_MINIMIZEBOX`` / ``WS_MAXIMIZEBOX`` / ``WS_SYSMENU`` 三个样式位后，
    用 ``SetWindowPos(..., SWP_FRAMECHANGED)`` 让系统重算非客户区。

    参数:
        window: 任意顶层窗口（``CTk`` / ``CTkToplevel`` / ``tk.Toplevel``）。
        visible: ``False`` 整组隐藏，``True`` 恢复。
        minimize: 单独控制最小化按钮；``None`` 跟随 ``visible``。
        maximize: 单独控制最大化按钮；``None`` 跟随 ``visible``。

    返回:
        ``True`` 表示样式改成功；非 Windows 或调用失败返回 ``False``。

    注意:
        关闭按钮与 ``WS_SYSMENU`` 绑定，去掉会连带左上角图标一起撤掉；
        整组隐藏后只能靠 ``Alt+F4`` 或程序内按钮关闭，系统菜单也不再弹出。
    """
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.windll.user32
        hwnd = user32.GetParent(window.winfo_id())
        if not hwnd:
            hwnd = window.winfo_id()
        getter = getattr(user32, "GetWindowLongPtrW", user32.GetWindowLongW)
        setter = getattr(user32, "SetWindowLongPtrW", user32.SetWindowLongW)
        getter.restype = ctypes.c_ssize_t
        getter.argtypes = [ctypes.c_void_p, ctypes.c_int]
        setter.restype = ctypes.c_ssize_t
        setter.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ssize_t]
        style = int(getter(ctypes.c_void_p(hwnd), _GWL_STYLE) or 0)
        show_min = bool(visible) if minimize is None else bool(minimize)
        show_max = bool(visible) if maximize is None else bool(maximize)
        bits = (
            (_WS_MINIMIZEBOX, show_min),
            (_WS_MAXIMIZEBOX, show_max),
            (_WS_SYSMENU, bool(visible)),
        )
        for bit, on in bits:
            style = (style | bit) if on else (style & ~bit)
        setter(ctypes.c_void_p(hwnd), _GWL_STYLE, style)
        user32.SetWindowPos.argtypes = [
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_int,
            ctypes.c_uint,
        ]
        user32.SetWindowPos.restype = ctypes.c_int
        user32.SetWindowPos(
            ctypes.c_void_p(hwnd),
            ctypes.c_void_p(0),
            0,
            0,
            0,
            0,
            _SWP_CAPTION,
        )
        return True
    except Exception:  # noqa: BLE001 - 非 Windows，或窗口样式被别的程序接管
        return False


def repaint_window(window: tk.Misc, mode: str) -> None:
    """让窗口按新外观重绘一次，不碰子控件。

    直接调 ``CTk._set_appearance_mode`` 会连带处理标题栏
    （见 :func:`set_titlebar_dark`），这里临时关掉，只更新底色。

    参数:
        window: ``CTk`` 窗口。
        mode: ``"Light"`` 或 ``"Dark"``（首字母大写，与 CTk 内部一致）。
    """
    saved = getattr(window, "_deactivate_windows_window_header_manipulation", False)
    try:
        window._deactivate_windows_window_header_manipulation = True
    except Exception:  # noqa: BLE001 - 原生窗口没有这个属性
        pass
    try:
        setter = getattr(window, "_set_appearance_mode", None)
        if callable(setter):
            setter(mode)
    except Exception:  # noqa: BLE001 - 刷新失败不该打断切换
        pass
    finally:
        try:
            window._deactivate_windows_window_header_manipulation = saved
        except Exception:  # noqa: BLE001 - 原生窗口没有这个属性
            pass
    # 底色变了画刷也要换，否则启动/还原时系统仍按旧底色（通常黑色）先擦。
    set_window_brush(window)


def recolor_tree(
    widget: tk.Misc,
    bg: ColorToken,
    mode: Optional[str] = None,
    *,
    deep: bool = True,
) -> None:
    """把一棵控件树的「父底色」刷成 ``bg``，并让 CTk 控件按新外观重绘。

    侧边栏、状态栏这类容器切外观后父底色仍是旧的，而 ``CTkButton`` /
    ``CTkLabel`` 的 ``_bg_color`` 是构造时从父容器取死的，只改父容器会留下色块。

    参数:
        widget: 子树的根，通常是侧边栏容器。
        bg: 新的父底色，通常是 ``COLOR_SIDE`` / ``COLOR_BG``。
        mode: ``"Light"`` / ``"Dark"``；不传按当前外观取。
        deep: 是否递归到子控件内部；默认 ``True``。侧边栏这种容器传 ``False``
            更快，因为 CTk 控件本就会重绘自身画布与文字。
    """
    mode_string = mode or ("Dark" if is_dark() else "Light")
    configure = getattr(widget, "configure", None)
    if callable(configure):
        try:
            configure(bg_color=bg)
        except Exception:  # noqa: BLE001 - 原生控件没有 bg_color
            pass
    setter = getattr(widget, "_set_appearance_mode", None)
    if callable(setter):
        try:
            setter(mode_string)
        except Exception:  # noqa: BLE001
            pass
    for child in widget.winfo_children():
        if deep:
            recolor_tree(child, bg, mode_string)
        else:
            recolor_shallow(child, bg, mode_string)


class freeze_redraw:
    """上下文管理器：切换外观期间挂起窗口重绘，退出时整体重画一次。

    两步之间「外壳新配色、页面旧配色」的中间态会被看到，就是切换时的闪；
    用 ``WM_SETREDRAW`` 挂起绘制，两步做完再一起重画。

    非 Windows 或拿不到窗口句柄时什么也不做，可能仍会闪一下。
    """

    _WM_SETREDRAW = 0x000B
    # RDW_INVALIDATE | RDW_ERASE | RDW_ALLCHILDREN | RDW_UPDATENOW
    _REDRAW_FLAGS = 0x0001 | 0x0004 | 0x0080 | 0x0100

    def __init__(self, window: tk.Misc) -> None:
        self._window = window
        self._hwnd = 0

    def __enter__(self) -> "freeze_redraw":
        if sys.platform == "win32":
            try:
                user32 = ctypes.windll.user32
                hwnd = user32.GetParent(self._window.winfo_id()) or self._window.winfo_id()
                user32.SendMessageW(hwnd, self._WM_SETREDRAW, 0, 0)
                self._hwnd = hwnd
            except Exception:  # noqa: BLE001 - 拿不到句柄就退化成普通切换
                self._hwnd = 0
        return self

    def __exit__(self, *_exc: object) -> bool:
        if self._hwnd:
            try:
                user32 = ctypes.windll.user32
                user32.SendMessageW(self._hwnd, self._WM_SETREDRAW, 1, 0)
                user32.RedrawWindow(self._hwnd, None, None, self._REDRAW_FLAGS)
            except Exception:  # noqa: BLE001
                pass
            self._hwnd = 0
        return False


def recolor_shallow(widget: tk.Misc, bg: ColorToken, mode: str) -> None:
    """只刷这一个控件（不再往下递归），配合 ``recolor_tree(deep=False)``。"""
    configure = getattr(widget, "configure", None)
    if callable(configure):
        try:
            configure(bg_color=bg)
        except Exception:  # noqa: BLE001 - 原生控件没有 bg_color
            pass
    setter = getattr(widget, "_set_appearance_mode", None)
    if callable(setter):
        try:
            setter(mode)
        except Exception:  # noqa: BLE001
            pass


def apply_appearance_fast(mode: str, *, window: Optional[tk.Misc] = None) -> None:
    """切换外观，但**不让已有控件重绘**——「切主题不卡」的关键。

    ``ctk.set_appearance_mode()`` 会遍历 ``AppearanceModeTracker`` 里注册的所有
    控件逐个重绘，一千多个要 380 ms 左右，整窗僵住。这里先清空注册表再调用：
    全局状态照常更新，已有控件不重绘，由调用方决定重建哪些。

    注意:
        调用后**已有控件仍是旧配色**，不重建/重绘会半新半旧。

    参数:
        mode: ``"light"`` / ``"dark"`` / ``"system"``，语义同 :func:`apply_appearance`。
        window: 传了就把窗口自己也刷一遍（底色 + 标题栏颜色）。
    """
    target = "Light" if mode == "light" else "Dark"
    callbacks = None
    if AppearanceModeTracker is not None:
        callbacks = getattr(AppearanceModeTracker, "callback_list", None)

    if callbacks is None:
        # 内部结构变了：退回官方做法，慢但一定正确
        apply_appearance(mode)
    else:
        saved = list(callbacks)
        callbacks.clear()
        try:
            ctk.set_appearance_mode(target)
        finally:
            callbacks.extend(saved)

    if window is not None:
        repaint_window(window, target)
        set_titlebar_dark(
            window, target == "Dark", glass=current_backdrop() == "acrylic"
        )


#: 窗口类背景画刷：hwnd -> HBRUSH。换主题时替换，旧刷在这里删。
_WINDOW_BRUSHES: dict = {}
_GCLP_HBRBACKGROUND = -10


def _colorref(color: str) -> int:
    """``#RRGGBB`` -> Win32 ``COLORREF``（``0x00BBGGRR``）。"""
    rgb = color.lstrip("#")
    red, green, blue = int(rgb[0:2], 16), int(rgb[2:4], 16), int(rgb[4:6], 16)
    return blue << 16 | green << 8 | red


def set_window_brush(window: tk.Misc, color: Optional[str] = None) -> bool:
    """把顶层窗口类的背景画刷换成 ``color``（默认当前窗口底色）。

    Windows 在启动、最大化、还原、焦点切换时会先用窗口类画刷擦一遍；Tk 的
    ``TkTopLevel`` 没有画刷，系统按黑色擦，会闪一块黑，换掉后首帧就是底色。

    参数:
        window: 任意顶层窗口（``CTk`` / ``CTkToplevel`` / ``tk.Toplevel``）。
        color: ``#RRGGBB``；不传取 ``tokens.COLOR_BG`` 的当前外观值。

    返回:
        成功返回 ``True``；非 Windows 或 API 不可用返回 ``False``。

    注意:
        窗口类进程内共享，设置一次后所有 ``TkTopLevel`` 都用这个底色；
        多个 App 用不同主题时以最后一次为准。
    """
    if sys.platform != "win32":
        return False
    try:
        from ctypes import wintypes

        from . import tokens as T

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        setter = getattr(user32, "SetClassLongPtrW", user32.SetClassLongW)
        setter.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p]
        setter.restype = ctypes.c_void_p
        gdi32.CreateSolidBrush.argtypes = [wintypes.DWORD]
        gdi32.CreateSolidBrush.restype = wintypes.HBRUSH
        gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
        gdi32.DeleteObject.restype = wintypes.BOOL

        hwnd = user32.GetParent(window.winfo_id())
        if not hwnd:
            # 窗口还没建出 wrapper：先不设，等映射后的 _refresh_titlebar 再补。
            return False
        if color is None:
            color = color_of(T.COLOR_BG)
        brush = gdi32.CreateSolidBrush(_colorref(color))
        if not brush:
            return False
        previous = _WINDOW_BRUSHES.get(hwnd)
        setter(hwnd, _GCLP_HBRBACKGROUND, brush)
        _WINDOW_BRUSHES[hwnd] = brush
        if previous:
            gdi32.DeleteObject(previous)
        return True
    except Exception:  # noqa: BLE001 - 非 Windows、老系统或 Tk 窗口还没建好
        return False


# ---- 玻璃外观 ----
# 模块加载时的普通底色：从玻璃切回来时用，避免「普通色 = 玻璃色」。
_BASE_BG = T.COLOR_BG
_BASE_SIDE = T.COLOR_SIDE
_backdrop = "none"
# 当前玻璃模式铺的透明键色，运行时换色要把它保住。
_veil = "#000000"

#: 接受的玻璃模式写法（小写比较，中文不受 lower 影响）。
_GLASS_ALIASES = {"acrylic", "glass", "玻璃", "毛玻璃", "磨砂"}


def current_backdrop() -> str:
    """当前底色模式：``"none"`` 或 ``"acrylic"``。"""
    return _backdrop


def current_veil() -> str:
    """玻璃模式下铺在窗口底 / 侧边栏的透明键色，普通模式返回 ``"#000000"``。"""
    return _veil


def rebase_token(name: str, value: ColorToken) -> None:
    """改某个颜色令牌在**普通底色**下的基准值。

    关玻璃时 ``COLOR_BG`` / ``COLOR_SIDE`` 会还原成进玻璃前的值；运行时换色后
    不同步基准，一关玻璃用户挑的颜色就丢了。

    参数:
        name: 令牌名，例如 ``"COLOR_BG"``。
        value: 新的颜色字符串。
    """
    global _BASE_BG, _BASE_SIDE

    if name == "COLOR_BG":
        _BASE_BG = value
    elif name == "COLOR_SIDE":
        _BASE_SIDE = value


def apply_backdrop(mode: str = "none", veil: str = "#000000") -> str:
    """把全局底色在「普通」和「玻璃」之间切换，返回实际生效的模式。

    玻璃模式下 ``tokens.COLOR_BG`` / ``COLOR_SIDE`` 换成 ``veil``：DWM 的
    acrylic 把**纯黑**像素当透明，窗口底和侧边栏透出桌面模糊；卡片、输入框
    仍是实色。

    ``veil`` 是透明键色，DWM 只认纯黑为全透明，换成近黑或深灰就成实色面板。

    只改颜色令牌，**已建好的控件不会自己变**，调用方要接着重建外壳和页面。

    参数:
        mode: ``"none"`` 关闭；``"acrylic"``（也接受 ``"glass"`` / ``"毛玻璃"``）开启。
        veil: 玻璃模式下铺在窗口底/侧边栏/页面底的颜色，``"#RRGGBB"``。

    返回:
        实际生效的模式，``"none"`` 或 ``"acrylic"``。
    """
    global _backdrop, _veil
    wanted = "acrylic" if str(mode).strip().lower() in _GLASS_ALIASES else "none"
    if wanted == "acrylic":
        _veil = veil
        T.COLOR_BG = veil
        T.COLOR_SIDE = veil
    else:
        T.COLOR_BG = _BASE_BG
        T.COLOR_SIDE = _BASE_SIDE
    styles.refresh_tokens()
    _backdrop = wanted
    return _backdrop
