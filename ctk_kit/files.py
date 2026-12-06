"""文件与文件夹选择：路径输入框、拖放取路径。

拖放依赖可选的 ``tkinterdnd2``（``pip install "ctk-kit[dnd]"``）。没装时
``PathField`` 仍能点按钮选择，``DropZone`` 会显示成不可拖的提示。
"""

from __future__ import annotations

import contextlib
import tkinter as tk
from pathlib import Path
from tkinter import filedialog
from typing import Any, Callable, Optional

import customtkinter as ctk

from . import tokens as T
from .fonts import get_font
from .sugar import Valuable
from .inputs import CTkEntry

try:  # pragma: no cover - 取决于有没有装可选依赖
    from tkinterdnd2 import DND_FILES, TkinterDnD
except ImportError:  # pragma: no cover
    DND_FILES = None  # type: ignore[assignment]
    TkinterDnD = None  # type: ignore[assignment]

PathMode = str  # "file" | "folder"

_DND_ROOTS: dict = {}


def has_dnd() -> bool:
    """当前环境能不能拖放（装了 tkinterdnd2 才为真）。"""
    return TkinterDnD is not None


def pick_path(
    master: tk.Misc,
    *,
    mode: PathMode = "file",
    title: Optional[str] = None,
    initialdir: Optional[str] = None,
    filetypes: Optional[list] = None,
) -> str:
    """弹系统对话框选文件或文件夹，取消返回空字符串。"""
    if mode == "folder":
        return filedialog.askdirectory(
            parent=master,
            title=title or "选择文件夹",
            initialdir=initialdir,
            mustexist=True,
        )
    return filedialog.askopenfilename(
        parent=master,
        title=title or "选择文件",
        initialdir=initialdir,
        filetypes=filetypes or [("所有文件", "*.*")],
    )


def _ensure_dnd(root: tk.Misc) -> bool:
    """在给定 Tk 根上加载一次 tkdnd 扩展，返回是否可用。"""
    if TkinterDnD is None:
        return False
    key = str(root)
    if key in _DND_ROOTS:
        return _DND_ROOTS[key]
    ok = True
    try:
        TkinterDnD._require(root)
    except Exception:
        ok = False
    _DND_ROOTS[key] = ok
    return ok


def _first_path(widget: tk.Misc, data: str) -> str:
    """tkdnd 给的是 Tcl 列表字符串，取第一个条目。"""
    try:
        items = widget.tk.splitlist(data)
    except tk.TclError:
        items = [data]
    return str(items[0]) if items else ""


def _drop_targets(widget: tk.Misc) -> list:
    """CTk 控件的可见部分是内部 canvas，只注册外层收不到 drop。"""
    targets = [widget]
    for name in ("_canvas", "_parent_frame", "_entry", "_textbox"):
        inner = getattr(widget, name, None)
        if inner is not None and hasattr(inner, "winfo_id"):
            targets.append(inner)
    return targets


def register_drop(widget: tk.Misc, on_path: Callable[[str], None]) -> bool:
    """让控件接住拖进来的文件/文件夹，成功返回 True。"""
    root = widget.winfo_toplevel()
    if not _ensure_dnd(root):
        return False

    def handler(event: Any) -> str:
        """拖放回调：取第一个路径交给 ``on_path``，返回拖放动作。"""
        path = _first_path(widget, event.data)
        if path:
            on_path(path)
        return getattr(event, "action", "copy")

    registered = False
    for target in _drop_targets(widget):
        try:
            target.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
            target.dnd_bind("<<Drop>>", handler)  # type: ignore[attr-defined]
        except Exception:
            continue
        registered = True
    return registered


