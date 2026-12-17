"""按钮组侧边栏：最外层每一项都是可展开的分组，展开后直接放一个按钮组。

每项写法：``("组名", [子项...], "可选图标")``，子项就是 :class:`ctk_kit.SideGroup`
的写法——``("文字",)`` 或 ``("文字", "图标名")``。

取值和 :class:`ctk_kit.SideGroup` 一致：``get()`` / ``get_label()`` / ``set()``，
所以 ``PageSwitcher.bind(bar)`` 可以直接切页，切页时也会自动展开并高亮。
"""

from __future__ import annotations

import contextlib
import time
import tkinter as tk
from typing import Any, Callable, Optional, Sequence

import customtkinter as ctk

from . import tokens as T
from .icons import icon, icon_path
from .side_group import SideGroup
from .theme import color_of

__all__ = ["SideGroupBar"]

#: 切换回调：收到控件本身，用 ``get()`` / ``get_label()`` 取值。
BarCommand = Optional[Callable[["SideGroupBar"], None]]

#: 展开行高度、行间距、子按钮组缩进（逻辑像素）。
_ITEM_HEIGHT = 32
_GAP = 1
_INDENT = 14
#: 左侧图标与展开箭头的边长。
_ICON_SIZE = 15
_ARROW_SIZE = 14
#: 默认宽度。
_DEFAULT_WIDTH = 168
#: 展开 / 收起动画时长与帧间隔（毫秒）。
_EXPAND_MS = 150
_STEP_MS = 16
#: 箭头旋转的帧数（0° → 90°，均匀取点）。
_ARROW_FRAMES = 7


def _split_item(item: Sequence[Any]) -> tuple[str, str, Optional[list]]:
    """把一项规整成「文字 / 图标名 / 子项列表」；子项列表为 ``None`` 表示不是分组。"""
    label = str(item[0])
    icon_name = ""
    children: Optional[list] = None
    for part in item[1:]:
        if isinstance(part, (list, tuple)):
            children = list(part)
        elif isinstance(part, str):
            icon_name = part
    return label, icon_name, children


def _pointer_inside(widget: tk.Misc) -> bool:
    """指针此刻是否落在控件范围内；控件已销毁时按不在处理。"""
    try:
        x, y = widget.winfo_pointerxy()
        left, top = widget.winfo_rootx(), widget.winfo_rooty()
        return (
            left <= x < left + widget.winfo_width()
            and top <= y < top + widget.winfo_height()
        )
    except tk.TclError:
        return False


