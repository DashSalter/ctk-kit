"""基础容器：带 ``row()`` 的 ``CTkFrame`` 与默认透明底的 ``Frame``。

``Frame`` 默认透明底，按编号分行排版由 ``RowHost`` 提供。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any

import customtkinter as ctk

from .chain import Chainable
from .layout import RowHost

__all__ = ["CTkFrame", "Frame"]


class CTkFrame(Chainable, RowHost, ctk.CTkFrame):
    """带 ``row()`` 的 ``CTkFrame``，其余参数与原生一致。

    混入 :class:`~ctk_kit.chain.Chainable`，使 ``pack()`` 等返回控件自身以便类型提示。
    """


class Frame(CTkFrame):
    """纯布局容器，默认 ``fg_color="transparent"``，同样带 ``row()``。

    其余参数与 ``CTkFrame`` 一致；显式传 ``fg_color`` 可覆盖透明底。
    """

    def __init__(self, master: tk.Misc, **kwargs: Any) -> None:
        """建透明底布局容器；显式 ``fg_color`` 可覆盖默认值。"""
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