class PathField(Valuable, ctk.CTkFrame):
    """带内嵌浏览图标的路径输入框。

    ``mode="file"`` 选文件，``mode="folder"`` 选文件夹；右侧图标跟着 mode
    显示文件 / 文件夹图标，点它等同于点「浏览」。``accept_drop=True`` 时
    还可以把文件/文件夹拖到输入框里。``on_pick`` 只在浏览或拖放选定路径时
    触发，手工输入不会触发，适合「选完就自动读取」。

    ``filetypes`` 只在 ``mode="file"`` 时生效，格式和
    ``filedialog.askopenfilename`` 一样：``[("图片", "*.png *.jpg"),
    ("所有文件", "*.*")]``。
    """

    #: 右侧浏览图标的背景边长与图标边长（逻辑像素）。
    _ICON_SIZE = 28
    _ICON_GLYPH = 16

    def __init__(
        self,
        master: tk.Misc,
        *,
        mode: PathMode = "file",
        placeholder: str = "",
        height: int = 38,
        width: Optional[int] = None,
        filetypes: Optional[list[tuple[str, str]]] = None,
        title: Optional[str] = None,
        on_change: Optional[Callable[[str], None]] = None,
        on_pick: Optional[Callable[[str], None]] = None,
        accept_drop: bool = True,
        readonly: bool = False,
        **kwargs: Any,
    ) -> None:
        """建带内嵌浏览图标的路径输入框；``accept_drop`` 为真时再挂拖放。"""
        kwargs.setdefault("fg_color", T.COLOR_INPUT)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", T.COLOR_BORDER_INPUT)
        kwargs.setdefault("corner_radius", T.RADIUS_SMALL)
        super().__init__(master, height=height, **kwargs)
        # 和密码框同一个坑：绘制高度取整到偶数，奇数物理像素时底边描边会被裁掉
        self._draw_engine.set_round_to_even_numbers(False, False)
        self._draw()
        # 传了 width 就固定整块宽度（图标 + 输入框），不传仍由内容撑开
        if width is not None:
            self.configure(width=width)
            self.pack_propagate(False)
        self._mode = mode
        self._title = title
        self._filetypes = filetypes
        self._on_change = on_change
        self._on_pick = on_pick
        self._readonly = bool(readonly)

        # 和密码框的眼睛一样：图标先占右侧，输入框最后 pack 吃掉剩余宽度，
        # 固定宽度时图标不会被挤掉。
        from .buttons import IconButton

        self.entry = CTkEntry(
            self,
            fg_color="transparent",
            border_width=0,
            corner_radius=0,
            height=height,
            placeholder=placeholder,
        )
        self.button = IconButton(
            self,
            "folder" if mode == "folder" else "file",
            self.browse,
            size=self._ICON_SIZE,
            icon_size=self._ICON_GLYPH,
        )
        self.button.pack(side="right", padx=(0, 6))
        self.entry.pack(
            side="left", fill="both", expand=True, padx=(6, 4), pady=1
        )

        self.entry.bind("<KeyRelease>", lambda _e: self._changed(), add="+")
        self.entry.bind("<FocusOut>", lambda _e: self._changed(), add="+")
        self.droppable = False
        if accept_drop:
            self.droppable = register_drop(self.entry, self._dropped)
        if self._readonly:
            self._apply_readonly()

    # --- 对外 ---
    def get(self) -> str:
        """当前输入框里的路径。"""
        return self.entry.get()

    def set_readonly(self, flag: bool = True) -> "PathField":
        """开关只读：只读时不能改内容，也不能点右侧浏览图标。"""
        self._readonly = bool(flag)
        self._apply_readonly()
        return self

    def is_readonly(self) -> bool:
        """当前是否只读。"""
        return bool(getattr(self, "_readonly", False))

    def _apply_readonly(self) -> None:
        """只读时输入框拒收键盘；浏览图标点击会被 :meth:`browse` 拦掉。"""
        try:
            self.entry.configure(
                state="readonly" if self.is_readonly() else "normal"
            )
        except (tk.TclError, ValueError):
            return

    @contextlib.contextmanager
    def unlocked(self):
        """临时解除只读：解锁的是里面那个输入框。"""
        readonly = self.is_readonly()
        if readonly:
            with contextlib.suppress(Exception):
                self.entry.configure(state="normal")
        try:
            yield self
        finally:
            if readonly:
                with contextlib.suppress(Exception):
                    self.entry.configure(state="readonly")

    def set(self, path: str) -> None:
        """覆盖输入框内容并触发 ``on_change``。"""
        with self.unlocked():
            self.entry.delete(0, "end")
            if path:
                self.entry.insert(0, path)
        self._changed()

    def clear(self) -> None:
        """清空路径，等价于 ``set("")``（会触发 ``on_change``）。"""
        self.set("")

    def bind_config(self, target: Any, *, on_error: Any = None) -> Any:
        """把路径绑定到 conf_base 的 ``str`` 配置项，双向同步。

        配置值变化会写进输入框；键入、浏览或拖放选定的路径会立刻写回配置。
        返回绑定对象，需要提前解绑时调用它的 ``close()``。
        """
        from .config_bind import bind_config

        return bind_config(self, target, on_error=on_error)

    def unbind_config(self) -> None:
        """解除 :meth:`bind_config` 建立的双向绑定。"""
        from .config_bind import unbind_config

        unbind_config(self)

    def _draw(self, no_color_updates: bool = False) -> None:
        """按实际像素尺寸重算逻辑尺寸，避免非整数缩放下底边少 1px。

        和带眼睛的密码框同一个处理：``CTkFrame`` 用「逻辑尺寸 × 缩放」
        画描边，125% 下乘积可能落在画布最后一像素以外。
        """
        try:
            width, height = self.winfo_width(), self.winfo_height()
        except tk.TclError:
            width, height = 0, 0
        if width > 1 and height > 1:
            scale = self._get_widget_scaling()
            self._current_width = width / scale
            self._current_height = height / scale
        super()._draw(no_color_updates)

    def browse(self) -> str:
        """弹对话框；选中就把路径写进输入框并返回，取消返回空串。"""
        if self.is_readonly():
            return ""
        current = self.get()
        picked = pick_path(
            self,
            mode=self._mode,
            title=self._title,
            initialdir=current or None,
            filetypes=self._filetypes,
        )
        if picked:
            self.set(picked)
            self._picked(picked)
        return picked

    def _dropped(self, path: str) -> None:
        """拖放回调：直接把路径写进输入框；只读时忽略。"""
        if self.is_readonly():
            return
        self.set(path)
        self._picked(path)

    def _picked(self, path: str) -> None:
        """通过浏览或拖放选定路径时通知 ``on_pick``。"""
        if self._on_pick is not None:
            self._on_pick(path)

    def _changed(self) -> None:
        """输入内容变了：把最新值交给 ``on_change``。"""
        if self._on_change is not None:
            self._on_change(self.get())


