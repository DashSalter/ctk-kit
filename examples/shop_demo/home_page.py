"""首页：活动轮播 + 搜索筛选 + 商品网格。

演示：PageHeader、Carousel、SearchBox、Segmented、Card.row、Badge、Tag、
商品卡网格（grid 自适应列宽）与「点卡片跳详情」。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Badge,
    Card,
    Carousel,
    Frame,
    HintLabel,
    Label,
    PageBase,
    PageHeader,
    PrimaryButton,
    Row,
    Scrollable,
    SearchBox,
    Segmented,
    Tag,
    tokens as T,
)
from ctk_kit.fonts import get_font

from shop_data import BANNERS, CATEGORIES, PRODUCTS


class HomePage(PageBase):
    """首页：活动 + 筛选 + 商品。"""

    cards_first = 3

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.app = master.winfo_toplevel()
        self._keyword = ""
        self._category = "全部"

        self.header = PageHeader(self, "首页")
        self.header.info.configure(text=f"今日精选 {len(PRODUCTS)} 件 · 满 199 减 30")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_banner,
                self._build_discover,
                self._build_products,
            ],
        )

    # ------------------------------------------------------------ 活动
    def _build_banner(self, area: tk.Misc) -> None:
        box = Card(area, title="今日活动")
        box.pack(fill="x")

        self.banner = Carousel(box, height=150, items=list(BANNERS))
        self.banner.pack(fill="x", padx=16, pady=(12, 6))

        HintLabel(box, "左右拖动或点小圆点切换；这里的图用主色渐变占位。").pack(
            fill="x", padx=16, pady=(0, 12)
        )

    # ------------------------------------------------------------ 筛选
    def _build_discover(self, area: tk.Misc) -> None:
        box = Card(area, title="发现好物")
        box.pack(fill="x", pady=(12, 0))

        row = box.row(1, fill="x", padx=16, pady=(12, 8))
        self.search = SearchBox(
            row, placeholder="搜索器具、豆子、礼盒…", command=self._on_search
        )
        self.search.pack(side="left", fill="x", expand=True)

        self.categories = Segmented(
            row, CATEGORIES, width=420, command=self._on_category
        )
        self.categories.pack(side="left", padx=(12, 0))

        self.summary = HintLabel(box, self._summary_text())
        self.summary.pack(fill="x", padx=16, pady=(0, 12))

    def _build_products(self, area: tk.Misc) -> None:
        box = Card(area, title="全部商品")
        box.pack(fill="x", pady=(12, 0))

        self.grid_holder = Frame(box, fg_color="transparent")
        self.grid_holder.pack(fill="x", padx=16, pady=(12, 6))
        for column in range(3):
            self.grid_holder.grid_columnconfigure(column, weight=1, uniform="product")

        self._render_products()

        HintLabel(
            box,
            "卡片用 grid 三等分；窗口变宽时列宽跟着变，不会把卡片拉变形。",
        ).pack(fill="x", padx=16, pady=(0, 12))

    # ------------------------------------------------------------ 商品网格
    def _render_products(self) -> None:
        """按当前关键词和分类重建商品卡。"""
        for child in self.grid_holder.winfo_children():
            child.destroy()

        items = self._filtered()
        if not items:
            empty = Frame(self.grid_holder, fg_color=T.COLOR_SOFT, corner_radius=T.RADIUS_MEDIUM)
            empty.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(4, 8))
            Label(
                empty,
                text="没有找到匹配的商品，换个关键词试试",
                text_color=T.COLOR_MUTED,
            ).pack(pady=28)
            self.summary.configure(text="当前没有匹配结果")
            return

        for index, product in enumerate(items):
            card = self._product_card(self.grid_holder, product)
            card.grid(
                row=index // 3,
                column=index % 3,
                padx=(0 if index % 3 == 0 else 10, 0),
                pady=(0, 10),
                sticky="nsew",
            )

        self.summary.configure(text=self._summary_text())

    def _product_card(self, master: tk.Misc, product: dict) -> Frame:
        """一张商品卡：色块封面 + 名称 + 卖点 + 价格 + 标签。"""
        card = Frame(master, fg_color=T.COLOR_SOFT, corner_radius=T.RADIUS_MEDIUM)
        card.grid_propagate(False)
        card.configure(height=266)

        cover = Frame(
            card,
            fg_color=T.COLOR_BG_GLASS,
            corner_radius=T.RADIUS_SMALL,
            height=86,
        )
        cover.pack(fill="x", padx=10, pady=(10, 8))
        cover.pack_propagate(False)
        Label(
            cover,
            text=product["name"][:1],
            font=get_font((T.FONT_NAME, 30, "bold")),
            text_color=T.COLOR_ACCENT,
        ).pack(expand=True)

        title_row = Row(card)
        title_row.pack(fill="x", padx=10)
        Label(
            title_row,
            text=product["name"],
            font=get_font(T.FONT_SMALL),
            anchor="w",
            wraplength=150,
            justify="left",
        ).pack(side="left", fill="x", expand=True)
        Badge(title_row, product["tag"], color="accent", size="sm").pack(side="right")

        Label(
            card,
            text=product["desc"],
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_MUTED,
            anchor="w",
            justify="left",
            wraplength=190,
        ).pack(fill="x", padx=10, pady=(4, 0))

        bottom = Row(card)
        bottom.pack(fill="x", padx=10, pady=(6, 10))
        Label(
            bottom,
            text=f"¥ {product['price']}",
            font=get_font((T.FONT_NAME, 16, "bold")),
            text_color=T.COLOR_ACCENT,
        ).pack(side="left")
        Tag(
            bottom,
            f"余 {product['stock']}",
            variant="outline",
        ).pack(side="right")

        open_button = PrimaryButton(
            card, "查看详情", width=92, height=30, command=lambda p=product: self._open(p)
        )
        open_button.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
        return card

    # ------------------------------------------------------------ 交互
    def _on_search(self, keyword: str) -> None:
        self._keyword = keyword.strip()
        self._render_products()

    def _on_category(self, category: str) -> None:
        self._category = category
        self._render_products()

    def _filtered(self) -> list[dict]:
        keyword = self._keyword
        return [
            product
            for product in PRODUCTS
            if (self._category in ("全部", product["category"]))
            and (
                not keyword
                or keyword in product["name"]
                or keyword in product["desc"]
                or keyword in product["category"]
            )
        ]

    def _summary_text(self) -> str:
        count = len(self._filtered())
        if self._keyword:
            return f"「{self._keyword}」找到 {count} 件商品"
        return f"{self._category} · {count} 件商品"

    def _open(self, product: dict) -> None:
        self.app.open_product(product)
