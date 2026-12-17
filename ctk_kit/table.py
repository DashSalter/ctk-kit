"""带表头的表格：固定表头 + 可滚动内容区。

不用 ``ttk.Treeview``：Windows 系统主题的配色无法跟 :mod:`ctk_kit.tokens`
对齐。改用两个 ``tk.Canvas`` 自绘，配色取自令牌、表头固定；行数上万时用
``page_size`` 分页。
"""

from __future__ import annotations

import math
import tkinter as tk
from collections.abc import Mapping
from tkinter import font as tkfont
from typing import Any, Callable, Optional, Sequence, Tuple

import customtkinter as ctk

from . import tokens as T
from .fonts import get_font
from .icons import icon_path
from .layout import style_scrollbar
from .pagination import Pagination
from .scrolling import find_scrollable, wheel_step
from .theme import color_of

try:  # Pillow 缺失时单元格退回纯文字 / 简单绘制
    from PIL import Image, ImageDraw, ImageTk

    _HAS_PIL = True
except Exception:  # noqa: BLE001
    _HAS_PIL = False

#: 列定义 ``(标题, 宽度, 对齐)``；宽度 ``None`` 吃掉剩余空间。
Column = Tuple[str, Optional[int], str]

#: 单元格类型：文本 / 勾选 / 图标 / 操作按钮。
_CELL_KINDS = ("text", "check", "icon", "action")

_CELL_PAD = 12  # 单元格左右内边距（逻辑像素）
_MIN_COL_WIDTH = 60  # 被挤压时每列保留的最小宽度（逻辑像素）
_SCROLLBAR_GAP = 0  # 滚动条与内容区之间的间距（逻辑像素）

#: 图片缓存：(类型, 名字/尺寸, 颜色...) → ``PhotoImage``；canvas 图片必须常驻内存。
_PHOTO_CACHE: dict[tuple, Any] = {}


