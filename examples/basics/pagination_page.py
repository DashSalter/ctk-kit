"""分页页：分页条、分页表格，以及翻页切换内容。

页面统一拆成「UI 类 + 事件类」，事件类在构造时自动 bind_events()。
"""

from __future__ import annotations

import time
import tkinter as tk

from ctk_kit import (
    Card,
    CTkLabel,
    Frame,
    HintLabel,
    PageBase,
    PageHeader,
    Pagination,
    Scrollable,
    SecondaryButton,
    SoftButton,
    Table,
)
from code_block import code_button

#: 分页表格的列定义：(标题, 宽度, 对齐)；宽度为 None 时吃掉剩余空间。
COLUMNS = [
    ("名称", 240, "w"),
    ("状态", 96, "center"),
    ("更新时间", 170, "w"),
    ("大小", None, "center"),
]

#: 分页表格演示用的 23 行数据。
PAGED_ROWS = [
    [f"文件 {index:02d}.dat", "正常", "10-30 21:04", f"{index * 3} KB"]
    for index in range(1, 24)
]

#: 「10 万行」按钮一次生成的行数。
BIG_ROWS = 100_000


def big_rows() -> list[list[str]]:
    """生成 10 万行示例数据；只在点按钮时调用，避免拖慢页面构建。"""
    return [
        [
            f"文件 {index:06d}.dat",
            "正常" if index % 13 else "过期",
            f"12-{index % 28 + 1:02d} {index % 24:02d}:{index % 60:02d}",
            f"{(index % 999) + 1} KB",
        ]
        for index in range(1, BIG_ROWS + 1)
    ]


#: 翻页切换内容演示的 24 条记录。
CONTENT_ITEMS = [
    f"记录 {index:02d}：翻到第 {(index - 1) // 6 + 1} 页时显示"
    for index in range(1, 25)
]
CONTENT_PAGE_SIZE = 6


