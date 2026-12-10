"""选择页：分段、开关、勾选、单选与按钮组。

command 能后配的在 ``bind_events`` 挂；``Segmented`` 只能构造时传，UI 类留钩子。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    CTkLabel,
    Card,
    Checkbox,
    FieldLabel,
    HintLabel,
    PageBase,
    PageHeader,
    RadioGroup,
    Scrollable,
    Segmented,
    SideGroup,
    Switch,
    tokens as T,
)
from code_block import code_button

#: 分段选择的候选：列表写法。
SEGMENT_VALUES = ["全部", "账号", "恢复码", "密钥"]

#: 单选组的三项。
RADIO_VALUES = ["每次询问", "总是同步", "只在本机保存"]


class ChoicesPageUI(PageBase):
    """选择页 UI：只建控件，事件留给 ChoicesPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "选择切换")
        self.header.info.configure(text="分段 / 开关 / 勾选 / 单选 / 按钮组")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "点任意选项，回显会出现在这里")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_segmented,
                self._build_switches,
                self._build_checks,
                self._build_radio,
                self._build_side_group,
            ],
        )

    def _build_segmented(self, area: tk.Misc) -> None:
        """分段选择：列表、字典与带图标三种传入方式。"""
        box = Card(area, inside_title="分段选择")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        FieldLabel(row, "分类").pack(side="left", anchor="nw")
        self.segmented = Segmented(
            row, SEGMENT_VALUES, self._on_segment, width=300
        )
        self.segmented.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        FieldLabel(row, "字典").pack(side="left", anchor="nw")
        self.mapped = Segmented(
            row, {"关": 0, "低": 8, "高": 18}, self._on_segment, width=200
        )
        self.mapped.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "图标").pack(side="left", anchor="nw")
        self.icon_segmented = Segmented(
            row,
            ["列表", "图片", "地图"],
            self._on_segment,
            images=["list", "image", "map"],
            width=300,
        )
        self.icon_segmented.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 列表写法直接给候选，字典写法是「文字 → 值」；values=[] 时不预设\n'
            '# 选中项，height=30 是紧凑版。command 收到分段控件本身，\n'
            '# 用 widget.get() 取值、widget.get_label() 取文字。\n'
            '\n'
            '# 列表：选项就是值\n'
            'segments = Segmented(row, ["全部", "账号"], on_pick, width=300)\n'
            'segments.get_label()   # 当前选中文字\n'
            '\n'
            '# 字典：get() 返回映射值，get_label() 返回文字\n'
            'mapped = Segmented(row, {"关": 0, "低": 8}, on_pick)\n'
            'mapped.get()           # → 0\n'
            'mapped.get_label()     # → "关"\n'
            '\n'
            '# 图标：images 传图标名，长度必须和 values 一致，图标在文字左边\n'
            'icons = Segmented(row, ["列表", "图片", "地图"],\n'
            '                  images=["list", "image", "map"], width=300)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_switches(self, area: tk.Misc) -> None:
        """开关：只留轨道，状态自己读 get()。"""
        box = Card(area, inside_title="开关")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 14))
        label = CTkLabel(
            row, text="启用某项设置", font=T.FONT_BODY, text_color=T.COLOR_TEXT
        )
        label.pack(side="left")
        self.toggle = Switch(row, value=True)
        self.toggle.pack(side="left", padx=(12, 0))

        code_button(
            box,
            '# 只留轨道、去掉文字，progress_color 跟随主色；command 不接收\n'
            '# 参数，状态用 get() 读，width=60 更紧凑。\n'
            '\n'
            'toggle = Switch(row, value=True)\n'
            'toggle.get()   # True / False',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_checks(self, area: tk.Misc) -> None:
        """勾选：选中后填主色并打勾。"""
        box = Card(area, inside_title="勾选框")
        box.pack(fill="x", pady=15)

        self.device_check = Checkbox(box, "记住这台设备", value=True)
        self.device_check.pack(anchor="w", padx=16, pady=(14, 8))

        self.sync_check = Checkbox(box, "启动时自动同步", text_gap=16)
        self.sync_check.pack(anchor="w", padx=16, pady=(0, 14))

        code_button(
            box,
            '# value=True 初始就勾上；get() 返回 0/1，select() / deselect()\n'
            '# 可直接改。\n'
            '\n'
            'check = Checkbox(box, "记住这台设备", value=True)\n'
            'check.get()        # 0 / 1；select() / deselect() 直接改',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_radio(self, area: tk.Misc) -> None:
        """单选组：一个控件管一组选项，读和改都走它。"""
        box = Card(area, inside_title="单选组")
        box.pack(fill="x", pady=15)

        self.radio_group = RadioGroup(
            box,
            RADIO_VALUES,
            value=RADIO_VALUES[0],
            vertical=True,
            gap=15,
            text_gap=12,
        )
        self.radio_group.pack(anchor="w", padx=16, pady=(14, 20))

        self.radio_row = RadioGroup(box, ["男", "女", "未知"], value="男", gap=24)
        self.radio_row.pack(anchor="w", padx=16, pady=(0, 14))

        code_button(
            box,
            '# 一组选项一个控件；get() / set() 直接读写。\n'
            '# vertical=True 竖排（默认横排）；gap 是选项间距，\n'
            '# text_gap 是圆圈和文字的距离。\n'
            '\n'
            'group = RadioGroup(box, ["每次询问", "总是同步"])\n'
            'group.get()        # 一组选项只用一个控件\n'
            'group.set("总是同步")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_side_group(self, area: tk.Misc) -> None:
        """按钮组：竖排主色条在左，横排主色条在底部、文字居中。"""
        box = Card(area, inside_title="按钮组（竖排 / 横排）")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.side_group = SideGroup(
            row,
            ["账号", "隐私", "通知"],
            value="账号",
            command=lambda widget: self._show(f"切到「{widget.get_label()}」"),
        )
        self.side_group.pack(side="left")

        row = box.row(2, fill="x", padx=16, pady=(0, 14))
        self.side_group_horizontal = SideGroup(
            row,
            ["账号", "隐私", "通知"],
            orientation="horizontal",
            value="账号",
            command=lambda widget: self._show(f"切到「{widget.get_label()}」"),
        )
        self.side_group_horizontal.pack(side="left")

        code_button(
            box,
            '# 选中项铺淡灰、文字提亮；主色细条标出位置：竖排在左，横排在底、\n'
            '# 文字居中。\n'
            '\n'
            '# 竖排（默认）：主色条在左侧\n'
            'SideGroup(row, ["账号", "隐私", "通知"],\n'
            '          value="账号", command=on_switch)\n'
            '\n'
            '# 横排：主色条在底部\n'
            'SideGroup(row, ["账号", "隐私", "通知"], orientation="horizontal",\n'
            '          value="账号")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 分段控件：command 只能构造时传，事件类覆写 ----
    def _on_segment(self, widget) -> None:
        """主分类 / 字典分段的切换回调：UI 类里空实现，由事件类覆写。"""


class ChoicesPage(ChoicesPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """注册开关、勾选与单选的 command。"""
        self.toggle.configure(command=self._on_toggle)
        self.device_check.configure(command=self._on_device_check)
        self.sync_check.configure(command=self._on_sync_check)
        self.radio_group.on_change = self._on_radio
        self.radio_row.on_change = self._on_radio

    def _on_toggle(self) -> None:
        """开关只回调、不带参数，状态自己读。"""
        self._show("开关已开启" if self.toggle.get() else "开关已关闭")

    def _on_device_check(self) -> None:
        """勾选框同样返回 0/1。"""
        self._show(f"勾选：{self.device_check.get()}")

    def _on_sync_check(self) -> None:
        """第二个勾选框：只说切换了。"""
        self._show("自动同步已切换")

    def _on_radio(self, value: str) -> None:
        """单选组切换：回调直接收到选中的值。"""
        self._show(f"单选：{value}")

    def _on_segment(self, widget) -> None:
        """分段切换：command 收到分段控件，字典写法同样适用。"""
        self._show(f"分段选中：{widget.get_label()}（值 {widget.get()}）")

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
