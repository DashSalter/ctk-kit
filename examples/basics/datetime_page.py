"""时间日期页：月视图、日期选择、时间输入框、三列滚轮。"""

from __future__ import annotations

import datetime as dt
import tkinter as tk

from ctk_kit import (
    Calendar,
    Card,
    DatePicker,
    HintLabel,
    PageBase,
    PageHeader,
    Scrollable,
    TimeField,
    TimePicker,
)
from code_block import code_button


class TimeDatePage(PageBase):
    """时间日期页：四张卡片，前两张同步建，时间相关随后补上。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "时间日期")
        self.header.info.configure(text="月视图、日期选择、时间输入框、时分秒滚轮")

        self.feedback = HintLabel(self, "翻月、点日期、点时间框试试")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self._build_cards(area)

    def _build_cards(self, area: tk.Misc) -> None:
        """按顺序建四张卡片。"""
        self.build_cards(
            area,
            [
                self._build_calendar,
                self._build_date_picker,
                self._build_time_field,
                self._build_time_wheel,
            ],
        )

    def _build_calendar(self, area: tk.Misc) -> None:
        """月视图。"""
        box = Card(area, inside_title="月视图")
        box.pack(fill="x", pady=15)

        self.calendar = Calendar(box, value=dt.date(2026, 11, 3), command=self._on_date)
        self.calendar.pack(padx=16, pady=(14, 14), side="left")

        code_button(
            box,
            """# 周一开头、前后月补位；固定 6 行，翻月时高度不变。

Calendar(box, value=dt.date(2026, 11, 3), command=on_date)

# 翻月
calendar.prev_month()
calendar.next_month()""",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_date_picker(self, area: tk.Misc) -> None:
        """日期选择框。"""
        box = Card(area, inside_title="日期选择")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.picker = DatePicker(
            row, value=dt.date(2000, 10, 15), command=self._on_picked
        )
        self.picker.pack(side="left")

        self.date_hint = HintLabel(box, "还没有选日期")
        self.date_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            """# 三段可以直接键入，回车或失焦时生效；点右侧三角形弹出月视图，
# 选完写回，点弹层外面关闭。

DatePicker(box, value=dt.date(2000, 10, 15), command=on_pick)""",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_time_field(self, area: tk.Misc) -> None:
        """时间输入框 + 弹层。"""
        box = Card(area, inside_title="时间输入框")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.time_field = TimeField(
            row, value=dt.time(0, 0, 0), command=self._on_time
        )
        self.time_field.pack(side="left")

        self.time_hint = HintLabel(box, "00:00:00")
        self.time_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            """# 三段可以直接键入，回车或失焦时生效；点右侧三角形弹出滚轮，
# 滚到哪个数字就更新到哪个，没有确定键。

TimeField(box, value=dt.time(0, 0, 0), command=on_time)""",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_time_wheel(self, area: tk.Misc) -> None:
        """直接嵌在页面上的三列滚轮。"""
        box = Card(area, inside_title="三列滚轮")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.time = TimePicker(
            row, value=dt.time(9, 30, 0), command=self._on_wheel
        )
        self.time.pack(side="left")

        self.wheel_hint = HintLabel(box, "09:30:00")
        self.wheel_hint.pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            """# 不套输入框时可以直接摆出来：鼠标滚轮或点上下两行。

TimePicker(box, value=dt.time(9, 30, 0), command=on_wheel)""",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 事件 ----
    def _on_date(self, value: dt.date) -> None:
        self.feedback.configure(text=f"日历选中 {value.isoformat()}")

    def _on_picked(self, value: dt.date) -> None:
        self.date_hint.configure(text=f"选中了 {value.isoformat()}")
        self.feedback.configure(text=f"日期选择 {value.isoformat()}")

    def _on_time(self, value: dt.time) -> None:
        self.time_hint.configure(text=value.strftime("%H:%M:%S"))
        self.feedback.configure(text=f"时间确定 {value.strftime('%H:%M:%S')}")

    def _on_wheel(self, value: dt.time) -> None:
        self.wheel_hint.configure(text=value.strftime("%H:%M:%S"))
        self.feedback.configure(text=f"滚轮滚到 {value.strftime('%H:%M:%S')}")
