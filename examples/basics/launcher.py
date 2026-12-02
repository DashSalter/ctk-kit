"""示例页启动器：一屏按钮，点哪个就单独打开哪个页面。

每个按钮用独立进程运行 ``python window.py 页面名``；``window.py`` 在带页面名
参数时走单页模式——窗口里**只有这一页**，不建侧边栏，也不建其它页面。

关掉页面窗口就等于结束那次运行，启动器本身不受影响。

用法::

    python examples/basics/launcher.py
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from ctk_kit import App, CTkButton, Label, tokens as T
from ctk_kit.fonts import get_font

from window import HIDDEN_PAGES, PAGES

_HERE = Path(__file__).resolve().parent
_WINDOW = _HERE / "window.py"
#: 每行几个页面按钮。
_COLUMNS = 3


def _open_page(name: str) -> None:
    """用独立进程打开 ``name`` 这一页（单页模式，无侧边栏）。"""
    subprocess.Popen([sys.executable, str(_WINDOW), name], cwd=str(_HERE))


def _place_pages(parent: App, names: list[str], start_row: int) -> int:
    """把页面按钮按网格铺开，返回下一行行号。"""
    for offset, name in enumerate(names):
        row = start_row + offset // _COLUMNS
        column = offset % _COLUMNS
        CTkButton(
            parent,
            text=name,
            command=lambda page=name: _open_page(page),
        ).grid(row=row, column=column, sticky="ew", padx=8, pady=6)
    return start_row + (len(names) + _COLUMNS - 1) // _COLUMNS


def main() -> None:
    """建启动器窗口：可见页一组、隐藏页一组。"""
    app = App(
        title="示例页启动器",
        size=(760, 640),
        min_size=(560, 420),
        center=True,
    )

    Label(
        app,
        "示例页启动器",
        font=get_font((T.FONT_NAME, 20, "bold")),
        anchor="w",
    ).grid(row=0, column=0, columnspan=_COLUMNS, sticky="w", padx=24, pady=(22, 2))
    Label(
        app,
        "点按钮单独打开一页；窗口里只有该页面，关掉即退出",
        text_color=T.COLOR_MUTED,
        anchor="w",
    ).grid(row=1, column=0, columnspan=_COLUMNS, sticky="w", padx=24, pady=(0, 18))

    for column in range(_COLUMNS):
        app.grid_columnconfigure(column, weight=1, uniform="page")

    next_row = _place_pages(app, list(PAGES), 2)
    Label(
        app,
        "隐藏页（示例窗口里的头像 / 齿轮进入）",
        text_color=T.COLOR_MUTED,
        anchor="w",
    ).grid(
        row=next_row, column=0, columnspan=_COLUMNS,
        sticky="w", padx=24, pady=(12, 4),
    )
    next_row = _place_pages(app, list(HIDDEN_PAGES), next_row + 1)
    # 多余高度留在底部，按钮始终贴着顶部排
    app.grid_rowconfigure(next_row, weight=1)

    app.mainloop()


if __name__ == "__main__":
    main()
