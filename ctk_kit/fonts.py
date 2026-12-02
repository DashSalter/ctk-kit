"""共享字体：同一种字体规格只建一个 ``CTkFont`` 实例。

CTk 控件接受 tuple 字体时会各自创建一个 ``tkinter.font.Font``；页面反复
重建时，同一行字会留下很多重复的字体对象。这里按规格缓存，库内控件的
默认字体都走同一份，重建页面时直接复用。

另外提供一个「临时换全局字体」的入口 :func:`apply_fonts`：改
``tokens.FONT_NAME`` / 缩放全部字号，并让窗口里已经建好的控件立即跟着变。
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from typing import Dict, Iterable, List, Optional, Tuple

import customtkinter as ctk

from . import tokens

_CACHE: Dict[Tuple, ctk.CTkFont] = {}
_ROOT = None

#: CTk 控件的基类（``CTkWidget`` 在 6.x 里没有导出，直接拿 CTkBaseClass）。
_CTk_WIDGETS = ctk.CTkBaseClass


def get_font(spec) -> ctk.CTkFont:
    """取某个字体规格对应的共享 ``CTkFont``，第一次调用时创建。

    参数:
        spec: ``(family, size)`` 或 ``(family, size, weight)`` 形式的元组，
            与 :mod:`ctk_kit.tokens` 里的 ``FONT_*`` 常量一致。

    返回:
        可被多个控件同时引用的 ``CTkFont`` 实例。
    """
    global _ROOT
    # 字体对象绑定在 Tk 解释器上：换了 root（比如关窗后重新建 App）就清空，
    # 否则新控件会引用上一个 root 里已经销毁的字体。
    root = tk._default_root
    if root is not _ROOT:
        _CACHE.clear()
        _ROOT = root
    key = tuple(spec)
    font = _CACHE.get(key)
    if font is None:
        family = key[0]
        size = int(key[1])
        weight = key[2] if len(key) > 2 else "normal"
        font = ctk.CTkFont(family=family, size=size, weight=weight)
        _CACHE[key] = font
    return font


def measure_text(text: str, font: ctk.CTkFont) -> int:
    """量一行文字在当前字体下的宽度（逻辑像素）。

    比 ``update_idletasks()`` + ``winfo_reqwidth()`` 便宜：不触发几何重排，
    也不要求控件已经显示。按文字定宽的组件（徽标、标签）用它算宽度。
    """
    return font.measure(text)


def families() -> List[str]:
    """系统里已经装好的字体族名（按名字排序）。

    没有 root 时先临时建一个再销毁，所以可以在窗口建起来之前调用。
    """
    root = tk._default_root
    temp = None
    if root is None:
        temp = tk.Tk()
        temp.withdraw()
        root = temp
    try:
        # "@" 开头的是 Windows 的竖排字体变体，列表里不列。
        return sorted(
            str(name) for name in tkfont.families(root) if not str(name).startswith("@")
        )
    finally:
        if temp is not None:
            temp.destroy()


#: 常用字体族：演示页的下拉只列这些，实际只显示系统里装了的。
COMMON_FAMILIES: List[str] = [
    "微软雅黑",
    "等线",
    "宋体",
    "黑体",
    "楷体",
    "仿宋",
    "Consolas",
    "Cascadia Code",
    "Segoe UI",
    "Arial",
    "Tahoma",
    "Verdana",
    "Georgia",
    "Times New Roman",
]


def common_families() -> List[str]:
    """常用字体族里系统真正装了的那些（保持 :data:`COMMON_FAMILIES` 的顺序）。"""
    installed = set(families())
    return [name for name in COMMON_FAMILIES if name in installed]


def _widgets(root) -> Iterable[tk.Misc]:
    """深度遍历根窗口下的所有控件（含 CTk 内部嵌套的 tk 子控件）。"""
    stack = [root]
    while stack:
        widget = stack.pop()
        yield widget
        try:
            stack.extend(widget.winfo_children())
        except tk.TclError:
            continue


def _library_fonts(root) -> List[ctk.CTkFont]:
    """根窗口下所有「字体族等于库令牌族」的 ``CTkFont``（去重）。"""
    found: Dict[int, ctk.CTkFont] = {}
    family = tokens.FONT_NAME
    for widget in _widgets(root):
        font = getattr(widget, "_font", None)
        if not isinstance(font, ctk.CTkFont):
            continue
        try:
            if font.cget("family") != family:
                continue
        except (tk.TclError, ValueError):
            continue
        found[id(font)] = font
    return list(found.values())


def _widget_fonts(
    root, library: Optional[str] = None
) -> List[Tuple[tk.Misc, Optional[ctk.CTkFont]]]:
    """根窗口下所有「字体挂在控件上」的对象（控件, 字体或 ``None``）。

    CTk 控件不一定把字体存在 ``_font`` 里（按钮放在 ``_text_label`` 上），
    按钮的文字又挂在内部的原生 tk 标签上（字体是 ``"族名 -16"`` 字符串）。
    这些都要收进来，``None`` 表示「用 ``cget("font")`` 现取」。
    """
    found: List[Tuple[tk.Misc, Optional[ctk.CTkFont]]] = []
    for widget in _widgets(root):
        seen = set()
        holders = [
            widget,
            getattr(widget, "_text_label", None),
            getattr(widget, "_label", None),
        ]
        try:
            holders.extend(widget.winfo_children())
        except tk.TclError:
            pass
        for holder in holders:
            if not isinstance(holder, tk.Misc) or id(holder) in seen:
                continue
            seen.add(id(holder))
            font = getattr(holder, "_font", None)
            if isinstance(font, ctk.CTkFont) and _is_library_font(font, library):
                found.append((holder, font))
                continue
            # 原生 tk 标签：字体是字符串，只有「族名是库令牌族」或还没定族
            # （tk 默认字体）才换，调用方自己指定的字体不动。
            try:
                spec = holder.cget("font")
            except (tk.TclError, ValueError, TypeError):
                continue
            text = str(spec)
            if text.split(" ")[0] != (library or tokens.FONT_NAME):
                continue
            found.append((holder, None))
    return found


def _set_private(obj, name: str, value) -> None:
    """写控件的私有属性；setter 是只读属性时退回写 ``__dict__``。"""
    try:
        setattr(obj, name, value)
    except (AttributeError, TypeError):
        obj.__dict__[name] = value


def _font_size_of(spec) -> Optional[int]:
    """从 tk 字体描述里取字号：``"微软雅黑 -16"`` → 16，取不到返回 ``None``。"""
    if isinstance(spec, str):
        for part in reversed(spec.split()):
            try:
                return abs(int(part))
            except ValueError:
                continue
        return None
    if isinstance(spec, (tuple, list)) and len(spec) >= 2:
        try:
            return abs(int(spec[1]))
        except (TypeError, ValueError):
            return None
    return None


def _is_library_font(font: ctk.CTkFont, family: Optional[str]) -> bool:
    """字体族是不是库令牌族的（或者族名取不到时按尺寸/字重猜不到，直接放过）。"""
    if family is None:
        return False
    if _family_of(font) == family:
        return True
    # CTkFont 的 family 取不到真实族名时（返回空串），按 size/weight 匹配令牌。
    try:
        size = int(font.cget("size"))
    except (tk.TclError, ValueError):
        return False
    for token in _font_tokens():
        spec = getattr(tokens, token)
        if int(spec[1]) == abs(size):
            return True
    return False


def apply_fonts(family: Optional[str] = None, *, scale: Optional[float] = None) -> bool:
    """临时切换全局字体族 / 字号缩放，并让已建好的控件立即跟着变。

    做两件事：

    1. 调 :func:`ctk_kit.tokens.set_font_family` 重算 ``FONT_*`` 令牌；
    2. 清掉共享字体缓存，把窗口里原本走库令牌字体的控件换成新令牌字体。

    只动「字体族等于库令牌族」的对象；调用方自己指定的其它字体不受影响。
    换完需要 ``update_idletasks()``（或等下一帧）才会看到重排结果。

    参数:
        family: 字体族名；``None`` 表示只改字号缩放。
        scale: 字号缩放倍数，``1.0`` 为默认；``None`` 表示沿用当前倍数。

    返回:
        是否发生了改动（``False`` 表示参数和当前完全一样，什么也没做）。
    """
    old_family = tokens.FONT_NAME
    root = tk._default_root

    # 先把窗口里走库字体的控件记下来，再换令牌（换完就认不出来了）。
    wearing: List[Tuple[tk.Misc, Optional[ctk.CTkFont]]] = []
    if root is not None:
        wearing = _widget_fonts(root, old_family)

    changed = tokens.set_font_family(family or old_family, scale=scale)
    if not changed:
        return False

    _CACHE.clear()
    family_now = tokens.FONT_NAME
    # 每个令牌建一份共享字体；控件按原字号找对应令牌（同号不同字重各一份）。
    built: Dict[Tuple[str, int, str], ctk.CTkFont] = {}
    for token in _font_tokens():
        spec = getattr(tokens, token)
        built[(spec[0], int(spec[1]), spec[2] if len(spec) > 2 else "normal")] = get_font(spec)

    # 控件级重设：字体存成 tuple 的控件（按钮、标签、开关的私有标签）要把
    # 令牌 tuple 换掉，光改 font 对象不够。
    def refresh(holder, font=None) -> None:
        size = weight = None
        if isinstance(font, ctk.CTkFont):
            try:
                size = abs(int(font.cget("size")))
                weight = str(font.cget("weight"))
            except (tk.TclError, ValueError):
                return
        elif isinstance(holder, tk.Misc):
            # 内部原生标签：字体是 "族名 字号" 形式的字符串，按 Pixels 负号判断。
            try:
                spec = holder.cget("font")
            except (tk.TclError, TypeError):
                return
            size = _font_size_of(spec)
            if size is None:
                return
            weight = "bold" if isinstance(spec, str) and "bold" in spec.split() else "normal"
        else:
            return
        target = _pick_built(built, family_now, size, weight)
        if target is None:
            return
        if isinstance(holder, _CTk_WIDGETS):
            try:
                # 控件的私有属性，不是控件选项：不走 configure，直接写，
                # customtkinter 下次重绘时按它重建标签。
                _set_private(holder, "_font", target)
            except (AttributeError, TypeError):
                pass
            for attr in ("_text_label", "_label"):
                inner = getattr(holder, attr, None)
                if isinstance(inner, tk.Misc):
                    try:
                        inner.configure(font=target)
                    except (tk.TclError, ValueError, TypeError):
                        pass
            return
        try:
            holder.configure(font=target)
        except (tk.TclError, ValueError, TypeError):
            pass

    for holder, font in wearing:
        refresh(holder, font)

    # 按钮这类控件换完外层的 tuple 后会重建内部标签，再刷一遍内层。
    if root is not None:
        for holder, font in _widget_fonts(root, family_now):
            refresh(holder, font)
    return True


def _pick_built(
    built: Dict[Tuple[str, int, str], ctk.CTkFont],
    family: str,
    size: int,
    weight: str,
) -> Optional[ctk.CTkFont]:
    """按字号找令牌字体；找不到精确字号时退回同字重里最接近的。

    按钮内部的标签字体是「物理像素」写法（``微软雅黑 -16`` = 13pt × 1.25），
    和令牌的逻辑字号（13）对不上，所以不能只做精确匹配。
    """
    target = built.get((family, size, weight)) or built.get((family, size, "normal"))
    if target is not None:
        return target
    sizes = sorted({key[1] for key in built if key[2] == weight})
    if not sizes:
        sizes = sorted({key[1] for key in built})
    if not sizes:
        return None
    best = min(sizes, key=lambda value: abs(value - size))
    return built.get((family, best, weight)) or built.get((family, best, "normal"))


def _family_of(font: ctk.CTkFont) -> Optional[str]:
    """字体对象当前的族名；取不到返回 ``None``。"""
    try:
        return str(font.cget("family"))
    except (tk.TclError, ValueError):
        return None


def _font_tokens() -> List[str]:
    """``tokens`` 里所有 ``FONT_`` 开头的字体令牌名。"""
    return [name for name in dir(tokens) if name.startswith("FONT_") and name != "FONT_NAME"]