class SideGroupBar(ctk.CTkFrame):
    """竖排的可展开分组，每组展开后是一个 :class:`SideGroup`。

    参数:
        master: 父容器。
        items: 分组项，写法 ``("组名", [子项...], "可选图标")``。
        value: 初始选中项（子项文字）；不传则不选中任何项。
        command: 切换回调，参数是控件本身；``PageSwitcher.bind()`` 会接管它。
        width: 每行宽度（像素），默认 168。
        item_height: 每行高度（像素），默认 32。
        gap: 行与行、行与展开内容之间的纵向间距（像素），默认 1。
        font: 字体规格，默认 :data:`tokens.FONT_BODY`。
        fg_color: 整栏背景色，默认 ``"transparent"`` 跟随父容器；
            传颜色（如 ``tokens.COLOR_SIDE`` / ``tokens.COLOR_BG``）时
            内部箭头和子按钮组会一起用这个底色。
        **kwargs: 透传给外层 ``CTkFrame``。
    """

    def __init__(
        self,
        master: Any,
        items: Sequence[Sequence[Any]] = (),
        *,
        value: Any = None,
        command: BarCommand = None,
        width: int = _DEFAULT_WIDTH,
        item_height: int = _ITEM_HEIGHT,
        gap: int = _GAP,
        font: T.FontSpec = T.FONT_BODY,
        fg_color: Any = "transparent",
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("corner_radius", 0)
        super().__init__(master, fg_color=fg_color, **kwargs)
        self._command = command
        self._width = max(80, int(width))
        self._item_height = max(20, int(item_height))
        # 行与行、行与展开内容之间的纵向间距，可整体调紧 / 调松
        self._gap = max(0, int(gap))
        self._font = font
        self._items = [tuple(item) for item in items]
        #: 组名 → 展开行（按钮、箭头、是否展开）
        self._headers: dict[str, dict] = {}
        #: 组名 → 展开后的按钮组
        self._groups: dict[str, SideGroup] = {}
        #: 组名 → 子项文字，用于 set() 反查
        self._values: dict[str, list[str]] = {}
        self._selected = ""
        # 箭头从 0°（向右）转到 90°（向下）的一组帧，展开时逐帧切换
        self._arrow_frames = self._make_arrow_frames()
        self._build()
        if value is not None:
            self.set(value)

    # ---- 构造 ----
    def _build(self) -> None:
        """每个最外层项都建一个展开行 + 一组子按钮；默认全部收起。"""
        for item in self._items:
            label, icon_name, children = _split_item(item)
            if children is None:
                raise ValueError(
                    '按钮组侧边栏的最外层必须是分组：("组名", [子项...])'
                )
            button = self._make_button(label, icon_name)
            button.pack(fill="x", pady=(0, self._gap))
            # 箭头叠在按钮最右边：按钮只有一个 image 槽，留给分组图标
            arrow = ctk.CTkLabel(
                button,
                text="",
                image=self._arrow_frames[0],
                fg_color=self._base_bg(),
            )
            arrow.place(relx=1.0, x=-10, rely=0.5, anchor="e")
            arrow.bind(
                "<ButtonRelease-1>", lambda _e, name=label: self._on_click(name)
            )
            self._bind_arrow_hover(button, arrow)

            values: list[str] = []
            images: list[str] = []
            for child in children:
                child_label, child_icon, grand = _split_item(child)
                if grand is not None:
                    raise ValueError("按钮组侧边栏只支持两层：分组里不能再放分组")
                values.append(child_label)
                images.append(child_icon)
            # 子按钮组放进一个高度可变的容器：动画只改容器高度，内容被裁切露出
            holder = ctk.CTkFrame(self, fg_color="transparent", height=0, width=0)
            holder.pack_propagate(False)
            group = SideGroup(
                holder,
                values,
                images=images if all(images) else None,
                item_height=self._item_height,
                width=self._width - _INDENT,
                font=self._font,
                allow_empty=True,
                command=self._on_group_pick,
            )
            group.pack(fill="x")
            # SideGroup 按父容器推底色，这里父级是透明栏：手动对齐成同一块底色
            group._canvas.configure(bg=self._base_bg())
            self._groups[label] = group
            self._values[label] = values
            self._headers[label] = {
                "button": button,
                "arrow": arrow,
                "holder": holder,
                "expanded": False,
                "height": 0.0,
                "job": None,
            }

    def _make_button(self, label: str, icon_name: str) -> ctk.CTkButton:
        """建一行展开按钮；图标在左，展开箭头另外叠在右。"""
        image = None
        if icon_name:
            image = icon(
                icon_name, _ICON_SIZE,
                color=T.COLOR_MUTED, dark_color=T.COLOR_TEXT_SOFT,
            )
        button = ctk.CTkButton(
            self,
            text=label,
            image=image,
            compound="left",
            anchor="w",
            width=self._width,
            height=self._item_height,
            corner_radius=T.RADIUS_SMALL,
            fg_color="transparent",
            hover_color=color_of(T.COLOR_HOVER_FAINT),
            text_color=color_of(T.COLOR_TEXT_SOFT),
            font=self._font,
            command=lambda name=label: self._on_click(name),
        )

        # 内置实现是「按下松开才触发」，且带一下闪色；这里保留松开触发，
        # 但去掉闪动，箭头标签的背景才能和整行保持一致。
        def released(_event: Any = None) -> None:
            if button._state != "disabled" and button._command is not None:
                button._command()

        for target in (button._canvas, button._text_label, button._image_label):
            if target is None:
                continue
            target.unbind("<Button-1>")
            target.unbind("<ButtonRelease-1>")
            target.bind("<ButtonRelease-1>", released)
        return button

    def _make_arrow_frames(self) -> list[ctk.CTkImage]:
        """把 chevron-right 染成主题色，按 15° 一档旋转出一组帧。"""
        from PIL import Image

        resample = getattr(Image, "Resampling", Image).BICUBIC

        def tinted(color: str) -> Any:
            """和 :func:`ctk_kit.icons.icon` 同一套做法：按 alpha 上色。"""
            source = Image.open(icon_path("chevron-right")).convert("RGBA")
            side = min(_ARROW_SIZE * 4, max(source.width, source.height))
            if source.size != (side, side):
                source = source.resize((side, side), Image.LANCZOS)
            layer = Image.new("RGBA", source.size, color)
            layer.putalpha(source.getchannel("A"))
            return layer

        light = tinted(T.COLOR_MUTED)
        dark = tinted(T.COLOR_TEXT_SOFT)
        step = 90 / (_ARROW_FRAMES - 1)
        frames: list[ctk.CTkImage] = []
        for index in range(_ARROW_FRAMES):
            angle = step * index
            frames.append(
                ctk.CTkImage(
                    light_image=(
                        light.rotate(-angle, resample) if angle else light
                    ),
                    dark_image=dark.rotate(-angle, resample) if angle else dark,
                    size=(_ARROW_SIZE, _ARROW_SIZE),
                )
            )
        return frames

    def _base_bg(self) -> str:
        """箭头标签的底色：优先用整栏自身底色，透明时再往上找不透明容器。"""
        widget: Any = self
        while widget is not None:
            try:
                value = widget.cget("fg_color")
            except Exception:  # noqa: BLE001 - 原生控件没有 fg_color
                value = None
            if isinstance(value, (tuple, list)) and len(value) == 2:
                return color_of(value)
            if isinstance(value, str) and value and value != "transparent":
                return value
            widget = getattr(widget, "master", None)
        return color_of(T.COLOR_CARD)

    def _bind_arrow_hover(self, button: ctk.CTkButton, arrow: ctk.CTkLabel) -> None:
        """箭头是叠在按钮上的标签：进出时把整行底色和箭头底色一起对齐。"""
        hover = color_of(T.COLOR_HOVER_FAINT)

        def enter(_event: Any = None) -> None:
            arrow.configure(fg_color=hover)
            with contextlib.suppress(Exception):
                button._on_enter()

        def leave(_event: Any = None) -> None:
            # 指针只是从按钮划到箭头上：整行仍算悬停
            if _pointer_inside(button):
                enter()
                return
            with contextlib.suppress(Exception):
                button._on_leave()
            arrow.configure(fg_color=self._base_bg())

        for target in (button, arrow):
            target.bind("<Enter>", enter, add="+")
            target.bind("<Leave>", leave, add="+")

    # ---- 公共 API ----
    def get(self) -> Any:
        """当前选中的子项文字；没有选中时返回空字符串。"""
        return self._selected

    def get_label(self) -> str:
        """当前选中子项显示的文字。"""
        return self._selected

    def set(self, value: Any) -> None:
        """选中 ``value``（子项文字）并触发 ``command``；会自动展开所在分组。"""
        label = str(value)
        for group_label, values in self._values.items():
            if label not in values:
                continue
            self.expand(group_label, True)
            group = self._groups[group_label]
            if group.get_label() == label:
                self._selected = label
                for other in self._groups.values():
                    if other is not group:
                        other.clear()
            else:
                group.set(label)  # 会回调 _on_group_pick
            return

    def expand(self, label: str, expanded: bool = True) -> None:
        """展开 / 收起 ``label`` 这个分组；高度和箭头都带动画。"""
        header = self._headers.get(label)
        if header is None:
            return
        expanded = bool(expanded)
        if expanded == header["expanded"]:
            return
        header["expanded"] = expanded
        self._refresh()
        if expanded:
            # after=header：收起再展开时仍排在这一行下面，不会跑到末尾
            holder = header["holder"]
            holder.pack(
                fill="x", padx=(_INDENT, 0), pady=(0, self._gap),
                after=header["button"],
            )
            self.update_idletasks()
            group = self._groups[label]
            # CTk 的 height 是逻辑像素：把按钮组的物理高度换算回逻辑高度
            target = max(1.0, group.winfo_reqheight() / max(0.1, self._get_widget_scaling()))
        else:
            target = 0
        self._animate_height(label, target)

    def is_expanded(self, label: str) -> bool:
        """``label`` 这个分组当前是否展开。"""
        header = self._headers.get(label)
        return bool(header and header["expanded"])

    def apply_theme(self) -> None:
        """按当前令牌重刷颜色（切外观后调用）。"""
        if not self.winfo_exists():
            return
        base = self._base_bg()
        for group in self._groups.values():
            group.apply_theme()
            group._canvas.configure(bg=base)
        self._refresh()

    def set_background(self, color: Any) -> None:
        """设置整栏背景色，并同步箭头 / 子按钮组的底色。

        参数:
            color: 颜色值；传 ``"transparent"`` 恢复跟随父容器。
        """
        self.configure(fg_color=color)
        self.apply_theme()

    # ---- 交互 ----
    def _on_click(self, label: str) -> None:
        """点展开行：切换展开 / 收起。"""
        header = self._headers.get(label)
        if header is None:
            return
        self.expand(label, not header["expanded"])

    def _on_group_pick(self, group: SideGroup) -> None:
        """子按钮组选中：其他分组清空高亮，整栏只留一个选中项。"""
        label = group.get_label()
        for other in self._groups.values():
            if other is not group:
                other.clear()
        if label == self._selected:
            return
        self._selected = label
        if self._command is not None:
            self._command(self)

    def _refresh(self) -> None:
        """刷新展开行的文字色和箭头图标（动画中不抢箭头）。"""
        for label, header in self._headers.items():
            button = header["button"]
            button.configure(
                hover_color=color_of(T.COLOR_HOVER_FAINT),
                text_color=color_of(
                    T.COLOR_TEXT if header["expanded"] else T.COLOR_TEXT_SOFT
                ),
            )
            # configure 会重绘回底色，指针还停在行内时要把悬停色补回来，
            # 否则按钮变回底色、叠在上面的箭头却还是高亮
            hovered = _pointer_inside(button)
            if hovered:
                with contextlib.suppress(Exception):
                    button._on_enter()
            header["arrow"].configure(
                fg_color=(
                    color_of(T.COLOR_HOVER_FAINT) if hovered else self._base_bg()
                ),
            )
            if header["job"] is None:
                header["arrow"].configure(
                    image=self._arrow_frames[-1 if header["expanded"] else 0]
                )

    def _animate_height(self, label: str, target: float) -> None:
        """把分组容器的高度从当前值缓动到 ``target``，同时转动箭头。"""
        header = self._headers[label]
        holder = header["holder"]
        self._cancel_height(header)
        start = header.get("height", 0.0)
        started = time.perf_counter()

        def step() -> None:
            header["job"] = None
            try:
                if not holder.winfo_exists():
                    return
            except tk.TclError:
                return
            ratio = min(1.0, (time.perf_counter() - started) * 1000 / _EXPAND_MS)
            eased = 1.0 - (1.0 - ratio) ** 3
            done = ratio >= 1.0
            height = start + (target - start) * eased
            header["height"] = height
            with contextlib.suppress(tk.TclError):
                if done and target <= 0:
                    holder.pack_forget()
                    holder.configure(height=0)
                else:
                    holder.configure(height=max(1, int(round(height))))
            # 收起时箭头反向转回右向
            self._set_arrow(label, ratio if target > 0 else 1.0 - ratio)
            if not done:
                # 每帧立刻把几何与重绘跑完，避免 Windows 下下移的行留下残影
                with contextlib.suppress(tk.TclError):
                    self.update_idletasks()
                header["job"] = self.after(_STEP_MS, step)

        step()

    def _set_arrow(self, label: str, ratio: float) -> None:
        """按进度把箭头换成对应角度的帧。"""
        header = self._headers.get(label)
        if header is None:
            return
        frames = self._arrow_frames
        index = min(len(frames) - 1, max(0, round(ratio * (len(frames) - 1))))
        with contextlib.suppress(tk.TclError):
            header["arrow"].configure(image=frames[index])

    def _cancel_height(self, header: dict) -> None:
        """停掉这一行还没跑完的高度动画。"""
        job = header.get("job")
        if job is not None:
            with contextlib.suppress(Exception):
                self.after_cancel(job)
            header["job"] = None

    def destroy(self) -> None:
        for header in self._headers.values():
            self._cancel_height(header)
        super().destroy()
