"""全局设置页：主题配色 + 组件默认值，改完立即生效。

- 颜色在 ``ctk_kit.tokens`` 里，``theming.apply_palette()`` 同时改令牌和
  控件上持有的颜色属性，不需要重建页面、也不用重启。
- 组件默认值在 ``ctk_kit.defaults`` 里，改一个字典项，后续新建的组件
  就自动用你改过的值；已存在的不受影响。
"""

from __future__ import annotations

from ctk_kit import (
    Card,
    Check,
    ColorPicker,
    DangerButton,
    Event,
    FieldLabel,
    FlatButton,
    Frame,
    HintLabel,
    CTkEntry,
    Misc,
    OutlineButton,
    PageBase,
    PageHeader,
    PrimaryButton,
    ProgressBar,
    Radio,
    Row,
    Scrollable,
    SecondaryButton,
    Segmented,
    SoftButton,
    StringVar,
    Switch,
    Tooltip,
    theming,
)
from ctk_kit import defaults as kit_defaults
from code_block import code_button

#: 页面上可改的颜色令牌，按「行」分组：(令牌名, 显示名, 用在了哪些组件上)。
_PALETTE_ROWS = (
    (("COLOR_ACCENT", "主颜色", "用在 主按钮、强调文字、分页的当前页"),),
    (
        ("COLOR_ACTIVE", "选项主色", "用在 分段的选中块、开关、勾选、单选"),
        ("COLOR_KNOB", "选项辅助色", "用在 开关的圆球、勾选框的勾、单选框的中心点"),
        ("COLOR_KNOB_HOVER", "选项悬停色", "鼠标移到开关 / 勾选 / 单选上时的高亮"),
    ),
    (
        ("COLOR_SEGMENT_BUTTON", "分段按钮颜色", "Segmented 选中块自身的填充色"),
        ("COLOR_SEGMENT_HOVER", "分段悬停高亮", "鼠标移到分段按钮上时的高亮底色"),
    ),
    (
        ("COLOR_PROGRESS", "进度条前景", "用在 Progress 的已完成段"),
        ("COLOR_PROGRESS_TRACK", "进度条背景", "用在 Progress 的轨道"),
        ("COLOR_PROGRESS_FULL", "进度条满值前景", "进度到 100% 时的填充色，默认比前景亮一档"),
    ),
    (
        ("COLOR_SLIDER", "滑动条前景", "用在 Slider / RangeSlider 已滑过段和圆球"),
        ("COLOR_SLIDER_TRACK", "滑动条背景", "用在 Slider / RangeSlider 的轨道"),
    ),
    (
        ("COLOR_SLIDER_KNOB", "滑动条辅助色", "圆球中心小圆点的颜色（常态）"),
        ("COLOR_SLIDER_KNOB_HOVER", "滑动条辅助高亮", "圆球中心小圆点在悬停 / 拖动时的高亮色"),
    ),
)

_PALETTE_FIELDS = tuple(field for row in _PALETTE_ROWS for field in row)


def _reset_defaults_to_builtin() -> None:
    """把所有 defaults 组恢复到 ctk-kit 内建值。

    直接在字典上用 clear + update——这样外部调用者如果还拿着同一个 dict
    的引用（``ctk.defaults.BUTTON_PRIMARY``），他们看到的就是同一份。
    """
    # 先把每个组的内建初值算出来
    from ctk_kit import tokens as T

    builtin = {
        "BUTTON_PRIMARY": {
            "width": 120, "height": 38,
            "corner_radius": T.RADIUS_SMALL + 1, "font": T.FONT_BODY,
        },
        "BUTTON_SECONDARY": {
            "width": 76, "height": 30, "font": T.FONT_SMALL,
        },
        "BUTTON_DANGER": {
            "width": 76, "height": 30,
            "corner_radius": T.RADIUS_SMALL, "font": T.FONT_SMALL,
        },
        "BUTTON_OUTLINE": {
            "width": 76, "height": 30, "font": T.FONT_SMALL,
            "corner_radius": T.RADIUS_SMALL,
        },
        "BUTTON_BASE": {
            "font": T.FONT_BODY, "height": 38,
            "corner_radius": T.RADIUS_SMALL + 1,
            "fg_color": T.COLOR_SOFT, "hover_color": T.COLOR_SOFT_HOVER,
            "text_color": T.COLOR_TEXT, "border_spacing": 10,
        },
        "BUTTON_FLAT": {
            "font": T.FONT_SMALL, "corner_radius": T.RADIUS_SMALL,
            "border_spacing": 6,
        },
        "BUTTON_SOFT": {},  # 由 BUTTON_FLAT 派生，重开程序自然恢复
        "ENTRY": {
            "height": 38, "border_width": 1, "corner_radius": T.RADIUS_SMALL,
        },
    }
    for key, values in builtin.items():
        group = getattr(kit_defaults, key)
        group.clear()
        group.update(values)
    # BUTTON_SOFT 是 BUTTON_FLAT 的拷贝，也一起清掉
    kit_defaults.BUTTON_SOFT.clear()
    kit_defaults.BUTTON_SOFT.update({**kit_defaults.BUTTON_FLAT})


