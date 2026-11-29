# -*- coding: utf-8 -*-
"""图标：把 ``ctk_kit/Icon`` 里的内置图标全部列出来，并支持深浅外观切换。

图标是单色 PNG，只有一版深色稿；这里按 alpha 通道分别染成深色 / 浅色两版，
交给 ``CTkImage`` 的 ``light_image`` / ``dark_image``，切外观时自动换图。

运行::

    python examples/图标.py
"""

from pathlib import Path
import tkinter as tk

import customtkinter as ctk
from PIL import Image

import ctk_kit as kit

#: 内置图标目录：examples 的上一级就是仓库根。
ICON_DIR = Path(__file__).resolve().parents[1] / "ctk_kit" / "Icon"
#: 图标显示尺寸（逻辑像素）。
ICON_SIZE = 26
#: 网格列数。
COLUMNS = 6
#: 深色外观下图标线条的颜色；浅色外观用深一点的灰。
LIGHT_LINE = "#3a3f47"
DARK_LINE = "#d5dae1"


def tinted(path: Path, color: str) -> Image.Image:
    """把单色图标的线条换成 ``color``，保留透明边缘。"""
    image = Image.open(path).convert("RGBA")
    solid = Image.new("RGBA", image.size, color)
    solid.putalpha(image.getchannel("A"))
    return solid


icon_paths = sorted(ICON_DIR.glob("*.png"))

app = kit.App(title="图标", size=(1040, 740), min_size=(720, 480), center=True)

page = kit.Frame(app)
page.pack(fill="both", expand=True, padx=24, pady=20)

header = kit.PageHeader(page, "图标")
header.info.set_text(f"ctk_kit/Icon · {len(icon_paths)} 个 · 点击复制名称")

bar = kit.Frame(page)
bar.pack(fill="x", pady=(12, 0))

kit.Label(
    bar,
    text=f"共 {len(icon_paths)} 个图标，全部来自 ctk_kit 内置图标目录",
    text_color=("#5a6068", "#9aa3ad"),
).pack(side="left")


def switch_theme(segmented: kit.Segmented) -> None:
    """按分段按钮的选择切深浅外观；图标由 CTkImage 自动换图。"""
    mode = "dark" if segmented.get_label() == "深色" else "light"
    app.set_appearance_mode(mode)


theme = kit.Segmented(bar, values=["浅色", "深色"], width=176, command=switch_theme)
theme.pack(side="right")
theme.set("深色" if kit.get_appearance_mode() == "Dark" else "浅色")

grid = kit.Scrollable(page)
grid.pack(fill="both", expand=True, pady=(12, 0))
for column in range(COLUMNS):
    grid.grid_columnconfigure(column, weight=1)


def copy_name(name: str) -> None:
    """点图标或名字：把图标名复制到剪贴板。"""
    app.clipboard_clear()
    app.clipboard_append(name)
    app.notify(f"已复制 {name}", level="success")


for index, path in enumerate(icon_paths):
    name = path.stem
    cell = kit.Frame(grid)
    cell.grid(
        row=index // COLUMNS,
        column=index % COLUMNS,
        sticky="nsew",
        padx=4,
        pady=4,
    )

    image = ctk.CTkImage(
        light_image=tinted(path, LIGHT_LINE),
        dark_image=tinted(path, DARK_LINE),
        size=(ICON_SIZE, ICON_SIZE),
    )
    picture = ctk.CTkLabel(cell, text="", image=image, width=ICON_SIZE + 10,
                           height=ICON_SIZE + 10)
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
