"""下拉输入框：输入框 + 右侧箭头，候选用 UI Kit 自己的卡片弹出。

不能用 ``CTkComboBox``：它底层是 tkinter.Menu，白边直角和这套深色卡片对不上。
"""

from __future__ import annotations

import contextlib
import sys
import time
import tkinter as tk
from typing import Any, Callable, Mapping, Optional, Sequence

import customtkinter as ctk

from . import tokens as T
from ._unfold import set_alpha
from .chain import Chainable
from .core.glass import backdrop_image
from .popup import round_window_corners, set_glass_geometry
from .fonts import get_font
from .inputs import CTkEntry
from .sugar import Enablable, Textual
from .theme import color_of, current_backdrop
from .core.win32 import acrylic_window, clear_window_alpha

_ARROW_CLOSED = "▼"
_ARROW_OPEN = "▲"
#: 展开 / 收起箭头的内置图标与逻辑尺寸。
_ARROW_CLOSED_ICON = "chevron-down"
_ARROW_OPEN_ICON = "chevron-up"
_ARROW_ICON_SIZE = 14

# 面板最多铺几行，超出就在面板内部滚动
_MAX_VISIBLE_ROWS = 8
# 控件位置轮询间隔（毫秒）：页面滚动不会触发 <Configure>，只能主动看
_FOLLOW_MS = 60
# 窗口正在被拖动缩放时，面板保持不动，停手这么久之后再归位（秒）
_RESIZE_QUIET = 0.30
# 面板与输入框之间的间隙（逻辑像素）
# 面板底色和悬停色，跟右键菜单（context_menu._MENU_BG / _MENU_HOVER）保持一致。
_PANEL_BG = "#2B2B2B"
_PANEL_HOVER = "#575A63"
#: 已选中候选行的底色：比悬停色暗一档，扫过时还能再亮一下。
_SELECTED_ROW_BG = "#464A54"
# 候选行右侧标签最多显示多少字符，超出截断，避免把值文字挤没
_TAG_MAX_CHARS = 20


def _join_tags(tags: Sequence[str]) -> str:
    """把标签列表拼成一行；太长时截断加省略号。"""
    text = " · ".join(tags)
    return text if len(text) <= _TAG_MAX_CHARS else text[: _TAG_MAX_CHARS - 1] + "…"


def _arrow_icon(name: str, color: str) -> Optional[Any]:
    """按名字取内置箭头图标；没装 Pillow 或缺图标时返回 ``None``，退回文字三角。"""
    try:
        from .icons import icon

        return icon(name, _ARROW_ICON_SIZE, color=color, dark_color=color)
    except Exception:  # noqa: BLE001 - 图标只是装饰，缺了不影响功能
        return None


def _pointer_inside(widget: tk.Misc) -> bool:
    """指针是否还在这个控件（或它的子控件）上。"""
    try:
        x, y = widget.winfo_pointerxy()
        under = widget.winfo_containing(x, y)
    except tk.TclError:
        return False
    if under is None:
        return False
    name = str(under)
    path = str(widget)
    return name == path or name.startswith(path + ".")


_PANEL_GAP = 2
# 打开面板的入场动画：淡入 + 高度展开 + 轻微位移（毫秒 / 每次间隔 / 位移逻辑像素）
_OPEN_ANIM_MS = 260
_OPEN_ANIM_STEP = 16
_OPEN_SLIDE = 6
# 收起动画：高度收回 + 尾段淡出，收到最小尺寸直接销毁
_CLOSE_ANIM_MS = 320
#: 收起时高度缩到这个值（逻辑像素）开始淡出，按剩余高度线性变淡，
#: 淡出过程占收起时间的一半以上，看起来更缓
_CLOSE_FADE_HEIGHT = 80


class _PopupList(tk.Frame):
    """面板里的候选列表：内容超出时自己滚动。

    不用 ``CTkScrollableFrame``：它内部 ``bind_all`` 抢全应用的滚轮，反复开关
    会留下幽灵绑定；这里只绑自己的 canvas。
    """

    def __init__(self, master: tk.Misc, bg: str) -> None:
        """建候选列表：canvas 承载内容，内容超出时自己滚动。"""
        super().__init__(master, bg=bg, highlightthickness=0, bd=0)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._window = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollable = False

        self.inner.bind("<Configure>", self._sync_region)
        self.canvas.bind("<Configure>", self._sync_width)
        for widget in (self, self.canvas, self.inner):
            widget.bind("<MouseWheel>", self._on_wheel, add="+")

    def bind_wheel(self, widget: tk.Misc) -> None:
        """按钮自己也要绑：鼠标停在按钮上时滚轮事件不会冒泡到 canvas。"""
        widget.bind("<MouseWheel>", self._on_wheel, add="+")

    def _sync_region(self, _event: tk.Event = None) -> None:
        """内容尺寸变了，重算 canvas 的滚动区域。"""
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _sync_width(self, event: tk.Event) -> None:
        """把内部内容框的宽度对齐到 canvas 宽度。"""
        self.canvas.itemconfigure(self._window, width=event.width)

    def _on_wheel(self, event: tk.Event) -> Optional[str]:
        """滚动候选列表；列表没有滚动空间时返回 ``None`` 让事件继续冒泡。"""
        if not self.scrollable:
            return None
        self.canvas.yview_scroll(-1 if event.delta > 0 else 1, "units")
        return "break"


