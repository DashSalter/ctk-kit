"""杂项页：分割线、内嵌标题卡片、子窗口，以及还没单独成页的组件。

原生控件、增删改 / 树形表格、图表、分区标题、表单输入、折叠项与通知器
都在这里集中演示。进度条与区间滑块已移到「滑动与进度条」页。
"""

from __future__ import annotations

import tkinter as tk

from ctk_kit import (
    CTkCheckBox,
    CTkComboBox,
    CTkEntry,
    CTkInputDialog,
    CTkLabel,
    CTkOptionMenu,
    CTkProgressBar,
    CTkRadioButton,
    CTkScrollableFrame,
    CTkScrollbar,
    CTkSegmentedButton,
    CTkSlider,
    CTkSwitch,
    CTkTextbox,
    SYSTEM_SOUNDS,
    AccordionItem,
    BarChart,
    Card,
    ChildWindow,
    CodePanel,
    CrudTable,
    FieldLabel,
    FormEntry,
    Frame,
    HintLabel,
    LineChart,
    Notifier,
    PageBase,
    PageHeader,
    PieChart,
    PrimaryButton,
    RadarChart,
    Row,
    ScatterChart,
    Scrollable,
    SecondaryButton,
    SectionTitle,
    TreeRow,
    TreeTable,
    divider,
    play_system_sound,
    tokens as T,
    vertical_divider,
)
from ctk_kit.fonts import get_font
from code_block import code_button