class DropZone(ctk.CTkFrame):
    """把文件或文件夹拖进来的区域，松手后回调路径。

    ``mode="any"`` 文件与文件夹都收，``"file"`` / ``"folder"`` 只收对应类型。
    """

    def __init__(
        self,
        master: tk.Misc,
        on_path: Callable[[str], None],
        *,
        mode: PathMode = "any",
        height: int = 96,
        text: str = "把文件或文件夹拖到这里",
        hint: str = "",
        **kwargs: Any,
    ) -> None:
        """建拖放区；系统不支持拖放时显示安装提示。"""
        kwargs.setdefault("fg_color", T.COLOR_SOFT)
        kwargs.setdefault("corner_radius", T.RADIUS_MEDIUM)
        super().__init__(master, height=height, **kwargs)
        self._mode = mode
        self._on_path = on_path

        self.label = ctk.CTkLabel(
            self,
            text=text,
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_MUTED,
        )
        self.label.pack(expand=True, side="top", pady=(14, 0))
        self.hint = ctk.CTkLabel(
            self,
            text=hint,
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_FAINT,
        )
        self.hint.pack(side="top", pady=(2, 14))
        if not hint:
            self.hint.pack_forget()
        self.pack_propagate(False)

        self.droppable = self._setup_drop()
        if self.droppable:
            self.label.configure(text=text)
        else:
            self.label.configure(
                text="拖放需要 tkinterdnd2：pip install \"ctk-kit[dnd]\"",
                text_color=T.COLOR_FAINT,
            )

    def _setup_drop(self) -> bool:
        """给内部目标挂拖放事件；返回是否至少挂上一个。"""
        root = self.winfo_toplevel()
        if not _ensure_dnd(root):
            return False

        def on_drop(event: Any) -> str:
            """松手回调：取消高亮，路径合法就交给 ``_dropped``。"""
            self._highlight(False)
            path = _first_path(self, event.data)
            if path:
                self._dropped(path)
            return getattr(event, "action", "copy")

        registered = False
        for target in _drop_targets(self):
            try:
                target.drop_target_register(DND_FILES)  # type: ignore[attr-defined]
                target.dnd_bind("<<Drop>>", on_drop)  # type: ignore[attr-defined]
                target.dnd_bind("<<DropEnter>>", lambda _e: self._highlight(True))  # type: ignore[attr-defined]
                target.dnd_bind("<<DropLeave>>", lambda _e: self._highlight(False))  # type: ignore[attr-defined]
            except Exception:
                continue
            registered = True
        return registered

    def _highlight(self, active: bool) -> None:
        """拖动经过时换高亮底色，离开时恢复。"""
        self.configure(fg_color=T.COLOR_HOVER_FAINT if active else T.COLOR_SOFT)

    def _dropped(self, path: str) -> None:
        """按 ``mode`` 过滤路径后交给 ``on_path``。"""
        self._highlight(False)
        try:
            is_dir = Path(path).is_dir()
        except OSError:
            is_dir = False
        if self._mode == "file" and is_dir:
            return
        if self._mode == "folder" and not is_dir:
            return
        self._on_path(path)
