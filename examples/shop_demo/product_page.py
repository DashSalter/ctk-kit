"""商品详情页：封面、价格、规格、数量、加购与参数表。

演示：Breadcrumb、Card 两栏、Tag / Badge、Segmented、Stepper、Progress、
SecondaryButton、Table 与页面内刷新。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Badge,
    Breadcrumb,
    Card,
    Frame,
    HintLabel,
    Label,
    PageBase,
    PageHeader,
    PrimaryButton,
    Progress,
    Row,
    Scrollable,
    SecondaryButton,
    Segmented,
    Stepper,
    Table,
    Tag,
    divider,
    tokens as T,
)
from ctk_kit.fonts import get_font

from shop_data import FAQ, PRODUCTS, SPECS

#: 可选规格：杯数 / 温度，纯演示。
SERVINGS = ["单人份", "双人份", "家庭装"]
TEMPERATURES = ["热饮", "常温", "冰饮"]


class ProductPage(PageBase):
    """商品详情：左侧封面，右侧购买区，下面是参数与问答。"""

    cards_first = 3

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.app = master.winfo_toplevel()
        self.product = getattr(self.app, "selected_product", PRODUCTS[0])
        self._quantity = 1

        self.header = PageHeader(self, "商品详情")
        self.header.info.configure(text="库存与价格随商品切换")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_crumb,
                self._build_hero,
                self._build_details,
                self._build_specs,
                self._build_faq,
            ],
        )

    # ------------------------------------------------------------ 面包屑
    def _build_crumb(self, area: tk.Misc) -> None:
        box = Frame(area, fg_color="transparent")
        box.pack(fill="x", pady=(0, 8))
        self.crumb = Breadcrumb(
            box,
            items=["首页", ("商品详情", "product"), (self.product["name"], "now")],
            command=self._on_crumb,
        )
        self.crumb.pack(fill="x", padx=2)

    # ------------------------------------------------------------ 主区
    def _build_hero(self, area: tk.Misc) -> None:
        card = Card(area, title="商品")
        card.pack(fill="x")

        body = Frame(card, fg_color="transparent")
        body.pack(fill="x", padx=16, pady=(12, 16))
        body.grid_columnconfigure(0, weight=0)
        body.grid_columnconfigure(1, weight=1)

        cover = Frame(
            body, fg_color=T.COLOR_SOFT, corner_radius=T.RADIUS_LARGE, width=250, height=250
        )
        cover.grid(row=0, column=0, sticky="nw")
        cover.grid_propagate(False)
        self.cover_text = Label(
            cover,
            text=self.product["name"][:1],
            font=get_font((T.FONT_NAME, 84, "bold")),
            text_color=T.COLOR_ACCENT,
        )
        self.cover_text.pack(expand=True)

        info = Frame(body, fg_color="transparent")
        info.grid(row=0, column=1, sticky="nsew", padx=(20, 0))

        tag_row = Row(info)
        tag_row.pack(fill="x")
        self.tag = Badge(tag_row, self.product["tag"], color="accent", size="sm")
        self.tag.pack(side="left")
        Tag(tag_row, self.product["category"], variant="outline").pack(
            side="left", padx=(8, 0)
        )
        self.stock_tag = Tag(tag_row, f"库存 {self.product['stock']}", variant="outline")
        self.stock_tag.pack(side="right")

        self.title = Label(
            info,
            text=self.product["name"],
            font=get_font(T.FONT_TITLE),
            anchor="w",
        )
        self.title.pack(fill="x", pady=(10, 4))

        self.desc = Label(
            info,
            text=self.product["desc"],
            font=get_font(T.FONT_BODY),
            text_color=T.COLOR_MUTED,
            anchor="w",
            justify="left",
            wraplength=560,
        )
        self.desc.pack(fill="x")

        price_row = Row(info)
        price_row.pack(fill="x", pady=(12, 8))
        self.price = Label(
            price_row,
            text=f"¥ {self.product['price']}",
            font=get_font((T.FONT_NAME, 26, "bold")),
            text_color=T.COLOR_ACCENT,
        )
        self.price.pack(side="left")
        Label(
            price_row,
            text="包邮 · 7 天无理由退换",
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_FAINT,
        ).pack(side="left", padx=(10, 0), pady=(10, 0))

        spec_row = Row(info)
        spec_row.pack(fill="x", pady=(4, 6))
        Label(
            spec_row, text="份量", font=get_font(T.FONT_SMALL), text_color=T.COLOR_MUTED
        ).pack(side="left")
        self.servings = Segmented(spec_row, SERVINGS, width=250)
        self.servings.pack(side="left", padx=(10, 16))
        Label(
            spec_row, text="温度", font=get_font(T.FONT_SMALL), text_color=T.COLOR_MUTED
        ).pack(side="left")
        self.temperatures = Segmented(spec_row, TEMPERATURES, width=220)
        self.temperatures.pack(side="left", padx=(10, 0))

        qty_row = Row(info)
        qty_row.pack(fill="x", pady=(8, 6))
        Label(
            qty_row, text="数量", font=get_font(T.FONT_SMALL), text_color=T.COLOR_MUTED
        ).pack(side="left")
        self.quantity = Stepper(
            qty_row, values=[str(index) for index in range(1, 10)], value="1", width=110
        )
        self.quantity.pack(side="left", padx=(10, 0))

        stock_row = Row(info)
        stock_row.pack(fill="x", pady=(8, 0))
        Label(
            stock_row,
            text="库存紧张度",
            font=get_font(T.FONT_SMALL),
            text_color=T.COLOR_MUTED,
        ).pack(side="left")
        self.stock_bar = Progress(
            stock_row,
            value=min(1.0, self.product["stock"] / 50),
            width=150,
            height=6,
        )
        self.stock_bar.pack(side="left", padx=(10, 0))
        self.stock_text = Label(
            stock_row,
            text=f"剩 {self.product['stock']} 件",
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_MUTED,
        )
        self.stock_text.pack(side="left", padx=(8, 0))

        action_row = Row(info)
        action_row.pack(fill="x", pady=(16, 0))
        self.add_button = PrimaryButton(
            action_row, "加入购物车", width=150, height=40, command=self._add_to_cart
        )
        self.add_button.pack(side="left")
        self.favorite = SecondaryButton(
            action_row,
            "收藏",
            width=100,
            height=38,
            icon="heart",
            icon_size=14,
            command=self._toggle_favorite,
        )
        self.favorite.pack(side="left", padx=(10, 0))
        SecondaryButton(
            action_row, "去购物车", width=110, height=38, command=self._go_cart
        ).pack(side="left", padx=(10, 0))

    def _toggle_favorite(self) -> None:
        """收藏 / 取消收藏：换文字与图标，不改变布局。"""
        self._favorited = not getattr(self, "_favorited", False)
        if self._favorited:
            self.favorite.set_text("已收藏")
            self.favorite.set_icon("heart2", size=14)
        else:
            self.favorite.set_text("收藏")
            self.favorite.set_icon("heart", size=14)

    # ------------------------------------------------------------ 商品说明
    def _build_details(self, area: tk.Misc) -> None:
        box = Card(area, title="商品说明")
        box.pack(fill="x", pady=(12, 0))

        sections = [
            (
                "这件商品适合谁？",
                "新手向",
                "适合刚开始手冲、又不想一次买齐全套的人。"
                "壶、滤杯、豆子三件就能出一杯稳定的手冲；"
                "器具都支持明火与电磁炉，租房也能用。",
            ),
            (
                "随包裹会收到什么？",
                "3 件",
                "商品本体、说明书、清洁刷；礼盒装额外附手写祝福卡与挂耳 6 包。",
            ),
            (
                "售后与保养",
                "1 年",
                "非人为损坏 1 年内免费换新；木柄建议手洗、阴干，别长时间泡水。",
            ),
        ]
        for index, (title, detail, text) in enumerate(sections):
            if index:
                divider(box).pack(fill="x", padx=16, pady=(2, 2))
            head = Row(box)
            head.pack(fill="x", padx=16, pady=(10, 2))
            Label(head, text=title, font=get_font(T.FONT_BODY), anchor="w").pack(
                side="left"
            )
            Label(
                head,
                text=detail,
                font=get_font(T.FONT_TINY),
                text_color=T.COLOR_MUTED,
                anchor="e",
            ).pack(side="right")
            Label(
                box,
                text=text,
                font=get_font(T.FONT_SMALL),
                text_color=T.COLOR_TEXT_SOFT,
                anchor="w",
                justify="left",
                wraplength=680,
            ).pack(fill="x", padx=16, pady=(0, 10))

    # ------------------------------------------------------------ 参数表
    def _build_specs(self, area: tk.Misc) -> None:
        box = Card(area, title="规格参数")
        box.pack(fill="x", pady=(12, 0))

        self.spec_table = Table(box, ["参数", "值"], row_height=34, striped=True)
        self.spec_table.pack(fill="x", padx=16, pady=(10, 8))
        self.spec_table.set_rows(SPECS)

        HintLabel(box, "表格数据来自 shop_data.SPECS，列定义只写标题。").pack(
            fill="x", padx=16, pady=(0, 12)
        )

    # ------------------------------------------------------------ 问答
    def _build_faq(self, area: tk.Misc) -> None:
        box = Card(area, title="常见问题")
        box.pack(fill="x", pady=(12, 0))

        for question, answer in FAQ:
            row = Row(box)
            row.pack(fill="x", padx=16, pady=(0, 4))
            Tag(row, "问", variant="outline").pack(side="left", anchor="nw")
            Label(
                row,
                text=question,
                font=get_font(T.FONT_SMALL),
                anchor="w",
            ).pack(side="left", padx=(8, 0))
            Label(
                box,
                text=answer,
                font=get_font(T.FONT_TINY),
                text_color=T.COLOR_MUTED,
                anchor="w",
                justify="left",
                wraplength=680,
            ).pack(fill="x", padx=(44, 16), pady=(0, 10))

    # ------------------------------------------------------------ 刷新
    def refresh(self, product: dict) -> None:
        """换商品：把能改的文字与数值都刷一遍。"""
        if not hasattr(self, "cover_text"):
            # 页面还在分帧构建，等第一版建完再刷
            self.after(60, lambda: self.refresh(product))
            return
        self.product = product
        self._quantity = 1
        self.cover_text.configure(text=product["name"][:1])
        self.tag.configure(text=product["tag"])
        self.title.configure(text=product["name"])
        self.desc.configure(text=product["desc"])
        self.price.configure(text=f"¥ {product['price']}")
        self.stock_tag.configure(text=f"库存 {product['stock']}")
        self.stock_bar.set(min(1.0, product["stock"] / 50))
        self.stock_text.configure(text=f"剩 {product['stock']} 件")
        self.quantity.set("1")
        self.header.info.configure(text=f"{product['name']} · {product['tag']}")
        self.crumb.set_items(
            ["首页", ("商品详情", "product"), (product["name"], "now")]
        )

    # ------------------------------------------------------------ 交互
    def _add_to_cart(self) -> None:
        quantity = int(self.quantity.get() or "1")
        cart = getattr(self.app, "cart", None)
        if cart is None:
            self.app.cart = {}
            cart = self.app.cart
        cart[self.product["id"]] = cart.get(self.product["id"], 0) + quantity
        total = sum(cart.values())
        # 页面内反馈，不用模态弹窗，避免打断操作
        self.add_button.set_text(f"已加入 · 共 {total} 件")
        self.header.info.configure(
            text=f"已加入「{self.product['name']}」× {quantity}"
        )

    def _go_cart(self) -> None:
        self.app.nav.show("购物车")

    def _on_crumb(self, key: str) -> None:
        if key == "product":
            self.app.nav.show("首页")
