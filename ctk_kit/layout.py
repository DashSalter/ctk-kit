"""页面骨架：页头、分区卡片、分隔线、滚动容器、空状态。

推荐顺序 ``PageHeader`` → ``section(title)`` → 卡片行 → ``divider`` → footer；
除滚动容器外，工厂都会自动 ``pack(fill="x")``，按钮/输入框需自行摆位。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any, Optional

import customtkinter as ctk

from . import tokens as T
from .chain import Chainable
from .fonts import get_font
from .styles import style_of
from .sugar import Bindable, Textual


class PageHeader(ctk.CTkFrame):
    """页面顶部：左边标题，右边信息标签，右侧标签通过 ``header.info`` 访问。

    兼容旧写法 ``head, info = PageHeader(...)`` 解包。
    """

    def __init__(self, master: tk.Misc, title: str) -> None:
        """建页头：左边标题、右边信息标签，整行铺满。"""
        super().__init__(master, fg_color="transparent")
        self.pack(fill="x")
        self.title_label = Label(
            self, title, font=get_font(T.FONT_TITLE), text_color=T.COLOR_TEXT
        )
        self.title_label.pack(side="left")
        # 用库里的 Label 而非 CTkLabel，使 header.info 也有 set_text()，用法一致。
        self.info = Label(
            self, "", font=get_font(T.FONT_TINY), text_color=T.COLOR_MUTED, anchor="e"
        )
        self.info.pack(side="right", pady=(9, 0))

    def __iter__(self) -> Any:
        """兼容旧写法 ``head, info = PageHeader(...)`` 的解包。"""
        return iter((self, self.info))


class Label(Bindable, Textual, ctk.CTkLabel):
    """普通文字标签，默认正文色，支持 ``set_text`` / ``on_click`` 等方法。

    ``copyable=True`` 时点击复制并弹出提示，``copy_text`` 可指定复制内容；
    ``icon`` 传图标名时显示图标，``icon_size`` / ``icon_side`` 控制大小与方位。
    """

    def __init__(
            self,
            master: tk.Misc,
            text: str = "",
            *,
            text_color: Any = T.COLOR_TEXT,
            icon: str = "",
            icon_size: int = 16,
            icon_side: str = "left",
            copyable: bool = False,
            copy_text: Optional[str] = None,
            **kwargs: Any,
    ) -> None:
        """建标签；``icon`` 传图标名时顺手挂上图标。"""
        if icon:
            if icon_side not in ("left", "right"):
                raise ValueError('icon_side 只能是 "left" 或 "right"')
            from .icons import icon as make_icon

            kwargs.setdefault("image", make_icon(icon, icon_size))
            kwargs.setdefault("compound", icon_side)
        super().__init__(master, text=text, text_color=text_color, **kwargs)
        self._copy_text = copy_text
        if copyable:
            self._setup_copy()

    def _setup_copy(self) -> None:
        """点一下复制，右键菜单里再给一个「复制」。"""
        from .context_menu import attach_menu

        self.configure(cursor="hand2")
        self.on_click(lambda _event: self.copy())
        attach_menu(self, [("复制", lambda _widget: self.copy())])

    def copy(self) -> str:
        """复制 ``copy_text``（没设就用当前文字），并弹提示。返回复制的文字。"""
        value = self._copy_text
        if value is None:
            value = str(self.cget("text"))
        self.clipboard_clear()
        self.clipboard_append(value)
        try:
            from .notify import notify

            notify(self.winfo_toplevel(), "已复制到剪贴板", level="success")
        except Exception:  # noqa: BLE001 - 提示只是装饰，失败不影响复制
            pass
        return value


class SectionTitle(Textual, ctk.CTkLabel):
    """分区标题（设置页的「外观」「备份」这一层），构造时即 ``pack``。"""

    def __init__(self, master: tk.Misc, text: str) -> None:
        """建分区标题；构造时自动 ``pack`` 成一行。"""
        super().__init__(
            master,
            text=text,
            font=get_font(T.FONT_SECTION),
            text_color=T.COLOR_TEXT,
            anchor="w",
        )
        self.pack(fill="x", pady=(T.SPACE_LG, T.SPACE_SM - 2))


class _Unchanged:
    """参数默认值哨兵，表示调用方没传这一项。"""

    def __repr__(self) -> str:
        return "未设置"


_UNCHANGED = _Unchanged()

# 尺寸稳定多久后才重算滚动条显隐；拖动时每帧重算要遍历 canvas item，会卡。
_AUTO_HIDE_MS = 120


class Row(Chainable, ctk.CTkFrame):
    """卡片里的一行；字段名用 :class:`FieldLabel` 放在行首，控件自行 ``pack``。"""

    def __init__(self, master: tk.Misc, **kwargs: Any) -> None:
        kwargs.setdefault("fg_color", "transparent")
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, **kwargs)


class RowHost:
    """给容器加上 ``row(index)``：按编号取一行并自动分配行距。

    混入 ``Card`` / ``Frame`` / ``CTkFrame``；行容器为 :class:`Row`，
    默认左右留 16，首行 / 中间行 / 末行的上下边距自动区分。
    """

    # 行默认布局：撑满宽度、左右留 16；上下边距按首/中/末行自动分配
    _ROW_LAYOUT: dict[str, Any] = {"fill": "x", "padx": 16}
    _ROW_PADY_FIRST: tuple[int, int] = (14, 10)
    _ROW_PADY_MIDDLE: tuple[int, int] = (0, 10)
    _ROW_PADY_LAST: tuple[int, int] = (0, 14)

    @property
    def _rows(self) -> dict[int, "Row"]:
        """按编号缓存的行容器；第一次用到时才建，子类不用记着初始化。"""
        rows = self.__dict__.get("_row_cache")
        if rows is None:
            rows = self.__dict__["_row_cache"] = {}
        return rows

    @property
    def _row_pady(self) -> dict[int, Any]:
        """调用方显式指定过 pady 的行；这些行不再自动分配上/下边距。"""
        pady = self.__dict__.get("_row_pady_cache")
        if pady is None:
            pady = self.__dict__["_row_pady_cache"] = {}
        return pady

    def _row_pady_for(self, position: int, total: int) -> tuple[int, int]:
        """按位置给默认上下边距：首行、中间行、末行各一套。"""
        if total <= 1 or position == 0:
            return self._ROW_PADY_FIRST
        if position == total - 1:
            return self._ROW_PADY_LAST
        return self._ROW_PADY_MIDDLE

    def _restack_rows(self) -> None:
        """行数变化后重排默认 pady；调用方显式指定过 pady 的行不动。"""
        keys = [key for key in sorted(self._rows) if self._rows[key].winfo_exists()]
        total = len(keys)
        for position, key in enumerate(keys):
            if key in self._row_pady:
                continue
            self._rows[key].pack_configure(pady=self._row_pady_for(position, total))

    def row(
            self,
            index: int = 1,
            *,
            fill: Any = _UNCHANGED,
            padx: Any = _UNCHANGED,
            pady: Any = _UNCHANGED,
            anchor: Any = _UNCHANGED,
            expand: Any = _UNCHANGED,
            side: Any = _UNCHANGED,
            ipadx: Any = _UNCHANGED,
            ipady: Any = _UNCHANGED,
            **options: Any,
    ) -> "Row":
        """取「第 ``index`` 行」的横向容器，没有就建一个。

        同一编号反复调用拿到同一个 Row；字段名用 :class:`FieldLabel` 放在行首。

        参数:
            index: 行号，序号小的在上；后建的低序号行会插到已有行前面。
            fill: ``pack`` 填充方式，默认 ``"x"``。
            padx: 左右外边距，默认 ``16``。
            pady: 上下外边距；不传按位置分配 ``(14, 10)/(0, 10)/(0, 14)``。
            anchor: 子控件对齐方式，默认由 Tk 决定（``"center"``）。
            expand: 是否占满剩余空间，默认 ``False``。
            side: 相对父容器的方位，默认 ``"top"``。
            ipadx: 容器内部水平留白。
            ipady: 容器内部垂直留白。
            **options: 其余 ``pack`` 参数，原样透传。

        不传的参数保持原样，``card.row(2, padx=0)`` 只改左右边距。

        注意:
            移除一行用 ``card.row(1).pack_forget()``；删掉中间行后，未显式设过
            ``pady`` 的行会自动重排。
        """
        given = {
            name: value
            for name, value in (
                ("fill", fill),
                ("padx", padx),
                ("anchor", anchor),
                ("expand", expand),
                ("side", side),
                ("ipadx", ipadx),
                ("ipady", ipady),
            )
            if value is not _UNCHANGED
        }
        given.update(options)
        explicit_pady = pady is not _UNCHANGED
        # 显式 pady 要直接进 pack：新建行会被 _restack_rows 跳过，否则间距贴在一起。
        if explicit_pady:
            given["pady"] = pady

        frame = self._rows.get(index)
        if frame is None or not frame.winfo_exists():
            frame = Row(self)
            layout = dict(self._ROW_LAYOUT)
            layout.update(given)
            later = next(
                (self._rows[key] for key in sorted(self._rows)
                 if key > index and self._rows[key].winfo_exists()),
                None,
            )
            if later is None:
                frame.pack(**layout)
            else:
                frame.pack(before=later, **layout)
            self._rows[index] = frame
            if explicit_pady:
                self._row_pady[index] = pady
            self._restack_rows()
        else:
            if explicit_pady:
                self._row_pady[index] = pady
                given["pady"] = pady
            if given:
                frame.pack_configure(**given)
        return frame


class Card(Chainable, RowHost, ctk.CTkFrame):
    """圆角卡片容器，可选在卡片上方带标题。

    ``title`` 画在卡片外上方，``inside_title`` 画在卡片内顶部并带分隔线；
    两者同传时以 ``inside_title`` 为准，卡片内容均放在卡片内部。

    参数:
        title: 卡片标题，画在卡片外；不传则无标题。
        inside_title: 卡片内部标题，传了就在内部顶部画标题和分隔线。
        **kwargs: 同 ``CTkFrame``，显式传同名参数可覆盖卡片样式。

    注意:
        外部标题是 ``master`` 的子控件：带 ``title`` 的卡片只能用 ``pack`` 放入
        ``master``；``padx`` / 顶部 ``pady`` 会同步给标题。``inside_title`` 不参与同步。
    """

    def __init__(
            self,
            master: tk.Misc,
            *,
            title: str = "",
            inside_title: str = "",
            **kwargs: Any,
    ) -> None:
        """建卡片；``inside_title`` 画在卡片内，``title`` 画在卡片外。"""
        kwargs.setdefault("fg_color", T.COLOR_CARD)
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", T.COLOR_BORDER)
        kwargs.setdefault("corner_radius", T.RADIUS_MEDIUM)
        super().__init__(master, **kwargs)
        # 卡片的圆角比普通容器显眼，强制走图片渲染（polygon 的弧有阶梯）。
        self._canvas._force_image_rect = True
        self.title_label = None
        # 标题在卡片内时，pack 不再同步外部边距
        self._title_inside = bool(inside_title)
        if inside_title:
            # 内部标题：标题行 + 1px 分隔线，内容自然排在其后
            self.header = ctk.CTkFrame(self, fg_color="transparent")
            self.header.pack(fill="x", padx=16, pady=(14, 0))
            self.title_label = ctk.CTkLabel(
                self.header,
                text=inside_title,
                font=get_font(T.FONT_SECTION),
                text_color=T.COLOR_TEXT,
                anchor="w",
            )
            self.title_label.pack(side="left")
            line = divider(self, pady=(10, 0))
            line.pack_configure(padx=16)
        elif title:
            self.title_label = ctk.CTkLabel(
                master,
                text=title,
                font=get_font(T.FONT_SECTION),
                text_color=T.COLOR_TEXT,
                anchor="w",
            )
            self.title_label.pack(fill="x", pady=(0, T.SPACE_SM))

    @property
    def body(self) -> "Card":
        """卡片的内容容器（当前即卡片自身）。

        调用方无需关心「既是边框又是内容容器」，内部结构变化也不影响调用代码。
        """
        return self

    def apply_theme(self, mode: Optional[str] = None) -> None:
        """按当前（或指定）外观刷新卡片与标题颜色，不重建控件。

        参数:
            mode: ``"light"`` / ``"dark"`` / ``"system"``；不传取当前外观，
                通常由 ``App.set_appearance_mode()`` 切换后统一调用。
        """
        self.configure(**style_of("card", "shell", mode))
        if self.title_label is not None:
            self.title_label.configure(**style_of("card", "title", mode))

    def pack(
            self,
            cnf: Any = None,
            side: Optional[str] = None,
            fill: Optional[str] = None,
            expand: Optional[bool] = None,
            padx: Any = None,
            pady: Any = None,
            anchor: Optional[str] = None,
            ipadx: Optional[int] = None,
            ipady: Optional[int] = None,
            **kwargs: Any,
    ) -> "Card":
        """``pack`` 卡片时把 ``padx`` / 顶部 ``pady`` 同步给外部标题。

        标题是 ``master`` 的子控件，不会自动跟随卡片外边距；顶部间距挪到标题上方，
        避免撑大标题与卡片之间的空隙。
        """
        options = {
            "side": side,
            "fill": fill,
            "expand": expand,
            "padx": padx,
            "pady": pady,
            "anchor": anchor,
            "ipadx": ipadx,
            "ipady": ipady,
        }
        kwargs = {**{key: value for key, value in options.items() if value is not None}, **kwargs}
        if self.title_label is not None and not self._title_inside:
            padx = kwargs.get("padx")
            if padx is None and cnf:
                padx = cnf.get("padx")
            pady = kwargs.get("pady")
            if pady is None and cnf:
                pady = cnf.get("pady")

            scale = getattr(self.title_label, "_apply_widget_scaling", None)
            if not callable(scale):
                scale = None

            label_cnf: dict[str, Any] = {}
            if padx is not None:
                # 卡片 pack 会按窗口缩放 padx；标题走原生 pack_configure 不缩放，需手动补上。
                if scale is not None:
                    if isinstance(padx, (tuple, list)):
                        padx = tuple(scale(value) for value in padx)
                    else:
                        padx = scale(padx)
                label_cnf["padx"] = padx
            if pady is not None:
                top, bottom = self._split_pady(pady)
                if scale is not None:
                    top = scale(top)
                label_cnf["pady"] = (top, T.SPACE_SM)
                # 顶部间距已经交给标题，卡片只保留底部间距
                kwargs = {**kwargs, "pady": (0, bottom)}
            if label_cnf:
                self.title_label.pack_configure(**label_cnf)
        if cnf:
            kwargs = {**cnf, **kwargs}
        super().pack(**kwargs)
        return self

    @staticmethod
    def _split_pady(pady: Any) -> tuple[Any, Any]:
        """把 ``pady`` 拆成 ``(top, bottom)``；单值表示上下相同。"""
        if isinstance(pady, (tuple, list)):
            values = list(pady)
            if len(values) == 1:
                return values[0], values[0]
            return values[0], values[1]
        return pady, pady


def _resolve(color: Any) -> Any:
    """令牌里的颜色是 (浅色, 深色) 元组，纯 tk 控件只认解析后的字符串。"""
    if isinstance(color, (tuple, list)) and len(color) == 2:
        from .theme import color_of

        return color_of(color)
    return color


def _canvas_bg(master: tk.Misc) -> str:
    """给 canvas 找一个实际的背景色：tk 的 canvas 不认 ``transparent``。"""
    try:
        value = master.cget("fg_color")
    except Exception:  # noqa: BLE001
        value = None
    if isinstance(value, (tuple, list)):
        return _resolve(value)
    if isinstance(value, str) and value and value != "transparent":
        return value
    return _resolve(T.COLOR_CARD)


def divider(
        master: tk.Misc,
        *,
        pady: tuple = (T.SPACE_MD, 0),
        text: str = "",
        dashed: bool = False,
        color: Any = None,
) -> tk.Misc:
    """分隔线；用 Frame 而不是 ttk.Separator，颜色好控制。

    参数:
        master: 父容器。
        pady: ``(上, 下)`` 外边距，默认 ``(12, 0)``。
        text: 给了就在线中间挖个口、放这行字（从左边起排）。
        dashed: ``True`` 时画成虚线（canvas 画的短线段）。
        color: 线的颜色，默认 ``COLOR_BORDER``。

    返回:
        已 ``pack(fill="x")`` 的一行容器。
    """
    line_color = color or T.COLOR_BORDER
    if not text and not dashed:
        # 纯 tk.Frame：CTkFrame 的 1px 高度会被它自己的圆角/描边吃掉，画不出来
        line = tk.Frame(master, height=1, bg=_resolve(line_color))
        line.pack(fill="x", pady=pady)
        return line

    row = ctk.CTkFrame(master, fg_color="transparent")
    row.pack(fill="x", pady=pady)

    if text:
        label = ctk.CTkLabel(
            row,
            text=text,
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_MUTED,
            fg_color="transparent",
        )
        label.pack(side="left", padx=(0, 10))
    _line(row, line_color, dashed, side="left", fill="x", expand=True)
    return row


def _line(master: tk.Misc, color: Any, dashed: bool, **pack_options: Any) -> tk.Misc:
    """画一根实线或虚线；虚线用 canvas 的短线段拼。"""
    if not dashed:
        line = tk.Frame(master, height=1, bg=_resolve(color))
        line.pack(**pack_options)
        return line

    canvas = tk.Canvas(
        master, height=1, bg=_canvas_bg(master), highlightthickness=0, bd=0
    )
    canvas.pack(**pack_options)
    fill = _resolve(color)

    def redraw(_event: tk.Event = None) -> None:
        """宽度变了就重画一遍：短线段在 canvas 里不会自己拉伸。"""
        canvas.delete("all")
        width = max(1, canvas.winfo_width())
        step, gap = 4, 4
        x = 0
        while x < width:
            canvas.create_line(x, 0, min(width, x + step), 0, fill=fill)
            x += step + gap

    canvas.bind("<Configure>", redraw)
    redraw()
    return canvas


def vertical_divider(
        master: tk.Misc, *, height: int = 20, padx: tuple = (0, 0), color: Any = None
) -> tk.Frame:
    """1px 宽的竖向分隔线，用来隔开同一行里的几块内容。"""
    line = tk.Frame(master, width=1, height=height, bg=_resolve(color or T.COLOR_BORDER))
    line.pack(side="left", fill="y", padx=padx)
    return line


def style_scrollbar(bar: ctk.CTkScrollbar) -> ctk.CTkScrollbar:
    """把任意 ``CTkScrollbar`` 调成窄条淡色。

    滑块宽度 = 控件宽 - 两侧 ``border_spacing``（默认 0），滚动容器主题里是 4；
    两处必须统一，否则并排会一粗一细。

    参数:
        bar: ``CTkScrollbar`` 实例。

    返回:
        同一个 ``bar``，便于链式调用。
    """
    bar.configure(
        width=T.SCROLLBAR_WIDTH,
        border_spacing=T.SCROLLBAR_SPACING,
        fg_color="transparent",
        button_color=T.COLOR_SCROLLBAR,
        button_hover_color=T.COLOR_SCROLLBAR_HOVER,
    )
    return bar


def style_scrollable(frame: ctk.CTkScrollableFrame) -> ctk.CTkScrollableFrame:
    """把 ``CTkScrollableFrame`` 的滚动条调成窄条淡色。

    滚动条藏在私有属性 ``_scrollbar`` 里；CTk 升级改名会静默失效（不报错）。

    参数:
        frame: ``CTkScrollableFrame`` 实例；其它控件原样返回。

    返回:
        同一个 ``frame``，便于链式调用。
    """
    bar = getattr(frame, "_scrollbar", None)
    if bar is not None:
        style_scrollbar(bar)
    canvas = getattr(frame, "_parent_canvas", None)
    if canvas is not None:
        # CTk 默认 yscrollincrement=1，一格滚轮只挪 20px；调到 3 倍（60px）
        canvas.configure(yscrollincrement=3)
    return frame


class Scrollable(ctk.CTkScrollableFrame):
    """已配好滚动条样式的透明滚动容器。

    构造参数与 ``CTkScrollableFrame`` 一致（``fg_color`` 默认透明）；
    摆位由调用方决定，``pack`` / ``grid`` 都行。

    参数:
        auto_hide: 内容放得下时自动隐藏滚动条，默认 ``True``；位置提前预留不跳动。
            传 ``False`` 恢复常驻滚动条。
    """

    def __init__(self, master: tk.Misc, *, auto_hide: bool = True, **kwargs: Any) -> None:
        """建透明滚动容器，并套用库的滚动条样式。"""
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        style_scrollable(self)
        # CTkScrollbar 默认请求高度 200（125% 下 250），和画布同处一个 grid 行；
        # 一显示就会把行高撑到 200，画布跟着变高，内容又「放得下」触发隐藏，
        # auto_hide 便在显示 / 隐藏之间死循环。请求高度压到 1px 后，行高只由
        # 画布和外层尺寸决定，滚动条实际高度仍由 grid 的 sticky="nsew" 拉满。
        if str(getattr(self, "_orientation", "vertical")) == "vertical":
            self._scrollbar.configure(height=1)
        self._auto_hide = bool(auto_hide)
        self._scrollbar_hidden = False
        self._auto_hide_job: Optional[str] = None
        if self._auto_hide:
            self._reserve_scrollbar_lane()
            self.bind("<Configure>", self._on_auto_hide_configure, add="+")
            self._parent_canvas.bind(
                "<Configure>", self._on_auto_hide_configure, add="+"
            )
            # 构造期只排一次 idle：尺寸要等布局才准，排两次会与分帧构建叠加白算。
            self.after_idle(self._initial_layout)

    def _reserve_scrollbar_lane(self) -> None:
        """给滚动条留一条和它原本一样宽的 lane，隐藏时内容宽度不变。"""
        lane = self._scrollbar.winfo_reqwidth()
        if lane <= 1:
            lane = int(round(self._apply_widget_scaling(T.SCROLLBAR_WIDTH)))
        self._parent_frame.grid_columnconfigure(1, minsize=int(lane))

    def _initial_layout(self) -> None:
        """首帧后补一次：重算 lane 宽度并判断要不要隐藏滚动条。"""
        if not self.winfo_exists():
            return
        self._reserve_scrollbar_lane()
        self._sync_auto_hide()

    def _on_auto_hide_configure(self, _event: Any = None) -> None:
        """尺寸停稳后再判断，拖动过程中反复触发只留最后一次。"""
        if self._auto_hide_job is not None:
            try:
                self.after_cancel(self._auto_hide_job)
            except tk.TclError:
                pass
            self._auto_hide_job = None
        try:
            self._auto_hide_job = self.after(_AUTO_HIDE_MS, self._run_auto_hide)
        except tk.TclError:
            self._auto_hide_job = None

    def _run_auto_hide(self) -> None:
        """跑一次延迟判断，并清掉排队标记。"""
        self._auto_hide_job = None
        self._sync_auto_hide()

    def _sync_auto_hide(self) -> None:
        """内容放得下就隐藏滚动条，放不下再显示。"""
        if not self._auto_hide or not self.winfo_exists():
            return
        canvas = self._parent_canvas
        bbox = canvas.bbox("all")
        content = (bbox[3] - bbox[1]) if bbox else 0
        view = max(1, canvas.winfo_height())
        needed = content > view + 1
        if needed and self._scrollbar_hidden:
            self._scrollbar.grid()
            self._scrollbar_hidden = False
        elif not needed and not self._scrollbar_hidden:
            self._scrollbar.grid_remove()
            self._scrollbar_hidden = True

    def suspend_scrollbar(self) -> None:
        """构建期间冻结滚动条重绘。

        分帧加卡片时每次 ``set`` 都要重画整条，累积很慢；冻结后只记最后一次参数，
        :meth:`resume_scrollbar` 时补画一次。
        """
        depth = getattr(self, "_scrollbar_suspend", 0)
        self._scrollbar_suspend = depth + 1
        if depth == 0:
            self._scrollbar_set_saved = self._scrollbar.set
            self._scrollbar_last = None
            self._scrollbar.set = self._ignore_scrollbar_set

    def _ignore_scrollbar_set(self, *args: Any, **kwargs: Any) -> None:
        """冻结期间只记住最后一次调用参数。"""
        self._scrollbar_last = (args, kwargs)

    def resume_scrollbar(self) -> None:
        """解除冻结，并按最后一次参数补画一次滚动条。"""
        depth = getattr(self, "_scrollbar_suspend", 0)
        if depth <= 0:
            return
        self._scrollbar_suspend = depth - 1
        if self._scrollbar_suspend:
            return
        self._scrollbar.set = self._scrollbar_set_saved
        if self._scrollbar_last is not None:
            args, kwargs = self._scrollbar_last
            self._scrollbar_last = None
            if self.winfo_exists():
                self._scrollbar.set(*args, **kwargs)


def empty_hint(master: tk.Misc, title: str, detail: str = "") -> ctk.CTkFrame:
    """居中的空状态：一行主提示 + 一行补充说明。

    参数:
        master: 父容器。
        title: 主提示（如「这里还没有内容」）。
        detail: 补充说明；为空时只显示一行。

    返回:
        透明容器，已经装好 1~2 行灰色文字；摆放由调用方决定。
    """
    box = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(box, text=title, font=get_font(T.FONT_BODY), text_color=T.COLOR_MUTED).pack()
    if detail:
        ctk.CTkLabel(
            box,
            text=detail,
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_MUTED,
            justify="center",
        ).pack(pady=(6, 0))
    return box


class FieldLabel(Textual, ctk.CTkLabel):
    """卡片内左对齐的字段名，宽度固定让右边控件能对齐成一列。"""

    def __init__(self, master: tk.Misc, text: str, *, width: int = 50, height: int = 38) -> None:
        """建固定宽度的字段名标签，让右边控件能对齐成一列。"""
        super().__init__(
            master,
            text=text,
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_MUTED,
            width=width,
            height=height,
            anchor="w",
        )


class HintLabel(Textual, ctk.CTkLabel):
    """字段下方的说明文字（左对齐、多行左对齐），构造时尚未摆位。"""

    def __init__(self, master: tk.Misc, text: str) -> None:
        """建字段说明标签（左对齐、多行左对齐），构造时尚未摆位。"""
        super().__init__(
            master,
            text=text,
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_MUTED,
            anchor="w",
            justify="left",
        )


def _make_layout_chainable() -> None:
    """让 ctk 组件的 ``pack`` / ``grid`` / ``place`` 返回控件自身。

    Tk 的布局方法固定返回 ``None``；这里在 ``CTkBaseClass`` 上补一层包装，
    保留原参数提示并返回控件本身，从而支持链式写法。
    """
    base = ctk.CTkBaseClass
    if getattr(base, "_ctk_kit_chainable", False):
        return

    original_pack = base.pack
    original_grid = base.grid
    original_place = base.place

    def pack(
            self: Any,
            side: Optional[str] = None,
            fill: Optional[str] = None,
            expand: Optional[bool] = None,
            padx: Any = None,
            pady: Any = None,
            anchor: Optional[str] = None,
            ipadx: Optional[int] = None,
            ipady: Optional[int] = None,
            **kwargs: Any,
    ) -> Any:
        """按 ``side`` / ``fill`` / ``expand`` … 摆放，返回控件本身。"""
        options = {
            "side": side,
            "fill": fill,
            "expand": expand,
            "padx": padx,
            "pady": pady,
            "anchor": anchor,
            "ipadx": ipadx,
            "ipady": ipady,
        }
        original_pack(
            self, **{key: value for key, value in options.items() if value is not None}, **kwargs
        )
        return self

    def grid(
            self: Any,
            row: Optional[int] = None,
            column: Optional[int] = None,
            rowspan: Optional[int] = None,
            columnspan: Optional[int] = None,
            sticky: Optional[str] = None,
            padx: Any = None,
            pady: Any = None,
            ipadx: Optional[int] = None,
            ipady: Optional[int] = None,
            **kwargs: Any,
    ) -> Any:
        """按网格摆放，返回控件本身。"""
        options = {
            "row": row,
            "column": column,
            "rowspan": rowspan,
            "columnspan": columnspan,
            "sticky": sticky,
            "padx": padx,
            "pady": pady,
            "ipadx": ipadx,
            "ipady": ipady,
        }
        original_grid(
            self, **{key: value for key, value in options.items() if value is not None}, **kwargs
        )
        return self

    def place(
            self: Any,
            x: Any = None,
            y: Any = None,
            relx: Any = None,
            rely: Any = None,
            relwidth: Any = None,
            relheight: Any = None,
            width: Any = None,
            height: Any = None,
            anchor: Optional[str] = None,
            bordermode: Optional[str] = None,
            **kwargs: Any,
    ) -> Any:
        """按绝对/相对坐标摆放，返回控件本身。"""
        options = {
            "x": x,
            "y": y,
            "relx": relx,
            "rely": rely,
            "relwidth": relwidth,
            "relheight": relheight,
            "width": width,
            "height": height,
            "anchor": anchor,
            "bordermode": bordermode,
        }
        original_place(
            self, **{key: value for key, value in options.items() if value is not None}, **kwargs
        )
        return self

    base.pack = pack
    base.grid = grid
    base.place = place
    base._ctk_kit_chainable = True


_make_layout_chainable()
