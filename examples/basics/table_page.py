"""表格页：固定表头、隔行底色、超行滚动，以及空态与分页。

页面统一拆成「UI 类 + 事件类」，事件类在构造时自动 bind_events()。
"""

from __future__ import annotations

import time
import tkinter as tk

from ctk_kit import (
    Card,
    FieldLabel,
    Frame,
    HintLabel,
    PageBase,
    PageHeader,
    Scrollable,
    SecondaryButton,
    Switch,
    Table,
    TextArea,
    TreeView,
    tokens as T,
)
from code_block import code_button

#: 主表格列定义：(标题, 宽度, 对齐)；宽度为 None 时吃掉剩余空间。
COLUMNS = [
    ("名称", 240, "w"),
    ("状态", 96, "center"),
    ("更新时间", 170, "w"),
    ("大小", None, "center"),
]

ROWS = [
    ["配置文件 config.json", "正常", "10-30 21:04", "12 KB"],
    ["密钥备份 keys.bak", "已归档", "10-29 18:32", "248 KB"],
    ["日志 app.log", "正常", "10-30 23:58", "3.4 MB"],
    ["缓存 cache.db", "过期", "10-21 09:12", "860 KB"],
    ["导出 report.xlsx", "正常", "10-28 14:05", "1.1 MB"],
    ["图片 photo-001.png", "正常", "10-27 11:40", "2.2 MB"],
    ["图片 photo-002.png", "正常", "10-27 11:41", "2.0 MB"],
    ["草稿 note.md", "草稿", "10-26 20:16", "4 KB"],
    ["归档 old-2025.zip", "已归档", "09-30 08:00", "74 MB"],
    ["安装包 setup.exe", "正常", "10-25 16:22", "58 MB"],
    ["说明 README.txt", "正常", "10-24 10:03", "2 KB"],
    ["临时 tmp.tmp", "过期", "10-20 07:31", "0 KB"],
]

#: 富单元格演示：勾选 / 图标 / 操作按钮三类列。
RICH_COLUMNS = [
    ("", 56, "center"),
    ("名称", 220, "w"),
    ("类型", 72, "center"),
    ("操作", 96, "center"),
]

#: 列标题（或下标）→ 单元格类型；没写的列按文本处理。
RICH_KINDS = {0: "check", "类型": "icon", "操作": "action"}

RICH_ROWS = [
    [True, "配置文件 config.json", "document", "查看"],
    [False, "图片 photo-001.png", "image", "查看"],
    [True, "素材目录 assets", "folder", "打开"],
    [False, "归档 old-2025.zip", "file", "查看"],
    [True, "安装包 setup.exe", "download", "下载"],
]

#: 空态演示用的小表格：3 列，最多同时看 4 行。
EMPTY_COLUMNS = [
    ("步骤", 180, "w"),
    ("结果", 90, "center"),
    ("备注", None, "w"),
]

EMPTY_ROWS = [
    ["读取配置", "通过", "config.json"],
    ["校验签名", "通过", "本地密钥"],
    ["写入缓存", "跳过", "缓存已存在"],
]

#: 分页演示用的 23 行数据。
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


