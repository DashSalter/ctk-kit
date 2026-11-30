# -*- coding: utf-8 -*-
"""表格右键菜单：按落点区分整表 / 行 / 列。

右键落在哪，菜单就只给哪一层的操作：

* 表头某一列 → 按这列排序；
* 数据行里的某一格 → 复制单元格、复制整行；
* 表格空白 → 整表的导出 / 清空。

两种表格的入口不同：

* 普通 ``Table``：``ctk.attach_menu(table, [...], deep=True, before_show=...)``；
  在 ``before_show`` 里用 ``table.area_at(event)`` 拿到 ``(区域, 行, 列)``，
  ``menu.clear()`` 后重建。也可以用 ``row_at()`` / ``column_at()`` /
  ``cell_at()`` 自己算。
* ``CrudTable``：构造时传 ``menu_hook``，每次右键弹出前收到
  ``ctk.MenuTarget(area, row, column)``；先 ``crud.reset_menu()`` 恢复默认
  增删改，再按 ``area`` 追加或改造成本层的菜单。
"""

import ctk_kit as ctk

PEOPLE = [
    ["陈一", "研发", "前端工程师"],
    ["林二", "设计", "交互设计师"],
    ["周三", "运营", "内容运营"],
    ["吴四", "研发", "后端工程师"],
]

COLUMNS = [("姓名", 140), ("部门", 140), ("角色", None)]

app = ctk.App(title="表格右键菜单", size=(960, 800))

page = ctk.Frame(app)
page.pack(fill="both", expand=True, padx=24, pady=20)

header = ctk.PageHeader(page, "表格右键菜单")
header.info.set_text("表头排序 · 行内复制 · 空白处整表操作")


# ---- 普通 Table：before_show 按落点重建菜单 ------------------------------
def build_plain() -> None:
    """attach_menu + area_at：没有内置菜单的表格自己控制每一层。"""
    card = ctk.Card(page, inside_title="普通 Table：自己挂菜单")
    card.pack(fill="both", expand=True)

    table = ctk.Table(
        card.row(1, fill="both", expand=True, padx=16, pady=(12, 8)),
        columns=COLUMNS,
        max_visible_rows=4,
    )
    table.set_rows([list(row) for row in PEOPLE])
    table.pack(fill="both", expand=True)

    def sort_by(column: int) -> None:
        rows = table.rows()
        rows.sort(key=lambda row: row[column])
        table.set_rows(rows)
        app.notify(f"已按「{COLUMNS[column][0]}」排序", level="success")

    def before_show(menu: ctk.ContextMenu, event) -> None:
        """每次弹出前：先看清落点，再决定给哪些项。"""
        menu.clear()
        area, row, column = table.area_at(event)
        if area == "header" and column is not None:
            menu.add_command(
                f"按「{COLUMNS[column][0]}」升序", lambda _s: sort_by(column)
            )
        elif area == "cell" and row is not None and column is not None:
            text = table.rows()[row][column]

            def copy_cell(_source: ctk.Table) -> None:
                app.clipboard_clear()
                app.clipboard_append(text)
                app.notify(f"已复制：{text}", level="success")

            def copy_row(_source: ctk.Table) -> None:
                app.clipboard_clear()
                app.clipboard_append("\t".join(table.rows()[row]))
                app.notify(f"已复制第 {row + 1} 行", level="success")

            menu.add_command("复制单元格", copy_cell)
            menu.add_command("复制整行", copy_row)
        else:
            def export_all(_source: ctk.Table) -> None:
                print("导出", table.rows())
                app.notify(f"已导出 {len(table.rows())} 行", level="success")

            menu.add_command("导出全部行", export_all)

    ctk.attach_menu(table, deep=True, before_show=before_show)

    ctk.HintLabel(
        card,
        "area_at(event) 返回 (header / cell / empty, 行, 列)；deep=True 让单元格也能弹。",
    ).pack(fill="x", padx=16, pady=(0, 14))


# ---- CrudTable：menu_hook 按落点调整默认菜单 -----------------------------
def build_crud() -> None:
    """menu_hook：默认增删改保留，表头换成列操作，行内追加自定义项。"""
    card = ctk.Card(page, inside_title="CrudTable：menu_hook 区分落点")
    card.pack(fill="both", expand=True, pady=(12, 0))

    def on_menu(target: ctk.MenuTarget) -> None:
        """弹出前调用：target.area 是 row / header / empty。"""
        crud.reset_menu()
        if target.area == "header" and target.column is not None:
            column = target.column
            title = COLUMNS[column][0]
            crud.menu.clear()
            crud.menu.add_command(
                f"按「{title}」升序", lambda _s: sort_by(column)
            )
            crud.menu.add_command(
                f"按「{title}」降序", lambda _s: sort_by(column, True)
            )
        elif target.area == "row":
            crud.menu.add_separator()
            crud.menu.add_command("复制整行", copy_row, enabled=has_row)
            crud.menu.add_command("置顶到第一行", move_to_top, enabled=has_row)

    crud = ctk.CrudTable(
        card.row(1, fill="both", expand=True, padx=16, pady=(12, 8)),
        columns=COLUMNS,
        rows=[list(row) for row in PEOPLE],
        max_visible_rows=4,
        menu_hook=on_menu,
    )
    crud.pack(fill="both", expand=True)

    def sort_by(column: int, reverse: bool = False) -> None:
        rows = crud.rows()
        rows.sort(key=lambda row: row[column], reverse=reverse)
        crud.set_rows(rows)
        app.notify("已排序", level="success")

    def has_row(source: ctk.Table) -> bool:
        return source.get_selected() is not None

    def copy_row(_source: ctk.Table) -> None:
        index = crud.table.get_selected()
        if index is None:
            return
        app.clipboard_clear()
        app.clipboard_append("\t".join(crud.rows()[index]))
        app.notify("已复制整行", level="success")

    def move_to_top(_source: ctk.Table) -> None:
        index = crud.table.get_selected()
        if index is None:
            return
        data = crud.rows()
        data.insert(0, data.pop(index))
        crud.set_rows(data)
        crud.table.select(0)
        app.notify("已置顶", level="success")

    ctk.HintLabel(
        card,
        "row：选中行 + 默认增删改 + 自定义项；header：只给这一列的操作；empty：默认增删改。",
    ).pack(fill="x", padx=16, pady=(0, 14))


# ---- 多级菜单：add_submenu ----------------------------------------------
def build_submenu() -> None:
    """一个菜单里再弹下一个菜单：支持多层嵌套、子菜单分隔线。"""
    card = ctk.Card(page, inside_title="多级菜单：add_submenu")
    card.pack(fill="x", pady=(12, 0))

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

    ctk.HintLabel(
        card,
        'add_submenu(文字, [...])；"-" 是子菜单里的分隔线，项写 (文字, [...]) 还能再套一层。',
    ).pack(fill="x", padx=16, pady=(0, 14))


build_plain()
build_crud()
build_submenu()
app.mainloop()
