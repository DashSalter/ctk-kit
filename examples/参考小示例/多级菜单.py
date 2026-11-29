# -*- coding: utf-8 -*-
"""多级菜单：一个菜单里再弹出下一级菜单。

``ContextMenu.add_submenu(文字, [...])`` 追加一个子菜单项，右侧带 ``›``；
点一下或悬停就在右边再弹一级。子菜单里的写法和普通菜单一样：

* ``(文字, 函数)``：普通项；
* ``"-"``：分隔线；
* ``(文字, [...])``：再套一层。

运行::

    python examples/参考小示例/多级菜单.py
"""

import tkinter as tk

import ctk_kit as ctk

app = ctk.App(title="多级菜单", size=(820, 600), center=True)

page = ctk.Frame(app)
page.pack(fill="both", expand=True, padx=24, pady=20)

header = ctk.PageHeader(page, "多级菜单")
header.info.set_text('add_submenu(文字, [...]) · 支持分隔线 · 最多演示到三级')

card = ctk.Card(page, inside_title="一个菜单，多级选择")
card.pack(fill="both", expand=True)

menu = ctk.ContextMenu(card)
menu.add_command("刷新", lambda _s: app.notify("已刷新", level="success"))
menu.add_separator()
menu.add_submenu(
    "导出",
    [
        ("导出 CSV", lambda _s: app.notify("导出 CSV", level="success")),
        ("导出 Excel", lambda _s: app.notify("导出 Excel", level="success")),
        "-",
        (
            "图片",
            [
                ("导出 PNG", lambda _s: app.notify("导出 PNG", level="success")),
                ("导出 JPG", lambda _s: app.notify("导出 JPG", level="success")),
            ],
        ),
    ],
)
menu.add_submenu(
    "排序",
    [
        ("按姓名", lambda _s: app.notify("按姓名排序", level="success")),
        ("按部门", lambda _s: app.notify("按部门排序", level="success")),
    ],
)

row = card.row(1, fill="x", padx=16, pady=(12, 8))
button = ctk.SecondaryButton(row, "打开多级菜单", width=164)
button.pack(side="left")
button.configure(
    command=lambda: menu.show(
        button.winfo_rootx(),
        button.winfo_rooty() + button.winfo_height() + 4,
        source=button,
    )
)

area = ctk.Label(
    row,
    text="也可以在这行文字上点右键",
    text_color=ctk.tokens.COLOR_TEXT_SOFT,
)
area.pack(side="left", padx=(12, 0))
tk.Misc.bind(area, "<Button-3>", lambda event: menu.show(event.x_root, event.y_root))

ctk.HintLabel(
    card,
    '「导出」里还有一层「图片」；子菜单里 "-" 是分隔线，项写成 (文字, [...]) 可以继续往下套。',
).pack(fill="x", padx=16, pady=(0, 14))

app.mainloop()
