"""个人中心：头像、会员、统计、最近动态。

演示：Avatar 状态、Badge、Progress 成长值、三格统计卡、Timeline 动态。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Avatar,
    Badge,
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
    Timeline,
    tokens as T,
)
from ctk_kit.fonts import get_font

from shop_data import DEFAULT_SETTINGS, ORDERS, TIMELINE


class ProfilePage(PageBase):
    """个人中心：一眼看到会员状态与最近动作。"""

    cards_first = 2

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.app = master.winfo_toplevel()
        self.settings = getattr(self.app, "settings", DEFAULT_SETTINGS)

        self.header = PageHeader(self, "个人中心")
        self.header.info.configure(text="头像、会员与最近动态")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_identity,
                self._build_stats,
                self._build_growth,
                self._build_activity,
            ],
        )

    # ------------------------------------------------------------ 身份
    def _build_identity(self, area: tk.Misc) -> None:
        box = Card(area, title="账号")
        box.pack(fill="x")

        body = Row(box)
        body.pack(fill="x", padx=16, pady=(14, 12))

        Avatar(
            body,
            text=self._initial(),
            size=88,
            status="online",
        ).pack(side="left")

        info = Frame(body, fg_color="transparent")
        info.pack(side="left", fill="x", expand=True, padx=(16, 0))

        name_row = Row(info)
        name_row.pack(fill="x")
        Label(
            name_row,
            text=self._display_name(),
            font=get_font((T.FONT_NAME, 22, "bold")),
            anchor="w",
        ).pack(side="left")
        Badge(name_row, "黄金会员", color="warning", size="sm").pack(
            side="left", padx=(8, 0), pady=(6, 0)
        )

        HintLabel(
            info,
            text=self.settings.get("signature") or "还没有签名，去设置里写一句吧。",
        ).pack(fill="x", pady=(4, 8))

        action = Row(info)
        action.pack(fill="x")
        PrimaryButton(
            action, "编辑资料", width=110, height=34, command=lambda: self.app.nav.show("设置")
        ).pack(side="left")
        SecondaryButton(
            action, "我的订单", width=110, height=34, command=lambda: self.app.nav.show("订单")
        ).pack(side="left", padx=(8, 0))
    def _initial(self) -> str:
        name = self._display_name()
        return name[:1] if name else "客"

    def _display_name(self) -> str:
        return getattr(self.app, "account", "") or self.settings.get("nickname", "游客")

    # ------------------------------------------------------------ 统计
    def _build_stats(self, area: tk.Misc) -> None:
        row = Row(area)
        row.pack(fill="x", pady=(12, 0))

        done = sum(1 for order in ORDERS if order[4] == "已完成")
        for title, value, note in (
            ("全部订单", str(len(ORDERS)), "含进行中"),
            ("已完成", str(done), "可再次购买"),
            ("优惠券", "3", "本月到期 1 张"),
        ):
            cell = Card(row, inside_title=title)
            cell.pack(side="left", fill="x", expand=True, padx=(0, 10))
            Label(
                cell,
                text=value,
                font=get_font((T.FONT_NAME, 30, "bold")),
                text_color=T.COLOR_ACCENT,
                anchor="w",
            ).pack(fill="x", padx=16, pady=(10, 0))
            HintLabel(cell, note).pack(fill="x", padx=16, pady=(0, 12))

    # ------------------------------------------------------------ 成长
    def _build_growth(self, area: tk.Misc) -> None:
        box = Card(area, title="会员成长")
        box.pack(fill="x", pady=(12, 0))

        row = Row(box)
        row.pack(fill="x", padx=16, pady=(12, 4))
        Label(
            row,
            text="成长值 6800 / 10000",
            font=get_font(T.FONT_SMALL),
            anchor="w",
        ).pack(side="left")

        self.growth = Progress(box, value=0.68, height=8)
        self.growth.pack(fill="x", padx=16, pady=(4, 6))

        HintLabel(
            box,
            "再消费 1200 元升级「铂金会员」，享专属折扣与生日礼。",
        ).pack(fill="x", padx=16, pady=(0, 12))

    # ------------------------------------------------------------ 动态
    def _build_activity(self, area: tk.Misc) -> None:
        box = Card(area, title="最近动态")
        box.pack(fill="x", pady=(12, 0))
        Timeline(box, items=TIMELINE).pack(fill="x", padx=16, pady=(12, 14))
