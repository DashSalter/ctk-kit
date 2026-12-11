"""总览页：全部组件目录表格。

表格数据来自 ``component_catalog()``；点一行在底部看组件说明。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    __version__,
    Card,
    HintLabel,
    PageBase,
    PageHeader,
    Table,
    component_catalog,
)


class OverviewPageUI(PageBase):
    """总览页 UI：组件目录表格。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        # 按组件英文名排序（忽略大小写，CTkButton 不会因为大写全跑到最前）
        # self.catalog = sorted(
        #     component_catalog().values(), key=lambda item: item["name"].lower()
        # )

        self.catalog = component_catalog().values()

        self.header = PageHeader(self, "总览")
        self.header.info.configure(text=f"v{__version__} · {len(self.catalog)} 个组件")

        # 不套滚动容器：卡片直接放进页面才能填满窗口；组件多时由表格自己滚动。
        self.build_cards(
            self,
            [
                self._build_catalog,
            ],
        )

    def _build_catalog(self, area: tk.Misc) -> None:
        """组件目录：表格展示英文名、中文名与说明。"""
        box = Card(area, inside_title="组件索引")
        box.pack(fill="both", expand=True, pady=(14, 0))

        self.catalog_table = Table(
            box,
            [
                ("序号", 56, "center"),
                ("组件", 150, "w"),
                ("中文名", 130, "w"),
                ("说明", None, "w"),
            ],
            row_height=34,
            max_visible_rows=14,
            striped=False,
        )
        self.catalog_table.pack(fill="both", expand=True, padx=16, pady=(12, 8))
        self.catalog_table.set_rows(
            [
                [str(index), item["name"], item["label"], item["description"]]
                for index, item in enumerate(self.catalog, start=1)
            ]
        )





class OverviewPage(OverviewPageUI):
    """事件类：点表格行时在底部回显组件信息。"""

