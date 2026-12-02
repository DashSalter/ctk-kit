"""按钮：主按钮、次要按钮、危险按钮，以及卡片里用的微型按钮。

尺寸约定：
- 主按钮      38 高、圆角 9  —— 保存、搜索这一层的动作
- 次要按钮    30 高、圆角 8  —— 取消、刷新、选择目录
- 微型按钮    由文字宽度算出来 —— 卡片里的「复制 / 显示 / 详情」

所有按钮工厂只返回未摆位的控件（多数是 ``ctk.CTkButton``，``IconButton`` 返回
``CTkLabel``），不负责 ``pack`` / ``grid``，摆位交给调用方。
"""

from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont
from functools import partial
from typing import Any, Callable, Dict, Optional

import customtkinter as ctk

from . import tokens as T
from .chain import Chainable
from .defaults import (
    BUTTON_BASE,
    BUTTON_DANGER,
    BUTTON_FLAT,
    BUTTON_OUTLINE,
    BUTTON_PRIMARY,
    BUTTON_SECONDARY,
    BUTTON_SOFT,
    _UNSET,
    _resolve_defaults,
    _resolve_group,
)
from .fonts import get_font
from .sugar import Bindable, Enablable, Textual
from .theme import ColorToken

# 无参回调；CTk 的 command 就是这么调的，不会传入事件对象。
Command = Optional[Callable[[], None]]

# 同一套字体反复测量很浪费，按字体规格缓存度量对象。
# 注意：度量对象绑定在某个 Tk 解释器上，解释器销毁后需要清空（测试里有 fixture）。
_MEASURERS: Dict[tuple, tkfont.Font] = {}


def _measurer(font_spec: T.FontSpec) -> tkfont.Font:
    """返回 ``font_spec`` 对应的 ``tkfont.Font`` 度量对象，并按规格缓存。

    参数:
        font_spec: ``(字族, 字号)`` 或 ``(字族, 字号, "bold")``。

    返回:
        可用于 ``measure()`` / ``metrics()`` 的字体对象；相同规格返回同一实例。
    """
    key = tuple(font_spec)
    cached = _MEASURERS.get(key)
    if cached is None:
        cached = tkfont.Font(font=font_spec)
        _MEASURERS[key] = cached
    return cached


class _ButtonBase(Enablable, Textual, Bindable):
    """两个按钮类共用的小方法：点一下、换回调、绑常用事件。"""

    def click(self) -> None:
        """以编程方式点一下，等价于 ``invoke()``。"""
        self.invoke()

    def set_width(self, width: int) -> "_ButtonBase":
        """改宽度（像素），返回自己，方便链式写。"""
        self.configure(width=int(width))
        return self

    def set_height(self, height: int) -> "_ButtonBase":
        """改高度（像素），返回自己，方便链式写。"""
        self.configure(height=int(height))
        return self

    def set_command(
        self, command: Command, *args: Any, **kwargs: Any
    ) -> "_ButtonBase":
        """换点击回调，返回自己；``command=None`` 表示不再响应点击。

        参数:
            command: 回调。多给的 ``*args`` / ``**kwargs`` 会先绑进去——
                ``btn.set_command(delete, 42)`` 等价于
                ``btn.configure(command=functools.partial(delete, 42))``。
                Tk 调回调时永远不传参，所以参数得在这里绑好。
        """
        if command is not None and (args or kwargs):
            command = partial(command, *args, **kwargs)
        # toggle 描边按钮的点击回调被 flip 包了一层，换回调要换到这里，
        # 否则会把 flip 覆盖掉、点一下只剩回调、高亮不再切换。
        if hasattr(self, "_outline_command"):
            self._outline_command = command
            return self
        self.configure(command=command)
        return self

    def set_icon(
        self,
        name: str = "",
        *,
        size: int = 15,
        side: str = "left",
    ) -> "_ButtonBase":
        """设置按钮图标，返回自己；``name=""`` 表示去掉图标。

        参数:
            name: 图标名，见 :func:`icons.icon_names`。
            size: 图标边长（像素），默认 15。
            side: 图标在文字的哪一侧，``"left"``（默认）或 ``"right"``。

        异常:
            ValueError: ``side`` 不是 ``left`` / ``right``。
        """
        if side not in ("left", "right"):
            raise ValueError('side 只能是 "left" 或 "right"')
        self._icon_name = name
        self._icon_size = int(size)
        self._icon_side = side
        if not name:
            self.configure(image=None, compound="center")
        else:
            from .icons import icon

            self.configure(image=icon(name, int(size)), compound=side)
        return self

    def set_icon_side(self, side: str) -> "_ButtonBase":
        """只改图标位置（``left`` / ``right``），图标本身不变。

        参数:
            side: 图标在文字的哪一侧。

        异常:
            ValueError: ``side`` 不是 ``left`` / ``right``。
        """
        if side not in ("left", "right"):
            raise ValueError('side 只能是 "left" 或 "right"')
        self._icon_side = side
        if getattr(self, "_icon_name", ""):
            self.configure(compound=side)
        return self