class DropField(Chainable, Enablable, Textual, ctk.CTkFrame):
    _force_image_rect = True
    """输入框 + 下拉箭头，整体是填充式圆角框、外圈 1px 描边。

    用法接近输入框：``get()`` / ``set(value)``，选中候选后回调 ``command(value)``；
    ``values`` 是静态列表，``values_provider`` 每次展开都会重新调用取最新数据。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        values: Optional[Sequence[str]] = None,
        values_provider: Optional[Callable[[], Sequence[str]]] = None,
        tags: Optional[Mapping[str, Sequence[str]]] = None,
        tags_provider: Optional[Callable[[str], Sequence[str]]] = None,
        command: Optional[Callable[[str], None]] = None,
        placeholder: str = "",
        width: int = 200,
        height: int = 34,
        disabled: Optional[Sequence[str]] = None,
        glass: bool = True,
        readonly: bool = False,
        select_only: bool = False,
    ) -> None:
        """创建下拉输入框。

        参数:
            master: 父容器。
            values: 静态候选列表，构造时读一次；与 ``values_provider`` 二选一，
                两个都给时以 ``values`` 优先。
            values_provider: 返回候选列表的函数，**每次展开都会重新调用**，
                用来取最新数据（文件列表、搜索结果、数据库查询）。
            tags: 静态「候选 → 标签列表」字典，标签只影响显示；与 ``tags_provider``
                二选一。
            tags_provider: 按候选项实时返回标签的函数，``tags`` 里查不到时才调用。
            command: 选中候选后的回调，参数是被选中的字符串。
            placeholder: 输入框为空时的灰色占位文字。
            width: 整体宽度（像素），默认 200；``pack(fill="x")`` 时会被拉伸。
            height: 整体高度（像素），默认 34。
            disabled: 一开始就置灰的候选项，之后可用 ``disable()`` 等方法修改。
            glass: 面板边缘铺背后的模糊图，默认开；截图失败退回纯色。
            readonly: 初始只读：不能输入、不能展开候选。
            select_only: 只能从候选里选：输入框不可键入 / 粘贴，点输入框或
                箭头都能展开候选；程序仍可用 ``set()`` 写值。默认关闭。
        """
        # 先校验再建控件：构造中途抛异常时 Tk 已登记该控件，父窗口 destroy
        # 还会再调到这里，未初始化的属性会再抛一次。
        if values is None and values_provider is None:
            raise ValueError("values 与 values_provider 至少传一个")
        super().__init__(
            master,
            fg_color=T.COLOR_INPUT,
            border_width=1,
            border_color=T.COLOR_BORDER_INPUT,
            # 圆角调小一档：CTk 圆角用多边形画，125% 缩放下大半径右侧会露
            # 像素阶梯，小半径基本看不出来。
            corner_radius=6,
            width=width,
            height=height,
        )
        self.pack_propagate(False)
        # CTkFrame 默认把绘制尺寸取整到偶数，奇数物理高度会整条裁掉底边描边
        # （125% / 150% 下常见）；关掉取整才能四边齐。
        self._draw_engine.set_round_to_even_numbers(False, False)
        self._draw()
        self._static_values: Optional[list] = list(values) if values is not None else None
        self._values_provider: Optional[Callable[[], Sequence[str]]] = values_provider
        self._tags: dict = {
            str(key): [str(tag) for tag in (items or ())]
            for key, items in (tags or {}).items()
        }
        self._tags_provider: Optional[Callable[[str], Sequence[str]]] = tags_provider
        self._command: Optional[Callable[[str], None]] = command
        self._disabled: set = set(disabled or ())
        # 候选行样式可由子类覆盖；None 表示沿用面板默认样式
        self._row_text_color: Any = None
        self._row_hover_color: Any = None
        self._row_font: Any = None
        # 控件本身是否可用；禁用时点不开面板、输入框也不接受键入
        self._enabled = True
        self._readonly = bool(readonly)
        self._select_only = bool(select_only)
        self._popup: Optional[ctk.CTkToplevel] = None
        self._root_bind_id: Optional[str] = None
        self._focus_bind_id: Optional[str] = None
        self._resize_bind_id: Optional[str] = None
        self._follow_job: Optional[str] = None
        self._place_job: Optional[str] = None
        self._anim_job: Optional[str] = None
        self._anim_started: float = 0.0
        self._popup_box: Optional[tuple] = None
        self._glass = False
        self._closing: Optional[ctk.CTkToplevel] = None
        self._close_job: Optional[str] = None
        self._last_key: Optional[tuple] = None
        self._resize_quiet_until: float = 0.0
        self._last_root_size: tuple = ()
        self._rows: int = 0
        self._listing: Optional[_PopupList] = None
        self._popup_body: Optional[ctk.CTkFrame] = None
        self._backdrop: Optional[ctk.CTkLabel] = None
        self._photo: Optional[ctk.CTkImage] = None
        self._glass = glass
        #: 箭头当前是否处于展开 / 悬停状态，用来决定图标朝向和颜色
        self._arrow_open = False
        self._hover = False

        # 箭头先占右侧，输入框再填充剩余；反过来在固定宽度下箭头会被挤掉
        self.entry: CTkEntry = CTkEntry(
            self,
            fg_color="transparent",
            border_width=0,
            corner_radius=0,
            height=height - 2,
            font=get_font(T.FONT_BODY),
            text_color=T.COLOR_TEXT,
            placeholder_text=placeholder,
            placeholder_text_color=T.COLOR_FAINT,
            readonly=self._readonly or self._select_only,
        )
        # 内缩量等于外框的 border_width，否则子控件会压住那 1px 描边
        self.entry.pack_forget()

        self.arrow: ctk.CTkLabel = ctk.CTkLabel(
            self,
            text=_ARROW_CLOSED,
            width=34,
            height=26,
            font=get_font((T.FONT_NAME, 11)),
            text_color=T.COLOR_MUTED,
            fg_color="transparent",
            corner_radius=5,
            anchor="center",
        )
        # 上下各留 2px：内层控件不能压到外框描边，否则底边线会被盖掉
        self.arrow.pack(side="right", padx=(0, 4), pady=2)
        self.entry.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=2)
        self.arrow.configure(cursor="hand2")
        self.arrow.bind("<Button-1>", lambda _event: self.open_menu())
        if self._select_only and not self._readonly:
            # 不能键入时，点输入框本身就是「展开候选」
            self.entry.bind("<Button-1>", lambda _event: self.open_menu())
        self.arrow.bind("<Enter>", lambda _event: self._set_hover(True))
        self.arrow.bind("<Leave>", lambda _event: self._set_hover(False))
        self._refresh_arrow()
        if self._readonly:
            self._apply_readonly()

    def _refresh_arrow(self) -> None:
        """按展开 / 悬停 / 禁用状态重设箭头：有内置图标用图标，否则退回文字三角。"""
        if not getattr(self, "_enabled", True):
            color = T.COLOR_FAINT
        elif self._hover:
            color = T.COLOR_TEXT
        else:
            color = T.COLOR_MUTED
        name = _ARROW_OPEN_ICON if self._arrow_open else _ARROW_CLOSED_ICON
        image = _arrow_icon(name, color)
        try:
            if image is not None:
                self.arrow.configure(image=image, text="")
            else:
                self.arrow.configure(
                    text=_ARROW_OPEN if self._arrow_open else _ARROW_CLOSED,
                    text_color=color,
                )
        except Exception:  # noqa: BLE001 - 窗口销毁中
            return

    def _set_hover(self, hover: bool) -> None:
        """箭头悬停态：图标 / 文字与底色一起变。"""
        if not getattr(self, "_enabled", True):
            return
        self._hover = bool(hover)
        self._refresh_arrow()
        self.arrow.configure(
            fg_color=T.COLOR_HOVER_FAINT if hover else "transparent",
        )

    def _apply_enabled(self, enabled: bool) -> None:
        """禁用时输入框变灰、箭头点不动、面板收起。"""
        self._enabled = bool(enabled)
        self._hover = False
        try:
            self.entry.set_enabled(enabled)
            if enabled:
                self._apply_readonly()
            self._refresh_arrow()
            self.arrow.configure(
                fg_color="transparent",
                cursor="hand2" if enabled else "",
            )
        except Exception:  # noqa: BLE001 - 窗口销毁中
            return
        if not enabled:
            self._close_menu()

    def set_readonly(self, flag: bool = True) -> "DropField":
        """开关只读：只读时不能输入，也点不开候选面板。"""
        self._readonly = bool(flag)
        self._apply_readonly()
        return self

    def is_readonly(self) -> bool:
        """当前是否只读。"""
        return bool(getattr(self, "_readonly", False))

    def _apply_readonly(self) -> None:
        """只读时输入框拒收键盘、箭头不再响应，面板收起。"""
        if not getattr(self, "_enabled", True):
            return
        try:
            self.entry.set_readonly(self.is_readonly() or self._select_only)
            self.arrow.configure(
                cursor="" if self.is_readonly() else "hand2"
            )
        except Exception:  # noqa: BLE001 - 窗口销毁中
            return
        if self.is_readonly():
            self._close_menu()

    # ---- 读写 ----
    def bind_config(self, target: Any, *, on_error: Any = None) -> Any:
        """绑定 conf_base 配置项：选中变化即写，配置变化即回填。

        参数:
            target: 配置项，例如 ``UiPrefs.language``。
            on_error: 自定义错误处理，默认 ``warnings.warn``；绑定失败不会抛。
        """
        from .config_bind import bind_config

        return bind_config(self, target, on_error=on_error)

    def unbind_config(self) -> None:
        """解除 :meth:`bind_config` 建立的双向绑定。"""
        from .config_bind import unbind_config

        unbind_config(self)

    def get(self) -> str:
        """当前输入框里的文字。"""
        return self.entry.get()

    def get_tags(self, value: str) -> list:
        """读某个候选的标签列表；没配 ``tags`` / ``tags_provider`` 时返回空列表。"""
        key = str(value)
        if key in self._tags:
            return list(self._tags[key])
        provider = self._tags_provider
        if provider is None:
            return []
        try:
            tags = provider(value)
        except Exception:  # noqa: BLE001 - 标签只是装饰，取不到就当没有
            return []
        if isinstance(tags, str):
            tags = [tags]
        return [str(tag) for tag in (tags or ()) if str(tag)]

    def set_tag(self, value: str, tags: Sequence[str]) -> None:
        """单独设置某个候选的标签；传空列表等于去掉这一行的标签。"""
        self._tags[str(value)] = [str(tag) for tag in (tags or ())]
        self._refresh_rows()

    def set_tags(self, tags: Mapping[str, Sequence[str]]) -> None:
        """整体替换标签表；传 ``None`` 或空字典等于清空。"""
        self._tags = {
            str(key): [str(tag) for tag in (items or ())]
            for key, items in (tags or {}).items()
        }
        self._refresh_rows()

    def clear_tags(self) -> None:
        """清空所有标签。"""
        self.set_tags({})

    def get_current_tags(self) -> list:
        """当前选中值的标签列表。"""
        return self.get_tags(self.get())

    def set(self, value: str) -> None:
        """直接写入一个值（不触发 ``command``）；只读时也能写。"""
        self.entry.set(value)

    def set_text(self, text: Any) -> None:
        """同 :meth:`set`；下拉框的「文字」就是输入框内容。"""
        self.set("" if text is None else str(text))

    def get_text(self) -> str:
        """读回输入框内容，等价于 ``get()``。"""
        try:
            return str(self.get())
        except Exception:  # noqa: BLE001 - 窗口销毁中
            return ""

    def clear(self) -> None:
        """清空输入框，等价于 ``set("")``。"""
        self.set("")

    # ---- 下拉面板 ----
    def _values(self) -> list:
        """当前候选：静态列表原样返回，函数则每次重新取。"""
        if self._static_values is not None:
            return list(self._static_values)
        assert self._values_provider is not None
        return list(self._values_provider() or [])

    def _row_fg_color(self, value: str) -> str:
        """候选行常态底色；默认透明，子类可覆盖为选中高亮。"""
        return "transparent"

    def _build_rows(self, listing: _PopupList) -> None:
        """铺候选按钮：样式和没有标签时完全一致，标签叠在按钮右端。"""
        for value in self._values():
            disabled = value in self._disabled
            button = ctk.CTkButton(
                listing.inner,
                text=value,
                anchor="w",
                height=32,
                corner_radius=T.RADIUS_SMALL,
                fg_color=self._row_fg_color(value),
                hover_color=(
                    _PANEL_BG
                    if disabled
                    else (self._row_hover_color or _PANEL_HOVER)
                ),
                text_color=self._row_text_color or T.COLOR_TEXT,
                text_color_disabled=T.COLOR_FAINT,
                font=self._row_font or get_font(T.FONT_SMALL),
                command=lambda v=value: self._pick(v),
                state="disabled" if disabled else "normal",
            )
            button.pack(fill="x", pady=1)
            listing.bind_wheel(button)
            tags = self.get_tags(value)
            if tags:
                self._add_tag_label(listing, button, value, tags, disabled)

    def _add_tag_label(
        self,
        listing: _PopupList,
        button: ctk.CTkButton,
        value: str,
        tags: Sequence[str],
        disabled: bool,
    ) -> None:
        """把标签贴在按钮右端：底色跟着按钮的悬停色走，圆角还是按钮的。"""
        label = ctk.CTkLabel(
            button.master,
            text=_join_tags(tags),
            anchor="e",
            height=20,
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_FAINT if disabled else T.COLOR_MUTED,
            fg_color=_PANEL_BG,
            bg_color=_PANEL_BG,
        )
        label.place(in_=button, relx=1.0, rely=0.5, anchor="e", x=-10)

        def still_inside() -> bool:
            return _pointer_inside(button) or _pointer_inside(label)

        def light(on: bool) -> None:
            if disabled:
                return
            color = _PANEL_HOVER if on else _PANEL_BG
            # fg_color 是 canvas 内圈，bg_color 是外圈，两个一起改边缘才不留线
            label.configure(fg_color=color, bg_color=color)
            if on:
                button._on_enter()
            else:
                button._on_leave()

        def on_enter(_event: Optional[tk.Event] = None) -> None:
            light(True)

        def on_leave(_event: Optional[tk.Event] = None) -> None:
            # 指针只是从按钮挪到标签上时，整行保持高亮
            if still_inside():
                return
            light(False)

        button.bind("<Enter>", on_enter, add="+")
        button.bind("<Leave>", on_leave, add="+")
        label.bind("<Enter>", on_enter, add="+")
        label.bind("<Leave>", on_leave, add="+")
        listing.bind_wheel(label)
        if disabled:
            return
        label.configure(cursor="hand2")
        label.bind("<Button-1>", lambda _event: self._pick(value))

    def _refresh_rows(self) -> None:
        """面板开着的时候按新的禁用集合重铺，关着就什么都不做。"""
        if self._listing is None or self._popup is None:
            return
        if not self._popup.winfo_exists():
            return
        for child in self._listing.inner.winfo_children():
            child.destroy()
        self._build_rows(self._listing)
        self._rows = len(self._values())
        if not self._place_popup():
            self._close_menu()

    # ---- 禁用项 ----
    def disable(self, value: Optional[str] = None) -> None:
        """禁用整个下拉框（不传参）或某个候选项（传 ``value``）。

        参数:
            value: 候选项文字；不传则禁用控件本身——点不开面板、也不接受键入。
        """
        if value is None:
            self.set_enabled(False)
            return
        self._disabled.add(value)
        self._refresh_rows()

    def enable(self, value: Optional[str] = None) -> None:
        """启用整个下拉框（不传参）或解除某个候选项（传 ``value``）。"""
        if value is None:
            self.set_enabled(True)
            return
        self._disabled.discard(value)
        self._refresh_rows()

    def is_disabled(self, value: str) -> bool:
        """这个候选项当前是不是禁用的。"""
        return value in self._disabled

    def get_disabled(self) -> list:
        """当前所有被禁用的候选项（按传入顺序）。"""
        return list(self._disabled)

    def set_disabled(self, values: Optional[Sequence[str]]) -> None:
        """整体设置禁用集合；传 ``None`` 或空列表等于全部解除。"""
        self._disabled = set(values or ())
        self._refresh_rows()

    def clear_disabled(self) -> None:
        """解除全部禁用。"""
        self.set_disabled(None)

    def open_menu(self) -> None:
        """展开候选面板；已经展开时再次调用会收起。"""
        if not getattr(self, "_enabled", True):
            return
        if self.is_readonly():
            return
        if self._popup is not None and self._popup.winfo_exists():
            self._close_menu()
            return

        # 上一块面板还在淡出：立刻收掉，免得开新面板时两块叠在一起
        self._finish_closing()

        values = self._values()
        if not values:
            return

        # 面板不挂玻璃：展开不惊动 DWM，主窗口不会闪；底色统一用 _PANEL_BG。
        veil = None
        popup = ctk.CTkToplevel(self)
        popup.withdraw()
        popup.overrideredirect(True)
        popup.attributes("-topmost", True)
        # 窗口铺描边色、卡片内缩 1px：边框就是露出的那圈底色，会跟着圆角走，
        # 不会像矩形描边那样在四角断开。
        popup.configure(fg_color=veil or T.COLOR_BORDER)

        body = ctk.CTkFrame(
            popup,
            fg_color=veil or _PANEL_BG,
            # 圆角跟系统 DWM 圆角对齐，免得四角露出比 1px 粗的描边。
            corner_radius=T.RADIUS_SMALL,
            border_width=0,
        )
        body.pack(fill="both", expand=True, padx=1, pady=1)
        # 背景先建、放在底层；模糊图等面板尺寸定下来后再补
        self._popup_body = body
        self._backdrop = ctk.CTkLabel(body, text="", fg_color="transparent")
        self._backdrop.place(x=0, y=0, relwidth=1, relheight=1)

        listing = _PopupList(body, veil or _PANEL_BG)
        listing.pack(fill="both", expand=True, padx=5, pady=5)
        self._build_rows(listing)

        popup.update_idletasks()
        self._popup = popup
        self._rows = len(values)
        self._listing = listing
        self._last_key = None
        self._glass = veil is not None
        if self._glass:
            # 玻璃要在显示前挂好，否则会先闪一帧不透明底；挂完再定位，
            # 边框差值才准。
            tint = None
            with contextlib.suppress(Exception):
                tint = self.winfo_toplevel()._glass_tint()
            acrylic_window(popup, tint=tint)
            popup.update()
        if not self._place_popup():
            self._close_menu()
            return
        # 截图必须在显示前，此时屏幕上还是面板背后的真实内容；系统玻璃
        # 已有真实背景，再铺模糊图会变成双份模糊。
        if not self._glass:
            self._apply_backdrop()
        # 先透明再显示，避免第一帧整块不透明地闪出来
        with contextlib.suppress(tk.TclError):
            popup.attributes("-alpha", 0.0)
        popup.deiconify()
        popup.bind("<Escape>", self._close_menu)
        # 鼠标进到面板上时再确认一次前台状态：切窗口的瞬间 FocusOut 可能没来
        popup.bind("<Enter>", self._on_popup_enter)
        self._round_window_corners(popup)

        self._arrow_open = True
        self._refresh_arrow()
        # 点击面板以外的地方收起：绑在顶层窗口上（子控件的点击也会冒泡到顶层）
        self._root_bind_id = self.winfo_toplevel().bind(
            "<Button-1>", self._maybe_close_menu, add="+"
        )
        # 焦点离开本应用（切到别的程序）时也收起，避免面板一直浮在最上面
        self._focus_bind_id = self.winfo_toplevel().bind(
            "<FocusOut>", self._on_root_focus_out, add="+"
        )
        # 缩放走 <Configure> 但要过滤子控件冒泡事件，否则页面滚动会疯狂触发；
        # 滚动本身交给轮询。
        self._resize_bind_id = self.winfo_toplevel().bind(
            "<Configure>", self._on_root_configure, add="+"
        )
        self._start_open_anim()
        self._schedule_follow()

    # ---- 面板定位 ----
    def _anchor_key(self) -> tuple:
        """只要这些值没变，面板就不用重算位置。"""
        root = self.winfo_toplevel()
        return (
            self.winfo_rootx(),
            self.winfo_rooty(),
            self.winfo_width(),
            self.winfo_height(),
            root.winfo_rootx(),
            root.winfo_rooty(),
            root.winfo_width(),
            root.winfo_height(),
        )

    def _place_popup(self) -> bool:
        """把面板摆到输入框下方或上方；摆不下返回 ``False``（调用方收起面板）。

        优先向下，装不下往上翻；仍放不下就裁到能放的高度，其余候选内部滚动。
        """
        popup = self._popup
        if popup is None or not popup.winfo_exists():
            return False
        if not self.winfo_ismapped():
            return False

        root = self.winfo_toplevel()
        scaling = root._get_window_scaling()
        root_left = root.winfo_rootx()
        root_top = root.winfo_rooty()
        root_right = root_left + root.winfo_width()
        root_bottom = root_top + root.winfo_height()

        widget_top = self.winfo_rooty()
        widget_bottom = widget_top + self.winfo_height()
        widget_left = self.winfo_rootx()

        # 控件被滚出可视区（或窗口缩到装不下它）：收起，别把面板留在窗口外面
        if widget_bottom <= root_top or widget_top >= root_bottom:
            return False
        if widget_left + self.winfo_width() <= root_left or widget_left >= root_right:
            return False
        # 右边被窗口切掉太多时也不再硬塞：留不足一个最小面板宽就不显示
        min_width = int(140 * scaling)
        if root_right - widget_left < min_width:
            return False

        row_px = int(34 * scaling)
        pad_px = int(10 * scaling)
        visible_rows = min(self._rows, _MAX_VISIBLE_ROWS)
        needed = visible_rows * row_px + pad_px
        gap = int(_PANEL_GAP * scaling)

        space_below = root_bottom - widget_bottom - gap
        space_above = widget_top - root_top - gap
        below = space_below >= needed or space_below >= space_above
        available = space_below if below else space_above

        height_px = min(needed, available)
        if height_px < row_px:
            # 上下都塞不下一行，收起面板比画一半好
            return False

        # 面板宽度跟随输入框：不再额外套一个 320px 下限，否则 300px 宽的
        # 单选下拉展开后比输入框宽 20px，和层级 / 多选下拉对不齐。
        # 140px 只作为「窗口里还塞得下」的可行性下限。
        width_px = max(self.winfo_width(), int(140 * scaling))
        width_px = min(width_px, root_right - root_left)
        left_px = min(widget_left, root_right - width_px)
        left_px = max(left_px, root_left)

        top_px = widget_bottom + gap if below else widget_top - gap - height_px

        if self._glass:
            set_glass_geometry(popup, width_px, height_px, left_px, top_px)
        else:
            popup.geometry(
                f"{max(1, int(width_px / scaling))}x{max(1, int(height_px / scaling))}"
                f"+{left_px}+{top_px}"
            )

        # 入场动画要用的最终位置；窗口尺寸用逻辑像素（geometry 自己会乘缩放）
        self._popup_box = (
            max(1, int(width_px / scaling)),
            max(1, int(height_px / scaling)),
            left_px,
            top_px,
            int(_OPEN_SLIDE * scaling),
        )

        if self._listing is not None:
            content_px = self._rows * row_px + pad_px
            self._listing.scrollable = content_px > height_px
        self._last_key = self._anchor_key()
        return True

    def _start_open_anim(self) -> None:
        """面板显示后开始淡入 + 下滑；不支持 alpha 时只做下滑。

        玻璃面板不做动画：它靠 ``SetWindowPos`` 校正客户区，逐帧改
        ``geometry()`` 会把客户区缩回去，内容被裁。
        """
        if self._popup is None or self._popup_box is None:
            return
        if self._glass:
            with contextlib.suppress(tk.TclError):
                self._popup.attributes("-alpha", 1.0)
            with contextlib.suppress(Exception):
                clear_window_alpha(self._popup)
            self._schedule_follow()
            return
        self._anim_started = time.perf_counter()
        self._anim_job = self.after(1, self._open_step)

    def _open_step(self) -> None:
        self._anim_job = None
        popup = self._popup
        if popup is None or not popup.winfo_exists() or self._popup_box is None:
            return
        width, height, left, top, slide = self._popup_box
        ratio = (time.perf_counter() - self._anim_started) / (_OPEN_ANIM_MS / 1000.0)
        done = ratio >= 1.0
        eased = 1.0 if done else 1.0 - (1.0 - ratio) ** 3
        offset = 0 if done else int(round((1.0 - eased) * slide))
        # 高度从 1 涨到全高：往下弹时固定顶边向下展开，往上弹时固定底边向上展开
        current = height if done else max(1, int(round(height * eased)))
        widget_bottom = self.winfo_rooty() + self.winfo_height()
        if top >= widget_bottom:
            current_top = top + offset
        else:
            current_top = top + (height - current) - offset
        with contextlib.suppress(tk.TclError):
            popup.geometry(f"{width}x{current}+{left}+{current_top}")
            popup.attributes("-alpha", 1.0 if done else round(eased, 3))
        if done:
            # 淡入后摘掉 WS_EX_LAYERED，否则 125% 缩放下 DWM 重采样会让文字发虚
            with contextlib.suppress(Exception):
                clear_window_alpha(popup)
            self._schedule_follow()
            return
        self._anim_job = self.after(_OPEN_ANIM_STEP, self._open_step)

    def _schedule_follow(self) -> None:
        """安排下一次跟随检查；重复调用会合并成一次。"""
        # 入场动画期间位置由动画控制，别让跟随逻辑把面板拽回去
        if self._anim_job is not None:
            return
        self._follow_job = self.after(_FOLLOW_MS, self._follow_tick)

    def _on_root_configure(self, event: tk.Event) -> None:
        """主窗口自己动的时候处理跟随；子控件的 Configure 一律忽略。

        Tk 的 bindtags 会让顶层窗口收到所有子控件的 ``<Configure>``，滚动页面时
        每帧几十个，所以先按 ``event.widget`` 过滤。移动时面板立刻平移跟手；
        缩放时先不动（逐帧重排会把它一帧帧推走），停手后再归位。
        """
        if event.widget is not self.winfo_toplevel():
            return
        size = (event.width, event.height)
        if size == self._last_root_size:
            # 尺寸没变 = 窗口在挪位置，直接跟
            if self._popup is not None and self._popup.winfo_exists():
                self._place_popup()
            return
        self._last_root_size = size
        self._resize_quiet_until = time.monotonic() + _RESIZE_QUIET

    def _clip_popup_to_window(self) -> bool:
        """拖动缩窗时只裁右/下边界：左上不动，超出窗口的部分切掉。

        返回 ``False`` 表示整块被挤出窗口，调用方应收起。
        """
        popup = self._popup
        if popup is None or not popup.winfo_exists():
            return False
        root = self.winfo_toplevel()
        scaling = root._get_window_scaling()
        margin = int(6 * scaling)

        left = popup.winfo_rootx()
        top = popup.winfo_rooty()
        right_limit = root.winfo_rootx() + root.winfo_width() - margin
        bottom_limit = root.winfo_rooty() + root.winfo_height() - margin

        if left >= right_limit or top >= bottom_limit:
            return False

        width_px = min(popup.winfo_width(), right_limit - left)
        height_px = min(popup.winfo_height(), bottom_limit - top)
        if width_px <= 1 or height_px <= 1:
            return False

        if self._glass:
            set_glass_geometry(popup, width_px, height_px, left, top)
        else:
            popup.geometry(
                f"{max(1, int(width_px / scaling))}x{max(1, int(height_px / scaling))}"
                f"+{left}+{top}"
            )
        return True

    def _flush_place(self) -> None:
        """空闲时重摆面板；窗口还在缩放就再等一会儿。"""
        self._place_job = None
        if self._popup is None or not self._popup.winfo_exists():
            return
        if time.monotonic() < self._resize_quiet_until:
            return
        if not self._place_popup():
            self._close_menu()

    def _follow_tick(self) -> None:
        """控件或窗口动了就重新摆面板；控件滚出可视区就收起。"""
        self._follow_job = None
        popup = self._popup
        if popup is None or not popup.winfo_exists():
            return
        # 每轮先确认主程序在前台：切应用 / 虚拟桌面时 FocusOut 不一定来，
        # 面板是 topmost，会一直压在新窗口上。
        if not self._is_active_window():
            self._close_menu()
            return
        # 窗口正在被拖大拖小：面板别整块重排（会被一帧帧推走），只裁右/下边界
        if time.monotonic() < self._resize_quiet_until:
            if not self._clip_popup_to_window():
                self._close_menu()
                return
            self._schedule_follow()
            return
        if self._anchor_key() != self._last_key:
            # 先按当前坐标收一次，保证面板不会停在窗口外；窗口刚变尺寸时
            # 子控件还没重排完，等这一轮布局结束再精确对齐。
            if not self._place_popup():
                self._close_menu()
                return
            if self._place_job is None:
                self._place_job = self.after_idle(self._flush_place)
        self._schedule_follow()

    def _on_root_focus_out(self, _event: Optional[tk.Event] = None) -> None:
        """顶层窗口失焦后稍等再检查焦点，避免刚点面板就被收起。"""
        self.after(100, self._check_focus)

    def _check_focus(self) -> None:
        """焦点既不在面板、也不在本窗口时收起面板。"""
        if self._popup is None:
            return
        if not self._is_active_window():
            self._close_menu()
            return
        try:
            focused = self.winfo_toplevel().focus_get()
        except Exception:
            focused = None
        if focused is not None:
            widget_name = str(focused)
            if widget_name.startswith(str(self._popup)) or widget_name.startswith(
                str(self.winfo_toplevel())
            ):
                return
        self._close_menu()

    def _is_active_window(self) -> bool:
        """当前前台窗口是不是本程序（主窗口或面板本身）。

        面板是 ``overrideredirect`` + ``topmost``，切应用 / 虚拟桌面时
        ``<FocusOut>`` 不一定来，不主动判断就会一直浮着。
        """
        root = self.winfo_toplevel()
        try:
            if sys.platform == "win32":
                import ctypes

                user32 = ctypes.windll.user32
                foreground = user32.GetForegroundWindow()
                hwnds = {user32.GetParent(root.winfo_id()) or root.winfo_id()}
                if self._popup is not None and self._popup.winfo_exists():
                    hwnds.add(
                        user32.GetParent(self._popup.winfo_id())
                        or self._popup.winfo_id()
                    )
                return foreground in hwnds
            return root.focus_displayof() is not None
        except Exception:
            return True

    def _on_popup_enter(self, _event: Optional[tk.Event] = None) -> None:
        """鼠标进到面板上时再确认一次：主程序已经不在前台就收起。"""
        if not self._is_active_window():
            self._close_menu()

    def _round_window_corners(self, popup: ctk.CTkToplevel) -> None:
        """把窗口本身裁成圆角，公共逻辑在 :mod:`ctk_kit.popup`。"""
        # 半径跟内部卡片同值：窗口比卡片更圆时，四角会露出一圈粗描边。
        round_window_corners(popup, T.RADIUS_SMALL)

    def _apply_backdrop(self) -> None:
        """把面板背后的屏幕内容模糊后铺在卡片底层；截图失败保持纯色。

        列表必须用不透明底色，这层模糊图只会从卡片外圈 5px 内边距和圆角处露出。
        """
        popup = self._popup
        if (
            not self._glass
            or popup is None
            or self._backdrop is None
            or self._popup_box is None
        ):
            return
        width, height, left, top, _slide = self._popup_box
        with contextlib.suppress(Exception):
            scaling = popup._get_window_scaling()
            width_px = max(1, int(round(width * scaling)))
            height_px = max(1, int(round(height * scaling)))
            image = backdrop_image(
                left + 1,
                top + 1,
                width_px - 2,
                height_px - 2,
                scaling=scaling,
                radius=T.RADIUS_SMALL,
            )
            if image is None:
                return
            photo = ctk.CTkImage(
                light_image=image,
                dark_image=image,
                size=(max(1, width - 2), max(1, height - 2)),
            )
            self._photo = photo
            self._backdrop.configure(image=photo)

    def _maybe_close_menu(self, event: tk.Event) -> None:
        """顶层窗口上的点击：点在面板外就收起。"""
        popup = self._popup
        if popup is None or not popup.winfo_exists():
            return
        if (
            popup.winfo_rootx()
            <= event.x_root
            <= popup.winfo_rootx() + popup.winfo_width()
            and popup.winfo_rooty()
            <= event.y_root
            <= popup.winfo_rooty() + popup.winfo_height()
        ):
            return
        self._close_menu()

    def _pick(self, value: str) -> None:
        """选中候选：写入值、收起面板、回调。"""
        self.set(value)
        self._close_menu()
        if self._command is not None:
            self._command(value)

    def _close_menu(
        self, _event: Optional[tk.Event] = None, *, animate: bool = True
    ) -> None:
        """收起面板并清理绑定；重复调用安全。

        ``animate=False`` 时直接销毁浮窗（控件自己销毁时用）。
        """
        if self._root_bind_id is not None:
            with contextlib.suppress(Exception):
                self.winfo_toplevel().unbind("<Button-1>", self._root_bind_id)
            self._root_bind_id = None
        if self._focus_bind_id is not None:
            with contextlib.suppress(Exception):
                self.winfo_toplevel().unbind("<FocusOut>", self._focus_bind_id)
            self._focus_bind_id = None
        if self._follow_job is not None:
            with contextlib.suppress(Exception):
                self.after_cancel(self._follow_job)
            self._follow_job = None
        if self._place_job is not None:
            with contextlib.suppress(Exception):
                self.after_cancel(self._place_job)
            self._place_job = None
        if self._anim_job is not None:
            with contextlib.suppress(Exception):
                self.after_cancel(self._anim_job)
            self._anim_job = None
        if self._resize_bind_id is not None:
            with contextlib.suppress(Exception):
                self.winfo_toplevel().unbind("<Configure>", self._resize_bind_id)
            self._resize_bind_id = None
        self._arrow_open = False
        self._refresh_arrow()
        popup = self._popup
        box = self._popup_box
        self._popup = None
        self._popup_box = None
        self._listing = None
        self._popup_body = None
        self._backdrop = None
        self._photo = None
        self._last_key = None
        if popup is None:
            # 已经关过（或正在淡出），不要再打断它
            return
        # 更早的一块还没淡完，先收掉
        self._finish_closing()
        if animate and box is not None and not self._glass:
            with contextlib.suppress(tk.TclError):
                if popup.winfo_exists():
                    self._start_close_anim(popup, box)
                    return
        with contextlib.suppress(Exception):
            if popup.winfo_exists():
                popup.destroy()

    def _finish_closing(self) -> None:
        """立刻结束上一块正在淡出的面板。"""
        if self._close_job is not None:
            with contextlib.suppress(Exception):
                self.after_cancel(self._close_job)
            self._close_job = None
        popup = self._closing
        self._closing = None
        if popup is not None:
            with contextlib.suppress(Exception):
                if popup.winfo_exists():
                    popup.destroy()

    def _start_close_anim(self, popup: ctk.CTkToplevel, box: tuple) -> None:
        """高度收回 + 尾段淡出，缩到最小尺寸直接销毁窗口。"""
        width, height, left, top, slide = box
        started = time.perf_counter()
        self._closing = popup
        # 与展开方向对齐：下方收起时顶边不动，上方收起时底边不动
        widget_bottom = self.winfo_rooty() + self.winfo_height()
        below = top >= widget_bottom
        #: 收到这个高度（逻辑像素）就销毁，不再继续画一条细线
        min_height = 2
        #: 从多高（逻辑像素）开始淡出，按剩余高度线性变淡
        fade_height = max(1, int(_CLOSE_FADE_HEIGHT))
        #: 高度收到这个值以下时把描边底色换成面板色，去掉那圈深色边框
        border_off_height = 25
        border_removed = False
        # 展开动画还没跑完就收起时，先把透明度恢复成不透明
        set_alpha(popup, 1.0)

        def step() -> None:
            nonlocal border_removed
            self._close_job = None
            if self._closing is not popup:
                return
            try:
                alive = bool(popup.winfo_exists())
            except tk.TclError:
                alive = False
            if not alive:
                self._closing = None
                return
            ratio = min(1.0, (time.perf_counter() - started) / (_CLOSE_ANIM_MS / 1000.0))
            # 高度按完整时长收回，缩到阈值以下再按剩余高度线性淡出
            eased = 1.0 - (1.0 - ratio) ** 3
            offset = int(round(eased * slide))
            current = max(1, int(round(height * (1.0 - eased))))
            alpha = (
                0.0 if current <= min_height
                else 1.0 if current >= fade_height
                else current / fade_height
            )
            if below:
                current_top = top + offset
            else:
                current_top = top + (height - current) - offset
            with contextlib.suppress(tk.TclError):
                popup.geometry(f"{width}x{current}+{left}+{current_top}")
            if not border_removed and current <= border_off_height:
                # 窗口底色就是露出的那圈描边；剩下很小一块时换成面板色，等于去掉边框
                with contextlib.suppress(tk.TclError):
                    popup.configure(fg_color=_PANEL_BG)
                border_removed = True
            set_alpha(popup, alpha)
            if current <= min_height:
                # 到最小尺寸直接销毁，不留 1px 边框
                self._closing = None
                with contextlib.suppress(Exception):
                    popup.destroy()
                return
            with contextlib.suppress(tk.TclError):
                self._close_job = self.after(_OPEN_ANIM_STEP, step)

        with contextlib.suppress(tk.TclError):
            self._close_job = self.after(1, step)

    def destroy(self) -> None:
        """销毁前先收起面板，避免浮窗残留。"""
        # 构造中途失败时属性还没建好，直接跳过清理
        if getattr(self, "_popup", None) is not None or getattr(self, "_listing", None) is not None:
            self._close_menu(animate=False)
        if getattr(self, "_closing", None) is not None or getattr(self, "_close_job", None) is not None:
            self._finish_closing()
        super().destroy()


class CTkOptionMenu(DropField):
    """选项菜单：基于 :class:`DropField` 的只读单选薄封装。

    接口沿用 customtkinter 的 ``CTkOptionMenu``（``values`` / ``command`` /
    ``variable`` / ``state`` / ``set()`` / ``get()`` / ``index()``），外观、
    箭头和弹出面板直接复用 ``DropField``；当前选中项在面板里带浅底高亮。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        values: Optional[Sequence[Any]] = None,
        width: int = 140,
        height: int = 34,
        corner_radius: Optional[int] = None,
        bg_color: Any = "transparent",
        fg_color: Any = None,
        button_color: Any = None,
        button_hover_color: Any = None,
        text_color: Any = None,
        text_color_disabled: Any = None,
        dropdown_fg_color: Any = None,
        dropdown_hover_color: Any = None,
        dropdown_text_color: Any = None,
        font: Any = None,
        dropdown_font: Any = None,
        variable: Optional[tk.Variable] = None,
        state: str = tk.NORMAL,
        hover: bool = True,
        command: Optional[Callable[[Any], Any]] = None,
        dynamic_resizing: bool = True,
        anchor: str = "w",
        **kwargs: Any,
    ) -> None:
        """创建选项菜单，参数与 customtkinter 的 ``CTkOptionMenu`` 对齐。

        参数:
            master: 父容器。
            values: 候选项列表，默认 ``["CTkOptionMenu"]``。
            width: 整体宽度（像素），默认 140。
            height: 整体高度（像素），默认 34。
            corner_radius: 圆角半径；不传沿用 ``DropField`` 默认值。
            bg_color: 外层底色，默认透明。
            fg_color: 按钮底色，默认 :data:`tokens.COLOR_INPUT`。
            button_color: 箭头区域常态底色，默认透明。
            button_hover_color: 箭头区域悬停底色，默认 :data:`tokens.COLOR_HOVER_FAINT`。
            text_color: 文字颜色，默认 :data:`tokens.COLOR_TEXT`。
            text_color_disabled: 禁用时文字颜色，默认 :data:`tokens.COLOR_FAINT`。
            dropdown_fg_color: 面板底色配置项，保留兼容；面板固定用当前菜单色。
            dropdown_hover_color: 候选行悬停色，默认与下拉面板一致。
            dropdown_text_color: 候选行文字色，默认 :data:`tokens.COLOR_TEXT`。
            font: 按钮文字字体，默认 :data:`tokens.FONT_BODY`。
            dropdown_font: 候选行字体，默认 :data:`tokens.FONT_SMALL`。
            variable: 绑定的 ``tk.Variable``，值变化会同步到按钮文字。
            state: ``"normal"`` 或 ``"disabled"``。
            hover: 悬停时是否高亮箭头。
            command: 选中候选项后的回调，参数是选中的值。
            dynamic_resizing: 保留兼容（尺寸由 ``width`` / ``height`` 决定）。
            anchor: 保留兼容（文字对齐方式）。
            **kwargs: 其余参数透传给 ``DropField``。
        """
        self._values_list: list = list(values) if values is not None else ["CTkOptionMenu"]
        self._current_value: Any = self._values_list[0] if self._values_list else "CTkOptionMenu"
        self._user_command = command
        self._variable: Optional[tk.Variable] = None
        self._variable_callback_name: Optional[str] = None
        self._variable_callback_blocked = False
        self._state = state
        self._hover_enabled = bool(hover)
        self._dynamic_resizing = bool(dynamic_resizing)
        self._anchor = anchor
        self._fg_spec = fg_color
        self._button_color_spec = button_color
        self._button_hover_spec = button_hover_color
        self._text_color_spec = text_color
        self._text_disabled_spec = text_color_disabled
        self._dropdown_fg_spec = dropdown_fg_color
        self._dropdown_hover_spec = dropdown_hover_color
        self._dropdown_text_spec = dropdown_text_color
        self._font = font
        self._dropdown_font = dropdown_font
        self._button_bg = color_of(button_color) if button_color is not None else "transparent"
        self._button_hover = (
            color_of(button_hover_color) if button_hover_color is not None
            else color_of(T.COLOR_HOVER_FAINT)
        )
        self._corner_radius = 6

        super().__init__(
            master,
            values_provider=lambda: self._values_list,
            command=self._on_pick,
            width=width,
            height=height,
            select_only=True,
            **kwargs,
        )
        self._corner_radius = super().cget("corner_radius")
        if corner_radius is not None:
            self.configure(corner_radius=int(corner_radius))
        if bg_color not in (None, "transparent"):
            self.configure(bg_color=bg_color)
        if fg_color is not None:
            self.configure(fg_color=fg_color)
        if text_color is not None:
            self.configure(text_color=text_color)
        if text_color_disabled is not None:
            self.configure(text_color_disabled=text_color_disabled)
        if font is not None:
            self.configure(font=font)
        if dropdown_hover_color is not None:
            self.configure(dropdown_hover_color=dropdown_hover_color)
        if dropdown_text_color is not None:
            self.configure(dropdown_text_color=dropdown_text_color)
        if dropdown_font is not None:
            self.configure(dropdown_font=dropdown_font)

        # 初始显示 values[0]；绑定了变量时以变量当前值为准
        DropField.set(self, str(self._current_value))
        if variable is not None:
            self._bind_variable(variable)
            self._current_value = variable.get()
            DropField.set(self, "" if self._current_value is None else str(self._current_value))
        if str(state) == "disabled":
            self.set_enabled(False)

    # ---- 回调与变量 ----
    def _on_pick(self, value: Any) -> None:
        """候选项被选中：DropField 已写入值，这里补用户回调。"""
        if self._user_command is not None:
            self._user_command(value)

    def _bind_variable(self, variable: Optional[tk.Variable]) -> None:
        """更换绑定的变量：先摘掉旧 trace，再挂新 trace。"""
        if self._variable is not None and self._variable_callback_name is not None:
            with contextlib.suppress(Exception):
                self._variable.trace_remove("write", self._variable_callback_name)
        self._variable = variable
        self._variable_callback_name = None
        if variable is None:
            return
        self._variable_callback_name = variable.trace_add("write", self._variable_callback)
        self._variable_callback_blocked = False

    def _variable_callback(self, *_args: Any) -> None:
        """变量被外部改写时同步到输入框显示。"""
        if self._variable_callback_blocked or self._variable is None:
            return
        self._current_value = self._variable.get()
        DropField.set(self, "" if self._current_value is None else str(self._current_value))

    # ---- 面板 / 悬停 ----
    def _row_fg_color(self, value: str) -> str:
        """当前选中的候选行用浅底高亮。"""
        return _SELECTED_ROW_BG if value == self._current_value else "transparent"

    def _set_hover(self, hover: bool) -> None:
        """悬停时箭头底色高亮；``hover=False`` 时保持常态。"""
        if not self._hover_enabled or not getattr(self, "_enabled", True):
            return
        self._hover = bool(hover)
        self._refresh_arrow()
        self.arrow.configure(
            fg_color=self._button_hover if hover else self._button_bg
        )

    def _apply_enabled(self, enabled: bool) -> None:
        """禁用时变灰、点不开面板；同时同步 ``state`` 属性。"""
        self._state = tk.NORMAL if enabled else tk.DISABLED
        super()._apply_enabled(enabled)
        with contextlib.suppress(Exception):
            self.arrow.configure(fg_color=self._button_bg)

    # ---- 读写 ----
    def get(self) -> Any:
        """当前选中的值。"""
        return self._current_value

    def set(self, value: Any) -> None:
        """直接写入一个值（不触发 ``command``），同步变量与显示。"""
        self._current_value = value
        DropField.set(self, "" if value is None else str(value))
        if self._variable is not None:
            self._variable_callback_blocked = True
            with contextlib.suppress(Exception):
                self._variable.set(value)
            self._variable_callback_blocked = False

    def index(self, value: Optional[Any] = None) -> int:
        """返回当前值（或指定值）在 ``values`` 里的索引；找不到抛 ``ValueError``。"""
        if value is None:
            return self._values_list.index(self._current_value)
        return self._values_list.index(value)

    # ---- 配置 ----
    def configure(self, require_redraw: bool = False, **kwargs: Any) -> Any:
        """兼容原生 ``CTkOptionMenu`` 的配置项。"""
        if "corner_radius" in kwargs:
            self._corner_radius = int(kwargs["corner_radius"])
        if "fg_color" in kwargs:
            spec = kwargs["fg_color"]
            self._fg_spec = spec
            kwargs["fg_color"] = (
                color_of(T.COLOR_INPUT) if spec is None else color_of(spec)
            )
        if "button_color" in kwargs:
            spec = kwargs.pop("button_color")
            self._button_color_spec = spec
            self._button_bg = color_of(spec) if spec is not None else "transparent"
        if "button_hover_color" in kwargs:
            spec = kwargs.pop("button_hover_color")
            self._button_hover_spec = spec
            self._button_hover = (
                color_of(spec) if spec is not None else color_of(T.COLOR_HOVER_FAINT)
            )
        if "text_color" in kwargs:
            spec = kwargs.pop("text_color")
            self._text_color_spec = spec
            if spec is not None:
                self.entry.configure(text_color=color_of(spec))
        if "text_color_disabled" in kwargs:
            spec = kwargs.pop("text_color_disabled")
            self._text_disabled_spec = spec
            if spec is not None:
                with contextlib.suppress(Exception):
                    self.entry.configure(text_color_disabled=color_of(spec))
        if "dropdown_fg_color" in kwargs:
            self._dropdown_fg_spec = kwargs.pop("dropdown_fg_color")
        if "dropdown_hover_color" in kwargs:
            spec = kwargs.pop("dropdown_hover_color")
            self._dropdown_hover_spec = spec
            self._row_hover_color = color_of(spec) if spec is not None else None
            if self._panel_visible():
                self._refresh_rows()
        if "dropdown_text_color" in kwargs:
            spec = kwargs.pop("dropdown_text_color")
            self._dropdown_text_spec = spec
            self._row_text_color = color_of(spec) if spec is not None else None
            if self._panel_visible():
                self._refresh_rows()
        if "dropdown_font" in kwargs:
            self._dropdown_font = kwargs.pop("dropdown_font")
            self._row_font = self._dropdown_font
            if self._panel_visible():
                self._refresh_rows()
        if "font" in kwargs:
            self._font = kwargs.pop("font")
            if self._font is not None:
                self.entry.configure(font=self._font)
        if "values" in kwargs:
            values = kwargs.pop("values")
            self._values_list = list(values) if values is not None else []
            if self._panel_visible():
                self._refresh_rows()
        if "variable" in kwargs:
            var = kwargs.pop("variable")
            self._bind_variable(var)
            if var is not None:
                self._current_value = var.get()
                DropField.set(self, "" if self._current_value is None else str(self._current_value))
        if "state" in kwargs:
            state = kwargs.pop("state")
            self._state = state
            self.set_enabled(str(state) != "disabled")
        if "hover" in kwargs:
            self._hover_enabled = bool(kwargs.pop("hover"))
            if not self._hover_enabled:
                self._set_hover(False)
        if "command" in kwargs:
            self._user_command = kwargs.pop("command")
        if "dynamic_resizing" in kwargs:
            self._dynamic_resizing = bool(kwargs.pop("dynamic_resizing"))
        if "anchor" in kwargs:
            self._anchor = kwargs.pop("anchor")
        super().configure(require_redraw=require_redraw, **kwargs)
        return self

    def _panel_visible(self) -> bool:
        """候选面板当前是否正显示。"""
        return self._popup is not None and bool(self._popup.winfo_exists())

    def cget(self, attribute_name: str) -> Any:
        """读取配置项，兼容原生 ``CTkOptionMenu`` 的属性名。"""
        if attribute_name == "corner_radius":
            return self._corner_radius
        if attribute_name == "fg_color":
            return self._fg_spec if self._fg_spec is not None else super().cget("fg_color")
        if attribute_name == "button_color":
            return self._button_color_spec if self._button_color_spec is not None else "transparent"
        if attribute_name == "button_hover_color":
            return (
                self._button_hover_spec
                if self._button_hover_spec is not None
                else color_of(T.COLOR_HOVER_FAINT)
            )
        if attribute_name == "text_color":
            return self._text_color_spec if self._text_color_spec is not None else color_of(T.COLOR_TEXT)
        if attribute_name == "text_color_disabled":
            return (
                self._text_disabled_spec
                if self._text_disabled_spec is not None
                else color_of(T.COLOR_FAINT)
            )
        if attribute_name == "dropdown_fg_color":
            return self._dropdown_fg_spec if self._dropdown_fg_spec is not None else _PANEL_BG
        if attribute_name == "dropdown_hover_color":
            return self._dropdown_hover_spec if self._dropdown_hover_spec is not None else _PANEL_HOVER
        if attribute_name == "dropdown_text_color":
            return (
                self._dropdown_text_spec
                if self._dropdown_text_spec is not None
                else color_of(T.COLOR_TEXT)
            )
        if attribute_name == "font":
            return self._font if self._font is not None else get_font(T.FONT_BODY)
        if attribute_name == "dropdown_font":
            return self._dropdown_font if self._dropdown_font is not None else get_font(T.FONT_SMALL)
        if attribute_name == "values":
            return list(self._values_list)
        if attribute_name == "variable":
            return self._variable
        if attribute_name == "state":
            return self._state
        if attribute_name == "hover":
            return self._hover_enabled
        if attribute_name == "command":
            return self._user_command
        if attribute_name == "dynamic_resizing":
            return self._dynamic_resizing
        if attribute_name == "anchor":
            return self._anchor
        return super().cget(attribute_name)

    def destroy(self) -> None:
        """销毁前摘掉变量监听。"""
        if getattr(self, "_variable", None) is not None and getattr(
            self, "_variable_callback_name", None
        ) is not None:
            with contextlib.suppress(Exception):
                self._variable.trace_remove("write", self._variable_callback_name)
        super().destroy()
