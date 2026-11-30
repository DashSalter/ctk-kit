"""设置页：模拟真实产品的设置中心。

演示：Tabs 分页、FieldLabel + 控件的表单行、DropField / Spinner /
DatePicker / Switch / Check、Table 快捷键、保存与恢复默认的反馈。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Card,
    CTkEntry,
    Check,
    DatePicker,
    DropField,
    FieldLabel,
    HintLabel,
    PageBase,
    PageHeader,
    PrimaryButton,
    Row,
    Scrollable,
    SecondaryButton,
    Spinner,
    Switch,
    Table,
    Tabs,
    tokens as T,
)
from ctk_kit.fonts import get_font

from shop_data import DEFAULT_SETTINGS, LANGUAGES, SHORTCUTS

#: 主题英文键 → 界面上的中文名（设置页只展示默认主题，不提供切换）。
THEME_NAMES = {"mica": "云母", "frosted": "霜雾", "dark": "深空", "acrylic": "亚克力"}


class SettingsPage(PageBase):
    """设置中心：账号、外观、通知、通用，四节折叠。"""

    cards_first = 2

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.app = master.winfo_toplevel()
        self.settings = dict(DEFAULT_SETTINGS)

        self.header = PageHeader(self, "设置")
        self.header.info.configure(text="改动写入内存，保存后回显")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(area, [self._build_prefs, self._build_shortcuts])

    # ------------------------------------------------------------ 偏好
    def _build_prefs(self, area: tk.Misc) -> None:
        box = Card(area, title="偏好设置")
        box.pack(fill="x")

        action_row = Row(box)
        action_row.pack(fill="x", padx=16, pady=(12, 2))
        self.save_button = PrimaryButton(
            action_row, "保存设置", width=120, height=36, command=self._save
        )
        self.save_button.pack(side="left")
        SecondaryButton(
            action_row, "恢复默认", width=110, height=36, command=self._reset
        ).pack(side="left", padx=(10, 0))
        self.state = HintLabel(action_row, "尚未修改")
        self.state.pack(side="left", padx=(12, 0))

        self.tabs = Tabs(
            box,
            values=["账号资料", "外观与语言", "通知", "通用"],
            width=820,
            height=300,
        )
        self.tabs.pack(fill="x", padx=16, pady=(8, 14))

        self._build_account(self.tabs.tab("账号资料"))
        self._build_appearance(self.tabs.tab("外观与语言"))
        self._build_notify(self.tabs.tab("通知"))
        self._build_general(self.tabs.tab("通用"))

    def _form_row(self, body: tk.Misc, label: str, *, pady: tuple[int, int] = (4, 4)):
        """一行「字段名 + 控件」，返回行容器。"""
        row = Row(body)
        row.pack(fill="x", padx=12, pady=pady)
        FieldLabel(row, label).pack(side="left", anchor="nw")
        return row

    def _build_account(self, item) -> None:
        body = item

        row = self._form_row(body, "昵称", pady=(6, 4))
        self.nickname = CTkEntry(row, placeholder="你希望大家怎么称呼你")
        self.nickname.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.nickname.set(self.settings["nickname"])

        row = self._form_row(body, "个性签名")
        self.signature = CTkEntry(row, placeholder="一句话介绍自己")
        self.signature.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.signature.set(self.settings["signature"])

        row = self._form_row(body, "生日", pady=(4, 10))
        self.birthday = DatePicker(row)
        self.birthday.pack(side="left", padx=(8, 0))
        self.birthday.set(self.settings["birthday"])

    def _build_appearance(self, item) -> None:
        body = item

        current = THEME_NAMES.get(getattr(self.app, "_theme_name", "mica"), "云母")
        row = self._form_row(body, "主题", pady=(6, 4))
        HintLabel(row, f"跟随默认：{current}").pack(side="left", padx=(8, 0))

        row = self._form_row(body, "字号")
        self.font_size = Spinner(row, start=12, to=20, increment=1, value=14, width=110)
        self.font_size.pack(side="left", padx=(8, 0))

        row = self._form_row(body, "语言", pady=(4, 10))
        self.language = DropField(row, values=LANGUAGES, width=240)
        self.language.pack(side="left", padx=(8, 0))
        self.language.set("简体中文")

    def _build_notify(self, item) -> None:
        body = item

        row = self._form_row(body, "订单状态", pady=(6, 4))
        self.notify_order = Switch(row, text="付款、发货、签收时提醒")
        self.notify_order.pack(side="left", padx=(8, 0))
        self.notify_order.set(self.settings["notify_order"])

        row = self._form_row(body, "促销推送")
        self.notify_promo = Switch(row, text="新品与限时折扣")
        self.notify_promo.pack(side="left", padx=(8, 0))
        self.notify_promo.set(self.settings["notify_promo"])

        row = self._form_row(body, "邮件摘要", pady=(4, 10))
        self.mail_digest = Check(row, "每周一封精选，不频繁")
        self.mail_digest.pack(side="left", padx=(8, 0))
        self.mail_digest.set(True)

    def _build_general(self, item) -> None:
        body = item

        row = self._form_row(body, "开机启动", pady=(6, 4))
        self.auto_start = Switch(row, text="登录系统后自动打开")
        self.auto_start.pack(side="left", padx=(8, 0))

        row = self._form_row(body, "自动更新", pady=(4, 10))
        self.auto_update = Switch(row, text="有新版本时提示下载")
        self.auto_update.pack(side="left", padx=(8, 0))
        self.auto_update.set(self.settings["auto_update"])

    # ------------------------------------------------------------ 快捷键
    def _build_shortcuts(self, area: tk.Misc) -> None:
        box = Card(area, title="快捷键")
        box.pack(fill="x", pady=(12, 0))
        HintLabel(box, "表格里的快捷键随版本调整，留作参考。").pack(
            fill="x", padx=16, pady=(10, 6)
        )
        self.shortcut_table = Table(box, ["快捷键", "说明"], row_height=34, striped=True)
        self.shortcut_table.pack(fill="x", padx=16, pady=(0, 14))
        self.shortcut_table.set_rows(SHORTCUTS)

    # ------------------------------------------------------------ 交互
    def _collect(self) -> None:
        """把界面上的值收回 self.settings。"""
        self.settings["nickname"] = self.nickname.get().strip() or "未命名"
        self.settings["signature"] = self.signature.get().strip()
        self.settings["birthday"] = self.birthday.get()
        self.settings["language"] = self.language.get()
        self.settings["font_size"] = self.font_size.get()
        self.settings["notify_order"] = self.notify_order.get()
        self.settings["notify_promo"] = self.notify_promo.get()
        self.settings["auto_update"] = self.auto_update.get()

    def _save(self) -> None:
        self._collect()
        self.app.settings = dict(self.settings)
        self.state.configure(
            text=f"已保存：{self.settings['nickname']} · {self.settings['language']}"
        )

    def _reset(self) -> None:
        self.nickname.set(DEFAULT_SETTINGS["nickname"])
        self.signature.set(DEFAULT_SETTINGS["signature"])
        self.language.set(DEFAULT_SETTINGS["language"])
        self.font_size.set(DEFAULT_SETTINGS["font_size"])
        self.notify_order.set(DEFAULT_SETTINGS["notify_order"])
        self.notify_promo.set(DEFAULT_SETTINGS["notify_promo"])
        self.auto_update.set(DEFAULT_SETTINGS["auto_update"])
        self.state.configure(text="已恢复默认，记得再保存")
