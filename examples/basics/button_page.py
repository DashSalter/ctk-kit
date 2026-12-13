"""按钮页：常用按钮写法，以及可右键改参数 / 执行方法的参数表与方法表。

页面拆成「UI 类 + 事件类」，事件类在构造时自动 bind_events()。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any

from ctk_kit import ctk

from ctk_kit import (
    Card,
    ColorDialog,
    DangerButton,
    FlatButton,
    Frame,
    IconButton,
    Label,
    LinkButton,
    OutlineButton,
    PageBase,
    PageHeader,
    PrimaryButton,
    Prompt,
    Scrollable,
    SecondaryButton,
    SoftButton,
    SplitButton,
    Switch,
    Table,
    attach_menu,
    color_of,
    notify,
    tokens as T,
)
from code_block import code_button

#: 参数表：``(参数名, 类型, 说明)``；改值时按类型给不同的编辑器。
PARAM_SPECS = [
    ("text", "str", "按钮文字"),
    ("width", "int", "宽度（像素）"),
    ("height", "int", "高度（像素）"),
    ("radius", "int", "圆角半径"),
    ("fg_color", "color", "底色"),
    ("text_color", "color", "文字颜色"),
    ("border_width", "int", "描边宽度"),
    ("border_color", "color", "描边颜色"),
    ("command", "func", "点击回调；用方法表 set_command 换"),
    ("enabled", "bool", "是否可用"),
]

#: 方法表：``(调用写法, 说明)``；执行时需要参数的会在右键后弹输入框。
METHOD_SPECS = [
    ("disable()", "置灰、点不动"),
    ("enable()", "恢复可用"),
    ("toggle_enabled()", "切换可用 / 禁用"),
    ("click()", "以编程方式点一下"),
    ("set_text(…)", "改按钮文字"),
    ("set_width(…)", "改宽度"),
    ("set_height(…)", "改高度"),
    ("set_command(…)", "换点击回调"),
    ("on_click(…)", "绑定单击事件"),
    ("on_double_click(…)", "绑定双击事件"),
    ("on_right_click(…)", "绑定右键事件"),
    ("get_text()", "读文字，结果写回底部"),
]


class ButtonPageUI(PageBase):
    """按钮页 UI：只写界面，不绑事件。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "按钮")
        self.header.info.configure(text="常用写法 + 可右键改参数 / 执行方法")

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_common,
                self._build_outline,
                self._build_links,
                self._build_icons,
                self._build_icon_buttons,
                self._build_split,
                self._build_favorite,
                self._build_playground,
            ],
        )

    # ---- 常用写法 ----
    def _build_common(self, area: tk.Misc) -> None:
        """基础与微型按钮：一张卡看完常用写法。"""
        box = Card(area, inside_title="按钮样式")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.basic_buttons = [
            PrimaryButton(row, "保存"),
            SecondaryButton(row, "取消"),
            DangerButton(row, "删除"),
            OutlineButton(row, "描边"),
        ]
        for button in self.basic_buttons:
            button.pack(side="left", padx=(0, 8))

        self.flat = FlatButton(row, "复制")
        self.soft = SoftButton(row, "收起")
        for button in (self.flat, self.soft):
            button.pack(side="left", padx=(0, 8))

        code_button(
            box,
            '# 主按钮：保存、搜索、提交\n'
            'PrimaryButton(frame, "保存")\n'
            '\n'
            '# 次要：取消、返回；细边加 border_width=1\n'
            'SecondaryButton(frame, "取消")\n'
            '\n'
            '# 危险：删除、清空\n'
            'DangerButton(frame, "删除")\n'
            '\n'
            '# 描边：accent / neutral / danger\n'
            'OutlineButton(frame, "描边", tone="accent")\n'
            '\n'
            '# 纯文字：工具栏、行内链接\n'
            'FlatButton(frame, "复制")\n'
            '\n'
            '# 浅底：一排并列的次级操作\n'
            'SoftButton(frame, "收起")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 描边按钮 ----
    def _build_outline(self, area: tk.Misc) -> None:
        """描边按钮：三档 tone，加一个 toggle 常亮。"""
        box = Card(area, inside_title="描边按钮")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.outline_tones = [
            OutlineButton(row, "主色", tone="accent"),
            OutlineButton(row, "中性", tone="neutral"),
            OutlineButton(row, "危险", tone="danger"),
        ]
        for button in self.outline_tones:
            button.pack(side="left", padx=(0, 8))
        self.toggle_outline = OutlineButton(row, "切换高亮", toggle=True)
        self.toggle_outline.pack(side="left")
        code_button(
            box,
            '# 空心底 + 1px 描边；tone 只能是 accent / neutral / danger\n'
            '# toggle=True 时点击保持高亮，再点取消\n'
            '\n'
            '# 主色描边\n'
            'OutlineButton(frame, "主色", tone="accent")\n'
            '\n'
            '# 灰色描边\n'
            'OutlineButton(frame, "中性", tone="neutral")\n'
            '\n'
            '# 红色描边\n'
            'OutlineButton(frame, "危险", tone="danger")\n'
            '\n'
            '# 点一下常亮，再点取消\n'
            'OutlineButton(frame, "切换高亮", toggle=True)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


    # ---- 文字链接 ----
    def _build_links(self, area: tk.Misc) -> None:
        """无底色的文字链接。"""
        box = Card(area, inside_title="文字链接")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.link_buttons = [
            LinkButton(row, "查看详情"),
            LinkButton(row, "主色链接", tone="accent"),
            LinkButton(row, "忘记密码？", tone="neutral"),
            LinkButton(row, "删除账号", tone="danger"),
            LinkButton(row, "无悬停底色", hover=False),
        ]
        for button in self.link_buttons:
            button.pack(side="left", padx=(0, 16))
        code_button(
            box,
            '# 默认正文色，悬停出现浅底\n'
            'LinkButton(frame, "查看详情")\n'
            '\n'
            '# 主色链接\n'
            'LinkButton(frame, "主色链接", tone="accent")\n'
            '\n'
            '# 灰色链接\n'
            'LinkButton(frame, "忘记密码？", tone="neutral")\n'
            '\n'
            '# 红色链接\n'
            'LinkButton(frame, "删除账号", tone="danger")\n'
            '\n'
            '# 悬停也不变色\n'
            'LinkButton(frame, "无悬停底色", hover=False)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 图标按钮 ----
    def _build_icons(self, area: tk.Misc) -> None:
        """带图标的按钮：图标在左 / 在右。"""
        box = Card(area, inside_title="带图标的按钮")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.icon_left = PrimaryButton(
            row, "下载", width=110, icon="download", icon_side="left"
        )
        self.icon_right = SecondaryButton(
            row, "分享", width=96, icon="share", icon_side="right"
        )
        for button in (self.icon_left, self.icon_right):
            button.pack(side="left", padx=(0, 8))
        code_button(
            box,
            '# 图标在左\n'
            'PrimaryButton(frame, "下载", width=110, icon="download", icon_side="left")\n'
            '\n'
            '# 图标在右\n'
            'SecondaryButton(frame, "分享", width=96, icon="share", icon_side="right")\n'
            '\n'
            '# 换图标，不用 configure\n'
            'btn.set_icon("copy", size=15, side="right")\n'
            '\n'
            '# 只换位置\n'
            'btn.set_icon_side("left")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_icon_buttons(self, area: tk.Misc) -> None:
        """纯图标按钮：没有文字，只有图形。"""
        box = Card(area, inside_title="纯图标按钮")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.icon_buttons = [
            IconButton(row, "heart"),
            IconButton(row, "copy"),
            IconButton(row, "setting"),
            IconButton(row, "delete", tone="danger"),
        ]
        for button in self.icon_buttons:
            button.pack(side="left", padx=(0, 8))

        # 收藏 / 取消：同一个按钮换图标
        self.favorite_on = False
        self.favorite = IconButton(row, "heart", size=32, icon_size=18)
        self.favorite.pack(side="left", padx=(8, 0))
        code_button(
            box,
            '# 纯图标按钮，无底色\n'
            'IconButton(frame, "heart")\n'
            '\n'
            '# 危险色悬停\n'
            'IconButton(frame, "delete", tone="danger")\n'
            '\n'
            '# 收藏 / 取消：同一个按钮换图标\n'
            'fav = IconButton(frame, "heart", size=32, icon_size=18)\n'
            'fav.set_icon("heart2", size=18)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")


    # ---- 复合按钮 ----
    def _build_split(self, area: tk.Misc) -> None:
        """复合按钮：左半边是主操作，右半边是展开箭头，中间一条竖线。"""
        box = Card(area, inside_title="复合按钮")
        box.pack(fill="x", pady=15)

        menu = [
            ("另存为", lambda: self._show("选择了「另存为」")),
            ("导出", lambda: self._show("选择了「导出」")),
            "-",
            ("删除", lambda: self._show("选择了「删除」"), "delete"),
        ]

        # 第一行：默认主色
        row = box.row(1)
        self.split_save = SplitButton(
            row,
            "保存",
            lambda: self._show("点了「保存」"),
            items=menu,
        )
        self.split_save.pack(side="left", padx=(0, 8))

        # 第二行：换成次要按钮那样的非主色底，以及危险色
        row = box.row(2)
        self.split_secondary = SplitButton(
            row,
            "保存",
            lambda: self._show("点了「保存」（次要）"),
            items=menu,
            variant="secondary",
        )
        self.split_danger = SplitButton(
            row,
            "删除",
            lambda: self._show("点了「删除」"),
            items=[
                ("撤销删除", lambda: self._show("撤销删除")),
                "-",
                ("彻底删除", lambda: self._show("彻底删除"), "delete"),
            ],
            variant="danger",
        )
        for button in (self.split_secondary, self.split_danger):
            button.pack(side="left", padx=(0, 8))


        code_button(
            box,
            'from ctk_kit import SplitButton\n'
            '\n'
            '# variant 可选 primary（默认）/ secondary / danger\n'
            'split = SplitButton(\n'
            '    frame, "保存", save,\n'
            '    items=[("另存为", save_as), "-", ("删除", remove, "delete")],\n'
            '    ratio=0.7,             # 主按钮占 70%\n'
            '    variant="secondary",   # 换成非主色底\n'
            ')\n'
            'split.pack(side="left")\n'
            '\n'
            '# 运行时改样式名 / 大小 / 占比\n'
            'split.set_variant("danger")\n'
            'split.set_size(210, 44)\n'
            'split.set_ratio(0.5)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 收藏按钮 ----
    def _build_favorite(self, area: tk.Misc) -> None:
        """收藏按钮：点一下进入运行态，跑完变实心爱心 + 已收藏。"""
        box = Card(area, inside_title="收藏按钮（点击后转圈）")
        box.pack(fill="x", pady=15)

        row = box.row(1)
        self.favorite_collected = False
        self.favorite_button = SecondaryButton(
            row, "收藏", width=104, icon="heart", icon_size=15
        )
        self.favorite_button.pack(side="left", padx=(0, 8))
        code_button(
            box,
            '# 收藏按钮：图标 + 文字\n'
            'fav = SecondaryButton(frame, "收藏", width=104, icon="heart")\n'
            '\n'
            '# 进入运行态：文字和图标都藏起来，中间转圈，按钮点不动\n'
            'fav.set_loading()\n'
            '\n'
            '# 跑完退出运行态，换成实心爱心和「已收藏」\n'
            'fav.set_loading(False, text="已收藏")\n'
            'fav.set_icon("heart2", size=15)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ---- 参数 / 方法 ----
    def _build_playground(self, area: tk.Misc) -> None:
        """一个预览按钮 + 参数表 + 方法表；两张表都挂了右键菜单。"""
        box = Card(area, inside_title="按钮参数与方法（右键表格操作）")
        box.pack(fill="x", pady=15)

        self._defaults = {
            "text": "预览按钮",
            "width": 120,
            "height": 38,
            "radius": 9,
            "fg_color": color_of(T.COLOR_ACCENT),
            "text_color": color_of(T.COLOR_ACCENT_TEXT),
            "border_width": 0,
            "border_color": color_of(T.COLOR_ACCENT),
            "command": "已设置",
            "enabled": True,
        }
        self._params = dict(self._defaults)

        row = box.row(1)
        self.play_button = PrimaryButton(
            row,
            self._params["text"],
            command=lambda: self._show("点了预览按钮"),
        )
        self.play_button.pack(side="left")

        table_row = box.row(2, pady=(6, 4))
        table_row.grid_columnconfigure(0, weight=1, uniform="tables")
        table_row.grid_columnconfigure(1, weight=1, uniform="tables")

        self.param_table = Table(
            table_row,
            columns=[("参数", 108), ("类型", 60), ("当前值", 80), ("说明", None)],
            row_height=30,
            header_height=30,
            max_visible_rows=len(PARAM_SPECS),
            striped=False,
        )
        self.param_table.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        self.method_table = Table(
            table_row,
            columns=[("方法", 140), ("说明", None)],
            row_height=30,
            header_height=30,
            max_visible_rows=len(METHOD_SPECS),
            striped=False,
        )
        self.method_table.grid(row=0, column=1, sticky="nsew", padx=(8, 0))

        attach_menu(self.param_table, deep=True, before_show=self._param_menu)
        attach_menu(self.method_table, deep=True, before_show=self._method_menu)

        self._refresh_tables()

        code_button(
            box,
            '# 右键参数行改值：颜色弹出取色面板，布尔值用开关，数字 / 文字用输入框\n'
            '# command 是回调，用方法表 set_command 换；右键方法行直接执行\n'
            '\n'
            '# 参数表和方法表都挂右键菜单\n'
            'attach_menu(param_table, deep=True, before_show=param_menu)\n'
            'attach_menu(method_table, deep=True, before_show=method_menu)\n'
            '\n'
            '# 参数行：改 text / width / height / radius / 颜色 / 开关\n'
            '# 方法行：直接执行 disable()、set_width(…)、set_command(…) 等\n'
            '# before_show 每次弹出前重建菜单，菜单项跟着当前行变化',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _refresh_tables(self) -> None:
        """把当前参数值和方法列表写回两张表。"""
        self.param_table.set_rows(
            [
                [name, kind, str(self._params[name]), desc]
                for name, kind, desc in PARAM_SPECS
            ]
        )
        self.method_table.set_rows([[name, desc] for name, desc in METHOD_SPECS])

    def _param_menu(self, menu: Any, event: tk.Event) -> None:
        """参数表右键：落在某一行就只给这一行的修改项。"""
        menu.clear()
        area, row, _column = self.param_table.area_at(event)
        if area == "cell" and row is not None:
            name = PARAM_SPECS[row][0]
            menu.add_command(f"修改 {name}…", lambda _source: self._edit_param(row))
        else:
            menu.add_command("全部恢复默认", lambda _source: self._reset_params())

    def _method_menu(self, menu: Any, event: tk.Event) -> None:
        """方法表右键：落在某一行就执行这一行。"""
        menu.clear()
        area, row, _column = self.method_table.area_at(event)
        if area == "cell" and row is not None:
            name = METHOD_SPECS[row][0]
            menu.add_command(f"执行 {name}", lambda _source: self._run_method(row))
        else:
            menu.add_command("右键某一行执行方法", None)

    def _edit_param(self, index: int) -> None:
        """按参数类型打开对应编辑器，写回预览按钮并刷新表格。"""
        name, kind, desc = PARAM_SPECS[index]
        current = self._params[name]
        if kind == "func":
            self._show(f"{name} 是回调函数，用方法表的 set_command(…) 修改")
            return
        if kind == "color":
            value = ColorDialog(
                self.winfo_toplevel(), value=str(current)
            ).show()
        elif kind == "bool":
            value = self._ask_bool(
                f"修改参数 {name}",
                bool(current),
                f"类型：bool    当前值：{current}\n说明：{desc}",
            )
        else:
            value = Prompt(
                self.winfo_toplevel(),
                f"修改参数：{name}",
                title="修改参数",
                detail=f"类型：{kind}    当前值：{current}\n说明：{desc}",
                value=str(current),
            )
            if value is not None and kind == "int":
                try:
                    value = int(value)
                except ValueError:
                    self._show(f"{name} 需要整数")
                    return
        if value is None:
            return
        try:
            self._apply_param(name, value)
        except Exception as error:  # noqa: BLE001 - 颜色写错时提示，不让页面崩
            self._show(f"修改失败：{error}")
            return
        self._params[name] = value
        self._refresh_tables()
        self._show(f"{name} = {value}")

    def _apply_param(self, name: str, value: Any) -> None:
        """把参数落到预览按钮上；名字和 CTk 选项不一致的在这里转换。"""
        button = self.play_button
        if name == "command":
            # 回调是函数，表格里只展示状态，换回调走方法表
            return
        if name == "text":
            button.set_text(value)
        elif name == "radius":
            button.configure(corner_radius=int(value))
        elif name == "width":
            button.set_width(int(value))
        elif name == "height":
            button.set_height(int(value))
        elif name == "enabled":
            button.set_enabled(bool(value))
        else:
            button.configure(**{name: value})

    def _ask_bool(self, title: str, current: bool, detail: str = "") -> Any:
        """弹一个带开关的小窗口；确定返回布尔值，取消返回 ``None``。"""
        win = ctk.CTkToplevel(self.winfo_toplevel())
        win.title(title)
        win.resizable(False, False)
        win.configure(fg_color=T.COLOR_CARD)

        body = Frame(win)
        body.pack(fill="both", expand=True, padx=18, pady=16)
        Label(body, text=title).pack(anchor="w")
        if detail:
            Label(
                body,
                text=detail,
                text_color=T.COLOR_MUTED,
                font=T.FONT_SMALL,
            ).pack(anchor="w", pady=(4, 0))
        switch = Switch(body, value=current, text="启用")
        switch.pack(anchor="w", pady=(12, 0))

        actions = Frame(body)
        actions.pack(fill="x", pady=(16, 0))
        result: dict = {"value": None}

        def confirm() -> None:
            result["value"] = bool(switch.get())
            win.destroy()

        PrimaryButton(actions, "确定", confirm).pack(side="right")
        SecondaryButton(actions, "取消", win.destroy, border_width=1).pack(
            side="right", padx=(0, 8)
        )

        win.transient(self.winfo_toplevel())
        win.grab_set()
        win.update_idletasks()
        parent = self.winfo_toplevel()
        x = parent.winfo_rootx() + (parent.winfo_width() - win.winfo_width()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - win.winfo_height()) // 2
        win.geometry(f"+{max(0, x)}+{max(0, y)}")
        win.wait_window()
        return result["value"]

    def _reset_params(self) -> None:
        """所有参数恢复默认值，预览按钮重建到初始状态。"""
        for name, value in self._defaults.items():
            self._apply_param(name, value)
        self._params = dict(self._defaults)
        self._refresh_tables()
        self._show("参数已恢复默认")

    def _run_method(self, index: int) -> None:
        """执行方法表里的某一行；带参数的方法先弹输入框。"""
        name = METHOD_SPECS[index][0]
        button = self.play_button
        if name == "disable()":
            button.disable()
        elif name == "enable()":
            button.enable()
        elif name == "toggle_enabled()":
            button.toggle_enabled()
        elif name == "click()":
            if button.is_enabled():
                button.click()
                self._show("已执行 click()，按钮回调被触发")
            else:
                self._show("按钮已禁用，click() 不会触发回调")
            self._sync_state()
            return
        elif name == "set_text(…)":
            value = Prompt(
                self.winfo_toplevel(), "按钮文字", value=button.get_text()
            )
            if value is None:
                return
            button.set_text(value)
            self._params["text"] = value
        elif name == "set_width(…)":
            value = self._ask_int("宽度", self._params["width"])
            if value is None:
                return
            button.set_width(value)
            self._params["width"] = value
        elif name == "set_height(…)":
            value = self._ask_int("高度", self._params["height"])
            if value is None:
                return
            button.set_height(value)
            self._params["height"] = value
        elif name == "set_command(…)":
            button.set_command(lambda: self._show("command 回调被触发"))
            self._params["command"] = "已设置"
            self._refresh_tables()
            self._show("已换 command，点按钮会回显")
            return
        elif name == "on_click(…)":
            button.on_click(lambda _event: self._show("触发 on_click 事件"))
            self._show("已绑定 on_click，点按钮试试")
            return
        elif name == "on_double_click(…)":
            button.on_double_click(lambda _event: self._show("触发 on_double_click 事件"))
            self._show("已绑定 on_double_click，双击按钮试试")
            return
        elif name == "on_right_click(…)":
            button.on_right_click(lambda _event: self._show("触发 on_right_click 事件"))
            self._show("已绑定 on_right_click，右键按钮试试")
            return
        elif name == "get_text()":
            self._show(f"按钮文字是「{button.get_text()}」")
            return
        self._sync_state()
        self._refresh_tables()
        self._show(f"已执行 {name}")

    def _ask_int(self, label: str, current: int) -> Any:
        """弹输入框要一个整数；取消或输入非法都返回 ``None``。"""
        value = Prompt(self.winfo_toplevel(), f"设置{label}", value=str(current))
        if value is None:
            return None
        try:
            return int(value)
        except ValueError:
            self._show(f"{label}需要整数")
            return None

    def _sync_state(self) -> None:
        """disable / enable 之后把可用状态同步回参数表。"""
        self._params["enabled"] = self.play_button.is_enabled()


class ButtonPage(ButtonPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """必须实现：注册按钮和事件。"""
        buttons = (
            *self.basic_buttons,
            self.flat,
            self.soft,
            *self.outline_tones,
            self.toggle_outline,
            *self.link_buttons,
            self.icon_left,
            self.icon_right,
        )
        for button in buttons:
            text = button.get_text()
            button.set_command(lambda t=text: self._show(f"点了「{t}」"))

        for label, name in zip(self.icon_buttons, ("heart", "copy", "setting", "delete")):
            label.bind(
                "<Button-1>",
                lambda _event, n=name: self._show(f"点了「{n}」"),
            )

        self.favorite.set_command(self._toggle_favorite)
        self.favorite_button.set_command(self._collect)

    def _toggle_favorite(self) -> None:
        """收藏 / 取消收藏，按钮图标跟着切。"""
        self.favorite_on = not self.favorite_on
        if self.favorite_on:
            self.favorite.set_icon("heart2", size=18)
            self._show("已收藏")
        else:
            self.favorite.set_icon("heart", size=18)
            self._show("已取消收藏")

    def _collect(self) -> None:
        """收藏：先转圈模拟请求，跑完变成已收藏；已收藏再点就是取消。"""
        button = self.favorite_button
        if button.is_loading():
            return
        if self.favorite_collected:
            self.favorite_collected = False
            button.set_icon("heart", size=15)
            button.set_text("收藏")
            self._show("已取消收藏")
            return
        button.set_loading()
        self.after(1200, self._collect_done)

    def _collect_done(self) -> None:
        """转圈结束：退出运行态，换成实心爱心和「已收藏」。"""
        button = self.favorite_button
        self.favorite_collected = True
        button.set_loading(False, text="已收藏")
        button.set_icon("heart2", size=15)
        self._show("已收藏")

    def _show(self, text: str) -> None:
        """用浮层提示回显交互结果。"""
        notify(self.winfo_toplevel(), text)
