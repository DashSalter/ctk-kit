"""提示页：窗口顶部 / 底部的浮层提示，级别、形态与位置。

与 ``button_page.py`` / ``dialog_page.py`` 一样拆成「UI 类 + 事件类」：
``NotifyPageUI`` 只建控件，``NotifyPage`` 在构造时自动 ``bind_events()``。
提示统一走 ``self.app.notify(...)``——``App`` 自带提示层（``self.notifier``），
页面里不用自己建 ``Notifier``，切页时提示也不会被页面带走。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    CTkEntry,
    Card,
    DangerButton,
    HintLabel,
    PageBase,
    PageHeader,
    PrimaryButton,
    Scrollable,
    SecondaryButton,
    SoftButton,
    Tooltip,
)
from code_block import code_button

#: 级别与中文名：按钮文字和提示内容共用一份，避免两边写岔。
LEVEL_LABELS = {
    "info": "信息",
    "success": "成功",
    "warn": "警告",
    "error": "错误",
}


class NotifyPageUI(PageBase):
    """提示页 UI：只建控件，事件留给 NotifyPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "提示")
        self.header.info.configure(text="级别 / 形态 / 位置 / 堆叠 / 悬浮提示")

        self.feedback = HintLabel(self, "点按钮，提示会浮在窗口边缘")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_level,
                self._build_style,
                self._build_position,
                self._build_stack,
                self._build_tooltip,
            ],
        )

    def _build_level(self, area: tk.Misc) -> None:
        """级别：四种状态色。"""
        box = Card(area, inside_title="级别")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.level_buttons = {}
        for level, label in LEVEL_LABELS.items():
            button = SecondaryButton(row, label)
            button.pack(side="left", padx=(0, 8))
            self.level_buttons[level] = button

        code_button(
            box,
            '# 级别只改颜色，取 tokens.STATUS_COLORS；窄条形态 2.6 秒后自动消失。\n'
            '# 用在保存成功、加载失败这类过程提示\n'
            '\n'
            '# level：info / success / warn / error\n'
            'app.notify("保存成功", level="success")\n'
            '\n'
            '# 同一写法换级别，颜色跟着变\n'
            'app.notify("连接失败，请重试", level="error")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_style(self, area: tk.Misc) -> None:
        """形态：窄条 pill 与卡片 card。"""
        box = Card(area, inside_title="形态")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.pill_button = SecondaryButton(row, "窄条")
        self.card_button = SecondaryButton(row, "卡片")
        self.pill_button.pack(side="left")
        self.card_button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 窄条不打断操作；卡片更醒目，需要用户看一眼。\n'
            '\n'
            '# pill：窄条，2.6 秒自动消失，适合「已复制」这类过程提示\n'
            'app.notify("已复制到剪贴板", style="pill")\n'
            '\n'
            '# card：卡片，带图标、标题和关闭按钮，适合错误、警告\n'
            'app.notify("云备份失败", title="云备份失败", level="error", style="card")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_position(self, area: tk.Misc) -> None:
        """位置：贴窗口顶部还是底部。"""
        box = Card(area, inside_title="位置")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.top_button = SecondaryButton(row, "顶部")
        self.bottom_button = SecondaryButton(row, "底部")
        self.top_button.pack(side="left")
        self.bottom_button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 距窗口边缘 16px，窗口缩放时跟着走\n'
            '\n'
            '# 顶部\n'
            'app.notify("贴在窗口顶部", position="top")\n'
            '\n'
            '# 底部\n'
            'app.notify("贴在窗口底部", position="bottom")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_stack(self, area: tk.Misc) -> None:
        """堆叠与常驻：连发、常驻卡片、一次清空。"""
        box = Card(area, inside_title="堆叠与常驻")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.burst_button = SecondaryButton(row, "连发三条")
        self.sticky_button = SecondaryButton(row, "常驻卡片")
        self.clear_button = DangerButton(row, "全部关掉")
        for index, button in enumerate(
            (self.burst_button, self.sticky_button, self.clear_button)
        ):
            button.pack(side="left", padx=(0 if index == 0 else 8, 0))

        code_button(
            box,
            '# duration=0 的卡片不会自动消失，适合「正在导出」这类进行中的状态。\n'
            '# 同一位置最多同时 3 条，超出时最旧的先关\n'
            '\n'
            '# 常驻，手动关\n'
            'app.notify("正在导出…", style="card", duration=0)\n'
            '\n'
            '# 一次关掉全部\n'
            'app.notifier.clear()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_tooltip(self, area: tk.Misc) -> None:
        """悬浮提示：按钮和输入框挂一行说明。"""
        box = Card(area, inside_title="悬浮提示")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.save_button = PrimaryButton(row, "保存")
        self.delay_button = SoftButton(row, "延迟 300ms")
        self.save_button.pack(side="left")
        self.delay_button.pack(side="left", padx=(8, 0))

        self.tip_entry = CTkEntry(row, placeholder="输入几个字，再悬停")
        self.tip_entry.pack(side="left", fill="x", expand=True, padx=(8, 0))

        self.edge_button = SoftButton(row, "靠右边缘")
        self.edge_button.pack(side="right", padx=(8, 0))

        code_button(
            box,
            '# 靠右边缘悬停时，提示会翻到左边，不会被窗口裁掉。\n'
            '# 默认停 0.5 秒弹出；文字可以传函数，每次悬停重新算\n'
            '\n'
            '# 固定文案\n'
            'Tooltip(save_button, "保存当前草稿")\n'
            '\n'
            '# 函数文案 + 自定义延迟\n'
            'Tooltip(entry, lambda: f"当前长度 {len(entry.get())}", delay=300)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class NotifyPage(NotifyPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """必须实现：注册按钮和事件。"""
        for level, button in self.level_buttons.items():
            button.configure(command=lambda lv=level: self._pop_level(lv))

        self.pill_button.configure(
            command=lambda: self._pop(
                "已复制到剪贴板", style="pill", level="success"
            )
        )
        self.card_button.configure(
            command=lambda: self._pop(
                "连接超时，请检查网络后重试",
                title="云备份失败",
                level="error",
                style="card",
            )
        )

        self.top_button.configure(
            command=lambda: self._pop("贴在窗口顶部", position="top")
        )
        self.bottom_button.configure(
            command=lambda: self._pop("贴在窗口底部", position="bottom")
        )

        self.burst_button.configure(command=self._burst)
        self.sticky_button.configure(command=self._sticky)
        self.clear_button.configure(command=self._clear)

        self.tips = [
            Tooltip(self.save_button, "保存当前草稿"),
            Tooltip(self.delay_button, "延迟 0.3 秒才弹出", delay=300),
            Tooltip(
                self.tip_entry,
                lambda: f"当前输入了 {len(self.tip_entry.get())} 个字符",
                delay=200,
            ),
            Tooltip(self.edge_button, "窗口贴边时提示会翻到左边或上方"),
        ]

    def _pop_level(self, level: str) -> None:
        """按级别弹一条窄条提示。"""
        self._pop(f"这是一条{LEVEL_LABELS[level]}提示", level=level)

    def _pop(self, message: str, **kwargs) -> None:
        """弹提示（走 App 自带的提示层），并把参数写回底部回显。"""
        self.app.notify(message, **kwargs)
        where = "顶部" if kwargs.get("position", "top") == "top" else "底部"
        shape = "卡片" if kwargs.get("style", "pill") == "card" else "窄条"
        self._echo(f"{where} · {shape} · 已弹出：{message}")

    def _burst(self) -> None:
        """连发三条，演示同一位置的堆叠与数量上限。"""
        for delay, text in ((0, "第一条"), (160, "第二条"), (320, "第三条")):
            self.after(delay, lambda t=text: self._pop(f"{t}：同一位置向下堆叠"))
        self._echo("连发三条；超出 max_visible（默认 3）时最旧的先关掉")

    def _sticky(self) -> None:
        """常驻卡片：duration=0，需要手动关闭。"""
        self._pop(
            "这条不会自动消失，点右上角 ✕ 或下面的「全部关掉」",
            title="需要手动确认",
            level="warn",
            style="card",
            duration=0,
        )

    def _clear(self) -> None:
        """一次关掉全部提示。"""
        self.app.notifier.clear()
        self._echo("已关掉所有提示")

    def _echo(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