class GlobalPageUI(PageBase):
    """全局设置：主题颜色 + 组件默认值。"""

    def __init__(self, master: Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "全局设置")
        self.header.info.configure(text="改完立即生效（默认值只影响后续新建的组件）")

        self.feedback = HintLabel(
            self, "提示：颜色改完会写进状态存储，下次启动自动恢复；默认值只在本次运行生效"
        )
        self.feedback.pack(side="bottom", fill="x", pady=(8, 0))

        area = Scrollable(self)
        area.pack(fill="both", expand=True, pady=(14, 0))

        self.build_cards(
            area,
            [
                self._build_preview,
                self._build_palette,
                self._build_defaults,
            ],
        )
        self.when_built(self.refresh_palette)

    def _build_preview(self, area: Misc) -> None:
        """预览区：上面颜色变、下面 defaults 变，这里的组件跟着看效果。"""
        box = Card(area, inside_title="预览")
        box.pack(fill="x", pady=15)

        first = box.row(1, fill="x", padx=16, pady=(14, 8))
        self.preview_button = PrimaryButton(first, "主按钮", width=100)
        self.preview_secondary = SecondaryButton(first, "次按钮", width=100)
        self.preview_entry = CTkEntry(first, placeholder="输入框")
        self.preview_entry.configure(width=140)
        self.preview_button.pack(side="left")
        self.preview_secondary.pack(side="left", padx=(10, 0))
        self.preview_entry.pack(side="left", padx=(10, 0))

        second = box.row(2, fill="x", padx=16, pady=(0, 8))
        self.preview_segment = Segmented(second, ["开", "关"], width=120)
        self.preview_switch = Switch(second, text="开关")
        self.preview_switch.select()
        self.preview_check = Check(second, "勾选框")
        self.preview_check.select()
        self.preview_segment.pack(side="left")
        self.preview_switch.pack(side="left", padx=(16, 0))
        self.preview_check.pack(side="left", padx=(16, 0))

        third = box.row(3, fill="x", padx=16, pady=(0, 14))
        self._radio_var = StringVar(value="甲")
        self.preview_radio_one = Radio(
            third, "单选框一", "甲", variable=self._radio_var
        )
        self.preview_radio_two = Radio(
            third, "单选框二", "乙", variable=self._radio_var
        )
        self.preview_bar = ProgressBar(third, value=0.6, width=140)
        self.preview_radio_one.pack(side="left")
        self.preview_radio_two.pack(side="left", padx=(14, 0))
        self.preview_bar.pack(side="left", padx=(16, 0))

    def _build_palette(self, area: Misc) -> None:
        """颜色卡片：取色器 + 恢复默认 + 代码示例。"""
        box = Card(area, inside_title="颜色")
        box.pack(fill="x", pady=15)

        self._pickers: dict[str, ColorPicker] = {}

        for index, fields in enumerate(_PALETTE_ROWS):
            row = Row(box)
            row.pack(
                fill="x", padx=16, pady=(14, 8) if index == 0 else (0, 8)
            )
            for column, (token, title, usage) in enumerate(fields):
                label = FieldLabel(row, title, width=84)
                label.pack(side="left", padx=(0 if column == 0 else 14, 0))
                picker = ColorPicker(row, width=124)
                picker.pack(side="left", padx=(4, 0))
                Tooltip(picker, usage, delay=300)
                self._pickers[token] = picker

        footer = box.row(1, fill="x", padx=16, pady=(4, 14))
        self.reset_color_button = SecondaryButton(
            footer, "恢复默认配色", self.on_reset_colors, width=116
        )
        self.reset_color_button.pack(side="left", padx=(88, 10))

        code_button(
            box,
            '# 颜色都在 ctk_kit.tokens 里，apply_palette() 同时改令牌和控件上\n'
            '# 持有的颜色属性，因此不用重建页面、也不用重启；会写进状态存储，\n'
            '# 下次启动自动恢复。\n'
            '\n'
            '# 改一个令牌，用到它的控件立刻变色\n'
            'theming.apply_palette({"COLOR_ACCENT": "#3B82F6"})\n'
            '\n'
            '# 读当前配色，回填取色器\n'
            'palette = theming.current_palette()\n'
            '\n'
            '# 全部恢复默认，并清掉已保存的覆盖\n'
            'app.reset_palette()',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _build_defaults(self, area: Misc) -> None:
        """默认值卡片：点按钮改 defaults，预览区新建按钮时就用新值。"""
        box = Card(area, inside_title="全局组件默认值修改")
        box.pack(fill="x", pady=15)

        # 第一行：说明文字
        tip = HintLabel(
            box,
            "改 defaults 里的字典项，后续新建的组件就用新值；已存在的不受影响。"
        )
        tip.pack(anchor="w", padx=16, pady=(14, 8))

        # 第二行：预览按钮组（要从新建一个子容器，才会吃 defaults）
        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        self._defaults_preview_parent = Frame(row)
        self._defaults_preview_parent.pack(side="left")
        self._render_defaults_preview()

        # 第三行：预设按钮 + 恢复默认
        row2 = box.row(3, fill="x", padx=16, pady=(0, 14))

        def apply_wide():
            kit_defaults.BUTTON_PRIMARY.update(width=160, height=44, corner_radius=14)
            kit_defaults.BUTTON_SECONDARY.update(width=110, height=34)
            kit_defaults.ENTRY.update(height=42)
            self._render_defaults_preview()
            self.feedback.configure(text="已应用预设「加大按钮」")

        def apply_compact():
            kit_defaults.BUTTON_PRIMARY.update(width=100, height=34, corner_radius=6)
            kit_defaults.BUTTON_SECONDARY.update(width=64, height=28)
            kit_defaults.ENTRY.update(height=34)
            self._render_defaults_preview()
            self.feedback.configure(text="已应用预设「紧凑模式」")

        self.apply_wide_button = SecondaryButton(row2, "预设：加大按钮", apply_wide, width=110)
        self.apply_compact_button = SecondaryButton(row2, "预设：紧凑模式", apply_compact, width=110)
        self.reset_defaults_button = SecondaryButton(row2, "恢复默认值", self.on_reset_defaults, width=110)
        self.apply_wide_button.pack(side="left")
        self.apply_compact_button.pack(side="left", padx=(10, 0))
        self.reset_defaults_button.pack(side="left", padx=(10, 0))

        code_button(
            box,
            '# 默认值在 ctk_kit.defaults 里，按组件分组的 dict。\n'
            '# 改一个键，后续新建的组件自动用新值；已存在的不受影响。\n'
            '# 用户显式传的参数（比如 PrimaryButton(..., height=50)）永远覆盖 defaults。\n'
            '\n'
            'import ctk_kit as ctk\n'
            '\n'
            '# 改一次，全局生效\n'
            'ctk.defaults.BUTTON_PRIMARY["height"] = 44\n'
            'ctk.defaults.BUTTON_PRIMARY["corner_radius"] = 14\n'
            'ctk.defaults.BUTTON_SECONDARY["width"] = 110\n'
            'ctk.defaults.ENTRY["height"] = 42\n'
            '\n'
            '# 新建的按钮自动用新值\n'
            'save = ctk.PrimaryButton(card, "保存")    # 44 高、14 圆角\n'
            'cancel = ctk.SecondaryButton(card, "取消") # 110 宽\n'
            '\n'
            '# 用户显式传的参数永远覆盖 defaults\n'
            'PrimaryButton(card, "保存", height=50)  # 50 高，不是 44',
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    def _render_defaults_preview(self) -> None:
        """重建 defaults 预览按钮：清空父容器再新建，新按钮自动吃 defaults。"""
        for w in self._defaults_preview_parent.winfo_children():
            w.destroy()
        parent = self._defaults_preview_parent
        PrimaryButton(parent, "主按钮").pack(side="left")
        SecondaryButton(parent, "次按钮").pack(side="left", padx=(8, 0))
        OutlineButton(parent, "描边").pack(side="left", padx=(8, 0))
        DangerButton(parent, "危险").pack(side="left", padx=(8, 0))
        FlatButton(parent, "扁平").pack(side="left", padx=(8, 0))
        SoftButton(parent, "软按钮").pack(side="left", padx=(8, 0))
        CTkEntry(parent, placeholder="输入框").pack(side="left", padx=(12, 0))

    def refresh_palette(self) -> None:
        palette = theming.current_palette()
        for token, _title, _usage in _PALETTE_FIELDS:
            picker = self._pickers.get(token)
            if picker is None:
                continue
            picker.set(palette.get(token, "#000000"))

    def on_show(self) -> None:
        self.refresh_palette()


class ThemePage(GlobalPageUI):
    """事件类：构造时自动调用 bind_events()。"""

    def __init__(self, master: Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        for token, _title, _usage in _PALETTE_FIELDS:
            picker = self._pickers.get(token)
            if picker is not None:
                picker.configure(
                    command=lambda value, name=token: self.on_color(name, value)
                )

    def on_color(self, token: str, value: str) -> None:
        self.app.apply_palette({token: value}, shade=False)
        title = next(
            (title for name, title, _u in _PALETTE_FIELDS if name == token), token
        )
        self.feedback.configure(text=f"{title}：已改成 {value}（已保存）")
        self.refresh_palette()

    def on_reset_colors(self) -> None:
        self.app.reset_palette()
        self.refresh_palette()
        self.feedback.configure(text="已恢复默认配色")

    def on_reset_defaults(self) -> None:
        _reset_defaults_to_builtin()
        self._render_defaults_preview()
        self.feedback.configure(text="已恢复组件默认值（默认值只在本次运行生效）")
