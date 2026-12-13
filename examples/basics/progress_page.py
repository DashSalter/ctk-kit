"""滑动与进度条页：可拖动进度条、区间滑块、进度条与圆环进度。"""

from __future__ import annotations

import random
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

        row = box.row(3, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "拖动·渐变").pack(side="left", anchor="nw")
        self.driver_gradient = SeekBar(
            row,
            value=0.55,
            height=6,
            width=260,
            color="#22d3ee",
            color2="#a855f7",
        )
        self.driver_gradient.pack(side="left", padx=(8, 0))

        row = box.row(4, fill="x", padx=16, pady=(0, 0))
        FieldLabel(row, "区间·渐变").pack(side="left", anchor="nw")
        self.range_gradient = RangeSlider(
            row,
            start=0,
            to=100,
            values=(15, 85),
            color="#22d3ee",
            color2="#a855f7",
        )
        self.range_gradient.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 拖动进度条的圆点、拖区间滑块的两个圆球，值都会回显到底部\n'
            'bar = SeekBar(frame, value=0.35, height=6, on_change=on_slide)\n'
            '\n'
            '# 读取 / 设置进度：取值都是 0 ~ 1，set 只重画不触发 on_change\n'
            'bar.get()\n'
            'bar.set(0.8)\n'
            '\n'
            '# 双端区间滑块，松手才回调\n'
            '# decimals=2 悬停提示显示两位小数，默认 0 只显示整数\n'
            'rng = RangeSlider(frame, start=0, to=100, values=(20, 80),\n'
            '                  command=on_range, decimals=0)\n'
            '\n'
            '# 读取 / 设置区间；notify=True 时同步触发 command\n'
            'rng.get()\n'
            'rng.set(30, 70)\n'
            'rng.set(30, 70, notify=True)\n'
            '\n'
            '# 渐变：多给一个 color2，两者都自动从左到右过渡\n'
            'SeekBar(frame, value=0.55, color="#22d3ee", color2="#a855f7")\n'
            'RangeSlider(frame, start=0, to=100, values=(15, 85),\n'
            '            color="#22d3ee", color2="#a855f7")\n'
            '\n'
            '# 运行中改颜色；color2=None 退回纯色\n'
            'rng.set_colors("#22d3ee", "#3b82f6")',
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
        self.striped = Progress(row, value=0.6, height=6, striped=True, width=260)
        self.striped.pack(side="left", padx=(8, 0))

        row = box.row(6, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "细线").pack(side="left", anchor="nw")
        self.thin = Progress(row, value=0.55, height=3, radius=0, width=260)
        self.thin.pack(side="left", padx=(8, 0))

        row = box.row(7, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "渐变").pack(side="left", anchor="nw")
        self.gradient = Progress(row, value=0.55, height=6, width=460, color2="#a78bfa")
        self.gradient.pack(side="left", padx=(8, 0))
        self.gradient_warm = Progress(
            row,
            value=0.55,
            height=6,
            width=150,
            color="#2563eb",
            color2="#ef4444",
        )
        self.gradient_warm.pack(side="left", padx=(8, 0))

        row = box.row(8, fill="x", padx=16, pady=(0, 0))
        FieldLabel(row, "测试").pack(side="left", anchor="nw")
        FlatButton(row, "随机", self._on_random_progress).pack(
            side="left", padx=(8, 0)
        )
        FlatButton(row, "增加 10%", lambda: self._on_step(0.1)).pack(
            side="left", padx=(8, 0)
        )
        FlatButton(row, "减少 10%", lambda: self._on_step(-0.1)).pack(
            side="left", padx=(8, 0)
        )

        code_button(
            box,
            '# 连续\n'
            'bar = Progress(frame, value=0.35, width=260)\n'
            '\n'
            '# 改值默认带过渡动画；animate=False 直接跳到目标\n'
            'bar.set(0.8)\n'
            'bar.set(0.2, animate=False)\n'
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
            'Progress(frame, height=3, radius=0)\n'
            '\n'
            '# 渐变：多给一个 color2，填充色自动从左到右过渡\n'
            'Progress(frame, value=0.55, height=10, color2="#a78bfa")\n'
            '\n'
            '# 运行中改颜色；color2=None 退回纯色\n'
            'bar.set_colors("#f97316", "#ef4444")\n'
            '\n'
            '# 满 100% 默认不换色；想换就传 full_color\n'
            'Progress(frame, value=1.0, full_color="#e0b050")',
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

    def _progress_bars(self) -> tuple:
        """参与测试的全部进度控件：条形 + 圆环（不确定态那条除外）。"""
        bars = [self.plain, self.stepped, self.labeled, self.striped, self.thin]
        # 渐变条同样参与「随机 / 增减」测试
        for name in ("gradient", "gradient_warm"):
            bar = getattr(self, name, None)
            if bar is not None:
                bars.append(bar)
        # 圆环卡片是分帧建的，没建好之前先跳过
        for name in ("ring", "ring_ticks", "ring_dial"):
            bar = getattr(self, name, None)
            if bar is not None:
                bars.append(bar)
        return tuple(bars)

    def _on_random_progress(self) -> None:
        """把几条进度条都设成同一个随机进度。"""
        value = random.random()
        for bar in self._progress_bars():
            bar.set(value)
        self._show(f"随机进度：{value * 100:.0f}%")

    def _on_step(self, delta: float) -> None:
        """在当前值上增减，自动夹在 0 ~ 1。"""
        for bar in self._progress_bars():
            bar.set(max(0.0, min(1.0, bar.get() + delta)))
        self._show(f"进度{'增加' if delta > 0 else '减少'} {abs(delta) * 100:.0f}%")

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
