# -*- coding: utf-8 -*-
"""图标：把 ``ctk_kit`` 的内置图标全部列出来，并演示注册与按钮用法。

图标由 ``ctk.icon()`` 从 ``ctk_kit/Icon`` 读取并染色，返回的 ``CTkImage``
自带浅色 / 深色两张，切换外观时自动换图。自定义图标用
``ctk.register_icon(名字, 路径)`` 注册，之后同样能按名字取。

按钮里的图标可以直接用 ``icon="名字"`` 传参（``icon_side`` 控制左右），
``IconButton(名字)`` 则是纯图标按钮；注册过的自定义图标同样按名字取。

运行::

    python examples/图标.py
"""

import tkinter as tk

import ctk_kit as kit

#: 图标显示尺寸（逻辑像素）。
ICON_SIZE = 26
#: 网格列数。
COLUMNS = 6
#: 浅色 / 深色外观下图标线条的颜色。
LIGHT_LINE = "#3a3f47"
DARK_LINE = "#d5dae1"
#: 分段按钮文字 → App.set_theme 的主题名（四个主题都是深色外观）。
THEMES = {"Mica": "mica", "毛玻璃": "frosted", "深空": "dark", "亚克力": "acrylic"}
THEME_NAMES = {value: label for label, value in THEMES.items()}

names = kit.icon_names()

app = kit.App(title="图标", size=(1040, 740), min_size=(720, 480), center=True)

page = kit.Frame(app)
page.pack(fill="both", expand=True, padx=24, pady=20)

header = kit.PageHeader(page, "图标")
header.info.set_text(f"ctk.icon_names() · {len(names)} 个 · 点击复制名称")

bar = kit.Frame(page)
bar.pack(fill="x", pady=(12, 0))

kit.Label(
    bar,
    text="全部来自 ctk_kit/Icon；自定义图标用 ctk.register_icon(名字, 路径)",
    text_color=("#5a6068", "#9aa3ad"),
).pack(side="left")


def switch_theme(segmented: kit.Segmented) -> None:
    """按分段按钮的选择切换窗口主题。"""
    app.set_theme(THEMES[segmented.get_label()])


theme = kit.Segmented(bar, values=list(THEMES), width=320, command=switch_theme)
theme.pack(side="right")
theme.set(THEME_NAMES.get(app.get_theme(), "Mica"))

# 注册一个自定义图标：实际项目换成自己的 PNG 路径，这里借内置 heart.png 演示。
kit.register_icon("brand", kit.icon_path("heart"))

samples = kit.Frame(page)
samples.pack(fill="x", pady=(10, 0))

download = kit.PrimaryButton(samples, "下载", icon="download", icon_side="left")
share = kit.SecondaryButton(samples, "分享", icon="share", icon_side="right")
brand = kit.PrimaryButton(samples, "品牌", icon="brand")
heart = kit.IconButton(samples, "heart")
trash = kit.IconButton(samples, "delete", tone="danger")
for button in (download, share, brand, heart, trash):
    button.pack(side="left", padx=(0, 8))

kit.Label(
    page,
    text=(
        'ctk.register_icon("brand", "D:/assets/brand.png")   # 注册自定义图标\n'
        'PrimaryButton(frame, "品牌", icon="brand")           # 按钮用 icon= 传名字\n'
        'IconButton(frame, "brand")                            # 纯图标按钮同样按名字取'
    ),
    font=("Consolas", 11),
    text_color=("#5a6068", "#9aa3ad"),
    justify="left",
    copyable=True,
).pack(fill="x", pady=(6, 0))

grid = kit.Scrollable(page)
grid.pack(fill="both", expand=True, pady=(12, 0))
for column in range(COLUMNS):
    grid.grid_columnconfigure(column, weight=1)


def copy_name(name: str) -> None:
    """点图标或名字：把图标名复制到剪贴板。"""
    app.clipboard_clear()
    app.clipboard_append(name)
    app.notify(f"已复制 {name}", level="success")


for index, name in enumerate(names):
    cell = kit.Frame(grid)
    cell.grid(
        row=index // COLUMNS,
        column=index % COLUMNS,
        sticky="nsew",
        padx=4,
        pady=4,
    )

    picture = kit.Label(
        cell,
        text="",
        image=kit.icon(name, ICON_SIZE, color=LIGHT_LINE, dark_color=DARK_LINE),
        width=ICON_SIZE + 10,
        height=ICON_SIZE + 10,
    )
    picture.pack(pady=(8, 4))

    caption = kit.Label(
        cell,
        text=name,
        font=("Microsoft YaHei UI", 11),
        text_color=("#5a6068", "#9aa3ad"),
    )
    caption.pack(pady=(0, 8))

    # CTkLabel 的 bind 被基类禁用了，走 tkinter 的绑定；文字用 Label.on_click。
    tk.Misc.bind(picture, "<Button-1>", lambda _event, n=name: copy_name(n))
    caption.on_click(lambda _event, n=name: copy_name(n))

app.mainloop()
