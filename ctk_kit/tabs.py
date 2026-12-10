"""标签页：把 ``CTkTabview`` 套成本库的配色和圆角。

``tab(name)`` 是 ``CTkTabview.tab()`` 的别名，``add`` / ``set`` / ``get`` 用法一致。
"""

from __future__ import annotations

import tkinter as tk
from typing import Any, Sequence

import customtkinter as ctk

from . import tokens as T
from .fonts import get_font
from .sugar import Valuable


class Tabs(Valuable, ctk.CTkTabview):
    """统一样式的标签页容器。

    参数:
        master: 父容器。
        values: 标签文字，按显示顺序排列；非空时默认选中第一个。
        command: 切换标签时的回调，参数是标签文字。
        width / height: 整体尺寸；高度默认 260。
        border_width: 外框宽度，默认 1；传 0 不画外框。
        **kwargs: 透传给 ``CTkTabview``，显式传同名样式参数可覆盖。
    """

    def __init__(
        self,
        master: tk.Misc,
        *,
        values: Sequence[str] = (),
        command: Any = None,
        width: int = 420,
        height: int = 260,
        border_width: int = 1,
        **kwargs: Any,
    ) -> None:
        """建标签页容器；``values`` 里的标签会依次加进去。"""
        self._user_command = command
        kwargs.setdefault("fg_color", T.COLOR_CARD)
        kwargs.setdefault("border_width", border_width)
        kwargs.setdefault("border_color", T.COLOR_BORDER)
        kwargs.setdefault("corner_radius", T.RADIUS_MEDIUM)
        kwargs.setdefault("segmented_button_fg_color", T.COLOR_SOFT)
        kwargs.setdefault("segmented_button_selected_color", T.COLOR_ACTIVE)
        kwargs.setdefault("segmented_button_selected_hover_color", T.COLOR_ACTIVE_HOVER)
        kwargs.setdefault("segmented_button_unselected_color", T.COLOR_SOFT)
        kwargs.setdefault("segmented_button_unselected_hover_color", T.COLOR_SOFT_HOVER)
        kwargs.setdefault("text_color", T.COLOR_TEXT)
        # CTkTabview 没有 segmented_button_font 参数：字体在窗口建好后直接设到
        # 内部的分段按钮上，避免不同 customtkinter 版本直接报不支持的参数。
        # 回调不带参数；包一层，按文档把当前标签文字传出去。
        super().__init__(
            master, width=width, height=height, command=self._tab_changed, **kwargs
        )
        # 画布实际尺寸与按缩放算出的绘制尺寸可能差 1px，右/下会露出父容器颜色；
        # 画布分到尺寸后按真实像素补画一次。
        self._canvas.bind("<Configure>", self._on_canvas_configure, add="+")
        try:
            self._segmented_button.configure(font=get_font(T.FONT_SMALL))
        except Exception:  # noqa: BLE001 - 内部结构变了就保持默认字体
            pass

        for name in values:
            self.add(name)
        if values:
            # 初始选中第一个标签，但不触发用户的 command
            saved = self._user_command
            self._user_command = None
            try:
                self.set(values[0])
            finally:
                self._user_command = saved

    # ---- 对外 ----
    def configure(self, **kwargs: Any) -> None:
        """改属性；``command=`` 换切换回调，其余透传给 ``CTkTabview``。"""
        if "command" in kwargs:
            self._user_command = kwargs.pop("command")
        super().configure(**kwargs)

    def tab(self, name: str) -> Any:
        """取标签页的内容容器；``CTkTabview.tab`` 的别名。"""
        return super().tab(name)

    def set(self, name: str) -> None:
        """切换标签，并把选中标签的文字改成白色。"""
        super().set(name)
        self._paint(name)

    def add(self, name: str) -> Any:
        """加一个标签页；返回内容容器。"""
        frame = super().add(name)
        self._paint(self.get())
        return frame

    # ---- 内部 ----
    def _draw(self, no_color_updates: bool = False) -> None:
        """按画布实际尺寸补画，填掉右/下 1px 的缝。"""
        super()._draw(no_color_updates)
        self._fill_canvas()

    def _on_canvas_configure(self, _event: Any = None) -> None:
        """画布尺寸变化后按真实像素重画。"""
        if self._fill_canvas():
            # 补画时新建了图元，重新上色后再补一次
            super()._draw(no_color_updates=False)
            self._fill_canvas()

    def _fill_canvas(self) -> bool:
        """用画布真实像素画圆角矩形；返回是否新建了图元。"""
        canvas = self._canvas
        try:
            width, height = canvas.winfo_width(), canvas.winfo_height()
        except tk.TclError:
            return False
        if width <= 1 or height <= 1:
            return False
        return self._draw_engine.draw_rounded_rect_with_border(
            width,
            height,
            self._apply_widget_scaling(self._corner_radius),
            self._apply_widget_scaling(self._border_width),
        )

    def _set_grid_segmented_button(self) -> None:
        """标签按钮铺满整行：``CTkTabview`` 默认只按文字宽度居中摆放。"""
        self._segmented_button.grid(
            row=1,
            rowspan=2,
            column=0,
            columnspan=1,
            padx=self._apply_widget_scaling(self._corner_radius),
            sticky="nsew",
        )

    def _tab_changed(self) -> None:
        """``CTkTabview`` 切换后回调：把当前标签文字转给用户回调。"""
        if self._user_command is not None:
            self._user_command(self.get())

    def _paint(self, current: str) -> None:
        """给选中的标签上白字，其余标签用常规文字色。"""
        buttons = getattr(
            getattr(self, "_segmented_button", None), "_buttons_dict", {}
        )
        for name, button in buttons.items():
            try:
                button.configure(
                    text_color=(
                        T.COLOR_ACCENT_TEXT if name == current else T.COLOR_TEXT
                    )
                )
            except Exception:  # noqa: BLE001 - 控件可能已经销毁
                continue
