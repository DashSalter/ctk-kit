"""订单页：按状态筛选、订单行、详情时间线。

演示：Segmented 筛选、自定义行列表、Tag 状态色、Timeline 时间线、
Badge 计数与空状态。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Badge,
    Card,
    FlatButton,
    Frame,
    HintLabel,
    Label,
    PageBase,
    PageHeader,
    Row,
    Scrollable,
    Segmented,
    Tag,
    Timeline,
    tokens as T,
)
from ctk_kit.fonts import get_font

from shop_data import ORDERS

#: 状态 → Tag 配色。
STATUS_TONE = {
    "待付款": "accent",
    "待发货": "neutral",
    "已发货": "accent",
    "已完成": "success",
    "已取消": "danger",
}

STEPS = ["下单", "付款", "发货", "签收"]
FILTERS = ["全部", "待付款", "待发货", "已完成"]


class OrdersPage(PageBase):
    """订单列表：左侧筛选 + 订单行，下方是选中订单的进度。"""

    cards_first = 2

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.app = master.winfo_toplevel()
        self.filter = "全部"
        self.selected = ORDERS[0]

        self.header = PageHeader(self, "订单")
        self.header.info.configure(text=f"共 {len(ORDERS)} 笔")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(area, [self._build_list, self._build_detail])
        self.refresh()
        self._render_detail()

    # ------------------------------------------------------------ 列表
    def _build_list(self, area: tk.Misc) -> None:
        box = Card(area, title="我的订单")
        box.pack(fill="x")

        filter_row = Row(box)
        filter_row.pack(fill="x", padx=16, pady=(10, 6))
        self.filter_bar = Segmented(
            filter_row,
            FILTERS,
            width=380,
            command=self._on_filter,
        )
        self.filter_bar.pack(side="left")
        self.count_badge = Badge(filter_row, "0 笔", color="accent", size="sm")
        self.count_badge.pack(side="left", padx=(10, 0))

        self.list_holder = Frame(box, fg_color="transparent")
        self.list_holder.pack(fill="x", padx=16, pady=(0, 6))

        self.empty_hint = HintLabel(box, "没有这个状态的订单。")
        self.empty_hint.pack(fill="x", padx=16, pady=(2, 12))

    def refresh(self) -> None:
        """按筛选重铺订单行。"""
        for child in self.list_holder.winfo_children():
            child.destroy()

        orders = [
            order for order in ORDERS if self.filter == "全部" or order[4] == self.filter
        ]
        self.count_badge.configure(text=f"{len(orders)} 笔")
        if orders:
            self.empty_hint.pack_forget()
        else:
            self.empty_hint.pack(fill="x", padx=16, pady=(2, 12))

        for order in orders:
            self._build_order(order)

    def _build_order(self, order: tuple) -> None:
        number, date, product, amount, status = order
        row = Row(self.list_holder)
        row.pack(fill="x", pady=(0, 6))

        Label(
            row,
            text=number,
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_MUTED,
            width=110,
            anchor="w",
        ).pack(side="left")
        Label(
            row,
            text=product,
            font=get_font(T.FONT_SMALL),
            anchor="w",
            width=230,
        ).pack(side="left")
        Label(
            row,
            text=date,
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_MUTED,
            width=86,
            anchor="w",
        ).pack(side="left")
        Label(
            row,
            text=f"¥ {amount}",
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_ACCENT,
            width=74,
        ).pack(side="left")
        Tag(row, status, color=STATUS_TONE.get(status, "neutral"), variant="outline").pack(
            side="left", padx=(4, 8)
        )
        view = FlatButton(
            row,
            "查看",
            command=lambda selected=order: self._select(selected),
        )
        view.set_icon("document", size=12)
        view.pack(side="right")

    # ------------------------------------------------------------ 详情
    def _build_detail(self, area: tk.Misc) -> None:
        self.detail_card = Card(area, title="订单进度")
        self.detail_card.pack(fill="x", pady=(12, 0))

        self.detail_holder = Frame(self.detail_card, fg_color="transparent")
        self.detail_holder.pack(fill="x", padx=16, pady=(10, 14))

    def _select(self, order: tuple) -> None:
        self.selected = order
        self._render_detail()

    def _render_detail(self) -> None:
        for child in self.detail_holder.winfo_children():
            child.destroy()

        number, date, product, amount, status = self.selected

        head = Row(self.detail_holder)
        head.pack(fill="x", pady=(0, 8))
        Label(
            head,
            text=f"{number} · {product}",
            font=get_font(T.FONT_BODY),
            anchor="w",
        ).pack(side="left")
        Tag(head, status, color=STATUS_TONE.get(status, "neutral")).pack(side="right")

        done = STEPS.index({"待付款": "下单", "待发货": "付款", "已发货": "发货", "已完成": "签收"}.get(status, "下单"))
        steps = []
        for index, name in enumerate(STEPS):
            steps.append(
                (
                    name,
                    date if index <= done else "等待中",
                    "已完成" if index <= done else "待处理",
                )
            )
        Timeline(self.detail_holder, items=steps).pack(fill="x")

    def _on_filter(self, name: str) -> None:
        self.filter = name
        self.refresh()
