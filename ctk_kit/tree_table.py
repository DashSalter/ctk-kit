"""树形表格：最左边一列是带缩进的树，右边拼任意多列数据。

整个可见区画在一块画布上（表头 + 行 + 缩进引导线 + 展开箭头），滚轮 /
滚动条只挪画布的视口；只绘制看得见的行，行数再多也不卡。

用法::

    tree = TreeTable(
        master,
        columns=[("名称", 260), ("大小", 90), ("类型", 100)],
        rows=[
            TreeRow("src", ["—", "文件夹"], children=[
                TreeRow("main.py", ["2.1 KB", "Python 文件"]),
            ]),
            TreeRow("README.md", ["1.2 KB", "文档"]),
        ],
    )
    tree.pack(fill="both", expand=True)

    tree.get()            # 选中行（TreeRow 或 None）
    tree.expand_all()     # 全部展开
    tree.collapse_all()   # 全部收起
"""

from __future__ import annotations

import tkinter as tk
from dataclasses import dataclass, field
from typing import Optional

import customtkinter as ctk

from . import tokens as T
from .sugar import Enablable, Valuable

__all__ = ["TreeRow", "TreeTable"]

#: 每深入一层向右缩进多少像素。
_INDENT = 16
#: 展开箭头占的宽度；叶子节点也留出这段，名称列才对得齐。
_ARROW = 14
#: 行的左右内边距。
_PAD = 6


@dataclass
class TreeRow:
    """一行树节点。

    参数:
        label: 名称列的文字。
        values: 其余列的文字，按 ``columns[1:]`` 的顺序；缺的补空。
        children: 子节点；非空时这一行带展开箭头。
        open: 展开状态，默认收起。
    """

    label: str
    values: list[str] = field(default_factory=list)
    children: list["TreeRow"] = field(default_factory=list)
    open: bool = False

    @property
    def branch(self) -> bool:
        """这一行有没有子节点。"""
        return bool(self.children)


