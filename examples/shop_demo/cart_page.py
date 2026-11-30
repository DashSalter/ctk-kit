"""购物车页：商品行、数量调整、优惠码与结算。

演示：Scrollable 行列表、Stepper 数量、Tag/Badge、Row 布局、
优惠码校验、结算反馈与空状态。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Badge,
    Card,
    CTkEntry,
    DangerButton,
    FieldLabel,
    Frame,
    HintLabel,
    Label,
    PageBase,
    PageHeader,
    PrimaryButton,
    Row,
    Scrollable,
    SecondaryButton,
    Stepper,
    Tag,
    tokens as T,
)
from ctk_kit.fonts import get_font

from shop_data import PRODUCTS

PRODUCT_BY_ID = {product["id"]: product for product in PRODUCTS}


class CartPage(PageBase):
    """购物车：按商品聚合数量，底部实时算钱。"""

    cards_first = 2

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.app = master.winfo_toplevel()
        self.discount = 1.0
        self.rows: list[dict] = []

        self.header = PageHeader(self, "购物车")
        self.header.info.configure(text="数量改动即时算价")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(area, [self._build_items, self._build_summary])
        self.refresh()

    # ------------------------------------------------------------ 商品行
    def _build_items(self, area: tk.Misc) -> None:
        self.items_card = Card(area, title="商品清单")
        self.items_card.pack(fill="x")

        self.list_holder = Frame(self.items_card, fg_color="transparent")
        self.list_holder.pack(fill="x", padx=16, pady=(10, 6))

        self.empty_hint = HintLabel(
            self.items_card, "购物车还是空的，去首页逛逛吧。"
        )
        self.empty_hint.pack(fill="x", padx=16, pady=(4, 12))

    def _cart(self) -> dict[str, int]:
        cart = getattr(self.app, "cart", None)
        if cart is None:
            self.app.cart = {}
            cart = self.app.cart
        return cart

    def refresh(self) -> None:
        """按 app.cart 重铺商品行。"""
        for child in self.list_holder.winfo_children():
            child.destroy()
        self.rows.clear()

        cart = self._cart()
        if not cart:
            self.empty_hint.pack(fill="x", padx=16, pady=(4, 12))
        else:
            self.empty_hint.pack_forget()

        for product_id, count in list(cart.items()):
            product = PRODUCT_BY_ID.get(product_id)
            if product is None:
                continue
            self._build_row(product, count)

        self._update_totals()

    def _build_row(self, product: dict, count: int) -> None:
        row = Row(self.list_holder)
        row.pack(fill="x", pady=(0, 8))

        cover = Frame(
            row, fg_color=T.COLOR_SOFT, corner_radius=T.RADIUS_SMALL, width=44, height=44
        )
        cover.pack(side="left")
        cover.pack_propagate(False)
        Label(
            cover,
            text=product["name"][:1],
            font=get_font((T.FONT_NAME, 18, "bold")),
            text_color=T.COLOR_ACCENT,
        ).pack(expand=True)

        info = Frame(row, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, padx=(10, 8))
        Label(
            info,
            text=product["name"],
            font=get_font(T.FONT_BODY),
            anchor="w",
        ).pack(fill="x")
        Tag(info, product["tag"], variant="outline").pack(anchor="w", pady=(3, 0))

        price = Label(
            row,
            text=f"¥ {product['price']}",
            font=get_font(T.FONT_BODY),
            text_color=T.COLOR_ACCENT,
            width=72,
        )
        price.pack(side="left")

        stepper = Stepper(
            row,
            values=[str(index) for index in range(1, 10)],
            value=str(count),
            width=92,
            command=lambda value, pid=product["id"]: self._set_count(pid, int(value)),
        )
        stepper.pack(side="left", padx=(8, 8))

        subtotal = Label(
            row,
            text=f"¥ {product['price'] * count}",
            font=get_font(T.FONT_BODY),
            width=78,
            anchor="e",
        )
        subtotal.pack(side="left")

        DangerButton(
            row,
            "移除",
            width=64,
            height=30,
            command=lambda pid=product["id"]: self._remove(pid),
        ).pack(side="right")

        self.rows.append({"product": product, "count": count, "label": subtotal})

    # ------------------------------------------------------------ 汇总
    def _build_summary(self, area: tk.Misc) -> None:
        box = Card(area, title="结算")
        box.pack(fill="x", pady=(12, 0))

        code_row = Row(box)
        code_row.pack(fill="x", padx=16, pady=(12, 4))
        FieldLabel(code_row, "优惠码").pack(side="left", anchor="nw")
        self.code_entry = CTkEntry(code_row, placeholder="输入 HELLO10 试试")
        self.code_entry.pack(side="left", fill="x", expand=True, padx=(8, 0))
        PrimaryButton(
            code_row, "应用", width=80, height=34, command=self._apply_code
        ).pack(side="left", padx=(8, 0))
        self.code_note = HintLabel(code_row, "")
        self.code_note.pack(side="left", padx=(10, 0))

        self.total_label = Label(
            box,
            text="商品合计 ¥ 0",
            font=get_font((T.FONT_NAME, 22, "bold")),
            anchor="e",
        )
        self.total_label.pack(fill="x", padx=16, pady=(10, 2))
        self.detail_label = Label(
            box,
            text="运费 ¥ 0 · 优惠 ¥ 0",
            font=get_font(T.FONT_TINY),
            text_color=T.COLOR_MUTED,
            anchor="e",
        )
        self.detail_label.pack(fill="x", padx=16)

        action = Row(box)
        action.pack(fill="x", padx=16, pady=(12, 14))
        self.checkout = PrimaryButton(
            action, "去结算", width=140, height=38, command=self._checkout
        )
        self.checkout.pack(side="right")
        SecondaryButton(action, "继续购物", width=110, height=38, command=self._back).pack(
            side="right", padx=(0, 10)
        )

    def _update_totals(self) -> None:
        cart = self._cart()
        subtotal = sum(
            PRODUCT_BY_ID[pid]["price"] * count
            for pid, count in cart.items()
            if pid in PRODUCT_BY_ID
        )
        freight = 0 if subtotal >= 199 or subtotal == 0 else 12
        discount = round(subtotal * (1 - self.discount))
        payable = subtotal + freight - discount
        self.total_label.configure(text=f"应付 ¥ {payable}")
        self.detail_label.configure(
            text=f"商品 ¥ {subtotal} · 运费 ¥ {freight} · 优惠 ¥ {discount}"
        )
        count = sum(cart.values())
        self.header.info.configure(text=f"共 {count} 件商品")
        self.checkout.set_enabled(bool(cart))

    # ------------------------------------------------------------ 交互
    def _set_count(self, product_id: str, count: int) -> None:
        self._cart()[product_id] = count
        for row in self.rows:
            if row["product"]["id"] == product_id:
                row["count"] = count
                row["label"].configure(text=f"¥ {row['product']['price'] * count}")
        self._update_totals()

    def _remove(self, product_id: str) -> None:
        self._cart().pop(product_id, None)
        self.refresh()

    def _apply_code(self) -> None:
        code = self.code_entry.get().strip().upper()
        if code == "HELLO10":
            self.discount = 0.9
            self.code_note.configure(text="已打 9 折")
        elif code:
            self.discount = 1.0
            self.code_note.configure(text="优惠码无效")
        else:
            self.code_note.configure(text="先输入优惠码")
        self._update_totals()

    def _checkout(self) -> None:
        cart = self._cart()
        if not cart:
            return
        total = sum(
            PRODUCT_BY_ID[pid]["price"] * count
            for pid, count in cart.items()
            if pid in PRODUCT_BY_ID
        )
        self.app.cart = {}
        self.discount = 1.0
        self.code_entry.set("")
        self.code_note.configure(text="")
        self.refresh()
        self.header.info.configure(text=f"已下单，应付 ¥ {total}")

    def _back(self) -> None:
        self.app.nav.show("首页")