class PaginationPageUI(PageBase):
    """分页页 UI：只建控件，事件留给 PaginationPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "分页")
        self.header.info.configure(text="分页条 / 分页表格 / 翻页切换内容")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "翻页、改每页条数，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_pager,
                self._build_paged_table,
                self._build_content,
            ],
        )

    def _build_pager(self, area: tk.Misc) -> None:
        """页码条 + 代码改页 / 清空数据的对照。"""
        box = Card(area, inside_title="分页条")
        box.pack(fill="x", pady=15)

        self.pager = Pagination(box, total=238, page_size=20, show_total=True)
        self.pager.pack(fill="x", padx=16, pady=(14, 8))

        self.page_hint = HintLabel(box, "当前第 1 / 12 页")
        self.page_hint.pack(fill="x", padx=16, pady=(0, 8))

        row = box.row(1, fill="x", padx=16, pady=(0, 8))
        self.page5 = SoftButton(row, "代码跳到第 5 页")
        self.clear_btn = SoftButton(row, "清空数据")
        self.restore_btn = SoftButton(row, "恢复 238 条")
        for button in (self.page5, self.clear_btn, self.restore_btn):
            button.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 14))
        self.size10 = SoftButton(row, "每页 10 条")
        self.size20 = SoftButton(row, "每页 20 条")
        self.size50 = SoftButton(row, "每页 50 条")
        for button in (self.size10, self.size20, self.size50):
            button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 238 条、每页 20 条，共 12 页；\n"
            "# 点页码只更新回显，不重新请求。\n"
            "\n"
            "pager = Pagination(box, total=238, page_size=20, command=on_page)\n"
            "pager.set_page(5)        # 代码改页，不触发 command\n"
            "pager.set_total(0)       # 清空后只剩 1 页",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_paged_table(self, area: tk.Misc) -> None:
        """分页表格：全量数据交给表格，只画当前页，底部出现分页条。"""
        box = Card(area, inside_title="分页表格")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.paged_clear = SecondaryButton(row, "清空")
        self.paged_restore = SecondaryButton(row, "恢复 23 行")
        self.paged_big = SecondaryButton(row, "10 万行")
        self.paged_clear.pack(side="left", padx=(8, 0))
        self.paged_restore.pack(side="left", padx=(8, 0))
        self.paged_big.pack(side="left", padx=(8, 0))

        self.paged_table = Table(
            box,
            COLUMNS,
            row_height=36,
            header_height=38,
            page_size=6,
            empty_text="暂无数据",
        )
        self.paged_table.pack(fill="x", padx=16, pady=(0, 14))
        self.paged_table.set_rows(PAGED_ROWS)

        code_button(
            box,
            "# page_size=6 时只画当前页，翻页不重建控件；底部条显示总条数，\n"
            "# 点页码或上一页/下一页切页，当前页会夹在有效范围内。\n"
            "# 点「10 万行」换成 10 万条后，分页条会自动变成 16667 页。\n"
            "\n"
            "Table(box, COLUMNS, page_size=6)   # 0 表示不分页\n"
            "table.set_page(3)                  # pages / page 只读\n"
            "table.set_page_size(0)             # 关闭分页",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_content(self, area: tk.Misc) -> None:
        """分页条驱动内容区翻页：只更新文字，不重建控件。"""
        box = Card(area, inside_title="翻页切换内容")
        box.pack(fill="x", pady=15)

        self.content_frame = Frame(box)
        self.content_frame.pack(fill="x", padx=16, pady=(14, 8))

        self.content_labels = []
        for _ in range(CONTENT_PAGE_SIZE):
            label = CTkLabel(self.content_frame, text="", anchor="w")
            label.pack(fill="x", pady=1)
            self.content_labels.append(label)

        self.content_hint = HintLabel(box, "")
        self.content_hint.pack(fill="x", padx=16, pady=(0, 8))

        self.content_pager = Pagination(
            box,
            total=len(CONTENT_ITEMS),
            page_size=CONTENT_PAGE_SIZE,
        )
        self.content_pager.pack(fill="x", padx=16, pady=(0, 14))
        self._render_content_page(1)

        code_button(
            box,
            "# 分页条只负责发出页码；内容区按页取数据即可，\n"
            "# 行数不变时更新文字，比整块重建更稳。\n"
            "\n"
            "pager = Pagination(box, total=24, page_size=6, command=on_page)\n"
            "\n"
            "def on_page(page):\n"
            "    rows = items[(page - 1) * 6: page * 6]\n"
            "    show(rows)",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _render_content_page(self, page: int) -> None:
        """把第 ``page`` 页的记录写进内容区。"""
        start = (page - 1) * CONTENT_PAGE_SIZE
        rows = CONTENT_ITEMS[start:start + CONTENT_PAGE_SIZE]
        for index, label in enumerate(self.content_labels):
            label.configure(text=rows[index] if index < len(rows) else "")
        self.content_hint.configure(
            text=f"第 {page} / {self.content_pager.pages} 页 · "
                 f"共 {len(CONTENT_ITEMS)} 条"
        )


class PaginationPage(PaginationPageUI):
    """事件类：等卡片建完再自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """挂分页条、分页表格和内容切换的交互。"""
        self.pager.configure(command=self._on_page)
        self.page5.configure(command=self._jump_five)
        self.clear_btn.configure(command=self._clear)
        self.restore_btn.configure(command=self._restore)
        self.size10.configure(command=lambda: self._set_size(10))
        self.size20.configure(command=lambda: self._set_size(20))
        self.size50.configure(command=lambda: self._set_size(50))

        self.paged_clear.configure(command=self._clear_paged)
        self.paged_restore.configure(command=self._restore_paged)
        self.paged_big.configure(command=self._fill_big_paged)

        self.content_pager.configure(command=self._on_content_page)

    def _on_page(self, page: int) -> None:
        """用户点页码：更新页数和回显。"""
        self._sync_page_hint()
        self.feedback.configure(text=f"翻到第 {page} 页，这里可以接着请求数据")

    def _jump_five(self) -> None:
        """代码改页，不触发 command。"""
        self.pager.set_page(5)
        self._sync_page_hint()
        self.feedback.configure(text="set_page(5)：已跳到第 5 页，没有触发 command")

    def _clear(self) -> None:
        """清空数据，只剩第 1 页。"""
        self.pager.set_total(0)
        self._sync_page_hint()
        self.feedback.configure(text="set_total(0)：只剩第 1 页")

    def _restore(self) -> None:
        """恢复 238 条。"""
        self.pager.set_total(238)
        self._sync_page_hint()
        self.feedback.configure(text="set_total(238)：12 页回来了")

    def _set_size(self, size: int) -> None:
        """改每页条数，页数跟着变。"""
        self.pager.set_page_size(size)
        self._sync_page_hint()
        self.feedback.configure(
            text=f"set_page_size({size})：238 条变成 {self.pager.pages} 页"
        )

    def _sync_page_hint(self) -> None:
        """把页码回显同步到分页条。"""
        self.page_hint.configure(
            text=f"当前第 {self.pager.page} / {self.pager.pages} 页"
        )

    def _on_content_page(self, page: int) -> None:
        """翻页切换内容区。"""
        self._render_content_page(page)
        self.feedback.configure(text=f"内容区翻到第 {page} 页，行控件没有重建")

    def _fill_big_paged(self) -> None:
        """分页表格换成 10 万行：只绘制当前页，分页条给出总页数。"""
        started = time.perf_counter()
        self.paged_table.set_rows(big_rows())
        elapsed = (time.perf_counter() - started) * 1000
        self.feedback.configure(
            text=f"分页表格已换成 {BIG_ROWS:,} 行，共 "
                 f"{self.paged_table.pages:,} 页，用时 {elapsed:.0f} ms"
        )

    def _clear_paged(self) -> None:
        """清空分页表格：分页条回到 0 条 / 1 页。"""
        self.paged_table.set_rows([])
        self.feedback.configure(text="分页表格已清空：共 0 条，分页条只剩第 1 页")

    def _restore_paged(self) -> None:
        """恢复分页表格的 23 行数据。"""
        self.paged_table.set_rows(PAGED_ROWS)
        self.feedback.configure(
            text=f"分页表格恢复到 {len(PAGED_ROWS)} 行，共 {self.paged_table.pages} 页"
        )
