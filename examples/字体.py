# -*- coding: utf-8 -*-
"""字体：把 ``ctk_kit`` 的字体令牌和常见字体族都摆出来，方便挑字号与字形。

``ctk_kit`` 的字体全部走 ``tokens.FONT_*``（字体族 + 字号 + 字重），
组件内部用 ``fonts.get_font()`` 取共享的 ``CTkFont``，所以改令牌就能全局换字体。

这个页面分三块：

1. 字体令牌：9 个 ``FONT_*`` 的实际效果与用途；
2. 字体族对比：同一句话用系统里可用的字体族各排一行；
3. 怎么改：全局换字体、单个控件换字体的两种写法。

运行::

    python examples/字体.py
"""

import tkinter as tk
import tkinter.font as tkfont

import ctk_kit as kit
from ctk_kit import tokens as T
from ctk_kit.fonts import get_font

#: (令牌名, 字体规格, 用途)
FONT_SPECS = [
    ("FONT_TITLE", T.FONT_TITLE, "页面标题"),
    ("FONT_CARD_TITLE", T.FONT_CARD_TITLE, "卡片标题"),
    ("FONT_SECTION", T.FONT_SECTION, "设置页分区标题"),
    ("FONT_BODY", T.FONT_BODY, "正文、输入框"),
    ("FONT_TABLE", T.FONT_TABLE, "表格正文"),
    ("FONT_TABLE_HEAD", T.FONT_TABLE_HEAD, "表格表头"),
    ("FONT_SMALL", T.FONT_SMALL, "次要说明、按钮"),
    ("FONT_TINY", T.FONT_TINY, "时间戳、徽标旁信息"),
    ("FONT_BADGE", T.FONT_BADGE, "分类徽标"),
]

#: 字体族候选：只显示系统里装了的；括号里是推荐用途。
FAMILY_HINTS = {
    "微软雅黑": "默认界面字体，中英文都稳",
    "等线": "更细一点的界面字体",
    "宋体": "正文印刷感，适合长文",
    "楷体": "手写感，适合引用",
    "Segoe UI": "英文界面字体",
    "Consolas": "代码、数字等宽",
    "Arial": "英文通用字体",
}

app = kit.App(title="字体", size=(1000, 800), min_size=(760, 560), center=True)

page = kit.Frame(app)
page.pack(fill="both", expand=True, padx=24, pady=20)

header = kit.PageHeader(page, "字体")
header.info.set_text(f"当前字体族：{T.FONT_NAME} · 共 {len(FONT_SPECS)} 个令牌")

area = kit.Scrollable(page)
area.pack(fill="both", expand=True, pady=(12, 0))

# ------------------------------------------------------------ 字体令牌
token_card = kit.Card(area, title="字体令牌")
token_card.pack(fill="x")

for index, (name, spec, usage) in enumerate(FONT_SPECS, start=1):
    row = token_card.row(index)
    kit.Label(
        row,
        name,
        font=get_font(T.FONT_SMALL),
        text_color=T.COLOR_MUTED,
        width=140,
        anchor="w",
    ).pack(side="left", anchor="nw")
    kit.Label(
        row,
        usage,
        font=get_font(T.FONT_TINY),
        text_color=T.COLOR_FAINT,
        width=160,
        anchor="w",
    ).pack(side="left", anchor="nw")
    kit.Label(
        row,
        "星野铺子 · 0123 ABC",
        font=get_font(spec),
        text_color=T.COLOR_TEXT,
        anchor="w",
    ).pack(side="left", anchor="nw", padx=(8, 0))

# ------------------------------------------------------------ 字体族对比
installed = set(tkfont.families(app))
families = [name for name in FAMILY_HINTS if name in installed]

family_card = kit.Card(area, title="字体族对比")
family_card.pack(fill="x", pady=(12, 0))

if not families:
    kit.Label(family_card, "系统里没有候选字体族").pack(anchor="w", padx=16, pady=12)

for index, family in enumerate(families, start=1):
    row = family_card.row(index)
    kit.Label(
        row,
        family,
        font=get_font(T.FONT_SMALL),
        text_color=T.COLOR_MUTED,
        width=140,
        anchor="w",
    ).pack(side="left", anchor="nw")
    kit.Label(
        row,
        FAMILY_HINTS[family],
        font=get_font(T.FONT_TINY),
        text_color=T.COLOR_FAINT,
        width=220,
        anchor="w",
    ).pack(side="left", anchor="nw")
    kit.Label(
        row,
        "今天适合喝一杯手冲。",
        font=get_font((family, 15)),
        text_color=T.COLOR_TEXT,
        anchor="w",
    ).pack(side="left", anchor="nw", padx=(8, 0))

# ------------------------------------------------------------ 怎么改
how_card = kit.Card(area, title="怎么改")
how_card.pack(fill="x", pady=(12, 0))

kit.Label(
    how_card,
    "全局换字体：改 tokens.FONT_* 后重启程序；单个控件换字体：直接传 get_font(...)。",
).pack(anchor="w", padx=16, pady=(12, 6))

kit.Label(
    how_card,
    '# 全局：把所有令牌换成等线\n'
    'T.FONT_NAME = "等线"\n'
    'T.FONT_BODY = (T.FONT_NAME, 13)\n'
    '\n'
    '# 单个控件：只改这一个\n'
    'Label(row, "代码", font=get_font(("Consolas", 13)))',
    font=get_font(("Consolas", 12)),
    text_color=T.COLOR_MUTED,
    justify="left",
    anchor="w",
    copyable=True,
).pack(fill="x", padx=16, pady=(0, 14))

app.mainloop()