class TablePageUI(PageBase):
    """表格页 UI：只建控件，事件留给 TablePage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "表格")
        self.header.info.configure(text=f"{len(ROWS)} 行 × {len(COLUMNS)} 列")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "点按钮改数据，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_table,
                self._build_rich,
                self._build_empty,
                self._build_paged,
                self._build_tree,
            ],
        )

    def _build_table(self, area: tk.Misc) -> None:
        """固定表头 + 隔行底色 + 超行滚动。"""
        box = Card(area, inside_title="固定表头与滚动")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.add_button = SecondaryButton(row, "追加一行")
        self.clear_button = SecondaryButton(row, "清空")
        self.restore_button = SecondaryButton(row, "恢复")
        self.big_button = SecondaryButton(row, "10 万行")
        for button in (
            self.add_button, self.clear_button, self.restore_button, self.big_button
        ):
            button.pack(side="left", padx=(8, 0))

        self.striped_switch = Switch(row, text="斑马纹")
        self.striped_switch.pack(side="right", padx=(0, 4))

        self.table = Table(
            box,
            COLUMNS,
            row_height=36,
            header_height=38,
            max_visible_rows=8,
            # striped=True,
            empty_text="暂无数据",
        )
        self.table.pack(fill="x", padx=16, pady=(0, 14))
        self.table.set_rows(ROWS)

        code_button(
            box,
            '# 超过 8 行时内容区可滚动，表头不动；最后一列宽度给 None 会吃掉\n'
            '# 剩余空间，奇数行铺一层淡底色。\n'
            '# 点「10 万行」只是把数据换成 10 万条，控件不重建、只画视口内的行。\n'
            '\n'
            '# 固定表头 + 隔行底色 + 超行滚动\n'
            'Table(box, COLUMNS, row_height=36, max_visible_rows=8, striped=True)\n'
            'table.set_rows(ROWS)\n'
            'table.rows()   # 当前数据的浅拷贝\n'
            'table.set_striped(True)   # 运行时开关斑马纹，数据不变',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_rich(self, area: tk.Misc) -> None:
        """富单元格：勾选框、图标、操作按钮都由单元格类型驱动。"""
        box = Card(area, inside_title="勾选 / 图标 / 操作按钮")
        box.pack(fill="x", pady=15)

        self.rich_table = Table(
            box,
            RICH_COLUMNS,
            row_height=36,
            header_height=38,
            max_visible_rows=5,
            striped=True,
            cell_kinds=RICH_KINDS,
            on_cell_toggle=self._on_cell_toggle,
            on_cell_action=self._on_cell_action,
        )
        self.rich_table.pack(fill="x", padx=16, pady=(14, 14))
        self.rich_table.set_rows(RICH_ROWS)

        code_button(
            box,
            '# 列类型用 cell_kinds 声明：check 勾选、icon 图标、action 操作按钮。\n'
            '# 勾选列的值写 True / False，图标列写内置图标名，操作列写按钮文字。\n'
            '\n'
            'table = Table(\n'
            '    box, COLUMNS,\n'
            '    cell_kinds={0: "check", "类型": "icon", "操作": "action"},\n'
            '    on_cell_toggle=on_toggle,   # (行下标, 列标题, 新值)\n'
            '    on_cell_action=on_action,   # (行下标, 列标题, 动作文字)\n'
            ')\n'
            'table.set_rows([[True, "config.json", "document", "查看"]])\n'
            'table.set_cell(0, 0, False)   # 代码里改单个格子',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _on_cell_toggle(self, row: int, title: str, value: bool) -> None:
        """勾选回调：UI 类里空实现，由事件类回显。"""

    def _on_cell_action(self, row: int, title: str, action: str) -> None:
        """操作按钮回调：UI 类里空实现，由事件类回显。"""

    def _build_empty(self, area: tk.Misc) -> None:
        """空态：没有数据时只留两行高，居中显示 empty_text。"""
        # box = Card(area, inside_title="空态与少行")
        # box.pack(fill="x", pady=15)
        #
        # row = box.row(1, fill="x", padx=16, pady=(14, 8))
        # FieldLabel(row, "空表格", width=68).pack(side="left")
        #
        # row = box.row(2, fill="x", padx=16, pady=(0, 8))
        # self.fill_button = SecondaryButton(row, "填入 3 行")
        # self.empty_clear_button = SecondaryButton(row, "清空")
        # self.fill_button.pack(side="left", padx=(8, 0))
        # self.empty_clear_button.pack(side="left", padx=(8, 0))
        #
        # self.empty_table = Table(
        #     box,
        #     EMPTY_COLUMNS,
        #     max_visible_rows=4,
        #     empty_text="暂无数据",
        # )
        # self.empty_table.pack(fill="x", padx=16, pady=(0, 14))
        #
        # code_button(
        #     box,
        #     '# set_rows([]) 后内容区只留两行高、居中显示 empty_text；\n'
        #     '# max_visible_rows=4 时 3 行不出现滚动条。空态和少行共用同一张表：\n'
        #     '# 数据变了调 set_rows 即可，不用重建控件。\n'
        #     '\n'
        #     'table.set_rows([])      # 留两行高，居中显示 empty_text\n'
        #     'table.set_rows(ROWS)    # 少行时高度缩到实际行数',
        # ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_paged(self, area: tk.Misc) -> None:
        """分页：全量数据交给表格，只画当前页，底部出现分页条。"""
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
            # striped=True,
            empty_text="暂无数据",
        )
        self.paged_table.pack(fill="x", padx=16, pady=(0, 14))
        self.paged_table.set_rows(PAGED_ROWS)

        code_button(
            box,
            '# page_size=6 时只画当前页，翻页不重建控件；底部条显示总条数，\n'
            '# 点页码或上一页/下一页切页，当前页会夹在有效范围内。\n'
            '# 点「10 万行」换成 10 万条后，分页条会自动变成 16667 页。\n'
            '\n'
            'Table(box, COLUMNS, page_size=6)   # 0 表示不分页\n'
            'table.set_page(3)                  # pages / page 只读\n'
            'table.set_page_size(0)             # 关闭分页',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_tree(self, area: tk.Misc) -> None:
        """树形表格：层级数据，点三角展开 / 收起。"""
        box = Card(area, inside_title="树形表格")
        box.pack(fill="x", pady=15)

        self.tree = TreeView(
            box,
            columns=("大小", "修改时间"),
            height=6,
            striped=True,
            command=self._on_tree,
        )
        self.tree.pack(fill="x", padx=16, pady=(14, 14))

        root = self.tree.insert(text="项目", values=("-", "-"), open=True)
        lib = self.tree.insert(root, text="ctk_kit", values=("1.2 MB", "今天"), open=True)
        self.tree.insert(lib, text="button.py", values=("18 KB", "今天"))
        self.tree.insert(lib, text="dialog.py", values=("42 KB", "昨天"))
        self.tree.insert(root, text="examples", values=("860 KB", "今天"))
        self.tree.insert(text="README.md", values=("36 KB", "昨天"))

        code_button(
            box,
            '# TreeView 基于 ttk.Treeview，配色按 tokens 调过；striped 控制斑马纹。\n'
            '\n'
            'tree = TreeView(box, columns=("大小", "修改时间"), height=6, striped=True)\n'
            'root = tree.insert(text="项目", open=True)\n'
            'tree.insert(root, text="ctk_kit", values=("1.2 MB", "今天"))',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _sync_info(self) -> None:
        """把当前行数写回页头右侧。"""
        self.header.info.configure(text=f"{len(self.table.rows())} 行 × {len(COLUMNS)} 列")


class TablePage(TablePageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """必须实现：注册按钮和事件。"""
        self.add_button.configure(command=self._add_row)
        self.clear_button.configure(command=self._clear)
        self.restore_button.configure(command=self._restore)
        self.big_button.configure(command=self._fill_big_main)
        self.striped_switch.configure(command=self._on_striped)
        # self.fill_button.configure(command=self._fill_empty)
        # self.empty_clear_button.configure(command=self._clear_empty)
        self.paged_clear.configure(command=self._clear_paged)
        self.paged_restore.configure(command=self._restore_paged)
        self.paged_big.configure(command=self._fill_big_paged)

    def _on_striped(self) -> None:
        """切换主表格的隔行底色。"""
        flag = self.striped_switch.get()
        self.table.set_striped(flag)
        self._show(f"斑马纹：{'开' if flag else '关'}")

    def _fill_big_main(self) -> None:
        """主表格换成 10 万行：不分页，只绘制视口内的行。"""
        started = time.perf_counter()
        self.table.set_rows(big_rows())
        elapsed = (time.perf_counter() - started) * 1000
        self.header.info.configure(text=f"{BIG_ROWS:,} 行 × {len(COLUMNS)} 列")
        self._show(
            f"主表格已换成 {BIG_ROWS:,} 行，用时 {elapsed:.0f} ms；"
            "滚动时只重画视口内的行"
        )

    def _fill_big_paged(self) -> None:
        """分页表格换成 10 万行：只绘制当前页，分页条给出总页数。"""
        started = time.perf_counter()
        self.paged_table.set_rows(big_rows())
        elapsed = (time.perf_counter() - started) * 1000
        self._show(
            f"分页表格已换成 {BIG_ROWS:,} 行，共 "
            f"{self.paged_table.pages:,} 页，用时 {elapsed:.0f} ms"
        )

    def _add_row(self) -> None:
        """在主表格末尾追加一行，行数超过 8 就会长出滚动条。"""
        rows = self.table.rows()
        rows.append([f"新文件 {len(rows) + 1:02d}.dat", "正常", "刚刚", "0 KB"])
        self.table.set_rows(rows)
        self._sync_info()
        self._show(f"追加了一行，现在 {len(rows)} 行")

    def _clear(self) -> None:
        """清空主表格，露出表头和空态。"""
        self.table.set_rows([])
        self._sync_info()
        self._show("主表格已清空：表头保留，内容区显示「暂无数据」")

    def _restore(self) -> None:
        """恢复初始的 12 行。"""
        self.table.set_rows(ROWS)
        self._sync_info()
        self._show(f"恢复到初始的 {len(ROWS)} 行")

    def _fill_empty(self) -> None:
        """给空态表格填 3 行：不超过 4 行，所以没有滚动条。"""
        self.empty_table.set_rows(EMPTY_ROWS)
        self._show(f"空态表格填入了 {len(EMPTY_ROWS)} 行，未超过 4 行，不出现滚动条")

    def _clear_empty(self) -> None:
        """把空态表格清回 empty_text。"""
        self.empty_table.set_rows([])
        self._show("空态表格已清空，内容区重新显示 empty_text")

    def _clear_paged(self) -> None:
        """清空分页表格：分页条回到 0 条 / 1 页。"""
        self.paged_table.set_rows([])
        self._show("分页表格已清空：共 0 条，分页条只剩第 1 页")

    def _restore_paged(self) -> None:
        """恢复分页表格的 23 行数据。"""
        self.paged_table.set_rows(PAGED_ROWS)
        self._show(
            f"分页表格恢复到 {len(PAGED_ROWS)} 行，共 {self.paged_table.pages} 页"
        )

    def _on_tree(self, values: tuple) -> None:
        """树形表格选中一行。"""
        text = " / ".join(str(value) for value in values) or "（空行）"
        self._show(f"选中一行：{text}")

    def _on_cell_toggle(self, row: int, title: str, value: bool) -> None:
        """勾选列点击后回显，数据已由表格就地更新。"""
        state = "已勾选" if value else "已取消"
        self._show(f"第 {row + 1} 行{state}")

    def _on_cell_action(self, row: int, title: str, action: str) -> None:
        """操作列点击后回显，真实场景里在这里打开详情 / 执行命令。"""
        name = self.rich_table.rows()[row][1]
        self._show(f"点了「{action}」：{name}")

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
