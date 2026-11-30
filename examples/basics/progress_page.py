"""滑动与进度条页：可拖动进度条、区间滑块、普通进度条与圆环进度。

原来分散在「杂项」和「组件」两页：可拖动的进度条和圆环进度搬自杂项，
区间滑块搬自组件。这里按用途分开——滑动条一张卡，展示型进度条一张卡，
圆环进度单独一张卡。

按示例站的写法拆成「UI 类 + 事件类」：``ProgressPageUI`` 只建控件，
``ProgressPage`` 在构造时自动 ``bind_events()``。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    Card,
    FieldLabel,
    FlatButton,
    HintLabel,
    PageBase,
    PageHeader,
    Progress,
    RangeSlider,
    RingProgress,
    Scrollable,
    SeekBar,
)
from code_block import code_button


class ProgressPageUI(PageBase):
    """滑动与进度条页 UI：只建控件，事件留给 ProgressPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "滑动与进度条")
        self.header.info.configure(text="滑动条 / 进度条 / 圆环")

        self.feedback = HintLabel(self, "拖动滑块或点按钮，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_sliders,
                self._build_progress,
                self._build_ring,
            ],
        )

    def _build_sliders(self, area: tk.Misc) -> None:
        """滑动条：可拖动的进度条 + 区间滑块。"""
        box = Card(area, inside_title="滑动条")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "拖动").pack(side="left", anchor="nw")
        self.driver = SeekBar(
            row,
            value=0.35,
            height=6,
            width=260,
            on_change=self._on_slide,
        )
        self.driver.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "区间").pack(side="left", anchor="nw")
        self.range = RangeSlider(
            row,
            start=0,
            to=100,
            values=(20, 80),
            command=self._on_range,
        )
        self.range.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 拖动进度条的圆点、拖区间滑块的两个圆球，值都会回显到底部\n'
            'SeekBar(frame, value=0.35, height=6, on_change=on_slide)\n'
            '\n'
            '# 双端区间滑块，松手才回调\n'
            'RangeSlider(frame, start=0, to=100, values=(20, 80), command=on_range)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_progress(self, area: tk.Misc) -> None:
        """进度条：连续 / 分格 / 百分比 / 不确定态 / 条纹 / 细线。"""
        box = Card(area, inside_title="进度条")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "连续").pack(side="left", anchor="nw")
        self.plain = Progress(row, value=0.35, width=260)
        self.plain.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "分格").pack(side="left", anchor="nw")
        self.stepped = Progress(row, value=0.6, steps=5, height=10, width=260)
        self.stepped.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "带文字").pack(side="left", anchor="nw")
        self.labeled = Progress(
            row, value=0.45, height=10, show_text=True, width=260
        )
        self.labeled.pack(side="left", padx=(8, 0))

        busy_row = box.row(4, fill="x", padx=16, pady=(0, 8))
        FieldLabel(busy_row, "不确定").pack(side="left", anchor="nw")
        self.busy = Progress(busy_row, value=0.3, width=260)
        self.busy_button = FlatButton(busy_row, "播放", self._on_busy_toggle)
        self.busy.pack(side="left", padx=(8, 0))
        self.busy_button.pack(side="left", padx=(12, 0))

        row = box.row(5, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "条纹").pack(side="left", anchor="nw")
        self.striped = Progress(row, value=0.6, height=12, striped=True, width=260)
        self.striped.pack(side="left", padx=(8, 0))

        row = box.row(6, fill="x", padx=16, pady=(0, 0))
        FieldLabel(row, "细线").pack(side="left", anchor="nw")
        self.thin = Progress(row, value=0.55, height=3, radius=0, width=260)
        self.thin.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 连续\n'
            'Progress(frame, value=0.35, width=260)\n'
            '\n'
            '# 分格：steps\n'
            'Progress(frame, steps=5, value=0.6, height=10)\n'
            '\n'
            '# 右侧显示百分比：show_text\n'
            'Progress(frame, value=0.45, show_text=True)\n'
            '\n'
            '# 「播放」按钮切换不确定态（start_indeterminate / stop_indeterminate）\n'
            '\n'
            '# 条纹：striped\n'
            'Progress(frame, value=0.6, striped=True, height=12)\n'
            '\n'
            '# 细线：height=3, radius=0\n'
            'Progress(frame, height=3, radius=0)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_ring(self, area: tk.Misc) -> None:
        """圆环进度：普通圆环、带刻度、纯刻度圈。"""
        box = Card(area, inside_title="圆环进度")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.ring = RingProgress(row, value=0.35, size=140)
        self.ring_ticks = RingProgress(
            row, value=0.65, size=160, thickness=8, ticks=24
        )
        self.ring_dial = RingProgress(
            row, value=0.72, size=160, tick_len=10, ticks=40, ring=False
        )
        self.ring.pack(side="left")
        self.ring_ticks.pack(side="left", padx=(28, 0))
        self.ring_dial.pack(side="left", padx=(28, 0))

        code_button(
            box,
            '# 普通圆环\n'
            'RingProgress(frame, value=0.35, size=140)\n'
            '\n'
            '# ticks>0 时环外多一圈刻度，走过的刻度用主色\n'
            'RingProgress(frame, value=0.65, size=160, ticks=24)\n'
            '\n'
            '# ring=False 只留刻度（纯刻度圈）\n'
            'RingProgress(frame, value=0.72, size=160, ticks=40, ring=False)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


class ProgressPage(ProgressPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """拖动和按钮的回调已在构造时挂好，这里不需要额外绑定。"""

    def _on_slide(self, value: float) -> None:
        """拖动可拖动的进度条。"""
        self._show(f"拖动进度：{value * 100:.0f}%")

    def _on_range(self, low: float, high: float) -> None:
        """区间滑块松手。"""
        self._show(f"区间 {low:g} – {high:g}，松手才回调")

    def _on_busy_toggle(self) -> None:
        """切换不确定态动画，并更新按钮文字。"""
        if self.busy.animating:
            self.busy.stop_indeterminate()
            self.busy_button.configure(text="播放")
            self._show("不确定态：已停止")
        else:
            self.busy.start_indeterminate()
            self.busy_button.configure(text="停止")
            self._show("不确定态：动画中")

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