class MiscPageUI(PageBase):
    """杂项页 UI：只建控件，事件留给 MiscPage。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "杂项")
        self.header.info.configure(text="分割线 / 卡片 / 子窗口 / 原生控件 / 表格 / 图表")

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
                self._build_native,
                self._build_data_views,
                self._build_charts,
                self._build_more,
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

    def _build_native(self, area: tk.Misc) -> None:
        """CustomTkinter 原生控件：勾选、开关、单选、分段、滑块等。"""
        box = Card(area, inside_title="原生控件")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 10))
        FieldLabel(row, "勾选 / 开关").pack(side="left", anchor="nw")
        CTkCheckBox(row, text="启用").pack(side="left", padx=(8, 14))
        CTkSwitch(row, text="同步").pack(side="left")

        row = box.row(2, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "单选").pack(side="left", anchor="nw")
        self._radio_var = tk.IntVar(value=0)
        for index, text in enumerate(("浅色", "深色")):
            CTkRadioButton(
                row, text=text, variable=self._radio_var, value=index
            ).pack(side="left", padx=(8 if index == 0 else 12, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "分段").pack(side="left", anchor="nw")
        CTkSegmentedButton(
            row, values=["日", "周", "月"], width=220
        ).pack(side="left", padx=(8, 0))

        row = box.row(4, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "滑块 / 进度").pack(side="left", anchor="nw")
        slider = CTkSlider(row, from_=0, to=100, width=200)
        slider.set(40)
        slider.pack(side="left", padx=(8, 16))
        progress = CTkProgressBar(row, width=180)
        progress.set(0.42)
        progress.pack(side="left")

        row = box.row(5, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "下拉 / 菜单").pack(side="left", anchor="nw")
        combo = CTkComboBox(row, values=["苹果", "香蕉", "橙子"], width=150)
        combo.set("苹果")
        combo.pack(side="left", padx=(8, 12))
        CTkOptionMenu(row, values=["列表", "网格", "紧凑"], width=130).pack(
            side="left"
        )

        row = box.row(6, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "文本框").pack(side="left", anchor="nw")
        textbox = CTkTextbox(row, width=360, height=70)
        textbox.pack(side="left", padx=(8, 0))
        textbox.insert("1.0", "原生多行文本框\n第二行文字")
        textbox.configure(state="disabled")

        row = box.row(7, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "滚动").pack(side="left", anchor="nw")
        scroller = CTkScrollableFrame(row, width=220, height=84)
        scroller.pack(side="left", padx=(8, 14))
        for index in range(1, 13):
            CTkLabel(scroller, text=f"第 {index} 行", anchor="w").pack(
                fill="x", pady=1
            )

        holder = Frame(row, fg_color=T.COLOR_INPUT, corner_radius=T.RADIUS_SMALL)
        holder.pack(side="left")
        scroll_text = tk.Text(
            holder,
            width=22,
            height=4,
            bd=0,
            highlightthickness=0,
            bg=T.COLOR_INPUT,
            fg=T.COLOR_TEXT,
            insertbackground=T.COLOR_TEXT,
            font=get_font(T.FONT_SMALL),
            padx=8,
            pady=6,
        )
        scrollbar = CTkScrollbar(holder, command=scroll_text.yview, height=78)
        scroll_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y", padx=(4, 6), pady=6)
        scroll_text.pack(side="left", fill="both", expand=True)
        scroll_text.insert("1.0", "\n".join(f"第 {i} 行" for i in range(1, 21)))
        scroll_text.configure(state="disabled")

        row = box.row(8, fill="x", padx=16, pady=(0, 14))
        FieldLabel(row, "输入弹窗").pack(side="left", anchor="nw")
        self.input_dialog_button = SecondaryButton(row, "打开原生弹窗")
        self.input_dialog_button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 这些是 CustomTkinter 原生控件，ctk-kit 原样导出。\n'
            '\n'
            'CTkCheckBox(row, text="启用").pack(side="left")\n'
            'CTkSwitch(row, text="同步").pack(side="left", padx=12)\n'
            'CTkSegmentedButton(row, values=["日", "周", "月"]).pack(side="left")\n'
            'CTkSlider(row, from_=0, to=100).pack(side="left")\n'
            '\n'
            '# 输入弹窗会阻塞到用户关窗，返回输入文字或 None\n'
            'value = CTkInputDialog(text="请输入昵称", title="输入").get_input()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_data_views(self, area: tk.Misc) -> None:
        """增删改表格与树形表格。"""
        box = Card(area, inside_title="表格：增删改与树形")
        box.pack(fill="x", pady=15)

        HintLabel(box, "右键表格行：添加 / 编辑 / 删除；列宽可拖动").pack(
            fill="x", padx=16, pady=(14, 8)
        )
        CrudTable(
            box,
            columns=[("名称", 160, "w"), ("数量", 70, "e")],
            rows=[["苹果", "3"], ["香蕉", "5"], ["橙子", "2"]],
            max_visible_rows=4,
        ).pack(fill="x", padx=16)

        HintLabel(box, "树形表格：缩进 + 展开箭头，可拖动列宽").pack(
            fill="x", padx=16, pady=(14, 8)
        )
        TreeTable(
            box,
            columns=[("名称", 320), ("大小", 90)],
            rows=[
                TreeRow(
                    "项目",
                    ["—"],
                    open=True,
                    children=[
                        TreeRow(
                            "src",
                            ["文件夹"],
                            open=True,
                            children=[
                                TreeRow("main.py", ["12 KB"]),
                                TreeRow("widgets.py", ["28 KB"]),
                                TreeRow("theme.py", ["18 KB"]),
                            ],
                        ),
                        TreeRow(
                            "tests",
                            ["文件夹"],
                            children=[TreeRow("test_ui.py", ["9 KB"])],
                        ),
                        TreeRow("README.md", ["3 KB"]),
                    ],
                )
            ],
            striped=True,
        ).pack(fill="x", padx=16, pady=(0, 14))

        code_button(
            box,
            'crud = CrudTable(box,\n'
            '    columns=[("名称", 160, "w"), ("数量", 70, "e")],\n'
            '    rows=[["苹果", "3"]],\n'
            ')\n'
            '# 右键表格：添加 / 编辑 / 删除行\n'
            '\n'
            'rows = [TreeRow("项目", ["—"], open=True, children=[\n'
            '    TreeRow("README.md", ["3 KB"]),\n'
            '])]\n'
            'tree = TreeTable(box, columns=[("名称", 320), ("大小", 90)], rows=rows)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_charts(self, area: tk.Misc) -> None:
        """五种图表：柱状、折线、饼图、雷达、散点。"""
        box = Card(area, inside_title="图表")
        box.pack(fill="x", pady=15)

        grid = Frame(box, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=(8, 14))
        grid.grid_columnconfigure((0, 1), weight=1, uniform="chart")

        charts = [
            BarChart(
                grid,
                values=[12, 20, 15, 28, 22],
                categories=["一", "二", "三", "四", "五"],
                height=190,
            ),
            LineChart(
                grid,
                series={
                    "本周": [4, 6, 5, 8, 7],
                    "上周": [3, 5, 6, 7, 6],
                },
                categories=["一", "二", "三", "四", "五"],
                smooth=True,
                area=True,
                height=190,
            ),
            PieChart(
                grid,
                values=[42, 28, 18, 12],
                labels=["桌面", "移动", "平板", "其它"],
                donut=0.55,
                height=190,
            ),
            RadarChart(
                grid,
                axes=["性能", "易用", "体积", "扩展", "稳定"],
                series={"当前": [8, 7, 9, 6, 8], "上版": [6, 6, 7, 5, 7]},
                height=210,
            ),
            ScatterChart(
                grid,
                points=[(1, 2), (2, 3.4), (3, 3.1), (4, 5.2), (5, 4.8), (6, 6.1)],
                height=190,
            ),
        ]
        for index, chart in enumerate(charts):
            chart.grid(
                row=index // 2,
                column=index % 2,
                columnspan=2 if index == len(charts) - 1 else 1,
                sticky="nsew",
                padx=6,
                pady=6,
            )

        code_button(
            box,
            'metrics = [12, 20, 15, 28, 22]\n'
            'BarChart(box, values=metrics, categories=["一", "二", "三"]).pack()\n'
            'LineChart(box, series={"本周": metrics}, smooth=True).pack()\n'
            'PieChart(box, values=[42, 28, 18, 12],\n'
            '         labels=["桌面", "移动", "平板", "其它"], donut=0.5).pack()\n'
            'RadarChart(box, axes=["性能", "易用"], series={"当前": [8, 7]}).pack()\n'
            'ScatterChart(box, points=[(1, 2), (2, 3.4), (3, 3.1)]).pack()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_more(self, area: tk.Misc) -> None:
        """分区标题、表单输入、折叠项、代码面板与通知器。"""
        box = Card(area, inside_title="分区标题 / 折叠项 / 通知器")
        box.pack(fill="x", pady=15)

        SectionTitle(box, "账号信息")
        row = box.row(1, fill="x", padx=16, pady=(0, 10))
        FieldLabel(row, "昵称").pack(side="left", anchor="nw")
        FormEntry(row, placeholder="输入昵称", width=220).pack(
            side="left", padx=(8, 0)
        )

        item = AccordionItem(
            box, title="高级选项", detail="3 项", expanded=True
        )
        item.pack(fill="x", padx=16, pady=(0, 10))
        HintLabel(item.body, "这一块是 AccordionItem 的内容区。").pack(
            anchor="w", padx=12, pady=(0, 10)
        )

        CodePanel(box, "print('你好，ctk-kit')", note="CodePanel：可折叠的只读代码块")

        row = box.row(2, fill="x", padx=16, pady=(8, 14))
        FieldLabel(row, "通知器").pack(side="left", anchor="nw")
        self.notifier = Notifier(self)
        self.notify_buttons: dict[str, tk.Misc] = {}
        for level, text in (
            ("info", "提示"),
            ("success", "成功"),
            ("warn", "警告"),
            ("error", "错误"),
        ):
            button = SecondaryButton(row, text)
            button.pack(side="left", padx=(6, 0))
            self.notify_buttons[level] = button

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
        """子窗口、原生输入弹窗与通知器按钮。"""
        self.child_button.configure(command=self._open_child_window)
        self.input_dialog_button.configure(command=self._open_input_dialog)
        for level, button in self.notify_buttons.items():
            button.configure(command=lambda lv=level: self._show_notice(lv))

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

    def _open_input_dialog(self) -> None:
        """打开原生输入弹窗；关掉后把输入内容回显出来。"""
        dialog = CTkInputDialog(text="请输入昵称", title="原生输入弹窗")
        value = dialog.get_input()
        self._show(f"原生输入弹窗：{value or '（取消）'}")

    def _show_notice(self, level: str) -> None:
        """用 Notifier 弹一条提示，并在底部回显。"""
        self.notifier.show(f"这是一条 {level} 提示", level=level)
        self._show(f"通知器：已弹出 {level} 提示")

    def _on_sound(self, name: str, label: str) -> None:
        """播放系统音效并回显。"""
        play_system_sound(name)
        self._show(f"播放：{label}（{name}）")

    def _show(self, text: str) -> None:
        """把交互结果写回底部回显条。"""
        self.feedback.configure(text=text)