class CTkButton(Chainable, _ButtonBase, ctk.CTkButton):
    """带库默认样式的按钮。

    直接 ``from ctk_kit import CTkButton`` 建出来的按钮就已经是库的风格：
    正文大小的微软雅黑、38 高、9 圆角、浅灰底深色字。想改哪一项就显式传参，
    例如 ``CTkButton(master, fg_color=COLOR_ACCENT, text_color=COLOR_ACCENT_TEXT)``
    就是主按钮的样子。

    默认值:
        font: :data:`tokens.FONT_BODY`。
        height: 38。
        corner_radius: :data:`tokens.RADIUS_SMALL` + 1（9）。
        fg_color: :data:`tokens.COLOR_SOFT`。
        hover_color: :data:`tokens.COLOR_SOFT_HOVER`。
        text_color: :data:`tokens.COLOR_TEXT`。
        border_spacing: 10。
    """

    def __init__(self, master: tk.Misc, **kwargs: Any) -> None:
        """建一个带默认样式的按钮；显式参数会覆盖类说明里的默认值。"""
        _resolve_defaults(BUTTON_BASE, kwargs)
        font = kwargs.get("font")
        if font is not None and not isinstance(font, ctk.CTkFont):
            kwargs["font"] = get_font(font)
        super().__init__(master, **kwargs)


def _with_icon(
    button: "CTkButton",
    name: str,
    size: int,
    side: str,
) -> "CTkButton":
    """按需给按钮挂图标：``name`` 为空时原样返回，不改任何样式。"""
    if name:
        button.set_icon(name, size=size, side=side)
    return button


def PrimaryButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    width: int = _UNSET,
    height: int = _UNSET,
    radius: int = _UNSET,
    font: Any = _UNSET,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """强调色主按钮（保存 / 搜索 / 立即备份）。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_PRIMARY["width"]``，默认 120。
        height: 高度（像素）；不传用 ``defaults.BUTTON_PRIMARY["height"]``，默认 38。
        radius: 圆角半径；不传用 ``defaults.BUTTON_PRIMARY["corner_radius"]``。
        font: 字体规格；不传用 ``defaults.BUTTON_PRIMARY["font"]``。
        icon: 可选图标名；传了就显示在文字旁边。
        icon_size: 图标边长，默认 15。
        icon_side: 图标位置，``"left"``（默认）或 ``"right"``。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    style = _resolve_group(
        BUTTON_PRIMARY,
        {"width": width, "height": height, "corner_radius": radius, "font": font},
    )
    return _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            fg_color=T.COLOR_ACCENT,
            hover_color=T.COLOR_ACCENT_HOVER,
            text_color=T.COLOR_ACCENT_TEXT,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )


def SecondaryButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    width: int = _UNSET,
    height: int = _UNSET,
    font: Any = _UNSET,
    border_width: int = 0,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """浅底次要按钮。

    需要细边时直接传标准参数 ``border_width=1``，不再另设布尔开关。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_SECONDARY["width"]``，默认 76。
        height: 高度（像素）；不传用 ``defaults.BUTTON_SECONDARY["height"]``，默认 30。
        font: 字体规格；不传用 ``defaults.BUTTON_SECONDARY["font"]``。
        border_width: 边框宽度（像素），默认 0；传 1 就是一圈细边。
        icon: 可选图标名。
        icon_size: 图标边长，默认 15。
        icon_side: 图标位置，``"left"``（默认）或 ``"right"``。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    style = _resolve_group(
        BUTTON_SECONDARY,
        {"width": width, "height": height, "font": font},
    )
    h = style["height"]
    style["corner_radius"] = T.RADIUS_SMALL if h <= 30 else T.RADIUS_SMALL + 1
    return _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            border_width=border_width,
            fg_color=T.COLOR_SOFT,
            hover_color=T.COLOR_SOFT_HOVER,
            text_color=T.COLOR_TEXT,
            # 底色是 COLOR_SOFT（#22242c），COLOR_BORDER（#262831）跟它只差几个
            # 色阶，画上去和没有边框一样；这里用亮一档的描边色。
            border_color=T.COLOR_BORDER_STRONG if border_width else T.COLOR_SOFT,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )


def DangerButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    width: int = _UNSET,
    height: int = _UNSET,
    font: Any = _UNSET,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """危险动作（删除 / 清空全部）：淡红底 + 红字，比纯红按钮安静。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_DANGER["width"]``。
        height: 高度（像素）；不传用 ``defaults.BUTTON_DANGER["height"]``。
        font: 字体规格；不传用 ``defaults.BUTTON_DANGER["font"]``。
        icon: 可选图标名。
        icon_size: 图标边长，默认 15。
        icon_side: 图标位置，``"left"``（默认）或 ``"right"``。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    style = _resolve_group(
        BUTTON_DANGER,
        {"width": width, "height": height, "corner_radius": _UNSET, "font": font},
    )
    return _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            fg_color=T.COLOR_DANGER_SOFT,
            hover_color=T.COLOR_DANGER_SOFT_HOVER,
            text_color=T.COLOR_DANGER,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )


#: 描边按钮的三档色调：色调 -> (描边/文字色, 悬停底)。
_OUTLINE_TONES: Dict[str, tuple] = {
    "accent": (T.COLOR_ACCENT, T.COLOR_HOVER_FAINT),
    "neutral": (T.COLOR_BORDER_STRONG, T.COLOR_SOFT_HOVER),
    "danger": (T.COLOR_DANGER, T.COLOR_DANGER_SOFT),
}


def OutlineButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    tone: str = "accent",
    text_color: Optional[ColorToken] = None,
    toggle: bool = False,
    width: int = _UNSET,
    height: int = _UNSET,
    font: Any = _UNSET,
    radius: int = _UNSET,
    icon: str = "",
    icon_size: int = 15,
    icon_side: str = "left",
) -> "CTkButton":
    """描边按钮：空心底 + 1px 描边，文字默认用正文色。

    适合放在次要位置，又需要比纯文字按钮更明确的边界时；``tone`` 换
    主色 / 中性 / 危险三套描边配色，``text_color`` 可以单独改文字颜色。

    ``toggle=True`` 时变成开关式按钮：点一下保持高亮，再点一下取消；
    用 ``get_toggled()`` / ``set_toggled(True)`` 读写状态。

    参数:
        master: 父容器。
        text: 按钮文字。
        command: 点击回调，不接收参数；toggle 时在切换之后调用。
        tone: ``"accent"``（主色，默认）/ ``"neutral"``（灰色）/ ``"danger"``（红色）。
        text_color: 文字颜色，默认 ``tokens.COLOR_TEXT``（与普通按钮一致）。
        toggle: 是否开启「点击保持高亮」的开关行为，默认 ``False``。
        width: 宽度（像素）；不传用 ``defaults.BUTTON_OUTLINE["width"]``。
        height: 高度（像素）；不传用 ``defaults.BUTTON_OUTLINE["height"]``。
        font: 字体规格；不传用 ``defaults.BUTTON_OUTLINE["font"]``。
        radius: 圆角半径；不传用 ``defaults.BUTTON_OUTLINE["corner_radius"]``。

    返回:
        尚未摆位的 ``CTkButton``；``toggle=True`` 时另带
        ``toggled`` 属性与 ``get_toggled()`` / ``set_toggled()`` 方法。

    异常:
        ValueError: ``tone`` 不在 ``accent`` / ``neutral`` / ``danger`` 里。
    """
    if tone not in _OUTLINE_TONES:
        raise ValueError('tone 只能是 "accent"、"neutral" 或 "danger"')
    style = _resolve_group(
        BUTTON_OUTLINE,
        {
            "width": width,
            "height": height,
            "corner_radius": radius,
            "font": font,
        },
    )
    border, hover = _OUTLINE_TONES[tone]
    idle_text = T.COLOR_TEXT if text_color is None else text_color
    button = _with_icon(
        CTkButton(
            master,
            text=text,
            **style,
            fg_color="transparent",
            hover_color=hover,
            text_color=idle_text,
            border_width=1,
            border_color=border,
            command=command,
        ),
        icon,
        icon_size,
        icon_side,
    )
    if not toggle:
        return button

    def set_toggled(on: bool) -> None:
        button.toggled = bool(on)
        if button.toggled:
            button.configure(
                fg_color=border,
                hover_color=border,
                text_color=T.COLOR_ACCENT_TEXT,
            )
        else:
            button.configure(
                fg_color="transparent",
                hover_color=hover,
                text_color=idle_text,
            )

    def get_toggled() -> bool:
        return bool(button.toggled)

    def flip() -> None:
        set_toggled(not button.toggled)
        callback = button._outline_command
        if callback is not None:
            callback()

    button.toggled = False
    button._outline_command = command
    button.set_toggled = set_toggled
    button.get_toggled = get_toggled
    button.configure(command=flip)
    return button


class FlatButton(Chainable, _ButtonBase, ctk.CTkButton):
    """卡片里的小号圆角按钮（复制 / 显示 / 详情）。

    宽度按文字实测宽度算出来，既不浪费横向空间，也不会把文字挤掉。
    颜色默认取当前外观下的浅色/深色单值（经 :func:`theme.color_of`），
    所以深浅色切换后需要重新创建才能刷新。

    字体 / 圆角可以通过 ``defaults.BUTTON_FLAT`` 全局覆盖。
    """

    def __init__(
        self,
        master: tk.Misc,
        text: str,
        command: Command = None,
        *,
        bg: Optional[ColorToken] = None,
        hover: Optional[ColorToken] = None,
        fg: Optional[ColorToken] = None,
        font: Any = _UNSET,
        padx: int = 10,
        pady: int = 3,
        radius: int = _UNSET,
    ) -> None:
        """创建按文字宽度自适应的微型按钮。

        参数:
            master: 父容器。
            text: 按钮文字；宽度由它决定。
            command: 点击回调，不接收参数。
            bg: 底色，默认 ``tokens.COLOR_SOFT``。
            hover: 悬停底色，默认 ``tokens.COLOR_SOFT_HOVER``。
            fg: 文字颜色，默认 ``tokens.COLOR_TEXT``。
            font: 字体规格；不传用 ``defaults.BUTTON_FLAT["font"]``，默认 ``FONT_TINY``。
            padx: 文字左右各留的空白（像素），默认 10。
            pady: 文字上下各留的空白（像素），默认 3。
            radius: 圆角半径；不传用 ``defaults.BUTTON_FLAT["corner_radius"]``。
        """
        resolved = _resolve_group(
            BUTTON_FLAT, {"font": font, "corner_radius": radius}
        )
        f = resolved["font"]
        if isinstance(f, ctk.CTkFont):
            measure = f
            button_font = f
        else:
            measure = _measurer(f)
            button_font = get_font(f)
        super().__init__(
            master,
            text=text,
            command=command,
            width=measure.measure(text) + padx * 2,
            height=measure.metrics("linespace") + pady * 2,
            corner_radius=resolved["corner_radius"],
            font=button_font,
            fg_color=bg if bg is not None else T.COLOR_SOFT,
            hover_color=hover if hover is not None else T.COLOR_SOFT_HOVER,
            text_color=fg if fg is not None else T.COLOR_TEXT,
        )


class SoftButton(FlatButton):
    """更安静的小按钮：灰字、更小的内边距（复制 / 显示 / 收起）。"""

    def __init__(self, master: tk.Misc, text: str, command: Command = None) -> None:
        """创建灰字小按钮。

        参数:
            master: 父容器。
            text: 按钮文字。
            command: 点击回调，不接收参数。

        字体 / 圆角可以通过 ``defaults.BUTTON_SOFT`` 全局覆盖。
        """
        super().__init__(
            master,
            text,
            command,
            fg=T.COLOR_MUTED,
            padx=8,
            pady=2,
            font=_resolve_group(BUTTON_SOFT, {"font": _UNSET})["font"],
            radius=_resolve_group(BUTTON_SOFT, {"corner_radius": _UNSET})["corner_radius"],
        )


#: 文字链接的颜色：色调 -> 文字色（不传 tone 时用正文色）。
_LINK_TONES: Dict[str, ColorToken] = {
    "accent": T.COLOR_ACCENT,
    "neutral": T.COLOR_MUTED,
    "danger": T.COLOR_DANGER,
}


def LinkButton(
    master: tk.Misc,
    text: str,
    command: Command = None,
    *,
    tone: Optional[str] = None,
    hover: bool = True,
    font: T.FontSpec = T.FONT_SMALL,
) -> "CTkButton":
    """文字链接：默认就是正文文字色，``tone`` 才换主色 / 灰 / 红。

    适合「忘记密码？」「查看详情」「删除账号」这类不需要按钮边框的动作。
    不传 ``tone`` 时就是一段可点的文字，不抢视线；要强调或警示再给色调。

    参数:
        master: 父容器。
        text: 链接文字。
        command: 点击回调，不接收参数。
        tone: ``None``（默认，正文文字色）/ ``"accent"``（主色）/
            ``"neutral"``（灰色）/ ``"danger"``（红色）。
        hover: 悬停时是否出现浅背景，默认 ``True``；``False`` 时鼠标移上去也不变色。
        font: 字体规格，默认 :data:`tokens.FONT_SMALL`。

    返回:
        尚未摆位的 ``CTkButton``。
    """
    if tone is None:
        color = T.COLOR_TEXT
    else:
        color = _LINK_TONES.get(tone)
        if color is None:
            raise ValueError(
                'tone 只能是 None、"accent"、"neutral" 或 "danger"'
            )
    return CTkButton(
        master,
        text=text,
        command=command,
        width=_measurer(font).measure(text) + 12,
        height=26,
        corner_radius=T.RADIUS_SMALL - 2,
        font=get_font(font),
        fg_color="transparent",
        # CTk 的 hover_color 不接受 "transparent"，用卡片底色代替，视觉上就是不铺背景。
        hover_color=T.COLOR_HOVER_FAINT if hover else T.COLOR_CARD,
        text_color=color,
        border_width=0,
    )


class IconButton(ctk.CTkLabel):
    """纯图标按钮：正方形、无底色，只显示一个图标。

    背景（悬停高亮区域）由 ``size`` 决定，图标由 ``icon_size`` 决定，两者独立；
    ``size`` 小于 ``icon_size`` 时图标会被裁掉，所以尽量保持
    ``size >= icon_size + 4``。

    可以当普通控件 ``pack`` / ``place``，也可以直接当回调按钮用；
    需要「点赞 / 收藏」这类图标切换时，调 :meth:`set_icon`。

    参数:
        master: 父容器。
        name: 图标名，见 :func:`icons.icon_names`。
        command: 点击回调，不接收参数。
        size: 背景边长，默认 32。
        icon_size: 图标边长，默认 16。
        tone: ``"neutral"``（默认）或 ``"danger"``，只影响悬停底色。
    """

    def __init__(
        self,
        master: tk.Misc,
        name: str,
        command: Command = None,
        *,
        size: int = 32,
        icon_size: int = 16,
        tone: str = "neutral",
    ) -> None:
        from .icons import icon

        self._command = command
        self._icon_name = name
        self._icon_size = icon_size
        self._hover_color = (
            T.COLOR_DANGER_SOFT if tone == "danger" else T.COLOR_HOVER_FAINT
        )
        super().__init__(
            master,
            text="",
            image=icon(name, icon_size),
            width=size,
            height=size,
            fg_color="transparent",
            corner_radius=T.RADIUS_SMALL,
            cursor="hand2",
        )
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def set_icon(self, name: str, *, size: Optional[int] = None) -> "IconButton":
        """换图标；``size`` 省略时沿用上一次的图标边长。"""
        from .icons import icon

        if size is not None:
            self._icon_size = size
        self._icon_name = name
        self.configure(image=icon(name, self._icon_size))
        return self

    def set_command(self, command: Command) -> "IconButton":
        """换点击回调。"""
        self._command = command
        return self

    def _on_click(self, _event: Any = None) -> None:
        if self._command is not None:
            self._command()

    def _on_enter(self, _event: Any = None) -> None:
        self.configure(fg_color=self._hover_color)

    def _on_leave(self, _event: Any = None) -> None:
        self.configure(fg_color="transparent")