class TreeTable(Enablable, Valuable, ctk.CTkFrame):
    """树形表格。

    参数:
        master: 父容器。
        columns: ``[(列名, 宽度)]``，第一个是树列（带缩进和箭头）。
        rows: 顶层节点列表，元素是 :class:`TreeRow`。
        row_height: 行高（逻辑像素），默认 28。
        header_height: 表头高（逻辑像素），默认 30；``show_header=False`` 时不画。
        show_header: 是否显示表头，默认 True。
        striped: 隔行淡色底，默认 False。
        font: 单元格字体。
        header_font: 表头字体。
        height: 控件高度，默认 260。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        columns: list[tuple[str, int]],
        rows: Optional[list[TreeRow]] = None,
        row_height: int = 28,
        header_height: int = 30,
        show_header: bool = True,
        striped: bool = False,
        font=T.FONT_BODY,
        header_font=T.FONT_SMALL,
        height: int = 260,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            fg_color=T.COLOR_CARD,
            border_width=1,
            border_color=T.COLOR_BORDER,
            corner_radius=T.RADIUS_SMALL,
            height=height,
            **kwargs,
        )
        self._columns = list(columns)
        self._row_h = row_height
        self._head_h = header_height if show_header else 0
        self._striped = striped
        self._indent = _INDENT
        self._enabled = True
        self._font = font
        self._header_font = header_font
        self._rows: list[TreeRow] = []
        self._flat: list[tuple[TreeRow, int, bool]] = []
        self._selected: Optional[TreeRow] = None
        self._hover: Optional[int] = None

        self._canvas = tk.Canvas(
            self,
            bg=self._bg(),
            highlightthickness=0,
            bd=0,
            yscrollincrement=1,
        )
        self._scrollbar = ctk.CTkScrollbar(
            self,
            command=self._canvas.yview,
            width=10,
            fg_color="transparent",
            button_color=T.COLOR_SOFT,
            button_hover_color=T.COLOR_SOFT_HOVER,
        )
        self._canvas.configure(yscrollcommand=self._scrollbar.set)
        self._canvas.pack(side="left", fill="both", expand=True, padx=(1, 0), pady=1)
        self._scrollbar.pack(side="right", fill="y", padx=(0, 2), pady=2)
        self._canvas.bind("<Button-1>", self._on_click)
        self._canvas.bind("<Motion>", self._on_motion)
        self._canvas.bind("<Leave>", self._on_leave)
        self._canvas.bind("<Configure>", lambda _event: self._redraw())
        self._canvas.bind("<MouseWheel>", self._on_wheel)
        self.set_rows(rows or [])

    # ------------------------------------------------------------- 取值
    def set_rows(self, rows: list[TreeRow]) -> None:
        """整棵替换数据，选中清掉。"""
        self._rows = list(rows)
        self._selected = None
        self._flat = self._flatten()
        self._reset_scroll()

    def get(self) -> Optional[TreeRow]:
        """当前选中的行，没有就返回 ``None``。"""
        return self._selected

    def expand_all(self) -> None:
        """展开所有节点。"""
        for row in self._walk_all(self._rows):
            row.open = True
        self._flat = self._flatten()
        self._reset_scroll()

    def collapse_all(self) -> None:
        """收起所有节点。"""
        for row in self._walk_all(self._rows):
            row.open = False
        self._flat = self._flatten()
        self._reset_scroll()

    # ------------------------------------------------------------- 绘制
    def _bg(self) -> str:
        color = self.cget("fg_color")
        if isinstance(color, (list, tuple)):
            color = color[1]
        return str(color)

    def _scale(self) -> float:
        return self._get_widget_scaling()

    def _flatten(self) -> list[tuple[TreeRow, int, bool]]:
        flat: list[tuple[TreeRow, int, bool]] = []

        def walk(rows: list[TreeRow], depth: int) -> None:
            for row in rows:
                flat.append((row, depth, row.branch))
                if row.branch and row.open:
                    walk(row.children, depth + 1)

        walk(self._rows, 0)
        return flat

    @staticmethod
    def _walk_all(rows: list[TreeRow]) -> list[TreeRow]:
        found: list[TreeRow] = []
        stack = list(rows)
        while stack:
            row = stack.pop()
            found.append(row)
            stack.extend(row.children)
        return found

    def _content_height(self) -> int:
        return int((self._head_h + len(self._flat) * self._row_h) * self._scale())

    def _reset_scroll(self) -> None:
        self._canvas.yview_moveto(0)
        self._redraw()

    def _redraw(self) -> None:
        canvas = self._canvas
        width = canvas.winfo_width()
        if width <= 1:
            return
        scale = self._scale()
        canvas.delete("all")
        canvas.configure(scrollregion=(0, 0, width, self._content_height()))

        if self._head_h:
            self._draw_header(width, scale)

        top = float(canvas.yview()[0]) * self._content_height()
        row_px = self._row_h * scale
        if row_px <= 0:
            return
        visible = max(1, int(canvas.winfo_height() / row_px) + 2)
        first = max(0, int(top // row_px) - 1)
        last = min(len(self._flat), first + visible)
        for index in range(first, last):
            row, depth, branch = self._flat[index]
            self._draw_row(index, row, depth, branch, self._head_h * scale + index * row_px - top, scale, width)

        if not self._flat:
            canvas.create_text(
                width / 2,
                (self._head_h * scale) / 2 + (canvas.winfo_height() - self._head_h * scale) / 2,
                text="没有数据",
                fill=T.COLOR_FAINT,
                font=self._font,
            )

    def _draw_header(self, width: int, scale: float) -> None:
        canvas = self._canvas
        head_px = self._head_h * scale
        canvas.create_rectangle(0, 0, width, head_px, fill=T.COLOR_SOFT, outline="")
        canvas.create_line(0, head_px - 1, width, head_px - 1, fill=T.COLOR_BORDER)
        x = 0.0
        for name, col_width in self._columns:
            canvas.create_text(
                x + _PAD * scale,
                head_px / 2,
                text=name,
                fill=T.COLOR_MUTED,
                font=self._header_font,
                anchor="w",
            )
            x += col_width * scale

    def _draw_row(
        self,
        index: int,
        row: TreeRow,
        depth: int,
        branch: bool,
        top: float,
        scale: float,
        width: int,
    ) -> None:
        canvas = self._canvas
        row_px = self._row_h * scale
        bottom = top + row_px

        if self._selected is row:
            fill = T.COLOR_ACTIVE
        elif self._striped and index % 2:
            fill = T.COLOR_SOFT
        elif self._hover == index:
            fill = T.COLOR_HOVER_FAINT
        else:
            fill = None
        if fill is not None:
            canvas.create_rectangle(1, top, width - 1, bottom, fill=fill, outline="")

        # 每一层画一条竖线，连成缩进引导线
        for level in range(depth):
            guide_x = (_PAD + level * self._indent + _ARROW / 2) * scale
            canvas.create_line(guide_x, top, guide_x, bottom, fill=T.COLOR_BORDER)

        arrow_x = (_PAD + depth * self._indent + _ARROW / 2) * scale
        if branch:
            canvas.create_text(
                arrow_x,
                top + row_px / 2,
                text="▾" if row.open else "▸",
                fill=T.COLOR_MUTED,
                font=(self._font[0] if isinstance(self._font, tuple) else T.FONT_NAME, 11),
                anchor="center",
            )

        text_x = (_PAD + depth * self._indent + _ARROW + 4) * scale
        canvas.create_text(
            text_x,
            top + row_px / 2,
            text=row.label,
            fill=T.COLOR_TEXT if self._enabled else T.COLOR_FAINT,
            font=self._font,
            anchor="w",
        )

        x = self._columns[0][1] * scale
        for column_index in range(1, len(self._columns)):
            value = row.values[column_index - 1] if column_index - 1 < len(row.values) else ""
            canvas.create_text(
                x + _PAD * scale,
                top + row_px / 2,
                text=value,
                fill=T.COLOR_MUTED,
                font=self._font,
                anchor="w",
            )
            x += self._columns[column_index][1] * scale

    # ------------------------------------------------------------- 交互
    def _row_at(self, y: int, x: int = 0) -> Optional[int]:
        top = float(self._canvas.yview()[0]) * self._content_height()
        row_px = self._row_h * self._scale()
        if row_px <= 0:
            return None
        offset = self._head_h * self._scale()
        if y < offset:
            return None
        index = int((y - offset + top) // row_px)
        if 0 <= index < len(self._flat):
            return index
        return None

    def _arrow_hit(self, index: int, x: int) -> bool:
        row, depth, branch = self._flat[index]
        if not branch:
            return False
        scale = self._scale()
        arrow_right = (_PAD + depth * self._indent + _ARROW) * scale
        return x <= arrow_right

    def _on_click(self, event: tk.Event) -> None:
        if not self._enabled:
            return
        index = self._row_at(event.y, event.x)
        if index is None:
            return
        row, depth, branch = self._flat[index]
        if self._arrow_hit(index, event.x):
            row.open = not row.open
            self._flat = self._flatten()
            self._canvas.configure(
                scrollregion=(0, 0, self._canvas.winfo_width(), self._content_height())
            )
            self._redraw()
            return
        self._selected = row
        self._redraw()

    def _on_motion(self, event: tk.Event) -> None:
        index = self._row_at(event.y, event.x)
        if index != self._hover:
            self._hover = index
            self._redraw()

    def _on_leave(self, _event: tk.Event) -> None:
        if self._hover is not None:
            self._hover = None
            self._redraw()

    def _on_wheel(self, event: tk.Event) -> str:
        delta = -1 if event.delta > 0 else 1
        self._hover = None
        self._canvas.yview_scroll(delta * 2, "units")
        self._redraw()
        return "break"

    def _apply_enabled(self, enabled: bool) -> None:
        """禁用时去掉点击响应并重画文字颜色。"""
        self._redraw()
