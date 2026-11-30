import tkinter as tk

from ctk_kit import (
    Card,
    FieldLabel,
    get_appearance_mode,
    HintLabel,
    is_dark,
    PageBase,
    PageHeader,
    Row,
    Scrollable,
    SecondaryButton,
    Segmented,
    Slider,
    Switch,
    theme,
)
from code_block import code_button


class SettingsPageUI(PageBase):

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "设置")

        # 底部回显条先于滚动区 pack：内容再多也不会被挤掉
        self.feedback = HintLabel(self, "提示:切换主题模式只重建当前页，其余页切过去时再建")
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_appearance,
                self._build_glass,
                self._build_titlebar,
                self._build_debug,
            ],
        )
        # refresh_theme 要读上面几张卡里建的控件，等分帧队列清空再跑
        self.when_built(self.refresh_theme)
        # App 的背景窗口是延迟创建的（启动后 ~40ms），构造函数里读到的还是
        # None。等一拍再回填一次，界面才和真实的底色对齐。
        self.after(260, self.refresh_background)

    def _build_appearance(self, area: tk.Misc) -> None:
        """外观模式：四个主题（Mica / Frosted / Dark / Acrylic）+ 玻璃微调。"""
        box = Card(area, inside_title="外观模式")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))

        self.theme = Segmented(
            row,
            ["Mica", "Frosted", "Dark", "Acrylic"],
            width=380,
        )
        FieldLabel(row, "主题", width=64).pack(side="left")
        self.theme.pack(side="left", padx=(4, 0))

        self.bg_box = box
        self.bg_rows: list[Row] = []

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        self.bg_color = Segmented(
            row,
            ["黑", "白", "红", "橙", "黄", "绿", "青", "蓝", "紫"],
            width=630,
        )
        FieldLabel(row, "背景颜色", width=110).pack(side="left")
        self.bg_color.pack(side="left", padx=(4, 0))
        self.bg_rows.append(row)

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        label = FieldLabel(row, "背景透明度", width=110)
        self.bg_alpha = Slider(row, start=0, to=255, width=180)
        self.bg_alpha_value = FieldLabel(row, "56", width=36)
        label.pack(side="left")
        self.bg_alpha.pack(side="left", padx=(4, 8))
        self.bg_alpha_value.pack(side="left", padx=0)
        self.bg_rows.append(row)

        code_button(
            box,
            '# 切窗口主题\n'
            'app.set_theme("acrylic")\n'
            '\n'
            '# 玻璃底色 / 透明度（0 全透，255 最实）\n'
            'app.set_frost_backdrop("#000000", alpha=56)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_glass(self, area: tk.Misc) -> None:
        """毛玻璃微调：DWM 的每一种手段单独一个控件，改完立即重挂。"""
        box = Card(area, inside_title="窗口Debug")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.glass_corners = Segmented(
            row, ["默认", "不圆", "圆", "小圆"], width=280
        )
        FieldLabel(row, "窗口圆角", width=64).pack(side="left")
        self.glass_corners.pack(side="left", padx=(4, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        self.glass_border = Segmented(row, ["灰", "无", "黑", "白"], width=280)
        FieldLabel(row, "边框色", width=64).pack(side="left")
        self.glass_border.pack(side="left", padx=(4, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 8))
        self.glass_caption = Segmented(row, ["玻璃", "黑", "白"], width=210)
        FieldLabel(row, "标题栏色", width=64).pack(side="left")
        self.glass_caption.pack(side="left", padx=(4, 0))

        row = box.row(4, fill="x", padx=16, pady=(0, 8))
        self.glass_opacity = Slider(row, start=10, to=100, width=180)
        self.glass_opacity_value = FieldLabel(row, "100%", width=44)
        FieldLabel(row, "整体透明度", width=64).pack(side="left")
        self.glass_opacity.pack(side="left", padx=(4, 8))
        self.glass_opacity_value.pack(side="left", padx=0)

        row = box.row(5, fill="x", padx=16, pady=(0, 8))
        self.glass_veil = Segmented(row, ["纯黑", "近黑", "深灰", "暖黑"], width=260)
        FieldLabel(row, "透明色", width=64).pack(side="left")
        self.glass_veil.pack(side="left", padx=(4, 0))

        self.glass_extend = self._glass_switch(
            box, "延伸客户区", "extend", last=True
        )

        code_button(
            box,
            '# DWM 窗口属性：圆角 / 边框色 / 标题栏色 / 透明键色\n'
            '# Accent、Acrylic 吃 tint；系统、Mica 的亮度由 DWM 决定，tint 不生效。\n'
            '# 整体透明度低于 100% 时窗口变成 layered，DWM 会把玻璃摘掉。\n'
            'app.set_window_corners(3)\n'
            'app.set_border_color(None)\n'
            'app.set_caption_color("#000000")\n'
            'app.set_veil("#000000")',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _glass_switch(self, box: tk.Misc, label: str, key: str, *, last: bool = False) -> Switch:
        """一行「标签 + 开关」，开关回调按 ``key`` 走对应的专用方法。"""
        row = box.row(6, fill="x", padx=16, pady=(0, 14) if last else (0, 8))
        switch = Switch(row, command=lambda k=key: self._on_glass_switch(k))
        FieldLabel(row, label, width=64).pack(side="left")
        switch.pack(side="left", padx=(4, 0))
        return switch

    def _build_titlebar(self, area: tk.Misc) -> None:
        """标题栏：图标 / 标题 / 三个窗口按钮，最小化和最大化能单独关。"""
        box = Card(area, inside_title="标题栏")
        box.pack(fill="x", pady=15)

        self.titlebar_icon = self._titlebar_switch(box, "显示图标", "icon", 1)
        self.titlebar_title = self._titlebar_switch(box, "显示标题", "title", 2)
        self.titlebar_buttons = self._titlebar_switch(box, "显示窗口按钮", "buttons", 3)
        self.titlebar_minimize = self._titlebar_switch(box, "显示最小化按钮", "minimize", 4)
        self.titlebar_maximize = self._titlebar_switch(
            box, "显示最大化按钮", "maximize", 5, last=True, width=90
        )

        code_button(
            box,
            '# 前三项改系统标题栏：图标区留空、标题文字清空、三个按钮整组去掉\n'
            '# 后两项单独关掉最小化 / 最大化；关闭按钮和系统菜单绑定，只能随整组一起关\n'
            '# 整组关掉时图标也会一起消失，恢复后自动回来；隐藏窗口按钮后仍可用 Alt+F4\n'
            'app.show_titlebar_icon(False)\n'
            'app.show_titlebar_title(False)\n'
            'app.show_window_buttons(True)\n'
            'app.show_maximize_button(False)',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _titlebar_switch(
        self,
        box: tk.Misc,
        label: str,
        key: str,
        index: int,
        *,
        last: bool = False,
        width: int = 64,
    ) -> Switch:
        """一行「标签 + 开关」，开关回调按 ``key`` 交给标题栏的专用方法。"""
        row = box.row(index, fill="x", padx=16, pady=(0, 14) if last else (0, 8))
        switch = Switch(row, command=lambda k=key: self._on_titlebar_switch(k))
        FieldLabel(row, label, width=width).pack(side="left")
        switch.pack(side="left", padx=(4, 0))
        return switch

    def _build_debug(self, area: tk.Misc) -> None:
        """窗口调试：DWM 的 3（关过渡动画）、9（读真实边界）。"""
        box = Card(area, inside_title="窗口调试（DWM）")
        box.pack(fill="x", pady=15)

        self._debug_labels: dict[str, FieldLabel] = {}
        self.debug_transitions = self._debug_switch(
            box, "关过渡动画", "transitions", 1
        )

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        self.debug_read = SecondaryButton(
            row, "读取", self.on_debug_bounds, width=76
        )
        self.debug_bounds = FieldLabel(row, "点「读取」看 DWM 与 Tk 的差值", width=430)
        FieldLabel(row, "真实边界", width=64).pack(side="left")
        self.debug_read.pack(side="left", padx=(4, 0))
        self.debug_bounds.pack(side="left", padx=(8, 0))

        code_button(
            box,
            '# 边框：37，Win11 22H2+ 才生效，0 去掉那条 1px 线\n'
            '# 动画：3，关掉窗口出现 / 重建时的过渡\n'
            '# 边界：9，含阴影的真实屏幕矩形，和 winfo_rootx 那套（客户区）对比\n'
            'app.set_transitions(False)\n'
            'app.frame_bounds()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

        self.debug_hint = HintLabel(
            box,
            "边框：37，Win11 22H2+ 才生效，0 去掉那条 1px 线；动画：3，关掉窗口出现 / "
            "重建时的过渡；边界：9，含阴影的真实屏幕矩形，和 winfo_rootx 那套（客户区）对比。",
        )
        self.debug_hint.pack(anchor="w", padx=16, pady=(0, 14))

    def _debug_switch(
        self,
        box: tk.Misc,
        label: str,
        key: str,
        index: int,
        *,
        last: bool = False,
    ) -> Switch:
        """一行「标签 + 开关」，开关回调按 ``key`` 交给窗口调试的专用方法。"""
        row = box.row(index, fill="x", padx=16, pady=(0, 14) if last else (0, 8))
        label_widget = FieldLabel(row, label, width=64)
        self._debug_labels[key] = label_widget
        switch = Switch(row, command=lambda k=key: self._on_debug_switch(k))
        label_widget.pack(side="left")
        switch.pack(side="left", padx=(4, 0))
        return switch

    def refresh_theme(self) -> None:
        """按当前外观刷新标题说明和分段选中项。"""
        self.header.info.configure(text=f"当前：{get_appearance_mode()}")
        app = getattr(self, "app", None)
        if app is not None and theme.current_backdrop() == "acrylic":
            # 主题只有四个，名字由 App.get_theme() 给出（mica / frosted / dark / acrylic）
            key = str(app.get_theme()).lower()
            self.theme.set(key.capitalize())
        self.refresh_background()
        self.refresh_glass()
        self.refresh_titlebar()
        self.refresh_debug()

    def refresh_glass(self) -> None:
        """把 App 上当前的毛玻璃参数回填到控件。"""
        app = getattr(self, "app", None)
        get_options = getattr(app, "glass_options", None)
        options = get_options() if callable(get_options) else {}
        if not options:
            return
        opacity = int(round(float(options.get("opacity", 1.0)) * 100))
        self.glass_opacity.set(opacity)
        self.glass_opacity_value.configure(text=f"{opacity}%")
        veil = str(options.get("veil", "#000000")).upper()
        self.glass_veil.set(
            {"#000000": "纯黑", "#050505": "近黑", "#101010": "深灰", "#181A20": "暖黑"}.get(
                veil, "纯黑"
            )
        )
        self.glass_corners.set(
            {0: "默认", 1: "不圆", 2: "圆", 3: "小圆"}.get(
                options.get("corners", 0), "默认"
            )
        )
        border = options.get("border")
        self.glass_border.set(
            {0x808080: "灰", 0xFFFFFFFE: "无", 0x000000: "黑", 0xFFFFFF: "白"}.get(
                border, "无"
            )
        )
        caption = options.get("caption")
        self.glass_caption.set(
            "玻璃"
            if caption is None
            else {0x000000: "黑", 0xFFFFFF: "白"}.get(caption, "玻璃")
        )
        for key in ("extend",):
            switch = getattr(self, f"glass_{key}")
            if options[key]:
                switch.select()
            else:
                switch.deselect()

    def refresh_titlebar(self) -> None:
        """把图标 / 标题 / 三个窗口按钮的状态回填到五个开关。"""
        app = getattr(self, "app", None)
        if app is None:
            return
        items = app.titlebar_items()
        for key, switch in (
            ("icon", getattr(self, "titlebar_icon", None)),
            ("title", getattr(self, "titlebar_title", None)),
        ):
            if switch is None:
                continue
            if items.get(key):
                switch.select()
            else:
                switch.deselect()
        for switch, visible in (
            (getattr(self, "titlebar_buttons", None), app.window_buttons_visible()),
            (getattr(self, "titlebar_minimize", None), app.minimize_button_visible()),
            (getattr(self, "titlebar_maximize", None), app.maximize_button_visible()),
        ):
            if switch is None:
                continue
            if visible:
                switch.select()
            else:
                switch.deselect()

    def refresh_debug(self) -> None:
        """把 App 上当前的窗口调试项回填到两个开关。"""
        app = getattr(self, "app", None)
        if app is None:
            return
        options = app.window_debug()
        for key, switch in (("disable_transitions", self.debug_transitions),):
            if options.get(key):
                switch.select()
            else:
                switch.deselect()
        self.debug_hint.configure(
            text="动画：3，关掉窗口出现 / 重建时的过渡；边界：9，含阴影的真实屏幕矩形，"
            "和 winfo_rootx 那套（客户区）对比。"
        )


class SettingsPage(SettingsPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """必须实现：注册按钮和事件。"""
        self.theme.configure(command=self.on_theme)
        self.bg_color.configure(command=self.on_bg_color)
        self.bg_alpha.configure(command=self.on_bg_alpha)
        self.glass_corners.configure(command=self.on_glass_corners)
        self.glass_border.configure(command=self.on_glass_border)
        self.glass_caption.configure(command=self.on_glass_caption)
        self.glass_opacity.configure(command=self.on_glass_opacity)
        self.glass_veil.configure(command=self.on_glass_veil)

    def on_theme(self, widget) -> None:
        """切换 Mica / Frosted / Dark / Acrylic；四个主题都由 ``App.set_theme`` 处理。"""
        self.app.set_theme(widget.get())
        # 不在这里 refresh：切外观会重建当前页，这个实例马上就要被丢掉，
        # 再碰它的控件只会拿到 "invalid command name"。

    # ------------------------------------------------------------------ 背景窗口
    def refresh_background(self) -> None:
        """把「背景窗口」那几行同步到 App 的当前状态。

        背景窗口在毛玻璃模式下总是开启（不再有「启用」开关），所以这里只
        负责：毛玻璃时显示这几行并回填当前值，其它模式整块收起。
        """
        app = getattr(self, "app", None)
        if app is None or not self.winfo_exists():
            return
        acrylic = theme.current_backdrop() == "acrylic"
        for row in getattr(self, "bg_rows", []):
            if acrylic:
                row.pack(fill="x", padx=16, pady=(0, 8))
            else:
                row.pack_forget()
        layer = getattr(app, "frost_layer", None)
        # 回填时 set() 会触发 command，不挡住就会把界面的默认值反推回 App，
        # 把启动时刚恢复的持久化颜色覆盖掉。
        self._syncing_bg = True
        try:
            if layer is not None:
                color = str(getattr(layer, "color", "#FFFFFF")).upper()
                for name, value in self._bg_colors().items():
                    if value.upper() == color:
                        self.bg_color.set(name)
                        break
                alpha = int(getattr(layer, "alpha", 56))
                self.bg_alpha.set(alpha)
                self.bg_alpha_value.configure(text=str(alpha))
                self._bg_spread = int(getattr(layer, "spread", 0))
            else:
                # 没开的时候给一个跟当前外观搭的默认值：深色配黑、浅色配白。
                self.bg_color.set("黑" if is_dark() else "白")
                self.bg_alpha.set(56)
                self.bg_alpha_value.configure(text="56")
                self._bg_spread = 0
        finally:
            self._syncing_bg = False
        self._set_bg_controls(acrylic)

    def _bg_colors(self) -> dict:
        """底层窗口的九种底色：黑、白 + 七个彩色。"""
        return {
            "黑": "#000000",
            "白": "#FFFFFF",
            "红": "#E5484D",
            "橙": "#F76B15",
            "黄": "#F5C542",
            "绿": "#30A46C",
            "青": "#17A6BD",
            "蓝": "#2F6FED",
            "紫": "#8E4EC6",
        }

    def _set_bg_controls(self, enabled: bool) -> None:
        self.bg_color.set_enabled(enabled)
        self.bg_alpha.configure(state="normal" if enabled else "disabled")

    def _bg_request(self) -> tuple[str, bool]:
        """读当前选择，返回 ``(颜色, 是否用毛玻璃)``。

        毛玻璃那格已经去掉：切到毛玻璃会带 WS_THICKFRAME，底层窗口的
        位置和尺寸都会跟着变，问题太多，这里固定走纯色。
        """
        return self._bg_colors().get(self.bg_color.get(), "#FFFFFF"), False

    def _push_bg(self) -> None:
        """把当前颜色 + 透明度推给 App，并写进配置文件。"""
        if getattr(self, "_syncing_bg", False):
            return
        app = self.app
        color, glass = self._bg_request()
        alpha = int(self.bg_alpha.get())
        spread = int(getattr(self, "_bg_spread", 0))
        # 第一次进来时这一层可能还没建（App 的自动创建是延迟的），
        # set_frost_backdrop 自己会补建，所以这里不要求 frost_active。
        app.set_frost_backdrop(color, alpha=alpha, glass=glass, spread=spread)
        store = getattr(app, "state_store", None)
        if store is not None:
            store.write_frost(color, alpha, spread)

    def on_bg_color(self, _widget) -> None:
        self._push_bg()

    def on_bg_alpha(self, value: float) -> None:
        alpha = int(round(value))
        self.bg_alpha_value.configure(text=str(alpha))
        self._push_bg()

    def on_bg_spread(self, value: float) -> None:
        self._bg_spread = int(round(value))
        self._push_bg()

    def on_glass_kind(self, value: str) -> None:
        """换一种 DWM 合成方式：Accent 模糊 / Acrylic / 系统背板 / Mica。"""
        kinds = {"Accent": "accent", "Acrylic": "acrylic", "系统": "system", "Mica": "mica"}
        self.app.set_glass_kind(kinds.get(value, "accent"))

    def on_glass_alpha(self, value: float) -> None:
        """拖动压暗滑块：0 最透、255 最黑。"""
        alpha = int(round(float(value)))
        self.app.set_tint_alpha(alpha)

    def on_glass_opacity(self, value: float) -> None:
        """拖动整体透明度：10%–100%，换算成窗口的 ``-alpha``。"""
        percent = int(round(float(value)))
        self.glass_opacity_value.configure(text=f"{percent}%")
        self.app.set_opacity(percent / 100)
        # 核心会把背景透明度压到不超过整体透明度，这里同步一下显示。
        self.refresh_background()

    def on_glass_wca(self, value: str) -> None:
        """切换 ``SetWindowCompositionAttribute`` 的属性号（19 是默认值）。"""
        self.app.set_wca(int(value))

    def on_glass_state(self, value: str) -> None:
        """换 AccentState：0 关 / 2 透明渐变 / 3 模糊 / 4 亚克力。"""
        states = {"0 关": 0, "2 透明": 2, "3 模糊": 3, "4 亚克力": 4}
        self.app.set_glass_state(states.get(value, 3))

    def on_glass_backdrop(self, value: str) -> None:
        """直接写 ``DWMWA_SYSTEMBACKDROP_TYPE``（38）。"""
        kinds = {"不设": 0, "1 无": 1, "2 Mica": 2, "3 亚克力": 3, "4 标签": 4}
        self.app.set_system_backdrop(kinds.get(value, 0))

    def on_glass_corners(self, widget) -> None:
        """写 ``DWMWA_WINDOW_CORNER_PREFERENCE``（33）。"""
        values = {"默认": 0, "不圆": 1, "圆": 2, "小圆": 3}
        self.app.set_window_corners(values.get(widget.get(), 0))

    def on_glass_border(self, widget) -> None:
        """写 ``DWMWA_BORDER_COLOR``（34）；「无」表示不要边框。"""
        values = {"灰": "#808080", "无": None, "黑": "#000000", "白": "#FFFFFF"}
        self.app.set_border_color(values.get(widget.get()))

    def on_glass_caption(self, widget) -> None:
        """写 ``DWMWA_CAPTION_COLOR``（35）；「玻璃」表示交还给 DWM。"""
        values = {"玻璃": None, "黑": "#000000", "白": "#FFFFFF"}
        self.app.set_caption_color(values.get(widget.get()))

    def on_glass_color(self, value: str) -> None:
        """换 tint 底色；「白」配高「压暗」就是白色毛玻璃。"""
        colors = {
            "黑": "#000000",
            "暖黑": "#181A20",
            "深灰": "#2A2D33",
            "白": "#FFFFFF",
        }
        self.app.set_tint(colors.get(value, "#181A20"))

    def on_glass_veil(self, widget) -> None:
        """换「透明键色」：只有纯黑会被 DWM 当成全透明。"""
        veils = {"纯黑": "#000000", "近黑": "#050505", "深灰": "#101010", "暖黑": "#181A20"}
        self.app.set_veil(veils.get(widget.get(), "#000000"))

    def _on_glass_switch(self, key: str) -> None:
        """某个开关被拨动：读它的新状态写回去。"""
        switch = getattr(self, f"glass_{key}")
        if key == "extend":
            self.app.set_extend(bool(switch.get()))

    def _on_titlebar_switch(self, key: str) -> None:
        """标题栏开关：图标 / 标题 / 三个窗口按钮，改完立即生效。"""
        switch = getattr(self, f"titlebar_{key}")
        value = bool(switch.get())
        if key == "icon":
            self.app.show_titlebar_icon(value)
        elif key == "title":
            self.app.show_titlebar_title(value)
        elif key == "buttons":
            self.app.show_window_buttons(value)
        elif key == "minimize":
            self.app.show_minimize_button(value)
        elif key == "maximize":
            self.app.show_maximize_button(value)

    def _on_debug_switch(self, key: str) -> None:
        """窗口调试开关：去 1px 边框 / 关过渡动画，改完立即生效。"""
        switch = getattr(self, f"debug_{key}")
        value = bool(switch.get())
        if key == "border":
            self.app.hide_frame_border(value)
        else:
            self.app.set_transitions(not value)

    def on_debug_bounds(self) -> None:
        """读 DWM 的真实边界（含阴影），和 Tk 的客户区坐标并排显示。"""
        app = self.app
        bounds = app.frame_bounds()
        if bounds is None:
            self.debug_bounds.configure(text="读不到：需要 Windows + DWM")
            return
        left, top, right, bottom = bounds
        x, y = app.winfo_rootx(), app.winfo_rooty()
        w, h = app.winfo_width(), app.winfo_height()
        self.debug_bounds.configure(
            text=f"DWM {left},{top} {right - left}×{bottom - top}"
            f"    Tk {x},{y} {w}×{h}"
        )
