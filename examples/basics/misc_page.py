"""杂项页：分割线、内嵌标题卡片与子窗口。

按 examples 里的写法拆成「UI 类 + 事件类」：``MiscPageUI`` 只建控件，
``MiscPage`` 在构造时自动 ``bind_events()``。

进度条与区间滑块已经搬到「滑动与进度条」页；这里只留分割线、
卡片标题写法和一个轻量弹出窗口。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    CTkEntry,
    CTkLabel,
    SYSTEM_SOUNDS,
    Card,
    ChildWindow,
    FieldLabel,
    HintLabel,
    PageBase,
    PageHeader,
    PrimaryButton,
    Row,
    Scrollable,
    SecondaryButton,
    divider,
    play_system_sound,
    tokens as T,
    vertical_divider,
)
from code_block import code_button


class MiscPageUI(PageBase):
    """杂项页 UI：只建控件，事件留给 MiscPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "杂项")
        self.header.info.configure(text="分割线 / 卡片 / 子窗口")

        self.feedback = HintLabel(self, "点子窗口按钮，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_divider,
                self._build_card_inside,
                self._build_child_window,
                self._build_sound,
            ],
        )

    def _build_divider(self, area: tk.Misc) -> None:
        """分割线：实线 / 带文字 / 虚线 / 竖向。"""
        box = Card(area, inside_title="分割线")
        box.pack(fill="x", pady=15)

        divider(box, color=T.COLOR_BORDER_INPUT, pady=(14, 12))
        divider(box, text="或者", color=T.COLOR_BORDER_INPUT, pady=(6, 12))
        divider(box, dashed=True, color=T.COLOR_BORDER_INPUT, pady=(6, 12))

        row = box.row(1, fill="x", padx=16, pady=(4, 12))
        for index, text in enumerate(("左", "中", "右")):
            if index:
                vertical_divider(
                    row, height=18, padx=(12, 12), color=T.COLOR_BORDER_INPUT
                )
            CTkLabel(
                row,
                text=text,
                font=T.FONT_BODY,
                text_color=T.COLOR_TEXT,
                fg_color="transparent",
            ).pack(side="left")

        code_button(
            box,
            '# 竖向分割线就是 1px 宽的 Frame，放在同一行里隔开几块内容。\n'
            '\n'
            '# 实线：1px 横线\n'
            'divider(frame)\n'
            '\n'
            '# 带文字：线中间留出文字的位置\n'
            'divider(frame, text="或者")\n'
            '\n'
            '# 虚线：canvas 画的短线段\n'
            'divider(frame, dashed=True)\n'
            '\n'
            '# 竖向：放在同一行里隔开几块内容\n'
            'vertical_divider(row, height=18, padx=(12, 12))',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_card_inside(self, area: tk.Misc) -> None:
        """标题在卡片内部的卡片：适合整页只有一张大卡时用。"""
        box = Card(area, inside_title="内嵌标题的卡片")
        box.pack(fill="x", pady=15)

        CTkLabel(
            box,
            text="内容区从分隔线下面开始，row() 和普通卡片一样用。",
            font=T.FONT_SMALL,
            text_color=T.COLOR_MUTED,
            fg_color="transparent",
            anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 12))

        code_button(
            box,
            '# inside_title= 时标题画在卡片内部、下面带一条分隔线；\n'
            '# 不传这个参数时，标题仍然放在卡片外面。\n'
            '\n'
            '# 标题在卡片上方\n'
            'Card(area, title="账号")\n'
            '\n'
            '# 标题在卡片内部\n'
            'Card(area, inside_title="账号")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_child_window(self, area: tk.Misc) -> None:
        """子窗口：自由排版，适合编辑资料、详情这类轻量窗口。"""
        box = Card(area, inside_title="子窗口")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        FieldLabel(row, "自由排版").pack(side="left", anchor="nw")
        self.child_button = SecondaryButton(row, "打开子窗口")
        self.child_button.pack(side="left")

        code_button(
            box,
            '# ChildWindow 用系统标题栏、只给一个 body 容器，按钮、文本、输入框\n'
            '# 都自己往里放；窗口配色跟随 App 主题。\n'
            '\n'
            'win = ChildWindow(self, title="编辑资料", width=420, height=320)\n'
            'PrimaryButton(win, "保存", command=win.close).pack(padx=16, pady=16)\n'
            '# 打开；win.close() 关闭\n'
            'win.show()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_sound(self, area: tk.Misc) -> None:
        """系统音效：点一下播一个 Windows 自带提示音。"""
        box = Card(area, inside_title="系统音效")
        box.pack(fill="x", pady=15)

        CTkLabel(
            box,
            text="Windows 自带提示音，不打包音频文件；点按钮试听。",
            font=T.FONT_SMALL,
            text_color=T.COLOR_MUTED,
            fg_color="transparent",
            anchor="w",
        ).pack(fill="x", padx=16, pady=(12, 6))

        grid = box.row(1, fill="x", padx=12, pady=(0, 10))
        grid.grid_columnconfigure((0, 1, 2, 3), weight=1)
        for index, (label, name) in enumerate(SYSTEM_SOUNDS.items()):
            button = SecondaryButton(
                grid,
                label,
                command=lambda n=name, text=label: self._on_sound(n, text),
            )
            button.grid(row=index // 4, column=index % 4, sticky="ew", padx=4, pady=3)

        code_button(
            box,
            '# Windows 自带提示音，不打包音频文件；非 Windows 退回 Tk 的 bell()。\n'
            '\n'
            'play_system_sound("SystemAsterisk")   # 默认 SystemDefault\n'
            '\n'
            '# 全部别名：SYSTEM_SOUNDS 是「中文名 → 别名」，sound_names() 只有别名\n'
            'for label, name in SYSTEM_SOUNDS.items():\n'
            '    SecondaryButton(row, label, command=lambda n=name: play_system_sound(n))',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class MiscPage(MiscPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """子窗口按钮。"""
        self.child_button.configure(command=self._open_child_window)

    def _open_child_window(self) -> None:
        """子窗口：一行昵称输入框 + 取消 / 保存。"""
        win = ChildWindow(self, title="编辑资料", width=420, height=320)

        row = Row(win)
        row.pack(fill="x", padx=16, pady=(16, 14))
        FieldLabel(row, "昵称").pack(side="left", anchor="nw")
        entry = CTkEntry(row, placeholder="输入昵称")
        entry.pack(side="left", fill="x", expand=True, padx=(8, 0))

        row = Row(win)
        row.pack(fill="x", padx=16, pady=(0, 16))
        SecondaryButton(row, "取消", command=win.close).pack(side="right")
        PrimaryButton(
            row, "保存", command=lambda: self._save_child(win, entry)
        ).pack(side="right", padx=(0, 8))

        win.show()

    def _save_child(self, win: ChildWindow, entry: CTkEntry) -> None:
        """保存子窗口里的昵称并关窗。"""
        self._show(f"子窗口：{entry.get() or '（空）'}")
        win.close()

    def _on_sound(self, name: str, label: str) -> None:
        """播放系统音效并回显。"""
        play_system_sound(name)
        self._show(f"播放：{label}（{name}）")

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
