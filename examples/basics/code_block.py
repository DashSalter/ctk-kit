"""示例页的代码标注：短示例跟在控件后面，长示例收进「查看实现」弹窗。

页面里的代码示例不再用整块的 ``CodePanel``，统一用这里的小工具生成：
``Label(copyable=True)``，点一下或右键就能复制，悬停时文字提亮。::

    side_code(row, 'DropField(row, values=["全部", "账号"])')
    under_code(box, 'PathField(frame, mode="folder")')

卡片右下角的纯图标按钮用 :func:`code_button`：悬停显示「查看实现」，
点开弹窗里是可自由复制的大文本框，底部有「退出」和「复制全部」。

多行示例直接用三引号字符串，每行尽量不超过 80 个字符，免得被卡片裁掉。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any

from ctk_kit import (
    ChildWindow,
    IconButton,
    Label,
    PrimaryButton,
    Row,
    SecondaryButton,
    TextArea,
    Tooltip,
    notify,
    tokens as T,
)

#: 调用示例的字体：等宽但小一号，跟在控件旁边不抢视线。
INLINE_CODE_FONT = ("Consolas", 12)


def code_popup(master: tk.Misc, code: str, *, title: str = "示例代码") -> ChildWindow:
    """弹一个可自由复制代码的窗口；返回窗口对象，调用方可以提前关掉。"""
    parent = master.winfo_toplevel()
    win = ChildWindow(parent, title=title, width=760, height=560)

    editor = TextArea(
        win,
        height=400,
        show_counter=False,
        font=("Consolas", 13),
    )
    editor.pack(fill="both", expand=True, padx=16, pady=(16, 8))
    editor.set(code)

    actions = Row(win)
    actions.pack(fill="x", padx=16, pady=(0, 16))

    def copy_all() -> None:
        text = editor.get()
        win.clipboard_clear()
        win.clipboard_append(text)
        notify(win, "已复制全部代码", level="success")

    PrimaryButton(actions, "复制全部", command=copy_all).pack(side="right")
    SecondaryButton(actions, "退出", command=win.close).pack(side="right", padx=(0, 8))
    win.show()
    return win


def code_button(
    master: tk.Misc,
    code: str,
    *,
    title: str = "示例代码",
    tooltip: str = "查看实现",
    size: int = 30,
) -> IconButton:
    """卡片右下角的「查看实现」：link 图标按钮，悬停提示，点开代码弹窗。"""
    button = IconButton(
        master,
        "link",
        size=size,
        icon_size=15,
        command=lambda: code_popup(master, code, title=title),
    )
    Tooltip(button, tooltip, delay=300)
    return button


def code_label(master: tk.Misc, code: str, **kwargs: Any) -> Label:
    """建一个可复制的代码标签（还没摆位）。"""
    font = kwargs.pop("font", INLINE_CODE_FONT)
    color = kwargs.pop("text_color", T.COLOR_MUTED)
    label = Label(
        master,
        text=code,
        font=font,
        text_color=color,
        anchor="w",
        justify="left",
        copyable=True,
        **kwargs,
    )
    label.on_enter(lambda _event: label.configure(text_color=T.COLOR_TEXT))
    label.on_leave(lambda _event: label.configure(text_color=color))
    return label


def side_code(
    master: tk.Misc,
    code: str,
    *,
    padx: tuple[int, int] = (16, 0),
    **kwargs: Any,
) -> Label:
    """把较短的示例放在控件右侧（同一个 row 里）。"""
    label = code_label(master, code, **kwargs)
    label.pack(side="left", padx=padx)
    return label


def under_code(
    master: tk.Misc,
    code: str,
    *,
    padx: int = 16,
    pady: tuple[int, int] = (0, 10),
    **kwargs: Any,
) -> Label:
    """把示例放在控件（或整组控件）下面，占满一行。"""
    label = code_label(master, code, **kwargs)
    label.pack(fill="x", padx=padx, pady=pady)
    return label
