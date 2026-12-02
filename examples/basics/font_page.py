"""字体：临时把整个窗口的字体族 / 字号缩放换掉，并当场预览效果。"""

from __future__ import annotations

import tkinter as tk

import ctk_kit as kit
from ctk_kit import (
    Card,
    Checkbox,
    CTkEntry,
    HintLabel,
    Label,
    PageBase,
    PageHeader,
    PrimaryButton,
    SecondaryButton,
    Segmented,
    Switch,
    tokens as T,
)
from ctk_kit import fonts
from ctk_kit.fonts import get_font

from code_block import code_button

DEFAULT_FAMILY = T.FONT_NAME
DEFAULT_SCALE = "1.0"

#: 字号缩放档位。
SCALES = ["0.8", "1.0", "1.25", "1.5"]

#: 字体令牌预览：(名称, 令牌属性名)。渲染时再取当前值，换字号后数字不会过期。
TOKENS = [
    ("标题", "FONT_TITLE"),
    ("卡片标题", "FONT_CARD_TITLE"),
    ("分区标题", "FONT_SECTION"),
    ("正文", "FONT_BODY"),
    ("表格", "FONT_TABLE"),
    ("表头", "FONT_TABLE_HEAD"),
    ("小字", "FONT_SMALL"),
    ("提示", "FONT_TINY"),
    ("徽标", "FONT_BADGE"),
]


class FontPageUI(PageBase):
    """字体页的控件布局。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)

        self.header = PageHeader(self, "字体")
        self.header.info.configure(
            text="临时换掉全局字体族与字号缩放，整个窗口立即生效；"
            "调用方自己指定字体的控件不会被改。"
        )
        self.header.pack(fill="x", padx=24, pady=(18, 6))

        self.feedback = HintLabel(self, "选好字体和缩放，点「应用」看效果。")
        self.feedback.pack(fill="x", padx=24, pady=(0, 10), side="bottom")

        body = kit.Scrollable(self)
        body.pack(fill="both", expand=True, padx=10, pady=(0, 6))

        self._families = fonts.common_families()
        self._build_font(body)
        self._build_tokens(body)
        self._build_preview(body)

    # ------------------------------------------------------------------ 全局字体
    def _build_font(self, area: tk.Misc) -> None:
        """改字体族、字号缩放，两个按钮。"""
        box = Card(area, inside_title="全局字体")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        Label(row, "字体族", width=64).pack(side="left", anchor="nw", pady=6)
        self.family = kit.DropField(
            row,
            values=self._families,
            width=260,
            placeholder="当前字体",
            command=lambda _value: self._apply(),
        )
        self.family.pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        Label(row, "字号缩放", width=64).pack(side="left", anchor="nw", pady=6)
        self.scale = Segmented(
            row, values=SCALES, width=280, command=lambda _value: self._apply()
        )
        self.scale.set(DEFAULT_SCALE)
        self.scale.pack(side="left", padx=(8, 0))

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        self.apply_button = PrimaryButton(row, "应用", command=self._apply)
        self.apply_button.pack(side="left")
        self.reset_button = SecondaryButton(row, "恢复默认", command=self._reset)
        self.reset_button.pack(side="left", padx=(8, 0))

        code_button(
            box,
            "# 换字体族和字号缩放，已建好的控件一起跟着变；\n"
            "# 恢复默认就是把两者调回初始值。\n"
            "\n"
            "from ctk_kit.fonts import apply_fonts\n"
            "apply_fonts(\"等线\")          # 只换字体族\n"
            "apply_fonts(scale=1.25)      # 只放大字号\n"
            "apply_fonts(\"微软雅黑\", scale=1.0)  # 两个一起",
        ).place(relx=1.0, x=-12, y=10, anchor="ne")

    # ------------------------------------------------------------------ 令牌预览
    def _build_tokens(self, area: tk.Misc) -> None:
        """每个字体令牌一行，换完字体直接看差别。"""
        box = Card(area, inside_title="字体令牌")
        box.pack(fill="x", pady=15)

        self.token_labels = []
        for index, (name, token) in enumerate(TOKENS, start=1):
            row = box.row(
                index,
                fill="x",
                padx=16,
                pady=(14, 4) if index == 1 else (0, 4),
            )
            Label(row, name, width=64).pack(side="left", anchor="nw")
            label = Label(row, "", font=get_font(getattr(T, token)))
            label.pack(side="left", padx=(8, 0))
            self.token_labels.append(label)
        self._refresh_tokens()

    def _refresh_tokens(self) -> None:
        """按当前令牌值更新预览行（字号缩放后数字也跟着变）。"""
        for label, (_name, token) in zip(self.token_labels, TOKENS):
            spec = getattr(T, token)
            label.configure(
                text=f"{spec[1]} 号 · 示例文字 Aa 123",
                font=get_font(spec),
            )

    # ------------------------------------------------------------------ 控件预览
    def _build_preview(self, area: tk.Misc) -> None:
        """一排真实控件，确认字体在按钮/输入框/开关上也生效。"""
        box = Card(area, inside_title="控件预览")
        box.pack(fill="x", pady=15)

        row = box.row(1, fill="x", padx=16, pady=(14, 8))
        PrimaryButton(row, "主按钮").pack(side="left")
        SecondaryButton(row, "次要按钮").pack(side="left", padx=(8, 0))
        kit.OutlineButton(row, "描边按钮").pack(side="left", padx=(8, 0))

        row = box.row(2, fill="x", padx=16, pady=(0, 8))
        CTkEntry(row, placeholder="输入框里的字").pack(side="left", fill="x", expand=True)

        row = box.row(3, fill="x", padx=16, pady=(0, 14))
        Switch(row, "开关").pack(side="left")
        Checkbox(row, "勾选框").pack(side="left", padx=(12, 0))


class FontPage(FontPageUI):
    """接上交互的字体页。"""

    def __init__(self, master: tk.Misc) -> None:
        super().__init__(master)
        self.when_built(self.bind_events)

    def bind_events(self) -> None:
        """按钮和下拉的回调在构造时已经接好；这里只留一个挂点。"""

    # ------------------------------------------------------------------ 交互
    def _apply(self, *_args) -> None:
        """把当前选择应用到全窗口。"""
        family = self.family.get() or DEFAULT_FAMILY
        try:
            scale = float(self.scale.get())
        except (TypeError, ValueError):
            scale = 1.0
        changed = fonts.apply_fonts(family, scale=scale)
        if changed:
            self._refresh_tokens()
            try:
                self.update_idletasks()  # 换字体后立即重排，不然要等下一帧才看到
            except tk.TclError:
                pass
            self.feedback.configure(text=f"已切换：{family}，字号缩放 {scale:g}")
        else:
            self.feedback.configure(text="参数没变，什么都没做。")

    def _reset(self) -> None:
        """恢复默认字体族与字号。"""
        self.family.set("")  # 下拉回到空的「当前字体」占位
        self.scale.set(DEFAULT_SCALE)
        fonts.apply_fonts(DEFAULT_FAMILY, scale=1.0)
        self._refresh_tokens()
        try:
            self.update_idletasks()
        except tk.TclError:
            pass
        self.feedback.configure(text="已恢复默认字体。")
