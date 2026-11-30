"""星野铺子：一个完整的小商店示例，展示 ctk-kit 的组合用法。

启动直接进入「侧边栏 + 页面」的主界面，不再有登录页。
页面按「UI + 操作」写在一个类里，构造时直接绑定事件，保持示例简短。

运行::

    python examples/shop_demo/main.py
"""

from __future__ import annotations

import sys
import tkinter as tk
from pathlib import Path

if __package__ in (None, ""):
    # 直接用 python 跑这个文件时，把示例目录加进 import 路径
    sys.path.insert(0, str(Path(__file__).resolve().parent))

from ctk_kit import (
    App,
    Avatar,
    Frame,
    IconButton,
    Label,
    SidebarNav,
    tokens as T,
)
from ctk_kit.fonts import get_font

from cart_page import CartPage
from home_page import HomePage
from home_page import HomePage
from orders_page import OrdersPage
from product_page import ProductPage
from profile_page import ProfilePage
from settings_page import SettingsPage
from shop_data import CART_ITEMS, PRODUCTS


class ShopApp(App):
    """示例程序：侧边栏 + 页面，直接进主界面。"""

    def __init__(self) -> None:
        super().__init__(
            title="星野铺子 · ctk-kit 示例",
            size=(1180, 760),
            min_size=(940, 620),
            center=True,
            backdrop="none",
        )
        self.selected_product = PRODUCTS[0]
        self.cart = dict(CART_ITEMS)
        self.account = "游客"
        self._build_shell()

    def enter_shop(self, account: str) -> None:
        """兼容旧脚本：登录页已移除，这里只改账号名。"""
        self.account = account

    # ------------------------------------------------------------ 主界面
    def _build_shell(self) -> None:
        """侧边栏 + 页面区。"""
        self.nav = SidebarNav(
            self,
            title="星野铺子",
            subtitle="精选生活好物",
            pages={
                "首页": HomePage,
                "商品详情": ProductPage,
                "购物车": CartPage,
                "订单": OrdersPage,
            },
            hidden_pages={
                "个人中心": ProfilePage,
                "设置": SettingsPage,
            },
            footer=self._build_footer,
            width=210,
            initial="首页",
            padding=(40, 18),
            on_change=self._on_page_change,
        )
        self.nav.pack(fill="both", expand=True)
        self.update_idletasks()

    def _on_page_change(self, name: str) -> None:
        """切到购物车时按 app.cart 重铺，加购后回来能看到最新内容。"""
        if name == "购物车":
            page = self.nav.rebuilder.frame("购物车")
            if page is not None and hasattr(page, "refresh"):
                page.refresh()

    def _build_footer(self, parent: tk.Misc) -> None:
        """侧边栏底部：头像 + 账号名 + 设置入口。"""
        row = Frame(parent)
        row.pack(fill="x", pady=(0, 6))

        Avatar(
            row,
            text=self.account[:1] if self.account else "客",
            size=32,
            status="online",
            command=lambda: self.nav.show("个人中心"),
        ).pack(side="left")

        name = Label(
            row,
            text=self.account,
            font=get_font((T.FONT_NAME, 13, "bold")),
            anchor="w",
            cursor="hand2",
        )
        name.pack(side="left", fill="x", expand=True, padx=(8, 0))
        name.on_click(lambda _e: self.nav.show("个人中心"))

        IconButton(
            row,
            "setting",
            size=30,
            icon_size=16,
            command=lambda: self.nav.show("设置"),
        ).pack(side="right")

    # ------------------------------------------------------------ 商品跳转
    def open_product(self, product: dict) -> None:
        """首页点卡片：记住商品，切到详情页并刷新。"""
        self.selected_product = product
        page = self.nav.rebuilder.frame("商品详情")
        if page is not None and hasattr(page, "refresh"):
            page.refresh(product)
        self.nav.show("商品详情")


def main() -> None:
    ShopApp().mainloop()


if __name__ == "__main__":
    main()