def _check_photo(size: int, checked: bool, accent: str, mark: str, border: str) -> Any:
    """画一个勾选框，4 倍超采样后缩小，避免边缘锯齿。

    参数:
        size: 物理像素边长。
        checked: 是否勾选（勾选填主色 + 白色勾，未勾选只描边）。
        accent: 勾选态填充色。
        mark: 勾选态对勾颜色。
        border: 未勾选态描边色。
    """
    key = ("check", size, checked, accent, mark, border)
    cached = _PHOTO_CACHE.get(key)
    if cached is not None:
        return cached
    scale = 4
    edge = max(8, size * scale)
    image = Image.new("RGBA", (edge, edge), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    pad = max(2, round(edge * 0.06))
    radius = round(edge * 0.28)
    box = (pad, pad, edge - pad - 1, edge - pad - 1)
    if checked:
        draw.rounded_rectangle(box, radius=radius, fill=accent)
        draw.line(
            [
                (edge * 0.27, edge * 0.52),
                (edge * 0.44, edge * 0.68),
                (edge * 0.73, edge * 0.34),
            ],
            fill=mark,
            width=max(2, round(edge * 0.1)),
            joint="curve",
        )
    else:
        draw.rounded_rectangle(
            box, radius=radius, outline=border, width=max(2, round(edge * 0.07))
        )
    photo = ImageTk.PhotoImage(image.resize((size, size), Image.LANCZOS))
    _PHOTO_CACHE[key] = photo
    return photo


def _icon_photo(name: str, size: int, color: str) -> Any:
    """把内置 / 自定义图标按颜色染成 ``PhotoImage``；失败返回 ``None``。"""
    key = ("icon", name, size, color)
    cached = _PHOTO_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        source = Image.open(icon_path(name)).convert("RGBA")
        source = source.resize((size, size), Image.LANCZOS)
        layer = Image.new("RGBA", (size, size), color)
        layer.putalpha(source.getchannel("A"))
        photo = ImageTk.PhotoImage(layer)
    except Exception:  # noqa: BLE001 - 图标缺失不该让整张表画不出来
        return None
    _PHOTO_CACHE[key] = photo
    return photo


def _pill_photo(width: int, height: int, fill: str) -> Any:
    """操作单元格的胶囊底：3 倍超采样，圆角取高度一半。"""
    key = ("pill", width, height, fill)
    cached = _PHOTO_CACHE.get(key)
    if cached is not None:
        return cached
    scale = 3
    edge_w, edge_h = width * scale, height * scale
    image = Image.new("RGBA", (edge_w, edge_h), (0, 0, 0, 0))
    ImageDraw.Draw(image).rounded_rectangle(
        (0, 0, edge_w - 1, edge_h - 1), radius=(edge_h - 1) // 2, fill=fill
    )
    photo = ImageTk.PhotoImage(image.resize((width, height), Image.LANCZOS))
    _PHOTO_CACHE[key] = photo
    return photo



def _normalize_column(column: Any) -> Column:
    """把 ``"名称"`` / ``(标题, 宽度)`` / ``(标题, 宽度, 对齐)`` 补成完整三元组。

    只写列名时宽度自动分配（和其它 ``None`` 列平分剩余宽度）。
    """
    if isinstance(column, str):
        return (column, None, "w")
    if len(column) == 3:
        title, width, anchor = column
    elif len(column) == 2:
        title, width = column
        anchor = "w"
    else:
        raise ValueError(f"列定义要 1–3 项，收到 {column!r}")
    if anchor not in ("w", "center", "e"):
        raise ValueError(f"列对齐只能是 w / center / e，收到 {anchor!r}")
    return (str(title), width, anchor)


def _resolve_kinds(
    columns: Sequence[Column], cell_kinds: Optional[Mapping[Any, str]]
) -> list[str]:
    """把 ``{列标题或下标: 类型}`` 摊平成与列一一对应的类型列表。

    参数:
        columns: 已规范化的列定义。
        cell_kinds: 列标题或下标 → ``text`` / ``check`` / ``icon`` / ``action``。
            没写的列按 ``text`` 处理。
    """
    kinds: list[str] = []
    for index, column in enumerate(columns):
        kind = "text"
        if cell_kinds:
            kind = cell_kinds.get(column[0], cell_kinds.get(index, "text"))
        kind = str(kind)
        if kind not in _CELL_KINDS:
            raise ValueError(f"单元格类型只能是 {' / '.join(_CELL_KINDS)}，收到 {kind!r}")
        kinds.append(kind)
    return kinds


def _fit_text(
    text: str,
    max_width: float,
    measure: tkfont.Font,
    cache: Optional[dict] = None,
) -> str:
    """把文字截到列宽以内，超出部分用省略号，避免画到下一列上。

    ``cache`` 用来记住每个字符串的完整宽度：拖动窗口时列宽连续变化，
    但文本本身没变，没必要每帧对每个单元格重跑一次 Tk 的 ``measure``。
    """
    if max_width <= 0:
        return ""
    if cache is not None:
        full_width = cache.get(text)
        if full_width is None:
            full_width = cache[text] = measure.measure(text)
    else:
        full_width = measure.measure(text)
    if full_width <= max_width:
        return text
    ellipsis = "…"
    if measure.measure(ellipsis) > max_width:
        return ""
    low, high = 0, len(text)
    while low < high:
        mid = (low + high + 1) // 2
        if measure.measure(text[:mid] + ellipsis) <= max_width:
            low = mid
        else:
            high = mid - 1
    return text[:low] + ellipsis


class Table(ctk.CTkFrame):
    """带固定表头的表格；构造后未摆位，用 :meth:`set_rows` 填数据。

    参数:
        master: 父容器。
        columns: 列定义 ``(标题, 宽度, 对齐)``；宽度 ``None`` 吃掉剩余宽度。
        row_height: 每行高度（逻辑像素），默认 40。
        header_height: 表头高度（逻辑像素），默认 40。
        max_visible_rows: 最多显示行数，超出出现滚动条，默认 8。
        striped: 是否给隔行加淡底色，默认 ``False``。
        empty_text: 没有数据时内容区居中显示的提示。
        page_size: 每页行数；大于 0 出现分页条，默认 0（不分页）。
        command: 点击行回调，参数为**全量数据**下标（从 0 开始）。
        on_columns_change: 列顺序 / 列宽变化回调，参数为新的列标题列表。
        cell_kinds: 列标题或下标 → 单元格类型，可选值：
            ``text`` 文本、``check`` 勾选、``icon`` 图标、``action`` 操作按钮；
            未声明的列按 ``text`` 处理。勾选列的值用 ``bool``，图标列用图标名，
            操作列用按钮文字。
        on_cell_toggle: 勾选列被点击回调 ``(行下标, 列标题, 新值)``，
            数据已就地更新，重画由表格完成。
        on_cell_action: 操作列被点击回调 ``(行下标, 列标题, 动作文字)``。
    """

    def __init__(
        self,
        master: tk.Misc,
        columns: Sequence[Sequence[Any]],
        *,
        row_height: int = 40,
        header_height: int = 40,
        max_visible_rows: int = 8,
        striped: bool = False,
        empty_text: str = "暂无数据",
        page_size: int = 0,
        command: Optional[Callable[[int], None]] = None,
        on_columns_change: Optional[Callable[[list[str]], None]] = None,
        cell_kinds: Optional[Mapping[Any, str]] = None,
        on_cell_toggle: Optional[Callable[[int, str, bool], None]] = None,
        on_cell_action: Optional[Callable[[int, str, str], None]] = None,
    ) -> None:
        """建表头与内容区；列宽、行高、最多可见行数在这里定下来。"""
        super().__init__(
            master,
            fg_color=T.COLOR_CARD,
            border_width=0,
            corner_radius=0,
        )
        self._columns = [_normalize_column(column) for column in columns]
        if not self._columns:
            raise ValueError("Table 至少要有一列")
        self._kinds = _resolve_kinds(self._columns, cell_kinds)
        self._on_cell_toggle = on_cell_toggle
        self._on_cell_action = on_cell_action
        self._hover_cell: Optional[tuple[int, int]] = None
        self._row_height = row_height
        self._header_height = header_height
        self._max_visible_rows = max(1, max_visible_rows)
        self._striped = striped
        self._empty_text = empty_text
        self._all_rows: list[list[Any]] = []
        self._rows: list[list[Any]] = []
        self._widths: list[float] = []
        self._page_size = max(0, int(page_size))
        self._page = 1
        self._pager: Optional[Pagination] = None
        self._command = command
        self._on_columns_change = on_columns_change
        self._selected: Optional[int] = None

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._header_canvas = tk.Canvas(
            self,
            height=self._px(header_height),
            bd=0,
            highlightthickness=0,
            bg=color_of(T.COLOR_SOFT),
        )
        self._header_canvas.grid(row=0, column=0, columnspan=2, sticky="ew")

        self._canvas = tk.Canvas(
            self,
            bd=0,
            highlightthickness=0,
            bg=color_of(T.COLOR_CARD),
        )
        self._canvas.grid(row=1, column=0, sticky="nsew")

        # 滚动条只落在内容区右侧，跨表头铺满会顶到头、像贴在表头上
        self._scrollbar = ctk.CTkScrollbar(
            self, command=self._canvas.yview, orientation="vertical"
        )
        style_scrollbar(self._scrollbar)
        self._scrollbar.grid(
            row=1,
            column=1,
            sticky="ns",
            padx=(self._px(_SCROLLBAR_GAP), 0),
            pady=(1, self._px(1)),
        )

        self._canvas.configure(yscrollcommand=self._on_scroll)

        self._drag_index: Optional[int] = None
        self._drag_start = 0
        self._drag_base: list[float] = []
        self._drag_cols: list[tuple] = []
        # 拖动列本身换顺序（和拖边界改宽度是两套状态）
        self._move_index: Optional[int] = None
        self._move_changed = False
        # 刚交换过的那一列原来的区间：指针还在里面时不换回去，避免闪动
        self._move_lock: Optional[tuple[float, float]] = None
        self._hover_index: Optional[int] = None
        self._hover_edge: Optional[int] = None
        # 鼠标悬停的数据行（世界坐标），只给悬停行铺一层淡底
        self._hover_row: Optional[int] = None
        self._redraw_job: Optional[str] = None
        self._scroll_job: Optional[str] = None
        self._scroll_pending: Optional[tuple] = None
        self._text_widths: dict = {}
        #: 当前绘制行区间（世界坐标，含缓冲）；区间变化才重画。
        self._drawn_range: Optional[tuple[int, int]] = None
        self._header_canvas.bind("<Button-1>", self._on_header_press)
        self._header_canvas.bind("<B1-Motion>", self._on_header_drag)
        self._header_canvas.bind("<ButtonRelease-1>", self._on_header_release)
        self._header_canvas.bind("<Motion>", self._on_header_motion)
        self._header_canvas.bind("<Leave>", self._on_header_leave)

        self._canvas.bind("<Configure>", self._schedule_redraw)
        self._canvas.bind("<Button-1>", self._on_click, add="+")
        self._canvas.bind("<Motion>", self._on_row_motion, add="+")
        self._canvas.bind("<Leave>", self._on_row_leave, add="+")
        self._header_canvas.bind("<Configure>", self._schedule_redraw)
        for canvas in (self._canvas, self._header_canvas):
            canvas.bind("<MouseWheel>", self._on_wheel)
            canvas.bind("<Button-4>", self._on_wheel_linux)
            canvas.bind("<Button-5>", self._on_wheel_linux)

        # 四条 1px 线自己描边框并贯穿整个控件：CTkFrame 自带边框会和它们
        # 叠成 2px，分页条区域还会缺右边线。
        self._top_line = tk.Frame(
            self, bg=color_of(T.COLOR_BORDER), height=1, bd=0, highlightthickness=0
        )
        self._top_line.place(x=0, y=0, relwidth=1, height=1)

        self._bottom_line = tk.Frame(
            self, bg=color_of(T.COLOR_BORDER), height=1, bd=0, highlightthickness=0
        )
        self._bottom_line.place(x=0, rely=1.0, y=-1, relwidth=1, height=1)

        # 右侧竖线贴最右边缘，不会被滚动条盖住
        self._side_line = tk.Frame(
            self, bg=color_of(T.COLOR_BORDER), width=1, bd=0, highlightthickness=0
        )
        self._side_line.place(relx=1.0, x=-1, y=0, relheight=1.0)

        # 左侧竖线用一条贯穿全高的 Frame，避免两个画布拼线时错位
        self._left_line = tk.Frame(
            self, bg=color_of(T.COLOR_BORDER), width=1, bd=0, highlightthickness=0
        )
        self._left_line.place(x=0, y=0, relheight=1.0)

        self._sync_pager()
        self._sync_height()
        self._redraw()

    # ---- 属性 ----
    @property
    def pages(self) -> int:
        """总页数；不分页时固定为 1。"""
        if self._page_size <= 0:
            return 1
        return max(1, math.ceil(len(self._all_rows) / self._page_size))

    @property
    def page(self) -> int:
        """当前页码，从 1 开始；不分页时固定为 1。"""
        return self._page

    @property
    def page_size(self) -> int:
        """每页行数；0 表示不分页。"""
        return self._page_size

    @property
    def striped(self) -> bool:
        """当前是否给隔行加了一层淡底色。"""
        return self._striped

    def set_striped(self, flag: bool) -> None:
        """开 / 关隔行底色，立即重画当前数据；不影响数据和选中状态。

        参数:
            flag: ``True`` 开斑马纹，``False`` 只留纯色底。
        """
        flag = bool(flag)
        if flag == self._striped:
            return
        self._striped = flag
        self._redraw()

    def set_rows(self, rows: Sequence[Any]) -> None:
        """整批替换数据。

        参数:
            rows: 每行序列（按列顺序）或字典（按列标题取值）；文本列转 ``str()``，
                勾选列转 ``bool``，图标 / 操作列转 ``str``。
        """
        self._all_rows = [self._row_cells(row) for row in rows]
        if self._selected is not None and self._selected >= len(self._all_rows):
            self._selected = None
        self._page = 1
        self._sync_page()
        self._sync_pager()
        self._sync_height()
        self._redraw()

    def _row_cells(self, row: Any) -> list[Any]:
        """把一行（序列或字典）按列类型归一：文本转 str、勾选转 bool。"""
        if isinstance(row, Mapping):
            values = [row.get(column[0], "") for column in self._columns]
        else:
            values = list(row)
        cells: list[Any] = []
        for index in range(len(self._columns)):
            value = values[index] if index < len(values) else ""
            cells.append(self._normalize_cell(index, value))
        return cells

    def _normalize_cell(self, index: int, value: Any) -> Any:
        """按列类型归一化单个单元格的值。"""
        kind = self._kinds[index]
        if kind == "check":
            return bool(value)
        if kind in ("icon", "action"):
            return "" if value is None else str(value)
        return str(value)

    def rows(self) -> list[list[Any]]:
        """全部数据的浅拷贝（分页时也是全量，不是当前页）。

        文本列是 ``str``，勾选列是 ``bool``，图标 / 操作列是 ``str``。
        """
        return [list(row) for row in self._all_rows]

    def set_cell(self, row: int, column: Any, value: Any) -> None:
        """改单个单元格的值并重画（只在该行位于当前页时真正重画）。

        参数:
            row: 全量数据行下标，从 0 开始。
            column: 列标题或列下标。
            value: 新值；按列类型自动归一化（勾选列转 bool）。
        """
        index = self._column_index(column)
        self._all_rows[row][index] = self._normalize_cell(index, value)
        start = (self._page - 1) * self._page_size if self._page_size > 0 else 0
        if start <= row < start + len(self._rows):
            self._sync_page()
            self._redraw()

    def _column_index(self, column: Any) -> int:
        """列标题或下标 → 列下标；找不到抛 ``KeyError``。"""
        if isinstance(column, int):
            if not 0 <= column < len(self._columns):
                raise KeyError(f"列下标越界：{column}")
            return column
        for index, item in enumerate(self._columns):
            if item[0] == str(column):
                return index
        raise KeyError(f"没有叫 {column!r} 的列")

    def get_selected(self) -> Optional[int]:
        """当前选中行的下标（全量数据，从 0 开始）；没选中返回 ``None``。"""
        return self._selected

    def select(self, index: Optional[int]) -> None:
        """选中一行；传 ``None`` 取消选中。

        分页时选中项不在当前页会自动翻到对应页。
        """
        if index is None or not (0 <= index < len(self._all_rows)):
            index = None
        if index != self._selected:
            self._selected = index
            if index is not None and self._page_size > 0:
                page = index // self._page_size + 1
                if page != self._page:
                    self._page = page
                    self._sync_page()
                    if self._pager is not None:
                        self._pager.set_page(page)
        if index is not None and self._page_size <= 0:
            # 虚拟化后视口外的行不绘制，选中远处的行时先把它滚进视口
            self._ensure_row_visible(index)
        self._redraw()

    def clear_selection(self) -> None:
        """取消选中当前行。"""
        self.select(None)

    def row_at(self, y: int) -> Optional[int]:
        """把内容区画布上的 y 坐标换成行下标；落在空白处返回 ``None``。

        分页时返回的仍是**全量数据**下标，挂右键菜单时用它定位行。
        """
        if not self._rows:
            return None
        local = int(self._canvas.canvasy(y) // self._px(self._row_height))
        if not 0 <= local < len(self._rows):
            return None
        offset = (self._page - 1) * self._page_size if self._page_size > 0 else 0
        return offset + local

    def column_at(self, x: int) -> Optional[int]:
        """把内容区画布上的 x 坐标换成列下标；落在右侧空白返回 ``None``。

        和 :meth:`row_at` 一样用画布坐标，直接传鼠标事件的 ``event.x`` 即可。
        """
        if not self._widths:
            return None
        local = self._canvas.canvasx(x)
        pad = self._px(_CELL_PAD)
        left = 0.0
        for index, width in enumerate(self._widths):
            right = left + width + pad * 2
            if left <= local < right:
                return index
            left = right
        return None

    def cell_at(self, x: int, y: int) -> Optional[tuple[int, int]]:
        """把画布坐标换成 ``(行下标, 列下标)``；行或列落空返回 ``None``。"""
        row = self.row_at(y)
        column = self.column_at(x)
        if row is None or column is None:
            return None
        return row, column

    def area_at(self, event: Any) -> tuple[str, Optional[int], Optional[int]]:
        """把右键事件换成 ``(区域, 行, 列)``，用于区分菜单落点。

        区域为 ``"header"``（行恒 ``None``）、``"cell"`` 或 ``"empty"``。
        """
        if event.widget is self._header_canvas:
            return "header", None, self.column_at(event.x)
        row = self.row_at(event.y)
        column = self.column_at(event.x)
        if row is None or column is None:
            return "empty", row, column
        return "cell", row, column

    def _on_row_motion(self, event: Any) -> None:
        """悬停行变化时重画；悬停到操作单元格时换手型并高亮按钮。"""
        index = self.row_at(event.y)
        column = self.column_at(event.x)
        kind = self._kinds[column] if column is not None else "text"
        hot = index is not None and kind in ("check", "action")
        cursor = "hand2" if hot else ""
        if self._canvas.cget("cursor") != cursor:
            self._canvas.configure(cursor=cursor)
        cell = (index, column) if hot and kind == "action" else None
        changed = index != self._hover_row or cell != self._hover_cell
        self._hover_row = index
        self._hover_cell = cell
        if changed:
            self._redraw()

    def _on_row_leave(self, event: Any) -> None:
        """鼠标离开内容区时清掉悬停行 / 悬停单元格与手型。"""
        if self._hover_row is None and self._hover_cell is None:
            return
        self._hover_row = None
        self._hover_cell = None
        self._canvas.configure(cursor="")
        self._redraw()

    def _on_click(self, event: Any) -> None:
        """点击内容区：勾选 / 操作单元格走各自的回调，其余选中行并通知 ``command``。"""
        index = self.row_at(event.y)
        if index is None:
            return
        column = self.column_at(event.x)
        kind = self._kinds[column] if column is not None else "text"
        self._selected = index
        if column is not None and kind == "check":
            self._toggle_cell(index, column)
        elif column is not None and kind == "action":
            self._redraw()
            if self._on_cell_action is not None:
                self._on_cell_action(
                    index,
                    self._columns[column][0],
                    str(self._all_rows[index][column]),
                )
        else:
            self._redraw()
            if self._command is not None:
                self._command(index)

    def _toggle_cell(self, row: int, column: int) -> None:
        """翻转勾选单元格，重画并通知 ``on_cell_toggle``。"""
        value = not bool(self._all_rows[row][column])
        self._all_rows[row][column] = value
        self._sync_page()
        self._redraw()
        if self._on_cell_toggle is not None:
            self._on_cell_toggle(row, self._columns[column][0], value)

    def set_page(self, page: int) -> None:
        """跳到指定页；不分页时什么也不做。

        参数:
            page: 页码，从 1 开始；超出范围会夹到第一页/最后一页。
        """
        if self._page_size <= 0:
            return
        self._page = max(1, min(int(page), self.pages))
        self._sync_page()
        if self._pager is not None:
            self._pager.set_page(self._page)
        self._sync_height()
        self._redraw()

    def set_page_size(self, size: int) -> None:
        """改每页行数；传 0 关闭分页。

        参数:
            size: 每页行数，0 表示不分页；改完会回到第一页。
        """
        size = max(0, int(size))
        if size == self._page_size:
            return
        self._page_size = size
        self._page = 1
        if size <= 0 and self._pager is not None:
            self._pager.destroy()
            self._pager = None
        self._sync_page()
        self._sync_pager()
        self._sync_height()
        self._redraw()

    def insert_row(self, index: int, row: Any) -> None:
        """在指定位置插入一行，只重画当前页。

        参数:
            index: 插入位置；超出范围时夹到首尾。
            row: 按列顺序排列的单元格，或按列标题取值的字典。
        """
        index = max(0, min(index, len(self._all_rows)))
        self._all_rows.insert(index, self._row_cells(row))
        if self._selected is not None and index <= self._selected:
            self._selected += 1
        self._page = min(self._page, self.pages)
        self._sync_page()
        self._sync_pager()
        self._sync_height()
        self._redraw()

    def add_row(self, row: Any) -> None:
        """在末尾追加一行。

        参数:
            row: 按列顺序排列的单元格，或按列标题取值的字典。
        """
        self.insert_row(len(self._all_rows), row)

    def update_row(self, index: int, row: Any) -> None:
        """原地更新一行；只在该行位于当前页时重画。

        参数:
            index: 行下标，从 0 开始。
            row: 新的单元格，格式同 :meth:`add_row`。

        异常:
            IndexError: 下标越界。
        """
        self._all_rows[index] = self._row_cells(row)
        start = (self._page - 1) * self._page_size if self._page_size > 0 else 0
        if start <= index < start + len(self._rows):
            self._redraw()

    def remove_row(self, index: int) -> None:
        """删除指定下标的行。

        参数:
            index: 行下标，从 0 开始。

        异常:
            IndexError: 下标越界。
        """
        self._all_rows.pop(index)
        if self._selected is not None:
            if index == self._selected:
                self._selected = None
            elif index < self._selected:
                self._selected -= 1
        self._page = min(self._page, self.pages)
        self._sync_page()
        self._sync_pager()
        self._sync_height()
        self._redraw()

    def _sync_page(self) -> None:
        """按当前页从全量数据里切出要画的那一段。"""
        if self._page_size <= 0:
            self._rows = list(self._all_rows)
            return
        start = (self._page - 1) * self._page_size
        self._rows = list(self._all_rows[start : start + self._page_size])

    def _sync_pager(self) -> None:
        """建/更新底部分页条；不分页时销毁它。"""
        if self._page_size <= 0:
            return
        total = len(self._all_rows)
        if self._pager is None:
            self._pager = Pagination(
                self,
                total=total,
                page_size=self._page_size,
                current=self._page,
                command=self._on_pager,
                show_total=True,
            )
            self._pager.grid(
                row=2,
                column=0,
                columnspan=2,
                sticky="ne",
                padx=self._px(10),
                pady=(self._px(6), self._px(8)),
            )
        else:
            self._pager.set_total(total)
            self._pager.set_page_size(self._page_size)
            self._pager.set_page(self._page)

    def _on_pager(self, page: int) -> None:
        """分页条点击回调：只切当前页，不重复改分页条自身状态。"""
        if self._page_size <= 0:
            return
        self._page = max(1, min(int(page), self.pages))
        self._sync_page()
        self._sync_height()
        self._redraw()

    # ---- 布局与滚动 ----
    def _px(self, value: float) -> int:
        """逻辑像素转物理像素（canvas 不参与 CTk 的缩放）。"""
        return max(1, int(round(self._apply_widget_scaling(value))))

    def _font(self, spec: Any = T.FONT_TABLE) -> tuple[str, int, str]:
        """表格文字字体：canvas 不走 CTk 的字体缩放，这里按 widget scaling 换算。"""
        return get_font(spec).create_scaled_tuple(self._apply_widget_scaling(1.0))

    def _sync_height(self) -> None:
        """按行数调整内容区高度，并同步滚动条显隐。"""
        if self._page_size > 0:
            # 分页时高度固定为一页，翻到最后一页也不缩，表格不会跳
            visible = self._page_size
        else:
            rows = len(self._rows)
            # 没数据时留两行高，空态提示才不会挤在边框上
            visible = min(rows, self._max_visible_rows) if rows else 2
        self._canvas.configure(height=self._px(visible * self._row_height))
        self._sync_scrollbar()

    def _sync_scrollbar(self) -> None:
        """行数超过可见上限才显示滚动条；分页时一页放得下，常隐。"""
        if self._page_size > 0:
            self._scrollbar.grid_remove()
        elif len(self._rows) <= self._max_visible_rows:
            self._scrollbar.grid_remove()
        else:
            self._scrollbar.grid()

    def _visible_range(self, row_h: int) -> tuple[int, int]:
        """当前视口要画的行区间（世界坐标）；分页时返回当前页全部。"""
        count = len(self._rows)
        if count == 0 or row_h <= 0:
            return 0, 0
        if self._page_size > 0:
            return 0, count
        try:
            top = float(self._canvas.yview()[0]) * count * row_h
        except tk.TclError:
            return 0, min(count, self._max_visible_rows)
        # 画布被父容器撑高时要按实际视口算行数，否则底部会留空白带
        try:
            viewport = max(1, self._canvas.winfo_height() // row_h)
        except tk.TclError:
            viewport = self._max_visible_rows
        visible = min(count, max(self._max_visible_rows, viewport))
        start = max(0, int(top // row_h) - 2)
        end = min(count, start + visible + 4)
        return start, end

    def _ensure_row_visible(self, index: int) -> None:
        """不分页时把行滚进视口（虚拟化后视口外的行不绘制）。"""
        row_h = self._px(self._row_height)
        canvas_h = self._canvas.winfo_height()
        count = len(self._rows)
        if count == 0 or row_h <= 0 or canvas_h <= 1:
            return
        total_h = count * row_h
        top = index * row_h
        bottom = top + row_h
        view_top = self._canvas.canvasy(0)
        if top < view_top:
            self._canvas.yview_moveto(top / total_h)
        elif bottom > view_top + canvas_h:
            self._canvas.yview_moveto((bottom - canvas_h) / total_h)

    def _on_scroll(self, first: str, last: str) -> None:
        """canvas 滚动时同步滚动条滑块位置。

        CTkScrollbar.set() 内部会 ``update_idletasks()``；攒到 idle 里，
        一帧最多更新一次，避免拖动窗口时反复嵌套整窗布局。
        """
        self._scroll_pending = (first, last)
        if self._scroll_job is None:
            self._scroll_job = self.after_idle(self._flush_scroll)

    def _flush_scroll(self) -> None:
        self._scroll_job = None
        if not self.winfo_exists() or self._scroll_pending is None:
            return
        first, last = self._scroll_pending
        self._scroll_pending = None
        # 只画视口附近十几行，滚动一格不会重建整张表
        try:
            window = self._visible_range(self._px(self._row_height))
        except tk.TclError:
            return
        if window != self._drawn_range:
            self._redraw()
        if self.winfo_exists():
            self._scrollbar.set(first, last)

    def _on_wheel(self, event: tk.Event) -> str:
        """Windows / macOS：delta 为正表示向上滚。"""
        if not event.delta:
            return "break"
        return self._wheel_step(-1 if event.delta > 0 else 1)

    def _on_wheel_linux(self, event: tk.Event) -> str:
        """Linux：Button-4 向上，Button-5 向下。"""
        return self._wheel_step(-1 if event.num == 4 else 1)

    def _wheel_step(self, units: int) -> str:
        """先滚表格；表格没有滚动空间时把滚轮转给外层 Scrollable。"""
        return wheel_step(
            self._canvas,
            units,
            self_units=2,
            master=self,
        )

    def _find_scrollable(self) -> Optional[ctk.CTkScrollableFrame]:
        """向上找最近的 CTkScrollableFrame（Scrollable 是它的子类）。"""
        return find_scrollable(self)

    # ---- 表头交互 ----
    def _header_edge_at(self, x: float) -> Optional[int]:
        """表头 x 靠近某列右边界时，返回左边那列的下标。"""
        if not self._widths:
            return None
        pad = self._px(_CELL_PAD)
        edge = 0.0
        for index, width in enumerate(self._widths):
            edge += width + pad * 2
            if abs(x - edge) <= self._px(6):
                return index
        return None

    def _column_at(self, x: float) -> Optional[int]:
        """表头 x 落在哪一列里。"""
        if not self._widths:
            return None
        pad = self._px(_CELL_PAD)
        left = 0.0
        for index, width in enumerate(self._widths):
            right = left + width + pad * 2
            if left <= x < right:
                return index
            left = right
        return len(self._widths) - 1 if x >= left else None

    def _on_header_press(self, event: tk.Event) -> Optional[str]:
        """按在边界上改列宽；按在列中间则准备拖动换位置。"""
        index = self._header_edge_at(event.x)
        if index is None:
            column = self._column_at(event.x)
            if column is None:
                return None
            self._move_index = column
            self._move_changed = False
            self._move_lock = None
            self._header_canvas.configure(cursor="fleur")
            return "break"
        self._drag_index = index
        self._drag_start = event.x
        # 每帧都从按下时的宽度重算，避免误差累积；右侧各列从同一份快照扣减
        self._drag_base = list(self._widths)
        self._drag_cols = list(self._columns)
        self._hover_edge = index
        self._hover_index = self._column_at(event.x)
        self._draw_header()
        self._header_canvas.configure(cursor="sb_h_double_arrow")
        return "break"

    def _on_header_drag(self, event: tk.Event) -> Optional[str]:
        """拖动列边界改宽度（从最右列开始挤压）；按列中间拖动则换顺序。"""
        if self._move_index is not None:
            target = self._column_at(event.x)
            # 指针进入另一列就交换；记下目标列区间，指针还在里面就不换回，避免闪动
            if target is not None and target != self._move_index:
                locked = (
                    self._move_lock is not None
                    and self._move_lock[0] <= event.x < self._move_lock[1]
                )
                if not locked:
                    self._move_lock = self._column_bounds(target)
                    self._move_column(self._move_index, target)
                    self._move_index = target
                    self._move_changed = True
            return "break"
        if self._drag_index is None or not self._drag_base:
            return None
        index = self._drag_index
        base = self._drag_base
        delta = event.x - self._drag_start
        scale = self._apply_widget_scaling(1.0)
        pad = self._px(_CELL_PAD)
        column_count = len(base)
        min_col = self._px(_MIN_COL_WIDTH)

        # 先把右侧各列恢复成按下时的样子；没有可挤压空间的列不参与。
        for column in range(index + 1, column_count):
            self._columns[column] = self._drag_cols[column]
        # 左侧各列也恢复，向左拖过头时要从同一份快照重新算
        for column in range(index):
            self._columns[column] = self._drag_cols[column]

        full = self._header_canvas.winfo_width()
        available = max(1.0, full - pad * 2 * column_count)
        free = max(0.0, available - sum(base))
        capacity = free + sum(
            max(0.0, base[column] - min_col)
            for column in range(index + 1, column_count)
        )

        desired = base[index] + delta
        width = max(self._px(40), desired)
        if index < column_count - 1:
            width = min(width, base[index] + capacity)
        diff = width - base[index]

        if diff > 0:
            # 先吃表头留白，再从紧邻右列往后挤，每列不小于最小宽度
            need = max(0.0, diff - free)
            for column in range(index + 1, column_count):
                if need <= 0:
                    break
                if self._drag_cols[column][1] is None:
                    # 自动列不写死宽度：少掉的空间由 _resolve_widths 吸收。
                    need -= min(need, max(0.0, base[column] - min_col))
                    continue
                take = min(need, max(0.0, base[column] - min_col))
                title, old, anchor = self._drag_cols[column]
                self._columns[column] = (
                    title,
                    max(1.0, old - take / scale),
                    anchor,
                )
                need -= take
        elif diff < 0 and index < column_count - 1:
            # 向左拖：空间先还给紧邻右列；本列压到最小后继续压左侧各列。
            # 不看表头留白，列没占满也要挤压前面的列，而不是把空白拖大。
            squeezed = 0.0
            if desired < self._px(40):
                need = self._px(40) - desired
                for column in range(index - 1, -1, -1):
                    if need <= 0:
                        break
                    room = max(0.0, base[column] - min_col)
                    take = min(need, room)
                    title, old, anchor = self._drag_cols[column]
                    # 自动列没有固定宽度，以按下时的实际像素宽作为基准
                    reference = base[column] / scale if old is None else old
                    self._columns[column] = (
                        title,
                        max(1.0, reference - take / scale),
                        anchor,
                    )
                    squeezed += take
                    need -= take
            column = index + 1
            title, old, anchor = self._drag_cols[column]
            reference = base[column] / scale if old is None else old
            self._columns[column] = (
                title,
                reference + (squeezed - diff) / scale,
                anchor,
            )

        title, old, anchor = self._drag_cols[index]
        if old is None:
            # 自动列被拖动后转成固定宽度，之后不再随容器伸缩
            value = width / scale
        else:
            value = old + diff / scale
        self._columns[index] = (title, max(1.0, value), anchor)
        self._redraw()
        return "break"

    def _on_header_release(self, _event: tk.Event) -> None:
        """松手结束拖动；列顺序真的变过才通知调用方。"""
        moved = self._move_changed
        self._move_index = None
        self._move_changed = False
        self._move_lock = None
        self._drag_index = None
        self._drag_base = []
        self._drag_cols = []
        self._header_canvas.configure(cursor="")
        self._redraw()
        if moved and self._on_columns_change is not None:
            self._on_columns_change([column[0] for column in self._columns])

    def _column_bounds(self, index: int) -> tuple[float, float]:
        """某列在表头画布上的左右边界。"""
        pad = self._px(_CELL_PAD)
        left = 0.0
        for position, width in enumerate(self._widths):
            right = left + width + pad * 2
            if position == index:
                return left, right
            left = right
        return left, left

    def _move_column(self, source: int, target: int) -> None:
        """把第 ``source`` 列移到 ``target`` 位置：列定义、单元格类型、每行数据一起搬。"""
        if source == target:
            return
        self._columns.insert(target, self._columns.pop(source))
        # 类型跟着列走，否则交换后勾选 / 图标 / 操作会错位到别的列上
        self._kinds.insert(target, self._kinds.pop(source))
        for row in self._all_rows:
            if source < len(row):
                row.insert(target, row.pop(source))
        self._sync_page()
        self._redraw()

    def _on_header_motion(self, event: tk.Event) -> None:
        """悬停时高亮所在列；靠近边界是左右箭头，列中间是拖动图标。"""
        if self._drag_index is not None or self._move_index is not None:
            return
        edge = self._header_edge_at(event.x)
        column = self._column_at(event.x)
        if edge != self._hover_edge or column != self._hover_index:
            self._hover_edge = edge
            self._hover_index = column
            self._draw_header()
        if edge is not None:
            cursor = "sb_h_double_arrow"
        elif column is not None:
            cursor = "fleur"
        else:
            cursor = ""
        self._header_canvas.configure(cursor=cursor)

    def _on_header_leave(self, _event: tk.Event) -> None:
        """指针离开表头时清掉高亮。"""
        if self._drag_index is not None or self._move_index is not None:
            return
        if self._hover_index is None and self._hover_edge is None:
            return
        self._hover_index = None
        self._hover_edge = None
        self._draw_header()
        self._header_canvas.configure(cursor="")

    def _draw_header(self) -> None:
        """重画表头：悬停列淡底色、列分隔线、拖动边界高亮。"""
        canvas = self._header_canvas
        canvas.delete("all")
        # 表头横跨整行（含滚动条那列），但列宽按内容区宽度算，才能和下面的行对齐
        full = self._canvas.winfo_width()
        if full <= 1:
            full = canvas.winfo_width()
        if full <= 1:
            return
        self._widths = self._resolve_widths(full)
        pad = self._px(_CELL_PAD)
        header_h = self._px(self._header_height)
        font = self._font(T.FONT_TABLE_HEAD)
        measure = tkfont.Font(font=font)

        if self._hover_index is not None and self._hover_index < len(self._widths):
            left = 0.0
            for i in range(self._hover_index):
                left += self._widths[i] + pad * 2
            right = left + self._widths[self._hover_index] + pad * 2
            canvas.create_rectangle(
                left,
                0,
                right,
                header_h,
                fill=color_of(T.COLOR_HOVER_FAINT),
                outline="",
            )

        x = 0.0
        for index, (title, _width, anchor) in enumerate(self._columns):
            width = self._widths[index]
            if anchor == "w":
                tx, text_anchor = x + pad, "w"
            elif anchor == "e":
                tx, text_anchor = x + width - pad, "e"
            else:
                tx, text_anchor = x + width / 2, "center"
            canvas.create_text(
                tx,
                header_h / 2,
                text=_fit_text(title, max(0, width), measure, self._text_widths),
                anchor=text_anchor,
                font=font,
                fill=color_of(T.COLOR_MUTED),
            )
            right = x + width + pad * 2
            # 每列都画右边界，最后一列也要有，否则不知道拖哪里改宽
            canvas.create_line(
                min(right, full) - 0.5, 0, min(right, full) - 0.5, header_h,
                fill=color_of(T.COLOR_BORDER),
            )
            if self._hover_edge == index:
                canvas.create_line(
                    min(right, full) - 1, 0, min(right, full) - 1, header_h,
                    fill=color_of(T.COLOR_ACTIVE),
                    width=2,
                )
            x = right

        canvas.create_line(
            0, header_h - 1, full, header_h - 1,
            fill=color_of(T.COLOR_BORDER),
        )

    def _resolve_widths(self, total: float) -> list[float]:
        """按当前可用宽度算出每列的实际宽度。

        剩余空间留白，不塞给最后一列，否则拖一列会看起来动两列。
        """
        column_count = len(self._columns)
        pad = self._px(_CELL_PAD)
        fixed = [column[1] for column in self._columns]
        available = max(1.0, total - pad * 2 * column_count)
        flexible = [index for index, width in enumerate(fixed) if width is None]
        widths: list[float] = []
        if flexible:
            fixed_sum = sum(self._px(width) for width in fixed if width is not None)
            rest = max(self._px(60), available - fixed_sum)
            share = rest / len(flexible)
            for width in fixed:
                widths.append(share if width is None else self._px(width))
        else:
            widths = [self._px(width) for width in fixed]
            total_fixed = sum(widths)
            if total_fixed > available:
                # 容器太窄：按比例压缩，保证不越过内容区（文字会截断）
                scale = available / total_fixed
                widths = [max(1, int(round(width * scale))) for width in widths]
        return widths

    def _schedule_redraw(self, _event: Any = None) -> None:
        """把连续尺寸变化合并成一次重绘。

        拖动窗口时两个 canvas 各触发一次 ``<Configure>``，排到 idle 只画一遍。
        """
        if self._redraw_job is None:
            self._redraw_job = self.after_idle(self._flush_redraw)

    def _flush_redraw(self) -> None:
        self._redraw_job = None
        if self.winfo_exists():
            self._redraw()

    def destroy(self) -> None:
        for job in (self._redraw_job, self._scroll_job):
            if job is not None:
                try:
                    self.after_cancel(job)
                except tk.TclError:
                    pass
        self._redraw_job = None
        self._scroll_job = None
        super().destroy()

    def _redraw(self) -> None:
        """整体重画表头与内容区（列宽、单元格、斑马纹）。"""
        if self._redraw_job is not None:
            try:
                self.after_cancel(self._redraw_job)
            except tk.TclError:
                pass
            self._redraw_job = None
        self._draw_header()
        canvas = self._canvas
        canvas.delete("all")
        full = self._header_canvas.winfo_width()
        if full <= 1:
            self._drawn_range = None
            return
        font = self._font()
        measure = tkfont.Font(font=font)
        pad = self._px(_CELL_PAD)
        row_h = self._px(self._row_height)

        # ---- 数据区 ----
        if not self._rows:
            canvas.create_text(
                full / 2,
                row_h,
                text=self._empty_text,
                anchor="center",
                font=font,
                fill=color_of(T.COLOR_FAINT),
            )
            canvas.configure(
                scrollregion=(0, 0, full, row_h * (self._page_size or 2))
            )
            self._drawn_range = (0, 0)
            return

        stripe = color_of(T.COLOR_HOVER_FAINT)
        body_color = color_of(T.COLOR_CARD)
        offset = (self._page - 1) * self._page_size if self._page_size > 0 else 0
        # 存的是全量下标，换算成页内下标再比，翻页后高亮才不错位
        selected_local = self._selected - offset if self._selected is not None else None
        hover_local = self._hover_row - offset if self._hover_row is not None else None
        # 只画视口附近十几行：全量建 item 会拖慢首绘（1 万行约 2.1 秒）；
        # 滚动区域仍按全量高度设置，滚动条比例才对。
        start, end = self._visible_range(row_h)
        self._drawn_range = (start, end)
        for row_index in range(start, end):
            row = self._rows[row_index]
            top = row_index * row_h
            if self._striped and row_index % 2 == 1:
                canvas.create_rectangle(
                    0, top, full, top + row_h, fill=stripe, outline=""
                )
            if (
                hover_local is not None
                and row_index == hover_local
                and row_index != selected_local
            ):
                canvas.create_rectangle(
                    0, top, full, top + row_h,
                    fill=color_of(T.COLOR_SOFT_HOVER), outline="",
                )
            if row_index == selected_local:
                # 选中行铺淡底再加主色竖条，和只有淡底的悬停行一眼分清
                canvas.create_rectangle(
                    0, top, full, top + row_h,
                    fill=color_of(T.COLOR_ACTIVE_HOVER), outline="",
                )
                canvas.create_rectangle(
                    0, top, self._px(4), top + row_h,
                    fill=color_of(T.COLOR_ACCENT), outline="",
                )
            x = 0.0
            for column_index, column in enumerate(self._columns):
                cell = row[column_index] if column_index < len(row) else ""
                kind = self._kinds[column_index]
                anchor = column[2]
                width = self._widths[column_index]
                center_y = top + row_h / 2
                if kind != "text":
                    self._draw_special_cell(
                        canvas, kind, cell, x, top, width, row_h,
                        row_index + offset, column_index, font, measure,
                    )
                else:
                    text = _fit_text(cell, max(0, width), measure, self._text_widths)
                    if anchor == "w":
                        canvas.create_text(
                            x + pad, center_y, text=text, anchor="w",
                            font=font, fill=color_of(T.COLOR_TEXT_SOFT),
                        )
                    elif anchor == "e":
                        canvas.create_text(
                            x + width - pad, center_y, text=text, anchor="e",
                            font=font, fill=color_of(T.COLOR_TEXT_SOFT),
                        )
                    else:
                        canvas.create_text(
                            x + width / 2, center_y, text=text, anchor="center",
                            font=font, fill=color_of(T.COLOR_TEXT_SOFT),
                        )
                x += width + pad * 2
                # 数据区也画列分隔线，拖列宽时能直接看到边界移动
                canvas.create_line(
                    min(x, full) - 0.5, top, min(x, full) - 0.5, top + row_h,
                    fill=color_of(T.COLOR_BORDER),
                )
            canvas.create_line(
                0, top + row_h - 1, full, top + row_h - 1,
                fill=color_of(T.COLOR_BORDER),
            )

        height = len(self._rows) * row_h
        if self._page_size > 0:
            height = self._page_size * row_h
        # 左侧那条贯穿线在 Table 最上层用 Frame 画，这里不再重复画
        canvas.configure(scrollregion=(0, 0, full, height))
        canvas.configure(bg=body_color)

    def _draw_special_cell(
        self,
        canvas: tk.Canvas,
        kind: str,
        cell: Any,
        left: float,
        top: float,
        width: float,
        row_h: float,
        row_index: int,
        column_index: int,
        font: tuple,
        measure: tkfont.Font,
    ) -> None:
        """画勾选 / 图标 / 操作三类单元格，统一在列内居中。

        参数:
            canvas: 内容区画布。
            kind: ``check`` / ``icon`` / ``action``。
            cell: 单元格值（勾选是 bool，图标是图标名，操作是按钮文字）。
            left: 单元格左边界。
            top: 行顶边。
            width: 列宽（不含左右内边距）。
            row_h: 行高。
            row_index: 全量数据行下标，用来判断操作按钮是否悬停。
            column_index: 列下标。
            font: 表格文字字体。
            measure: 与 ``font`` 对应的测量对象。
        """
        center_x = left + width / 2
        center_y = top + row_h / 2
        if kind == "check":
            size = self._px(16)
            if _HAS_PIL:
                photo = _check_photo(
                    size,
                    bool(cell),
                    color_of(T.COLOR_ACCENT),
                    color_of(T.COLOR_ACCENT_TEXT),
                    color_of(T.COLOR_BORDER_STRONG),
                )
                canvas.create_image(center_x, center_y, image=photo)
            else:
                canvas.create_text(
                    center_x, center_y, text="✓" if cell else "",
                    anchor="center", font=font, fill=color_of(T.COLOR_ACCENT),
                )
            return
        if kind == "icon":
            if not cell:
                return
            size = self._px(16)
            photo = (
                _icon_photo(str(cell), size, color_of(T.COLOR_MUTED))
                if _HAS_PIL
                else None
            )
            if photo is not None:
                canvas.create_image(center_x, center_y, image=photo)
            return
        # 操作按钮：胶囊底 + 主色文字，悬停时换更亮的底色
        text = str(cell or "")
        if not text:
            return
        pad_x = self._px(10)
        box_h = min(self._px(22), max(1, int(row_h) - self._px(4)))
        text_width = measure.measure(text)
        box_w = min(
            max(1, int(width) - self._px(4)),
            int(text_width + pad_x * 2),
        )
        shown = _fit_text(text, max(0, box_w - pad_x * 2), measure, self._text_widths)
        hovered = self._hover_cell == (row_index, column_index)
        if _HAS_PIL:
            photo = _pill_photo(
                max(1, box_w),
                max(1, box_h),
                color_of(T.COLOR_ACTIVE_HOVER if hovered else T.COLOR_SOFT_HOVER),
            )
            canvas.create_image(center_x, center_y, image=photo)
        canvas.create_text(
            center_x, center_y, text=shown, anchor="center", font=font,
            fill=color_of(T.COLOR_ACCENT_TEXT if hovered else T.COLOR_ACCENT),
        )
